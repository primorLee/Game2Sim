"""Game2Sim entry points. Loading the layout planner requires only Python."""
import math

from env.layout import DROP_X, KEYS, READER, ROWS, layout
from policies import plans


def describe(seed):
    xy, prices = layout(seed)
    problems = faults(xy)
    gap = min(abs(a[1] - b[1]) for a, b in zip(xy, xy[1:]))
    return dict(layout=[xy, prices], problems=problems, pitch_mm=round(gap * 1000),
                total_cents=sum(prices), to_reader_m=round(sum(math.dist(p, READER) for p in xy), 3))


def faults(xy):
    places = xy + [(DROP_X, y) for y in ROWS] + [READER] + list(KEYS.values())
    problems = []
    if any(max(abs(x), abs(y)) > .2 for x, y in places):
        problems.append("target outside gantry range")
    gap = min(abs(a[1] - b[1]) for a, b in zip(xy, xy[1:]))
    if gap < .045:
        problems.append("cartons overlap or leave too little pad clearance")
    if max(x for x, y in xy) + .032 > -.068 or DROP_X - .032 < .068:
        problems.append("open gripper overlaps terminal")
    return problems


def run(plan, seed, rules_off=()):
    from env.robot import Checkout, Controls

    robot = Checkout(seed, rules_off)
    g = robot.game
    try:
        policy = getattr(plans, plan)
        policy(robot if plan in ("win", "lose", "shortcut") else Controls(robot))
        if not g.over:
            g.happen("stop")
    finally:
        robot.save("-".join([plan, str(seed), *sorted(rules_off)]))
    return dict(completed=g.completed, timed_out=g.timed_out, seconds=round(g.seconds, 4),
                source_score=g.score, benchmark_score=g.progress, start=robot.start, events=g.events,
                notes=f"{g.order} paid, {g.revenue} cents")
