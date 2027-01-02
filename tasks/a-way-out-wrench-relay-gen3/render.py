"""Render full state recordings and both real camera views without replaying the policy."""

import argparse
import json
import os
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.camera import Camera

TITLE = "Wrench relay"
MAXIMUM = 12
SLOW_EVENTS = {
    "bin_clear",
    "grille_open",
    "shared_grip",
    "bars_grip",
    "cell_grip",
    "shakedown",
    "alarm",
    "sill_rest",
    "success",
    "failure",
}


def subtitle(state):
    alarm, done, both, clear, opened, stage, left, right, free = state
    if alarm:
        return "Alarm"
    if done:
        return "Tool secured"
    if stage == 3:
        return "Secure the tool"
    if stage == 2:
        return "Use the green port" if right else "Clear B empty"
    if stage == 1:
        return "Return via bars" if left else "Clear A empty"
    if both:
        return "First grip verified"
    if opened:
        return "Grille open"
    return "Bin clear" if clear else "Vent blocked"


def font(size, bold=False):
    face = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(face, size)
    except OSError:
        return ImageFont.load_default(size=size)


def render(source, output, limit=None):
    with np.load(source, allow_pickle=False) as data:
        frames = {k: data[k] for k in ("time", "qpos", "score", "action", "view")}
        meta = json.loads(str(data["meta"]))
    if not np.all(np.diff(frames["time"]) > 0):
        raise ValueError("Frame timestamps must increase")
    key_times = [e["t"] for e in meta["events"] if e["event"] in SLOW_EVENTS]
    model = meta["robot"]["model"].replace("Franka Emika ", "")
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
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    main = Camera(meta["seed"], 1280, 720)
    robot = Camera(meta["seed"], 320, 180)
    small = font(15, True)
    label = font(17)
    large = font(24, True)
    accent = "#ffcd78"
    output.parent.mkdir(parents=True, exist_ok=True)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        try:
            i = 0
            count = 0
            while i < len(frames["time"]):
                t = frames["time"][i]
                state = frames["view"][i]
                last = i == len(frames["time"]) - 1
                speed = 1 if any(-2.15 <= t - k <= 0.8 for k in key_times) else 4
                q = frames["qpos"][i]

                closeup = any(
                    -2.1 <= t - e["t"] <= 0.45
                    for e in meta["events"]
                    if e["event"] in ("shared_grip", "bars_grip", "cell_grip")
                )
                camera = "player"
                if closeup:
                    lane = next(
                        e["lane"]
                        for e in reversed(meta["events"])
                        if e["event"] == "entered" and e["t"] <= t
                    )
                    camera = "action" if lane == "vent" else "bars"
                picture = Image.fromarray(main.frame(q, state, camera))
                left_wrist = closeup and state[5] == 1
                inset = Image.fromarray(
                    robot.frame(
                        q, state, ("wrist" if left_wrist else "B_wrist") if closeup else "robot"
                    )
                )
                draw = ImageDraw.Draw(picture, "RGBA")
                draw.rounded_rectangle((20, 19, 463, 126), radius=13, fill=(9, 20, 26, 224))
                draw.text((37, 31), TITLE, font=large, fill="white")
                plan = meta["plan"].upper()
                draw.text(
                    (37, 67),
                    f"{plan}    /    SEED {meta['seed']}    /    {speed}x    /    {120 - t:05.1f} s left",
                    font=small,
                    fill=accent,
                )
                draw.text(
                    (37, 95), "Pass A to B, back to A, then to safety", font=label, fill="white"
                )
                draw.text((438, 38), model, font=small, fill=accent, anchor="ra")
                draw.rounded_rectangle((20, 137, 463, 184), radius=10, fill=(9, 20, 26, 222))
                for j, label_text in enumerate(("01   VENT", "02   BARS", "03   CELL")):
                    pos = 36 + 139 * j
                    color = "#89e3b4" if state[5] > j else (accent if state[5] == j else "#95a6ae")
                    draw.text((pos, 149), label_text, font=small, fill=color)
                    draw.rectangle((pos, 172, pos + 116, 175), fill=color)
                draw.rectangle((936, 18, 1261, 228), fill=(9, 20, 26, 235))
                picture.paste(inset, (939, 21))
                draw.text(
                    (947, 205),
                    ("A   /   WRIST RGB" if left_wrist else "B   /   WRIST RGB")
                    if closeup
                    else "A   /   OVERHEAD RGB",
                    font=small,
                    fill="white",
                )
                draw.rounded_rectangle((20, 645, 1260, 704), radius=9, fill=(9, 20, 26, 232))
                score = frames["score"][i]
                draw.text(
                    (38, 661),
                    f"{score:d} / {MAXIMUM}   •   {score * 100 / MAXIMUM:.2f} pts",
                    font=large,
                    fill=accent,
                )
                message = (
                    meta["reason"] if last else frames["action"][i].replace("_", " ").capitalize()
                )
                if last:
                    message = (
                        "PASS  /  " if meta["events"][-1]["event"] == "success" else "FAIL  /  "
                    ) + message
                draw.text((333, 665), message, font=label, fill="white")
                draw.text((1235, 665), subtitle(state), font=label, fill="white", anchor="ra")
                draw.rectangle((38, 696, 38 + 1194 * t / frames["time"][-1], 698), fill=accent)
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
