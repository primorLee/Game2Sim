"""Coursed stone, voussoirs and hydraulic plant. Local wall models face towards -Y."""

import itertools
from math import cos, pi, sin, tau

import numpy as np

from env.fixtures import SHELF_Z, floor_pieces
from env.galleries import stores, winch
from env.hardware import pipe
from env.layout import (
    HALF,
    HEIGHT,
    LENGTH,
    SHELF,
    scale_curbs,
    service_bays,
    wall_segments,
)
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
BAYS = tuple(np.linspace(0.06, LENGTH - 0.06, 11))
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
        if i % 2 == 0:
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
        (1.13, 0.060, PIPE),
        (1.29, 0.036, CAST),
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
    for x in np.arange(0.97, LENGTH, 2.46):
        p.put(valve(), (x, -0.31, 1.13))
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
        for i in range(1, len(BAYS) - 1):
            yield (BAYS[i], sign * (HALF - 0.366), 1.673), (0.0 if sign == 1 else pi)


def masonry(layout):
    p = Parts()
    for a, b, c, d in floor_pieces(layout):
        p.box(
            PAVING, ((a + b) / 2, (c + d) / 2, -0.14), ((b - a) / 2, (d - c) / 2, 0.14)
        )
    inlays(p, layout)
    hall = wall()
    p.put(hall, (0, HALF, 0))
    p.put(hall, (LENGTH, -HALF, 0), yaw=pi)
    p.box(RUBBLE, (-0.19, 0, HEIGHT / 2), (0.19, HALF, HEIGHT / 2))
    p.box(MASONRY, (LENGTH + 0.175, 0, HEIGHT / 2), (0.175, HALF, HEIGHT / 2))
    for y in (-4.67, -3.20, -0.91, 0.91, 3.20, 4.67):
        p.box(BEAM, (0.018, y, 1.80), (0.078, 0.087, 1.80), 0.006)

    for i, (a, b, c, d) in enumerate(wall_segments(layout)):
        u, v = (b - a) / 2, (d - c) / 2
        p.put(
            partition(max(u, v), min(u, v), i),
            ((a + b) / 2, (c + d) / 2, 0),
            yaw=pi / 2 if u > v else 0,
        )
    for a, b, c, d in service_bays():
        y = (c + d) / 2
        p.box(
            DEEP,
            (LENGTH / 2, y, SHELF_Z / 2 - 0.024),
            (LENGTH / 2, (d - c) / 2, SHELF_Z / 2 - 0.024),
        )
        for j in range(32):
            x = (j + 0.5) * LENGTH / 32
            p.box(
                STONEWORK[j % 6],
                (x, y, SHELF_Z - 0.024),
                (LENGTH / 64 - 0.001, (d - c) / 2, 0.024),
                0.004,
            )
        edge = np.sign(y) * SHELF
        p.box(IRON, (LENGTH / 2, edge, 0.224), (LENGTH / 2, 0.015, 0.033))
        for x in np.arange(0.15, LENGTH, 0.38):
            p.bolt(
                BRASS, (x, edge - np.sign(y) * 0.017, 0.224), (0, -np.sign(y), 0), 0.013
            )
    for a, b, c, d in scale_curbs(layout):
        x, y = (a + b) / 2, (c + d) / 2
        p.box(BASALT, (x, y, 0.063), ((b - a) / 2, (d - c) / 2, 0.063), 0.009)
        p.box(CAST, (x, y, 0.142), ((b - a) / 2, (d - c) / 2, 0.016), 0.004)
        p.box(BRASS, (x, y, 0.156), ((b - a) / 2 - 0.01, 0.011, 0.002))
        for t in np.arange(a + 0.055, b - 0.02, 0.16):
            p.bolt(STEEL, (t, y + 0.043, 0.16), (0, 0, 1), 0.011)
    for i, (x, y) in enumerate(layout["robots"]):
        p.put(roundel(0.394, ROLE[i]), (x, y, 0))
    for name in ("vault", "entry"):
        x, y, width = layout["doors"][name]
        arch = Parts()
        span(arch, 0, 0, 2.24, width / 2, 0.74, 0.153, 0.22, 17)
        for sign in (-1, 1):
            pier(arch, sign * (width / 2 + 0.185), 0)
        p.put(arch.done(), (x, y, 0), yaw=pi / 2)
    for name in (*GATES, "entry", "vault"):
        x, y, width = layout["doors"][name]
        for sign in (-1, 1):
            # The far edge of the entrance opens directly onto a moving deck.
            if name == "entry" and sign > 0:
                continue
            p.box(PATINA, (x + sign * 0.176, y, 0.0005), (0.018, width / 2, 0.001))
            p.box(BRASS, (x + sign * 0.21, y, 0.0005), (0.004, width / 2, 0.001))
    for x, y, width in layout["wings"]:
        for edge in (-1, 1):
            p.box(BRASS, (x, y + edge * 0.491, 0.0008), (width / 2, 0.016, 0.001))
    for pos, yaw in sconces():
        p.put(lantern(), pos, yaw)
    return p.done()


