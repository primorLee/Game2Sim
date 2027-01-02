"""Render a table run from the 20 Hz recording. Never re-run a policy to make a film."""
import argparse
import csv
import gzip
import json
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg as ffmpeg
import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.layout import layout
from env.scene import xml

ROOT = Path(__file__).resolve().parent
INK = "#10232e"
MINT = "#60e1bc"
PAPER = "#f2f4eb"
AMBER = "#ffb163"


@lru_cache(None)
def font(size):
    return ImageFont.load_default(size=size)


def dollars(cents):
    return f"${cents // 100}.{cents % 100:02d}"


def compose(plan, seed, f, events, main, wrist, station):
    im = Image.new("RGB", (1280, 720), INK)
    im.paste(Image.fromarray(main[:, 166:1114]), (0, 0))
    im.paste(Image.fromarray(wrist), (966, 39))
    im.paste(Image.fromarray(station), (966, 244))
    draw = ImageDraw.Draw(im)

    def label(x, y, s, n=20, fill=PAPER, anchor="lt"):
        draw.text((x, y), s, fill, font=font(n), anchor=anchor)

    draw.rounded_rectangle((22, 22, 324, 89), 10, fill=INK)
    label(39, 34, "CHECKOUT   /   " + plan.upper(), 22, MINT if plan == "win" else AMBER)
    label(39, 62, f"Seed {seed}      1x      {f['t']:05.2f} s", 17)
    label(968, 12, "WRIST CAMERA", 17, MINT)
    label(1260, 12, "20 Hz", 17, "#b7cbd0", "rt")
    label(968, 217, "FULL STATION", 17, MINT)
    paid = sum(e["event"] == "paid" for e in events)
    status = next((e for e in reversed(events) if e["event"] in ("paid", "amount_rejected", "scan", "press")), {})
    error = status.get("event") == "amount_rejected"
    approved = status.get("event") == "paid" and f["t"] - status["t"] < 1.25
    customer = status["customer"] if approved else f["customer"]
    label(968, 424, f"Customer  {customer} / 2", 18)
    label(1258, 424, f"Paid  {paid} / 2", 18, MINT, "rt")
    draw.line((968, 455, 1258, 455), "#42616b", 2)
    due = status["cents"] if approved else f["due"]
    value = status["entered"] if approved or error else f["entry"]
    for y, name, text, color in [
            (475, "Receipt", dollars(due), PAPER),
            (512, "Keyed in", dollars(int(value)) if value else "--", AMBER if error else MINT),
            (549, "Sales", dollars(f["revenue"]), PAPER),
            (586, "Store Points", f"{f['score']} / 10", PAPER)]:
        label(968, y, name, 19, "#bbced2")
        label(1258, y - 3, text, 24, color, "rt")
    msg = ("AMOUNT REJECTED" if error else "PAYMENT ACCEPTED" if approved else
           f["action"].upper())
    draw.rounded_rectangle((966, 630, 1261, 694), 9, fill=AMBER if error else MINT)
    label(1113, 662, msg, 22, INK, "mm")
    return np.asarray(im)


def render(plan, seed, preview=False):
    folder = ROOT / "media"
    folder.mkdir(exist_ok=True)
    with gzip.open(ROOT / "recordings" / f"{plan}-{seed}.json.gz", "rt") as stream:
        record = json.load(stream)
    with (ROOT / "results/trials.csv").open(encoding="utf8") as stream:
        row = next(r for r in csv.DictReader(stream)
                   if r["condition"] == plan and int(r["seed"]) == seed)
    frames = record["frames"]
    assert abs(frames[-1]["t"] - float(row["seconds"])) < .001
    assert frames[-1]["score"] == float(row["source_score"])
    m = mj.MjModel.from_xml_string(xml(layout(seed)[0], record["dt"]))
    d = mj.MjData(m)
    path = (ROOT / "recordings" if preview else folder) / f"{plan}-{seed}.mp4"
    writer = ffmpeg.write_frames(str(path), (1280, 720), fps=20, codec="libx264",
                                 output_params=["-movflags", "+faststart", "-crf", "19", "-threads", "3"],
                                 macro_block_size=1, quality=None)
    writer.send(None)
    try:
        with mj.Renderer(m, 720, 1280) as main, mj.Renderer(m, 166, 296) as wrist:
            for f in frames[:100] if preview else frames:
                d.qpos[:], d.qvel[:], d.ctrl[:], d.time = f["q"], f["v"], f["ctrl"], f["t"]
                mj.mj_forward(m, d)
                main.update_scene(d, camera="cashier")
                wrist.update_scene(d, camera="wrist")
                tool = wrist.render()
                wrist.update_scene(d, camera="station")
                frame = compose(plan, seed, f, record["events"][:f["events"]],
                                main.render(), tool, wrist.render())
                writer.send(frame.tobytes())
            if not preview:
                for _ in range(30):  # hold final evidence for 1.5 s
                    writer.send(frame.tobytes())
    finally:
        writer.close()
    print(f"{path.name}  {path.stat().st_size} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", choices=["win", "lose"])
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--preview", action="store_true")
    opts = parser.parse_args()
    render(opts.plan, opts.seed, opts.preview)
