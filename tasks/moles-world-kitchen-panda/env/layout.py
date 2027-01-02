"""Where everything stands, in numbers. Needs no simulator.

The stations stand as in the kitchen of the game: single stoves in a row in the middle of the room, each with a round
clock, behind them the sinks and the fridges along the wall, and across the aisle a partition of posts and glass with
the serving window and an arched doorway to the guests. Sizes and looks are our own. What is seen of it is in look.py.
"""

import math
import random

from env.rules import DISHES

STEP, CONTROL = 0.002, 5  # s, physics steps per control step
DT = STEP * CONTROL
TOP = 0.80  # m, top of the prep table, the stoves and the shelf of the serving window
STAND = 0.62  # m from the middle of the base to what it works on
LINE = -STAND  # the robot drives along this line, in the aisle
PASS = 2 * LINE  # y of the pots in the serving window, across the aisle
WALL = 1.80  # y of the back wall
ROW = 0.35  # y of the back of the fridge, which stands in the row with the stoves
BAR = 0.15  # m, middle of the handle above the bottom of a pot
CARRY = TOP + BAR + 0.12  # m, height of the finger pads while driving
TUCK = 0.45  # m, how far the hand is in front of the middle of the base while driving
FORWARD, DOWN = math.radians(100), math.radians(150)  # of the gripper, from straight up: to hold a pot, and to press a button
BUTTON = (-0.14, 0.03)  # m, the button is this much nearer than the pot, and its top this much above the stove
TOUCH = -0.012  # m, how far above the button the place between the pads is when the button is down
SPEED, ACCEL, TURN, TURN_ACCEL = 0.6, 0.6, 1.2, 2.0  # m/s, m/s2, rad/s, rad/s2 of the base
GAP, SLOT = 0.26, 0.26  # m between pots on the prep table, and in the serving window
STOVE = (0.25, 0.26)  # m, half of the width and of the depth of a stove
ROOM = 2.95  # m, the side walls are this far from the middle
# along the back wall, and in the partition: lengths from the middle, away from the fridge with the cold pot
SINKS, SINK = (-1.98, -.66, .66), (.66, .56, .86)  # m, the middle of each double sink, and half its width, its depth, its height
TALL, TALL_SIZE = (1.74, 2.52), (.36, .66, 1.72)  # m, the same for the closed fridges
SHELF, RAIL = -.66, .66  # m, the middle of the shelf on the wall, and of the rail with the tools
DOOR = (1.46, 2.44)  # m, the doorway in the partition
DIAL = (.255, 1.155, .088)  # y, z, and radius in m of the clock of a stove
ASIDE = math.radians(35)  # the clocks are turned this much towards the end of the aisle with the doorway
ARCHES = 3  # over the serving window
# the fridge with its sliding door of glass. Lengths to the side count from the nearest stove, away from the other stoves
COOL = (1.24, 2.22)  # m, where the fridge begins and ends
COOL_POT = 1.465  # m, where the cold pot stands in it
COOL_HIGH = 1.90  # m
FRONT = -0.20  # y of its front. The door slides just before it
BAR_X, BAR_Y, BAR_Z = 1.31, -0.285, (0.92, 1.24)  # the upright handle of the door
SLIDE = 0.42  # m, how far the door opens
BACK = 0.20  # m, the robot drives this much further back in front of the fridge, so that the hand stays clear of it



def layout(seed, stoves=3, pots=6):
    """Where things stand and which dish is in which pot. The pots cook in two batches, three on each prep table."""
    rng = random.Random(f"kitchen-{seed}")
    names = sorted(DISHES)
    side = rng.choice((-1, 1))  # the kitchen or its mirror image
    xs = [side * 0.7 * (k - (stoves - 1) / 2) for k in range(stoves)]
    prep = [xs[0] - side * (0.75 + GAP * k) for k in range(stoves - 1)]  # pot 0 is nearest to the stoves
    cold = xs[0] - side * COOL_POT  # the last pot of the first batch waits in the fridge
    prep2 = [xs[-1] + side * (0.75 + GAP * k) for k in range(pots - stoves)]  # the second batch waits at the other end
    window = [side * SLOT * (k - (pots - 1) / 2) for k in range(pots)]
    dishes = [rng.choice(names) for _ in range(pots)]
    start = rng.choice((prep[1], xs[1], prep2[1]))
    return {"seed": seed, "side": side, "stoves": xs, "dishes": dishes, "prep": prep, "prep2": prep2, "cold": cold, "rack": prep + [cold] + prep2, "in_fridge": [len(prep)], "counter": window,
            "stove_of": list(range(stoves)) + list(range(stoves - 1, -1, -1)),  # each pot has its stove, the nearest ones first
            "bar": xs[0] - side * BAR_X, "away": -side, "start": (start, LINE)}


