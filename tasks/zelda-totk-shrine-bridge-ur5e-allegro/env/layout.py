"""Deterministic seeded layout generator and programmatic fault checker.

Pure stdlib Python (no MuJoCo or NumPy imports) so scan_layouts.py and unit tests
run in Python 3.9+ without any third-party packages.
"""

import math
import random

GENERATOR_VERSION = 1

# Chamber horizontal bounds (meters, world frame)
NEAR_X_MIN, NEAR_X_MAX = -3.45, -1.12
FAR_X_MIN, FAR_X_MAX = 1.12, 3.45
CHAMBER_Y_MIN, CHAMBER_Y_MAX = -2.10, 2.10

# Bridge and robot geometry constants
BRIDGE_HALF_LEN = 1.08       # X in [-1.08, +1.08], 0.04 m total clearance inside [-1.12, +1.12] chasm
BRIDGE_LANE_HALF_W = 0.54    # 1.08 m unobstructed driving lane
BRIDGE_WING_EXTENT = 1.02    # lateral wing reach for anchor tray / bolt housing
ROBOT_HALF_W = 0.24          # 0.48 m x 0.48 m mobile base
ROBOT_MIN_REACH = 0.34       # comfortable horizontal Panda reach range from base center
ROBOT_MAX_REACH = 0.68
DRIVE_SPEED_EST = 0.45       # conservative average speed for time-budget estimation
MANIP_OVERHEAD_S = 14.0      # conservative per-object pick + place + settle time
BOLT_OVERHEAD_S = 10.0
SWITCH_OVERHEAD_S = 8.0


def _r3(value):
    return round(float(value), 3)


def _find_standing_pose(target_xy, x_bounds, y_bounds, obstacles, preferred_angles=None):
    """Find a collision-free standing (x, y) on a terrace within Panda reach of target_xy."""
    tx, ty = target_xy
    angles = preferred_angles or [i * (math.pi / 8.0) for i in range(16)]
    for radius in (0.50, 0.56, 0.44, 0.62, 0.40):
        for ang in angles:
            sx = tx + radius * math.cos(ang)
            sy = ty + radius * math.sin(ang)
            if not (x_bounds[0] + ROBOT_HALF_W + 0.08 <= sx <= x_bounds[1] - ROBOT_HALF_W - 0.08):
                continue
            if not (y_bounds[0] + ROBOT_HALF_W + 0.08 <= sy <= y_bounds[1] - ROBOT_HALF_W - 0.08):
                continue
            if all(math.hypot(sx - ox, sy - oy) >= min_d for ox, oy, min_d in obstacles):
                return (_r3(sx), _r3(sy))
    return None


