"""Run python -B inventory.py tasks/<task> [seed]. Geom TSV on stdout, checks on stderr."""

import copy
import sys
from collections import Counter
from pathlib import Path

import mujoco as mj
import numpy as np

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from env.arm import build
from env.trial import layout

seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
m, initial, _ = build(layout(seed))


def report(*args):
    print(*args, file=sys.stderr)


def vec(values):
    return ",".join(f"{v:g}" for v in values)


def joints(body):
    for k in np.flatnonzero(m.jnt_bodyid == body):
        j = m.joint(int(k))
        span = vec(j.range) if j.limited[0] else "unlimited"
        yield (
            f"{j.name}/{mj.mjtJoint(j.type[0]).name.split('_')[-1]}/{span}/"
            f"{vec(j.frictionloss)}/{vec(j.damping)}/{vec(j.stiffness)}"
        )


counts = Counter()
visible = m.geom_rgba[:, 3] > 0
contact = (m.geom_conaffinity | m.geom_contype) != 0
fingers = np.isin(m.geom_bodyid, [m.body(s + "_finger").id for s in ("left", "right")])
assert np.all(m.mat_rgba[:, 3] == 1) and m.npair == 0 and m.nflex == 0
print(
    "id",
    "name",
    "body",
    "type",
    "visible",
    "contact",
    "finger_mask_match",
    "masks",
    "local_xyz",
    "size",
    "friction",
    "kg",
    "gravcomp",
    "joint/type/range/frictionloss/damping/stiffness",
    sep="\t",
)
for i in range(m.ngeom):
    b = int(m.geom_bodyid[i])
    c, a = m.geom_contype[i], m.geom_conaffinity[i]
    match = np.any((c & m.geom_conaffinity[fingers]) | (a & m.geom_contype[fingers]))
    v, h = int(visible[i]), int(contact[i])
    counts[f"v{v}c{h}"] += 1
    print(
        i,
        m.geom(i).name or f"#{i}",
        m.body(b).name,
        mj.mjtGeom(m.geom_type[i]).name.split("_")[-1],
        v,
        h,
        int(match),
        f"{c}/{a}",
        vec(m.geom_pos[i]),
        vec(m.geom_size[i]),
        vec(m.geom_friction[i]),
        m.body_mass[b],
        m.body_gravcomp[b],
        "|".join(joints(b)) or "fixed to parent",
        sep="\t",
    )
report(Path(sys.argv[1]).name, seed, mj.__version__, m.ngeom, dict(counts))


def drop(i):
    d = copy.copy(initial)
    g = m.geom(f"scrap{i}").id
    cargo = d.joint(f"cargo{i}")
    z = cargo.qpos[2]
    cargo.qpos[2] += 0.04
    mj.mj_forward(m, d)
    assert not np.any(d.contact.geom == g)
    mj.mj_step(m, d, nstep=round(1 / m.opt.timestep))
    mj.mj_forward(m, d)
    dz = cargo.qpos[2] - z
    speed = np.linalg.norm(cargo.qvel[:3])
    rack = any(g in pair and m.geom("rack").id in pair for pair in d.contact.geom)
    report(
        f"scrap{i}: drop={40 - dz * 1000:.3f} mm, speed={speed:.3g} m/s, rack={rack}"
    )
    assert rack and abs(dz) < 0.001 and speed < 0.001


def push(name, joint, force, face, duration):
    d = copy.copy(initial)
    g = m.geom(name).id
    b = int(m.geom_bodyid[g])
    limit = m.joint(joint).range[1]
    q = d.joint(joint).qpos
    touched = set()
    for _ in range(round(duration / m.opt.timestep)):
        d.qfrc_applied.fill(0)
        p = d.geom_xpos[g] + d.geom_xmat[g].reshape(3, 3) @ (m.geom_size[g] * face)
        mj.mj_applyFT(m, d, force, np.zeros(3), p, b, d.qfrc_applied)
        mj.mj_step(m, d)
        for a, c in d.contact.geom:
            if b in m.geom_bodyid[[a, c]]:
                touched.add(
                    m.geom(int(c if m.geom_bodyid[a] == b else a)).name or "unnamed"
                )
    report(
        f"{name}: {force} N, {q[0]:.6f}/{limit:g} {'rad' if joint == 'lever' else 'm'}, contacts={sorted(touched)}"
    )
    assert abs(q[0] - limit) < 0.001


for i in range(5):
    drop(i)
push("knob", "lever", [1, 0, 0], [-1, 0, 0], 1)
push("pushpad", "plunger", [0, 0, -8], [0, 0, 1], 1)
# Leave the 120 N drive holding open. Push each panel on a separate reset.
for panel in ("hatch_panel", "side_panel"):
    push(panel, "hatch", [0, 0, -123], [0, 0, 1], 6)
