"""Downloads Hello Robot Stretch 3 from MuJoCo Menagerie at a fixed commit into downloads/.

    python env/get_robot.py
"""

import hashlib
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "75baad4273c9baa79bbafd158a96098831a96b3a"
SOURCE = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{VERSION}/hello_robot_stretch_3/"
FOLDER = Path(__file__).resolve().parents[1] / "downloads" / "hello_robot_stretch_3"
DIGEST = "215e3d33742727d17c4a5838bb4555155bcd2b61e37a0e02103836bf9fbdec15"


def fetch(rel: str) -> str:
    path = FOLDER / rel
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(SOURCE + rel, timeout=60) as resp:
            path.write_bytes(resp.read())
    return f"{rel} {hashlib.sha256(path.read_bytes()).hexdigest()}\n"


def main() -> None:
    told = [fetch("LICENSE"), fetch("stretch.xml")]
    xml_text = (FOLDER / "stretch.xml").read_text(encoding="utf-8")
    assets = sorted(set(re.findall(r'file="([^"]+)"', xml_text)))
    with ThreadPoolExecutor(8) as pool:
        told += list(pool.map(fetch, [f"assets/{name}" for name in assets]))
    digest = hashlib.sha256("".join(sorted(told)).encode("utf-8")).hexdigest()
    if digest != DIGEST:
        raise RuntimeError(f"digest mismatch for hello_robot_stretch_3: got {digest}, expected {DIGEST}")
    print(f"Verified hello_robot_stretch_3 ({len(told)} files) in {FOLDER}")


if __name__ == "__main__":
    main()
