"""Placement pockets on a jig, in metres relative to the Panda base."""

from math import dist
from random import Random

SLOTS = [(0.31, -0.225), (0.45, -0.225), (0.59, -0.225), (0.365, -0.08), (0.515, -0.08)]
SCALE = (0.46, 0.17)
BUTTON = (0.34, 0.195)


def layout(seed):
    rng = Random(seed)
    crops = list("WWWWCC")
    preload = crops.pop(0 if seed % 2 == 0 else -1)
    rng.shuffle(crops)
    positions = [
        (x + rng.randint(-4, 4) / 1000, y + rng.randint(-4, 4) / 1000) for x, y in SLOTS
    ]
    return {"preload": preload, "crops": "".join(crops), "positions": positions}


def describe(seed):
    cfg = layout(seed)
    pts = cfg["positions"] + [SCALE, BUTTON]
    problems = []
    if min(dist(a, b) for i, a in enumerate(pts) for b in pts[:i]) < 0.125:
        problems.append("hand clearance")
    if max(dist(p, (0, 0)) for p in pts) > 0.65:
        problems.append("outside tested radius")
    if sorted(cfg["preload"] + cfg["crops"]) != sorted("WWWWCC"):
        problems.append("wrong quantities")
    return {
        "layout": cfg,
        "objects": 5,
        "problems": problems,
        "corn_at_start": int(cfg["preload"] == "C") * 2,
        "farthest_m": max(dist(p, (0, 0)) for p in pts),
    }
