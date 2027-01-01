"""Turns a recording into a video: the view of a player, the wrist camera in a corner, and what the game shows.

    RECORDINGS=recordings python -m env.trial ...        (or run_trials.py with RECORDINGS set) records trials
    MUJOCO_GL=egl python -m env.film recordings/win-0.jsonl.gz win-0.mp4

Needs pillow and ffmpeg besides the simulator. The colours of the food and of the hot grill are only drawn: the
rules decide when food is cooked, and the picture shows it. The screen panels show what the game shows a player.
"""

import argparse
import gzip
import json
import subprocess
import sys

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.kitchen import Kitchen

W, H = 1280, 720
INSET = (352, 198)
FPS = 25
FAST = 8  # how much faster the waits run
FASTER = 24  # and the time after the plan has ended
HOLD_S = 2.5  # the last picture stays this long
STEPS = [("ticket", "Pull the ticket"), ("grill on", "Turn on the grill"), ("bacon cooked", "Cook the bacon"), ("egg cooked", "Cook the egg")]
COLOURS = {  # drawn only
    "bacon": {"raw": (0.93, 0.55, 0.55, 1), "cooked": (0.62, 0.33, 0.16, 1), "burnt": (0.13, 0.09, 0.07, 1)},
    "fried": {"raw": (0.98, 0.70, 0.30, 1), "cooked": (1.0, 0.93, 0.62, 1), "burnt": (0.35, 0.25, 0.12, 1)},
}
SAID = {"ticket pulled": "Ticket pulled", "dial on": "Grill on", "egg cracked": "Egg cracked", "cooked": "{item} cooked",
        "burnt": "{item} burnt", "bell up": "Bell comes up", "bell pressed": "Bell pressed", "served": "Order served",
        "time is up": "Time is up (our limit, the game has none)"}


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as file:
        head = json.loads(file.readline())
        return head, [json.loads(line) for line in file]


def pace(head, rows):
    """How many rows each frame moves on: 1 near anything that matters, FAST during long waits."""
    soon = sorted(e["t"] for e in head["events"] if e["event"] not in ("board",))
    out = []
    for row in rows:
        t = row["t"]
        busy = row["doing"] not in ("done", "wait for the grill", "wait for the bell", "nothing yet") or row["held"]
        near = any(t - 1.0 <= e <= t + 2.0 for e in soon)
        out.append(1 if busy or near else FASTER if row["doing"] == "done" else FAST)
    return out


def text(draw, xy, words, size, fill=(255, 255, 255), box=None):
    font = ImageFont.load_default(size=size)
    if box:
        l, t, r, b = draw.textbbox(xy, words, font=font)
        draw.rectangle((l - 8, t - 6, r + 8, b + 6), fill=box)
    draw.text(xy, words, font=font, fill=fill)


def panels(img, head, row, speed, banner):
    draw = ImageDraw.Draw(img, "RGBA")
    # the screen of the game: the order and its steps
    draw.rectangle((16, 16, 330, 196), fill=(20, 24, 30, 210))
    text(draw, (30, 24), "Classic Breakfast", 24)
    for i, (key, words) in enumerate(STEPS):
        done = key in row["board"]
        draw.rectangle((30, 64 + 32 * i, 50, 84 + 32 * i), fill=(60, 200, 90) if done else (90, 90, 90))
        text(draw, (62, 62 + 32 * i), words, 20, fill=(140, 240, 160) if done else (210, 210, 210))
    if row["bell"]:
        text(draw, (30, 208), "Bell is up", 22, fill=(20, 20, 20), box=(250, 205, 60))
    # what the trial is
    done = "served" if head["completed"] else "not served"
    lines = [f"plan: {head['plan']}   seed: {head['seed']}" + (f"   off: {', '.join(head['rules_off'])}" if head["rules_off"] else ""),
             f"t = {row['t']:6.1f} s    score {row['score']} / 4", f"speed x{speed}" + ("" if speed == 1 else "  (waiting)")]
    for i, words in enumerate(lines):
        text(draw, (W - 470, 24 + 30 * i), words, 22, box=(20, 24, 30, 200))
    text(draw, (24, H - 52), f"robot: {row['doing']}", 24, box=(20, 24, 30, 200))
    if banner:
        font = ImageFont.load_default(size=40)
        l, t, r, b = draw.textbbox((0, 0), banner, font=font)
        x = (W - (r - l)) // 2
        draw.rectangle((x - 20, 130, x + (r - l) + 20, 130 + (b - t) + 30), fill=(250, 205, 60, 235))
        draw.text((x, 140), banner, font=font, fill=(20, 20, 20))
    text(draw, (24, H - 92), f"Boxes version. Trial result: {done}, score {head['score']}. Food colours and grill glow are drawn from the rules", 16,
         fill=(230, 230, 230), box=(20, 24, 30, 160))


