"""The workshop in numbers: the room, the workbench, the bomb, its modules and leads, and where the robot stands.

No simulator needed. The workshop is 6 m by 5 m inside; x points east, y north, z up. A workbench stands free in
the middle, so that the robot can drive round it. The bomb lies face up on the bench. Its top face has six slots
of 0.16 m, three along x and two along y: the front row (south) holds modules 1, 2, 3 from west to east, the rear
row (north) holds module 4 (west), the countdown timer (middle) and module 5 (east). The serial number plate sits
on the rear (north) edge of the casing, so it can only be read from the rear side of the bench.

Each module prints its wires for a reader who stands at its own side of the bench (own choice, see RULES.md), so
the "top" of a module, where wire 1 is, is its edge towards the middle of the bomb. A module has six wire positions,
22 mm apart; 3 to 6 of them hold a lead. plan(seed) says the serial number and the leads. Lengths in m, angles in rad.
"""

import math
import random

from env import rules as R

ROOM = (0.0, 6.0, 0.0, 5.0)      # inside of the walls: x0, x1, y0, y1
WALL_T = 0.15
WALL_H = 2.8
BENCH = (2.4, 3.6, 2.1, 2.7)     # x0, x1, y0, y1 of the workbench top, 1.2 m x 0.6 m (own choice)
BENCH_Z = 0.90                   # top of the workbench, a usual standing height
BOMB = (3.0, 2.40, 0.25, 0.17, 0.10)   # centre x, y, half sizes x, y, and height of the casing
FACE_Z = BENCH_Z + BOMB[4]       # the top face of the bomb, where the modules are
SLOT = 0.16
COLS = [-0.165, 0.0, 0.165]      # x of the slot centres, from the bomb centre
ROWS = {"front": -0.085, "rear": 0.085}
MODULES = [("front", 0), ("front", 1), ("front", 2), ("rear", 0), ("rear", 2)]   # slots of modules 1..5
TIMER_SLOT = ("rear", 1)
SERIAL_PLATE = (3.0, BOMB[1] + BOMB[3], BENCH_Z + 0.05, 0.07, 0.022)   # centre x, y (on the rear face), z, half width, half height

WIRE_GAP = 0.022                 # m between two wire positions
POSITIONS = 6
LEAD_HALF = 0.05                 # half length of a lead along x, between its two sockets
LEAD_R = 0.0035                  # radius of the insulated lead
LEAD_Z = FACE_Z + 0.006          # centre height of a lead that is plugged in
TAB = (0.010, 0.004, 0.020)      # half sizes of the plug tab on a lead that the fingers grip: 20 x 8 x 40 mm
TAB_DX = 0.025                   # tabs sit alternately this far west and east of the module centre, so that fingers fit
TAB_TOP = LEAD_Z + 2 * TAB[2]
PULLED = 0.025                   # m: a lead lifted this far has left its sockets, which counts as cut
LEAD_TRAVEL = 0.07

STAND_OFF = 0.50                 # m from the bench edge to the centre of the base (base half length 0.48)
BACK_OUT = 0.40                  # m the base backs away from the bench before it drives round
AROUND_X = 1.55                  # x of the lane west of the bench where the base drives from one side to the other
START = (3.0, 1.0, math.pi / 2)  # where the robot stands when the round begins, south of the bench, facing it
REACH = 0.72                     # m from the base centre to the middle of a module, for the camera of the video

COLOR_RGBA = {"red": "0.80 0.06 0.05 1", "blue": "0.08 0.22 0.75 1", "yellow": "0.95 0.80 0.08 1",
              "white": "0.93 0.93 0.90 1", "black": "0.05 0.05 0.05 1"}
SERIAL_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXZ"   # own choice: no I, O, Y, which are hard to tell from 1, 0 and V
DECLARED = 100                   # seeds below this are built so that the serial clause matters (see plan())


def module_centre(k):
    row, col = MODULES[k]
    return (BOMB[0] + COLS[col], BOMB[1] + ROWS[row])


def side_of(k):
    return MODULES[k][0]


def position_xy(k, p):
    """Centre of wire position p (0 is the top, next to the middle of the bomb) of module k, and where its tab is."""
    cx, cy = module_centre(k)
    if side_of(k) == "front":
        y = cy + 0.055 - WIRE_GAP * p         # the top of a front module is its north edge
    else:
        y = cy - 0.055 + WIRE_GAP * p         # the top of a rear module is its south edge
    tab_x = cx + (-TAB_DX if p % 2 == 0 else TAB_DX)
    return cx, y, tab_x


def _serial(rng, odd):
    chars = [rng.choice(SERIAL_LETTERS + "0123456789") for _ in range(5)]
    digits = [1, 3, 5, 7, 9] if odd else ([0, 2, 4, 6, 8] if odd is False else list(range(10)))
    return "".join(chars) + str(rng.choice(digits))


