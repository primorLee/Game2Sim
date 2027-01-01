"""Coursed stone, voussoirs and hydraulic plant. Local wall models face towards -Y."""

import itertools
from math import cos, pi, sin, tau

import numpy as np

from env.fixtures import floor_pieces
from env.hardware import pipe
from env.layout import HALF, HEIGHT, LENGTH, WALL, wall_segments
from env.metalwork import (
    BASALT,
    BEAM,
    BLACK,
    BRASS,
    BULBS,
    CAST,
    CUT,
    IRON,
    PATINA,
    ROLE,
    STEEL,
    STONE,
    TRIM,
    Parts,
)
from env.paint import paint
from env.rules import EXITS, GATES
from env.shapes import block, cylinder, moved, ring, upright
from env.stuff import real

PAVING = real(
    "monastery_stone_floor", "7e786c", wide=4.14, rough=0.41, coat=0.42, bump=0.83
)
MASONRY = real("medieval_blocks_05", "716957", wide=3.64, rough=0.8, bump=0.96)
RUBBLE = real("rock_wall_09", "716f63", wide=2.86, rough=0.81, bump=0.96)
DEEP = real("rock_wall_09", "494940", wide=2.49, rough=0.68, bump=0.97)
LICHEN = real("mossy_rock", "5e614a", wide=0.97, rough=0.65, bump=0.71)
STONEWORK = (TRIM, CUT, STONE, BASALT, STONE, TRIM, LICHEN)
BAYS = (0.06, 2.52, 5.08, 7.45, 9.65, 11.76, 13.54)
AMBER = paint("ffb770", glow=5.0, rough=0.17)
LANTERN = paint("ffdda5", glow=8.0, rough=0.14)
PIPE = real("rusty_metal_04", "64523d", metal=0.71, rough=0.48, wide=0.54, bump=0.38)
COOL = paint("d2efff", glow=3.9)


def span(p, cx, y, spring, rx, rz, depth, thick, n, material=None):
    """Elliptical arch, separate keystone, staggered stone hues and recessed joints."""
    for i in range(n):
        left, right = (i + 0.009) * pi / n, (i + 0.991) * pi / n
        key = i == n // 2
        outline = []
        for a, extra in ((left, 0), (left, thick), (right, thick), (right, 0)):
            k = extra + (0.024 if extra else -0.025) * key
            outline.append((cx + (rx + k) * cos(a), spring + (rz + k) * sin(a)))
        colour = material or (CUT if key else STONEWORK[(i * 3 + 1) % len(STONEWORK)])
        p.add(colour, moved(upright(outline, depth + (0.014 if key else 0)), (0, y, 0)))


def pier(p, x, y, scale=1.0):
    p.box(BASALT, (x, y, 0.119), (0.217 * scale, 0.163, 0.118), 0.012)
    p.box(CUT, (x, y, 0.268), (0.207 * scale, 0.16, 0.035), 0.008)
    for j in range(7):
        p.box(
            STONEWORK[(j + 3) % 6],
            (x, y, 0.424 + 0.245 * j),
            (0.154 * scale, 0.121, 0.120),
            0.007,
        )
    for j, (z, h, w) in enumerate(
        ((2.043, 0.027, 0.163), (2.104, 0.036, 0.195), (2.174, 0.034, 0.218))
    ):
        p.box((TRIM, STONE, CUT)[j], (x, y, z), (w * scale, w * 0.74, h), 0.008)


