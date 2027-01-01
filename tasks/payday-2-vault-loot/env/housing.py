"""Chassis and sensor housings adapted from Game2Sim repo-arctic-station (Apache-2.0)."""

from __future__ import annotations

import math

import numpy as np

from env.cameras import EYE
from env.hardware import (
    bent,
    folded,
    hanging,
    pipe,
    put,
    screw,
    slotted,
    swept,
    washer,
)
from env.paint import paint
from env.shapes import (
    Mesh,
    Model,
    Part,
    block,
    join,
    moved,
    prism,
    rounded_block,
    tube,
    turned,
)
from env.stuff import real

COATED = real("leather_white", "232527", rough=0.45, wide=0.14, bump=0.5)  # and black
PROFILE, ANODISED = (
    real("Metal009", "a9acae", rough=0.42, wide=0.16, bump=0.5),
    real("Metal009", "303336", rough=0.42, metal=0.6, wide=0.16, bump=0.5),
)  # aluminium
STEEL, BARREL = (
    real("Metal063", "a3a5a7", rough=0.3),
    paint("5a5d60", rough=0.35, metal=0.8),
)
ARM_PAINTS = {  # the arm as it comes is as clean as a drawing. By the names of its own paints
    "PlasticWhite": real("Plastic010", "c8c8c3", rough=0.36),
    "PlasticGray": real("Plastic010", "4c4a46", rough=0.42),
    "RubberWhite": real("Plastic010", "9b9993", rough=0.5),
}
RUBBER, PLASTIC, CABLE = (
    real("leather_white", "19191a", wide=0.1, rough=0.7, bump=0.6),
    real("Plastic010", "18191b"),
    paint("111112", rough=0.55),
)
GLASS, LENS, REFLECTOR = (
    paint("060708", rough=0.05, coat=1.0),
    paint("0d0b16", rough=0.02, coat=1.0),
    paint("d8d8d6", rough=0.15, metal=1.0),
)
LED = paint("f2e6b8", rough=0.3, glow=0.6)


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
        line = bent([(0, a), (y, a), (y, b), (-y, b), (-y, a), (0, a)], (0.0025, soft, soft, 0.0025), 5)[:-1]
        rings.append(np.column_stack([np.full(len(line), x), line]))
    return swept(rings)


def _eye(radius: float, x: float, y: float, front: float) -> tuple[Mesh, Mesh]:
    """A lens that looks along -z, and the ring around it."""
    lens = turned([(0, 0), (radius, 0), (0.86 * radius, 0.0005), (0.5 * radius, 0.0009), (0, 0.001)], 24)
    rim = turned([(radius, 0), (1.22 * radius, 0), (1.18 * radius, 0.0005), (radius, 0.0007)], 24)
    return put(lens, (x, y, front), (0, 0, -1)), put(rim, (x, y, front), (0, 0, -1))


