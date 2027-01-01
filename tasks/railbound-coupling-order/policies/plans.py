"""All plans. They share the skills of env/robot.py and the search of env/layout.py, and differ in what they ask of a layout.

The plans take the places of the cars, the pieces and the pond from the true state, and not from a picture.
"""

import math

from env import layout as lay
from env.track import order_of, ways


def build(level, layout):
    """Lays a whole layout, the far cells first, so that the hand never reaches over a house it has just set down."""
    tray, robot = list(enumerate(level.plan["tray"])), level.robot
    for cell, (piece, turn) in sorted(layout.items(), key=lambda item: (-item[0][1], item[0][0])):
        number = min((k for k, thing in tray if thing[0] == piece), key=lambda k: (-tray_x(level, k), k))
        tray = [(k, thing) for k, thing in tray if k != number]
        yield from robot.lay_piece(number, cell, turn)


def tray_x(level, number):
    return level.plan["tray"][number][1]


def empty_slot(level):
    """A place in the tray from which the piece is gone, close to the board."""
    lie = [level.pose_of(f"piece {k}")[:2] for k in range(len(level.plan["tray"]))]
    return min((slot for slot in lay.TRAY if all(math.dist(slot, place) > 0.05 for place in lie)), key=lambda slot: math.dist(slot, (0.45, 0.20)))


def dispatch(level):
    yield from level.robot.pull_lever()
    while True:
        yield


def win(level):
    """Compares the ways of the cars, and takes the smallest layout in which car 1 arrives first, then car 2, then car 3."""
    yield from build(level, lay.solve(level.plan, in_order=True))
    yield from dispatch(level)


def lose(level):
    """Takes the smallest layout in which every car arrives, and does not ask in which order."""
    yield from build(level, lay.solve(level.plan, in_order=False))
    yield from dispatch(level)


def swap_cars(level):
    """Lays the same small layout as `lose`, and then lifts the cars over, so that the one with the shortest way is car 1."""
    plan, robot = level.plan, level.robot
    layout = lay.solve(plan, in_order=False)
    yield from build(level, layout)
    places = [lay.start_at(start) for start in plan["starts"]]
    wanted = order_of(ways(layout, plan["starts"], plan["exit_row"]))  # wanted[k] is the place where car k + 1 belongs
    at = {k: k for k in range(lay.CARS)}  # car: place
    while any(at[k] != wanted[k] for k in at):
        free = set(range(lay.CARS)) - {p for p in at.values() if p is not None}
        car = next((k for k in at if wanted[k] in free and at[k] != wanted[k]), None)
        if car is None:
            car = next(k for k in at if at[k] != wanted[k])
            yield from robot.move_car(car + 1, (*empty_slot(level), 0.0, lay.BED))
            at[car] = None
        else:
            yield from robot.move_car(car + 1, (*places[wanted[car]], lay.TOP))
            at[car] = wanted[car]
    yield from dispatch(level)


def nothing(level):
    while True:
        yield
