"""Procedural visual meshes in metres. Batches share a material and a rigid frame.

All positions are local to a MuJoCo body unless they are scenery in world space.
No camera-dependent placement, baked robot poses or photographic backplates.
"""

import math
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

I3 = np.eye(3)
TAU = 2 * math.pi


def unit(a):
    a = np.asarray(a, dtype=float)
    return a / np.maximum(1e-10, np.linalg.norm(a, axis=-1, keepdims=True))


def rot(x=0, y=0, z=0):
    sx, sy, sz = np.sin((x, y, z))
    cx, cy, cz = np.cos((x, y, z))
    return np.array(
        (
            (cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz),
            (cy * sz, sx * sy * sz + cx * cz, cx * sy * sz - sx * cz),
            (-sy, sx * cy, cx * cy),
        )
    )


def along(axis):
    z = unit(axis)
    x = unit(np.cross([0, 1, 0] if abs(z[1]) < 0.95 else [1, 0, 0], z))
    return np.stack((x, np.cross(z, x), z), axis=1)


@dataclass(frozen=True)
class Finish:
    color: str
    metal: float = 0
    rough: float = 0.72
    texture: str = ""
    repeat: float = 0.42
    glow: float = 0
    normal: bool = True
    tint_only: bool = False


@lru_cache(maxsize=64)
def grid(height, width):
    k = np.arange(height * width, dtype=np.int32).reshape(height, width)[:-1, :-1].ravel()
    return (k[:, None] + np.array([0, 1, 1 + width, 0, 1 + width, width])).reshape(-1, 3)


@lru_cache(maxsize=512)
def cube(size, bevel):
    half = np.array(size) * 0.5
    b = min(bevel, half.min() * 0.89)
    r = half - b

    def axis(i):
        h = half[i]
        return [-h, -h + b, h - b, h] if b > 0 else [-h, h]

    result = []
    for k in range(3):
        i, j = (k + 1) % 3, (k + 2) % 3
        u, v = np.meshgrid(axis(i), axis(j))
        for sign in (-1, 1):
            p = np.zeros((u.size, 3))
            p[:, k] = half[k] * sign
            p[:, i] = u.ravel() * sign
            p[:, j] = v.ravel()
            if b > 0:
                core = np.clip(p, -r, r)
                n = unit(p - core)
                p = core + b * n
            else:
                n = np.zeros_like(p)
                n[:, k] = sign
            uv = p[:, [i, j]] * (sign, 1)
            result.append((p, n, uv, grid(*u.shape)))
    return merge(result)


def merge(chunks):
    pts, norms, uv, tri = zip(*chunks)
    offsets = np.cumsum([0] + [len(v) for v in pts[:-1]])
    return (
        np.concatenate(pts),
        np.concatenate(norms),
        np.concatenate(uv),
        np.concatenate([f + off for off, f in zip(offsets, tri)]),
    )


