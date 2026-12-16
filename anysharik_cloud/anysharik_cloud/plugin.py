# /// script
# requires-python = ">=3.9"
# dependencies = []
#
# [tool.orcaslicer.plugin]
# id = "anysharik_cloud"
# name = "AnySharik"
# description = "Anycubic Cloud printer control, printing and telemetry. Full access in plugin Permissions recommended for stable operation."
# author = "AnySharik"
# version = "0.4.1"
# ///
from __future__ import annotations

import base64
import hashlib
import http.client
import json
import math
import os
import re
import shlex
import shutil
import socket
import struct
import subprocess
import sys
import logging
import threading
import tempfile
import time
from types import SimpleNamespace
import urllib.parse
import zipfile
from .camera import CameraSessions, SnapshotRelay
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import orca

from . import _remove_tree
from .cloud_api import AuthError, CloudApi, CloudError, can_move, check_cancel, project_thumbnail
from .cloud_mqtt import MqttTelemetry
from .storage import DATA_DIR, LOGIN_PROFILE_DIR, ROOT, load_state, save_state, save_export_passport
from .page_ui import PAGE, PLUGIN_VERSION
from .telemetry import (
    _build_anycubic_print_options, _build_orca_push_status, _build_orca_version_msg,
    _extract_device_info, _hex_to_rgb, _normalize_status, _parse_ams_mapping, _to_number, _light_report,
)
from .gcode import extract_gcode, extract_cloud_upload, build_export_passport

_log = logging.getLogger(__name__)
AGENT_ID = "anysharik_cloud"
CLOUD_UPLOAD_LIMIT = 128 * 1024 * 1024
CLOUD_UPLOAD_CHUNK = 192 * 1024
_agent = None

# A wheel is attached to a release by publish-orcacloud.yml only after the
# marketplace accepts the upload. Do not advertise a merely created tag.
_UPDATE_HOST = "api.github.com"
_UPDATE_PATH = "/repos/rkfsociety/AnySharik/releases/latest"
_UPDATE_INTERVAL = 30 * 60
_UPDATE_RETRY = 15 * 60


def _version_tuple(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}", value):
        return None
    return tuple(int(part) for part in value.split("."))


def _available_plugin_version(release, installed=PLUGIN_VERSION):
    if not isinstance(release, dict) or release.get("draft") is not False or release.get("prerelease") is not False:
        return None
    tag = release.get("tag_name")
    if not isinstance(tag, str) or not tag.startswith("v"):
        return None
    version = tag[1:]
    current, latest = _version_tuple(installed), _version_tuple(version)
    if current is None or latest is None or latest <= current:
        return None
    assets = release.get("assets")
    if not isinstance(assets, list):
        return None
    expected = f"anysharik-{version}-py3-none-any.whl"
    if any(isinstance(asset, dict) and asset.get("name") == expected
           and asset.get("state") == "uploaded" for asset in assets):
        return version
    return None


def _fetch_plugin_update():
    """Unauthenticated, bounded HTTPS request; never include printer or account data."""
    conn = http.client.HTTPSConnection(_UPDATE_HOST, timeout=5)
    try:
        conn.request("GET", _UPDATE_PATH, headers={
            "User-Agent": "AnySharik-update-check", "Accept": "application/vnd.github+json",
        })
        response = conn.getresponse()
        if response.status != 200:
            raise OSError("Release check unavailable")
        raw = response.read(256 * 1024 + 1)
        if len(raw) > 256 * 1024:
            raise ValueError("Release response too large")
        release = json.loads(raw)
        if not isinstance(release, dict):
            raise ValueError("Invalid release response")
        return _available_plugin_version(release)
    finally:
        conn.close()


def _login_browser_command(browser: str, profile: Path, port: int = 19223) -> list[str]:
    """Build the browser launch command for Anycubic Cloud sign-in."""
    return [
        browser,
        "--app=https://cloud-universe.anycubic.com/",
        f"--user-data-dir={profile}",
        f"--remote-debugging-port={port}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--disable-background-mode",
    ]


def _receive(sock, count):
    data = bytearray()
    while len(data) < count:
        chunk = sock.recv(count - len(data))
        if not chunk:
            raise ConnectionError("Sign-in window disconnected")
        data.extend(chunk)
    return bytes(data)


def _browser_paths():
    names = (("msedge.exe", "chrome.exe") if sys.platform == "win32" else
             ("microsoft-edge", "google-chrome", "chromium", "chromium-browser"))
    paths = [shutil.which(name) for name in names]
    if sys.platform == "win32":
        for key in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
            root = os.environ.get(key)
            if root:
                for relative in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"):
                    path = Path(root) / relative
                    if path.is_file():
                        paths.append(str(path))
    elif sys.platform == "darwin":
        for name in ("Microsoft Edge", "Google Chrome", "Chromium"):
            path = Path("/Applications") / f"{name}.app" / "Contents/MacOS" / name
            if path.is_file():
                paths.append(str(path))
    return list(dict.fromkeys(path for path in paths if path))


def _login_pages(port):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
    try:
        conn.request("GET", "/json/list")
        targets = json.loads(conn.getresponse().read() or b"[]")
        return [item for item in targets if isinstance(item, dict) and item.get("type") == "page"]
    except (OSError, http.client.HTTPException, ValueError, TypeError):
        return []
    finally:
        conn.close()


def _login_browser(cancel=None):
    check_cancel(cancel)
    browser = next(iter(_browser_paths()), None)
    if not browser:
        raise CloudError("Install Microsoft Edge or Google Chrome to sign in")
    port = 19223
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.2):
            raise CloudError("Local sign-in port is already in use; close other login windows and retry")
    except OSError:
        pass
    profile = LOGIN_PROFILE_DIR
    _remove_tree(profile, retries=3, delay=0.1)
    profile.mkdir(parents=True, exist_ok=True)
    process = subprocess.Popen(_login_browser_command(browser, profile, port))
    started = time.monotonic()
    deadline = started + 300
    last_page = None
    try:
        while time.monotonic() < deadline:
            check_cancel(cancel)
            # Chromium can hand the window to another process and exit its launcher.
            targets = _login_pages(port)
            now = time.monotonic()
            if targets:
                last_page = now
            elif last_page is not None and now - last_page >= 4:
                raise CloudError("Login window was closed before signing in")
            elif last_page is None and process.poll() is not None and now - started >= 15:
                raise CloudError("Could not start the sign-in window. Close it and retry.")
            try:
                for target in targets:
                    check_cancel(cancel)
                    ws = target.get("webSocketDebuggerUrl", "")
                    if not ws:
                        continue
                    parsed = urllib.parse.urlparse(ws)
                    if parsed.hostname not in ("localhost", "127.0.0.1") or parsed.port != port:
                        continue
                    key = base64.b64encode(os.urandom(16)).decode()
                    path = parsed.path + ("?" + parsed.query if parsed.query else "")
                    with socket.create_connection((parsed.hostname, parsed.port), timeout=2) as sock:
                        sock.settimeout(2)
                        sock.sendall((f"GET {path} HTTP/1.1\r\nHost: {parsed.hostname}:{parsed.port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
                        headers = b""
                        while b"\r\n\r\n" not in headers:
                            if len(headers) >= 16384:
                                raise ConnectionError("Oversized sign-in response")
                            headers += _receive(sock, 1)
                        if b" 101 " not in headers.split(b"\r\n", 1)[0]:
                            continue
                        expected = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest())
                        if expected.lower() not in headers.lower():
                            continue
                        expression = "window.localStorage ? (window.localStorage.getItem('XX-Token') || '') : ''"
                        message = json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": expression, "returnByValue": True}}).encode()
                        mask = os.urandom(4)
                        length = len(message)
                        head = bytes([0x81, 0x80 | length]) if length < 126 else bytes([0x81, 0xfe]) + struct.pack("!H", length)
                        sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(message)))
                        while True:
                            check_cancel(cancel)
                            first, second = _receive(sock, 2)
                            size = second & 127
                            if size == 126:
                                size = struct.unpack("!H", _receive(sock, 2))[0]
                            elif size == 127:
                                size = struct.unpack("!Q", _receive(sock, 8))[0]
                            if size > 4 * 1024 * 1024:
                                raise ConnectionError("Oversized sign-in frame")
                            frame = _receive(sock, size)
                            if first & 15 != 1:
                                continue
                            try:
                                result = json.loads(frame)
                                if result.get("id") == 1:
                                    token = result.get("result", {}).get("result", {}).get("value", "")
                                    if token:
                                        return token.strip()
                                    break
                            except ValueError:
                                break
            except (OSError, ValueError, KeyError, TypeError):
                pass
            time.sleep(.5)
        raise CloudError("Anycubic Cloud sign-in timed out")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if not _login_pages(port):
            _remove_tree(profile)


def _login_worker(page, agent):
    try:
        token = _login_browser(agent._closed.is_set)
        if agent._closed.is_set():
            return
        profile = CloudApi(token).profile()
        email = str(profile.get("user_email") or profile.get("email") or profile.get("user_nickname") or "")
        with agent._lock:
            if agent._closed.is_set() or agent is not _agent:
                return
            agent.disconnect_printer()
            agent.selected = 0
            agent._status_cache.clear()
            save_state(dict(token=token, email=email, printer_id=0))
        agent.refresh_page(page, banner="Connected to Anycubic Cloud.")
    except Exception as exc:
        if not agent._closed.is_set():
            _log.warning("Sign-in failed (%s)", type(exc).__name__)
            message = str(exc) if isinstance(exc, CloudError) else "Sign-in failed. Please retry."
            agent._post(page, {"auth": False, "error": True, "message": message})


