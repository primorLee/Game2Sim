"""Deterministic Chernarus village layout generator, patrol kinematics, and 2D A* pathfinder.

Pure Python stdlib only — zero simulator imports so `scan_layouts.py` and pure-Python
CI unit tests execute instantaneously across hundreds of seeds.
"""

from __future__ import annotations

import heapq
import math
import random

from env.detect import line_of_sight_blocked
from env.rules import SUPPLY_NAMES

ARENA_HALF_X = 6.0
ARENA_HALF_Y = 4.8

ROBOT_CLEARANCE_FREE = 0.44
ROBOT_CLEARANCE_LOADED = 0.48

# Hinged cottage door physical constants (shared by layout, scene, sim, and tests)
DOOR_LEAF_LEN = 0.52
DOOR_HANDLE_R = 0.42
DOOR_HANDLE_Z = 0.62
SHELF_TOP_Z = 0.34
CRATE_DECK_Z = 0.26

# Supply physical catalog: mass (kg), display label, slot height offset
SUPPLY_CATALOG = {
    "food_1": {"label": "Canned Beans", "mass": 0.42, "category": "food"},
    "food_2": {"label": "Water Canteen", "mass": 0.55, "category": "food"},
    "med_1": {"label": "Bandage Roll", "mass": 0.35, "category": "medical"},
    "tool_1": {"label": "Crowbar Tool", "mass": 0.62, "category": "tool"},
}


