"""Seed-driven layout generator, geometric validator, and Infected patrol timetable.

Pure Python standard library only so scan_layouts.py and unittest work without MuJoCo.
"""

import heapq
import math
import random

from env.detect import line_of_sight_blocked, seen
from env.rules import NUMBERS

LAYOUT_VERSION = 1

# Fixed garage atrium interior bounds (m)
ARENA_HALF_X = 6.4
ARENA_HALF_Y = 5.5
ROBOT_RADIUS = 0.36  # half diagonal of 0.50x0.50 base
MIN_PASSAGE_M = 1.35  # comfortable clearance for mobile Panda carrying a jerrycan
CAN_RADIUS = 0.14
INFECTED_RADIUS = 0.24
CRATE_HALF = (0.34, 0.26)

# Generator static geometry dimensions (centered at (gen_x, gen_y))
GEN_HALF_X = 0.62
GEN_HALF_Y = 0.38
FUNNEL_LOCAL = (-0.20, -0.46, 0.58)  # front-left protruding intake funnel
LEVER_LOCAL = (0.38, -0.42, 0.54)    # front-right hinged ignition lever pivot


def _round_pt(pt):
    return [round(float(v), 3) for v in pt]


def box_bounds(center, half_size):
    return (
        (center[0] - half_size[0], center[1] - half_size[1]),
        (center[0] + half_size[0], center[1] + half_size[1]),
    )


def boxes_overlap(b1, b2, margin=0.0):
    (x10, y10), (x11, y11) = b1
    (x20, y20), (x21, y21) = b2
    return not (
        x11 + margin <= x20
        or x21 + margin <= x10
        or y11 + margin <= y20
        or y21 + margin <= y10
    )


def point_clear(pt, obstacles, margin):
    px, py = pt
    if abs(px) > ARENA_HALF_X - margin or abs(py) > ARENA_HALF_Y - margin:
        return False
    for low, high in obstacles:
        if low[0] - margin <= px <= high[0] + margin and low[1] - margin <= py <= high[1] + margin:
            return False
    return True


def static_obstacles(layout, include_crates=True):
    """Return list of axis-aligned 2D bounding boxes (low_xy, high_xy) for collision checks."""
    boxes = [box_bounds(p["pos"], p["half"]) for p in layout["pillars"]]
    boxes.append(box_bounds(layout["generator"]["pos"], (GEN_HALF_X, GEN_HALF_Y)))
    if include_crates:
        for crate in layout["crates"]:
            boxes.append(box_bounds(crate["pos"], crate["half"]))
    return boxes


def occluder_boxes(layout):
    """Tall architectural structures (concrete piers + generator) that block Infected line-of-sight."""
    boxes = [box_bounds(p["pos"], p["half"]) for p in layout["pillars"]]
    boxes.append(box_bounds(layout["generator"]["pos"], (GEN_HALF_X, GEN_HALF_Y)))
    return boxes


def infected_patrol_pose(layout, t):
    """Deterministic position (x, y) and unit facing (fx, fy) of the patrolling Infected at time t."""
    patrol = layout["patrol"]
    pts = [tuple(p) for p in patrol["waypoints"]]
    if patrol["direction"] < 0:
        pts = list(reversed(pts))
    segs = []
    total = 0.0
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        segs.append((a, b, length))
        total += length
    dist = (patrol["phase"] * total + float(t) * patrol["speed"]) % total
    acc = 0.0
    for a, b, length in segs:
        if acc + length >= dist or length <= 1e-9:
            u = (dist - acc) / max(length, 1e-9)
            x = a[0] + u * (b[0] - a[0])
            y = a[1] + u * (b[1] - a[1])
            fx = (b[0] - a[0]) / max(length, 1e-9)
            fy = (b[1] - a[1]) / max(length, 1e-9)
            return (x, y), (fx, fy)
        acc += length
    a, b, length = segs[0]
    return a, ((b[0] - a[0]) / max(length, 1e-9), (b[1] - a[1]) / max(length, 1e-9))


