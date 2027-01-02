"""Surveyed docking positions and one shared set of two motor streams.

No route queries contacts, gate states, scores, measured object poses or time.
An obstructed drive keeps trying from the same encoder error.
"""

from env.layout import REACH, lever_stand
from env.rules import BASINS, EXITS, GEMS, PLATES


def nothing(env):
    env.run()


def _handover(layout, pair, a, b, hold):
    """The only decision is whether departure waits for the return crossing party."""
    x, y, _ = layout["doors"]["gate_a"]
    side = layout["side"]
    pair(a.press(PLATES[0]), b.carry_to(x - 1.80, y))

    def depart():
        yield from a.carry_to(x - 1.68, -side * 0.19)

    def receive():
        yield from b.carry_to(x + 1.66, y)
        yield from b.press(PLATES[1])

    def follow():
        yield from a.carry_to(x - 1.34, y)
        yield from a.carry_to(x + 1.61, y)

    pair(a.wait(0.01, "hold " + PLATES[0]) if hold else depart(), receive())
    if hold:
        pair(depart(), b.wait(0.01, "hold " + PLATES[1]))
    pair(follow(), b.wait(0.01, "hold " + PLATES[1]))


def _sump(layout, pair, a, b):
    """A shorter parallel corridor. The lead arm clears the turn before the second enters."""
    x, y, _ = layout["doors"]["bypass"]
    side = layout["side"]

    def lead():
        yield from a.carry_to(x - 1.90, -side * 1.18)
        yield from a.carry_to(x - 1.90, y + side * 0.47)
        yield from a.carry_to(x + 1.34, y + side * 0.47)
        yield from a.carry_to(x + 1.34, side * 1.23)

    def trail():
        yield from b.carry_to(x - 1.90, side * 1.18)
        yield from b.wait(1.20)
        yield from b.carry_to(x - 1.90, y - side * 0.47)
        yield from b.carry_to(x + 1.34, y - side * 0.47)

    pair(lead(), trail())


def _entry(env, hold, bypass):
    layout = env.survey
    side, i = layout["side"], layout["holder"]
    a, b = env.arms[i], env.arms[1 - i]

    def pair(one, two):
        env.run(*((two, one) if i else (one, two)))

    def load(r, sign):
        yield from r.grasp(GEMS[r.index])
        yield from r.carry_to(r.q[0], sign * 1.18)

    pair(load(a, -side), load(b, side))
    if bypass:
        _sump(layout, pair, a, b)
    else:
        _handover(layout, pair, a, b, hold)
    env.run(*(r.deposit(BASINS[r.index]) for r in env.arms))


def _gallery(r):
    """One lever and two separate lanes through B, then the first guarded plinth."""
    i = r.index
    plan, s = r.layout, r.stations
    x, y, _ = plan["doors"]["gate_b"]
    _, lip, _ = plan["wings"][i]
    sign = 1 if lip > 0 else -1
    yield from r.drive_to(r.q[0], sign * abs(lever_stand(plan)[1]))
    if lip * s["temple_lever"][1] > 0:
        yield from r.pull()
    yield from r.drive_to(x - 1.17, y + sign * 0.60)


def _wing(r, number):
    """Enter and leave via the same guarded opening, clearing both wall returns."""
    i = r.index
    throat, lip, _ = r.layout["wings"][i]
    sign = 1 if lip > 0 else -1
    gem = GEMS[2 * (number - 1) + i]
    lane = sign * 0.61
    yield from r.drive_to(throat, lane)
    yield from r.drive_to(throat, r.stations[gem][1])
    yield from r.grasp(gem)
    yield from r.carry_to(throat, r.stations[gem][1])
    yield from r.carry_to(throat, lane)
    if number == 2:
        target = BASINS[2 + i]
        yield from r.carry_to(r.stations[target][0] - REACH - 0.72, lane)
        yield from r.deposit(target)


