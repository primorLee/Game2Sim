"""Pure-physics MuJoCo 4.2.0 simulation runtime & shared robot skills for Half-Life 2: Route Kanal.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Every cinderblock,
hinged counterweight seesaw beam, Combine energy plug, recessed socket, Combine energy
barrier, patrolling Manhack drone, hinged sluice lever, rusted bulkhead gate, and
Lambda HEV Supply Crate operates purely through real MuJoCo rigid-body contacts and
joints (zero welds, zero gluing, zero teleportation).
"""

from __future__ import annotations

import gzip
import json
import math
import pathlib

import mujoco
import numpy as np

from env.detect import (
    BatterySocketMonitor,
    ExtractionDockMonitor,
    FloorShoveMonitor,
    ForcefieldBypassMonitor,
    Held,
    LeverDetentMonitor,
    ManhackHazardMonitor,
    SeesawMonitor,
    SplitGateMonitor,
    ThrowMonitor,
)
from env.layout import (
    BARRIER_STROKE_Y,
    BAT_HANDLE_Z,
    BLOCK_HANDLE_Z,
    BULKHEAD_STROKE_Y,
    CHAMBER_HALF_X,
    CHAMBER_HALF_Y,
    CRATE_HANDLE_Z,
    LEVER_BASE_Z,
    LEVER_LEN,
    MANHACK_DOCK_OFFSET_Y,
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    SEESAW_CRADLE_X,
    SEESAW_UP_ANGLE,
    manhack_open_time_remaining,
    manhack_target_y,
    shortest_path_2d,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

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

# UR5e base has quat="0 0 0 -1", so shoulder_pan = pi faces +X forward.
# Single continuous palm-down manifold: palm +X straight DOWN (-Z) and palm +Z forward/away from rover.
# Compact tucked Q_HOME keeps max_x <= 0.35 m; Q_CARRY / Q_CARRY_HIGH keep held payloads clear of pedestal & seesaw.
Q_HOME = np.array([3.344, -2.680, 2.446, 3.375, -1.775, 1.570], dtype=float)
Q_IK_SEED = np.array([math.pi, -1.350, 2.150, 2.340, -1.570, 1.570], dtype=float)
Q_CARRY = np.array([3.075, -2.077, 2.587, 2.632, -1.504, 1.571], dtype=float)
Q_CARRY_HIGH = np.array([3.071, -2.125, 1.654, 3.613, -1.500, 1.571], dtype=float)

# Wonik Allegro 16-DOF 4-finger dexterous hand postures (204 mm open, firm opposing wrap close)
Q_AL_OPEN = np.array(
    [0.0, 0.05, 0.05, 0.05,  0.0, 0.05, 0.05, 0.05,  0.0, 0.05, 0.05, 0.05,  1.25, 0.05, 0.05, 0.05],
    dtype=float,
)
Q_AL_CLOSE = np.array(
    [0.0, 1.58, 1.44, 1.38,  0.0, 1.58, 1.44, 1.38,  0.0, 1.58, 1.44, 1.38,  1.40, 0.28, 1.20, 0.92],
    dtype=float,
)
Q_AL_FIST = np.array(
    [0.0, 1.35, 1.45, 1.25,  0.0, 1.35, 1.45, 1.25,  0.0, 1.35, 1.45, 1.25,  1.35, 0.55, 1.20, 1.10],
    dtype=float,
)

# Allegro grip_site in palm frame vs exact centered 4-finger pinch pocket:
# Shifting target by R @ (P_GRIP_LOCAL - P_PINCH_LOCAL) aligns all 3 fingers (ff/mf/rf)
# symmetrically against the opposing thumb and centers placements in bays/sockets/dock.
P_GRIP_LOCAL = np.array([0.0628, 0.0205, -0.0246], dtype=float)
# Open hand wraps cleanly around the sides of the 34 mm / 76 mm handle at x_palm = 0.068 (zero top-bump!)
# and closes in-place so all 3 fingers + opposing thumb clamp squarely at handle mid-height.
DELTA_OPEN = P_GRIP_LOCAL - np.array([0.068, 0.004, -0.006], dtype=float)
DELTA_PINCH = P_GRIP_LOCAL - np.array([0.066, 0.006, -0.018], dtype=float)
# Measured inverse offset from held object body center back to grip_site during a closed grasp
DELTA_PLACE = np.array([-0.005, 0.012, 0.006], dtype=float)

BASE_MAX_SPEED_FREE = 1.72
BASE_MAX_SPEED_LOADED = 1.28
BASE_MAX_YAW_FREE = 2.15
BASE_MAX_YAW_LOADED = 1.05
BASE_MAX_ACCEL = 2.8
BASE_MAX_ANG_ACCEL = 3.0


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _rot_y(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def _hand_down_mat(yaw: float) -> np.ndarray:
    """Proper SO(3) palm-down rotation: palm +X straight DOWN (-Z),
    palm +Z (opposing 3-finger vs thumb pinch axis) along (cos(yaw), sin(yaw), 0),
    palm +Y (3-finger spread) along (-sin(yaw), cos(yaw), 0)."""
    return _rot_z(yaw) @ np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])