def shortest_path_2d(start_xy, goal_xy, obstacles, clearance=0.46, step=0.25, avoid_box=None):
    """Grid A* pathfinder in 2D arena; returns waypoint list [(x, y), ...] or None if unreachable."""
    nx = int(round((2 * ARENA_HALF_X) / step))
    ny = int(round((2 * ARENA_HALF_Y) / step))

    def to_cell(pt):
        ix = max(0, min(nx - 1, int(round((pt[0] + ARENA_HALF_X) / step))))
        iy = max(0, min(ny - 1, int(round((pt[1] + ARENA_HALF_Y) / step))))
        return (ix, iy)

    def to_xy(cell):
        return (-ARENA_HALF_X + cell[0] * step, -ARENA_HALF_Y + cell[1] * step)

    all_obs = list(obstacles)
    if avoid_box is not None:
        all_obs.append(avoid_box)

    def free(cell):
        return point_clear(to_xy(cell), all_obs, clearance)

    s_cell = to_cell(start_xy)
    g_cell = to_cell(goal_xy)

    # Snap start/goal to nearest free cell if slightly close to margin
    def nearest_free(cell):
        if free(cell):
            return cell
        for r in range(1, 5):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    cand = (cell[0] + dx, cell[1] + dy)
                    if 0 <= cand[0] < nx and 0 <= cand[1] < ny and free(cand):
                        return cand
        return None

    s_cell = nearest_free(s_cell)
    g_cell = nearest_free(g_cell)
    if s_cell is None or g_cell is None:
        return None

    open_q = [(0.0, s_cell)]
    came = {s_cell: None}
    g_score = {s_cell: 0.0}
    nbrs = [
        (1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
        (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142),
    ]
    while open_q:
        _, cur = heapq.heappop(open_q)
        if cur == g_cell:
            raw = []
            while cur is not None:
                raw.append(to_xy(cur))
                cur = came[cur]
            raw.reverse()
            raw[0] = (float(start_xy[0]), float(start_xy[1]))
            raw[-1] = (float(goal_xy[0]), float(goal_xy[1]))
            return _simplify_path(raw, all_obs, clearance)
        for dx, dy, cost in nbrs:
            nxt = (cur[0] + dx, cur[1] + dy)
            if not (0 <= nxt[0] < nx and 0 <= nxt[1] < ny):
                continue
            if not free(nxt):
                continue
            if dx != 0 and dy != 0 and not (free((cur[0] + dx, cur[1])) and free((cur[0], cur[1] + dy))):
                continue
            cand_g = g_score[cur] + cost * step
            if cand_g < g_score.get(nxt, math.inf):
                g_score[nxt] = cand_g
                h = math.hypot(nxt[0] - g_cell[0], nxt[1] - g_cell[1]) * step
                heapq.heappush(open_q, (cand_g + h, nxt))
                came[nxt] = cur
    return None


def _segment_clear(a, b, obstacles, clearance):
    dist = math.hypot(b[0] - a[0], b[1] - a[1])
    steps = max(2, int(math.ceil(dist / 0.12)))
    for i in range(1, steps):
        u = i / steps
        pt = (a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]))
        if not point_clear(pt, obstacles, clearance):
            return False
    return True


def _simplify_path(pts, obstacles, clearance):
    if len(pts) <= 2:
        return pts
    out = [pts[0]]
    idx = 0
    while idx < len(pts) - 1:
        far = len(pts) - 1
        while far > idx + 1 and not _segment_clear(pts[idx], pts[far], obstacles, clearance):
            far -= 1
        out.append(pts[far])
        idx = far
    return out


def path_length(pts):
    if not pts or len(pts) < 2:
        return 0.0
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def compute_can_stand_pose(can, obstacles, robot_clearance=0.45):
    """Find a clear stand position and robot yaw 0.55 m away from a jerrycan to grasp its top handle."""
    cx, cy = can["pos"][0], can["pos"][1]
    can_yaw = can["yaw"]
    # Try standing behind the can (-X local so spout +X faces forward), then opposite/side angles
    candidates = [
        (can_yaw + math.pi, can_yaw),
        (can_yaw, (can_yaw + math.pi) % (2 * math.pi)),
        (can_yaw + math.pi / 2, (can_yaw - math.pi / 2) % (2 * math.pi)),
        (can_yaw - math.pi / 2, (can_yaw + math.pi / 2) % (2 * math.pi)),
    ]
    for approach_ang, face_yaw in candidates:
        sx = cx + 0.55 * math.cos(approach_ang)
        sy = cy + 0.55 * math.sin(approach_ang)
        if point_clear((sx, sy), obstacles, robot_clearance):
            return [round(sx, 3), round(sy, 3)], round(face_yaw, 3)
    return None, None


