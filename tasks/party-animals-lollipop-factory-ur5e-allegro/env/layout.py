"""Procedural Lollipop Factory layout generator, A* planner, and invariant checker.

Pure Python 3.9+ standard library only (zero simulator dependencies), so
`scan_layouts.py` and `python -S -m unittest` run cleanly in CI.
"""

from __future__ import annotations

import heapq
import math
import random

from env.detect import line_of_sight_blocked

LAYOUT_VERSION = "1.0"

# Candy factory interior floor extents (meters)
ARENA_HALF_X = 4.40
ARENA_HALF_Y = 3.60

# Robot physical envelope & passage minimums
ROBOT_RADIUS = 0.36
ROBOT_CLEARANCE_FREE = 0.42
ROBOT_CLEARANCE_LOADED = 0.48
RIVAL_RADIUS = 0.28
MIN_PASSAGE_M = 1.10

# South Blue Team Hinged Trapdoor Chute geometry
CHUTE_Y = -2.85
CHUTE_HALF_X = 0.66
CHUTE_HALF_Y = 0.34
CHUTE_DEPTH = 0.24
CHUTE_STAND_Y = CHUTE_Y + CHUTE_HALF_Y + 0.38  # -2.13 m (front bumper at -2.38 m, 0.13 m north of pit rim)
CHUTE_PRE_STAND_Y = CHUTE_Y + CHUTE_HALF_Y + 0.72  # -1.79 m (wide staging alignment pose)
CHUTE_DROP_OFFSETS_X = (-0.46, -0.23, 0.0, 0.23, 0.46)

# Physical Hinged Trapdoor Lever Console geometry
LEVER_OFFSET_X = 1.26  # from chute center toward bypass side (well clear of open trapdoor leaf!)
LEVER_Y = -2.78
LEVER_BASE_Z = 0.44
LEVER_LEN = 0.28
LEVER_STAND_DIST = 0.58

# North Central Candy Supply Conveyor/Rack geometry
SUPPLY_Y = 2.86
CANDY_STAND_DIST = 0.58

# Rival Brawler's Central Patrol Turf Y band (blocks naive direct haulers, leaves N/S aprons safe)
RIVAL_TURF_Y_HALF = 1.24
DIVIDER_HALF_X = 0.24


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def point_clear(
    pt: tuple[float, float],
    obstacles: list[tuple[tuple[float, float], tuple[float, float]]],
    clearance: float,
) -> bool:
    x, y = pt
    if x < -ARENA_HALF_X + clearance or x > ARENA_HALF_X - clearance:
        return False
    if y < -ARENA_HALF_Y + clearance or y > ARENA_HALF_Y - clearance:
        return False
    for (x0, y0), (x1, y1) in obstacles:
        if (x0 - clearance) <= x <= (x1 + clearance) and (y0 - clearance) <= y <= (y1 + clearance):
            return False
    return True


def boxes_overlap(
    a: tuple[tuple[float, float], tuple[float, float]],
    b: tuple[tuple[float, float], tuple[float, float]],
    margin: float = 0.0,
) -> bool:
    return not (
        a[1][0] + margin <= b[0][0]
        or b[1][0] + margin <= a[0][0]
        or a[1][1] + margin <= b[0][1]
        or b[1][1] + margin <= a[0][1]
    )


def occluder_boxes(layout: dict) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Solid tall factory structures that block the Rival Brawler's line of sight."""
    dv = layout["divider"]
    dx, dy = dv["pos"]
    hx, hy = dv["half"]
    return [((dx - hx, dy - hy), (dx + hx, dy + hy))]


