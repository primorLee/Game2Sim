"""Six-axis foot IK with joint torques, alternating support and assisted balance."""

import mujoco as mj
import numpy as np

from env.porter import MODEL, SIDES


class Steps:
    def __init__(self, walker):
        self.w = walker
        m = walker.m
        self.ik = mj.MjData(m)
        self.feet = [m.geom(s + "_sole").id for s in SIDES]
        self.jac = np.zeros((6, m.nv))
        self.phase = 0.0
        self.lean = 0.0
        self.limit = 180 if MODEL == "gr1" else 135
        self.width = 0.1185 if MODEL == "g1" else 0.105
        self.q = self.ik.qpos[35:47]
        self.q[:] = (
            [-0.5, 0, 0, 1, -0.5, 0] if MODEL == "g1" else [0, 0, -0.6, 1.2, -0.6, 0]
        ) * 2
        self.goal = np.array([[0, self.width, 0.011], [0, -self.width, 0.011]])
        self.solve(15)
        walker.d.qpos[35:47] = self.q
        self.idle = True

    def solve(self, n):
        m, d = self.w.m, self.ik
        for _ in range(n):
            mj.mj_kinematics(m, d)
            mj.mj_comPos(m, d)
            for i, f in enumerate(self.feet):
                mj.mj_jacGeom(m, d, self.jac[:3], self.jac[3:], f)
                mat = d.geom_xmat[f].reshape(3, 3)
                r = (mat.T - mat) * 0.5
                diff = np.array(
                    [*(self.goal[i] - d.geom_xpos[f]), r[2, 1], r[0, 2], r[1, 0]]
                )
                j = 6 * i
                self.q[j : j + 6] += np.linalg.solve(self.jac[:, 34 + j : 40 + j], diff)
            np.clip(self.q, *m.jnt_range[29:41].T, out=self.q)

    def plan(self, speed):
        vx, vy, yaw = speed
        self.lean += 0.09 * (min(0.053, 0.061 * vx) - self.lean)
        amp = min(1.0, (abs(vx) + abs(vy) + abs(yaw)) * 4)
        if self.idle and not amp:
            return
        self.idle = not amp
        period = 0.46
        stance = 0.56
        self.phase = (self.phase + 0.02 / period) % 1 if amp else 0
        for i, y in enumerate([self.width, -self.width]):
            p = (self.phase + i * 0.5) % 1
            u = max(0, (p - stance) / (1 - stance))
            stride = period * (
                stance / 2 - p if not u else stance * (u * u * (3 - 2 * u) - 0.5)
            )
            self.goal[i] = [
                (vx - y * yaw) * stride,
                y + vy * stride,
                0.011 + 0.086 * amp * (4 * u * (1 - u)) ** 2,
            ]
        self.solve(2)

    def act(self):
        d = self.w.d
        d.ctrl[28:40] = (
            d.qfrc_bias[34:46] + 3200 * (self.q - d.qpos[35:47]) - 42 * d.qvel[34:46]
        )
        # Ideal bounded torso assist. Never apply linear force to the floating base.
        moment = -34000 * d.qpos[4:7] - 450 * d.qvel[3:6]
        moment[1] += 17000 * self.lean
        d.qfrc_applied[3:6] = np.clip(moment, -self.limit, self.limit)
