"""The arcade room in numbers: the room, the Tetris machine, the rack, the pieces, and where the robot stands. No simulator needed.

The room is 6 m by 5 m, inside. x points east, y north, z up.

    rack       west wall     the queue: five pieces in a row, the front of the queue in the south
    machine    north wall    a table with the well lying flat in it, the hold plate to its left, the start button to its right

The player stands south of the machine. Column 0 of the well is in the west, row 0 is the one next to the player.
plan(seed) says what lies in the well, which pieces come, and where they lie. Lengths in metres, angles in radians.
"""

import math
import random

from env.rules import COLS, ROWS, SHAPES, clear, drop, turned

ROOM = (0.0, 6.0, 0.0, 5.0)      # inside of the walls: x0, x1, y0, y1
WALL_T = 0.15
WALL_H = 2.9
COUNTER_Z = 0.90                 # top of both counters
RACK = (0.0, 0.60, 0.8, 4.2)                 # x0, x1, y0, y1
MACHINE = (2.05, 3.95, 4.30, 5.0)
CABINETS_S = (0.9, 5.1, 0.0, 0.75)           # a row of arcade cabinets along the south wall, not used by the task
CABINETS_E = (5.25, 6.0, 1.3, 4.4)           # and one along the east wall

INSET = 0.15                     # m from the front edge of the rack to the middle of a piece
STAND_OFF = 0.58                 # m from the front edge of a counter to the centre of the base. Base half length 0.48
REACH = INSET + STAND_OFF        # 0.73 m from the centre of the base to the middle of the work
BACK_OUT = 0.40                  # m the base backs away from a counter before it turns

CELL = 0.040                     # m: the grid of the well
BLOCK = 0.036                    # m: the side of one block, so that 4 mm stay free between two pieces
THICK = 0.030                    # m: how thick a piece is
GRIP = (0.028, 0.032)            # m: side and height of the square knob on a piece, which the fingers hold
WELL_Z = COUNTER_Z + 0.006       # the floor of the well and the top of the hold plate
WELL_X0, WELL_Y0 = 3.0 - COLS * CELL / 2, MACHINE[2] + 0.07      # the corner of column 0 and row 0
HOLD = (2.50, MACHINE[2] + 0.15, 0.10)       # x, y, and half side of the hold plate
START_BUTTON = (3.50, MACHINE[2] + 0.15)
BUTTON = (0.022, 0.012, 0.010)   # radius of the cap, half its height, and its travel
BUTTON_TOP = COUNTER_Z + BUTTON[2] + 2 * BUTTON[1] + 0.001   # top of a cap that is not pressed

RACK_X = RACK[1] - INSET
RACK_SLOTS = [1.50, 2.00, 2.50, 3.00, 3.50]  # y of the five places, the front of the queue first
NAMES = list(SHAPES)
MASS = 0.10                      # kg of a piece
START = (3.0, 2.5, math.pi / 2)  # where the robot stands when the round begins
FILL = 4                         # rows that the round can clear


def offsets(name):
    """The middles of the four blocks of a piece as it is dealt, in m from the middle of its mass, where the knob sits."""
    cells = SHAPES[name]
    mx, my = sum(c for c, _ in cells) / 4, sum(r for _, r in cells) / 4
    return [((c - mx) * CELL, (r - my) * CELL) for c, r in cells]


def middle(cells):
    """Where the knob of a piece has to go so that the piece fills these cells: x, y."""
    return (WELL_X0 + (sum(c for c, _ in cells) / 4 + 0.5) * CELL, WELL_Y0 + (sum(r for _, r in cells) / 4 + 0.5) * CELL)