def inlays(p, layout):
    """Flush stone and brass. Keep the pressure decks, grates and their rims clear."""
    doors = layout["doors"]
    a, b, v, c = (doors[k][0] for k in ("gate_a", "gate_b", "vault", "gate_c"))
    for sign in (-1, 1):
        y = sign * (SHELF - 0.17)
        for j in range(42):
            p.box(
                BASALT if j % 3 else TRIM,
                (2.03 + (j + 0.5) * 0.54, y, -0.010),
                (0.268, 0.148, 0.011),
            )
        p.box(BRASS, (13.37, y - sign * 0.13, 0.001), (11.34, 0.012, 0.001))
    # A family of compass roses on the transit axes. The two metals repeat
    # the copper and slate of the airlocks. There is no gameplay trigger here.
    for x, y, r in (
        (a - 1.56, 2.80 * layout["side"], 0.83),
        (a + 2.22, 1.42 * layout["side"], 0.96),
        ((b + v) / 2, 0, 1.15),
        ((v + c) / 2, 0, 1.06),
        (c + 1.46, 0, 0.80),
    ):
        p.disc(BASALT, (x, y, -0.010), r, 0.0106, 16)
        p.disc(STONE, (x, y, -0.009), r * 0.74, 0.010, 16)
        p.disc(CAST, (x, y, -0.008), r * 0.21, 0.010, 8)
        for radius in (0.17, 0.72, 0.79, 0.965):
            p.rim(BRASS, (x, y, -0.010), r * radius, 0.013, 16)
        for j in range(16):
            angle = tau * j / 16
            p.add(
                ROLE[j % 2],
                moved(
                    block((r * 0.232, 0.018, 0.002), (r * 0.46, 0, 0.0001)),
                    (x, y, 0),
                    yaw=angle,
                ),
            )
            p.add(
                BRASS,
                moved(
                    block((0.033, 0.033, 0.002)),
                    (x + 0.88 * r * cos(angle), y + 0.88 * r * sin(angle), 0),
                    yaw=angle + pi / 4,
                ),
            )


