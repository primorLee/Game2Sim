"""Path-traced replay of measured poses. Requires ffmpeg with libx264 to encode.

Example (omit --seconds for the whole trial):
python -m env.movie recordings/standard-win-normal-0.json.gz --height 720 --fps 3 --speed 8 --seconds 5
Add --estimate to count uncached camera images without opening Isaac Sim.
Use --events only for a diagnostic slideshow, never as a complete replay.
"""

import argparse
import gzip
import hashlib
import json
import math
import os
import subprocess
import tempfile
from bisect import bisect_left
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

from env.kit import HEIGHT, QUALITY, WORKER_ENV, quality, start

ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def schedule(trial, fps, speed, seconds=None, events_only=False):
    """Select recorded samples. Slow down ahead of events, hold at the end."""
    frames = trial["frames"]
    times = [f["t"] for f in frames]
    if not times or any(times[i] <= times[i - 1] for i in range(1, len(times))):
        raise ValueError("Expected ordered samples")
    result = trial["result"]
    if (
        trial["rule_off"]
        or "error" in result
        or result["source_score"] != frames[-1]["score"]
    ):
        raise ValueError("Need a complete trace with all rules enabled")
    events = result["events"]
    stop = len(times) - 1
    if seconds is not None:
        stop = min(stop, bisect_left(times, seconds - 1e-8))
    important = {0, stop}
    normal = []
    for e in events:
        t = e["t"]
        # Events are rounded to six decimal places in the recorder.
        k = min(len(times) - 1, bisect_left(times, t - 1e-6))
        if k <= stop:
            important.add(k)
            if k > 0:
                important.add(k - 1)
        normal.append((t - 2 - 1e-6, t + 0.5))
    # Include the first actual contact with each control in addition to the
    # event frame at which required travel was reached.
    controls = {
        "/World/FeedLatch",
        "/World/PowerSlide",
        "/World/smelter",
        "/World/constructor",
    }
    for i in range(1, stop + 1):
        for pair in frames[i].get("contacts", []):
            if controls.intersection(pair) and any(
                "finger" in name.lower() for name in pair
            ):
                important.add(i)
                controls.difference_update(pair)
        if frames[i]["held"] != frames[i - 1]["held"]:
            important.add(i)
    chosen = set(important)
    if not events_only:
        for n in range(1, math.ceil(times[stop] * fps)):
            k = bisect_left(times, n / fps - 1e-9)
            if k <= stop:
                chosen.add(k)
    rate = max(24, fps * speed)
    points = sorted(chosen)
    timeline = []
    ticks = 0
    written = 0
    for j, i in enumerate(points):
        factor = 1 if any(lo <= times[i] <= hi for lo, hi in normal) else speed
        if events_only or i == stop:
            factor = 0
            repeats = rate if events_only else 2 * rate
        else:
            ticks += (times[points[j + 1]] - times[i]) * rate / factor
            repeats = max(1, round(ticks) - written)
            written += repeats
        timeline.append((i, factor, repeats))
    return rate, timeline


def scene_key(trial):
    # Invalidate cached pixels after changes to assets, models, lights or cameras.
    folder = ROOT / "env"
    ignored = {
        "camera.py",
        "capture.py",
        "movie.py",
        "player.py",
        "robot.py",
        "trial.py",
        "detection.py",
        "skills.py",
    }
    files = [p for p in folder.iterdir() if p.is_file() and p.name not in ignored]
    source = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    model = json.loads((ROOT / "task.json").read_text())["robot"]["model"]
    return digest([source, QUALITY, model, trial["seed"], trial["cameras"]])


def image_key(scene, frame, view, size):
    # No plan name or timestamp. Identical physical prefixes share both views.
    return digest([scene, frame["bodies"], frame["panel"], view, size])


