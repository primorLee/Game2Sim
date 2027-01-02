"""Fixed KUKA LBR iiwa 14, Cartesian skills and a bounded joint servo. SI units throughout."""

import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import numpy as np

ASSETS = Path(__file__).resolve().parent / "iiwa14"
HOME = np.array([0.0, 0.5, 0.0, -1.7, 0.0, 0.94, 1.571])
DOWN = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, -1.0]])
OPEN = 230
DT = 0.002


def vec(v):
    return " ".join(f"{x:.9g}" for x in v)


def robot_xml(visual=False):
    root = ET.parse(ASSETS / "iiwa14.xml").getroot()
    root.find("compiler").set("meshdir", str(ASSETS))
    root.find("option").attrib.update(cone="elliptic", impratio="10", timestep=str(DT))
    if not visual:
        for body in root.iter("body"):
            for g in body.findall("geom"):
                if g.get("class") in ("visual", "link_visual"):
                    body.remove(g)
        used = {g.get("mesh") for g in root.iter("geom")}
        assets = root.find("asset")
        for mesh in assets.findall("mesh"):
            if mesh.get("name", Path(mesh.get("file")).stem) not in used:
                assets.remove(mesh)
    hand = root.find('.//body[@name="hand"]')
    ET.SubElement(hand, "site", name="tcp", pos="0 0 0.1029", size=".002", rgba="0 0 0 0")
    ET.SubElement(
        hand, "camera", name="wrist", pos=".069 0 .036", xyaxes="0 1 0 .70 0 .72", fovy="88"
    )
    base = root.find("worldbody/body")
    base.set("pos", "0 0 .36")
    ET.SubElement(
        base, "geom", type="cylinder", size=".108 .18", pos="0 0 -.18", rgba=".21 .25 .3 1"
    )
    for z in (-0.35, -0.02):
        ET.SubElement(
            base, "geom", type="cylinder", size=".125 .009", pos=f"0 0 {z}", rgba=".65 .67 .7 1"
        )
    return root


def box(parent, name, pos, size, mass=0, color=(0.4, 0.4, 0.4)):
    attrs = dict(
        name=name,
        type="box",
        size=vec(size),
        pos=vec(pos),
        friction="1.3 0.005 0.0001",
        solref=".006 1",
        rgba=vec((*color, 1)),
    )
    if mass:
        attrs["mass"] = str(mass)
    return ET.SubElement(parent, "geom", **attrs)


def button(world, xy):
    b = ET.SubElement(world, "body", name="button", pos=vec([*xy, 0.037]))
    ET.SubElement(
        b,
        "joint",
        name="plunger",
        type="slide",
        axis="0 0 -1",
        range="0 .010",
        stiffness="320",
        damping="3",
    )
    box(b, "switchcap", [0, 0, 0], [0.035, 0.035, 0.01], 0.02, (0.79, 0.19, 0.035))


class Arm:
    def __init__(self, model, start):
        self.m = model
        self.d = mj.MjData(model)
        self.ik = mj.MjData(model)
        self.target = self.solve([*start, 0.178])
        self.fingers = OPEN
        self.d.qpos[:7] = self.target
        self.d.qpos[7:9] = 0.036
        mj.mj_forward(model, self.d)

    def solve(self, position):
        """Damped least squares at a fixed top-down orientation. Never moves the live arm."""
        m, d = self.m, self.ik
        q = HOME.copy()
        d.qpos[7:9] = 0.036
        jac = np.zeros((6, m.nv))
        for _ in range(100):
            d.qpos[:7] = q
            # Site poses require the position stage.
            mj.mj_fwdPosition(m, d)
            tcp = d.site("tcp")
            rot = DOWN @ tcp.xmat.reshape(3, 3).T
            delta = np.r_[
                np.array(position) - tcp.xpos,
                0.5
                * np.array([rot[2, 1] - rot[1, 2], rot[0, 2] - rot[2, 0], rot[1, 0] - rot[0, 1]]),
            ]
            if np.linalg.norm(delta) < 1e-6 and np.trace(rot) > 2.99999:
                return q
            mj.mj_jacSite(m, d, jac[:3], jac[3:], tcp.id)
            j = jac[:, :7]
            dq = j.T @ np.linalg.solve(j @ j.T + np.eye(6) * 0.0002, delta)
            q = np.clip(
                q + dq / max(1.0, np.max(np.abs(dq)) / 0.15),
                m.jnt_range[:7, 0] + 0.02,
                m.jnt_range[:7, 1] - 0.02,
            )
        raise ValueError(f"Pose outside top-down workspace: {position}")

    def move(self, position, seconds, action, grip=None):
        if self.game.over:
            return
        q0 = self.target.copy()
        if position is not None:
            self.target = self.solve(position)
        if grip is not None:
            self.fingers = grip
        n = max(1, int(max(seconds, np.max(abs(self.target - q0)) * 1.32) / DT))
        for t in range(n):
            if self.game.over:
                break
            f = (t + 1) / n
            self.step(q0 + f * f * (3 - 2 * f) * (self.target - q0), self.fingers, action)

    def step(self, q, grip, action):
        d, m = self.d, self.m
        d.ctrl[:7] = q + d.qfrc_bias[:7] / m.actuator_gainprm[:7, 0]
        d.ctrl[7] = grip
        mj.mj_step(m, d)
        self.after_step(action)

    def wait(self, seconds):
        self.move(None, seconds, "wait")

    def pick(self, xy, height=0.045):
        self.move([*xy, 0.178], 0.4, "approach", OPEN)
        self.move([*xy, height], 0.85, "lower")
        self.wait(0.35)
        self.move(None, 0.55, "grasp", 0)
        self.move([*xy, 0.178], 1.0, "lift")

    def place(self, xy, height=0.047, seconds=1.05, release=True):
        self.move([*xy, 0.178], seconds, "carry")
        self.move([*xy, height + 0.027], 0.75, "lower")
        self.move([*xy, height], 0.60, "place")
        self.wait(0.4)
        if release:
            if abs(self.d.site("tcp").xpos[2] - height) > 0.008:
                self.game.finish("release blocked above target")
                return
            self.move(None, 0.45, "release", OPEN)
            self.move([*xy, 0.178], 0.9, "retract")

    def press(self, xy):
        self.move([*xy, 0.178], 1.6, "approach", 0)
        self.move([*xy, 0.065], 0.85, "lower")
        self.move([*xy, 0.047], 0.45, "press")
        self.wait(0.35)
        self.move([*xy, 0.178], 0.9, "retract")
        self.move(None, 0.5, "open", OPEN)