def head_model() -> Model:
    """The turning head, seen from its camera: right, up and backwards. A stereo camera with a lamp on it.
    Nothing of it is a centimetre or more in front of the lens, where the camera would see it."""
    lenses, rims = zip(
        *(_eye(r, x, 0, -0.0083) for r, x in ((0.0070, -0.060), (0.0070, 0.060), (0.0062, 0), (0.0034, 0.028)))
    )
    fins = [block((0.0007, 0.0125, 0.0025), (x, 0, 0.0232)) for x in np.linspace(-0.054, 0.054, 25)]
    screws = [
        put(screw(0.0022, 0.001, 10), (x, y, 0.0206), (0, 0, 1)) for x in (-0.066, 0.066) for y in (-0.008, 0.008)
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
    cups = [(0.0125 * math.cos(a), up + 0.0125 * math.sin(a), 0.0038) for a in np.radians((45, 135, 225, 315))]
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
    knobs = [put(screw(0.0062, 0.005), (side * (radius + 0.0031), up, 0.018), (side, 0, 0)) for side in (1, -1)]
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
            join(_housing(0.076, 0.0205, -0.0075, 0.0215, 0.0145), *fins, moved(turned(body, 40), (0, up, 0))),
            ANODISED,
        ),
        Part(rounded_block((0.0715, 0.0150, 0.0006), 0.0149, (0, 0, -0.0077), 6), GLASS),
        Part(join(*lenses), LENS),
        Part(join(*rims), BARREL),
        Part(put(washer(0.0278, 0.0006), (0, up, 0.0042), (0, 0, -1)), PLASTIC),
        Part(
            join(
                *(
                    put(
                        turned([(0.0045, 0.0), (0.0098, 0.0), (0.0102, 0.0022), (0.0096, 0.0022)], 24),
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
            for r, x in ((0.0042, -0.021), (0.0042, 0.021), (0.0046, 0), (0.0022, 0.0105))
        )
    )
    holder = bent([(-0.0424, -0.034), (-0.0424, 0.0148), (0.022, 0.0148)], 0.004)
    screws = [
        put(screw(0.0030, 0.0022), (x, -0.0414, z), (0, 1, 0)) for x in (-0.009, 0.009) for z in (-0.024, -0.008)
    ]
    screws += [
        put(screw(0.0026, 0.0016), (x, y, 0.0158), (0, 0, 1)) for x in (-0.009, 0.009) for y in (-0.006, 0.006)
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
        Part(rounded_block((0.0315, 0.0085, 0.0005), 0.0084, (0, 0, front - 0.0004), 5), GLASS),
        Part(join(*lenses), LENS),
        Part(join(*rims), BARREL),
        Part(folded(holder, -0.015, 0.015, 0.002), COATED),
        Part(
            join(*(put(washer(0.0045, 0.0006), (x, 0.0215, -0.0040), (0, 0, -1)) for x in (-0.009, 0, 0.009))), LED
        ),
        Part(join(*screws), STEEL),
        Part(lead, CABLE),
    ]


def wrist_adapter() -> Model:
    """Bolt the inclined stereo bracket against the flat side of the hand, in hand coordinates."""
    seat = prism(
        [
            (-0.027, 0.008),
            (-0.025, 0.008),
            (-0.025, 0.032),
            (-0.038, 0.032),
            (-0.041, 0.027),
            (-0.066, 0.011),
            (-0.066, 0.007),
        ],
        -0.0155,
        0.0155,
    )
    collar = rounded_block((0.006, 0.022, 0.017), 0.003, (-0.028, 0.0, 0.019))
    cable = pipe(
        [
            (-0.076, -0.017, 0.001),
            (-0.065, -0.016, 0.001),
            (-0.042, -0.016, 0.005),
            (-0.041, -0.016, 0.012),
            (-0.027, -0.016, 0.012),
        ],
        0.0022,
        0.004,
    )
    return [Part(moved(seat, roll=math.pi / 2), ANODISED), Part(collar, COATED), Part(cable, CABLE)]


def mast():
    """Offset stereo mast and cable duct bolted to the Ridgeback top deck."""
    from env.materials import Parts

    p = Parts()
    x, y, z = EYE
    p.box(ANODISED, (x, y, 0.289), (0.077, 0.073, 0.009), 0.01)
    for a in (-1, 1):
        for b in (-1, 1):
            p.fastener((x + 0.056 * a, y + 0.056 * b, 0.298), (0, 0, 1), 0.006)
    p.add(PROFILE, moved(prism(slotted(0.025, (0.0,)), 0.298, z - 0.065), (x, y, 0)))
    p.line(CABLE, [(x - 0.027, y, 0.303), (x - 0.027, y, z - 0.035), (x - 0.016, y, z - 0.01)], 0.005, 0.012)
    for h in (0.32, 0.72, 1.10, z - 0.086):
        p.box(ANODISED, (x - 0.003, y, h), (0.032, 0.028, 0.006), 0.005)
    p.disc(ANODISED, (x, y, z - 0.058), 0.032, 0.015)
    p.box(COATED, (x - 0.011, y, z - 0.024), (0.011, 0.021, 0.031), 0.005)
    return p.done()


BASE_PAINTS = {
    "material_black": real("Plastic010", "252831", wide=0.38, rough=0.46, bump=0.14, coat=0.18),
    "material_yellow": real("Plastic010", "f1bc1a", wide=0.25, rough=0.36, bump=0.15, coat=0.48),
    "material_red": paint("f03320", glow=0.72),
    "material_white": paint("f2f5ef", glow=0.55),
}


def deck_hardware():
    """Socket-head screws, service hatch, mounting plates and ID on the steel top."""
    from env.materials import BLACK, DARK, PAPER, SATIN, YELLOW, Parts

    p = Parts()
    for s in (-1, 1):
        for x in (-0.304, -0.145, 0.016, 0.177, 0.323):
            p.fastener((x, s * 0.357, 0.2803), (0, 0, 1), 0.008)
        for y in (-0.242, -0.116, 0.116, 0.242):
            p.fastener((s * 0.417, y, 0.2803), (0, 0, 1), 0.007)
        p.box(BLACK, (0.01, s * 0.397, 0.145), (0.139, 0.001, 0.039))
        p.label("R I D G E B A C K", (0.01, s * 0.3985, 0.149), 0.022, PAPER, 0 if s < 0 else math.pi)
        p.box(YELLOW, (0.01, s * 0.399, 0.126), (0.104, 0.0004, 0.0011))
        for x in (-0.211, 0.211):
            for z in (0.039, 0.185):
                p.fastener((x, s * 0.3967, z), (0, s, 0), 0.006, BLACK)
        for x in (-0.121, 0.136):
            p.fastener((x, s * 0.398, 0.147), (0, s, 0), 0.003, SATIN)
        for x in (-0.219, -0.179):
            p.box(DARK, (x, s * 0.397, 0.113), (0.005, 0.001, 0.032), 0.002)
        for j in range(8):
            p.box(DARK, ((j - 3.5) * 0.025, s * 0.397, 0.066), (0.007, 0.001, 0.012), 0.002, lean=0.49)
        p.box(BLACK, (s * 0.38, 0, 0.281), (0.027, 0.064, 0.001), 0.005)
        p.label("L I D A R", (s * 0.38, 0, 0.283), 0.011, YELLOW, yaw=s * math.pi / 2, roll=-math.pi / 2)
    p.line(
        RUBBER,
        [(-0.151, 0.298, 0.318), (-0.097, 0.249, 0.320), (-0.088, 0.190, 0.304), (-0.107, 0.132, 0.293)],
        0.006,
        0.028,
    )
    p.disc(BLACK, (-0.107, 0.132, 0.289), 0.016, 0.006)
    for x in (-0.32, 0.02):
        p.box(BLACK, (x, -0.22, 0.284), (0.048, 0.026, 0.004), 0.006)
        for j in range(3):
            p.box(YELLOW, (x - 0.027 + 0.027 * j, -0.22, 0.289), (0.006, 0.021, 0.001), yaw=-0.45)
    p.box(DARK, (-0.149, 0.0, 0.281), (0.189, 0.175, 0.001), 0.015)
    p.box(BLACK, (-0.149, 0.0, 0.2822), (0.184, 0.170, 0.0005), 0.010)
    for x in (-0.318, 0.02):
        for y in (-0.155, 0.155):
            p.fastener((x, y, 0.283), (0, 0, 1), 0.0055)
    for i in range(11):
        p.box(DARK, (-0.255 + i * 0.015, -0.069, 0.283), (0.004, 0.046, 0.001))
    p.label("C L E A R P A T H", (-0.18, 0.081, 0.2831), 0.016, SATIN, roll=-math.pi / 2)
    return p.done()
