"""Render an actual 20 Hz recording, including every phase, with a wrist inset.

Usage: python film.py recordings/win-100.npz downloads/win.mp4 --quality 2
The movie needs EGL, Pillow and an ffmpeg binary with libx264. No network I/O.
"""

import argparse
import json
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from env import layout
from env.camera import Camera
from env.mesh import font

FAIR = layout.KIND == "fair"
SIZE = (1600, 900)
DARK = "#0c2525"
PANEL = "#133535"
RULE = "#385b57"
PALE = "#c1d6ce"
PAPER = "#fcf8e9"
GOLD = "#ffce76"
MINT = "#96f1c1"
CORAL = "#ffac91"
FPS = 20
face = lru_cache(maxsize=40)(font)


def write(d, x, y, s, size=20, ink=PAPER, *, bold=True, serif=False, anchor="lm", width=480):
    """Fit the label to its column, even with a substitute font."""
    s = str(s)
    f = face(size, serif, bold)
    while d.textlength(s, font=f) > width and size > 12:
        size -= 1
        f = face(size, serif, bold)
    d.text((x, y), s, font=f, fill=ink, anchor=anchor)


def frames(t, events):
    """Indices of retained frames. Dwell at 1× for the last 2 s before key events."""
    slow = t < 3.4
    for e in events:
        if e["event"] in ("placed", "bell", "cooking", "ready", "incomplete_start", "batch_disturbed"):
            slow |= (t >= e["t"] - 2.05) & (t <= e["t"] + 0.35)
    j = 0
    while j < len(t) - 1:
        count = 1 if slow[j] else min(4, len(t) - 1 - j)
        while count > 1 and slow[j + 1 : j + count].any():
            count -= 1
        yield j, count
        j += count
    yield len(t) - 1, 0


def progress(events):
    board, heating, meals = {}, {}, {}
    for e in events:
        kind = e["event"]
        if kind == "placed":
            board[e["cell"]] = e["name"]
        elif kind == "removed":
            board.pop(e["cell"], None)
        elif kind == "cooking":
            heating[e["pot"]] = e["t"] + e["duration_s"]
        elif kind == "ready":
            meals[e["pot"]] = e["dish"]
    return board, heating, meals


def fair_panel(d, board, last):
    from env.rules import GOODS

    count = {}
    for name in board.values():
        cat = GOODS[name][0]
        count[cat] = count.get(cat, 0) + 1
    write(d, 1186, 395, "EXHIBITS", 16, PALE)
    write(d, 1574, 394, f"{len(board)}  /  9", 26, anchor="rm")
    for i, category in enumerate(("artisan", "vegetable", "fruit", "animal")):
        y = 442 + i * 43
        amount = count.get(category, 0)
        write(d, 1186, y, category.title(), 21, bold=False)
        for j in range(9):
            x = 1328 + j * 22
            d.rounded_rectangle((x, y - 8, x + 16, y + 8), 3, fill=GOLD if j < amount else RULE)
        write(d, 1574, y, amount, 21, anchor="rm")
    d.line((1186, 604, 1574, 604), fill=RULE, width=2)
    write(d, 1186, 636, "Distinct categories", 21, bold=False)
    write(d, 1574, 636, len(count), 25, MINT, anchor="rm")
    if "parts" in last:
        p = last["parts"]
        line = f"{p['base']} base + {p['quantity']} size + {p['items']} items + {p['categories']} variety"
    else:
        line = "Each new category adds 5 points."
    write(d, 1186, 680, line, 19, PALE, bold=False, width=390)


def pots_panel(d, board, heating, meals, now):
    for pot in range(2):
        top = 394 + pot * 158
        batch = [board[i] for i in range(4 * pot, 4 * pot + 4) if i in board]
        write(d, 1186, top, f"POT  0{pot + 1}", 16, PALE)
        write(d, 1574, top, f"{len(batch)}  /  4", 22, anchor="rm")
        for i in range(4):
            x = 1186 + 99 * i
            label = batch[i] if i < len(batch) else ""
            clr = {"monster": "#893852", "morsel": "#9d422c", "berries": "#3d557c", "": RULE}
            d.rounded_rectangle((x, top + 24, x + 91, top + 60), 5, fill=clr[label])
            write(d, x + 45, top + 42, label.title() or "–", 16, PAPER, anchor="mm", width=84)
        if pot in meals:
            label = meals[pot]
            colour = MINT if label == "Meatballs" else CORAL
        elif pot in heating:
            label = f"Cooking   {max(0.0, heating[pot] - now):.1f} s"
            colour = GOLD
        else:
            label = "Ready to start" if len(batch) == 4 else "Loading" if batch else "Standby"
            colour = PAPER
        write(d, 1186, top + 98, label, 25, colour)
        d.line((1186, top + 129, 1574, top + 129), fill=RULE, width=2)