def fridge(lay):
    """Where the fridge begins and ends, from left to right."""
    x = lay["stoves"][0]
    return tuple(sorted(x + lay["away"] * d for d in COOL))


def span(lay, what, more):
    return min(lay[what]) - more, max(lay[what]) + more


def posts(lay):
    """Where the posts of the partition stand: at the ends of the serving window, at the side walls, and beside the doorway."""
    lo, hi = span(lay, "counter", .30)
    return sorted([lo - .04, hi + .04, -ROOM + .04, ROOM - .04, -lay["side"] * (ROOM + hi) / 2, *doorway(lay)])


def doorway(lay):
    """The middle of the posts on both sides of the doorway, from left to right."""
    return tuple(sorted(lay["side"] * x for x in DOOR))


def furniture(lay):
    """Every shape that stands still and can be touched, as (name, half sizes, middle). Each is within a few centimeters of what is seen."""
    side, out = lay["side"], []

    def box(name, lo, hi):
        lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
        out.append((name, tuple((h - l) / 2 for l, h in zip(lo, hi)), tuple((l + h) / 2 for l, h in zip(lo, hi))))

    for s, x in enumerate(lay["stoves"]):
        y0, y1 = .04 - STOVE[1], .04 + STOVE[1]
        box(f"stove{s}", (x - STOVE[0], y0, 0), (x + STOVE[0], y1, TOP))
        box(f"guard{s}", (x - STOVE[0], y1 - .03, TOP), (x + STOVE[0], y1, TOP + .24))
        box(f"door_handle{s}", (x - .17, y0 - .045, .625), (x + .17, y0, .645))
        box(f"dial{s}", (x - DIAL[2] - .01, DIAL[0] - .075, TOP + .24), (x + DIAL[2] + .01, DIAL[0] + .075, DIAL[1] + DIAL[2] + .03))
    for n, what in enumerate(("prep", "prep2")):  # the two prep tables
        lo, hi = span(lay, what, .17)
        box(f"rack{n}", (lo, -.22, TOP - .022), (hi, .30, TOP))
        box(f"rack_back{n}", (lo, .288, TOP), (hi, .30, TOP + .09))
        box(f"rack_low{n}", (lo + .03, -.19, .20), (hi - .03, .27, .214))
        for k, (a, b) in enumerate(((lo + .035, -.185), (lo + .035, .265), (hi - .035, -.185), (hi - .035, .265))):
            box(f"rack_leg{n}{k}", (a - .02, b - .02, 0), (a + .02, b + .02, TOP - .02))
    for k, x in enumerate(SINKS):
        box(f"sink{k}", (side * x - SINK[0], WALL - SINK[1], 0), (side * x + SINK[0], WALL, SINK[2]))
        box(f"taps{k}", (side * x - .34, WALL - .30, SINK[2]), (side * x + .34, WALL - .04, SINK[2] + .30))
    for k, x in enumerate(TALL):
        box(f"tall{k}", (side * x - TALL_SIZE[0], WALL - TALL_SIZE[1], 0), (side * x + TALL_SIZE[0], WALL, TALL_SIZE[2]))
    lo, hi = side * SHELF - .30, side * SHELF + .30  # the shelf on the wall
    box("wall_shelf", (lo, WALL - .24, 1.40), (hi, WALL, 1.425))
    for k, a in enumerate((lo + .08, hi - .08)):
        box(f"bracket{k}", (a - .012, WALL - .20, 1.32), (a + .012, WALL, 1.40))
    lo, hi = side * RAIL - .36, side * RAIL + .36  # the rail with the tools, and the shelf with the jars
    box("tools", (lo, WALL - .07, 1.19), (hi, WALL, 1.53))
    box("jar_shelf", (lo - .07, WALL - .17, 1.63), (hi + .07, WALL, 1.83))
    for s, x in enumerate(lay["stoves"][::2]):  # the towels on the handles of the ovens
        box(f"towel{s}", (x - .03, -.275, .30), (x + .13, -.22, .655))
    lo, hi = fridge(lay)
    near, mid, far = (lo, (lo + hi) / 2, hi) if lay["away"] > 0 else (hi, (lo + hi) / 2, lo)
    box("fridge", (lo, FRONT, 0), (hi, ROW, TOP))  # the machine below, and the shelf on top of it
    box("fridge_top", (lo, FRONT, 1.72), (hi, ROW, COOL_HIGH))
    box("fridge_back", (lo, ROW - .03, TOP), (hi, ROW, 1.72))
    box("fridge_shelf", (lo + .03, -.08, 1.40), (hi - .03, ROW - .03, 1.415))
    for k, x in enumerate((lo, hi - .03)):
        name = f"fridge_side{k}" if (x == lo) == (lay["away"] < 0) else "glass_side"  # the side towards the stoves is a pane
        box(name, (x, FRONT, TOP), (x + .03, ROW - .03, 1.72))
    box("fridge_pane", (mid, FRONT + .002, TOP), (far, FRONT + .022, 1.72))  # the other half of the front does not move
    y = PASS - .04  # the partition with the serving window
    lo, hi = span(lay, "counter", .30)
    open_from, open_to = doorway(lay)
    box("partition0", (-ROOM, y - .065, 0), (open_from + .04, y + .065, TOP))
    box("partition1", (open_to - .04, y - .065, 0), (ROOM, y + .065, TOP))
    box("arch", (open_from, y - .035, 1.90), (open_to, y + .035, 2.0))
    box("counter", (lo, y - .20, TOP - .03), (hi, y + .20, TOP))
    box("rail", (-ROOM, y - .05, 2.0), (ROOM, y + .05, 2.09))
    stand = posts(lay)
    for k, x in enumerate(stand):
        box(f"post{k}", (x - .04, y - .04, TOP), (x + .04, y + .04, 2.0))
    for k, (a, b) in enumerate(zip(stand, stand[1:])):
        if not (a >= lo - .05 and b <= hi + .05) and (a, b) != (open_from, open_to):
            box(f"glass{k}", (a + .04, y - .01, TOP), (b - .04, y + .01, 1.98))
    for k, x in enumerate((lo + (hi - lo) * .163, lo + (hi - lo) * .837)):
        box(f"shade{k}", (x - .09, y - .27, 2.02), (x + .09, y - .09, 2.12))
        box(f"cord{k}", (x - .005, y - .185, 2.12), (x + .005, y - .175, 2.7))
    for k in range(ARCHES + 1):  # where the arches over the window come down
        x, wide = lo + (hi - lo) * k / ARCHES, .07
        box(f"foot{k}", (x - wide, y - .03, 1.50), (x + wide, y + .03, 2.0))
    box("crown", (lo, y - .03, 1.84), (hi, y + .03, 2.0))
    box("wall", (-ROOM - .3, WALL, 0), (ROOM + .3, WALL + .6, 2.7))  # thick on the side that nobody sees
    for k, x in enumerate((-ROOM, ROOM)):
        box(f"side{k}", (x, -2.0, 0), (x + (.6 if x > 0 else -.6), WALL, 2.7))
    return out