class CloudPage(orca.pages.PagesPluginCapabilityBase):
    def get_name(self):
        return "AnySharik"

    def get_ui(self):
        return PAGE

    def on_message(self, data):
        if not isinstance(data, dict) or not _agent:
            return
        action = data.get("action")
        if not isinstance(action, str):
            return
        agent = _agent
        if agent is None:
            return
        if action == "check_plugin_update":
            agent.check_plugin_update(self)
            return
        if action == "diagnostics":
            request_id = data.get("request_id")
            if type(request_id) is int and 0 <= request_id <= 2147483647:
                agent._post(self, {"diagnostics_request": request_id,
                                   "diagnostics_report": agent.diagnostics_report()})
            return
        if action == "camera_native_frame":
            agent.native_camera_frame(self, data)
            return
        if action == "collection_close":
            agent.cancel_file_previews(self, data.get("request_id"))
            return
        key = "refresh" if action in ("load", "refresh") else action
        unique = key in ("refresh", "poll_status", "login", "axis", "workbench")
        with agent._lock:
            if agent._closed.is_set() or (unique and key in agent._pending):
                return
            if unique:
                agent._pending.add(key)
            worker = (agent._collection_worker if key in ("history", "files", "delete_file", "upload_begin", "upload_chunk", "upload_finish", "print_file", "print_sources")
                      else agent._poll_worker if key == "poll_status" else agent._ui_worker)
            request = dict(data)
            if action in ("history", "files", "delete_file", "upload_begin", "upload_chunk", "upload_finish", "print_file", "print_sources"):
                request["_history_token"] = load_state().get("token", "")
            if action in ("history", "files"):
                marker = (self, request.get("request_id"))
                agent._collection_requested = marker
                request["_collection_marker"] = marker
            if action == "axis":
                request["expires"] = time.monotonic() + 10
            worker.submit(self._dispatch, agent, request, action, key, data.get("device_id", agent.selected))

    def _dispatch(self, agent, data, action, key, target):
        try:
            if agent is not _agent or agent._closed.is_set():
                return
            if action not in ("login", "load", "refresh", "logout", "select", "poll_status", "history", "files", "delete_file", "upload_begin", "upload_chunk", "upload_finish", "print_file", "print_sources", "camera_close"):
                if target != agent.selected:
                    raise CloudError("Printer changed. Please retry.")
            self._handle(agent, data, action, target)
        except Exception as exc:
            _log.warning("Page action failed (%s)", type(exc).__name__)
            payload = {"error": True, "message": str(exc) if isinstance(exc, CloudError)
                       else "Cloud operation failed"}
            if action in ("camera_open", "camera_offer"):
                payload.update(device_id=target, camera_session_id=data.get("session_id"), camera_error=True)
            agent._post(self, payload)
        finally:
            with agent._lock:
                agent._pending.discard(key)

    def _handle(self, agent, data, action, target):
        if action == "login":
            agent._post(self, {"message": "Waiting for Anycubic Cloud sign-in..."})
            _login_worker(self, agent)
        elif action == "logout":
            agent._stop_camera_sessions()
            save_state({"token": "", "email": "", "printer_id": 0})
            agent.disconnect_printer()
            agent._status_cache.clear()
            agent.printers = []
            agent.selected = 0
            agent.refresh_page(self, banner="Disconnected from Anycubic Cloud.")
        elif action in ("load", "refresh"):
            agent.refresh_page(self, automatic=action == "refresh" and data.get("automatic") is True)
        elif action == "poll_status":
            agent.poll_status_for_page(self, periodic=True)
        elif action in ("history", "files"):
            agent.load_print_history(self, data.get("page"), data.get("request_id"), data.get("_history_token"),
                                     collection=action, query=data.get("query", ""), requested=data.get("_collection_marker"))
        elif action == "delete_file":
            agent.delete_listed_file(self, data.get("request_id"), data.get("index"), data.get("_history_token"), data.get("confirmed") is True)
        elif action in ("upload_begin", "upload_chunk", "upload_finish"):
            agent.cloud_upload_message(self, action, data, data.get("_history_token"))
        elif action == "print_sources":
            agent.cloud_print_sources(self, data.get("request_id"), data.get("selection_id"),
                                      data.get("printer_id"), data.get("_history_token"))
        elif action == "print_file":
            agent.print_listed_file(self, data.get("request_id"), data.get("index"), data.get("_history_token"),
                                    data.get("printer_id"), data.get("slot"), data.get("confirmed") is True,
                                    data.get("options"))
        elif action == "select":
            agent._stop_camera_sessions()
            pid = int(data.get("id") or 0)
            if pid and not agent._find_printer(pid):
                raise CloudError("Printer is unavailable")
            agent.select(pid)
            agent.refresh_page(self)
        elif action == "workbench":
            browser = next(iter(_browser_paths()), None)
            if not browser:
                raise CloudError("Install Microsoft Edge or Google Chrome to sign in")
            subprocess.Popen([browser, "https://cloud-universe.anycubic.com/"])
        elif action == "camera_open":
            sid = data.get("session_id")
            if not isinstance(sid, str) or not 1 <= len(sid) <= 128:
                raise CloudError("Invalid camera session")
            token = load_state().get("token")
            if not token or not target or not agent._find_printer(target):
                raise CloudError("Connect Anycubic Cloud and select a printer first.")
            cred = CloudApi(token).open_camera(target)
            with agent._lock:
                if agent._closed.is_set() or token != load_state().get("token") or target != agent.selected:
                    return
                agent._camera_offer_ticket = (self, target, token, cred, sid)
            agent._post(self, {"device_id": target, "camera_credentials": cred, "camera_session_id": sid})
        elif action == "camera_offer":
            if not isinstance(data.get("sdp"), str) or not isinstance(data.get("credentials"), dict):
                raise CloudError("Invalid camera offer")
            sid = data.get("session_id")
            token = load_state().get("token", "")
            with agent._lock:
                ticket = agent._camera_offer_ticket
                if (not token or target != agent.selected or not agent._find_printer(target)
                        or ticket is None or ticket[0] is not self or ticket[1:3] != (target, token)
                        or ticket[3] != data["credentials"] or ticket[4] != sid):
                    raise CloudError("Printer changed. Please retry.")
                agent._camera_offer_ticket = None
            if agent._camera_sessions is None:
                agent._camera_sessions = CameraSessions()
            sessions = agent._camera_sessions
            answer = sessions.offer(sid, ticket[3], data["sdp"], data.get("candidates") or [])
            with agent._lock:
                stale = (agent._closed.is_set() or token != load_state().get("token")
                         or target != agent.selected or sessions is not agent._camera_sessions)
                if not stale:
                    agent._stop_native_camera()
                    agent._camera_binding = (self, target, sid, token)
            if stale:
                sessions.close(sid)
                return
            agent._post(self, {"device_id": target, "camera_answer": answer,
                               "camera_session_id": sid})
        elif action == "camera_native_toggle":
            agent.native_camera_toggle(self, target, data)
        elif action == "camera_close":
            sid = data.get("session_id")
            if not isinstance(sid, str) or not sid:
                return
            with agent._lock:
                ticket = agent._camera_offer_ticket
                if ticket is not None and ticket[0] is self and ticket[1] == target and ticket[4] == sid:
                    agent._camera_offer_ticket = None
                binding = agent._camera_binding
                if binding is None or binding[:3] != (self, target, sid):
                    return
                agent._stop_native_camera()
                agent._camera_binding = None
                sessions = agent._camera_sessions
            if sessions:
                sessions.close(sid)
        elif action == "axis":
            token = load_state().get("token")
            if not token or not target or data.get("confirmed") is not True or not agent._find_printer(target):
                raise CloudError("Printer changed. Please retry.")
            def current():
                return (agent is _agent and agent.selected == target
                        and time.monotonic() < data["expires"] and load_state().get("token") == token)

            CloudApi(token).move_axis(target, data.get("axis"), data.get("distance"), current)
            agent._post(self, {"device_id": target, "axis_sent": True, "message": "Motion requested. Check the printer."})
        elif action in ("pause", "resume", "cancel", "stop"):
            agent.control(action, page=self, target=target)
        elif action == "set_drying":
            agent.set_drying(
                bool(data.get("on")),
                int(data.get("target_temp") or 55),
                int(data.get("duration_min") or 480),
                page=self, target=target,
            )
        elif action == "set_print_settings":
            agent.set_print_settings(data.get("settings") or {}, page=self, target=target)
        elif action == "set_light":
            agent.set_light(bool(data.get("on")), page=self, target=target)
        elif action == "set_ace_slot":
            agent.set_ace_slot(
                int(data.get("slot_index") or 0),
                str(data.get("material_type") or ""),
                str(data.get("color") or "#FFFFFF"),
                page=self, target=target,
            )
        elif action == "feed_filament":
            agent.feed_filament(
                str(data.get("feed_action") or ""),
                int(data.get("slot_index") or 0),
                page=self, target=target,
            )


