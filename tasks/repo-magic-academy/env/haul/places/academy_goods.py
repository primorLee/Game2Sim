"""The goods of the school of magic: what they look like, what of them is solid, where a hand holds them.

Names, values, masses and toughness are those that such things have in the original, but for the names of
the besom, the book and the flask, and the masses of the besom and of the cube. The models are our own. Every thing stands
on z = 0, also those that hang in the air as soon as somebody lets go of them.
"""

from __future__ import annotations

import math

import numpy as np

from haul.paint import paint
from haul.places import academy_fine as fine
from haul.rules import DELICATE, GLASS, NORMAL, STURDY, THIN, Toughness
from haul.shapes import Box, Mesh, Model, Part, _skin, block, bumpy, cylinder, ellipsoid, join, merged, moved, prism, ring, rounded_block, scaled, tube, turned, upright
from haul.things import BRASS, COPPER, CREAM, DARK, GOLD, RED, WOOD_DARK, Hold, Kind, ball, smooth, stack

LIVELY_WOOD = Toughness(30, 100)  # the besom's
VIOLET, VIOLET_DARK = paint("6a3fb0", rough=0.45), paint("3c2468", rough=0.5)
CLEAR = paint("dfe9ff", rough=0.04, clear=0.70)
CORK = paint("b88a58", rough=0.9)
BONE = paint("e2d6ba", rough=0.7)
UP = math.pi / 2


def lathe(points, sides: int = 24, steps: int = 3) -> Mesh:
    """Turned and filled, as haul.things.full does it, but with fewer triangles."""
    line = smooth(points, steps) if steps else np.asarray(points, dtype=float)
    return turned([(0, line[0][1]), *map(tuple, line), (0, line[-1][1])], sides)


def cone(radius: float, high: float, at=(0, 0, 0), sides: int = 8) -> Mesh:
    """Its foot is at `at`."""
    return cylinder(radius, high / 2, (at[0], at[1], at[2] + high / 2), sides, 1e-4)


def flat_below(mesh: Mesh, under: float) -> Mesh:
    """So that a round thing stands still: what is lower than this is taken down to the floor."""
    v, f = mesh
    v = np.array(v)
    v[:, 2] = np.where(v[:, 2] < under, 0.0, v[:, 2])
    return v, f


# ---------------------------------------------------------------- those that move by themselves


def flying_besom():
    """It lies along x with its tail behind, as it does in the air. What is solid of the tail is thin,
    so that the whole besom balances where the hand takes it."""
    wood = paint("6d4325", rough=0.32)
    straw, straw_dark, straw_light = (paint(c, rough=0.95) for c in ("b28445", "80572a", "d2a963"))
    z, rng = 0.062, np.random.default_rng(3)

    def along(mesh, x):
        return moved(mesh, (x, 0, z), 0, -UP)

    stick = tube(
        [(-0.19, 0, z), (-0.05, 0, z + 0.001), (0.08, 0, z + 0.001), (0.22, 0, z - 0.005), (0.34, 0, z + 0.002), (0.44, 0, z + 0.022)],
        [0.0125, 0.0125, 0.0122, 0.0118, 0.0112, 0.0105], 14,
    )
    tail = along(lathe([(0.017, 0.0), (0.036, 0.045), (0.053, 0.125), (0.049, 0.22), (0.030, 0.285)], 20), -0.155)
    twigs: list[list[Mesh]] = [[], [], []]
    for i in range(33):
        a, far, wide = i * 2.399, rng.uniform(0.27, 0.325), rng.uniform(0.040, 0.0585)
        line = [(0.020, 0.005), (0.043, 0.06), (0.0585, 0.14), (0.0575, 0.21), (wide, far)]
        points = [(-0.155 - s, r * math.cos(a), z + r * math.sin(a)) for r, s in line]
        twigs[i % 3].append(tube(points, [0.0035, 0.0034, 0.0032, 0.0028, 0.0012], 4))
    bands = [moved(ring(r, 0.0036, sides=20, around=6), (x, 0, z), 0, UP) for x, r in ((-0.158, 0.0185), (-0.172, 0.026), (-0.187, 0.033))]
    runes = [moved(ring(0.0124, 0.0014, sides=16, around=5), (x, 0, z + 0.0005), 0, UP) for x in (0.10, 0.115, 0.13, 0.18, 0.195)]
    knob = ball(0.0165, (0.452, 0, z + 0.025), 14)
    gem = ball((0.012, 0.012, 0.009), (-0.172, 0, z + 0.031), 10)
    model = [
        Part(stick, wood),
        Part(join(tail, *twigs[0]), straw),
        Part(join(*twigs[1]), straw_dark),
        Part(join(*twigs[2]), straw_light),
        Part(join(*bands, *runes, knob), GOLD),
        Part(gem, paint("37e6d2", rough=0.1, glow=2.0)),
    ]
    solids = [
        Box((0.310, 0.0125, 0.0125), (0.130, 0, z)),
        Box((0.150, 0.056, 0.003), (-0.315, 0, z)),
        Box((0.150, 0.003, 0.0595), (-0.315, 0, z)),
        ball(0.0165, (0.452, 0, z + 0.025), 8),
    ]
    return model, solids, Hold((-0.085, 0, z + 0.001), 0.025, across=UP), fine.flying_besom()


COVER, GUMS = paint("4a2350", rough=0.55), paint("8f2338", rough=0.5)
HINGE = (-0.074, 0.024)  # of the covers


