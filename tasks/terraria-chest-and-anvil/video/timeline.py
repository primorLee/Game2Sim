"""Compose a camera track from the recording without synthesizing arm poses."""

import argparse
import gzip
import json
from pathlib import Path

import numpy as np

FPS = 20


def camera(f, x, end, plan):
    phase, now = f["phase"], f["t"]
    if now < 3.05:
        return ((1.795, 2.42, 1.845), (0.089, -0.428, 0.697), 32 + now * 0.65, 6.5)
    if phase == "raise":
        return ((0.919, 0.017, 1.48), (0.61, -0.55, 0.739), 38, 8.3)
    if now > end - 3.05:
        if plan == "win":
            return ((-1.061, -0.033, 1.174), (-0.573, -0.533, 0.725), 45, 9.0)
        return ((-0.582, 0.064, 1.308), (-0.068, -0.513, 0.722), 42, 8.9)
    name, dest, move = phase.split("_")
    if move in ("ready", "carry"):
        if move == "ready" and dest == "output":
            # Reveal a newly formed object before closing on the next grasp.
            return ((-0.527, -0.103, 1.085), (-0.067, -0.541, 0.74), 59, 8.8)
        if (name in ("wood1", "Pb1") and move == "ready") or (
            name == "chest" and move == "carry"
        ):
            return ((1.739, 2.1, 1.97), (0.086, -0.42, 0.70), 34, 6.9)
        return ((x - 0.97, 1.075, 1.73), (x - 0.05, -0.476, 0.791), 41, 7.1)
    pick = move in ("down", "close", "lift")
    if pick:
        if dest == "output":
            return ((-0.603, 0.058, 1.196), (-0.042, -0.559, 0.837), 52, 7.8)
        if dest == "stock":
            return ((-0.427, 0.015, 1.259), (0.094, -0.597, 0.817), 54, 8.2)
        if name.startswith("wood"):
            return ((x - 0.486, 0.092, 1.25), (x - 0.018, -0.547, 0.802), 54, 8.4)
        return ((x + 0.511, 0.062, 1.284), (x - 0.020, -0.571, 0.808), 52, 8.5)
    if dest == "output":
        return ((-1.09, 0.083, 1.239), (-0.567, -0.536, 0.752), 46.5, 8.6)
    if dest == "forge":
        return ((-0.45, 0.068, 1.270), (0.084, -0.581, 0.773), 52, 8.3)
    if dest == "stock":
        return ((x - 0.543, 0.108, 1.369), (x - 0.026, -0.559, 0.797), 48, 8.5)
    return ((-0.651, 0.103, 1.369), (-0.067, -0.529, 0.746), 45, 8.2)


def timeline(trial, plan):
    frames = trial["frames"]
    count = len(frames)
    assert all(abs(f["t"] - (j + 1) / FPS) < 1e-6 for j, f in enumerate(frames))
    full = np.zeros(count, dtype=bool)
    full[: 5 * FPS] = True
    full[-5 * FPS :] = True
    for e in trial["events"]:
        if e["event"] in ("reset", "placed"):
            continue
        j = round(e["t"] * FPS) - 1
        full[max(0, j - 44) : j + 18] = True
    for j, f in enumerate(frames):
        if f["phase"].endswith(("_close", "_release")):
            full[max(0, j - 42) : j + 16] = True
    base_x = np.array([f["qpos"][0] for f in frames])
    w = np.hanning(23)
    track = np.convolve(np.pad(base_x, 11, mode="edge"), w / w.sum(), mode="valid")
    jobs = []
    i = 0
    while i < count:
        f = frames[i]
        speed = 1
        # Time compression is confined to the middle of an uninterrupted drive.
        if (
            f["phase"].endswith(("_ready", "_carry"))
            and i + 5 < count
            and not full[i : i + 6].any()
            and frames[i + 5]["phase"] == f["phase"]
        ):
            speed = 5
        jobs.append(
            {
                "index": i,
                "speed": speed,
                "cam": camera(f, float(track[i]), frames[-1]["t"], plan),
            }
        )
        i += speed
    assert jobs[-1]["index"] == count - 1
    return jobs


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("recording", type=Path)
    parser.add_argument("plan", choices=["win", "lose"])
    parser.add_argument("destination", type=Path)
    a = parser.parse_args()
    with gzip.open(a.recording, "rt") as src:
        trial = json.load(src)
    jobs = timeline(trial, a.plan)
    a.destination.write_text(json.dumps(jobs))
    print(a.plan, len(jobs), len(jobs) / FPS, "video seconds before end hold")
