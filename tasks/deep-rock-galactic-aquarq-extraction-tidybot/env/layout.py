"""Deterministic procedural Hoxxes IV cavern generator, A* pathfinder, and invariant scanner.

Zero simulator imports so `scan_layouts.py` and pure-Python CI tests run with Python `-S`.
Every random choice is driven strictly by `random.Random(seed)`.
"""

from __future__ import annotations

import heapq
import math
import random

from env.detect import point_in_glyphid_danger, segment_hits_aabb
from env.rules import NUMBERS

ARENA_HALF_X = 5.45
ARENA_HALF_Y = 4.85

ROBOT_HALF = 0.25
ROBOT_CLEARANCE_FREE = 0.42
ROBOT_CLEARANCE_LOADED = 0.46

GLYPHID_SPEED_MPS = float(NUMBERS["glyphid_speed_mps"][1])
GLYPHID_CONE_RANGE = float(NUMBERS["glyphid_cone_range_m"][1])
GLYPHID_CONE_HALF_RAD = math.radians(float(NUMBERS["glyphid_cone_half_angle_deg"][1]))
GLYPHID_PROX_RADIUS = float(NUMBERS["glyphid_prox_radius_m"][1])

PANDA_MAX_REACH_M = 0.792
POCKET_STAND_DIST = 0.62
CHUTE_STAND_OFFSET_Y = -0.66
BUTTON_STAND_OFFSET_Y = -0.66


def ellipse_point_and_yaw(
    center: tuple[float, float],
    rx: float,
    ry: float,
    theta: float,
    direction: int,
) -> tuple[float, float, float]:
    """Return `(x, y, heading_yaw)` on the patrol ellipse for angle `theta` and `direction` (+1 CCW, -1 CW)."""
    cx, cy = float(center[0]), float(center[1])
    x = cx + rx * math.cos(theta)
    y = cy + ry * math.sin(theta)
    tx = -rx * math.sin(theta) * direction
    ty = ry * math.cos(theta) * direction
    yaw = math.atan2(ty, tx)
    return x, y, yaw


def ellipse_circumference(rx: float, ry: float, samples: int = 360) -> float:
    total = 0.0
    dth = 2.0 * math.pi / samples
    for i in range(samples):
        th = (i + 0.5) * dth
        total += math.hypot(-rx * math.sin(th), ry * math.cos(th)) * dth
    return total


def advance_patrol_theta(
    theta: float,
    rx: float,
    ry: float,
    direction: int,
    speed_mps: float,
    dt: float,
) -> float:
    """Advance parametric ellipse angle `theta` by arc length `speed_mps * dt` (RK2 midpoint)."""
    ds1 = max(1e-6, math.hypot(-rx * math.sin(theta), ry * math.cos(theta)))
    dth1 = direction * speed_mps * dt / ds1
    th_mid = theta + 0.5 * dth1
    ds2 = max(1e-6, math.hypot(-rx * math.sin(th_mid), ry * math.cos(th_mid)))
    dth2 = direction * speed_mps * dt / ds2
    return (theta + dth2) % (2.0 * math.pi)


