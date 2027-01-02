"""Procedural tropical beach-clearing layout generator, A* planner, and invariant auditor.

Pure Python 3.9+ standard library only (zero simulator dependencies), so
`scan_layouts.py` and `python -S -m unittest` run cleanly in CI.
"""

from __future__ import annotations

import heapq
import math
import random

from env.detect import line_of_sight_blocked

LAYOUT_VERSION = "1.0"

# Tropical island beach clearing navigable floor extents (meters)
ARENA_HALF_X = 4.60
ARENA_HALF_Y = 3.80

# Robot & Raptor physical envelopes and passage minimums
ROBOT_RADIUS = 0.36
ROBOT_CLEARANCE_FREE = 0.42
ROBOT_CLEARANCE_LOADED = 0.48
DINO_RADIUS = 0.30
MIN_PASSAGE_M = 1.10

# South Beach-Camp Shelter Foundation geometry (5 slots: 4 timber wall beams + 1 center thatch door)
SHELTER_Y = -2.92
SHELTER_HALF_X = 1.54
SHELTER_HALF_Y = 0.24
SHELTER_SLOT_OFFSETS_X = (-1.24, -0.62, 0.0, 0.62, 1.24)
SHELTER_STAND_Y = SHELTER_Y + 0.58       # -2.34 m (front bumper at -2.59 m, 0.19 m clear of posts)
SHELTER_PRE_STAND_Y = SHELTER_Y + 0.96   # -1.96 m (wide staging alignment pose south of dino corridor)

# Physical Hinged Wooden Doorway Security Bar Latch mounted on the right doorway post (+Y approach face)
LATCH_OFFSET_X = 0.275
LATCH_OFFSET_Y = 0.145
LATCH_PIVOT_Z = 0.360
LATCH_GRIP_LEN = 0.280
LATCH_BAR_VIS_LEN = 0.500
LATCH_STAND_DIST = 0.560

# Physical Beach Campfire Stone Hearth & Sliding Flint-Striker Rail (South camp apron, bypass side)
CAMPFIRE_OFFSET_X = 2.30
CAMPFIRE_Y = -2.94
CAMPFIRE_HALF_X = 0.34
CAMPFIRE_HALF_Y = 0.24
CAMPFIRE_RAIL_Y_OFFSET = 0.10
CAMPFIRE_RAIL_X_START = -0.13
CAMPFIRE_RAIL_TRAVEL = 0.26
CAMPFIRE_STRIKER_Z = 0.390
CAMPFIRE_STAND_DIST = 0.58

# North Coastal Driftwood & Timber Material Rack geometry
SUPPLY_Y = 2.92
MATERIAL_STAND_DIST = 0.58

# Territorial Raptor's Central Direct Sandy Corridor Y band (blocks naive direct routes, leaves N/S aprons safe)
DINO_CORRIDOR_Y_HALF = 1.30
RIDGE_HALF_X = 0.28
DINO_AGGRO_RADIUS_M = 4.10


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
    """Tall volcanic Coastal Basalt Rock Ridge that screens the bypass trail from the Raptor."""
    rg = layout["ridge"]
    rx, ry = rg["pos"]
    hx, hy = rg["half"]
    return [((rx - hx, ry - hy), (rx + hx, ry + hy))]


