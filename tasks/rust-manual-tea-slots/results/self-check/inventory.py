"""From the task directory run python results/self-check/inventory.py > inventory.csv."""

import csv
import sys
from pathlib import Path

import mujoco as mj

sys.path.insert(0, str(Path.cwd()))
from env.layout import layout
from env.scene import build

m = build(layout(400))
w = csv.writer(sys.stdout)
w.writerow(
    [
        "index",
        "name",
        "body",
        "visible",
        "contact",
        "type",
        "mass_kg",
        "joint",
        "range",
        "frictionloss",
    ]
)
for i in range(m.ngeom):
    g = m.geom(i)
    k = int(m.geom_bodyid[i])
    b = m.body(k)
    joints = list(range(m.body_jntadr[k], m.body_jntadr[k] + m.body_jntnum[k]))
    shown = bool(m.geom_rgba[i, 3] > 0 and m.geom_group[i] != 3)
    w.writerow(
        [
            i,
            g.name or f"geom_{i}",
            b.name,
            int(shown),
            int(bool(m.geom_contype[i] or m.geom_conaffinity[i])),
            mj.mjtGeom(m.geom_type[i]).name,
            round(float(m.body_mass[k]), 6),
            [m.joint(j).name or "free" for j in joints],
            [m.jnt_range[j].tolist() for j in joints],
            [float(m.dof_frictionloss[m.jnt_dofadr[j]]) for j in joints],
        ]
    )
