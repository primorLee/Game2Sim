"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every control step. They say that something happened. What it costs or earns is decided
in rules.py. Each one follows one object, so make one for each.
"""

import math

from env import layout as L

NEAR = 0.012                    # m: how far the middle of a card may be from the middle of its place
SQUARE = math.radians(8)        # how far it may be turned from it
FLAT = 0.004                    # m: and how far its height may be from lying on the stand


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


def slot_of(pos, yaw):
    """The place of the card table on which a card lies, as (row, number from 0 at the left), or None."""
    if abs(pos[2] - L.REST_Z) > FLAT or abs(yaw - round(yaw / math.pi) * math.pi) > SQUARE:
        return None
    for slot, (x, y) in L.SLOTS.items():
        if abs(pos[0] - x) <= NEAR and abs(pos[1] - y) <= NEAR:
            return slot
    return None


def on_floor(pos):
    return pos[2] < L.COUNTER_Z / 2


def pressed(depth):
    """The button counts as pressed once its cap is in by 70 % of its travel."""
    return depth >= 0.7 * L.BUTTON[2]
