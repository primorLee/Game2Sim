"""Render a recorded run at 720p. No state is taken from a separate simulation."""

import argparse
import gzip
import json
import math
import subprocess
from functools import lru_cache
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.fetch import MANIFEST
from env.look import View
from env.rules import LIMIT
from env.scene import DOCK, layout
from env.sim import LOGS

FPS = 20
INK = "#10232b"
BONE = "#f1f5eb"
MINT = "#55e4c8"
GOLD = "#ffbf50"
CORAL = "#ff836b"
GREY = "#b2c6c7"


@lru_cache(None)
def font(size, mono=False):
    return ImageFont.truetype(
        "DejaVuSansMono.ttf" if mono else "DejaVuSans-Bold.ttf", size
    )


def camera(row):
    x, y = row["qpos"][:2]
    c = mj.MjvCamera()
    near = abs(x - DOCK)
    station = math.exp(-((near / 1.7) ** 2))
    c.lookat[:] = (
        x + 0.4 - 0.52 * station,
        y - 0.35 * station,
        0.76 + 0.75 * (row["qpos"][2] - 0.78),
    )
    c.distance = 3.72 - 0.52 * station
    c.elevation = -15 - 9 * station - 19 * math.exp(-(((x - 35) / 1.85) ** 2))
    # Stay above and behind the carrier near patrol shelters and bridge piers.
    zone = min(1, max(0, (x - 9) / 2), max(0, (24 - x) / 2))
    river = min(1, max(0, (x - 30) / 2), max(0, (41 - x) / 2))
    c.azimuth = 27 - 21 * zone - 22 * river - 5 * station
    c.elevation -= 11 * zone
    c.lookat[0] += 0.42 * zone
    if row["action"] in ("start", "lift", "close", "scoop", "stow"):
        pullback = min(1, max(0, (row["t"] - 3.55) / 2.0))
        c.lookat[:] = (0.135, 0, 0.927 + 0.063 * pullback)
        c.azimuth = 134 - 45 * pullback
        c.elevation = -13 + 3 * pullback
        c.distance = (2.19 if MANIFEST["robot"] == "g2" else 1.95) + 1.08 * pullback
        # Show the real finger curl at full playback speed. Keep the overhead
        # hoist out of the line of sight while the case rises.
        if 0.95 <= row["t"] < 3.85:
            c.lookat[:] = (
                0.375,
                0,
                0.89 + 0.105 * np.clip((row["t"] - 2.4) / 1.2, 0, 1),
            )
            c.azimuth = 127
            c.elevation = -42
            c.distance = 0.79
    elif 32 < x < 36.4:
        c.lookat[:] = (34.36, y, 0.78)
        c.azimuth = 69 if y > 0 else -69
        c.elevation = -21
        c.distance = 5.28
    elif x > 48 and row["action"] in ("transfer", "lower", "settle", "retract"):
        c.azimuth = 63
        c.distance = 3.95
        c.lookat[:] = (49.25, -0.48, 0.8)
        c.elevation = -25

    return c


