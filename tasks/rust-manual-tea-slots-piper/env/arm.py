"""AgileX PiPER with its original gripper and a vertical IK branch."""

import xml.etree.ElementTree as ET
from functools import lru_cache
from math import atan2

import mujoco as mj
import numpy as np

from env.bootstrap import ROBOT_FILES
from env.r5 import bench_path

NAME = "AgileX PiPER"
BASE = 0.008
RISER = 0.156
FINGERS = ("link7", "link8")
PALM = "link6"
N = 6
TCP = (0.0, 0.0, 0.124)
PRESS_HEIGHT = 0.029
TURN_Y = 0.011
SLIDE_X = 0.416


@lru_cache(maxsize=1)
def source():
    base = bench_path() / "menagerie"
    root = ET.parse(base / "agilex_piper/piper.xml").getroot()
    for section in ("actuator", "keyframe", "option", "equality"):
        root.remove(root.find(section))
    root.find("compiler").attrib.pop("meshdir")
    world = root.find("worldbody")
    world.find("body").set("pos", f"{BASE} 0 {RISER}")
    from env.scene import tag

    tag(
        world,
        "geom",
        type="cylinder",
        name="pedestal",
        pos=(BASE, 0, RISER / 2),
        size=(0.074, RISER / 2),
        rgba=(0.2, 0.245, 0.275, 1),
    )
    for body in world.iter("body"):
        for g in body.findall("geom"):
            if g.get("class") == "collision":
                g.set("rgba", "0 0 0 0")
                if body.get("name") in FINGERS:
                    g.attrib.update(condim="4", priority="1", friction="1.2 .004 .0001")
    hand = world.find('.//body[@name="link6"]')
    tag(
        hand,
        "camera",
        name="wrist",
        pos=(-0.116, 0, 0.036),
        xyaxes=(0, 1, 0, 0.61, 0, -0.79),
        fovy=72,
    )
    actuators = tag(root, "actuator")
    # Reparameterise the right slide as positive opening, preserving both end stops.
    world.find('.//joint[@name="joint8"]').attrib.update(axis="0 0 -1", range="0 .035")
    for i, joint in enumerate(world.iter("joint")):
        finger = i >= 6
        force = (18, 18, 18, 6, 6, 6, 4, 4)[i]
        joint.set("armature", ".002" if finger else ".02")
        tag(
            actuators,
            "position",
            name=f"servo{i + 1}",
            joint=joint.get("name"),
            kp=2000 if finger else 2200,
            kv=40 if finger else 85,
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
    """Solve for the actual TCP and rotation, including the lateral wrist offset."""
    m, d = chain()
    yaw = atan2(y, x - BASE)
    q = np.array([yaw, 1.9, -0.96, 0.0, 0.72, yaw])
    b = d.body(PALM)
    J = np.zeros((6, m.nv))
    for _ in range(20):
        d.qpos[:N] = q
        mj.mj_kinematics(m, d)
        mj.mj_comPos(m, d)
        mat = b.xmat.reshape(3, 3)
        tcp = b.xpos + mat @ TCP
        orient = np.cross(mat.T, np.diag([-1.0, 1.0, -1.0])).sum(axis=0) * 0.5
        error = np.r_[np.array([x, y, z]) - tcp, orient]
        if np.linalg.norm(error) < 1e-8:
            if np.any(q < m.jnt_range[:N, 0]) or np.any(q > m.jnt_range[:N, 1]):
                raise ValueError(("Target beyond joint range", x, y, z, q))
            return q
        mj.mj_jac(m, d, J[:3], J[3:], tcp, b.id)
        q += np.linalg.solve(J[:, :N], error).clip(-0.45, 0.45)
    raise ValueError(("Outside vertical workspace", x, y, z, q))
