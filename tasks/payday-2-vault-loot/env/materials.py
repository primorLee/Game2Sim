"""Architectural palette and small batch modeller. All part dimensions are SI."""

import itertools
from functools import lru_cache
from math import cos, pi, sin

import numpy as np

from env.hardware import pipe, put, screw
from env.paint import paint
from env.shapes import (
    Part,
    block,
    cylinder,
    ellipsoid,
    merged,
    moved,
    placed,
    ring,
    rounded_block,
    turned,
)
from env.stuff import ROOT, real, scan

STEEL = real("Metal009", "a2a6aa", rough=0.34, metal=0.95, wide=0.75, bump=0.42)
SATIN = real("Metal009", "888e92", rough=0.39, metal=0.90, wide=0.47, bump=0.50)
CHROME = real("Metal063", "d2d4d4", rough=0.19, metal=0.99, wide=0.42, bump=0.34)
DARK = real("Metal009", "343b40", rough=0.33, metal=0.82, wide=0.48, bump=0.42)
BRASS = real("Metal035", "ceaa70", rough=0.31, wide=0.36, bump=0.43)
RUBBER = real("leather_white", "171a1f", wide=0.17, rough=0.69, bump=0.51)
CARBON = real("Plastic010", "24272b", rough=0.41, wide=0.24, bump=0.45)
BLACK = paint("101316", rough=0.4)
INK = paint("1c3435", rough=0.45)
PAPER = paint("dedacb", rough=0.74)
WHITE = real("Plastic010", "dddcd6", rough=0.33, wide=0.32, bump=0.15, coat=0.36)
WALNUT = real("rosewood_veneer1", "67432f", rough=0.365, wide=1.8, coat=0.38, bump=0.42, lay="grain")
STONE = real("marble_01", "d5cbb8", rough=0.325, coat=0.29, wide=1.8, bump=0.32)
FLOOR = real("marble_01", "bcb8ae", rough=0.24, wide=3.6, coat=0.63, bump=0.17)
ONYX = real("marble_01", "243836", rough=0.235, wide=2.25, coat=0.64, bump=0.24)
CEMENT = real("concrete_floor_02", "898987", rough=0.62, wide=2.8, bump=0.70)
PLASTER = real("grey_plaster_02", "dcd5c9", rough=0.77, wide=1.65, bump=0.27)
GLASS = paint("c5e6dd", clear=0.90, rough=0.09)
LENS = paint("101722", rough=0.08, metal=0.42, coat=0.98)
LAMP = paint("fff1d3", glow=5.4, rough=0.26)
LED = paint("d4f1ff", glow=4.8, rough=0.24)
AMBER = paint("ffb24b", glow=2.2)
GREEN = paint("47f2a5", glow=2.2)
RED = paint("ff1510", glow=4.6)
SIGNAL = real("Plastic010", "bd281c", rough=0.35, wide=0.24, coat=0.5)
YELLOW = real("Plastic010", "e3aa47", rough=0.49)
FACING_WEST = -pi / 2


@lru_cache(maxsize=256)
def letters(text, weight):
    """Triangle faces of Apache-licensed lettering, including counters in closed glyphs."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath

    font = ROOT / "fonts" / f"Roboto-{weight}.ttf"
    polygons = TextPath((0, 0), text, size=64, prop=FontProperties(fname=font)).to_polygons()
    # Sweep between successive outline vertices. Each strip contains trapezoids,
    # including the two sides of a counter. Unconstrained triangles would cut
    # through the edges of narrow strokes.
    points = np.concatenate(polygons)
    points = (points - (points.max(axis=0) + points.min(axis=0)) / 2) / np.ptp(points[:, 1])
    edges = np.concatenate(
        [np.arange(len(r) - 1) + i for r, i in zip(polygons, np.cumsum([0] + [len(p) for p in polygons[:-1]]))]
    )
    a, b = points[edges], points[edges + 1]
    heights = np.unique(points[:, 1])
    vertices, faces = [], []
    for lo, hi in itertools.pairwise(heights):
        if hi - lo < 1e-8:
            continue
        mid = (lo + hi) / 2
        use = (a[:, 1] < mid) != (b[:, 1] < mid)
        left, right = a[use], b[use]
        slope = (right[:, 0] - left[:, 0]) / (right[:, 1] - left[:, 1])
        x = left[:, 0] + (mid - left[:, 1]) * slope
        dx = (hi - lo) * 0.5 * slope
        for i, j in np.argsort(x).reshape(-1, 2):
            k = len(vertices)
            vertices.extend(
                ((x[i] - dx[i], 0, lo), (x[j] - dx[j], 0, lo), (x[j] + dx[j], 0, hi), (x[i] + dx[i], 0, hi))
            )
            if vertices[-3][0] - vertices[-4][0] > 1.0e-8:
                faces.append((k, k + 1, k + 2))
            if vertices[-2][0] - vertices[-1][0] > 1.0e-8:
                faces.append((k, k + 2, k + 3))
    return np.asarray(vertices), np.asarray(faces)


class Parts(list):
    def add(self, mat, *meshes):
        self.extend(Part(mesh, mat) for mesh in meshes)

    def box(self, mat, xyz, half, bevel=0.0, **angles):
        shape = rounded_block(half, bevel, steps=4) if bevel else block(half)
        self.add(mat, moved(shape, xyz, **angles))

    def panel(self, mat, b):
        p, q = np.array(b[:3]), np.array(b[3:])
        self.box(mat, (p + q) / 2, (q - p) / 2)

    def disc(self, mat, xyz, r, half, n=36, axis=(0, 0, 1)):
        self.add(mat, put(cylinder(r, half, sides=n), xyz, axis))

    def globe(self, mat, xyz, radii, **angles):
        self.add(mat, moved(ellipsoid(radii, rings=14, sides=28), xyz, **angles))

    def lathe(self, mat, profile, at=(0, 0, 0), n=48, axis=(0, 0, 1)):
        self.add(mat, put(turned(profile, n), at, axis))

    def rim(self, mat, xyz, r, thick, n=48, axis=(0, 0, 1)):
        self.add(mat, put(ring(r, thick, sides=n, around=10), xyz, axis))

    def line(self, mat, pts, radius, bend=0, sides=10):
        self.add(mat, pipe(pts, radius, bend, sides))

    def fastener(self, xyz, axis, r=0.008, mat=CHROME):
        self.add(mat, put(screw(r, r * 0.52, 12), xyz, axis))

    def label(self, text, xyz, height, mat=PAPER, yaw=0.0, weight="Bold", roll=0.0):
        v, f = letters(text, weight)
        self.add(mat, moved((v * height, f), xyz, yaw=yaw, roll=roll))

    def put(self, model, xyz, yaw=0.0, lean=0.0, roll=0.0):
        self.extend(placed(model, xyz, yaw, lean, roll))

    def plant(self, at, high):
        self.put(scan("potted_plant_02", (None, None, high), back=False), at)

    def done(self):
        return merged(self)


def bolt_circle(p, x, y, z, r, count, size=0.012):
    for i in range(count):
        a = 2 * pi * i / count
        p.fastener((x, y + r * cos(a), z + r * sin(a)), (-1, 0, 0), size)
