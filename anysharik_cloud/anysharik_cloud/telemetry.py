from __future__ import annotations

import json
import math
import re
from datetime import datetime

from .cloud_api import CloudError, PRINT_ACTIVE_STATES


def _pick_dict(payload, *keys):
    if not isinstance(payload, dict):
        return {}
    for key in keys:
        nested = payload.get(key)
        if isinstance(nested, dict):
            return nested
    return payload


def _pick_value(sources, *keys):
    for src in sources:
        if not isinstance(src, dict):
            continue
        for key in keys:
            val = src.get(key)
            if val not in (None, ""):
                return val
    return None


def _to_number(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num):
        return None
    return int(num) if num.is_integer() else round(num, 1)


def _format_firmware(value) -> str:
    if isinstance(value, dict):
        value = value.get("firmware_version") or value.get("target_version") or value.get("version") or ""
    text = str(value).strip() if value not in (None, "") else ""
    return text or "-"


def _format_bind_time(value) -> str:
    if value in (None, "", 0, "0"):
        return "-"
    if isinstance(value, (int, float)) or (isinstance(value, str) and value.strip().isdigit()):
        ts = float(value)
        if ts > 1e12:
            ts /= 1000.0
        try:
            return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
        except (OSError, OverflowError, ValueError):
            pass
    return str(value)


def _extract_device_info(printer, raw_status=None):
    """Extract Cloud device metadata (CN, firmware, MAC, ACE, stats) from API payloads."""
    status_data = _pick_dict(raw_status, "data") if isinstance(raw_status, dict) else {}
    base = _pick_dict(raw_status, "base") if isinstance(raw_status, dict) else {}
    sources = (base, status_data, raw_status if isinstance(raw_status, dict) else {}, printer if isinstance(printer, dict) else {})
    cn = _pick_value(sources, "description", "cn", "sn", "device_sn", "key", "printer_key") or printer.get("id")
    firmware = _pick_value(sources, "firmware_version", "version", "fw_version")
    mac = _pick_value(sources, "machine_mac", "mac", "mac_address")
    bind_time = _pick_value(sources, "bind_time", "create_time")
    print_time = _pick_value(sources, "print_totaltime", "print_time")
    filament = _pick_value(sources, "material_used", "filament")
    print_count = _pick_value((printer if isinstance(printer, dict) else {}, base, status_data), "print_count")
    ace_ver_raw = _pick_value(sources, "multi_color_box_version")
    ace_raw = _pick_value(sources, "multi_color_box", "ace", "ams")
    ace_item = ace_ver_raw[0] if isinstance(ace_ver_raw, list) and ace_ver_raw else (
        ace_raw[0] if isinstance(ace_raw, list) and ace_raw else (ace_raw if isinstance(ace_raw, dict) else {})
    )
    ace_fw = _format_firmware(ace_item.get("firmware_version") or ace_item.get("version") or "")
    ace_name = ace_item.get("box_name") or ace_item.get("name") or "ACE Pro"
    online = printer.get("online")
    if online is None:
        online = int(printer.get("device_status") or 0) == 1
    return {
        "id": printer.get("id"),
        "name": printer.get("name"),
        "model": printer.get("model"),
        "online": bool(online),
        "cn": str(cn) if cn not in (None, "") else "-",
        "firmware": _format_firmware(firmware),
        "mac": str(mac) if mac not in (None, "") else "-",
        "bind_time": _format_bind_time(bind_time),
        "print_time": str(print_time).replace("hour", "h ").replace("min", "m") if print_time not in (None, "") else "-",
        "filament": str(filament) if filament not in (None, "") else "-",
        "print_count": str(print_count) if print_count not in (None, "") else "-",
        "ace_name": str(ace_name),
        "ace_firmware": "" if ace_fw == "-" else ace_fw,
        "has_ace": bool(ace_ver_raw or ace_raw),
    }


