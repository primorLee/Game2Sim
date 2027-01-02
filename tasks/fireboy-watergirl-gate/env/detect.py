"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every step of physics. They say that something happened. What it costs or earns is
decided in rules.py. All of them follow one object, so make one for each. Held and inside() come from the Game2Sim Skill.
"""

import math


class Held:
    """A condition begins to count once it has been true for `start_s`, and stops once it has been false for `end_s`.

    Placed      inside the area, let go of, and slower than 0.05 m/s
    Picked up   off its support and in contact with the gripper
    Pressed     the button is in by most of its travel
    Noticed     seen() below, for as long as the character needs
    """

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


class Flight:
    """A throw: the object moves more than `far` m sideways while nothing touches it. A gem that is only let go falls straight down."""

    def __init__(self, far):
        self.far, self._from, self._told = far, None, False

    def step(self, x, y, touched):
        """Returns True once per flight, as soon as it is long enough."""
        if touched:
            self._from, self._told = None, False
            return False
        if self._from is None:
            self._from = (x, y)
        if self._told or math.hypot(x - self._from[0], y - self._from[1]) <= self.far:
            return False
        self._told = True
        return True


def inside(point, low, high):
    """Whether a point is inside a box given by two corners."""
    return all(a <= p <= b for p, a, b in zip(point, low, high))
