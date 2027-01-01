"""The cart, seen from the floor below the middle of its basket, with x to the front.

It rolls on four castors that turn freely. At its back is a bar to hold it by. The bar lies in a
cradle that is just wider than the robot's hand: once the hand is in there the cart turns with it.
"""

from __future__ import annotations

import math

import numpy as np

from haul.hardware import around, bent, castor, cover, finer, folded, pipe, put, screw, washer
from haul.paint import paint
from haul.shapes import Box, Mesh, Model, Part, block, cylinder, join, merged, moved, placed, rounded_block, turned
from haul.stuff import real

MASS = 8.0  # as much as in the game
LENGTH, WIDTH = 0.58, 0.44  # inside the basket
FLOOR, RIM = 0.17, 0.45  # heights of the basket's bottom and of its upper edge
WALL = 0.012
BAR = np.array([-0.45, 0.0, 0.80])  # where a hand holds the cart
CHEEK_IN, CHEEK_OUT = 0.038, 0.046  # the cradle's sides
CASTOR = 0.045
CASTORS = [np.array([x, y, CASTOR]) for x in (-0.23, 0.23) for y in (-0.17, 0.17)]
BEHIND = 0.46  # from the bar back to the middle of the robot that holds it

FRAME = real("leather_white", "35383b", rough=0.40, wide=0.14, bump=0.5)  # powder-coated steel
YELLOW = real("used_metal_yellow", "bb8c22", wide=0.35, rough=0.45)
WIRE = paint("b4b7b9", rough=0.3, metal=1.0)  # plated with zinc
ZINC = real("Metal063", "9fa2a4", rough=0.36)
RUBBER, TYRE = real("leather_white", "19191a", wide=0.1, rough=0.75, bump=0.6), real("leather_white", "5f5f5b", wide=0.1, rough=0.75, bump=0.6)
HUB, CASE = real("Plastic010", "a4a5a1"), real("Plastic012A", "1c1d1f")
GLASS, SCREEN = paint("0a0b0d", rough=0.08, coat=1.0), paint("10181c", rough=0.1, glow=0.25, coat=1.0)
SHOWN, CHARGED = paint("a9b9bd", rough=0.2, glow=0.3), paint("6fae7c", rough=0.2, glow=0.35)
STICKER, PRINT = real("Paper001", "d6d5cf", rough=0.5), paint("1b1b1d", rough=0.6)


def holds(points) -> np.ndarray:
    """Which of these places, seen from the cart, are inside its basket."""
    x, y, z = np.moveaxis(np.asarray(points, dtype=float), -1, 0)
    return (abs(x) < LENGTH / 2) & (abs(y) < WIDTH / 2) & (z > FLOOR - 0.02) & (z < RIM + 0.12)


def basket_walls() -> list[Box]:
    high, middle = (RIM - FLOOR) / 2, (RIM + FLOOR) / 2
    x, y = LENGTH / 2 + WALL / 2, WIDTH / 2 + WALL / 2
    return [
        Box((WALL / 2, WIDTH / 2 + WALL, high), (x, 0, middle)),
        Box((WALL / 2, WIDTH / 2 + WALL, high), (-x, 0, middle)),
        Box((LENGTH / 2, WALL / 2, high), (0, y, middle)),
        Box((LENGTH / 2, WALL / 2, high), (0, -y, middle)),
    ]


def cart_solids() -> list[Box | Mesh]:
    middle = (CHEEK_IN + CHEEK_OUT) / 2
    solids: list[Box | Mesh] = [
        Box((LENGTH / 2 + WALL, WIDTH / 2 + WALL, 0.012), (0, 0, FLOOR - 0.012)),
        *basket_walls(),
        moved(cylinder(0.012, CHEEK_IN, sides=12), BAR, 0, 0, math.pi / 2),
    ]
    for side in (1, -1):
        solids += [
            Box((0.115, 0.004, 0.049), (BAR[0], side * middle, BAR[2] + 0.019)),
            _flare(side),
            Box((0.010, 0.010, 0.20), (-LENGTH / 2 - 0.03, side * 0.10, 0.52)),
            Box((0.010, 0.055, 0.010), (-LENGTH / 2 - 0.045, side * 0.075, 0.745)),
        ]
    return solids


def _flare(side: int) -> Mesh:
    """Leads a hand that comes down a little beside the cradle into it. It ends below the arm's
    last joint, which is wider than the hand."""
    plate = moved(block((0.115, 0.004, 0.016)), (0, 0, 0.016), 0, 0, -side * math.radians(42))
    v, f = plate
    return v + (BAR[0], side * CHEEK_OUT, BAR[2] + 0.067), f


