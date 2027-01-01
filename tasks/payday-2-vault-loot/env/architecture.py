"""Meridian night branch. Structure, joinery, public counters and private vault."""

from math import pi

import numpy as np

from env.equipment import WEST, X, release_housing
from env.layout import CEILING, DIVIDER, HALF, SHUTTER_X, tables, walls
from env.materials import (
    AMBER,
    BLACK,
    BRASS,
    CARBON,
    CEMENT,
    CHROME,
    DARK,
    FACING_WEST,
    FLOOR,
    GLASS,
    INK,
    LAMP,
    LED,
    LENS,
    ONYX,
    PAPER,
    PLASTER,
    RUBBER,
    SATIN,
    STEEL,
    STONE,
    WALNUT,
    WHITE,
    YELLOW,
    Parts,
)
from env.paint import paint
from env.stuff import real

TRAVERTINE = real("marble_01", "bea98c", rough=0.42, wide=2.5, coat=0.24, bump=0.23)
VEIN = real("marble_tiles", "87918a", rough=0.34, wide=2.4, bump=0.32)
REVEAL = paint("5d5143", rough=0.47, metal=0.68)
PORTLAND = real("concrete_floor_02", "666b6e", rough=0.61, wide=1.45, bump=0.42)
GILT = paint("e1bd77", rough=0.28, metal=0.75, glow=0.13)
COVE = paint("ffe0af", glow=2.8)
SCREEN = paint("27657c", rough=0.25, glow=0.42, coat=0.48)


