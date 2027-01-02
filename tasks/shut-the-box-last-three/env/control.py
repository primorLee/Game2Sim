"""IK on a scratch state. Only bounded actuator inputs reach the simulated robot."""

from functools import lru_cache

import mujoco as mj
import numpy as np

from env.layout import KEY, lane
from env.robot import DEX, DOF, OFFSET, PALM, POSTURE, ROBOT

HOME = {
    "panda": [0, -0.3, 0, -2, 0, 1.7, -0.7854],
    "ur5e": [-0.35, -1.4, 1.8, -1.97, -1.57, 0],
    "iiwa": [0, 0.55, 0, -1.48, 0, 1.1, -0.785],
}[ROBOT]
ROT = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, -1.0]])
HIGH = 0.159
PARK = (0.426, -0.294, HIGH)


@lru_cache(maxsize=256)
def ik(m, xyz):
    d = mj.MjData(m)
    q = d.qpos[:DOF]
    q[:] = HOME
    jac = np.zeros((6, m.nv))
    target = np.array(xyz) + [0, 0, OFFSET]
    h = d.body(PALM)
    for _ in range(90):
        mj.mj_kinematics(m, d)
        mj.mj_comPos(m, d)
        quat = np.zeros(4)
        mj.mju_mat2Quat(quat, (ROT @ h.xmat.reshape(3, 3).T).ravel())
        vel = np.zeros(3)
        mj.mju_quat2Vel(vel, quat, 1.0)
        err = np.r_[target - h.xpos, vel]
        if np.linalg.norm(err) < 1e-6:
            return q.copy()
        mj.mj_jacBody(m, d, jac[:3], jac[3:], h.id)
        j = jac[:, :DOF]
        q += np.clip(
            j.T @ np.linalg.solve(j @ j.T + 1e-5 * np.eye(6), err), -0.24, 0.24
        )
        np.clip(q, m.jnt_range[:DOF, 0] + 0.01, m.jnt_range[:DOF, 1] - 0.01, out=q)
    raise ValueError((xyz, q, err))


def control(m, d, q, dq):
    k = m.actuator_gainprm[:DOF, 0]
    kd = -m.actuator_biasprm[:DOF, 2]
    d.ctrl[:DOF] = q + (d.qfrc_bias[:DOF] + kd * dq) / k
    d.ctrl[DOF:] = POSTURE if DEX else 12.75
    np.clip(d.ctrl, m.actuator_ctrlrange[:, 0], m.actuator_ctrlrange[:, 1], out=d.ctrl)


class Motor:
    def __init__(self, m, d, advance, order):
        self.m, self.d, self.advance, self.order = m, d, advance, order
        self.q = ik(m, PARK)

    def move(self, label, xyz, secs, settle=0.08):
        dest = ik(self.m, tuple(xyz))
        delta = dest - self.q
        steps = int(
            np.ceil(max(secs, np.max(abs(delta)) * (1.51 if DEX else 1.04)) / 0.01)
        )
        for i in range(1, steps + round(settle / 0.01) + 1):
            u = min(i / steps, 1.0)
            a = u**3 * (10 + u * (-15 + 6 * u))
            dq = delta * (30 * u * u * (1 - u) ** 2 / (0.01 * steps))
            control(self.m, self.d, self.q + delta * a, dq)
            self.advance(label)
        self.q = dest

    def press(self):
        self.move("approach", (*KEY, HIGH), 0.52)
        self.move("press", (*KEY, 0.041), 0.53, 0.14)
        self.move("retract", (*KEY, HIGH), 0.46)
        self.move("survey", PARK, 0.62)

    def flip(self, n):
        y = lane(n, self.order)
        self.move("reach", (0.302, y, HIGH), 0.50)
        self.move("lower", (0.302, y, 0.078), 0.38)
        self.move("flip", (0.357, y, 0.086 if DEX else 0.072), 0.34, 0.01)
        self.move("flip", (0.443, y, 0.086 if DEX else 0.076), 0.51, 0.12)
        self.move("clear", (0.443, y, HIGH), 0.36, 0.18)

    def pull(self):
        self.move("reach bar", (0.611, 0, HIGH), 0.53)
        self.move("hook", (0.611, 0, 0.049), 0.46)
        self.move("pull", (0.543, 0, 0.049), 0.59, 0.14)
        self.move("release", (0.543, 0, HIGH), 0.47, 0.21)
        self.move("survey", PARK, 0.56)
