"""Menagerie models and inverse kinematics for vertical approaches."""

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import mujoco as mj
import numpy as np

ROOT = Path(__file__).absolute().parents[2]
MODELS = {
    "stretch": ("hello_robot_stretch_3", "stretch", "Hello Robot Stretch 3"),
    "panda": ("franka_emika_panda", "panda", "Franka Emika Panda"),
    "xarm": ("ufactory_xarm7", "xarm7", "UFACTORY xArm7"),
}
DECK = 0.714
TRAVEL = 0.866
MOUNT = {"panda": (-0.027, 0.713), "xarm": (-0.112, 0.694)}


def vec(v):
    return " ".join(f"{float(e):.10g}" for e in v)


def robot_xml(key, base=0.0):
    directory, name, _ = MODELS[key]
    src = ROOT / "downloads" / directory
    root = ET.parse(src / (name + ".xml")).getroot()
    compiler = root.find("compiler")
    compiler.attrib.pop("meshdir", None)
    compiler.set("assetdir", str(src / "assets"))
    for e in root.findall("keyframe"):
        root.remove(e)
    world = root.find("worldbody")
    link = world.find("body")
    if key == "stretch":
        link.set("pos", vec((base + 0.0215, 0, 0.0005)))
    else:
        y, z = MOUNT[key]
        link.set("pos", vec((0, y, z)))
        link.set("quat", "1 0 0 -1")
        # Virtual RGB sensors. Each wrist camera is fixed to the published hand link.
        wrist, sign = ("hand", 1) if key == "panda" else ("xarm_gripper_base_link", -1)
        ET.SubElement(
            root.find(f".//body[@name='{wrist}']"),
            "camera",
            name="tool_rgb",
            pos=vec(
                (
                    sign * (0.071 if key == "panda" else 0.081),
                    0,
                    0.051 if key == "panda" else 0.086,
                )
            ),
            xyaxes=vec((0, sign, 0, sign * 0.625, 0, 0.781)),
            fovy="78",
        )
        ET.SubElement(
            world,
            "camera",
            name="station_rgb",
            pos="0 -.573 1.778",
            xyaxes="-1 0 0 0 -1 -.072",
            fovy="33",
        )
        # Limit the tendon force at the gripper. Do not change object dynamics.
        grip = root.find("actuator")[-1]
        if key == "panda":
            grip.set("gainprm", f"{0.04 * 1400 / 255:.10f}")
            grip.set("biasprm", "0 -1400 -24")
            grip.set("forcerange", "-36 36")
        else:
            grip.set("forcerange", "-2.2 2.2")
            grip.set("biasprm", "0 -100 -3")
            for j in root.findall(".//body/joint"):
                if j.get("class") in ("spring_link", "driver", "follower"):
                    j.set("frictionloss", ".015")
        for side in ("left", "right"):
            finger = root.find(f".//body[@name='{side}_finger']")
            for node in finger.findall("geom"):
                cls = node.get("class", "")
                if "pad" in cls:
                    node.attrib.update(
                        friction="1.45 .003 .0005", condim="4", priority="2", solref=".006 1"
                    )
    root.find("option").attrib.update(
        cone="elliptic", impratio="10", timestep="0.002", integrator="implicitfast"
    )
    return root


@dataclass(frozen=True)
class Geometry:
    # Shoulder height, upper link offsets, lower link offsets, wrist radius, hand drop (m).
    height: float
    a1: float
    b1: float
    a2: float
    b2: float
    tool_x: float
    tool_z: float


ARMS = {
    "panda": Geometry(0.333, 0.0825, 0.316, 0.0825, 0.384, 0.088, 0.107 + 0.103),
    "xarm": Geometry(0.267, 0.0525, 0.293, 0.0775, 0.3425, 0.076, 0.097 + 0.154),
}


def solve(key, x, y, z):
    """Elbow-up solution on the two-link vertical plane with joints 3 and 5 straight.

    Return the seven targets in radians. Geometry is read from the published
    joint frames. The final yaw cancels shoulder rotation so the jaws stay
    parallel to world x. Joint limits are checked by the caller.
    """
    g = ARMS[key]
    base_y, base_z = MOUNT[key]
    forward = base_y - y
    radius = math.hypot(x, forward) - g.tool_x
    vertical = z + g.tool_z - base_z - g.height
    upper = math.hypot(g.a1, g.b1)
    lower = math.hypot(g.a2, g.b2)
    cosine = (radius**2 + vertical**2 - upper**2 - lower**2) / (2 * upper * lower)
    if not -1 < cosine < 1:
        raise ValueError(f"Unreachable wrist ({x:.3f}, {y:.3f}, {z:.3f})")
    bend = math.acos(cosine)
    theta = math.atan2(radius, vertical) - math.atan2(
        lower * math.sin(bend), upper + lower * cosine
    )
    yaw = math.atan2(x, forward)
    shoulder = theta - math.atan2(g.a1, g.b1)
    elbow = -math.atan2(g.a1, g.b1) - math.atan2(g.a2, g.b2) - bend
    if key == "xarm":
        elbow += math.pi
        return np.array([yaw, shoulder, 0.0, elbow, 0.0, elbow - shoulder, yaw])
    return np.array([yaw, shoulder, 0.0, elbow, 0.0, shoulder - elbow, yaw + math.pi / 4])


def pads(m, key):
    names = (
        ("rubber_tip_left", "rubber_tip_right")
        if key == "stretch"
        else ("left_finger", "right_finger")
    )
    return tuple(
        frozenset(
            i
            for i in range(m.ngeom)
            if m.geom_bodyid[i] == m.body(n).id
            and m.geom_contype[i]
            and m.geom_type[i] == mj.mjtGeom.mjGEOM_BOX
        )
        for n in names
    )
