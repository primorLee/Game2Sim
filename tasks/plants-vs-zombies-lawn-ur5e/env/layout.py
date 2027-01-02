"""The backyard in numbers: the house, the patio, the five lanes of the lawn, the potting bench, and where the robot stands.
No simulator needed.

x points east, away from the house, y north, z up. Lengths in metres, times in seconds, angles in radians.

    house wall     x = 0, the back of the house, to the west
    potting bench  against the house wall: five potted shooter plants and the sun collector (a push button)
    patio          paved, from the house to x = 2.6, where the robot drives
    lawn           from x = 2.6 to 11.6: five lanes of 1 m, nine columns of 1 m, as the lawn of a day level
                   has five rows and nine columns (RULES.md, S1)
    planters       the house-end cell (column 1) of each lane is a raised planter of 0.90 m, so that the arm
                   reaches it. The robot plants there (own simplification, RULES.md, O1)
    fence          at the far end of the lawn, where the attackers come in

plan(seed) sets which lane's attacker reaches the house first (the threat order), when each one comes in,
and where the pots stand on the bench. The attackers all walk at the same speed, as basic zombies do, so the
one closest to the house is also the one that arrives first.
"""

import math
import random

WORK_Z = 0.90                    # top of the bench and of the planters (own choice, a waist-high raised bed)
DEPTH = 0.60                     # depth of the bench and of a planter
BENCH = (0.0, DEPTH, 1.85, 4.15)             # x0, x1, y0, y1 of the potting bench against the house wall
PATIO_X = 2.60                               # where the patio ends and the lawn begins
LANES = 5
COLUMNS = 9
LANE_W = 1.0                                 # m, the width of a lane and the length of a cell (own scale)
LANE_Y = [1.0 + LANE_W * k for k in range(LANES)]   # lane 1 in the south, lane 5 in the north
LAWN = (PATIO_X, PATIO_X + COLUMNS * LANE_W, LANE_Y[0] - LANE_W / 2, LANE_Y[-1] + LANE_W / 2)
PLANTER_HALF_Y = 0.40
PLANTERS = [(PATIO_X, PATIO_X + DEPTH, y - PLANTER_HALF_Y, y + PLANTER_HALF_Y) for y in LANE_Y]
YARD = (-0.3, 12.6, -0.6, 6.6)               # inside of the fence and the house wall

INSET = 0.15                     # m from the front edge of the bench or a planter to what the arm reaches
STAND_OFF = 0.58                 # m from the front edge to the centre of the base. Base half length 0.48
BACK_OUT = 0.40                  # m the base backs away before it turns
CELL = [(PATIO_X + INSET, y) for y in LANE_Y]   # the planting spot of column 1 of each lane
CELL_HALF = 0.10                 # m: a pot whose centre is this close to the spot, in x and y, is in the cell

BENCH_X = DEPTH - INSET          # x of what stands on the bench
POT_SLOTS = [2.20, 2.50, 2.80, 3.10, 3.40]     # y of the five pots, south to north
SUN = (BENCH_X, 3.80)            # x, y of the sun collector on the bench
BUTTON = (0.030, 0.012, 0.010)   # radius of the cap, half its height, and its travel
BUTTON_TOP = WORK_Z + BUTTON[2] + 2 * BUTTON[1] + 0.001

# the potted shooter plant, in its own frame with the origin at the foot of the pot. The robot grips the bar of a
# wire carrier on top, which runs along x. The sizes are own choice, a small nursery pot of 11 cm
POT_R, POT_H = 0.055, 0.10
HANDLE_TOP = 0.242               # top of the carrier bar above the foot of the pot
BAR = (0.064, 0.008, 0.007)      # half sizes of the bar: it is 16 mm thick across the fingers
POT_MASS = 0.45                  # kg, pot, soil, plant, and carrier

START = (BENCH[1] + STAND_OFF, SUN[1], math.pi)   # the robot begins at the sun collector, facing the bench