def generate_layout(seed):
    """Build a deterministic, fully specified shrine layout from an integer seed."""
    rng = random.Random(int(seed) * 7919 + 104729)
    bolt_side = rng.choice((-1, 1))
    tray_side = -bolt_side
    bridge_y = _r3(rng.uniform(-0.20, 0.20))

    # Anchor tray slots on the near-bridge lateral wing (X in [-1.06, -0.50])
    tray_y = _r3(bridge_y + 0.78 * tray_side)
    tray_slots = [
        (_r3(-0.92), tray_y),
        (_r3(-0.64), tray_y),
    ]

    # Locking bolt push point on the near chasm side pier (X = -0.82, outside bridge lane)
    bolt_housing_xy = (_r3(-0.82), _r3(bridge_y + 0.96 * bolt_side))
    bolt_push_xy = (_r3(-0.82), _r3(bridge_y + 0.96 * bolt_side))

    # Robot start pose on the near terrace (centered in front of bridge corridor)
    robot_x = _r3(rng.uniform(-2.22, -1.86))
    robot_y = _r3(bridge_y + rng.uniform(-0.32, 0.32))
    robot_yaw = _r3(rng.uniform(-0.35, 0.35))

    # Reserve functional standing zones (robot start, bridge gate, anchor tray approach, bolt push spot)
    bolt_stand_y = max(CHAMBER_Y_MIN + ROBOT_HALF_W + 0.08, min(CHAMBER_Y_MAX - ROBOT_HALF_W - 0.08, bridge_y + 1.10 * bolt_side))
    placed_near = [
        (robot_x, robot_y, 0.72),
        (-1.42, bridge_y, 0.65),
        (-1.42, tray_y, 0.72),
        (-1.42, bolt_stand_y, 0.76),
    ]
    counterweights = {}
    cw_zones = [
        (-3.08, -2.50, 0.72 * tray_side, 1.56 * tray_side),
        (-2.46, -1.94, 0.96 * tray_side, 1.58 * tray_side),
    ]
    for idx, (x0, x1, ya, yb) in enumerate(cw_zones):
        y_lo, y_hi = min(ya, yb), max(ya, yb)
        y_lo = max(y_lo, CHAMBER_Y_MIN + 0.42)
        y_hi = min(y_hi, CHAMBER_Y_MAX - 0.42)
        chosen = None
        for attempt in range(280):
            if attempt < 180:
                cx = _r3(rng.uniform(x0, x1))
                cy = _r3(rng.uniform(y_lo, y_hi))
            else:
                cx = _r3(rng.uniform(-3.12, -1.94))
                cy = _r3(rng.uniform(CHAMBER_Y_MIN + 0.42, CHAMBER_Y_MAX - 0.42))
            if all(math.hypot(cx - ox, cy - oy) >= md for ox, oy, md in placed_near):
                chosen = (cx, cy)
                break
        if chosen is None:
            raise RuntimeError(f"failed to place counterweight cw_{idx} for seed {seed}")
        counterweights[f"cw_{idx}"] = {
            "pos": [chosen[0], chosen[1], 0.0],
            "yaw": 0.0,
            "mass": 2.0,
        }
        placed_near.append((chosen[0], chosen[1], 0.58))

    # Spawn 3 luminous shrine energy orbs on carved stone cradles on the near terrace
    orb_zones = [
        (-3.08, -2.52, 0.68 * bolt_side, 1.56 * bolt_side),
        (-2.48, -1.96, 1.00 * bolt_side, 1.58 * bolt_side),
        (-3.14, -2.74, -0.56, 0.56),
    ]
    rng.shuffle(orb_zones)
    orbs = {}
    for idx, (x0, x1, ya, yb) in enumerate(orb_zones):
        y_lo, y_hi = min(ya, yb), max(ya, yb)
        y_lo = max(y_lo, CHAMBER_Y_MIN + 0.40)
        y_hi = min(y_hi, CHAMBER_Y_MAX - 0.40)
        chosen = None
        for attempt in range(280):
            if attempt < 180:
                ox = _r3(rng.uniform(x0, x1))
                oy = _r3(rng.uniform(y_lo, y_hi))
            else:
                ox = _r3(rng.uniform(-3.14, -1.94))
                oy = _r3(rng.uniform(CHAMBER_Y_MIN + 0.40, CHAMBER_Y_MAX - 0.40))
            if all(math.hypot(ox - px, oy - py) >= md for px, py, md in placed_near):
                chosen = (ox, oy)
                break
        if chosen is None:
            raise RuntimeError(f"failed to place orb_{idx} for seed {seed}")
        orbs[f"orb_{idx}"] = {
            "pos": [chosen[0], chosen[1], 0.0],
            "yaw": 0.0,
            "mass": 0.75,
        }
        placed_near.append((chosen[0], chosen[1], 0.54))

    # Far altar: 3 recessed brass-rimmed orb sockets + 1 pedestal pressure switch
    socket_offsets = [
        (_r3(rng.uniform(1.86, 2.16)), _r3(bridge_y - rng.uniform(0.80, 1.02))),
        (_r3(rng.uniform(1.86, 2.16)), _r3(bridge_y + rng.uniform(0.80, 1.02))),
        (_r3(rng.uniform(2.14, 2.38)), _r3(bridge_y + rng.uniform(-0.20, 0.20))),
    ]
    order = [0, 1, 2]
    rng.shuffle(order)
    sockets = {}
    for idx, slot_idx in enumerate(order):
        sx, sy = socket_offsets[slot_idx]
        sy = _r3(max(CHAMBER_Y_MIN + 0.42, min(CHAMBER_Y_MAX - 0.42, sy)))
        sockets[f"socket_{idx}"] = [sx, sy, 0.0]

    pedestal_x = _r3(rng.uniform(2.96, 3.14))
    pedestal_y = _r3(bridge_y + rng.uniform(-0.22, 0.22))

    key_azimuth_deg = _r3(rng.uniform(-16.0, 16.0))

    return {
        "generator_version": GENERATOR_VERSION,
        "seed": int(seed),
        "bolt_side": int(bolt_side),
        "tray_side": int(tray_side),
        "bridge_y": bridge_y,
        "bridge_lane_width_m": _r3(2.0 * BRIDGE_LANE_HALF_W),
        "tray_slots": [[s[0], s[1]] for s in tray_slots],
        "bolt_housing": [bolt_housing_xy[0], bolt_housing_xy[1]],
        "robot_start": [robot_x, robot_y, robot_yaw],
        "counterweights": counterweights,
        "orbs": orbs,
        "sockets": sockets,
        "pedestal": [pedestal_x, pedestal_y],
        "key_azimuth_deg": key_azimuth_deg,
    }


