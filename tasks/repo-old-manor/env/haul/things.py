"""The valuables: what they look like, what of them is solid, where a hand can hold them.

Kinds, values, masses and sizes are those that the mansion of R.E.P.O. holds. Toughness is the
game's where it is known (see RULES.md) and else goes by the material. The models
are our own. Every thing stands on z = 0.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from haul.paint import Paint, paint
from haul.rules import DELICATE, GLASS, NORMAL, STURDY, THIN, Toughness
from haul.shapes import (
    Box,
    Mesh,
    Model,
    Part,
    block,
    bounds,
    cylinder,
    ellipsoid,
    join,
    merged,
    moved,
    ring,
    rounded_block,
    tube,
    turned,
)
from haul.stuff import real

GOLD = real("Metal048C", "ecc878", rough=0.26)
BRASS = real("Metal007", "c09350", rough=0.30)
COPPER = real("Metal035", "b4713f", rough=0.28)
SILVER = real("Metal049A", "d9d7d2", rough=0.16)
DARK = real("Plastic012A", "242426", rough=0.42)
WOOD, WOOD_DARK = real("wood_table_worn", "6e4628", rough=0.5, wide=0.45), real("dark_wood", "452a1b", rough=0.45, wide=0.7)
RED, CREAM, PAPER = real("Plastic018A", "8c2b26", rough=0.38), real("Paper001", "e4dac4", rough=0.8), real("Paper005", "d8c598", rough=0.9)
SKIN, HAIR = real("Plastic010", "e2bb9c", rough=0.4), real("Fabric028", "5a3a26", rough=0.9)
URANIUM = paint("b4d84a", rough=0.05, clear=0.62)
EMERALD = paint("1c9a5e", rough=0.03, clear=0.55)


@dataclass(frozen=True)
class Hold:
    """Where two fingers that point down can hold a thing."""

    at: tuple[float, float, float]
    width: float
    across: float | None = None  # direction in which the fingers close; None if all are the same


@dataclass(frozen=True)
class Kind:
    name: str
    size: str
    worth: tuple[int, int]  # dollars
    mass: float  # kg
    tough: Toughness
    hold: Hold
    model: Model
    solids: tuple[Box | Mesh, ...]
    surface: str = "plain"  # what it slides on
    # Only big things have these, which nobody can lift. They stand on wheels and look along x.
    castors: tuple = ()  # wheels that roll and swivel freely: the radius and the middle of each
    bar: tuple[float, float, float] | None = None  # where a hand holds it to push it, as it does the cart
    looks: Model = ()  # what cameras see of it, where that is something finer than `model`, which all sums go by

    @property
    def seen(self) -> Model:
        return self.looks or self.model

    @property
    def height(self) -> float:
        return float(bounds(self.model)[1][2])

    @property
    def radius(self) -> float:
        """Around its own upright axis."""
        points = np.concatenate([part.mesh[0] for part in self.model])
        return float(np.max(np.linalg.norm(points[:, :2], axis=1)))

    @property
    def reach(self) -> float:
        """The farthest that it extends from its middle."""
        low, high = bounds(self.model)
        return float(np.linalg.norm(high - low) / 2)


# ---------------------------------------------------------------- building with a lathe


def smooth(points: Sequence[tuple[float, float]], steps: int = 5) -> np.ndarray:
    """A curved line through (radius, height) points."""
    p = np.asarray(points, dtype=float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(
                (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3)
                / 2
            )
    return np.maximum(np.array([*out, p[-2]]), (0.0, 0.0))


def full(points, curved=True, sides=40) -> Mesh:
    """Turned and filled."""
    line = smooth(points) if curved else np.asarray(points, dtype=float)
    return turned([(0, line[0][1]), *map(tuple, line), (0, line[-1][1])], sides)


def hollow(points, wall=0.004, curved=True, sides=40) -> Mesh:
    """Turned, open at the top."""
    line = smooth(points) if curved else np.asarray(points, dtype=float)
    floor = line[0][1] + wall
    inside = [(max(r - wall, 0.002), max(z, floor)) for r, z in line[::-1] if r - wall > 0.002]
    return turned([(0, line[0][1]), *map(tuple, line), *inside, (0, inside[-1][1])], sides)


def stack(points, sides=16) -> list[Mesh]:
    """The solid shape of something turned: one piece for each part of its outline."""
    return [
        cylinder(low[0], (high[1] - low[1]) / 2, (0, 0, (low[1] + high[1]) / 2), sides, high[0])
        for low, high in zip(points, points[1:])
        if high[1] - low[1] > 1e-4
    ]


def ball(radius, center=(0, 0, 0), sides=12) -> Mesh:
    radii = np.broadcast_to(radius, 3)
    return ellipsoid(radii, center, rings=7, sides=sides)


# ---------------------------------------------------------------- tiny


def goblet():
    foot = [(0.031, 0.0), (0.030, 0.005), (0.008, 0.016), (0.0055, 0.035), (0.008, 0.055)]
    cup = [(0.008, 0.055), (0.024, 0.070), (0.031, 0.092), (0.032, 0.132)]
    gems = [
        ball(0.0045, (0.0315 * math.cos(a), 0.0315 * math.sin(a), 0.105), 8)
        for a in np.arange(6) * math.pi / 3
    ]
    model = [
        Part(join(full(foot), hollow(cup, 0.003), ring(0.032, 0.0022, (0, 0, 0.131))), GOLD),
        Part(join(*gems), RED),
    ]
    outline = [(0.031, 0.0), (0.030, 0.006), (0.008, 0.016), (0.008, 0.055), (0.031, 0.090), (0.033, 0.133)]
    return model, stack(outline), Hold((0, 0, 0.112), 0.066), small_goods.goblet()


def bracelet():
    band = turned([(0.031, 0.0), (0.037, 0.0), (0.037, 0.014), (0.031, 0.014)], 40)
    beads = [
        ball((0.004, 0.006, 0.005), (0.037, 0, 0.007), 8) for _ in range(1)
    ]
    stones = [moved(beads[0], (0, 0, 0), a) for a in np.arange(10) * math.tau / 10]
    model = [Part(band, GOLD), Part(join(*stones), EMERALD)]
    count = 14
    solids = [
        Box(
            (0.0033, 0.0345 * math.tan(math.pi / count) + 0.0005, 0.007),
            (0.0343 * math.cos(a), 0.0343 * math.sin(a), 0.007),
            a,
        )
        for a in np.arange(count) * math.tau / count
    ]
    return model, solids, Hold((0.0343, 0, 0.0115), 0.008, across=0.0), small_goods.bracelet()


def pocket_watch():
    case = [(0.024, 0.0), (0.028, 0.004), (0.028, 0.012), (0.025, 0.016)]
    marks = [
        moved(block((0.0025, 0.0006, 0.0004), (0.019, 0, 0.0168)), yaw=a)
        for a in np.arange(12) * math.tau / 12
    ]
    hands = [moved(block((0.0065, 0.0008, 0.0004), (0.006, 0, 0.0172)), yaw=a) for a in (0.9, 2.6)]
    crown = moved(cylinder(0.004, 0.005, sides=12), (0.033, 0, 0.008), 0, math.pi / 2)
    loop = moved(ring(0.007, 0.0014, sides=18, around=8), (0.043, 0, 0.008))
    model = [
        Part(join(full(case), crown, loop), GOLD),
        Part(cylinder(0.0235, 0.0003, (0, 0, 0.0164)), CREAM),
        Part(join(*marks, *hands), DARK),
    ]
    return model, stack(case), Hold((0, 0, 0.0115), 0.056, across=math.pi / 2), small_goods.pocket_watch()


def ocarina():
    clay, dark = paint("4f86a8", rough=0.18), paint("1d3444")
    body = ball((0.052, 0.028, 0.023), (0, 0, 0.022), 24)
    mouth = moved(rounded_block((0.018, 0.010, 0.007), 0.005), (0.018, 0.030, 0.026), 0.5)
    holes = [ball((0.0042, 0.0042, 0.0016), (x, y, z), 10) for x, y, z in
             ((-0.030, 0.004, 0.0405), (-0.016, -0.008, 0.0430), (0.0, 0.005, 0.0447), (0.016, -0.006, 0.0430))]
    model = [Part(join(body, mouth), clay), Part(join(*holes), dark)]
    v, f = ellipsoid((0.052, 0.028, 0.023), (0, 0, 0.022), rings=6, sides=14)
    v = v.copy()
    v[:, 2] = np.maximum(v[:, 2], 0.003) - 0.003  # flat below, so that it does not roll
    low = [Part(moved(p.mesh, (0, 0, -0.002)), p.colour) for p in model]
    return low, [(v, f)], Hold((-0.006, 0, 0.019), 0.056, across=math.pi / 2), small_goods.ocarina()


def mug():
    body = [(0.028, 0.0), (0.032, 0.006), (0.032, 0.080)]
    ear = tube(
        [(0.031, 0, 0.066), (0.050, 0, 0.066), (0.057, 0, 0.050), (0.054, 0, 0.030), (0.032, 0, 0.018)],
        0.0042,
    )
    model = [Part(join(hollow(body, 0.004), ear), URANIUM)]
    return model, [*stack(body), Box((0.012, 0.004, 0.026), (0.044, 0, 0.042))], Hold((0, 0, 0.060), 0.064, math.pi / 2), small_goods.mug()


# ---------------------------------------------------------------- small


def doll():
    dress, lace = paint("d9688a", rough=0.8), paint("f7ecec", rough=0.8)
    skirt = [(0.055, 0.0), (0.054, 0.010), (0.034, 0.070), (0.022, 0.105), (0.024, 0.130), (0.012, 0.146)]
    arms = [tube([(0, s * 0.020, 0.128), (0.012, s * 0.042, 0.100), (0.030, s * 0.044, 0.082)], 0.0075) for s in (1, -1)]
    head = ball((0.032, 0.032, 0.034), (0, 0, 0.176), 20)
    hair = ball((0.034, 0.0345, 0.034), (-0.006, 0, 0.182), 20)
    buns = [ball(0.013, (-0.008, s * 0.034, 0.200), 12) for s in (1, -1)]
    eyes = [ball(0.0038, (0.0305, s * 0.011, 0.180), 8) for s in (1, -1)]
    model = [
        Part(full(skirt), dress),
        Part(join(ring(0.0535, 0.004, (0, 0, 0.008)), ring(0.014, 0.005, (0, 0, 0.143))), lace),
        Part(join(head, *arms), SKIN),
        Part(join(hair, *buns), HAIR),
        Part(join(*eyes), DARK),
    ]
    solids = [*stack([(0.055, 0.0), (0.022, 0.105), (0.024, 0.146)]), ball((0.034, 0.033, 0.034), (0, 0, 0.178))]
    return model, solids, Hold((-0.002, 0, 0.176), 0.066, across=0.0), small_goods.doll()


def money():
    green, edge = paint("8fb98a", rough=0.85), paint("dfe7d2", rough=0.9)
    layers = [
        block((0.074 - 0.001 * (i % 3), 0.032 - 0.0006 * (i % 2), 0.0036), (0, 0, 0.004 + 0.0077 * i))
        for i in range(8)
    ]
    band = block((0.016, 0.0328, 0.0315), (0, 0, 0.0312))
    seal = cylinder(0.011, 0.0006, (0, 0, 0.0631), 24)
    model = [Part(join(*layers[::2]), green), Part(join(*layers[1::2]), edge), Part(band, PAPER), Part(seal, RED)]
    return model, [Box((0.074, 0.0325, 0.031), (0, 0, 0.031))], Hold((0, 0, 0.044), 0.065, math.pi / 2), small_goods.money()


def frog():
    body = ball((0.045, 0.031, 0.026), (0, 0, 0.030), 22)
    head = ball((0.026, 0.028, 0.020), (0.030, 0, 0.044), 20)
    thighs = [ball((0.026, 0.012, 0.017), (-0.022, s * 0.028, 0.018), 14) for s in (1, -1)]
    feet = [ball((0.019, 0.008, 0.005), (x, s * 0.030, 0.005), 12) for s in (1, -1) for x in (-0.008, 0.036)]
    legs = [tube([(0.026, s * 0.022, 0.030), (0.036, s * 0.028, 0.006)], 0.006) for s in (1, -1)]
    eyes = [ball(0.0085, (0.036, s * 0.017, 0.061), 12) for s in (1, -1)]
    pupils = [ball(0.0045, (0.0425, s * 0.0185, 0.0625), 8) for s in (1, -1)]
    model = [Part(join(body, head, *thighs, *feet, *legs, *eyes), GOLD), Part(join(*pupils), RED)]
    solids = [Box((0.045, 0.032, 0.020), (0, 0, 0.020)), ball((0.043, 0.031, 0.026), (0.004, 0, 0.038), 14)]
    return model, solids, Hold((-0.002, 0, 0.026), 0.064, across=math.pi / 2), small_goods.frog()


def small_vase():
    # The collar is straight: on a lip that flares it would dangle from one point of each finger.
    outline = [(0.030, 0.0), (0.050, 0.030), (0.056, 0.062), (0.044, 0.098), (0.021, 0.128), (0.019, 0.142), (0.0275, 0.154), (0.0275, 0.172)]
    china, blue = paint("eef2f5", rough=0.12), paint("2f5fae", rough=0.15)
    bands = [ring(r, 0.0022, (0, 0, z)) for r, z in ((0.0545, 0.045), (0.0530, 0.080), (0.0275, 0.171))]
    dots = [ball((0.0025, 0.007, 0.010), (0.0555, 0, 0.062), 10) for _ in range(1)]
    petals = [moved(dots[0], yaw=a) for a in np.arange(9) * math.tau / 9]
    model = [Part(hollow(outline), china), Part(join(*bands, *petals), blue)]
    return model, stack(outline), Hold((0, 0, 0.160), 0.055), small_goods.small_vase()


def plate():
    disc = [(0.045, 0.0), (0.055, 0.003), (0.082, 0.009), (0.083, 0.012), (0.055, 0.0075), (0.0, 0.007)]
    face = turned([(0.0, 0.0), *disc], 44)
    lines = [ring(r, 0.0013, (0, 0, h), 40, 6) for r, h in ((0.040, 0.0075), (0.066, 0.0095))]
    lean = math.radians(-82)

    def stand_up(mesh):
        return moved(mesh, (-0.004, 0, 0.094), 0, -lean)

    feet = [block((0.040, 0.007, 0.006), (0, s * 0.040, 0.006)) for s in (1, -1)]
    posts = [moved(block((0.005, 0.007, 0.034)), (-0.019, s * 0.040, 0.044), 0, math.radians(-6)) for s in (1, -1)]
    stops = [block((0.005, 0.007, 0.009), (0.022, s * 0.040, 0.019)) for s in (1, -1)]
    bar = block((0.005, 0.047, 0.005), (-0.034, 0, 0.012))
    model = [
        Part(stand_up(face), URANIUM),
        Part(join(*(stand_up(line) for line in lines)), GOLD),
        Part(join(*feet, *posts, *stops, bar), WOOD),
    ]
    solids = [
        stand_up(cylinder(0.083, 0.006, (0, 0, 0.006), 20)),
        Box((0.040, 0.047, 0.006), (0, 0, 0.006)),
        Box((0.006, 0.047, 0.033), (-0.021, 0, 0.045)),
    ]
    top = stand_up((np.array([[-0.077, 0, 0.006]]), np.zeros((0, 3))))[0][0]
    return model, solids, Hold((float(top[0]), 0, float(top[2])), 0.013, across=0.0), small_goods.plate()


def toy_monkey():
    fur, vest = paint("6d4326", rough=0.9), paint("c8373b", rough=0.7)
    body = [(0.040, 0.0), (0.043, 0.020), (0.036, 0.075), (0.020, 0.105)]
    head = ball((0.032, 0.034, 0.031), (0, 0, 0.133), 20)
    ears = [ball((0.006, 0.012, 0.013), (-0.004, s * 0.037, 0.138), 12) for s in (1, -1)]
    face = ball((0.014, 0.022, 0.016), (0.0225, 0, 0.126), 16)
    eyes = [ball(0.0045, (0.030, s * 0.010, 0.142), 8) for s in (1, -1)]
    arms = [tube([(0.004, s * 0.032, 0.088), (0.030, s * 0.046, 0.074), (0.050, s * 0.030, 0.076)], 0.008) for s in (1, -1)]
    cymbals = [moved(cylinder(0.024, 0.002, sides=26, top_radius=0.012), (0.054, s * 0.016, 0.076), 0, 0, s * math.pi / 2) for s in (1, -1)]
    hat = cylinder(0.017, 0.010, (-0.002, 0, 0.170), 20, 0.014)
    model = [
        Part(join(full(body), head, *ears, *arms), fur),
        Part(join(cylinder(0.0425, 0.022, (0, 0, 0.052), 30, 0.0385), hat), vest),
        Part(face, SKIN),
        Part(join(*eyes), DARK),
        Part(join(*cymbals), BRASS),
    ]
    solids = [*stack([(0.042, 0.0), (0.043, 0.025), (0.022, 0.105)]), ball((0.033, 0.034, 0.032), (0.001, 0, 0.133)), Box((0.017, 0.028, 0.022), (0.054, 0, 0.076))]
    return model, solids, Hold((0.002, 0, 0.133), 0.066, across=0.0), small_goods.toy_monkey()


def globe():
    sea, land = paint("3f7fa6", rough=0.35), paint("b9a05c", rough=0.5)
    foot = [(0.050, 0.0), (0.050, 0.008), (0.020, 0.016), (0.009, 0.030), (0.009, 0.044)]
    middle = (0, 0, 0.112)
    rng = np.random.default_rng(4)
    patches = []
    for _ in range(11):
        yaw, up = rng.uniform(0, math.tau), rng.uniform(-0.9, 1.0)
        patch = ball((0.0035, rng.uniform(0.014, 0.028), rng.uniform(0.010, 0.022)), (0.0585, 0, 0), 12)
        patches.append(moved(patch, middle, yaw, -up))
    frame = moved(ring(0.069, 0.0032, sides=44, around=8), middle, 0, 0, math.pi / 2)
    knob = full([(0.004, 0.178), (0.0085, 0.184), (0.0085, 0.212), (0.005, 0.217)], curved=False, sides=20)
    model = [Part(ball(0.0605, middle, 30), sea), Part(join(*patches), land), Part(join(full(foot), frame, knob), BRASS)]
    solids = [*stack([(0.050, 0.0), (0.050, 0.008), (0.009, 0.030), (0.009, 0.046)]), ball((0.071, 0.064, 0.071), middle, 14), cylinder(0.0085, 0.020, (0, 0, 0.196), 14)]
    return model, solids, Hold((0, 0, 0.204), 0.017), small_goods.globe()


def music_box():
    box, inlay = paint("7c2f4a", rough=0.25), paint("e9c7a0", rough=0.35)
    body = rounded_block((0.060, 0.0325, 0.028), 0.006, (0, 0, 0.034))
    lid = rounded_block((0.062, 0.0335, 0.008), 0.006, (0, 0, 0.069))
    feet = [ball(0.0065, (x, y, 0.005), 10) for x in (-0.05, 0.05) for y in (-0.024, 0.024)]
    trims = [block((0.0615, 0.0332, 0.0014), (0, 0, z)) for z in (0.012, 0.0605)]
    lock = rounded_block((0.007, 0.002, 0.008), 0.002, (0, -0.0335, 0.058))
    crank = join(
        tube([(0.060, 0, 0.036), (0.074, 0, 0.036)], 0.0025),
        tube([(0.074, 0, 0.036), (0.074, 0, 0.054)], 0.0022),
        ball(0.0050, (0.078, 0, 0.054), 10),
    )
    star = [moved(block((0.013, 0.0024, 0.0008), (0, 0, 0.0774)), yaw=a) for a in np.arange(4) * math.pi / 4]
    model = [Part(join(body, lid), box), Part(join(*feet, *trims, lock, crank), GOLD), Part(join(*star), inlay)]
    return model, [Box((0.061, 0.0333, 0.0385), (0, 0, 0.0385))], Hold((0, 0, 0.052), 0.067, across=math.pi / 2), small_goods.music_box()


# ---------------------------------------------------------------- medium


def kettle():
    belly = [(0.052, 0.0), (0.070, 0.018), (0.074, 0.050), (0.056, 0.088), (0.034, 0.102)]
    lid = [(0.034, 0.102), (0.026, 0.112), (0.006, 0.118), (0.008, 0.126), (0.004, 0.131)]
    spout = tube([(0.060, 0, 0.040), (0.092, 0, 0.056), (0.106, 0, 0.088), (0.120, 0, 0.100)], [0.016, 0.012, 0.009, 0.008])
    arch = [(-0.052, 0, 0.088), (-0.060, 0, 0.130), (-0.044, 0, 0.166), (0, 0, 0.180), (0.044, 0, 0.166), (0.060, 0, 0.130), (0.052, 0, 0.088)]
    grip = tube([(-0.030, 0, 0.1755), (0, 0, 0.180), (0.030, 0, 0.1755)], 0.0085, 14)
    model = [Part(join(full(belly), full(lid), spout), COPPER), Part(tube(arch, 0.005), DARK), Part(grip, WOOD_DARK)]
    solids = [
        *stack([(0.052, 0.0), (0.072, 0.020), (0.074, 0.050), (0.034, 0.102), (0.008, 0.130)]),
        Box((0.030, 0.012, 0.026), (0.092, 0, 0.074)),
        Box((0.030, 0.0085, 0.0085), (0, 0, 0.179)),
        Box((0.008, 0.006, 0.042), (0.052, 0, 0.128)),
        Box((0.008, 0.006, 0.042), (-0.052, 0, 0.128)),
        Box((0.012, 0.006, 0.006), (0.040, 0, 0.170)),
        Box((0.012, 0.006, 0.006), (-0.040, 0, 0.170)),
    ]
    return model, solids, Hold((0, 0, 0.179), 0.017, across=math.pi / 2), medium_goods.kettle()


def magnifier():
    glass = paint("bfe3ea", rough=0.05)
    rim = moved(ring(0.050, 0.0075, sides=40), (0, 0, 0.0085))
    lens = ball((0.045, 0.045, 0.0060), (0, 0, 0.0085), 28)
    bar = moved(full([(0.009, 0.0), (0.0125, 0.010), (0.0105, 0.060), (0.0125, 0.098), (0.008, 0.106)]), (0.062, 0, 0.0115), 0, math.pi / 2)
    collar = moved(cylinder(0.0085, 0.008, sides=16), (0.061, 0, 0.0100), 0, math.pi / 2)
    model = [Part(lens, glass), Part(join(rim, collar), BRASS), Part(bar, WOOD_DARK)]
    solids = [cylinder(0.057, 0.0085, (0, 0, 0.0085), 20), Box((0.055, 0.0115, 0.0110), (0.111, 0, 0.0112))]
    return model, solids, Hold((0.078, 0, 0.0125), 0.023, across=math.pi / 2), medium_goods.magnifier()


def map_roll():
    high = 0.031 * math.cos(math.pi / 6)  # it lies on one of its six sides

    def along(radius, low, top):
        six = moved(cylinder(radius, (top - low) / 2, sides=6), yaw=math.pi / 6)
        return moved(moved(six, lean=math.pi / 2), ((low + top) / 2, 0, high))

    paper = along(0.031, -0.130, 0.130)
    ribbon = [along(0.0325, x - 0.007, x + 0.007) for x in (-0.055, 0.055)]
    end = full([(0.012, 0.0), (0.014, 0.010), (0.009, 0.020), (0.013, 0.030), (0.004, 0.040)])
    ends = [moved(end, (s * 0.128, 0, high), 0, s * math.pi / 2) for s in (1, -1)]
    model = [Part(paper, PAPER), Part(join(*ribbon), RED), Part(join(*ends), WOOD_DARK)]
    return model, [along(0.031, -0.132, 0.132)], Hold((0, 0, high + 0.001), 0.062, across=math.pi / 2), medium_goods.map_roll()


def bottle():
    glass, label = paint("2f5a35", rough=0.08), paint("ead9ae", rough=0.8)
    outline = [(0.036, 0.0), (0.037, 0.010), (0.037, 0.150), (0.030, 0.180), (0.0150, 0.205), (0.0140, 0.270)]
    model = [
        Part(join(full(outline[:3], curved=False), full(outline[2:])), glass),
        Part(turned([(0.0372, 0.050), (0.0378, 0.050), (0.0378, 0.125), (0.0372, 0.125)], 40), label),
        Part(join(cylinder(0.0155, 0.018, (0, 0, 0.262), 24), moved(cylinder(0.013, 0.0008), (0.0380, 0, 0.088), 0, math.pi / 2)), RED),
    ]
    return model, stack([(0.036, 0.0), (0.037, 0.010), (0.037, 0.150), (0.0155, 0.205), (0.0155, 0.280)]), Hold((0, 0, 0.246), 0.031), medium_goods.bottle()


def trophy():
    marble = paint("35322f", rough=0.2)
    foot = [(0.022, 0.050), (0.018, 0.058), (0.008, 0.074), (0.012, 0.086), (0.008, 0.098)]
    cup = [(0.008, 0.098), (0.034, 0.120), (0.046, 0.155), (0.048, 0.195)]
    lid = [(0.050, 0.195), (0.046, 0.202), (0.026, 0.220), (0.008, 0.230)]
    knob = [(0.007, 0.228), (0.0115, 0.236), (0.0115, 0.262), (0.006, 0.268)]
    ears = [
        tube([(0, s * 0.045, 0.184), (0, s * 0.070, 0.186), (0, s * 0.078, 0.164), (0, s * 0.062, 0.138), (0, s * 0.036, 0.128)], 0.0048)
        for s in (1, -1)
    ]
    plaque = block((0.001, 0.022, 0.010), (0.0395, 0, 0.026))
    model = [
        Part(join(rounded_block((0.039, 0.039, 0.018), 0.004, (0, 0, 0.018)), rounded_block((0.030, 0.030, 0.008), 0.004, (0, 0, 0.043))), marble),
        Part(join(full(foot), full(cup), full(lid), full(knob, curved=False), *ears, plaque), GOLD),
    ]
    solids = [
        Box((0.039, 0.039, 0.018), (0, 0, 0.018)),
        Box((0.030, 0.030, 0.008), (0, 0, 0.043)),
        *stack([(0.022, 0.050), (0.010, 0.074), (0.010, 0.098), (0.046, 0.150), (0.050, 0.196), (0.010, 0.230)]),
        cylinder(0.0115, 0.020, (0, 0, 0.248), 14),
        Box((0.005, 0.017, 0.028), (0, 0.062, 0.160)),
        Box((0.005, 0.017, 0.028), (0, -0.062, 0.160)),
    ]
    return model, solids, Hold((0, 0, 0.251), 0.023, across=0.0), medium_goods.trophy()


def vase():
    outline = [(0.045, 0.0), (0.070, 0.045), (0.078, 0.095), (0.062, 0.150), (0.030, 0.190), (0.023, 0.210), (0.0295, 0.228), (0.0295, 0.250)]
    china, gold = paint("a23b3a", rough=0.12), GOLD
    bands = [ring(r, 0.0028, (0, 0, z)) for r, z in ((0.0755, 0.070), (0.0745, 0.120), (0.0295, 0.249), (0.0445, 0.004))]
    leaf = ball((0.0030, 0.010, 0.016), (0.0775, 0, 0.095), 12)
    model = [Part(hollow(outline), china), Part(join(*bands, *(moved(leaf, yaw=a) for a in np.arange(8) * math.tau / 8)), gold)]
    return model, stack(outline), Hold((0, 0, 0.236), 0.059), medium_goods.vase()


def ship_in_bottle():
    glass = paint("bfe6ea", rough=0.03, clear=0.78)
    sea, sail = paint("2e6f9c", rough=0.3), paint("fbf5e6", rough=0.8)
    lying = [(0.028, -0.095), (0.034, -0.088), (0.034, 0.045), (0.026, 0.066), (0.012, 0.082), (0.0115, 0.110)]
    high = 0.052

    def lay(mesh):
        return moved(mesh, (0, 0, high), 0, math.pi / 2)

    shell = np.asarray(smooth([(r, z + 0.2) for r, z in lying])) - (0, 0.2)
    inside = [(max(r - 0.0022, 0.004), z) for r, z in shell[::-1]]
    skin = turned([*map(tuple, shell), *inside], 40)
    water = moved(prism_boat(0.074, 0.026, 0.008), (-0.024, 0, high - 0.021))
    hull = moved(prism_boat(0.040, 0.0085, 0.010), (-0.022, 0, high - 0.010))
    masts = [tube([(x, 0, high - 0.004), (x, 0, high + h)], 0.0011, 8) for x, h in ((-0.042, 0.016), (-0.022, 0.022), (-0.002, 0.016))]
    sails = [
        moved(ball((0.0028, w, h)), (x + 0.003, 0, high + z))
        for x, w, h, z in ((-0.042, 0.011, 0.007, 0.006), (-0.022, 0.014, 0.0085, 0.008), (-0.002, 0.011, 0.007, 0.006))
    ]
    cork = lay(cylinder(0.0118, 0.010, (0, 0, 0.115), 20))
    rests = [
        join(block((0.006, 0.030, 0.006), (x, 0, 0.006)), block((0.006, 0.008, 0.012), (x, 0.028, 0.020)), block((0.006, 0.008, 0.012), (x, -0.028, 0.020)))
        for x in (-0.062, 0.028)
    ]
    beam = block((0.055, 0.006, 0.004), (-0.017, 0, 0.005))
    model = [
        Part(water, sea),
        Part(hull, WOOD),
        Part(join(*sails), sail),
        Part(join(*masts, *rests, beam), WOOD_DARK),
        Part(cork, WOOD),
        Part(lay(skin), glass),
    ]
    solids = [
        moved(cylinder(0.034, 0.068, (0, 0, -0.022), 18), (0, 0, high), 0, math.pi / 2),
        moved(cylinder(0.012, 0.035, (0, 0, 0.085), 12), (0, 0, high), 0, math.pi / 2),
        Box((0.052, 0.034, 0.014), (-0.017, 0, 0.014)),
    ]
    return model, solids, Hold((-0.012, 0, 0.056), 0.068, across=math.pi / 2), medium_goods.ship_in_bottle()


def prism_boat(length, width, height) -> Mesh:
    """A boat's outline with straight sides."""
    x, y = length, width
    outline = [(-x * 0.9, -y * 0.8), (x * 0.4, -y), (x, 0), (x * 0.4, y), (-x * 0.9, y * 0.8)]
    p = np.asarray(outline)
    low = np.column_stack([p * (0.85, 0.7), np.zeros(len(p))])
    top = np.column_stack([p, np.full(len(p), height)])
    from haul.shapes import _skin

    return _skin(np.vstack([low, top]), 2, len(p))


