"""MuJoCo runtime simulation, physical detectors, Infected controller, and shared robot skills
for the Stanford TidyBot (native holonomic base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 gripper).

Imported ONLY inside env/trial.py:run() and env/agent.py so pure-Python checks
and scan_layouts.py work with zero simulator dependencies.
"""

import gzip
import json
import math
import pathlib

import mujoco
import numpy as np

from env.detect import (
    Held,
    PourMonitor,
    ThrowMonitor,
    heard,
    line_of_sight_blocked,
    seen,
)
from env.layout import (
    compute_can_stand_pose,
    infected_patrol_pose,
    occluder_boxes,
    point_clear,
    shortest_path_2d,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

# Stanford TidyBot: Kinova Gen3 (7-DOF) + Robotiq 2F-85 parallel gripper (1 actuator)
ARM_JNAMES = [
    "tb_joint_1",
    "tb_joint_2",
    "tb_joint_3",
    "tb_joint_4",
    "tb_joint_5",
    "tb_joint_6",
    "tb_joint_7",
]
ARM_ANAMES = list(ARM_JNAMES)
CONTINUOUS_IDX = (0, 2, 4, 6)
GRIP_ANAME = "tb_fingers_actuator"
GRIP_OPEN = 0.0
GRIP_CLOSE = 255.0

# Symmetric planar elbow-up configurations (grip_site pointing straight down, pads open along +-X_robot)
Q_HOME = np.array([0.0, 0.4276, math.pi, -1.5756, 0.0, -1.1384, 0.0], dtype=float)
Q_CARRY = np.array([0.0, 0.2292, math.pi, -1.5945, 0.0, -1.3179, 0.0], dtype=float)

# Robot mobile base physical limits (identical to Robot 1 & Robot 2 for fair cross-robot comparison)
BASE_MAX_SPEED_FREE = 1.42
BASE_MAX_SPEED_LOADED = 1.15
BASE_MAX_YAW_FREE = 1.90
BASE_MAX_YAW_LOADED = 1.15
BASE_MAX_ACCEL = 2.9
BASE_MAX_ANG_ACCEL = 3.2

INFECTED_CHASE_SPEED = 1.65
INFECTED_YAW_RATE = 3.4


def _wrap_angle(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def _hand_down_mat(yaw, pitch=0.0):
    """Right-handed SO(3) grip_site frame: +Z straight down (-Z), pads open along +-X rotated by `yaw`."""
    return _rot_z(yaw) @ _rot_y(pitch) @ np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]])


