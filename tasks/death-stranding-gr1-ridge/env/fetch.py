"""Get the published model files with pinned digests. Keep them out of git."""

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

MANIFEST = json.loads(Path(__file__).with_name("models.json").read_text())
ROOT = Path(__file__).resolve().parents[1] / "downloads"


def fetch(item):
    dest, (src, digest) = item
    path = ROOT / dest
    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
        return
    for i in range(4):
        try:
            with urlopen(src, timeout=90) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(src)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            return
        except OSError:
            if i == 3:
                raise
            time.sleep(2**i)


if __name__ == "__main__":
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(fetch, MANIFEST["files"].items()))
    if MANIFEST["robot"] == "g2":
        import zipfile

        with zipfile.ZipFile(ROOT / "g2.zip") as z:
            z.extractall(ROOT)
