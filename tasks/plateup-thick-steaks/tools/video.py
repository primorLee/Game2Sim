"""Makes a video of a trial from its recording. Nothing is played again. The corner shows the camera of the robot.

    python tools/video.py <recording> <out.mp4>

<recording> is the name of a file in recordings/ without its ending, such as win-0. The labels come from the events of the trial. The speed
is 1 around the moments that matter and FAST between them, and the picture says which. Needs what tools/picture.py needs, and ffmpeg.
"""

import json
import math
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from picture import FOLDER, HIGH, VIEWS, WIDE, Painter  # makes the folder env/ known, so it comes first
from env.level import COUNTER_X, DEEP, TABLE_LONG, TABLE_X, TOP, make
from env.rules import NUMBERS, STAGES

FPS, FAST, BEFORE_S, AFTER_S, END_S, INSET = 20, 6, 2, 1, 5, (352, 198)  # the last picture stands still for END_S
MATTERS = ("order taken", "served", "washed", "thrown", "not taken", "patience ran out", "the plan stops", "stopped", "completed")
PLANS = {
    "win": "Plan: both steaks of one table first",
    "lose": "Plan: one steak for each table first",
    "shortcut": "Plan: serve the steaks raw",
}
FILL = {"raw": "#c33", "rare": "#b5634a", "medium": "#9a6238", "well done": "#6e4726", "burnt": "#222"}
GOOD, LATE, PANEL = "#4caf50", "#e53935", (20, 20, 24, 215)
FONT, SMALL = ImageFont.load_default(24), ImageFont.load_default(17)


def on_screen(point):
    """Where a point of the room is in the picture of the view `room`."""
    at, distance, azimuth, elevation = VIEWS["room"]
    a, e = math.radians(azimuth), math.radians(elevation)
    ahead = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    right = np.array([math.sin(a), -math.cos(a), 0.0])
    off = np.array(point) - (np.array(at) - distance * ahead)
    scale = HIGH / 2 / math.tan(math.radians(45) / 2) / (off @ ahead)
    return WIDE / 2 + scale * (off @ right), HIGH / 2 - scale * (off @ np.cross(right, ahead))


def table_state(events, table, now, off=()):
    """What a table waits for, and how much of its patience is left: a line, a part from 0 to 1, and the seconds. Without the rule in `off`
    there is no patience to show."""
    mine = [e for e in events if e.get("table") == table and e["t"] <= now]
    taken = next((e for e in mine if e["event"] == "order taken"), None)
    served = [e for e in mine if e["event"] == "served"]
    if taken is None:
        ready = next((e["t"] for e in mine if e["event"] == "ready to order"), None)
        if ready is None:
            return "reads the menu", None, None
        line, phase, since = "wants to order", "order", ready
    else:
        left = list(taken["order"])
        for e in served:
            left.remove(e["done"] if e["done"] in left else left[0])  # as in env/rules.py: without `right dish` a guest takes any steak
        if not left:
            return "has everything", 1, None
        line = "waits for " + " + ".join(left)
        phase, since = ("delivery", served[0]["t"]) if served else ("food", taken["t"])
    if f"{phase} patience" in off:
        return line, None, None
    most = NUMBERS[f"{phase}_patience"][1]
    rest = max(0.0, most - (now - since))
    return line, rest / most, rest


def hob_state(events, hob, now):
    """What lies on a hob and how far it is done, or None."""
    mine = [e for e in events if e["t"] <= now and e.get("hob") == hob and e["event"] in ("on hob", "off hob")]
    if not mine or mine[-1]["event"] == "off hob":
        return None
    steak = mine[-1]["steak"]
    done = [e["done"] for e in events if e["t"] <= now and e["event"] == "cooked" and e["steak"] == steak]
    return done[-1] if done else "raw"


def label(draw, x, y, title, line, part=None, rest=None, color=GOOD):
    """A small panel with its top right corner at x, y."""
    told = f"{line}, {rest:.0f} s left" if rest is not None else line
    wide = max(draw.textlength(title, SMALL), draw.textlength(told, SMALL)) + 16
    x, y = max(6, min(x, WIDE - 6) - wide), max(6, y)
    draw.rounded_rectangle((x, y, x + wide, y + (56 if part is not None else 46)), 6, fill=PANEL)
    draw.text((x + 8, y + 3), title, "#ffd54f", SMALL)
    draw.text((x + 8, y + 23), told, "white", SMALL)
    if part is not None:
        draw.rectangle((x + 8, y + 47, x + wide - 8, y + 51), fill="#555")
        if part > 0:
            draw.rectangle((x + 8, y + 47, x + 8 + (wide - 16) * part, y + 51), fill=color if part > 0.3 else LATE)


