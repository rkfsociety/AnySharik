from __future__ import annotations

import base64
import json
import logging
import os
import sys
import tempfile
import threading
from pathlib import Path

_lock = threading.RLock()
_volatile_token = ""
_state_cache = None


def _state_stamp():
    try:
        info = STATE_FILE.stat()
    except OSError:
        return None
    return (STATE_FILE, sys.platform, info.st_dev, info.st_ino, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _dpapi(value, decrypt=False):
    """Protect or unprotect only AnySharik's own Cloud token on Windows."""
    import ctypes as c
    from ctypes import wintypes as w

    class Blob(c.Structure):
        _fields_ = [("size", w.DWORD), ("data", c.c_void_p)]

    buf = c.create_string_buffer(value)
    source = Blob(len(value), c.addressof(buf))
    dest = Blob()
    crypt = c.WinDLL("crypt32", use_last_error=True)
    transform = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    if not transform(c.byref(source), None, None, None, None, 1, c.byref(dest)):
        raise c.WinError(c.get_last_error())
    try:
        return c.string_at(dest.data, dest.size)
    finally:
        c.windll.kernel32.LocalFree(c.c_void_p(dest.data))


def _resolve_data_dir(root: Path = None) -> Path:
    """Return persistent plugin data dir outside orca_plugins so updates never wipe state.json."""
    base = root or Path(__file__).resolve().parent
    for parent in base.parents:
        if parent.name == "orca_plugins":
            return parent.parent / "anysharik_cloud_data"
    for parent in base.parents:
        if parent.name == "__whl_extracted__":
            return parent.parent
    return base


def _legacy_state_paths(root: Path) -> list[Path]:
    paths = [root / "state.json"]
    for parent in root.parents:
        if parent.name == "__whl_extracted__":
            paths.insert(0, parent.parent / "state.json")
            break
    return paths


ROOT = Path(__file__).resolve().parent
DATA_DIR = _resolve_data_dir(ROOT)
STATE_FILE = DATA_DIR / "state.json"
LOGIN_PROFILE_DIR = DATA_DIR / "login_profile"


def _read(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except ValueError:
        logging.warning("Invalid session file")
        return False, {}
    if not isinstance(data, dict):
        return False, {}
    protected = "protected_token" in data
    try:
        if protected:
            data["token"] = _dpapi(base64.b64decode(data["protected_token"]), True).decode()
        return protected, {
            "token": str(data.get("token") or ""),
            "email": str(data.get("email") or ""),
            "printer_id": int(data.get("printer_id") or 0),
        }
    except (ValueError, TypeError, OSError, AttributeError):
        logging.warning("Cannot decode local session. Sign in again.")
        return False, {}


def load_state():
    global _state_cache
    with _lock:
        stamp = _state_stamp()
        if stamp is not None and _state_cache is not None and _state_cache[0] == stamp:
            state = _state_cache[1].copy()
            if sys.platform != "win32":
                state["token"] = _volatile_token
            return state
        _state_cache = None
        for path in dict.fromkeys([STATE_FILE, *_legacy_state_paths(ROOT)]):
            record = _read(path)
            if record is None:
                continue
            protected, state = record
            migrate = sys.platform == "win32" and state.get("token") and not protected
            discard_plaintext = sys.platform != "win32" and state.get("token") and not protected
            if discard_plaintext:
                state["token"] = ""
            if state and (path != STATE_FILE or migrate or discard_plaintext):
                save_state(state)
                if path != STATE_FILE and (migrate or discard_plaintext):
                    try:
                        path.unlink(missing_ok=True)
                    except OSError:
                        logging.warning("Cannot remove legacy session after migration")
            # Only cache a validated current file; failed reads and legacy paths
            # remain eligible for recovery. Do not cache a concurrently replaced file.
            if path == STATE_FILE and state and stamp is not None and stamp == _state_stamp():
                _state_cache = (stamp, state.copy())
            if sys.platform != "win32":
                state["token"] = _volatile_token
            return state
        return {"token": _volatile_token if sys.platform != "win32" else "",
                "email": "", "printer_id": 0}


def save_state(state):
    global _volatile_token, _state_cache
    with _lock:
        data = dict(state)
        token = str(data.pop("token", "") or "")
        volatile_token = _volatile_token
        if sys.platform == "win32" and token:
            data["protected_token"] = base64.b64encode(_dpapi(token.encode())).decode()
        elif sys.platform != "win32":
            volatile_token = token
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=STATE_FILE.parent, delete=False) as tmp:
            path = Path(tmp.name)
        try:
            path.write_text(json.dumps(data), encoding="utf-8")
            os.replace(path, STATE_FILE)
            if sys.platform != "win32":
                _volatile_token = volatile_token
            # Reload once after each write to validate the persisted representation.
            _state_cache = None
        finally:
            path.unlink(missing_ok=True)


def save_export_passport(passport):
    """Keep only the latest local export, with no account credentials or source path."""
    with _lock:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=DATA_DIR, delete=False) as tmp:
            path = Path(tmp.name)
        try:
            path.write_text(json.dumps(passport, ensure_ascii=False), encoding="utf-8")
            os.replace(path, DATA_DIR / "last_export.json")
        finally:
            path.unlink(missing_ok=True)