def _rgb_to_hex(rgb) -> str:
    if isinstance(rgb, list) and len(rgb) >= 3:
        try:
            channels = [int(value) for value in rgb[:3]]
        except (TypeError, ValueError):
            return ""
        if all(0 <= value <= 255 for value in channels):
            return "#" + bytes(channels).hex().upper()
    return ""


def _extract_ace_status(sources):
    ext_raw = _pick_value(sources, "external_shelves")
    ext_spool = None
    if isinstance(ext_raw, dict):
        ext_type = str(ext_raw.get("type") or "").strip()
        ext_spool = {
            "type": ext_type or "Empty",
            "color": "" if not ext_type else _rgb_to_hex(ext_raw.get("color")),
        }

    ace_raw = _pick_value(sources, "multi_color_box")
    ace = ace_raw[0] if isinstance(ace_raw, list) and ace_raw else (ace_raw if isinstance(ace_raw, dict) else None)
    if not isinstance(ace, dict):
        return None, None, ext_spool
    slots = []
    for item in (ace.get("slots") or [])[:4]:
        if not isinstance(item, dict):
            slots.append({})
            continue
        empty = int(item.get("status") or 0) == 4 or not item.get("type")
        slots.append({"type": "Empty" if empty else str(item.get("type")), "color": "" if empty else _rgb_to_hex(item.get("color"))})
    dry_raw = ace.get("drying_status") if isinstance(ace.get("drying_status"), dict) else None
    ace_temp = _to_number(_pick_value((ace, dry_raw or {}), "temp", "curr_temp", "current_temp"))
    drying = None
    if dry_raw is not None or ace_temp is not None:
        dry_obj = dry_raw or {}
        remain = int(dry_obj.get("remain_time") or 0)
        drying = {
            "on": int(dry_obj.get("status") or 0) == 1,
            "target": _to_number(dry_obj.get("target_temp")) or 55,
            "hours": round(remain / 60, 1) if remain else round(int(dry_obj.get("duration") or 480) / 60, 1),
            "remain_min": remain,
        }
        if ace_temp is not None:
            drying["cur"] = ace_temp
    return (slots or None), drying, ext_spool