def finishes(l):
    p = Parts()
    m = l["mirror"]
    # A 3.5 mm finish meets the nominal wheel tread above the USD's ground guide.
    p.box(CEMENT, (2.0, 0, -0.048), (2.002, HALF, 0.0515))
    p.box(PORTLAND, (13.60, 0, -0.048), (2.2, HALF, 0.0515))
    p.box(FLOOR, (7.70, 0, -0.048), (3.70, HALF, 0.0515))
    p.box(PORTLAND, (6.78, -2.93 * m, 0.001), (2.80, 0.869, 0.003))
    for x in np.arange(4.31, 11.27, 0.884):
        p.box(REVEAL, (x, 0.92 * m, 0.0036), (0.0014, 2.86, 0.00008))
    for y in np.arange(-1.62, 3.7, 0.884):
        p.box(REVEAL, (7.70, y * m, 0.0036), (3.70, 0.0014, 0.00008))
    # Brass insets are flush with the marble. Contrast band at the vault threshold.
    for y in (-1.78, -0.55, 2.24):
        p.box(ONYX, (7.70, m * y, 0.0038), (3.70, 0.068, 0.00025))
        for dy in (-0.072, 0.072):
            p.box(BRASS, (7.70, m * y + dy, 0.00385), (3.70, 0.004, 0.00024))
    for x in (4.03, 11.27):
        p.box(BRASS, (x, m * 0.76, 0.004), (0.014, 2.65, 0.0005))
    for y in np.arange(-3.1, 3.5, 0.74):
        p.box(DARK, (13.5, y, 0.0037), (2.0, 0.001, 0.0002))
    for x in np.arange(11.55, 15.65, 0.74):
        p.box(DARK, (x, 0, 0.0038), (0.001, 3.80, 0.00022))
    # Inlaid floor registration marks at the five taught arm docking positions.
    for j, (x, y, _) in enumerate(l["pick_stands"]):
        p.box(YELLOW, (x + 0.29, y, 0.0042), (0.257, 0.005, 0.00025))
        for s in (-1, 1):
            p.box(YELLOW, (x + 0.55, y + s * 0.08, 0.0042), (0.006, 0.041, 0.00025))
        p.label(f"P 0{j + 1}", (x + 0.35, y - 0.078, 0.0046), 0.065, PAPER, yaw=-pi / 2, roll=-pi / 2)
    a, _lo, _hi, bx = DIVIDER
    for y in (-2.233, -3.63):
        p.box(YELLOW, ((a + bx) / 2, y * m, 0.005), ((bx - a) / 2, 0.024, 0.0008))
    for side in (-1, 1):
        for j in range(7):
            p.box(
                YELLOW,
                ((a + bx) / 2 + side * (2.4 - j * 0.17), -2.93 * m, 0.005),
                (0.041, 0.16, 0.0007),
                yaw=-0.34 * side,
            )
    p.label(
        "S E R V I C E     0 2",
        ((a + bx) / 2, -2.93 * m, 0.0055),
        0.181,
        PAPER,
        yaw=0 if m == 1 else pi,
        roll=-pi / 2,
    )
    p.box(PLASTER, (7.90, 0, CEILING + 0.07), (7.90, HALF, 0.07))
    for x in np.arange(4.15, 11.45, 1.43):
        p.box(WALNUT, (x, m * 0.91, 3.741), (0.051, 2.85, 0.061))
        for sign in (-1, 1):
            p.box(BRASS, (x + 0.042 * sign, m * 0.91, 3.678), (0.004, 2.84, 0.004))
    for y in (-1.83, 0.99, 3.24):
        p.box(PLASTER, (7.70, y * m, 3.645), (3.70, 0.133, 0.153))
        p.box(REVEAL, (7.70, y * m, 3.484), (3.70, 0.126, 0.016))
        p.box(COVE, (7.70, y * m, 3.460), (3.70, 0.034, 0.009))
    p.box(ONYX, (7.70, -1.974 * m, 3.635), (3.70, 0.011, 0.155))
    for h in (3.497, 3.772):
        p.box(BRASS, (7.70, -1.988 * m, h), (3.7, 0.003, 0.005))
    p.label(
        "M E R I D I A N    B A N K",
        (7.70, -1.99 * m, 3.63),
        0.158,
        paint("fce2ae", glow=0.62, rough=0.36, metal=0.42),
        yaw=0 if m == 1 else pi,
    )
    for dx in (-1.98, 1.98):
        p.box(BRASS, (7.70 + dx, -1.99 * m, 3.635), (0.45, 0.007, 0.006))
    p.box(ONYX, (7.71, -3.78 * m, 4.23), (3.78, 0.098, 0.352))
    p.box(BRASS, (7.71, -3.885 * m, 3.915), (3.78, 0.009, 0.018))
    for z in (3.665, 3.811):
        p.box(REVEAL, (2.0, -3.72 * m, z), (2.0, 0.06, 0.065))
    # Ceiling diffusers and return vents.
    for x in (4.86, 6.28, 7.72, 9.16, 10.59):
        for y in (-1.10, 1.74):
            p.disc(DARK, (x, y * m, 3.785), 0.145, 0.015)
            p.disc(BRASS, (x, y * m, 3.766), 0.125, 0.009)
            p.disc(LAMP, (x, y * m, 3.754), 0.108, 0.004)
        p.box(SATIN, (x, m * 0.12, 3.777), (0.44, 0.158, 0.022))
        for j in range(10):
            p.box(DARK, (x, m * 0.12 + 0.027 * (j - 4.5), 3.751), (0.414, 0.006, 0.006))
    return p.done()


def frontage(l):
    return _windows(-l["mirror"])


def curtain_wall(l):
    return _windows(l["mirror"])


def _windows(s):
    p = Parts()
    for i in range(6):
        x0, x1 = 4.0 + i * 7.4 / 6, 4.0 + (i + 1) * 7.4 / 6
        p.box(GLASS, ((x0 + x1) / 2, s * 3.79, 1.914), ((x1 - x0) / 2 - 0.007, 0.007, 1.87))
        p.box(DARK, (x0, s * 3.77, 1.9), (0.026, 0.047, 1.9))
        p.box(BRASS, (x0, s * 3.719, 1.9), (0.005, 0.005, 1.9))
    for z in (0.086, 2.965, 3.74):
        p.box(DARK, (7.7, s * 3.768, z), (3.70, 0.044, 0.036))
    p.box(ONYX, (7.70, s * 3.752, 0.108), (3.70, 0.048, 0.108))
    return p.done()


