"""Retrieve just the robot XML and meshes from the pinned mjlab wheel."""

import hashlib
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / "downloads"
MODEL = ROOT / "g1.xml"
WHEEL = ROOT / "mjlab-1.6.2-py3-none-any.whl"
SHA256 = "90782574a093d928ec3716188957cfaa43bc222820207caeb9a831a5947c2bba"
FOLDER = "mjlab/asset_zoo/robots/unitree_g1/xmls/"


def fetch():
    ROOT.mkdir(exist_ok=True)
    if not WHEEL.exists():
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "download",
                "--no-deps",
                "--only-binary=:all:",
                "-d",
                str(ROOT),
                "mjlab==1.6.2",
            ],
            check=True,
        )
    if hashlib.sha256(WHEEL.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Unexpected mjlab wheel digest")
    with ZipFile(WHEEL) as archive:
        for name in archive.namelist():
            if name.startswith(FOLDER) and name.endswith((".xml", ".STL")):
                dest = ROOT / name[len(FOLDER) :]
                dest.parent.mkdir(exist_ok=True)
                dest.write_bytes(archive.read(name))
    print("G1 ready")


if __name__ == "__main__":
    fetch()