def _light_value(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("1", "on", "true"):
            return True
        if text in ("0", "off", "false"):
            return False
    return None


def _light_report(payload, light_type):
    """Recognize light query/control replies, not unrelated status fields."""
    if not isinstance(payload, dict) or payload.get("state") != "done":
        return None
    data = payload.get("data")
    if not isinstance(data, dict):
        return None
    reports = data.get("lights")
    if not isinstance(reports, list):
        if payload.get("action") not in ("control", "query") or "brightness" not in data:
            return None
        reports = [data]
    for item in reports:
        if isinstance(item, dict) and str(item.get("type")) == str(light_type):
            value = _light_value(item.get("status"))
            if value is not None:
                return value
    return None


def _normalize_status(payload):
    if not isinstance(payload, dict):
        return {"state": "Idle", "progress": 0, "file": "No active print", "nozzle": None, "bed": None}

    inner = _pick_dict(payload, "data", "status")
    project = inner.get("project") if isinstance(inner.get("project"), dict) else (
        payload.get("project") if isinstance(payload.get("project"), dict) else {}
    )
    parameter = _pick_dict(inner, "parameter")
    if parameter is inner:
        parameter = _pick_dict(payload, "parameter")
    settings = project.get("settings") if isinstance(project.get("settings"), dict) else (
        inner.get("settings") if isinstance(inner.get("settings"), dict) else (
            payload.get("settings") if isinstance(payload.get("settings"), dict) else {}
        )
    )
    ace_raw = _pick_value((inner, payload), "multi_color_box")
    ace_dict = ace_raw[0] if isinstance(ace_raw, list) and ace_raw else (ace_raw if isinstance(ace_raw, dict) else {})
    sources = (inner, parameter, settings, project, ace_dict, payload)

    raw_state = _pick_value(sources, "state", "print_status", "status_text", "device_status", "msg", "status")
    state_map = {"0": "Idle", "1": "Ready", "2": "Offline"}
    if raw_state is None:
        state = "Idle"
    else:
        state_text = str(raw_state).strip()
        state = state_map.get(state_text, state_text) or "Idle"

    # device_status is connectivity. An online device can be preparing a job at 0%.
    job_status = _to_number(project.get("print_status"))
    raw_progress = _pick_value((project, *sources), "progress", "percent", "print_progress")
    progress_num = _to_number(raw_progress)
    progress = max(0, min(100, int(round(progress_num)))) if progress_num is not None else 0
    if job_status in PRINT_ACTIVE_STATES:
        if str(project.get("pause")).lower() in ("1", "true"):
            state = "Paused"
        elif job_status == 9 and not progress_num:
            state = "Preparing"
        else:
            state = "Printing"
    elif job_status == 2:
        state = "Completed"
    elif job_status == 3:
        state = "Stopped"
    elif state in ("Ready", "Idle"):
        # The device's printing flag is independent of connectivity and of
        # the optional project lifecycle fields. A busy printer is not ready
        # merely because the cloud snapshot omits print_status or progress.
        printing_flag = _to_number(_pick_value((inner, payload), "is_printing"))
        if printing_flag == 2 or progress > 0:
            state = "Paused" if str(project.get("pause")).lower() in ("1", "true") else "Printing"

    raw_file = _pick_value((project,), "gcode_name", "name") or _pick_value(
        sources, "file", "filename", "gcode_name", "project_name")
    file_name = str(raw_file) if raw_file not in (None, "") else "No active print"
    file_name = re.sub(r"(?<=.)-(?:anysharik|job)-[a-z0-9_]{8}(?:\.gcode)?$", "", file_name)

    # The agent merges live MQTT measurements into the parameter block.
    # Prefer those values over top-level aliases and sliced job settings.
    measurements = (parameter, inner, settings, project, ace_dict, payload)
    nozzle = _to_number(_pick_value(measurements, "curr_nozzle_temp", "nozzle", "nozzle_temp", "temp_nozzle"))
    nozzle_target = _to_number(_pick_value(measurements, "target_nozzle_temp", "nozzle_target"))
    bed = _to_number(_pick_value(measurements, "curr_hotbed_temp", "bed", "bed_temp", "hotbed_temp"))
    bed_target = _to_number(_pick_value(measurements, "target_hotbed_temp", "bed_target", "target_bed_temp"))
    fan_model = _to_number(_pick_value(measurements, "fan_speed_pct", "model_fan_speed", "fan_model"))
    fan_aux = _to_number(_pick_value(measurements, "aux_fan_speed_pct", "aux_fan_speed", "fan_aux"))
    fan_exhaust = _to_number(_pick_value(measurements, "box_fan_level", "exhaust_fan_speed_pct", "fan_exhaust"))
    curr_layer = _to_number(_pick_value(sources, "curr_layer", "current_layer"))
    total_layers = _to_number(_pick_value(sources, "total_layers", "total_layer"))
    remain_time = _to_number(_pick_value(sources, "remain_time", "remaining_time"))
    speed_mode = _to_number(_pick_value(measurements, "print_speed_mode", "speed_mode"))
    light_raw = _pick_value(measurements, "light_status", "led_status", "camera_light")
    slots, drying, ext_spool = _extract_ace_status((inner, payload))

    result = {
        "state": state,
        "progress": progress,
        "file": file_name,
        "nozzle": nozzle,
        "nozzle_target": nozzle_target,
        "bed": bed,
        "bed_target": bed_target,
    }
    if fan_model is not None:
        result["fan_model"] = max(0, min(100, int(round(fan_model))))
    if fan_aux is not None:
        result["fan_aux"] = max(0, min(100, int(round(fan_aux))))
    if fan_exhaust is not None:
        result["fan_exhaust"] = max(0, min(100, int(round(fan_exhaust))))
    if curr_layer is not None:
        result["curr_layer"] = max(0, int(round(curr_layer)))
    if total_layers is not None:
        result["total_layers"] = max(0, int(round(total_layers)))
    if remain_time is not None:
        result["remain_min"] = max(0, int(round(remain_time)))
    if speed_mode is not None:
        result["speed_mode"] = int(round(speed_mode))
    light_on = _light_value(light_raw)
    if light_on is not None:
        result["light_on"] = light_on
    if slots is not None:
        result["slots"] = slots
    if drying is not None:
        result["drying"] = drying
    if ext_spool is not None:
        result["external_spool"] = ext_spool
    return result


def _color_to_orca_rgba(hex_color: str, empty: bool = False) -> str:
    if empty:
        return "00000000"
    clean = str(hex_color or "").strip().lstrip("#").upper()
    if len(clean) == 6 and all(ch in "0123456789ABCDEF" for ch in clean):
        return clean + "FF"
    if len(clean) == 8 and all(ch in "0123456789ABCDEF" for ch in clean):
        return clean
    return "FFFFFFFF"


def _build_orca_version_msg(printer, raw_status=None, seq_id="0") -> dict:
    info = _extract_device_info(printer or {}, raw_status)
    fw = info.get("firmware") or ""
    if not fw or fw == "-":
        fw = "01.00.00.00"
    sn = info.get("cn") or ""
    if not sn or sn == "-":
        sn = str((printer or {}).get("id") or "0")
    return {
        "info": {
            "command": "get_version",
            "sequence_id": str(seq_id or "0"),
            "module": [
                {
                    "name": "ota",
                    "sw_ver": fw,
                    "hw_ver": "1.0",
                    "sn": sn,
                }
            ],
        }
    }


# OrcaFilamentLibrary's Generic <material> @System filament_id values.
# These are filament family IDs, not printer-specific setting_id values.
# Source: OrcaSlicer/resources/profiles/OrcaFilamentLibrary/filament.
# Do not guess a brand or collapse unknown/composite materials into PLA.
_ORCA_GENERIC_FILAMENT_IDS = {
    "PLA": "OFDSrzZ8", "PETG": "OFYPdQJh", "ABS": "OFY9muEs",
    "ASA": "OFLPAxz3", "TPU": "OFgbpcy9", "PA": "OFg8ndtj",
    "PC": "OFLakOUI", "PVA": "OFDvXujf", "HIPS": "OFsFon5l",
    "PLA-CF": "OFWbdGsC", "PA-CF": "OFQLcbps",
}


def _orca_generic_filament_id(material):
    return _ORCA_GENERIC_FILAMENT_IDS.get(str(material or "").strip().upper(), "")


def _build_orca_push_status(printer, raw_status=None, seq_id="0") -> dict:
    norm = _normalize_status(raw_status) if isinstance(raw_status, dict) else {
        "state": "Idle",
        "progress": 0,
        "file": "No active print",
        "nozzle": None,
        "nozzle_target": None,
        "bed": None,
        "bed_target": None,
    }
    state_low = str(norm.get("state") or "Idle").strip().lower()
    if any(k in state_low for k in ("print", "run", "busy", "preparing")):
        gcode_state = "RUNNING"
    elif "paus" in state_low:
        gcode_state = "PAUSE"
    elif any(k in state_low for k in ("fail", "err")):
        gcode_state = "FAILED"
    elif any(k in state_low for k in ("finish", "done", "complet")):
        gcode_state = "FINISH"
    else:
        gcode_state = "IDLE"

    ext = norm.get("external_spool") if isinstance(norm.get("external_spool"), dict) else None
    ext_type = str((ext or {}).get("type") or "").strip()
    ext_empty = not ext_type or ext_type.lower() == "empty"
    vt_tray = {
        "id": "254",
        "tray_type": "" if ext_empty else ext_type,
        "tray_color": _color_to_orca_rgba((ext or {}).get("color", ""), empty=ext_empty),
        "tray_info_idx": "" if ext_empty else _orca_generic_filament_id(ext_type),
        "nozzle_temp_min": "190",
        "nozzle_temp_max": "260",
        "remain": 0 if ext_empty else 100,
        "k": 0.02,
    }

    print_obj = {
        "command": "push_status",
        "msg": 0,
        "sequence_id": str(seq_id or "0"),
        "gcode_state": gcode_state,
        "mc_percent": int(norm.get("progress") or 0),
        "mc_remaining_time": int(norm.get("remain_min") or 0),
        "nozzle_temper": float(norm["nozzle"]) if norm.get("nozzle") is not None else 0.0,
        "nozzle_target_temper": float(norm["nozzle_target"]) if norm.get("nozzle_target") is not None else 0.0,
        "bed_temper": float(norm["bed"]) if norm.get("bed") is not None else 0.0,
        "bed_target_temper": float(norm["bed_target"]) if norm.get("bed_target") is not None else 0.0,
        "nozzle_diameter": "0.4",
        "wifi_signal": "-50dBm",
        "stg_cur": 0 if gcode_state == "RUNNING" else 255,
        "home_flag": (1 << 8) | (1 << 16),
        "sdcard": True,
        "support_send_to_sd": True,
        "support_bed_leveling": 1,
        "vt_tray": vt_tray,
    }

    if norm.get("curr_layer") is not None:
        print_obj["layer_num"] = norm["curr_layer"]
    if norm.get("total_layers") is not None:
        print_obj["total_layer_num"] = norm["total_layers"]
    if norm.get("file") and norm["file"] != "No active print":
        print_obj["subtask_name"] = norm["file"]
        print_obj["gcode_file"] = norm["file"]
    slots = norm.get("slots")
    if isinstance(slots, list) and slots:
        trays = []
        exist_mask = 0
        first_loaded = None
        for idx, slot in enumerate(slots[:4]):
            s_type = str((slot or {}).get("type") or "").strip()
            s_empty = not s_type or s_type.lower() == "empty"
            if not s_empty:
                exist_mask |= 1 << idx
                if first_loaded is None:
                    first_loaded = idx
            filament_id = "" if s_empty else _orca_generic_filament_id(s_type)
            tray = {
                "id": str(idx),
                "tag_uid": "0000000000000000",
                "tray_type": "" if s_empty else s_type,
                "tray_color": _color_to_orca_rgba((slot or {}).get("color", ""), empty=s_empty),
                "tray_info_idx": filament_id,
                "cols": [_color_to_orca_rgba((slot or {}).get("color", ""), empty=s_empty)],
                "ctype": 1,
                "nozzle_temp_min": "190",
                "nozzle_temp_max": "260",
                "remain": 0 if s_empty else 100,
            }
            # Orca treats presence of the key, even "0", as an unassigned slot.
            if not filament_id:
                tray["tray_slot_placeholder"] = "1"
            trays.append(tray)
        drying = norm.get("drying") if isinstance(norm.get("drying"), dict) else {}
        print_obj["ams"] = {
            "ams": [
                {
                    "id": "0",
                    "info": "0002",
                    "display_name": "ACE Pro",
                    "humidity": "3",
                    "temp": str(drying.get("cur") if drying.get("cur") is not None else 25),
                    "tray": trays,
                }
            ],
            "ams_exist_bits": "1",
            "tray_exist_bits": format(exist_mask, "x"),
            "tray_now": str(first_loaded) if first_loaded is not None else "255",
            "tray_tar": "255",
            "version": 1,
        }

    elif isinstance(raw_status, dict) and any(
            source.get("multi_color_box") == []
            for source in (raw_status, _pick_dict(raw_status, "data", "status"))
            if isinstance(source, dict)):
        # Explicitly absent ACE: clear stale native trays after disconnect.
        print_obj["ams"] = {"ams": [], "ams_exist_bits": "0", "tray_exist_bits": "0",
                            "tray_now": "255", "tray_tar": "255", "version": 1}

    return {"print": print_obj}


def _hex_to_rgb(hex_color: str) -> list[int]:
    clean = str(hex_color or "").strip().lstrip("#")
    if len(clean) >= 6:
        try:
            return [int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16)]
        except ValueError:
            pass
    raise CloudError("Invalid filament color")


