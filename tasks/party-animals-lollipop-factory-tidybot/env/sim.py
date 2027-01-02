"""Pure-physics MuJoCo 4.2.0 simulation runtime, Rival Brawler, and shared robot skills.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Objects move
solely through real MuJoCo contacts and friction (zero weld constraints, zero
gluing, zero teleportation). All plans share the exact same low-level robot
skills (`drive_to`, `grasp_candy`, `throw_chute_lever`, `deposit_candy`,
`wait_seconds`).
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

# Canonical Stanford TidyBot (Kinova Gen3 7-DOF) downward-pointing elevated home/carry poses
# Planar q2 - q4 - q6 = pi keeps grip_site +Z straight down (-Z) at z~0.81/0.78 m clearing the 0.74 m lever
Q_HOME = np.array([0.0, 0.05, math.pi, -1.25, 0.0, -1.8416, 0.0], dtype=float)
Q_CARRY = np.array([0.0, 0.10, math.pi, -1.30, 0.0, -1.7416, 0.0], dtype=float)

# Robotiq 2F-85 parallel gripper actuator command bounds (0 = 84.1 mm open, 255 = 6.1 mm closed)
# GRIP_CLOSE = 185.0 applies symmetric ~70-80 N bilateral silicone-pad grip on 34 mm candy handles without 4-bar over-compression;
# GRIP_CLOSE_LEVER = 245.0 secures the hinged steel trapdoor lever against its 0.45 Nm hinge frictionloss.
GRIP_OPEN = 0.0
GRIP_CLOSE = 185.0
GRIP_CLOSE_LEVER = 245.0

# Identical physical base motion limits shared by every plan
BASE_MAX_SPEED_FREE = 1.88
BASE_MAX_SPEED_LOADED = 1.32
BASE_MAX_YAW_FREE = 2.15
BASE_MAX_YAW_LOADED = 1.10
BASE_MAX_ACCEL = 3.0
BASE_MAX_ANG_ACCEL = 3.8

RIVAL_CHASE_SPEED = 2.10
RIVAL_PATROL_GAIN = 3.0
RIVAL_YAW_RATE = 4.5


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _gripper_down_mat(yaw: float) -> np.ndarray:
    """Robotiq 2F-85 grip_site +Z pointing world -Z, pads opening along (cos(yaw), sin(yaw), 0)."""
    return _rot_z(yaw) @ np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]])


class LollipopFactoryEnv:
    """MuJoCo 4.2.0 runtime environment for Party Animals: Lollipop Factory."""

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

        # Physical event detectors (fed every 100 Hz control step)
        candies = list(layout["candies"])
        self._grasp_held = {c["name"]: Held(start_s=0.05, end_s=0.08) for c in candies}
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

        # Runtime state
        self.held_candy: str | None = None
        self.rival_chasing = False
        self._current_action = "idle"
        self._speed_hint = 1
        self._base_vel_cmd = np.zeros(3, dtype=float)
        self._arm_q_cmd = Q_HOME.copy()
        self._grip_cmd = GRIP_OPEN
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

        self.rival_jids = [self._jnt("rival_x"), self._jnt("rival_y"), self._jnt("rival_yaw")]
        self.rival_qadr = [int(m.jnt_qposadr[j]) for j in self.rival_jids]
        self.rival_dadr = [int(m.jnt_dofadr[j]) for j in self.rival_jids]
        self.rival_aids = [self._act("act_rival_x"), self._act("act_rival_y"), self._act("act_rival_yaw")]
        self.rival_bid = self._body("rival_brawler")
        self.rival_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == self.rival_bid and m.geom_contype[g] > 0}
        self.rival_beacon_gid = self._geom("rival_beacon")
        self.rival_ring_gid = self._geom("rival_hazard_ring")

        self.arm_jids = [self._jnt(f"tb_joint_{i}") for i in range(1, 8)]
        self.arm_qadr = [int(m.jnt_qposadr[j]) for j in self.arm_jids]
        self.arm_dadr = [int(m.jnt_dofadr[j]) for j in self.arm_jids]
        self.arm_aids = [self._act(f"tb_joint_{i}") for i in range(1, 8)]
        self.arm_limited = [bool(m.jnt_limited[j]) for j in self.arm_jids]
        self.arm_lo = np.array(
            [m.jnt_range[j, 0] + 0.02 if lim else -np.inf for j, lim in zip(self.arm_jids, self.arm_limited)],
            dtype=float,
        )
        self.arm_hi = np.array(
            [m.jnt_range[j, 1] - 0.02 if lim else np.inf for j, lim in zip(self.arm_jids, self.arm_limited)],
            dtype=float,
        )

        self.grip_aid = self._act("tb_fingers_actuator")
        self.grip_sid = self._site("grip_site")
        self.robot_bid = self._body("robot_base")

        # Robot body & Robotiq 2F-85 silicone pad geom sets for real bilateral contact detection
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

        lf_bid = self._body("tb_left_pad")
        rf_bid = self._body("tb_right_pad")
        self.left_finger_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == lf_bid and m.geom_contype[g] > 0}
        self.right_finger_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == rf_bid and m.geom_contype[g] > 0}
        self._lpad1_gid = self._geom("tb_left_pad1")
        self._rpad1_gid = self._geom("tb_right_pad1")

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

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        d.ctrl[self.grip_aid] = GRIP_OPEN
        d.ctrl[self.trapdoor_l_aid] = 0.0
        d.ctrl[self.trapdoor_r_aid] = 0.0
        mujoco.mj_forward(m, d)

        # Short equilibrium settle (0.04 s) with zero commands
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

    def gripper_gap_m(self) -> float:
        """Measured inner silicone-pad opening between tb_left_pad1 and tb_right_pad1 (m)."""
        lp = self.data.geom_xpos[self._lpad1_gid]
        rp = self.data.geom_xpos[self._rpad1_gid]
        return max(0.0, float(np.linalg.norm(lp - rp)) - 0.008)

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
    # Rival Brawler physics controller (patrol + unobstructed turf chase)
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
    # Core physics step, real-contact detectors, and 20 Hz recording
    # ------------------------------------------------------------------
    def step_control(self, base_vel_des, arm_q_des, grip_des: float) -> None:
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
        self._grip_cmd = float(max(0.0, min(255.0, grip_des)))

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        self.data.ctrl[self.grip_aid] = self._grip_cmd

        # Trapdoor motorized leaves open strictly once physical lever is latched open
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
        left_touch: set[str] = set()
        right_touch: set[str] = set()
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
                    if other in self.left_finger_gids:
                        left_touch.add(name)
                    if other in self.right_finger_gids:
                        right_touch.add(name)
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # 1. Real finger-contact grasp, floor-shove, ballistic-throw, and chute-deposit detectors
        held_now = None
        cx, cy = self.layout["chute"]["pos"]
        hatch_open = self.trapdoor_physically_open()

        for name, info in self.candy_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            grasped = (name in left_touch and name in right_touch) and float(ppos[2]) > 0.020 and self._grip_cmd > 60.0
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
            # Force Robotiq 2F-85 open on physical tackle impact so any carried candy drops naturally
            self._grip_cmd = GRIP_OPEN
            self.data.ctrl[self.grip_aid] = GRIP_OPEN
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
    # Inverse kinematics & smooth arm motion
    # ------------------------------------------------------------------
    def solve_ik(
        self,
        target_pos: np.ndarray,
        target_mat: np.ndarray,
        q_init: np.ndarray | None = None,
        q_ref: np.ndarray | None = None,
        steps: int = 65,
    ) -> np.ndarray:
        """Damped least-squares Kinova Gen3 7-DOF IK with shortest-branch unwrapping for continuous joints."""
        m, d = self.model, self.data
        dtmp = self._ik_data
        dtmp.qpos[:] = d.qpos[:]
        q0 = np.array([d.qpos[a] for a in self.arm_qadr]) if q_init is None else np.array(q_init, dtype=float)
        q = q0.copy()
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
            q_err = np.array(
                [
                    (q_ref[i] - q[i]) if self.arm_limited[i] else _wrap_angle(q_ref[i] - q[i])
                    for i in range(7)
                ],
                dtype=float,
            )
            dq = Jpinv @ np.concatenate([ep, 0.9 * er]) + 0.12 * (np.eye(7) - Jpinv @ J) @ q_err
            q = np.clip(q + np.clip(dq, -0.30, 0.30), self.arm_lo, self.arm_hi)
        # Unwrap continuous joints onto the shortest arc relative to q0 to prevent 2*pi wrist spins
        for i, lim in enumerate(self.arm_limited):
            if not lim:
                q[i] = q0[i] + _wrap_angle(q[i] - q0[i])
        return q

    def _unwrap_to_current(self, q_target: np.ndarray) -> np.ndarray:
        q = np.array(q_target, dtype=float)
        for i, lim in enumerate(self.arm_limited):
            if not lim:
                q[i] = self._arm_q_cmd[i] + _wrap_angle(q[i] - self._arm_q_cmd[i])
        return q

    def move_arm_smooth(self, q_target: np.ndarray, grip_target: float, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        q1 = self._unwrap_to_current(q_target)
        g0 = self._grip_cmd
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control((0.0, 0.0, 0.0), q0 + s * (q1 - q0), g0 + s * (grip_target - g0))

    # ------------------------------------------------------------------
    # Shared low-level robot skills (called identically by every plan)
    # ------------------------------------------------------------------
    def wait_seconds(self, duration_s: float, label: str = "idle") -> bool:
        self.set_action_label(label, speed_hint=1)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for _ in range(n):
            if self.game.over:
                return False
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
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
        """Drive wheeled mobile base along A* path to (target_xy, target_yaw).

        `avoid_rival_turf=True` routes via the Safe Side Bypass Aisle around the
        Factory Divider Vat; `avoid_rival_turf=False` takes the shortest central
        factory corridor straight past the patrolling Rival Brawler.
        """
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        obs = self._obs_safe if avoid_rival_turf else self._obs_direct
        if direct:
            path = [start_xy, tuple(target_xy)]
        else:
            clr = ROBOT_CLEARANCE_LOADED if self.held_candy is not None else ROBOT_CLEARANCE_FREE
            path = None
            for try_clr in (clr, 0.38, 0.32, 0.26):
                path = shortest_path_2d(start_xy, target_xy, obs, clearance=try_clr, step=0.24)
                if path is not None:
                    break
            if path is None:
                path = [start_xy, tuple(target_xy)]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        for wp_idx, wp in enumerate(waypoints):
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.10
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
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._grip_cmd)

        for _ in range(24):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
            if self.robot_speed() <= 0.025 and abs(float(self.data.qvel[self.base_dadr[2]])) <= 0.04:
                break

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.06, 0.12)
        if arrived and dest_name:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def throw_chute_lever(self, avoid_rival_turf: bool = True) -> bool:
        """Drive to the team's trapdoor lever console, grasp its handle, and swing past 45 deg."""
        if self.game.over:
            return False
        lv = self.layout["lever"]
        face_yaw = float(lv["stand_yaw"])
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.18)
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
        # Robotiq 2F-85 pads open along world Y (robot facing -Y), pinching the 32 mm lever lug cleanly
        R_lever = _gripper_down_mat(face_yaw)
        q_pre = self.solve_ik(tip_p + np.array([0.0, 0.0, 0.10]), R_lever, self._arm_q_cmd, Q_HOME, steps=70)
        self.move_arm_smooth(q_pre, GRIP_OPEN, 0.28)
        q_gr = self.solve_ik(tip_p + np.array([0.0, 0.0, -0.012]), R_lever, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_gr, GRIP_OPEN, 0.30)
        self.move_arm_smooth(q_gr, GRIP_OPEN, 0.05)
        self.move_arm_smooth(q_gr, GRIP_CLOSE_LEVER, 0.26)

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
            q_cur = self.solve_ik(np.array([wx, ly0, wz], dtype=float), R_lever, q_cur, Q_HOME, steps=35)
            self.move_arm_smooth(q_cur, GRIP_CLOSE_LEVER, 0.08)

        # Hold briefly past 45 deg lock threshold, open cleanly, lift straight up clear of lever, then retract
        self.move_arm_smooth(q_cur, GRIP_CLOSE_LEVER, 0.18)
        self.move_arm_smooth(q_cur, GRIP_OPEN, 0.16)
        p_up = self.data.site_xpos[self.grip_sid].copy() + np.array([0.0, 0.0, 0.16])
        q_up = self.solve_ik(p_up, R_lever, q_cur, Q_HOME, steps=45)
        self.move_arm_smooth(q_up, GRIP_OPEN, 0.22)
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.22)
        t0 = self.game.seconds
        while not self.game.over and not self.trapdoor_physically_open() and (self.game.seconds - t0) < 0.85:
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, GRIP_OPEN)
        # Step cleanly back from the lever console so A* starts with full clearance
        if not self.game.over:
            self.drive_to(
                (float(lv["stand"][0]), float(lv["stand"][1]) + 0.14),
                target_yaw=face_yaw,
                dest_name="",
                avoid_rival_turf=avoid_rival_turf,
                tol_m=0.06,
                speed_hint=1,
                direct=True,
            )
        return bool(self.game.trapdoor_open)

    def grasp_candy(self, candy_name: str, avoid_rival_turf: bool = True) -> bool:
        """Drive to `candy_name` on the North supply rack, pinch its top handle, and lift cleanly."""
        if self.game.over or candy_name not in self.candy_info:
            return False
        spec = self.candy_info[candy_name]["spec"]
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.18)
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
        # Handle bar is thin along local Y (34 mm); pads open along local Y => candy_yaw + pi/2
        jaw_yaw = _wrap_angle(self.candy_yaw(candy_name) + math.pi / 2.0)
        if math.cos(_wrap_angle(jaw_yaw - self.robot_yaw())) < 0.0:
            jaw_yaw = _wrap_angle(jaw_yaw + math.pi)
        R_grasp = _gripper_down_mat(jaw_yaw)

        q_pre = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.14]), R_grasp, self._arm_q_cmd, Q_HOME, steps=65)
        self.move_arm_smooth(q_pre, GRIP_OPEN, 0.28)
        tgt_grasp = handle_p + np.array([0.0, 0.0, -0.012])
        q_grasp = self.solve_ik(tgt_grasp, R_grasp, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_grasp, GRIP_OPEN, 0.34)
        # Wait briefly for Gen3 joints to settle cleanly onto the candy handle before closing
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.30:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - tgt_grasp)) < 0.010:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, GRIP_OPEN)
        # Close Robotiq 2F-85 silicone pads onto flat 34 mm candy handle bar (bilateral friction pinch)
        self.move_arm_smooth(q_grasp, GRIP_CLOSE, 0.30)
        self.move_arm_smooth(q_grasp, GRIP_CLOSE, 0.08)
        q_lift = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.22]), R_grasp, q_grasp, Q_CARRY, steps=65)
        self.move_arm_smooth(q_lift, GRIP_CLOSE, 0.38)
        q_carry = Q_CARRY.copy()
        q_carry[6] = q_lift[6]
        self.move_arm_smooth(q_carry, GRIP_CLOSE, 0.54)
        self.move_arm_smooth(q_carry, GRIP_CLOSE, 0.08)

        # Back 0.28 m cleanly away from neighboring candies before turning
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

        # Stage cleanly at wide pre_stand north of the chute, then glide straight into drop stand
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
        z_release = 0.415 if is_lollipop else 0.385
        R_cur = self.data.site_xmat[self.grip_sid].reshape(3, 3)
        R_drop = _gripper_down_mat(math.atan2(float(R_cur[1, 0]), float(R_cur[0, 0])))

        p_cur = self.data.site_xpos[self.grip_sid].copy()
        p_above = np.array([drop_x, drop_y, max(0.58, float(p_cur[2]) - 0.02)], dtype=float)
        p_drop = np.array([drop_x, drop_y, z_release], dtype=float)

        q_cur = self._arm_q_cmd.copy()
        for frac in (0.5, 1.0):
            if self.game.over:
                break
            pt = p_cur + frac * (p_above - p_cur)
            q_cur = self.solve_ik(pt, R_drop, q_cur, Q_CARRY, steps=45)
            self.move_arm_smooth(q_cur, GRIP_CLOSE, 0.34)
        for frac in (0.5, 1.0):
            if self.game.over:
                break
            pt = p_above + frac * (p_drop - p_above)
            q_cur = self.solve_ik(pt, R_drop, q_cur, Q_HOME, steps=45)
            self.move_arm_smooth(q_cur, GRIP_CLOSE, 0.34)

        # Brief settle so carried candy swings out to < 0.08 m/s before opening Robotiq 2F-85
        dadr = self.candy_info[candy_name]["dadr"]
        t_st = self.game.seconds
        while not self.game.over and (self.game.seconds - t_st) < 0.25:
            v = self.data.qvel[dadr : dadr + 3]
            if float(math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])) < 0.08:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, GRIP_CLOSE)

        # Open Robotiq 2F-85 cleanly so gravity drops candy straight into the open pit (or onto closed lid)
        self.move_arm_smooth(q_cur, GRIP_OPEN, 0.22)
        q_ret = self.solve_ik(p_above, R_drop, q_cur, Q_HOME, steps=50)
        self.move_arm_smooth(q_ret, GRIP_OPEN, 0.24)
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.18)

        # Wait briefly so gravity settles candy and ChuteDepositMonitor registers delivery or closed-lid dump
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < 0.75:
            if candy_name in self.game.delivered_candies or candy_name in self.game.closed_dump_violations:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, GRIP_OPEN)
        # Back cleanly away from pit rim before turning toward next pickup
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
