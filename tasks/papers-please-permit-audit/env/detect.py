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


def in_visa(x, y, turn, visa, pad):
    """Whether all four corners of a stamp that came down at x, y on the passport, turned by `turn` against it, lie within the visa page. `visa` is its middle along y and half its size along y and x."""
    reach = pad * (abs(math.cos(turn)) + abs(math.sin(turn)))
    return abs(y - visa[0]) <= visa[1] - reach and abs(x) <= visa[2] - reach
