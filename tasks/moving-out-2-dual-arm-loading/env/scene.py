"""Two fixed Pandas and five independent free bodies. All distances in m."""

import xml.etree.ElementTree as ET
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

import mujoco as mj
import numpy as np

from .layout import DT, GATE, ITEMS, WALL_H

SIDES = ["L", "R"]
A = np.array


def fmt(x):
    return " ".join(f"{v:.10g}" for v in x)


def box(parent, name, pos, half, color, mass=None, prop=False):
    b = ET.SubElement(
        parent,
        "geom",
        type="box",
        name=name,
        pos=fmt(pos),
        size=fmt(half),
        rgba=fmt((*color, 1)),
    )
    if mass is not None:
        b.set("mass", str(mass))
    if prop:
        b.attrib.update(contype="0", conaffinity="0", group="2", mass="0")
    return b


@lru_cache(maxsize=8)
def scene(mass=0.33, half=0.243):
    assets = Path(__file__).resolve().parents[1] / "downloads" / "franka_emika_panda"
    root = ET.parse(assets / "panda.xml").getroot()
    root.find("compiler").set("meshdir", str(assets / "assets"))
    root.remove(root.find("keyframe"))
    root.find("option").attrib.update(
        timestep=str(DT),
        cone="elliptic",
        impratio="10",
        iterations="60",
        tolerance="1e-10",
    )
    root.set("model", "Shared loading bay")
    ET.SubElement(root, "statistic", extent="1.9", center="0 0 0.22")
    vis = ET.SubElement(root, "visual")
    ET.SubElement(vis, "global", offwidth="1280", offheight="960")
    ET.SubElement(vis, "quality", offsamples="2", shadowsize="2048")
    ET.SubElement(
        vis,
        "headlight",
        ambient=".34 .34 .35",
        diffuse=".49 .49 .49",
        specular=".12 .12 .12",
    )
    world = root.find("worldbody")
    for l in list(world.findall("light")):
        world.remove(l)
    ET.SubElement(
        world,
        "light",
        pos="-.45 -.75 2.2",
        dir=".25 .45 -1",
        type="directional",
        diffuse=".54 .52 .49",
        specular=".13 .13 .13",
        castshadow="true",
    )
    ET.SubElement(
        world,
        "light",
        pos=".6 1 1.5",
        dir="-.3 -.7 -1",
        type="directional",
        diffuse=".23 .26 .32",
        castshadow="false",
    )
    for tag in ["worldbody", "tendon", "equality", "actuator", "contact"]:
        group = root.find(tag)
        base = [e for e in group if tag != "worldbody" or e.tag == "body"]
        for old in base:
            group.remove(old)
        for side in SIDES:
            for old in base:
                new = deepcopy(old)
                for el in new.iter():
                    for key in (
                        "name",
                        "joint",
                        "joint1",
                        "joint2",
                        "body1",
                        "body2",
                        "tendon",
                        "target",
                    ):
                        if key in el.attrib:
                            el.set(key, side + el.get(key))
                    if el.tag == "geom" and "fingertip_pad" in el.get("class", ""):
                        el.attrib.update(
                            priority="1", solref=".004 1", friction="1.35 .005 .0001"
                        )
                    if el.tag == "general" and "tendon" in el.attrib:
                        # Tendon length = mean of two finger slides. Up to 32 N per finger.
                        el.attrib.update(
                            ctrlrange="0 .04",
                            gainprm="1350 0 0",
                            biasprm="0 -1350 -32",
                            forcerange="-64 64",
                        )
                if tag == "worldbody":
                    new.set("pos", "-.69 0 0" if side == "L" else ".69 0 0")
                    if side == "R":
                        new.set("quat", "0 0 0 1")
                group.append(new)
    box(world, "deck", [0, 0, -0.030], [0.875, 0.42, 0.030], [0.73, 0.773, 0.81])
    box(
        world,
        "under",
        [0, 0, -0.073],
        [0.864, 0.41, 0.013],
        [0.13, 0.20, 0.29],
        prop=True,
    )
    box(world, "ground", [0, 0, -0.48], [5, 5, 0.03], [0.125, 0.17, 0.235], prop=True)
    # Painted bay markings have no physical mass or collision.
    box(
        world,
        "dropzone",
        [0, 0.20, 0.0001],
        [0.39, 0.14, 0.0001],
        [0.49, 0.75, 0.695],
        prop=True,
    )
    for side in [-1, 1]:
        box(
            world,
            f"edge{side}",
            [side * 0.39, 0.20, 0.0003],
            [0.0025, 0.14, 0.0001],
            [0.06, 0.36, 0.33],
            prop=True,
        )
        box(
            world,
            f"rim{side}",
            [0, 0.20 + side * 0.14, 0.0003],
            [0.3925, 0.002, 0.0001],
            [0.06, 0.36, 0.33],
            prop=True,
        )
        mid = (GATE + 0.485) / 2
        box(
            world,
            f"wall{side}",
            [side * mid, 0, WALL_H / 2],
            [(0.485 - GATE) / 2, 0.012, WALL_H / 2],
            [0.105, 0.19, 0.29],
        )
        box(
            world,
            f"cap{side}",
            [side * mid, 0, WALL_H + 0.0001],
            [(0.485 - GATE) / 2, 0.012, 0.0001],
            [0.96, 0.67, 0.15],
            prop=True,
        )
        for i in range(10):
            box(
                world,
                f"tape{side}_{i}",
                [side * (0.10 + i * 0.04), 0, WALL_H + 0.0004],
                [0.009, 0.012, 0.0002],
                [0.115, 0.18, 0.255],
                prop=True,
            )
    for name in ITEMS:
        body = ET.SubElement(world, "body", name=name, pos="0 0 .1")
        ET.SubElement(body, "freejoint", name=name)
        if name == "bar":
            box(
                body,
                "rail",
                [0, 0, 0],
                [half, 0.033, 0.014],
                [0.025, 0.46, 0.415],
                mass * 2 / 3,
            )
            for side in [-1, 1]:
                box(
                    body,
                    "handle" + str(side),
                    [side * 0.19, 0, 0.039],
                    [0.035, 0.021, 0.025],
                    [0.03, 0.62, 0.55],
                    mass / 6,
                )
                box(
                    body,
                    "stripe" + str(side),
                    [side * 0.120, 0, 0.0142],
                    [0.004, 0.033, 0.0001],
                    [0.74, 0.99, 0.78],
                    prop=True,
                )
        else:
            tint = [0.045, 0.33, 0.85] if name[0] == "L" else [0.97, 0.31, 0.055]
            box(body, name + "box", [0, 0, 0], [0.041, 0.023, 0.031], tint, 0.145)
            box(
                body,
                name + "band",
                [0, 0, 0.0311],
                [0.008, 0.0229, 0.0001],
                [0.99, 0.89, 0.64] if name.endswith("1") else [0.19, 0.23, 0.32],
                prop=True,
            )
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


