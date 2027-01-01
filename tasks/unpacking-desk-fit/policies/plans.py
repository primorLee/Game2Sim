"""One decision changes: reserve legal spaces in advance or take the nearest."""
from env.layout import COLUMNS, DESK_Y, NAMES, assignments, nearest


def unpack(scene, order, hold_last=False):
    yield "open",
    for name, slot in zip(NAMES, order):
        yield "travel", *scene["starts"][name]
        yield "lower",
        yield "pinch",
        yield "lift",
        yield "travel", COLUMNS[slot], DESK_Y
        if hold_last and name == NAMES[-1]:
            yield "wait",
            return
        yield "lower",
        yield "release",
        yield "lift",


def reserve(scene):
    return unpack(scene, next(assignments(scene)))


def first_free(scene):
    return unpack(scene, nearest(scene))


def hover_last(scene):
    return unpack(scene, next(assignments(scene)), hold_last=True)


def nothing(scene):
    while True:
        yield "wait",