def wall():
    p = Parts()
    p.box(
        MASONRY, (LENGTH / 2, 0.167, HEIGHT / 2), (LENGTH / 2 + 0.05, 0.162, HEIGHT / 2)
    )
    p.box(DEEP, (LENGTH / 2, 0.038, 0.41), (LENGTH / 2, 0.052, 0.41))
    for i, (a, b) in enumerate(itertools.pairwise(BAYS)):
        centre, width = (a + b) / 2, b - a
        pier(p, a, -0.026)
        span(p, centre, -0.041, 2.20, width / 2 - 0.206, 0.91, 0.119, 0.194, 15)
        if i in (0, 2, 4):
            p.box(DEEP, (centre, 0.001, 1.51), (width / 2 - 0.246, 0.022, 0.919))
            p.box(CAST, (centre, -0.044, 1.94), (0.436, 0.026, 0.435), 0.024)
            p.box(BLACK, (centre, -0.076, 1.94), (0.396, 0.009, 0.396))
            for j in range(-5, 6):
                p.add(
                    IRON,
                    moved(
                        block((0.396, 0.026, 0.019)),
                        (centre, -0.103, 1.94 + 0.07 * j),
                        roll=0.41,
                    ),
                )
            for sign in (-1, 1):
                p.box(PATINA, (centre + 0.367 * sign, -0.14, 1.94), (0.008, 0.01, 0.39))
        else:
            p.box(RUBBLE, (centre, 0.004, 1.276), (width / 2 - 0.167, 0.014, 1.17))
            for j in (-1, 1):
                inlet = centre + j * 0.325
                p.add(
                    PIPE,
                    pipe(
                        [
                            (inlet, 0.02, 2.47),
                            (inlet, -0.186, 2.47),
                            (inlet, -0.186, 0.49),
                            (inlet, 0.022, 0.49),
                        ],
                        0.062,
                        0.12,
                        16,
                    ),
                )
                for z in (0.69, 1.84, 2.11):
                    p.disc(CAST, (inlet, -0.186, z), 0.083, 0.028, 20)
                    p.rim(PATINA, (inlet, -0.186, z + 0.02), 0.083, 0.005, 20)
        for j in range(4):
            p.box(
                STONEWORK[(i + j) % 6],
                (a + (j + 0.5) * width / 4, -0.014, 0.153),
                (width / 8 - 0.003, 0.071, 0.152),
                0.007,
            )
    pier(p, BAYS[-1], -0.026)
    for h, r, colour in (
        (0.435, 0.060, PIPE),
        (0.609, 0.036, CAST),
        (3.386, 0.069, PIPE),
    ):
        p.add(
            colour, moved(cylinder(r, LENGTH / 2), (LENGTH / 2, -0.237, h), lean=pi / 2)
        )
        for x in np.arange(0.29, LENGTH, 0.91):
            p.add(CAST, moved(cylinder(r + 0.021, 0.032), (x, -0.237, h), lean=pi / 2))
            p.add(
                PATINA,
                moved(ring(r + 0.022, 0.007, sides=24), (x, -0.237, h), lean=pi / 2),
            )
    for x in (0.92, 3.85, 6.73, 8.55, 10.52, 12.84):
        p.put(valve(), (x, -0.31, 0.439))
    p.box(BEAM, (LENGTH / 2, -0.048, 3.632), (LENGTH / 2, 0.169, 0.124), 0.007)
    return p.done()


def valve():
    p = Parts()
    p.add(CAST, moved(cylinder(0.049, 0.105), (0, 0.014, 0), roll=pi / 2))
    p.add(PATINA, moved(ring(0.134, 0.012), (0, -0.082, 0), roll=pi / 2))
    p.bolt(STEEL, (0, -0.098, 0), (0, -1, 0), 0.024)
    for j in range(3):
        p.add(
            IRON, moved(block((0.008, 0.009, 0.126)), (0, -0.082, 0), lean=j * pi / 3)
        )
    return p.done()


def lantern(bulb=AMBER):
    p = Parts()
    p.box(IRON, (0, 0.184, 0.036), (0.076, 0.022, 0.263), 0.014)
    for z in (-0.161, 0.167):
        p.box(CAST, (0, 0.086, z), (0.029, 0.102, 0.018), 0.005)
        p.disc(IRON, (0, 0, z), 0.101, 0.032, 12)
        p.rim(BRASS, (0, 0, z), 0.099, 0.006, 24)
    p.disc(bulb, (0, 0, 0), 0.065, 0.144, 12)
    for angle in np.linspace(0, tau, 8, endpoint=False):
        p.disc(CAST, (0.079 * cos(angle), 0.079 * sin(angle), 0), 0.007, 0.146, 8)
    for z in (-0.088, 0.0, 0.088):
        p.rim(PATINA, (0, 0, z), 0.080, 0.006, 24)
    p.add(IRON, cylinder(0.116, 0.056, (0, 0, 0.221), 12, 0.043))
    p.disc(BRASS, (0, 0, 0.281), 0.033, 0.012)
    return p.done()


