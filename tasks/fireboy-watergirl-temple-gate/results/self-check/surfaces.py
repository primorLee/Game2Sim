"""Run from the reference task with the normal asset cache.

Orthographic line samples on the actual visual triangles in each local frame.
Compare to the analytic primitive or hull face in env/temple_scene.py. These
are targeted witnesses, not a Hausdorff bound or a PhysX contact simulation.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path.cwd()))
from env.architecture import sconces
from env.channels import channel
from env.fixtures import floor_pieces
from env.galleries import scans
from env.layout import build, scale_curbs, wall_segments
from env.metalwork import ballast, gate, gem, grip_roller, pedestal, plate, reliquary
from env.shapes import bounds
from env.stuff import known, ROOT


def front(model, axis, at):
    """Largest coordinate among ray-triangle intersections, or None in a gap."""
    hits = []
    k = "xyz".index(axis)
    uv = [i for i in range(3) if i != k]
    for (vertices, faces), _ in model:
        tri = vertices[faces].astype(float)
        a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
        u, v, w = (b - a)[:, uv], (c - a)[:, uv], at - a[:, uv]

        def cross(x, y):
            return x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0]

        d = cross(u, v)
        ok = abs(d) > 1e-14
        d[~ok] = 1
        x, y = cross(w, v) / d, cross(u, w) / d
        ok &= (x >= -1e-8) & (y >= -1e-8) & (x + y <= 1.00000001)
        if ok.any():
            hits.append((a[:, k] + x * (b - a)[:, k] + y * (c - a)[:, k])[ok].max())
    return max(hits, default=None)


def main():
    layout = build(0)
    print("Slabs, partitions, curbs, sconces:", *(len(list(g)) for g in (
        floor_pieces(layout), wall_segments(layout), scale_curbs(layout), sconces())))
    models = known()["models"]
    assert all((ROOT / m["file"]).is_file() for m in models.values())
    placements = list(csv.DictReader(open("results/placements.csv")))
    seen = Counter()
    for row, (name, parts, foot) in zip(placements, scans(), strict=True):
        low, high = bounds(parts)
        assert row["model"] == name and abs(low[2] - foot) < 1e-5
        for label, side in (("min", low), ("max", high)):
            for ax, value in zip("xyz", side):
                assert abs(float(row[f"{label}_{ax}_m"]) - value) < 1e-5
        seen[name] += 1
    assert set(seen) == set(models)
    print("Placements:", len(placements), json.dumps(seen, sort_keys=True))
    cc = sum(np.linalg.det(v[f].astype(float)).sum() for (v, f), _ in gem(0)) * 1e6 / 6
    print("Crystal signed volume in cubic centimetres:", round(cc, 4))
    samples = [
        ("gem flat", gem(0), "y", [0, .058], .025),
        ("gem crown", gem(0), "y", [0, .0969], .025),
        ("plinth stem", pedestal(0), "x", [0, .40], .205),
        ("plinth top", pedestal(0), "z", [0, 0], .805),
        ("tray bed", reliquary(0), "z", [0, 0], .725),
        ("tray rim", reliquary(0), "z", [.197, 0], .777),
        ("tray base", reliquary(0), "x", [0, .35], .210),
        ("crate handle", ballast(), "x", [0, .253], .215),
        ("roller", grip_roller(), "z", [0, 0], .026),
        ("deck", plate(), "z", [0, 0], .030),
    ]
    for name in ("gate_a", "gate_b", "gate_c"):
        width = layout["doors"][name][2]
        start = width / 2 - .105
        spacing = 2 * start / (round(width / .147) - 1)
        samples.append((name + " gap", gate(width), "x", [start - spacing / 2, .38], .084))
    for name, rect in layout["pools"].items():
        a, b, c, d = rect
        xs = np.linspace(.131 - (b - a) / 2, (b - a) / 2 - .131, round((b - a) / .21))
        ys = np.linspace(.116 - (d - c) / 2, (d - c) / 2 - .116, round((d - c) / .15))
        mid = [np.mean(q[:2]) for q in (xs, ys)]
        samples.append((name + " opening", channel(name, rect), "z", mid, 0.))
    print("name,axis,u_mm,v_mm,visible_mm,collision_mm")
    for name, model, axis, uv, collider in samples:
        hit = front(model, axis, uv)
        print(name, axis, *(round(v * 1000, 3) for v in uv),
              "open" if hit is None else round(hit * 1000, 3), collider * 1000, sep=",")


if __name__ == "__main__":
    main()
