"""RGB and proprioception at 10 Hz. A runner can pass observe() to an external policy."""

import numpy as np

from env.camera import Camera
from env.trial import build


class Environment:
    def __init__(self, seed=0):
        self._robot = build(seed, record=False)
        self._camera = Camera(seed)

    def observe(self):
        arm = self._robot
        return dict(
            rgb=self._camera.frame(arm.d.qpos, arm.game.view()),
            wrist=self._camera.frame(arm.d.qpos, arm.game.view(), "wrist"),
            joints=arm.d.qpos[:9].copy(),
            velocity=arm.d.qvel[:9].copy(),
            seconds=arm.game.seconds,
            score=arm.game.score,
            goal="Isolate the extra load and keep five lamps on for five seconds after sunset.",
            display=tuple(arm.game.view()),
            remaining=max(0.0, 180.0 - arm.game.seconds),
            done=arm.game.over,
        )

    def step(self, action):
        """Seven targets (radians) and one aperture (metres), in this order."""
        a = np.asarray(action, dtype=float)
        if a.shape != (8,) or not np.isfinite(a).all():
            raise ValueError("Need eight finite action components")
        arm = self._robot
        limits = arm.m.jnt_range[:7]
        target = np.clip(a[:7], limits[:, 0], limits[:, 1])
        for _ in range(50):
            if arm.game.over:
                break
            arm.target += np.clip(target - arm.target, -0.004, 0.004)
            arm.step(arm.target, np.clip(a[7], 0.0, 0.08) * 255 / 0.08, "policy")
        return self.observe()

    def close(self):
        self._camera.close()
