"""The layout of one evening in numbers, from the seed alone. Needs no simulator. Lengths in meters.

The kitchen counter stands on one side of the room, the two tables on the other. The robot works between them.
"""

import math
import random
from dataclasses import dataclass

from env.rules import NUMBERS

TABLES, HOBS, GUESTS, DIRTY = NUMBERS["tables"][1], NUMBERS["hobs"][1], 2, NUMBERS["dirty dishes"][1]
TOP = 0.75  # height of the counter and of the tables
COUNTER_X, TABLE_X = 1.25, -1.25  # their middles
DEEP, COUNTER_LONG, TABLE_LONG = 0.6, 2.7, 0.9
WORK_X = 1.12  # the middle of steaks, hobs, and dishes on the counter
APART = {"steak": 0.17, "hob": 0.3, "dish": 0.3, "dirty": 0.3, "brush": 0.16}  # from one to the next of a kind, so that the open hand fits between
SEAT = 0.25  # from the middle of a table to the dish of each guest
JITTER, TWIST = 0.01, 0.1  # m and rad: how far things on the counter are from their place


@dataclass(frozen=True)
class Level:
    orders: tuple  # for each table what its guests want
    tables: tuple  # y of each table
    steaks: tuple  # x, y, yaw
    hobs: tuple  # y
    dishes: tuple  # x, y. The last ones are dirty and stand in the sink
    brush: tuple  # x, y, in the sink too

    @property
    def dirty(self):
        return range(len(self.dishes) - DIRTY, len(self.dishes))


def make(seed):
    """Each purpose has its own random numbers, so a change of one leaves the others as they are."""
    draw = random.Random(seed)
    orders = tuple(tuple(draw.choice(("medium", "well done")) for _ in range(GUESTS)) for _ in range(TABLES))
    place = random.Random(f"places {seed}")
    row = ["steak"] * (TABLES * GUESTS) + ["hob"] * HOBS + ["dish"] * (TABLES * GUESTS - DIRTY) + ["dirty", "brush", "dirty"]
    if place.random() < 0.5:
        row.reverse()
    at, y = {kind: [] for kind in APART}, -sum(APART[kind] for kind in row) / 2
    for kind in row:
        at[kind].append(y + APART[kind] / 2)
        y += APART[kind]

    def near(value):
        return round(value + place.uniform(-JITTER, JITTER), 4)

    return Level(
        orders=orders,
        tables=tuple(round(side * 0.8 + place.uniform(-0.12, 0.12), 3) for side in place.sample((-1, 1), TABLES)),
        steaks=tuple((near(WORK_X), near(y), round(place.uniform(-TWIST, TWIST), 3)) for y in at["steak"]),
        hobs=tuple(round(y, 4) for y in at["hob"]),
        dishes=tuple((near(WORK_X), near(y)) for y in at["dish"] + at["dirty"]),
        brush=(near(WORK_X), near(at["brush"][0])),
    )


def faults(level):
    """What is wrong with a layout, in words."""
    found = []
    if abs(level.tables[0] - level.tables[1]) < TABLE_LONG + 0.3:
        found.append("a dish could be pushed from one table to the other")
    row = [(y, 0.03) for _, y, _ in level.steaks] + [(y, 0.045) for y in level.hobs] + [(y, 0.09) for _, y in level.dishes] + [(level.brush[1], 0.03)]
    row.sort()
    if any(b - a < p + q + 0.04 for (a, p), (b, q) in zip(row, row[1:])):
        found.append("things on the counter stand too close for the hand")
    if max(abs(y) + half for y, half in row) > COUNTER_LONG / 2:
        found.append("something hangs over the end of the counter")
    return found


def way_m(level):
    """From the middle of the hobs to the tables and back, once for each dish."""
    hob = sum(level.hobs) / len(level.hobs)
    return sum(2 * GUESTS * math.hypot(WORK_X - TABLE_X, y - hob) for y in level.tables)
