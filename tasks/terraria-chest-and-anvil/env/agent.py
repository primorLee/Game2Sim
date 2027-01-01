"""The public policy interface. The three reference scripts have a privileged path."""

import math

import numpy as np


class Player:
    """A small action and observation API for policies, not a sandbox for untrusted code."""

    __slots__ = ("__robot", "actuators", "instruction", "limits")

    def __init__(self, robot, instruction):
        self.__robot = robot
        self.instruction = instruction
        self.actuators = tuple(robot.m.actuator(i).name for i in range(robot.m.nu))
        self.limits = robot.m.actuator_ctrlrange.copy()

    def sensors(self, rgb=False):
        """At most one image, own proprioception, the visible clock and score."""
        return self.__robot.sensors(rgb=rgb)

    def step(self, action):
        """One 10 ms control interval. Velocities and joint targets use model units."""
        values = np.asarray(action, dtype=float)
        if values.shape != (len(self.actuators),) or not np.isfinite(values).all():
            raise ValueError("Supply one finite target per actuator")
        self.__robot.step(np.clip(values, *self.__robot.m.actuator_ctrlrange.T))

    def hold(self, seconds):
        """Brake the wheels, keep the last arm command, and let time pass."""
        if not math.isfinite(seconds) or not 0.01 <= seconds <= 360:
            raise ValueError("Choose a duration between 0.01 and 360 s")
        cmd = self.__robot.d.ctrl.copy()
        cmd[:2] = 0
        for _ in range(round(seconds * 100)):
            self.__robot.step(cmd)

    def move(
        self, seconds, *, x=None, y=None, height=None, grip=None, pan=None, tilt=None
    ):
        """A timed attempt. No object tracking, contact signal or success flag."""
        targets = [seconds, x, y, height, grip, pan, tilt]
        if (
            any(v is not None and not math.isfinite(v) for v in targets)
            or not 0.01 <= seconds <= 360
        ):
            raise ValueError(
                "Choose finite targets and a duration between 0.01 and 360 s"
            )
        # Bound all joint targets, including interpolated ones, for the policy API.
        cmd = [height, None if y is None else -y - 0.121, grip, pan, tilt]
        for i, value in zip((2, 3, 7, 8, 9), cmd):
            lower, upper = self.__robot.m.actuator_ctrlrange[i]
            if value is not None and not lower <= value <= upper:
                raise ValueError(f"{self.actuators[i]} target outside actuator limits")
        self.__robot.move(
            "policy", seconds, x=x, y=y, height=height, grip=grip, pan=pan, tilt=tilt
        )
