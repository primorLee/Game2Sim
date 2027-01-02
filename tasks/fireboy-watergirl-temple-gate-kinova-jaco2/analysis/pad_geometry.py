"""Reconstruct all three pad boxes from measured joint angles, independently of grip flags.

--write reads joint frames from the pinned USD inside Kit. Later runs use those
measurements with the 16 release recordings, NumPy and SciPy, without Isaac.
--survey additionally checks the 144 other layouts after analysis.sweep.
--rates checks 20 Hz samples from all 40 instrumented runs after analysis.rates.
"""

import argparse
import csv
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from analysis.audit import OUT, ROOT, TASK, check, file_name, sequence
from analysis.release import sha256
from env.fixtures import GEM_H
from env.recording import read
from env.robot import ARM_MOUNT, JOINTS
from env.rules import GEMS, value

REPORT = OUT / "pad-geometry.json"
SIGNS = np.array(list(itertools.product((-1, 1), repeat=3)))
EDGES = [(i, j) for i in range(8) for j in range(i) if i ^ j in (1, 2, 4)]


def measure_frames():
    from env.get_assets import jaco_path
    from env.isaac.app import launch

    launch()
    from pxr import Usd, UsdPhysics

    from env.isaac.robot import PAD_BEVEL, PAD_HALF, SHOES

    stage = Usd.Stage.Open(jaco_path())
    frames = {}

    def quat(q):
        return [q.GetReal(), *q.GetImaginary()]

    for prim in stage.Traverse():
        if prim.IsA(UsdPhysics.RevoluteJoint):
            joint = UsdPhysics.RevoluteJoint(prim)
            check(joint.GetAxisAttr().Get() == "X", "unexpected USD axis")
            check(not any(joint.GetLocalPos1Attr().Get()), "displaced child pivot")
            frames[prim.GetName()] = {
                "offset": list(joint.GetLocalPos0Attr().Get()),
                "parent": quat(joint.GetLocalRot0Attr().Get()),
                "child": quat(joint.GetLocalRot1Attr().Get()),
            }
    check(set(frames) == set(JOINTS[4:]), "unexpected USD chain")
    return dict(joints=frames, shoes=SHOES, half_size=PAD_HALF, bevel=PAD_BEVEL)


def matrix(wxyz):
    return Rotation.from_quat(np.roll(wxyz, -1, axis=-1)).as_matrix()


def spin(axis, angles):
    return Rotation.from_rotvec(angles[:, None] * np.eye(3)[axis]).as_matrix()


def gap_mm(corners, sign):
    """Minimise signed pad distance over the finite width of the crystal face."""
    radius = value("gem_waist") / 2
    x, y, z = corners.transpose(2, 0, 1)
    check(z.min() > 0 and z.max() < GEM_H, "pad height outside the waist")
    y = sign * y
    # Clip the projected pad to [-radius, radius]. An extremum lies at an
    # original corner or where one of its twelve edges meets either boundary.
    edge = np.where(abs(x) <= radius, y, np.inf).min(axis=1)
    for i, j in EDGES:
        for side in (-radius, radius):
            crossing = (x[:, i] < side) != (x[:, j] < side)
            u = (side - x[crossing, i]) / (x[crossing, j] - x[crossing, i])
            cut = y[crossing, i] + u * (y[crossing, j] - y[crossing, i])
            edge[crossing] = np.minimum(edge[crossing], cut)
    return (edge - radius) * 1000


def joint_poses(q, geometry):
    """Measured world frames of every moving arm link and the added rubber treads."""

    def hinge(origin, rotation, index):
        joint = geometry["joints"][JOINTS[index]]
        turn = matrix(joint["parent"]) @ spin(0, q[:, index]) @ matrix(joint["child"]).T
        return origin + rotation @ joint["offset"], rotation @ turn

    base = q[:, :3].copy()
    base[:, 2] = ARM_MOUNT + q[:, 3]
    palm = (base, spin(2, q[:, 2]))
    for k in range(4, 11):
        palm = hinge(*palm, k)
        yield f"link_{k - 3}", palm
    for j, (offset, quat) in enumerate(geometry["shoes"]):
        finger = hinge(*palm, j + 11)
        tip, axes = hinge(*finger, j + 14)
        yield f"link_finger_{j + 1}", finger
        yield f"link_finger_tip_{j + 1}", (tip, axes)
        yield f"pad_{j + 1}", (tip + axes @ offset, axes @ matrix(quat))


def flat_face(points, side):
    """Find the actual four corners at the Y extremum of a rendered mesh."""
    y = side * points[:, 1]
    face = np.unique(points[np.isclose(y, y.max(), atol=1e-9, rtol=0)], axis=0)
    bounds = face[:, [0, 2]]
    lo, hi = bounds.min(axis=0), bounds.max(axis=0)
    for corner in itertools.product(*zip(lo, hi)):
        check(
            np.min(np.linalg.norm(bounds - corner, axis=1)) < 1e-9,
            "nonrectangular face",
        )
    return y.max(), lo, hi


def patch_corners(j, gem_vertices):
    """A 2 × 14 mm rectangle on the visible quartz flat, away from its bevels."""
    depth, lo, hi = flat_face(gem_vertices, 1 if j == 0 else -1)
    centre = (0, 0.009, -0.009)[j]
    patch = np.array(
        list(
            itertools.product(
                [centre - 0.001, centre + 0.001],
                [depth if j == 0 else -depth],
                [0.049, 0.063],
            )
        )
    )
    check(np.all((lo < patch[:, [0, 2]]) & (patch[:, [0, 2]] < hi)), "off quartz flat")
    return patch


