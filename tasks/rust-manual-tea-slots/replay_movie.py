"""Build a silent diagnostic film from one logged trace, with timestamp-matched wrist RGB."""

import subprocess
import sys
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

import mujoco as mj
from PIL import Image, ImageDraw, ImageFont

from env.arm import NAME
from env.layout import RECIPE, layout
from env.rules import NUMBERS
from env.scene import build
from replay_view import reader


@lru_cache(maxsize=24)
def font(size, bold=False):

    return ImageFont.load_default(size=size)


def run(folder, plan, seed):
    rows = reader(folder / f"{plan}-{seed}.jsonl.gz")
    stamps = [r["t"] for r in rows]
    events = [e for r in rows for e in r["events"]]
    L = layout(seed)
    m = build(L)
    d = mj.MjData(m)
    video = folder / f"{plan}.mp4"
    process = subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1280x720",
            "-r",
            "20",
            "-i",
            "-",
            "-an",
            "-vcodec",
            "libx264",
            "-threads",
            "3",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "16",
            "-movflags",
            "+faststart",
            str(video),
        ],
        stdin=subprocess.PIPE,
    )
    colors = {"Y": "#ffbb39", "R": "#f96556", "B": "#559ffd", "-": "#44525a"}
    t = 0.0
    # Public policies lack the reference plan's lift diagnostic. Use the
    # first bilateral contact for camera timing only, never for scoring.
    first = next(
        (e["t"] for e in events if e["event"] == "grasp"),
        next((r["t"] for r in rows if r["held"]), float("inf")),
    )
    key_times = [
        e["t"]
        for e in events
        if e["event"]
        in ("opened", "selected", "grasp", "seated", "press", "batch_completed")
    ]
    with mj.Renderer(m, 720, 1280) as r, mj.Renderer(m, 162, 288) as wr:
        frame = 0
        while True:
            idx = max(0, bisect_right(stamps, t) - 1)
            row = rows[idx]
            d.qpos[:] = row["q"]
            mj.mj_forward(m, d)
            r.update_scene(
                d,
                camera="main"
                if row["t"] < 1.8 or first < row["t"] < first + 3.2
                else "bench",
            )
            img = r.render()
            wr.update_scene(d, camera="wrist")
            inset = wr.render()
            img[77:245, 972:1266] = [19, 35, 39]
            img[80:242, 975:1263] = inset
            canvas = Image.fromarray(img)
            g = ImageDraw.Draw(canvas)
            for y1, y2 in [(0, 47), (652, 720), (245, 273)]:
                x1, x2 = (972, 1265) if y1 == 245 else (0, 1280)
                g.rectangle((x1, y1, x2, y2), fill="#112328")

            def line(x, y, txt, size=18, color="#f7f9f6", bold=False, g=g):
                g.text(
                    (x, y),
                    txt,
                    font=font(size, bold),
                    fill=color,
                    stroke_width=1 if bold else 0,
                )

            line(24, 14, NAME, 18, "#9aebd1", True)
            line(
                258,
                14,
                "GOAL   1 BASIC " + L["request"].upper() + " TEA",
                18,
                "white",
                True,
            )
            line(626, 15, "SLOT ORDER", 14, "#bad0cb", True)
            for j, c in enumerate(RECIPE[L["request"]]):
                x = 740 + 30 * j
                g.ellipse((x, 14, x + 18, 32), fill=colors[c])
            line(938, 16, f"{plan.upper()}   Seed {seed}", 14, "#bad0cb")
            remaining = NUMBERS["limit_s"][1] - row["t"]
            line(1080, 14, f"LEFT   {remaining:06.2f} s", 18, "white", True)
            line(987, 250, "WRIST CAMERA", 14, "#b4d9cf", True)
            pattern = "----"
            opened = selected = False
            msg = (
                "Slide cover open"
                if plan in ("win", "lose")
                else "Set recipe and open cover"
            )
            progress = 0
            for e in events:
                if e["t"] > row["t"]:
                    break
                pattern = e.get("pattern", pattern)
                z = e["event"]
                if z == "opened":
                    opened = True
                    msg = (
                        "Picking portion"
                        if selected
                        else "Turn selector to " + L["request"].upper()
                    )
                if z == "selected":
                    selected = e["product"] == L["request"]
                    msg = "Picking portion" if opened else "Slide cover open"
                progress = e.get("progress", progress)
                if z == "grasp":
                    msg = "Portion lifted"
                if z == "seated":
                    msg = "Seated in slot " + str(e["slot"] + 1)
                if z == "place_attempt":
                    msg = (
                        "Moving to switch" if "-" not in pattern else "Picking portion"
                    )
                if z == "mix_started":
                    msg = "Mixing"
                if z == "batch_completed":
                    msg = "Batch complete"
                if z == "wrong_order":
                    msg = "Rejected    /    Wrong order"
            speed = 1 if any(-0.45 <= moment - t <= 2.25 for moment in key_times) else 5
            line(24, 673, f"{row['t']:05.2f} s", 20, "white", True)
            line(132, 674, f"{speed}x", 18, "#b4d9cf")
            line(
                219,
                673,
                msg,
                21,
                "#ffb886" if msg.startswith("Rejected") else "#f9fffa",
                True,
            )
            line(626, 676, "TRAY", 14, "#bad0cb", True)
            for j, c in enumerate(pattern):
                x = 740 + 30 * j
                g.ellipse((x, 676, x + 18, 694), fill=colors[c])
            points = 20 * (progress + row["score"])
            line(884, 673, f"Score   {points} / 100", 18, "#bad0cb", True)
            line(1072, 673, "Tea", 19, "#b4d9cf")
            line(1123, 671, f"{row['score']} / 1", 22, "#9aebd1", True)
            g.rectangle((0, 715, int(1279 * t / stamps[-1]), 719), fill="#62cbb4")
            buf = canvas.tobytes()
            process.stdin.write(buf)
            frame += 1
            if t >= stamps[-1]:
                for _ in range(26):
                    process.stdin.write(buf)
                break
            t = min(stamps[-1], round(t + speed / 20, 2))
    process.stdin.close()
    if process.wait():
        raise RuntimeError("ffmpeg failed")
    print(video, frame, flush=True)


if __name__ == "__main__":
    for pl in ("win", "lose"):
        run(Path(sys.argv[1]), pl, int(sys.argv[2]))
