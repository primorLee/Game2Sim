"""Deterministic procedural Half-Life 2 Route Kanal layout generator & invariant audit.

Pure Python 3.9+ standard library only (no simulator imports), so `scan_layouts.py`
and pure-Python CI unit tests run without installing MuJoCo.
"""

from __future__ import annotations

import heapq
import math
import random

# Route Kanal Concrete Storm-Drain Lock Interior Dimensions (meters)
CHAMBER_HALF_X = 5.00
CHAMBER_HALF_Y = 3.20
WALL_THICKNESS = 0.16
WALL_HEIGHT = 2.40

# Real Hinged Counterweight Basket Seesaw Constants
SEESAW_FULCRUM_Z = 0.30
SEESAW_UP_ANGLE = -0.32  # rad (-18.3 deg: West iron counterweight down, East battery tray elevated UP)
SEESAW_DOWN_ANGLE = 0.00  # rad (level horizontal when tipped by 3 cinderblocks)
SEESAW_CRADLE_X = 0.88  # local +X of 3-bay cinderblock cradle
SEESAW_BAY_YS = (-0.21, 0.00, 0.21)  # local Y centers of 3 cinderblock bays (identical torque arm!)
SEESAW_TRAY_X = 1.20  # local +X of Combine battery dispenser tray
SEESAW_BAT_YS = (-0.11, 0.11)  # local Y centers of 2 Combine battery cups
SEESAW_DECK_TOP_LOCAL_Z = 0.020  # local top surface of cradle/tray floor

# Graspable Rigid Body Constants
BLOCK_HALF_X = 0.078
BLOCK_HALF_Y = 0.065
BLOCK_HEIGHT = 0.130
BLOCK_HANDLE_Z = 0.164  # top 34 mm rubberized rebar grip bar over CoM

BAT_HALF_XY = 0.044
BAT_HEIGHT = 0.150
BAT_HANDLE_Z = 0.180  # top 34 mm grip bar over CoM

CRATE_HALF_XY = 0.095
CRATE_HEIGHT = 0.180
CRATE_HANDLE_Z = 0.214  # top 34 mm Lambda carry handle over CoM

# Combine Forcefield Sockets, Barriers, Manhack, Sluice Lever, Bulkhead Gate & Extraction Dock
SOCKET_OUTER_HALF = 0.115
SOCKET_FLOOR_Z = 0.190
SOCKET_RIM_Z = 0.250

BARRIER_HALF_OPENING_Y = 0.86
BARRIER_STROKE_Y = 0.90

MANHACK_RADIUS = 0.21
MANHACK_DOCK_OFFSET_Y = 1.62  # retracted side-alcove offset during green safe window

LEVER_CONSOLE_HALF = 0.13
LEVER_BASE_Z = 0.40
LEVER_LEN = 0.23

BULKHEAD_HALF_OPENING_Y = 0.86
BULKHEAD_STROKE_Y = 0.90

DOCK_HALF_XY = 0.25
DOCK_TOP_Z = 0.060

ROBOT_HALF_XY = 0.24
ROBOT_CLEARANCE_FREE = 0.34
ROBOT_CLEARANCE_LOADED = 0.35


def _round_list(vals, ndigits: int = 3) -> list[float]:
    return [round(float(v), ndigits) for v in vals]


def seesaw_local_to_world(
    fulcrum_xy: tuple[float, float],
    angle_rad: float,
    local_xyz: tuple[float, float, float],
) -> tuple[float, float, float]:
    """Transform point `(lx, ly, lz)` in seesaw body frame (hinge axis +Y) to world coordinates."""
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    lx, ly, lz = local_xyz
    wx = fulcrum_xy[0] + c * lx + s * lz
    wy = fulcrum_xy[1] + ly
    wz = SEESAW_FULCRUM_Z - s * lx + c * lz
    return (wx, wy, wz)


