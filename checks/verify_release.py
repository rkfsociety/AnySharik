"""Validate an Orca Cloud release and run offline tests against its wheel."""
import base64
import csv
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path

PROJECT = Path("anysharik_cloud")
DESCRIPTION = PROJECT / "README.md"


def check_description():
    text = DESCRIPTION.read_text(encoding="utf-8")
    root = Path("README.md").read_text(encoding="utf-8")
    image = "https://raw.githubusercontent.com/rkfsociety/AnySharik/main/anysharik_cloud/panel.png"
    if root.replace("](anysharik_cloud/panel.png)", "](" + image + ")") != text:
        raise ValueError("GitHub README and OrcaCloud description are out of sync")
    if not (PROJECT / "panel.png").is_file():
        raise ValueError("Missing README preview")
    if not 100 <= len(text.strip()) <= len(text) <= 10_000:
        raise ValueError("Public plugin descriptions require 100 to 10000 characters")
    for image in re.findall(r"!\[[^]]*\]\(([^)]+)\)", text):
        if not image.startswith("https://") and not (DESCRIPTION.parent / image).is_file():
            raise ValueError(f"Missing listing image: {image}")


def check_wheel(dist, version, target):
    wheels = list(dist.glob("*.whl"))
    expected = dist / f"anysharik-{version}-py3-none-any.whl"
    if wheels != [expected] or expected.stat().st_size > 100_000_000:
        raise ValueError(f"Expected only {expected}, at most 100 MB")
    info = f"anysharik-{version}.dist-info"
    with zipfile.ZipFile(expected) as wheel:
        names = wheel.namelist()
        files = {f"anysharik_cloud/{p.name}": p for p in (PROJECT / "anysharik_cloud").glob("*.py")}
        license_file = PROJECT / "anysharik_cloud" / "THIRD_PARTY_LICENSES.txt"
        if license_file.exists():
            files["anysharik_cloud/THIRD_PARTY_LICENSES.txt"] = license_file
        if len(names) != len(set(names)) or any(
            name not in files and not re.fullmatch(re.escape(info) + r"/[\w.-]+", name)
            for name in names
        ):
            raise ValueError("Unexpected or duplicate file in plugin wheel")
        for name, source in files.items():
            if wheel.read(name) != source.read_bytes():
                raise ValueError(f"Stale module: {name}")
        metadata = BytesParser().parsebytes(wheel.read(f"{info}/METADATA"))
        if metadata["Name"].lower() != "anysharik" or metadata["Version"] != version:
            raise ValueError("Incorrect wheel metadata")
        if "Tag: py3-none-any" not in wheel.read(f"{info}/WHEEL").decode().splitlines():
            raise ValueError("Expected a universal Python wheel")
        record = f"{info}/RECORD"
        rows = list(csv.reader(wheel.read(record).decode().splitlines()))
        if sorted(row[0] for row in rows) != sorted(names):
            raise ValueError("Incomplete wheel RECORD")
        for name, digest, size in rows:
            if name == record:
                continue
            content = wheel.read(name)
            actual = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode().rstrip("=")
            if digest != "sha256=" + actual or size != str(len(content)):
                raise ValueError(f"Invalid wheel RECORD entry: {name}")
        wheel.extractall(target)


if __name__ == "__main__":
    version = tomllib.loads((PROJECT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    check_description()
    with tempfile.TemporaryDirectory() as tmp:
        check_wheel(Path(sys.argv[1]), version, Path(tmp))
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "checks", "-v"],
                       env=dict(os.environ, ANYSHARIK_TEST_ROOT=tmp), check=True)
