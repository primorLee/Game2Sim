"""Check the four visible faces through every loaded interval of the win.

Use the USD joint frames from analysis.assembly and the angles that feed the
renderer. Compare the planar part of each rubber face with the actual mesh,
independent of the specimen's box collider and the contact detector.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from analysis import sweep
from analysis.audit import OUT, TASK, check, file_name
from env.allegro import DIGITS, PAD_BEVEL, PAD_HALF, PADS, SLEEVES
from env.metalwork import gem
from env.recording import read
from env.render import Track
from env.robot import ARM_MOUNT, ARM_SPEED, ARM_TORQUE, JOINTS
from env.rules import GEMS, ROBOTS
from env.shots import Edit
from env.turns import matrix_of, turn_z


def transform(position, rotation):
    matrix = np.eye(4)
    matrix[:3, :3] = rotation
    matrix[:3, 3] = position
    return matrix


def pose(row):
    return transform(row[:3], matrix_of(row[3:]))


def clip(points, axis, sign, limit):
    """Clip a convex polygon to sign * (coordinate - limit) >= 0."""
    out = []
    a = points[-1]
    for b in points:
        ia = sign * (a[axis] - limit) >= 0
        ib = sign * (b[axis] - limit) >= 0
        if ia != ib:
            out.append(a + (b - a) * ((limit - a[axis]) / (b[axis] - a[axis])))
        if ib:
            out.append(b)
        a = b
    check(len(out) >= 3, "rubber face misses the facet")
    return out


def compare(points, facet):
    """Clip to the finite facet in its plane, preserving signed distance in x."""
    low, high = facet
    for axis in (1, 2):
        points = clip(points, axis, 1, low[axis])
        points = clip(points, axis, -1, high[axis])
    p = np.array(points)
    width, height = np.ptp(p[:, 1:], axis=0)
    return np.array([width, height, min(p[:, 0]) - high[0]]) * 1000


def survey(data, frames):
    check(tuple(data["joints"]) == JOINTS, "joint order")
    edges = {
        child: (
            row["parent"],
            row["joint"],
            pose(row["local0"]),
            np.linalg.inv(pose(row["local1"])),
        )
        for child, row in frames.items()
    }
    pads = []
    for j, ((dx, dy, dz), (at, quat)) in enumerate(zip(PAD_HALF, SLEEVES)):
        # The flat rectangle ends one bevel radius inside each rounded edge.
        corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
        sign = -1 if j == 3 else 1
        plane = np.array(
            [
                (-sign * dx, y * (dy - PAD_BEVEL), z * (dz - PAD_BEVEL), 1)
                for y, z in corners
            ]
        )
        pads.append((sign, plane @ transform(at, matrix_of(quat)).T))
    track = Track(data)
    windows = [
        [
            next(
                e["t"]
                for e in track.events
                if e.get("gem") == name and e["event"] == event
            )
            for event in ("gem_lifted", "gem_released")
        ]
        for name in GEMS
    ]
    facets = []
    for i in range(len(GEMS)):
        vertices = gem(i)[0].mesh[0]
        face = vertices[np.isclose(vertices[:, 0], vertices[:, 0].max())]
        check(len(np.unique(face, axis=0)) == 4, "expected a flat rectangular facet")
        facets.append((face.min(axis=0), face.max(axis=0)))

    def observe(frame, i):
        q = frame["q"][i % 2]
        angles = dict(zip(JOINTS, q))
        mount = transform((q[0], q[1], q[3] + ARM_MOUNT), turn_z(q[2]))
        cache = {"/kuka/iiwa7_link_0": np.linalg.inv(pose(frame["bodies"][i])) @ mount}

        def fk(child):
            if child not in cache:
                parent, name, before, after = edges[child]
                rotation = transform((0, 0, 0), turn_z(angles.get(name, 0)))
                cache[child] = fk(parent) @ before @ rotation @ after
            return cache[child]

        for link, (sign, plane) in zip(PADS, pads):
            points = plane @ fk("/kuka/ee_link/" + link).T
            # The thumb faces the symmetric -x facet.
            points[:, 0] *= sign
            yield compare(points[:, :3], facets[i])

    def evaluate(samples):
        held = [[] for _ in GEMS]
        for f in samples:
            for i, (start, end) in enumerate(windows):
                if start <= f["t"] < end:
                    held[i].append(list(observe(f, i)))
        check(all(held), "missing carry")
        values = np.concatenate(held)
        report = {"samples": dict(zip(GEMS, map(len, held)))}
        for i, digit in enumerate(DIGITS):
            width, height, low = values[:, i, :].min(axis=0)
            high = values[:, i, 2].max()
            check(
                width > 0 and height > 0 and -1 < low <= high < 1,
                "out of contact tolerance " + digit,
            )
            report[digit] = {
                "min_overlap_y_mm": round(width, 5),
                "min_overlap_z_mm": round(height, 5),
                "closest_edge_range_mm": [round(low, 5), round(high, 5)],
            }
        return report

    result = {"states_20hz": evaluate(track.frames)}
    if track.seed == 0:
        result["film_24fps"] = evaluate(
            track.sample(t) for t, _ in Edit(track).times(24)
        )
    return result


def joint_ranges(data):
    """Minima and maxima over the recorded servo states of one round."""
    check(tuple(data["robots"]) == ROBOTS, "robot order")
    rows = data["frames"]
    q = np.array([f["q"] for f in rows])[:, :, 4:]
    dq = np.array([f["dq"] for f in rows])[:, :, 4:]
    command = np.array([f["targets"] for f in rows])[:, :, :, 4:]
    return np.stack(
        [
            q.min(0),
            q.max(0),
            np.abs(dq).max(0),
            command[:, :, 0].min(0),
            command[:, :, 0].max(0),
            np.abs(command[:, :, 1]).max(0),
        ]
    )


def joint_table(assembly, ranges, count):
    bounds = {a["prim"].split("/")[-1]: a["degrees"] for a in assembly["joints"]}
    caps = (*ARM_SPEED, *([6.28] * 16))
    effort = (*ARM_TORQUE, *([0.70] * 16))
    check(np.isfinite(ranges).all(), "invalid encoder or target")
    rows = []
    for i, robot in enumerate(ROBOTS):
        for j, name in enumerate(JOINTS[4:]):
            lower, upper = bounds[name]
            q, top, speed, target, far, rate = ranges[:, :, i, j].T
            lo, hi = np.degrees([min(q), max(top)])
            wanted = np.degrees([min(target), max(far)])
            check(
                lower <= min(lo, wanted[0]) <= max(hi, wanted[1]) <= upper,
                name + " angle",
            )
            check(max(max(speed), max(rate)) <= caps[j], name + " rate")
            rows.append(
                {
                    "robot": robot,
                    "joint": name,
                    "samples": count,
                    "limit_lo_deg": lower,
                    "min_deg": round(float(lo), 6),
                    "max_deg": round(float(hi), 6),
                    "limit_hi_deg": upper,
                    "min_target_deg": round(float(wanted[0]), 6),
                    "max_target_deg": round(float(wanted[1]), 6),
                    "max_rad_s": float(max(speed)),
                    "max_target_rad_s": float(max(rate)),
                    "limit_rad_s": round(caps[j], 6),
                    "limit_Nm": effort[j],
                }
            )
    return rows


def verify_table(name, rows, write):
    table = OUT / name
    if write:
        with table.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    with table.open(encoding="utf-8") as f:
        check(
            list(csv.DictReader(f))
            == [{k: str(v) for k, v in row.items()} for row in rows],
            name + " survey differs",
        )


def recordings(folder, assembly, seed_zero, write, all_layouts):
    """Check the released subset and optionally the entire survey in one pass."""
    hashes = sweep.replay_hashes()
    seeds = TASK["seeds"]
    if all_layouts:
        hashes = sweep.survey_hashes(sweep.rows(sweep.TABLE), hashes)
        seeds = sweep.SEEDS
    rows, ranges, lengths = {}, {}, {}
    for seed in seeds:
        path = folder / file_name("win", seed)
        check(
            hashlib.sha256(path.read_bytes()).hexdigest() == hashes.get(seed),
            f"changed win {seed}",
        )
        game = read(path)
        check(
            game["seed"] == seed and game["plan"] == TASK["plans"]["win"],
            "mislabelled win",
        )
        report = survey(game, assembly["joint_frames"])
        ranges[seed] = joint_ranges(game)
        lengths[seed] = len(game["frames"])
        if seed == 0:
            check(report == seed_zero, "public film source differs")
        values = report["states_20hz"]
        rows[seed] = {
            "seed": seed,
            "samples": sum(values["samples"].values()),
            "min_overlap_y_mm": min(values[d]["min_overlap_y_mm"] for d in DIGITS),
            "min_overlap_z_mm": min(values[d]["min_overlap_z_mm"] for d in DIGITS),
            "min_closest_mm": min(
                values[d]["closest_edge_range_mm"][0] for d in DIGITS
            ),
            "max_closest_mm": max(
                values[d]["closest_edge_range_mm"][1] for d in DIGITS
            ),
        }
        if all_layouts and len(rows) % 20 == 0:
            print(f"{len(rows)}/{len(seeds)} wins examined", flush=True)

    def verify(prefix, selected):
        count = sum(lengths[i] for i in selected)
        axes = joint_table(assembly, np.array([ranges[i] for i in selected]), count)
        verify_table(prefix + "facet-loads.csv", [rows[i] for i in selected], write)
        verify_table(prefix + "joint-travel.csv", axes, write)
        print(f"{len(axes)} arm and hand axes, {count} recorded states per axis")

    verify("", TASK["seeds"])
    if all_layouts:
        verify("sweep-", seeds)
    print(
        len(rows),
        "verified wins,",
        sum(row["samples"] for row in rows.values()),
        "held crystal samples",
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    cli.add_argument(
        "--records", type=Path, help="check all 16 winning recordings here"
    )
    cli.add_argument(
        "--all-layouts",
        action="store_true",
        help="also check all 160 wins against the sweep ledger",
    )
    args = cli.parse_args()
    if args.all_layouts and not args.records:
        cli.error("--all-layouts requires --records")
    assembly = json.loads((OUT / "assembly.json").read_text())
    report = survey(read(OUT / "games/win-0.json.gz"), assembly["joint_frames"])
    path = OUT / "facets.json"
    if args.write:
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    check(json.loads(path.read_text()) == report, "cached facet survey differs")
    if args.records:
        recordings(args.records, assembly, report, args.write, args.all_layouts)
    for rate, row in report.items():
        print(
            rate,
            sum(row["samples"].values()),
            "held crystal samples, four overlapping faces each",
        )


if __name__ == "__main__":
    main()
