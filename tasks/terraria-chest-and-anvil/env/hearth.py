"""MuJoCo model and joint-space controller for the forge and workbench."""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import numpy as np

from .layout import HALF, ITEMS, MASS, TOP, layout, park

TASK = Path(__file__).resolve().parents[1]
STRETCH = TASK / "downloads" / "hello_robot_stretch_3"
OUT = TASK / "preview"


def vec(values):
    return " ".join(map(str, values))


def scene(seed=0):
    cfg = layout(seed)
    xml = ET.parse(STRETCH / "stretch.xml").getroot()
    xml.find("compiler").set("assetdir", str(STRETCH / "assets"))
    world = xml.find("worldbody")
    world.find("body").set("pos", vec((cfg["base"], 0, 0.0005)))

    def solid(name, pos, sizes, color):
        ET.SubElement(
            world,
            "geom",
            type="box",
            name=name,
            size=vec(np.array(sizes) / 2),
            pos=vec(pos),
            rgba=color + " 1",
            friction="1.0 .005 .001",
        )

    solid("floor", (0, 0, -0.05), (8, 8, 0.1), ".24 .22 .21")
    wood = ".33 .17 .08"
    iron = ".11 .10 .09"
    solid("bench", (0, -0.673, 0.639), (2.38, 0.66, 0.09), wood)
    for x in (-1.04, 1.04):
        for y in (-0.425, -0.91):
            solid(f"leg{x}_{y}", (x, y, 0.297), (0.12, 0.12, 0.594), wood)
    solid("board", (0.62, -0.56, 0.699), (0.758, 0.352, 0.03), ".04 .08 .08")
    solid("tray", (-0.052 + cfg["desk"], -0.56, 0.699), (0.459, 0.352, 0.03), iron)
    solid("furnace", (0, -0.927, 1.048), (0.735, 0.251, 0.728), ".23 .12 .07")
    solid(
        "output",
        (-0.545 + cfg["output"], -0.56, 0.699),
        (0.476, 0.352, 0.03),
        ".082 .11 .18",
    )
    for name in ITEMS:
        active = name in cfg["initial"]
        pos = (
            (*cfg["initial"][name], TOP + HALF[name][2] + 0.00035)
            if active
            else park(name)
        )
        body = ET.SubElement(
            world, "body", name=name, pos=vec(pos), gravcomp="0" if active else "1"
        )
        ET.SubElement(body, "freejoint", name=name + "_joint")

        def part(suffix, half, z, mass, *, body=body, name=name):
            ET.SubElement(
                body,
                "geom",
                name=name + suffix,
                type="box",
                size=vec(half),
                pos=vec((0.0, 0.0, z)),
                mass=str(mass),
                friction="1.2 .004 .001",
                rgba=".17 .25 .43 1" if name.startswith("Pb") else ".68 .65 .57 1",
                solref=".006 1",
            )

        if name == "anvil":
            part("_foot", (0.039, 0.051, 0.009), -0.032, 0.105)
            part("_web", (0.026, 0.033, 0.020), -0.003, 0.088)
            part("_face", (0.036, 0.055, 0.012), 0.029, MASS[name] - 0.193)
        else:
            part("", HALF[name], 0.0, MASS[name])
    return mj.MjModel.from_xml_string(ET.tostring(xml, encoding="unicode"))


class Trial:
    def __init__(self, seed):
        self.camera = None
        self.m = scene(seed)
        self.d = mj.MjData(self.m)
        self.hold_x = layout(seed)["base"] - 0.0215
        self.frames = []
        self.labels = {}
        self.tips = [
            i
            for i in range(self.m.ngeom)
            if self.m.body(self.m.geom_bodyid[i]).name.startswith("rubber_tip")
            and self.m.geom_contype[i]
        ]
        self.d.joint("joint_lift").qpos[0] = 0.52
        self.d.joint("joint_wrist_pitch").qpos[0] = -1.55
        self.d.joint("joint_head_pan").qpos[0] = -1.62
        self.d.joint("joint_head_tilt").qpos[0] = -0.862
        for i in range(4):
            self.d.joint(f"joint_arm_l{i}").qpos[0] = 0.01675
        for side in ("left", "right"):
            self.d.joint(f"joint_gripper_finger_{side}_open").qpos[0] = 0.23
        self.d.joint("joint_gripper_slide").qpos[0] = 0.023
        self.d.ctrl[:] = [0, 0, 0.52, 0.067, 0, -1.57, 0, 0.023, -1.62, -0.862]
        mj.mj_forward(self.m, self.d)

    def close(self):
        if self.camera is not None:
            self.camera.close()
            self.camera = None

    def tips_center(self):
        return self.d.geom_xpos[self.tips].mean(axis=0)

    def move(
        self,
        label,
        seconds,
        *,
        x=None,
        y=None,
        height=None,
        grip=None,
        pan=None,
        tilt=None,
    ):
        d = self.d
        if x is None:
            x = self.hold_x
        self.hold_x = x
        start = d.ctrl.copy()
        target = start.copy()
        if height is not None:
            target[2] = height
        if y is not None:
            target[3] = -y - 0.121
        if grip is not None:
            target[7] = grip
        if pan is not None:
            target[8] = pan
        if tilt is not None:
            target[9] = tilt
        steps = round(seconds / (5 * self.m.opt.timestep))
        for i in range(steps):
            t = (i + 1) / steps
            d.ctrl[:] = start + (target - start) * (
                0.5 - 0.5 * math.cos(math.pi * min(1, t * 1.6))
            )
            err = x - self.tips_center()[0]
            yaw = d.body("base_link").xmat[3]
            drive = np.clip(130 * err, -5.83, 5.83)
            steer = np.clip(70 * yaw, -0.6, 0.6)
            d.ctrl[:2] = np.clip(
                [drive + steer, drive - steer], *self.m.actuator_ctrlrange[:2].T
            )
            self.step(d.ctrl, label)
