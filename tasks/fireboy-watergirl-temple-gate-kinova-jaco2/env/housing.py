"""Chassis and sensor housings adapted from Game2Sim repo-arctic-station (Apache-2.0)."""

from __future__ import annotations

import math

import numpy as np

from env.cameras import EYE
from env.hardware import (
    bent,
    castor,
    cover,
    folded,
    hanging,
    lettering,
    pipe,
    put,
    screw,
    slotted,
    swept,
    washer,
)
from env.paint import paint
from env.robot import ARM_MOUNT, LIFT
from env.shapes import (
    Box,
    Mesh,
    Model,
    Part,
    block,
    cylinder,
    join,
    moved,
    placed,
    prism,
    rounded_block,
    tube,
    turned,
)
from env.stuff import real

RADIUS = 0.25  # of the base, seen from above
SHELL = real("Plastic010", "c8c6c0", rough=0.4)  # white like the arm
COATED = real("leather_white", "232527", rough=0.45, wide=0.14, bump=0.5)  # and black
PROFILE, ANODISED = (
    real("Metal009", "a9acae", rough=0.42, wide=0.16, bump=0.5),
    real("Metal009", "303336", rough=0.42, metal=0.6, wide=0.16, bump=0.5),
)  # aluminium
SATIN = real(
    "leather_white", "b0b3b5", metal=1.0, rough=0.34, wide=0.08, bump=0.2
)  # and as it comes out of a press
STEEL, BLACKENED, BARREL = (
    real("Metal063", "a3a5a7", rough=0.3),
    paint("1a1a1b", rough=0.4, metal=0.7),
    paint("5a5d60", rough=0.35, metal=0.8),
)
PANEL = ("b05d34", "345470")
ARM_PAINTS = tuple(
    real("Metal009", panel, rough=0.32, metal=0.46, wide=0.20, bump=0.20)
    for panel in ("c56b36", "426c96")
)
RUBBER, PLASTIC, CABLE = (
    real("leather_white", "19191a", wide=0.1, rough=0.7, bump=0.6),
    real("Plastic012A", "18191b"),
    paint("111112", rough=0.55),
)
TYRE, HUB = (
    real("leather_white", "2a2a2b", wide=0.1, rough=0.8, bump=0.6),
    real("Plastic010", "8e908f"),
)
GLASS, LENS, REFLECTOR = (
    paint("060708", rough=0.05, coat=1.0),
    paint("0d0b16", rough=0.02, coat=1.0),
    paint("d8d8d6", rough=0.15, metal=1.0),
)
LIGHT, LED = paint("cfe0ea", rough=0.4, glow=0.28), paint("f2e6b8", rough=0.3, glow=0.6)
COPPER, LABEL, PRINT = (
    real("Metal035", "9a6a40"),
    paint("b9bbba", rough=0.35, metal=0.5),
    paint("2c2d2f", rough=0.5),
)
RED, YELLOW = paint("a5160f", rough=0.32, coat=0.5), paint("c9a01c", rough=0.45)
SCRAPED, SCRATCHED = (
    paint("8d8a83", rough=0.7),
    paint("474541", rough=0.9),
)  # white paint and black rubber after years along walls
MAST = EYE[0], EYE[1] * 0.92
SLEEVE = ARM_MOUNT - 0.01  # the lower part of the column ends here
COLUMN = LIFT[1] + 0.035  # length of the upper part, which slides out of it

BASE_SOLIDS = [
    cylinder(
        RADIUS, 0.102, (0, 0, 0.137), 32
    ),  # so close to the floor that it goes over nothing
    Box((0.09, 0.09, (SLEEVE - 0.25) / 2), (0, 0, (SLEEVE + 0.25) / 2)),
    Box((0.018, 0.018, 0.58), (*MAST, 0.82)),
    Box((0.046, 0.09, 0.046), tuple(EYE)),
]
LIFT_SOLIDS = [Box((0.07, 0.07, COLUMN / 2), (0, 0, ARM_MOUNT - COLUMN / 2))]

SEAMS = -50, 50, 140, 220  # degrees, where the covers of the base meet
DECK = 0.2385  # height of the upper side of the base
MAST_TOP = 1.262


