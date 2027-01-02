"""Reusable Franka Emika Panda + Wonik Allegro Hand (16-DoF dexterous) on wheeled mobile pedestal."""

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Optional, Tuple

import mujoco
import numpy as np

PANDA_DOWN_SEED = np.array([0.0, 0.15, 0.0, -1.95, 0.0, 2.10, 0.785], dtype=float)

# Allegro right hand joint order (16 DoF):
# [ffj0..3, mfj0..3, rfj0..3, thj0..3]
ALLEGRO_JOINT_NAMES = (
    "ffj0", "ffj1", "ffj2", "ffj3",
    "mfj0", "mfj1", "mfj2", "mfj3",
    "rfj0", "rfj1", "rfj2", "rfj3",
    "thj0", "thj1", "thj2", "thj3",
)

# Dexterous postures tuned via analytical capsule kinematics at palm pitch=-1.28 rad (zero welds).
ALLEGRO_OPEN = np.array([
    0.0, 0.35, 0.40, 0.20,
    0.0, 0.35, 0.40, 0.20,
    0.0, 0.35, 0.40, 0.20,
    1.35, 0.15, 0.10, 0.10,
], dtype=float)

ALLEGRO_RELEASE = np.array([
    0.0, -0.10, -0.10, -0.10,
    0.0, -0.10, -0.10, -0.10,
    0.0, -0.10, -0.10, -0.10,
    0.30, -0.05, -0.10, -0.10,
], dtype=float)

ALLEGRO_GRASP = np.array([
    0.0, 1.28, 1.05, 0.72,
    0.0, 1.28, 1.05, 0.72,
    0.0, 1.28, 1.05, 0.72,
    1.38, 1.08, 1.15, 1.00,
], dtype=float)

ALLEGRO_PINCH_TIGHT = np.array([
    0.0, 1.32, 1.08, 0.76,
    0.0, 1.32, 1.08, 0.76,
    0.0, 1.32, 1.08, 0.76,
    1.38, 1.12, 1.22, 1.08,
], dtype=float)

ALLEGRO_FIST = np.array([
    0.0, 1.48, 1.30, 0.90,
    0.0, 1.48, 1.30, 0.90,
    0.0, 1.48, 1.30, 0.90,
    1.35, 0.90, 1.20, 0.95,
], dtype=float)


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
    """Target world rotation for Panda grasp_site (Z-axis straight down when pitch=roll=0)."""
    r_down = np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]], dtype=float)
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


def _rewrite_allegro_tree(elem: ET.Element, class_map: Dict[str, str], mesh_map: Dict[str, str]) -> None:
    cls = elem.get("class")
    if cls in class_map:
        elem.set("class", class_map[cls])
    cc = elem.get("childclass")
    if cc in class_map:
        elem.set("childclass", class_map[cc])
    mesh = elem.get("mesh")
    if mesh in mesh_map:
        elem.set("mesh", mesh_map[mesh])
    mat = elem.get("material")
    if mat in ("black", "white"):
        elem.set("material", f"alg_{mat}")
    for child in elem:
        _rewrite_allegro_tree(child, class_map, mesh_map)