def biting_book():
    """It stands on its lower edge. Its covers are not here, as they open and close: see `jaws`."""
    pages = block((0.064, 0.0165, 0.090), (0.001, 0, 0.107))
    lines = [block((0.0645, 0.0168, 0.0008), (0.001, 0, z)) for z in np.linspace(0.030, 0.184, 12)]
    boards = [block((0.069, 0.0025, 0.095), (0, s * 0.0195, 0.107)) for s in (1, -1)]
    spine = scaled(cylinder(0.0265, 0.099, sides=20), (0.50, 1, 1))
    ribs = [scaled(ring(0.0268, 0.0030, sides=20, around=6), (0.52, 1, 1)) for _ in range(4)]
    tongue = tube([(0.050, 0, 0.098), (0.080, 0, 0.096), (0.103, 0.001, 0.084), (0.112, 0.003, 0.062)], [0.010, 0.010, 0.008, 0.003], 8)
    feet = [ball((0.012, 0.0075, 0.0055), (x, s * 0.019, 0.0055), 8) for x in (-0.058, 0.058) for s in (1, -1)]
    model = [
        Part(pages, CREAM),
        Part(join(*lines), paint("c9b68c", rough=0.9)),
        Part(join(*boards), GUMS),
        Part(moved(spine, (HINGE[0], 0, 0.107)), COVER),
        Part(join(*(moved(r, (HINGE[0], 0, z)) for r, z in zip(ribs, (0.030, 0.075, 0.139, 0.184))), *feet), BRASS),
        Part(tongue, paint("e2384a", rough=0.35)),
    ]
    return model, [Box((0.0755, 0.0290, 0.1035), (0, 0, 0.1035))], Hold((-0.012, 0, 0.166), 0.058, across=UP), fine.biting_book()


def jaws(angle: float) -> Model:
    """The two covers of the biting book, each opened by so much, with teeth and eyes."""
    if looks := fine.jaws(angle):
        return merged(looks)
    leather, metal, teeth, whites, black = [], [], [], [], []
    for s in (1, -1):

        def on(mesh, s=s):
            """From where it is while the book is shut."""
            v, f = mesh
            return moved((v - (HINGE[0], s * HINGE[1], 0), f), (HINGE[0], s * HINGE[1], 0), s * angle)

        leather.append(on(rounded_block((0.0755, 0.0030, 0.1005), 0.003, (0.0005, s * 0.0262, 0.107))))
        corners = [(x, z) for x in (-0.050, 0.064) for z in (0.020, 0.194)]
        metal += [on(rounded_block((0.0125, 0.0040, 0.0125), 0.003, (x, s * 0.0262, z))) for x, z in corners]
        metal.append(on(moved(ring(0.0185, 0.0028, sides=20, around=6), (0.040, s * 0.0295, 0.140), 0, 0, UP)))
        metal.append(on(moved(ring(0.0110, 0.0018, sides=16, around=6), (-0.012, s * 0.0292, 0.070), 0, 0, UP)))
        whites.append(on(ellipsoid((0.0165, 0.0090, 0.0165), (0.040, s * 0.0285, 0.140), 8, 14)))
        black.append(on(ellipsoid((0.0035, 0.0030, 0.0115), (0.041, s * 0.0372, 0.140), 6, 8)))
        for k in range(8):
            z = 0.022 + 0.0225 * k + (0.0112 if s < 0 else 0.0)
            teeth.append(on(moved(cone(0.0062, 0.021, sides=6), (0.0745, s * 0.0235, z), -s * 0.55, UP)))
    return merged([
        Part(join(*leather), COVER), Part(join(*metal), BRASS), Part(join(*teeth), paint("f6efdc", rough=0.3)),
        Part(join(*whites), paint("ffd23e", rough=0.15, glow=0.8)), Part(join(*black), DARK),
    ])


def crystal_ball():
    """A ball of glass without a stand. It lies on a small flat place, which a push takes it out of."""
    r, high = 0.033, 0.0325
    shell = flat_below(ellipsoid((r, r, r), (0, 0, high), 16, 26), 0.0006)
    swirls = []
    for k in range(3):
        t = np.linspace(0, 1, 11)
        a, out = 2.1 * k + 4.4 * t, 0.024 * np.sin(math.pi * (0.12 + 0.80 * t))
        points = np.column_stack([out * np.cos(a), out * np.sin(a), high - 0.021 + 0.042 * t])
        swirls.append(tube(points, 0.0052 * np.sin(math.pi * (0.10 + 0.80 * t)) + 0.0008, 7))
    model = [
        Part(shell, paint("dcd4ff", rough=0.02, clear=0.60)),
        Part(join(swirls[0], swirls[2]), paint("8a3cff", rough=0.4, glow=1.3)),
        Part(swirls[1], paint("22c8dc", rough=0.4, glow=1.3)),
        Part(ball(0.0072, (0, 0, high), 10), paint("fff2ff", glow=5.0)),
    ]
    solid = flat_below(ellipsoid((r, r, r), (0, 0, high), 7, 10), 0.004)
    return model, [solid], Hold((0, 0, high + 0.001), 0.066), fine.crystal_ball()


def floating_flask():
    outline = [(0.015, 0.0), (0.031, 0.007), (0.0425, 0.030), (0.0405, 0.054), (0.0240, 0.078), (0.0140, 0.090)]
    inside = [(0.012, 0.004), (0.028, 0.010), (0.0385, 0.030), (0.0372, 0.050), (0.0330, 0.058)]
    neck = [cylinder(0.0137, 0.024, (0, 0, 0.113), 20), ring(0.0150, 0.0032, (0, 0, 0.137), 20, 8)]
    halo = moved(ring(0.0530, 0.0024, sides=36, around=8), (0, 0, 0.040), 0.4, 0.33)
    motes = [ball(0.0032, (0.022 * math.cos(a), 0.022 * math.sin(a), z), 6) for a, z in zip(np.arange(8) * 2.4, np.linspace(0.016, 0.052, 8))]
    bubbles = [ball(r, (x, y, z), 6) for x, y, z, r in ((0.004, 0.002, 0.070, 0.0035), (-0.003, 0.003, 0.086, 0.0028), (0.002, -0.003, 0.102, 0.0022))]
    model = [
        Part(join(lathe(outline), *neck), CLEAR),
        Part(lathe(inside, 20), paint("7a3cff", rough=0.15, glow=1.3)),
        Part(join(*motes, *bubbles), paint("e6d2ff", glow=4.0)),
        Part(halo, GOLD),
        Part(cylinder(0.0118, 0.012, (0, 0, 0.150), 16, 0.0130), CORK),
    ]
    return model, stack([(0.015, 0.0), (0.0425, 0.028), (0.0405, 0.054), (0.0137, 0.090), (0.0137, 0.162)], 14), Hold((0, 0, 0.114), 0.0274), fine.floating_flask()


