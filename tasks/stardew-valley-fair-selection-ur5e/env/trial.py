"""Entry points for Game2Sim. Scanning layouts only needs the standard library."""

import math
from itertools import combinations

from env import layout
from policies import plans


def faults(world):
    problems = []
    pick, cells, buttons = world["sources"], world["cells"], world["buttons"]
    if not layout.possible(world["stock"]):
        problems.append("wrong stock")
    if any(
        not 0.29 <= math.hypot(x, y) <= 0.67 or not 0.01 <= z <= 0.085
        for x, y, z in pick + cells + buttons
    ):
        problems.append("outside arm envelope")
    if min(math.dist(a[:2], b[:2]) for a, b in combinations(pick + cells + buttons, 2)) < 0.081:
        problems.append("insufficient clearance")
    if len(cells) != len(world["trays"]) * layout.ROWS**2:
        problems.append("wrong number of wells")
    return problems


def describe(seed):
    world = layout.build(seed)
    all_sites = world["sources"] + world["cells"] + world["buttons"]
    return dict(
        problems=faults(world),
        layout=world,
        min_spacing_m=round(min(math.dist(p[:2], q[:2]) for p, q in combinations(all_sites, 2)), 4),
        reach_m=round(max(math.hypot(*p[:2]) for p in all_sites), 4),
        travel_span_m=round(max(math.dist(p, q) for p in world["sources"] for q in world["cells"]), 4),
    )


def run(plan, seed, rules_off=()):
    from env.station import Station

    robot = Station(seed, rules_off)
    return robot.play(getattr(plans, plan), plan)
