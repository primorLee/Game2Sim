"""Wrought iron supports, hooks, a five-section grate and a cold-to-hot ember bed."""

import math

import numpy as np

from .layout import BOARD, FIRE, GRATE, PLATE, PREP_Y, RACK_Y, SERVE_Y, X
from .pipeline.flame import Coals
from .pipeline.hardware import DECK
from .pipeline.joinery import FRONT, SIDE
from .pipeline.mesh import TAU, rot


def stroke(a, mat, points, radius, n=8):
    for p, q in zip(points, points[1:]):
        a.rod(mat, p, q, radius, n=n)


def hook(a, x, y, z, h=1.0):
    a.ring("iron", (x, y, z), 0.014 * h, 0.00355 * h, R=SIDE, n=18)
    a.rod("iron", (x, y, z - 0.012 * h), (x, y, z - 0.079 * h), 0.0037 * h, n=8)
    for v in (0.021, 0.064):
        a.cyl("brass", (x, y, z - v * h), 0.0051 * h, 0.006 * h, n=8)
    path = [
        (x - 0.014 * h + math.cos(t) * 0.014 * h, y, z - 0.078 * h + math.sin(t) * 0.014 * h)
        for t in np.linspace(0, -math.pi, 9)
    ]
    stroke(a, "iron", path, 0.0035 * h)
    a.rod(
        "edge",
        path[-1],
        path[-1] + np.array([0.006, 0, 0.019]) * h,
        0.00355 * h,
        r2=0.00023 * h,
    )


def scroll(a, x, y, z, sign, scale):
    angle = np.linspace(0, TAU * 1.21, 37)
    r = np.linspace(0.040, 0.0056, len(angle)) * scale
    path = [(x + sign * b * math.cos(t), y, z + b * math.sin(t)) for t, b in zip(angle, r)]
    stroke(a, "iron", path, 0.0043 * scale)
    a.cyl("gold", path[-1], 0.006 * scale, 0.012 * scale, n=8, R=FRONT)
    return path[0]


def stand(a):
    z = DECK
    y = -0.705
    c = X[2]
    for sign in (-1, 1):
        x = c + sign * 0.301
        a.box("iron", (x, y, z + 0.187), (0.028, 0.037, 0.374), 0.003)
        a.box("edge", (x, y + 0.018, z + 0.185), (0.006, 0.003, 0.32), 0.001)
        for t in (0.075, 0.300, 0.348):
            a.box("bronze", (x, y, z + t), (0.036, 0.043, 0.012), 0.002)
            a.cyl("gold", (x, y + 0.024, z + t), 0.0055, 0.003, n=8, R=FRONT)
        a.cyl("iron", (x, y, z + 0.395), 0.013, 0.063, n=6, r2=0.001)
        a.cyl("gold", (x, y, z + 0.413), 0.0065, 0.013, n=6, r2=0.003)
        b = scroll(a, x - sign * 0.059, y, z + 0.288, sign, 1.2)
        a.rod("iron", b, (x, y, z + 0.24), 0.005)
        a.rod("iron", (x, y, z + 0.137), (x - sign * 0.132, y, z + 0.332), 0.0055)
    a.rod("iron", (c - 0.347, y, z + 0.342), (c + 0.347, y, z + 0.342), 0.012, n=8)
    for sign in (-1, 1):
        for dv in (0.293, 0.321, 0.336):
            a.cyl("brass", (c + sign * dv, y, z + 0.342), 0.015, 0.006, n=8, R=SIDE)
    a.rod(
        "edge",
        (c - 0.351, y + 0.009, z + 0.347),
        (c + 0.351, y + 0.009, z + 0.347),
        0.0024,
        n=8,
    )
    a.box("black", (c, y, z + 0.048), (0.595, 0.043, 0.093), 0.007)
    a.box("griddle", (c, -0.681, z + 0.05), (0.591, 0.022, 0.093), 0.003)
    a.box("bronze", (c, -0.668, z + 0.09), (0.582, 0.005, 0.009), 0.001)
    for i, x in enumerate(X):
        hook(a, x, y, z + 0.342, 1.125 + 0.037 * (i % 2))
        for j in (-1, 1):
            a.rod(
                "bronze",
                (x + 0.042 * j, -0.662, z + 0.01),
                (x + 0.042 * j, -0.662, z + 0.077),
                0.0024,
                n=6,
            )
            a.cyl("gold", (x + 0.047 * j, -0.668, z + 0.089), 0.0027, 0.004, n=8, R=FRONT)
        # Numbered tally notches in the iron backsplash. No text textures.
        for j in range(i + 1):
            dx = (j - i / 2) * 0.008
            a.beam(
                "wax",
                (x + dx - 0.0018, -0.669, z + 0.059),
                (x + dx + 0.0018, -0.669, z + 0.079),
                0.002,
                0.0023,
            )
        for d in (-1, 1):
            a.box("iron", (x + d * 0.047, RACK_Y, z + 0.029), (0.006, 0.095, 0.012), 0.0012)
            a.box("bronze", (x, RACK_Y + 0.046 * d, z + 0.026), (0.102, 0.006, 0.013), 0.0011)
        for j in range(-5, 6):
            a.rod(
                "griddle",
                (x + 0.0085 * j, RACK_Y - 0.047, z + GRATE - 0.00245),
                (x + 0.0085 * j, RACK_Y + 0.047, z + GRATE - 0.00245),
                0.00245,
                n=10,
            )
        for d in (-1, 1):
            a.cyl(
                "edge", (x + d * 0.039, RACK_Y + 0.0492, z + 0.026), 0.0023, 0.002, R=FRONT, n=6
            )
    for sign in (-1, 1):
        a.box("iron", (c + sign * 0.278, RACK_Y, z + 0.013), (0.016, 0.107, 0.026), 0.002)
    a.box("black", (c, RACK_Y, z + 0.004), (0.567, 0.105, 0.008), 0.0027)
    for x in np.linspace(c - 0.25, c + 0.25, 16):
        a.stone(
            "soot",
            (x, RACK_Y + 0.013, z + 0.011),
            (0.046, 0.063, 0.018),
            int((x + 0.7) * 1174),
            n=6,
        )
    a.frame = "@bed"
    fire = Coals(a, c, RACK_Y - 0.009, z + 0.009, 0.545, 0.075, seed=552, size=0.58, count=83)
    # The tall plumes rise behind the grates and in the gaps between stations.
    for i, p in enumerate(fire.plume.source):
        if i % 2 == 0:
            p[1] = -0.643 + math.sin(i) * 0.009
            fire.plume.h[i] *= 1.28 + 0.38 * math.sin(i * 13.06)
            fire.plume.w[i] *= 1.44 + 0.34 * math.cos(i * 0.57)
        elif i % 5:
            p[0] = X[i % 4] + 0.057
            p[1] = RACK_Y + math.sin(i * 1.98) * 0.036
            fire.plume.h[i] *= 0.62 + 0.19 * math.sin(i * 1.57)
            fire.plume.w[i] *= 1.26
        else:
            fire.plume.h[i] *= 0.36
            fire.plume.w[i] *= 1.31
    return fire


