"""Composite the paired Cycles frames, camera telemetry and task score as H.264."""

import argparse
import gzip
import json
import os
import subprocess
import tempfile
from functools import cache, lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from timeline import FPS, IDS

W, H = 1600, 900
INK = (15, 20, 27)
PAPER = (251, 246, 229)
MUTED = (206, 205, 194)
GOLD = (246, 189, 96)
MINT = (124, 224, 185)
HOT = (255, 125, 95)
STROKE = (56, 55, 53)
FONT_DIR = Path(os.getenv("DEJAVU_DIR", "/usr/share/fonts/truetype/dejavu"))


@cache
def font(size, face):
    family = {
        "regular": "Sans",
        "bold": "Sans-Bold",
        "mono": "SansMono",
        "time": "SansMono-Bold",
        "title": "Serif-Bold",
    }[face]
    return ImageFont.truetype(str(FONT_DIR / f"DejaVu{family}.ttf"), size)


def label(draw, x, y, text, size, color=PAPER, face="regular", anchor="lm"):
    draw.text((x, y), str(text), font=font(size, face), fill=color, anchor=anchor)


def diamond(draw, x, y, r, color):
    draw.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=color)


@lru_cache(maxsize=1)
def overlay():
    x = np.arange(W)[None, :]
    y = np.arange(H)[:, None]
    top = np.exp(-((y / 122) ** 2.6)) * np.clip((880 - x) / 300, 0, 1)
    bottom = np.clip((y - 605) / 193, 0, 1) ** 1.35
    a = np.maximum(top * 0.88, bottom * 0.94)
    m = Image.new("RGBA", (W, H), INK + (0,))
    m.putalpha(Image.fromarray(np.uint8(a * 255)))
    return m


def upper(d, t, speed, plan, seed, end=False):
    diamond(d, 58, 57, 29, GOLD)
    diamond(d, 58, 57, 25, INK)
    # Three skewers and a supporting rail.
    for i in (-1, 0, 1):
        j = 58 + 8 * i
        r = 13 - 4 * abs(i)
        d.line((j, 55 - r, j, 55 + r), fill=GOLD, width=3)
    d.line((45, 63, 71, 63), fill=GOLD, width=3)
    label(d, 104, 40, "VALHEIM", 18, GOLD, "bold")
    label(d, 215, 40, "/   IRON COOKING STATION", 18, PAPER, "bold")
    label(d, 105, 78, plan.upper(), 23, MINT if plan == "win" else HOT, "bold")
    label(d, 190, 78, f"Seed {seed:02d}", 21, MUTED, "regular")
    label(d, 313, 78, f"{int(t // 60):02d}:{t % 60:05.2f}", 23, PAPER, "time")
    d.rounded_rectangle((448, 61, 525, 95), 7, GOLD)
    label(d, 487, 78, "END" if end else f"{speed}×", 20, INK, "bold", "mm")
    d.rounded_rectangle(
        (1150, 25, 1572, 302), 6, (12, 18, 24), outline=(157, 136, 103), width=2
    )
    diamond(d, 1172, 281, 6, GOLD)
    label(d, 1188, 281, "STRETCH 3", 16, PAPER, "bold")
    label(d, 1552, 281, "HEAD CAMERA", 16, MUTED, "bold", "rm")


def describe(frame, plan, end):
    t = frame["t"]
    phase = frame["phase"]
    if end:
        return (
            "Both batches served"
            if frame["score"] == 5
            else "One boar portion burned while the lox cooked"
        )
    if t <= 2.8:
        return "Serve five cooked portions before they burn"
    if plan == "lose" and 40.1 <= t < 95.58:
        if frame["states"][0] == "coal":
            return "Boar 1 burned at 50 seconds of heat"
        return "Waiting for Lox 1 leaves Boar 1 on the fire"
    if 37.88 <= t <= 44.1 and plan == "win":
        return "Take Boar 1 now and let Lox 1 keep cooking"
    if phase == "reset":
        return "Start at the prep board"
    name, to, move = phase.split("_")
    who = ["Boar 1", "Lox 1", "Boar 2", "Lox 2", "Lox 3"][IDS.index(name)]
    place = "rack" if to == "rack" else "serving tray"
    origin = "prep board" if to == "rack" else "rack"
    if move == "wait":
        return f"Wait for {who} to cook"
    if move == "ready":
        return f"Return to the {origin} for {who}"
    if move in ("lower", "close", "lift"):
        return f"Lift {who} from the {origin}"
    if move == "carry":
        return f"Carry {who} to the {place}"
    if move in ("place", "release", "clear"):
        return f"Set {who} on the {place}"
    return who