def frame(main, plan, seed, row, portals, speed, result, hit):
    draw = ImageDraw.Draw(main)

    def text(x, y, msg, size, color=BONE, mono=False):
        draw.text((x, y), msg, fill=color, font=font(size, mono), anchor="lm")

    draw.rounded_rectangle((22, 20, 466, 98), 9, fill=INK)
    text(38, 44, "05   RARE METALS   /   " + MANIFEST["model"], 19)
    text(
        38,
        76,
        f"{plan.upper()}   SEED {seed:02d}   {row['t']:05.2f} s   {speed}x",
        17,
        MINT,
        True,
    )
    zones = [
        "WAYSTATION",
        "MULE PERIMETER",
        "TIMEFALL   /   BT",
        "RIVER CROSSING",
        "DISTRIBUTION CENTER",
    ]
    stop = row["leg"]
    draw.rounded_rectangle((22, 106, 332, 145), 6, fill=INK)
    text(38, 126, f"{stop + 1:02d}  /  {zones[stop]}", 17, GOLD, True)
    draw.rounded_rectangle((22, 153, 332, 237), 6, fill=INK)
    text(38, 177, f"{row['score']} / 6     METAL CASES", 20, MINT, True)
    text(
        38,
        209,
        f"LIKES*  {row['likes']:03d}    LOSS  {sum(round(v) for v in row['damage']):03d}",
        16,
        GREY,
        True,
    )
    if row["exposure_s"]:
        draw.rounded_rectangle((480, 34, 930, 92), 8, fill=INK)
        text(
            505,
            63,
            f"{'BREAK LOCK' if row['threat'][0] == 'locked' else 'PURSUIT'}    /    {row['exposure_s']:.2f} s",
            23,
            CORAL,
            True,
        )
    elif row["threat"][0] == "escaped" and stop == 1:
        draw.rounded_rectangle((500, 34, 818, 83), 8, fill=INK)
        text(530, 59, "PATROL EVADED", 23, MINT, True)
    if row["rain"] or stop == 2:
        draw.rounded_rectangle((22, 245, 332, 324), 8, fill=INK)
        text(38, 266, f"PACKAGING  {row['shell_pct']:.1f}%", 18, GOLD, True)
        text(
            38, 301, "QUIET APPROACH" if row["rain"] else "OUTSIDE RAIN", 16, MINT, True
        )
    elif stop == 3:
        draw.rounded_rectangle((22, 245, 332, 290), 8, fill=INK)
        angle = math.degrees(row["bridge_rad"])
        text(38, 267, f"LADDER     {angle:4.1f} deg", 18, GOLD, True)
    if row["action"] == "connect":
        draw.rounded_rectangle((482, 34, 930, 90), 8, fill=INK)
        text(500, 62, "LINK DISTRIBUTION CENTER", 21, MINT, True)
    draw.rounded_rectangle((954, 20, 1258, 143), 9, fill=INK)
    text(973, 46, "DELIVER ALL 6 CASES", 20, MINT)
    text(973, 79, "THEN LINK THE CENTER", 17, GREY, True)
    text(973, 114, f"TIME LEFT   {max(0, LIMIT - row['t']):05.1f} s", 19, GOLD, True)
    scan = row.get("scan")
    if scan:
        draw.rounded_rectangle((954, 153, 1258, 284), 7, fill=INK)
        text(972, 176, "ROUTE     RISK    GRADE", 16, GREY, True)
        for j, (warning, grade) in enumerate(scan["survey"]["board"]):
            name = ["LEFT", "CENTER", "RIGHT"][j]
            label = "ALERT" if warning else "CLEAR"
            text(
                972,
                202 + j * 27,
                f"{name:8} {label:8} {grade:4.1f}%",
                17,
                GOLD if scan["lane"] == j else BONE,
                True,
            )
    if not scan and row["leg"] in (0, 1, 2, 3, 4):
        draw.rounded_rectangle((954, 153, 1258, 199), 7, fill=INK)
        tilt = math.degrees(math.hypot(*row["rack_rad"]))
        text(972, 176, f"HARNESS   {tilt:4.1f} deg", 16, GOLD, True)
    draw.rectangle((0, 629, 1280, 720), fill=INK)
    distance = min(1, max(0, row["qpos"][0] / DOCK))
    draw.rectangle((0, 625, 1280, 629), fill="#47646c")
    draw.rectangle((0, 625, round(1280 * distance), 629), fill=MINT)
    for x, _ in portals:
        px = int(x / DOCK * 1280)
        draw.rectangle((px - 2, 621, px + 2, 633), fill=BONE)
    action = row["action"]
    i = stop
    x = row["qpos"][0]
    if result:
        draw.rounded_rectangle((325, 230, 902, 390), 12, fill=INK)
        text(
            354,
            267,
            "TRACKER INTERCEPTION"
            if result == "intercepted"
            else "ORDER 05    /    DELIVERY REPORT",
            22,
            CORAL if result == "intercepted" else MINT,
        )
        text(354, 312, f"{row['score']} / 6   CASES DELIVERED", 27)
        text(
            354,
            355,
            "CARGO LOCK EXPIRED"
            if result == "intercepted"
            else f"{row['score']} OF 6 INTACT   /   *SCALED LIKES",
            20,
            GOLD,
            True,
        )
        text(
            28,
            655,
            result.replace("_", " ").upper(),
            24,
            MINT if result == "order_complete" else CORAL,
        )
    elif hit:
        text(28, 655, hit, 24, CORAL)
    elif action in ("start", "scoop", "close", "lift", "stow"):
        label = {
            "start": "DISPATCH",
            "scoop": "ALIGN FINGERTIPS",
            "close": "CLOSE BOTH HANDS",
            "lift": "DEX3-1  /  PINCH & LIFT"
            if plan != "one_hand"
            else "ONE-HAND ATTEMPT",
            "stow": "HOIST TO RACK",
        }
        text(28, 655, label[action], 22)
    elif action in ("connect", "deploy_ladder", "evade"):
        text(
            28,
            655,
            {
                "connect": "NETWORK LINK",
                "deploy_ladder": "DEPLOY LADDER",
                "evade": "BREAK PURSUIT",
            }[action],
            22,
            GOLD,
        )
    elif action == "open_gate":
        text(28, 655, "PUSH BARRIER", 22, GOLD)
    elif action == "wait":
        text(28, 655, "STABILIZE", 22)
    elif action == "retract":
        text(28, 655, "RACK  /  RETRACT", 22)
    elif action.startswith("cross"):
        lane = int(action[-1])
        text(28, 655, f"PATH  {i + 1}    /    " + ["LEFT", "CENTER", "RIGHT"][lane], 22)
    else:
        text(28, 655, action.upper(), 22)
    text(28, 691, f"{max(0, x):04.1f} m   {row['mass']:.2f} kg ON RACK", 17, GREY, True)
    text(397, 653, "CARGO DAMAGE   /   TOP TO BOTTOM", 15, GREY, True)
    for k, pct in enumerate(reversed(row["damage"])):
        color = CORAL if pct >= 100 else MINT
        draw.rounded_rectangle((396 + k * 66, 672, 458 + k * 66, 703), 4, fill=color)
        text(401 + k * 66, 688, f"{pct:4.1f}%" if pct < 100 else "100%", 15, INK, True)
    text(844, 655, "UNLOADED", 16, GREY, True)
    text(844, 690, f"{row['station']} / 6", 24)
    text(1041, 655, "CREDITED", 16, GREY, True)
    text(1041, 690, f"{row['score']} / 6", 24, GOLD)
    return main