# ---------------------------------------------------------------- those that stay where they are


def hourglass():
    dark = paint("2f2348", rough=0.35)
    glass = [(0.024, 0.016), (0.0275, 0.030), (0.0235, 0.056), (0.0050, 0.080), (0.0235, 0.104), (0.0275, 0.130), (0.024, 0.144)]
    plates = [lathe([(0.040, z), (0.042, z + 0.004), (0.040, z + 0.013)], 28, 2) for z in (0.0, 0.146)]
    rims = [ring(0.0410, 0.0022, (0, 0, z), 28, 6) for z in (0.013, 0.147)]
    posts = [
        join(cylinder(0.0032, 0.066, (0.0345 * math.cos(a), 0.0345 * math.sin(a), 0.080), 8), ball(0.0060, (0.0345 * math.cos(a), 0.0345 * math.sin(a), 0.080), 8))
        for a in np.arange(4) * UP + math.pi / 4
    ]
    sand = [lathe([(0.0245, 0.017), (0.0235, 0.030), (0.010, 0.046), (0.001, 0.056)], 18), lathe([(0.003, 0.082), (0.0205, 0.104), (0.0240, 0.116), (0.0235, 0.119)], 18), cylinder(0.0012, 0.015, (0, 0, 0.067), 6)]
    knob = [cylinder(0.0060, 0.004, (0, 0, 0.162), 14), lathe([(0.0080, 0.165), (0.0125, 0.170), (0.0125, 0.194), (0.0080, 0.199)], 18, 1)]
    model = [
        Part(lathe(glass, 22), CLEAR),
        Part(join(*plates), dark),
        Part(join(*rims, *posts, *knob), GOLD),
        Part(join(*sand), paint("ffcf5a", rough=0.8, glow=1.1)),
    ]
    solids = [*stack([(0.042, 0.0), (0.042, 0.013)]), *stack([(0.038, 0.013), (0.038, 0.146)], 12), *stack([(0.042, 0.146), (0.042, 0.159)]), *stack([(0.0125, 0.159), (0.0125, 0.199)], 14)]
    return model, solids, Hold((0, 0, 0.183), 0.025), fine.hourglass()


def star_wand():
    """It lies along x."""
    z = 0.0098
    shaft = moved(lathe([(0.0070, 0.0), (0.0092, 0.012), (0.0092, 0.10), (0.0080, 0.20), (0.0072, 0.262)], 14, 1), (-0.158, 0, z), 0, UP)
    spiral = tube([(x, 0.0094 * math.cos(70 * x), z + 0.0094 * math.sin(70 * x)) for x in np.linspace(-0.10, 0.085, 26)], 0.0016, 5)
    corners = [(r * math.cos(a), r * math.sin(a)) for r, a in zip([0.047, 0.0205] * 5, np.arange(10) * math.pi / 5)]
    rows = [np.column_stack([np.array(corners) * k, np.full(10, h)]) for k, h in ((0.86, 0.0), (1.0, 0.006), (0.86, 0.0135), (0.30, 0.0190))]
    star = moved(_skin(np.vstack(rows), 4, 10), (0.146, 0, 0.0))
    model = [
        Part(shaft, VIOLET_DARK),
        Part(join(spiral, moved(ring(0.0098, 0.0022, sides=16, around=6), (0.100, 0, z), 0, UP), ball(0.0105, (-0.162, 0, 0.0105), 12)), GOLD),
        Part(star, paint("ffcb45", rough=0.25, glow=1.2)),
        Part(ball((0.009, 0.009, 0.005), (0.146, 0, 0.0190), 10), paint("9ff4ff", glow=4.0)),
    ]
    solids = [Box((0.131, 0.0088, 0.0088), (-0.031, 0, 0.0094)), cylinder(0.034, 0.0068, (0.146, 0, 0.0068), 10)]
    return model, solids, Hold((0.032, 0, 0.0100), 0.0178, across=UP), fine.star_wand()


