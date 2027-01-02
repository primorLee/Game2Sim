"""The water in the cup, in the purifier, and in the canteen. No liquid is simulated: the place and the tilt of the cup say how much it holds.

Needs no simulator. All places are in the world, in m, and all amounts are in cups, from 0 to 1.
"""

import math

from env.scene import BASIN_Z, CANTEEN_Y, CANTEEN_Z, CUP_H, CUP_R, PURIFIER, SEA, STAND_X, STAND_Z, TABLE, at

FILL_S, RUN_S = 0.3, 2.0  # how long the sea needs to fill the cup, and the spout to empty the purifier
UPRIGHT, NEAR = math.cos(math.radians(10)), 0.035  # how the cup has to stand under the spout, and how close to its middle
SWALLOW_S = 1.0  # the castaway drinks when nothing has run into the canteen for this long
SEEN_S = 0.15  # a stream is shown for this long after its last drop
SALTY = 0.1  # water with more than this share of sea water is salt water


def places(plan):
    """Where the water can go on this raft."""
    x, y = PURIFIER
    return {"basin": (*at(plan, x, y), 0.14, BASIN_Z), "stand": (*at(plan, x + STAND_X, y), STAND_Z), "funnel": (*at(plan, TABLE[0], TABLE[1] + CANTEEN_Y), 0.065, CANTEEN_Z)}


class Water:
    """`cup`, `basin`, `tank`, and `canteen` are amounts. The basin holds what is poured in, and the tank what is clean and waits for the cup.
    `kind` and `canteen_kind` are "salt" or "fresh". `stream` is None or (kind, from, to), and `cleaned` goes from 0 to 1 while the purifier works."""

    def __init__(self, places, number):
        self.places, self.number = places, number
        self.cup = self.basin = self.tank = self.canteen = self.spilled = 0.0
        self._salt = self._canteen_salt = 0.0  # how much of it is sea water
        self.left = None  # the seconds that the purifier still needs, or None while it does not work
        self.tilt, self.stream = 0.0, None
        self._shown = self._still = 0.0
        self._full = False

    @property
    def kind(self):
        return "salt" if self._salt > SALTY * self.cup else "fresh"

    @property
    def canteen_kind(self):
        return "salt" if self._canteen_salt > SALTY * self.canteen else "fresh"

    @property
    def cleaned(self):
        return 0.0 if self.left is None else 1 - self.left / self.number["purify"]

    def stands(self, bottom):
        """Whether the cup stands upright under the spout."""
        x, y, z = self.places["stand"]
        return math.cos(self.tilt) > UPRIGHT and math.dist(bottom[:2], (x, y)) < NEAR and abs(bottom[2] - z) < 0.02

    def _show(self, kind, start, end):
        self.stream, self._shown = (kind, tuple(round(v, 3) for v in start), tuple(round(v, 3) for v in end)), SEEN_S

    def _pour(self, over, lip, lost):
        """This much runs over the lower lip, and into what is straight below it."""
        kind, share = self.kind, self._salt / self.cup
        self.cup, self._salt = self.cup - over, self._salt - over * share
        x, y, half, rim = self.places["basin"]
        if "purifier" not in lost and max(abs(lip[0] - x), abs(lip[1] - y)) < half and lip[2] > rim - 0.06:
            into = min(over, 1 - self.basin)
            self.basin, self.spilled = self.basin + into, self.spilled + over - into
            return self._show(kind, lip, (lip[0], lip[1], rim - 0.06))
        x, y, radius, rim = self.places["funnel"]
        if "grill" not in lost and math.dist(lip[:2], (x, y)) < radius and lip[2] > rim - 0.02:
            self.canteen, self._canteen_salt, self._still = self.canteen + over, self._canteen_salt + over * share, 0.0
            return self._show(kind, lip, (lip[0], lip[1], rim - 0.02))
        self.spilled += over
        self._show(kind, lip, (lip[0], lip[1], SEA))  # the deck hides the rest, if there is one

    def step(self, dt, bottom, mouth, lost=()):
        """One step with the middle of the cup's bottom and of its mouth. `lost` are the foundations that are gone. Returns what happened, as (event, facts)."""
        told = []
        long = math.dist(bottom, mouth)
        ax, ay, up = ((m - b) / long for m, b in zip(mouth, bottom))
        side = math.hypot(ax, ay)
        self.tilt = math.atan2(side, up)
        lip = [m + CUP_R * d / side for m, d in zip(mouth, (up * ax, up * ay, up * up - 1))] if side > 1e-6 else list(mouth)
        holds = max(0.0, 1 - CUP_R * side / (CUP_H * up)) if up > 0 else 0.0
        self._shown -= dt
        if self._shown <= 0:
            self.stream = None

        if lip[2] < SEA:
            more = max(0.0, min(dt / FILL_S, holds - self.cup))
            self.cup, self._salt = self.cup + more, self._salt + more
        if self.cup > holds:
            self._pour(self.cup - holds, lip, lost)
        full = self.cup >= self.number["full"]
        if full and not self._full and self._salt > 0:
            told.append(("cup filled", {"water": self.kind}))
        self._full = full if full or self.cup < 0.1 else self._full

        if "purifier" in lost:
            self.basin, self.tank, self.left = 0.0, 0.0, None
        elif self.left is not None:
            self.left -= dt
            if self.left <= 1e-9:
                self.left, self.tank, self.basin = None, self.basin, 0.0
                told.append(("water is clean", {"amount": round(self.tank, 2)}))
        elif self.tank > 0 and self.stands(bottom):
            more = min(self.tank, dt / RUN_S)
            self.tank, self.cup = self.tank - more, min(1.0, self.cup + more)
            x, y, z = self.places["stand"]
            self._show("fresh", (x, y, z + 0.19), (x, y, bottom[2] + 0.01 + 0.09 * self.cup))
            if self.tank == 0:
                told.append(("cup of fresh water", {"amount": round(self.cup, 2)}))
        elif self.tank == 0 and self.basin >= self.number["full"]:
            self.left = self.number["purify"]
            told.append(("purifier starts", {"amount": round(self.basin, 2)}))

        if "grill" in lost:
            self.canteen = self._canteen_salt = 0.0
        elif self.canteen > 0:
            self._still += dt
            if self._still >= SWALLOW_S:
                told.append(("drink", {"water": self.canteen_kind, "amount": round(self.canteen, 2)}))
                self.canteen = self._canteen_salt = 0.0
        return told
