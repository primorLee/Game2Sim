"""Set PYTHONPATH to the task root and run from there. Writes a CSV to stdout."""

import csv
import sys

import mujoco as mj

from env.look import View

m = View(0).model
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(
    [
        "index",
        "name",
        "body",
        "visible",
        "contact",
        "shape",
        "body_kg",
        "friction",
        "joints_range_frictionloss",
    ]
)
for i in range(m.ngeom):
    g = m.geom(i)
    b = m.body(m.geom_bodyid[i])
    visible = m.geom_group[i] != 3 and g.name != "ground" and m.geom_rgba[i, 3] >= 0.01
    joints = []
    for j in range(m.body_jntadr[b.id], m.body_jntadr[b.id] + m.body_jntnum[b.id]):
        bounds = m.jnt_range[j].tolist() if m.jnt_limited[j] else "free"
        joints.append(
            f"{m.joint(j).name} {bounds} {m.dof_frictionloss[m.jnt_dofadr[j]]}"
        )
    out.writerow(
        [
            i,
            g.name or f"geom{i}",
            b.name or b.id,
            int(visible),
            f"{m.geom_contype[i]}/{m.geom_conaffinity[i]}",
            mj.mjtGeom(m.geom_type[i]).name,
            round(m.body_mass[b.id], 6),
            m.geom_friction[i].tolist(),
            " | ".join(joints),
        ]
    )
