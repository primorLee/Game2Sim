"""The map: a hall, a doorway one cell wide, and a storeroom behind it. Cells only, no simulator.

The doorway is one storage place. The other three are at the ends of the three aisles behind it, and their crates already stand in the
aisles. A crate in the doorway shuts the storeroom, so it has to come last. The frame at the inner end of the doorway lets the robot
through and no crate. A sliding door on the side of the hall is shut at the start.
"""

import heapq
import random
from collections import namedtuple

DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))
HALL = (5, 5)  # cells along x and y

HANDLES = ((1, 0), (-1, 0))  # where a crate can be pulled to when it has handles: they are on the two faces along x

Level = namedtuple("Level", "free places crates man frame slide")  # places[0] is the doorway, crates[0] starts in the hall. slide: the door opens toward +y or -y
Move = namedtuple("Move", "kind crate direction")  # kind: walk, push, or pull


def make(seed):
    """The level of a seed. The seed moves the doorway, the lengths of the aisles, the crates, the robot, and the way the door slides."""
    draw = random.Random(seed)
    wide, deep = HALL
    door = (wide, draw.randrange(1, deep - 1))
    cross = (wide + 1, door[1])  # where the three aisles meet
    free = {(x, y) for x in range(wide) for y in range(deep)} | {door, cross}
    places, inside = [door], []
    for dx, dy in draw.sample(((1, 0), (0, 1), (0, -1)), 3):
        length = draw.choice((2, 3))
        aisle = [(cross[0] + dx * i, cross[1] + dy * i) for i in range(1, length + 1)]
        free |= set(aisle)
        places.append(aisle[-1])
        inside.append(draw.choice(aisle[:-1]))
    middle = [(x, y) for x in range(1, wide - 1) for y in range(1, deep - 1)]
    draw.shuffle(middle)
    return Level(frozenset(free), tuple(places), (middle[0], *inside), middle[1], frozenset((door, cross)), draw.choice((1, -1)))


def shut(level):
    """The same level while its door is shut: nobody gets into the doorway."""
    return level._replace(free=level.free - {level.places[0]})


def way(level, crates, man, to):
    """The fewest steps to one of the cells `to`, without touching a crate. None when there is no way."""
    line, came = [man], {man: None}
    for cell in line:
        if cell in to:
            steps = []
            while came[cell]:
                direction, cell = came[cell]
                steps.append(Move("walk", None, direction))
            return steps[::-1]
        for dx, dy in DIRECTIONS:
            ahead = (cell[0] + dx, cell[1] + dy)
            if ahead in level.free and ahead not in crates and ahead not in came:
                came[ahead] = ((dx, dy), cell)
                line.append(ahead)
    return None


def before_door(level):
    """The cells from which the robot goes to the handle of the door."""
    x, y = level.places[0]
    return {(x - 2, y), (x - 1, y + 1), (x - 1, y - 1)}


def in_the_way(level, crates):
    """Whether a crate stands where the robot works at the door: in front of its handle, or where the robot ends. Takes cells and meters."""
    x, y = level.places[0]
    return any(abs(a - (x - 1)) < 0.8 and -0.65 < (b - y) * level.slide < 1.65 for a, b in crates)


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
