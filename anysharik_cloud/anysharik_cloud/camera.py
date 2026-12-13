from __future__ import annotations

import asyncio
import threading
from concurrent.futures import Future

import aiohttp

from .agora import open_camera_session


class CameraCredentials:
    def __init__(self, data):
        self.app_id = data["appid"]
        self.channel = data["channel"]
        self.rtc_token = data["rtc_token"]
        self.client_uid = int(data["client_uid"])
        self.publisher_uid = int(data.get("uid") or 0) or None
        self.encryption_mode = data.get("encryption_mode")
        self.encryption_key = data.get("encryption_key")
        self.encryption_kdf_salt = data.get("encryption_kdf_salt")
        self.raw = data

    @property
    def wire_encryption_mode(self):
        mode = (self.encryption_mode or "").strip()
        return mode.lower().replace("_", "-") if mode and mode.lower() != "none" else None


class CameraSessions:
    """Own Agora sessions on one persistent asyncio loop."""
    def __init__(self):
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run, name="anysharik-camera", daemon=True)
        self._thread.start()
        self._http = asyncio.run_coroutine_threadsafe(self._open_http(), self._loop).result(timeout=15)
        self._sessions = {}

    def _run(self):
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    async def _open_http(self):
        return aiohttp.ClientSession()

    def offer(self, sid, credentials, sdp, candidates):
        return asyncio.run_coroutine_threadsafe(
            self._offer(sid, credentials, sdp, candidates), self._loop
        ).result(timeout=35)

    async def _offer(self, sid, data, sdp, candidates):
        session, answer = await open_camera_session(
            self._http, CameraCredentials(data), sdp, sid, candidates=candidates
        )
        self._sessions[sid] = session
        return answer

    def close(self, sid=None):
        asyncio.run_coroutine_threadsafe(self._close(sid), self._loop).result(timeout=10)

    async def _close(self, sid):
        for key in list(self._sessions) if sid is None else [sid]:
            session = self._sessions.pop(key, None)
            if session:
                await session.close()

    def shutdown(self):
        self.close()
        asyncio.run_coroutine_threadsafe(self._http.close(), self._loop).result(timeout=10)
        self._loop.call_soon_threadsafe(self._loop.stop)
