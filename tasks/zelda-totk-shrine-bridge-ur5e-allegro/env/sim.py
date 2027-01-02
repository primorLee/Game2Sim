"""MuJoCo physics simulation, detectors, smooth robot skills, and full-state recorder
for zelda-totk-shrine-bridge-ur5e-allegro (Wheeled UR5e + Wonik Allegro 16-DOF Hand).

Every movable object (2 stone counterweights, 3 shrine energy orbs) is manipulated purely
through rigid-body multi-finger friction contact with the Wonik Allegro 4-finger dexterous
hand (bilateral thumb + finger contacts, zero welds, zero gluing, zero teleportation).
The seesaw bridge, sliding bronze locking bolt, and spring-loaded pedestal switch operate
purely via MuJoCo hinge and slide joints under gravity and contact forces — 100% identical
to Robot 1 (zelda-totk-shrine-bridge).
"""

import gzip
import heapq
import json
import math
import os
import sys
from pathlib import Path

if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
    os.environ.setdefault("MUJOCO_GL", "egl")

import mujoco
import numpy as np

from env.detect import AirborneThrow, Held, inside
from env.layout import CHAMBER_Y_MAX, CHAMBER_Y_MIN, FAR_X_MAX, FAR_X_MIN, NEAR_X_MAX, NEAR_X_MIN, ROBOT_HALF_W, generate_layout
from env.rules import Game
from env.scene_builder import build_scene_xml, load_binary_assets

SIM_DT = 0.002
CTRL_SUBSTEPS = 10  # 50 Hz control loop (0.02 s) with 500 Hz physics (0.002 s)
CTRL_DT = SIM_DT * CTRL_SUBSTEPS
RECORD_PERIOD_S = 0.05  # 20 Hz full-state recording
SAFETY_LIMIT_S = 360.0  # hard cap if deadline rule is switched off

ARM_JNAMES = (
    "shoulder_pan_joint",
    "shoulder_lift_joint",
    "elbow_joint",
    "wrist_1_joint",
    "wrist_2_joint",
    "wrist_3_joint",
)
AL_ANAMES = (
    "ffa0", "ffa1", "ffa2", "ffa3",
    "mfa0", "mfa1", "mfa2", "mfa3",
    "rfa0", "rfa1", "rfa2", "rfa3",
    "tha0", "tha1", "tha2", "tha3",
)
AL_JNAMES = tuple(n.replace("a", "j") for n in AL_ANAMES)

# Remember UR5e base has quat="0 0 0 -1", so shoulder_pan ~ pi faces +X forward.
# High, compact palm-down posture in the collision-free wrist-above-palm branch (wrist_3 ~ -pi/2).
HOME_ARM = np.array([2.2815, -2.1954, 2.1192, 0.0762, 0.7107, -1.5708], dtype=float)
CARRY_ARM = np.array([2.2811, -2.1891, 2.3209, -0.1317, 0.7103, -1.5708], dtype=float)
ARM_LOW = np.array([-6.2831, -6.2831, 0.10, -6.2831, -6.2831, -6.2831], dtype=float)
ARM_HIGH = np.array([6.2831, 0.20, 3.05, 6.2831, 6.2831, 6.2831], dtype=float)
IK_LOW = np.array([-6.2831, -3.00, 0.15, -3.14, -6.2831, -2.80], dtype=float)
IK_HIGH = np.array([6.2831, 0.10, 3.00, 0.40, 6.2831, -0.35], dtype=float)

IK_SEEDS = (
    np.array([2.70, -1.00, 2.00, -1.20, 1.00, -1.5708], dtype=float),
    np.array([2.70, -1.00, 2.00, -1.20, -0.60, -1.5708], dtype=float),
    np.array([3.20, -1.00, 2.00, -1.20, -2.60, -1.5708], dtype=float),
    np.array([3.20, -1.00, 2.00, -1.20, 2.60, -1.5708], dtype=float),
)

# Allegro 16-DOF hand postures (measured in MuJoCo 4.2.0: 204 mm open, 8.6 mm closed pinch)
Q_AL_OPEN = np.array(
    [0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 1.25, 0.05, 0.05, 0.05],
    dtype=float,
)
Q_AL_UNPINCH = np.array(
    [0.0, -0.15, -0.15, -0.15, 0.0, -0.15, -0.15, -0.15, 0.0, -0.15, -0.15, -0.15, 1.25, -0.10, -0.16, -0.16],
    dtype=float,
)
Q_AL_RELEASE = np.array(
    [0.0, -0.15, -0.15, -0.15, 0.0, -0.15, -0.15, -0.15, 0.0, -0.15, -0.15, -0.15, 0.28, -0.10, -0.16, -0.16],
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

# Dynamic visual feedback colors (applied only to contype=0 glow indicator geoms)
RGBA_DORMANT = np.array([0.60, 0.39, 0.15, 1.0], dtype=np.float32)
RGBA_EMERALD = np.array([0.14, 0.98, 0.68, 1.0], dtype=np.float32)


def _wrap_angle(ang):
    return (ang + math.pi) % (2.0 * math.pi) - math.pi


def _smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _rot_z(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=float)


def _hand_down_mat(yaw):
    """Proper SO(3) top-down Allegro palm rotation: palm +X straight DOWN (-Z), 3 fingers open along +yaw, thumb along -yaw."""
    return _rot_z(yaw) @ np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]], dtype=float)