def make_layout(seed: int) -> dict:
    """Build a deterministic Chernarus village scavenging layout from `seed`."""
    rng = random.Random(int(seed) * 10007 + 7331)

    # 1. North cottage row (Cottage 1 NW with hinged door_1, Cottage 2 N-Mid open porch, Cottage 3 NE with hinged door_2)
    c1_x = round(-3.22 + rng.uniform(-0.18, 0.18), 3)
    c1_y = round(2.96 + rng.uniform(-0.08, 0.10), 3)

    c2_x = round(0.00 + rng.uniform(-0.20, 0.20), 3)
    c2_y = round(2.98 + rng.uniform(-0.08, 0.10), 3)

    c3_x = round(3.22 + rng.uniform(-0.18, 0.18), 3)
    c3_y = round(2.96 + rng.uniform(-0.08, 0.10), 3)

    cottages = [
        {
            "name": "cottage_1",
            "label": "West Timber Cottage",
            "pos": [c1_x, c1_y],
            "half_w": 0.88,
            "depth": 0.96,
            "door_name": "door_1",
            "hinge_pos": [round(c1_x - 0.38, 3), round(c1_y - 0.07, 3)],
            "door_stand": [round(c1_x + 0.14, 3), round(c1_y - 0.80, 3)],
            "door_stand_yaw": round(math.pi / 2.0, 5),
            "wall_tint": [round(0.76 + rng.uniform(-0.04, 0.04), 3), round(0.74 + rng.uniform(-0.04, 0.04), 3), round(0.67 + rng.uniform(-0.04, 0.04), 3)],
        },
        {
            "name": "cottage_2",
            "label": "Central Supply Shed",
            "pos": [c2_x, c2_y],
            "half_w": 1.04,
            "depth": 0.96,
            "door_name": None,
            "hinge_pos": None,
            "door_stand": None,
            "door_stand_yaw": round(math.pi / 2.0, 5),
            "wall_tint": [round(0.67 + rng.uniform(-0.04, 0.04), 3), round(0.72 + rng.uniform(-0.04, 0.04), 3), round(0.66 + rng.uniform(-0.04, 0.04), 3)],
        },
        {
            "name": "cottage_3",
            "label": "East Plaster Cottage",
            "pos": [c3_x, c3_y],
            "half_w": 0.88,
            "depth": 0.96,
            "door_name": "door_2",
            "hinge_pos": [round(c3_x - 0.38, 3), round(c3_y - 0.07, 3)],
            "door_stand": [round(c3_x + 0.14, 3), round(c3_y - 0.80, 3)],
            "door_stand_yaw": round(math.pi / 2.0, 5),
            "wall_tint": [round(0.74 + rng.uniform(-0.04, 0.04), 3), round(0.70 + rng.uniform(-0.04, 0.04), 3), round(0.62 + rng.uniform(-0.04, 0.04), 3)],
        },
    ]

    # 2. Four cottage shelf spots -> deterministically permute the 4 essential supplies across them per seed!
    shelf_slots = [
        {
            "slot_id": "c1_shelf",
            "cottage": "cottage_1",
            "door_name": "door_1",
            "pos": [round(c1_x + 0.04, 3), round(c1_y + 0.10, 3), SHELF_TOP_Z],
            "stand": [round(c1_x + 0.10, 3), round(c1_y - 0.56, 3)],
            "pre_stand": [round(c1_x + 0.10, 3), round(c1_y - 1.15, 3)],
            "stand_yaw": round(math.pi / 2.0, 5),
            "side": "west",
        },
        {
            "slot_id": "c2_shelf_l",
            "cottage": "cottage_2",
            "door_name": None,
            "pos": [round(c2_x - 0.44, 3), round(c2_y + 0.10, 3), SHELF_TOP_Z],
            "stand": [round(c2_x - 0.44, 3), round(c2_y - 0.54, 3)],
            "pre_stand": [round(c2_x - 0.44, 3), round(c2_y - 0.88, 3)],
            "stand_yaw": round(math.pi / 2.0, 5),
            "side": "center",
        },
        {
            "slot_id": "c2_shelf_r",
            "cottage": "cottage_2",
            "door_name": None,
            "pos": [round(c2_x + 0.44, 3), round(c2_y + 0.10, 3), SHELF_TOP_Z],
            "stand": [round(c2_x + 0.44, 3), round(c2_y - 0.54, 3)],
            "pre_stand": [round(c2_x + 0.44, 3), round(c2_y - 0.88, 3)],
            "stand_yaw": round(math.pi / 2.0, 5),
            "side": "center",
        },
        {
            "slot_id": "c3_shelf",
            "cottage": "cottage_3",
            "door_name": "door_2",
            "pos": [round(c3_x + 0.04, 3), round(c3_y + 0.10, 3), SHELF_TOP_Z],
            "stand": [round(c3_x + 0.10, 3), round(c3_y - 0.56, 3)],
            "pre_stand": [round(c3_x + 0.10, 3), round(c3_y - 1.15, 3)],
            "stand_yaw": round(math.pi / 2.0, 5),
            "side": "east",
        },
    ]

    supply_perm = list(SUPPLY_NAMES)
    rng.shuffle(supply_perm)
    supplies = []
    for sname, sslot in zip(supply_perm, shelf_slots):
        cat = SUPPLY_CATALOG[sname]
        supplies.append(
            {
                "name": sname,
                "label": cat["label"],
                "category": cat["category"],
                "mass": cat["mass"],
                "cottage": sslot["cottage"],
                "door_name": sslot["door_name"],
                "slot_id": sslot["slot_id"],
                "pos": list(sslot["pos"]),
                "stand": list(sslot["stand"]),
                "pre_stand": list(sslot["pre_stand"]),
                "stand_yaw": sslot["stand_yaw"],
                "side": sslot["side"],
            }
        )

    # 3. Fence + dense pine hedge occluder screens separating Central Village Street from stealth corridors
    nf_y = round(0.92 + rng.uniform(-0.04, 0.04), 3)
    gate_half = round(0.92 + rng.uniform(-0.06, 0.08), 3)  # central street gate width 1.72..2.00 m
    nf_west_outer = round(-3.76 + rng.uniform(-0.08, 0.08), 3)
    nf_east_outer = round(3.76 + rng.uniform(-0.08, 0.08), 3)

    sf_y = round(-2.08 + rng.uniform(-0.04, 0.04), 3)
    sf_west_outer = round(-3.82 + rng.uniform(-0.08, 0.08), 3)
    sf_east_outer = round(3.68 + rng.uniform(-0.08, 0.08), 3)

    fences = [
        {
            "name": "fence_nw",
            "x_min": nf_west_outer,
            "x_max": round(-gate_half, 3),
            "y_center": nf_y,
            "half_t": 0.11,
            "height": 1.48,
        },
        {
            "name": "fence_ne",
            "x_min": round(gate_half, 3),
            "x_max": nf_east_outer,
            "y_center": nf_y,
            "half_t": 0.11,
            "height": 1.48,
        },
        {
            "name": "fence_south",
            "x_min": sf_west_outer,
            "x_max": sf_east_outer,
            "y_center": sf_y,
            "half_t": 0.12,
            "height": 1.50,
        },
    ]

    # 4. Treeline Extraction Stash Crate (SW sanctuary behind south hedge) with 4 recessed compartment slots
    crate_x = round(-4.20 + rng.uniform(-0.18, 0.18), 3)
    crate_y = round(-4.22 + rng.uniform(-0.06, 0.06), 3)
    crate_half_x = 0.56
    crate_half_y = 0.17
    slot_dxs = (-0.39, -0.13, 0.13, 0.39)
    crate_slots = []
    for idx, dx in enumerate(slot_dxs):
        sx = round(crate_x + dx, 3)
        crate_slots.append(
            {
                "index": idx,
                "pos": [sx, crate_y, CRATE_DECK_Z],
                "stand": [sx, round(crate_y + 0.66, 3)],
                "stand_yaw": round(-math.pi / 2.0, 5),
            }
        )

    stash_crate = {
        "pos": [crate_x, crate_y],
        "half_x": crate_half_x,
        "half_y": crate_half_y,
        "deck_z": CRATE_DECK_Z,
        "apron_radius": 2.35,
        "drop_spots": [
            [round(crate_x + 1.18, 3), round(crate_y + 0.52, 3)],
            [round(crate_x + 1.42, 3), round(crate_y + 0.86, 3)],
            [round(crate_x + 1.66, 3), round(crate_y + 0.52, 3)],
            [round(crate_x + 1.90, 3), round(crate_y + 0.86, 3)],
        ],
        "slots": crate_slots,
    }

    # 5. Robot starting pose in the sheltered SW treeline sanctuary next to the Extraction Stash Crate
    robot_start = {
        "pos": [round(crate_x + 1.30 + rng.uniform(-0.16, 0.16), 3), round(-3.26 + rng.uniform(-0.10, 0.10), 3)],
        "yaw": round(0.35 + rng.uniform(-0.20, 0.20), 3),
    }

    # 6. Central Village Gravel Street Infected patrol loop (deterministic per seed)
    px_half = round(2.32 + rng.uniform(-0.14, 0.14), 3)
    py_south = round(-1.26 + rng.uniform(-0.04, 0.04), 3)
    py_north = round(0.18 + rng.uniform(-0.04, 0.04), 3)
    patrol_dir = 1 if rng.random() < 0.5 else -1
    waypoints = [
        [-px_half, py_south],
        [px_half, py_south],
        [px_half, py_north],
        [-px_half, py_north],
    ]
    if patrol_dir < 0:
        waypoints = [waypoints[0], waypoints[3], waypoints[2], waypoints[1]]

    patrol = {
        "waypoints": waypoints,
        "speed": round(0.84 + rng.uniform(-0.05, 0.07), 3),
        "phase": round(rng.uniform(0.0, 1.0), 4),
        "direction": patrol_dir,
        "street_y": round(0.5 * (py_south + py_north), 3),
    }

    # 7. Shielded stealth wait pockets (behind the 4 fence ends & cottage approach cover, 100% safe from Infected!)
    cover_spots = {
        "sw": [round(sf_west_outer - 0.36, 3), round(sf_y - 0.98, 3)],
        "se": [round(sf_east_outer + 0.42, 3), round(sf_y - 0.98, 3)],
        "nw": [round(nf_west_outer - 0.36, 3), round(nf_y + 0.80, 3)],
        "ne": [round(nf_east_outer + 0.36, 3), round(nf_y + 0.80, 3)],
        "c2_wait_w": [round(-3.02, 3), round(nf_y + 0.88, 3)],
        "c2_wait_e": [round(3.02, 3), round(nf_y + 0.88, 3)],
    }

    # 8. Decorative village roadside props placed strictly outside navigable corridors
    props = [
        {"kind": "well", "pos": [round(-1.68 + rng.uniform(-0.12, 0.12), 3), round(3.38, 3)]},
        {"kind": "woodpile", "pos": [round(1.68 + rng.uniform(-0.12, 0.12), 3), round(3.38, 3)]},
        {"kind": "barrels", "pos": [round(0.0 + rng.uniform(-0.6, 0.6), 3), round(sf_y - 0.42, 3)]},
    ]

    # 9. Overcast Chernarus atmosphere tint per seed
    sky_tint = round(rng.uniform(-0.025, 0.025), 4)

    return {
        "seed": int(seed),
        "cottages": cottages,
        "supplies": supplies,
        "fences": fences,
        "stash_crate": stash_crate,
        "robot_start": robot_start,
        "patrol": patrol,
        "cover_spots": cover_spots,
        "props": props,
        "sky_tint": sky_tint,
    }


