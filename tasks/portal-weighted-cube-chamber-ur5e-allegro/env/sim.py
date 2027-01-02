"""Pure-physics MuJoCo 4.2.0 simulation runtime and shared robot skills for Portal.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Every cube,
spring-loaded 1500 MW Super Button, sliding glass gate, hinged release lever,
gravity pedestal dropper, sweeping Emancipation / Crusher Hazard Bar, and
Chamberlock Exit Door operates purely through real MuJoCo contacts and joints
(zero welds, zero gluing, zero teleportation).
"""

from __future__ import annotations

import gzip
import json
import math
import pathlib

import mujoco
import numpy as np

from env.detect import (
    ButtonSpringMonitor,
    DropperTrayMonitor,
    ExitDoorMonitor,
    FloorShoveMonitor,
    GateSlideMonitor,
    HazardBarMonitor,
    Held,
    LeverDetentMonitor,
    ThrowMonitor,
)
from env.layout import (
    ARM_STAND_DIST,
    CHAMBER_HALF_X,
    CHAMBER_HALF_Y,
    CUBE_HANDLE_Z,
    DROPPER_RAIL_STROKE_Y,
    EXIT_DOOR_STROKE_X,
    GATE_STROKE_Y,
    HAZARD_BAR_STROKE_Y,
    LEVER_BASE_Z,
    LEVER_LEN,
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    hazard_gap_half,
    hazard_open_time_remaining,
    shortest_path_2d,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

# Universal Robots UR5e 6-DOF arm + Wonik Allegro 16-DOF right hand joint/actuator names
ARM_JNAMES = [
    "shoulder_pan_joint",
    "shoulder_lift_joint",
    "elbow_joint",
    "wrist_1_joint",
    "wrist_2_joint",
    "wrist_3_joint",
]
ARM_ANAMES = ["shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3"]
AL_ANAMES = [
    "ffa0", "ffa1", "ffa2", "ffa3",
    "mfa0", "mfa1", "mfa2", "mfa3",
    "rfa0", "rfa1", "rfa2", "rfa3",
    "tha0", "tha1", "tha2", "tha3",
]
AL_JNAMES = [n.replace("a", "j") for n in AL_ANAMES]

# Compact, balanced UR5e travel configurations (tucked elbow, level palm +X = -Z for zero-twist carry)
Q_HOME = np.array([2.3749, -1.6137, 2.6873, -4.2144, -0.8041, 1.5710], dtype=float)
Q_CARRY = np.array([2.4479, -1.4657, 2.6472, -4.3228, -0.8770, 1.5706], dtype=float)

# Measured Wonik Allegro 16-DOF hand postures (204 mm open aperture, 8.6 mm closed pinch)
Q_AL_OPEN = np.array(
    [0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 1.25, 0.05, 0.05, 0.05],
    dtype=float,
)
Q_AL_RELEASE = np.array(
    [0.0, -0.15, -0.10, -0.10, 0.0, -0.15, -0.10, -0.10, 0.0, -0.15, -0.10, -0.10, 0.30, -0.08, -0.12, -0.10],
    dtype=float,
)
Q_AL_CLOSE = np.array(
    [0.0, 1.58, 1.50, 1.45, 0.0, 1.58, 1.50, 1.45, 0.0, 1.58, 1.50, 1.45, 1.38, 0.32, 1.22, 0.98],
    dtype=float,
)
Q_AL_FIST = np.array(
    [0.0, 1.35, 1.45, 1.25, 0.0, 1.35, 1.45, 1.25, 0.0, 1.35, 1.45, 1.25, 1.35, 0.55, 1.20, 1.10],
    dtype=float,
)

# Identical physical base limits shared across all plans
BASE_MAX_SPEED_FREE = 1.62
BASE_MAX_SPEED_LOADED = 1.20
BASE_MAX_YAW_FREE = 2.05
BASE_MAX_YAW_LOADED = 1.25
BASE_MAX_ACCEL = 3.0
BASE_MAX_ANG_ACCEL = 3.6


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _hand_down_mat(yaw: float) -> np.ndarray:
    """Right-handed SO(3): palm +X pointing world -Z (down), 3 fingers +Z along yaw, thumb -Z along -yaw."""
    return _rot_z(yaw) @ np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])


