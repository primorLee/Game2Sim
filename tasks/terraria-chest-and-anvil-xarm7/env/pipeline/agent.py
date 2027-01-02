"""The public interface. Scripted reference policies use a separate state channel."""

import math

import numpy as np


class Player:
    """Control the robot in model units. No simulation handle is part of the API."""

    __slots__ = ("__sim", "actuators", "instruction", "limits", "views", "model")

    def __init__(self, sim):
        self.__sim = sim
        self.model = sim.key
        self.instruction = sim.instruction
        self.actuators = tuple(sim.m.actuator(i).name for i in range(sim.m.nu))
        self.limits = sim.m.actuator_ctrlrange.copy()
        self.views = tuple(sim.views)

    def sensors(self, rgb=False, view="wrist"):
        """Return proprioception and visible counters. Request one RGB view at a time."""
        return self.__sim.sensors(rgb, view)

    def step(self, action):
        """One 10 ms interval, five 2 ms physics steps."""
        values = np.asarray(action, dtype=float)
        if values.shape != (len(self.actuators),) or not np.isfinite(values).all():
            raise ValueError("Supply one finite target per actuator")
        self.__sim.step(np.clip(values, *self.__sim.m.actuator_ctrlrange.T))

    def hold(self, seconds):
        """Brake any wheels, keep the current arm command and let time pass."""
        if not math.isfinite(seconds) or not 0.01 <= seconds <= 1200:
            raise ValueError("Supply a time between 0.01 and 1200 s")
        cmd = self.__sim.d.ctrl.copy()
        if self.model == "stretch":
            cmd[:2] = 0
        for _ in range(round(seconds * 100)):
            self.__sim.step(cmd, "Hold")

    def ramp(self, seconds, action):
        """Interpolate to joint targets or wheel speeds without using object state."""
        if not math.isfinite(seconds) or not 0.01 <= seconds <= 60:
            raise ValueError("Supply a time between 0.01 and 60 s")
        a = self.__sim.d.ctrl.copy()
        b = np.asarray(action, dtype=float)
        if a.shape != b.shape or not np.isfinite(b).all():
            raise ValueError("Supply one finite target per actuator")
        bounds = self.__sim.m.actuator_ctrlrange
        if ((b < bounds[:, 0]) | (b > bounds[:, 1])).any():
            raise ValueError("Target outside actuator range")
        count = round(seconds * 100)
        for i in range(1, count + 1):
            u = i / count
            self.step(a + (b - a) * (u * u * (3 - 2 * u)))