def glyphid_pose_at_time(patrol: dict, t: float, active: bool = True) -> tuple[float, float, float, float]:
    """Deterministically integrate patrol ring pose `(x, y, yaw, theta)` at simulated time `t`."""
    cx, cy = patrol["center"]
    rx, ry = float(patrol["rx"]), float(patrol["ry"])
    direction = int(patrol["direction"])
    theta = float(patrol["start_theta"])
    speed = float(patrol["speed_mps"])
    if active and t > 0.0:
        step = 0.05
        n = int(t // step)
        rem = t - n * step
        for _ in range(n):
            theta = advance_patrol_theta(theta, rx, ry, direction, speed, step)
        if rem > 1e-9:
            theta = advance_patrol_theta(theta, rx, ry, direction, speed, rem)
    x, y, yaw = ellipse_point_and_yaw((cx, cy), rx, ry, theta, direction)
    return x, y, yaw, theta


def static_obstacles(layout: dict, include_pockets: bool = True) -> list[tuple[float, float, float, float]]:
    """Return list of `(xmin, ymin, xmax, ymax)` AABBs for collision-free 2D A* planning."""
    obs: list[tuple[float, float, float, float]] = []
    mh = layout["minehead"]
    obs.append(tuple(float(v) for v in mh["aabb"]))
    for pil in layout["pillars"]:
        px, py = pil["pos"]
        hx, hy = pil["half"]
        obs.append((px - hx, py - hy, px + hx, py + hy))
    if include_pockets:
        for aq in layout["aquarqs"]:
            px, py = aq["pocket_pos"]
            r = float(aq["pocket_half"])
            obs.append((px - r, py - r, px + r, py + r))
    return obs


def vision_occluders(layout: dict) -> list[tuple[float, float, float, float]]:
    """Tall solid structures blocking Glyphid Praetorian line-of-sight (Minehead core + basalt pillars)."""
    occ: list[tuple[float, float, float, float]] = []
    occ.append(tuple(float(v) for v in layout["minehead"]["occluder_aabb"]))
    for pil in layout["pillars"]:
        px, py = pil["pos"]
        hx, hy = pil["half"]
        occ.append((px - hx, py - hy, px + hx, py + hy))
    return occ


def _point_clear(
    x: float,
    y: float,
    obstacles: list[tuple[float, float, float, float]],
    clearance: float,
) -> bool:
    if abs(x) > ARENA_HALF_X - clearance or abs(y) > ARENA_HALF_Y - clearance:
        return False
    for xmin, ymin, xmax, ymax in obstacles:
        if (xmin - clearance) <= x <= (xmax + clearance) and (ymin - clearance) <= y <= (ymax + clearance):
            return False
    return True


def _segment_clear(
    p0: tuple[float, float],
    p1: tuple[float, float],
    obstacles: list[tuple[float, float, float, float]],
    clearance: float,
) -> bool:
    for xmin, ymin, xmax, ymax in obstacles:
        if segment_hits_aabb(p0, p1, (xmin - clearance, ymin - clearance, xmax + clearance, ymax + clearance)):
            return False
    return True


def shortest_path_2d(
    start: tuple[float, float],
    goal: tuple[float, float],
    obstacles: list[tuple[float, float, float, float]],
    clearance: float = ROBOT_CLEARANCE_LOADED,
    step: float = 0.22,
    extra_obstacles: list[tuple[float, float, float, float]] | None = None,
) -> list[tuple[float, float]] | None:
    """Collision-free 8-connected A* path with greedy line-of-sight smoothing."""
    all_obs = list(obstacles) + (list(extra_obstacles) if extra_obstacles else [])
    s = (float(start[0]), float(start[1]))
    g = (float(goal[0]), float(goal[1]))
    if math.hypot(s[0] - g[0], s[1] - g[1]) < 0.05:
        return [s, g]
    if _segment_clear(s, g, all_obs, clearance):
        return [s, g]

    nx = int(round((2.0 * ARENA_HALF_X) / step))
    ny = int(round((2.0 * ARENA_HALF_Y) / step))

    def to_grid(pt: tuple[float, float]) -> tuple[int, int]:
        ix = max(0, min(nx, int(round((pt[0] + ARENA_HALF_X) / step))))
        iy = max(0, min(ny, int(round((pt[1] + ARENA_HALF_Y) / step))))
        return ix, iy

    def to_world(ix: int, iy: int) -> tuple[float, float]:
        return (-ARENA_HALF_X + ix * step, -ARENA_HALF_Y + iy * step)

    def nearest_free(pt: tuple[float, float]) -> tuple[int, int] | None:
        ci, cj = to_grid(pt)
        best = None
        best_d = 1e9
        for r in range(0, 6):
            for di in range(-r, r + 1):
                for dj in range(-r, r + 1):
                    ni, nj = ci + di, cj + dj
                    if 0 <= ni <= nx and 0 <= nj <= ny:
                        wx, wy = to_world(ni, nj)
                        if _point_clear(wx, wy, all_obs, clearance):
                            d = math.hypot(wx - pt[0], wy - pt[1])
                            if d < best_d:
                                best_d = d
                                best = (ni, nj)
            if best is not None:
                return best
        return None

    sg = nearest_free(s)
    gg = nearest_free(g)
    if sg is None or gg is None:
        return None

    pq: list[tuple[float, float, tuple[int, int]]] = [(0.0, 0.0, sg)]
    gscore = {sg: 0.0}
    parent: dict[tuple[int, int], tuple[int, int]] = {}
    nbrs = (
        (-1, 0, 1.0),
        (1, 0, 1.0),
        (0, -1, 1.0),
        (0, 1, 1.0),
        (-1, -1, math.sqrt(2.0)),
        (-1, 1, math.sqrt(2.0)),
        (1, -1, math.sqrt(2.0)),
        (1, 1, math.sqrt(2.0)),
    )

    found = False
    while pq:
        _, cur_g, cur = heapq.heappop(pq)
        if cur == gg:
            found = True
            break
        if cur_g > gscore.get(cur, 1e9) + 1e-9:
            continue
        ci, cj = cur
        for di, dj, cost in nbrs:
            ni, nj = ci + di, cj + dj
            if not (0 <= ni <= nx and 0 <= nj <= ny):
                continue
            wx, wy = to_world(ni, nj)
            if not _point_clear(wx, wy, all_obs, clearance):
                continue
            ng = cur_g + cost * step
            nxt = (ni, nj)
            if ng < gscore.get(nxt, 1e9):
                gscore[nxt] = ng
                parent[nxt] = cur
                h = math.hypot((gg[0] - ni) * step, (gg[1] - nj) * step)
                heapq.heappush(pq, (ng + h, ng, nxt))

    if not found:
        return None

    raw = [g]
    node = gg
    while node != sg:
        raw.append(to_world(*node))
        node = parent[node]
    raw.append(to_world(*sg))
    raw.append(s)
    raw.reverse()

    # Greedy line-of-sight smoothing
    smooth = [raw[0]]
    idx = 0
    while idx < len(raw) - 1:
        far = idx + 1
        for k in range(len(raw) - 1, idx, -1):
            if _segment_clear(raw[idx], raw[k], all_obs, clearance):
                far = k
                break
        smooth.append(raw[far])
        idx = far
    return smooth


def path_length(path: list[tuple[float, float]] | None) -> float:
    if not path or len(path) < 2:
        return 0.0
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:]))


