"""The pages of the Bomb Defusal Manual for Wires, the Button, and Memory, version 1. Needs no simulator.

Everything here is what the reader of the manual knows. What the bomb shows comes in as plain words and numbers.
Wires are counted from the top, 1 to 6. Positions of the Memory keys are counted from the left, 1 to 4.
"""

STAGES, KEYS = 5, 4
WIRE_COLORS = ("red", "blue", "yellow", "white", "black")
BUTTON_COLORS, BUTTON_WORDS = ("blue", "white", "yellow", "red"), ("ABORT", "DETONATE", "HOLD", "PRESS")
STRIP = {"blue": 4, "white": 1, "yellow": 5, "red": 1}  # color of the strip: the digit that the countdown has to show at the release. Any other color than blue and yellow is 1

# stage: {display: (how to find the key, and a number)}. "position" and "label" name a key outright. "position of" and "label of" name
# the stage in which the same position or the same label was pressed
MEMORY = {
    1: {1: ("position", 2), 2: ("position", 2), 3: ("position", 3), 4: ("position", 4)},
    2: {1: ("label", 4), 2: ("position of", 1), 3: ("position", 1), 4: ("position of", 1)},
    3: {1: ("label of", 2), 2: ("label of", 1), 3: ("position", 3), 4: ("label", 4)},
    4: {1: ("position of", 1), 2: ("position", 1), 3: ("position of", 2), 4: ("position of", 2)},
    5: {1: ("label of", 1), 2: ("label of", 2), 3: ("label of", 4), 4: ("label of", 3)},
}


def wire_to_cut(colors, serial):
    """Which wire the page on Wires names, counted from the top. `colors` runs from the top down."""
    n, odd = len(colors), int(serial[-1]) % 2 == 1
    count = colors.count
    last = lambda color: n - colors[::-1].index(color)
    if n == 3:
        if not count("red"):
            return 2
        if colors[-1] == "white":
            return 3
        return last("blue") if count("blue") > 1 else 3
    if n == 4:
        if count("red") > 1 and odd:
            return last("red")
        if colors[-1] == "yellow" and not count("red") or count("blue") == 1:
            return 1
        return 4 if count("yellow") > 1 else 2
    if n == 5:
        if colors[-1] == "black" and odd:
            return 4
        if count("red") == 1 and count("yellow") > 1:
            return 1
        return 1 if count("black") else 2
    if not count("yellow") and odd:
        return 3
    if count("yellow") == 1 and count("white") > 1:
        return 4
    return 4 if count("red") else 6


def button_is_held(color, word, batteries, lit):
    """Whether the page on the Button says to hold it. Otherwise it is pressed and let go at once. `lit` are the names of the lit indicators."""
    if color == "blue" and word == "ABORT":
        return True
    if batteries > 1 and word == "DETONATE":
        return False
    if color == "white" and "CAR" in lit:
        return True
    if batteries > 2 and "FRK" in lit:
        return False
    if color == "yellow":
        return True
    return not (color == "red" and word == "HOLD")


def looks_back(view):
    """Whether the page on Memory sends the reader of this view to an earlier stage. A view is {"stage": 2, "display": 4, "labels": [3, 1, 4, 2]}."""
    return MEMORY[view["stage"]][view["display"]][0].endswith(" of")


def right_key(view, pressed):
    """The position of the right key. `pressed` maps each earlier stage to the (position, label) that was pressed in it."""
    how, number = MEMORY[view["stage"]][view["display"]]
    if how == "position":
        return number
    if how == "position of":
        return pressed[number][0]
    return view["labels"].index(number if how == "label" else pressed[number][1]) + 1


def key_of_the_digit(view):
    """The position of the key that carries the digit on the display. It is what the picture suggests, and the manual never asks for it."""
    return view["labels"].index(view["display"]) + 1


def answers(views):
    """The right position in every stage."""
    pressed = {}
    for view in views:
        at = right_key(view, pressed)
        pressed[view["stage"]] = (at, view["labels"][at - 1])
    return [pressed[stage][0] for stage in range(1, len(views) + 1)]
