"""Downloads the model of the robot, the Franka Emika Panda of MuJoCo Menagerie, at a fixed version into downloads/.

    python env/get_robot.py
"""

import hashlib
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "75baad4273c9baa79bbafd158a96098831a96b3a"
SOURCE = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{VERSION}/franka_emika_panda/"
FOLDER = Path(__file__).resolve().parents[1] / "downloads" / "franka_emika_panda"
DIGEST = "d56b33915ea98eb75778f44b76af996f30847d8c93a98c63d10c09f99ca4f3ad"  # of the names and the contents of all files


def fetch(name):
    path = FOLDER / name
    if not path.exists():
        with urllib.request.urlopen(SOURCE + name, timeout=60) as page:
            data = page.read()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return f"{name} {hashlib.sha256(path.read_bytes()).hexdigest()}\n"


def main():
    told = [fetch("LICENSE"), fetch("panda.xml")]
    meshes = sorted(set(re.findall(r'file="([^"]+)"', (FOLDER / "panda.xml").read_text(encoding="utf-8"))))
    with ThreadPoolExecutor(8) as pool:
        told += pool.map(fetch, [f"assets/{name}" for name in meshes])
    digest = hashlib.sha256("".join(told).encode()).hexdigest()
    if digest != DIGEST:
        raise SystemExit(f"the files in {FOLDER.name} are not the expected ones ({digest}). Delete the folder and start again")
    print(f"{len(told)} files of the Panda are in place")


if __name__ == "__main__":
    main()
