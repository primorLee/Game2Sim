"""Building blocks for models. A mesh is a (vertices, faces) pair, a model a list of parts.

Sizes are metres, z is up. Faces are counter-clockwise seen from outside.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

from haul.paint import Paint

Mesh = tuple[np.ndarray, np.ndarray]


class Skin(tuple):
    """A mesh that also knows, for each of its vertices, where it lies in its photographs (`uv`, from
    their lower left corner) and which way the surface faces there. Scanned models are made of these."""

    uv: np.ndarray
    normals: np.ndarray

    def __new__(cls, vertices, faces, uv, normals):
        self = super().__new__(cls, (np.asarray(vertices), np.asarray(faces)))
        self.uv, self.normals = np.asarray(uv), np.asarray(normals)
        return self


class Part(NamedTuple):
    mesh: Mesh
    colour: Paint


Model = list[Part]


class Box(NamedTuple):
    """A solid block for physics, never drawn."""

    half: tuple[float, float, float]
    center: tuple[float, float, float]
    yaw: float = 0.0


# ---------------------------------------------------------------- putting meshes together


def join(*meshes: Mesh) -> Mesh:
    vertices, faces, offset = [], [], 0
    for v, f in meshes:
        vertices.append(v)
        faces.append(np.asarray(f) + offset)
        offset += len(v)
    if all(isinstance(mesh, Skin) for mesh in meshes):
        uv, normals = (np.concatenate([getattr(mesh, name) for mesh in meshes]) for name in ("uv", "normals"))
        return Skin(np.concatenate(vertices), np.concatenate(faces), uv, normals)
    return np.concatenate(vertices), np.concatenate(faces)


def moved(mesh: Mesh, offset=(0, 0, 0), yaw=0.0, lean=0.0, roll=0.0) -> Mesh:
    """Roll about x first, then lean about y, then turn about z, then shift."""
    v, f = mesh
    turn = _about(2, yaw) @ _about(1, lean) @ _about(0, roll)
    there = np.asarray(v) @ turn.T + np.asarray(offset, dtype=float)
    return Skin(there, f, mesh.uv, mesh.normals @ turn.T) if isinstance(mesh, Skin) else (there, f)


def scaled(mesh: Mesh, factors) -> Mesh:
    v, f = mesh
    factors = np.broadcast_to(np.asarray(factors, dtype=float), 3)
    flipped = np.prod(factors) < 0
    faces = np.asarray(f)[:, ::-1] if flipped else f
    if isinstance(mesh, Skin):
        normals = mesh.normals / factors
        return Skin(np.asarray(v) * factors, faces, mesh.uv, normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9))
    return np.asarray(v) * factors, faces


def placed(model: Model, offset=(0, 0, 0), yaw=0.0, lean=0.0, roll=0.0) -> Model:
    return [Part(moved(p.mesh, offset, yaw, lean, roll), p.colour) for p in model]


def merged(*models: Model) -> Model:
    """One model, with a single part for every colour."""
    by_colour: dict[Paint, list[Mesh]] = {}
    for model in models:
        for mesh, colour in model:
            by_colour.setdefault(colour, []).append(mesh)
    return [Part(join(*meshes), colour) for colour, meshes in by_colour.items()]


def bounds(model: Model) -> tuple[np.ndarray, np.ndarray]:
    points = np.concatenate([p.mesh[0] for p in model])
    return points.min(axis=0), points.max(axis=0)


def shapes_in(f: np.ndarray) -> np.ndarray:
    """Where in a list of faces each separate shape begins that was joined to the others, and the end."""
    before = np.maximum.accumulate(f.max(axis=1))
    after = np.minimum.accumulate(f.min(axis=1)[::-1])[::-1]
    return np.concatenate([[0], np.flatnonzero(before[:-1] < after[1:]) + 1, [len(f)]])


def apart(mesh: Mesh) -> list[Mesh]:
    """The separate shapes that `join` has put together."""
    v, f = np.asarray(mesh[0]), np.asarray(mesh[1])
    begins = shapes_in(f)
    if len(begins) == 2:
        return [mesh]
    found = []
    for a, b in zip(begins[:-1], begins[1:]):
        low, high = f[a:b].min(), f[a:b].max() + 1
        found.append((v[low:high], f[a:b] - low))
    return found


def split(mesh: Mesh, high: float) -> tuple[Mesh | None, Mesh | None]:
    """What of a mesh is below a height and what is above it. Where it was cut it stays open."""
    return parted(mesh, np.asarray(mesh[0], dtype=float)[:, 2] - high)


def parted(mesh: Mesh, up: np.ndarray) -> tuple[Mesh | None, Mesh | None]:
    """What of a mesh is where some number of its points is below 0, and what is where it is above. Between two points
    it changes evenly, so the line of the cut may run through the middle of a face. Shapes that were joined still
    follow each other afterwards, so that each keeps the grain of its own wood."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    up = np.where(np.abs(up) < 1e-7, 0.0, up)
    sides = up[f]
    under, over = (sides <= 0).all(axis=1), (sides >= 0).all(axis=1)
    if under.all():
        return mesh, None
    if over.all():
        return None, mesh
    skin = isinstance(mesh, Skin)
    rows = np.hstack([v, mesh.uv, mesh.normals]) if skin else v
    apiece = ~under & ~over
    across, whence = f[apiece], np.flatnonzero(apiece)
    lower, upper = [(f[under], np.flatnonzero(under))], [(f[over & ~under], np.flatnonzero(over & ~under))]
    begins = shapes_in(f)
    if len(across):
        above, below = up[across] > 0, up[across] < 0
        alone = np.where(above.sum(axis=1) == 1, above.argmax(axis=1), below.argmax(axis=1))  # this corner comes first
        turn = (alone[:, None] + np.arange(3)) % 3
        a, b, c = np.take_along_axis(across, turn, axis=1).T
        ha, hb, hc = np.take_along_axis(up[across], turn, axis=1).T[..., None]
        first = len(rows) + np.arange(len(a))
        second = first + len(a)
        rows = np.vstack([rows, rows[a] + (rows[b] - rows[a]) * ha / (ha - hb), rows[a] + (rows[c] - rows[a]) * ha / (ha - hc)])
        single, double = np.column_stack([a, first, second]), np.vstack([np.column_stack([first, b, c]), np.column_stack([first, c, second])])
        rises, twice = ha[:, 0] > 0, np.tile(whence, 2)
        upper += [(single[rises], whence[rises]), (double[np.tile(~rises, 2)], twice[np.tile(~rises, 2)])]
        lower += [(single[~rises], whence[~rises]), (double[np.tile(rises, 2)], twice[np.tile(rises, 2)])]

    def made(some) -> Mesh:
        faces, old = (np.concatenate(column) for column in zip(*some))
        order = np.argsort(old, kind="stable")
        shape = np.searchsorted(begins, old[order], side="right")
        used, number = np.unique(faces[order], return_inverse=True)
        whose = np.empty(len(used), dtype=int)
        whose[number.ravel()] = np.repeat(shape, 3)
        rank = np.argsort(whose, kind="stable")
        place = np.empty(len(rank), dtype=int)
        place[rank] = np.arange(len(rank))
        mine, number = rows[used[rank]], place[number.reshape(-1, 3)]
        return Skin(mine[:, :3], number, mine[:, 3:5], mine[:, 5:] / np.maximum(np.linalg.norm(mine[:, 5:], axis=1, keepdims=True), 1e-9)) if skin else (mine, number)

    return made(lower), made(upper)


