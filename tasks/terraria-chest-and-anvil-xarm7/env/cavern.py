"""A hand-built cutaway mine with two timbered openings into the blue hour."""

import math

import numpy as np

from .pipeline.joinery import FRONT, SIDE
from .pipeline.mesh import TAU, rot


def gem(a, x, y, z, width, height, i):
    """Lopsided prism with five individually lit faces and an opaque mineral foot."""
    side = -1 if i % 2 else 1
    R = rot(x=0.16 * math.sin(1.6 * i), y=side * (0.11 + 0.13 * (i % 3)), z=0.41 * i)
    v = np.array(
        [[width * math.cos(t), width * math.sin(t), 0] for t in np.arange(5) * TAU / 5]
    )
    base = v * 0.88 - [0, 0, 0.009]
    tip = v * 0.71 + [0, 0, height * 0.73]
    apex = [width * 0.19, 0, height]
    colors = (
        ("jade", "aqua", "beryl", "aqua", "jade"),
        ("aqua", "jade", "deep", "aqua", "beryl"),
        ("violet", "amethyst", "violet", "lilac", "violet"),
    )[i % 3]
    for j in range(5):
        k = (j + 1) % 5
        a.facets(
            tri=[[base[j], base[k], tip[j]], [tip[j], base[k], tip[k]]],
            mat=colors[j],
            pos=(x, y, z),
            R=R,
        )
        a.facets(tri=[[tip[j], tip[k], apex]], mat=colors[k], pos=(x, y, z), R=R)
    a.stone(
        "coolrock", (x, y, z + 0.002), (width * 3.3, width * 3.2, width * 1.33), 326 + i, n=6
    )


def mushroom(a, x, y, z, scale=1.0):
    r = 0.029 * scale
    a.lathe(
        "shroom_stem",
        (x, y, z),
        [
            (r * 0.46, 0),
            (r * 0.27, 0.023 * scale),
            (r * 0.24, 0.052 * scale),
            (r * 0.47, 0.059 * scale),
        ],
        n=10,
        caps=True,
    )
    a.lathe(
        "shroom_cap",
        (x, y, z + 0.059 * scale),
        [
            (r, 0.001),
            (r * 0.94, 0.009 * scale),
            (r * 0.68, 0.018 * scale),
            (0.003, 0.021 * scale),
        ],
        n=14,
        caps=True,
    )
    a.ring("glint", (x, y, z + 0.059 * scale), r * 0.94, 0.0012, n=14)
    for j in range(5):
        v = TAU * j / 5
        a.cyl(
            "glint",
            (
                x + 0.016 * scale * math.cos(v),
                y + 0.016 * scale * math.sin(v),
                z + 0.078 * scale,
            ),
            0.0029 * scale,
            0.002,
            n=6,
        )


def hills(a):
    a.horizon(0.528, 0.029)


def openings(a):
    rng = a.rng
    # The edges of the cut use the repeating square scale of a dug-out tunnel.
    for i, c in enumerate(("9097a2", "c6bab0", "908074", "63697a")):
        a.finish("cave" + str(i), c, 0.06, 0.93, "rock_wall_02", 0.9)
    a.finish("coolrock", "8ea2c8", 0.01, 0.98, "rock_wall_02", 0.39)
    a.finish("moss", "68c450", 0.02, 0.96, "rock_wall_02", 0.24)
    a.finish("leaf", "80aa3d", 0.01, 0.98, "rock_wall_02", 0.2, tint_only=True)
    a.finish("fern", "195438", 0.01, 1, "rock_wall_02", 0.27, tint_only=True)
    a.finish("aqua", "0c91a3", 0.46, 0.27, glow=0.038)
    a.finish("beryl", "6af0ff", 0.32, 0.27, glow=0.11)
    a.finish("jade", "127b96", 0.27, 0.31, glow=0.04)
    a.finish("glint", "bdfeff", 0.25, 0.2, glow=0.18)
    a.finish("deep", "174375", 0.28, 0.3, glow=0.024)
    a.finish("amethyst", "513681", 0.29, 0.33, glow=0.066)
    a.finish("violet", "352453", 0.36, 0.31, glow=0.032)
    a.finish("lilac", "b279ee", 0.43, 0.36, glow=0.044)
    a.finish("shroom_cap", "2878dc", 0.21, 0.26, glow=0.155)
    a.finish("shroom_stem", "6fc7e7", 0.03, 0.52, glow=0.056)
    # Two openings, three columns and the thick wall beneath.
    for i in range(-10, 11):
        for j in range(12):
            x, z = i * 0.19, 0.095 + j * 0.19
            if 4 <= j < 9 and (-6 <= i <= -3 or 0 <= i <= 5):
                continue
            y = -1.198 + rng.uniform(-0.05, 0)
            a.box(
                "cave" + str(rng.integers(4)),
                (x, y, z),
                (0.201, 0.316, 0.194),
                rng.uniform(0.006, 0.018),
            )
            if j == 3 or (j == 8 and i % 3 == 0):
                a.box("moss", (x, y, z + 0.094), (0.20, 0.33, 0.014), 0.004)
    for sign in (-1, 1):
        a.box("rockface", (sign * 1.872, -0.20, 1.39), (0.136, 4.63, 2.9))
        for j in range(4):
            a.box("char", (sign * 1.771, -1.1 + j * 0.768, 1.04), (0.118, 0.122, 2.32), 0.009)
    for x in (-1.23, -0.47, -0.06, 1.065):
        a.box("char", (x, -1.076, 0.922), (0.11, 0.13, 1.897), 0.004)
        a.box("oak", (x, -1.001, 0.925), (0.089, 0.045, 1.892), 0.003)
        for h in (0.74, 1.05, 1.587):
            a.box("iron", (x, -1.043, h), (0.119, 0.15, 0.054), 0.003)
            for j in (-1, 1):
                a.cyl("brass", (x + j * 0.031, -0.967, h), 0.006, 0.005, n=8, R=FRONT, b=0.001)
        a.box("beam", (x, -1.002, 1.70), (0.151, 0.144, 0.119), 0.009)
    for z in (0.739, 1.709):
        a.box("oak", (0, -1.074, z), (3.49, 0.215, 0.114), 0.006)
        a.box("beam", (0, -1.06, z + 0.065), (3.49, 0.262, 0.036), 0.005)
    for u, v in [(-1.208, -0.536), (-0.021, 1.039)]:
        for x, d in ((u, 1), (v, -1)):
            a.beam(
                "beam", (x, -1.034, 1.36), (x + d * 0.317, -1.036, 1.672), 0.051, 0.057, 0.004
            )
            a.beam(
                "bronze", (x, -0.999, 1.371), (x + d * 0.306, -1.0, 1.672), 0.008, 0.015, 0.002
            )
        for x in np.arange(u + 0.057, v - 0.031, 0.118):
            for _ in range(3):
                p = (x + rng.uniform(-0.033, 0.034), -1.12, 0.814)
                a.stone("moss", p, (0.149, 0.157, 0.109), int(rng.integers(5000)))
            if rng.random() < 0.52:
                continue
            for k in range(4):
                gem(a, x + 0.023 * k, -1.037, 0.814, 0.016, rng.uniform(0.035, 0.086), k)
    for u in (-1.172, -0.728, -0.595, 0.105, 0.597, 0.925, 1.22):
        h = rng.uniform(0.146, 0.542)
        x = u
        for j, z in enumerate(np.arange(1.783, 1.783 - h, -0.032)):
            x = x + rng.uniform(-0.009, 0.009)
            a.rod("fern", (x, -0.934, z), (x, -0.934, z + 0.038), 0.003, n=5)
            direction = 1 if j % 2 else -1
            a.box(
                ("leaf", "fern", "moss")[j % 3],
                (x + 0.011 * direction, -0.932, z),
                (0.027, 0.009, 0.035),
                0.003,
                rot(y=-direction * 0.8),
            )
    for x in (-1.51, 1.485):
        for z in (0.22, 0.56, 0.92):
            a.stone("cave2", (x, -0.52, z), (0.57, 0.83, 0.66), int(rng.integers(5000)))
        for i in range(6):
            gem(
                a,
                x + rng.uniform(-0.193, 0.193),
                -0.41,
                1.073,
                0.039,
                rng.uniform(0.12, 0.3),
                i,
            )


