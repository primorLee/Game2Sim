"""Procedural Fall Guys Egg Scramble arena layout generator, A* path planner, and invariant auditor.

Pure Python 3.9+ standard library only (zero simulator dependencies), so
`scan_layouts.py` and `python -S -m unittest` run cleanly in CI.
"""

from __future__ import annotations

import heapq
import math
import random

LAYOUT_VERSION = "1.0"

# Arena interior dimensions (meters)
ARENA_HALF_X = 4.60
ARENA_HALF_Y = 3.50

# Recessed Blue Nest (West, -X) and Red Nest (East, +X) interior basins
BLUE_RIM_X = -2.86
RED_RIM_X = 2.86
NEST_HALF_Y = 1.56
NEST_RIM_HEIGHT = 0.135

BLUE_NEST_BOUNDS = (-4.48, BLUE_RIM_X - 0.04, -NEST_HALF_Y + 0.04, NEST_HALF_Y - 0.04)
RED_NEST_BOUNDS = (RED_RIM_X + 0.04, 4.48, -NEST_HALF_Y + 0.04, NEST_HALF_Y - 0.04)

# Blue Nest Score-Lock Buzzer podium (mounted beside SE corner of Blue Nest rim)
BUZZER_POS = (-2.86, -1.86, 0.34)
BUZZER_STAND = (-2.30, -1.86)
BUZZER_STAND_YAW = math.pi

# Robot stand X offsets outside the front nest rims (safe clearance for 0.48 m chassis)
BLUE_STAND_X = -2.42
BLUE_DROP_X = -3.04
RED_STAND_X = 2.42
RED_DROP_X = 3.10

# Robot & Rival envelopes (chassis half-extent 0.24 m, diagonal 0.34 m)
ROBOT_CLEARANCE = 0.38
MIN_EGG_SPACING_M = 0.58
MIN_GOLD_SPACING_M = 2.20
RIVAL_AVOID_RADIUS = 0.72


def point_clear(
    pt: tuple[float, float],
    obstacles: list[tuple[tuple[float, float], tuple[float, float]]],
    clearance: float = ROBOT_CLEARANCE,
    avoid_circles: list[tuple[float, float, float]] = (),
) -> bool:
    x, y = pt
    if x < -ARENA_HALF_X + clearance or x > ARENA_HALF_X - clearance:
        return False
    if y < -ARENA_HALF_Y + clearance or y > ARENA_HALF_Y - clearance:
        return False
    for (x0, y0), (x1, y1) in obstacles:
        if (x0 - clearance) <= x <= (x1 + clearance) and (y0 - clearance) <= y <= (y1 + clearance):
            return False
    for cx, cy, rad in avoid_circles:
        if math.hypot(x - cx, y - cy) < rad:
            return False
    return True


