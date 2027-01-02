"""Compare the contact envelope and the drawn surfaces with radial rays in metres.

No renderer or external assets are needed. A flex contacts a rounded tetrahedral
mesh. Each exposed triangle contributes a translated face, three edge cylinders
and three vertex spheres. Use its outermost intersection along each sample ray.
"""

import json
from pathlib import Path

import numpy as np

from env.cuts import RADIUS, SIZES, form
from env.envelope import rounded, triangles
from env.layout import PORTIONS
from env.pipeline.mesh import cube, unit
from env.skin import patches, weights

ROOT = Path(__file__).resolve().parent


def directions(n=1200):
    i = np.arange(n)
    z = (i + 0.5) * 2 / n - 1
    r = np.sqrt(1 - z * z)
    t = i * 2.399963229728653
    return np.vstack(
        [np.column_stack((r * np.cos(t), r * np.sin(t), z)), np.eye(3), -np.eye(3)]
    )


def report(draw, contact, dirs):
    if not np.all((draw > 0.01) & (contact > 0.01) & (draw < 0.08) & (contact < 0.08)):
        raise ValueError("Ray failed to intersect the cut")
    err = 1000 * (contact - draw)
    side = np.abs(dirs[:, 0]) > 0.90
    return {
        "rays": len(err),
        "median_mm": round(float(np.median(abs(err))), 4),
        "p95_mm": round(float(np.percentile(abs(err), 95)), 4),
        "max_mm": round(float(abs(err).max()), 4),
        "max_grip_mm": round(float(abs(err[side]).max()), 4),
        "contact_more_than_3mm_first": int((err > 3).sum()),
        "visible_more_than_3mm_first": int((err < -3).sum()),
    }


def compare(name, positions=None, n=1200):
    directions0 = directions(n)
    if name == "wood":
        size = (0.052, 0.070, 0.048)
        v, _, _, f = cube(size, 0.003)
        box = (np.array(size) * 0.5 / np.maximum(abs(directions0), 1e-12)).min(axis=1)
        return report(triangles(v[f], directions0), box, directions0)
    v, _, _, f = patches(name)
    half = np.array(SIZES[name[0]]) * 0.5 - RADIUS
    start = form(name)
    p = start if positions is None else positions - positions.mean(axis=0)
    nodes = np.linalg.pinv(weights(start, half)) @ p
    draw = weights(v, half) @ nodes
    # Express sampling directions in the deformed material frame.
    transform = np.linalg.lstsq(start, p, rcond=None)[0]
    rays = unit(directions0 @ transform)
    d = triangles(draw[f], rays)
    c = rounded(p, rays)
    return report(d, c, directions0)


def check():
    base = {"rest": {name: compare(name) for name in ("wood",) + PORTIONS}}
    recording = ROOT / "recordings/win-0.npz"
    if recording.exists():
        from env.pipeline.tape import Tape

        t = Tape(recording)
        base["carry"] = {}
        for i, name in enumerate(PORTIONS):
            idx = next(
                j for j in range(len(t.ticks)) if t.phase(j) == name + " to rack • carry"
            )
            points = t.data("vertices", idx).reshape(5, 27, 3)[i]
            base["carry"][name] = dict(frame=idx, **compare(name, points))
    return base


if __name__ == "__main__":
    stats = check()
    print(json.dumps(stats, indent=2))
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/surfaces.json").write_text(json.dumps(stats, indent=2) + "\n")