def make_layout(seed):
    """Deterministically generate one concrete garage atrium layout from an integer seed."""
    rng = random.Random(int(seed) * 10007 + 4219)

    gen_x = round(rng.uniform(-0.32, 0.32), 3)
    gen_y = 4.18
    generator = {
        "pos": [gen_x, gen_y],
        "funnel": [round(gen_x + FUNNEL_LOCAL[0], 3), round(gen_y + FUNNEL_LOCAL[1], 3), FUNNEL_LOCAL[2]],
        "lever": [round(gen_x + LEVER_LOCAL[0], 3), round(gen_y + LEVER_LOCAL[1], 3), LEVER_LOCAL[2]],
        "pour_stand": [round(gen_x + FUNNEL_LOCAL[0], 3), round(gen_y + FUNNEL_LOCAL[1] - 0.59, 3)],
        "lever_stand": [round(gen_x + LEVER_LOCAL[0], 3), round(gen_y + LEVER_LOCAL[1] - 0.60, 3)],
        "drop_apron_left": [round(gen_x - 1.18, 3), round(gen_y - 0.72, 3)],
        "drop_apron_right": [round(gen_x + 1.18, 3), round(gen_y - 0.72, 3)],
    }

    # 4 heavy architectural concrete shear piers creating West, Central, and East lanes
    jx = round(rng.uniform(-0.10, 0.10), 3)
    jy_n = round(rng.uniform(-0.10, 0.10), 3)
    jy_s = round(rng.uniform(-0.10, 0.10), 3)
    pillars = [
        {"name": "pillar_nw", "pos": [round(-2.38 + jx, 3), round(1.42 + jy_n, 3)], "half": [0.38, 0.90]},
        {"name": "pillar_ne", "pos": [round(2.38 + jx, 3), round(1.42 + jy_n, 3)], "half": [0.38, 0.90]},
        {"name": "pillar_sw", "pos": [round(-2.38 + jx, 3), round(-2.05 + jy_s, 3)], "half": [0.38, 0.96]},
        {"name": "pillar_se", "pos": [round(2.38 + jx, 3), round(-2.05 + jy_s, 3)], "half": [0.38, 0.96]},
    ]

    # Patrolling Infected loop strictly inside the central corridor
    px_half = round(rng.uniform(0.95, 1.12), 3)
    py_n = round(rng.uniform(1.10, 1.30), 3)
    py_s = round(rng.uniform(-3.10, -2.90), 3)
    patrol = {
        "waypoints": [
            [round(-px_half + jx, 3), py_n],
            [round(px_half + jx, 3), py_n],
            [round(px_half + jx, 3), py_s],
            [round(-px_half + jx, 3), py_s],
        ],
        "direction": 1 if rng.random() < 0.5 else -1,
        "phase": round(rng.uniform(0.0, 1.0), 4),
        "speed": round(rng.uniform(0.50, 0.56), 3),
    }

    # Robot start bay: South-West or South-East sheltered vestibule (0% patrol exposure so `nothing` times out cleanly)
    start_side = -1 if (int(seed) + rng.randint(0, 1)) % 2 == 0 else 1
    robot_start = {
        "pos": [
            round(start_side * rng.uniform(5.40, 5.72), 3),
            round(rng.uniform(-4.90, -4.60), 3),
        ],
        "yaw": round(math.pi / 2 + rng.uniform(-0.18, 0.18), 3),
        "side": "west" if start_side < 0 else "east",
    }

    # Cover pockets directly behind the 4 piers (verified 0% LOS exposure; north pockets staged close to apron)
    cover_spots = {
        "nw": [round(pillars[0]["pos"][0] - 1.06, 3), round(pillars[0]["pos"][1] + 0.66, 3)],
        "ne": [round(pillars[1]["pos"][0] + 1.06, 3), round(pillars[1]["pos"][1] + 0.66, 3)],
        "sw": [round(pillars[2]["pos"][0] - 1.06, 3), round(pillars[2]["pos"][1] - 0.30, 3)],
        "se": [round(pillars[3]["pos"][0] + 1.06, 3), round(pillars[3]["pos"][1] - 0.30, 3)],
    }

    # Base obstacle list before placing crates & cans
    base_obs = [box_bounds(p["pos"], p["half"]) for p in pillars]
    base_obs.append(box_bounds(generator["pos"], (GEN_HALF_X, GEN_HALF_Y)))

    # 3 movable industrial wooden crates along outer walls / corners (never blocking passages or patrol)
    crate_zones = [
        ((-5.75, -5.45), (2.75, 4.45)),
        ((5.45, 5.75), (2.75, 4.45)),
        ((-5.75, -5.45), (-0.75, 0.65)),
        ((5.45, 5.75), (-0.75, 0.65)),
    ]
    chosen_crate_zones = rng.sample(crate_zones, 3)
    crates = []
    for idx, (xr, yr) in enumerate(chosen_crate_zones):
        cx = round(rng.uniform(*xr), 3)
        cy = round(rng.uniform(*yr), 3)
        crates.append({
            "name": f"crate_{idx}",
            "pos": [cx, cy],
            "half": list(CRATE_HALF),
            "yaw": round(rng.uniform(-0.12, 0.12), 3),
        })
    all_obs = base_obs + [box_bounds(c["pos"], c["half"]) for c in crates]

    # 5 fuel jerrycans distributed across West, East, and opposite-South bays
    opp = -start_side
    can_bays = [
        ("west_north", (-5.10, -3.70), (2.30, 3.85)),
        ("west_mid", (-5.10, -3.80), (-1.55, 0.35)),
        ("east_north", (3.70, 5.10), (2.30, 3.85)),
        ("east_mid", (3.80, 5.10), (-1.55, 0.35)),
        (
            "south_opposite",
            (3.40, 5.10) if opp > 0 else (-5.10, -3.40),
            (-4.45, -3.35),
        ),
    ]
    rng.shuffle(can_bays)
    cans = []
    for idx, (bay_name, xr, yr) in enumerate(can_bays):
        placed = None
        for _ in range(60):
            cx = round(rng.uniform(*xr), 3)
            cy = round(rng.uniform(*yr), 3)
            # Keep comfortable spacing from robot start, other cans, and obstacles
            if math.hypot(cx - robot_start["pos"][0], cy - robot_start["pos"][1]) < 1.15:
                continue
            if any(math.hypot(cx - c["pos"][0], cy - c["pos"][1]) < 0.95 for c in cans):
                continue
            if not point_clear((cx, cy), all_obs, 0.50):
                continue
            # Orient can spout gently inward/northward so stand pose behind it is wide open
            yaw = round(rng.uniform(-0.35, 0.35) + (0.0 if cx < 0 else math.pi), 3)
            cand = {"name": f"can_{idx}", "bay": bay_name, "pos": [cx, cy], "yaw": yaw}
            stand_xy, stand_yaw = compute_can_stand_pose(cand, all_obs)
            if stand_xy is not None:
                cand["stand_pos"] = stand_xy
                cand["stand_yaw"] = stand_yaw
                placed = cand
                break
        if placed is None:
            # Deterministic fallback at bay center
            cx = round(0.5 * (xr[0] + xr[1]), 3)
            cy = round(0.5 * (yr[0] + yr[1]), 3)
            yaw = 0.0 if cx < 0 else round(math.pi, 3)
            placed = {"name": f"can_{idx}", "bay": bay_name, "pos": [cx, cy], "yaw": yaw}
            stand_xy, stand_yaw = compute_can_stand_pose(placed, all_obs)
            placed["stand_pos"] = stand_xy or [round(cx + (0.55 if cx < 0 else -0.55), 3), cy]
            placed["stand_yaw"] = stand_yaw if stand_yaw is not None else yaw
        cans.append(placed)

    return {
        "version": LAYOUT_VERSION,
        "seed": int(seed),
        "arena_half": [ARENA_HALF_X, ARENA_HALF_Y],
        "generator": generator,
        "pillars": pillars,
        "crates": crates,
        "patrol": patrol,
        "robot_start": robot_start,
        "cover_spots": cover_spots,
        "cans": cans,
    }


