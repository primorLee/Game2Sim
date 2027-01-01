"""Concrete loading canopy and an original high-roof panel van with open barn doors."""

from math import pi

import numpy as np

from env.equipment import Y
from env.fixtures import DECK_Z
from env.layout import BAY_X, DECK_HALF
from env.materials import (
    BLACK,
    CARBON,
    CEMENT,
    CHROME,
    DARK,
    LED,
    LENS,
    PAPER,
    RED,
    RUBBER,
    SATIN,
    STEEL,
    WHITE,
    YELLOW,
    Parts,
)
from env.paint import paint
from env.stuff import real

BODY = real("Plastic010", "e0e1dc", rough=0.28, coat=0.78, wide=0.86, bump=0.10)
LINER = real("Metal009", "a5acb1", rough=0.54, metal=0.41, wide=1.20, bump=0.26)
LIGHT_RED = paint("b91c15", rough=0.26, coat=0.72, glow=0.22)
TYRE = real("leather_white", "1e2123", rough=0.79, wide=0.26, bump=0.5)


def wheel():
    p = Parts()
    p.lathe(
        TYRE,
        [
            (0.195, -0.108),
            (0.29, -0.108),
            (0.327, -0.085),
            (0.338, -0.064),
            (0.338, 0.072),
            (0.323, 0.087),
            (0.283, 0.107),
            (0.22, 0.107),
            (0.18, 0.063),
        ],
        axis=Y,
    )
    for s in (-1, 1):
        p.rim(RUBBER, (0, s * 0.103, 0), 0.262, 0.005, axis=Y)
        p.disc(SATIN, (0, s * 0.078, 0), 0.209, 0.013, axis=Y)
        p.rim(CHROME, (0, s * 0.092, 0), 0.185, 0.012, axis=Y)
        p.disc(DARK, (0, s * 0.101, 0), 0.065, 0.017, axis=Y)
        for a in np.arange(12) * pi / 6:
            p.disc(BLACK, (0.136 * np.cos(a), s * 0.094, 0.136 * np.sin(a)), 0.024, 0.007, 16, Y)
    return p.done()


def barn_door(s):
    # Local rear face, hingeline at y = 0. Doors park against the sides.
    p = Parts()
    p.box(BODY, (0, 0.467, 1.489), (0.042, 0.465, 0.891), 0.036)
    p.box(LINER, (0.042, 0.464, 1.478), (0.006, 0.412, 0.808), 0.005)
    for z in (0.811, 1.682):
        p.box(CARBON, (0.051, 0.461, z), (0.008, 0.366, 0.124))
    p.line(
        DARK, [(0.060, 0.327, 1.13), (0.093, 0.327, 1.13), (0.093, 0.512, 1.13), (0.06, 0.512, 1.13)], 0.017, 0.024
    )
    if s < 0:
        # The outside handles face outboard when both doors fold against the van.
        folded = Parts()
        folded.put(p.done(), (0, 0, 0), yaw=pi)
        return folded.done()
    return p.done()


def panel_van(l):
    p = Parts()
    # Origin at the rear lip, +X out of the van, open deck uphill of the bumper.
    p.box(DARK, (-2.43, 0, 0.476), (2.386, 0.909, 0.075), 0.064)
    p.box(RUBBER, (-0.005, 0, 0.441), (0.053, 1.012, 0.083), 0.047)
    p.box(SATIN, (-0.002, 0, 0.539), (0.042, 0.95, 0.014), 0.008)
    p.box(DARK, (-1.70, 0, DECK_Z - 0.036), (1.70, DECK_HALF, 0.036), 0.022)
    for y in np.arange(-0.815, 0.855, 0.07):
        p.box(CARBON, (-1.605, y, 0.599), (1.559, 0.011, 0.0015))
    for i in range(6):
        p.box(YELLOW, (-0.236, (i - 2.5) * 0.31, 0.6007), (0.166, 0.005, 0.0003))
    p.box(YELLOW, (-0.444, 0, 0.6007), (0.005, 0.778, 0.0003))
    p.box(CHROME, (-0.022, 0, 0.589), (0.022, 0.876, 0.011))
    p.box(LINER, (-3.21, 0, 1.5), (0.052, 0.966, 0.928))
    for y in np.arange(-0.76, 0.83, 0.19):
        p.box(STEEL, (-3.154, y, 1.52), (0.012, 0.023, 0.74), 0.008)
    p.box(BODY, (-1.65, 0, 2.455), (1.68, 0.976, 0.076), 0.069)
    p.box(BODY, (-3.884, 0, 2.181), (0.655, 0.975, 0.096), 0.075)
    p.box(BODY, (-4.251, 0, 0.888), (0.878, 0.964, 0.355), 0.083)
    p.box(LENS, (-4.235, 0, 1.665), (0.38, 0.949, 0.41), 0.064, lean=0.24)
    for s in (-1, 1):
        p.box(BODY, (-1.668, s * 0.941, 1.509), (1.667, 0.064, 0.938), 0.051)
        p.box(RUBBER, (-0.009, s * 0.882, 1.494), (0.012, 0.017, 0.897), 0.009)
        p.box(BODY, (-0.008, s * 0.949, 1.508), (0.038, 0.063, 0.923), 0.024)
        p.box(CARBON, (0.021, s * 0.968, 1.176), (0.014, 0.046, 0.356), 0.011)
        for z, h, paint_ in (
            (0.953, 0.093, LIGHT_RED),
            (1.107, 0.048, WHITE),
            (1.272, 0.099, LIGHT_RED),
            (1.437, 0.051, RED),
        ):
            p.box(paint_, (0.038, s * 0.968, z), (0.008, 0.038, h), 0.006)
        p.box(RED, (0.048, s * 0.825, 0.43), (0.003, 0.09, 0.018))
        p.put(barn_door(s), (-0.018, s * 1.090, 0), s * (pi / 2 - 0.357))
        for z in (0.767, 1.997):
            p.box(DARK, (0.017, s * 1.022, z), (0.034, 0.067, 0.044), 0.008)
            p.disc(CHROME, (0.018, s * 1.068, z), 0.019, 0.054)
        for x in (-0.91, -4.194):
            p.put(wheel(), (x, s * 0.90, 0.336))
        p.box(CARBON, (-1.77, s * 1.008, 0.751), (1.44, 0.014, 0.072))
        p.box(BODY, (-0.964, s * 0.77, 0.70), (0.382, 0.102, 0.116), 0.076)
        for z in (0.891, 1.431, 2.24):
            p.box(STEEL, (-1.68, s * 0.864, z), (1.43, 0.016, 0.035))
            for x in np.linspace(-3.04, -0.33, 13):
                p.box(BLACK, (x, s * 0.845, z), (0.026, 0.004, 0.010))
        for x in np.linspace(-2.86, -0.26, 6):
            p.box(WHITE, (x, s * 0.865, 1.56), (0.027, 0.018, 0.79))
    p.box(BLACK, (0.034, 0, 2.441), (0.01, 0.28, 0.03))
    p.box(LIGHT_RED, (0.047, 0, 2.445), (0.004, 0.242, 0.018))
    p.box(BLACK, (0.052, 0, 0.420), (0.006, 0.237, 0.06))
    p.label("M B   2 0 4", (0.060, 0, 0.422), 0.057, PAPER, pi / 2)
    for x in (-0.445, -1.32, -2.21, -2.86):
        p.box(WHITE, (x, 0, 2.36), (0.041, 0.878, 0.043), 0.01)
        p.box(LED, (x, 0, 2.309), (0.032, 0.368, 0.008))
    van = Parts()
    van.put(p.done(), (BAY_X, l["van_y"], 0))
    return van.done()


