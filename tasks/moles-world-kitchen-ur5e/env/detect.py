"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every step of physics. They say that something happened. What it earns is decided in rules.py.
"""

import math


class Held:
    """A condition begins to count once it has been true for `need` seconds, and ends as soon as it is false."""

    def __init__(self, need):
        self.need, self.since, self.on = need, 0.0, False

    def step(self, dt, true):
        """Returns True once, when it begins to count."""
        self.since = self.since + dt if true else 0.0
        began = bool(true) and not self.on and self.since >= self.need
        self.on = bool(true) and (self.on or began)
        return began


class Pot:
    """Follows one pot, from the place of its bottom. `stoves` are the middles of the stoves, `window` is a box (x0, x1, y0, y1).

    On a stove      within 3 cm of its middle, upright, at rest, and let go of for 0.3 s
    Off the stove   2 cm above it, or 5 cm beside its middle
    In the window   on the shelf, upright, at rest, and let go of for 0.5 s
    Tipped          leans by more than 45 degrees, or lies 10 cm below the tables
    """

    def __init__(self, stoves, window, top):
        self.stoves, self.window, self.top = stoves, window, top
        self.stands, self.rests, self.stove = Held(0.3), Held(0.5), None

    def step(self, dt, place, up, still, touched):
        """`up` is the cosine of the lean. Returns the events of this step: "tipped", "taken", "served"."""
        x, y, z = place
        out, level = [], abs(z - self.top) < 0.01 and up > 0.98
        if up < 0.7 or z < self.top - 0.1:
            out.append("tipped")
        over = next((s for s, (sx, sy) in enumerate(self.stoves) if math.hypot(x - sx, y - sy) < 0.03), None)
        if self.stands.step(dt, over is not None and level and still and not touched):
            self.stove = over
        elif self.stove is not None:
            sx, sy = self.stoves[self.stove]
            if z > self.top + 0.02 or math.hypot(x - sx, y - sy) > 0.05:
                self.stove = None
                out.append("taken")
        x0, x1, y0, y1 = self.window
        if self.rests.step(dt, x0 < x < x1 and y0 < y < y1 and level and still and not touched):
            out.append("served")
        return out