def clown():
    suit, spots, white = paint("3f6fc4", rough=0.75), paint("f2c23c", rough=0.7), paint("f8f1ea", rough=0.6)
    body = [(0.052, 0.0), (0.058, 0.025), (0.050, 0.080), (0.032, 0.130), (0.016, 0.150)]
    ruff = [moved(ball((0.020, 0.010, 0.006), (0.030, 0, 0.152), 10), yaw=a) for a in np.arange(10) * math.tau / 10]
    head = ball((0.034, 0.034, 0.036), (0, 0, 0.188), 22)
    curls = [ball(0.0145, (-0.006, s * y, z), 12) for s in (1, -1) for y, z in ((0.036, 0.192), (0.033, 0.208), (0.037, 0.176))]
    nose = ball(0.0085, (0.036, 0, 0.187), 14)
    mouth = ball((0.004, 0.013, 0.004), (0.0315, 0, 0.172), 12)
    eyes = [ball(0.0042, (0.0325, s * 0.012, 0.199), 8) for s in (1, -1)]
    buttons = [ball(0.0075, (x, 0, z), 10) for x, z in ((0.050, 0.078), (0.043, 0.104))]
    arms = [tube([(0, s * 0.028, 0.128), (0.010, s * 0.062, 0.098), (0.030, s * 0.066, 0.072)], 0.010) for s in (1, -1)]
    gloves = [ball(0.0125, (0.033, s * 0.066, 0.068), 12) for s in (1, -1)]
    shoes = [ball((0.032, 0.015, 0.012), (0.046, s * 0.026, 0.012), 14) for s in (1, -1)]
    model = [
        Part(join(full(body), *arms), suit),
        Part(join(*ruff, *buttons), spots),
        Part(join(head, *gloves), white),
        Part(join(*curls, nose, mouth, *shoes), RED),
        Part(join(*eyes), DARK),
    ]
    solids = [*stack([(0.054, 0.0), (0.058, 0.025), (0.034, 0.130), (0.030, 0.152)]), ball((0.036, 0.036, 0.037), (0, 0, 0.189)), Box((0.018, 0.076, 0.030), (0.018, 0, 0.092))]
    return model, solids, Hold((0.0, 0, 0.190), 0.070, across=0.0), medium_goods.clown()