def estimate_route(layout):
    """Estimate total path distance (m) and conservative winning duration (s) without physics."""
    rx, ry, _ = layout["robot_start"]
    by = layout["bridge_y"]
    near_gate = (-1.45, by)
    far_gate = (1.45, by)

    dist = 0.0
    cur = (rx, ry)

    def walk(pt):
        nonlocal dist, cur
        dist += math.hypot(pt[0] - cur[0], pt[1] - cur[1])
        cur = pt

    # 1. Place both counterweights on anchor tray
    for idx, name in enumerate(sorted(layout["counterweights"])):
        cw = layout["counterweights"][name]["pos"]
        walk((cw[0], cw[1]))
        slot = layout["tray_slots"][idx]
        walk((slot[0] - 0.50, slot[1]))

    # 2. Push locking bolt
    bh = layout["bolt_housing"]
    walk((bh[0] - 0.56, bh[1]))

    # 3. Carry all 3 orbs across bridge into far sockets
    socket_names = sorted(layout["sockets"])
    for idx, name in enumerate(sorted(layout["orbs"])):
        orb = layout["orbs"][name]["pos"]
        walk((orb[0], orb[1]))
        walk(near_gate)
        walk(far_gate)
        sock = layout["sockets"][socket_names[idx]]
        walk((sock[0] - 0.48, sock[1]))
        if idx < len(layout["orbs"]) - 1:
            walk(far_gate)
            walk(near_gate)

    # 4. Press pedestal switch
    ped = layout["pedestal"]
    walk((ped[0] - 0.48, ped[1]))

    est_s = (
        dist / DRIVE_SPEED_EST
        + (len(layout["counterweights"]) + len(layout["orbs"])) * MANIP_OVERHEAD_S
        + BOLT_OVERHEAD_S
        + SWITCH_OVERHEAD_S
    )
    return _r3(dist), _r3(est_s)


