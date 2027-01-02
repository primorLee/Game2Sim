"""Procedural forest-clearing layout generator, A* planner, and invariant checker.

Pure Python 3.9+ standard library only (zero simulator dependencies), so
`scan_layouts.py` and `python -S -m unittest` run cleanly in CI.
"""

from __future__ import annotations

import heapq
import math
import random

from env.detect import line_of_sight_blocked

LAYOUT_VERSION = "1.0"

# Sunlit pine forest clearing extents (meters)
ARENA_HALF_X = 4.60
ARENA_HALF_Y = 3.80

# Robot & Raider physical envelopes
ROBOT_RADIUS = 0.36
ROBOT_CLEARANCE_FREE = 0.42
ROBOT_CLEARANCE_LOADED = 0.48
RAIDER_RADIUS = 0.28
MIN_PASSAGE_M = 1.15

# South 5-Bay Log-Cabin Shelter Wall Frame geometry
SHELTER_Y = -2.88
SHELTER_BAY_OFFSETS_X = (-1.12, -0.56, 0.0, 0.56, 1.12)
SHELTER_STAND_Y = SHELTER_Y + 0.54  # -2.34 m (front bumper at -2.59 m, 0.13 m clear of bay frame)
SHELTER_PRE_STAND_Y = SHELTER_Y + 0.90  # -1.98 m (wide staging alignment pose)

# Physical Hinged Defensive Shelter Gate Crossbar geometry
GATE_OFFSET_X = 1.92  # from shelter center toward stealth corridor side (0.34 m entryway gap)
GATE_Y = -2.76
GATE_BASE_Z = 0.34
GATE_LEN = 0.26
GATE_STAND_DIST = 0.58

# North Timber Harvest Zone (2 hinged notched saplings + 5 timber logs)
HARVEST_Y = 2.94
LOG_OFFSETS_X = (-1.14, -0.57, 0.0, 0.57, 1.14)
SAPLING_OFFSET_X = 1.74  # +/- from harvest center (outside outer logs)
SAPLING_BASE_Z = 0.36
SAPLING_GRIP_LEN = 0.26
SAPLING_STAND_DIST = 0.52
LOG_STAND_DIST = 0.56

# Central Open Dirt Trail (Raider patrol turf Y band) & Mossy Boulder Outcrop Ridge
RAIDER_TURF_Y_HALF = 1.24
RIDGE_HALF_X = 0.28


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
    """Solid tall boulder-and-deadfall outcrop blocking the Forest Raider's line of sight."""
    rg = layout["ridge"]
    rx, ry = rg["pos"]
    hx, hy = rg["half"]
    return [((rx - hx, ry - hy), (rx + hx, ry + hy))]