# ---------------------------------------------------------------- simple solids


def ellipsoid(radii, center=(0, 0, 0), rings=10, sides=16) -> Mesh:
    theta = np.linspace(0, np.pi, rings + 1)[1:-1]
    phi = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    middle = np.array(
        [[np.sin(t) * np.cos(p), np.sin(t) * np.sin(p), np.cos(t)] for t in theta for p in phi]
    )
    v = np.vstack([[0, 0, 1], middle, [0, 0, -1]]) * np.asarray(radii) + np.asarray(center)
    f, last = [], len(v) - 1
    for j in range(sides):
        k = (j + 1) % sides
        f.append([0, 1 + j, 1 + k])
        for i in range(rings - 2):
            a, b = 1 + i * sides, 1 + (i + 1) * sides
            f += [[a + j, b + j, b + k], [a + j, b + k, a + k]]
        f.append([last, last - sides + k, last - sides + j])
    return v, np.array(f)


def bumpy(radii, center=(0, 0, 0), amount=0.08, seed=0, rings=12, sides=18) -> Mesh:
    """An ellipsoid with soft dents and bumps, for things that grew or were torn."""
    v, f = ellipsoid((1, 1, 1), rings=rings, sides=sides)
    rng = np.random.default_rng(seed)
    waves = rng.normal(size=(5, 3)) * 2.2
    shift = rng.uniform(0, 2 * np.pi, 5)
    push = 1 + amount * np.mean(np.sin(v @ waves.T + shift), axis=1) * 2
    return v * push[:, None] * np.asarray(radii) + np.asarray(center), f


