"""Downloads the scanned surfaces of the temple from Poly Haven, and checks every file.

    python look/get_textures.py

18 pictures, 13 MB, CC0, no account. look/textures.json names the address and the checksum of each one, as Poly Haven gave them
on 1 January 2027. They go into downloads/, which git ignores. Only pictures of the level need them, and no trial does.
"""

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLACE = HERE.parent / "downloads" / "textures"


def path_of(surface, kind):
    return PLACE / f"{surface}_{kind}.jpg"


def wanted():
    return json.loads((HERE / "textures.json").read_text(encoding="utf-8"))


def right(path, said):
    return path.is_file() and hashlib.md5(path.read_bytes()).hexdigest() == said


def main():
    for surface, about in wanted().items():
        for kind, file in about["files"].items():
            path = path_of(surface, kind)
            if right(path, file["md5"]):
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            ask = urllib.request.Request(file["url"], headers={"User-Agent": "game2sim-task"})
            with urllib.request.urlopen(ask, timeout=60) as page:
                path.write_bytes(page.read())
            if not right(path, file["md5"]):
                path.unlink()
                sys.exit(f"{file['url']} is not the file that look/textures.json names")
    print(f"the surfaces are in {PLACE.parent.name}/{PLACE.name}")


if __name__ == "__main__":
    main()
