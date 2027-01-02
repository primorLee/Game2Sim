"""Procedural Cyclops Engine Room layout generator, A* planner, and invariant checker.

Pure Python 3.9+ standard library only (zero simulator dependencies), so
`scan_layouts.py` and `python -S -m unittest` run cleanly in CI.
"""

from __future__ import annotations

import heapq
import math
import random

from env.detect import line_of_sight_blocked

LAYOUT_VERSION = "1.0"

# Cyclops submarine engine compartment extents (meters)
ARENA_HALF_X = 4.60
ARENA_HALF_Y = 3.80

# Robot & sweeping electrical arc hazard physical envelopes
ROBOT_RADIUS = 0.36
ROBOT_CLEARANCE_FREE = 0.42
ROBOT_CLEARANCE_LOADED = 0.48
ARC_EMITTER_RADIUS = 0.28
MIN_PASSAGE_M = 1.15

# North Bulkhead: 4 Engine Power-Cell Bays (2 Port, 2 Starboard around central Reactor Core)
ENGINE_BAY_Y = 2.90
ENGINE_BAY_OFFSETS_X = (-1.18, -0.56, 0.56, 1.18)  # port_0, port_1 | core | stbd_0, stbd_1
ENGINE_BAY_STAND_Y = ENGINE_BAY_Y - 0.56  # +2.34 m
ENGINE_BAY_PRE_STAND_Y = ENGINE_BAY_Y - 0.90  # +2.00 m

# North Flank: Hazmat Discharge Bin (two side-by-side internal drop slots for the 2 depleted cells)
DISCHARGE_BIN_OFFSET_X = 2.28  # from engine center toward bypass corridor flank
DISCHARGE_BIN_Y = 2.74
DISCHARGE_BIN_STAND_Y = DISCHARGE_BIN_Y - 0.62  # +2.12 m

# South Bulkhead: 4 Charged Power Cells Supply Rack (opposite bulkhead from Engine Bays)
SUPPLY_RACK_Y = -2.88
SUPPLY_CELL_OFFSETS_X = (-1.05, -0.35, 0.35, 1.05)
SUPPLY_STAND_Y = SUPPLY_RACK_Y + 0.56  # -2.32 m

# South Flank (bypass side): Engine Control Console + Hinged Main Propulsion Breaker Lever
BREAKER_OFFSET_X = 2.15  # from supply center toward bypass flank
BREAKER_Y = -2.76
BREAKER_BASE_Z = 0.34
BREAKER_LEN = 0.26
BREAKER_STAND_DIST = 0.58

# South Outer Corner (bypass side): Emergency Repair Rack holding the Hull Breach Patch Plate
PATCH_RACK_X_ABS = 3.50
PATCH_RACK_Y = -2.70
PATCH_STAND_DIST = 0.56

# South Non-Bypass Flank: Leaking Bulkhead Hull Breach Frame
BREACH_OFFSET_X = 2.40  # from supply center toward non-bypass flank
BREACH_Y = -2.74
BREACH_STAND_DIST = 0.56

# Central Engine Catwalk (Sweeping Electrical Arc Hazard band) & Armored Turbine Baffle
ARC_CATWALK_Y_HALF = 1.05
BAFFLE_HALF_X = 0.28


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
    """Solid armored engine turbine baffle shielding the bypass corridor from the central electrical arc."""
    bf = layout["baffle"]
    bx, by = bf["pos"]
    hx, hy = bf["half"]
    return [((bx - hx, by - hy), (bx + hx, by + hy))]


