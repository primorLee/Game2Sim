"""Mount closed-hand Menagerie manipulators and solve their vertical-arm IK.

Dimensions in metres, angles in radians, with the closed fingertips as TCP.
Only reset() initializes state. During play command() writes bounded position
servo references and the simulator integrates the actuated rigid bodies.
"""

import math
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import link_shells, robot_contacts

_ROOT = Path(__file__).resolve().parent / "robots"
_DIRS = {"panda": "panda", "xarm7": "xarm", "ur5e": "ur5e"}
_PI = math.pi


def _xml(elements):
    return "".join(ET.tostring(node, encoding="unicode") for node in elements)


@lru_cache(maxsize=48)
def _parts(model, role, origin, yaw):
    path = _ROOT / _DIRS[model]
    robot = ET.parse(path / "robot.xml").getroot()
    prefix = role + "_"
    for node in robot.iter():
        # Local, independent namespaces also allow importing one role alone.
        for key in (
            "name",
            "joint",
            "body1",
            "body2",
            "mesh",
            "material",
            "geom1",
            "geom2",
            "joint1",
            "joint2",
            "tendon",
            "texture",
        ):
            if key in node.attrib:
                node.set(key, prefix + node.get(key))
        if "file" in node.attrib:
            node.set("file", str((path / node.get("file")).resolve()))
    body = robot.find("worldbody/body")
    body.set("pos", " ".join(map(str, origin)))
    body.set("quat", f"{math.cos(0.5 * yaw)} 0 0 {math.sin(0.5 * yaw)}")
    body.set("name", prefix + "base")
    for elem in robot.findall("contact/exclude"):
        if model == "panda" and elem.get("body1") == prefix + "link0":
            elem.set("body1", prefix + "base")
    for i, g in enumerate(robot.iter("geom")):
        if not g.get("name"):
            g.set("name", f"{prefix}shape_{i}")
    robot_contacts.fixed(body, model, role)
    link_shells.install(robot, path, role)
    if model == "ur5e":
        # Rotating shoulder and fixed base share the mounting face. Like
        # Panda link0/link1, these adjacent meshes are one bearing assembly.
        contacts = ET.SubElement(robot, "contact")
        ET.SubElement(contacts, "exclude", body1=prefix + "base", body2=prefix + "shoulder_link")
    extra = [n for n in robot if n.tag in ("contact", "equality", "tendon")]
    return (_xml(robot.find("asset")), _xml([body]), _xml(robot.find("actuator")), _xml(extra))


def parts(model, role, origin, yaw):
    """Return four XML fragments: asset contents, bodies, actuators, extras.

    Caller uses <compiler angle="radian" autolimits="true"/> and
    <option integrator="implicitfast"/>. All names start with ROLE_.
    """
    return _parts(model, role, tuple(float(x) for x in origin), float(yaw))


def _triangle(h, v, a, b):
    c = (h * h + v * v - a * a - b * b) / (2 * a * b)
    if abs(c) > 1.0000001:
        raise ValueError(f"Vertical IK outside reach: wrist at {h:.4f}, {v:.4f}")
    delta = math.acos(max(-1.0, min(c, 1.0)))
    lead = math.atan2(b * math.sin(delta), a + b * math.cos(delta))
    return delta, lead


class Arm:
    """Analytic IK for downward tools, holding redundant joints 3 and 5 centred.

    Panda/xArm are solved in the shoulder plane with the real link offsets.
    UR uses a lateral 134 mm wrist offset. Tool roll is fixed so both fingers
    press flat, and the jaw closing axis is parallel to the world X axis.
    """

    def __init__(self, m, d, role, model):
        self.m, self.d, self.role, self.model = m, d, role, model
        prefix = role + "_"
        ids = [k for k in range(m.nu) if m.actuator(k).name.startswith(prefix)]
        n = 6 if model == "ur5e" else 7
        if len(ids) != n:
            raise ValueError(f"Expected {n} {model} actuators for {role}, got {len(ids)}")
        joints = m.actuator_trnid[ids, 0]
        self.ctrl_ids = np.array(ids)
        self.q_ids = m.jnt_qposadr[joints].copy()
        self.v_ids = m.jnt_dofadr[joints].copy()
        self.limits = m.jnt_range[joints].copy()
        self.site = m.site(prefix + "tcp").id
        base = m.body(prefix + "base")
        self.origin = base.pos.copy()
        self.yaw = math.remainder(2 * math.atan2(base.quat[3], base.quat[0]), 2 * _PI)
        self.roll = math.remainder(self.yaw - (_PI / 4 if model == "panda" else _PI / 2), _PI)

    def ik(self, xyz, seed=None):
        """Compute joint references without changing any live simulation state."""
        x, y, z = xyz[0] - self.origin[0], xyz[1] - self.origin[1], xyz[2] - self.origin[2]
        r = math.hypot(x, y)
        q1 = math.remainder(math.atan2(y, x) - self.yaw, 2 * _PI)
        if self.model == "ur5e":
            if r < 0.134:
                raise ValueError("Target inside UR shoulder offset")
            q1 -= math.asin(0.134 / r)
            h, v = math.sqrt(r * r - 0.134**2) - 0.100, z + 0.2735 - 0.163
            q3, lead = _triangle(h, v, 0.425, 0.392)
            q2 = -math.atan2(v, h) - lead
            q = [q1, q2, q3, -_PI / 2 - q2 - q3, -_PI / 2, q1 + self.roll]
        elif self.model == "panda":
            h, v = r - 0.088, z + 0.2193 - 0.333
            delta, lead = _triangle(h, v, math.hypot(0.316, 0.0825), math.hypot(0.384, 0.0825))
            a = math.atan2(0.0825, 0.316)
            b = math.atan2(0.0825, 0.384)
            q2 = math.atan2(h, v) - lead - a
            q4 = -delta - a - b
            q = [q1, q2, 0, q4, 0, q2 - q4, q1 + self.roll]
        elif self.model == "xarm7":
            h, v = r - 0.076, z + 0.097 + 0.174490395 - 0.267
            delta, lead = _triangle(h, v, math.hypot(0.293, 0.0525), math.hypot(0.3425, 0.0775))
            a = math.atan2(0.0525, 0.293)
            b = math.atan2(0.0775, 0.3425)
            q2 = math.atan2(h, v) - lead - a
            q4 = _PI - delta - a - b
            q = [q1, q2, 0, q4, 0, q4 - q2, q1 + self.roll]
        else:
            raise ValueError(self.model)
        q = np.asarray(q)
        if (q < self.limits[:, 0]).any() or (q > self.limits[:, 1]).any():
            raise ValueError(f"{self.role}: {self.model} IK outside limits for {xyz}, q={q}")
        return q

    def reset(self, q):
        self.d.qpos[self.q_ids] = q
        self.d.qvel[self.v_ids] = 0.0
        self.command(q)

    def command(self, q):
        self.d.ctrl[self.ctrl_ids] = q

    def tcp(self):
        return self.d.site_xpos[self.site].copy()

    def q(self):
        return self.d.qpos[self.q_ids].copy()
