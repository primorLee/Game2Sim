"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every control step. They say that something happened. What it costs or earns is decided
in rules.py. Each one follows one object, so make one for each.
"""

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


def in_well(pos):
    """The receptacle whose intake well holds this point below its rim, or None."""
    if pos[2] > L.COUNTER_Z:
        return None
    for rec in L.RECEPTACLES:
        x0, x1, y0, y1 = L.well_rect(rec)
        if x0 <= pos[0] <= x1 and y0 <= pos[1] <= y1:
            return rec
    return None


def surface_under(pos):
    """The height of what a part would rest on here: the floor of a well, or the top of the table and machines."""
    for rec in L.RECEPTACLES:
        x0, x1, y0, y1 = L.well_rect(rec)
        if x0 <= pos[0] <= x1 and y0 <= pos[1] <= y1:
            return L.WELL_FLOOR
    return L.COUNTER_Z


def on_table(pos, name, tolerance=0.006):
    x0, x1, y0, y1 = L.TABLE
    return x0 <= pos[0] <= x1 and y0 <= pos[1] <= y1 and abs(pos[2] - L.half_height(name) - L.COUNTER_Z) <= tolerance


def on_floor(pos, name):
    return pos[2] < L.COUNTER_Z / 2