class Design:
    """Describe a scene once. Transform each batch with measured body poses."""

    def __init__(self):
        self.finishes = {}
        self.chunks = defaultdict(list)
        self.frame = "world"
        self.effects = {}
        self.lights = []

    def finish(self, key, *args, **kwargs):
        self.finishes[key] = Finish(*args, **kwargs)

    def light(
        self,
        key,
        pos,
        color,
        intensity,
        radius,
        *,
        aim=None,
        shadow=False,
        cutoff=180,
        bulb=0.03,
        resolution=1024,
    ):
        self.lights.append(
            (key, pos, color, intensity, radius, aim, shadow, cutoff, bulb, resolution)
        )

    def add(self, mat, geom, center=(0, 0, 0), R=None, uvshift=(0, 0)):
        p, n, uv, f = geom
        if R is not None:
            p, n = p @ R.T, n @ R.T
        self.chunks[(self.frame, mat)].append((p + center, n, uv + uvshift, f))

    def box(self, mat, pos, size, b=0.0, R=None, *, uv=None):
        if uv is None:
            # Position-dependent grain avoids repeating knots on every plank.
            uv = (pos[0] + 0.42 * pos[2], pos[1] + 0.69 * pos[2])
        self.add(mat, cube(tuple(size), b), pos, R, uv)

    def rod(self, mat, a, b, radius, n=12, r2=None, bevel=0):
        v = np.subtract(b, a)
        self.cyl(
            mat,
            (np.asarray(a) + b) * 0.5,
            radius,
            np.linalg.norm(v),
            n=n,
            R=along(v),
            r2=r2,
            b=bevel,
        )

    def beam(self, mat, a, b, w, d, bevel=0):
        v = np.subtract(b, a)
        self.box(mat, (np.asarray(a) + b) * 0.5, (w, d, np.linalg.norm(v)), bevel, along(v))

    def cyl(self, mat, pos, r, h, *, n=24, R=None, b=0, r2=None):
        r2 = r if r2 is None else r2
        b = min(b, h * 0.37, r * 0.7, r2 * 0.7)
        path = (
            [(r - b, -h * 0.5), (r, -h * 0.5 + b), (r2, h * 0.5 - b), (r2 - b, h * 0.5)]
            if b > 0
            else [(r, -h * 0.5), (r2, h * 0.5)]
        )
        self.lathe(mat, pos, path, n=n, R=R, caps=True)

    def lathe(self, mat, pos, path, *, n=32, R=None, caps=False):
        """Surface of revolution. Profile is a list of (radius, z) pairs."""
        angle = np.linspace(0, TAU, n + 1)
        cs = np.column_stack((np.cos(angle), np.sin(angle)))
        r, z = np.asarray(path).T
        dr, dz = np.gradient(r), np.gradient(z)
        p = np.empty((len(path), n + 1, 3))
        p[:, :, :2] = r[:, None, None] * cs
        p[:, :, 2] = z[:, None]
        normal = np.empty_like(p)
        normal[:, :, :2] = dz[:, None, None] * cs
        normal[:, :, 2] = -dr[:, None]
        uv = np.stack(np.meshgrid(angle * np.max(r), z), axis=2)
        self.add(
            mat,
            (
                p.reshape(-1, 3),
                unit(normal).reshape(-1, 3),
                uv.reshape(-1, 2),
                grid(len(path), n + 1),
            ),
            pos,
            R,
            (pos[0], pos[2]),
        )
        if caps:
            for j, sign in [(0, -1), (-1, 1)]:
                xy = cs[:-1] * r[j]
                face = np.column_stack((xy, np.full(n, z[j])))
                tri = np.column_stack(
                    (np.zeros(n - 2, int), np.arange(1, n - 1), np.arange(2, n))
                )
                norm = np.tile((0.0, 0.0, sign), (n, 1))
                self.add(mat, (face, norm, xy, tri[:, ::sign]), pos, R, (pos[0], pos[1]))

    def ring(self, mat, pos, radius, tube, R=None, n=24):
        a = np.linspace(0, TAU, 9)
        self.lathe(
            mat, pos, np.column_stack((radius + tube * np.cos(a), tube * np.sin(a))), n=n, R=R
        )

    def stone(self, mat, pos, size, seed, *, R=None, n=7, jag=0.19):
        """Facet normals and a closed irregular hull, for rocks, ore and charcoal."""
        rng = np.random.default_rng(seed)
        rings = []
        for height, base in ((-0.5, 0.61), (-0.12, 1), (0.31, 0.84), (0.5, 0.45)):
            a = (np.arange(n) + rng.uniform(-0.15, 0.15, n)) * TAU / n
            radius = 0.5 * base * rng.uniform(1 - jag, 1 + jag, n)
            rings.append(
                np.column_stack(
                    (
                        np.cos(a) * radius,
                        np.sin(a) * radius,
                        height + rng.uniform(-0.04, 0.04, n),
                    )
                )
            )
        v = np.concatenate(rings) * size
        tri = []
        for j in range(3):
            for i in range(n):
                a, b = j * n + i, j * n + (i + 1) % n
                tri += [(a, b, b + n), (a, b + n, a + n)]
        for i in range(1, n - 1):
            tri += [(0, i + 1, i), (3 * n, 3 * n + i, 3 * n + i + 1)]
        self.facets(mat, v[np.asarray(tri)], pos, R)

    def facets(self, mat, tri, pos=(0, 0, 0), R=None):
        p = np.asarray(tri, dtype=float)
        n = unit(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]))
        uv = p[:, :, [0, 1]].copy()
        wall = abs(n[:, 2]) < 0.65
        uv[wall, :, 0] = p[wall, :, 0] + p[wall, :, 1]
        uv[wall, :, 1] = p[wall, :, 2]
        self.add(
            mat,
            (
                p.reshape(-1, 3),
                np.repeat(n, 3, axis=0),
                uv.reshape(-1, 2),
                np.arange(p.size // 3).reshape(-1, 3),
            ),
            pos,
            R,
            (pos[0], pos[2]),
        )

    def batches(self):
        for (frame, mat), chunks in self.chunks.items():
            yield frame, mat, merge(chunks)