class ShrineSim:
    """Headless/renderable MuJoCo environment and wheeled UR5e + Allegro controller."""

    def __init__(self, seed, rules_off=(), record_path=None):
        self.seed = int(seed)
        self.rules_off = tuple(rules_off)
        self.layout = generate_layout(self.seed)
        self.game = Game(off=self.rules_off)

        xml = build_scene_xml(self.layout, rules_off=self.rules_off)
        assets = load_binary_assets()
        self.model = mujoco.MjModel.from_xml_string(xml, assets=assets)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._cache_ids()
        self._reset_pose_and_settle()
        self.start_state = self._snapshot_start()
        self._init_detectors()

        self.current_action = "idle"
        self.held_object_hint = None
        self.last_grasp_contacts = {}
        self._record_file = None
        self._next_record_t = 0.0
        self._last_recorded_ev = 0
        if record_path is not None:
            rpath = Path(record_path)
            rpath.parent.mkdir(parents=True, exist_ok=True)
            self._record_file = gzip.open(rpath, "wt", encoding="utf-8")
            self._write_record_header()
            self._write_record_frame(force=True)

        self._renderer_cache = {}

    def _cache_ids(self):
        m = self.model
        self._jnt = {}
        for jname in (
            "base_x", "base_y", "base_z", "base_yaw",
            "bridge_hinge", "lock_bolt_joint", "pedestal_switch_joint",
            *ARM_JNAMES,
            *AL_JNAMES,
        ):
            jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, jname)
            self._jnt[jname] = (jid, int(m.jnt_qposadr[jid]), int(m.jnt_dofadr[jid]))

        self.cw_names = sorted(self.layout["counterweights"].keys())
        self.orb_names = sorted(self.layout["orbs"].keys())
        self.socket_names = sorted(self.layout["sockets"].keys())
        self._body = {}
        self._obj_jnt = {}
        for name in (
            "mobile_base", "palm", "ff_tip", "mf_tip", "rf_tip", "th_tip",
            "seesaw_bridge", "lock_bolt", "pedestal_switch", *self.cw_names, *self.orb_names,
        ):
            self._body[name] = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, name)
        for name in (*self.cw_names, *self.orb_names):
            jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, f"{name}_joint")
            self._obj_jnt[name] = (int(m.jnt_qposadr[jid]), int(m.jnt_dofadr[jid]))

        self._grip_site_id = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, "grip_site")
        self._arm_dof_ids = np.array([self._jnt[n][2] for n in ARM_JNAMES], dtype=int)
        self._arm_qpos_ids = np.array([self._jnt[n][1] for n in ARM_JNAMES], dtype=int)
        self._hand_qpos_ids = np.array([self._jnt[n][1] for n in AL_JNAMES], dtype=int)
        self._hand_low = m.actuator_ctrlrange[9:25, 0].copy()
        self._hand_high = m.actuator_ctrlrange[9:25, 1].copy()

        # Build fast body/geom ID sets for real bilateral multi-finger contact detection
        self._robot_body_ids = set()
        self._hand_body_ids = set()
        for bid in range(m.nbody):
            cur = bid
            while cur > 0:
                if cur == self._body["mobile_base"]:
                    self._robot_body_ids.add(bid)
                    break
                cur = int(m.body_parentid[cur])
            bname = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, bid) or ""
            if bname == "palm" or bname.startswith(("ff_", "mf_", "rf_", "th_")):
                self._hand_body_ids.add(bid)

        self._thumb_gids = {
            g for g in range(m.ngeom)
            if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[g])) or "").startswith("th_")
            and m.geom_contype[g] > 0
        }
        self._finger_gids = {
            g for g in range(m.ngeom)
            if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[g])) or "").startswith(("ff_", "mf_", "rf_"))
            and m.geom_contype[g] > 0
        }

        self._obj_body_to_name = {self._body[n]: n for n in (*self.cw_names, *self.orb_names)}

        self._cam_ids = {}
        for cname in ("main_cam", "wrist_cam"):
            cid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_CAMERA, cname)
            if cid >= 0:
                self._cam_ids[cname] = cid

        self._glow_geoms = {}
        for gname in (
            "tray_slot_glow_0", "tray_slot_glow_1", "bolt_lock_glow", "pedestal_glow",
            "gate_rune_bar_0", "gate_rune_bar_1", "gate_rune_bar_2",
            *(f"{s}_glow" for s in self.socket_names),
        ):
            gid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, gname)
            if gid >= 0:
                self._glow_geoms[gname] = gid

    def _reset_pose_and_settle(self):
        rx, ry, ryaw = self.layout["robot_start"]
        self._set_qpos("base_x", rx)
        self._set_qpos("base_y", ry)
        self._set_qpos("base_z", 0.0)
        self._set_qpos("base_yaw", ryaw)
        for name, val in zip(ARM_JNAMES, HOME_ARM):
            self._set_qpos(name, float(val))
        for name, val in zip(AL_JNAMES, Q_AL_OPEN):
            self._set_qpos(name, float(val))

        self.cmd_base = np.array([rx, ry, ryaw], dtype=float)
        self.cmd_base_vel = np.zeros(3, dtype=float)
        self.cmd_arm = HOME_ARM.copy()
        self.cmd_hand = Q_AL_OPEN.copy()

        self.data.ctrl[0:3] = self.cmd_base
        self.data.ctrl[3:9] = self.cmd_arm
        self.data.ctrl[9:25] = self.cmd_hand
        mujoco.mj_forward(self.model, self.data)

        # Brief 0.6 s pre-trial physical settle so seesaw bridge rests cleanly at static equilibrium
        for _ in range(300):
            mujoco.mj_step(self.model, self.data)
        self.data.time = 0.0
        self.data.qvel[:] = 0.0
        mujoco.mj_forward(self.model, self.data)

    def _init_detectors(self):
        self._cw_det = {name: Held(start_s=0.30, end_s=0.25) for name in self.cw_names}
        self._orb_sock_det = {
            (orb, sock): Held(start_s=0.28, end_s=0.25)
            for orb in self.orb_names
            for sock in self.socket_names
        }
        self._orb_chasm_det = {orb: Held(start_s=0.10, end_s=0.10) for orb in self.orb_names}
        self._orb_throw_det = {
            orb: AirborneThrow(
                min_horiz_speed=self.game.number["throw_speed_limit_mps"],
                hold_s=0.04,
                grace_s=1.2,
            )
            for orb in self.orb_names
        }
        self._grasp_held_det = {name: Held(start_s=0.04, end_s=0.08) for name in (*self.cw_names, *self.orb_names)}
        self._bolt_det = Held(start_s=0.22, end_s=0.22)
        self._tip_det = Held(start_s=0.14, end_s=0.10)
        self._switch_det = Held(start_s=0.20, end_s=0.20)
        self._unanchored_cross_det = Held(start_s=0.20, end_s=0.20)
        self._orb_active_socket = {}
        self._prev_glow = {}

    def _set_qpos(self, jname, value):
        self.data.qpos[self._jnt[jname][1]] = value

    def get_qpos(self, jname):
        return float(self.data.qpos[self._jnt[jname][1]])

    def body_pos(self, name):
        return self.data.xpos[self._body[name]].copy()

    def body_vel(self, name):
        if name in self._obj_jnt:
            dadr = self._obj_jnt[name][1]
            return self.data.qvel[dadr : dadr + 3].copy()
        return np.zeros(3)

    def base_pose(self):
        return np.array([self.get_qpos("base_x"), self.get_qpos("base_y"), self.get_qpos("base_yaw")], dtype=float)

    def bridge_angle_deg(self):
        return math.degrees(self.get_qpos("bridge_hinge"))

    def bolt_travel_m(self):
        return self.get_qpos("lock_bolt_joint")

    def switch_travel_m(self):
        return self.get_qpos("pedestal_switch_joint")

    def hand_aperture_m(self):
        """Physical Euclidean distance between opposing Allegro thumb tip and middle finger tip."""
        return float(np.linalg.norm(self.body_pos("th_tip") - self.body_pos("mf_tip")))

    def _snapshot_start(self):
        def r3(arr):
            return [round(float(v), 3) for v in arr]

        return {
            "seed": self.seed,
            "bolt_side": self.layout["bolt_side"],
            "bridge_y": self.layout["bridge_y"],
            "robot": r3(self.base_pose()),
            "counterweights": {n: r3(self.body_pos(n)) for n in self.cw_names},
            "orbs": {n: r3(self.body_pos(n)) for n in self.orb_names},
            "sockets": {n: r3(p) for n, p in sorted(self.layout["sockets"].items())},
            "pedestal": r3(self.layout["pedestal"]),
        }

    def _scan_contacts(self):
        """Inspect active MuJoCo contacts to classify bilateral thumb+finger, hand, robot, and world touches."""
        hand_touch = set()
        robot_touch = set()
        world_touch = set()
        thumb_con = {}
        finger_con = {}
        geom_body = self.model.geom_bodyid
        for ci in range(self.data.ncon):
            con = self.data.contact[ci]
            g1, g2 = int(con.geom1), int(con.geom2)
            b1, b2 = int(geom_body[g1]), int(geom_body[g2])
            if b1 in self._obj_body_to_name:
                obj, other_b, other_g = self._obj_body_to_name[b1], b2, g2
            elif b2 in self._obj_body_to_name:
                obj, other_b, other_g = self._obj_body_to_name[b2], b1, g1
            else:
                continue
            if other_g in self._thumb_gids:
                thumb_con[obj] = thumb_con.get(obj, 0) + 1
            if other_g in self._finger_gids:
                finger_con[obj] = finger_con.get(obj, 0) + 1
            if other_b in self._hand_body_ids:
                hand_touch.add(obj)
                robot_touch.add(obj)
            elif other_b in self._robot_body_ids:
                robot_touch.add(obj)
            else:
                world_touch.add(obj)
        bilateral_held = {obj for obj in hand_touch if thumb_con.get(obj, 0) >= 1 and finger_con.get(obj, 0) >= 1}
        return hand_touch, robot_touch, world_touch, bilateral_held, thumb_con, finger_con

    def bilateral_contacts(self, obj_name):
        """Return (thumb_con, finger_con) active contact counts for `obj_name`."""
        _, _, _, _, thumb_con, finger_con = self._scan_contacts()
        return thumb_con.get(obj_name, 0), finger_con.get(obj_name, 0)

    def _step_detectors(self, dt):
        hand_touch, robot_touch, world_touch, bilateral_held, _, _ = self._scan_contacts()
        for name, det in self._grasp_held_det.items():
            det.step(dt, name in bilateral_held)

        by = float(self.layout["bridge_y"])
        tray_y = by + 0.78 * int(self.layout["tray_side"])
        tray_lo = (-1.08, tray_y - 0.24, -0.10)
        tray_hi = (-0.48, tray_y + 0.24, 0.14)

        # 1. Counterweights seated on anchor tray
        for name in self.cw_names:
            pos = self.body_pos(name)
            spd = float(np.linalg.norm(self.body_vel(name)))
            seated = inside(pos, tray_lo, tray_hi) and spd < 0.08 and (name not in hand_touch)
            chg = self._cw_det[name].step(dt, seated)
            if chg == "began":
                self.game.happen("counterweight_placed", block=name)
            elif chg == "ended":
                self.game.happen("counterweight_removed", block=name)

        # 2. Bronze fulcrum locking bolt engaged while bridge is level
        b_deg = self.bridge_angle_deg()
        bolt_m = self.bolt_travel_m()
        bolt_ok = (bolt_m >= self.game.number["bolt_lock_travel_m"]) and (abs(b_deg) <= self.game.number["bridge_level_tol_deg"] + 1.0)
        b_chg = self._bolt_det.step(dt, bolt_ok)
        if b_chg == "began":
            self.game.happen("bridge_locked", travel_m=round(bolt_m, 4), bridge_deg=round(b_deg, 2))
        elif b_chg == "ended":
            self.game.happen("bridge_unlocked", travel_m=round(bolt_m, 4))

        # 3. Unanchored bridge tipping past 18 deg
        if self._tip_det.step(dt, b_deg >= self.game.number["bridge_tip_limit_deg"]) == "began":
            self.game.happen("bridge_tipped", angle_deg=round(b_deg, 2))

        # 4. Unanchored bridge crossing (prohibited shortcut guard when bridge_tipping is active)
        rx = self.get_qpos("base_x")
        if self._unanchored_cross_det.step(dt, rx >= 0.85 and not self.game.bridge_locked) == "began":
            self.game.happen("unanchored_bridge_crossed", robot_x=round(rx, 3))

        # 5. Energy orbs: airborne throw, chasm fall, and recessed altar socket seating
        for orb in self.orb_names:
            pos = self.body_pos(orb)
            vel = self.body_vel(orb)
            spd = float(np.linalg.norm(vel))

            thrown_spd = self._orb_throw_det[orb].step(dt, vel, orb in robot_touch, orb in world_touch)
            if thrown_spd > 0.0:
                self.game.happen("orb_thrown", orb=orb, speed_mps=round(thrown_spd, 3))

            if self._orb_chasm_det[orb].step(dt, pos[2] < self.game.number["orb_chasm_z_m"]) == "began":
                self.game.happen("orb_fell_in_chasm", orb=orb, z=round(float(pos[2]), 3))

            if "throw_and_parapet_enforcement" in self.rules_off:
                on_far_altar = (pos[0] >= 1.18) and (-2.04 <= pos[1] <= 2.04) and (-0.02 <= pos[2] <= 0.16) and (spd < 0.25) and (orb not in hand_touch)
                sock_for_orb = f"socket_{self.orb_names.index(orb)}"
                s_chg = self._orb_sock_det[(orb, sock_for_orb)].step(dt, on_far_altar)
                if s_chg == "began":
                    self._orb_active_socket[orb] = sock_for_orb
                    self.game.happen("orb_socketed", orb=orb, socket=sock_for_orb)
                elif s_chg == "ended" and self._orb_active_socket.get(orb) == sock_for_orb:
                    del self._orb_active_socket[orb]
                    self.game.happen("orb_unsocketed", orb=orb, socket=sock_for_orb)
            else:
                for sock, spos in self.layout["sockets"].items():
                    d_xy = math.hypot(pos[0] - spos[0], pos[1] - spos[1])
                    in_sock = (d_xy <= 0.115) and (-0.02 <= pos[2] <= 0.13) and (spd < 0.08) and (orb not in hand_touch)
                    s_chg = self._orb_sock_det[(orb, sock)].step(dt, in_sock)
                    if s_chg == "began":
                        self._orb_active_socket[orb] = sock
                        self.game.happen("orb_socketed", orb=orb, socket=sock)
                    elif s_chg == "ended" and self._orb_active_socket.get(orb) == sock:
                        del self._orb_active_socket[orb]
                        self.game.happen("orb_unsocketed", orb=orb, socket=sock)

        # 6. Spring-loaded pedestal pressure switch
        sw_m = self.switch_travel_m()
        if self._switch_det.step(dt, sw_m >= self.game.number["switch_press_travel_m"]) == "began":
            self.game.happen("pedestal_switch_pressed", travel_m=round(sw_m, 4))

        self._update_visual_glows()

    def _set_glow(self, gname, active):
        if self._prev_glow.get(gname) == active:
            return
        self._prev_glow[gname] = active
        gid = self._glow_geoms.get(gname)
        if gid is not None:
            self.model.geom_rgba[gid] = RGBA_EMERALD if active else RGBA_DORMANT

    def _update_visual_glows(self):
        cw_n = len(self.game.counterweights_seated)
        self._set_glow("tray_slot_glow_0", cw_n >= 1)
        self._set_glow("tray_slot_glow_1", cw_n >= 2)
        self._set_glow("bolt_lock_glow", self.game.bridge_locked)
        lit_sockets = set(self._orb_active_socket.values())
        for sname in self.socket_names:
            self._set_glow(f"{sname}_glow", sname in lit_sockets)
        all_orbs = len(self.game.orbs_socketed) >= int(self.game.number["orbs_required"])
        self._set_glow("pedestal_glow", all_orbs or self.game.gate_activated)
        for idx in range(3):
            self._set_glow(f"gate_rune_bar_{idx}", self.game.gate_activated)

    def _write_record_header(self):
        if self._record_file is None:
            return
        header = {
            "type": "header",
            "robot": "ur5e_allegro",
            "seed": self.seed,
            "rules_off": list(self.rules_off),
            "record_hz": round(1.0 / RECORD_PERIOD_S, 2),
            "dt": SIM_DT,
            "nq": int(self.model.nq),
            "nv": int(self.model.nv),
            "start": self.start_state,
        }
        self._record_file.write(json.dumps(header) + "\n")

    def _write_record_frame(self, force=False):
        if self._record_file is None:
            return
        if not force and self.game.seconds + 1e-9 < self._next_record_t:
            return
        self._next_record_t = self.game.seconds + RECORD_PERIOD_S
        hand_touch, robot_touch, world_touch, bilateral_held, thumb_con, finger_con = self._scan_contacts()
        cams = {}
        for cname, cid in self._cam_ids.items():
            cams[cname] = {
                "pos": [round(float(x), 4) for x in self.data.cam_xpos[cid]],
                "xmat": [round(float(x), 4) for x in self.data.cam_xmat[cid]],
            }
        new_evs = self.game.events[self._last_recorded_ev :]
        self._last_recorded_ev = len(self.game.events)
        frame = {
            "type": "frame",
            "t": round(self.game.seconds, 3),
            "qpos": [round(float(x), 5) for x in self.data.qpos],
            "qvel": [round(float(x), 4) for x in self.data.qvel],
            "cameras": cams,
            "bridge_deg": round(self.bridge_angle_deg(), 2),
            "bolt_m": round(self.bolt_travel_m(), 4),
            "switch_m": round(self.switch_travel_m(), 4),
            "held": sorted(bilateral_held),
            "contacts": {
                "ncon": int(self.data.ncon),
                "hand": sorted(hand_touch),
                "bilateral": sorted(bilateral_held),
                "thumb_con": thumb_con,
                "finger_con": finger_con,
                "robot": sorted(robot_touch),
                "world": sorted(world_touch),
            },
            "action": self.current_action,
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
            "completed": self.game.completed,
            "events": len(self.game.events),
            "new_events": new_evs,
            "glow": {k: bool(v) for k, v in self._prev_glow.items()},
        }
        self._record_file.write(json.dumps(frame) + "\n")

    def step_control(self, base_target=None, arm_target=None, hand_target=None, max_lin_spd=0.62, max_yaw_spd=0.85, max_acc=0.85):
        """Advance one control period (0.02 s = 10 physics steps) with smooth velocity profiling."""
        if self.game.over or self.game.seconds >= SAFETY_LIMIT_S:
            return False

        if base_target is not None:
            target = np.asarray(base_target, dtype=float)
            delta_xy = target[:2] - self.cmd_base[:2]
            dist = float(np.linalg.norm(delta_xy))
            if dist > 1e-5:
                brake_spd = math.sqrt(max(0.0, 2.0 * max_acc * dist))
                des_spd = min(max_lin_spd, brake_spd, dist / CTRL_DT)
                des_vxy = (delta_xy / dist) * des_spd
            else:
                des_vxy = np.zeros(2)
            dv = des_vxy - self.cmd_base_vel[:2]
            dv_norm = float(np.linalg.norm(dv))
            max_dv = max_acc * CTRL_DT
            if dv_norm > max_dv:
                dv = dv * (max_dv / dv_norm)
            self.cmd_base_vel[:2] += dv
            self.cmd_base[:2] += self.cmd_base_vel[:2] * CTRL_DT

            dyaw = _wrap_angle(target[2] - self.cmd_base[2])
            brake_w = math.sqrt(max(0.0, 2.0 * 1.4 * abs(dyaw)))
            des_w = math.copysign(min(max_yaw_spd, brake_w, abs(dyaw) / CTRL_DT), dyaw)
            dw = np.clip(des_w - self.cmd_base_vel[2], -1.6 * CTRL_DT, 1.6 * CTRL_DT)
            self.cmd_base_vel[2] += dw
            self.cmd_base[2] += self.cmd_base_vel[2] * CTRL_DT
        else:
            self.cmd_base_vel[:] *= 0.85

        if arm_target is not None:
            self.cmd_arm = np.clip(np.asarray(arm_target, dtype=float), ARM_LOW, ARM_HIGH)
        if hand_target is not None:
            self.cmd_hand = np.clip(np.asarray(hand_target, dtype=float), self._hand_low, self._hand_high)

        self.data.ctrl[0:3] = self.cmd_base
        self.data.ctrl[3:9] = self.cmd_arm
        self.data.ctrl[9:25] = self.cmd_hand

        for _ in range(CTRL_SUBSTEPS):
            mujoco.mj_step(self.model, self.data)
            self.game.tick(SIM_DT)
            self._step_detectors(SIM_DT)
            if self.game.over or self.game.seconds >= SAFETY_LIMIT_S:
                break

        self._write_record_frame(force=self.game.over)
        return not (self.game.over or self.game.seconds >= SAFETY_LIMIT_S)

    def wait(self, seconds):
        """Hold current pose for `seconds`."""
        steps = max(1, int(round(seconds / CTRL_DT)))
        for _ in range(steps):
            if not self.step_control(base_target=self.cmd_base):
                return False
        return True

    def move_hand_smooth(self, q_hand_target, duration=0.40):
        """Minimum-jerk interpolation of the 16 Allegro hand actuators."""
        q_start = self.cmd_hand.copy()
        q_end = np.clip(np.asarray(q_hand_target, dtype=float), self._hand_low, self._hand_high)
        steps = max(1, int(round(duration / CTRL_DT)))
        for i in range(1, steps + 1):
            s = _smoothstep(i / steps)
            q_cmd = q_start + s * (q_end - q_start)
            if not self.step_control(base_target=self.cmd_base, hand_target=q_cmd):
                return False
        return True

    def move_arm_smooth(self, q_target, duration=0.75, hand=None):
        """Minimum-jerk interpolation of the 6 UR5e arm joints with brief tracking settle."""
        q_start = self.cmd_arm.copy()
        q_end = np.clip(np.asarray(q_target, dtype=float), ARM_LOW, ARM_HIGH)
        steps = max(1, int(round(duration / CTRL_DT)))
        for i in range(1, steps + 1):
            s = _smoothstep(i / steps)
            q_cmd = q_start + s * (q_end - q_start)
            if not self.step_control(base_target=self.cmd_base, arm_target=q_cmd, hand_target=hand):
                return False
        for _ in range(10):
            if float(np.max(np.abs(self.data.qpos[self._arm_qpos_ids] - q_end))) < 0.035:
                break
            if not self.step_control(base_target=self.cmd_base, arm_target=q_end, hand_target=hand):
                return False
        return True

    def _solve_ik_once(self, target_pos, r_des, q_init, max_iters):
        ik_data = self._ik_data
        ik_data.qpos[:] = self.data.qpos[:]
        ik_data.qpos[self._arm_qpos_ids] = np.clip(q_init, IK_LOW, IK_HIGH)

        q_err = np.zeros(4, dtype=float)
        jacp = np.zeros((3, self.model.nv), dtype=float)
        jacr = np.zeros((3, self.model.nv), dtype=float)

        for _ in range(max_iters):
            mujoco.mj_kinematics(self.model, ik_data)
            mujoco.mj_comPos(self.model, ik_data)
            cur_pos = ik_data.site_xpos[self._grip_site_id]
            cur_mat = ik_data.site_xmat[self._grip_site_id].reshape(3, 3)

            err_p = target_pos - cur_pos
            mujoco.mju_mat2Quat(q_err, (r_des @ cur_mat.T).ravel())
            if q_err[0] < 0.0:
                q_err = -q_err
            sin_half = float(np.linalg.norm(q_err[1:]))
            if sin_half > 1e-8:
                angle = 2.0 * math.atan2(sin_half, float(q_err[0]))
                err_r = (angle / sin_half) * q_err[1:]
            else:
                err_r = 2.0 * q_err[1:]

            ep = float(np.linalg.norm(err_p))
            er = float(np.linalg.norm(err_r))
            if ep < 1.0e-3 and er < 5.0e-3:
                return ik_data.qpos[self._arm_qpos_ids].copy(), ep, er

            mujoco.mj_jacSite(self.model, ik_data, jacp, jacr, self._grip_site_id)
            j_arm = np.vstack([jacp[:, self._arm_dof_ids], jacr[:, self._arm_dof_ids]])
            err = np.concatenate([np.clip(err_p, -0.10, 0.10), np.clip(err_r, -0.35, 0.35)])

            lam = 0.04
            jj = j_arm @ j_arm.T + (lam * lam) * np.eye(6)
            dq = j_arm.T @ np.linalg.solve(jj, err)
            q_cur = ik_data.qpos[self._arm_qpos_ids]
            ik_data.qpos[self._arm_qpos_ids] = np.clip(q_cur + dq, IK_LOW, IK_HIGH)

        mujoco.mj_kinematics(self.model, ik_data)
        ep = float(np.linalg.norm(target_pos - ik_data.site_xpos[self._grip_site_id]))
        er = float(np.linalg.norm(r_des - ik_data.site_xmat[self._grip_site_id].reshape(3, 3)))
        return ik_data.qpos[self._arm_qpos_ids].copy(), ep, er

    def solve_ik(self, target_pos, hand_yaw=0.0, q_init=None, max_iters=60, allow_reseed=True):
        """Damped least-squares 6-DOF Jacobian IK in the collision-free wrist-above-palm branch."""
        target_pos = np.asarray(target_pos, dtype=float)
        r_des = _hand_down_mat(hand_yaw)
        q_ref = self.cmd_arm.copy() if q_init is None else np.asarray(q_init, dtype=float)
        best_q, best_ep, best_er = self._solve_ik_once(target_pos, r_des, q_ref, max_iters)
        if not allow_reseed or (best_ep < 3.0e-3 and best_er < 0.03):
            return best_q

        best_cost = best_ep + 0.15 * best_er
        for seed_q in IK_SEEDS:
            q, ep, er = self._solve_ik_once(target_pos, r_des, seed_q, max_iters)
            for j in (0, 4):
                for shift in (-2.0 * math.pi, 2.0 * math.pi):
                    cand = q[j] + shift
                    if IK_LOW[j] <= cand <= IK_HIGH[j] and abs(cand - q_ref[j]) < abs(q[j] - q_ref[j]):
                        q[j] = cand
            cost = ep + 0.15 * er + 0.002 * float(np.linalg.norm(q - q_ref))
            if cost < best_cost:
                best_cost, best_q, best_ep, best_er = cost, q, ep, er
        return best_q

    def current_hand_yaw(self):
        """Current world-frame hand_yaw corresponding to _hand_down_mat (column 2 of grip_site xmat)."""
        rmat = self.data.site_xmat[self._grip_site_id].reshape(3, 3)
        return math.atan2(float(rmat[1, 2]), float(rmat[0, 2]))

    def move_to_hover(self, target_pos, hand_yaw=0.0, duration=0.65, hand=None, allow_reseed=True):
        """Smooth joint-space move to an exact top-down IK pose."""
        q_goal = self.solve_ik(target_pos, hand_yaw=hand_yaw, q_init=self.cmd_arm, max_iters=70, allow_reseed=allow_reseed)
        return self.move_arm_smooth(q_goal, duration=duration, hand=hand)

    def move_ee(self, target_pos, hand_yaw=0.0, duration=0.80, hand=None):
        """Solve IK for `target_pos` and interpolate smoothly in Cartesian steps."""
        cur_pos = self.data.site_xpos[self._grip_site_id].copy()
        target_pos = np.asarray(target_pos, dtype=float)
        steps = max(1, int(round(duration / CTRL_DT)))
        q_seed = self.cmd_arm.copy()
        for i in range(1, steps + 1):
            s = _smoothstep(i / steps)
            p_i = cur_pos + s * (target_pos - cur_pos)
            q_sol = self.solve_ik(p_i, hand_yaw=hand_yaw, q_init=q_seed, max_iters=22, allow_reseed=False)
            dq = np.clip(q_sol - self.cmd_arm, -0.12, 0.12)
            q_seed = np.clip(self.cmd_arm + dq, ARM_LOW, ARM_HIGH)
            if not self.step_control(base_target=self.cmd_base, arm_target=q_seed, hand_target=hand):
                return False
        q_final = self.solve_ik(target_pos, hand_yaw=hand_yaw, q_init=q_seed, max_iters=32, allow_reseed=False)
        for _ in range(8):
            dq = np.clip(q_final - self.cmd_arm, -0.10, 0.10)
            if not self.step_control(base_target=self.cmd_base, arm_target=self.cmd_arm + dq, hand_target=hand):
                return False
            if float(np.max(np.abs(self.data.qpos[self._arm_qpos_ids] - q_final))) < 0.03:
                break
        return True

    def retract_carry(self, hand_yaw=None, duration=0.65):
        """Tuck held payload into a compact, level, palm-down carrying pose directly in front of the chassis."""
        b = self.base_pose()
        yaw = self.current_hand_yaw() if hand_yaw is None else hand_yaw
        carry_pos = [b[0] + 0.44 * math.cos(b[2]), b[1] + 0.44 * math.sin(b[2]), 0.60]
        q_carry = self.solve_ik(carry_pos, hand_yaw=yaw, q_init=self.cmd_arm, max_iters=60, allow_reseed=False)
        return self.move_arm_smooth(q_carry, duration=duration, hand=Q_AL_CLOSE)

    def _drive_direct(self, tx, ty, tyaw, carrying=False, tol_xy=0.028, tol_yaw=0.04, timeout_s=18.0):
        """Drive smoothly in a straight segment to (tx, ty, tyaw)."""
        max_lin = 0.44 if carrying else 0.62
        max_yaw = 0.55 if carrying else 0.90
        max_acc = 0.55 if carrying else 0.90
        target = np.array([tx, ty, tyaw], dtype=float)
        deadline = self.game.seconds + timeout_s
        while self.game.seconds < deadline:
            cur = self.base_pose()
            err_xy = math.hypot(tx - cur[0], ty - cur[1])
            err_yaw = abs(_wrap_angle(tyaw - cur[2]))
            on_seam = 0.85 <= abs(cur[0]) <= 1.28
            lin_cap = min(max_lin, 0.34) if on_seam else max_lin
            if err_xy <= tol_xy and err_yaw <= tol_yaw and np.linalg.norm(self.cmd_base_vel[:2]) < 0.04:
                return self.wait(0.08)
            if not self.step_control(base_target=target, max_lin_spd=lin_cap, max_yaw_spd=max_yaw, max_acc=max_acc):
                return False
        return True

    def _plan_terrace_path(self, start_xy, goal_xy, on_far, ignore_objs=()):
        """Fast 0.08 m 2D A* path on the near or far terrace avoiding all dynamic obstacles."""
        x_lo = (FAR_X_MIN + ROBOT_HALF_W + 0.02) if on_far else (NEAR_X_MIN + ROBOT_HALF_W + 0.06)
        x_hi = (FAR_X_MAX if on_far else NEAR_X_MAX) - ROBOT_HALF_W - 0.08
        y_lo = CHAMBER_Y_MIN + ROBOT_HALF_W + 0.06
        y_hi = CHAMBER_Y_MAX - ROBOT_HALF_W - 0.06

        ignore = set(ignore_objs)
        held = self.held_object_hint
        obstacles = []
        if on_far:
            px, py = self.layout["pedestal"]
            obstacles.append((px, py, 0.40 if "pedestal" in ignore else 0.53))
            for sname, spos in self.layout["sockets"].items():
                obstacles.append((spos[0], spos[1], 0.40 if sname in ignore else 0.52))
        else:
            for name in (*self.cw_names, *self.orb_names):
                if name == held:
                    continue
                pos = self.body_pos(name)
                if pos[0] < -1.10 and pos[2] < 0.35:
                    obstacles.append((float(pos[0]), float(pos[1]), 0.36 if name in ignore else 0.46))

        def run_astar(obs_list):
            def segment_clear(p1, p2, min_scale=1.0):
                dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
                steps = max(2, int(math.ceil(dist / 0.05)))
                for k in range(1, steps):
                    u = k / steps
                    px = p1[0] + u * (p2[0] - p1[0])
                    py = p1[1] + u * (p2[1] - p1[1])
                    if any(math.hypot(px - ox, py - oy) < rad * min_scale for ox, oy, rad in obs_list):
                        return False
                return True

            if segment_clear(start_xy, goal_xy):
                return [goal_xy]

            res = 0.08
            nx = max(2, int(math.floor((x_hi - x_lo) / res)) + 1)
            ny = max(2, int(math.floor((y_hi - y_lo) / res)) + 1)

            def to_grid(pt):
                ix = max(0, min(nx - 1, int(round((pt[0] - x_lo) / res))))
                iy = max(0, min(ny - 1, int(round((pt[1] - y_lo) / res))))
                return (ix, iy)

            def to_world(cell):
                return (x_lo + cell[0] * res, y_lo + cell[1] * res)

            blocked = set()
            for ix in range(nx):
                wx = x_lo + ix * res
                for iy in range(ny):
                    wy = y_lo + iy * res
                    if any(math.hypot(wx - ox, wy - oy) < rad for ox, oy, rad in obs_list):
                        blocked.add((ix, iy))

            def nearest_free(pt, cell):
                if cell not in blocked:
                    return cell, None
                best = None
                for ix in range(nx):
                    for iy in range(ny):
                        c = (ix, iy)
                        if c in blocked:
                            continue
                        w = to_world(c)
                        d = math.hypot(w[0] - pt[0], w[1] - pt[1])
                        if best is not None and d >= best[0]:
                            continue
                        if segment_clear(pt, w, min_scale=0.72):
                            best = (d, c, w)
                if best is not None:
                    return best[1], best[2]
                blocked.discard(cell)
                return cell, None

            start_c, start_esc = nearest_free(start_xy, to_grid(start_xy))
            goal_c, goal_esc = nearest_free(goal_xy, to_grid(goal_xy))

            nbrs = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)]
            open_q = [(0.0, start_c)]
            g_score = {start_c: 0.0}
            came = {}
            while open_q:
                _, cur = heapq.heappop(open_q)
                if cur == goal_c:
                    core = []
                    node = cur
                    while node in came:
                        core.append(to_world(node))
                        node = came[node]
                    core.reverse()
                    if not core or math.hypot(core[-1][0] - goal_xy[0], core[-1][1] - goal_xy[1]) > 1e-4:
                        if goal_esc is not None:
                            core.append(goal_esc)
                        core.append(goal_xy)
                    anchor = start_esc if start_esc is not None else start_xy
                    pruned = [start_esc] if start_esc is not None else []
                    idx = 0
                    while idx < len(core):
                        far = idx
                        for j in range(len(core) - 1, idx, -1):
                            if segment_clear(anchor, core[j]):
                                far = j
                                break
                        pruned.append(core[far])
                        anchor = core[far]
                        idx = far + 1
                    return pruned
                for dx, dy, cost in nbrs:
                    nxt = (cur[0] + dx, cur[1] + dy)
                    if not (0 <= nxt[0] < nx and 0 <= nxt[1] < ny) or nxt in blocked:
                        continue
                    ng = g_score[cur] + cost
                    if ng < g_score.get(nxt, 1e9):
                        g_score[nxt] = ng
                        came[nxt] = cur
                        h = math.hypot(goal_c[0] - nxt[0], goal_c[1] - nxt[1])
                        heapq.heappush(open_q, (ng + h, nxt))
            return None

        for scale in (1.0, 0.88, 0.80):
            scaled = [(ox, oy, rad * scale) for ox, oy, rad in obstacles]
            res_path = run_astar(scaled)
            if res_path is not None:
                return res_path
        return [goal_xy]

    def drive_to(self, tx, ty, tyaw=None, carrying=False, ignore_objs=()):
        """High-level collision-free A* waypoint driving between near terrace, bridge, and far altar."""
        self.current_action = f"drive_to({tx:.2f},{ty:.2f})"
        cur = self.base_pose()
        by = float(self.layout["bridge_y"])
        if tyaw is None:
            tyaw = cur[2]

        ty = max(CHAMBER_Y_MIN + ROBOT_HALF_W + 0.06, min(CHAMBER_Y_MAX - ROBOT_HALF_W - 0.06, ty))
        tx = max(NEAR_X_MIN + ROBOT_HALF_W + 0.06, min(FAR_X_MAX - ROBOT_HALF_W - 0.06, tx))

        on_near = cur[0] < -1.10
        to_far = tx > 1.10
        on_far = cur[0] > 1.10
        to_near = tx < -1.10

        waypoints = []
        if on_near and to_far:
            near_gate = (-1.42, by)
            for px, py in self._plan_terrace_path((cur[0], cur[1]), near_gate, on_far=False, ignore_objs=ignore_objs):
                waypoints.append((px, py, 0.0))
            waypoints.append((0.0, by, 0.0))
            waypoints.append((1.44, by, 0.0))
            far_pts = self._plan_terrace_path((1.44, by), (tx, ty), on_far=True, ignore_objs=ignore_objs)
            for i, (px, py) in enumerate(far_pts):
                waypoints.append((px, py, tyaw if i == len(far_pts) - 1 else 0.0))
        elif on_far and to_near:
            far_gate = (1.44, by)
            for px, py in self._plan_terrace_path((cur[0], cur[1]), far_gate, on_far=True, ignore_objs=ignore_objs):
                waypoints.append((px, py, math.pi))
            waypoints.append((0.0, by, math.pi))
            waypoints.append((-1.42, by, math.pi))
            near_pts = self._plan_terrace_path((-1.42, by), (tx, ty), on_far=False, ignore_objs=ignore_objs)
            for i, (px, py) in enumerate(near_pts):
                waypoints.append((px, py, tyaw if i == len(near_pts) - 1 else math.pi))
        elif on_near and to_near:
            pts = self._plan_terrace_path((cur[0], cur[1]), (tx, ty), on_far=False, ignore_objs=ignore_objs)
            for i, (px, py) in enumerate(pts):
                waypoints.append((px, py, tyaw if i == len(pts) - 1 else cur[2]))
        elif on_far and to_far:
            pts = self._plan_terrace_path((cur[0], cur[1]), (tx, ty), on_far=True, ignore_objs=ignore_objs)
            for i, (px, py) in enumerate(pts):
                waypoints.append((px, py, tyaw if i == len(pts) - 1 else cur[2]))
        else:
            if on_near and tx > -1.05:
                for px, py in self._plan_terrace_path((cur[0], cur[1]), (-1.42, by), on_far=False, ignore_objs=ignore_objs):
                    waypoints.append((px, py, 0.0))
            elif on_far and tx < 1.05:
                for px, py in self._plan_terrace_path((cur[0], cur[1]), (1.44, by), on_far=True, ignore_objs=ignore_objs):
                    waypoints.append((px, py, math.pi))
            waypoints.append((tx, ty, tyaw))

        for idx, (wx, wy, wyaw) in enumerate(waypoints):
            is_last = idx == len(waypoints) - 1
            if not self._drive_direct(
                wx, wy, wyaw,
                carrying=carrying,
                tol_xy=0.026 if is_last else 0.06,
                tol_yaw=0.04 if is_last else 0.12,
            ):
                return False
        return True

    def _choose_standing_pose(self, target_xy, on_far=False, stand_dist=0.56, prefer_dir=None, ignore_obj=None):
        """Compute a reachable, collision-free mobile-base standing pose facing `target_xy`."""
        tx, ty = float(target_xy[0]), float(target_xy[1])
        x_lo, x_hi = (FAR_X_MIN + ROBOT_HALF_W + 0.08, FAR_X_MAX - ROBOT_HALF_W - 0.08) if on_far else (NEAR_X_MIN + ROBOT_HALF_W + 0.08, NEAR_X_MAX - ROBOT_HALF_W - 0.10)
        y_lo, y_hi = CHAMBER_Y_MIN + ROBOT_HALF_W + 0.08, CHAMBER_Y_MAX - ROBOT_HALF_W - 0.08

        obs = []
        if on_far:
            px, py = self.layout["pedestal"]
            if ignore_obj != "pedestal":
                obs.append((px, py, 0.55))
            for sname, spos in self.layout["sockets"].items():
                if ignore_obj != sname:
                    obs.append((spos[0], spos[1], 0.54))
        else:
            for n in (*self.cw_names, *self.orb_names):
                if n == ignore_obj:
                    continue
                p = self.body_pos(n)
                if p[0] < -1.10 and p[2] < 0.35:
                    obs.append((float(p[0]), float(p[1]), 0.48))

        cur = self.base_pose()
        candidates = []
        base_angles = [i * (math.pi / 8.0) for i in range(16)]
        if prefer_dir is not None:
            base_angles = [prefer_dir] + base_angles

        for r in (stand_dist, stand_dist - 0.05, stand_dist + 0.06, stand_dist - 0.10):
            for ang in base_angles:
                sx = tx + r * math.cos(ang)
                sy = ty + r * math.sin(ang)
                if not (x_lo <= sx <= x_hi and y_lo <= sy <= y_hi):
                    continue
                if any(math.hypot(sx - ox, sy - oy) < md for ox, oy, md in obs):
                    continue
                yaw = math.atan2(ty - sy, tx - sx)
                cost = math.hypot(sx - cur[0], sy - cur[1])
                if prefer_dir is not None:
                    cost += 0.35 * abs(_wrap_angle(ang - prefer_dir))
                candidates.append((cost, sx, sy, yaw))

        if candidates:
            candidates.sort(key=lambda c: c[0])
            _, sx, sy, yaw = candidates[0]
            return sx, sy, yaw

        ang = prefer_dir if prefer_dir is not None else math.pi
        sx = max(x_lo, min(x_hi, tx + stand_dist * math.cos(ang)))
        sy = max(y_lo, min(y_hi, ty + stand_dist * math.sin(ang)))
        return sx, sy, math.atan2(ty - sy, tx - sx)

    def _pick_hand_yaw(self, obj_yaw, base_yaw):
        """Choose Allegro hand_yaw so opposing thumb + 3 fingers pinch perpendicular to handle X axis."""
        cand1 = _wrap_angle(obj_yaw + math.pi * 0.5)
        cand2 = _wrap_angle(obj_yaw - math.pi * 0.5)
        return cand1 if abs(_wrap_angle(cand1 - base_yaw)) <= abs(_wrap_angle(cand2 - base_yaw)) else cand2

    def grasp_object(self, name):
        """Drive to `name`, align Allegro 4-finger hand across its flat handle, pinch bilaterally, and lift."""
        self.current_action = f"grasp({name})"
        pos = self.body_pos(name)
        is_cw = name.startswith("cw_")
        on_far = pos[0] > 1.0
        sx, sy, yaw = self._choose_standing_pose((pos[0], pos[1]), on_far=on_far, stand_dist=0.58, ignore_obj=name)
        if not self.drive_to(sx, sy, yaw, carrying=False, ignore_objs=(name,)):
            return False

        pos = self.body_pos(name)
        rmat = self.data.xmat[self._body[name]].reshape(3, 3)
        obj_yaw = math.atan2(float(rmat[1, 0]), float(rmat[0, 0]))
        hand_yaw = self._pick_hand_yaw(obj_yaw, yaw)
        handle_z = float(pos[2]) + (0.218 if is_cw else 0.178)

        # Open 4-finger Allegro hand, hover directly above handle, descend straight around handle
        if not self.move_to_hover([pos[0], pos[1], handle_z + 0.16], hand_yaw=hand_yaw, duration=0.65, hand=Q_AL_OPEN):
            return False
        if not self.move_ee([pos[0], pos[1], handle_z], hand_yaw=hand_yaw, duration=0.50, hand=Q_AL_OPEN):
            return False

        # Close all 4 fingers + opposing thumb smoothly onto the handle (real bilateral friction pinch!)
        if not self.move_hand_smooth(Q_AL_CLOSE, duration=0.42):
            return False
        if not self.wait(0.22):
            return False

        tcon, fcon = self.bilateral_contacts(name)
        self.last_grasp_contacts[name] = (tcon, fcon)

        # Lift straight up gently, then fold into balanced palm-down carrying posture
        if not self.move_ee([pos[0], pos[1], handle_z + 0.24], hand_yaw=hand_yaw, duration=0.68, hand=Q_AL_CLOSE):
            return False
        if not self.retract_carry(hand_yaw=hand_yaw, duration=0.65):
            return False
        self.held_object_hint = name
        return True

    def _release_hand_cleanly(self):
        """Open fingers upward/outward and pull thumb straight back clear of handle posts."""
        if not self.move_hand_smooth(Q_AL_UNPINCH, duration=0.28):
            return False
        return self.wait(0.25)

    def place_on_tray(self, slot_index):
        """Place the held counterweight block cleanly into near-bridge anchor tray slot `slot_index`."""
        self.current_action = f"place_tray({slot_index})"
        slot = self.layout["tray_slots"][slot_index]
        stand_x = -1.42 if slot_index == 0 else -1.36
        stand_y = float(slot[1])
        if not self.drive_to(stand_x, stand_y, 0.0, carrying=True):
            return False

        b_rad = self.get_qpos("bridge_hinge")
        tray_z = -slot[0] * math.sin(b_rad)
        release_handle_z = max(0.0, tray_z) + 0.226
        cur_hy = self.current_hand_yaw()
        # Snap square counterweight to nearest 90-deg axis alignment so corners never catch tray walls
        hand_yaw = _wrap_angle(round(cur_hy / (0.5 * math.pi)) * (0.5 * math.pi))

        if not self.move_to_hover([slot[0], slot[1], release_handle_z + 0.16], hand_yaw=hand_yaw, duration=0.75, hand=Q_AL_CLOSE, allow_reseed=False):
            return False
        if not self.move_ee([slot[0], slot[1], release_handle_z], hand_yaw=hand_yaw, duration=0.60, hand=Q_AL_CLOSE):
            return False

        if not self._release_hand_cleanly():
            return False
        self.held_object_hint = None

        if not self.move_ee([slot[0], slot[1], release_handle_z + 0.24], hand_yaw=hand_yaw, duration=0.45, hand=Q_AL_UNPINCH):
            return False
        return self.move_arm_smooth(HOME_ARM, duration=0.55, hand=Q_AL_OPEN)

    def place_in_socket(self, socket_name):
        """Carry held shrine energy orb across the bridge and lower it into recessed far-altar `socket_name`."""
        self.current_action = f"place_socket({socket_name})"
        spos = self.layout["sockets"][socket_name]
        sx, sy, yaw = self._choose_standing_pose((spos[0], spos[1]), on_far=True, stand_dist=0.56, prefer_dir=math.pi, ignore_obj=socket_name)
        if not self.drive_to(sx, sy, yaw, carrying=True, ignore_objs=(socket_name,)):
            return False

        release_handle_z = 0.192
        hand_yaw = self.current_hand_yaw()
        if not self.move_to_hover([spos[0], spos[1], release_handle_z + 0.16], hand_yaw=hand_yaw, duration=0.70, hand=Q_AL_CLOSE, allow_reseed=False):
            return False
        if not self.move_ee([spos[0], spos[1], release_handle_z], hand_yaw=hand_yaw, duration=0.55, hand=Q_AL_CLOSE):
            return False

        if not self._release_hand_cleanly():
            return False
        self.held_object_hint = None

        if not self.move_ee([spos[0], spos[1], release_handle_z + 0.24], hand_yaw=hand_yaw, duration=0.45, hand=Q_AL_UNPINCH):
            return False
        return self.move_arm_smooth(HOME_ARM, duration=0.55, hand=Q_AL_OPEN)

    def push_lock_bolt(self):
        """Physically push the sliding bronze fulcrum locking bolt into its bridge catch using a closed Allegro fist."""
        self.current_action = "push_lock_bolt"
        by = float(self.layout["bridge_y"])
        bs = int(self.layout["bolt_side"])
        bolt_x = -0.82
        stand_x = -1.42
        stand_y = max(CHAMBER_Y_MIN + ROBOT_HALF_W + 0.08, min(CHAMBER_Y_MAX - ROBOT_HALF_W - 0.08, by + 1.10 * bs))
        if not self.drive_to(stand_x, stand_y, 0.0, carrying=False):
            return False

        y_start = by + 1.26 * bs
        y_push = by + 0.86 * bs
        z_push = 0.098
        hand_yaw = 0.0
        if not self.move_hand_smooth(Q_AL_FIST, duration=0.25):
            return False
        if not self.move_to_hover([bolt_x, y_start, z_push + 0.16], hand_yaw=hand_yaw, duration=0.60, hand=Q_AL_FIST):
            return False
        if not self.move_ee([bolt_x, y_start, z_push], hand_yaw=hand_yaw, duration=0.45, hand=Q_AL_FIST):
            return False
        if not self.move_ee([bolt_x, y_push, z_push], hand_yaw=hand_yaw, duration=1.05, hand=Q_AL_FIST):
            return False
        if not self.wait(0.35):
            return False
        if not self.move_ee([bolt_x, y_push, z_push + 0.18], hand_yaw=hand_yaw, duration=0.45, hand=Q_AL_OPEN):
            return False
        return self.move_arm_smooth(HOME_ARM, duration=0.55, hand=Q_AL_OPEN)

    def press_switch(self):
        """Drive to the far shrine pedestal and physically depress the spring-loaded pressure switch."""
        self.current_action = "press_switch"
        px, py = self.layout["pedestal"]
        sx, sy, yaw = self._choose_standing_pose((px, py), on_far=True, stand_dist=0.54, prefer_dir=math.pi, ignore_obj="pedestal")
        if not self.drive_to(sx, sy, yaw, carrying=False, ignore_objs=("pedestal",)):
            return False

        if not self.move_hand_smooth(Q_AL_FIST, duration=0.25):
            return False
        if not self.move_to_hover([px, py, 0.58], hand_yaw=yaw, duration=0.60, hand=Q_AL_FIST):
            return False
        if not self.move_ee([px, py, 0.365], hand_yaw=yaw, duration=0.60, hand=Q_AL_FIST):
            return False
        if not self.wait(0.45):
            return False
        if not self.move_ee([px, py, 0.58], hand_yaw=yaw, duration=0.45, hand=Q_AL_OPEN):
            return False
        return self.move_arm_smooth(HOME_ARM, duration=0.50, hand=Q_AL_OPEN)

    def hurl_held_orb_toward(self, target_xy, orb_index=0):
        """Attempt to physically fling a held shrine orb across the 2.24 m chasm onto the far altar."""
        self.current_action = f"hurl_orb({target_xy[0]:.2f},{target_xy[1]:.2f})"
        by = float(self.layout["bridge_y"])
        lane_offset = (-0.06, 0.0, 0.06)[orb_index % 3]
        launch_y = max(CHAMBER_Y_MIN + ROBOT_HALF_W + 0.12, min(CHAMBER_Y_MAX - ROBOT_HALF_W - 0.12, by + lane_offset))
        yaw0 = -0.30
        if not self.drive_to(-1.52, launch_y, yaw0, carrying=True):
            return False

        # High discus windup on UR5e shoulder_pan + shoulder_lift, then full-torque forward whip & open hand
        q_wind = np.array([math.pi - 1.55, -0.55, 0.90, -1.60, -1.57, 0.0], dtype=float)
        if not self.move_arm_smooth(q_wind, duration=0.45, hand=Q_AL_CLOSE):
            return False

        q_whip = np.array([math.pi + 1.55, -1.35, 0.25, -0.60, -1.57, 0.0], dtype=float)
        base_tgt = np.array([-1.32, launch_y, yaw0 + 0.45], dtype=float)
        for step_idx in range(22):
            hand_cmd = Q_AL_CLOSE if step_idx < 10 else Q_AL_OPEN
            if not self.step_control(
                base_target=base_tgt,
                arm_target=q_whip,
                hand_target=hand_cmd,
                max_lin_spd=0.75,
                max_yaw_spd=1.20,
                max_acc=1.80,
            ):
                return False
        self.held_object_hint = None
        if not self.move_arm_smooth(HOME_ARM, duration=0.45, hand=Q_AL_OPEN):
            return False
        return self.wait(3.2)

    def render_camera(self, camera_name="main_cam", width=640, height=480):
        """Render an RGB uint8 numpy image from the named MuJoCo camera."""
        key = (width, height)
        if key not in self._renderer_cache:
            self._renderer_cache[key] = mujoco.Renderer(self.model, height=height, width=width)
        ren = self._renderer_cache[key]
        ren.update_scene(self.data, camera=camera_name)
        return ren.render().copy()

    def get_public_hud(self):
        """Visible player HUD numbers (no hidden object coordinates or grip contact flags)."""
        return {
            "seconds": round(self.game.seconds, 2),
            "time_limit_s": self.game.number["time_limit_s"],
            "bridge_angle_deg": round(self.bridge_angle_deg(), 2),
            "bridge_locked": self.game.bridge_locked,
            "counterweights_seated": len(self.game.counterweights_seated),
            "counterweights_required": int(self.game.number["counterweights_required"]),
            "orbs_socketed": len(self.game.orbs_socketed),
            "orbs_required": int(self.game.number["orbs_required"]),
            "gate_activated": self.game.gate_activated,
            "source_score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
            "robot_base_pose": [round(float(x), 3) for x in self.base_pose()],
            "arm_qpos": [round(float(self.data.qpos[i]), 3) for i in self._arm_qpos_ids],
            "hand_qpos": [round(float(self.data.qpos[i]), 3) for i in self._hand_qpos_ids],
            "gripper_gap_m": round(self.hand_aperture_m(), 4),
            "over": self.game.over,
            "completed": self.game.completed,
        }

    def close(self):
        if self._record_file is not None:
            try:
                self._record_file.close()
            finally:
                self._record_file = None
        for ren in self._renderer_cache.values():
            try:
                ren.close()
            except Exception:
                pass
        self._renderer_cache.clear()


def run_trial(plan, seed, rules_off=(), record_path=None):
    """Execute one deterministic trial of `plan` on `seed` with optional `rules_off`."""
    from policies import plans

    sim = ShrineSim(seed=seed, rules_off=rules_off, record_path=record_path)
    notes = ""
    try:
        fn = plan if callable(plan) else getattr(plans, plan)
        fn(sim)
        while not sim.game.over and sim.game.seconds < SAFETY_LIMIT_S:
            if not sim.step_control(base_target=sim.cmd_base):
                break
        if not sim.game.over and sim.game.seconds >= SAFETY_LIMIT_S:
            notes = "stopped by safety clock after deadline rule was switched off"
    finally:
        sim._write_record_frame(force=True)
        sim.close()

    return {
        "completed": sim.game.completed,
        "timed_out": sim.game.timed_out,
        "seconds": round(sim.game.seconds, 3),
        "source_score": sim.game.score,
        "benchmark_score": sim.game.benchmark_score,
        "start": sim.start_state,
        "events": sim.game.events,
        "notes": notes,
    }
