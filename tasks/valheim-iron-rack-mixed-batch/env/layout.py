"""All lengths are in metres, seeds choose positions only."""

from random import Random

START = (0.535, -0.495)
HALF = (0.038, 0.064, 0.031)
MEATS = [
    ("boar", *START),
    ("lox", 0.717, -0.495),
    ("boar2", 0.90, -0.495),
    ("lox2", 0.59, -0.636),
    ("lox3", 0.77, -0.636),
]


def layout(seed):
    rng = Random(seed)

    def delta(r):
        return round(rng.uniform(-r, r), 5) if seed else 0

    return {
        "base": START[0] + 0.0215 + delta(0.017),
        "tray": delta(0.025),
        "raw": [
            (n, round(x + delta(0.007), 5), round(y + delta(0.003), 5))
            for n, x, y in MEATS
        ],
    }