def _ring(
    degrees: float, radius: float, high: float
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """A place around the z axis, and the way outwards there."""
    x, y = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return (radius * x, radius * y, high), (x, y, 0.0)


def _scrapes(seed: int, radius: float, low: float, high: float, spots: int) -> Mesh:
    """Where the base has rubbed along walls and furniture: bundles of thin lines around it."""
    rng, lines = np.random.default_rng(seed), []
    for middle, z in zip(rng.uniform(0, 360, spots), rng.uniform(low, high, spots)):
        for _ in range(rng.integers(3, 9)):
            at, half, up = (
                middle + rng.normal(0, 1.4),
                min(rng.lognormal(-0.3, 0.8), 5.0),
                min(max(z + rng.normal(0, 0.003), low), high),
            )
            if all(abs((at - seam + 180) % 360 - 180) > half + 0.6 for seam in SEAMS):
                lines.append(
                    cover(
                        [(radius, up), (radius, up + rng.uniform(0.0002, 0.0011))],
                        at - half,
                        at + half,
                        0.0002,
                    )
                )
    return join(*lines)


def _warning() -> Model:
    """The yellow triangle that warns of what squeezes fingers, lying on its back with its point to -x."""
    corners = bent(
        [(0.0081, 0), (0.0081, 0.014), (-0.0161, 0), (0.0081, -0.014), (0.0081, 0)],
        0.002,
    )[:-1]
    mark = (
        block((0.0036, 0.0010, 0.0001), (-0.0030, 0, 0.0006)),
        block((0.0010, 0.0010, 0.0001), (0.0034, 0, 0.0006)),
    )
    return [
        Part(join(prism(corners, 0, 0.0003), *mark), PRINT),
        Part(prism(0.80 * corners, 0.0003, 0.0005), YELLOW),
    ]


def _base(index) -> Model:
    """Steel covers around a chassis. Between them and the rubber bumper is a dark slot that a laser looks
    out of, closed at the back, where the robot is charged."""
    folds = bent(
        [
            (0.226, 0.1215),
            (0.2462, 0.1215),
            (0.2462, 0.2265),
            (0.2342, 0.2385),
            (0.213, 0.2385),
        ],
        (0.003, 0.004, 0.004),
        3,
    )
    ends = [(a + 0.3, b - 0.3) for a, b in zip(SEAMS, (*SEAMS[1:], SEAMS[0] + 360))]
    covers = [cover(folds, a, b, 0.0016) for a, b in ends]
    screws = [
        put(screw(0.0036, 0.0012), *_ring(at, 0.2469, z))
        for a, b in ends
        for at in (a + 4, b - 4)
        for z in (0.133, 0.215)
    ]
    vents = [
        moved(
            block((0.0006, 0.0014, 0.018)),
            _ring(side * at, 0.2468, 0.174)[0],
            math.radians(side * at),
        )
        for side in (1, -1)
        for at in np.arange(74, 101, 2.6)
    ]
    bumper = [
        (0.230, 0.044),
        (0.2455, 0.044),
        (0.2495, 0.049),
        (0.25, 0.0615),
        (0.2485, 0.063),
        (0.2485, 0.066),
        (0.25, 0.0675),
        (0.2495, 0.079),
        (0.2455, 0.084),
        (0.230, 0.084),
    ]
    inside = [
        cylinder(0.222, 0.006, (0, 0, 0.037), 48),
        cylinder(0.232, 0.021, (0, 0, 0.0645), 64),
        cylinder(0.12, 0.0175, (0, 0, 0.1030), 32),
        cylinder(0.232, 0.056, (0, 0, 0.1765), 64),
        *(
            cylinder(0.008, 0.0175, _ring(side * 84, 0.220, 0.1030)[0], 14)
            for side in (1, -1)
        ),
    ]
    laser = [
        (0, 0.0855),
        (0.036, 0.0855),
        (0.036, 0.0925),
        (0.030, 0.0935),
        (0.030, 0.1125),
        (0.036, 0.1135),
        (0.036, 0.1200),
        (0, 0.1200),
    ]
    wheels = [
        moved(
            turned(
                [
                    (0.05, -0.02),
                    (0.072, -0.02),
                    (0.077, -0.015),
                    (0.078, 0),
                    (0.077, 0.015),
                    (0.072, 0.02),
                    (0.05, 0.02),
                ],
                40,
            ),
            (0, side * 0.198, 0.078),
            0,
            0,
            math.pi / 2,
        )
        for side in (1, -1)
    ]
    behind = bent(
        [(0.234, 0.0880), (0.2458, 0.0880), (0.2458, 0.1195), (0.234, 0.1195)], 0.003, 3
    )
    sockets = [
        put(
            turned(
                [
                    (0.0075, 0),
                    (0.0105, 0),
                    (0.0105, 0.004),
                    (0.0095, 0.005),
                    (0.0075, 0.005),
                ],
                20,
            ),
            *_ring(at, 0.2488, 0.173),
        )
        for at in (174.5, 180.5)
    ]
    lines = [
        cover([(0.2477, z), (0.2477, z + 0.0014)], 152, 152 + long, 0.0002)
        for z, long in (
            (0.1590, 5.5),
            (0.1625, 3.0),
            (0.1660, 5.0),
            (0.1695, 6.0),
            (0.1735, 3.5),
        )
    ]
    name = [
        mesh
        for middle in (121, -121)
        for mesh in lettering(
            ("A 02", "B 02")[index],
            0.021,
            lambda x, z, middle=middle: _ring(
                middle + math.degrees(x / 0.2474), 0.2474, 0.163 + z
            )[0],
        )
    ]
    model = [
        Part(
            join(*covers),
            real(
                "Metal009", PANEL[index], rough=0.44, metal=0.48, bump=0.35, coat=0.14
            ),
        ),
        Part(
            cover([(0.247, 0.205), (0.247, 0.208)], 0, 360, 0.0008),
            paint(("ffc16c", "b8eaff")[index], glow=0.32),
        ),
        Part(join(*inside), COATED),
        Part(turned(bumper, 80), RUBBER),
        Part(join(*screws, *vents), BLACKENED),
        Part(_scrapes(4, 0.2471, 0.126, 0.205, 11), SCRAPED),
        Part(
            join(
                _scrapes(5, 0.2501, 0.052, 0.060, 16),
                _scrapes(6, 0.2501, 0.069, 0.077, 16),
            ),
            SCRATCHED,
        ),
        Part(
            join(
                moved(turned(laser, 32), (0.172, 0, 0)), cover(behind, 116, 244, 0.0016)
            ),
            PLASTIC,
        ),
        Part(cylinder(0.0315, 0.0095, (0.172, 0, 0.1030), 32), GLASS),
        Part(cover([(0.2442, 0.1180), (0.2442, 0.1206)], -42, 42, 0.002), LIGHT),
        Part(join(*wheels), TYRE),
        Part(cover([(0.2482, 0.152), (0.2482, 0.194)], 170, 190.5, 0.0014), ANODISED),
        Part(join(*sockets), STEEL),
        Part(
            join(
                *(
                    cover([(0.2472, z), (0.2472, z + 0.005)], 172, 188, 0.0012)
                    for z in (0.096, 0.107)
                )
            ),
            COPPER,
        ),
        Part(cover([(0.2474, 0.156), (0.2474, 0.178)], 150.5, 159.5, 0.0004), LABEL),
        Part(
            join(
                *name,
                *lines,
                cover([(0.2494, 0.163), (0.2494, 0.183)], 185, 188.2, 0.0024),
            ),
            PRINT,
        ),
    ]
    for x, turn in ((0.175, 0.2), (-0.175, 0.1)):
        model += placed(
            castor(0.03, 0.072, TYRE, HUB, STEEL, 0.02, 0.016), (x, 0, 0), turn
        )
    return model


def _deck() -> Model:
    """The top of the base, with threads to screw things on, the switch and the stop button."""
    thread = turned([(0.0028, 0), (0.0052, 0), (0.0052, 0.0008), (0.0028, 0.0008)], 14)
    threads = [moved(thread, _ring(a, 0.196, DECK)[0]) for a in range(-75, 106, 15)] + [
        moved(thread, _ring(a, 0.150, DECK)[0]) for a in range(-60, 61, 30)
    ]
    stop, switch = np.array([-0.150, -0.128, DECK]), np.array([-0.182, -0.060, DECK])
    return [
        Part(cylinder(0.2118, 0.003, (0, 0, DECK - 0.003), 72), COATED),
        Part(
            join(
                *threads,
                moved(
                    turned(
                        [
                            (0.0078, 0),
                            (0.0115, 0),
                            (0.0115, 0.002),
                            (0.0105, 0.003),
                            (0.0078, 0.003),
                        ],
                        24,
                    ),
                    switch,
                ),
            ),
            STEEL,
        ),
        Part(
            join(
                moved(
                    rounded_block((0.024, 0.024, 0.0115), 0.006),
                    stop + (0, 0, 0.0115),
                    0.7,
                ),
                cylinder(0.0072, 0.001, switch + (0, 0, 0.0012), 20),
            ),
            PLASTIC,
        ),
        Part(moved(washer(0.0215), stop + (0, 0, 0.023)), YELLOW),
        Part(
            moved(
                turned(
                    [
                        (0, 0),
                        (0.0095, 0),
                        (0.0095, 0.007),
                        (0.0165, 0.010),
                        (0.0178, 0.014),
                        (0.0172, 0.0175),
                        (0.013, 0.0195),
                        (0, 0.0202),
                    ],
                    28,
                ),
                stop + (0, 0, 0.024),
            ),
            RED,
        ),
    ]


def _column() -> Model:
    """The lower part of the column: a big aluminium profile, bolted to the deck, with a wiper on top."""
    top = SLEEVE - 0.0085
    profile = prism(
        slotted(0.090, (-0.0675, -0.0225, 0.0225, 0.0675), 0.010, 0.012, 0.004),
        DECK,
        top,
    )
    rib, faces = prism([(0, 0), (0, 0.030), (-0.030, 0)], -0.0015, 0.0015)
    rib = np.roll(rib, 1, axis=1)  # upright, and thin along x
    brackets, screws = [], []
    for way in range(4):
        for off in (-0.045, 0.045):
            at = np.array([off, -0.0952, DECK + 0.005])
            angle = [
                folded(
                    [(0.0025, 0.034), (0.0025, -0.0025), (-0.036, -0.0025)],
                    -0.019,
                    0.019,
                    0.005,
                ),
                *((rib + (x, 0, 0), faces) for x in (-0.0165, 0.0165)),
            ]
            brackets += [
                moved(moved(mesh, at), yaw=way * math.pi / 2) for mesh in angle
            ]
            heads = (
                put(screw(0.0065, 0.005), at + (0, 0, 0.021), (0, -1, 0)),
                put(screw(0.0065, 0.005), at - (0, 0.021, 0), (0, 0, 1)),
            )
            screws += [moved(mesh, yaw=way * math.pi / 2) for mesh in heads]
    model = [
        Part(profile, SATIN),
        Part(
            rounded_block((0.0935, 0.0935, 0.0036), 0.008, (0, 0, top + 0.0036)),
            ANODISED,
        ),
        Part(
            rounded_block((0.0715, 0.0715, 0.001), 0.006, (0, 0, SLEEVE - 0.0006)),
            RUBBER,
        ),
        Part(join(*brackets), SATIN),
        Part(join(*screws), BLACKENED),
    ]
    for side, turn in ((1, 0.0), (-1, math.pi)):
        model += placed(_warning(), (side * 0.0901, 0, DECK + 0.050), turn, math.pi / 2)
    return model


def _mast() -> Model:
    """A slim profile that carries the joint in which the head turns to the side. Behind it a cable goes up."""
    (x, y), back = MAST, MAST[0] - 0.0182
    tied = (0.36, 0.57, 0.78, 0.99, 1.16)
    ties = [
        rounded_block((0.0045, 0.0165, 0.0016), 0.0015, (x - 0.0168, y, z))
        for z in tied
    ]
    up = [
        (-0.122, 0.138, DECK - 0.002),
        (-0.122, 0.138, DECK + 0.02),
        (back - 0.003, y - 0.008, DECK + 0.07),
    ]
    for i, (low, high) in enumerate(
        zip(tied, (*tied[1:], None))
    ):  # between the ties it hangs a little loose
        up += [(back, y - 0.004, low)] + (
            [(back - 0.004, y - 0.004 + (0.004, -0.005)[i % 2], (low + high) / 2)]
            if high
            else []
        )
    up += [
        (back - 0.001, y - 0.002, 1.215),
        (x - 0.0172, y + 0.002, MAST_TOP - 0.008),
        (x - 0.0125, y + 0.003, MAST_TOP + 0.003),
    ]
    holds, screws = (
        [
            rounded_block(
                (0.0155, 0.0225, 0.004), 0.003, (x, y + 0.007, MAST_TOP + 0.004)
            )
        ],
        [],
    )
    screws += [
        moved(screw(0.0026, 0.002), (x + a, y + b, MAST_TOP + 0.008))
        for a in (-0.011, 0.011)
        for b in (-0.011, 0.025)
    ]
    ball = turned(
        [
            (0, 0),
            (0.0120, 0),
            (0.0120, 0.0085),
            (0.0110, 0.0092),
            (0.0110, 0.0104),
            (0.0120, 0.0110),
            (0.0120, 0.0150),
            (0, 0.0150),
        ],
        40,
    )
    for way, turn in (((0, -1, 0), 0.0), ((1, 0, 0), math.pi / 2)):
        at = np.array([x, y, DECK]) + 0.0172 * np.array(way)
        holds.append(
            moved(
                folded(
                    [(0, 0.045), (0, 0.002), (-0.036, 0.002)], -0.0145, 0.0145, 0.004
                ),
                at,
                turn,
            )
        )
        screws += [
            put(screw(0.0045, 0.004), at + 0.002 * np.array(way) + (0, 0, 0.030), way),
            put(
                screw(0.0045, 0.004),
                at + 0.022 * np.array(way) + (0, 0, 0.004),
                (0, 0, 1),
            ),
        ]
    return [
        Part(
            prism(
                slotted(0.015, (0,), 0.008, 0.0055, 0.002) + np.array(MAST),
                DECK,
                MAST_TOP,
            ),
            PROFILE,
        ),
        Part(join(*ties, put(washer(0.007, 0.006), up[0], (0, 0, 1))), PLASTIC),
        Part(join(*holds, moved(ball, (*EYE[:2], MAST_TOP + 0.008))), ANODISED),
        Part(join(*screws), STEEL),
        Part(tube(hanging(up), 0.0028, 10), CABLE),
    ]


def neck_model() -> Model:
    """What holds the head and turns to the side with it, seen from the head's middle: x ahead, y to the left, z up. A rod goes
    around behind the head, out of its sight up to where it looks almost straight down, to a fork in which it leans."""
    low = MAST_TOP + 0.0232 - EYE[2]
    hub = moved(
        turned(
            [
                (0, 0),
                (0.0110, 0),
                (0.0122, 0.0008),
                (0.0122, 0.0120),
                (0.0112, 0.0130),
                (0.0050, 0.0130),
                (0.0046, 0.0100),
                (0, 0.0100),
            ],
            40,
        ),
        (0, 0, low),
    )
    rod = pipe(
        [(-0.006, 0, low + 0.0065), (-0.064, 0, low + 0.0065), (-0.064, 0, -0.032)],
        0.0052,
        0.022,
        20,
        7,
    )
    clamp = rounded_block((0.0085, 0.0110, 0.0100), 0.0025, (-0.0665, 0, -0.041))
    fork = moved(
        folded(
            bent(
                [
                    (-0.0835, -0.030),
                    (-0.0835, -0.0565),
                    (0.0835, -0.0565),
                    (0.0835, -0.030),
                ],
                0.006,
            ),
            0.030,
            0.052,
            0.003,
        ),
        lean=math.pi / 2,
    )
    round_ = [
        (0.0125 * math.cos(a), 0.0125 * math.sin(a))
        for a in np.radians(np.linspace(-50, 140, 20))
    ]
    outline = np.array(
        [(-0.0500, -0.0300), (-0.0500, -0.0540), (-0.0300, -0.0540), *round_]
    )
    arms, caps, screws = (
        [],
        [],
        [
            put(screw(0.0022, 0.0018), (-0.0580, 0, z), (1, 0, 0))
            for z in (-0.036, -0.046)
        ],
    )
    cap = turned(
        [
            (0, 0),
            (0.0105, 0),
            (0.0105, 0.0040),
            (0.0092, 0.0054),
            (0.0044, 0.0054),
            (0.0040, 0.0034),
            (0, 0.0034),
        ],
        32,
    )
    for side in (1, -1):
        arms.append(
            moved(
                prism(outline, *sorted((-side * 0.0850, -side * 0.0880))),
                roll=math.pi / 2,
            )
        )
        caps += [
            put(cap, (0, side * 0.0880, 0), (0, side, 0)),
            put(
                turned([(0, 0), (0.0068, 0), (0.0068, 0.0100), (0, 0.0100)], 28),
                (0, side * 0.0755, 0),
                (0, side, 0),
            ),
        ]
        screws += [
            put(screw(0.0026, 0.0018), (-0.0400, side * 0.0880, z), (0, side, 0))
            for z in (-0.036, -0.047)
        ]
    screws.append(put(screw(0.0018, 0.0012), (0.0122, 0, low + 0.0060), (1, 0, 0)))
    ties = [
        put(washer(0.0062, 0.0030), at, out)
        for at, out in (
            ((-0.030, 0, low + 0.0065), (1, 0, 0)),
            ((-0.064, 0, -0.115), (0, 0, 1)),
            ((-0.064, 0, -0.070), (0, 0, 1)),
        )
    ]
    lead = hanging(
        [
            (-0.004, 0.0, low + 0.0110),
            (-0.013, 0.001, low + 0.0150),
            (-0.030, 0.001, low + 0.0138),
            (-0.052, 0.002, low + 0.0150),
            (-0.0665, 0.003, low + 0.0340),
            (-0.0713, 0.001, -0.115),
            (-0.0730, 0.003, -0.092),
            (-0.0713, 0.001, -0.070),
            (-0.0745, 0.006, -0.056),
            (-0.0700, 0.014, -0.044),
            (-0.0580, 0.018, -0.041),
        ]
    )
    return [
        Part(join(hub, clamp, fork, *arms, *caps), ANODISED),
        Part(join(rod, *screws), STEEL),
        Part(join(*ties), PLASTIC),
        Part(tube(lead, 0.0020, 10), CABLE),
    ]


def robot_model(index) -> Model:
    """The base, the lower part of the column and the mast, standing on the floor."""
    return [*_base(index), *_deck(), *_column(), *_mast()]


def lift_model() -> Model:
    """The upper part of the column, with the plate that carries the arm, when it is down."""
    low, top = ARM_MOUNT - COLUMN, ARM_MOUNT - 0.0096
    middle, high = (low + top) / 2, (top - low) / 2
    rails = [
        block((0.0075, 0.0045, high), (0, side * 0.0645, middle)) for side in (1, -1)
    ]
    holes = [
        put(washer(0.0034, 0.0002), (0, side * 0.069, z), (0, side, 0))
        for side in (1, -1)
        for z in np.arange(low + 0.02, top - 0.01, 0.04)
    ]
    plate = rounded_block(
        (0.1325, 0.118, 0.0047), 0.012, (-0.0175, 0, ARM_MOUNT - 0.0049), 5
    )
    spots = [
        (x, y) for x in (-0.136, -0.060, 0.030, 0.101) for y in (-0.104, 0.104)
    ] + [(0.101, 0)]
    heads = [
        put(screw(0.0058, 0.0035), (x, y, ARM_MOUNT + 0.0008), (0, 0, 1))
        for x, y in spots
    ]
    rings = [
        put(washer(0.0078), (x, y, ARM_MOUNT - 0.0002), (0, 0, 1)) for x, y in spots
    ]
    gland = put(
        turned(
            [
                (0, 0),
                (0.0095, 0),
                (0.0095, 0.006),
                (0.0085, 0.007),
                (0.0085, 0.013),
                (0.006, 0.018),
                (0, 0.018),
            ],
            6,
        ),
        (-0.1375, 0.045, ARM_MOUNT - 0.0002),
        (0, 0, 1),
    )
    cable = tube(
        hanging(
            np.array(
                [
                    (-0.1375, 0.045, 0.0),
                    (-0.1385, 0.045, 0.030),
                    (-0.149, 0.038, 0.062),
                    (-0.144, 0.026, 0.084),
                    (-0.115, 0.020, 0.088),
                ]
            )
            + (0, 0, ARM_MOUNT)
        ),
        0.0045,
        12,
    )
    return [
        Part(
            prism(slotted(0.0605, (-0.030, 0.030), 0.008, 0.009, 0.004), low, top),
            PROFILE,
        ),
        Part(join(*rails, *rings), STEEL),
        Part(join(*holes), BLACKENED),
        Part(plate, ANODISED),
        Part(join(*heads), BLACKENED),
        Part(gland, PLASTIC),
        Part(cable, CABLE),
    ]


def _housing(wide: float, high: float, front: float, back: float, soft: float) -> Mesh:
    """The body of a camera that looks along -z: half as wide and high as that, flat in front, and with
    the edges at its back rounded off by `soft`."""
    rings = []
    for x, less in (
        (-wide, 0.0032),
        (-wide + 0.0009, 0.0011),
        (-wide + 0.0032, 0),
        (wide - 0.0032, 0),
        (wide - 0.0009, 0.0011),
        (wide, 0.0032),
    ):
        y, a, b = high - less, front + 0.3 * less, back - less
        line = bent(
            [(0, a), (y, a), (y, b), (-y, b), (-y, a), (0, a)],
            (0.0025, soft, soft, 0.0025),
            5,
        )[:-1]
        rings.append(np.column_stack([np.full(len(line), x), line]))
    return swept(rings)


def _eye(radius: float, x: float, y: float, front: float) -> tuple[Mesh, Mesh]:
    """A lens that looks along -z, and the ring around it."""
    lens = turned(
        [
            (0, 0),
            (radius, 0),
            (0.86 * radius, 0.0005),
            (0.5 * radius, 0.0009),
            (0, 0.001),
        ],
        24,
    )
    rim = turned(
        [(radius, 0), (1.22 * radius, 0), (1.18 * radius, 0.0005), (radius, 0.0007)], 24
    )
    return put(lens, (x, y, front), (0, 0, -1)), put(rim, (x, y, front), (0, 0, -1))


def head_model() -> Model:
    """The turning head, seen from its camera: right, up and backwards. A stereo camera with a lamp on it.
    Nothing of it is a centimetre or more in front of the lens, where the camera would see it."""
    lenses, rims = zip(
        *(
            _eye(r, x, 0, -0.0083)
            for r, x in (
                (0.0070, -0.060),
                (0.0070, 0.060),
                (0.0062, 0),
                (0.0034, 0.028),
            )
        )
    )
    fins = [
        block((0.0007, 0.0125, 0.0025), (x, 0, 0.0232))
        for x in np.linspace(-0.054, 0.054, 25)
    ]
    screws = [
        put(screw(0.0022, 0.001, 10), (x, y, 0.0206), (0, 0, 1))
        for x in (-0.066, 0.066)
        for y in (-0.008, 0.008)
    ]
    # The lamp
    up, radius = 0.055, 0.0315
    body = [(0, 0.036), (0.012, 0.036)] + [
        (r, z)
        for z in np.arange(0.033, 0.013, -0.004)
        for r, z in (
            (0.0165, z),
            (0.0165, z - 0.0008),
            (0.029, z - 0.0008),
            (0.029, z - 0.0026),
            (0.0165, z - 0.0026),
        )
    ]
    body = [
        *body,
        (radius, 0.011),
        (radius, 0.0012),
        (radius - 0.0025, 0.0004),
        (radius - 0.0035, 0.004),
        (0, 0.004),
    ][::-1]
    cups = [
        (0.0125 * math.cos(a), up + 0.0125 * math.sin(a), 0.0038)
        for a in np.radians((45, 135, 225, 315))
    ]
    yoke = bent(
        [
            (-radius - 0.0022, up + 0.004),
            (-radius - 0.0022, 0.0218),
            (radius + 0.0022, 0.0218),
            (radius + 0.0022, up + 0.004),
        ],
        0.006,
    )
    yoke, faces = folded(yoke, 0.012, 0.024, 0.0018)
    knobs = [
        put(screw(0.0062, 0.005), (side * (radius + 0.0031), up, 0.018), (side, 0, 0))
        for side in (1, -1)
    ]
    lead = tube(
        hanging(
            [
                (0.008, up, 0.034),
                (0.008, up - 0.001, 0.044),
                (0.018, 0.043, 0.054),
                (0.032, 0.020, 0.048),
                (0.0345, 0.008, 0.034),
                (0.0345, 0.006, 0.020),
            ]
        ),
        0.0022,
        10,
    )
    return [
        Part(
            join(
                _housing(0.076, 0.0205, -0.0075, 0.0215, 0.0145),
                *fins,
                moved(turned(body, 40), (0, up, 0)),
            ),
            ANODISED,
        ),
        Part(
            rounded_block((0.0715, 0.0150, 0.0006), 0.0149, (0, 0, -0.0077), 6), GLASS
        ),
        Part(join(*lenses), LENS),
        Part(join(*rims), BARREL),
        Part(put(washer(0.0278, 0.0006), (0, up, 0.0042), (0, 0, -1)), PLASTIC),
        Part(
            join(
                *(
                    put(
                        turned(
                            [
                                (0.0045, 0.0),
                                (0.0098, 0.0),
                                (0.0102, 0.0022),
                                (0.0096, 0.0022),
                            ],
                            24,
                        ),
                        at,
                        (0, 0, -1),
                    )
                    for at in cups
                )
            ),
            REFLECTOR,
        ),
        Part(join(*(put(washer(0.0046, 0.0012), at, (0, 0, -1)) for at in cups)), LED),
        Part((np.roll(yoke, -1, axis=1), faces), COATED),
        Part(join(*knobs, *screws), STEEL),
        Part(lead, CABLE),
    ]


def lens_model() -> Model:
    """The camera on the hand, seen from itself: right, away from the hand, and backwards, with the lens 14 mm
    in front of its middle. A small lamp sits beside it, and a bent plate holds both to the hand."""
    front = -0.0092
    lenses, rims = zip(
        *(
            _eye(r, x, 0, front - 0.0009)
            for r, x in (
                (0.0042, -0.021),
                (0.0042, 0.021),
                (0.0046, 0),
                (0.0022, 0.0105),
            )
        )
    )
    holder = bent([(-0.0424, -0.034), (-0.0424, 0.0148), (0.022, 0.0148)], 0.004)
    screws = [
        put(screw(0.0030, 0.0022), (x, -0.0414, z), (0, 1, 0))
        for x in (-0.009, 0.009)
        for z in (-0.024, -0.008)
    ]
    screws += [
        put(screw(0.0026, 0.0016), (x, y, 0.0158), (0, 0, 1))
        for x in (-0.009, 0.009)
        for y in (-0.006, 0.006)
    ]
    lead = tube(
        hanging(
            [
                (0.030, 0.001, 0.004),
                (0.041, 0.001, 0.005),
                (0.047, -0.008, 0.014),
                (0.040, -0.024, 0.022),
                (0.026, -0.038, 0.020),
                (0.018, -0.046, 0.012),
            ]
        ),
        0.0018,
        10,
    )
    lamp = [rounded_block((0.0165, 0.0075, 0.0085), 0.0025, (0, 0.0215, 0.0045))]
    return [
        Part(join(_housing(0.034, 0.0125, front, 0.0135, 0.004), *lamp), ANODISED),
        Part(
            rounded_block((0.0315, 0.0085, 0.0005), 0.0084, (0, 0, front - 0.0004), 5),
            GLASS,
        ),
        Part(join(*lenses), LENS),
        Part(join(*rims), BARREL),
        Part(folded(holder, -0.015, 0.015, 0.002), COATED),
        Part(
            join(
                *(
                    put(washer(0.0045, 0.0006), (x, 0.0215, -0.0040), (0, 0, -1))
                    for x in (-0.009, 0, 0.009)
                )
            ),
            LED,
        ),
        Part(join(*screws), STEEL),
        Part(lead, CABLE),
    ]


def arm_paints(link, index):
    """Keep dark actuator collars distinct from the coloured link shells."""
    name = link.removeprefix("j2n7s300_link_")
    shell = ARM_PAINTS[index]
    if name.startswith("finger_tip"):
        shell = ANODISED
    elif name.startswith("finger") or name in {"1", "5"}:
        shell = SHELL
    if name in {"2", "3"}:
        return {"material_DefaultMaterial": shell, "material_Material_001": COATED}
    return {"material_Material_001": shell, "material_Material_001_1": COATED}


def wrist_adapter() -> Model:
    """Saddle on the back of link 7, meeting the stereo mount along its tilted flange."""
    shoe = prism(
        [
            (-0.058, -0.084),
            (-0.040, -0.084),
            (-0.040, -0.054),
            (-0.067, -0.054),
            (-0.082, -0.062),
        ],
        -0.014,
        0.014,
    )
    collar = rounded_block((0.006, 0.020, 0.018), 0.003, (-0.043, 0.003, -0.069))
    screws = [
        put(screw(0.0028, 0.0019), (-0.056, y, -0.068), (0, sign, 0))
        for sign, y in ((1, 0.017), (-1, -0.011))
    ]
    cable = pipe(
        [
            (-0.044, 0.018, -0.069),
            (-0.055, 0.024, -0.062),
            (-0.073, 0.024, -0.056),
            (-0.092, 0.024, -0.065),
            (-0.095, 0.024, -0.072),
        ],
        0.0022,
        0.004,
    )
    return [
        Part(moved(shoe, (0, 0.003, 0), roll=math.pi / 2), ANODISED),
        Part(collar, COATED),
        Part(join(*screws), STEEL),
        Part(cable, CABLE),
    ]
