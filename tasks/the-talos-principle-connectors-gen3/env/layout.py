"""The courtyard in numbers: walls, the emitter, the receivers, the gate, the connectors, and where the robot stands.
No simulator needed, so the layouts and the lines of sight can be checked in a second.

The courtyard is a ruin, 11 m by 10 m inside. x points east, y north, z up. Lengths in metres, angles in radians.

    south half     the robot starts here, and the two connectors stand on the floor
    dividing wall  at y = 0. It is open at its west end (the long way), and it has a doorway with a purple
                   barrier (the short way, which makes the robot drop what it carries)
    north half     the red emitter on the west wall. A block of ruined wall in the middle hides the two red
                   receivers on the east side from it. A low wall between the receivers splits the east side
                   into a north bay and a south bay
    north wall     the gate, a blue energy field, and behind it the sigil on its plinth

Every beam runs at LENS_Z, the height of the lenses of the emitter, the receivers, and the connectors.
plan(seed) moves the ruined block, the emitter, the receivers, the gate, the doorway, and the two connectors.
"""

import math
import random

ROOM = (-5.5, 5.5, -4.0, 6.0)     # inside of the outer walls: x0, x1, y0, y1
WALL_T = 0.40                     # stone walls are 0.40 m thick (own choice)
WALL_H = 2.6
LENS_Z = 0.70                     # height of every lens, and so of every beam (own choice)
DIVIDER_Y = (-0.2, 0.2)           # the dividing wall
WEST_GAP_X = -3.0                 # the dividing wall starts here; west of it is the long way round
DOOR_W = 1.5                      # width of the doorway with the purple barrier
BLOCK = (0.8, 1.6, 3.8)           # the ruined block: its width in x, and y0, y1
BAY_WALL = (2.55, 2.85)           # y0, y1 of the low wall between the receiver bays, from the block to the east wall
PEDESTAL = 0.15                   # half size of the stone pedestals of the emitter and the receivers
GATE_W = 1.2                      # width of the opening of the gate in the north wall
GATE_Y = (6.10, 6.13)             # the energy field of the gate, inside the thickness of the north wall
SIGIL_Y = 6.32                    # the plinth of the sigil, behind the gate
PLINTH_Z = 0.90                   # top of the plinth of the sigil
PLINTH = 0.12                     # half size of its top

# the connector, a light tripod that stands on the floor (own design). z values from its foot
CONNECTOR = {
    "foot_r": 0.16, "foot_h": 0.03,        # a heavy round foot
    "mast_r": 0.02, "mast_top": 0.86,      # the mast
    "lens_r": 0.055,                       # the lens, at LENS_Z
    "knob_r": 0.022, "knob_z": (0.86, 0.93),   # the handle on top, gripped from above
    "cap_r": 0.018, "cap_h": 0.006, "cap_travel": 0.008,   # the link button, a cap on the top of the handle
    "mass": 1.6,
}
KNOB_TOP = CONNECTOR["knob_z"][1]
CAP_TOP = KNOB_TOP + CONNECTOR["cap_travel"] + 2 * CONNECTOR["cap_h"]
SIGIL = {"half": (0.018, 0.018, 0.05), "arm": (0.045, 0.018, 0.018), "mass": 0.15}   # an L of two bars

REACH = 0.73                      # m from the centre of the base to what the hand works on (measured with the Panda, NOTES.md; the other arms reach it from their own columns)
BASE_HALF = (0.48, 0.395)         # Clearpath Ridgeback, 0.96 x 0.79 m
CARRY_FRONT = REACH + CONNECTOR["foot_r"] + 0.03   # a carried connector reaches this far in front of the base centre
START = (2.5, -2.6, math.pi / 2)  # where the robot stands when the round begins

GRID = 0.1                        # step of the search for a good spot
BEAM_CLEAR = 0.12                 # a beam that the plan relies on passes stone by at least this much (own margin)
DEEP = 0.30                       # a beam that the plan expects blocked crosses stone by at least this much


# --- geometry in the plane ---
def seg_box(p, q, box, grow=0.0):
    """Whether the segment p-q meets the box (x0, x1, y0, y1) grown by `grow`. Liang-Barsky clipping."""
    x0, x1, y0, y1 = box[0] - grow, box[1] + grow, box[2] - grow, box[3] + grow
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for d, lo, hi, s in ((dx, x0, x1, p[0]), (dy, y0, y1, p[1])):
        if abs(d) < 1e-12:
            if s < lo or s > hi:
                return False
            continue
        a, b = (lo - s) / d, (hi - s) / d
        if a > b:
            a, b = b, a
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            return False
    return True


