"""Five prep locations, five serving wells and five hot bays on a common worktop."""

import math
from random import Random

PORTIONS = ("B1", "L1", "B2", "L2", "L3")
KINDS = {"B": "Boar", "L": "Lox"}
ITEMS = ("wood",) + PORTIONS
DRAWER = -0.390
FIRE = -0.260
PRESS = (0.410, -0.470)
X = (-0.139, -0.025, 0.089, 0.203, 0.317)
PREP_Y = -0.374
SERVE_Y = -0.482
RACK_Y = -0.601
BOARD = 0.007
PLATE = 0.009
GRATE = 0.037
BAYS = tuple((x, RACK_Y) for x in X)
SERVE = tuple((x, SERVE_Y) for x in X)
PREP = tuple((x, PREP_Y) for x in X)


def layout(seed):
    order = Random(19 * seed + 451)
    offset = Random(29 * seed + 197)
    slots = list(range(5))
    if seed:
        order.shuffle(slots)

    def jitter(width):
        return offset.uniform(-width, width) if seed else 0.0

    starts = {"wood": [DRAWER, -0.665]}
    for name, slot in zip(PORTIONS, slots):
        x, y = PREP[slot]
        starts[name] = [round(x + jitter(0.008), 4), round(y + jitter(0.007), 4)]
    return dict(
        version=2,
        base=round(-0.24 + jitter(0.128), 4),
        initial=starts,
        columns=dict(zip(PORTIONS, slots)),
    )


def faults(cfg):
    errors = []
    if not -0.38 <= cfg["base"] <= -0.09:
        errors.append("base")
    start, columns = cfg["initial"], cfg["columns"]
    if set(start) != set(ITEMS) or start.get("wood") != [DRAWER, -0.665]:
        errors.append("stock")
    if set(columns) != set(PORTIONS) or set(columns.values()) != set(range(5)):
        return errors + ["columns"]
    for name in PORTIONS:
        if name not in start:
            continue
        p = start[name]
        if math.dist(p, PREP[columns[name]]) > 0.013:
            errors.append("prep")
        if any(math.dist(p, q) < 0.096 for item, q in start.items() if item != name):
            errors.append("gap")
    return sorted(set(errors))
