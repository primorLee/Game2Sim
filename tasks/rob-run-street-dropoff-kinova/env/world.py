"""The street block of one seed, in numbers, without a simulator.

A seed changes which five of the six goods slots carry crates, which five of the six
drop-off slots are used, and the phase of the officer's patrol. Everything else is
fixed, so the same seed gives the same start on every computer.
"""

import hashlib
import math

CRATES = 5
RACK_Y = -3.35  # goods table, along the shop wall
DROP_Y = -3.35  # drop-off table, along the shop wall
SLOT_OFFSETS = (-0.30, -0.18, -0.06, 0.06, 0.18, 0.30)  # six slots on each table, along x (0.10 m clear of the table edge)
RACK_X = 3.20
DROP_X = 10.65
PALLET_TOP = 0.30
DROP_FLOOR = 0.0
CRATE_HALF = (0.02, 0.05, 0.03)  # 4 x 10 x 6 cm crate
CRATE_REST_Z = PALLET_TOP + CRATE_HALF[2]  # 0.33 on either table
DROP_REST_Z = PALLET_TOP + CRATE_HALF[2]
DROP_ZONE = (DROP_X - 0.44, DROP_X + 0.44, DROP_Y - 0.36, DROP_Y + 0.36, 0.28, 0.50)

STAND_Y = -2.68  # the robot stands on the lane side of a table, facing -y (clear of the table edge when it turns)
WAIT_X = (4.95, 9.05)  # waiting spots outside the exposed lane
WAIT_Y = -2.40
ROBOT_START = (2.55, -2.40, 0.0)  # x, y, yaw
# actions added on top of the game rules (own counterparts of ROB RUN's shop doors and sell points)
GATE_X = 9.60  # the yard gate between the exposed lane and the drop-off bay
GATE_OPEN_RAD = 0.40  # |hinge angle| that counts as the gate being pushed open
BELL = (10.65, -3.10, 0.328)  # top of the counter bell: x, y, cap top height
BELL_DEPTH = 0.004  # the button sink (m) that counts as a press


PATROL_X = 7.0
PATROL_BOTTOM = -0.6
PATROL_TOP = 2.2
PATROL_SPEED = 0.35  # m/s
PAUSE_S = 2.0  # at each end, including the 0.8 s turn
TURN_S = 0.8
PERIOD_S = 2.0 * ((PATROL_TOP - PATROL_BOTTOM) / PATROL_SPEED + PAUSE_S)  # 20.0 s

CONE_RANGE = 4.2  # m
CONE_HALF_DEG = 25.0
NOTICED_S = 1.0  # s of continuous sight before the attempt is busted
SAFETY_CAP_S = 1200.0  # own choice, not a rule of the game
ROBOT_SPEED = 0.46  # m/s, about the drive limit


def _draw(seed, salt, count, k):
    """k distinct indices in [0, count), from the seed alone."""
    pool, out = list(range(count)), []
    for i in range(k):
        h = hashlib.sha256(f"{seed}:{salt}:{i}".encode()).digest()
        out.append(pool.pop(int.from_bytes(h[:8], "big") % len(pool)))
    return sorted(out)


def layout(seed):
    """The start of one seed: slots, crate poses, patrol phase, robot pose."""
    rack = _draw(seed, "rack", len(SLOT_OFFSETS), CRATES)
    drop = _draw(seed, "drop", len(SLOT_OFFSETS), CRATES)
    h = hashlib.sha256(f"{seed}:phase".encode()).digest()
    phase = round(int.from_bytes(h[:8], "big") % int(PERIOD_S * 1000) / 1000.0, 3)
    crates = {}
    for i in range(CRATES):
        crates[f"crate{i}"] = (RACK_X + SLOT_OFFSETS[rack[i]], RACK_Y, CRATE_REST_Z + 0.002)
    return {
        "seed": seed,
        "rack_x": [round(RACK_X + SLOT_OFFSETS[i], 3) for i in rack],
        "drop_x": [round(DROP_X + SLOT_OFFSETS[i], 3) for i in drop],
        "crates": crates,
        "officer_phase": phase,
        "robot_start": list(ROBOT_START),
    }


