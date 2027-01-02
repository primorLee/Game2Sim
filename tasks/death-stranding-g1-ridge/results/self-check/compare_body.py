"""Independent link-frame and mesh check. Run from any carrier root with PYTHONPATH=."""

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import numpy as np

from env.look import View
from env.porter import MODEL, ROOT
from env.sim import Trip


def urdf(file, dir):
    x = ET.parse(file).getroot()
    for m in x.findall("mujoco"):
        x.remove(m)
    ET.SubElement(
        ET.SubElement(x, "mujoco"),
        "compiler",
        strippath="false",
        discardvisual="false",
        fusestatic="false",
        balanceinertia="true",
    )
    for link in x.iter("link"):
        for c in link.findall("collision"):
            link.remove(c)
        for m in link.iter("mesh"):
            path = m.get("filename")
            q = dir / (
                path.removeprefix("package://")
                if "package:" in path
                else Path(path).name
            )
            if not q.exists() and "rubber_hand" in str(q):
                q = dir.parent / "assets" / q.name
            m.set("filename", str(q))
    for j in x.findall("joint"):
        if j.get("type") == "floating":
            x.remove(j)
    return mj.MjModel.from_xml_string(ET.tostring(x, encoding="unicode"))


def reference(o6):
    if o6:
        return mj.MjModel.from_xml_path(str(o6))
    if MODEL == "gr1":
        return mj.MjModel.from_xml_path(str(ROOT / "gr1t2/mjcf/gr1t2.xml"))
    if MODEL == "g1":
        return urdf(ROOT / "g1.urdf", ROOT / "unitree")
    return urdf(ROOT / "genie_robot/model.urdf", ROOT)


def aligned(m, t):
    d = mj.MjData(m)
    for j in range(m.njnt):
        if m.jnt_type[j] != mj.mjtJoint.mjJNT_HINGE:
            continue
        n = m.joint(j).name
        if mj.mj_name2id(t.m, mj.mjtObj.mjOBJ_JOINT, n) >= 0:
            d.joint(n).qpos[:] = t.d.joint(n).qpos
        if MODEL == "g2":
            for i, q in enumerate((-0.84, 1.62, -0.78), 1):
                if n == f"idx0{i}_body_joint{i}":
                    d.joint(n).qpos[0] = q
    mj.mj_forward(m, d)
    anchor = "base_link" if MODEL != "g1" else "pelvis"
    shift = (
        t.d.body("pelvis" if MODEL == "gr1" else "origin").xpos - d.body(anchor).xpos
    )
    return d, shift