def _lift(rng, heights, well, name):
    """Takes one piece of that shape off the top of the columns, at a random place and turn. Returns (turns, column) or None.

    What can be lifted straight up can also be dropped there, and it leaves no gap, because each column is cut from its top.
    """
    spots = []
    for turns in range({"O": 1, "S": 2, "Z": 2}.get(name, 4)):
        shape = turned(name, turns)
        for col in range(COLS - max(c for c, _ in shape)):
            for row in range(FILL):
                cells = [(col + c, row + r) for c, r in shape]
                by_col = {c: [r for cc, r in cells if cc == c] for c, _ in cells}
                if well not in by_col and all(max(rs) == heights[c] - 1 for c, rs in by_col.items()):
                    spots.append((turns, col, {c: len(rs) for c, rs in by_col.items()}))
    if not spots:
        return None
    turns, col, taken = rng.choice(spots)
    for c, n in taken.items():
        heights[c] -= n
    return turns, col


def play(stack, moves):
    """Plays moves of (name, turns, column) by the rules alone. Returns how many lines each one cleared."""
    board, out = {tuple(c): "stack" for c in stack}, []
    for name, turns, col in moves:
        cells = drop(board, name, turns, col)
        if cells is None:
            return None
        board.update({c: name for c in cells})
        board, full = clear(board)
        out.append(len(full))
    return out


def plan(seed):
    """What lies in the well, which pieces come, where they go, and where they lie on the rack, for one seed.

    The seed draws an open column and fills the other nine four rows high. Then it lifts four different tetrominoes off,
    one after the other. What is left is the stack, and the four pieces are dealt in the opposite order. The I piece comes third. Draws are repeated until the four lines clear at once if the I
    piece goes last, and in steps if it goes third. `places` is a column and a turn for each piece, used by the plans.
    """
    rng = random.Random(seed)     # the standard library, so that the layouts need no numpy
    while True:
        well = rng.randrange(COLS)
        heights = [0 if c == well else FILL for c in range(COLS)]
        four = rng.sample([n for n in NAMES if n != "I"], 4)
        moves = []
        for name in reversed(four):        # the last one played is the first one lifted
            spot = _lift(rng, heights, well, name)
            if spot is None:
                break
            moves.insert(0, (name, *spot))
        if len(moves) < 4:
            continue
        stack = [(c, r) for c in range(COLS) for r in range(heights[c])]
        i = ("I", 1, well)
        late, early = play(stack, moves + [i]), play(stack, moves[:2] + [i] + moves[2:])
        if late == [0, 0, 0, 0, 4] and early and sum(early) == 4 and max(early) < 4 and early[2] > 0:
            break
    queue = four[:2] + ["I"] + four[2:]
    pieces = [{"name": n, "slot": k, "x": round(RACK_X + rng.uniform(-0.01, 0.01), 4), "y": round(RACK_SLOTS[k] + rng.uniform(-0.01, 0.01), 4),
               "yaw": round(math.pi / 2 + rng.uniform(-0.15, 0.15), 3)} for k, n in enumerate(queue)]
    places = {n: (turns, col) for n, turns, col in moves + [i]}
    return {"seed": seed, "well": well, "stack": stack, "queue": queue, "places": places, "early_lines": early, "pieces": pieces}


# --- where the robot stands ---
def stand_at(station, x, y):
    """The pose of the base in front of (x, y) at the rack or at the machine."""
    if station == "rack":
        return (RACK[1] + STAND_OFF, y, math.pi)
    if station == "machine":
        return (x, MACHINE[2] - STAND_OFF, math.pi / 2)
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
    """Boxes on the floor as (x0, x1, y0, y1): the two counters, the cabinets, and the walls."""
    x0, x1, y0, y1 = ROOM
    t = WALL_T
    return {
        "rack": RACK, "machine": MACHINE, "south cabinets": CABINETS_S, "east cabinets": CABINETS_E,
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
    out = {"start": START, "hold": stand_at("machine", *HOLD[:2]), "button": stand_at("machine", *START_BUTTON)}
    for p in lay["pieces"]:
        out[f"rack:{p['name']}"] = stand_at("rack", p["x"], p["y"])
    for c in range(COLS):
        out[f"well:{c}"] = stand_at("machine", WELL_X0 + (c + 0.5) * CELL, 0)
    return out
