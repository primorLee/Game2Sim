"""The puzzle without any physics: cells, pieces of track, the way each car takes, and a search for layouts that connect every car.

A cell is (column, row). Columns count toward the station, and the station track begins right after the last column. Headings are 0 toward
the station, 1 toward higher rows (away from the robot), 2 back, and 3 toward lower rows. Lengths count in cells.

A piece lies in a cell with a turn of 0 to 3 quarters. With turn 0
  straight   joins the sides 2 and 0. Its house stands on side 1
  curve      joins the sides 2 and 3. Its house stands in the corner between 0 and 1
  left       joins 2 and 1 into 0: a car from side 1 merges into the straight track. Its house stands on side 3
  right      joins 2 and 3 into 0. Its house stands on side 1
"""

import math
from collections import deque

COLUMNS, ROWS = 5, 4
STEP = ((1, 0), (0, 1), (-1, 0), (0, -1))
STRAIGHT, CURVE = 1.0, math.pi / 4  # the length of the way through a cell, in cells
PIECES = ("straight", "curve", "left", "right")


def after(cell, heading):
    return cell[0] + STEP[heading][0], cell[1] + STEP[heading][1]


def piece_for(out, ins):
    """The piece and its turn for a cell that cars leave with the heading `out` and enter with the headings `ins`. None if there is none."""
    if len(ins) == 1:
        if ins[0] == out:
            return "straight", out
        sides = {(ins[0] + 2) % 4, out}
        return next(("curve", turn) for turn in range(4) if sides == {(2 + turn) % 4, (3 + turn) % 4})
    if len(ins) == 2 and out in ins and ins[0] != ins[1]:
        branch = (ins[0] + ins[1] - out + 2) % 4  # the side from which the other track comes
        return {(out + 1) % 4: ("left", out), (out + 3) % 4: ("right", out)}.get(branch)
    return None


def joins(piece, turn):
    """The sides that a piece connects, as a map from the heading of a car that enters to the heading with which it leaves."""
    if piece == "straight":
        ways = {0: 0, 2: 2}
    elif piece == "curve":
        ways = {0: 3, 1: 2}
    else:  # a car that comes up the trunk would take the curve, as in the game. No layout here uses that
        ways = {0: 0, 3: 0, 2: 1} if piece == "left" else {0: 0, 1: 0, 2: 3}
    return {(a + turn) % 4: (b + turn) % 4 for a, b in ways.items()}


def way(layout, start, exit_row):
    """Follows the track from a start (column, row, heading). Returns the length to the station, or None if the car leaves the track."""
    cell, heading = after(start[:2], start[2]), start[2]
    length, seen = 0.5, set()
    while (cell, heading) not in seen:
        if cell == (COLUMNS, exit_row) and heading == 0:
            return length
        seen.add((cell, heading))
        out = joins(*layout[cell]).get(heading) if cell in layout else None
        if out is None:
            return None
        length += STRAIGHT if out == heading else CURVE
        cell, heading = after(cell, out), out
    return None


def ways(layout, starts, exit_row):
    return [way(layout, start, exit_row) for start in starts]


def order_of(lengths):
    """The cars in the order in which they arrive, by index. They start together and run equally fast, so the shorter way is there first."""
    return tuple(sorted(range(len(lengths)), key=lambda i: lengths[i]))


def spacing(lengths):
    """The smallest distance between two cars that follow each other, in cells."""
    row = sorted(lengths)
    return min(b - a for a, b in zip(row, row[1:]))


def far_from(exit_row, blocked):
    """For every free cell the number of pieces that the shortest track from it to the station takes."""
    goal = (COLUMNS - 1, exit_row)
    far = {} if goal in blocked else {goal: 1}
    line = deque(far)
    while line:
        cell = line.popleft()
        for heading in range(4):
            to = after(cell, heading)
            if 0 <= to[0] < COLUMNS and 0 <= to[1] < ROWS and to not in blocked and to not in far:
                far[to] = far[cell] + 1
                line.append(to)
    return far


CELLS = [(c, r) for r in range(ROWS) for c in range(COLUMNS)]
NUMBER = {cell: k for k, cell in enumerate(CELLS)}
NEXT = [[NUMBER.get(after(cell, heading), -1) for heading in range(4)] for cell in CELLS]  # the cell that follows, and -1 beside the board
TURNS = [(h, (h + 1) % 4, (h + 3) % 4) for h in range(4)]


class TooMany(Exception):
    """The search would take longer than we want to wait."""


