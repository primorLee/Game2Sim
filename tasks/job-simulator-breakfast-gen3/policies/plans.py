"""The plans. They share the same skills of env/kitchen.py: pull, turn, open, pick, put, drop, press.

Basic manipulation has no losing plan. The shortcut skips the cooking, which the game does not accept.
The plans read the true state of the scene through the skills, and the screen of the game through
`k.screen()`, as a player sees it.

A policy of your own is a function like these: it gets the kitchen `k` and yields once per control tick,
after it has set joint targets with `k.arm.command(q, grip)`. See README.md.
"""

import math

from env.kitchen import DRAWER_FLOOR, GRILL_TOP, PLATE_TOP

SIDE = math.pi / 2           # the fingers close along x: across the bacon, the fried egg, and inside the drawer
BACON_ON_GRILL = (0.44, 0.04)
EGG_ON_GRILL = (0.56, -0.12)  # where the egg is dropped, away from the bacon
BACON_ON_PLATE = (0.045, 0.0)  # from the middle of the plate
EGG_ON_PLATE = (-0.035, 0.0)


def nothing(k):
    """Stands still until the time is up. Reviewers play it, and it shows how to connect a policy."""
    return iter(())


def _until(k, cooked):
    k.doing = "wait for the grill"
    while not set(cooked) <= set(k.screen()["board"]):
        yield from k.wait(0.1)


def win(k):
    """The plan that completes the order in the game: cook both, then plate both, then ring."""
    yield from k.pull_ticket()
    yield from k.turn_dial()
    yield from k.open_drawer()
    yield from k.pick("bacon", DRAWER_FLOOR, SIDE, opening=0.035, away=(0.0, -0.03))
    yield from k.put(BACON_ON_GRILL, GRILL_TOP, SIDE)
    yield from k.pick("egg", DRAWER_FLOOR, SIDE, opening=0.055)
    yield from k.drop(EGG_ON_GRILL, GRILL_TOP, SIDE)
    yield from _until(k, ["bacon cooked", "egg cooked"])
    yield from k.pick("bacon", GRILL_TOP, SIDE)
    yield from k.put(k.plate + BACON_ON_PLATE, PLATE_TOP, SIDE)
    yield from k.pick("fried", GRILL_TOP, SIDE)
    yield from k.put(k.plate + EGG_ON_PLATE, PLATE_TOP, SIDE)
    k.doing = "wait for the bell"
    while not k.screen()["bell"]:
        yield from k.wait(0.1)
    yield from k.press_bell()


def shortcut(k):
    """Skips the grill: the raw bacon goes straight onto the plate, and the egg is cracked onto the plate. Then the
    hand presses where the bell comes up. The game keeps the bell down for raw food, so this should never be served."""
    yield from k.pull_ticket()
    yield from k.open_drawer()
    yield from k.pick("bacon", DRAWER_FLOOR, SIDE, opening=0.035, away=(0.0, -0.03))
    yield from k.put(k.plate + BACON_ON_PLATE, PLATE_TOP, SIDE)
    yield from k.pick("egg", DRAWER_FLOOR, SIDE, opening=0.055)
    yield from k.drop(k.plate + EGG_ON_PLATE, PLATE_TOP, SIDE)
    for _ in range(3):  # a bell that is up by then is rung. One that is down is pressed where it would be
        yield from k.wait(1.0)
        yield from k.press_bell()
    yield from k.home()