def prism(outline, bottom, top) -> Mesh:
    """A flat outline (counter-clockwise, seen from above) with thickness."""
    p = np.asarray(outline, dtype=float)
    n, c = len(p), p.mean(axis=0)
    low = np.column_stack([p, np.full(n, bottom)])
    high = np.column_stack([p, np.full(n, top)])
    v = np.vstack([low, high, [[*c, bottom], [*c, top]]])
    f = []
    for i in range(n):
        j = (i + 1) % n
        f += [[i, j, n + j], [i, n + j, n + i], [2 * n, j, i], [2 * n + 1, n + i, n + j]]
    return v, np.array(f)


def upright(outline, half_thickness: float) -> Mesh:
    """An outline in the x-z plane, with thickness along y."""
    v, f = prism(outline, -half_thickness, half_thickness)
    return np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]), f


def block(half, center=(0, 0, 0)) -> Mesh:
    x, y, z = half
    v, f = prism([(-x, -y), (x, -y), (x, y), (-x, y)], -z, z)
    return v + np.asarray(center), f


def rounded_block(half, radius: float, center=(0, 0, 0), steps=3) -> Mesh:
    """A box with round corners seen from above and bevelled top and bottom edges."""
    x, y, z = half
    bevel = min(radius, z) * 0.6
    layers = [(-z, bevel), (-z + bevel, 0.0), (z - bevel, 0.0), (z, bevel)]
    rows = [_round_rectangle(x - i, y - i, max(radius - i, 1e-4), steps) for _, i in layers]
    v = np.vstack([np.column_stack([r, np.full(len(r), h)]) for r, (h, _) in zip(rows, layers)])
    v, f = _skin(v, len(layers), len(rows[0]))
    return v + np.asarray(center), f


def cylinder(radius, half_height, center=(0, 0, 0), sides=24, top_radius=None) -> Mesh:
    """Upright. With `top_radius` it is a cone or a bucket."""
    top = radius if top_radius is None else max(top_radius, 1e-5)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = np.column_stack([np.cos(a), np.sin(a)])
    v = np.vstack(
        [
            np.column_stack([ring * radius, np.full(sides, -half_height)]),
            np.column_stack([ring * top, np.full(sides, half_height)]),
        ]
    )
    v, f = _skin(v, 2, sides)
    return v + np.asarray(center), f


def turned(profile, sides=48) -> Mesh:
    """Turn a closed (radius, height) profile about the z axis, as on a lathe.

    The profile runs counter-clockwise with the radius to the right and the height up.
    """
    p = np.asarray(profile, dtype=float)
    n = len(p)
    angle = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    v = np.array([[r * np.cos(a), r * np.sin(a), z] for a in angle for r, z in p])
    f = []
    for i in range(sides):
        a, b = i * n, ((i + 1) % sides) * n
        for j in range(n):
            k = (j + 1) % n
            f += [[a + j, b + j, b + k], [a + j, b + k, a + k]]
    return v, np.array(f)


def ring(radius, thickness, center=(0, 0, 0), sides=32, around=10) -> Mesh:
    """A torus lying flat."""
    a = np.linspace(0, 2 * np.pi, around, endpoint=False)
    profile = np.column_stack([radius + thickness * np.cos(a), thickness * np.sin(a)])
    v, f = turned(profile, sides)
    return v + np.asarray(center), f