# the attackers: all at the speed of a basic zombie, 4.7 s per cell in the game, times the factor of time
TIME_FACTOR = 2.0                # own: all times of the game are doubled, a robot plants slower than a mouse click
WALK_S = COLUMNS * 4.7 * TIME_FACTOR   # 84.6 s from the fence to the house end of a lane
ENTRY_X = LAWN[1]                # where an attacker comes onto the lawn
STOP_X = PATIO_X + DEPTH + 0.15  # where it is drawn when it reaches the house end of the lane
DEFEAT_S = 10 * 1.425 * TIME_FACTOR    # 28.5 s of fire: ten peas, one every 1.425 s, times the factor

# the timing model of one planting cycle, for the level designer in plan(). The times of the arm are measured
# from trials of the winning plan (NOTES.md). The plans themselves never read this
PRESS_S = 4.6                    # press the collector, with the tuck after it
PRESS_EVENT_S = 2.46             # from the start of the press to the pressed event
PICK_S = 5.56                    # pick a pot and bring it in to carry
PLACE_S = 5.5                    # place a pot, until the planted event
AFTER_PLACE_S = 2.4              # lift and tuck after the planted event
SETTLE_S = 0.3                   # the base settles after each drive
START_SUN, SUN_VALUE, SUN_EVERY_S, COST = 50, 25, 10.0, 100   # as in env/rules.py
MARGIN = (8.0, 18.0)             # s: an attacker comes this much later than the shooter of the winning plan needs


def move_time(dist, turn, v=0.8, a=0.5, w=0.8, aw=1.0):
    """Time of a smooth move of `dist` metres and `turn` radians, within the limits of speed and acceleration."""
    def one(d, vmax, amax):
        if d <= 0:
            return 0.0
        # the smooth profile of skills._drive_to has peak speed 1.875 d / T and peak acceleration 5.77 d / T^2
        return max(1.875 * d / vmax, math.sqrt(5.7735 * d / amax))
    return max(one(dist, v, a), one(abs(turn), w, aw), 0.05)


# --- where the robot stands ---
def stand_bench(y):
    return (BENCH[1] + STAND_OFF, y, math.pi)


def stand_lane(lane):
    """lane is 1 to 5."""
    return (PATIO_X - STAND_OFF, LANE_Y[lane - 1], 0.0)


def backed(pose):
    x, y, yaw = pose
    return (x - BACK_OUT * math.cos(yaw), y - BACK_OUT * math.sin(yaw), yaw)


def same_station(a, b):
    return abs(((a[2] - b[2]) + math.pi) % (2 * math.pi) - math.pi) < 1e-6 and abs(a[0] - b[0]) < 1e-6


def route(start, goal):
    """Along the bench it slides sideways. Else it backs out, turns while it crosses the patio, and drives in."""
    if same_station(start, goal):
        return [goal]
    return [backed(start), backed(goal), goal]


def route_time(start, goal):
    here, total = tuple(start), 0.0
    for g in route(start, goal):
        total += move_time(math.hypot(g[0] - here[0], g[1] - here[1]), ((g[2] - here[2]) + math.pi) % (2 * math.pi) - math.pi)
        here = g
    return total + SETTLE_S