def static_obstacles(layout: dict) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Axis-aligned 2D bounding boxes of the recessed Blue & Red Nest structures, buzzer podium, and foam pylons."""
    obs: list[tuple[tuple[float, float], tuple[float, float]]] = [
        # Recessed Blue Nest basin & perimeter rim (robot stops outside rim and reaches over with Panda arm)
        ((-ARENA_HALF_X, -NEST_HALF_Y - 0.08), (BLUE_RIM_X + 0.04, NEST_HALF_Y + 0.08)),
        # Recessed Red Nest basin & perimeter rim
        ((RED_RIM_X - 0.04, -NEST_HALF_Y - 0.08), (ARENA_HALF_X, NEST_HALF_Y + 0.08)),
        # Blue Nest buzzer podium
        ((BUZZER_POS[0] - 0.14, BUZZER_POS[1] - 0.14), (BUZZER_POS[0] + 0.14, BUZZER_POS[1] + 0.14)),
    ]
    for pylon in layout.get("pylons", []):
        px, py = pylon["pos"]
        r = float(pylon["radius"])
        obs.append(((px - r, py - r), (px + r, py + r)))
    return obs


def shortest_path_2d(
    start: tuple[float, float],
    goal: tuple[float, float],
    obstacles: list[tuple[tuple[float, float], tuple[float, float]]],
    clearance: float = ROBOT_CLEARANCE,
    avoid_circles: list[tuple[float, float, float]] = (),
    step: float = 0.25,
) -> list[tuple[float, float]] | None:
    """8-connected grid A* pathfinder with optional moving-obstacle circles and string-pull smoothing."""

    def seg_clear(a: tuple[float, float], b: tuple[float, float], clr: float) -> bool:
        dist = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(2, int(math.ceil(dist / 0.14)))
        for k in range(1, n):
            t = k / n
            pt = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
            if not point_clear(pt, obstacles, clr, avoid_circles):
                return False
        return True

    if point_clear(goal, obstacles, clearance - 0.04, avoid_circles) and seg_clear(start, goal, clearance):
        return [tuple(start), tuple(goal)]

    nx = int(round((2.0 * ARENA_HALF_X) / step))
    ny = int(round((2.0 * ARENA_HALF_Y) / step))

    def to_cell(pt: tuple[float, float]) -> tuple[int, int]:
        ix = max(0, min(nx, int(round((pt[0] + ARENA_HALF_X) / step))))
        iy = max(0, min(ny, int(round((pt[1] + ARENA_HALF_Y) / step))))
        return (ix, iy)

    def to_xy(cell: tuple[int, int]) -> tuple[float, float]:
        return (-ARENA_HALF_X + cell[0] * step, -ARENA_HALF_Y + cell[1] * step)

    def nearest_free(cell: tuple[int, int], use_circles: bool = True) -> tuple[int, int] | None:
        circ = avoid_circles if use_circles else ()
        if point_clear(to_xy(cell), obstacles, clearance, circ):
            return cell
        for r in range(1, 6):
            best = None
            best_d = 1e9
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    c2 = (cell[0] + dx, cell[1] + dy)
                    if 0 <= c2[0] <= nx and 0 <= c2[1] <= ny and point_clear(to_xy(c2), obstacles, clearance, circ):
                        d = dx * dx + dy * dy
                        if d < best_d:
                            best_d = d
                            best = c2
            if best is not None:
                return best
        return None

    sc = nearest_free(to_cell(start), use_circles=True) or nearest_free(to_cell(start), use_circles=False)
    gc = nearest_free(to_cell(goal), use_circles=True)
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
            val = point_clear(to_xy(c), obstacles, clearance, avoid_circles)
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


def make_layout(seed: int) -> dict:
    """Deterministically generate one Fall Guys Egg Scramble arena layout from `seed`."""
    rng = random.Random(int(seed) * 2654435761 + 1013904223)

    # 1. Two padded game-show foam bumper pylons in North/South far wings (clear of pit & nests)
    pylons = [
        {
            "name": "pylon_n",
            "pos": [round(rng.uniform(-0.70, 0.70), 3), round(rng.uniform(2.68, 2.95), 3)],
            "radius": 0.24,
            "color": "pink",
        },
        {
            "name": "pylon_s",
            "pos": [round(rng.uniform(-0.70, 0.70), 3), round(rng.uniform(-2.95, -2.68), 3)],
            "radius": 0.24,
            "color": "yellow",
        },
    ]

    # 2. Robot (Blue Team) and Rival Red Raider start poses facing the central egg pit
    robot_start = {
        "pos": [round(rng.uniform(-2.22, -1.96), 3), round(rng.uniform(-0.42, 0.42), 3)],
        "yaw": round(rng.uniform(-0.18, 0.18), 4),
    }
    rival_start = {
        "pos": [round(rng.uniform(2.04, 2.30), 3), round(rng.uniform(-0.42, 0.42), 3)],
        "yaw": round(math.pi + rng.uniform(-0.18, 0.18), 4),
    }

    # 3. 2 Golden Eggs (5 pts each): one in North pit wing, one in South pit wing (>= 2.20 m apart)
    # Randomize which wing is slightly closer to Rival per seed so the race stays dynamic
    g0_pos = [round(rng.uniform(-0.34, 0.34), 3), round(rng.uniform(1.18, 1.62), 3), 0.0]
    g1_pos = [round(rng.uniform(-0.34, 0.34), 3), round(rng.uniform(-1.62, -1.18), 3), 0.0]
    if rng.random() < 0.5:
        g0_pos, g1_pos = g1_pos, g0_pos

    eggs: list[dict] = [
        {
            "name": "gold_0",
            "kind": "gold",
            "points": 5,
            "mass": 0.50,
            "pos": g0_pos,
            "yaw": round(rng.uniform(-math.pi, math.pi), 4),
        },
        {
            "name": "gold_1",
            "kind": "gold",
            "points": 5,
            "mass": 0.50,
            "pos": g1_pos,
            "yaw": round(rng.uniform(-math.pi, math.pi), 4),
        },
    ]

    # 4. 7 Regular White Eggs (1 pt each) distributed across central pit with guaranteed spacing
    # Use deterministic stratified anchor slots + bounded jitter so zero seeds ever fail spacing
    white_anchors = [
        (-1.05, 0.85),
        (-1.08, -0.15),
        (-0.98, -1.05),
        (0.02, 0.42),
        (-0.08, -0.45),
        (0.98, 0.72),
        (1.02, -0.78),
    ]
    rng.shuffle(white_anchors)
    band_palette = ("cyan", "pink", "mint", "lavender", "coral", "sky", "lemon")
    placed_xy = [(e["pos"][0], e["pos"][1]) for e in eggs]

    for idx, (ax, ay) in enumerate(white_anchors):
        chosen = (ax, ay)
        for _ in range(40):
            cx = round(max(-1.32, min(1.32, ax + rng.uniform(-0.24, 0.24))), 3)
            cy = round(max(-1.82, min(1.82, ay + rng.uniform(-0.24, 0.24))), 3)
            if all(math.hypot(cx - px, cy - py) >= MIN_EGG_SPACING_M for px, py in placed_xy):
                chosen = (cx, cy)
                break
        placed_xy.append(chosen)
        eggs.append(
            {
                "name": f"white_{idx}",
                "kind": "white",
                "points": 1,
                "mass": 0.35,
                "band": band_palette[idx % len(band_palette)],
                "pos": [chosen[0], chosen[1], 0.0],
                "yaw": round(rng.uniform(-math.pi, math.pi), 4),
            }
        )

    # 5. Recessed Blue & Red Nest deposit slots (9 clean slots each inside the basin)
    slot_ys = [-1.14, -0.85, -0.57, -0.28, 0.0, 0.28, 0.57, 0.85, 1.14]
    blue_slots = [
        {
            "index": i,
            "drop_xy": [BLUE_DROP_X - (0.04 if i % 2 else 0.0), round(sy, 3)],
            "stand_xy": [BLUE_STAND_X, round(sy, 3)],
            "stand_yaw": round(math.pi, 6),
        }
        for i, sy in enumerate(slot_ys)
    ]
    red_slots = [
        {
            "index": i,
            "drop_xy": [RED_DROP_X + (0.04 if i % 2 else 0.0), round(sy, 3)],
            "stand_xy": [RED_STAND_X, round(sy, 3)],
            "stand_yaw": 0.0,
        }
        for i, sy in enumerate(slot_ys)
    ]

    # 6. Visual game-show lighting tint variation driven by seed (never affects physics)
    lighting = {
        "sun_azimuth_deg": round(rng.uniform(-24.0, 24.0), 2),
        "pastel_shift": round(rng.uniform(0.0, 1.0), 3),
    }

    return {
        "version": LAYOUT_VERSION,
        "seed": int(seed),
        "arena_half": [ARENA_HALF_X, ARENA_HALF_Y],
        "blue_nest": {"bounds": list(BLUE_NEST_BOUNDS), "rim_x": BLUE_RIM_X, "slots": blue_slots},
        "red_nest": {"bounds": list(RED_NEST_BOUNDS), "rim_x": RED_RIM_X, "slots": red_slots},
        "blue_buzzer": {
            "pos": list(BUZZER_POS),
            "stand_xy": list(BUZZER_STAND),
            "stand_yaw": round(BUZZER_STAND_YAW, 6),
        },
        "pylons": pylons,
        "robot_start": robot_start,
        "rival_start": rival_start,
        "eggs": eggs,
        "lighting": lighting,
    }


def faults(layout: dict) -> list[str]:
    """Audit a layout dictionary for every geometric, spacing, reachability, and balance fault."""
    found: list[str] = []
    obs = static_obstacles(layout)

    eggs = layout.get("eggs", [])
    golds = [e for e in eggs if e["kind"] == "gold"]
    whites = [e for e in eggs if e["kind"] == "white"]
    if len(golds) != 2 or len(whites) != 7:
        found.append("wrong_egg_count")

    # Robot & Rival starts clear of obstacles and spaced cleanly apart
    rpos = tuple(layout["robot_start"]["pos"])
    vpos = tuple(layout["rival_start"]["pos"])
    if not point_clear(rpos, obs, ROBOT_CLEARANCE):
        found.append("robot_start_blocked")
    if not point_clear(vpos, obs, ROBOT_CLEARANCE):
        found.append("rival_start_blocked")
    if math.hypot(rpos[0] - vpos[0], rpos[1] - vpos[1]) < 3.40:
        found.append("starts_too_close")

    # Egg spacing, floor support, and outside-nest check
    min_pair = math.inf
    for i, e1 in enumerate(eggs):
        if abs(float(e1["pos"][2])) > 0.01:
            found.append("egg_off_floor")
        ex, ey = float(e1["pos"][0]), float(e1["pos"][1])
        if not point_clear((ex, ey), obs, 0.25):
            found.append("egg_inside_obstacle")
        for e2 in eggs[i + 1 :]:
            d = math.hypot(ex - float(e2["pos"][0]), ey - float(e2["pos"][1]))
            min_pair = min(min_pair, d)
    if min_pair < MIN_EGG_SPACING_M - 1e-6:
        found.append("egg_overlap")

    if len(golds) == 2:
        gd = math.hypot(golds[0]["pos"][0] - golds[1]["pos"][0], golds[0]["pos"][1] - golds[1]["pos"][1])
        if gd < MIN_GOLD_SPACING_M:
            found.append("gold_eggs_too_close")

    # Reachability from Blue start to every egg, Blue Nest stand, and Blue Buzzer stand
    for e in eggs:
        if shortest_path_2d(rpos, (e["pos"][0], e["pos"][1]), obs, clearance=ROBOT_CLEARANCE) is None:
            found.append("egg_unreachable_blue")
            break
    for e in eggs:
        if shortest_path_2d(vpos, (e["pos"][0], e["pos"][1]), obs, clearance=ROBOT_CLEARANCE) is None:
            found.append("egg_unreachable_red")
            break
    for slot in layout["blue_nest"]["slots"]:
        if not point_clear(tuple(slot["stand_xy"]), obs, ROBOT_CLEARANCE - 0.04):
            found.append("blue_nest_stand_blocked")
            break
        if shortest_path_2d(rpos, tuple(slot["stand_xy"]), obs, clearance=ROBOT_CLEARANCE - 0.04) is None:
            found.append("blue_nest_unreachable")
            break
    if shortest_path_2d(rpos, tuple(layout["blue_buzzer"]["stand_xy"]), obs, clearance=ROBOT_CLEARANCE - 0.04) is None:
        found.append("buzzer_unreachable")
    for slot in layout["red_nest"]["slots"]:
        if not point_clear(tuple(slot["stand_xy"]), obs, ROBOT_CLEARANCE - 0.04):
            found.append("red_nest_stand_blocked")
            break

    return list(dict.fromkeys(found))


def describe_layout(seed: int) -> dict:
    """Return layout metrics, fault list, and full layout dict for `scan_layouts.py`."""
    layout = make_layout(seed)
    probs = faults(layout)
    eggs = layout["eggs"]
    golds = [e for e in eggs if e["kind"] == "gold"]
    whites = [e for e in eggs if e["kind"] == "white"]
    rpos = layout["robot_start"]["pos"]
    vpos = layout["rival_start"]["pos"]

    min_pair = min(
        math.hypot(eggs[i]["pos"][0] - eggs[j]["pos"][0], eggs[i]["pos"][1] - eggs[j]["pos"][1])
        for i in range(len(eggs))
        for j in range(i + 1, len(eggs))
    )
    gold_sep = math.hypot(golds[0]["pos"][0] - golds[1]["pos"][0], golds[0]["pos"][1] - golds[1]["pos"][1])
    blue_to_near_gold = min(math.hypot(g["pos"][0] - rpos[0], g["pos"][1] - rpos[1]) for g in golds)
    rival_to_near_gold = min(math.hypot(g["pos"][0] - vpos[0], g["pos"][1] - vpos[1]) for g in golds)
    blue_to_near_white = min(math.hypot(w["pos"][0] - rpos[0], w["pos"][1] - rpos[1]) for w in whites)

    return {
        "min_egg_gap_m": round(min_pair, 3),
        "gold_sep_m": round(gold_sep, 3),
        "blue_to_gold_m": round(blue_to_near_gold, 3),
        "rival_to_gold_m": round(rival_to_near_gold, 3),
        "blue_to_white_m": round(blue_to_near_white, 3),
        "robot_start_y_m": round(float(rpos[1]), 3),
        "problems": probs,
        "layout": layout,
    }
