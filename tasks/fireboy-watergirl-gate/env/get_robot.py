"""Downloads the model of the robot from one fixed commit of MuJoCo Menagerie, and checks every file.

    python env/get_robot.py

22 files, 7 MB, no account. They go into downloads/, which git ignores. Files that are there and right are kept.
"""

import hashlib
import sys
import urllib.request
from pathlib import Path

COMMIT = "77fad6025a4c754fafd0ae5954c43881f74e1cf7"
SITE = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{COMMIT}/stanford_tidybot/"
HERE = Path(__file__).resolve().parent
PLACE = HERE.parent / "downloads" / "stanford_tidybot"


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
        with urllib.request.urlopen(SITE + name, timeout=60) as page:
            path.write_bytes(page.read())
        if not right(path, said):
            path.unlink()
            sys.exit(f"{name} is not the file that env/robot.sha256 names")
    print(f"{len(files)} files of the robot are in {PLACE.parent.name}/{PLACE.name}")


if __name__ == "__main__":
    main()
