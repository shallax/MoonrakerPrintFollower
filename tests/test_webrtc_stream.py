# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
#
# Selected release and Git history (newest first):
# 2026-12-18 — 6.0.2: Check webcam dialect selection and signaling URLs.
import unittest

from mpf.monitor.camera.WebRtcStream import camera_transport, signaling_url


class WebRtcTransportTests(unittest.TestCase):
    def test_creality_and_mjpeg_selection(self):
        self.assertEqual(camera_transport({}, "http://printer:8000/call/webrtc_local"), "creality")
        self.assertEqual(camera_transport({"service": "webrtc-go2rtc"}, "/stream.html?src=cam"), "go2rtc")
        self.assertEqual(camera_transport({"service": "mjpegstreamer"}, "/webcam/stream"), "")

    def test_trailing_slash_and_malformed_url(self):
        self.assertEqual(camera_transport({}, "/call/webrtc_local/"), "creality")
        self.assertEqual(camera_transport({}, "http://[invalid"), "")

    def test_go2rtc_preserves_selector_and_proxy_prefix(self):
        self.assertEqual(signaling_url("https://printer/go2rtc/stream.html?src=front&mode=webrtc&mpf_reload=4", "go2rtc"),
                         "wss://printer/go2rtc/api/ws?src=front")

    def test_mediamtx_viewer_url_uses_whep_endpoint(self):
        self.assertEqual(signaling_url("http://printer:8889/front", "whep"),
                         "http://printer:8889/front/whep")

    def test_creality_removes_reload_parameter(self):
        self.assertEqual(signaling_url("http://printer:8000/call/webrtc_local?mpf_reload=3", "creality"),
                         "http://printer:8000/call/webrtc_local")