def static_obstacles(
    layout: dict,
    include_racks: bool = True,
    include_rival_turf: bool = False,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """2D AABB obstacles for A* planning.

    When `include_rival_turf=True`, the Rival Brawler's red-striped central corridor
    is treated as a no-go hazard zone so A* naturally routes around the Factory Divider
    Vat via the Safe Side Bypass Aisle. `win` sets `include_rival_turf=True`; `lose`
    sets `include_rival_turf=False` (the ONE strategic decision separating win and lose).
    """
    obs: list[tuple[tuple[float, float], tuple[float, float]]] = []

    # 1. Factory Divider Vat & Candy Pipe Wall
    dv = layout["divider"]
    dx, dy = dv["pos"]
    hx, hy = dv["half"]
    obs.append(((dx - hx, dy - hy), (dx + hx, dy + hy)))

    # 2. Recessed Trapdoor Chute pit opening (robot approaches to pre_stand via A*, glides straight to stand)
    cx, cy = layout["chute"]["pos"]
    obs.append(((cx - CHUTE_HALF_X, cy - CHUTE_HALF_Y), (cx + CHUTE_HALF_X, cy + CHUTE_HALF_Y)))

    # 3. Trapdoor Lever Console pedestal
    lx, ly = layout["lever"]["pos"]
    obs.append(((lx - 0.12, ly - 0.12), (lx + 0.12, ly + 0.12)))

    # 4. Decorative factory sugar crates along outer edges
    for cr in layout["crates"]:
        px, py = cr["pos"]
        chx, chy = cr["half"]
        obs.append(((px - chx, py - chy), (px + chx, py + chy)))

    # 5. North Candy Supply Conveyor backing rail
    if include_racks:
        sx, sy = layout["supply_rack"]["pos"]
        obs.append(((sx - 1.50, sy + 0.30), (sx + 1.50, sy + 0.58)))

    # 6. Optional Rival Central Patrol Turf hazard zone (avoided by `win`, ignored by `lose`)
    if include_rival_turf:
        side = int(layout["bypass_side"])
        if side > 0:
            obs.append(((-ARENA_HALF_X, -RIVAL_TURF_Y_HALF), (dx + hx, RIVAL_TURF_Y_HALF)))
        else:
            obs.append(((dx - hx, -RIVAL_TURF_Y_HALF), (ARENA_HALF_X, RIVAL_TURF_Y_HALF)))

    return obs


def shortest_path_2d(
    start: tuple[float, float],
    goal: tuple[float, float],
    obstacles: list[tuple[tuple[float, float], tuple[float, float]]],
    clearance: float = ROBOT_CLEARANCE_LOADED,
    step: float = 0.24,
) -> list[tuple[float, float]] | None:
    """8-connected grid A* pathfinder with string-pull line-of-sight smoothing."""
    if not point_clear(start, obstacles, clearance - 0.04):
        return None
    if not point_clear(goal, obstacles, clearance - 0.04):
        return None

    def seg_clear(a: tuple[float, float], b: tuple[float, float], clr: float) -> bool:
        dist = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(2, int(math.ceil(dist / 0.14)))
        for k in range(1, n):
            t = k / n
            if not point_clear((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), obstacles, clr):
                return False
        return True

    if seg_clear(start, goal, clearance):
        return [tuple(start), tuple(goal)]

    nx = int(round((2.0 * ARENA_HALF_X) / step))
    ny = int(round((2.0 * ARENA_HALF_Y) / step))

    def to_cell(pt: tuple[float, float]) -> tuple[int, int]:
        ix = max(0, min(nx, int(round((pt[0] + ARENA_HALF_X) / step))))
        iy = max(0, min(ny, int(round((pt[1] + ARENA_HALF_Y) / step))))
        return (ix, iy)

    def to_xy(cell: tuple[int, int]) -> tuple[float, float]:
        return (-ARENA_HALF_X + cell[0] * step, -ARENA_HALF_Y + cell[1] * step)

    def nearest_free(cell: tuple[int, int]) -> tuple[int, int] | None:
        if point_clear(to_xy(cell), obstacles, clearance):
            return cell
        for r in range(1, 5):
            best = None
            best_d = 1e9
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    c2 = (cell[0] + dx, cell[1] + dy)
                    if 0 <= c2[0] <= nx and 0 <= c2[1] <= ny and point_clear(to_xy(c2), obstacles, clearance):
                        d = dx * dx + dy * dy
                        if d < best_d:
                            best_d = d
                            best = c2
            if best is not None:
                return best
        return None

    sc = nearest_free(to_cell(start))
    gc = nearest_free(to_cell(goal))
    if sc is None or gc is None:
        return None

    nbrs = [
        (1, 0, step),
        (-1, 0, step),
        (0, 1, step),
        (0, -1, step),
        (1, 1, step * math.sqrt(2.0)),
        (1, -1, step * math.sqrt(2.0)),
        (-1, 1, step * math.sqrt(2.0)),
        (-1, -1, step * math.sqrt(2.0)),
    ]

    g_score = {sc: 0.0}
    came: dict[tuple[int, int], tuple[int, int]] = {}
    pq: list[tuple[float, tuple[int, int]]] = [(math.hypot(gc[0] - sc[0], gc[1] - sc[1]) * step, sc)]
    closed: set[tuple[int, int]] = set()
    free_cache: dict[tuple[int, int], bool] = {}

    def is_free(c: tuple[int, int]) -> bool:
        val = free_cache.get(c)
        if val is None:
            val = point_clear(to_xy(c), obstacles, clearance)
            free_cache[c] = val
        return val

    while pq:
        _, cur = heapq.heappop(pq)
        if cur in closed:
            continue
        if cur == gc:
            raw = [tuple(goal)]
            node = gc
            while node in came:
                raw.append(to_xy(node))
                node = came[node]
            raw.append(tuple(start))
            raw.reverse()
            smooth = [raw[0]]
            i = 0
            while i < len(raw) - 1:
                j = len(raw) - 1
                while j > i + 1 and not seg_clear(raw[i], raw[j], clearance):
                    j -= 1
                smooth.append(raw[j])
                i = j
            return smooth
        closed.add(cur)
        for dx, dy, cost in nbrs:
            nxt = (cur[0] + dx, cur[1] + dy)
            if not (0 <= nxt[0] <= nx and 0 <= nxt[1] <= ny) or nxt in closed:
                continue
            if not is_free(nxt):
                continue
            if dx != 0 and dy != 0:
                if not (is_free((cur[0] + dx, cur[1])) and is_free((cur[0], cur[1] + dy))):
                    continue
            ng = g_score[cur] + cost
            if ng < g_score.get(nxt, 1e18):
                g_score[nxt] = ng
                came[nxt] = cur
                h = math.hypot(gc[0] - nxt[0], gc[1] - nxt[1]) * step
                heapq.heappush(pq, (ng + h, nxt))
    return None


def path_length(pts: list[tuple[float, float]] | None) -> float:
    if not pts or len(pts) < 2:
        return math.inf
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def rival_patrol_pose(layout: dict, t: float) -> tuple[float, float, float]:
    """Deterministic smooth patrol pose (x, y, yaw) for the Rival Brawler at time `t`."""
    rp = layout["rival_patrol"]
    x0 = float(rp["x"])
    amp_x = float(rp["amp_x"])
    y_min = float(rp["y_min"])
    y_max = float(rp["y_max"])
    y_mid = 0.5 * (y_min + y_max)
    amp_y = 0.5 * (y_max - y_min)
    omega = float(rp["speed_mps"]) / max(amp_y, 0.25)
    phase = float(rp["phase"])
    direction = float(rp["direction"])

    theta = direction * omega * float(t) + phase
    x = x0 + amp_x * math.sin(2.0 * theta)
    y = y_mid + amp_y * math.sin(theta)
    vx = 2.0 * amp_x * direction * omega * math.cos(2.0 * theta)
    vy = amp_y * direction * omega * math.cos(theta)
    yaw = math.atan2(vy, vx) if math.hypot(vx, vy) > 1e-4 else (math.pi / 2.0 if direction > 0 else -math.pi / 2.0)
    return (x, y, yaw)


def make_layout(seed: int) -> dict:
    """Deterministically generate one Lollipop Factory arena layout from `seed`."""
    rng = random.Random(int(seed) * 2654435761 + 1013904223)

    # 1. Bypass corridor side (+1 = East bypass, -1 = West bypass)
    bypass_side = 1 if (seed % 2 == 0) ^ (rng.random() < 0.25) else -1

    # 2. Factory Divider Vat separating Central Rival Turf from Safe Side Bypass Aisle
    div_x = round(bypass_side * rng.uniform(1.32, 1.56), 3)
    div_y = round(rng.uniform(-0.10, 0.10), 3)
    div_hy = round(rng.uniform(1.02, 1.14), 3)
    divider = {
        "pos": [div_x, div_y],
        "half": [DIVIDER_HALF_X, div_hy],
    }

    # 3. South Blue Team Hinged Trapdoor Chute & Lever Console
    chute_x = round(rng.uniform(-0.24, 0.24), 3)
    chute = {
        "pos": [chute_x, CHUTE_Y],
        "half": [CHUTE_HALF_X, CHUTE_HALF_Y],
        "depth": CHUTE_DEPTH,
        "stand_y": round(CHUTE_STAND_Y, 3),
        "pre_stand_y": round(CHUTE_PRE_STAND_Y, 3),
        "drop_slots": [
            {
                "index": i,
                "drop_xy": [round(chute_x + dx, 3), round(CHUTE_Y + 0.10, 3)],
                "pre_stand": [round(chute_x + dx, 3), round(CHUTE_PRE_STAND_Y, 3)],
                "stand": [round(chute_x + dx, 3), round(CHUTE_STAND_Y, 3)],
                "stand_yaw": round(-math.pi / 2.0, 4),
            }
            for i, dx in enumerate(CHUTE_DROP_OFFSETS_X)
        ],
    }

    lever_x = round(chute_x + bypass_side * LEVER_OFFSET_X, 3)
    lever = {
        "pos": [lever_x, LEVER_Y],
        "stand": [lever_x, round(LEVER_Y + LEVER_STAND_DIST, 3)],
        "stand_yaw": round(-math.pi / 2.0, 4),
        "base_z": LEVER_BASE_Z,
        "length": LEVER_LEN,
    }

    # 4. North Central Candy Supply Conveyor Rack holding 1 Giant Lollipop (+3) + 4 Wrapped Candies (+1)
    supply_cx = round(bypass_side * rng.uniform(0.05, 0.24), 3)
    supply_rack = {"pos": [supply_cx, SUPPLY_Y]}

    slot_offsets = [-1.12, -0.56, 0.0, 0.56, 1.12]
    candy_specs = [
        {"name": "lollipop_0", "kind": "lollipop", "points": 3.0, "mass": 0.72, "flavor": "strawberry_swirl"},
        {"name": "candy_0", "kind": "wrapped", "points": 1.0, "mass": 0.38, "flavor": "berry_pink"},
        {"name": "candy_1", "kind": "wrapped", "points": 1.0, "mass": 0.38, "flavor": "lemon_gold"},
        {"name": "candy_2", "kind": "wrapped", "points": 1.0, "mass": 0.38, "flavor": "mint_green"},
        {"name": "candy_3", "kind": "wrapped", "points": 1.0, "mass": 0.38, "flavor": "blueberry_cyan"},
    ]
    # Keep Giant Lollipop in one of the inner 3 conveyor slots so it reads clearly as the centerpiece!
    center_idx = rng.choice([1, 2, 3])
    other_idxs = [i for i in range(5) if i != center_idx]
    rng.shuffle(other_idxs)
    slot_assignment = [center_idx] + other_idxs

    candies: list[dict] = []
    for spec, slot_i in zip(candy_specs, slot_assignment):
        cx = round(supply_cx + slot_offsets[slot_i] + rng.uniform(-0.04, 0.04), 3)
        cy = round(SUPPLY_Y + rng.uniform(-0.03, 0.03), 3)
        cyaw = round(rng.uniform(-0.12, 0.12), 4)
        candies.append(
            {
                **spec,
                "slot_index": slot_i,
                "pos": [cx, cy, 0.0],
                "yaw": cyaw,
                "stand": [cx, round(cy - CANDY_STAND_DIST, 3)],
                "stand_yaw": round(math.pi / 2.0, 4),
            }
        )

    # 5. Patrolling Rival Brawler along the central corridor (non-bypass side so passive lane clears direct path!)
    rival_x = round(-bypass_side * rng.uniform(1.96, 2.24), 3)
    rival_patrol = {
        "x": rival_x,
        "amp_x": round(rng.uniform(0.10, 0.18), 3),
        "y_min": round(rng.uniform(-0.88, -0.68), 3),
        "y_max": round(rng.uniform(0.68, 0.88), 3),
        "speed_mps": round(rng.uniform(0.64, 0.78), 3),
        "phase": round(rng.uniform(0.0, 2.0 * math.pi), 4),
        "direction": 1 if rng.random() < 0.5 else -1,
    }

    # 6. Two decorative factory sugar crates along the outer non-blocking perimeter corners
    crate_rival_x = round(-bypass_side * rng.uniform(3.45, 3.72), 3)
    crate_rival_y = round(rng.uniform(-2.45, -1.85), 3)
    crate_north_x = round(-bypass_side * rng.uniform(3.40, 3.70), 3)
    crate_north_y = round(rng.uniform(1.95, 2.55), 3)
    crates = [
        {
            "name": "sugar_crate_0",
            "pos": [crate_rival_x, crate_rival_y],
            "half": [0.34, 0.30],
            "yaw": round(rng.uniform(-0.14, 0.14), 4),
        },
        {
            "name": "sugar_crate_1",
            "pos": [crate_north_x, crate_north_y],
            "half": [0.32, 0.34],
            "yaw": round(rng.uniform(-0.14, 0.14), 4),
        },
    ]

    # 7. Robot start pose on the South Blue Team Apron (clearly south of rival turf & divider)
    rx = round(div_x + bypass_side * rng.uniform(0.75, 1.35), 3)
    ry = round(rng.uniform(-2.35, -2.02), 3)
    ryaw = round(math.pi / 2.0 + rng.uniform(-0.22, 0.22), 4)
    robot_start = {"pos": [rx, ry], "yaw": ryaw}

    # 8. Seeded warm candy-factory skylight variation
    lighting = {
        "sun_azimuth_deg": round(rng.uniform(-28.0, 28.0), 2),
        "warm_tint": round(rng.uniform(0.35, 0.65), 3),
    }

    return {
        "version": LAYOUT_VERSION,
        "seed": int(seed),
        "bypass_side": int(bypass_side),
        "divider": divider,
        "chute": chute,
        "lever": lever,
        "supply_rack": supply_rack,
        "candies": candies,
        "rival_patrol": rival_patrol,
        "crates": crates,
        "robot_start": robot_start,
        "lighting": lighting,
    }


def _point_to_segment_dist(
    p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]
) -> float:
    vx, vy = b[0] - a[0], b[1] - a[1]
    l2 = vx * vx + vy * vy
    if l2 < 1e-12:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / l2))
    return math.hypot(p[0] - (a[0] + t * vx), p[1] - (a[1] + t * vy))