def _parse_ams_mapping(raw_mapping) -> list[int]:
    if isinstance(raw_mapping, (list, tuple)):
        items = raw_mapping
    elif isinstance(raw_mapping, str) and raw_mapping.strip():
        try:
            parsed = json.loads(raw_mapping)
            items = parsed if isinstance(parsed, list) else []
        except ValueError:
            items = []
    else:
        items = []
    result = []
    for item in items:
        try:
            result.append(int(item))
        except (TypeError, ValueError):
            result.append(-1)
    return result


def _build_anycubic_print_options(params, raw_status=None):
    bed_leveling = bool(getattr(params, "task_bed_leveling", False)) or int(getattr(params, "auto_bed_leveling", 0) or 0) > 0
    flow_cali = bool(getattr(params, "task_flow_cali", False)) or int(getattr(params, "auto_flow_cali", 0) or 0) > 0
    timelapse = bool(getattr(params, "task_record_timelapse", False))
    task_settings = {
        "ai_detect": 0,
        "camera_timelapse": 1 if timelapse else 0,
        "auto_leveling": 1 if bed_leveling else 0,
        "flow_calibration": 1 if flow_cali else 0,
    }

    use_ams = getattr(params, "task_use_ams", None)
    mapping = _parse_ams_mapping(getattr(params, "ams_mapping", ""))
    ams_info = None
    if mapping and use_ams is not False:
        metadata = getattr(params, "ams_mapping_info", None)
        if isinstance(metadata, str) and metadata.strip():
            try:
                metadata = json.loads(metadata)
            except ValueError as exc:
                raise CloudError("Invalid Orca material mapping metadata") from exc
        if metadata not in (None, "", []):
            if not isinstance(metadata, (list, tuple)) or len(metadata) != len(mapping):
                raise CloudError("Invalid Orca material mapping metadata")
        else:
            metadata = None
        norm = _normalize_status(raw_status) if isinstance(raw_status, dict) else {}
        slots = norm.get("slots") if isinstance(norm.get("slots"), list) else []
        box_mapping = []
        for paint_idx, ams_idx in enumerate(mapping):
            if ams_idx < 0:
                continue
            slot = slots[ams_idx] if ams_idx < len(slots) and isinstance(slots[ams_idx], dict) else {}
            s_type = str(slot.get("type") or "").strip()
            if not s_type or s_type.lower() == "empty":
                raise CloudError(f"ACE slot {ams_idx + 1} is empty or unavailable")
            if metadata is not None:
                item = metadata[paint_idx]
                if not isinstance(item, dict) or type(item.get("ams")) is not int or item["ams"] != ams_idx:
                    raise CloudError("Orca material mapping changed. Confirm it again.")
                required = str(item.get("filamentType") or "").strip().upper()
                if required and required != s_type.upper():
                    raise CloudError(f"ACE slot {ams_idx + 1} material does not match the project")
            if not slot.get("color"):
                raise CloudError(f"Unknown color for ACE slot {ams_idx + 1}")
            color = _hex_to_rgb(slot.get("color", ""))
            box_mapping.append({
                "paint_index": paint_idx,
                "ams_index": ams_idx,
                "paint_color": color,
                "ams_color": color,
                "material_type": s_type,
                "filament_used": 0,
            })
        if box_mapping:
            ams_info = {
                "use_ams": True,
                "ams_box_mapping": box_mapping,
            }

    return task_settings, ams_info