def infected_patrol_pose(layout: dict, t: float) -> tuple[tuple[float, float], tuple[float, float]]:
    """Deterministic (xy, unit_facing_xy) of the patrolling Infected along its street rectangle at time `t`."""
    pat = layout["patrol"]
    wpts = pat["waypoints"]
    segs = []
    total_len = 0.0
    n = len(wpts)
    for i in range(n):
        p0 = wpts[i]
        p1 = wpts[(i + 1) % n]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        segs.append((p0, p1, L))
        total_len += L
    dist = (float(pat["phase"]) * total_len + float(pat["speed"]) * max(0.0, float(t))) % total_len
    acc = 0.0
    for p0, p1, L in segs:
        if dist <= acc + L or L < 1e-9:
            u = (dist - acc) / max(L, 1e-9)
            x = p0[0] + u * (p1[0] - p0[0])
            y = p0[1] + u * (p1[1] - p0[1])
            fx = (p1[0] - p0[0]) / max(L, 1e-9)
            fy = (p1[1] - p0[1]) / max(L, 1e-9)
            return (x, y), (fx, fy)
        acc += L
    p0, p1, L = segs[0]
    return (p0[0], p0[1]), ((p1[0] - p0[0]) / max(L, 1e-9), (p1[1] - p0[1]) / max(L, 1e-9))


