"""Fetch the checksummed, immutable trial collection without a login."""

import argparse
import hashlib
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent
ARCHIVE = "b204aa4688b53101e7a3ddecb6d06a849623a7c1"


def fetch(entry):
    file, expected, folder, model = entry
    target = folder / file
    if not target.is_file():
        url = f"https://raw.githubusercontent.com/ZSHYC/Game2Sim/{ARCHIVE}/recordings/{model}/{file}"
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url, timeout=90) as response:
                    data = response.read()
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
                continue
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"Downloaded checksum mismatch for {file}")
            with NamedTemporaryFile(dir=folder, delete=False) as tmp:
                tmp.write(data)
            Path(tmp.name).replace(target)
            break
    if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Local {file} differs. Keep it separately or choose another folder.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "downloads" / "trials")
    parser.add_argument("--only", help="One recording name, for example win-0.npz")
    args = parser.parse_args()
    model = json.loads((ROOT / "env/variant.json").read_text())["model"]
    if model not in ("stretch", "panda", "xarm"):
        raise ValueError("Unknown robot")
    args.folder.mkdir(parents=True, exist_ok=True)
    queue = []
    for line in (ROOT / "results/recordings.sha256").read_text().splitlines():
        checksum, name = line.split()
        if not re.fullmatch(r"[0-9a-f]{64}", checksum) or not re.fullmatch(
            r"[a-z_]+-\d+\.npz", name
        ):
            raise ValueError("Invalid manifest entry")
        if args.only is None or args.only == name:
            queue.append((name, checksum, args.folder, model))
    if not queue:
        parser.error("No matching public recording")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch, queue))
    print(f"Verified {len(queue)} recordings for {model}.")


if __name__ == "__main__":
    main()