def manhack_target_y(layout: dict, active_seconds: float, patrol_active: bool = True) -> float:
    """Deterministic Y coordinate (world meters) of the patrolling Combine Manhack drone.

    - Before the Combine Energy Barrier deactivates (`patrol_active=False`), the Manhack hovers
      stationary on centerline guard at `y_center` so idle resets have zero drift.
    - Once the Combine Energy Barrier retracts (`patrol_active=True`), it actively guards the
      walkway centerline during `init_guard_s` (`[4.8, 5.8] s`, sweeping `+-0.14 m` across `y_center`
      so blind crossings are reliably intercepted), then periodically retracts cleanly to its side
      recharge alcove (`y_center + dock_dir * 1.62 m`) for `open_s = 2.65 s` every `period_s`.
    """
    mh = layout["manhack"]
    yc = float(mh["y_center"])
    dock_dir = float(mh["dock_dir"])
    dock_y = yc + dock_dir * MANHACK_DOCK_OFFSET_Y
    if not patrol_active:
        return yc

    t = max(0.0, float(active_seconds))
    init_guard = float(mh["init_guard_s"])
    period = float(mh["period_s"])
    open_s = float(mh["open_s"])
    ramp_s = float(mh["ramp_s"])

    if t < init_guard:
        return yc + 0.14 * math.sin(5.2 * t)

    phase_t = (t - init_guard) % period
    if phase_t < ramp_s:
        u = phase_t / max(ramp_s, 1e-6)
        s = 0.5 - 0.5 * math.cos(math.pi * u)
        return yc + s * (dock_y - yc)
    if phase_t < ramp_s + open_s:
        return dock_y
    if phase_t < 2.0 * ramp_s + open_s:
        u = (phase_t - ramp_s - open_s) / max(ramp_s, 1e-6)
        s = 0.5 + 0.5 * math.cos(math.pi * u)
        return yc + s * (dock_y - yc)
    guard_t = phase_t - (2.0 * ramp_s + open_s)
    return yc + 0.14 * math.sin(5.2 * guard_t)


def manhack_open_time_remaining(layout: dict, active_seconds: float, patrol_active: bool = True) -> float:
    """Remaining seconds in the current clear Manhack transit window (0.0 when guarding/sweeping)."""
    if not patrol_active:
        return 0.0
    t = max(0.0, float(active_seconds))
    mh = layout["manhack"]
    init_guard = float(mh["init_guard_s"])
    period = float(mh["period_s"])
    open_s = float(mh["open_s"])
    ramp_s = float(mh["ramp_s"])
    if t < init_guard:
        return 0.0
    phase_t = (t - init_guard) % period
    if phase_t < 0.72 * ramp_s:
        return 0.0
    safe_end = ramp_s + open_s + 0.20 * ramp_s
    if phase_t >= safe_end:
        return 0.0
    return safe_end - phase_t


