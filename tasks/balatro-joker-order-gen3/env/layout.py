"""The card room in numbers: the room, the two tables, the places for cards, and where the robot stands. No simulator needed.

The room is 6 m by 5 m, inside. x points east, y north, z up.

    side table   west wall     the discard tray in the south, then the eight cards of the hand, then the tray with the three Jokers
    card table   north wall    a front row of five places for the cards to play, a back row of five Joker slots, the play button to the right

The player stands south of the card table, so left is west, and slot 1 of each row is the one furthest west.
plan(seed) says which cards and Jokers there are, where they lie, and which blind has to be beaten. Lengths in metres, angles in radians.
"""

import math
import random
from itertools import combinations, permutations

from env.rules import ANTES, BLINDS, JOKERS, JOKER_SLOTS, PLAY_SLOTS, RANKS, SUITS, rank, score

ROOM = (0.0, 6.0, 0.0, 5.0)      # inside of the walls: x0, x1, y0, y1
WALL_T = 0.15
WALL_H = 2.9
COUNTER_Z = 0.90                 # top of both tables
SIDE = (0.0, 0.60, 0.8, 4.2)                 # x0, x1, y0, y1
TABLE = (2.05, 3.95, 4.30, 5.0)
BAR = (0.9, 5.1, 0.0, 0.75)                  # a bar along the south wall, not used by the task
SHELVES = (5.45, 6.0, 1.3, 4.4)              # and bookshelves along the east wall

INSET = 0.15                     # m from the front edge of the side table to the middle of a card
STAND_OFF = 0.58                 # m from the front edge of a table to the centre of the base. Base half length 0.48
REACH = INSET + STAND_OFF        # 0.73 m from the centre of the base to the middle of the work
BACK_OUT = 0.40                  # m the base backs away from a table before it turns

CARD = (0.060, 0.090, 0.014)     # m: a card in its case, width, length, thickness. The fingers hold it by its long sides
MASS = 0.08                      # kg of a card in its case
STAND = (0.044, 0.070, 0.030)    # m: the small stand under every place, narrower than a card, so that the fingers fit beside it
TOP_Z = COUNTER_Z + STAND[2]     # the foot of a card that lies on its stand
REST_Z = TOP_Z + CARD[2] / 2     # and its middle

PITCH = 0.125                    # m between two places of a row on the card table
ROWS = {"play": (PLAY_SLOTS, TABLE[2] + 0.10), "jokers": (JOKER_SLOTS, TABLE[2] + 0.235)}
SLOTS = {(row, k): (3.0 + (k - (n - 1) / 2) * PITCH, y) for row, (n, y) in ROWS.items() for k in range(n)}
PLAY_BUTTON = (3.52, TABLE[2] + 0.16)
BUTTON = (0.022, 0.012, 0.010)   # radius of the cap, half its height, and its travel
BUTTON_TOP = COUNTER_Z + BUTTON[2] + 2 * BUTTON[1] + 0.001   # top of a cap that is not pressed

SIDE_X = SIDE[1] - INSET
DISCARD_Y = 1.24
HAND_Y = [round(1.52 + 0.16 * k, 3) for k in range(8)]       # 1.52 to 2.64
TRAY_Y = [round(2.96 + 0.16 * k, 3) for k in range(3)]       # 2.96 to 3.28
START = (3.0, 2.5, math.pi / 2)  # where the robot stands when the round begins


def multiplies(joker):
    return JOKERS[joker][0] == "times"


def chips(cards, jokers):
    c, m, _ = score(cards, jokers)
    return c * m


def levels():
    """Every choice of one multiplying Joker, two adding ones, a rank, and a blind, where three cards of that rank beat the
    blind with the multiplying Joker on the right, and miss it with a Joker that adds to its right."""
    out = []
    times, adds = [j for j in JOKERS if multiplies(j)], [j for j in JOKERS if not multiplies(j)]
    for x in times:
        for two in combinations(adds, 2):
            for r in RANKS:
                three = [r + s for s in SUITS[:3]]
                right = chips(three, [*two, x])
                wrong = max(chips(three, o) for o in permutations([*two, x]) if o[-1] != x)
                for ante, base in ANTES.items():
                    for name, by in BLINDS.items():
                        if wrong < base * by <= right:
                            out.append({"times": x, "adds": list(two), "rank": r, "ante": ante, "blind": name, "goal": int(base * by)})
    return out


