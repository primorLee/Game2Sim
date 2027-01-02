"""Downloads Franka Emika Panda (nohand) and Wonik Allegro Hand (right) from MuJoCo Menagerie into downloads/.

    python env/get_robot.py
"""

import hashlib
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "75baad4273c9baa79bbafd158a96098831a96b3a"
DOWNLOADS = Path(__file__).resolve().parents[1] / "downloads"

MODELS = [
    ("franka_emika_panda", "panda_nohand.xml", "588abd3915dc8cb1b2e919df27878ec2772c48dc654f8ee24bb3ea489b6e269f"),
    ("wonik_allegro", "right_hand.xml", "7ed533e14855b1005cc8baa0b9ddd353fbbd6bae3dc1185d4c869b6988025f1a"),
]


def _fetch_one(model_dir: str, xml_name: str, expected_digest: str) -> None:
    source = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{VERSION}/{model_dir}/"
    folder = DOWNLOADS / model_dir

    def fetch(rel: str) -> str:
        path = folder / rel
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(source + rel, timeout=60) as resp:
                path.write_bytes(resp.read())
        return f"{rel} {hashlib.sha256(path.read_bytes()).hexdigest()}\n"

    told = [fetch("LICENSE"), fetch(xml_name)]
    xml_text = (folder / xml_name).read_text(encoding="utf-8")
    assets = sorted(set(re.findall(r'file="([^"]+)"', xml_text)))
    with ThreadPoolExecutor(8) as pool:
        told += list(pool.map(fetch, [f"assets/{name}" for name in assets]))
    digest = hashlib.sha256("".join(sorted(told)).encode("utf-8")).hexdigest()
    if digest != expected_digest:
        raise RuntimeError(f"digest mismatch for {model_dir}: got {digest}, expected {expected_digest}")
    print(f"Verified {model_dir} ({len(told)} files) in {folder}")


def main() -> None:
    for model_dir, xml_name, expected in MODELS:
        _fetch_one(model_dir, xml_name, expected)


if __name__ == "__main__":
    main()
