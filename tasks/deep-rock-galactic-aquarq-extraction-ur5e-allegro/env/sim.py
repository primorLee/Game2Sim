"""Pure-physics MuJoCo 4.2.0 simulation runtime and shared robot skills for DRG Aquarq Extraction
using the Wheeled Universal Robots UR5e 6-DOF arm + Wonik Allegro 16-DOF 4-Finger Dexterous Hand.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. All Aquarq motion
and Launch Button presses happen solely through real MuJoCo multi-finger contact &
friction (`thumb_con >= 1` and `finger_con >= 1`, zero gluing, zero weld constraints,
zero teleportation). Every plan shares the exact same low-level skills (`drive_to`,
`extract_aquarq`, `deposit_aquarq`, `press_launch_button`, `wait_seconds`).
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

# Compact elbow-up UR5e configurations (palm +X facing world -Z, grip_site at base [0.44, 0.0, 0.68..0.72])
Q_HOME = np.array([2.282, -2.091, 2.537, 2.696, -0.711, 1.571], dtype=float)
Q_CARRY = np.array([2.282, -2.148, 2.449, 2.840, -0.711, 1.571], dtype=float)

# Wonik Allegro 16-DOF hand postures (measured in empty scene: 204 mm open, 8.6 mm closed pinch)
Q_AL_OPEN = np.array(
    [0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 1.25, 0.05, 0.05, 0.05],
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

BASE_MAX_YAW_FREE = 2.00
BASE_MAX_YAW_LOADED = 1.25
BASE_MAX_ACCEL = 3.2
BASE_MAX_ANG_ACCEL = 3.8


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _hand_down_mat(yaw: float) -> np.ndarray:
    """Proper SO(3) top-down Allegro hand orientation (det=+1): palm +X straight DOWN (-Z),
    3 fingers extending along +yaw and spaced laterally, opposing thumb on -yaw side."""
    return _rot_z(yaw) @ np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])


class AquarqExtractionEnv:
    """MuJoCo 4.2.0 runtime environment for Deep Rock Galactic Point Extraction (UR5e + Allegro)."""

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
        self._hand_q_cmd = Q_AL_OPEN.copy()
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

        self.button_qadr = int(m.jnt_qposadr[self._jnt("launch_button_joint")])
        self.button_sid = self._site("launch_button_site")
        self.button_vis_gid = self._geom("launch_btn_v")

        # Robot body & bilateral multi-finger collision geom sets (thumb vs index/middle/ring fingers)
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

        # Short equilibrium settle (0.04 s) with zero base commands
        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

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

    def finger_aperture_m(self) -> float:
        """Measured thumbtip-to-middle-fingertip opening distance in meters."""
        p_th = self.data.xpos[self.th_tip_bid]
        p_mf = self.data.xpos[self.mf_tip_bid]
        return float(np.linalg.norm(p_th - p_mf))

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
    # Core physics step, real-contact detectors, Glyphid patrol, and 20 Hz recording
    # ------------------------------------------------------------------
    def _update_glyphid_cmd(self) -> None:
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

    def _resolve_hand_target(self, hand_des) -> np.ndarray:
        """Accept either a 16-DOF Allegro joint target vector or a scalar openness compatibility hint."""
        if np.ndim(hand_des) == 0:
            return Q_AL_OPEN if float(hand_des) >= 0.02 else Q_AL_CLOSE
        arr = np.asarray(hand_des, dtype=float)
        if arr.shape != (16,):
            raise ValueError(f"Expected 16-DOF Allegro target, got shape {arr.shape}")
        return arr

    def step_control(self, base_vel_des, arm_q_des, hand_des) -> None:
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

        self._arm_q_cmd = np.clip(np.asarray(arm_q_des, dtype=float), self.arm_lo, self.arm_hi)
        self._hand_q_cmd = np.clip(self._resolve_hand_target(hand_des), self.hand_lo, self.hand_hi)

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, self._hand_q_cmd):
            self.data.ctrl[aid] = val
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
        thumb_touch: dict[str, set[int]] = {name: set() for name in self.aquarq_info}
        finger_touch: dict[str, set[int]] = {name: set() for name in self.aquarq_info}
        robot_touch: set[str] = set()

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)
            for name, info in self.aquarq_info.items():
                gids = info["gids"]
                if g1 in gids or g2 in gids:
                    other = g2 if g1 in gids else g1
                    if other in self.thumb_gids:
                        thumb_touch[name].add(other)
                    if other in self.finger_gids:
                        finger_touch[name].add(other)
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # Bilateral 4-finger contact grasp: opposing thumb >= 1 AND index/middle/ring finger >= 1 (0 welds!)
        hand_closing = float(np.mean(self._hand_q_cmd[[1, 5, 9]])) > 0.55
        held_now = None
        for name, info in self.aquarq_info.items():
            apos = d.xpos[info["bid"]]
            avel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(avel[0] ** 2 + avel[1] ** 2 + avel[2] ** 2))
            has_thumb = len(thumb_touch[name]) >= 1
            has_finger = len(finger_touch[name]) >= 1
            grasped = has_thumb and has_finger and float(apos[2]) > 0.035 and hand_closing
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

        depth = self.button_depth()
        if self._button_monitor.step(DT_CTRL, depth):
            self.game.happen("launch_button_pressed", depth_m=depth)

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
            dq = Jpinv @ np.concatenate([ep, 0.9 * er]) + 0.04 * (np.eye(6) - Jpinv @ J) @ (q_ref - q)
            q = np.clip(q + np.clip(dq, -0.30, 0.30), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(self, q_target: np.ndarray, hand_target: np.ndarray, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        h0 = self._hand_q_cmd.copy()
        h_tgt = self._resolve_hand_target(hand_target)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control((0.0, 0.0, 0.0), q0 + s * (q_target - q0), h0 + s * (h_tgt - h0))

    # ------------------------------------------------------------------
    # Shared low-level robot skills (called identically by win, lose, shortcut, and agent)
    # ------------------------------------------------------------------
    def wait_seconds(self, duration_s: float, label: str = "wait") -> bool:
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
        timeout_s: float = 45.0,
        tol_m: float = 0.045,
        require_hold: str | None = None,
        speed_hint: int = 2,
        direct: bool = False,
        extra_obstacles: list[tuple[float, float, float, float]] | None = None,
    ) -> bool:
        """Drive wheeled mobile base along collision-free A* path to (target_xy, target_yaw)."""
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        if direct:
            path = [start_xy, tuple(target_xy)]
        else:
            base_obs = list(extra_obstacles) if extra_obstacles else []
            if not self.game.rule_on("glyphid_patrol"):
                gxy = self.visible_glyphid_state()["xy"]
                base_obs.append((gxy[0] - 0.36, gxy[1] - 0.36, gxy[0] + 0.36, gxy[1] + 0.36))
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
                    clearance=0.38,
                    step=0.22,
                    extra_obstacles=base_obs,
                )
            if base_path is None:
                base_path = shortest_path_2d(start_xy, target_xy, self._obs_static, clearance=0.38, step=0.22)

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
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._hand_q_cmd)

        for _ in range(6):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.06, 0.12)
        if arrived and dest_name and not self.game.over:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def extract_aquarq(self, aquarq_name: str, extra_obstacles=None) -> bool:
        """Drive to an alcove basalt rock pocket, enclose the Aquarq neck with all 4 Allegro fingers, and pull free."""
        if self.game.over or aquarq_name not in self.aquarq_info:
            return False
        spec = self.aquarq_info[aquarq_name]["spec"]
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)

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
        # Small lateral offset (+0.016 m along hand +Y) centers middle finger & thumb symmetrically on 72 mm neck face
        lat_off = R_grasp[:, 1] * 0.016

        q_pre = self.solve_ik(handle_p + lat_off + np.array([0.0, 0.0, 0.15]), R_grasp, Q_HOME, Q_HOME, steps=70)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.28)
        q_grasp = self.solve_ik(handle_p + lat_off + np.array([0.0, 0.0, -0.012]), R_grasp, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.30)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.05)
        # Close all 4 fingers (3 fingers + opposing thumb) onto the 36 mm crystal neck by real friction
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.30)
        # Pull straight vertically out of basalt socket and retract to compact carry pose
        q_pull = self.solve_ik(handle_p + lat_off + np.array([0.0, 0.0, 0.26]), R_grasp, q_grasp, Q_CARRY, steps=70)
        self.move_arm_smooth(q_pull, Q_AL_CLOSE, 0.36)
        self.move_arm_smooth(Q_CARRY, Q_AL_CLOSE, 0.32)
        return self.held_aquarq == aquarq_name

    def deposit_aquarq(self, chute_idx: int, direct: bool = False) -> bool:
        """Carry held Aquarq to Minehead chute `chute_idx`, lift over raised collar, lower into slot, and release."""
        aq_name = self.held_aquarq
        chutes = self.layout["minehead"]["chutes"]
        if self.game.over or aq_name is None or not (0 <= chute_idx < len(chutes)):
            return False
        ch = chutes[chute_idx]
        cx, cy = float(ch["pos"][0]), float(ch["pos"][1])
        stand_xy = tuple(ch["stand"])
        if not direct:
            pre_xy = (stand_xy[0], stand_xy[1] - 0.34)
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
            tol_m=0.035,
            require_hold=aq_name,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over or self.held_aquarq != aq_name:
            return False

        self.set_action_label(f"deposit:{ch['name']}", speed_hint=1)
        R_dep = _hand_down_mat(float(ch["stand_yaw"]))

        # Lift vertically into R_dep orientation first, then measure crystal offset in R_dep so it seats dead-center in chute
        p_cur = self.data.site_xpos[self.grip_sid].copy()
        p_high = np.array([p_cur[0], p_cur[1], max(0.80, float(p_cur[2]))], dtype=float)
        q_cur = self._arm_q_cmd.copy()
        q_cur = self.solve_ik(p_high, R_dep, q_cur, Q_CARRY, steps=55)
        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.18)

        p_now = self.data.site_xpos[self.grip_sid].copy()
        ap_now = self.aquarq_pos(aq_name)
        off_x = float(np.clip(ap_now[0] - p_now[0], -0.045, 0.045))
        off_y = float(np.clip(ap_now[1] - p_now[1], -0.045, 0.045))
        p_over = np.array([cx - off_x, cy - off_y, 0.80], dtype=float)
        p_seat = np.array([cx - off_x, cy - off_y, 0.51], dtype=float)

        for frac in (0.5, 1.0):
            if self.game.over:
                break
            pt = p_now + frac * (p_over - p_now)
            q_cur = self.solve_ik(pt, R_dep, q_cur, Q_CARRY, steps=55)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.15)
        for frac in (0.5, 1.0):
            if self.game.over:
                break
            pt = p_over + frac * (p_seat - p_over)
            q_cur = self.solve_ik(pt, R_dep, q_cur, Q_HOME, steps=55)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.16)

        # Open all 4 fingers cleanly above the collar and lift straight up
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.20)
        q_ret = self.solve_ik(p_over, R_dep, q_cur, Q_HOME, steps=55)
        self.move_arm_smooth(q_ret, Q_AL_OPEN, 0.22)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)

        t0 = self.game.seconds
        while not self.game.over and aq_name not in self.game.deposited_aquarqs and (self.game.seconds - t0) < 0.65:
            self.step_control((0.0, 0.0, 0.0), Q_HOME, Q_AL_OPEN)
        return aq_name in self.game.deposited_aquarqs

    def press_launch_button(self, direct: bool = False) -> bool:
        """Drive to Minehead Launch Console and physically depress the red Launch Button with closed Allegro fist."""
        if self.game.over:
            return False
        btn = self.layout["minehead"]["launch_button"]
        ok = self.drive_to(
            tuple(btn["stand"]),
            target_yaw=float(btn["stand_yaw"]),
            dest_name="minehead_launch_button",
            tol_m=0.020,
            speed_hint=1,
            direct=direct,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("press:launch_button", speed_hint=1)
        bp = self.data.site_xpos[self.button_sid].copy()
        # Rotate wrist -90 deg around Z so UR5e wrist_2_link clears the Minehead hull & console bezel completely
        R_push = _hand_down_mat(float(btn["stand_yaw"]) - math.pi / 2.0)

        q_above = self.solve_ik(bp + np.array([0.0, 0.0, 0.11]), R_push, Q_HOME, Q_HOME, steps=70)
        self.move_arm_smooth(q_above, Q_AL_FIST, 0.28)
        q_touch = self.solve_ik(bp + np.array([0.0, 0.0, 0.020]), R_push, q_above, Q_HOME, steps=65)
        self.move_arm_smooth(q_touch, Q_AL_FIST, 0.18)
        q_press = self.solve_ik(bp + np.array([0.0, 0.0, -0.055]), R_push, q_touch, Q_HOME, steps=70)
        self.move_arm_smooth(q_press, Q_AL_FIST, 0.22)
        self.move_arm_smooth(q_press, Q_AL_FIST, 0.24)
        if not self.game.over:
            self.move_arm_smooth(q_above, Q_AL_OPEN, 0.20)
            self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)
        return bool(self.game.minehead_launched)

    def hurl_aquarq(self, target_xy: tuple[float, float]) -> bool:
        """Pure-physics ballistic fling toward `target_xy` (used by shortcut plan to test throw guard)."""
        aq_name = self.held_aquarq
        if self.game.over or aq_name is None:
            return False

        self.set_action_label(f"hurl:{aq_name}", speed_hint=1)
        rx, ry = self.robot_xy()
        aim_yaw = math.atan2(target_xy[1] - ry, target_xy[0] - rx)
        self.drive_to((rx, ry), target_yaw=aim_yaw, dest_name="", tol_m=0.03, require_hold=aq_name, direct=True)
        if self.game.over or self.held_aquarq != aq_name:
            return False

        # Natural forward pitch: rotate wrist_3 so 3 fingers cradle Aquarq from behind,
        # wind shoulder back smoothly, then whip forward-upward while releasing fingers mid-arc.
        lift0, elb0 = -2.50, 2.05
        lift1, elb1 = -0.42, 0.52
        w1_0 = math.pi - (lift0 + elb0)
        w1_1 = math.pi - (lift1 + elb1)
        q_wind = np.array([3.28, lift0, elb0, w1_0, -math.pi / 2.0, -1.571], dtype=float)
        q_whip = np.array([3.28, lift1, elb1, w1_1, -math.pi / 2.0, -1.571], dtype=float)
        self.move_arm_smooth(q_wind, Q_AL_CLOSE, 0.65)
        self.move_arm_smooth(q_wind, Q_AL_CLOSE, 0.08)
        if self.game.over:
            return False

        n_whip = 18
        for k in range(1, n_whip + 1):
            if self.game.over:
                break
            frac = k / n_whip
            q_cmd = q_wind + frac * (q_whip - q_wind)
            h_cmd = Q_AL_OPEN if k >= 11 else Q_AL_CLOSE
            self.step_control((0.0, 0.0, 0.0), q_cmd, h_cmd)

        self.wait_seconds(1.45, label="hurl:ballistic_flight")
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.25)
        return aq_name in self.game.deposited_aquarqs
