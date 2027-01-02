"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every tick. They say that something happened. What it costs or earns is decided in rules.py.
"""

import math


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


class Hob:
    """Which steak cooks. A hob holds one, so the steak that lay there first keeps it until it is gone. A short hop ends nothing."""

    def __init__(self):
        self.steak, self._there = None, Held(start_s=0.1, end_s=0.1)

    def step(self, dt, lying):
        """`lying` are the steaks that touch the hot plate with their middle over it. Returns events as (name, steak)."""
        if self.steak is None or not (self._there.on or self.steak in lying):
            self.steak, self._there = min(lying, default=None), Held(start_s=0.1, end_s=0.1)
        change = self._there.step(dt, self.steak in lying) if self.steak is not None else None
        if change == "began":
            return [("on hob", self.steak)]
        if change == "ended":
            steak, self.steak = self.steak, None
            return [("off hob", steak)]
        return []


class Flight:
    """Whether a thing was thrown: it let go of the robot and touched nothing for a while. `off` stays true until the robot has lifted it again.

    A dish that is set down falls a few millimeters, which takes less than 0.05 s. In 0.07 s it falls 2.4 cm."""

    LEAST_S, LIFT_S = 0.07, 0.3

    def __init__(self):
        self.off, self._air, self._hand = False, 0.0, 0.0

    @property
    def lifted(self):
        """The robot holds it, and nothing else does."""
        return self._hand + 1e-9 >= self.LIFT_S

    def step(self, dt, robot, support):
        """`robot`: the robot touches it. `support`: anything else holds it up, but not what lies in it. Returns True once for each throw."""
        self._air = 0.0 if robot or support else self._air + dt
        self._hand = self._hand + dt if robot and not support else 0.0
        if self.lifted:
            self.off = False
        if self._air + 1e-9 >= self.LEAST_S and not self.off:
            self.off = True
            return True
        return False


class Dish:
    """A dish is served when it stands upright and at rest on a table, the robot has let go of it, and one steak lies in it.

    Each time that it is put down counts once, whether the guests take it or not. Only the robot lifting it makes it count anew, and a nudge does not."""

    LIFT_S = 0.1

    def __init__(self, still_s=0.5):
        self._on, self._lift, self._told = Held(start_s=still_s), Held(start_s=self.LIFT_S), None
        self._what = None

    def step(self, dt, table, still, robot, steaks, thrown):
        """`table`: the one it stands on upright, or None. Returns (table, steak) once for each time that it is put down."""
        if self._lift.step(dt, robot and table is None) == "began":
            self._told = None
        what = (table, steaks[0]) if table is not None and len(steaks) == 1 and not robot and not thrown else None
        if what != self._what:
            self._on, self._what = Held(start_s=self._on.start_s), what
        if self._on.step(dt, what is not None and still) != "began" or what == self._told:
            return None
        self._told = what
        return what


class Scrub:
    """Which dish is being scrubbed: the brush in the hand of the robot touches its floor and moves over it. A short stop ends nothing.

    The brush moves when it has come far enough from where it was OVER_S ago, so trembling on the spot is no scrubbing."""

    LEAST_M_S, OVER_S = 0.03, 0.1

    def __init__(self):
        self.dish, self._there, self._way = None, Held(start_s=0.1, end_s=0.2), []

    def step(self, dt, dish, off):
        """`dish`: the one in the sink whose floor the held brush touches, or None. `off`: from this dish to the brush. Returns events as (name, dish)."""
        if self._way and self._way[0][0] != dish:
            self._way = []
        if dish is not None:
            self._way = self._way[-round(self.OVER_S / dt):] + [(dish, tuple(off))]
        moves = len(self._way) > 1 and math.dist(off, self._way[0][1]) > self.LEAST_M_S * dt * round(self.OVER_S / dt)
        if self.dish is None or not self._there.on:
            if dish != self.dish:
                self.dish, self._there = dish, Held(start_s=0.1, end_s=0.2)
        if self.dish is None:
            return []
        change = self._there.step(dt, moves and dish == self.dish)
        return [("scrubbing" if change == "began" else "scrubbing stopped", self.dish)] if change else []


def lies_in(steak, dish, up, radius, high):
    """Whether the middle of a steak is inside a dish. `up` is the direction in which the dish opens."""
    off = [s - d for s, d in zip(steak, dish)]
    height = sum(o * u for o, u in zip(off, up))
    return 0 < height < high and math.dist(off, [height * u for u in up]) < radius


def over(point, middle, half):
    """Whether a point is above a rectangle, seen from above."""
    return all(abs(p - m) < h for p, m, h in zip(point, middle, half))
