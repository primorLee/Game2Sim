"""Make a time-stamped camera list from a 20 Hz recording. No pose interpolation."""

import argparse
import gzip
import json
from pathlib import Path

import numpy as np

FPS = 20
IDS = ("boar", "lox", "boar2", "lox2", "lox3")


def camera(f, x, clock, end, plan, change):
    phase = f["phase"]
    if clock < 2.75:
        return ((-1.62, 2.185, 1.807), (0.045, -0.440, 0.648), 31.5 + clock * 0.55, 6.7)
    if clock > end - 3.24:
        return ((-1.445, 0.052, 1.486), (-0.741, -0.563, 0.753), 44.5, 7.5)
    if plan == "lose" and 40.1 <= clock < 95.95:
        # Preserve a clear view of both foods throughout the delayed pickup.
        return ((-0.435, 0.148, 1.238), (0.078, -0.544, 0.819), 52, 7.8)
    if phase.endswith("_wait") or (change and "tray" not in phase):
        return ((-0.592, 0.284, 1.285), (0.095, -0.542, 0.81), 50, 7.8)
    name, to, part = phase.split("_")
    if part in ("ready", "carry"):
        if part == "ready" and name == "boar2" and to == "rack":
            return ((-1.565, 2.035, 1.86), (0.018, -0.462, 0.670), 32.0, 6.7)
        # Shoulder view while driving. Only camera tracking is smoothed.
        return ((x - 0.98, 1.06, 1.64), (x - 0.062, -0.472, 0.795), 42.0, 7.6)
    pick = part in ("lower", "close", "lift")
    site = (
        ("board" if to == "rack" else "grate")
        if pick
        else ("grate" if to == "rack" else "tray")
    )
    if site == "board":
        z = 0.805
        y = -0.492 if name not in ("lox2", "lox3") else -0.637
        return ((x - 0.457, 0.016, 1.224), (x - 0.016, y, z), 53, 7.8)
    if site == "grate":
        if pick:
            return ((x + 0.535, 0.212, 1.303), (x - 0.02, -0.534, 0.839), 52, 7.5)
        return ((x - 0.601, 0.262, 1.322), (x - 0.016, -0.534, 0.84), 51, 8.1)
    return ((x - 0.535, 0.142, 1.305), (x - 0.037, -0.566, 0.812), 49, 8.2)


def timeline(trial, plan):
    frames = trial["frames"]
    n = len(frames)
    assert all(abs(f["t"] - (i + 1) / FPS) < 1e-6 for i, f in enumerate(frames))
    normal = np.zeros(n, dtype=bool)
    changes = np.zeros(n, dtype=bool)
    normal[: 3 * FPS] = True
    normal[-4 * FPS :] = True
    for e in trial["events"]:
        if e["event"] in ("reset", "end", "placed"):
            continue
        i = round(e["t"] * FPS) - 1
        a, b = max(0, i - 44), min(i + 18, n)
        normal[a:b] = True
        if e["event"] in ("cooked", "coal"):
            changes[max(0, i - 32) : i + 20] = True
    for i, f in enumerate(frames):
        if f["phase"].endswith(("_close", "_release")):
            normal[max(0, i - 42) : i + 16] = True
    pos = np.array([f["qpos"][0] for f in frames])
    weights = np.hanning(23)
    filtered = np.convolve(
        np.pad(pos, 11, mode="edge"), weights / weights.sum(), mode="valid"
    )
    out = []
    i = 0
    end = frames[-1]["t"]
    while i < n:
        f = frames[i]
        v = 1
        if f["phase"].endswith(("_carry", "_ready", "_wait")):
            for k in (10, 5) if f["phase"].endswith("_wait") else (5,):
                if (
                    i + k < n
                    and not normal[i : i + k + 1].any()
                    and frames[i + k]["phase"] == f["phase"]
                ):
                    v = k
                    break
        out.append(
            {
                "index": i,
                "speed": v,
                "cam": camera(
                    f, float(filtered[i]), f["t"], end, plan, bool(changes[i])
                ),
            }
        )
        i += v
    assert out[0]["index"] == 0 and out[-1]["index"] == n - 1
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("recording", type=Path)
    p.add_argument("plan", choices=["win", "lose"])
    p.add_argument("destination", type=Path)
    a = p.parse_args()
    with gzip.open(a.recording, "rt") as f:
        trial = json.load(f)
    jobs = timeline(trial, a.plan)
    a.destination.write_text(json.dumps(jobs))
    print(a.plan, len(jobs), len(jobs) / FPS, "video seconds before end hold")