def los_occluder_boxes(layout: dict) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """2D AABB list of solid LOS occluders (fences/hedges + cottage walls) blocking Infected vision."""
    boxes: list[tuple[tuple[float, float], tuple[float, float]]] = []
    for f in layout["fences"]:
        boxes.append(((f["x_min"], f["y_center"] - f["half_t"]), (f["x_max"], f["y_center"] + f["half_t"])))
    for c in layout["cottages"]:
        cx, cy = c["pos"]
        hw, dp = c["half_w"], c["depth"]
        boxes.append(((cx - hw, cy), (cx + hw, cy + dp)))
    return boxes


def static_obstacles(layout: dict, allow_street: bool = True) -> list[tuple[float, float, float, float]]:
    """Return 2D AABB obstacles `(x_min, y_min, x_max, y_max)` for collision-free mobile-base routing.

    When `allow_street=False` (stealth routing), adds a virtual keep-out zone across the patrolled
    Central Village Gravel Street so A* routes cleanly through the quiet rear hedge corridor and
    outer crossings instead of down the exposed central street.
    """
    obs: list[tuple[float, float, float, float]] = []

    # Fences / hedges
    for f in layout["fences"]:
        obs.append((f["x_min"], f["y_center"] - f["half_t"], f["x_max"], f["y_center"] + f["half_t"]))

    # Cottages (whole footprint; robot stands cleanly in front of `y_door - 0.54`)
    for c in layout["cottages"]:
        cx, cy = c["pos"]
        hw, dp = c["half_w"], c["depth"]
        obs.append((cx - hw, cy, cx + hw, cy + dp))
        # Also protect the open-door swing strip along the west jamb so driving never hits an open door leaf
        if c["door_name"] is not None:
            hx, hy = c["hinge_pos"]
            obs.append((hx - 0.04, hy - DOOR_LEAF_LEN - 0.02, hx + 0.03, hy + 0.02))

    # Extraction Stash Crate
    cr = layout["stash_crate"]
    cx, cy = cr["pos"]
    obs.append((cx - cr["half_x"], cy - cr["half_y"], cx + cr["half_x"], cy + cr["half_y"]))

    # Decorative props
    for pr in layout["props"]:
        px, py = pr["pos"]
        if pr["kind"] == "barrels":
            obs.append((px - 0.32, py - 0.22, px + 0.32, py + 0.22))
        else:
            obs.append((px - 0.36, py - 0.36, px + 0.36, py + 0.36))

    if not allow_street:
        # Virtual stealth exclusion across central village street between fence edges
        nf_y = layout["fences"][0]["y_center"]
        sf_y = layout["fences"][2]["y_center"]
        obs.append((-3.85, sf_y - 0.05, 3.70, nf_y + 0.05))

    return obs


