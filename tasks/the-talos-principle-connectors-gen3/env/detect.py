"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every control step. They say that something happened. What it costs or earns is decided
in rules.py. Each one follows one object, so make one for each.

    held        the item touches both fingers and is lifted, for 0.2 s. It ends 0.3 s after that stops
    upright     a connector that the hand has let go of stands upright on the floor: set down, else dropped
    pressed     the link button is in by 70 % of its travel, for 0.05 s
    crossed     the centre of a carried connector passes the plane of the purple barrier inside the doorway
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


def lifted(pos, name):
    """Off its support: a connector whose foot is 3 cm over the floor, the sigil 3 cm over its plinth."""
    if name == "sigil":
        return pos[2] - L.SIGIL["half"][2] > L.PLINTH_Z + 0.03
    return pos[2] > 0.03


def upright_on_floor(pos, up):
    """A connector upright on the floor: its foot within 2 cm of it, tilted less than 8 degrees."""
    return pos[2] < 0.02 and up > 0.99


def pressed(depth):
    return depth >= 0.7 * L.CONNECTOR["cap_travel"]


def crossed(before, after, door_x):
    """Whether the point went from one side of the barrier plane (y = 0) to the other, inside the doorway."""
    if (before[1] < 0) == (after[1] < 0):
        return False
    u = -before[1] / (after[1] - before[1])
    x = before[0] + u * (after[0] - before[0])
    return abs(x - door_x) <= L.DOOR_W / 2
