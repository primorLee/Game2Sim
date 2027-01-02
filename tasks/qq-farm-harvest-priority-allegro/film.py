"""Render an uninterrupted replay of the saved physical states. No policy runs here."""

import argparse
import json
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg as ffmpeg
import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.layout import Z
from env.optics import render as sample_light
from env.plots import indicate
from env.scene import build

NAVY = "#11292b"
LIME = "#d8fa92"
LIGHT = "#f3f7eb"


@lru_cache(None)
def font(size):
    for family in ("DejaVuSans-Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def visit_marks(image, model, state, events, seconds):
    """Anchor the visit receipt to each bed in the row camera, not to the policy pixels."""
    visit = next(e for e in events if e["event"] == "visit")
    age = seconds - visit["t"]
    if not 0 <= age < 2.8:
        return
    cam = state.cam("row")
    focal = image.height / (2 * np.tan(np.deg2rad(model.cam("row").fovy[0]) / 2))
    draw = ImageDraw.Draw(image)
    for i in range(5):
        target = state.body(f"bed{i}").xpos + [0, 0, 0.018]
        x, y, z = cam.xmat.reshape(3, 3).T @ (target - cam.xpos)
        cx = image.width / 2 - x * focal / z
        cy = image.height / 2 + y * focal / z + 38 - 13 * min(1, age / 0.4)
        lost = i in visit["exposed"]
        color = "#a03421" if lost else "#0c593c"
        outline = "#ffddab" if lost else LIME
        draw.polygon(
            [(cx - 8, cy - 15), (cx + 8, cy - 15), (cx, cy - 24)], fill=outline
        )
        draw.rounded_rectangle(
            (cx - 38, cy - 16, cx + 38, cy + 16),
            radius=12,
            fill=color,
            outline=outline,
            width=2,
        )
        draw.text(
            (cx, cy), "-1" if lost else "SAFE", font=font(18), fill="white", anchor="mm"
        )


def panel(image, small, plan, seed, sample, events):
    seconds, score, action, units, prices = sample
    visit = next(e for e in events if e["event"] == "visit")
    loss = sum((5 - n) * v for n, v in zip(units, prices))
    show = [e for e in events if e["t"] <= seconds]
    delivered = sum(e["event"] == "delivery" for e in show)
    protected = [e["plot"] for e in show if e["event"] == "harvest"]
    docks = [e["plot"] for e in show if e["event"] == "dock"]
    outcome = show[-1]["event"] if show else ""
    d = ImageDraw.Draw(image)

    def label(pos, message, size=18, color=LIGHT):
        d.text(pos, message, font=font(size), fill=color, anchor="lm")

    d.rectangle((0, 0, 1280, 57), NAVY)
    label((22, 29), "QQ FARM   /   HARVEST PRIORITY", 20, LIME)
    strategy = {
        "win": "Premium first",
        "lose": "Row order",
        "astra": "GPT-6.3 Astra",
        "sol": "GPT-6.2 Sol",
    }[plan]
    label((410, 29), strategy, 21)
    label((840, 29), f"SEED  {seed}      1x      {seconds:05.2f} s")
    label((1140, 29), f"{score} / 32", 26, LIME)
    d.rectangle((12, 487, 340, 706), NAVY)
    image.paste(small, (16, 491))
    label((26, 687), "ROBOT CAMERA", 15, LIME)
    label((196, 687), action.upper(), 15)
    d.rounded_rectangle((357, 640, 957, 706), radius=9, fill=NAVY)
    label((375, 660), f"Picked {len(protected)}   Stored {delivered}", 15)
    label((375, 687), f"Value lost    {int(loss)}", 16)
    for col, k in enumerate(reversed(range(5))):
        x = 560 + col * 79
        tint = "#ff816b" if prices[k] == 2 else "#ffcc62"
        if action not in ("drive", "park") and docks and docks[-1] == k:
            d.rounded_rectangle((x - 9, 646, x + 57, 700), radius=5, fill="#315451")
        label((x, 660), f"P{k + 1}", 15, tint)
        label(
            (x, 686),
            f"{units[k]} x {int(prices[k])}",
            16,
            "#ffb695" if units[k] < 5 else LIGHT,
        )
    if outcome in ("success", "low_value"):
        status = "TARGET MET" if outcome == "success" else "BELOW TARGET"
        explain = f"{int(score)} value stored"
    elif seconds < visit["t"]:
        status = "FRIEND VISIT"
        explain = f"In {visit['t'] - seconds:.1f} seconds"
    else:
        status = "FRIEND VISITED"
        explain = "Lost 1 each at " + ", ".join(
            "P" + str(i + 1) for i in visit["exposed"]
        )
    d.rounded_rectangle((980, 75, 1260, 141), radius=9, fill=NAVY)
    label((996, 96), status, 17, LIME)
    label((996, 122), explain, 16)
    if 0 <= seconds - visit["t"] < 3.5:
        safe = sorted(set(range(5)) - set(visit["exposed"]))
        d.rounded_rectangle((18, 75, 392, 141), radius=9, fill=NAVY)
        label(
            (34, 96),
            "PROTECTED    " + " + ".join("P" + str(i + 1) for i in safe),
            17,
            LIME,
        )
        label((34, 122), "Picking protects yield. Storage scores.", 16)
    if seconds < 4:
        d.rounded_rectangle((358, 544, 970, 627), radius=10, fill=NAVY)
        label((377, 567), "DELIVER FIVE CROPS   /   KEEP 32 VALUE", 17, LIME)
        label((377, 601), "Open the guard and press start. Red crops pay double.", 18)
    if outcome in ("success", "low_value"):
        won = outcome == "success"
        color = LIME if won else "#ffb695"
        d.rounded_rectangle((353, 502, 1027, 623), radius=12, fill=NAVY)
        label((376, 537), "TARGET MET" if won else "BELOW TARGET", 26, color)
        label((794, 537), f"{score} / 32 stored", 23)
        label(
            (376, 582),
            f"All {delivered} delivered. The visit cost {int(loss)} of 35 value units.",
            21,
        )
    return image


def render(plan, seed, preview):
    Path("recordings").mkdir(exist_ok=True)
    player = plan in ("astra", "sol")
    src = Path("results/models" if player else "dataset") / f"{plan}-{seed}.npz"
    if not src.is_file():
        src = Path("recordings") / src.name
    if not src.is_file():
        raise FileNotFoundError(f"Replay {plan} seed {seed} first")
    data = np.load(src, allow_pickle=False)
    events = json.loads(str(data["events"]))
    model = build(data["beds"], True)
    first = model.jnt_qposadr[model.body("crop0").jntadr[0]]
    if (
        data["qpos"].shape[1] != model.nq
        or data["qpos"][0, first + 2] < Z + 0.09
        or not np.array_equal(
            data["joint_names"], [model.joint(k).name for k in range(model.njnt)]
        )
        or not np.array_equal(data["qpos_addresses"], model.jnt_qposadr)
    ):
        raise ValueError(
            "Recording uses a different plant model. Replay this seed first."
        )
    d = mj.MjData(model)
    Path("media").mkdir(exist_ok=True)
    output = Path("recordings/preview.mp4") if preview else Path(f"media/{plan}.mp4")
    if player and not preview:
        output = Path("results/models") / f"{plan}.mp4"
    elif seed != 6 and not preview:
        output = Path("recordings") / f"{plan}-{seed}.mp4"
    writer = ffmpeg.write_frames(
        str(output),
        (1280, 720),
        fps=20,
        codec="libx264",
        quality=None,
        output_params=[
            "-crf",
            "26" if player else "22",
            "-preset",
            "veryfast",
            "-threads",
            "3",
            "-movflags",
            "+faststart",
        ],
    )
    writer.send(None)
    sheet = Image.new("RGB", (1440, 1218))
    indices = np.linspace(0, len(data["tick"]) - 1, 24, dtype=int).tolist()
    ticks, poses, scores, actions, units = [
        data[k] for k in ("tick", "qpos", "score", "action", "units")
    ]
    with (
        mj.Renderer(model, 720, 1280, max_geom=5000) as row,
        mj.Renderer(model, 180, 320, max_geom=5000) as robot,
    ):
        try:
            for i, tick in enumerate(ticks):
                d.qpos[:] = poses[i]

                shown = [e for e in events if e["t"] <= tick / 100]
                indicate(
                    model,
                    units[i],
                    {e["plot"] for e in shown if e["event"] == "harvest"},
                    {e["plot"] for e in shown if e["event"] == "delivery"},
                )
                mj.mj_forward(model, d)
                row.update_scene(d, camera="row")
                robot.update_scene(d, camera="robot")
                frame = panel(
                    Image.fromarray(sample_light(row)),
                    Image.fromarray(sample_light(robot)),
                    plan,
                    seed,
                    (tick / 100, scores[i], actions[i], units[i], data["beds"][:, 2]),
                    events,
                )
                visit_marks(frame, model, d, events, tick / 100)
                writer.send(frame.tobytes())
                if i in indices:
                    n = indices.index(i)
                    sheet.paste(
                        frame.resize((360, 203)), (360 * (n % 4), 203 * (n // 4))
                    )
                if i % 100 == 0:
                    print(plan, i, len(ticks), flush=True)
                if preview and i == 99:
                    frame.save("recordings/preview.jpg", quality=95)
                    return
            for _ in range(30):
                writer.send(frame.tobytes())
            sheet.save(f"recordings/{plan}-frames.jpg", quality=90)
        finally:
            writer.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", choices=["win", "lose", "astra", "sol"])
    parser.add_argument("--seed", type=int, default=6)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    render(args.plan, args.seed, args.preview)