def accessories(a):
    # Posts carry the tool board at the back of the bench.
    for x in (0.085, 0.481):
        a.box("beam", (x, -0.945, 0.904), (0.043, 0.054, 0.298), 0.003)
        a.box("iron", (x, -0.945, 0.771), (0.047, 0.061, 0.071), 0.003)
        a.cyl("gold", (x, -0.912, 0.766), 0.007, 0.006, n=8, R=FRONT)
        a.cyl("brass", (x, -0.942, 1.057), 0.023, 0.018, b=0.003)
    for i in (-1, 1):
        x = i * 0.597
        y = -0.898
        a.cyl("iron", (x, y, 0.778), 0.042, 0.127, n=16, b=0.004)
        for z in (0.725, 0.832):
            a.ring("brass", (x, y, z), 0.043, 0.004)
        for j in range(7):
            v = np.array([np.cos(TAU * j / 7), np.sin(TAU * j / 7), 0.0])
            end = np.array((x, y, 0.925 + j * 0.013)) + v * 0.058
            a.rod("edge", np.array((x, y, 0.776)) + v * 0.009, end, 0.0038, n=8)
            a.rod("wood", end, end + (0.007 * v + [0, 0, 0.044]), 0.007, n=10)
        for k in range(13):
            a.ring(
                "bronze",
                (i * 0.752, -0.965, 1.653 - 0.035 * k),
                0.021,
                0.003,
                FRONT if k % 2 else SIDE,
                n=14,
            )
        a.lantern(i * 0.752, -0.965, 1.012, 1.05)
        a.light("hanging" + str(i), (i * 0.755, -0.814, 1.123), "ff912c", 7890, 0.87)
        for j in range(8):
            x0 = i * (1.054 + 0.041 * j)
            a.box("beam", (x0, -0.77, 0.063 + 0.089 * j), (0.068, 0.35, 0.093), 0.003)
    # A cut seam of mineral blocks flanks the room.
    for i in range(2):
        s = -1 if i == 0 else 1
        for j in range(4):
            x = s * (0.794 + 0.135 * j)
            a.box("coolrock", (x, -0.949, 0.44), (0.135, 0.216, 0.762), 0.008)
            a.box("moss", (x, -0.943, 0.82), (0.136, 0.227, 0.023), 0.006)
            if j % 2:
                for u, v, h in (
                    (-0.015, 0.006, 0.73),
                    (0.037, -0.020, 1.27),
                    (0.047, 0.019, 0.59),
                ):
                    mushroom(a, x + u, -0.896 + v, 0.831, h)
                continue
            for k in range(3):
                gem(
                    a,
                    x + 0.032 * (k - 1),
                    -0.917,
                    0.829,
                    0.021,
                    0.062 + 0.051 * ((k + j) % 3),
                    k + j,
                )
        a.light("seam" + str(i), (s * 0.882, -0.804, 0.902), "1dc8ff", 3650, 1.12)
