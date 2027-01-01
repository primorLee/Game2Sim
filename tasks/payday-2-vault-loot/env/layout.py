"""One level of an original night-deposit branch. No simulator or numerical packages."""

from __future__ import annotations

import math
import random
from collections import deque

from env.fixtures import DECK_Z, HEIGHT, LENGTH, PIVOT_Z, TABLE_Z, WIDTH, handle
from env.robot import stand
from env.security import EYE_Z, PERIOD, TARGET_Z, beat, ray_hits

LENGTH_BANK, HALF, CEILING = 15.8, 3.8, 3.8
DIVIDER = (3.98, -2.06, -1.91, 9.43)
PORTAL_X = 11.4
SHUTTER_X, POCKET = 11.87, 0.67
BAY_X, DECK_HALF = 1.84, 0.875
VAN_X = BAY_X - 0.225
COVER_X = (4.895, 7.115, 9.09)
PATROL = ((5.86, 1.44), (8.36, 1.44), (8.36, 2.05), (5.86, 2.05))
GATE = (6.36, -3.8, -2.06)


def layout_for(seed):
    rng = random.Random(seed)
    m = rng.choice((-1, 1))
    side = rng.choice((-1, 1))
    door = -1.105 + rng.uniform(-0.033, 0.033)
    dock = -2.02 + rng.uniform(-0.10, 0.10)
    offset = rng.uniform(-0.24, 0.24)
    table_x = 14.25 + rng.uniform(-0.10, 0.17)
    tables = [(table_x, m * (offset - 1.16)), (table_x, m * (offset + 0.49))]
    marks = [
        (x, y + m * (i * 0.55 + rng.uniform(-0.035, 0.035)))
        for (x, y), slots in zip(tables, ((-1, 0, 1), (0, 1)))
        for i in slots
    ]
    posts = [
        (x + rng.uniform(-0.035, 0.035), m * rng.uniform(0.157, 0.205), rng.uniform(1.18, 1.25)) for x in COVER_X
    ]
    direction = rng.choice((-1, 1))
    route = [(x, m * y) for x, y in PATROL[::direction]]
    period = beat(route)
    # The taught floor marks are independent of how precisely the bag was set down.
    # A separate stream keeps a change to a handling tolerance out of the patrol.
    placement = random.Random(0xD0C0 + seed)
    bags = [(x + placement.uniform(-0.0004, 0.0004), y + placement.uniform(-0.0004, 0.0004)) for x, y in marks]
    return {
        "pick_stands": [stand(x, y, 0.0) for x, y in marks],
        "mirror": m,
        "door_y": m * door,
        "door_width": rng.uniform(1.62, 1.71),
        "van_y": m * dock,
        "spawn": (3.03, m * door, 0),
        "escape": (3.04, m * dock),
        "tables": tables,
        "bags": bags,
        "pillars": posts,
        "lever_side": side,
        "pivot": (11.175, m * (door + side * 1.33), PIVOT_Z),
        "laser": (GATE[0], *sorted((m * GATE[1], m * GATE[2]))),
        "patrol": route,
        "direction": direction,
        "guard_period": period,
        "guard_phase": rng.uniform(0, period),
        "camera": (6.15, 2.42 * m, 2.78),
        "cctv_phase": rng.uniform(0, PERIOD),
    }


def bounds(x, y, dx, dy, z1=CEILING, z0=0.0):
    return (x - dx / 2, y - dy / 2, z0, x + dx / 2, y + dy / 2, z1)


def walls(l):
    """Actual steel or stone solids, in the same coordinates used for light rays."""
    m, door, half = l["mirror"], l["door_y"], l["door_width"] / 2
    for i, (x, y, w) in enumerate(l["pillars"]):
        yield f"pillar_{i}", bounds(x, y, w, w)
    a, low, high, b = DIVIDER
    yield "service", bounds((a + b) / 2, m * (low + high) / 2, b - a, high - low)
    yield "bay_return", bounds(4.12, 1.72 * m, 0.24, 4.16)
    yield "bay_wing", bounds(4.50, m * 0.18, 0.55, 0.96)
    yield "alcove", bounds(10.24, 0.985 * m, 2.12, 0.17)
    yield "jamb_0", (11.30, -HALF, 0, 11.50, door - half, CEILING)
    yield "jamb_1", (11.30, door + half, 0, 11.50, HALF, CEILING)
    y = door - m * (half + 0.07)
    yield "strike", (11.50, y - 0.07, 0, SHUTTER_X - 0.111, y + 0.07, CEILING)
    yield "lintel", bounds(PORTAL_X, door, 0.20, l["door_width"], CEILING, 2.58)
    yield "teller", bounds(7.45, 2.973 * m, 5.72, 0.75, 1.025)
    yield "lockers", bounds(15.60, 0, 0.39, 7.58, 3.40)


def door_box(l, progress=0.0):
    return bounds(
        SHUTTER_X,
        l["door_y"] + l["mirror"] * (progress + POCKET / 2),
        0.20,
        l["door_width"] + 0.08 + POCKET,
        2.648,
        0.008,
    )


def deck(l):
    return bounds(BAY_X / 2, l["van_y"], BAY_X, 2 * DECK_HALF, DECK_Z)


def slot(l, index):
    return VAN_X, l["van_y"] + l["mirror"] * (index - 2) * 0.31


def tables(l):
    for i, (x, y) in enumerate(l["tables"]):
        yield bounds(x + 0.139, y + (0.275 * l["mirror"] if i else 0), 0.68, 1.05 if i else 1.60, TABLE_Z)


