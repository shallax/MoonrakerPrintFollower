# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
#
# Selected release and Git history (newest first):
# 2026-12-18 — 6.0.2: Prefer the OS-routed interface among equal-priority ICE candidates.
# 2026-12-18 — 6.0.2: Keep frame conversion and pacing from blocking RTP intake.
# 2026-12-18 — 6.0.2: Give each peer's UDP sockets space for bursts of video packets.
# 2026-12-18 — 6.0.2: Verify HTTPS and WSS peers with Cura's bundled CA certificates.
# 2026-12-18 — 6.0.2: Reassemble large H.264 keyframes with a bounded per-peer buffer.
# 2026-12-18 — 6.0.2: Reject signaling redirects and bound go2rtc negotiation.
# 2026-12-18 — 6.0.2: Receive Creality, go2rtc and WHEP video with bounded frame pacing.
"""Receive local WebRTC camera frames on a private asyncio loop.

The optional aiortc and aiohttp imports are deferred until a stream starts.
"""
import asyncio
import base64
from contextlib import AsyncExitStack
from ipaddress import ip_address
import json
import logging
import socket
import threading
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from .WebRtcTls import verified_tls_context

_SIGNALING_TIMEOUT = 25
_MAX_EARLY_CANDIDATES = 64
_MAX_ICE_CANDIDATE_LENGTH = 4096
_VIDEO_RTP_PACKET_CAPACITY = 512
_VIDEO_UDP_RECEIVE_BYTES = 4 * 1024 ** 2
_LOG = logging.getLogger(__name__)


def camera_transport(camera, url):
    """Return the signaling dialect for a Moonraker webcam."""
    service = str(camera.get("service") or "").lower()
    try:
        path = urlsplit(str(url)).path.rstrip("/")
    except ValueError:
        return ""
    if path.endswith("/call/webrtc_local") or service in ("webrtc-creality", "creality-webrtc"):
        return "creality"
    if service == "webrtc-go2rtc":
        return "go2rtc"
    if service == "webrtc-mediamtx":
        return "whep"
    return ""


def signaling_url(url, dialect):
    parts = urlsplit(url)
    ignored = ("mpf_reload", "mode") if dialect == "go2rtc" else ("mpf_reload",)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k not in ignored]
    path = parts.path
    if dialect == "go2rtc":
        if path.endswith("/stream.html"):
            path = path[:-len("stream.html")] + "api/ws"
        elif path.endswith("/api/webrtc"):
            path = path[:-len("api/webrtc")] + "api/ws"
        if parts.scheme not in ("http", "https"):
            raise ValueError("Expected an HTTP camera URL")
        return urlunsplit(("wss" if parts.scheme == "https" else "ws", parts.netloc,
                           path, urlencode(query), ""))
    if dialect == "whep" and not path.rstrip("/").endswith("/whep"):
        path = path.rstrip("/") + "/whep"
    return urlunsplit((parts.scheme, parts.netloc, path, urlencode(query), ""))


async def _close_whep(session, url, headers):
    try:
        async with session.delete(url, headers=headers, allow_redirects=False):
            pass
    except Exception:
        pass


async def _cancel_task(task):
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


async def _reject_signaling_redirect(_session, _context, _params):
    # ws_connect follows redirects by default and does not strip X-Api-Key.
    raise RuntimeError("Camera signaling redirects are not allowed")


def _reserve_video_receive_buffer(gatherer):
    # aioice has no public socket option. A burst can overflow its UDP
    # buffer before the packets ever reach the RTP reassembly buffer.
    protocols = getattr(getattr(gatherer, "_connection", None), "_protocols", None)
    if protocols is None:
        _LOG.warning("WebRTC UDP receive buffer tuning is unavailable for this ICE runtime")
        return
    for protocol in protocols:
        sock = protocol.transport.get_extra_info("socket")
        if sock is not None:
            try:
                if sock.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF) < _VIDEO_UDP_RECEIVE_BYTES:
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, _VIDEO_UDP_RECEIVE_BYTES)
            except OSError as exc:
                _LOG.warning("Could not enlarge the WebRTC UDP receive buffer (errno %s)", exc.errno)


