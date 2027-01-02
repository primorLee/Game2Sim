"""Bounded arm, gripper and carrier servos driven only through ctrl."""

import mujoco as mj
import numpy as np

from .arm import Planner


class Controller:
    def __init__(self, m, name, mobile):
        self.m = m
        self.d = mj.MjData(m)
        self.plan = Planner(m, name, mobile)
        self.mobile = mobile
        self.n = m.joint("grip1").id + 1
        self.xyz = np.array([0.48, 0, 0.153])
        self.base = 0
        self.d.qpos[self.plan.s] = self.plan.solve(self.xyz)
        self.d.qpos[self.n - 2 : self.n] = 0.032
        self.d.ctrl[: self.n] = self.d.qpos[: self.n]
        mj.mj_forward(m, self.d)

    def interpolate(self, target, seconds):
        d = self.d
        start = d.ctrl.copy()
        n = max(1, round(seconds / 0.01))
        for k in range(1, n + 1):
            d.ctrl[: self.n] = start[: self.n] + (
                target[: self.n] - start[: self.n]
            ) * (k / n)
            mj.mj_step(self.m, d, nstep=4)
            yield

    def wait(self, s):
        for _ in range(round(s * 100)):
            mj.mj_step(self.m, self.d, nstep=4)
            yield

    def grip(self, gap):
        if not 0.001 <= gap <= 0.04:
            raise ValueError("half gap")
        goal = self.d.ctrl.copy()
        goal[self.n - 2 : self.n] = gap
        yield from self.interpolate(goal, 0.18)
        yield from self.wait(0.11)

    def drive(self, y):
        if not self.mobile or not -0.2 <= y <= 0.78:
            raise ValueError("track")
        goal = self.d.ctrl.copy()
        delta = y - self.base
        t = abs(delta) / 0.28 + 0.38
        for i in range(1, round(t * 20) + 1):
            u = i / round(t * 20)
            goal[0] = self.base + delta * u * u * (3 - 2 * u)
            yield from self.interpolate(goal, 0.05)
        self.base = y
        yield from self.wait(0.56)

    def move(self, x, y, z, speed=0.31):
        if not 0.01 <= speed <= 0.36:
            raise ValueError("speed")
        end = np.array([x, y, z])
        if np.max(np.abs(end)) > 1:
            raise ValueError("outside work cell")
        start = self.xyz.copy()
        delta = end - start
        dist = np.linalg.norm(delta)
        n = max(2, int(np.ceil(dist / 0.024)))
        goal = self.d.ctrl.copy()
        for k in range(1, n + 1):
            u = k / n
            p = start + delta * u
            arm = self.plan.s
            goal[arm] = self.plan.solve(p)
            dt = max(
                dist / (speed * n), np.abs(self.d.ctrl[arm] - goal[arm]).max() / 1.4
            )
            yield from self.interpolate(goal, dt * (1.4 if k in (1, n) else 1))
            self.xyz = p
        yield from self.wait(0.16)
