"""Downloads what the level shows: photographed surfaces, scanned models and a sky. Then it makes a few more surfaces out of them.

    python env/get_assets.py      into the folder that HAUL_REAL names, or else into downloads/ beside env/

All of it comes from polyhaven.com and ambientcg.com and is free for any use (CC0). No account is needed. The level plays the same
without these files: then everything is drawn in its average colour.

assets.json has the address, the size and the checksum of every file. What is here already and right is not loaded again, so after an
interruption just start it once more. The last step, which makes more surfaces, needs numpy, Pillow and scipy.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(os.environ.get("HAUL_REAL") or Path(__file__).resolve().parents[1] / "downloads")
LISTS = Path(__file__).with_name("assets.json")
AGENT = {"User-Agent": "texture-fetcher/1.0"}
WAITS = 0, 4, 12, 36, 108  # seconds before each try
AT_ONCE = 4
GIVE_UP = 6  # after so many that did not come it is not the file, but the connection


def right(data: bytes, size: int, md5: str) -> bool:
    return len(data) == size and hashlib.md5(data).hexdigest() == md5


def here(path: str, size: int, md5: str) -> bool:
    file = ROOT / path
    return file.exists() and file.stat().st_size == size and right(file.read_bytes(), size, md5)


def load(url: str) -> bytes:
    """What lies at an address. If it does not come, this waits and tries again, longer each time."""
    for wait in WAITS:
        time.sleep(wait)
        try:
            with urlopen(Request(url, headers=AGENT), timeout=60) as answer:
                return answer.read()
        except (OSError, HTTPException) as error:
            trouble = error
    raise trouble


def bring(url: str, files: list) -> None:
    """One download: a file, or a zip of which some files are wanted. For each its path here, its size, its checksum and its name in the zip."""
    if all(here(*about) for *about, _ in files):
        return
    data = load(url)
    box = zipfile.ZipFile(io.BytesIO(data)) if url.endswith(".zip") else None
    for path, size, md5, inside in files:
        one = box.read(inside) if box else data
        if not right(one, size, md5):
            raise ValueError(f"{url} has changed since the list was made")
        file = ROOT / path
        file.parent.mkdir(parents=True, exist_ok=True)
        draft = file.with_name(file.name + ".part")  # so that a file with its right name is always whole
        draft.write_bytes(one)
        draft.replace(file)


def fetch(asset: dict) -> None:
    """All files of a surface, a model or a sky. The .gltf of a model comes last: once it is here, haul.stuff looks for the others."""
    for url, files in asset["downloads"]:
        bring(url, files)


def whole(file: Path) -> bool:
    """Whether a picture is here and was written to its end."""
    from PIL import Image

    try:
        with Image.open(file) as picture:
            picture.load()
        return True
    except OSError:
        return False


def make(names: list[str]) -> None:
    """What haul.made makes of the photographs: worn paint in other colours, used lacquer, fire and smoke, views through windows, and for
    ambientCG one file with shade, roughness and metal, which it keeps apart."""
    os.environ["HAUL_REAL"] = str(ROOT)  # haul.stuff reads it when it is imported
    from haul import made, stuff

    known = stuff.known()["surfaces"]
    for name in names:
        kind, _, last = name.rpartition("_")
        files = [ROOT / known[name][key] for key in ("diffuse", "arm", "cut") if known[name].get(key)]
        broken = [file for file in files if not whole(file)]
        if not broken:
            continue
        for file in broken:
            file.unlink(missing_ok=True)
        try:
            if name[0].isupper():  # those of ambientCG
                made.pack(ROOT / "more" / name)
            elif name in made.VIEWS:
                made.look_through(name)
            elif kind in made.COATS:
                made.coat(kind, last, known[made.COATS[kind][0]])
            elif kind in made.HEATS:
                made.burning(kind, int(last))
            elif last.isdigit():
                made.puff(kind, int(last))
            else:
                made.lacquer()
        except FileNotFoundError:  # what it is made of did not come
            pass
        print("made" if all(file.exists() for file in files) else "cannot make", name, flush=True)


def main() -> int:
    lists = json.loads(LISTS.read_text(encoding="utf-8"))
    assets = [asset for kind in ("surfaces", "models", "skies") for asset in lists[kind]]
    done, failed, pool = 0.0, [], ThreadPoolExecutor(AT_ONCE)
    print(f"{len(assets)} assets, {sum(asset['megabytes'] for asset in assets):.0f} MB, into {ROOT}", flush=True)
    jobs = {pool.submit(fetch, asset): asset for asset in assets}
    try:
        for k, job in enumerate(as_completed(jobs), 1):
            asset, trouble = jobs[job], job.exception()
            done += asset["megabytes"]
            print(f"{k:4d}/{len(assets)} {done:6.0f} MB  {asset['name']}" + (" did not come" if trouble else ""), flush=True)
            if trouble:
                failed.append(f"{asset['name']}: {trouble!r}")
            if len(failed) == GIVE_UP:
                break
    except KeyboardInterrupt:
        os._exit(130)  # at once. Only files called .part are not whole
    pool.shutdown(cancel_futures=True)
    if len(failed) < GIVE_UP:
        make(lists["made"])
    if failed:
        print("\nThese did not come. Start this again later. Until then they are drawn in their average colour.", *failed, sep="\n  ")
        return 1
    print("Everything is here.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
