"""Download the pinned upstream Stretch and CC0 scan maps used by the renderer."""

import hashlib
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "downloads"
STRETCH = "71f066ad0be9cd271f7ed58c030243ef157af9f4"
MODEL = "hello_robot_stretch_3"
TEXTURES = (
    "medieval_wood",
    "rough_wood",
    "dark_rock",
    "bark_brown_02",
    "monastery_stone_floor",
    "rusty_metal_03",
    "wood_table_worn",
)


def get(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Game2Sim hearth prototype/1.0"}
    )
    with urllib.request.urlopen(req, timeout=70) as response:
        return response.read()


def fetch(pair):
    dest, url = pair
    if dest.is_file():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            data = get(url)
            dest.write_bytes(data)
            return
        except OSError:
            if attempt == 2:
                raise


def texture(name):
    sources = json.loads(get("https://api.polyhaven.com/files/" + name))
    for kind in ("Diffuse", "nor_gl", "Rough"):
        entry = sources[kind]["2k"]["jpg"]
        fetch((ROOT / name / (kind + ".jpg"), entry["url"]))


def robot(item):
    name, expected = item
    dest = ROOT / MODEL / name
    prefix = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{STRETCH}/{MODEL}/"
    fetch((dest, prefix + name))
    if hashlib.sha256(dest.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Checksum mismatch for {name}. Remove it and retry.")


if __name__ == "__main__":
    hashes = json.loads((ROOT.parent / "robot.sha256.json").read_text())
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(robot, hashes.items()))
        if "--robot-only" not in sys.argv:
            list(pool.map(texture, TEXTURES))
            envmap = json.loads(get("https://api.polyhaven.com/files/misty_pines"))[
                "hdri"
            ]["4k"]["hdr"]
            fetch((ROOT / "misty_pines.hdr", envmap["url"]))
