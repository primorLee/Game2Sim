"""Where everything stands on the desk, and what a seed decides. Nothing here needs a simulator.

The robot stands at the origin and looks along x, at the traveller behind the glass. y points to its left. The top of the desk is z = 0.
Units are meters and radians.
"""

import math
import random

from env.papers import DECIDE, HOME, LINE, PASSPORT_FLAWS, TODAY, test_of, travellers_of
from env.rules import NEEDED, NUMBERS, penalty

VERSION = 4  # raise it when an old seed gives another layout than before

PASSPORT = (0.034, 0.060, 0.004)  # half sizes of an open passport in hard covers. The fingers hold the two long edges, 68 mm apart
PAPER = (0.029, 0.055, 0.002)  # the second paper: an entry permit, an ID card, or an old entry ticket. Smaller all around, so that the passport covers it
DOC_X = 0.51  # where the papers lie when the drawer is in
PLATE = 0.006  # thickness of the drawer
DRAWER = (0.355, 0.565, 0.095)  # its near end, its far end, and half its width
LIP_X, LIP_HIGH = 0.365, 0.030  # the upright edge that the robot pushes
DRAWER_OUT = 0.215  # how far it slides to the traveller
GLASS_X, SLOT_HIGH = 0.685, 0.060  # the window, and the gap below it
VISA = (-0.031, 0.027, 0.028)  # the middle of the visa page along y, and half its size along y and x
ASIDE = (DOC_X, 0.175)  # where a robot can put the passport down
PAD = 0.020  # half the side of a stamp
STAMPS = {"red": -0.20, "green": -0.27}  # where the two stamps hang along y while the bar is pushed back
BAR_TRAVEL = 0.28
PAD_HIGH, PRESS_TRAVEL = 0.048, 0.040
KNOB = (0.011, 0.014, 0.100, 0.190)  # half thickness, half width, and the lower and upper end of the handle of a stamp
HORN = (0.335, 0.165, 0.022, 0.044, 0.010)  # the button that calls the next traveller: x, y, radius, height of its top, and how far it goes down
HORN_AT = 0.006  # so far down it sounds
BAY = (0.25, 0.42)  # the desk is cut out in front of the inspector's place: its near edge there, and half the width of the gap
FLOOR = -0.55  # the desk of somebody who sits. Lower than most, so that an arm on wheels, whose foot is only 0.335 m above the floor, reaches everything
PARK = (0.05, 0.0)  # where the foot of an arm on wheels is while it works: in the gap of the desk, with the front of its base below the top
FROM = (-0.85, 0.35, -0.35)  # where a robot on wheels starts the day, at the back of the booth: x, y, and its heading
TRAVELLERS = LINE


def layout_of(seed):
    dice = random.Random(f"papers-{VERSION}-{seed}")
    travellers = travellers_of(dice)
    while blind_wins(travellers):  # about every second line. Whoever treats all alike, or goes by the country, would earn enough there
        travellers = travellers_of(dice)
    for traveller in travellers:  # how the traveller lays the papers down
        x, y, turn = DOC_X + dice.uniform(-0.003, 0.003), dice.uniform(-0.004, 0.004), math.radians(dice.uniform(-2, 2))
        traveller["passport_at"] = [round(v, 4) for v in (x, y, turn)]
        traveller["paper_at"] = [round(v, 4) for v in (x + dice.uniform(-0.001, 0.001), y + dice.uniform(-0.001, 0.001), turn + math.radians(dice.uniform(-0.5, 0.5)))]
    return {"travellers": travellers}


def most_money(judged):
    """The most credits that somebody has at any time of a day on which the travellers were judged right or wrong in this order."""
    money = most = wrong = 0
    for right in judged:
        wrong += not right
        money += NUMBERS["pay"][1] if right else -penalty(wrong)
        most = max(most, money)
    return most


def blind_wins(travellers):
    """Whether the day can be won without a look below the passports, by a fixed habit: let in everybody, or turn everybody away. Or see who has a bad passport, and let in all the others, or only the citizens among them, or only the foreigners."""
    above, wrong = [t["flaw"] in PASSPORT_FLAWS for t in travellers], [t["flaw"] is not None for t in travellers]
    citizen = [t["passport"]["country"] == HOME for t in travellers]
    habits = [[False] * len(wrong), [True] * len(wrong), above, [a or c for a, c in zip(above, citizen)], [a or not c for a, c in zip(above, citizen)]]  # who is turned away
    return any(most_money([away == bad for away, bad in zip(habit, wrong)]) >= NEEDED for habit in habits)


def text_points(half):
    """Places on the upper side of a paper that stand for what is printed there, as x and y from its middle."""
    return [(half[0] * (i - 2) / 2.4, half[1] * (k - 4) / 4.4) for i in range(5) for k in range(9)]


def covered(passport, paper):
    """How many of the printed places of the second paper lie below the passport, both given as x, y, and heading. Seen from above."""
    px, py, turn = passport
    count = 0
    for a, b in text_points(PAPER):
        x = paper[0] + a * math.cos(paper[2]) - b * math.sin(paper[2]) - px
        y = paper[1] + a * math.sin(paper[2]) + b * math.cos(paper[2]) - py
        count += abs(x * math.cos(turn) + y * math.sin(turn)) < PASSPORT[0] and abs(y * math.cos(turn) - x * math.sin(turn)) < PASSPORT[1]
    return count


def faults(plan):
    """What is wrong with a layout, in words."""
    found, people = [], plan["travellers"]
    above = [i for i, t in enumerate(people) if t["flaw"] in PASSPORT_FLAWS]
    if len(people) != TRAVELLERS or len(above) != 3 or not 2 <= above[0] <= above[-1] < DECIDE or blind_wins(people):
        found.append("the mix of travellers lets a shortcut through")
    for i, traveller in enumerate(people, start=1):
        found_wrong = test_of(traveller, TODAY.isoformat())
        if traveller["flaw"] != (found_wrong[0] if found_wrong else None) or len(found_wrong) > 1 and traveller["flaw"] not in PASSPORT_FLAWS:
            found.append(f"traveller {i} has other flaws than planned")
        if covered(traveller["passport_at"], traveller["paper_at"]) != len(text_points(PAPER)):
            found.append(f"the second paper of traveller {i} looks out below the passport")
    return found