def studio(m, d, shift, task, o6, output):
    vertices = {}
    result = {}
    for i in range(m.ngeom):
        j = m.geom_dataid[i]
        if j < 0 or m.geom_type[i] != mj.mjtGeom.mjGEOM_MESH:
            continue
        name = m.mesh(j).name
        if task and "@" not in name:
            continue
        if o6 and (m.geom_contype[i] or m.geom_rgba[i, 3] < 0.01):
            continue
        a = m.mesh_vertadr[j]
        b = m.mesh_faceadr[j]
        p = (
            m.mesh_vert[a : a + m.mesh_vertnum[j]] @ d.geom_xmat[i].reshape(3, 3).T
            + d.geom_xpos[i]
            + shift
        )
        key = Path(name.split("@")[0]).stem
        vertices.setdefault(key, []).append((p, i))
        tag = f"0_{100 + i}"
        result["p" + tag] = p.astype("f")
        result["f" + tag] = m.mesh_face[b : b + m.mesh_facenum[j]].ravel()
        color = m.geom_rgba[i, :3]
        if (
            not task
            and MODEL == "g2"
            and m.body(m.geom_bodyid[i]).name.startswith(("arm_l_link", "arm_r_link"))
        ):
            color = np.full(3, 0.752941)
        result["c" + tag] = np.array([color**2.2], dtype="f")
        if MODEL == "gr1" and m.mesh_texcoordadr[j] >= 0:
            uv = m.mesh_texcoord[
                m.mesh_texcoordadr[j]
                + m.mesh_facetexcoord[b : b + m.mesh_facenum[j]].ravel()
            ].copy()
            uv[:, 1] = 1 - uv[:, 1]
            result["uv" + tag] = uv
            if "albedo" not in result:
                result["albedo"] = np.fromfile(
                    ROOT / "gr1t2/textures/base_color.png", dtype="u1"
                )
    # Include rigid wrist couplers and equivalent drive contacts on the task side.
    if task:
        from env.export import geometry

        batch = geometry(m, 35.115)
        offset = 0
        for part, faces in zip(batch.parts, batch.faces):
            idx = int(part[0, 3])
            faces = faces - offset
            offset += len(part)
            if not 0 <= idx < m.ngeom:
                continue
            if not (
                m.geom(idx).name.startswith("tire") or "_coupler" in m.geom(idx).name
            ):
                continue
            p = part[:, :3] @ d.geom_xmat[idx].reshape(3, 3).T + d.geom_xpos[idx]
            tag = f"0_{100 + idx}"
            result["p" + tag] = p.astype("f")
            result["c" + tag] = np.array([m.geom_rgba[idx, :3] ** 2.2], dtype="f")
            result["f" + tag] = faces
    result["p0_0"] = np.array(
        [[-8, -8, 0], [8, -8, 0], [8, 8, 0], [-8, 8, 0]], dtype="f"
    )
    result["c0_0"] = np.full((4, 3), 0.16, dtype="f")
    result["f0_0"] = np.array([0, 1, 2, 0, 2, 3], dtype="i")
    output.mkdir(exist_ok=True, parents=True)
    np.savez_compressed(output / "scene.npz", **result)
    return vertices


def run(output, o6):
    t = Trip(0, (), 0.002, None)
    view = View(0)
    view.update(t.d.qpos, t.game.damage)
    src = reference(o6)
    d, shift = aligned(src, t)
    original = studio(src, d, shift, False, o6, output / "reference")
    adapted = studio(view.model, view.data, 0, True, False, output / "carrier")
    poses = []
    for angle, el, dist, z in [
        (180, -5, 2.31, 0.82),
        (131, -8, 2.31, 0.82),
        (90, -5, 2.31, 0.82),
        (147, -8, 1.22, 1.21),
        (180, 0, 1.29, 1.18),
    ]:
        c = mj.MjvCamera()
        c.lookat[:] = (0.04, 0, z)
        c.azimuth = angle
        c.elevation = el
        c.distance = dist
        poses.append(view.renderer.pose(view.data, c)[[0, -2, -1]])
    for folder in ("reference", "carrier"):
        np.save(output / folder / "frames.npy", poses)
    if o6:
        return
    errors = {}
    common = original.keys() & adapted.keys()
    for k in sorted(common):
        # A mesh may be instanced on both arms. Match every instance by its
        # world centroid so a missing or misaligned left arm cannot be masked.
        remaining = adapted[k].copy()
        if len(original[k]) != len(remaining):
            raise ValueError(f"instance count changed for {k}")
        for p, i in original[k]:
            center = p.mean(axis=0)
            idx = min(
                range(len(remaining)),
                key=lambda j: np.linalg.norm(remaining[j][0].mean(axis=0) - center),
            )
            q, j = remaining.pop(idx)
            if not np.all(np.isfinite(q)) or q.shape != p.shape:
                raise ValueError(f"invalid vertices for {k}")
            errors[k, i] = float(np.linalg.norm(p - q, axis=1).max())
            if MODEL == "g1" and not np.allclose(
                src.geom_rgba[i], view.model.geom_rgba[j]
            ):
                raise ValueError(f"source color changed for {k}")
    print("shared mesh names", len(common))
    print("common meshes", len(errors), "max m", max(errors.values()))
    print("reference only", sorted(original.keys() - adapted.keys()))
    print("max error by mesh", sorted(errors.items(), key=lambda v: -v[1])[:5])
    if (
        len(common) != {"g1": 34, "gr1": 35, "g2": 32}[MODEL]
        or max(errors.values()) > 0.0001
    ):
        raise ValueError("unexpected source registration")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--o6", type=Path)
    args = p.parse_args()
    run(args.output, args.o6)
