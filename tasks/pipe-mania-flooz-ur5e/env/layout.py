"""The workshop in numbers: the room, the bench, the board, the dispenser, the route, and where the robot stands.

No simulator needed. The workshop is 6 m by 4.5 m inside. x points east, y north, z up. A workbench of 0.90 m
stands along the north wall. On it, from west to east:

    dispenser   a wooden rack with the queue of pipe tiles in a row. The front of the queue is its east end
    board       a steel plate with 5 x 5 sockets, 80 mm apart, with the fixed start piece and end piece
    valve       a red push button that lets the flooz run fast (the "fast flow" of the game)

The robot stands south of the bench and faces north. plan(seed) gives the rows of the start and end piece, the route
of the pipeline that fits the queue, and the queue. Lengths in metres, angles in radians.
"""

import math
import random

ROOM = (0.0, 6.0, 0.0, 4.5)        # inside of the walls: x0, x1, y0, y1
WALL_T = 0.15
WALL_H = 3.0
BENCH_Z = 0.90                      # top of the workbench
BENCH = (0.6, 4.6, 4.5 - 0.80, 4.5)  # x0, x1, y0, y1 of the workbench, 0.80 m deep
FRONT = BENCH[2]                    # y of the front edge of the bench

# the board: 5 x 5 sockets. Row 0 is nearest the robot, column 0 is the west one
ROWS, COLS = 5, 5
PITCH = 0.08                        # m between the centres of two sockets
BOARD_X = 2.70                      # x of the centre of column 2
ROW0_INSET = 0.09                   # m from the front edge of the bench to the centre of row 0
PLATE_T = 0.010                     # the steel plate of the board
BOARD_Z = BENCH_Z + PLATE_T         # where a tile stands on the board

TILE = (0.027, 0.027, 0.012)        # half sizes of a pipe tile: 54 x 54 x 24 mm (own choice)
TILE_MASS = 0.06

# the dispenser: a rack of QUEUE_MAX places, 0.10 m apart. Place 0 is the front of the queue, nearest the board
QUEUE_MAX = 10
RACK_X0 = 2.10                      # x of place 0
RACK_STEP = 0.10                    # place k is at RACK_X0 - k * RACK_STEP
RACK_INSET = 0.12
RACK_T = 0.008                      # the floor of the rack
RACK_Z = BENCH_Z + RACK_T

VALVE = (3.25, FRONT + 0.12)        # x, y of the valve button
BUTTON = (0.024, 0.012, 0.010)      # radius of the cap, half its height, and its travel
BUTTON_TOP = BENCH_Z + BUTTON[2] + 2 * BUTTON[1] + 0.001

STAND_OFF = 0.50                    # m from the front edge of the bench to the centre of the base. Base half length 0.48
START = (2.40, FRONT - STAND_OFF - 0.35, math.pi / 2)    # where the robot stands when the round begins

# the pieces: which sides are open. N is +y (away from the robot), S is -y, E is +x, W is -x
DIRS = {"N": (1, 0), "S": (-1, 0), "E": (0, 1), "W": (0, -1)}      # (d row, d column)
OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}
PIECES = {"H": "EW", "V": "NS", "NE": "NE", "NW": "NW", "SE": "SE", "SW": "SW"}
MIN_PIECES = 7                      # the minimum length of this level, pieces the flooz flows through (own choice)
ROUTE_LEN = (8, 10)                 # the route the seed picks has 8 to 10 pieces, so there is one to three to spare


def cell_xy(r, c):
    return (BOARD_X + (c - 2) * PITCH, FRONT + ROW0_INSET + r * PITCH)


def rack_xy(k):
    return (RACK_X0 - k * RACK_STEP, FRONT + RACK_INSET)


def piece_of(came_from, goes_to):
    """The piece whose two open sides are these two."""
    want = set(came_from + goes_to)
    for name, sides in PIECES.items():
        if set(sides) == want:
            return name
    raise ValueError(came_from + goes_to)


def _paths(start, goal, blocked, lo, hi):
    """Every simple path of lo..hi cells from start to goal over the board, without the blocked cells."""
    out = []

    def walk(path):
        here = path[-1]
        if here == goal:
            if lo <= len(path) <= hi:
                out.append(list(path))
            return
        if len(path) >= hi:
            return
        for dr, dc in DIRS.values():
            nxt = (here[0] + dr, here[1] + dc)
            if 0 <= nxt[0] < ROWS and 0 <= nxt[1] < COLS and nxt not in blocked and nxt not in path:
                path.append(nxt)
                walk(path)
                path.pop()

    walk([start])
    return out


