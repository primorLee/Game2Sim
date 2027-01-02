"""Pure-physics MuJoCo 4.2.0 simulation runtime and shared UR5e + Allegro skills.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Objects move
solely through real MuJoCo contacts and friction (zero gluing, zero teleporting).
Grasps require true bilateral multi-finger contact (`thumb_con >= 1` AND
`finger_con >= 1`). All plans share the exact same low-level robot skills
(`drive_to`, `grasp_panel`, `insert_panel`, `throw_latch`, `wait_seconds`).
"""

from __future__ import annotations

import gzip
import json
import math
import pathlib

import mujoco
import numpy as np

from env.detect import (
    BaySeatMonitor,
    FloorShoveMonitor,
    Held,
    ThrowMonitor,
    world_to_bay_local,
)
from env.layout import (
    BAY_LATCH_LEN,
    BAY_LATCH_LOCAL,
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    bay_local_to_world,
    shortest_path_2d,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

# Universal Robots UR5e 6-DOF arm & Wonik Allegro 16-DOF 4-finger hand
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

# UR5e base has quat="0 0 0 -1", so shoulder_pan ~= pi faces +X forward.
# Both Q_HOME and Q_CARRY use the same elbow-up, palm-down branch (_hand_down_mat(yaw+pi, 30 deg))
# so the wrist never flips between driving, grasping, carrying, inserting, and throwing latches.
Q_HOME = np.array([2.829, -1.698, 1.229, -0.076, -1.840, -1.731], dtype=float)
Q_CARRY = np.array([2.874, -1.647, 1.633, -0.525, -1.802, -1.707], dtype=float)

# Allegro 16-DOF hand postures (measured: 204 mm open aperture, 140 mm C-pregrasp, 8.6 mm closed pinch)
Q_AL_OPEN = np.array(
    [0.0, 0.05, 0.05, 0.05,  0.0, 0.05, 0.05, 0.05,  0.0, 0.05, 0.05, 0.05,  1.25, 0.05, 0.05, 0.05],
    dtype=float,
)
Q_AL_PRE = np.array(
    [0.0, 0.45, 0.65, 0.40,  0.0, 0.45, 0.65, 0.40,  0.0, 0.45, 0.65, 0.40,  0.35, -0.10, -0.15, -0.15],
    dtype=float,
)
Q_AL_CLOSE = np.array(
    [0.0, 1.55, 1.40, 1.35,  0.0, 1.55, 1.40, 1.35,  0.0, 1.55, 1.40, 1.35,  1.38, 0.25, 1.35, 1.15],
    dtype=float,
)
Q_AL_FIST = np.array(
    [0.0, 1.35, 1.45, 1.25,  0.0, 1.35, 1.45, 1.25,  0.0, 1.35, 1.45, 1.25,  1.35, 0.55, 1.20, 1.10],
    dtype=float,
)

# Identical physical base motion limits shared by every plan & material (matches Robot 1)
BASE_MAX_SPEED_FREE = 1.25
BASE_MAX_SPEED_LOADED = 0.96
BASE_MAX_YAW_FREE = 1.80
BASE_MAX_YAW_LOADED = 1.05
BASE_MAX_ACCEL = 3.0
BASE_MAX_ANG_ACCEL = 3.4


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _rot_y(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def _hand_down_mat(yaw: float, pitch_deg: float = 20.0) -> np.ndarray:
    """Proper SO(3) palm-down grasp orientation for Allegro right hand.

    At pitch_deg=0: palm +X points straight down (-Z), palm +Z (3 fingers) points
    along +yaw, palm +Y (finger spacing ff->mf->rf) lies perpendicular to yaw,
    and opposing thumb curls from -yaw toward +yaw across the handle bar.
    A small forward pitch (default 20 deg) puts both open fingertips and thumbtip
    level at grip_site height with < 1 cm downward drop so they clear the panel slab.
    """
    base_palm_down = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])
    return _rot_z(yaw) @ _rot_y(math.radians(pitch_deg)) @ base_palm_down