def plant_times(order, slots=None, pay=True):
    """The timing model: when the plan that plants `order` (lanes 1 to 5) makes each planted event, and when it
    chooses each lane (right after it lifted the pot). One cycle: drive to the collector, wait until 100 sun can
    be had, press, drive to the next pot, pick it, drive to the lane, place it."""
    slots = slots or POT_SLOTS
    pose, t = START, 0.0
    bank, taken = START_SUN, 0
    planted, chosen = [], []
    for k, lane in enumerate(order):
        if pay:
            sun = stand_bench(SUN[1])
            t += route_time(pose, sun) if pose != sun else 0.0
            while bank + SUN_VALUE * int((t + 1e-9) // SUN_EVERY_S) - taken < COST:
                t = (int((t + 1e-9) // SUN_EVERY_S) + 1) * SUN_EVERY_S
            fallen = SUN_VALUE * int((t + PRESS_EVENT_S + 1e-9) // SUN_EVERY_S)
            bank += fallen - taken
            taken = fallen
            t += PRESS_S
            pose = sun
        pot = stand_bench(slots[k])
        t += route_time(pose, pot) + PICK_S
        chosen.append(t)
        goal = stand_lane(lane)
        t += route_time(pot, goal) + PLACE_S
        planted.append(t)
        bank -= COST
        t += AFTER_PLACE_S
        pose = goal
    return planted, chosen


def plan(seed):
    """One level: the threat order, the time each attacker comes in, and the pots on the bench.

    The threat order is a shuffle of the five lanes that is never 1, 2, 3, 4, 5. The attacker of rank r (the
    r-th to arrive) arrives at the house MARGIN after the winning plan's shooter in its lane would have defeated
    it. The design is checked here with the timing model: the plan in threat order has MARGIN to spare in every
    lane, and the plan in lane order misses at least one lane by more than 10 s.
    """
    rng = random.Random(seed)
    for _ in range(1000):
        order = list(range(1, LANES + 1))
        while order == sorted(order):
            rng.shuffle(order)
        slots = [round(y + rng.uniform(-0.01, 0.01), 4) for y in POT_SLOTS]
        planted, chosen = plant_times(order, slots)
        arrive = {}
        for r, lane in enumerate(order):
            arrive[lane] = round(planted[r] + DEFEAT_S + rng.uniform(*MARGIN), 2)
        entry = {lane: round(arrive[lane] - WALK_S, 2) for lane in arrive}
        # every attacker the winning plan chooses has to be on the lawn by then, with 3 s to spare
        seen = all(entry[lane] <= chosen[r] - 3.0 for r, lane in enumerate(order))
        fixed, _ = plant_times(sorted(order), slots)
        late = max(fixed[lane - 1] + DEFEAT_S - arrive[lane] for lane in arrive)
        if seen and late > 10.0:
            break
    else:
        raise RuntimeError(f"no level found for seed {seed}")
    pots = [{"name": f"pot{k}", "x": round(BENCH_X + rng.uniform(-0.01, 0.01), 4), "y": slots[k]} for k in range(LANES)]
    return {"seed": seed, "threat_order": order, "entry_s": entry, "arrive_s": arrive, "pots": pots}


# --- what takes space on the floor, for the base ---
def boxes():
    out = {"bench": BENCH, "house wall": (-0.3, 0.0, -0.6, 6.6)}
    for k, p in enumerate(PLANTERS, start=1):
        out[f"planter {k}"] = p
    return out


BASE_HALF = (0.48, 0.395)


def base_corners(x, y, yaw, margin=0.0):
    c, s = math.cos(yaw), math.sin(yaw)
    hx, hy = BASE_HALF[0] + margin, BASE_HALF[1] + margin
    return [(x + c * a - s * b, y + s * a + c * b) for a, b in ((hx, hy), (hx, -hy), (-hx, -hy), (-hx, hy))]


def _overlap(poly, box):
    """Separating axis test of a convex polygon against an axis-aligned box."""
    bx0, bx1, by0, by1 = box
    rect = [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)]
    for shape in (poly, rect):
        for i in range(len(shape)):
            (ax, ay), (cx, cy) = shape[i], shape[(i + 1) % len(shape)]
            nx, ny = cy - ay, ax - cx
            p = [nx * px + ny * py for px, py in poly]
            q = [nx * px + ny * py for px, py in rect]
            if max(p) < min(q) or max(q) < min(p):
                return False
    return True


def base_hits(x, y, yaw, margin=0.02):
    poly = base_corners(x, y, yaw, margin)
    for name, box in boxes().items():
        if _overlap(poly, box):
            return name
    return None


def poses_along(start, goals, steps_per_m=20):
    out, here = [], tuple(start)
    for g in goals:
        n = max(2, int(math.hypot(g[0] - here[0], g[1] - here[1]) * steps_per_m) + int(abs(g[2] - here[2]) * 10))
        turn = ((g[2] - here[2]) + math.pi) % (2 * math.pi) - math.pi
        for k in range(1, n + 1):
            u = k / n
            out.append((here[0] + (g[0] - here[0]) * u, here[1] + (g[1] - here[1]) * u, here[2] + turn * u))
        here = (g[0], g[1], here[2] + turn)
    return out


def all_stands(lay):
    out = {"start": START, "sun": stand_bench(SUN[1])}
    for p in lay["pots"]:
        out[f"bench:{p['name']}"] = stand_bench(p["y"])
    for lane in range(1, LANES + 1):
        out[f"lane{lane}"] = stand_lane(lane)
    return out
