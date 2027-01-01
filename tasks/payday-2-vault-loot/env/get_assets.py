"""Fetch the bank surfaces, models, HDRI, robot USD and typefaces. Re-run to resume a download.

Adapted from Game2Sim repo-arctic-station (Apache-2.0). The manifest pins each
file by length and checksum. Downloads have no part in the physics.
"""

from __future__ import annotations

import argparse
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

ROOT = Path(os.environ.get("PD2_REAL") or Path(__file__).resolve().parents[1] / "downloads")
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
    """All files of a surface, a model or a sky. The .gltf of a model comes last: once it is here, env.stuff looks for the others."""
    for url, files in asset["downloads"]:
        bring(url, files)


def pack(name: str) -> None:
    """Pack ambientCG's separate maps in the channel order expected by OmniPBR."""
    from PIL import Image

    folder = ROOT / "more" / name
    rough = Image.open(folder / "Roughness.jpg").convert("L")

    def channel(part, default):
        path = folder / (part + ".jpg")
        return Image.open(path).convert("L") if path.exists() else Image.new("L", rough.size, default)

    image = Image.merge("RGB", (channel("AmbientOcclusion", 255), rough, channel("Metalness", 0)))
    image.save(folder / "arm.png")


def verify(lists):
    """Check every input, including the complete relative URI graph of each glTF."""
    files = 0
    models = 0
    for group in lists.values():
        for asset in group:
            pinned = {path: (size, md5) for _, specs in asset["downloads"] for path, size, md5, _ in specs}
            for path, (size, md5) in pinned.items():
                if not here(path, size, md5):
                    raise ValueError(f"missing or changed input: {path}")
                files += 1
            for path in pinned:
                if not path.endswith(".gltf"):
                    continue
                models += 1
                scene = json.loads((ROOT / path).read_bytes())
                for item in scene["buffers"] + scene.get("images", []):
                    ref = (Path(path).parent / item["uri"]).as_posix()
                    if ref not in pinned:
                        raise ValueError(f"{path} references unpinned file {ref}")
    return files, models


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="offline check of all pinned inputs, no writes")
    args = parser.parse_args()
    lists = json.loads(LISTS.read_text(encoding="utf-8"))
    if args.verify:
        files, models = verify(lists)
        print(f"Verified {files} files by size and MD5, including {models} complete glTF models.")
        return 0
    assets = [asset for kind in lists for asset in lists[kind]]
    done, failed, pool = 0.0, [], ThreadPoolExecutor(AT_ONCE)
    print(
        f"{len(assets)} assets, {sum(asset['megabytes'] for asset in assets):.0f} MB, into {ROOT}", flush=True
    )
    jobs = {pool.submit(fetch, asset): asset for asset in assets}
    try:
        for k, job in enumerate(as_completed(jobs), 1):
            asset, trouble = jobs[job], job.exception()
            done += asset["megabytes"]
            print(
                f"{k:4d}/{len(assets)} {done:6.0f} MB  {asset['name']}" + (" did not come" if trouble else ""),
                flush=True,
            )
            if trouble:
                failed.append(f"{asset['name']}: {trouble!r}")
            if len(failed) == GIVE_UP:
                break
    except KeyboardInterrupt:
        os._exit(130)  # at once. Only files called .part are not whole
    pool.shutdown(cancel_futures=True)
    if len(failed) < GIVE_UP:
        for asset in lists["surfaces"]:
            if asset["library"] == "ambientCG" and (ROOT / "more" / asset["name"] / "Roughness.jpg").exists():
                pack(asset["name"])
    if failed:
        print(
            "\nThese did not come. Start this again later. Until then they are drawn in their average colour.",
            *failed,
            sep="\n  ",
        )
        return 1
    files, models = verify(lists)
    print(f"Verified {files} files and {models} glTF models.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
