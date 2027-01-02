"""The planning office in numbers: the room, the landscape table, the tray, the supply shelf, the pieces, and where the robot stands. No simulator needed.

The room is 6 m by 5.6 m, inside. x points east, y north, z up.

    tray      east wall          the deal: five pieces in a row, the first one in the south
    table     middle, north      an island with the board of 6 by 6 cells at its south edge and the start button to the right of it
    supply    west wall          a shelf with finished pieces that are not dealt

The player stands south of the table. Column 0 of the board is in the west, row 0 is the one next to the player.
plan(seed) says what lies on the board, which pieces are dealt, and where the plans lay them. Lengths in metres, angles in radians.
"""

import math
import random

from env.rules import COLS, ROWS, Game, connected, kind, neighbours

ROOM = (0.0, 6.0, 0.0, 5.6)      # inside of the walls: x0, x1, y0, y1
WALL_T = 0.15
WALL_H = 2.9
COUNTER_Z = 0.90                 # top of the table, the tray, and the shelf
TABLE = (2.00, 4.00, 3.60, 4.60)             # x0, x1, y0, y1
TRAY = (5.40, 6.00, 0.95, 3.45)
SUPPLY = (0.00, 0.60, 1.30, 3.10)
DESKS = (1.0, 5.0, 0.0, 0.70)                # drawing desks along the south wall, not used by the task
BOOKS = (0.35, 5.65, 5.28, 5.60)             # and a low bookcase under the windows of the north wall

INSET = 0.15                     # m from the front edge of the tray to the middle of a piece
STAND_OFF = 0.58                 # m from the front edge of a counter to the centre of the base. Base half length 0.48
REACH = INSET + STAND_OFF        # 0.73 m from the centre of the base to the middle of the work
BACK_OUT = 0.40                  # m the base backs away from a counter before it turns

CELL = 0.055                     # m: the grid of the board
TILE = 0.048                     # m: the side of the foot of a piece, so that 7 mm stay free between two pieces
TILE_H = 0.010                   # m: how thick the foot is
PEG = 0.014                      # m: side of the square peg that every piece has in its middle, for the fingers
TALL = 0.078                     # m: the height of a piece with its peg
MODEL_TOP = 0.048                # m: nothing but the peg is higher than this
BOARD_Z = COUNTER_Z + 0.008      # top of the board
BOARD_X0, BOARD_Y0 = 3.0 - COLS * CELL / 2, TABLE[2] + 0.05      # the corner of column 0 and row 0
START_BUTTON = (3.50, TABLE[2] + 0.15)
BUTTON = (0.022, 0.012, 0.010)   # radius of the cap, half its height, and its travel
BUTTON_TOP = COUNTER_Z + BUTTON[2] + 2 * BUTTON[1] + 0.001   # top of a cap that is not pressed

TRAY_X = TRAY[0] + INSET
TRAY_SLOTS = [1.30, 1.75, 2.20, 2.65, 3.10]  # y of the five places, the first piece of the deal first
SUPPLY_X = SUPPLY[1] - INSET
SUPPLY_SLOTS = [1.75, 2.20, 2.65]
SUPPLY_KINDS = ["tree", "tree", "bush"]
SPARE = {"bush": 2, "tree": 2, "hut": 2, "house": 1}     # pieces that wait out of sight until a merge makes one appear
MASS = 0.10                      # kg of a piece
LANE_Y = 2.40                    # the base passes the table south of this line on its way from the tray to the shelf
START = (3.0, 2.0, math.pi / 2)  # where the robot stands when the round begins


def middle(cell):
    """The middle of a cell: x, y."""
    return BOARD_X0 + (cell[0] + 0.5) * CELL, BOARD_Y0 + (cell[1] + 0.5) * CELL


def _pair(rng, c, taken):
    """Two free cells that hang together with c: both next to it, or one next to it and the other next to that one."""
    near = [n for n in neighbours(c) if n not in taken]
    if not near:
        return None
    a = rng.choice(near)
    more = [n for n in {*neighbours(a), *neighbours(c)} if n not in taken and n not in (a, c)]
    return [a, rng.choice(sorted(more))] if more else None


def play(board, moves, spare=None, off=()):
    """Plays moves of (piece, cell) by the rules alone. Returns the game after them."""
    g = Game(board, [p for p, _ in moves], spare, off)
    g.happen("start_pressed")
    for p, cell in moves:
        g.happen("rests_on_cell", piece=p, cell=cell)
        g.finish_chain()
    return g