def static_obstacles(
    layout: dict,
    include_arc_catwalk: bool = True,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """2D AABB obstacles for A* planning.

    When `include_arc_catwalk=True`, the central Sweeping Electrical Arc Hazard Catwalk
    is treated as a no-go plasma zone so A* routes cleanly through the Turbine-Shielded
    Bypass Corridor. Setting `include_arc_catwalk=False` cuts straight across the live arc catwalk.
    """
    obs: list[tuple[tuple[float, float], tuple[float, float]]] = []

    # 1. Central Armored Engine Turbine Baffle
    bf = layout["baffle"]
    bx, by = bf["pos"]
    hx, hy = bf["half"]
    obs.append(((bx - hx, by - hy), (bx + hx, by + hy)))

    # 2. North 4-Bay Engine Power-Cell Housing (backing bulkhead & pocket wall footprint)
    eb = layout["engine_bank"]
    ex, ey = eb["pos"]
    obs.append(((ex - 1.48, ey - 0.14), (ex + 1.48, ey + 0.28)))

    # 3. North Discharge Bin footprint
    db = layout["discharge_bin"]
    dx, dy = db["pos"]
    obs.append(((dx - 0.34, dy - 0.18), (dx + 0.34, dy + 0.22)))

    # 4. South Charged Power Cell Supply Rack backing rail
    sr = layout["supply_rack"]
    sx, sy = sr["pos"]
    obs.append(((sx - 1.32, sy - 0.34), (sx + 1.32, sy - 0.12)))

    # 5. South Engine Control Console (Main Propulsion Breaker pedestal)
    br = layout["breaker"]
    rx, ry = br["pos"]
    obs.append(((rx - 0.16, ry - 0.16), (rx + 0.16, ry + 0.16)))

    # 6. South Leaking Bulkhead Hull Breach Frame backing bulkhead
    hb = layout["hull_breach"]
    hbx, hby = hb["pos"]
    obs.append(((hbx - 0.28, hby - 0.30), (hbx + 0.28, hby - 0.12)))

    # 7. South Emergency Repair Rack backing rail (behind Hull Breach Patch Plate)
    pr = layout["patch_rack"]
    prx, pry = pr["pos"]
    obs.append(((prx - 0.26, pry - 0.30), (prx + 0.26, pry - 0.12)))

    # 8. Decorative non-blocking submarine coolant tanks / lockers along far corners
    for prop in layout["props"]:
        px, py = prop["pos"]
        phx, phy = prop["half"]
        obs.append(((px - phx, py - phy), (px + phx, py + phy)))

    # 9. Optional Sweeping Electrical Arc Catwalk plasma hazard zone
    if include_arc_catwalk:
        side = int(layout["bypass_side"])
        if side > 0:
            obs.append(((-ARENA_HALF_X, -ARC_CATWALK_Y_HALF), (bx + hx, ARC_CATWALK_Y_HALF)))
        else:
            obs.append(((bx - hx, -ARC_CATWALK_Y_HALF), (ARENA_HALF_X, ARC_CATWALK_Y_HALF)))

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


def arc_patrol_pose(layout: dict, t: float) -> tuple[float, float, float]:
    """Deterministic smooth sweeping patrol pose (x, y, yaw) for the Electrical Arc Emitter at time `t`."""
    ap = layout["arc_patrol"]
    x0 = float(ap["x"])
    amp_x = float(ap["amp_x"])
    y_min = float(ap["y_min"])
    y_max = float(ap["y_max"])
    y_mid = 0.5 * (y_min + y_max)
    amp_y = 0.5 * (y_max - y_min)
    omega = float(ap["speed_mps"]) / max(amp_x, 0.25)
    phase = float(ap["phase"])
    direction = float(ap["direction"])

    theta = direction * omega * float(t) + phase
    x = x0 + amp_x * math.sin(theta)
    y = y_mid + amp_y * math.sin(2.0 * theta)
    vx = amp_x * direction * omega * math.cos(theta)
    vy = 2.0 * amp_y * direction * omega * math.cos(2.0 * theta)
    yaw = math.atan2(vy, vx) if math.hypot(vx, vy) > 1e-4 else 0.0
    return (x, y, yaw)


def make_layout(seed: int) -> dict:
    """Deterministically generate one Cyclops submarine engine-room layout from `seed`."""
    rng = random.Random(int(seed) * 2654435761 + 1442695041)

    # 1. Shielded bypass corridor side (+1 = Starboard/+X shielded corridor, -1 = Port/-X)
    bypass_side = 1 if (seed % 2 == 0) ^ (rng.random() < 0.25) else -1

    # 2. Central Armored Engine Turbine Baffle separating live Arc Catwalk from Shielded Bypass
    baffle_x = round(bypass_side * rng.uniform(1.42, 1.66), 3)
    baffle_y = round(rng.uniform(-0.04, 0.04), 3)
    baffle_hy = round(rng.uniform(1.18, 1.26), 3)
    baffle = {
        "pos": [baffle_x, baffle_y],
        "half": [BAFFLE_HALF_X, baffle_hy],
    }

    # 3. North Bulkhead: 4 Engine Power-Cell Bays (2 Port, 2 Starboard) + 2 blocked by Depleted Power Cells
    engine_cx = round(bypass_side * rng.uniform(0.05, 0.22), 3)
    port_blocked_idx = 0 if rng.random() < 0.5 else 1
    stbd_blocked_idx = 2 if rng.random() < 0.5 else 3
    blocked_indices = {port_blocked_idx, stbd_blocked_idx}

    bays: list[dict] = []
    for i, dx in enumerate(ENGINE_BAY_OFFSETS_X):
        bx = round(engine_cx + dx, 3)
        by = round(ENGINE_BAY_Y, 3)
        bays.append(
            {
                "name": f"bay_{i}",
                "index": i,
                "bank": "port" if i < 2 else "starboard",
                "initially_blocked": i in blocked_indices,
                "pos": [bx, by],
                "pre_stand": [bx, round(ENGINE_BAY_PRE_STAND_Y, 3)],
                "stand": [bx, round(ENGINE_BAY_STAND_Y, 3)],
                "stand_yaw": round(math.pi / 2.0, 4),
            }
        )
    engine_bank = {
        "pos": [engine_cx, round(ENGINE_BAY_Y, 3)],
        "bays": bays,
    }

    # Two Depleted Power Cells physically seated inside the 2 blocked engine bays at episode start
    depleted_cells: list[dict] = []
    for di, bay_idx in enumerate((port_blocked_idx, stbd_blocked_idx)):
        bay = bays[bay_idx]
        depleted_cells.append(
            {
                "name": f"depleted_{di}",
                "kind": "depleted_cell",
                "origin_bay": bay["name"],
                "origin_bay_index": bay_idx,
                "mass": 0.52,
                "pos": [bay["pos"][0], bay["pos"][1], 0.0],
                "yaw": round(rng.uniform(-0.04, 0.04), 4),
                "pre_stand": list(bay["pre_stand"]),
                "stand": list(bay["stand"]),
                "stand_yaw": float(bay["stand_yaw"]),
            }
        )

    # North Bypass Flank: Hazmat Discharge Bin with 2 side-by-side internal drop slots
    bin_x = round(engine_cx + bypass_side * DISCHARGE_BIN_OFFSET_X, 3)
    bin_y = round(DISCHARGE_BIN_Y, 3)
    discharge_bin = {
        "pos": [bin_x, bin_y],
        "slots": [
            {
                "name": "bin_slot_0",
                "pos": [round(bin_x - 0.14, 3), bin_y],
                "pre_stand": [round(bin_x - 0.14, 3), round(bin_y - 0.80, 3)],
                "stand": [round(bin_x - 0.14, 3), round(DISCHARGE_BIN_STAND_Y, 3)],
                "stand_yaw": round(math.pi / 2.0, 4),
            },
            {
                "name": "bin_slot_1",
                "pos": [round(bin_x + 0.14, 3), bin_y],
                "pre_stand": [round(bin_x + 0.14, 3), round(bin_y - 0.80, 3)],
                "stand": [round(bin_x + 0.14, 3), round(DISCHARGE_BIN_STAND_Y, 3)],
                "stand_yaw": round(math.pi / 2.0, 4),
            },
        ],
    }

    # 4. South Bulkhead: Charged Power Cell Supply Rack (4 glowing cyan Charged Power Cells)
    supply_cx = round(-bypass_side * rng.uniform(0.08, 0.22), 3)
    supply_rack = {"pos": [supply_cx, round(SUPPLY_RACK_Y, 3)]}
    slot_perm = [0, 1, 2, 3]
    rng.shuffle(slot_perm)

    charged_cells: list[dict] = []
    for ci in range(4):
        si = slot_perm[ci]
        cx = round(supply_cx + SUPPLY_CELL_OFFSETS_X[si] + rng.uniform(-0.02, 0.02), 3)
        cy = round(SUPPLY_RACK_Y + rng.uniform(-0.02, 0.02), 3)
        cyaw = round(rng.uniform(-0.06, 0.06), 4)
        charged_cells.append(
            {
                "name": f"charged_{ci}",
                "kind": "charged_cell",
                "slot_index": si,
                "mass": 0.52,
                "pos": [cx, cy, 0.0],
                "yaw": cyaw,
                "pre_stand": [cx, round(cy + 0.86, 3)],
                "stand": [cx, round(cy + 0.56, 3)],
                "stand_yaw": round(-math.pi / 2.0, 4),
            }
        )

    # 5. South Bypass Flank: Engine Control Console + Hinged Main Propulsion Breaker Lever
    breaker_x = round(supply_cx + bypass_side * BREAKER_OFFSET_X, 3)
    breaker_y = round(BREAKER_Y, 3)
    breaker = {
        "pos": [breaker_x, breaker_y],
        "stand": [breaker_x, round(breaker_y + BREAKER_STAND_DIST, 3)],
        "stand_yaw": round(-math.pi / 2.0, 4),
        "base_z": BREAKER_BASE_Z,
        "length": BREAKER_LEN,
        "swing_dir": 1 if bypass_side > 0 else -1,
    }

    # 6. South Outer Bypass Corner: Emergency Repair Rack holding the Hull Breach Patch Plate
    patch_x = round(bypass_side * (PATCH_RACK_X_ABS + rng.uniform(-0.14, 0.14)), 3)
    patch_y = round(PATCH_RACK_Y + rng.uniform(-0.04, 0.04), 3)
    patch_rack = {"pos": [patch_x, patch_y]}
    hull_patch = {
        "name": "hull_patch",
        "kind": "hull_patch",
        "mass": 0.60,
        "pos": [patch_x, patch_y, 0.0],
        "yaw": round(rng.uniform(-0.05, 0.05), 4),
        "pre_stand": [patch_x, round(patch_y + 0.84, 3)],
        "stand": [patch_x, round(patch_y + PATCH_STAND_DIST, 3)],
        "stand_yaw": round(-math.pi / 2.0, 4),
    }

    # 7. South Non-Bypass Flank: Leaking Bulkhead Hull Breach Frame
    breach_x = round(supply_cx - bypass_side * (BREACH_OFFSET_X + rng.uniform(-0.08, 0.12)), 3)
    breach_y = round(BREACH_Y + rng.uniform(-0.04, 0.04), 3)
    hull_breach = {
        "name": "hull_breach",
        "pos": [breach_x, breach_y],
        "pre_stand": [breach_x, round(breach_y + 0.84, 3)],
        "stand": [breach_x, round(breach_y + BREACH_STAND_DIST, 3)],
        "stand_yaw": round(-math.pi / 2.0, 4),
    }

    # 8. Sweeping Electrical Arc / Thermal Vent Hazard patrolling the central engine catwalk
    arc_x = round(-bypass_side * rng.uniform(1.55, 1.95), 3)
    arc_patrol = {
        "x": arc_x,
        "amp_x": round(rng.uniform(0.65, 0.90), 3),
        "y_min": round(rng.uniform(-0.68, -0.52), 3),
        "y_max": round(rng.uniform(0.52, 0.68), 3),
        "speed_mps": round(rng.uniform(0.85, 1.08), 3),
        "phase": round(rng.uniform(0.0, 2.0 * math.pi), 4),
        "direction": 1 if rng.random() < 0.5 else -1,
    }

    # 9. Decorative non-blocking Cyclops coolant tanks / dive-gear lockers on far non-bypass corners
    p0_x = round(-bypass_side * rng.uniform(3.85, 4.05), 3)
    p0_y = round(rng.uniform(-2.65, -2.15), 3)
    p1_x = round(-bypass_side * rng.uniform(3.85, 4.05), 3)
    p1_y = round(rng.uniform(2.25, 2.75), 3)
    props = [
        {
            "name": "coolant_tank_s",
            "pos": [p0_x, p0_y],
            "half": [0.30, 0.28],
            "yaw": round(rng.uniform(-0.15, 0.15), 4),
        },
        {
            "name": "coolant_tank_n",
            "pos": [p1_x, p1_y],
            "half": [0.30, 0.30],
            "yaw": round(rng.uniform(-0.15, 0.15), 4),
        },
    ]

    # 10. Robot start pose on the South bypass apron (cleanly between South aisle & Bypass corridor)
    rx = round(baffle_x + bypass_side * rng.uniform(0.88, 1.32), 3)
    ry = round(rng.uniform(-2.02, -1.86), 3)
    ryaw = round(-math.pi / 2.0 + rng.uniform(-0.20, 0.20), 4)
    robot_start = {"pos": [rx, ry], "yaw": ryaw}

    # 11. Seeded deep-sea ambient viewport glow & submarine emergency overhead lighting variation
    lighting = {
        "ocean_depth_tint": round(rng.uniform(0.30, 0.70), 3),
        "emergency_amber_intensity": round(rng.uniform(0.40, 0.75), 3),
    }

    return {
        "version": LAYOUT_VERSION,
        "seed": int(seed),
        "bypass_side": int(bypass_side),
        "baffle": baffle,
        "engine_bank": engine_bank,
        "depleted_cells": depleted_cells,
        "discharge_bin": discharge_bin,
        "supply_rack": supply_rack,
        "charged_cells": charged_cells,
        "breaker": breaker,
        "patch_rack": patch_rack,
        "hull_patch": hull_patch,
        "hull_breach": hull_breach,
        "arc_patrol": arc_patrol,
        "props": props,
        "robot_start": robot_start,
        "lighting": lighting,
    }


def describe_layout(seed: int) -> dict:
    """Audit geometry, clearances, bypass shielding, and reachability without physics."""
    layout = make_layout(int(seed))
    problems: list[str] = []

    obs_safe = static_obstacles(layout, include_arc_catwalk=True)
    obs_direct = static_obstacles(layout, include_arc_catwalk=False)
    occs = occluder_boxes(layout)

    side = int(layout["bypass_side"])
    bf = layout["baffle"]
    if side > 0:
        bypass_width = ARENA_HALF_X - (bf["pos"][0] + bf["half"][0])
        bypass_mid_x = 0.5 * (ARENA_HALF_X + bf["pos"][0] + bf["half"][0])
    else:
        bypass_width = (bf["pos"][0] - bf["half"][0]) - (-ARENA_HALF_X)
        bypass_mid_x = 0.5 * (-ARENA_HALF_X + bf["pos"][0] - bf["half"][0])

    if bypass_width < MIN_PASSAGE_M + 0.60:
        problems.append(f"turbine-shielded bypass corridor too narrow ({bypass_width:.2f} m)")

    rstart = tuple(layout["robot_start"]["pos"])
    if not point_clear(rstart, obs_safe, ROBOT_CLEARANCE_LOADED):
        problems.append("robot start pose not clear of obstacles or arc catwalk")

    # Verify non-overlap among all major static stations & props
    eb = layout["engine_bank"]["pos"]
    db = layout["discharge_bin"]["pos"]
    sr = layout["supply_rack"]["pos"]
    br = layout["breaker"]["pos"]
    hb = layout["hull_breach"]["pos"]
    pr = layout["patch_rack"]["pos"]
    named_boxes = [
        ("baffle", ((bf["pos"][0] - bf["half"][0], bf["pos"][1] - bf["half"][1]), (bf["pos"][0] + bf["half"][0], bf["pos"][1] + bf["half"][1]))),
        ("engine_bank", ((eb[0] - 1.48, eb[1] - 0.14), (eb[0] + 1.48, eb[1] + 0.28))),
        ("discharge_bin", ((db[0] - 0.34, db[1] - 0.18), (db[0] + 0.34, db[1] + 0.22))),
        ("supply_rack", ((sr[0] - 1.32, sr[1] - 0.34), (sr[0] + 1.32, sr[1] - 0.12))),
        ("breaker", ((br[0] - 0.16, br[1] - 0.16), (br[0] + 0.16, br[1] + 0.16))),
        ("hull_breach", ((hb[0] - 0.28, hb[1] - 0.30), (hb[0] + 0.28, hb[1] - 0.12))),
        ("patch_rack", ((pr[0] - 0.26, pr[1] - 0.30), (pr[0] + 0.26, pr[1] - 0.12))),
    ]
    for prop in layout["props"]:
        named_boxes.append(
            (prop["name"], ((prop["pos"][0] - prop["half"][0], prop["pos"][1] - prop["half"][1]), (prop["pos"][0] + prop["half"][0], prop["pos"][1] + prop["half"][1])))
        )
    for i in range(len(named_boxes)):
        for j in range(i + 1, len(named_boxes)):
            if boxes_overlap(named_boxes[i][1], named_boxes[j][1], margin=0.22):
                problems.append(f"obstacles overlap: {named_boxes[i][0]} and {named_boxes[j][0]}")

    # Check every station stand pose is clear & reachable from robot_start via shielded bypass
    key_stands = [
        ("hull_patch", tuple(layout["hull_patch"]["stand"]), ROBOT_CLEARANCE_LOADED),
        ("hull_breach", tuple(layout["hull_breach"]["stand"]), ROBOT_CLEARANCE_LOADED),
        ("breaker", tuple(layout["breaker"]["stand"]), ROBOT_CLEARANCE_FREE),
    ]
    for sl in layout["discharge_bin"]["slots"]:
        key_stands.append((sl["name"], tuple(sl["stand"]), ROBOT_CLEARANCE_FREE))
    for bay in layout["engine_bank"]["bays"]:
        key_stands.append((bay["name"], tuple(bay["pre_stand"]), ROBOT_CLEARANCE_LOADED))
    for cell in layout["charged_cells"]:
        key_stands.append((cell["name"], tuple(cell["stand"]), ROBOT_CLEARANCE_LOADED))

    for label, pt, clr in key_stands:
        if not point_clear(pt, obs_safe, clr - 0.04):
            problems.append(f"{label} stand pose blocked")
        if shortest_path_2d(rstart, pt, obs_safe, clearance=clr) is None:
            problems.append(f"no shielded bypass path to {label}")

    # Measure safe bypass route vs reckless central route across 4 charged cell deliveries
    safe_haul_m = 0.0
    direct_haul_m = 0.0
    bays = layout["engine_bank"]["bays"]
    for idx, cell in enumerate(layout["charged_cells"]):
        c_stand = tuple(cell["stand"])
        b_pre = tuple(bays[idx]["pre_stand"])
        ps = shortest_path_2d(c_stand, b_pre, obs_safe, clearance=ROBOT_CLEARANCE_LOADED)
        pd = shortest_path_2d(c_stand, b_pre, obs_direct, clearance=ROBOT_CLEARANCE_LOADED)
        if ps is None:
            problems.append(f"no safe haul path for {cell['name']}")
        else:
            safe_haul_m += 2.0 * path_length(ps)
        if pd is None:
            problems.append(f"no direct path for {cell['name']}")
        else:
            direct_haul_m += 2.0 * path_length(pd)

    # Patching leg length
    p_patch = shortest_path_2d(
        tuple(layout["hull_patch"]["stand"]),
        tuple(layout["hull_breach"]["pre_stand"]),
        obs_safe,
        clearance=ROBOT_CLEARANCE_LOADED,
    )
    patch_leg_m = path_length(p_patch)
    if not math.isfinite(patch_leg_m):
        problems.append("no path from hull patch rack to leaking hull breach")

    # Verify turbine baffle occludes the ENTIRE bypass corridor height [-ARC_CATWALK_Y_HALF, +ARC_CATWALK_Y_HALF]
    ap = layout["arc_patrol"]
    arc_near_x = ap["x"] + side * ap["amp_x"]
    bypass_inner_x = bf["pos"][0] + side * (bf["half"][0] + ROBOT_CLEARANCE_LOADED)
    for ay_chk, ry_chk in (
        (0.0, 0.0),
        (ap["y_max"], ARC_CATWALK_Y_HALF),
        (ap["y_min"], -ARC_CATWALK_Y_HALF),
    ):
        if not line_of_sight_blocked((arc_near_x, ay_chk), (bypass_inner_x, ry_chk), occs):
            problems.append("armored turbine baffle does not shield full bypass corridor height from central arc")
            break

    # Verify exactly 2 blocked bays (1 port, 1 starboard)
    blocked = [b for b in bays if b["initially_blocked"]]
    if len(blocked) != 2 or {b["bank"] for b in blocked} != {"port", "starboard"}:
        problems.append("expected 1 blocked port bay and 1 blocked starboard bay")

    return {
        "bypass_width_m": round(bypass_width, 3),
        "safe_haul_m": round(safe_haul_m, 2),
        "direct_haul_m": round(direct_haul_m, 2),
        "route_saving_m": round(safe_haul_m - direct_haul_m, 2),
        "patch_leg_m": round(patch_leg_m, 2),
        "arc_speed_mps": round(float(ap["speed_mps"]), 3),
        "problems": problems,
        "layout": layout,
    }