def column(w, index, mirror):
    p = Parts()
    half = w / 2
    p.box(STONE, (0, 0, 1.90), (half - 0.028, half - 0.028, 1.90), 0.034)
    for z, h, mat, gap in [
        (0.083, 0.080, ONYX, 0.0),
        (0.172, 0.012, BRASS, 0.006),
        (0.206, 0.022, VEIN, 0.012),
        (3.51, 0.012, BRASS, 0.014),
        (3.56, 0.036, STONE, 0.005),
        (3.69, 0.103, ONYX, 0),
    ]:
        p.box(mat, (0, 0, z), (half - gap, half - gap, h), 0.015)
    for s in (-1, 1):
        for j in range(12):
            t = (j - 5.5) * (w - 0.18) / 12
            for x, y in ((t, s * (half - 0.029)), (s * (half - 0.029), t)):
                p.disc(STONE, (x, y, 1.861), 0.021, 1.626, 16)
        for t in (-1, 1):
            p.box(BRASS, (t * (half - 0.077), s * (half - 0.027), 1.861), (0.008, 0.006, 1.624))
        p.box(STONE, (0, s * (half - 0.011), 1.877), (half - 0.085, 0.012, 0.018))
    # Inset wayfinding plates stay flush with the outer square of the collider.
    plaque = Parts()
    plaque.box(BRASS, (0, 0, 0), (0.376, 0.003, 0.206), 0.003)
    plaque.box(ONYX, (0, -0.0035, 0), (0.364, 0.001, 0.194))
    plaque.label(("D E P O S I T S", "M E R I D I A N", "P R I V A T E")[index], (0, -0.005, 0.026), 0.058, GILT)
    plaque.label(("B A Y   0 1", "B A N K", "V A U L T")[index], (0, -0.005, -0.086), 0.037, PAPER)
    plaque.box(GILT, (0, -0.005, 0.126), (0.072, 0.0004, 0.003))
    p.put(plaque.done(), (0, -mirror * (half - 0.006), 2.143), 0 if mirror == 1 else pi)
    return p.done()


def workstation():
    p = Parts()
    # Screen backs facing the public, with vents, foot, hinge and badge.
    p.box(DARK, (0, 0, 0.014), (0.14, 0.095, 0.009), 0.009)
    p.box(SATIN, (0, 0.027, 0.114), (0.038, 0.022, 0.10), 0.005)
    p.box(CARBON, (0, -0.018, 0.257), (0.223, 0.024, 0.141), 0.011, roll=-0.09)
    p.box(LENS, (0, 0.007, 0.254), (0.212, 0.003, 0.122), roll=-0.09)
    for j in range(15):
        p.box(BLACK, ((j - 7) * 0.018, -0.0355, 0.353), (0.003, 0.002, 0.021), roll=-0.09)
    p.box(BLACK, (0, -0.047, 0.228), (0.074, 0.009, 0.050), 0.008)
    p.label("M  /  B", (0, -0.057, 0.231), 0.021, SATIN)
    p.line(BLACK, [(0, -0.042, 0.20), (-0.036, -0.056, 0.099), (-0.021, 0.017, 0.012)], 0.006, 0.033)
    return p.done()


