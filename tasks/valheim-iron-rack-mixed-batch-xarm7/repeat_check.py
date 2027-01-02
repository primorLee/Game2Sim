"""Quantify numerical drift between two experiment folders without reordering time.

The official replay compares the outcome and trace. Here we additionally check
the saved actuator channels, HUD, body transforms, flex vertices and contacts.
Contact rows have no persistent identity within a frame. For a geometric check
we compare both directions within the same frame, geom pair and flex pair.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from env.pipeline.tape import Tape

ROOT = Path(__file__).resolve().parent
EXACT = ("tick", "action", "held", "score", "benchmark")
SCALED = ("ctrl", "qpos", "qvel", "xpos", "xquat", "cam_xpos", "cam_xmat", "vertices")


def require(truth, reason):
    if not truth:
        raise ValueError(reason)


def rows_at(tape, index):
    f = tape.frames
    lo, hi = f["offset"][index : index + 2]
    return np.column_stack((f["pair"][lo:hi], f["flex"][lo:hi, :2])), f["contact"][lo:hi]


def contacts(left, right):
    a, b = left.frames, right.frames
    same_counts = np.array_equal(a["offset"], b["offset"])
    element_changes = (
        int(np.count_nonzero(np.any(a["flex"] != b["flex"], axis=1))) if same_counts else None
    )
    same_identity = (
        same_counts
        and np.array_equal(a["pair"], b["pair"])
        and np.array_equal(a["flex"][:, :2], b["flex"][:, :2])
    )
    if same_identity:
        diff = np.flatnonzero(np.any(a["contact"] != b["contact"], axis=1))
        frames = np.unique(np.searchsorted(a["offset"], diff, side="right") - 1)
    else:
        frames = range(len(left.ticks))
    error = 0
    for i in frames:
        x, p = rows_at(left, i)
        y, q = rows_at(right, i)
        if len(x) == len(y) == 0:
            continue
        agree = np.all(x[:, None] == y, axis=-1)
        require(agree.any(axis=0).all() and agree.any(axis=1).all(), f"contact partners at {i}")
        # Symmetric maximum nearest distance in x, y, z and signed gap, L-infinity.
        distance = abs(p[:, None].astype(np.int64) - q).max(axis=-1)
        distance[~agree] = np.iinfo(np.int64).max
        error = max(error, int(distance.min(0).max()), int(distance.min(1).max()))
    return {
        "same_contact_counts": same_counts,
        "same_partner_order": same_identity,
        "different_flex_rows_at_original_indices": element_changes,
        "max_nearest_contact_or_gap_units": error,
    }


def compare(left, right, row):
    x = Tape(left)
    y = Tape(right)
    require(x.meta == y.meta, "header or trace")
    require(x.hud == y.hud, "HUD or cooking clocks")
    require(x.meta["seed"] == int(row["seed"]), "wrong seed")
    for key in EXACT:
        require(np.array_equal(x.frames[key], y.frames[key]), key)
    error = {k: int(np.max(abs(x.frames[k].astype(np.int64) - y.frames[k]))) for k in SCALED}
    return dict(file=left.name, max_abs_units=error, **contacts(x, y))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("second", type=Path, help="second full recording folder")
    parser.add_argument("--first", type=Path, default=ROOT / "recordings")
    args = parser.parse_args()
    with (ROOT / "results/trials.csv").open() as f:
        rows = list(csv.DictReader(f))
    drift = []
    for row in rows:
        filename = row["condition"] + "-" + row["seed"] + ".npz"
        left, right = args.first / filename, args.second / filename
        require(not left.samefile(right), "inputs refer to the same file")
        if (
            hashlib.sha256(left.read_bytes()).digest()
            != hashlib.sha256(right.read_bytes()).digest()
        ):
            drift.append(compare(left, right, row))
    report = {
        "task": ROOT.name,
        "rows": len(rows),
        "byte_identical": len(rows) - len(drift),
        "same_header_hud_actions_and_held": len(rows),
        "units_per_model_unit": 1000000,
        "different": drift,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
