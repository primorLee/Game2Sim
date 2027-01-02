"""Seven-axis vertical tool branch for the pinned Menagerie arm and parallel hand."""

import xml.etree.ElementTree as ET
from functools import lru_cache
from math import atan2, pi

import mujoco as mj
import numpy as np

from env.bootstrap import ROBOT_FILES
from env.r5 import bench_path

NAME = "Franka Emika Panda"
BASE = -0.11
FINGERS = ("left_finger", "right_finger")
PALM = "hand"
N = 7
TCP = (0.0, 0.0, 0.103)
PRESS_HEIGHT = 0.026
TURN_Y = 0.010
SLIDE_X = 0.419


@lru_cache(maxsize=1)
def source():
    base = bench_path() / "menagerie"
    path = "franka_emika_panda/panda.xml"
    root = ET.parse(base / path).getroot()
    for section in ("actuator", "keyframe", "option", "tendon", "equality"):
        for child in root.findall(section):
            root.remove(child)
    root.find("compiler").attrib.pop("meshdir")
    world = root.find("worldbody")
    world.find("body").set("pos", f"{BASE} 0 0")
    from env.scene import tag

    # The physical pads have multiple adjacent shapes. Keep each in contact.
    for body in world.iter("body"):
        if body.find("inertial") is not None:
            body.set("gravcomp", "1")
        for g in body.findall("geom"):
            cls = g.get("class", "")
            if "collision" in cls:
                g.set("rgba", "0 0 0 0")
                if body.get("name") in FINGERS:
                    g.attrib.update(condim="4", priority="1", friction="1.2 .004 .0001")
    hand = world.find('.//body[@name="hand"]')
    tag(
        hand,
        "camera",
        name="wrist",
        pos=(0.105, 0, 0.014),
        xyaxes=(0, -1, 0, -0.68, 0, -0.73),
        fovy=72,
    )
    actuators = tag(root, "actuator")
    # Simulation-only actuator tuning. Equal commands to independent jaws.
    forces = (87, 87, 87, 87, 12, 12, 12)
    for i, joint in enumerate(world.iter("joint")):
        finger = i >= 7
        force = 4.0 if finger else forces[i]
        joint.set("armature", ".002" if finger else ".10")
        tag(
            actuators,
            "position",
            name=f"servo{i + 1}",
            joint=joint.get("name"),
            kp=2000 if finger else 5200,
            kv=40 if finger else 149,
            forcerange=(-force, force),
            forcelimited="true",
        )
    files = {
        p.split("/")[-1]: (base / p).read_bytes()
        for p in ROBOT_FILES
        if "/assets/" in p
    }
    return ET.tostring(root), files


def robot():
    xml, files = source()
    return ET.fromstring(xml), dict(files)


@lru_cache(maxsize=1)
def chain():
    xml, files = source()
    m = mj.MjModel.from_xml_string(xml.decode(), files)
    return m, mj.MjData(m)


@lru_cache(maxsize=512)
def ik(x, y, z):
    """Iterate shoulder/elbow in the radial plane. Lock vertical pitch and jaw yaw."""
    m, d = chain()
    yaw = atan2(y, x - BASE)
    q = np.array([yaw, 0.25, 0.0, -2.15, 0.0, 0.0, yaw + (pi / 4)])
    b = d.body("hand")
    J = np.zeros((3, m.nv))
    for _ in range(20):
        q[5] = q[1] - q[3]
        d.qpos[:7] = q
        mj.mj_kinematics(m, d)
        mj.mj_comPos(m, d)
        tcp = b.xpos + b.xmat.reshape(3, 3) @ TCP
        error = np.array([x, y, z]) - tcp
        if np.linalg.norm(error) < 1e-8:
            if np.max(np.abs(b.xmat.reshape(3, 3) - np.diag([1, -1, -1]))) > 1e-5:
                raise ValueError("Unexpected hand rotation")
            if np.any(q < m.jnt_range[:7, 0]) or np.any(q > m.jnt_range[:7, 1]):
                raise ValueError(("Target beyond joint range", x, y, z, q))
            return q
        mj.mj_jac(m, d, J, None, tcp, b.id)
        pitch = np.array([1, -1])
        columns = J[:, [1, 3]] + J[:, 5, None] * pitch
        q[[1, 3]] += np.linalg.lstsq(columns, error, rcond=None)[0].clip(-0.45, 0.45)
    raise ValueError(("Outside vertical workspace", x, y, z, q))
