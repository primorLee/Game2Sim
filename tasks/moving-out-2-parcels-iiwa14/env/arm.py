"""Serial-arm joint control. IK has a private data object and never edits the live poses."""

import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HOME = {
    "panda": [0, 0, 0, -1.57, 0, 1.57, 0.7854],
    "iiwa14": [0, 0.785, 0, -1.571, 0, 0.785, 0],
    "ur5e": [-3.14, -1.57, 1.57, -1.57, -1.57, 0],
}
LIMIT = {
    "panda": [87] * 4 + [12] * 3,
    "iiwa14": [120, 120, 100, 100, 60, 30, 30],
    "ur5e": [150] * 3 + [28] * 3,
}


def vec(arr):
    return " ".join(f"{v:.9g}" for v in arr)


def node(parent, tag, **kw):
    return ET.SubElement(
        parent,
        tag,
        {
            k: vec(v) if isinstance(v, (tuple, list, np.ndarray)) else str(v)
            for k, v in kw.items()
        },
    )


def arm(name, mobile):
    directory = ROOT / name
    root = ET.parse(directory / "arm.xml").getroot()
    root.find("compiler").set("meshdir", directory.as_posix())
    world = root.find("worldbody")
    world.find("body").set("pos", "0 0 -0.10")
    motors = node(root, "actuator")
    if mobile:
        base = world.find("body")
        world.remove(base)
        cart = node(world, "body", name="carrier")
        node(
            cart,
            "joint",
            name="track",
            axis=(0, 1, 0),
            type="slide",
            range=(-0.2, 0.78),
            damping=70,
        )
        node(
            cart,
            "geom",
            type="box",
            size=(0.155, 0.19, 0.10),
            pos=(0, 0, -0.202),
            mass=48,
            rgba=".08 .19 .22 1",
        )
        for i in [-1, 1]:
            for j in [-1, 1]:
                node(
                    cart,
                    "geom",
                    type="cylinder",
                    size=(0.077, 0.025),
                    pos=(i * 0.147, j * 0.132, -0.304),
                    quat=(1, 0, 1, 0),
                    rgba=".055 .055 .07 1",
                    mass=1,
                )
                node(
                    cart,
                    "geom",
                    type="cylinder",
                    size=(0.045, 0.028),
                    pos=(i * 0.147, j * 0.132, -0.304),
                    quat=(1, 0, 1, 0),
                    rgba=".5 .52 .55 1",
                    mass=0.2,
                )
        node(
            motors, "position", joint="track", kp=18000, kv=2200, forcerange=(-165, 165)
        )
        cart.append(base)
    for i, (j, cap) in enumerate(
        zip([s for s in world.iter("joint") if s.get("name") != "track"], LIMIT[name])
    ):
        j.set("armature", "0.12")
        kp = 4700 if i < 4 else 1800
        node(
            motors,
            "position",
            joint=j.get("name"),
            kp=kp,
            kv=[145, 165, 120, 86, 41, 37, 35][i],
            forcerange=(-cap, cap),
        )
    last = world.find('.//site[@name="attachment_site"]/..')
    site = last.find('site[@name="attachment_site"]')
    hand = node(
        last,
        "body",
        name="tool",
        pos=site.get("pos"),
        quat=site.get("quat", "1 0 0 0"),
        gravcomp=1,
    )
    node(
        hand,
        "geom",
        type="cylinder",
        size=(0.034, 0.012),
        pos=(0, 0, 0.012),
        mass=0.14,
        rgba=".24 .26 .28 1",
    )
    node(
        hand,
        "geom",
        type="box",
        pos=(0, 0, 0.041),
        size=(0.054, 0.023, 0.017),
        mass=0.29,
        rgba=".135 .18 .21 1",
    )
    node(
        hand,
        "geom",
        type="box",
        pos=(0, 0, 0.058),
        size=(0.051, 0.018, 0.003),
        mass=0.03,
        rgba=".63 .68 .7 1",
    )
    node(hand, "site", name="tcp", pos=(0, 0, 0.107), size=0.001, rgba="0 0 0 0")
    node(
        hand,
        "camera",
        name="wrist",
        pos=(0, 0.094, 0.032),
        xyaxes=(1, 0, 0, 0, -1, -1.12),
        fovy=76,
    )
    for i, sgn in enumerate((-1, 1)):
        jaw = node(hand, "body", name=f"jaw{i}", gravcomp=1)
        node(
            jaw,
            "joint",
            name=f"grip{i}",
            type="slide",
            axis=(sgn, 0, 0),
            range=(0.001, 0.04),
            damping=2,
        )
        node(
            jaw,
            "geom",
            type="box",
            size=(0.005, 0.011, 0.022),
            pos=(sgn * 0.007, 0, 0.081),
            mass=0.035,
            rgba=".61 .69 .74 1",
        )
        node(
            jaw,
            "geom",
            type="box",
            name=f"pad{i}",
            size=(0.005, 0.014, 0.015),
            pos=(sgn * 0.005, 0, 0.107),
            mass=0.019,
            rgba=".08 .095 .11 1",
            friction=(1.5, 0.004, 0.0002),
            condim=4,
            solref=(0.005, 1),
            solimp=(0.98, 0.999, 0.001),
            priority=2,
        )
        node(motors, "position", joint=f"grip{i}", kp=1250, kv=14, forcerange=(-14, 14))
    return root


class Planner:
    def __init__(self, m, name, mobile):
        self.m = m
        self.tmp = mj.MjData(m)
        self.s = slice(int(mobile), int(mobile) + len(HOME[name]))
        self.tmp.qpos[self.s] = HOME[name]
        self.site = m.site("tcp").id
        self.j = np.zeros((6, m.nv))
        self.goal = np.diag(
            [-1.0, 1.0, -1.0] if name == "iiwa14" else [1.0, -1.0, -1.0]
        )

    def solve(self, p):
        m, d, s = self.m, self.tmp, self.s
        q = d.qpos[s]
        for _ in range(90):
            mj.mj_kinematics(m, d)
            mj.mj_comPos(m, d)
            flange = m.site_bodyid[self.site]
            rot = d.xmat[flange].reshape(3, 3)
            R = self.goal @ rot.T
            quat = np.empty(4)
            mj.mju_mat2Quat(quat, R.flatten())
            err = np.empty(6)
            err[:3] = p - (d.xpos[flange] + rot @ m.site_pos[self.site])
            mj.mju_quat2Vel(err[3:], quat, 1.0)
            if err @ err < 1e-10:
                return q.copy()
            mj.mj_jac(m, d, self.j[:3], self.j[3:], p - err[:3], flange)
            J = self.j[:, s]
            dq = J.T @ np.linalg.solve(J @ J.T + np.eye(6) * 0.00015, err)
            q[:] = np.clip(
                q + dq / max(1, np.abs(dq).max() / 0.24),
                m.jnt_range[s, 0] + 0.002,
                m.jnt_range[s, 1] - 0.002,
            )
        raise ValueError(("unreachable", p, q, err))