def cradle(bar) -> Model:
    """The bar in its rubber sleeve, between two folded plates that lead a hand to it. A narrow stripe
    shows where they open. The bottom has a window where the fingers go."""
    lean = math.radians(42)
    along, out = np.array([math.sin(lean), math.cos(lean)]), np.array([math.cos(lean), -math.sin(lean)])
    side = bent([(0, -0.0335), (0.0395, -0.0335), (0.0395, 0.0636), (0.0653, 0.0922)], (0.005, 0.007), 3)
    rolled = [side[-1] + 0.0032 * (out - out * math.cos(a) + along * math.sin(a)) for a in np.radians(np.arange(40, 281, 40))]
    path, turns = finer(side, 0.005), len(rolled)
    left = np.append(np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1)[::-1])[::-1], 0)  # from each place to the upper edge
    path, left = np.vstack([path, rolled]), np.append(left, np.zeros(turns))
    round_ = 0.016 - np.sqrt(0.016**2 - np.maximum(0.016 - left, 0) ** 2)  # the corners are cut round
    above = np.flatnonzero(path[:, 1] > -0.0285)[0]
    plates, stripes, screws = [], [], []
    for way in (1, -1):
        whole = path * (way, 1)
        plates += [
            folded(whole, -0.115 + round_, -0.075, 0.0025),
            folded(whole[above:], -0.075, 0.065, 0.0025),
            folded(whole, 0.065, 0.115 - round_, 0.0025),
        ]
        inside = np.array([0.0395, 0.0636]) - 0.0017 * out
        stripes.append(folded([(inside + d * along) * (way, 1) for d in (0.010, 0.032)], -0.1, 0.1, 0.0004))
        screws += [put(washer(0.0105), (0, way * 0.0408, 0), (0, way, 0)), put(screw(0.0078, 0.0045), (0, way * 0.0418, 0), (0, way, 0))]
        screws.append(put(screw(0.005, 0.003), (0.099, way * 0.024, -0.0322), (0, 0, 1)))
    rng, at, bars = np.random.default_rng(3), -0.082, []
    while at < -0.044:  # a sticker with a bar code, by which somebody keeps a list of such things
        wide = rng.choice((0.0005, 0.0005, 0.0010, 0.0015))
        bars.append(block((wide / 2, 0.0001, 0.0045), (at + wide / 2, 0.0413, -0.003)))
        at += wide + rng.choice((0.0005, 0.0008, 0.0012))
    ribs = [(0.0120 - deep, z + off) for z in np.arange(-0.0315, 0.032, 0.007) for off, deep in ((-0.0011, 0), (-0.0005, 0.001), (0.0005, 0.001), (0.0011, 0))]
    sleeve = moved(turned([(0.005, -0.0378), (0.0118, -0.0378), *ribs, (0.0118, 0.0378), (0.005, 0.0378)], 22), (0, 0, 0), 0, 0, math.pi / 2)
    clamps = [rounded_block((0.013, 0.010, 0.0155), 0.004, (0.115, way * 0.024, -0.0505)) for way in (1, -1)]
    label = block((0.0225, 0.0001, 0.0095), (-0.063, 0.0411, -0.0055))
    return placed([Part(join(*plates, *clamps), FRAME), Part(join(*stripes), YELLOW), Part(sleeve, RUBBER), Part(join(*screws), ZINC), Part(label, STICKER), Part(join(*bars), PRINT)], bar)


