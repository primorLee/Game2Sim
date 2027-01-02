"""Actions use the reset fixture card and never inspect a live body."""

Z = 0.153


def point(x, y, z=Z, v=0.31):
    return ("move", x, y, z, v)


def push():
    yield point(0.362, -0.262)
    yield ("grip", 0.002)
    yield point(0.362, -0.262, 0.044)
    yield point(0.469, -0.262, 0.044, 0.105)
    yield point(0.469, -0.262)


def pull():
    yield point(0.655, -0.262)
    yield ("grip", 0.025)
    yield point(0.655, -0.262, 0.047)
    yield ("grip", 0.007)
    yield point(0.601, -0.262, 0.047, 0.105)
    yield ("grip", 0.027)
    yield point(0.601, -0.262)


def press(miss=False, y=-0.262):
    yield point(0.534, y)
    yield ("grip", 0.002)
    yield point(0.534, y, 0.078)
    yield point(0.534, y, 0.071 if miss else 0.051, 0.065)
    yield point(0.534, y)


def take(x, y):
    yield point(x, y)
    yield ("grip", 0.034)
    yield point(x, y, 0.026, 0.22)
    yield ("grip", 0.011)
    yield point(x, y, Z, 0.205)


def put(x, y, hover=False):
    yield point(x, y)
    yield point(x, y, 0.075 if hover else 0.029, 0.205)
    if not hover:
        yield ("grip", 0.035)
        yield point(x, y)


def actions(plan, kind, card):
    if plan == "nothing":
        yield ("wait", 161)
        return
    if kind in ("study", "warehouse"):
        yield from press()
    yield from push()
    yield from pull()
    if kind == "bench":
        field = 1 if plan == "clock_first" else 0
        i = max((1, 2), key=lambda n: card["options"][n - 1][field])
        yield from take(0.44, 0)
        yield from put(0.61, 0)
        yield from take(0.61, -0.127 if i == 1 else 0.127)
        yield from put(0.44, 0)
        yield from press(plan == "miss_power")
        return
    for i, slot in enumerate(card["order"]):
        yield from take(0.44, (slot - 2) * 0.084)
        j = [1, 0, 2, 3, 4][i] if kind == "study" and plan != "first_free" else i
        x, y = 0.61, (j - 2) * 0.084
        # UR5e lateral tracking lag during a loaded traverse. A single proportional
        # feed-forward term, saturated at 0.30 mm, uses nominal bay indices only.
        travel = (j - slot) * 0.084
        y += min(0.0003, max(-0.0003, 0.0015 * travel))
        if kind == "warehouse":
            if plan == "detour_route":
                yield ("drive", -0.19)
                yield ("drive", 0.74)
            yield ("drive", 0.55)

        yield from put(
            x, y, i == 4 and plan in ("carry_without_releasing_last_box", "hover_last")
        )
        if kind == "warehouse" and i != 4:
            yield ("drive", 0)
    if kind == "plant":
        yield ("wait", 3.3)
        yield from press()
        if plan == "all_gears":
            yield from press()
        yield from press(plan == "miss_assembly", 0.262)
        yield ("wait", 2)
