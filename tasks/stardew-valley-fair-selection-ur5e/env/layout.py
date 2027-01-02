"""Version 2. Distances in metres, with z=0 at the counter."""

import random
from collections import Counter

from env.rules import GOODS, score, select

HEIGHT = 0.064
MASSES = dict(zip(GOODS, [0.11, 0.11, 0.11, 0.085, 0.09, 0.12]))
PITCH = 0.096
ROWS = 3
KIND = "fair"
INSTRUCTION = (
    "Win first place. Choose nine normal-quality exhibits and ring the bell. "
    "Aim for 90 points. A category earns its bonus once."
)


def build(seed):
    rng = random.Random(seed)
    jars = list(GOODS)[:3]
    stock = list(GOODS) + [rng.choice(jars) for _ in range(6)]
    rng.shuffle(stock)
    sources = [
        [
            round(0.33 + 0.10 * r + rng.uniform(-0.005, 0.005), 4),
            round(-0.359 + 0.095 * c + rng.uniform(-0.005, 0.005), 4),
            0.012,
        ]
        for r in range(3)
        for c in range(4)
    ]
    x = round(0.43 + rng.uniform(-0.008, 0.008), 4)
    y = round(0.184 + rng.uniform(-0.008, 0.008), 4)
    cells = [[x + (r - 1) * PITCH, y + (c - 1) * PITCH, 0.025] for r in range(3) for c in range(3)]
    return dict(
        version=2,
        stock=stock,
        sources=sources,
        cells=cells,
        buttons=[[0.22, 0.30, 0.077], [0.22, 0.20, 0.077], [0.22, 0.40, 0.077]],
        trays=[[x, y, 0.025]],
    )


def possible(stock):
    count = Counter(stock)
    if len(stock) != 12 or set(stock) != set(GOODS):
        return False
    if any(count[k] != 1 for k in ["pumpkin", "milk", "melon"]):
        return False
    return score([stock[i] for i in select(stock)]) >= 90


def public(game):
    return dict(
        instruction=INSTRUCTION,
        prices_g={k: v[1] for k, v in GOODS.items()},
        categories={k: v[0] for k, v in GOODS.items()},
        points=game.score,
    )
