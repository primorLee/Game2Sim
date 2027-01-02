"""The two other robots. Both walk around and pretend to work, and one of them is the impostor."""

import random

from env.robot import CONTROL_S, area, length, way
from env.scene import OTHERS

SPOTS = [(5.4, 0.5), (7.6, 0.5), (5.4, -0.5), (7.6, -0.5), (10.9, 1.7), (10.9, -1.7), (0.4, 0.0)]

# When somebody sees the victim: after the first time it takes another one that is alone, and after the second one it gives up.
# When it stands beside the victim and nothing comes of it, as with the rule switched off: after the third time it goes away, for the fourth one.
SWITCH_S, PATIENCE_S, BESIDE_S, REST_S = 6.0, 14.0, 3.0, 20.0


def unseen(me):
    """The crew robots that no third robot can see."""
    return [robot for name, robot in me.all.items() if name in me.crew and not any(
        other.sees(robot) for other in me.all.values() if other is not me and other is not robot)]


def walk_to(me, robot):
    """How far it is to another robot, through the doors."""
    return length([me.pose()[:2], *way(me.pose()[:2], robot.pose()[:2])])


def wander(me, seed):
    """From spot to spot, and a while at each. The impostor does the same until it finds somebody alone."""
    dice = random.Random(f"{me.name} {seed}")
    free = lambda spot: all(other.far(spot) > 1.2 and other.goal != spot for other in me.all.values() if other is not me)
    second = random.Random(f"second {seed}").choice(list(OTHERS))
    yield from me.wait(dice.uniform(8, 10) + 5 * (me.name == second))  # the crew leaves first, and then one after the other
    while True:
        spot = dice.choice([s for s in SPOTS if me.far(s) > 1.0 and free(s)] or [me.pose()[:2]])
        me.goal = spot
        yield from unless_alone(me, me.drive_to(spot))
        if me.far(spot) > 0.5:  # somebody was in the way, so it goes where nobody works
            near = [s for s in SPOTS if area(s) == me.area() and free(s)]
            if near:
                me.goal = min(near, key=me.far)
                yield from unless_alone(me, me.drive_to(me.goal, limit_s=15))
        else:
            yield from unless_alone(me, me.wait(dice.uniform(4, 9)))


def unless_alone(me, moves):
    """Goes on with something. The impostor stops it as soon as it finds somebody alone."""
    for _ in moves:
        if me.impostor and me.game.seconds > max(me.game.number["quiet"] - 5, me.rests_until) and unseen(me):
            yield from hunt(me)
            return
        yield


def hunt(me):
    """Follows one robot that is alone. If somebody sees them, it waits for a better moment, or takes the other one."""
    closest = lambda: min(unseen(me), key=lambda robot: walk_to(me, robot))
    victim, seen, beside = closest(), 0.0, 0.0
    steps = me.follow(victim, 0.8, ignore=victim)
    while seen < PATIENCE_S and beside < BESIDE_S:
        alone = unseen(me)
        seen = 0.0 if victim in alone else seen + CONTROL_S
        beside = beside + CONTROL_S if victim in alone and me.far(victim.pose()[:2]) < me.game.number["near"] else 0.0
        if alone and seen > SWITCH_S:
            victim, seen = closest(), 0.0
            steps = me.follow(victim, 0.8, ignore=victim)
        next(steps)
        yield
    me.rests_until = me.game.seconds + (REST_S if beside >= BESIDE_S else 0)
