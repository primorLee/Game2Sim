"""Reusable Google Robot (Menagerie wheeled 7-DoF arm + 2-finger gripper) MJCF injector and DLS-IK controller."""

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional, Tuple

import mujoco
import numpy as np

# Forward-reaching elbow-out seed inside all 7 Google Robot joint limits.
# Joint order: [joint_torso, joint_shoulder, joint_bicep, joint_elbow, joint_forearm, joint_wrist, joint_gripper]
GOOGLE_DOWN_SEED = np.array([0.0, 0.72, 0.0, 1.55, 0.0, 0.85, 0.0], dtype=float)

# Finger joint command (range 0.01..1.3 rad; 0.05 = wide open ~140 mm, 1.15 = closed grip, 1.25 = plunger).
GRIP_OPEN = 0.05
GRIP_CLOSE = 1.15
GRIP_PLUNGER = 1.25


def _rot_z(theta: float) -> np.ndarray:
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=float)


def _rot_y(theta: float) -> np.ndarray:
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=float)


def _rot_x(theta: float) -> np.ndarray:
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]], dtype=float)


def desired_ee_mat(yaw: float, pitch: float = 0.0, roll: float = 0.0) -> np.ndarray:
    """Returns target world rotation matrix for gripper site (Z-axis straight down when pitch=roll=0)."""
    r_down = np.array([[-1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, -1.0]], dtype=float)
    return _rot_z(yaw) @ r_down @ _rot_y(pitch) @ _rot_x(roll)


def _rot_err_world(target_mat: np.ndarray, cur_mat: np.ndarray) -> np.ndarray:
    qt = np.zeros(4, dtype=float)
    qc = np.zeros(4, dtype=float)
    qci = np.zeros(4, dtype=float)
    qe = np.zeros(4, dtype=float)
    err = np.zeros(3, dtype=float)
    mujoco.mju_mat2Quat(qt, np.ascontiguousarray(target_mat, dtype=float).reshape(9))
    mujoco.mju_mat2Quat(qc, np.ascontiguousarray(cur_mat, dtype=float).reshape(9))
    mujoco.mju_negQuat(qci, qc)
    mujoco.mju_mulQuat(qe, qt, qci)
    if qe[0] < 0.0:
        qe *= -1.0
    mujoco.mju_quat2Vel(err, qe, 1.0)
    return err


