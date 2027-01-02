"""Version 3. Metres, with z=0 at the counter."""

import random
from collections import Counter

from env.rules import PANTRY

HEIGHT = 0.044
MASSES = {"monster": 0.075, "morsel": 0.082, "berries": 0.065}
PITCH = 0.094
ROWS = 2
KIND = "pots"
INSTRUCTION = (
    "Prepare two orders of Meatballs. Fill each cooker with four portions, "
    "then press its start switch. Ingredients are committed at start."
)


def build(seed):
    rng = random.Random(seed)
    stock = list(PANTRY)
    rng.shuffle(stock)
    sources = [
        [
            round(0.365 + r * 0.123 + rng.uniform(-0.006, 0.006), 4),
            round(-0.354 + c * 0.093 + rng.uniform(-0.004, 0.004), 4),
            0.015,
        ]
        for r in range(2)
        for c in range(4)
    ]
    cells, buttons, trays = [], [], []
    for p in range(2):
        x = round(0.332 + p * 0.236 + rng.uniform(-0.006, 0.006), 4)
        y = round(0.147 + rng.uniform(-0.007, 0.007), 4)
        trays.append([x, y, 0.080])
        cells.extend(
            [[x + (r - 0.5) * PITCH, y + (c - 0.5) * PITCH, 0.080] for r in range(2) for c in range(2)]
        )
        buttons.append([x, y + 0.157, 0.114])
    return dict(version=3, stock=stock, sources=sources, cells=cells, buttons=buttons, trays=trays)


def possible(stock):
    return Counter(stock) == Counter(PANTRY)


def public(game):
    return dict(
        instruction=INSTRUCTION,
        food_value=game.score,
        ready=dict(game.ready),
        cooking=sorted(game.cooking),
    )
