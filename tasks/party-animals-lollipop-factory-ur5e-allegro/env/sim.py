"""Pure-physics MuJoCo 4.2.0 simulation runtime for Wheeled UR5e + Wonik Allegro Hand.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Objects move
solely through real multi-finger MuJoCo contacts and friction (bilateral thumb
+ finger contact detection: `thumb_con >= 1` and `finger_con >= 1`, zero weld
constraints, zero gluing, zero teleportation). All plans share the exact same
low-level skills (`drive_to`, `grasp_candy`, `throw_chute_lever`, `deposit_candy`,
`wait_seconds`) and identical scene, layout, rules, seeds, and scoring as Robot 1.
"""

from __future__ import annotations

import gzip
import json
import math
import pathlib

import mujoco
import numpy as np

from env.detect import (
    ChuteDepositMonitor,
    FloorShoveMonitor,
    Held,
    ThrowMonitor,
    line_of_sight_blocked,
)
from env.layout import (
    CHUTE_HALF_X,
    CHUTE_HALF_Y,
    LEVER_BASE_Z,
    LEVER_LEN,
    RIVAL_TURF_Y_HALF,
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    occluder_boxes,
    rival_patrol_pose,
    shortest_path_2d,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

# Universal Robots UR5e 6-DOF arm joints & actuators
ARM_JNAMES = [
    "shoulder_pan_joint",
    "shoulder_lift_joint",
    "elbow_joint",
    "wrist_1_joint",
    "wrist_2_joint",
    "wrist_3_joint",
]
ARM_ANAMES = [
    "shoulder_pan",
    "shoulder_lift",
    "elbow",
    "wrist_1",
    "wrist_2",
    "wrist_3",
]

# Wonik Allegro 16-DOF 4-finger right hand actuators & joints
AL_ANAMES = [
    "ffa0", "ffa1", "ffa2", "ffa3",
    "mfa0", "mfa1", "mfa2", "mfa3",
    "rfa0", "rfa1", "rfa2", "rfa3",
    "tha0", "tha1", "tha2", "tha3",
]
AL_JNAMES = [n.replace("a", "j") for n in AL_ANAMES]

# Canonical UR5e joint configurations in one continuous elbow-up branch (grip_site tucked high at z=0.86 / 0.78 m)
Q_HOME = np.array([2.310, -2.180, 2.050, 3.260, -0.740, 1.571], dtype=float)
Q_CARRY = np.array([2.310, -2.174, 2.303, 3.012, -0.739, 1.571], dtype=float)

# Allegro 16-DOF postures (204 mm open aperture, 8.6 mm closed pinch; pure contact friction)
Q_AL_OPEN = np.array(
    [0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 1.25, 0.05, 0.05, 0.05],
    dtype=float,
)
Q_AL_CLOSE = np.array(
    [0.0, 1.54, 1.52, 1.44, 0.0, 1.54, 1.52, 1.44, 0.0, 1.54, 1.52, 1.44, 1.39, 0.16, 1.52, 1.46],
    dtype=float,
)
Q_AL_RELEASE_1 = np.array(
    [0.0, 0.85, 0.78, 0.65, 0.0, 0.85, 0.78, 0.65, 0.0, 0.85, 0.78, 0.65, 1.34, 0.14, 1.05, 0.90],
    dtype=float,
)
Q_AL_RELEASE_2 = np.array(
    [0.0, 0.25, 0.20, 0.15, 0.0, 0.25, 0.20, 0.15, 0.0, 0.25, 0.20, 0.15, 1.26, 0.06, 0.30, 0.20],
    dtype=float,
)
Q_AL_FIST = np.array(
    [0.0, 1.35, 1.45, 1.25, 0.0, 1.35, 1.45, 1.25, 0.0, 1.35, 1.45, 1.25, 1.35, 0.55, 1.20, 1.10],
    dtype=float,
)

# Identical physical base motion limits shared by every plan
BASE_MAX_SPEED_FREE = 1.80
BASE_MAX_SPEED_LOADED = 1.28
BASE_MAX_YAW_FREE = 2.15
BASE_MAX_YAW_LOADED = 1.10
BASE_MAX_ACCEL = 3.2
BASE_MAX_ANG_ACCEL = 3.6

RIVAL_CHASE_SPEED = 2.10
RIVAL_PATROL_GAIN = 3.0
RIVAL_YAW_RATE = 4.5


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _hand_down_mat(yaw: float) -> np.ndarray:
    """Right-handed SO(3) top-down hand frame: palm +X DOWN (-Z), 3 fingers (+Z) along yaw, thumb (-Z) along -yaw."""
    return _rot_z(yaw) @ np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])