def _display() -> Model:
    """A small screen, lying on its back: x is up on it, y to its left, and z towards whoever looks at it.
    It shows how full the battery is, and some lines that are too small to read."""
    rng = np.random.default_rng(5)

    def mark(x: float, y: float, high: float, wide: float) -> Mesh:
        return block((high / 2, wide / 2, 0.0001), (x, y, 0.0094))

    def writing(x: float, left: float, right: float, high: float) -> list[Mesh]:
        found = []
        while left > right:
            wide = rng.uniform(0.0025, 0.0085)
            found.append(mark(x, left - wide / 2, high, wide))
            left -= wide + 0.0017
        return found

    marks = writing(0.0262, 0.055, 0.012, 0.0022) + writing(-0.0215, 0.030, -0.030, 0.0022)
    marks += [word for x in (0.0085, 0.0040, -0.0005, -0.0050) for word in writing(x, 0.055, 0.004, 0.0018)]
    marks += [mark(x, 0, 0.0004, 0.112) for x in (0.0215, -0.0145)]
    marks += [mark(x, -0.0330, 0.0008, 0.0430) for x in (-0.005, 0.012)] + [mark(0.0035, y, 0.0170, 0.0008) for y in (-0.0115, -0.0545)] + [mark(0.0035, -0.0559, 0.007, 0.002)]
    cells = [mark(0.0035, y, 0.0130, 0.0085) for y in (-0.0175, -0.0275, -0.0375)]
    corners = [put(screw(0.0028, 0.0012, 10), (x, y, 0.0082), (0, 0, 1)) for x in (-0.042, 0.042) for y in (-0.071, 0.071)]
    return [
        Part(rounded_block((0.047, 0.076, 0.008), 0.007), CASE),
        Part(rounded_block((0.0385, 0.0665, 0.0006), 0.004, (0, 0, 0.0084)), GLASS),
        Part(block((0.034, 0.060, 0.0001), (0.001, 0, 0.0092)), SCREEN),
        Part(join(*marks), SHOWN),
        Part(join(*cells), CHARGED),
        Part(join(*corners), ZINC),
    ]


def cart_model() -> Model:
    thin = 0.002  # half of what the wires are thick
    x, y, top = LENGTH / 2 + thin, WIDTH / 2 + thin, RIM - 0.006
    over, under = FLOOR - thin, FLOOR - 3 * thin
    wires = [pipe([(at, -y, top), (at, -y, over), (at, y, over), (at, y, top)], thin, 0.012) for at in np.linspace(0.026 - x, x - 0.026, 20)]
    wires += [pipe([(-x, at, top), (-x, at, under), (x, at, under), (x, at, top)], thin, 0.012) for at in np.linspace(0.026 - y, y - 0.026, 15)]
    x, y = x + 2 * thin, y + 2 * thin
    wires += [pipe(around(x, y, z), thin, 0.024, closed=True) for z in np.linspace(FLOOR + 0.022, RIM - 0.034, 9)]
    wires.append(pipe(around(x, y, RIM - 0.0045), 0.0045, 0.026, 12, closed=True))

    post = [(-0.20, 0.10, 0.150), (-0.32, 0.10, 0.150), (-0.32, 0.10, 0.62), (-0.335, 0.10, 0.745)]
    tubes = [pipe(around(0.283, 0.213, 0.150), 0.010, 0.045, 14, 6, closed=True)]
    tubes += [pipe([(at, -0.213, 0.150), (at, 0.213, 0.150)], 0.010, sides=14) for at in (-0.205, 0.225)]
    tubes.append(pipe([*post, *(np.array(post[::-1]) * (1, -1, 1))], 0.010, (0.045, 0.3, 0.035, 0.035, 0.3, 0.045), 14, 6))
    tray = rounded_block((0.287, 0.217, 0.001), 0.045, (0, 0, FLOOR - 0.0092), 6)
    guard = [(0.0555, 0.1405), (0.0580, 0.144), (0.0580, 0.156), (0.0555, 0.1595)]
    guards = [moved(cover(guard, -12, 102, 0.004), (0.238 * a, 0.168 * b, 0), turn * math.pi / 2) for turn, (a, b) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))]
    clamps = [rounded_block((0.012, 0.0135, 0.009), 0.003, (-0.3125, side * 0.10, z)) for side in (1, -1) for z in (0.24, 0.40)]
    holder = [block((0.002, 0.112, 0.014), (-0.3322, 0, 0.615)), rounded_block((0.010, 0.022, 0.016), 0.003, (-0.337, 0, 0.608))]
    screws = [put(screw(0.0042, 0.003), (-0.3245, side * 0.10, z), (-1, 0, 0)) for side in (1, -1) for z in (0.24, 0.40)]
    screws += [put(screw(0.0042, 0.003), (-0.3342, side * at, 0.615), (-1, 0, 0)) for side in (1, -1) for at in (0.088, 0.108)]

    model = [Part(join(*wires), WIRE), Part(join(*tubes, *clamps, *holder), FRAME), Part(tray, FRAME), Part(join(*screws), ZINC), Part(join(*guards), RUBBER)]
    for at, turn in zip(CASTORS, np.radians((7, -13, 4, -6))):
        model += placed(castor(CASTOR, 0.1400, TYRE, HUB, ZINC), (at[0], at[1], 0), turn)
    model += placed(_display(), (-0.352, 0, 0.615), 0, math.radians(-65))
    return merged(model, cradle(BAR))
