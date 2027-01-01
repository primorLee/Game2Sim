"""Hand-built visual meshes for the moveable equipment and its mounts."""

from math import cos, pi, sin, tau

import numpy as np

from env.fixtures import GRIP_Z, LEVER_R
from env.materials import (
    AMBER,
    BLACK,
    BRASS,
    CARBON,
    CHROME,
    DARK,
    FACING_WEST,
    GREEN,
    LENS,
    PAPER,
    RED,
    SATIN,
    SIGNAL,
    STEEL,
    WHITE,
    YELLOW,
    Parts,
    bolt_circle,
)
from env.paint import paint
from env.shapes import _skin, tube
from env.stuff import real

X = (1, 0, 0)
Y = (0, 1, 0)
WEST = (-1, 0, 0)
NYLON = real("rough_linen", "383a3b", rough=0.79, wide=0.29, bump=0.75)
GRIP = real("denim_fabric", "596675", rough=0.65, wide=0.09, bump=0.74)
THREAD = paint("dca862", rough=0.70)
SEAM = real("denim_fabric", "525453", rough=0.72, wide=0.12, bump=0.61)
TRIM = real("leather_white", "252628", rough=0.53, wide=0.17, bump=0.52)


def signed_pow(v, power):
    return np.sign(v) * abs(v) ** power