def faults(layout, time_limit_s=270.0):
    """Return a list of named geometric or task-solvability problems for a layout."""
    issues = []
    by = layout["bridge_y"]
    lane_w = layout.get("bridge_lane_width_m", 2.0 * BRIDGE_LANE_HALF_W)
    if lane_w < 2.0 * ROBOT_HALF_W + 0.30:
        issues.append("corridor_too_narrow")

    if by - BRIDGE_WING_EXTENT < CHAMBER_Y_MIN or by + BRIDGE_WING_EXTENT > CHAMBER_Y_MAX:
        issues.append("bridge_out_of_bounds")

    rx, ry, _ = layout["robot_start"]
    if not (NEAR_X_MIN + ROBOT_HALF_W + 0.05 <= rx <= NEAR_X_MAX - ROBOT_HALF_W - 0.15):
        issues.append("robot_out_of_bounds")
    elif not (CHAMBER_Y_MIN + ROBOT_HALF_W + 0.05 <= ry <= CHAMBER_Y_MAX - ROBOT_HALF_W - 0.05):
        issues.append("robot_out_of_bounds")

    cws = layout.get("counterweights", {})
    orbs = layout.get("orbs", {})
    sockets = layout.get("sockets", {})
    if len(cws) < 2 or len(layout.get("tray_slots", [])) < 2:
        issues.append("insufficient_counterweights")
    if len(orbs) < 3 or len(sockets) < 3:
        issues.append("insufficient_orbs")

    # Near-terrace objects: bounds & overlap checks
    near_items = [("robot", (rx, ry), 0.32)]
    for name, info in sorted(cws.items()):
        x, y, z = info["pos"]
        if z < -0.01 or z > 0.05 or not (NEAR_X_MIN + 0.20 <= x <= NEAR_X_MAX - 0.25) or not (CHAMBER_Y_MIN + 0.22 <= y <= CHAMBER_Y_MAX - 0.22):
            issues.append(f"out_of_bounds:{name}")
        near_items.append((name, (x, y), 0.18))
    for name, info in sorted(orbs.items()):
        x, y, z = info["pos"]
        if z < -0.01 or z > 0.05 or not (NEAR_X_MIN + 0.20 <= x <= NEAR_X_MAX - 0.25) or not (CHAMBER_Y_MIN + 0.22 <= y <= CHAMBER_Y_MAX - 0.22):
            issues.append(f"out_of_bounds:{name}")
        near_items.append((name, (x, y), 0.16))

    for i in range(len(near_items)):
        n1, p1, r1 = near_items[i]
        for j in range(i + 1, len(near_items)):
            n2, p2, r2 = near_items[j]
            if math.hypot(p1[0] - p2[0], p1[1] - p2[1]) < r1 + r2 + 0.04:
                issues.append(f"object_overlap:{n1}:{n2}")

    # Far-terrace targets: bounds & overlap checks
    far_items = []
    for name, pos in sorted(sockets.items()):
        x, y, z = pos
        if not (FAR_X_MIN + 0.25 <= x <= FAR_X_MAX - 0.22) or not (CHAMBER_Y_MIN + 0.25 <= y <= CHAMBER_Y_MAX - 0.25):
            issues.append(f"out_of_bounds:{name}")
        far_items.append((name, (x, y), 0.18))
    px, py = layout["pedestal"]
    if not (FAR_X_MIN + 0.30 <= px <= FAR_X_MAX - 0.22) or not (CHAMBER_Y_MIN + 0.28 <= py <= CHAMBER_Y_MAX - 0.28):
        issues.append("out_of_bounds:pedestal")
    far_items.append(("pedestal", (px, py), 0.22))

    for i in range(len(far_items)):
        n1, p1, r1 = far_items[i]
        for j in range(i + 1, len(far_items)):
            n2, p2, r2 = far_items[j]
            if math.hypot(p1[0] - p2[0], p1[1] - p2[1]) < r1 + r2 + 0.06:
                issues.append(f"object_overlap:{n1}:{n2}")

    # Reachability checks: every near object needs a collision-free standing pose on the near terrace
    near_bounds = ((NEAR_X_MIN, NEAR_X_MAX), (CHAMBER_Y_MIN, CHAMBER_Y_MAX))
    for name, info in sorted(cws.items()):
        x, y, _ = info["pos"]
        obs = [(p[0], p[1], r + ROBOT_HALF_W + 0.03) for n, p, r in near_items if n not in (name, "robot")]
        if _find_standing_pose((x, y), *near_bounds, obs) is None:
            issues.append(f"unreachable_near_object:{name}")
    for name, info in sorted(orbs.items()):
        x, y, _ = info["pos"]
        obs = [(p[0], p[1], r + ROBOT_HALF_W + 0.03) for n, p, r in near_items if n not in (name, "robot")]
        if _find_standing_pose((x, y), *near_bounds, obs) is None:
            issues.append(f"unreachable_near_object:{name}")

    # Anchor tray slots & bolt must be reachable and their standing zones clear of movable objects
    tray_y = layout["tray_slots"][0][1]
    bolt_stand_y = max(CHAMBER_Y_MIN + ROBOT_HALF_W + 0.08, min(CHAMBER_Y_MAX - ROBOT_HALF_W - 0.08, by + 1.10 * layout["bolt_side"]))
    work_zones = [
        ("bridge_gate", (-1.42, by), 0.54),
        ("tray_approach", (-1.42, tray_y), 0.58),
        ("bolt_approach", (-1.42, bolt_stand_y), 0.62),
    ]
    for zname, zxy, zrad in work_zones:
        for name, p, _ in near_items:
            if name == "robot":
                continue
            if math.hypot(p[0] - zxy[0], p[1] - zxy[1]) < zrad:
                issues.append(f"blocks_{zname}:{name}")

    for idx, slot in enumerate(layout.get("tray_slots", [])):
        if abs(slot[0] - (NEAR_X_MAX - ROBOT_HALF_W - 0.08)) > ROBOT_MAX_REACH + 0.14:
            issues.append(f"unreachable_tray_slot:{idx}")
    bh = layout["bolt_housing"]
    if abs(bh[0] - (NEAR_X_MAX - ROBOT_HALF_W - 0.08)) > ROBOT_MAX_REACH:
        issues.append("unreachable_lock_bolt")

    # Far targets reachability (sockets + pedestal)
    far_bounds = ((FAR_X_MIN, FAR_X_MAX), (CHAMBER_Y_MIN, CHAMBER_Y_MAX))
    for name, pos in sorted(sockets.items()):
        obs = [(p[0], p[1], r + ROBOT_HALF_W + 0.02) for n, p, r in far_items if n != name]
        if _find_standing_pose((pos[0], pos[1]), *far_bounds, obs) is None:
            issues.append(f"unreachable_far_target:{name}")
    obs_ped = [(p[0], p[1], r + ROBOT_HALF_W + 0.02) for n, p, r in far_items if n != "pedestal"]
    if _find_standing_pose((px, py), *far_bounds, obs_ped) is None:
        issues.append("unreachable_far_target:pedestal")

    _, est_s = estimate_route(layout)
    if est_s > 0.90 * time_limit_s:
        issues.append("time_budget_insufficient")

    return issues


def describe_layout(seed, time_limit_s=270.0):
    """Summary dict returned by env.trial.describe(seed) for scan_layouts.py."""
    layout = generate_layout(seed)
    way_m, est_s = estimate_route(layout)
    problems = faults(layout, time_limit_s=time_limit_s)
    return {
        "way_m": way_m,
        "est_win_s": est_s,
        "bridge_y_m": layout["bridge_y"],
        "bolt_side": layout["bolt_side"],
        "problems": problems,
        "layout": layout,
    }