def goblin_head():
    """On a round of wood, with a tuft of hair to take it by."""
    skin, dark = paint("6f9a45", rough=0.7), paint("4c6e2f", rough=0.75)
    middle = (0, 0, 0.068)
    head = bumpy((0.040, 0.038, 0.047), middle, 0.05, 5, 12, 20)
    ears, inner = [], []
    for s in (1, -1):
        ear = moved(scaled(cone(0.017, 0.072, sides=10), (0.45, 1, 1)), (-0.004, s * 0.030, 0.074), 0, 0, -s * 1.25)
        ears.append(ear)
        inner.append(moved(scaled(cone(0.011, 0.056, sides=8), (0.40, 1, 1)), (0.002, s * 0.034, 0.075), 0, 0, -s * 1.25))
    nose = tube([(0.034, 0, 0.074), (0.054, 0, 0.069), (0.066, 0, 0.056), (0.064, 0, 0.046)], [0.010, 0.0105, 0.0085, 0.0030], 10)
    brow = tube([(0.030, 0.028, 0.088), (0.040, 0.012, 0.0845), (0.042, 0, 0.082), (0.040, -0.012, 0.0845), (0.030, -0.028, 0.088)], 0.0052, 7)
    warts = [ball(0.0038, at, 6) for at in ((0.036, 0.020, 0.056), (0.030, -0.027, 0.066), (0.058, 0.007, 0.072))]
    eyes = [ball(0.0085, (0.0335, s * 0.0155, 0.0765), 10) for s in (1, -1)]
    pupils = [ball((0.002, 0.0020, 0.0052), (0.0415, s * 0.0160, 0.0765), 6) for s in (1, -1)]
    mouth = tube([(0.026, 0.024, 0.049), (0.036, 0.012, 0.0435), (0.038, 0, 0.0425), (0.036, -0.012, 0.0435), (0.026, -0.024, 0.049)], 0.0032, 6)
    tusks = [cone(0.0032, 0.013, (0.0365, s * 0.013, 0.043), 6) for s in (1, -1)]
    tuft = lathe([(0.0150, 0.108), (0.0125, 0.118), (0.0125, 0.150), (0.0080, 0.162)], 14, 2)
    hairs = [tube([(0, 0, 0.152), (0.010 * math.cos(a), 0.010 * math.sin(a), 0.172), (0.022 * math.cos(a), 0.022 * math.sin(a), 0.178)], [0.004, 0.003, 0.001], 5) for a in np.arange(7) * 0.9]
    model = [
        Part(join(head, *ears, nose, *warts), skin),
        Part(join(*inner, brow), dark),
        Part(join(*eyes), paint("ffe04a", rough=0.1, glow=1.2)),
        Part(join(*pupils, mouth), DARK),
        Part(join(*tusks), BONE),
        Part(join(tuft, *hairs), paint("b5402c", rough=0.9)),
        Part(join(ring(0.0135, 0.0030, (0, 0, 0.120), 16, 6), ring(0.0440, 0.0030, (0, 0, 0.014), 26, 6)), GOLD),
        Part(cylinder(0.044, 0.010, (0, 0, 0.010), 26, 0.042), WOOD_DARK),
        Part(cylinder(0.026, 0.010, (0, 0, 0.026), 16, 0.022), dark),
    ]
    solids = [*stack([(0.044, 0.0), (0.042, 0.020)]), cylinder(0.026, 0.010, (0, 0, 0.026), 12), ball((0.041, 0.039, 0.047), middle, 12), cylinder(0.0130, 0.027, (0, 0, 0.135), 12)]
    return model, solids, Hold((0, 0, 0.138), 0.0255), fine.goblin_head()


def poison_chalice():
    pewter, poison = paint("6d7484", rough=0.3, metal=0.6), paint("6dff4a", rough=0.1, glow=1.8)
    foot = [(0.038, 0.0), (0.037, 0.006), (0.016, 0.018), (0.0085, 0.036), (0.0130, 0.048), (0.0085, 0.060)]
    cup = [(0.010, 0.060), (0.027, 0.074), (0.0345, 0.100), (0.0350, 0.148)]
    lip = turned([(0.030, 0.136), (0.0350, 0.136), (0.0358, 0.150), (0.030, 0.150)], 26)
    snake = tube([(0.0175 * math.cos(9 * t), 0.0175 * math.sin(9 * t), 0.014 + 0.056 * t) for t in np.linspace(0, 1, 22)], [0.0042] * 20 + [0.0055, 0.0030], 7)
    skull = [ellipsoid((0.0045, 0.0110, 0.0105), (0.0345, 0, 0.116), 8, 12), block((0.0035, 0.0058, 0.0055), (0.0345, 0, 0.1030))]
    holes = [ball((0.0020, 0.0030, 0.0034), (0.0390, s * 0.0042, 0.1145), 6) for s in (1, -1)]
    drops = [ball((0.0030, 0.0042, h), (0.0350 * math.cos(a), 0.0350 * math.sin(a), 0.146 - h), 6) for a, h in ((1.3, 0.013), (2.1, 0.008), (4.0, 0.016), (4.7, 0.009))]
    model = [
        Part(join(lathe(foot), lathe(cup, 26), lip), pewter),
        Part(join(cylinder(0.0305, 0.0012, (0, 0, 0.1490), 24), *(ball(r, (x, y, 0.151), 8) for x, y, r in ((0.010, 0.006, 0.005), (-0.012, 0.004, 0.0038), (0.0, -0.013, 0.0045))), *drops), poison),
        Part(snake, paint("2f8f55", rough=0.35)),
        Part(join(*skull), BONE),
        Part(join(*holes), DARK),
    ]
    solids = stack([(0.038, 0.0), (0.037, 0.007), (0.0185, 0.020), (0.0185, 0.060), (0.0345, 0.098), (0.0352, 0.150)])
    return model, solids, Hold((0, 0, 0.126), 0.0704), fine.poison_chalice()


def love_potion():
    """A flask like a heart."""
    a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
    line = np.column_stack([16 * np.sin(a) ** 3, 13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)])[::-1]

    def heart(size, thick):
        rows = [np.column_stack([line * size * k * (1, 1), np.full(len(line), h)]) for k, h in ((0.55, -thick), (0.88, -0.72 * thick), (1.0, 0.0), (0.88, 0.72 * thick), (0.55, thick))]
        v, f = _skin(np.vstack(rows), 5, len(line))
        return np.column_stack([v[:, 2], v[:, 0], v[:, 1]]), f  # upright, and seen along x

    low = 0.0535
    neck = [cylinder(0.0128, 0.022, (0, 0, 0.106), 18), ring(0.0140, 0.0030, (0, 0, 0.128), 18, 8)]
    foot = lathe([(0.0270, 0.0), (0.0260, 0.006), (0.0120, 0.012), (0.0100, 0.022)], 20, 2)
    bow = [ball((0.004, 0.011, 0.006), (0.0140, s * 0.012, 0.092), 8) for s in (1, -1)]
    model = [
        Part(join(moved(heart(0.00245, 0.024), (0, 0, low)), *neck), paint("ffd7e6", rough=0.04, clear=0.62)),
        Part(moved(heart(0.00215, 0.020), (0, 0, low - 0.001)), paint("ff4f93", rough=0.15, glow=1.2)),
        Part(join(foot, ring(0.0142, 0.0022, (0, 0, 0.088), 18, 6), *bow), GOLD),
        Part(moved(heart(0.00072, 0.007), (0, 0, 0.143)), RED),
    ]
    solids = [*stack([(0.027, 0.0), (0.026, 0.008), (0.012, 0.022)], 14), Box((0.022, 0.030, 0.026), (0, 0, 0.060)), Box((0.018, 0.018, 0.014), (0, 0, 0.034)), cylinder(0.0128, 0.028, (0, 0, 0.112), 14)]
    return model, solids, Hold((0, 0, 0.108), 0.0256), fine.love_potion()


