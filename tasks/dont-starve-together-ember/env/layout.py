import random

from .cast import FIRES


def scene(seed):
    rng = random.Random(seed)
    rng.randint(-9, 9)  # Keep scenery consistent with the published pilot seeds.
    rocks = [
        (rng.uniform(-2.8, 2.8), rng.uniform(1.32, 2.83), rng.uniform(0.13, 0.25))
        for _ in range(7)
    ]
    rocks.append((rng.uniform(-0.35, 0.35), 2.32, 0.24))
    layout = {"seed": seed, "rocks": rocks}
    r = random.Random(778 + seed)
    layout["wood"] = [
        (x - gap + r.uniform(-0.012, 0.012), r.uniform(-0.572, -0.398))
        for x in FIRES
        for gap in [0.51, 0.71]
    ]
    return layout
