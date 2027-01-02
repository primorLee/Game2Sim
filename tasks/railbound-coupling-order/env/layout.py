"""Where everything is: the board, the station, the tray, and what the seed chooses. Lengths are in meters.

The robot stands at the origin and looks along x. y points to its left. The columns of the board run to its right, toward the station,
and the rows run away from it. A puzzle is drawn until it passes every test in `draw`, so all seeds ask for the same decision.
"""

import json
import math
import random
from itertools import count
from pathlib import Path

from env.habits import look, loses
from env.track import CELLS, COLUMNS, PIECES, ROWS, TooMany, after, as_layout, count_of, far_from, order_of, search, search_level, spacing, ways

VERSION = 3
DRAWS = Path(__file__).resolve().parent / "draws.json"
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
TRAY = [(0.193 + 0.092 * i, 0.247 + 0.092 * j) for i in range(4) for j in range(4)]
LEVER = (0.235, -0.330)  # the axis of the lever
CARS, MOST = 3, 12  # MOST is the largest number of pieces that may lie on the board when the cars start
STOCKS = [(s, len(TRAY) - s - l - r, l, r) for s in range(3, 10) for l in (1, 2) for r in (1, 2)]  # straight, curve, left, right
MASK = 2**64 - 1
WRONG = {(0, 2, 1): 1, (1, 0, 2): 1, (1, 2, 0): 1, (2, 0, 1): 1}  # how often the smallest track brings the cars in each wrong order, of 4 seeds. For 3, 2, 1 hardly any board passes the tests
ORDERS = 2**32  # a number that no draw of a puzzle reaches, for the dice that share out WRONG
LEVELS = {  # boards of the game itself, by seed. RULES.md says where we read them. Row -1 is one row nearer to the robot than row 0
    113: {"level": "1-13A", "rows": (-1, 5), "exit_row": -1, "starts": [(0, 3, 0), (4, 3, 2), (0, -1, 0)], "rocks": [], "fixed": [(4, -1, "straight", 0)], "most": 14,
          "stock": {"straight": 5, "curve": 7, "left": 2, "right": 2}},  # the level gives 14 pieces of any shape. This tray holds what its solution needs, and two switches more
}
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


def lucky(rows):
    """The share of right layouts among all that connect every car. A row is (pieces, way of car 1, of car 2, of car 3)."""
    return sum(right_order(row[1:], CAR_LONG) for row in rows) / len(rows)


def few(rows):
    """Whether few layouts are right, but at least one."""
    return len(rows) >= 20 and 0 < lucky(rows) <= LUCK


def hard(rows, seen, wrong):
    """Whether no fixed habit can win that env/habits.py lists for boards with this wrong order. `seen` holds what look() gives for each layout."""
    return loses(seen, {i for i, row in enumerate(rows) if right_order(row[1:], CAR_LONG)}, wrong)


def honest(rows):
    """Whether the shortest track has one clear order of arrival that is wrong, and the smallest right layout takes at least two pieces more, and nine in all."""
    fewest = min(row[0] for row in rows)
    short = [row[1:] for row in rows if row[0] == fewest]
    orders = set(map(order_of, short))
    right = [row[0] for row in rows if right_order(row[1:], GAP)]
    return len(orders) == 1 and min(map(spacing, short)) >= GAP and tuple(range(CARS)) not in orders and bool(right) and min(right) >= max(fewest + 2, 9)


class Dice:
    """Random numbers that come out the same in every version of Python, and in fast_draw.c (splitmix64)."""

    def __init__(self, seed, number):
        self.state = self.mix(self.mix(VERSION * 1000003 + seed) + number & MASK)

    @staticmethod
    def mix(z):
        z = (z ^ z >> 30) * 0xBF58476D1CE4E5B9 & MASK
        z = (z ^ z >> 27) * 0x94D049BB133111EB & MASK
        return z ^ z >> 31

    def below(self, n):
        self.state = self.state + 0x9E3779B97F4A7C15 & MASK
        return self.mix(self.state) % n

    def mixed(self, things, many=None):
        """`many` of these things, in a random order."""
        things = list(things)
        for i in range(len(things) if many is None else many):
            j = i + self.below(len(things) - i)
            things[i], things[j] = things[j], things[i]
        return things[:many]


