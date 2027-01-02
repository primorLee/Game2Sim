"""Downloads the scanned surfaces and the props of the booth from Poly Haven, and checks every file.

    python look/get_assets.py

CC0, no account. look/assets.json names the address and the checksum of each file, as Poly Haven gave them on 1 January 2027.
They go into downloads/, which git ignores. Only pictures need them, and no trial does.
"""

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLACE = HERE.parent / "downloads" / "polyhaven"


def wanted():
    return json.loads((HERE / "assets.json").read_text(encoding="utf-8"))


def files():
    """Every file as its place on this computer, its address, and its checksum."""
    told = wanted()
    for name, about in told["surfaces"].items():
        for kind, file in about["files"].items():
            yield PLACE / "surfaces" / f"{name}_{kind}.jpg", file["url"], file["md5"]
    for name, about in told["models"].items():
        for path, file in about["files"].items():
            yield PLACE / name / path, file["url"], file["md5"]


def right(path, said):
    return path.is_file() and hashlib.md5(path.read_bytes()).hexdigest() == said


def main():
    for path, url, said in files():
        if right(path, said):
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "game2sim-task"}), timeout=60) as page:
            path.write_bytes(page.read())
        if not right(path, said):
            path.unlink()
            sys.exit(f"{url} is not the file that look/assets.json names")
    print(f"the surfaces and props are in {PLACE.parent.name}/{PLACE.name}")


if __name__ == "__main__":
    main()