def obstacles(l):
    yield from (box for _, box in walls(l) if box[2] < 1.50)
    yield from tables(l)
    yield deck(l)


def overlap(a, b):
    return all(a[i] < b[i + 3] and b[i] < a[i + 3] for i in range(3))


def inflated(box, dx, dy):
    a, b, c, d, e, f = box
    return (a - dx, b - dy, c, d + dx, e + dy, f)


def in_plan(x, y, b):
    return b[0] <= x <= b[3] and b[1] <= y <= b[4]


def flood(l, closed):
    """10 cm grid, Ridgeback inflated by the axial half dimensions plus 3 cm.

    The laser is treated as a wall here. Even with an open door a route must
    exist that doesn't use it. Test stand poses, not points on tabletops.
    """
    x, y0, y1 = l["laser"]
    blocked = [*obstacles(l), (x - 0.02, y0, 0, x + 0.02, y1, 2.5)]
    if closed:
        blocked.append(door_box(l))
    free = {(i, j) for i in range(6, 153) for j in range(-33, 34)}
    for a, b, _, d, e, _ in blocked:
        for i in range(max(6, math.ceil((a - 0.50) * 10)), min(153, math.floor((d + 0.50) * 10) + 1)):
            for j in range(max(-33, math.ceil((b - 0.43) * 10)), min(34, math.floor((e + 0.43) * 10) + 1)):
                free.discard((i, j))
    first = grid(l["spawn"])
    reached = set()
    if first in free:
        reached.add(first)
    q = deque(reached)
    while q:
        x, y = q.popleft()
        for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if p not in reached and p in free:
                reached.add(p)
                q.append(p)
    return reached


def grid(p):
    return round(10 * p[0]), round(10 * p[1])


def faults(l):
    errors = set()
    if l["door_width"] < 1.55:
        errors.add("door_too_narrow")
    m, y = l["mirror"], l["door_y"]
    solids = tuple(obstacles(l))
    parcels = [bounds(x, y, LENGTH, WIDTH, TABLE_Z + HEIGHT, TABLE_Z) for x, y in l["bags"]]
    if (
        any(b[0] < 0 or b[1] < -HALF or b[3] > LENGTH_BANK or b[4] > HALF for b in [*solids, *parcels])
        or not 0 < l["pivot"][0] < LENGTH_BANK
        or abs(l["pivot"][1]) > HALF
    ):
        errors.add("object_out_of_bounds")
    for group in (parcels, list(tables(l)), solids[:3]):
        if any(overlap(a, b) for i, a in enumerate(group) for b in group[:i]):
            errors.add("objects_overlap")
    if any(overlap(a, b) for a in tables(l) for b in solids[:-3]):
        errors.add("objects_overlap")
    if len(l["pillars"]) < 2:
        errors.add("cover_not_blocking_sight")
    for i, (x, _, w) in enumerate(l["pillars"]):
        p = (x + 0.61 * (i - 1), y, TARGET_Z)
        if w < 1.15 or not all(
            ray_hits(eye, p, solids[i]) for eye in [l["camera"], *[(*a, EYE_Z) for a in l["patrol"]]]
        ):
            errors.add("cover_not_blocking_sight")
    points = l["patrol"]
    for a, b in zip(points, points[1:] + points[:1]):
        if any(ray_hits((*a, 0.82), (*b, 0.82), inflated(box, 0.30, 0.30)) for box in solids):
            errors.add("guard_patrol_blocked")
    x, a, b = l["laser"]
    if (
        not DIVIDER[0] < x < DIVIDER[3]
        or a > min(m * GATE[1], m * GATE[2]) + 1e-7
        or b < max(m * GATE[1], m * GATE[2]) - 1e-7
    ):
        errors.add("laser_corridor_gap")
    van = [l["escape"], *(stand(*slot(l, i), math.pi) for i in range(5)), l["spawn"]]
    for eye in [l["camera"], *[(*p, EYE_Z) for p in points]]:
        if any(not any(ray_hits(eye, (*xy[:2], TARGET_Z), box) for _, box in walls(l)) for xy in van):
            errors.add("van_in_sight")
    open_cells, locked_cells = flood(l, False), flood(l, True)
    dock = stand(*handle(l["pivot"])[:2], 0)
    targets = l["pick_stands"]
    if len(l["bags"]) != len(targets) or any(
        math.dist(stand(*bag, 0), target) > 0.004 for bag, target in zip(l["bags"], targets)
    ):
        errors.add("unreachable_objective")
    unsupported = any(
        not any(t[0] <= p[0] and p[3] <= t[3] and t[1] <= p[1] and p[4] <= t[4] for t in tables(l)) for p in parcels
    )
    if (
        unsupported
        or len(targets) != 5
        or any(grid(p) not in open_cells for p in (*targets, *van, dock))
        or grid(dock) not in locked_cells
        or any(i >= 123 for i, _ in locked_cells)
    ):
        errors.add("unreachable_objective")
    return sorted(errors)


def describe(seed):
    l = layout_for(seed)
    return {
        "door_m": round(l["door_width"], 4),
        "dock_y_m": round(l["van_y"], 4),
        "guard_phase_s": round(l["guard_phase"], 4),
        "sweep_phase_s": round(l["cctv_phase"], 4),
        "mirror": l["mirror"],
        "direction": l["direction"],
        "lever_side": l["lever_side"],
        "table_x_m": round(l["tables"][0][0], 4),
        "layout": l,
        "problems": faults(l),
    }
