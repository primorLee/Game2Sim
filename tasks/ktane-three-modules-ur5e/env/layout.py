"""Where everything stands on the bench, and what a seed decides. Nothing here needs a simulator.

The robot stands at the origin and looks along x. y points to its left. The top of the bench is z = 0. Units are meters and radians.
A place on the bomb is given as (u, v, n) in its own frame: u points up along its front, v to the left, and n out of the front, all from the middle
of the front panel. The bomb leans back on a turntable, so a player who stands at the robot looks straight at it.
"""

import math
import random
import string

from env.manual import BUTTON_COLORS, BUTTON_WORDS, KEYS, MEMORY, STAGES, STRIP, WIRE_COLORS, button_is_held, key_of_the_digit, looks_back, right_key, wire_to_cut

VERSION = 1  # raise it when an old seed gives another layout than before

# the bomb. Its casing is a box behind the front panel
LEAN = math.radians(35)  # the front leans back by this much from lying flat
HALF_U, HALF_V, THICK = 0.110, 0.165, 0.064
SLOPE = math.radians(5)  # the left and the right side of the casing slope outward, so that a player who stands in front of a side can read it from above
MIDDLE_Z = 0.155  # m, the height of the middle of the front
CELL = 0.110  # m, the side of a cell. The front has two rows of three
CELLS = tuple(((0.5 - row) * CELL, (1 - column) * CELL) for row in (0, 1) for column in (0, 1, 2))  # (u, v), from the upper left
CLOCK_CELL = 4  # the countdown sits in the middle of the lower row
RIM = 0.012  # m, how far the front frame stands out over the left and the right side. It hides the labels there from every eye above the bench
# Wires: six places, one above the other. The ends of a wire sit RISE over the panel
WIRE_PITCH, WIRE_SPAN, RISE = 0.014, 0.060, 0.016
# the Button and its strip
BUTTON_AT, BUTTON_R, BUTTON_HIGH, BUTTON_TRAVEL, BUTTON_COUNTS = (-0.004, 0.014), 0.027, 0.020, 0.006, 0.004
STRIP_AT = (-0.010, -0.038)
# Memory: a row of four keys, the display above them, and five lights at the right side
KEY_PITCH, KEY_U, CAP, KEY_TRAVEL, KEY_COUNTS, KEY_UP = 0.024, -0.030, (0.013, 0.0095, 0.012), 0.005, 0.0035, 0.001
# the turntable: four posts stick up around it, and a push on a post turns the bomb by a quarter
POST_R, POST_HIGH, POST_THICK, PUSH_AT = 0.300, 0.034, 0.007, 0.012  # PUSH_AT: how high over the table the ends of the fingers push. The posts are so short that only the ends of the fingers meet them
DISC_R, DISC_HIGH = 0.200, 0.016
SIDES = {"right": 1.656, "top": 2.656}  # the sides of the casing that carry labels, and how many quarters the bomb has to be turned until each one faces the robot at its second lookout
SLOTS = {"right": 2, "top": 3}  # how many things fit on each
INDICATORS = ("SND", "CLR", "CAR", "IND", "FRQ", "SIG", "NSA", "MSA", "TRN", "BOB", "FRK")  # the list in the manual
# the cutters stand in a block to the right of the robot
STAND = (0.300, -0.400)
CUTTERS_Z = 0.050  # m, the height of their pivot in the stand
FLOOR, TABLE = -0.40, (0.13, 1.04, -0.86, 0.86, 0.03)  # a low table, so that a robot on wheels can park with its front below it. The edges of its top, and how thick it is
FOOT, PARKED, AWAY = (-0.05, 0.0), (0.05, 0.0), (-0.90, 0.30, -0.35)  # where the foot of an arm stands, where a robot on wheels parks, and where that one starts: x, y, and its heading. Then its front is 0.79 m from the table
THINGS = {  # what else stands on the table: x, y, heading in degrees, and a box around it (the lowest and the highest corner in its own frame). Nobody needs it, and the arm must not touch it
    "retro_multimeter": (0.700, 0.640, 160, (-0.135, -0.172, 0.0), (0.081, 0.031, 0.279)),
    "desk_lamp_arm_01": (0.930, 0.500, 78, (-0.085, -0.085, 0.0), (0.085, 0.085, 0.030)), "manual": (0.790, -0.645, -82, (-0.156, -0.113, 0.0), (0.156, 0.113, 0.014)),
    "pliers": (0.530, -0.600, 65, (-0.028, -0.130, 0.0), (0.028, 0.050, 0.018)), "screwdrivers_02": (0.370, -0.680, 80, (-0.087, -0.135, 0.0), (0.014, 0.135, 0.028)),
    "measuring_tape_01": (0.440, 0.600, 130, (-0.018, -0.043, 0.0), (0.023, 0.127, 0.074)),
}
LOOK = (0.370, 0.0, 0.380)  # the fingertips wait here, and the camera beside them sees the whole front
LOOK_SIDE = (-0.245, 0.290, 0.290)  # the second lookout, to the left of the turntable, against its middle
LOOK_AHEAD = math.radians(40)  # how far the hand looks forward from straight down


