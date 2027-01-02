"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every control step. They say that something happened. What it costs or earns is decided
in rules.py. Each one follows one object, so make one for each.
"""

from env import layout as L


class Held:
    """A condition begins to count once it has been true for `start_s`, and stops once it has been false for `end_s`."""

    def __init__(self, start_s=0.0, end_s=0.0, on=False):
        self.start_s, self.end_s = start_s, end_s
        self.on, self._since = on, 0.0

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


def resting_on(foot_z, top_z, tolerance=0.006):
    """Whether the foot of a pot is at the height of a surface at top_z."""
    return abs(foot_z - top_z) <= tolerance


def cell_of(foot, up):
    """The lane whose planting spot holds this pot: upright, standing on the soil of the planter, its centre within
    CELL_HALF of the spot in x and in y. None anywhere else."""
    if up < 0.95 or not resting_on(foot[2], L.WORK_Z):
        return None
    for lane, (cx, cy) in enumerate(L.CELL, start=1):
        if abs(foot[0] - cx) <= L.CELL_HALF and abs(foot[1] - cy) <= L.CELL_HALF:
            return lane
    return None


def on_bench(foot, up):
    x0, x1, y0, y1 = L.BENCH
    return up > 0.95 and x0 <= foot[0] <= x1 and y0 <= foot[1] <= y1 and resting_on(foot[2], L.WORK_Z)


def pressed(depth):
    """A button counts as pressed once its cap is in by 70 % of its travel."""
    return depth >= 0.7 * L.BUTTON[2]
