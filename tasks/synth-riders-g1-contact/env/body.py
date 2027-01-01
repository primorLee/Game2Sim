"""Floating G1 with torque-limited joint servos. No base command or weld."""

import xml.etree.ElementTree as ET
import mujoco as mj
import numpy as np

from env.fetch import MODEL

SIDES = ("left", "right")
LIMIT = [88, 88, 88, 139, 50, 50] * 2 + [88, 50, 50] + [25, 25, 25, 25, 25, 5, 5] * 2
KP = np.array(
    [600, 480, 220, 650, 720, 300] * 2
    + [400] * 3
    + [100] * 4
    + [18] * 3
    + [100] * 4
    + [18] * 3
)
KD = np.array(
    [25, 20, 9, 16, 12, 7] * 2
    + [18] * 3
    + [6, 5, 4, 3]
    + [0.8] * 3
    + [6, 5, 4, 3]
    + [0.8] * 3
)
REST = np.array(
    [-0.13, 0, 0, 0.26, -0.13, 0] * 2
    + [0, 0, 0]
    + [0, 0.31, 0, 0, 0, 0, 0]
    + [0, -0.31, 0, 0, 0, 0, 0]
)


def robot_xml():
    xml = ET.parse(MODEL).getroot()
    xml.find("compiler").set("meshdir", str(MODEL.parent / "assets"))
    world = xml.find("worldbody")
    ET.SubElement(
        world, "geom", name="floor", type="plane", size="0 0 0.05", rgba=".23 .28 .34 1"
    )
    act = ET.SubElement(xml, "actuator")
    for joint, torque in zip(world.iter("joint"), LIMIT):
        ET.SubElement(
            act, "motor", joint=joint.get("name"), ctrlrange=f"{-torque} {torque}"
        )
    return xml


def reset(xml, dt=0.001):
    m = mj.MjModel.from_xml_string(ET.tostring(xml, encoding="unicode"))
    m.opt.timestep = dt
    m.dof_armature[6:35] = 0.015
    d = mj.MjData(m)
    d.qpos[7:36] = REST
    mj.mj_forward(m, d)
    feet = [m.body(s + "_ankle_roll_link").id for s in SIDES]
    sole = np.isin(m.geom_bodyid, feet) & (m.geom_type == mj.mjtGeom.mjGEOM_CAPSULE)
    d.qpos[2] -= (d.geom_xpos[sole, 2] - m.geom_size[sole, 0]).min()
    mj.mj_forward(m, d)
    return m, d


def step(m, d, target):
    d.ctrl[:] = KP * (target - d.qpos[7:36]) - KD * d.qvel[6:35]
    mj.mj_step(m, d)


def pose(action):
    q = REST.copy()
    if action == "duck":
        q[:12] = [-0.56, 0, 0, 1.12, -0.56, 0] * 2
    elif action in ("left", "right", "both", "center_left", "center_right"):
        for side, i, sign in (("left", 15, 1), ("right", 22, -1)):
            if action in (side, "both"):
                q[i : i + 4] = [-0.80, 0.38 * sign, 0, 0.5]
            elif action == "center_" + side:
                q[i : i + 4] = [-0.8, 0.06 * sign, -0.29 * sign, 0.5]
    elif action != "rest":
        raise ValueError(action)
    return q
