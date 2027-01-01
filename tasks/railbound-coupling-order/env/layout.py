"""Where everything is: the board, the station, the tray, and what the seed chooses. Lengths are in meters.

The robot stands at the origin and looks along x. y points to its left. The columns of the board run to its right, toward the station,
and the rows run away from it. A puzzle is drawn until it passes every test in `draw`, so all seeds ask for the same decision.
"""

import math
import random
from itertools import permutations

from env.track import COLUMNS, PIECES, ROWS, after, best, every_layout, far_from, fits, needs, order_of, spacing, ways

VERSION = 1
PITCH = 0.080  # from cell to cell
TILE = (0.038, 0.038, 0.004)  # half sizes of a piece of track
BED = 0.012  # the height of the board on which the pieces lie
TOP = BED + 2 * TILE[2]  # the height of the upper side of the pieces
CORNER = (0.335, 0.160)  # x of the near edge of row 0, y of the left edge of column 0
HOUSE = (0.007, 0.007, 0.009)  # half sizes of the wooden house by which a piece is held
HOUSES = {"straight": (0.0, 0.026), "curve": (0.013, 0.013), "left": (0.0, -0.026), "right": (0.0, 0.026)}
GAUGE = 0.0165  # between the rails
RAIL = (0.0011, 0.004)  # half the width of a rail, and its height
CAR = (0.027, 0.011, 0.010)  # half sizes of the body of a car
CAR_UP = 0.0060  # the underside of the body above the track
BOGIE = 0.015  # from the middle of a car to each bogie
CAR_LONG = 2 * CAR[0] / PITCH  # in cells
SPEED = 0.10  # m/s of a car
GAP = 0.90  # cells from the middle of one car to the next that a plan asks for. Two cars touch at CAR_LONG
STATION = 0.300  # the length of the track in the station
ENGINE_FRONT = 0.275  # where the rear of the engine stands, from the edge of the board
TRAY = [(0.285 + 0.092 * i, 0.262 + 0.092 * j) for i in range(4) for j in range(3)] + [(0.193, 0.354)]
LEVER = (0.235, -0.330)  # the axis of the lever
CARS, MOST, ROCKS = 3, 11, 1
LUCK = 0.08  # the largest share of right layouts among all that connect every car


def cell_at(column, row):
    """The middle of a cell on the table."""
    return CORNER[0] + (row + 0.5) * PITCH, CORNER[1] - (column + 0.5) * PITCH


def heading_of(turn):
    """A heading or the turn of a piece, as an angle on the table."""
    return math.radians(90.0 * turn - 90.0)


def start_at(start):
    return (*cell_at(*start[:2]), heading_of(start[2]))


def right_order(lengths, gap):
    return order_of(lengths) == tuple(range(len(lengths))) and spacing(lengths) >= gap


def draw(rng):
    """One puzzle, or None if the draw is no good."""
    exit_row = rng.randrange(ROWS)
    cells = [(c, r) for c in range(COLUMNS) for r in range(ROWS) if (c, r) != (COLUMNS - 1, exit_row)]
    taken = rng.sample(cells, CARS + ROCKS)
    places = [(c, r, rng.randrange(4)) for c, r in taken[:CARS]]
    far, first = far_from(exit_row, set(taken)), [after(p[:2], p[2]) for p in places]
    if len(set(first)) < CARS or any(f not in far for f in first) or max(far[f] for f in first) > MOST - 2:
        return None
    rocks = taken[CARS:]
    every = every_layout(places, exit_row, rocks, MOST)
    if not every or len(every) < 20:
        return None
    lengths = [ways(layout, places, exit_row) for layout in every]
    fewest = min(map(len, every))
    short = [(layout, far) for layout, far in zip(every, lengths) if len(layout) == fewest]
    arrivals = {order_of(far) for _, far in short}
    if len(arrivals) > 1 or min(spacing(far) for _, far in short) < GAP:
        return None  # the shortest track has to have one clear order of arrival
    options = []
    for numbers in permutations(range(CARS)):  # numbers[k] is the place of car k + 1
        if numbers in arrivals:
            continue
        starts = [places[i] for i in numbers]
        right = best(every, starts, exit_row, GAP, True)
        if right is None or len(right) < max(fewest + 2, 9):
            continue
        stock = needs(right) | needs(best(every, starts, exit_row, GAP, False))
        stock.update(straight=1, curve=1)
        if sum(stock.values()) > len(TRAY):
            continue
        can = [[far[i] for i in numbers] for layout, far in zip(every, lengths) if fits(layout, stock)]
        good = sum(right_order(far, CAR_LONG) for far in can)
        if len(can) >= 20 and good <= LUCK * len(can):
            options.append((starts, dict(stock), good, len(can)))
    if not options:
        return None
    starts, stock, good, count = rng.choice(options)
    return {"exit_row": exit_row, "starts": starts, "rocks": rocks, "stock": {p: stock.get(p, 0) for p in PIECES}, "right": good, "connected": count}


def layout_of(seed):
    """Everything that the seed chooses, as plain numbers."""
    rng = random.Random(f"railbound-coupling-order {VERSION} {seed}")
    puzzle = None
    while puzzle is None:
        puzzle = draw(rng)
    kinds = [piece for piece in PIECES for _ in range(puzzle["stock"][piece])]
    rng.shuffle(kinds)
    slots = TRAY[:12] if len(kinds) < 13 else TRAY
    # a left switch never lies with its trunk toward the robot, because the hand could not turn it into every cell from there
    puzzle["tray"] = [(kind, round(x + rng.uniform(-0.002, 0.002), 4), round(y + rng.uniform(-0.002, 0.002), 4), round(heading_of(rng.randrange(3 if kind == "left" else 4)) + math.radians(rng.uniform(-4, 4)), 4))
                      for kind, (x, y) in zip(kinds, slots)]
    return puzzle


def layouts_for(plan):
    """Every layout that connects all cars with the pieces in the tray."""
    return [layout for layout in every_layout(plan["starts"], plan["exit_row"], plan["rocks"], MOST) if fits(layout, plan["stock"])]


def solve(plan, in_order):
    """The fewest pieces that bring every car to the station without a crash, and, if `in_order`, in the order of their numbers."""
    return best(layouts_for(plan), plan["starts"], plan["exit_row"], GAP, in_order)


def faults(plan):
    """What is wrong with a puzzle, in words. Empty for every seed."""
    out, every = [], layouts_for(plan)
    lengths = lambda layout: ways(layout, plan["starts"], plan["exit_row"])
    right, short = (best(every, plan["starts"], plan["exit_row"], GAP, in_order) for in_order in (True, False))
    fewest = min(map(len, every))
    if right is None or not right_order(lengths(right), GAP):
        out.append("no right layout")
    if short is None or right_order(lengths(short), 0.0) or len(short) != fewest:
        out.append("the shortest track is right")
    if any(right_order(lengths(layout), 0.0) for layout in every if len(layout) == fewest):
        out.append("another shortest track is right")
    if sum(right_order(lengths(layout), CAR_LONG) for layout in every) > LUCK * len(every):
        out.append("luck goes too far")
    return out
