"""Deterministic procedural Baba Is You Rule-Block Chamber layout generator & invariant audit.

Pure Python 3.9+ standard library only (no simulator imports), so `scan_layouts.py`
and pure-Python CI unit tests run without installing MuJoCo.
"""

from __future__ import annotations

import heapq
import math
import random

# Chamber interior dimensions (meters)
CHAMBER_HALF_X = 5.20
CHAMBER_HALF_Y = 3.25
WALL_THICKNESS = 0.16
WALL_HEIGHT = 2.35

# Word Block & Baba Token geometry constants
BLOCK_HALF_XY = 0.115
BLOCK_HEIGHT = 0.220
BLOCK_HANDLE_Z = 0.258  # Center of top 34 mm rubberized lifting bar

BABA_HALF_XY = 0.105
BABA_HEIGHT = 0.210
BABA_HANDLE_Z = 0.248

# Spring-loaded floor Rule-Slot Pedestals & fixed Word Plinths
SLOT_BASE_HALF = 0.24
SLOT_PAD_HALF = 0.165
PLINTH_HALF = 0.145
PLINTH_HEIGHT = 0.052
PLINTH_GAP_NOUN_X = -0.78  # relative to slot center
PLINTH_GAP_IS_X = -0.42    # relative to slot center

# Golden Victory Flag Pad & motorized flag pole
FLAG_PAD_HALF = 0.22
FLAG_PAD_Z = 0.048
FLAG_POLE_STROKE_Z = 0.42

# Sliding Brick Barrier Wall (West) & Locked Vault Door (East)
DOOR_HALF_OPENING_Y = 0.86
DOOR_STROKE_Y = 0.90

# Patrolling SKULL IS DEFEAT Hazard Monolith & Aisle
SKULL_HALF_X = 0.18
SKULL_HALF_Y = 0.44
SKULL_HEIGHT = 0.84
SKULL_TRACK_OFFSET_X = -0.16  # relative to x_skull (divider wall stubs at +0.24)
SKULL_DIVIDER_OFFSET_X = 0.24
SKULL_ARCH_HALF_Y = 0.88
SKULL_RETRACT_Y = 1.78  # parked clear distance from y_vault

# Wheeled Franka Panda rover footprint & reach
ROBOT_HALF_XY = 0.25
ROBOT_CLEARANCE_FREE = 0.34
ROBOT_CLEARANCE_LOADED = 0.36
ARM_STAND_DIST = 0.56  # Rover center to target center (link0 mounted +0.06 m -> 0.50 m arm reach)


def _round_list(vals, ndigits: int = 3) -> list[float]:
    return [round(float(v), ndigits) for v in vals]


def skull_target_y(layout: dict, active_seconds: float, circuit_active: bool = True) -> float:
    """Deterministic world Y position (meters) of the patrolling SKULL IS DEFEAT monolith.

    - Before `DOOR IS OPEN` activates (`circuit_active=False`), the monolith sits stationary
      at the archway center (`y_vault`) so idle scenes remain completely still.
    - Once `DOOR IS OPEN` activates (`circuit_active=True`):
      1. During `t < init_block_s`, it actively patrols back and forth across the doorway
         (`y_vault ± 0.22 m`), guaranteeing physical collision with any blind crossing (`lose`).
      2. Every `period_s`, it sweeps smoothly (`ramp_s`) out to `y_vault + clear_dir * SKULL_RETRACT_Y`,
         pauses completely clear of the archway for `open_s` (green safe transit window), and
         sweeps back to patrol across the archway.
    """
    sk = layout["skull"]
    y0 = float(sk["y_center"])
    if not circuit_active:
        return y0
    t = max(0.0, float(active_seconds))
    init_block = float(sk["init_block_s"])
    period = float(sk["period_s"])
    open_s = float(sk["open_s"])
    ramp_s = float(sk["ramp_s"])
    cdir = float(sk["clear_dir"])
    y_clear = y0 + cdir * SKULL_RETRACT_Y

    if t < init_block:
        return y0 + 0.20 * math.sin(2.0 * math.pi * t / 1.8)

    phase_t = (t - init_block) % period
    if phase_t < ramp_s:
        u = phase_t / max(ramp_s, 1e-6)
        s = 0.5 - 0.5 * math.cos(math.pi * u)
        return y0 + s * (y_clear - y0)
    if phase_t < ramp_s + open_s:
        return y_clear
    if phase_t < 2.0 * ramp_s + open_s:
        u = (phase_t - ramp_s - open_s) / max(ramp_s, 1e-6)
        s = 0.5 + 0.5 * math.cos(math.pi * u)
        return y0 + s * (y_clear - y0)
    # Closed patrol phase across the archway
    patrol_t = phase_t - (2.0 * ramp_s + open_s)
    return y0 + 0.20 * math.sin(2.0 * math.pi * patrol_t / 1.8)