def wood(a):
    a.frame = "wood"
    a.box("timber", (0, 0, 0), (0.052, 0.07, 0.048), 0.003)
    for i in (-1, 1):
        a.box("heartwood", (0, i * 0.0349, 0), (0.046, 0.0012, 0.041), 0.00054)
        for j in range(4):
            a.ring("grain", (0, i * 0.03557, 0), 0.004 + j * 0.0042, 0.00029, R=FRONT, n=18)
        for j in (-1, 1):
            a.beam(
                "grain",
                (j * 0.002, i * 0.03563, j * 0.003),
                (j * 0.021, i * 0.03562, j * 0.014),
                0.0008,
                0.0006,
            )
    for k in range(-3, 4):
        a.beam(
            "timber",
            (0.005 * k, -0.031, 0.022 + math.sin(k) * 0.002),
            (0.005 * k + 0.002, 0.032, 0.023),
            0.0059,
            0.0035,
            0.00053,
        )
    a.frame = "world"
    y = -0.486
    a.box("feed", (FIRE, y, DECK - 0.001), (0.11, 0.279, 0.003), 0.001)
    for sign in (-1, 1):
        a.box("bronze", (FIRE + 0.052 * sign, y, DECK + 0.0001), (0.007, 0.271, 0.0015), 0.0005)
        for yy in [-0.371, -0.473, -0.497, -0.521]:
            a.beam(
                "gold",
                (FIRE, yy - 0.011, DECK + 0.0009),
                (FIRE + sign * 0.018, yy, DECK + 0.0009),
                0.003,
                0.0007,
            )


