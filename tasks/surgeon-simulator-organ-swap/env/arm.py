"""Closed-loop Cartesian controller for the simulated Franka Panda.

Mink solves the inverse kinematics for each 100 Hz control tick. The resulting
joint positions are sent to the same force-limited position servos as any
other policy; no object is moved except by contact. Mink is an optional
runtime dependency used only by trial execution, not by the rule tests.
"""
import math
import numpy as np

from env.world import ARM_HOME, ENV, GRIP_OPEN, ROBOT_XML

# The gripper points forward and down into the bench, its jaws open left/right.
_PITCH = math.radians(15.0)
_Z = np.array([0.0, math.cos(_PITCH), -math.sin(_PITCH)])
_Y = np.array([1.0, 0.0, 0.0])
_X = np.cross(_Y, _Z)
ORIENTATION = np.column_stack([_X, _Y, _Z])
OPEN = GRIP_OPEN
CLOSED = 0.021


def smooth(s):
    s = min(1.0, max(0.0, float(s)))
    return s * s * (3.0 - 2.0 * s)


class Arm:
    def __init__(self, world, gain=0.45):
        import mink
        self.mink = mink
        self.world = world
        mujoco = __import__("mujoco")
        text = ROBOT_XML.read_text(encoding="utf-8").replace('meshdir="assets"', 'meshdir="%s"' % (ENV / "assets").as_posix())
        self.model = mujoco.MjModel.from_xml_string(text)
        self.cfg = mink.Configuration(self.model)
        self.cfg.update(np.asarray(world.arm_qpos(), dtype=float))
        self.frame = mink.FrameTask("pinch", "site", position_cost=1.0, orientation_cost=0.30, gain=gain)
        self.posture = mink.PostureTask(self.model, cost=3e-3)
        self.home = np.array([*ARM_HOME, OPEN, OPEN], dtype=float)
        self.posture.set_target(self.home)
        self.limits = [mink.ConfigurationLimit(self.model)]
        self.rotation = ORIENTATION.copy()
        self.last_pos = world.pinch().copy()
        self.last_grip = OPEN

    def _tick(self, pos, grip, orientation=None):
        mink = self.mink
        R = self.rotation if orientation is None else orientation
        self.frame.set_target(mink.SE3.from_rotation_and_translation(mink.SO3.from_matrix(R), np.asarray(pos, dtype=float)))
        self.posture.set_target(self.home)
        self.cfg.update(np.asarray(self.world.arm_qpos(), dtype=float))
        velocity = mink.solve_ik(self.cfg, [self.frame, self.posture], dt=0.01, solver="daqp", limits=self.limits)
        self.cfg.integrate_inplace(velocity, 0.01)
        d = self.world.data
        d.ctrl[:7] = np.clip(self.cfg.q[:7], self.world.model.actuator_ctrlrange[:7, 0], self.world.model.actuator_ctrlrange[:7, 1])
        self.last_grip = float(grip)
        d.ctrl[7] = self.last_grip
        self.last_pos = np.asarray(pos, dtype=float).copy()
        yield

    def hold(self, seconds, grip=None):
        grip = self.last_grip if grip is None else grip
        for _ in range(max(1, round(seconds * 100))):
            yield from self._tick(self.last_pos, grip)

    def move_to(self, pos, seconds, grip=None):
        grip = self.last_grip if grip is None else grip
        start = self.world.pinch().copy()
        end = np.asarray(pos, dtype=float)
        n = max(1, round(seconds * 100))
        for k in range(1, n + 1):
            yield from self._tick(start + (end - start) * smooth(k / n), grip)

    def set_gripper(self, target, seconds):
        start = self.last_grip
        n = max(1, round(seconds * 100))
        for k in range(1, n + 1):
            yield from self._tick(self.last_pos, start + (target - start) * smooth(k / n))

    def settle(self, pos=None, seconds=0.15, grip=None):
        """Hold a target long enough for servos and a released object to settle."""
        grip = self.last_grip if grip is None else grip
        pos = self.last_pos if pos is None else np.asarray(pos, dtype=float)
        for _ in range(max(1, round(seconds * 100))):
            yield from self._tick(pos, grip)