def told_by(e, first=False):
    """One event as a sentence, or None when the labels show it already. `first` marks a first dish whose partner has to come in time."""
    table = f"table {e['table'] + 1}" if "table" in e else ""
    return {
        "order taken": lambda: f"Order of {table}: {' and '.join(e['order'])}",
        "served": lambda: f"Served at {table}: {e['done']}" + (f". The partner now waits {NUMBERS['delivery_patience'][1]:.0f} s at most" if first else ""),
        "scrubbing": lambda: "Scrubs a dirty dish in the sink",
        "washed": lambda: "The dish is clean",
        "not taken": lambda: f"Not taken at {table}",
        "thrown": lambda: f"Thrown: {e['thing']}",
        "patience ran out": lambda: f"{table.capitalize()} waited too long for its second dish. The run is lost" if e.get("phase", "delivery") == "delivery" else f"{table.capitalize()} ran out of patience. The run is lost",
        "the plan stops": lambda: f"The plan stops: {e['reason']}",
        "stopped": lambda: f"Stopped: {e['reason']}",
        "completed": lambda: "All guests are served. The round is won",
    }.get(e["event"], lambda: None)()


def main(name, out):
    saved = np.load(FOLDER / "recordings" / f"{name}.npz")
    rows, stages, dirt, events = saved["rows"], saved["stages"], saved["dirt"], json.loads(str(saved["events"]))
    plan, seed, *off = name.split("-")
    off = [rule.removesuffix("_off").replace("_", " ") for rule in off]
    level, painter, shift = make(int(seed)), Painter(int(seed)), rows[0, 0] - 0.05  # the clock of the game starts with the trial
    price = NUMBERS["price"][1] * sum(len(order) for order in level.orders)
    served = [e for e in events if e["event"] == "served"]
    first = [next(e for e in served if e["table"] == table) for table in {e["table"] for e in served}] if "delivery patience" not in off else []
    matter = [e["t"] for e in events if e["event"] in MATTERS]
    heading = PLANS.get(plan, plan) + (f"   ({', '.join(off)} off)" if off else "")
    film = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDE}x{HIGH}", "-r", str(FPS), "-i", "-",
                             "-pix_fmt", "yuv420p", "-crf", "23", "-movflags", "+faststart", out], stdin=subprocess.PIPE)

    def show(k, speed, times=1, now=None):
        """Without `now` the clock is that of the row. The last event comes up to one row after the last row."""
        now = float(rows[k, 0] - shift) + 0.05 if now is None else now
        coins = next((e["score"] for e in reversed(events) if e["t"] <= now), 0)
        picture = painter.draw(rows[k, 1:], stages[k], dirt[k], *VIEWS["room"]).copy()
        eye = painter.draw(rows[k, 1:], stages[k], dirt[k]).resize(INSET, Image.Resampling.LANCZOS)
        draw, (x, y) = ImageDraw.Draw(picture, "RGBA"), (WIDE - INSET[0] - 14, HIGH - INSET[1] - 14)
        draw.rectangle((0, 0, WIDE, 74), fill=PANEL)
        draw.text((16, 8), heading, "white", FONT)
        draw.text((WIDE - 16, 8), f"seed {seed}   {min(now, events[-1]['t']):5.1f} s   coins {coins} of {price}   {speed}", "white", FONT, anchor="ra")
        past = [line for e in events if e["t"] <= now and (line := told_by(e, e in first))]
        draw.text((16, 40), past[-1] if past else "", "#ffd54f", FONT)
        for i, ty in enumerate(level.tables):
            sx, sy = on_screen((TABLE_X + DEEP / 2, ty - TABLE_LONG / 2, TOP))  # on the front of the cloth, where it hides no dish of this table. It can hide a guest of a nearer one
            line, part, rest = table_state(events, i, now, off)
            label(draw, sx, sy + 12, f"Table {i + 1}", line, part, rest)
        for i, hy in enumerate(level.hobs):
            done = hob_state(events, i, now)
            sx, sy = on_screen((COUNTER_X + DEEP / 2 + 0.05, hy, TOP))
            part = (["raw", *STAGES].index(done) / len(STAGES)) if done else 0
            told = f"Hob {i + 1}: {done or 'empty'}"
            draw.rounded_rectangle((sx, sy - 13, sx + 150, sy + 13), 5, fill=PANEL)
            draw.text((sx + 7, sy - 11), told, "white", SMALL)
            draw.rectangle((sx, sy + 10, sx + 150 * part, sy + 13), fill=FILL[done or "raw"])
        draw.rectangle((x - 2, y - 2, WIDE - 13, HIGH - 13), fill="white")
        picture.paste(eye, (x, y))
        draw.text((x + 8, y + 5), "camera of the robot", "white", SMALL, stroke_width=2, stroke_fill="black")
        for _ in range(times):
            film.stdin.write(np.asarray(picture).tobytes())

    k = 0
    while k < len(rows):
        now = rows[k, 0] - shift
        slow = any(t - BEFORE_S <= now <= t + AFTER_S for t in matter)
        show(k, "speed x1" if slow else f"speed x{FAST}")
        k += 1 if slow else FAST
    show(len(rows) - 1, "end", END_S * FPS, events[-1]["t"])
    film.stdin.close()
    sys.exit(film.wait())


if __name__ == "__main__":
    main(*sys.argv[1:])