def tables(a):
    x = X[2]
    z = DECK
    y = PREP_Y
    a.box("grain", (x, y, z + 0.0009), (0.568, 0.111, 0.004), 0.00185)
    for i in range(10):
        a.box(
            ("maple", "alder", "maple", "pine")[i % 4],
            (x + (i - 4.5) * 0.0568, y, z + 0.0031),
            (0.0567, 0.110, BOARD + 0.0008),
            0.00083,
        )
    for j in (-1, 1):
        a.box("burl", (x, y + j * 0.048, z + BOARD + 0.00018), (0.551, 0.00145, 0.0003))
        for i in X:
            a.cyl("bronze", (i, y + 0.048 * j, z + BOARD), 0.002, 0.0006, n=8)
            for dx in (-0.004, 0.004):
                a.box(
                    "grain",
                    (i + dx, y + 0.048 * j, z + BOARD),
                    (0.004, 0.004, 0.0003),
                    0,
                    rot(z=np.pi / 4),
                )
    # Shallow, long enamel serving dish on a hammered bronze foot.
    y = SERVE_Y
    a.box("bronze", (x, y, z + 0.002), (0.566, 0.100, 0.005), 0.0022)
    a.box("glaze", (x, y, z + 0.006), (0.566, 0.100, 0.006), 0.0026)
    for j in (-1, 1):
        a.box("gold", (x, y + j * 0.048, z + PLATE), (0.561, 0.0022, 0.0019), 0.00077)
        a.box("ivory", (x, y + j * 0.0451, z + PLATE), (0.554, 0.00085, 0.00015))
        a.box("gold", (x + j * 0.281, y, z + PLATE), (0.002, 0.096, 0.001), 0.0003)
    for i in X:
        # A slightly oval, inlaid medallion under each portion.
        a.ring("gilt", (i, y, z + PLATE + 0.00012), 0.037, 0.00046, n=39)
        a.ring("sea", (i, y, z + PLATE + 0.00012), 0.034, 0.00054, n=39)
        for off in (0, TAU / 3, 2 * TAU / 3):
            p = [
                (
                    i + 0.022 * math.cos(off + ang) + 0.005 * math.cos(off),
                    y + 0.022 * math.sin(off + ang) + 0.005 * math.sin(off),
                    z + PLATE,
                )
                for ang in (-0.96, 0.96, math.pi, -0.96)
            ]
            stroke(a, "gilt", p, 0.00057, 5)
    for j in range(86):
        p = a.rng.uniform([-0.17, PREP_Y - 0.049], [0.35, PREP_Y + 0.049])
        a.beam(
            "grain",
            (*p, z + 0.00725),
            (*(p + a.rng.uniform([-0.012, 0], [0.012, 0.005])), z + 0.00725),
            0.00023,
            0.00012,
        )


def bellows(a, x, y):
    """The four leather ribs compress with the measured plunger stroke."""
    z = DECK
    a.cyl("iron", (x, y, z + 0.006), 0.041, 0.013, n=10, b=0.0019)
    a.cyl("bronze", (x, y, z + 0.014), 0.032, 0.008, n=12, b=0.0013)
    path = [
        (x, y, z + 0.011),
        (x, -0.540, z + 0.011),
        (x - 0.025, -0.577, z + 0.011),
        (x - 0.048, -0.591, z + 0.011),
    ]
    stroke(a, "copper", path, 0.007)
    for v in (-0.518, -0.535):
        a.cyl("brass", (x, v, z + 0.011), 0.009, 0.005, n=12, b=0.001, R=FRONT)
    for j in range(4):
        a.frame = f"@bellows{j}"
        a.lathe(
            "hyde",
            (0, 0, 0),
            [(0.021, -0.005), (0.026, -0.003), (0.029, 0), (0.026, 0.003), (0.021, 0.005)],
            n=18,
        )
        a.ring("cord", (0, 0, 0), 0.0287, 0.00078, n=18)
    a.frame = "plunger"
    a.box("bronze", (0, 0, 0.0535), (0.068, 0.062, 0.012), 0.0035)
    a.box("rust", (0, 0, 0.060), (0.063, 0.057, 0.005), 0.0018)
    a.cyl("brickred", (0, 0, 0.062), 0.024, 0.003, n=10, b=0.001)
    a.ring("gold", (0, 0, 0.0633), 0.023, 0.0012, n=31)
    for i in (-1, 1):
        for j in (-1, 1):
            a.cyl("gold", (i * 0.026, j * 0.022, 0.0623), 0.0025, 0.0014, n=8, b=0.00051)
    # A small flame in brass on the cap.
    glyph = [
        (-4, -15),
        (-11, -7),
        (-10, 5),
        (-6, 0),
        (0, 14),
        (3, 3),
        (9, 8),
        (11, -5),
        (5, -12),
        (0, -14),
        (-4, -15),
    ]
    stroke(a, "wax", [(u * 0.001, v * 0.001, 0.0636) for u, v in glyph], 0.00129)
    a.cyl("gold", (0, -0.006, 0.0636), 0.0033, 0.00083)
    a.frame = "world"


def accordion(camera, sim):
    x, y, z = sim.d.body("plunger").xpos
    for k in range(4):
        height = DECK + 0.016 + (z - DECK + 0.0326) * (k + 0.5) * 0.25
        for mat in ("hyde", "cord"):
            obj, _, _ = camera.geometry["@bellows" + str(k), mat]
            obj.set_pose((x, y, height), np.eye(3).ravel())