def shots(plan, seed):
    name = f"{plan}-{seed}"
    with gzip.open(LOGS / (name + ".jsonl.gz")) as stream:
        rows = [json.loads(line) for line in stream]
    trace = Path(f"results/traces/{name}-0.jsonl")
    if plan in ("qwen", "deepseek"):
        trace = Path(f"results/models/{name}.jsonl")
    events = [e for row in rows for e in row["events"]]
    if events != [json.loads(s) for s in trace.read_text().splitlines()]:
        raise ValueError("recording does not match formal trace")
    data = layout(seed)
    times = np.array([r["t"] for r in rows])
    target = 0
    while True:
        index = min(len(rows) - 1, np.searchsorted(times, target - 1e-7))
        r = rows[index]
        x = r["qpos"][0]
        r["mass"] = sum(m for m, on in zip(data["masses"], r["ties"]) if on)
        speed = (
            1
            if r["t"] < 4.4
            or 0.45 < x < 1.54
            or 13 < x < 16.6
            or 32.9 < x < 35.6
            or r["action"] in ("confirm", "connect")
            else 4
            if r["station"] > 0
            else 2
        )
        for e in events:
            if e["event"] == "route" and 0 <= r["t"] - e["t"] < 5.6:
                r["scan"] = e
        done = index == len(rows) - 1
        yield r, speed, events[-1]["event"] if done else ""
        if done:
            break
        target += speed / FPS


def export(folder, plan, seed):
    folder.mkdir(parents=True, exist_ok=True)
    view = View(seed)
    view.renderer.save(folder / "scene.npz")
    frames = []
    for r, _, _ in shots(plan, seed):
        view.data.time = r["t"]
        view.update(r["qpos"], r["damage"])
        frames.append(view.renderer.pose(view.data, camera(r)))
    np.save(folder / "frames.npy", frames)
    print(folder, len(frames), flush=True)


def encode(folder, plan, seed):
    inset = (folder / "insets0000.jpg").exists()
    output = LOGS / f"{plan}-{seed}.mp4"
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1280x720",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "6",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i, (row, speed, result) in enumerate(shots(plan, seed)):
            with Image.open(folder / f"{i:05d}.jpg") as im:
                pic = frame(
                    im, plan, seed, row, layout(seed)["paths"], speed, result, None
                )
                if inset:
                    if i % 5 == 0:
                        with Image.open(folder / f"insets{i // 5:04d}.jpg") as source:
                            sample = source.resize((288, 162), Image.Resampling.LANCZOS)
                        stamp = row["t"]
                    draw = ImageDraw.Draw(pic)
                    draw.rounded_rectangle((958, 408, 1258, 609), 7, fill=INK)
                    pic.paste(sample, (964, 414))
                    draw.text(
                        (975, 584),
                        f"ONBOARD   /   {stamp:06.2f} s",
                        font=font(16, True),
                        fill=MINT,
                    )
                pixels = pic.tobytes()
            proc.stdin.write(pixels)
            if result:
                for _ in range(2 * FPS):
                    proc.stdin.write(pixels)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["export", "encode"])
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--plan", choices=["win", "lose", "qwen", "deepseek"], default="win"
    )
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    (export if args.action == "export" else encode)(args.folder, args.plan, args.seed)
