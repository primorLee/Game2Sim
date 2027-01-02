"""Procedural courtyard layout generator, A* path planner, and invariant checker.

Pure Python 3.9+ standard library only (zero simulator dependencies), so
`scan_layouts.py` and `python -S -m unittest` run cleanly in CI.
"""

from __future__ import annotations

import heapq
import math
import random

LAYOUT_VERSION = "1.0"

# Outpost courtyard interior extents (meters)
ARENA_HALF_X = 4.80
ARENA_HALF_Y = 3.80

# Partition wall separating the West Forged-Steel Forge Shed from the main courtyard
PARTITION_X = -2.25
PARTITION_HALF_T = 0.10

# Robot physical envelope for path planning & passage verification
ROBOT_RADIUS = 0.36
ROBOT_CLEARANCE_FREE = 0.42
ROBOT_CLEARANCE_LOADED = 0.52
MIN_PASSAGE_M = 1.05

# Bay local geometry (+Y outward through wall, -Y inward into courtyard)
BAY_STAND_DIST = 0.54
BAY_PRE_STAND_DIST = 1.04
BAY_LATCH_LOCAL = (0.31, -0.22, 0.44)
BAY_LATCH_LEN = 0.28
BAY_POST_HALF_X = 0.42

# Panel rack dimensions
PANEL_FOOT_HX = 0.085
PANEL_HALF_W = 0.18
PANEL_STAND_DIST = 0.54


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def bay_local_to_world(bay: dict, lx: float, ly: float) -> tuple[float, float]:
    bx, by = bay["pos"]
    yaw = bay["yaw"]
    c, s = math.cos(yaw), math.sin(yaw)
    return (bx + c * lx - s * ly, by + s * lx + c * ly)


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


