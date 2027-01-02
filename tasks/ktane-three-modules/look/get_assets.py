"""Downloads the scanned surfaces and the things that lie around from Poly Haven, and checks every file.

    python look/get_assets.py

CC0, no account. look/assets.json names the address and the checksum of each file, as Poly Haven gave them on 1 January 2027.
They go into downloads/, which git ignores. Only pictures need them, and no trial does.
"""

import concurrent.futures
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLACE = HERE.parent / "downloads"


def wanted():
    return json.loads((HERE / "assets.json").read_text(encoding="utf-8"))


def every_file():
    for surface, about in wanted()["surfaces"].items():
        for kind, file in about["files"].items():
            yield PLACE / "surfaces" / f"{surface}_{kind}.jpg", file
    for prop, about in wanted()["props"].items():
        for name, file in about["files"].items():
            yield PLACE / "props" / prop / name, file


def right(path, file):
    return path.is_file() and hashlib.md5(path.read_bytes()).hexdigest() == file["md5"]


def fetch(both):
    path, file = both
    if right(path, file):
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(5):
        try:
            ask = urllib.request.Request(file["url"], headers={"User-Agent": "game2sim-task"})
            with urllib.request.urlopen(ask, timeout=20) as page:
                path.write_bytes(page.read())
        except OSError:
            continue
        if right(path, file):
            return None
    path.unlink(missing_ok=True)
    return f"{file['url']} could not be loaded, or is not the file that look/assets.json names"


def main():
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        wrong = [answer for answer in pool.map(fetch, every_file()) if answer]
    if wrong:
        sys.exit("\n".join(wrong))
    print(f"the surfaces and props are in {PLACE.name}/")


if __name__ == "__main__":
    main()
