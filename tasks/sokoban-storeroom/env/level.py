"""The map: a hall, a doorway one cell wide, and a storeroom behind it. Cells only, no simulator.

The doorway is one storage place. The other places are at the ends of the aisle behind it, and their crates already stand in the
aisle. A crate in the doorway shuts the storeroom, so it has to come last. The frame at the inner end of the doorway lets the robot
through and no crate.
"""

import heapq
import random
from collections import namedtuple

DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))
HALL = (5, 5)  # cells along x and y

HANDLES = ((1, 0), (-1, 0))  # where a crate can be pulled to when it has handles: they are on the two faces along x

Level = namedtuple("Level", "free places crates man frame")  # places[0] is the doorway, crates[0] starts in the hall
Move = namedtuple("Move", "kind crate direction")  # kind: walk, push, or pull


def make(seed, crates=2):
    """The level of a seed. The seed moves the doorway, the length of the aisle, the crates, and the robot."""
    if crates not in (2, 3):
        raise ValueError("the aisle has two ends, so a level has two or three crates")
    draw = random.Random(seed)
    wide, deep = HALL
    door = (wide, draw.randrange(1, deep - 1))
    side = draw.choice((1, -1))
    free = {(x, y) for x in range(wide) for y in range(deep)} | {door, (wide + 1, door[1])}
    places, inside = [door], []
    for end in (side, -side)[:crates - 1]:
        length = draw.choice((2, 3))
        free |= {(wide + 1, door[1] + end * i) for i in range(1, length + 1)}
        places.append((wide + 1, door[1] + end * length))
        inside.append((wide + 1, door[1] + end * draw.randrange(1, length)))
    middle = [(x, y) for x in range(1, wide - 1) for y in range(1, deep - 1)]
    draw.shuffle(middle)
    return Level(frozenset(free), tuple(places), (middle[0], *inside), middle[1], frozenset((door, (wide + 1, door[1]))))


def moves(level, crates, man, pull=()):
    """Every legal move: what it is, and the crates and the man after it. A crate behind the man may come along in the directions of pull."""
    for dx, dy in DIRECTIONS:
        ahead, behind = (man[0] + dx, man[1] + dy), (man[0] - dx, man[1] - dy)
        if ahead not in level.free:
            continue
        if ahead in crates:
            beyond, which = (ahead[0] + dx, ahead[1] + dy), crates.index(ahead)
            if beyond in level.free and beyond not in crates and {ahead, beyond} != level.frame:
                yield Move("push", which, (dx, dy)), moved(crates, which, beyond), ahead
            continue
        yield Move("walk", None, (dx, dy)), crates, ahead
        if (dx, dy) in pull and behind in crates and {behind, man} != level.frame:
            which = crates.index(behind)
            yield Move("pull", which, (dx, dy)), moved(crates, which, man), ahead


def moved(crates, which, cell):
    return crates[:which] + (cell,) + crates[which + 1:]


def search(level, crates, man, places, pull=()):
    """The moves with the fewest pushes and pulls, and among those the fewest steps, after which a crate stands on each of the places.
    None when no moves do it. Counting steps alone would push a crate out of the way where a walk around it is a little longer."""
    start, goal = (crates, man), set(places)
    best, came, line, order = {start: (0, 0)}, {start: None}, [(0, 0, 0, start)], 0
    while line:
        shoved, steps, _, state = heapq.heappop(line)
        if (shoved, steps) > best[state]:
            continue
        if goal <= set(state[0]):
            way = []
            while came[state]:
                move, state = came[state]
                way.append(move)
            return way[::-1]
        for move, *after in moves(level, *state, pull):
            after, cost = tuple(after), (shoved + (move.kind != "walk"), steps + 1)
            if after not in best or cost < best[after]:
                best[after], came[after] = cost, (move, state)
                order += 1
                heapq.heappush(line, (*cost, order, after))
    return None
