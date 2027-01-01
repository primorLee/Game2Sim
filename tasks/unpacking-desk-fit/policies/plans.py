"""The reference and greedy policies share every physical primitive."""

from env.layout import COLUMNS, DESK_X, HEIGHTS, NAMES, SIZES, assignments, nearest


def open_box(high=False):
    from env.arm import OPEN, TOP

    z = 0.168 if high else 0.106
    yield "move", 0.438, 0.0, TOP
    yield "fingers", 0.006
    yield "move", 0.438, 0.0, z
    yield "move", 0.648, 0.0, z
    yield "move", 0.648, 0.0, TOP
    yield "fingers", OPEN


def unpack(scene, order, hold=False):
    from env.arm import transfer

    yield from open_box()
    for name, slot in zip(NAMES, order):
        target = (DESK_X, COLUMNS[slot])
        moves = transfer(
            scene["starts"][name], target, HEIGHTS[name] - 0.013, SIZES[name][1] / 2 - 0.004
        )
        for i, action in enumerate(moves):
            if hold and name == NAMES[-1] and i == 6:
                yield ("wait",)
                return
            yield action


def reserve(scene):
    return unpack(scene, next(assignments(scene)))


def first_free(scene):
    return unpack(scene, nearest(scene))


def hover_last(scene):
    return unpack(scene, next(assignments(scene)), True)


def nothing(scene):
    while True:
        yield ("wait",)
