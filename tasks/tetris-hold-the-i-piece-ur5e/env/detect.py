"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every control step. They say that something happened. What it costs or earns is decided
in rules.py. Each one follows one object, so make one for each.
"""

import math

from env import layout as L

NEAR = 0.006                    # m: how far a cell of a piece may be from the cell of the grid that it fills
SQUARE = math.radians(6)        # and how far the piece may be turned from it
FLAT = 0.005                    # m: how far its height may be from lying flat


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


def cells_of(name, pos, yaw):
    """The cells of the well that a piece fills as it lies now, or None if it does not lie flat and square in the grid."""
    if abs(pos[2] - (L.WELL_Z + L.THICK / 2)) > FLAT:
        return None
    if abs(yaw - round(yaw / (math.pi / 2)) * (math.pi / 2)) > SQUARE:
        return None
    out = []
    for dx, dy in L.offsets(name):
        x = pos[0] + dx * math.cos(yaw) - dy * math.sin(yaw)
        y = pos[1] + dx * math.sin(yaw) + dy * math.cos(yaw)
        c, r = (x - L.WELL_X0) / L.CELL - 0.5, (y - L.WELL_Y0) / L.CELL - 0.5
        if max(abs(c - round(c)), abs(r - round(r))) * L.CELL > NEAR:
            return None
        out.append((int(round(c)), int(round(r))))
    return sorted(out)


def on_hold(pos):
    """The middle of the piece over the hold plate, and the piece flat on it."""
    return (abs(pos[0] - L.HOLD[0]) <= 0.04 and abs(pos[1] - L.HOLD[1]) <= 0.04
            and abs(pos[2] - (L.WELL_Z + L.THICK / 2)) <= FLAT)


def on_floor(pos):
    return pos[2] < L.COUNTER_Z / 2


def pressed(depth):
    """The button counts as pressed once its cap is in by 70 % of its travel."""
    return depth >= 0.7 * L.BUTTON[2]