def load_panda_allegro_xml_root(
    panda_xml: Path,
    allegro_xml: Path,
    base_x_range: Tuple[float, float] = (-2.2, 2.2),
    base_y_range: Tuple[float, float] = (-2.2, 2.2),
    pedestal_z: float = 0.34,
    timestep: float = 0.002,
    grasp_site_pos: str = "-0.032 0.000 0.160",
    palm_pitch: float = -1.28,
) -> Tuple[ET.Element, Path]:
    """Composes Franka Panda (nohand) + Wonik Allegro Hand (right) on a compact wheeled mobile pedestal."""
    if not panda_xml.is_file() or not allegro_xml.is_file():
        raise FileNotFoundError("Missing Panda/Allegro models in downloads/. Run: python env/get_robot.py")

    panda_assets = panda_xml.parent / "assets"
    allegro_assets = allegro_xml.parent / "assets"

    root = ET.parse(panda_xml).getroot()
    comp = root.find("compiler")
    if "meshdir" in comp.attrib:
        del comp.attrib["meshdir"]
    comp.set("angle", "radian")
    comp.set("autolimits", "true")

    asset_el = root.find("asset")
    for m in asset_el.findall("mesh"):
        f = m.get("file")
        if f and not f.startswith("/"):
            m.set("file", str(panda_assets / f))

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

    # Parse Allegro right_hand.xml and isolate defaults/materials/meshes with prefix "alg_".
    aroot = ET.parse(allegro_xml).getroot()
    default_el = root.find("default")
    class_map: Dict[str, str] = {}

    alg_root_def = aroot.find("default/default[@class='allegro_right']")
    for d in alg_root_def.iter("default"):
        old_c = d.get("class")
        class_map[old_c] = f"alg_{old_c}"
        d.set("class", class_map[old_c])
    # Tune actuator strength, armature, damping, and capsule fingertip friction/condim for dt=0.002 parity.
    pos_def = alg_root_def.find("position")
    pos_def.set("kp", "5.0")
    pos_def.set("kv", "0.40")
    pos_def.set("forcerange", "-2.5 2.5")
    jnt_def = alg_root_def.find("joint")
    jnt_def.set("damping", "0.40")
    jnt_def.set("armature", "0.01")
    geom_def = alg_root_def.find("geom")
    geom_def.set("solref", "0.008 1")
    geom_def.set("friction", "0.9 0.01 0.002")

    mesh_map: Dict[str, str] = {}
    for mat in aroot.find("asset").findall("material"):
        mat.set("name", f"alg_{mat.get('name')}")
        asset_el.append(mat)
    for m in aroot.find("asset").findall("mesh"):
        f = m.get("file")
        orig_name = m.get("name") or Path(f).stem
        new_name = f"alg_{orig_name}"
        mesh_map[orig_name] = new_name
        m.set("name", new_name)
        if f and not f.startswith("/"):
            m.set("file", str(allegro_assets / f))
        asset_el.append(m)

    # Fix internal mesh/material refs inside allegro default block.
    for elem in alg_root_def.iter():
        mat = elem.get("material")
        if mat in ("black", "white"):
            elem.set("material", f"alg_{mat}")
        mesh = elem.get("mesh")
        if mesh in mesh_map:
            elem.set("mesh", mesh_map[mesh])
    for cls_name in ("alg_fingertip_collision", "alg_thumbtip_collision"):
        d_el = alg_root_def.find(f".//default[@class='{cls_name}']/geom")
        if d_el is not None:
            d_el.set("condim", "4")
            d_el.set("friction", "1.6 0.02 0.005")
            d_el.set("solref", "0.008 1")
    default_el.append(alg_root_def)

    # Wrap Panda link0 on a compact wheeled mobile pedestal (0.42 x 0.42 m).
    world = root.find("worldbody")
    link0 = world.find("body[@name='link0']")
    world.remove(link0)
    base_body = ET.SubElement(world, "body", name="mobile_base", pos="0 0 0")
    ET.SubElement(base_body, "joint", name="base_x", type="slide", axis="1 0 0",
                  range=f"{base_x_range[0]:.3f} {base_x_range[1]:.3f}", damping="80")
    ET.SubElement(base_body, "joint", name="base_y", type="slide", axis="0 1 0",
                  range=f"{base_y_range[0]:.3f} {base_y_range[1]:.3f}", damping="80")
    ET.SubElement(base_body, "joint", name="base_yaw", type="hinge", axis="0 0 1",
                  limited="false", damping="40")

    ET.SubElement(base_body, "geom", name="pedestal_col", type="box", pos="0 0 0.19",
                  size="0.21 0.21 0.15", rgba="0.20 0.22 0.25 1", mass="55")
    ET.SubElement(base_body, "geom", name="pedestal_deck", type="box", pos="0 0 0.335",
                  size="0.215 0.215 0.012", rgba="0.34 0.37 0.40 1", contype="0", conaffinity="0", group="2", mass="0")
    ET.SubElement(base_body, "geom", name="pedestal_bumper", type="box", pos="0 0 0.075",
                  size="0.222 0.222 0.025", rgba="0.11 0.12 0.13 1", contype="0", conaffinity="0", group="2", mass="0")
    for sx, sy, wname in ((-0.16, -0.17, "rl"), (-0.16, 0.17, "rr"), (0.16, -0.17, "fl"), (0.16, 0.17, "fr")):
        ET.SubElement(base_body, "geom", name=f"pedestal_wheel_{wname}", type="cylinder",
                      pos=f"{sx} {sy} 0.04", euler="1.5708 0 0", size="0.04 0.018",
                      rgba="0.10 0.10 0.12 1", contype="0", conaffinity="0", group="2", mass="0")
    ET.SubElement(base_body, "geom", name="pedestal_mast", type="cylinder", pos="-0.16 0.20 0.79",
                  size="0.015 0.455", rgba="0.18 0.19 0.21 1", contype="0", conaffinity="0", group="2", mass="0")
    ET.SubElement(base_body, "geom", name="pedestal_cam_bar", type="box", pos="-0.15 0.20 1.25",
                  size="0.025 0.048 0.020", rgba="0.12 0.13 0.15 1", contype="0", conaffinity="0", group="2", mass="0")
    ET.SubElement(base_body, "camera", name="head_camera", pos="-0.10 0.24 1.30",
                  xyaxes="-0.3610 -0.9326 0.0000 0.6937 -0.2685 0.6683", fovy="58")

    link0.set("pos", f"0 0 {pedestal_z:.4f}")
    base_body.append(link0)

    # Mount wrist camera on attachment frame clear of link7 looking directly across the Allegro palm pocket.
    link7 = root.find(".//body[@name='link7']")
    attach = link7.find("body[@name='attachment']")
    old_site = attach.find("site[@name='attachment_site']")
    if old_site is not None:
        attach.remove(old_site)
    ET.SubElement(attach, "camera", name="wrist_camera", pos="-0.032 -0.22 0.04",
                  xyaxes="-1.0000 0.0000 0.0000 0.0000 0.4789 -0.8779", fovy="62")

    palm = aroot.find("worldbody/body[@name='palm']")
    _rewrite_allegro_tree(palm, class_map, mesh_map)
    if "quat" in palm.attrib:
        del palm.attrib["quat"]
    palm.set("pos", "-0.055 0.005 0.080")
    palm.set("euler", f"0 {palm_pitch:.4f} 0")
    attach.append(palm)
    ET.SubElement(attach, "site", name="grasp_site", pos=grasp_site_pos, size="0.005", rgba="0.2 0.8 0.2 0.3", group="4")

    # Enable onboard arm gravity compensation (real Franka Panda controller; never on world props).
    for b in link0.iter("body"):
        b.set("gravcomp", "1")

    contact_el = root.find("contact")
    for exc in aroot.find("contact").findall("exclude"):
        contact_el.append(exc)
    ET.SubElement(contact_el, "exclude", body1="mobile_base", body2="link0")
    ET.SubElement(contact_el, "exclude", body1="link7", body2="palm")

    act_el = root.find("actuator")
    act_el.insert(0, ET.Element("position", name="act_yaw", joint="base_yaw", kp="900", kv="140", forcerange="-200 200"))
    act_el.insert(0, ET.Element("position", name="act_y", joint="base_y", kp="3200", kv="480", forcerange="-700 700"))
    act_el.insert(0, ET.Element("position", name="act_x", joint="base_x", kp="3200", kv="480", forcerange="-700 700"))
    for act in aroot.find("actuator").findall("position"):
        cls = act.get("class")
        if cls in class_map:
            act.set("class", class_map[cls])
        act_el.append(act)

    kf = root.find("keyframe")
    if kf is not None:
        root.remove(kf)

    return root, panda_assets