class LollipopFactoryEnv:
    """MuJoCo 4.2.0 runtime environment for Party Animals: Lollipop Factory (UR5e + Allegro)."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_direct = static_obstacles(layout, include_racks=True, include_rival_turf=False)
        self._obs_safe = static_obstacles(layout, include_racks=True, include_rival_turf=True)
        self._occluders = occluder_boxes(layout)

        candies = list(layout["candies"])
        self._grasp_held = {c["name"]: Held(start_s=0.05, end_s=0.14) for c in candies}
        self._deposit_monitors = {
            c["name"]: ChuteDepositMonitor(
                hold_s=float(game.number["chute_settle_hold_s"]),
                chute_half_x=CHUTE_HALF_X + 0.05,
                chute_half_y=CHUTE_HALF_Y + 0.05,
            )
            for c in candies
        }
        self._shove_monitors = {
            c["name"]: FloorShoveMonitor(max_slide_m=float(game.number["floor_shove_dist_m"]))
            for c in candies
        }
        self._throw_monitors = {
            c["name"]: ThrowMonitor(min_horiz_speed_mps=float(game.number["throw_speed_mps"]))
            for c in candies
        }
        self._lever_held = Held(start_s=float(game.number["lever_hold_s"]), end_s=0.10)
        self._tackle_held = Held(start_s=float(game.number["rival_tackle_hold_s"]), end_s=0.08)

        self.held_candy: str | None = None
        self.rival_chasing = False
        self._current_action = "idle"
        self._speed_hint = 1
        self._base_vel_cmd = np.zeros(3, dtype=float)
        self._arm_q_cmd = Q_HOME.copy()
        self._hand_q_cmd = Q_AL_OPEN.copy()
        self._step_count = 0
        self._renderer_cache: dict[tuple[int, int], mujoco.Renderer] = {}

        self._record_fp = None
        self._record_path = pathlib.Path(record_path) if record_path else None
        if self._record_path is not None:
            self._record_path.parent.mkdir(parents=True, exist_ok=True)
            self._record_fp = gzip.open(self._record_path, "wt", encoding="utf-8")

        self.start_state: dict = {}
        self.reset()

    def _bind_ids(self) -> None:
        m = self.model
        obj = mujoco.mjtObj
        self._jnt = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_JOINT, name)
        self._body = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_BODY, name)
        self._site = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_SITE, name)
        self._geom = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_GEOM, name)
        self._act = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_ACTUATOR, name)
        self._mat = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_MATERIAL, name)

        self.base_jids = [self._jnt("base_x"), self._jnt("base_y"), self._jnt("base_yaw")]
        self.base_qadr = [int(m.jnt_qposadr[j]) for j in self.base_jids]
        self.base_dadr = [int(m.jnt_dofadr[j]) for j in self.base_jids]
        self.base_aids = [self._act("act_base_x"), self._act("act_base_y"), self._act("act_base_yaw")]

        self.rival_jids = [self._jnt("rival_x"), self._jnt("rival_y"), self._jnt("rival_yaw")]
        self.rival_qadr = [int(m.jnt_qposadr[j]) for j in self.rival_jids]
        self.rival_dadr = [int(m.jnt_dofadr[j]) for j in self.rival_jids]
        self.rival_aids = [self._act("act_rival_x"), self._act("act_rival_y"), self._act("act_rival_yaw")]
        self.rival_bid = self._body("rival_brawler")
        self.rival_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == self.rival_bid and m.geom_contype[g] > 0}
        self.rival_beacon_gid = self._geom("rival_beacon")
        self.rival_ring_gid = self._geom("rival_hazard_ring")

        # 6-DOF UR5e arm
        self.arm_jids = [self._jnt(n) for n in ARM_JNAMES]
        self.arm_qadr = [int(m.jnt_qposadr[j]) for j in self.arm_jids]
        self.arm_dadr = [int(m.jnt_dofadr[j]) for j in self.arm_jids]
        self.arm_aids = [self._act(n) for n in ARM_ANAMES]
        self.arm_lo = np.array([m.jnt_range[j, 0] + 0.02 for j in self.arm_jids])
        self.arm_hi = np.array([m.jnt_range[j, 1] - 0.02 for j in self.arm_jids])

        # 16-DOF Wonik Allegro hand
        self.hand_jids = [self._jnt(n) for n in AL_JNAMES]
        self.hand_qadr = [int(m.jnt_qposadr[j]) for j in self.hand_jids]
        self.hand_aids = [self._act(n) for n in AL_ANAMES]
        self.hand_lo = np.array([m.jnt_range[j, 0] for j in self.hand_jids])
        self.hand_hi = np.array([m.jnt_range[j, 1] for j in self.hand_jids])

        self.grip_sid = self._site("grip_site")
        self.palm_bid = self._body("palm")
        self.th_tip_bid = self._body("th_tip")
        self.mf_tip_bid = self._body("mf_tip")
        self.robot_bid = self._body("robot_base")

        # Robot body & bilateral multi-finger geom sets for real contact detection (ZERO welds!)
        self.robot_gids = set()
        for b in range(m.nbody):
            cur = b
            is_rob = False
            while cur > 0:
                if cur == self.robot_bid:
                    is_rob = True
                    break
                cur = int(m.body_parentid[cur])
            if is_rob:
                for g in range(m.ngeom):
                    if m.geom_bodyid[g] == b and m.geom_contype[g] > 0:
                        self.robot_gids.add(g)

        self.thumb_gids = {
            g
            for g in range(m.ngeom)
            if (mujoco.mj_id2name(m, obj.mjOBJ_BODY, m.geom_bodyid[g]) or "").startswith("th_")
            and m.geom_contype[g] > 0
        }
        self.finger_gids = {
            g
            for g in range(m.ngeom)
            if (mujoco.mj_id2name(m, obj.mjOBJ_BODY, m.geom_bodyid[g]) or "").startswith(("ff_", "mf_", "rf_"))
            and m.geom_contype[g] > 0
        }

        # Trapdoor leaves & lever IDs
        self.lever_jid = self._jnt("chute_lever_hinge")
        self.lever_qadr = int(m.jnt_qposadr[self.lever_jid])
        self.lever_tip_sid = self._site("chute_lever_tip")
        self.signal_lamp_gid = self._geom("trapdoor_signal_lamp")
        self.trapdoor_l_aid = self._act("act_trapdoor_l")
        self.trapdoor_r_aid = self._act("act_trapdoor_r")
        self.trapdoor_l_qadr = int(m.jnt_qposadr[self._jnt("trapdoor_l_hinge")])
        self.trapdoor_r_qadr = int(m.jnt_qposadr[self._jnt("trapdoor_r_hinge")])

        self._mat_led_closed = self._mat("led_closed")
        self._mat_led_open = self._mat("led_open")
        self._mat_rival_beacon_patrol = self._mat("rival_beacon_patrol")
        self._mat_rival_beacon_alert = self._mat("rival_beacon_alert")
        self._mat_rival_ring_patrol = self._mat("rival_ring_patrol")
        self._mat_rival_ring_alert = self._mat("rival_ring_alert")

        self.candy_info: dict[str, dict] = {}
        for c in self.layout["candies"]:
            name = c["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.candy_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "handle_sid": self._site(f"{name}_handle"),
                "kind": c["kind"],
                "points": float(c["points"]),
                "spec": c,
            }

    def reset(self) -> dict:
        """Reset MuJoCo state deterministically from `self.layout` and return rounded `start` dict."""
        m, d = self.model, self.data
        mujoco.mj_resetData(m, d)

        rx, ry = self.layout["robot_start"]["pos"]
        ryaw = self.layout["robot_start"]["yaw"]
        d.qpos[self.base_qadr[0]] = rx
        d.qpos[self.base_qadr[1]] = ry
        d.qpos[self.base_qadr[2]] = ryaw

        rvx, rvy, rvyaw = rival_patrol_pose(self.layout, 0.0)
        d.qpos[self.rival_qadr[0]] = rvx
        d.qpos[self.rival_qadr[1]] = rvy
        d.qpos[self.rival_qadr[2]] = rvyaw

        for adr, val in zip(self.arm_qadr, Q_HOME):
            d.qpos[adr] = val
        for adr, val in zip(self.hand_qadr, Q_AL_OPEN):
            d.qpos[adr] = val

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, Q_AL_OPEN):
            d.ctrl[aid] = val
        d.ctrl[self.trapdoor_l_aid] = 0.0
        d.ctrl[self.trapdoor_r_aid] = 0.0
        mujoco.mj_forward(m, d)

        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

        self.start_state = {
            "bypass_side": int(self.layout["bypass_side"]),
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "rival": [round(float(d.qpos[a]), 3) for a in self.rival_qadr],
            "divider": [round(v, 3) for v in self.layout["divider"]["pos"]],
            "chute": [round(v, 3) for v in self.layout["chute"]["pos"]],
            "lever": [round(v, 3) for v in self.layout["lever"]["pos"]],
            "candies": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in sorted(self.candy_info.items())
            },
        }
        self._write_record_frame()
        return self.start_state

    def close(self) -> None:
        if self._record_fp is not None:
            self._record_fp.close()
            self._record_fp = None
        for r in self._renderer_cache.values():
            r.close()
        self._renderer_cache.clear()

    # ------------------------------------------------------------------
    # State readers
    # ------------------------------------------------------------------
    def robot_xy(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.base_qadr[0]]), float(self.data.qpos[self.base_qadr[1]]))

    def robot_yaw(self) -> float:
        return float(self.data.qpos[self.base_qadr[2]])

    def robot_speed(self) -> float:
        return math.hypot(float(self.data.qvel[self.base_dadr[0]]), float(self.data.qvel[self.base_dadr[1]]))

    def finger_aperture_m(self) -> float:
        """Euclidean distance (m) between Allegro thumb tip and middle fingertip."""
        p_th = self.data.xpos[self.th_tip_bid]
        p_mf = self.data.xpos[self.mf_tip_bid]
        return float(np.linalg.norm(p_th - p_mf))

    def rival_xy(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.rival_qadr[0]]), float(self.data.qpos[self.rival_qadr[1]]))

    def rival_yaw(self) -> float:
        return float(self.data.qpos[self.rival_qadr[2]])

    def candy_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.candy_info[name]["bid"]].copy()

    def candy_yaw(self, name: str) -> float:
        R = self.data.xmat[self.candy_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def lever_angle(self) -> float:
        return float(self.data.qpos[self.lever_qadr])

    def trapdoor_physically_open(self) -> bool:
        return (
            self.game.trapdoor_open
            and float(self.data.qpos[self.trapdoor_l_qadr]) >= 1.15
            and float(self.data.qpos[self.trapdoor_r_qadr]) >= 1.15
        )

    def set_action_label(self, label: str, speed_hint: int = 1) -> None:
        self._current_action = str(label)
        self._speed_hint = int(speed_hint)

    def render_camera(self, camera_name: str = "main_cam", width: int = 1280, height: int = 720) -> np.ndarray:
        key = (width, height)
        if key not in self._renderer_cache:
            self._renderer_cache[key] = mujoco.Renderer(self.model, height=height, width=width)
        renderer = self._renderer_cache[key]
        renderer.update_scene(self.data, camera=camera_name)
        return renderer.render()

    # ------------------------------------------------------------------
    # Rival Brawler physics controller (identical to Robot 1)
    # ------------------------------------------------------------------
    def _update_rival_control(self) -> None:
        rx, ry = self.robot_xy()
        bx, by = self.rival_xy()
        byaw = self.rival_yaw()
        dist = math.hypot(rx - bx, ry - by)

        tackle_enabled = "rival_tackle_enforcement" not in self.game.off
        detect_r = float(self.game.number["rival_detect_radius_m"])
        in_central_turf = abs(ry) <= RIVAL_TURF_Y_HALF
        blocked = line_of_sight_blocked((bx, by), (rx, ry), self._occluders)

        if tackle_enabled and (not blocked) and ((in_central_turf and dist <= detect_r) or dist <= 1.05):
            if not self.rival_chasing:
                self.rival_chasing = True
                self.game.happen(
                    "rival_alerted",
                    robot_xy=[round(rx, 3), round(ry, 3)],
                    rival_xy=[round(bx, 3), round(by, 3)],
                    distance_m=round(dist, 3),
                )

        if tackle_enabled and self.rival_chasing:
            dx, dy = rx - bx, ry - by
            dnorm = max(math.hypot(dx, dy), 1e-6)
            vx = RIVAL_CHASE_SPEED * dx / dnorm
            vy = RIVAL_CHASE_SPEED * dy / dnorm
            des_yaw = math.atan2(dy, dx)
            vw = float(np.clip(4.0 * _wrap_angle(des_yaw - byaw), -RIVAL_YAW_RATE, RIVAL_YAW_RATE))
        else:
            tx, ty, tyaw = rival_patrol_pose(self.layout, self.game.seconds)
            vx = float(np.clip(RIVAL_PATROL_GAIN * (tx - bx), -1.10, 1.10))
            vy = float(np.clip(RIVAL_PATROL_GAIN * (ty - by), -1.10, 1.10))
            vw = float(np.clip(3.2 * _wrap_angle(tyaw - byaw), -RIVAL_YAW_RATE, RIVAL_YAW_RATE))

        self.data.ctrl[self.rival_aids[0]] = vx
        self.data.ctrl[self.rival_aids[1]] = vy
        self.data.ctrl[self.rival_aids[2]] = vw

    # ------------------------------------------------------------------
    # Core physics step, real bilateral 4-finger contact detectors, and recording
    # ------------------------------------------------------------------
    def step_control(self, base_vel_des, arm_q_des, hand_q_des) -> None:
        """Advance simulation by one control step (0.01 s = 5 physics steps of 0.002 s)."""
        if self.game.over:
            return

        loaded = self.held_candy is not None
        max_v = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
        max_w = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
        vx, vy, vw = float(base_vel_des[0]), float(base_vel_des[1]), float(base_vel_des[2])
        spd = math.hypot(vx, vy)
        if spd > max_v:
            scale = max_v / spd
            vx *= scale
            vy *= scale
        vw = max(-max_w, min(max_w, vw))

        dv_max = BASE_MAX_ACCEL * DT_CTRL
        dw_max = BASE_MAX_ANG_ACCEL * DT_CTRL
        dvx, dvy = vx - self._base_vel_cmd[0], vy - self._base_vel_cmd[1]
        dv = math.hypot(dvx, dvy)
        if dv > dv_max:
            self._base_vel_cmd[0] += dvx * (dv_max / dv)
            self._base_vel_cmd[1] += dvy * (dv_max / dv)
        else:
            self._base_vel_cmd[0] = vx
            self._base_vel_cmd[1] = vy
        self._base_vel_cmd[2] += max(-dw_max, min(dw_max, vw - self._base_vel_cmd[2]))

        self._arm_q_cmd = np.clip(np.asarray(arm_q_des, dtype=float), self.arm_lo, self.arm_hi)
        if np.ndim(hand_q_des) == 0:
            alpha = float(max(0.0, min(1.0, hand_q_des)))
            hq = Q_AL_OPEN + alpha * (Q_AL_CLOSE - Q_AL_OPEN)
        else:
            hq = np.asarray(hand_q_des, dtype=float)
        self._hand_q_cmd = np.clip(hq, self.hand_lo, self.hand_hi)

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, self._hand_q_cmd):
            self.data.ctrl[aid] = val

        leaf_target = 1.80 if self.game.trapdoor_open else 0.0
        self.data.ctrl[self.trapdoor_l_aid] = leaf_target
        self.data.ctrl[self.trapdoor_r_aid] = leaf_target

        self._update_rival_control()

        for _ in range(SUBSTEPS):
            mujoco.mj_step(self.model, self.data)

        self._run_detectors()
        self._update_visual_indicators()
        self.game.tick(DT_CTRL)
        self._step_count += 1
        if self._step_count % 5 == 0:
            self._write_record_frame()

    def _run_detectors(self) -> None:
        d = self.data
        thumb_touch: set[str] = set()
        finger_touch: set[str] = set()
        robot_touch: set[str] = set()
        rival_robot_contact = False

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)
            if (g1 in self.rival_gids and g2 in self.robot_gids) or (g2 in self.rival_gids and g1 in self.robot_gids):
                rival_robot_contact = True
            for name, info in self.candy_info.items():
                gids = info["gids"]
                if g1 in gids or g2 in gids:
                    other = g2 if g1 in gids else g1
                    if other in self.thumb_gids:
                        thumb_touch.add(name)
                    if other in self.finger_gids:
                        finger_touch.add(name)
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # 1. Real bilateral multi-finger grasp (thumb_con >= 1 AND finger_con >= 1), shove, throw, deposit
        held_now = None
        cx, cy = self.layout["chute"]["pos"]
        hatch_open = self.trapdoor_physically_open()
        hand_closing = float(np.mean(self._hand_q_cmd[[1, 5, 9]])) > 0.50

        for name, info in self.candy_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            bilateral = (name in thumb_touch) and (name in finger_touch)
            grasped = bilateral and float(ppos[2]) > 0.020 and hand_closing
            ev = self._grasp_held[name].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen("candy_picked_up", candy=name, kind=info["kind"])
            elif ev == "ended":
                self.game.happen("candy_dropped", candy=name)
            if self._grasp_held[name].on:
                held_now = name

            shove_d = self._shove_monitors[name].step(
                DT_CTRL,
                (float(ppos[0]), float(ppos[1])),
                float(ppos[2]),
                spd,
                is_held=self._grasp_held[name].on,
                robot_touching=(name in robot_touch),
            )
            if shove_d > 0.0:
                self.game.happen("candy_shoved_on_floor", candy=name, distance_m=shove_d)

            throw_v = self._throw_monitors[name].step(
                DT_CTRL,
                is_held=self._grasp_held[name].on,
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
            )
            if throw_v > 0.0:
                self.game.happen("candy_thrown", candy=name, speed_mps=throw_v)

            dep = self._deposit_monitors[name].step(
                DT_CTRL,
                rel_xy=(float(ppos[0]) - cx, float(ppos[1]) - cy),
                z_m=float(ppos[2]),
                speed_mps=spd,
                is_held=self._grasp_held[name].on,
                trapdoor_open=hatch_open,
            )
            if dep == "open_chute":
                self.game.happen(
                    "candy_delivered",
                    candy=name,
                    kind=info["kind"],
                    points=info["points"],
                    via_open_chute=True,
                )
            elif dep == "closed_lid":
                if "trapdoor_lever_enforcement" in self.game.off:
                    self.game.happen(
                        "candy_delivered",
                        candy=name,
                        kind=info["kind"],
                        points=info["points"],
                        via_open_chute=False,
                    )
                else:
                    self.game.happen("closed_trapdoor_dump", candy=name, kind=info["kind"])

        self.held_candy = held_now

        # 2. Physical hinged trapdoor lever detector (>= 45 deg = 0.7854 rad)
        ang = self.lever_angle()
        if self._lever_held.step(DT_CTRL, ang >= float(self.game.number["lever_open_angle_rad"])) == "began":
            self.game.happen("trapdoor_lever_pulled", angle_rad=round(ang, 3))

        # 3. Patrolling Rival Brawler physical tackle knockout detector
        rx, ry = self.robot_xy()
        bx, by = self.rival_xy()
        rdist = math.hypot(rx - bx, ry - by)
        tackle_hit = rival_robot_contact or (rdist <= float(self.game.number["rival_tackle_radius_m"]))
        if self._tackle_held.step(DT_CTRL, tackle_hit) == "began":
            self._hand_q_cmd = Q_AL_OPEN.copy()
            for aid, val in zip(self.hand_aids, self._hand_q_cmd):
                self.data.ctrl[aid] = val
            self.game.happen(
                "rival_knockout",
                robot_xy=[round(rx, 3), round(ry, 3)],
                rival_xy=[round(bx, 3), round(by, 3)],
                distance_m=round(rdist, 3),
                body_contact=bool(rival_robot_contact),
            )

    def _update_visual_indicators(self) -> None:
        self.model.geom_matid[self.signal_lamp_gid] = (
            self._mat_led_open if self.game.trapdoor_open else self._mat_led_closed
        )
        alert = self.rival_chasing and ("rival_tackle_enforcement" not in self.game.off)
        self.model.geom_matid[self.rival_beacon_gid] = (
            self._mat_rival_beacon_alert if alert else self._mat_rival_beacon_patrol
        )
        self.model.geom_matid[self.rival_ring_gid] = (
            self._mat_rival_ring_alert if alert else self._mat_rival_ring_patrol
        )

    def _write_record_frame(self) -> None:
        if self._record_fp is None:
            return
        d = self.data
        rec = {
            "t": round(self.game.seconds, 3),
            "clock_label": self.game.clock_str,
            "time_remaining_s": round(self.game.time_remaining_s, 2),
            "qpos": [round(float(v), 4) for v in d.qpos],
            "qvel": [round(float(v), 3) for v in d.qvel],
            "held_candy": self.held_candy,
            "trapdoor_open": bool(self.game.trapdoor_open),
            "rival_chasing": bool(self.rival_chasing),
            "candies_delivered": len(self.game.delivered_candies),
            "score": round(float(self.game.score), 2),
            "benchmark_score": round(float(self.game.benchmark_score), 2),
            "completed": bool(self.game.completed),
            "action": self._current_action,
            "speed_hint": self._speed_hint,
        }
        self._record_fp.write(json.dumps(rec) + "\n")

    # ------------------------------------------------------------------
    # Inverse kinematics & smooth UR5e + Allegro motion
    # ------------------------------------------------------------------
    def solve_ik(
        self,
        target_pos: np.ndarray,
        target_mat: np.ndarray,
        q_init: np.ndarray | None = None,
        q_ref: np.ndarray | None = None,
        steps: int = 65,
    ) -> np.ndarray:
        """Damped least-squares 6-DOF UR5e arm IK for `grip_site` in world coordinates."""
        m, d = self.model, self.data
        dtmp = self._ik_data
        dtmp.qpos[:] = d.qpos[:]
        q = np.array([d.qpos[a] for a in self.arm_qadr]) if q_init is None else np.array(q_init, dtype=float)
        q_ref = Q_HOME if q_ref is None else np.asarray(q_ref, dtype=float)
        jacp = np.zeros((3, m.nv))
        jacr = np.zeros((3, m.nv))
        I6 = np.eye(6)
        for _ in range(steps):
            for adr, val in zip(self.arm_qadr, q):
                dtmp.qpos[adr] = val
            mujoco.mj_forward(m, dtmp)
            ep = target_pos - dtmp.site_xpos[self.grip_sid]
            Re = target_mat @ dtmp.site_xmat[self.grip_sid].reshape(3, 3).T
            er = 0.5 * np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]])
            if np.linalg.norm(ep) < 5e-4 and np.linalg.norm(er) < 2e-3:
                break
            mujoco.mj_jacSite(m, dtmp, jacp, jacr, self.grip_sid)
            J = np.vstack([jacp[:, self.arm_dadr], jacr[:, self.arm_dadr]])
            err = np.concatenate([ep, 0.9 * er])
            dq = np.linalg.solve(J.T @ J + 0.0022 * I6, J.T @ err + 0.0005 * (q_ref - q))
            q = np.clip(q + np.clip(dq, -0.28, 0.28), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(self, q_target: np.ndarray, hand_target: np.ndarray, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        h0 = self._hand_q_cmd.copy()
        ht = np.asarray(hand_target, dtype=float)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control((0.0, 0.0, 0.0), q0 + s * (q_target - q0), h0 + s * (ht - h0))

    # ------------------------------------------------------------------
    # Shared low-level robot skills (called identically by every plan)
    # ------------------------------------------------------------------
    def wait_seconds(self, duration_s: float, label: str = "idle") -> bool:
        self.set_action_label(label, speed_hint=1)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for _ in range(n):
            if self.game.over:
                return False
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
        return True

    def drive_to(
        self,
        target_xy: tuple[float, float],
        target_yaw: float | None = None,
        dest_name: str = "",
        avoid_rival_turf: bool = True,
        timeout_s: float = 40.0,
        tol_m: float = 0.04,
        require_hold_candy: str | None = None,
        speed_hint: int = 2,
        direct: bool = False,
    ) -> bool:
        """Drive wheeled mobile base along A* path to (target_xy, target_yaw)."""
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        obs = self._obs_safe if avoid_rival_turf else self._obs_direct
        if direct:
            path = [start_xy, tuple(target_xy)]
        else:
            clr = ROBOT_CLEARANCE_LOADED if self.held_candy is not None else ROBOT_CLEARANCE_FREE
            path = shortest_path_2d(start_xy, target_xy, obs, clearance=clr, step=0.24)
            if path is None:
                path = shortest_path_2d(start_xy, target_xy, obs, clearance=0.38, step=0.24)
            if path is None:
                path = [start_xy, tuple(target_xy)]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        for wp_idx, wp in enumerate(waypoints):
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.14
            while not self.game.over and (self.game.seconds - t_start) < timeout_s:
                if require_hold_candy is not None and self.held_candy != require_hold_candy:
                    return False
                rx, ry = self.robot_xy()
                ryaw = self.robot_yaw()
                dx, dy = wp[0] - rx, wp[1] - ry
                dist = math.hypot(dx, dy)
                des_yaw = target_yaw if (is_last and target_yaw is not None and dist < 0.42) else math.atan2(dy, dx)
                yaw_err = _wrap_angle(des_yaw - ryaw) if des_yaw is not None else 0.0
                if (
                    dist <= wp_tol
                    and (not is_last or self.robot_speed() <= 0.14)
                    and (not is_last or target_yaw is None or abs(yaw_err) <= 0.05)
                ):
                    break

                loaded = self.held_candy is not None
                cruise = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
                if is_last:
                    v_brake = math.sqrt(max(0.0, 2.8 * dist))
                    spd = min(cruise, max(0.10, min(2.2 * dist, v_brake)))
                else:
                    spd = min(cruise, max(0.26, 2.2 * dist))
                if loaded and abs(yaw_err) > 0.70 and dist > 0.18:
                    spd = min(spd, 0.36)
                vx = spd * dx / max(dist, 1e-6)
                vy = spd * dy / max(dist, 1e-6)
                w_lim = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
                vw = float(np.clip(2.4 * yaw_err, -w_lim, w_lim))
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._hand_q_cmd)

        for _ in range(24):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
            if self.robot_speed() <= 0.025 and abs(float(self.data.qvel[self.base_dadr[2]])) <= 0.04:
                break

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.06, 0.12)
        if arrived and dest_name:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def throw_chute_lever(self, avoid_rival_turf: bool = True) -> bool:
        """Drive to the team's trapdoor lever console, grasp its lug with the Allegro hand, and swing past 45 deg."""
        if self.game.over:
            return False
        lv = self.layout["lever"]
        face_yaw = float(lv["stand_yaw"])
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)
        ok = self.drive_to(
            tuple(lv["stand"]),
            target_yaw=face_yaw,
            dest_name="trapdoor_lever",
            avoid_rival_turf=avoid_rival_turf,
            tol_m=0.03,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("pull:trapdoor_lever", speed_hint=1)
        tip_p = self.data.site_xpos[self.lever_tip_sid].copy()
        R_lever = _hand_down_mat(face_yaw)
        q_pre = self.solve_ik(tip_p + np.array([0.0, 0.0, 0.14]), R_lever, Q_HOME, Q_HOME, steps=70)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.28)
        q_gr = self.solve_ik(tip_p + np.array([0.0, 0.0, 0.004]), R_lever, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.30)
        self.move_arm_smooth(q_gr, Q_AL_CLOSE, 0.26)

        # Swing lever physically along circular hinge arc outward from trapdoor (0 -> 72 deg)
        lx0, ly0 = float(lv["pos"][0]), float(lv["pos"][1])
        lz0 = LEVER_BASE_Z + 0.02
        swing_dir = 1.0 if int(self.layout["bypass_side"]) > 0 else -1.0
        q_cur = q_gr.copy()
        for ang in np.linspace(0.18, 1.26, 9):
            if self.game.over:
                break
            wx = lx0 + swing_dir * LEVER_LEN * math.sin(ang)
            wz = lz0 + LEVER_LEN * math.cos(ang)
            q_cur = self.solve_ik(np.array([wx, ly0, wz], dtype=float), R_lever, q_cur, Q_HOME, steps=40)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.08)

        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.18)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.16)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.22)
        t0 = self.game.seconds
        while not self.game.over and not self.trapdoor_physically_open() and (self.game.seconds - t0) < 0.85:
            self.step_control((0.0, 0.0, 0.0), Q_HOME, Q_AL_OPEN)
        return bool(self.game.trapdoor_open)

    def grasp_candy(self, candy_name: str, avoid_rival_turf: bool = True) -> bool:
        """Drive to `candy_name` on the North supply rack, wrap 4 fingers + thumb around its handle, and lift."""
        if self.game.over or candy_name not in self.candy_info:
            return False
        spec = self.candy_info[candy_name]["spec"]
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)
        ok = self.drive_to(
            tuple(spec["stand"]),
            target_yaw=float(spec["stand_yaw"]),
            dest_name=f"pickup_{candy_name}",
            avoid_rival_turf=avoid_rival_turf,
            tol_m=0.03,
            speed_hint=2,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{candy_name}", speed_hint=1)
        handle_p = self.data.site_xpos[self.candy_info[candy_name]["handle_sid"]].copy()
        # Handle bar is thin along local Y (34 mm); Allegro fingers (+Z) vs thumb (-Z) pinch along jaw_yaw
        jaw_yaw = _wrap_angle(self.candy_yaw(candy_name) + math.pi / 2.0)
        if math.cos(_wrap_angle(jaw_yaw - self.robot_yaw())) < 0.0:
            jaw_yaw = _wrap_angle(jaw_yaw + math.pi)
        R_grasp = _hand_down_mat(jaw_yaw)

        q_pre = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.16]), R_grasp, Q_HOME, Q_HOME, steps=65)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.28)
        tgt_grasp = handle_p + np.array([0.0, 0.0, 0.005])
        q_grasp = self.solve_ik(tgt_grasp, R_grasp, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.34)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.32:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - tgt_grasp)) < 0.014:
                break
            self.step_control((0.0, 0.0, 0.0), q_grasp, Q_AL_OPEN)

        # Close all 4 Allegro fingers + opposing thumb onto handle bar (pure bilateral contact friction)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.28)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.08)

        q_lift = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.22]), R_grasp, q_grasp, Q_CARRY, steps=65)
        self.move_arm_smooth(q_lift, Q_AL_CLOSE, 0.34)
        self.move_arm_smooth(Q_CARRY, Q_AL_CLOSE, 0.34)

        if self.held_candy == candy_name and not self.game.over:
            rx, ry = self.robot_xy()
            ryaw = self.robot_yaw()
            bx = rx - 0.28 * math.cos(ryaw)
            by = ry - 0.28 * math.sin(ryaw)
            self.drive_to(
                (bx, by),
                target_yaw=ryaw,
                dest_name="",
                avoid_rival_turf=avoid_rival_turf,
                tol_m=0.06,
                require_hold_candy=candy_name,
                speed_hint=1,
                direct=True,
            )
        return self.held_candy == candy_name

    def deposit_candy(self, slot_index: int = 0, avoid_rival_turf: bool = True) -> bool:
        """Carry held candy to the Blue Team trapdoor chute, position over `slot_index`, and drop."""
        candy_name = self.held_candy
        if self.game.over or candy_name is None:
            return False
        slots = self.layout["chute"]["drop_slots"]
        slot = slots[int(slot_index) % len(slots)]
        face_yaw = float(slot["stand_yaw"])

        ok_pre = self.drive_to(
            tuple(slot["pre_stand"]),
            target_yaw=face_yaw,
            dest_name="",
            avoid_rival_turf=avoid_rival_turf,
            tol_m=0.06,
            require_hold_candy=candy_name,
            speed_hint=2,
        )
        if not ok_pre or self.game.over or self.held_candy != candy_name:
            return False
        ok = self.drive_to(
            tuple(slot["stand"]),
            target_yaw=face_yaw,
            dest_name=f"chute_slot_{slot['index']}",
            avoid_rival_turf=avoid_rival_turf,
            tol_m=0.03,
            require_hold_candy=candy_name,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over or self.held_candy != candy_name:
            return False

        self.set_action_label(f"deposit:{candy_name}", speed_hint=1)
        drop_x, drop_y = float(slot["drop_xy"][0]), float(slot["drop_xy"][1])
        is_lollipop = self.candy_info[candy_name]["kind"] == "lollipop"
        # Account for handle sitting ~9.5 cm above grip_site inside the wrapped palm cavity
        z_release = 0.345 if is_lollipop else 0.315
        R_drop = _hand_down_mat(face_yaw)

        p_cur = self.data.site_xpos[self.grip_sid].copy()
        p_above = np.array([drop_x, drop_y, max(0.56, float(p_cur[2]) - 0.04)], dtype=float)
        p_drop = np.array([drop_x, drop_y, z_release], dtype=float)

        q_cur = self._arm_q_cmd.copy()
        q_cur = self.solve_ik(p_above, R_drop, q_cur, Q_CARRY, steps=55)
        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.24)
        q_cur = self.solve_ik(p_drop, R_drop, q_cur, Q_HOME, steps=55)
        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.26)

        # Let arm & candy settle cleanly (< 0.06 m/s) before symmetrically uncurling fingers & thumb
        t_s = self.game.seconds
        info = self.candy_info[candy_name]
        while not self.game.over and (self.game.seconds - t_s) < 0.26:
            v = self.data.qvel[info["dadr"] : info["dadr"] + 3]
            if float(np.linalg.norm(v)) < 0.06 and (self.game.seconds - t_s) >= 0.08:
                break
            self.step_control((0.0, 0.0, 0.0), q_cur, Q_AL_CLOSE)

        # Two-stage symmetric zero-flick release so gravity drops candy straight down into the pit
        self.move_arm_smooth(q_cur, Q_AL_RELEASE_1, 0.26)
        self.move_arm_smooth(q_cur, Q_AL_RELEASE_2, 0.26)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.10)
        q_ret = self.solve_ik(p_above, R_drop, q_cur, Q_HOME, steps=50)
        self.move_arm_smooth(q_ret, Q_AL_OPEN, 0.20)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.16)

        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < 0.75:
            if candy_name in self.game.delivered_candies or candy_name in self.game.closed_dump_violations:
                break
            self.step_control((0.0, 0.0, 0.0), Q_HOME, Q_AL_OPEN)
        if not self.game.over:
            self.drive_to(
                tuple(slot["pre_stand"]),
                target_yaw=face_yaw,
                dest_name="",
                avoid_rival_turf=avoid_rival_turf,
                tol_m=0.08,
                speed_hint=1,
                direct=True,
            )
        return candy_name in self.game.delivered_candies