def film(path, out, start_s=0.0, end_s=None):
    head, rows = read(path)
    k = Kitchen(head["seed"])
    m, d = k.m, k.d
    main, wrist = mujoco.Renderer(m, H, W), mujoco.Renderer(m, INSET[1], INSET[0])
    geom = {name: m.geom(name).id for name in ("bacon", "fried", "grill")}
    grill_rgba = m.geom_rgba[geom["grill"]].copy()
    said = [(e["t"], SAID[e["event"]].format(item=e.get("item", "").capitalize())) for e in head["events"] if e["event"] in SAID]
    speeds = pace(head, rows)
    ffmpeg = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                               "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(out)], stdin=subprocess.PIPE)
    i, frames = 0, 0
    while i < len(rows):
        row = rows[i]
        if row["t"] < start_s or (end_s is not None and row["t"] > end_s):
            i += 1
            continue
        d.qpos[:] = row["qpos"]
        mujoco.mj_forward(m, d)
        m.geom_rgba[geom["bacon"]] = COLOURS["bacon"][row["food"]["bacon"]]
        if row["food"]["egg"] != "whole":
            m.geom_rgba[geom["fried"]] = COLOURS["fried"][row["food"]["egg"]]
        m.geom_rgba[geom["grill"]] = (0.38, 0.10, 0.06, 1) if row["hot"] else grill_rgba
        main.update_scene(d, camera="player")
        wrist.update_scene(d, camera="wrist")
        img = Image.fromarray(main.render())
        img.paste(Image.fromarray(wrist.render()), (W - INSET[0] - 20, H - INSET[1] - 20))
        ImageDraw.Draw(img).rectangle((W - INSET[0] - 22, H - INSET[1] - 22, W - 18, H - 18), outline=(255, 255, 255), width=2)
        banner = next((words for t, words in reversed(said) if t <= row["t"] < t + 1.8), None)
        panels(img, head, row, speeds[i], banner)
        ffmpeg.stdin.write(img.tobytes())
        frames += 1
        if i == len(rows) - 1:  # the end stays, with what decided it
            banner = next((words for t, words in reversed(said) if t <= row["t"] + 0.1), None)
            panels(img := Image.fromarray(main.render()), head, row, 1, banner)
            img.paste(Image.fromarray(wrist.render()), (W - INSET[0] - 20, H - INSET[1] - 20))
            for _ in range(round(HOLD_S * FPS)):
                ffmpeg.stdin.write(img.tobytes())
                frames += 1
        i += speeds[i]
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        sys.exit("ffmpeg failed")
    print(f"{out}: {frames} frames, {frames / FPS:.1f} s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("recording")
    parser.add_argument("out")
    parser.add_argument("--start", type=float, default=0.0, help="first second of the trial to show")
    parser.add_argument("--end", type=float, help="last second of the trial to show")
    args = parser.parse_args()
    film(args.recording, args.out, args.start, args.end)
