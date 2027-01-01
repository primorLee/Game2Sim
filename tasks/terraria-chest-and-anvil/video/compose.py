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
from timeline import FPS

W, H = 1600, 900
INK = (9, 23, 26)
JADE = (105, 221, 207)
SKY = (139, 196, 244)
PAPER = (251, 246, 229)
MUTED = (206, 205, 194)
GOLD = (246, 189, 96)
MINT = (124, 224, 185)
HOT = (255, 125, 95)
STROKE = (54, 72, 74)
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
    diamond(d, 58, 57, 29, JADE)
    diamond(d, 58, 57, 25, INK)
    # A small line drawing of the anvil.
    d.polygon(
        [
            (42, 49),
            (73, 49),
            (69, 55),
            (62, 57),
            (62, 62),
            (67, 66),
            (48, 66),
            (53, 62),
            (53, 56),
            (47, 54),
        ],
        fill=JADE,
    )
    d.line((47, 68, 68, 68), fill=JADE, width=2)
    label(d, 104, 40, "TERRARIA", 18, JADE, "bold")
    label(d, 220, 40, "/   CHEST & ANVIL", 18, PAPER, "bold")
    label(d, 105, 78, plan.upper(), 23, MINT if plan == "win" else HOT, "bold")
    label(d, 190, 78, f"Seed {seed:02d}", 21, MUTED)
    label(d, 313, 78, f"{int(t // 60):02d}:{t % 60:05.2f}", 23, PAPER, "time")
    d.rounded_rectangle((448, 61, 525, 95), 7, JADE)
    label(d, 487, 78, "END" if end else f"{speed}×", 20, INK, "bold", "mm")
    d.rounded_rectangle(
        (1150, 25, 1572, 302), 6, (10, 21, 24), outline=(107, 169, 159), width=2
    )
    diamond(d, 1172, 281, 6, JADE)
    label(d, 1188, 281, "STRETCH 3", 16, PAPER, "bold")
    label(d, 1552, 281, "HEAD CAMERA", 16, MUTED, "bold", "rm")


def describe(f, plan, end, events):
    phase = f["phase"]
    if end:
        return (
            "Delivered both products"
            if len(f["delivered"]) == 2
            else "Anvil rejected. Four iron bars and one lead bar remain"
        )
    if phase in ("look", "raise"):
        return "Make a chest and an anvil from a single supply"
    name, dest, _move = phase.split("_")
    if dest == "forge":
        if name not in f["live"]:
            return "Three pieces of ore produced one iron bar"
        return f"Smelt three pieces of iron ore   /   Batch {name[-1]} of 3"
    if dest == "stock":
        return "Return the new iron bar to the stock mat"
    if name.startswith("wood"):
        return f"Stage four pieces of wood   /   Bundle {name[-1]} of 2"
    if dest == "output":
        target = "chest" if name == "chest" else "anvil"
        return f"Move the finished {target} to the output bench"
    if name not in f["live"] and "anvil" in f["outputs"]:
        return "Five iron bars produced one anvil"
    if name not in f["live"] and "chest" in f["outputs"]:
        return "Chest crafted. The other five bars must make an anvil"
    if "chest" not in f["outputs"]:
        if name == "Pb1":
            return "Choose the first lead bar for the chest"
        if name == "Pb2":
            return "Spend the second lead bar to save all five iron bars"
        return "Spend an iron bar on the chest and keep one lead bar"
    if name.startswith("Pb"):
        return "A lead bar cannot complete an iron anvil"
    if plan == "lose" and "Pb2" in f["desk"]:
        return "One lead bar is already staged with the iron"
    return "Stage five bars of one metal for the anvil"


def count_bars(identities):
    return tuple(sum(name.startswith(k) for name in identities) for k in ("Fe", "Pb"))


def metals(identities):
    a, b = count_bars(identities)
    return f"{a} Fe   {b} Pb"


def lower(d, f, plan, end, events):
    word = describe(f, plan, end, events)
    score = f["score"]
    desk = f["desk"]
    recipe = next(
        (e for e in events if e["event"] == "chest" and e["t"] <= f["t"]), None
    )
    added = 0 if not recipe else 1
    anvil = "anvil" in f["outputs"]
    ore = min(3, score)
    label(d, 35, 740, word, 31, HOT if end and score < 5 else PAPER, "title")
    label(d, 1560, 740, f"{f['benchmark_score']} / 100", 24, JADE, "time", "rm")
    d.line((34, 775, W - 34, 775), fill=(136, 170, 165), width=1)
    label(d, 38, 809, "RECIPES", 16, JADE, "bold")
    label(d, 35, 851, f"{score} / 5", 37, MINT if score == 5 else PAPER, "bold")
    finished = len(f["delivered"])
    live = f["live"]
    if recipe:
        chest_status = metals(recipe["inputs"])
    else:
        billets = 4 * sum(n.startswith("wood") for n in desk)
        count = sum(count_bars(desk))
        chest_status = f"{billets} wood   {count} bar" + ("" if count == 1 else "s")
    if anvil:
        anvil_status = "5 Fe   0 Pb"
    elif recipe:
        anvil_status = metals(desk)
    else:
        anvil_status = "5 of one metal"
    mixed = recipe and not anvil and min(count_bars(live)) > 0
    cells = [
        (209, 204, "Smelts", f"{ore} of 3", ore, 3, GOLD),
        (452, 209, "Bars left", metals(live), sum(count_bars(live)), 7, SKY),
        (700, 280, "Chest", chest_status, added, 1, JADE),
        (
            1019,
            260,
            "Anvil",
            anvil_status,
            1 if anvil else sum(count_bars(desk)) if recipe else 0,
            1 if anvil else 5,
            HOT if mixed else JADE,
        ),
        (1318, 238, "Delivered", f"{finished} of 2", finished, 2, MINT),
    ]
    for left, width, title, detail, value, total, accent in cells:
        diamond(d, left + 5, 808, 5, accent)
        label(d, left + 20, 808, title, 20, PAPER, "bold")
        step = (width + 5) / total
        for i in range(total):
            x = left + round(step * i)
            x2 = left + round(step * (i + 1)) - 5
            d.rounded_rectangle((x, 832, x2, 837), 2, accent if i < value else STROKE)
        label(d, left, 862, detail, 18, HOT if accent == HOT else MUTED, "mono")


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