def teller(l):
    m = l["mirror"]
    p = Parts()
    p.box(ONYX, (0, 0, 0.105), (2.82, 0.344, 0.104))
    p.box(WALNUT, (0, 0, 0.569), (2.846, 0.347, 0.383))
    for x in np.arange(-2.78, 2.81, 0.042):
        p.box(WALNUT, (x, -0.351, 0.556), (0.0155, 0.016, 0.365))
    for z in (0.19, 0.932):
        p.box(BRASS, (0, -0.365, z), (2.846, 0.008, 0.011))
    p.box(COVE, (0, -0.353, 0.171), (2.79, 0.012, 0.008))
    p.box(ONYX, (0, 0, 0.991), (2.86, 0.375, 0.034), 0.025)
    for i in range(4):
        x = (i - 1.5) * 1.39
        p.put(workstation(), (x, 0.131, 1.025))
        p.label(f"0{i + 1}", (x, -0.317, 2.512), 0.080, GILT)
        p.box(GLASS, (x, -0.096, 1.77), (0.678, 0.008, 0.636))
        p.box(STEEL, (x, -0.1, 1.028), (0.207, 0.118, 0.004))
        p.box(DARK, (x, -0.1, 1.033), (0.187, 0.103, 0.003))
        p.box(BRASS, (x, -0.093, 1.132), (0.674, 0.012, 0.007))
        p.box(CARBON, (x + 0.437, -0.233, 1.071), (0.066, 0.092, 0.026), 0.013, roll=0.17)
        p.box(SCREEN, (x + 0.437, -0.209, 1.103), (0.052, 0.048, 0.004), roll=0.17)
        for j in range(3):
            for k in range(3):
                p.box(WHITE, (x + 0.411 + 0.026 * k, -0.296 + 0.016 * j, 1.090 + 0.003 * j), (0.011, 0.006, 0.004))
        p.disc(BRASS, (x - 0.39, -0.236, 1.042), 0.044, 0.014)
        p.line(DARK, [(x - 0.39, -0.236, 1.052), (x - 0.39, -0.254, 1.199), (x - 0.39, -0.30, 1.25)], 0.006, 0.022)
        p.globe(BLACK, (x - 0.39, -0.30, 1.25), (0.016, 0.022, 0.015))
    for j in range(5):
        x = (j - 2) * 1.39
        p.box(BRASS, (x, -0.096, 1.72), (0.018, 0.017, 0.70), 0.006)
        p.box(ONYX, (x, -0.355, 0.555), (0.031, 0.020, 0.373))
    p.box(WALNUT, (0, -0.073, 2.496), (2.846, 0.242, 0.093))
    p.box(BRASS, (0, -0.318, 2.423), (2.846, 0.004, 0.011))
    p.box(COVE, (0, -0.23, 2.398), (2.78, 0.012, 0.005))
    p.box(COVE, (0, 0.104, 2.398), (2.78, 0.016, 0.005))
    p.box(INK, (0, 0.546, 2.692), (1.98, 0.021, 0.543))
    p.label("M E R I D I A N    B A N K", (0, 0.522, 2.96), 0.176, GILT, weight="Medium")
    p.label("P R I V A T E    C L I E N T S", (0, 0.522, 2.728), 0.052, PAPER)
    for x in (-1.84, 1.84):
        p.box(BRASS, (x, 0.515, 2.689), (0.003, 0.007, 0.536))
    result = Parts()
    result.put(p.done(), (7.45, m * 2.973, 0), 0 if m == 1 else pi)
    return result.done()


def service(l):
    p = Parts()
    m = l["mirror"]
    # Metal-lined service lane, translucent transom over the armoured divider.
    a, lo, hi, bx = DIVIDER
    p.box(ONYX, ((a + bx) / 2, m * (lo + hi) / 2, 1.035), ((bx - a) / 2, (hi - lo) / 2, 1.035))
    p.box(GLASS, ((a + bx) / 2, m * (lo + hi) / 2, 2.95), ((bx - a) / 2, 0.012, 0.88))
    for x in np.linspace(a, bx, 6):
        p.box(DARK, (x, -1.986 * m, 2.913), (0.017, 0.05, 0.89))
    for z in (0.116, 1.09, 2.058):
        p.box(BRASS, ((a + bx) / 2, m * hi, z), ((bx - a) / 2, 0.008, 0.009))
    for j in range(6):
        x = a + (j + 0.5) * (bx - a) / 6
        p.box(SATIN, (x, m * lo, 1.04), ((bx - a) / 12 - 0.007, 0.007, 1.03))
        for z in (0.135, 1.97):
            p.fastener((x, m * (lo - 0.008), z), (0, -m, 0), 0.010)
    p.box(DARK, ((a + bx) / 2, -2.929 * m, 3.02), ((bx - a) / 2, 0.866, 0.046))
    for x in (4.68, 6.39, 8.34):
        p.box(SATIN, (x, -2.929 * m, 2.946), (0.065, 0.61, 0.037))
        p.box(LED, (x, -2.929 * m, 2.903), (0.045, 0.588, 0.008))
    p.box(DARK, (a, -2.93 * m, 2.545), (0.081, 0.868, 0.422))
    p.box(INK, (a - 0.084, -2.93 * m, 2.386), (0.009, 0.799, 0.215))
    p.label("S E R V I C E   /   0 2", (a - 0.095, -2.93 * m, 2.45), 0.09, PAPER, FACING_WEST)
    p.label("LASER CONTROLLED", (a - 0.095, -2.93 * m, 2.30), 0.05, AMBER, FACING_WEST)
    return p.done()


