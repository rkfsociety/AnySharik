"""Small Anycubic Cloud REST client used by the AnySharik Orca plugin."""
from __future__ import annotations

import base64
import hashlib
import logging
import http.client
import json
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = "https://cloud-universe.anycubic.com/p/p/workbench/api"
APP_ID = "f9b3528877c94d5c9c5af32245db46ef"
APP_SECRET = "0cf75926606049a3937f56b0373b99fb"
API_VERSION = "2.0.0.3"

PRINT_ACTIVE_STATES = {1, 4, 5, 6, 7, 9}
PRINT_ACK_TIMEOUT = 30.0
PRINT_ACK_POLL_INTERVAL = 1.0


class CloudError(RuntimeError):
    pass


class AuthError(CloudError):
    pass


def check_cancel(cancel):
    if cancel and cancel():
        raise CloudError("Upload cancelled")


def _chunks(path, size, progress, cancel):
    sent = 0
    last = 10
    with path.open("rb") as stream:
        while sent < size:
            check_cancel(cancel)
            chunk = stream.read(min(size - sent, 1024 * 1024))
            if not chunk:
                raise CloudError("File truncated during upload")
            yield chunk
            sent += len(chunk)
            percent = 10 + sent * 74 // size
            if progress and percent != last:
                progress(percent, "Uploading to Anycubic Cloud")
                last = percent


def _ssl_context():
    return ssl.create_default_context()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def project_thumbnail(url):
    """Fetch only the cloud slice PNG. Never forward account headers or follow redirects."""
    parsed = urllib.parse.urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc != "cloud-slice-prod.s3.us-east-2.amazonaws.com"
            or not parsed.path.lower().endswith(".png")):
        return ""
    opener = urllib.request.build_opener(_NoRedirect)
    with opener.open(url, timeout=4) as response:
        limit = 256 * 1024
        data = response.read(limit + 1)
        if len(data) > limit or not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return ""
        return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def can_move(status):
    return (isinstance(status, dict)
            and status.get("model") == "Anycubic Kobra S1"
            and str(status.get("device_status")) == "1"
            and str(status.get("is_printing")) == "1"
            and not status.get("project")
            and any(isinstance(tool, dict) and tool.get("function_name") == "Moving XYZ-axis"
                    and tool.get("status") == 1 for tool in status.get("tools") or []))


def _file_number(value, integer=False):
    if isinstance(value, bool):
        return None
    try:
        n = float(value)
        if not 0 <= n <= 2**53 - 1 or (integer and not n.is_integer()):
            return None
        return int(n) if integer else n
    except (TypeError, ValueError, OverflowError):
        return None


def _job_name(value):
    name = str(value or "").strip().replace("\\", "/").rsplit("/", 1)[-1].casefold()
    for suffix in (".gcode.3mf", ".gcode", ".3mf"):
        if name.endswith(suffix):
            return name[:-len(suffix)]
    return name


