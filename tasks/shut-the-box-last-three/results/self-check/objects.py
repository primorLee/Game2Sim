"""From the repository root, pass a task directory and optionally its win-100.npz."""
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import mujoco as mj
import numpy as np

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from env.layout import direction
from env.robot import ROBOT, ROOT, TIPS
from env.scene import model
from env.trial import reset, run

m = model(direction(100))
d = reset(m, 100)
vis = (m.geom_group < 3) & (m.geom_rgba[:, 3] > 0)
hit = (m.geom_contype | m.geom_conaffinity) != 0
tip = np.isin(m.geom_bodyid, [m.body(t).id for t in TIPS]) & hit
assert not m.nflex and not m.nmocap and not m.body_gravcomp.any()
print(ROBOT, mj.__version__, m.ngeom, Counter(zip(vis.tolist(), hit.tolist())))
print("robot mass kg", m.body_mass[1:m.body('key').id].sum())
print("id name body material shown contact masks type size kg friction joint:range,loss,damping,k")
for i in range(m.ngeom):
    g = m.geom(i)
    b = m.body(g.bodyid[0])
    js = []
    for j in np.flatnonzero(m.jnt_bodyid == b.id):
        k = m.jnt_dofadr[j]
        js.append((m.joint(j).name, m.jnt_range[j].tolist(), float(m.dof_frictionloss[k]),
                   float(m.dof_damping[k]), float(m.jnt_stiffness[j])))
    mat = m.material(g.matid[0]).name if g.matid[0] >= 0 else "-"
    kind = mj.mjtGeom(m.geom_type[i]).name.removeprefix("mjGEOM_")
    if hit[i]:
        assert ((m.geom_contype[tip] & m.geom_conaffinity[i]) |
                (m.geom_conaffinity[tip] & m.geom_contype[i])).any()
    print(i, g.name or f"#{i}", b.name, mat, "dice" if g.name.startswith("pip") else int(vis[i]),
          int(hit[i]), m.geom_contype[i], m.geom_conaffinity[i], kind, g.size.tolist(),
          b.mass[0], g.friction.tolist(), js or "fixed to parent")

# Support planes normal to +/- x,y,z in each body's own coordinates.
def bounds(i):
    g = m.geom(i)
    R = np.empty(9)
    mj.mju_quat2Mat(R, g.quat)
    R = R.reshape(3, 3)
    t, a = m.geom_type[i], g.size
    if t == mj.mjtGeom.mjGEOM_MESH:
        j = m.geom_dataid[i]
        start = m.mesh_vertadr[j]
        v = m.mesh_vert[start:start + m.mesh_vertnum[j]] @ R.T
        return g.pos + np.array([v.min(0), v.max(0)])
    r = {
        mj.mjtGeom.mjGEOM_BOX: abs(R) @ a,
        mj.mjtGeom.mjGEOM_SPHERE: a[0] * np.ones(3),
        mj.mjtGeom.mjGEOM_CAPSULE: a[0] + abs(R[:, 2]) * a[1],
        mj.mjtGeom.mjGEOM_CYLINDER: np.linalg.norm(R[:, :2], axis=1) * a[0] + abs(R[:, 2]) * a[1],
    }[t]
    return np.array([g.pos - r, g.pos + r])

for b in range(1, m.nbody):
    def envelope(which, body_id=b):
        rows = [bounds(i) for i in np.flatnonzero(which & (m.geom_bodyid == body_id))]
        if rows:
            return np.array([np.min(rows, 0)[0], np.max(rows, 0)[1]]) * 1000

    v, c = envelope(vis), envelope(hit)
    print("bounds mm", m.body(b).name, "visible", "none" if v is None else v.round(2).tolist(), "contact",
          "missing" if c is None else c.round(2).tolist())

# Load the slides to their physical stops on a separate parked copy, then release.
d.qfrc_applied[-11:-9] = [5.3, 2.2]
mj.mj_step(m, d, 500)
print("loaded mm", 1000*d.qpos[-11:-9], "contact", d.contact.geom, d.contact.dist)
d.qfrc_applied[:] = 0
mj.mj_step(m, d, 500)
print("released mm", 1000*d.qpos[-11:-9])

# Observe each unmodified integration step and compare the resulting samples with the film source.
step = mj.mj_step
q, pairs = [], Counter()
deepest = {}
if ROBOT == "iiwa":
    g = np.flatnonzero((m.geom_bodyid == m.body("mf_tip").id) & vis)[0]
    mesh = m.geom_dataid[g]
    start = m.mesh_vertadr[mesh]
    vertices = m.mesh_vert[start:start + m.mesh_vertnum[mesh]]
    worst = [0.0, 0.0]
def watch(m, d):
    step(m, d)
    q.append(d.qpos[-11:].copy())
    for a, b, dist in zip(d.contact.geom[:, 0], d.contact.geom[:, 1], d.contact.dist):
        pair = tuple(sorted(m.body(m.geom_bodyid[i]).name for i in [a, b]))
        pairs[pair] += 1
        kind = tuple(x.rstrip("123456789") for x in pair)
        point = (round(float(1000*dist), 4), round(d.time, 3), pair)
        deepest[kind] = min(deepest.get(kind, point), point)
        if ROBOT == "iiwa" and "tile" in kind and dist < worst[0]:
            # At peak solver overlap transform every fingertip vertex into the tile's frame.
            k = a if m.geom(a).name.startswith("piece") else b
            R = d.geom_xmat[k].reshape(3, 3)
            X = vertices @ (d.geom_xmat[g].reshape(3, 3).T @ R)
            X += (d.geom_xpos[g] - d.geom_xpos[k]) @ R
            worst[:] = [dist, (m.geom_size[k] - abs(X)).min(1).max()]

with TemporaryDirectory() as td, patch.object(mj, "mj_step", watch):
    path = Path(td) / "trial.npz"
    assert run("win", 100, archive=path)["completed"]
    source = sys.argv[2] if len(sys.argv) > 2 else ROOT / "recordings/win-100.npz"
    with np.load(path) as trial, np.load(source) as film:
        for k in trial.files:
            np.testing.assert_array_equal(trial[k], film[k])
        print("matched", len(film["time"]))
if ROBOT == "iiwa":
    print("visible penetration at worst tile contact mm", 1000*worst[1])
q = np.asarray(q)
print("steps", len(q), "pairs", pairs, "deepest mm and s", list(deepest.values()))
print("peak mm", q[:, :2].max(0)*1000, "final rad", q[-1, 2:])
print("max change per step", abs(np.diff(q, axis=0)).max(0))
