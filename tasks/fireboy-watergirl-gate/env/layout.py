"""Where everything stands. A seed gives one layout, and nothing here needs a simulator.

Two rooms lie side by side. The wall between them stands at x = 0 and has one gate. The near room is at x < 0.
One robot, the crosser, goes through first. The other one, the holder, has the near button on its side of the room.
Units are meters and radians.
"""

import heapq
import math
import random

VERSION = 1  # raise it when an old seed gives another layout than before

HALF_X, HALF_Y = 3.8, 2.4  # inner size of both rooms together
WALL, WALL_HIGH = 0.12, 1.75  # higher than the arm can reach over
GATE_WIDE, GATE_THICK = 0.90, 0.06
POST, POST_HIGH = 0.16, 0.25  # a pedestal for a gem
STAND, STAND_HIGH = 0.14, 0.45  # the post of a button
REACH = 0.58  # from the middle of the base to what the hand works on
ROBOT_R = 0.345  # the circle that holds the base, the bin, and the drawn-in arm
CLEAR = 0.40  # how far the middle of a robot stays away from everything on its way
EXIT = 0.60  # side of the square in front of each exit
NEAR_BUTTON_MIN = 2.6  # from the near button to the gate, so that nobody presses it and still gets through
COLOURS = ("red", "blue")


def layout_of(seed):
    """Draws layouts until one has no fault. The draws are part of the seed, so the same seed gives the same layout."""
    dice = random.Random(f"gate-{VERSION}-{seed}")
    for _ in range(200):
        plan = draw(dice)
        if not faults(plan):
            return plan
    raise ValueError(f"seed {seed} gives no layout without a fault")


def draw(dice):
    between = lambda low, high: round(dice.uniform(low, high), 3)
    side = dice.choice((-1, 1))  # the holder works at y > 0 or at y < 0, and the crosser on the other side
    holder = dice.choice(COLOURS)
    crosser = COLOURS[1 - COLOURS.index(holder)]
    gate = between(-0.5, 0.5)
    edge, back = HALF_Y - 0.20, HALF_X - 0.20
    on_side = lambda s, low, high: (between(low, high), s * edge, s * math.pi / 2)
    on_back = lambda s, low, high: (-back, round(s * between(low, high), 3), math.pi)
    first = on_side(-side, -3.1, -1.6) if dice.random() < 0.5 else on_back(-side, 0.5, 1.3)
    return {
        "holder": holder, "crosser": crosser, "side": side, "gate_y": gate, "pocket": dice.choice((-1, 1)),
        # a thing to reach for: x, y, and the heading of a robot that faces it
        "buttons": {"near": on_side(side, -3.3, -2.2), "far": on_side(-side, 1.3, 2.1)},
        "gems": {
            f"{holder}_near": on_back(side, 0.5, 1.1), f"{holder}_far": on_side(side, 1.3, 3.1),
            f"{crosser}_near": first, f"{crosser}_far": on_side(-side, 2.9, 3.3),
        },
        "exits": {holder: (3.2, round(side * between(0.5, 0.9), 3)), crosser: (3.2, round(-side * between(0.5, 0.9), 3))},
        "starts": {
            holder: (between(-2.4, -1.5), round(side * between(0.6, 1.2), 3), between(-3.1, 3.1)),
            crosser: (between(-2.0, -1.1), round(-side * between(0.6, 1.2), 3), between(-3.1, 3.1)),
        },
    }


def stand_for(thing):
    """Where the middle of the base stands to work on a thing, and its heading."""
    x, y, heading = thing
    return x - REACH * math.cos(heading), y - REACH * math.sin(heading), heading


def boxes(plan):
    """Everything that stands on the floor, as (name, x, y, half size)."""
    return [(name, x, y, POST / 2) for name, (x, y, _) in plan["gems"].items()] + [
        (name + " button", x, y, STAND / 2) for name, (x, y, _) in plan["buttons"].items()]


def gap(x, y, box):
    _, bx, by, half = box
    return math.hypot(max(0.0, abs(x - bx) - half), max(0.0, abs(y - by) - half))


def free(plan, x, y, clear=CLEAR, others=()):
    """Whether the middle of a robot may be here. `others` are the middles of other robots."""
    room = min(HALF_X - abs(x), HALF_Y - abs(y), abs(x) - WALL / 2)
    return (room >= clear and all(gap(x, y, box) >= clear for box in boxes(plan))
            and all(math.hypot(x - a, y - b) >= 2 * ROBOT_R + 0.04 for a, b in others))


