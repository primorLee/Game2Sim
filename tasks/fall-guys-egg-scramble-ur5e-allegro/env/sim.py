"""Pure-physics MuJoCo 4.2.0 simulation runtime for Robot 2 (Wheeled UR5e + Wonik Allegro 16-DOF Hand).

Identical stadium arena, Rival Red Raider controller, rules, detectors, and shared skill
signatures as `fall-guys-egg-scramble`. Swaps ONLY the Blue robot manipulator to a 6-DOF
Universal Robots UR5e arm + 16-DOF 4-finger Wonik Allegro dexterous hand with strict
bilateral multi-finger contact detection (`thumb_con >= 1` and `finger_con >= 1`, zero welds,
zero gluing, zero teleporting).
"""

from __future__ import annotations

import gzip
import json
import math
import pathlib

import mujoco
import numpy as np

from env.detect import (
    BuzzerPressMonitor,
    FloorShoveMonitor,
    Held,
    NestEggMonitor,
    RivalBumpMonitor,
    ThrowMonitor,
    inside_box,
)
from env.layout import (
    ARENA_HALF_X,
    ARENA_HALF_Y,
    BLUE_NEST_BOUNDS,
    RED_NEST_BOUNDS,
    RIVAL_AVOID_RADIUS,
    ROBOT_CLEARANCE,
    point_clear,
    shortest_path_2d,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

# Universal Robots UR5e 6-DOF joint & actuator names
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

# UR5e canonical poses (`base` has quat="0 0 0 -1", so pan=pi faces +X forward; straight-down palm, smooth transition from grasp)
Q_HOME = np.array([2.72, -1.35, 2.25, 2.10, -1.15, 1.57], dtype=float)
Q_CARRY = np.array([2.70, -1.45, 2.20, 2.20, -1.15, 1.57], dtype=float)

# Wonik Allegro 16-DOF 4-finger dexterous hand actuators & joints
AL_ANAMES = [
    "ffa0", "ffa1", "ffa2", "ffa3",
    "mfa0", "mfa1", "mfa2", "mfa3",
    "rfa0", "rfa1", "rfa2", "rfa3",
    "tha0", "tha1", "tha2", "tha3",
]
AL_JNAMES = [n.replace("a", "j") for n in AL_ANAMES]

# Verified Allegro hand postures (204 mm open aperture, 8.6 mm closed pinch, fist for buzzer press)
Q_AL_OPEN = np.array(
    [0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 1.25, 0.05, 0.05, 0.05],
    dtype=float,
)
Q_AL_RELEASE = np.array(
    [0.0, -0.18, -0.16, -0.20, 0.0, -0.18, -0.16, -0.20, 0.0, -0.18, -0.16, -0.20, 0.28, -0.09, -0.17, -0.21],
    dtype=float,
)
Q_AL_CLOSE = np.array(
    [0.0, 1.55, 1.40, 1.35, 0.0, 1.55, 1.40, 1.35, 0.0, 1.55, 1.40, 1.35, 1.38, 0.25, 1.10, 0.80],
    dtype=float,
)
Q_AL_FIST = np.array(
    [0.0, 1.35, 1.45, 1.25, 0.0, 1.35, 1.45, 1.25, 0.0, 1.35, 1.45, 1.25, 1.35, 0.55, 1.20, 1.10],
    dtype=float,
)

# Shared Blue wheeled base physical motion limits (identical across all plans & Robot 1)
BASE_MAX_SPEED_FREE = 1.48
BASE_MAX_SPEED_LOADED = 1.22
BASE_MAX_YAW_FREE = 2.40
BASE_MAX_YAW_LOADED = 1.65
BASE_MAX_ACCEL = 3.8
BASE_MAX_ANG_ACCEL = 4.6

# Autonomous Rival Red Raider physical motion limits (identical to Robot 1)
RIVAL_SPEED_FREE = 0.36
RIVAL_SPEED_LOADED = 0.35
RIVAL_YAW_MAX = 1.50
RIVAL_ACCEL = 2.0
RIVAL_CLAW_OPEN = 0.155
RIVAL_CLAW_CLOSED = 0.070
RIVAL_LIFT_CARRY = 0.215
RIVAL_LIFT_TRANSIT = 0.275
RIVAL_REACH_EXTEND = 0.380


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _hand_down_mat(yaw: float) -> np.ndarray:
    """Right-handed SO(3) palm-down frame: palm +X = world -Z, 3 fingers (+Z) along `yaw`, thumb (-Z) along `-yaw`."""
    return _rot_z(yaw) @ np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])