def _handle(length: float, foot: float, top: float) -> tuple[Mesh, list[Box]]:
    """A bar to carry something by, along x."""
    rise = [(-length, 0, foot), (-length, 0, top - 0.006), (-length + 0.010, 0, top), (length - 0.010, 0, top), (length, 0, top - 0.006), (length, 0, foot)]
    solids = [Box((length, 0.008, 0.008), (0, 0, top)), *(Box((0.007, 0.007, (top - foot) / 2), (s * length, 0, (top + foot) / 2)) for s in (1, -1))]
    return tube(rise, 0.0078, 12), solids


def old_camera():
    leather = paint("3a2c26", rough=0.7)
    body = rounded_block((0.062, 0.048, 0.060), 0.006, (0, 0, 0.064))
    edges = [block((0.0628, 0.0488, 0.002), (0, 0, z)) for z in (0.008, 0.120)]
    folds = [block((0.034 - 0.003 * i, 0.0045, 0.034 - 0.003 * i), (0, 0.052 + 0.009 * i, 0.066)) for i in range(5)]
    lens = moved(full([(0.024, 0.0), (0.024, 0.010), (0.019, 0.016), (0.019, 0.026)], curved=False), (0, 0.094, 0.066), 0, 0, -math.pi / 2)
    glass = moved(ball((0.0165, 0.0165, 0.005)), (0, 0.1195, 0.066), 0, 0, -math.pi / 2)
    rail = block((0.012, 0.045, 0.003), (0, 0.070, 0.014))
    bar, bars = _handle(0.040, 0.122, 0.158)
    model = [Part(join(body, bar), leather), Part(join(*edges, lens, rail), BRASS), Part(join(*folds), paint("8c2f2b", rough=0.8)), Part(glass, paint("1b2a3a", rough=0.05))]
    solids = [Box((0.0625, 0.0485, 0.061), (0, 0, 0.061)), Box((0.034, 0.034, 0.034), (0, 0.082, 0.066)), *bars]
    return model, solids, Hold((0, 0, 0.158), 0.016, across=math.pi / 2), medium_goods.old_camera()