def _prefer_routed_ice_sockets(gatherer, candidates):
    protocols = getattr(getattr(gatherer, "_connection", None), "_protocols", None)
    if not protocols or len(protocols) < 2:
        return
    preferred = set()
    checked = set()
    for candidate in candidates:
        endpoint = (candidate.ip, candidate.port)
        if candidate.protocol.lower() != "udp" or endpoint in checked:
            continue
        checked.add(endpoint)
        try:
            address = ip_address(candidate.ip)
        except ValueError:
            continue  # Let ICE resolve mDNS candidates normally.
        family = socket.AF_INET if address.version == 4 else socket.AF_INET6
        try:
            with socket.socket(family, socket.SOCK_DGRAM) as probe:
                # UDP connect chooses a local route without sending media or signaling.
                probe.connect(endpoint)
                preferred.add(ip_address(probe.getsockname()[0]))
        except OSError as exc:
            _LOG.debug("Could not check the OS route for a WebRTC ICE candidate (errno %s)", exc.errno)
    # aioice pairs sockets in this order and sorts pairs stably by ICE priority.
    # Break ties without changing the offered candidates or removing fallback paths.
    protocols.sort(key=lambda protocol: ip_address(protocol.local_candidate.host) not in preferred)


async def _go2rtc_offer(session, url, headers, sdp):
    from aiohttp import WSMsgType

    ws = await session.ws_connect(url, headers=headers)
    await ws.send_json({"type": "webrtc/offer", "value": sdp})
    candidates = []
    while True:
        message = await ws.receive()
        if message.type == WSMsgType.TEXT:
            data = json.loads(message.data)
            if data.get("type") == "webrtc/answer":
                return ws, data["value"], candidates
            if data.get("type") == "webrtc/candidate" and (candidate := data.get("value")):
                if (not isinstance(candidate, str) or len(candidate) > _MAX_ICE_CANDIDATE_LENGTH
                        or len(candidates) >= _MAX_EARLY_CANDIDATES):
                    raise RuntimeError("Camera sent invalid or excessive early ICE candidates")
                candidates.append(candidate)
            if data.get("type") == "error":
                raise RuntimeError("Camera signaling failed")
        elif message.type in (WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.ERROR):
            raise RuntimeError("Camera signaling closed")