def sconces():
    for sign in (-1, 1):
        for i in (1, 2, 3, 4, 5):
            yield (BAYS[i], sign * (HALF - 0.366), 1.673), (0.0 if sign == 1 else pi)


def masonry(layout):
    p = Parts()
    for a, b, c, d in floor_pieces(layout):
        p.box(
            PAVING, ((a + b) / 2, (c + d) / 2, -0.14), ((b - a) / 2, (d - c) / 2, 0.14)
        )
    hall = wall()
    p.put(hall, (0, HALF, 0))
    p.put(hall, (LENGTH, -HALF, 0), yaw=pi)
    p.box(RUBBLE, (-0.19, 0, HEIGHT / 2), (0.19, HALF, HEIGHT / 2))
    p.box(MASONRY, (LENGTH + 0.175, 0, HEIGHT / 2), (0.175, HALF, HEIGHT / 2))
    for y in (-2.61, -0.89, 0.89, 2.61):
        p.box(BEAM, (0.018, y, 1.80), (0.078, 0.087, 1.80), 0.006)
    for i, (a, b, c, d) in enumerate(wall_segments(layout)):
        x, y, w = (a + b) / 2, (c + d) / 2, (d - c) / 2
        p.box(RUBBLE if i % 2 else MASONRY, (x, y, 1.132), (WALL, w, 1.132))
        count = max(1, round(2 * w / 0.56))
        for j in range(count):
            spot = c + (j + 0.5) * 2 * w / count
            p.box(
                TRIM, (x, spot, 2.311), (WALL + 0.033, w / count - 0.004, 0.049), 0.011
            )
            p.box(
                BASALT,
                (x, spot, 0.112),
                (WALL + 0.015, w / count - 0.003, 0.113),
                0.008,
            )
        if w > 0.49:
            for sign in (-1, 1):
                p.box(IRON, (x + sign * 0.145, y, 2.007), (0.024, w - 0.02, 0.042))
                for spot in np.arange(c + 0.13, d - 0.03, 0.263):
                    p.bolt(BRASS, (x + sign * 0.172, spot, 2.007), (sign, 0, 0), 0.013)
    for pos, yaw in sconces():
        p.put(lantern(), pos, yaw)
    return p.done()


def airlocks(layout):
    p = Parts()
    for i, name in enumerate(EXITS):
        _, y = layout["stations"][name]
        door = Parts()
        metal = ROLE[i]
        span(door, 0, -0.175, 2.20, 0.723, 0.66, 0.156, 0.202, 13)
        for sign in (-1, 1):
            pier(door, 0.852 * sign, -0.171, 0.90)
            door.box(CAST, (0.318 * sign, -0.031, 1.055), (0.315, 0.030, 1.054), 0.021)
            door.box(metal, (0.318 * sign, -0.063, 1.045), (0.273, 0.008, 0.954), 0.006)
            for z in (0.48, 1.541):
                door.box(IRON, (0.318 * sign, -0.079, z), (0.222, 0.009, 0.304), 0.007)
            door.box(
                BULBS[i], (0.648 * sign, -0.109, 1.07), (0.013, 0.017, 0.84), 0.006
            )
            door.box(STEEL, (0.68 * sign, -0.087, 1.07), (0.016, 0.023, 1.068))
            door.box(metal, (0.592 * sign, -0.789, 0.002), (0.028, 0.585, 0.003))
            door.bolt(BRASS, (0.311 * sign, -0.090, 1.04), (0, -1, 0), 0.067)
        door.box(IRON, (0, -0.064, 2.151), (0.698, 0.044, 0.065))
        door.box(PLATFORM, (0, -0.79, 0.0006), (0.56, 0.524, 0.001))
        door.add(metal, moved(ring(0.307, 0.016, sides=64), (0, -0.79, 0.002)))
        door.add(
            metal, moved(ring(0.258, 0.021, sides=56), (0, -0.118, 2.457), roll=pi / 2)
        )
        door.put(lantern(BULBS[i]), (0, -0.324, 2.467))
        p.put(door, (LENGTH, y, 0), yaw=-pi / 2)
    return p.done()


PLATFORM = real("metal_plate", "373937", rough=0.43, metal=0.7, wide=0.79)


