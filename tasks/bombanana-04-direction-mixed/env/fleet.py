"""Mixed-team actuation: free differential drive, contact-supported biped."""

import math
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as E

import mujoco as mj
import numpy as np

from . import link_shells, robot_contacts

HERE = Path(__file__).resolve().parent / "robots"
C_POS = (-0.18, 0.862, 0.20)
C_YAW = -0.845
C_PLINTH = C_POS[2] - 0.7931
B_POS = (0.79, -0.42, -0.8478)
B_YAW = -math.pi / 2
DRIVE_STOPS = {"stow": B_POS[1], "panel": -0.162, "signal": 0.083, "inspect": 0.076}
HEAD = {
    "stow": (-1.11, -0.55),
    "panel": (-1.795, -0.493),
    "signal": (-2.36, -0.018),
    "inspect": (-2.40, -0.068),
}
REF = np.array(
    [0.0] * 15 + [-0.36, 0.25, 0.0, -0.23, 0.0, -0.1, 0.0, 0.1, -0.12, 0.0, 0.51, 0.0, 0.0, 0.0]
)
ROT = np.array(
    [
        [math.cos(C_YAW), -math.sin(C_YAW), 0.0],
        [math.sin(C_YAW), math.cos(C_YAW), 0.0],
        [0.0, 0.0, 1.0],
    ]
)


def _s(q):
    return " ".join(f"{x:.10g}" for x in q)


def _xml(children):
    return "".join(E.tostring(n, encoding="unicode") for n in children)


def _set_pos(b, pos, yaw):
    b.set("pos", _s(pos))
    b.set("quat", _s([math.cos(yaw * 0.5), 0, 0, math.sin(yaw * 0.5)]))


