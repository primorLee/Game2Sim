"""Procedural survival clearing layout generator, A* path planner, and invariant auditor.

Pure Python 3.9+ standard library only (zero simulator dependencies), so
`scan_layouts.py` and `python -S -m unittest` run cleanly without MuJoCo.
"""

from __future__ import annotations

import heapq
import math
import random

LAYOUT_VERSION = "1.0"

# Fenced survival clearing interior extents (meters)
ARENA_HALF_X = 4.80
ARENA_HALF_Y = 3.80

# Shelter facade lines
NORTH_WALL_Y = 2.85
EAST_WALL_X = 4.45

# Robot physical footprint for path planning & passage verification
ROBOT_RADIUS = 0.36
ROBOT_CLEARANCE_FREE = 0.42
ROBOT_CLEARANCE_LOADED = 0.50
MIN_PASSAGE_M = 1.05

# Shared slot stand distances (+Y into bay/bench, -Y toward clearing)
SLOT_STAND_DIST = 0.54
SLOT_PRE_STAND_DIST = 1.02
LOG_STAND_DIST = 0.54

# Crafting Bench local offsets (bench faces South -Y, yaw = 0.0)
BENCH_JIG_0_LOCAL = (-0.56, -0.14)
BENCH_JIG_1_LOCAL = (-0.08, -0.14)
BENCH_LEVER_LOCAL = (0.34, -0.22, 0.44)
BENCH_LEVER_LEN = 0.28
BENCH_DOOR_CRADLE_LOCAL = (0.84, -0.14)

# Shelter Doorway local geometry (doorway faces South -Y, yaw = 0.0)
DOOR_HINGE_LOCAL = (-0.24, -0.06)
DOOR_LEAF_LEN = 0.46
DOOR_HANDLE_R = 0.36
DOOR_HANDLE_Z = 0.420
DOOR_HANG_LOCAL = (-0.24, -0.28)
DOOR_CLOSE_STAND_LOCAL = (-0.02, -0.78)


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def local_to_world(origin: tuple[float, float], yaw: float, lx: float, ly: float) -> tuple[float, float]:
    c, s = math.cos(yaw), math.sin(yaw)
    return (origin[0] + c * lx - s * ly, origin[1] + s * lx + c * ly)


def bay_local_to_world(bay: dict, lx: float, ly: float) -> tuple[float, float]:
    return local_to_world((bay["pos"][0], bay["pos"][1]), float(bay["yaw"]), lx, ly)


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


