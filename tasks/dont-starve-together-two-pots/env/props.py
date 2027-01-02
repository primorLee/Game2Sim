"""Static set dressing outside the manipulation lanes."""

import math
import random

import numpy as np

from env.mesh import rot


def basil(w, where, radius, seed, clay="ad5830"):
    rng = random.Random(seed)
    w.local(where)
    r = radius
    w.lathe(
        (0, 0, 0),
        [
            (0.0, 0.0),
            (0.66 * r, 0),
            (0.69 * r, 0.038 * r),
            (0.95 * r, 1.22 * r),
            (r, 1.24 * r),
            (r, 1.41 * r),
            (0.95 * r, 1.45 * r),
            (0.85 * r, 1.45 * r),
            (0.85 * r, 1.27 * r),
        ],
        clay,
        rough=0.72,
        n=32,
    )
    w.cyl((0, 0, 1.3 * r), 0.85 * r, 0.04 * r, "39281b", n=28, rough=0.85)
    for j in range(24):
        direction = 2.399 * j + 0.23
        cs, sn = math.cos(direction), math.sin(direction)
        tilt = rng.uniform(0.35, 1.6)
        length = rng.uniform(1.1, 1.85)
        x, y = 0.29 * r * cs, 0.29 * r * sn
        base = np.array([x, y, 1.29 * r])
        tip = base + np.array([cs * tilt, sn * tilt, length]) * r
        w.line(base, tip, 0.018 * r, "598340", n=6)
        for k in (1, -1):
            center = tip + [cs * 0.15 * r, sn * 0.15 * r, (-0.16 - 0.24 * k) * r]
            R = rot(direction + 0.96 * k) @ rot(-rng.uniform(0.03, 0.86), 1)
            w.ball(
                center,
                (0.60 * r, 0.23 * r, 0.063 * r),
                rng.choice(["477c3b", "47651e", "738c38", "8ba54d", "336142", "426e39"]),
                n=10,
                R=R,
                tex=7,
            )
    w.local()


def fastener(w, point, radius=0.004):
    w.cyl(point, radius, 0.0015, "a79c82", n=12, metal=0.82, rough=0.49)
    w.box(np.asarray(point) + [0, 0, 0.0008], (radius * 1.6, radius * 0.22, 0.0003), "49473b", r=0)


def mount(w):
    w.local()
    for y in (-0.063, 0.063):
        for x in (-0.048, 0.048):
            fastener(w, [x, y, 0.003], 0.0065)
    w.box((0, 0, 0.001), (0.155, 0.161, 0.003), "787977", r=0.0013, metal=0.83)
    w.local()
