"""Select and stream one sliced plate from an Orca project."""
import re
import tempfile
import zipfile
from pathlib import Path

from .cloud_api import CloudError, check_cancel

MAX_GCODE = 4 * 1024**3


def extract_gcode(value, plate=0, cancel=None, project_name=""):
    src = Path(value)
    if src.suffix.lower() != ".3mf":
        return src, None
    with zipfile.ZipFile(src) as archive:
        files = [item for item in archive.infolist() if item.filename.lower().endswith(".gcode")]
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
            tmp = tempfile.NamedTemporaryFile(prefix=prefix, suffix=".gcode", delete=False)
            path = Path(tmp.name)
            try:
                with tmp:
                    while True:
                        check_cancel(cancel)
                        chunk = stream.read(1024 * 1024)
                        if not chunk:
                            break
                        tmp.write(chunk)
            except BaseException:
                path.unlink(missing_ok=True)
                raise
        return path, path


def extract_cloud_upload(src, limit, cancel=None):
    """Extract one sliced plate from a local .gcode.3mf, preserving the file name."""
    src = Path(src)
    if not src.name.lower().endswith(".gcode.3mf"):
        return src
    check_cancel(cancel)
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
            target = src.with_suffix("")
            written = 0
            with archive.open(member) as stream, target.open("xb") as out:
                while True:
                    check_cancel(cancel)
                    block = stream.read(1024 * 1024)
                    if not block:
                        break
                    written += len(block)
                    if written > limit:
                        raise CloudError("Extracted G-code exceeds the upload limit or is empty")
                    out.write(block)
                if written != member.file_size:
                    raise CloudError("Invalid sliced 3MF archive")
            return target
    except CloudError:
        raise
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, EOFError) as exc:
        raise CloudError("Invalid sliced 3MF archive") from exc
