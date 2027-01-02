"""Deterministic procedural Aperture Science Test Chamber layout generator & invariant audit.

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
WALL_HEIGHT = 2.35

# Mechanism geometry constants
BUTTON_PAD_RADIUS = 0.20
BUTTON_BASE_RADIUS = 0.28
CUBE_HALF_XY = 0.115
CUBE_HEIGHT = 0.230
CUBE_HANDLE_Z = 0.268  # center of top rubberized lifting grip bar

GATE_HALF_OPENING_Y = 0.88
GATE_STROKE_Y = 0.92
EXIT_DOOR_STROKE_X = 0.72

LEVER_CONSOLE_HALF = 0.13
LEVER_BASE_Z = 0.40
LEVER_LEN = 0.23

DROPPER_TRAY_HALF = 0.21
DROPPER_TRAY_Z = 0.20
DROPPER_RAIL_Z = 0.88
DROPPER_RAIL_STROKE_Y = 0.26

HAZARD_BAR_HALF_X = 0.13
HAZARD_BAR_HALF_Y = 0.56
HAZARD_BAR_STROKE_Y = 1.18

ROBOT_HALF_XY = 0.25
ROBOT_CLEARANCE_FREE = 0.34
ROBOT_CLEARANCE_LOADED = 0.36
ARM_STAND_DIST = 0.56  # Rover center to target center (link0 at +0.06 m -> 0.50 m arm reach)


def _round_list(vals, ndigits: int = 3) -> list[float]:
    return [round(float(v), ndigits) for v in vals]


def hazard_gap_half(layout: dict, active_seconds: float, circuit_active: bool = True) -> float:
    """Deterministic half-gap (meters) of the Twin Aperture Emancipation / Crusher Hazard Bars.

    - Before Button 1 activates the test circuit (`circuit_active=False`), the bars stay
      parked CLOSED across the corridor (`0.02 m` gap) so idle scenes remain completely still.
    - Once Button 1 powers the chamber circuit (`circuit_active=True`), the bars run a crisp
      periodic cycle starting in a closed sweep (`init_closed_s`), then opening cleanly to
      `1.20 m` half-gap (`2.40 m` clear passage) for `open_s`, then cycling every `period_s`.
    """
    if not circuit_active:
        return 0.02
    t = max(0.0, float(active_seconds))
    hz = layout["hazard"]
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
        return 0.02 + s * HAZARD_BAR_STROKE_Y
    if phase_t < ramp_s + open_s:
        return 0.02 + HAZARD_BAR_STROKE_Y
    if phase_t < 2.0 * ramp_s + open_s:
        u = (phase_t - ramp_s - open_s) / max(ramp_s, 1e-6)
        s = 0.5 + 0.5 * math.cos(math.pi * u)
        return 0.02 + s * HAZARD_BAR_STROKE_Y
    return 0.02


def hazard_open_time_remaining(layout: dict, active_seconds: float, circuit_active: bool = True) -> float:
    """Remaining seconds in the current wide-open safe crossing window (0.0 if closed/closing)."""
    if not circuit_active:
        return 0.0
    t = max(0.0, float(active_seconds))
    hz = layout["hazard"]
    init_closed = float(hz["init_closed_s"])
    period = float(hz["period_s"])
    open_s = float(hz["open_s"])
    ramp_s = float(hz["ramp_s"])
    if t < init_closed:
        return 0.0
    phase_t = (t - init_closed) % period
    # Safe to launch once halfway through opening ramp until 0.10 s before closing ramp ends
    if phase_t < 0.65 * ramp_s:
        return 0.0
    safe_end = ramp_s + open_s + 0.25 * ramp_s
    if phase_t >= safe_end:
        return 0.0
    return safe_end - phase_t


def make_layout(seed: int) -> dict:
    """Generate a deterministic, collision-free Aperture Science Test Chamber layout for `seed`."""
    rng = random.Random(int(seed) * 104729 + 31337)
    y_sign = 1 if rng.random() < 0.5 else -1

    # Partition glass wall & doorway
    x_gate = round(0.72 + rng.uniform(-0.12, 0.12), 3)
    y_gate = round(rng.uniform(-0.20, 0.20), 3)

    # Emancipation / Crusher Hazard Bar Gantry (always 1.66 m West of Glass Gate)
    x_hazard = round(x_gate - 1.66, 3)
    west_stage = [round(x_hazard - 0.94, 3), y_gate]
    east_stage = [round(x_hazard + 0.92, 3), y_gate]
    vault_entry = [round(x_gate + 0.68, 3), y_gate]

    hazard_spec = {
        "x": x_hazard,
        "y_center": y_gate,
        "period_s": round(rng.uniform(6.4, 7.1), 3),
        "init_closed_s": round(rng.uniform(5.2, 6.2), 3),
        "open_s": 2.50,
        "ramp_s": 0.45,
        "west_stage": west_stage,
        "east_stage": east_stage,
        "vault_entry": vault_entry,
    }

    # West Chamber: Cube A spawn pad, Super Button 1, Super Button 2, Robot Start
    b1_x = round(-2.78 + rng.uniform(-0.16, 0.16), 3)
    b1_y = round(y_sign * (1.28 + rng.uniform(-0.14, 0.16)), 3)
    b1_stand = [round(b1_x, 3), round(b1_y - y_sign * 0.58, 3)]
    b1_stand_yaw = round(math.pi / 2.0 if y_sign > 0 else -math.pi / 2.0, 4)

    b2_x = round(-2.78 + rng.uniform(-0.16, 0.16), 3)
    b2_y = round(-y_sign * (1.30 + rng.uniform(-0.14, 0.16)), 3)
    b2_stand = [round(b2_x, 3), round(b2_y + y_sign * 0.58, 3)]
    b2_stand_yaw = round(-math.pi / 2.0 if y_sign > 0 else math.pi / 2.0, 4)

    ca_x = round(-3.82 + rng.uniform(-0.16, 0.16), 3)
    ca_y = round(y_sign * (1.76 + rng.uniform(-0.16, 0.16)), 3)
    ca_yaw = round(rng.uniform(-0.18, 0.18), 4)
    ca_stand = [round(ca_x, 3), round(ca_y - y_sign * ARM_STAND_DIST, 3)]
    ca_stand_yaw = round(math.pi / 2.0 if y_sign > 0 else -math.pi / 2.0, 4)

    rob_x = round(-3.82 + rng.uniform(-0.14, 0.14), 3)
    rob_y = round(-y_sign * (1.55 + rng.uniform(-0.14, 0.16)), 3)
    rob_yaw = round(rng.uniform(-0.22, 0.22), 4)

    # Chamberlock Exit Door mounted on the North-West wall (always visible in main_cam)
    exit_x = round(-2.45 + rng.uniform(-0.25, 0.25), 3)
    exit_y = round(CHAMBER_HALF_Y - 0.04, 3)

    # East Containment Vault: Hinged Release Lever & Elevated Pedestal Dropper (Companion Cube B)
    lv_x = round(2.85 + rng.uniform(-0.24, 0.24), 3)
    lv_y = round(-y_sign * (1.36 + rng.uniform(-0.20, 0.20)), 3)
    lv_stand = [round(lv_x - 0.55, 3), lv_y]
    lv_stand_yaw = 0.0

    dr_x = round(3.22 + rng.uniform(-0.22, 0.22), 3)
    dr_y = round(y_sign * (1.38 + rng.uniform(-0.20, 0.20)), 3)
    dr_stand = [round(dr_x - 0.58, 3), dr_y]
    dr_stand_yaw = 0.0

    # Companion Cube B spawns elevated inside the closed Pedestal Dropper rails at z = DROPPER_RAIL_Z + 0.025
    cb_spawn_z = round(DROPPER_RAIL_Z + 0.026, 3)
    cb_yaw = 0.0

    # Subtle seeded lighting variation
    light_az = round(rng.uniform(-0.35, 0.35), 3)

    return {
        "seed": int(seed),
        "y_sign": int(y_sign),
        "chamber_half": [CHAMBER_HALF_X, CHAMBER_HALF_Y],
        "gate": {
            "x": x_gate,
            "y": y_gate,
            "half_opening_y": GATE_HALF_OPENING_Y,
            "stroke_y": GATE_STROKE_Y,
        },
        "hazard": hazard_spec,
        "robot_start": {
            "pos": [rob_x, rob_y],
            "yaw": rob_yaw,
        },
        "button_1": {
            "pos": [b1_x, b1_y],
            "stand": b1_stand,
            "stand_yaw": b1_stand_yaw,
        },
        "button_2": {
            "pos": [b2_x, b2_y],
            "stand": b2_stand,
            "stand_yaw": b2_stand_yaw,
        },
        "exit_door": {
            "pos": [exit_x, exit_y],
            "stroke_x": EXIT_DOOR_STROKE_X,
        },
        "lever": {
            "pos": [lv_x, lv_y],
            "stand": lv_stand,
            "stand_yaw": lv_stand_yaw,
            "swing_dir": float(y_sign),  # swings inward toward vault center along +/-Y
        },
        "dropper": {
            "pos": [dr_x, dr_y],
            "tray_z": DROPPER_TRAY_Z,
            "rail_z": DROPPER_RAIL_Z,
            "stand": dr_stand,
            "stand_yaw": dr_stand_yaw,
        },
        "cubes": [
            {
                "name": "cube_a",
                "kind": "storage",
                "mass": 2.20,
                "pos": [ca_x, ca_y, 0.002],
                "yaw": ca_yaw,
                "stand": ca_stand,
                "stand_yaw": ca_stand_yaw,
            },
            {
                "name": "cube_b",
                "kind": "companion",
                "mass": 2.20,
                "pos": [dr_x, dr_y, cb_spawn_z],
                "yaw": cb_yaw,
                "stand": dr_stand,
                "stand_yaw": dr_stand_yaw,
            },
        ],
        "light_azimuth": light_az,
    }


def static_obstacles(
    layout: dict,
    include_closed_gate: bool = False,
    include_buttons: bool = True,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """2D AABB list `((xmin, ymin), (xmax, ymax))` of static physical chamber obstacles."""
    obs: list[tuple[tuple[float, float], tuple[float, float]]] = []
    gx = float(layout["gate"]["x"])
    gy = float(layout["gate"]["y"])
    ghy = float(layout["gate"]["half_opening_y"])

    # North & South partition walls
    obs.append(((gx - 0.12, gy + ghy), (gx + 0.12, CHAMBER_HALF_Y)))
    obs.append(((gx - 0.12, -CHAMBER_HALF_Y), (gx + 0.12, gy - ghy)))
    if include_closed_gate:
        obs.append(((gx - 0.10, gy - ghy), (gx + 0.10, gy + ghy)))

    # Hinged Release Lever console
    lx, ly = layout["lever"]["pos"]
    obs.append(((lx - LEVER_CONSOLE_HALF, ly - LEVER_CONSOLE_HALF), (lx + LEVER_CONSOLE_HALF, ly + LEVER_CONSOLE_HALF)))

    # Pedestal Dropper frame (lower tray footprint)
    dx, dy = layout["dropper"]["pos"]
    obs.append(((dx - DROPPER_TRAY_HALF, dy - DROPPER_TRAY_HALF), (dx + DROPPER_TRAY_HALF, dy + DROPPER_TRAY_HALF)))

    if include_buttons:
        for key in ("button_1", "button_2"):
            bx, by = layout[key]["pos"]
            r = BUTTON_BASE_RADIUS
            obs.append(((bx - r, by - r), (bx + r, by + r)))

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
    """8-connected A* shortest path in the Aperture chamber with line-of-sight smoothing."""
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
            # Greedy line-of-sight smoothing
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

    obs_open = static_obstacles(layout, include_closed_gate=False, include_buttons=True)
    obs_closed = static_obstacles(layout, include_closed_gate=True, include_buttons=True)

    # Check all required standing poses are clear of walls & static obstacles
    ca = layout["cubes"][0]
    cb = layout["cubes"][1]
    stations = {
        "robot_start": tuple(layout["robot_start"]["pos"]),
        "cube_a_stand": tuple(ca["stand"]),
        "button_1_stand": tuple(layout["button_1"]["stand"]),
        "button_2_stand": tuple(layout["button_2"]["stand"]),
        "west_stage": tuple(layout["hazard"]["west_stage"]),
        "east_stage": tuple(layout["hazard"]["east_stage"]),
        "vault_entry": tuple(layout["hazard"]["vault_entry"]),
        "lever_stand": tuple(layout["lever"]["stand"]),
        "dropper_stand": tuple(layout["dropper"]["stand"]),
    }

    for name, pt in stations.items():
        if not _point_clear(pt, obs_open, 0.27):
            problems.append(f"{name} collides with wall or obstacle")

    # Check cube A does not overlap Button 1, Button 2, or robot start
    ca_xy = (ca["pos"][0], ca["pos"][1])
    for other_name, other_xy, min_d in [
        ("button_1", tuple(layout["button_1"]["pos"]), 0.62),
        ("button_2", tuple(layout["button_2"]["pos"]), 1.00),
        ("robot_start", stations["robot_start"], 0.90),
    ]:
        if math.hypot(ca_xy[0] - other_xy[0], ca_xy[1] - other_xy[1]) < min_d:
            problems.append(f"cube_a too close to {other_name}")

    # Check Button 1 and Button 2 separation
    b1_xy = tuple(layout["button_1"]["pos"])
    b2_xy = tuple(layout["button_2"]["pos"])
    if math.hypot(b1_xy[0] - b2_xy[0], b1_xy[1] - b2_xy[1]) < 1.80:
        problems.append("button_1 and button_2 too close")

    # Check Lever and Dropper separation in East Vault
    lv_xy = tuple(layout["lever"]["pos"])
    dr_xy = tuple(layout["dropper"]["pos"])
    if math.hypot(lv_xy[0] - dr_xy[0], lv_xy[1] - dr_xy[1]) < 1.80:
        problems.append("lever and dropper too close")

    # Verify closed glass security gate genuinely blocks West -> East passage
    if shortest_path_2d(stations["west_stage"], stations["lever_stand"], obs_closed, clearance=0.35) is not None:
        problems.append("closed glass security gate fails to block East Vault")

    # Verify open-gate A* paths exist for every leg of the winning plan
    legs = [
        ("start->cube_a", stations["robot_start"], stations["cube_a_stand"], ROBOT_CLEARANCE_FREE),
        ("cube_a->btn1", stations["cube_a_stand"], stations["button_1_stand"], ROBOT_CLEARANCE_LOADED),
        ("btn1->west_stage", stations["button_1_stand"], stations["west_stage"], ROBOT_CLEARANCE_FREE),
        ("west_stage->east_stage", stations["west_stage"], stations["east_stage"], ROBOT_CLEARANCE_FREE),
        ("east_stage->lever", stations["east_stage"], stations["lever_stand"], ROBOT_CLEARANCE_FREE),
        ("lever->dropper", stations["lever_stand"], stations["dropper_stand"], ROBOT_CLEARANCE_FREE),
        ("dropper->east_stage", stations["dropper_stand"], stations["east_stage"], ROBOT_CLEARANCE_LOADED),
        ("east_stage->west_stage", stations["east_stage"], stations["west_stage"], ROBOT_CLEARANCE_LOADED),
        ("west_stage->btn2", stations["west_stage"], stations["button_2_stand"], ROBOT_CLEARANCE_LOADED),
    ]
    total_m = 0.0
    for leg_name, p0, p1, clr in legs:
        path = shortest_path_2d(p0, p1, obs_open, clearance=clr)
        if path is None:
            problems.append(f"no path for {leg_name}")
        else:
            total_m += _path_len(path)

    # Check arm reach from every standing pose to its target
    for label, stand_xy, tgt_xy in [
        ("cube_a", stations["cube_a_stand"], ca_xy),
        ("button_1", stations["button_1_stand"], b1_xy),
        ("button_2", stations["button_2_stand"], b2_xy),
        ("lever", stations["lever_stand"], lv_xy),
        ("dropper", stations["dropper_stand"], dr_xy),
    ]:
        d = math.hypot(stand_xy[0] - tgt_xy[0], stand_xy[1] - tgt_xy[1])
        if not (0.48 <= d <= 0.64):
            problems.append(f"{label} stand reach {d:.2f} m out of [0.48, 0.64]")

    return {
        "y_sign": int(layout["y_sign"]),
        "gate_x_m": round(float(layout["gate"]["x"]), 3),
        "hazard_period_s": round(float(layout["hazard"]["period_s"]), 3),
        "win_route_m": round(total_m, 2),
        "btn1_to_btn2_m": round(math.hypot(b1_xy[0] - b2_xy[0], b1_xy[1] - b2_xy[1]), 2),
        "lever_to_dropper_m": round(math.hypot(lv_xy[0] - dr_xy[0], lv_xy[1] - dr_xy[1]), 2),
        "problems": problems,
        "layout": {
            "y_sign": layout["y_sign"],
            "gate": layout["gate"],
            "hazard": [layout["hazard"]["x"], layout["hazard"]["period_s"], layout["hazard"]["init_closed_s"]],
            "robot_start": layout["robot_start"],
            "button_1": layout["button_1"]["pos"],
            "button_2": layout["button_2"]["pos"],
            "lever": layout["lever"]["pos"],
            "dropper": layout["dropper"]["pos"],
            "cube_a": _round_list(ca["pos"]),
            "cube_b": _round_list(cb["pos"]),
        },
    }
