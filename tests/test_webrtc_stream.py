# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
#
# Selected release and Git history (newest first):
# 2026-12-18 — 6.0.2: Verify ICE route ordering and off-loop frame conversion.
# 2026-12-18 — 6.0.2: Verify burst capacity is raised on the receiving peer's own socket.
# 2026-12-18 — 6.0.2: Check dialect selection, signaling URLs and missing dependencies.
import asyncio
import socket
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from mpf.monitor.camera.WebRtcStream import (
    WebRtcStream, _prefer_routed_ice_sockets, _reserve_video_receive_buffer,
    camera_transport, signaling_url,
)


class WebRtcTransportTests(unittest.TestCase):
    def test_creality_and_mjpeg_selection(self):
        self.assertEqual(camera_transport({}, "http://printer:8000/call/webrtc_local"), "creality")
        self.assertEqual(camera_transport({"service": "webrtc-go2rtc"}, "/stream.html?src=cam"), "go2rtc")
        self.assertEqual(camera_transport({"service": "webrtc-mediamtx"}, "/front"), "whep")
        self.assertEqual(camera_transport({"service": "mjpegstreamer"}, "/webcam/stream"), "")

    def test_trailing_slash_and_malformed_url(self):
        self.assertEqual(camera_transport({}, "/call/webrtc_local/"), "creality")
        self.assertEqual(camera_transport({}, "http://[invalid"), "")

    def test_go2rtc_preserves_selector_and_proxy_prefix(self):
        self.assertEqual(signaling_url("https://printer/go2rtc/stream.html?src=front&mode=webrtc&mpf_reload=4", "go2rtc"),
                         "wss://printer/go2rtc/api/ws?src=front")
        self.assertEqual(signaling_url("http://printer/go2rtc/api/webrtc?src=front", "go2rtc"),
                         "ws://printer/go2rtc/api/ws?src=front")
        with self.assertRaisesRegex(ValueError, "HTTP camera URL"):
            signaling_url("file:///api/webrtc?src=front", "go2rtc")

    def test_mediamtx_viewer_url_uses_whep_endpoint(self):
        self.assertEqual(signaling_url("http://printer:8889/front", "whep"),
                         "http://printer:8889/front/whep")

    def test_creality_removes_reload_parameter(self):
        self.assertEqual(signaling_url("http://printer:8000/call/webrtc_local?mpf_reload=3", "creality"),
                         "http://printer:8000/call/webrtc_local")

    def test_missing_dependencies_are_reported_without_frames(self):
        on_frame, on_failure = Mock(), Mock()
        stream = WebRtcStream("http://printer/front", "whep", "", on_frame, on_failure)
        with patch.dict(sys.modules, {"aiohttp": None}):
            stream._run()
        on_failure.assert_called_once_with("ImportError")
        on_frame.assert_not_called()

    def test_receive_buffer_gives_a_small_udp_socket_more_room_for_bursts(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 16 * 1024)
            before = sock.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
            protocol = SimpleNamespace(transport=Mock())
            protocol.transport.get_extra_info.return_value = sock
            larger = Mock()
            larger.getsockopt.return_value = 8 * 1024 ** 2
            other_protocol = SimpleNamespace(transport=Mock())
            other_protocol.transport.get_extra_info.return_value = larger
            gatherer = SimpleNamespace(_connection=SimpleNamespace(_protocols=[protocol, other_protocol]))
            _reserve_video_receive_buffer(gatherer)
            self.assertGreater(sock.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF), before)
            larger.setsockopt.assert_not_called()

    def test_receive_buffer_tuning_failure_leaves_the_peer_usable(self):
        sock = Mock()
        sock.getsockopt.return_value = 256 * 1024
        sock.setsockopt.side_effect = OSError(22, "invalid socket option")
        protocol = SimpleNamespace(transport=Mock())
        protocol.transport.get_extra_info.return_value = sock
        gatherer = SimpleNamespace(_connection=SimpleNamespace(_protocols=[protocol]))
        with self.assertLogs("mpf.monitor.camera.WebRtcStream", level="WARNING") as warnings:
            _reserve_video_receive_buffer(gatherer)
            _reserve_video_receive_buffer(SimpleNamespace())
        self.assertIn("errno 22", warnings.output[0])
        self.assertIn("unavailable", warnings.output[1])

    def test_equal_priority_ice_sockets_try_the_os_route_without_removing_fallbacks(self):
        wireless = SimpleNamespace(local_candidate=SimpleNamespace(host="192.0.2.1"))
        wired = SimpleNamespace(local_candidate=SimpleNamespace(host="192.0.2.2"))
        other = SimpleNamespace(local_candidate=SimpleNamespace(host="2001:db8::1"))
        protocols = [wireless, other, wired]
        gatherer = SimpleNamespace(_connection=SimpleNamespace(_protocols=protocols))
        camera = SimpleNamespace(ip="192.0.2.8", port=12345, protocol="udp")
        unresolved = SimpleNamespace(ip="camera.local", port=12345, protocol="udp")
        unreachable = SimpleNamespace(ip="2001:db8::8", port=12345, protocol="udp")
        with patch("mpf.monitor.camera.WebRtcStream.socket.socket") as make_socket:
            probe = make_socket.return_value.__enter__.return_value
            probe.connect.side_effect = [None, OSError(51, "network unreachable")]
            probe.getsockname.return_value = ("192.0.2.2", 23456)
            with self.assertLogs("mpf.monitor.camera.WebRtcStream", level="DEBUG"):
                _prefer_routed_ice_sockets(gatherer, [camera, camera, unresolved, unreachable])
        self.assertEqual(protocols, [wired, wireless, other])
        self.assertEqual([call.args[0] for call in probe.connect.call_args_list],
                         [("192.0.2.8", 12345), ("2001:db8::8", 12345)])


class WebRtcFrameDeliveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_slow_conversion_keeps_only_the_latest_decoded_frame(self):
        source = asyncio.Queue()
        displayed = asyncio.Queue()
        drained = asyncio.Event()
        converting = asyncio.Event()
        unstall = threading.Event()
        loop = asyncio.get_running_loop()
        reads = 0

        async def recv():
            nonlocal reads
            reads += 1
            if reads == 4:
                drained.set()
            return await source.get()

        def convert(frame):
            if frame == 1:
                loop.call_soon_threadsafe(converting.set)
                if not unstall.wait(5):
                    raise TimeoutError("Video intake stalled during conversion")
            return frame

        stream = WebRtcStream("", "", "", displayed.put_nowait, Mock())
        worker = asyncio.create_task(stream._stream_video(SimpleNamespace(recv=recv), convert))
        try:
            source.put_nowait(1)
            await asyncio.wait_for(converting.wait(), 2)
            source.put_nowait(2)
            source.put_nowait(3)
            await asyncio.wait_for(drained.wait(), 2)
            unstall.set()
            self.assertEqual(await asyncio.wait_for(displayed.get(), 2), 1)
            self.assertEqual(await asyncio.wait_for(displayed.get(), 2), 3)
        finally:
            unstall.set()
            worker.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await worker
