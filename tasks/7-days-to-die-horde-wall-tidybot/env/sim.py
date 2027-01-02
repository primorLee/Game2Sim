"""Pure-physics MuJoCo 4.2.0 simulation runtime and shared robot skills.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Objects move
solely through real MuJoCo contacts and friction (zero gluing, zero teleporting).
All plans share the exact same low-level robot skills (`drive_to`, `grasp_panel`,
`insert_panel`, `throw_latch`, `wait_seconds`).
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

# Canonical Stanford TidyBot Kinova Gen3 7-DOF joint configurations + Robotiq 2F-85 commands
ARM_JNAMES = tuple(f"tb_joint_{i}" for i in range(1, 8))
ARM_ANAMES = tuple(f"tb_joint_{i}" for i in range(1, 8))
GRIP_ANAME = "tb_fingers_actuator"
GRIP_OPEN = 0.0
GRIP_CLOSE = 255.0

Q_HOME = np.array([0.0, 0.11, math.pi, -1.35, 0.0, -1.6816, 0.0], dtype=float)
Q_CARRY = np.array([0.0, 0.23, math.pi, -1.11, 0.0, -1.8016, 0.0], dtype=float)

# Identical physical base motion limits shared by every plan & material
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


def _gripper_down_mat(yaw: float) -> np.ndarray:
    """Gripper +Z pointing world -Z, Robotiq 2F-85 pads opening along (cos(yaw), sin(yaw), 0)."""
    return _rot_z(yaw) @ np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]])


class HordeWallEnv:
    """MuJoCo 4.2.0 runtime environment for 7 Days to Die perimeter fortification."""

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

        self.arm_jids = [self._jnt(n) for n in ARM_JNAMES]
        self.arm_qadr = [int(m.jnt_qposadr[j]) for j in self.arm_jids]
        self.arm_dadr = [int(m.jnt_dofadr[j]) for j in self.arm_jids]
        self.arm_aids = [self._act(n) for n in ARM_ANAMES]
        self.arm_lo = np.array(
            [m.jnt_range[j, 0] + 0.02 if m.jnt_limited[j] else -2.0 * math.pi for j in self.arm_jids],
            dtype=float,
        )
        self.arm_hi = np.array(
            [m.jnt_range[j, 1] - 0.02 if m.jnt_limited[j] else 2.0 * math.pi for j in self.arm_jids],
            dtype=float,
        )

        self.grip_aid = self._act(GRIP_ANAME)
        self.grip_sid = self._site("grip_site")
        self.robot_bid = self._body("robot_base")
        self._left_pad1_gid = self._geom("tb_left_pad1")
        self._right_pad1_gid = self._geom("tb_right_pad1")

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

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        d.ctrl[self.grip_aid] = GRIP_OPEN
        mujoco.mj_forward(m, d)

        # Short equilibrium settle (0.04 s) with zero commands
        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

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
        """Measured inner silicone pad separation of the Robotiq 2F-85 gripper (meters)."""
        p_l = self.data.geom_xpos[self._left_pad1_gid]
        p_r = self.data.geom_xpos[self._right_pad1_gid]
        return max(0.0, float(np.linalg.norm(p_l - p_r)) - 0.008)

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
    # Core physics step, real-contact detectors, and 20 Hz recording
    # ------------------------------------------------------------------
    def step_control(self, base_vel_des, arm_q_des, grip_des: float) -> None:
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
        self._grip_cmd = float(max(GRIP_OPEN, min(GRIP_CLOSE, grip_des)))

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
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
            for name, info in self.panel_info.items():
                gids = info["gids"]
                if g1 in gids or g2 in gids:
                    other = g2 if g1 in gids else g1
                    if other in self.left_finger_gids:
                        left_touch.add(name)
                    if other in self.right_finger_gids:
                        right_touch.add(name)
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # 1. Real bilateral silicone-pad grasp detector + floor-shove & ballistic-throw detectors
        held_now = None
        for name, info in self.panel_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            grasped = (name in left_touch and name in right_touch) and float(ppos[2]) > 0.025 and self._grip_cmd > 60.0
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

            # Find closest panel inside this bay's slot footprint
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

            # Hinged iron crossbar lock detector
            ang = self.latch_angle(bname)
            if self._latch_held[bname].step(DT_CTRL, ang >= latch_thresh) == "began":
                self.game.happen("latch_thrown", bay=bname, angle_rad=round(ang, 3))

            # Prohibited shortcut detector: departing a seated bay without throwing its latch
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
        """Damped least-squares Kinova Gen3 7-DOF arm IK in current mobile-base world pose."""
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
            mujoco.mj_fwdPosition(m, dtmp)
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
        hx, hy = self.robot_xy()
        hyaw = self.robot_yaw()
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            rx, ry = self.robot_xy()
            ryaw = self.robot_yaw()
            vx = max(-0.45, min(0.45, 6.0 * (hx - rx)))
            vy = max(-0.45, min(0.45, 6.0 * (hy - ry)))
            vw = max(-0.55, min(0.55, 5.0 * _wrap_angle(hyaw - ryaw)))
            self.step_control((vx, vy, vw), q0 + s * (q_target - q0), grip_target)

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
                # Decelerate cleanly approaching corners and goals so inertia never overshoots into obstacles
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
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._grip_cmd)

        for step_i in range(25):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
            if step_i >= 7 and self.robot_speed() < 0.015:
                break

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.06, 0.12)
        if arrived and dest_name:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def grasp_panel(self, panel_name: str) -> bool:
        """Drive to a panel on its rack, pinch its top parallel handle by friction, and lift upright."""
        if self.game.over or panel_name not in self.panel_info:
            return False
        spec = self.panel_info[panel_name]["spec"]
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.22)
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
        # Keep gripper orientation aligned within +-pi/2 of robot facing to prevent wrist windup
        if math.cos(_wrap_angle(pyaw - self.robot_yaw())) < 0.0:
            pyaw = _wrap_angle(pyaw + math.pi)
        R_grasp = _gripper_down_mat(pyaw)

        q_pre = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.14]), R_grasp, Q_HOME, Q_HOME, steps=65)
        self.move_arm_smooth(q_pre, GRIP_OPEN, 0.32)
        handle_p = self.data.site_xpos[self.panel_info[panel_name]["handle_sid"]].copy()
        q_grasp = self.solve_ik(handle_p + np.array([0.0, 0.0, -0.004]), R_grasp, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_grasp, GRIP_OPEN, 0.36)
        self.move_arm_smooth(q_grasp, GRIP_OPEN, 0.06)
        # Close Robotiq 2F-85 parallel silicone pads onto flat 36 mm handle bar (pure bilateral friction)
        self.move_arm_smooth(q_grasp, GRIP_CLOSE, 0.36)
        # Lift cleanly off rack and settle into upright carry pose
        q_lift = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.22]), R_grasp, q_grasp, Q_CARRY, steps=65)
        self.move_arm_smooth(q_lift, GRIP_CLOSE, 0.36)
        self.move_arm_smooth(Q_CARRY, GRIP_CLOSE, 0.36)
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
        # First align squarely at the wide pre-bay staging point so the carried panel never clips bay posts!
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
        # Then glide straight into the bay slot stand pose already facing straight into the breach!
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
        slot_xy = bay_local_to_world(bspec, 0.0, -0.02)
        # Cartesian-interpolated approach & vertical descent keeps wrist vertical within Kinova Gen3 torque limits
        R_ins = _gripper_down_mat(float(bspec["stand_yaw"]))
        p_cur = self.data.site_xpos[self.grip_sid].copy()
        p_above = np.array([slot_xy[0], slot_xy[1], max(0.64, float(p_cur[2]) - 0.02)], dtype=float)
        p_seat = np.array([slot_xy[0], slot_xy[1], 0.415], dtype=float)

        q_cur = self._arm_q_cmd.copy()
        for frac in (0.33, 0.67, 1.0):
            if self.game.over:
                break
            pt = p_cur + frac * (p_above - p_cur)
            q_cur = self.solve_ik(pt, R_ins, q_cur, Q_CARRY, steps=45)
            self.move_arm_smooth(q_cur, GRIP_CLOSE, 0.14)
        for frac in (0.25, 0.50, 0.75, 1.0):
            if self.game.over:
                break
            pt = p_above + frac * (p_seat - p_above)
            q_cur = self.solve_ik(pt, R_ins, q_cur, Q_HOME, steps=45)
            self.move_arm_smooth(q_cur, GRIP_CLOSE, 0.14)
        # Open Robotiq 2F-85 gripper cleanly and retract straight upward so panel settles upright in bay slot
        self.move_arm_smooth(q_cur, GRIP_OPEN, 0.24)
        q_ret = self.solve_ik(p_above, R_ins, q_cur, Q_HOME, steps=55)
        self.move_arm_smooth(q_ret, GRIP_OPEN, 0.26)
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.20)
        # Brief settle wait so BaySeatMonitor confirms stationary upright rest
        t0 = self.game.seconds
        while not self.game.over and bay_name not in self.game.seated_bays and (self.game.seconds - t0) < 0.60:
            self.step_control((0.0, 0.0, 0.0), Q_HOME, GRIP_OPEN)
        return bay_name in self.game.seated_bays

    def throw_latch(self, bay_name: str) -> bool:
        """Grasp `bay_name`'s hinged iron fortification crossbar and swing it past 45 deg to lock."""
        if self.game.over or bay_name not in self.bay_info:
            return False
        bspec = self.bay_info[bay_name]["spec"]
        stand_xy = tuple(bspec["latch_stand"])
        face_yaw = float(bspec["stand_yaw"])

        # Short sidestep from bay slot stand pose to latch stand pose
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
        tip_p = self.data.site_xpos[self.bay_info[bay_name]["latch_tip_sid"]].copy()
        # Fingers open along bay local Y (direction face_yaw), pinching the 32 mm iron lug cleanly
        R_latch = _gripper_down_mat(face_yaw)
        q_pre = self.solve_ik(tip_p + np.array([0.0, 0.0, 0.10]), R_latch, Q_HOME, Q_HOME, steps=70)
        self.move_arm_smooth(q_pre, GRIP_OPEN, 0.28)
        tip_p = self.data.site_xpos[self.bay_info[bay_name]["latch_tip_sid"]].copy()
        q_gr = self.solve_ik(tip_p + np.array([0.0, 0.0, -0.004]), R_latch, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_gr, GRIP_OPEN, 0.32)
        self.move_arm_smooth(q_gr, GRIP_OPEN, 0.06)
        self.move_arm_smooth(q_gr, GRIP_CLOSE, 0.28)

        # Swing crossbar physically along its circular hinge arc (local -X, +Z) from 0 deg to 72 deg (1.26 rad)
        lx0, ly0, lz0 = BAY_LATCH_LOCAL
        q_cur = q_gr.copy()
        for ang in np.linspace(0.18, 1.26, 9):
            if self.game.over:
                break
            wx, wy = bay_local_to_world(bspec, lx0 - BAY_LATCH_LEN * math.sin(ang), ly0)
            wz = lz0 + BAY_LATCH_LEN * math.cos(ang)
            q_cur = self.solve_ik(np.array([wx, wy, wz], dtype=float), R_latch, q_cur, Q_HOME, steps=35)
            self.move_arm_smooth(q_cur, GRIP_CLOSE, 0.08)

        # Hold briefly past lock angle so Held(0.12 s) registers, then release and home arm
        self.move_arm_smooth(q_cur, GRIP_CLOSE, 0.18)
        self.move_arm_smooth(q_cur, GRIP_OPEN, 0.16)
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.20)
        return bay_name in self.game.latched_bays