@lru_cache
def parts():
    ret = ["", "", "", ""]
    for key in ("stretch3", "g1"):
        folder = HERE / key
        root = E.parse(folder / "robot.xml").getroot()
        for node in root.find("asset"):
            if node.get("file"):
                node.set("file", str(folder / node.get("file")))
        b = root.find("worldbody/body")
        if key == "g1":
            _set_pos(b, C_POS, C_YAW)
            torso = b.find(".//body[@name='C_torso_link']")

            def shell(owner, kind, pos, size, mat, **kw):
                E.SubElement(
                    owner,
                    "geom",
                    type=kind,
                    pos=pos,
                    size=size,
                    material=mat,
                    mass="0",
                    contype="0",
                    conaffinity="0",
                    **kw,
                )

            # Black lens over the open scan aperture of the simplified G1 mesh.
            shell(torso, "ellipsoid", ".037 0 .392", ".026 .049 .060", "van_shadow")
            for side in [-1, 1]:
                shell(
                    torso,
                    "cylinder",
                    f".062 {side * 0.020} .413",
                    ".008 .002",
                    "van_rubber",
                    quat=".707107 0 .707107 0",
                )
                shell(
                    torso,
                    "cylinder",
                    f".0642 {side * 0.020} .413",
                    ".004 .001",
                    "van_glass",
                    quat=".707107 0 .707107 0",
                )
                shell(
                    torso,
                    "box",
                    f".064 {0} .376",
                    ".0025 .022 .004",
                    "van_red",
                    euler=f"{side * 0.53} 0 0",
                )
            shell(torso, "box", ".106 0 .170", ".002 .041 .023", "van_shadow")
            shell(
                torso,
                "box",
                ".109 0 .17",
                ".037 .019 .0015",
                "tag_C",
                quat=".5 .5 .5 .5",
                name="muteBadge",
            )
            for hand in ("left", "right"):
                link = b.find(f".//body[@name='C_{hand}_wrist_yaw_link']")
                skin = link.find(f"./geom[@mesh='C_{hand}_rubber_hand']")
                E.SubElement(
                    link,
                    "geom",
                    name="C_tip_" + hand,
                    mesh=skin.get("mesh"),
                    pos=skin.get("pos"),
                    type="mesh",
                    mass="0",
                    rgba="0 0 0 0",
                    contype="1",
                    conaffinity="1",
                    friction=".85 .002 .0001",
                )
            wrist = b.find(".//body[@name='C_left_wrist_yaw_link']")
            E.SubElement(wrist, "site", name="C_tcp", pos=".039 0 0", size=".001", rgba="0 0 0 0")
            # A wearable light ring. Same signal algorithm and color across embodiments.
            for k, x, r, d, col in [
                ("cuff", 0.033, 0.044, 0.023, ".066 .085 .09"),
                ("band", 0.038, 0.045, 0.013, ".96 .008 .64"),
                ("rim", 0.055, 0.043, 0.003, ".47 .44 .36"),
            ]:
                attrs = dict(
                    name="C_" + k,
                    type="cylinder",
                    pos=f"{x} 0 0",
                    quat=".70710678 0 .70710678 0",
                    size=f"{r} {d}",
                    rgba=col + " 1",
                    mass="0",
                    contype="0",
                    conaffinity="0",
                )
                if k == "band":
                    attrs.update(name="cue_marker", material="signal")
                E.SubElement(wrist, "geom", **attrs)
        else:
            _set_pos(b, B_POS, B_YAW)
            E.SubElement(b, "site", name="B_IMU", pos="0 0 0", size=".002", rgba="0 0 0 0")
            lift = b.find(".//body[@name='B_link_lift']")
            lift.set("pos", "-0.104385 0.134999 0.2")
            lift.insert(
                1,
                E.Element(
                    "joint",
                    name="B_lift",
                    type="slide",
                    axis="0 0 1",
                    damping="35",
                    armature="0.03",
                    range="0 1.1",
                    frictionloss="1.5",
                ),
            )
            b.find(".//body[@name='B_link_wrist_yaw']").set("quat", "-1 -1 0 0")
            for k in ("left", "right"):
                tip = b.find(f".//body[@name='B_rubber_tip_{k}']")
                E.SubElement(
                    tip,
                    "geom",
                    name="B_tip_" + k,
                    type="box",
                    size="0.020 0.020 0.010",
                    pos="0 0 0.010",
                    friction=".7 .002 .0002",
                    rgba="0 0 0 0",
                )
            E.SubElement(
                root.find("actuator"),
                "position",
                name="B_lift_ctrl",
                joint="B_lift",
                kp="1300",
                kv="130",
                ctrlrange="0 1.1",
                forcerange="-70 70",
            )
            for j in (3, 2, 1, 0):
                link = b.find(f".//body[@name='B_link_arm_l{j}']")
                link.insert(
                    1,
                    E.Element(
                        "joint",
                        name=f"B_extension{j}",
                        type="slide",
                        axis="0 0 1",
                        damping="26",
                        armature=".02",
                        range="0 .13",
                    ),
                )
                E.SubElement(
                    root.find("actuator"),
                    "position",
                    name=f"B_telescope{j}",
                    joint=f"B_extension{j}",
                    kp="2200",
                    kv="75",
                    ctrlrange="0 .13",
                    forcerange="-56 56",
                )
            # Hearing-protection cups on the head yoke are an external role cue.
            body = b.find(".//body[@name='B_link_head_pan']")
            for side in (-1, 1):
                for dep, rad, material in [
                    (0.067, 0.051, "van_rubber"),
                    (0.079, 0.043, "van_yellow"),
                    (0.089, 0.034, "van_blue"),
                ]:
                    E.SubElement(
                        body,
                        "geom",
                        type="cylinder",
                        pos=f"0 {side * dep} -.046",
                        size=f"{rad} .009",
                        quat=".7071 .7071 0 0",
                        material=material,
                        mass="0",
                        contype="0",
                        conaffinity="0",
                    )
            mast = b.find(".//body[@name='B_base_link']") if b.get("name") != "B_base_link" else b
            E.SubElement(
                mast,
                "geom",
                type="box",
                pos=".018 .084 1.225",
                size=".081 .041 .002",
                quat=".707107 .707107 0 0",
                material="tag_B",
                mass="0",
                contype="0",
                conaffinity="0",
            )
            E.SubElement(
                mast,
                "geom",
                type="box",
                pos=".018 .094 1.225",
                size=".084 .0075 .044",
                material="van_blue",
                mass="0",
                contype="0",
                conaffinity="0",
            )
            head = b.find(".//camera[@name='B_d435i_camera_rgb']")
            head.set("name", "relay")
            head.set("quat", ".70710678 0 -.70710678 0")
            head.set("fovy", "45")
        if key == "stretch3":
            robot_contacts.stretch(root, b)
        else:
            robot_contacts.humanoid(root, b)
        link_shells.install(root, folder, "B" if key == "stretch3" else "C")
        ret[0] += _xml(root.find("asset"))
        ret[1] += _xml(root.find("worldbody"))
        ret[2] += _xml(root.find("actuator"))
        ret[3] += _xml(n for n in root if n.tag in {"contact", "default", "equality"})
    ret[1] += f"""
    <geom name="treadway" type="box" pos=".776 -.08 -.874" size=".266 .78 .026" material="van_plate" friction="1.55 .005 .0001" solref=".01 1"/>
    <geom name="riser" type="box" pos="-.18 .802 {C_PLINTH - 0.126}" size=".34 .244 .126" material="van_steel" friction="1.6 .005 .0001" solref=".012 1"/>
    <geom type="box" pos="-.18 .802 {C_PLINTH - 0.025}" size=".341 .245 .008" material="van_yellow" contype="0" conaffinity="0"/>
    """
    return ret