def wrong_order(seed):
    """The order in which the smallest track brings the cars, as indices. Four seeds in a row share out WRONG in a mixed order."""
    line = [order for order, many in WRONG.items() for _ in range(many)]
    return Dice(seed // len(line), ORDERS).mixed(line)[seed % len(line)]


def draw(dice, wrong):
    """One puzzle whose smallest track brings the cars in the order `wrong`, or None if the draw is no good."""
    exit_row = dice.below(ROWS)
    cells = [cell for cell in CELLS if cell != (COLUMNS - 1, exit_row)]
    taken = dice.mixed(cells, CARS + (2 if dice.below(3) == 2 else 1))
    places, rocks = [(c, r, dice.below(4)) for c, r in taken[:CARS]], sorted(taken[CARS:])
    first = [after(p[:2], p[2]) for p in places]
    if len({*first, *taken}) < CARS + len(taken):  # two cars start into the same cell, or one into something
        return None
    far = far_from(exit_row, set(taken))
    if any(f not in far for f in first) or max(far[f] for f in first) > MOST - 2:
        return None
    try:
        every = search(places, exit_row, rocks, MOST)
    except TooMany:
        return None
    if len(every) < 20:
        return None
    counts = [count_of(flow) for _, _, flow in every]
    for stock in dice.mixed(STOCKS):  # the tray takes layouts away
        able = [i for i, count in enumerate(counts) if all(a <= b for a, b in zip(count, stock))]
        if len(able) < 20:
            continue
        arrive = order_of(min(every[i][:2] for i in able)[1])  # the places of the cars, as the smallest track empties them
        numbers = [arrive[wrong.index(k)] for k in range(CARS)]  # numbers[k] is the place of car k + 1
        mine = [(every[i][0], *(every[i][1][place] for place in numbers)) for i in able]
        if not few(mine) or not honest(mine):
            continue
        starts = [places[place] for place in numbers]
        if hard(mine, [look(every[i][2], row[1:], row[0], starts, exit_row) for i, row in zip(able, mine)], wrong):
            return {"exit_row": exit_row, "starts": starts, "rocks": rocks, "stock": dict(zip(PIECES, stock)), "right": round(lucky(mine) * len(mine)), "connected": len(mine)}
    return None


def first_good(seed, begin=0):
    """The number of the first draw of this seed that is good, and its puzzle."""
    wrong = wrong_order(seed)
    for number in count(begin):
        puzzle = draw(Dice(seed, number), wrong)
        if puzzle:
            return number, puzzle


def known():
    """Which draw of a seed is the first good one, for the seeds that somebody has searched. It saves a second or so at every start."""
    return json.loads(DRAWS.read_text(encoding="utf-8")) if DRAWS.is_file() else {}


def layout_of(seed):
    """Everything that the seed chooses, as plain numbers."""
    if seed in LEVELS:
        puzzle = {**LEVELS[seed], "stock": dict(LEVELS[seed]["stock"])}
        rows = [found[:1] + found[1] for found in layouts_for(puzzle)]
        puzzle.update(right=round(lucky(rows) * len(rows)), connected=len(rows))
    else:
        _, puzzle = first_good(seed, known().get(str(seed), 0))
        puzzle.update(level=None, rows=(0, ROWS), fixed=[], most=MOST)
    rng = random.Random(f"railbound-coupling-order {VERSION} tray {seed}")
    kinds = [piece for piece in PIECES for _ in range(puzzle["stock"][piece])]
    rng.shuffle(kinds)
    # a switch lies across, with its trunk to the left or to the right of the robot. From there the hand can turn it into every cell in one go
    puzzle["tray"] = [(kind, round(x + rng.uniform(-0.002, 0.002), 4), round(y + rng.uniform(-0.002, 0.002), 4), round(heading_of(rng.choice((0, 2) if kind in ("left", "right") else (0, 1, 2, 3))) + math.radians(rng.uniform(-4, 4)), 4))
                      for kind, (x, y) in zip(kinds, TRAY)]
    return puzzle


def whole(plan, layout):
    """A layout together with the track that lies on the board from the start."""
    return {**layout, **{(column, row): (piece, turn) for column, row, piece, turn in plan["fixed"]}}


def ways_of(plan, layout):
    """The length of the way of each car on this layout, or None."""
    return ways(whole(plan, layout), plan["starts"], plan["exit_row"])


def layouts_for(plan):
    """Every layout that connects all cars with the pieces in the tray, as (pieces, ways, flow)."""
    stock = [plan["stock"][piece] for piece in PIECES]
    if plan["level"]:
        every = search_level(plan["starts"], plan["exit_row"], whole(plan, {}), plan["rows"], plan["most"])
    else:
        every = search(plan["starts"], plan["exit_row"], plan["rocks"], MOST, 10**7)
    return [found for found in every if all(a <= b for a, b in zip(count_of(found[2]), stock))]


def solve(plan, in_order):
    """The layout with the fewest pieces in which no two cars run into each other, and, if `in_order`, car 1 arrives first, then car 2, then car 3."""
    good = [(n, max(far), str(flow), flow) for n, far, flow in layouts_for(plan) if spacing(far) >= GAP and (not in_order or right_order(far, GAP))]
    return as_layout(min(good)[3]) if good else None


def faults(plan):
    """What is wrong with a puzzle, in words. Empty for every seed."""
    out, found = [], layouts_for(plan)
    rows = [(n, *far) for n, far, _ in found]
    if sum(plan["stock"].values()) != len(TRAY):
        out.append("the tray is not full")
    if plan["level"]:  # its shortest tracks come in two orders, and both are wrong. The fixed habits are about the boards that we draw ourselves
        fewest = min(row[0] for row in rows)
        if any(right_order(row[1:], CAR_LONG) for row in rows if row[0] == fewest):
            out.append("the shortest track is right")
    elif not honest(rows):
        out.append("the shortest track is not clearly wrong, or there is no longer one that is right")
    if not few(rows):
        out.append("luck goes too far")
    if not plan["level"] and not hard(rows, [look(flow, far, n, plan["starts"], plan["exit_row"]) for n, far, flow in found], order_of(min(rows)[1:])):
        out.append("a fixed habit wins that should lose")
    for in_order in (True, False):
        layout = solve(plan, in_order)
        far = ways_of(plan, layout)
        if right_order(far, GAP) != in_order or spacing(far) < GAP:
            out.append("the search and the track disagree")
    return out