def faults(layout):
    """Inspect a generated layout and return a list of named defect strings (empty if valid)."""
    problems = []
    quota = int(NUMBERS["can_quota"][1])
    cans = layout.get("cans", [])
    if len(cans) < quota:
        problems.append("insufficient_cans")

    obs_static = static_obstacles(layout, include_crates=True)
    obs_no_crates = static_obstacles(layout, include_crates=False)
    occluders = occluder_boxes(layout)

    # 1. Check overlaps between static obstacles (pillars, generator, crates)
    for i in range(len(obs_static)):
        for j in range(i + 1, len(obs_static)):
            if boxes_overlap(obs_static[i], obs_static[j], margin=0.05):
                problems.append("obstacle_overlap")
                break
        if "obstacle_overlap" in problems:
            break

    # 2. Check minimum passage widths around pillars and walls
    pillars = layout["pillars"]
    # Outer lanes and central corridor
    p_nw, p_ne, p_sw, p_se = pillars[0], pillars[1], pillars[2], pillars[3]
    west_lane_w = (p_nw["pos"][0] - p_nw["half"][0]) - (-ARENA_HALF_X)
    east_lane_w = ARENA_HALF_X - (p_ne["pos"][0] + p_ne["half"][0])
    center_lane_w = (p_ne["pos"][0] - p_ne["half"][0]) - (p_nw["pos"][0] + p_nw["half"][0])
    mid_aisle_w = (p_nw["pos"][1] - p_nw["half"][1]) - (p_sw["pos"][1] + p_sw["half"][1])
    north_apron_w = (layout["generator"]["pos"][1] - GEN_HALF_Y) - (p_nw["pos"][1] + p_nw["half"][1])
    south_aisle_w = (p_sw["pos"][1] - p_sw["half"][1]) - (-ARENA_HALF_Y)
    if min(west_lane_w, east_lane_w, center_lane_w, mid_aisle_w, north_apron_w, south_aisle_w) < MIN_PASSAGE_M:
        problems.append("narrow_passage")

    # 3. Check robot start clearance & safety from Infected patrol sight cone
    rpos = tuple(layout["robot_start"]["pos"])
    if not point_clear(rpos, obs_static, ROBOT_RADIUS + 0.05):
        problems.append("robot_start_blocked")

    sight_reach = float(NUMBERS["sight_reach_m"][1])
    sight_half = float(NUMBERS["sight_half_angle_deg"][1])
    # Verify robot spawn is unseen across entire patrol loop so `nothing` survives until clock expiry
    perim = 0.0
    wpts = layout["patrol"]["waypoints"]
    for i in range(len(wpts)):
        a, b = wpts[i], wpts[(i + 1) % len(wpts)]
        perim += math.hypot(b[0] - a[0], b[1] - a[1])
    loop_s = perim / max(layout["patrol"]["speed"], 0.1)
    for k in range(64):
        eye, facing = infected_patrol_pose(layout, (k / 64.0) * loop_s)
        blocked = line_of_sight_blocked(eye, rpos, occluders)
        if seen(eye, facing, rpos, sight_reach, sight_half, blocked=blocked):
            problems.append("spawn_exposed_to_patrol")
            break

    # 4. Check patrol loop is completely clear of obstacles and generator pour stand
    pour_stand = tuple(layout["generator"]["pour_stand"])
    patrol_clear = True
    for k in range(32):
        pt, _ = infected_patrol_pose(layout, (k / 32.0) * loop_s)
        if not point_clear(pt, obs_static, INFECTED_RADIUS + 0.12):
            patrol_clear = False
            break
        if math.hypot(pt[0] - pour_stand[0], pt[1] - pour_stand[1]) < ROBOT_RADIUS + INFECTED_RADIUS + 0.12:
            patrol_clear = False
            break
    if not patrol_clear:
        problems.append("patrol_blocked")

    # 5. Check generator pour stand & lever stand clearance and reachability
    lever_stand = tuple(layout["generator"]["lever_stand"])
    if not point_clear(pour_stand, obs_static, ROBOT_RADIUS + 0.04):
        problems.append("generator_pour_blocked")
    if not point_clear(lever_stand, obs_static, ROBOT_RADIUS + 0.04):
        problems.append("generator_lever_blocked")
    path_to_gen = shortest_path_2d(rpos, pour_stand, obs_static)
    if path_to_gen is None or shortest_path_2d(pour_stand, lever_stand, obs_static) is None:
        problems.append("generator_unreachable")

    # 6. Check every jerrycan has no overlap, has a valid grasp stand pose, and is reachable from start and to generator
    for idx, can in enumerate(cans):
        cpos = tuple(can["pos"])
        if "can_overlap" not in problems:
            if not point_clear(cpos, obs_static, CAN_RADIUS + 0.08):
                problems.append("can_overlap")
            else:
                for other in cans[idx + 1:]:
                    if math.hypot(cpos[0] - other["pos"][0], cpos[1] - other["pos"][1]) < 2 * CAN_RADIUS + 0.12:
                        problems.append("can_overlap")
                        break
        if "can_unreachable" not in problems:
            stand_xy, _ = compute_can_stand_pose(can, obs_static)
            if stand_xy is None:
                problems.append("can_unreachable")
            elif shortest_path_2d(rpos, stand_xy, obs_static) is None or shortest_path_2d(stand_xy, pour_stand, obs_static) is None:
                problems.append("can_unreachable")

    # 7. Check feasibility against time budget (crude flanking lower bound)
    total_way = 0.0
    cur = rpos
    for can in cans:
        stand_xy = tuple(can.get("stand_pos", can["pos"]))
        p1 = shortest_path_2d(cur, stand_xy, obs_no_crates)
        p2 = shortest_path_2d(stand_xy, pour_stand, obs_no_crates)
        if p1 and p2:
            total_way += path_length(p1) + path_length(p2)
        cur = pour_stand
    est_s = total_way / 0.80 + len(cans) * (3.0 + 4.0) + 4.0
    budget_s = min(
        float(NUMBERS["safety_limit_s"][1]),
        float(NUMBERS["initial_clock_s"][1]) + max(0, len(cans) - 1) * float(NUMBERS["bonus_per_can_s"][1]),
    )
    if est_s > budget_s:
        problems.append("impossible_in_time")

    return list(dict.fromkeys(problems))