def route_pieces(cells, start_cell, end_cell):
    """The piece of each cell of a route, from the side the flooz comes in to the side it leaves."""
    full = [start_cell] + cells + [end_cell]
    out = []
    for i in range(1, len(full) - 1):
        prev, here, nxt = full[i - 1], full[i], full[i + 1]
        came = next(d for d, v in DIRS.items() if (prev[0] - here[0], prev[1] - here[1]) == v)
        goes = next(d for d, v in DIRS.items() if (nxt[0] - here[0], nxt[1] - here[1]) == v)
        out.append(piece_of(came, goes))
    return out


def late_repeat(pieces):
    """The place in the queue of the last piece of the same kind as the first one (0 when it is the only one)."""
    return max(i for i, p in enumerate(pieces) if p == pieces[0])


_CACHE = {}


def candidates(rs, re):
    """The routes from the start piece in row rs (column 0) to the end piece in row re (column 4) that make a level.

    A route makes a level when it has 8 to 10 pieces and its first piece comes again at place 3 or later of the
    queue, so that building from the end fills the first cell late (own choice, so that the decision matters).
    """
    key = (rs, re)
    if key not in _CACHE:
        start_cell, end_cell = (rs, 0), (re, COLS - 1)
        paths = _paths((rs, 1), (re, COLS - 2), {start_cell, end_cell}, *ROUTE_LEN)
        good = []
        for p in paths:
            pieces = route_pieces(p, start_cell, end_cell)
            if late_repeat(pieces) >= 3:
                good.append((p, pieces))
        good.sort()
        _CACHE[key] = good
    return _CACHE[key]


def plan(seed):
    """The level of one seed: rows of the start and end piece, the route, and the queue of tiles in the dispenser.

    The queue holds the pieces of the route in the order the flooz reaches them, as the game's dispenser hands
    out pieces one after another. In the game the order is random, here the seed picks it (see RULES.md).
    """
    rng = random.Random(seed)       # the standard library, so that the layouts need no numpy
    rs = rng.randrange(ROWS)
    re = rng.randrange(ROWS)
    cells, pieces = rng.choice(candidates(rs, re))
    queue = []
    for k, p in enumerate(pieces):
        x, y = rack_xy(k)
        queue.append({"id": f"tile{k}", "piece": p, "place": k,
                      "x": round(x + rng.uniform(-0.004, 0.004), 4), "y": round(y + rng.uniform(-0.004, 0.004), 4)})
    return {"seed": seed, "start_cell": [rs, 0], "end_cell": [re, COLS - 1], "route": [list(c) for c in cells],
            "pieces": pieces, "queue": queue, "min_pieces": MIN_PIECES}


# --- where the robot stands: always facing north, in front of the bench, at the x of what it works on ---
def stand_at(x):
    return (x, FRONT - STAND_OFF, math.pi / 2)


def route(start, goal):
    """From one pose to another: it slides along the bench, or, from the start, drives straight in."""
    return [tuple(goal)]


def move_time(dist, turn, v, a, w, aw):
    """Time of a smooth move of `dist` metres and `turn` radians, within the limits of speed and acceleration."""
    def one(d, vmax, amax):
        if d <= 0:
            return 0.0
        # the smooth profile of skills._drive_to has peak speed 1.875 d / T and peak acceleration 5.77 d / T^2
        return max(1.875 * d / vmax, math.sqrt(5.7735 * d / amax))
    return max(one(dist, v, a), one(abs(turn), w, aw), 0.05)


BASE_HALF = (0.48, 0.395)


def base_corners(x, y, yaw, margin=0.0):
    c, s = math.cos(yaw), math.sin(yaw)
    hx, hy = BASE_HALF[0] + margin, BASE_HALF[1] + margin
    return [(x + c * a - s * b, y + s * a + c * b) for a, b in ((hx, hy), (hx, -hy), (-hx, -hy), (-hx, hy))]


def base_hits(x, y, yaw, margin=0.01):
    """Whether the outline of the base, grown by `margin`, reaches the bench or a wall. Returns the name or None."""
    xs = [p[0] for p in base_corners(x, y, yaw, margin)]
    ys = [p[1] for p in base_corners(x, y, yaw, margin)]
    if max(ys) > FRONT and min(xs) < BENCH[1] and max(xs) > BENCH[0]:
        return "bench"
    if min(xs) < ROOM[0] or max(xs) > ROOM[1] or min(ys) < ROOM[2] or max(ys) > ROOM[3]:
        return "wall"
    return None