class CloudAgent(orca.printer_agent.PrinterAgentBase):
    STATUS_CACHE_TTL = 5.0
    MQTT_FIELD_TTL = 120.0

    def __init__(self):
        global _agent
        super().__init__()
        self.callbacks = {}
        self.printers = []
        self.selected = load_state().get("printer_id", 0)
        self.mqtt = None
        self._page = None
        self._status_cache = {}
        self._preview = None
        self._lock = threading.RLock()
        self._closed = threading.Event()
        self._host_events = {}
        self._camera_sessions = None
        self._camera_binding = None
        self._camera_offer_ticket = None
        self._native_camera = None
        self._native_camera_binding = None
        self._discovery_generation = 0
        self._discovery_pending = set()
        self._pending = set()
        self._sending_printers = set()
        self._cloud_delete_in_progress = False
        self._mqtt_fields = {}
        self._reported_light = None
        self._ui_worker = ThreadPoolExecutor(max_workers=1)
        self._poll_worker = ThreadPoolExecutor(max_workers=1)
        self._collection_worker = ThreadPoolExecutor(max_workers=1)
        self._file_preview_worker = ThreadPoolExecutor(max_workers=1)
        self._update_worker = ThreadPoolExecutor(max_workers=1)
        self._update_next = 0.0
        self._update_latest = None
        self._update_known = False
        self._update_pages = []
        self._file_preview_marker = None
        self._collection_requested = None
        self._file_snapshot = None
        self._cloud_upload = None
        self._file_preview_future = None
        self._last_mqtt = None
        self._last_http = None
        self._poll_failures = 0
        self._poll_retry_at = 0.0
        self._status_poll = None
        self._refresh_retry_at = 0.0
        self._refresh_failures = 0
        self._device_generation = 0
        _agent = self

    def get_name(self):
        return "AnySharik printer agent"

    def get_agent_info(self):
        return orca.printer_agent.AgentInfo(AGENT_ID, "AnySharik", PLUGIN_VERSION, "Anycubic Cloud")

    def diagnostics_report(self):
        """Local, allowlisted support snapshot. No network calls or identifiers."""
        with self._lock:
            now = time.monotonic()
            def age(stamp):
                return "-" if stamp is None else str(max(0, int(now - stamp))) + " s"
            def delay(deadline):
                return str(max(0, math.ceil(deadline - now))) + " s"
            mqtt = self.mqtt.state if self.mqtt else "off"
            if mqtt not in ("off", "connecting", "auth", "cert_load", "subscribed",
                            "verify", "no_cert", "handshake", "handshake_no_cert", "tls", "retry"):
                mqtt = "unknown"
            cached = self._status_cache.get(self.selected)
            status = _normalize_status(cached[1]) if cached else {}
            self._annotate_fan_age(status)
            lines = [
                "AnySharik " + PLUGIN_VERSION,
                "Cloud session: " + ("yes" if load_state().get("token") else "no"),
                "Printer selected: " + ("yes" if self.selected else "no"),
                "Printer count: " + str(len(self.printers)),
                "MQTT: " + mqtt,
                "Last MQTT telemetry: " + age(self._last_mqtt),
                "Last HTTP status: " + age(self._last_http),
                "Discovery failures: " + str(self._refresh_failures),
                "Discovery retry: " + delay(self._refresh_retry_at),
                "Status failures: " + str(self._poll_failures),
                "Status retry: " + delay(self._poll_retry_at),
                "Status request in flight: " + ("yes" if self._status_poll is not None else "no"),
                "Camera session: " + ("active" if self._camera_binding else "opening" if self._camera_offer_ticket else "off"),
                "Local snapshots: " + ("yes" if self._native_camera is not None else "no"),
                "Light confirmed: " + ("on" if self._reported_light is True else "off" if self._reported_light is False else "unknown"),
            ]
            for key, label in (("fan_model", "Model fan"), ("fan_aux", "Aux fan"),
                               ("fan_exhaust", "Exhaust fan")):
                value = status.get(key)
                stamp_age = status["fan_age_s"].get(key)
                lines.append(label + ": " + (f"{value}% ({int(stamp_age)} s old)"
                             if value is not None and stamp_age is not None else "unknown"))
            # Event names are assigned by the fixed host-event mapping; never
            # export arbitrary event codes, payloads, paths or exception text.
            lines.append("Host event groups observed: " + str(len(self._host_events)))
            return "\n".join(lines)

    def _post(self, page, payload):
        if not self._closed.is_set() and page is not None:
            page.post_message(payload)

    def check_plugin_update(self, page):
        with self._lock:
            if self._closed.is_set():
                return
            if self._update_pages:
                if page not in self._update_pages:
                    self._update_pages.append(page)
                return
            if time.monotonic() < self._update_next:
                if self._update_known:
                    self._post(page, {"plugin_latest_version": self._update_latest})
                return
            self._update_pages = [page]
            self._update_worker.submit(self._check_plugin_update)

    def _check_plugin_update(self):
        try:
            latest = _fetch_plugin_update()
        except Exception:
            # Offline, denied permission and rate limits must not affect printing.
            with self._lock:
                self._update_next = time.monotonic() + _UPDATE_RETRY
                pages, self._update_pages = self._update_pages, []
                if self._update_known:
                    for page in pages:
                        self._post(page, {"plugin_latest_version": self._update_latest})
            return
        with self._lock:
            self._update_latest = latest
            self._update_known = True
            self._update_next = time.monotonic() + _UPDATE_INTERVAL
            pages, self._update_pages = self._update_pages, []
            for page in pages:
                self._post(page, {"plugin_latest_version": latest})

    def _stop_camera_sessions(self):
        self._stop_native_camera()
        self._camera_binding = None
        self._camera_offer_ticket = None
        session, self._camera_sessions = self._camera_sessions, None
        if session is not None:
            try:
                session.shutdown()
            except Exception:
                _log.warning("Camera shutdown failed", exc_info=False)

    def on_unload(self):
        global _agent
        with self._lock:
            if self._closed.is_set():
                return
            self._closed.set()
            if _agent is self:
                _agent = None
            self.disconnect_printer()
            self._page = None
            self.callbacks.clear()
            self._pending.clear()
            self._status_cache.clear()
            # Camera ownership stays on the UI worker. Previously queued actions
            # become no-ops; cleanup runs after any in-flight camera operation.
            self._ui_worker.submit(self._stop_camera_sessions)
            self._ui_worker.shutdown(wait=False)
            self._poll_worker.shutdown(wait=False, cancel_futures=True)
            self._collection_worker.shutdown(wait=False, cancel_futures=True)
            self._file_preview_marker = None
            self._collection_requested = None
            self._file_snapshot = None
            self._discard_cloud_upload()
            self._file_preview_worker.shutdown(wait=False, cancel_futures=True)
            self._update_pages.clear()
            self._update_worker.shutdown(wait=False, cancel_futures=True)

    def _cb(self, name, fn):
        with self._lock:
            if not self._closed.is_set():
                self.callbacks[name] = fn
        return 0

    def set_on_ssdp_msg_fn(self, fn): return self._cb("ssdp", fn)
    def set_on_local_connect_fn(self, fn): return self._cb("connect", fn)
    def set_on_local_message_fn(self, fn): return self._cb("local_message", fn)
    def set_on_message_fn(self, fn): return self._cb("message", fn)
    def set_on_printer_connected_fn(self, fn): return self._cb("connected", fn)
    def set_on_subscribe_failure_fn(self, fn): return self._cb("failure", fn)
    def set_on_user_message_fn(self, fn): return self._cb("user", fn)
    def set_server_callback(self, fn): return self._cb("server", fn)
    def set_queue_on_main_fn(self, fn): return self._cb("queue", fn)

    def _emit_message(self, dev_id, payload):
        if self._closed.is_set():
            return False
        fn = self.callbacks.get("local_message") or self.callbacks.get("message")
        if not fn:
            return False
        try:
            fn(str(dev_id), json.dumps(payload))
            return True
        except Exception as exc:
            _log.warning("Orca message callback failed (%s)", type(exc).__name__)
            return False

    def _stop_native_camera(self):
        with self._lock:
            relay, self._native_camera = self._native_camera, None
            self._native_camera_binding = None
        if relay is not None:
            relay.close()

    def _current_native_camera(self):
        binding = self._native_camera_binding
        if (self._closed.is_set() or binding is None or self._camera_binding is not binding
                or binding[1] != self.selected or binding[3] != load_state().get("token")):
            return None
        return self._native_camera

    def get_camera_stream_mode(self):
        mode = getattr(orca.printer_agent, "CameraStreamMode", None)
        with self._lock:
            if self._current_native_camera() is not None:
                return getattr(mode, "HTTP_SNAPSHOT", None)
        return getattr(mode, "None_", None)

    def get_camera_url(self):
        with self._lock:
            relay = self._current_native_camera()
            return relay.url if relay is not None else ""

    def native_camera_toggle(self, page, target, data):
        sid = data.get("session_id")
        enabled = data.get("enabled") is True
        message = None
        with self._lock:
            binding = self._camera_binding
            if (self._closed.is_set() or binding is None or binding[0] is not page
                    or binding[1:3] != (target, sid) or target != self.selected
                    or binding[3] != load_state().get("token")):
                return
            self._stop_native_camera()
            mode = getattr(orca.printer_agent, "CameraStreamMode", None)
            if enabled and getattr(mode, "HTTP_SNAPSHOT", None) is None:
                message = "Native snapshots unavailable in this OrcaSlicer version"
            elif enabled:
                try:
                    self._native_camera = SnapshotRelay()
                    self._native_camera_binding = binding
                except (OSError, RuntimeError, PermissionError):
                    message = "Cannot start local camera snapshots"
            active = self._native_camera is not None
        self._post(page, {"native_camera": active, "camera_session_id": sid,
                          "device_id": target, "native_camera_message": message})

    def native_camera_frame(self, page, data):
        with self._lock:
            binding = self._native_camera_binding
            relay = self._current_native_camera()
            if (relay is None or binding[0] is not page
                    or binding[1:3] != (data.get("device_id"), data.get("session_id"))):
                return
            relay.publish(data.get("frame"))

    def get_filament_sync_mode(self):
        mode = getattr(orca.printer_agent, "FilamentSyncMode", None)
        return getattr(mode, "Pull", None)

    def fetch_filament_info(self, dev_id, sync_mode):
        # The host calls this before reading its native material slots.
        # Always read a fresh account-scoped status rather than cached MQTT fragments.
        try:
            pid = int(dev_id)
        except (TypeError, ValueError, OverflowError):
            return False
        token = load_state().get("token", "")
        printer = self._find_printer(pid)
        if self._closed.is_set() or not token or not printer:
            return False
        try:
            raw = CloudApi(token).status(pid)
            if (not isinstance(raw, dict) or str(raw.get("id")) != str(pid)
                    or str(raw.get("device_status")) != "1"):
                return False
            norm = _normalize_status(raw)
            known = ("slots" in norm or "external_spool" in norm
                     or raw.get("multi_color_box") == [])
            if not known:
                return False
            payload = _build_orca_push_status(printer, raw)
            if self._closed.is_set() or token != load_state().get("token"):
                return False
            return self._emit_message(pid, payload)
        except (CloudError, TypeError, ValueError, OverflowError):
            return False

    def on_lifecycle_event(self, event, ctx):
        # Do not keep host-owned context objects or project paths; no IO or UI
        # on lifecycle threads, including slicing.
        name = str(getattr(event, "name", event)).rsplit(".", 1)[-1]
        groups = {"NewProject":"project", "ProjectOpened":"project", "ProjectClosed":"project",
                  "PresetSelected":"preset", "PresetSaved":"preset",
                  "SliceStarted":"slicing", "SlicingJobComplete":"slicing",
                  "GCodeExportFinished":"export", "DeviceSelected":"device",
                  "PrintJobStarted":"print", "PrintJobFinished":"print",
                  "SendJobStarted":"send", "SendJobFinished":"send"}
        if name in groups and not self._closed.is_set():
            with self._lock:
                if not self._closed.is_set():
                    self._host_events[groups[name]] = (name, str(getattr(ctx, "code", ""))[:40])

    def _find_printer(self, printer_id):
        for p in self.printers:
            try:
                if int(p.get("id") or 0) == printer_id:
                    return p
            except (TypeError, ValueError):
                continue
        return None

    def _fetch_printer_status(self, printer_id, force=False):
        printer = self._find_printer(printer_id) or {"id": printer_id}
        cached = self._status_cache.get(printer_id)
        now = time.monotonic()
        if cached and not force and (now - cached[0]) < self.STATUS_CACHE_TTL:
            return printer, cached[1]
        token = load_state().get("token", "")
        if token and printer_id:
            try:
                raw_status = CloudApi(token).status(printer_id)
                with self._lock:
                    if token != load_state().get("token"):
                        return printer, None
                    current = self._status_cache.get(printer_id)
                    if current and current[0] > now:
                        return printer, current[1]
                    self._status_cache[printer_id] = (time.monotonic(), raw_status)
                    return printer, raw_status
            except CloudError:
                _log.warning("Printer status unavailable")
        return printer, None

    def _sync_orca_device(self, dev_id, include_version=True, include_status=True, seq_id="0", force=False):
        try:
            printer_id = int(dev_id or self.selected or 0)
        except (TypeError, ValueError):
            printer_id = int(self.selected or 0)
        if not printer_id:
            return
        printer, raw_status = self._fetch_printer_status(printer_id, force=force)
        if include_version:
            self._emit_message(printer_id, _build_orca_version_msg(printer, raw_status, seq_id=seq_id))
        if include_status and raw_status is not None:
            self._emit_message(printer_id, _build_orca_push_status(printer, raw_status, seq_id=seq_id))

    def start_discovery(self, start, sending):
        with self._lock:
            if self._closed.is_set():
                return False
            if not start:
                self._discovery_generation += 1
                return True
            generation = self._discovery_generation
            if generation not in self._discovery_pending:
                self._discovery_pending.add(generation)
                self._poll_worker.submit(self._discover, generation)
        return True

    def _discover(self, generation):
        try:
            self.refresh(discovery_generation=generation)
        except CloudError:
            pass
        finally:
            with self._lock:
                self._discovery_pending.discard(generation)

    def bind_detect(self, *args): return -1

    def connect_printer(self, params):
        if self._closed.is_set():
            return -1
        try:
            self.refresh()
        except CloudError:
            return -1
        target_id = 0
        try:
            if getattr(params, "dev_id", ""):
                target_id = int(params.dev_id)
        except (TypeError, ValueError):
            target_id = 0
        if not target_id:
            target_id = int(self.selected or 0)
        if not target_id or not self._find_printer(target_id):
            return -1
        if target_id:
            self.select(target_id)
            on_connect = self.callbacks.get("connect")
            if on_connect:
                try:
                    on_connect(0, str(target_id), "")
                except Exception as exc:
                    _log.warning("Connection callback failed (%s)", type(exc).__name__)
            self._sync_orca_device(target_id, include_version=True, include_status=True)
        return 0 if self.printers else -1

    def disconnect_printer(self):
        with self._lock:
            self._stop_native_camera()
            self._camera_binding = None
            self._camera_offer_ticket = None
            old, self.mqtt = self.mqtt, None
            self._device_generation += 1
            self._status_poll = None
            self._preview = None
            self._last_mqtt = self._last_http = None
            self._poll_failures = 0
            self._poll_retry_at = 0.0
            self._mqtt_fields.clear()
            self._reported_light = None
            if old:
                old.stop()
        return 0

    def get_user_selected_machine(self):
        return str(self.selected)

    def set_user_selected_machine(self, dev_id):
        try:
            pid = int(dev_id or 0)
        except (TypeError, ValueError):
            return -1
        self.select(pid)
        return 0

    def check_cert(self): return 0
    def request_bind_ticket(self): return (-1, "")
    def bind(self, *args): return -1
    def unbind(self, *args): return -1
    def ping_bind(self, *args): return -1

    def refresh(self, discovery_generation=None):
        def current():
            return (not self._closed.is_set() and
                    (discovery_generation is None or discovery_generation == self._discovery_generation))
        if not current():
            return []
        state = load_state()
        if not state.get("token"):
            self.printers = []
            return []
        printers = CloudApi(state["token"]).printers()
        with self._lock:
            if not current() or state["token"] != load_state().get("token"):
                return []
            self.printers = printers
        fn = self.callbacks.get("ssdp")
        if fn:
            for p in printers:
                if not current():
                    break
                fn(json.dumps({
                    "dev_name": p.get("name", "Anycubic"),
                    "dev_id": str(p.get("id", 0)),
                    # Orca 2.5 stores SSDP results in localMachineList only.
                    # It requires a nonempty host to invoke connect_printer.
                    "dev_ip": "cloud-universe.anycubic.com",
                    "dev_type": str(p.get("model") or p.get("machine_type") or ""),
                    "dev_signal": "-50",
                    "connect_type": "lan",
                    "bind_state": "free",
                }))
        return self.printers

    def select(self, pid):
        with self._lock:
            if self._closed.is_set():
                return
            pid = int(pid or 0)
            state = load_state()
            state["printer_id"] = pid
            save_state(state)
            if pid != self.selected:
                self.disconnect_printer()
                self.selected = pid

    def _start_mqtt(self, printer):
        pid = int(printer["id"])
        state = load_state()
        machine = str(printer.get("machine_type") or printer.get("machineType") or "printer")
        key = str(printer.get("key") or printer.get("printer_key") or pid)
        with self._lock:
            if self._closed.is_set() or pid != self.selected:
                return False
            old = self.mqtt
            if old and (old.token, old.email, old.machine_type, old.printer_key) == (
                    state.get("token"), state.get("email"), machine, key) and old.thread.is_alive():
                return True
            self.disconnect_printer()
            if not state.get("token") or not state.get("email") or not key:
                return False
            client = MqttTelemetry(state["token"], state["email"], machine, key,
                                   lambda payload: self._mqtt_state(client, pid, payload))
            self.mqtt = client
            client.start()
            return True

    def _light_type(self, pid):
        printer = self._find_printer(pid) or {}
        model = str(printer.get("model") or "").lower()
        return 2 if "kobra s1" in model else 1

    def _mqtt_state(self, client, pid, payload):
        with self._lock:
            if self._closed.is_set() or self.mqtt is not client or self.selected != pid or not isinstance(payload, dict):
                return
            light = _light_report(payload, self._light_type(pid))
            if light is not None:
                self._reported_light = light
                if self._page is not None:
                    self._post(self._page, {"device_id": pid, "light_report": light})
                # A peripheral reply is not a fresh print telemetry sample.
                return
            data = payload.get("data", payload)
            if not isinstance(data, dict):
                return
            # Reports are partial. Acknowledgements and unrelated events must
            # neither clear the HTTP snapshot nor suppress the next poll.
            fields = ("curr_nozzle_temp", "curr_hotbed_temp", "target_nozzle_temp",
                      "target_hotbed_temp", "fan_speed_pct", "aux_fan_speed_pct",
                      "box_fan_level", "light_status", "print_speed_mode")
            # Some print reports carry fan and target values in data.settings.
            # Explicit live fields take precedence, including zero.
            settings = data.get("settings")
            settings = settings if isinstance(settings, dict) else {}
            nested_fields = ("target_nozzle_temp", "target_hotbed_temp", "fan_speed_pct",
                             "aux_fan_speed_pct", "box_fan_level", "print_speed_mode")
            changes = {k: settings[k] for k in nested_fields
                       if _to_number(settings.get(k)) is not None
                       and payload.get("state") == "done"}
            changes.update({k: data[k] for k in fields if _to_number(data.get(k)) is not None})
            job = {k: data[k] for k in ("progress", "curr_layer", "total_layers", "remain_time")
                   if _to_number(data.get(k)) is not None}
            if not changes and not job:
                return
            cached = self._status_cache.get(pid)
            payload = dict(cached[1]) if cached else {}
            if changes:
                params = payload.get("parameter")
                payload["parameter"] = {**params, **changes} if isinstance(params, dict) else changes
            if job:
                if isinstance(payload.get("project"), dict):
                    payload["project"] = {**payload["project"], **job}
                else:
                    payload.update(job)
            self._last_mqtt = time.monotonic()
            for field, value in changes.items():
                self._mqtt_fields[field] = (self._last_mqtt, value)
            self._status_cache[pid] = (self._last_mqtt, payload)
            printer = self._find_printer(pid) or {"id": pid}
            self._emit_message(pid, _build_orca_push_status(printer, payload))
            if self._page is not None:
                status = self._page_status(pid, payload, fetch=False)
                self._annotate_fan_age(status)
                self._post(self._page, {"status": status, "mqtt": True, "device_id": pid})

    def _handle_failure(self, page, token, exc):
        message = {"message": str(exc), "error": True}
        with self._lock:
            if self._closed.is_set() or load_state().get("token") != token:
                return
            if not isinstance(exc, AuthError) and token:
                message.update(auth=True)
            if isinstance(exc, AuthError):
                self._refresh_retry_at = 0.0
                self._refresh_failures = 0
                self.disconnect_printer()
                self.printers = []
                self.selected = 0
                self._status_cache.clear()
                save_state({"token": "", "email": "", "printer_id": 0})
                message.update(auth=False, email="", selected=0, printers=[], refresh_retry=False)
        self._post(page, message)

    def refresh_page(self, page, banner=None, automatic=False):
        with self._lock:
            if self._closed.is_set():
                return
            state = load_state()
            token = state.get("token", "")
            email = state.get("email", "")
            if automatic and (not token or not self._refresh_failures
                              or time.monotonic() < self._refresh_retry_at):
                return
            self._page = page
        try:
            if token:
                CloudApi(token).profile()
            ps = self.refresh() if token else []
        except CloudError as exc:
            with self._lock:
                if self._closed.is_set() or token != load_state().get("token", ""):
                    return
                if isinstance(exc, AuthError) or not token:
                    self._handle_failure(page, token, exc)
                    return
                self._refresh_failures = min(self._refresh_failures + 1, 5)
                delay = min(60, 5 * 2 ** (self._refresh_failures - 1))
                self._refresh_retry_at = time.monotonic() + delay
                # Keep the authenticated session on transient network failures.
                # A page with no selected device must still be able to recover.
                message = {"auth": True, "refresh_retry": True, "retry_after_s": delay, "error": True}
                if not automatic:
                    message["message"] = "Cloud connection unavailable. Retrying automatically."
                self._post(page, message)
            return
        with self._lock:
            if self._closed.is_set() or token != load_state().get("token", ""):
                return
            self._refresh_retry_at = 0.0
            self._refresh_failures = 0
        selected_id = self.selected
        if selected_id and not self._find_printer(selected_id):
            self.select(0)
            selected_id = 0
            banner = "Previous printer unavailable. Select a printer."
        elif not selected_id and ps:
            selected_id = int(ps[0].get("id") or 0)
            self.select(selected_id)

        payload = {
            "auth": bool(token),
            "email": email,
            "refresh_retry": False,
            "selected": selected_id,
            "printers": [],
        }
        chosen = next((p for p in ps if int(p.get("id") or 0) == selected_id), None)
        raw_status = None
        if banner:
            payload["message"] = banner
        if chosen and token:
            if self._start_mqtt(chosen):
                payload["mqtt"] = False
            try:
                with self._lock:
                    generation = self._device_generation
                    started = time.monotonic()
                def current():
                    return (not self._closed.is_set() and selected_id == self.selected
                            and generation == self._device_generation
                            and token == load_state().get("token"))
                raw_status = CloudApi(token).status(selected_id)
                with self._lock:
                    if not current():
                        return
                status = self._page_status(selected_id, raw_status, current=current)
                with self._lock:
                    if not current():
                        return
                    self._last_http = time.monotonic()
                    self._poll_failures = 0
                    self._poll_retry_at = 0.0
                    raw_status = self._merge_http_measurements(raw_status, started)
                    payload["status"] = self._page_status(selected_id, raw_status, fetch=False)
                    if status.get("thumbnail"):
                        payload["status"]["thumbnail"] = status["thumbnail"]
                    self._annotate_fan_age(payload["status"], http_snapshot=True)
                    self._status_cache[selected_id] = (self._last_http, raw_status)
                    payload.update(self._transport(raw_status))
                    payload["printers"] = [
                        _extract_device_info(printer, raw_status if int(printer.get("id") or 0) == selected_id else None)
                        for printer in ps
                    ]
                    self._post(page, payload)
                if self._light_type(selected_id) == 2:
                    try:
                        CloudApi(token).query_light(selected_id)
                    except CloudError:
                        _log.debug("Light status query unavailable")
                return
            except AuthError as exc:
                self._handle_failure(page, token, exc)
                return
            except CloudError as exc:
                payload.update(message=str(exc), error=True)
        else:
            self.disconnect_printer()

        payload["printers"] = [
            _extract_device_info(p, raw_status if chosen and int(p.get("id") or 0) == selected_id else None)
            for p in ps
        ]

        if selected_id == self.selected and token == load_state().get("token", ""):
            self._post(page, payload)
            if chosen and token and self._light_type(selected_id) == 2:
                try:
                    CloudApi(token).query_light(selected_id)
                except CloudError:
                    _log.debug("Light status query unavailable")

    def cancel_file_previews(self, page, request_id):
        with self._lock:
            queued = self._collection_requested
            if queued is not None and queued[0] is page and queued[1] == request_id:
                self._collection_requested = None
            upload = self._cloud_upload
            if upload is not None and upload["page"] is page and upload["request"] == request_id:
                self._discard_cloud_upload()
            snapshot = self._file_snapshot
            if snapshot is not None and snapshot[0] is page and snapshot[1] == request_id:
                self._file_snapshot = None
            marker = self._file_preview_marker
            if marker is not None and marker[0] is page and marker[1] == request_id:
                self._file_preview_marker = None
                if self._file_preview_future is not None:
                    self._file_preview_future.cancel()

    def _load_file_previews(self, marker, token, urls):
        def current():
            return (not self._closed.is_set() and self._file_preview_marker is marker
                    and token == load_state().get("token"))
        # Group exact URLs only within this account-scoped request. Repeated
        # print jobs may share a thumbnail; do not retain signed URLs or images
        # in a cross-request cache.
        grouped = {}
        for index, url in urls:
            grouped.setdefault(url, []).append(index)
        for url, indices in grouped.items():
            if not current():
                return
            try:
                image = project_thumbnail(url)
            except (OSError, ValueError, http.client.HTTPException):
                continue
            if not image:
                continue
            for index in indices:
                if not current():
                    return
                self._post(marker[0], {"file_preview_request": marker[1],
                                       "file_preview_index": index, "file_preview": image})

    def load_print_history(self, page, number, request_id, token, collection="history", query="", requested=None):
        if type(request_id) is not int or not 0 <= request_id <= 2**53 - 1:
            return
        if self._closed.is_set() or not token or token != load_state().get("token"):
            return
        marker = requested if requested is not None else (page, request_id)
        with self._lock:
            if self._closed.is_set() or (requested is not None and self._collection_requested is not requested):
                return
            self._file_preview_marker = marker
            self._discard_cloud_upload()
            self._file_snapshot = None
            if self._file_preview_future is not None:
                self._file_preview_future.cancel()
        def current():
            return (not self._closed.is_set() and self._file_preview_marker is marker
                    and (requested is None or self._collection_requested is requested)
                    and token == load_state().get("token"))
        try:
            api = CloudApi(token)
            if collection == "files" and query:
                history = api.search_cloud_files(query, current)
            elif collection == "history" and query:
                history = api.search_print_history(query, current,
                    lambda name: _normalize_status({"project": {"name": name}})["file"])
            else:
                history = api.cloud_files(number) if collection == "files" else api.print_history(number)
            if not current():
                return
            urls = []
            listed = {}
            for index, entry in enumerate(history["entries"]):
                url = entry.pop("_preview_url", None)
                if url:
                    urls.append((index, url))
                if collection == "files":
                    file_id = entry.pop("_file_id", None)
                    source_page = entry.pop("_source_page", number)
                    if type(file_id) is int and file_id > 0 and entry.get("name"):
                        listed[index] = (file_id, entry["name"], source_page)
                        entry["can_delete"] = True
                        entry["can_print"] = entry["name"].lower().endswith(".gcode")
            for entry in history["entries"] if collection == "history" else []:
                printer_id = entry["printer_id"]
                printer = next((p for p in self.printers if str(p.get("id")) == printer_id), None)
                if printer:
                    entry["printer"] = str(printer.get("name") or "")[:256]
                if entry["name"]:
                    entry["name"] = _normalize_status({"project": {"name": entry["name"]}})["file"]
            if current():
                with self._lock:
                    if collection == "files" and self._file_preview_marker is marker:
                        self._file_snapshot = (page, request_id, token, number, listed)
                self._post(page, {"history": history, "history_request": request_id})
                if urls:
                    with self._lock:
                        if not self._closed.is_set() and self._file_preview_marker is marker:
                            self._file_preview_future = self._file_preview_worker.submit(
                                self._load_file_previews, marker, token, urls)
            # Deliver the file list first. Quota is optional and may be slow.
            if collection == "files" and number == 1 and current():
                try:
                    storage = api.cloud_storage()
                except AuthError:
                    raise
                except CloudError:
                    storage = None
                if current():
                    self._post(page, {"cloud_storage": storage, "storage_request": request_id})
        except CloudError as exc:
            if not current():
                return
            self._post(page, {"history_request": request_id, "history_error":
                              "Unable to load cloud files" if collection == "files" else "Unable to load print history"})
            if isinstance(exc, AuthError):
                self._handle_failure(page, token, exc)

    def delete_listed_file(self, page, request_id, index, token, confirmed=False):
        if type(request_id) is not int or type(index) is not int or confirmed is not True:
            return
        if self._closed.is_set() or not token or token != load_state().get("token"):
            return
        def respond(message, ok=False):
            if not self._closed.is_set() and token == load_state().get("token"):
                self._post(page, {"file_delete_request": request_id,
                                  "file_delete_ok": ok, "file_delete_message": message})
        with self._lock:
            if self._sending_printers or self._cloud_delete_in_progress:
                respond("Cannot verify printer status. File deletion blocked.")
                return
            snapshot = self._file_snapshot
            if (snapshot is None or snapshot[0] is not page or snapshot[1] != request_id
                    or snapshot[2] != token or index not in snapshot[4]):
                snapshot = None
            else:
                file_id, name, number = snapshot[4].pop(index)
                self._cloud_delete_in_progress = True
        if snapshot is None:
            respond("File list changed. Refresh and try again.")
            return
        try:
            api = CloudApi(token)
            # Recheck identity against the live account list before a destructive call.
            entries = api.cloud_files(number)["entries"]
            if not any(e.get("_file_id") == file_id and e.get("name") == name for e in entries):
                respond("File list changed. Refresh and try again.")
                return
            with self._lock:
                if self._closed.is_set() or self._file_snapshot is not snapshot or token != load_state().get("token"):
                    return
            blocker = api.cloud_file_delete_blocker(file_id, name)
            if blocker:
                respond(blocker)
                return
            with self._lock:
                if self._closed.is_set() or self._file_snapshot is not snapshot or token != load_state().get("token"):
                    return
            api.delete_cloud_file(file_id)
            respond("Cloud file deleted.", ok=True)
        except CloudError as exc:
            respond("Deletion not confirmed. Refresh the list before trying again.")
            if isinstance(exc, AuthError):
                self._handle_failure(page, token, exc)
        finally:
            with self._lock:
                self._cloud_delete_in_progress = False

    def _discard_cloud_upload(self):
        upload, self._cloud_upload = self._cloud_upload, None
        if upload is not None:
            try:
                upload["directory"].cleanup()
            except OSError:
                _log.warning("Temporary cloud upload cleanup failed")

    def cloud_upload_message(self, page, action, data, token):
        request_id = data.get("request_id")
        if type(request_id) is not int:
            return

        def current():
            marker = self._file_preview_marker
            return (not self._closed.is_set() and bool(token) and token == load_state().get("token")
                    and marker is not None and marker[0] is page and marker[1] == request_id)

        def reply(**fields):
            if current():
                self._post(page, {"upload_request": request_id, **fields})

        finished = None
        try:
            with self._lock:
                if not current():
                    return
                if action == "upload_begin":
                    snapshot = self._file_snapshot
                    if snapshot is None or snapshot[:3] != (page, request_id, token):
                        raise CloudError("File list changed. Refresh and try again.")
                    if self._cloud_upload is not None:
                        raise CloudError("Another cloud upload is in progress")
                    name, size = data.get("name"), data.get("size")
                    if (not isinstance(name, str) or not 1 <= len(name) <= 180
                            or not name.lower().endswith((".gcode", ".gcode.3mf"))
                            or any(ord(c) < 32 or c in '/\\\\:<>"|?*' for c in name)
                            or name.startswith(".") or name.rstrip(" .") != name
                            or name.split(".",1)[0].upper() in (
                                "CON", "PRN", "AUX", "NUL",
                                *(f"COM{i}" for i in range(1,10)),
                                *(f"LPT{i}" for i in range(1,10)))
                            or type(size) is not int or not 0 < size <= CLOUD_UPLOAD_LIMIT):
                        raise CloudError("Choose a non-empty G-code or sliced G-code.3MF file up to 128 MiB")
                    DATA_DIR.mkdir(parents=True, exist_ok=True)
                    directory = tempfile.TemporaryDirectory(prefix="cloud-upload-", dir=DATA_DIR)
                    path = Path(directory.name) / name
                    try:
                        with path.open("xb"):
                            pass
                    except BaseException:
                        directory.cleanup()
                        raise
                    self._cloud_upload = {"page": page, "request": request_id, "token": token,
                                          "directory": directory, "path": path, "size": size, "offset": 0}
                    reply(upload_offset=0)
                    return

                upload = self._cloud_upload
                if upload is None or (upload["page"], upload["request"], upload["token"]) != (page, request_id, token):
                    raise CloudError("Cloud upload session expired")
                if action == "upload_chunk":
                    encoded, offset = data.get("chunk"), data.get("offset")
                    if (not isinstance(encoded, str) or len(encoded) > CLOUD_UPLOAD_CHUNK * 4 // 3
                            or type(offset) is not int or offset != upload["offset"]):
                        raise CloudError("Invalid cloud upload block")
                    block = base64.b64decode(encoded, validate=True)
                    if not block or len(block) > CLOUD_UPLOAD_CHUNK or offset + len(block) > upload["size"]:
                        raise CloudError("Invalid cloud upload block")
                    with upload["path"].open("ab") as stream:
                        stream.write(block)
                    upload["offset"] += len(block)
                    reply(upload_offset=upload["offset"])
                    return
                if action != "upload_finish" or upload["offset"] != upload["size"]:
                    raise CloudError("Incomplete cloud upload")
                finished, self._cloud_upload = upload, None

            # Never start printing here; this is a persistent cloud upload.
            path = extract_cloud_upload(finished["path"], CLOUD_UPLOAD_LIMIT, lambda: not current())
            CloudApi(token).upload_and_print(0, path, start=False,
                progress=lambda percent, message: reply(upload_progress=percent),
                cancel=lambda: not current())
            reply(upload_done=True, upload_message="File uploaded to Anycubic Cloud.")
        except (CloudError, OSError, ValueError, TypeError) as exc:
            with self._lock:
                upload = self._cloud_upload
                if upload is not None and (upload["page"], upload["request"]) == (page, request_id):
                    self._discard_cloud_upload()
            reply(upload_done=False, upload_message=str(exc) if isinstance(exc, CloudError)
                  else "Cloud upload failed. Refresh the file list before retrying.")
            if isinstance(exc, AuthError):
                self._handle_failure(page, token, exc)
        finally:
            if finished is not None:
                try:
                    finished["directory"].cleanup()
                except OSError:
                    _log.warning("Temporary cloud upload cleanup failed")

    @staticmethod
    def _cloud_material_sources(status):
        try:
            norm = _normalize_status(status)
        except (TypeError, ValueError, OverflowError) as exc:
            raise CloudError("Cannot verify material sources. Refresh and try again.") from exc
        sources = []
        ext = norm.get("external_spool")
        # Older firmware can omit external spool metadata. Preserve the existing
        # manual confirmation path only when no ACE or external status is known.
        if isinstance(ext, dict):
            kind = str(ext.get("type") or "").strip()
            if kind and kind.lower() != "empty":
                sources.append({"slot": -1, "material": kind, "color": ext.get("color") or ""})
        elif not status.get("multi_color_box"):
            sources.append({"slot": -1, "material": "", "color": ""})
        for i, tray in enumerate((norm.get("slots") or [])[:4]):
            kind = str(tray.get("type") or "").strip()
            if kind and kind.lower() != "empty" and tray.get("color"):
                sources.append({"slot": i, "material": kind, "color": tray["color"]})
        return sources

    def cloud_print_sources(self, page, request_id, selection_id, printer_id, token):
        if (type(request_id) is not int or type(selection_id) is not int
                or type(printer_id) is not int or not token):
            return
        snapshot = self._file_snapshot
        def current():
            return (not self._closed.is_set() and self._file_snapshot is snapshot
                    and snapshot is not None and snapshot[0] is page
                    and snapshot[1:3] == (request_id, token) and token == load_state().get("token"))
        if not current():
            return
        payload = {"sources_request": request_id, "sources_selection": selection_id,
                   "sources_printer": printer_id, "sources": []}
        try:
            printer = self._find_printer(printer_id)
            if not printer or printer.get("model") != "Anycubic Kobra S1":
                raise CloudError("Cloud printing currently supports ready G-code for Kobra S1 only.")
            status = CloudApi(token)._require_idle_printer(printer_id)
            if status.get("model") != "Anycubic Kobra S1":
                raise CloudError("Cloud printing currently supports ready G-code for Kobra S1 only.")
            payload["sources"] = self._cloud_material_sources(status)
        except CloudError as exc:
            payload["sources_error"] = str(exc)
            if isinstance(exc, AuthError):
                self._handle_failure(page, token, exc)
        if current():
            self._post(page, payload)

    def print_listed_file(self, page, request_id, index, token, printer_id, slot, confirmed=False, options=None):
        if (type(request_id) is not int or type(index) is not int or type(printer_id) is not int
                or type(slot) is not int or slot not in (-1, 0, 1, 2, 3) or confirmed is not True):
            return
        if self._closed.is_set() or not token or token != load_state().get("token"):
            return

        def respond(message, ok=False):
            if not self._closed.is_set() and token == load_state().get("token"):
                self._post(page, {"file_print_request": request_id, "file_print_ok": ok, "file_print_message": message})

        keys = ("bed_leveling", "flow_calibration", "timelapse")
        if options is None:
            options = {}
        if (not isinstance(options, dict) or any(k not in keys for k in options)
                or any(type(v) is not bool for v in options.values())):
            respond("Invalid cloud print options.")
            return
        options = dict(options)

        with self._lock:
            snapshot = self._file_snapshot
            if (snapshot is None or snapshot[0] is not page or snapshot[1:3] != (request_id, token)
                    or index not in snapshot[4]):
                respond("File list changed. Refresh and try again.")
                return
            file_id, name, source_page = snapshot[4][index]
            printer = self._find_printer(printer_id)
            if not name.lower().endswith(".gcode") or not printer or printer.get("model") != "Anycubic Kobra S1":
                respond("Cloud printing currently supports ready G-code for Kobra S1 only.")
                return
            if self._cloud_delete_in_progress:
                respond("Cloud file deletion is in progress. Please retry.")
                return
            if printer_id in self._sending_printers:
                respond("A file is already being sent to this printer")
                return
            self._sending_printers.add(printer_id)
            snapshot[4].pop(index)

        def current():
            return (not self._closed.is_set() and token == load_state().get("token")
                    and self._file_snapshot is snapshot)

        try:
            api = CloudApi(token)
            entry = next((e for e in api.cloud_files(source_page)["entries"]
                          if e.get("_file_id") == file_id and e.get("name") == name), None)
            if entry is None or not current():
                respond("File list changed. Refresh and try again.")
                return
            material = (entry.get("details") or {}).get("material", "").strip().upper()

            def prepare(status):
                if str(status.get("id")) != str(printer_id) or status.get("model") != "Anycubic Kobra S1":
                    raise CloudError("Cloud printing currently supports ready G-code for Kobra S1 only.")
                source = next((s for s in self._cloud_material_sources(status) if s["slot"] == slot), None)
                if source is None:
                    raise CloudError("Select the installed material source.")
                actual = source["material"].strip().upper()
                if material and actual and actual != material:
                    raise CloudError("ACE material does not match the cloud file." if slot >= 0
                                     else "External spool material does not match the cloud file.")
                params = SimpleNamespace(task_use_ams=slot >= 0, ams_mapping=[slot] if slot >= 0 else [],
                                         task_bed_leveling=options.get("bed_leveling", False),
                                         task_flow_cali=options.get("flow_calibration", False),
                                         task_record_timelapse=options.get("timelapse", False))
                return _build_anycubic_print_options(params, status)

            api.start_cloud_file(printer_id, file_id, name, prepare, current)
            respond("Cloud print started.", ok=True)
        except CloudError as exc:
            # Never retry automatically: a lost response may mean printing started.
            respond(str(exc))
            if isinstance(exc, AuthError):
                self._handle_failure(page, token, exc)
        finally:
            with self._lock:
                self._sending_printers.discard(printer_id)

    def _transport(self, raw):
        live = self._last_mqtt is not None and time.monotonic() - self._last_mqtt < 15
        return {"mqtt": live, "mqtt_state": self.mqtt.state if self.mqtt else "off",
                "poll_retry_after_s": 0,
                "has_ace": bool(raw["multi_color_box"]) if "multi_color_box" in raw else None,
                "motion": can_move(raw), "online": str(raw.get("device_status")) == "1"
                if raw.get("device_status") is not None else None}

    def _page_status(self, pid, raw, fetch=True, current=None):
        status = _normalize_status(raw)
        if pid == self.selected and self._reported_light is not None:
            status["light_on"] = self._reported_light
        if current is not None and not current():
            return status
        project = raw.get("project") if isinstance(raw, dict) else None
        if not isinstance(project, dict) or status["state"] not in ("Preparing", "Printing", "Paused"):
            if fetch:
                self._preview = None
            return status
        cached = self._preview
        task = project.get("task_id")
        if not fetch:
            # MQTT callbacks run under the agent lock. Only reuse a matching HTTP thumbnail.
            if task and cached and cached[0][:2] == (pid, task) and cached[1]:
                status["thumbnail"] = cached[1]
            return status
        url = project.get("img")
        if isinstance(url, str) and url:
            key = (pid, task, url.partition("?")[0])
            if not cached or cached[0] != key or (not cached[1] and time.monotonic() >= cached[2]):
                try:
                    image = project_thumbnail(url)
                except (OSError, ValueError, http.client.HTTPException) as exc:
                    _log.warning("Preview unavailable (%s)", type(exc).__name__)
                    image = ""
                with self._lock:
                    if current is not None and not current():
                        return status
                    cached = self._preview = (key, image, time.monotonic() + 60)
            if cached[1]:
                status["thumbnail"] = cached[1]
        return status

    def _annotate_fan_age(self, status, http_snapshot=False):
        """Report age of each displayed fan value, not age of the last packet."""
        now = time.monotonic()
        ages = {}
        for field, key in (("fan_speed_pct", "fan_model"),
                           ("aux_fan_speed_pct", "fan_aux"),
                           ("box_fan_level", "fan_exhaust")):
            if status.get(key) is None:
                continue
            entry = self._mqtt_fields.get(field)
            stamp = entry[0] if entry is not None else (
                now if http_snapshot else self._last_http)
            if stamp is None or now - stamp >= self.MQTT_FIELD_TTL:
                status.pop(key, None)
                continue
            ages[key] = max(0, now - stamp)
        status["fan_age_s"] = ages

    def _merge_http_measurements(self, raw, started):
        """Under the agent lock, reconcile an HTTP snapshot with MQTT fields."""
        if str(raw.get("device_status")) != "1":
            self._mqtt_fields.clear()
            return raw
        normalized = _normalize_status(raw)
        names = {
            "curr_nozzle_temp": "nozzle", "curr_hotbed_temp": "bed",
            "target_nozzle_temp": "nozzle_target", "target_hotbed_temp": "bed_target",
            "fan_speed_pct": "fan_model", "aux_fan_speed_pct": "fan_aux",
            "box_fan_level": "fan_exhaust", "light_status": "light_on",
            "print_speed_mode": "speed_mode",
        }
        now = time.monotonic()
        overlay = {}
        for key, (stamp, value) in list(self._mqtt_fields.items()):
            # A report arriving during HTTP wins. Otherwise only fill a missing
            # measurement, with a bounded lifetime. Never merge job identity.
            if now - stamp > self.MQTT_FIELD_TTL:
                self._mqtt_fields.pop(key, None)
            elif stamp > started or normalized.get(names.get(key, key)) is None:
                overlay[key] = value
            else:
                self._mqtt_fields.pop(key, None)
        if not overlay:
            return raw
        raw = dict(raw)
        parameters = raw.get("parameter")
        raw["parameter"] = {**(parameters if isinstance(parameters, dict) else {}), **overlay}
        return raw

    def poll_status_for_page(self, page, periodic=False):
        with self._lock:
            if self._closed.is_set():
                return
            token = load_state().get("token", "")
            pid = self.selected
            if not token or not pid:
                return
            now = time.monotonic()
            if periodic:
                if self._status_poll is not None or now < self._poll_retry_at:
                    return
                if self._last_http is not None:
                    live = self._last_mqtt is not None and now - self._last_mqtt < 15
                    if now - self._last_http < (60 if live else 4):
                        return
            # Explicit updates supersede older background requests. A device
            # generation also invalidates A -> B -> A and disconnect/reconnect.
            marker = object()
            self._status_poll = marker
            generation = self._device_generation

        def current():
            return (not self._closed.is_set() and self._status_poll is marker
                    and generation == self._device_generation and pid == self.selected
                    and token == load_state().get("token"))

        try:
            raw_status = CloudApi(token).status(pid)
            with self._lock:
                if not current():
                    return
            status = self._page_status(pid, raw_status, current=current)
            with self._lock:
                if not current():
                    return
                self._last_http = time.monotonic()
                self._poll_failures = 0
                self._poll_retry_at = 0.0
                merged = self._merge_http_measurements(raw_status, now)
                if merged is not raw_status:
                    raw_status = merged
                    status = self._page_status(pid, raw_status, fetch=False)
                self._annotate_fan_age(status, http_snapshot=True)
                self._status_cache[pid] = (self._last_http, raw_status)
                self._emit_message(pid, _build_orca_push_status(self._find_printer(pid) or {"id": pid}, raw_status))
                self._post(page, {"status": status, "device_id": pid,
                                   **self._transport(raw_status)})
        except CloudError as exc:
            with self._lock:
                if not current():
                    return
                if isinstance(exc, AuthError):
                    self._handle_failure(page, token, exc)
                else:
                    self._poll_failures = min(self._poll_failures + 1, 5)
                    delay = min(60, 5 * 2 ** (self._poll_failures - 1))
                    self._poll_retry_at = time.monotonic() + delay
                    message = {"auth": True, "error": True, "device_id": pid,
                               "poll_retry_after_s": delay}
                    # Keep diagnostics visible without a new banner on every retry.
                    if self._poll_failures == 1 or not periodic:
                        message["message"] = str(exc)
                    self._post(page, message)
        finally:
            with self._lock:
                if self._status_poll is marker:
                    self._status_poll = None

    def control(self, action, page=None, target=None):
        state = load_state()
        token = state.get("token", "")
        pid = self.selected if target is None else target
        if not token or not pid:
            if page:
                self._post(page, {"message": "Connect an account and select a printer first.", "error": True})
            return
        try:
            CloudApi(token).control(pid, action)
            if page:
                message = "Print cancelled." if action in ("stop", "cancel") else f"Command '{action}' sent."
                self._post(page, {"message": message, "error": False})
        except CloudError as exc:
            if page:
                self._handle_failure(page, token, exc)

    def set_drying(self, on: bool, target_temp: int = 55, duration_min: int = 480, page=None, target=None):
        state = load_state()
        token = state.get("token", "")
        pid = self.selected if target is None else target
        if not token or not pid:
            if page:
                self._post(page, {"message": "Connect an account and select a printer first.", "error": True})
            return
        try:
            CloudApi(token).set_drying(pid, on, target_temp, duration_min)
            if page:
                msg = f"ACE Pro drying started ({target_temp}°C, {round(duration_min / 60, 1)}h)." if on else "ACE Pro drying stopped."
                self._post(page, {"message": msg, "error": False})
                self.poll_status_for_page(page)
        except CloudError as exc:
            if page:
                self._handle_failure(page, token, exc)

    def set_print_settings(self, settings: dict, page=None, target=None):
        state = load_state()
        token = state.get("token", "")
        pid = self.selected if target is None else target
        if not token or not pid:
            if page:
                self._post(page, {"message": "Connect an account and select a printer first.", "error": True})
            return
        try:
            CloudApi(token).set_print_settings(pid, settings)
            if page:
                self._post(page, {"message": "Print temperature/fan settings updated.", "error": False})
                self.poll_status_for_page(page)
        except CloudError as exc:
            if page:
                self._handle_failure(page, token, exc)

    def set_light(self, on: bool, page=None, target=None):
        state = load_state()
        token = state.get("token", "")
        pid = self.selected if target is None else target
        if not token or not pid:
            if page:
                self._post(page, {"message": "Connect an account and select a printer first.", "error": True})
            return
        try:
            CloudApi(token).set_light(pid, on, light_type=self._light_type(pid))
            with self._lock:
                if page and pid == self.selected and token == load_state().get("token"):
                    self._post(page, {"device_id": pid, "light_command_accepted": True,
                                      "message": "Light command sent. Waiting for printer.", "error": False})
        except CloudError as exc:
            with self._lock:
                if page and pid == self.selected and token == load_state().get("token"):
                    self._post(page, {"device_id": pid, "light_command_accepted": False})
                    self._handle_failure(page, token, exc)

    def set_ace_slot(self, slot_index: int, material_type: str, color_hex: str, page=None, target=None):
        state = load_state()
        token = state.get("token", "")
        pid = self.selected if target is None else target
        if not token or not pid:
            if page:
                self._post(page, {"message": "Connect an account and select a printer first.", "error": True})
            return
        try:
            CloudApi(token).set_ace_slot(pid, slot_index, material_type, _hex_to_rgb(color_hex))
            if page:
                self._post(page, {"message": f"ACE Pro slot {slot_index + 1} updated ({material_type or 'Empty'}).", "error": False})
                self.poll_status_for_page(page)
        except CloudError as exc:
            if page:
                self._handle_failure(page, token, exc)

    def feed_filament(self, action: str, slot_index: int = 0, page=None, target=None):
        state = load_state()
        token = state.get("token", "")
        pid = self.selected if target is None else target
        if not token or not pid:
            if page:
                self._post(page, {"message": "Connect an account and select a printer first.", "error": True})
            return
        try:
            CloudApi(token).feed_filament(pid, action, slot_index)
            if page:
                msg = f"Feeding filament from slot {slot_index + 1}." if action == "feed" else "Retracting filament."
                self._post(page, {"message": msg, "error": False})
        except CloudError as exc:
            if page:
                self._handle_failure(page, token, exc)

    def _send_print(self, params, update_fn, cancel_fn, start=True):
        if self._closed.is_set():
            return -1
        original_cancel = cancel_fn
        state = load_state()
        cancel_fn = lambda: (self._closed.is_set() or state.get("token") != load_state().get("token")
                             or bool(original_cancel and original_cancel()))
        if not state.get("token"):
            return -7002
        try:
            printer_id = int(getattr(params, "dev_id", "") or 0)
        except (TypeError, ValueError):
            return -7002
        if not printer_id:
            printer_id = int(state.get("printer_id") or self.selected or 0)
        if not printer_id or (self.printers and not self._find_printer(printer_id)):
            return -7002
        with self._lock:
            deleting = self._cloud_delete_in_progress
            already_sending = printer_id in self._sending_printers
            if not already_sending and not deleting:
                self._sending_printers.add(printer_id)
        if already_sending or deleting:
            if update_fn:
                update_fn(1, 0, "Cloud file deletion is in progress. Please retry." if deleting
                          else "A file is already being sent to this printer")
            return -1
        tmp = None
        try:
            check_cancel(cancel_fn)
            path, tmp = extract_gcode(params.filename, getattr(params, "plate_index", 0), cancel_fn,
                                      getattr(params, "project_name", ""))
            raw_status = None
            mapping = _parse_ams_mapping(getattr(params, "ams_mapping", None))
            if any(index >= 0 for index in mapping) and getattr(params, "task_use_ams", None) is not False:
                raw_status = CloudApi(state["token"]).status(printer_id)
                if (not isinstance(raw_status, dict) or str(raw_status.get("id")) != str(printer_id)
                        or str(raw_status.get("device_status")) != "1"):
                    raise CloudError("Cannot verify ACE materials for the selected printer")
            task_settings, ams_info = _build_anycubic_print_options(params, raw_status)
            if state["token"] != load_state().get("token"):
                raise CloudError("Cloud account changed. Please retry.")
            CloudApi(state["token"]).upload_and_print(
                printer_id,
                path,
                start,
                lambda p, m: update_fn(1, p, m) if update_fn else None,
                task_settings=task_settings,
                ams_info=ams_info,
                cancel=cancel_fn,
            )
            return 0
        except (OSError, ValueError, TypeError, zipfile.BadZipFile, RuntimeError) as exc:
            _log.warning("Print submission failed (%s)", type(exc).__name__)
            if update_fn:
                update_fn(1, 0, str(exc) if isinstance(exc, CloudError) else "Cannot send G-code")
            return -1
        finally:
            if tmp:
                try:
                    tmp.unlink()
                except OSError:
                    _log.warning("Could not remove temporary G-code")
            with self._lock:
                self._sending_printers.discard(printer_id)

    def start_local_print(self, params, update_fn, cancel_fn):
        # The local agent route still uploads through authenticated Anycubic Cloud.
        if not str(getattr(params, "dev_id", "")).isdecimal() or int(params.dev_id) <= 0:
            return -7002
        return self._send_print(params, update_fn, cancel_fn)

    def start_local_print_with_record(self, params, update_fn, cancel_fn, wait_fn):
        return -7010

    def start_send_gcode_to_sdcard(self, params, update_fn, cancel_fn, wait_fn):
        if getattr(params, "project_name", "") == "verify_job":
            return 0
        return self._send_print(params, update_fn, cancel_fn, start=False)

    def start_print(self, params, update_fn, cancel_fn, wait_fn):
        return self._send_print(params, update_fn, cancel_fn)

    def start_sdcard_print(self, params, update_fn, cancel_fn):
        return -7010

    def _handle_orca_command(self, dev_id="", json_str=""):
        if self._closed.is_set():
            return -1
        try:
            data = json.loads(json_str) if isinstance(json_str, str) and json_str.strip() else {}
        except (TypeError, ValueError):
            data = {}
        if not isinstance(data, dict):
            return 0
        target_id = dev_id or str(self.selected or "")
        info = data.get("info")
        if isinstance(info, dict) and info.get("command") == "get_version":
            self._sync_orca_device(target_id, include_version=True, include_status=False, seq_id=info.get("sequence_id", "0"))
            return 0
        pushing = data.get("pushing")
        if isinstance(pushing, dict) and pushing.get("command") in ("pushall", "start"):
            self._sync_orca_device(target_id, include_version=True, include_status=True, seq_id=pushing.get("sequence_id", "0"))
            return 0
        print_cmd = data.get("print")
        if isinstance(print_cmd, dict):
            cmd = str(print_cmd.get("command") or "").strip().lower()
            if cmd in ("pause", "resume", "stop"):
                token = load_state().get("token", "")
                try:
                    pid = int(target_id or 0)
                except (TypeError, ValueError):
                    pid = 0
                if token and pid:
                    try:
                        CloudApi(token).control(pid, cmd)
                    except CloudError:
                        return -1
        return 0

    def send_message(self, dev_id="", json_str="", *args):
        return self._handle_orca_command(dev_id, json_str)

    def send_message_to_printer(self, dev_id="", json_str="", *args):
        return self._handle_orca_command(dev_id, json_str)


