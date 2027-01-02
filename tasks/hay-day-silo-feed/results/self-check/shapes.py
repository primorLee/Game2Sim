"""From a task folder run python results/self-check/shapes.py (or pass a sibling path)."""

import csv
import sys
from pathlib import Path

import mujoco as mj

folder = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
sys.path.insert(0, str(folder))
from env.layout import layout
from env.scene import build

farm = folder.name.startswith("qq-")
model = build(layout(6), True) if farm else build(layout(1000))
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(
    [
        "index",
        "geom",
        "body",
        "visible",
        "type",
        "contype",
        "conaffinity",
        "kg",
        "joint:range:friction",
        "size_xyz",
    ]
)
for i in range(model.ngeom):
    g = model.geom(i)
    b = model.body(int(g.bodyid[0]))
    visible = g.group[0] != 3 and g.rgba[3] > 0
    if g.matid[0] >= 0:
        visible = visible and model.mat_rgba[g.matid[0], 3] > 0
    joints = []
    for j in range(b.jntadr[0], b.jntadr[0] + b.jntnum[0]):
        joint = model.joint(j)
        joints.append(
            f"{joint.name}:{tuple(map(float, joint.range))}:{model.dof_frictionloss[joint.dofadr[0]]:g}"
        )
    out.writerow(
        [
            i,
            g.name or f"#{i}",
            b.name or b.id,
            int(visible),
            mj.mjtGeom(g.type[0]).name.removeprefix("mjGEOM_"),
            g.contype[0],
            g.conaffinity[0],
            round(float(b.mass[0]), 6),
            "/".join(joints),
            " ".join(f"{x:.6g}" for x in g.size),
        ]
    )