def point_danger_fraction_over_lap(
    point_xy: tuple[float, float],
    layout: dict,
    samples: int = 180,
) -> float:
    """Fraction of a full Glyphid Praetorian patrol lap during which `point_xy` is spotted."""
    patrol = layout["patrol"]
    occ = vision_occluders(layout)
    cx, cy = patrol["center"]
    rx, ry = float(patrol["rx"]), float(patrol["ry"])
    direction = int(patrol["direction"])
    hits = 0
    for i in range(samples):
        th = 2.0 * math.pi * i / samples
        gx, gy, gyaw = ellipse_point_and_yaw((cx, cy), rx, ry, th, direction)
        danger, _, _ = point_in_glyphid_danger(
            point_xy,
            (gx, gy),
            gyaw,
            occ,
            cone_range_m=GLYPHID_CONE_RANGE,
            cone_half_angle_rad=GLYPHID_CONE_HALF_RAD,
            prox_radius_m=GLYPHID_PROX_RADIUS,
        )
        if danger:
            hits += 1
    return hits / samples


def make_layout(seed: int) -> dict:
    """Generate a deterministic, collision-checked Hoxxes IV cavern layout from `seed`."""
    rng = random.Random(int(seed))

    # Central industrial Minehead platform (slight per-seed offset)
    mx = round(rng.uniform(-0.18, 0.18), 3)
    my = round(rng.uniform(-0.04, 0.16), 3)

    hopper_cx = round(mx - 0.10, 3)
    hopper_cy = round(my - 0.58, 3)
    chute_offsets = (-0.42, -0.21, 0.0, 0.21, 0.42)
    chutes = []
    for idx, off_x in enumerate(chute_offsets):
        cx = round(hopper_cx + off_x, 3)
        cy = hopper_cy
        chutes.append(
            {
                "name": f"chute_{idx}",
                "pos": [cx, cy, 0.15],
                "stand": [cx, round(cy + CHUTE_STAND_OFFSET_Y, 3)],
                "stand_yaw": round(math.pi / 2.0, 4),
            }
        )

    btn_x = round(mx + 0.64, 3)
    btn_y = round(my - 0.56, 3)
    minehead = {
        "center": [mx, my],
        "aabb": [round(mx - 0.72, 3), round(my - 0.74, 3), round(mx + 0.78, 3), round(my + 0.56, 3)],
        "occluder_aabb": [round(mx - 0.64, 3), round(my - 0.40, 3), round(mx + 0.64, 3), round(my + 0.54, 3)],
        "hopper_center": [hopper_cx, hopper_cy],
        "hopper_aabb": [
            round(hopper_cx - 0.53, 3),
            round(hopper_cy - 0.16, 3),
            round(hopper_cx + 0.53, 3),
            round(hopper_cy + 0.16, 3),
        ],
        "chutes": chutes,
        "launch_button": {
            "pos": [btn_x, btn_y, 0.56],
            "stand": [btn_x, round(btn_y + BUTTON_STAND_OFFSET_Y, 3)],
            "stand_yaw": round(math.pi / 2.0, 4),
        },
        "pre_south_cover": [round(mx, 3), round(my - 4.02, 3)],
    }

    # Patrolling Glyphid Praetorian closed ring around the central Minehead
    rx_ring = round(rng.uniform(1.94, 2.04), 3)
    ry_ring = round(rng.uniform(1.86, 1.96), 3)
    # Start on North arc behind Minehead so dormant Glyphid (rule off) never blocks South/alcove routes
    start_theta = round(rng.uniform(math.radians(68.0), math.radians(112.0)), 4)
    direction = 1 if rng.random() < 0.5 else -1
    gx0, gy0, gyaw0 = ellipse_point_and_yaw((mx, my), rx_ring, ry_ring, start_theta, direction)
    patrol = {
        "center": [mx, my],
        "rx": rx_ring,
        "ry": ry_ring,
        "start_theta": start_theta,
        "direction": direction,
        "speed_mps": GLYPHID_SPEED_MPS,
        "lap_length_m": round(ellipse_circumference(rx_ring, ry_ring), 3),
        "start_pos": [round(gx0, 3), round(gy0, 3)],
        "start_yaw": round(gyaw0, 4),
    }

    # Four sculpted basalt cover pillars framing the ring corridor (real LOS occluders)
    pillar_anchors = [
        ("pillar_sw", mx - 2.35, my - 2.40),
        ("pillar_se", mx + 2.35, my - 2.40),
        ("pillar_nw", mx - 2.45, my + 1.92),
        ("pillar_ne", mx + 2.45, my + 1.92),
    ]
    pillars = []
    for pname, ax, ay in pillar_anchors:
        px = round(ax + rng.uniform(-0.12, 0.12), 3)
        py = round(ay + rng.uniform(-0.12, 0.12), 3)
        hx = round(rng.uniform(0.28, 0.32), 3)
        hy = round(rng.uniform(0.28, 0.32), 3)
        h = round(rng.uniform(1.38, 1.62), 3)
        pillars.append({"name": pname, "pos": [px, py], "half": [hx, hy], "height": h})

    # Five glowing blue Aquarq crystals embedded in outer basalt mineral pockets
    mid_side = -1 if rng.random() < 0.5 else 1
    mid_quad = "west" if mid_side < 0 else "east"
    alcove_anchors = [
        ("aquarq_0", "sw", -4.22, -3.38),
        ("aquarq_1", "se", +4.22, -3.38),
        ("aquarq_2", "nw", -4.22, +3.32),
        ("aquarq_3", "ne", +4.22, +3.32),
        ("aquarq_4", mid_quad, mid_side * 4.84, rng.uniform(-0.35, 0.35)),
    ]
    aquarqs = []
    for aq_name, quad, ax, ay in alcove_anchors:
        if quad in ("west", "east"):
            px = round(ax + rng.uniform(-0.10, 0.10), 3)
            py = round(ay + rng.uniform(-0.15, 0.15), 3)
        else:
            px = round(ax + rng.uniform(-0.16, 0.16), 3)
            py = round(ay + rng.uniform(-0.14, 0.14), 3)
        # Robot stands inward from the pocket toward the safe outer corridor
        inward_dx = (mx - px)
        inward_dy = (my - py)
        norm = math.hypot(inward_dx, inward_dy)
        ux, uy = inward_dx / norm, inward_dy / norm
        stand_x = round(px + ux * POCKET_STAND_DIST, 3)
        stand_y = round(py + uy * POCKET_STAND_DIST, 3)
        stand_yaw = round(math.atan2(py - stand_y, px - stand_x), 4)
        pre_x = round(px + ux * 0.88, 3)
        pre_y = round(py + uy * 0.88, 3)
        aquarqs.append(
            {
                "name": aq_name,
                "quadrant": quad,
                "pocket_pos": [px, py],
                "pocket_half": 0.18,
                "crystal_pos": [px, py, 0.028],
                "crystal_yaw": round(stand_yaw, 4),
                "mass": 0.85,
                "stand": [stand_x, stand_y],
                "pre_stand": [pre_x, pre_y],
                "stand_yaw": stand_yaw,
            }
        )

    # Robot start pose in safe South-Central cavern staging cove
    rx0 = round(mx + rng.uniform(-0.34, 0.34), 3)
    ry0 = round(-4.18 + rng.uniform(-0.08, 0.08), 3)
    ryaw0 = round(math.pi / 2.0 + rng.uniform(-0.14, 0.14), 4)

    # Decorative background cavern crystal clusters along far rim (visual-only)
    decor_crystals = []
    for i in range(6):
        side = -1 if i % 2 == 0 else 1
        dx_c = round(side * rng.uniform(4.75, 5.15), 3)
        dy_c = round(rng.uniform(-1.95, 1.95), 3)
        decor_crystals.append({"pos": [dx_c, dy_c], "scale": round(rng.uniform(0.75, 1.25), 2), "yaw": round(rng.uniform(-3.14, 3.14), 2)})

    # Cavern lighting subtle per-seed variation (warm Minehead amber vs cool cavern rock shaft)
    lighting = {
        "key_azimuth_deg": round(rng.uniform(-24.0, 24.0), 1),
        "ambient_tint": round(rng.uniform(0.0, 1.0), 3),
    }

    return {
        "seed": int(seed),
        "arena_half": [ARENA_HALF_X, ARENA_HALF_Y],
        "minehead": minehead,
        "patrol": patrol,
        "pillars": pillars,
        "aquarqs": aquarqs,
        "robot_start": {"pos": [rx0, ry0], "yaw": ryaw0},
        "decor_crystals": decor_crystals,
        "lighting": lighting,
    }


