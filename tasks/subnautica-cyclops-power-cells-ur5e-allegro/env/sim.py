"""Pure-physics MuJoCo 4.2.0 simulation runtime (UR5e + Wonik Allegro 16-DOF Hand).

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Objects move
solely through real MuJoCo bilateral 4-finger contacts and friction
(`thumb_con >= 1` and `finger_con >= 1`, zero weld constraints, zero gluing,
zero teleportation). All plans call the exact same shared physical actions
(`drive_to`, `grasp_item`, `seat_hull_patch`, `deposit_depleted_cell`,
`seat_charged_cell`, `flip_propulsion_breaker`).
"""

from __future__ import annotations

import gzip
import json
import math
import pathlib

import mujoco
import numpy as np

from env.detect import (
    BayClearMonitor,
    BreakerPullMonitor,
    DeckShoveMonitor,
    Held,
    SocketSeatMonitor,
    ThrowMonitor,
    line_of_sight_blocked,
)
from env.layout import (
    ARC_CATWALK_Y_HALF,
    BREAKER_BASE_Z,
    BREAKER_LEN,
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    arc_patrol_pose,
    occluder_boxes,
    shortest_path_2d,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

# Universal Robots UR5e 6-DOF arm & Wonik Allegro Right 16-DOF 4-finger dexterous hand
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

# UR5e tucked home & carry poses: 63-deg wrist-up natural reach (wrist clear of back walls, tucked at x~0.42 m, z~0.64/0.72 m)
Q_HOME = np.array([2.650, -2.027, 2.154, -2.120, -1.355, 1.127], dtype=float)
Q_CARRY = np.array([2.646, -2.035, 1.955, -1.915, -1.353, 1.125], dtype=float)

# Wonik Allegro 16-DOF hand postures (204 mm open aperture, 8.6 mm closed pinch, 0 welds)
Q_AL_OPEN = np.array(
    [
        0.0, 0.05, 0.05, 0.05,
        0.0, 0.05, 0.05, 0.05,
        0.0, 0.05, 0.05, 0.05,
        1.25, 0.05, 0.05, 0.05,
    ],
    dtype=float,
)
Q_AL_CLOSE = np.array(
    [
        0.0, 1.55, 1.40, 1.35,
        0.0, 1.55, 1.40, 1.35,
        0.0, 1.55, 1.40, 1.35,
        1.38, 0.25, 1.10, 0.80,
    ],
    dtype=float,
)
Q_AL_RELEASE = np.array(
    [
        0.0, 0.35, 0.35, 0.35,
        0.0, 0.35, 0.35, 0.35,
        0.0, 0.35, 0.35, 0.35,
        1.25, 0.05, 0.05, 0.05,
    ],
    dtype=float,
)
Q_AL_FIST = np.array(
    [
        0.0, 1.35, 1.45, 1.25,
        0.0, 1.35, 1.45, 1.25,
        0.0, 1.35, 1.45, 1.25,
        1.35, 0.55, 1.20, 1.10,
    ],
    dtype=float,
)

# Identical physical base motion limits shared by every plan
BASE_MAX_SPEED_FREE = 1.75
BASE_MAX_SPEED_LOADED = 1.30
BASE_MAX_YAW_FREE = 2.15
BASE_MAX_YAW_LOADED = 1.35
BASE_MAX_ACCEL = 3.2
BASE_MAX_ANG_ACCEL = 3.6

ARC_SURGE_SPEED = 2.35
ARC_PATROL_GAIN = 3.2
ARC_YAW_RATE = 4.5


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _hand_down_mat(yaw: float) -> np.ndarray:
    """Proper SO(3) natural 63-deg wrist-up reach frame: wrist (-Z) stays UP & BACK from walls; 4 fingers pinch bar cleanly."""
    p = math.radians(63.0)
    cp, sp = math.cos(p), math.sin(p)
    return _rot_z(yaw) @ np.array([[-sp, 0.0, cp], [0.0, 1.0, 0.0], [-cp, 0.0, -sp]])


class CyclopsEngineEnv:
    """MuJoCo 4.2.0 runtime environment for Subnautica: Cyclops Engine Room Power Cells."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_direct = static_obstacles(layout, include_arc_catwalk=False)
        self._obs_safe = static_obstacles(layout, include_arc_catwalk=True)
        self._occluders = occluder_boxes(layout)

        # Physical event detectors (fed every 100 Hz control step)
        all_items = list(self.item_info.keys())
        bays = list(layout["engine_bank"]["bays"])
        bin_slots = list(layout["discharge_bin"]["slots"])

        self._grasp_held = {name: Held(start_s=0.05, end_s=0.08) for name in all_items}
        self._shove_monitors = {
            name: DeckShoveMonitor(max_slide_m=float(game.number["deck_shove_dist_m"]))
            for name in all_items
        }
        self._throw_monitors = {
            name: ThrowMonitor(min_horiz_speed_mps=float(game.number["throw_speed_mps"]))
            for name in all_items
        }
        self._bay_clear_monitors = {
            dc["origin_bay"]: BayClearMonitor(clear_radius_m=0.24, hold_s=0.10)
            for dc in layout["depleted_cells"]
        }
        self._charged_bay_monitors = {
            (bay["name"], cc["name"]): SocketSeatMonitor(
                hold_s=float(game.number["bay_settle_hold_s"]),
                tol_x=0.125,
                tol_y=0.125,
                max_z=0.085,
            )
            for bay in bays
            for cc in layout["charged_cells"]
        }
        self._discharge_bin_monitors = {
            (sl["name"], dc["name"]): SocketSeatMonitor(
                hold_s=float(game.number["bay_settle_hold_s"]),
                tol_x=0.16,
                tol_y=0.14,
                max_z=0.09,
            )
            for sl in bin_slots
            for dc in layout["depleted_cells"]
        }
        self._hull_patch_monitor = SocketSeatMonitor(
            hold_s=float(game.number["bay_settle_hold_s"]),
            tol_x=0.15,
            tol_y=0.14,
            max_z=0.085,
        )
        self._breaker_monitor = BreakerPullMonitor(
            min_angle_rad=float(game.number["breaker_angle_rad"]),
            reset_angle_rad=0.35,
            hold_s=float(game.number["breaker_hold_s"]),
        )
        self._arc_hit_held = Held(start_s=float(game.number["arc_hit_hold_s"]), end_s=0.08)

        # Runtime state
        self.held_item: str | None = None
        self.arc_surging = False
        self._breaker_trip_pending = False
        self._breaker_trip_timer = 0.0
        self._breaker_fault_flash_timer = 0.0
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

        self.arc_jids = [self._jnt("arc_x"), self._jnt("arc_y"), self._jnt("arc_yaw")]
        self.arc_qadr = [int(m.jnt_qposadr[j]) for j in self.arc_jids]
        self.arc_dadr = [int(m.jnt_dofadr[j]) for j in self.arc_jids]
        self.arc_aids = [self._act("act_arc_x"), self._act("act_arc_y"), self._act("act_arc_yaw")]
        self.arc_bid = self._body("arc_emitter")
        self.arc_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == self.arc_bid and m.geom_contype[g] > 0}
        self.arc_core_gid = self._geom("arc_plasma_core")
        self.arc_beacon_gid = self._geom("arc_beacon")
        self.arc_ring_gid = self._geom("arc_hazard_ring")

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
        self.robot_bid = self._body("robot_base")
        self.th_tip_bid = self._body("th_tip")
        self.mf_tip_bid = self._body("mf_tip")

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

        # Hinged Main Propulsion Breaker Lever + mechanical interlock trip-back actuator
        self.breaker_jid = self._jnt("breaker_hinge")
        self.breaker_qadr = int(m.jnt_qposadr[self.breaker_jid])
        self.breaker_tip_sid = self._site("breaker_tip")
        self.breaker_trip_aid = self._act("act_breaker_trip")
        self.breaker_lamp_gid = self._geom("breaker_signal_lamp")
        self.breaker_knob_gid = self._geom("breaker_knob_v")

        # Visual indicators for bays, discharge bin, and leaking hull breach
        self.bay_visuals: dict[str, tuple[int, int]] = {}
        for bay in self.layout["engine_bank"]["bays"]:
            bname = bay["name"]
            self.bay_visuals[bname] = (self._geom(f"{bname}_pad"), self._geom(f"{bname}_lamp"))
        self.bin_slot_pads = [self._geom(f"{sl['name']}_pad") for sl in self.layout["discharge_bin"]["slots"]]
        self.bin_lamp_gid = self._geom("bin_lamp")
        self.breach_water_gids = [
            self._geom("breach_water_0"),
            self._geom("breach_water_1"),
            self._geom("breach_water_2"),
        ]
        self.breach_alarm_gid = self._geom("breach_alarm_lamp")

        # Dynamic indicator materials
        self._mat_pad_blocked = self._mat("bay_pad_blocked")
        self._mat_pad_open = self._mat("bay_pad_open")
        self._mat_pad_powered = self._mat("bay_pad_powered")
        self._mat_led_red = self._mat("led_red")
        self._mat_led_amber = self._mat("led_amber")
        self._mat_led_green = self._mat("led_green")
        self._mat_water_jet = self._mat("seawater_jet")
        self._mat_water_spray = self._mat("seawater_spray")
        self._mat_sealed_hidden = self._mat("breach_sealed_hidden")
        self._mat_arc_core_patrol = self._mat("arc_plasma_patrol")
        self._mat_arc_core_alert = self._mat("arc_plasma_alert")
        self._mat_arc_beacon_patrol = self._mat("arc_beacon_patrol")
        self._mat_arc_beacon_alert = self._mat("arc_beacon_alert")
        self._mat_arc_ring_patrol = self._mat("arc_ring_patrol")
        self._mat_arc_ring_alert = self._mat("arc_ring_alert")

        # All manipulable rigid bodies: 2 depleted cells + 4 charged cells + 1 hull patch plate
        self.item_info: dict[str, dict] = {}
        all_specs = (
            list(self.layout["depleted_cells"])
            + list(self.layout["charged_cells"])
            + [self.layout["hull_patch"]]
        )
        for spec in all_specs:
            name = spec["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.item_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "handle_sid": self._site(f"{name}_handle"),
                "kind": spec["kind"],
                "origin_bay": spec.get("origin_bay"),
                "spec": spec,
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

        ax, ay, ayaw = arc_patrol_pose(self.layout, 0.0)
        d.qpos[self.arc_qadr[0]] = ax
        d.qpos[self.arc_qadr[1]] = ay
        d.qpos[self.arc_qadr[2]] = ayaw

        for adr, val in zip(self.arm_qadr, Q_HOME):
            d.qpos[adr] = val
        for adr, val in zip(self.hand_qadr, Q_AL_OPEN):
            d.qpos[adr] = val

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, Q_AL_OPEN):
            d.ctrl[aid] = val
        d.ctrl[self.breaker_trip_aid] = 0.0
        mujoco.mj_forward(m, d)

        # Brief equilibrium settle (0.04 s) with zero commands
        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

        self.start_state = {
            "bypass_side": int(self.layout["bypass_side"]),
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "arc_emitter": [round(float(d.qpos[a]), 3) for a in self.arc_qadr],
            "baffle": [round(v, 3) for v in self.layout["baffle"]["pos"]],
            "engine_bank": [round(v, 3) for v in self.layout["engine_bank"]["pos"]],
            "breaker": [round(v, 3) for v in self.layout["breaker"]["pos"]],
            "hull_breach": [round(v, 3) for v in self.layout["hull_breach"]["pos"]],
            "blocked_bays": sorted(c["origin_bay"] for c in self.layout["depleted_cells"]),
            "items": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in sorted(self.item_info.items())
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

    def arc_xy(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.arc_qadr[0]]), float(self.data.qpos[self.arc_qadr[1]]))

    def arc_yaw(self) -> float:
        return float(self.data.qpos[self.arc_qadr[2]])

    def item_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.item_info[name]["bid"]].copy()

    def item_yaw(self, name: str) -> float:
        R = self.data.xmat[self.item_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def breaker_angle(self) -> float:
        return float(self.data.qpos[self.breaker_qadr])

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
    # Sweeping Electrical Arc / Thermal Vent Emitter physics controller
    # ------------------------------------------------------------------
    def _update_arc_control(self) -> None:
        rx, ry = self.robot_xy()
        ax, ay = self.arc_xy()
        ayaw = self.arc_yaw()
        dist = math.hypot(rx - ax, ry - ay)

        arc_enabled = "arc_hazard_enforcement" not in self.game.off
        detect_r = float(self.game.number["arc_detect_radius_m"])
        in_catwalk = abs(ry) <= ARC_CATWALK_Y_HALF
        blocked = line_of_sight_blocked((ax, ay), (rx, ry), self._occluders)

        if arc_enabled and (not blocked) and ((in_catwalk and dist <= detect_r) or dist <= 1.05):
            if not self.arc_surging:
                self.arc_surging = True
                self.game.happen(
                    "arc_hazard_alerted",
                    robot_xy=[round(rx, 3), round(ry, 3)],
                    arc_xy=[round(ax, 3), round(ay, 3)],
                    distance_m=round(dist, 3),
                )

        if arc_enabled and self.arc_surging:
            dx, dy = rx - ax, ry - ay
            dnorm = max(math.hypot(dx, dy), 1e-6)
            vx = ARC_SURGE_SPEED * dx / dnorm
            vy = ARC_SURGE_SPEED * dy / dnorm
            des_yaw = math.atan2(dy, dx)
            vw = float(np.clip(4.0 * _wrap_angle(des_yaw - ayaw), -ARC_YAW_RATE, ARC_YAW_RATE))
        else:
            tx, ty, tyaw = arc_patrol_pose(self.layout, self.game.seconds)
            vx = float(np.clip(ARC_PATROL_GAIN * (tx - ax), -1.35, 1.35))
            vy = float(np.clip(ARC_PATROL_GAIN * (ty - ay), -1.35, 1.35))
            vw = float(np.clip(3.2 * _wrap_angle(tyaw - ayaw), -ARC_YAW_RATE, ARC_YAW_RATE))

        self.data.ctrl[self.arc_aids[0]] = vx
        self.data.ctrl[self.arc_aids[1]] = vy
        self.data.ctrl[self.arc_aids[2]] = vw

    # ------------------------------------------------------------------
    # Core physics step, real-contact detectors, and 20 Hz recording
    # ------------------------------------------------------------------
    def hand_aperture_m(self) -> float:
        """Euclidean distance (m) between Allegro opposing thumb tip and middle fingertip."""
        p_th = self.data.xpos[self.th_tip_bid]
        p_mf = self.data.xpos[self.mf_tip_bid]
        return float(np.linalg.norm(p_th - p_mf))

    def _hand_is_open_cmd(self) -> bool:
        return float(np.mean(self._hand_q_cmd[[1, 5, 9]])) < 0.40

    def _hand_is_closed_cmd(self) -> bool:
        return float(np.mean(self._hand_q_cmd[[1, 5, 9]])) > 0.65

    def _coerce_hand_cmd(self, hand_des) -> np.ndarray:
        if np.ndim(hand_des) == 0:
            # Scalar compatibility: 0.0 = closed pinch, >= 0.04 = open
            alpha = max(0.0, min(1.0, float(hand_des) / 0.04))
            return Q_AL_CLOSE + alpha * (Q_AL_OPEN - Q_AL_CLOSE)
        return np.asarray(hand_des, dtype=float)

    def step_control(self, base_vel_des, arm_q_des, hand_q_des) -> None:
        """Advance simulation by one control step (0.01 s = 5 physics steps of 0.002 s)."""
        if self.game.over:
            return

        loaded = self.held_item is not None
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
        self._hand_q_cmd = np.clip(self._coerce_hand_cmd(hand_q_des), self.hand_lo, self.hand_hi)

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, self._hand_q_cmd):
            self.data.ctrl[aid] = val

        # Mechanical Main Propulsion Breaker interlock trip-back pulse once dexterous hand releases
        if self._breaker_trip_pending and self._hand_is_open_cmd():
            self._breaker_trip_pending = False
            self._breaker_trip_timer = 0.45
        if self._breaker_trip_timer > 0.0:
            self._breaker_trip_timer = max(0.0, self._breaker_trip_timer - DT_CTRL)
            self.data.ctrl[self.breaker_trip_aid] = -4.5 if self.breaker_angle() > 0.04 else 0.0
        else:
            self.data.ctrl[self.breaker_trip_aid] = 0.0
        if self._breaker_fault_flash_timer > 0.0:
            self._breaker_fault_flash_timer = max(0.0, self._breaker_fault_flash_timer - DT_CTRL)

        self._update_arc_control()

        for _ in range(SUBSTEPS):
            mujoco.mj_step(self.model, self.data)

        self._run_detectors()
        self._update_visual_indicators()
        self.game.tick(DT_CTRL)
        self._step_count += 1
        if self._step_count % 5 == 0:
            self._write_record_frame()

    def _bay_has_depleted_cell(self, bay_pos: tuple[float, float]) -> bool:
        bx, by = float(bay_pos[0]), float(bay_pos[1])
        for dc in self.layout["depleted_cells"]:
            p = self.data.xpos[self.item_info[dc["name"]]["bid"]]
            if math.hypot(float(p[0]) - bx, float(p[1]) - by) < 0.22 and float(p[2]) < 0.20:
                return True
        return False

    def _run_detectors(self) -> None:
        d = self.data
        thumb_con: dict[str, int] = {name: 0 for name in self.item_info}
        finger_con: dict[str, int] = {name: 0 for name in self.item_info}
        robot_touch: set[str] = set()
        arc_robot_contact = False

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)
            if (g1 in self.arc_gids and g2 in self.robot_gids) or (g2 in self.arc_gids and g1 in self.robot_gids):
                arc_robot_contact = True
            for name, info in self.item_info.items():
                gids = info["gids"]
                if g1 in gids or g2 in gids:
                    other = g2 if g1 in gids else g1
                    if other in self.thumb_gids:
                        thumb_con[name] += 1
                    if other in self.finger_gids:
                        finger_con[name] += 1
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # 1. Real bilateral 4-finger contact grasp (thumb_con >= 1 AND finger_con >= 1), shove & throw detectors
        held_now = None
        hand_closed = self._hand_is_closed_cmd()
        for name, info in self.item_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            grasped = (
                thumb_con[name] >= 1
                and finger_con[name] >= 1
                and float(ppos[2]) > 0.015
                and hand_closed
            )
            ev = self._grasp_held[name].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen(
                    "item_picked_up",
                    item=name,
                    kind=info["kind"],
                    thumb_con=thumb_con[name],
                    finger_con=finger_con[name],
                )
            elif ev == "ended":
                self.game.happen("item_dropped", item=name, kind=info["kind"])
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
                self.game.happen("item_shoved_on_deck", item=name, distance_m=shove_d)

            throw_v = self._throw_monitors[name].step(
                DT_CTRL,
                is_held=self._grasp_held[name].on,
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
            )
            if throw_v > 0.0:
                self.game.happen("item_thrown", item=name, speed_mps=throw_v)

        self.held_item = held_now

        # 2. Depleted power-cell bay extraction & Discharge Bin deposit detectors
        bays = self.layout["engine_bank"]["bays"]
        bay_by_name = {b["name"]: b for b in bays}
        bin_slots = self.layout["discharge_bin"]["slots"]
        for dc in self.layout["depleted_cells"]:
            cname = dc["name"]
            info = self.item_info[cname]
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))

            obay = bay_by_name[dc["origin_bay"]]
            if self._bay_clear_monitors[dc["origin_bay"]].step(
                DT_CTRL,
                rel_xy=(float(ppos[0]) - float(obay["pos"][0]), float(ppos[1]) - float(obay["pos"][1])),
                z_m=float(ppos[2]),
            ):
                self.game.happen("depleted_bay_cleared", bay=dc["origin_bay"], cell=cname)

            if cname not in self.game.discharged_depleted:
                for sl in bin_slots:
                    sx, sy = float(sl["pos"][0]), float(sl["pos"][1])
                    if self._discharge_bin_monitors[(sl["name"], cname)].step(
                        DT_CTRL,
                        rel_xy=(float(ppos[0]) - sx, float(ppos[1]) - sy),
                        z_m=float(ppos[2]),
                        speed_mps=spd,
                        is_held=self._grasp_held[cname].on,
                    ):
                        self.game.happen(
                            "depleted_cell_discharged",
                            cell=cname,
                            origin_bay=dc["origin_bay"],
                            bin_slot=sl["name"],
                        )
                        break

        # 3. Charged power-cell upright seating detectors inside cleared Engine Bays
        for cc in self.layout["charged_cells"]:
            cname = cc["name"]
            if cname in self.game.used_charged_cells:
                continue
            info = self.item_info[cname]
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            for bay in bays:
                bname = bay["name"]
                if bname in self.game.charged_bays:
                    continue
                bx, by = float(bay["pos"][0]), float(bay["pos"][1])
                blocked = self._bay_has_depleted_cell((bx, by))
                if self._charged_bay_monitors[(bname, cname)].step(
                    DT_CTRL,
                    rel_xy=(float(ppos[0]) - bx, float(ppos[1]) - by),
                    z_m=float(ppos[2]),
                    speed_mps=spd,
                    is_held=self._grasp_held[cname].on,
                    blocked=blocked,
                ):
                    self.game.happen(
                        "charged_cell_seated",
                        bay=bname,
                        cell=cname,
                        bay_blocked_by_depleted=blocked,
                    )
                    break

        # 4. Physical Hull Breach Patch Plate seating detector over leaking breach frame
        if not self.game.hull_patched:
            hinfo = self.item_info["hull_patch"]
            ppos = d.xpos[hinfo["bid"]]
            pvel = d.qvel[hinfo["dadr"] : hinfo["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            hbx, hby = float(self.layout["hull_breach"]["pos"][0]), float(self.layout["hull_breach"]["pos"][1])
            if self._hull_patch_monitor.step(
                DT_CTRL,
                rel_xy=(float(ppos[0]) - hbx, float(ppos[1]) - hby),
                z_m=float(ppos[2]),
                speed_mps=spd,
                is_held=self._grasp_held["hull_patch"].on,
            ):
                self.game.happen("hull_breach_sealed", item="hull_patch")

        # 5. Physical Hinged Main Propulsion Breaker Lever pull detector (>= 50 deg = 0.8727 rad)
        bang = self.breaker_angle()
        if self._breaker_monitor.step(DT_CTRL, bang):
            faults_before = self.game.breaker_fault_count
            self.game.happen("breaker_pulled", angle_rad=round(bang, 3))
            if self.game.breaker_fault_count > faults_before:
                # Mechanical interlock fault: trip lever back to OFF once gripper releases
                self._breaker_trip_pending = True
                self._breaker_fault_flash_timer = 1.6

        # 6. Sweeping Electrical Arc / Thermal Vent Hazard overlap detector
        rx, ry = self.robot_xy()
        ax, ay = self.arc_xy()
        adist = math.hypot(rx - ax, ry - ay)
        arc_hit = arc_robot_contact or (adist <= float(self.game.number["arc_hit_radius_m"]))
        if self._arc_hit_held.step(DT_CTRL, arc_hit) == "began":
            self._hand_q_cmd = Q_AL_OPEN.copy()
            for aid, val in zip(self.hand_aids, Q_AL_OPEN):
                self.data.ctrl[aid] = val
            self.game.happen(
                "arc_hazard_hit",
                robot_xy=[round(rx, 3), round(ry, 3)],
                arc_xy=[round(ax, 3), round(ay, 3)],
                distance_m=round(adist, 3),
                body_contact=bool(arc_robot_contact),
            )

    def _update_visual_indicators(self) -> None:
        # Engine bay detent pads & status LEDs (red blocked -> amber open -> emerald/cyan powered)
        for bay in self.layout["engine_bank"]["bays"]:
            bname = bay["name"]
            pad_gid, lamp_gid = self.bay_visuals[bname]
            if bname in self.game.charged_bays:
                self.model.geom_matid[pad_gid] = self._mat_pad_powered
                self.model.geom_matid[lamp_gid] = self._mat_led_green
            elif self._bay_has_depleted_cell(tuple(bay["pos"])):
                self.model.geom_matid[pad_gid] = self._mat_pad_blocked
                self.model.geom_matid[lamp_gid] = self._mat_led_red
            else:
                self.model.geom_matid[pad_gid] = self._mat_pad_open
                self.model.geom_matid[lamp_gid] = self._mat_led_amber

        # Discharge bin pads & lamp
        n_dis = len(self.game.discharged_depleted)
        for idx, gid in enumerate(self.bin_slot_pads):
            self.model.geom_matid[gid] = self._mat_pad_powered if idx < n_dis else self._mat_pad_open
        self.model.geom_matid[self.bin_lamp_gid] = (
            self._mat_led_green if n_dis >= self.game.depleted_total else self._mat_led_amber
        )

        # Leaking hull breach seawater spray & alarm lamp
        if self.game.hull_patched:
            for gid in self.breach_water_gids:
                self.model.geom_matid[gid] = self._mat_sealed_hidden
            self.model.geom_matid[self.breach_alarm_gid] = self._mat_led_green
        else:
            self.model.geom_matid[self.breach_water_gids[0]] = self._mat_water_jet
            self.model.geom_matid[self.breach_water_gids[1]] = self._mat_water_jet
            self.model.geom_matid[self.breach_water_gids[2]] = self._mat_water_spray
            self.model.geom_matid[self.breach_alarm_gid] = self._mat_led_red

        # Main Propulsion Breaker status lamp & lever knob
        if self.game.breaker_engaged:
            bmat = self._mat_led_green
        elif self._breaker_fault_flash_timer > 0.0:
            bmat = self._mat_led_red
        elif self.game.prerequisites_met:
            bmat = self._mat_led_amber
        else:
            bmat = self._mat_led_red
        self.model.geom_matid[self.breaker_lamp_gid] = bmat
        self.model.geom_matid[self.breaker_knob_gid] = bmat

        # Sweeping Electrical Arc Emitter alert glow
        alert = self.arc_surging and ("arc_hazard_enforcement" not in self.game.off)
        self.model.geom_matid[self.arc_core_gid] = (
            self._mat_arc_core_alert if alert else self._mat_arc_core_patrol
        )
        self.model.geom_matid[self.arc_beacon_gid] = (
            self._mat_arc_beacon_alert if alert else self._mat_arc_beacon_patrol
        )
        self.model.geom_matid[self.arc_ring_gid] = (
            self._mat_arc_ring_alert if alert else self._mat_arc_ring_patrol
        )

    def _write_record_frame(self) -> None:
        if self._record_fp is None:
            return
        d = self.data
        rec = {
            "t": round(self.game.seconds, 3),
            "clock_label": self.game.clock_str,
            "time_remaining_s": round(self.game.time_remaining_s, 2),
            "flood_pct": round(self.game.flood_pct, 1),
            "integrity_pct": round(self.game.integrity_pct, 1),
            "qpos": [round(float(v), 4) for v in d.qpos],
            "qvel": [round(float(v), 3) for v in d.qvel],
            "held_item": self.held_item,
            "hull_patched": bool(self.game.hull_patched),
            "depleted_discharged": sorted(self.game.discharged_depleted),
            "charged_bays": sorted(self.game.charged_bays.keys()),
            "breaker_engaged": bool(self.game.breaker_engaged),
            "breaker_faults": int(self.game.breaker_fault_count),
            "arc_surging": bool(self.arc_surging),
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
        steps: int = 55,
    ) -> np.ndarray:
        """Damped least-squares 6-DOF UR5e arm IK in current mobile-base world pose."""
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
            q = np.clip(q + np.clip(dq, -0.32, 0.32), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(self, q_target: np.ndarray, hand_target, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        h0 = self._hand_q_cmd.copy()
        h1 = self._coerce_hand_cmd(hand_target)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control((0.0, 0.0, 0.0), q0 + s * (q_target - q0), h0 + s * (h1 - h0))

    # ------------------------------------------------------------------
    # Six shared physical actions (called identically by every plan)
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
        avoid_arc_hazard: bool = True,
        timeout_s: float = 40.0,
        tol_m: float = 0.04,
        require_hold_item: str | None = None,
        speed_hint: int = 2,
        direct: bool = False,
    ) -> bool:
        """Action 1: Drive wheeled rover along A* path to (target_xy, target_yaw)."""
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        obs = self._obs_safe if avoid_arc_hazard else self._obs_direct
        if direct:
            path = [start_xy, tuple(target_xy)]
        else:
            clr = ROBOT_CLEARANCE_LOADED if self.held_item is not None else ROBOT_CLEARANCE_FREE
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
                if require_hold_item is not None and self.held_item != require_hold_item:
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

                loaded = self.held_item is not None
                cruise = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
                if is_last:
                    v_brake = math.sqrt(max(0.0, 2.8 * dist))
                    spd = min(cruise, max(0.10, min(2.2 * dist, v_brake)))
                else:
                    spd = min(cruise, max(0.28, 2.2 * dist))
                if loaded and abs(yaw_err) > 0.70 and dist > 0.18:
                    spd = min(spd, 0.38)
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

    def grasp_item(self, item_name: str, avoid_arc_hazard: bool = True) -> bool:
        """Action 2: Drive to a power cell or hull patch plate, pinch its 34 mm bail by pure friction, and lift clear."""
        if self.game.over or item_name not in self.item_info:
            return False
        info = self.item_info[item_name]
        spec = info["spec"]
        face_yaw = float(spec["stand_yaw"])

        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.14)
        ok_pre = self.drive_to(
            tuple(spec["pre_stand"]),
            target_yaw=face_yaw,
            dest_name="",
            avoid_arc_hazard=avoid_arc_hazard,
            tol_m=0.07,
            speed_hint=2,
        )
        if not ok_pre or self.game.over:
            return False

        ok = self.drive_to(
            tuple(spec["stand"]),
            target_yaw=face_yaw,
            dest_name=f"pickup_{item_name}",
            avoid_arc_hazard=avoid_arc_hazard,
            tol_m=0.03,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{item_name}", speed_hint=1)
        handle_p = self.data.site_xpos[info["handle_sid"]].copy()
        jaw_yaw = _wrap_angle(self.item_yaw(item_name) + math.pi / 2.0)
        if math.cos(_wrap_angle(jaw_yaw - self.robot_yaw())) < 0.0:
            jaw_yaw = _wrap_angle(jaw_yaw + math.pi)
        R_grasp = _hand_down_mat(jaw_yaw)

        q_pre = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.16]), R_grasp, Q_HOME, Q_HOME, steps=70)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.24)
        tgt_grasp = handle_p + np.array([0.0, 0.0, -0.015])
        q_grasp = self.solve_ik(tgt_grasp, R_grasp, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.26)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.28:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - tgt_grasp)) < 0.012:
                break
            self.step_control((0.0, 0.0, 0.0), q_grasp, Q_AL_OPEN)

        # Close 4 dexterous fingers bilaterally onto the 34 mm bail bar (thumb + 3 opposing fingers)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.30)
        # Hold briefly to ensure solid bilateral contact force build-up
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.08)
        # Lift straight UP (+0.27 m) so depleted cells clear the 0.22 m bay pocket walls completely!
        q_lift = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.28]), R_grasp, q_grasp, Q_CARRY, steps=65)
        self.move_arm_smooth(q_lift, Q_AL_CLOSE, 0.28)
        self.move_arm_smooth(Q_CARRY, Q_AL_CLOSE, 0.26)

        # Back straight out to pre_stand cleanly clear of bay cheeks / neighboring cells
        if self.held_item == item_name and not self.game.over:
            self.drive_to(
                tuple(spec["pre_stand"]),
                target_yaw=face_yaw,
                dest_name="",
                avoid_arc_hazard=avoid_arc_hazard,
                tol_m=0.07,
                require_hold_item=item_name,
                speed_hint=1,
                direct=True,
            )
        return self.held_item == item_name

    def _place_held_at(
        self,
        item_name: str,
        pre_stand: tuple[float, float],
        stand: tuple[float, float],
        stand_yaw: float,
        target_xy: tuple[float, float],
        place_z: float,
        above_z: float,
        dest_name: str,
        action_label: str,
        done_fn,
        avoid_arc_hazard: bool = True,
    ) -> bool:
        """Shared precision placement routine for hull patch, discharge bin, and engine bays."""
        if self.game.over or self.held_item != item_name:
            return False

        ok_pre = self.drive_to(
            tuple(pre_stand),
            target_yaw=stand_yaw,
            dest_name="",
            avoid_arc_hazard=avoid_arc_hazard,
            tol_m=0.07,
            require_hold_item=item_name,
            speed_hint=2,
        )
        if not ok_pre or self.game.over or self.held_item != item_name:
            return False

        ok = self.drive_to(
            tuple(stand),
            target_yaw=stand_yaw,
            dest_name=dest_name,
            avoid_arc_hazard=avoid_arc_hazard,
            tol_m=0.03,
            require_hold_item=item_name,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over or self.held_item != item_name:
            return False

        self.set_action_label(action_label, speed_hint=1)
        # Pure kinematic calibration for the asymmetric right-hand Allegro pinch center vs grip_site
        left_xy = np.array([-math.sin(stand_yaw), math.cos(stand_yaw)], dtype=float)
        tx, ty = float(target_xy[0]) + 0.032 * left_xy[0], float(target_xy[1]) + 0.032 * left_xy[1]
        R_drop = _hand_down_mat(stand_yaw)

        p_above = np.array([tx, ty, float(above_z)], dtype=float)
        p_mid = np.array([tx, ty, 0.5 * (float(above_z) + float(place_z))], dtype=float)
        p_place = np.array([tx, ty, float(place_z)], dtype=float)

        q_cur = self._arm_q_cmd.copy()
        q_above = self.solve_ik(p_above, R_drop, q_cur, Q_CARRY, steps=60)
        self.move_arm_smooth(q_above, Q_AL_CLOSE, 0.26)
        # Align cleanly over the bay pocket BEFORE descending vertically so cell clears all walls
        t_abv = self.game.seconds
        while not self.game.over and (self.game.seconds - t_abv) < 0.30:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - p_above)) < 0.025:
                break
            self.step_control((0.0, 0.0, 0.0), q_above, Q_AL_CLOSE)

        # Straight vertical two-segment descent (no joint-space outward arc into bay back wall)
        q_mid = self.solve_ik(p_mid, R_drop, q_above, Q_HOME, steps=55)
        self.move_arm_smooth(q_mid, Q_AL_CLOSE, 0.18)
        q_place = self.solve_ik(p_place, R_drop, q_mid, Q_HOME, steps=65)
        self.move_arm_smooth(q_place, Q_AL_CLOSE, 0.20)
        # Settle down until the carried object rests flat on the deck/frame before opening fingers
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.40:
            if float(self.item_pos(item_name)[2]) <= 0.010:
                break
            self.step_control((0.0, 0.0, 0.0), q_place, Q_AL_CLOSE)

        # Relax thumb + 3 fingers gently so the planted object stays dead-center without finger sweep
        self.move_arm_smooth(q_place, Q_AL_RELEASE, 0.18)
        self.move_arm_smooth(q_above, Q_AL_OPEN, 0.22)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.14)

        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < 0.70:
            if done_fn():
                break
            self.step_control((0.0, 0.0, 0.0), Q_HOME, Q_AL_OPEN)

        if not self.game.over:
            self.drive_to(
                tuple(pre_stand),
                target_yaw=stand_yaw,
                dest_name="",
                avoid_arc_hazard=avoid_arc_hazard,
                tol_m=0.08,
                speed_hint=1,
                direct=True,
            )
        return bool(done_fn())

    def seat_hull_patch(self, avoid_arc_hazard: bool = True) -> bool:
        """Action 3: Carry held Hull Breach Patch Plate to the leaking bulkhead breach frame and seat it."""
        if self.held_item != "hull_patch":
            return False
        hb = self.layout["hull_breach"]
        return self._place_held_at(
            item_name="hull_patch",
            pre_stand=tuple(hb["pre_stand"]),
            stand=tuple(hb["stand"]),
            stand_yaw=float(hb["stand_yaw"]),
            target_xy=tuple(hb["pos"]),
            place_z=0.195,
            above_z=0.46,
            dest_name="hull_breach_frame",
            action_label="patch:hull_breach",
            done_fn=lambda: self.game.hull_patched,
            avoid_arc_hazard=avoid_arc_hazard,
        )

    def deposit_depleted_cell(self, slot_index: int = 0, avoid_arc_hazard: bool = True) -> bool:
        """Action 4: Carry held depleted power cell to the North Discharge Bin and deposit into `slot_index`."""
        item_name = self.held_item
        if item_name is None or self.item_info[item_name]["kind"] != "depleted_cell":
            return False
        slots = self.layout["discharge_bin"]["slots"]
        sl = slots[int(slot_index) % len(slots)]
        return self._place_held_at(
            item_name=item_name,
            pre_stand=tuple(sl["pre_stand"]),
            stand=tuple(sl["stand"]),
            stand_yaw=float(sl["stand_yaw"]),
            target_xy=tuple(sl["pos"]),
            place_z=0.275,
            above_z=0.56,
            dest_name=f"discharge_{sl['name']}",
            action_label=f"discharge:{item_name}",
            done_fn=lambda: item_name in self.game.discharged_depleted,
            avoid_arc_hazard=avoid_arc_hazard,
        )

    def seat_charged_cell(self, bay_index: int = 0, avoid_arc_hazard: bool = True) -> bool:
        """Action 5: Carry held charged cyan power cell and seat upright into cleared Engine Bay `bay_index`."""
        item_name = self.held_item
        if item_name is None or self.item_info[item_name]["kind"] != "charged_cell":
            return False
        bays = self.layout["engine_bank"]["bays"]
        bay = bays[int(bay_index) % len(bays)]
        bname = bay["name"]
        return self._place_held_at(
            item_name=item_name,
            pre_stand=tuple(bay["pre_stand"]),
            stand=tuple(bay["stand"]),
            stand_yaw=float(bay["stand_yaw"]),
            target_xy=tuple(bay["pos"]),
            place_z=0.275,
            above_z=0.56,
            dest_name=f"engine_{bname}",
            action_label=f"seat:{item_name}->{bname}",
            done_fn=lambda: bname in self.game.charged_bays,
            avoid_arc_hazard=avoid_arc_hazard,
        )

    def flip_propulsion_breaker(self, avoid_arc_hazard: bool = True) -> bool:
        """Action 6: Drive to South Engine Control Console and pull hinged Main Propulsion Breaker lever past 50 deg."""
        if self.game.over:
            return False
        br = self.layout["breaker"]
        face_yaw = float(br["stand_yaw"])
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.14)
        ok = self.drive_to(
            tuple(br["stand"]),
            target_yaw=face_yaw,
            dest_name="propulsion_breaker",
            avoid_arc_hazard=avoid_arc_hazard,
            tol_m=0.03,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("breaker:main_propulsion", speed_hint=1)
        tip_p = self.data.site_xpos[self.breaker_tip_sid].copy()
        R_brk = _hand_down_mat(face_yaw)
        q_pre = self.solve_ik(tip_p + np.array([0.0, 0.0, 0.12]), R_brk, Q_HOME, Q_HOME, steps=65)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.22)
        tgt_gr = tip_p + np.array([0.0, 0.0, -0.010])
        q_gr = self.solve_ik(tgt_gr, R_brk, q_pre, Q_HOME, steps=75)
        self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.26)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.24:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - tgt_gr)) < 0.014:
                break
            self.step_control((0.0, 0.0, 0.0), q_gr, Q_AL_OPEN)

        self.move_arm_smooth(q_gr, Q_AL_CLOSE, 0.26)

        bx0, by0 = float(br["pos"][0]), float(br["pos"][1])
        bz0 = BREAKER_BASE_Z + 0.02
        sdir = float(br["swing_dir"])
        q_cur = q_gr.copy()
        for ang in np.linspace(0.18, 1.28, 9):
            if self.game.over:
                break
            wx = bx0 + sdir * BREAKER_LEN * math.sin(ang)
            wz = bz0 + BREAKER_LEN * math.cos(ang)
            q_cur = self.solve_ik(np.array([wx, by0, wz], dtype=float), R_brk, q_cur, Q_HOME, steps=35)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.08)

        # Hold past 50 deg (0.8727 rad), then release cleanly (so interlock trip-back snaps lever back if premature!)
        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.18)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.18)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)
        return bool(self.game.breaker_engaged)
