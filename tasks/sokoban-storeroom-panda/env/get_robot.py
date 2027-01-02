"""Downloads the models of MuJoCo Menagerie that the robot is made of, at a fixed version, into downloads/: the base of the Stanford TidyBot and the Franka Panda.

    python env/get_robot.py
"""

import hashlib
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "75baad4273c9baa79bbafd158a96098831a96b3a"
SOURCE = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{VERSION}/"
FOLDER = Path(__file__).resolve().parents[1] / "downloads"
MODELS = {"stanford_tidybot": "tidybot.xml", "franka_emika_panda": "panda.xml"}
DIGEST = "bcab205bf558863b104b8acd8ba338ceda93d27777b6f2365fd1a2fee9247430"  # of the names and the contents of all files


def fetch(name):
    path = FOLDER / name
    if not path.exists():
        with urllib.request.urlopen(SOURCE + name, timeout=60) as page:
            data = page.read()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return f"{name} {hashlib.sha256(path.read_bytes()).hexdigest()}\n"


def main():
    told = []
    for folder, model in MODELS.items():
        told += [fetch(f"{folder}/LICENSE"), fetch(f"{folder}/{model}")]
        meshes = sorted(set(re.findall(r'file="([^"]+)"', (FOLDER / folder / model).read_text(encoding="utf-8"))))
        with ThreadPoolExecutor(8) as pool:
            told += pool.map(fetch, [f"{folder}/assets/{name}" for name in meshes])
    digest = hashlib.sha256("".join(told).encode()).hexdigest()
    if digest != DIGEST:
        raise SystemExit(f"the files in {FOLDER.name} are not the expected ones ({digest}). Delete the folder and start again")
    print(f"{len(told)} files of the robot are in place")


if __name__ == "__main__":
    main()