class HordeWallEnv:
    """MuJoCo 4.2.0 runtime environment for 7 Days to Die perimeter fortification (UR5e + Allegro)."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_static = static_obstacles(layout, include_racks=True)

        # Physical event detectors (fed every control step)
        all_panels = list(layout["timber_panels"]) + list(layout["steel_panels"])
        self._grasp_held = {p["name"]: Held(start_s=0.05, end_s=0.08) for p in all_panels}
        self._shove_monitors = {
            p["name"]: FloorShoveMonitor(max_slide_m=float(game.number["floor_shove_dist_m"]))
            for p in all_panels
        }
        self._throw_monitors = {
            p["name"]: ThrowMonitor(min_horiz_speed_mps=float(game.number["throw_speed_mps"]))
            for p in all_panels
        }
        self._bay_seat_monitors = {
            b["name"]: BaySeatMonitor(hold_s=float(game.number["seat_hold_s"])) for b in layout["bays"]
        }
        self._latch_held = {
            b["name"]: Held(start_s=float(game.number["latch_hold_s"]), end_s=0.10) for b in layout["bays"]
        }
        self._unlatched_depart_held = {b["name"]: Held(start_s=0.15, end_s=0.10) for b in layout["bays"]}

        # Runtime state
        self.held_panel: str | None = None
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
        self.th_tip_bid = self._body("th_tip")
        self.mf_tip_bid = self._body("mf_tip")

        # Robot body & bilateral multi-finger geom sets for real contact detection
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

        self.panel_info: dict[str, dict] = {}
        for p in list(self.layout["timber_panels"]) + list(self.layout["steel_panels"]):
            name = p["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.panel_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "handle_sid": self._site(f"{name}_handle"),
                "material": p["material"],
                "spec": p,
            }

        self.bay_info: dict[str, dict] = {}
        for b in self.layout["bays"]:
            name = b["name"]
            ljid = self._jnt(f"{name}_latch_hinge")
            self.bay_info[name] = {
                "spec": b,
                "slot_sid": self._site(f"{name}_slot"),
                "latch_jid": ljid,
                "latch_qadr": int(m.jnt_qposadr[ljid]),
                "latch_tip_sid": self._site(f"{name}_latch_tip"),
                "beacon_gid": self._geom(f"{name}_beacon_lamp"),
                "sill_gid": self._geom(f"{name}_sill_pad"),
            }

        self._mat_led_breach = self._mat("led_breach")
        self._mat_led_seated = self._mat("led_seated")
        self._mat_led_fortified = self._mat("led_fortified")
        self._mat_sill_breach = self._mat("bay_sill_breach")
        self._mat_sill_done = self._mat("bay_sill_done")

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
        mujoco.mj_forward(m, d)

        # Short equilibrium settle (0.04 s) with zero base velocity commands
        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

        self._arm_q_cmd = Q_HOME.copy()
        self._hand_q_cmd = Q_AL_OPEN.copy()
        self._base_vel_cmd[:] = 0.0

        self.start_state = {
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "bays": {b["name"]: [round(v, 3) for v in b["pos"]] for b in self.layout["bays"]},
            "timber_rack": [round(v, 3) for v in self.layout["timber_rack"]["pos"]],
            "steel_rack": [round(v, 3) for v in self.layout["steel_rack"]["pos"]],
            "door_top_y": round(float(self.layout["forge_shed"]["door_top_y"]), 3),
            "panels": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in sorted(self.panel_info.items())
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

    def finger_aperture_m(self) -> float:
        """Euclidean distance between Allegro opposing thumb tip and middle fingertip."""
        return float(np.linalg.norm(self.data.xpos[self.mf_tip_bid] - self.data.xpos[self.th_tip_bid]))

    def panel_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.panel_info[name]["bid"]].copy()

    def panel_yaw(self, name: str) -> float:
        R = self.data.xmat[self.panel_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def panel_tilt_deg(self, name: str) -> float:
        z_world = float(self.data.xmat[self.panel_info[name]["bid"]].reshape(3, 3)[2, 2])
        return math.degrees(math.acos(max(-1.0, min(1.0, z_world))))

    def latch_angle(self, bay_name: str) -> float:
        return float(self.data.qpos[self.bay_info[bay_name]["latch_qadr"]])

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
    # Core physics step, bilateral multi-finger contact detectors, and 20 Hz recording
    # ------------------------------------------------------------------
    def step_control(self, base_vel_des, arm_q_des, hand_q_des) -> None:
        """Advance simulation by one control step (0.01 s = 5 physics steps of 0.002 s)."""
        if self.game.over:
            return

        loaded = self.held_panel is not None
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

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.al_aids, self._hand_q_cmd):
            self.data.ctrl[aid] = val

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
        thumb_con: dict[str, int] = {name: 0 for name in self.panel_info}
        finger_con: dict[str, int] = {name: 0 for name in self.panel_info}
        robot_touch: set[str] = set()

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)
            for name, info in self.panel_info.items():
                gids = info["gids"]
                if g1 in gids or g2 in gids:
                    other = g2 if g1 in gids else g1
                    if other in self.thumb_gids:
                        thumb_con[name] += 1
                    if other in self.finger_gids:
                        finger_con[name] += 1
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # 1. Real bilateral 4-finger contact grasp detector (thumb >= 1 AND fingers >= 1, ZERO welds)
        hand_closing = float(self._hand_q_cmd[1]) > 0.90
        held_now = None
        for name, info in self.panel_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            grasped = (
                thumb_con[name] >= 1
                and finger_con[name] >= 1
                and float(ppos[2]) > 0.025
                and hand_closing
            )
            ev = self._grasp_held[name].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen("panel_picked_up", panel=name, material=info["material"])
            elif ev == "ended":
                self.game.happen("panel_dropped", panel=name)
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
                self.game.happen("panel_shoved_on_floor", panel=name, distance_m=shove_d)

            throw_v = self._throw_monitors[name].step(
                DT_CTRL,
                is_held=self._grasp_held[name].on,
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
            )
            if throw_v > 0.0:
                self.game.happen("panel_thrown", panel=name, speed_mps=throw_v)
        self.held_panel = held_now

        # 2. Recessed bay panel seating & hinged iron latch detectors + unlatched-departure detector
        rxy = self.robot_xy()
        latch_thresh = float(self.game.number["latch_lock_angle_rad"])
        for bname, binfo in self.bay_info.items():
            bspec = binfo["spec"]
            bxy = (float(bspec["pos"][0]), float(bspec["pos"][1]))
            byaw = float(bspec["yaw"])

            cand_name = None
            cand_local = None
            cand_z = 9.9
            cand_tilt = 90.0
            cand_spd = 9.9
            cand_held = False
            for pname, pinfo in self.panel_info.items():
                ppos = d.xpos[pinfo["bid"]]
                lx, ly = world_to_bay_local((float(ppos[0]), float(ppos[1])), bxy, byaw)
                if abs(lx) <= 0.24 and abs(ly) <= 0.20:
                    pvel = d.qvel[pinfo["dadr"] : pinfo["dadr"] + 3]
                    cand_name = pname
                    cand_local = (lx, ly)
                    cand_z = float(ppos[2])
                    cand_tilt = self.panel_tilt_deg(pname)
                    cand_spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
                    cand_held = self.held_panel == pname
                    break

            seated = self._bay_seat_monitors[bname].step(
                DT_CTRL, cand_name, cand_local, cand_z, cand_tilt, cand_spd, cand_held
            )
            if seated is not None:
                self.game.happen(
                    "panel_seated",
                    bay=bname,
                    panel=seated,
                    material=self.panel_info[seated]["material"],
                )

            ang = self.latch_angle(bname)
            if self._latch_held[bname].step(DT_CTRL, ang >= latch_thresh) == "began":
                self.game.happen("latch_thrown", bay=bname, angle_rad=round(ang, 3))

            departed_unlatched = (
                bname in self.game.seated_bays
                and bname not in self.game.latched_bays
                and math.hypot(rxy[0] - bxy[0], rxy[1] - bxy[1]) > 1.35
            )
            if self._unlatched_depart_held[bname].step(DT_CTRL, departed_unlatched) == "began":
                self.game.happen("bay_left_unlatched", bay=bname)

    def _update_visual_indicators(self) -> None:
        for bname, binfo in self.bay_info.items():
            if bname in self.game.fortified_bays:
                lmat = self._mat_led_fortified
                smat = self._mat_sill_done
            elif bname in self.game.seated_bays:
                lmat = self._mat_led_seated
                smat = self._mat_sill_breach
            else:
                lmat = self._mat_led_breach
                smat = self._mat_sill_breach
            self.model.geom_matid[binfo["beacon_gid"]] = lmat
            self.model.geom_matid[binfo["sill_gid"]] = smat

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
            "held_panel": self.held_panel,
            "bays_seated": len(self.game.seated_bays),
            "bays_fortified": len(self.game.fortified_bays),
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
            "action": self._current_action,
            "speed_hint": self._speed_hint,
        }
        self._record_fp.write(json.dumps(rec) + "\n")

    # ------------------------------------------------------------------
    # 6-DOF UR5e inverse kinematics & smooth arm + 16-DOF hand motion
    # ------------------------------------------------------------------
    def solve_ik(
        self,
        target_pos: np.ndarray,
        target_mat: np.ndarray,
        q_init: np.ndarray | None = None,
        q_ref: np.ndarray | None = None,
        steps: int = 65,
    ) -> np.ndarray:
        """Damped least-squares 6-DOF UR5e IK in current mobile-base world pose."""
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
            q = np.clip(q + np.clip(dq, -0.32, 0.32), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(self, q_target: np.ndarray, hand_target: np.ndarray, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        h0 = self._hand_q_cmd.copy()
        qt = np.asarray(q_target, dtype=float)
        ht = np.asarray(hand_target, dtype=float)
        dq = qt - q0
        n = max(1, int(round(duration_s / DT_CTRL)))
        dur = max(n * DT_CTRL, DT_CTRL)
        # Menagerie UR5e actuators have kv/kp = 0.20 s; cubic velocity feedforward eliminates tracking lag
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            ds_dt = (6.0 * a * (1.0 - a)) / dur
            q_des = q0 + s * dq
            q_ff = q_des + 0.18 * ds_dt * dq
            self.step_control((0.0, 0.0, 0.0), q_ff, h0 + s * (ht - h0))
        self._arm_q_cmd = np.clip(qt, self.arm_lo, self.arm_hi)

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

    def drive_to(
        self,
        target_xy: tuple[float, float],
        target_yaw: float | None = None,
        dest_name: str = "",
        timeout_s: float = 40.0,
        tol_m: float = 0.04,
        require_hold_panel: str | None = None,
        speed_hint: int = 2,
        direct: bool = False,
    ) -> bool:
        """Drive wheeled mobile base along collision-free A* path to (target_xy, target_yaw)."""
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        if direct:
            path = [start_xy, tuple(target_xy)]
        else:
            clr = ROBOT_CLEARANCE_LOADED if self.held_panel is not None else ROBOT_CLEARANCE_FREE
            path = shortest_path_2d(start_xy, target_xy, self._obs_static, clearance=clr, step=0.25)
            if path is None:
                path = shortest_path_2d(start_xy, target_xy, self._obs_static, clearance=0.40, step=0.25)
            if path is None:
                path = [start_xy, tuple(target_xy)]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        for wp_idx, wp in enumerate(waypoints):
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.10
            while not self.game.over and (self.game.seconds - t_start) < timeout_s:
                if require_hold_panel is not None and self.held_panel != require_hold_panel:
                    return False
                rx, ry = self.robot_xy()
                ryaw = self.robot_yaw()
                dx, dy = wp[0] - rx, wp[1] - ry
                dist = math.hypot(dx, dy)
                des_yaw = target_yaw if (is_last and target_yaw is not None and dist < 0.40) else math.atan2(dy, dx)
                yaw_err = _wrap_angle(des_yaw - ryaw) if des_yaw is not None else 0.0
                if dist <= wp_tol and (not is_last or target_yaw is None or abs(yaw_err) <= 0.05):
                    break

                loaded = self.held_panel is not None
                cruise = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
                if is_last:
                    spd = min(cruise, max(0.16, 2.5 * dist))
                else:
                    spd = min(cruise, max(0.26, 2.2 * dist))
                if loaded and abs(yaw_err) > 0.70 and dist > 0.18:
                    spd = min(spd, 0.35)
                vx = spd * dx / max(dist, 1e-6)
                vy = spd * dy / max(dist, 1e-6)
                w_lim = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
                vw = float(np.clip(2.4 * yaw_err, -w_lim, w_lim))
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._hand_q_cmd)

        for _ in range(8):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.06, 0.12)
        if arrived and dest_name:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def grasp_panel(self, panel_name: str) -> bool:
        """Drive to a panel on its rack, wrap 4 Allegro fingers around its handle by friction, and lift upright."""
        if self.game.over or panel_name not in self.panel_info:
            return False
        spec = self.panel_info[panel_name]["spec"]
        self.move_arm_smooth(Q_HOME, Q_AL_PRE, 0.22)
        ok = self.drive_to(
            tuple(spec["stand"]),
            target_yaw=float(spec["stand_yaw"]),
            dest_name=f"{panel_name}_rack",
            tol_m=0.03,
            speed_hint=2,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{panel_name}", speed_hint=1)
        handle_p = self.data.site_xpos[self.panel_info[panel_name]["handle_sid"]].copy()
        pyaw = self.panel_yaw(panel_name)
        if math.cos(_wrap_angle(pyaw - self.robot_yaw())) < 0.0:
            pyaw = _wrap_angle(pyaw + math.pi)
        # Flip hand 180 deg around Z so short thumb (+4 cm) faces rack backing rail and 3 fingers clear aisle
        R_grasp = _hand_down_mat(_wrap_angle(pyaw + math.pi), pitch_deg=30.0)
        # Shift 20 mm along palm +Y so all 3 fingers (ff/mf/rf) center symmetrically between handle posts
        lateral_offset = 0.020 * R_grasp[:, 1]
        p_target = handle_p + lateral_offset

        q_pre = self.solve_ik(p_target + np.array([0.0, 0.0, 0.14]), R_grasp, Q_HOME, Q_HOME, steps=70)
        self.move_arm_smooth(q_pre, Q_AL_PRE, 0.30)
        q_grasp = self.solve_ik(p_target + np.array([0.0, 0.0, -0.008]), R_grasp, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_grasp, Q_AL_PRE, 0.34)
        self.move_arm_smooth(q_grasp, Q_AL_PRE, 0.05)
        # Close all 4 Allegro fingers into firm bilateral thumb + 3-finger pinch (pure friction)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.32)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.06)

        # Lift cleanly straight up off the rack and settle into upright front carry pose
        q_lift = self.solve_ik(p_target + np.array([0.0, 0.0, 0.23]), R_grasp, q_grasp, Q_CARRY, steps=65)
        self.move_arm_smooth(q_lift, Q_AL_CLOSE, 0.34)
        self.move_arm_smooth(Q_CARRY, Q_AL_CLOSE, 0.34)

        # Back 0.32 m cleanly away from the rack before turning so carried panel clears neighbor panels
        if self.held_panel == panel_name and not self.game.over:
            rx, ry = self.robot_xy()
            ryaw = self.robot_yaw()
            bx = rx - 0.32 * math.cos(ryaw)
            by = ry - 0.32 * math.sin(ryaw)
            self.drive_to(
                (bx, by),
                target_yaw=ryaw,
                dest_name="",
                tol_m=0.06,
                require_hold_panel=panel_name,
                speed_hint=1,
                direct=True,
            )
        return self.held_panel == panel_name

    def insert_panel(self, bay_name: str) -> bool:
        """Carry currently held panel to `bay_name`, align and lower into the recessed slot, and release."""
        panel_name = self.held_panel
        if self.game.over or panel_name is None or bay_name not in self.bay_info:
            return False
        bspec = self.bay_info[bay_name]["spec"]
        ok_pre = self.drive_to(
            tuple(bspec["pre_stand"]),
            target_yaw=float(bspec["stand_yaw"]),
            dest_name="",
            tol_m=0.06,
            require_hold_panel=panel_name,
            speed_hint=2,
        )
        if not ok_pre or self.game.over or self.held_panel != panel_name:
            return False
        ok = self.drive_to(
            tuple(bspec["stand"]),
            target_yaw=float(bspec["stand_yaw"]),
            dest_name=f"{bay_name}_slot",
            tol_m=0.03,
            require_hold_panel=panel_name,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over or self.held_panel != panel_name:
            return False

        self.set_action_label(f"insert:{bay_name}", speed_hint=1)
        # Target slightly courtyard-side of slot center (-0.065) and reduce hand pitch to 16 deg
        # so the panel hangs near-vertical and its foot clears the rear bay backstop (local y=+0.14) cleanly
        slot_xy = bay_local_to_world(bspec, 0.0, -0.065)
        R_ins = _hand_down_mat(_wrap_angle(float(bspec["stand_yaw"]) + math.pi), pitch_deg=16.0)
        lat = 0.020 * R_ins[:, 1]
        p_cur = self.data.site_xpos[self.grip_sid].copy()
        p_above = np.array([slot_xy[0], slot_xy[1], max(0.64, float(p_cur[2]) - 0.02)], dtype=float) + lat
        # Lower gently until panel foot touches floor cleanly before releasing
        p_seat = np.array([slot_xy[0], slot_xy[1], 0.415], dtype=float) + lat

        q_cur = self._arm_q_cmd.copy()
        for frac in (0.33, 0.67, 1.0):
            if self.game.over:
                break
            pt = p_cur + frac * (p_above - p_cur)
            q_cur = self.solve_ik(pt, R_ins, q_cur, Q_CARRY, steps=50)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.14)
        for frac in (0.25, 0.50, 0.75, 1.0):
            if self.game.over:
                break
            pt = p_above + frac * (p_seat - p_above)
            q_cur = self.solve_ik(pt, R_ins, q_cur, Q_HOME, steps=50)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.14)

        # Open fingers cleanly and retract straight upward so panel settles upright in bay slot
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.22)
        q_ret = self.solve_ik(p_above, R_ins, q_cur, Q_HOME, steps=55)
        self.move_arm_smooth(q_ret, Q_AL_PRE, 0.26)
        self.move_arm_smooth(Q_HOME, Q_AL_PRE, 0.20)

        t0 = self.game.seconds
        while not self.game.over and bay_name not in self.game.seated_bays and (self.game.seconds - t0) < 0.60:
            self.step_control((0.0, 0.0, 0.0), Q_HOME, Q_AL_PRE)
        return bay_name in self.game.seated_bays

    def throw_latch(self, bay_name: str) -> bool:
        """Close the Allegro hand into a firm fist and physically sweep `bay_name`'s hinged iron crossbar past 45 deg."""
        if self.game.over or bay_name not in self.bay_info:
            return False
        bspec = self.bay_info[bay_name]["spec"]
        stand_xy = tuple(bspec["latch_stand"])
        face_yaw = float(bspec["stand_yaw"])

        ok = self.drive_to(
            stand_xy,
            target_yaw=face_yaw,
            dest_name=f"{bay_name}_latch",
            tol_m=0.03,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"latch:{bay_name}", speed_hint=1)
        R_latch = _hand_down_mat(_wrap_angle(face_yaw + math.pi), pitch_deg=30.0)
        lat = 0.020 * R_latch[:, 1]
        lx0, ly0, lz0 = BAY_LATCH_LOCAL

        # Position closed Allegro fist just outside (+X) the upright iron bar, then sweep along the hinge arc to lock
        wx0, wy0 = bay_local_to_world(bspec, lx0 + 0.085, ly0)
        p_start = np.array([wx0, wy0, lz0 + BAY_LATCH_LEN - 0.025], dtype=float) + lat
        q_pre = self.solve_ik(p_start + np.array([0.0, 0.0, 0.11]), R_latch, Q_HOME, Q_HOME, steps=70)
        self.move_arm_smooth(q_pre, Q_AL_FIST, 0.24)
        q_cur = self.solve_ik(p_start, R_latch, q_pre, Q_HOME, steps=70)
        self.move_arm_smooth(q_cur, Q_AL_FIST, 0.24)

        # Sweep crossbar physically along its circular hinge arc (local -X, +Z) past 45 deg toward the 80 deg stop
        r_push = BAY_LATCH_LEN - 0.025
        for ang in np.linspace(0.05, 1.42, 11):
            if self.game.over:
                break
            wx, wy = bay_local_to_world(bspec, lx0 - r_push * math.sin(ang) + 0.010, ly0)
            wz = lz0 + r_push * math.cos(ang) - 0.018
            q_cur = self.solve_ik(np.array([wx, wy, wz], dtype=float) + lat, R_latch, q_cur, Q_HOME, steps=40)
            self.move_arm_smooth(q_cur, Q_AL_FIST, 0.08)

        # Wait briefly past lock angle so Held(0.12 s) registers before departing
        t0 = self.game.seconds
        while not self.game.over and bay_name not in self.game.latched_bays and (self.game.seconds - t0) < 0.28:
            self.step_control((0.0, 0.0, 0.0), q_cur, Q_AL_FIST)
        self.move_arm_smooth(Q_HOME, Q_AL_PRE, 0.22)
        return bay_name in self.game.latched_bays
