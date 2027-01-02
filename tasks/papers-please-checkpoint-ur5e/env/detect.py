"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every control step. They say that something happened. What it costs or earns is decided
in rules.py. Each one follows one object, so make one for each.
"""

from env import layout as L


PRESS_N = 5.0          # N: a stamp has to be pressed with at least this force, more than three times its own weight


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


def flat_on(pos, top_z, tolerance=0.006):
    """Whether a passport's centre is at the height at which it lies flat on a surface at top_z."""
    return abs(pos[2] - L.PASSPORT[2] - top_z) <= tolerance


def in_rect(pos, rect, shrink=0.0):
    x, y, hx, hy = rect
    return abs(pos[0] - x) <= hx - shrink and abs(pos[1] - y) <= hy - shrink


def in_return_tray(pos):
    """The passport lies flat in the return tray, its centre inside the tray."""
    return in_rect(pos, L.OUT_TRAY) and flat_on(pos, L.COUNTER_Z + L.TRAY_T)


def on_pad(pos):
    return in_rect(pos, L.PAD) and flat_on(pos, L.COUNTER_Z)


def on_floor(pos):
    return pos[2] < L.COUNTER_Z / 2
