"""Deterministic procedural Ash Twin Project layout generator & geometric invariant audit.

Pure Python 3.9+ standard library only (no simulator imports), so `scan_layouts.py`
and pure-Python CI unit tests run without installing MuJoCo.
"""

from __future__ import annotations

import heapq
import math
import random

# Chamber interior dimensions (meters)
CHAMBER_HALF_X = 4.65
CHAMBER_HALF_Y = 3.10
WALL_THICKNESS = 0.16
WALL_HEIGHT = 2.45

# Mechanism geometry constants
SOCKET_PAD_RADIUS = 0.19
SOCKET_BASE_RADIUS = 0.27
STONE_HALF_XY = 0.095
STONE_HEIGHT = 0.210
STONE_HANDLE_Z = 0.248  # center of top 34 mm grip crown directly over CoM

LEVER_CONSOLE_HALF = 0.13
LEVER_BASE_Z = 0.40
LEVER_LEN = 0.23

CHAMBER_PEDESTAL_HALF = 0.20
CHAMBER_CRADLE_Z = 0.18
SHUTTER_STROKE_Y = 0.26

WARP_CORE_RADIUS = 0.068
WARP_CORE_HEIGHT = 0.250
WARP_CORE_HANDLE_Z = 0.270  # center of top 34 mm gold grip collar

VESSEL_PEDESTAL_HALF = 0.28
VESSEL_SOCKET_FLOOR_Z = 0.16
VESSEL_SOCKET_RIM_Z = 0.218
VESSEL_SOCKET_INNER_HALF = 0.108  # 216 mm square recessed well around 136 mm cylinder

ARCH_HALF_OPENING_Y = 1.05
PULSE_BAR_HALF_X = 0.14
PULSE_BAR_HALF_Y = 0.56
PULSE_BAR_STROKE_Y = 1.18

WARP_IRIS_STROKE_Y = 0.62

ROBOT_HALF_XY = 0.25
ROBOT_CLEARANCE_FREE = 0.34
ROBOT_CLEARANCE_LOADED = 0.36
ARM_STAND_DIST = 0.56  # Rover center to target center (link0 at +0.06 m -> 0.50 m arm reach)


def _round_list(vals, ndigits: int = 3) -> list[float]:
    return [round(float(v), ndigits) for v in vals]


def thermal_pulse_gap_half(layout: dict, active_seconds: float, pulse_active: bool = True) -> float:
    """Deterministic half-gap (meters) of the Twin Ash Twin Sand-Column / Solar-Flare Thermal Pulse.

    - While the Armored Core Containment Shutter is still closed (`pulse_active=False`),
      the thermal curtain remains parked closed (`0.02 m` gap) across the central archway
      so idle scenes stay completely motionless.
    - Once the Armored Core Containment Shutter slides open (`pulse_active=True`), the
      thermal pulse cycles on a deterministic period starting in an initial surge
      (`init_closed_s`), retracting smoothly to `1.20 m` half-gap (`2.40 m` clear passage)
      for `open_s`, then repeating every `period_s`.
    """
    if not pulse_active:
        return 0.02
    t = max(0.0, float(active_seconds))
    hz = layout["thermal_pulse"]
    init_closed = float(hz["init_closed_s"])
    period = float(hz["period_s"])
    open_s = float(hz["open_s"])
    ramp_s = float(hz["ramp_s"])

    if t < init_closed:
        return 0.02

    phase_t = (t - init_closed) % period
    if phase_t < ramp_s:
        u = phase_t / max(ramp_s, 1e-6)
        s = 0.5 - 0.5 * math.cos(math.pi * u)
        return 0.02 + s * PULSE_BAR_STROKE_Y
    if phase_t < ramp_s + open_s:
        return 0.02 + PULSE_BAR_STROKE_Y
    if phase_t < 2.0 * ramp_s + open_s:
        u = (phase_t - ramp_s - open_s) / max(ramp_s, 1e-6)
        s = 0.5 + 0.5 * math.cos(math.pi * u)
        return 0.02 + s * PULSE_BAR_STROKE_Y
    return 0.02


