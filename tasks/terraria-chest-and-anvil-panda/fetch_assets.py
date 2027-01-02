"""Download published models and optional visual maps. Verify cached bytes too."""

import argparse
import hashlib
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent


def ensure(entry):
    filename, url, digest = entry
    if Path(filename).is_absolute() or ".." in Path(filename).parts:
        raise ValueError("Use a relative asset name")
    dest = ROOT / "downloads" / filename
    if dest.is_file():
        if hashlib.sha256(dest.read_bytes()).hexdigest() == digest:
            return
        raise ValueError(
            f"Checksum mismatch for {filename}. Inspect the file and remove it to retry."
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        url, headers={"User-Agent": "Game2Sim asset downloader/2.0"}
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(
                    f"Unexpected content for {filename}. Check the upstream revision."
                )
            with NamedTemporaryFile(dir=dest.parent, delete=False) as f:
                f.write(data)
            Path(f.name).replace(dest)
            return
        except OSError:
            if attempt == 3:
                raise
            time.sleep(1 + attempt * 2)


def manifest(key, robot_only):
    models = json.loads((ROOT / "env/robots.json").read_text())
    spec = models[key]
    folder = spec["directory"]
    base = (
        "https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/"
        + spec["revision"]
        + "/"
        + folder
        + "/"
    )
    entries = [
        (folder + "/" + name, base + urllib.parse.quote(name), sha)
        for name, sha in spec["files"].items()
    ]
    if not robot_only:
        materials = json.loads((ROOT / "env/materials.json").read_text())
        entries.extend((p, v["url"], v["sha256"]) for p, v in materials.items())
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--robot-only", action="store_true", help="skip the maps used for RGB")
    args = parser.parse_args()
    robot = json.loads((ROOT / "env/variant.json").read_text())["model"]
    queue = manifest(robot, args.robot_only)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(ensure, queue))
    print(f"Verified {len(queue)} assets for {robot}.")


if __name__ == "__main__":
    main()
