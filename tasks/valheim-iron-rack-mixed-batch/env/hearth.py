"""Contact-driven Stretch 3 pick, transport and release at a five-bay hearth."""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import numpy as np

from .layout import HALF, START, layout

TASK = Path(__file__).resolve().parents[1]
STRETCH = TASK / "downloads" / "hello_robot_stretch_3"
OUT = TASK / "preview"
GRILL = 0.768
BOARD = 0.714
TRAY = 0.711


def vec(values):
    return " ".join(map(str, values))


def scene(seed=0):
    cfg = layout(seed)
    dx = cfg["tray"]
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
    for side in (1, -1):
        solid(f"table{side}", (side * 0.765, -0.66, 0.653), (0.68, 0.64, 0.062), wood)
        for x in (0.49, 1.04):
            for y in (-0.405, -0.915):
                solid(
                    f"leg{side}_{x}_{y}",
                    (side * x, y, 0.311),
                    (0.075, 0.075, 0.622),
                    wood,
                )
        solid(
            f"pillar{side}", (side * 0.402, -0.765, 0.887), (0.034, 0.034, 0.484), iron
        )
    solid("board", (0.75, -0.607, BOARD - 0.015), (0.552, 0.377, 0.03), wood)
    solid(
        "tray",
        (-0.75 + dx, -0.59, (TRAY + 0.684) / 2),
        (0.53, 0.369, TRAY - 0.684),
        iron,
    )
    solid("hearth", (0, -0.634, 0.549), (0.84, 0.588, 0.159), ".3 .29 .265")
    for i in range(-2, 3):
        for j in range(-2, 3):
            solid(
                f"grate_{i}_{j}",
                (i * 0.15 + j * 0.024, -0.55, GRILL - 0.006),
                (0.012, 0.29, 0.012),
                iron,
            )
    for i, y in enumerate((-0.406, -0.694)):
        solid(f"frame{i}", (0, y, GRILL - 0.019), (0.823, 0.025, 0.028), iron)
    for side in (-1, 1):
        for y in (-0.39, -0.75):
            solid(
                f"foot_{side}_{y}",
                (side * 0.402, y, 0.677),
                (0.031, 0.041, 0.107),
                iron,
            )
        solid(
            f"side_rail_{side}",
            (side * 0.402, -0.559, 0.724),
            (0.023, 0.426, 0.033),
            iron,
        )
    for x in (-1.009, -0.491):
        solid(f"tray_end_{x}", (x + dx, -0.59, 0.713), (0.012, 0.36, 0.023), iron)
    for y in (-0.41, -0.77):
        solid(f"tray_lip_{y}", (-0.75 + dx, y, 0.713), (0.51, 0.009, 0.023), iron)
    for i in range(6):
        solid(
            f"divider_{i}", ((i - 2.5) * 0.15, -0.55, 0.751), (0.009, 0.295, 0.03), iron
        )
    solid("backstop", (0, -0.914, 0.913), (0.838, 0.158, 0.798), ".3 .29 .265")
    solid("backrail", (0, -0.766, 1.08), (0.82, 0.022, 0.022), iron)
    for name, x, y in cfg["raw"]:
        body = ET.SubElement(
            world, "body", name=name, pos=vec((x, y, BOARD + HALF[2] + 0.0004))
        )
        ET.SubElement(body, "freejoint")
        ET.SubElement(
            body,
            "geom",
            name=name,
            type="box",
            size=vec(HALF),
            mass=".135",
            friction="1.2 .004 .001",
            rgba=".61 .12 .08 1",
            solref=".006 1",
        )
    return mj.MjModel.from_xml_string(ET.tostring(xml, encoding="unicode"))


class Trial:
    def __init__(self, seed):
        self.camera = None
        self.m = scene(seed)
        self.d = mj.MjData(self.m)
        self.hold_x = START[0]
        self.tips = [
            i
            for i in range(self.m.ngeom)
            if self.m.body(self.m.geom_bodyid[i]).name.startswith("rubber_tip")
            and self.m.geom_contype[i]
        ]
        self.d.joint("joint_lift").qpos[0] = 1.03
        self.d.joint("joint_wrist_pitch").qpos[0] = -1.55
        self.d.joint("joint_head_pan").qpos[0] = -1.72
        self.d.joint("joint_head_tilt").qpos[0] = -0.72
        for i in range(4):
            self.d.joint(f"joint_arm_l{i}").qpos[0] = 0.09
        for side in ("left", "right"):
            self.d.joint(f"joint_gripper_finger_{side}_open").qpos[0] = 0.23
        self.d.joint("joint_gripper_slide").qpos[0] = 0.023
        self.d.ctrl[:] = [0, 0, 1.03, 0.36, 0, -1.57, 0, 0.023, -1.72, -0.72]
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
            drive = np.clip(130 * err, -5.65, 5.65)
            steer = np.clip(70 * yaw, -0.6, 0.6)
            d.ctrl[:2] = np.clip(
                [drive + steer, drive - steer], *self.m.actuator_ctrlrange[:2].T
            )
            self.step(d.ctrl, label)
