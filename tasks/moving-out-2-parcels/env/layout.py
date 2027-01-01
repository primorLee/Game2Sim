"""One pickup row, a low concrete divider and a floor-level loading bay."""

import random
from itertools import combinations
from math import dist

from env.rules import BAY

LANES = (0.186, 0.078, -0.030, -0.138, -0.246)
SIZE = (0.076, 0.066, 0.080)
DROPS = (1.336, 1.649, 1.336, 1.649, 1.336)
BASE_Y = 0.576
BYPASS_Y = 1.46
START_X = -1.78


def layout(seed, count=5):
    if count not in (1, 5):
        raise ValueError("Use one carton for the pilot or five for evaluation")
    rng = random.Random(seed)
    return {
        f"box_{i + 1}": [
            round(-1.40 + rng.uniform(-0.072, 0.072), 5),
            round(y + rng.uniform(-0.006, 0.006), 5),
            0.041,
        ]
        for i, y in enumerate(LANES[:count])
    }


def describe(seed):
    starts = layout(seed)
    problems = []
    closest = min(dist(a, b) for a, b in combinations(starts.values(), 2))
    if closest < 0.09:
        problems.append("Starting cartons too close")
    reach = [BASE_Y - 0.3504 - v[1] for v in starts.values()]
    if min(reach) < 0 or max(reach) > 0.52:
        problems.append("Outside arm stroke")
    if min(DROPS) - SIZE[0] / 2 < BAY[0] or max(DROPS) + SIZE[0] / 2 > BAY[1]:
        problems.append("Outside bay")
    return {
        "layout": starts,
        "min_center_spacing_m": round(closest, 5),
        "longest_extension_m": round(max(reach), 5),
        "problems": problems,
    }
