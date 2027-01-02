"""Downloads the model of a robot from one fixed commit of MuJoCo Menagerie, and checks every file.

    python env/get_robot.py            the robot of this folder, which env/which_robot.txt names
    python env/get_robot.py panda ur5e gen3 tidybot

No account. The files go into downloads/, which git ignores. Files that are there and right are kept.
"""

import gzip
import hashlib
import sys
import urllib.request
from pathlib import Path

COMMIT = "77fad6025a4c754fafd0ae5954c43881f74e1cf7"
SITE = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{COMMIT}/"
HERE = Path(__file__).resolve().parent
PLACE = HERE.parent / "downloads"
FOLDERS = {"panda": ["franka_emika_panda"], "ur5e": ["universal_robots_ur5e", "robotiq_2f85"], "gen3": ["kinova_gen3", "robotiq_2f85"], "tidybot": ["stanford_tidybot"]}


def wanted(folders):
    lines = (HERE / "robots.sha256").read_text(encoding="utf-8").splitlines()
    files = {name: said for said, name in (line.split(maxsplit=1) for line in lines if line.strip())}
    return {name: said for name, said in files.items() if name.split("/")[0] in folders}


def right(path, said):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == said


def main(kinds):
    files = wanted({folder for kind in kinds for folder in FOLDERS[kind]})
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
            sys.exit(f"{name} is not the file that env/robots.sha256 names")
    print(f"{len(files)} files of {' and '.join(kinds)} are in {PLACE.name}/")


if __name__ == "__main__":
    main(sys.argv[1:] or [(HERE / "which_robot.txt").read_text(encoding="utf-8").strip()])