def plan(seed):
    """The layout of one seed. Every random choice comes from the seed."""
    rng = random.Random(seed)    # the standard library, so that the layouts need no numpy
    for _ in range(200):
        lay = {
            "seed": seed,
            "block_x": round(rng.uniform(-0.2, 0.6), 3),
            "emitter_y": round(rng.uniform(2.3, 3.1), 3),
            "receiver_y": [round(rng.uniform(3.7, 4.4), 3), round(rng.uniform(0.9, 1.4), 3)],
            "gate_x": round(rng.uniform(-2.8, -1.4), 3),
            "door_x": round(rng.uniform(-1.6, 0.6), 3),
            "connectors": [[round(rng.uniform(-2.4, -1.6), 3), round(rng.uniform(-3.0, -2.3), 3)],
                           [round(rng.uniform(-0.6, 0.4), 3), round(rng.uniform(-3.0, -2.3), 3)]],
        }
        lay["connector_yaw"] = [round(rng.uniform(-math.pi, math.pi), 3) for _ in range(2)]
        if not problems(lay):
            lay["spots"] = {"good": good_spots(lay), "straight": straight_spots(lay)}
            return lay
    raise RuntimeError(f"no layout for seed {seed}")


def emitter(lay):
    return (ROOM[0] + PEDESTAL + 0.05, lay["emitter_y"])


def receivers(lay):
    return [(ROOM[1] - PEDESTAL - 0.05, y) for y in lay["receiver_y"]]


def sigil(lay):
    return (lay["gate_x"], SIGIL_Y)


def stone(lay):
    """Boxes (x0, x1, y0, y1) of the stone that stops beams and the robot. All stand higher than LENS_Z."""
    x0, x1, y0, y1 = ROOM
    t = WALL_T
    bx = lay["block_x"]
    gx, dx = lay["gate_x"], lay["door_x"]
    return {
        "west wall": (x0 - t, x0, y0 - t, y1 + t), "east wall": (x1, x1 + t, y0 - t, y1 + t),
        "south wall": (x0 - t, x1 + t, y0 - t, y0),
        "north wall w": (x0 - t, gx - GATE_W / 2, y1, y1 + t), "north wall e": (gx + GATE_W / 2, x1 + t, y1, y1 + t),
        "dividing wall w": (WEST_GAP_X, dx - DOOR_W / 2, *DIVIDER_Y), "dividing wall e": (dx + DOOR_W / 2, x1, *DIVIDER_Y),
        "ruined block": (bx, bx + BLOCK[0], BLOCK[1], BLOCK[2]),
        "bay wall": (bx + BLOCK[0], x1, *BAY_WALL),
    }


def obstacles(lay):
    """What the base must not touch: the stone, the pedestals, the closed gate, and the plinth of the sigil."""
    out = dict(stone(lay))
    ex, ey = emitter(lay)
    out["emitter"] = (ex - PEDESTAL, ex + PEDESTAL, ey - PEDESTAL, ey + PEDESTAL)
    for k, (rx, ry) in enumerate(receivers(lay)):
        out[f"receiver {k + 1}"] = (rx - PEDESTAL, rx + PEDESTAL, ry - PEDESTAL, ry + PEDESTAL)
    gx = lay["gate_x"]
    out["gate"] = (gx - GATE_W / 2, gx + GATE_W / 2, GATE_Y[0], GATE_Y[1] + 0.3)
    return out


def sight(lay, p, q, clear=0.0):
    """Whether the beam from p to q at LENS_Z passes all stone by at least `clear`."""
    return not any(seg_box(p, q, b, clear) for b in stone(lay).values())


def blocked_deep(lay, p, q, deep=DEEP):
    """Whether the beam from p to q is blocked, and still blocked if every stone box shrank by `deep`."""
    return any(seg_box(p, q, b, -deep) for b in stone(lay).values())


# --- where the robot stands ---
def stand_for(x, y, yaw):
    """The pose of the base that puts the hand REACH in front of it at (x, y), facing along yaw."""
    return (round(x - REACH * math.cos(yaw), 4), round(y - REACH * math.sin(yaw), 4), yaw)


def base_corners(x, y, yaw, margin=0.0, front=None):
    c, s = math.cos(yaw), math.sin(yaw)
    hx, hy = BASE_HALF[0] + margin, BASE_HALF[1] + margin
    fx = hx if front is None else front + margin
    return [(x + c * a - s * b, y + s * a + c * b) for a, b in ((fx, hy), (fx, -hy), (-hx, -hy), (-hx, hy))]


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