class ObserverBase:
    def __init__(self, m, d):
        self.m = m
        self.d = d
        self.ids = np.array(
            [
                m.actuator("B_" + n).id
                for n in ("left_wheel_vel", "right_wheel_vel", "head_pan", "head_tilt")
            ]
        )
        self.joints = m.actuator_trnid[self.ids, 0]
        self.qids = m.jnt_qposadr[self.joints]
        self.home = np.array([0, 0, *HEAD["stow"]], dtype=float)
        self.estimate = np.array([B_POS[0], B_POS[1] + 0.0023, B_YAW], dtype=float)
        self.enc0 = np.zeros(2)
        self.yaw_sensor = int(m.sensor("B_gyro").adr[0]) + 2
        self.lift_id = m.actuator("B_lift_ctrl").id
        self.ext_ids = [m.actuator("B_telescope" + str(j)).id for j in range(4)]

    def q(self):
        return self.d.qpos[self.qids].copy()

    def reset(self):
        self.d.qpos[self.qids] = self.home
        self.d.joint("B_lift").qpos[0] = 0.92
        self.d.ctrl[self.lift_id] = 0.92
        self.command(self.home)

    def command(self, x):
        ref = np.array(x, dtype=float)
        prev = self.d.ctrl[self.ids[:2]]
        # Limit wheel acceleration at the 100 Hz outer control loop.
        # Saturation is on the motor demand. Wheel slip remains possible.
        ref[:2] = prev + np.clip(ref[:2] - prev, -0.24, 0.24)
        self.d.ctrl[self.ids] = np.clip(
            ref, self.m.actuator_ctrlrange[self.ids, 0], self.m.actuator_ctrlrange[self.ids, 1]
        )

    def odometry(self):
        return B_POS[1] - 0.0508 * self.q()[:2].mean()

    def observe_motion(self, dt):
        # Integrate relative wheel motion and a local angular rate. The small
        # starting offset is the measured caster settling shift on the jig.
        enc = self.d.qpos[self.qids[:2]]
        step = 0.0508 * float((enc - self.enc0).sum()) * 0.5
        self.enc0[:] = enc
        yawstep = dt * self.d.sensordata[self.yaw_sensor]
        heading = self.estimate[2] + 0.5 * yawstep
        self.estimate += np.array([step * math.cos(heading), step * math.sin(heading), yawstep])

    def track(self, target, phase, origin):
        """Velocity servo from integrated encoders, yaw rate and visual alignment."""
        target_y = DRIVE_STOPS[target] if isinstance(target, str) else target[0]
        x, y, yaw = self.estimate
        err = y - target_y
        speed = np.clip(err * 6.3 / 0.0508, -5.65, 5.65)
        desired = B_YAW + np.clip((B_POS[0] - x) * 3.2, -0.07, 0.07) * np.tanh(speed * 0.45)
        turn = np.clip(9.0 * (desired - yaw), -0.85, 0.85)
        t = min(1.0, phase)
        s = t * t * t * (10.0 + t * (-15.0 + t * 6))
        pan = (
            origin[-2:] * (1 - s)
            + np.asarray(HEAD[target] if isinstance(target, str) else target[1:]) * s
        )
        return np.array([speed - turn, speed + turn, *pan])

    def tcp(self):
        return self.d.cam("relay").xpos.copy()


