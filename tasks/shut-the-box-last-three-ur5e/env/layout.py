"""SI units. The numbered rack may be installed left-first or right-first."""

from math import pi
from random import Random

STEP = 0.002
LIMIT = 120
DECK = 0.026
KEY = (0.546, -0.149)
PIVOT = 0.396
SLIDER = 0.572
OPEN = 0.79
CLOSED = pi


def direction(seed):
    return Random(170011 + seed).choice((-1, 1))


def lane(n, order):
    return order * (n - 5) * 0.056


def start(seed):
    order = direction(seed)
    return [(n, lane(n, order)) for n in range(1, 10)]