def load_google_robot_xml_root(
    robot_xml: Path,
    base_x_range: Tuple[float, float] = (-2.2, 2.2),
    base_y_range: Tuple[float, float] = (-2.2, 2.2),
    timestep: float = 0.002,
) -> Tuple[ET.Element, Path]:
    """Parses Menagerie google_robot/robot.xml and configures planar base joints, crisp gains, and dual cameras."""
    if not robot_xml.is_file():
        raise FileNotFoundError(f"Missing Google Robot model at {robot_xml}. Run: python env/get_robot.py")
    root = ET.parse(robot_xml).getroot()
    assets_dir = robot_xml.parent / "assets"

    comp = root.find("compiler")
    if comp is None:
        comp = ET.SubElement(root, "compiler")
    for attr in ("assetdir", "meshdir", "texturedir"):
        if attr in comp.attrib:
            del comp.attrib[attr]
    comp.set("angle", "radian")
    comp.set("autolimits", "true")

    asset_el = root.find("asset")
    for tag in ("mesh", "texture"):
        for el in asset_el.findall(tag):
            f = el.get("file")
            if f and not f.startswith("/"):
                el.set("file", str(assets_dir / f))

    opt = root.find("option")
    if opt is None:
        opt = ET.SubElement(root, "option")
    opt.set("timestep", str(timestep))
    opt.set("gravity", "0 0 -9.81")
    opt.set("integrator", "implicitfast")
    opt.set("cone", "elliptic")
    opt.set("impratio", "10")

    vis = root.find("visual")
    if vis is None:
        vis = ET.SubElement(root, "visual")
    glob = vis.find("global")
    if glob is None:
        glob = ET.SubElement(vis, "global")
    glob.set("offwidth", "1280")
    glob.set("offheight", "1280")
    mp = vis.find("map")
    if mp is None:
        mp = ET.SubElement(vis, "map")
    mp.set("znear", "0.0015")
    hl = vis.find("headlight")
    if hl is None:
        hl = ET.SubElement(vis, "headlight")
    hl.set("ambient", "0.10 0.10 0.10")
    hl.set("diffuse", "0.16 0.16 0.15")
    hl.set("specular", "0.04 0.04 0.04")
    qual = vis.find("quality")
    if qual is None:
        qual = ET.SubElement(vis, "quality")
    qual.set("shadowsize", "2048")

    world = root.find("worldbody")
    base = world.find("body[@name='base_link']")
    # Clear wheel radius (0.06435 m) above z=0 floor so planar sliding base does not jam into floor while keeping full wall/counter collision.
    base.set("pos", "0 0 0.0655")
    # Insert planar mobile base joints before geoms/child bodies.
    base.insert(0, ET.Element("joint", name="base_yaw", type="hinge", axis="0 0 1",
                              limited="false", damping="40", frictionloss="0", armature="0.5"))
    base.insert(0, ET.Element("joint", name="base_y", type="slide", axis="0 1 0",
                              range=f"{base_y_range[0]:.3f} {base_y_range[1]:.3f}",
                              damping="80", frictionloss="0", armature="0.5"))
    base.insert(0, ET.Element("joint", name="base_x", type="slide", axis="1 0 0",
                              range=f"{base_x_range[0]:.3f} {base_x_range[1]:.3f}",
                              damping="80", frictionloss="0", armature="0.5"))

    # Head camera mounted clear in front/right of the head tilt housing looking across counters and gripper.
    ET.SubElement(base, "camera", name="head_camera", pos="0.22 0.16 1.32",
                  xyaxes="-0.4363 -0.8998 0.0000 0.8104 -0.3929 0.4346", fovy="58")

    # Wrist camera mounted on link_gripper looking directly at the gripper site (0, 0, 0.14).
    link_gripper = root.find(".//body[@name='link_gripper']")
    ET.SubElement(link_gripper, "camera", name="wrist_camera", pos="0.15 0.0 0.02",
                  xyaxes="-0.6247 0.0000 -0.7809 0.0000 1.0000 0.0000", fovy="62")

    # Raise fingertip capsule friction and soften solref for clean contact grasps without welds.
    ft_geom = root.find(".//default[@class='finger_tip']/geom")
    if ft_geom is not None:
        ft_geom.set("friction", "1.4 0.01 0.002")
        ft_geom.set("solref", "0.008 1")
    fb_geom = root.find(".//default[@class='finger_base']/geom")
    if fb_geom is not None:
        fb_geom.set("friction", "1.2 0.01 0.002")
        fb_geom.set("solref", "0.008 1")

    # Disable base-vs-ground mesh snagging only if needed? No, keep real base collision,
    # just ensure arm self-collision with base won't block folded carry poses if not needed.
    # Ensure <contact> element exists for scene injections.
    if root.find("contact") is None:
        ET.SubElement(root, "contact")

    # Upgrade actuators: prepend planar base actuators, sharpen arm PD gains (keeping gravcomp="1").
    act_el = root.find("actuator")
    arm_gains = {
        "joint_torso": ("260", "28", "-150 150"),
        "joint_shoulder": ("260", "28", "-150 150"),
        "joint_bicep": ("200", "22", "-80 80"),
        "joint_elbow": ("180", "20", "-80 80"),
        "joint_forearm": ("140", "16", "-60 60"),
        "joint_wrist": ("100", "12", "-40 40"),
        "joint_gripper": ("80", "10", "-40 40"),
        "joint_finger_right": ("45", "4.5", "-30 30"),
        "joint_finger_left": ("45", "4.5", "-30 30"),
    }
    for el in act_el.findall("position"):
        jn = el.get("joint")
        if jn in arm_gains:
            kp, kv, fr = arm_gains[jn]
            el.set("kp", kp)
            el.set("kv", kv)
            el.set("forcerange", fr)
            if not el.get("name"):
                el.set("name", f"act_{jn}")
    act_el.insert(0, ET.Element("position", name="act_yaw", joint="base_yaw", kp="900", kv="140", forcerange="-200 200"))
    act_el.insert(0, ET.Element("position", name="act_y", joint="base_y", kp="3600", kv="550", forcerange="-900 900"))
    act_el.insert(0, ET.Element("position", name="act_x", joint="base_x", kp="3600", kv="550", forcerange="-900 900"))

    return root, assets_dir