def props(lay):
    """The loose things in the kitchen. Each has weight and can be pushed: (name, scan, x, y, what it stands on, turn, size, shape, kg)."""
    rng = random.Random(f"props-{lay['seed']}")
    lo, hi = span(lay, "prep", .17)
    mid, other, shelf = (lo + hi) / 2, sum(span(lay, "prep2", .17)) / 2, lay["side"] * SHELF
    spin = lambda: rng.uniform(0, 2 * math.pi)
    return [("board", "wooden_cutting_board", mid + .05, .195, TOP, rng.uniform(-.05, .05), .62, "box", .5),
            ("onion", "yellow_onion", mid - .02, .195, "board", spin(), 1, "ellipsoid", .15),
            ("potato", "sweet_potato", mid + .12, .20, "board", rng.uniform(-.3, .3), 1, "ellipsoid", .2),
            ("spoon", "wooden_spoon", mid - .17, .245, TOP, rng.uniform(-.1, .1), .85, "long", .05),
            ("bowl", "wooden_bowl_01", mid, .04, .214, spin(), .9, "cylinder", .3),
            ("apple0", "food_apple_01", mid - .19, .06, .214, spin(), 1, "ellipsoid", .15),
            ("apple1", "food_apple_01", mid + .19, .02, .214, spin(), 1, "ellipsoid", .15),
            ("jug", "jug_01", shelf - .18, WALL - .12, 1.425, spin(), 1, "cylinder", .6),
            ("dish", "wooden_bowl_01", shelf + .16, WALL - .125, 1.425, spin(), .62, "cylinder", .15),
            ("basket", "wicker_basket_01", other, .04, .214, rng.uniform(-.2, .2), 1, "box", .4)]