def lower(d, f, plan, end, events):
    score = f["score"]
    label(
        d,
        35,
        740,
        describe(f, plan, end),
        32,
        HOT if end and score < 5 else PAPER,
        "title",
    )
    label(d, 1560, 740, f"{20 * score} / 100", 24, GOLD, "time", "rm")
    d.line((34, 775, W - 34, 775), fill=(170, 156, 137), width=1)
    label(d, 38, 809, "SERVED", 16, GOLD, "bold")
    label(d, 35, 851, f"{score} / 5", 37, MINT if score == 5 else PAPER, "bold")
    delivered = {
        e["item"] for e in events if e["event"] == "delivered" and e["t"] <= f["t"]
    }
    for j, name in enumerate(["Boar 1", "Lox 1", "Boar 2", "Lox 2", "Lox 3"]):
        left = 208 + j * 278
        heat = f["heat"][j] / 100
        state = f["states"][j]
        cook = 25 if j in (0, 2) else 60
        if state == "coal":
            word, color, pct = "Coal", HOT, 1
        elif IDS[j] in delivered:
            word, color, pct = "Served", MINT, 1
        elif state == "cooked":
            word, color, pct = "Cooked", GOLD, heat / (cook * 2)
        elif heat > 0:
            word, color, pct = "Heating", GOLD, heat / (cook * 2)
        else:
            word, color, pct = "Raw", MUTED, 0
        diamond(d, left + 4, 808, 5, color)
        label(d, left + 19, 808, name, 20, PAPER, "bold")
        label(d, left + 238, 808, word, 18, color, "bold", "rm")
        d.rounded_rectangle((left, 832, left + 238, 837), 2, STROKE)
        if pct > 0.005:
            d.rounded_rectangle((left, 832, left + round(238 * pct), 837), 2, color)
        if word in ("Heating", "Cooked", "Raw"):
            tick = left + 119
            d.line((tick, 829, tick, 840), fill=PAPER, width=2)
        extra = f"{heat:.2f} s"
        if word == "Heating":
            extra += f"   /   {cook} s"
        if word == "Cooked":
            extra += f"   /   {2 * cook} s"
        if word == "Raw":
            extra = f"Ready at {cook} s"
        label(d, left, 862, extra, 17, MUTED, "mono")


def compose(f, speed, main, head, trial, plan, end=False):
    with Image.open(main) as full:
        if full.size != (W, H):
            raise ValueError(full.size)
        view = full.convert("RGBA")
    view = Image.alpha_composite(view, overlay())
    d = ImageDraw.Draw(view)
    clock = trial["events"][-1]["t"] if end else f["t"]
    upper(d, clock, speed, plan, trial["seed"], end)
    with Image.open(head) as inset:
        if inset.size != (416, 234):
            raise ValueError(inset.size)
        view.paste(inset, (1153, 28))
    lower(d, f, plan, end, trial["events"])
    return view.convert("RGB")


def ffmpeg():
    if os.environ.get("FFMPEG"):
        return os.environ["FFMPEG"]
    from imageio_ffmpeg import get_ffmpeg_exe

    return get_ffmpeg_exe()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("recording", type=Path)
    p.add_argument("plan", choices=("win", "lose"))
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--limit", type=int)
    p.add_argument("--still", type=int)
    quality = p.add_mutually_exclusive_group()
    quality.add_argument("--crf", type=int, default=19)
    quality.add_argument(
        "--target-mb",
        type=int,
        help="Two passes from the original frame pairs. Approximate size in decimal MB.",
    )
    p.add_argument("--preset", default="slow")
    args = p.parse_args()
    folder = args.folder
    queue = json.loads((folder / "queue.json").read_text())
    with gzip.open(args.recording, "rt") as source:
        trial = json.load(source)

    def picture(n, end=False):
        job = queue[n]
        f = trial["frames"][job["index"]]
        src = folder / "frames"
        return compose(
            f,
            job["speed"],
            src / f"m{n:05}.png",
            src / f"h{n:05}.png",
            trial,
            args.plan,
            end,
        )

    if args.still is not None:
        picture(args.still).save(args.output)
        return
    count = len(queue) if args.limit is None else min(len(queue), args.limit)
    if count <= 0:
        p.error("at least one output frame is required")
    cmd = [
        ffmpeg(),
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-vf",
        "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-preset",
        args.preset,
        "-threads",
        "8",
    ]

    def encode(options):
        with subprocess.Popen(cmd + options, stdin=subprocess.PIPE) as proc:
            for n in range(count):
                image = picture(n)
                proc.stdin.write(image.tobytes())
                if n % 100 == 0:
                    print("Encoded", n, "of", count, flush=True)
            if count == len(queue):
                end = picture(count - 1, True).tobytes()
                for _ in range(FPS * 3):
                    proc.stdin.write(end)
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("video encoding failed")

    output = ["-movflags", "+faststart", str(args.output)]
    if args.target_mb is None:
        encode(["-crf", str(args.crf)] + output)
        return
    if args.target_mb < 1:
        p.error("--target-mb must be a positive integer")
    # Both passes read identical RGB data. Include the terminal hold in the
    # duration and leave space for the MP4 index and stream headers.
    frames = count + (FPS * 3 if count == len(queue) else 0)
    bitrate = int((args.target_mb * 1_000_000 - 250_000) * 8 * FPS / frames)
    with tempfile.TemporaryDirectory() as temp:
        opts = [
            "-refs",
            "5",
            "-b:v",
            str(bitrate),
            "-passlogfile",
            str(Path(temp) / "stats"),
        ]
        print("Analysis pass", flush=True)
        encode(opts + ["-pass", "1", "-f", "null", "-"])
        print("Delivery pass", flush=True)
        encode(opts + ["-pass", "2"] + output)


if __name__ == "__main__":
    main()