def partition(half, depth, index):
    """One capped wall run in local Y, shared by longitudinal and cross walls."""
    p = Parts()
    p.box(RUBBLE if index % 3 == 1 else MASONRY, (0, 0, 1.132), (depth, half, 1.132))
    count = max(1, round(half / 0.28))
    for j in range(count):
        spot = (2 * j + 1) * half / count - half
        p.box(
            STONEWORK[(j + index) % 6],
            (0, spot, 2.311),
            (depth + 0.027, half / count - 0.003, 0.049),
            0.006,
        )
        p.box(
            BASALT,
            (0, spot, 0.112),
            (depth + 0.015, half / count - 0.003, 0.113),
            0.007,
        )
    if half > 0.43:
        for sign in (-1, 1):
            p.box(
                IRON, (sign * (depth + 0.006), 0, 2.007), (0.024, half - 0.021, 0.042)
            )
            p.box(
                BRASS, (sign * (depth + 0.031), 0, 2.01), (0.002, half - 0.024, 0.005)
            )
            for spot in np.arange(-half + 0.14, half - 0.06, 0.29):
                p.bolt(
                    BRASS, (sign * (depth + 0.032), spot, 2.007), (sign, 0, 0), 0.013
                )
            for spot in np.arange(-half + 0.15, half - 0.09, 1.22):
                p.box(
                    BEAM,
                    (sign * (depth + 0.01), spot, 1.102),
                    (0.034, 0.06, 0.985),
                    0.005,
                )
                for z in (0.32, 1.89):
                    p.box(
                        CAST,
                        (sign * (depth + 0.03), spot, z),
                        (0.023, 0.066, 0.044),
                        0.004,
                    )
                    p.bolt(
                        STEEL, (sign * (depth + 0.054), spot, z), (sign, 0, 0), 0.019
                    )
    return p.done()


def roundel(radius, metal):
    p = Parts()
    p.disc(PLATFORM, (0, 0, -0.007), radius, 0.008, 64)
    for r in (0.59, 0.78, 0.95):
        p.rim(metal, (0, 0, 0.0008), radius * r, 0.005, 64)
    for n in range(24):
        p.add(
            BRASS,
            moved(
                block((0.021, 0.005, 0.001), (0.87 * radius, 0, 0.002)),
                yaw=n * tau / 24,
            ),
        )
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
        for i in range(36):
            p.box(
                (TRIM, STONE, CUT, BASALT)[i % 4],
                ((i + 0.5) * LENGTH / 36, side * (HALF + 0.12), 3.824),
                (LENGTH / 72 - 0.003, 0.411 if service else 0.245, 0.042),
                0.011,
            )
        for x in BAYS:
            p.box(BEAM, (x, side * (HALF - 0.364), 3.526), (0.11, 0.359, 0.121), 0.009)
            p.add(
                BEAM,
                moved(
                    block((0.083, 0.42, 0.071)),
                    (x, side * (HALF - 0.334), 3.093),
                    roll=-side * 0.715,
                ),
            )
            p.box(IRON, (x, side * (HALF - 0.658), 3.522), (0.124, 0.061, 0.131), 0.006)
            p.bolt(BRASS, (x, side * (HALF - 0.723), 3.522), (0, -side, 0), 0.022)
        if service:
            p.box(
                IRON,
                (LENGTH / 2, side * (HALF - 0.645), 3.697),
                (LENGTH / 2, 0.043, 0.063),
            )
            for x in np.arange(0.06, LENGTH, 0.287):
                p.box(CAST, (x, side * (HALF - 0.382), 3.74), (0.016, 0.268, 0.014))
    for x in (0.05, LENGTH - 0.07):
        p.box(BEAM, (x, 0, 3.617), (0.129, HALF, 0.146), 0.014)
    # The well opens onto a lined shaft. Extend the bedrock beyond its parapet
    # so wide shots see the subterranean cutaway at every aspect ratio.
    p.box(DEEP, (LENGTH / 2, 0, -1.54), (38, 29, 0.37))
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

    p.extend(stores())
    for i, name in enumerate(GATES):
        x, y, width = layout["doors"][name]
        sign = layout["side"] if not i else (-1 if i == 1 else 1)
        at = y + sign * (width / 2 + 0.83)
        p.box(CAST, (x, at, 2.405), (0.32, 0.327, 0.045), 0.012)
        p.put(winch(), (x, at, 2.45))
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
                            (x + 0.11, sign * SHELF, z),
                            (x + 0.208, sign * (SHELF - 0.25), z),
                            (x + 0.208, start + sign * 0.25, z),
                            (x + 0.12, start, z),
                        ],
                        0.041,
                        0.115,
                        14,
                    ),
                )
    return p.done()