def static_obstacles(
    layout: dict,
    include_racks: bool = True,
    include_dino_corridor: bool = False,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """2D AABB obstacles for A* planning.

    When `include_dino_corridor=True`, the Territorial Raptor's central direct sandy
    corridor is treated as a no-go hunting zone so A* naturally routes along the
    Coastal Boulder Ridge Bypass Trail behind the volcanic basalt ridge.
    `win` sets `include_dino_corridor=True`; `lose` sets `include_dino_corridor=False`
    (the ONE strategic Awareness-of-Others decision separating `win` and `lose`).
    """
    obs: list[tuple[tuple[float, float], tuple[float, float]]] = []

    # 1. Coastal Basalt Rock Ridge (solid physical & line-of-sight occluder)
    rg = layout["ridge"]
    rx, ry = rg["pos"]
    hx, hy = rg["half"]
    obs.append(((rx - hx, ry - hy), (rx + hx, ry + hy)))

    # 2. South Beach-Camp Shelter Foundation structural wall footprint (posts span y in [sy-0.18, sy+0.10])
    sx, sy = layout["shelter"]["pos"]
    obs.append(((sx - SHELTER_HALF_X, sy - 0.34), (sx + SHELTER_HALF_X, sy + 0.10)))

    # 2b. South Beach Campfire Stone Hearth & Flint-Striker Rail footprint
    cf = layout["campfire"]
    cx, cy = cf["pos"]
    chx, _ = cf["half"]
    obs.append(((cx - chx, cy - 0.28), (cx + chx, cy + CAMPFIRE_RAIL_Y_OFFSET)))

    # 3. Outer decorative coastal basalt boulders
    for bd in layout["boulders"]:
        bx, by = bd["pos"]
        bhx, bhy = bd["half"]
        obs.append(((bx - bhx, by - bhy), (bx + bhx, by + bhy)))

    # 4. North Driftwood & Timber Material Rack backing log rail
    if include_racks:
        nx, ny = layout["supply_rack"]["pos"]
        obs.append(((nx - 1.54, ny + 0.32), (nx + 1.54, ny + 0.60)))

    # 5. Optional Territorial Raptor Central Sandy Corridor (avoided by `win`, ignored by `lose`)
    if include_dino_corridor:
        side = int(layout["bypass_side"])
        if side > 0:
            obs.append(((-ARENA_HALF_X, -DINO_CORRIDOR_Y_HALF), (rx + hx, DINO_CORRIDOR_Y_HALF)))
        else:
            obs.append(((rx - hx, -DINO_CORRIDOR_Y_HALF), (ARENA_HALF_X, DINO_CORRIDOR_Y_HALF)))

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


def dino_patrol_pose(layout: dict, t: float) -> tuple[float, float, float]:
    """Deterministic smooth figure-8 patrol pose (x, y, yaw) for the Territorial Raptor at time `t`."""
    dp = layout["dino_patrol"]
    x0 = float(dp["x"])
    amp_x = float(dp["amp_x"])
    y_min = float(dp["y_min"])
    y_max = float(dp["y_max"])
    y_mid = 0.5 * (y_min + y_max)
    amp_y = 0.5 * (y_max - y_min)
    omega = float(dp["speed_mps"]) / max(amp_y, 0.25)
    phase = float(dp["phase"])
    direction = float(dp["direction"])

    theta = direction * omega * float(t) + phase
    x = x0 + amp_x * math.sin(2.0 * theta)
    y = y_mid + amp_y * math.sin(theta)
    vx = 2.0 * amp_x * direction * omega * math.cos(2.0 * theta)
    vy = amp_y * direction * omega * math.cos(theta)
    yaw = math.atan2(vy, vx) if math.hypot(vx, vy) > 1e-4 else (math.pi / 2.0 if direction > 0 else -math.pi / 2.0)
    return (x, y, yaw)


def make_layout(seed: int) -> dict:
    """Deterministically generate one tropical island beach-clearing layout from `seed`."""
    rng = random.Random(int(seed) * 2654435761 + 1013904223)

    # 1. Coastal Boulder Ridge Bypass side (+1 = East bypass, -1 = West bypass)
    bypass_side = 1 if (seed % 2 == 0) ^ (rng.random() < 0.25) else -1

    # 2. Coastal Basalt Rock Ridge screening the bypass trail from the Raptor's central corridor
    ridge_x = round(bypass_side * rng.uniform(1.42, 1.66), 3)
    ridge_y = round(rng.uniform(-0.08, 0.08), 3)
    ridge_hy = round(rng.uniform(1.12, 1.22), 3)
    ridge = {
        "pos": [ridge_x, ridge_y],
        "half": [RIDGE_HALF_X, ridge_hy],
    }

    # 3. South Beach-Camp Shelter Foundation (4 timber wall slots + 1 center thatch doorway + hinged door-bar latch)
    shelter_cx = round(bypass_side * rng.uniform(-0.06, 0.22), 3)
    slot_defs = [
        ("wall_slot_0", "wall_beam", SHELTER_SLOT_OFFSETS_X[0]),
        ("wall_slot_1", "wall_beam", SHELTER_SLOT_OFFSETS_X[1]),
        ("door_slot", "door_panel", SHELTER_SLOT_OFFSETS_X[2]),
        ("wall_slot_2", "wall_beam", SHELTER_SLOT_OFFSETS_X[3]),
        ("wall_slot_3", "wall_beam", SHELTER_SLOT_OFFSETS_X[4]),
    ]
    slots = [
        {
            "name": sname,
            "kind": skind,
            "index": idx,
            "pos": [round(shelter_cx + dx, 3), round(SHELTER_Y, 3)],
            "pre_stand": [round(shelter_cx + dx, 3), round(SHELTER_PRE_STAND_Y, 3)],
            "stand": [round(shelter_cx + dx, 3), round(SHELTER_STAND_Y, 3)],
            "stand_yaw": round(-math.pi / 2.0, 4),
        }
        for idx, (sname, skind, dx) in enumerate(slot_defs)
    ]

    latch_x = round(shelter_cx + LATCH_OFFSET_X, 3)
    latch_y = round(SHELTER_Y + LATCH_OFFSET_Y, 3)
    latch = {
        "pos": [latch_x, latch_y],
        "pivot_z": LATCH_PIVOT_Z,
        "grip_len": LATCH_GRIP_LEN,
        "bar_vis_len": LATCH_BAR_VIS_LEN,
        "pre_stand": [latch_x, round(SHELTER_PRE_STAND_Y, 3)],
        "stand": [latch_x, round(latch_y + LATCH_STAND_DIST, 3)],
        "stand_yaw": round(-math.pi / 2.0, 4),
    }

    shelter = {
        "pos": [shelter_cx, round(SHELTER_Y, 3)],
        "half": [SHELTER_HALF_X, SHELTER_HALF_Y],
        "slots": slots,
        "latch": latch,
    }

    # 3b. South Beach Campfire Stone Hearth & Sliding Flint-Striker Carriage (bypass-side flank of camp)
    cf_x = round(shelter_cx + bypass_side * CAMPFIRE_OFFSET_X, 3)
    cf_y = round(CAMPFIRE_Y, 3)
    campfire = {
        "pos": [cf_x, cf_y],
        "half": [CAMPFIRE_HALF_X, CAMPFIRE_HALF_Y],
        "rail_y": round(cf_y + CAMPFIRE_RAIL_Y_OFFSET, 3),
        "striker_x0": round(cf_x + CAMPFIRE_RAIL_X_START, 3),
        "striker_z": CAMPFIRE_STRIKER_Z,
        "travel_m": CAMPFIRE_RAIL_TRAVEL,
        "pre_stand": [cf_x, round(SHELTER_PRE_STAND_Y, 3)],
        "stand": [cf_x, round(cf_y + CAMPFIRE_STAND_DIST, 3)],
        "stand_yaw": round(-math.pi / 2.0, 4),
    }

    # 4. North Driftwood & Timber Material Rack holding 4 wall beams + 1 woven thatch door panel
    supply_cx = round(bypass_side * rng.uniform(0.06, 0.24), 3)
    supply_rack = {"pos": [supply_cx, round(SUPPLY_Y, 3)]}

    rack_offsets = [-1.16, -0.58, 0.0, 0.58, 1.16]
    mat_specs = [
        {"name": "door_panel_0", "kind": "door_panel", "xp": 150.0, "mass": 0.68, "variant": "woven_thatch_door"},
        {"name": "beam_0", "kind": "wall_beam", "xp": 100.0, "mass": 0.58, "variant": "driftwood_oak"},
        {"name": "beam_1", "kind": "wall_beam", "xp": 100.0, "mass": 0.58, "variant": "driftwood_cedar"},
        {"name": "beam_2", "kind": "wall_beam", "xp": 100.0, "mass": 0.58, "variant": "driftwood_palm"},
        {"name": "beam_3", "kind": "wall_beam", "xp": 100.0, "mass": 0.58, "variant": "driftwood_teak"},
    ]
    door_rack_idx = rng.choice([1, 2, 3])
    other_idxs = [i for i in range(5) if i != door_rack_idx]
    rng.shuffle(other_idxs)
    slot_assignment = [door_rack_idx] + other_idxs

    materials: list[dict] = []
    for spec, ridx in zip(mat_specs, slot_assignment):
        mx = round(supply_cx + rack_offsets[ridx] + rng.uniform(-0.035, 0.035), 3)
        my = round(SUPPLY_Y + rng.uniform(-0.025, 0.025), 3)
        myaw = round(rng.uniform(-0.09, 0.09), 4)
        materials.append(
            {
                **spec,
                "rack_index": ridx,
                "pos": [mx, my, 0.0],
                "yaw": myaw,
                "stand": [mx, round(my - MATERIAL_STAND_DIST, 3)],
                "stand_yaw": round(math.pi / 2.0, 4),
            }
        )

    # 5. Roaming Territorial Raptor patrolling the central direct sandy corridor
    # Placed on the dinosaur side far enough that passive patrol (`lose_rule_off`) never collides
    # with the direct haul lane, while unobstructed aggro (`4.10 m`) catches EVERY direct crossing!
    dino_x = round(-bypass_side * rng.uniform(2.50, 2.74), 3)
    dino_patrol = {
        "x": dino_x,
        "amp_x": round(rng.uniform(0.10, 0.16), 3),
        "y_min": round(rng.uniform(-0.90, -0.70), 3),
        "y_max": round(rng.uniform(0.70, 0.90), 3),
        "speed_mps": round(rng.uniform(0.70, 0.86), 3),
        "phase": round(rng.uniform(0.0, 2.0 * math.pi), 4),
        "direction": 1 if rng.random() < 0.5 else -1,
    }

    # 6. Two outer volcanic basalt coastal boulders framing the far dinosaur-side shoreline corners
    b0_x = round(-bypass_side * rng.uniform(3.62, 3.92), 3)
    b0_y = round(rng.uniform(-2.65, -2.05), 3)
    b1_x = round(-bypass_side * rng.uniform(3.60, 3.90), 3)
    b1_y = round(rng.uniform(2.10, 2.65), 3)
    boulders = [
        {
            "name": "coastal_boulder_0",
            "pos": [b0_x, b0_y],
            "half": [0.36, 0.32],
            "yaw": round(rng.uniform(-0.22, 0.22), 4),
        },
        {
            "name": "coastal_boulder_1",
            "pos": [b1_x, b1_y],
            "half": [0.34, 0.36],
            "yaw": round(rng.uniform(-0.22, 0.22), 4),
        },
    ]

    # 7. Robot start pose on the South Beach-Camp Apron (clearly clear of campfire, shelter, ridge, & dino corridor)
    rx = round(ridge_x + bypass_side * rng.uniform(0.85, 1.38), 3)
    ry = round(rng.uniform(-2.06, -1.82), 3)
    ryaw = round(math.pi / 2.0 + rng.uniform(-0.20, 0.20), 4)
    robot_start = {"pos": [rx, ry], "yaw": ryaw}

    # 8. Seeded tropical afternoon sunlight variation
    lighting = {
        "sun_azimuth_deg": round(rng.uniform(-32.0, 32.0), 2),
        "warm_tint": round(rng.uniform(0.40, 0.72), 3),
    }

    return {
        "version": LAYOUT_VERSION,
        "seed": int(seed),
        "bypass_side": int(bypass_side),
        "ridge": ridge,
        "shelter": shelter,
        "campfire": campfire,
        "supply_rack": supply_rack,
        "materials": materials,
        "dino_patrol": dino_patrol,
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
    """Audit beach clearing geometry, clearances, ridge occlusion, and path separation without physics."""
    layout = make_layout(int(seed))
    problems: list[str] = []

    obs_direct = static_obstacles(layout, include_racks=True, include_dino_corridor=False)
    obs_safe = static_obstacles(layout, include_racks=True, include_dino_corridor=True)
    occs = occluder_boxes(layout)

    side = int(layout["bypass_side"])
    rg = layout["ridge"]
    if side > 0:
        bypass_width = ARENA_HALF_X - (rg["pos"][0] + rg["half"][0])
        bypass_mid_x = 0.5 * (ARENA_HALF_X + rg["pos"][0] + rg["half"][0])
    else:
        bypass_width = (rg["pos"][0] - rg["half"][0]) - (-ARENA_HALF_X)
        bypass_mid_x = 0.5 * (-ARENA_HALF_X + rg["pos"][0] - rg["half"][0])

    if bypass_width < MIN_PASSAGE_M + 0.60:
        problems.append(f"coastal boulder ridge bypass too narrow ({bypass_width:.2f} m)")

    rstart = tuple(layout["robot_start"]["pos"])
    if not point_clear(rstart, obs_safe, ROBOT_CLEARANCE_LOADED):
        problems.append("robot start pose not clear of obstacles or dinosaur corridor")

    lstand = tuple(layout["shelter"]["latch"]["stand"])
    lpre = tuple(layout["shelter"]["latch"]["pre_stand"])
    if not point_clear(lpre, obs_safe, ROBOT_CLEARANCE_FREE):
        problems.append("shelter doorway latch pre_stand pose blocked")
    if not point_clear(lstand, obs_safe, ROBOT_CLEARANCE_FREE):
        problems.append("shelter doorway latch stand pose blocked")

    cf = layout["campfire"]
    cf_pre = tuple(cf["pre_stand"])
    cf_stand = tuple(cf["stand"])
    if not point_clear(cf_pre, obs_safe, ROBOT_CLEARANCE_LOADED):
        problems.append("beach campfire pre_stand pose blocked")
    if not point_clear(cf_stand, obs_safe, ROBOT_CLEARANCE_FREE):
        problems.append("beach campfire stand pose blocked")

    # Verify obstacle non-overlap between basalt ridge, shelter foundation, campfire hearth, and outer boulders
    sx, sy = layout["shelter"]["pos"]
    cx, cy = cf["pos"]
    named_boxes = [
        ("ridge", ((rg["pos"][0] - rg["half"][0], rg["pos"][1] - rg["half"][1]), (rg["pos"][0] + rg["half"][0], rg["pos"][1] + rg["half"][1]))),
        ("shelter", ((sx - SHELTER_HALF_X, sy - 0.34), (sx + SHELTER_HALF_X, sy + 0.16))),
        ("campfire", ((cx - cf["half"][0], cy - 0.28), (cx + cf["half"][0], cy + CAMPFIRE_RAIL_Y_OFFSET))),
    ]
    for bd in layout["boulders"]:
        named_boxes.append(
            (bd["name"], ((bd["pos"][0] - bd["half"][0], bd["pos"][1] - bd["half"][1]), (bd["pos"][0] + bd["half"][0], bd["pos"][1] + bd["half"][1])))
        )
    for i in range(len(named_boxes)):
        for j in range(i + 1, len(named_boxes)):
            if boxes_overlap(named_boxes[i][1], named_boxes[j][1], margin=0.30):
                problems.append(f"obstacles overlap: {named_boxes[i][0]} and {named_boxes[j][0]}")

    # Pair each material with its matching slot (4 wall beams -> 4 wall slots, 1 door panel -> door_slot)
    wall_slots = [s for s in layout["shelter"]["slots"] if s["kind"] == "wall_beam"]
    door_slot = [s for s in layout["shelter"]["slots"] if s["kind"] == "door_panel"][0]
    wall_mats = [m for m in layout["materials"] if m["kind"] == "wall_beam"]
    door_mat = [m for m in layout["materials"] if m["kind"] == "door_panel"][0]
    pairs = list(zip(wall_mats, wall_slots)) + [(door_mat, door_slot)]

    safe_roundtrip_total = 0.0
    direct_roundtrip_total = 0.0
    min_passive_dino_clearance = 99.0
    max_direct_corridor_dino_dist = 0.0

    dp = layout["dino_patrol"]
    dino_pts = [
        (dp["x"] + dp["amp_x"] * sgn, y)
        for sgn in (-1.0, 1.0)
        for y in (dp["y_min"], 0.0, dp["y_max"])
    ]

    for mat, sl in pairs:
        mstand = tuple(mat["stand"])
        spre = tuple(sl["pre_stand"])
        sstand = tuple(sl["stand"])
        if not point_clear(mstand, obs_safe, ROBOT_CLEARANCE_LOADED):
            problems.append(f"{mat['name']} stand pose blocked")
        if not point_clear(spre, obs_safe, ROBOT_CLEARANCE_LOADED):
            problems.append(f"{sl['name']} pre_stand pose blocked")
        if not point_clear(sstand, obs_safe, ROBOT_CLEARANCE_FREE):
            problems.append(f"{sl['name']} stand pose blocked")

        p_safe = shortest_path_2d(mstand, spre, obs_safe, clearance=ROBOT_CLEARANCE_LOADED)
        p_direct = shortest_path_2d(mstand, spre, obs_direct, clearance=ROBOT_CLEARANCE_LOADED)
        if p_safe is None:
            problems.append(f"no safe ridge bypass path for {mat['name']} -> {sl['name']}")
        else:
            safe_roundtrip_total += 2.0 * path_length(p_safe)
        if p_direct is None:
            problems.append(f"no direct beach path for {mat['name']} -> {sl['name']}")
        else:
            direct_roundtrip_total += 2.0 * path_length(p_direct)
            for a, b in zip(p_direct, p_direct[1:]):
                for dpt in dino_pts:
                    min_passive_dino_clearance = min(
                        min_passive_dino_clearance, _point_to_segment_dist(dpt, a, b)
                    )
                # Find worst-case distance to Raptor at y=0 crossing of direct path
                if (a[1] >= 0.0 >= b[1]) or (b[1] >= 0.0 >= a[1]):
                    frac = (0.0 - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > 1e-6 else 0.5
                    cross_x = a[0] + frac * (b[0] - a[0])
                    worst_d = max(math.hypot(cross_x - dpt[0], 0.0 - dpt[1]) for dpt in dino_pts)
                    max_direct_corridor_dino_dist = max(max_direct_corridor_dino_dist, worst_d)

    if shortest_path_2d(rstart, lpre, obs_safe, clearance=ROBOT_CLEARANCE_FREE) is None:
        problems.append("no safe path from robot start to shelter doorway latch")
    if shortest_path_2d(rstart, cf_pre, obs_safe, clearance=ROBOT_CLEARANCE_FREE) is None:
        problems.append("no safe path from robot start to beach campfire hearth")

    if min_passive_dino_clearance < (ROBOT_RADIUS + DINO_RADIUS + 0.22):
        problems.append(
            f"passive dinosaur patrol too close to direct beach lane ({min_passive_dino_clearance:.2f} m)"
        )

    if max_direct_corridor_dino_dist > (DINO_AGGRO_RADIUS_M - 0.10):
        problems.append(
            f"direct crossing ({max_direct_corridor_dino_dist:.2f} m) could escape Raptor aggro ({DINO_AGGRO_RADIUS_M:.2f} m)"
        )

    if direct_roundtrip_total >= safe_roundtrip_total - 2.5:
        problems.append(
            f"direct beach corridor ({direct_roundtrip_total:.2f} m) not clearly shorter than ridge bypass ({safe_roundtrip_total:.2f} m)"
        )

    if not line_of_sight_blocked((dp["x"], 0.0), (bypass_mid_x, 0.0), occs):
        problems.append("coastal basalt rock ridge does not screen bypass trail from Territorial Raptor")

    return {
        "bypass_width_m": round(bypass_width, 3),
        "safe_route_m": round(safe_roundtrip_total, 2),
        "direct_route_m": round(direct_roundtrip_total, 2),
        "route_saving_m": round(safe_roundtrip_total - direct_roundtrip_total, 2),
        "dino_passive_clearance_m": round(min_passive_dino_clearance, 3),
        "dino_speed_mps": round(float(dp["speed_mps"]), 3),
        "problems": problems,
        "layout": layout,
    }
