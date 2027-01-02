"""Franka Emika Panda control: Mink inverse kinematics, joint and Cartesian limits, shared skills.

A trial uses one Arm. Every plan calls the same skills in this module, so plans differ in decisions
and not in how they move or grip.
"""

import math

import mink
import numpy as np
from scipy.spatial.transform import Rotation

CONTROL_DT = 0.01
PHYSICS_DT = 0.002
SUBSTEPS = 5

HOME_Q = (0.0, 0.0, 0.0, -1.57079, 0.0, 1.57079, -0.7853)
GRIPPER_MAX_M = 0.04
GRIPPER_CTRL_MAX = 255.0

# Franka Emika Panda data sheet limits, also enforced by the model actuators
JOINT_VEL_LIMITS = {
    "joint1": 2.175,
    "joint2": 2.175,
    "joint3": 2.175,
    "joint4": 2.175,
    "joint5": 2.61,
    "joint6": 2.61,
    "joint7": 2.61,
}

CART_SPEED_MAX = 0.25
CART_ACCEL_MAX = 1.0
SWEEP_SPEED_MAX = 0.12
WORKSPACE_LOW = np.array([0.30, -0.30, 0.60], dtype=float)
WORKSPACE_HIGH = np.array([0.78, 0.30, 1.05], dtype=float)

# hand pointing straight down in the Panda zero orientation; fingers close along the world x axis
DOWN_ROT = np.array([
    [0.0, 1.0, 0.0],
    [1.0, 0.0, 0.0],
    [0.0, 0.0, -1.0],
])


def check_workspace(position):
    """Raise ValueError if a Cartesian target is outside the guarded workspace."""
    p = np.asarray(position, dtype=float)
    if p.shape != (3,) or not np.all(np.isfinite(p)):
        raise ValueError("a target position must be three finite numbers")
    if np.any(p < WORKSPACE_LOW - 1e-9) or np.any(p > WORKSPACE_HIGH + 1e-9):
        raise ValueError(f"target {p.round(4).tolist()} is outside the guarded workspace")
    return p


def _rotation_between(r0, r1):
    """World-frame rotation vector that turns r0 into r1."""
    return Rotation.from_matrix(np.asarray(r1) @ np.asarray(r0).T).as_rotvec()


class Arm:
    """Mink 1.5 IK at 100 Hz on the Panda joints, with the fingers and free bodies frozen."""

    def __init__(self, ep):
        self.ep = ep
        model = ep.world.model
        data = ep.world.data
        self.model = model
        self.data = data
        self.tcp_site = model.site("tcp").id
        self.config = mink.Configuration(model, q=np.array(data.qpos, dtype=float))
        self.frame_task = mink.FrameTask(
            "tcp", "site", position_cost=1.0, orientation_cost=1.0, lm_damping=1e-3
        )
        self.limits = [
            mink.ConfigurationLimit(model),
            mink.VelocityLimit(model, velocities=dict(JOINT_VEL_LIMITS)),
        ]
        frozen = [7, 8] + list(range(9, model.nv))
        self.constraints = [mink.DofFreezingTask(model, dof_indices=frozen)]
        self.q_ik = np.array(data.qpos, dtype=float)
        self.q_cmd = np.array(data.qpos[:7], dtype=float)
        self.grip_cmd = GRIPPER_MAX_M
        self.grip_ctrl = GRIPPER_CTRL_MAX

    def tcp_pos(self):
        return np.array(self.ep.world.data.site_xpos[self.tcp_site], dtype=float)

    def tcp_rot(self):
        return np.array(self.ep.world.data.site_xmat[self.tcp_site], dtype=float).reshape(3, 3)

    def solve_and_step(self, position=None, rotation=None):
        """One 10 ms control step: optionally solve IK toward a pose, then apply controls and step physics.

        The IK configuration is chained from the previous commanded configuration, so the physical
        position servo follows a smooth joint trajectory instead of chasing amplified tracking errors.
        """
        if position is not None:
            pose = np.asarray(position, dtype=float)
            rot = DOWN_ROT if rotation is None else np.asarray(rotation, dtype=float)
            self.config.update(q=self.q_ik.copy())
            target = mink.SE3.from_rotation_and_translation(
                mink.SO3.from_matrix(rot), pose
            )
            self.frame_task.set_target(target)
            velocity = mink.solve_ik(
                self.config,
                [self.frame_task],
                CONTROL_DT,
                "daqp",
                damping=1e-6,
                limits=self.limits,
                constraints=self.constraints,
            )
            self.config.integrate_inplace(velocity, CONTROL_DT)
            self.q_ik = np.array(self.config.data.qpos, dtype=float)
            self.q_cmd = self.q_ik[:7].copy()
        self.data.ctrl[:7] = self.q_cmd
        self.data.ctrl[7] = self.grip_ctrl
        self.ep.world.step(SUBSTEPS, collect=True)
        self.ep.after_physics(CONTROL_DT)

    def set_grip_target(self, opening):
        opening = float(opening)
        if not math.isfinite(opening) or opening < -1e-9 or opening > GRIPPER_MAX_M + 1e-9:
            raise ValueError(f"gripper opening {opening} is outside 0..{GRIPPER_MAX_M} m")
        opening = min(max(opening, 0.0), GRIPPER_MAX_M)
        self.grip_cmd = opening
        self.grip_ctrl = opening / GRIPPER_MAX_M * GRIPPER_CTRL_MAX


# ----------------------------- shared skills -----------------------------

