"""Menagerie Panda. Cartesian commands become joint targets, never object poses."""

import math
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parent / "panda"
HOME = np.array([0.0, -0.45, 0.0, -2.37, 0.0, 1.92, np.pi / 4])
DOWN = np.diag([1.0, -1.0, -1.0])
SPEEDS = np.array([2.175] * 4 + [2.61] * 3)


def numbers(seq):
    return " ".join(format(float(v), ".10g") for v in seq)


def base_xml(dt=0.002):
    root = ET.parse(ROOT / "panda.xml").getroot()
    root.remove(root.find("keyframe"))
    root.find("compiler").set("meshdir", ".")
    root.find("option").attrib.update(
        timestep=str(dt), cone="elliptic", impratio="10", iterations="50", tolerance="1e-10"
    )
    visual = root.find("visual")
    if visual is None:
        visual = ET.SubElement(root, "visual")
    ET.SubElement(visual, "global", offwidth="2048", offheight="2048")
    # The render meshes are read by the camera only. Keep all convex contact meshes.
    used = set()
    for body in root.iter("body"):
        for g in list(body.findall("geom")):
            if g.get("class") == "visual":
                body.remove(g)
            elif "mesh" in g.attrib:
                used.add(g.get("mesh"))
            if "finger" in body.get("name", ""):
                g.attrib.update(
                    priority="1", friction="1.6 .005 .0001", solref=".004 1", solimp=".98 .999 .0005"
                )
    asset = root.find("asset")
    for mesh in list(asset.findall("mesh")):
        if mesh.get("name", Path(mesh.get("file")).stem) not in used:
            asset.remove(mesh)
    hand = root.find(".//body[@name='hand']")
    ET.SubElement(hand, "site", name="tcp", pos="0 0 .103", size=".002")
    # 0..255 represents 0..40 mm per finger. Limit total tendon force to 55 N.
    gripper = root.find(".//general[@name='actuator8']")
    gripper.attrib.update(gainprm=f"{48 / 255} 0 0", biasprm="0 -1200 -20", forcerange="-55 55")
    return root, root.find("worldbody")


def compile_robot(root):
    with zipfile.ZipFile(ROOT / "contact.zip") as archive:
        assets = {k: archive.read(k) for k in archive.namelist()}
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"), assets=assets)


class Arm:
    """Use a separate kinematic data object for damped inverse kinematics."""

    def __init__(self, model, data):
        self.m, self.d = m, d = model, data
        self.k = mj.MjData(m)
        self.jac = np.zeros((6, m.nv))
        self.tcp = m.site("tcp").id
        self.kp = m.actuator_gainprm[:7, 0].copy()
        self.limits = m.jnt_range[:7].copy()
        self.step_s = m.opt.timestep
        self.q = HOME.copy()
        self.opening = 0.08
        d.qpos[:7] = self.q
        d.qpos[7:9] = 0.04
        mj.mj_forward(m, d)
        self.pos = d.site_xpos[self.tcp].copy()
        self.drive(self.q, 0.08)

    def ik(self, goal, q):
        m, k = self.m, self.k
        q = q.copy()
        for _ in range(45):
            k.qpos[:7] = q
            mj.mj_kinematics(m, k)
            mj.mj_comPos(m, k)
            # mj_kinematics updates body frames, mj_fwdPosition would also solve contacts.
            r = k.xmat[m.body("hand").id].reshape(3, 3)
            pos = k.xpos[m.body("hand").id] + 0.103 * r[:, 2]
            skew = DOWN @ r.T
            e = np.empty(6)
            e[:3] = goal - pos
            e[3:] = [
                (skew[2, 1] - skew[1, 2]) * 0.5,
                (skew[0, 2] - skew[2, 0]) * 0.5,
                (skew[1, 0] - skew[0, 1]) * 0.5,
            ]
            if np.dot(e, e) < 1e-12:
                return q
            mj.mj_jac(m, k, self.jac[:3], self.jac[3:], pos, m.body("hand").id)
            j = self.jac[:, :7]
            change = j.T @ np.linalg.solve(j @ j.T + 2e-5 * np.eye(6), e)
            q += change * min(1.0, 0.15 / max(1e-9, np.max(np.abs(change))))
            q = np.clip(q, self.limits[:, 0] + 0.01, self.limits[:, 1] - 0.01)
        raise ValueError(f"target outside workspace {goal}, residual {e}")

    def drive(self, q, width):
        # Feed forward gravity through the position actuators. All force limits remain in effect.
        self.d.ctrl[:7] = q + self.d.qfrc_bias[:7] / self.kp
        self.d.ctrl[7] = width * (255 / 0.08)

    def segment(self, dst, width, duration):
        dst = np.asarray(dst, dtype=float)
        distance = np.linalg.norm(dst - self.pos)
        count = max(1, math.ceil(distance / 0.012))
        curve = [self.q]
        for i in range(count):
            curve.append(self.ik(self.pos + (dst - self.pos) * (i + 1) / count, curve[-1]))
        slope = (np.abs(np.diff(curve, axis=0)) / SPEEDS).max() * count
        duration = max(
            duration, 2.25 * slope, 1.9 * distance / 0.55, abs(width - self.opening) * 1.9 / 0.18
        )
        steps = max(1, math.ceil(duration / self.step_s))
        for k in range(1, steps + 1):
            t = k / steps
            s = t * t * t * (10 + t * (-15 + 6 * t))
            f = s * count
            a = min(int(f), count - 1)
            q = curve[a] + (curve[a + 1] - curve[a]) * (f - a)
            self.drive(q, self.opening + (width - self.opening) * s)
            yield
        self.q, self.pos, self.opening = curve[-1], dst.copy(), width