class WebRtcStream:
    """Own one peer connection. Stopping cancels the loop without blocking Qt."""

    def __init__(self, url, dialect, api_key, frame_callback, failure_callback, frame_interval=lambda: 0):
        self.url, self.dialect, self.api_key = url, dialect, api_key
        self.frame_callback, self.failure_callback = frame_callback, failure_callback
        self.frame_interval = frame_interval
        self._lock = threading.Lock()
        self._loop = self._task = None
        self._stopped = False

    def start(self):
        threading.Thread(target=self._run, name="Moonraker WebRTC", daemon=True).start()

    def stop(self):
        with self._lock:
            self._stopped = True
            if self._loop is not None and self._task is not None:
                try:
                    self._loop.call_soon_threadsafe(self._task.cancel)
                except RuntimeError:
                    pass  # The event loop has already closed.

    def _run(self):
        try:
            asyncio.run(self._main())
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            with self._lock:
                stopped = self._stopped
            if not stopped:
                # Do not include URLs, SDP or credentials in diagnostics.
                self.failure_callback(type(exc).__name__)
        finally:
            with self._lock:
                self._loop = self._task = None

    async def _stream_video(self, track, convert):
        pending = asyncio.Queue(maxsize=1)

        async def receive():
            while True:
                frame = await asyncio.wait_for(track.recv(), 20)
                if pending.full():
                    pending.get_nowait()
                pending.put_nowait(frame)

        async def display():
            clock = asyncio.get_running_loop().time
            last_started = None
            while True:
                if last_started is not None:
                    delay = last_started + self.frame_interval() - clock()
                    if delay > 0:
                        await asyncio.sleep(delay)
                frame = await pending.get()
                last_started = clock()
                # Do not let conversion stall packet intake or build a FIFO of old pictures.
                self.frame_callback(await asyncio.to_thread(convert, frame))

        tasks = [asyncio.create_task(receive()), asyncio.create_task(display())]
        try:
            await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _main(self):
        try:
            import aiohttp
            from aiortc import RTCConfiguration, RTCPeerConnection, RTCSessionDescription
            from aiortc.jitterbuffer import JitterBuffer
            from aiortc.sdp import candidate_from_sdp
            from PyQt6.QtGui import QImage
        except Exception as exc:
            raise ImportError("WebRTC dependencies could not be loaded") from exc

        with self._lock:
            if self._stopped:
                return
            self._loop = asyncio.get_running_loop()
            self._task = asyncio.current_task()
        pc = RTCPeerConnection(RTCConfiguration(iceServers=[]))
        tracks = asyncio.Queue()

        @pc.on("track")
        def on_track(track):
            if track.kind == "video":
                tracks.put_nowait(track)

        @pc.on("connectionstatechange")
        async def on_state():
            if pc.connectionState == "failed":
                tracks.put_nowait(None)

        headers = {"X-Api-Key": self.api_key} if self.api_key else {}
        try:
            receiver = pc.addTransceiver("video", direction="recvonly").receiver
            # aiortc has no public capacity setting. Its default drops fragmented
            # keyframes from some 1080p cameras before they reach the decoder.
            buffer = getattr(receiver, "_RTCRtpReceiver__jitter_buffer", None)
            if not isinstance(buffer, JitterBuffer):
                raise ImportError("Unsupported aiortc video jitter buffer")
            if buffer.capacity < _VIDEO_RTP_PACKET_CAPACITY:
                receiver._RTCRtpReceiver__jitter_buffer = JitterBuffer(
                    capacity=_VIDEO_RTP_PACKET_CAPACITY, is_video=True)
            offer = await pc.createOffer()
            await pc.setLocalDescription(offer)
            gatherer = receiver.transport.transport.iceGatherer
            _reserve_video_receive_buffer(gatherer)
            sdp = pc.localDescription.sdp
            url = signaling_url(self.url, self.dialect)
            timeout = aiohttp.ClientTimeout(total=_SIGNALING_TIMEOUT)
            trace = aiohttp.TraceConfig()
            trace.on_request_redirect.append(_reject_signaling_redirect)
            connector = None
            if urlsplit(url).scheme in ("https", "wss"):
                connector = aiohttp.TCPConnector(ssl=verified_tls_context())
            async with aiohttp.ClientSession(timeout=timeout, trace_configs=[trace],
                                             connector=connector) as session, AsyncExitStack() as cleanup:
                ws = None
                if self.dialect == "go2rtc":
                    ws, answer, early_candidates = await asyncio.wait_for(
                        _go2rtc_offer(session, url, headers, sdp), _SIGNALING_TIMEOUT)
                else:
                    body = sdp.encode()
                    content_type = "application/sdp"
                    if self.dialect == "creality":
                        body = base64.b64encode(json.dumps({"type": "offer", "sdp": sdp}).encode())
                        content_type = "plain/text"
                    async with session.post(url, data=body, headers={**headers, "Content-Type": content_type},
                                            allow_redirects=False) as response:
                        if 300 <= response.status < 400:
                            raise RuntimeError("Camera signaling redirects are not allowed")
                        response.raise_for_status()
                        if self.dialect == "whep" and response.headers.get("Location"):
                            location = urljoin(url, response.headers["Location"])
                            if urlsplit(location)[:2] == urlsplit(url)[:2]:
                                cleanup.push_async_callback(_close_whep, session, location, headers)
                        raw = await response.text()
                    if self.dialect == "creality":
                        try:
                            data = json.loads(raw)
                        except ValueError:
                            data = json.loads(base64.b64decode(raw).decode())
                        answer = data["sdp"]
                    else:
                        answer = raw
                _prefer_routed_ice_sockets(gatherer, (
                    candidate_from_sdp(line[len("a=candidate:"):]) for line in answer.splitlines()
                    if line.startswith("a=candidate:")
                ))
                await pc.setRemoteDescription(RTCSessionDescription(sdp=answer, type="answer"))
                if ws is not None:
                    async def add_candidate(value):
                        candidate = candidate_from_sdp(value.removeprefix("candidate:"))
                        candidate.sdpMid = "0"
                        candidate.sdpMLineIndex = 0
                        await pc.addIceCandidate(candidate)

                    for candidate in early_candidates:
                        await add_candidate(candidate)

                    async def receive_candidates():
                        async for message in ws:
                            if message.type == aiohttp.WSMsgType.TEXT:
                                data = json.loads(message.data)
                                if data.get("type") == "webrtc/candidate" and data.get("value"):
                                    await add_candidate(data["value"])
                    candidates_task = asyncio.create_task(receive_candidates())
                    cleanup.push_async_callback(_cancel_task, candidates_task)
                track = await asyncio.wait_for(tracks.get(), 20)
                if track is None:
                    raise RuntimeError("Camera connection failed")

                def convert(frame):
                    rgb = frame.reformat(format="rgb24")
                    plane = rgb.planes[0]
                    return QImage(memoryview(plane), rgb.width, rgb.height, plane.line_size,
                                  QImage.Format.Format_RGB888).copy()

                await self._stream_video(track, convert)
        finally:
            await pc.close()