def make_layout(seed: int) -> dict:
    """Generate a deterministic, collision-free Half-Life 2 Route Kanal layout for `seed`."""
    rng = random.Random(int(seed) * 104729 + 54321)
    y_sign = 1 if rng.random() < 0.5 else -1

    # 1. Combine Energy Barrier Partition Wall (separates West Yard from Manhack Corridor & Sluice)
    x_barrier = round(-0.28 + rng.uniform(-0.10, 0.10), 3)
    y_barrier = round(rng.uniform(-0.14, 0.14), 3)

    # 2. Patrolling Combine Manhack Corridor (1.46 m East of Combine Energy Barrier)
    x_manhack = round(x_barrier + 1.46, 3)
    west_stage = [round(x_manhack - 0.88, 3), y_barrier]
    east_stage = [round(x_manhack + 0.86, 3), y_barrier]
    barrier_bump_pose = [round(x_barrier - 0.42, 3), y_barrier]

    manhack_spec = {
        "x": x_manhack,
        "y_center": y_barrier,
        "dock_dir": float(y_sign),  # retracts cleanly toward y_sign alcove (away from Sluice Lever)
        "period_s": round(rng.uniform(6.4, 7.1), 3),
        "init_guard_s": round(rng.uniform(4.8, 5.8), 3),
        "open_s": 2.65,
        "ramp_s": 0.45,
        "west_stage": west_stage,
        "east_stage": east_stage,
        "barrier_bump_pose": barrier_bump_pose,
    }

    # 3. Heavy Rusted Canal Bulkhead Gate & East Extraction Dock
    x_bulkhead = round(x_manhack + 1.84, 3)
    y_bulkhead = round(y_sign * (0.26 + rng.uniform(-0.12, 0.12)), 3)

    x_dock = round(4.32 + rng.uniform(-0.10, 0.10), 3)
    y_dock = y_bulkhead
    dock_stand = [round(x_dock - 0.58, 3), y_dock]
    dock_stand_yaw = 0.0

    # 4. Hinged Canal Sluice Valve Lever (East Sluice Bay, opposite Y from Manhack dock)
    x_lever = round(x_bulkhead - 0.48, 3)
    y_lever = round(-y_sign * (1.58 + rng.uniform(-0.14, 0.14)), 3)
    lever_stand = [x_lever, round(y_lever + y_sign * 0.56, 3)]
    lever_stand_yaw = round(-math.pi / 2.0 if y_sign > 0 else math.pi / 2.0, 4)

    # 5. Real Hinged Counterweight Basket Seesaw (West Yard, y_sign side, aligned along X)
    sx = round(-3.32 + rng.uniform(-0.10, 0.10), 3)
    sy = round(y_sign * (1.60 + rng.uniform(-0.12, 0.12)), 3)
    # 3 Cinderblock Cradle Bays (all at x_local = +0.88 -> identical torque lever arm!)
    bay_specs = []
    for idx, by_loc in enumerate(SEESAW_BAY_YS):
        bay_wx = round(sx + SEESAW_CRADLE_X, 3)
        bay_wy = round(sy + by_loc, 3)
        if by_loc < 0:
            stand = [bay_wx, round(sy - 0.72, 3)]
            syaw = round(math.pi / 2.0, 4)
        elif by_loc > 0:
            stand = [bay_wx, round(sy + 0.72, 3)]
            syaw = round(-math.pi / 2.0, 4)
        else:
            # Middle bay reached cleanly from inner canal side (-y_sign)
            stand = [bay_wx, round(sy - y_sign * 0.69, 3)]
            syaw = round(math.pi / 2.0 if y_sign > 0 else -math.pi / 2.0, 4)
        bay_specs.append(
            {
                "index": idx,
                "local_pos": [SEESAW_CRADLE_X, by_loc, SEESAW_DECK_TOP_LOCAL_Z],
                "world_xy": [bay_wx, bay_wy],
                "stand": stand,
                "stand_yaw": syaw,
            }
        )

    # Combine Battery Dispenser Tray at East tip of seesaw (x_local = +1.20)
    tray_stand_x = round(sx + SEESAW_TRAY_X + 0.56, 3)
    batteries = []
    for b_idx, bat_y_loc in enumerate(SEESAW_BAT_YS, start=1):
        # Analytical initial world pose seated inside the tilted UP tray cup at q = SEESAW_UP_ANGLE
        bx0, by0, bz0 = seesaw_local_to_world(
            (sx, sy),
            SEESAW_UP_ANGLE,
            (SEESAW_TRAY_X, bat_y_loc, SEESAW_DECK_TOP_LOCAL_Z + 0.002),
        )
        batteries.append(
            {
                "name": f"battery_{b_idx}",
                "kind": "battery",
                "mass": 0.35,
                "local_pos": [SEESAW_TRAY_X, bat_y_loc, SEESAW_DECK_TOP_LOCAL_Z],
                "pos": [round(bx0, 4), round(by0, 4), round(bz0, 4)],
                "pitch": SEESAW_UP_ANGLE,
                "stand": [tray_stand_x, round(sy + bat_y_loc, 3)],
                "stand_yaw": round(math.pi, 4),
            }
        )

    # 6. Two Physical Recessed Combine Forcefield Sockets (West of Combine Energy Barrier)
    x_sock = round(x_barrier - 0.42, 3)
    y_s1 = round(y_barrier + y_sign * 1.28, 3)
    y_s2 = round(y_barrier + y_sign * 1.88, 3)
    sockets = {
        "socket_1": {
            "pos": [x_sock, y_s1],
            "stand": [round(x_sock - 0.56, 3), y_s1],
            "stand_yaw": 0.0,
        },
        "socket_2": {
            "pos": [x_sock, y_s2],
            "stand": [round(x_sock - 0.56, 3), y_s2],
            "stand_yaw": 0.0,
        },
    }

    # 7. Three Concrete Cinderblocks (1.85 kg each) on the -y_sign side of West Yard
    block_xs = [
        round(-3.92 + rng.uniform(-0.10, 0.10), 3),
        round(-3.22 + rng.uniform(-0.10, 0.10), 3),
        round(-2.52 + rng.uniform(-0.10, 0.10), 3),
    ]
    blocks = []
    for idx, bx in enumerate(block_xs, start=1):
        by = round(-y_sign * (2.06 + rng.uniform(-0.12, 0.12)), 3)
        byaw = round(rng.uniform(-0.14, 0.14), 4)
        b_stand = [bx, round(by + y_sign * 0.54, 3)]
        b_stand_yaw = round(-math.pi / 2.0 if y_sign > 0 else math.pi / 2.0, 4)
        blocks.append(
            {
                "name": f"block_{idx}",
                "kind": "cinderblock",
                "mass": 1.85,
                "pos": [bx, by, 0.002],
                "yaw": byaw,
                "stand": b_stand,
                "stand_yaw": b_stand_yaw,
            }
        )

    # 8. Lambda HEV Supply Crate (1.50 kg) in West-Central Yard
    cx = round(-1.42 + rng.uniform(-0.10, 0.10), 3)
    cy = round(-y_sign * (1.84 + rng.uniform(-0.14, 0.14)), 3)
    cyaw = round(rng.uniform(-0.14, 0.14), 4)
    crate = {
        "name": "supply_crate",
        "kind": "supply_crate",
        "mass": 1.50,
        "pos": [cx, cy, 0.002],
        "yaw": cyaw,
        "stand": [cx, round(cy + y_sign * 0.56, 3)],
        "stand_yaw": round(-math.pi / 2.0 if y_sign > 0 else math.pi / 2.0, 4),
    }

    # 9. Robot Start Pose (West Yard clear apron)
    rob_x = round(-4.22 + rng.uniform(-0.10, 0.10), 3)
    rob_y = round(-y_sign * (0.42 + rng.uniform(-0.14, 0.14)), 3)
    rob_yaw = round(rng.uniform(-0.20, 0.20), 4)

    light_az = round(rng.uniform(-0.35, 0.35), 3)

    return {
        "seed": int(seed),
        "y_sign": int(y_sign),
        "chamber_half": [CHAMBER_HALF_X, CHAMBER_HALF_Y],
        "robot_start": {"pos": [rob_x, rob_y], "yaw": rob_yaw},
        "seesaw": {
            "fulcrum": [sx, sy, SEESAW_FULCRUM_Z],
            "bays": bay_specs,
            "tray_x": round(sx + SEESAW_TRAY_X, 3),
            "tray_y": sy,
        },
        "blocks": blocks,
        "batteries": batteries,
        "supply_crate": crate,
        "sockets": sockets,
        "barrier": {
            "x": x_barrier,
            "y": y_barrier,
            "half_opening_y": BARRIER_HALF_OPENING_Y,
            "stroke_y": BARRIER_STROKE_Y,
        },
        "manhack": manhack_spec,
        "sluice_lever": {
            "pos": [x_lever, y_lever],
            "stand": lever_stand,
            "stand_yaw": lever_stand_yaw,
        },
        "bulkhead": {
            "x": x_bulkhead,
            "y": y_bulkhead,
            "half_opening_y": BULKHEAD_HALF_OPENING_Y,
            "stroke_y": BULKHEAD_STROKE_Y,
        },
        "extraction_dock": {
            "pos": [x_dock, y_dock],
            "stand": dock_stand,
            "stand_yaw": dock_stand_yaw,
        },
        "light_azimuth": light_az,
    }


