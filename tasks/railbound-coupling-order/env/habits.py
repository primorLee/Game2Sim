"""How far one gets without comparing the ways of the cars: fixed habits, each of which picks a layout in the same manner on every board.

A habit sees every layout that connects all cars with the pieces in the tray. It takes those that have the least (or the most) of something,
and among these the ones that have the least (or the most) of something else. If several are left, it takes any of them, and its chance is the
share of right layouts among those. FEATURES says what it can look at, and FIRST and SECOND list all habits that we tried, some 8000.

There are two kinds. Some habits measure at least one way, and so do a part of what the winning plan does. The others are blind: they count pieces, curves,
or cells. env/layout.py draws only puzzles on which the habits in DROPPED have no chance. There is one list for each wrong order of the smallest track, because
one list for all left boards that looked alike. We found the habits one after the other: the best one was added, and the count was made again on new puzzles.
On seeds 300 to 499, the best of all habits still wins 16 %. luck.py counts it.
"""

from itertools import product
from math import gcd

from env.track import COLUMNS, after, as_layout, count_of, joins, spacing

CARS = (1, 2, 3)
FEATURES = ["pieces", *(f"way of car {k}" for k in CARS), "straights", "curves", "left switches", "right switches",
            *(f"{what} on the way of car {k}" for k in CARS for what in ("curves", "straights", "switches entered from the side")),
            "cells shared by cars 1 and 2", "cells shared by cars 1 and 3", "cells shared by cars 2 and 3", *(f"cells for car {k} alone" for k in CARS),
            "longest way minus shortest", "all ways together", "smallest gap between two cars"]
WEIGHED = [w for w in product((-2, -1, 0, 1, 2), repeat=3) if any(w) and gcd(*w) == 1]  # a sum of the three ways, each with a small weight


def look(flow, far, pieces, starts, exit_row):
    """What a habit can know about a layout: one number for each of FEATURES."""
    layout, out, cells = as_layout(flow), [pieces, *far, *count_of(flow)], []
    for column, row, heading in starts:
        cell, curves, straights, side, mine = after((column, row), heading), 0, 0, 0, set()
        while cell != (COLUMNS, exit_row):
            mine.add(cell)
            piece, turn = layout[cell]
            leaves = joins(piece, turn)[heading]
            if leaves == heading:
                straights += 1
            else:
                curves += 1
                side += piece in ("left", "right")
            cell, heading = after(cell, leaves), leaves
        out += [curves, straights, side]
        cells.append(mine)
    a, b, c = cells
    return out + [len(a & b), len(a & c), len(b & c), len(a - b - c), len(b - a - c), len(c - a - b), max(far) - min(far), sum(far), spacing(far)]


def least(name):
    return name, 1


def most(name):
    return name, -1


LENGTHS = {"way of car 1", "way of car 2", "way of car 3", "longest way minus shortest", "all ways together", "smallest gap between two cars"}


def measures(habit):
    """Whether a habit looks at the length of a way."""
    return any(step is not None and (len(step) == 3 or step[0] in LENGTHS) for step in habit)


ONE = [None] + [(name, sign) for sign in (1, -1) for name in FEATURES]
FIRST, SECOND = ONE + WEIGHED, ONE  # a habit is a pair of these. None stands for "any"
WAY = [f"way of car {k}" for k in CARS]
DROPPED = {  # the order in which the smallest track brings the cars, as indices: the habits that have to lose on such a board
    (0, 2, 1): [
        ((1, 0, -1), least("longest way minus shortest")),
        ((2, 1, -1), most("way of car 3")),
        (most("way of car 3"), least("longest way minus shortest")),
        (least("switches entered from the side on the way of car 3"), most("way of car 3")),
        (least("switches entered from the side on the way of car 2"), most("way of car 3")),
        (most("curves on the way of car 3"), most("smallest gap between two cars")),
    ],
    (1, 0, 2): [
        ((2, 0, -1), least("longest way minus shortest")),
        ((2, -2, -1), most("cells for car 3 alone")),
        (most("straights on the way of car 3"), least("longest way minus shortest")),
        (most("straights on the way of car 2"), most("cells for car 3 alone")),
        (most("switches entered from the side on the way of car 2"), most("way of car 3")),
        (least("switches entered from the side on the way of car 1"), most("smallest gap between two cars")),
        (least("cells for car 1 alone"), least("longest way minus shortest")),
        (most("pieces"), least("way of car 1")),
        (least("switches entered from the side on the way of car 2"), most("cells shared by cars 2 and 3")),
        (most("cells for car 2 alone"), most("cells for car 3 alone")),
        (least("straights on the way of car 2"), most("way of car 2")),
    ],
    (1, 2, 0): [
        ((2, 0, -1), most("smallest gap between two cars")),
        (least("cells for car 1 alone"), least("longest way minus shortest")),
        (least("cells for car 2 alone"), most("cells shared by cars 2 and 3")),
        (most("switches entered from the side on the way of car 2"), most("way of car 3")),
        (most("switches entered from the side on the way of car 3"), most("cells for car 3 alone")),
        (most("straights on the way of car 2"), most("cells for car 3 alone")),
        (least("curves on the way of car 1"), most("cells shared by cars 2 and 3")),
    ],
    (2, 0, 1): [
        ((1, 0, -1), least("longest way minus shortest")),
        ((2, -1, -1), most("smallest gap between two cars")),
        (most("curves on the way of car 3"), most("smallest gap between two cars")),
        (least("switches entered from the side on the way of car 1"), most("way of car 3")),
        (most("switches entered from the side on the way of car 3"), most("cells for car 3 alone")),
        (most("straights on the way of car 3"), least("longest way minus shortest")),
        ((2, 2, -1), None),
    ],
}


def value(step, seen):
    """What a step of a habit wants to be small."""
    if step is None:
        return 0
    if len(step) == 3:
        return sum(w * seen[1 + k] for k, w in enumerate(step))
    return step[1] * seen[FEATURES.index(step[0])]


def picks(habit, rows):
    """The numbers of the layouts that a habit would take. `rows` holds what look() gives for each layout."""
    left = range(len(rows))
    for step in habit:
        if step is not None:
            values = {i: value(step, rows[i]) for i in left}
            edge = min(values.values()) + 1e-4
            left = [i for i in left if values[i] <= edge]
    return list(left)


def chance(habit, rows, right):
    """The chance that a habit takes a right layout. `right` holds the numbers of the right ones."""
    taken = picks(habit, rows)
    return sum(i in right for i in taken) / len(taken)


def loses(rows, right, wrong):
    """Whether every habit that DROPPED lists for this wrong order is sure to take a wrong layout."""
    return not any(i in right for habit in DROPPED[wrong] for i in picks(habit, rows))
