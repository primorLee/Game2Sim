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
from collections import Counter, deque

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


def needs(layout):
    """How many of each piece a layout takes. A layout maps cells to (piece, turn)."""
    return Counter(piece for piece, _ in layout.values())


def fits(layout, stock):
    return all(count <= stock.get(piece, 0) for piece, count in needs(layout).items())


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


def every_layout(starts, exit_row, rocks, most, limit=60000):
    """All layouts of at most `most` pieces in which every piece is used and every car gets to the station.

    Each one comes once. Cars only merge, and never cross or turn back. Returns None if the search would take more than `limit` steps.
    """
    blocked = set(rocks) | {start[:2] for start in starts}
    far = far_from(exit_row, blocked)
    flow, found, steps = {}, [], [0]  # cell: [out, [ins], car]

    def enter(i, cell, heading, left):
        steps[0] += 1
        if steps[0] > limit:
            raise OverflowError
        if cell == (COLUMNS, exit_row):
            if heading == 0:
                begin(i + 1, left)
            return
        here = flow.get(cell)
        if here:
            out, ins, owner = here
            if owner != i and len(ins) == 1 and piece_for(out, (ins[0], heading)):
                ins.append(heading)
                begin(i + 1, left)
                ins.pop()
            return
        if cell not in far or left < (far[cell] if not i else 1):
            return
        for out in (heading, (heading + 1) % 4, (heading + 3) % 4):
            flow[cell] = [out, [heading], i]
            enter(i, after(cell, out), out, left - 1)
            del flow[cell]

    def begin(i, left):
        if i == len(starts):
            found.append({cell: piece_for(out, tuple(ins)) for cell, (out, ins, _) in flow.items()})
        else:
            enter(i, after(starts[i][:2], starts[i][2]), starts[i][2], left)

    try:
        begin(0, most)
    except OverflowError:
        return None
    return found


def best(layouts, starts, exit_row, gap, in_order):
    """The layout with the fewest pieces in which no two cars run into each other, and, if `in_order`, car 1 arrives first, car 2 second, and so on."""
    good = []
    for layout in layouts:
        lengths = ways(layout, starts, exit_row)
        if spacing(lengths) >= gap and (not in_order or order_of(lengths) == tuple(range(len(starts)))):
            good.append((len(layout), max(lengths), sorted(layout.items()), layout))
    return min(good)[3] if good else None
