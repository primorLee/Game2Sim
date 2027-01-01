"""Shapes for what has grown or hangs: surfaces through a grid of points, smooth lines, cloth, straw, and
letters on something that is bent. Only for what is seen; what can be touched is built of haul.shapes.
"""

from __future__ import annotations

import math

import numpy as np

from haul.paint import Paint
from haul.shapes import Mesh, Model, Part, Skin, block, join, moved
from haul.stuff import wide_of


def curve(points, count: int) -> np.ndarray:
    """A smooth line through some points."""
    p = np.asarray(points, dtype=float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, len(p) - 3, count)
    k = np.minimum(t.astype(int), len(p) - 4)
    u = (t - k)[:, None]
    a, b, c, d = (p[k + i] for i in range(4))
    return 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u**2 + (3 * b - a - 3 * c + d) * u**3)


def beam(start, end, thick=0.08, deep=None) -> Mesh:
    """A square timber from one point to another."""
    a, b = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
    long = float(np.linalg.norm(b - a))
    way = (b - a) / long
    yaw, up = math.atan2(way[1], way[0]), math.asin(max(-1.0, min(1.0, way[2])))
    return moved(block((long / 2, (deep or thick) / 2, thick / 2)), (a + b) / 2, yaw, -up)


def normals_of(grid: np.ndarray, back: bool = False) -> np.ndarray:
    """The normals of a surface through rows and columns of points."""
    out = np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1))
    return out / np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-9) * (-1 if back else 1)


def sheet(grid: np.ndarray, normals: np.ndarray, uv: np.ndarray, back: bool = False) -> Skin:
    """A surface through rows and columns of points."""
    high, wide = grid.shape[:2]
    j, k = (n.ravel() for n in np.mgrid[: high - 1, : wide - 1])
    a = j * wide + k
    b, c, d = a + 1, a + wide + 1, a + wide
    faces = np.vstack([np.column_stack([a, c, b]), np.column_stack([a, d, c])])
    return Skin(grid.reshape(-1, 3), faces[:, ::-1] if back else faces, uv.reshape(-1, 2), normals.reshape(-1, 3))


def blades(at: np.ndarray, to: np.ndarray, long: np.ndarray, rng, wide=0.0016) -> Mesh:
    """Thin straws, each from a point in some direction."""
    to = to / np.linalg.norm(to, axis=1, keepdims=True)
    side = np.cross(to, rng.normal(0, 1, to.shape))
    side *= wide / np.linalg.norm(side, axis=1, keepdims=True)
    end = at + to * long[:, None]
    v = np.stack([at - side, at + side, end + 0.7 * side, end - 0.7 * side], axis=1).reshape(-1, 3)
    f = np.arange(len(at))[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]])
    return v, f.reshape(-1, 3)


def printed(mesh: Mesh, on: Mesh) -> Mesh:
    """Letters that look along +y, laid onto whatever is there."""
    v, f = mesh
    corners = v[f]
    for _ in range(2):  # smaller triangles follow it better
        p, q, r = corners.transpose(1, 0, 2)
        pq, qr, rp = (p + q) / 2, (q + r) / 2, (r + p) / 2
        corners = np.concatenate([np.stack(t, axis=1) for t in ((p, pq, rp), (pq, q, qr), (rp, qr, r), (pq, qr, rp))])
    v, ground = corners.reshape(-1, 3).copy(), np.asarray(on[0])
    for row in v:
        near = np.hypot(ground[:, 0] - row[0], ground[:, 2] - row[2])
        front = ground[:, 1] > np.median(ground[:, 1])
        close = np.argsort(np.where(front, near, 9.0))[:4]
        row[1] = float(np.average(ground[close, 1], weights=1 / (near[close] + 1e-3))) + 0.003
    return v, np.arange(len(v)).reshape(-1, 3)


def awning(x, back, front, drop: float, colours, count: int, wood: Paint, pointed=False) -> Model:
    """Striped cloth from -x to x between two bars, each given as its y and z. It sags a little, and its edge hangs down."""
    fine = 12
    u = np.linspace(-1, 1, count * fine + 1)
    t = np.linspace(0, 1, 13)[:, None]
    sag = 0.030 * np.sin(np.pi * t) * (0.65 + 0.35 * np.abs(np.sin(1.5 * np.pi * u))) + 0.004 * np.sin(9 * np.pi * u) * t
    top = np.dstack(np.broadcast_arrays(x * u, back[0] + (front[0] - back[0]) * t, back[1] + (front[1] - back[1]) * t - sag))
    k = np.abs(2 * ((u + 1) / 2 * count % 1.0) - 1)  # 1 where two stripes meet, 0 in the middle of each
    long = drop * (0.25 + 0.75 * (1 - k) if pointed else 0.50 + 0.50 * np.sqrt(1 - np.minimum(k, 1) ** 2))
    s = np.linspace(0, 1, 7)[1:, None]
    edge = np.dstack(np.broadcast_arrays(x * u, front[0] + 0.006 + 0.020 * s * np.sin(11 * u + 2.0 * np.sin(5 * u)) + 0.010 * s, front[1] - 0.004 * np.sin(9 * np.pi * u) - long * s))
    grid = np.vstack([top, edge])
    normals = normals_of(grid)
    gone = np.vstack([np.zeros((1, grid.shape[1])), np.cumsum(np.linalg.norm(np.diff(grid, axis=0), axis=2), axis=0)])
    found: dict[int, list] = {}
    for i in range(count):
        part = slice(None), slice(i * fine, (i + 1) * fine + 1)
        colour = colours[i % len(colours)]
        uv = np.dstack([grid[..., 0], -gone])[part] / wide_of(colour)
        found.setdefault(i % len(colours), []).append(sheet(grid[part], normals[part], uv))
    bar = [beam((-x, front[0] - 0.02, front[1] - 0.022), (x, front[0] - 0.02, front[1] - 0.022), 0.034), beam((-x, back[0], back[1] - 0.022), (x, back[0], back[1] - 0.022), 0.034)]
    return [*(Part(mesh, colours[i]) for i, some in found.items() for mesh in some), Part(join(*bar), wood)]