def static_obstacles(layout: dict, include_racks: bool = True) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Axis-aligned 2D bounding boxes of static walls, partition, crates, and optional rack rails."""
    obs: list[tuple[tuple[float, float], tuple[float, float]]] = []

    # Partition wall from North perimeter down to doorway top
    door_top = layout["forge_shed"]["door_top_y"]
    obs.append(((PARTITION_X - PARTITION_HALF_T, door_top), (PARTITION_X + PARTITION_HALF_T, ARENA_HALF_Y)))

    # Bay side timber posts (prevent robot from clipping bay frames when navigating near walls)
    for bay in layout["bays"]:
        for sx in (-0.35, 0.35):
            px, py = bay_local_to_world(bay, sx, 0.02)
            obs.append(((px - 0.09, py - 0.09), (px + 0.09, py + 0.09)))

    # Courtyard crates / sandbag barricades
    for crate in layout["crates"]:
        cx, cy = crate["pos"]
        hx, hy = crate["half"]
        obs.append(((cx - hx, cy - hy), (cx + hx, cy + hy)))

    # Low rack backing beams (panels sit in front of the beam so robot approaches from open aisle)
    if include_racks:
        tr = layout["timber_rack"]
        tx, ty = tr["pos"]
        obs.append(((tx - 1.15, ty - 0.16), (tx + 1.15, ty + 0.06)))
        sr = layout["steel_rack"]
        sx, sy = sr["pos"]
        obs.append(((sx - 0.16, sy - 1.15), (sx + 0.06, sy + 1.15)))

    return obs


def shortest_path_2d(
    start: tuple[float, float],
    goal: tuple[float, float],
    obstacles: list[tuple[tuple[float, float], tuple[float, float]]],
    clearance: float = ROBOT_CLEARANCE_LOADED,
    step: float = 0.28,
) -> list[tuple[float, float]] | None:
    """8-connected grid A* pathfinder with greedy line-of-sight smoothing."""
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
            # String-pull smoothing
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


def make_layout(seed: int) -> dict:
    """Deterministically generate one survivor outpost courtyard layout from `seed`."""
    rng = random.Random(int(seed) * 2654435761 + 1013904223)

    # 1. Five breached perimeter wall bays: 3 along North palisade, 2 along East palisade
    north_xs = [
        round(rng.uniform(-1.35, -0.75), 3),
        round(rng.uniform(0.50, 1.20), 3),
        round(rng.uniform(2.40, 3.15), 3),
    ]
    east_ys = [
        round(rng.uniform(1.05, 1.75), 3),
        round(rng.uniform(-1.50, -0.75), 3),
    ]

    bays = []
    bay_specs = [
        ("bay_0", (north_xs[0], 3.64), 0.0, "north"),
        ("bay_1", (north_xs[1], 3.64), 0.0, "north"),
        ("bay_2", (north_xs[2], 3.64), 0.0, "north"),
        ("bay_3", (4.64, east_ys[0]), -math.pi / 2.0, "east"),
        ("bay_4", (4.64, east_ys[1]), -math.pi / 2.0, "east"),
    ]
    for name, pos, yaw, wall in bay_specs:
        bay_d = {"name": name, "pos": [pos[0], pos[1]], "yaw": round(yaw, 6), "wall": wall}
        # Stand pose directly in front of the bay slot (facing outward into bay)
        sx, sy = bay_local_to_world(bay_d, 0.0, -BAY_STAND_DIST)
        px_pre, py_pre = bay_local_to_world(bay_d, 0.0, -BAY_PRE_STAND_DIST)
        # Stand pose for the hinged iron latch on the right post
        lx_s, ly_s = bay_local_to_world(bay_d, BAY_LATCH_LOCAL[0] - 0.08, -0.72)
        lx_w, ly_w = bay_local_to_world(bay_d, BAY_LATCH_LOCAL[0], BAY_LATCH_LOCAL[1])
        face_yaw = _wrap_angle(yaw + math.pi / 2.0)
        bay_d["stand"] = [round(sx, 3), round(sy, 3)]
        bay_d["pre_stand"] = [round(px_pre, 3), round(py_pre, 3)]
        bay_d["stand_yaw"] = round(face_yaw, 6)
        bay_d["latch_stand"] = [round(lx_s, 3), round(ly_s, 3)]
        bay_d["latch_pivot"] = [round(lx_w, 3), round(ly_w, 3), BAY_LATCH_LOCAL[2]]
        bays.append(bay_d)

    # 2. West Forge Shed doorway (south end of partition wall x = -2.25)
    door_top_y = round(rng.uniform(-1.90, -1.45), 3)
    forge_shed = {
        "partition_x": PARTITION_X,
        "door_top_y": door_top_y,
        "door_bot_y": -ARENA_HALF_Y,
        "door_width_m": round(door_top_y - (-ARENA_HALF_Y), 3),
    }

    # 3. Near Timber Staging Rack (courtyard center-east, facing +Y toward bays)
    timber_cx = round(rng.uniform(0.55, 1.35), 3)
    timber_cy = round(rng.uniform(-0.15, 0.45), 3)
    timber_rack = {"pos": [timber_cx, timber_cy], "yaw": 0.0}
    timber_panels = []
    for i in range(5):
        px = round(timber_cx + (i - 2) * 0.46, 3)
        py = round(timber_cy + 0.12, 3)
        # Panel local +X points toward courtyard (+Y -> yaw = +pi/2) so flat faces align with X
        # Robot approaches from +Y facing -Y (yaw = -pi/2)
        timber_panels.append(
            {
                "name": f"timber_{i}",
                "material": "timber",
                "mass": 0.65,
                "pos": [px, py, 0.0],
                "yaw": round(math.pi / 2.0, 6),
                "stand": [px, round(py + PANEL_STAND_DIST, 3)],
                "stand_yaw": round(-math.pi / 2.0, 6),
            }
        )

    # 4. Far Forged-Steel Forge Rack (West Forge Shed, facing +X into shed aisle)
    steel_x = round(rng.uniform(-4.32, -4.04), 3)
    steel_cy = round(rng.uniform(0.75, 1.45), 3)
    steel_rack = {"pos": [steel_x, steel_cy], "yaw": round(-math.pi / 2.0, 6)}
    steel_panels = []
    for i in range(5):
        px = round(steel_x + 0.12, 3)
        py = round(steel_cy + (i - 2) * 0.46, 3)
        # Panel local +X points +X (yaw = 0.0); robot stands at px + 0.54 facing -X (yaw = pi)
        steel_panels.append(
            {
                "name": f"steel_{i}",
                "material": "steel",
                "mass": 1.15,
                "pos": [px, py, 0.0],
                "yaw": 0.0,
                "stand": [round(px + PANEL_STAND_DIST, 3), py],
                "stand_yaw": round(math.pi, 6),
            }
        )

    # 5. Robot start pose (south-central courtyard facing NE toward both options)
    rx = round(rng.uniform(-0.85, 0.45), 3)
    ry = round(rng.uniform(-2.65, -2.05), 3)
    ryaw = round(rng.uniform(1.15, 1.95), 4)
    robot_start = {"pos": [rx, ry], "yaw": ryaw}

    # 6. Two courtyard wooden supply crates / sandbag barricades (placed cleanly outside all paths)
    # (a) South-East yard crate, (b) North-West courtyard barricade well clear of partition, rack & bay_0
    crates = [
        {
            "name": "crate_se",
            "pos": [round(rng.uniform(2.65, 3.40), 3), round(rng.uniform(-3.10, -2.60), 3)],
            "half": [0.34, 0.28],
            "yaw": round(rng.uniform(-0.22, 0.22), 4),
        },
        {
            "name": "crate_nw",
            "pos": [round(rng.uniform(-1.42, -1.18), 3), round(rng.uniform(1.50, 1.72), 3)],
            "half": [0.24, 0.25],
            "yaw": round(rng.uniform(-0.20, 0.20), 4),
        },
    ]

    # 7. Visual dusk lighting & ground patina variation driven by seed (never affects physics)
    lighting = {
        "sun_azimuth_deg": round(rng.uniform(-32.0, -14.0), 2),
        "blood_tint": round(rng.uniform(0.0, 1.0), 3),
    }

    return {
        "version": LAYOUT_VERSION,
        "seed": int(seed),
        "arena_half": [ARENA_HALF_X, ARENA_HALF_Y],
        "forge_shed": forge_shed,
        "bays": bays,
        "timber_rack": timber_rack,
        "steel_rack": steel_rack,
        "timber_panels": timber_panels,
        "steel_panels": steel_panels,
        "crates": crates,
        "robot_start": robot_start,
        "lighting": lighting,
    }


def _estimate_route_distance(layout: dict, panels: list[dict], obs: list) -> tuple[float, list[str]]:
    """Compute ideal round-trip A* distance to reinforce all 5 bays using `panels`."""
    problems = []
    cur = tuple(layout["robot_start"]["pos"])
    total = 0.0
    # Match each bay to nearest unused panel (same greedy assignment used by win/lose plans)
    unused = list(panels)
    for bay in layout["bays"]:
        if not unused:
            problems.append("insufficient_materials")
            break
        best_p = min(
            unused,
            key=lambda p: math.hypot(p["stand"][0] - cur[0], p["stand"][1] - cur[1])
            + math.hypot(bay["stand"][0] - p["stand"][0], bay["stand"][1] - p["stand"][1]),
        )
        unused.remove(best_p)
        p1 = shortest_path_2d(cur, tuple(best_p["stand"]), obs, clearance=ROBOT_CLEARANCE_FREE)
        if p1 is None:
            problems.append(f"panel_unreachable:{best_p['name']}")
            return math.inf, problems
        p2 = shortest_path_2d(tuple(best_p["stand"]), tuple(bay["pre_stand"]), obs, clearance=ROBOT_CLEARANCE_LOADED)
        if p2 is None:
            problems.append(f"bay_unreachable:{bay['name']}")
            return math.inf, problems
        total += path_length(p1) + path_length(p2) + (BAY_PRE_STAND_DIST - BAY_STAND_DIST)
        cur = tuple(bay["latch_stand"])
    return total, problems


def faults(layout: dict) -> list[str]:
    """Audit a layout dictionary for every geometric, reach, clearance, and balance fault."""
    found: list[str] = []
    obs = static_obstacles(layout, include_racks=True)

    # 1. Material count check
    if len(layout.get("timber_panels", [])) < 5 or len(layout.get("steel_panels", [])) < 5:
        found.append("insufficient_materials")

    # 2. Robot start in bounds and obstacle-free
    rpos = tuple(layout["robot_start"]["pos"])
    if not point_clear(rpos, obs, ROBOT_CLEARANCE_FREE):
        found.append("robot_out_of_bounds")

    # 3. Forge Shed doorway and aisle width checks
    door_w = layout["forge_shed"]["door_top_y"] - layout["forge_shed"]["door_bot_y"]
    shed_aisle_w = (PARTITION_X - PARTITION_HALF_T) - (layout["steel_rack"]["pos"][0] + 0.12 + PANEL_FOOT_HX)
    if door_w < MIN_PASSAGE_M or shed_aisle_w < MIN_PASSAGE_M:
        found.append("narrow_passage")

    # 4. Panel support check (must rest on floor z == 0.0, not floating or buried)
    all_panels = list(layout.get("timber_panels", [])) + list(layout.get("steel_panels", []))
    for p in all_panels:
        if abs(float(p["pos"][2])) > 0.01:
            found.append("panel_off_support")
            break

    # 5. Overlap checks among crates, racks, bay stand zones, and robot start
    crate_boxes = [
        ((c["pos"][0] - c["half"][0], c["pos"][1] - c["half"][1]), (c["pos"][0] + c["half"][0], c["pos"][1] + c["half"][1]))
        for c in layout.get("crates", [])
    ]
    tr = layout["timber_rack"]["pos"]
    sr = layout["steel_rack"]["pos"]
    rack_boxes = [
        ((tr[0] - 1.18, tr[1] - 0.18), (tr[0] + 1.18, tr[1] + 0.25)),
        ((sr[0] - 0.18, sr[1] - 1.18), (sr[0] + 0.25, sr[1] + 1.18)),
    ]
    part_box = ((PARTITION_X - PARTITION_HALF_T, layout["forge_shed"]["door_top_y"]), (PARTITION_X + PARTITION_HALF_T, ARENA_HALF_Y))

    overlap = False
    for i, cb in enumerate(crate_boxes):
        if boxes_overlap(cb, part_box, margin=0.45):
            overlap = True
        for rb in rack_boxes:
            if boxes_overlap(cb, rb, margin=0.55):
                overlap = True
        for j in range(i + 1, len(crate_boxes)):
            if boxes_overlap(cb, crate_boxes[j], margin=0.80):
                overlap = True
    # Also verify bays don't overlap each other
    for i, b1 in enumerate(layout["bays"]):
        for b2 in layout["bays"][i + 1 :]:
            if math.hypot(b1["pos"][0] - b2["pos"][0], b1["pos"][1] - b2["pos"][1]) < 1.15:
                overlap = True
    if overlap:
        found.append("overlap_at_start")

    # 6. Stand pose reachability for every bay pre-stand, bay slot, bay latch, and panel
    bay_unreach = False
    for bay in layout["bays"]:
        if not point_clear(tuple(bay["pre_stand"]), obs, ROBOT_CLEARANCE_LOADED):
            bay_unreach = True
        if not point_clear(tuple(bay["stand"]), obs, ROBOT_CLEARANCE_FREE):
            bay_unreach = True
        if not point_clear(tuple(bay["latch_stand"]), obs, ROBOT_CLEARANCE_FREE - 0.04):
            bay_unreach = True
        if shortest_path_2d(rpos, tuple(bay["pre_stand"]), obs, clearance=ROBOT_CLEARANCE_LOADED) is None:
            bay_unreach = True
        if shortest_path_2d(rpos, tuple(bay["latch_stand"]), obs, clearance=ROBOT_CLEARANCE_FREE) is None:
            bay_unreach = True
    if bay_unreach:
        found.append("bay_unreachable")

    panel_unreach = False
    for p in all_panels:
        if not point_clear(tuple(p["stand"]), obs, ROBOT_CLEARANCE_FREE - 0.04):
            panel_unreach = True
        elif shortest_path_2d(rpos, tuple(p["stand"]), obs, clearance=ROBOT_CLEARANCE_FREE) is None:
            panel_unreach = True
    if panel_unreach:
        found.append("panel_unreachable")

    # 7. Route distance separation check (ensures Time pressure decision holds on every seed)
    if "bay_unreachable" not in found and "panel_unreachable" not in found and "insufficient_materials" not in found:
        win_d, w_probs = _estimate_route_distance(layout, layout["timber_panels"], obs)
        lose_d, l_probs = _estimate_route_distance(layout, layout["steel_panels"], obs)
        if w_probs or l_probs or not math.isfinite(win_d) or not math.isfinite(lose_d):
            found.append("bay_unreachable")
        elif lose_d / max(win_d, 1e-6) < 2.0:
            found.append("time_margin_violation")

    return list(dict.fromkeys(found))


def describe_layout(seed: int) -> dict:
    """Return layout metrics, fault list, and full layout dict for `scan_layouts.py`."""
    layout = make_layout(seed)
    obs = static_obstacles(layout, include_racks=True)
    probs = faults(layout)
    win_d, _ = _estimate_route_distance(layout, layout["timber_panels"], obs)
    lose_d, _ = _estimate_route_distance(layout, layout["steel_panels"], obs)
    door_w = layout["forge_shed"]["door_width_m"]
    shed_aisle = round((PARTITION_X - PARTITION_HALF_T) - (layout["steel_rack"]["pos"][0] + 0.12 + PANEL_FOOT_HX), 3)
    return {
        "win_way_m": round(win_d, 2) if math.isfinite(win_d) else -1.0,
        "lose_way_m": round(lose_d, 2) if math.isfinite(lose_d) else -1.0,
        "way_ratio": round(lose_d / max(win_d, 1e-6), 2) if math.isfinite(win_d) and math.isfinite(lose_d) else 0.0,
        "door_width_m": round(door_w, 3),
        "shed_aisle_m": shed_aisle,
        "timber_rack_x_m": round(layout["timber_rack"]["pos"][0], 3),
        "problems": probs,
        "layout": layout,
    }
