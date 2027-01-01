"""Coordinates in metres in the active R5 base frame. Table top is 10 mm below base."""

from itertools import combinations
from math import dist
from random import Random

SOURCES = tuple((x, y) for x in (0.205, 0.293) for y in (-0.084, 0.042, 0.168))
SLOTS = tuple((0.391, y) for y in (-0.160, -0.055, 0.050, 0.155))
SWITCH = (0.290, -0.205)
TABLE = -0.010
DECK = TABLE + 0.012
SIDE = 0.038
HEIGHT = 0.057
GRIP_Z = TABLE + 0.031
RECIPE = {"ore": "YBYB", "wood": "RBRB"}


def layout(seed):
    rng = Random(seed)
    colors = list("YYRRBB")
    rng.shuffle(colors)
    coords = [[round(v + rng.uniform(-0.005, 0.005), 5) for v in p] for p in SOURCES]
    return dict(
        request=("ore", "wood")[seed % 2],
        colors="".join(colors),
        sources=coords,
        slots=[list(x) for x in SLOTS],
        switch=list(SWITCH),
    )


def describe(seed):
    L = layout(seed)
    points = L["sources"] + L["slots"] + [L["switch"]]
    spacing = min(dist(a, b) for a, b in combinations(points, 2))
    radial = max(dist((0, 0), p) for p in points)
    problems = []
    if spacing < 0.074:
        problems.append("Insufficient center spacing")
    if radial > 0.46:
        problems.append("Outside the provisional R5 work area")
    return dict(
        layout=L,
        minimum_spacing_m=round(spacing, 5),
        outer_radius_m=round(radial, 5),
        objects=len(L["sources"]),
        problems=problems,
    )
