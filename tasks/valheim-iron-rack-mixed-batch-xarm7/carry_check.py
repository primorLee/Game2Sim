"""Estimate roll during free transport from the recorded deformation field.

Run without options for the public seed-zero win. Use --all to measure every
recorded win or --file to inspect a specified tape, including a failed trial.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from env.cuts import form
from env.layout import PORTIONS
from env.pipeline.tape import decode


def roll(rest, measured):
    """Remove translation and strain. Fit the rotation of the material frame."""
    centered = measured - measured.mean(axis=1, keepdims=True)
    maps = np.linalg.pinv(rest - rest.mean(axis=0))[None] @ centered
    u, sigma, vt = np.linalg.svd(maps)
    rot = u @ vt
    if np.any(sigma[:, -1] <= 0) or np.any(np.linalg.det(rot) <= 0):
        raise ValueError("Invalid orientation during transport")
    return np.degrees(np.arctan2(rot[:, 1, 2], rot[:, 2, 2]))


def measure(file):
    with np.load(file, allow_pickle=False) as tape:
        meta = decode(tape["header"])
        phases = meta["phases"]
        action = tape["action"]
        ticks = tape["tick"]
        v = tape["vertices"].T.reshape(len(action), len(PORTIONS), 27, 3)
        v = v / meta["scale"]
    for i, item in enumerate(PORTIONS):
        for where in ("rack", "platter"):
            label = f"{item} to {where} • carry"
            if label not in phases:
                continue
            mask = action == phases.index(label)
            angles = roll(form(item), v[mask, i])
            idx = np.argmax(np.abs(angles))
            yield dict(
                seed=meta["seed"],
                item=item,
                to=where,
                samples=len(angles),
                peak_at_s=float(ticks[mask][idx] / 100),
                max_abs_roll_deg=round(float(abs(angles[idx])), 3),
            )


def summary(paths):
    legs = [row for path in paths for row in measure(path)]
    if not legs:
        raise ValueError("No recorded carries")
    peaks = [x["max_abs_roll_deg"] for x in legs]
    return dict(
        recordings=len(paths),
        carries=len(legs),
        frames=sum(x["samples"] for x in legs),
        median_peak_deg=round(float(np.median(peaks)), 3),
        worst=max(legs, key=lambda x: x["max_abs_roll_deg"]),
        by_item={
            name: max(
                (r["max_abs_roll_deg"] for r in legs if r["item"] == name), default=None
            )
            for name in PORTIONS
        },
        legs=legs,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    opts = parser.add_mutually_exclusive_group()
    opts.add_argument("--all", action="store_true")
    opts.add_argument("--file", type=Path)
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent / "recordings"
    paths = (
        sorted(folder.glob("win-*.npz"))
        if args.all
        else [args.file or folder / "win-0.npz"]
    )
    print(json.dumps(summary(paths), indent=2))
