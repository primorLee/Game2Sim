"""Make a player view and a robot view from the exact same recorded time sample."""

import argparse
import atexit
import itertools
import json
import subprocess
from functools import lru_cache
from multiprocessing import get_context
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.arm import MODEL, NAMES
from env.layout import START
from env.scene import scene
from env.tools import visible

BG = "#101c28"
MUTED = "#b4c9ce"
LIGHT = "#f7f9f6"
MINT = "#66e2be"
ORANGE = "#ffac65"
W, H = 1280, 864
FPS = 20


@lru_cache(None)
def font(size, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    f = Path("/usr/share/fonts/truetype/dejavu") / name
    return ImageFont.truetype(str(f) if f.exists() else name, size)


def read(path):
    with np.load(path, allow_pickle=False) as z:
        meta = json.loads(str(z["meta"]))
        assert not meta["interrupted"] and meta["robot"] == MODEL
        ts = np.around(z["k"] * meta["dt"], 3)
        return meta, ts, z["qpos"], z["credit"]


def timeline(path, start, end):
    meta, ts, _, _ = read(path)
    events = meta["events"]
    # Preserve normal speed for both arms around manipulation and scoring.
    fast = np.zeros(len(ts), bool)
    for item in meta["items"]:
        commands = [
            e for e in events if e.get("item") == item and e["event"] == "command"
        ]
        for a, b in itertools.pairwise(commands):
            if a["phase"] in ("return", "drive"):
                fast |= (ts > a["t"] + 0.55) & (ts < b["t"] - 2.15)
    for e in events:
        if e["event"] != "command" or e.get("phase") not in ("return", "drive"):
            fast[(ts >= e["t"] - 2.12) & (ts < e["t"] + 0.5)] = False
    if meta["plan"] == "simultaneous" or end == 5:
        fast[:] = False
    j = int(np.searchsorted(ts, start))
    limit = min(int(np.searchsorted(ts, end, side="right")), len(ts))
    while j < limit:
        step = 3 if j + 3 < limit and fast[j : j + 3].all() else 1
        yield str(path), j, step
        j += step


def setup():
    global model, data, view, lens, opt
    model = scene(True)
    # Use the same light and shadow parameters as the live policy.
    data = mj.MjData(model)
    opt = visible()
    view = mj.Renderer(model, width=1280, height=720, max_geom=3000)
    lens = mj.Renderer(model, width=306, height=204, max_geom=3000)
    atexit.register(view.close)
    atexit.register(lens.close)


@lru_cache(2)
def cached(path):
    return read(path)


def draw(job):
    path, j, step = job
    meta, ts, ps, credits = cached(path)
    t = ts[j]
    plan = meta["plan"]
    crash = plan == "simultaneous"
    first = meta["summary"]["completed"]
    seed = meta["seed"]
    count = int(sum(credits[j]))
    final = j == len(ts) - 1
    events = [e for e in meta["events"] if e["t"] <= t]
    commands = [e for e in events if e["event"] == "command"]
    phase = commands[-1]["phase"] if commands else "settle"
    item = commands[-1]["item"] if commands else "cabinet"
    hand = "R" if item[0] == "R" else "L"
    camera = (
        "wrist"
        if phase
        in ("lower", "grasp", "lift", "land", "release", "clear", "brace", "push")
        else "cam"
    )
    # Keep the joint load in frame. During split work follow the active rover.
    data.qpos[:] = ps[j]
    mj.mj_forward(model, data)
    left, right = START + ps[j, [1, 13]]
    active = left if hand == "L" else right
    centre = (left + right) / 2
    gap = abs(left - right)
    follow = np.clip((gap - 1.7) / 2, 0, 1) if plan != "win" else 0.0
    cam = mj.MjvCamera()
    cam.type = mj.mjtCamera.mjCAMERA_FREE
    cam.lookat[:] = [0.12, centre * (1 - follow) + active * follow, 0.84]
    cam.azimuth = 97
    cam.elevation = -28
    cam.distance = 3.85 + min(gap, 2) * 0.52
    # Follow the independent push from the loading lip to the stripe.
    push = next((e["t"] for e in meta["events"] if e.get("phase") == "push"), -999)
    focus = float(
        np.clip(min((t - push + 3.7) / 1.5, (push + 4.7 - t) / 1.6), 0.0, 1.0)
    )
    focus = focus * focus * (3 - 2 * focus)
    cam.distance -= 1.40 * focus
    cam.lookat[2] -= 0.035 * focus
    cam.azimuth -= 14 * focus
    cam.elevation += 3 * focus
    view.update_scene(data, camera=cam, scene_option=opt)
    im = Image.new("RGB", (W, H), BG)
    im.paste(Image.fromarray(view.render()), (0, 72))
    lens.update_scene(data, camera=hand + camera, scene_option=opt)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(
        (969, 90, 1265, 317), radius=9, fill=BG, outline="#aac2c6", width=1
    )
    im.paste(
        Image.fromarray(lens.render()).resize((282, 188), Image.Resampling.LANCZOS),
        (976, 97),
    )

    def label(x, y, text, size=20, color=LIGHT, b=True, anchor="lm"):
        d.text((x, y), text, font=font(size, b), fill=color, anchor=anchor)

    label(
        989,
        300,
        ("LEFT" if hand == "L" else "RIGHT")
        + ("   /   WRIST" if camera == "wrist" else "   /   MAST"),
        16,
        MINT,
    )
    tag = {"win": "STAGGERED", "lose": "SERIAL", "simultaneous": "COLLISION PROBE"}.get(
        plan, plan.upper()
    )
    accent = MINT if first else ORANGE
    d.rectangle((0, 0, 10, 71), fill=accent)
    label(28, 25, "BAY 04    /    " + tag, 24)
    label(
        29, 53, f"{NAMES[MODEL]}   ·   Plan {plan}   ·   Seed {seed}", 16, MUTED, False
    )
    label(458, 22, f"LOAD ALL {len(meta['items'])}   /   {count} IN", 18)
    for i, ok in enumerate(credits[j]):
        x = 459 + i * 42
        d.rounded_rectangle((x, 43, x + 35, 54), 3, fill=MINT if ok else "#385168")
    label(748, 23, f"SCORE   {100 * count // len(meta['items'])} / 100", 21, accent)
    label(
        749,
        53,
        "PASS STAR   " + ("1" if count == len(meta["items"]) else "0") + " / 1",
        16,
        MUTED,
    )
    left_s = meta["deadline"] - t
    label(
        1251,
        37,
        f"{left_s:05.2f} s   LEFT",
        25,
        ORANGE if left_s < 8 else LIGHT,
        anchor="rm",
    )
    actions = {
        "settle": "Ready at pickup",
        "return": "Return to pickup",
        "align": "Align over handle",
        "lower": "Lower gripper",
        "grasp": "Close gripper",
        "lift": "Lift",
        "drive": "Drive into truck",
        "land": "Set down",
        "line_up": "Align behind the cabinet",
        "brace": "Lower behind the corners",
        "push": "Push past the green line",
        "withdraw": "Release pressure",
        "raise": "Clear the deck",
        "release": "Release",
        "clear": "Withdraw",
        "tuck": "Stow arm",
    }
    title = (
        "Cabinet   /   Both movers"
        if item == "cabinet"
        else ("Left mover" if hand == "L" else "Right mover") + "   /   Carton " + item
    )
    status = title + "     ·     " + actions.get(phase, phase)
    if final:
        status = (
            "ALL FIVE DELIVERED"
            if meta["summary"]["completed"]
            else "TIMEOUT    /    Missing   " + "  ".join(events[-1]["missing"])
        )
    if crash:
        first_hit = next(
            (e for e in events if e["event"] == "incidental" and e["pair"] == "L1/R1"),
            None,
        )
        status = "Development run    /    " + (
            "Cartons collide" if first_hit else "No departure gap"
        )
    if not final and any(e["event"] == "protective_stop" for e in events):
        status = "Protective stop    /    Robot contact"
    d.rectangle((0, 792, W, 795), fill="#334856")
    d.rectangle((0, 792, int(W * t / meta["deadline"]), 795), fill=accent)
    label(29, 829, status, 23, accent if final or crash else LIGHT)
    label(1034, 829, f"{t:06.3f} s", 22, MUTED, anchor="rm")
    label(1250, 829, "FINAL HOLD" if final else f"{step}×", 21, accent, anchor="rm")
    return im.tobytes()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recording", type=Path)
    p.add_argument("movie")
    p.add_argument(
        "--probe", type=Path, help="append a separate development collision excerpt"
    )
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument(
        "--sample", action="store_true", help="only the opening five seconds"
    )
    p.add_argument("--crf", default="18")
    args = p.parse_args()
    main_jobs = list(timeline(args.recording, 0, 5 if args.sample else np.inf))
    jobs = main_jobs.copy()
    if args.probe:
        probe, _, _, _ = read(args.probe)
        hit = next(
            e["t"]
            for e in probe["events"]
            if e["event"] == "incidental" and e["pair"] == "L1/R1"
        )
        jobs.extend(timeline(args.probe, hit - 2.5, hit + 3.5))
    print(len(main_jobs), len(jobs), flush=True)
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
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
        "-vcodec",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "medium",
        "-crf",
        args.crf,
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        args.movie,
    ]
    with (
        get_context("spawn").Pool(args.jobs, initializer=setup) as pool,
        subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc,
    ):
        # Bound the number of large, uncompressed frames in flight.
        for start in range(0, len(jobs), 3 * args.jobs):
            for i, raw in enumerate(
                pool.imap(draw, jobs[start : start + 3 * args.jobs]), start
            ):
                proc.stdin.write(raw)
                if i == len(main_jobs) - 1 and not args.sample:
                    for _ in range(2 * FPS):
                        proc.stdin.write(raw)
            if start % (12 * args.jobs) == 0:
                print(start, flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("video encoder failed")


if __name__ == "__main__":
    main()
