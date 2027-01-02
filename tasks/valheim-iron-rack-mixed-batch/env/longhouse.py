"""A timber shelter overlooking the pines. Static meshes use world coordinates."""

import math

import numpy as np

from .ironwork import stroke
from .layout import X
from .pipeline.hardware import DECK
from .pipeline.joinery import FRONT, SIDE
from .pipeline.mesh import TAU, rot


def finishes(a):
    for key, rgb, tex, mul in [
        ("field", "beb9bb", "rock_wall_02", 0.40),
        ("ashlar", "9daab3", "rock_wall_02", 0.38),
        ("moss", "a7a693", "monastery_stone_floor", 0.33),
        ("granite", "ddd4cc", "dark_rock", 0.34),
        ("aged", "d29f77", "rough_wood", 0.52),
        ("worn", "b37446", "rough_wood", 0.44),
        ("plank", "dac0ac", "medieval_wood", 0.53),
        ("lightpine", "ffecd1", "rough_wood", 0.37),
    ]:
        a.finish(key, rgb, 0, 1, tex, mul)
    for key, rgb in [
        ("tar", "252435"),
        ("redwash", "ae261d"),
        ("slatewash", "1d4163"),
        ("milk", "eed5aa"),
        ("kelp", "204237"),
        ("tooth", "dfc8a1"),
    ]:
        a.finish(key, rgb, 0.02, 0.83, "rough_wood", 0.23, tint_only=True)
    for key, rgb in [("azure", "254172"), ("madder", "9a211d"), ("yarn", "d5a66d")]:
        a.finish(key, rgb, 0, 0.88, "brown_leather", 0.27, tint_only=True)
    a.finish("weathered", "241c16", 0.07, 0.93, "rock_wall_02", 0.46, tint_only=True)
    a.finish("steelstone", "191513", 0.07, 0.90, "rock_wall_02", 0.46, tint_only=True)
    a.finish("lake", "96cfe8", 0.2, 0.46, glow=0.032)
    a.finish("mist", "b2d9ec", 0, 0.9, glow=0.069)
    a.finish("fir", "0f4255", 0, 0.95, glow=0.02)
    a.finish("pine_tip", "2e6462", 0, 0.92, glow=0.035)
    a.finish("far", "41778b", 0, 0.96, glow=0.049)
    a.finish("twilight", "336386", 0, 0.9, glow=0.056)
    a.finish("gorse", "af7028", 0, 0.88)
    a.finish("ice_light", "62f7d1", 0.18, 0.4, glow=0.19)


def carving(a, x, y, z, r, width, mat="brass", count=4):
    for j in (-1, 1):
        p = []
        for i, t in enumerate(np.linspace(0, TAU, 73)):
            size = r * (0.77 + 0.21 * j * math.sin(count * t))
            p.append(
                (
                    x + size * math.cos(t),
                    y + 0.0018 * j * math.cos(count * t),
                    z + size * math.sin(t),
                )
            )
        stroke(a, mat, p, width, 6)


def shield(a, x, y, z, r, paint):
    """Split oak boards, rawhide rim, boss and hand-driven studs."""
    a.cyl("aged", (x, y, z), r, 0.030, R=FRONT, n=40, b=0.004)
    colors = [paint, "milk"]
    for k in range(4):
        vertices = []
        for t in np.linspace(0, math.pi / 2, 13):
            b = t + k * math.pi / 2 + 0.235
            vertices.append((math.cos(b) * 0.963 * r, y + 0.017, math.sin(b) * 0.963 * r))
        center = (0, y + 0.017, 0)
        a.facets(
            colors[k % 2], [[center, v, u] for u, v in zip(vertices, vertices[1:])], (x, 0, z)
        )
    for d in range(-4, 5):
        edge = math.sqrt(1 - (d * 0.20) ** 2) * r
        a.box("char", (x + d * 0.20 * r, y + 0.0172, z), (0.002, 0.001, 1.91 * edge))
    a.ring("iron", (x, y + 0.015, z), r * 0.973, 0.007, R=FRONT, n=39)
    a.ring("cord", (x, y + 0.02, z), r * 0.892, 0.0025, R=FRONT, n=44)
    for i in range(20):
        t = i * TAU / 20
        a.cyl(
            "gold",
            (x + 0.937 * r * math.cos(t), y + 0.022, z + 0.937 * r * math.sin(t)),
            0.00375,
            0.004,
            R=FRONT,
            n=8,
        )
    a.lathe(
        "iron",
        (x, y + 0.017, z),
        [
            (r * 0.34, 0.0),
            (r * 0.34, 0.011),
            (r * 0.278, 0.015),
            (r * 0.217, 0.041),
            (r * 0.12, 0.051),
            (0.0001, 0.053),
        ],
        n=24,
        R=FRONT,
    )
    a.ring("bronze", (x, y + 0.026, z), r * 0.331, 0.004, R=FRONT)
    for i in range(8):
        t = i * TAU / 8
        a.cyl(
            "brass",
            (x + 0.297 * r * math.cos(t), y + 0.031, z + 0.297 * r * math.sin(t)),
            0.0031,
            0.005,
            R=FRONT,
            n=8,
        )
    carving(a, x, y + 0.021, z, 0.81 * r, 0.0034, "bronze", 5)


