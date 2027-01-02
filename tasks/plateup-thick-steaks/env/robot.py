"""The robot: a base that pushes with limited force, and the arm of env/arm.py with its own position servos.

What a policy controls: `goal` (x, y, yaw of the base), `speed` (m/s), `target` (seven joint angles), `grip` (0 open, 255 shut). Each
tick() plays 10 ms.
"""

import math

import mujoco
import numpy as np

from env.arm import CARRY, GRIP_S, HOME, JOINTS, LEAN, OPEN, REST, SETTLE_S, motor

CONTROL_S = 0.01
FORCE = 60.0  # N, the most that the base pushes with
HOME, REST, ARM = np.array(HOME), np.array(REST), len(JOINTS)


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


def downward(yaw, lean=0.0):
    """Turns the hand so that it points down and the fingers open sideways. Lean, in degrees, tilts the fingertips forward."""
    c, s, a = math.cos(yaw), math.sin(yaw), math.radians(lean)
    side, along = np.array([-s, c, 0.0]), np.array([c * math.sin(a), s * math.sin(a), -math.cos(a)])
    return np.column_stack([side, np.cross(along, side), along])


class Robot:
    def __init__(self, model, at, after_tick, yaw=0.0):
        self.m, self.d, self.after_tick = model, mujoco.MjData(model), after_tick
        self.scratch, self.site = mujoco.MjData(model), model.site("pinch_site").id
        self.mass = model.body_subtreemass[model.body("base_link").id]
        self.q0, self.v0 = model.joint("joint_x").qposadr[0], model.joint("joint_x").dofadr[0]
        self.arm_q, self.arm_v = slice(self.q0 + 3, self.q0 + 3 + ARM), slice(self.v0 + 3, self.v0 + 3 + ARM)
        arm = [model.joint(name).id for name in JOINTS]
        self.endless = model.jnt_limited[arm] == 0
        self.bounds = np.where(~self.endless[:, None], model.jnt_range[arm] + np.array([0.005, -0.005]), [-math.inf, math.inf])
        self.gain = model.actuator_gainprm[3:3 + ARM, 0]
        self.d.qpos[self.q0:self.q0 + 3] = (*at, yaw)
        for name, wide in OPEN.items():
            self.d.qpos[model.joint(name).qposadr[0]] = wide
        self.target = HOME.copy()
        self.d.qpos[self.arm_q] = self.target
        mujoco.mj_forward(model, self.d)
        self.grip, self.goal, self.speed = 0.0, self.base().copy(), 0.6
        self._shut = 0.0  # what the gripper is told now. It follows `grip` at the speed of the real one
        self._force, self._v, self._turn = np.zeros(2), np.zeros(2), 0.0
        self.target = self.reach(self.local(*CARRY), downward(yaw, LEAN), self.target)
        self.d.qpos[self.arm_q] = self.target
        mujoco.mj_forward(model, self.d)

    def base(self):
        return self.d.qpos[self.q0:self.q0 + 3]

    def local(self, x, z, y=0.0):
        """A point in front of the base, in the coordinates of the room."""
        bx, by, yaw = self.base()
        c, s = math.cos(yaw), math.sin(yaw)
        return np.array([bx + c * x - s * y, by + s * x + c * y, z])

    def reach(self, point, turned, seed):
        """Joint angles that bring the fingertips to a point, or None when it is out of reach. The search starts at the given angles. From some of
        them it gets stuck, and then it starts again from the home pose, as many turns on as the endless joints have made."""
        home = HOME + 2 * math.pi * np.round((seed - HOME) / (2 * math.pi)) * self.endless
        found = self._search(point, turned, seed, home)
        return self._search(point, turned, home, home) if found is None else found

    def _search(self, point, turned, seed, home):
        m, d = self.m, self.scratch
        d.qpos[:] = self.d.qpos
        d.qpos[self.arm_q] = seed
        want, have, off, jac = np.empty(4), np.empty(4), np.empty(3), np.zeros((6, m.nv))
        mujoco.mju_mat2Quat(want, turned.ravel())
        for _ in range(200):
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            now = d.site_xmat[self.site]
            mujoco.mju_mat2Quat(have, now)
            mujoco.mju_subQuat(off, want, have)
            way = point - d.site_xpos[self.site]
            if np.linalg.norm(way) < 0.002 and np.linalg.norm(off) < 0.01:
                return d.qpos[self.arm_q].copy()
            mujoco.mj_jacSite(m, d, jac[:3], jac[3:], self.site)
            J, q = jac[:, self.arm_v], d.qpos[self.arm_q]
            inverse = J.T @ np.linalg.inv(J @ J.T + 0.002 * np.eye(6))
            rest = 0.3 * (home - q) * REST  # keeps the elbow in the middle plane
            step = inverse @ np.r_[way, now.reshape(3, 3) @ off] + rest - inverse @ (J @ rest)
            d.qpos[self.arm_q] = np.clip(q + np.clip(step, -0.15, 0.15), *self.bounds.T)
        return None

    def tick(self):
        """10 ms: the base goes toward its goal without jumps in speed and with limited force, the arm holds its target."""
        m, d, off = self.m, self.d, self.goal - self.base()
        far = math.hypot(*off[:2])
        want = off[:2] / max(far, 1e-9) * min(self.speed, 2.0 * far, math.sqrt(0.6 * far))
        change = want - self._v
        change *= min(1, 0.35 * CONTROL_S / max(math.hypot(*change), 1e-9))
        self._v += change
        late = self._v - d.qvel[self.v0:self.v0 + 2]
        self._force = self._force + 15.0 * late
        self._force *= min(1, FORCE / max(math.hypot(*self._force), 1e-9))
        force = 600 * late + self._force + self.mass * change / CONTROL_S
        force *= min(1, FORCE / max(math.hypot(*force), 1e-9))
        self._turn += np.clip(np.clip(4 * wrap(off[2]), -1.0, 1.0) - self._turn, -0.02, 0.02)
        d.ctrl[:2], d.ctrl[2] = force, 60 * (self._turn - d.qvel[self.v0 + 2])
        d.ctrl[3:3 + ARM] = self.target + d.qfrc_bias[self.arm_v] / self.gain
        most = 255.0 * CONTROL_S / GRIP_S if GRIP_S else 255.0
        self._shut += min(most, max(-most, self.grip - self._shut))
        d.ctrl[3 + ARM] = motor(self._shut)
        for _ in range(round(CONTROL_S / m.opt.timestep)):
            mujoco.mj_step(m, d)
        self.after_tick()

    @property
    def gripping(self):
        """The gripper has not yet been told all of `grip`."""
        return self._shut != self.grip

    def wait(self, seconds):
        for _ in range(round(seconds / CONTROL_S)):
            self.tick()

    def drive(self, x, y, yaw=None, near=0.006, limit=12.0, speed=0.6, steer=None):
        """Goes to a pose. Returns whether it arrived, and gives up after 1.5 s without progress. `steer` may move the goal on the way."""
        d = self.d
        self.speed, self.goal = speed, np.array([x, y, self.goal[2] if yaw is None else yaw])
        began = better = d.time
        best = math.inf
        while d.time - began < limit:
            if steer:
                self.goal = steer()
            off = self.goal - self.base()
            far, turn = math.hypot(*off[:2]), abs(wrap(off[2]))
            if far < near and turn < 0.01 and math.hypot(*d.qvel[self.v0:self.v0 + 2]) < 0.02:
                return True
            if far + 0.2 * turn < best - 0.0005:
                best, better = far + 0.2 * turn, d.time
            if d.time - better > 1.5:
                return False
            self.tick()
        return False

    def move_hand(self, points, turned, seconds):
        """Leads the fingertips through points in the room. Returns False, and does not move, when one is out of reach."""
        stops = [self.target.copy()]
        for point in points:
            stops.append(self.reach(point, turned, stops[-1]))
            if stops[-1] is None:
                return False
        ticks = round(seconds / CONTROL_S / len(points))
        for a, b in zip(stops, stops[1:]):
            for i in range(1, ticks + 1):
                self.target = a + (b - a) * i / ticks
                self.tick()
        self.wait(SETTLE_S)
        return True
