"""Pure-physics MuJoCo 4.2.0 simulation runtime and shared robot skills for Outer Wilds.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Every Nomai
Projection Stone, spring-loaded Pedestal Socket, Hinged Orb-Track Lever, Split
Armored Core Containment Shutter, Fragile Advanced Warp Core, Sweeping
Sand-Column / Solar-Flare Thermal Pulse, and recessed Vessel Warp Socket operates
purely through real MuJoCo contacts and joints (zero welds, zero gluing, zero
teleportation).
"""

from __future__ import annotations

import gzip
import json
import math
import pathlib

import mujoco
import numpy as np

from env.detect import (
    FloorShoveMonitor,
    Held,
    OrbLeverMonitor,
    PedestalSocketMonitor,
    ShutterSlideMonitor,
    ShutterTamperMonitor,
    ThermalPulseMonitor,
    ThrowMonitor,
    VesselSocketMonitor,
    WarpCoreExtractionMonitor,
    WarpCoreFragilityMonitor,
)
from env.layout import (
    CHAMBER_HALF_X,
    CHAMBER_HALF_Y,
    LEVER_BASE_Z,
    LEVER_LEN,
    PULSE_BAR_STROKE_Y,
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    SHUTTER_STROKE_Y,
    STONE_HANDLE_Z,
    WARP_CORE_HANDLE_Z,
    WARP_IRIS_STROKE_Y,
    shortest_path_2d,
    static_obstacles,
    thermal_pulse_gap_half,
    thermal_pulse_open_time_remaining,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

# Compact, balanced Universal Robots UR5e (6-DOF) + Wonik Allegro Right Hand (16-DOF) postures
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

# Compact, balanced elbow-up UR5e travel postures with palm +X straight down (-Z)
Q_HOME = np.array([2.3813, -2.1156, 2.0230, 0.0926, 0.8106, -1.5708], dtype=float)
Q_CARRY = np.array([2.4477, -2.0211, 2.2855, -0.2641, 0.8769, -1.5709], dtype=float)

# Wonik Allegro 16-DOF multi-finger hand postures (204 mm open aperture -> 8.6 mm closed pinch)
Q_AL_OPEN = np.array(
    [0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 0.45, 0.05, 0.05, 0.05],
    dtype=float,
)
Q_AL_PRECLOSE = np.array(
    [0.0, 0.10, 0.10, 0.10, 0.0, 0.10, 0.10, 0.10, 0.0, 0.10, 0.10, 0.10, 1.32, 0.10, 0.10, 0.10],
    dtype=float,
)
Q_AL_CLOSE = np.array(
    [0.0, 1.60, 1.55, 1.45, 0.0, 1.60, 1.55, 1.45, 0.0, 1.60, 1.55, 1.45, 1.39, 0.30, 1.30, 1.05],
    dtype=float,
)
Q_AL_FIST = np.array(
    [0.0, 1.35, 1.45, 1.25, 0.0, 1.35, 1.45, 1.25, 0.0, 1.35, 1.45, 1.25, 1.35, 0.55, 1.20, 1.10],
    dtype=float,
)

# Identical physical base limits shared across all plans
BASE_MAX_SPEED_FREE = 1.65
BASE_MAX_SPEED_STONE = 1.36
BASE_MAX_SPEED_CORE = 1.18  # gentle carry speed for fragile Advanced Warp Core
BASE_MAX_YAW_FREE = 2.05
BASE_MAX_YAW_LOADED = 1.32
BASE_MAX_ACCEL = 3.1
BASE_MAX_ACCEL_CORE = 2.2
BASE_MAX_ANG_ACCEL = 3.6


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _hand_down_mat(yaw: float) -> np.ndarray:
    """Proper SO(3) (det=+1): palm +X straight down (-Z), 3 fingers (+Z) along yaw, palm +Y along yaw+pi/2."""
    return _rot_z(yaw) @ np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])


