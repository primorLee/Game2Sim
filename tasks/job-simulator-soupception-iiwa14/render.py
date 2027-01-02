"""Render full state recordings and both real camera views without replaying the policy."""

import argparse
import json
import os
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.camera import Camera

DARK = "#101819"
PANEL = "#192426"
WHITE = "#f5f5e9"
SOFT = "#afbfba"
OK = "#88e3ad"
BAD = "#ff866b"


@lru_cache(None)
def font(size, bold=True):
    try:
        return ImageFont.truetype(
            "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size
        )
    except OSError:
        return ImageFont.load_default(size=size)


def compose(main, small, frames, meta, i, speed):
    q, state, t, score, action = (
        frames[k][i] for k in ("qpos", "view", "time", "score", "action")
    )
    end = i == len(frames["time"]) - 1
    won = end and meta["events"][-1]["event"] == "success"
    status = OK if won else BAD if end else ACCENT
    model = meta["robot"]["model"].replace("Franka Emika ", "").replace("KUKA LBR ", "")
    recent = [
        ev
        for ev in meta["events"]
        if 0 <= t - ev["t"] < 2.6 and ev["event"] in CALLOUTS
    ]
    title, detail, camera, aux, aux_title, rows = readout(q, state, t, meta, action)
    canvas = Image.new("RGB", (1280, 720), DARK)
    scene = Image.fromarray(main.frame(q, state, camera))
    canvas.paste(scene, (0, 60))
    canvas.paste(Image.fromarray(small.frame(q, state, "robot")), (1016, 89))
    canvas.paste(Image.fromarray(small.frame(q, state, aux)), (1016, 269))
    draw = ImageDraw.Draw(canvas, "RGBA")

    def rect(x, y, w, h, color):
        draw.rectangle((x, y, x + w - 1, y + h - 1), fill=color)

    def label(x, y, value, size=15, color=WHITE, limit=0, bold=True, right=False):
        s = str(value)
        while limit and size > 10 and draw.textlength(s, font=font(size, bold)) > limit:
            size -= 1
        draw.text(
            (x, y), s, font=font(size, bold), fill=color, anchor="rm" if right else "lm"
        )

    rect(0, 0, 7, 60, status)
    label(22, 30, TITLE, 23, ACCENT, 316)
    label(360, 30, title, 20, WHITE, 373)
    label(761, 30, model, 16, SOFT, 152)
    label(
        930,
        30,
        meta["plan"].upper().replace("_", " ") + "   /   SEED " + str(meta["seed"]),
        14,
        WHITE,
        208,
    )
    label(
        1260,
        30,
        f"{speed}×   {max(0, TIMEOUT - t):05.1f} s",
        17,
        ACCENT,
        119,
        True,
        True,
    )
    label(1018, 74, CHANNEL, 13, SOFT)
    label(1018, 254, aux_title, 13, SOFT)
    rect(1016, 418, 256, 209, PANEL)
    for j, (caption, value, tone) in enumerate(rows):
        y = 444 + j * 48
        label(1030, y, caption, 14, SOFT, 108, False)
        label(1258, y, value, 16, tone, 115, True, True)
        if j < 3:
            rect(1030, y + 24, 226, 1, "#39474a")
    if not end:
        if recent:
            ev = recent[-1]
            message, tone = CALLOUTS[ev["event"]]
            if "socket" in ev:
                message += str(ev["socket"])
            w = int(draw.textlength(message, font=font(18))) + 36
            rect(18, 77, w, 39, (8, 18, 20, 216))
            rect(18, 77, 4, 39, tone)
            label(34, 96, message, 18, tone)
        elif t < 2.4:
            rect(18, 77, 630, 39, (8, 18, 20, 212))
            label(32, 96, GOAL, 17, WHITE, 600)
    else:
        rect(0, 474, 1008, 153, (7, 15, 17, 226))
        rect(0, 474, 7, 153, status)
        label(26, 510, VICTORY if won else "ATTEMPT FAILED", 30, status)
        label(26, 553, meta["reason"][0].upper() + meta["reason"][1:], 22, WHITE, 936)
        label(26, 593, detail, 18, SOFT, 934, False)
    rect(0, 627, 1280, 2, "#344345")
    label(20, 653, "TASK PROGRESS", 13, SOFT)
    label(
        20,
        687,
        f"{score * 100 / MAXIMUM:.1f}".rstrip("0").rstrip(".") + " / 100",
        26,
        status,
    )
    label(206, 653, "OBJECTIVE", 13, SOFT)
    label(206, 686, GOAL, 18, WHITE, 537)
    label(774, 653, "OUTCOME" if end else "CURRENT ACTION", 13, SOFT)
    label(
        774,
        686,
        ("Complete" if won else "Failed")
        if end
        else action.replace("_", " ").capitalize(),
        18,
        status,
        295,
    )
    label(1260, 653, "SIM TIME", 13, SOFT, right=True)
    label(1260, 686, f"{t:05.1f} s", 19, WHITE, right=True)
    for j in range(MAXIMUM):
        x = int(1280 * j / MAXIMUM)
        rect(
            x,
            714,
            int(1280 * (j + 1) / MAXIMUM) - x - 3,
            6,
            status if j < score else "#35474a",
        )
    return canvas


