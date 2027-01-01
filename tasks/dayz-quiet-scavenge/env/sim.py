"""Pure-physics MuJoCo 4.2.0 simulation runtime and shared robot skills for DayZ.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Every object moves
solely through real MuJoCo contacts and friction (zero weld constraints, zero gluing,
zero teleporting). All plans share the exact same low-level robot skills (`drive_to`,
`open_cottage_door`, `grasp_supply`, `pack_supply`, `wait_seconds`).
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
    StashPackMonitor,
    ThrowMonitor,
    UnpackedStashDropMonitor,
    line_of_sight_blocked,
    proximity_alert,
    seen,
)
from env.layout import (
    CRATE_DECK_Z,
    DOOR_HANDLE_R,
    DOOR_HANDLE_Z,
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    infected_patrol_pose,
    los_occluder_boxes,
    shortest_path_2d,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

# Canonical Franka Emika Panda arm poses (joint7 = +0.785 keeps parallel jaws aligned with shelf grasps & stash slots)
Q_HOME = np.array([0.0, -0.24, 0.0, -1.96, 0.0, 1.72, 0.785], dtype=float)
Q_CARRY = np.array([0.0, -0.18, 0.0, -1.88, 0.0, 1.70, 0.785], dtype=float)

# Identical physical base limits shared across all plans
BASE_MAX_SPEED_FREE = 1.28
BASE_MAX_SPEED_LOADED = 1.04
BASE_MAX_YAW_FREE = 1.85
BASE_MAX_YAW_LOADED = 1.25
BASE_MAX_ACCEL = 3.2
BASE_MAX_ANG_ACCEL = 3.6

INFECTED_CHASE_SPEED = 1.85
INFECTED_YAW_RATE = 3.6
INFECTED_STRIKE_RANGE = 0.96


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _gripper_down_mat(yaw: float) -> np.ndarray:
    """Gripper +Z pointing world -Z, fingers opening along (cos(yaw), sin(yaw), 0)."""
    return _rot_z(yaw + math.pi / 2.0) @ np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]])


class DayZScavengeEnv:
    """MuJoCo 4.2.0 runtime environment for DayZ quiet village scavenging."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_street = static_obstacles(layout, allow_street=True)
        self._obs_stealth = static_obstacles(layout, allow_street=False)
        self._occluders = los_occluder_boxes(layout)

        # Physical event detectors (updated every control step)
        self._spot_held = Held(start_s=float(game.number["spot_hold_s"]), end_s=0.10)
        self._door_held = {
            dname: Held(start_s=float(game.number["door_open_hold_s"]), end_s=0.15)
            for dname in self.door_info
        }
        self._grasp_held = {s["name"]: Held(start_s=0.05, end_s=0.08) for s in layout["supplies"]}
        self._pack_monitors = {
            s["name"]: StashPackMonitor(
                deck_z=CRATE_DECK_Z,
                hold_s=float(game.number["pack_hold_s"]),
                max_tilt_deg=float(game.number["pack_max_tilt_deg"]),
                max_speed_mps=float(game.number["pack_max_speed_mps"]),
            )
            for s in layout["supplies"]
        }
        self._drop_monitors = {
            s["name"]: UnpackedStashDropMonitor(settle_s=0.20, max_speed_mps=0.15)
            for s in layout["supplies"]
        }
        self._throw_monitors = {
            s["name"]: ThrowMonitor(min_horiz_speed_mps=float(game.number["throw_speed_mps"]))
            for s in layout["supplies"]
        }
        self._shove_monitors = {
            s["name"]: FloorShoveMonitor(max_slide_m=float(game.number["floor_shove_dist_m"]))
            for s in layout["supplies"]
        }

        # Runtime state
        self.held_supply: str | None = None
        self._current_action = "idle"
        self._speed_hint = 1
        self._base_vel_cmd = np.zeros(3, dtype=float)
        self._arm_q_cmd = Q_HOME.copy()
        self._grip_cmd = 0.04
        self._stun_timer = 0.0
        self._strike_cooldown = 0.0
        self._unseen_chase_s = 0.0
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

        self.inf_jids = [self._jnt("inf_x"), self._jnt("inf_y"), self._jnt("inf_yaw")]
        self.inf_qadr = [int(m.jnt_qposadr[j]) for j in self.inf_jids]
        self.inf_dadr = [int(m.jnt_dofadr[j]) for j in self.inf_jids]
        self.inf_aids = [self._act("act_inf_x"), self._act("act_inf_y"), self._act("act_inf_yaw")]
        self.inf_bid = self._body("infected")
        self.inf_eye_sid = self._site("infected_eye")
        self.inf_cone_gids = [
            g for g in range(m.ngeom)
            if (mujoco.mj_id2name(m, obj.mjOBJ_GEOM, g) or "").startswith(("inf_cone_", "inf_arc_", "inf_status_ring"))
        ]

        self.arm_jids = [self._jnt(f"joint{i}") for i in range(1, 8)]
        self.arm_qadr = [int(m.jnt_qposadr[j]) for j in self.arm_jids]
        self.arm_dadr = [int(m.jnt_dofadr[j]) for j in self.arm_jids]
        self.arm_aids = [self._act(f"actuator{i}") for i in range(1, 8)]
        self.arm_lo = np.array([m.jnt_range[j, 0] + 0.02 for j in self.arm_jids])
        self.arm_hi = np.array([m.jnt_range[j, 1] - 0.02 for j in self.arm_jids])

        self.f1_qadr = int(m.jnt_qposadr[self._jnt("finger_joint1")])
        self.f2_qadr = int(m.jnt_qposadr[self._jnt("finger_joint2")])
        self.grip_aid = self._act("actuator8")
        self.grip_sid = self._site("grip_site")
        self.robot_bid = self._body("robot_base")

        # Robot body and fingertip geom sets for real contact detection
        self.robot_bids: set[int] = set()
        self.robot_gids: set[int] = set()
        for b in range(m.nbody):
            cur = b
            while cur > 0:
                if cur == self.robot_bid:
                    self.robot_bids.add(b)
                    break
                cur = int(m.body_parentid[cur])
        for g in range(m.ngeom):
            if int(m.geom_bodyid[g]) in self.robot_bids and m.geom_contype[g] > 0:
                self.robot_gids.add(g)

        lf_bid = self._body("left_finger")
        rf_bid = self._body("right_finger")
        self.left_finger_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == lf_bid and m.geom_contype[g] > 0}
        self.right_finger_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == rf_bid and m.geom_contype[g] > 0}

        self.supply_info: dict[str, dict] = {}
        for s in self.layout["supplies"]:
            name = s["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.supply_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "grip_sid": self._site(f"{name}_grip"),
                "spec": s,
            }

        self.door_info: dict[str, dict] = {}
        for c in self.layout["cottages"]:
            dname = c["door_name"]
            if dname is not None:
                jid = self._jnt(f"{dname}_hinge")
                self.door_info[dname] = {
                    "cottage": c,
                    "jid": jid,
                    "qadr": int(m.jnt_qposadr[jid]),
                    "handle_sid": self._site(f"{dname}_handle"),
                    "beacon_gid": self._geom(f"{dname}_beacon"),
                }

        self.stash_slot_pads = [self._geom(f"stash_slot_pad_{i}") for i in range(4)]
        self.stash_slot_leds = [self._geom(f"stash_slot_led_{i}") for i in range(4)]

        self._mat_cone_patrol = self._mat("cone_patrol")
        self._mat_cone_alert = self._mat("cone_alert")
        self._mat_led_closed = self._mat("led_closed")
        self._mat_led_open = self._mat("led_open")
        self._mat_slot_empty = self._mat("slot_empty")
        self._mat_slot_packed = self._mat("slot_packed")

    def reset(self) -> dict:
        """Reset MuJoCo state deterministically from `self.layout` and return rounded `start` dict."""
        m, d = self.model, self.data
        mujoco.mj_resetData(m, d)

        rx, ry = self.layout["robot_start"]["pos"]
        ryaw = self.layout["robot_start"]["yaw"]
        d.qpos[self.base_qadr[0]] = rx
        d.qpos[self.base_qadr[1]] = ry
        d.qpos[self.base_qadr[2]] = ryaw

        (ix, iy), (fx, fy) = infected_patrol_pose(self.layout, 0.0)
        d.qpos[self.inf_qadr[0]] = ix
        d.qpos[self.inf_qadr[1]] = iy
        d.qpos[self.inf_qadr[2]] = math.atan2(fy, fx)

        for adr, val in zip(self.arm_qadr, Q_HOME):
            d.qpos[adr] = val
        d.qpos[self.f1_qadr] = 0.04
        d.qpos[self.f2_qadr] = 0.04

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        d.ctrl[self.grip_aid] = 0.04
        mujoco.mj_forward(m, d)

        # Short equilibrium settle (0.04 s) with zero commands
        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

        self.start_state = {
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "infected": [round(float(d.qpos[a]), 3) for a in self.inf_qadr],
            "stash_crate": [round(v, 3) for v in self.layout["stash_crate"]["pos"]],
            "patrol_phase": self.layout["patrol"]["phase"],
            "patrol_dir": self.layout["patrol"]["direction"],
            "supplies": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in sorted(self.supply_info.items())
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
    # State readers & public observation
    # ------------------------------------------------------------------
    def robot_xy(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.base_qadr[0]]), float(self.data.qpos[self.base_qadr[1]]))

    def robot_yaw(self) -> float:
        return float(self.data.qpos[self.base_qadr[2]])

    def robot_speed(self) -> float:
        return math.hypot(float(self.data.qvel[self.base_dadr[0]]), float(self.data.qvel[self.base_dadr[1]]))

    def infected_xy(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.inf_qadr[0]]), float(self.data.qpos[self.inf_qadr[1]]))

    def infected_yaw(self) -> float:
        return float(self.data.qpos[self.inf_qadr[2]])

    def door_angle(self, door_name: str) -> float:
        return float(self.data.qpos[self.door_info[door_name]["qadr"]])

    def supply_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.supply_info[name]["bid"]].copy()

    def supply_yaw(self, name: str) -> float:
        R = self.data.xmat[self.supply_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def supply_tilt_deg(self, name: str) -> float:
        z_world = float(self.data.xmat[self.supply_info[name]["bid"]].reshape(3, 3)[2, 2])
        return math.degrees(math.acos(max(-1.0, min(1.0, z_world))))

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

    def public_observation(self, include_images: bool = False) -> dict:
        from env.agent import _rgb_to_base64_png, format_public_observation

        arm_q = [float(self.data.qpos[a]) for a in self.arm_qadr]
        gap = float(self.data.qpos[self.f1_qadr] + self.data.qpos[self.f2_qadr])
        main_b64 = _rgb_to_base64_png(self.render_camera("main_cam", 640, 360)) if include_images else None
        wrist_b64 = _rgb_to_base64_png(self.render_camera("wrist_cam", 320, 240)) if include_images else None
        return format_public_observation(
            self.game,
            self.robot_xy(),
            self.robot_yaw(),
            self.robot_speed(),
            arm_q,
            gap,
            main_b64=main_b64,
            wrist_b64=wrist_b64,
        )

    # ------------------------------------------------------------------
    # Sight, proximity, and patrol safety window prediction
    # ------------------------------------------------------------------
    def _infected_sees_robot(self) -> bool:
        eye = self.data.site_xpos[self.inf_eye_sid]
        rx, ry = self.robot_xy()
        target = np.array([rx, ry, 0.72], dtype=float)
        iyaw = self.infected_yaw()
        facing = (math.cos(iyaw), math.sin(iyaw))

        reach = float(self.game.number["sight_reach_m"])
        half_deg = float(self.game.number["sight_half_angle_deg"])
        if not seen((float(eye[0]), float(eye[1])), facing, (rx, ry), reach, half_deg, blocked=False):
            return False
        if line_of_sight_blocked((float(eye[0]), float(eye[1])), (rx, ry), self._occluders):
            return False

        # Confirm with 3D MuJoCo raycast against static collision geoms (group 3)
        vec = target - eye
        dist = float(np.linalg.norm(vec))
        if dist < 1e-6:
            return True
        direction = vec / dist
        geomgroup = np.array([0, 0, 0, 1, 0, 0], dtype=np.uint8)
        hit_geom = np.zeros(1, dtype=np.int32)
        ray_dist = mujoco.mj_ray(
            self.model,
            self.data,
            eye.astype(np.float64),
            direction.astype(np.float64),
            geomgroup,
            1,
            self.inf_bid,
            hit_geom,
        )
        if ray_dist >= 0.0 and ray_dist < dist - 0.35:
            gid = int(hit_geom[0])
            if gid >= 0 and int(self.model.geom_bodyid[gid]) not in self.robot_bids:
                return False
        return True

    def _infected_hears_robot(self) -> bool:
        inf_xy = self.infected_xy()
        rxy = self.robot_xy()
        rspd = self.robot_speed()
        blocked = line_of_sight_blocked(inf_xy, rxy, self._occluders)
        # Solid timber fences + pine hedges muffle wheel noise behind cover
        move_r = 0.95 if blocked else float(self.game.number["proximity_alert_radius_m"])
        quiet_r = 0.80 if blocked else float(self.game.number["proximity_quiet_radius_m"])
        return proximity_alert(
            inf_xy,
            rxy,
            rspd,
            move_radius_m=move_r,
            quiet_radius_m=quiet_r,
            quiet_speed_mps=float(self.game.number["quiet_speed_mps"]),
        )

    def is_point_safe_at(
        self,
        pt_xy: tuple[float, float],
        t: float,
        moving: bool = True,
        extra_margin: float = 0.42,
    ) -> bool:
        """Predict whether `pt_xy` stays unseen and unheard by the patrolling Infected at time `t`."""
        body_xy, facing = infected_patrol_pose(self.layout, t)
        eye = (body_xy[0] + 0.22 * facing[0], body_xy[1] + 0.22 * facing[1])
        reach = float(self.game.number["sight_reach_m"]) + extra_margin
        half_deg = float(self.game.number["sight_half_angle_deg"]) + 6.0
        blocked = line_of_sight_blocked(eye, pt_xy, self._occluders)
        if not blocked:
            if seen(eye, facing, pt_xy, reach, half_deg, blocked=False):
                return False
            _, f_prev = infected_patrol_pose(self.layout, max(0.0, t - 0.55))
            _, f_next = infected_patrol_pose(self.layout, t + 0.55)
            bx = f_prev[0] + facing[0] + f_next[0]
            by = f_prev[1] + facing[1] + f_next[1]
            for f_cand in (f_prev, f_next, (bx, by)):
                if math.hypot(f_cand[0], f_cand[1]) > 1e-3 and seen(eye, f_cand, pt_xy, reach, half_deg, blocked=False):
                    return False
        blocked_body = line_of_sight_blocked(body_xy, pt_xy, self._occluders)
        prox_r = (0.95 if blocked_body else float(self.game.number["proximity_alert_radius_m"])) + (
            extra_margin if moving else 0.15
        )
        if math.hypot(pt_xy[0] - body_xy[0], pt_xy[1] - body_xy[1]) <= prox_r:
            return False
        return True

    def is_schedule_safe(
        self,
        schedule: list[tuple[tuple[float, float], float, float]],
        moving: bool = True,
        dt_sample: float = 0.35,
        extra_margin: float = 0.38,
    ) -> bool:
        """True if every (pt_xy, t_lo, t_hi) remains unseen and unheard across its time interval."""
        if self.game.infected_state != "patrol":
            return False
        t0 = self.game.seconds
        for pt, t_lo, t_hi in schedule:
            span = max(0.0, float(t_hi) - float(t_lo))
            steps = max(1, int(math.ceil(span / dt_sample)))
            for k in range(steps + 1):
                tk = t0 + float(t_lo) + (span * k / steps if steps > 0 else 0.0)
                if not self.is_point_safe_at(pt, tk, moving=moving, extra_margin=extra_margin):
                    return False
        return True

    def is_window_safe(
        self,
        pts: list[tuple[float, float]],
        duration_s: float,
        moving: bool = True,
        dt_sample: float = 0.35,
        extra_margin: float = 0.38,
    ) -> bool:
        return self.is_schedule_safe([(p, 0.0, duration_s) for p in pts], moving=moving, dt_sample=dt_sample, extra_margin=extra_margin)

    # ------------------------------------------------------------------
    # Patrolling / Chasing Infected physics actuator
    # ------------------------------------------------------------------
    def _compute_infected_vel(self) -> tuple[float, float, float]:
        ix, iy = self.infected_xy()
        iyaw = self.infected_yaw()
        rx, ry = self.robot_xy()
        state = self.game.infected_state

        if state == "alert":
            des_yaw = math.atan2(ry - iy, rx - ix)
            vyaw = float(np.clip(3.5 * _wrap_angle(des_yaw - iyaw), -INFECTED_YAW_RATE, INFECTED_YAW_RATE))
            return 0.0, 0.0, vyaw

        if state == "chase":
            path = shortest_path_2d((ix, iy), (rx, ry), self._obs_street, clearance=0.30, step=0.25)
            tgt = path[1] if path and len(path) >= 2 else (rx, ry)
            dx, dy = tgt[0] - ix, tgt[1] - iy
            dist = math.hypot(dx, dy)
            if dist > 0.05:
                vx = INFECTED_CHASE_SPEED * dx / dist
                vy = INFECTED_CHASE_SPEED * dy / dist
                des_yaw = math.atan2(ry - iy, rx - ix) if math.hypot(rx - ix, ry - iy) < 1.6 else math.atan2(dy, dx)
            else:
                vx, vy = 0.0, 0.0
                des_yaw = math.atan2(ry - iy, rx - ix)
            vyaw = float(np.clip(3.5 * _wrap_angle(des_yaw - iyaw), -INFECTED_YAW_RATE, INFECTED_YAW_RATE))
            return vx, vy, vyaw

        (tx, ty), (fx, fy) = infected_patrol_pose(self.layout, self.game.seconds)
        dx, dy = tx - ix, ty - iy
        err = math.hypot(dx, dy)
        pspd = float(self.layout["patrol"]["speed"])
        if err > 0.75:
            path = shortest_path_2d((ix, iy), (tx, ty), self._obs_street, clearance=0.30, step=0.25)
            wp = path[1] if path and len(path) >= 2 else (tx, ty)
            wdx, wdy = wp[0] - ix, wp[1] - iy
            wd = max(1e-6, math.hypot(wdx, wdy))
            vx = (pspd * 1.15) * wdx / wd
            vy = (pspd * 1.15) * wdy / wd
            des_yaw = math.atan2(wdy, wdx)
        else:
            vx = float(np.clip(pspd * fx + 2.8 * dx, -pspd * 1.3, pspd * 1.3))
            vy = float(np.clip(pspd * fy + 2.8 * dy, -pspd * 1.3, pspd * 1.3))
            des_yaw = math.atan2(fy, fx)
        vyaw = float(np.clip(3.4 * _wrap_angle(des_yaw - iyaw), -INFECTED_YAW_RATE, INFECTED_YAW_RATE))
        return vx, vy, vyaw

    # ------------------------------------------------------------------
    # Core physics step, real-contact detectors, and 20 Hz recording
    # ------------------------------------------------------------------
    def step_control(self, base_vel_des, arm_q_des, grip_des: float) -> None:
        """Advance simulation by one control step (0.01 s = 5 physics substeps of 0.002 s)."""
        if self.game.over:
            return

        if self._stun_timer > 0.0:
            self._stun_timer = max(0.0, self._stun_timer - DT_CTRL)
            base_vel_des = (0.0, 0.0, 0.0)
            grip_des = 0.04
        if self._strike_cooldown > 0.0:
            self._strike_cooldown = max(0.0, self._strike_cooldown - DT_CTRL)

        loaded = self.held_supply is not None
        max_v = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
        max_w = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
        vx, vy, vw = float(base_vel_des[0]), float(base_vel_des[1]), float(base_vel_des[2])
        spd = math.hypot(vx, vy)
        if spd > max_v:
            sc = max_v / spd
            vx *= sc
            vy *= sc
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
        self._grip_cmd = float(max(0.0, min(0.04, grip_des)))

        ivx, ivy, ivw = self._compute_infected_vel()
        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.inf_aids, (ivx, ivy, ivw)):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        self.data.ctrl[self.grip_aid] = self._grip_cmd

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

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)
            for name, info in self.supply_info.items():
                gids = info["gids"]
                if g1 in gids or g2 in gids:
                    other = g2 if g1 in gids else g1
                    if other in self.left_finger_gids:
                        left_touch.add(name)
                    if other in self.right_finger_gids:
                        right_touch.add(name)
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # 1. Hinged cottage door open detectors (>= 55 deg outward swing)
        door_thresh = float(self.game.number["door_open_angle_rad"])
        for dname in self.door_info:
            ang = self.door_angle(dname)
            if self._door_held[dname].step(DT_CTRL, ang >= door_thresh) == "began":
                self.game.happen("cottage_door_opened", door=dname, angle_rad=round(ang, 3))

        # 2. Supply grasp, Extraction Stash Crate packing, loose drop, throw, and floor-shove detectors
        crate = self.layout["stash_crate"]
        cx, cy = crate["pos"]
        chx, chy = crate["half_x"], crate["half_y"]
        apron_r = float(crate["apron_radius"])
        stun_active = self._stun_timer > 0.0

        held_now = None
        for name, info in self.supply_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            px, py, pz = float(ppos[0]), float(ppos[1]), float(ppos[2])

            grasped = (name in left_touch or name in right_touch) and pz > 0.05 and self._grip_cmd < 0.030
            ev = self._grasp_held[name].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen("supply_picked_up", supply=name)
            elif ev == "ended":
                self.game.happen("supply_dropped", supply=name)
            if self._grasp_held[name].on:
                held_now = name

            in_crate = (abs(px - cx) <= chx + 0.02) and (abs(py - cy) <= chy + 0.03)
            if self._pack_monitors[name].step(
                DT_CTRL, in_crate, pz, self.supply_tilt_deg(name), spd, is_held=self._grasp_held[name].on
            ):
                self.game.happen("supply_packed", supply=name, category=info["spec"]["category"])

            in_apron_outside = (not in_crate) and (math.hypot(px - cx, py - cy) <= apron_r)
            if self._drop_monitors[name].step(
                DT_CTRL,
                is_held=self._grasp_held[name].on,
                in_apron_outside_crate=in_apron_outside,
                z_m=pz,
                speed_mps=spd,
                stun_active=stun_active,
            ):
                self.game.happen("unpacked_stash_drop", supply=name, dist_to_crate_m=round(math.hypot(px - cx, py - cy), 3))

            throw_v = self._throw_monitors[name].step(
                DT_CTRL,
                is_held=self._grasp_held[name].on,
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
                stun_active=stun_active,
            )
            if throw_v > 0.0:
                self.game.happen("supply_thrown", supply=name, speed_mps=throw_v)

            shove_d = self._shove_monitors[name].step(
                DT_CTRL,
                (px, py),
                pz,
                spd,
                is_held=self._grasp_held[name].on,
                robot_touching=(name in robot_touch),
            )
            if shove_d > 0.0:
                self.game.happen("supply_shoved_on_floor", supply=name, distance_m=shove_d)

        self.held_supply = held_now

        # 3. Patrolling Infected vision cone + proximity alert + chase + melee overrun
        if "infected_detection_rule" not in self.game.off:
            sees = self._infected_sees_robot()
            hears = self._infected_hears_robot()
            detected = sees or hears
            if self._spot_held.step(DT_CTRL, detected) == "began":
                if self.game.infected_state == "patrol":
                    self.game.happen(
                        "infected_spotted",
                        trigger="vision" if sees else "proximity",
                        robot_xy=[round(v, 2) for v in self.robot_xy()],
                    )
            if self.game.infected_state == "chase":
                if detected:
                    self._unseen_chase_s = 0.0
                else:
                    self._unseen_chase_s += DT_CTRL
                    if self._unseen_chase_s >= float(self.game.number["chase_forget_s"]):
                        self._unseen_chase_s = 0.0
                        self.game.happen("infected_patrol_resumed")
                ix, iy = self.infected_xy()
                rx, ry = self.robot_xy()
                if math.hypot(rx - ix, ry - iy) <= INFECTED_STRIKE_RANGE and self._strike_cooldown <= 0.0:
                    self._strike_cooldown = float(self.game.number["strike_cooldown_s"])
                    self._stun_timer = float(self.game.number["strike_stun_s"])
                    self.game.happen("infected_strike", dist_m=round(math.hypot(rx - ix, ry - iy), 2))
            else:
                self._unseen_chase_s = 0.0

    def _update_visual_indicators(self) -> None:
        # Infected vision cone color (amber on patrol, crimson when spotted/chasing)
        cmat = self._mat_cone_patrol if self.game.infected_state == "patrol" else self._mat_cone_alert
        for gid in self.inf_cone_gids:
            self.model.geom_matid[gid] = cmat

        # Cottage door beacons
        for dname, dinfo in self.door_info.items():
            self.model.geom_matid[dinfo["beacon_gid"]] = (
                self._mat_led_open if dname in self.game.opened_doors else self._mat_led_closed
            )

        # Stash crate slot pads & LEDs (reflect physical supply presence or packed count)
        n_packed = len(self.game.packed_supplies)
        for i in range(4):
            done = i < n_packed
            self.model.geom_matid[self.stash_slot_pads[i]] = self._mat_slot_packed if done else self._mat_slot_empty
            self.model.geom_matid[self.stash_slot_leds[i]] = self._mat_led_open if done else self._mat_led_closed

    def _write_record_frame(self) -> None:
        if self._record_fp is None:
            return
        d = self.data
        rec = {
            "t": round(self.game.seconds, 3),
            "clock_label": self.game.in_game_clock_str,
            "time_remaining_s": round(self.game.time_remaining_s, 2),
            "qpos": [round(float(v), 4) for v in d.qpos],
            "qvel": [round(float(v), 3) for v in d.qvel],
            "held_supply": self.held_supply,
            "health": self.game.health,
            "infected_state": self.game.infected_state,
            "doors_opened": len(self.game.opened_doors),
            "supplies_packed": len(self.game.packed_supplies),
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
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
        """Damped least-squares Panda arm IK in the robot's current world base pose."""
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
            Jpinv = J.T @ np.linalg.inv(J @ J.T + 0.0016 * np.eye(6))
            dq = Jpinv @ np.concatenate([ep, 0.9 * er]) + 0.14 * (np.eye(7) - Jpinv @ J) @ (q_ref - q)
            q = np.clip(q + np.clip(dq, -0.32, 0.32), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(self, q_target: np.ndarray, grip_target: float, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        bx0, by0 = self.robot_xy()
        byaw0 = self.robot_yaw()
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            # Gentle wheel-brake position hold via velocity actuators so arm reaction forces don't roll the parked rover
            rx, ry = self.robot_xy()
            ryaw = self.robot_yaw()
            bvx = float(np.clip(3.5 * (bx0 - rx), -0.25, 0.25))
            bvy = float(np.clip(3.5 * (by0 - ry), -0.25, 0.25))
            bvw = float(np.clip(3.5 * _wrap_angle(byaw0 - ryaw), -0.40, 0.40))
            self.step_control((bvx, bvy, bvw), q0 + s * (q_target - q0), grip_target)

    # ------------------------------------------------------------------
    # Shared low-level robot skills (called identically by every plan)
    # ------------------------------------------------------------------
    def wait_seconds(self, duration_s: float, stop_when=None, label: str = "wait_cover") -> bool:
        self.set_action_label(label, speed_hint=1)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(n):
            if self.game.over:
                return False
            if stop_when is not None and (k % 5 == 0) and stop_when():
                return True
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
        return True

    def drive_to(
        self,
        target_xy: tuple[float, float],
        target_yaw: float | None = None,
        allow_street: bool = False,
        dest_name: str = "",
        timeout_s: float = 45.0,
        tol_m: float = 0.04,
        require_hold_supply: str | None = None,
        speed_hint: int = 2,
        direct: bool = False,
        pause_when=None,
        via: list[tuple[float, float]] | None = None,
    ) -> bool:
        """Drive wheeled mobile base along collision-free A* path to (target_xy, target_yaw)."""
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        obs = self._obs_street if allow_street else self._obs_stealth
        if via is not None:
            path = [start_xy] + [tuple(p) for p in via] + [tuple(target_xy)]
        elif direct:
            path = [start_xy, tuple(target_xy)]
        else:
            clr = ROBOT_CLEARANCE_LOADED if self.held_supply is not None else ROBOT_CLEARANCE_FREE
            path = shortest_path_2d(start_xy, target_xy, obs, clearance=clr, step=0.25)
            if path is None:
                path = shortest_path_2d(start_xy, target_xy, obs, clearance=0.38, step=0.25)
            if path is None:
                path = [start_xy, tuple(target_xy)]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        wp_idx = 0
        replans = 0
        prog_t = self.game.seconds
        prog_xy = self.robot_xy()
        while wp_idx < len(waypoints) and not self.game.over and (self.game.seconds - t_start) < timeout_s:
            wp = waypoints[wp_idx]
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.12
            replanned = False
            while not self.game.over and (self.game.seconds - t_start) < timeout_s:
                if require_hold_supply is not None and self.held_supply != require_hold_supply:
                    return False
                rx, ry = self.robot_xy()
                ryaw = self.robot_yaw()
                dx, dy = wp[0] - rx, wp[1] - ry
                dist = math.hypot(dx, dy)
                des_yaw = target_yaw if (is_last and target_yaw is not None and (direct or dist < 0.42)) else math.atan2(dy, dx)
                yaw_err = _wrap_angle(des_yaw - ryaw) if des_yaw is not None else 0.0
                if dist <= wp_tol and (not is_last or target_yaw is None or abs(yaw_err) <= 0.05):
                    break

                # Optional stealth pause while behind cover if stepping forward enters Infected vision
                if pause_when is not None and dist > 0.10:
                    step_look = min(0.85, dist)
                    ahead_xy = (rx + step_look * dx / dist, ry + step_look * dy / dist)
                    if pause_when((rx, ry), ahead_xy):
                        prog_t = self.game.seconds
                        prog_xy = (rx, ry)
                        self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
                        continue

                # Closed-loop A* recovery if local Infected repulsion pushed the rover behind a fence or corner
                if not direct and dist > wp_tol + 0.10 and replans < 4:
                    if math.hypot(rx - prog_xy[0], ry - prog_xy[1]) >= 0.12:
                        prog_t = self.game.seconds
                        prog_xy = (rx, ry)
                    elif (self.game.seconds - prog_t) >= 1.25:
                        clr = ROBOT_CLEARANCE_LOADED if self.held_supply is not None else ROBOT_CLEARANCE_FREE
                        new_path = shortest_path_2d((rx, ry), target_xy, obs, clearance=clr, step=0.25)
                        if new_path is None:
                            new_path = shortest_path_2d((rx, ry), target_xy, obs, clearance=0.38, step=0.25)
                        if new_path is not None and len(new_path) >= 2:
                            waypoints = list(new_path[1:])
                            wp_idx = 0
                            replans += 1
                            prog_t = self.game.seconds
                            prog_xy = (rx, ry)
                            replanned = True
                            break

                loaded = self.held_supply is not None
                cruise = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
                if is_last:
                    spd = min(cruise, max(0.16, 2.5 * dist))
                else:
                    spd = min(cruise, max(0.28, 2.3 * dist))
                if loaded and abs(yaw_err) > 0.75 and dist > 0.18:
                    spd = min(spd, 0.42)
                vx = spd * dx / max(dist, 1e-6)
                vy = spd * dy / max(dist, 1e-6)

                # Local physical obstacle avoidance around the 65 kg Infected cylinder so moving past never clips carried supplies
                ix, iy = self.infected_xy()
                rx_i, ry_i = rx - ix, ry - iy
                d_inf = math.hypot(rx_i, ry_i)
                if d_inf < 1.12 and d_inf > 1e-4:
                    nx_i, ny_i = rx_i / d_inf, ry_i / d_inf
                    rep = (1.12 - d_inf) * 2.6
                    # Add gentle tangential bypass component aligned with heading so robot arcs cleanly around instead of wedging
                    tx_i, ty_i = -ny_i, nx_i
                    if tx_i * dx + ty_i * dy < 0.0:
                        tx_i, ty_i = -tx_i, -ty_i
                    vx += rep * (nx_i + 0.45 * tx_i)
                    vy += rep * (ny_i + 0.45 * ty_i)

                w_lim = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
                vw = float(np.clip(2.5 * yaw_err, -w_lim, w_lim))
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._grip_cmd)
            if not replanned:
                wp_idx += 1

        for _ in range(6):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.07, 0.13)
        if arrived and dest_name:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def open_cottage_door(
        self,
        door_name: str,
        allow_street: bool = False,
        pause_when=None,
    ) -> bool:
        """Drive to a hinged cottage door, grasp its handle by friction, and swing it open past 55 deg."""
        if self.game.over or door_name not in self.door_info:
            return False
        if door_name in self.game.opened_doors:
            return True
        dinfo = self.door_info[door_name]
        cot = dinfo["cottage"]

        self.move_arm_smooth(Q_HOME, 0.04, 0.18)
        ok = self.drive_to(
            tuple(cot["door_stand"]),
            target_yaw=float(cot["door_stand_yaw"]),
            allow_street=allow_street,
            dest_name=f"{door_name}_front",
            tol_m=0.03,
            speed_hint=2,
            pause_when=pause_when,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"open_door:{door_name}", speed_hint=1)
        hx, hy = cot["hinge_pos"]
        ang0 = self.door_angle(door_name)
        handle_p = self.data.site_xpos[dinfo["handle_sid"]].copy()

        # Keep fingers parallel to the door face (yaw = -ang -> joint7 stays centered in [+0.785..-0.775], zero joint7 limit hit)
        R_grab = _gripper_down_mat(-ang0)
        q_pre = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.11]), R_grab, Q_HOME, Q_HOME, steps=65)
        self.move_arm_smooth(q_pre, 0.04, 0.34)
        q_gr = self.solve_ik(handle_p + np.array([0.0, 0.0, -0.010]), R_grab, q_pre, Q_HOME, steps=75)
        self.move_arm_smooth(q_gr, 0.04, 0.36)
        self.move_arm_smooth(q_gr, 0.04, 0.08)
        self.move_arm_smooth(q_gr, 0.0, 0.24)

        # Swing door smoothly outward along its circular hinge arc to 89 deg (1.56 rad > 55 deg threshold)
        q_cur = q_gr.copy()
        for ang in np.linspace(max(0.10, ang0 + 0.10), 1.56, 15):
            if self.game.over:
                break
            wx = hx + DOOR_HANDLE_R * math.cos(ang) - 0.035 * math.sin(ang)
            wy = hy - DOOR_HANDLE_R * math.sin(ang) - 0.035 * math.cos(ang)
            R_arc = _gripper_down_mat(-ang)
            q_cur = self.solve_ik(np.array([wx, wy, DOOR_HANDLE_Z - 0.008], dtype=float), R_arc, q_cur, Q_HOME, steps=42)
            self.move_arm_smooth(q_cur, 0.0, 0.10)

        # Hold briefly past open threshold so Held(0.10 s) confirms, then release and lift cleanly above the 0.56 m door leaf
        self.move_arm_smooth(q_cur, 0.0, 0.14)
        self.move_arm_smooth(q_cur, 0.04, 0.14)
        p_cur = self.data.site_xpos[self.grip_sid].copy()
        p_clear = np.array([float(p_cur[0]), float(p_cur[1]), DOOR_HANDLE_Z + 0.12], dtype=float)
        q_up = self.solve_ik(p_clear, _gripper_down_mat(-1.56), q_cur, Q_HOME, steps=50)
        self.move_arm_smooth(q_up, 0.04, 0.24)
        self.move_arm_smooth(Q_HOME, 0.04, 0.24)
        return door_name in self.game.opened_doors

    def grasp_supply(
        self,
        supply_name: str,
        allow_street: bool = False,
        pause_when=None,
    ) -> bool:
        """Drive to a supply on its cottage shelf, grasp its top handle by pure friction, and lift upright."""
        if self.game.over or supply_name not in self.supply_info:
            return False
        spec = self.supply_info[supply_name]["spec"]
        self.move_arm_smooth(Q_HOME, 0.04, 0.18)

        # Approach cleanly from pre-stand outside the doorway so robot never clips open doors or jambs
        ok_pre = self.drive_to(
            tuple(spec["pre_stand"]),
            target_yaw=float(spec["stand_yaw"]),
            allow_street=allow_street,
            dest_name="",
            tol_m=0.07,
            speed_hint=2,
            pause_when=pause_when,
        )
        if not ok_pre or self.game.over:
            return False
        ok = self.drive_to(
            tuple(spec["stand"]),
            target_yaw=float(spec["stand_yaw"]),
            allow_street=allow_street,
            dest_name=f"{supply_name}_shelf",
            tol_m=0.03,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{supply_name}", speed_hint=1)
        grip_p = self.data.site_xpos[self.supply_info[supply_name]["grip_sid"]].copy()
        syaw = self.supply_yaw(supply_name)
        # Fingers open along supply local X (the thin 32 mm flat sides), aligned to avoid wrist windup
        if math.cos(_wrap_angle(syaw - (self.robot_yaw() - math.pi / 2.0))) < 0.0:
            syaw = _wrap_angle(syaw + math.pi)
        R_grasp = _gripper_down_mat(syaw)

        q_pre = self.solve_ik(grip_p + np.array([0.0, 0.0, 0.14]), R_grasp, Q_HOME, Q_HOME, steps=65)
        self.move_arm_smooth(q_pre, 0.04, 0.34)
        q_gr = self.solve_ik(grip_p + np.array([0.0, 0.0, -0.012]), R_grasp, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_gr, 0.04, 0.36)
        self.move_arm_smooth(q_gr, 0.04, 0.08)
        self.move_arm_smooth(q_gr, 0.0, 0.28)

        # Lift smoothly off the cottage shelf into secure carry pose
        q_lift = self.solve_ik(grip_p + np.array([0.0, 0.0, 0.18]), R_grasp, q_gr, Q_CARRY, steps=65)
        self.move_arm_smooth(q_lift, 0.0, 0.34)
        self.move_arm_smooth(Q_CARRY, 0.0, 0.30)

        # Back cleanly out of the cottage porch doorway before turning
        if self.held_supply == supply_name and not self.game.over:
            self.drive_to(
                tuple(spec["pre_stand"]),
                target_yaw=float(spec["stand_yaw"]),
                allow_street=allow_street,
                dest_name="",
                tol_m=0.07,
                require_hold_supply=supply_name,
                speed_hint=1,
                direct=True,
            )
        return self.held_supply == supply_name

    def pack_supply(
        self,
        slot_index: int,
        allow_street: bool = False,
        pause_when=None,
    ) -> bool:
        """Carry held supply to the treeline Extraction Stash Crate, align upright in slot_index, and release."""
        supply_name = self.held_supply
        if self.game.over or supply_name is None:
            return False
        slots = self.layout["stash_crate"]["slots"]
        slot = slots[int(slot_index) % len(slots)]

        ok = self.drive_to(
            tuple(slot["stand"]),
            target_yaw=float(slot["stand_yaw"]),
            allow_street=allow_street,
            dest_name=f"stash_slot_{slot['index']}",
            tol_m=0.03,
            require_hold_supply=supply_name,
            speed_hint=2,
            pause_when=pause_when,
        )
        if not ok or self.game.over or self.held_supply != supply_name:
            return False

        self.set_action_label(f"pack:{supply_name}", speed_hint=1)
        sx, sy, sz = slot["pos"]
        # Align fingers along world X (matching joint7=+0.785 at stand_yaw=-pi/2 with zero wrist spin)
        R_pack = _gripper_down_mat(math.pi)
        p_cur = self.data.site_xpos[self.grip_sid].copy()
        p_above = np.array([sx, sy, max(0.62, float(p_cur[2]))], dtype=float)
        # Seat gently onto the crate deck (grasped handle sits ~0.196 m above flat supply base)
        p_seat = np.array([sx, sy, sz + 0.205], dtype=float)

        q_cur = self._arm_q_cmd.copy()
        for frac in (0.5, 1.0):
            if self.game.over:
                break
            q_cur = self.solve_ik(p_cur + frac * (p_above - p_cur), R_pack, q_cur, Q_CARRY, steps=45)
            self.move_arm_smooth(q_cur, 0.0, 0.18)
        for frac in (0.33, 0.67, 1.0):
            if self.game.over:
                break
            q_cur = self.solve_ik(p_above + frac * (p_seat - p_above), R_pack, q_cur, Q_HOME, steps=48)
            self.move_arm_smooth(q_cur, 0.0, 0.18)

        # Brief settle hold so flat supply base rests squarely on deck before opening parallel jaws
        self.move_arm_smooth(q_cur, 0.0, 0.10)
        self.move_arm_smooth(q_cur, 0.04, 0.20)
        q_ret = self.solve_ik(p_above, R_pack, q_cur, Q_HOME, steps=50)
        self.move_arm_smooth(q_ret, 0.04, 0.24)
        self.move_arm_smooth(Q_HOME, 0.04, 0.20)

        t0 = self.game.seconds
        while not self.game.over and supply_name not in self.game.packed_supplies and (self.game.seconds - t0) < 0.65:
            self.step_control((0.0, 0.0, 0.0), Q_HOME, 0.04)
        return supply_name in self.game.packed_supplies

    def drop_outside_stash(
        self,
        drop_xy: tuple[float, float],
        allow_street: bool = False,
        pause_when=None,
    ) -> bool:
        """Drive near the treeline perimeter outside the Extraction Stash Crate and release the held supply loosely."""
        supply_name = self.held_supply
        if self.game.over or supply_name is None:
            return False
        ok = self.drive_to(
            tuple(drop_xy),
            target_yaw=None,
            allow_street=allow_street,
            dest_name="stash_apron",
            tol_m=0.14,
            require_hold_supply=supply_name,
            speed_hint=2,
            pause_when=pause_when,
        )
        if not ok or self.game.over or self.held_supply != supply_name:
            return False

        self.set_action_label(f"loose_drop:{supply_name}", speed_hint=1)
        # Immediately release fingers in carry pose without slow crate alignment or lowering
        self.move_arm_smooth(self._arm_q_cmd, 0.04, 0.14)
        self.wait_seconds(0.30, label="drop_settle")
        self.move_arm_smooth(Q_HOME, 0.04, 0.14)
        return True