def static_obstacles(
    layout: dict,
    include_closed_barrier: bool = False,
    include_closed_bulkhead: bool = False,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """2D AABB obstacle list `((xmin, ymin), (xmax, ymax))` for A* mobile navigation."""
    obs: list[tuple[tuple[float, float], tuple[float, float]]] = []

    # 1. Counterweight Seesaw footprint (fulcrum piers + beam + cradle + tray)
    sx, sy, _ = layout["seesaw"]["fulcrum"]
    obs.append(((sx - 0.96, sy - 0.44), (sx + 0.24, sy + 0.44)))
    obs.append(((sx + 0.24, sy - 0.32), (sx + 1.30, sy + 0.32)))

    # 2. Twin Combine Forcefield Socket Pedestals
    for sdata in layout["sockets"].values():
        ox, oy = sdata["pos"]
        r = SOCKET_OUTER_HALF + 0.02
        obs.append(((ox - r, oy - r), (ox + r, oy + r)))

    # 3. Combine Checkpoint Partition Wall & Energy Barrier
    bx = float(layout["barrier"]["x"])
    by = float(layout["barrier"]["y"])
    bhy = float(layout["barrier"]["half_opening_y"])
    obs.append(((bx - 0.12, by + bhy), (bx + 0.12, CHAMBER_HALF_Y)))
    obs.append(((bx - 0.12, -CHAMBER_HALF_Y), (bx + 0.12, by - bhy)))
    if include_closed_barrier:
        obs.append(((bx - 0.10, by - bhy), (bx + 0.10, by + bhy)))

    # 4. Hinged Canal Sluice Valve Console
    lx, ly = layout["sluice_lever"]["pos"]
    obs.append(((lx - LEVER_CONSOLE_HALF, ly - LEVER_CONSOLE_HALF), (lx + LEVER_CONSOLE_HALF, ly + LEVER_CONSOLE_HALF)))

    # 5. Rusted Canal Bulkhead Partition Wall & Floodgate
    kx = float(layout["bulkhead"]["x"])
    ky = float(layout["bulkhead"]["y"])
    khy = float(layout["bulkhead"]["half_opening_y"])
    obs.append(((kx - 0.12, ky + khy), (kx + 0.12, CHAMBER_HALF_Y)))
    obs.append(((kx - 0.12, -CHAMBER_HALF_Y), (kx + 0.12, ky - khy)))
    if include_closed_bulkhead:
        obs.append(((kx - 0.10, ky - khy), (kx + 0.10, ky + khy)))

    # 6. East Extraction Dock Pad
    dx, dy = layout["extraction_dock"]["pos"]
    obs.append(((dx - DOCK_HALF_XY, dy - DOCK_HALF_XY), (dx + DOCK_HALF_XY, dy + DOCK_HALF_XY)))

    return obs


def _point_clear(
    xy: tuple[float, float],
    obstacles: list[tuple[tuple[float, float], tuple[float, float]]],
    clearance: float,
) -> bool:
    x, y = xy
    if (
        x < -CHAMBER_HALF_X + clearance
        or x > CHAMBER_HALF_X - clearance
        or y < -CHAMBER_HALF_Y + clearance
        or y > CHAMBER_HALF_Y - clearance
    ):
        return False
    for (x0, y0), (x1, y1) in obstacles:
        if x0 - clearance <= x <= x1 + clearance and y0 - clearance <= y <= y1 + clearance:
            return False
    return True


def _segment_clear(
    a: tuple[float, float],
    b: tuple[float, float],
    obstacles: list[tuple[tuple[float, float], tuple[float, float]]],
    clearance: float,
) -> bool:
    dist = math.hypot(b[0] - a[0], b[1] - a[1])
    steps = max(2, int(math.ceil(dist / 0.08)))
    for k in range(steps + 1):
        u = k / steps
        px = a[0] + u * (b[0] - a[0])
        py = a[1] + u * (b[1] - a[1])
        if not _point_clear((px, py), obstacles, clearance):
            return False
    return True


def shortest_path_2d(
    start: tuple[float, float],
    goal: tuple[float, float],
    obstacles: list[tuple[tuple[float, float], tuple[float, float]]],
    clearance: float = ROBOT_CLEARANCE_FREE,
    step: float = 0.22,
) -> list[tuple[float, float]] | None:
    """8-connected A* shortest path across Route Kanal with line-of-sight smoothing."""
    s = (float(start[0]), float(start[1]))
    g = (float(goal[0]), float(goal[1]))
    if _segment_clear(s, g, obstacles, clearance):
        return [s, g]

    nx = int(round((2.0 * CHAMBER_HALF_X) / step)) + 1
    ny = int(round((2.0 * CHAMBER_HALF_Y) / step)) + 1

    def to_cell(pt: tuple[float, float]) -> tuple[int, int]:
        ix = max(0, min(nx - 1, int(round((pt[0] + CHAMBER_HALF_X) / step))))
        iy = max(0, min(ny - 1, int(round((pt[1] + CHAMBER_HALF_Y) / step))))
        return (ix, iy)

    def to_xy(cell: tuple[int, int]) -> tuple[float, float]:
        return (-CHAMBER_HALF_X + cell[0] * step, -CHAMBER_HALF_Y + cell[1] * step)

    def nearest_free(pt: tuple[float, float]) -> tuple[int, int] | None:
        c0 = to_cell(pt)
        if _point_clear(to_xy(c0), obstacles, clearance):
            return c0
        best = None
        best_d = 1e9
        for dx in range(-4, 5):
            for dy in range(-4, 5):
                cx, cy = c0[0] + dx, c0[1] + dy
                if 0 <= cx < nx and 0 <= cy < ny:
                    xy = to_xy((cx, cy))
                    if _point_clear(xy, obstacles, clearance):
                        d = math.hypot(xy[0] - pt[0], xy[1] - pt[1])
                        if d < best_d:
                            best_d = d
                            best = (cx, cy)
        return best

    sc = nearest_free(s)
    gc = nearest_free(g)
    if sc is None or gc is None:
        return None

    open_heap: list[tuple[float, float, tuple[int, int]]] = [(0.0, 0.0, sc)]
    came: dict[tuple[int, int], tuple[int, int]] = {}
    gscore: dict[tuple[int, int], float] = {sc: 0.0}
    neighbors = [
        (1, 0, step),
        (-1, 0, step),
        (0, 1, step),
        (0, -1, step),
        (1, 1, step * 1.41421356),
        (1, -1, step * 1.41421356),
        (-1, 1, step * 1.41421356),
        (-1, -1, step * 1.41421356),
    ]
    gxy = to_xy(gc)

    while open_heap:
        _, cur_g, cur = heapq.heappop(open_heap)
        if cur == gc:
            raw = [g]
            node = gc
            while node != sc:
                raw.append(to_xy(node))
                node = came[node]
            raw.append(s)
            raw.reverse()
            smooth = [raw[0]]
            idx = 0
            while idx < len(raw) - 1:
                nxt = len(raw) - 1
                while nxt > idx + 1 and not _segment_clear(raw[idx], raw[nxt], obstacles, clearance):
                    nxt -= 1
                smooth.append(raw[nxt])
                idx = nxt
            return smooth
        if cur_g > gscore.get(cur, 1e9) + 1e-9:
            continue
        for dx, dy, cost in neighbors:
            nc = (cur[0] + dx, cur[1] + dy)
            if not (0 <= nc[0] < nx and 0 <= nc[1] < ny):
                continue
            xy = to_xy(nc)
            if not _point_clear(xy, obstacles, clearance):
                continue
            cand = cur_g + cost
            if cand + 1e-9 < gscore.get(nc, 1e9):
                gscore[nc] = cand
                came[nc] = cur
                h = math.hypot(xy[0] - gxy[0], xy[1] - gxy[1])
                heapq.heappush(open_heap, (cand + h, cand, nc))
    return None


def _path_len(path: list[tuple[float, float]] | None) -> float:
    if not path:
        return 0.0
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:]))