class CloudApi:
    def __init__(self, token: str = ""):
        self.token = token.strip()

    def _headers(self):
        now = str(int(time.time() * 1000))
        nonce = str(uuid.uuid4())
        sig = hashlib.md5((APP_ID + now + API_VERSION + APP_SECRET + nonce + APP_ID).encode()).hexdigest().upper()
        headers = {
            "User-Agent": f"AnycubicSlicerNext/{API_VERSION}",
            "Origin": "https://cloud-universe.anycubic.com",
            "Content-Type": "application/json; charset=UTF-8",
            "XX-Device-Type": "pcf",
            "XX-IS-CN": "0",
            "XX-Nonce": nonce,
            "XX-Signature": sig,
            "XX-Timestamp": now,
            "XX-Version": API_VERSION,
            "XX-LANGUAGE": "US",
        }
        if self.token:
            headers["XX-Token"] = self.token
        return headers

    def request(self, method: str, path: str, body=None, query=None):
        url = ROOT + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(url, data=data, headers=self._headers(), method=method)
        try:
            with urllib.request.urlopen(req, timeout=30, context=_ssl_context()) as response:
                result = json.loads(response.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                raise AuthError("Cloud login expired") from exc
            raise CloudError(f"Cloud HTTP error {exc.code}") from exc
        except (OSError, http.client.HTTPException, ValueError) as exc:
            raise CloudError(f"Cloud request failed: {exc}") from exc
        if not isinstance(result, dict):
            raise CloudError("Cloud returned an invalid response")
        code = result.get("code")
        if str(code) in ("10001", "401"):
            raise AuthError("Cloud login expired")
        if code is not None and str(code) != "1":
            raise CloudError(str(result.get("msg") or result.get("message") or f"Cloud error {code}"))
        return result

    def profile(self):
        return self.request("GET", "/user/profile/userInfo").get("data") or {}

    @classmethod
    def login_with_oauth_code(cls, code: str):
        """Exchange the official Anycubic User Center callback code for a Cloud token."""
        code = code.strip()
        if not code or len(code) > 2048:
            raise CloudError("Invalid Anycubic authorization code")
        client = cls()
        oauth = client.request("GET", "/v3/public/getoauthToken", query={"code": code}).get("data") or {}
        access_token = oauth.get("access_token")
        if not access_token:
            raise CloudError("Anycubic did not return an access token")
        result = client.request("POST", "/v3/public/loginWithAccessToken", {
            "access_token": access_token,
            "device_type": "web",
        }).get("data") or {}
        token = result.get("token")
        if not token:
            raise CloudError("Anycubic did not return a Cloud token")
        user = result.get("user") or {}
        return token, str(user.get("user_email") or user.get("user_nickname") or "")

    def printers(self):
        data = self.request("GET", "/work/printer/getPrinters").get("data") or []
        return [p for p in data if isinstance(p, dict)]

    def status(self, printer_id):
        return self.request("GET", "/v2/printer/info", query={"id": str(printer_id)}).get("data") or {}

    def project_id(self, printer_id):
        data = self.status(printer_id)
        project = data.get("project")
        if not isinstance(project, dict):
            return 0
        for key in ("task_id", "id", "project_id"):
            try:
                value = int(project.get(key) or 0)
            except (TypeError, ValueError):
                continue
            if value > 0:
                return value
        return 0

    def order(self, order_id, printer_id, project_id=0, settings=None, data=None, ams_info=None):
        return self.request("POST", "/work/operation/sendOrder", {
            "order_id": order_id, "printer_id": int(printer_id), "project_id": int(project_id),
            "data": data, "ams_info": ams_info, "settings": settings,
        })

    def open_camera(self, printer_id):
        """Request fresh, single-session Agora credentials for a cloud camera."""
        result = self.request("POST", "/work/operation/sendOrder", {
            "order_id": "1001",
            "printer_id": int(printer_id),
            "shengwang_rtc_support": True,
        })
        data = result.get("data") or {}
        credentials = data.get("shengwang")
        required = ("appid", "channel", "rtc_token", "client_uid")
        if not isinstance(credentials, dict) or any(not credentials.get(key) for key in required):
            raise CloudError("Camera credentials are unavailable. Close the Anycubic app or slicer and retry.")
        return credentials

    def _require_idle_printer(self, printer_id):
        status = self.status(printer_id)
        if (str(status.get("id")) != str(printer_id)
                or str(status.get("device_status")) != "1"
                or str(status.get("is_printing")) not in ("0", "1")
                or status.get("project")):
            raise CloudError("Printer must be online and idle to start a print")
        return status

    def _print_projects(self, page=1):
        if type(page) is not int or not 1 <= page <= 10000:
            raise CloudError("Invalid history page")
        response = self.request("GET", "/work/project/getProjects", query={"page": page, "limit": 20})
        jobs = response.get("data")
        if not isinstance(jobs, list):
            raise CloudError("Cloud returned an invalid print history")
        return jobs

    def _recent_prints(self, printer_id):
        return [job for job in self._print_projects() if isinstance(job, dict)
                and str(job.get("printer_id")) == str(printer_id)]

    def print_history(self, page=1):
        jobs = self._print_projects(page)
        entries = []
        for job in jobs[:20]:
            if not isinstance(job, dict):
                continue
            try:
                status = int(job.get("print_status"))
            except (TypeError, ValueError, OverflowError):
                status = -1
            if status in PRINT_ACTIVE_STATES:
                label = "Paused" if str(job.get("pause")).lower() in ("1", "true") else "Printing"
            else:
                label = {2: "Completed", 3: "Stopped"}.get(status, "Unknown")
            # Whitelist the fields the page needs; never send signed URLs or
            # arbitrary cloud metadata to the WebView.
            def field(key, limit):
                value = job.get(key)
                return str(value)[:limit] if isinstance(value, (str, int, float)) else ""
            entry = {
                "name": field("gcode_name", 512) or field("name", 512),
                "printer_id": field("printer_id", 64),
                "created": field("create_time", 64),
                "state": label,
            }
            thumbnail = job.get("img") or job.get("thumbnail")
            if isinstance(thumbnail, str) and 0 < len(thumbnail) <= 8192:
                entry["_preview_url"] = thumbnail
            entries.append(entry)
        return {"page": page, "entries": entries, "has_more": len(jobs) >= 20 and page < 10000}

    def search_print_history(self, query, current, display_name):
        """Search bounded history pages by the same name shown in the UI."""
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 512:
            raise CloudError("Invalid history search")
        needle = query.strip().lower()
        entries = []
        deadline = time.monotonic() + 30
        for number in range(1, 51):
            if not current():
                raise CloudError("History search cancelled")
            if number > 1 and time.monotonic() >= deadline:
                break
            result = self.print_history(number)
            if not current():
                raise CloudError("History search cancelled")
            for item in result["entries"]:
                name = item.get("name", "")
                if not name or needle not in display_name(name).lower():
                    continue
                # Repeated prints are separate jobs, even when their names match.
                entries.append(dict(item))
                if len(entries) >= 200:
                    return {"page": 1, "entries": entries, "has_more": False, "search_limited": True}
            if not result["has_more"]:
                return {"page": 1, "entries": entries, "has_more": False, "search_limited": False}
        return {"page": 1, "entries": entries, "has_more": False, "search_limited": True}

    def cloud_storage(self):
        data = self.request("POST", "/work/index/getUserStore", {}).get("data")
        if not isinstance(data, dict):
            raise CloudError("Cloud returned invalid storage information")
        used = _file_number(data.get("used_bytes"), integer=True)
        total = _file_number(data.get("total_bytes"), integer=True)
        if used is None or total is None or total == 0:
            raise CloudError("Cloud returned invalid storage capacity")
        return {"used": used, "total": total}

    def cloud_files(self, page=1):
        # Community-documented Anycubic file listing: read-only POST with pagination.
        if type(page) is not int or not 1 <= page <= 10000:
            raise CloudError("Invalid files page")
        response = self.request("POST", "/work/index/files", {"page": page, "limit": 20})
        files = response.get("data")
        if not isinstance(files, list):
            raise CloudError("Cloud returned an invalid file list")
        entries = []
        for item in files[:20]:
            if not isinstance(item, dict):
                continue
            def field(key, limit):
                value = item.get(key)
                return str(value)[:limit] if isinstance(value, (str, int, float)) else ""
            entry = {"name": field("old_filename", 512) or field("filename", 512),
                     "size": _file_number(item.get("size"), integer=True), "created": field("time", 64),
                     "format": field("file_extension", 32)}
            file_id = item.get("id")
            if isinstance(file_id, str) and 0 < len(file_id) <= 16 and file_id.isascii() and file_id.isdecimal():
                file_id = int(file_id)
            if type(file_id) is int and 1 <= file_id <= 2**53 - 1:
                entry["_file_id"] = file_id
            details = {}
            material = field("material_name", 128)
            if material:
                details["material"] = material
            for source, target in (("estimate", "seconds"), ("layer_height", "layer_mm"),
                                   ("supplies_usage", "filament_mm"), ("size_x", "x_mm"),
                                   ("size_y", "y_mm"), ("size_z", "z_mm")):
                value = _file_number(item.get(source), integer=source == "estimate")
                # Zero is used by the cloud for missing slice metadata.
                if value is not None and value > 0:
                    details[target] = value
            if details:
                entry["details"] = details
            thumbnail = item.get("thumbnail")
            if isinstance(thumbnail, str) and 0 < len(thumbnail) <= 8192:
                # Internal only: the agent removes this before posting entries.
                entry["_preview_url"] = thumbnail
            entries.append(entry)
        return {"page": page, "entries": entries, "has_more": len(files) >= 20 and page < 10000}

    def search_cloud_files(self, query, current):
        """Read existing cloud pages, keeping source page for safe file actions."""
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 512:
            raise CloudError("Invalid cloud search")
        needle = query.strip().lower()
        entries, seen = [], set()
        deadline = time.monotonic() + 30
        for number in range(1, 51):
            if not current():
                raise CloudError("Cloud search cancelled")
            if number > 1 and time.monotonic() >= deadline:
                break
            result = self.cloud_files(number)
            if not current():
                raise CloudError("Cloud search cancelled")
            for item in result["entries"]:
                if needle not in item.get("name", "").lower():
                    continue
                file_id = item.get("_file_id")
                if file_id is not None and file_id in seen:
                    continue
                if file_id is not None:
                    seen.add(file_id)
                entries.append(dict(item, _source_page=number))
                if len(entries) >= 200:
                    return {"page": 1, "entries": entries, "has_more": False, "search_limited": True}
            if not result["has_more"]:
                return {"page": 1, "entries": entries, "has_more": False, "search_limited": False}
        return {"page": 1, "entries": entries, "has_more": False, "search_limited": True}

    def cloud_file_delete_blocker(self, file_id, name):
        """Check fresh account-wide printer status before removing a saved file."""
        unknown = "Cannot verify printer status. File deletion blocked."
        active = "This file is used by an active print. File deletion blocked."
        expected = _job_name(name)
        if not expected:
            return unknown
        printers = self.request("GET", "/work/printer/getPrinters").get("data")
        if not isinstance(printers, list):
            return unknown
        seen = set()
        for printer in printers:
            if not isinstance(printer, dict):
                return unknown
            pid = printer.get("id")
            if type(pid) not in (int, str):
                return unknown
            pid = str(pid)
            if not 1 <= len(pid) <= 20 or not pid.isascii() or not pid.isdecimal() or int(pid) <= 0:
                return unknown
            if pid in seen:
                continue
            seen.add(pid)
            status = self.status(pid)
            if not isinstance(status, dict) or str(status.get("id")) != pid:
                return unknown
            project = status.get("project")
            online = str(status.get("device_status")) == "1"
            idle = str(status.get("is_printing")) in ("0", "1")
            if project is None or project == {}:
                if not online or not idle:
                    return unknown
                continue
            if not isinstance(project, dict):
                return unknown
            if str(project.get("print_status")) in ("2", "3") and online and idle:
                continue
            job_name = _job_name(project.get("gcode_name") or project.get("name"))
            if str(project.get("file_id")) == str(file_id) or job_name == expected:
                return active
            if not job_name or not online or str(project.get("print_status")) not in {str(n) for n in PRINT_ACTIVE_STATES}:
                return unknown
        return None

    def delete_cloud_file(self, file_id):
        # The file manager uses a single account-owned cloud file ID, not a
        # printer-local path or a print history ID.
        if type(file_id) is not int or not 1 <= file_id <= 2**53 - 1:
            raise CloudError("Invalid cloud file ID")
        result = self.request("POST", "/work/index/delFiles", {"idArr": [file_id]})
        if str(result.get("code")) != "1" or result.get("data") != "":
            raise CloudError("Cloud did not confirm file deletion")

    def _wait_for_print(self, printer_id, filename, previous_ids=()):
        expected_name = _job_name(filename)
        previous_ids = set(previous_ids)
        deadline = time.monotonic() + PRINT_ACK_TIMEOUT
        while True:
            matching = []
            for job in self._recent_prints(printer_id):
                job_id = job.get("id")
                if job_id in (None, "") or str(job_id) in previous_ids:
                    continue
                name = _job_name(job.get("gcode_name") or job.get("name") or "")
                if not name or name != expected_name:
                    continue
                matching.append(job)
            matching.sort(key=lambda job: str(job.get("create_time") or job.get("id") or ""), reverse=True)
            if matching:
                job = matching[0]
                try:
                    print_status = int(job.get("print_status"))
                except (TypeError, ValueError):
                    print_status = -1
                if print_status == 3:
                    reason = str(job.get("reason") or "unknown")
                    if reason == "10537":
                        raise CloudError("Printer rejected the job: nozzle size mismatch (10537)")
                    raise CloudError(f"Printer cancelled the job (reason {reason})")
                if print_status in PRINT_ACTIVE_STATES or print_status == 2:
                    return job

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise CloudError("Cloud accepted the print order, but the printer did not report an active job")
            time.sleep(min(PRINT_ACK_POLL_INTERVAL, remaining))

    def _send_cloud_order(self, printer_id, file_id, merged_settings, ams_info):
        self.request("POST", "/work/operation/sendOrder", {
            "order_id": 1, "printer_id": int(printer_id), "project_id": 0,
            "data": {"filetype": 0, "file_key": "", "file_name": "", "file_id": int(file_id),
                     "hollow_param": None, "task_settings": merged_settings, "is_delete_file": 0,
                     "matrix": "", "project_type": 1, "punching_param": None,
                     "slice_param": None, "slice_size": None, "template_id": 0},
            "ams_info": ams_info, "settings": None,
        })

    def start_cloud_file(self, printer_id, file_id, name, prepare, current):
        # A saved file uses the same order as a fresh upload, but never deletes it.
        if type(file_id) is not int or not 1 <= file_id <= 2**53 - 1:
            raise CloudError("Invalid cloud file ID")
        status = self._require_idle_printer(printer_id)
        task_settings, ams_info = prepare(status)
        previous_ids = {str(job["id"]) for job in self._recent_prints(printer_id)
                        if job.get("id") not in (None, "")}
        # Recheck idle state and the selected material immediately before sending.
        status = self._require_idle_printer(printer_id)
        task_settings, ams_info = prepare(status)
        if not current():
            raise CloudError("Cloud account or file list changed. Please retry.")
        self._send_cloud_order(printer_id, file_id, task_settings, ams_info)
        return self._wait_for_print(printer_id, name, previous_ids)

    def upload_and_print(self, printer_id, path: Path, start=True, progress=None, task_settings=None, ams_info=None, cancel=None):
        check_cancel(cancel)
        size = path.stat().st_size
        if not size:
            raise CloudError("Empty G-code")
        if start:
            self._require_idle_printer(printer_id)
        lock = self.request("POST", "/v2/cloud_storage/lockStorageSpace", {
            "size": size, "name": path.name, "is_temp_file": int(start),
        }).get("data") or {}
        lock_id, upload_url = lock.get("id"), lock.get("preSignUrl")
        if not lock_id or not upload_url:
            raise CloudError("Cloud did not provide an upload URL")
        keep_cloud_file = False
        try:
            if progress: progress(10, "Uploading to Anycubic Cloud")
            data = _chunks(path, size, progress, cancel)
            req = urllib.request.Request(upload_url, data=data, method="PUT", headers={"Content-Length": str(size)})
            try:
                with urllib.request.urlopen(req, timeout=180, context=_ssl_context()):
                    pass
            except (OSError, http.client.HTTPException) as exc:
                raise CloudError("G-code upload failed") from exc
            finally:
                data.close()
            check_cancel(cancel)
            if progress: progress(85, "Registering file")
            file_data = self.request("POST", "/v2/profile/newUploadFile", {"user_lock_space_id": int(lock_id)}).get("data") or {}
            file_id = file_data.get("id")
            if not file_id:
                raise CloudError("Cloud did not register the uploaded file")
            keep_cloud_file = not start
            if start:
                if progress: progress(95, "Starting print")
                merged_settings = {"ai_detect": 0, "camera_timelapse": 0}
                if isinstance(task_settings, dict):
                    merged_settings.update(task_settings)
                check_cancel(cancel)
                self._require_idle_printer(printer_id)
                previous_ids = {str(job["id"]) for job in self._recent_prints(printer_id)
                                if job.get("id") not in (None, "")}
                check_cancel(cancel)
                # A lost response may mean the printer already received the order.
                # Preserve the registered file instead of deleting a possible active job.
                keep_cloud_file = True
                self._send_cloud_order(printer_id, file_id, merged_settings, ams_info)
                if progress: progress(97, "Waiting for printer")
                self._wait_for_print(printer_id, path.name, previous_ids)
        finally:
            try:
                self.request("POST", "/v2/cloud_storage/unlockStorageSpace", {
                    "id": int(lock_id), "is_delete_cos": 0 if keep_cloud_file else 1,
                })
            except CloudError:
                logging.warning("Cloud storage unlock failed")
        if progress: progress(100, "Done")

    def move_axis(self, printer_id, axis, distance, current):
        # Printer orders use a string ID and omit project_id, unlike print jobs.
        if axis not in ("X", "Y", "Z", "XY") or type(distance) is not int or abs(distance) not in (0, 1, 5, 15, 50):
            raise CloudError("Invalid axis command")
        if axis == "XY" and distance:
            raise CloudError("Invalid axis command")
        status = self.status(printer_id)
        if not current() or not can_move(status) or str(status.get("id")) != str(printer_id):
            raise CloudError("Axis control requires an idle, connected Kobra S1")
        response = self.request("POST", "/work/operation/sendOrder", {
            "order_id": "201", "printer_id": int(printer_id),
            "data": {"axis": ("X", "Y", "Z", "XY").index(axis) + 1,
                     "move_type": 2 if distance == 0 else int(distance > 0),
                     "distance": abs(distance)},
        })
        if response.get("data") is None:
            raise CloudError("Motion was not acknowledged. Check the printer.")
        return response

    def control(self, printer_id, action):
        if action in ("cancel", "stop"):
            return self.cancel_print(printer_id)
        ids = {"pause": 2, "resume": 3}
        if action not in ids:
            raise CloudError("Unsupported printer action")
        project_id = self.project_id(printer_id)
        if not project_id:
            raise CloudError("There is no active print to control")
        return self.order(ids[action], printer_id, project_id)

    def cancel_print(self, printer_id):
        status = self.status(printer_id)
        project = status.get("project") if isinstance(status.get("project"), dict) else {}
        if str(status.get("device_status")) != "1":
            raise CloudError("Printer is offline; cancellation was not sent")
        if status.get("id") is not None and str(status.get("id")) != str(printer_id):
            raise CloudError("Cloud returned a different printer; cancellation was not sent")
        try:
            task_id = int(project.get("task_id") or project.get("id") or project.get("project_id") or 0)
        except (TypeError, ValueError):
            task_id = 0
        if not task_id:
            raise CloudError("There is no active print to cancel")
        try:
            print_status = int(project.get("print_status"))
        except (TypeError, ValueError):
            print_status = None
        if (print_status is not None and print_status not in PRINT_ACTIVE_STATES
                or print_status is None and str(status.get("is_printing")) in ("0", "1")):
            raise CloudError("There is no active print to cancel")

        self.order(4, printer_id, task_id)
        deadline = time.monotonic() + 20.0
        while True:
            result = self.request("GET", "/work/project/getProjects", query={"page": 1, "limit": 20})
            jobs = result.get("data") or []
            job = next((item for item in jobs if isinstance(item, dict)
                        and str(item.get("printer_id")) == str(printer_id)
                        and str(item.get("id")) == str(task_id)), None)
            if job:
                try:
                    state = int(job.get("print_status"))
                except (TypeError, ValueError):
                    state = -1
                if state == 3:
                    return job
                if state == 2:
                    raise CloudError("The print finished before cancellation was confirmed")

            latest = self.status(printer_id)
            latest_project = latest.get("project") if isinstance(latest.get("project"), dict) else {}
            try:
                latest_task_id = int(latest_project.get("task_id") or latest_project.get("id")
                                     or latest_project.get("project_id") or 0)
            except (TypeError, ValueError):
                latest_task_id = 0
            if latest_task_id == task_id:
                try:
                    latest_state = int(latest_project.get("print_status"))
                except (TypeError, ValueError):
                    latest_state = -1
                if latest_state == 3:
                    return latest_project
                if latest_state == 2:
                    raise CloudError("The print finished before cancellation was confirmed")

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise CloudError("Cloud accepted cancellation, but the printer still reports the active job")
            time.sleep(min(1.0, remaining))

    def set_drying(self, printer_id, on: bool, target_temp: int = 55, duration_min: int = 480, box_id: int = 0):
        temp = max(25, min(60, int(target_temp)))
        duration = max(30, min(1440, int(duration_min))) if on else 0
        payload = {
            "multi_color_box": [{
                "id": int(box_id),
                "drying_status": {
                    "status": 1 if on else 0,
                    "target_temp": temp,
                    "duration": duration,
                    "remain_time": None,
                },
            }],
        }
        return self.order(1207, printer_id, 0, data=payload)

    def set_print_settings(self, printer_id, settings: dict):
        allowed = (
            "target_nozzle_temp",
            "target_hotbed_temp",
            "fan_speed_pct",
            "aux_fan_speed_pct",
            "box_fan_level",
            "print_speed_mode",
        )
        clean = {k: int(v) for k, v in (settings or {}).items() if k in allowed and v is not None}
        if not clean:
            raise CloudError("No supported print settings specified")
        pid = self.project_id(printer_id)
        if not pid:
            raise CloudError("Cloud API allows changing temperatures and fans only during an active print")
        return self.order(6, printer_id, pid, data={"settings": clean})

    def set_light(self, printer_id, on: bool, light_type: int = 1):
        pid = self.project_id(printer_id)
        payload = {
            "type": int(light_type),
            "status": 1 if on else 0,
            "brightness": 100 if on else 0,
        }
        return self.order(1233, printer_id, pid, data=payload)

    def query_light(self, printer_id):
        return self.order(1232, printer_id, 0)

    def set_ace_slot(self, printer_id, slot_index: int, material_type: str, color_rgb: list[int], box_id: int = 0):
        idx = int(slot_index)
        if idx < 0 or idx > 3:
            raise CloudError("Invalid ACE Pro slot index")
        rgb = [max(0, min(255, int(c))) for c in (color_rgb or [255, 255, 255])[:3]]
        while len(rgb) < 3:
            rgb.append(255)
        payload = {
            "multi_color_box": [{
                "id": int(box_id),
                "slots": [{
                    "index": idx,
                    "type": str(material_type or "PLA"),
                    "color": rgb,
                }],
            }],
        }
        return self.order(1211, printer_id, 0, data=payload)

    def feed_filament(self, printer_id, action: str, slot_index: int = 0, box_id: int = 0):
        act = str(action or "").strip().lower()
        if act == "feed":
            feed_type = 1
            idx = int(slot_index)
            if idx < 0 or idx > 3:
                raise CloudError("Select an ACE Pro slot (1-4) to feed")
        elif act == "retract":
            feed_type = 2
            idx = -1
        else:
            raise CloudError("Unsupported filament action")
        payload = {
            "multi_color_box": [{
                "id": int(box_id),
                "feed_status": {
                    "slot_index": idx,
                    "type": feed_type,
                },
            }],
        }
        return self.order(1208, printer_id, 0, data=payload)
