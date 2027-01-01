"""Paired drives have the same carton order, target positions and arm actions."""

from math import pi

from env.layout import BASE_Y, BYPASS_Y, DROPS, START_X


def route(scene, bypass=False, hold_last=False):
    from env.stretch import CLOSED, LIFT, OPEN, PAD_X, PALM_REACH

    position = START_X
    for i, (x, y, _) in enumerate(scene.values()):
        approach = x - PAD_X
        end = DROPS[i] - PAD_X
        yield "drive", approach - position
        yield "reach", BASE_Y - PALM_REACH - y
        yield "lift", 0.016
        yield "fingers", CLOSED
        yield "lift", LIFT
        if bypass:
            yield "turn", pi / 2
            yield "drive", BYPASS_Y - BASE_Y
            yield "turn", -pi / 2
        yield "drive", end - approach
        if bypass:
            yield "turn", -pi / 2
            yield "drive", BYPASS_Y - BASE_Y
            yield "turn", pi / 2
        if hold_last and i == len(scene) - 1:
            yield ("wait",)
            return
        yield "lift", 0.021
        yield "fingers", OPEN
        yield "lift", LIFT
        position = end


def short_route(scene):
    return route(scene)


def detour_route(scene):
    return route(scene, bypass=True)


def carry_without_releasing_last_box(scene):
    return route(scene, hold_last=True)


def nothing(scene):
    while True:
        yield ("wait",)
