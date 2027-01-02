"""Solve Jacobian IK paths in scratch data, then use actuator control."""

import numpy as np
import mujoco as mj
from env.scene import compile_model
from env.hardware import IK_SEED


class IK:
    def __init__(self, m):
        self.m = m
        self.n = len(IK_SEED)
        self.d = mj.MjData(m)
        self.q = self.d.qpos[2 : self.n + 2]
        self.q[:] = IK_SEED
        self.top = np.array([0.5545, 0, 0.9315 + 0.103])
        self.quat = np.array([0.0, 1, 0, 0])
        self.hand = m.body("hand").id
        self.home = self.solve(self.top)

    def solve(self, pos):
        d, m, h = self.d, self.m, self.hand
        jac = np.empty((6, m.nv))
        err = np.empty(6)
        for step in range(100):
            mj.mj_kinematics(m, d)
            err[:3] = pos - d.xpos[h]
            mj.mju_subQuat(err[3:], self.quat, d.xquat[h])
            err[3:] = d.xmat[h].reshape(3, 3) @ err[3:]
            if np.linalg.norm(err) < 1e-8:
                j = slice(2, 2 + self.n)
                lo, hi = m.jnt_range[j].T
                if ((self.q < lo) | (self.q > hi))[m.jnt_limited[j].astype(bool)].any():
                    raise ValueError(("limits", self.q, lo, hi))
                return self.q.copy()
            mj.mj_comPos(m, d)
            mj.mj_jacBody(m, d, jac[:3], jac[3:], h)
            J = jac[:, 2 : self.n + 2]
            dq = J.T @ np.linalg.solve(J @ J.T + 1e-6 * np.eye(6), err)
            self.q[:] += dq / max(1.0, np.linalg.norm(dq) / 0.28)
        raise ValueError(("ik", self.q, err))


def stroke(ik, height, steps):
    ik.q[:] = ik.home
    return np.array(
        [
            ik.solve(ik.top - [0, 0, (0.130 - height) * t * t * (3 - 2 * t)])
            for t in np.linspace(0, 1, steps + 1)
        ]
    )


def lever_path(ik):
    """Retract before descending, then push the bar forward at constant height."""

    def ease(u):
        u = min(1, max(0, u))
        return u * u * (3 - 2 * u)

    ik.q[:] = ik.home
    down = [
        ik.solve(ik.top - [0.084 * ease(t / 0.80), 0, 0.130 * ease((t - 0.18) / 0.82)])
        for t in np.linspace(0, 1, 45)
    ]
    forward = [
        ik.solve(ik.top + [0.087 * ease(t) - 0.084, 0, -0.130])
        for t in np.linspace(0, 1, 39)
    ]
    return np.array(down), np.array(forward)


def build(spec):
    m = compile_model(spec)
    d = mj.MjData(m)
    ik = IK(m)
    d.qpos[: ik.n + 4] = [0, spec["pickups"][0], *ik.home, 0.04, 0.04]
    for axis, x in zip("xy", spec["patrol"]):
        d.joint("guard_" + axis).qpos[0] = x
    assert d.joint("hatch").qpos[0] == 0 and d.joint("plunger").qpos[0] == 0
    assert [m.joint(m.actuator_trnid[i, 0]).name for i in (-3, -2, -1)] == [
        "hatch",
        "guard_x",
        "guard_y",
    ]
    d.ctrl[:] = [*ik.home, 255.0, 0, spec["pickups"][0], 0.0, 0.0, 0.0]
    mj.mj_forward(m, d)
    return m, d, ik
