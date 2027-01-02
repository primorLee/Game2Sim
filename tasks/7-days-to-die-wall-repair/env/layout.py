"""Where everything stands. Needs no simulator, so many layouts can be scanned in a second.

The yard lies south of the wall. The wall runs from west to east, in modules of 1 m, as the blocks of the game do.
The robot works with the wall on its left, so that the hammer in its right-handed holder is away from the wall.
The yard is closed on all sides. The horde can only come in where the wall gives way.
"""

import math
import random

MODULES, PITCH = 9, 1.0  # the wall has nine blocks of 1 m
DAMAGED = 6  # of them are damaged
LACK = (250, 350, 450)  # points that a damaged block can lack, of 500
WALL_Y = 4.0  # m, the face of the wall that looks into the yard. Its posts and rails are on the other side
# The wood of a repair is a panel: three planks on a cleat. The cleat is what the gripper holds and what the hammer strikes.
PANEL = (0.20, 0.01, 0.13)  # m, half the length along the wall, half the thickness, and half the height of the planks
CLEAT = (0.02, 0.02, 0.13)  # m, half the size of the cleat, which stands on the side of the planks that looks into the yard
CLEAT_OFF = PANEL[1] + CLEAT[1]  # m from the middle of the planks to the middle of the cleat
HOLD = 0.10  # m above the middle of the panel, where the pads hold the cleat
# Every damaged block has a ledge under its hole, with a wall at each end and two sprung clips over the place of a panel that closes the hole.
LEDGE = 0.78  # m, the top of the ledge above the ground
PANEL_HIGH = LEDGE + PANEL[2]  # the middle of a panel on the ledge, and of the hole
LEDGE_DEEP = 0.115  # m, how far the ledge stands out of the wall
TRAVEL = 0.045  # m, how far the hammer has to drive a panel
HOME_Y = WALL_Y - PANEL[1]  # the middle of the planks of a panel that lies flat against the wall
SET_Y = HOME_Y - TRAVEL  # and of one that was just set onto the ledge
SNAP = 0.0045  # m, the clips stand this far in front of a panel that is home. Their round noses lie on its front edge and press it against the wall
CLIPS = 0.12  # m from the middle of the ledge to each of the two clips
# m, where the robot stands to strike, seen from the middle of the hole: behind it along the wall, and how far its middle is from the wall
BACK, OFF_WALL = 0.808, 0.40  # the head meets the near half of the cleat, so that the hand, which is wider than the head, passes beside it
AHEAD = 0.053  # m further along the wall, where it stands to set the panel, because that is easier to reach
LANE = 0.50  # m more away from the wall, where the robot has room to turn
SHELF, SHELF_HALF = 0.42, (0.40, 0.22)  # m, the top of the store, and half its size along and across
SHELF_FAR = 0.71  # m from the middle of the base to the panels on the store
ROWS = (-0.20, -0.12, -0.04, 0.04, 0.12, 0.20)  # m, the cleats of the panels on the store, from the right to the left of the robot
DOCK = 0.40  # m, how far the robot backs away from the store before it turns
STORE_Y = 0.0
YARD = (-5.5, 5.5, -1.0, WALL_Y)  # m, west, east, south, north. The fences stand 0.28 m outside of this


def layout(seed):
    rng = random.Random(f"layout-{seed}")
    west = -(MODULES - 1) * PITCH / 2
    damaged = sorted(rng.sample(range(MODULES), DAMAGED))
    sx = round(rng.uniform(-2.5, 2.5), 3)
    missing = [rng.choice(LACK) for _ in damaged]
    return {"modules": [round(west + k * PITCH, 3) for k in range(MODULES)], "damaged": damaged,
            "missing": missing, "holes": holes(seed, missing), "store": (sx, STORE_Y), "start": (round(rng.uniform(-2.0, 2.0), 3), 1.8)}


CELLS = 16  # a hole is given in strips of 25 mm, from west to east
CELL = 0.025  # m
KINDS = ("round", "slash", "tall", "low", "corner", "twin")  # every damaged block of a wall has another one


