"""Positions are metres in the Panda base frame. Each pair shares every loose pose."""

import math
import random

DOCKS = ((0.27, 0.35), (0.475, 0.35))
SWITCH = (0.475, -0.35)
SOCKETS = tuple((0.48, i * 0.11) for i in range(-2, 3))
PARTS = ("battery", "bulb1", "bulb2", "bulb3", "bulb4", "bulb5")


def layout(seed):
    rng = random.Random(160 + seed // 2)
    bus = (rng.randrange(2) + seed % 2) % 2
    points = [(0.27, -0.35)] + [(0.31, y) for _, y in SOCKETS]
    loose = [(x + rng.uniform(-0.009, 0.009), y + rng.uniform(-0.009, 0.009)) for x, y in points]
    return loose, bus


def inspect(loose, bus):
    points = loose + list(DOCKS + SOCKETS) + [SWITCH]
    radius = max(math.hypot(*p) for p in points)
    nearest = min(math.dist(p, q) for i, p in enumerate(points) for q in points[:i])
    problems = []
    if radius > 0.61 or min(math.hypot(*p) for p in points) < 0.29:
        problems.append("outside preflight annulus")
    if nearest < 0.088:
        problems.append("too little clearance")
    return dict(layout=[loose, bus], bus=bus, reach_m=radius, spacing_m=nearest, problems=problems)


def describe(seed):
    return inspect(*layout(seed))