def thermal_pulse_open_time_remaining(layout: dict, active_seconds: float, pulse_active: bool = True) -> float:
    """Remaining seconds in the current wide-open safe corridor crossing window (0.0 if active/closing)."""
    if not pulse_active:
        return 0.0
    t = max(0.0, float(active_seconds))
    hz = layout["thermal_pulse"]
    init_closed = float(hz["init_closed_s"])
    period = float(hz["period_s"])
    open_s = float(hz["open_s"])
    ramp_s = float(hz["ramp_s"])
    if t < init_closed:
        return 0.0
    phase_t = (t - init_closed) % period
    if phase_t < 0.65 * ramp_s:
        return 0.0
    safe_end = ramp_s + open_s + 0.25 * ramp_s
    if phase_t >= safe_end:
        return 0.0
    return safe_end - phase_t


def make_layout(seed: int) -> dict:
    """Generate a deterministic, collision-free Ash Twin Project + Vessel layout for `seed`."""
    rng = random.Random(int(seed) * 104729 + 73819)
    y_sign = 1 if rng.random() < 0.5 else -1

    # Central Ash Twin Corridor Bulkhead & Sweeping Sand-Column / Solar-Flare Thermal Pulse
    x_pulse = round(0.62 + rng.uniform(-0.12, 0.12), 3)
    y_corridor = round(rng.uniform(-0.20, 0.20), 3)
    west_stage = [round(x_pulse - 0.96, 3), y_corridor]
    east_stage = [round(x_pulse + 0.96, 3), y_corridor]

    # Initial closed surge spans [8.8, 9.8] s after Advanced Warp Core extraction:
    # `lose` reaches the thermal curtain ~7.4-8.4 s after extraction and collides cleanly,
    # while `win` stages ~2.5-3.6 s until the curtains part into the cyan-green open window.
    pulse_spec = {
        "x": x_pulse,
        "y_center": y_corridor,
        "half_opening_y": ARCH_HALF_OPENING_Y,
        "period_s": round(rng.uniform(6.6, 7.4), 3),
        "init_closed_s": round(rng.uniform(8.8, 9.8), 3),
        "open_s": 2.65,
        "ramp_s": 0.45,
        "west_stage": west_stage,
        "east_stage": east_stage,
    }

    # West Zone: Robot Start, Projection Stones A & B, Spring-Loaded Pedestal Sockets 1 & 2
    rob_x = round(-3.88 + rng.uniform(-0.12, 0.12), 3)
    rob_y = round(-y_sign * (0.04 + rng.uniform(-0.14, 0.14)), 3)
    rob_yaw = round(rng.uniform(-0.20, 0.20), 4)

    sa_x = round(-3.88 + rng.uniform(-0.12, 0.12), 3)
    sa_y = round(y_sign * (1.88 + rng.uniform(-0.12, 0.12)), 3)
    sa_yaw = round(rng.uniform(-0.16, 0.16), 4)
    sa_stand = [round(sa_x, 3), round(sa_y - y_sign * ARM_STAND_DIST, 3)]
    sa_stand_yaw = round(math.pi / 2.0 if y_sign > 0 else -math.pi / 2.0, 4)

    sb_x = round(-3.88 + rng.uniform(-0.12, 0.12), 3)
    sb_y = round(-y_sign * (1.88 + rng.uniform(-0.12, 0.12)), 3)
    sb_yaw = round(rng.uniform(-0.16, 0.16), 4)
    sb_stand = [round(sb_x, 3), round(sb_y + y_sign * ARM_STAND_DIST, 3)]
    sb_stand_yaw = round(-math.pi / 2.0 if y_sign > 0 else math.pi / 2.0, 4)

    s1_x = round(-2.86 + rng.uniform(-0.12, 0.12), 3)
    s1_y = round(y_sign * (1.62 + rng.uniform(-0.12, 0.12)), 3)
    s1_stand = [round(s1_x, 3), round(s1_y - y_sign * 0.58, 3)]
    s1_stand_yaw = round(math.pi / 2.0 if y_sign > 0 else -math.pi / 2.0, 4)

    s2_x = round(-2.86 + rng.uniform(-0.12, 0.12), 3)
    s2_y = round(-y_sign * (1.62 + rng.uniform(-0.12, 0.12)), 3)
    s2_stand = [round(s2_x, 3), round(s2_y + y_sign * 0.58, 3)]
    s2_stand_yaw = round(-math.pi / 2.0 if y_sign > 0 else math.pi / 2.0, 4)

    # West-Central Interlock: Hinged Nomai Orb-Track Lever & Armored Core Containment Chamber
    lv_x = round(-1.42 + rng.uniform(-0.14, 0.14), 3)
    lv_y = round(-y_sign * (1.62 + rng.uniform(-0.14, 0.14)), 3)
    lv_stand = [round(lv_x - 0.56, 3), lv_y]
    lv_stand_yaw = 0.0

    ch_x = round(-1.28 + rng.uniform(-0.12, 0.12), 3)
    ch_y = round(y_sign * (1.28 + rng.uniform(-0.14, 0.14)), 3)
    ch_stand = [round(ch_x - 0.58, 3), ch_y]
    ch_stand_yaw = 0.0

    # East Zone: The Vessel Docking Platform & Recessed Vessel Warp Socket
    vs_x = round(3.26 + rng.uniform(-0.18, 0.18), 3)
    vs_y = round(-y_sign * (0.28 + rng.uniform(-0.28, 0.28)), 3)
    vs_stand = [round(vs_x - 0.58, 3), vs_y]
    vs_stand_yaw = 0.0

    # East Wall Vessel Star-Gate / Eye Warp Aperture
    gate_x = round(CHAMBER_HALF_X - 0.04, 3)
    gate_y = vs_y

    # Subtle seeded key-light azimuth (golden-hour Ash Twin solar variation)
    light_az = round(rng.uniform(-0.35, 0.35), 3)

    return {
        "seed": int(seed),
        "y_sign": int(y_sign),
        "chamber_half": [CHAMBER_HALF_X, CHAMBER_HALF_Y],
        "thermal_pulse": pulse_spec,
        "robot_start": {
            "pos": [rob_x, rob_y],
            "yaw": rob_yaw,
        },
        "socket_1": {
            "pos": [s1_x, s1_y],
            "stand": s1_stand,
            "stand_yaw": s1_stand_yaw,
        },
        "socket_2": {
            "pos": [s2_x, s2_y],
            "stand": s2_stand,
            "stand_yaw": s2_stand_yaw,
        },
        "orb_lever": {
            "pos": [lv_x, lv_y],
            "stand": lv_stand,
            "stand_yaw": lv_stand_yaw,
            "swing_dir": float(y_sign),
        },
        "core_chamber": {
            "pos": [ch_x, ch_y],
            "cradle_z": CHAMBER_CRADLE_Z,
            "stand": ch_stand,
            "stand_yaw": ch_stand_yaw,
            "shutter_stroke_y": SHUTTER_STROKE_Y,
        },
        "vessel_socket": {
            "pos": [vs_x, vs_y],
            "floor_z": VESSEL_SOCKET_FLOOR_Z,
            "rim_z": VESSEL_SOCKET_RIM_Z,
            "stand": vs_stand,
            "stand_yaw": vs_stand_yaw,
        },
        "vessel_gate": {
            "pos": [gate_x, gate_y],
            "stroke_y": WARP_IRIS_STROKE_Y,
        },
        "stones": [
            {
                "name": "stone_a",
                "variant": "sandstone_cyan",
                "mass": 1.90,
                "pos": [sa_x, sa_y, 0.002],
                "yaw": sa_yaw,
                "stand": sa_stand,
                "stand_yaw": sa_stand_yaw,
            },
            {
                "name": "stone_b",
                "variant": "obsidian_gold",
                "mass": 1.90,
                "pos": [sb_x, sb_y, 0.002],
                "yaw": sb_yaw,
                "stand": sb_stand,
                "stand_yaw": sb_stand_yaw,
            },
        ],
        "warp_core": {
            "name": "warp_core",
            "mass": 1.45,
            "pos": [ch_x, ch_y, round(CHAMBER_CRADLE_Z + 0.002, 3)],
            "yaw": 0.0,
            "stand": ch_stand,
            "stand_yaw": ch_stand_yaw,
        },
        "light_azimuth": light_az,
    }