def patrol(phase, t):
    """Officer state at time t for a patrol that starts at cycle time `phase`.

    Returns (y, angle_rad). The officer walks between PATROL_BOTTOM and PATROL_TOP.
    angle is the facing direction in the xy plane: +90 deg = +y (walking up),
    -90 deg = -y (walking down); the turn passes through 0 deg (facing +x).
    """
    u = (t + phase) % PERIOD_S
    walk_s = (PATROL_TOP - PATROL_BOTTOM) / PATROL_SPEED  # 8.0 s
    if u < walk_s:  # walking up, facing +y
        return PATROL_BOTTOM + PATROL_SPEED * u, math.pi / 2
    u -= walk_s
    if u < PAUSE_S:  # at the top: turn from +y to -y during the first TURN_S
        return PATROL_TOP, _turn_angle(u, math.pi / 2, -math.pi / 2)
    u -= PAUSE_S
    if u < walk_s:  # walking down, facing -y
        return PATROL_TOP - PATROL_SPEED * u, -math.pi / 2
    u -= walk_s
    return PATROL_BOTTOM, _turn_angle(u, -math.pi / 2, math.pi / 2)


def _turn_angle(u, a0, a1):
    """Turn from a0 to a1 over TURN_S seconds through 0, then hold a1."""
    if u >= TURN_S:
        return a1
    f = u / TURN_S
    return a0 * (1.0 - f)


def patrol_phase_kind(phase, t):
    """'up' while walking up, 'down' while walking down, 'turn' during a turn, 'pause' facing an end."""
    u = (t + phase) % PERIOD_S
    walk_s = (PATROL_TOP - PATROL_BOTTOM) / PATROL_SPEED
    if u < walk_s:
        return "up"
    u -= walk_s
    if u < PAUSE_S:
        return "turn" if u < TURN_S else "pause_top"
    u -= PAUSE_S
    if u < walk_s:
        return "down"
    u -= walk_s
    return "turn" if u < TURN_S else "pause_bottom"


def describe(seed):
    """The layout in numbers for scan_layouts.py: reach, ways, timing, and what is wrong."""
    lay = layout(seed)
    way = 0.0
    for i in range(CRATES):
        sx, dx = lay["rack_x"][i], lay["drop_x"][i]
        out = (math.dist((sx, STAND_Y), (WAIT_X[0], WAIT_Y))
               + math.dist((WAIT_X[0], WAIT_Y), (WAIT_X[1], WAIT_Y))
               + math.dist((WAIT_X[1], WAIT_Y), (dx, STAND_Y)))
        back = (math.dist((dx, STAND_Y), (WAIT_X[1], WAIT_Y))
                + math.dist((WAIT_X[1], WAIT_Y), (WAIT_X[0], WAIT_Y))
                + math.dist((WAIT_X[0], WAIT_Y), (sx, STAND_Y)))
        way += out + back
    tan = math.tan(math.radians(CONE_HALF_DEG))
    covered = 0.0
    for k in range(1, 200):
        dy = CONE_RANGE * k / 200.0
        covered = max(covered, min(tan * dy, math.sqrt(max(0.0, CONE_RANGE ** 2 - dy ** 2))))
    cross_s = (WAIT_X[1] - WAIT_X[0]) / ROBOT_SPEED
    window_s = (PATROL_TOP - PATROL_BOTTOM) / PATROL_SPEED + PAUSE_S  # walk away + pause
    arm_s = 26.0  # approach, close, lift, place, stow per crate
    wait_s = 5.0 * PERIOD_S / 2.0  # five crossings, half a period of waiting on average
    seconds = round(way / ROBOT_SPEED + 5 * arm_s + wait_s, 1)
    problems = []
    if covered + 0.10 > min(abs(WAIT_X[0] - PATROL_X), abs(WAIT_X[1] - PATROL_X)):
        problems.append("the waiting spots are inside the officer's view of the lane")
    if cross_s + 0.6 > window_s:
        problems.append("the exposed lane is too wide to cross while the officer walks away")
    for i in range(CRATES):
        if not (DROP_X - 0.42 < lay["drop_x"][i] < DROP_X + 0.42):
            problems.append(f"drop slot {i} is off the table")
        if not (RACK_X - 0.42 < lay["rack_x"][i] < RACK_X + 0.42):
            problems.append(f"rack slot {i} is off the table")
    return {
        "objects": CRATES,
        "way_m": round(way, 1),
        "seconds_to_win": seconds,
        "covered_half_m": round(covered, 2),
        "cross_s": round(cross_s, 1),
        "window_s": round(window_s, 1),
        "problems": problems,
        "layout": lay,
    }