def views_of(dice):
    """The numbers of one round of Memory. Every stage after the first sends the reader to an earlier one. The first key is at position 2, 3, or 4 equally often: displays 1 and 2 both mean position 2, and a guess would profit from that. A player who takes the key with the digit on the display instead does not get through."""
    while True:
        displays = [dice.choice((1, 2, 3, 3, 4, 4)), *(dice.choice([d for d in range(1, 5) if MEMORY[stage][d][0].endswith(" of")]) for stage in range(2, STAGES + 1))]
        views = [{"stage": k + 1, "display": d, "labels": dice.sample(range(1, KEYS + 1), KEYS)} for k, d in enumerate(displays)]
        if not careless(views):
            return views


def careless(views):
    """Whether somebody who keeps no notes, and takes the key with the digit on the display where the manual asks for an earlier key, gets through this round. Nobody does in our seeds."""
    pressed = {}
    for view in views:
        at = right_key(view, pressed)
        if looks_back(view) and key_of_the_digit(view) != at:
            return False
        pressed[view["stage"]] = (at, view["labels"][at - 1])
    return True


def sides_matter(bomb):
    """Whether a player has to know what stands on the sides of the bomb: the serial number, the batteries, or the indicators."""
    button = bomb["button"]
    return len({wire_to_cut(bomb["wires"], digit) for digit in "01"}) > 1 or len({button_is_held(button["color"], button["word"], n, lit) for n in range(5) for lit in ([], ["CAR"], ["FRK"])}) > 1


def bomb_of(dice):
    letters = [c for c in string.ascii_uppercase if c not in "OY"]
    while True:
        serial = "".join((dice.choice(letters + list(string.digits)), dice.choice(letters + list(string.digits)), dice.choice(string.digits), dice.choice(letters), dice.choice(letters), dice.choice(string.digits)))
        holders = [dice.choice((1, 2)) for _ in range(dice.randint(0, 2))]  # one large battery, or two small ones
        names = dice.sample(INDICATORS, dice.randint(0, 2))
        if dice.random() < 0.5:  # two of the eleven indicators are in the rules, so they come more often here
            names = list(dict.fromkeys([dice.choice(("CAR", "FRK")), *names]))[:2]
        bomb = {
            "serial": serial, "holders": holders, "batteries": sum(holders), "indicators": [(name, dice.random() < 0.6) for name in names],
            "wires": [dice.choice(WIRE_COLORS) for _ in range(dice.randint(3, 6))], "button": {"color": dice.choice(BUTTON_COLORS), "word": dice.choice(BUTTON_WORDS)},
            "strip": [dice.choice(tuple(STRIP)) for _ in range(3)], "memory": [views_of(dice) for _ in range(3)],
        }
        if sides_matter(bomb):
            return bomb