def chimney(a):
    c = X[2]
    z = DECK
    # Rough-set stone behind the stand, with a dark smoke-stained recess.
    a.box("granite", (c, -0.879, z + 0.341), (0.808, 0.218, 0.68), 0.014)
    for row in range(6):
        count = 5 if row % 2 else 6
        edges = np.linspace(c - 0.402, c + 0.402, count + 1)
        edges[1:-1] += a.rng.uniform(-0.039, 0.039, count - 1)
        for j, (u, v) in enumerate(zip(edges, edges[1:])):
            shade = (
                "granite" if row < 2 else a.rng.choice(("weathered", "ashlar", "steelstone"))
            )
            a.box(
                shade,
                ((u + v) / 2, -0.816 + a.rng.uniform(-0.002, 0.002), z + 0.055 + row * 0.111),
                (v - u - 0.004, 0.143, 0.110),
                a.rng.uniform(0.007, 0.015),
                rot(y=a.rng.uniform(-0.018, 0.018)),
            )
    for sign in (-1, 1):
        x = c + sign * 0.388
        for j in range(5):
            a.box(
                "slate" if j % 2 else "grey",
                (x, -0.792, z + 0.067 + j * 0.133),
                (0.073, 0.13, 0.132),
                0.009,
            )
    a.box("char", (c, -0.85, z + 0.667), (0.991, 0.269, 0.068), 0.006)
    for j in (-1, 1):
        a.box("bronze", (c, -0.714, z + 0.667 + j * 0.027), (0.987, 0.006, 0.004), 0.001)
    for j in range(-8, 9):
        x = c + j * 0.056
        a.box("brass", (x, -0.712, z + 0.667), (0.021, 0.005, 0.021), 0.0009, rot(y=0.785))
        a.cyl("iron", (x, -0.707, z + 0.667), 0.005, 0.005, R=FRONT, n=6)
    for j in range(8):
        w = max(0.29, 0.964 - 0.176 * j)
        a.box(
            "field" if j % 2 else "ashlar",
            (c, -0.91, z + 0.755 + 0.132 * j),
            (w, 0.247, 0.132),
            0.012,
        )
    for sign in (-1, 1):
        x = c + sign * 0.327
        a.beam(
            "worn",
            (x, -0.802, z + 0.748),
            (c + 0.106 * sign, -0.802, z + 1.067),
            0.048,
            0.047,
            0.004,
        )
    # A sunwheel with interlocking bands and two carved antlers.
    h = z + 0.523
    a.cyl("plank", (c, -0.735, h), 0.12, 0.022, R=FRONT, n=32, b=0.003)
    a.ring("bronze", (c, -0.721, h), 0.11, 0.004, R=FRONT, n=40)
    carving(a, c, -0.716, h, 0.095, 0.0045, "gold", 3)
    a.cyl("bronze", (c, -0.711, h), 0.045, 0.012, R=FRONT, n=12, b=0.003)
    a.ring("wax", (c, -0.705, h), 0.033, 0.0028, R=FRONT, n=24)
    a.stone("ice_light", (c, -0.697, h), (0.052, 0.031, 0.052), 83, n=7)
    for sign in (-1, 1):

        def pos(u, v):
            return np.array([c + u * sign, -0.714 + 0.015 * math.cos(19 * u), h + v])

        stalk = [
            (0.10, -0.063),
            (0.19, -0.073),
            (0.256, -0.068),
            (0.321, -0.036),
            (0.354, 0.019),
            (0.381, 0.1),
        ]
        for i, (p, q) in enumerate(zip(stalk, stalk[1:])):
            a.rod(
                "tooth",
                pos(*p),
                pos(*q),
                0.016 - 0.0025 * i,
                r2=0.0136 - 0.0025 * i if i < 4 else 0.0004,
                n=9,
            )
        for i in range(1, 4):
            u, v = stalk[i]
            a.rod("tooth", pos(u, v), pos(u - 0.019, v + 0.052), 0.011, r2=0.0067, n=9)
            a.rod(
                "tooth",
                pos(u - 0.019, v + 0.052),
                pos(u - 0.011, v + 0.092 + 0.007 * i),
                0.0067,
                r2=0.0003,
                n=9,
            )
        for j in range(3):
            a.cyl(
                "bronze",
                (c + (0.099 + j * 0.009) * sign, -0.717, h - 0.064),
                0.018,
                0.006,
                n=10,
                R=SIDE,
            )