def layout_metrics(layout):
    """Summary geometry numbers for scan_layouts.py."""
    obs = static_obstacles(layout, include_crates=True)
    rpos = tuple(layout["robot_start"]["pos"])
    pour = tuple(layout["generator"]["pour_stand"])
    total_way = 0.0
    cur = rpos
    # Order cans nearest-first for consistent distance metric
    remaining = list(layout["cans"])
    while remaining:
        remaining.sort(key=lambda c: math.hypot(c["pos"][0] - cur[0], c["pos"][1] - cur[1]))
        c = remaining.pop(0)
        stand = tuple(c["stand_pos"])
        p1 = shortest_path_2d(cur, stand, obs) or [cur, stand]
        p2 = shortest_path_2d(stand, pour, obs) or [stand, pour]
        total_way += path_length(p1) + path_length(p2)
        cur = pour
    wpts = layout["patrol"]["waypoints"]
    patrol_len = sum(
        math.hypot(wpts[(i + 1) % len(wpts)][0] - wpts[i][0], wpts[(i + 1) % len(wpts)][1] - wpts[i][1])
        for i in range(len(wpts))
    )
    return {
        "cans": len(layout["cans"]),
        "way_m": round(total_way, 2),
        "patrol_loop_s": round(patrol_len / layout["patrol"]["speed"], 2),
        "gen_x_m": round(layout["generator"]["pos"][0], 3),
        "start_x_m": round(layout["robot_start"]["pos"][0], 3),
    }