def small_potion():
    glass = [(0.0330, 0.0), (0.0340, 0.005), (0.0290, 0.022), (0.0135, 0.062), (0.0125, 0.070)]
    fluid = [(0.0305, 0.003), (0.0305, 0.007), (0.0255, 0.022), (0.0190, 0.038), (0.0185, 0.039)]
    neck = [cylinder(0.0125, 0.020, (0, 0, 0.088), 18), ring(0.0135, 0.0030, (0, 0, 0.109), 18, 8)]
    label = turned([(0.0272, 0.018), (0.0286, 0.0255), (0.0212, 0.0445), (0.0200, 0.0430)], 24)
    bubbles = [ball(r, at, 6) for r, at in ((0.0035, (0.006, 0.002, 0.045)), (0.0028, (-0.004, 0.004, 0.055)), (0.0022, (0.002, -0.004, 0.066)))]
    model = [
        Part(join(lathe(glass, 24), *neck), CLEAR),
        Part(join(lathe(fluid, 20), *bubbles), paint("2fe0b5", rough=0.15, glow=1.4)),
        Part(label, paint("e9dcb4", rough=0.9)),
        Part(join(cylinder(0.0108, 0.011, (0, 0, 0.119), 14, 0.0122)), CORK),
        Part(join(ring(0.0128, 0.0018, (0, 0, 0.071), 18, 6), moved(cylinder(0.0060, 0.0020, sides=12), (0.0150, 0, 0.066), 0, UP)), RED),
    ]
    return model, stack([(0.0335, 0.0), (0.0340, 0.006), (0.0130, 0.064), (0.0125, 0.130)], 14), Hold((0, 0, 0.090), 0.025), fine.small_potion()


def master_potion():
    """Three globes in a cage of brass, each with something else in it."""
    globes = [(0.047, 0.056, "ff7a2e"), (0.034, 0.128, "36b7ff"), (0.022, 0.178, "8cff5a")]
    glass, fluids = [], []
    for r, z, colour in globes:
        glass.append(ellipsoid((r, r, r), (0, 0, z), 12, 22))
        v, f = ellipsoid((r - 0.004,) * 3, (0, 0, z), 10, 18)
        v = np.array(v)
        v[:, 2] = np.minimum(v[:, 2], z + 0.35 * r)
        fluids.append(Part((v, f), paint(colour, rough=0.15, glow=1.4)))
    glass += [cylinder(0.010, 0.010, (0, 0, z), 14) for z in (0.099, 0.158)]
    rises = []
    for a in np.arange(4) * UP + math.pi / 4:
        line = [(0.054, 0.010), (0.056, 0.056), (0.043, 0.112), (0.038, 0.140), (0.027, 0.184), (0.020, 0.206)]
        rises.append(tube([(r * math.cos(a), r * math.sin(a), z) for r, z in line], 0.0034, 6))
    rings = [ring(0.0555, 0.0032, (0, 0, 0.056), 28, 6), ring(0.0395, 0.0028, (0, 0, 0.128), 24, 6), ring(0.0200, 0.0036, (0, 0, 0.206), 18, 6)]
    foot = lathe([(0.058, 0.0), (0.060, 0.005), (0.050, 0.012)], 28, 1)
    bar = tube([(-0.034, 0, 0.206), (-0.036, 0, 0.240), (-0.026, 0, 0.250), (0.026, 0, 0.250), (0.036, 0, 0.240), (0.034, 0, 0.206)], 0.0072, 10)
    cross = tube([(-0.036, 0, 0.206), (0.036, 0, 0.206)], 0.0050, 8)
    model = [Part(join(*glass), CLEAR), *fluids, Part(join(*rises, *rings, foot, cross), BRASS), Part(bar, WOOD_DARK)]
    solids = [
        *stack([(0.060, 0.0), (0.058, 0.080), (0.042, 0.118), (0.040, 0.142), (0.022, 0.196), (0.022, 0.212)]),
        Box((0.036, 0.0072, 0.0072), (0, 0, 0.250)),
        *(Box((0.0065, 0.0065, 0.020), (s * 0.034, 0, 0.226)) for s in (1, -1)),
    ]
    return model, solids, Hold((0, 0, 0.250), 0.0144, across=UP), fine.master_potion()


