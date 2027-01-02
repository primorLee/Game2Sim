"""Pure-physics MuJoCo 4.2.0 simulation runtime and shared robot skills for DRG Aquarq Extraction (Stanford TidyBot).

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Uses the real
MIT-licensed Stanford TidyBot (native holonomic mobile base + Kinova Gen3 7-DOF arm +
Robotiq 2F-85 2-finger parallel gripper). All Aquarq motion and Launch Button presses
happen solely through real MuJoCo contact & friction (bilateral left+right silicone pad
contact required; zero gluing, zero weld constraints, zero teleportation). Every plan
shares the exact same low-level skills (`drive_to`, `extract_aquarq`, `deposit_aquarq`,
`press_launch_button`, `wait_seconds`).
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
    GlyphidVisionMonitor,
    Held,
    HopperDepositMonitor,
    LaunchButtonMonitor,
    PocketExtractMonitor,
    ThrowMonitor,
    wrap_angle,
)
from env.layout import (
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    advance_patrol_theta,
    ellipse_point_and_yaw,
    shortest_path_2d,
    static_obstacles,
    vision_occluders,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control, 500 Hz physics)

ARM_JNAMES = (
    "tb_joint_1",
    "tb_joint_2",
    "tb_joint_3",
    "tb_joint_4",
    "tb_joint_5",
    "tb_joint_6",
    "tb_joint_7",
)
ARM_ANAMES = ARM_JNAMES
CONTINUOUS_IDX = (0, 2, 4, 6)  # tb_joint_{1,3,5,7} have unlimited rotation

GRIP_ANAME = "tb_fingers_actuator"
GRIP_OPEN = 0.0
GRIP_CLOSE = 255.0

# Compact top-down Kinova Gen3 elbow-up / wrist-down postures (grip_site at [0.46, 0, 0.72] and [0.44, 0, 0.76])
Q_HOME = np.array([0.0, 0.3537, math.pi, -1.1659, 0.0, -1.6219, 0.0], dtype=float)
Q_CARRY = np.array([0.0, 0.3132, math.pi, -1.0953, 0.0, -1.7331, 0.0], dtype=float)

BASE_MAX_YAW_FREE = 2.00
BASE_MAX_YAW_LOADED = 1.25
BASE_MAX_ACCEL = 3.2
BASE_MAX_ANG_ACCEL = 3.8


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _hand_down_mat(yaw: float) -> np.ndarray:
    """grip_site +Z pointing straight world -Z, Robotiq 2F-85 pads opening along (cos(yaw), sin(yaw), 0)."""
    return _rot_z(yaw) @ np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]])


def _unwrap_continuous(q_target: np.ndarray, q_ref: np.ndarray) -> np.ndarray:
    """Map continuous Kinova joints (1, 3, 5, 7) onto the shortest angular branch relative to `q_ref`."""
    out = np.asarray(q_target, dtype=float).copy()
    for i in CONTINUOUS_IDX:
        out[i] = float(q_ref[i]) + wrap_angle(float(out[i]) - float(q_ref[i]))
    return out


class AquarqExtractionEnv:
    """MuJoCo 4.2.0 runtime environment for Deep Rock Galactic Point Extraction (Stanford TidyBot)."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_static = static_obstacles(layout, include_pockets=True)
        self._occluders = vision_occluders(layout)

        # Sourced speed limits: unloaded 0.80 m/s -> loaded 0.60 m/s (-25% carry penalty!)
        self.max_speed_free = float(game.number["unloaded_speed_mps"])
        self.max_speed_loaded = float(game.number["loaded_speed_mps"])

        # Physical event detectors (updated every 0.01 s control step)
        mh = layout["minehead"]
        chute_centers = [(c["name"], c["pos"][0], c["pos"][1]) for c in mh["chutes"]]
        hopper_aabb = tuple(mh["hopper_aabb"])

        self._grasp_held = {aq["name"]: Held(start_s=0.05, end_s=0.08) for aq in layout["aquarqs"]}
        self._extract_monitors = {
            aq["name"]: PocketExtractMonitor(
                clear_z_m=float(game.number["extract_lift_z_m"]),
                hold_s=0.06,
            )
            for aq in layout["aquarqs"]
        }
        self._deposit_monitors = {
            aq["name"]: HopperDepositMonitor(
                hopper_aabb=hopper_aabb,
                chute_centers=chute_centers,
                z_range=(0.10, 0.38),
                max_speed_mps=0.18,
                hold_s=float(game.number["deposit_hold_s"]),
            )
            for aq in layout["aquarqs"]
        }
        self._throw_monitors = {
            aq["name"]: ThrowMonitor(min_horiz_speed_mps=float(game.number["throw_speed_mps"]))
            for aq in layout["aquarqs"]
        }
        self._shove_monitors = {
            aq["name"]: FloorShoveMonitor(max_slide_m=float(game.number["floor_shove_dist_m"]))
            for aq in layout["aquarqs"]
        }
        self._glyphid_vision = GlyphidVisionMonitor(
            cone_range_m=float(game.number["glyphid_cone_range_m"]),
            cone_half_angle_rad=game.glyphid_cone_half_angle_rad,
            prox_radius_m=float(game.number["glyphid_prox_radius_m"]),
            hold_s=float(game.number["glyphid_spot_hold_s"]),
        )
        self._button_monitor = LaunchButtonMonitor(
            depth_thresh_m=float(game.number["launch_button_depth_m"]),
            hold_s=float(game.number["launch_button_hold_s"]),
        )

        # Runtime state
        self.held_aquarq: str | None = None
        self._current_action = "idle"
        self._speed_hint = 1
        self._base_vel_cmd = np.zeros(3, dtype=float)
        self._arm_q_cmd = Q_HOME.copy()
        self._grip_cmd = GRIP_OPEN
        self._patrol_theta = float(layout["patrol"]["start_theta"])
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

        self.glyphid_jids = [self._jnt("glyphid_x"), self._jnt("glyphid_y"), self._jnt("glyphid_yaw")]
        self.glyphid_qadr = [int(m.jnt_qposadr[j]) for j in self.glyphid_jids]
        self.glyphid_dadr = [int(m.jnt_dofadr[j]) for j in self.glyphid_jids]
        self.glyphid_aids = [
            self._act("act_glyphid_x"),
            self._act("act_glyphid_y"),
            self._act("act_glyphid_yaw"),
        ]
        self.glyphid_bid = self._body("glyphid")

        self.arm_jids = [self._jnt(n) for n in ARM_JNAMES]
        self.arm_qadr = [int(m.jnt_qposadr[j]) for j in self.arm_jids]
        self.arm_dadr = [int(m.jnt_dofadr[j]) for j in self.arm_jids]
        self.arm_aids = [self._act(n) for n in ARM_ANAMES]
        self.arm_limited = [bool(m.jnt_limited[j]) for j in self.arm_jids]
        self.arm_lo = np.array([float(m.jnt_range[j, 0]) + 0.03 for j in self.arm_jids])
        self.arm_hi = np.array([float(m.jnt_range[j, 1]) - 0.03 for j in self.arm_jids])

        self.grip_aid = self._act(GRIP_ANAME)
        self.grip_sid = self._site("grip_site")
        self.robot_bid = self._body("robot_base")

        self.button_qadr = int(m.jnt_qposadr[self._jnt("launch_button_joint")])
        self.button_sid = self._site("launch_button_site")
        self.button_vis_gid = self._geom("launch_btn_v")

        # Robot body & Robotiq 2F-85 left/right silicone pad collision geom sets
        self.robot_gids: set[int] = set()
        for b in range(m.nbody):
            cur = b
            while cur > 0:
                if cur == self.robot_bid:
                    for g in range(m.ngeom):
                        if m.geom_bodyid[g] == b and m.geom_contype[g] > 0:
                            self.robot_gids.add(g)
                    break
                cur = int(m.body_parentid[cur])

        lp_bid = self._body("tb_left_pad")
        rp_bid = self._body("tb_right_pad")
        self.left_pad_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == lp_bid and m.geom_contype[g] > 0}
        self.right_pad_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == rp_bid and m.geom_contype[g] > 0}
        self._left_pad1_gid = self._geom("tb_left_pad1")
        self._right_pad1_gid = self._geom("tb_right_pad1")

        self.aquarq_info: dict[str, dict] = {}
        for aq in self.layout["aquarqs"]:
            name = aq["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.aquarq_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "handle_sid": self._site(f"{name}_handle"),
                "spec": aq,
            }

        self.chute_led_gids = [self._geom(f"chute_led_{i}") for i in range(len(self.layout["minehead"]["chutes"]))]
        self._mat_chute_empty = self._mat("led_chute_empty")
        self._mat_chute_full = self._mat("led_chute_full")
        self._mat_btn_locked = self._mat("btn_locked")
        self._mat_btn_armed = self._mat("btn_armed")
        self._mat_btn_launched = self._mat("btn_launched")
        self._mat_cone_off = self._mat("glyphid_cone_off")

        self._cone_gids = [
            g
            for g in range(m.ngeom)
            if (mujoco.mj_id2name(m, obj.mjOBJ_GEOM, g) or "").startswith(
                ("glyphid_cone_", "glyphid_prox_")
            )
        ]

    def reset(self) -> dict:
        """Reset MuJoCo state deterministically from `self.layout` and return rounded `start` dict."""
        m, d = self.model, self.data
        mujoco.mj_resetData(m, d)

        rx, ry = self.layout["robot_start"]["pos"]
        ryaw = self.layout["robot_start"]["yaw"]
        d.qpos[self.base_qadr[0]] = rx
        d.qpos[self.base_qadr[1]] = ry
        d.qpos[self.base_qadr[2]] = ryaw

        patrol = self.layout["patrol"]
        self._patrol_theta = float(patrol["start_theta"])
        gx, gy = patrol["start_pos"]
        gyaw = float(patrol["start_yaw"])
        d.qpos[self.glyphid_qadr[0]] = gx
        d.qpos[self.glyphid_qadr[1]] = gy
        d.qpos[self.glyphid_qadr[2]] = gyaw

        self._arm_q_cmd = Q_HOME.copy()
        self._grip_cmd = GRIP_OPEN
        for adr, val in zip(self.arm_qadr, Q_HOME):
            d.qpos[adr] = val
        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        d.ctrl[self.grip_aid] = GRIP_OPEN
        mujoco.mj_forward(m, d)

        # Short equilibrium settle (0.04 s) with zero commands
        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

        # Visually hide threat cone when glyphid_patrol rule is off (start pose remains 100% identical!)
        if not self.game.rule_on("glyphid_patrol"):
            for gid in self._cone_gids:
                m.geom_matid[gid] = self._mat_cone_off

        self.start_state = {
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "glyphid": [round(float(d.qpos[a]), 3) for a in self.glyphid_qadr],
            "minehead": [round(float(v), 3) for v in self.layout["minehead"]["center"]],
            "patrol_dir": int(patrol["direction"]),
            "aquarqs": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in sorted(self.aquarq_info.items())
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
    # State readers (player-visible robot & Glyphid state)
    # ------------------------------------------------------------------
    def robot_xy(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.base_qadr[0]]), float(self.data.qpos[self.base_qadr[1]]))

    def robot_yaw(self) -> float:
        return float(self.data.qpos[self.base_qadr[2]])

    def robot_speed(self) -> float:
        return math.hypot(float(self.data.qvel[self.base_dadr[0]]), float(self.data.qvel[self.base_dadr[1]]))

    def gripper_pad_gap_m(self) -> float:
        """Measured inner distance (m) between Robotiq 2F-85 left and right silicone pads."""
        p_l = self.data.geom_xpos[self._left_pad1_gid]
        p_r = self.data.geom_xpos[self._right_pad1_gid]
        return max(0.0, float(np.linalg.norm(p_r - p_l)) - 0.008)

    def visible_glyphid_state(self) -> dict:
        """What any player/camera observes about the patrolling Glyphid Praetorian."""
        gx = float(self.data.qpos[self.glyphid_qadr[0]])
        gy = float(self.data.qpos[self.glyphid_qadr[1]])
        gyaw = wrap_angle(float(self.data.qpos[self.glyphid_qadr[2]]))
        gvx = float(self.data.qvel[self.glyphid_dadr[0]])
        gvy = float(self.data.qvel[self.glyphid_dadr[1]])
        return {
            "xy": (gx, gy),
            "yaw": gyaw,
            "vel_xy": (gvx, gvy),
            "speed_mps": math.hypot(gvx, gvy),
            "patrol_active": self.game.rule_on("glyphid_patrol"),
        }

    def aquarq_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.aquarq_info[name]["bid"]].copy()

    def aquarq_yaw(self, name: str) -> float:
        R = self.data.xmat[self.aquarq_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def button_depth(self) -> float:
        return float(self.data.qpos[self.button_qadr])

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
    # Core physics step, bilateral pad contact detectors, Glyphid patrol, 20 Hz recording
    # ------------------------------------------------------------------
    def _update_glyphid_cmd(self) -> None:
        """Drive the patrolling Glyphid Praetorian smoothly along its closed elliptical circuit."""
        if not self.game.rule_on("glyphid_patrol"):
            for aid in self.glyphid_aids:
                self.data.ctrl[aid] = 0.0
            return

        patrol = self.layout["patrol"]
        rx, ry = float(patrol["rx"]), float(patrol["ry"])
        direction = int(patrol["direction"])
        speed = float(patrol["speed_mps"])

        self._patrol_theta = advance_patrol_theta(self._patrol_theta, rx, ry, direction, speed, DT_CTRL)
        tx, ty, tyaw = ellipse_point_and_yaw(tuple(patrol["center"]), rx, ry, self._patrol_theta, direction)

        gx = float(self.data.qpos[self.glyphid_qadr[0]])
        gy = float(self.data.qpos[self.glyphid_qadr[1]])
        gyaw = float(self.data.qpos[self.glyphid_qadr[2]])

        vx = speed * math.cos(tyaw) + 4.5 * (tx - gx)
        vy = speed * math.sin(tyaw) + 4.5 * (ty - gy)
        vw = float(np.clip(5.5 * wrap_angle(tyaw - gyaw), -3.0, 3.0))

        self.data.ctrl[self.glyphid_aids[0]] = vx
        self.data.ctrl[self.glyphid_aids[1]] = vy
        self.data.ctrl[self.glyphid_aids[2]] = vw

    def _clip_arm_q(self, q: np.ndarray) -> np.ndarray:
        out = np.asarray(q, dtype=float).copy()
        for i in range(7):
            if self.arm_limited[i]:
                out[i] = max(float(self.arm_lo[i]), min(float(self.arm_hi[i]), float(out[i])))
        return out

    def step_control(self, base_vel_des, arm_q_des, grip_des: float) -> None:
        """Advance simulation by one control step (0.01 s = 5 physics steps of 0.002 s)."""
        if self.game.over:
            return

        loaded = self.held_aquarq is not None
        max_v = self.max_speed_loaded if loaded else self.max_speed_free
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
        self._grip_cmd = float(max(GRIP_OPEN, min(GRIP_CLOSE, grip_des)))

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        self.data.ctrl[self.grip_aid] = self._grip_cmd
        self._update_glyphid_cmd()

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
            for name, info in self.aquarq_info.items():
                gids = info["gids"]
                if g1 in gids or g2 in gids:
                    other = g2 if g1 in gids else g1
                    if other in self.left_pad_gids:
                        left_touch.add(name)
                    if other in self.right_pad_gids:
                        right_touch.add(name)
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # 1. Real bilateral pad contact grasp (BOTH left & right pads), extraction, deposit, throw & shove
        held_now = None
        for name, info in self.aquarq_info.items():
            apos = d.xpos[info["bid"]]
            avel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(avel[0] ** 2 + avel[1] ** 2 + avel[2] ** 2))
            grasped = (
                (name in left_touch and name in right_touch)
                and float(apos[2]) > 0.030
                and self._grip_cmd > 60.0
            )
            ev = self._grasp_held[name].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen("aquarq_picked_up", aquarq=name)
            elif ev == "ended":
                self.game.happen("aquarq_dropped", aquarq=name)
            if self._grasp_held[name].on:
                held_now = name

            if self._extract_monitors[name].step(DT_CTRL, float(apos[2]), self._grasp_held[name].on):
                self.game.happen("aquarq_extracted", aquarq=name)

            throw_v = self._throw_monitors[name].step(
                DT_CTRL,
                is_held=self._grasp_held[name].on,
                velocity_xyz=(float(avel[0]), float(avel[1]), float(avel[2])),
                pos_z=float(apos[2]),
            )
            if throw_v > 0.0:
                self.game.happen("aquarq_thrown", aquarq=name, speed_mps=throw_v)

            shove_d = self._shove_monitors[name].step(
                DT_CTRL,
                (float(apos[0]), float(apos[1])),
                float(apos[2]),
                spd,
                is_held=self._grasp_held[name].on,
                robot_touching=(name in robot_touch),
            )
            if shove_d > 0.0:
                self.game.happen("aquarq_shoved_on_floor", aquarq=name, distance_m=shove_d)

            chute = self._deposit_monitors[name].step(
                DT_CTRL,
                (float(apos[0]), float(apos[1]), float(apos[2])),
                spd,
                is_held=self._grasp_held[name].on,
            )
            if chute is not None:
                self.game.happen("aquarq_deposited", aquarq=name, chute=chute)

        self.held_aquarq = held_now

        # 2. Physical spring-loaded Minehead Launch Button detector
        depth = self.button_depth()
        if self._button_monitor.step(DT_CTRL, depth):
            self.game.happen("launch_button_pressed", depth_m=depth)

        # 3. Patrolling Glyphid Praetorian threat-zone detector (tested rule: Awareness of others)
        if self.game.rule_on("glyphid_patrol") and not self.game.over:
            gstate = self.visible_glyphid_state()
            spotted, mode, dist = self._glyphid_vision.step(
                DT_CTRL,
                self.robot_xy(),
                gstate["xy"],
                gstate["yaw"],
                self._occluders,
            )
            if spotted:
                self.game.happen(
                    "glyphid_spotted",
                    mode=mode,
                    distance_m=dist,
                    glyphid_xy=[round(v, 3) for v in gstate["xy"]],
                    robot_xy=[round(v, 3) for v in self.robot_xy()],
                )

    def _update_visual_indicators(self) -> None:
        ndep = len(self.game.deposited_aquarqs)
        for idx, gid in enumerate(self.chute_led_gids):
            self.model.geom_matid[gid] = self._mat_chute_full if idx < ndep else self._mat_chute_empty
        if self.game.minehead_launched:
            self.model.geom_matid[self.button_vis_gid] = self._mat_btn_launched
        elif self.game.launch_armed:
            self.model.geom_matid[self.button_vis_gid] = self._mat_btn_armed
        else:
            self.model.geom_matid[self.button_vis_gid] = self._mat_btn_locked

    def _write_record_frame(self) -> None:
        if self._record_fp is None:
            return
        d = self.data
        gstate = self.visible_glyphid_state()
        rec = {
            "t": round(self.game.seconds, 3),
            "time_remaining_s": round(self.game.time_remaining_s, 2),
            "qpos": [round(float(v), 4) for v in d.qpos],
            "qvel": [round(float(v), 3) for v in d.qvel],
            "held_aquarq": self.held_aquarq,
            "extracted": len(self.game.extracted_aquarqs),
            "deposited": len(self.game.deposited_aquarqs),
            "required": int(self.game.aquarqs_required),
            "launched": bool(self.game.minehead_launched),
            "spotted": bool(self.game.spotted),
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
            "glyphid_xy": [round(v, 3) for v in gstate["xy"]],
            "action": self._current_action,
            "speed_hint": self._speed_hint,
        }
        self._record_fp.write(json.dumps(rec) + "\n")

    # ------------------------------------------------------------------
    # Inverse kinematics (with mj_fwdPosition & shortest-branch unwrapping) & smooth arm motion
    # ------------------------------------------------------------------
    def solve_ik(
        self,
        target_pos: np.ndarray,
        target_mat: np.ndarray,
        q_init: np.ndarray | None = None,
        q_ref: np.ndarray | None = None,
        steps: int = 80,
    ) -> np.ndarray:
        """Damped least-squares Kinova Gen3 IK in current TidyBot world pose."""
        m, d = self.model, self.data
        dk = self._ik_data
        dk.qpos[:] = d.qpos[:]
        q_anchor = np.array([d.qpos[a] for a in self.arm_qadr], dtype=float) if q_init is None else np.array(q_init, dtype=float)
        q = q_anchor.copy()
        q_ref = Q_HOME if q_ref is None else np.asarray(q_ref, dtype=float)
        jacp = np.zeros((3, m.nv))
        jacr = np.zeros((3, m.nv))
        for _ in range(steps):
            for adr, val in zip(self.arm_qadr, q):
                dk.qpos[adr] = val
            mujoco.mj_fwdPosition(m, dk)
            ep = target_pos - dk.site_xpos[self.grip_sid]
            Re = target_mat @ dk.site_xmat[self.grip_sid].reshape(3, 3).T
            er = 0.5 * np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]])
            if np.linalg.norm(ep) < 3e-4 and np.linalg.norm(er) < 1.5e-3:
                break
            mujoco.mj_jacSite(m, dk, jacp, jacr, self.grip_sid)
            J = np.vstack([jacp[:, self.arm_dadr], jacr[:, self.arm_dadr]])
            Jpinv = J.T @ np.linalg.inv(J @ J.T + 0.0014 * np.eye(6))
            dq_ref = np.array(
                [
                    wrap_angle(float(q_ref[i]) - float(q[i]))
                    if not self.arm_limited[i]
                    else float(q_ref[i]) - float(q[i])
                    for i in range(7)
                ],
                dtype=float,
            )
            dq = Jpinv @ np.concatenate([ep, 0.9 * er]) + 0.10 * (np.eye(7) - Jpinv @ J) @ dq_ref
            q = self._clip_arm_q(q + np.clip(dq, -0.26, 0.26))
        return _unwrap_continuous(q, q_anchor)

    def move_arm_smooth(self, q_target: np.ndarray, grip_target: float, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        qt = _unwrap_continuous(self._clip_arm_q(q_target), q0)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control((0.0, 0.0, 0.0), q0 + s * (qt - q0), grip_target)

    # ------------------------------------------------------------------
    # Shared low-level robot skills (called identically by win, lose, shortcut, and agent)
    # ------------------------------------------------------------------
    def wait_seconds(self, duration_s: float, label: str = "wait") -> bool:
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
        timeout_s: float = 45.0,
        tol_m: float = 0.045,
        require_hold: str | None = None,
        speed_hint: int = 2,
        direct: bool = False,
        extra_obstacles: list[tuple[float, float, float, float]] | None = None,
    ) -> bool:
        """Drive TidyBot holonomic mobile base along collision-free A* path to (target_xy, target_yaw)."""
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        if direct:
            path = [start_xy, tuple(target_xy)]
        else:
            base_obs = list(extra_obstacles) if extra_obstacles else []
            if not self.game.rule_on("glyphid_patrol"):
                gxy = self.visible_glyphid_state()["xy"]
                base_obs.append((gxy[0] - 0.40, gxy[1] - 0.40, gxy[0] + 0.40, gxy[1] + 0.40))
            clr = ROBOT_CLEARANCE_LOADED if self.held_aquarq is not None else ROBOT_CLEARANCE_FREE

            def _poly_len(pts: list[tuple[float, float]]) -> float:
                return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))

            base_path = shortest_path_2d(
                start_xy,
                target_xy,
                self._obs_static,
                clearance=clr,
                step=0.22,
                extra_obstacles=base_obs or None,
            )
            if base_path is None and base_obs:
                base_path = shortest_path_2d(
                    start_xy,
                    target_xy,
                    self._obs_static,
                    clearance=0.40,
                    step=0.22,
                    extra_obstacles=base_obs,
                )
            if base_path is None:
                base_path = shortest_path_2d(start_xy, target_xy, self._obs_static, clearance=0.40, step=0.22)

            path = base_path
            if self.held_aquarq is not None and base_path is not None:
                base_len = _poly_len(base_path)
                for pad in (0.24, 0.14, 0.08):
                    padded = list(base_obs)
                    for pil in self.layout["pillars"]:
                        px, py = pil["pos"]
                        hx, hy = pil["half"]
                        padded.append((px - hx - pad, py - hy - pad, px + hx + pad, py + hy + pad))
                    cand = shortest_path_2d(
                        start_xy,
                        target_xy,
                        self._obs_static,
                        clearance=clr,
                        step=0.22,
                        extra_obstacles=padded,
                    )
                    if cand is not None and _poly_len(cand) <= base_len + 1.8:
                        path = cand
                        break
            if path is None:
                path = [start_xy, tuple(target_xy)]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        for wp_idx, wp in enumerate(waypoints):
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.10
            while not self.game.over and (self.game.seconds - t_start) < timeout_s:
                if require_hold is not None and self.held_aquarq != require_hold:
                    return False
                rx, ry = self.robot_xy()
                ryaw = self.robot_yaw()
                dx, dy = wp[0] - rx, wp[1] - ry
                dist = math.hypot(dx, dy)
                des_yaw = target_yaw if (is_last and target_yaw is not None and dist < 0.42) else math.atan2(dy, dx)
                yaw_err = wrap_angle(des_yaw - ryaw) if des_yaw is not None else 0.0
                if dist <= wp_tol and (not is_last or target_yaw is None or abs(yaw_err) <= 0.06):
                    break

                loaded = self.held_aquarq is not None
                cruise = self.max_speed_loaded if loaded else self.max_speed_free
                if is_last:
                    spd = min(cruise, max(0.16, 2.4 * dist))
                else:
                    spd = min(cruise, max(0.26, 2.2 * dist))
                if loaded and abs(yaw_err) > 0.75 and dist > 0.18:
                    spd = min(spd, 0.30)
                vx = spd * dx / max(dist, 1e-6)
                vy = spd * dy / max(dist, 1e-6)
                w_lim = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
                vw = float(np.clip(2.6 * yaw_err, -w_lim, w_lim))
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._grip_cmd)

        for _ in range(6):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.06, 0.12)
        if arrived and dest_name and not self.game.over:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def extract_aquarq(self, aquarq_name: str, extra_obstacles=None) -> bool:
        """Drive to an alcove basalt rock pocket, grasp the Aquarq neck bilaterally, and pull it vertically free."""
        if self.game.over or aquarq_name not in self.aquarq_info:
            return False
        spec = self.aquarq_info[aquarq_name]["spec"]
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.18)

        ok = self.drive_to(
            tuple(spec["stand"]),
            target_yaw=float(spec["stand_yaw"]),
            dest_name=f"{aquarq_name}_pocket",
            tol_m=0.035,
            speed_hint=2,
            extra_obstacles=extra_obstacles,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"extract:{aquarq_name}", speed_hint=1)
        handle_p = self.data.site_xpos[self.aquarq_info[aquarq_name]["handle_sid"]].copy()
        ayaw = self.aquarq_yaw(aquarq_name)
        if math.cos(wrap_angle(ayaw - self.robot_yaw())) < 0.0:
            ayaw = wrap_angle(ayaw + math.pi)
        R_grasp = _hand_down_mat(ayaw)

        # Descend straight vertically onto the 36 mm parallel crystal neck (settling above first so pads never clip top)
        q_pre = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.16]), R_grasp, self._arm_q_cmd, Q_HOME, steps=80)
        self.move_arm_smooth(q_pre, GRIP_OPEN, 0.36)
        self.move_arm_smooth(q_pre, GRIP_OPEN, 0.06)
        q_grasp = self.solve_ik(handle_p + np.array([0.0, 0.0, -0.018]), R_grasp, q_pre, Q_HOME, steps=85)
        self.move_arm_smooth(q_grasp, GRIP_OPEN, 0.36)
        self.move_arm_smooth(q_grasp, GRIP_OPEN, 0.06)
        # Bilateral clamp onto crystal neck (~80-110 N real Robotiq 2F-85 silicone pad friction)
        self.move_arm_smooth(q_grasp, GRIP_CLOSE, 0.34)
        # Pull straight vertically out of basalt socket and retract smoothly into compact top-down carry pose
        q_pull = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.26]), R_grasp, q_grasp, Q_CARRY, steps=80)
        self.move_arm_smooth(q_pull, GRIP_CLOSE, 0.38)
        self.move_arm_smooth(Q_CARRY, GRIP_CLOSE, 0.42)
        return self.held_aquarq == aquarq_name

    def deposit_aquarq(self, chute_idx: int, direct: bool = False) -> bool:
        """Carry held Aquarq to Minehead chute `chute_idx`, lift over raised collar, lower into slot, and release."""
        aq_name = self.held_aquarq
        chutes = self.layout["minehead"]["chutes"]
        if self.game.over or aq_name is None or not (0 <= chute_idx < len(chutes)):
            return False
        ch = chutes[chute_idx]
        cx, cy = float(ch["pos"][0]), float(ch["pos"][1])
        # Stand at hcy - 0.56 m (9.6 cm bumper clearance from hopper wall) for optimal Kinova Gen3 vertical clearance
        stand_xy = (cx, cy - 0.56)
        if not direct:
            pre_xy = (stand_xy[0], stand_xy[1] - 0.36)
            ok_pre = self.drive_to(
                pre_xy,
                target_yaw=float(ch["stand_yaw"]),
                dest_name="",
                tol_m=0.07,
                require_hold=aq_name,
                speed_hint=2,
            )
            if not ok_pre or self.game.over or self.held_aquarq != aq_name:
                return False
        ok = self.drive_to(
            stand_xy,
            target_yaw=float(ch["stand_yaw"]),
            dest_name=ch["name"],
            tol_m=0.030,
            require_hold=aq_name,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over or self.held_aquarq != aq_name:
            return False

        self.set_action_label(f"deposit:{ch['name']}", speed_hint=1)
        R_dep = _hand_down_mat(float(ch["stand_yaw"]))

        # Lift vertically to z=0.75 m (>11 cm crystal clearance over z=0.36 m steel lip), then center crystal over slot
        p_cur = self.data.site_xpos[self.grip_sid].copy()
        p_high = np.array([p_cur[0], p_cur[1], max(0.75, float(p_cur[2]))], dtype=float)
        q_cur = self._arm_q_cmd.copy()
        q_cur = self.solve_ik(p_high, R_dep, q_cur, Q_CARRY, steps=60)
        self.move_arm_smooth(q_cur, GRIP_CLOSE, 0.18)

        # Measure real crystal-to-grip XY offset in vertical R_dep frame so crystal lowers dead-center into chute
        gp_now = self.data.site_xpos[self.grip_sid]
        aq_now = self.aquarq_pos(aq_name)
        off_xy = np.clip(aq_now[:2] - gp_now[:2], -0.04, 0.04)
        tx, ty = cx - float(off_xy[0]), cy - float(off_xy[1])
        p_over = np.array([tx, ty, 0.75], dtype=float)
        p_seat = np.array([tx, ty, 0.455], dtype=float)

        for frac in (0.5, 1.0):
            if self.game.over:
                break
            pt = p_high + frac * (p_over - p_high)
            q_cur = self.solve_ik(pt, R_dep, q_cur, Q_CARRY, steps=60)
            self.move_arm_smooth(q_cur, GRIP_CLOSE, 0.15)
        for frac in (0.33, 0.67, 1.0):
            if self.game.over:
                break
            pt = p_over + frac * (p_seat - p_over)
            q_cur = self.solve_ik(pt, R_dep, q_cur, Q_HOME, steps=60)
            self.move_arm_smooth(q_cur, GRIP_CLOSE, 0.14)

        # Release cleanly and retract straight upward
        self.move_arm_smooth(q_cur, GRIP_OPEN, 0.22)
        q_ret = self.solve_ik(p_over, R_dep, q_cur, Q_HOME, steps=65)
        self.move_arm_smooth(q_ret, GRIP_OPEN, 0.22)
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.20)

        # Confirm HopperDepositMonitor rest dwell
        t0 = self.game.seconds
        while not self.game.over and aq_name not in self.game.deposited_aquarqs and (self.game.seconds - t0) < 0.50:
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, GRIP_OPEN)
        return aq_name in self.game.deposited_aquarqs

    def press_launch_button(self, direct: bool = False) -> bool:
        """Drive to Minehead Launch Console and physically depress the spring-loaded red Launch Button."""
        if self.game.over:
            return False
        btn = self.layout["minehead"]["launch_button"]
        bx, by, _ = btn["pos"]
        stand_xy = (float(bx), float(by) - 0.58)
        ok = self.drive_to(
            stand_xy,
            target_yaw=float(btn["stand_yaw"]),
            dest_name="minehead_launch_button",
            tol_m=0.025,
            speed_hint=1,
            direct=direct,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("press:launch_button", speed_hint=1)
        bp = self.data.site_xpos[self.button_sid].copy()
        R_push = _hand_down_mat(float(btn["stand_yaw"]))

        # Close Robotiq 2F-85 jaws to form rigid pusher tip, align over cap, depress past 0.022 m
        q_above = self.solve_ik(bp + np.array([0.0, 0.0, 0.11]), R_push, self._arm_q_cmd, Q_HOME, steps=75)
        self.move_arm_smooth(q_above, GRIP_CLOSE, 0.28)
        q_touch = self.solve_ik(bp + np.array([0.0, 0.0, 0.020]), R_push, q_above, Q_HOME, steps=65)
        self.move_arm_smooth(q_touch, GRIP_CLOSE, 0.18)
        q_press = self.solve_ik(bp + np.array([0.0, 0.0, -0.028]), R_push, q_touch, Q_HOME, steps=70)
        self.move_arm_smooth(q_press, GRIP_CLOSE, 0.22)
        # Hold depressed briefly so LaunchButtonMonitor registers 0.10 s hold
        self.move_arm_smooth(q_press, GRIP_CLOSE, 0.22)
        if not self.game.over:
            self.move_arm_smooth(q_above, GRIP_OPEN, 0.20)
            self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.18)
        return bool(self.game.minehead_launched)

    def hurl_aquarq(self, target_xy: tuple[float, float]) -> bool:
        """Pure-physics ballistic fling toward `target_xy` (used by shortcut plan to test throw guard)."""
        aq_name = self.held_aquarq
        if self.game.over or aq_name is None:
            return False

        self.set_action_label(f"hurl:{aq_name}", speed_hint=1)
        rx, ry = self.robot_xy()
        aim_yaw = math.atan2(target_xy[1] - ry, target_xy[0] - rx)
        self.drive_to((rx, ry), target_yaw=aim_yaw, dest_name="", tol_m=0.06, require_hold=aq_name, direct=True)
        if self.game.over or self.held_aquarq != aq_name:
            return False

        # Wind Kinova Gen3 back smoothly while keeping crystal upright, then whip forward & release jaws
        q_wind = _unwrap_continuous(
            np.array([0.0, -0.78, math.pi, -1.65, 0.0, -0.72, 0.0], dtype=float),
            self._arm_q_cmd,
        )
        q_whip = _unwrap_continuous(
            np.array([0.0, 0.72, math.pi, -0.45, 0.0, -1.10, 0.0], dtype=float),
            q_wind,
        )
        self.move_arm_smooth(q_wind, GRIP_CLOSE, 0.45)
        if self.game.over:
            return False

        n_whip = 18
        for k in range(1, n_whip + 1):
            if self.game.over:
                break
            frac = k / n_whip
            q_cmd = q_wind + frac * (q_whip - q_wind)
            grip = GRIP_OPEN if k >= 11 else GRIP_CLOSE
            self.step_control((0.0, 0.0, 0.0), q_cmd, grip)

        self.wait_seconds(1.35, label="hurl:ballistic_flight")
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.25)
        return aq_name in self.game.deposited_aquarqs
