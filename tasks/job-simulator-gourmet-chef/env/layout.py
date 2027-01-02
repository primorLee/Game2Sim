"""The kitchen in numbers: the room, the three stations, the food, and where the robot stands. No simulator needed.

The kitchen is 6 m by 5 m, inside. x points east, y north, z up. Its three stations stand against the walls:

    pantry counter   west wall      the food of the order, and other toppings, on six places in a row
    stove            north wall     a flat griddle and the switch of the stove, a push button
    pass             east wall      the tray that goes to the customer, and the service bell

All stations are counters of 0.90 m, the usual height of a kitchen counter (DIN 18022 names 0.85 to 0.92 m).
plan(seed) says what the customer orders and where each food lies. Lengths in metres, angles in radians.
"""

import math
import random

ROOM = (0.0, 6.0, 0.0, 5.0)      # inside of the walls: x0, x1, y0, y1
WALL_T = 0.15
WALL_H = 2.7
COUNTER_Z = 0.90                 # top of every counter
COUNTER_D = 0.60                 # depth of a counter, the usual 600 mm

PANTRY = (0.0, COUNTER_D, 0.8, 4.2)          # x0, x1, y0, y1 of the pantry counter
STOVE = (2.3, 3.3, 5.0 - COUNTER_D, 5.0)     # the stove, and its griddle on top
PASS = (6.0 - COUNTER_D, 6.0, 1.4, 3.6)      # the pass: counter to the serving window
SINK = (1.6, 4.6, 0.0, COUNTER_D)            # a counter with a sink along the south wall, not used by the task
FRIDGE = (0.0, 0.75, 4.3, 5.0)               # a tall fridge in the north-west corner, not used by the task

INSET = 0.15                     # m from the front edge of a counter to the centre of what the robot reaches
STAND_OFF = 0.58                 # m from the front edge of a counter to the centre of the base. Base half length 0.48
REACH = INSET + STAND_OFF        # 0.73 m from the centre of the base to the target, see NOTES.md
BACK_OUT = 0.40                  # m the base backs away from a counter before it turns

GRIDDLE = (2.70, 5.0 - COUNTER_D + 0.17, 0.125)   # centre x, y, and radius of the hot area on the stove
GRIDDLE_T = 0.012                # thickness of the griddle plate on top of the stove
STOVE_BUTTON = (3.08, 5.0 - COUNTER_D + 0.13)     # x, y of the switch of the stove
BUTTON = (0.022, 0.012, 0.010)   # radius of the cap, half its height, and its travel
BUTTON_TOP = COUNTER_Z + BUTTON[2] + 2 * BUTTON[1] + 0.001   # top of a cap that is not pressed
TRAY = (6.0 - COUNTER_D + INSET, 2.40, 0.13, 0.27, 0.012)   # centre x, y, half sizes x, y, thickness
TRAY_RIM = 0.018
TRAY_SPOTS = [2.22, 2.34, 2.46, 2.58]      # y of the four places on the tray where food goes, at x of the tray
BELL = (6.0 - COUNTER_D + INSET, 2.95)     # x, y of the service bell

PANTRY_X = COUNTER_D - INSET               # x of the food on the pantry counter
PANTRY_SLOTS = [1.25, 1.75, 2.25, 2.75, 3.25, 3.75]   # y of the six places on the pantry counter

# the food. Half sizes: (radius, half height) for a cylinder, (half x, half y, half height) for a box.
# Each fits between the fingers of all three robots: the Panda opens to 80 mm, the Robotiq 2F-85 to 85 mm. Sizes are own choice, a slider burger.
FOOD = {
    "bun":     {"shape": "cylinder", "size": (0.033, 0.024), "mass": 0.06, "rgba": "0.80 0.55 0.25 1"},
    "patty":   {"shape": "cylinder", "size": (0.032, 0.018), "mass": 0.09, "rgba": "0.85 0.45 0.45 1"},
    "cheese":  {"shape": "box", "size": (0.031, 0.031, 0.018), "mass": 0.05, "rgba": "0.98 0.78 0.15 1"},
    "tomato":  {"shape": "cylinder", "size": (0.030, 0.022), "mass": 0.07, "rgba": "0.85 0.12 0.08 1"},
    "lettuce": {"shape": "box", "size": (0.030, 0.030, 0.020), "mass": 0.03, "rgba": "0.35 0.70 0.20 1"},
    "onion":   {"shape": "cylinder", "size": (0.029, 0.022), "mass": 0.06, "rgba": "0.90 0.86 0.78 1"},
}
NAMES = list(FOOD)
TOPPINGS = ["cheese", "tomato", "lettuce", "onion"]
PATTY_COLORS = {"raw": (0.85, 0.45, 0.45), "cooked": (0.45, 0.26, 0.14), "burnt": (0.10, 0.08, 0.07)}