def holes(seed, missing):
    """The shape of the hole in each damaged block: for every strip the lower and the upper edge, in m above the ground, or None where the wall is whole.

    A block that lacks more points has a larger hole. A panel covers every one of them, with 15 mm to spare.
    """
    rng = random.Random(f"holes-{seed}")
    kinds, out = list(KINDS), []
    rng.shuffle(kinds)
    for kind, lack in zip(kinds, missing):
        size, side = {250: .78, 350: .89, 450: 1.0}[lack], rng.choice((-1, 1))
        rows = []
        for c in range(CELLS):
            x = side * (c - (CELLS - 1) / 2) * CELL / (.185 * size)  # -1 to 1 over the largest hole
            low, high = {"round": (-math.sqrt(max(0, 1 - (x / .78) ** 2)), math.sqrt(max(0, 1 - (x / .78) ** 2))), "slash": (.62 * x - .42, .62 * x + .42),
                         "tall": (-1, .95) if abs(x) < .45 else (0, 0), "low": (-.72, .02 + .22 * math.cos(3 * x)), "corner": (-.9, .9 - 1.5 * (x + 1) / 2 * 1.15),
                         "twin": (-.8, .25) if x < -.22 else (-.2, .85) if x > .22 else (0, 0)}[kind]
            if abs(x) > 1 or high - low < .15:
                rows.append(None)
                continue
            half = .115 * size  # a torn edge, but never outside of what a panel covers
            rows.append(tuple(round(PANEL_HIGH + half * max(-1, min(1, e + rng.uniform(-.09, .09))), 4) for e in (low, high)))
        out.append(rows)
    return out


TALL = (1.66, 1.84)  # m, how high the boards of the wall are
PLANKS = 8  # boards in one block


def boards(lay, n):
    """The boards of damaged block number n, as pieces that can come off: a name, the west and the east edge, and the lower and the upper edge of each of its strips.

    A board that the hole goes through is two pieces, one that hangs on the upper rail and one that stands at the lower one.
    """
    rng = random.Random(f"boards-{lay['modules'][lay['damaged'][n]]}-{n}")
    middle, wide, out = lay["modules"][lay["damaged"][n]], PITCH / PLANKS, []
    for j in range(PLANKS):
        west, top = middle - PITCH / 2 + wide * j, round(rng.uniform(*TALL), 3)
        first = round((west - middle + CELLS * CELL / 2) / CELL)
        spans = [lay["holes"][n][c] if 0 <= c < CELLS else None for c in range(first, first + round(wide / CELL))]
        if not any(spans):
            out.append((f"{n}_{j}", west, west + wide, [(.015, top)] * len(spans)))
            continue
        near = [spans[min((k for k, q in enumerate(spans) if q), key=lambda k: abs(k - c))] for c in range(len(spans))]
        cut = [q if q else (sum(near[c]) / 2,) * 2 for c, q in enumerate(spans)]
        out.append((f"{n}_{j}a", west, west + wide, [(.015, q[0]) for q in cut]))
        out.append((f"{n}_{j}b", west, west + wide, [(q[1], top) for q in cut]))
    return out


def stakes(lay):
    """The sharpened logs outside the wall, from the ground to the tip. In front of a damaged block they are gone, because the last horde came that way."""
    rng, out, x = random.Random("stakes"), [], lay["modules"][0] - .9
    while x < lay["modules"][-1] + .95:
        lean, thick = rng.gauss(0, .06), rng.uniform(.04, .052)
        if all(abs(x - lay["modules"][k]) > .62 for k in lay["damaged"]):
            out.append(((round(x, 3), WALL_Y + .60, -.05), (round(x + lean, 3), round(WALL_Y + 1.50 + rng.uniform(-.1, .12), 3), round(1.12 + rng.uniform(-.14, .14), 3)), round(thick, 4)))
        x += .36
    return out


def block_stand(lay, k):
    """Where the robot stands to strike damaged block number k, and the point in the lane before it. It looks east at both."""
    x = lay["modules"][lay["damaged"][k]] - BACK
    y = WALL_Y - OFF_WALL
    return (x, y), (x, y - LANE)


def store_stand(lay):
    """Where the robot stands at the store, looking south, and the point before it."""
    sx, sy = lay["store"]
    return (sx, sy + SHELF_FAR), (sx, sy + SHELF_FAR + DOCK)


def shelf_place(lay, row):
    """Where the cleat of panel number `row` stands on the store."""
    sx, sy = lay["store"]
    return sx + ROWS[row], sy
