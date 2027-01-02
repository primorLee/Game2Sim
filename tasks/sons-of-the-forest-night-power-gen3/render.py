"""Render full state recordings and both real camera views without replaying the policy."""

import argparse
import json
import os
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.camera import Camera

TITLE = "Camp power"
MAXIMUM = 5
SLOW_EVENTS = {"lead_connected", "isolator_closed", "switch_closed", "sunset", "success", "failure"}


def subtitle(state):
    if state[11]:
        return "TRIPPED  /  8 loads"
    if state[10]:
        return "DIM  /  8 loads on 5"
    if state[1]:
        return "Night  /  pack %d%%" % state[12] if sum(state[2:7]) else "Night  /  no supply"
    if state[0]:
        return "Dusk  /  5 loads" if state[13] else "Day  /  5 loads"
    return "Lead connected" if state[7] else "Open circuit"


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
                picture = Image.fromarray(main.frame(q, state, "player"))
                inset = Image.fromarray(robot.frame(q, state, "robot"))
                draw = ImageDraw.Draw(picture, "RGBA")
                draw.rounded_rectangle((20, 19, 463, 126), radius=13, fill=(9, 20, 26, 224))
                draw.text((37, 31), TITLE, font=large, fill="white")
                plan = meta["plan"].upper()
                draw.text(
                    (37, 67),
                    f"{plan}    /    SEED {meta['seed']}    /    {speed}x    /    {180 - t:05.1f} s left",
                    font=small,
                    fill=accent,
                )
                draw.text(
                    (37, 95), "Shed extra load and keep 5 lamps lit", font=label, fill="white"
                )
                draw.text((438, 38), model, font=small, fill=accent, anchor="ra")
                if state[0]:
                    draw.rounded_rectangle((20, 137, 310, 212), radius=10, fill=(10, 24, 30, 217))
                    draw.text(
                        (36, 146),
                        "GRID    %d / 5" % state[9],
                        font=small,
                        fill=("#ff886f" if state[10] else "#8de7be"),
                    )
                    draw.text((180, 146), "PACK  %d%%" % state[12], font=small, fill="white")
                    for j in range(8):
                        color = ("#ff7257" if j >= 5 else "#75dab9") if j < state[9] else "#41525a"
                        draw.rounded_rectangle(
                            (37 + j * 31, 173, 63 + j * 31, 185), radius=2, fill=color
                        )
                    draw.rectangle((37, 194, 37 + int(242 * state[12] / 100), 198), fill=accent)
                draw.rectangle((936, 18, 1261, 228), fill=(9, 20, 26, 235))
                picture.paste(inset, (939, 21))
                draw.text((947, 205), "ROBOT   /   OVERHEAD RGB", font=small, fill="white")
                draw.rounded_rectangle((20, 645, 1260, 704), radius=9, fill=(9, 20, 26, 232))
                score = frames["score"][i]
                draw.text(
                    (38, 661),
                    f"{score:d} / {MAXIMUM}   •   {score * 100 // MAXIMUM:d} pts",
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
