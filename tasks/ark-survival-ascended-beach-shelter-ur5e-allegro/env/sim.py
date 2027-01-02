"""Pure-physics MuJoCo 4.2.0 simulation runtime, Territorial Raptor patrol, and shared robot skills.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. All shelter wall
beams, the woven thatch door panel, and the hinged wooden doorway security bar
latch move solely through real MuJoCo contacts and friction (zero weld constraints,
zero gluing, zero teleportation). All plans share the exact same low-level robot
skills (`drive_to`, `grasp_material`, `seat_panel`, `throw_shelter_latch`,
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
    FloorShoveMonitor,
    Held,
    ShelterSlotMonitor,
    ThrowMonitor,
    line_of_sight_blocked,
)
from env.layout import (
    DINO_CORRIDOR_Y_HALF,
    LATCH_GRIP_LEN,
    LATCH_PIVOT_Z,
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    SUPPLY_Y,
    dino_patrol_pose,
    occluder_boxes,
    shortest_path_2d,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

# Canonical Universal Robots UR5e 6-DOF arm & Wonik Allegro 16-DOF hand configurations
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

# True elbow-up front-facing UR5e home/carry poses (forearm_z >= 0.80 m everywhere, grip_site at x=0.46 m, z=0.78/0.84 m)
Q_HOME = np.array([0.4738, -1.0274, -2.0939, -0.4803, 1.1400, 1.7747], dtype=float)
Q_CARRY = np.array([0.4707, -1.0438, -1.9335, -0.6234, 1.1429, 1.7731], dtype=float)

Q_AL_OPEN = np.array(
    [0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 1.25, 0.05, 0.05, 0.05],
    dtype=float,
)
Q_AL_THUMB_OUT = np.array(
    [0.0, 1.55, 1.40, 1.35, 0.0, 1.55, 1.40, 1.35, 0.0, 1.55, 1.40, 1.35, 0.28, -0.10, -0.18, -0.16],
    dtype=float,
)
Q_AL_J1_OUT = np.array(
    [0.0, -0.18, 1.40, 1.35, 0.0, -0.18, 1.40, 1.35, 0.0, -0.18, 1.40, 1.35, 0.28, -0.10, -0.18, -0.16],
    dtype=float,
)
Q_AL_RELEASE = np.array(
    [0.0, -0.18, -0.16, -0.16, 0.0, -0.18, -0.16, -0.16, 0.0, -0.18, -0.16, -0.16, 0.28, -0.10, -0.18, -0.16],
    dtype=float,
)
Q_AL_CLOSE = np.array(
    [0.0, 1.55, 1.40, 1.35, 0.0, 1.55, 1.40, 1.35, 0.0, 1.55, 1.40, 1.35, 1.38, 0.25, 1.10, 0.80],
    dtype=float,
)

# Identical physical mobile-base motion limits shared by every plan
BASE_MAX_SPEED_FREE = 2.45
BASE_MAX_SPEED_LOADED = 1.98
BASE_MAX_YAW_FREE = 2.60
BASE_MAX_YAW_LOADED = 1.75
BASE_MAX_ACCEL = 4.6
BASE_MAX_ANG_ACCEL = 4.8

DINO_CHASE_SPEED = 2.35
DINO_PATROL_GAIN = 3.2
DINO_YAW_RATE = 4.8


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _hand_down_mat(yaw: float, pitch_delta: float = 0.0) -> np.ndarray:
    """Proper SO(3) top-down Allegro hand pose: open fingertips and thumbtip level in Z, opposing along yaw."""
    ca, sa = math.cos(0.415 + pitch_delta), math.sin(0.415 + pitch_delta)
    return _rot_z(yaw) @ np.array([[-sa, 0.0, ca], [0.0, 1.0, 0.0], [-ca, 0.0, -sa]])


class BeachShelterEnv:
    """MuJoCo 4.2.0 runtime environment for ARK: Survival Ascended beach shelter construction."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_direct = static_obstacles(layout, include_racks=True, include_dino_corridor=False)
        self._obs_safe = static_obstacles(layout, include_racks=True, include_dino_corridor=True)
        self._occluders = occluder_boxes(layout)

        # Physical event detectors (fed every 100 Hz control step)
        materials = list(layout["materials"])
        slots = list(layout["shelter"]["slots"])
        self._grasp_held = {m["name"]: Held(start_s=0.05, end_s=0.08) for m in materials}
        self._slot_monitors = {
            sl["name"]: ShelterSlotMonitor(
                expected_kind=sl["kind"],
                hold_s=float(game.number["slot_settle_hold_s"]),
            )
            for sl in slots
        }
        self._shove_monitors = {
            m["name"]: FloorShoveMonitor(max_slide_m=float(game.number["floor_shove_dist_m"]))
            for m in materials
        }
        self._throw_monitors = {
            m["name"]: ThrowMonitor(min_horiz_speed_mps=float(game.number["throw_speed_mps"]))
            for m in materials
        }
        self._latch_held = Held(start_s=float(game.number["latch_hold_s"]), end_s=0.10)
        self._campfire_held = Held(start_s=float(game.number["campfire_strike_hold_s"]), end_s=0.10)
        self._striker_touched = False
        self._attack_held = Held(start_s=float(game.number["dinosaur_attack_hold_s"]), end_s=0.08)
        self._unlatched_depart_held = Held(start_s=0.15, end_s=0.10)

        # Runtime state
        self.held_material: str | None = None
        self.dino_aggro = False
        self._current_action = "idle"
        self._speed_hint = 1
        self._base_vel_cmd = np.zeros(3, dtype=float)
        self._arm_q_cmd = Q_HOME.copy()
        self._hand_q_cmd = Q_AL_OPEN.copy()
        self._hand_closed = False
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

        self.dino_jids = [self._jnt("dino_x"), self._jnt("dino_y"), self._jnt("dino_yaw")]
        self.dino_qadr = [int(m.jnt_qposadr[j]) for j in self.dino_jids]
        self.dino_dadr = [int(m.jnt_dofadr[j]) for j in self.dino_jids]
        self.dino_aids = [self._act("act_dino_x"), self._act("act_dino_y"), self._act("act_dino_yaw")]
        self.dino_bid = self._body("raptor_dino")
        self.dino_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == self.dino_bid and m.geom_contype[g] > 0}
        self.dino_beacon_gid = self._geom("dino_beacon")
        self.dino_ring_gid = self._geom("dino_aggro_ring")
        self.dino_crest1_gid = self._geom("dino_crest_1")
        self.dino_crest2_gid = self._geom("dino_crest_2")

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
        self.th_tip_bid = self._body("th_tip")
        self.mf_tip_bid = self._body("mf_tip")
        self.grip_sid = self._site("grip_site")
        self.robot_bid = self._body("robot_base")

        # Robot body & bilateral multi-finger geom sets for real MuJoCo contact detection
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

        # Shelter doorway security bar latch & camp lantern indicator
        self.latch_jid = self._jnt("shelter_latch_hinge")
        self.latch_qadr = int(m.jnt_qposadr[self.latch_jid])
        self.latch_tip_sid = self._site("shelter_latch_tip")
        self.signal_lamp_gid = self._geom("shelter_signal_lamp")

        # Beach campfire sliding flint-striker carriage & flame indicators
        self.campfire_jid = self._jnt("campfire_striker_slide")
        self.campfire_qadr = int(m.jnt_qposadr[self.campfire_jid])
        self.campfire_striker_sid = self._site("campfire_striker_site")
        cf_bid = self._body("campfire_striker")
        self.striker_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == cf_bid and m.geom_contype[g] > 0}
        self.campfire_embers_gid = self._geom("campfire_embers_v")
        self.campfire_flame_outer_gid = self._geom("campfire_flame_outer")
        self.campfire_flame_outer_b_gid = self._geom("campfire_flame_outer_b")
        self.campfire_flame_mid_gid = self._geom("campfire_flame_mid")
        self.campfire_flame_mid_b_gid = self._geom("campfire_flame_mid_b")
        self.campfire_flame_core_gid = self._geom("campfire_flame_core")
        self.campfire_light_id = mujoco.mj_name2id(m, obj.mjOBJ_LIGHT, "campfire_glow")

        self._mat_led_unlatched = self._mat("led_unlatched")
        self._mat_led_secured = self._mat("led_secured")
        self._mat_embers_off = self._mat("embers_off")
        self._mat_embers_lit = self._mat("embers_lit")
        self._mat_flame_off = self._mat("flame_off")
        self._mat_flame_outer = self._mat("flame_outer")
        self._mat_flame_mid = self._mat("flame_mid")
        self._mat_flame_core = self._mat("flame_core")
        self._mat_dino_beacon_patrol = self._mat("dino_beacon_patrol")
        self._mat_dino_beacon_aggro = self._mat("dino_beacon_aggro")
        self._mat_dino_ring_patrol = self._mat("dino_ring_patrol")
        self._mat_dino_ring_aggro = self._mat("dino_ring_aggro")
        self._mat_dino_crest_patrol = self._mat("dino_crest_patrol")
        self._mat_dino_crest_aggro = self._mat("dino_crest_aggro")

        self.slot_specs: dict[str, dict] = {sl["name"]: sl for sl in self.layout["shelter"]["slots"]}

        self.material_info: dict[str, dict] = {}
        for mat in self.layout["materials"]:
            name = mat["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.material_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "handle_sid": self._site(f"{name}_handle"),
                "kind": mat["kind"],
                "handle_z": 0.405 if mat["kind"] == "door_panel" else 0.390,
                "spec": mat,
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

        dx, dy, dyaw = dino_patrol_pose(self.layout, 0.0)
        d.qpos[self.dino_qadr[0]] = dx
        d.qpos[self.dino_qadr[1]] = dy
        d.qpos[self.dino_qadr[2]] = dyaw

        for adr, val in zip(self.arm_qadr, Q_HOME):
            d.qpos[adr] = val
        for adr, val in zip(self.hand_qadr, Q_AL_OPEN):
            d.qpos[adr] = val

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, Q_AL_OPEN):
            d.ctrl[aid] = val
        mujoco.mj_forward(m, d)

        # Short equilibrium settle (0.04 s) with zero commands
        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

        self._striker_touched = False
        self.model.light_diffuse[self.campfire_light_id] = [0.0, 0.0, 0.0]

        self.start_state = {
            "bypass_side": int(self.layout["bypass_side"]),
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "dino": [round(float(d.qpos[a]), 3) for a in self.dino_qadr],
            "ridge": [round(v, 3) for v in self.layout["ridge"]["pos"]],
            "shelter": [round(v, 3) for v in self.layout["shelter"]["pos"]],
            "campfire": [round(v, 3) for v in self.layout["campfire"]["pos"]],
            "latch": [round(v, 3) for v in self.layout["shelter"]["latch"]["pos"]],
            "materials": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in sorted(self.material_info.items())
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

    def dino_xy(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.dino_qadr[0]]), float(self.data.qpos[self.dino_qadr[1]]))

    def dino_yaw(self) -> float:
        return float(self.data.qpos[self.dino_qadr[2]])

    def material_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.material_info[name]["bid"]].copy()

    def material_yaw(self, name: str) -> float:
        R = self.data.xmat[self.material_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def material_tilt_deg(self, name: str) -> float:
        R = self.data.xmat[self.material_info[name]["bid"]].reshape(3, 3)
        cos_t = max(-1.0, min(1.0, float(R[2, 2])))
        return math.degrees(math.acos(cos_t))

    def latch_angle(self) -> float:
        return float(self.data.qpos[self.latch_qadr])

    def campfire_striker_pos(self) -> float:
        return float(self.data.qpos[self.campfire_qadr])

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
    # Territorial Raptor physics controller (patrol + unobstructed corridor aggro)
    # ------------------------------------------------------------------
    def _update_dino_control(self) -> None:
        rx, ry = self.robot_xy()
        dx, dy = self.dino_xy()
        dyaw = self.dino_yaw()
        dist = math.hypot(rx - dx, ry - dy)

        aggro_enabled = "dinosaur_aggro_enforcement" not in self.game.off
        aggro_r = float(self.game.number["dinosaur_aggro_radius_m"])
        in_central_corridor = abs(ry) <= DINO_CORRIDOR_Y_HALF
        blocked = line_of_sight_blocked((dx, dy), (rx, ry), self._occluders)

        if aggro_enabled and (not blocked) and ((in_central_corridor and dist <= aggro_r) or dist <= 1.10):
            if not self.dino_aggro:
                self.dino_aggro = True
                self.game.happen(
                    "dinosaur_aggro",
                    robot_xy=[round(rx, 3), round(ry, 3)],
                    dino_xy=[round(dx, 3), round(dy, 3)],
                    distance_m=round(dist, 3),
                )

        if aggro_enabled and self.dino_aggro:
            vx_d, vy_d = rx - dx, ry - dy
            dnorm = max(math.hypot(vx_d, vy_d), 1e-6)
            vx = DINO_CHASE_SPEED * vx_d / dnorm
            vy = DINO_CHASE_SPEED * vy_d / dnorm
            des_yaw = math.atan2(vy_d, vx_d)
            vw = float(np.clip(4.2 * _wrap_angle(des_yaw - dyaw), -DINO_YAW_RATE, DINO_YAW_RATE))
        else:
            tx, ty, tyaw = dino_patrol_pose(self.layout, self.game.seconds)
            vx = float(np.clip(DINO_PATROL_GAIN * (tx - dx), -1.20, 1.20))
            vy = float(np.clip(DINO_PATROL_GAIN * (ty - dy), -1.20, 1.20))
            vw = float(np.clip(3.4 * _wrap_angle(tyaw - dyaw), -DINO_YAW_RATE, DINO_YAW_RATE))

        self.data.ctrl[self.dino_aids[0]] = vx
        self.data.ctrl[self.dino_aids[1]] = vy
        self.data.ctrl[self.dino_aids[2]] = vw

    # ------------------------------------------------------------------
    # Core physics step, real-contact detectors, and 20 Hz recording
    # ------------------------------------------------------------------
    def finger_aperture_m(self) -> float:
        """Measured physical thumbtip-to-middle-fingertip span in meters."""
        return float(np.linalg.norm(self.data.xpos[self.mf_tip_bid] - self.data.xpos[self.th_tip_bid]))

    def step_control(self, base_vel_des, arm_q_des, hand_q_des) -> None:
        """Advance simulation by one control step (0.01 s = 5 physics steps of 0.002 s)."""
        if self.game.over:
            return

        loaded = self.held_material is not None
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
        if np.ndim(hand_q_des) == 0:
            # Scalar convenience: 0.0 = closed, >=0.04 = open
            frac = max(0.0, min(1.0, float(hand_q_des) / 0.04))
            hq = Q_AL_CLOSE + frac * (Q_AL_OPEN - Q_AL_CLOSE)
        else:
            hq = np.asarray(hand_q_des, dtype=float)
        self._hand_q_cmd = np.clip(hq, self.hand_lo, self.hand_hi)
        self._hand_closed = float(np.mean(self._hand_q_cmd[[1, 5, 9]])) > 0.55

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, self._hand_q_cmd):
            self.data.ctrl[aid] = val

        self._update_dino_control()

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
        dino_robot_contact = False

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)
            if (g1 in self.dino_gids and g2 in self.robot_gids) or (g2 in self.dino_gids and g1 in self.robot_gids):
                dino_robot_contact = True
            if (g1 in self.striker_gids and g2 in self.robot_gids) or (g2 in self.striker_gids and g1 in self.robot_gids):
                self._striker_touched = True
            for name, info in self.material_info.items():
                gids = info["gids"]
                if g1 in gids or g2 in gids:
                    other = g2 if g1 in gids else g1
                    if other in self.thumb_gids:
                        thumb_con[name] = thumb_con.get(name, 0) + 1
                    if other in self.finger_gids:
                        finger_con[name] = finger_con.get(name, 0) + 1
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # 1. Real bilateral multi-finger contact grasp (thumb >= 1 AND finger >= 1, zero welds!)
        held_now = None
        mat_states: dict[str, tuple[np.ndarray, float, float, bool]] = {}
        for name, info in self.material_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            tilt = self.material_tilt_deg(name)
            grasped = (
                thumb_con.get(name, 0) >= 1
                and finger_con.get(name, 0) >= 1
                and float(ppos[2]) > 0.020
                and self._hand_closed
            )
            ev = self._grasp_held[name].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen("material_picked_up", material=name, kind=info["kind"])
            elif ev == "ended":
                self.game.happen("material_dropped", material=name)
            is_held = self._grasp_held[name].on
            if is_held:
                held_now = name
            mat_states[name] = (ppos, spd, tilt, is_held)

            shove_d = self._shove_monitors[name].step(
                DT_CTRL,
                (float(ppos[0]), float(ppos[1])),
                float(ppos[2]),
                spd,
                is_held=is_held,
                robot_touching=(name in robot_touch),
            )
            if shove_d > 0.0:
                self.game.happen("material_shoved_on_floor", material=name, distance_m=shove_d)

            throw_v = self._throw_monitors[name].step(
                DT_CTRL,
                is_held=is_held,
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
            )
            if throw_v > 0.0:
                self.game.happen("material_thrown", material=name, speed_mps=throw_v)

        self.held_material = held_now

        # 2. Recessed shelter slot seating monitors (4 timber wall beams + 1 woven thatch door panel)
        for sname, sspec in self.slot_specs.items():
            mon = self._slot_monitors[sname]
            if mon.seated_material is not None:
                continue
            sx, sy = sspec["pos"]
            best_name = None
            best_kind = None
            best_rel = None
            best_z = 9.0
            best_tilt = 90.0
            best_spd = 9.0
            best_held = True
            best_dist = 9.0
            for mname, info in self.material_info.items():
                if mname in self.game.seated_materials:
                    continue
                ppos, spd, tilt, is_held = mat_states[mname]
                rx_m, ry_m = float(ppos[0]) - sx, float(ppos[1]) - sy
                dist = math.hypot(rx_m, ry_m)
                if dist < best_dist:
                    best_dist = dist
                    best_name = mname
                    best_kind = info["kind"]
                    best_rel = (rx_m, ry_m)
                    best_z = float(ppos[2])
                    best_tilt = tilt
                    best_spd = spd
                    best_held = is_held
            seated = mon.step(
                DT_CTRL,
                material_name=best_name,
                material_kind=best_kind,
                rel_xy=best_rel,
                z_m=best_z,
                tilt_deg=best_tilt,
                speed_mps=best_spd,
                is_held=best_held,
            )
            if seated is not None:
                self.game.happen(
                    "panel_seated",
                    slot=sname,
                    material=seated,
                    kind=self.material_info[seated]["kind"],
                )

        # 3. Physical hinged wooden doorway security bar latch detector (>= 45 deg = 0.7854 rad)
        ang = self.latch_angle()
        if self._latch_held.step(DT_CTRL, ang >= float(self.game.number["latch_lock_angle_rad"])) == "began":
            self.game.happen("shelter_latch_thrown", angle_rad=round(ang, 3))

        # 3b. Physical sliding beach campfire flint-striker detector (>= 0.20 m after robot push contact)
        slide_m = self.campfire_striker_pos()
        struck = self._striker_touched and (slide_m >= float(self.game.number["campfire_strike_dist_m"]))
        if self._campfire_held.step(DT_CTRL, struck) == "began":
            self.game.happen("campfire_ignited", slide_m=round(slide_m, 3))

        # 4. Unlatched-shelter departure detector (flags shortcut leaving all 5 seated panels unlatched)
        rx, ry = self.robot_xy()
        lstand = self.layout["shelter"]["latch"]["stand"]
        departed_unlatched = (
            self.game.all_panels_seated
            and (not self.game.shelter_latched)
            and math.hypot(rx - lstand[0], ry - lstand[1]) > 0.90
        )
        if self._unlatched_depart_held.step(DT_CTRL, departed_unlatched) == "began":
            self.game.happen("shelter_left_unlatched")

        # 5. Territorial Raptor physical attack detector
        dx, dy = self.dino_xy()
        ddist = math.hypot(rx - dx, ry - dy)
        attack_hit = dino_robot_contact or (ddist <= float(self.game.number["dinosaur_attack_radius_m"]))
        if self._attack_held.step(DT_CTRL, attack_hit) == "began":
            if "dinosaur_aggro_enforcement" not in self.game.off:
                # Force Allegro fingers open on physical dinosaur pounce so any carried material drops naturally
                self._hand_q_cmd = Q_AL_OPEN.copy()
                self._hand_closed = False
                for aid, val in zip(self.hand_aids, Q_AL_OPEN):
                    self.data.ctrl[aid] = val
            self.game.happen(
                "dinosaur_attack",
                robot_xy=[round(rx, 3), round(ry, 3)],
                dino_xy=[round(dx, 3), round(dy, 3)],
                distance_m=round(ddist, 3),
                body_contact=bool(dino_robot_contact),
            )

    def _update_visual_indicators(self) -> None:
        self.model.geom_matid[self.signal_lamp_gid] = (
            self._mat_led_secured if self.game.shelter_latched else self._mat_led_unlatched
        )
        lit = bool(self.game.campfire_ignited)
        self.model.geom_matid[self.campfire_embers_gid] = self._mat_embers_lit if lit else self._mat_embers_off
        self.model.geom_matid[self.campfire_flame_outer_gid] = self._mat_flame_outer if lit else self._mat_flame_off
        self.model.geom_matid[self.campfire_flame_outer_b_gid] = self._mat_flame_outer if lit else self._mat_flame_off
        self.model.geom_matid[self.campfire_flame_mid_gid] = self._mat_flame_mid if lit else self._mat_flame_off
        self.model.geom_matid[self.campfire_flame_mid_b_gid] = self._mat_flame_mid if lit else self._mat_flame_off
        self.model.geom_matid[self.campfire_flame_core_gid] = self._mat_flame_core if lit else self._mat_flame_off
        self.model.light_diffuse[self.campfire_light_id] = [0.22, 0.10, 0.03] if lit else [0.0, 0.0, 0.0]
        alert = self.dino_aggro and ("dinosaur_aggro_enforcement" not in self.game.off)
        self.model.geom_matid[self.dino_beacon_gid] = (
            self._mat_dino_beacon_aggro if alert else self._mat_dino_beacon_patrol
        )
        self.model.geom_matid[self.dino_ring_gid] = (
            self._mat_dino_ring_aggro if alert else self._mat_dino_ring_patrol
        )
        crest_mat = self._mat_dino_crest_aggro if alert else self._mat_dino_crest_patrol
        self.model.geom_matid[self.dino_crest1_gid] = crest_mat
        self.model.geom_matid[self.dino_crest2_gid] = crest_mat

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
            "held_material": self.held_material,
            "slots_seated": len(self.game.seated_slots),
            "campfire_ignited": bool(self.game.campfire_ignited),
            "shelter_latched": bool(self.game.shelter_latched),
            "dino_aggro": bool(self.dino_aggro),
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
        steps: int = 75,
    ) -> np.ndarray:
        """Damped least-squares UR5e 6-DOF arm IK with exact quaternion orientation error."""
        m, d = self.model, self.data
        dtmp = self._ik_data
        dtmp.qpos[:] = d.qpos[:]
        q = np.array([d.qpos[a] for a in self.arm_qadr]) if q_init is None else np.array(q_init, dtype=float)
        q_ref = Q_HOME if q_ref is None else np.asarray(q_ref, dtype=float)
        jacp = np.zeros((3, m.nv))
        jacr = np.zeros((3, m.nv))
        qt = np.zeros(4)
        qc = np.zeros(4)
        er_loc = np.zeros(3)
        mujoco.mju_mat2Quat(qt, np.ascontiguousarray(target_mat, dtype=float).ravel())
        for _ in range(steps):
            for adr, val in zip(self.arm_qadr, q):
                dtmp.qpos[adr] = val
            mujoco.mj_fwdPosition(m, dtmp)
            ep = target_pos - dtmp.site_xpos[self.grip_sid]
            Rc = dtmp.site_xmat[self.grip_sid].reshape(3, 3)
            mujoco.mju_mat2Quat(qc, dtmp.site_xmat[self.grip_sid])
            mujoco.mju_subQuat(er_loc, qt, qc)
            er = Rc @ er_loc
            if np.linalg.norm(ep) < 5e-4 and np.linalg.norm(er) < 2e-3:
                break
            mujoco.mj_jacSite(m, dtmp, jacp, jacr, self.grip_sid)
            J = np.vstack([jacp[:, self.arm_dadr], jacr[:, self.arm_dadr]])
            Jpinv = J.T @ np.linalg.inv(J @ J.T + 0.0025 * np.eye(6))
            dq = Jpinv @ np.concatenate([ep, 0.9 * er]) + 0.08 * (np.eye(6) - Jpinv @ J) @ (q_ref - q)
            q = np.clip(q + np.clip(dq, -0.26, 0.26), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(self, q_target: np.ndarray, hand_target: np.ndarray, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        h0 = self._hand_q_cmd.copy()
        ht = np.asarray(hand_target, dtype=float)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control((0.0, 0.0, 0.0), q0 + s * (q_target - q0), h0 + s * (ht - h0))

    # ------------------------------------------------------------------
    # Shared low-level robot skills (called identically by every plan)
    # ------------------------------------------------------------------
    def wait_seconds(self, duration_s: float, label: str = "idle") -> bool:
        self.set_action_label(label, speed_hint=1)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for _ in range(n):
            if self.game.over:
                return False
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
        return True

    def _wait_patrol_clearance_if_needed(self, next_wp: tuple[float, float]) -> None:
        """Pause briefly if the Raptor is sweeping close to an exposed apron waypoint."""
        waited = False
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < 2.2:
            rx, ry = self.robot_xy()
            dx, dy = self.dino_xy()
            blocked_wp = line_of_sight_blocked((dx, dy), next_wp, self._occluders)
            d_wp = math.hypot(next_wp[0] - dx, next_wp[1] - dy)
            d_cur = math.hypot(rx - dx, ry - dy)
            if (not blocked_wp) and d_wp < 1.75 and d_cur > 1.35:
                if not waited:
                    waited = True
                    self.game.happen("patrol_clearance_wait", distance_m=round(d_wp, 3))
                self.wait_seconds(0.20, label="wait:patrol_clearance")
            else:
                break

    def drive_to(
        self,
        target_xy: tuple[float, float],
        target_yaw: float | None = None,
        dest_name: str = "",
        avoid_dinosaur_corridor: bool = True,
        timeout_s: float = 42.0,
        tol_m: float = 0.04,
        require_hold_material: str | None = None,
        speed_hint: int = 2,
        direct: bool = False,
    ) -> bool:
        """Drive wheeled mobile base along A* path to (target_xy, target_yaw).

        `avoid_dinosaur_corridor=True` routes along the Coastal Boulder Ridge Bypass
        Trail behind the volcanic basalt ridge and checks patrol clearance windows;
        `avoid_dinosaur_corridor=False` cuts straight across the shorter direct
        central sandy corridor right through the Territorial Raptor's patrol zone.
        """
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        obs = self._obs_safe if avoid_dinosaur_corridor else self._obs_direct
        if direct:
            path = [start_xy, tuple(target_xy)]
        else:
            clr = ROBOT_CLEARANCE_LOADED if self.held_material is not None else ROBOT_CLEARANCE_FREE
            path = shortest_path_2d(start_xy, target_xy, obs, clearance=clr, step=0.24)
            if path is None:
                path = shortest_path_2d(start_xy, target_xy, obs, clearance=0.38, step=0.24)
            if path is None:
                path = [start_xy, tuple(target_xy)]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        for wp_idx, wp in enumerate(waypoints):
            if avoid_dinosaur_corridor and (not direct):
                self._wait_patrol_clearance_if_needed(wp)
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.10
            while not self.game.over and (self.game.seconds - t_start) < timeout_s:
                if require_hold_material is not None and self.held_material != require_hold_material:
                    return False
                rx, ry = self.robot_xy()
                ryaw = self.robot_yaw()
                dx, dy = wp[0] - rx, wp[1] - ry
                dist = math.hypot(dx, dy)
                des_yaw = (
                    target_yaw
                    if (target_yaw is not None and (direct or (is_last and dist < 0.55)))
                    else math.atan2(dy, dx)
                )
                yaw_err = _wrap_angle(des_yaw - ryaw) if des_yaw is not None else 0.0
                if (
                    dist <= wp_tol
                    and (not is_last or self.robot_speed() <= 0.14)
                    and (not is_last or target_yaw is None or abs(yaw_err) <= 0.05)
                ):
                    break

                loaded = self.held_material is not None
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
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._hand_q_cmd)

        brake_steps = 32 if dest_name else 12
        brake_v = 0.020 if dest_name else 0.05
        for _ in range(brake_steps):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
            if self.robot_speed() <= brake_v and abs(float(self.data.qvel[self.base_dadr[2]])) <= 0.04:
                break

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.06, 0.12)
        if arrived and dest_name:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def grasp_material(self, material_name: str, avoid_dinosaur_corridor: bool = True) -> bool:
        """Drive to `material_name` on the North coastal rack, pinch its top handle with 4 fingers, and lift cleanly."""
        if self.game.over or material_name not in self.material_info:
            return False
        spec = self.material_info[material_name]["spec"]
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)
        pre_xy = (float(spec["stand"][0]), float(SUPPLY_Y - 0.96))
        ok_pre = self.drive_to(
            pre_xy,
            target_yaw=float(spec["stand_yaw"]),
            dest_name="",
            avoid_dinosaur_corridor=avoid_dinosaur_corridor,
            tol_m=0.06,
            speed_hint=2,
        )
        if not ok_pre or self.game.over:
            return False
        ok = self.drive_to(
            tuple(spec["stand"]),
            target_yaw=float(spec["stand_yaw"]),
            dest_name=f"pickup_{material_name}",
            avoid_dinosaur_corridor=avoid_dinosaur_corridor,
            tol_m=0.03,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{material_name}", speed_hint=1)
        handle_p = self.data.site_xpos[self.material_info[material_name]["handle_sid"]].copy()
        # Handle bar is 34 mm thick along local Y; fingers (+Z) vs thumb (-Z) oppose along material_yaw + pi/2
        jaw_yaw = _wrap_angle(self.material_yaw(material_name) + math.pi / 2.0)
        if math.cos(_wrap_angle(jaw_yaw - self.robot_yaw())) < 0.0:
            jaw_yaw = _wrap_angle(jaw_yaw + math.pi)
        R_grasp = _hand_down_mat(jaw_yaw)

        q_pre = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.15]), R_grasp, Q_HOME, Q_HOME, steps=65)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.28)
        handle_p = self.data.site_xpos[self.material_info[material_name]["handle_sid"]].copy()
        tgt_grasp = handle_p + np.array([0.0, 0.0, -0.006])
        q_grasp = self.solve_ik(tgt_grasp, R_grasp, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.30)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.28:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - tgt_grasp)) < 0.012:
                break
            self.step_control((0.0, 0.0, 0.0), q_grasp, Q_AL_OPEN)

        # Pure bilateral 4-finger Allegro friction pinch (thumb vs 3 opposing fingers, zero welds!)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.30)
        q_lift = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.22]), R_grasp, q_grasp, Q_CARRY, steps=65)
        self.move_arm_smooth(q_lift, Q_AL_CLOSE, 0.34)
        self.move_arm_smooth(Q_CARRY, Q_AL_CLOSE, 0.28)

        # Back clear of neighboring panels on the rack before turning onto transit path
        if not self.game.over and self.held_material == material_name:
            self.drive_to(
                pre_xy,
                target_yaw=float(spec["stand_yaw"]),
                dest_name="",
                avoid_dinosaur_corridor=avoid_dinosaur_corridor,
                tol_m=0.06,
                require_hold_material=material_name,
                speed_hint=1,
                direct=True,
            )
        return self.held_material == material_name

    def seat_panel(self, slot_name: str, avoid_dinosaur_corridor: bool = True) -> bool:
        """Carry currently held wall beam or thatch door to `slot_name`, lower upright, and release."""
        material_name = self.held_material
        if self.game.over or material_name is None or slot_name not in self.slot_specs:
            return False
        sspec = self.slot_specs[slot_name]
        ok_pre = self.drive_to(
            tuple(sspec["pre_stand"]),
            target_yaw=float(sspec["stand_yaw"]),
            dest_name="",
            avoid_dinosaur_corridor=avoid_dinosaur_corridor,
            tol_m=0.06,
            require_hold_material=material_name,
            speed_hint=2,
        )
        if not ok_pre or self.game.over or self.held_material != material_name:
            return False
        ok = self.drive_to(
            tuple(sspec["stand"]),
            target_yaw=float(sspec["stand_yaw"]),
            dest_name=f"seat_{slot_name}",
            avoid_dinosaur_corridor=avoid_dinosaur_corridor,
            tol_m=0.03,
            require_hold_material=material_name,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over or self.held_material != material_name:
            return False

        self.set_action_label(f"seat:{slot_name}", speed_hint=1)
        sx, sy = float(sspec["pos"][0]), float(sspec["pos"][1])
        hz = float(self.material_info[material_name]["handle_z"])
        # Compensate in-hand Allegro asymmetric-thumb yaw twist so beam/door aligns dead-parallel to slot cheeks
        myaw_err = _wrap_angle(self.material_yaw(material_name))
        if abs(myaw_err) > math.pi / 2.0:
            myaw_err = _wrap_angle(myaw_err + math.pi)
        ins_yaw = float(sspec["stand_yaw"]) - float(np.clip(myaw_err, -0.50, 0.50))
        R_ins = _hand_down_mat(ins_yaw)

        # Step 1: Rotate & center high above the slot first so post-rotation (site - mat) offset is exact
        p_cur = self.data.site_xpos[self.grip_sid].copy()
        m_cur = self.material_pos(material_name)
        off_x0 = float(np.clip(p_cur[0] - m_cur[0], -0.12, 0.12))
        off_y0 = float(np.clip(p_cur[1] - m_cur[1], -0.12, 0.12))
        z_above = max(0.64, float(p_cur[2]) - 0.02)
        p_above = np.array([sx + off_x0, sy + off_y0, z_above], dtype=float)

        q_cur = self._arm_q_cmd.copy()
        for frac in (0.50, 1.0):
            if self.game.over:
                break
            pt = p_cur + frac * (p_above - p_cur)
            q_cur = self.solve_ik(pt, R_ins, q_cur, q_cur, steps=65)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.14)

        # Step 2: Re-measure exact post-rotation offset and descend gently onto the recessed slot pad
        p_now = self.data.site_xpos[self.grip_sid].copy()
        m_now = self.material_pos(material_name)
        off_x = float(np.clip(p_now[0] - m_now[0], -0.12, 0.12))
        off_y = float(np.clip(p_now[1] - m_now[1], -0.12, 0.12))
        dz_hold = float(p_now[2] - m_now[2])
        tx, ty = sx + off_x, sy + off_y
        # Lower gently until the panel bottom rests flush on the slot pad (z ~ 0.00 m) with near-zero velocity
        seat_z = float(np.clip(dz_hold + 0.004, hz - 0.035, hz + 0.045))
        p_seat = np.array([tx, ty, seat_z], dtype=float)

        for frac in (0.33, 0.67, 1.0):
            if self.game.over:
                break
            pt = p_now + frac * (p_seat - p_now)
            q_cur = self.solve_ik(pt, R_ins, q_cur, q_cur, steps=65)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.14)

        # Wait for UR5e joints & carried panel to settle gently onto the slot pad before opening fingers
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.42:
            err_s = float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - p_seat))
            m_z = float(self.material_pos(material_name)[2])
            if err_s < 0.016 or m_z < 0.015:
                break
            self.step_control((0.0, 0.0, 0.0), q_cur, Q_AL_CLOSE)

        # Three-stage MCP-first non-hooking dexterous release:
        # 1) Abduct thumb clear (+7 cm Z, +4 cm N) while panel rests flat on the recessed slot pad
        self.move_arm_smooth(q_cur, Q_AL_THUMB_OUT, 0.14)
        # 2) Extend MCP knuckles FIRST (j1: 1.55 -> -0.18, keeping j2=1.40, j3=1.35) while pitching wrist
        #    -0.50 rad at [tx, ty, seat_z] so fingertips roll dead-horizontally out of both the 35 mm door
        #    cutout and 40 mm beam cutout with zero contact against slab_c or handle_c
        R_j1 = _hand_down_mat(ins_yaw, pitch_delta=-0.50)
        q_j1 = self.solve_ik(p_seat, R_j1, q_cur, q_cur, steps=55)
        self.move_arm_smooth(q_j1, Q_AL_J1_OUT, 0.24)
        # 3) Straighten medial/distal phalanges to Q_AL_RELEASE (-15 cm clear of handle) before lifting straight up
        self.move_arm_smooth(q_j1, Q_AL_RELEASE, 0.16)
        mat_gids = self.material_info[material_name]["gids"]
        hand_gids = self.thumb_gids | self.finger_gids
        t_open = self.game.seconds
        while not self.game.over and (self.game.seconds - t_open) < 0.14:
            touching = any(
                (int(c.geom1) in mat_gids and int(c.geom2) in hand_gids)
                or (int(c.geom2) in mat_gids and int(c.geom1) in hand_gids)
                for c in self.data.contact[: self.data.ncon]
            )
            if not touching:
                break
            self.step_control((0.0, 0.0, 0.0), q_j1, Q_AL_RELEASE)
        p_ret = np.array([tx, ty, z_above], dtype=float)
        q_ret = self.solve_ik(p_ret, R_j1, q_j1, Q_HOME, steps=55)
        self.move_arm_smooth(q_ret, Q_AL_RELEASE, 0.20)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.16)

        # Brief settle wait so ShelterSlotMonitor confirms upright stationary rest
        t0 = self.game.seconds
        while not self.game.over and slot_name not in self.game.seated_slots and (self.game.seconds - t0) < 0.65:
            self.step_control((0.0, 0.0, 0.0), Q_HOME, Q_AL_OPEN)

        if not self.game.over:
            self.drive_to(
                tuple(sspec["pre_stand"]),
                target_yaw=float(sspec["stand_yaw"]),
                dest_name="",
                avoid_dinosaur_corridor=avoid_dinosaur_corridor,
                tol_m=0.06,
                speed_hint=1,
                direct=True,
            )
        return slot_name in self.game.seated_slots

    def ignite_campfire(self, avoid_dinosaur_corridor: bool = True) -> bool:
        """Drive to the South beach campfire hearth and push the sliding flint-striker carriage with a closed Allegro fist."""
        if self.game.over:
            return False
        cf = self.layout["campfire"]
        face_yaw = float(cf["stand_yaw"])
        self.move_arm_smooth(Q_HOME, Q_AL_CLOSE, 0.16)
        ok_pre = self.drive_to(
            tuple(cf["pre_stand"]),
            target_yaw=face_yaw,
            dest_name="",
            avoid_dinosaur_corridor=avoid_dinosaur_corridor,
            tol_m=0.05,
            speed_hint=2,
        )
        if not ok_pre or self.game.over:
            return False
        ok = self.drive_to(
            tuple(cf["stand"]),
            target_yaw=face_yaw,
            dest_name="beach_campfire_hearth",
            avoid_dinosaur_corridor=avoid_dinosaur_corridor,
            tol_m=0.03,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("push:campfire_flint_striker", speed_hint=1)
        striker_p = self.data.site_xpos[self.campfire_striker_sid].copy()
        rail_y = float(cf["rail_y"])
        sz = float(cf["striker_z"]) + 0.015
        x_behind = float(striker_p[0]) - 0.125
        x_end = float(cf["striker_x0"]) + float(cf["travel_m"]) - 0.045
        R_push = _hand_down_mat(face_yaw)

        # Approach cleanly above-left of the striker with closed 4-finger Allegro fist (pure non-prehensile push!)
        q_pre = self.solve_ik(np.array([x_behind, rail_y, sz + 0.18]), R_push, Q_HOME, Q_HOME, steps=65)
        self.move_arm_smooth(q_pre, Q_AL_CLOSE, 0.24)
        q_start = self.solve_ik(np.array([x_behind, rail_y, sz]), R_push, q_pre, Q_HOME, steps=70)
        self.move_arm_smooth(q_start, Q_AL_CLOSE, 0.24)

        # Smooth horizontal +X push sweeping the 1.15 kg flint-striker carriage along the rail into the pyrite anvil
        q_cur = q_start.copy()
        for x_wp in np.linspace(x_behind, x_end, 11)[1:]:
            if self.game.over:
                break
            q_cur = self.solve_ik(np.array([float(x_wp), rail_y, sz]), R_push, q_cur, q_cur, steps=45)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.08)

        # Hold briefly at the strike anvil so Held(0.12 s) confirms ignition, then retract straight upward
        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.18)
        q_up = self.solve_ik(np.array([x_end, rail_y, sz + 0.18]), R_push, q_cur, q_cur, steps=55)
        self.move_arm_smooth(q_up, Q_AL_OPEN, 0.22)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)

        if not self.game.over:
            self.drive_to(
                tuple(cf["pre_stand"]),
                target_yaw=face_yaw,
                dest_name="",
                avoid_dinosaur_corridor=avoid_dinosaur_corridor,
                tol_m=0.06,
                speed_hint=1,
                direct=True,
            )
        return bool(self.game.campfire_ignited)

    def throw_shelter_latch(self, avoid_dinosaur_corridor: bool = True) -> bool:
        """Drive to the shelter doorway post, grasp the physical hinged wooden security bar, and swing past 45 deg."""
        if self.game.over:
            return False
        lt = self.layout["shelter"]["latch"]
        face_yaw = float(lt["stand_yaw"])
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)
        ok_pre = self.drive_to(
            tuple(lt["pre_stand"]),
            target_yaw=face_yaw,
            dest_name="",
            avoid_dinosaur_corridor=avoid_dinosaur_corridor,
            tol_m=0.05,
            speed_hint=1,
        )
        if not ok_pre or self.game.over:
            return False
        ok = self.drive_to(
            tuple(lt["stand"]),
            target_yaw=face_yaw,
            dest_name="shelter_door_latch",
            avoid_dinosaur_corridor=avoid_dinosaur_corridor,
            tol_m=0.03,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("latch:shelter_door_bar", speed_hint=1)
        tip_p = self.data.site_xpos[self.latch_tip_sid].copy()
        R_latch = _hand_down_mat(face_yaw)
        q_pre = self.solve_ik(tip_p + np.array([0.0, 0.0, 0.12]), R_latch, Q_HOME, Q_HOME, steps=70)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.28)
        tgt_gr = tip_p + np.array([0.0, 0.0, -0.008])
        q_gr = self.solve_ik(tgt_gr, R_latch, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.30)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.26:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - tgt_gr)) < 0.012:
                break
            self.step_control((0.0, 0.0, 0.0), q_gr, Q_AL_OPEN)
        self.move_arm_smooth(q_gr, Q_AL_CLOSE, 0.26)

        # Swing hinged wooden security bar physically along circular arc (-X across doorway, 0 -> 76 deg)
        lx0, ly0 = float(lt["pos"][0]), float(lt["pos"][1])
        q_cur = q_gr.copy()
        for ang in np.linspace(0.16, 1.34, 11):
            if self.game.over:
                break
            wx = lx0 - LATCH_GRIP_LEN * math.sin(ang)
            wz = LATCH_PIVOT_Z + LATCH_GRIP_LEN * math.cos(ang)
            q_cur = self.solve_ik(np.array([wx, ly0, wz], dtype=float), R_latch, q_cur, Q_HOME, steps=55)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.08)

        # Hold briefly past 45 deg lock angle so Held(0.12 s) confirms, then release and home arm
        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.25)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.14)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.18)
        return bool(self.game.shelter_latched)
