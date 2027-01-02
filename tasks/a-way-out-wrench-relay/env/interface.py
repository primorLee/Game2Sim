"""Synchronous 10 Hz visual interface. Supply one nine-vector per arm."""

import numpy as np

from env.camera import Camera
from env.trial import build


class Environment:
    def __init__(self, seed=0):
        self._robot = build(seed, record=False)
        self._camera = Camera(seed)

    def observe(self):
        r = self._robot

        def channel(i, overview, wrist):
            idx = slice(10 * i + 1, 10 * i + 10)
            return dict(
                rgb=self._camera.frame(r.d.qpos, r.game.view(), overview),
                wrist=self._camera.frame(r.d.qpos, r.game.view(), wrist),
                rail_m=float(r.d.qpos[10 * i]),
                joints=r.d.qpos[idx].copy(),
                velocity=r.d.qvel[idx].copy(),
            )

        return dict(
            sender=channel(0, "robot", "wrist"),
            receiver=channel(1, "receiver", "B_wrist"),
            goal="Pass through the vent, back through the bars, then to the clear cell.",
            seconds=r.game.seconds,
            score=r.game.score,
            display=tuple(r.game.view()),
            remaining=max(0.0, 120.0 - r.game.seconds),
            done=r.game.over,
        )

    def step(self, action):
        a = np.asarray(action, dtype=float)
        if a.shape != (2, 9) or not np.isfinite(a).all():
            raise ValueError(
                "Need two rows of seven joint angles , one aperture and a rail target in metres"
            )
        r = self._robot
        limits = r.m.jnt_range[1:8]
        goals = np.clip(a[:, :7], limits[:, 0], limits[:, 1])
        widths = np.clip(a[:, 7], 0, 0.08) * 255 / 0.08
        for _ in range(50):
            if r.game.over:
                break
            r.targets += np.clip(goals - r.targets, -0.004, 0.004)
            r.rail += np.clip(np.clip(a[:, 8], 0, 3) - r.rail, -0.001, 0.001)
            r.step(r.targets, widths, "policy")
        return self.observe()

    def close(self):
        self._camera.close()
