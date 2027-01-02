"""Fetch the KUKA and Allegro assembly, temple surfaces, scans and film typefaces. Re-run to resume a download.

Adapted from Game2Sim repo-arctic-station (Apache-2.0). The manifest pins each
file by length and checksum. The robot layers supply rigid bodies, joints and colliders.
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

LOCAL = Path(__file__).resolve().parents[1] / "downloads"
ROOT = Path(os.environ.get("FW_REAL") or LOCAL)
LISTS = Path(__file__).with_name("assets.json")
AGENT = {"User-Agent": "texture-fetcher/1.0"}
WAITS = 0, 3, 8, 16  # seconds before each try
AT_ONCE = 4
GIVE_UP = 6  # after so many that did not come it is not the file, but the connection


def right(data: bytes, size: int, md5: str) -> bool:
    return len(data) == size and hashlib.md5(data).hexdigest() == md5


def location(path: str) -> Path:
    """Shared scenery and robot layers have independent roots."""
    name = Path(path)
    if name.parts[0] != "KukaAllegro":
        return ROOT / name
    external = os.environ.get("FW_KUKA_USD")
    if not external:
        return LOCAL / name
    entry = Path(external).expanduser()
    relative = name.relative_to("KukaAllegro")
    return entry if relative == Path("kuka.usd") else entry.parent / relative


def here(path: str, size: int, md5: str) -> bool:
    file = location(path)
    return (
        file.is_file()
        and file.stat().st_size == size
        and right(file.read_bytes(), size, md5)
    )


def load(url: str) -> bytes:
    """What lies at an address. If it does not come, this waits and tries again, longer each time."""
    for wait in WAITS:
        time.sleep(wait)
        try:
            with urlopen(Request(url, headers=AGENT), timeout=55) as answer:
                return answer.read()
        except (OSError, HTTPException) as error:
            trouble = error
    raise trouble


def bring(url: str, files: list) -> None:
    """One download: a file, or a zip of which some files are wanted. For each its path here, its size, its checksum and its name in the zip."""
    if all(here(*about) for *about, _ in files):
        return
    for path, *_ in files:
        variable = "FW_KUKA_USD" if path.startswith("KukaAllegro/") else "FW_REAL"
        if os.environ.get(variable):
            raise ValueError(f"Incomplete external cache for {path} ({variable})")
    data = load(url)
    box = zipfile.ZipFile(io.BytesIO(data)) if url.endswith(".zip") else None
    for path, size, md5, inside in files:
        one = box.read(inside) if box else data
        if not right(one, size, md5):
            raise ValueError(f"{url} has changed since the list was made")
        file = location(path)
        file.parent.mkdir(parents=True, exist_ok=True)
        draft = file.with_name(
            file.name + ".part"
        )  # so that a file with its right name is always whole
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
        return (
            Image.open(path).convert("L")
            if path.exists()
            else Image.new("L", rough.size, default)
        )

    image = Image.merge(
        "RGB", (channel("AmbientOcclusion", 255), rough, channel("Metalness", 0))
    )
    image.save(folder / "arm.png")


def kuka_path() -> str:
    """Fail closed on incomplete assemblies, including an external entry layer."""
    files = json.loads(LISTS.read_text(encoding="utf-8"))["robots"][0]["downloads"]
    for _, group in files:
        for name, size, digest, _ in group:
            if not here(name, size, digest):
                raise ValueError(
                    f"Missing or modified KUKA asset: {name}. Run python -m env.get_assets."
                )
    return str(location("KukaAllegro/kuka.usd").resolve())


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--verify-only", action="store_true", help="Check all original files offline"
    )
    cli.add_argument(
        "--robot-only",
        action="store_true",
        help="Fetch or verify only the eight robot layers",
    )
    args = cli.parse_args()
    lists = json.loads(LISTS.read_text(encoding="utf-8"))
    assets = [
        asset
        for kind in (
            ("robots",)
            if args.robot_only
            else ("surfaces", "models", "skies", "fonts", "robots")
        )
        for asset in lists[kind]
    ]
    if args.verify_only:
        files = [
            row for asset in assets for _, group in asset["downloads"] for row in group
        ]
        bad = [name for name, size, digest, _ in files if not here(name, size, digest)]
        print(f"{len(files) - len(bad)}/{len(files)} files verified by size and MD5.")
        for name in bad:
            print("missing or changed", name)
        return int(bool(bad))
    # The large USD layers are independent downloads. Keep each glTF
    # model in one job to finish its buffers before the entry point.
    jobs_to_fetch = [a for a in assets if a["name"] != "KukaAllegro"]
    for layer in lists["robots"][0]["downloads"]:
        jobs_to_fetch.append(
            {
                "name": layer[1][0][0],
                "downloads": [layer],
                "megabytes": sum(r[1] for r in layer[1]) / 1e6,
            }
        )
    assets = jobs_to_fetch
    done, failed, pool = 0.0, [], ThreadPoolExecutor(AT_ONCE)
    print(
        f"{len(assets)} assets, {sum(asset['megabytes'] for asset in assets):.0f} MB, local cache {LOCAL}",
        flush=True,
    )
    jobs = {pool.submit(fetch, asset): asset for asset in assets}
    try:
        for k, job in enumerate(as_completed(jobs), 1):
            asset, trouble = jobs[job], job.exception()
            done += asset["megabytes"]
            print(
                f"{k:4d}/{len(assets)} {done:6.0f} MB  {asset['name']}"
                + (" did not come" if trouble else ""),
                flush=True,
            )
            if trouble:
                failed.append(f"{asset['name']}: {trouble!r}")
            if len(failed) == GIVE_UP:
                break
    except KeyboardInterrupt:
        os._exit(130)  # at once. Only files called .part are not whole
    pool.shutdown(cancel_futures=True)
    if not args.robot_only and not os.environ.get("FW_REAL") and len(failed) < GIVE_UP:
        for asset in lists["surfaces"]:
            if (
                asset["library"] == "ambientCG"
                and (ROOT / "more" / asset["name"] / "Roughness.jpg").exists()
            ):
                pack(asset["name"])
    if failed:
        print(
            "\nThese did not come. Start this again later. RTX requires a complete cache.",
            *failed,
            sep="\n  ",
        )
        return 1
    print("Everything is here.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