def envelope(l):
    p = Parts()
    for key, b in walls(l):
        if key == "teller" or key == "lockers":
            continue
        if key.startswith("pillar"):
            x, y, w = l["pillars"][int(key[-1])]
            p.put(column(w, int(key[-1]), l["mirror"]), (x, y, 0))
        elif key == "strike":
            p.panel(STEEL, b)
        elif key == "service":
            continue
        else:
            p.panel(
                TRAVERTINE if key in ("jamb_0", "jamb_1", "bay_return", "bay_wing", "alcove", "lintel") else STONE,
                b,
            )
    y = l["door_y"]
    for s in (-1, 1):
        d = y + s * (l["door_width"] / 2 + 0.067)
        p.box(DARK, (11.286, d, 1.302), (0.063, 0.064, 1.302))
        p.box(CHROME, (11.214, d, 1.295), (0.011, 0.044, 1.295))
        for z in np.linspace(0.11, 2.48, 10):
            p.fastener((11.202, d, z), WEST, 0.012, DARK)
    p.box(SATIN, (11.27, y, 2.61), (0.081, 1.045, 0.046))
    p.box(ONYX, (11.243, y, 2.883), (0.061, 1.04, 0.216))
    p.label("V A U L T    0 1", (11.18, y, 2.905), 0.136, GILT, FACING_WEST)
    p.box(COVE, (11.16, y, 2.652), (0.026, 0.927, 0.012))
    p.put(release_housing(), l["pivot"])
    p.box(ONYX, (11.243, l["pivot"][1], 1.296), (0.045, 0.266, 0.076))
    p.label("V A U L T   /   0 1", (11.196, l["pivot"][1], 1.30), 0.035, GILT, FACING_WEST)
    p.box(DARK, (11.63, y, 0.0043), (0.354, 0.917, 0.0012))
    for x in (11.325, 11.49, SHUTTER_X):
        p.box(STEEL, (x, y, 0.006), (0.008, 0.917, 0.001))
    x, y, z = l["camera"]
    p.disc(WHITE, (x, y, (z + 3.80) / 2), 0.027, (3.80 - z) / 2)
    p.disc(DARK, (x, y, 3.757), 0.109, 0.042)
    p.disc(SATIN, (x, y, z + 0.135), 0.083, 0.022)
    return p.done()


