"""Paired KUKA LBR iiwa 14 arms with Cartesian skills and bounded joint servos. SI units throughout."""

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
    root.find("option").attrib.update(cone="elliptic", impratio="35", timestep=str(DT))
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
    ET.SubElement(
        hand, "site", name="tcp", pos="0 0 0.1029", size=".002", rgba="0 0 0 0"
    )
    ET.SubElement(
        hand,
        "camera",
        name="wrist",
        pos=".069 0 .036",
        xyaxes="0 1 0 .70 0 .72",
        fovy="88",
    )
    base = root.find("worldbody/body")
    base.set("pos", "0 0 .36")
    ET.SubElement(
        base,
        "geom",
        type="cylinder",
        size=".108 .18",
        pos="0 0 -.18",
        rgba=".21 .25 .3 1",
    )
    for z in (-0.35, -0.02):
        ET.SubElement(
            base,
            "geom",
            type="cylinder",
            size=".125 .009",
            pos=f"0 0 {z}",
            rgba=".65 .67 .7 1",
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


class Pair:
    def __init__(self, model, start):
        from env.layout import BIN_X, GRIP

        self.m = model
        self.d = mj.MjData(model)
        self.ik = mj.MjData(model)
        self.rail = np.zeros(2)
        self.targets = np.zeros((2, 7))
        self.fingers = [OPEN, OPEN]
        for k, point in enumerate(
            ((start[0] - GRIP, start[1], 0.178), (BIN_X, self.sign * 0.037, 0.24))
        ):
            self.targets[k] = self.solve(k, point)
            self.d.qpos[10 * k + 1 : 10 * k + 8] = self.targets[k]
            self.d.qpos[10 * k + 8 : 10 * k + 10] = 0.036
        mj.mj_forward(model, self.d)

    def solve(self, side, position):
        sl = slice(10 * side + 1, 10 * side + 8)
        rot_goal = DOWN if not side else np.diag([-1.0, -1.0, 1.0]) @ DOWN
        m, d = self.m, self.ik
        q = HOME.copy()
        d.qpos[10 * side + 8 : 10 * side + 10] = 0.036
        jac = np.zeros((6, m.nv))
        for _ in range(100):
            d.qpos[sl] = q
            # Site poses require the position stage.
            mj.mj_fwdPosition(m, d)
            tcp = d.site("B_tcp" if side else "tcp")
            rot = rot_goal @ tcp.xmat.reshape(3, 3).T
            delta = np.r_[
                np.array(position) - tcp.xpos,
                0.5
                * np.array(
                    [
                        rot[2, 1] - rot[1, 2],
                        rot[0, 2] - rot[2, 0],
                        rot[1, 0] - rot[0, 1],
                    ]
                ),
            ]
            if np.linalg.norm(delta) < 1e-6 and np.trace(rot) > 2.99999:
                return q
            mj.mj_jacSite(m, d, jac[:3], jac[3:], tcp.id)
            j = jac[:, sl]
            dq = j.T @ np.linalg.solve(j @ j.T + np.eye(6) * 0.0002, delta)
            q = np.clip(
                q + dq / max(1.0, np.max(np.abs(dq)) / 0.15),
                m.jnt_range[sl, 0] + 0.02,
                m.jnt_range[sl, 1] - 0.02,
            )
        raise ValueError(f"Pose outside top-down workspace: {position}")

    def step(self, targets, fingers, action):
        d, m = self.d, self.m
        for k in (0, 1):
            q = slice(10 * k + 1, 10 * k + 8)
            act = slice(8 * k, 8 * k + 7)
            d.ctrl[act] = targets[k] + d.qfrc_bias[q] / m.actuator_gainprm[act, 0]
            d.ctrl[8 * k + 7] = fingers[k]
        d.ctrl[16:18] = self.rail
        mj.mj_step(m, d)
        self.after_step(action)

    def move(self, side, position, seconds, action, grip=None):
        if self.game.over:
            return
        initial = self.targets[side].copy()
        goal = self.solve(side, position) if position is not None else initial
        if grip is not None:
            self.fingers[side] = grip
        n = max(1, int(max(seconds, np.max(abs(goal - initial)) * 1.32) / DT))
        for i in range(n):
            if self.game.over:
                return
            f = (i + 1) / n
            self.targets[side] = initial + (goal - initial) * (f * f * (3 - 2 * f))
            self.step(self.targets, self.fingers, action)

    def travel(self, bay):
        from env.layout import PITCH

        start = self.rail.copy()
        # 4.5 s per 1.5 m, peak command velocity 0.5 m/s. No state assignment.
        n = int(4.5 / DT)
        for i in range(n):
            if self.game.over:
                return
            f = (i + 1) / n
            self.rail[:] = start + (bay * PITCH - start) * f * f * (3 - 2 * f)
            self.step(
                self.targets,
                self.fingers,
                "drive to checkpoint" if bay == 1 else "drive to cells",
            )
        self.wait(0.45)

    def wait(self, seconds):
        self.move(0, None, seconds, "wait")
