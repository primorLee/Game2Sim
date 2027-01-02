"""Seed-zero HTTP tool demonstration. Only the start survey and returned encoders are used.

Each yield is a pair of waypoints, numeric hand commands or holds. No special
pick/place/lever API. Omit a robot to hold its last servo targets.
"""

from math import cos, radians, sin


def tool(z, reach=0.552):
    return {"action": "tool", "z": z, "reach": reach}


def grip(value):
    return {
        "action": "grip",
        "index": value,
        "middle": value,
        "ring": value,
        "thumb": value,
    }


def hold(seconds):
    return {"action": "hold", "seconds": seconds}


def dock(point):
    return point[0] - 0.552, point[1]


def drive(goal, home, encoders):
    """Convert a point in the survey to an incremental motion in the current base axes."""
    x, y, yaw = encoders["q"][:3]
    dx = goal[0] - home[0] - x
    dy = goal[1] - home[1] - y
    c, s = cos(yaw), sin(yaw)
    return {
        "action": "drive",
        "ahead": c * dx + s * dy,
        "left": c * dy - s * dx,
        "turn": -yaw,
    }


def route(layout):
    stations = layout["stations"]
    a, b, c = (layout["doors"][key] for key in ("gate_a", "gate_b", "gate_c"))
    throats = [wing[0] for wing in layout["wings"]]
    lanes = (0.61, -0.61)
    colours = ("red", "blue")

    def pair(kind, number):
        return [stations[f"{colour}_{kind}_{number}"] for colour in colours]

    def pickups(number):
        yield tuple(map(dock, pair("gem", number)))
        for motor in (tool(0.863), grip(1), tool(1.095), hold(0.40)):
            yield motor, motor

    def deposits(number):
        yield tuple(map(dock, pair("basin", number)))
        for motor in (tool(0.786), grip(0), hold(0.35), tool(1.095)):
            yield motor, motor

    def wing(number):
        at_throats = tuple(zip(throats, lanes))
        at_plinths = tuple((x, p[1]) for x, p in zip(throats, pair("gem", number)))
        yield at_throats
        yield at_plinths
        yield from pickups(number)
        yield at_plinths
        yield at_throats

    # In this survey Fire holds the outer switch. Water crosses and holds B.
    yield from pickups(1)
    yield tuple((dock(p)[0], y) for p, y in zip(pair("gem", 1), (-1.18, 1.18)))
    yield stations["hold_button_a"], (a[0] - 1.80, a[1])
    yield None, (a[0] + 1.66, a[1])
    yield None, stations["hold_button_b"]
    yield (a[0] - 1.68, -0.19), None
    yield (a[0] - 1.34, a[1]), None
    yield (a[0] + 1.61, a[1]), None
    yield from deposits(1)

    # Trace the upper surface of the roller using only reachable tool centres.
    x, y = stations["temple_lever"]
    yield tuple((dock(p)[0], lane) for p, lane in zip(pair("basin", 1), (-y, y)))
    yield None, grip(0.90)
    yield None, (x - 0.682, y)
    for k in range(8):
        u = k / 7
        angle = radians(-45 + 93 * u)
        yield (
            None,
            tool(0.949 - 0.142 * sin(angle) - 0.006 * u, 0.597 - 0.142 * cos(angle)),
        )
    yield None, hold(0.35)
    yield None, tool(1.095)
    yield None, grip(0)
    yield (b[0] - 1.17, b[1] + 0.60), (b[0] - 1.17, b[1] - 0.60)
    yield from wing(2)
    beds = tuple((dock(p)[0], lane) for p, lane in zip(pair("basin", 2), lanes))
    yield tuple((x - 0.72, y) for x, y in beds)
    yield from deposits(2)
    yield beds

    x, y = stations["stone_crate"]
    contact = x - 0.465
    goal = stations["plate_c"][0] - 0.465 + 0.005
    yield (x - 0.715, 0.61), None
    yield (x - 0.715, y), None
    yield (contact - 0.011, y), None
    yield (contact - 0.002, y), None
    yield (contact + 0.004, y), None
    for k in range(1, 15):
        yield (contact + 0.004 + (goal - contact - 0.004) * k / 14, y), None
    yield hold(0.65), None
    yield (goal - 0.39, y), None
    yield (goal - 0.39, 0.61), None
    yield from wing(3)
    yield (c[0] - 1.53, 0.61), (c[0] - 1.53, -0.61)
    yield (c[0] + 1.05, c[1] + 0.61), (c[0] + 1.05, c[1] - 0.61)
    yield from deposits(3)
    exits = stations["fire_exit"], stations["water_exit"]
    yield tuple((dock(p)[0], end[1]) for p, end in zip(pair("basin", 3), exits))
    yield exits
    yield hold(1.0), hold(1.0)


def command(pair, homes, states):
    args = {"budget_s": 20}
    for name, goal, origin in zip(("kuka_fire", "kuka_water"), pair, homes):
        if goal is not None:
            args[name] = (
                goal if isinstance(goal, dict) else drive(goal, origin, states[name])
            )
    return {"name": "act", "arguments": args}
