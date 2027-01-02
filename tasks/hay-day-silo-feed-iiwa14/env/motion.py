"""Solve references on a separate scratch state. The simulator only sees controls."""

import mujoco as mj
import numpy as np

from env.rules import HZ


def solve(model, point):
    d = mj.MjData(model)
    angle = np.arctan2(point[1], point[0] + 0.16)
    d.qpos[:7] = [angle, 0.44, 0, -1.7, 0, 1.0, angle + 2.356]
    jac = np.zeros((6, model.nv))
    tcp = d.site("tcp")
    for _ in range(60):
        mj.mj_fwdPosition(model, d)
        axes = tcp.xmat.reshape(3, 3).T
        error = np.r_[
            point - tcp.xpos,
            0.5 * np.cross(axes, [[0, 1, 0], [1, 0, 0], [0, 0, -1]]).sum(axis=0),
        ]
        if np.linalg.norm(error) < 1e-6:
            q = d.qpos[:7].copy()
            bounds = model.jnt_range[:7]
            if np.any(q < bounds[:, 0]) or np.any(q > bounds[:, 1]):
                break
            return q
        mj.mj_jacSite(model, d, jac[:3], jac[3:], tcp.id)
        j = jac[:, :7]
        d.qpos[:7] += j.T @ np.linalg.solve(j @ j.T + 0.001 * np.eye(6), error)
    raise ValueError(f"unreachable {point}")


def interpolate(a, b, seconds):
    n = round(HZ * max(seconds, 1.65 * np.max(abs(b - a)) / 1.32))
    u = np.arange(1, n + 1)[:, None] / n
    return a + (b - a) * u * u * (3 - 2 * u)
