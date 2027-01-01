"""Order labels are crossed so the greatest frequency and greatest capacity differ."""

import random
from math import dist

SIZE = (0.132, 0.024, 0.070)
KEYS = ("unlatch", "power")
HEIGHT = {"unlatch": 0.078, "power": 0.086}


def layout(seed):
    r = random.Random(seed)

    def vary(x, y, delta=0.006):
        return [round(z + r.uniform(-delta, delta), 4) for z in (x, y)]

    order = r.choice((16, 32))
    socket = vary(0.473, 0.004)
    slots = [vary(0.376, -0.217, 0.012), vary(0.572, -0.217, 0.012)]
    r.shuffle(slots)
    return {
        "socket": socket,
        "return": vary(0.395, 0.242),
        "unlatch": [round(socket[0] + 0.093, 4), socket[1]],
        "power": [0.611, -0.107],
        "order_gb": order,
        "spares": [
            {"at": slots[0], "gb": order, "mhz": r.choice((2400, 2666))},
            {"at": slots[1], "gb": order // 2, "mhz": r.choice((3200, 3600))},
        ],
    }


def describe(seed):
    scene = layout(seed)
    positions = [scene[k] for k in ("socket", "return", *KEYS)] + [x["at"] for x in scene["spares"]]
    radius = max(dist(p, (0, 0)) for p in positions)
    problems = []
    if radius > 0.68 or min(p[0] for p in positions) < 0.33:
        problems.append("Outside measured approach range")
    if dist(*[x["at"] for x in scene["spares"]]) < SIZE[0] + 0.035:
        problems.append("Spare sleeves overlap")
    return {"layout": scene, "maximum_radius_m": round(radius, 4), "problems": problems}
