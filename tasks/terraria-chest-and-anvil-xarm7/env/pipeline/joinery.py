"""Shared carpentry, hardware, and fixtures for the two instrumented stations."""

import math

import numpy as np

from .hardware import DECK, MOUNT
from .mesh import TAU, Design, rot

FRONT = rot(x=-math.pi / 2)
SIDE = rot(y=math.pi / 2)


class Interior(Design):
    def __init__(self):
        super().__init__()
        for name, color, metal, rough in (
            ("iron", "34383e", 0.58, 0.46),
            ("edge", "808588", 0.71, 0.34),
            ("rivet", "abb5bb", 0.67, 0.28),
            ("black", "16171b", 0.35, 0.56),
            ("steel", "9fa7b6", 0.6, 0.38),
            ("gold", "dfa556", 0.62, 0.33),
            ("wax", "ffdba1", 0.46, 0.31),
            ("brass", "b27535", 0.62, 0.43),
            ("bronze", "7c4b29", 0.56, 0.44),
            ("copper", "da783b", 0.51, 0.34),
            ("clay", "854732", 0.07, 0.75),
            ("shadow", "131117", 0, 0.92),
            ("cord", "a77747", 0, 0.75),
            ("ceramic", "cec2a2", 0.01, 0.39),
            ("blue", "253851", 0.13, 0.55),
            ("green", "276668", 0.21, 0.46),
            ("ivory", "ffe1a0", 0.08, 0.59),
            ("ruby", "cf4328", 0.18, 0.38),
            ("sea", "58a9b4", 0.3, 0.47),
            ("leather", "673324", 0.04, 0.65),
            ("ash", "514948", 0, 0.93),
            ("peat", "322524", 0.05, 0.91),
        ):
            if name in ("iron", "edge", "steel", "gold", "brass", "bronze", "copper"):
                self.finish(
                    name,
                    color,
                    metal * 0.94,
                    min(0.96, rough * 1.48),
                    "rusty_metal_03",
                    0.192,
                    tint_only=True,
                )
            else:
                self.finish(name, color, metal, rough)
        for name, color, texture, repeat in (
            ("oak", "fff0da", "rough_wood", 0.64),
            ("beam", "f7c595", "rough_wood", 0.77),
            ("wood", "ffeac2", "rough_wood", 0.79),
            ("pine", "fff4dd", "rough_wood", 0.81),
            ("bark", "e7b58d", "bark_brown_02", 0.55),
            ("nut", "f1c9ac", "wood_table_worn", 0.51),
            ("char", "745a50", "medieval_wood", 0.57),
            ("rock", "b6bbc7", "monastery_stone_floor", 0.74),
            ("grey", "cbc6bd", "monastery_stone_floor", 0.55),
            ("slate", "8294b2", "monastery_stone_floor", 0.77),
            ("stone", "ecdecd", "monastery_stone_floor", 1.62),
            ("soot", "e4e8ff", "dark_rock", 0.39),
        ):
            self.finish(name, color, 0.01, 1, texture, repeat)
        self.finish("rust", "dbcbb9", 0.4, 0.98, "rusty_metal_03", 0.15)
        self.finish("fire", "ff681e", glow=0.76)
        self.finish("flame", "ffb535", glow=0.92)
        self.finish("hot", "fff5aa", glow=1.0)
        self.finish("lamp", "ffdf89", glow=0.71)
        self.finish("blue_light", "55cefc", glow=0.54)

    def desk(self, key, dark=False):
        """The tabletop, the underside of the cabinet and the four square feet."""
        for i in range(6):
            y = -0.986 + (i + 0.5) * (0.68 / 6)
            mat = ("beam", "nut", "oak") if dark else ("pine", "wood", "pine")
            self.box(
                mat[i % 3],
                (0, y, DECK - 0.0326),
                (0.1129, 1.419, 0.060),
                0.0027,
                rot(z=TAU / 4),
            )
        self.box("char", (0, -0.646, DECK - 0.077), (1.407, 0.664, 0.03), 0.004)
        for sign in (-1, 1):
            for y in (-0.855, -0.391):
                x = 0.609 * sign
                self.box("beam", (x, y, 0.318), (0.096, 0.096, 0.632), 0.004)
                for z, mat in ((0.049, "iron"), (0.548, "iron"), (0.584, "bronze")):
                    self.box(mat, (x, y, z), (0.103, 0.103, 0.038), 0.003)
                    self.cyl("brass", (x, y + 0.052, z), 0.008, 0.003, b=0.001, n=8, R=FRONT)
                    self.cyl(
                        "brass", (x + 0.052 * sign, y, z), 0.008, 0.003, b=0.001, n=8, R=SIDE
                    )
            self.box("nut", (sign * 0.607, -0.623, 0.118), (0.081, 0.50, 0.069), 0.005)
            self.box("iron", (sign * 0.687, -0.646, 0.668), (0.038, 0.686, 0.087), 0.004)
            self.box("brass", (sign * 0.687, -0.646, 0.711), (0.012, 0.678, 0.0024), 0.001)
            for y in np.linspace(-0.956, -0.337, 6):
                self.cyl("gold", (sign * 0.687, y, 0.713), 0.004, 0.002, b=0.0008, n=8)
        self.box("beam", (0, -0.634, 0.124), (1.16, 0.54, 0.072), 0.005)
        self.box("char", (0, -0.641, 0.436), (1.224, 0.562, 0.345), 0.006)
        for i in range(4):
            x = (i - 1.5) * 0.289
            for z, h in ((0.523, 0.136), (0.353, 0.159)):
                self.box("beam", (x, -0.345, z), (0.278, 0.036, h), 0.004)
                self.box("oak", (x, -0.323, z), (0.235, 0.012, h - 0.035), 0.003)
                for sign in (-1, 1):
                    self.cyl(
                        "bronze",
                        (x + sign * 0.065, -0.313, z),
                        0.024,
                        0.012,
                        n=16,
                        R=FRONT,
                        b=0.002,
                    )
                    self.cyl(
                        "brass",
                        (x + sign * 0.065, -0.296, z),
                        0.010,
                        0.041,
                        n=12,
                        R=FRONT,
                        b=0.002,
                    )
                    for dz in (-1, 1):
                        self.cyl(
                            "brass",
                            (x + sign * 0.125, -0.327, z + dz * (h * 0.5 - 0.013)),
                            0.005,
                            0.004,
                            n=8,
                            R=FRONT,
                        )
                self.cyl("gold", (x, -0.277, z), 0.009, 0.149, n=16, R=SIDE, b=0.002)
        self.box("nut", (0, -0.312, 0.664), (1.329, 0.022, 0.081), 0.003)
        for z in (0.636, 0.698):
            self.box("brass", (0, -0.300, z), (1.345, 0.0025, 0.003), 0.0006)
        for x in (-0.628, -0.203, 0.203, 0.628):
            self.box("iron", (x, -0.299, 0.666), (0.024, 0.005, 0.081), 0.002)
            for z in (0.686, 0.646):
                self.cyl("gold", (x, -0.295, z), 0.004, 0.004, n=8, R=FRONT)
        if key in MOUNT:
            y, z = MOUNT[key]
            self.box("iron", (0, y, z * 0.5), (0.19, 0.19, z - 0.024), 0.012)
            for i in (-1, 1):
                self.box("edge", (i * 0.087, y, z * 0.5), (0.016, 0.194, z - 0.055), 0.003)
                for j in (-1, 1):
                    self.cyl("rivet", (0.083 * i, y + 0.083 * j, z), 0.009, 0.006, n=6)
            for h in (0.025, z - 0.016):
                self.box("steel", (0, y, h), (0.202, 0.202, 0.032), 0.003)
            for z1 in (0.105, 0.535, 0.556):
                self.box("brass", (0, y, z1), (0.197, 0.197, 0.014), 0.002)

    def tray(self, x):
        """A slotted copper guard covers the back of the sliding stock drawer."""
        self.box("iron", (x, -0.754, DECK + 0.105), (0.123, 0.206, 0.028), 0.004)
        for i in range(9):
            self.box(
                "brass", (x, -0.843 + i * 0.022, DECK + 0.119), (0.115, 0.005, 0.002), 0.0008
            )
        for side in (-1, 1):
            self.box(
                "bronze", (x + side * 0.056, -0.766, DECK + 0.048), (0.006, 0.159, 0.096), 0.002
            )
        self.frame = "drawer"
        self.box("iron", (0, 0.058, 0.009), (0.113, 0.237, 0.014), 0.003)
        self.box("wood", (0, 0.058, 0.016), (0.093, 0.219, 0.002), 0.0008)
        self.box("brass", (0, -0.054, 0.021), (0.112, 0.011, 0.014), 0.002)
        for i in (-1, 1):
            self.box("edge", (i * 0.052, 0, 0.020), (0.008, 0.107, 0.014), 0.0015)
            self.box("bronze", (i * 0.032, 0.163, 0.032), (0.009, 0.018, 0.05), 0.0016)
            self.cyl("gold", (i * 0.033, 0.163, 0.049), 0.007, 0.005, n=8, R=SIDE)
        self.box("iron", (0, 0.163, 0.030), (0.060, 0.016, 0.046), 0.0026)
        self.box("gold", (0, 0.163, 0.049), (0.072, 0.018, 0.016), 0.003)
        for y in (0.100, 0.124):
            for sign in (-1, 1):
                self.beam(
                    "brass", (sign * 0.017, y, 0.018), (0, y + 0.011, 0.018), 0.002, 0.003
                )
        self.frame = "world"

    def button(self, pos):
        x, y = pos
        self.cyl("iron", (x, y, DECK + 0.006), 0.041, 0.012, b=0.002)
        self.cyl("brass", (x, y, DECK + 0.015), 0.029, 0.011, b=0.001)
        for z in (0.022, 0.027):
            self.ring("edge", (x, y, DECK + z), 0.016, 0.002)
        self.frame = "plunger"
        self.box("edge", (0, 0, 0.039), (0.026, 0.026, 0.029), 0.002)
        self.box("gold", (0, 0, 0.055), (0.068, 0.062, 0.014), 0.0035)
        self.box("ruby", (0, 0, 0.0615), (0.059, 0.053, 0.004), 0.0019)
        for sign in (-1, 1):
            self.beam("ivory", (sign * 0.013, 0, 0.0637), (0, 0.009, 0.0637), 0.003, 0.001)
        self.box("ivory", (0, -0.006, 0.0637), (0.004, 0.014, 0.001))
        self.frame = "world"

    def lantern(self, x, y, z, scale=1.0):
        """A caged lamp, standing or hung by its loop."""
        s = scale

        def part(mat, h, r, d, r2=None):
            self.cyl(
                mat,
                (x, y, z + h * s),
                r * s,
                d * s,
                b=0.0016 * s,
                n=12,
                r2=r2 * s if r2 else None,
            )

        part("iron", 0.009, 0.054, 0.018)
        part("brass", 0.021, 0.05, 0.007)
        part("iron", 0.033, 0.047, 0.017, 0.034)
        part("lamp", 0.094, 0.033, 0.104)
        part("hot", 0.062, 0.0334, 0.019)
        for i in range(8):
            a = i * TAU / 8
            self.cyl(
                "bronze",
                (x + 0.035 * s * math.cos(a), y + 0.035 * s * math.sin(a), z + 0.096 * s),
                0.003 * s,
                0.11 * s,
                n=8,
            )
        for h in (0.046, 0.109, 0.144):
            self.ring("brass", (x, y, z + h * s), 0.035 * s, 0.003 * s, n=16)
        part("iron", 0.154, 0.051, 0.013)
        part("brass", 0.171, 0.046, 0.023, 0.011)
        part("gold", 0.185, 0.012, 0.009)
        self.ring("bronze", (x, y, z + 0.203 * s), 0.017 * s, 0.003 * s, R=FRONT)

    def barrel(self, x, y, z, h=0.59, r=0.225):
        path = [
            (0.85 * r, 0),
            (0.91 * r, 0.10 * h),
            (r, 0.43 * h),
            (r, 0.57 * h),
            (0.91 * r, 0.9 * h),
            (0.85 * r, h),
        ]
        self.lathe("beam", (x, y, z), path, n=20, caps=True)
        for i in range(20):
            a = i * TAU / 20
            c, s = np.cos(a), np.sin(a)
            points = [(x + rad * c, y + rad * s, z + v) for rad, v in path]
            for p, q in zip(points, points[1:]):
                self.rod("char", p, q, 0.002, n=5)
        for rad, v in [(0.90, 0.06), (0.99, 0.26), (0.99, 0.74), (0.9, 0.94)]:
            self.cyl("iron", (x, y, z + v * h), rad * r, 0.052 * h, n=20, b=0.002)
            for i in range(10):
                a = i * TAU / 10
                point = np.array((np.cos(a), np.sin(a), 0))
                c = (x, y, z + v * h) + point * rad * r
                self.rod("brass", c - point * 0.003, c + point * 0.002, 0.005, n=8)
        self.cyl("oak", (x, y, z + h + 0.007), 0.897 * r, 0.019, b=0.003)

    def horizon(self, azimuth=0.53, altitude=0.024):
        """Inward shell of the panoramic environment map. No geometry in the room is baked."""
        from .mesh import grid

        self.finish("sky", "b9daff", glow=0.026, texture="misty_pines.hdr", repeat=1)
        a, b = np.meshgrid(np.linspace(-np.pi, np.pi, 97), np.linspace(-1.569, 1.569, 49))
        normals = np.stack((np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)), axis=2)
        uv = np.stack((a / TAU + azimuth, 0.5 - b / np.pi + altitude), axis=2)
        n = normals.reshape(-1, 3)
        self.add(
            "sky", (n * 8, -n, uv.reshape(-1, 2), grid(*a.shape)[:, ::-1]), (0, -0.60, 1.05)
        )