def static_obstacles(
    layout: dict,
    include_pulse_barrier: bool = False,
    include_sockets: bool = True,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """2D AABB list `((xmin, ymin), (xmax, ymax))` of static physical Ash Twin chamber obstacles."""
    obs: list[tuple[tuple[float, float], tuple[float, float]]] = []
    px = float(layout["thermal_pulse"]["x"])
    py = float(layout["thermal_pulse"]["y_center"])
    ahy = float(layout["thermal_pulse"]["half_opening_y"])

    # North & South Ash Twin Sandstone Bulkhead Walls flanking the central corridor archway
    obs.append(((px - 0.16, py + ahy), (px + 0.16, CHAMBER_HALF_Y)))
    obs.append(((px - 0.16, -CHAMBER_HALF_Y), (px + 0.16, py - ahy)))
    if include_pulse_barrier:
        obs.append(((px - 0.16, py - ahy), (px + 0.16, py + ahy)))

    # Hinged Nomai Orb-Track Lever Console
    lx, ly = layout["orb_lever"]["pos"]
    obs.append(((lx - LEVER_CONSOLE_HALF, ly - LEVER_CONSOLE_HALF), (lx + LEVER_CONSOLE_HALF, ly + LEVER_CONSOLE_HALF)))

    # Armored Core Containment Chamber pedestal + open Split Shutter leaf pockets
    cx, cy = layout["core_chamber"]["pos"]
    obs.append(((cx - CHAMBER_PEDESTAL_HALF, cy - CHAMBER_PEDESTAL_HALF), (cx + CHAMBER_PEDESTAL_HALF, cy + CHAMBER_PEDESTAL_HALF)))
    obs.append(((cx - 0.21, cy + 0.25), (cx - 0.14, cy + 0.50)))
    obs.append(((cx - 0.21, cy - 0.50), (cx - 0.14, cy - 0.25)))

    # East Vessel Warp Socket console
    vx, vy = layout["vessel_socket"]["pos"]
    obs.append(((vx - VESSEL_PEDESTAL_HALF, vy - VESSEL_PEDESTAL_HALF), (vx + VESSEL_PEDESTAL_HALF, vy + VESSEL_PEDESTAL_HALF)))

    if include_sockets:
        for key in ("socket_1", "socket_2"):
            sx, sy = layout[key]["pos"]
            r = SOCKET_BASE_RADIUS
            obs.append(((sx - r, sy - r), (sx + r, sy + r)))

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
    """8-connected A* shortest path in the Ash Twin Vault with line-of-sight smoothing."""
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
    """Audit all geometric, reach, shutter-clearance, and navigation invariants for `seed`."""
    layout = make_layout(int(seed))
    problems: list[str] = []

    obs_open = static_obstacles(layout, include_pulse_barrier=False, include_sockets=True)
    obs_blocked = static_obstacles(layout, include_pulse_barrier=True, include_sockets=True)

    sa = layout["stones"][0]
    sb = layout["stones"][1]
    wc = layout["warp_core"]

    stations = {
        "robot_start": tuple(layout["robot_start"]["pos"]),
        "stone_a_stand": tuple(sa["stand"]),
        "stone_b_stand": tuple(sb["stand"]),
        "socket_1_stand": tuple(layout["socket_1"]["stand"]),
        "socket_2_stand": tuple(layout["socket_2"]["stand"]),
        "orb_lever_stand": tuple(layout["orb_lever"]["stand"]),
        "core_chamber_stand": tuple(layout["core_chamber"]["stand"]),
        "west_stage": tuple(layout["thermal_pulse"]["west_stage"]),
        "east_stage": tuple(layout["thermal_pulse"]["east_stage"]),
        "vessel_socket_stand": tuple(layout["vessel_socket"]["stand"]),
    }

    for name, pt in stations.items():
        if not _point_clear(pt, obs_open, 0.27):
            problems.append(f"{name} collides with wall or obstacle")

    # Verify Stones A & B are clear of Pedestal Sockets and Robot Start
    sa_xy = (sa["pos"][0], sa["pos"][1])
    sb_xy = (sb["pos"][0], sb["pos"][1])
    s1_xy = tuple(layout["socket_1"]["pos"])
    s2_xy = tuple(layout["socket_2"]["pos"])
    lv_xy = tuple(layout["orb_lever"]["pos"])
    ch_xy = tuple(layout["core_chamber"]["pos"])
    vs_xy = tuple(layout["vessel_socket"]["pos"])

    for label, p1, p2, min_d in [
        ("stone_a vs socket_1", sa_xy, s1_xy, 0.65),
        ("stone_b vs socket_2", sb_xy, s2_xy, 0.65),
        ("stone_a vs robot_start", sa_xy, stations["robot_start"], 0.90),
        ("stone_b vs robot_start", sb_xy, stations["robot_start"], 0.90),
        ("socket_1 vs socket_2", s1_xy, s2_xy, 2.20),
        ("orb_lever vs core_chamber", lv_xy, ch_xy, 2.00),
        ("core_chamber vs socket_1", ch_xy, s1_xy, 1.15),
        ("orb_lever vs socket_2", lv_xy, s2_xy, 1.05),
    ]:
        if math.hypot(p1[0] - p2[0], p1[1] - p2[1]) < min_d:
            problems.append(f"{label} too close")

    # Verify active Thermal Pulse genuinely seals the central corridor
    if shortest_path_2d(stations["west_stage"], stations["vessel_socket_stand"], obs_blocked, clearance=0.35) is not None:
        problems.append("closed thermal pulse corridor fails to block East Vessel platform")

    # Verify open-corridor A* paths exist for every leg of the winning plan
    legs = [
        ("start->stone_a", stations["robot_start"], stations["stone_a_stand"], ROBOT_CLEARANCE_FREE),
        ("stone_a->socket_1", stations["stone_a_stand"], stations["socket_1_stand"], ROBOT_CLEARANCE_LOADED),
        ("socket_1->stone_b", stations["socket_1_stand"], stations["stone_b_stand"], ROBOT_CLEARANCE_FREE),
        ("stone_b->socket_2", stations["stone_b_stand"], stations["socket_2_stand"], ROBOT_CLEARANCE_LOADED),
        ("socket_2->orb_lever", stations["socket_2_stand"], stations["orb_lever_stand"], ROBOT_CLEARANCE_FREE),
        ("orb_lever->core_chamber", stations["orb_lever_stand"], stations["core_chamber_stand"], ROBOT_CLEARANCE_FREE),
        ("core_chamber->west_stage", stations["core_chamber_stand"], stations["west_stage"], ROBOT_CLEARANCE_LOADED),
        ("west_stage->east_stage", stations["west_stage"], stations["east_stage"], ROBOT_CLEARANCE_LOADED),
        ("east_stage->vessel_socket", stations["east_stage"], stations["vessel_socket_stand"], ROBOT_CLEARANCE_LOADED),
    ]
    total_m = 0.0
    for leg_name, p0, p1, clr in legs:
        path = shortest_path_2d(p0, p1, obs_open, clearance=clr)
        if path is None:
            problems.append(f"no path for {leg_name}")
        else:
            total_m += _path_len(path)

    # Check arm reach from every manipulation stand pose to its target
    for label, stand_xy, tgt_xy in [
        ("stone_a", stations["stone_a_stand"], sa_xy),
        ("stone_b", stations["stone_b_stand"], sb_xy),
        ("socket_1", stations["socket_1_stand"], s1_xy),
        ("socket_2", stations["socket_2_stand"], s2_xy),
        ("orb_lever", stations["orb_lever_stand"], lv_xy),
        ("core_chamber", stations["core_chamber_stand"], ch_xy),
        ("vessel_socket", stations["vessel_socket_stand"], vs_xy),
    ]:
        d = math.hypot(stand_xy[0] - tgt_xy[0], stand_xy[1] - tgt_xy[1])
        if not (0.48 <= d <= 0.64):
            problems.append(f"{label} stand reach {d:.2f} m out of [0.48, 0.64]")

    # Verify open Armored Shutter leaves stay clear of perimeter walls
    if abs(ch_xy[1]) + 0.16 + SHUTTER_STROKE_Y > CHAMBER_HALF_Y - 0.35:
        problems.append("open containment shutter too close to chamber wall")

    return {
        "y_sign": int(layout["y_sign"]),
        "pulse_x_m": round(float(layout["thermal_pulse"]["x"]), 3),
        "pulse_period_s": round(float(layout["thermal_pulse"]["period_s"]), 3),
        "win_route_m": round(total_m, 2),
        "socket_span_m": round(math.hypot(s1_xy[0] - s2_xy[0], s1_xy[1] - s2_xy[1]), 2),
        "core_to_vessel_m": round(math.hypot(ch_xy[0] - vs_xy[0], ch_xy[1] - vs_xy[1]), 2),
        "problems": problems,
        "layout": {
            "y_sign": layout["y_sign"],
            "thermal_pulse": [
                layout["thermal_pulse"]["x"],
                layout["thermal_pulse"]["y_center"],
                layout["thermal_pulse"]["period_s"],
                layout["thermal_pulse"]["init_closed_s"],
            ],
            "robot_start": layout["robot_start"],
            "socket_1": layout["socket_1"]["pos"],
            "socket_2": layout["socket_2"]["pos"],
            "orb_lever": layout["orb_lever"]["pos"],
            "core_chamber": layout["core_chamber"]["pos"],
            "vessel_socket": layout["vessel_socket"]["pos"],
            "stone_a": _round_list(sa["pos"]),
            "stone_b": _round_list(sb["pos"]),
            "warp_core": _round_list(wc["pos"]),
        },
    }
