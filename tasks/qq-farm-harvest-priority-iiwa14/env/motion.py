"""Joint references from damped Cartesian IK. Actual motion comes from bounded actuators."""

import mujoco as mj
import numpy as np

from env.layout import OFFSET, X, Z


def solve(m, y, height):
    d = mj.MjData(m)
    d.qpos[1:8] = [0, 0.44, 0, -1.7, 0, 1.0, -2.356]
    target = np.array([X, y, Z + height])
    jac = np.zeros((6, m.nv))
    for _ in range(45):
        mj.mj_forward(m, d)
        site = d.site("tcp")
        axes = site.xmat.reshape(3, 3).T
        error = np.r_[
            target - site.xpos, 0.5 * np.cross(axes, np.diag([1, -1, -1])).sum(axis=0)
        ]
        if np.linalg.norm(error) < 1e-6:
            q = d.qpos[1:8].copy()
            bounds = m.jnt_range[1:8]
            if np.any(q < bounds[:, 0]) or np.any(q > bounds[:, 1]):
                raise ValueError(q)
            return q
        mj.mj_jacSite(m, d, jac[:3], jac[3:], site.id)
        j = jac[:, 1:8]
        d.qpos[1:8] += j.T @ np.linalg.solve(j @ j.T + 0.001 * np.eye(6), error)
    raise RuntimeError("unreachable docking posture")


def poses(m):
    return {
        name: solve(m, y, z)
        for name, y, z in [
            ("beside", -OFFSET + 0.115, 0.258),
            ("open", -OFFSET - 0.052, 0.258),
            ("clear_key", -OFFSET, 0.292),
            ("key", -OFFSET, 0.213),
            ("ready", -OFFSET, 0.253),
            ("pick", -OFFSET, 0.114),
            ("over", OFFSET, 0.253),
            ("drop", OFFSET, 0.029),
        ]
    }


def segment(start, stop, seconds):
    steps = round(seconds * 100)
    for k in range(1, steps + 1):
        u = k / steps
        yield start + (stop - start) * (u * u * (3 - 2 * u))