class AshTwinVaultEnv:
    """MuJoCo 4.2.0 runtime environment for Outer Wilds: Ash Twin Project Warp Core Extraction."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_open = static_obstacles(layout, include_pulse_barrier=False, include_sockets=True)
        self._obs_blocked = static_obstacles(layout, include_pulse_barrier=True, include_sockets=True)

        # Physical event detectors (stepped every 100 Hz control tick)
        num = game.number
        self._grasp_held = {s["name"]: Held(start_s=0.05, end_s=0.08) for s in layout["stones"]}
        self._grasp_held["warp_core"] = Held(start_s=0.05, end_s=0.08)

        self._sock_monitors = {
            "socket_1": PedestalSocketMonitor(
                depression_threshold_m=float(num["socket_depression_threshold_m"]),
                press_hold_s=float(num["socket_hold_s"]),
                release_hold_s=float(num["socket_release_hold_s"]),
            ),
            "socket_2": PedestalSocketMonitor(
                depression_threshold_m=float(num["socket_depression_threshold_m"]),
                press_hold_s=float(num["socket_hold_s"]),
                release_hold_s=float(num["socket_release_hold_s"]),
            ),
        }
        self._lever_monitor = OrbLeverMonitor(
            detent_rad=float(num["orb_lever_detent_rad"]),
            hold_s=float(num["orb_lever_hold_s"]),
        )
        self._shutter_monitor = ShutterSlideMonitor(open_threshold_m=float(num["shutter_open_threshold_m"]))
        self._tamper_monitor = ShutterTamperMonitor(hold_s=0.08)
        self._extract_monitor = WarpCoreExtractionMonitor(extract_dist_m=float(num["warp_core_extract_dist_m"]))
        self._fragility_monitor = WarpCoreFragilityMonitor(
            impact_limit_mps=float(num["warp_core_impact_limit_mps"]),
            tilt_limit_deg=float(num["warp_core_tilt_limit_deg"]),
        )
        self._vessel_monitor = VesselSocketMonitor(hold_s=float(num["vessel_socket_hold_s"]))
        self._pulse_monitor = ThermalPulseMonitor(hold_s=float(num["thermal_pulse_strike_hold_s"]))
        self._shove_monitors = {
            s["name"]: FloorShoveMonitor(max_slide_m=float(num["floor_shove_dist_m"]))
            for s in layout["stones"]
        }
        self._throw_monitors = {
            name: ThrowMonitor(min_horiz_speed_mps=float(num["throw_speed_mps"]))
            for name in [*[s["name"] for s in layout["stones"]], "warp_core"]
        }

        # Runtime state
        self.held_object: str | None = None
        self._pulse_activated = False
        self._pulse_start_t = 0.0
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

        self.al_jids = [self._jnt(n) for n in AL_JNAMES]
        self.al_qadr = [int(m.jnt_qposadr[j]) for j in self.al_jids]
        self.al_aids = [self._act(n) for n in AL_ANAMES]
        self.al_lo = np.array([m.jnt_range[j, 0] for j in self.al_jids])
        self.al_hi = np.array([m.jnt_range[j, 1] for j in self.al_jids])
        self.grip_sid = self._site("grip_site")
        self.robot_bid = self._body("robot_base")

        # Robot body & bilateral multi-finger geom sets for real contact detection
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

        # Pedestal Sockets 1 & 2
        self.sock_qadr = {
            "socket_1": int(m.jnt_qposadr[self._jnt("socket_1_slide")]),
            "socket_2": int(m.jnt_qposadr[self._jnt("socket_2_slide")]),
        }
        self.sock_pad_gids = {
            "socket_1": {self._geom("socket_1_pad_c")},
            "socket_2": {self._geom("socket_2_pad_c")},
        }
        self.sock_top_sids = {
            "socket_1": self._site("socket_1_pad_top"),
            "socket_2": self._site("socket_2_pad_top"),
        }
        self.sock_ring_gids = {
            "socket_1": self._geom("socket_1_status_ring"),
            "socket_2": self._geom("socket_2_status_ring"),
        }

        # Hinged Nomai Orb-Track Lever
        self.lever_qadr = int(m.jnt_qposadr[self._jnt("orb_lever_hinge")])
        self.lever_tip_sid = self._site("orb_lever_tip")
        self.lever_ring_gid = self._geom("lever_status_ring")

        # Split Armored Core Containment Shutter
        self.shutter_n_qadr = int(m.jnt_qposadr[self._jnt("shutter_n_slide")])
        self.shutter_s_qadr = int(m.jnt_qposadr[self._jnt("shutter_s_slide")])
        self.shutter_n_aid = self._act("act_shutter_n")
        self.shutter_s_aid = self._act("act_shutter_s")
        self.shutter_gids = {self._geom("shutter_n_c"), self._geom("shutter_s_c")}
        self.chamber_led_gids = [
            self._geom("chamber_status_ring"),
            self._geom("shutter_n_led"),
            self._geom("shutter_s_led"),
        ]

        # Sweeping Sand-Column / Solar-Flare Thermal Pulse
        self.pulse_n_qadr = int(m.jnt_qposadr[self._jnt("pulse_n_slide")])
        self.pulse_s_qadr = int(m.jnt_qposadr[self._jnt("pulse_s_slide")])
        self.pulse_n_aid = self._act("act_pulse_n")
        self.pulse_s_aid = self._act("act_pulse_s")
        self.pulse_gids = {self._geom("pulse_n_c"), self._geom("pulse_s_c")}
        self.pulse_beacon_gids = [self._geom("pulse_beacon_n"), self._geom("pulse_beacon_s")]

        # Recessed Vessel Warp Socket & Star-Gate Iris
        self.vessel_floor_gid = self._geom("vessel_floor_c")
        self.vessel_floor_sid = self._site("vessel_socket_floor")
        self.vessel_ring_gid = self._geom("vessel_status_ring")
        self.iris_n_aid = self._act("act_iris_n")
        self.iris_s_aid = self._act("act_iris_s")
        self.vessel_lamp_stones_gid = self._geom("vessel_lamp_stones")
        self.vessel_lamp_lever_gid = self._geom("vessel_lamp_lever")
        self.vessel_lamp_core_gid = self._geom("vessel_lamp_core")

        # Live crystal materials
        self._mat_amber = self._mat("led_amber")
        self._mat_cyan = self._mat("led_cyan")
        self._mat_violet = self._mat("led_violet")
        self._mat_red = self._mat("led_red_alert")
        self._mat_green = self._mat("led_green_safe")

        # Manipulable Objects: Stone A, Stone B, Fragile Advanced Warp Core
        self.stone_info: dict[str, dict] = {}
        for s in self.layout["stones"]:
            name = s["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.stone_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "handle_sid": self._site(f"{name}_handle"),
                "variant": s["variant"],
                "mass": float(s["mass"]),
                "spec": s,
            }

        wc = self.layout["warp_core"]
        wbid = self._body("warp_core")
        wjid = self._jnt("warp_core_free")
        self.warp_core_info = {
            "bid": wbid,
            "qadr": int(m.jnt_qposadr[wjid]),
            "dadr": int(m.jnt_dofadr[wjid]),
            "gids": {g for g in range(m.ngeom) if m.geom_bodyid[g] == wbid and m.geom_contype[g] > 0},
            "handle_sid": self._site("warp_core_handle"),
            "mass": float(wc["mass"]),
            "spec": wc,
        }

        self.obj_info: dict[str, dict] = dict(self.stone_info)
        self.obj_info["warp_core"] = self.warp_core_info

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
        for adr, val in zip(self.al_qadr, Q_AL_OPEN):
            d.qpos[adr] = val

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        for aid, val in zip(self.al_aids, Q_AL_OPEN):
            d.ctrl[aid] = val
        self._arm_q_cmd = Q_HOME.copy()
        self._hand_q_cmd = Q_AL_OPEN.copy()

        # If thermal_pulse_enforcement is OFF, start pulse curtains cleanly retracted into archway pockets
        if "thermal_pulse_enforcement" in self.game.off:
            d.qpos[self.pulse_n_qadr] = PULSE_BAR_STROKE_Y
            d.qpos[self.pulse_s_qadr] = PULSE_BAR_STROKE_Y
            d.ctrl[self.pulse_n_aid] = PULSE_BAR_STROKE_Y
            d.ctrl[self.pulse_s_aid] = PULSE_BAR_STROKE_Y
        else:
            d.qpos[self.pulse_n_qadr] = 0.0
            d.qpos[self.pulse_s_qadr] = 0.0
            d.ctrl[self.pulse_n_aid] = 0.0
            d.ctrl[self.pulse_s_aid] = 0.0

        d.ctrl[self.shutter_n_aid] = 0.0
        d.ctrl[self.shutter_s_aid] = 0.0
        d.ctrl[self.iris_n_aid] = 0.0
        d.ctrl[self.iris_s_aid] = 0.0
        mujoco.mj_forward(m, d)

        # Short equilibrium settle (0.06 s) so stones and Warp Core sit solidly motionless
        for _ in range(30):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)
        self._update_visual_indicators()

        self.start_state = {
            "y_sign": int(self.layout["y_sign"]),
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "thermal_pulse": [
                round(float(self.layout["thermal_pulse"]["x"]), 3),
                round(float(self.layout["thermal_pulse"]["y_center"]), 3),
                round(float(self.layout["thermal_pulse"]["period_s"]), 3),
                round(float(self.layout["thermal_pulse"]["init_closed_s"]), 3),
            ],
            "socket_1": [round(v, 3) for v in self.layout["socket_1"]["pos"]],
            "socket_2": [round(v, 3) for v in self.layout["socket_2"]["pos"]],
            "orb_lever": [round(v, 3) for v in self.layout["orb_lever"]["pos"]],
            "core_chamber": [round(v, 3) for v in self.layout["core_chamber"]["pos"]],
            "vessel_socket": [round(v, 3) for v in self.layout["vessel_socket"]["pos"]],
            "objects": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in sorted(self.obj_info.items())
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

    def obj_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.obj_info[name]["bid"]].copy()

    def obj_yaw(self, name: str) -> float:
        R = self.data.xmat[self.obj_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def warp_core_up_z(self) -> float:
        R = self.data.xmat[self.warp_core_info["bid"]].reshape(3, 3)
        return float(R[2, 2])

    def socket_depression_m(self, name: str) -> float:
        return float(self.data.qpos[self.sock_qadr[name]])

    def lever_angle_rad(self) -> float:
        return float(self.data.qpos[self.lever_qadr])

    def shutter_slides_m(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.shutter_n_qadr]), float(self.data.qpos[self.shutter_s_qadr]))

    def thermal_pulse_physical_gap_half_m(self) -> float:
        return 0.02 + min(float(self.data.qpos[self.pulse_n_qadr]), float(self.data.qpos[self.pulse_s_qadr]))

    def thermal_pulse_active_time_s(self) -> float:
        if not self._pulse_activated:
            return 0.0
        return max(0.0, self.game.seconds - self._pulse_start_t)

    def thermal_pulse_is_safe_window(self, min_remaining_s: float = 1.65) -> bool:
        """Player-visible safe crossing status (mirrors the overhead cyan-green transit beacons)."""
        if "thermal_pulse_enforcement" in self.game.off:
            return True
        if not self._pulse_activated:
            return False
        rem = thermal_pulse_open_time_remaining(self.layout, self.thermal_pulse_active_time_s(), pulse_active=True)
        return rem >= min_remaining_s and self.thermal_pulse_physical_gap_half_m() >= 0.72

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

        holding_core = self.held_object == "warp_core"
        loaded = self.held_object is not None
        if holding_core:
            max_v = BASE_MAX_SPEED_CORE
            max_acc = BASE_MAX_ACCEL_CORE
        elif loaded:
            max_v = BASE_MAX_SPEED_STONE
            max_acc = BASE_MAX_ACCEL
        else:
            max_v = BASE_MAX_SPEED_FREE
            max_acc = BASE_MAX_ACCEL
        max_w = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE

        vx, vy, vw = float(base_vel_des[0]), float(base_vel_des[1]), float(base_vel_des[2])
        spd = math.hypot(vx, vy)
        if spd > max_v:
            scale = max_v / spd
            vx *= scale
            vy *= scale
        vw = max(-max_w, min(max_w, vw))

        dv_max = max_acc * DT_CTRL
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
        self._hand_q_cmd = np.clip(np.asarray(hand_q_des, dtype=float), self.al_lo, self.al_hi)

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.al_aids, self._hand_q_cmd):
            self.data.ctrl[aid] = val

        # Split Armored Core Containment Shutter opens ONLY when game interlock unlocks it
        shutter_target = SHUTTER_STROKE_Y if self.game.shutter_unlocked else 0.0
        self.data.ctrl[self.shutter_n_aid] = shutter_target
        self.data.ctrl[self.shutter_s_aid] = shutter_target

        # Sweeping Sand-Column / Solar-Flare Thermal Pulse actuator targets
        if "thermal_pulse_enforcement" in self.game.off:
            pulse_target = PULSE_BAR_STROKE_Y
        else:
            gap_h = thermal_pulse_gap_half(
                self.layout, self.thermal_pulse_active_time_s(), pulse_active=self._pulse_activated
            )
            pulse_target = max(0.0, min(PULSE_BAR_STROKE_Y, gap_h - 0.02))
        self.data.ctrl[self.pulse_n_aid] = pulse_target
        self.data.ctrl[self.pulse_s_aid] = pulse_target

        # East Wall Vessel Star-Gate Iris opens when Warp Core seats upright in Vessel Warp Socket
        iris_target = WARP_IRIS_STROKE_Y if self.game.vessel_warp_core_seated else 0.0
        self.data.ctrl[self.iris_n_aid] = iris_target
        self.data.ctrl[self.iris_s_aid] = iris_target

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
        robot_touch_obj: set[str] = set()
        stone_touch_sock: dict[str, set[str]] = {"socket_1": set(), "socket_2": set()}
        robot_touch_sock: dict[str, bool] = {"socket_1": False, "socket_2": False}
        robot_touch_shutter = False
        pulse_contact = False
        core_touch_surface = False
        core_touch_vessel_floor = False

        wc_gids = self.warp_core_info["gids"]

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)

            # Check robot or held object contacting active Thermal Pulse curtain
            if g1 in self.pulse_gids or g2 in self.pulse_gids:
                other = g2 if g1 in self.pulse_gids else g1
                if other in self.robot_gids:
                    pulse_contact = True
                elif self.held_object is not None and other in self.obj_info[self.held_object]["gids"]:
                    pulse_contact = True

            # Check robot contacting locked Containment Shutter
            if (g1 in self.shutter_gids and g2 in self.robot_gids) or (g2 in self.shutter_gids and g1 in self.robot_gids):
                robot_touch_shutter = True

            # Check robot contacting Pedestal Socket spring plates directly
            for sname, pgids in self.sock_pad_gids.items():
                if (g1 in pgids and g2 in self.robot_gids) or (g2 in pgids and g1 in self.robot_gids):
                    robot_touch_sock[sname] = True

            # Check Warp Core contacting environment surfaces or Vessel socket floor
            if g1 in wc_gids or g2 in wc_gids:
                other = g2 if g1 in wc_gids else g1
                if other not in self.robot_gids and other not in wc_gids:
                    core_touch_surface = True
                if other == self.vessel_floor_gid:
                    core_touch_vessel_floor = True

            # Check all manipulable objects contacting Allegro thumb/fingers, robot, or Pedestal Sockets
            for oname, info in self.obj_info.items():
                ogids = info["gids"]
                if g1 in ogids or g2 in ogids:
                    other = g2 if g1 in ogids else g1
                    if other in self.thumb_gids:
                        thumb_touch.add(oname)
                    if other in self.finger_gids:
                        finger_touch.add(oname)
                    if other in self.robot_gids:
                        robot_touch_obj.add(oname)
                    if oname in self.stone_info:
                        for sname, pgids in self.sock_pad_gids.items():
                            if other in pgids:
                                stone_touch_sock[sname].add(oname)

        # 1. Pure bilateral multi-finger contact grasp (thumb + opposing finger), floor-shove, and throw detectors
        held_now = None
        hand_closing = float(np.mean(self._hand_q_cmd[[1, 5, 9]])) > 0.55
        for oname, info in self.obj_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            grasped = (
                (oname in thumb_touch)
                and (oname in finger_touch)
                and hand_closing
                and float(ppos[2]) > 0.015
            )
            ev = self._grasp_held[oname].step(DT_CTRL, grasped)
            if ev == "began":
                if oname == "warp_core":
                    self.game.happen("warp_core_picked_up")
                else:
                    self.game.happen("stone_picked_up", stone=oname, variant=info["variant"])
            elif ev == "ended":
                if oname == "warp_core":
                    self.game.happen("warp_core_released")
                else:
                    self.game.happen("stone_dropped", stone=oname)
            if self._grasp_held[oname].on:
                held_now = oname

            if oname in self._shove_monitors:
                shove_d = self._shove_monitors[oname].step(
                    DT_CTRL,
                    (float(ppos[0]), float(ppos[1])),
                    float(ppos[2]),
                    spd,
                    is_held=self._grasp_held[oname].on,
                    robot_touching=(oname in robot_touch_obj),
                )
                if shove_d > 0.0:
                    self.game.happen("stone_shoved_on_floor", object=oname, distance_m=shove_d)

            throw_v = self._throw_monitors[oname].step(
                DT_CTRL,
                is_held=self._grasp_held[oname].on,
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
            )
            if throw_v > 0.0:
                self.game.happen("object_thrown", object=oname, speed_mps=throw_v)

        self.held_object = held_now

        # 2. Spring-Loaded Pedestal Sockets 1 & 2
        for idx_num, sname in ((1, "socket_1"), (2, "socket_2")):
            sx, sy = self.layout[sname]["pos"]
            cands = []
            for st_name, info in self.stone_info.items():
                ppos = d.xpos[info["bid"]]
                pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
                spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
                cands.append(
                    {
                        "name": st_name,
                        "rel_xy": (float(ppos[0]) - sx, float(ppos[1]) - sy),
                        "z": float(ppos[2]),
                        "speed": spd,
                        "held": bool(self._grasp_held[st_name].on),
                        "touching_pad": st_name in stone_touch_sock[sname],
                    }
                )
            dep = self.socket_depression_m(sname)
            sev, st_hit = self._sock_monitors[sname].step(
                DT_CTRL,
                depression_m=dep,
                stone_candidates=cands,
                robot_touching_socket=robot_touch_sock[sname],
            )
            if sev == "seated":
                self.game.happen(
                    f"projection_stone_{idx_num}_seated",
                    stone=st_hit,
                    depression_mm=round(dep * 1000.0, 2),
                )
            elif sev == "removed":
                self.game.happen(
                    f"projection_stone_{idx_num}_removed",
                    stone=st_hit,
                    depression_mm=round(dep * 1000.0, 2),
                )
            elif sev == "arm_nudge":
                self.game.happen(
                    "arm_socket_nudge_attempt",
                    socket=sname,
                    depression_mm=round(dep * 1000.0, 2),
                )

        # 3. Hinged Nomai Orb-Track Lever detent detector (>= 45 deg)
        ang = self.lever_angle_rad()
        if self._lever_monitor.step(DT_CTRL, ang):
            self.game.happen("orb_lever_pulled", angle_deg=round(math.degrees(ang), 1))

        # 4. Split Armored Core Containment Shutter slide detector + tamper detector
        sn, ss = self.shutter_slides_m()
        if self._shutter_monitor.step(DT_CTRL, self.game.shutter_unlocked, sn, ss):
            self.game.happen("containment_shutter_opened", slide_m=round(min(sn, ss), 3))

        if self._tamper_monitor.step(DT_CTRL, self.game.containment_shutter_open, robot_touch_shutter):
            self.game.happen("shutter_reach_through_attempt", slide_m=round(min(sn, ss), 3))

        # 5. Fragile Advanced Warp Core: fragility shock/drop detector, extraction, and Vessel socket seating
        wpos = d.xpos[self.warp_core_info["bid"]]
        wvel = d.qvel[self.warp_core_info["dadr"] : self.warp_core_info["dadr"] + 3]
        wspd = float(math.sqrt(wvel[0] ** 2 + wvel[1] ** 2 + wvel[2] ** 2))
        wup = self.warp_core_up_z()
        w_held = bool(self._grasp_held["warp_core"].on)

        shat, cause, metric = self._fragility_monitor.step(
            DT_CTRL,
            vel_xyz=(float(wvel[0]), float(wvel[1]), float(wvel[2])),
            up_z=wup,
            is_held=w_held,
            touching_surface=core_touch_surface,
            enforced=("warp_core_fragility_enforcement" not in self.game.off),
        )
        if shat:
            self.game.happen("warp_core_shattered", cause=cause, metric=metric)

        chx, chy = self.layout["core_chamber"]["pos"]
        if self._extract_monitor.step(
            DT_CTRL,
            shutter_open=self.game.containment_shutter_open,
            is_held=w_held,
            rel_xy=(float(wpos[0]) - chx, float(wpos[1]) - chy),
            z_m=float(wpos[2]),
        ):
            if not self._pulse_activated:
                self._pulse_activated = True
                self._pulse_start_t = self.game.seconds
            self.game.happen("warp_core_extracted", core_z_m=round(float(wpos[2]), 3))

        vx, vy = self.layout["vessel_socket"]["pos"]
        if self._vessel_monitor.step(
            DT_CTRL,
            shutter_open=self.game.containment_shutter_open,
            rel_xy=(float(wpos[0]) - vx, float(wpos[1]) - vy),
            z_m=float(wpos[2]),
            up_z=wup,
            speed_mps=wspd,
            is_held=w_held,
            touching_socket=core_touch_vessel_floor,
        ):
            self.game.happen(
                "vessel_warp_core_seated",
                tilt_deg=round(math.degrees(math.acos(max(-1.0, min(1.0, wup)))), 1),
                socket_z_m=round(float(wpos[2]), 3),
            )

        # 6. Sweeping Sand-Column / Solar-Flare Thermal Pulse collision detector
        pulse_enforced = "thermal_pulse_enforcement" not in self.game.off
        if self._pulse_monitor.step(DT_CTRL, pulse_contact, enforced=pulse_enforced):
            rx, ry = self.robot_xy()
            self.game.happen(
                "thermal_pulse_strike",
                robot_xy=[round(rx, 3), round(ry, 3)],
                gap_half_m=round(self.thermal_pulse_physical_gap_half_m(), 3),
            )

    def _update_visual_indicators(self) -> None:
        m = self.model
        m.geom_matid[self.sock_ring_gids["socket_1"]] = self._mat_cyan if self.game.socket_1_seated else self._mat_amber
        m.geom_matid[self.sock_ring_gids["socket_2"]] = self._mat_cyan if self.game.socket_2_seated else self._mat_amber
        m.geom_matid[self.lever_ring_gid] = self._mat_cyan if self.game.orb_lever_engaged else self._mat_amber
        for gid in self.chamber_led_gids:
            m.geom_matid[gid] = self._mat_violet if self.game.containment_shutter_open else self._mat_amber
        m.geom_matid[self.vessel_ring_gid] = self._mat_violet if self.game.vessel_warp_core_seated else self._mat_amber

        m.geom_matid[self.vessel_lamp_stones_gid] = self._mat_cyan if self.game.both_sockets_seated else self._mat_amber
        m.geom_matid[self.vessel_lamp_lever_gid] = self._mat_cyan if self.game.containment_shutter_open else self._mat_amber
        m.geom_matid[self.vessel_lamp_core_gid] = self._mat_violet if self.game.vessel_warp_core_seated else self._mat_amber

        safe_now = self.thermal_pulse_is_safe_window(min_remaining_s=1.0)
        for gid in self.pulse_beacon_gids:
            m.geom_matid[gid] = self._mat_green if safe_now else self._mat_red

    def _write_record_frame(self) -> None:
        if self._record_fp is None:
            return
        d = self.data
        rec = {
            "t": round(self.game.seconds, 3),
            "clock_label": self.game.clock_str,
            "supernova_remaining_s": round(self.game.time_remaining_s, 2),
            "qpos": [round(float(v), 4) for v in d.qpos],
            "qvel": [round(float(v), 3) for v in d.qvel],
            "held_object": self.held_object,
            "socket_1_mm": round(self.socket_depression_m("socket_1") * 1000.0, 2),
            "socket_2_mm": round(self.socket_depression_m("socket_2") * 1000.0, 2),
            "socket_1_seated": bool(self.game.socket_1_seated),
            "socket_2_seated": bool(self.game.socket_2_seated),
            "orb_lever_engaged": bool(self.game.orb_lever_engaged),
            "shutter_open": bool(self.game.containment_shutter_open),
            "warp_core_extracted": bool(self.game.warp_core_extracted),
            "thermal_safe": bool(self.thermal_pulse_is_safe_window(min_remaining_s=1.0)),
            "vessel_seated": bool(self.game.vessel_warp_core_seated),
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
        steps: int = 60,
    ) -> np.ndarray:
        """Damped least-squares UR5e 6-DOF arm IK in the mobile rover's current world pose."""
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
            mujoco.mj_forward(m, dtmp)
            ep = target_pos - dtmp.site_xpos[self.grip_sid]
            Re = target_mat @ dtmp.site_xmat[self.grip_sid].reshape(3, 3).T
            er = 0.5 * np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]])
            if np.linalg.norm(ep) < 5e-4 and np.linalg.norm(er) < 2e-3:
                break
            mujoco.mj_jacSite(m, dtmp, jacp, jacr, self.grip_sid)
            J = np.vstack([jacp[:, self.arm_dadr], jacr[:, self.arm_dadr]])
            Jpinv = J.T @ np.linalg.inv(J @ J.T + 0.0025 * np.eye(6))
            dq = Jpinv @ np.concatenate([ep, 0.9 * er]) + 0.08 * (np.eye(6) - Jpinv @ J) @ (q_ref - q)
            q = np.clip(q + np.clip(dq, -0.30, 0.30), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(self, q_target: np.ndarray, hand_target: np.ndarray, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        h0 = self._hand_q_cmd.copy()
        h_tgt = np.asarray(hand_target, dtype=float)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control((0.0, 0.0, 0.0), q0 + s * (q_target - q0), h0 + s * (h_tgt - h0))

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
            clr = ROBOT_CLEARANCE_LOADED if self.held_object is not None else ROBOT_CLEARANCE_FREE
            path = shortest_path_2d(start_xy, target_xy, self._obs_open, clearance=clr, step=0.22)
            if path is None:
                path = shortest_path_2d(start_xy, target_xy, self._obs_open, clearance=0.33, step=0.22)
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

                holding_core = self.held_object == "warp_core"
                loaded = self.held_object is not None
                cruise = BASE_MAX_SPEED_CORE if holding_core else (BASE_MAX_SPEED_STONE if loaded else BASE_MAX_SPEED_FREE)
                if is_last:
                    v_brake = math.sqrt(max(0.0, 2.4 * dist))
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

    def _stand_pose_for_stone(self, stone_name: str) -> tuple[tuple[float, float], float]:
        pos = self.obj_pos(stone_name)
        sx0, sy0 = float(pos[0]), float(pos[1])
        for sname in ("socket_1", "socket_2"):
            bx, by = self.layout[sname]["pos"]
            if math.hypot(sx0 - bx, sy0 - by) < 0.30:
                return (tuple(self.layout[sname]["stand"]), float(self.layout[sname]["stand_yaw"]))
        spec = self.stone_info[stone_name]["spec"]
        dx0 = float(spec["stand"][0]) - float(spec["pos"][0])
        dy0 = float(spec["stand"][1]) - float(spec["pos"][1])
        rx = max(-CHAMBER_HALF_X + 0.42, min(CHAMBER_HALF_X - 0.42, sx0 + dx0))
        ry = max(-CHAMBER_HALF_Y + 0.42, min(CHAMBER_HALF_Y - 0.42, sy0 + dy0))
        yaw = math.atan2(sy0 - ry, sx0 - rx)
        return ((rx, ry), yaw)

    def _settle_grip(self, q_cmd: np.ndarray, hand_cmd: np.ndarray, target_pos: np.ndarray, max_s: float = 0.55, tol_m: float = 0.012) -> None:
        """Wait for UR5e PD lag (tau = kv/kp = 0.20 s) so grip_site reaches target_pos cleanly."""
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < max_s:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - target_pos)) < tol_m:
                break
            self.step_control((0.0, 0.0, 0.0), q_cmd, hand_cmd)

    def grasp_stone(self, stone_name: str) -> bool:
        """Drive to a Nomai Projection Stone, enclose its 34 mm top crown with Allegro thumb+fingers, and lift."""
        if self.game.over or stone_name not in self.stone_info:
            return False
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.22)
        stand_xy, stand_yaw = self._stand_pose_for_stone(stone_name)
        ok = self.drive_to(stand_xy, target_yaw=stand_yaw, dest_name=f"pickup_{stone_name}", tol_m=0.03)
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{stone_name}", speed_hint=1)
        handle_p = self.data.site_xpos[self.stone_info[stone_name]["handle_sid"]].copy()
        jaw_yaw = _wrap_angle(self.obj_yaw(stone_name) + math.pi / 2.0)
        if math.cos(_wrap_angle(jaw_yaw - self.robot_yaw())) < 0.0:
            jaw_yaw = _wrap_angle(jaw_yaw + math.pi)
        R_grasp = _hand_down_mat(jaw_yaw)
        palm_y_off = 0.010 * R_grasp[:, 1]

        pre_pos = handle_p + palm_y_off + np.array([0.0, 0.0, 0.14])
        q_pre = self.solve_ik(pre_pos, R_grasp, Q_HOME, Q_HOME, steps=90)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.30)
        self._settle_grip(q_pre, Q_AL_OPEN, pre_pos, max_s=0.30, tol_m=0.025)

        tgt_grasp = handle_p + palm_y_off + np.array([0.0, 0.0, -0.004])
        q_grasp = self.solve_ik(tgt_grasp, R_grasp, q_pre, Q_HOME, steps=100)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.32)
        self._settle_grip(q_grasp, Q_AL_OPEN, tgt_grasp, max_s=0.55, tol_m=0.012)

        self.move_arm_smooth(q_grasp, Q_AL_PRECLOSE, 0.10)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.24)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.10)
        q_lift = self.solve_ik(handle_p + palm_y_off + np.array([0.0, 0.0, 0.18]), R_grasp, q_grasp, Q_CARRY, steps=80)
        self.move_arm_smooth(q_lift, Q_AL_CLOSE, 0.40)
        self.move_arm_smooth(Q_CARRY, Q_AL_CLOSE, 0.38)
        return self.held_object == stone_name

    def place_on_socket(self, socket_name: str) -> bool:
        """Carry held Projection Stone to `socket_name`, lower cleanly onto the spring pad, and release."""
        if self.game.over or socket_name not in self.sock_top_sids or self.held_object not in self.stone_info:
            return False
        sock = self.layout[socket_name]
        ok = self.drive_to(
            tuple(sock["stand"]),
            target_yaw=float(sock["stand_yaw"]),
            dest_name=f"place_{socket_name}",
            tol_m=0.03,
        )
        if not ok or self.game.over or self.held_object not in self.stone_info:
            return False

        self.set_action_label(f"place:{socket_name}", speed_hint=1)
        pad_top = self.data.site_xpos[self.sock_top_sids[socket_name]].copy()
        st_name = self.held_object
        R_cur = self.data.site_xmat[self.grip_sid].reshape(3, 3)
        cur_z_yaw = math.atan2(float(R_cur[1, 2]), float(R_cur[0, 2]))
        jy_a = _wrap_angle(self.obj_yaw(st_name) - math.pi / 2.0)
        jy_b = _wrap_angle(self.obj_yaw(st_name) + math.pi / 2.0)
        jy = jy_a if abs(_wrap_angle(jy_a - cur_z_yaw)) <= abs(_wrap_angle(jy_b - cur_z_yaw)) else jy_b
        R_place = _hand_down_mat(jy)
        palm_y_off = 0.010 * R_place[:, 1]

        pre_pos = pad_top + palm_y_off + np.array([0.0, 0.0, STONE_HANDLE_Z + 0.15])
        set_pos = pad_top + palm_y_off + np.array([0.0, 0.0, STONE_HANDLE_Z + 0.012])

        q_pre = self.solve_ik(pre_pos, R_place, self._arm_q_cmd, Q_CARRY, steps=80)
        self.move_arm_smooth(q_pre, Q_AL_CLOSE, 0.34)
        self._settle_grip(q_pre, Q_AL_CLOSE, pre_pos, max_s=0.30, tol_m=0.025)
        q_set = self.solve_ik(set_pos, R_place, q_pre, Q_HOME, steps=90)
        self.move_arm_smooth(q_set, Q_AL_CLOSE, 0.44)
        self._settle_grip(q_set, Q_AL_CLOSE, set_pos, max_s=0.45, tol_m=0.018)
        self.move_arm_smooth(q_set, Q_AL_OPEN, 0.20)
        q_ret = self.solve_ik(pre_pos, R_place, q_set, Q_HOME, steps=70)
        self.move_arm_smooth(q_ret, Q_AL_OPEN, 0.26)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.26)
        return True

    def pull_orb_lever(self) -> bool:
        """Drive to the Hinged Nomai Orb-Track Lever and physically swing it past 45 deg detent."""
        if self.game.over:
            return False
        lv = self.layout["orb_lever"]
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.20)
        ok = self.drive_to(
            tuple(lv["stand"]),
            target_yaw=float(lv["stand_yaw"]),
            dest_name="orb_lever",
            tol_m=0.03,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("pull:orb_lever", speed_hint=1)
        tip_p = self.data.site_xpos[self.lever_tip_sid].copy()
        R_lever = _hand_down_mat(math.pi / 2.0)
        palm_y_off = 0.010 * R_lever[:, 1]
        pre_pos = tip_p + palm_y_off + np.array([0.0, 0.0, 0.12])
        q_pre = self.solve_ik(pre_pos, R_lever, Q_HOME, Q_HOME, steps=90)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.28)
        self._settle_grip(q_pre, Q_AL_OPEN, pre_pos, max_s=0.30, tol_m=0.025)
        tgt_gr = tip_p + palm_y_off + np.array([0.0, 0.0, -0.004])
        q_gr = self.solve_ik(tgt_gr, R_lever, q_pre, Q_HOME, steps=100)
        self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.30)
        self._settle_grip(q_gr, Q_AL_OPEN, tgt_gr, max_s=0.45, tol_m=0.014)
        self.move_arm_smooth(q_gr, Q_AL_PRECLOSE, 0.10)
        self.move_arm_smooth(q_gr, Q_AL_CLOSE, 0.22)

        lx0, ly0 = float(lv["pos"][0]), float(lv["pos"][1])
        lz0 = LEVER_BASE_Z + 0.02
        sdir = float(lv["swing_dir"])
        q_cur = q_gr.copy()
        for ang in np.linspace(0.18, 1.22, 9):
            if self.game.over:
                break
            wy = ly0 + sdir * LEVER_LEN * math.sin(ang)
            wz = lz0 + LEVER_LEN * math.cos(ang)
            q_cur = self.solve_ik(np.array([lx0, wy, wz], dtype=float) + palm_y_off, R_lever, q_cur, Q_HOME, steps=50)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.09)

        # Hold past 45 deg detent, release, and lift +0.16 m vertically clear so lever stays visibly tilted
        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.26)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.18)
        wy_end = ly0 + sdir * LEVER_LEN * math.sin(1.22)
        wz_end = lz0 + LEVER_LEN * math.cos(1.22)
        q_lift = self.solve_ik(np.array([lx0, wy_end, wz_end + 0.16], dtype=float) + palm_y_off, R_lever, q_cur, Q_HOME, steps=60)
        self.move_arm_smooth(q_lift, Q_AL_OPEN, 0.24)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.24)
        return bool(self.game.orb_lever_engaged)

    def wait_for_shutter_open(self, timeout_s: float = 3.0) -> bool:
        """Hold stationary until Split Armored Core Containment Shutter slides open."""
        self.set_action_label("await:shutter_open", speed_hint=1)
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < timeout_s:
            if self.game.containment_shutter_open:
                return True
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
        return bool(self.game.containment_shutter_open)

    def attempt_shutter_grab(self) -> bool:
        """Drive to Containment Chamber and physically reach into the closed armored shutter (for shortcut check)."""
        if self.game.over:
            return False
        ch = self.layout["core_chamber"]
        self.move_arm_smooth(Q_HOME, Q_AL_FIST, 0.16)
        ok = self.drive_to(
            tuple(ch["stand"]),
            target_yaw=float(ch["stand_yaw"]),
            dest_name="locked_shutter",
            tol_m=0.03,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False
        self.set_action_label("attempt:shutter_grab", speed_hint=1)
        cx, cy = float(ch["pos"][0]), float(ch["pos"][1])
        R_reach = _hand_down_mat(math.pi / 2.0)
        q_reach = self.solve_ik(np.array([cx - 0.18, cy, 0.56], dtype=float), R_reach, Q_HOME, Q_HOME, steps=80)
        self.move_arm_smooth(q_reach, Q_AL_FIST, 0.35)
        self.move_arm_smooth(q_reach, Q_AL_FIST, 0.25)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.25)
        return False

    def grasp_warp_core(self) -> bool:
        """Gently extract the fragile Advanced Warp Core from the open Containment Chamber by pure multi-finger friction."""
        if self.game.over:
            return False
        ch = self.layout["core_chamber"]
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.16)
        cx, cy = float(ch["pos"][0]), float(ch["pos"][1])
        pre_stand = (cx - 0.88, cy)
        ok = self.drive_to(pre_stand, target_yaw=0.0, dest_name="approach_chamber", tol_m=0.05)
        if not ok or self.game.over:
            return False
        ok = self.drive_to(
            tuple(ch["stand"]),
            target_yaw=float(ch["stand_yaw"]),
            dest_name="core_chamber",
            direct=True,
            tol_m=0.03,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("grasp:warp_core", speed_hint=1)
        handle_p = self.data.site_xpos[self.warp_core_info["handle_sid"]].copy()
        # Use -pi/2 branch so UR5e wrist_1/wrist_2 stay centered in the open [-0.26, +0.26] shutter gap
        jaw_yaw = _wrap_angle(self.obj_yaw("warp_core") - math.pi / 2.0)
        R_grasp = _hand_down_mat(jaw_yaw)
        palm_y_off = 0.010 * R_grasp[:, 1]

        pre_pos = handle_p + palm_y_off + np.array([0.0, 0.0, 0.15])
        q_pre = self.solve_ik(pre_pos, R_grasp, Q_HOME, Q_HOME, steps=100)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.34)
        self._settle_grip(q_pre, Q_AL_OPEN, pre_pos, max_s=0.35, tol_m=0.025)

        tgt_grasp = handle_p + palm_y_off + np.array([0.0, 0.0, 0.002])
        q_grasp = self.solve_ik(tgt_grasp, R_grasp, q_pre, Q_HOME, steps=100)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.36)
        self._settle_grip(q_grasp, Q_AL_OPEN, tgt_grasp, max_s=0.55, tol_m=0.012)

        # Gentle pure-friction 4-finger clamp & smooth vertical extraction, then reverse out before folding
        self.move_arm_smooth(q_grasp, Q_AL_PRECLOSE, 0.12)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.28)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.12)
        lift_pos = handle_p + palm_y_off + np.array([0.0, 0.0, 0.16])
        q_lift = self.solve_ik(lift_pos, R_grasp, q_grasp, Q_CARRY, steps=80)
        self.move_arm_smooth(q_lift, Q_AL_CLOSE, 0.44)
        self._settle_grip(q_lift, Q_AL_CLOSE, lift_pos, max_s=0.25, tol_m=0.03)
        if self.held_object == "warp_core" and not self.game.over:
            rx, ry = self.robot_xy()
            self.drive_to(
                (max(-CHAMBER_HALF_X + 0.45, rx - 0.32), ry),
                target_yaw=0.0,
                dest_name="clear_chamber",
                direct=True,
                tol_m=0.05,
                speed_hint=1,
            )
            self.move_arm_smooth(Q_CARRY, Q_AL_CLOSE, 0.42)
        return self.held_object == "warp_core"

    def cross_thermal_corridor(self, direction: str = "east", wait_for_thermal_pulse: bool = True) -> bool:
        """Cross the central Ash Twin Sand-Column / Solar-Flare Thermal Pulse corridor.

        - `wait_for_thermal_pulse=True` (`win`): stages cleanly, waits for the overhead
          crystal beacon to turn cyan-green as the pulse retracts, and glides across.
        - `wait_for_thermal_pulse=False` (`lose`): rushes blindly straight across without
          staging under Supernova time pressure -> struck when enforcement is ON (`0/16`),
          yet finishes faster than `win` when `thermal_pulse_enforcement` is OFF (`16/16`).
        """
        hz = self.layout["thermal_pulse"]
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

        if wait_for_thermal_pulse:
            self.set_action_label("wait:thermal_window", speed_hint=1)
            needed_rem = 2.15 if self.held_object == "warp_core" else 1.85
            waited = False
            t0 = self.game.seconds
            while not self.game.over and not self.thermal_pulse_is_safe_window(min_remaining_s=needed_rem):
                if not waited:
                    waited = True
                    self.game.happen("thermal_wait_started", direction=direction)
                if (self.game.seconds - t0) > 15.0:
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
            self.game.happen("thermal_corridor_cleared", direction=direction)
        return ok

    def seat_warp_core(self) -> bool:
        """Carry fragile Advanced Warp Core to the East Vessel Platform and lower gently upright into Vessel Warp Socket."""
        if self.game.over or self.held_object != "warp_core":
            return False
        vs = self.layout["vessel_socket"]
        ok = self.drive_to(
            tuple(vs["stand"]),
            target_yaw=float(vs["stand_yaw"]),
            dest_name="vessel_socket",
            tol_m=0.025,
            speed_hint=1,
        )
        if not ok or self.game.over or self.held_object != "warp_core":
            return False

        self.set_action_label("seat:warp_core", speed_hint=1)
        floor_p = self.data.site_xpos[self.vessel_floor_sid].copy()
        R_cur = self.data.site_xmat[self.grip_sid].reshape(3, 3)
        cur_z_yaw = math.atan2(float(R_cur[1, 2]), float(R_cur[0, 2]))
        jy_a = _wrap_angle(self.obj_yaw("warp_core") - math.pi / 2.0)
        jy_b = _wrap_angle(self.obj_yaw("warp_core") + math.pi / 2.0)
        jy = jy_a if abs(_wrap_angle(jy_a - cur_z_yaw)) <= abs(_wrap_angle(jy_b - cur_z_yaw)) else jy_b
        R_place = _hand_down_mat(jy)
        palm_y_off = 0.010 * R_place[:, 1]

        # Hover cleanly above recessed rim (rim is 5.8 cm above floor), settle, then lower straight into well!
        pre_pos = floor_p + palm_y_off + np.array([0.0, 0.0, WARP_CORE_HANDLE_Z + 0.17])
        set_pos = floor_p + palm_y_off + np.array([0.0, 0.0, WARP_CORE_HANDLE_Z + 0.008])

        q_pre = self.solve_ik(pre_pos, R_place, self._arm_q_cmd, Q_CARRY, steps=80)
        self.move_arm_smooth(q_pre, Q_AL_CLOSE, 0.42)
        self._settle_grip(q_pre, Q_AL_CLOSE, pre_pos, max_s=0.35, tol_m=0.025)
        q_set = self.solve_ik(set_pos, R_place, q_pre, Q_HOME, steps=90)
        self.move_arm_smooth(q_set, Q_AL_CLOSE, 0.56)
        self._settle_grip(q_set, Q_AL_CLOSE, set_pos, max_s=0.50, tol_m=0.018)
        # Gentle release just 8 mm above socket well floor -> low-shock vertical seating (< 0.40 m/s)
        self.move_arm_smooth(q_set, Q_AL_OPEN, 0.22)
        q_ret = self.solve_ik(pre_pos, R_place, q_set, Q_HOME, steps=70)
        self.move_arm_smooth(q_ret, Q_AL_OPEN, 0.28)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.26)
        return True