def _draw(rng):
    """One try at a layout, or None if it does not fit together."""
    good = (rng.randrange(COLS), rng.randrange(ROWS))       # where the last grass has to go
    grass = _pair(rng, good, {good})
    bush = grass and _pair(rng, good, {good, *grass})
    tree = bush and _pair(rng, good, {good, *grass, *bush})
    if not tree:
        return None
    rng.shuffle(bush)
    rng.shuffle(tree)
    bad = rng.choice(grass)                                 # where the losing plan lays the last grass
    board = {bush[0]: "bush_1", tree[0]: "tree_1"}
    used = {good, *grass, *bush, *tree}
    # stray pieces that no plan needs: a bush next to the bad cell where there is room, and a grass, a tree, and a hut elsewhere
    kinds = {good: "grass", **{c: "grass" for c in grass}, **{c: "bush" for c in bush}, **{c: "tree" for c in tree}}
    for name in ("bush_3", "grass_4", "tree_3", "hut_1"):
        what = kind(name)
        free = [(c, r) for c in range(COLS) for r in range(ROWS) if (c, r) not in used and all(kinds.get(n) != what for n in neighbours((c, r)))]
        if what in ("bush", "tree"):       # so far from the waiting one that no single piece connects the two: a hut always needs all three merges
            x, y = {"bush": bush, "tree": tree}[what][0]
            free = [f for f in free if good not in neighbours(f) and abs(f[0] - x) + abs(f[1] - y) >= 3]
        if what == "bush":
            free = [f for f in free if bad in neighbours(f)] or free
        if not free:
            return None
        spot = rng.choice(free)
        board[spot], kinds[spot] = name, what
        used.add(spot)
    first = [("bush_2", bush[1]), ("tree_2", tree[1]), ("grass", grass[0]), ("grass", grass[1])]
    rng.shuffle(first)
    deal, win, lose, k = [], [], [], 0
    for name, cell in first:
        if name == "grass":
            k += 1
            name = f"grass_{k}"
        deal.append(name)
        win.append(cell)
        lose.append(good if cell == bad else cell)
    return {"board": board, "deal": deal + ["grass_3"], "win": win + [good], "lose": lose + [bad], "good": good, "bad": bad}


def spares():
    return {k: [f"{k}_s{i}" for i in range(1, n + 1)] for k, n in SPARE.items()}


def plan(seed):
    """What lies on the board, which pieces are dealt, where the plans lay them, and where every piece lies, for one seed.

    The seed draws the cell where the last grass has to go, and around it the two other cells of the grass, a pair of cells for
    bushes, and a pair for trees. One bush and one tree of these lie there from the start, the others are dealt. `win` and `lose`
    list the cells of the five dealt pieces. They are the same cells, with the last grass and one of the other two exchanged.
    Draws are repeated until the rules say that the first order builds a hut, the second does not, and that it would if the new
    piece could choose its cell.
    """
    rng = random.Random(seed)     # the standard library, so that the layouts need no numpy
    while True:
        lay = _draw(rng)
        if lay is None:
            continue
        ways = {w: list(zip(lay["deal"], lay[w])) for w in ("win", "lose")}
        win, lose = play(lay["board"], ways["win"]), play(lay["board"], ways["lose"])
        off = play(lay["board"], ways["lose"], off=["merge_at_last"])
        if (win.completed and win.merges == 3 and win.laid == 5 and lose.reason == "goal_missed" and lose.merges == 1 and off.completed
                and off.merges == 3):
            break
    place = lambda names, xs, ys: [{"name": n, "x": round(x + rng.uniform(-0.01, 0.01), 4), "y": round(y + rng.uniform(-0.01, 0.01), 4),
                                    "yaw": round(rng.uniform(-0.15, 0.15), 3)} for n, x, y in zip(names, xs, ys)]
    supply = [f"{k}_u{i}" for i, k in enumerate(SUPPLY_KINDS, start=1)]
    return {"seed": seed, **lay, "supply": supply, "tray_pieces": place(lay["deal"], [TRAY_X] * 5, TRAY_SLOTS),
            "supply_pieces": place(supply, [SUPPLY_X] * 3, SUPPLY_SLOTS)}


def pieces(lay):
    """Every piece of the scene as (name, x, y, z of its foot, yaw). The spare ones wait in rows far outside the room."""
    out = [(n, *middle(c), BOARD_Z, 0.0) for c, n in lay["board"].items()]
    out += [(p["name"], p["x"], p["y"], COUNTER_Z, p["yaw"]) for p in lay["tray_pieces"] + lay["supply_pieces"]]
    return out + [(n, *parked(n), 0.0, 0.0) for names in spares().values() for n in names]


def parked(name):
    """Where a piece waits that is not in the game: on a hidden plate outside the room, each at its own place."""
    k = sum(ord(ch) * (i + 1) for i, ch in enumerate(name))
    return -20.0 - 0.1 * (k % 41), 0.1 * (k // 41)


# --- where the robot stands ---
def stand_at(station, x, y):
    """The pose of the base in front of (x, y) at the tray, the supply shelf, or the table."""
    if station == "tray":
        return (TRAY[0] - STAND_OFF, y, 0.0)
    if station == "supply":
        return (SUPPLY[1] + STAND_OFF, y, math.pi)
    if station == "table":
        return (x, TABLE[2] - STAND_OFF, math.pi / 2)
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
    a, b = backed(start), backed(goal)
    along_x = round(math.sin(start[2])) == 0 and round(math.sin(goal[2])) == 0
    if along_x and max(a[1], b[1]) > LANE_Y:           # between the tray and the shelf: south around the table
        return [a, (a[0], min(a[1], LANE_Y), a[2]), (b[0], min(b[1], LANE_Y), b[2]), b, goal]
    return [a, b, goal]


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
    """Boxes on the floor as (x0, x1, y0, y1): the counters, the furniture, and the walls."""
    x0, x1, y0, y1 = ROOM
    t = WALL_T
    return {
        "tray": TRAY, "table": TABLE, "supply shelf": SUPPLY, "desks": DESKS, "bookcase": BOOKS,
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
    out = {"start": START, "button": stand_at("table", *START_BUTTON)}
    for p in lay["tray_pieces"]:
        out[f"tray:{p['name']}"] = stand_at("tray", p["x"], p["y"])
    for p in lay["supply_pieces"]:
        out[f"supply:{p['name']}"] = stand_at("supply", p["x"], p["y"])
    for c in range(COLS):
        out[f"board:{c}"] = stand_at("table", middle((c, 0))[0], 0)
    return out
