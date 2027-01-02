"""From motion to events. Needs no simulator, so it can be tested on its own. Held comes from the Game2Sim Skill."""

import math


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


def quarter(angle, most):
    """The number of quarter turns nearest to an angle, or None if it is off by more than `most`."""
    turn = round(angle / (math.pi / 2))
    return turn % 4 if abs(angle - turn * math.pi / 2) <= most else None


def off_track(height, tilt, wanted, drop=0.003, lean=math.radians(12)):
    """Whether a car has come off: its middle has sunk below where the track holds it, or it leans."""
    return height < wanted - drop or height > wanted + 2 * drop or tilt > lean
