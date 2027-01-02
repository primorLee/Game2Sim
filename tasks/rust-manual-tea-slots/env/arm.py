"""Construct an original rigid-body test fixture around a published R5a URDF."""

import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import mujoco as mj

from env.r5 import bench_path, kin
from env.r5 import ik as ik

NAME = "ARX R5a"
N = 6
BASE = 0.0
FINGERS = ("link7", "link8")
PALM = "link6"
TCP = (0.14, 0, 0)
PRESS_HEIGHT = 0.034
TURN_Y = 0.016
SLIDE_X = 0.422


@lru_cache(maxsize=1)
def converted():
    p = bench_path() / "assets/r5/R5a"
    urdf = ET.parse(p / "urdf/R5a.urdf")
    for node in urdf.iter("mesh"):
        node.set("filename", Path(node.get("filename")).name)
    assets = {f.name: f.read_bytes() for f in (p / "meshes").glob("*.STL")}
    original = mj.MjModel.from_xml_string(
        ET.tostring(urdf.getroot(), encoding="unicode"), assets
    )
    with TemporaryDirectory() as tmp:
        file = Path(tmp) / "robot.xml"
        mj.mj_saveLastXML(str(file), original)
        return file.read_bytes(), assets


def robot():
    from env.scene import box, tag

    raw, assets = converted()
    root = ET.fromstring(raw)
    world = root.find("worldbody")
    # Isolate the fixed base from link1 at their permanently overlapping rotary mount only.
    world.find("geom").set("contype", "2")
    world.find("geom").set("conaffinity", "2")
    for g in world.iter("geom"):
        if g.get("mesh") not in ("base_link", "link1"):
            g.set("conaffinity", "3")
    actuators = tag(root, "actuator")
    limits = {v.joint: v for v in kin().profile.operating_limits}
    for i in range(1, 9):
        name = "joint" + str(i)
        joint = world.find('.//joint[@name="' + name + '"]')
        bound = limits[name]
        joint.set("range", f"{bound.lower} {bound.upper}")
        joint.set("armature", ".008" if i <= 6 else ".002")
        force = bound.effort if i <= 6 else 4.0
        joint.set("actuatorfrcrange", f"{-force} {force}")
        body = world.find('.//body[@name="link' + str(i) + '"]')
        if i <= 6:
            body.set("gravcomp", "1")
        tag(
            actuators,
            "position",
            name="servo" + str(i),
            joint=name,
            kp=1500 if i <= 6 else 2000,
            kv=80 if i <= 6 else 40,
            forcerange=(-force, force),
            forcelimited="true",
        )
        if i < 7:
            continue
        # The full STL's convex hull includes the opposing gear rack inside the palm.
        # Preserve the visible mesh and use separate colliders for the mount, shank and pad.
        geom = body.find("geom")
        geom.set("contype", "0")
        geom.set("conaffinity", "0")
        sign = 1 if i == 7 else -1
        for kind, p, sz in [
            ("mount", (-0.004, -0.002 * sign, 0), (0.005, 0.013, 0.028)),
            ("shank", (0.024, -0.010 * sign, 0), (0.023, 0.005, 0.011)),
            ("neck", (0.048, -0.018 * sign, 0), (0.009, 0.004, 0.009)),
            ("pad", (0.0635, -0.023398 * sign, 0), (0.0075, 0.0015, 0.006)),
        ]:
            box(
                body,
                kind + str(i),
                p,
                sz,
                (0.05, 0.07, 0.08),
                group=3,
                conaffinity=3,
                friction=(1.2, 0.004, 0.0001),
                condim=4,
                priority=1,
            )

    tag(
        world.find('.//body[@name="link6"]'),
        "camera",
        name="wrist",
        pos=(0.05, 0, 0.106),
        xyaxes=(0, 1, 0, -0.735, 0, -0.679),
        fovy=72,
    )
    return root, dict(assets)
