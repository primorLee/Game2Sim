"""Reconstruct RGB directly from recorded generalized coordinates."""

import gzip
import json
import sys
from pathlib import Path

import mujoco as mj
from PIL import Image

from env.layout import layout
from env.scene import build


def reader(file):
    with gzip.open(file, "rt") as stream:
        return [json.loads(x) for x in stream]


def stills(out, seed):
    rows = reader(out / f"win-{seed}.jsonl.gz")
    times = {e["event"]: e["t"] for row in rows for e in row["events"]}
    first = next(e["t"] for row in rows for e in row["events"] if e["event"] == "grasp")
    model = build(layout(seed))
    d = mj.MjData(model)
    with mj.Renderer(model, 720, 1280) as r:
        for camera, t in [
            ("main", first + 0.7),
            ("detail", times["press"] - 1.0),
            ("work", first + 0.2),
            ("wrist", first - 0.65),
            ("bench", 0),
            ("slide", times["opened"]),
            ("turn", times["selected"]),
            ("overhead", 0),
        ]:
            row = min(rows, key=lambda row: abs(row["t"] - t))
            d.qpos[:] = row["q"]
            mj.mj_forward(model, d)
            r.update_scene(d, camera="bench" if camera in ("slide", "turn") else camera)
            Image.fromarray(r.render()).save(out / (camera + ".png"))


if __name__ == "__main__":
    stills(Path(sys.argv[1]), int(sys.argv[2]))
