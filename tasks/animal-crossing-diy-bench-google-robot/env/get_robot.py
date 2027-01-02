"""Downloads Google Robot from MuJoCo Menagerie into downloads/google_robot/.

    python env/get_robot.py
"""

import hashlib
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "75baad4273c9baa79bbafd158a96098831a96b3a"
MODEL_DIR = "google_robot"
XML_NAME = "robot.xml"
EXPECTED_DIGEST = "46f6989a5bf7da067b8ffae8b6bdb60e3f92c97f3061d9ee28f5ac9adc9403f7"
DOWNLOADS = Path(__file__).resolve().parents[1] / "downloads"


def main() -> None:
    source = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{VERSION}/{MODEL_DIR}/"
    folder = DOWNLOADS / MODEL_DIR

    def fetch(rel: str) -> str:
        path = folder / rel
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(source + rel, timeout=60) as resp:
                path.write_bytes(resp.read())
        return f"{rel} {hashlib.sha256(path.read_bytes()).hexdigest()}\n"

    told = [fetch("LICENSE"), fetch(XML_NAME)]
    xml_text = (folder / XML_NAME).read_text(encoding="utf-8")
    assets = sorted(set(re.findall(r'file="([^"]+)"', xml_text)))
    with ThreadPoolExecutor(8) as pool:
        told += list(pool.map(fetch, [f"assets/{name}" for name in assets]))
    digest = hashlib.sha256("".join(sorted(told)).encode("utf-8")).hexdigest()
    if digest != EXPECTED_DIGEST:
        raise RuntimeError(f"digest mismatch for {MODEL_DIR}: got {digest}, expected {EXPECTED_DIGEST}")
    print(f"Verified {MODEL_DIR} ({len(told)} files) in {folder}")


if __name__ == "__main__":
    main()