class PandaAllegroRig:
    """DLS-IK controller for wheeled Franka Panda + 16-DoF Wonik Allegro dexterous hand."""

    BASE_JOINTS = ("base_x", "base_y", "base_yaw")
    ARM_JOINTS = ("joint1", "joint2", "joint3", "joint4", "joint5", "joint6", "joint7")

    def __init__(self, model: mujoco.MjModel, data: mujoco.MjData):
        self.model = model
        self.data = data
        self._ik_data = mujoco.MjData(model)

        self.grasp_sid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "grasp_site")
        self.base_jids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in self.BASE_JOINTS]
        self.arm_jids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in self.ARM_JOINTS]
        self.hand_jids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in ALLEGRO_JOINT_NAMES]

        self.base_qpos = np.array([model.jnt_qposadr[j] for j in self.base_jids], dtype=int)
        self.arm_qpos = np.array([model.jnt_qposadr[j] for j in self.arm_jids], dtype=int)
        self.hand_qpos = np.array([model.jnt_qposadr[j] for j in self.hand_jids], dtype=int)
        self.arm_dof = np.array([model.jnt_dofadr[j] for j in self.arm_jids], dtype=int)
        self.arm_low = np.array([model.jnt_range[j, 0] for j in self.arm_jids])
        self.arm_high = np.array([model.jnt_range[j, 1] for j in self.arm_jids])

        self.base_aids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in ("act_x", "act_y", "act_yaw")]
        self.arm_aids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"actuator{i}") for i in range(1, 8)]
        hand_act_names = (
            "ffa0", "ffa1", "ffa2", "ffa3",
            "mfa0", "mfa1", "mfa2", "mfa3",
            "rfa0", "rfa1", "rfa2", "rfa3",
            "tha0", "tha1", "tha2", "tha3",
        )
        self.hand_aids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in hand_act_names]

        base_bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "mobile_base")
        palm_bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "palm")
        self.robot_bodies = set()
        self.hand_bodies = set()
        for bid in range(model.nbody):
            cur = bid
            while cur > 0:
                if cur == palm_bid:
                    self.hand_bodies.add(bid)
                if cur == base_bid:
                    self.robot_bodies.add(bid)
                    break
                cur = int(model.body_parentid[cur])
        self.robot_geoms = {gi for gi in range(model.ngeom) if int(model.geom_bodyid[gi]) in self.robot_bodies}
        self.hand_geoms = {gi for gi in range(model.ngeom) if int(model.geom_bodyid[gi]) in self.hand_bodies}

        self.jacp = np.zeros((3, model.nv), dtype=float)
        self.jacr = np.zeros((3, model.nv), dtype=float)

    def is_robot_geom(self, gid: int) -> bool:
        return int(gid) in self.robot_geoms

    def is_gripper_geom(self, gid: int) -> bool:
        return int(gid) in self.hand_geoms

    def base_pose(self) -> np.ndarray:
        return np.array([float(self.data.qpos[a]) for a in self.base_qpos], dtype=float)

    def arm_q(self) -> np.ndarray:
        return np.array([float(self.data.qpos[a]) for a in self.arm_qpos], dtype=float)

    def hand_q(self) -> np.ndarray:
        return np.array([float(self.data.qpos[a]) for a in self.hand_qpos], dtype=float)

    def ee_pos(self) -> np.ndarray:
        return self.data.site_xpos[self.grasp_sid].copy()

    def reset_pose(
        self,
        bx: float,
        by: float,
        bth: float,
        arm_q: Optional[np.ndarray] = None,
        hand_q: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        aq = PANDA_DOWN_SEED.copy() if arm_q is None else np.asarray(arm_q, dtype=float).copy()
        hq = ALLEGRO_OPEN.copy() if hand_q is None else np.asarray(hand_q, dtype=float).copy()
        for adr, val in zip(self.base_qpos, (bx, by, bth)):
            self.data.qpos[adr] = val
        for adr, val in zip(self.arm_qpos, aq):
            self.data.qpos[adr] = val
        for adr, val in zip(self.hand_qpos, hq):
            self.data.qpos[adr] = val
        self.data.qvel[:] = 0.0
        for aid, val in zip(self.base_aids, (bx, by, bth)):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, aq):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, hq):
            self.data.ctrl[aid] = val
        mujoco.mj_forward(self.model, self.data)
        return np.concatenate([[bx, by, bth], aq, hq])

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
        q = np.asarray(start_q, dtype=float).copy()
        err_pos_n = 1.0
        err_rot_n = 1.0
        for _ in range(iters):
            for adr, val in zip(self.arm_qpos, q):
                ikd.qpos[adr] = val
            mujoco.mj_kinematics(self.model, ikd)
            mujoco.mj_comPos(self.model, ikd)
            cur_p = ikd.site_xpos[self.grasp_sid]
            cur_r = ikd.site_xmat[self.grasp_sid].reshape(3, 3)
            e_p = target_pos - cur_p
            e_r = _rot_err_world(target_mat, cur_r)
            err_pos_n = float(np.linalg.norm(e_p))
            err_rot_n = float(np.linalg.norm(e_r))
            if err_pos_n < 0.001 and err_rot_n < 0.008:
                break
            mujoco.mj_jacSite(self.model, ikd, self.jacp, self.jacr, self.grasp_sid)
            J = np.vstack([self.jacp[:, self.arm_dof], rot_weight * self.jacr[:, self.arm_dof]])
            err = np.concatenate([e_p, rot_weight * e_r])
            JJt = J @ J.T + (damping ** 2) * np.eye(6)
            dq = J.T @ np.linalg.solve(JJt, err)
            J_pinv = J.T @ np.linalg.solve(JJt, np.eye(6))
            null_proj = np.eye(7) - J_pinv @ J
            step = dq + null_proj @ (0.06 * (PANDA_DOWN_SEED - q))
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
        """DLS Jacobian IK for Franka Panda with automatic PANDA_DOWN_SEED singularity fallback."""
        target_pos = np.asarray(target_pos, dtype=float)
        start_q = self.arm_q() if seed_q is None else np.asarray(seed_q, dtype=float)
        q, ep, er = self._solve_once(bx, by, bth, target_pos, target_mat, start_q, iters, damping, rot_weight)
        if ep > 0.005 or er > 0.05:
            q2, ep2, er2 = self._solve_once(
                bx, by, bth, target_pos, target_mat, PANDA_DOWN_SEED, max(iters, 80), damping, rot_weight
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
        max_hand_v: float = 5.5,
    ) -> np.ndarray:
        nxt = cur_cmd.copy()
        dxy = target_cmd[:2] - cur_cmd[:2]
        dist = float(np.linalg.norm(dxy))
        if dist > max_base_v * dt:
            nxt[:2] = cur_cmd[:2] + dxy * (max_base_v * dt / dist)
        else:
            nxt[:2] = target_cmd[:2]
        dyaw = (target_cmd[2] - cur_cmd[2] + np.pi) % (2.0 * np.pi) - np.pi
        nxt[2] = cur_cmd[2] + float(np.clip(dyaw, -max_yaw_v * dt, max_yaw_v * dt))
        nxt[3:10] = cur_cmd[3:10] + np.clip(target_cmd[3:10] - cur_cmd[3:10], -max_arm_v * dt, max_arm_v * dt)
        nxt[10:26] = cur_cmd[10:26] + np.clip(target_cmd[10:26] - cur_cmd[10:26], -max_hand_v * dt, max_hand_v * dt)
        for aid, val in zip(self.base_aids, nxt[:3]):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, nxt[3:10]):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, nxt[10:26]):
            self.data.ctrl[aid] = val
        return nxt