def duffel(index):
    """Sewn canvas, a reinforced webbing handle, zipper rails and tamper tag."""
    p = Parts()
    cloth = real(
        "rough_linen", ("626d59", "546479", "87735e", "48575d", "656958")[index], rough=0.81, wide=0.43, bump=0.88
    )
    n = 96
    a = np.linspace(0, tau, n, endpoint=False)
    u, v = signed_pow(np.cos(a), 0.48), signed_pow(np.sin(a), 0.48)
    phase = index * 1.37
    rows = []
    for h in np.linspace(0, 1, 29):
        w = (1 - abs(2 * h - 1) ** 3.1 * 0.95) ** 0.20
        wrinkles = (
            0.0028 * np.sin(11 * a + phase + 4 * h)
            + 0.0018 * np.sin(27 * a - 6 * h + phase)
            + 0.0014 * np.cos(9 * a + 20 * h)
        ) * sin(pi * h)
        x = (0.188 * w + wrinkles) * u
        y = (0.121 * w + wrinkles) * v
        z = np.full(n, 0.16 * h) + 0.003 * np.cos(8 * a + 3 * h + phase) * h
        rows.append(np.column_stack((x, y, z)))
    p.add(cloth, _skin(np.vstack(rows), len(rows), n))
    p.box(TRIM, (0, 0, 0.008), (0.174, 0.111, 0.008), 0.042)
    for row in (rows[3], rows[21]):
        p.add(TRIM, tube(np.vstack([row, row[0]]), 0.002, 8))
    # Zipper tape, teeth, pullers and a numbered deposit seal on the end pocket.
    p.line(
        NYLON,
        [
            (-0.187, 0, 0.087),
            (-0.166, 0, 0.153),
            (-0.114, 0, 0.159),
            (0.119, 0, 0.159),
            (0.167, 0, 0.150),
            (0.185, 0, 0.089),
        ],
        0.0065,
        0.028,
    )
    for x in np.arange(-0.147, 0.147, 0.005):
        p.box(SATIN, (x, 0, 0.164), (0.0014, 0.0026, 0.0013))
    for s in (-1, 1):
        p.box(DARK, (0.128 * s, 0, 0.164), (0.009, 0.006, 0.003), 0.002)
        p.rim(CHROME, (0.138 * s, 0, 0.166), 0.005, 0.001, 16)
        p.box(TRIM, (s * 0.186, 0, 0.073), (0.007, 0.080, 0.040), 0.006)
        p.box(cloth, (s * 0.192, 0, 0.074), (0.004, 0.075, 0.034), 0.003)
        p.line(BLACK, [(s * 0.197, -0.07, 0.098), (s * 0.197, 0.07, 0.098)], 0.0022)
        p.box(DARK, (s * 0.198, 0.046, 0.091), (0.0018, 0.0045, 0.01))
        for t in (-1, 1):
            # Ribbed straps rise out of the side wall and double back at the grip.
            course = [
                (0.091 * s, t * 0.107, 0.012),
                (0.091 * s, t * 0.122, 0.052),
                (0.091 * s, t * 0.122, 0.112),
                (0.088 * s, t * 0.104, 0.149),
                (0.061 * s, t * 0.021, 0.204),
            ]
            for dx in (-0.009, 0.0, 0.009):
                p.line(NYLON, [(x + dx, y, z) for x, y, z in course], 0.0055, 0.017)
            for dx in (-0.011, 0.011):
                p.line(SEAM, [(x + dx, y + t * 0.004, z) for x, y, z in course], 0.00072, 0.014, 6)
            p.box(TRIM, (s * 0.092, t * 0.124, 0.059), (0.017, 0.003, 0.023), 0.002)
            for d in (-1, 1):
                p.line(
                    SEAM,
                    [
                        (s * 0.092 - 0.013, t * 0.127, 0.059 + d * 0.018),
                        (s * 0.092 + 0.013, t * 0.127, 0.059 - d * 0.018),
                    ],
                    0.0007,
                )
        p.box(TRIM, (s * 0.060, 0, 0.181), (0.009, 0.022, 0.028), 0.006)
        p.box(NYLON, (0, s * 0.124, 0.087), (0.055, 0.0018, 0.022), 0.001)
        p.label("C A S H   /   0" + str(index + 1), (0, s * 0.1264, 0.088), 0.011, PAPER, 0 if s < 0 else pi)
    p.box(GRIP, (0, 0, GRIP_Z), (0.066, 0.027, 0.019), 0.009)
    for x in (-0.057, 0.057):
        p.box(TRIM, (x, 0, GRIP_Z), (0.006, 0.0277, 0.0197), 0.005)
        p.line(THREAD, [(x, -0.019, GRIP_Z + 0.02), (x, 0.019, GRIP_Z + 0.02)], 0.00065)
    for y in (-0.020, 0.020):
        for i in range(16):
            x = -0.049 + i * 0.0062
            p.line(THREAD, [(x, y, GRIP_Z + 0.019), (x + 0.0046, y, GRIP_Z + 0.019)], 0.00058)
    p.box(YELLOW, (-0.198, 0.006, 0.072), (0.001, 0.046, 0.013))
    p.label(f"M D   7 4 0 {index + 1}", (-0.1994, 0.006, 0.072), 0.0095, BLACK, FACING_WEST)
    return p.done()


def release_housing():
    p = Parts()
    p.box(DARK, (0.090, 0, 0.088), (0.036, 0.272, 0.326), 0.015)
    p.box(STEEL, (0.049, 0, 0.088), (0.008, 0.264, 0.318), 0.007)
    p.box(BLACK, (0.039, 0, 0.057), (0.0025, 0.235, 0.218))
    p.box(DARK, (0.036, 0, 0.057), (0.002, 0.23, 0.214))
    p.box(SIGNAL, (0.039, 0, 0.33), (0.003, 0.235, 0.04))
    p.label("VAULT  RELEASE", (0.035, 0, 0.330), 0.038, PAPER, FACING_WEST)
    p.label("M A N U A L    O V E R R I D E", (0.036, 0, -0.192), 0.017, BLACK, FACING_WEST)
    p.disc(SATIN, (0.02, 0, 0), 0.064, 0.017, axis=X)
    for a in np.linspace(-0.88, 0.88, 39):
        y, z = 0.198 * sin(a), 0.198 * cos(a)
        p.disc(PAPER, (0.031, y, z), 0.002, 0.001, 10, X)
    for s, word, tone in [(-1, "OPEN", GREEN), (1, "LOCK", AMBER)]:
        p.label(word, (0.032, s * 0.161, 0.060), 0.021, PAPER, FACING_WEST)
        p.disc(BLACK, (0.033, s * 0.161, 0.012), 0.017, 0.006, axis=X)
        p.disc(LENS, (0.028, s * 0.161, 0.012), 0.011, 0.004, axis=X)
        for z in (-0.203, 0.373):
            p.fastener((0.039, s * 0.249, z), WEST, 0.008)
    return p.done()