def glowing_jar():
    rng = np.random.default_rng(8)
    jar = [(0.0330, 0.0), (0.0365, 0.005), (0.0365, 0.074), (0.0300, 0.086), (0.0300, 0.094)]
    moss = bumpy((0.030, 0.030, 0.010), (0, 0, 0.010), 0.10, 2, 8, 14)
    stems, caps = [], []
    for a, far, high in ((0.3, 0.013, 0.050), (2.3, 0.015, 0.038), (4.2, 0.012, 0.060), (5.3, 0.019, 0.030)):
        x, y = far * math.cos(a), far * math.sin(a)
        stems.append(cylinder(0.0024, (high - 0.012) / 2, (x, y, (high + 0.012) / 2), 7))
        caps.append(ellipsoid((0.0100, 0.0100, 0.0075), (x, y, high), 6, 10))
    flies = [ball(0.0025, (*(rng.uniform(-0.019, 0.019, 2)), rng.uniform(0.030, 0.078)), 6) for _ in range(9)]
    lid = [cylinder(0.0325, 0.006, (0, 0, 0.099), 24), lathe([(0.0090, 0.104), (0.0125, 0.110), (0.0125, 0.130), (0.0080, 0.135)], 16, 1)]
    model = [
        Part(lathe(jar, 26, 2), paint("e8fff2", rough=0.04, clear=0.74)),
        Part(join(moss, *stems), paint("3f6a3c", rough=0.9)),
        Part(join(*caps), paint("5cffb0", rough=0.4, glow=2.6)),
        Part(join(*flies), paint("fff59a", glow=6.0)),
        Part(join(*lid), WOOD_DARK),
        Part(join(ring(0.0330, 0.0022, (0, 0, 0.0935), 24, 6), ring(0.0370, 0.0014, (0, 0, 0.012), 26, 5)), COPPER),
    ]
    solids = [*stack([(0.0350, 0.0), (0.0365, 0.006), (0.0365, 0.074), (0.0325, 0.090), (0.0325, 0.105)]), cylinder(0.0125, 0.0155, (0, 0, 0.1195), 14)]
    return model, solids, Hold((0, 0, 0.120), 0.025), fine.glowing_jar()


def red_mushroom():
    pot, white, red = paint("8a4f3a", rough=0.8), paint("f7eedd", rough=0.7), paint("d8262c", rough=0.25, glow=0.15)
    outline = [(0.0290, 0.0), (0.0340, 0.036), (0.0380, 0.037), (0.0380, 0.047), (0.0330, 0.047)]
    cap = [(0.0120, 0.0830), (0.0335, 0.0830), (0.0352, 0.0880), (0.0352, 0.1000), (0.0290, 0.1130), (0.0160, 0.1210), (0.0010, 0.1235)]
    gills = [moved(block((0.0100, 0.0006, 0.0030), (0.0230, 0, 0.0815)), yaw=a) for a in np.arange(18) * math.tau / 18]
    dots = []
    for a, r, z, size in ((0.2, 0.0345, 0.099, 0.0055), (1.5, 0.0310, 0.109, 0.0065), (2.6, 0.0345, 0.095, 0.0050), (3.6, 0.0300, 0.111, 0.0060), (4.7, 0.0340, 0.101, 0.0060), (5.6, 0.0260, 0.115, 0.0050), (0.9, 0.0130, 0.1205, 0.0070), (3.0, 0.0150, 0.1195, 0.0055)):
        dots.append(ellipsoid((size, size, 0.45 * size), (0, 0, 0), 5, 9))
        dots[-1] = moved(dots[-1], (r * math.cos(a), r * math.sin(a), z), a, math.atan2(r, 0.020) * 0.9)
    small = [
        join(cylinder(0.0035, 0.010, (x, y, 0.054), 8), ellipsoid((0.0095, 0.0095, 0.0075), (x, y, 0.066), 6, 10)) for x, y in ((0.024, 0.010), (-0.021, -0.016))
    ]
    model = [
        Part(lathe(outline, 24, 0), pot),
        Part(bumpy((0.031, 0.031, 0.006), (0, 0, 0.046), 0.1, 3, 6, 14), paint("4b5b2c", rough=0.95)),
        Part(join(lathe([(0.0140, 0.046), (0.0105, 0.060), (0.0110, 0.083)], 14, 2), turned([(0.0115, 0.070), (0.0190, 0.067), (0.0195, 0.069), (0.0115, 0.073)], 16), *gills, *dots), white),
        Part(join(lathe(cap, 26, 0), *small), red),
    ]
    solids = [*stack([(0.0290, 0.0), (0.0380, 0.040), (0.0380, 0.048)]), cylinder(0.0140, 0.018, (0, 0, 0.066), 12), *stack([(0.0350, 0.083), (0.0352, 0.102), (0.0140, 0.1225)])]
    return model, solids, Hold((0, 0, 0.0930), 0.0704), fine.red_mushroom()


def power_crystal():
    rock, blue, pale = paint("4a4658", rough=0.9), paint("36d4ff", rough=0.08, glow=1.6), paint("b8f3ff", rough=0.08, glow=2.6)

    def spike(radius, high, at, yaw=0.0, lean=0.0, turn=0.0):
        body = join(cylinder(radius * 0.86, high * 0.36, (0, 0, high * 0.36), 6, radius), cylinder(radius, high * 0.14, (0, 0, high * 0.86), 6, radius * 0.12))
        return moved(moved(body, yaw=turn), at, yaw, lean)

    main = join(cylinder(0.0205, 0.058, (0, 0, 0.078), 6), cylinder(0.0205, 0.013, (0, 0, 0.149), 6, 0.0030))
    around = [spike(r, h, (0.022 * math.cos(a), 0.022 * math.sin(a), 0.014), a, lean, a) for a, r, h, lean in ((0.5, 0.0100, 0.062, 0.42), (1.7, 0.0085, 0.048, 0.55), (2.9, 0.0110, 0.070, 0.40), (4.0, 0.0085, 0.044, 0.60), (5.2, 0.0100, 0.058, 0.48))]
    base = bumpy((0.043, 0.041, 0.024), (0, 0, 0.0), 0.10, 4, 10, 18)
    base = np.maximum(base[0], (-9, -9, 0)), base[1]
    model = [
        Part(base, rock),
        Part(join(main, around[1], around[3]), blue),
        Part(join(around[0], around[2], around[4]), pale),
        Part(moved(ring(0.0330, 0.0026, sides=24, around=6), (0, 0, 0.018)), BRASS),
    ]
    solids = [*stack([(0.0410, 0.0), (0.0360, 0.018), (0.0240, 0.028)]), cylinder(0.0205, 0.063, (0, 0, 0.083), 6), cylinder(0.0330, 0.022, (0, 0, 0.040), 10, 0.0400)]
    return model, solids, Hold((0, 0, 0.116), 0.0355, across=UP), fine.power_crystal()


