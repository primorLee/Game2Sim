"""Retrieve the robot and optional CC0 surfaces by digest, including cached files."""

import argparse
import hashlib
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent
STRETCH = "71f066ad0be9cd271f7ed58c030243ef157af9f4"
MODEL = "hello_robot_stretch_3"


def ensure(entry):
    filename, url, digest = entry
    dest = ROOT / "downloads" / filename
    if dest.is_file():
        if hashlib.sha256(dest.read_bytes()).hexdigest() == digest:
            return
        raise ValueError(
            f"Checksum mismatch for {filename}. Inspect the file and remove it to retry."
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        url, headers={"User-Agent": "Game2Sim asset downloader/1.0"}
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=70) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(
                    f"Unexpected download for {filename}. Check the upstream revision."
                )
            with NamedTemporaryFile(dir=dest.parent, delete=False) as f:
                f.write(data)
            Path(f.name).replace(dest)
            return
        except OSError:
            if attempt == 2:
                raise
            time.sleep(attempt + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--robot-only", action="store_true", help="skip the surfaces used for RGB"
    )
    args = parser.parse_args()
    hashes = json.loads((ROOT / "robot.sha256.json").read_text())
    prefix = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{STRETCH}/{MODEL}/"
    queue = [
        (MODEL + "/" + path, prefix + path, digest) for path, digest in hashes.items()
    ]
    if not args.robot_only:
        materials = json.loads((ROOT / "materials.json").read_text())
        queue.extend(
            (path, entry["url"], entry["sha256"]) for path, entry in materials.items()
        )
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(ensure, queue))
    print(f"Verified {len(queue)} assets.")


if __name__ == "__main__":
    main()
