"""Bench coordinates in metres. The identity and location of stock vary together."""

from random import Random

ORE = ("ore1", "ore2", "ore3")
BARS = ("Fe1", "Fe2", "Fe3", "Fe4", "Fe5", "Pb1", "Pb2")
WOOD = ("wood1", "wood2")
PRODUCTS = ("chest", "anvil")
ITEMS = ORE + BARS + WOOD + PRODUCTS
INGOTS = dict(zip(ORE, BARS[2:5]))
DRAWER = -0.390
FIRE = -0.260
PRESS = (0, -0.506)
CRAFT = ((-0.13, -0.506), (0.13, -0.506), (-0.13, -0.394), (0, -0.394), (0.13, -0.394))
OUT = ((-0.105, -0.613), (0.105, -0.613))
FORM = (0, -0.394)
STOCK = tuple((x, y) for y in (-0.393, -0.503, -0.612) for x in (0.262, 0.392))
HALF = {
    **dict.fromkeys(ORE, (0.026, 0.035, 0.024)),
    **dict.fromkeys(BARS, (0.024, 0.033, 0.023)),
    **dict.fromkeys(WOOD, (0.026, 0.036, 0.024)),
    "chest": (0.028, 0.036, 0.026),
    "anvil": (0.025, 0.042, 0.030),
}
MASS = {
    **{name: 0.176 if name.startswith("Pb") else 0.13 for name in BARS},
    **dict.fromkeys(ORE, 0.134),
    **dict.fromkeys(WOOD, 0.103),
    "chest": 0.161,
    "anvil": 0.19,
}


def layout(seed):
    stock = Random(11 * seed + 1097)
    jitter = Random(23 * seed + 37)
    names = ["Fe1", "ore2", "Pb1", "Fe2", "ore3", "Pb2"]
    if seed:
        stock.shuffle(names)

    def offset(amount):
        return round(jitter.uniform(-amount, amount), 4) if seed else 0.0

    initial = {"ore1": [DRAWER, -0.665]}
    for name, (x, y) in zip(names + list(WOOD), STOCK + OUT):
        initial[name] = [round(x + offset(0.008), 4), round(y + offset(0.006), 4)]
    return {"version": 2, "base": round(-0.24 + offset(0.132), 4), "initial": initial}


def park(name):
    return ((ITEMS.index(name) - 6) * 0.15, 0, -1.0)


def faults(cfg):
    issues = []
    initial = cfg["initial"]
    if not -0.39 <= cfg["base"] <= -0.085:
        issues.append("base")
    if set(initial) != set(ORE + WOOD + ("Fe1", "Fe2", "Pb1", "Pb2")):
        issues.append("stock")
    for k, (n, (x, y)) in enumerate(initial.items()):
        if n not in HALF:
            continue
        if n != "ore1" and not (-0.628 <= y <= -0.362 and abs(x) < 0.411):
            issues.append("reach")
        if n == "ore1" and (x, y) != (DRAWER, -0.665):
            issues.append("drawer")
        for b, (a, c) in list(initial.items())[k + 1 :]:
            if b in HALF and abs(x - a) < 0.105 and abs(y - c) < 0.085:
                issues.append("gap")
    return sorted(set(issues))