def layout_of(seed):
    dice = random.Random(f"three-modules-{VERSION}-{seed}")
    bomb = bomb_of(dice)
    button = dice.choice((0, 1, 3, 5))  # in the upper right cell, the hand on the button would hide the clock from the camera above
    others = dice.sample([c for c in range(6) if c not in (CLOCK_CELL, button)], 2)
    things = [("serial", bomb["serial"]), *(("batteries", n) for n in bomb["holders"]), *(("indicator", i) for i in bomb["indicators"])]
    places = dice.sample([(side, k) for side in SIDES for k in range(SLOTS[side])], len(things))
    return {
        "seed": seed, "bomb": bomb, "cells": {"wires": others[0], "button": button, "memory": others[1]},
        "slots": sorted(dice.sample(range(6), len(bomb["wires"]))),  # which of the six places the wires take, from the top
        "sides": [(*place, *thing) for place, thing in zip(places, things)],
        "table": (0.620 + dice.uniform(-0.010, 0.010), dice.uniform(-0.015, 0.015), math.radians(dice.uniform(-5, 5))),
        "stand": (STAND[0] + dice.uniform(-0.015, 0.015), STAND[1] + dice.uniform(-0.015, 0.015), math.radians(dice.uniform(-8, 8))),
    }


def turned(u, v, n, yaw):
    """A direction on the bomb as a direction on the bench. `yaw` is how far the turntable stands turned to the left."""
    ahead, up = u * math.cos(LEAN) - n * math.sin(LEAN), u * math.sin(LEAN) + n * math.cos(LEAN)
    return ahead * math.cos(yaw) - v * math.sin(yaw), ahead * math.sin(yaw) + v * math.cos(yaw), up


def place(plan, u, v, n, yaw=None):
    """A place on the bomb as a place on the bench."""
    x, y, at = plan["table"]
    a, b, c = turned(u, v, n, at if yaw is None else yaw)
    return x + a, y + b, MIDDLE_Z + c


def on_bomb(plan, x, y, z, yaw):
    """The opposite of place(): which u, v, n belong to a place on the bench."""
    a, b, c = x - plan["table"][0], y - plan["table"][1], z - MIDDLE_Z
    ahead, v = a * math.cos(yaw) + b * math.sin(yaw), b * math.cos(yaw) - a * math.sin(yaw)
    return ahead * math.cos(LEAN) + c * math.sin(LEAN), v, c * math.cos(LEAN) - ahead * math.sin(LEAN)


def wire_u(slot):
    """How far up in its cell a wire sits. Slot 0 is at the top."""
    return (2.5 - slot) * WIRE_PITCH


def key_v(position):
    """Where a key is across its cell. Position 1 is on the left."""
    return ((KEYS + 1) / 2 - position) * KEY_PITCH


def side_place(side, slot):
    """The middle of a label on a side of the casing, and the direction in which it faces, both in the frame of the bomb."""
    along = (slot - (SLOTS[side] - 1) / 2) * (0.100 if side == "right" else 0.105)
    if side == "top":
        return (HALF_U, -along, -THICK / 2), (1, 0, 0)
    return (along, -(HALF_V + 0.6 * THICK * math.tan(SLOPE)), -0.6 * THICK), (0, -math.cos(SLOPE), math.sin(SLOPE))


def faults(plan):
    """What is wrong with a layout. An empty list means nothing."""
    out, bomb = [], plan["bomb"]
    if any(sorted(view["labels"]) != [1, 2, 3, 4] for views in bomb["memory"] for view in views):
        out.append("the labels are not 1 to 4")
    if any(careless(views) for views in bomb["memory"]):
        out.append("a player without notes gets through")
    if not sides_matter(bomb):
        out.append("nobody has to look at the sides")
    if len(set(plan["cells"].values()) | {CLOCK_CELL}) != 4 or len(bomb["wires"]) != len(plan["slots"]):
        out.append("two things share a place")
    (x, y, _), (a, b, _) = plan["table"], plan["stand"]
    if math.hypot(x - a, y - b) < POST_R + 0.06:
        out.append("a post may hit the stand")
    for name, (u, v, turn, low, high) in THINGS.items():
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for i, j in ((p[0], q[1]) for p in (low, high) for q in (low, high)):
            at = (u + c * i - s * j, v + s * i + c * j)
            if math.hypot(at[0] - x, at[1] - y) < POST_R + 0.06 or math.hypot(at[0] - a, at[1] - b) < 0.12 or not (TABLE[0] <= at[0] <= TABLE[1] and TABLE[2] <= at[1] <= TABLE[3]):
                out.append(f"{name} is in the way")
                break
    return out