def search(starts, exit_row, rocks, most, limit=60000):
    """All layouts of at most `most` pieces in which every piece is used and every car gets to the station, each of them once.

    A layout comes as (pieces, ways, flow): how many pieces it has, how long the way of each car is, and for every cell the heading with which
    cars leave it and the one or two headings with which they enter, or None. Cars only merge, and never cross or turn back.
    """
    blocked = set(rocks) | {start[:2] for start in starts}
    near = far_from(exit_row, blocked)
    far = [near.get(cell, 99) for cell in CELLS]
    door, count = NUMBER[COLUMNS - 1, exit_row], len(starts)
    flow, owner, run_out = [None] * len(CELLS), [-1] * len(CELLS), [0.0] * len(CELLS)
    found, total, steps = [], [0.0] * count, 0

    def enter(i, k, heading, left, run):
        nonlocal steps
        steps += 1
        if steps > limit:
            raise TooMany
        if k < 0:
            return
        here = flow[k]
        if here:
            who = owner[k]
            if who != i and len(here) == 2:
                out, first = here
                if out != first and out == heading or out == first and (heading - out) % 2:  # one comes straight and one from the side
                    flow[k] = (out, first, heading)
                    total[i] = run + (STRAIGHT if heading == out else CURVE) + total[who] - run_out[k]
                    begin(i + 1, left)
                    flow[k] = here
            return
        if left < (1 if i else far[k]) or far[k] == 99:
            return
        owner[k] = i
        for out in TURNS[heading]:
            length = run + (STRAIGHT if out == heading else CURVE)
            flow[k] = (out, heading)
            run_out[k] = length
            if k == door and out == 0:
                total[i] = length
                begin(i + 1, left - 1)
            else:
                enter(i, NEXT[k][out], out, left - 1, length)
        flow[k] = None
        owner[k] = -1

    def begin(i, left):
        if i == count:
            found.append((most - left, tuple(total), tuple(flow)))
        else:
            column, row, heading = starts[i]
            enter(i, NEXT[NUMBER[column, row]][heading], heading, left, 0.5)

    begin(0, most)
    return found


def search_level(starts, exit_row, fixed, rows, most, limit=3_000_000):
    """What `search` does, for a level of the game: the board may have other rows, and some track lies there from the start and belongs to no count.

    `rows` is (lowest, one above the highest). `fixed` maps cells to (piece, turn). Here the flow is a map from cells to headings, without the fixed cells.
    """
    found, total, flow, steps, blocked = [], [0.0] * len(starts), {}, 0, {start[:2] for start in starts}

    def enter(i, cell, heading, left, run, mine):
        nonlocal steps
        steps += 1
        if steps > limit:
            raise TooMany
        if cell == (COLUMNS, exit_row) and heading == 0:
            total[i] = run
            begin(i + 1, left)
            return
        if not (0 <= cell[0] < COLUMNS and rows[0] <= cell[1] < rows[1]) or cell in blocked or cell in mine:
            return
        on = lambda out, left: enter(i, after(cell, out), out, left, run + (STRAIGHT if out == heading else CURVE), mine | {cell})
        if cell in fixed:
            if (out := joins(*fixed[cell]).get(heading)) is not None:
                on(out, left)
        elif cell in flow:
            out, *ins = here = flow[cell]
            if heading in ins:
                on(out, left)
            elif len(ins) == 1 and heading != (out + 2) % 4 and piece_for(out, (*ins, heading)):
                flow[cell] = (*here, heading)
                on(out, left)
                flow[cell] = here
        elif left:
            for out in TURNS[heading]:
                flow[cell] = (out, heading)
                on(out, left - 1)
                del flow[cell]

    def begin(i, left):
        if i == len(starts):
            found.append((most - left, tuple(total), dict(sorted(flow.items()))))
        else:
            column, row, heading = starts[i]
            enter(i, after((column, row), heading), heading, left, 0.5, frozenset())

    begin(0, most)
    return found


def as_layout(flow):
    """A layout as a map from cells to (piece, turn)."""
    return {cell: piece_for(here[0], here[1:]) for cell, here in (flow.items() if isinstance(flow, dict) else zip(CELLS, flow)) if here}


def count_of(flow):
    """How many straight pieces, curves, left and right switches a layout takes."""
    straight = curve = left = right = 0
    for here in flow.values() if isinstance(flow, dict) else flow:
        if here is None:
            continue
        if len(here) == 2:
            if here[0] == here[1]:
                straight += 1
            else:
                curve += 1
        else:
            out, a, b = here
            side = (a if b == out else b) - out
            if side % 4 == 3:  # it comes from the left side of the trunk and runs toward the right
                left += 1
            else:
                right += 1
    return straight, curve, left, right
