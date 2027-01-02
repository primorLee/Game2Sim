"""Verify all published views can be traced to a single successful capture run."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

from env.capture import select
from env.kit import HEIGHT, QUALITY, WIDTH


def verify(trace, folder):
    from PIL import Image

    trial = json.loads(gzip.decompress(trace.read_bytes()))
    result = trial["result"]
    if trial["rule_off"] or not result["completed"] or result["source_score"] != 4:
        raise ValueError("A successful, normal run is required")
    digest = hashlib.sha256(trace.read_bytes()).hexdigest()
    frames = trial["frames"]
    indices = select(frames)
    seen = set()
    for view, index in indices.items():
        data = json.loads((folder / (view + ".json")).read_text())
        frame = frames[index]
        path = folder / (view + ".png")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        expected = {
            "trace_sha256": digest,
            "settings": QUALITY,
            "frame": index,
            "view": view,
            "seed": trial["seed"],
            "seconds": frame["t"],
            "sha256": actual,
            "width": WIDTH,
            "height": HEIGHT,
        }
        if actual in seen or any(data.get(k) != v for k, v in expected.items()):
            raise ValueError(f"{view} metadata or image mismatch")
        seen.add(actual)
        with Image.open(path) as image:
            if image.mode != "RGB" or image.size != (WIDTH, HEIGHT):
                raise ValueError(f"Bad pixel layout for {view}")
            image.verify()
        print(view, index, round(frame["t"], 3), actual[:12])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("trace", type=Path)
    parser.add_argument("folder", type=Path)
    a = parser.parse_args()
    verify(a.trace, a.folder)
