"""Surfaces with very many points, for things that are looked at from close by: turned and dented ones, scans that
are pressed into the shape of something plain, and what grows on them. All of it is only seen, never felt.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from functools import cache

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull

from haul.paint import Paint
from haul.shapes import Mesh, Model, Part, Skin, join, moved, parted, scaled
from haul.stuff import _halved, _noise, scan
from haul.things import Hold

# ---------------------------------------------------------------- surfaces with many points


def net(p: np.ndarray, around=False) -> Mesh:
    """A surface through rows of points. It looks outwards if they run against the clock, seen from above, and every row
    lies over the one before. `around` joins both ends of each row."""
    rows, columns = p.shape[:2]
    i, j = (n.ravel() for n in np.mgrid[: rows - 1, : columns if around else columns - 1])
    a, b = i * columns + j, i * columns + (j + 1) % columns
    return p.reshape(-1, 3), np.vstack([np.column_stack([a, b, b + columns]), np.column_stack([a, b + columns, a + columns])])


@cache
def globe(n: int) -> Mesh:
    """A ball with a radius of 1 and 12 n² triangles of about the same size."""
    a = np.tan(np.linspace(-1, 1, n + 1) * math.pi / 4)
    x, y = np.meshgrid(a, a, indexing="ij")
    one = np.ones_like(x)
    v, f = join(*(net(np.stack(side, axis=2)) for side in ((y, x, one), (x, y, -one), (one, y, x), (-one, x, y), (x, one, y), (y, -one, x))))
    v, same = np.unique((v / np.linalg.norm(v, axis=1, keepdims=True)).round(9), axis=0, return_inverse=True)
    return v, same.ravel()[f]


def lathe(line, sides=96) -> Mesh:
    """Turned from (radius, height) points that go up on its outside."""
    line, a = np.asarray(line, dtype=float), np.arange(sides) * math.tau / sides
    return net(np.stack([line[:, :1] * np.cos(a), line[:, :1] * np.sin(a), np.repeat(line[:, 1:], sides, axis=1)], axis=2), True)


def outward(v: np.ndarray, f: np.ndarray) -> np.ndarray:
    """Which way a surface faces at each of its points. Points at the same place count as one."""
    where = np.unique(v.round(6), axis=0, return_inverse=True)[1].ravel()
    flat, corners = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), where[f]
    out = np.stack([sum(np.bincount(corners[:, k], flat[:, axis], where.max() + 1) for k in range(3)) for axis in range(3)], axis=1)
    return (out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12))[where]


def humps(p: np.ndarray, wide: float, seed: int, times=3) -> np.ndarray:
    """Uneven relief between about -1 and 1, with humps that are so `wide` and smaller ones on them."""
    return sum((2 * _noise(p / (wide / 2**k), seed + k) - 1) / 1.7**k for k in range(times))


def folds(p: np.ndarray, wide: float, seed: int, sharp=0.18) -> np.ndarray:
    """1 along crooked lines that part a surface into fields so `wide`, and 0 away from them."""
    return np.exp(-(((2 * _noise(p / wide, seed) - 1) / sharp) ** 2))


def shaded(mesh: Mesh, number: np.ndarray, paints: Sequence[Paint]) -> Model:
    """A mesh whose faces have different paints, by their numbers. Or by those of its points: whole numbers, or, for two
    paints that meet in a clean line, any number between 0 and 1 that passes 0.5 where the second one begins."""
    v, f, number = np.asarray(mesh[0]), np.asarray(mesh[1]), np.asarray(number)
    if number.dtype.kind == "f" and len(number) == len(v):
        return [Part(half, colour) for half, colour in zip(parted(mesh, number - 0.5), paints) if half is not None]
    number = np.median(number[f], axis=1) if len(number) == len(v) else number
    return [Part((v, f[number == k]), colour) for k, colour in enumerate(paints) if (number == k).any()]


def patchy(field: np.ndarray, above: float) -> np.ndarray:
    """For `shaded`: the second paint begins where a field of the points passes some height."""
    return np.clip(0.5 + np.asarray(field, dtype=float) - above, 0, 1)


# ---------------------------------------------------------------- scans, and what grows on them


def reach(points: np.ndarray, ways: np.ndarray, sharp=0.0) -> np.ndarray:
    """How far the hull of some points around the origin extends, each way. With `sharp` its edges are rounded
    off, the less the higher that is."""
    planes = np.unique(ConvexHull(points).equations.round(5), axis=0)
    toward = np.maximum(ways @ (planes[:, :-1] / -planes[:, -1:]).T, 0)
    return 1 / (toward.max(axis=1) if not sharp else (toward**sharp).sum(axis=1) ** (1 / sharp))


def centre(body: Mesh) -> np.ndarray:
    return (body[0].min(axis=0) + body[0].max(axis=0)) / 2


def worn(body: Mesh, n=44, sharp=12.0) -> Mesh:
    """A convex body with round edges and many points."""
    ways, f = globe(n)
    return centre(body) + ways * reach(body[0] - centre(body), ways, sharp)[:, None], f


def thinned(mesh: Skin, cell: float) -> Skin:
    """A scan with fewer triangles: all its corners within the same small cube become one."""
    v, f = mesh
    links = coo_matrix((np.ones(2 * len(f)), (f[:, :2].T.ravel(), f[:, 1:].T.ravel())), (len(v), len(v)))
    piece = connected_components(links, directed=False)[1]  # of the photograph, which is cut up
    where = np.unique(np.floor(v / cell).astype(int), axis=0, return_inverse=True)[1].ravel()
    key, mine = np.unique(np.column_stack([where, piece]), axis=0, return_inverse=True)

    def mean(x, by):
        return np.stack([np.bincount(by, column) for column in x.T], axis=1) / np.maximum(np.bincount(by), 1)[:, None]

    f = mine.ravel()[f]
    a, b, c = key[f, 0].T
    n = mean(mesh.normals, mine.ravel())
    return Skin(mean(v, where)[key[:, 0]], f[(a != b) & (b != c) & (c != a)], mean(mesh.uv, mine.ravel()), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9))


def pressed(name: str, body: Mesh, hold: Hold | None = None, only=None, turn=(0.0, 0.0, 0.0), deep=0.008, cell=0.0, **more) -> Part:
    """A scan of something round, such as a stone, pressed into the shape of a plain convex body of ours, so that a hand
    that holds the body touches the scan. Its dents are up to `deep`, and shallow where fingers are. With `cell` it gets
    fewer triangles: none smaller than that."""
    model = scan(name, only=only, back=False, **more)
    if not all(isinstance(p.mesh, Skin) for p in model):  # it is not on this computer
        return Part(body, model[0].colour)
    v, f = mesh = moved(join(*(p.mesh for p in model)), (0, 0, 0), *turn)
    size, middle = np.ptp(v, axis=0), centre(body)
    v = (v - v.min(axis=0) - size / 2) * np.ptp(body[0], axis=0) / size
    ways = v / np.linalg.norm(v, axis=1, keepdims=True)
    far = reach(body[0] - middle, ways)
    behind = far * (1 - np.linalg.norm(v, axis=1) / reach(v, ways))
    most = deep
    if hold:
        most = np.clip(0.4 * (np.linalg.norm((middle + far[:, None] * ways - hold.at)[:, [0, 2]], axis=1) - 0.010), 0.0015, deep)
    v = middle + ways * (far - most * np.tanh(behind / most))[:, None]
    skin = Skin(v, f, mesh.uv, outward(v, f))
    return Part(thinned(skin, cell) if cell else skin, model[0].colour)


def crust(stone: Mesh, where: Callable, high: Callable, fine=0.0010) -> Mesh:
    """What has grown on a stone: its own surface, divided finely, wherever `where` is above 0, and lifted by
    `high`. `where` gets places and says how many metres they are inside; `high` gets both."""
    v, same = np.unique(np.asarray(stone[0], dtype=float).round(6), axis=0, return_inverse=True)
    f = same.ravel()[np.asarray(stone[1])]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    n = outward(v, f)
    for _ in range(6):
        long = np.linalg.norm(v[f] - v[np.roll(f, 1, axis=1)], axis=2).max(axis=1)
        keep = where(v)[f].max(axis=1) > -long
        f, long = f[keep], long[keep]
        used, f = np.unique(f, return_inverse=True)
        v, n, f = v[used], n[used], f.reshape(-1, 3)
        if not len(f) or np.median(long) < 1.5 * fine:
            break
        v, f, n, _ = _halved(v, f, n, None)
    inside = where(v)
    used, f = np.unique(f[(inside[f] > 0).all(axis=1)], return_inverse=True)
    v, n, inside = v[used], n[used] / np.maximum(np.linalg.norm(n[used], axis=1, keepdims=True), 1e-12), inside[used]
    v = v + n * high(v, inside)[:, None]
    return np.column_stack([v[:, :2], np.maximum(v[:, 2], 0)]), f.reshape(-1, 3)


def some_of(stone: Mesh, where: Callable, count: int, rng) -> np.ndarray:
    """Which corners of a stone something shall grow on: random ones where `where` is above 0."""
    v = np.asarray(stone[0], dtype=float)
    inside = np.where(v[:, 2] > 0.006, where(v), -1.0)
    return rng.choice(np.flatnonzero(inside > min(0.0, inside.max() - 1e-9)), count)


def grown(shapes: Sequence[Mesh], stone: Mesh, where: Callable, count: int, size: tuple[float, float], rng, lean=0.25, up=0.0, sunk=0.15) -> Mesh:
    """Copies of small shapes, one unit big and standing on z = 0, that grow out of a stone wherever `where` is
    above 0. There are more small ones than large ones."""
    v, f = np.asarray(stone[0], dtype=float), np.asarray(stone[1])
    some = some_of(stone, where, count, rng)
    out = outward(v, f)[some] + rng.normal(0, lean, (count, 3)) + (0, 0, up)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    sizes = size[0] + (size[1] - size[0]) * rng.uniform(size=count) ** 2.5
    return join(*(standing(scaled(shapes[k % len(shapes)], s), at - sunk * s * way, way, rng.uniform(0, math.tau)) for k, (at, way, s) in enumerate(zip(v[some], out, sizes))))


def standing(mesh: Mesh, at, way, turn=0.0) -> Mesh:
    """Something that stands on z = 0, put on a surface that faces some way."""
    x, y, z = way
    return moved(moved(mesh, yaw=turn), at, math.atan2(y, x), math.acos(max(-1.0, min(1.0, z))))