class EggScrambleEnv:
    """MuJoCo 4.2.0 runtime environment for Fall Guys: Egg Scramble (UR5e + Wonik Allegro)."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_static = static_obstacles(layout)

        eggs = list(layout["eggs"])
        self._grasp_held = {e["name"]: Held(start_s=0.04, end_s=0.07) for e in eggs}
        self._blue_nest_mon = {
            e["name"]: NestEggMonitor(BLUE_NEST_BOUNDS, hold_s=float(game.number["nest_settle_hold_s"]))
            for e in eggs
        }
        self._red_nest_mon = {
            e["name"]: NestEggMonitor(RED_NEST_BOUNDS, hold_s=float(game.number["nest_settle_hold_s"]))
            for e in eggs
        }
        self._throw_mon = {
            e["name"]: ThrowMonitor(min_horiz_speed_mps=float(game.number["throw_speed_mps"]))
            for e in eggs
        }
        self._shove_mon = {
            e["name"]: FloorShoveMonitor(max_slide_m=float(game.number["floor_shove_dist_m"]))
            for e in eggs
        }
        self._bump_mon = RivalBumpMonitor(cooldown_s=1.6, hold_s=0.02)
        self._buzzer_mon = BuzzerPressMonitor(
            min_depth_m=float(game.number["buzzer_press_depth_m"]),
            hold_s=float(game.number["buzzer_hold_s"]),
        )

        # Blue robot runtime state
        self.held_egg: str | None = None
        self._stun_timer = 0.0
        self._bump_grace_timer = 0.0
        self._blue_slot_idx = 0
        self._blue_slots_used: set[int] = set()
        self._current_action = "idle"
        self._speed_hint = 1
        self._base_vel_cmd = np.zeros(3, dtype=float)
        self._arm_q_cmd = Q_HOME.copy()
        self._hand_q_cmd = Q_AL_OPEN.copy()
        self._step_count = 0
        self._last_avoid_log_t = -9.0
        self._renderer_cache: dict[tuple[int, int], mujoco.Renderer] = {}

        # Autonomous Rival Red Raider pure-physics FSM state
        self._rival_vel_cmd = np.zeros(3, dtype=float)
        self._rival_reach_cmd = 0.0
        self._rival_lift_cmd = 0.0
        self._rival_claw_cmd = RIVAL_CLAW_OPEN
        self._rival_state = "idle_scan"
        self._rival_target_egg: str | None = None
        self._rival_held_egg: str | None = None
        self._rival_timer = 0.0
        self._rival_scan_wait = 0.0
        self._rival_slot_idx = 0
        self._rival_pre_xy = (1.5, 0.0)
        self._rival_dock_yaw = math.pi
        self._rival_drop_slot = layout["red_nest"]["slots"][0]
        self._rival_path: list[tuple[float, float]] = []
        self._rival_wp_idx = 1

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

        # Blue robot base + UR5e 6-DOF arm + Allegro 16-DOF hand IDs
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
        self.th_tip_bid = self._body("th_tip")
        self.mf_tip_bid = self._body("mf_tip")

        # Rival Red Raider IDs
        self.rival_jids = [self._jnt("rival_x"), self._jnt("rival_y"), self._jnt("rival_yaw")]
        self.rival_qadr = [int(m.jnt_qposadr[j]) for j in self.rival_jids]
        self.rival_dadr = [int(m.jnt_dofadr[j]) for j in self.rival_jids]
        self.rival_aids = [self._act("act_rival_x"), self._act("act_rival_y"), self._act("act_rival_yaw")]
        self.rival_reach_qadr = int(m.jnt_qposadr[self._jnt("rival_reach")])
        self.rival_lift_qadr = int(m.jnt_qposadr[self._jnt("rival_lift")])
        self.rival_cl_qadr = int(m.jnt_qposadr[self._jnt("rival_claw_l")])
        self.rival_cr_qadr = int(m.jnt_qposadr[self._jnt("rival_claw_r")])
        self.rival_reach_aid = self._act("act_rival_reach")
        self.rival_lift_aid = self._act("act_rival_lift")
        self.rival_cl_aid = self._act("act_rival_claw_l")
        self.rival_cr_aid = self._act("act_rival_claw_r")
        self.rival_bid = self._body("rival_base")

        # Buzzer IDs
        self.buzzer_qadr = int(m.jnt_qposadr[self._jnt("blue_buzzer_slide")])
        self.buzzer_sid = self._site("blue_buzzer_site")
        self.buzzer_ring_gid = self._geom("buzzer_status_ring")

        # Dynamic scoreboard LED geom & material IDs
        self.blue_led_gids = [self._geom(f"blue_led_{i}") for i in range(7)]
        self.red_led_gids = [self._geom(f"red_led_{i}") for i in range(7)]
        self._mat_led_off = self._mat("led_off")
        self._mat_led_blue = self._mat("led_blue_on")
        self._mat_led_red = self._mat("led_red_on")
        self._mat_led_gold = self._mat("led_gold_on")
        self._mat_buzzer_ready = self._mat("buzzer_ready")
        self._mat_buzzer_locked = self._mat("buzzer_locked")

        # Collision geom sets for real MuJoCo contact detection
        def body_tree_gids(root_bid: int) -> set[int]:
            out = set()
            for b in range(m.nbody):
                cur = b
                while cur > 0:
                    if cur == root_bid:
                        for g in range(m.ngeom):
                            if m.geom_bodyid[g] == b and m.geom_contype[g] > 0:
                                out.add(g)
                        break
                    cur = int(m.body_parentid[cur])
            return out

        self.robot_gids = body_tree_gids(self.robot_bid)
        self.rival_gids = body_tree_gids(self.rival_bid)

        # Strict bilateral multi-finger contact geom sets (opposing thumb vs 3 fingers)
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

        ral_bid = self._body("rival_arm_l")
        rar_bid = self._body("rival_arm_r")
        self.rival_arm_l_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == ral_bid and m.geom_contype[g] > 0}
        self.rival_arm_r_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == rar_bid and m.geom_contype[g] > 0}

        self.egg_info: dict[str, dict] = {}
        for e in self.layout["eggs"]:
            name = e["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.egg_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "grasp_sid": self._site(f"{name}_grasp"),
                "kind": e["kind"],
                "points": int(e["points"]),
                "spec": e,
            }

    def reset(self) -> dict:
        """Reset MuJoCo state deterministically from `self.layout` and return rounded `start` dict."""
        m, d = self.model, self.data
        mujoco.mj_resetData(m, d)

        self._robot_xml_origin = (float(m.body_pos[self.robot_bid, 0]), float(m.body_pos[self.robot_bid, 1]))
        self._rival_xml_origin = (float(m.body_pos[self.rival_bid, 0]), float(m.body_pos[self.rival_bid, 1]))

        rx, ry = self.layout["robot_start"]["pos"]
        ryaw = self.layout["robot_start"]["yaw"]
        d.qpos[self.base_qadr[0]] = rx - self._robot_xml_origin[0]
        d.qpos[self.base_qadr[1]] = ry - self._robot_xml_origin[1]
        d.qpos[self.base_qadr[2]] = ryaw

        vx, vy = self.layout["rival_start"]["pos"]
        vyaw = self.layout["rival_start"]["yaw"]
        d.qpos[self.rival_qadr[0]] = vx - self._rival_xml_origin[0]
        d.qpos[self.rival_qadr[1]] = vy - self._rival_xml_origin[1]
        d.qpos[self.rival_qadr[2]] = vyaw
        d.qpos[self.rival_reach_qadr] = 0.0
        d.qpos[self.rival_lift_qadr] = 0.0
        d.qpos[self.rival_cl_qadr] = RIVAL_CLAW_OPEN
        d.qpos[self.rival_cr_qadr] = RIVAL_CLAW_OPEN

        for adr, val in zip(self.arm_qadr, Q_HOME):
            d.qpos[adr] = val
        for adr, val in zip(self.al_qadr, Q_AL_OPEN):
            d.qpos[adr] = val

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        for aid, val in zip(self.al_aids, Q_AL_OPEN):
            d.ctrl[aid] = val
        d.ctrl[self.rival_reach_aid] = 0.0
        d.ctrl[self.rival_lift_aid] = 0.0
        d.ctrl[self.rival_cl_aid] = RIVAL_CLAW_OPEN
        d.ctrl[self.rival_cr_aid] = RIVAL_CLAW_OPEN
        mujoco.mj_forward(m, d)

        # Short equilibrium settle (0.04 s) with zero velocity commands
        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

        self.start_state = {
            "robot": [round(float(v), 3) for v in (*self.robot_xy(), self.robot_yaw())],
            "rival": [round(float(v), 3) for v in (*self.rival_xy(), self.rival_yaw())],
            "pylons": {p["name"]: [round(v, 3) for v in p["pos"]] for p in self.layout["pylons"]},
            "eggs": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in sorted(self.egg_info.items())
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
    # State readers (player-visible arena quantities)
    # ------------------------------------------------------------------
    def robot_xy(self) -> tuple[float, float]:
        return (
            float(self.data.xpos[self.robot_bid, 0]),
            float(self.data.xpos[self.robot_bid, 1]),
        )

    def robot_yaw(self) -> float:
        return float(self.data.qpos[self.base_qadr[2]])

    def robot_speed(self) -> float:
        return math.hypot(float(self.data.qvel[self.base_dadr[0]]), float(self.data.qvel[self.base_dadr[1]]))

    def hand_aperture(self) -> float:
        """Euclidean distance (m) between Allegro opposing thumb tip and middle fingertip."""
        p_th = self.data.xpos[self.th_tip_bid]
        p_mf = self.data.xpos[self.mf_tip_bid]
        return float(np.linalg.norm(p_th - p_mf))

    def rival_xy(self) -> tuple[float, float]:
        return (
            float(self.data.xpos[self.rival_bid, 0]),
            float(self.data.xpos[self.rival_bid, 1]),
        )

    def rival_yaw(self) -> float:
        return float(self.data.qpos[self.rival_qadr[2]])

    def rival_vel(self) -> tuple[float, float]:
        return (float(self.data.qvel[self.rival_dadr[0]]), float(self.data.qvel[self.rival_dadr[1]]))

    def egg_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.egg_info[name]["bid"]].copy()

    def egg_yaw(self, name: str) -> float:
        R = self.data.xmat[self.egg_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def available_pit_eggs(self) -> list[dict]:
        """Return all eggs currently loose on the central pit floor (not nested and not held)."""
        out = []
        for name, info in self.egg_info.items():
            if name in self.game.settled_eggs or name == self.held_egg or name == self._rival_held_egg:
                continue
            p = self.egg_pos(name)
            if p[2] > 0.14:
                continue
            if inside_box((float(p[0]), float(p[1])), BLUE_NEST_BOUNDS) or inside_box(
                (float(p[0]), float(p[1])), RED_NEST_BOUNDS
            ):
                continue
            out.append(
                {
                    "name": name,
                    "kind": info["kind"],
                    "points": info["points"],
                    "xy": (float(p[0]), float(p[1])),
                }
            )
        return out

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
    # Autonomous Physical Rival Red Raider FSM (identical to Robot 1)
    # ------------------------------------------------------------------
    def _rival_plan_path(self, goal_xy: tuple[float, float], ignore_egg: str | None = None) -> None:
        vxy = self.rival_xy()
        carrying = self._rival_held_egg is not None
        egg_rad = 0.54 if carrying else 0.48
        circles: list[tuple[float, float, float]] = []
        for ename in self.egg_info:
            if ename == self._rival_held_egg or ename in self.game.settled_eggs:
                continue
            ep = self.egg_pos(ename)
            if float(ep[2]) > 0.14:
                continue
            ex, ey = float(ep[0]), float(ep[1])
            base_rad = 0.42 if ename == ignore_egg else egg_rad
            d_goal = math.hypot(goal_xy[0] - ex, goal_xy[1] - ey)
            d_start = math.hypot(vxy[0] - ex, vxy[1] - ey)
            rad = min(base_rad, d_goal - 0.04, d_start - 0.04)
            if rad >= 0.30:
                circles.append((ex, ey, rad))
        p = shortest_path_2d(vxy, goal_xy, self._obs_static, clearance=0.36, avoid_circles=circles)
        if p is None:
            slim = [(cx, cy, max(0.30, r - 0.10)) for cx, cy, r in circles]
            p = shortest_path_2d(vxy, goal_xy, self._obs_static, clearance=0.34, avoid_circles=slim)
        if p is None:
            p = shortest_path_2d(vxy, goal_xy, self._obs_static, clearance=0.34)
        self._rival_path = p if p is not None else [vxy, tuple(goal_xy)]
        self._rival_wp_idx = 1

    def _rival_choose_pre_pose(self, egg_name: str) -> tuple[tuple[float, float], float]:
        ep = self.egg_pos(egg_name)
        ex, ey = float(ep[0]), float(ep[1])
        vxy = self.rival_xy()
        others = [
            (float(self.egg_pos(n)[0]), float(self.egg_pos(n)[1]))
            for n in self.egg_info
            if n != egg_name and n not in self.game.settled_eggs and float(self.egg_pos(n)[2]) < 0.14
        ]
        base_ang = math.atan2(vxy[1] - ey, vxy[0] - ex)
        best_pt = (max(-2.1, min(2.30, ex + 0.64)), max(-2.6, min(2.6, ey)))
        best_cost = 1e18
        for min_clear in (0.62, 0.50, 0.40):
            for k in range(16):
                ang = base_ang + k * (2.0 * math.pi / 16.0)
                sx = ex + 0.64 * math.cos(ang)
                sy = ey + 0.64 * math.sin(ang)
                if not point_clear((sx, sy), self._obs_static, 0.36):
                    continue
                dx_pt = ex + 0.38 * math.cos(ang)
                dy_pt = ey + 0.38 * math.sin(ang)
                if any(
                    math.hypot(sx - ox, sy - oy) < min_clear or math.hypot(dx_pt - ox, dy_pt - oy) < max(0.40, min_clear - 0.14)
                    for ox, oy in others
                ):
                    continue
                cost = math.hypot(sx - vxy[0], sy - vxy[1]) - 0.15 * sx
                if cost < best_cost:
                    best_cost = cost
                    best_pt = (sx, sy)
            if best_cost < 1e17:
                break
        dock_yaw = math.atan2(ey - best_pt[1], ex - best_pt[0])
        return best_pt, dock_yaw

    def _rival_follow_path(
        self,
        goal_xy: tuple[float, float],
        target_yaw: float | None,
        max_spd: float,
    ) -> tuple[bool, tuple[float, float, float]]:
        if not self._rival_path or self._rival_wp_idx >= len(self._rival_path):
            return self._rival_drive_cmd(goal_xy, target_yaw, max_spd)
        is_last = self._rival_wp_idx >= len(self._rival_path) - 1
        if is_last:
            return self._rival_drive_cmd(goal_xy, target_yaw, max_spd)
        wp = self._rival_path[self._rival_wp_idx]
        vx_p, vy_p = self.rival_xy()
        if math.hypot(wp[0] - vx_p, wp[1] - vy_p) <= 0.16:
            self._rival_wp_idx += 1
            return self._rival_follow_path(goal_xy, target_yaw, max_spd)
        _, cmd = self._rival_drive_cmd(wp, None, max_spd)
        return False, cmd

    def _rival_drive_cmd(self, target_xy: tuple[float, float], target_yaw: float | None, max_spd: float) -> tuple[bool, tuple[float, float, float]]:
        vx_p, vy_p = self.rival_xy()
        vyaw = self.rival_yaw()
        dx, dy = target_xy[0] - vx_p, target_xy[1] - vy_p
        dist = math.hypot(dx, dy)
        des_yaw = target_yaw if (target_yaw is not None and dist < 0.42) else math.atan2(dy, dx)
        yaw_err = _wrap_angle(des_yaw - vyaw)
        if dist <= 0.045 and (target_yaw is None or abs(yaw_err) <= 0.065):
            return True, (0.0, 0.0, 0.0)
        spd = min(max_spd, max(0.14, 2.0 * dist))
        if abs(yaw_err) > 0.75 and dist > 0.16:
            spd = min(spd, 0.22)
        ux, uy = dx / max(dist, 1e-6), dy / max(dist, 1e-6)
        for ename, einfo in self.egg_info.items():
            if ename == self._rival_target_egg or ename == self._rival_held_egg or ename in self.game.settled_eggs:
                continue
            ep = self.egg_pos(ename)
            if ep[2] > 0.12:
                continue
            rx_e, ry_e = vx_p - float(ep[0]), vy_p - float(ep[1])
            de = math.hypot(rx_e, ry_e)
            if 1e-4 < de < 0.44:
                push = 0.28 * (0.44 - de) / 0.44
                ux += push * (rx_e / de)
                uy += push * (ry_e / de)
        if self._rival_state in ("approach_pre", "carry_to_red"):
            bx, by = self.robot_xy()
            rx_b, ry_b = vx_p - bx, vy_p - by
            db = math.hypot(rx_b, ry_b)
            if 1e-4 < db < 0.86 and math.hypot(target_xy[0] - bx, target_xy[1] - by) > 0.50:
                push = 1.15 * (0.86 - db) / 0.86
                ux += push * (rx_b / db - 0.35 * ry_b / db)
                uy += push * (ry_b / db + 0.35 * rx_b / db)
        nrm = math.hypot(ux, uy)
        if nrm > 1e-6:
            ux, uy = ux / nrm, uy / nrm
        vw = float(np.clip(2.2 * yaw_err, -RIVAL_YAW_MAX, RIVAL_YAW_MAX))
        return False, (spd * ux, spd * uy, vw)

    def _step_rival(self) -> None:
        if "rival_raider" in self.game.off:
            self._rival_vel_cmd[:] = 0.0
            self._rival_reach_cmd = 0.0
            self._rival_lift_cmd = 0.0
            self._rival_claw_cmd = RIVAL_CLAW_OPEN
            return

        des_vel = (0.0, 0.0, 0.0)
        st = self._rival_state
        self._rival_timer += DT_CTRL

        def egg_still_on_pit(ename: str | None) -> bool:
            if ename is None or ename in self.game.settled_eggs or ename == self.held_egg:
                return False
            p = self.egg_pos(ename)
            if p[2] > 0.12:
                return False
            return not (
                inside_box((float(p[0]), float(p[1])), BLUE_NEST_BOUNDS)
                or inside_box((float(p[0]), float(p[1])), RED_NEST_BOUNDS)
            )

        if st == "idle_scan":
            self._rival_reach_cmd = 0.0
            self._rival_lift_cmd = RIVAL_LIFT_TRANSIT
            self._rival_claw_cmd = RIVAL_CLAW_OPEN
            self._rival_held_egg = None
            if self._rival_scan_wait > 0.0:
                self._rival_scan_wait = max(0.0, self._rival_scan_wait - DT_CTRL)
                des_vel = (0.0, 0.0, 0.65)
            else:
                avail = self.available_pit_eggs()
                if avail:
                    vxy = self.rival_xy()
                    upright = [
                        e for e in avail
                        if float(self.data.xmat[self.egg_info[e["name"]]["bid"]].reshape(3, 3)[2, 2]) >= 0.65
                    ]
                    cand = upright if upright else avail
                    golds = [e for e in cand if e["kind"] == "gold"]
                    pool = golds if golds else cand
                    best = min(pool, key=lambda e: math.hypot(e["xy"][0] - vxy[0], e["xy"][1] - vxy[1]))
                    self._rival_target_egg = best["name"]
                    self._rival_pre_xy, self._rival_dock_yaw = self._rival_choose_pre_pose(self._rival_target_egg)
                    self._rival_plan_path(self._rival_pre_xy, ignore_egg=self._rival_target_egg)
                    self._rival_state = "approach_pre"
                    self._rival_timer = 0.0
                else:
                    _, des_vel = self._rival_drive_cmd((2.15, 0.0), math.pi, RIVAL_SPEED_FREE)

        elif st == "approach_pre":
            self._rival_reach_cmd = 0.0
            self._rival_lift_cmd = RIVAL_LIFT_TRANSIT
            self._rival_claw_cmd = RIVAL_CLAW_OPEN
            if not egg_still_on_pit(self._rival_target_egg):
                self._rival_target_egg = None
                self._rival_scan_wait = 3.80
                self._rival_state = "idle_scan"
                self._rival_timer = 0.0
            else:
                ep = self.egg_pos(self._rival_target_egg)
                ex, ey = float(ep[0]), float(ep[1])
                self._rival_dock_yaw = math.atan2(ey - self._rival_pre_xy[1], ex - self._rival_pre_xy[0])
                arrived, des_vel = self._rival_follow_path(self._rival_pre_xy, self._rival_dock_yaw, RIVAL_SPEED_FREE)
                if arrived or self._rival_timer > 14.0:
                    self._rival_state = "dock_egg"
                    self._rival_timer = 0.0

        elif st == "dock_egg":
            self._rival_reach_cmd = 0.0
            self._rival_claw_cmd = RIVAL_CLAW_OPEN
            if not egg_still_on_pit(self._rival_target_egg):
                self._rival_lift_cmd = RIVAL_LIFT_TRANSIT
                self._rival_target_egg = None
                self._rival_scan_wait = 3.60
                self._rival_state = "idle_scan"
                self._rival_timer = 0.0
            else:
                ep = self.egg_pos(self._rival_target_egg)
                ex, ey = float(ep[0]), float(ep[1])
                vxy = self.rival_xy()
                bx, by = self.robot_xy()
                if math.hypot(bx - ex, by - ey) < 0.62 and math.hypot(vxy[0] - ex, vxy[1] - ey) > 0.52:
                    self._rival_lift_cmd = RIVAL_LIFT_TRANSIT
                    self._rival_target_egg = None
                    self._rival_scan_wait = 1.40
                    self._rival_state = "idle_scan"
                    self._rival_timer = 0.0
                elif self._rival_timer < 0.50:
                    a = self._rival_timer / 0.50
                    self._rival_lift_cmd = RIVAL_LIFT_TRANSIT * (1.0 - a)
                    dyaw = math.atan2(ey - vxy[1], ex - vxy[0])
                    self._rival_dock_yaw = dyaw
                    yaw_err = _wrap_angle(dyaw - self.rival_yaw())
                    des_vel = (0.0, 0.0, float(np.clip(2.4 * yaw_err, -RIVAL_YAW_MAX, RIVAL_YAW_MAX)))
                else:
                    self._rival_lift_cmd = 0.0
                    dyaw = self._rival_dock_yaw
                    dock_xy = (ex - 0.38 * math.cos(dyaw), ey - 0.38 * math.sin(dyaw))
                    arrived, des_vel = self._rival_drive_cmd(dock_xy, dyaw, 0.36)
                    cradle_x = vxy[0] + 0.38 * math.cos(self.rival_yaw())
                    cradle_y = vxy[1] + 0.38 * math.sin(self.rival_yaw())
                    if math.hypot(cradle_x - ex, cradle_y - ey) <= 0.042 or arrived or self._rival_timer > 2.90:
                        self._rival_state = "hug_and_lift"
                        self._rival_timer = 0.0

        elif st == "hug_and_lift":
            des_vel = (0.0, 0.0, 0.0)
            self._rival_reach_cmd = 0.0
            if self._rival_timer < 0.48:
                a = self._rival_timer / 0.48
                self._rival_claw_cmd = RIVAL_CLAW_OPEN + a * (RIVAL_CLAW_CLOSED - RIVAL_CLAW_OPEN)
                self._rival_lift_cmd = 0.0
            elif self._rival_timer < 1.15:
                self._rival_claw_cmd = RIVAL_CLAW_CLOSED
                a = (self._rival_timer - 0.48) / 0.67
                self._rival_lift_cmd = a * RIVAL_LIFT_CARRY
            else:
                self._rival_claw_cmd = RIVAL_CLAW_CLOSED
                self._rival_lift_cmd = RIVAL_LIFT_CARRY
                if self._rival_target_egg is not None and float(self.egg_pos(self._rival_target_egg)[2]) > 0.10:
                    self._rival_held_egg = self._rival_target_egg
                    slots = self.layout["red_nest"]["slots"]
                    self._rival_drop_slot = slots[self._rival_slot_idx % len(slots)]
                    self._rival_plan_path(tuple(self._rival_drop_slot["stand_xy"]), ignore_egg=self._rival_held_egg)
                    self._rival_state = "carry_to_red"
                    self._rival_timer = 0.0
                else:
                    self._rival_target_egg = None
                    self._rival_held_egg = None
                    self._rival_scan_wait = 0.6
                    self._rival_state = "idle_scan"
                    self._rival_timer = 0.0

        elif st == "carry_to_red":
            self._rival_reach_cmd = 0.0
            self._rival_lift_cmd = RIVAL_LIFT_CARRY
            self._rival_claw_cmd = RIVAL_CLAW_CLOSED
            ep_held = self.egg_pos(self._rival_held_egg) if self._rival_held_egg is not None else None
            vxy = self.rival_xy()
            still_held = (
                ep_held is not None
                and float(ep_held[2]) > 0.125
                and math.hypot(float(ep_held[0]) - vxy[0], float(ep_held[1]) - vxy[1]) < 0.58
            )
            if not still_held:
                self._rival_held_egg = None
                self._rival_target_egg = None
                self._rival_state = "idle_scan"
                self._rival_timer = 0.0
            else:
                stand_xy = tuple(self._rival_drop_slot["stand_xy"])
                arrived, des_vel = self._rival_follow_path(stand_xy, 0.0, RIVAL_SPEED_LOADED)
                if arrived or (vxy[0] >= 2.28 and abs(vxy[1] - stand_xy[1]) <= 0.14):
                    self._rival_state = "extend_and_drop"
                    self._rival_timer = 0.0
                elif self._rival_timer > 12.0:
                    self._rival_plan_path(stand_xy, ignore_egg=self._rival_held_egg)
                    self._rival_timer = 0.0

        elif st == "extend_and_drop":
            des_vel = (0.0, 0.0, 0.0)
            if self._rival_timer < 0.55:
                a = self._rival_timer / 0.55
                self._rival_reach_cmd = a * RIVAL_REACH_EXTEND
                self._rival_lift_cmd = RIVAL_LIFT_CARRY
                self._rival_claw_cmd = RIVAL_CLAW_CLOSED
            elif self._rival_timer < 0.95:
                a = (self._rival_timer - 0.55) / 0.40
                self._rival_reach_cmd = RIVAL_REACH_EXTEND
                self._rival_lift_cmd = RIVAL_LIFT_CARRY * (1.0 - 0.85 * a)
                self._rival_claw_cmd = RIVAL_CLAW_CLOSED
            elif self._rival_timer < 1.30:
                self._rival_reach_cmd = RIVAL_REACH_EXTEND
                self._rival_lift_cmd = RIVAL_LIFT_CARRY * 0.15
                self._rival_claw_cmd = RIVAL_CLAW_OPEN
                self._rival_held_egg = None
            elif self._rival_timer < 1.65:
                a = (self._rival_timer - 1.30) / 0.35
                self._rival_reach_cmd = RIVAL_REACH_EXTEND
                self._rival_lift_cmd = RIVAL_LIFT_CARRY * (0.15 + 0.85 * a)
                self._rival_claw_cmd = RIVAL_CLAW_OPEN
            elif self._rival_timer < 2.15:
                a = (self._rival_timer - 1.65) / 0.50
                self._rival_reach_cmd = RIVAL_REACH_EXTEND * (1.0 - a)
                self._rival_lift_cmd = RIVAL_LIFT_CARRY
                self._rival_claw_cmd = RIVAL_CLAW_OPEN
            else:
                self._rival_reach_cmd = 0.0
                self._rival_lift_cmd = RIVAL_LIFT_CARRY
                self._rival_claw_cmd = RIVAL_CLAW_OPEN
                self._rival_slot_idx += 1
                self._rival_target_egg = None
                self._rival_held_egg = None
                self._rival_state = "back_out"
                self._rival_timer = 0.0

        elif st == "back_out":
            self._rival_reach_cmd = 0.0
            self._rival_lift_cmd = RIVAL_LIFT_CARRY
            self._rival_claw_cmd = RIVAL_CLAW_OPEN
            vxy = self.rival_xy()
            if vxy[0] <= 1.88 or self._rival_timer > 2.0:
                self._rival_lift_cmd = 0.0
                self._rival_state = "idle_scan"
                self._rival_timer = 0.0
                des_vel = (0.0, 0.0, 0.0)
            else:
                yaw_err = _wrap_angle(0.0 - self.rival_yaw())
                des_vel = (-RIVAL_SPEED_FREE, 0.0, float(np.clip(2.0 * yaw_err, -1.0, 1.0)))

        dv_max = RIVAL_ACCEL * DT_CTRL
        for i in range(2):
            diff = des_vel[i] - self._rival_vel_cmd[i]
            self._rival_vel_cmd[i] += max(-dv_max, min(dv_max, diff))
        dw_max = 3.2 * DT_CTRL
        self._rival_vel_cmd[2] += max(-dw_max, min(dw_max, des_vel[2] - self._rival_vel_cmd[2]))

    # ------------------------------------------------------------------
    # Core physics step, bilateral 4-finger contact detectors, LEDs, recording
    # ------------------------------------------------------------------
    def step_control(self, base_vel_des, arm_q_des, hand_q_des) -> None:
        """Advance simulation by one control step (0.01 s = 5 physics steps of 0.002 s)."""
        if self.game.over:
            return

        if self._bump_grace_timer > 0.0:
            self._bump_grace_timer = max(0.0, self._bump_grace_timer - DT_CTRL)
        if self._stun_timer > 0.0:
            self._stun_timer = max(0.0, self._stun_timer - DT_CTRL)
            base_vel_des = (0.0, 0.0, 0.0)
            hand_q_des = Q_AL_OPEN

        loaded = self.held_egg is not None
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
        self._hand_q_cmd = np.clip(np.asarray(hand_q_des, dtype=float), self.al_lo, self.al_hi)

        self._step_rival()

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.al_aids, self._hand_q_cmd):
            self.data.ctrl[aid] = val

        for aid, val in zip(self.rival_aids, self._rival_vel_cmd):
            self.data.ctrl[aid] = val
        self.data.ctrl[self.rival_reach_aid] = self._rival_reach_cmd
        self.data.ctrl[self.rival_lift_aid] = self._rival_lift_cmd
        self.data.ctrl[self.rival_cl_aid] = self._rival_claw_cmd
        self.data.ctrl[self.rival_cr_aid] = self._rival_claw_cmd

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
        rival_robot_contact = False

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)
            if (g1 in self.robot_gids and g2 in self.rival_gids) or (g2 in self.robot_gids and g1 in self.rival_gids):
                rival_robot_contact = True
            for name, info in self.egg_info.items():
                gids = info["gids"]
                if g1 in gids or g2 in gids:
                    other = g2 if g1 in gids else g1
                    if other in self.thumb_gids:
                        thumb_con[name] = thumb_con.get(name, 0) + 1
                    if other in self.finger_gids:
                        finger_con[name] = finger_con.get(name, 0) + 1
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # Hand considered actively closing/pinching when finger flexors exceed 0.45 rad
        hand_pinching = float(self._hand_q_cmd[1]) > 0.45 and float(self._hand_q_cmd[5]) > 0.45

        held_now = None
        for name, info in self.egg_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            # Strict bilateral 4-finger contact grasp: opposing thumb AND >= 1 finger physically touching
            bilateral = thumb_con.get(name, 0) >= 1 and finger_con.get(name, 0) >= 1
            grasped = bilateral and float(ppos[2]) > 0.025 and hand_pinching
            ev = self._grasp_held[name].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen("egg_picked_up", egg=name, kind=info["kind"], points=info["points"])
            elif ev == "ended":
                self.game.happen("egg_dropped", egg=name)
            if self._grasp_held[name].on:
                held_now = name

            is_held_any = self._grasp_held[name].on or (name == self._rival_held_egg)

            throw_v = self._throw_mon[name].step(
                DT_CTRL,
                is_held=self._grasp_held[name].on,
                pos_xyz=(float(ppos[0]), float(ppos[1]), float(ppos[2])),
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
            )
            if throw_v > 0.0 and self._stun_timer <= 0.0 and self._bump_grace_timer <= 0.0:
                self.game.happen("egg_thrown", egg=name, speed_mps=throw_v, release_x=round(float(ppos[0]), 3))

            shove_d = self._shove_mon[name].step(
                DT_CTRL,
                (float(ppos[0]), float(ppos[1])),
                float(ppos[2]),
                spd,
                is_held=self._grasp_held[name].on,
                robot_touching=(name in robot_touch),
            )
            if shove_d > 0.0:
                self.game.happen("egg_shoved_on_floor", egg=name, distance_m=shove_d)

            if self._blue_nest_mon[name].step(
                DT_CTRL, (float(ppos[0]), float(ppos[1]), float(ppos[2])), spd, is_held_any
            ):
                self.game.happen("egg_scored_blue", egg=name, kind=info["kind"], points=info["points"])
            if self._red_nest_mon[name].step(
                DT_CTRL, (float(ppos[0]), float(ppos[1]), float(ppos[2])), spd, is_held_any
            ):
                self.game.happen("egg_scored_red", egg=name, kind=info["kind"], points=info["points"])

        self.held_egg = held_now

        if "rival_raider" not in self.game.off:
            if self._bump_mon.step(DT_CTRL, rival_robot_contact, carrying_egg=(self.held_egg is not None)):
                dropped_egg = self.held_egg
                self._stun_timer = float(self.game.number["bump_drop_stun_s"])
                self._bump_grace_timer = self._stun_timer + 0.55
                self.game.happen("rival_bump_drop", egg=dropped_egg)

        depth = float(d.qpos[self.buzzer_qadr])
        pressed_d = self._buzzer_mon.step(DT_CTRL, depth)
        if pressed_d > 0.0:
            self.game.happen("nest_buzzer_pressed", depth_m=pressed_d)

    def _update_visual_indicators(self) -> None:
        blue_lit = min(7, len(self.game.blue_eggs))
        blue_golds = sum(1 for e in self.game.blue_eggs if e.startswith("gold"))
        for i, gid in enumerate(self.blue_led_gids):
            if i < blue_golds:
                self.model.geom_matid[gid] = self._mat_led_gold
            elif i < blue_lit:
                self.model.geom_matid[gid] = self._mat_led_blue
            else:
                self.model.geom_matid[gid] = self._mat_led_off

        red_lit = min(7, len(self.game.red_eggs))
        red_golds = sum(1 for e in self.game.red_eggs if e.startswith("gold"))
        for i, gid in enumerate(self.red_led_gids):
            if i < red_golds:
                self.model.geom_matid[gid] = self._mat_led_gold
            elif i < red_lit:
                self.model.geom_matid[gid] = self._mat_led_red
            else:
                self.model.geom_matid[gid] = self._mat_led_off

        self.model.geom_matid[self.buzzer_ring_gid] = (
            self._mat_buzzer_locked if self.game.buzzer_pressed else self._mat_buzzer_ready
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
            "held_egg": self.held_egg,
            "rival_state": self._rival_state,
            "rival_held_egg": self._rival_held_egg,
            "blue_score": self.game.blue_score,
            "red_score": self.game.red_score,
            "blue_eggs": len(self.game.blue_eggs),
            "red_eggs": len(self.game.red_eggs),
            "buzzer_pressed": bool(self.game.buzzer_pressed),
            "benchmark_score": self.game.benchmark_score,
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
            Jpinv = J.T @ np.linalg.inv(J @ J.T + 0.0020 * np.eye(6))
            dq = Jpinv @ np.concatenate([ep, 0.85 * er]) + 0.08 * (np.eye(6) - Jpinv @ J) @ (q_ref - q)
            q = np.clip(q + np.clip(dq, -0.30, 0.30), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(
        self,
        q_target: np.ndarray,
        hand_target: np.ndarray,
        duration_s: float,
        settle_tol: float | None = None,
        max_settle_s: float = 0.28,
    ) -> None:
        q0 = self._arm_q_cmd.copy()
        h0 = self._hand_q_cmd.copy()
        h_tgt = np.asarray(hand_target, dtype=float)
        hold_x, hold_y = self.robot_xy()
        hold_yaw = self.robot_yaw()

        def brake_vel() -> tuple[float, float, float]:
            rx, ry = self.robot_xy()
            ryaw = self.robot_yaw()
            return (
                float(np.clip(8.0 * (hold_x - rx), -0.35, 0.35)),
                float(np.clip(8.0 * (hold_y - ry), -0.35, 0.35)),
                float(np.clip(6.0 * _wrap_angle(hold_yaw - ryaw), -0.5, 0.5)),
            )

        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control(brake_vel(), q0 + s * (q_target - q0), h0 + s * (h_tgt - h0))
        if settle_tol is not None and not self.game.over:
            n_extra = max(1, int(round(max_settle_s / DT_CTRL)))
            for _ in range(n_extra):
                if self.game.over:
                    break
                q_cur = np.array([self.data.qpos[adr] for adr in self.arm_qadr], dtype=float)
                if float(np.max(np.abs(q_cur - q_target))) <= settle_tol:
                    break
                self.step_control(brake_vel(), q_target, h_tgt)

    # ------------------------------------------------------------------
    # Shared low-level robot skills (identical API to Robot 1)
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
        timeout_s: float = 25.0,
        tol_m: float = 0.045,
        require_hold_egg: str | None = None,
        avoid_rival: bool = True,
        ignore_egg: str | None = None,
        speed_hint: int = 2,
        direct: bool = False,
    ) -> bool:
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        t_start = self.game.seconds

        def dynamic_circles() -> list[tuple[float, float, float]]:
            circles: list[tuple[float, float, float]] = []
            rx0, ry0 = self.robot_xy()
            for ename in self.egg_info:
                if ename in self.game.settled_eggs or ename == self.held_egg or ename == self._rival_held_egg:
                    continue
                ep = self.egg_pos(ename)
                if float(ep[2]) > 0.14:
                    continue
                ex, ey = float(ep[0]), float(ep[1])
                base_r = 0.40 if ename == ignore_egg else 0.46
                d_tgt = math.hypot(target_xy[0] - ex, target_xy[1] - ey)
                d_cur = math.hypot(rx0 - ex, ry0 - ey)
                rad = min(base_r, d_tgt - 0.04, d_cur - 0.04)
                if rad >= 0.34:
                    circles.append((ex, ey, rad))
            if avoid_rival and "rival_raider" not in self.game.off:
                vx, vy = self.rival_xy()
                if math.hypot(target_xy[0] - vx, target_xy[1] - vy) > RIVAL_AVOID_RADIUS + 0.10:
                    circles.append((vx, vy, RIVAL_AVOID_RADIUS))
            return circles

        def plan_path() -> list[tuple[float, float]]:
            start_xy = self.robot_xy()
            if direct:
                return [start_xy, tuple(target_xy)]
            circles = dynamic_circles()
            p = shortest_path_2d(start_xy, target_xy, self._obs_static, clearance=ROBOT_CLEARANCE, avoid_circles=circles)
            if p is None:
                slim = [(cx, cy, max(0.38, r - 0.08)) for cx, cy, r in circles]
                p = shortest_path_2d(start_xy, target_xy, self._obs_static, clearance=0.36, avoid_circles=slim)
            if p is None:
                p = shortest_path_2d(start_xy, target_xy, self._obs_static, clearance=0.36)
            return p if p is not None else [start_xy, tuple(target_xy)]

        path = plan_path()
        wp_idx = 1
        replan_t = self.game.seconds

        while not self.game.over and (self.game.seconds - t_start) < timeout_s:
            if require_hold_egg is not None and self.held_egg != require_hold_egg:
                return False
            if wp_idx >= len(path):
                break

            rx, ry = self.robot_xy()
            ryaw = self.robot_yaw()

            if avoid_rival and not direct and "rival_raider" not in self.game.off and (self.game.seconds - replan_t) >= 0.35:
                vx, vy = self.rival_xy()
                if math.hypot(rx - vx, ry - vy) < 1.35:
                    path = plan_path()
                    wp_idx = 1
                    replan_t = self.game.seconds
                    if self.game.seconds - self._last_avoid_log_t > 2.5:
                        self._last_avoid_log_t = self.game.seconds
                        self.game.happen("rival_avoided", rival_dist_m=round(math.hypot(rx - vx, ry - vy), 2))

            wp = path[min(wp_idx, len(path) - 1)]
            is_last = wp_idx >= len(path) - 1
            wp_tol = tol_m if is_last else 0.14
            dx, dy = wp[0] - rx, wp[1] - ry
            dist = math.hypot(dx, dy)
            des_yaw = target_yaw if (is_last and target_yaw is not None and dist < 0.45) else math.atan2(dy, dx)
            yaw_err = _wrap_angle(des_yaw - ryaw) if des_yaw is not None else 0.0

            if dist <= wp_tol and (not is_last or target_yaw is None or abs(yaw_err) <= 0.06):
                wp_idx += 1
                continue

            loaded = self.held_egg is not None
            cruise = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
            spd = min(cruise, max(0.18, 2.8 * dist)) if is_last else min(cruise, max(0.32, 2.4 * dist))
            ux, uy = dx / max(dist, 1e-6), dy / max(dist, 1e-6)

            if avoid_rival and "rival_raider" not in self.game.off:
                vx, vy = self.rival_xy()
                rx_v, ry_v = rx - vx, ry - vy
                dv_r = math.hypot(rx_v, ry_v)
                if 1e-4 < dv_r < 0.92 and math.hypot(target_xy[0] - vx, target_xy[1] - vy) > 0.55:
                    rep = 1.2 * (0.92 - dv_r) / 0.92
                    ux += rep * (rx_v / dv_r)
                    uy += rep * (ry_v / dv_r)
                    if self.game.seconds - self._last_avoid_log_t > 2.5:
                        self._last_avoid_log_t = self.game.seconds
                        self.game.happen("rival_avoided", rival_dist_m=round(dv_r, 2))
            if not direct:
                for ename in self.egg_info:
                    if ename in self.game.settled_eggs or ename == self.held_egg or ename == self._rival_held_egg or ename == ignore_egg:
                        continue
                    ep = self.egg_pos(ename)
                    if float(ep[2]) > 0.14:
                        continue
                    rx_e, ry_e = rx - float(ep[0]), ry - float(ep[1])
                    de = math.hypot(rx_e, ry_e)
                    if 1e-4 < de < 0.50 and math.hypot(target_xy[0] - float(ep[0]), target_xy[1] - float(ep[1])) > 0.42:
                        rep_e = 1.35 * (0.50 - de) / 0.50
                        ux += rep_e * (rx_e / de)
                        uy += rep_e * (ry_e / de)
            nrm = math.hypot(ux, uy)
            if nrm > 1e-6:
                ux, uy = ux / nrm, uy / nrm

            w_lim = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
            vw = float(np.clip(2.8 * yaw_err, -w_lim, w_lim))
            self.step_control((spd * ux, spd * uy, vw), self._arm_q_cmd, self._hand_q_cmd)

        for _ in range(28):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
            if self.robot_speed() < 0.015 and abs(float(self.data.qvel[self.base_dadr[2]])) < 0.025:
                break

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.07, 0.14)
        if arrived and dest_name:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def _choose_egg_stand_pose(self, egg_name: str, avoid_rival: bool) -> tuple[tuple[float, float], float]:
        """Choose a clean approach stand pose 0.57 m from `egg_name`'s grasp crown in UR5e's collision-free sweet spot."""
        gp = self.data.site_xpos[self.egg_info[egg_name]["grasp_sid"]]
        ex, ey = float(gp[0]), float(gp[1])
        rx, ry = self.robot_xy()
        vxy = self.rival_xy()

        other_eggs = [
            (float(self.egg_pos(n)[0]), float(self.egg_pos(n)[1]))
            for n in self.egg_info
            if n != egg_name and n not in self.game.settled_eggs and float(self.egg_pos(n)[2]) < 0.12
        ]

        stand_r = 0.56
        base_ang = math.atan2(ry - ey, rx - ex)
        best_pt = (max(-2.35, min(2.35, ex - stand_r)), ey)
        best_score = 1e18
        for min_egg_clear in (0.48, 0.36):
            for k in range(12):
                ang = base_ang + k * (2.0 * math.pi / 12.0)
                sx = ex + stand_r * math.cos(ang)
                sy = ey + stand_r * math.sin(ang)
                if not point_clear((sx, sy), self._obs_static, ROBOT_CLEARANCE - 0.04):
                    continue
                if any(math.hypot(sx - ox, sy - oy) < min_egg_clear for ox, oy in other_eggs):
                    continue
                score = math.hypot(sx - rx, sy - ry)
                if avoid_rival and "rival_raider" not in self.game.off:
                    dv = math.hypot(sx - vxy[0], sy - vxy[1])
                    if dv < 0.78:
                        score += 4.0 * (0.78 - dv)
                if score < best_score:
                    best_score = score
                    best_pt = (sx, sy)
            if best_score < 1e17:
                break
        face_yaw = math.atan2(ey - best_pt[1], ex - best_pt[0])
        return best_pt, face_yaw

    def grasp_egg(self, egg_name: str, avoid_rival: bool = True) -> bool:
        """Drive to `egg_name` and pinch its sculpted 36 mm crown between Allegro thumb & 3 fingers."""
        if self.game.over or egg_name not in self.egg_info or egg_name in self.game.settled_eggs:
            return False
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.16)
        stand_xy, face_yaw = self._choose_egg_stand_pose(egg_name, avoid_rival=avoid_rival)
        ok = self.drive_to(
            stand_xy,
            target_yaw=face_yaw,
            dest_name=f"egg_{egg_name}",
            tol_m=0.04,
            avoid_rival=avoid_rival,
            ignore_egg=egg_name,
            speed_hint=2,
        )
        if not ok or self.game.over:
            return False

        ep = self.egg_pos(egg_name)
        if float(ep[2]) > 0.12 or egg_name == self._rival_held_egg or egg_name in self.game.settled_eggs:
            return False
        grasp_p = self.data.site_xpos[self.egg_info[egg_name]["grasp_sid"]].copy()
        rx, ry = self.robot_xy()
        d_grasp = math.hypot(float(grasp_p[0]) - rx, float(grasp_p[1]) - ry)
        if d_grasp < 0.51 or d_grasp > 0.66:
            stand_xy, face_yaw = self._choose_egg_stand_pose(egg_name, avoid_rival=avoid_rival)
            self.drive_to(
                stand_xy,
                target_yaw=face_yaw,
                tol_m=0.03,
                avoid_rival=avoid_rival,
                ignore_egg=egg_name,
                speed_hint=1,
                direct=True,
            )
            ep = self.egg_pos(egg_name)
            if float(ep[2]) > 0.12 or egg_name == self._rival_held_egg:
                return False

        self.set_action_label(f"grasp:{egg_name}", speed_hint=1)
        grasp_p = self.data.site_xpos[self.egg_info[egg_name]["grasp_sid"]].copy()
        R_egg = self.data.xmat[self.egg_info[egg_name]["bid"]].reshape(3, 3)
        if abs(float(R_egg[2, 0])) < 0.65:
            eyaw = math.atan2(float(R_egg[1, 0]), float(R_egg[0, 0]))
        else:
            eyaw = math.atan2(float(R_egg[1, 2]), float(R_egg[0, 2]))
        # Choose 180-deg symmetric pinch yaw placing (eyaw - ryaw) in [-30 deg, +150 deg]
        # so UR5e wrist_2 stays cleanly in [-1.9, +1.4] with zero forearm self-collision.
        pref_yaw = self.robot_yaw() + math.pi / 3.0
        if abs(_wrap_angle(eyaw + math.pi - pref_yaw)) < abs(_wrap_angle(eyaw - pref_yaw)):
            eyaw = _wrap_angle(eyaw + math.pi)
        R_grasp = _hand_down_mat(eyaw)

        fallen = float(R_egg[2, 2]) < 0.55
        z_off = 0.010 if fallen else -0.008
        hand_approach = Q_AL_RELEASE if fallen else Q_AL_OPEN
        q_pre = self.solve_ik(grasp_p + np.array([0.0, 0.0, 0.15]), R_grasp, Q_HOME, Q_HOME, steps=75)
        self.move_arm_smooth(q_pre, hand_approach, 0.24, settle_tol=0.05, max_settle_s=0.24)
        q_gr = self.solve_ik(grasp_p + np.array([0.0, 0.0, z_off]), R_grasp, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_gr, hand_approach, 0.24, settle_tol=0.035, max_settle_s=0.20)
        if fallen:
            self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.12)
        self.move_arm_smooth(q_gr, Q_AL_CLOSE, 0.24)
        q_lift = self.solve_ik(grasp_p + np.array([0.0, 0.0, 0.25]), R_grasp, q_gr, Q_CARRY, steps=65)
        self.move_arm_smooth(q_lift, Q_AL_CLOSE, 0.24)
        q_carry_safe = Q_CARRY.copy()
        q_carry_safe[4] = float(np.clip(q_lift[4], -1.85, 1.30))
        self.move_arm_smooth(q_carry_safe, Q_AL_CLOSE, 0.32)
        return self.held_egg == egg_name

    def deposit_egg(self, avoid_rival: bool = True) -> bool:
        """Carry currently held egg to Blue Nest rim, reach over the rim, and release into Blue basin."""
        egg_name = self.held_egg
        if self.game.over or egg_name is None:
            return False

        slots = self.layout["blue_nest"]["slots"]
        free_slots = [s for s in slots if s["index"] not in self._blue_slots_used]
        pool = free_slots if free_slots else slots
        _, ry = self.robot_xy()
        slot = min(pool, key=lambda s: abs(float(s["stand_xy"][1]) - ry))
        ok = self.drive_to(
            tuple(slot["stand_xy"]),
            target_yaw=float(slot["stand_yaw"]),
            dest_name="blue_nest_rim",
            tol_m=0.035,
            require_hold_egg=egg_name,
            avoid_rival=avoid_rival,
            speed_hint=2,
        )
        if not ok or self.game.over or self.held_egg != egg_name:
            return False

        self.set_action_label(f"place:{egg_name}", speed_hint=1)
        drop_x, drop_y = float(slot["drop_xy"][0]), float(slot["drop_xy"][1])
        R_place = _hand_down_mat(float(slot["stand_yaw"]))
        p_above = np.array([drop_x, drop_y, 0.44], dtype=float)
        p_low = np.array([drop_x, drop_y, 0.210], dtype=float)

        q_above = self.solve_ik(p_above, R_place, self._arm_q_cmd, Q_CARRY, steps=70)
        self.move_arm_smooth(q_above, Q_AL_CLOSE, 0.20, settle_tol=0.05, max_settle_s=0.16)
        q_low = self.solve_ik(p_low, R_place, q_above, Q_HOME, steps=70)
        self.move_arm_smooth(q_low, Q_AL_CLOSE, 0.18, settle_tol=0.04, max_settle_s=0.16)
        self.move_arm_smooth(q_low, Q_AL_RELEASE, 0.24)
        self.move_arm_smooth(q_above, Q_AL_RELEASE, 0.16)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.14)

        t0 = self.game.seconds
        while not self.game.over and egg_name not in self.game.settled_eggs and (self.game.seconds - t0) < 0.55:
            self.step_control((0.0, 0.0, 0.0), Q_HOME, Q_AL_OPEN)

        self._blue_slots_used.add(int(slot["index"]))
        self._blue_slot_idx += 1
        return egg_name in self.game.blue_eggs

    def press_nest_buzzer(self, avoid_rival: bool = True) -> bool:
        """Drive to Blue Nest Score-Lock Buzzer podium and physically depress the dome with Allegro fist."""
        if self.game.over:
            return False
        bz = self.layout["blue_buzzer"]
        self.move_arm_smooth(Q_HOME, Q_AL_FIST, 0.18)
        ok = self.drive_to(
            tuple(bz["stand_xy"]),
            target_yaw=float(bz["stand_yaw"]),
            dest_name="blue_nest_buzzer",
            tol_m=0.03,
            avoid_rival=avoid_rival,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("press:blue_nest_buzzer", speed_hint=1)
        bz_p = self.data.site_xpos[self.buzzer_sid].copy()
        R_press = _hand_down_mat(float(bz["stand_yaw"]))
        q_above = self.solve_ik(bz_p + np.array([0.0, 0.0, 0.12]), R_press, Q_HOME, Q_HOME, steps=70)
        self.move_arm_smooth(q_above, Q_AL_FIST, 0.28, settle_tol=0.045, max_settle_s=0.22)
        q_down = self.solve_ik(bz_p + np.array([0.0, 0.0, -0.048]), R_press, q_above, Q_HOME, steps=75)
        self.move_arm_smooth(q_down, Q_AL_FIST, 0.26, settle_tol=0.035, max_settle_s=0.20)
        self.move_arm_smooth(q_down, Q_AL_FIST, 0.16)
        self.move_arm_smooth(q_above, Q_AL_OPEN, 0.20)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)
        return bool(self.game.buzzer_pressed)

    def fling_egg_into_blue_nest(self, avoid_rival: bool = True) -> bool:
        """Ballistic fling shortcut: launch currently held egg over the Blue Nest rim from outside."""
        egg_name = self.held_egg
        if self.game.over or egg_name is None:
            return False

        center_lanes = (0.0, -0.45, 0.45, -0.22, 0.22, -0.68, 0.68)
        target_y = center_lanes[self._blue_slot_idx % len(center_lanes)]
        launch_xy = (-1.92, target_y)
        ok = self.drive_to(
            launch_xy,
            target_yaw=math.pi,
            dest_name="fling_launch_point",
            tol_m=0.05,
            require_hold_egg=egg_name,
            avoid_rival=avoid_rival,
            speed_hint=2,
        )
        if not ok or self.game.over or self.held_egg != egg_name:
            return False

        self.set_action_label(f"fling:{egg_name}", speed_hint=1)
        # Planar X-Z overhand UR5e catapult whip (pan=pi, wrist_2=-pi/2 -> zero sideways Y drift!)
        q_cock = np.array([math.pi, -2.15, 2.25, 1.50, -1.57, 1.57], dtype=float)
        q_whip = np.array([math.pi, -0.85, 0.45, 1.85, -1.57, 1.57], dtype=float)
        self.move_arm_smooth(q_cock, Q_AL_CLOSE, 0.44, settle_tol=0.06, max_settle_s=0.25)

        for _ in range(16):
            if self.game.over or self.held_egg != egg_name:
                break
            self.step_control((-BASE_MAX_SPEED_LOADED, 0.0, 0.0), q_cock, Q_AL_CLOSE)

        n_whip = 22
        for k in range(1, n_whip + 1):
            if self.game.over:
                break
            a = min(1.0, k / 12.0)
            hand = Q_AL_RELEASE if k >= 7 else Q_AL_CLOSE
            vx_cmd = -BASE_MAX_SPEED_LOADED if k <= 9 else 0.0
            self.step_control((vx_cmd, 0.0, 0.0), q_cock + a * (q_whip - q_cock), hand)

        for _ in range(25):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), q_whip, Q_AL_OPEN)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.22)
        self._blue_slot_idx += 1
        return True
