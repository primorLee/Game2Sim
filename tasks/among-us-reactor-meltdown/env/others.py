"""The two other robots. Both walk around and pretend to work, and one of them is the impostor."""

import random

from env.robot import CONTROL_S, length, way

SPOTS = [(5.4, 0.5), (7.6, 0.5), (5.4, -0.5), (7.6, -0.5), (10.9, 1.7), (10.9, -1.7), (2.6, 0.0)]

SWITCH_S, PATIENCE_S = 3.0, 12.0  # when somebody sees the victim: after this time it takes another one that is alone, and after this time it gives up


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
    yield from me.wait(dice.uniform(5, 9))
    while True:
        spot = dice.choice([s for s in SPOTS if me.far(s) > 1.0 and all(other.far(s) > 1.2 for other in me.all.values() if other is not me)] or [me.pose()[:2]])
        for walk in (me.drive_to(spot), me.wait(dice.uniform(4, 9))):
            for _ in walk:
                if me.impostor and me.game.seconds > me.game.number["quiet"] - 5 and unseen(me):
                    yield from hunt(me)
                    break
                yield


def hunt(me):
    """Follows one robot that is alone. If somebody sees them, it takes the other one, or walks along and waits for a better moment."""
    closest = lambda: min(unseen(me), key=lambda robot: walk_to(me, robot))
    victim, seen = closest(), 0.0
    while seen < PATIENCE_S:
        alone = unseen(me)
        seen = 0.0 if victim in alone else seen + CONTROL_S
        if alone and seen > SWITCH_S:
            victim, seen = closest(), 0.0
        place = victim.pose()[:2]
        if me.far(place) < 0.8:
            me.stop()
        else:
            me.step_to(place, ignore=victim)
        yield