def roof():
    """The long central roof light also admits the elevated player view."""
    p = Parts()
    for side in (-1, 1):
        # A maintenance gantry occupies the north wall. The south edge has
        # short corbels and a stone coping clear of the observation well.
        service = side > 0
        for i in range(20):
            p.box(
                (TRIM, STONE, CUT, BASALT)[i % 4],
                ((i + 0.5) * LENGTH / 20, side * (HALF + 0.12), 3.824),
                (LENGTH / 40 - 0.003, 0.411 if service else 0.245, 0.042),
                0.011,
            )
        for x in BAYS:
            p.box(BEAM, (x, side * 3.036, 3.526), (0.11, 0.359, 0.121), 0.009)
            p.add(
                BEAM,
                moved(
                    block((0.083, 0.42, 0.071)),
                    (x, side * 3.066, 3.093),
                    roll=-side * 0.715,
                ),
            )
            p.box(IRON, (x, side * 2.742, 3.522), (0.124, 0.061, 0.131), 0.006)
            p.bolt(BRASS, (x, side * 2.677, 3.522), (0, -side, 0), 0.022)
        if service:
            p.box(IRON, (LENGTH / 2, side * 2.755, 3.697), (LENGTH / 2, 0.043, 0.063))
            for x in np.arange(0.06, LENGTH, 0.287):
                p.box(CAST, (x, side * 3.018, 3.74), (0.016, 0.268, 0.014))
    for x in (0.05, LENGTH - 0.07):
        p.box(BEAM, (x, 0, 3.617), (0.129, HALF, 0.146), 0.014)
    # The roof light opens onto a lined dry shaft. A grazing view through
    # it should reveal retaining stone, not the skyline of the light probe.
    for sign in (-1, 1):
        x = LENGTH / 2 + sign * (LENGTH / 2 + 1.6)
        p.box(DEEP, (x, 0, 3.42), (0.155, HALF + 1.81, 2.24))
        p.box(
            DEEP,
            (LENGTH / 2, sign * (HALF + 1.63), 3.15),
            (LENGTH / 2 + 1.6, 0.17, 2.44),
        )
        p.box(
            BASALT,
            (LENGTH / 2, sign * (HALF + 0.929), 3.17),
            (LENGTH / 2 + 1.58, 0.693, 0.14),
        )
        p.box(BASALT, (x - sign * 0.68, 0, 3.14), (0.72, HALF + 0.24, 0.14))
    return p.done()


def dressing(layout):
    p = Parts()
    rng = np.random.default_rng(717)
    for i, x in enumerate((0.52, 4.42, 5.73, 8.29, 11.09, 13.04)):
        sign = (-1) ** i
        y = sign * 2.82
        p.scan(
            ("barrel_03", "wine_barrel_01")[i % 2],
            (x, y, 0),
            (None, None, 0.708),
            yaw=i * 1.3,
        )
        if i in (1, 3, 4):
            p.scan("wooden_lantern_01", (x, y, 0.708), (None, None, 0.30), yaw=-0.2)
        for j in range(5):
            size = rng.uniform(0.083, 0.267)
            p.scan(
                "rock_moss_set_01",
                (
                    x + (-1) ** i * rng.uniform(0.27, 0.45),
                    y + sign * rng.uniform(-0.15, 0.23),
                    -0.010,
                ),
                (size, None, None),
                yaw=rng.uniform(0, tau),
                only=f"rock_moss_set_01_rock{(i + j) % 6 + 1:02}",
            )
    # Instrument piping ends at the gate guides, away from the clear opening.
    for name in GATES:
        x, y, width = layout["doors"][name]
        for sign in (-1, 1):
            start = y + sign * (width / 2 + 0.14)
            if name == "gate_a" and sign != layout["side"]:
                continue
            for z in (1.295, 1.485):
                p.add(
                    PIPE,
                    pipe(
                        [
                            (x + 0.11, sign * HALF, z),
                            (x + 0.208, sign * (HALF - 0.25), z),
                            (x + 0.208, start + sign * 0.25, z),
                            (x + 0.12, start, z),
                        ],
                        0.041,
                        0.115,
                        14,
                    ),
                )
    return p.done()