def crown():
    velvet = paint("6a2b8a", rough=0.95)
    band = turned([(0.0480, 0.0), (0.0520, 0.0), (0.0530, 0.022), (0.0490, 0.022)], 36)
    points, pearls, gems = [], [], []
    for i, a in enumerate(np.arange(8) * math.pi / 4):
        spike = upright([(0.0170, 0.0), (0.0, 0.0300), (-0.0170, 0.0)], 0.0016)
        points.append(moved(spike, (0.0512 * math.cos(a), 0.0512 * math.sin(a), 0.0205), a + UP))
        pearls.append(ball(0.0052, (0.0512 * math.cos(a), 0.0512 * math.sin(a), 0.0530), 8))
        gems.append(moved(ellipsoid((0.0030, 0.0062, 0.0062), (0.0525, 0, 0.0110), 6, 10), yaw=a))
    arches = [tube([(0.0500 * math.cos(a), 0.0500 * math.sin(a), 0.030), (0.0450 * math.cos(a), 0.0450 * math.sin(a), 0.066), (0.0220 * math.cos(a), 0.0220 * math.sin(a), 0.084), (0, 0, 0.086)], 0.0034, 6) for a in np.arange(4) * UP + math.pi / 8]
    top = lathe([(0.0080, 0.084), (0.0118, 0.090), (0.0118, 0.112), (0.0070, 0.118)], 16, 1)
    model = [
        Part(join(band, ring(0.0510, 0.0030, (0, 0, 0.003), 36, 6), *points, *arches, top), GOLD),
        Part(ellipsoid((0.0465, 0.0465, 0.0600), (0, 0, 0.0180), 10, 24), velvet),
        Part(join(*pearls), CREAM),
        Part(join(*gems[::2]), RED),
        Part(join(*gems[1::2]), paint("2fb8ff", rough=0.08, glow=0.5)),
    ]
    model[1] = Part((np.maximum(model[1].mesh[0], (-9, -9, 0.002)), model[1].mesh[1]), velvet)
    solids = [*stack([(0.0530, 0.0), (0.0540, 0.052), (0.0430, 0.070), (0.0130, 0.086)]), cylinder(0.0118, 0.016, (0, 0, 0.102), 14)]
    return model, solids, Hold((0, 0, 0.101), 0.0236), fine.crown()


def gem_box():
    wood = paint("4a2f6e", rough=0.3)
    body = rounded_block((0.058, 0.040, 0.026), 0.004, (0, 0, 0.032))
    a = np.linspace(0, math.pi, 9)
    lid = prism_along_x(np.column_stack([0.041 * np.cos(a), 0.060 + 0.024 * np.sin(a)]), 0.059)
    straps = [prism_along_x(np.column_stack([0.0425 * np.cos(a), 0.060 + 0.0255 * np.sin(a)]), 0.005, x) for x in (-0.036, 0.036)]
    straps += [block((0.005, 0.0412, 0.026), (x, 0, 0.032)) for x in (-0.036, 0.036)]
    feet = [ball(0.0070, (x, y, 0.0060), 8) for x in (-0.048, 0.048) for y in (-0.031, 0.031)]
    gems = [moved(cylinder(0.0085, 0.004, sides=8, top_radius=0.0045), (x, -0.0405, 0.034), 0, 0, UP) for x in (-0.019, 0.0, 0.019)]
    shine = block((0.056, 0.0385, 0.0022), (0, 0, 0.0592))
    rise = [(-0.030, 0, 0.082), (-0.031, 0, 0.104), (-0.022, 0, 0.113), (0.022, 0, 0.113), (0.031, 0, 0.104), (0.030, 0, 0.082)]
    model = [
        Part(join(body, lid), wood),
        Part(join(*straps, *feet, tube(rise, 0.0070, 10)), GOLD),
        Part(gems[0], paint("ff3d5a", rough=0.05, glow=0.9)),
        Part(gems[1], paint("3dffa8", rough=0.05, glow=0.9)),
        Part(gems[2], paint("4aa8ff", rough=0.05, glow=0.9)),
        Part(shine, paint("ffe9a0", glow=4.0)),
    ]
    solids = [
        Box((0.059, 0.0415, 0.031), (0, 0, 0.031)), Box((0.059, 0.034, 0.011), (0, 0, 0.073)),
        Box((0.031, 0.0070, 0.0070), (0, 0, 0.113)), *(Box((0.0062, 0.0062, 0.014), (s * 0.029, 0, 0.096)) for s in (1, -1)),
    ]
    return model, solids, Hold((0, 0, 0.113), 0.0140, across=UP), fine.gem_box()


def prism_along_x(outline, half: float, x: float = 0.0) -> Mesh:
    """An outline in the y-z plane, counter-clockwise seen from +x, with thickness along x."""
    v, f = prism(outline, -half, half)
    return np.column_stack([v[:, 2] + x, v[:, 0], v[:, 1]]), f