def lever():
    p = Parts()
    p.disc(DARK, (0, 0, 0), 0.047, 0.023, axis=X)
    p.disc(CHROME, (-0.023, 0, 0), 0.033, 0.005, axis=X)
    p.disc(BRASS, (-0.032, 0, 0), 0.018, 0.006, 6, X)
    p.box(SATIN, (0, 0, LEVER_R / 2), (0.015, 0.016, LEVER_R / 2), 0.006)
    p.box(DARK, (-0.015, 0, 0.094), (0.001, 0.008, 0.037))
    p.disc(CHROME, (-0.076, 0, LEVER_R), 0.017, 0.091, axis=X)
    p.disc(SIGNAL, (-0.098, 0, LEVER_R), 0.021, 0.062, axis=X)
    for x in (-0.162, -0.036):
        p.disc(BRASS, (x, 0, LEVER_R), 0.022, 0.003, axis=X)
    for x in np.arange(-0.149, -0.047, 0.007):
        p.rim(SIGNAL, (x, 0, LEVER_R), 0.0206, 0.0009, 24, X)
    p.fastener((-0.168, 0, LEVER_R), WEST, 0.009, DARK)
    return p.done()


def door(width, mirror):
    """Sliding laminated safe slab. The front escutcheon and wheel travel with it."""
    p = Parts()
    from env.layout import POCKET

    p.box(SATIN, (0, mirror * POCKET / 2, 1.32), (0.10, (width + POCKET) / 2 + 0.04, 1.32), 0.032)
    for y in np.linspace(width / 2 + 0.02, width / 2 + POCKET - 0.02, 10):
        p.box(STEEL, (-0.103, mirror * y, 1.29), (0.005, 0.029, 1.26))
    p.box(DARK, (-0.112, mirror * (width / 2 + 0.004), 1.29), (0.012, 0.018, 1.26))
    for s in (-1, 1):
        x = 0.102 * s
        p.box(DARK, (x, 0, 1.259), (0.006, width / 2 - 0.034, 1.215))
        p.box(STEEL, (x + 0.008 * s, 0, 1.259), (0.006, width / 2 - 0.048, 1.202))
        for a in (-1, 1):
            p.box(CHROME, (x + 0.016 * s, a * (width / 2 - 0.090), 1.259), (0.011, 0.021, 1.196))
            for z in np.linspace(0.16, 2.364, 11):
                p.disc(SATIN, (x + 0.028 * s, a * (width / 2 - 0.09), z), 0.014, 0.008, 6, X)
    for z in (0.45, 2.02):
        p.box(SATIN, (-0.121, 0, z), (0.011, width / 2 - 0.125, 0.073))
        p.box(DARK, (-0.134, 0, z), (0.007, width / 2 - 0.153, 0.021))
    for i, (radius, h, mat) in enumerate(
        (
            (0.644, 0.023, DARK),
            (0.626, 0.025, CHROME),
            (0.593, 0.03, SATIN),
            (0.532, 0.036, DARK),
            (0.516, 0.039, STEEL),
            (0.428, 0.042, SATIN),
        )
    ):
        p.disc(mat, (-0.116 - h, 0, 1.24), radius, h, 96, X)
    bolt_circle(p, -0.177, 0, 1.24, 0.565, 24, 0.020)
    p.rim(BRASS, (-0.202, 0, 1.24), 0.413, 0.007, 96, X)
    for a in np.linspace(0, tau, 8, endpoint=False):
        p.line(CHROME, [(-0.271, 0, 1.24), (-0.271, 0.317 * cos(a), 1.24 + 0.317 * sin(a))], 0.020, 0, 18)
    p.rim(CHROME, (-0.271, 0, 1.24), 0.314, 0.031, 96, X)
    for x, r, h, mat in [
        (-0.24, 0.113, 0.061, DARK),
        (-0.30, 0.105, 0.015, CHROME),
        (-0.318, 0.083, 0.010, BRASS),
        (-0.33, 0.055, 0.009, SATIN),
    ]:
        p.disc(mat, (x, 0, 1.24), r, h, 48, X)
    bolt_circle(p, -0.33, 0, 1.24, 0.072, 8, 0.007)
    p.box(BLACK, (-0.121, 0, 2.27), (0.012, 0.414, 0.080))
    p.label("S E R I E S    /    8 1 0", (-0.134, 0, 2.27), 0.046, BRASS, FACING_WEST)
    return p.done()


