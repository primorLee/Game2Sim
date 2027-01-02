"""Build a portable, motion-free G1 articulation from the pinned Menagerie asset."""

import gzip, json, sys, shutil
from pathlib import Path
import numpy as np
import mujoco as mj
import yaml
from hands import model
from scipy.spatial import ConvexHull

here = Path(__file__).resolve().parent
root = Path(sys.argv[1])
cfg = yaml.safe_load((root / "deploy.yaml").read_text())
q0 = np.array(cfg["default_joint_pos"])[np.argsort(cfg["joint_ids_map"])]
m, fingers = model(root)
d = mj.MjData(m)
names = [m.joint(k).name for k in range(1, m.njnt) if "_hand_" not in m.joint(k).name]
assert len(names) == 29
names.extend(f[0] for f in fingers)
curl = [f[2] for f in fingers]
home = np.r_[q0, 0.35 * np.array(curl)]
for joint, value in zip(names, home):
    d.joint(joint).qpos[0] = value
mj.mj_forward(m, d)
foot = np.where(m.geom_type == mj.mjtGeom.mjGEOM_SPHERE)[0]
assert len(foot) == 8
d.qpos[2] += 0.002 - min(d.geom_xpos[foot, 2] - m.geom_size[foot, 0])
mj.mj_forward(m, d)
robot = dict(
    kp=cfg["stiffness"] + [2.4] * 14,
    kd=cfg["damping"] + [0.045] * 14,
    home=home.tolist(),
    indices=cfg["joint_ids_map"],
    torque=m.actuator_forcerange[:, 1].tolist() + [f[1] for f in fingers],
    links={},
    joints=names,
    curl=curl,
)
for i in range(1, m.nbody):
    b = m.body(i)
    z = dict(
        parent=m.body(b.parentid[0]).name,
        pos=b.pos.tolist(),
        rot=b.quat.tolist(),
        home=d.xpos[i].tolist(),
        ori=d.xquat[i].tolist(),
        mass=float(b.mass[0]),
        center=b.ipos.tolist(),
        inertia=b.inertia.tolist(),
        principal=b.iquat.tolist(),
        shapes=[],
    )
    if i > 1:
        j = m.joint(b.jntadr[0])
        assert np.all(j.pos == 0) and j.axis.max() == 1.0
        z.update(joint=j.name, axis="XYZ"[int(j.axis.argmax())], limits=j.range.tolist())
    for k in np.where(m.geom_bodyid == i)[0]:
        g = m.geom(k)
        if not g.contype[0]:
            continue
        u = dict(pos=g.pos.tolist(), rot=g.quat.tolist(), size=g.size.tolist())
        if g.type[0] == mj.mjtGeom.mjGEOM_MESH:
            me = m.mesh(g.dataid[0])
            verts = m.mesh_vert[me.vertadr[0] : me.vertadr[0] + me.vertnum[0]].astype(float)
            # Retain extremal points on a spherical grid, not the display triangles.
            a = np.arange(110)
            y = 1 - (2 * a + 1) / len(a)
            t = a * 2.399963
            rr = np.sqrt(1 - y * y)
            dirs = np.stack((rr * np.sin(t), rr * np.cos(t), y))
            v = verts[np.unique((verts @ dirs).argmax(axis=0))]
            faces = ConvexHull(v).simplices
            u.update(kind="hull", vertices=v.round(6).tolist(), faces=faces.reshape(-1).tolist())
        elif g.type[0] == mj.mjtGeom.mjGEOM_SPHERE:
            u.update(kind="sphere")
        else:
            assert g.type[0] == mj.mjtGeom.mjGEOM_CYLINDER
            u.update(kind="cylinder")
        z["shapes"].append(u)
    robot["links"][b.name] = z
(here / "body.json.gz").write_bytes(
    gzip.compress(json.dumps(robot, separators=(",", ":")).encode(), mtime=0)
)
shutil.copyfile(root / "g1/LICENSE", here / "G1-LICENSE.txt")
shutil.copyfile(root / "dex/LICENSE", here / "DEX3-LICENSE.txt")
print("G1", len(robot["links"]), d.qpos[2], sum(len(v["shapes"]) for v in robot["links"].values()))
