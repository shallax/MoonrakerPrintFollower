# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
#
# Selected release and Git history (newest first):
# 2026-12-18 — 6.0.2: Verify ICE check ordering against the actual aioice runtime.
# 2026-12-18 — 6.0.2: Verify secure signaling trust and decoding of large H.264 keyframes.
# 2026-12-18 — 6.0.2: Verify redirect rejection and bounded go2rtc negotiation.
# 2026-12-18 — 6.0.2: Exercise signaling, trickle ICE, frame pacing and session retirement.
"""Optional local WebRTC integration tests. No printer or internet is required."""
import asyncio
import base64
from datetime import datetime, timedelta, timezone
from fractions import Fraction
import importlib.util
from ipaddress import IPv4Address
import json
from pathlib import Path
import random
import ssl
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

AVAILABLE = all(importlib.util.find_spec(name) is not None for name in ("PyQt6", "aiortc", "aiohttp"))


@unittest.skipUnless(AVAILABLE, "Optional WebRTC packages required")
class WebRtcLoopbackTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from aiohttp import web
        from aiortc import RTCPeerConnection, RTCConfiguration, RTCRtpSender, RTCSessionDescription, VideoStreamTrack
        # Keep both peers on the same IPv4 loopback interface. Some hosts
        # advertise unreachable IPv6 interfaces during ICE gathering.
        self.addresses = patch("aioice.ice.get_host_addresses", return_value=["127.0.0.1"])
        self.addresses.start()
        self.addCleanup(self.addresses.stop)
        self.peers = []
        self.whep_deleted = asyncio.Event()
        self.redirect_followed = asyncio.Event()
        self.signaling_updates = 0

        async def answer(sdp, track=None):
            peer = RTCPeerConnection(RTCConfiguration(iceServers=[]))
            self.peers.append(peer)
            if track is not None:
                transceiver = peer.addTransceiver(track, direction="sendonly")
                transceiver.setCodecPreferences([
                    codec for codec in RTCRtpSender.getCapabilities("video").codecs
                    if codec.mimeType == "video/H264"
                ])
            await peer.setRemoteDescription(RTCSessionDescription(sdp=sdp, type="offer"))
            if track is None:
                peer.addTrack(VideoStreamTrack())
            await peer.setLocalDescription(await peer.createAnswer())
            return peer.localDescription.sdp

        async def creality(request):
            offer = json.loads(base64.b64decode(await request.read()))
            reply = {"type": "answer", "sdp": await answer(offer["sdp"])}
            if request.query.get("answer") == "base64":
                return web.Response(body=base64.b64encode(json.dumps(reply).encode()))
            return web.json_response(reply)

        async def go2rtc(request):
            source = request.query.get("src")
            if source == "redirect":
                raise web.HTTPFound(location="/redirect-target")
            socket = web.WebSocketResponse()
            await socket.prepare(request)
            offer = await socket.receive_json()
            self.assertEqual(offer["type"], "webrtc/offer")
            if source == "error":
                await socket.send_json({"type": "error"})
                return socket
            if source == "closed":
                await socket.close()
                return socket
            if source == "waiting":
                while True:
                    try:
                        await asyncio.wait_for(socket.receive(), 0.02)
                        return socket
                    except asyncio.TimeoutError:
                        await socket.send_json({"type": "status", "value": "waiting"})
                        self.signaling_updates += 1
            sdp = await answer(offer["value"])
            candidate = next(line[2:] for line in sdp.splitlines() if line.startswith("a=candidate:"))
            if source == "two-early":
                await socket.send_json({"type": "webrtc/candidate", "value": candidate})
            await socket.send_json({"type": "webrtc/candidate", "value": candidate})
            await socket.send_json({"type": "webrtc/answer", "value": sdp})
            await socket.send_json({"type": "webrtc/candidate", "value": candidate})
            async for _ in socket:
                pass
            return socket

        async def redirect_target(_request):
            self.redirect_followed.set()
            return web.Response()

        async def whep(request):
            source = request.match_info["stream"]
            if source == "redirect":
                raise web.HTTPTemporaryRedirect(location="/redirect-target")
            if source == "protected" and request.headers.get("X-Api-Key") != "fixture":
                raise web.HTTPUnauthorized()
            sdp = await request.text()
            if source == "invalid":
                result = "invalid SDP"
            else:
                track = self.fragmented_h264_track() if source in ("large-keyframe", "protected") else None
                result = await answer(sdp, track)
            return web.Response(text=result, status=201, content_type="application/sdp",
                                headers={"Location": "/session/1"})

        async def delete_session(request):
            self.whep_deleted.set()
            return web.Response(status=204)

        app = web.Application()
        app.router.add_post("/call/webrtc_local", creality)
        app.router.add_get("/api/ws", go2rtc)
        app.router.add_route("*", "/redirect-target", redirect_target)
        app.router.add_post("/{stream}/whep", whep)
        app.router.add_delete("/session/1", delete_session)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, "127.0.0.1", 0)
        await site.start()
        self.base = "http://127.0.0.1:" + str(site._server.sockets[0].getsockname()[1])

    async def asyncTearDown(self):
        await asyncio.gather(*(peer.close() for peer in self.peers))
        await self.runner.cleanup()

    async def receive_frames(self, path, dialect, count=1, interval=lambda: 0,
                             on_frame=lambda _: None, api_key=""):
        from mpf.monitor.camera.WebRtcStream import WebRtcStream
        loop = asyncio.get_running_loop()
        frames = asyncio.Queue()

        def receive(image):
            on_frame(image)
            loop.call_soon_threadsafe(frames.put_nowait, image)

        stream = WebRtcStream(self.base + path, dialect, api_key, receive,
                              lambda error: loop.call_soon_threadsafe(frames.put_nowait, error), interval)
        stream.start()
        try:
            for _ in range(count):
                frame = await asyncio.wait_for(frames.get(), 20)
                self.assertFalse(isinstance(frame, str), frame)
                self.assertFalse(frame.isNull())
        finally:
            stream.stop()

    async def test_creality(self):
        await self.receive_frames("/call/webrtc_local", "creality")

    async def test_creality_base64_answer_and_frame_pacing(self):
        displayed_at = []
        await self.receive_frames("/call/webrtc_local?answer=base64", "creality",
                                  count=5, interval=lambda: 0.1,
                                  on_frame=lambda _: displayed_at.append(time.monotonic()))
        # A 30 FPS peer must not bypass the 10 FPS cap after conversion warms up.
        self.assertGreaterEqual(displayed_at[-1] - displayed_at[1], 0.27)

    async def test_go2rtc(self):
        from aiortc import RTCPeerConnection
        original = RTCPeerConnection.addIceCandidate
        candidates = []

        async def record_candidate(peer, candidate):
            candidates.append(candidate)
            await original(peer, candidate)

        with patch.object(RTCPeerConnection, "addIceCandidate", record_candidate):
            await self.receive_frames("/api/ws?src=front", "go2rtc")
        self.assertEqual([candidate.sdpMLineIndex for candidate in candidates], [0, 0])

    async def test_whep(self):
        await self.receive_frames("/front/whep", "whep")
        await asyncio.wait_for(self.whep_deleted.wait(), 5)

    async def test_aioice_checks_the_routed_socket_first_when_candidate_priorities_tie(self):
        from aioice import Candidate
        from aioice.ice import StunProtocol
        from aiortc import RTCIceGatherer
        from aiortc.sdp import candidate_from_sdp
        from mpf.monitor.camera.WebRtcStream import _prefer_routed_ice_sockets

        gatherer = RTCIceGatherer(iceServers=[])
        connection = gatherer._connection

        def candidate(host):
            return Candidate(foundation=host, component=1, transport="udp", priority=2130706431,
                             host=host, port=11443, type="host")

        for host in ("192.0.2.1", "192.0.2.2"):
            protocol = StunProtocol(connection)
            protocol.local_candidate = candidate(host)
            connection._protocols.append(protocol)
        remote = candidate("192.0.2.8")
        with patch("mpf.monitor.camera.WebRtcStream.socket.socket") as make_socket:
            make_socket.return_value.__enter__.return_value.getsockname.return_value = ("192.0.2.2", 11544)
            _prefer_routed_ice_sockets(gatherer, [candidate_from_sdp(remote.to_sdp())])
        await connection.add_remote_candidate(remote)
        self.assertEqual([pair.local_candidate.host for pair in connection._check_list],
                         ["192.0.2.2", "192.0.2.1"])

    async def test_secure_signaling_trusts_the_bundled_ca_but_not_an_unknown_peer(self):
        from aiohttp import web
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec

        key = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "WHEP loopback")])
        now = datetime.now(timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
                .public_key(key.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=1))
                .add_extension(x509.SubjectAlternativeName([x509.IPAddress(IPv4Address("127.0.0.1"))]),
                               critical=False)
                .sign(key, hashes.SHA256()))
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        cert_path = Path(directory.name) / "loopback.pem"
        key_path = cert_path.with_suffix(".key")
        cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM,
                                               serialization.PrivateFormat.PKCS8,
                                               serialization.NoEncryption()))
        server_tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_tls.load_cert_chain(cert_path, key_path)
        site = web.TCPSite(self.runner, "127.0.0.1", 0, ssl_context=server_tls)
        await site.start()
        self.base = "https://127.0.0.1:" + str(site._server.sockets[0].getsockname()[1])

        with patch.dict("sys.modules", {"certifi": None}):
            self.assertEqual(await self.stream_failure("/front/whep", "whep"),
                             "ClientConnectorCertificateError")
        with patch.dict("sys.modules", {"certifi": SimpleNamespace(where=lambda: str(cert_path))}):
            sizes = []
            await self.receive_frames("/protected/whep", "whep", api_key="fixture",
                                      on_frame=lambda frame: sizes.append((frame.width(), frame.height())))
            self.assertEqual(sizes[0], (1920, 1080))
            await asyncio.wait_for(self.whep_deleted.wait(), 5)
            await self.receive_frames("/api/ws?src=front", "go2rtc")

    def fragmented_h264_track(self):
        import av
        from aiortc import VideoStreamTrack
        from aiortc.codecs.h264 import H264Encoder

        encoder = av.CodecContext.create("libx264", "w")
        encoder.width, encoder.height = 1920, 1080
        encoder.pix_fmt = "yuv420p"
        encoder.time_base = Fraction(1, 30)
        encoder.options = {"preset": "ultrafast", "tune": "zerolatency", "qp": "47"}
        frame = av.VideoFrame(encoder.width, encoder.height, encoder.pix_fmt)
        frame.pts = 0
        frame.planes[0].update(random.Random(42).randbytes(frame.planes[0].buffer_size))
        for plane in frame.planes[1:]:
            plane.update(bytes([128]) * plane.buffer_size)
        packet, = encoder.encode(frame)
        fragments, _ = H264Encoder().pack(packet)
        self.assertGreater(len(fragments), 256)
        encoded = bytes(packet)

        class LargeKeyframeTrack(VideoStreamTrack):
            async def recv(self):
                pts, time_base = await self.next_timestamp()
                packet = av.Packet(encoded)
                packet.pts = pts
                packet.time_base = time_base
                return packet

        return LargeKeyframeTrack()

    async def test_whep_decodes_high_bitrate_h264_keyframes(self):
        sizes = []
        await self.receive_frames("/large-keyframe/whep", "whep",
                                  on_frame=lambda frame: sizes.append((frame.width(), frame.height())))
        self.assertTrue(sizes)
        self.assertEqual(sizes[0], (1920, 1080))

    async def stream_failure(self, path, dialect, timeout=20):
        from mpf.monitor.camera.WebRtcStream import WebRtcStream
        loop = asyncio.get_running_loop()
        failure = loop.create_future()
        def unexpected_frame(_):
            loop.call_soon_threadsafe(failure.set_result, "Unexpected frame")

        stream = WebRtcStream(self.base + path, dialect, "", unexpected_frame,
                              lambda error: loop.call_soon_threadsafe(failure.set_result, error))
        stream.start()
        try:
            return await asyncio.wait_for(failure, timeout)
        finally:
            stream.stop()

    async def test_whep_retires_session_when_negotiation_fails(self):
        self.assertEqual(await self.stream_failure("/invalid/whep", "whep"), "ValueError")
        await asyncio.wait_for(self.whep_deleted.wait(), 5)

    async def test_whep_does_not_follow_or_retire_a_redirect_target(self):
        error = await self.stream_failure("/redirect/whep", "whep")
        self.assertFalse(self.redirect_followed.is_set())
        self.assertEqual(error, "RuntimeError")

    async def test_go2rtc_handles_signaling_error_or_close(self):
        for result in ("error", "closed"):
            with self.subTest(result=result):
                self.assertEqual(await self.stream_failure("/api/ws?src=" + result, "go2rtc"), "RuntimeError")

    async def test_go2rtc_rejects_redirect_without_contacting_next_url(self):
        self.assertEqual(await self.stream_failure("/api/ws?src=redirect", "go2rtc"), "RuntimeError")
        self.assertFalse(self.redirect_followed.is_set())

    async def test_go2rtc_expires_without_an_answer_despite_signaling_updates(self):
        from mpf.monitor.camera import WebRtcStream
        with patch.object(WebRtcStream, "_SIGNALING_TIMEOUT", 1):
            self.assertEqual(await self.stream_failure("/api/ws?src=waiting", "go2rtc", timeout=5), "TimeoutError")
        self.assertGreater(self.signaling_updates, 1)

    async def test_go2rtc_rejects_candidates_above_the_early_limit(self):
        from mpf.monitor.camera import WebRtcStream
        with patch.object(WebRtcStream, "_MAX_EARLY_CANDIDATES", 1):
            self.assertEqual(await self.stream_failure("/api/ws?src=two-early", "go2rtc"), "RuntimeError")

    async def test_cancel_before_negotiation_never_opens_a_peer(self):
        from mpf.monitor.camera.WebRtcStream import WebRtcStream
        on_frame, on_failure = Mock(), Mock()
        stream = WebRtcStream(self.base + "/front/whep", "whep", "", on_frame, on_failure)
        stream.stop()
        with patch("aiortc.RTCPeerConnection") as peer:
            await stream._main()
        peer.assert_not_called()
        on_frame.assert_not_called()
        on_failure.assert_not_called()