def best_wrong(hand, jokers, x):
    """The most chips that any one to five cards of the hand can give over every row of Jokers in which one that adds
    stands to the right of the multiplying one, or in which the multiplying one is missing."""
    rows = [o for n in range(len(jokers) + 1) for o in permutations(jokers, n) if x not in o or o[-1] != x]
    return max(chips(list(c), o) for n in range(1, 6) for c in combinations(hand, n) for o in rows)


def plan(seed):
    """The cards, the Jokers, and the blind of one seed, and where everything lies.

    The seed draws one of levels(), the suits, five more cards of five other ranks, the order of the hand, and the order of the Jokers on
    their tray, where the multiplying one lies first or second. It draws again if other cards of the hand could beat the blind with the
    Jokers in a wrong order. The fourth card of the rank lies in the discard tray.
    """
    rng = random.Random(seed)     # the standard library, so that the layouts need no numpy
    while True:
        level = rng.choice(levels())
        suits = rng.sample(SUITS, 4)
        three, fourth = [level["rank"] + s for s in suits[:3]], level["rank"] + suits[3]
        others = [r + rng.choice(SUITS) for r in rng.sample([r for r in RANKS if r != level["rank"]], 5)]
        hand = three + others
        rng.shuffle(hand)
        tray = rng.sample(level["adds"], 2)
        tray.insert(rng.randrange(2), level["times"])
        if best_wrong(hand, tray, level["times"]) < level["goal"]:
            break
    spots = [(c, y) for c, y in zip(hand, HAND_Y)] + [(j, y) for j, y in zip(tray, TRAY_Y)] + [(fourth, DISCARD_Y)]
    items = [{"name": n, "x": round(SIDE_X + rng.uniform(-0.005, 0.005), 4), "y": round(y + rng.uniform(-0.005, 0.005), 4),
              "yaw": round(math.pi / 2 + rng.uniform(-0.08, 0.08), 3)} for n, y in spots]
    return {"seed": seed, **level, "hand": hand, "tray": tray, "discarded": [fourth], "three": [c for c in hand if rank(c) == level["rank"]], "items": items}


# --- where the robot stands ---
def stand_at(station, x, y):
    """The pose of the base in front of (x, y) at the side table or at the card table."""
    if station == "side":
        return (SIDE[1] + STAND_OFF, y, math.pi)
    if station == "table":
        return (x, TABLE[2] - STAND_OFF, math.pi / 2)
    raise ValueError(station)


def backed(pose):
    """The same pose, BACK_OUT away from its table, where the base can turn freely."""
    x, y, yaw = pose
    return (x - BACK_OUT * math.cos(yaw), y - BACK_OUT * math.sin(yaw), yaw)


def same_station(a, b):
    return abs(((a[2] - b[2]) + math.pi) % (2 * math.pi) - math.pi) < 1e-6


def route(start, goal):
    """From one pose to another. Along the same table it slides sideways, else it backs out, turns, and drives in."""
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
    """Boxes on the floor as (x0, x1, y0, y1): the two tables, the bar, the shelves, and the walls."""
    x0, x1, y0, y1 = ROOM
    t = WALL_T
    return {
        "side table": SIDE, "card table": TABLE, "bar": BAR, "shelves": SHELVES,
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
    out = {"start": START, "button": stand_at("table", *PLAY_BUTTON)}
    for p in lay["items"]:
        out[f"side:{p['name']}"] = stand_at("side", p["x"], p["y"])
    for k in range(PLAY_SLOTS):
        out[f"slot:{k}"] = stand_at("table", *SLOTS["play", k])
    return out