def static_obstacles(
    layout: dict,
    include_harvest_back: bool = True,
    include_raider_trail: bool = False,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """2D AABB obstacles for A* planning.

    When `include_raider_trail=True`, the Forest Raider's open central clearing trail
    is treated as a no-go hazard zone so A* naturally routes through the Boulder-Screened
    Treeline Stealth Corridor. `win` sets `include_raider_trail=True`; `lose` sets
    `include_raider_trail=False` (the ONE strategic Awareness-of-Others decision).
    """
    obs: list[tuple[tuple[float, float], tuple[float, float]]] = []

    # 1. Mossy Boulder Outcrop & Fallen Pine Ridge (separates Central Trail from Stealth Corridor)
    rg = layout["ridge"]
    rx, ry = rg["pos"]
    hx, hy = rg["half"]
    obs.append(((rx - hx, ry - hy), (rx + hx, ry + hy)))

    # 2. South 5-Bay Log-Cabin Shelter Wall Frame footprint
    sh = layout["shelter"]
    sx, sy = sh["pos"]
    obs.append(((sx - 1.44, sy - 0.24), (sx + 1.44, sy + 0.14)))

    # 3. Defensive Gate Crossbar Post pedestal
    gx, gy = layout["gate"]["pos"]
    obs.append(((gx - 0.14, gy - 0.14), (gx + 0.14, gy + 0.14)))

    # 4. Stone Campfire Ring near the non-stealth shelter flank
    fx, fy = layout["campfire"]["pos"]
    fr = float(layout["campfire"]["radius"])
    obs.append(((fx - fr, fy - fr), (fx + fr, fy + fr)))

    # 5. Decorative mossy perimeter boulders along far non-blocking edges
    for bd in layout["boulders"]:
        bx, by = bd["pos"]
        bhx, bhy = bd["half"]
        obs.append(((bx - bhx, by - bhy), (bx + bhx, by + bhy)))

    # 6. North timber crib backing rail & sapling stumps
    if include_harvest_back:
        hcx, hcy = layout["harvest_crib"]["pos"]
        obs.append(((hcx - 1.98, hcy + 0.28), (hcx + 1.98, hcy + 0.60)))

    # 7. Optional Forest Raider Open Central Clearing Trail hazard zone (`win` avoids, `lose` ignores)
    if include_raider_trail:
        side = int(layout["stealth_side"])
        if side > 0:
            obs.append(((-ARENA_HALF_X, -RAIDER_TURF_Y_HALF), (rx + hx, RAIDER_TURF_Y_HALF)))
        else:
            obs.append(((rx - hx, -RAIDER_TURF_Y_HALF), (ARENA_HALF_X, RAIDER_TURF_Y_HALF)))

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


def raider_patrol_pose(layout: dict, t: float) -> tuple[float, float, float]:
    """Deterministic smooth patrol pose (x, y, yaw) for the Forest Raider at time `t`."""
    rp = layout["raider_patrol"]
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
    """Deterministically generate one mossy pine forest clearing layout from `seed`."""
    rng = random.Random(int(seed) * 2654435761 + 1442695041)

    # 1. Stealth treeline corridor side (+1 = East boulder-screened treeline, -1 = West)
    stealth_side = 1 if (seed % 2 == 0) ^ (rng.random() < 0.25) else -1

    # 2. Mossy Boulder Outcrop & Fallen Pine Ridge separating Open Central Trail from Stealth Corridor
    ridge_x = round(stealth_side * rng.uniform(1.48, 1.72), 3)
    ridge_y = round(rng.uniform(-0.10, 0.10), 3)
    ridge_hy = round(rng.uniform(1.04, 1.16), 3)
    ridge = {
        "pos": [ridge_x, ridge_y],
        "half": [RIDGE_HALF_X, ridge_hy],
    }

    # 3. South 5-Bay Log-Cabin Shelter Wall Frame + Defensive Gate Crossbar + Stone Campfire Ring
    shelter_x = round(stealth_side * rng.uniform(0.05, 0.26), 3)
    bays = [
        {
            "name": f"bay_{i}",
            "index": i,
            "pos": [round(shelter_x + dx, 3), round(SHELTER_Y, 3)],
            "pre_stand": [round(shelter_x + dx, 3), round(SHELTER_PRE_STAND_Y, 3)],
            "stand": [round(shelter_x + dx, 3), round(SHELTER_STAND_Y, 3)],
            "stand_yaw": round(-math.pi / 2.0, 4),
        }
        for i, dx in enumerate(SHELTER_BAY_OFFSETS_X)
    ]
    shelter = {
        "pos": [shelter_x, round(SHELTER_Y, 3)],
        "bays": bays,
    }

    gate_x = round(shelter_x + stealth_side * GATE_OFFSET_X, 3)
    gate = {
        "pos": [gate_x, round(GATE_Y, 3)],
        "stand": [gate_x, round(GATE_Y + GATE_STAND_DIST, 3)],
        "stand_yaw": round(-math.pi / 2.0, 4),
        "base_z": GATE_BASE_Z,
        "length": GATE_LEN,
        "swing_dir": 1 if stealth_side > 0 else -1,
    }

    # Stone campfire ring tucked cleanly on the non-stealth shelter corner
    fire_x = round(shelter_x - stealth_side * rng.uniform(2.25, 2.55), 3)
    fire_y = round(rng.uniform(-2.95, -2.55), 3)
    campfire = {"pos": [fire_x, fire_y], "radius": 0.38}

    # 4. North Timber Harvest Zone: 2 Notched Pine Saplings + 5 Timber Logs (2 sapling logs + 3 crib logs)
    harvest_cx = round(stealth_side * rng.uniform(0.24, 0.38), 3)
    harvest_crib = {"pos": [harvest_cx, round(HARVEST_Y, 3)]}

    # sapling_0 is ALWAYS on the non-stealth side (outer open trail edge); sapling_1 on the stealth treeline side
    s0_x = round(harvest_cx - stealth_side * SAPLING_OFFSET_X, 3)
    s1_x = round(harvest_cx + stealth_side * SAPLING_OFFSET_X, 3)
    s0_y = round(HARVEST_Y + rng.uniform(-0.04, 0.04), 3)
    s1_y = round(HARVEST_Y + rng.uniform(-0.04, 0.04), 3)
    saplings = [
        {
            "name": "sapling_0",
            "paired_log": "log_0",
            "pos": [s0_x, s0_y],
            "stand": [s0_x, round(s0_y - SAPLING_STAND_DIST, 3)],
            "stand_yaw": round(math.pi / 2.0, 4),
            "swing_dir": -1 if stealth_side > 0 else 1,  # swings outward away from log_0
            "base_z": SAPLING_BASE_Z,
            "grip_len": SAPLING_GRIP_LEN,
            "trunk_h": round(rng.uniform(1.18, 1.32), 3),
        },
        {
            "name": "sapling_1",
            "paired_log": "log_1",
            "pos": [s1_x, s1_y],
            "stand": [s1_x, round(s1_y - SAPLING_STAND_DIST, 3)],
            "stand_yaw": round(math.pi / 2.0, 4),
            "swing_dir": 1 if stealth_side > 0 else -1,  # swings outward away from log_1
            "base_z": SAPLING_BASE_Z,
            "grip_len": SAPLING_GRIP_LEN,
            "trunk_h": round(rng.uniform(1.18, 1.32), 3),
        },
    ]

    # Log slot assignment: log_0 sits in the outer slot beside sapling_0; log_1 beside sapling_1;
    # log_2..4 sit in permuted middle timber-crib slots (1, 2, 3).
    slot_s0 = 0 if stealth_side > 0 else 4
    slot_s1 = 4 if stealth_side > 0 else 0
    crib_slots = [1, 2, 3]
    rng.shuffle(crib_slots)

    log_specs = [
        ("log_0", "sapling_log", 0.62, "sapling_0", slot_s0),
        ("log_1", "sapling_log", 0.62, "sapling_1", slot_s1),
        ("log_2", "crib_log", 0.58, None, crib_slots[0]),
        ("log_3", "crib_log", 0.58, None, crib_slots[1]),
        ("log_4", "crib_log", 0.58, None, crib_slots[2]),
    ]
    logs: list[dict] = []
    for name, kind, mass, parent_sapling, slot_i in log_specs:
        lx = round(harvest_cx + LOG_OFFSETS_X[slot_i] + rng.uniform(-0.03, 0.03), 3)
        ly = round(HARVEST_Y + rng.uniform(-0.03, 0.03), 3)
        lyaw = round(rng.uniform(-0.10, 0.10), 4)
        logs.append(
            {
                "name": name,
                "kind": kind,
                "mass": mass,
                "requires_sapling": parent_sapling,
                "slot_index": slot_i,
                "pos": [lx, ly, 0.0],
                "yaw": lyaw,
                "stand": [lx, round(ly - LOG_STAND_DIST, 3)],
                "stand_yaw": round(math.pi / 2.0, 4),
            }
        )

    # 5. Patrolling Forest Raider along the Open Central Dirt Trail (clear of passive direct lane!)
    raider_x = round(-stealth_side * rng.uniform(2.64, 2.90), 3)
    raider_patrol = {
        "x": raider_x,
        "amp_x": round(rng.uniform(0.10, 0.15), 3),
        "y_min": round(rng.uniform(-0.88, -0.68), 3),
        "y_max": round(rng.uniform(0.68, 0.88), 3),
        "speed_mps": round(rng.uniform(0.66, 0.80), 3),
        "phase": round(rng.uniform(0.0, 2.0 * math.pi), 4),
        "direction": 1 if rng.random() < 0.5 else -1,
    }

    # 6. Two decorative mossy edge boulders along far non-blocking corners on the open side
    b0_x = round(-stealth_side * rng.uniform(3.75, 4.00), 3)
    b0_y = round(rng.uniform(-2.60, -2.05), 3)
    b1_x = round(-stealth_side * rng.uniform(3.75, 4.00), 3)
    b1_y = round(rng.uniform(2.05, 2.65), 3)
    boulders = [
        {
            "name": "moss_boulder_0",
            "pos": [b0_x, b0_y],
            "half": [0.34, 0.30],
            "yaw": round(rng.uniform(-0.22, 0.22), 4),
        },
        {
            "name": "moss_boulder_1",
            "pos": [b1_x, b1_y],
            "half": [0.32, 0.34],
            "yaw": round(rng.uniform(-0.22, 0.22), 4),
        },
    ]

    # 7. Robot start pose on the South shelter clearing apron (clearly south of raider trail & ridge)
    rx = round(ridge_x + stealth_side * rng.uniform(0.75, 1.30), 3)
    ry = round(rng.uniform(-2.12, -1.86), 3)
    ryaw = round(math.pi / 2.0 + rng.uniform(-0.22, 0.22), 4)
    robot_start = {"pos": [rx, ry], "yaw": ryaw}

    # 8. Seeded late-afternoon woodland sunlight angle & forest warmth
    lighting = {
        "sun_azimuth_deg": round(rng.uniform(-30.0, 30.0), 2),
        "warm_tint": round(rng.uniform(0.35, 0.65), 3),
    }

    return {
        "version": LAYOUT_VERSION,
        "seed": int(seed),
        "stealth_side": int(stealth_side),
        "ridge": ridge,
        "shelter": shelter,
        "gate": gate,
        "campfire": campfire,
        "harvest_crib": harvest_crib,
        "saplings": saplings,
        "logs": logs,
        "raider_patrol": raider_patrol,
        "boulders": boulders,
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
    """Audit geometry, clearances, stealth occlusion, and path separation without physics."""
    layout = make_layout(int(seed))
    problems: list[str] = []

    obs_direct = static_obstacles(layout, include_harvest_back=True, include_raider_trail=False)
    obs_safe = static_obstacles(layout, include_harvest_back=True, include_raider_trail=True)
    occs = occluder_boxes(layout)

    side = int(layout["stealth_side"])
    rg = layout["ridge"]
    if side > 0:
        stealth_width = ARENA_HALF_X - (rg["pos"][0] + rg["half"][0])
        stealth_mid_x = 0.5 * (ARENA_HALF_X + rg["pos"][0] + rg["half"][0])
    else:
        stealth_width = (rg["pos"][0] - rg["half"][0]) - (-ARENA_HALF_X)
        stealth_mid_x = 0.5 * (-ARENA_HALF_X + rg["pos"][0] - rg["half"][0])

    if stealth_width < MIN_PASSAGE_M + 0.60:
        problems.append(f"boulder-screened stealth corridor too narrow ({stealth_width:.2f} m)")

    rstart = tuple(layout["robot_start"]["pos"])
    if not point_clear(rstart, obs_safe, ROBOT_CLEARANCE_LOADED):
        problems.append("robot start pose not clear of obstacles or raider trail")

    gstand = tuple(layout["gate"]["stand"])
    if not point_clear(gstand, obs_safe, ROBOT_CLEARANCE_FREE):
        problems.append("defensive gate latch stand pose blocked")

    # Verify non-overlap among ridge, shelter, gate, campfire, and decorative boulders
    sx, sy = layout["shelter"]["pos"]
    fx, fy = layout["campfire"]["pos"]
    fr = float(layout["campfire"]["radius"])
    named_boxes = [
        ("ridge", ((rg["pos"][0] - rg["half"][0], rg["pos"][1] - rg["half"][1]), (rg["pos"][0] + rg["half"][0], rg["pos"][1] + rg["half"][1]))),
        ("shelter", ((sx - 1.44, sy - 0.24), (sx + 1.44, sy + 0.14))),
        ("gate", ((layout["gate"]["pos"][0] - 0.14, layout["gate"]["pos"][1] - 0.14), (layout["gate"]["pos"][0] + 0.14, layout["gate"]["pos"][1] + 0.14))),
        ("campfire", ((fx - fr, fy - fr), (fx + fr, fy + fr))),
    ]
    for bd in layout["boulders"]:
        named_boxes.append(
            (bd["name"], ((bd["pos"][0] - bd["half"][0], bd["pos"][1] - bd["half"][1]), (bd["pos"][0] + bd["half"][0], bd["pos"][1] + bd["half"][1])))
        )
    for i in range(len(named_boxes)):
        for j in range(i + 1, len(named_boxes)):
            if boxes_overlap(named_boxes[i][1], named_boxes[j][1], margin=0.22):
                problems.append(f"obstacles overlap: {named_boxes[i][0]} and {named_boxes[j][0]}")

    rp = layout["raider_patrol"]
    raider_pts = [
        (rp["x"] + rp["amp_x"] * s_x, y)
        for s_x in (-1.0, 1.0)
        for y in (rp["y_min"], 0.0, rp["y_max"])
    ]
    min_passive_clearance = 99.0

    # Check both saplings reachable under safe & direct routing
    for sap in layout["saplings"]:
        sstand = tuple(sap["stand"])
        if not point_clear(sstand, obs_safe, ROBOT_CLEARANCE_FREE):
            problems.append(f"{sap['name']} stand pose blocked")
        p_s = shortest_path_2d(rstart, sstand, obs_safe, clearance=ROBOT_CLEARANCE_FREE)
        p_d = shortest_path_2d(rstart, sstand, obs_direct, clearance=ROBOT_CLEARANCE_FREE)
        if p_s is None:
            problems.append(f"no stealth path to {sap['name']}")
        if p_d is None:
            problems.append(f"no direct path to {sap['name']}")
        else:
            for a, b in zip(p_d, p_d[1:]):
                for rpt in raider_pts:
                    min_passive_clearance = min(min_passive_clearance, _point_to_segment_dist(rpt, a, b))

    # Check all 5 logs & 5 shelter bays reachable under BOTH safe stealth (`win`) and direct central (`lose`) routing
    safe_roundtrip_total = 0.0
    direct_roundtrip_total = 0.0
    bays = layout["shelter"]["bays"]
    for idx, log in enumerate(layout["logs"]):
        lstand = tuple(log["stand"])
        bpre = tuple(bays[idx]["pre_stand"])
        if not point_clear(lstand, obs_safe, ROBOT_CLEARANCE_LOADED):
            problems.append(f"{log['name']} stand pose blocked")
        if not point_clear(bpre, obs_safe, ROBOT_CLEARANCE_LOADED):
            problems.append(f"{bays[idx]['name']} pre_stand pose blocked")

        p_safe = shortest_path_2d(lstand, bpre, obs_safe, clearance=ROBOT_CLEARANCE_LOADED)
        p_direct = shortest_path_2d(lstand, bpre, obs_direct, clearance=ROBOT_CLEARANCE_LOADED)
        if p_safe is None:
            problems.append(f"no stealth path for {log['name']}")
        else:
            safe_roundtrip_total += 2.0 * path_length(p_safe)
        if p_direct is None:
            problems.append(f"no direct path for {log['name']}")
        else:
            direct_roundtrip_total += 2.0 * path_length(p_direct)
            for a, b in zip(p_direct, p_direct[1:]):
                for rpt in raider_pts:
                    min_passive_clearance = min(min_passive_clearance, _point_to_segment_dist(rpt, a, b))

    if shortest_path_2d(tuple(bays[-1]["pre_stand"]), gstand, obs_safe, clearance=ROBOT_CLEARANCE_FREE) is None:
        problems.append("no path from shelter bays to defensive gate latch")

    if min_passive_clearance < (ROBOT_RADIUS + RAIDER_RADIUS + 0.25):
        problems.append(
            f"passive raider track too close to direct haul lane ({min_passive_clearance:.2f} m)"
        )

    if direct_roundtrip_total >= safe_roundtrip_total - 2.5:
        problems.append(
            f"direct central route ({direct_roundtrip_total:.2f} m) not clearly shorter than stealth corridor ({safe_roundtrip_total:.2f} m)"
        )

    # Verify boulder ridge occludes stealth corridor midpoint from Raider patrol midpoint
    if not line_of_sight_blocked((rp["x"], 0.0), (stealth_mid_x, 0.0), occs):
        problems.append("mossy boulder ridge does not occlude stealth corridor from forest raider")

    return {
        "stealth_width_m": round(stealth_width, 3),
        "safe_route_m": round(safe_roundtrip_total, 2),
        "direct_route_m": round(direct_roundtrip_total, 2),
        "route_saving_m": round(safe_roundtrip_total - direct_roundtrip_total, 2),
        "raider_passive_clearance_m": round(min_passive_clearance, 3),
        "raider_speed_mps": round(float(rp["speed_mps"]), 3),
        "problems": problems,
        "layout": layout,
    }
