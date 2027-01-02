"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every control step. They say that something happened. What it costs or earns is decided
in rules.py. Each one follows one object, so make one for each.
"""

import math

from env import layout as L
from env.rules import COLS, ROWS

NEAR = 0.010                    # m: how far the middle of a piece may be from the middle of its cell, in any direction. Less than MOVED, so a laid piece is not moved at once
SQUARE = math.radians(10)       # and how far the piece may be turned from the grid
FLAT = 0.004                    # m: how far its foot may be from the board
MOVED = 0.014                   # m: a piece on the board counts as moved once it is this far from the middle of its cell
LIFTED = 0.012                  # m: or this far above the board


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


def cell_of(pos, yaw):
    """The cell of the board where a piece stands, or None if it does not stand flat and square near the middle of one. `pos` is its foot."""
    if abs(pos[2] - L.BOARD_Z) > FLAT:
        return None
    if abs(yaw - round(yaw / (math.pi / 2)) * (math.pi / 2)) > SQUARE:
        return None
    c, r = (pos[0] - L.BOARD_X0) / L.CELL - 0.5, (pos[1] - L.BOARD_Y0) / L.CELL - 0.5
    cell = (int(round(c)), int(round(r)))
    if not (0 <= cell[0] < COLS and 0 <= cell[1] < ROWS) or math.hypot(c - cell[0], r - cell[1]) * L.CELL > NEAR:
        return None
    return cell


def moved(pos, cell):
    """Whether a piece that was laid on `cell` is no longer there."""
    x, y = L.middle(cell)
    return math.hypot(pos[0] - x, pos[1] - y) > MOVED or pos[2] > L.BOARD_Z + LIFTED


def on_floor(pos):
    return pos[2] < L.COUNTER_Z / 2


def pressed(depth):
    """The button counts as pressed once its cap is in by 70 % of its travel."""
    return depth >= 0.7 * L.BUTTON[2]