def skull_open_time_remaining(layout: dict, active_seconds: float, circuit_active: bool = True) -> float:
    """Remaining seconds in the current clear crossing window (0.0 if skull is blocking/returning)."""
    if not circuit_active:
        return 0.0
    sk = layout["skull"]
    t = max(0.0, float(active_seconds))
    init_block = float(sk["init_block_s"])
    period = float(sk["period_s"])
    open_s = float(sk["open_s"])
    ramp_s = float(sk["ramp_s"])
    if t < init_block:
        return 0.0
    phase_t = (t - init_block) % period
    if phase_t < 0.72 * ramp_s:
        return 0.0
    safe_end = ramp_s + open_s + 0.18 * ramp_s
    if phase_t >= safe_end:
        return 0.0
    return safe_end - phase_t


def make_layout(seed: int) -> dict:
    """Generate a deterministic, collision-free Baba Is You Rule-Block Chamber layout for `seed`."""
    rng = random.Random(int(seed) * 104729 + 54321)
    y_sign = 1 if rng.random() < 0.5 else -1

    # 1. West Brick Barrier Wall & West Corridor (holding OPEN Word Block)
    x_barrier = round(-2.95 + rng.uniform(-0.08, 0.08), 3)
    y_barrier = round(rng.uniform(-0.15, 0.15), 3)

    open_x = round(-4.20 + rng.uniform(-0.14, 0.14), 3)
    open_y = round(y_sign * (0.82 + rng.uniform(-0.18, 0.18)), 3)
    open_yaw = round(rng.uniform(-0.14, 0.14), 4)
    open_stand = [round(open_x + ARM_STAND_DIST, 3), open_y]
    open_stand_yaw = round(math.pi, 4)

    # 2. Patrolling SKULL IS DEFEAT Aisle & East Locked Vault (holding WIN Word Block)
    x_skull = round(1.45 + rng.uniform(-0.08, 0.08), 3)
    y_vault = round(rng.uniform(-0.15, 0.15), 3)
    x_vault = round(x_skull + 1.55, 3)

    skull_west_stage = [round(x_skull - 1.15, 3), y_vault]
    skull_east_stage = [round(x_skull + 0.94, 3), y_vault]
    clear_dir = -float(y_sign)  # sweeps into the spacious opposite side away from Flag Pad

    skull_spec = {
        "x": x_skull,
        "track_x": round(x_skull + SKULL_TRACK_OFFSET_X, 3),
        "divider_x": round(x_skull + SKULL_DIVIDER_OFFSET_X, 3),
        "y_center": y_vault,
        "clear_dir": clear_dir,
        "period_s": round(rng.uniform(6.5, 7.2), 3),
        "init_block_s": round(rng.uniform(5.2, 6.2), 3),
        "open_s": 2.65,
        "ramp_s": 0.50,
        "west_stage": skull_west_stage,
        "east_stage": skull_east_stage,
    }

    win_x = round(4.25 + rng.uniform(-0.14, 0.14), 3)
    win_y = round(-y_sign * (0.78 + rng.uniform(-0.18, 0.18)), 3)
    win_yaw = round(rng.uniform(-0.14, 0.14), 4)
    win_stand = [round(win_x - ARM_STAND_DIST, 3), win_y]
    win_stand_yaw = 0.0

    # 3. Central Rule Chamber: 3 horizontal physical rule sentences + STOP park pad + Flag Pad + Baba Token
    # Upper Row (Y = y_sign * ~2.30): [WALL] [IS] [slot_wall]   [stop_park]   [flag_pad]
    row_a_y = round(y_sign * (2.30 + rng.uniform(-0.08, 0.08)), 3)
    sw_x = round(-1.42 + rng.uniform(-0.07, 0.07), 3)
    sw_stand = [sw_x, round(row_a_y - y_sign * 0.58, 3)]
    sw_stand_yaw = round(math.pi / 2.0 if y_sign > 0 else -math.pi / 2.0, 4)

    sp_x = round(sw_x + 0.80 + rng.uniform(-0.04, 0.04), 3)
    sp_y = row_a_y
    sp_stand = [sp_x, round(sp_y - y_sign * 0.58, 3)]
    sp_stand_yaw = sw_stand_yaw

    fp_x = round(0.28 + rng.uniform(-0.07, 0.07), 3)
    fp_y = round(y_sign * (2.25 + rng.uniform(-0.08, 0.08)), 3)
    fp_stand = [fp_x, round(fp_y - y_sign * 0.58, 3)]
    fp_stand_yaw = sw_stand_yaw

    # Lower Row (Y = -y_sign * ~2.30): [DOOR] [IS] [slot_door]   [FLAG] [IS] [slot_flag]
    row_b_y = round(-y_sign * (2.30 + rng.uniform(-0.08, 0.08)), 3)
    sd_x = round(-1.42 + rng.uniform(-0.07, 0.07), 3)
    sd_stand = [sd_x, round(row_b_y + y_sign * 0.58, 3)]
    sd_stand_yaw = round(-math.pi / 2.0 if y_sign > 0 else math.pi / 2.0, 4)

    sf_x = round(0.28 + rng.uniform(-0.07, 0.07), 3)
    sf_y = row_b_y
    sf_stand = [sf_x, round(sf_y + y_sign * 0.58, 3)]
    sf_stand_yaw = sd_stand_yaw

    # Baba Token in Central-West pocket (clear of doorway, rule sentences, and transit paths)
    baba_x = round(-2.12 + rng.uniform(-0.07, 0.07), 3)
    baba_y = round(-y_sign * (1.10 + rng.uniform(-0.07, 0.07)), 3)
    baba_yaw = round(rng.uniform(-0.14, 0.14), 4)
    baba_stand = [round(baba_x + ARM_STAND_DIST, 3), baba_y]
    baba_stand_yaw = round(math.pi, 4)

    # Wheeled Franka Panda start pose in open Central Hall
    rob_x = round(-0.60 + rng.uniform(-0.12, 0.12), 3)
    rob_y = round(-y_sign * (0.45 + rng.uniform(-0.10, 0.10)), 3)
    rob_yaw = round(rng.uniform(-0.22, 0.22), 4)

    # Seeded lighting azimuth variation
    light_az = round(rng.uniform(-0.35, 0.35), 3)

    return {
        "seed": int(seed),
        "y_sign": int(y_sign),
        "chamber_half": [CHAMBER_HALF_X, CHAMBER_HALF_Y],
        "barrier_wall": {
            "x": x_barrier,
            "y": y_barrier,
            "half_opening_y": DOOR_HALF_OPENING_Y,
            "stroke_y": DOOR_STROKE_Y,
        },
        "vault_door": {
            "x": x_vault,
            "y": y_vault,
            "half_opening_y": DOOR_HALF_OPENING_Y,
            "stroke_y": DOOR_STROKE_Y,
        },
        "skull": skull_spec,
        "robot_start": {
            "pos": [rob_x, rob_y],
            "yaw": rob_yaw,
        },
        "slots": {
            "slot_wall": {
                "noun": "WALL",
                "pos": [sw_x, row_a_y],
                "noun_pos": [round(sw_x + PLINTH_GAP_NOUN_X, 3), row_a_y],
                "is_pos": [round(sw_x + PLINTH_GAP_IS_X, 3), row_a_y],
                "stand": sw_stand,
                "stand_yaw": sw_stand_yaw,
            },
            "slot_door": {
                "noun": "DOOR",
                "pos": [sd_x, row_b_y],
                "noun_pos": [round(sd_x + PLINTH_GAP_NOUN_X, 3), row_b_y],
                "is_pos": [round(sd_x + PLINTH_GAP_IS_X, 3), row_b_y],
                "stand": sd_stand,
                "stand_yaw": sd_stand_yaw,
            },
            "slot_flag": {
                "noun": "FLAG",
                "pos": [sf_x, sf_y],
                "noun_pos": [round(sf_x + PLINTH_GAP_NOUN_X, 3), sf_y],
                "is_pos": [round(sf_x + PLINTH_GAP_IS_X, 3), sf_y],
                "stand": sf_stand,
                "stand_yaw": sf_stand_yaw,
            },
        },
        "stop_park": {
            "pos": [sp_x, sp_y],
            "stand": sp_stand,
            "stand_yaw": sp_stand_yaw,
        },
        "flag_pad": {
            "pos": [fp_x, fp_y],
            "stand": fp_stand,
            "stand_yaw": fp_stand_yaw,
            "pole_offset_x": 0.27,
            "pole_offset_y": 0.0,
        },
        "objects": [
            {
                "name": "block_stop",
                "word": "STOP",
                "kind": "word_block",
                "mass": 2.00,
                # Starts seated on spring-loaded Slot 1 (depressed plate top z = 0.055 m)
                "pos": [sw_x, row_a_y, 0.058],
                "yaw": 0.0,
                "stand": sw_stand,
                "stand_yaw": sw_stand_yaw,
                "handle_z": BLOCK_HANDLE_Z,
            },
            {
                "name": "block_open",
                "word": "OPEN",
                "kind": "word_block",
                "mass": 2.00,
                "pos": [open_x, open_y, 0.002],
                "yaw": open_yaw,
                "stand": open_stand,
                "stand_yaw": open_stand_yaw,
                "handle_z": BLOCK_HANDLE_Z,
            },
            {
                "name": "block_win",
                "word": "WIN",
                "kind": "word_block",
                "mass": 2.00,
                "pos": [win_x, win_y, 0.002],
                "yaw": win_yaw,
                "stand": win_stand,
                "stand_yaw": win_stand_yaw,
                "handle_z": BLOCK_HANDLE_Z,
            },
            {
                "name": "baba_token",
                "word": "BABA",
                "kind": "baba_token",
                "mass": 1.20,
                "pos": [baba_x, baba_y, 0.002],
                "yaw": baba_yaw,
                "stand": baba_stand,
                "stand_yaw": baba_stand_yaw,
                "handle_z": BABA_HANDLE_Z,
            },
        ],
        "light_azimuth": light_az,
    }


