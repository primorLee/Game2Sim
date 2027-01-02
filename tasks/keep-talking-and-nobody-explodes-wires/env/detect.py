"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every control step. They say that something happened. What it costs or earns is decided in
rules.py. Each one follows one object, so make one for each.
"""

import math

from env import layout as L


class Held:
    """A condition begins to count once it has been true for `start_s`, and stops once it has been false for `end_s`."""

    def __init__(self, start_s=0.0, end_s=0.0):
        self.start_s, self.end_s = start_s, end_s
        self.on, self._since = False, 0.0

    def step(self, dt, true):
        """Returns "began" or "ended" once, when it happens, and otherwise None."""
        if bool(true) == self.on:
            self._since = 0.0
            return None
        self._since += dt
        if self._since + 1e-9 < (self.start_s if true else self.end_s):
            return None
        self.on, self._since = bool(true), 0.0
        return "began" if self.on else "ended"


def pulled(lift):
    """A lead counts as cut once both of its plugs have left their sockets: lifted by L.PULLED or more."""
    return lift >= L.PULLED


def reads_serial(base, looking):
    """The serial plate is read when the robot stands in front of it, at the rear side, facing it, and looks.

    Its head camera then has the plate 0.9 m away, near the middle of the picture (see env/world.py).
    """
    x, y, yaw = base
    sx, sy, _ = L.SERIAL_STAND
    facing = abs(((yaw - L.SERIAL_STAND[2]) + math.pi) % (2 * math.pi) - math.pi) < 0.1
    return looking and math.hypot(x - sx, y - sy) < 0.05 and facing