def base_hits(lay, x, y, yaw, margin=0.03, carrying=False, skip=(), extra=()):
    """The name of the first obstacle that the base outline (with what it carries in front) overlaps, or None.
    `extra`: more boxes (x0, x1, y0, y1) to keep off, such as connectors that stand on the floor."""
    poly = base_corners(x, y, yaw, margin, CARRY_FRONT if carrying else None)
    for name, box in obstacles(lay).items():
        if name not in skip and _overlap(poly, box):
            return name
    for k, box in enumerate(extra):
        if _overlap(poly, box):
            return f"item {k}"
    return None


def spot_free(lay, x, y, margin=0.10):
    """Whether a connector foot at (x, y) keeps `margin` from every obstacle."""
    r = CONNECTOR["foot_r"] + margin
    return not any(b[0] - r < x < b[1] + r and b[2] - r < y < b[3] + r for b in obstacles(lay).values())


def straight_spots(lay):
    """The spots on the straight line from the emitter to each receiver, 0.95 m before the ruined block."""
    ex, ey = emitter(lay)
    x = lay["block_x"] - 0.95
    out = []
    for rx, ry in receivers(lay):
        u = (x - ex) / (rx - ex)
        out.append((round(x, 3), round(ey + u * (ry - ey), 3)))
    return out


def place_pose(lay, spot, carrying=True):
    """A pose from which the robot sets a connector down at `spot`, facing east, north, or south, or None."""
    for yaw in (0.0, math.pi / 2, -math.pi / 2):
        pose = stand_for(spot[0], spot[1], yaw)
        if not base_hits(lay, *pose, carrying=carrying):
            return pose
    return None


def good_spots(lay):
    """For each receiver, the spot nearest to the straight one that sees the emitter and that receiver with a margin,
    where a connector fits and the robot can stand to set it down. This is the one decision of the winning plan."""
    out = []
    ex, ey = emitter(lay)
    for k, (r, s) in enumerate(zip(receivers(lay), straight_spots(lay))):
        best = None
        for i in range(int((ROOM[1] - ROOM[0]) / GRID)):
            for j in range(int((ROOM[3] - 0.4) / GRID)):
                p = (round(ROOM[0] + 0.5 + i * GRID, 3), round(0.6 + j * GRID, 3))
                if p[0] > lay["block_x"] + BLOCK[0] + 0.3 or not spot_free(lay, *p, margin=0.15):
                    continue
                if not (sight(lay, (ex, ey), p, BEAM_CLEAR) and sight(lay, p, r, BEAM_CLEAR)):
                    continue
                if place_pose(lay, p) is None:
                    continue
                d = math.hypot(p[0] - s[0], p[1] - s[1])
                if best is None or d < best[0]:
                    best = (d, p)
        out.append(best[1] if best else None)
    return out


def problems(lay):
    """What would make the layout unfair or unplayable. plan() draws again until this is empty."""
    out = []
    e = emitter(lay)
    rs = receivers(lay)
    for k, r in enumerate(rs):
        if not blocked_deep(lay, e, r):
            out.append(f"the emitter sees receiver {k + 1}")
    for k, s in enumerate(straight_spots(lay)):
        if not spot_free(lay, *s, margin=0.15):
            out.append(f"the straight spot {k + 1} is not free")
        if not sight(lay, e, s, BEAM_CLEAR):
            out.append(f"the straight spot {k + 1} does not see the emitter")
        for j, r in enumerate(rs):
            if not blocked_deep(lay, s, r):
                out.append(f"the straight spot {k + 1} sees receiver {j + 1}")
        if place_pose(lay, s) is None:
            out.append(f"no place to stand at the straight spot {k + 1}")
    if out:
        return out
    goods = good_spots(lay)
    if None in goods:
        return ["no good spot"]
    if math.hypot(goods[0][0] - goods[1][0], goods[0][1] - goods[1][1]) < 1.0:
        out.append("the good spots are too close")
    return out


# --- routes ---
def zone(p):
    return "south" if p[1] < DIVIDER_Y[0] else "north"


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


def leg_clear(lay, a, b, carrying, extra=()):
    return not any(base_hits(lay, *p, margin=0.0, carrying=carrying, extra=extra) for p in poses_along(a, [b]))


ITEM_HALF = 0.24   # half size of the box that a route keeps clear around a standing connector (foot radius 0.16, own margin)


