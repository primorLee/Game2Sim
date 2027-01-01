"""Downloads the model of the robot, the Stanford TidyBot of MuJoCo Menagerie, at a fixed version into downloads/.

    python env/get_robot.py
"""

import hashlib
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "75baad4273c9baa79bbafd158a96098831a96b3a"
SOURCE = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{VERSION}/"
FOLDER = Path(__file__).resolve().parents[1] / "downloads" / "stanford_tidybot"
LICENSES = {"LICENSE": "stanford_tidybot/LICENSE", "LICENSE-arm": "kinova_gen3/LICENSE", "LICENSE-gripper": "robotiq_2f85/LICENSE"}
DIGEST = "2734e40eaa9b03a0a6a4d47ae423471f91d137823649305dd51db45ee4ca6120"  # of the names and the contents of all files


def fetch(name):
    path = FOLDER / name
    if not path.exists():
        with urllib.request.urlopen(SOURCE + LICENSES.get(name, f"stanford_tidybot/{name}"), timeout=60) as page:
            data = page.read()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return f"{name} {hashlib.sha256(path.read_bytes()).hexdigest()}\n"


def main():
    told = [fetch(name) for name in (*LICENSES, "tidybot.xml")]
    meshes = sorted(set(re.findall(r'file="([^"]+)"', (FOLDER / "tidybot.xml").read_text(encoding="utf-8"))))
    with ThreadPoolExecutor(8) as pool:
        told += pool.map(fetch, [f"assets/{name}" for name in meshes])
    digest = hashlib.sha256("".join(told).encode()).hexdigest()
    if digest != DIGEST:
        raise SystemExit(f"the files in {FOLDER.name} are not the expected ones ({digest}). Delete the folder and start again")
    print(f"{len(told)} files of the TidyBot are in place")


if __name__ == "__main__":
    main()
