"""Makes a video of a trial from its recording. Nothing is played again. The corner shows the camera of the robot.

    python tools/video.py <plan> <seed> <out.mp4> [rule_off]

The speed is 1 around the moments that matter and FAST between them, and the picture says which. When the plan has stopped and nothing moves any more, it cuts to the end.
Needs what tools/picture.py needs, and ffmpeg.
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

FOLDER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FOLDER))

FPS, FAST, TAIL_S, END_S, INSET = 20, 6, 3, 4, (384, 216)  # the last picture stands still for END_S
MATTERS = ("door opened", "stored", "pulled", "the plan stops", "stopped", "completed")
DEAD_END = "The crate in the doorway shuts the storeroom. No push helps any more"


def ending(rows, events):
    """When the plan stopped for good, or None when the robot went on, and whether a crate in the doorway shuts the storeroom then.
    A tool of a model that fails writes "the plan stops" too, and the model goes on."""
    told = [e for e in events if e["event"] != "stopped"]
    stop, placed = max((e["t"] for e in told if e["event"] == "the plan stops"), default=None), {}
    if stop is None or told[-1]["event"] == "completed" or told[-1]["t"] > stop + TAIL_S:
        return None, False
    rest = rows[rows[:, 0] - rows[0, 0] + 0.05 > stop + TAIL_S, 1:]
    if len(rest) and np.ptp(rest, axis=0).max() > 0.05:
        return None, False
    for e in told:
        if e["event"] == "stored":
            placed[e["crate"]] = e["place"]
        elif e["event"] == "left its place":
            placed.pop(e["crate"], None)
    return stop, 0 in placed.values()


def main(plan, seed, out, *off):
    from PIL import ImageDraw, ImageFont

    from env.level import make
    from env.scene import build
    from tools.picture import Painter

    saved = np.load(FOLDER / "recordings" / f"{'-'.join([plan, seed, *(rule + '_off' for rule in off)])}.npz")
    rows, scores, events = saved["rows"], saved["score"], json.loads(str(saved["events"]))
    shift = rows[0, 0] - 0.05  # the clock of the game starts with the trial
    stops, blocked = ending(rows, events)
    last = (stops if stops is not None else rows[-1, 0]) + TAIL_S
    matter = [e["t"] for e in events if e["event"] in MATTERS]
    painter, view = Painter(build(make(int(seed)))), ((4.3, 2.0, 0.2), 11.5, 90, -58)
    font = ImageFont.load_default(26)
    film = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720", "-r", str(FPS), "-i", "-",
                             "-pix_fmt", "yuv420p", "-crf", "25", out], stdin=subprocess.PIPE)

    def show(k, speed, times=1):
        now = float(rows[k, 0] - shift)
        picture, eye = painter.draw(rows[k, 1:], *view).copy(), painter.draw(rows[k, 1:]).resize(INSET)
        past = [e for e in events if e["t"] <= now + 0.05 and e["event"] != "pushed"]
        told = f"{past[-1]['event']}{': ' + past[-1]['reason'] if 'reason' in past[-1] else ''}" if past else ""
        if blocked and now >= stops:
            told = DEAD_END + (f"\n{told}" if past[-1]["event"] == "stopped" else "")
        draw, (x, y) = ImageDraw.Draw(picture), (1280 - INSET[0] - 16, 720 - INSET[1] - 16)
        draw.rectangle((x - 2, y - 2, 1280 - 15, 720 - 15), fill="white")
        picture.paste(eye, (x, y))
        draw.text((20, 16), f"{plan}, seed {seed}   {now:5.1f} s   score {scores[k]}   speed {speed}\n{told}", fill="white", font=font, stroke_width=2, stroke_fill="black")
        for _ in range(times):
            film.stdin.write(np.asarray(picture).tobytes())

    k = 0
    while k < len(rows) and rows[k, 0] <= last:
        slow = any(-1.0 <= rows[k, 0] - shift - t <= 1.0 for t in matter)
        show(k, "x1" if slow else f"x{FAST}")
        k += 1 if slow else FAST
    show(len(rows) - 1, "cut to the end" if stops is not None else "x1", END_S * FPS)
    film.stdin.close()
    sys.exit(film.wait())


if __name__ == "__main__":
    main(*sys.argv[1:])
