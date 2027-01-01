"""Plans for the scripted player: which things go to which exit, and in what order it gets them.

Every exit wants the same amount, and what it gets beyond that is lost for the others. So in a house
with several exits the things have to be shared out before the first one is taken. Needs no
simulator.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Mapping, Sequence
from functools import cache

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from haul.house import Cell

# About how many seconds it takes
ROOM_S = 14  # to push the cart into the next room
THING_S = 24  # to take a thing and put it into the cart
STOP_S = 8  # to leave the cart and take it again
AROUND = 1.3  # ways lead through more rooms than the shortest one between a room and an exit
MOST_ROOMS = 6  # for one exit

Far = Callable[[Cell, Cell], int]  # how many doorways there are between two rooms


def share_out(worth: Mapping[int, float], rooms: Mapping[int, Cell], goals: Mapping[int, float], exits: Sequence[Cell], far: Far) -> dict[int, list[int]] | None:
    """Things for every exit in `goals`, which says how many dollars each one still wants, so that
    it takes the least time. None if there is not enough for all."""
    things, places, wanted = list(worth), sorted(set(rooms.values())), list(goals)
    if sum(worth.values()) < sum(goals.values()):
        return None
    count, many = len(things) * len(wanted), len(places) * len(wanted)

    def take(i: int, e: int) -> int:
        return i * len(wanted) + e

    def visit(r: int, e: int) -> int:
        return count + r * len(wanted) + e

    price = np.zeros(count + many)
    price[:count] = THING_S
    for r, place in enumerate(places):
        for e, number in enumerate(wanted):
            price[visit(r, e)] = STOP_S + ROOM_S * AROUND * far(place, exits[number])
    rows, low, high = [], [], []
    for e, number in enumerate(wanted):  # enough for every exit
        row = np.zeros(count + many)
        row[[take(i, e) for i in range(len(things))]] = [worth[t] for t in things]
        rows.append(row), low.append(goals[number]), high.append(np.inf)
    for i, thing in enumerate(things):
        row = np.zeros(count + many)
        row[[take(i, e) for e in range(len(wanted))]] = 1
        rows.append(row), low.append(0), high.append(1)  # nothing goes to two of them
        for e in range(len(wanted)):  # and only what lies in a room that is visited
            row = np.zeros(count + many)
            row[take(i, e)], row[visit(places.index(rooms[thing]), e)] = 1, -1
            rows.append(row), low.append(-1), high.append(0)
    found = milp(price, integrality=np.ones(count + many), bounds=Bounds(0, 1), constraints=LinearConstraint(np.array(rows), low, high), options={"mip_rel_gap": 0.03, "node_limit": 20000})
    if found.x is None:
        return None
    return {number: [t for i, t in enumerate(things) if found.x[take(i, e)] > 0.5] for e, number in enumerate(wanted)}


def best_order(start: Cell, shares: Mapping[int, Sequence[int]], rooms: Mapping[int, Cell], exits: Sequence[Cell], end: Cell, far: Far) -> list[int]:
    """The exits in the order that makes the way shortest."""

    @cache
    def leg(here: Cell, number: int) -> int:
        stops = sorted({rooms[t] for t in shares[number]})
        return min(_way((here, *order, exits[number]), far) for order in itertools.permutations(stops)) if len(stops) <= MOST_ROOMS else far(here, exits[number])

    def whole(order: Sequence[int]) -> int:
        cells = [start, *(exits[number] for number in order)]
        return sum(leg(here, number) for here, number in zip(cells, order)) + far(cells[-1], end)

    return list(min(itertools.permutations(shares), key=whole))


def quickest(here: Cell, goal: Cell, worth: Mapping[int, float], rooms: Mapping[int, Cell], needed: float, far: Far) -> list[tuple[Cell, list[int]]]:
    """Which rooms to visit on the way to a goal and what to take there, to bring at least so many
    dollars. Empty if there is not enough."""
    by_room: dict[Cell, list[int]] = {}
    for thing in sorted(worth, key=lambda t: -worth[t]):
        by_room.setdefault(rooms[thing], []).append(thing)
    best, choice = math.inf, []
    for count in range(1, min(len(by_room), MOST_ROOMS) + 1):
        for cells in itertools.combinations(by_room, count):
            things = sorted((t for c in cells for t in by_room[c]), key=lambda t: -worth[t])
            enough = int(np.searchsorted(np.cumsum([worth[t] for t in things]), needed)) + 1
            fixed = THING_S * enough + STOP_S * count
            if enough > len(things) or fixed + ROOM_S * max(far(c, goal) for c in cells) >= best:
                continue
            taken = things[:enough]
            for order in itertools.permutations(cells):
                seconds = ROOM_S * _way((here, *order, goal), far) + fixed
                if seconds < best:
                    best = seconds
                    choice = [(c, [t for t in by_room[c] if t in taken]) for c in order]
    return [(cell, things) for cell, things in choice if things]


def _way(cells: Sequence[Cell], far: Far) -> int:
    return sum(far(a, b) for a, b in zip(cells, cells[1:]))