def loading(l):
    p = Parts()
    m = l["mirror"]
    p.box(CEMENT, (-2.77, -0.67 * m, -0.065), (2.77, 4.47, 0.0685))
    p.box(CEMENT, (2, -4.47 * m, -0.065), (2, 0.67, 0.0685))
    p.box(CEMENT, (4.887, -5.936 * m, -0.056), (10.430, 2.135, 0.057))
    for j in range(11):
        x = 4.1 + j * 0.192
        p.box(DARK, (x, -3.921 * m, 0.002), (0.089, 0.092, 0.001))
        for i in range(5):
            p.box(SATIN, (x + (i - 2) * 0.036, -3.921 * m, 0.0033), (0.005, 0.083, 0.0003))
    for x in (-5.35, -2.73, -0.05):
        p.box(DARK, (x, -0.67 * m, 0.0036), (0.003, 4.47, 0.0001))
    for i in range(36):
        p.box(DARK, (-0.255, -4.96 * m + 0.136 * m * i, 0.004), (0.064, 0.029, 0.0002))
    x, y = l["escape"]
    for s in (-1, 1):
        p.box(YELLOW, (1.904, y + s * 1.33, 0.0047), (1.904, 0.043, 0.001))
        p.box(YELLOW, (x + s * 0.613, y, 0.0049), (0.023, 0.541, 0.001))
        p.box(YELLOW, (x, y + s * 0.523, 0.005), (0.611, 0.024, 0.001))
    for i in range(8):
        p.box(YELLOW, (x - 0.462 + 0.132 * i, y - 0.692 * m, 0.005), (0.037, 0.098, 0.001), yaw=0.393)
    p.label("LOAD  ONLY", (x, y + 0.754 * m, 0.0065), 0.13, PAPER, yaw=-m * pi / 2, roll=-pi / 2)
    for x in (0.30, 2.15, 3.76):
        p.box(DARK, (x, 0, 3.624), (0.066, 3.79, 0.14))
        for y in (-2.09, 0.46, 2.83):
            p.box(SATIN, (x, y, 3.448), (0.083, 0.654, 0.042), 0.026)
            p.box(LED, (x, y, 3.394), (0.067, 0.622, 0.012))
    p.box(CEMENT, (2.05, 3.774 * m, 1.9), (2.06, 0.026, 1.90))
    for x in (0.22, 1.45, 2.68, 3.91):
        p.box(DARK, (x, 3.69 * m, 1.90), (0.056, 0.07, 1.90))
    for j in range(2):
        x = 1.45 + 0.615 + j * 1.23
        p.box(CARBON, (x, 3.727 * m, 2.11), (0.56, 0.019, 0.336), 0.008)
        p.label(
            ("L O A D I N G", " B A Y   0 1")[j],
            (x, 3.700 * m, 2.115),
            0.138,
            PAPER if j == 0 else YELLOW,
            yaw=0 if m == 1 else pi,
        )
    for x in (1.73, 2.29):
        p.box(YELLOW, (x, 3.727 * m, 1.50), (0.21, 0.019, 0.14))
        for j in range(4):
            p.box(BLACK, (x + 0.09 * (j - 1.5), 3.705 * m, 1.50), (0.023, 0.003, 0.129), lean=0.29)
    p.box(STEEL, (3.43, 3.681 * m, 1.319), (0.209, 0.064, 0.286), 0.014)
    p.disc(RED, (3.43, 3.59 * m, 1.31), 0.047, 0.034, axis=Y)
    for y in (0.245, 3.43):
        p.disc(DARK, (1.14, m * y, 0.045), 0.153, 0.043)
        p.disc(YELLOW, (1.14, m * y, 0.503), 0.082, 0.486)
        for h in (0.60, 0.773):
            p.disc(BLACK, (1.14, m * y, h), 0.083, 0.046)
    return p.done()