def describe_layout(seed: int) -> dict:
    """Audit geometry, clearances, bypass visibility, and path separation without physics."""
    layout = make_layout(int(seed))
    problems: list[str] = []

    obs_direct = static_obstacles(layout, include_racks=True, include_rival_turf=False)
    obs_safe = static_obstacles(layout, include_racks=True, include_rival_turf=True)
    occs = occluder_boxes(layout)

    side = int(layout["bypass_side"])
    dv = layout["divider"]
    if side > 0:
        bypass_width = ARENA_HALF_X - (dv["pos"][0] + dv["half"][0])
        bypass_mid_x = 0.5 * (ARENA_HALF_X + dv["pos"][0] + dv["half"][0])
    else:
        bypass_width = (dv["pos"][0] - dv["half"][0]) - (-ARENA_HALF_X)
        bypass_mid_x = 0.5 * (-ARENA_HALF_X + dv["pos"][0] - dv["half"][0])

    if bypass_width < MIN_PASSAGE_M + 0.50:
        problems.append(f"safe bypass aisle too narrow ({bypass_width:.2f} m)")

    # Check start pose, lever stand, all 5 candy stands, and all 5 chute drop stands are clear
    rstart = tuple(layout["robot_start"]["pos"])
    if not point_clear(rstart, obs_safe, ROBOT_CLEARANCE_LOADED):
        problems.append("robot start pose not clear of obstacles or rival turf")

    lstand = tuple(layout["lever"]["stand"])
    if not point_clear(lstand, obs_safe, ROBOT_CLEARANCE_FREE):
        problems.append("trapdoor lever stand pose blocked")

    # Verify obstacle non-overlap between divider, chute, lever, and crates
    named_boxes = [
        ("divider", ((dv["pos"][0] - dv["half"][0], dv["pos"][1] - dv["half"][1]), (dv["pos"][0] + dv["half"][0], dv["pos"][1] + dv["half"][1]))),
        ("chute", ((layout["chute"]["pos"][0] - CHUTE_HALF_X, layout["chute"]["pos"][1] - CHUTE_HALF_Y), (layout["chute"]["pos"][0] + CHUTE_HALF_X, layout["chute"]["pos"][1] + CHUTE_HALF_Y))),
        ("lever", ((layout["lever"]["pos"][0] - 0.14, layout["lever"]["pos"][1] - 0.14), (layout["lever"]["pos"][0] + 0.14, layout["lever"]["pos"][1] + 0.14))),
    ]
    for cr in layout["crates"]:
        named_boxes.append(
            (cr["name"], ((cr["pos"][0] - cr["half"][0], cr["pos"][1] - cr["half"][1]), (cr["pos"][0] + cr["half"][0], cr["pos"][1] + cr["half"][1])))
        )
    for i in range(len(named_boxes)):
        for j in range(i + 1, len(named_boxes)):
            if boxes_overlap(named_boxes[i][1], named_boxes[j][1], margin=0.25):
                problems.append(f"obstacles overlap: {named_boxes[i][0]} and {named_boxes[j][0]}")

    # Verify all 5 candies reachable under BOTH safe bypass (`win`) and direct central (`lose`) routing
    safe_roundtrip_total = 0.0
    direct_roundtrip_total = 0.0
    min_passive_rival_clearance = 99.0

    rp = layout["rival_patrol"]
    rival_pts = [
        (rp["x"] + rp["amp_x"] * sx, y)
        for sx in (-1.0, 1.0)
        for y in (rp["y_min"], 0.0, rp["y_max"])
    ]

    for idx, candy in enumerate(layout["candies"]):
        cstand = tuple(candy["stand"])
        dpre = tuple(layout["chute"]["drop_slots"][idx]["pre_stand"])
        if not point_clear(cstand, obs_safe, ROBOT_CLEARANCE_LOADED):
            problems.append(f"{candy['name']} stand pose blocked")
        if not point_clear(dpre, obs_safe, ROBOT_CLEARANCE_LOADED):
            problems.append(f"drop_slot_{idx} pre_stand pose blocked")

        p_safe = shortest_path_2d(cstand, dpre, obs_safe, clearance=ROBOT_CLEARANCE_LOADED)
        p_direct = shortest_path_2d(cstand, dpre, obs_direct, clearance=ROBOT_CLEARANCE_LOADED)
        if p_safe is None:
            problems.append(f"no safe bypass path for {candy['name']}")
        else:
            safe_roundtrip_total += 2.0 * path_length(p_safe)
        if p_direct is None:
            problems.append(f"no direct path for {candy['name']}")
        else:
            direct_roundtrip_total += 2.0 * path_length(p_direct)
            for a, b in zip(p_direct, p_direct[1:]):
                for rpt in rival_pts:
                    min_passive_rival_clearance = min(
                        min_passive_rival_clearance, _point_to_segment_dist(rpt, a, b)
                    )

    if shortest_path_2d(rstart, lstand, obs_safe, clearance=ROBOT_CLEARANCE_FREE) is None:
        problems.append("no path from robot start to trapdoor lever")

    if min_passive_rival_clearance < (ROBOT_RADIUS + RIVAL_RADIUS + 0.25):
        problems.append(
            f"passive rival track too close to direct haul lane ({min_passive_rival_clearance:.2f} m)"
        )

    if direct_roundtrip_total >= safe_roundtrip_total - 2.0:
        problems.append(
            f"direct central route ({direct_roundtrip_total:.2f} m) not clearly shorter than safe bypass ({safe_roundtrip_total:.2f} m)"
        )

    # Verify divider vat blocks line-of-sight from rival patrol midpoint to bypass aisle midpoint
    if not line_of_sight_blocked((rp["x"], 0.0), (bypass_mid_x, 0.0), occs):
        problems.append("factory divider vat does not occlude bypass aisle from rival brawler")

    return {
        "bypass_width_m": round(bypass_width, 3),
        "safe_route_m": round(safe_roundtrip_total, 2),
        "direct_route_m": round(direct_roundtrip_total, 2),
        "route_saving_m": round(safe_roundtrip_total - direct_roundtrip_total, 2),
        "rival_passive_clearance_m": round(min_passive_rival_clearance, 3),
        "rival_speed_mps": round(float(rp["speed_mps"]), 3),
        "problems": problems,
        "layout": layout,
    }