def shell(a):
    """Post and beam, shallow stone sill, open gables and a second line of rafters."""
    a.box("stone", (0, 0, -0.051), (6, 6, 0.1))
    a.box("char", (0, -1.106, 0.415), (3.45, 0.255, 0.83), 0.006)
    for z in np.arange(0.066, 0.831, 0.138):
        for x in np.linspace(-1.61, 1.61, 13):
            a.box("aged", (x, -1.026, z), (0.264, 0.127, 0.138), 0.009)
    a.box("oak", (0, -1.101, 0.856), (3.52, 0.32, 0.067), 0.008)
    for sign in (-1, 1):
        for xx in (0.61, 1.32, 1.69):
            x = sign * xx
            a.box("aged", (x, -1.079, 1.33), (0.108, 0.14, 2.56), 0.008)
            for h in (0.92, 1.75, 1.824):
                a.box("iron", (x, -1.079, h), (0.119, 0.15, 0.037), 0.003)
                a.cyl("bronze", (x, -0.998, h), 0.008, 0.008, n=6, R=FRONT)
        a.beam(
            "beam",
            (sign * 1.648, -1.055, 0.902),
            (sign * 1.315, -1.059, 1.268),
            0.085,
            0.104,
            0.007,
        )
        a.beam(
            "aged",
            (sign * 1.32, -1.043, 1.432),
            (sign * 0.921, -1.04, 1.863),
            0.082,
            0.086,
            0.006,
        )
        for i in range(17):
            a.rod(
                "aged" if i % 2 else "beam",
                (sign * 1.798, -1.158, 0.074 + i * 0.139),
                (sign * 1.798, 1.991, 0.074 + i * 0.139),
                0.082,
                n=10,
            )
        for y in (-0.78, 0.67, 1.86):
            a.box("aged", (sign * 1.652, y, 1.29), (0.152, 0.172, 2.59), 0.012)
            a.beam("plank", (0, y, 2.876), (sign * 1.652, y, 2.2), 0.132, 0.135, 0.008)
        for k in range(3):
            h = 1.057 + k * 0.27
            a.box("aged", (1.49 * sign, -0.947, h), (0.41, 0.175, 0.045), 0.004)
        a.box("plank", (sign * 0.63, -1.121, 1.41), (0.165, 0.077, 1.10), 0.003)
        shield(a, sign * 1.205, -0.916, 1.329, 0.278, "redwash" if sign < 0 else "slatewash")
        for t in (-1, 1):
            a.beam(
                "aged",
                (1.206 * sign, -0.955, 1.11),
                (1.206 * sign + t * 0.246, -0.951, 1.677),
                0.031,
                0.036,
                0.005,
            )
    for z in (1.88, 2.08, 2.28):
        a.box("aged", (0, -1.085, z), (3.47, 0.154, 0.201), 0.008)
    for sign in (-1, 1):
        for i in range(12):
            x = sign * (i + 0.5) * 0.15
            a.box(
                "beam",
                (x, 0.233, 2.936 - 0.406 * abs(x)),
                (0.16, 3.92, 0.068),
                0.004,
                rot(y=sign * 0.384),
            )


def outside(a):
    """Pines and distant ridges beyond the open window, cool light on the lake."""
    a.horizon(azimuth=0.532, altitude=-0.081)
    a.finish("sky", "dcfcff", glow=0.249, texture="misty_pines.hdr", repeat=1)
    rng = np.random.default_rng(416)
    for sign in (-1, 1):
        for k in range(5):
            x = sign * rng.uniform(0.66, 2.65)
            y = rng.uniform(-3.86, -2.10)
            h = rng.uniform(1.25, 2.28)
            a.rod("bark", (x, y, 0), (x + 0.044, y, h), 0.038, r2=0.011, n=7)
            for z in np.linspace(0.19, h, 15):
                angle = rng.uniform(0, TAU)
                for j in range(5):
                    angle += TAU / 5
                    dx = np.array([math.cos(angle), math.sin(angle), 0.0])
                    dy = np.array([-dx[1], dx[0], 0])
                    start = np.array([x + 0.044 * z / h, y, z])
                    length = rng.uniform(0.54, 0.79) * (1 - z / (h + 0.12))
                    end = start + length * (dx + np.array([0, 0, -0.3]))
                    parts = []
                    for t in np.linspace(0.08, 1, 6):
                        mid = start * (1 - t) + end * t
                        for side in (-1, 1):
                            far = mid + length * (
                                dx * 0.21
                                + dy * rng.uniform(0.086, 0.225) * side
                                + np.array([0, 0, rng.uniform(-0.23, -0.042)])
                            )
                            leaf = [mid, mid + 0.105 * length * dx, far]
                            parts.extend([leaf, leaf[::-1]])
                    a.facets("fir" if k % 3 else "pine_tip", parts)
        # Wooden lattice on the upper windows.
        for j in range(3):
            xx = sign * (0.727 + 0.182 * j)
            a.box("aged", (xx, -1.116, 1.337), (0.024, 0.036, 0.965), 0.002)
            a.box("bronze", (xx, -1.093, 0.997), (0.035, 0.043, 0.031), 0.002)
        for z in (1.004, 1.683):
            a.box("aged", (sign * 0.973, -1.101, z), (0.635, 0.038, 0.033), 0.002)
        for i in (-1, 1):
            a.beam(
                "worn",
                (sign * (0.936 + i * 0.265), -1.108, 1.673),
                (sign * 0.947, -1.108, 1.856),
                0.032,
                0.035,
                0.002,
            )