def point_clear(
    pt: tuple[float, float],
    obstacles: list[tuple[float, float, float, float]],
    clearance: float,
) -> bool:
    x, y = pt
    if abs(x) > ARENA_HALF_X - clearance or abs(y) > ARENA_HALF_Y - clearance:
        return False
    for x0, y0, x1, y1 in obstacles:
        if (x0 - clearance) <= x <= (x1 + clearance) and (y0 - clearance) <= y <= (y1 + clearance):
            return False
    return True


def _segment_clear(
    p0: tuple[float, float],
    p1: tuple[float, float],
    obstacles: list[tuple[float, float, float, float]],
    clearance: float,
    sample_step: float = 0.08,
) -> bool:
    dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(1, int(math.ceil(dist / sample_step)))
    for k in range(n + 1):
        u = k / n
        if not point_clear((p0[0] + u * (p1[0] - p0[0]), p0[1] + u * (p1[1] - p0[1])), obstacles, clearance):
            return False
    return True


def shortest_path_2d(
    start: tuple[float, float],
    goal: tuple[float, float],
    obstacles: list[tuple[float, float, float, float]],
    clearance: float = ROBOT_CLEARANCE_FREE,
    step: float = 0.25,
) -> list[tuple[float, float]] | None:
    """8-connected grid A* with exact string-pulling smoothing."""
    s = (float(start[0]), float(start[1]))
    g = (float(goal[0]), float(goal[1]))
    if _segment_clear(s, g, obstacles, clearance):
        return [s, g]

    nx = int(round((2.0 * ARENA_HALF_X) / step))
    ny = int(round((2.0 * ARENA_HALF_Y) / step))

    def to_grid(pt: tuple[float, float]) -> tuple[int, int]:
        ix = max(0, min(nx, int(round((pt[0] + ARENA_HALF_X) / step))))
        iy = max(0, min(ny, int(round((pt[1] + ARENA_HALF_Y) / step))))
        return (ix, iy)

    def to_world(cell: tuple[int, int]) -> tuple[float, float]:
        return (-ARENA_HALF_X + cell[0] * step, -ARENA_HALF_Y + cell[1] * step)

    def nearest_free(pt: tuple[float, float]) -> tuple[int, int] | None:
        c0 = to_grid(pt)
        if point_clear(to_world(c0), obstacles, clearance):
            return c0
        best = None
        best_d = 1e9
        for r in range(1, 7):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    cand = (c0[0] + dx, c0[1] + dy)
                    if 0 <= cand[0] <= nx and 0 <= cand[1] <= ny:
                        w = to_world(cand)
                        if point_clear(w, obstacles, clearance):
                            d = math.hypot(w[0] - pt[0], w[1] - pt[1])
                            if d < best_d:
                                best_d = d
                                best = cand
            if best is not None:
                return best
        return None

    sc = nearest_free(s)
    gc = nearest_free(g)
    if sc is None or gc is None:
        return None

    free_cache: dict[tuple[int, int], bool] = {}

    def is_free(c: tuple[int, int]) -> bool:
        v = free_cache.get(c)
        if v is None:
            v = point_clear(to_world(c), obstacles, clearance)
            free_cache[c] = v
        return v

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

    pq: list[tuple[float, float, tuple[int, int]]] = [(0.0, 0.0, sc)]
    came: dict[tuple[int, int], tuple[int, int] | None] = {sc: None}
    cost: dict[tuple[int, int], float] = {sc: 0.0}

    found = False
    while pq:
        _, cg, cur = heapq.heappop(pq)
        if cur == gc:
            found = True
            break
        if cg > cost.get(cur, 1e18) + 1e-9:
            continue
        cx, cy = cur
        for dx, dy, dc in nbrs:
            nxt = (cx + dx, cy + dy)
            if not (0 <= nxt[0] <= nx and 0 <= nxt[1] <= ny):
                continue
            if not is_free(nxt):
                continue
            if dx != 0 and dy != 0:
                if not (is_free((cx + dx, cy)) and is_free((cx, cy + dy))):
                    continue
            ng = cg + dc
            if ng < cost.get(nxt, 1e18) - 1e-9:
                cost[nxt] = ng
                came[nxt] = cur
                h = math.hypot((gc[0] - nxt[0]) * step, (gc[1] - nxt[1]) * step)
                heapq.heappush(pq, (ng + h, ng, nxt))

    if not found:
        return None

    cells = []
    cur: tuple[int, int] | None = gc
    while cur is not None:
        cells.append(cur)
        cur = came[cur]
    cells.reverse()

    raw = [s] + [to_world(c) for c in cells] + [g]
    # String-pulling shortcut smoothing
    smooth = [raw[0]]
    idx = 0
    while idx < len(raw) - 1:
        far = len(raw) - 1
        while far > idx + 1:
            if _segment_clear(raw[idx], raw[far], obstacles, clearance):
                break
            far -= 1
        smooth.append(raw[far])
        idx = far
    return smooth


