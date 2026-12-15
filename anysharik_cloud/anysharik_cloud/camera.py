from __future__ import annotations

import asyncio
import base64
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs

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


class SnapshotRelay:
    """Opt-in, loopback-only JPEG snapshots from the existing WebRTC viewer."""
    MAX_FRAME = 96 * 1024
    TTL = 4.0

    def __init__(self):
        self._lock = threading.Lock()
        self._frame = None
        self._stamp = 0.0
        self._closed = False
        self._secret = secrets.token_urlsafe(24)
        relay = self

        class Server(ThreadingHTTPServer):
            daemon_threads = True
            block_on_close = False
            slots = threading.BoundedSemaphore(4)

            def process_request(self, request, address):
                if not self.slots.acquire(blocking=False):
                    self.shutdown_request(request)
                    return
                try:
                    super().process_request(request, address)
                except BaseException:
                    self.slots.release()
                    raise

            def process_request_thread(self, request, address):
                try:
                    super().process_request_thread(request, address)
                finally:
                    self.slots.release()

            def get_request(self):
                sock, address = super().get_request()
                sock.settimeout(0.5)
                return sock, address

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass  # Never log the private URL or frame data.

            def do_GET(self):
                try:
                    parsed = urlsplit(self.path)
                    params = parse_qs(parsed.query, max_num_fields=4)
                    tokens = params.get("token", [])
                    valid = (parsed.path == "/snapshot" and len(tokens) == 1
                             and tokens[0].isascii() and secrets.compare_digest(tokens[0], relay._secret))
                except (ValueError, TypeError):
                    valid = False
                frame = relay.current_frame() if valid else None
                self.send_response(200 if frame else 503 if valid else 404)
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Length", str(len(frame) if frame else 0))
                if frame:
                    self.send_header("Content-Type", "image/jpeg")
                self.end_headers()
                if frame:
                    try:
                        self.wfile.write(frame)
                    except OSError:
                        pass

        self._server = Server(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:" + str(self._server.server_port) + "/snapshot?token=" + self._secret
        self._thread = threading.Thread(target=self._server.serve_forever,
                                        kwargs={"poll_interval": 0.1},
                                        name="anysharik-native-camera", daemon=True)
        try:
            self._thread.start()
        except BaseException:
            self._server.server_close()
            raise

    def publish(self, encoded):
        if not isinstance(encoded, str) or len(encoded) > self.MAX_FRAME * 4 // 3:
            return False
        try:
            frame = base64.b64decode(encoded, validate=True)
        except (ValueError, TypeError):
            return False
        if not 4 <= len(frame) <= self.MAX_FRAME or not frame.startswith(bytes.fromhex("ffd8")) or not frame.endswith(bytes.fromhex("ffd9")):
            return False
        with self._lock:
            if self._closed:
                return False
            self._frame = frame
            self._stamp = time.monotonic()
        return True

    def current_frame(self):
        with self._lock:
            if self._closed or time.monotonic() - self._stamp > self.TTL:
                return None
            return self._frame

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._frame = None
        try:
            self._server.shutdown()
        finally:
            self._server.server_close()
            self._thread.join(timeout=1)
