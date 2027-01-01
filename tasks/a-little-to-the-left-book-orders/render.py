"""Render a recorded run at 20 fps. Run from this task directory."""

import argparse
import gzip
import json
import subprocess
from pathlib import Path

import mujoco as mj
from env.variation import configure
from PIL import Image, ImageDraw, ImageFont
from env.rules import layout
from env.scene import xml


def font(size):
    for name in ("/System/Library/Fonts/Helvetica.ttc", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


fonts = {k: font(k) for k in (15, 17, 19, 22, 28, 32)}
mint = "#81e4c5"
ivory = "#f4f4e8"
muted = "#a1bcc3"


def draw(row, main, wrist, side, plan, seed, final):
    canvas = Image.new("RGB", (1280, 720), "#0e2729")
    canvas.paste(Image.fromarray(main), (0, 0))
    canvas.paste(Image.fromarray(wrist), (960, 60))
    canvas.paste(Image.fromarray(side), (960, 336))
    d = ImageDraw.Draw(canvas)

    def label(x, y, s, n=19, c=ivory):
        d.text((x, y), s, font=fonts[n], fill=c, anchor="lm")

    gold = "#f2c486"
    d.rectangle((0, 0, 959, 59), fill="#0c2124")
    label(24, 32, "BOOK ORDERS", 28, gold)
    label(254, 32, "Game2Sim    /    MuJoCo", 17)
    label(660, 32, f"SEED   {seed:02d}       1x        {row['t']:05.2f} s", 19)
    label(982, 32, "01     GRIPPER CAMERA", 17, mint)
    label(
        982,
        318,
        "02     SURVEY CAMERA"
        if plan in ("agent", "single") and row["t"] < 5
        else "02     WHEEL DRIVE",
        17,
        mint,
    )
    d.rectangle((0, 645, 959, 719), fill="#0c2124")
    label(22, 667, "PLAN", 15, muted)
    name = {
        "win": "Height",
        "lose": "Palette rank",
        "alternate": "Spine width",
        "shortcut": "Reuse",
        "agent": "RGB height",
        "single": "One RGB view",
    }[plan]
    label(22, 695, plan.upper() + "   /   " + name, 19)
    label(310, 667, "MOTION", 15, muted)
    label(310, 695, "Submitted" if final else row["action"].capitalize(), 19)
    label(521, 667, "STATUS", 15, muted)
    status = (
        f"Settled     {len(row['slots'])} / 6"
        if not final
        else ("Solved" if row["score"] else "Rejected")
    )
    label(521, 695, status, 19, (mint if row["score"] else gold) if final else ivory)
    label(810, 667, "SCORE", 15, muted)
    label(810, 695, f"{row['score']} / 1", 19)
    label(983, 605, "NORMAL FORCE    /    N", 15, muted)
    for i, value in enumerate(row["force_N"]):
        y = 644 + i * 39
        label(983, y, "LR"[i], 17)
        d.rounded_rectangle((1007, y - 5, 1187, y + 5), 4, fill="#365157")
        if value > 0.3:
            d.rounded_rectangle(
                (1007, y - 5, 1007 + min(180, value * 6), y + 5), 4, fill=gold
            )
        label(1205, y, f"{value:4.1f}", 17)
    return canvas


def render(plan, seed, filename, preview):
    path = Path("recordings") / f"{plan}-{seed}.jsonl.gz"
    with gzip.open(path, "rt") as f:
        rows = [json.loads(line) for line in f]
    model = mj.MjModel.from_xml_string(xml(layout(seed), seed))
    configure(model, seed)
    model.vis.rgba.haze[:] = [0.19, 0.245, 0.27, 1.0]
    model.geom("floor").size[:2] = 0
    data = mj.MjData(model)
    with (
        mj.Renderer(model, height=720, width=960) as bench,
        mj.Renderer(model, height=240, width=320) as wrist,
    ):

        def frame(i):
            row = rows[i]
            data.qpos[:] = row["q"]
            data.qvel[:] = row["v"]
            mj.mj_forward(model, data)

            def snap(r, camera):
                r.update_scene(data, camera=camera)
                return r.render()

            return draw(
                row,
                snap(bench, "bench"),
                snap(wrist, "hand"),
                snap(wrist, "survey" if plan in ("agent", "single") and row["t"] < 5 else "side"),
                plan,
                seed,
                i == len(rows) - 1,
            )

        if preview:
            frame(
                next(
                    k
                    for k, r in enumerate(rows)
                    if r["t"] > 16 and r["action"] == "carry" and r["held"]
                )
            ).save(filename)
            return
        args = [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1280x720",
            "-framerate",
            "20",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            "-preset",
            "veryfast",
            "-movflags",
            "+faststart",
            filename,
        ]
        with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
            for i in range(len(rows)):
                pixels = frame(i).tobytes()
                proc.stdin.write(pixels)
            for _ in range(36):
                proc.stdin.write(pixels)
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("ffmpeg encoding failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("plan", choices=["win", "lose", "alternate", "shortcut", "agent", "single"])
    cli.add_argument("seed", type=int)
    cli.add_argument("output")
    cli.add_argument("--preview", action="store_true")
    args = cli.parse_args()
    render(args.plan, args.seed, args.output, args.preview)