START = (3.0, 2.5, 0.0)          # where the robot stands when the round begins


def half_height(name):
    return FOOD[name]["size"][-1]


def plan(seed):
    """What the customer orders and where the food lies, for one seed.

    The order is a bun, a patty, and two of the four toppings. The six foods lie on the six places of the
    pantry counter in an order that the seed mixes, each shifted by up to 1 cm and turned.
    """
    rng = random.Random(seed)     # the standard library, so that the layouts need no numpy
    pairs = [(a, b) for i, a in enumerate(TOPPINGS) for b in TOPPINGS[i + 1:]]
    toppings = list(pairs[seed % len(pairs)])
    slots = list(range(len(PANTRY_SLOTS)))
    rng.shuffle(slots)
    food = []
    for name, slot in zip(NAMES, slots):
        food.append({
            "name": name, "slot": slot,
            "x": round(PANTRY_X + rng.uniform(-0.01, 0.01), 4),
            "y": round(PANTRY_SLOTS[slot] + rng.uniform(-0.01, 0.01), 4),
            "yaw": round(rng.uniform(-0.5, 0.5), 3),
        })
    return {"seed": seed, "order": ["bun", "patty"] + toppings, "food": food}


# --- where the robot stands ---
def stand_at(station, x, y):
    """The pose of the base that puts a target at (x, y) of a station REACH in front of the arm's side."""
    if station == "pantry":
        return (PANTRY[1] + STAND_OFF, y, math.pi)
    if station == "stove":
        return (x, STOVE[2] - STAND_OFF, math.pi / 2)
    if station == "pass":
        return (PASS[0] - STAND_OFF, y, 0.0)
    raise ValueError(station)


def backed(pose):
    """The same pose, BACK_OUT away from its counter, where the base can turn freely."""
    x, y, yaw = pose
    return (x - BACK_OUT * math.cos(yaw), y - BACK_OUT * math.sin(yaw), yaw)


def same_station(a, b):
    return abs(((a[2] - b[2]) + math.pi) % (2 * math.pi) - math.pi) < 1e-6


def route(start, goal):
    """From one pose to another. Along the same counter it slides sideways, else it backs out, turns, and drives in."""
    if same_station(start, goal) and (abs(start[0] - goal[0]) < 1e-6 or abs(start[1] - goal[1]) < 1e-6):
        return [goal]
    return [backed(start), backed(goal), goal]


def move_time(dist, turn, v, a, w, aw):
    """Time of a smooth move of `dist` metres and `turn` radians, within the limits of speed and acceleration."""
    def one(d, vmax, amax):
        if d <= 0:
            return 0.0
        # the smooth profile of skills._drive_to has peak speed 1.875 d / T and peak acceleration 5.77 d / T^2
        return max(1.875 * d / vmax, math.sqrt(5.7735 * d / amax))
    return max(one(dist, v, a), one(abs(turn), w, aw), 0.05)


# --- what takes space on the floor, for the base ---
def boxes():
    """Boxes on the floor as (x0, x1, y0, y1): the three counters and the walls."""
    x0, x1, y0, y1 = ROOM
    t = WALL_T
    return {
        "pantry": PANTRY, "stove": STOVE, "pass": PASS, "sink": SINK, "fridge": FRIDGE,
        "west wall": (x0 - t, x0, y0 - t, y1 + t), "east wall": (x1, x1 + t, y0 - t, y1 + t),
        "south wall": (x0 - t, x1 + t, y0 - t, y0), "north wall": (x0 - t, x1 + t, y1, y1 + t),
    }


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
    """The name of the first box that the base outline, grown by `margin`, overlaps, or None."""
    poly = base_corners(x, y, yaw, margin)
    for name, box in boxes().items():
        if _overlap(poly, box):
            return name
    return None


def poses_along(start, goals, steps_per_m=20):
    """Poses of the base along a route, with the yaw turning evenly over each leg, as skills.drive moves it."""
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
    """Every pose where a plan stands, for one layout."""
    out = {"start": START}
    for f in lay["food"]:
        out[f"pantry:{f['name']}"] = stand_at("pantry", f["x"], f["y"])
    out["stove:griddle"] = stand_at("stove", GRIDDLE[0], GRIDDLE[1])
    out["stove:button"] = stand_at("stove", GRIDDLE[0], STOVE_BUTTON[1])
    for k, y in enumerate(TRAY_SPOTS):
        out[f"pass:spot{k}"] = stand_at("pass", TRAY[0], y)
    out["pass:bell"] = stand_at("pass", BELL[0], BELL[1])
    return out