def move_to(ep, position, orientation=None, speed=0.15, accel=1.0, tol=0.004, timeout=25.0):
    """Move the TCP along a straight line with a bounded speed and acceleration profile.

    Returns True when the TCP reaches the target within the tolerance, otherwise False on timeout or
    when the round ends. Raises ValueError for non-finite or out-of-workspace targets.
    """
    arm = ep.arm
    p1 = check_workspace(position)
    r1 = DOWN_ROT if orientation is None else np.asarray(orientation, dtype=float)
    if r1.shape != (3, 3) or not np.all(np.isfinite(r1)):
        raise ValueError("orientation must be a finite 3x3 matrix")
    if not math.isfinite(speed) or speed <= 0 or not math.isfinite(accel) or accel <= 0:
        raise ValueError("speed and accel must be finite and positive")
    speed = min(float(speed), CART_SPEED_MAX)
    accel = min(float(accel), CART_ACCEL_MAX)

    ep.action = "move_to"
    p0 = arm.tcp_pos().copy()
    r0 = arm.tcp_rot().copy()
    total = float(np.linalg.norm(p1 - p0))
    delta_rot = _rotation_between(r0, r1)
    delta_angle = float(np.linalg.norm(delta_rot))
    cmd = p0.copy()
    v = 0.0
    elapsed = 0.0
    orient_time = max(0.35, min(2.0, max(total / max(speed, 1e-6), delta_angle / 1.5)))
    reached = False

    while elapsed < timeout:
        remaining = float(np.linalg.norm(p1 - cmd))
        if remaining > 1e-9:
            v_des = min(speed, math.sqrt(2.0 * accel * remaining))
            v = min(v_des, v + accel * CONTROL_DT)
            step = min(remaining, v * CONTROL_DT)
            cmd = cmd + (p1 - cmd) / remaining * step
        else:
            v = 0.0
        if total > 1e-3:
            f = min(1.0, max(0.0, 1.0 - float(np.linalg.norm(p1 - cmd)) / total))
        else:
            f = min(1.0, elapsed / orient_time)
        r_cmd = Rotation.from_rotvec(delta_rot * f).as_matrix() @ r0
        arm.solve_and_step(cmd, r_cmd)
        elapsed += CONTROL_DT
        actual = arm.tcp_pos()
        if (remaining <= 1e-9
                and float(np.linalg.norm(actual - p1)) <= tol
                and float(np.linalg.norm(_rotation_between(arm.tcp_rot(), r1))) <= 0.06):
            reached = True
            break
        if ep.game.over:
            break

    # hold the final command pose for one settling step
    arm.solve_and_step(cmd, r1)
    return reached


def set_gripper(ep, opening, seconds=0.4):
    """Ramp the gripper command to an opening in 0..0.04 m over `seconds`."""
    arm = ep.arm
    target = float(opening)
    if not math.isfinite(target) or target < -1e-9 or target > GRIPPER_MAX_M + 1e-9:
        raise ValueError(f"gripper opening {target} is outside 0..{GRIPPER_MAX_M} m")
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("seconds must be finite and non-negative")
    ep.action = "set_gripper"
    start = arm.grip_cmd
    steps = max(1, int(round(float(seconds) / CONTROL_DT)))
    for k in range(steps):
        frac = (k + 1) / steps
        arm.set_grip_target(start + (target - start) * frac)
        arm.solve_and_step()
        if ep.game.over:
            break
    arm.set_grip_target(target)


def hold(ep, seconds):
    """Hold the current joint targets and gripper command for `seconds` of simulated time."""
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("seconds must be finite and non-negative")
    ep.action = "hold"
    steps = max(0, int(round(float(seconds) / CONTROL_DT)))
    arm = ep.arm
    for _ in range(steps):
        if ep.game.over:
            break
        arm.solve_and_step()


def settle(ep, seconds=0.4):
    """Let contacts and vibrations settle with no new motion."""
    hold(ep, seconds)


def sweep_stroke(ep, y, x_start, x_end, z_sweep, speed=0.10, accel=0.6, above=0.10):
    """One brush stroke: descend behind the sample, push it along +x to the recovery gate, lift away."""
    ep.action = "sweep_stroke"
    speed = min(float(speed), SWEEP_SPEED_MAX)
    move_to(ep, (x_start, y, z_sweep + above), speed=0.18, accel=1.0, timeout=15.0)
    move_to(ep, (x_start, y, z_sweep), speed=0.08, accel=0.8, timeout=10.0)
    move_to(ep, (x_end, y, z_sweep), speed=speed, accel=accel, tol=0.004, timeout=15.0)
    hold(ep, 0.12)
    move_to(ep, (x_end, y, z_sweep + above), speed=0.10, accel=0.8, timeout=10.0)


def press_latch(ep, latch_xyz=(0.54, 0.28, 0.80)):
    """Press the canister latch along +x, hold it through its stroke, and back off."""
    ep.action = "press_latch"
    lx, ly, lz = (float(v) for v in latch_xyz)
    move_to(ep, (lx - 0.075, ly, lz + 0.14), speed=0.20, accel=1.0, timeout=12.0)
    move_to(ep, (lx - 0.075, ly, lz), speed=0.10, accel=0.8, timeout=8.0)
    move_to(ep, (lx - 0.0075, ly, lz), speed=0.06, accel=0.4, timeout=8.0)
    hold(ep, 0.35)
    move_to(ep, (lx - 0.060, ly, lz), speed=0.08, accel=0.6, timeout=6.0)
