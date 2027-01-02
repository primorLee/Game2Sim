"""MuJoCo 4.2 physics environment, low-level robot skills, contact detectors, and 20 Hz state recorder.

Every grasp is pure rigid-body finger-pad friction (zero welds, zero attachments, zero scripted poses).
"""

import json
import math
from pathlib import Path

import mujoco
import numpy as np

from env.detect import AngularSweep, Held, PlungeCounter, PourDetector
from env.layout import HERB_NAMES, WORKBENCH_Z, plan_layout
from env.rules import Game
from env.scene_builder import MAP_M_PER_UNIT, build_mj_model

CONTROL_DT = 0.010  # 100 Hz control loop (5 x 2 ms physics substeps)
PHYSICS_DT = 0.002
SUBSTEPS = 5
RECORD_DT = 0.050   # 20 Hz full-state recording


def _rotmat_error(current_R, target_R):
    """3D orientation error vector in world frame mapping `current_R` toward `target_R`."""
    c0, c1, c2 = current_R[:, 0], current_R[:, 1], current_R[:, 2]
    t0, t1, t2 = target_R[:, 0], target_R[:, 1], target_R[:, 2]
    return 0.5 * (np.cross(c0, t0) + np.cross(c1, t1) + np.cross(c2, t2))


def _panda_hand_target_R(tilt_rad=0.0):
    """Desired world rotation matrix of `robot_hand` for top-down X-pinch, tilted by `tilt_rad` for pouring.

    At Panda's home pose (with `link0` mounted at -90 deg around world Z and `joint7 = +pi/4`),
    `robot_hand` has `X_hand = [0, -1, 0]`, `Y_hand = [-1, 0, 0]` (fingers slide apart along ±X_world),
    and `Z_hand = [0, 0, -1]` (fingers point straight down -Z_world).
    Rotating by `+tilt_rad` around `+Y_world` tips a grasped water ewer's `+X` spout downward (`-Z_world`)
    into the cauldron mouth.
    """
    c, s = math.cos(tilt_rad), math.sin(tilt_rad)
    ry = np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float64)
    r0 = np.array([[0.0, -1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, -1.0]], dtype=np.float64)
    return ry @ r0


def _xarm7_hand_target_R(tilt_rad=0.0):
    """Desired world rotation matrix of `robot_xarm_gripper_base_link` for top-down X-pinch and pouring."""
    c, s = math.cos(tilt_rad), math.sin(tilt_rad)
    ry = np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float64)
    r0 = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, -1.0]], dtype=np.float64)
    return ry @ r0


