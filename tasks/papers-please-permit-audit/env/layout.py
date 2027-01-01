"""Where everything stands on the desk, and what a seed decides. Nothing here needs a simulator.

The robot stands at the origin and looks along x, at the traveller behind the glass. y points to its left. The top of the desk is z = 0.
Units are meters and radians.
"""

import math
import random

from env.papers import test_of, travellers_of

VERSION = 1  # raise it when an old seed gives another layout than before

PASSPORT = (0.034, 0.060, 0.004)  # half sizes of an open passport in hard covers. The fingers hold the two long edges, 68 mm apart
PERMIT = (0.029, 0.055, 0.002)  # smaller all around, so that the passport covers it
DOC_X = 0.51  # where the papers lie when the drawer is in
PLATE = 0.006  # thickness of the drawer
DRAWER = (0.34, 0.565, 0.095)  # its near end, its far end, and half its width
LIP_X, LIP_HIGH = 0.35, 0.030  # the upright edge that the robot pushes
DRAWER_OUT = 0.22  # how far it slides to the traveller
GLASS_X, SLOT_HIGH = 0.685, 0.060  # the window, and the gap below it
VISA = (-0.031, 0.027, 0.028)  # the middle of the visa page along y, and half its size along y and x
ASIDE = (DOC_X, 0.175)  # where a robot can put the passport down
PAD = 0.020  # half the side of a stamp
STAMPS = {"red": -0.20, "green": -0.27}  # where the two stamps hang along y while the bar is pushed back
BAR_TRAVEL = 0.28
PAD_HIGH, PRESS_TRAVEL = 0.048, 0.040
KNOB = (0.011, 0.014, 0.100, 0.190)  # half thickness, half width, and the lower and upper end of the handle of a stamp
TRAVELLERS = 5


def layout_of(seed):
    dice = random.Random(f"papers-{VERSION}-{seed}")
    today, travellers = travellers_of(dice)
    for traveller in travellers:  # how the traveller lays the papers down
        x, y, turn = DOC_X + dice.uniform(-0.003, 0.003), dice.uniform(-0.004, 0.004), math.radians(dice.uniform(-2, 2))
        traveller["passport_at"] = [round(v, 4) for v in (x, y, turn)]
        traveller["permit_at"] = [round(v, 4) for v in (x + dice.uniform(-0.001, 0.001), y + dice.uniform(-0.001, 0.001), turn + math.radians(dice.uniform(-0.5, 0.5)))]
    return {"today": today, "travellers": travellers, "drawer_first": round(dice.uniform(0.4, 1.2), 2)}


def text_points(half):
    """Places on the upper side of a paper that stand for what is printed there, as x and y from its middle."""
    return [(half[0] * (i - 2) / 2.4, half[1] * (k - 4) / 4.4) for i in range(5) for k in range(9)]


def covered(passport, permit):
    """How many of the printed places of the permit lie below the passport, both given as x, y, and heading. Seen from above."""
    px, py, turn = passport
    count = 0
    for a, b in text_points(PERMIT):
        x = permit[0] + a * math.cos(permit[2]) - b * math.sin(permit[2]) - px
        y = permit[1] + a * math.sin(permit[2]) + b * math.cos(permit[2]) - py
        count += abs(x * math.cos(turn) + y * math.sin(turn)) < PASSPORT[0] and abs(y * math.cos(turn) - x * math.sin(turn)) < PASSPORT[1]
    return count


def faults(plan):
    """What is wrong with a layout, in words."""
    found, flaws = [], [t["flaw"] for t in plan["travellers"]]
    below = sum(f is not None and f.startswith("permit") for f in flaws)
    above = sum(f is not None and f.startswith("passport") for f in flaws)
    if len(flaws) != TRAVELLERS or below < 2 or above < 1 or flaws.count(None) < 1:
        found.append("the mix of travellers lets a shortcut through")
    for i, traveller in enumerate(plan["travellers"], start=1):
        if test_of(traveller, plan["today"]) != [traveller["flaw"]] * (traveller["flaw"] is not None):
            found.append(f"traveller {i} has other flaws than planned")
        if covered(traveller["passport_at"], traveller["permit_at"]) != len(text_points(PERMIT)):
            found.append(f"the permit of traveller {i} looks out below the passport")
    return found