def path_length(pts: list[tuple[float, float]] | None) -> float:
    if not pts or len(pts) < 2:
        return float("inf")
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def describe_layout(seed: int) -> dict:
    """Audit all geometric, stealth-occlusion, reachability, and path invariants for `seed`."""
    layout = make_layout(int(seed))
    problems: list[str] = []

    obs_street = static_obstacles(layout, allow_street=True)
    obs_stealth = static_obstacles(layout, allow_street=False)
    occluders = los_occluder_boxes(layout)

    start = tuple(layout["robot_start"]["pos"])
    if not point_clear(start, obs_stealth, ROBOT_CLEARANCE_FREE):
        problems.append("robot start overlaps static obstacle or street zone")

    # Verify all 4 stash crate slots and drop spots are clear and reachable
    crate = layout["stash_crate"]
    for sl in crate["slots"]:
        st = tuple(sl["stand"])
        if not point_clear(st, obs_stealth, ROBOT_CLEARANCE_LOADED):
            problems.append(f"stash slot {sl['index']} stand pose blocked")
        if shortest_path_2d(start, st, obs_stealth, ROBOT_CLEARANCE_LOADED) is None:
            problems.append(f"stash slot {sl['index']} unreachable via stealth corridor")

    # Verify all 2 cottage door stands and all 4 supply stands are reachable on BOTH stealth & direct routes
    stealth_total_m = 0.0
    direct_total_m = 0.0
    for c in layout["cottages"]:
        if c["door_name"] is not None:
            ds = tuple(c["door_stand"])
            if not point_clear(ds, obs_stealth, ROBOT_CLEARANCE_FREE):
                problems.append(f"{c['door_name']} stand pose blocked")
            # Verify door leaf clears base box at door_stand (min dist to base corner > DOOR_LEAF_LEN)
            hx, hy = c["hinge_pos"]
            corner_dx = (ds[0] - 0.25) - hx
            corner_dy = (ds[1] + 0.25) - hy
            if math.hypot(corner_dx, corner_dy) <= DOOR_LEAF_LEN + 0.02:
                problems.append(f"{c['door_name']} swing clips robot base at door_stand")
            if shortest_path_2d(start, ds, obs_stealth, ROBOT_CLEARANCE_FREE) is None:
                problems.append(f"{c['door_name']} unreachable via stealth corridor")

    for sup in layout["supplies"]:
        st = tuple(sup["stand"])
        if not point_clear(st, obs_stealth, ROBOT_CLEARANCE_FREE):
            problems.append(f"{sup['name']} stand pose blocked")
        p_st = shortest_path_2d(start, st, obs_stealth, ROBOT_CLEARANCE_LOADED)
        p_dr = shortest_path_2d(start, st, obs_street, ROBOT_CLEARANCE_LOADED)
        if p_st is None:
            problems.append(f"{sup['name']} unreachable via stealth corridor")
        else:
            stealth_total_m += path_length(p_st)
        if p_dr is None:
            problems.append(f"{sup['name']} unreachable via direct street")
        else:
            direct_total_m += path_length(p_dr)

    # Verify extraction stash stand poses & SW/SE wait pockets are 100% occluded from entire patrol loop
    pat_wpts = layout["patrol"]["waypoints"]
    pat_samples = []
    for i in range(len(pat_wpts)):
        p0, p1 = pat_wpts[i], pat_wpts[(i + 1) % len(pat_wpts)]
        for k in range(5):
            u = k / 5.0
            pat_samples.append((p0[0] + u * (p1[0] - p0[0]), p0[1] + u * (p1[1] - p0[1])))

    for key in ("sw", "se", "nw", "ne"):
        cp = tuple(layout["cover_spots"][key])
        if not point_clear(cp, obs_stealth, ROBOT_CLEARANCE_LOADED):
            problems.append(f"cover spot {key} blocked")
        if any(not line_of_sight_blocked(ep, cp, occluders) for ep in pat_samples):
            problems.append(f"cover spot {key} not fully occluded from Infected patrol")

    for sl in crate["slots"]:
        st = tuple(sl["stand"])
        if any(not line_of_sight_blocked(ep, st, occluders) for ep in pat_samples):
            problems.append(f"stash slot {sl['index']} stand not occluded from Infected patrol")

    # Verify direct central street is genuinely shorter than the rear hedge stealth corridor
    if direct_total_m >= stealth_total_m:
        problems.append("direct street path is not shorter than stealth corridor")

    # Verify Infected patrol clears fences and leaves room on street centerline
    nf_y = layout["fences"][0]["y_center"]
    sf_y = layout["fences"][2]["y_center"]
    py_s = min(p[1] for p in pat_wpts)
    py_n = max(p[1] for p in pat_wpts)
    if (nf_y - 0.11) - py_n < 0.45 or py_s - (sf_y + 0.12) < 0.45:
        problems.append("Infected patrol too close to street fences")
    if (py_n - py_s) < 1.25:
        problems.append("Central street patrol rectangle too narrow for central lane")

    west_crossing_w = round(layout["fences"][0]["x_min"] - (-ARENA_HALF_X), 3)
    east_crossing_w = round(ARENA_HALF_X - layout["fences"][1]["x_max"], 3)
    central_gate_w = round(layout["fences"][1]["x_min"] - layout["fences"][0]["x_max"], 3)

    return {
        "stealth_route_m": round(stealth_total_m, 2),
        "direct_route_m": round(direct_total_m, 2),
        "patrol_speed_mps": layout["patrol"]["speed"],
        "west_crossing_m": west_crossing_w,
        "east_crossing_m": east_crossing_w,
        "central_gate_m": central_gate_w,
        "problems": problems,
        "layout": layout,
    }
