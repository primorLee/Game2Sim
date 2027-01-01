"""Six connected rooms in metres. The survey, physics, map and scene share these cuts."""

import random
from collections import deque
from math import ceil, dist, floor

from env.rules import BASINS, EXITS, GATES, GEMS, PLATES, value

LENGTH, HALF, HEIGHT = 24.8, 5.8, 3.80
REACH = 0.552
RADIUS = 0.25
PLINTH = 0.205
BASIN = 0.210
PLATE = 0.465
CRATE = 0.215
WALL = 0.145
PIVOT_BACK = 0.13
EXIT_HALF = (0.49, 0.59)
SHELF = 4.79
CHAMBERS = (
    "Entry Sluiceway",
    "Gate A Handover Vestibule",
    "Toxic Sump Bypass",
    "Lever Gallery & Elemental Wings",
    "Counterweight Ramp & Ballast Vault",
    "Twin Airlock Sanctuary",
)


def build(seed):
    """Every random choice changes geometry or the robot assignment."""
    rng = random.Random(seed)

    def vary(x, width):
        return round(rng.uniform(x - width, x + width), 3)

    side = 1 if seed % 2 == 0 else -1
    holder = seed // 2 % 2
    a, b = vary(6.56, 0.10), vary(11.15, 0.14)
    vault, c = vary(17.36, 0.14), vary(21.32, 0.12)
    split = vary(3.52, 0.05)
    sump, span = -side * vary(2.64, 0.13), vary(2.12, 0.07)
    doors = {
        "entry": [split, vary(0, 0.03), vary(3.49, 0.06)],
        "gate_a": [a, side * vary(1.31, 0.09), vary(1.59, 0.07)],
        "bypass": [a, sump, span],
        "gate_b": [b, vary(0, 0.10), vary(2.58, 0.09)],
        "vault": [vault, vary(0, 0.10), vary(3.01, 0.07)],
        "gate_c": [c, vary(0.0, 0.16), vary(2.62, 0.10)],
    }
    pools = {"goo_pool": [a - 0.89, a + 0.89, sump - span / 2, sump + span / 2]}
    stations, robots, wings = {}, [], []
    for i, element in enumerate(("lava", "water")):
        # Partners exchange sides at A. The holder emerges on the door side.
        sign = side if i == holder else -side
        robots.append([vary(0.61, 0.05), -sign * vary(2.17, 0.12)])
        pools[element + "_pool"] = [1.12, 1.95, *sorted((-sign * 0.105, -sign * SHELF))]
        stations[GEMS[i]] = [vary(2.985, 0.048), -sign * vary(2.26, 0.10)]
        stations[BASINS[i]] = [vary(a + 2.97, 0.080), sign * vary(3.56, 0.12)]
        # The only break in each long wing wall is over its element.
        throat = vary(b + (1.53 if i == 0 else 1.72), 0.06)
        lip = sign * vary(2.15 if i == 0 else 2.23, 0.05)
        opening = vary(2.10 if i == 0 else 2.28, 0.06)
        wings.append([throat, lip, opening])
        pools[element + "_wing"] = [
            throat - opening / 2,
            throat + opening / 2,
            lip - 0.45,
            lip + 0.45,
        ]
        stations[GEMS[i + 2]] = [
            vary(b + (3.36 if i == 0 else 3.64), 0.09),
            sign * vary(3.18, 0.09),
        ]
        stations[BASINS[i + 2]] = [vary(vault - 1.04, 0.12), sign * vary(1.43, 0.055)]
        stations[GEMS[i + 4]] = [
            vary(vault - (0.92 if i == 0 else 1.17), 0.09),
            sign * vary(4.125, 0.085),
        ]
        stations[BASINS[i + 4]] = [vary(c + 2.26, 0.14), sign * vary(3.60, 0.17)]
        stations[EXITS[i]] = [LENGTH - 0.79, sign * vary(1.67, 0.22)]
    crate_y = rng.choice((-1, 1)) * vary(2.64, 0.22)
    stations.update(
        hold_button_a=[vary(a - 2.63, 0.065), -side * vary(0.32, 0.052)],
        hold_button_b=[vary(a + 2.22, 0.075), -side * vary(1.18, 0.07)],
        temple_lever=[round(b - 0.310, 3), rng.choice((-1, 1)) * vary(2.09, 0.128)],
        stone_crate=[vary(c - 2.13, 0.092), crate_y],
        plate_c=[vary(c - 0.96, 0.052), crate_y],
    )
    return {
        "side": side,
        "holder": holder,
        "robots": robots,
        "stations": stations,
        "doors": doors,
        "pools": pools,
        "wings": wings,
    }


def wall_segments(layout):
    """Collision rectangles, including the jambs on both sides of the parallel sump."""
    doors = layout["doors"]
    for name in ("entry", *GATES, "vault"):
        x = doors[name][0]
        holes = [doors[name]]
        if name == "gate_a":
            holes.append(doors["bypass"])
        start = -SHELF
        for _, y, span in sorted(holes, key=lambda d: d[1]):
            if start < y - span / 2:
                yield x - WALL, x + WALL, start, y - span / 2
            start = y + span / 2
        if start < SHELF:
            yield x - WALL, x + WALL, start, SHELF
    x, y, span = doors["bypass"]
    for sign in (-1, 1):
        edge = y + sign * (span / 2 + 0.085)
        for left, right in ((x - 0.89, x - WALL), (x + WALL, x + 0.89)):
            yield left, right, edge - 0.085, edge + 0.085
    for x, y, width in layout["wings"]:
        yield doors["gate_b"][0] + WALL, x - width / 2, y - WALL, y + WALL
        yield x + width / 2, doors["vault"][0] - WALL, y - WALL, y + WALL


