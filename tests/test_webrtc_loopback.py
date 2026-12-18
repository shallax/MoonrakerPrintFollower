# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
#
# Selected release and Git history (newest first):
# 2026-12-18 — 6.0.2: Exercise local WebRTC signaling and WHEP session retirement.
"""Optional local WebRTC integration tests. No printer or internet is required."""
import asyncio
import base64
import importlib.util
import json
import unittest
from unittest.mock import patch

AVAILABLE = all(importlib.util.find_spec(name) is not None for name in ("PyQt6", "aiortc", "aiohttp"))


@unittest.skipUnless(AVAILABLE, "Optional WebRTC packages required")
class WebRtcLoopbackTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from aiohttp import web
        from aiortc import RTCPeerConnection, RTCConfiguration, RTCSessionDescription, VideoStreamTrack
        # Keep both peers on the same IPv4 loopback interface. Some hosts
        # advertise unreachable IPv6 interfaces during ICE gathering.
        self.addresses = patch("aioice.ice.get_host_addresses", return_value=["127.0.0.1"])
        self.addresses.start()
        self.addCleanup(self.addresses.stop)
        self.peers = []
        self.whep_deleted = asyncio.Event()

        async def answer(sdp):
            peer = RTCPeerConnection(RTCConfiguration(iceServers=[]))
            self.peers.append(peer)
            await peer.setRemoteDescription(RTCSessionDescription(sdp=sdp, type="offer"))
            peer.addTrack(VideoStreamTrack())
            await peer.setLocalDescription(await peer.createAnswer())
            return peer.localDescription.sdp

        async def creality(request):
            offer = json.loads(base64.b64decode(await request.read()))
            return web.json_response({"type": "answer", "sdp": await answer(offer["sdp"])})

        async def go2rtc(request):
            socket = web.WebSocketResponse()
            await socket.prepare(request)
            offer = await socket.receive_json()
            self.assertEqual(offer["type"], "webrtc/offer")
            await socket.send_json({"type": "webrtc/answer", "value": await answer(offer["value"])})
            async for _ in socket:
                pass
            return socket

        async def whep(request):
            sdp = await request.text()
            result = "invalid SDP" if request.match_info["stream"] == "invalid" else await answer(sdp)
            return web.Response(text=result, status=201, content_type="application/sdp",
                                headers={"Location": "/session/1"})

        async def delete_session(request):
            self.whep_deleted.set()
            return web.Response(status=204)

        app = web.Application()
        app.router.add_post("/call/webrtc_local", creality)
        app.router.add_get("/api/ws", go2rtc)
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

    async def receive_frame(self, path, dialect):
        from mpf.monitor.camera.WebRtcStream import WebRtcStream
        loop = asyncio.get_running_loop()
        result = loop.create_future()

        def complete(value):
            if not result.done():
                result.set_result(value)

        stream = WebRtcStream(self.base + path, dialect, "",
                              lambda image: loop.call_soon_threadsafe(complete, image),
                              lambda error: loop.call_soon_threadsafe(complete, error))
        stream.start()
        try:
            frame = await asyncio.wait_for(result, 20)
            self.assertFalse(isinstance(frame, str), frame)
            self.assertFalse(frame.isNull())
        finally:
            stream.stop()

    async def test_creality(self):
        await self.receive_frame("/call/webrtc_local", "creality")

    async def test_go2rtc(self):
        await self.receive_frame("/api/ws?src=front", "go2rtc")

    async def test_whep(self):
        await self.receive_frame("/front/whep", "whep")
        await asyncio.wait_for(self.whep_deleted.wait(), 5)

    async def test_whep_retires_session_when_negotiation_fails(self):
        from mpf.monitor.camera.WebRtcStream import WebRtcStream
        loop = asyncio.get_running_loop()
        failure = loop.create_future()
        stream = WebRtcStream(self.base + "/invalid/whep", "whep", "",
                              lambda _: None, lambda error: loop.call_soon_threadsafe(failure.set_result, error))
        stream.start()
        try:
            await asyncio.wait_for(failure, 20)
            await asyncio.wait_for(self.whep_deleted.wait(), 5)
        finally:
            stream.stop()