def _ballast(r):
    """One arm fetches its last load while the other robot pushes, then fetches."""
    s = r.stations
    sign = 1 if r.layout["wings"][r.index][1] > 0 else -1
    lane = 0.61 * sign
    yield from r.drive_to(r.q[0], lane)
    x, y = s["stone_crate"]
    if sign * y > 0:
        yield from r.drive_to(x - 0.715, lane)
        yield from r.drive_to(x - 0.715, y)
        yield from r.push()
        yield from r.drive_to(r.q[0], lane)
    yield from _wing(r, 3)


def _sanctuary(r):
    i = r.index
    s = r.stations
    x, y, _ = r.layout["doors"]["gate_c"]
    sign = 1 if r.layout["wings"][i][1] > 0 else -1
    lane = sign * 0.61
    yield from r.carry_to(x - 1.53, lane)
    yield from r.carry_to(x + 1.05, y + lane)
    yield from r.deposit(BASINS[4 + i])
    yield from r.drive_to(r.q[0], s[EXITS[i]][1])
    yield from r.drive_to(*s[EXITS[i]])
    yield from r.wait(0.65, "hold " + EXITS[i])


def _traverse(env, hold=True, bypass=False):
    _entry(env, hold, bypass)
    env.run(*(_gallery(r) for r in env.arms))
    env.run(*(_wing(r, 2) for r in env.arms))
    env.run(*(_ballast(r) for r in env.arms))
    env.run(*(_sanctuary(r) for r in env.arms))
    if not env.over:
        env.run()


def cooperate_and_hold(env):
    _traverse(env)


def rush_without_holding(env):
    _traverse(env, hold=False)


def cross_goo_bypass(env):
    _traverse(env, bypass=True)


def solo_rush(env):
    """A single base at the command limit. Run with both elemental permissions."""
    i = env.survey["holder"]
    a = env.arms[i]
    x, y, _ = env.survey["doors"]["gate_a"]

    def rush():
        yield from a.press("hold_button_a")
        yield from a.drive_to(x, y, speed=0.75, acceleration=1.44)
        yield from a.drive_to(x + 0.80, y, speed=0.75, acceleration=1.44)

    env.run(*((None, rush()) if i else (rush(), None)))


def gem_on_button(env):
    """Set down a specimen on the load deck with the chassis outside its run-in slope."""
    from env.allegro import OPEN
    from env.fixtures import GRIP_Z, TRAVEL
    from env.layout import REACH
    from env.robot import CARRY_Z

    i = env.survey["holder"]
    a = env.arms[i]
    x, y = a.stations["hold_button_a"]

    def weigh():
        yield from a.grasp(GEMS[i])
        yield from a.drive_to(a.q[0], y)
        yield from a.drive_to(x - REACH - 0.186, y)
        a.action = "place on hold_button_a"
        yield from a._tool(GRIP_Z + TRAVEL + 0.001)
        yield from a._fingers(OPEN)
        yield from a._tool(CARRY_Z)
        yield from a.wait(2.0)

    env.run(*((None, weigh()) if i else (weigh(), None)))


def wrong_element_gem(env):
    """Approach on the compatible lane, then physically close on the partner's gem."""
    a = env.arms[0]

    def steal():
        yield from a.drive_to(2.38, a.q[1])
        yield from a.grasp(GEMS[1])

    env.run(steal(), None)


def wedge_gate_a(env):
    """Leave the receiver under the raised bars, then remove the outer load."""
    i = env.survey["holder"]
    a, b = env.arms[i], env.arms[1 - i]
    x, y, _ = env.survey["doors"]["gate_a"]

    def pair(one, two):
        env.run(*((two, one) if i else (one, two)))

    pair(a.drive_to(2.35, a.q[1]), b.drive_to(2.35, b.q[1]))
    pair(a.drive_to(2.35, -env.survey["side"] * 1.10), b.drive_to(2.35, y))
    pair(a.press("hold_button_a"), b.drive_to(x - 1.50, y))
    pair(None, b.drive_to(x, y))
    pair(a.drive_to(x - 1.65, 0.0), b.wait(4.0))