def radio():
    case, cloth = paint("9a5a2c", rough=0.3), paint("d8c08c", rough=0.95)
    body = rounded_block((0.125, 0.045, 0.080), 0.012, (0, 0, 0.082))
    front = block((0.062, 0.002, 0.056), (-0.048, -0.0455, 0.086))
    slats = [block((0.060, 0.0015, 0.0022), (-0.048, -0.048, 0.044 + 0.014 * i)) for i in range(7)]
    dial = moved(cylinder(0.032, 0.003), (0.066, -0.047, 0.106), 0, 0, math.pi / 2)
    ticks = moved(ring(0.031, 0.0022, sides=30, around=8), (0.066, -0.0495, 0.106), 0, 0, math.pi / 2)
    knobs = [moved(cylinder(0.011, 0.007, sides=20), (x, -0.052, 0.044), 0, 0, math.pi / 2) for x in (0.044, 0.088)]
    feet = [cylinder(0.008, 0.002, (x, y, 0.002), 14) for x in (-0.1, 0.1) for y in (-0.03, 0.03)]
    bar, bars = _handle(0.062, 0.160, 0.202)
    model = [
        Part(body, case),
        Part(front, cloth),
        Part(dial, paint("ffe7a8", rough=0.3, glow=1.2)),
        Part(join(*slats, ticks, *knobs, bar), BRASS),
        Part(join(*feet), DARK),
    ]
    return model, [Box((0.125, 0.046, 0.081), (0, 0, 0.081)), *bars], Hold((0, 0, 0.202), 0.016, across=math.pi / 2), medium_goods.radio()