def describe_layout(seed: int) -> dict:
    """Audit all geometric, reach, and navigation invariants for `seed` without physics."""
    layout = make_layout(int(seed))
    problems: list[str] = []

    obs_open = static_obstacles(layout, include_closed_barrier=False, include_closed_bulkhead=False)
    obs_barrier_closed = static_obstacles(layout, include_closed_barrier=True, include_closed_bulkhead=True)
    obs_bulkhead_closed = static_obstacles(layout, include_closed_barrier=False, include_closed_bulkhead=True)

    stations = {
        "robot_start": tuple(layout["robot_start"]["pos"]),
        "bay_0_stand": tuple(layout["seesaw"]["bays"][0]["stand"]),
        "bay_1_stand": tuple(layout["seesaw"]["bays"][1]["stand"]),
        "bay_2_stand": tuple(layout["seesaw"]["bays"][2]["stand"]),
        "bat_1_stand": tuple(layout["batteries"][0]["stand"]),
        "bat_2_stand": tuple(layout["batteries"][1]["stand"]),
        "socket_1_stand": tuple(layout["sockets"]["socket_1"]["stand"]),
        "socket_2_stand": tuple(layout["sockets"]["socket_2"]["stand"]),
        "crate_stand": tuple(layout["supply_crate"]["stand"]),
        "west_stage": tuple(layout["manhack"]["west_stage"]),
        "east_stage": tuple(layout["manhack"]["east_stage"]),
        "lever_stand": tuple(layout["sluice_lever"]["stand"]),
        "dock_stand": tuple(layout["extraction_dock"]["stand"]),
    }
    for idx, blk in enumerate(layout["blocks"], start=1):
        stations[f"block_{idx}_stand"] = tuple(blk["stand"])

    for name, pt in stations.items():
        if not _point_clear(pt, obs_open, 0.27):
            problems.append(f"{name} collides with wall or static obstacle")

    # Check minimum separation among cinderblocks and supply crate
    pts = [(b["name"], (b["pos"][0], b["pos"][1])) for b in layout["blocks"]] + [
        ("supply_crate", (layout["supply_crate"]["pos"][0], layout["supply_crate"]["pos"][1]))
    ]
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            d = math.hypot(pts[i][1][0] - pts[j][1][0], pts[i][1][1] - pts[j][1][1])
            if d < 0.48:
                problems.append(f"{pts[i][0]} and {pts[j][0]} too close ({d:.2f} m)")

    # Verify closed Combine Energy Barrier physically blocks West -> Sluice Lever
    if shortest_path_2d(stations["crate_stand"], stations["lever_stand"], obs_barrier_closed, clearance=0.35) is not None:
        problems.append("closed Combine Energy Barrier fails to block Sluice Bay")

    # Verify closed Rusted Bulkhead Gate physically blocks Sluice Bay -> Extraction Dock
    if shortest_path_2d(stations["lever_stand"], stations["dock_stand"], obs_bulkhead_closed, clearance=0.35) is not None:
        problems.append("closed Rusted Bulkhead Gate fails to block Extraction Dock")

    # Verify A* paths for every leg of the winning route
    legs = [
        ("start->block_1", stations["robot_start"], stations["block_1_stand"], obs_barrier_closed, ROBOT_CLEARANCE_FREE),
        ("block_1->bay_0", stations["block_1_stand"], stations["bay_0_stand"], obs_barrier_closed, ROBOT_CLEARANCE_LOADED),
        ("bay_0->block_2", stations["bay_0_stand"], stations["block_2_stand"], obs_barrier_closed, ROBOT_CLEARANCE_FREE),
        ("block_2->bay_1", stations["block_2_stand"], stations["bay_1_stand"], obs_barrier_closed, ROBOT_CLEARANCE_LOADED),
        ("bay_1->block_3", stations["bay_1_stand"], stations["block_3_stand"], obs_barrier_closed, ROBOT_CLEARANCE_FREE),
        ("block_3->bay_2", stations["block_3_stand"], stations["bay_2_stand"], obs_barrier_closed, ROBOT_CLEARANCE_LOADED),
        ("bay_2->bat_1", stations["bay_2_stand"], stations["bat_1_stand"], obs_barrier_closed, ROBOT_CLEARANCE_FREE),
        ("bat_1->sock_1", stations["bat_1_stand"], stations["socket_1_stand"], obs_barrier_closed, ROBOT_CLEARANCE_LOADED),
        ("sock_1->bat_2", stations["socket_1_stand"], stations["bat_2_stand"], obs_barrier_closed, ROBOT_CLEARANCE_FREE),
        ("bat_2->sock_2", stations["bat_2_stand"], stations["socket_2_stand"], obs_barrier_closed, ROBOT_CLEARANCE_LOADED),
        ("sock_2->west_stage", stations["socket_2_stand"], stations["west_stage"], obs_bulkhead_closed, ROBOT_CLEARANCE_FREE),
        ("west_stage->east_stage", stations["west_stage"], stations["east_stage"], obs_bulkhead_closed, ROBOT_CLEARANCE_FREE),
        ("east_stage->lever", stations["east_stage"], stations["lever_stand"], obs_bulkhead_closed, ROBOT_CLEARANCE_FREE),
        ("lever->east_stage", stations["lever_stand"], stations["east_stage"], obs_open, ROBOT_CLEARANCE_FREE),
        ("east_stage->west_stage", stations["east_stage"], stations["west_stage"], obs_open, ROBOT_CLEARANCE_FREE),
        ("west_stage->crate", stations["west_stage"], stations["crate_stand"], obs_open, ROBOT_CLEARANCE_FREE),
        ("crate->west_stage", stations["crate_stand"], stations["west_stage"], obs_open, ROBOT_CLEARANCE_LOADED),
        ("west_stage->dock", stations["west_stage"], stations["dock_stand"], obs_open, ROBOT_CLEARANCE_LOADED),
    ]
    total_m = 0.0
    for leg_name, p0, p1, obs, clr in legs:
        path = shortest_path_2d(p0, p1, obs, clearance=clr)
        if path is None:
            problems.append(f"no path for {leg_name}")
        else:
            total_m += _path_len(path)

    # Check Panda horizontal reach from every stand pose to target center
    reaches = [
        ("block_1", stations["block_1_stand"], tuple(layout["blocks"][0]["pos"][:2]), (0.46, 0.64)),
        ("block_2", stations["block_2_stand"], tuple(layout["blocks"][1]["pos"][:2]), (0.46, 0.64)),
        ("block_3", stations["block_3_stand"], tuple(layout["blocks"][2]["pos"][:2]), (0.46, 0.64)),
        ("bay_0", stations["bay_0_stand"], tuple(layout["seesaw"]["bays"][0]["world_xy"]), (0.44, 0.68)),
        ("bay_1", stations["bay_1_stand"], tuple(layout["seesaw"]["bays"][1]["world_xy"]), (0.44, 0.70)),
        ("bay_2", stations["bay_2_stand"], tuple(layout["seesaw"]["bays"][2]["world_xy"]), (0.44, 0.68)),
        ("bat_1", stations["bat_1_stand"], (layout["seesaw"]["tray_x"], layout["seesaw"]["tray_y"] + SEESAW_BAT_YS[0]), (0.48, 0.64)),
        ("bat_2", stations["bat_2_stand"], (layout["seesaw"]["tray_x"], layout["seesaw"]["tray_y"] + SEESAW_BAT_YS[1]), (0.48, 0.64)),
        ("socket_1", stations["socket_1_stand"], tuple(layout["sockets"]["socket_1"]["pos"]), (0.48, 0.64)),
        ("socket_2", stations["socket_2_stand"], tuple(layout["sockets"]["socket_2"]["pos"]), (0.48, 0.64)),
        ("crate", stations["crate_stand"], tuple(layout["supply_crate"]["pos"][:2]), (0.48, 0.64)),
        ("lever", stations["lever_stand"], tuple(layout["sluice_lever"]["pos"]), (0.48, 0.64)),
        ("dock", stations["dock_stand"], tuple(layout["extraction_dock"]["pos"]), (0.48, 0.64)),
    ]
    for label, p_stand, p_tgt, (lo, hi) in reaches:
        d = math.hypot(p_stand[0] - p_tgt[0], p_stand[1] - p_tgt[1])
        if not (lo <= d <= hi):
            problems.append(f"{label} stand reach {d:.2f} m out of [{lo}, {hi}]")

    return {
        "y_sign": int(layout["y_sign"]),
        "barrier_x_m": round(float(layout["barrier"]["x"]), 3),
        "manhack_period_s": round(float(layout["manhack"]["period_s"]), 3),
        "win_route_m": round(total_m, 2),
        "seesaw_to_sockets_m": round(
            math.hypot(
                layout["seesaw"]["tray_x"] - layout["sockets"]["socket_1"]["pos"][0],
                layout["seesaw"]["tray_y"] - layout["sockets"]["socket_1"]["pos"][1],
            ),
            2,
        ),
        "problems": problems,
        "layout": {
            "y_sign": layout["y_sign"],
            "seesaw": _round_list(layout["seesaw"]["fulcrum"]),
            "barrier": [layout["barrier"]["x"], layout["barrier"]["y"]],
            "manhack": [layout["manhack"]["x"], layout["manhack"]["period_s"], layout["manhack"]["init_guard_s"]],
            "bulkhead": [layout["bulkhead"]["x"], layout["bulkhead"]["y"]],
            "lever": layout["sluice_lever"]["pos"],
            "dock": layout["extraction_dock"]["pos"],
            "blocks": [_round_list(b["pos"]) for b in layout["blocks"]],
            "crate": _round_list(layout["supply_crate"]["pos"]),
            "robot_start": layout["robot_start"],
        },
    }
