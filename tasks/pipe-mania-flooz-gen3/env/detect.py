"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every control step. They say that something happened. What it costs or earns is decided in
rules.py. Each Held follows one object, so make one for each.
"""

import math

from env import layout as L

CELL_TOLERANCE = 0.015    # m: a tile counts as in a socket when its centre is this close to the socket's centre
TURN_LIMIT = math.radians(20)   # a tile turned by more than this from how it lay in the dispenser counts as turned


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


def resting_on(pos, top_z, tolerance=0.005):
    """Whether the tile's centre is at the height at which its foot touches a surface at top_z."""
    return abs(pos[2] - L.TILE[2] - top_z) <= tolerance


def in_cell(pos):
    """The socket (row, column) the tile stands in, or None: on the plate, and its centre near the socket's centre."""
    if not resting_on(pos, L.BOARD_Z):
        return None
    c = round((pos[0] - L.BOARD_X) / L.PITCH) + 2
    r = round((pos[1] - L.FRONT - L.ROW0_INSET) / L.PITCH)
    if not (0 <= r < L.ROWS and 0 <= c < L.COLS):
        return None
    x, y = L.cell_xy(r, c)
    return (r, c) if math.hypot(pos[0] - x, pos[1] - y) <= CELL_TOLERANCE else None


def turned(yaw, yaw0):
    """How far a tile is turned from how it lay at the start, in radians, from 0 to pi."""
    return abs((yaw - yaw0 + math.pi) % (2 * math.pi) - math.pi)


def on_floor(pos):
    return pos[2] < L.BENCH_Z / 2


def pressed(depth):
    """A button counts as pressed once its cap is in by 70 % of its travel."""
    return depth >= 0.7 * L.BUTTON[2]