class ApothecarySim:
    """Live MuJoCo 4.2 simulation of the Alchemist's Workbench for Franka Panda or Stretch 3."""

    def __init__(self, seed, rules_off=(), robot_kind="panda", record_path=None):
        self.seed = int(seed)
        self.robot_kind = robot_kind
        self.layout = plan_layout(self.seed, robot_kind=robot_kind)
        self.game = Game(off=rules_off, recipe=self.layout)
        self.model, self.data = build_mj_model(self.layout)
        self.record_path = Path(record_path) if record_path else None
        self.current_action = "idle"

        self._cache_ids()
        self._init_detectors()
        self._records = []
        self._next_record_t = 0.0

        # Settle initial contacts cleanly before recording `start`
        for _ in range(80):
            mujoco.mj_step(self.model, self.data)
        self.start_state = self._snapshot_start()
        self._maybe_record(force=True)

    def _cache_ids(self):
        m = self.model
        self.herb_body_ids = {h: m.body(f"herb_{h}").id for h in HERB_NAMES}
        self.ewer_body_id = m.body("water_ewer").id
        self.spoon_body_id = m.body("stirring_spoon").id
        self.pestle_body_id = m.body("mortar_pestle").id
        self.bellows_body_id = m.body("bellows_top").id
        self.spout_site_id = m.site("ewer_spout").id

        self.pestle_grip_gid = m.geom("pestle_grip_col").id
        self.spoon_grip_gid = m.geom("spoon_grip_col").id
        self.ewer_grip_gid = m.geom("ewer_grip_col").id
        self.bellows_top_gid = m.geom("bellows_top_col").id

        self.spoon_qadr = int(m.jnt_qposadr[m.joint("spoon_joint").id])
        self.pestle_qadr = int(m.jnt_qposadr[m.joint("pestle_joint").id])
        self.bellows_qadr = int(m.jnt_qposadr[m.joint("bellows_joint").id])

        self.act_pin_x = m.actuator("act_chart_pin_x").id
        self.act_pin_z = m.actuator("act_chart_pin_z").id
        self.pin_geom_id = m.geom("chart_pin_flask").id
        self.hearth_light_id = m.light("hearth_ember_light").id
        self.pour_mocap_id = int(m.body_mocapid[m.body("water_pour_fx").id])

        if self.robot_kind == "panda":
            self.hand_body_id = m.body("robot_hand").id
            self.lf_body_id = m.body("robot_left_finger").id
            self.rf_body_id = m.body("robot_right_finger").id
            self.arm_jids = [m.joint(f"robot_joint{i}").id for i in range(1, 8)]
            self.arm_qadrs = [int(m.jnt_qposadr[j]) for j in self.arm_jids]
            self.arm_dadrs = [int(m.jnt_dofadr[j]) for j in self.arm_jids]
            self.arm_acts = [m.actuator(f"robot_actuator{i}").id for i in range(1, 8)]
            self.grip_act = m.actuator("robot_actuator8").id
            self.left_finger_bodies = {self.lf_body_id}
            self.right_finger_bodies = {self.rf_body_id}
            self._cmd_pos = self.fingertip_midpoint().copy()
            self._panda_trim = np.zeros(3, dtype=np.float64)
            self._cmd_tilt = 0.0
            self._grip_open = True
            self._settling = True
        elif self.robot_kind == "xarm7":
            self.hand_body_id = m.body("robot_xarm_gripper_base_link").id
            self.lf_body_id = m.body("robot_left_finger").id
            self.rf_body_id = m.body("robot_right_finger").id
            self.arm_jids = [m.joint(f"robot_joint{i}").id for i in range(1, 8)]
            self.arm_qadrs = [int(m.jnt_qposadr[j]) for j in self.arm_jids]
            self.arm_dadrs = [int(m.jnt_dofadr[j]) for j in self.arm_jids]
            self.arm_acts = [m.actuator(f"robot_act{i}").id for i in range(1, 8)]
            self.grip_act = m.actuator("robot_gripper").id
            self.left_finger_bodies = {self.lf_body_id}
            self.right_finger_bodies = {self.rf_body_id}
            self._cmd_pos = self.fingertip_midpoint().copy()
            self._xarm_trim = np.zeros(3, dtype=np.float64)
            self._cmd_tilt = 0.0
            self._grip_open = True
            self._settling = True
        else:
            self.base_body_id = m.body("robot_base_link").id
            self.sg3_palm_id = m.body("robot_link_SG3_gripper_body").id
            self.lf_body_id = m.body("robot_rubber_tip_left").id
            self.rf_body_id = m.body("robot_rubber_tip_right").id
            self.left_finger_bodies = {self.lf_body_id, m.body("robot_link_gripper_finger_left").id}
            self.right_finger_bodies = {self.rf_body_id, m.body("robot_link_gripper_finger_right").id}
            self.act_bx = m.actuator("robot_base_x_act").id
            self.act_by = m.actuator("robot_base_y_act").id
            self.act_byaw = m.actuator("robot_base_yaw_act").id
            self.act_lw = m.actuator("robot_left_wheel_vel").id
            self.act_rw = m.actuator("robot_right_wheel_vel").id
            self.act_lift = m.actuator("robot_lift").id
            self.act_arm = m.actuator("robot_arm").id
            self.act_wyaw = m.actuator("robot_wrist_yaw").id
            self.act_wpitch = m.actuator("robot_wrist_pitch").id
            self.act_wroll = m.actuator("robot_wrist_roll").id
            self.act_grip = m.actuator("robot_gripper").id
            self.act_hpan = m.actuator("robot_head_pan").id
            self.act_htilt = m.actuator("robot_head_tilt").id
            self.base_x_qadr = int(m.jnt_qposadr[m.joint("robot_base_x").id])
            self._cmd_pos = self.fingertip_midpoint().copy()
            self._stretch_trim = np.zeros(3, dtype=np.float64)
            self._prev_bx = float(self.data.qpos[self.base_x_qadr])
            self._grip_open = True
            self._cmd_tilt = 0.0
            self._settling = True

    def _init_detectors(self):
        self.mortar_held = {h: Held(start_s=0.10, end_s=0.06) for h in HERB_NAMES}
        self.cauldron_held = {h: Held(start_s=0.10, end_s=0.08) for h in HERB_NAMES}
        self.off_bench_held = {name: Held(start_s=0.10) for name in (*HERB_NAMES, "water_ewer")}
        self.tool_cauldron_held = Held(start_s=0.12)
        self.pestle_counter = PlungeCounter(press_at=0.023, release_at=0.013)
        self.bellows_counter = PlungeCounter(press_at=0.023, release_at=0.013)
        self.spoon_sweep = AngularSweep(deadband_rad=0.004)
        self.pour_detector = PourDetector(min_tilt_rad=0.82, mouth_radius_m=0.120, rim_z_m=WORKBENCH_Z + 0.100, max_z_m=WORKBENCH_Z + 0.400)

    def _snapshot_start(self):
        poses = {}
        for h in HERB_NAMES:
            poses[h] = np.round(self.data.xpos[self.herb_body_ids[h]], 3).tolist()
        poses["water_ewer"] = np.round(self.data.xpos[self.ewer_body_id], 3).tolist()
        poses["cauldron_xy"] = list(self.layout["cauldron_xy"])
        poses["mortar_xy"] = list(self.layout["mortar_xy"])
        poses["bellows_xy"] = list(self.layout["bellows_xy"])
        poses["effect"] = self.layout["effect"]
        poses["target_xy"] = list(self.layout["target_xy"])
        poses["bone_xy"] = list(self.layout["bone_xy"])
        return poses

    def fingertip_midpoint(self):
        """World 3D midpoint between the left and right fingertip gripping pads (invariant to jaw opening)."""
        if self.robot_kind == "panda":
            hand_p = self.data.xpos[self.hand_body_id]
            hand_R = self.data.xmat[self.hand_body_id].reshape(3, 3)
            return hand_p + hand_R @ np.array([0.0, 0.0, 0.103])
        if self.robot_kind == "xarm7":
            hand_p = self.data.xpos[self.hand_body_id]
            hand_R = self.data.xmat[self.hand_body_id].reshape(3, 3)
            return hand_p + hand_R @ np.array([0.0, 0.0, 0.152])
        palm_p = self.data.xpos[self.sg3_palm_id]
        palm_R = self.data.xmat[self.sg3_palm_id].reshape(3, 3)
        return palm_p + palm_R @ np.array([0.0, 0.0, 0.219])

    def is_gripped(self, body_id):
        """True iff BOTH left finger and right finger have active physical contact with `body_id`."""
        left_hit = False
        right_hit = False
        d = self.data
        m = self.model
        for i in range(d.ncon):
            con = d.contact[i]
            b1 = int(m.geom_bodyid[con.geom1])
            b2 = int(m.geom_bodyid[con.geom2])
            if b1 == body_id:
                other = b2
            elif b2 == body_id:
                other = b1
            else:
                continue
            if other in self.left_finger_bodies:
                left_hit = True
            elif other in self.right_finger_bodies:
                right_hit = True
            if left_hit and right_hit:
                return True
        return False

    def robot_touches(self, body_id):
        """True if any robot body geom is currently in physical contact with `body_id`."""
        d = self.data
        m = self.model
        for i in range(d.ncon):
            con = d.contact[i]
            b1 = int(m.geom_bodyid[con.geom1])
            b2 = int(m.geom_bodyid[con.geom2])
            if b1 == body_id:
                other = b2
            elif b2 == body_id:
                other = b1
            else:
                continue
            bname = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, other) or ""
            if bname.startswith("robot_"):
                return True
        return False

    def currently_held_name(self):
        for h, bid in self.herb_body_ids.items():
            if self.is_gripped(bid):
                return h
        for name, bid in (("water_ewer", self.ewer_body_id), ("stirring_spoon", self.spoon_body_id), ("mortar_pestle", self.pestle_body_id)):
            if self.is_gripped(bid):
                return name
        return ""

    def _body_speed(self, body_id):
        vel = np.zeros(6, dtype=np.float64)
        mujoco.mj_objectVelocity(self.model, self.data, mujoco.mjtObj.mjOBJ_BODY, body_id, vel, 0)
        return float(np.linalg.norm(vel[3:6]))

    def _ewer_tilt_rad(self):
        rmat = self.data.xmat[self.ewer_body_id].reshape(3, 3)
        up_z = float(np.clip(rmat[2, 2], -1.0, 1.0))
        return math.acos(up_z)

    def _update_detectors(self, dt):
        mx, my = self.layout["mortar_xy"]
        cx, cy = self.layout["cauldron_xy"]

        # 1. Herb placement in mortar, cauldron, or dropped off workbench
        for h, bid in self.herb_body_ids.items():
            pos = self.data.xpos[bid]
            spd = self._body_speed(bid)
            gripped = self.is_gripped(bid)

            in_mortar_vol = (
                not gripped
                and math.hypot(pos[0] - mx, pos[1] - my) <= 0.062
                and (WORKBENCH_Z + 0.004) <= pos[2] <= (WORKBENCH_Z + 0.098)
            )
            # Require stillness to begin counting as placed, but stay in mortar while pestle vibrates it!
            in_mortar = in_mortar_vol if self.mortar_held[h].on else (in_mortar_vol and spd < 0.08)
            m_ev = self.mortar_held[h].step(dt, in_mortar)
            if m_ev == "began":
                self.game.happen("placed_in_mortar", herb=h)
            elif m_ev == "ended":
                self.game.happen("removed_from_mortar", herb=h)

            in_cauldron = (
                not gripped
                and spd < 0.12
                and math.hypot(pos[0] - cx, pos[1] - cy) <= 0.082
                and (WORKBENCH_Z + 0.030) <= pos[2] <= (WORKBENCH_Z + 0.112)
            )
            c_ev = self.cauldron_held[h].step(dt, in_cauldron)
            if c_ev == "began":
                self.game.happen("herb_added_to_cauldron", herb=h)

            off_bench = pos[2] < 0.45 or abs(pos[0]) > 0.85 or pos[1] < -1.05 or pos[1] > 0.45
            if self.off_bench_held[h].step(dt, off_bench) == "began":
                self.game.happen("ingredient_off_workbench", item=h)

        # 2. Water ewer dropped off workbench or dropped inside cauldron (prohibited)
        epos = self.data.xpos[self.ewer_body_id]
        egripped = self.is_gripped(self.ewer_body_id)
        if self.off_bench_held["water_ewer"].step(dt, epos[2] < 0.45) == "began":
            self.game.happen("ingredient_off_workbench", item="water_ewer")
        ewer_in_caul = (
            not egripped
            and math.hypot(epos[0] - cx, epos[1] - cy) <= 0.084
            and epos[2] < (WORKBENCH_Z + 0.115)
        )
        if self.tool_cauldron_held.step(dt, ewer_in_caul) == "began":
            self.game.happen("tool_in_cauldron", tool="water_ewer")

        # 3. Rocker pestle plunge strokes while gripped and an herb rests in the mortar
        pestle_angle = float(self.data.qpos[self.pestle_qadr])
        pestle_valid = self.is_gripped(self.pestle_body_id) and (self.game.mortar_herb is not None)
        if self.pestle_counter.step(pestle_angle, valid=pestle_valid):
            self.game.happen("pestle_stroke")

        # 4. Stirring spoon angular sweep while gripped
        spoon_angle = float(self.data.qpos[self.spoon_qadr])
        d_rad = self.spoon_sweep.step(spoon_angle, gripped=self.is_gripped(self.spoon_body_id))
        if d_rad > 0.0:
            self.game.happen("stir_increment", d_rad=d_rad)

        # 5. Brass water ewer tilt pouring over cauldron mouth
        spout_xyz = self.data.site_xpos[self.spout_site_id]
        tilt = self._ewer_tilt_rad()
        is_pouring = self.pour_detector.pouring(spout_xyz, (cx, cy), tilt, gripped=egripped)
        if is_pouring:
            self.game.happen("water_pour_increment", dt=dt)
            self.data.mocap_pos[self.pour_mocap_id] = [spout_xyz[0], spout_xyz[1], spout_xyz[2]]
        else:
            self.data.mocap_pos[self.pour_mocap_id] = [0.0, 0.0, -1.0]

        # 6. Hearth bellows physical compression strokes caused by robot contact
        bellows_disp = float(self.data.qpos[self.bellows_qadr])
        if self.bellows_counter.step(bellows_disp, valid=self.robot_touches(self.bellows_body_id)):
            self.game.happen("bellows_stroke")

        # 7. Sync live 3D wall-chart potion pin & hearth ember brightness
        self.data.ctrl[self.act_pin_x] = float(np.clip(self.game.potion_xy[0] * MAP_M_PER_UNIT, -0.25, 0.25))
        self.data.ctrl[self.act_pin_z] = float(np.clip(self.game.potion_xy[1] * MAP_M_PER_UNIT, -0.25, 0.25))
        if self.game.ruined:
            self.model.geom_rgba[self.pin_geom_id] = [0.86, 0.14, 0.12, 0.98]
        elif self.game.infused_tier == 3:
            self.model.geom_rgba[self.pin_geom_id] = [1.00, 0.84, 0.18, 1.00]
        else:
            h_share = max(0.0, min(1.0, self.game.health))
            self.model.geom_rgba[self.pin_geom_id] = [1.0 - 0.8 * h_share, 0.20 + 0.74 * h_share, 0.78 * h_share, 0.98]
        heat_boost = 1.0 + 0.85 * self.game.coal_heat
        self.model.light_diffuse[self.hearth_light_id] = [0.48 * heat_boost, 0.22 * heat_boost, 0.07 * heat_boost]

    def _apply_panda_ik(self, target_tip_xyz, tilt_rad):
        """Phase-margin-safe proportional damped-least-squares IK + anti-windup gravity trim on `robot_hand`."""
        target_R = _panda_hand_target_R(tilt_rad)
        desired_hand_p = target_tip_xyz - target_R @ np.array([0.0, 0.0, 0.103], dtype=np.float64)
        curr_hand_p = self.data.xpos[self.hand_body_id]
        curr_hand_R = self.data.xmat[self.hand_body_id].reshape(3, 3)

        raw_pos_err = desired_hand_p - curr_hand_p
        if self._settling:
            self._panda_trim = np.clip(self._panda_trim + 0.018 * raw_pos_err, -0.018, 0.018)

        err = np.zeros(6, dtype=np.float64)
        err[:3] = 1.65 * raw_pos_err + self._panda_trim
        err[3:] = 1.85 * _rotmat_error(curr_hand_R, target_R)

        jacp = np.zeros((3, self.model.nv), dtype=np.float64)
        jacr = np.zeros((3, self.model.nv), dtype=np.float64)
        mujoco.mj_jacBody(self.model, self.data, jacp, jacr, self.hand_body_id)
        J = np.vstack([jacp[:, self.arm_dadrs], jacr[:, self.arm_dadrs]])

        q_curr = np.array([self.data.qpos[idx] for idx in self.arm_qadrs], dtype=np.float64)
        q_nom = np.array([0.0, -0.40, 0.0, -2.10, 0.0, 1.72, 0.7854], dtype=np.float64)
        lam = 0.025
        JJt = J @ J.T + (lam * lam) * np.eye(6)
        J_pinv = J.T @ np.linalg.inv(JJt)
        dq = J_pinv @ err + 0.06 * (np.eye(7) - J_pinv @ J) @ (q_nom - q_curr)
        dq = np.clip(dq, -0.22, 0.22)

        q_cmd = q_curr + dq
        for i, act_id in enumerate(self.arm_acts):
            lo, hi = self.model.actuator_ctrlrange[act_id]
            self.data.ctrl[act_id] = float(np.clip(q_cmd[i], lo, hi))
        self.data.ctrl[self.grip_act] = 0.040 if self._grip_open else -0.010

    def _apply_xarm7_ik(self, target_tip_xyz, tilt_rad):
        """Phase-margin-safe proportional damped-least-squares IK + anti-windup gravity trim on UFactory xArm7."""
        target_R = _xarm7_hand_target_R(tilt_rad)
        desired_hand_p = target_tip_xyz - target_R @ np.array([0.0, 0.0, 0.152], dtype=np.float64)
        curr_hand_p = self.data.xpos[self.hand_body_id]
        curr_hand_R = self.data.xmat[self.hand_body_id].reshape(3, 3)

        raw_pos_err = desired_hand_p - curr_hand_p
        if self._settling:
            self._xarm_trim = np.clip(self._xarm_trim + 0.022 * raw_pos_err, -0.026, 0.026)

        err = np.zeros(6, dtype=np.float64)
        err[:3] = 1.85 * raw_pos_err + self._xarm_trim
        err[3:] = 1.95 * _rotmat_error(curr_hand_R, target_R)

        jacp = np.zeros((3, self.model.nv), dtype=np.float64)
        jacr = np.zeros((3, self.model.nv), dtype=np.float64)
        mujoco.mj_jacBody(self.model, self.data, jacp, jacr, self.hand_body_id)
        J = np.vstack([jacp[:, self.arm_dadrs], jacr[:, self.arm_dadrs]])

        q_curr = np.array([self.data.qpos[idx] for idx in self.arm_qadrs], dtype=np.float64)
        q_nom = np.array([0.0, -0.35, 0.0, 1.05, 0.0, 1.40, 0.0], dtype=np.float64)
        lam = 0.025
        JJt = J @ J.T + (lam * lam) * np.eye(6)
        J_pinv = J.T @ np.linalg.inv(JJt)
        dq = J_pinv @ err + 0.06 * (np.eye(7) - J_pinv @ J) @ (q_nom - q_curr)
        dq = np.clip(dq, -0.26, 0.26)

        q_cmd = q_curr + dq
        for i, act_id in enumerate(self.arm_acts):
            lo, hi = self.model.actuator_ctrlrange[act_id]
            self.data.ctrl[act_id] = float(np.clip(q_cmd[i], lo, hi))
        self.data.ctrl[self.grip_act] = 0.0 if self._grip_open else 255.0

    def _apply_stretch_control(self, target_tip_xyz, tilt_rad):
        """Critically damped Cartesian feedforward + anti-windup settling trim for Hello Robot Stretch 3."""
        tips = self.fingertip_midpoint()
        base_p = self.data.xpos[self.base_body_id]

        err = target_tip_xyz - tips
        if self._settling:
            self._stretch_trim = np.clip(self._stretch_trim + 0.022 * err, -0.024, 0.024)

        bx_des = float(np.clip(target_tip_xyz[0] + 0.021 + self._stretch_trim[0], -0.85, 0.85))
        arm_des = float(
            np.clip(
                (-0.206 - target_tip_xyz[1]) - 0.219 * math.sin(tilt_rad) - self._stretch_trim[1],
                0.0,
                0.52,
            )
        )
        lift_des = float(
            np.clip(
                (target_tip_xyz[2] + 0.120) - 0.219 * (1.0 - math.cos(tilt_rad)) + self._stretch_trim[2],
                0.05,
                1.09,
            )
        )

        self.data.ctrl[self.act_bx] = bx_des
        self.data.ctrl[self.act_by] = 0.0
        self.data.ctrl[self.act_byaw] = 0.0
        curr_bx = float(self.data.qpos[self.base_x_qadr])
        vx = (curr_bx - self._prev_bx) / CONTROL_DT
        self._prev_bx = curr_bx
        v_wheel = float(np.clip(vx / 0.051, -5.8, 5.8))
        self.data.ctrl[self.act_lw] = -v_wheel
        self.data.ctrl[self.act_rw] = v_wheel

        self.data.ctrl[self.act_lift] = lift_des
        self.data.ctrl[self.act_arm] = arm_des

        self.data.ctrl[self.act_wyaw] = 0.0
        self.data.ctrl[self.act_wpitch] = float(np.clip(-1.5707963 + tilt_rad, -1.5707963, 0.45))
        self.data.ctrl[self.act_wroll] = 0.0

        # +0.015 opens SG3 rubber pads to 62.4 mm inner gap (15 mm clearance per side on 32 mm collars, fits inside mortar)
        self.data.ctrl[self.act_grip] = 0.015 if self._grip_open else -0.019
        dx_h = tips[0] - base_p[0]
        dy_h = tips[1] - base_p[1]
        self.data.ctrl[self.act_hpan] = float(np.clip(math.atan2(dy_h, dx_h), -2.4, -0.7))
        self.data.ctrl[self.act_htilt] = -0.58

    def step_control(self, target_tip_xyz=None, tilt_rad=None, grip_open=None, action_name=None):
        """Advance one 10 ms control step (5 x 2 ms physics substeps) with smooth speed-limited motion."""
        if self.game.over:
            return
        if action_name is not None:
            self.current_action = action_name
        if grip_open is not None:
            self._grip_open = bool(grip_open)
        if tilt_rad is not None:
            max_dtilt = 2.2 * CONTROL_DT
            diff_t = float(tilt_rad) - self._cmd_tilt
            self._cmd_tilt += float(np.clip(diff_t, -max_dtilt, max_dtilt))

        if target_tip_xyz is not None:
            goal = np.asarray(target_tip_xyz, dtype=np.float64)
            delta = goal - self._cmd_pos
            dist = float(np.linalg.norm(delta))
            if self.robot_kind in ("panda", "xarm7"):
                max_v = 0.34 if not self._grip_open else 0.50
            else:
                max_v = 0.30 if not self._grip_open else 0.42
            max_step = max_v * CONTROL_DT
            if dist > max_step:
                self._cmd_pos = self._cmd_pos + delta * (max_step / dist)
                self._settling = False
            else:
                self._cmd_pos = goal.copy()
                self._settling = True
        else:
            self._settling = True

        if self.robot_kind == "panda":
            self._apply_panda_ik(self._cmd_pos, self._cmd_tilt)
        elif self.robot_kind == "xarm7":
            self._apply_xarm7_ik(self._cmd_pos, self._cmd_tilt)
        else:
            self._apply_stretch_control(self._cmd_pos, self._cmd_tilt)

        for _ in range(SUBSTEPS):
            if self.game.over:
                break
            mujoco.mj_step(self.model, self.data)
            self._update_detectors(PHYSICS_DT)
            self.game.tick(PHYSICS_DT)
        self._maybe_record()

    def _maybe_record(self, force=False):
        if self.record_path is None:
            return
        if not force and self.game.seconds + 1e-9 < self._next_record_t:
            return
        self._next_record_t = self.game.seconds + RECORD_DT
        self._records.append(
            (
                float(self.game.seconds),
                self.data.qpos.astype(np.float32).copy(),
                self.data.qvel.astype(np.float32).copy(),
                self.data.ctrl.astype(np.float32).copy(),
                self.data.xpos.astype(np.float32).copy(),
                self.data.xquat.astype(np.float32).copy(),
                int(self.data.ncon),
                self.currently_held_name(),
                np.array(self.game.potion_xy, dtype=np.float32),
                float(self.game.health),
                float(self.game.coal_heat),
                float(self.game.score),
                float(self.game.benchmark_score),
                str(self.current_action),
            )
        )

    def save_recording(self):
        if self.record_path is None or not self._records:
            return
        self._maybe_record(force=True)
        self.record_path.parent.mkdir(parents=True, exist_ok=True)
        cols = list(zip(*self._records))
        np.savez_compressed(
            self.record_path,
            seed=np.int32(self.seed),
            robot_kind=np.array(self.robot_kind),
            t=np.asarray(cols[0], dtype=np.float32),
            qpos=np.stack(cols[1], axis=0),
            qvel=np.stack(cols[2], axis=0),
            ctrl=np.stack(cols[3], axis=0),
            body_xpos=np.stack(cols[4], axis=0),
            body_xquat=np.stack(cols[5], axis=0),
            contact_counts=np.asarray(cols[6], dtype=np.int32),
            gripped_object=np.asarray(cols[7], dtype="<U24"),
            potion_xy=np.stack(cols[8], axis=0),
            health=np.asarray(cols[9], dtype=np.float32),
            coal_heat=np.asarray(cols[10], dtype=np.float32),
            source_score=np.asarray(cols[11], dtype=np.float32),
            benchmark_score=np.asarray(cols[12], dtype=np.float32),
            action_name=np.asarray(cols[13], dtype="<U32"),
            events_json=np.array(json.dumps(self.game.events)),
            layout_json=np.array(json.dumps(self.layout)),
        )

    # ------------------------------------------------------------------
    # Shared physical low-level skills (used identically by all plans!)
    # ------------------------------------------------------------------
    def move_to(self, xyz, tilt_rad=0.0, grip_open=None, tol=0.011, timeout_s=4.5, label="move"):
        goal = np.asarray(xyz, dtype=np.float64)
        if self.robot_kind == "stretch3":
            timeout_s = max(timeout_s, 6.5)
            tol = max(tol, 0.014)
        steps = int(round(timeout_s / CONTROL_DT))
        for _ in range(steps):
            if self.game.over:
                return
            self.step_control(target_tip_xyz=goal, tilt_rad=tilt_rad, grip_open=grip_open, action_name=label)
            err = float(np.linalg.norm(self.fingertip_midpoint() - goal))
            rot_ok = True
            if self.robot_kind == "panda":
                curr_R = self.data.xmat[self.hand_body_id].reshape(3, 3)
                rot_ok = float(np.linalg.norm(_rotmat_error(curr_R, _panda_hand_target_R(tilt_rad)))) <= 0.06
            elif self.robot_kind == "xarm7":
                curr_R = self.data.xmat[self.hand_body_id].reshape(3, 3)
                rot_ok = float(np.linalg.norm(_rotmat_error(curr_R, _xarm7_hand_target_R(tilt_rad)))) <= 0.07
            if err <= tol and abs(self._cmd_tilt - tilt_rad) <= 0.05 and rot_ok:
                break
            yield

    def wait_s(self, duration_s, grip_open=None, tilt_rad=None, label="hold"):
        hold_xyz = self._cmd_pos.copy()
        t_val = self._cmd_tilt if tilt_rad is None else tilt_rad
        steps = max(1, int(round(duration_s / CONTROL_DT)))
        for _ in range(steps):
            if self.game.over:
                return
            self.step_control(target_tip_xyz=hold_xyz, tilt_rad=t_val, grip_open=grip_open, action_name=label)
            yield

    def pick_herb(self, herb_name):
        hover_z = WORKBENCH_Z + 0.275
        bid = self.herb_body_ids[herb_name]
        pos = self.data.xpos[bid].copy()
        yield from self.move_to([pos[0], pos[1], hover_z], tilt_rad=0.0, grip_open=True, label=f"approach_{herb_name}")
        pos = self.data.xpos[bid].copy()
        grasp_offset_z = 0.038 if self.robot_kind == "xarm7" else 0.028
        grasp_tol = 0.006 if self.robot_kind == "xarm7" else 0.008
        grasp_z = float(pos[2] + grasp_offset_z)
        yield from self.move_to([pos[0], pos[1], grasp_z], tilt_rad=0.0, grip_open=True, tol=grasp_tol, label=f"lower_{herb_name}")
        yield from self.wait_s(0.34, grip_open=False, label=f"grasp_{herb_name}")
        yield from self.move_to([pos[0], pos[1], hover_z], tilt_rad=0.0, grip_open=False, label=f"lift_{herb_name}")

    def place_in_mortar(self):
        hover_z = WORKBENCH_Z + 0.275
        mx, my = self.layout["mortar_xy"]
        drop_y = my + 0.016
        yield from self.move_to([mx, drop_y, hover_z], tilt_rad=0.0, grip_open=False, label="carry_to_mortar")
        yield from self.move_to([mx, drop_y, WORKBENCH_Z + 0.048], tilt_rad=0.0, grip_open=False, tol=0.010, label="lower_to_mortar")
        yield from self.wait_s(0.36, grip_open=True, label="release_in_mortar")
        yield from self.move_to([mx, drop_y, hover_z], tilt_rad=0.0, grip_open=True, label="clear_mortar")

    def grind_mortar(self, strokes=2):
        hover_z = WORKBENCH_Z + 0.275
        gpos = self.data.geom_xpos[self.pestle_grip_gid].copy()
        hx, hy, hz = float(gpos[0]), float(gpos[1]), float(gpos[2])
        yield from self.move_to([hx, hy, hover_z], tilt_rad=0.0, grip_open=True, label="approach_pestle")
        gpos = self.data.geom_xpos[self.pestle_grip_gid].copy()
        hx, hy, hz = float(gpos[0]), float(gpos[1]), float(gpos[2])
        yield from self.move_to([hx, hy, hz], tilt_rad=0.0, grip_open=True, tol=0.008, label="align_pestle")
        yield from self.wait_s(0.30, grip_open=False, label="grasp_pestle")

        for s_idx in range(strokes):
            yield from self.move_to([hx, hy, hz - 0.042], tilt_rad=0.0, grip_open=False, tol=0.010, timeout_s=1.8, label=f"grind_plunge_{s_idx+1}")
            yield from self.wait_s(0.16, grip_open=False, label="grind_hold")
            yield from self.move_to([hx, hy, hz + 0.006], tilt_rad=0.0, grip_open=False, tol=0.010, timeout_s=1.8, label=f"grind_return_{s_idx+1}")
            yield from self.wait_s(0.16, grip_open=False, label="grind_top")
        yield from self.wait_s(0.24, grip_open=True, label="release_pestle")
        yield from self.move_to([hx, hy, hover_z], tilt_rad=0.0, grip_open=True, label="clear_pestle")

    def place_in_cauldron(self, x_offset=0.0):
        hover_z = WORKBENCH_Z + 0.275
        cx, cy = self.layout["cauldron_xy"]
        drop_xy = [cx + x_offset, cy + 0.030]
        yield from self.move_to([drop_xy[0], drop_xy[1], hover_z], tilt_rad=0.0, grip_open=False, label="carry_to_cauldron")
        yield from self.move_to([drop_xy[0], drop_xy[1], WORKBENCH_Z + 0.148], tilt_rad=0.0, grip_open=False, tol=0.012, label="lower_to_cauldron")
        yield from self.wait_s(0.36, grip_open=True, label="drop_in_cauldron")
        yield from self.move_to([drop_xy[0], drop_xy[1], hover_z], tilt_rad=0.0, grip_open=True, label="clear_cauldron")

    def stir_cauldron(self, fraction=1.0):
        """Grasp the wooden stirring spoon handle and physically sweep it forward/back until `fraction` of the leg is stirred."""
        hover_z = WORKBENCH_Z + 0.275
        spos = self.data.geom_xpos[self.spoon_grip_gid].copy()
        sx, sy, sz = float(spos[0]), float(spos[1]), float(spos[2])
        yield from self.move_to([sx, sy, hover_z], tilt_rad=0.0, grip_open=True, label="approach_spoon")
        spos = self.data.geom_xpos[self.spoon_grip_gid].copy()
        sx, sy, sz = float(spos[0]), float(spos[1]), float(spos[2])
        yield from self.move_to([sx, sy, sz], tilt_rad=0.0, grip_open=True, tol=0.008, label="align_spoon")
        yield from self.wait_s(0.32, grip_open=False, label="grasp_spoon")

        if self.game.path_queue:
            total_len = self.game.path_queue[0][3]
            want_rem = max(0.0, (1.0 - float(fraction)) * total_len)
        else:
            want_rem = 0.0

        piv_y = float(self.layout["cauldron_xy"][1] - 0.045)
        piv_z = WORKBENCH_Z + 0.115
        r_spoon = 0.045
        full_leg = fraction >= 0.999
        amp_ang = 0.32 if full_leg else 0.24
        stop_tol = 0.0 if full_leg else 0.02
        direction = 1.0
        for _ in range(12):
            if self.game.over or not self.game.path_queue:
                break
            rem_now = math.hypot(self.game.path_queue[0][1], self.game.path_queue[0][2])
            if not full_leg and rem_now <= want_rem + stop_tol:
                break
            ang_goal = direction * amp_ang
            direction *= -1.0
            ty = piv_y - r_spoon * math.sin(ang_goal)
            tz = piv_z + r_spoon * math.cos(ang_goal)
            steps = int(round(1.0 / CONTROL_DT))
            for _ in range(steps):
                if self.game.over or not self.game.path_queue:
                    break
                rem_now = math.hypot(self.game.path_queue[0][1], self.game.path_queue[0][2])
                if not full_leg and rem_now <= want_rem + stop_tol:
                    break
                self.step_control(target_tip_xyz=[sx, ty, tz], tilt_rad=0.0, grip_open=False, action_name="stir_cauldron")
                yield
                if abs(self.fingertip_midpoint()[1] - ty) <= 0.006:
                    break

        # Release gripper BEFORE lifting so returning the hand does not stir past `fraction`!
        yield from self.wait_s(0.26, grip_open=True, label="release_spoon")
        curr_y = float(self.fingertip_midpoint()[1])
        yield from self.move_to([sx, curr_y, hover_z], tilt_rad=0.0, grip_open=True, label="clear_spoon")

    def pour_water_to_target_radius(self):
        """Grasp brass water ewer, carry over cauldron, tilt to pour until radial distance reaches |target_xy|, and return."""
        hover_z = WORKBENCH_Z + 0.275
        egpos = self.data.geom_xpos[self.ewer_grip_gid].copy()
        wx, wy, gz = float(egpos[0]), float(egpos[1]), float(egpos[2])
        cx, cy = self.layout["cauldron_xy"]
        target_r = math.hypot(*self.layout["target_xy"])

        yield from self.move_to([wx, wy, hover_z], tilt_rad=0.0, grip_open=True, label="approach_water_ewer")
        egpos = self.data.geom_xpos[self.ewer_grip_gid].copy()
        wx, wy, gz = float(egpos[0]), float(egpos[1]), float(egpos[2])
        yield from self.move_to([wx, wy, gz], tilt_rad=0.0, grip_open=True, tol=0.008, label="align_water_ewer")
        yield from self.wait_s(0.35, grip_open=False, label="grasp_water_ewer")
        yield from self.move_to([wx, wy, hover_z], tilt_rad=0.0, grip_open=False, label="lift_water_ewer")

        pour_xyz = [cx - 0.028, cy + 0.022, WORKBENCH_Z + 0.245]
        yield from self.move_to(pour_xyz, tilt_rad=0.0, grip_open=False, label="carry_ewer_to_cauldron")

        pour_lead = 0.27 if self.robot_kind == "stretch3" else 0.20
        max_pour_steps = int(round(6.0 / CONTROL_DT))
        for _ in range(max_pour_steps):
            if self.game.over:
                break
            curr_r = math.hypot(*self.game.potion_xy)
            if curr_r <= target_r + pour_lead:
                break
            self.step_control(target_tip_xyz=pour_xyz, tilt_rad=1.12, grip_open=False, action_name="pour_water_ladle")
            yield

        yield from self.move_to([cx - 0.028, cy + 0.022, hover_z], tilt_rad=0.0, grip_open=False, timeout_s=2.2, label="upright_water_ewer")
        cw_x, cw_y = self.layout["water_ewer_xy"]
        yield from self.move_to([cw_x, cw_y, hover_z], tilt_rad=0.0, grip_open=False, label="return_water_ewer")
        yield from self.move_to([cw_x, cw_y, WORKBENCH_Z + 0.080], tilt_rad=0.0, grip_open=False, tol=0.012, label="set_down_water_ewer")
        yield from self.wait_s(0.28, grip_open=True, label="release_water_ewer")
        yield from self.move_to([cw_x, cw_y, hover_z], tilt_rad=0.0, grip_open=True, label="clear_water_ewer")

    def pump_bellows(self, strokes=2):
        """Close gripper into a firm presser and physically compress the spring hearth bellows `strokes` times."""
        hover_z = WORKBENCH_Z + 0.260
        bpos = self.data.geom_xpos[self.bellows_top_gid].copy()
        bx, by, top_z = float(bpos[0]), float(bpos[1]), float(bpos[2])
        yield from self.move_to([bx, by, hover_z], tilt_rad=0.0, grip_open=False, label="approach_bellows")
        for s_idx in range(strokes):
            if self.game.over:
                break
            yield from self.move_to([bx, by, top_z + 0.038], tilt_rad=0.0, grip_open=False, tol=0.012, timeout_s=1.8, label=f"ready_bellows_{s_idx+1}")
            yield from self.move_to([bx, by, top_z - 0.038], tilt_rad=0.0, grip_open=False, tol=0.012, timeout_s=1.8, label=f"press_bellows_{s_idx+1}")
            yield from self.wait_s(0.16, grip_open=False, label="hold_bellows")
            yield from self.move_to([bx, by, top_z + 0.045], tilt_rad=0.0, grip_open=False, tol=0.012, timeout_s=1.8, label=f"release_bellows_{s_idx+1}")
            yield from self.wait_s(0.14, grip_open=False, label="rearm_bellows")