def cached(path):
    meta = path.with_suffix(".json")
    try:
        info = json.loads(meta.read_text())
        return (
            info["key"] == path.stem
            and info["quality"] == QUALITY
            and info["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
        )
    except (KeyError, OSError, ValueError, TypeError):
        return False


def save(path, rgb):
    from PIL import Image

    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    Image.fromarray(rgb).save(tmp, format="PNG")
    meta = {
        "key": path.stem,
        "sha256": hashlib.sha256(tmp.read_bytes()).hexdigest(),
        "quality": quality(),
        "width": rgb.shape[1],
        "height": rgb.shape[0],
    }
    tmp.replace(path)
    tmp.write_text(json.dumps(meta))
    tmp.replace(path.with_suffix(".json"))


@contextmanager
def renderer(trial, views):
    """One display-only stage, two synchronized render products, no physics ticks."""
    app = start()
    import numpy as np
    import omni.replicator.core as rep
    import omni.usd
    from pxr import UsdPhysics

    from env.panel import update_panel
    from env.stage import BODIES, LINKS, build, pose

    context = omni.usd.get_context()
    context.new_stage()
    stage = context.get_stage()
    build(stage, trial["seed"], SimpleNamespace(**trial["frames"][0]["panel"]))
    stage.RemovePrim("/World/Physics")
    bodies = {name: stage.GetPrimAtPath(name) for name in BODIES}
    for prim in bodies.values():
        UsdPhysics.RigidBodyAPI.Apply(prim).CreateRigidBodyEnabledAttr(False)
    rep.orchestrator.set_capture_on_play(False)
    streams = {}
    try:
        for view, size in views.items():
            camera = LINKS[-3] + "/wrist" if view == "wrist" else "/World/" + view
            if not stage.GetPrimAtPath(camera):
                raise ValueError(f"Missing camera {camera}")
            product = rep.create.render_product(camera, size)
            rgb = rep.AnnotatorRegistry.get_annotator("rgb")
            rgb.attach([product])
            streams[view] = (product, rgb)
        for _ in range(5):
            app.update()

        def capture(frame, paths):
            if bodies.keys() != frame["bodies"].keys():
                raise ValueError("Recorded bodies do not match this robot")
            for name, prim in bodies.items():
                state = frame["bodies"][name]
                pose(prim, state[:3], state[3:])
            update_panel(stage, SimpleNamespace(**frame["panel"]))
            quality(apply=True)
            rep.orchestrator.step(
                delta_time=0.0, pause_timeline=True, wait_for_render=True
            )
            quality()
            for view, path in paths.items():
                data = np.asarray(streams[view][1].get_data())[..., :3].copy()
                w, h = views[view]
                if data.shape != (h, w, 3) or data.dtype != np.uint8 or data.std() < 5:
                    raise RuntimeError(f"Bad RGB frame from {view}")
                save(path, data)

        yield capture
    finally:
        for product, rgb in streams.values():
            rgb.detach([product])
            product.destroy()


def banner(frame, trial, model, speed, fps, kind, width):
    """Render only the caption strip. ffmpeg composites the two original views."""
    from PIL import Image, ImageDraw, ImageFont

    panel = frame["panel"]
    text = (
        "POWER TRIP"
        if panel["tripped"]
        else "EXPIRED"
        if panel["expired"]
        else "COMPLETE"
        if panel["plates"] == 4
        else frame["action"]
    )
    playback = f"{speed}x" if speed else "hold"
    sampling = "Events" if kind == "Events" else f"{kind}    {fps} Hz"
    line = (
        f"{model}   /   {trial['plan']}   /   seed {trial['seed']}     "
        f"{frame['t']:.2f} s    {playback}    {sampling}"
    )
    score = f"{panel['capacity']} MW     {frame['score']}/4 plates     {text}"
    height = width // 24
    img = Image.new("RGB", (width, height), "#101820")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=width // 66)
    draw.text((height // 3, height // 2), line, font=font, fill="#f5f8ff", anchor="lm")
    draw.text(
        (width - height // 3, height // 2),
        score,
        font=font,
        fill="#ffbb58",
        anchor="rm",
    )
    return img


def encode(out, trial, model, rows, rate, width, fps, kind):
    """Repeat genuine samples for their recorded intervals. Never interpolate."""
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        temp = Path(d)
        k = 0
        for row in rows:
            f = trial["frames"][row["frame"]]
            bar = temp / f"label-{row['frame']}.png"
            banner(f, trial, model, row["speed"], fps, kind, width).save(bar)
            for _ in range(row["repeat"]):
                for name, source in (
                    ("main", row["main"]),
                    ("wrist", row["wrist"]),
                    ("bar", bar),
                ):
                    (temp / f"{name}-{k:06d}.png").symlink_to(Path(source).resolve())
                k += 1
        inputs = []
        for name in ("main", "wrist", "bar"):
            inputs.extend(
                ["-framerate", str(rate), "-i", str(temp / (name + "-%06d.png"))]
            )
        filters = (
            "[1:v]pad=iw+4:ih+4:2:2:white[inset];"
            "[0:v][inset]overlay=W-w-12:12[pair];"
            "[pair][2:v]overlay=0:H-h,format=yuv420p[video]"
        )
        output = temp / "clip.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                *inputs,
                "-filter_complex",
                filters,
                "-map",
                "[video]",
                "-c:v",
                "libx264",
                "-crf",
                "14",
                "-movflags",
                "+faststart",
                str(output),
            ],
            check=True,
            env=WORKER_ENV,
        )
        output.replace(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recording", type=Path)
    p.add_argument("--height", type=int, choices=(720, 1080, HEIGHT), default=HEIGHT)
    p.add_argument("--main", choices=("sensor", "whole", "work"), default="sensor")
    p.add_argument(
        "--fps",
        type=int,
        choices=range(1, 21),
        default=20,
        help="samples per simulation second",
    )
    p.add_argument("--speed", type=int, choices=range(1, 9), default=1)
    p.add_argument("--seconds", type=float, help="short diagnostic clip only")
    p.add_argument("--events", action="store_true", help="keyframe slideshow only")
    p.add_argument("--directory", type=Path, default=ROOT / "captures" / "movie")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--render-only", action="store_true")
    mode.add_argument("--encode-only", action="store_true")
    mode.add_argument("--estimate", action="store_true")
    args = p.parse_args()
    if args.seconds is not None and not 0 < args.seconds <= 300:
        p.error("--seconds must be positive and at most 300")
    data = args.recording.read_bytes()
    trial = json.loads(gzip.decompress(data))
    model = json.loads((ROOT / "task.json").read_text())["robot"]["model"]
    rate, timeline = schedule(trial, args.fps, args.speed, args.seconds, args.events)
    width = args.height * 16 // 9
    views = {args.main: (width, args.height), "wrist": (width // 4, args.height // 4)}
    scene = scene_key(trial)
    folder = args.directory
    cache = folder / "cache"
    kind = "Events" if args.events else "Pilot" if args.seconds else "Replay"
    prefix = args.recording.name.split(".")[0]
    out = (
        folder
        / f"{prefix}-{kind}-{args.main}-{args.height}p-{args.fps}hz-{args.speed}x.mp4"
    )
    rows, todo, seen = [], {}, set()
    for index, factor, repeats in timeline:
        frame = trial["frames"][index]
        paths = {}
        for view, size in views.items():
            path = cache / (image_key(scene, frame, view, size) + ".png")
            paths[view] = path
            if path not in seen and not cached(path):
                todo.setdefault(index, {})[view] = path
            seen.add(path)
        rows.append(
            {
                "frame": index,
                "time": frame["t"],
                "speed": factor,
                "repeat": repeats,
                "score": frame["score"],
                "main": paths[args.main],
                "wrist": paths["wrist"],
            }
        )
    duration = sum(r["repeat"] for r in rows) / rate
    print(
        out.name,
        "samples",
        len(rows),
        "uncached time points",
        len(todo),
        "duration",
        round(duration, 3),
        "s",
        "encoded fps",
        rate,
        flush=True,
    )
    if args.estimate:
        return
    if duration > 300:
        raise ValueError("Clip exceeds five minutes")
    if todo and args.encode_only:
        raise ValueError("Missing or damaged frames. Resume rendering first.")
    cache.mkdir(parents=True, exist_ok=True)
    if todo:
        with renderer(trial, views) as capture:
            for n, (idx, paths) in enumerate(todo.items(), 1):
                print(f"Rendering {n}/{len(todo)} sample {idx}", flush=True)
                capture(trial["frames"][idx], paths)
    if not args.render_only:
        encode(out, trial, model, rows, rate, width, args.fps, kind)
        for row in rows:
            for key in ("main", "wrist"):
                row[key] = row[key].name
        meta = {
            "trace_sha256": hashlib.sha256(data).hexdigest(),
            "settings": QUALITY,
            "scene_sha256": scene,
            "model": model,
            "views": views,
            "seed": trial["seed"],
            "plan": trial["plan"],
            "mode": kind,
            "output_fps": rate,
            "sample_hz": args.fps,
            "samples": rows,
        }
        out.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n")
        print("Encoded", out, flush=True)


if __name__ == "__main__":
    main()