class RouteKanalEnv:
    """MuJoCo 4.2.0 runtime environment for Half-Life 2: Route Kanal Battery Gate."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_all_open = static_obstacles(layout, include_closed_barrier=False, include_closed_bulkhead=False)
        self._obs_barrier_closed = static_obstacles(layout, include_closed_barrier=True, include_closed_bulkhead=True)
        self._obs_bulkhead_closed = static_obstacles(layout, include_closed_barrier=False, include_closed_bulkhead=True)

        # Pure-Python physical detectors
        num = game.number
        self._grasp_held = {name: Held(start_s=0.05, end_s=0.08) for name in self.obj_info}
        self._seesaw_monitor = SeesawMonitor(
            tip_angle_rad=float(num["seesaw_tip_angle_rad"]),
            required_blocks=int(num["cinderblocks_required"]),
            tip_hold_s=float(num["seesaw_hold_s"]),
        )
        self._socket_monitors = {
            "socket_1": BatterySocketMonitor(
                min_upright_cos=float(num["battery_upright_cos"]),
                hold_s=float(num["battery_socket_hold_s"]),
            ),
            "socket_2": BatterySocketMonitor(
                min_upright_cos=float(num["battery_upright_cos"]),
                hold_s=float(num["battery_socket_hold_s"]),
            ),
        }
        self._barrier_monitor = SplitGateMonitor(open_threshold_m=float(num["barrier_open_threshold_m"]))
        self._lever_monitor = LeverDetentMonitor(
            detent_rad=float(num["lever_detent_angle_rad"]),
            hold_s=float(num["lever_hold_s"]),
        )
        self._bulkhead_monitor = SplitGateMonitor(open_threshold_m=float(num["bulkhead_open_threshold_m"]))
        self._dock_monitor = ExtractionDockMonitor(hold_s=float(num["dock_settle_hold_s"]))
        self._manhack_monitor = ManhackHazardMonitor(hold_s=float(num["manhack_strike_hold_s"]))
        self._bypass_monitor = ForcefieldBypassMonitor(hold_s=0.06)
        self._shove_monitors = {
            name: FloorShoveMonitor(max_slide_m=float(num["floor_shove_dist_m"]))
            for name in self.obj_info
        }
        self._throw_monitors = {
            name: ThrowMonitor(min_horiz_speed_mps=float(num["throw_speed_mps"]))
            for name in self.obj_info
        }

        # Runtime state
        self.held_object: str | None = None
        self._patrol_activated = False
        self._patrol_start_t = 0.0
        self._loaded_blocks_logged: set[str] = set()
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
        self.mf_tip_bid = self._body("mf_tip")
        self.th_tip_bid = self._body("th_tip")

        self.grip_sid = self._site("grip_site")
        self.robot_bid = self._body("robot_base")

        # Robot body & Allegro bilateral thumb / 3-finger collision geoms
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
            if (mujoco.mj_id2name(m, obj.mjOBJ_BODY, int(m.geom_bodyid[g])) or "").startswith("th_")
            and m.geom_contype[g] > 0
        }
        self.finger_gids = {
            g
            for g in range(m.ngeom)
            if (mujoco.mj_id2name(m, obj.mjOBJ_BODY, int(m.geom_bodyid[g])) or "").startswith(("ff_", "mf_", "rf_"))
            and m.geom_contype[g] > 0
        }

        # Hinged Counterweight Seesaw
        self.seesaw_qadr = int(m.jnt_qposadr[self._jnt("seesaw_hinge")])
        self.seesaw_bid = self._body("seesaw_beam")
        self.seesaw_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == self.seesaw_bid and m.geom_contype[g] > 0}
        self.bay_sids = [self._site(f"seesaw_bay_{i}") for i in range(3)]
        self.seesaw_led_gid = self._geom("seesaw_status_led")

        # Combine Forcefield Sockets 1 & 2
        self.socket_floor_sids = {
            "socket_1": self._site("socket_1_floor_site"),
            "socket_2": self._site("socket_2_floor_site"),
        }
        self.socket_floor_gids = {
            "socket_1": {self._geom("socket_1_floor_c")},
            "socket_2": {self._geom("socket_2_floor_c")},
        }
        self.socket_ring_gids = {
            "socket_1": (self._geom("socket_1_status_ring"), self._geom("socket_1_pad_v")),
            "socket_2": (self._geom("socket_2_status_ring"), self._geom("socket_2_pad_v")),
        }

        # Combine Energy Barrier
        self.barrier_n_qadr = int(m.jnt_qposadr[self._jnt("barrier_north_slide")])
        self.barrier_s_qadr = int(m.jnt_qposadr[self._jnt("barrier_south_slide")])
        self.barrier_n_aid = self._act("act_barrier_n")
        self.barrier_s_aid = self._act("act_barrier_s")
        self.barrier_gids = {self._geom("barrier_n_c"), self._geom("barrier_s_c")}
        self.barrier_led_gid = self._geom("barrier_status_bar")

        # Patrolling Combine Manhack Drone
        self.manhack_y_qadr = int(m.jnt_qposadr[self._jnt("manhack_y_slide")])
        self.manhack_y_aid = self._act("act_manhack_y")
        self.manhack_spin_aid = self._act("act_manhack_spin")
        self.manhack_gids = {self._geom("manhack_c")}
        self.manhack_beacon_gids = [self._geom("mh_beacon_n"), self._geom("mh_beacon_s")]

        # Hinged Canal Sluice Valve Lever
        self.lever_qadr = int(m.jnt_qposadr[self._jnt("sluice_lever_hinge")])
        self.lever_tip_sid = self._site("sluice_lever_tip")
        self.lever_ring_gid = self._geom("sluice_lever_status_ring")

        # Rusted Canal Bulkhead Gate
        self.bulkhead_n_qadr = int(m.jnt_qposadr[self._jnt("bulkhead_north_slide")])
        self.bulkhead_s_qadr = int(m.jnt_qposadr[self._jnt("bulkhead_south_slide")])
        self.bulkhead_n_aid = self._act("act_bulkhead_n")
        self.bulkhead_s_aid = self._act("act_bulkhead_s")
        self.bulkhead_led_gid = self._geom("bulkhead_status_bar")

        # East Extraction Dock
        self.dock_top_sid = self._site("dock_top_site")
        self.dock_pad_gids = {self._geom("dock_pad_c")}
        self.dock_ring_gid = self._geom("dock_status_ring")

        # Indicator materials
        self._mat_amber = self._mat("led_amber")
        self._mat_cyan = self._mat("led_cyan")
        self._mat_red = self._mat("led_red_alert")
        self._mat_green = self._mat("led_green_safe")

        # Graspable objects: 3 cinderblocks, 2 Combine batteries, 1 Lambda Supply Crate
        self.obj_info: dict[str, dict] = {}
        all_specs = list(self.layout["blocks"]) + list(self.layout["batteries"]) + [self.layout["supply_crate"]]
        for spec in all_specs:
            name = spec["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.obj_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "handle_sid": self._site(f"{name}_handle"),
                "kind": spec["kind"],
                "mass": float(spec["mass"]),
                "spec": spec,
            }

    def reset(self) -> dict:
        """Deterministically reset MuJoCo state from `self.layout` and return rounded `start` dict."""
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

        self._base_vel_cmd[:] = 0.0
        self._arm_q_cmd = Q_HOME.copy()
        self._hand_q_cmd = Q_AL_OPEN.copy()

        # Start hinged seesaw resting cleanly at elevated UP stop (-0.34 rad)
        d.qpos[self.seesaw_qadr] = SEESAW_UP_ANGLE

        # If combine_interlock_enforcement is OFF, Combine Barrier & Bulkhead Gate open cleanly
        interlock_off = "combine_interlock_enforcement" in self.game.off
        b_init = BARRIER_STROKE_Y if interlock_off else 0.0
        k_init = BULKHEAD_STROKE_Y if interlock_off else 0.0
        d.qpos[self.barrier_n_qadr] = b_init
        d.qpos[self.barrier_s_qadr] = b_init
        d.ctrl[self.barrier_n_aid] = b_init
        d.ctrl[self.barrier_s_aid] = b_init
        d.qpos[self.bulkhead_n_qadr] = k_init
        d.qpos[self.bulkhead_s_qadr] = k_init
        d.ctrl[self.bulkhead_n_aid] = k_init
        d.ctrl[self.bulkhead_s_aid] = k_init

        # Manhack initial pose: parked in side alcove if enforcement OFF, else centerline guard
        if "manhack_hazard_enforcement" in self.game.off:
            dock_off = float(self.layout["manhack"]["dock_dir"]) * MANHACK_DOCK_OFFSET_Y
            d.qpos[self.manhack_y_qadr] = dock_off
            d.ctrl[self.manhack_y_aid] = dock_off
            d.ctrl[self.manhack_spin_aid] = 0.0
        else:
            d.qpos[self.manhack_y_qadr] = 0.0
            d.ctrl[self.manhack_y_aid] = 0.0
            d.ctrl[self.manhack_spin_aid] = 0.0

        mujoco.mj_forward(m, d)
        for _ in range(30):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)
        self._update_visual_indicators()

        self.start_state = {
            "y_sign": int(self.layout["y_sign"]),
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "seesaw": [round(v, 3) for v in self.layout["seesaw"]["fulcrum"]],
            "barrier": [round(float(self.layout["barrier"]["x"]), 3), round(float(self.layout["barrier"]["y"]), 3)],
            "manhack": [
                round(float(self.layout["manhack"]["x"]), 3),
                round(float(self.layout["manhack"]["period_s"]), 3),
                round(float(self.layout["manhack"]["init_guard_s"]), 3),
            ],
            "bulkhead": [round(float(self.layout["bulkhead"]["x"]), 3), round(float(self.layout["bulkhead"]["y"]), 3)],
            "lever": [round(v, 3) for v in self.layout["sluice_lever"]["pos"]],
            "dock": [round(v, 3) for v in self.layout["extraction_dock"]["pos"]],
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

    def object_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.obj_info[name]["bid"]].copy()

    def object_yaw(self, name: str) -> float:
        R = self.data.xmat[self.obj_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def object_upright_cos(self, name: str) -> float:
        R = self.data.xmat[self.obj_info[name]["bid"]].reshape(3, 3)
        return float(R[2, 2])

    def seesaw_angle_rad(self) -> float:
        return float(self.data.qpos[self.seesaw_qadr])

    def barrier_slides_m(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.barrier_n_qadr]), float(self.data.qpos[self.barrier_s_qadr]))

    def bulkhead_slides_m(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.bulkhead_n_qadr]), float(self.data.qpos[self.bulkhead_s_qadr]))

    def lever_angle_rad(self) -> float:
        return float(self.data.qpos[self.lever_qadr])

    def manhack_world_y(self) -> float:
        return float(self.layout["manhack"]["y_center"]) + float(self.data.qpos[self.manhack_y_qadr])

    def manhack_active_time_s(self) -> float:
        if not self._patrol_activated:
            return 0.0
        return max(0.0, self.game.seconds - self._patrol_start_t)

    def manhack_is_safe_window(self, min_remaining_s: float = 1.65) -> bool:
        """Player-visible safe transit indicator mirroring the overhead green/red Manhack beacons."""
        if "manhack_hazard_enforcement" in self.game.off:
            return True
        if not self._patrol_activated:
            return False
        rem = manhack_open_time_remaining(self.layout, self.manhack_active_time_s(), patrol_active=True)
        yc = float(self.layout["manhack"]["y_center"])
        return rem >= min_remaining_s and abs(self.manhack_world_y() - yc) >= 1.10

    def hand_aperture_m(self) -> float:
        """Euclidean distance (meters) between Allegro middle-finger tip and opposing thumb tip."""
        return float(np.linalg.norm(self.data.xpos[self.mf_tip_bid] - self.data.xpos[self.th_tip_bid]))

    def _hand_closed_ratio(self) -> float:
        """Normalized Allegro closing progress in [0, 1] from Q_AL_OPEN toward Q_AL_CLOSE."""
        num = float(np.dot(self._hand_q_cmd - Q_AL_OPEN, Q_AL_CLOSE - Q_AL_OPEN))
        den = float(np.dot(Q_AL_CLOSE - Q_AL_OPEN, Q_AL_CLOSE - Q_AL_OPEN))
        return max(0.0, min(1.0, num / max(den, 1e-6)))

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
        """Advance simulation by one control step (0.01 s = 5 MuJoCo substeps at 0.002 s)."""
        if self.game.over:
            return

        loaded = self.held_object is not None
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

        # 1. Combine Energy Barrier retracts ONLY when both Combine batteries are seated (or interlock OFF)
        bar_open_cmd = BARRIER_STROKE_Y if self.game.can_deactivate_forcefield() else 0.0
        self.data.ctrl[self.barrier_n_aid] = bar_open_cmd
        self.data.ctrl[self.barrier_s_aid] = bar_open_cmd

        # 2. Patrolling Combine Manhack Drone actuator targets
        if "manhack_hazard_enforcement" in self.game.off:
            mh_slide = float(self.layout["manhack"]["dock_dir"]) * MANHACK_DOCK_OFFSET_Y
            mh_spin = 0.0
        else:
            yc = float(self.layout["manhack"]["y_center"])
            mh_y = manhack_target_y(self.layout, self.manhack_active_time_s(), patrol_active=self._patrol_activated)
            mh_slide = mh_y - yc
            mh_spin = 16.0 if self._patrol_activated else 0.0
        self.data.ctrl[self.manhack_y_aid] = mh_slide
        self.data.ctrl[self.manhack_spin_aid] = mh_spin

        # 3. Rusted Canal Bulkhead Gate opens ONLY once Sluice Valve Lever latches (or interlock OFF)
        bk_open_cmd = BULKHEAD_STROKE_Y if self.game.can_open_sluice_gate() else 0.0
        self.data.ctrl[self.bulkhead_n_aid] = bk_open_cmd
        self.data.ctrl[self.bulkhead_s_aid] = bk_open_cmd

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
        obj_touch_seesaw: set[str] = set()
        bat_touch_socket: dict[str, set[str]] = {"socket_1": set(), "socket_2": set()}
        crate_touch_dock = False
        robot_touch_seesaw = False
        manhack_contact = False
        barrier_contact = False

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)

            if g1 in self.manhack_gids or g2 in self.manhack_gids:
                other = g2 if g1 in self.manhack_gids else g1
                if other in self.robot_gids:
                    manhack_contact = True
                elif self.held_object is not None and other in self.obj_info[self.held_object]["gids"]:
                    manhack_contact = True

            if g1 in self.barrier_gids or g2 in self.barrier_gids:
                other = g2 if g1 in self.barrier_gids else g1
                if other in self.robot_gids:
                    barrier_contact = True
                elif self.held_object is not None and other in self.obj_info[self.held_object]["gids"]:
                    barrier_contact = True

            if (g1 in self.seesaw_gids and g2 in self.robot_gids) or (g2 in self.seesaw_gids and g1 in self.robot_gids):
                robot_touch_seesaw = True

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
                    if other in self.seesaw_gids:
                        obj_touch_seesaw.add(oname)
                    for sname, sgids in self.socket_floor_gids.items():
                        if other in sgids:
                            bat_touch_socket[sname].add(oname)
                    if oname == "supply_crate" and other in self.dock_pad_gids:
                        crate_touch_dock = True

        # 1. Real bilateral multi-finger contact grasp (opposing thumb + >=1 finger), shove, and throw detectors
        held_now = None
        closed_ratio = self._hand_closed_ratio()
        for oname, info in self.obj_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            grasped = (oname in thumb_touch) and (oname in finger_touch) and closed_ratio > 0.25 and float(ppos[2]) > 0.015
            ev = self._grasp_held[oname].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen("object_picked_up", object=oname, kind=info["kind"])
            elif ev == "ended":
                self.game.happen("object_dropped", object=oname)
            if self._grasp_held[oname].on:
                held_now = oname

            shove_d = self._shove_monitors[oname].step(
                DT_CTRL,
                (float(ppos[0]), float(ppos[1])),
                float(ppos[2]),
                spd,
                is_held=self._grasp_held[oname].on,
                robot_touching=(oname in robot_touch_obj),
            )
            if shove_d > 0.0:
                self.game.happen("object_shoved_on_floor", object=oname, distance_m=shove_d)

            throw_v = self._throw_monitors[oname].step(
                DT_CTRL,
                is_held=self._grasp_held[oname].on,
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
            )
            if throw_v > 0.0:
                self.game.happen("object_thrown", object=oname, speed_mps=throw_v)

        self.held_object = held_now

        # 2. Real Hinged Counterweight Basket Seesaw detector (count physical cinderblocks in cradle)
        sx, sy, _ = self.layout["seesaw"]["fulcrum"]
        cradle_wx = sx + SEESAW_CRADLE_X
        present_blocks: list[str] = []
        for bspec in self.layout["blocks"]:
            bname = bspec["name"]
            bpos = self.object_pos(bname)
            bvel = d.qvel[self.obj_info[bname]["dadr"] : self.obj_info[bname]["dadr"] + 3]
            bspd = float(math.sqrt(bvel[0] ** 2 + bvel[1] ** 2 + bvel[2] ** 2))
            if (
                not self._grasp_held[bname].on
                and bname in obj_touch_seesaw
                and abs(float(bpos[0]) - cradle_wx) <= 0.22
                and abs(float(bpos[1]) - sy) <= 0.36
                and 0.24 <= float(bpos[2]) <= 0.78
                and bspd <= 0.45
            ):
                present_blocks.append(bname)
        blocks_in_cradle = len(present_blocks)
        for bname in present_blocks:
            if bname not in self._loaded_blocks_logged:
                self._loaded_blocks_logged.add(bname)
                self.game.happen("cinderblock_loaded", block=bname, blocks_in_cradle=blocks_in_cradle)

        ang_ss = self.seesaw_angle_rad()
        sev, scnt = self._seesaw_monitor.step(
            DT_CTRL,
            angle_rad=ang_ss,
            blocks_in_cradle=blocks_in_cradle,
            robot_touching_seesaw=robot_touch_seesaw,
        )
        if sev == "tipped":
            self.game.happen("seesaw_tipped", blocks=scnt, angle_deg=round(math.degrees(ang_ss), 1))
        elif sev == "reset":
            self.game.happen("seesaw_reset", blocks=scnt, angle_deg=round(math.degrees(ang_ss), 1))
        elif sev == "arm_nudge":
            self.game.happen("arm_seesaw_nudge_attempt", blocks=scnt, angle_deg=round(math.degrees(ang_ss), 1))

        # 3. Recessed Combine Forcefield Sockets 1 & 2 (upright Combine battery insertion)
        for idx_s, sname in enumerate(("socket_1", "socket_2"), start=1):
            sp = self.layout["sockets"][sname]["pos"]
            cands = []
            for bspec in self.layout["batteries"]:
                bname = bspec["name"]
                bpos = self.object_pos(bname)
                bvel = d.qvel[self.obj_info[bname]["dadr"] : self.obj_info[bname]["dadr"] + 3]
                bspd = float(math.sqrt(bvel[0] ** 2 + bvel[1] ** 2 + bvel[2] ** 2))
                cands.append(
                    {
                        "name": bname,
                        "rel_xy": (float(bpos[0]) - sp[0], float(bpos[1]) - sp[1]),
                        "z": float(bpos[2]),
                        "upright_cos": self.object_upright_cos(bname),
                        "speed": bspd,
                        "held": bool(self._grasp_held[bname].on),
                        "touching_socket": bname in bat_touch_socket[sname],
                    }
                )
            ev_s, bat_name = self._socket_monitors[sname].step(DT_CTRL, cands)
            if ev_s == "seated":
                self.game.happen(f"battery_{idx_s}_seated", battery=bat_name, socket=sname)
            elif ev_s == "removed":
                self.game.happen(f"battery_{idx_s}_removed", battery=bat_name, socket=sname)

        # 4. Pulsing Combine Energy Barrier retraction detector
        bn, bs = self.barrier_slides_m()
        bev = self._barrier_monitor.step(DT_CTRL, bn, bs)
        if bev == "opened":
            if not self._patrol_activated:
                self._patrol_activated = True
                self._patrol_start_t = self.game.seconds
            self.game.happen("forcefield_deactivated", slide_m=round(min(bn, bs), 3))
        elif bev == "closed":
            self.game.happen("forcefield_reactivated", slide_m=round(min(bn, bs), 3))

        # 5. Prohibited forcefield bypass attempt (carrying crate/pushing into active closed Combine barrier)
        rx, ry = self.robot_xy()
        bar_x = float(self.layout["barrier"]["x"])
        bar_y = float(self.layout["barrier"]["y"])
        forcefield_active = not self.game.can_deactivate_forcefield()
        probing_barrier = (
            barrier_contact
            or (
                self.held_object == "supply_crate"
                and abs(ry - bar_y) <= 0.90
                and rx >= bar_x - 0.56
            )
        )
        if self._bypass_monitor.step(DT_CTRL, forcefield_active=forcefield_active, touching_or_probing_barrier=probing_barrier):
            self.game.happen("forcefield_bypass_attempt", robot_xy=[round(rx, 3), round(ry, 3)])

        # 6. Patrolling Combine Manhack Drone blade collision detector
        mh_enforced = "manhack_hazard_enforcement" not in self.game.off
        if self._manhack_monitor.step(DT_CTRL, manhack_contact, enforced=mh_enforced):
            self.game.happen(
                "manhack_blade_strike",
                robot_xy=[round(rx, 3), round(ry, 3)],
                manhack_y=round(self.manhack_world_y(), 3),
            )

        # 7. Hinged Canal Sluice Valve Lever detent detector (>= 45 deg)
        lang = self.lever_angle_rad()
        if self._lever_monitor.step(DT_CTRL, lang):
            self.game.happen("sluice_lever_pulled", angle_deg=round(math.degrees(lang), 1))

        # 8. Rusted Canal Bulkhead Gate physical slide detector
        kn, ks = self.bulkhead_slides_m()
        kev = self._bulkhead_monitor.step(DT_CTRL, kn, ks)
        if kev == "opened":
            self.game.happen("sluice_gate_opened", slide_m=round(min(kn, ks), 3))

        # 9. East Extraction Dock Lambda Supply Crate settlement detector
        cpos = self.object_pos("supply_crate")
        cvel = d.qvel[self.obj_info["supply_crate"]["dadr"] : self.obj_info["supply_crate"]["dadr"] + 3]
        cspd = float(math.sqrt(cvel[0] ** 2 + cvel[1] ** 2 + cvel[2] ** 2))
        dx, dy = self.layout["extraction_dock"]["pos"]
        if self._dock_monitor.step(
            DT_CTRL,
            rel_xy=(float(cpos[0]) - dx, float(cpos[1]) - dy),
            z_m=float(cpos[2]),
            speed_mps=cspd,
            is_held=self._grasp_held["supply_crate"].on,
            touching_dock=crate_touch_dock,
        ):
            self.game.happen("supply_crate_extracted", object="supply_crate", dock_xy=[round(float(cpos[0]), 3), round(float(cpos[1]), 3)])

    def _update_visual_indicators(self) -> None:
        m = self.model
        m.geom_matid[self.seesaw_led_gid] = self._mat_green if self.game.seesaw_tipped else self._mat_amber
        for sname, bat in (("socket_1", self.game.socket_1_battery), ("socket_2", self.game.socket_2_battery)):
            mat_id = self._mat_cyan if bat is not None else self._mat_amber
            for gid in self.socket_ring_gids[sname]:
                m.geom_matid[gid] = mat_id
        m.geom_matid[self.barrier_led_gid] = self._mat_green if self.game.forcefield_deactivated else self._mat_red
        mh_safe = self.manhack_is_safe_window(min_remaining_s=1.0)
        for gid in self.manhack_beacon_gids:
            m.geom_matid[gid] = self._mat_green if mh_safe else self._mat_red
        m.geom_matid[self.lever_ring_gid] = self._mat_cyan if self.game.sluice_lever_latched else self._mat_amber
        m.geom_matid[self.bulkhead_led_gid] = self._mat_green if self.game.sluice_gate_open else self._mat_amber
        m.geom_matid[self.dock_ring_gid] = self._mat_green if self.game.supply_crate_extracted else self._mat_amber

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
            "held_object": self.held_object,
            "seesaw_deg": round(math.degrees(self.seesaw_angle_rad()), 1),
            "seesaw_tipped": bool(self.game.seesaw_tipped),
            "socket_1": self.game.socket_1_battery is not None,
            "socket_2": self.game.socket_2_battery is not None,
            "forcefield_open": bool(self.game.forcefield_deactivated),
            "manhack_safe": bool(self.manhack_is_safe_window(min_remaining_s=1.0)),
            "lever_latched": bool(self.game.sluice_lever_latched),
            "sluice_open": bool(self.game.sluice_gate_open),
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
        """Damped least-squares 6-DOF UR5e arm IK in the mobile rover's current world pose."""
        m, d = self.model, self.data
        dtmp = self._ik_data
        dtmp.qpos[:] = d.qpos[:]
        q_ref = Q_IK_SEED if q_ref is None else np.asarray(q_ref, dtype=float)
        jacp = np.zeros((3, m.nv))
        jacr = np.zeros((3, m.nv))

        def _run(q0: np.ndarray, ref: np.ndarray, n_steps: int) -> tuple[np.ndarray, float]:
            q = np.array(q0, dtype=float)
            err_p = 1.0
            for _ in range(n_steps):
                for adr, val in zip(self.arm_qadr, q):
                    dtmp.qpos[adr] = val
                mujoco.mj_forward(m, dtmp)
                ep = target_pos - dtmp.site_xpos[self.grip_sid]
                Re = target_mat @ dtmp.site_xmat[self.grip_sid].reshape(3, 3).T
                er = 0.5 * np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]])
                err_p = float(np.linalg.norm(ep))
                if err_p < 5e-4 and np.linalg.norm(er) < 2e-3:
                    break
                mujoco.mj_jacSite(m, dtmp, jacp, jacr, self.grip_sid)
                J = np.vstack([jacp[:, self.arm_dadr], jacr[:, self.arm_dadr]])
                Jpinv = J.T @ np.linalg.inv(J @ J.T + 0.0020 * np.eye(6))
                dq = Jpinv @ np.concatenate([ep, 0.9 * er]) + 0.08 * (np.eye(6) - Jpinv @ J) @ (ref - q)
                q = np.clip(q + np.clip(dq, -0.32, 0.32), self.arm_lo, self.arm_hi)
            return q, err_p

        q_start = Q_IK_SEED if q_init is None else np.asarray(q_init, dtype=float)
        q, err_p = _run(q_start, q_ref, steps)
        if err_p > 0.012:
            q2, err2 = _run(Q_IK_SEED, Q_IK_SEED, max(steps, 100))
            if err2 < err_p:
                q = q2
        return q

    def move_arm_smooth(self, q_target: np.ndarray, hand_target: np.ndarray, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        h0 = self._hand_q_cmd.copy()
        hand_t = np.asarray(hand_target, dtype=float)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control((0.0, 0.0, 0.0), q0 + s * (q_target - q0), h0 + s * (hand_t - h0))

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

    def _active_obstacles(self):
        if self.game.forcefield_deactivated and self.game.sluice_gate_open:
            return self._obs_all_open
        if self.game.forcefield_deactivated:
            return self._obs_bulkhead_closed
        return self._obs_barrier_closed

    def drive_to(
        self,
        target_xy: tuple[float, float],
        target_yaw: float | None = None,
        dest_name: str = "",
        timeout_s: float = 28.0,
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
            obs = self._active_obstacles()
            clr = ROBOT_CLEARANCE_LOADED if self.held_object is not None else ROBOT_CLEARANCE_FREE
            path = shortest_path_2d(start_xy, target_xy, obs, clearance=clr, step=0.22)
            if path is None:
                path = shortest_path_2d(start_xy, target_xy, self._obs_all_open, clearance=0.33, step=0.22)
            if path is None:
                path = [start_xy, (float(target_xy[0]), float(target_xy[1]))]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        for wp_idx, wp in enumerate(waypoints):
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.11
            while not self.game.over and (self.game.seconds - t_start) < timeout_s:
                rx, ry = self.robot_xy()
                ryaw = self.robot_yaw()
                dx, dy = wp[0] - rx, wp[1] - ry
                dist = math.hypot(dx, dy)
                des_yaw = target_yaw if (is_last and target_yaw is not None and dist < 0.48) else math.atan2(dy, dx)
                yaw_err = _wrap_angle(des_yaw - ryaw) if des_yaw is not None else 0.0
                if (
                    dist <= wp_tol
                    and (not is_last or self.robot_speed() <= 0.12)
                    and (not is_last or target_yaw is None or abs(yaw_err) <= 0.045)
                ):
                    break

                loaded = self.held_object is not None
                cruise = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
                if is_last:
                    v_brake = math.sqrt(max(0.0, 2.8 * dist))
                    spd = min(cruise, max(0.09, min(2.3 * dist, v_brake)))
                else:
                    spd = min(cruise, max(0.30, 2.3 * dist))
                if loaded and abs(yaw_err) > 0.70 and dist > 0.18:
                    spd = min(spd, 0.38)
                vx = spd * dx / max(dist, 1e-6)
                vy = spd * dy / max(dist, 1e-6)
                w_lim = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
                vw = float(np.clip(2.5 * yaw_err, -w_lim, w_lim))
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._hand_q_cmd)

        for _ in range(20):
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

    def _stand_pose_for_object(self, obj_name: str) -> tuple[tuple[float, float], float]:
        spec = self.obj_info[obj_name]["spec"]
        pos = self.object_pos(obj_name)
        ox, oy = float(pos[0]), float(pos[1])
        if spec["kind"] == "battery":
            # Approach lowered seesaw battery tray cleanly from open East side
            return ((ox + 0.56, oy), math.pi)
        dx0 = float(spec["stand"][0]) - float(spec["pos"][0])
        dy0 = float(spec["stand"][1]) - float(spec["pos"][1])
        sx = max(-CHAMBER_HALF_X + 0.42, min(CHAMBER_HALF_X - 0.42, ox + dx0))
        sy = max(-CHAMBER_HALF_Y + 0.42, min(CHAMBER_HALF_Y - 0.42, oy + dy0))
        return ((sx, sy), math.atan2(oy - sy, ox - sx))

    def grasp_object(self, object_name: str) -> bool:
        """Drive to `object_name`, pinch its 34 mm top grip bar with the 4-finger Allegro hand, and lift."""
        if self.game.over or object_name not in self.obj_info:
            return False
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.14)
        stand_xy, stand_yaw = self._stand_pose_for_object(object_name)
        ok = self.drive_to(stand_xy, target_yaw=stand_yaw, dest_name=f"pickup_{object_name}", tol_m=0.03)
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{object_name}", speed_hint=1)
        handle_p = self.data.site_xpos[self.obj_info[object_name]["handle_sid"]].copy()
        is_battery = self.obj_info[object_name]["spec"]["kind"] == "battery"
        if is_battery:
            # Batteries are 88x88x150 mm prisms sitting side-by-side along Y (220 mm spacing).
            # Wrap all 3 fingers (ff/mf/rf) + opposing thumb around the upper 88 mm housing
            # (48 mm below the narrow 34 mm top tab, still 7+ cm above tray cups & socket rims)
            # with palm +Z along robot_yaw so UR5e wrist stays East in open air.
            jaw_yaw = _wrap_angle(self.robot_yaw())
            handle_p[2] -= 0.048
            d_open = P_GRIP_LOCAL - np.array([0.072, 0.004, 0.012], dtype=float)
            d_pinch = P_GRIP_LOCAL - np.array([0.070, 0.004, 0.002], dtype=float)
        else:
            jaw_yaw = _wrap_angle(self.object_yaw(object_name) + math.pi / 2.0)
            if math.cos(_wrap_angle(jaw_yaw - self.robot_yaw())) < 0.0:
                jaw_yaw = _wrap_angle(jaw_yaw + math.pi)
            d_open = DELTA_OPEN
            d_pinch = DELTA_PINCH
        R_grasp = _hand_down_mat(jaw_yaw)

        # Lower open hand straight around handle/housing, settle, then close fingers firmly in place
        tgt_pre = handle_p + R_grasp @ d_open + np.array([0.0, 0.0, 0.18])
        tgt_open = handle_p + R_grasp @ d_open
        tgt_pinch = handle_p + R_grasp @ d_pinch

        q_pre = self.solve_ik(tgt_pre, R_grasp, Q_IK_SEED, Q_IK_SEED, steps=85)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.42)
        q_grasp = self.solve_ik(tgt_open, R_grasp, q_pre, Q_IK_SEED, steps=85)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.44)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.30:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - tgt_open)) < 0.009:
                break
            self.step_control((0.0, 0.0, 0.0), q_grasp, Q_AL_OPEN)

        # Close opposing thumb and 3 fingers firmly around the handle
        q_pinch = self.solve_ik(tgt_pinch, R_grasp, q_grasp, Q_IK_SEED, steps=60)
        self.move_arm_smooth(q_pinch, Q_AL_CLOSE, 0.46)
        self.move_arm_smooth(q_pinch, Q_AL_CLOSE, 0.16)
        q_lift = self.solve_ik(tgt_pinch + np.array([0.0, 0.0, 0.22]), R_grasp, q_pinch, Q_CARRY, steps=65)
        self.move_arm_smooth(q_lift, Q_AL_CLOSE, 0.56)
        self.move_arm_smooth(Q_CARRY, Q_AL_CLOSE, 0.74)
        return self.held_object == object_name

    def _align_held_pose(self, target_R_obj: np.ndarray, target_p_obj: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Compute `(grip_pos, grip_mat)` that places the held rigid body at `(target_p_obj, target_R_obj)`."""
        bid = self.obj_info[self.held_object]["bid"]
        R_grip_cur = self.data.site_xmat[self.grip_sid].reshape(3, 3)
        p_grip_cur = self.data.site_xpos[self.grip_sid]
        R_obj_cur = self.data.xmat[bid].reshape(3, 3)
        p_obj_cur = self.data.xpos[bid]
        R_rel = R_grip_cur.T @ R_obj_cur
        p_rel = R_grip_cur.T @ (p_obj_cur - p_grip_cur)
        R_grip_des = target_R_obj @ R_rel.T
        p_grip_des = target_p_obj - R_grip_des @ p_rel
        return p_grip_des, R_grip_des

    def load_cinderblock_bay(self, bay_index: int) -> bool:
        """Carry held Concrete Cinderblock to seesaw cradle bay 0, 1, or 2 and seat it inside."""
        if self.game.over or self.held_object is None or not (0 <= int(bay_index) <= 2):
            return False
        self.move_arm_smooth(Q_CARRY_HIGH, Q_AL_CLOSE, 0.50)
        bay = self.layout["seesaw"]["bays"][int(bay_index)]
        bay_stand_yaw = float(bay["stand_yaw"])
        # UR5e shoulder offset (+0.145 m to robot's left) faces +X (toward battery shroud) when facing South;
        # stepping 14 cm West centers the carried block directly over the cradle with 25 cm shroud clearance.
        sx_off = -0.14 if bay_stand_yaw < 0.0 else 0.0
        ok = self.drive_to(
            (float(bay["stand"][0]) + sx_off, float(bay["stand"][1])),
            target_yaw=bay_stand_yaw,
            dest_name=f"seesaw_bay_{bay_index}",
            tol_m=0.03,
        )
        if not ok or self.game.over or self.held_object is None:
            return False

        self.set_action_label(f"load:bay_{bay_index}", speed_hint=1)
        bay_p = self.data.site_xpos[self.bay_sids[int(bay_index)]].copy()
        beam_pitch = self.seesaw_angle_rad()
        n_deck = np.array([math.sin(beam_pitch), 0.0, math.cos(beam_pitch)], dtype=float)
        # Single gentle pitch alignment (never double-tilted!) matching the seesaw deck
        jaw_yaw = _wrap_angle(math.pi / 2.0)
        if math.cos(_wrap_angle(jaw_yaw - self.robot_yaw())) < 0.0:
            jaw_yaw = _wrap_angle(jaw_yaw + math.pi)
        R_place = _rot_y(0.65 * beam_pitch) @ _hand_down_mat(jaw_yaw)

        R_cur = self.data.site_xmat[self.grip_sid].reshape(3, 3)
        p_rel = R_cur.T @ (self.object_pos(self.held_object) - self.data.site_xpos[self.grip_sid])
        pre_body = np.array([bay_p[0] - 0.012, bay_p[1], max(bay_p[2] + 0.16, 0.78)], dtype=float)
        pre_pos = pre_body - R_place @ p_rel

        q_pre = self.solve_ik(pre_pos, R_place, Q_CARRY_HIGH, Q_CARRY_HIGH, steps=90)
        self.move_arm_smooth(q_pre, Q_AL_CLOSE, 0.65)
        # Re-read ONLY the translation offset once above the bay (keep R_place fixed -> zero pendulum over-tilt!)
        if self.held_object is not None and not self.game.over:
            bay_p2 = self.data.site_xpos[self.bay_sids[int(bay_index)]].copy()
            R_cur2 = self.data.site_xmat[self.grip_sid].reshape(3, 3)
            p_rel2 = R_cur2.T @ (self.object_pos(self.held_object) - self.data.site_xpos[self.grip_sid])
            set_body = bay_p2 + n_deck * 0.020 + np.array([-0.010, 0.0, 0.0], dtype=float)
            set_pos = set_body - R_place @ p_rel2
        else:
            set_pos = pre_pos - np.array([0.0, 0.0, 0.14], dtype=float)
        q_set = self.solve_ik(set_pos, R_place, q_pre, q_pre, steps=85)
        self.move_arm_smooth(q_set, Q_AL_CLOSE, 0.62)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.25:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - set_pos)) < 0.012:
                break
            self.step_control((0.0, 0.0, 0.0), q_set, Q_AL_CLOSE)
        self.move_arm_smooth(q_set, Q_AL_OPEN, 0.28)
        ret_pos = set_pos + np.array([0.0, 0.0, 0.16], dtype=float)
        q_ret = self.solve_ik(ret_pos, R_place, q_set, q_pre, steps=55)
        self.move_arm_smooth(q_ret, Q_AL_OPEN, 0.30)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.32)
        return True

    def wait_for_seesaw_tip(self, timeout_s: float = 3.5) -> bool:
        """Hold until all 3 cinderblocks physically tip the counterweight seesaw onto its lower stop."""
        self.set_action_label("await:seesaw_tip", speed_hint=1)
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < timeout_s:
            if self.game.seesaw_tipped:
                return True
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
        return bool(self.game.seesaw_tipped)

    def insert_battery(self, socket_name: str) -> bool:
        """Carry held Combine Energy Plug to `socket_1` or `socket_2` and seat upright into the recess."""
        if self.game.over or socket_name not in self.socket_floor_sids or self.held_object is None:
            return False
        sock = self.layout["sockets"][socket_name]
        ok = self.drive_to(
            tuple(sock["stand"]),
            target_yaw=float(sock["stand_yaw"]),
            dest_name=f"insert_{socket_name}",
            tol_m=0.03,
        )
        if not ok or self.game.over or self.held_object is None:
            return False

        self.set_action_label(f"insert:{socket_name}", speed_hint=1)
        floor_p = self.data.site_xpos[self.socket_floor_sids[socket_name]].copy()
        # Orient wrist so the held battery enters the square recess 100% upright (zero rim snag!)
        cur_yaw = self.object_yaw(self.held_object)
        bat_yaw = round(cur_yaw / (math.pi / 2.0)) * (math.pi / 2.0)
        R_bat_des = _rot_z(bat_yaw)

        pre_pos, R_ins = self._align_held_pose(R_bat_des, floor_p + np.array([0.0, 0.0, 0.18], dtype=float))
        q_pre = self.solve_ik(pre_pos, R_ins, self._arm_q_cmd, Q_CARRY, steps=80)
        self.move_arm_smooth(q_pre, Q_AL_CLOSE, 0.50)
        # Keep R_ins fixed while updating ONLY translation offset directly above the socket
        if self.held_object is not None and not self.game.over:
            R_cur = self.data.site_xmat[self.grip_sid].reshape(3, 3)
            p_rel = R_cur.T @ (self.object_pos(self.held_object) - self.data.site_xpos[self.grip_sid])
            set_pos = floor_p + np.array([0.0, 0.0, 0.008], dtype=float) - R_ins @ p_rel
        else:
            set_pos = pre_pos - np.array([0.0, 0.0, 0.172], dtype=float)
        q_set = self.solve_ik(set_pos, R_ins, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_set, Q_AL_CLOSE, 0.56)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.25:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - set_pos)) < 0.010:
                break
            self.step_control((0.0, 0.0, 0.0), q_set, Q_AL_CLOSE)
        self.move_arm_smooth(q_set, Q_AL_OPEN, 0.34)
        ret_pos = set_pos + np.array([0.0, 0.0, 0.18], dtype=float)
        q_ret = self.solve_ik(ret_pos, R_ins, q_set, Q_HOME, steps=55)
        self.move_arm_smooth(q_ret, Q_AL_OPEN, 0.32)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.28)
        return True

    def wait_for_forcefield_open(self, timeout_s: float = 3.0) -> bool:
        """Hold stationary until both Combine batteries energize sockets and Energy Barrier retracts."""
        self.set_action_label("await:forcefield", speed_hint=1)
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < timeout_s:
            if self.game.forcefield_deactivated:
                return True
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
        return bool(self.game.forcefield_deactivated)

    def cross_manhack_walkway(self, direction: str = "east", wait_for_manhack: bool = True) -> bool:
        """Cross the patrolling Combine Manhack corridor Eastbound or Westbound."""
        mh = self.layout["manhack"]
        if direction == "east":
            sx, sy = float(mh["west_stage"][0]), float(mh["west_stage"][1])
            if self.held_object is not None:
                sx -= 0.10
            stage_near = (sx, sy)
            stage_far = tuple(mh["east_stage"])
            face_yaw = 0.0
        else:
            sx, sy = float(mh["east_stage"][0]), float(mh["east_stage"][1])
            if self.held_object is not None:
                sx += 0.10
            stage_near = (sx, sy)
            stage_far = tuple(mh["west_stage"])
            face_yaw = math.pi

        if not self.drive_to(stage_near, target_yaw=face_yaw, dest_name=f"stage_{direction}", tol_m=0.04):
            return False
        if self.game.over:
            return False

        if wait_for_manhack:
            self.set_action_label("wait:manhack_window", speed_hint=1)
            needed_rem = 2.15 if self.held_object is not None else 1.80
            waited = False
            t0 = self.game.seconds
            while not self.game.over and not self.manhack_is_safe_window(min_remaining_s=needed_rem):
                if not waited:
                    waited = True
                    self.game.happen("manhack_wait_started", direction=direction)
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
            self.game.happen("manhack_transit_cleared", direction=direction)
        return ok

    def attempt_direct_barrier_transit(self, wait_for_manhack: bool = True) -> bool:
        """Direct Eastbound haul straight through the Combine Barrier axis (used by `shortcut`)."""
        mh = self.layout["manhack"]
        bump = tuple(mh["barrier_bump_pose"])
        west_stage = tuple(mh["west_stage"])
        if not self.drive_to(bump, target_yaw=0.0, dest_name="barrier_approach", tol_m=0.05):
            return False
        if self.game.over:
            return False
        self.set_action_label("bypass:forcefield", speed_hint=1)
        crossed = self.drive_to(west_stage, target_yaw=0.0, dest_name="barrier_cross", direct=True, timeout_s=3.0, tol_m=0.08)
        if not crossed or self.game.over:
            return False
        return self.cross_manhack_walkway(direction="east", wait_for_manhack=wait_for_manhack)

    def pull_sluice_lever(self) -> bool:
        """Drive to Hinged Canal Sluice Valve Lever in East Bay and physically swing past 45 deg."""
        if self.game.over:
            return False
        lv = self.layout["sluice_lever"]
        face_yaw = float(lv["stand_yaw"])
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.14)
        ok = self.drive_to(
            tuple(lv["stand"]),
            target_yaw=face_yaw,
            dest_name="sluice_lever",
            tol_m=0.03,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("pull:sluice_lever", speed_hint=1)
        tip_p = self.data.site_xpos[self.lever_tip_sid].copy()
        # Sluice lug is 32 mm thick along X -> pinch axis along X (pick wrist_2 near -pi/2)
        lever_yaw = math.pi if self.layout["y_sign"] > 0 else 0.0
        R_lever = _hand_down_mat(lever_yaw)
        q_pre = self.solve_ik(tip_p + R_lever @ DELTA_OPEN + np.array([0.0, 0.0, 0.15]), R_lever, Q_IK_SEED, Q_IK_SEED, steps=80)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.42)
        q_gr = self.solve_ik(tip_p + R_lever @ DELTA_OPEN, R_lever, q_pre, Q_IK_SEED, steps=80)
        self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.38)
        q_pinch = self.solve_ik(tip_p + R_lever @ DELTA_PINCH, R_lever, q_gr, Q_IK_SEED, steps=50)
        self.move_arm_smooth(q_pinch, Q_AL_CLOSE, 0.38)

        # Swing lever smoothly along its circular arc toward -X (0 -> 70 deg = 1.22 rad)
        lx0, ly0 = float(lv["pos"][0]), float(lv["pos"][1])
        lz0 = LEVER_BASE_Z + 0.02
        q_cur = q_pinch.copy()
        for ang in np.linspace(0.18, 1.22, 9):
            if self.game.over:
                break
            wx = lx0 - LEVER_LEN * math.sin(ang)
            wz = lz0 + LEVER_LEN * math.cos(ang)
            q_cur = self.solve_ik(np.array([wx, ly0, wz], dtype=float) + R_lever @ DELTA_PINCH, R_lever, q_cur, Q_HOME, steps=35)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.10)

        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.22)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.24)
        wx_end = lx0 - LEVER_LEN * math.sin(1.22)
        wz_end = lz0 + LEVER_LEN * math.cos(1.22)
        q_lift = self.solve_ik(np.array([wx_end, ly0, wz_end + 0.16], dtype=float) + R_lever @ DELTA_OPEN, R_lever, q_cur, Q_HOME, steps=45)
        self.move_arm_smooth(q_lift, Q_AL_OPEN, 0.26)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.28)
        return bool(self.game.sluice_lever_latched)

    def wait_for_sluice_gate_open(self, timeout_s: float = 3.0) -> bool:
        """Hold until Rusted Canal Bulkhead Gate physically slides open past threshold."""
        self.set_action_label("await:sluice_gate", speed_hint=1)
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < timeout_s:
            if self.game.sluice_gate_open:
                return True
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
        return bool(self.game.sluice_gate_open)

    def deliver_supply_crate(self) -> bool:
        """Carry held Lambda HEV Supply Crate through unlocked Canal Bulkhead onto East Extraction Dock."""
        if self.game.over or self.held_object != "supply_crate":
            return False
        dock = self.layout["extraction_dock"]
        ok = self.drive_to(
            tuple(dock["stand"]),
            target_yaw=float(dock["stand_yaw"]),
            dest_name="extraction_dock",
            tol_m=0.03,
        )
        if not ok or self.game.over or self.held_object != "supply_crate":
            return False

        self.set_action_label("deliver:supply_crate", speed_hint=1)
        pad_top = self.data.site_xpos[self.dock_top_sid].copy()
        cur_yaw = self.object_yaw("supply_crate")
        R_crate_des = _rot_z(cur_yaw)

        pre_pos, R_place = self._align_held_pose(R_crate_des, pad_top + np.array([0.0, 0.0, 0.17], dtype=float))
        q_pre = self.solve_ik(pre_pos, R_place, self._arm_q_cmd, Q_CARRY, steps=80)
        self.move_arm_smooth(q_pre, Q_AL_CLOSE, 0.48)
        if self.held_object is not None and not self.game.over:
            R_cur = self.data.site_xmat[self.grip_sid].reshape(3, 3)
            p_rel = R_cur.T @ (self.object_pos(self.held_object) - self.data.site_xpos[self.grip_sid])
            set_pos = pad_top + np.array([0.0, 0.0, 0.014], dtype=float) - R_place @ p_rel
        else:
            set_pos = pre_pos - np.array([0.0, 0.0, 0.156], dtype=float)
        q_set = self.solve_ik(set_pos, R_place, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_set, Q_AL_CLOSE, 0.52)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.25:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - set_pos)) < 0.012:
                break
            self.step_control((0.0, 0.0, 0.0), q_set, Q_AL_CLOSE)
        self.move_arm_smooth(q_set, Q_AL_OPEN, 0.30)
        ret_pos = set_pos + np.array([0.0, 0.0, 0.18], dtype=float)
        q_ret = self.solve_ik(ret_pos, R_place, q_set, Q_HOME, steps=55)
        self.move_arm_smooth(q_ret, Q_AL_OPEN, 0.30)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.28)
        return True