def scale_curbs(layout):
    """Low basalt cheeks flank the push lane and the sloped weighbridge."""
    s = layout["stations"]
    x, y = s["plate_c"]
    sign = 1 if y > 0 else -1
    for d, start in ((sign, s["stone_crate"][0] - 0.27), (-sign, x - PLATE)):
        v = y + d * (PLATE + 0.112)
        yield start, x + PLATE, v - 0.072, v + 0.072


def service_bays():
    """Continuous raised galleries reserve the two outer metres for equipment."""
    for sign in (-1, 1):
        yield 0, LENGTH, *sorted((sign * SHELF, sign * HALF))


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


def dock(xy):
    return xy[0] - REACH, xy[1]


def _reachable(layout, role):
    """Flood fill through four successive gate states, with 35 mm beyond the hull.

    A scan checks the actual requested work stands for each colour. Both wing
    routes must stay connected to the final exits after the ballast moves.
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
    wrong = ("water", "lava")[role]
    for rect in [
        *wall_segments(layout),
        *service_bays(),
        *scale_curbs(layout),
        pools["goo_pool"],
        pools[wrong + "_pool"],
        pools[wrong + "_wing"],
        *(yard(s[k], PLINTH) for k in GEMS),
        *(yard(s[k], BASIN) for k in BASINS),
        yard(s["temple_lever"], 0.125),
    ]:
        fixed.update(mask(rect))
    closed = [
        mask((x - WALL, x + WALL, y - span / 2, y + span / 2))
        for x, y, span in map(doors.get, GATES)
    ]
    goals = [
        [dock(s[GEMS[role]]), s[PLATES[0]]],
        [s[PLATES[1]], dock(s[BASINS[role]]), lever_stand(layout)],
        [
            dock(s[GEMS[role + 2]]),
            dock(s[BASINS[role + 2]]),
            dock(s[GEMS[role + 4]]),
            (s["stone_crate"][0] - CRATE - RADIUS - 0.13, s["stone_crate"][1]),
        ],
        [dock(s[BASINS[role + 4]]), s[EXITS[role]]],
    ]
    start = cell(*layout["robots"][role])
    seen, edge = set(), {start}
    for phase, targets in enumerate(goals):
        obstacle = mask(yard(s["plate_c" if phase == 3 else "stone_crate"], CRATE))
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
        span < 2 * RADIUS + 0.22 or abs(y) + span / 2 > SHELF
        for x, y, span in doors.values()
    ):
        bad.append("door_too_narrow")
    sizes = {
        **dict.fromkeys(GEMS, PLINTH),
        **dict.fromkeys(BASINS, BASIN),
        **dict.fromkeys(PLATES, PLATE),
        "stone_crate": CRATE,
        "temple_lever": 0.12,
        **dict.fromkeys(EXITS, EXIT_HALF[1]),
    }
    items = [(s[k], size) for k, size in sizes.items()] + [
        (p, RADIUS) for p in layout["robots"]
    ]
    if any(not (h < x < LENGTH - h and abs(y) + h < SHELF) for (x, y), h in items):
        bad.append("object_out_of_bounds")
    if any(
        abs(x - u) < h + k and abs(y - v) < h + k
        for i, ((x, y), h) in enumerate(items)
        for (u, v), k in items[:i]
    ):
        bad.append("objects_overlap")
    if any(
        near_rect(x, y, rect, h)
        for (x, y), h in items
        for rect in wall_segments(layout)
    ):
        bad.append("object_meets_wall")
    if min(button_distances(layout)) < value("button_distance"):
        bad.append("button_too_close_to_gate")
    for i, role in enumerate(("water_pool", "lava_pool")):
        rect = layout["pools"][role]
        if near_rect((rect[0] + rect[1]) / 2, layout["robots"][i][1], rect):
            bad.append("pool_blocks_partner_path")
            break
    cx, cy = s["stone_crate"]
    px, py = s["plate_c"]
    if (
        abs(cy - py) > 0.04
        or abs(cy) + 0.56 > SHELF
        or cx - 0.77 <= doors["vault"][0] + WALL
        or px - cx < 0.75
        or px + PLATE > doors["gate_c"][0] - WALL
        or any(
            cx - 0.78 < s[g][0] < px and abs(cy - s[g][1]) < PLINTH + RADIUS
            for g in (*GEMS, *BASINS)
        )
    ):
        bad.append("crate_unpushable_corner")
    x, y, span = doors["bypass"]
    a, b, c, d = layout["pools"]["goo_pool"]
    if not (
        a <= x - WALL and b >= x + WALL and c <= y - span / 2 and d >= y + span / 2
    ):
        bad.append("goo_moat_gap")
    for (x, y, width), name in zip(layout["wings"], ("lava_wing", "water_wing")):
        a, b, c, d = layout["pools"][name]
        if not (
            a <= x - width / 2
            and b >= x + width / 2
            and c <= y - WALL
            and d >= y + WALL
        ):
            bad.append("wing_moat_gap")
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
        "gate_a_x": doors["gate_a"][0],
        "gate_a_y": doors["gate_a"][1],
        "gate_b_y": doors["gate_b"][1],
        "gate_c_y": doors["gate_c"][1],
        "vault_width_m": round(doors["gate_c"][0] - doors["vault"][0], 3),
        "goo_y": doors["bypass"][1],
        "min_button_m": round(min(button_distances(layout)), 3),
        "crate_travel_m": round(dist(s["stone_crate"], s["plate_c"]), 3),
        "lever_y": s["temple_lever"][1],
        "min_transfer_m": round(min(dist(s[g], s[b]) for g, b in zip(GEMS, BASINS)), 3),
    }
