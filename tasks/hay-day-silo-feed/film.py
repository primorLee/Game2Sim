"""Render stored physical states. Run from the task folder."""

import argparse
import json
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import imageio_ffmpeg as ffmpeg
import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.mill import status
from env.optics import render as sample_light
from env.rules import HZ
from env.scene import build


@lru_cache(None)
def font(size):
    for family in ("DejaVuSans-Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


@lru_cache(None)
def bag_icon(filled):
    with Image.open(Path(__file__).parent / "surfaces/order_plate.png") as plate:
        bag = plate.convert("RGB").resize((40, 40), Image.Resampling.LANCZOS)
    return (
        bag if filled else Image.blend(bag, Image.new("RGB", bag.size, "#152937"), 0.75)
    )


def annotate(im, inset, sample, end, plan, seed):
    tick, action, w, c, n = sample
    draw = ImageDraw.Draw(im)

    def label(x, y, s, pt=19, color="#f4f3e8"):
        draw.text((x, y), s, font=font(pt), fill=color, anchor="lm")

    ink = "#152937"
    cream = "#fec775"
    green = "#99edcc"
    draw.rectangle((0, 0, 1280, 58), ink)
    label(24, 29, "HAY DAY", 24, cream)
    label(166, 29, "Queue four orders", 20)
    title = {"win": "Corn at lot 4", "lose": "Wheat at lot 4"}.get(
        plan, {"astra": "GPT-6.3 Astra", "sol": "GPT-6.2 Sol"}.get(plan, plan)
    )
    label(387, 29, title, 18, green)
    label(589, 29, f"SEED  {seed}        1x       {tick / HZ:05.2f} s", 18)
    for i in range(4):
        im.paste(bag_icon(bool(i < n)), (902 + i * 44, 9))
    label(1095, 29, f"{int(n) * 25} / 100", 22, green)
    draw.rectangle((16, 458, 344, 678), ink)
    im.paste(inset, (20, 462))
    label(26, 660, "WRIST", 16, green)
    label(138, 660, action.upper(), 16)
    draw.rounded_rectangle((880, 535, 1254, 697), radius=14, fill=ink)
    label(901, 562, "SILO", 18)
    label(975, 562, f"{n}/4 orders", 16, green)
    label(1119, 562, f"{w + c} / 4  units", 17)
    for i in range(4):
        x = 901 + i * 84
        draw.rounded_rectangle(
            (x, 585, x + 76, 621),
            radius=5,
            fill=("#d78343" if i < w else "#ffe046" if i < w + c else "#375262"),
        )
        label(
            x + 7,
            603,
            "Wheat" if i < w else "Corn" if i < w + c else "Free",
            15,
            ink if i < w + c else "#daecee",
        )
    label(901, 648, "Recipe    2 wheat + 1 corn", 17)
    msg = {
        "success": "All four orders queued",
        "silo_deadlock": "Full silo, missing corn",
    }.get(end, "Ready to press" if w >= 2 and c else "Waiting for ingredients")
    if n == 2 and w == 2 and c == 0:
        msg = "Two spaces left. Corn or wheat?"
    elif n == 2 and w == 2 and c == 2:
        msg = "Full, but the recipe is ready"
    label(901, 676, msg, 17, cream if n != 4 else green)
    if tick < 7 * HZ:
        draw.rounded_rectangle((370, 588, 855, 681), radius=12, fill=ink)
        label(392, 617, "OPEN THE STATION", 17, green)
        label(392, 652, "Push the scale cover. Pull the key guard.", 19)
    if end:
        won = end == "success"
        draw.rounded_rectangle((133, 87, 1147, 207), radius=12, fill=ink)
        draw.rectangle((133, 96, 141, 198), fill=green if won else cream)
        label(
            169,
            121,
            "ALL FOUR ORDERS QUEUED" if won else "MILL STOPPED",
            27,
            green if won else cream,
        )
        label(831, 121, f"{n} / 4 orders    {25 * n} / 100", 22)
        why = (
            "Corn kept the mill running. All four batches are queued."
            if won
            else (
                "Four wheat filled the silo. No space remains for corn."
                if w == 4
                else "No recipe can run with the remaining stock."
            )
        )
        label(169, 168, why, 23)
    return im


def render(plan, seed, preview, source="dataset"):
    player = plan in ("astra", "sol")
    if player:
        source = "results/models"
    src = Path(source) / f"{plan}-{seed}.npz"
    with np.load(src, allow_pickle=False) as data:
        cfg = json.loads(str(data["layout"]))
        events = json.loads(str(data["events"]))
        ticks, poses, actions, w, c, n = [
            data[k] for k in ("tick", "qpos", "action", "wheat", "corn", "queued")
        ]
    m = build(cfg)
    d = mj.MjData(m)
    dest = Path("recordings" if preview else "media")
    Path("recordings").mkdir(exist_ok=True)
    dest.mkdir(exist_ok=True)
    if player and not preview:
        dest = Path(source)
    label = plan if seed == 1000 else f"{plan}-{seed}"
    name = dest / (f"{label}-sample" if preview else label)
    # Never replace a complete film with a partially encoded stream.
    final = name.with_suffix(".mp4")
    with TemporaryDirectory(dir=dest) as tmp:
        output = Path(tmp) / final.name
        frame_count = encode(
            output, m, d, plan, seed, preview, ticks, poses, actions, w, c, n, events
        )
        if ffmpeg.count_frames_and_secs(str(output))[0] != frame_count:
            raise RuntimeError("Incomplete render")
        output.replace(final)


def encode(output, m, d, plan, seed, preview, ticks, poses, actions, w, c, n, events):
    frames = list(range(len(ticks))) if not preview else list(range(40, 140))
    sheet = Image.new("RGB", (1280, 1080))
    picks = list(np.linspace(0, len(frames) - 1, 24, dtype=int))
    out = ffmpeg.write_frames(
        str(output),
        (1280, 720),
        fps=20,
        codec="libx264",
        quality=None,
        output_params=[
            "-crf",
            "26" if plan in ("astra", "sol") else "21",
            "-threads",
            "3",
            "-preset",
            "veryfast",
            "-movflags",
            "+faststart",
        ],
    )
    out.send(None)
    try:
        with (
            mj.Renderer(m, 720, 1280, max_geom=2200) as main,
            mj.Renderer(m, 180, 320, max_geom=2200) as wrist,
        ):
            for k, i in enumerate(frames):
                d.qpos[:] = poses[i]
                mj.mj_forward(m, d)
                status(m, w[i], c[i], n[i])
                main.update_scene(d, camera="front")
                wrist.update_scene(d, camera="wrist")
                frame = annotate(
                    Image.fromarray(sample_light(main)),
                    Image.fromarray(sample_light(wrist)),
                    (ticks[i], actions[i], w[i], c[i], n[i]),
                    events[-1]["event"] if i == len(ticks) - 1 else "",
                    plan,
                    seed,
                )
                if k in picks:
                    p = picks.index(k)
                    sheet.paste(frame.resize((320, 180)), (p % 4 * 320, p // 4 * 180))
                if k == len(frames) // 2:
                    frame.save(Path("recordings") / f"{plan}-frame.jpg", quality=92)
                out.send(frame.tobytes())
            if not preview:
                for _ in range(30):
                    out.send(frame.tobytes())
    finally:
        out.close()
    sheet.save(Path("recordings") / f"{plan}-sheet.jpg", quality=92)
    return len(frames) + (0 if preview else 30)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("plan", choices=["win", "lose", "astra", "sol"])
    p.add_argument("--seed", type=int, default=1000)
    p.add_argument("--preview", action="store_true")
    p.add_argument("--source", choices=("dataset", "recordings"), default="dataset")
    render(**vars(p.parse_args()))
