"""The salvage bay in numbers: the bay, the work table, the three receptacles, the parts, and where the robot stands.
No simulator needed.

The bay is 6 m by 5 m, inside. x points east, y north, z up. Own simplification: the game's bay is in orbit and
without gravity; here it stands on the ground, with gravity on, and the parts are small models of the real ones.

    work table   west wall     the loose parts of one cut-apart ship section, on six places in a row
    Furnace      north wall    an intake well over the fire: aluminium panels and glass
    Processor    east wall     an intake well over the shredder: hull plates and nanocarbon panels
    Barge        south wall    an intake chute to the barge: intact components, such as computers and fuel tanks

The table and the machines have their top at 0.90 m (own choice, the height at which the Panda on its column works).
Each intake well is 0.10 m deep, so a part has to be lowered into it. plan(seed) says where each part lies.
Lengths in metres, angles in radians.
"""

import math
import random

ROOM = (0.0, 6.0, 0.0, 5.0)      # inside of the walls: x0, x1, y0, y1
WALL_T = 0.15
WALL_H = 3.2
COUNTER_Z = 0.90                 # top of the work table and of every machine
COUNTER_D = 0.60                 # depth of the table and of the machines (own choice)

TABLE = (0.0, COUNTER_D, 0.8, 4.2)                  # x0, x1, y0, y1 of the work table
FURNACE = (2.2, 3.4, 5.0 - COUNTER_D, 5.0)          # the Furnace, against the north wall
PROCESSOR = (6.0 - COUNTER_D, 6.0, 1.9, 3.1)        # the Processor, against the east wall
BARGE = (2.2, 3.4, 0.0, COUNTER_D)                  # the intake of the Barge, against the south wall
RACK = (0.0, 0.7, 4.35, 5.0)                        # a tool rack in the north-west corner, not used by the task

INSET = 0.15                     # m from the front edge of a table or machine to the centre of what the robot reaches
STAND_OFF = 0.58                 # m from the front edge to the centre of the base. Base half length 0.48
REACH = INSET + STAND_OFF        # 0.73 m from the centre of the base to the target
BACK_OUT = 0.40                  # m the base backs away before it turns

WELL_FLOOR = COUNTER_Z - 0.10    # the floor of every intake well
WELL_HALF = (0.11, 0.27)         # half depth (away from the front edge) and half length (along the wall) of a well
WELL_SPOTS = [-0.20, -0.12, -0.04, 0.04, 0.12, 0.20]   # places in a well, along the wall, from its centre

RECEPTACLES = ("furnace", "processor", "barge")
BOXES = {"furnace": FURNACE, "processor": PROCESSOR, "barge": BARGE}

TABLE_X = COUNTER_D - INSET                # x of the parts on the work table
TABLE_SLOTS = [1.25, 1.75, 2.25, 2.75, 3.25, 3.75]   # y of the six places on the work table

# The parts of the section. Half sizes: (radius, half height) for a cylinder, (half x, half y, half height) for a box.
# Each fits between the fingers of the Panda, which open to 80 mm. Sizes and masses are own choice.
# "material" is what the scanner of the game shows; "goes_to" is where the game wants it (RULES.md, S1 to S4);
# "value" is its salvage value in credits (own choice: the game shows values, but we have no numbers for these parts).
PARTS = {
    "hull_plate":       {"shape": "box", "size": (0.040, 0.030, 0.018), "mass": 0.12, "rgba": "0.55 0.56 0.58 1",
                         "material": "steel hull plate", "goes_to": "processor", "value": 300},
    "nanocarbon_panel": {"shape": "box", "size": (0.040, 0.030, 0.018), "mass": 0.05, "rgba": "0.12 0.12 0.14 1",
                         "material": "nanocarbon panel", "goes_to": "processor", "value": 400},
    "aluminium_panel":  {"shape": "box", "size": (0.040, 0.030, 0.018), "mass": 0.05, "rgba": "0.82 0.83 0.85 1",
                         "material": "aluminium interior panel", "goes_to": "furnace", "value": 150},
    "glass_pane":       {"shape": "box", "size": (0.040, 0.028, 0.018), "mass": 0.08, "rgba": "0.55 0.78 0.80 0.75",
                         "material": "glass pane", "goes_to": "furnace", "value": 100},
    "computer":         {"shape": "box", "size": (0.034, 0.031, 0.028), "mass": 0.15, "rgba": "0.30 0.34 0.30 1",
                         "material": "computer (component)", "goes_to": "barge", "value": 500},
    "fuel_tank":        {"shape": "cylinder", "size": (0.030, 0.032), "mass": 0.10, "rgba": "0.85 0.35 0.08 1",
                         "material": "aluminium fuel tank, volatile", "goes_to": "barge", "value": 250, "volatile": True},
}
NAMES = list(PARTS)