def check_patches(q, bodies, geometry):
    from env.metalwork import gem
    from env.shapes import rounded_block

    corners = SIGNS * geometry["half_size"]
    tread, _ = rounded_block(geometry["half_size"], geometry["bevel"])
    stone = gem(0)[0].mesh[0]
    check(np.array_equal(stone, gem(1)[0].mesh[0]), "different quartz shapes")
    poses = dict(joint_poses(q, geometry))
    crystal = matrix(bodies[:, 3:])
    gaps, margins, offsets = [], [], []
    for j in range(3):
        centre, axes = poses[f"pad_{j + 1}"]
        relative = centre - bodies[:, :3]
        local = corners @ axes.transpose(0, 2, 1)
        side = 1 if j == 0 else -1
        gap = gap_mm((relative[:, None, :] + local) @ crystal, side)
        check(np.max(abs(gap)) < 0.1, f"collision box gap at pad {j + 1}")
        gaps.append([round(float(gap.min()), 5), round(float(gap.max()), 5)])

        # Inverse transform the quartz rectangle into the moving rubber frame.
        # All extrema of these affine inequalities lie at a corner.
        patch = patch_corners(j, stone) @ crystal.transpose(0, 2, 1)
        tread_points = (patch - relative[:, None, :]) @ axes
        depth, lo, hi = flat_face(tread, -side)
        xz = tread_points[:, :, [0, 2]]
        margin = 1000 * np.minimum(xz - lo, hi - xz).min()
        offset = 1000 * np.abs(-side * tread_points[:, :, 1] - depth).max()
        check(margin > 0, f"quartz patch misses tread {j + 1} by {-margin:.4f} mm")
        check(offset < 0.1, f"visible pad {j + 1} plane deviation {offset:.4f} mm")
        margins.append(round(float(margin), 5))
        offsets.append(round(float(offset), 5))
    return dict(
        signed_gap_mm=gaps, min_edge_margin_mm=margins, max_face_offset_mm=offsets
    )


def measure(game, geometry):
    events = game["report"]["events"]
    check(game["joints"] == list(JOINTS), "wrong robot")

    def times(kind):
        return {e["gem"]: e["t"] for e in sequence(events, kind)}

    lift, release = times("gem_lifted"), times("gem_released")
    pairs = [
        (i, f)
        for i, gem in enumerate(GEMS)
        for f in game["frames"]
        if lift[gem] <= f["t"] < release[gem]
    ]
    check({i for i, _ in pairs} == set(range(len(GEMS))), "incomplete carry")
    q = np.array([f["q"][i % 2] for i, f in pairs])
    bodies = np.array([f["bodies"][i] for i, f in pairs])
    return dict(
        seed=game["seed"], samples=len(pairs), **check_patches(q, bodies, geometry)
    )


def recorded_run(path, geometry, seed, digest, hz):
    check(sha256(path) == digest, f"recording changed at {seed} {hz} Hz")
    game = read(path)
    check(game["seed"] == seed and game["physics_dt"] == 1 / hz, "wrong seed or rate")
    return measure(game, geometry)


def summarize(runs):
    bounds = np.array([r["signed_gap_mm"] for r in runs])
    margin = min(min(r["min_edge_margin_mm"]) for r in runs)
    offset = max(max(r["max_face_offset_mm"]) for r in runs)
    print(
        f"Quartz flats, minimum tread margin {margin} mm. Peak surface deviation {offset} mm."
    )
    count = sum(r["samples"] for r in runs) * 3
    print(
        f"{count:,} pad samples. Signed gap {bounds.min():.5f} to {bounds.max():.5f} mm."
    )


def compare_rates(records, geometry):
    from analysis.rates import LOADS, RATES, SEEDS, TABLE, rows, validate

    loads = rows(LOADS)
    validate(rows(TABLE), loads)
    hashes = {(int(r["seed"]), int(r["hz"])): r["sha256"] for r in loads}
    for hz in RATES:
        print(f"{hz} Hz physics, 20 Hz state log")
        runs = []
        for seed in SEEDS:
            path = records / f"instrumented-{seed}-{hz}hz.json.gz"
            runs.append(recorded_run(path, geometry, seed, hashes[seed, hz], hz))
        summarize(runs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--survey", action="store_true")
    mode.add_argument("--rates", action="store_true")
    args = parser.parse_args()
    if args.rates:
        geometry = json.loads(REPORT.read_text())["geometry"]
        compare_rates(args.records or ROOT / "recordings", geometry)
        return
    public = ROOT / "downloads/kinova-jaco2/recordings"
    default = public if public.is_dir() and not args.survey else ROOT / "recordings"
    records = args.records or default
    with (OUT / "replay.csv").open(encoding="utf-8") as f:
        hashes = {
            int(r["seed"]): r["sha256"]
            for r in csv.DictReader(f)
            if r["condition"] == "win"
        }
    seeds = TASK["seeds"]
    if args.survey:
        from analysis.sweep import SEEDS, TABLE, rows

        ledger = {int(r["seed"]): r["sha256"] for r in rows(TABLE)}
        check(ledger.keys() == set(SEEDS), "incomplete survey")
        check(hashes.items() <= ledger.items(), "formal and survey hashes disagree")
        seeds, hashes = SEEDS, ledger
    geometry = (
        measure_frames() if args.write else json.loads(REPORT.read_text())["geometry"]
    )
    runs = []
    for seed in seeds:
        path = records / file_name("win", seed)
        runs.append(recorded_run(path, geometry, seed, hashes[seed], 200))
    # The portable report covers only the recordings in the release.
    report = dict(
        geometry=geometry, runs=[r for r in runs if r["seed"] in TASK["seeds"]]
    )
    if args.write:
        REPORT.write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    else:
        check(report == json.loads(REPORT.read_text()), "pad measurements changed")
    summarize(runs)


if __name__ == "__main__":
    main()
