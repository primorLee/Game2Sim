"""Small-use details on the hearth table and in the side bays."""

import math

import numpy as np

from .ironwork import stroke
from .pipeline.hardware import DECK
from .pipeline.joinery import SIDE
from .pipeline.mesh import TAU, rot, unit


def grain(a):
    a.finish("firgreen", "17431d", 0.016, 0.91, "brown_leather", 0.045, tint_only=True)
    a.finish("sprig", "417225", 0.025, 0.86, "brown_leather", 0.083, tint_only=True)
    a.finish("seed", "ebc976", 0.022, 0.78, "brown_leather", 0.053, tint_only=True)
    a.finish("glazed", "24695d", 0.16, 0.58, "brown_leather", 0.29, tint_only=True)
    a.finish("tallow", "d49128", 0.1, 0.62, "brown_leather", 0.22, tint_only=True)
    a.finish("berry", "c2141e", 0.05, 0.66, "dark_rock", 0.042, tint_only=True)
    a.finish("berry2", "91161e", 0.02, 0.75, "dark_rock", 0.042, tint_only=True)
    a.finish("honey", "ed8b13", 0.035, 0.71, "brown_leather", 0.061, tint_only=True)
    a.finish("cap", "be2915", 0.03, 0.79, "brown_leather", 0.072, tint_only=True)
    a.finish("stalk", "d8b989", 0.047, 0.83, "rough_wood", 0.15, tint_only=True)
    a.finish("petal", "5455c3", 0.02, 0.62, glow=0.048)
    a.finish("pollen", "efb248", 0.16, 0.61, glow=0.076)
    a.finish("salt", "fbf7d8", 0.08, 0.71)


def pitcher(a, x, y, z, key):
    # Broad belly, pinched neck, dark opening, thumb handle.
    path = [
        (0.035, 0.001),
        (0.046, 0.006),
        (0.054, 0.029),
        (0.057, 0.061),
        (0.052, 0.093),
        (0.037, 0.115),
        (0.029, 0.127),
        (0.029, 0.148),
        (0.035, 0.152),
        (0.036, 0.16),
        (0.031, 0.164),
        (0.026, 0.16),
        (0.024, 0.154),
        (0.024, 0.117),
    ]
    a.lathe(key, (x, y, z), path, n=33)
    a.cyl("shadow", (x, y, z + 0.117), 0.024, 0.004)
    for k, r in [
        (0.011, 0.048),
        (0.047, 0.0566),
        (0.053, 0.057),
        (0.093, 0.052),
        (0.128, 0.03),
        (0.148, 0.029),
    ]:
        a.ring("gilt", (x, y, z + k), r, 0.0016, n=30)
    sign = np.sign(x)
    for i in range(16):
        t = i * TAU / 16
        a.box(
            "wax",
            (x + 0.056 * math.sin(t), y + 0.056 * math.cos(t), z + 0.072),
            (0.009, 0.002, 0.009),
            0.00076,
            rot(y=0.785, z=-t),
        )
    path = [
        (x + sign * (0.039 + 0.035 * math.sin(t)), y, z + 0.103 + 0.036 * math.cos(t))
        for t in np.linspace(0, math.pi, 14)
    ]
    stroke(a, key, path, 0.0064)


def bowl(a, x, y, z, sign):
    a.lathe(
        "oak",
        (x, y, z),
        [
            (0.042, 0),
            (0.046, 0.006),
            (0.058, 0.016),
            (0.067, 0.036),
            (0.068, 0.046),
            (0.065, 0.048),
            (0.061, 0.047),
            (0.060, 0.038),
            (0.056, 0.03),
            (0.05, 0.023),
            (0.031, 0.020),
            (0.0001, 0.019),
        ],
        n=33,
    )
    for h, r in ((0.009, 0.049), (0.031, 0.066), (0.045, 0.068)):
        a.ring("bronze" if h < 0.04 else "gold", (x, y, z + h), r, 0.0014, n=36)
    if sign > 0:
        rng = a.rng
        for layer, count, r in (
            (0, 13, 0.049),
            (0, 7, 0.023),
            (1, 11, 0.041),
            (1, 5, 0.019),
            (2, 8, 0.029),
            (2, 1, 0),
        ):
            for i in range(count):
                t = (i + 0.23 * layer) * TAU / count
                p = (
                    x + r * math.cos(t),
                    y + r * math.sin(t),
                    z + 0.032 + 0.0171 * layer + rng.uniform(-0.002, 0.003),
                )
                color = ("berry", "berry", "berry2", "honey", "berry2")[i % 5]
                s = rng.uniform(0.0093, 0.012)
                a.lathe(
                    color,
                    p,
                    [(s * math.cos(u), s * math.sin(u)) for u in np.linspace(-1.55, 1.55, 8)],
                    n=11,
                )
                a.cyl("firgreen", p + np.array([0, 0, s]), 0.002, 0.001, n=5)
        for j in range(4):
            ang = 0.85 * j
            leaf(
                a,
                np.array([x + 0.026, y, z + 0.062]),
                np.array([0.027 * math.cos(ang), 0.024 * math.sin(ang), 0.009]),
                0.008,
                "sprig",
            )
    else:
        for j in range(6):
            angle = j * 2.44
            r = 0.039 if j < 5 else 0
            x0, y0 = x + r * math.cos(angle), y + r * math.sin(angle)
            s = (0.9 + 0.125 * a.rng.random()) if j < 5 else 1.13
            angle = angle + 0.21 * j
            R = rot(y=0.28, z=angle)
            a.rod(
                "stalk",
                (x0, y0, z + 0.022),
                (
                    x0 + 0.006 * s * math.cos(angle),
                    y0 + 0.006 * s * math.sin(angle),
                    z + 0.054 * s,
                ),
                0.008,
                r2=0.005,
            )
            origin = (
                x0 + 0.006 * s * math.cos(angle),
                y0 + 0.006 * s * math.sin(angle),
                z + 0.054 * s,
            )
            a.lathe(
                "cap",
                origin,
                [
                    (s * v, s * h)
                    for v, h in (
                        (0.001, -0.001),
                        (0.016, -0.003),
                        (0.021, -0.006),
                        (0.022, -0.003),
                        (0.02, 0.004),
                        (0.013, 0.011),
                        (0.004, 0.014),
                        (0.0001, 0.014),
                    )
                ],
                R=R,
                n=15,
            )
            a.cyl("ivory", origin, 0.017 * s, 0.0035, n=16, R=R)