class GoogleRobotRig:
    """DLS-IK + slewed joint-space controller for Menagerie Google Robot (zero equality constraints)."""

    BASE_JOINTS = ("base_x", "base_y", "base_yaw")
    ARM_JOINTS = (
        "joint_torso",
        "joint_shoulder",
        "joint_bicep",
        "joint_elbow",
        "joint_forearm",
        "joint_wrist",
        "joint_gripper",
    )
    FINGER_JOINTS = ("joint_finger_right", "joint_finger_left")

    def __init__(self, model: mujoco.MjModel, data: mujoco.MjData):
        self.model = model
        self.data = data
        self._ik_data = mujoco.MjData(model)

        self.ee_sid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "gripper")
        self.base_jids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in self.BASE_JOINTS]
        self.arm_jids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in self.ARM_JOINTS]
        self.finger_jids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in self.FINGER_JOINTS]

        self.base_qpos = np.array([model.jnt_qposadr[j] for j in self.base_jids], dtype=int)
        self.arm_qpos = np.array([model.jnt_qposadr[j] for j in self.arm_jids], dtype=int)
        self.finger_qpos = np.array([model.jnt_qposadr[j] for j in self.finger_jids], dtype=int)
        self.arm_dof = np.array([model.jnt_dofadr[j] for j in self.arm_jids], dtype=int)
        self.arm_low = np.array([model.jnt_range[j, 0] if model.jnt_limited[j] else -10.0 for j in self.arm_jids])
        self.arm_high = np.array([model.jnt_range[j, 1] if model.jnt_limited[j] else 10.0 for j in self.arm_jids])

        self.base_aids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in ("act_x", "act_y", "act_yaw")]
        self.arm_aids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"act_{n}") for n in self.ARM_JOINTS]
        self.grip_aids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"act_{n}") for n in self.FINGER_JOINTS]

        base_bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "base_link")
        finger_names = {
            "link_finger_right",
            "link_finger_left",
            "link_finger_tip_right",
            "link_finger_tip_left",
        }
        self.robot_bodies = set()
        self.gripper_bodies = set()
        for bid in range(model.nbody):
            bname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, bid)
            if bname in finger_names:
                self.gripper_bodies.add(bid)
            cur = bid
            while cur > 0:
                if cur == base_bid:
                    self.robot_bodies.add(bid)
                    break
                cur = int(model.body_parentid[cur])
        self.robot_geoms = {gi for gi in range(model.ngeom) if int(model.geom_bodyid[gi]) in self.robot_bodies}
        self.gripper_geoms = {gi for gi in range(model.ngeom) if int(model.geom_bodyid[gi]) in self.gripper_bodies}

        self.jacp = np.zeros((3, model.nv), dtype=float)
        self.jacr = np.zeros((3, model.nv), dtype=float)

    def is_robot_geom(self, gid: int) -> bool:
        return int(gid) in self.robot_geoms

    def is_gripper_geom(self, gid: int) -> bool:
        return int(gid) in self.gripper_geoms

    def base_pose(self) -> np.ndarray:
        return np.array([float(self.data.qpos[a]) for a in self.base_qpos], dtype=float)

    def arm_q(self) -> np.ndarray:
        return np.array([float(self.data.qpos[a]) for a in self.arm_qpos], dtype=float)

    def ee_pos(self) -> np.ndarray:
        return self.data.site_xpos[self.ee_sid].copy()

    def gripper_q(self) -> float:
        return 0.5 * sum(float(self.data.qpos[a]) for a in self.finger_qpos)

    def reset_pose(
        self,
        bx: float,
        by: float,
        bth: float,
        arm_q: Optional[np.ndarray] = None,
        grip: float = GRIP_OPEN,
    ) -> np.ndarray:
        q = GOOGLE_DOWN_SEED.copy() if arm_q is None else np.asarray(arm_q, dtype=float).copy()
        for adr, val in zip(self.base_qpos, (bx, by, bth)):
            self.data.qpos[adr] = val
        for adr, val in zip(self.arm_qpos, q):
            self.data.qpos[adr] = val
        for adr in self.finger_qpos:
            self.data.qpos[adr] = grip
        self.data.qvel[:] = 0.0
        for aid, val in zip(self.base_aids, (bx, by, bth)):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, q):
            self.data.ctrl[aid] = val
        for aid in self.grip_aids:
            self.data.ctrl[aid] = grip
        mujoco.mj_forward(self.model, self.data)
        return np.concatenate([[bx, by, bth], q, [grip]])

    def _solve_once(
        self,
        bx: float,
        by: float,
        bth: float,
        target_pos: np.ndarray,
        target_mat: np.ndarray,
        start_q: np.ndarray,
        iters: int,
        damping: float,
        rot_weight: float,
    ) -> Tuple[np.ndarray, float, float]:
        ikd = self._ik_data
        ikd.qpos[:] = self.data.qpos
        for adr, val in zip(self.base_qpos, (bx, by, bth)):
            ikd.qpos[adr] = val
        q = np.clip(np.asarray(start_q, dtype=float).copy(), self.arm_low, self.arm_high)
        err_pos_n = 1.0
        err_rot_n = 1.0
        for _ in range(iters):
            for adr, val in zip(self.arm_qpos, q):
                ikd.qpos[adr] = val
            mujoco.mj_kinematics(self.model, ikd)
            mujoco.mj_comPos(self.model, ikd)
            cur_p = ikd.site_xpos[self.ee_sid]
            cur_r = ikd.site_xmat[self.ee_sid].reshape(3, 3)
            e_p = target_pos - cur_p
            e_r = _rot_err_world(target_mat, cur_r)
            err_pos_n = float(np.linalg.norm(e_p))
            err_rot_n = float(np.linalg.norm(e_r))
            if err_pos_n < 0.001 and err_rot_n < 0.008:
                break
            mujoco.mj_jacSite(self.model, ikd, self.jacp, self.jacr, self.ee_sid)
            J = np.vstack([self.jacp[:, self.arm_dof], rot_weight * self.jacr[:, self.arm_dof]])
            err = np.concatenate([e_p, rot_weight * e_r])
            JJt = J @ J.T + (damping ** 2) * np.eye(6)
            dq = J.T @ np.linalg.solve(JJt, err)
            J_pinv = J.T @ np.linalg.solve(JJt, np.eye(6))
            null_proj = np.eye(7) - J_pinv @ J
            step = dq + null_proj @ (0.06 * (GOOGLE_DOWN_SEED - q))
            max_s = float(np.max(np.abs(step)))
            if max_s > 0.25:
                step *= 0.25 / max_s
            q = np.clip(q + step, self.arm_low, self.arm_high)
        return q, err_pos_n, err_rot_n

    def solve_ik(
        self,
        bx: float,
        by: float,
        bth: float,
        target_pos: np.ndarray,
        target_mat: np.ndarray,
        seed_q: Optional[np.ndarray] = None,
        iters: int = 90,
        damping: float = 0.02,
        rot_weight: float = 0.55,
    ) -> Tuple[np.ndarray, float, float]:
        """DLS Jacobian IK with exact quaternion rotation error and GOOGLE_DOWN_SEED fallback."""
        target_pos = np.asarray(target_pos, dtype=float)
        start_q = self.arm_q() if seed_q is None else np.asarray(seed_q, dtype=float)
        q, ep, er = self._solve_once(bx, by, bth, target_pos, target_mat, start_q, iters, damping, rot_weight)
        if ep > 0.005 or er > 0.05:
            q2, ep2, er2 = self._solve_once(
                bx, by, bth, target_pos, target_mat, GOOGLE_DOWN_SEED, max(iters, 100), damping, rot_weight
            )
            if (ep2 + 0.05 * er2) < (ep + 0.05 * er):
                return q2, ep2, er2
        return q, ep, er

    def apply_slewed_cmd(
        self,
        cur_cmd: np.ndarray,
        target_cmd: np.ndarray,
        dt: float,
        max_base_v: float = 1.25,
        max_yaw_v: float = 3.2,
        max_arm_v: float = 2.6,
        max_grip_v: float = 4.0,
    ) -> np.ndarray:
        """Slews [bx, by, bth, j0..j6, grip] and writes ctrl targets."""
        nxt = cur_cmd.copy()
        dxy = target_cmd[:2] - cur_cmd[:2]
        dist = float(np.linalg.norm(dxy))
        if dist > max_base_v * dt:
            nxt[:2] = cur_cmd[:2] + dxy * (max_base_v * dt / dist)
        else:
            nxt[:2] = target_cmd[:2]
        dyaw = (target_cmd[2] - cur_cmd[2] + np.pi) % (2.0 * np.pi) - np.pi
        nxt[2] = cur_cmd[2] + float(np.clip(dyaw, -max_yaw_v * dt, max_yaw_v * dt))
        darm = target_cmd[3:10] - cur_cmd[3:10]
        nxt[3:10] = cur_cmd[3:10] + np.clip(darm, -max_arm_v * dt, max_arm_v * dt)
        dg = target_cmd[10] - cur_cmd[10]
        nxt[10] = float(np.clip(cur_cmd[10] + np.clip(dg, -max_grip_v * dt, max_grip_v * dt), 0.01, 1.3))
        for aid, val in zip(self.base_aids, nxt[:3]):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, nxt[3:10]):
            self.data.ctrl[aid] = val
        for aid in self.grip_aids:
            self.data.ctrl[aid] = nxt[10]
        return nxt