def camera():
    """The optic axis is local +X, pitched 29 degrees below horizontal."""
    p = Parts()
    p.lathe(
        WHITE,
        [
            (0, 0.113),
            (0.129, 0.113),
            (0.155, 0.104),
            (0.16, 0.086),
            (0.157, 0.043),
            (0.143, 0.017),
            (0.12, 0.01),
            (0, 0.01),
        ],
    )
    p.disc(DARK, (0, 0, 0.012), 0.146, 0.011)
    p.globe(LENS, (0, 0, 0.0), (0.14, 0.14, 0.132))
    tilt = 29 * pi / 180
    axis = (cos(tilt), 0, -sin(tilt))
    for r, d, h, mat in [
        (0.076, 0.117, 0.021, BLACK),
        (0.066, 0.141, 0.004, SATIN),
        (0.06, 0.147, 0.004, CARBON),
        (0.037, 0.153, 0.004, LENS),
    ]:
        p.disc(mat, np.multiply(axis, d), r, h, axis=axis)
    p.rim(CHROME, np.multiply(axis, 0.155), 0.039, 0.002, axis=axis)
    for a in np.linspace(0, tau, 14, endpoint=False):
        at = 0.153 * np.array(axis) + 0.05 * np.array((sin(tilt) * sin(a), cos(a), cos(tilt) * sin(a)))
        p.disc(RED if abs(a) < 0.1 else SATIN, at, 0.004, 0.002, 12, axis)
    p.disc(GREEN, (0.159, 0, 0.061), 0.008, 0.003, axis=X)
    return p.done()


def laser_gate(layout):
    p = Parts()
    x, a, b = layout["laser"]
    core = paint("ff0402", glow=8.0)
    halo = paint("ff0503", glow=5, clear=0.93)
    for y, s in ((a, 1), (b, -1)):
        p.box(DARK, (x, y + s * 0.035, 1.08), (0.083, 0.034, 1.08), 0.014)
        p.box(STEEL, (x, y + s * 0.074, 1.08), (0.065, 0.009, 1.06))
        for dx in (-0.073, 0.073):
            p.line(CHROME, [(x + dx, y + s * 0.067, 0.01), (x + dx, y + s * 0.067, 2.118)], 0.005)
        for z in np.arange(0.135, 2.11, 0.269):
            for dy, r, h, mat in [
                (0.091, 0.047, 0.014, DARK),
                (0.114, 0.036, 0.016, SATIN),
                (0.13, 0.032, 0.006, BLACK),
                (0.137, 0.021, 0.004, LENS),
                (0.142, 0.008, 0.002, RED),
            ]:
                p.disc(mat, (x, y + s * dy, z), r, h, 32, Y)
            for dx in (-0.048, 0.048):
                p.fastener((x + dx, y + s * 0.083, z + 0.047), (0, s, 0), 0.005)
    for z in np.arange(0.135, 2.11, 0.269):
        for r, mat in ((0.0027, core), (0.0085, halo)):
            p.disc(mat, (x, (a + b) / 2, z), r, (b - a) / 2 - 0.143, 12, Y)
    return p.done()