def _native_model_key(value):
    return "".join(c for c in str(value or "").lower() if c.isalnum()).removeprefix("anycubic")


def _native_nozzle(value):
    try:
        diameter = float(value)
        return diameter if math.isfinite(diameter) and 0 < diameter <= 2 else None
    except (TypeError, ValueError, OverflowError):
        return None


def _matching_native_profiles(collection, status):
    model = _native_model_key(status.get("model"))
    diameter = _native_nozzle(status.get("nozzle_diameter"))
    if not model or diameter is None:
        return []
    matches = []
    count = collection.size()
    if count > 10000:
        return []  # Never claim a unique match from a partial catalogue.
    for index in range(1, count):
        preset = collection.preset(index)
        if not preset.is_visible or preset.is_external or preset.is_project_embedded:
            continue
        if _native_model_key(preset.config_value("printer_model")) != model:
            continue
        value = _native_nozzle(preset.config_value("nozzle_diameter"))
        if value is not None and abs(value - diameter) < 0.001:
            matches.append(str(preset.name))
    return list(dict.fromkeys(matches))


def _native_profile_report(status, config):
    """Read-only comparison. Unknown hardware fields never count as matches."""
    model = str(status.get("model") or "")
    preset = str(config.get("printer_model") or "")
    lines = ["Printer / Принтер: " + (model or "?"),
             "Profile / Профиль: " + (preset or "?")]
    if model and preset:
        lines.append("Model matches / Модель совпадает" if _native_model_key(model) == _native_model_key(preset)
                     else "Check printer model / Проверьте модель принтера")
    # Only use a diameter actually reported by the printer.
    raw_nozzle = _native_nozzle(status.get("nozzle_diameter"))
    profile_nozzle = str(config.get("nozzle_diameter") or "")
    lines.append("Nozzle / Сопло: " + (str(raw_nozzle) if raw_nozzle else "?") + " / " + (profile_nozzle or "?"))
    if raw_nozzle and profile_nozzle:
        try:
            diameters = [float(v) for v in profile_nozzle.split(",")]
            if any(abs(v - raw_nozzle) > 0.001 for v in diameters):
                lines.append("Check nozzle diameter / Проверьте диаметр сопла")
        except ValueError:
            pass
    sources = CloudAgent._cloud_material_sources(status)
    loaded = {s["material"].strip().upper() for s in sources if s["material"].strip()}
    requested = {v.strip().strip('"').upper() for v in str(config.get("filament_type") or "").split(";") if v.strip()}
    lines.append("Project / Проект: " + (", ".join(sorted(requested)) or "?"))
    lines.append("Loaded / Загружено: " + (", ".join(sorted(loaded)) or "?"))
    for source in sources:
        name = "External / Внешняя" if source["slot"] == -1 else "ACE " + str(source["slot"] + 1)
        lines.append(name + ": " + (source["material"] or "?") + " " + str(source["color"] or "?"))
    if config.get("filament_colour"):
        lines.append("Project colors / Цвета проекта: " + str(config["filament_colour"])[:256])
    missing = requested - loaded
    if missing and loaded:
        lines.append("Not found / Не найдено: " + ", ".join(sorted(missing)))
    lines.append("Review only; no settings changed. / Настройки не изменены.")
    return "\n".join(lines)


