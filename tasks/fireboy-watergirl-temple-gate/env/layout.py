"""Seeded survey of the pumping station. XY metres, +X towards the airlocks."""

import random
from collections import deque
from math import ceil, dist, floor

from env.rules import EXITS, GATES, GEMS, PLATES, value

LENGTH, HALF, HEIGHT = 13.60, 3.40, 3.80
REACH = 0.552
RADIUS = 0.25
PLINTH = 0.205
PLATE = 0.465
CRATE = 0.215
WALL = 0.145
PIVOT_BACK = 0.13
EXIT_HALF = (0.49, 0.59)


def build(seed):
    """A seed sets physical positions. No seed or random identifier in the signature."""
    rng = random.Random(seed)

    def vary(x, width):
        return round(rng.uniform(x - width, x + width), 3)

    side = 1 if seed % 2 == 0 else -1
    first = seed // 2 % 2
    near = [-side, side] if first == 0 else [side, -side]
    a, b = 5.08, 11.76
    ga, gb = side * vary(0.835, 0.092), vary(0.0, 0.21)
    bypass = -side * vary(1.755, 0.086)
    width = vary(1.88, 0.05)
    door = {
        GATES[0]: [a, ga, vary(1.53, 0.065)],
        "bypass": [a, bypass, width],
        GATES[1]: [7.45, 0.0, 2.48],
        GATES[2]: [b, gb, vary(2.44, 0.09)],
    }
    pools = {
        "goo_pool": [
            a - 0.65,
            a + 0.65,
            round(bypass - width / 2 - 0.012, 4),
            round(bypass + width / 2 + 0.012, 4),
        ]
    }
    stations = {}
    robots = []
    for i, sign in enumerate(near):
        robots.append([vary(0.61, 0.05), sign * vary(1.58, 0.135)])
        bounds = sorted((sign * 0.105, sign * 3.25))
        pools[("lava_pool", "water_pool")[i]] = [1.10, 1.94, *bounds]
        stations[GEMS[i]] = [vary(3.45, 0.070), sign * vary(1.83, 0.12)]
        stations[GEMS[i + 2]] = [vary(8.76, 0.06), -sign * vary(1.89, 0.130)]
        stations[EXITS[i]] = [12.81, -sign * vary(1.60, 0.145)]
    crate_y = rng.choice((-1, 1)) * vary(1.85, 0.16)
    stations.update(
        hold_button_a=[vary(2.57, 0.05), -side * vary(0.39, 0.088)],
        hold_button_b=[vary(6.34, 0.067), -side * vary(1.84, 0.073)],
        temple_lever=[7.146, side * vary(1.923, 0.105)],
        stone_crate=[vary(10.025, 0.04), crate_y],
        plate_b=[vary(11.012, 0.04), crate_y],
    )
    return {
        "side": side,
        "holder": first,
        "robots": robots,
        "stations": stations,
        "doors": door,
        "pools": pools,
    }


def wall_segments(layout):
    """Rectangles between the door jambs, shared with both USD passes and the flood fill."""
    doors = layout["doors"]
    for gate in GATES:
        x = doors[gate][0]
        holes = [doors[gate]]
        if gate == "gate_a":
            holes.append(doors["bypass"])
        start = -HALF
        for _, y, span in sorted(holes, key=lambda d: d[1]):
            if start < y - span / 2:
                yield x - WALL, x + WALL, start, y - span / 2
            start = y + span / 2
        if start < HALF:
            yield x - WALL, x + WALL, start, HALF


def button_distances(layout):
    return [
        dist(layout["stations"][p], layout["doors"]["gate_a"][:2]) for p in PLATES[:2]
    ]


def near_rect(x, y, rect, r=RADIUS):
    a, b, c, d = rect
    return max(a - x, x - b, 0) ** 2 + max(c - y, y - d, 0) ** 2 <= r * r


def yard(xy, half):
    x, y = xy
    return x - half, x + half, y - half, y + half


def lever_stand(layout):
    x, y = layout["stations"]["temple_lever"]
    return x - PIVOT_BACK - REACH, y


