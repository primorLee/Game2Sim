"""Downloads the model of the robot from one fixed commit of MuJoCo Menagerie, and checks every file.

    python env/get_robot.py

69 files, 34 MB (5 MB on the way, because they are sent compressed), no account. They go into downloads/, which git ignores. Files that are there and right are kept.
"""

import gzip
import hashlib
import sys
import urllib.request
from pathlib import Path

COMMIT = "77fad6025a4c754fafd0ae5954c43881f74e1cf7"
SITE = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{COMMIT}/franka_emika_panda/"
HERE = Path(__file__).resolve().parent
PLACE = HERE.parent / "downloads" / "franka_emika_panda"


def wanted():
    lines = (HERE / "robot.sha256").read_text(encoding="utf-8").splitlines()
    return {name: said for said, name in (line.split(maxsplit=1) for line in lines if line.strip())}


def right(path, said):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == said


def main():
    files = wanted()
    for name, said in files.items():
        path = PLACE / name
        if right(path, said):
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(SITE + name, headers={"Accept-Encoding": "gzip"}), timeout=60) as page:
            data = page.read()
            path.write_bytes(gzip.decompress(data) if page.headers.get("Content-Encoding") == "gzip" else data)
        if not right(path, said):
            path.unlink()
            sys.exit(f"{name} is not the file that env/robot.sha256 names")
    print(f"{len(files)} files of the robot are in {PLACE.parent.name}/{PLACE.name}")


if __name__ == "__main__":
    main()