def way(plan, start, goal, others=(), cell=0.1):
    """The corners of a way inside one room, or None. A* on a grid, then every corner that is not needed is left out."""
    if start[0] * goal[0] < 0:
        return None
    grid = lambda p: (round(p[0] / cell), round(p[1] / cell))
    begin, end = grid(start), grid(goal)
    good = {}

    def ok(at):
        if at not in good:
            good[at] = free(plan, at[0] * cell, at[1] * cell, others=others)
        return good[at]

    far = lambda at: math.dist(at, end)
    heap, cost, back = [(far(begin), begin)], {begin: 0.0}, {begin: None}
    while heap:
        _, at = heapq.heappop(heap)
        if at == end:
            break
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                new = (at[0] + dx, at[1] + dy)
                # the start and the goal may lie closer to a thing than the way does
                if (dx or dy) and (ok(new) or max(abs(new[0] - end[0]), abs(new[1] - end[1])) <= 1 or max(abs(new[0] - begin[0]), abs(new[1] - begin[1])) <= 1):
                    price = cost[at] + math.hypot(dx, dy)
                    if price < cost.get(new, math.inf) - 1e-9:
                        cost[new], back[new] = price, at
                        heapq.heappush(heap, (price + far(new), new))
    else:
        return None
    corners, at = [tuple(goal[:2])], back[end]
    while at is not None and back[at] is not None:
        corners.append((at[0] * cell, at[1] * cell))
        at = back[at]
    corners = [tuple(start[:2])] + corners[::-1]
    short, here = [corners[0]], 0
    while here < len(corners) - 1:
        there = len(corners) - 1
        while there > here + 1 and not straight(plan, corners[here], corners[there], others):
            there -= 1
        short.append(corners[there])
        here = there
    return short[1:]


def straight(plan, a, b, others=()):
    steps = max(1, math.ceil(math.dist(a, b) / 0.05))
    points = [(a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps) for i in range(1, steps)]
    return all(free(plan, *p, others=others) for p in points)


def length(start, corners):
    return sum(math.dist(a, b) for a, b in zip([start[:2], *corners], corners))


def faults(plan, gate_wide=GATE_WIDE):
    """What is wrong with a layout, in words. tests/test_layout.py breaks a good layout in each of these ways."""
    wrong = []
    if gate_wide < 2 * ROBOT_R + 0.15:
        wrong.append("the gate is too narrow")
    if abs(plan["gate_y"]) + GATE_WIDE / 2 + CLEAR > HALF_Y or abs(plan["gate_y"] + plan["pocket"] * GATE_WIDE) + GATE_WIDE / 2 > HALF_Y:
        wrong.append("the gate does not fit into the wall")
    things = boxes(plan)
    for at, one in enumerate(things):
        if any(max(abs(one[1] - two[1]), abs(one[2] - two[2])) < one[3] + two[3] + 0.20 for two in things[at + 1:]):
            wrong.append(f"{one[0]} stands too close to another thing")
    for name, (x, y, _) in list(plan["gems"].items()) + [(n + " button", b) for n, b in plan["buttons"].items()]:
        if (x < 0) != ("near" in name):
            wrong.append(f"{name} is in the wrong room")
    gate = (0.0, plan["gate_y"])
    if math.dist(plan["buttons"]["near"][:2], gate) < NEAR_BUTTON_MIN:
        wrong.append("the near button is so close to the gate that one robot could do both")
    (ax, ay, _), (bx, by, _) = plan["starts"].values()
    if math.hypot(ax - bx, ay - by) < 2 * ROBOT_R + 0.2:
        wrong.append("the robots start in each other's way")
    for robot in COLOURS:
        here = plan["starts"][robot]
        if here[0] > 0 or not free(plan, *here[:2]):
            wrong.append(f"the {robot} robot starts inside something")
        stops = [("its near gem", stand_for(plan["gems"][f"{robot}_near"]))]
        stops += [("the near button", stand_for(plan["buttons"]["near"]))] if robot == plan["holder"] else []
        stops += [("the gate", (-0.8, plan["gate_y"]))]
        second = [("the far button", stand_for(plan["buttons"]["far"]))] if robot == plan["crosser"] else []
        second += [("its far gem", stand_for(plan["gems"][f"{robot}_far"])), ("its exit", plan["exits"][robot])]
        for at, leg in ((here, stops), ((0.8, plan["gate_y"]), second)):
            for what, to in leg:
                if at is None or not free(plan, *to[:2], clear=ROBOT_R + 0.02) or way(plan, at, to) is None:
                    wrong.append(f"the {robot} robot cannot get to {what}")
                    break
                at = to
    (ax, ay), (bx, by) = plan["exits"].values()
    if math.hypot(ax - bx, ay - by) < 2 * ROBOT_R + 0.2:
        wrong.append("the exits are so close that the robots touch")
    return wrong