def item_boxes(points, start=None, carrying=False):
    """Boxes around standing connectors at `points` (x, y). A box that the start pose already overlaps is left out,
    so that the base can drive away from a connector it has just set down or pressed."""
    out = []
    for x, y in points:
        box = (x - ITEM_HALF, x + ITEM_HALF, y - ITEM_HALF, y + ITEM_HALF)
        if start is not None and _overlap(base_corners(*start, 0.0, CARRY_FRONT if carrying else None), box):
            continue
        out.append(box)
    return out


def waypoints(lay, through_door=False):
    """Points where the base may pass: on both sides of the way through the dividing wall, and around the block."""
    if through_door:
        x = lay["door_x"]
        cross = [(x, -1.2), (x, 1.2)]
    else:
        x = (ROOM[0] + WEST_GAP_X) / 2
        cross = [(x, -1.2), (x, 1.0)]
    bx = lay["block_x"]
    around = [(bx - 1.7, 1.0), (bx - 1.7, 4.6), (bx - 1.7, 2.7), (bx + 0.4, 4.9), (bx + 0.4, 0.95), (-3.2, 4.9), (-3.2, 2.7),
              (-3.6, -2.6), (1.0, -1.5), (-1.0, -1.5), (3.0, -1.5)]
    return cross + around


def route(lay, start, goal, carrying=False, through_door=False, avoid=()):
    """The shortest way from start to goal through the waypoints, as a list of poses, or None.

    The base turns towards the yaw of the goal on the first leg and keeps it. Through the doorway only if asked."""
    start, goal = tuple(start), tuple(goal)
    extra = item_boxes(avoid, start, carrying)
    if leg_clear(lay, start, goal, carrying, extra) and (zone(start) == zone(goal)):
        return [goal]
    yaw = goal[2]
    across = math.pi / 2 if zone(goal) == "north" else -math.pi / 2     # the way the base faces when it crosses
    nodes = [start] + [(x, y, w) for x, y in waypoints(lay, through_door) for w in ((yaw, across) if abs(yaw - across) > 1e-6 else (yaw,))] + [goal]
    n = len(nodes)
    door = lay["door_x"]

    def through(a, b):
        """Whether a leg crosses the line of the dividing wall, and where."""
        if zone(a) == zone(b):
            return None
        u = (0.0 - a[1]) / (b[1] - a[1])
        return a[0] + u * (b[0] - a[0])

    def ok(a, b):
        x = through(a, b)
        if x is not None and not through_door and abs(x - door) <= DOOR_W / 2 + 0.5:
            return False
        if x is not None and through_door and abs(x - door) > DOOR_W / 2:
            return False           # asked for the doorway: it crosses there and nowhere else
        return leg_clear(lay, a, b, carrying, extra)

    dist = [math.inf] * n
    prev = [None] * n
    dist[0] = 0.0
    done = [False] * n
    for _ in range(n):
        i = min((k for k in range(n) if not done[k]), key=lambda k: dist[k], default=None)
        if i is None or dist[i] == math.inf:
            break
        done[i] = True
        for j in range(n):
            if done[j] or j == i:
                continue
            turn = abs(((nodes[j][2] - nodes[i][2]) + math.pi) % (2 * math.pi) - math.pi)
            d = dist[i] + math.hypot(nodes[j][0] - nodes[i][0], nodes[j][1] - nodes[i][1]) + 0.3 + 0.5 * turn
            if d < dist[j] and ok(nodes[i], nodes[j]):
                dist[j], prev[j] = d, i
    if dist[-1] == math.inf:
        return None
    path, k = [], n - 1
    while k:
        path.append(nodes[k])
        k = prev[k]
    return path[::-1]


def move_time(dist, turn, v, a, w, aw):
    """Time of a smooth move of `dist` metres and `turn` radians, within the limits of speed and acceleration."""
    def one(d, vmax, amax):
        if d <= 0:
            return 0.0
        # the smooth profile of skills._drive_to has peak speed 1.875 d / T and peak acceleration 5.77 d / T^2
        return max(1.875 * d / vmax, math.sqrt(5.7735 * d / amax))
    return max(one(dist, v, a), one(abs(turn), w, aw), 0.05)


def stands(lay):
    """Every pose where a plan stands, for one layout: at the connectors, at the spots, at the gate."""
    out = {"start": START}
    for k, (x, y) in enumerate(lay["connectors"]):
        out[f"pick:{k}"] = stand_for(x, y, -math.pi / 2)
    for kind in ("good", "straight"):
        for k, s in enumerate(lay["spots"][kind]):
            out[f"{kind}:{k}"] = place_pose(lay, s)
    sx, sy = sigil(lay)
    out["sigil"] = stand_for(sx, sy, math.pi / 2)
    return out
