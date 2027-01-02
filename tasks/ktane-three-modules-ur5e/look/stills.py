"""Draws the pictures that show the task, from a recorded round.

    python look/stills.py results/rounds/win-100.npz --out downloads/stills

1_scene.jpg: the whole place. 2_cut.jpg: the cutters at the wire. 3_button.jpg: the robot holds or pushes the button. 4_memory.jpg: the robot pushes a key of Memory. The numbers of
the game stand on top of each picture, as in the film. Each one stays below 600 KB. --only draws single cameras, and --size draws them smaller.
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
from film import bar
from look.view import View, from_to
from look.windows import windows

MOST_BYTES = 600_000
FOUR = {"1_scene": "scene", "2_cut": "close", "3_button": "button", "4_memory": "memory"}


def moments(film):
    """The rows of the round that the pictures show."""
    doing = [str(film["actions"][k]) for k in film["doing"]]
    runs, begin = [], 0
    for i in range(1, len(doing) + 1):
        if i == len(doing) or doing[i] != doing[begin]:
            runs.append((doing[begin], begin, i - 1))
            begin = i
    of = lambda what: [run for run in runs if run[0] == what]
    part = lambda run, share: round(run[1] + share * (run[2] - run[1]))
    cut, held, pushes = of("cutting")[0], of("holding the button"), of("pressing")
    late = next((row for row in range(cut[1], cut[2] + 1) if film["shown"][row, 4]), part(cut, 0.5))  # the wire has just parted
    solved = next((row for row in range(len(doing)) if film["shown"][row, 5]), pushes[0][2])
    return {"close": max(cut[1], late - 3), "button": part(held[0], 0.5) if held else solved - 1, "memory": part(pushes[-1], 0.93), "scene": part(pushes[-2], 0.35), "turn": part(of("turning the bomb")[0], 0.62),
            "side": of("looking")[0][2], "front": pushes[-1][1] - 1, "end": len(doing) - 1}


def cameras(plan, film):
    rows, (x, y, _) = moments(film), plan["table"]
    middle = lambda module: np.array(lay.place(plan, *lay.CELLS[plan["cells"][module]], 0.03))

    def near(module, away=0.30):  # a player who leans over the table, on the side to which the module is nearer
        at = middle(module)
        side = -1 if at[1] < y else 1
        return from_to(at + away * np.array((-0.10, 0.74 * side, 0.66)), at)

    return {  # name: row, camera
        "scene": (rows["scene"], from_to((-0.66, -1.16, 0.92), (0.44, -0.04, 0.08))),
        "close": (rows["close"], near("wires")), "button": (rows["button"], near("button", 0.42)), "memory": (rows["memory"], near("memory", 0.42)),
        "turn": (rows["turn"], from_to((x - 0.62, y - 0.66, 0.62), (x - 0.02, y + 0.01, 0.12))),
        "front": (rows["front"], "robot/wrist"), "side": (rows["side"], "robot/wrist"), "above": (rows["scene"], "bench"),
        "room": (rows["end"], from_to((-1.70, 1.60, 1.45), (0.70, -0.20, 0.05))),
    }


def main():
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("recording", type=Path)
    asked.add_argument("--out", type=Path, default=Path("downloads/stills"))
    asked.add_argument("--only", nargs="*", help="names of single cameras: scene, close, button, memory, turn, front, side, above, room")
    asked.add_argument("--size", type=int, nargs=2, default=(1920, 1080))
    asked = asked.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # so that the renderer is given back then too
    from PIL import Image

    film, (wide, high) = load(asked.recording), asked.size
    plan = lay.layout_of(film["about"]["seed"])
    asked.out.mkdir(parents=True, exist_ok=True)
    drawn, begin = {}, time.time()
    with View(plan, wide, high) as view:
        print(f"built in {time.time() - begin:.1f} s", flush=True)
        for name, (row, camera) in cameras(plan, film).items():
            if name not in (asked.only or FOUR.values()):
                continue
            begin = time.time()
            drawn[name] = Image.fromarray(view.picture(film["qpos"][row], film["shown"][row], camera))
            bar(drawn[name], film, float(film["t"][row]), row)
            print(f"{name}: second {film['t'][row]:.2f} of the round, drawn in {time.time() - begin:.1f} s, mean brightness {np.asarray(drawn[name]).mean():.0f}, windows: {windows()}", flush=True)
    for name, part in ({k: k for k in drawn} if asked.only else FOUR).items():
        picture = drawn[part]
        path = asked.out / f"{name}.jpg"
        for quality in range(93, 50, -3):
            picture.save(path, quality=quality, optimize=True)
            if os.path.getsize(path) < MOST_BYTES:
                break
        print(f"{path.name}: {picture.size[0]} x {picture.size[1]}, {os.path.getsize(path)} bytes")


if __name__ == "__main__":
    main()