class PortalChamberEnv:
    """MuJoCo 4.2.0 runtime environment for Portal: Weighted Cube & Aperture Chamberlock."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_open = static_obstacles(layout, include_closed_gate=False, include_buttons=True)
        self._obs_closed = static_obstacles(layout, include_closed_gate=True, include_buttons=True)

        # Physical event detectors (stepped every 100 Hz control tick)
        num = game.number
        self._grasp_held = {c["name"]: Held(start_s=0.05, end_s=0.08) for c in layout["cubes"]}
        self._btn_monitors = {
            "button_1": ButtonSpringMonitor(
                depression_threshold_m=float(num["button_depression_threshold_m"]),
                press_hold_s=float(num["button_hold_s"]),
                release_hold_s=float(num["button_release_hold_s"]),
            ),
            "button_2": ButtonSpringMonitor(
                depression_threshold_m=float(num["button_depression_threshold_m"]),
                press_hold_s=float(num["button_hold_s"]),
                release_hold_s=float(num["button_release_hold_s"]),
            ),
        }
        self._gate_monitor = GateSlideMonitor(open_threshold_m=float(num["gate_open_threshold_m"]))
        self._lever_monitor = LeverDetentMonitor(
            detent_rad=float(num["lever_detent_angle_rad"]),
            hold_s=float(num["lever_hold_s"]),
        )
        self._dropper_monitor = DropperTrayMonitor(hold_s=float(num["dropper_settle_hold_s"]))
        self._exit_monitor = ExitDoorMonitor(open_threshold_m=float(num["exit_door_open_threshold_m"]))
        self._hazard_monitor = HazardBarMonitor(hold_s=float(num["hazard_strike_hold_s"]))
        self._shove_monitors = {
            c["name"]: FloorShoveMonitor(max_slide_m=float(num["floor_shove_dist_m"]))
            for c in layout["cubes"]
        }
        self._throw_monitors = {
            c["name"]: ThrowMonitor(min_horiz_speed_mps=float(num["throw_speed_mps"]))
            for c in layout["cubes"]
        }

        # Runtime state
        self.held_cube: str | None = None
        self._circuit_activated = False
        self._circuit_start_t = 0.0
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

        self.arm_jids = [self._jnt(n) for n in ARM_JNAMES]
        self.arm_qadr = [int(m.jnt_qposadr[j]) for j in self.arm_jids]
        self.arm_dadr = [int(m.jnt_dofadr[j]) for j in self.arm_jids]
        self.arm_aids = [self._act(n) for n in ARM_ANAMES]
        self.arm_lo = np.array([m.jnt_range[j, 0] + 0.02 for j in self.arm_jids])
        self.arm_hi = np.array([m.jnt_range[j, 1] - 0.02 for j in self.arm_jids])

        self.hand_jids = [self._jnt(n) for n in AL_JNAMES]
        self.hand_qadr = [int(m.jnt_qposadr[j]) for j in self.hand_jids]
        self.hand_aids = [self._act(n) for n in AL_ANAMES]
        self.hand_lo = np.array([m.jnt_range[j, 0] for j in self.hand_jids])
        self.hand_hi = np.array([m.jnt_range[j, 1] for j in self.hand_jids])
        self.grip_sid = self._site("grip_site")
        self.th_tip_bid = self._body("th_tip")
        self.mf_tip_bid = self._body("mf_tip")
        self.robot_bid = self._body("robot_base")

        # Robot body & bilateral thumb/finger geom sets for real contact detection
        self.robot_gids: set[int] = set()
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

        # Super Buttons 1 & 2
        self.btn_qadr = {
            "button_1": int(m.jnt_qposadr[self._jnt("button_1_slide")]),
            "button_2": int(m.jnt_qposadr[self._jnt("button_2_slide")]),
        }
        self.btn_pad_gids = {
            "button_1": {self._geom("button_1_pad_c")},
            "button_2": {self._geom("button_2_pad_c")},
        }
        self.btn_top_sids = {
            "button_1": self._site("button_1_pad_top"),
            "button_2": self._site("button_2_pad_top"),
        }
        self.btn_ring_gids = {
            "button_1": self._geom("button_1_status_ring"),
            "button_2": self._geom("button_2_status_ring"),
        }

        # Sliding Glass Security Gate
        self.gate_n_qadr = int(m.jnt_qposadr[self._jnt("gate_north_slide")])
        self.gate_s_qadr = int(m.jnt_qposadr[self._jnt("gate_south_slide")])
        self.gate_n_aid = self._act("act_gate_n")
        self.gate_s_aid = self._act("act_gate_s")
        self.gate_led_gids = [self._geom("gate_status_bar"), self._geom("gate_n_led"), self._geom("gate_s_led")]

        # Sweeping Emancipation / Crusher Hazard Bars
        self.hazard_n_qadr = int(m.jnt_qposadr[self._jnt("hazard_n_slide")])
        self.hazard_s_qadr = int(m.jnt_qposadr[self._jnt("hazard_s_slide")])
        self.hazard_n_aid = self._act("act_hazard_n")
        self.hazard_s_aid = self._act("act_hazard_s")
        self.hazard_gids = {self._geom("hazard_n_c"), self._geom("hazard_s_c")}
        self.hazard_beacon_gids = [self._geom("hazard_beacon_n"), self._geom("hazard_beacon_s")]

        # Hinged Aperture Release Lever
        self.lever_qadr = int(m.jnt_qposadr[self._jnt("release_lever_hinge")])
        self.lever_tip_sid = self._site("release_lever_tip")
        self.lever_ring_gid = self._geom("lever_status_ring")

        # Elevated Pedestal Dropper Containment Rails
        self.dropper_n_qadr = int(m.jnt_qposadr[self._jnt("dropper_n_slide")])
        self.dropper_s_qadr = int(m.jnt_qposadr[self._jnt("dropper_s_slide")])
        self.dropper_n_aid = self._act("act_dropper_n")
        self.dropper_s_aid = self._act("act_dropper_s")
        self.dropper_ring_gid = self._geom("dropper_status_ring")

        # Chamberlock Exit Door & 3 Status Lamps
        self.exit_l_qadr = int(m.jnt_qposadr[self._jnt("exit_l_slide")])
        self.exit_r_qadr = int(m.jnt_qposadr[self._jnt("exit_r_slide")])
        self.exit_l_aid = self._act("act_exit_l")
        self.exit_r_aid = self._act("act_exit_r")
        self.exit_lamp_b1_gid = self._geom("exit_lamp_b1")
        self.exit_lamp_lv_gid = self._geom("exit_lamp_lv")
        self.exit_lamp_b2_gid = self._geom("exit_lamp_b2")

        # Status lamp material IDs
        self._mat_orange = self._mat("led_orange")
        self._mat_cyan = self._mat("led_cyan")
        self._mat_red = self._mat("led_red_alert")
        self._mat_green = self._mat("led_green_safe")

        # Weighted Cubes A & B
        self.cube_info: dict[str, dict] = {}
        for c in self.layout["cubes"]:
            name = c["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.cube_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "handle_sid": self._site(f"{name}_handle"),
                "kind": c["kind"],
                "mass": float(c["mass"]),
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

        for adr, val in zip(self.arm_qadr, Q_HOME):
            d.qpos[adr] = val
        for adr, val in zip(self.hand_qadr, Q_AL_OPEN):
            d.qpos[adr] = val

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, Q_AL_OPEN):
            d.ctrl[aid] = val

        # If hazard_bar_enforcement is OFF, start Hazard Bars cleanly retracted at outer walls
        if "hazard_bar_enforcement" in self.game.off:
            d.qpos[self.hazard_n_qadr] = HAZARD_BAR_STROKE_Y
            d.qpos[self.hazard_s_qadr] = HAZARD_BAR_STROKE_Y
            d.ctrl[self.hazard_n_aid] = HAZARD_BAR_STROKE_Y
            d.ctrl[self.hazard_s_aid] = HAZARD_BAR_STROKE_Y
        else:
            d.qpos[self.hazard_n_qadr] = 0.0
            d.qpos[self.hazard_s_qadr] = 0.0
            d.ctrl[self.hazard_n_aid] = 0.0
            d.ctrl[self.hazard_s_aid] = 0.0

        d.ctrl[self.gate_n_aid] = 0.0
        d.ctrl[self.gate_s_aid] = 0.0
        d.ctrl[self.dropper_n_aid] = 0.0
        d.ctrl[self.dropper_s_aid] = 0.0
        d.ctrl[self.exit_l_aid] = 0.0
        d.ctrl[self.exit_r_aid] = 0.0
        mujoco.mj_forward(m, d)

        # Short equilibrium settle (0.06 s) so cubes rest solidly on floor & dropper rails
        for _ in range(30):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)
        self._update_visual_indicators()

        self.start_state = {
            "y_sign": int(self.layout["y_sign"]),
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "gate": [round(float(self.layout["gate"]["x"]), 3), round(float(self.layout["gate"]["y"]), 3)],
            "hazard": [
                round(float(self.layout["hazard"]["x"]), 3),
                round(float(self.layout["hazard"]["period_s"]), 3),
                round(float(self.layout["hazard"]["init_closed_s"]), 3),
            ],
            "button_1": [round(v, 3) for v in self.layout["button_1"]["pos"]],
            "button_2": [round(v, 3) for v in self.layout["button_2"]["pos"]],
            "lever": [round(v, 3) for v in self.layout["lever"]["pos"]],
            "dropper": [round(v, 3) for v in self.layout["dropper"]["pos"]],
            "cubes": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in sorted(self.cube_info.items())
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

    def hand_aperture_m(self) -> float:
        """Euclidean distance (m) between opposing thumb tip and middle fingertip."""
        return float(np.linalg.norm(self.data.xpos[self.th_tip_bid] - self.data.xpos[self.mf_tip_bid]))

    def cube_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.cube_info[name]["bid"]].copy()

    def cube_yaw(self, name: str) -> float:
        R = self.data.xmat[self.cube_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def button_depression_m(self, name: str) -> float:
        return float(self.data.qpos[self.btn_qadr[name]])

    def gate_slides_m(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.gate_n_qadr]), float(self.data.qpos[self.gate_s_qadr]))

    def lever_angle_rad(self) -> float:
        return float(self.data.qpos[self.lever_qadr])

    def exit_door_slides_m(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.exit_l_qadr]), float(self.data.qpos[self.exit_r_qadr]))

    def hazard_physical_gap_half_m(self) -> float:
        return 0.02 + min(float(self.data.qpos[self.hazard_n_qadr]), float(self.data.qpos[self.hazard_s_qadr]))

    def hazard_active_time_s(self) -> float:
        if not self._circuit_activated:
            return 0.0
        return max(0.0, self.game.seconds - self._circuit_start_t)

    def hazard_is_safe_window(self, min_remaining_s: float = 1.65) -> bool:
        """Player-visible safe transit status (mirrors the green/cyan overhead transit beacons)."""
        if "hazard_bar_enforcement" in self.game.off:
            return True
        if not self._circuit_activated:
            return False
        rem = hazard_open_time_remaining(self.layout, self.hazard_active_time_s(), circuit_active=True)
        return rem >= min_remaining_s and self.hazard_physical_gap_half_m() >= 0.70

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
    # Core physics step, mechanical couplings, detectors, and 20 Hz recording
    # ------------------------------------------------------------------
    def step_control(self, base_vel_des, arm_q_des, hand_q_des) -> None:
        """Advance simulation by one control step (0.01 s = 5 physics steps of 0.002 s)."""
        if self.game.over:
            return

        loaded = self.held_cube is not None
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
        self._hand_q_cmd = np.clip(np.asarray(hand_q_des, dtype=float), self.hand_lo, self.hand_hi)

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, self._hand_q_cmd):
            self.data.ctrl[aid] = val

        # Mechanically linked Sliding Glass Security Gate: driven purely by live Button 1 spring compression!
        b1_dep = self.button_depression_m("button_1")
        b1_thresh = float(self.game.number["button_depression_threshold_m"])
        gate_powered = (b1_dep >= b1_thresh) or (
            "dual_button_and_lever_enforcement" in self.game.off and self.game.button_1_ever_pressed
        )
        gate_target = GATE_STROKE_Y if gate_powered else 0.0
        self.data.ctrl[self.gate_n_aid] = gate_target
        self.data.ctrl[self.gate_s_aid] = gate_target

        # Sweeping Emancipation / Crusher Hazard Bar actuator targets
        if "hazard_bar_enforcement" in self.game.off:
            hz_target = HAZARD_BAR_STROKE_Y
        else:
            gap_h = hazard_gap_half(self.layout, self.hazard_active_time_s(), circuit_active=self._circuit_activated)
            hz_target = max(0.0, min(HAZARD_BAR_STROKE_Y, gap_h - 0.02))
        self.data.ctrl[self.hazard_n_aid] = hz_target
        self.data.ctrl[self.hazard_s_aid] = hz_target

        # Elevated Pedestal Dropper Containment Rails retract ONLY once Release Lever is latched past 45 deg
        drop_target = DROPPER_RAIL_STROKE_Y if self.game.release_lever_latched else 0.0
        self.data.ctrl[self.dropper_n_aid] = drop_target
        self.data.ctrl[self.dropper_s_aid] = drop_target

        # Chamberlock Exit Door slides open ONLY once Chamberlock unlock conditions are satisfied
        exit_target = EXIT_DOOR_STROKE_X if self.game.chamberlock_unlocked else 0.0
        self.data.ctrl[self.exit_l_aid] = exit_target
        self.data.ctrl[self.exit_r_aid] = exit_target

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
        robot_touch_cube: set[str] = set()
        cube_touch_btn: dict[str, set[str]] = {"button_1": set(), "button_2": set()}
        robot_touch_btn: dict[str, bool] = {"button_1": False, "button_2": False}
        hazard_contact = False

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)
            # Check robot or held cube contacting active Hazard Bar
            if g1 in self.hazard_gids or g2 in self.hazard_gids:
                other = g2 if g1 in self.hazard_gids else g1
                if other in self.robot_gids:
                    hazard_contact = True
                elif self.held_cube is not None and other in self.cube_info[self.held_cube]["gids"]:
                    hazard_contact = True

            # Check robot contacting Super Button pads directly
            for bname, pgids in self.btn_pad_gids.items():
                if (g1 in pgids and g2 in self.robot_gids) or (g2 in pgids and g1 in self.robot_gids):
                    robot_touch_btn[bname] = True

            # Check cubes contacting Allegro thumb/fingers, robot, or Super Button pads
            for cname, info in self.cube_info.items():
                cgids = info["gids"]
                if g1 in cgids or g2 in cgids:
                    other = g2 if g1 in cgids else g1
                    if other in self.thumb_gids:
                        thumb_touch.add(cname)
                    if other in self.finger_gids:
                        finger_touch.add(cname)
                    if other in self.robot_gids:
                        robot_touch_cube.add(cname)
                    for bname, pgids in self.btn_pad_gids.items():
                        if other in pgids:
                            cube_touch_btn[bname].add(cname)

        # 1. Pure bilateral multi-finger contact grasp (thumb AND >=1 opposing finger), floor-shove, and throw detectors
        hand_closing = float(np.mean(self._hand_q_cmd[[1, 5, 9]])) > 0.60
        held_now = None
        for cname, info in self.cube_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            grasped = (cname in thumb_touch) and (cname in finger_touch) and hand_closing and float(ppos[2]) > 0.015
            ev = self._grasp_held[cname].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen("cube_picked_up", cube=cname, kind=info["kind"])
            elif ev == "ended":
                self.game.happen("cube_dropped", cube=cname)
            if self._grasp_held[cname].on:
                held_now = cname

            shove_d = self._shove_monitors[cname].step(
                DT_CTRL,
                (float(ppos[0]), float(ppos[1])),
                float(ppos[2]),
                spd,
                is_held=self._grasp_held[cname].on,
                robot_touching=(cname in robot_touch_cube),
            )
            if shove_d > 0.0:
                self.game.happen("cube_shoved_on_floor", cube=cname, distance_m=shove_d)

            throw_v = self._throw_monitors[cname].step(
                DT_CTRL,
                is_held=self._grasp_held[cname].on,
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
            )
            if throw_v > 0.0:
                self.game.happen("cube_thrown", cube=cname, speed_mps=throw_v)

        self.held_cube = held_now

        # 2. Real spring-loaded Super Button 1 & Button 2 compression detectors
        for bname in ("button_1", "button_2"):
            bx, by = self.layout[bname]["pos"]
            cands = []
            for cname, info in self.cube_info.items():
                ppos = d.xpos[info["bid"]]
                pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
                spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
                cands.append(
                    {
                        "name": cname,
                        "rel_xy": (float(ppos[0]) - bx, float(ppos[1]) - by),
                        "z": float(ppos[2]),
                        "speed": spd,
                        "held": bool(self._grasp_held[cname].on),
                        "touching_pad": cname in cube_touch_btn[bname],
                    }
                )
            dep = self.button_depression_m(bname)
            bev, bcube = self._btn_monitors[bname].step(
                DT_CTRL,
                depression_m=dep,
                cube_candidates=cands,
                robot_touching_button=robot_touch_btn[bname],
            )
            if bev == "pressed":
                if bname == "button_1" and not self._circuit_activated:
                    self._circuit_activated = True
                    self._circuit_start_t = self.game.seconds
                self.game.happen(
                    f"{bname}_pressed",
                    cube=bcube,
                    depression_mm=round(dep * 1000.0, 2),
                )
            elif bev == "released":
                self.game.happen(
                    f"{bname}_released",
                    cube=bcube,
                    depression_mm=round(dep * 1000.0, 2),
                )
            elif bev == "arm_nudge":
                self.game.happen(
                    "arm_button_nudge_attempt",
                    button=bname,
                    depression_mm=round(dep * 1000.0, 2),
                )

        # 3. Mechanically linked Sliding Glass Security Gate detector
        gn, gs = self.gate_slides_m()
        gev = self._gate_monitor.step(DT_CTRL, gn, gs)
        if gev == "opened":
            self.game.happen("security_gate_opened", slide_m=round(min(gn, gs), 3))
        elif gev == "closed":
            self.game.happen("security_gate_closed", slide_m=round(min(gn, gs), 3))

        # 4. Hinged Aperture Release Lever detent detector (>= 45 deg)
        ang = self.lever_angle_rad()
        if self._lever_monitor.step(DT_CTRL, ang):
            self.game.happen("release_lever_pulled", angle_deg=round(math.degrees(ang), 1))

        # 5. Gravity-dropped Companion Cube B on lower pickup tray detector
        cb_info = self.cube_info["cube_b"]
        cb_pos = d.xpos[cb_info["bid"]]
        cb_vel = d.qvel[cb_info["dadr"] : cb_info["dadr"] + 3]
        cb_spd = float(math.sqrt(cb_vel[0] ** 2 + cb_vel[1] ** 2 + cb_vel[2] ** 2))
        drx, dry = self.layout["dropper"]["pos"]
        if self._dropper_monitor.step(
            DT_CTRL,
            lever_latched=self.game.release_lever_latched,
            rel_xy=(float(cb_pos[0]) - drx, float(cb_pos[1]) - dry),
            z_m=float(cb_pos[2]),
            speed_mps=cb_spd,
            is_held=self._grasp_held["cube_b"].on,
        ):
            self.game.happen("companion_cube_dropped", tray_z_m=round(float(cb_pos[2]), 3))

        # 6. Sweeping Emancipation / Crusher Hazard Bar collision detector
        hz_enforced = "hazard_bar_enforcement" not in self.game.off
        if self._hazard_monitor.step(DT_CTRL, hazard_contact, enforced=hz_enforced):
            rx, ry = self.robot_xy()
            self.game.happen(
                "hazard_bar_strike",
                robot_xy=[round(rx, 3), round(ry, 3)],
                gap_half_m=round(self.hazard_physical_gap_half_m(), 3),
            )

        # 7. Chamberlock Exit Door physical open detector
        el, er = self.exit_door_slides_m()
        if self._exit_monitor.step(DT_CTRL, self.game.chamberlock_unlocked, el, er):
            self.game.happen("chamberlock_cleared", door_slide_m=round(min(el, er), 3))

    def _update_visual_indicators(self) -> None:
        m = self.model
        b1_on = self.game.button_1_pressed or (
            "dual_button_and_lever_enforcement" in self.game.off and self.game.button_1_ever_pressed
        )
        m.geom_matid[self.btn_ring_gids["button_1"]] = self._mat_cyan if b1_on else self._mat_orange
        m.geom_matid[self.btn_ring_gids["button_2"]] = self._mat_cyan if self.game.button_2_pressed else self._mat_orange
        for gid in self.gate_led_gids:
            m.geom_matid[gid] = self._mat_cyan if self.game.security_gate_open else self._mat_orange
        m.geom_matid[self.lever_ring_gid] = self._mat_cyan if self.game.release_lever_latched else self._mat_orange
        m.geom_matid[self.dropper_ring_gid] = self._mat_cyan if self.game.release_lever_latched else self._mat_orange
        m.geom_matid[self.exit_lamp_b1_gid] = self._mat_cyan if b1_on else self._mat_orange
        m.geom_matid[self.exit_lamp_lv_gid] = self._mat_cyan if self.game.release_lever_latched else self._mat_orange
        m.geom_matid[self.exit_lamp_b2_gid] = self._mat_cyan if self.game.button_2_pressed else self._mat_orange

        hz_safe = self.hazard_is_safe_window(min_remaining_s=1.0)
        for gid in self.hazard_beacon_gids:
            m.geom_matid[gid] = self._mat_green if hz_safe else self._mat_red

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
            "held_cube": self.held_cube,
            "button_1_mm": round(self.button_depression_m("button_1") * 1000.0, 2),
            "button_2_mm": round(self.button_depression_m("button_2") * 1000.0, 2),
            "button_1_pressed": bool(self.game.button_1_pressed),
            "button_2_pressed": bool(self.game.button_2_pressed),
            "gate_open": bool(self.game.security_gate_open),
            "lever_latched": bool(self.game.release_lever_latched),
            "companion_dropped": bool(self.game.companion_cube_dropped),
            "hazard_safe": bool(self.hazard_is_safe_window(min_remaining_s=1.0)),
            "source_score": round(float(self.game.source_score), 2),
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
        steps: int = 120,
    ) -> np.ndarray:
        """Damped least-squares 6-DOF UR5e arm IK using exact quaternion error (no 180-deg singularity)."""
        m, d = self.model, self.data
        dtmp = self._ik_data
        dtmp.qpos[:] = d.qpos[:]
        q = np.array([d.qpos[a] for a in self.arm_qadr]) if q_init is None else np.array(q_init, dtype=float)
        q_ref = Q_HOME if q_ref is None else np.asarray(q_ref, dtype=float)
        q_des = np.zeros(4, dtype=float)
        q_cur = np.zeros(4, dtype=float)
        er_loc = np.zeros(3, dtype=float)
        mujoco.mju_mat2Quat(q_des, np.asarray(target_mat, dtype=float).ravel())
        jacp = np.zeros((3, m.nv))
        jacr = np.zeros((3, m.nv))
        for _ in range(steps):
            for adr, val in zip(self.arm_qadr, q):
                dtmp.qpos[adr] = val
            mujoco.mj_forward(m, dtmp)
            ep = target_pos - dtmp.site_xpos[self.grip_sid]
            R_cur = dtmp.site_xmat[self.grip_sid].reshape(3, 3)
            mujoco.mju_mat2Quat(q_cur, dtmp.site_xmat[self.grip_sid])
            mujoco.mju_subQuat(er_loc, q_des, q_cur)
            er = R_cur @ er_loc
            if np.linalg.norm(ep) < 5e-4 and np.linalg.norm(er) < 2e-3:
                break
            mujoco.mj_jacSite(m, dtmp, jacp, jacr, self.grip_sid)
            J = np.vstack([jacp[:, self.arm_dadr], jacr[:, self.arm_dadr]])
            Jpinv = J.T @ np.linalg.inv(J @ J.T + 0.0025 * np.eye(6))
            dq = Jpinv @ np.concatenate([ep, 0.85 * er]) + 0.04 * (np.eye(6) - Jpinv @ J) @ (q_ref - q)
            q = np.clip(q + np.clip(dq, -0.28, 0.28), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(self, q_target: np.ndarray, hand_target: np.ndarray, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        h0 = self._hand_q_cmd.copy()
        ht = np.asarray(hand_target, dtype=float)
        hold_xy = self.robot_xy()
        hold_yaw = self.robot_yaw()
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            rx, ry = self.robot_xy()
            ryaw = self.robot_yaw()
            vx = 6.0 * (hold_xy[0] - rx)
            vy = 6.0 * (hold_xy[1] - ry)
            vw = 5.0 * _wrap_angle(hold_yaw - ryaw)
            self.step_control((vx, vy, vw), q0 + s * (q_target - q0), h0 + s * (ht - h0))

    # ------------------------------------------------------------------
    # Shared low-level robot skills (called identically by all plans)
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
        timeout_s: float = 35.0,
        tol_m: float = 0.035,
        direct: bool = False,
        speed_hint: int = 2,
    ) -> bool:
        """Drive wheeled mobile base along A* path to `(target_xy, target_yaw)`."""
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        if direct:
            path = [start_xy, (float(target_xy[0]), float(target_xy[1]))]
        else:
            obs = self._obs_open if self.game.security_gate_open else self._obs_closed
            clr = ROBOT_CLEARANCE_LOADED if self.held_cube is not None else ROBOT_CLEARANCE_FREE
            path = shortest_path_2d(start_xy, target_xy, obs, clearance=clr, step=0.22)
            if path is None:
                path = shortest_path_2d(start_xy, target_xy, self._obs_open, clearance=0.35, step=0.22)
            if path is None:
                path = [start_xy, (float(target_xy[0]), float(target_xy[1]))]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        for wp_idx, wp in enumerate(waypoints):
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.10
            while not self.game.over and (self.game.seconds - t_start) < timeout_s:
                rx, ry = self.robot_xy()
                ryaw = self.robot_yaw()
                dx, dy = wp[0] - rx, wp[1] - ry
                dist = math.hypot(dx, dy)
                des_yaw = target_yaw if (is_last and target_yaw is not None and dist < 0.45) else math.atan2(dy, dx)
                yaw_err = _wrap_angle(des_yaw - ryaw) if des_yaw is not None else 0.0
                if (
                    dist <= wp_tol
                    and (not is_last or self.robot_speed() <= 0.12)
                    and (not is_last or target_yaw is None or abs(yaw_err) <= 0.045)
                ):
                    break

                loaded = self.held_cube is not None
                cruise = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
                if is_last:
                    v_brake = math.sqrt(max(0.0, 2.6 * dist))
                    spd = min(cruise, max(0.09, min(2.2 * dist, v_brake)))
                else:
                    spd = min(cruise, max(0.28, 2.2 * dist))
                if loaded and abs(yaw_err) > 0.70 and dist > 0.18:
                    spd = min(spd, 0.35)
                vx = spd * dx / max(dist, 1e-6)
                vy = spd * dy / max(dist, 1e-6)
                w_lim = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
                vw = float(np.clip(2.4 * yaw_err, -w_lim, w_lim))
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._hand_q_cmd)

        for _ in range(22):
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

    def _stand_pose_for_cube(self, cube_name: str) -> tuple[tuple[float, float], float]:
        """Compute clean stand pose facing the live world position of `cube_name`."""
        pos = self.cube_pos(cube_name)
        cx, cy = float(pos[0]), float(pos[1])
        # If Cube B is still in/near the East Pedestal Dropper, always approach from its open West front
        drx, dry = self.layout["dropper"]["pos"]
        if cube_name == "cube_b" and math.hypot(cx - drx, cy - dry) < 0.45:
            return ((cx - 0.58, cy), 0.0)
        # If Cube A is resting on Button 1 or Button 2, reuse that button's clear stand pose
        for bname in ("button_1", "button_2"):
            bx, by = self.layout[bname]["pos"]
            if math.hypot(cx - bx, cy - by) < 0.30:
                return (tuple(self.layout[bname]["stand"]), float(self.layout[bname]["stand_yaw"]))
        # Default: use cube's spawn stand pose shifted by any live displacement
        spec = self.cube_info[cube_name]["spec"]
        dx0 = float(spec["stand"][0]) - float(spec["pos"][0])
        dy0 = float(spec["stand"][1]) - float(spec["pos"][1])
        sx = max(-CHAMBER_HALF_X + 0.42, min(CHAMBER_HALF_X - 0.42, cx + dx0))
        sy = max(-CHAMBER_HALF_Y + 0.42, min(CHAMBER_HALF_Y - 0.42, cy + dy0))
        yaw = math.atan2(cy - sy, cx - sx)
        return ((sx, sy), yaw)

    def grasp_cube(self, cube_name: str) -> bool:
        """Drive to `cube_name`, pinch its top 34 mm rubberized grip bar with 4 Allegro fingers, and lift."""
        if self.game.over or cube_name not in self.cube_info:
            return False
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)
        stand_xy, stand_yaw = self._stand_pose_for_cube(cube_name)
        ok = self.drive_to(stand_xy, target_yaw=stand_yaw, dest_name=f"pickup_{cube_name}", tol_m=0.03)
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{cube_name}", speed_hint=1)
        handle_p = self.data.site_xpos[self.cube_info[cube_name]["handle_sid"]].copy()
        # Handle bar is 34 mm thick along cube local Y -> 3 fingers & thumb oppose along local Y (cube_yaw + pi/2).
        # Prefer rel_jaw in (-pi/4, +3*pi/4] so UR5e wrist_2 stays on the collision-free +Y branch (never -pi/2).
        jaw_yaw = _wrap_angle(self.cube_yaw(cube_name) + math.pi / 2.0)
        if math.cos(_wrap_angle(jaw_yaw - self.robot_yaw() - math.pi / 4.0)) < 0.0:
            jaw_yaw = _wrap_angle(jaw_yaw + math.pi)
        R_grasp = _hand_down_mat(jaw_yaw)
        # Center middle finger (palm_y=0) over handle center so all 3 fingers + opposing thumb clamp squarely
        center_off = R_grasp @ np.array([0.0, 0.0205, 0.0])

        q_pre = self.solve_ik(handle_p + center_off + np.array([0.0, 0.0, 0.14]), R_grasp, Q_HOME, Q_HOME, steps=120)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.30)
        tgt_grasp = handle_p + center_off + np.array([0.0, 0.0, -0.004])
        q_grasp = self.solve_ik(tgt_grasp, R_grasp, q_pre, Q_HOME, steps=120)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.38)
        # Compensate UR5e joint gravity sag so grip_site lands within <2 mm of the handle bar before closing
        err = tgt_grasp - self.data.site_xpos[self.grip_sid]
        if float(np.linalg.norm(err)) > 0.004:
            q_grasp = self.solve_ik(tgt_grasp + np.clip(err, -0.045, 0.045), R_grasp, q_grasp, Q_HOME, steps=100)
            self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.24)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.08)

        # Close all 4 Allegro fingers around handle bar with real multi-finger friction (zero welds!)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.36)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.14)
        # Lift 0.18 m vertically, clear of dropper tray and floor
        q_lift = self.solve_ik(handle_p + center_off + np.array([0.0, 0.0, 0.18]), R_grasp, q_grasp, Q_CARRY, steps=120)
        self.move_arm_smooth(q_lift, Q_AL_CLOSE, 0.48)
        # Tuck neatly toward rover carry pose while holding heavy 2.2 kg cube stably
        self.move_arm_smooth(Q_CARRY, Q_AL_CLOSE, 0.40)
        return self.held_cube == cube_name

    def place_on_button(self, button_name: str) -> bool:
        """Carry held 2.2 kg cube to `button_name`, lower cleanly onto the red spring pad, and release."""
        if self.game.over or button_name not in self.btn_top_sids or self.held_cube is None:
            return False
        btn = self.layout[button_name]
        ok = self.drive_to(
            tuple(btn["stand"]),
            target_yaw=float(btn["stand_yaw"]),
            dest_name=f"place_{button_name}",
            tol_m=0.03,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"place:{button_name}", speed_hint=1)
        pad_top = self.data.site_xpos[self.btn_top_sids[button_name]].copy()
        yaw = self.robot_yaw()
        # Keep 4 fingers aligned cleanly across handle while lowering straight onto center of red pad
        R_place = _hand_down_mat(_wrap_angle(yaw + math.pi / 2.0))
        cube_name = self.held_cube
        if cube_name is not None:
            jy = _wrap_angle(self.cube_yaw(cube_name) + math.pi / 2.0)
            if math.cos(_wrap_angle(jy - yaw - math.pi / 4.0)) < 0.0:
                jy = _wrap_angle(jy + math.pi)
            R_place = _hand_down_mat(jy)
        center_off = R_place @ np.array([0.0, 0.0205, 0.0])

        # Target grip_site just above resting handle height on spring pad, relax & lift clear before retracting
        pre_pos = pad_top + center_off + np.array([0.0, 0.0, CUBE_HANDLE_Z + 0.20])
        set_pos = pad_top + center_off + np.array([0.0, 0.0, CUBE_HANDLE_Z + 0.008])

        q_pre = self.solve_ik(pre_pos, R_place, self._arm_q_cmd, Q_CARRY, steps=120)
        self.move_arm_smooth(q_pre, Q_AL_CLOSE, 0.36)
        q_set = self.solve_ik(set_pos, R_place, q_pre, Q_HOME, steps=120)
        self.move_arm_smooth(q_set, Q_AL_CLOSE, 0.44)
        self.move_arm_smooth(q_set, Q_AL_CLOSE, 0.10)
        # Phase 1: swing thumb sideways and relax finger pinch at q_set so cube seats cleanly onto the red pad
        q_al_half = np.array(
            [0.0, 0.45, 0.35, 0.25, 0.0, 0.45, 0.35, 0.25, 0.0, 0.45, 0.35, 0.25, 0.40, 0.02, 0.20, 0.15],
            dtype=float,
        )
        self.move_arm_smooth(q_set, q_al_half, 0.18)
        # Phase 2: lift wrist +8 cm while hyper-extending fingers & thumb cleanly away from handle & cube roof
        rel_pos = set_pos + np.array([0.0, 0.0, 0.080])
        q_rel = self.solve_ik(rel_pos, R_place, q_set, Q_HOME, steps=100)
        self.move_arm_smooth(q_rel, Q_AL_RELEASE, 0.28)
        self.move_arm_smooth(q_rel, Q_AL_RELEASE, 0.06)
        q_ret = self.solve_ik(pre_pos, R_place, q_rel, Q_HOME, steps=100)
        self.move_arm_smooth(q_ret, Q_AL_RELEASE, 0.24)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.26)
        return True

    def wait_for_gate_open(self, timeout_s: float = 3.0) -> bool:
        """Hold stationary until Button 1 spring settles and Sliding Glass Security Gate opens."""
        self.set_action_label("await:security_gate", speed_hint=1)
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < timeout_s:
            if self.game.security_gate_open:
                return True
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
        return bool(self.game.security_gate_open)

    def cross_hazard_corridor(self, direction: str = "east", wait_for_hazard: bool = True) -> bool:
        """Cross the central Emancipation / Crusher Hazard Bar corridor Eastbound or Westbound.

        - `wait_for_hazard=True` (`win`): stages at safe threshold, waits until the sweeping
          bars retract into the wide-open green transit window, and sprints cleanly across.
        - `wait_for_hazard=False` (`lose`): drives directly across without timing the sweep.
        """
        hz = self.layout["hazard"]
        if direction == "east":
            stage_near = tuple(hz["west_stage"])
            stage_far = tuple(hz["east_stage"])
            face_yaw = 0.0
        else:
            stage_near = tuple(hz["east_stage"])
            stage_far = tuple(hz["west_stage"])
            face_yaw = math.pi

        if not self.drive_to(stage_near, target_yaw=face_yaw, dest_name=f"stage_{direction}", tol_m=0.04):
            return False
        if self.game.over:
            return False

        if wait_for_hazard:
            self.set_action_label("wait:hazard_window", speed_hint=1)
            needed_rem = 2.15 if self.held_cube is not None else 1.80
            waited = False
            t0 = self.game.seconds
            while not self.game.over and not self.hazard_is_safe_window(min_remaining_s=needed_rem):
                if not waited:
                    waited = True
                    self.game.happen("hazard_wait_started", direction=direction)
                if (self.game.seconds - t0) > 14.0:
                    break
                self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)

        if self.game.over:
            return False

        ok = self.drive_to(
            stage_far,
            target_yaw=face_yaw,
            dest_name=f"cross_{direction}",
            direct=True,
            tol_m=0.05,
            speed_hint=1,
        )
        if ok and not self.game.over:
            self.game.happen("hazard_transit_cleared", direction=direction)
        return ok

    def pull_release_lever(self) -> bool:
        """Drive to the Hinged Aperture Release Lever inside the East Vault and swing past 45 deg."""
        if self.game.over:
            return False
        lv = self.layout["lever"]
        face_yaw = float(lv["stand_yaw"])
        # Lift arm above lever height (~0.74 m) before approaching so Allegro fingers never bump lever_lug_c
        q_approach = np.clip(Q_HOME + np.array([0.0, -0.60, -0.45, 1.05, 0.0, 0.0]), self.arm_lo, self.arm_hi)
        self.move_arm_smooth(q_approach, Q_AL_OPEN, 0.24)
        ok = self.drive_to(
            tuple(lv["stand"]),
            target_yaw=face_yaw,
            dest_name="release_lever",
            tol_m=0.03,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("pull:release_lever", speed_hint=1)
        tip_p = self.data.site_xpos[self.lever_tip_sid].copy()
        # Lever lug is 32 mm along Y -> 3 fingers & thumb oppose along Y (yaw = pi/2)
        R_lever = _hand_down_mat(math.pi / 2.0)
        center_off = R_lever @ np.array([0.0, 0.0205, 0.0])
        q_pre = self.solve_ik(tip_p + center_off + np.array([0.0, 0.0, 0.13]), R_lever, Q_HOME, Q_HOME, steps=120)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.30)
        tgt_lv = tip_p + center_off + np.array([0.0, 0.0, -0.012])
        q_gr = self.solve_ik(tgt_lv, R_lever, q_pre, Q_HOME, steps=120)
        self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.34)
        err = tgt_lv - self.data.site_xpos[self.grip_sid]
        if float(np.linalg.norm(err)) > 0.004:
            q_gr = self.solve_ik(tgt_lv + np.clip(err, -0.045, 0.045), R_lever, q_gr, Q_HOME, steps=100)
            self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.24)
        self.move_arm_smooth(q_gr, Q_AL_CLOSE, 0.34)

        # Swing lever smoothly along its circular hinge arc (0 -> 72 deg = 1.26 rad)
        lx0, ly0 = float(lv["pos"][0]), float(lv["pos"][1])
        lz0 = LEVER_BASE_Z + 0.02
        sdir = float(lv["swing_dir"])
        q_cur = q_gr.copy()
        for ang in np.linspace(0.14, 1.26, 11):
            if self.game.over:
                break
            wy = ly0 + sdir * LEVER_LEN * math.sin(ang)
            wz = lz0 + LEVER_LEN * math.cos(ang)
            q_cur = self.solve_ik(np.array([lx0, wy, wz], dtype=float) + center_off, R_lever, q_cur, Q_HOME, steps=70)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.09)

        # Hold past 45 deg detent so Dropper Rails physically unlatch; if grazed, follow through with Allegro fist push
        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.22)
        if not self.game.release_lever_latched and not self.game.over:
            ang0 = max(0.0, self.lever_angle_rad())
            wy_back = ly0 + sdir * (LEVER_LEN * math.sin(ang0) - 0.085)
            wz_back = lz0 + LEVER_LEN * math.cos(ang0)
            q_f0 = self.solve_ik(np.array([lx0, wy_back, wz_back + 0.10], dtype=float), R_lever, q_cur, Q_HOME, steps=80)
            self.move_arm_smooth(q_f0, Q_AL_FIST, 0.22)
            q_f1 = self.solve_ik(np.array([lx0, wy_back, wz_back - 0.01], dtype=float), R_lever, q_f0, Q_HOME, steps=80)
            self.move_arm_smooth(q_f1, Q_AL_FIST, 0.20)
            q_cur = q_f1.copy()
            for ang in np.linspace(max(0.20, ang0), 1.26, 8):
                if self.game.over:
                    break
                wy = ly0 + sdir * LEVER_LEN * math.sin(ang)
                wz = lz0 + LEVER_LEN * math.cos(ang)
                q_cur = self.solve_ik(np.array([lx0, wy, wz], dtype=float), R_lever, q_cur, Q_HOME, steps=60)
                self.move_arm_smooth(q_cur, Q_AL_FIST, 0.09)
            self.move_arm_smooth(q_cur, Q_AL_FIST, 0.22)

        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.20)
        wy_end = ly0 + sdir * LEVER_LEN * math.sin(1.26)
        wz_end = lz0 + LEVER_LEN * math.cos(1.26)
        q_lift = self.solve_ik(np.array([lx0, wy_end, wz_end + 0.16], dtype=float) + center_off, R_lever, q_cur, Q_HOME, steps=80)
        self.move_arm_smooth(q_lift, Q_AL_OPEN, 0.22)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.26)
        return bool(self.game.release_lever_latched)

    def wait_for_companion_drop(self, timeout_s: float = 3.5) -> bool:
        """Hold until Companion Cube B drops by gravity onto the lower pickup tray and settles."""
        self.set_action_label("await:companion_drop", speed_hint=1)
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < timeout_s:
            if self.game.companion_cube_dropped:
                return True
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
        return bool(self.game.companion_cube_dropped)