def _reachable(layout, role):
    """Configuration-space BFS at 10 cm. Open portals in causal order.

    Each blocked rectangle is inflated by a radius plus discretisation margin.
    First reach the outside work area, then the lever, then the crate's rear
    face and finally the exit. A heavy crate stays in the way until pushed.
    """
    step, r = 0.10, RADIUS + 0.035
    s, doors, pools = (layout[k] for k in ("stations", "doors", "pools"))
    nx, ny = round(LENGTH / step), round(2 * HALF / step)

    def cell(x, y):
        return round(x / step), round((y + HALF) / step)

    def mask(rect):
        a, b, c, d = rect
        return {
            (i, j)
            for i in range(
                max(0, ceil((a - r) / step)), min(nx, floor((b + r) / step)) + 1
            )
            for j in range(
                max(0, ceil((c + HALF - r) / step)),
                min(ny, floor((d + HALF + r) / step)) + 1,
            )
        }

    fixed = set()
    for rect in [
        *wall_segments(layout),
        pools["goo_pool"],
        pools[("water_pool", "lava_pool")[role]],
        *(yard(s[k], PLINTH) for k in GEMS),
        yard(s["temple_lever"], 0.125),
    ]:
        fixed.update(mask(rect))
    closed = [
        mask((x - WALL, x + WALL, y - span / 2, y + span / 2))
        for x, y, span in map(doors.get, GATES)
    ]
    goals = [
        [(s[GEMS[role]][0] - REACH, s[GEMS[role]][1]), s[PLATES[0]]],
        [s[PLATES[1]], lever_stand(layout)],
        [
            (s[GEMS[role + 2]][0] - REACH, s[GEMS[role + 2]][1]),
            (s["stone_crate"][0] - CRATE - RADIUS - 0.13, s["stone_crate"][1]),
        ],
        [s[EXITS[role]]],
    ]
    start = cell(*layout["robots"][role])
    seen, edge = set(), {start}
    for phase, targets in enumerate(goals):
        obstacle = mask(yard(s["plate_b" if phase == 3 else "stone_crate"], CRATE))
        blocked = fixed.union(obstacle, *closed[phase:])
        queue = deque(edge - blocked)
        seen.update(queue)
        edge = set()
        while queue:
            i, j = queue.popleft()
            for x, y in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
                if not (3 <= x <= nx - 3 and 3 <= y <= ny - 3) or (x, y) in seen:
                    continue
                if (x, y) in blocked:
                    edge.add((x, y))
                else:
                    seen.add((x, y))
                    queue.append((x, y))
        if not all(cell(*point) in seen for point in targets):
            return False
    return True


def faults(layout):
    s, doors = layout["stations"], layout["doors"]
    bad = []
    if any(
        span < 2 * RADIUS + 0.22 or abs(y) + span / 2 > HALF
        for x, y, span in doors.values()
    ):
        bad.append("door_too_narrow")
    sizes = {
        **dict.fromkeys(GEMS, PLINTH),
        **dict.fromkeys(PLATES, PLATE),
        "stone_crate": CRATE,
        "temple_lever": 0.12,
        **dict.fromkeys(EXITS, EXIT_HALF[0]),
    }
    items = [(s[k], size) for k, size in sizes.items()] + [
        (p, RADIUS) for p in layout["robots"]
    ]
    if any(not (h < x < LENGTH - h and abs(y) + h < HALF) for (x, y), h in items):
        bad.append("object_out_of_bounds")
    if any(
        abs(x - u) < h + k and abs(y - v) < h + k
        for i, ((x, y), h) in enumerate(items)
        for (u, v), k in items[:i]
    ):
        bad.append("objects_overlap")
    if min(button_distances(layout)) < value("button_distance"):
        bad.append("button_too_close_to_gate")
    for i, role in enumerate(("water_pool", "lava_pool")):
        rect = layout["pools"][role]
        y = layout["robots"][i][1]
        if near_rect((rect[0] + rect[1]) / 2, y, rect):
            bad.append("pool_blocks_partner_path")
            break
    cx, cy = s["stone_crate"]
    px, py = s["plate_b"]
    if (
        abs(cy - py) > 0.04
        or abs(cy) + 0.56 > HALF
        or cx - 0.77 <= doors["lever_gate"][0] + WALL
        or px - cx < 0.75
        or px + PLATE > doors["gate_b"][0] - WALL
        or any(
            cx - 0.78 < s[g][0] < px and abs(cy - s[g][1]) < PLINTH + RADIUS
            for g in GEMS
        )
    ):
        bad.append("crate_unpushable_corner")
    x, y, span = doors["bypass"]
    a, b, c, d = layout["pools"]["goo_pool"]
    if not (
        a <= x - WALL and b >= x + WALL and c <= y - span / 2 and d >= y + span / 2
    ):
        bad.append("goo_moat_gap")
    if not all(_reachable(layout, i) for i in range(2)):
        bad.append("unreachable_objective")
    return bad


def describe(seed):
    layout = build(seed)
    s, doors = layout["stations"], layout["doors"]
    return {
        "layout": layout,
        "problems": faults(layout),
        "fire_lane_m": s[GEMS[0]][1],
        "holder": layout["holder"],
        "gate_a_y": doors["gate_a"][1],
        "gate_b_y": doors["gate_b"][1],
        "goo_y": doors["bypass"][1],
        "min_button_m": round(min(button_distances(layout)), 3),
        "crate_travel_m": round(dist(s["stone_crate"], s["plate_b"]), 3),
        "lever_y": s["temple_lever"][1],
    }
