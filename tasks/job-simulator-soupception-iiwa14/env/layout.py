"""Gourmet Chef prep area. All horizontal coordinates are metres."""

import random
from math import dist, hypot

POT = (0.464, 0.0)
TAP = (0.47, -0.327)
LEFT = (0.464, -0.044)
RIGHT = (0.464, 0.044)
FLOOR = 0.030
RADIUS = 0.113
PARTS = ("tomato", "mushroom", "corn", "soup", "nested")
PARK = tuple((-0.30, 0.18 * (i - 2)) for i in range(5))


def layout(seed):
    rng = random.Random(162 + seed)

    def point(x, y):
        return (x + rng.uniform(-0.011, 0.011), y + rng.uniform(-0.011, 0.011))

    loose = [point(0.266, -0.303), point(0.3, -0.142), point(0.29, 0.196)]
    rng.shuffle(loose)
    return loose, point(0.444, 0.309)


def inspect(loose, plate):
    points = loose + [plate, POT, TAP]
    clearance = min(dist(a, b) for i, a in enumerate(points) for b in points[:i])
    reach = max(hypot(*p) for p in points)
    problems = []
    if clearance < 0.13 or reach > 0.605 or min(hypot(*p) for p in points) < 0.292:
        problems.append("outside measured spacing and reach")
    return dict(layout=points, spacing_m=clearance, reach_m=reach, problems=problems)


def describe(seed):
    return inspect(*layout(seed))