def static_obstacles(
    layout: dict,
    include_closed_barrier: bool = False,
    include_closed_vault: bool = False,
    include_slots_and_pads: bool = True,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """2D AABB list `((xmin, ymin), (xmax, ymax))` of static physical chamber obstacles."""
    obs: list[tuple[tuple[float, float], tuple[float, float]]] = []

    # 1. West Brick Barrier partition walls (+ closed barrier leaves if active)
    bx = float(layout["barrier_wall"]["x"])
    by = float(layout["barrier_wall"]["y"])
    bhy = float(layout["barrier_wall"]["half_opening_y"])
    obs.append(((bx - 0.12, by + bhy), (bx + 0.12, CHAMBER_HALF_Y)))
    obs.append(((bx - 0.12, -CHAMBER_HALF_Y), (bx + 0.12, by - bhy)))
    if include_closed_barrier:
        obs.append(((bx - 0.10, by - bhy), (bx + 0.10, by + bhy)))

    # 2. Middle SKULL Aisle stone divider stubs (leaving 1.76 m archway at y_vault)
    dx = float(layout["skull"]["divider_x"])
    sy = float(layout["skull"]["y_center"])
    obs.append(((dx - 0.10, sy + SKULL_ARCH_HALF_Y), (dx + 0.10, CHAMBER_HALF_Y)))
    obs.append(((dx - 0.10, -CHAMBER_HALF_Y), (dx + 0.10, sy - SKULL_ARCH_HALF_Y)))

    # 3. East Locked Vault partition walls (+ closed vault door leaves if active)
    vx = float(layout["vault_door"]["x"])
    vy = float(layout["vault_door"]["y"])
    vhy = float(layout["vault_door"]["half_opening_y"])
    obs.append(((vx - 0.12, vy + vhy), (vx + 0.12, CHAMBER_HALF_Y)))
    obs.append(((vx - 0.12, -CHAMBER_HALF_Y), (vx + 0.12, vy - vhy)))
    if include_closed_vault:
        obs.append(((vx - 0.10, vy - vhy), (vx + 0.10, vy + vhy)))

    if include_slots_and_pads:
        # All 3 rule sentences: fixed NOUN + IS plinths + spring Rule-Slot collars
        for slot in layout["slots"].values():
            sx, sy_s = slot["pos"]
            nx, ny = slot["noun_pos"]
            obs.append(((nx - PLINTH_HALF, sy_s - SLOT_BASE_HALF), (sx + SLOT_BASE_HALF, sy_s + SLOT_BASE_HALF)))

        # STOP parking pad (keeps A* from clipping parked STOP block)
        px, py = layout["stop_park"]["pos"]
        obs.append(((px - 0.18, py - 0.18), (px + 0.18, py + 0.18)))

        # Golden Victory Flag Pad & pole
        fx, fy = layout["flag_pad"]["pos"]
        obs.append(((fx - FLAG_PAD_HALF, fy - FLAG_PAD_HALF), (fx + FLAG_PAD_HALF, fy + FLAG_PAD_HALF)))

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
    """8-connected A* shortest path with greedy line-of-sight smoothing."""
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
    """Audit all geometric, reach, barrier, and navigation invariants for `seed` without physics."""
    layout = make_layout(int(seed))
    problems: list[str] = []

    obs_all_open = static_obstacles(layout, include_closed_barrier=False, include_closed_vault=False)
    obs_barrier_closed = static_obstacles(layout, include_closed_barrier=True, include_closed_vault=False)
    obs_vault_closed = static_obstacles(layout, include_closed_barrier=False, include_closed_vault=True)

    objs = {o["name"]: o for o in layout["objects"]}
    stations = {
        "robot_start": tuple(layout["robot_start"]["pos"]),
        "slot_wall_stand": tuple(layout["slots"]["slot_wall"]["stand"]),
        "stop_park_stand": tuple(layout["stop_park"]["stand"]),
        "open_stand": tuple(objs["block_open"]["stand"]),
        "slot_door_stand": tuple(layout["slots"]["slot_door"]["stand"]),
        "skull_west_stage": tuple(layout["skull"]["west_stage"]),
        "skull_east_stage": tuple(layout["skull"]["east_stage"]),
        "win_stand": tuple(objs["block_win"]["stand"]),
        "slot_flag_stand": tuple(layout["slots"]["slot_flag"]["stand"]),
        "baba_stand": tuple(objs["baba_token"]["stand"]),
        "flag_pad_stand": tuple(layout["flag_pad"]["stand"]),
    }

    # 1. Every standing pose must be clear of walls & static obstacles
    for name, pt in stations.items():
        if not _point_clear(pt, obs_all_open, 0.27):
            problems.append(f"{name} collides with wall or obstacle")

    # 2. Check rule-sentence & pad separations (no overlapping pedestals or plaques)
    sw_xy = tuple(layout["slots"]["slot_wall"]["pos"])
    sp_xy = tuple(layout["stop_park"]["pos"])
    fp_xy = tuple(layout["flag_pad"]["pos"])
    sd_xy = tuple(layout["slots"]["slot_door"]["pos"])
    sf_xy = tuple(layout["slots"]["slot_flag"]["pos"])
    baba_xy = (objs["baba_token"]["pos"][0], objs["baba_token"]["pos"][1])

    if math.hypot(sw_xy[0] - sp_xy[0], sw_xy[1] - sp_xy[1]) < 0.70:
        problems.append("slot_wall and stop_park too close")
    if math.hypot(sp_xy[0] - fp_xy[0], sp_xy[1] - fp_xy[1]) < 0.75:
        problems.append("stop_park and flag_pad too close")
    if float(layout["slots"]["slot_flag"]["noun_pos"][0]) - (sd_xy[0] + SLOT_BASE_HALF) < 0.45:
        problems.append("slot_door and FLAG plinth too close")
    if math.hypot(baba_xy[0] - stations["robot_start"][0], baba_xy[1] - stations["robot_start"][1]) < 1.00:
        problems.append("baba_token too close to robot_start")

    # 3. Verify closed Brick Barrier Wall blocks West Corridor (OPEN block)
    if shortest_path_2d(stations["robot_start"], stations["open_stand"], obs_barrier_closed, clearance=0.35) is not None:
        problems.append("closed Brick Barrier Wall fails to block West Corridor")

    # 4. Verify closed Vault Door blocks East Vault (WIN block)
    if shortest_path_2d(stations["skull_west_stage"], stations["win_stand"], obs_vault_closed, clearance=0.35) is not None:
        problems.append("closed Locked Vault Door fails to block East Vault")

    # 5. Verify open-door A* paths exist for every leg of the winning plan
    legs = [
        ("start->slot_wall", stations["robot_start"], stations["slot_wall_stand"], ROBOT_CLEARANCE_FREE),
        ("slot_wall->stop_park", stations["slot_wall_stand"], stations["stop_park_stand"], ROBOT_CLEARANCE_LOADED),
        ("stop_park->open", stations["stop_park_stand"], stations["open_stand"], ROBOT_CLEARANCE_FREE),
        ("open->slot_door", stations["open_stand"], stations["slot_door_stand"], ROBOT_CLEARANCE_LOADED),
        ("slot_door->skull_w", stations["slot_door_stand"], stations["skull_west_stage"], ROBOT_CLEARANCE_FREE),
        ("skull_w->skull_e", stations["skull_west_stage"], stations["skull_east_stage"], ROBOT_CLEARANCE_FREE),
        ("skull_e->win", stations["skull_east_stage"], stations["win_stand"], ROBOT_CLEARANCE_FREE),
        ("win->skull_e", stations["win_stand"], stations["skull_east_stage"], ROBOT_CLEARANCE_LOADED),
        ("skull_e->skull_w", stations["skull_east_stage"], stations["skull_west_stage"], ROBOT_CLEARANCE_LOADED),
        ("skull_w->slot_flag", stations["skull_west_stage"], stations["slot_flag_stand"], ROBOT_CLEARANCE_LOADED),
        ("slot_flag->baba", stations["slot_flag_stand"], stations["baba_stand"], ROBOT_CLEARANCE_FREE),
        ("baba->flag_pad", stations["baba_stand"], stations["flag_pad_stand"], ROBOT_CLEARANCE_LOADED),
    ]
    total_m = 0.0
    for leg_name, p0, p1, clr in legs:
        path = shortest_path_2d(p0, p1, obs_all_open, clearance=clr)
        if path is None:
            problems.append(f"no path for {leg_name}")
        else:
            total_m += _path_len(path)

    # 6. Verify Franka Panda reach from every standing pose to its target
    for label, stand_xy, tgt_xy in [
        ("slot_wall", stations["slot_wall_stand"], sw_xy),
        ("stop_park", stations["stop_park_stand"], sp_xy),
        ("block_open", stations["open_stand"], (objs["block_open"]["pos"][0], objs["block_open"]["pos"][1])),
        ("slot_door", stations["slot_door_stand"], sd_xy),
        ("block_win", stations["win_stand"], (objs["block_win"]["pos"][0], objs["block_win"]["pos"][1])),
        ("slot_flag", stations["slot_flag_stand"], sf_xy),
        ("baba_token", stations["baba_stand"], baba_xy),
        ("flag_pad", stations["flag_pad_stand"], fp_xy),
    ]:
        d = math.hypot(stand_xy[0] - tgt_xy[0], stand_xy[1] - tgt_xy[1])
        if not (0.48 <= d <= 0.64):
            problems.append(f"{label} stand reach {d:.2f} m out of [0.48, 0.64]")

    return {
        "y_sign": int(layout["y_sign"]),
        "barrier_x_m": round(float(layout["barrier_wall"]["x"]), 3),
        "skull_x_m": round(float(layout["skull"]["x"]), 3),
        "skull_period_s": round(float(layout["skull"]["period_s"]), 3),
        "win_route_m": round(total_m, 2),
        "slot_door_to_flag_m": round(math.hypot(sd_xy[0] - sf_xy[0], sd_xy[1] - sf_xy[1]), 2),
        "problems": problems,
        "layout": {
            "y_sign": layout["y_sign"],
            "barrier_wall": layout["barrier_wall"],
            "vault_door": layout["vault_door"],
            "skull": [layout["skull"]["x"], layout["skull"]["period_s"], layout["skull"]["init_block_s"]],
            "robot_start": layout["robot_start"],
            "slot_wall": layout["slots"]["slot_wall"]["pos"],
            "slot_door": layout["slots"]["slot_door"]["pos"],
            "slot_flag": layout["slots"]["slot_flag"]["pos"],
            "flag_pad": layout["flag_pad"]["pos"],
            "block_open": _round_list(objs["block_open"]["pos"]),
            "block_win": _round_list(objs["block_win"]["pos"]),
            "baba_token": _round_list(objs["baba_token"]["pos"]),
        },
    }
