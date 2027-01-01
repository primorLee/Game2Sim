"""Scripted baselines. All choices compile to the same two motor streams."""

from env.layout import lever_stand
from env.rules import EXITS, GEMS


def nothing(env):
    env.run()


def _collect(env, start):
    env.run(*(r.grasp(GEMS[i + start]) for i, r in enumerate(env.pandas)))


def _remainder(env, a, b, pair):
    # a is now on the side of the latch. The arms change sides over this crossing.
    s = env.survey["stations"]
    side = env.survey["side"]
    pair(a.pull(), None)
    pair(
        *(
            r.waypoints(
                (6.32, t * 0.57), (8.04, t * 0.57), (8.04, s[GEMS[r.index + 2]][1])
            )
            for r, t in ((a, side), (b, -side))
        )
    )
    _collect(env, 2)
    q = s["stone_crate"]
    pusher = a if side * q[1] > 0 else b
    lane = env.survey["doors"]["gate_b"][1]

    def align(r, sign):
        yield from r.drive_to(8.14, sign * 0.61)
        if r == pusher:
            yield from r.drive_to(q[0] - 0.595, sign * 0.61)
            yield from r.push()
        yield from r.drive_to(10.10, sign * 0.61)
        yield from r.drive_to(10.83, lane + sign * 0.55)

    pair(align(a, side), align(b, -side))

    def exit_route(r, sign):
        yield from r.drive_to(12.60, lane + sign * 0.55)
        yield from r.drive_to(*s[EXITS[r.index]])
        yield from r.wait(0.65, "hold " + EXITS[r.index])

    pair(exit_route(a, side), exit_route(b, -side))
    if not env.over:
        env.run()


def _traverse(env, hold=True, bypass=False):
    plan = env.survey
    holder = plan["holder"]
    a, b = env.pandas[holder], env.pandas[1 - holder]
    side = plan["side"]
    door = plan["doors"]["gate_a"][1]

    def pair(one, two):
        env.run(*((two, one) if holder else (one, two)))

    _collect(env, 0)
    if bypass:
        y = plan["doors"]["bypass"][1]
        high, low = y + side * 0.42, y - side * 0.42

        # Wait outside the sump until the leading mast has cleared the
        # converging approach. Turn at the jamb before entering the button bay.
        def trail():
            yield from b.waypoints((2.88, side * 0.87), (4.18, -side * 0.32))
            yield from b.wait(1.75)
            yield from b.waypoints(
                (4.18, low), (5.59, low), (5.59, -0.81 * side), (6.10, -0.81 * side)
            )

        pair(
            a.waypoints(
                (2.81, -side * 1.06),
                (4.22, -side * 1.06),
                (4.26, high),
                (5.59, high),
                (5.59, -side * 0.51),
                (6.14, -side * 0.25),
                (6.14, lever_stand(plan)[1]),
            ),
            trail(),
        )
    else:
        pair(a.press("hold_button_a"), None)

        def receive():
            yield from b.drive_to(2.98, door)
            yield from b.drive_to(6.265, door)
            yield from b.press("hold_button_b")

        def wait_or_go():
            if not hold:
                yield from a.drive_to(3.42, side * 0.01)
            yield from a.wait(0.01, "hold hold_button_a" if hold else "drive")

        pair(wait_or_go(), receive())

        def follow():
            yield from a.drive_to(3.67, door)
            yield from a.drive_to(6.22, door)
            yield from a.drive_to(6.22, lever_stand(plan)[1])

        pair(follow(), b.wait(0.01, "hold hold_button_b"))
    _remainder(env, a, b, pair)


def cooperate_and_hold(env):
    _traverse(env)


def rush_without_holding(env):
    _traverse(env, hold=False)


def cross_goo_bypass(env):
    _traverse(env, bypass=True)


def solo_rush(env):
    """A single base at the command limit. Run with both elemental permissions."""
    i = env.survey["holder"]
    a = env.pandas[i]
    x, y, _ = env.survey["doors"]["gate_a"]

    def rush():
        yield from a.press("hold_button_a")
        yield from a.drive_to(x, y, speed=0.75, acceleration=1.44)
        yield from a.drive_to(x + 0.80, y, speed=0.75, acceleration=1.44)

    env.run(*((None, rush()) if i else (rush(), None)))


def gem_on_button(env):
    """Set down a specimen on the load deck with the chassis outside its run-in slope."""
    from env.fixtures import GRIP_Z, TRAVEL
    from env.layout import REACH
    from env.robot import CARRY_Z, OPEN

    i = env.survey["holder"]
    a = env.pandas[i]
    x, y = a.stations["hold_button_a"]

    def weigh():
        yield from a.grasp(GEMS[i], return_to_seat=False)
        yield from a.drive_to(x - REACH - 0.186, a.q[1])
        yield from a.drive_to(x - REACH - 0.186, y)
        a.action = "place on hold_button_a"
        yield from a._tool(GRIP_Z + TRAVEL + 0.001)
        yield from a._fingers(OPEN)
        yield from a._tool(CARRY_Z)
        yield from a.wait(2.0)

    env.run(*((None, weigh()) if i else (weigh(), None)))


def wrong_element_gem(env):
    """Approach on the compatible lane, then physically close on the partner's gem."""
    a = env.pandas[0]

    def steal():
        yield from a.drive_to(2.94, a.q[1])
        yield from a.grasp(GEMS[1])

    env.run(steal(), None)


def wedge_gate_a(env):
    """Leave the receiver under the raised bars, then remove the outer load."""
    i = env.survey["holder"]
    a, b = env.pandas[i], env.pandas[1 - i]
    x, y, _ = env.survey["doors"]["gate_a"]

    def pair(one, two):
        env.run(*((two, one) if i else (one, two)))

    pair(a.drive_to(2.64, a.q[1]), b.drive_to(2.72, b.q[1]))
    pair(a.press("hold_button_a"), b.drive_to(2.85, y))
    pair(None, b.drive_to(x, y))
    pair(a.drive_to(3.44, 0.0), b.wait(4.0))
