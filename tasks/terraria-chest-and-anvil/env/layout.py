"""Positions and identities of the free bodies. All dimensions are metres."""

from random import Random

TOP = 0.714
STOCK = (
    (0.35, -0.497),
    (0.53, -0.497),
    (0.71, -0.497),
    (0.89, -0.497),
    (0.44, -0.633),
    (0.62, -0.633),
    (0.80, -0.633),
)
ORE = ("ore1", "ore2", "ore3")
BARS = ("Fe1", "Fe2", "Fe3", "Fe4", "Fe5", "Pb1", "Pb2")
WOOD = ("wood1", "wood2")
PRODUCTS = ("chest", "anvil")
ITEMS = ORE + BARS + WOOD + PRODUCTS
INGOTS = dict(zip(ORE, BARS[2:5]))
HALF = {
    **dict.fromkeys(BARS, (0.030, 0.050, 0.023)),
    **dict.fromkeys(ORE, (0.032, 0.057, 0.028)),
    **dict.fromkeys(WOOD, (0.033, 0.060, 0.028)),
    "chest": (0.038, 0.062, 0.038),
    "anvil": (0.039, 0.055, 0.041),
}
MASS = {
    **{n: 0.338 if n.startswith("Pb") else 0.235 for n in BARS},
    **dict.fromkeys(ORE, 0.205),
    **dict.fromkeys(WOOD, 0.175),
    "chest": 0.269,
    "anvil": 0.319,
}
CRAFT = (
    (-0.166, -0.630),
    (-0.018, -0.630),
    (-0.205, -0.487),
    (-0.052, -0.487),
    (0.101, -0.487),
)
FORGE = (0.101, -0.630)
FORM = (-0.052, -0.555)
OUT = ((-0.439, -0.55), (-0.652, -0.55))


def layout(seed):
    stock_rng = Random(5 * seed + 7841)
    base_rng = Random(11 * seed + 8179)
    pad_rng = Random(7 * seed + 1657)

    def noise(rng, d):
        return round(rng.uniform(-d, d), 5) if seed else 0.0

    stock = list(STOCK)
    # The furnace gets three nearby carriers. Shuffle the metals independently.
    slots = [2, 4, 0]
    if seed:
        slots[0] = stock_rng.choice((1, 2, 5))
    rest = [i for i in range(7) if i not in slots]
    metals = ["Pb1", "Fe1", "Pb2", "Fe2"]
    if seed:
        stock_rng.shuffle(metals)
    initial = {}
    for name, j in zip(list(ORE) + metals, slots + rest):
        x, y = stock[j]
        initial[name] = [
            round(x + noise(stock_rng, 0.006), 5),
            round(y + noise(stock_rng, 0.003), 5),
        ]
    desk = noise(pad_rng, 0.012)
    output = noise(pad_rng, 0.021)
    for name, (x, y) in zip(WOOD, OUT):
        initial[name] = [
            round(x + output + noise(stock_rng, 0.006), 5),
            round(y + noise(stock_rng, 0.02), 5),
        ]
    return {
        "base": round(0.73 + noise(base_rng, 0.053), 5),
        "initial": initial,
        "desk": desk,
        "output": output,
    }


def park(name):
    # Gravity-compensated bodies live below the floor until a recipe creates them.
    return ((ITEMS.index(name) - 6) * 0.25, 0, -1.0)


def faults(cfg):
    raw = cfg["initial"]
    problems = []
    if set(raw) != set(ORE + WOOD + ("Fe1", "Fe2", "Pb1", "Pb2")):
        problems.append("inventory")
    if not (0.62 <= cfg["base"] <= 0.82):
        problems.append("base")
    if abs(cfg["desk"]) > 0.015 or abs(cfg["output"]) > 0.025:
        problems.append("work surfaces")
    for k, (a, (x, y)) in enumerate(raw.items()):
        if a not in HALF:
            continue
        if not (-0.641 < y < -0.395):
            problems.append("reach")
        cx, width = (-0.545 + cfg["output"], 0.238) if a in WOOD else (0.62, 0.379)
        if abs(x - cx) + HALF[a][0] > width or abs(y + 0.56) + HALF[a][1] > 0.176:
            problems.append("support")
        for b, (u, v) in list(raw.items())[k + 1 :]:
            if abs(x - u) < 0.145 and abs(y - v) < 0.122:
                problems.append("clearance")
    return sorted(set(problems))
