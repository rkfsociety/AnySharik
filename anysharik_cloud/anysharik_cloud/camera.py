from __future__ import annotations

import asyncio
import threading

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
        self._sessions = {}
        self._http = None
        self._closed = False
        self._thread.start()
        try:
            asyncio.run_coroutine_threadsafe(self._open_http(), self._loop).result(timeout=15)
        except BaseException:
            self.shutdown()
            raise

    def _run(self):
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_forever()
        finally:
            pending = asyncio.all_tasks(self._loop)
            for task in pending:
                task.cancel()
            if pending:
                self._loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            if self._http is not None and not self._http.closed:
                self._loop.run_until_complete(self._http.close())
            self._loop.close()

    async def _open_http(self):
        self._http = aiohttp.ClientSession()

    def offer(self, sid, credentials, sdp, candidates):
        if self._closed:
            raise RuntimeError("Camera is closed")
        future = asyncio.run_coroutine_threadsafe(
            self._offer(sid, credentials, sdp, candidates), self._loop)
        try:
            return future.result(timeout=35)
        except BaseException:
            future.cancel()
            raise

    async def _offer(self, sid, data, sdp, candidates):
        await self._close(sid)
        session, answer = await open_camera_session(
            self._http, CameraCredentials(data), sdp, sid, candidates=candidates
        )
        self._sessions[sid] = session
        return answer

    def close(self, sid=None):
        if not self._closed:
            future = asyncio.run_coroutine_threadsafe(self._close(sid), self._loop)
            try:
                future.result(timeout=10)
            except BaseException:
                future.cancel()
                raise

    async def _close(self, sid):
        for key in list(self._sessions) if sid is None else [sid]:
            session = self._sessions.pop(key, None)
            if session:
                await session.close()

    async def _shutdown(self):
        try:
            await self._close(None)
        finally:
            if self._http is not None:
                await self._http.close()

    def shutdown(self):
        if self._closed:
            return
        self._closed = True
        future = asyncio.run_coroutine_threadsafe(self._shutdown(), self._loop)
        try:
            future.result(timeout=10)
        finally:
            future.cancel()
            self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join(timeout=2)