class ScavengeEnv:
    """Interactive MuJoCo simulation of Left 4 Dead 2 Scavenge generator fueling (Stanford TidyBot)."""

    def __init__(self, layout, game, record_path=None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_static = static_obstacles(layout, include_crates=True)
        self._obs_no_crates = static_obstacles(layout, include_crates=False)
        self._occluders = occluder_boxes(layout)

        # Detectors (fed every control step from physics state)
        self._grasp_held = {c["name"]: Held(start_s=0.05, end_s=0.08) for c in layout["cans"]}
        self._pour_monitors = {
            c["name"]: PourMonitor(
                need_s=game.number["pour_duration_s"],
                tilt_min_deg=game.number["pour_tilt_min_deg"],
            )
            for c in layout["cans"]
        }
        self._throw_monitors = {
            c["name"]: ThrowMonitor(min_horiz_speed_mps=game.number["throw_speed_mps"])
            for c in layout["cans"]
        }
        self._lever_held = Held(start_s=0.12, end_s=0.10)
        self._detect_held = Held(start_s=0.16, end_s=0.10)
        self._strike_held = Held(start_s=0.18, end_s=0.06)
        self._barricade_held = Held(start_s=2.0, end_s=0.25)

        # Runtime state
        self.held_can = None
        self.pouring_can = None
        self._current_action = "idle"
        self._speed_hint = 1
        self._base_vel_cmd = np.zeros(3, dtype=float)
        self._arm_q_cmd = Q_HOME.copy()
        self._grip_cmd = GRIP_OPEN
        self._stun_timer = 0.0
        self._strike_cooldown = 0.0
        self._since_strike = 99.0
        self._unseen_chase_s = 0.0
        self._prev_inf_dist = 99.0
        self._inf_stalled_s = 0.0
        self._spent_slot = 0
        self._step_count = 0
        self._barricade_logged = False
        self._renderer_cache = {}

        # Optional 20 Hz full-state recording
        self._record_fp = None
        self._last_rec_event_idx = 0
        self._record_path = pathlib.Path(record_path) if record_path else None
        if self._record_path is not None:
            self._record_path.parent.mkdir(parents=True, exist_ok=True)
            self._record_fp = gzip.open(self._record_path, "wt", encoding="utf-8")

        self.reset()

    def _bind_ids(self):
        m = self.model
        obj = mujoco.mjtObj
        self._jnt = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_JOINT, name)
        self._body = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_BODY, name)
        self._site = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_SITE, name)
        self._geom = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_GEOM, name)
        self._act = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_ACTUATOR, name)
        self._mat = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_MATERIAL, name)

        self.base_jids = [self._jnt("base_x"), self._jnt("base_y"), self._jnt("base_yaw")]
        self.base_qadr = [m.jnt_qposadr[j] for j in self.base_jids]
        self.base_dadr = [m.jnt_dofadr[j] for j in self.base_jids]
        self.base_aids = [self._act("act_base_x"), self._act("act_base_y"), self._act("act_base_yaw")]

        self.inf_jids = [self._jnt("inf_x"), self._jnt("inf_y"), self._jnt("inf_yaw")]
        self.inf_qadr = [m.jnt_qposadr[j] for j in self.inf_jids]
        self.inf_dadr = [m.jnt_dofadr[j] for j in self.inf_jids]
        self.inf_aids = [self._act("act_inf_x"), self._act("act_inf_y"), self._act("act_inf_yaw")]
        self.inf_bid = self._body("infected")
        self.inf_eye_sid = self._site("infected_eye")

        # 7-DOF Kinova Gen3 arm joints and actuators (indices 0,2,4,6 are continuous; 1,3,5 are limited)
        self.arm_jids = [self._jnt(n) for n in ARM_JNAMES]
        self.arm_qadr = [m.jnt_qposadr[j] for j in self.arm_jids]
        self.arm_dadr = [m.jnt_dofadr[j] for j in self.arm_jids]
        self.arm_aids = [self._act(n) for n in ARM_ANAMES]
        self.arm_limited = [bool(m.jnt_limited[j]) for j in self.arm_jids]
        self.arm_lo = np.array([m.jnt_range[j, 0] + 0.02 if m.jnt_limited[j] else -1e9 for j in self.arm_jids])
        self.arm_hi = np.array([m.jnt_range[j, 1] - 0.02 if m.jnt_limited[j] else 1e9 for j in self.arm_jids])

        # Robotiq 2F-85 parallel gripper actuator & bilateral silicone pad geoms
        self.grip_aid = self._act(GRIP_ANAME)
        self.grip_sid = self._site("grip_site")
        self.robot_bid = self._body("robot_base")
        self.left_pad_gid = self._geom("tb_left_pad1")
        self.right_pad_gid = self._geom("tb_right_pad1")

        # Robot body & bilateral pad geom sets for real contact detection & ray-cast filtering
        self.robot_bids = set()
        for b in range(m.nbody):
            cur = b
            while cur > 0:
                if cur == self.robot_bid:
                    self.robot_bids.add(b)
                    break
                cur = int(m.body_parentid[cur])

        self.left_pad_gids = {
            g for g in range(m.ngeom)
            if mujoco.mj_id2name(m, obj.mjOBJ_BODY, int(m.geom_bodyid[g])) == "tb_left_pad"
            and m.geom_contype[g] > 0
        }
        self.right_pad_gids = {
            g for g in range(m.ngeom)
            if mujoco.mj_id2name(m, obj.mjOBJ_BODY, int(m.geom_bodyid[g])) == "tb_right_pad"
            and m.geom_contype[g] > 0
        }

        self.funnel_sid = self._site("gen_funnel")
        self.lever_jid = self._jnt("lever_hinge")
        self.lever_qadr = m.jnt_qposadr[self.lever_jid]
        self.lever_sid = self._site("lever_tip")

        self.can_info = {}
        for can in self.layout["cans"]:
            name = can["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.can_info[name] = {
                "bid": bid,
                "qadr": m.jnt_qposadr[jid],
                "dadr": m.jnt_dofadr[jid],
                "gids": gids,
                "spout_sid": self._site(f"{name}_spout"),
                "handle_sid": self._site(f"{name}_handle"),
            }

        self.crate_info = {}
        for crate in self.layout["crates"]:
            name = crate["name"]
            bid = self._body(name)
            self.crate_info[name] = {"bid": bid, "init_pos": tuple(crate["pos"])}

        # Visual material IDs for dynamic LED & Infected alert cone tinting
        self._mat_led_idle = self._mat("led_idle")
        self._mat_led_pour = self._mat("led_pouring")
        self._mat_cone_patrol = self._mat("cone_patrol")
        self._mat_cone_alert = self._mat("cone_alert")
        self._gen_led_gids = [self._geom("gen_status_ring"), self._geom("gen_beacon_lamp")]
        self._inf_cone_gids = [
            g for g in range(m.ngeom)
            if (mujoco.mj_id2name(m, obj.mjOBJ_GEOM, g) or "").startswith(("inf_cone_", "inf_arc_", "inf_status_ring"))
        ]

    def reset(self):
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
        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        d.ctrl[self.grip_aid] = GRIP_OPEN
        mujoco.mj_forward(m, d)

        # Brief settle (0.04 s) with zero base velocity so all contacts equilibrate cleanly
        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

        self.start_state = {
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "infected": [round(float(d.qpos[a]), 3) for a in self.inf_qadr],
            "generator": [round(v, 3) for v in self.layout["generator"]["pos"]],
            "cans": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in self.can_info.items()
            },
            "patrol_phase": self.layout["patrol"]["phase"],
            "patrol_dir": self.layout["patrol"]["direction"],
        }
        self._write_record_frame()
        return self.start_state

    def close(self):
        if self._record_fp is not None:
            self._record_fp.close()
            self._record_fp = None
        for r in self._renderer_cache.values():
            r.close()
        self._renderer_cache.clear()

    # ------------------------------------------------------------------
    # State readers & joint helpers
    # ------------------------------------------------------------------
    def robot_xy(self):
        return (float(self.data.qpos[self.base_qadr[0]]), float(self.data.qpos[self.base_qadr[1]]))

    def robot_yaw(self):
        return float(self.data.qpos[self.base_qadr[2]])

    def robot_speed(self):
        return math.hypot(float(self.data.qvel[self.base_dadr[0]]), float(self.data.qvel[self.base_dadr[1]]))

    def finger_gap_m(self):
        """Physical inner silicone-pad opening between tb_left_pad and tb_right_pad in meters."""
        lp = self.data.geom_xpos[self.left_pad_gid]
        rp = self.data.geom_xpos[self.right_pad_gid]
        return max(0.0, float(np.linalg.norm(lp - rp)) - 0.008)

    def _unwrap_continuous(self, q_target, q_ref=None):
        """Unwrap continuous joints (tb_joint_{1,3,5,7}) onto the shortest branch from `q_ref`."""
        ref = self._arm_q_cmd if q_ref is None else np.asarray(q_ref, dtype=float)
        q = np.asarray(q_target, dtype=float).copy()
        for i in CONTINUOUS_IDX:
            q[i] = ref[i] + _wrap_angle(q[i] - ref[i])
        return q

    def _clip_arm_q(self, q):
        out = np.asarray(q, dtype=float).copy()
        for i, lim in enumerate(self.arm_limited):
            if lim:
                out[i] = float(np.clip(out[i], self.arm_lo[i], self.arm_hi[i]))
        return out

    def infected_xy(self):
        return (float(self.data.qpos[self.inf_qadr[0]]), float(self.data.qpos[self.inf_qadr[1]]))

    def infected_yaw(self):
        return float(self.data.qpos[self.inf_qadr[2]])

    def can_pos(self, name):
        return self.data.xpos[self.can_info[name]["bid"]].copy()

    def can_yaw(self, name):
        R = self.data.xmat[self.can_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def can_tilt_deg(self, name):
        z_world = float(self.data.xmat[self.can_info[name]["bid"]].reshape(3, 3)[2, 2])
        return math.degrees(math.acos(max(-1.0, min(1.0, z_world))))

    def unpoured_cans(self):
        return [c["name"] for c in self.layout["cans"] if c["name"] not in self.game.poured_cans]

    def set_action_label(self, label, speed_hint=1):
        self._current_action = str(label)
        self._speed_hint = int(speed_hint)

    def render_camera(self, camera_name="main_cam", width=1280, height=720):
        key = (width, height)
        if key not in self._renderer_cache:
            self._renderer_cache[key] = mujoco.Renderer(self.model, height=height, width=width)
        renderer = self._renderer_cache[key]
        renderer.update_scene(self.data, camera=camera_name)
        return renderer.render()

    # ------------------------------------------------------------------
    # Sight, hearing, and patrol safety prediction
    # ------------------------------------------------------------------
    def _infected_sees_robot(self):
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

    def is_point_safe_at(self, pt_xy, t, moving=True, extra_margin=0.45):
        """Predict whether `pt_xy` is unseen and unheard by the patrolling Infected at time `t`."""
        body_xy, facing = infected_patrol_pose(self.layout, t)
        eye = (body_xy[0] + 0.22 * facing[0], body_xy[1] + 0.22 * facing[1])
        reach = float(self.game.number["sight_reach_m"]) + extra_margin
        half_deg = float(self.game.number["sight_half_angle_deg"]) + 5.0
        blocked = line_of_sight_blocked(eye, pt_xy, self._occluders)
        if not blocked:
            if seen(eye, facing, pt_xy, reach, half_deg, blocked=False):
                return False
            _, f_prev = infected_patrol_pose(self.layout, max(0.0, t - 0.55))
            _, f_next = infected_patrol_pose(self.layout, t + 0.55)
            bx = f_prev[0] + facing[0] + f_next[0]
            by = f_prev[1] + facing[1] + f_next[1]
            if math.hypot(bx, by) > 1e-3 and seen(eye, (bx, by), pt_xy, reach, half_deg, blocked=False):
                return False
        hear_r = float(self.game.number["hearing_radius_m"]) + (extra_margin if moving else 0.0)
        if moving and math.hypot(pt_xy[0] - body_xy[0], pt_xy[1] - body_xy[1]) <= hear_r:
            return False
        return True

    def is_window_safe(self, check_pts, duration_s, moving=True, dt_sample=0.35, extra_margin=0.28):
        """True if all `check_pts` stay unseen & unheard for the next `duration_s` seconds."""
        if self.game.infected_state != "patrol":
            return False
        t0 = self.game.seconds
        steps = max(2, int(math.ceil(duration_s / dt_sample)))
        for k in range(steps + 1):
            tk = t0 + k * (duration_s / steps)
            for pt in check_pts:
                if not self.is_point_safe_at(pt, tk, moving=moving, extra_margin=extra_margin):
                    return False
        return True

    def is_schedule_safe(self, schedule, moving=True, dt_sample=0.35, extra_margin=0.28):
        """True if each (pt_xy, t_start_rel, t_end_rel) stays unseen & unheard over its occupied interval."""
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

    # ------------------------------------------------------------------
    # Patrolling / Chasing Infected physics actuator
    # ------------------------------------------------------------------
    def _compute_infected_vel(self):
        ix, iy = self.infected_xy()
        iyaw = self.infected_yaw()
        rx, ry = self.robot_xy()
        state = self.game.infected_state

        if state == "alert":
            des_yaw = math.atan2(ry - iy, rx - ix)
            vyaw = float(np.clip(3.2 * _wrap_angle(des_yaw - iyaw), -INFECTED_YAW_RATE, INFECTED_YAW_RATE))
            return 0.0, 0.0, vyaw

        if state == "chase":
            path = shortest_path_2d((ix, iy), (rx, ry), self._obs_no_crates, clearance=0.34, step=0.30)
            tgt = path[1] if path and len(path) >= 2 else (rx, ry)
            dx, dy = tgt[0] - ix, tgt[1] - iy
            dist = math.hypot(dx, dy)
            if dist > 0.05:
                vx = INFECTED_CHASE_SPEED * dx / dist
                vy = INFECTED_CHASE_SPEED * dy / dist
                des_yaw = math.atan2(ry - iy, rx - ix) if math.hypot(rx - ix, ry - iy) < 1.5 else math.atan2(dy, dx)
            else:
                vx, vy = 0.0, 0.0
                des_yaw = math.atan2(ry - iy, rx - ix)
            vyaw = float(np.clip(3.2 * _wrap_angle(des_yaw - iyaw), -INFECTED_YAW_RATE, INFECTED_YAW_RATE))
            return vx, vy, vyaw

        (tx, ty), (fx, fy) = infected_patrol_pose(self.layout, self.game.seconds)
        dx, dy = tx - ix, ty - iy
        err = math.hypot(dx, dy)
        pspd = float(self.layout["patrol"]["speed"])
        if err > 0.75:
            path = shortest_path_2d((ix, iy), (tx, ty), self._obs_no_crates, clearance=0.34, step=0.30)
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
        vyaw = float(np.clip(3.2 * _wrap_angle(des_yaw - iyaw), -INFECTED_YAW_RATE, INFECTED_YAW_RATE))
        return vx, vy, vyaw

    # ------------------------------------------------------------------
    # Core physics step + detectors + recording
    # ------------------------------------------------------------------
    def step_control(self, base_vel_des, arm_q_des, grip_des):
        """Advance simulation by one control step (0.01 s = 5 physics steps of 0.002 s)."""
        if self.game.over:
            return

        # Enforce stun freeze & forced Robotiq 2F-85 open release on Infected melee strike
        if self._stun_timer > 0.0:
            self._stun_timer = max(0.0, self._stun_timer - DT_CTRL)
            base_vel_des = (0.0, 0.0, 0.0)
            grip_des = GRIP_OPEN
        if self._strike_cooldown > 0.0:
            self._strike_cooldown = max(0.0, self._strike_cooldown - DT_CTRL)
        self._since_strike += DT_CTRL

        loaded = self.held_can is not None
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

        self._arm_q_cmd = self._clip_arm_q(arm_q_des)
        self._grip_cmd = float(np.clip(float(grip_des), GRIP_OPEN, GRIP_CLOSE))

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        ivx, ivy, ivw = self._compute_infected_vel()
        self.data.ctrl[self.inf_aids[0]] = ivx
        self.data.ctrl[self.inf_aids[1]] = ivy
        self.data.ctrl[self.inf_aids[2]] = ivw
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        self.data.ctrl[self.grip_aid] = self._grip_cmd

        for _ in range(SUBSTEPS):
            mujoco.mj_step(self.model, self.data)

        self._run_detectors()
        self._update_visual_indicators()
        self.game.tick(DT_CTRL)
        self._step_count += 1
        if self._step_count % 5 == 0 or self.game.over:
            self._write_record_frame()

    def _run_detectors(self):
        d = self.data
        # 1. Real bilateral Robotiq 2F-85 silicone-pad contact grasp detection (left AND right, ZERO welds!)
        left_con = {}
        right_con = {}
        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)
            for name, info in self.can_info.items():
                if (g1 in self.left_pad_gids and g2 in info["gids"]) or (
                    g2 in self.left_pad_gids and g1 in info["gids"]
                ):
                    left_con[name] = left_con.get(name, 0) + 1
                if (g1 in self.right_pad_gids and g2 in info["gids"]) or (
                    g2 in self.right_pad_gids and g1 in info["gids"]
                ):
                    right_con[name] = right_con.get(name, 0) + 1

        held_now = None
        hand_closed = self._grip_cmd > 60.0 and self.finger_gap_m() < 0.072
        for name, info in self.can_info.items():
            can_z = float(d.xpos[info["bid"], 2])
            grasped = (
                left_con.get(name, 0) >= 1
                and right_con.get(name, 0) >= 1
                and can_z > 0.032
                and hand_closed
            )
            change = self._grasp_held[name].step(DT_CTRL, grasped)
            if change == "began":
                self.game.happen("can_picked_up", can=name)
            elif change == "ended":
                self.game.happen("can_dropped", can=name)
            if self._grasp_held[name].on:
                held_now = name
        self.held_can = held_now

        # 2. Continuous spout-over-funnel pour detector & throw detector & off-enforcement apron check
        funnel_p = d.site_xpos[self.funnel_sid]
        gx, gy = self.layout["generator"]["pos"]
        active_pour = None
        for name, info in self.can_info.items():
            if name in self.game.poured_cans:
                continue
            vel = d.qvel[info["dadr"] : info["dadr"] + 3]
            throw_spd = self._throw_monitors[name].step(
                DT_CTRL,
                held=(self.held_can == name),
                velocity_xyz=(float(vel[0]), float(vel[1]), float(vel[2])),
                stun_active=(self._stun_timer > 0.0 or self._since_strike < 0.55),
            )
            if throw_spd > 0.0:
                self.game.happen("can_thrown", can=name, speed_mps=throw_spd)

            sp = d.site_xpos[info["spout_sid"]]
            in_funnel = (
                abs(float(sp[0] - funnel_p[0])) <= 0.17
                and abs(float(sp[1] - funnel_p[1])) <= 0.17
                and -0.10 <= float(sp[2] - funnel_p[2]) <= 0.28
            )
            tilt_deg = self.can_tilt_deg(name)
            ev = self._pour_monitors[name].step(DT_CTRL, self.held_can == name, in_funnel, tilt_deg)
            if ev == "started":
                self.game.happen("pour_started", can=name)
            elif ev == "interrupted":
                self.game.happen("pour_interrupted", can=name)
            elif ev == "completed":
                self.game.happen("can_poured", can=name)
            if self._pour_monitors[name].active:
                active_pour = name

            if "pour_and_lock_enforcement" in self.game.off and self.held_can != name:
                cp = d.xpos[info["bid"]]
                if abs(float(cp[0]) - gx) <= 1.50 and (gy - 1.75) <= float(cp[1]) <= (gy + 0.25) and float(cp[2]) < 0.10:
                    self.game.happen("can_apron_delivered", can=name)
        self.pouring_can = active_pour

        # 3. Hinged generator starter lever detector
        lever_ang = float(d.qpos[self.lever_qadr])
        lev_ev = self._lever_held.step(DT_CTRL, lever_ang >= float(self.game.number["lever_trigger_rad"]))
        if lev_ev == "began":
            self.game.happen("lever_pulled", angle_rad=round(lever_ang, 3))

        # 4. Patrolling Infected sight, hearing, chase, and melee strike detectors
        if "infected_awareness" not in self.game.off and not self.game.over:
            inf_xy = self.infected_xy()
            rob_xy = self.robot_xy()
            rob_spd = self.robot_speed()
            sees = self._infected_sees_robot()
            hears = heard(
                inf_xy,
                rob_xy,
                rob_spd,
                float(self.game.number["hearing_radius_m"]),
                float(self.game.number["noise_speed_mps"]),
            )
            detected = sees or hears
            det_ev = self._detect_held.step(DT_CTRL, detected)
            if self.game.infected_state == "patrol" and (det_ev == "began" or self._detect_held.on):
                self.game.happen("infected_alert", reason="sight" if sees else "hearing")
                self._unseen_chase_s = 0.0
            elif self.game.infected_state == "chase":
                dist = math.hypot(rob_xy[0] - inf_xy[0], rob_xy[1] - inf_xy[1])
                if detected or dist < 2.2:
                    self._unseen_chase_s = 0.0
                else:
                    self._unseen_chase_s += DT_CTRL
                    if self._unseen_chase_s >= float(self.game.number["chase_forget_s"]):
                        self.game.happen("infected_patrol_resumed")
                        self._unseen_chase_s = 0.0

                if dist < self._prev_inf_dist - 0.004:
                    self._inf_stalled_s = 0.0
                else:
                    self._inf_stalled_s += DT_CTRL
                self._prev_inf_dist = dist

                in_strike = dist <= 1.02 or (dist <= 1.35 and self._inf_stalled_s >= 0.35)
                strike_ready = self._strike_cooldown <= 0.0
                st_ev = self._strike_held.step(DT_CTRL, in_strike and strike_ready)
                if st_ev == "began":
                    dropped = self.held_can or ""
                    self.game.happen("infected_strike", can_dropped=dropped)
                    self._stun_timer = float(self.game.number["strike_stun_s"])
                    self._strike_cooldown = float(self.game.number["strike_cooldown_s"])
                    self._since_strike = 0.0
                    self._inf_stalled_s = 0.0

        # 5. Patrol barricade detector
        if not self._barricade_logged and self.game.infected_state == "patrol":
            inf_xy = self.infected_xy()
            inf_spd = math.hypot(float(d.qvel[self.inf_dadr[0]]), float(d.qvel[self.inf_dadr[1]]))
            blocked_by = None
            for cname, cinfo in self.crate_info.items():
                cp = d.xpos[cinfo["bid"]]
                moved = math.hypot(float(cp[0]) - cinfo["init_pos"][0], float(cp[1]) - cinfo["init_pos"][1])
                if moved > 0.65 and math.hypot(float(cp[0]) - inf_xy[0], float(cp[1]) - inf_xy[1]) < 0.95 and inf_spd < 0.08:
                    blocked_by = cname
                    break
            if self._barricade_held.step(DT_CTRL, blocked_by is not None) == "began":
                self._barricade_logged = True
                self.game.happen("patrol_barricaded", prop=blocked_by)

    def _update_visual_indicators(self):
        led_mat = self._mat_led_pour if (self.pouring_can or self.game.generator_started) else self._mat_led_idle
        for gid in self._gen_led_gids:
            if gid >= 0:
                self.model.geom_matid[gid] = led_mat
        cone_mat = self._mat_cone_patrol if self.game.infected_state == "patrol" else self._mat_cone_alert
        for gid in self._inf_cone_gids:
            if gid >= 0:
                self.model.geom_matid[gid] = cone_mat

    def _write_record_frame(self):
        if self._record_fp is None:
            return
        m, d = self.model, self.data
        pour_prog = 0.0
        if self.pouring_can and self.pouring_can in self._pour_monitors:
            pm = self._pour_monitors[self.pouring_can]
            pour_prog = round(pm.progress_s / max(pm.need_s, 1e-6), 3)
        contacts = sorted({
            tuple(sorted((
                mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[int(d.contact[i].geom1)])) or "world",
                mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[int(d.contact[i].geom2)])) or "world",
            )))
            for i in range(d.ncon)
        })
        cameras = {}
        for cam_name in ("main_cam", "wrist_cam"):
            cid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_CAMERA, cam_name)
            if cid >= 0:
                cameras[cam_name] = {
                    "pos": [round(float(v), 3) for v in d.cam_xpos[cid]],
                    "mat": [round(float(v), 3) for v in d.cam_xmat[cid]],
                }
        new_events = self.game.events[self._last_rec_event_idx :]
        self._last_rec_event_idx = len(self.game.events)
        rec = {
            "t": round(self.game.seconds, 3),
            "qpos": [round(float(v), 4) for v in d.qpos],
            "qvel": [round(float(v), 3) for v in d.qvel],
            "cameras": cameras,
            "held_can": self.held_can,
            "pouring_can": self.pouring_can,
            "pour_progress": pour_prog,
            "contacts": [list(pair) for pair in contacts],
            "infected_state": self.game.infected_state,
            "health": self.game.health,
            "clock_s": round(self.game.clock_s, 2),
            "cans_poured": self.game.cans_poured,
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
            "events": new_events,
            "action": self._current_action,
            "speed_hint": self._speed_hint,
        }
        self._record_fp.write(json.dumps(rec) + "\n")

    # ------------------------------------------------------------------
    # Inverse kinematics & smooth joint interpolation
    # ------------------------------------------------------------------
    def solve_ik(self, target_pos, target_mat, q_init=None, steps=120, base_pose=None):
        """Damped least-squares 7-DOF Kinova Gen3 IK using mj_fwdPosition and shortest-branch unwrapping."""
        m, d = self.model, self.data
        dtmp = self._ik_data
        dtmp.qpos[:] = d.qpos[:]
        if base_pose is not None:
            rx_cur, ry_cur = self.robot_xy()
            dtmp.qpos[self.base_qadr[0]] += float(base_pose[0]) - rx_cur
            dtmp.qpos[self.base_qadr[1]] += float(base_pose[1]) - ry_cur
            dtmp.qpos[self.base_qadr[2]] += _wrap_angle(float(base_pose[2]) - self.robot_yaw())
        q_seed = np.array([d.qpos[a] for a in self.arm_qadr]) if q_init is None else np.array(q_init, dtype=float)
        q = q_seed.copy()
        jacp = np.zeros((3, m.nv))
        jacr = np.zeros((3, m.nv))
        for _ in range(steps):
            for adr, val in zip(self.arm_qadr, q):
                dtmp.qpos[adr] = val
            mujoco.mj_fwdPosition(m, dtmp)
            ep = target_pos - dtmp.site_xpos[self.grip_sid]
            Re = target_mat @ dtmp.site_xmat[self.grip_sid].reshape(3, 3).T
            er = 0.5 * np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]])
            if np.linalg.norm(ep) < 3e-4 and np.linalg.norm(er) < 1.5e-3:
                break
            mujoco.mj_jacSite(m, dtmp, jacp, jacr, self.grip_sid)
            J = np.vstack([jacp[:, self.arm_dadr], jacr[:, self.arm_dadr]])
            dq = J.T @ np.linalg.solve(J @ J.T + 0.002 * np.eye(6), np.concatenate([ep, 0.9 * er]))
            q = self._clip_arm_q(q + np.clip(dq, -0.25, 0.25))
        return self._unwrap_continuous(q, q_ref=q_seed)

    def _base_hold_vel(self, hold_base):
        bx, by, byaw = hold_base
        rx, ry = self.robot_xy()
        ryaw = self.robot_yaw()
        vx = float(np.clip(4.0 * (bx - rx), -0.35, 0.35))
        vy = float(np.clip(4.0 * (by - ry), -0.35, 0.35))
        vw = float(np.clip(4.0 * _wrap_angle(byaw - ryaw), -0.55, 0.55))
        return (vx, vy, vw)

    def move_arm_smooth(self, q_target, grip_target, duration_s, base_vel=(0.0, 0.0, 0.0), hold_base=None):
        q0 = self._arm_q_cmd.copy()
        q1 = self._unwrap_continuous(self._clip_arm_q(q_target), q_ref=q0)
        g0 = float(self._grip_cmd)
        g1 = float(np.clip(float(grip_target), GRIP_OPEN, GRIP_CLOSE))
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            bv = self._base_hold_vel(hold_base) if hold_base is not None else base_vel
            self.step_control(bv, q0 + s * (q1 - q0), g0 + s * (g1 - g0))

    # ------------------------------------------------------------------
    # Shared low-level robot skills (called identically by all plans!)
    # ------------------------------------------------------------------
    def wait_seconds(self, duration_s, stop_when=None, label="wait_cover"):
        """Hold base stationary behind cover while advancing physics."""
        self.set_action_label(label, speed_hint=1)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for _ in range(n):
            if self.game.over:
                return False
            if stop_when is not None and stop_when():
                return True
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
        return True

    def _floor_can_obstacles(self, target_can=None, unpoured_only=False):
        obs = []
        for name in self.can_info:
            if name == self.held_can:
                continue
            if unpoured_only and name in self.game.poured_cans:
                continue
            cp = self.can_pos(name)
            if float(cp[2]) < 0.30:
                rad = 0.09 if name == target_can else 0.16
                obs.append(((float(cp[0]) - rad, float(cp[1]) - rad), (float(cp[0]) + rad, float(cp[1]) + rad)))
        return obs

    def drive_to(
        self,
        target_xy,
        target_yaw=None,
        allow_central=True,
        dest_name="",
        timeout_s=36.0,
        tol_m=0.05,
        require_hold_can=None,
        speed_hint=2,
        pause_when=None,
        avoid_cans=True,
        target_can=None,
    ):
        """Drive mobile base along collision-free A* waypoints to (target_xy, target_yaw)."""
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        avoid_box = None
        if not allow_central:
            if abs(float(target_xy[0])) >= 2.85 or float(target_xy[1]) <= -3.20:
                avoid_box = ((-2.55, -2.95), (2.55, 4.90))
            else:
                avoid_box = ((-2.55, -2.95), (2.55, 2.05))
        start_xy = self.robot_xy()
        if avoid_cans == "unpoured":
            can_obs = self._floor_can_obstacles(target_can=target_can, unpoured_only=True)
        elif avoid_cans:
            can_obs = self._floor_can_obstacles(target_can=target_can, unpoured_only=False)
        else:
            can_obs = []
        obs_plan = list(self._obs_static) + can_obs
        clr = 0.54 if self.held_can is not None else (0.42 if target_can else 0.50)
        path = shortest_path_2d(start_xy, target_xy, obs_plan, clearance=clr, step=0.25, avoid_box=avoid_box)
        if path is None:
            path = shortest_path_2d(start_xy, target_xy, obs_plan, clearance=0.44, step=0.25, avoid_box=avoid_box)
        if path is None:
            path = shortest_path_2d(start_xy, target_xy, obs_plan, clearance=0.38, step=0.25, avoid_box=avoid_box)
        if path is None:
            path = shortest_path_2d(start_xy, target_xy, self._obs_static, clearance=0.44, step=0.25, avoid_box=avoid_box)
        if path is None:
            path = shortest_path_2d(start_xy, target_xy, self._obs_static, clearance=0.38, step=0.25, avoid_box=None)
        if path is None:
            path = [start_xy, tuple(target_xy)]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        replans = 0
        wp_idx = 0
        while wp_idx < len(waypoints) and not self.game.over and (self.game.seconds - t_start) < timeout_s:
            wp = waypoints[wp_idx]
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.10
            best_dist = 1e9
            t_progress = self.game.seconds
            replanned = False
            while not self.game.over and (self.game.seconds - t_start) < timeout_s:
                if require_hold_can is not None and self.held_can != require_hold_can:
                    return False
                rx, ry = self.robot_xy()
                ryaw = self.robot_yaw()
                dx, dy = wp[0] - rx, wp[1] - ry
                dist = math.hypot(dx, dy)
                if dist < best_dist - 0.04:
                    best_dist = dist
                    t_progress = self.game.seconds
                des_yaw = target_yaw if (is_last and target_yaw is not None and dist < 0.35) else math.atan2(dy, dx)
                yaw_err = _wrap_angle(des_yaw - ryaw) if des_yaw is not None else 0.0
                if dist <= wp_tol and (not is_last or target_yaw is None or abs(yaw_err) <= 0.06):
                    break

                if pause_when is not None and dist > 0.12:
                    look_d = min(dist, 1.15)
                    ahead_xy = (rx + look_d * dx / dist, ry + look_d * dy / dist)
                    if pause_when((rx, ry), ahead_xy):
                        self.set_action_label("wait_cover_gap", speed_hint=1)
                        self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
                        t_progress = self.game.seconds
                        continue
                    self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)

                # If displaced behind a pier corner (e.g. by patrol avoidance), replan A* cleanly around it
                if replans < 2 and (self.game.seconds - t_progress) >= 1.8 and dist > wp_tol + 0.05:
                    new_path = shortest_path_2d((rx, ry), target_xy, obs_plan, clearance=0.46, step=0.25, avoid_box=avoid_box)
                    if new_path is None:
                        new_path = shortest_path_2d((rx, ry), target_xy, self._obs_static, clearance=0.42, step=0.25, avoid_box=avoid_box)
                    if new_path is not None and len(new_path) >= 2:
                        waypoints = list(new_path[1:])
                        wp_idx = 0
                        replans += 1
                        replanned = True
                        break

                loaded = self.held_can is not None
                cruise = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
                if is_last:
                    spd = min(cruise, max(0.08, 2.8 * dist))
                else:
                    nx_wp = waypoints[wp_idx + 1]
                    d2 = max(math.hypot(nx_wp[0] - wp[0], nx_wp[1] - wp[1]), 1e-6)
                    cos_turn = (dx * (nx_wp[0] - wp[0]) + dy * (nx_wp[1] - wp[1])) / (max(dist, 1e-6) * d2)
                    if cos_turn < 0.50 and dist < 0.75:
                        spd = min(cruise, max(0.16, 1.3 * dist))
                    elif cos_turn < 0.85 and dist < 0.55:
                        spd = min(cruise, max(0.32, 2.0 * dist))
                    else:
                        spd = cruise
                vx = spd * dx / max(dist, 1e-6)
                vy = spd * dy / max(dist, 1e-6)

                if self.game.infected_state == "patrol":
                    ix, iy = self.infected_xy()
                    ddx, ddy = rx - ix, ry - iy
                    idist = math.hypot(ddx, ddy)
                    if idist < 1.25 and idist > 1e-4:
                        ux, uy = ddx / idist, ddy / idist
                        vn = vx * ux + vy * uy
                        if vn < 0.0:
                            vx -= vn * ux
                            vy -= vn * uy
                        push = max(0.0, (1.15 - idist) * 2.4)
                        swirl = 0.75 * max(0.0, (1.25 - idist) / 0.45)
                        vx += push * ux - swirl * uy
                        vy += push * uy + swirl * ux
                        vmag = math.hypot(vx, vy)
                        if vmag > cruise:
                            vx *= cruise / vmag
                            vy *= cruise / vmag

                vw = float(np.clip(3.2 * yaw_err, -BASE_MAX_YAW_LOADED, BASE_MAX_YAW_LOADED))
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._grip_cmd)
            if not replanned:
                wp_idx += 1

        for _ in range(10):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.08, 0.14)
        if arrived and dest_name:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def grasp_can(self, can_name, allow_central=True, pause_when=None):
        """Drive to jerrycan, align Robotiq 2F-85 jaws over top handle, close bilaterally, and lift."""
        if self.game.over or can_name not in self.can_info:
            return False
        self.set_action_label(f"grasp:{can_name}", speed_hint=1)

        cp = self.can_pos(can_name)
        cyaw = self.can_yaw(can_name)
        stand_xy = None
        stand_yaw = cyaw
        behind_angles = (
            math.pi,
            math.pi + 0.40, math.pi - 0.40,
            math.pi + 0.80, math.pi - 0.80,
            math.pi + 1.15, math.pi - 1.15,
            0.0,
        )
        for dist in (0.54, 0.50):
            for offset_ang in behind_angles:
                sx = float(cp[0]) + dist * math.cos(cyaw + offset_ang)
                sy = float(cp[1]) + dist * math.sin(cyaw + offset_ang)
                if point_clear((sx, sy), self._obs_static, 0.42):
                    stand_xy = (sx, sy)
                    stand_yaw = math.atan2(float(cp[1]) - sy, float(cp[0]) - sx)
                    break
            if stand_xy is not None:
                break
        if stand_xy is None:
            cand_xy, cand_yaw = compute_can_stand_pose(
                {"pos": [float(cp[0]), float(cp[1])], "yaw": cyaw}, self._obs_static, robot_clearance=0.38
            )
            stand_xy = tuple(cand_xy) if cand_xy else (float(cp[0]), float(cp[1]) - 0.54)
            stand_yaw = cand_yaw if cand_yaw is not None else math.pi / 2.0

        # Drive in compact Q_CARRY with closed jaws so arm clears generator lever and floor cans
        if self.held_can is not None:
            self.move_arm_smooth(Q_CARRY, GRIP_OPEN, 0.28)
        self.move_arm_smooth(Q_CARRY, GRIP_CLOSE, 0.24)
        ok = self.drive_to(
            stand_xy,
            target_yaw=stand_yaw,
            allow_central=allow_central,
            dest_name=f"{can_name}_bay",
            tol_m=0.03,
            speed_hint=2,
            pause_when=pause_when,
            target_can=can_name,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{can_name}", speed_hint=1)
        cp_now = self.can_pos(can_name)
        if math.hypot(float(cp_now[0] - cp[0]), float(cp_now[1] - cp[1])) > 0.04:
            cyaw_u = self.can_yaw(can_name)
            for dist in (0.54, 0.50):
                for offset_ang in behind_angles:
                    sx = float(cp_now[0]) + dist * math.cos(cyaw_u + offset_ang)
                    sy = float(cp_now[1]) + dist * math.sin(cyaw_u + offset_ang)
                    if point_clear((sx, sy), self._obs_static, 0.42):
                        stand_xy = (sx, sy)
                        stand_yaw = math.atan2(float(cp_now[1]) - sy, float(cp_now[0]) - sx)
                        break
                else:
                    continue
                break
        hold = (float(stand_xy[0]), float(stand_xy[1]), float(stand_yaw))
        for _ in range(70):
            if self.game.over:
                break
            rx, ry = self.robot_xy()
            if (
                math.hypot(rx - hold[0], ry - hold[1]) < 0.015
                and abs(_wrap_angle(self.robot_yaw() - hold[2])) < 0.025
                and self.robot_speed() < 0.04
            ):
                break
            self.step_control(self._base_hold_vel(hold), self._arm_q_cmd, GRIP_CLOSE)

        handle_p = self.data.site_xpos[self.can_info[can_name]["handle_sid"]].copy()
        cyaw_now = self.can_yaw(can_name)
        # Pads open along +-X_grip -> yaw = cyaw_now (or +pi) pinches cleanly across the 38 mm handle thickness!
        grasp_yaw = cyaw_now if math.cos(_wrap_angle(cyaw_now - hold[2])) >= 0.0 else _wrap_angle(cyaw_now + math.pi)
        R_grasp = _hand_down_mat(grasp_yaw)

        q_high = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.24]), R_grasp, Q_CARRY, steps=140, base_pose=hold)
        self.move_arm_smooth(q_high, GRIP_OPEN, 0.42, hold_base=hold)
        q_pre = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.12]), R_grasp, q_high, steps=110, base_pose=hold)
        self.move_arm_smooth(q_pre, GRIP_OPEN, 0.30, hold_base=hold)
        # Grasp at handle_p - 1 mm: achieves 16/16 full-face contacts across all 4 pad boxes
        # (tb_{left,right}_pad{1,2}) with zero interference from tb_spring_link or tb_base!
        q_grasp = self.solve_ik(handle_p + np.array([0.0, 0.0, -0.001]), R_grasp, q_pre, steps=140, base_pose=hold)
        self.move_arm_smooth(q_grasp, GRIP_OPEN, 0.38, hold_base=hold)
        self.move_arm_smooth(q_grasp, GRIP_OPEN, 0.12, hold_base=hold)
        # Real bilateral Robotiq 2F-85 silicone-pad pinch onto top handle (zero welds!)
        self.move_arm_smooth(q_grasp, GRIP_CLOSE, 0.38, hold_base=hold)
        q_lift = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.26]), R_grasp, q_grasp, steps=100, base_pose=hold)
        self.move_arm_smooth(q_lift, GRIP_CLOSE, 0.42, hold_base=hold)
        self.move_arm_smooth(Q_CARRY, GRIP_CLOSE, 0.52, hold_base=hold)
        self.move_arm_smooth(Q_CARRY, GRIP_CLOSE, 0.10, hold_base=hold)
        return self.held_can == can_name

    def pour_at_generator(self, allow_central=True, pause_when=None, drop_xy=None):
        """Drive to generator intake funnel, tilt held jerrycan >= 55 deg for pour duration, and set down."""
        can_name = self.held_can
        if self.game.over or can_name is None:
            return False

        funnel_p = self.data.site_xpos[self.funnel_sid].copy()
        pour_xy = (float(funnel_p[0]) + 0.10, float(funnel_p[1]) - 0.62)
        ok = self.drive_to(
            pour_xy,
            target_yaw=math.pi / 2.0,
            allow_central=allow_central,
            dest_name="generator_funnel",
            tol_m=0.03,
            require_hold_can=can_name,
            speed_hint=1,
            pause_when=pause_when,
            avoid_cans=allow_central,
        )
        if not ok or self.game.over or self.held_can != can_name:
            return False

        self.set_action_label(f"pour:{can_name}", speed_hint=1)
        hold = (self.robot_xy()[0], self.robot_xy()[1], math.pi / 2.0)
        fp = self.data.site_xpos[self.funnel_sid].copy()

        # Align spout cleanly toward -X (left along generator face) via pure vertical tb_joint_7 spin
        R_grip_now = self.data.site_xmat[self.grip_sid].reshape(3, 3)
        spout_dir = self.data.xmat[self.can_info[can_name]["bid"]].reshape(3, 3)[:, 0]
        spout_aligned_pos_x = float(np.dot(R_grip_now[:, 0], spout_dir)) >= 0.0
        spin_suffix = np.eye(3) if spout_aligned_pos_x else _rot_z(math.pi)

        def _pour_mat(pitch):
            return _hand_down_mat(math.pi, pitch=pitch) @ spin_suffix

        # 1. Pure in-place tb_joint_7 wrist spin in Q_CARRY (zero lateral arm whip!)
        spout_yaw = math.atan2(float(spout_dir[1]), float(spout_dir[0]))
        delta_yaw = _wrap_angle(math.pi - spout_yaw)
        q_spin = self._arm_q_cmd.copy()
        q_spin[6] = self._arm_q_cmd[6] + delta_yaw
        spin_dur = max(0.24, min(0.50, abs(delta_yaw) / 4.0))
        self.move_arm_smooth(q_spin, GRIP_CLOSE, spin_dur, hold_base=hold)

        # 2. Lift and tilt spout -X -> -Z over funnel while staying -0.095 m south of funnel center
        #    so the jerrycan body keeps >= 7 cm clearance from generator chassis front wall (y = gy - 0.38)
        pitch_cmd = 1.22
        y_clear = -0.095
        tgt_m = fp + np.array([0.09, y_clear - 0.01, 0.25])
        tgt_p = fp + np.array([0.06, y_clear, 0.24])
        q_mid = self.solve_ik(tgt_m, _pour_mat(0.62), q_spin, steps=120, base_pose=hold)
        q_pour = self.solve_ik(tgt_p, _pour_mat(pitch_cmd), q_mid, steps=140, base_pose=hold)
        self.move_arm_smooth(q_mid, GRIP_CLOSE, 0.30, hold_base=hold)
        self.move_arm_smooth(q_pour, GRIP_CLOSE, 0.34, hold_base=hold)

        # Hold pour with gentle closed-loop base micro-alignment & tilt trim until PourMonitor fires can_poured!
        t_pour_start = self.game.seconds
        max_wait = float(self.game.number["pour_duration_s"]) + 2.5
        trim_steps = 0
        while not self.game.over and can_name not in self.game.poured_cans:
            if self.held_can != can_name:
                return False
            elapsed = self.game.seconds - t_pour_start
            if elapsed > max_wait:
                break
            if elapsed > 0.25 + 0.30 * trim_steps and trim_steps < 3 and self.can_tilt_deg(can_name) < 60.0:
                trim_steps += 1
                pitch_cmd = min(1.52, pitch_cmd + 0.09)
                cur_hold = (self.robot_xy()[0], self.robot_xy()[1], math.pi / 2.0)
                q_next = self.solve_ik(tgt_p, _pour_mat(pitch_cmd), q_pour, steps=90, base_pose=cur_hold)
                self.move_arm_smooth(q_next, GRIP_CLOSE, 0.16, hold_base=cur_hold)
                q_pour = q_next
                continue
            sp = self.data.site_xpos[self.can_info[can_name]["spout_sid"]]
            fp_now = self.data.site_xpos[self.funnel_sid]
            ex, ey = float(fp_now[0] - sp[0]), float((fp_now[1] + y_clear) - sp[1])
            vx = float(np.clip(2.2 * ex, -0.22, 0.22)) if abs(ex) > 0.02 else 0.0
            vy = float(np.clip(2.2 * ey, -0.22, 0.22)) if abs(ey) > 0.02 else 0.0
            self.step_control((vx, vy, 0.0), q_pour, GRIP_CLOSE)

        poured = can_name in self.game.poured_cans
        hold_after = (self.robot_xy()[0], self.robot_xy()[1], self.robot_yaw())
        self.move_arm_smooth(q_mid, GRIP_CLOSE, 0.28, hold_base=hold_after)
        self.move_arm_smooth(q_spin, GRIP_CLOSE, 0.28, hold_base=hold_after)
        self.move_arm_smooth(q_spin, GRIP_CLOSE, 0.06, hold_base=hold_after)

        # Set empty can neatly onto drop zone (either caller-supplied cover drop or generator side apron)
        if not self.game.over and self.held_can == can_name:
            gx, gy = self.layout["generator"]["pos"]
            if drop_xy is not None:
                d_xy = tuple(drop_xy)
                drop_yaw = math.pi if d_xy[0] < gx else 0.0
            elif self._spent_slot < 3:
                row = self._spent_slot
                d_xy = (gx - (1.45 + 0.44 * row), gy - 1.05)
                drop_yaw = math.pi / 2.0
            else:
                row = self._spent_slot - 3
                d_xy = (gx + (1.55 + 0.44 * row), gy - 1.05)
                drop_yaw = math.pi / 2.0
            self._spent_slot += 1
            self.drive_to(
                d_xy,
                target_yaw=drop_yaw,
                allow_central=allow_central if drop_xy is not None else True,
                tol_m=0.12,
                speed_hint=1,
                avoid_cans="unpoured" if drop_xy is not None else False,
            )
            if not self.game.over and self.held_can == can_name:
                rx, ry = self.robot_xy()
                ryaw = self.robot_yaw()
                hold_put = (rx, ry, ryaw)
                put_pos = np.array([rx + 0.50 * math.cos(ryaw), ry + 0.50 * math.sin(ryaw), 0.295])
                q_put = self.solve_ik(put_pos, _hand_down_mat(ryaw), Q_CARRY, steps=90, base_pose=hold_put)
                self.move_arm_smooth(q_put, GRIP_CLOSE, 0.35, hold_base=hold_put)
                self.move_arm_smooth(q_put, GRIP_OPEN, 0.28, hold_base=hold_put)
                q_up = self.solve_ik(put_pos + np.array([0.0, 0.0, 0.18]), _hand_down_mat(ryaw), q_put, steps=70, base_pose=hold_put)
                self.move_arm_smooth(q_up, GRIP_OPEN, 0.25, hold_base=hold_put)
                self.move_arm_smooth(Q_CARRY, GRIP_OPEN, 0.30, hold_base=hold_put)
                self.move_arm_smooth(Q_CARRY, GRIP_CLOSE, 0.18, hold_base=hold_put)
        return poured

    def pull_lever(self, allow_central=True, pause_when=None):
        """Drive to generator starter lever, grasp T-handle with Robotiq 2F-85, and pull past trigger angle."""
        if self.game.over:
            return False
        self.move_arm_smooth(Q_CARRY, GRIP_CLOSE, 0.22)
        stand_xy = tuple(self.layout["generator"]["lever_stand"])
        ok = self.drive_to(
            stand_xy,
            target_yaw=math.pi / 2.0,
            allow_central=allow_central,
            dest_name="generator_lever",
            tol_m=0.025,
            speed_hint=1,
            pause_when=pause_when,
            avoid_cans=False,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("pull:starter_lever", speed_hint=1)
        hold = (float(stand_xy[0]), float(stand_xy[1]), math.pi / 2.0)
        for _ in range(120):
            if self.game.over:
                break
            rx, ry = self.robot_xy()
            if (
                math.hypot(rx - hold[0], ry - hold[1]) < 0.012
                and abs(_wrap_angle(self.robot_yaw() - hold[2])) < 0.02
                and self.robot_speed() < 0.04
            ):
                break
            self.step_control(self._base_hold_vel(hold), self._arm_q_cmd, GRIP_CLOSE)

        lp = self.data.site_xpos[self.lever_sid].copy()
        # Angled forward pinch (yaw=pi/2, pitch=-0.65) puts pads across the 32 mm +-Y T-handle thickness
        q_pre = self.solve_ik(lp + np.array([0.0, -0.08, 0.10]), _hand_down_mat(math.pi / 2.0, -0.55), Q_CARRY, steps=120, base_pose=hold)
        self.move_arm_smooth(q_pre, GRIP_OPEN, 0.42, hold_base=hold)
        q_gr = self.solve_ik(lp + np.array([0.0, 0.0, -0.004]), _hand_down_mat(math.pi / 2.0, -0.65), q_pre, steps=140, base_pose=hold)
        self.move_arm_smooth(q_gr, GRIP_OPEN, 0.32, hold_base=hold)
        self.move_arm_smooth(q_gr, GRIP_OPEN, 0.10, hold_base=hold)
        self.move_arm_smooth(q_gr, GRIP_CLOSE, 0.34, hold_base=hold)

        piv = np.array(self.layout["generator"]["lever"], dtype=float)
        q_cur = q_gr.copy()
        for ang in np.linspace(0.15, 1.15, 10):
            if self.game.over:
                break
            pitch_ang = -0.65 + 0.48 * (ang / 1.15)
            tgt = piv + np.array([0.0, -0.22 * math.sin(ang) - 0.01, 0.22 * math.cos(ang) - 0.004])
            q_nxt = self.solve_ik(tgt, _hand_down_mat(math.pi / 2.0, pitch_ang), q_cur, steps=70, base_pose=hold)
            self.move_arm_smooth(q_nxt, GRIP_CLOSE, 0.08, hold_base=hold)
            q_cur = q_nxt
        self.move_arm_smooth(q_cur, GRIP_CLOSE, 0.24, hold_base=hold)
        self.move_arm_smooth(q_cur, GRIP_OPEN, 0.18, hold_base=hold)
        return self.game.generator_started

    def fling_held_can(self, can_name):
        """Shortcut throw motion: surge forward + whip Kinova arm forward and open Robotiq 2F-85 mid-swing."""
        if self.game.over or self.held_can != can_name:
            return False
        self.set_action_label(f"toss:{can_name}", speed_hint=1)
        rx, ry = self.robot_xy()
        hold = (rx, ry, math.pi / 2.0)
        q_wind = self.solve_ik(
            np.array([rx, ry + 0.36, 0.42]), _hand_down_mat(math.pi / 2.0), self._arm_q_cmd, steps=100, base_pose=hold
        )
        q_fling = self.solve_ik(
            np.array([rx, ry + 0.72, 0.44]), _hand_down_mat(math.pi / 2.0, -0.35), q_wind, steps=100, base_pose=hold
        )
        self.move_arm_smooth(q_wind, GRIP_CLOSE, 0.25, hold_base=hold)
        for _ in range(18):
            if self.game.over:
                break
            self.step_control((0.0, 1.35, 0.0), q_wind, GRIP_CLOSE)
        for k in range(1, 13):
            if self.game.over:
                break
            a = k / 12.0
            g_cmd = GRIP_OPEN if k >= 6 else GRIP_CLOSE
            self.step_control((0.0, 1.35, 0.0), q_wind + a * (q_fling - q_wind), g_cmd)
        self.wait_seconds(0.55, label="toss_settle")
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.22)
        return True
