"""Small animated emissive meshes. Firelight has no part in the task detectors."""

import math

import numpy as np

from .mesh import TAU, rot


class Coals:
    """One bed of coals with small flames in model space and drifting sparks."""

    def __init__(self, art, x, y, z, width, depth, *, seed=6, size=1.0, count=18):
        rng = np.random.default_rng(seed)
        art.finish("ember", "fc4710", 0.15, 0.6, glow=0.025)
        art.finish("orange", "ff5211", 0.12, 0.57, glow=0.072)
        art.finish("light_tip", "ffb834", 0.04, 0.65, glow=0.20)
        art.finish("fizzle", "ffce54", glow=0.42)
        art.box("ember", (x, y, z), (width, depth, 0.006), 0.002)
        for i in range(61):
            u = x + width * rng.uniform(-0.47, 0.47)
            v = y + depth * rng.uniform(-0.45, 0.45)
            h = z + rng.uniform(0.001, 0.009) * size
            shape = rng.uniform(0.014, 0.036, 3) * size
            art.stone(
                ("soot", "iron", "orange", "shadow", "soot")[i % 5],
                (u, v, h),
                shape,
                i + 91,
                n=6,
            )
        self.fire = {}
        self.sparks = {}
        for i in range(count):
            u = x + width * rng.uniform(-0.46, 0.46)
            v = y + depth * rng.uniform(-0.3, 0.39)
            h = z + 0.007 * size
            w = size * rng.uniform(0.007, 0.019)
            high = size * rng.uniform(0.048, 0.120)
            phase = rng.uniform(0, TAU)
            art.frame = "@flame" + str(i)
            self.fire[art.frame] = ((u, v, h), phase, high)
            art.lathe(
                "orange",
                (0, 0, 0),
                [
                    (w * 0.82, -0.004),
                    (w, 0.19 * high),
                    (w * 0.48, 0.45 * high),
                    (w * 0.31, 0.72 * high),
                    (0.0003, high),
                ],
                n=7,
            )
            art.lathe(
                "light_tip",
                (0, 0.002, 0),
                [
                    (w * 0.6, -0.004),
                    (w, 0.09 * high),
                    (w * 0.61, 0.28 * high),
                    (0.0004, high * 0.51),
                ],
                n=8,
            )
            art.frame = "@spark" + str(i)
            self.sparks[art.frame] = ((u, v, h), phase, 0.10 + rng.random() * 0.099)
            art.cyl("fizzle", (0, 0, 0), size * 0.00072, size * 0.004, n=5)
        art.frame = "world"

    def animate(self, camera, t, level=1.0):
        wobble = math.sin
        for obj, name, mat in camera.dynamic:
            if name in self.fire:
                (x, y, z), p, h = self.fire[name]
                wave = (
                    0.36
                    + 0.20 * wobble(p + 8 * t)
                    + 0.16 * wobble(p + 16 * t)
                    + 0.08 * wobble(28 * t - p)
                )
                at = [x, y, z - h * (wave + 1.0 - level)] if level else [x, y, -5.0]
                R = rot(0.14 * wobble(7 * t + p), 0.22 * wobble(13 * t - p), p + 2 * t)
                obj.set_pose(at, R.ravel())
            elif name in self.sparks:
                (x, y, z), p, h = self.sparks[name]
                u = (t * (1.09 + h) + p) % 1
                x += 0.013 * wobble(8 * t + p) + 0.034 * u
                z = z + u * h if u < 0.72 and level else -5.0
                obj.set_pose((x, y, z), rot(y=0.28 * wobble(p + 8 * t)).ravel())
        return level * (
            0.94
            + 0.055 * wobble(8 * t)
            + 0.075 * wobble(16 * t + 1.1)
            + 0.026 * wobble(24.2 * t)
        )