def ik(m, idx, points):
    joint = slice(9 * idx, 9 * idx + 7)
    side = SIDES[idx]
    bid = m.body(side + "hand").id
    d = mj.MjData(m)
    q = d.qpos[joint]
    q[:] = [0, -0.30, 0, -2.20, 0, 1.90, 0.785398]
    R = np.diag([1.0, -1.0, -1.0] if idx == 0 else [-1.0, 1.0, -1.0])
    jac = np.zeros((6, m.nv))
    result = []
    for point in points:
        for it in range(90):
            mj.mj_kinematics(m, d)
            mj.mj_comPos(m, d)
            rot = np.empty(3)
            quat = np.empty(4)
            mj.mju_mat2Quat(quat, (R @ d.xmat[bid].reshape(3, 3).T).ravel())
            mj.mju_quat2Vel(rot, quat, 1.0)
            err = np.r_[point - d.xpos[bid], rot]
            if np.linalg.norm(err) < 1e-7:
                break
            mj.mj_jacBody(m, d, jac[:3], jac[3:], bid)
            J = jac[:, joint].copy()
            # Keep joint 3 at zero to avoid wrist flips near the outside picks.
            J[:, 2] = 0.0
            dq = J.T @ np.linalg.solve(J @ J.T + 1e-6 * np.eye(6), err)
            q[:] += dq * min(1, 0.20 / max(1e-8, np.max(abs(dq))))
        if (
            it == 89
            or np.any(q < m.jnt_range[joint, 0])
            or np.any(q > m.jnt_range[joint, 1])
        ):
            raise ValueError((idx, point, err, q))
        result.append(q.copy())
    return A(result)
