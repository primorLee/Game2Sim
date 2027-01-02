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


def resting_on(pos, name, top_z, tolerance=0.006):
    """Whether the food's centre is at the height at which its foot touches a surface at top_z."""
    return abs(pos[2] - L.half_height(name) - top_z) <= tolerance


def on_griddle(pos, name):
    """The foot of the food at the height of the hot plate, its centre inside the round hot area.

    Heat needs this and also a contact of the food with the griddle, see env/trial.py.
    """
    gx, gy, r = L.GRIDDLE
    return (pos[0] - gx) ** 2 + (pos[1] - gy) ** 2 <= r ** 2 and resting_on(pos, name, L.COUNTER_Z + L.GRIDDLE_T)


def on_tray(pos, name):
    """The foot of the food on the floor of the tray, its centre inside the rim."""
    tx, ty, hx, hy, t = L.TRAY
    return abs(pos[0] - tx) <= hx and abs(pos[1] - ty) <= hy and resting_on(pos, name, L.COUNTER_Z + t)


def on_floor(pos, name):
    return pos[2] < L.COUNTER_Z / 2


def pressed(depth):
    """A button counts as pressed once its cap is in by 70 % of its travel."""
    return depth >= 0.7 * L.BUTTON[2]