def describe_layout(seed: int) -> dict:
    """Audit geometry, A* reachability, clearances, and 360-deg Glyphid sweep invariants without MuJoCo."""
    layout = make_layout(int(seed))
    problems: list[str] = []
    obs = static_obstacles(layout, include_pockets=True)
    obs_no_pockets = static_obstacles(layout, include_pockets=False)
    mh = layout["minehead"]
    patrol = layout["patrol"]

    rstart = tuple(layout["robot_start"]["pos"])
    if not _point_clear(rstart[0], rstart[1], obs, ROBOT_CLEARANCE_LOADED):
        problems.append("robot_start_collides")

    # 1. Start cove must be 100% safe across a full Glyphid lap (so `nothing` never gets spotted)
    start_danger = point_danger_fraction_over_lap(rstart, layout)
    if start_danger > 0.0:
        problems.append(f"robot_start_exposed_{start_danger:.2f}")

    # 2. South cover staging spot must be 100% safe and reachable
    cover_pt = tuple(mh["pre_south_cover"])
    if not _point_clear(cover_pt[0], cover_pt[1], obs, ROBOT_CLEARANCE_LOADED):
        problems.append("south_cover_collides")
    cover_danger = point_danger_fraction_over_lap(cover_pt, layout)
    if cover_danger > 0.0:
        problems.append(f"south_cover_exposed_{cover_danger:.2f}")

    # 3. Every Aquarq pocket stand must be reachable, within Panda reach, and safe across full Glyphid lap
    total_haul_m = 0.0
    max_alcove_danger = 0.0
    for idx, aq in enumerate(layout["aquarqs"]):
        stand = tuple(aq["stand"])
        pocket = tuple(aq["pocket_pos"])
        reach = math.hypot(pocket[0] - stand[0], pocket[1] - stand[1])
        if reach > PANDA_MAX_REACH_M - 0.10:
            problems.append(f"{aq['name']}_out_of_reach_{reach:.2f}")
        if not _point_clear(stand[0], stand[1], obs_no_pockets, ROBOT_CLEARANCE_FREE):
            problems.append(f"{aq['name']}_stand_collides")
        p_to_aq = shortest_path_2d(rstart, stand, obs, clearance=ROBOT_CLEARANCE_LOADED)
        if p_to_aq is None:
            problems.append(f"{aq['name']}_unreachable_from_start")
        chute_stand = tuple(mh["chutes"][idx]["stand"])
        p_haul = shortest_path_2d(stand, chute_stand, obs, clearance=ROBOT_CLEARANCE_LOADED)
        if p_haul is None:
            problems.append(f"{aq['name']}_haul_unreachable")
        else:
            total_haul_m += path_length(p_haul)
        ad = point_danger_fraction_over_lap(stand, layout)
        max_alcove_danger = max(max_alcove_danger, ad)
        if ad > 0.0:
            problems.append(f"{aq['name']}_stand_exposed_{ad:.2f}")

    # 4. Every Minehead deposit chute stand & launch button stand must be reachable AND swept by Glyphid
    min_chute_danger = 1.0
    for ch in mh["chutes"]:
        cstand = tuple(ch["stand"])
        reach = math.hypot(ch["pos"][0] - cstand[0], ch["pos"][1] - cstand[1])
        if reach > PANDA_MAX_REACH_M - 0.10:
            problems.append(f"{ch['name']}_out_of_reach_{reach:.2f}")
        if not _point_clear(cstand[0], cstand[1], obs, ROBOT_CLEARANCE_LOADED):
            problems.append(f"{ch['name']}_stand_collides")
        cd = point_danger_fraction_over_lap(cstand, layout)
        min_chute_danger = min(min_chute_danger, cd)
        if cd < 0.16:
            problems.append(f"{ch['name']}_too_safe_{cd:.2f}")

    bstand = tuple(mh["launch_button"]["stand"])
    if not _point_clear(bstand[0], bstand[1], obs, ROBOT_CLEARANCE_FREE):
        problems.append("launch_button_stand_collides")
    if shortest_path_2d(rstart, bstand, obs, clearance=ROBOT_CLEARANCE_FREE) is None:
        problems.append("launch_button_unreachable")

    # 5. Patrol ring must clear Minehead and all basalt pillars by at least 0.42 m (Glyphid body clearance)
    min_ring_clearance = 9.9
    cx, cy = patrol["center"]
    rx, ry = float(patrol["rx"]), float(patrol["ry"])
    for i in range(72):
        th = 2.0 * math.pi * i / 72
        gx, gy, _ = ellipse_point_and_yaw((cx, cy), rx, ry, th, int(patrol["direction"]))
        for xmin, ymin, xmax, ymax in obs_no_pockets:
            dx = max(xmin - gx, 0.0, gx - xmax)
            dy = max(ymin - gy, 0.0, gy - ymax)
            min_ring_clearance = min(min_ring_clearance, math.hypot(dx, dy))
    if min_ring_clearance < 0.40:
        problems.append(f"patrol_ring_snags_obstacle_{min_ring_clearance:.2f}")

    # 6. Dormant Glyphid at start_pos must not block any direct haul path (rule-off check)
    gx0, gy0 = patrol["start_pos"]
    dormant_box = (gx0 - 0.36, gy0 - 0.36, gx0 + 0.36, gy0 + 0.36)
    for idx, aq in enumerate(layout["aquarqs"]):
        p_off = shortest_path_2d(
            tuple(aq["stand"]),
            tuple(mh["chutes"][idx]["stand"]),
            obs,
            clearance=ROBOT_CLEARANCE_LOADED,
            extra_obstacles=[dormant_box],
        )
        if p_off is None:
            problems.append(f"dormant_glyphid_blocks_{aq['name']}")

    return {
        "total_haul_m": round(total_haul_m, 2),
        "patrol_lap_m": round(float(patrol["lap_length_m"]), 2),
        "patrol_lap_s": round(float(patrol["lap_length_m"]) / float(patrol["speed_mps"]), 2),
        "min_chute_danger_pct": round(100.0 * min_chute_danger, 1),
        "min_ring_clearance_m": round(min_ring_clearance, 2),
        "problems": problems,
        "layout": {
            "minehead": mh["center"],
            "patrol": [patrol["rx"], patrol["ry"], patrol["start_theta"], patrol["direction"]],
            "robot_start": layout["robot_start"]["pos"],
            "aquarqs": [aq["pocket_pos"] for aq in layout["aquarqs"]],
            "pillars": [p["pos"] for p in layout["pillars"]],
        },
    }