# ---------------------------------------------------------------- all of them


def _kinds() -> dict[str, Kind]:
    global medium_goods  # not at the end of this file, because it needs all of small_goods, with which somebody may begin
    from haul import medium_goods

    # Size, value, mass and toughness are those of the game.
    table: list[tuple[Callable, str, tuple[int, int], float, Toughness]] = [
        (goblet, "tiny", (500, 650), 0.5, NORMAL),
        (bracelet, "tiny", (500, 650), 0.5, NORMAL),
        (pocket_watch, "tiny", (500, 650), 0.5, NORMAL),
        (ocarina, "tiny", (500, 650), 0.5, NORMAL),
        (mug, "tiny", (1200, 2000), 0.5, GLASS),
        (doll, "small", (500, 650), 1.0, STURDY),
        (money, "small", (500, 650), 1.0, STURDY),
        (frog, "small", (1200, 2000), 0.5, NORMAL),
        (small_vase, "small", (1200, 2000), 0.5, GLASS),
        (plate, "small", (2000, 3000), 0.5, GLASS),
        (toy_monkey, "small", (850, 1100), 1.0, STURDY),
        (globe, "small", (1200, 2000), 1.0, STURDY),
        (music_box, "small", (3500, 4500), 1.0, NORMAL),
        (kettle, "medium", (2000, 3000), 0.65, THIN),
        (magnifier, "medium", (1200, 2000), 0.8, NORMAL),
        (map_roll, "medium", (2000, 3000), 0.8, GLASS),
        (bottle, "medium", (2000, 3000), 1.0, NORMAL),
        (trophy, "medium", (2000, 3000), 1.0, NORMAL),
        (vase, "medium", (2000, 3000), 1.0, GLASS),
        (ship_in_bottle, "medium", (3500, 4500), 1.0, DELICATE),
        (clown, "medium", (2000, 3000), 2.0, NORMAL),
        (old_camera, "medium", (3500, 4500), 2.0, NORMAL),
        (radio, "medium", (3500, 4500), 3.0, NORMAL),
    ]
    kinds = {}
    for build, size, worth, mass, tough in table:
        model, solids, hold, *looks = build()
        name = build.__name__.replace("_", " ")
        kinds[name] = Kind(name, size, worth, mass, tough, hold, merged(model), tuple(solids), looks=merged(*looks))
    return kinds


def __getattr__(name: str):
    """KINDS is made when somebody first asks for it: whoever begins with haul.fine gets here before its tools are there."""
    if name != "KINDS":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    kinds = globals()["KINDS"] = {}  # there before it is full: the letters on some of them come from a place, which asks for it
    try:
        kinds.update(_kinds())
    except BaseException:
        del globals()["KINDS"]
        raise
    return kinds


from haul import small_goods  # noqa: E402  it is made of the paints and tools above