START = (3.0, 2.5, 0.0)          # where the robot stands when the shift begins


def half_height(name):
    return PARTS[name]["size"][-1]


def plan(seed):
    """Where the parts lie, for one seed. The six parts lie on the six places of the work table in an order that
    the seed mixes, each shifted by up to 1 cm and turned."""
    rng = random.Random(seed)     # the standard library, so that the layouts need no numpy
    slots = list(range(len(TABLE_SLOTS)))
    rng.shuffle(slots)
    parts = []
    for name, slot in zip(NAMES, slots):
        parts.append({
            "name": name, "slot": slot,
            "x": round(TABLE_X + rng.uniform(-0.01, 0.01), 4),
            "y": round(TABLE_SLOTS[slot] + rng.uniform(-0.01, 0.01), 4),
            "yaw": round(rng.uniform(-0.5, 0.5), 3),
        })
    return {"seed": seed, "parts": parts}


# --- the wells ---
def well_centre(rec):
    """x, y of the centre of the intake well of a receptacle, INSET behind its front edge."""
    x0, x1, y0, y1 = BOXES[rec]
    if rec == "furnace":
        return ((x0 + x1) / 2, y0 + INSET)
    if rec == "barge":
        return ((x0 + x1) / 2, y1 - INSET)
    return (x0 + INSET, (y0 + y1) / 2)


def well_rect(rec):
    """The inside of the well as (x0, x1, y0, y1)."""
    cx, cy = well_centre(rec)
    d, l = WELL_HALF
    if rec == "processor":
        return (cx - d, cx + d, cy - l, cy + l)
    return (cx - l, cx + l, cy - d, cy + d)


def well_spot(rec, k):
    cx, cy = well_centre(rec)
    off = WELL_SPOTS[k]
    return (cx, cy + off) if rec == "processor" else (cx + off, cy)


# --- where the robot stands ---
def stand_at(station, x, y):
    """The pose of the base that puts a target at (x, y) of a station REACH in front of the arm's side."""
    if station == "table":
        return (TABLE[1] + STAND_OFF, y, math.pi)
    if station == "furnace":
        return (x, FURNACE[2] - STAND_OFF, math.pi / 2)
    if station == "processor":
        return (PROCESSOR[0] - STAND_OFF, y, 0.0)
    if station == "barge":
        return (x, BARGE[3] + STAND_OFF, -math.pi / 2)
    raise ValueError(station)


def backed(pose):
    """The same pose, BACK_OUT away from its station, where the base can turn freely."""
    x, y, yaw = pose
    return (x - BACK_OUT * math.cos(yaw), y - BACK_OUT * math.sin(yaw), yaw)


def same_station(a, b):
    return abs(((a[2] - b[2]) + math.pi) % (2 * math.pi) - math.pi) < 1e-6


def route(start, goal):
    """From one pose to another. Along the same station it slides sideways, else it backs out, turns, and drives in."""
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
    """Boxes on the floor as (x0, x1, y0, y1): the table, the machines, the rack, and the walls."""
    x0, x1, y0, y1 = ROOM
    t = WALL_T
    return {
        "table": TABLE, "furnace": FURNACE, "processor": PROCESSOR, "barge": BARGE, "rack": RACK,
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
    for f in lay["parts"]:
        out[f"table:{f['name']}"] = stand_at("table", f["x"], f["y"])
    for rec in RECEPTACLES:
        for k in range(len(WELL_SPOTS)):
            out[f"{rec}:spot{k}"] = stand_at(rec, *well_spot(rec, k))
    return out