# Optional capabilities are feature-detected; old Orca versions keep Agent + Pages.
_ScriptBase = getattr(getattr(orca, "script", None), "ScriptPluginCapabilityBase", None)
_PipelineBase = getattr(getattr(orca, "slicing", None), "SlicingPipelineCapabilityBase", None)

if _ScriptBase is not None and hasattr(orca, "ExecutionResult"):
    class NativeMaterialSync(_ScriptBase):
        def get_name(self):
            return "AnySharik: Sync ACE"
        def execute(self):
            agent = _agent
            if agent and agent.fetch_filament_info(str(agent.selected), agent.get_filament_sync_mode()):
                return orca.ExecutionResult.success("Materials refreshed / Материалы обновлены")
            return orca.ExecutionResult.skipped("Select an online Anycubic printer / Выберите доступный принтер")

    class NativeProfileCheck(_ScriptBase):
        def get_name(self):
            return "AnySharik: Check print profile"
        def execute(self):
            agent = _agent
            host = getattr(orca, "host", None)
            if not agent or not callable(getattr(host, "preset_bundle", None)):
                return orca.ExecutionResult.skipped("Profile API or printer unavailable / Профили или принтер недоступны")
            try:
                token = load_state().get("token", "")
                pid = agent.selected
                if not token or not agent._find_printer(pid):
                    return orca.ExecutionResult.skipped("Select a printer / Выберите принтер")
                # Copy values immediately; do not retain live preset references.
                config = {k: host.preset_bundle().full_config_value(k)
                          for k in ("printer_model", "nozzle_diameter", "filament_type", "filament_colour")}
                status = CloudApi(token).status(pid)
                if (str(status.get("id")) != str(pid) or str(status.get("device_status")) != "1"
                        or token != load_state().get("token") or agent.selected != pid or agent._closed.is_set()):
                    return orca.ExecutionResult.skipped("Printer changed or offline / Принтер изменился или недоступен")
                return orca.ExecutionResult.success(_native_profile_report(status, config))
            except (CloudError, RuntimeError, TypeError, ValueError):
                return orca.ExecutionResult.skipped("Cannot verify profile / Не удалось проверить профиль")

    class NativeSelectProfile(_ScriptBase):
        def get_name(self):
            return "AnySharik: Select matching printer profile"
        def execute(self):
            agent = _agent
            host = getattr(orca, "host", None)
            ui = getattr(host, "ui", None)
            editor = getattr(getattr(host, "preset", None), "printer", None)
            if (not agent or not callable(getattr(host, "preset_bundle", None))
                    or not callable(getattr(ui, "message", None))
                    or not callable(getattr(editor, "begin_update", None))):
                return orca.ExecutionResult.skipped("Profile selection API unavailable / API выбора профиля недоступен")
            token = load_state().get("token", "")
            pid = agent.selected
            def current():
                return (agent is _agent and not agent._closed.is_set()
                        and agent.selected == pid and token == load_state().get("token"))
            if not token or not agent._find_printer(pid) or not current():
                return orca.ExecutionResult.skipped("Select a printer / Выберите принтер")
            try:
                api = CloudApi(token)
                def live():
                    status = api.status(pid)
                    if (str(status.get("id")) != str(pid) or str(status.get("device_status")) != "1"
                            or not current()):
                        raise CloudError("Printer changed or offline")
                    return status
                status = live()
                if not _native_nozzle(status.get("nozzle_diameter")):
                    return orca.ExecutionResult.skipped("Physical nozzle unknown; select profile manually / Диаметр сопла неизвестен; выберите профиль вручную")
                bundle = host.preset_bundle()
                original = str(bundle.current_printer_preset().name)
                matches = _matching_native_profiles(bundle.printers, status)
                if original in matches:
                    return orca.ExecutionResult.success("Current profile matches / Текущий профиль соответствует")
                if len(matches) != 1:
                    return orca.ExecutionResult.skipped("No unique matching profile / Нет однозначного профиля"
                        + ("\n" + "\n".join(matches[:10]) if matches else ""))
                target = matches[0]
                if ui.message("Select this installed profile? / Выбрать установленный профиль?\n" + target,
                              "AnySharik", "yes_no", "question") != "yes":
                    return orca.ExecutionResult.skipped("Cancelled / Отменено")
                status = live()
                bundle = host.preset_bundle()
                if (str(bundle.current_printer_preset().name) != original
                        or _matching_native_profiles(bundle.printers, status) != [target] or not current()):
                    return orca.ExecutionResult.skipped("Printer or preset changed / Принтер или профиль изменился")
                # Host performs the normal preset selection and unsaved-edits flow.
                # No settings are staged or overwritten.
                editor.begin_update(preset_name=target).commit()
                if str(host.preset_bundle().current_printer_preset().name) != target:
                    return orca.ExecutionResult.skipped("Profile selection not confirmed / Выбор профиля не подтверждён")
                return orca.ExecutionResult.success("Selected / Выбран: " + target)
            except (CloudError, RuntimeError, TypeError, ValueError):
                return orca.ExecutionResult.skipped("Check current profile / Проверьте текущий профиль")

    class NativePrinterOverview(_ScriptBase):
        def get_name(self):
            return "AnySharik: Available printers"
        def execute(self):
            token = load_state().get("token", "")
            if not token:
                return orca.ExecutionResult.skipped("Sign in to Anycubic Cloud / Войдите в Anycubic Cloud")
            try:
                api = CloudApi(token)
                lines = []
                printers = api.printers()
                for printer in printers[:10]:
                    if token != load_state().get("token"):
                        return orca.ExecutionResult.skipped("Account changed / Аккаунт изменился")
                    pid = printer.get("id")
                    try:
                        status = api.status(pid)
                        if (str(status.get("id")) == str(pid) and str(status.get("device_status")) == "1"
                                and str(status.get("is_printing")) in ("0", "1") and not status.get("project")):
                            state = "Ready / Готов"
                        else:
                            state = "Busy or offline / Занят или недоступен"
                    except CloudError:
                        state = "Unknown / Неизвестно"
                    lines.append(str(printer.get("name") or pid)[:128] + ": " + state)
                if len(printers) > 10:
                    lines.append("First 10 printers / Первые 10 принтеров")
                if token != load_state().get("token"):
                    return orca.ExecutionResult.skipped("Account changed / Аккаунт изменился")
                return orca.ExecutionResult.success("\n".join(lines) or "No printers / Нет принтеров")
            except CloudError:
                return orca.ExecutionResult.skipped("Cloud unavailable / Облако недоступно")

    class NativeHistory(_ScriptBase):
        def get_name(self):
            return "AnySharik: Recent prints"
        def execute(self):
            token = load_state().get("token", "")
            if not token:
                return orca.ExecutionResult.skipped("Sign in to Anycubic Cloud / Войдите в Anycubic Cloud")
            try:
                entries = CloudApi(token).print_history(1)["entries"]
                if token != load_state().get("token"):
                    return orca.ExecutionResult.skipped("Account changed / Аккаунт изменился")
                lines = [str(e.get("name") or "?")[:128] + " · " + str(e.get("state") or "?")
                         for e in entries[:10]]
                return orca.ExecutionResult.success("\n".join(lines) or "No jobs / Нет заданий")
            except CloudError:
                return orca.ExecutionResult.skipped("History unavailable / История недоступна")

    class NativeExportInfo(_ScriptBase):
        def get_name(self):
            return "AnySharik: Last export passport"
        def execute(self):
            try:
                path = DATA_DIR / "last_export.json"
                with path.open("rb") as stream:
                    raw = stream.read(65537)
                if len(raw) > 65536:
                    raise ValueError("Passport too large")
                passport = json.loads(raw)
                if not isinstance(passport, dict):
                    raise ValueError("Invalid passport")
                lines = [str(passport.get("name") or "?")[:256],
                         "SHA-256: " + str(passport.get("sha256") or "?")[:64],
                         "Bytes / Байты: " + str(passport.get("size") or "?")]
                for section in ("config", "estimates"):
                    values = passport.get(section)
                    if isinstance(values, dict):
                        lines.extend(str(k)[:64] + ": " + str(v)[:512]
                                     for k, v in list(values.items())[:12])
                return orca.ExecutionResult.success("\n".join(lines))
            except (OSError, ValueError, TypeError):
                return orca.ExecutionResult.skipped("No export passport / Нет паспорта экспорта")

    class NativeDiagnostics(_ScriptBase):
        def get_name(self):
            return "AnySharik: Diagnostics"
        def execute(self):
            agent = _agent
            if not agent or agent._closed.is_set():
                return orca.ExecutionResult.skipped("Agent unavailable / Агент недоступен")
            return orca.ExecutionResult.success(agent.diagnostics_report())