TITLE = "SOUPCEPTION"
CHANNEL = "ROBOT   /   OVERHEAD RGB"
GOAL = "Cook a second batch with the can from the first."
MAXIMUM = 10
TIMEOUT = 180
ACCENT = "#ffbf74"
VICTORY = "ACHIEVEMENT UNLOCKED"
CALLOUTS = {
    "pot_selected": ("Stockpot selected", OK),
    "heat_on": ("Heat on", ACCENT),
    "pitcher_filled": ("Pitcher filled at the tap", ACCENT),
    "initial_fill": ("Water in the pot", OK),
    "soup_made": ("First can ready", OK),
    "can_removed": ("First can recovered", OK),
    "refill": ("Second dose poured", OK),
    "pot_soup": ("First can back in the pot", OK),
    "hover_only": ("Can not released", BAD),
}
SLOW_EVENTS = {
    "pot_selected",
    "heat_on",
    "pitcher_filled",
    "dispense",
    "soup_made",
    "nested_soup_made",
    "failure",
}


def readout(q, state, t, meta, action):
    (
        water,
        batch,
        stream,
        cooking,
        pot,
        hot,
        cup,
        filling,
        ticks,
        recovered,
        inside,
        done,
        heat,
    ) = state
    title = (
        "01   Prepare the stockpot"
        if not pot or not hot
        else ("02   First batch" if batch == 0 else "03   Soup in soup")
    )
    camera = "player"
    if action == "tip pitcher into pot" or stream:
        camera = "pour"
    if (
        cooking
        or done
        or any(
            0 <= t - e["t"] < 1.4 and e["event"] == "soup_made" for e in meta["events"]
        )
    ):
        camera = "stove"
    pot_status = "Simmering" if cooking else "Full" if water else "Empty"
    detail = f"{batch} of 2 batches cooked   /   Achievement " + (
        "unlocked" if done else "locked"
    )
    return (
        title,
        detail,
        camera,
        "stove",
        "STOCKPOT   /   CLOSE VIEW",
        [
            ("Pitcher", "Full" if cup else "Empty", OK if cup else WHITE),
            ("Stockpot", pot_status, OK if water else SOFT),
            (
                "Heat",
                f"{heat}%" if cooking else ("On" if hot else "Off"),
                ACCENT if hot else SOFT,
            ),
            ("Batches", f"{batch} / 2", OK if batch == 2 else WHITE),
        ],
    )


def render(source, output, limit=None):
    with np.load(source, allow_pickle=False) as data:
        frames = {k: data[k] for k in ("time", "qpos", "score", "action", "view")}
        meta = json.loads(str(data["meta"]))
    if not np.all(np.diff(frames["time"]) > 0):
        raise ValueError("Frame timestamps must increase")
    key_times = [e["t"] for e in meta["events"] if e["event"] in SLOW_EVENTS]
    command = [
        os.environ.get("FFMPEG", "ffmpeg"),
        "-y",
        "-loglevel",
        "error",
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
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    main = Camera(meta["seed"], 1008, 567)
    robot = Camera(meta["seed"], 256, 144)
    output.parent.mkdir(parents=True, exist_ok=True)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        try:
            i = count = 0
            while i < len(frames["time"]):
                t = frames["time"][i]
                last = i == len(frames["time"]) - 1
                speed = 1 if any(-2.15 <= t - e <= 0.8 for e in key_times) else 4
                picture = compose(main, robot, frames, meta, i, speed)
                encoder.stdin.write(picture.tobytes())
                count += 1
                if last:
                    for _ in range(24):
                        encoder.stdin.write(picture.tobytes())
                    break
                if limit and count >= 20 * limit:
                    break
                i = min(i + speed, len(frames["time"]) - 1)
        finally:
            encoder.stdin.close()
            main.close()
            robot.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg failed")
    print(f"{output} rendered from {count} trajectory samples")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=float, help="preview length in video seconds")
    args = parser.parse_args()
    render(args.recording, args.output, args.limit)