def vault(l):
    p = Parts()
    # Below the sliding assembly a lintel keeps the rear parcel shelves visible.
    p.box(DARK, (15.65, 0, 1.893), (0.181, 3.8, 1.893))
    for row in range(10):
        z = 0.326 + 0.287 * row
        for col in range(16):
            y = (col - 7.5) * 0.452
            mat = (SATIN, STEEL, STEEL, SATIN, STEEL)[(row * 11 + col) % 5]
            p.box(mat, (15.454, y, z), (0.045, 0.221, 0.139), 0.005)
            p.box(DARK, (15.407, y, z + 0.073), (0.003, 0.054, 0.021))
            # Number plates repeat the bank column and drawer row.
            p.label(f"{col + 1:02}{row}", (15.403, y, z + 0.073), 0.022, PAPER, FACING_WEST)
            for d in (-0.139, 0.139):
                p.disc(BLACK, (15.402, y + d, z), 0.029, 0.009, 16, X)
                p.disc(BRASS, (15.390, y + d, z), 0.022, 0.009, 16, X)
                p.box(DARK, (15.38, y + d, z), (0.003, 0.002, 0.012))
            p.line(
                CHROME,
                [
                    (15.411, y - 0.058, z - 0.027),
                    (15.369, y - 0.058, z - 0.027),
                    (15.369, y + 0.058, z - 0.027),
                    (15.411, y + 0.058, z - 0.027),
                ],
                0.009,
                0.012,
            )
    p.box(SATIN, (15.46, 0, 3.386), (0.070, 3.74, 0.286))
    p.box(DARK, (15.38, 0, 3.341), (0.028, 1.8, 0.149))
    p.label("S A F E    D E P O S I T    /    1 0 0", (15.35, 0, 3.34), 0.105, CHROME, FACING_WEST)
    for s in (-1, 1):
        p.box(DARK, (13.475, s * 3.788, 1.9), (2.005, 0.012, 1.90))
        for i in range(5):
            x = 11.9 + 0.78 * i
            p.box(SATIN, (x, s * 3.76, 1.89), (0.383, 0.026, 1.89))
            for z in (0.136, 1.18, 2.53, 3.653):
                for dx in (-0.334, 0.334):
                    p.fastener((x + dx, s * 3.733, z), (0, -s, 0), 0.015)
        for z in (0.18, 1.05, 2.722):
            p.box(DARK, (13.46, s * 3.712, z), (1.98, 0.042, 0.063))
            p.box(STEEL, (13.46, s * 3.668, z), (1.98, 0.013, 0.034))
    p.box(DARK, (13.573, 0, 3.751), (2.072, 3.781, 0.047))
    for x in np.linspace(11.7, 15.10, 6):
        p.box(SATIN, (x, 0, 3.679), (0.048, 3.77, 0.073))
    for x in (12.48, 14.28):
        for y in (-1.90, 0, 1.90):
            p.box(BLACK, (x, y, 3.584), (0.227, 0.602, 0.064), 0.022)
            p.box(SATIN, (x, y, 3.53), (0.203, 0.58, 0.025), 0.01)
            for dx in (-0.086, 0.086):
                p.box(LAMP, (x + dx, y, 3.497), (0.062, 0.544, 0.012), 0.009)
            for dy in np.arange(-0.51, 0.52, 0.17):
                p.line(
                    DARK,
                    [
                        (x - 0.203, y + dy, 3.532),
                        (x - 0.201, y + dy, 3.472),
                        (x + 0.201, y + dy, 3.472),
                        (x + 0.203, y + dy, 3.532),
                    ],
                    0.004,
                    0.016,
                )
        p.box(SATIN, (13.47, s * 3.69, 2.62), (1.79, 0.036, 0.077), 0.012)
        p.box(LED, (13.47, s * 3.65, 2.62), (1.74, 0.006, 0.045))
    p.box(SATIN, (11.55, 0, 2.96), (0.045, 3.47, 0.112), 0.012)
    p.box(LAMP, (11.603, 0, 2.96), (0.01, 3.40, 0.065))
    for i, (a, b, _, c, d, z) in enumerate(tables(l)):
        x, y = (a + c) / 2, (b + d) / 2
        p.box(STEEL, (x, y, z - 0.0225), ((c - a) / 2, (d - b) / 2, 0.0225), 0.022)
        p.box(CHROME, (x, y, z - 0.008), ((c - a) / 2 + 0.001, (d - b) / 2 + 0.001, 0.006), 0.018)
        p.box(DARK, (x, y, z - 0.059), ((c - a) / 2 - 0.032, (d - b) / 2 - 0.032, 0.014), 0.016)
        width = (c - a) / 2 - 0.053
        for sx in (-1, 1):
            for sy in (-1, 1):
                lx, ly = x + sx * width, y + sy * ((d - b) / 2 - 0.053)
                p.box(SATIN, (lx, ly, 0.309), (0.024, 0.024, 0.282), 0.004)
                p.disc(RUBBER, (lx, ly, 0.02), 0.035, 0.017)
                p.box(DARK, (lx, ly, 0.553), (0.028, 0.028, 0.025), 0.005)
                p.fastener((lx + sx * 0.029, ly, 0.554), (sx, 0, 0), 0.008)
        p.box(SATIN, (x, y, 0.171), (width, (d - b) / 2 - 0.054, 0.014), 0.011)
        p.box(BLACK, (a - 0.002, y, z - 0.026), (0.002, 0.101, 0.013))
        p.label(f"M E R I D I A N   /   0{i + 1}", (a - 0.0045, y, z - 0.026), 0.011, PAPER, FACING_WEST)
    return p.done()