def scene(cam, data, info, j, speed):
    now = float(data["t"][j])
    end = speed == 0
    records = [e for e in info["events"] if e["t"] <= now + 1e-5]
    last = records[-1] if records else {}
    board, heating, meals = progress(records)
    plan = info["condition"]
    titles = {
        "win": ("Maximize fair points", "Split the monster portions"),
        "lose": ("Maximize sale price", "Group the monster portions"),
        "shortcut": ("Move one jar twice", "Underfill both cookers"),
    }
    title = titles.get(plan, (plan, plan))[int(not FAIR)]
    if info["off"]:
        title = "Off · " + ", ".join(info["off"]).replace("_", " ")
    result = Image.new("RGB", SIZE, DARK)
    d = ImageDraw.Draw(result)
    d.rectangle((1160, 88, 1599, 845), fill=PANEL)
    for name, sz, xy in (("player", (1160, 758), (0, 88)), ("wrist", (400, 225), (1180, 108))):
        raw = cam.draw(data["xpos"][j], data["xquat"][j], records, now, name, sz)
        result.paste(Image.fromarray(raw), xy)
    d.rectangle((1180, 333, 1579, 363), fill=DARK)
    write(d, 1193, 348, "WRIST CAMERA", 14, PALE)
    write(d, 1568, 348, "PANDA", 14, PALE, anchor="rm")
    label = "STARDEW VALLEY" if FAIR else "DON’T STARVE TOGETHER"
    write(d, 28, 22, "GAME2SIM     /     " + label, 15, GOLD)
    write(d, 26, 58, "The fair display" if FAIR else "Two pots, one pantry", 33, serif=True)
    for x in (465, 972, 1128, 1394):
        d.line((x, 18, x, 70), fill=RULE, width=2)
    write(d, 494, 23, "PLAN    /    " + plan.split("-")[0].upper(), 16, GOLD, width=452)
    write(d, 493, 58, title, 25, width=452)
    write(d, 1000, 23, "SEED", 16, PALE)
    write(d, 1000, 58, info["seed"], 26, width=112)
    write(d, 1160, 23, "SIMULATION", 16, PALE)
    write(d, 1159, 58, f"{now:05.2f} s", 26)
    write(d, 1422, 23, "PLAYBACK", 16, PALE)
    write(d, 1422, 58, "Hold · 0×" if end else f"{speed}×", 25, GOLD, width=150)
    if FAIR:
        fair_panel(d, board, last)
    else:
        pots_panel(d, board, heating, meals, now)
    d.rectangle((1160, 711, 1599, 845), fill=DARK)
    write(d, 1186, 742, "JUDGED SCORE" if FAIR else "HUNGER VALUE", 16, PALE)
    write(d, 1184, 796, f"{data['score'][j]:g}", 49, GOLD, width=168)
    write(d, 1574, 780, "Goal  ≥ 90" if FAIR else "Target order", 20, PAPER, anchor="rm")
    write(d, 1574, 810, "First place" if FAIR else "2 × Meatballs", 18, PALE, bold=False, anchor="rm")
    d.rectangle((0, 843, 1599, 846), fill=RULE)
    d.rectangle((0, 843, round(1599 * now / max(0.01, float(data["t"][-1]))), 846), fill=GOLD)
    ids = np.flatnonzero(data["held"][j])
    desc = info["actions"][int(data["actions"][j])].capitalize()
    if len(ids):
        desc += "   /   " + info["setup"]["stock"][int(ids[0])].title()
    elif desc == "Wait" and heating:
        desc = "Wait for the final batch"
    note = "9 exhibits   ·   1 judging bell" if FAIR else "4 portions per pot   ·   2 start switches"
    color = PALE
    if end:
        label = last.get("event", "end of recording").replace("_", " ").capitalize()
        desc = {
            "Below 90": "Below 90 points",
            "Order complete": "Order complete",
            "First place": "First place",
            "Wrong dish": "Wrong dish",
        }.get(label, label)
        if FAIR and "parts" in last:
            note = f"{len(board)} on display   ·   {last['parts']['categories']} category points"
        elif not FAIR and len(meals) == 2:
            note = "   +   ".join(meals[i] for i in (0, 1))
        color = MINT if info["completed"] else CORAL
    write(d, 27, 874, "FINAL" if end else "ACTION", 16, GOLD)
    write(d, 142, 874, desc, 22, color if end else PAPER, width=660)
    write(d, 1574, 874, note, 21, color, bold=False, anchor="rm", width=730)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("recording", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--quality", type=int, choices=(1, 2), default=2)
    ap.add_argument("--seconds", type=float, help="limit the output to a pilot clip")
    ap.add_argument("--still", type=float, help="write a PNG at this simulated second")
    args = ap.parse_args()
    with np.load(args.recording, allow_pickle=False) as f:
        data = {k: f[k] for k in ("t", "xpos", "xquat", "actions", "held", "score")}
        info = json.loads(str(f["info"]))
    if info["hz"] != FPS or len(info["setup"]["stock"]) != (12 if FAIR else 8):
        raise ValueError("use a 20 Hz recording from this task")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    cam = Camera(info["setup"], args.quality)
    try:
        if args.still is not None:
            j = int(np.argmin(abs(data["t"] - args.still)))
            scene(cam, data, info, j, 0 if j == len(data["t"]) - 1 else 1).save(args.output)
            return
        cmd = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1600x900",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "medium",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(args.output),
        ]
        timeline = list(frames(data["t"], info["events"]))
        if args.seconds:
            timeline = timeline[: round(args.seconds * FPS)]
        print(f"{args.recording.name} · {len(timeline)} rendered frames", flush=True)
        movie = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            for k, (j, speed) in enumerate(timeline):
                raw = scene(cam, data, info, j, speed).tobytes()
                for _ in range(1 if speed else 3 * FPS):
                    movie.stdin.write(raw)
                if k % 100 == 0:
                    print(f"{k}/{len(timeline)} · {data['t'][j]:.2f} s", flush=True)
        finally:
            movie.stdin.close()
            code = movie.wait()
        if code:
            raise RuntimeError(f"ffmpeg exit status {code}")
    finally:
        cam.close()


if __name__ == "__main__":
    main()
