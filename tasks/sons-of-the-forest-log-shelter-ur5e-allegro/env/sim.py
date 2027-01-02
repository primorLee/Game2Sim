"""Pure-physics MuJoCo 4.2.0 simulation runtime, Forest Raider, and shared robot skills.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Objects move
solely through real MuJoCo contacts and friction (zero weld constraints, zero
gluing, zero teleportation). All plans call the exact same five shared physical
actions (`drive_to`, `fell_sapling`, `grasp_log`, `seat_log`, `throw_gate_latch`).
"""

from __future__ import annotations

import gzip
import json
import math
import pathlib

import mujoco
import numpy as np

from env.detect import (
    BaySeatMonitor,
    FloorShoveMonitor,
    GateUnlatchedMonitor,
    Held,
    HingeThresholdMonitor,
    ThrowMonitor,
    line_of_sight_blocked,
)
from env.layout import (
    GATE_BASE_Z,
    GATE_LEN,
    RAIDER_TURF_Y_HALF,
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    SAPLING_BASE_Z,
    SAPLING_GRIP_LEN,
    occluder_boxes,
    raider_patrol_pose,
    shortest_path_2d,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

# Canonical UR5e 6-DOF arm + Wonik Allegro 16-DOF right hand configurations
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
AL_ANAMES = [
    "ffa0", "ffa1", "ffa2", "ffa3",
    "mfa0", "mfa1", "mfa2", "mfa3",
    "rfa0", "rfa1", "rfa2", "rfa3",
    "tha0", "tha1", "tha2", "tha3",
]
AL_JNAMES = [n.replace("a", "j") for n in AL_ANAMES]

# Tucked elbow-up top-down home (grip_site=[0.32, 0, 0.78] m) & carry ([0.36, 0, 0.65] m)
Q_HOME = np.array([2.6131, -2.0574, 1.7291, -1.2426, -1.5706, 1.0419], dtype=float)
Q_CARRY = np.array([2.6782, -1.9962, 2.0343, -1.6089, -1.5706, 1.1070], dtype=float)

# Measured Allegro postures (204 mm open aperture; symmetric tripod ff+mf+th pinch for zero-roll timber lift; 0 welds)
Q_AL_OPEN = np.array(
    [0.0, 0.05, 0.05, 0.05,  0.0, 0.05, 0.05, 0.05,  0.0, 0.05, 0.05, 0.05,  1.25, 0.05, 0.05, 0.05],
    dtype=float,
)
Q_AL_CLOSE = np.array(
    [0.0, 1.15, 1.65, 1.60,  0.0, 1.15, 1.65, 1.60,  0.0, 0.10, 0.10, 0.10,  1.40, 0.56, 1.64, 1.72],
    dtype=float,
)
Q_AL_RELEASE = np.array(
    [0.0, 0.15, 0.10, 0.05,  0.0, 0.15, 0.10, 0.05,  0.0, 0.05, 0.05, 0.05,  0.65, 0.00, -0.10, -0.05],
    dtype=float,
)

# Identical physical base motion limits shared by every plan
BASE_MAX_SPEED_FREE = 1.68
BASE_MAX_SPEED_LOADED = 1.32
BASE_MAX_YAW_FREE = 2.10
BASE_MAX_YAW_LOADED = 1.30
BASE_MAX_ACCEL = 3.4
BASE_MAX_ANG_ACCEL = 4.0

RAIDER_CHASE_SPEED = 2.25
RAIDER_PATROL_GAIN = 3.0
RAIDER_YAW_RATE = 4.5


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _hand_down_mat(yaw: float) -> np.ndarray:
    """Allegro palm +Z pointing world -Z (fingers down), pinch axis along `yaw`, finger row perpendicular (det = +1)."""
    return _rot_z(yaw) @ np.array([[-1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, -1.0]])


class LogShelterEnv:
    """MuJoCo 4.2.0 runtime environment for Sons of the Forest: Log Shelter."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_direct = static_obstacles(layout, include_harvest_back=True, include_raider_trail=False)
        self._obs_safe = static_obstacles(layout, include_harvest_back=True, include_raider_trail=True)
        self._occluders = occluder_boxes(layout)

        # Physical event detectors (fed every 100 Hz control step)
        logs = list(layout["logs"])
        bays = list(layout["shelter"]["bays"])
        saplings = list(layout["saplings"])

        self._grasp_held = {lg["name"]: Held(start_s=0.05, end_s=0.08) for lg in logs}
        self._shove_monitors = {
            lg["name"]: FloorShoveMonitor(max_slide_m=float(game.number["floor_shove_dist_m"]))
            for lg in logs
        }
        self._throw_monitors = {
            lg["name"]: ThrowMonitor(min_horiz_speed_mps=float(game.number["throw_speed_mps"]))
            for lg in logs
        }
        self._bay_monitors = {
            (bay["name"], lg["name"]): BaySeatMonitor(hold_s=float(game.number["bay_settle_hold_s"]))
            for bay in bays
            for lg in logs
        }
        self._sapling_monitors = {
            sap["name"]: HingeThresholdMonitor(
                min_angle_rad=float(game.number["sapling_fell_angle_rad"]),
                hold_s=float(game.number["sapling_fell_hold_s"]),
            )
            for sap in saplings
        }
        self._gate_monitor = HingeThresholdMonitor(
            min_angle_rad=float(game.number["gate_latch_angle_rad"]),
            hold_s=float(game.number["gate_latch_hold_s"]),
        )
        self._gate_unlatched_monitor = GateUnlatchedMonitor(
            grace_s=float(game.number["gate_unlatched_grace_s"]),
        )
        self._ambush_held = Held(start_s=float(game.number["raider_ambush_hold_s"]), end_s=0.08)

        # Runtime state
        self.held_log: str | None = None
        self.raider_chasing = False
        self._current_action = "idle"
        self._speed_hint = 1
        self._base_vel_cmd = np.zeros(3, dtype=float)
        self._arm_q_cmd = Q_HOME.copy()
        self._hand_q_cmd = Q_AL_OPEN.copy()
        self._step_count = 0
        self._renderer_cache: dict[tuple[int, int], mujoco.Renderer] = {}

        # Optional 20 Hz full-state recording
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

        self.raider_jids = [self._jnt("raider_x"), self._jnt("raider_y"), self._jnt("raider_yaw")]
        self.raider_qadr = [int(m.jnt_qposadr[j]) for j in self.raider_jids]
        self.raider_dadr = [int(m.jnt_dofadr[j]) for j in self.raider_jids]
        self.raider_aids = [self._act("act_raider_x"), self._act("act_raider_y"), self._act("act_raider_yaw")]
        self.raider_bid = self._body("forest_raider")
        self.raider_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == self.raider_bid and m.geom_contype[g] > 0}
        self.raider_beacon_gid = self._geom("raider_beacon")
        self.raider_ring_gid = self._geom("raider_hazard_ring")

        self.arm_jids = [self._jnt(n) for n in ARM_JNAMES]
        self.arm_qadr = [int(m.jnt_qposadr[j]) for j in self.arm_jids]
        self.arm_dadr = [int(m.jnt_dofadr[j]) for j in self.arm_jids]
        self.arm_aids = [self._act(n) for n in ARM_ANAMES]
        self.arm_lo = np.array([m.jnt_range[j, 0] + 0.02 if m.jnt_limited[j] else -2.0 * math.pi for j in self.arm_jids])
        self.arm_hi = np.array([m.jnt_range[j, 1] - 0.02 if m.jnt_limited[j] else 2.0 * math.pi for j in self.arm_jids])

        self.hand_jids = [self._jnt(n) for n in AL_JNAMES]
        self.hand_qadr = [int(m.jnt_qposadr[j]) for j in self.hand_jids]
        self.hand_aids = [self._act(n) for n in AL_ANAMES]
        self.hand_lo = np.array([m.jnt_range[j, 0] for j in self.hand_jids])
        self.hand_hi = np.array([m.jnt_range[j, 1] for j in self.hand_jids])

        self.grip_sid = self._site("grip_site")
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

        # Sapling hinges & visual blazes
        self.sapling_info: dict[str, dict] = {}
        for sap in self.layout["saplings"]:
            sname = sap["name"]
            jid = self._jnt(f"{sname}_hinge")
            self.sapling_info[sname] = {
                "jid": jid,
                "qadr": int(m.jnt_qposadr[jid]),
                "grip_sid": self._site(f"{sname}_grip"),
                "blaze_gid": self._geom(f"{sname}_blaze"),
                "spec": sap,
            }

        # Shelter bay visual pads & status lanterns
        self.bay_visuals: dict[str, tuple[int, int]] = {}
        for bay in self.layout["shelter"]["bays"]:
            bname = bay["name"]
            self.bay_visuals[bname] = (
                self._geom(f"{bname}_sill_pad"),
                self._geom(f"{bname}_status_lamp"),
            )

        # Defensive gate crossbar hinge & camp-lantern indicator
        self.gate_jid = self._jnt("gate_latch_hinge")
        self.gate_qadr = int(m.jnt_qposadr[self.gate_jid])
        self.gate_tip_sid = self._site("gate_latch_tip")
        self.gate_lamp_gid = self._geom("gate_signal_lamp")

        # Materials for dynamic state indicators
        self._mat_bay_open = self._mat("bay_sill_open")
        self._mat_bay_done = self._mat("bay_sill_done")
        self._mat_led_unbuilt = self._mat("led_unbuilt")
        self._mat_led_done = self._mat("led_done")
        self._mat_raider_beacon_patrol = self._mat("raider_beacon_patrol")
        self._mat_raider_beacon_alert = self._mat("raider_beacon_alert")
        self._mat_raider_ring_patrol = self._mat("raider_ring_patrol")
        self._mat_raider_ring_alert = self._mat("raider_ring_alert")

        # Timber logs
        self.log_info: dict[str, dict] = {}
        for lg in self.layout["logs"]:
            name = lg["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.log_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "handle_sid": self._site(f"{name}_handle"),
                "requires_sapling": lg.get("requires_sapling"),
                "spec": lg,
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

        rvx, rvy, rvyaw = raider_patrol_pose(self.layout, 0.0)
        d.qpos[self.raider_qadr[0]] = rvx
        d.qpos[self.raider_qadr[1]] = rvy
        d.qpos[self.raider_qadr[2]] = rvyaw

        for adr, val in zip(self.arm_qadr, Q_HOME):
            d.qpos[adr] = val
        for adr, val in zip(self.hand_qadr, Q_AL_OPEN):
            d.qpos[adr] = val

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, Q_AL_OPEN):
            d.ctrl[aid] = val
        self._arm_q_cmd = Q_HOME.copy()
        self._hand_q_cmd = Q_AL_OPEN.copy()
        mujoco.mj_forward(m, d)

        # Short equilibrium settle (0.04 s) with zero commands
        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

        self.start_state = {
            "stealth_side": int(self.layout["stealth_side"]),
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "raider": [round(float(d.qpos[a]), 3) for a in self.raider_qadr],
            "ridge": [round(v, 3) for v in self.layout["ridge"]["pos"]],
            "shelter": [round(v, 3) for v in self.layout["shelter"]["pos"]],
            "gate": [round(v, 3) for v in self.layout["gate"]["pos"]],
            "saplings": {
                name: [round(v, 3) for v in info["spec"]["pos"]]
                for name, info in sorted(self.sapling_info.items())
            },
            "logs": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in sorted(self.log_info.items())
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

    def arm_speed(self) -> float:
        return float(math.sqrt(sum(float(self.data.qvel[d]) ** 2 for d in self.arm_dadr)))

    def hand_aperture_m(self) -> float:
        p_th = self.data.xpos[self.th_tip_bid]
        p_mf = self.data.xpos[self.mf_tip_bid]
        return float(max(0.0, float(np.linalg.norm(p_th - p_mf)) - 0.024))

    def _hand_closed_frac(self) -> float:
        # Mean normalized curl across index/middle/ring proximal joints
        curls = (self._hand_q_cmd[1], self._hand_q_cmd[5], self._hand_q_cmd[9])
        return float(sum(curls) / (3.0 * 1.55))

    def raider_xy(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.raider_qadr[0]]), float(self.data.qpos[self.raider_qadr[1]]))

    def raider_yaw(self) -> float:
        return float(self.data.qpos[self.raider_qadr[2]])

    def log_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.log_info[name]["bid"]].copy()

    def log_yaw(self, name: str) -> float:
        R = self.data.xmat[self.log_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def sapling_angle(self, name: str) -> float:
        return float(self.data.qpos[self.sapling_info[name]["qadr"]])

    def gate_angle(self) -> float:
        return float(self.data.qpos[self.gate_qadr])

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
    # Forest Raider physics controller (patrol + unobstructed central trail ambush)
    # ------------------------------------------------------------------
    def _update_raider_control(self) -> None:
        rx, ry = self.robot_xy()
        bx, by = self.raider_xy()
        byaw = self.raider_yaw()
        dist = math.hypot(rx - bx, ry - by)

        patrol_enabled = "raider_patrol_enforcement" not in self.game.off
        detect_r = float(self.game.number["raider_detect_radius_m"])
        in_central_trail = abs(ry) <= RAIDER_TURF_Y_HALF
        blocked = line_of_sight_blocked((bx, by), (rx, ry), self._occluders)

        if patrol_enabled and (not blocked) and ((in_central_trail and dist <= detect_r) or dist <= 1.05):
            if not self.raider_chasing:
                self.raider_chasing = True
                self.game.happen(
                    "raider_alerted",
                    robot_xy=[round(rx, 3), round(ry, 3)],
                    raider_xy=[round(bx, 3), round(by, 3)],
                    distance_m=round(dist, 3),
                )

        if patrol_enabled and self.raider_chasing:
            dx, dy = rx - bx, ry - by
            dnorm = max(math.hypot(dx, dy), 1e-6)
            vx = RAIDER_CHASE_SPEED * dx / dnorm
            vy = RAIDER_CHASE_SPEED * dy / dnorm
            des_yaw = math.atan2(dy, dx)
            vw = float(np.clip(4.0 * _wrap_angle(des_yaw - byaw), -RAIDER_YAW_RATE, RAIDER_YAW_RATE))
        else:
            tx, ty, tyaw = raider_patrol_pose(self.layout, self.game.seconds)
            vx = float(np.clip(RAIDER_PATROL_GAIN * (tx - bx), -1.10, 1.10))
            vy = float(np.clip(RAIDER_PATROL_GAIN * (ty - by), -1.10, 1.10))
            vw = float(np.clip(3.2 * _wrap_angle(tyaw - byaw), -RAIDER_YAW_RATE, RAIDER_YAW_RATE))

        self.data.ctrl[self.raider_aids[0]] = vx
        self.data.ctrl[self.raider_aids[1]] = vy
        self.data.ctrl[self.raider_aids[2]] = vw

    # ------------------------------------------------------------------
    # Core physics step, real-contact detectors, and 20 Hz recording
    # ------------------------------------------------------------------
    def step_control(self, base_vel_des, arm_q_des, grip_des: float) -> None:
        """Advance simulation by one control step (0.01 s = 5 physics steps of 0.002 s)."""
        if self.game.over:
            return

        loaded = self.held_log is not None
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
        if np.ndim(grip_des) == 0:
            alpha = float(max(0.0, min(1.0, grip_des)))
            hand_des = Q_AL_CLOSE + alpha * (Q_AL_OPEN - Q_AL_CLOSE)
        else:
            hand_des = np.asarray(grip_des, dtype=float)
        self._hand_q_cmd = np.clip(hand_des, self.hand_lo, self.hand_hi)

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, self._hand_q_cmd):
            self.data.ctrl[aid] = val

        self._update_raider_control()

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
        thumb_con: dict[str, int] = {}
        finger_con: dict[str, int] = {}
        robot_touch: set[str] = set()
        raider_robot_contact = False

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)
            if (g1 in self.raider_gids and g2 in self.robot_gids) or (g2 in self.raider_gids and g1 in self.robot_gids):
                raider_robot_contact = True
            for name, info in self.log_info.items():
                gids = info["gids"]
                if g1 in gids or g2 in gids:
                    other = g2 if g1 in gids else g1
                    if other in self.thumb_gids:
                        thumb_con[name] = thumb_con.get(name, 0) + 1
                    if other in self.finger_gids:
                        finger_con[name] = finger_con.get(name, 0) + 1
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # 1. Hinged notched pine sapling felling detectors (>= 65 deg = 1.1345 rad)
        for sname, sinfo in self.sapling_info.items():
            ang = float(d.qpos[sinfo["qadr"]])
            if self._sapling_monitors[sname].step(DT_CTRL, ang):
                self.game.happen("sapling_felled", sapling=sname, angle_rad=round(ang, 3))

        # 2. Real bilateral 4-finger contact log grasp (thumb >= 1 AND finger >= 1), shove, throw, and seating
        held_now = None
        bays = self.layout["shelter"]["bays"]
        for name, info in self.log_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            grasped = (
                thumb_con.get(name, 0) >= 1
                and finger_con.get(name, 0) >= 1
                and float(ppos[2]) > 0.020
                and self._hand_closed_frac() > 0.35
            )
            ev = self._grasp_held[name].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen("log_picked_up", log=name)
            elif ev == "ended":
                self.game.happen("log_dropped", log=name)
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
                self.game.happen("log_shoved_on_floor", log=name, distance_m=shove_d)

            throw_v = self._throw_monitors[name].step(
                DT_CTRL,
                is_held=self._grasp_held[name].on,
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
            )
            if throw_v > 0.0:
                self.game.happen("log_thrown", log=name, speed_mps=throw_v)

            if name not in self.game.used_logs:
                for bay in bays:
                    bname = bay["name"]
                    if bname in self.game.seated_logs:
                        continue
                    bx, by = float(bay["pos"][0]), float(bay["pos"][1])
                    if self._bay_monitors[(bname, name)].step(
                        DT_CTRL,
                        rel_xy=(float(ppos[0]) - bx, float(ppos[1]) - by),
                        z_m=float(ppos[2]),
                        speed_mps=spd,
                        is_held=self._grasp_held[name].on,
                    ):
                        self.game.happen(
                            "log_seated",
                            bay=bname,
                            log=name,
                            requires_sapling=info["requires_sapling"],
                        )
                        break

        self.held_log = held_now

        # 3. Physical hinged defensive gate crossbar latch detector (>= 45 deg = 0.7854 rad)
        gang = self.gate_angle()
        if self._gate_monitor.step(DT_CTRL, gang):
            self.game.happen("gate_latched", angle_rad=round(gang, 3))

        # 4. Shortcut detector: all 5 logs seated while defensive gate remains unlatched
        if self._gate_unlatched_monitor.step(
            DT_CTRL,
            all_logs_seated=(len(self.game.seated_logs) >= self.game.logs_total),
            gate_latched=self.game.gate_latched,
            robot_speed_mps=self.robot_speed(),
            arm_speed_rps=self.arm_speed(),
        ):
            self.game.happen("gate_left_unlatched", gate_angle_rad=round(gang, 3))

        # 5. Patrolling Forest Raider physical ambush detector
        rx, ry = self.robot_xy()
        bx, by = self.raider_xy()
        rdist = math.hypot(rx - bx, ry - by)
        ambush_hit = raider_robot_contact or (rdist <= float(self.game.number["raider_ambush_radius_m"]))
        if self._ambush_held.step(DT_CTRL, ambush_hit) == "began":
            self._hand_q_cmd = Q_AL_OPEN.copy()
            for aid, val in zip(self.hand_aids, Q_AL_OPEN):
                self.data.ctrl[aid] = val
            self.game.happen(
                "raider_ambush",
                robot_xy=[round(rx, 3), round(ry, 3)],
                raider_xy=[round(bx, 3), round(by, 3)],
                distance_m=round(rdist, 3),
                body_contact=bool(raider_robot_contact),
            )

    def _update_visual_indicators(self) -> None:
        for sname, sinfo in self.sapling_info.items():
            self.model.geom_matid[sinfo["blaze_gid"]] = (
                self._mat_led_done if sname in self.game.felled_saplings else self._mat_led_unbuilt
            )
        for bname, (pad_gid, lamp_gid) in self.bay_visuals.items():
            done = bname in self.game.seated_logs
            self.model.geom_matid[pad_gid] = self._mat_bay_done if done else self._mat_bay_open
            self.model.geom_matid[lamp_gid] = self._mat_led_done if done else self._mat_led_unbuilt

        self.model.geom_matid[self.gate_lamp_gid] = (
            self._mat_led_done if self.game.gate_latched else self._mat_led_unbuilt
        )
        alert = self.raider_chasing and ("raider_patrol_enforcement" not in self.game.off)
        self.model.geom_matid[self.raider_beacon_gid] = (
            self._mat_raider_beacon_alert if alert else self._mat_raider_beacon_patrol
        )
        self.model.geom_matid[self.raider_ring_gid] = (
            self._mat_raider_ring_alert if alert else self._mat_raider_ring_patrol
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
            "held_log": self.held_log,
            "saplings_felled": sorted(self.game.felled_saplings),
            "seated_bays": sorted(self.game.seated_logs.keys()),
            "gate_latched": bool(self.game.gate_latched),
            "raider_chasing": bool(self.raider_chasing),
            "score": round(float(self.game.score), 2),
            "target_score": round(float(self.game.target_score), 2),
            "benchmark_score": round(float(self.game.benchmark_score), 2),
            "completed": bool(self.game.completed),
            "action": self._current_action,
            "speed_hint": self._speed_hint,
        }
        self._record_fp.write(json.dumps(rec) + "\n")

    # ------------------------------------------------------------------
    # Inverse kinematics & smooth arm motion
    # ------------------------------------------------------------------
    def solve_ik(
        self,
        target_pos: np.ndarray,
        target_mat: np.ndarray,
        q_init: np.ndarray | None = None,
        q_ref: np.ndarray | None = None,
        steps: int = 60,
    ) -> np.ndarray:
        """Damped least-squares UR5e 6-DOF arm IK in current mobile-base world pose."""
        m, d = self.model, self.data
        dtmp = self._ik_data
        dtmp.qpos[:] = d.qpos[:]
        q = np.array([d.qpos[a] for a in self.arm_qadr]) if q_init is None else np.array(q_init, dtype=float)
        q_ref = Q_HOME if q_ref is None else np.asarray(q_ref, dtype=float)
        jacp = np.zeros((3, m.nv))
        jacr = np.zeros((3, m.nv))
        for _ in range(steps):
            for adr, val in zip(self.arm_qadr, q):
                dtmp.qpos[adr] = val
            mujoco.mj_fwdPosition(m, dtmp)
            ep = target_pos - dtmp.site_xpos[self.grip_sid]
            Re = target_mat @ dtmp.site_xmat[self.grip_sid].reshape(3, 3).T
            er = 0.5 * np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]])
            if np.linalg.norm(ep) < 5e-4 and np.linalg.norm(er) < 2e-3:
                break
            mujoco.mj_jacSite(m, dtmp, jacp, jacr, self.grip_sid)
            J = np.vstack([jacp[:, self.arm_dadr], jacr[:, self.arm_dadr]])
            Jpinv = J.T @ np.linalg.inv(J @ J.T + 0.0020 * np.eye(6))
            dq = Jpinv @ np.concatenate([ep, 0.9 * er]) + 0.08 * (np.eye(6) - Jpinv @ J) @ (q_ref - q)
            q = np.clip(q + np.clip(dq, -0.32, 0.32), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(self, q_target: np.ndarray, hand_target, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        h0 = self._hand_q_cmd.copy()
        if np.ndim(hand_target) == 0:
            alpha = float(max(0.0, min(1.0, hand_target)))
            h1 = Q_AL_CLOSE + alpha * (Q_AL_OPEN - Q_AL_CLOSE)
        else:
            h1 = np.asarray(hand_target, dtype=float)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control((0.0, 0.0, 0.0), q0 + s * (q_target - q0), h0 + s * (h1 - h0))

    # ------------------------------------------------------------------
    # Five shared physical actions (called identically by every plan)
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
        avoid_raider_trail: bool = True,
        timeout_s: float = 40.0,
        tol_m: float = 0.04,
        require_hold_log: str | None = None,
        speed_hint: int = 2,
        direct: bool = False,
    ) -> bool:
        """Action 1: Drive wheeled rover along A* path to (target_xy, target_yaw)."""
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        obs = self._obs_safe if avoid_raider_trail else self._obs_direct
        if direct:
            path = [start_xy, tuple(target_xy)]
        else:
            clr = ROBOT_CLEARANCE_LOADED if self.held_log is not None else ROBOT_CLEARANCE_FREE
            path = shortest_path_2d(start_xy, target_xy, obs, clearance=clr, step=0.24)
            if path is None:
                path = shortest_path_2d(start_xy, target_xy, obs, clearance=0.38, step=0.24)
            if path is None:
                path = [start_xy, tuple(target_xy)]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        for wp_idx, wp in enumerate(waypoints):
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.10
            while not self.game.over and (self.game.seconds - t_start) < timeout_s:
                if require_hold_log is not None and self.held_log != require_hold_log:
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

                loaded = self.held_log is not None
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

    def fell_sapling(self, sapling_name: str, avoid_raider_trail: bool = True) -> bool:
        """Action 2: Drive to a notched pine sapling, grasp its collar, and swing past 65 deg."""
        if self.game.over or sapling_name not in self.sapling_info:
            return False
        sinfo = self.sapling_info[sapling_name]
        spec = sinfo["spec"]
        face_yaw = float(spec["stand_yaw"])

        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.16)
        ok = self.drive_to(
            tuple(spec["stand"]),
            target_yaw=face_yaw,
            dest_name=f"fell_{sapling_name}",
            avoid_raider_trail=avoid_raider_trail,
            tol_m=0.03,
            speed_hint=2,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"fell:{sapling_name}", speed_hint=1)
        grip_p = self.data.site_xpos[sinfo["grip_sid"]].copy()
        R_grip = _hand_down_mat(face_yaw)

        q_pre = self.solve_ik(grip_p + np.array([0.0, 0.0, 0.14]), R_grip, Q_HOME, Q_HOME, steps=80)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.28)
        tgt_gr = grip_p + np.array([0.0, 0.0, 0.010])
        q_gr = self.solve_ik(tgt_gr, R_grip, q_pre, Q_HOME, steps=90)
        self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.30)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.38:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - tgt_gr)) < 0.015:
                break
            self.step_control((0.0, 0.0, 0.0), q_gr, Q_AL_OPEN)

        # Close 4 Allegro fingers onto the 32 mm bark-stripped felling collar
        self.move_arm_smooth(q_gr, Q_AL_CLOSE, 0.28)

        # Swing hinged sapling trunk along its outward circular arc (0 -> 80 deg = 1.40 rad)
        sx0, sy0 = float(spec["pos"][0]), float(spec["pos"][1])
        sz0 = SAPLING_BASE_Z
        sdir = float(spec["swing_dir"])
        q_cur = q_gr.copy()
        for ang in np.linspace(0.20, 1.40, 10):
            if self.game.over:
                break
            wx = sx0 + sdir * SAPLING_GRIP_LEN * math.sin(ang)
            wz = sz0 + SAPLING_GRIP_LEN * math.cos(ang)
            q_cur = self.solve_ik(np.array([wx, sy0, wz], dtype=float), R_grip, q_cur, Q_HOME, steps=40)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.08)

        # Hold past 65 deg (1.1345 rad) felling threshold, then release and return to Q_HOME
        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.18)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.18)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.20)
        return sapling_name in self.game.felled_saplings

    def grasp_log(self, log_name: str, avoid_raider_trail: bool = True) -> bool:
        """Action 3: Drive to `log_name`, pinch its iron carry bail by 4-finger contact, and lift."""
        if self.game.over or log_name not in self.log_info:
            return False
        spec = self.log_info[log_name]["spec"]
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.16)
        ok = self.drive_to(
            tuple(spec["stand"]),
            target_yaw=float(spec["stand_yaw"]),
            dest_name=f"pickup_{log_name}",
            avoid_raider_trail=avoid_raider_trail,
            tol_m=0.03,
            speed_hint=2,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{log_name}", speed_hint=1)
        handle_p = self.data.site_xpos[self.log_info[log_name]["handle_sid"]].copy()
        jaw_yaw = _wrap_angle(self.log_yaw(log_name) + math.pi / 2.0)
        if math.cos(_wrap_angle(jaw_yaw - self.robot_yaw())) < 0.0:
            jaw_yaw = _wrap_angle(jaw_yaw + math.pi)
        R_grasp = _hand_down_mat(jaw_yaw)

        q_pre = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.16]), R_grasp, Q_HOME, Q_HOME, steps=80)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.28)
        tgt_grasp = handle_p + np.array([0.0, 0.0, 0.024])
        q_grasp = self.solve_ik(tgt_grasp, R_grasp, q_pre, Q_HOME, steps=90)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.30)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.50:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - tgt_grasp)) < 0.012:
                break
            self.step_control((0.0, 0.0, 0.0), q_grasp, Q_AL_OPEN)

        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.38)
        q_lift = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.24]), R_grasp, q_grasp, Q_CARRY, steps=80)
        self.move_arm_smooth(q_lift, Q_AL_CLOSE, 0.38)
        self.move_arm_smooth(Q_CARRY, Q_AL_CLOSE, 0.38)

        # Back 0.26 m cleanly clear of neighboring timber logs before turning
        if self.held_log == log_name and not self.game.over:
            rx, ry = self.robot_xy()
            ryaw = self.robot_yaw()
            self.drive_to(
                (rx - 0.26 * math.cos(ryaw), ry - 0.26 * math.sin(ryaw)),
                target_yaw=ryaw,
                dest_name="",
                avoid_raider_trail=avoid_raider_trail,
                tol_m=0.06,
                require_hold_log=log_name,
                speed_hint=1,
                direct=True,
            )
        return self.held_log == log_name

    def seat_log(self, bay_index: int = 0, avoid_raider_trail: bool = True) -> bool:
        """Action 4: Carry held timber log to the 5-bay shelter wall frame and seat into `bay_index`."""
        log_name = self.held_log
        if self.game.over or log_name is None:
            return False
        bays = self.layout["shelter"]["bays"]
        bay = bays[int(bay_index) % len(bays)]
        bname = bay["name"]
        face_yaw = float(bay["stand_yaw"])

        ok_pre = self.drive_to(
            tuple(bay["pre_stand"]),
            target_yaw=face_yaw,
            dest_name="",
            avoid_raider_trail=avoid_raider_trail,
            tol_m=0.06,
            require_hold_log=log_name,
            speed_hint=2,
        )
        if not ok_pre or self.game.over or self.held_log != log_name:
            return False

        ok = self.drive_to(
            tuple(bay["stand"]),
            target_yaw=face_yaw,
            dest_name=f"shelter_{bname}",
            avoid_raider_trail=avoid_raider_trail,
            tol_m=0.03,
            require_hold_log=log_name,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over or self.held_log != log_name:
            return False

        self.set_action_label(f"seat:{log_name}->{bname}", speed_hint=1)
        bx, by = float(bay["pos"][0]), float(bay["pos"][1])
        # Align held log cleanly East-West (0 or pi) before lowering so its corners clear the bay backstop and cheeks
        lyaw = self.log_yaw(log_name)
        yaw_err = _wrap_angle(lyaw)
        if abs(yaw_err) > math.pi / 2.0:
            yaw_err = _wrap_angle(lyaw - math.pi)
        R_drop = _hand_down_mat(face_yaw - float(np.clip(yaw_err, -0.45, 0.45)))

        p_cur = self.data.site_xpos[self.grip_sid].copy()
        p_above = np.array([bx, by - 0.010, max(0.58, float(p_cur[2]) - 0.02)], dtype=float)
        p_place = np.array([bx, by - 0.010, 0.314], dtype=float)

        q_cur = self._arm_q_cmd.copy()
        for frac in (0.5, 1.0):
            if self.game.over:
                break
            pt = p_cur + frac * (p_above - p_cur)
            q_cur = self.solve_ik(pt, R_drop, q_cur, Q_CARRY, steps=50)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.16)
        for frac in (0.5, 1.0):
            if self.game.over:
                break
            pt = p_above + frac * (p_place - p_above)
            q_cur = self.solve_ik(pt, R_drop, q_cur, Q_HOME, steps=50)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.20)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.45:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - p_place)) < 0.016:
                break
            self.step_control((0.0, 0.0, 0.0), q_cur, Q_AL_CLOSE)

        # Open Allegro fingers fully in place and keep thumb retracted during vertical lift so the bail never snags
        self.move_arm_smooth(q_cur, Q_AL_RELEASE, 0.22)
        q_ret = self.solve_ik(p_above, R_drop, q_cur, Q_HOME, steps=50)
        self.move_arm_smooth(q_ret, Q_AL_RELEASE, 0.22)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)

        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < 0.70:
            if bname in self.game.seated_logs:
                break
            self.step_control((0.0, 0.0, 0.0), Q_HOME, Q_AL_OPEN)

        if not self.game.over:
            self.drive_to(
                tuple(bay["pre_stand"]),
                target_yaw=face_yaw,
                dest_name="",
                avoid_raider_trail=avoid_raider_trail,
                tol_m=0.08,
                speed_hint=1,
                direct=True,
            )
        return bname in self.game.seated_logs

    def throw_gate_latch(self, avoid_raider_trail: bool = True) -> bool:
        """Action 5: Drive to defensive shelter gate post and swing crossbar latch past 45 deg."""
        if self.game.over:
            return False
        gt = self.layout["gate"]
        face_yaw = float(gt["stand_yaw"])
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.16)
        ok = self.drive_to(
            tuple(gt["stand"]),
            target_yaw=face_yaw,
            dest_name="shelter_gate_latch",
            avoid_raider_trail=avoid_raider_trail,
            tol_m=0.03,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("latch:shelter_gate", speed_hint=1)
        tip_p = self.data.site_xpos[self.gate_tip_sid].copy()
        R_gate = _hand_down_mat(face_yaw)
        q_pre = self.solve_ik(tip_p + np.array([0.0, 0.0, 0.12]), R_gate, Q_HOME, Q_HOME, steps=80)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.28)
        tgt_gr = tip_p + np.array([0.0, 0.0, 0.010])
        q_gr = self.solve_ik(tgt_gr, R_gate, q_pre, Q_HOME, steps=90)
        self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.30)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.38:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - tgt_gr)) < 0.015:
                break
            self.step_control((0.0, 0.0, 0.0), q_gr, Q_AL_OPEN)

        self.move_arm_smooth(q_gr, Q_AL_CLOSE, 0.28)

        gx0, gy0 = float(gt["pos"][0]), float(gt["pos"][1])
        gz0 = GATE_BASE_Z + 0.02
        sdir = float(gt["swing_dir"])
        q_cur = q_gr.copy()
        for ang in np.linspace(0.18, 1.26, 9):
            if self.game.over:
                break
            wx = gx0 + sdir * GATE_LEN * math.sin(ang)
            wz = gz0 + GATE_LEN * math.cos(ang)
            q_cur = self.solve_ik(np.array([wx, gy0, wz], dtype=float), R_gate, q_cur, Q_HOME, steps=40)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.08)

        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.18)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.18)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.20)
        return bool(self.game.gate_latched)