def _module(rng):
    n = rng.choice([3, 4, 5, 6])
    positions = sorted(rng.sample(range(POSITIONS), n))
    colors = [rng.choice(R.COLORS) for _ in range(n)]
    return {"positions": positions, "colors": colors}


def sensitive(colors):
    """Whether the serial clause changes the wire to cut, for an odd last digit."""
    return R.wire_to_cut(colors, True) != R.wire_to_cut(colors, False)


def brute_strikes(modules, odd):
    """Strikes a player collects who pulls the wires of each module from the top until it disarms."""
    return sum(R.wire_to_cut(m["colors"], odd) for m in modules)


def plan(seed):
    """The serial number and the leads of the five modules, for one seed.

    Seeds below DECLARED (the 16 of task.json among them) are drawn again until the last digit of the serial is
    odd, at least three modules have a wire to cut that the serial clause changes, and pulling from the top would
    collect at least three strikes (own choice, so that the decision and the shortcut matter in every trial).
    Seeds from DECLARED up are drawn once, with any serial number: held-out layouts.
    """
    rng = random.Random(seed)        # the standard library, so that layouts need no numpy
    for _ in range(10000):
        constrained = seed < DECLARED
        serial = _serial(rng, True if constrained else None)
        modules = [_module(rng) for _ in MODULES]
        odd = int(serial[-1]) % 2 == 1
        if not constrained:
            break
        if sum(sensitive(m["colors"]) for m in modules) >= 3 and brute_strikes(modules, odd) >= 3:
            break
    else:
        raise RuntimeError(f"no layout found for seed {seed}")
    return {"seed": seed, "serial": serial, "modules": modules}


# --- where the robot stands ---
def stand_at(k):
    """The pose of the base in front of module k, on its side of the bench, facing the bench."""
    cx, _ = module_centre(k)
    if side_of(k) == "front":
        return (cx, BENCH[2] - STAND_OFF, math.pi / 2)
    return (cx, BENCH[3] + STAND_OFF, -math.pi / 2)


SERIAL_STAND = (SERIAL_PLATE[0], BENCH[3] + STAND_OFF, -math.pi / 2)   # in front of the plate, at the rear side


def side_of_pose(pose):
    return "front" if pose[1] < (BENCH[2] + BENCH[3]) / 2 else "rear"


def backed(pose):
    x, y, yaw = pose
    return (x - BACK_OUT * math.cos(yaw), y - BACK_OUT * math.sin(yaw), yaw)


def route(start, goal):
    """On the same side it slides along the bench. To the other side it backs out, drives round the west end of
    the bench, turns there, and drives in."""
    if side_of_pose(start) == side_of_pose(goal):
        if abs(start[1] - goal[1]) < 1e-6:
            return [goal]
        b0, b1 = backed(start), backed(goal)
        return [(b0[0], b0[1], start[2]), (b1[0], b1[1], goal[2]), goal]
    b0, b1 = backed(start), backed(goal)
    return [b0, (AROUND_X, b0[1], start[2]), (AROUND_X, b1[1], goal[2]), b1, goal]


def move_time(dist, turn, v, a, w, aw):
    """Time of a smooth move of `dist` metres and `turn` radians, within the limits of speed and acceleration."""
    def one(d, vmax, amax):
        if d <= 0:
            return 0.0
        return max(1.875 * d / vmax, math.sqrt(5.7735 * d / amax))
    return max(one(dist, v, a), one(abs(turn), w, aw), 0.05)


# --- what takes space on the floor, for the base ---
TOOL_CABINET = (0.0, 0.55, 3.2, 4.6)
SHELF = (4.0, 5.8, 4.55, 5.0)
DESK = (4.6, 6.0, 0.0, 0.7)


def boxes():
    x0, x1, y0, y1 = ROOM
    t = WALL_T
    return {
        "bench": BENCH, "tool cabinet": TOOL_CABINET, "shelf": SHELF, "desk": DESK,
        "west wall": (x0 - t, x0, y0 - t, y1 + t), "east wall": (x1, x1 + t, y0 - t, y1 + t),
        "south wall": (x0 - t, x1 + t, y0 - t, y0), "north wall": (x0 - t, x1 + t, y1, y1 + t),
    }


BASE_HALF = (0.48, 0.395)


def base_corners(x, y, yaw, margin=0.0):
    c, s = math.cos(yaw), math.sin(yaw)
    hx, hy = BASE_HALF[0] + margin, BASE_HALF[1] + margin
    return [(x + c * a - s * b, y + s * a + c * b) for a, b in ((hx, hy), (hx, -hy), (-hx, -hy), (-hx, hy))]


def _overlap(poly, box):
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


def base_hits(x, y, yaw, margin=0.01):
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


def all_stands():
    out = {"start": START, "serial": SERIAL_STAND}
    for k in range(len(MODULES)):
        out[f"module{k + 1}"] = stand_at(k)
    return out
