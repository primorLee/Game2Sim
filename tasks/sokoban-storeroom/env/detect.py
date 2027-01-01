"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these at a fixed rate. They see positions and nothing else, and they say that something happened. What it costs or earns is
decided in rules.py.
"""

import math

CELL_M = 0.15  # a crate this close to the middle of a cell stands in it
LEAST_M = 0.001  # a crate at rest trembles by less. Smaller motions wait here until they add up to this, so that none is lost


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


class Crate:
    """Follows one crate. It adds up small motions, so that creeping does not hide a forbidden one. Going back and forth on the spot is none.

    pushed            it reached the middle of another cell, and on the whole it moved away from the robot
    pulled            it moved 5 cm toward the robot or past its side, told once until it reaches another cell. Only a push away from the
                      robot, back against that motion, takes some of it back
    moved diagonally  it is off the lines of the grid in both directions by more than 12 cm
    tipped over       it leans by more than 30 degrees, where a crate of this shape falls by itself
    """

    PULLED_M, OFF_M, LEAN = 0.05, 0.12, math.cos(math.radians(30))
    PUSH = math.cos(math.radians(45))  # a motion within 45 degrees of straight away from the robot is a push

    def __init__(self, x, y):
        self.at, self.cell = (x, y), (round(x), round(y))
        self._dragged, self._away, self._told = (0.0, 0.0), 0.0, set()

    def step(self, x, y, upright, robot):
        """`upright` is the height of the unit vector that points up in the crate. Returns the events of this step."""
        dx, dy = x - self.at[0], y - self.at[1]
        wx, wy = x - robot[0], y - robot[1]
        found = []
        if math.hypot(dx, dy) >= LEAST_M:
            self.at = (x, y)
            far = max(math.hypot(wx, wy), 1e-9)
            away = (dx * wx + dy * wy) / far
            self._away += away
            if away >= self.PUSH * math.hypot(dx, dy):
                self._push_back(dx, dy)
            else:  # the part of it that leads away from the robot is allowed
                ahead = max(away, 0.0) / far
                self._dragged = (self._dragged[0] + dx - ahead * wx, self._dragged[1] + dy - ahead * wy)
        if math.hypot(*self._dragged) > self.PULLED_M:
            self._tell("pulled", found)
        if min(abs(x - round(x)), abs(y - round(y))) > self.OFF_M:
            self._tell("moved diagonally", found)
        if upright < self.LEAN:
            self._tell("tipped over", found)
        cell = (round(x), round(y))
        if cell != self.cell and math.dist((x, y), cell) < CELL_M:
            if self._away > 0:
                found.append("pushed")
            self.cell, self._dragged, self._away = cell, (0.0, 0.0), 0.0
            self._told -= {"pulled", "moved diagonally"}
        return found

    def _push_back(self, dx, dy):
        """A push shortens the sum of the forbidden motion as far as it goes against it, and never turns it around."""
        x, y = self._dragged
        long = max(math.hypot(x, y), 1e-9)
        keep = 1 - min(max(-(dx * x + dy * y) / long, 0.0), long) / long
        self._dragged = (x * keep, y * keep)

    def _tell(self, event, found):
        if event not in self._told:
            self._told.add(event)
            found.append(event)


class Together:
    """Two crates that move in the same half second. Adds up the way of the slower one, and fires once after 3 cm."""

    def __init__(self, places, least_m=0.03, window_s=0.5):
        self.at, self.least_m, self.window_s = [tuple(p) for p in places], least_m, window_s
        self.way, self._since, self._told = 0.0, 0.0, False

    def step(self, dt, places):
        self._since += dt
        if self._since + 1e-9 < self.window_s:
            return False
        moved = sorted(math.dist(a, b) for a, b in zip(self.at, places))
        self.at, self._since = [tuple(p) for p in places], 0.0
        if len(moved) > 1 and moved[-2] > 1e-4:  # half a second of trembling is less
            self.way += moved[-2]
        if self.way > self.least_m and not self._told:
            self._told = True
            return True
        return False