class Signer:
    """Both soles remain free, supported by simulated floor contact. No base servo."""

    def __init__(self, m, d):
        self.m, self.d = m, d
        self.ids = np.array([i for i in range(m.nu) if m.actuator(i).name.startswith("C_")])
        j = m.actuator_trnid[self.ids, 0]
        self.qids = m.jnt_qposadr[j]
        self.vids = m.jnt_dofadr[j]
        self.limits = m.jnt_range[j]
        self.ref = REF.copy()
        self.poses = {}

    def reset(self):
        self.d.qpos[self.qids] = self.ref
        self.command(self.ref)

    def q(self):
        return self.d.qpos[self.qids].copy()

    def tcp(self):
        return self.d.site("C_tcp").xpos.copy()

    def command(self, x):
        self.d.ctrl[self.ids] = x

    def posture(self, action):
        if action in self.poses:
            return self.poses[action]
        delta = {
            "centre": (0, 0),
            "up": (0, 0.126),
            "down": (0, -0.126),
            "right": (0.157, 0),
            "left": (-0.157, 0),
            "check": (0, 0.061),
            "read": (-0.026, -0.103),
            "clear": (0.0, 0.0),
        }[action]
        q = self.ref.copy()
        q[12:15] = (-1.22, 0.015, 0.228) if action in ("read", "clear") else (0.0, -0.018, 0.025)
        if action in ("read", "clear"):
            q[15:22] = (-0.02, 0.22, 0.0, 0.80, 0.0, 0.0, 0.0)
            q[22:] = (
                [-0.30, -0.225, -0.11, 0.01, 0, 0, 0]
                if action == "read"
                else [0.24, -0.19, 0.0, 1.06, 0.0, 0.0, 0.0]
            )
        else:
            # Solve a three-coordinate target without altering any live joint.
            target = np.asarray(C_POS) + ROT @ np.array([0.254, 0.175 + delta[0], 0.248 + delta[1]])
            work = mj.MjData(self.m)
            jac = np.zeros((3, self.m.nv))
            for _ in range(45):
                work.qpos[self.qids] = q
                mj.mj_kinematics(self.m, work)
                mj.mj_comPos(self.m, work)
                mj.mj_fwdPosition(self.m, work)
                diff = target - work.site("C_tcp").xpos
                if np.linalg.norm(diff) < 1e-5:
                    break
                mj.mj_jacSite(self.m, work, jac, None, self.m.site("C_tcp").id)
                J = jac[:, self.vids[15:22]]
                step = J.T @ np.linalg.solve(J @ J.T + 0.0005 * np.eye(3), diff)
                q[15:22] += np.clip(step, -0.21, 0.21)
                q = np.clip(q, self.limits[:, 0] + 0.01, self.limits[:, 1] - 0.01)
            if np.linalg.norm(diff) > 0.011:
                raise ValueError((action, diff, q))
            q[22:26] = (
                [0.03, -0.18, 0.06, 0.36]
                if action in ("centre", "check")
                else [-0.045, -0.22, 0.04, 0.21]
            )
        self.poses[action] = q
        return q
