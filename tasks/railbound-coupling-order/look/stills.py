"""Draws the four pictures that show the task, from a recorded round.

    python look/stills.py recordings/win-113.npz --out downloads/stills

1_scene.jpg, 2_close.jpg, 3_work.jpg, and 4_eyes.jpg, where the camera above the board is on the left and the one beside the hand on the right.
Each one stays below 600 KB. --only draws some of them, and --size draws all of them smaller. --tone chooses another tone curve.
"""

import argparse
import os
import signal
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from env import layout as lay
from env.recording import load
from look.view import View, from_to
from look.windows import windows

MOST_BYTES = 600_000
FOUR = {"1_scene": ("scene",), "2_close": ("close",), "3_work": ("work",), "4_eyes": ("above", "hand")}


def moments(film):
    """The rows of the round that the pictures show."""
    t, events = film["t"], film["events"]
    before = lambda second: max(0, int(np.searchsorted(t, second)) - 1)
    at = lambda name: [e["t"] for e in events if e["event"] == name]
    laid, go, met = [e for e in events if e["event"] == "piece_laid"], at("dispatched") or [float(t[-1])], at("coupled") or [float(t[-1])]
    late = range(len(laid) // 3, len(laid))  # a piece that goes into the middle of the board, once some track lies there
    k = min(late, key=lambda k: abs(laid[k]["cell"][0] - 2.5) + abs(laid[k]["cell"][1] - 1.5))
    return {"scene": before(laid[k]["t"] - 1.7), "work": before(laid[k]["t"] - 1.0), "close": before(go[0] + 0.55 * (met[0] - go[0])), "above": before(go[0] + 0.1), "hand": before(laid[k]["t"] - 1.9), "train": len(t) - 1}, laid[k]["cell"]


def cameras(plan, film):
    rows, cell = moments(film)
    x, y = lay.cell_at(*cell)
    station = lay.cell_at(0, plan["exit_row"])[0]
    return {  # name: row, camera
        "scene": (rows["scene"], from_to((1.16, -1.00, 0.70), (0.30, 0.02, 0.07))),
        "close": (rows["close"], from_to((0.93, -0.50, 0.30), (0.47, -0.09, 0.01))),
        "work": (rows["work"], from_to((x + 0.30, y - 0.25, 0.20), (x - 0.01, y + 0.01, 0.045))),
        "above": (rows["above"], "above"), "hand": (rows["hand"], "robot/wrist"),
        "train": (rows["train"], from_to((station + 0.24, -0.60, 0.15), (station, -0.47, 0.025))),
        "room": (rows["scene"], from_to((2.0, -1.75, 1.35), (0.0, 0.25, 0.05))),
    }


def main():
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("recording", type=Path)
    asked.add_argument("--out", type=Path, default=Path("downloads/stills"))
    asked.add_argument("--only", nargs="*", help="names of single cameras: scene, close, work, above, hand, train, room")
    asked.add_argument("--size", type=int, nargs=2, default=(1920, 1080))
    asked.add_argument("--shrink", type=int, default=1, help="make the finished pictures so many times smaller. They are drawn on the whole canvas all the same")
    asked.add_argument("--tone", choices=("pbr_neutral", "aces", "aces_legacy", "filmic", "linear"), default="pbr_neutral")
    asked = asked.parse_args()
    os.environ["G2S_TONE"] = asked.tone
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # so that the renderer is given back then too
    from PIL import Image

    film, (wide, high) = load(asked.recording), asked.size
    plan = lay.layout_of(film["about"]["seed"])
    asked.out.mkdir(parents=True, exist_ok=True)
    drawn, begin = {}, time.time()
    with View(plan, wide, high) as view:
        print(f"built in {time.time() - begin:.1f} s", flush=True)
        for name, (row, camera) in cameras(plan, film).items():
            if name not in (asked.only or ("scene", "close", "work", "above", "hand")):
                continue
            begin = time.time()
            drawn[name] = Image.fromarray(view.picture(film["qpos"][row], camera))  # always the whole canvas. Smaller pictures are scaled down afterwards
            print(f"{name}: second {film['t'][row]:.2f} of the round, drawn in {time.time() - begin:.1f} s, mean brightness {np.asarray(drawn[name]).mean():.0f}, windows: {windows()}", flush=True)
    for name, parts in {k: (k,) for k in drawn}.items() if asked.only else FOUR.items():
        picture = drawn[parts[0]]
        if len(parts) == 2:
            picture = Image.new("RGB", (wide, high // 2), (20, 20, 20))
            for i, part in enumerate(parts):
                picture.paste(drawn[part].resize((wide // 2 - 4, high // 2 - 2), Image.LANCZOS), (i * (wide // 2 + 4), 1))
        if asked.shrink > 1:
            picture = picture.resize((picture.size[0] // asked.shrink, picture.size[1] // asked.shrink), Image.LANCZOS)
        path = asked.out / f"{name}.jpg"
        for quality in range(93, 50, -3):
            picture.save(path, quality=quality, optimize=True)
            if os.path.getsize(path) < MOST_BYTES:
                break
        print(f"{path.name}: {picture.size[0]} x {picture.size[1]}, {os.path.getsize(path)} bytes")


if __name__ == "__main__":
    main()