def static_obstacles(layout: dict, include_woodpile: bool = True) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Axis-aligned 2D bounding boxes of static shelter framing, bench table, boulders, and woodpile rail."""
    obs: list[tuple[tuple[float, float], tuple[float, float]]] = []

    # Shelter North interior backdrop behind the facade (y >= NORTH_WALL_Y + 0.14)
    obs.append(((-ARENA_HALF_X, NORTH_WALL_Y + 0.14), (ARENA_HALF_X, ARENA_HALF_Y)))
    # Shelter East interior backdrop behind the East facade (x >= EAST_WALL_X + 0.14)
    obs.append(((EAST_WALL_X + 0.14, -ARENA_HALF_Y), (ARENA_HALF_X, ARENA_HALF_Y)))

    # Framing posts for every wall bay, bolster slot, and doorway
    for slot in [*layout["wall_bays"], *layout["bolsters"], layout["doorway"]]:
        for sx in (-0.34, 0.34):
            px, py = bay_local_to_world(slot, sx, 0.02)
            obs.append(((px - 0.08, py - 0.08), (px + 0.08, py + 0.08)))

    # Crafting Bench solid carpentry table behind the jig & lever slots
    bx, by = layout["crafting_bench"]["pos"]
    obs.append(((bx - 1.00, by + 0.02), (bx + 1.08, by + 0.48)))

    # Clearing decorative boulders / supply crates
    for prop in layout["obstacles"]:
        cx, cy = prop["pos"]
        hx, hy = prop["half"]
        obs.append(((cx - hx, cy - hy), (cx + hx, cy + hy)))

    # Woodpile backing rail (logs sit on the North +Y side of this rail)
    if include_woodpile:
        wx, wy = layout["woodpile"]["pos"]
        obs.append(((wx - 1.22, wy - 0.16), (wx + 1.22, wy + 0.06)))

    return obs


def shortest_path_2d(
    start: tuple[float, float],
    goal: tuple[float, float],
    obstacles: list[tuple[tuple[float, float], tuple[float, float]]],
    clearance: float = ROBOT_CLEARANCE_LOADED,
    step: float = 0.25,
) -> list[tuple[float, float]] | None:
    """8-connected grid A* pathfinder with string-pull smoothing."""
    if not point_clear(start, obstacles, clearance - 0.05):
        return None
    if not point_clear(goal, obstacles, clearance - 0.05):
        return None

    def seg_clear(a: tuple[float, float], b: tuple[float, float], clr: float) -> bool:
        dist = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(2, int(math.ceil(dist / 0.13)))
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


def _make_slot(name: str, pos: tuple[float, float], yaw: float, wall: str, kind: str) -> dict:
    slot = {"name": name, "pos": [round(pos[0], 3), round(pos[1], 3)], "yaw": round(yaw, 6), "wall": wall, "kind": kind}
    sx, sy = bay_local_to_world(slot, 0.0, -SLOT_STAND_DIST)
    px, py = bay_local_to_world(slot, 0.0, -SLOT_PRE_STAND_DIST)
    face_yaw = _wrap_angle(yaw + math.pi / 2.0)
    slot["stand"] = [round(sx, 3), round(sy, 3)]
    slot["pre_stand"] = [round(px, 3), round(py, 3)]
    slot["stand_yaw"] = round(face_yaw, 6)
    return slot


def make_layout(seed: int) -> dict:
    """Deterministically generate one Minecraft first-night survival clearing layout from `seed`."""
    rng = random.Random(int(seed) * 2654435761 + 1013904223)

    # 1. North shelter facade: bolster_1 (NW wing), front doorway, wall_0, wall_1
    bolster_nw_x = round(rng.uniform(-3.20, -2.80), 3)
    door_x = round(rng.uniform(-1.35, -0.85), 3)
    wall0_x = round(rng.uniform(0.40, 0.85), 3)
    wall1_x = round(rng.uniform(2.05, 2.55), 3)

    # 2. East shelter wing: wall_2, wall_3, bolster_0 (SE parapet)
    wall2_y = round(rng.uniform(1.05, 1.50), 3)
    wall3_y = round(rng.uniform(-0.55, -0.15), 3)
    bolster_se_y = round(rng.uniform(-2.15, -1.75), 3)

    wall_bays = [
        _make_slot("wall_0", (wall0_x, NORTH_WALL_Y), 0.0, "north", "wall"),
        _make_slot("wall_1", (wall1_x, NORTH_WALL_Y), 0.0, "north", "wall"),
        _make_slot("wall_2", (EAST_WALL_X, wall2_y), -math.pi / 2.0, "east", "wall"),
        _make_slot("wall_3", (EAST_WALL_X, wall3_y), -math.pi / 2.0, "east", "wall"),
    ]
    bolsters = [
        _make_slot("bolster_0", (EAST_WALL_X, bolster_se_y), -math.pi / 2.0, "east", "bolster"),
        _make_slot("bolster_1", (bolster_nw_x, NORTH_WALL_Y), 0.0, "north", "bolster"),
    ]

    doorway = _make_slot("doorway", (door_x, NORTH_WALL_Y), 0.0, "north", "doorway")
    # Doorway hinge receiver (open 0 deg position) & door swing close stand pose
    hx_w, hy_w = bay_local_to_world(doorway, DOOR_HINGE_LOCAL[0], DOOR_HINGE_LOCAL[1])
    hang_xy = bay_local_to_world(doorway, DOOR_HANG_LOCAL[0], DOOR_HANG_LOCAL[1])
    hang_stand = bay_local_to_world(doorway, DOOR_HANG_LOCAL[0], DOOR_HANG_LOCAL[1] - SLOT_STAND_DIST)
    hang_pre = bay_local_to_world(doorway, DOOR_HANG_LOCAL[0], DOOR_HANG_LOCAL[1] - SLOT_PRE_STAND_DIST)
    close_stand = bay_local_to_world(doorway, DOOR_CLOSE_STAND_LOCAL[0], DOOR_CLOSE_STAND_LOCAL[1])
    doorway["hinge_pivot"] = [round(hx_w, 3), round(hy_w, 3)]
    doorway["hang_pos"] = [round(hang_xy[0], 3), round(hang_xy[1], 3)]
    doorway["hang_stand"] = [round(hang_stand[0], 3), round(hang_stand[1], 3)]
    doorway["hang_pre_stand"] = [round(hang_pre[0], 3), round(hang_pre[1], 3)]
    doorway["close_stand"] = [round(close_stand[0], 3), round(close_stand[1], 3)]

    # 3. Crafting Bench (West-Center, facing South -Y toward main camera)
    bx = round(rng.uniform(-2.85, -2.30), 3)
    by = round(rng.uniform(-0.25, 0.15), 3)
    jig0_xy = (round(bx + BENCH_JIG_0_LOCAL[0], 3), round(by + BENCH_JIG_0_LOCAL[1], 3))
    jig1_xy = (round(bx + BENCH_JIG_1_LOCAL[0], 3), round(by + BENCH_JIG_1_LOCAL[1], 3))
    lever_xy = (round(bx + BENCH_LEVER_LOCAL[0], 3), round(by + BENCH_LEVER_LOCAL[1], 3))
    cradle_xy = (round(bx + BENCH_DOOR_CRADLE_LOCAL[0], 3), round(by + BENCH_DOOR_CRADLE_LOCAL[1], 3))

    crafting_bench = {
        "pos": [bx, by],
        "yaw": 0.0,
        "jigs": [
            {
                "name": "jig_0",
                "pos": [jig0_xy[0], jig0_xy[1]],
                "yaw": 0.0,
                "stand": [jig0_xy[0], round(jig0_xy[1] - SLOT_STAND_DIST, 3)],
                "pre_stand": [jig0_xy[0], round(jig0_xy[1] - SLOT_PRE_STAND_DIST, 3)],
                "stand_yaw": round(math.pi / 2.0, 6),
            },
            {
                "name": "jig_1",
                "pos": [jig1_xy[0], jig1_xy[1]],
                "yaw": 0.0,
                "stand": [jig1_xy[0], round(jig1_xy[1] - SLOT_STAND_DIST, 3)],
                "pre_stand": [jig1_xy[0], round(jig1_xy[1] - SLOT_PRE_STAND_DIST, 3)],
                "stand_yaw": round(math.pi / 2.0, 6),
            },
        ],
        "lever": {
            "pivot": [lever_xy[0], lever_xy[1], BENCH_LEVER_LOCAL[2]],
            "stand": [round(lever_xy[0] - 0.08, 3), round(by - 0.72, 3)],
            "stand_yaw": round(math.pi / 2.0, 6),
        },
        "door_cradle": {
            "pos": [cradle_xy[0], cradle_xy[1], 0.0],
            "yaw": round(-math.pi / 2.0, 6),
            "stand": [cradle_xy[0], round(cradle_xy[1] - LOG_STAND_DIST, 3)],
            "stand_yaw": round(math.pi / 2.0, 6),
        },
    }

    # 4. Woodpile (South-Center, facing North +Y, holding 6 finite oak timber logs)
    wx = round(rng.uniform(0.25, 0.85), 3)
    wy = round(rng.uniform(-2.55, -2.20), 3)
    woodpile = {"pos": [wx, wy], "yaw": 0.0}
    logs = []
    for i in range(6):
        lx = round(wx + (i - 2.5) * 0.42, 3)
        ly = round(wy + 0.14, 3)
        logs.append(
            {
                "name": f"log_{i}",
                "kind": "log",
                "mass": 0.68,
                "pos": [lx, ly, 0.0],
                "yaw": round(math.pi / 2.0, 6),
                "stand": [lx, round(ly + LOG_STAND_DIST, 3)],
                "stand_yaw": round(-math.pi / 2.0, 6),
            }
        )
    # 2 reserve log spawn slots (reusing woodpile slots 0 and 1 when finite_timber_budget is OFF)
    reserve_logs = [
        {
            "name": "reserve_0",
            "kind": "log",
            "mass": 0.68,
            "spawn_pos": list(logs[0]["pos"]),
            "spawn_yaw": logs[0]["yaw"],
            "stand": list(logs[0]["stand"]),
            "stand_yaw": logs[0]["stand_yaw"],
        },
        {
            "name": "reserve_1",
            "kind": "log",
            "mass": 0.68,
            "spawn_pos": list(logs[1]["pos"]),
            "spawn_yaw": logs[1]["yaw"],
            "stand": list(logs[1]["stand"]),
            "stand_yaw": logs[1]["stand_yaw"],
        },
    ]

    # 5. Robot start pose (South-West clearing, looking NE toward bench, woodpile, and shelter)
    rx = round(rng.uniform(-3.10, -2.20), 3)
    ry = round(rng.uniform(-2.90, -2.35), 3)
    ryaw = round(rng.uniform(0.35, 1.05), 4)
    robot_start = {"pos": [rx, ry], "yaw": ryaw}

    # 6. Two clearing natural obstacles (mossy boulder NW, oak supply chest SE — guaranteed clear of all corridors)
    obstacles = [
        {
            "name": "boulder_nw",
            "kind": "boulder",
            "pos": [round(rng.uniform(-4.48, -4.32), 3), round(rng.uniform(1.45, 1.85), 3)],
            "half": [0.22, 0.22],
            "yaw": round(rng.uniform(-0.30, 0.30), 4),
        },
        {
            "name": "supply_se",
            "kind": "chest",
            "pos": [round(rng.uniform(3.40, 3.85), 3), round(rng.uniform(-3.45, -3.22), 3)],
            "half": [0.24, 0.18],
            "yaw": round(rng.uniform(-0.18, 0.18), 4),
        },
    ]

    # 7. Golden late-afternoon / pre-dusk sun angle variation (visual only, never affects physics)
    lighting = {
        "sun_azimuth_deg": round(rng.uniform(-38.0, -16.0), 2),
        "dusk_warmth": round(rng.uniform(0.25, 0.85), 3),
    }

    return {
        "version": LAYOUT_VERSION,
        "seed": int(seed),
        "arena_half": [ARENA_HALF_X, ARENA_HALF_Y],
        "wall_bays": wall_bays,
        "bolsters": bolsters,
        "doorway": doorway,
        "crafting_bench": crafting_bench,
        "woodpile": woodpile,
        "logs": logs,
        "reserve_logs": reserve_logs,
        "obstacles": obstacles,
        "robot_start": robot_start,
        "lighting": lighting,
    }


def _estimate_win_distance(layout: dict, obs: list) -> tuple[float, list[str]]:
    """Compute collision-free A* travel distance for the winning plan (craft+door first, then 4 walls)."""
    problems: list[str] = []
    cur = tuple(layout["robot_start"]["pos"])
    total = 0.0
    bench = layout["crafting_bench"]
    doorway = layout["doorway"]
    logs = list(layout["logs"])

    def leg(dst: tuple[float, float], clr: float, label: str) -> bool:
        nonlocal cur, total
        p = shortest_path_2d(cur, dst, obs, clearance=clr)
        if p is None:
            problems.append(f"unreachable:{label}")
            return False
        total += path_length(p)
        cur = dst
        return True

    # 2 logs to bench jigs
    for idx in range(2):
        if not leg(tuple(logs[idx]["stand"]), ROBOT_CLEARANCE_FREE, logs[idx]["name"]):
            return math.inf, problems
        if not leg(tuple(bench["jigs"][idx]["pre_stand"]), ROBOT_CLEARANCE_LOADED, bench["jigs"][idx]["name"]):
            return math.inf, problems
        total += SLOT_PRE_STAND_DIST - SLOT_STAND_DIST
        cur = tuple(bench["jigs"][idx]["stand"])

    # Pull lever -> pick door -> hang -> close
    if not leg(tuple(bench["lever"]["stand"]), ROBOT_CLEARANCE_FREE, "craft_lever"):
        return math.inf, problems
    if not leg(tuple(bench["door_cradle"]["stand"]), ROBOT_CLEARANCE_FREE, "door_cradle"):
        return math.inf, problems
    if not leg(tuple(doorway["hang_pre_stand"]), ROBOT_CLEARANCE_LOADED, "door_hang"):
        return math.inf, problems
    total += SLOT_PRE_STAND_DIST - SLOT_STAND_DIST
    cur = tuple(doorway["hang_stand"])
    if not leg(tuple(doorway["close_stand"]), ROBOT_CLEARANCE_FREE, "door_close"):
        return math.inf, problems

    # 4 remaining logs to 4 wall bays
    for idx, bay in enumerate(layout["wall_bays"]):
        lg = logs[idx + 2]
        if not leg(tuple(lg["stand"]), ROBOT_CLEARANCE_FREE, lg["name"]):
            return math.inf, problems
        if not leg(tuple(bay["pre_stand"]), ROBOT_CLEARANCE_LOADED, bay["name"]):
            return math.inf, problems
        total += SLOT_PRE_STAND_DIST - SLOT_STAND_DIST
        cur = tuple(bay["stand"])

    return total, problems


def faults(layout: dict) -> list[str]:
    """Audit a layout dictionary for every geometric, reach, clearance, and budget invariant."""
    found: list[str] = []
    obs = static_obstacles(layout, include_woodpile=True)

    # 1. Exact finite timber budget & required slot counts
    if len(layout.get("logs", [])) != 6:
        found.append("invalid_timber_budget")
    if len(layout.get("wall_bays", [])) != 4 or len(layout.get("bolsters", [])) != 2:
        found.append("invalid_slot_counts")

    # 2. Robot start inside clearing & obstacle-free
    rpos = tuple(layout["robot_start"]["pos"])
    if not point_clear(rpos, obs, ROBOT_CLEARANCE_FREE):
        found.append("robot_out_of_bounds")

    # 3. Log support height check (resting on ground z == 0.0)
    for lg in layout.get("logs", []):
        if abs(float(lg["pos"][2])) > 0.01:
            found.append("timber_off_support")
            break

    # 4. Pairwise spacing & overlap checks across shelter slots, bench, woodpile, and obstacles
    all_slots = [*layout.get("wall_bays", []), *layout.get("bolsters", []), layout["doorway"]]
    overlap = False
    for i, s1 in enumerate(all_slots):
        for s2 in all_slots[i + 1 :]:
            if math.hypot(s1["pos"][0] - s2["pos"][0], s1["pos"][1] - s2["pos"][1]) < 1.10:
                overlap = True

    bx, by = layout["crafting_bench"]["pos"]
    bench_box = ((bx - 1.05, by - 0.30), (bx + 1.10, by + 0.52))
    wx, wy = layout["woodpile"]["pos"]
    pile_box = ((wx - 1.25, wy - 0.20), (wx + 1.25, wy + 0.28))
    if boxes_overlap(bench_box, pile_box, margin=0.45):
        overlap = True

    for ob in layout.get("obstacles", []):
        ox, oy = ob["pos"]
        hx, hy = ob["half"]
        obox = ((ox - hx, oy - hy), (ox + hx, oy + hy))
        if boxes_overlap(obox, bench_box, margin=0.55) or boxes_overlap(obox, pile_box, margin=0.55):
            overlap = True
    if overlap:
        found.append("overlap_at_start")

    # 5. Corridor clearance between Crafting Bench back and North facade pre_stands
    bench_north_corridor = (NORTH_WALL_Y - 0.08) - (by + 0.48)
    bench_south_corridor = (by - 0.25) - (wy + 0.28)
    if bench_north_corridor < MIN_PASSAGE_M or bench_south_corridor < MIN_PASSAGE_M:
        found.append("narrow_passage")

    # 6. Reachability of every wall bay, bolster, doorway pose, bench jig/lever/cradle, and log
    slot_unreach = False
    for slot in [*layout.get("wall_bays", []), *layout.get("bolsters", [])]:
        if not point_clear(tuple(slot["pre_stand"]), obs, ROBOT_CLEARANCE_LOADED):
            slot_unreach = True
        elif not point_clear(tuple(slot["stand"]), obs, ROBOT_CLEARANCE_FREE - 0.03):
            slot_unreach = True
        elif shortest_path_2d(rpos, tuple(slot["pre_stand"]), obs, clearance=ROBOT_CLEARANCE_LOADED) is None:
            slot_unreach = True
    dw = layout["doorway"]
    for pt_key, clr in [
        ("pre_stand", ROBOT_CLEARANCE_LOADED),
        ("hang_pre_stand", ROBOT_CLEARANCE_LOADED),
        ("hang_stand", ROBOT_CLEARANCE_FREE - 0.03),
        ("close_stand", ROBOT_CLEARANCE_FREE - 0.03),
    ]:
        pt = tuple(dw[pt_key])
        if not point_clear(pt, obs, clr) or shortest_path_2d(rpos, pt, obs, clearance=clr) is None:
            slot_unreach = True
    if slot_unreach:
        found.append("shelter_slot_unreachable")

    bench = layout["crafting_bench"]
    bench_unreach = False
    for jig in bench["jigs"]:
        if not point_clear(tuple(jig["pre_stand"]), obs, ROBOT_CLEARANCE_LOADED):
            bench_unreach = True
        elif shortest_path_2d(rpos, tuple(jig["pre_stand"]), obs, clearance=ROBOT_CLEARANCE_LOADED) is None:
            bench_unreach = True
    for pt in (tuple(bench["lever"]["stand"]), tuple(bench["door_cradle"]["stand"])):
        if not point_clear(pt, obs, ROBOT_CLEARANCE_FREE - 0.03) or shortest_path_2d(rpos, pt, obs, clearance=ROBOT_CLEARANCE_FREE) is None:
            bench_unreach = True
    if bench_unreach:
        found.append("bench_unreachable")

    log_unreach = False
    for lg in layout.get("logs", []):
        pt = tuple(lg["stand"])
        if not point_clear(pt, obs, ROBOT_CLEARANCE_FREE - 0.03) or shortest_path_2d(rpos, pt, obs, clearance=ROBOT_CLEARANCE_FREE) is None:
            log_unreach = True
    if log_unreach:
        found.append("woodpile_unreachable")

    # 7. Full winning route reachability check
    if not found:
        win_d, w_probs = _estimate_win_distance(layout, obs)
        if w_probs or not math.isfinite(win_d):
            found.append("route_unreachable")

    return list(dict.fromkeys(found))


def describe_layout(seed: int) -> dict:
    """Return layout metrics, fault list, and full layout dict for `scan_layouts.py`."""
    layout = make_layout(seed)
    obs = static_obstacles(layout, include_woodpile=True)
    probs = faults(layout)
    win_d, _ = _estimate_win_distance(layout, obs)
    bx, by = layout["crafting_bench"]["pos"]
    wx, wy = layout["woodpile"]["pos"]
    north_corridor = round((NORTH_WALL_Y - 0.08) - (by + 0.48), 3)
    south_corridor = round((by - 0.25) - (wy + 0.28), 3)
    return {
        "win_way_m": round(win_d, 2) if math.isfinite(win_d) else -1.0,
        "doorway_x_m": round(float(layout["doorway"]["pos"][0]), 3),
        "bench_x_m": round(float(bx), 3),
        "woodpile_x_m": round(float(wx), 3),
        "north_aisle_m": north_corridor,
        "south_aisle_m": south_corridor,
        "problems": probs,
        "layout": layout,
    }