if _PipelineBase is not None and hasattr(orca, "ExecutionResult"):
    class NativeExportPassport(_PipelineBase):
        def get_name(self):
            return "AnySharik: Export passport"
        def execute(self, ctx):
            step = getattr(getattr(orca.slicing, "Step", None), "psGCodePostProcess", None)
            if step is None or ctx.step != step or not ctx.gcode_path:
                return orca.ExecutionResult.success()
            try:
                passport = build_export_passport(ctx.gcode_path, ctx.output_name,
                                                 ctx.config_value, ctx.cancelled)
                passport["orca_version"] = str(ctx.orca_version)[:64]
                save_export_passport(passport)
                return orca.ExecutionResult.success()
            except (OSError, CloudError, RuntimeError, TypeError, ValueError):
                # Optional metadata may never fail a slice/export.
                return orca.ExecutionResult.skipped("Export passport unavailable")


@orca.plugin
class AnySharikPlugin(orca.base):
    def register_capabilities(self):
        profile = LOGIN_PROFILE_DIR
        format_cmd = subprocess.list2cmdline if sys.platform == "win32" else shlex.join
        paths = _browser_paths()
        process_commands = [format_cmd(_login_browser_command(path, profile)) for path in paths]
        process_commands.extend(format_cmd([path, "https://cloud-universe.anycubic.com/"]) for path in paths)
        orca.request_permissions(
            network_http=["https://cloud-universe.anycubic.com", "https://*.amazonaws.com", "https://api.github.com",
                          "https://webrtc2-ap-web-1.agora.io", "https://webrtc2-ap-web-3.agora.io",
                          "https://webrtc2-2.ap.sd-rtn.com", "https://webrtc2-4.ap.sd-rtn.com"],
            network_socket=["mqtt-universe.anycubic.com", "api.github.com", "('127.0.0.1', 19223)", "*.edge.agora.io", "('127.0.0.1', 0)"],
            process=process_commands,
            fs_readwrite=list(dict.fromkeys([str(ROOT / "*"), str(DATA_DIR / "*")])),
            threading=True,
        )
        orca.register_capability(CloudAgent)
        orca.register_capability(CloudPage)
        if _ScriptBase is not None and hasattr(orca, "ExecutionResult"):
            for capability in (NativeMaterialSync, NativeProfileCheck, NativeSelectProfile, NativePrinterOverview,
                               NativeHistory, NativeDiagnostics, NativeExportInfo):
                orca.register_capability(capability)
        if _PipelineBase is not None and hasattr(orca, "ExecutionResult"):
            orca.register_capability(NativeExportPassport)
