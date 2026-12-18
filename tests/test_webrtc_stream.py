# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
#
# Selected release and Git history (newest first):
# 2026-12-18 — 6.0.2: Check dialect selection, signaling URLs and missing dependencies.
import sys
import unittest
from unittest.mock import Mock, patch

from mpf.monitor.camera.WebRtcStream import WebRtcStream, camera_transport, signaling_url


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
