"""A four-station picking grid and the two recipe keys of a powered workshop."""

import random
from itertools import combinations
from math import dist

SIZE = (0.046, 0.042, 0.055)


def layout(seed):
    r = random.Random(seed)

    def vary(x, y, radius=0.009):
        return [round(v + r.uniform(-radius, radius), 4) for v in (x, y)]

    ore = [vary(x, y) for x in (0.378, 0.542) for y in (-0.242, -0.081)]
    r.shuffle(ore)
    keys = [vary(0.342, 0.211, 0.005), vary(0.601, 0.205, 0.005)]
    r.shuffle(keys)
    return {"ore": ore, "feed": vary(0.478, 0.123, 0.007), "gear": keys[0], "belt": keys[1]}


def describe(seed):
    scene = layout(seed)
    positions = scene["ore"] + [scene[k] for k in ("feed", "gear", "belt")]
    radius = max(dist(p, (0, 0)) for p in positions)
    near = min(dist(a, b) for a, b in combinations(positions, 2))
    problems = []
    if radius > 0.673 or min(p[0] for p in positions) < 0.327:
        problems.append("Outside measured approach range")
    if near < 0.120:
        problems.append("Insufficient inter-fixture clearance")
    return {
        "layout": scene,
        "maximum_radius_m": round(radius, 4),
        "closest_pair_m": round(near, 4),
        "problems": problems,
    }