def cube_of_knowledge():
    dark, lines = paint("1d2b4a", rough=0.2), paint("4ff0e0", rough=0.3, glow=3.0)
    h, z = 0.0335, 0.0352
    core = rounded_block((h, h, h), 0.004, (0, 0, z))
    corners = [ball(0.0068, (x, y, z + s), 8) for x in (-0.0305, 0.0305) for y in (-0.0305, 0.0305) for s in (-0.0287, 0.0300)]
    edges = [block((0.0285, 0.0022, 0.0022), (0, y, z + s)) for y in (-0.0325, 0.0325) for s in (-0.0325, 0.0325)]
    edges += [block((0.0022, 0.0285, 0.0022), (x, 0, z + s)) for x in (-0.0325, 0.0325) for s in (-0.0325, 0.0325)]
    edges += [block((0.0022, 0.0022, 0.0285), (x, y, z)) for x in (-0.0325, 0.0325) for y in (-0.0325, 0.0325)]
    marks = []
    for k in range(4):  # another sign on every side
        signs = [ring(0.0155, 0.0013, sides=24, around=5)]
        count = 3 + k
        signs += [moved(block((0.0085, 0.0010, 0.0010), (0.0085, 0, 0)), yaw=a) for a in np.arange(count) * math.tau / count]
        signs += [cylinder(0.0024, 0.0010, (0.0215 * math.cos(a), 0.0215 * math.sin(a), 0), 8) for a in np.arange(4) * UP + math.pi / 4]
        marks += [moved(moved(s, (h + 0.0002, 0, 0), 0, UP), (0, 0, z), k * UP) for s in signs]
    marks += [ring(r, 0.0013, (0, 0, z + h + 0.0002), 24, 5) for r in (0.0080, 0.0170, 0.0240)]
    marks += [moved(block((0.0045, 0.0010, 0.0010), (0.0205, 0, z + h + 0.0002)), yaw=a) for a in np.arange(12) * math.tau / 12]
    model = [Part(core, dark), Part(join(*corners, *edges), GOLD), Part(join(*marks), lines)]
    return model, [Box((0.0350, 0.0350, 0.0352), (0, 0, 0.0352))], Hold((0, 0, 0.044), 0.070, across=0.0), fine.cube_of_knowledge()


def bird_skull():
    z = 0.074
    foot = [cylinder(0.030, 0.007, (0, 0, 0.007), 22, 0.027), cylinder(0.018, 0.004, (0, 0, 0.018), 18, 0.012)]
    pin = cylinder(0.0032, 0.018, (0, 0, 0.040), 8)
    skull = ellipsoid((0.030, 0.0235, 0.0240), (0, 0, z), 12, 20)
    brow = [ellipsoid((0.014, 0.006, 0.005), (0.016, s * 0.0165, z + 0.0125), 6, 10) for s in (1, -1)]
    upper = tube([(0.020, 0, z + 0.001), (0.044, 0, z + 0.001), (0.068, 0, z - 0.006), (0.086, 0, z - 0.020)], [0.0135, 0.0100, 0.0062, 0.0012], 10)
    lower = tube([(0.012, 0, z - 0.017), (0.040, 0, z - 0.016), (0.062, 0, z - 0.020)], [0.0085, 0.0050, 0.0012], 8)
    eyes = [ellipsoid((0.0088, 0.0040, 0.0084), (0.0130, s * 0.0195, z + 0.0020), 8, 12) for s in (1, -1)]
    nose = [ellipsoid((0.0050, 0.0016, 0.0020), (0.0400, s * 0.0088, z + 0.0045), 6, 8) for s in (1, -1)]
    feather = [moved(ellipsoid((0.005, 0.0012, 0.026), (0, 0, 0.024), 8, 8), (-0.024, s * 0.006, z + 0.008), 0, -0.8 - 0.15 * s) for s in (1, 0, -1)]
    model = [
        Part(join(skull, *brow, upper, lower), BONE),
        Part(join(*eyes, *nose), DARK),
        Part(join(*foot), WOOD_DARK),
        Part(join(pin, ring(0.0285, 0.0022, (0, 0, 0.0135), 22, 6)), BRASS),
        Part(join(*feather), paint("2b8f95", rough=0.8)),
    ]
    solids = [cylinder(0.030, 0.007, (0, 0, 0.007), 16), cylinder(0.0120, 0.0200, (0, 0, 0.034), 10), ellipsoid((0.030, 0.0235, 0.0235), (0, 0, z), 7, 10), Box((0.0220, 0.0075, 0.0085), (0.0480, 0, z - 0.004))]
    return model, solids, Hold((-0.002, 0, z + 0.002), 0.047, across=UP), fine.bird_skull()


# ---------------------------------------------------------------- all of them


def _kinds() -> dict[str, Kind]:
    table = [
        (flying_besom, "medium", (9500, 12000), 2.2, LIVELY_WOOD),  # 3.5 kg in the original
        (biting_book, "small", (2000, 3000), 0.5, STURDY),
        (crystal_ball, "small", (5500, 7500), 1.5, STURDY),
        (floating_flask, "small", (2000, 3000), 0.65, GLASS),
        (hourglass, "medium", (5500, 7500), 1.0, NORMAL),
        (star_wand, "medium", (4500, 5000), 0.5, STURDY),
        (goblin_head, "medium", (2000, 3000), 3.0, NORMAL),
        (poison_chalice, "small", (2000, 3000), 2.0, NORMAL),
        (love_potion, "small", (2000, 3000), 1.0, THIN),
        (small_potion, "tiny", (1200, 2000), 0.5, GLASS),
        (master_potion, "medium", (3500, 4500), 3.0, NORMAL),
        (glowing_jar, "tiny", (1200, 2000), 0.5, GLASS),
        (red_mushroom, "small", (2000, 3000), 0.65, GLASS),
        (power_crystal, "small", (2000, 3000), 1.0, DELICATE),
        (crown, "tiny", (500, 650), 0.5, NORMAL),
        (gem_box, "small", (850, 1100), 1.0, NORMAL),
        (cube_of_knowledge, "medium", (9500, 12000), 3.0, NORMAL),  # 6 kg in the original
        (bird_skull, "tiny", (500, 650), 0.65, NORMAL),
    ]
    kinds = {}
    for build, size, worth, mass, tough in table:
        model, solids, hold, *looks = build()
        name = build.__name__.replace("_", " ")
        kinds[name] = Kind(name, size, worth, mass, tough, hold, merged(model), tuple(solids), looks=merged(*looks))
    return kinds


KINDS = _kinds()
