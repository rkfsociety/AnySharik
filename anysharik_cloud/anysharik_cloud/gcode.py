"""Select and stream one sliced plate from an Orca project."""
import hashlib
import re
import tempfile
import zipfile
import zlib
from pathlib import Path

from .cloud_api import CloudError, check_cancel

MAX_GCODE = 4 * 1024**3


def _copy_plate(stream, out, expected, limit, cancel):
    """Check cancellation and the actual extracted byte count."""
    written = 0
    while True:
        check_cancel(cancel)
        block = stream.read(1024 * 1024)
        if not block:
            break
        written += len(block)
        if written > limit or written > expected:
            raise CloudError("Extracted G-code exceeds the expected size")
        out.write(block)
    if written != expected:
        raise CloudError("Invalid sliced 3MF archive")
    check_cancel(cancel)


def extract_gcode(value, plate=0, cancel=None, project_name=""):
    src = Path(value)
    if src.suffix.lower() != ".3mf":
        return src, None
    path = None
    complete = False
    try:
        check_cancel(cancel)
        with zipfile.ZipFile(src) as archive:
            files = [item for item in archive.infolist()
                     if not item.is_dir() and item.filename.lower().endswith(".gcode")]
            if not files:
                raise CloudError("The 3MF file contains no G-code")
            # Orca can omit the index for a single-plate job.
            index = int(plate or 0)
            matches = [item for item in files if re.fullmatch(
                rf"plate_{index}\.gcode", Path(item.filename).name, re.IGNORECASE)]
            if not index and len(files) == 1:
                matches = files
            if len(matches) != 1:
                raise CloudError(f"Missing or ambiguous G-code for plate {index}")
            item = matches[0]
            if not 0 < item.file_size <= MAX_GCODE:
                raise CloudError("Empty G-code or plate exceeds 4 GiB")
            with archive.open(item) as stream:
                # Keep the per-upload suffix for acknowledgement of repeated prints.
                name = re.sub(r"[^\w .()-]", "_", str(project_name or src.stem).replace("\\", "/").split("/")[-1])
                name = name[:48].strip(" .")
                prefix = f"{name or 'print'}-job-"
                with tempfile.NamedTemporaryFile(prefix=prefix, suffix=".gcode", delete=False) as tmp:
                    path = Path(tmp.name)
                    _copy_plate(stream, tmp, item.file_size, MAX_GCODE, cancel)
        complete = True
        return path, path
    except CloudError:
        raise
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, EOFError, zlib.error) as exc:
        raise CloudError("Invalid sliced 3MF archive") from exc
    finally:
        if path is not None and not complete:
            path.unlink(missing_ok=True)


def extract_cloud_upload(src, limit, cancel=None):
    """Extract one sliced plate from a local .gcode.3mf, preserving the file name."""
    src = Path(src)
    if not src.name.lower().endswith(".gcode.3mf"):
        return src
    check_cancel(cancel)
    target = src.with_suffix("")
    created = False
    complete = False
    try:
        with zipfile.ZipFile(src) as archive:
            members = [item for item in archive.infolist()
                       if not item.is_dir() and item.filename.lower().endswith(".gcode")]
            if len(members) != 1:
                raise CloudError("Choose a sliced 3MF containing exactly one G-code plate")
            member = members[0]
            if not 0 < member.file_size <= limit:
                raise CloudError("Extracted G-code exceeds the upload limit or is empty")
            # No archive-controlled paths are written to disk.
            with archive.open(member) as stream, target.open("xb") as out:
                created = True
                _copy_plate(stream, out, member.file_size, limit, cancel)
        complete = True
        return target
    except CloudError:
        raise
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, EOFError, zlib.error) as exc:
        raise CloudError("Invalid sliced 3MF archive") from exc
    finally:
        if created and not complete:
            target.unlink(missing_ok=True)


def build_export_passport(path, name, config_value, cancel=None, limit=128 * 1024 * 1024):
    """Read only: bounded metadata for an exported plate, never modify the G-code."""
    path = Path(path)
    before = path.stat()
    if not 0 < before.st_size <= limit:
        raise CloudError("Export passport supports files up to 128 MiB")
    digest = hashlib.sha256()
    written = 0
    tail = b""
    with path.open("rb") as stream:
        while True:
            check_cancel(cancel)
            block = stream.read(1024 * 1024)
            if not block:
                break
            written += len(block)
            if written > limit:
                raise CloudError("Export passport size limit exceeded")
            digest.update(block)
            tail = (tail + block)[-65536:]
    after = path.stat()
    if (written != before.st_size or before.st_mtime_ns != after.st_mtime_ns
            or before.st_size != after.st_size):
        raise CloudError("Export changed while calculating passport")
    config = {}
    for key in ("printer_model", "printer_settings_id", "print_settings_id",
                "filament_settings_id", "filament_type", "filament_colour",
                "nozzle_diameter", "layer_height"):
        value = config_value(key)
        if value is not None:
            config[key] = str(value)[:512]
    comments = {}
    for line in tail.decode("utf-8", errors="replace").splitlines():
        key, sep, value = line.partition("=")
        key = key.strip().lstrip(";").strip().lower()
        if sep and key in ("estimated printing time (normal mode)", "filament used [mm]",
                           "filament used [g]", "total filament used [g]"):
            comments[key] = value.strip()[:256]
    return {"name": str(name or path.name).replace(chr(92), "/").rsplit("/", 1)[-1][:256],
            "size": written, "sha256": digest.hexdigest(), "config": config,
            "estimates": comments}