def tube(points, radius, sides=10) -> Mesh:
    """A round bar along a line of points. `radius` may differ from point to point."""
    p = np.asarray(points, dtype=float)
    radii = np.broadcast_to(np.asarray(radius, dtype=float), len(p))
    along = np.gradient(p, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.cross(along[0], [0, 0, 1.0])
    if np.linalg.norm(side) < 1e-6:
        side = np.array([1.0, 0, 0])
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    rows = []
    for at, d, r in zip(p, along, radii):
        side = side - d * (side @ d)
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        rows.append(at + r * (np.cos(a)[:, None] * up + np.sin(a)[:, None] * side))
    v = np.vstack(rows)
    return _skin(v, len(p), sides)


def coin(radius, thickness, sides=24) -> Mesh:
    return cylinder(radius, thickness / 2, sides=sides)


# ---------------------------------------------------------------- shading


def corner_normals(vertices, faces, crease_deg: float = 40.0) -> np.ndarray:
    """One normal for every corner of every face: smooth on curves, sharp at edges."""
    v, f = np.asarray(vertices, dtype=float), np.asarray(faces)
    area = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    flat = area / np.maximum(np.linalg.norm(area, axis=1, keepdims=True), 1e-12)
    corners = f.ravel()
    around = np.argsort(corners, kind="stable")  # all corners, sorted by their vertex
    first = np.searchsorted(corners[around], np.arange(len(v) + 1))
    count = np.diff(first)[corners]
    # Pair every corner with all the faces around its vertex, then add up those that lie alike.
    corner = np.repeat(np.arange(len(corners)), count)
    step = np.arange(len(corner)) - np.repeat(np.cumsum(count) - count, count)
    face = around[first[corners[corner]] + step] // 3
    alike = np.einsum("ij,ij->i", flat[corner // 3], flat[face]) > np.cos(np.radians(crease_deg))
    corner, face = corner[alike], face[alike]
    total = np.stack([np.bincount(corner, area[face, k], len(corners)) for k in range(3)], axis=1)
    size = np.linalg.norm(total, axis=1, keepdims=True)
    return np.where(size > 1e-12, total / np.maximum(size, 1e-12), np.repeat(flat, 3, axis=0))


# ---------------------------------------------------------------- helpers


def _about(axis: int, angle: float) -> np.ndarray:
    c, s = np.cos(angle), np.sin(angle)
    i, j = [(1, 2), (2, 0), (0, 1)][axis]
    m = np.eye(3)
    m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
    return m


def _round_rectangle(x, y, radius, steps) -> np.ndarray:
    radius = min(radius, x, y)
    points = []
    for k, (cx, cy) in enumerate(((x, y), (-x, y), (-x, -y), (x, -y))):
        inner = np.array([np.sign(cx) * (x - radius), np.sign(cy) * (y - radius)])
        for a in np.linspace(0, np.pi / 2, steps + 1) + k * np.pi / 2:
            points.append(inner + radius * np.array([np.cos(a), np.sin(a)]))
    return np.array(points)


def _skin(v: np.ndarray, rows: int, n: int) -> Mesh:
    """Faces between rings of n points stacked in rows, closed at both ends."""
    f = []
    for i in range(rows - 1):
        a, b = i * n, (i + 1) * n
        for j in range(n):
            k = (j + 1) % n
            f += [[a + j, a + k, b + k], [a + j, b + k, b + j]]
    v = np.vstack([v, v[:n].mean(axis=0), v[(rows - 1) * n : rows * n].mean(axis=0)])
    low, high, last = len(v) - 2, len(v) - 1, (rows - 1) * n
    for j in range(n):
        k = (j + 1) % n
        f += [[low, k, j], [high, last + j, last + k]]
    return v, np.array(f)


def outline(boxes: Sequence[Box]) -> list[Box]:
    """Those that do not lie wholly over or under another one, seen from above."""
    kept: list[Box] = []
    half, at, yaw = np.empty((0, 2)), np.empty((0, 2)), np.empty(0)
    for box in sorted(boxes, key=lambda b: -b.half[0] * b.half[1]):
        x, y = box.center[0] - at[:, 0], box.center[1] - at[:, 1]
        c, s = np.cos(yaw), np.sin(yaw)
        tc, ts = np.abs(np.cos(box.yaw - yaw)), np.abs(np.sin(box.yaw - yaw))
        wide, deep = tc * box.half[0] + ts * box.half[1], ts * box.half[0] + tc * box.half[1]
        inside = (np.abs(c * x + s * y) + wide <= half[:, 0] + 1e-6) & (np.abs(c * y - s * x) + deep <= half[:, 1] + 1e-6)
        if not inside.any():
            kept.append(box)
            half, at, yaw = np.vstack([half, box.half[:2]]), np.vstack([at, box.center[:2]]), np.append(yaw, box.yaw)
    return kept


def gaps(points: np.ndarray, boxes: Sequence[Box]) -> np.ndarray:
    """From each point to the nearest box, seen from above. Zero inside of one."""
    points = np.atleast_2d(np.asarray(points, dtype=float))
    nearest = np.full(len(points), np.inf)
    for half, center, yaw in boxes:
        c, s = math.cos(yaw), math.sin(yaw)
        x, y = points[:, 0] - center[0], points[:, 1] - center[1]
        out = np.maximum(np.abs([c * x + s * y, c * y - s * x]) - np.array(half[:2])[:, None], 0)
        nearest = np.minimum(nearest, np.hypot(*out))
    return nearest