def leaf(a, p, d, width, mat):
    right = width * unit(np.cross(d, [0, 0, 1]))
    root = p
    tip = p + d
    center = p + 0.52 * d + [0, 0, 0.003]
    points = [root, center + right - [0, 0, 0.003], tip, center - right - [0, 0, 0.003]]
    tris = []
    for x, y in zip(points, points[1:] + points[:1]):
        tris.extend(((x, y, center), (y, x, center)))
    a.facets(mat, tris)


def stems(a, origin, seed, scale=1):
    rng = np.random.default_rng(seed)
    for i in range(13):
        theta = i * 2.4
        d = scale * np.array(
            [
                rng.uniform(0.022, 0.095) * math.cos(theta),
                rng.uniform(0.024, 0.083) * math.sin(theta),
                rng.uniform(0.082, 0.213),
            ]
        )
        end = origin + d
        a.rod("firgreen", origin, end, 0.00125 * scale, n=5)
        for k in range(6):
            t = theta + 1.89 * k
            leaf(
                a,
                origin + d * (0.11 + k * 0.134),
                np.array([0.041 * math.cos(t), 0.036 * math.sin(t), rng.uniform(0.001, 0.036)])
                * scale,
                0.009 * scale,
                ("sprig", "firgreen")[k % 2],
            )
        if i % 3:
            for j in range(5):
                t = j * TAU / 5
                leaf(
                    a,
                    end,
                    np.array([0.012 * math.cos(t), 0.013 * math.sin(t), 0.004]) * scale,
                    0.005 * scale,
                    "petal" if i % 3 == 1 else "ivory",
                )
            a.stone("pollen", end + [0, 0, 0.004], np.full(3, 0.008 * scale), i + 31, n=5)


def taper(a, x, y, z, h):
    a.cyl("ceramic", (x, y, z + h / 2), 0.024, h, b=0.002)
    a.cyl("bronze", (x, y, z + 0.011), 0.031, 0.022, b=0.003)
    a.cyl("peat", (x, y, z + h + 0.003), 0.002, 0.015, n=6)
    a.lathe(
        "lamp",
        (x, y, z + h + 0.006),
        [(0.003, 0), (0.006, 0.004), (0.0065, 0.014), (0.001, 0.029)],
        n=10,
    )


def food(a):
    grain(a)
    z = DECK
    for i in (-1, 1):
        pitcher(a, i * 0.593, -0.578, z, "glazed" if i > 0 else "tallow")
        bowl(a, i * 0.572, -0.403, z, i)
        stems(a, np.array([i * 0.593, -0.578, z + 0.125]), 311 + i, 0.648 if i < 0 else 0.722)
        # Open firewood stack by each side chest.
        a.box("char", (1.475 * i, -0.25, 0.32), (0.445, 1.207, 0.638), 0.016)
        for j in range(3):
            a.box(
                "aged",
                (1.475 * i, -0.25 + (j - 1) * 0.401, 0.630),
                (0.456, 0.399, 0.037),
                0.003,
            )
        for y in (-0.798, -0.691, 0.195, 0.302):
            a.box("iron", (1.475 * i, y, 0.32), (0.455, 0.032, 0.648), 0.002)
            for h in (0.05, 0.581, 0.611):
                a.cyl("brass", (1.242 * i, y, h), 0.007, 0.008, n=8, R=SIDE)
        for j in range(7):
            for k in range(3):
                h = 0.699 + 0.083 * k
                y = -0.62 + 0.097 * j + 0.045 * (k % 2)
                reach = a.rng.uniform(0.273, 0.352)
                a.cyl("bark", (1.49 * i, y, h), 0.051, reach, n=10, R=SIDE, b=0.003)
                a.cyl("lightpine", ((1.49 - 0.5 * reach) * i, y, h), 0.044, 0.002, n=10, R=SIDE)
                for r in (0.011, 0.021, 0.03):
                    a.ring("worn", ((1.489 - 0.5 * reach) * i, y, h), r, 0.0011, R=SIDE, n=15)
        for j, h in enumerate((0.187, 0.115, 0.084)):
            x = i * (1.34 + 0.083 * j)
            taper(a, x, 0.193 - 0.046 * (j % 2), 0.65, h)
        for j in range(3):
            pitcher(a, 1.439 * i, -0.917, 1.0795 + j * 0.27, ("glazed", "clay", "ceramic")[j])
        for dz, dx in ((0.08, 0.07), (0.149, -0.06), (0.112, 0.033)):
            taper(a, i * (0.906 + dx), -0.657 + dx * 0.49, 0.678, dz)
