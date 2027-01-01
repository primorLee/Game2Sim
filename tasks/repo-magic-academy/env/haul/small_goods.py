"""What cameras see of the tiny and small valuables of things.py: jewels, glass, china, dolls and toys, as fine as
something has to be that a hand holds in front of a camera. All of it is only for the eye.

Each function is called like the builder whose looks it makes, stands in the same place and fills the same space:
to about 3 mm where fingers hold it. Where scans are missing it gives an empty model, and the plain one is shown.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np
from scipy.spatial import Delaunay, cKDTree

from haul import fine
from haul.forms import blades, curve
from haul.hardware import bent, finer, screw, sheet, swept
from haul.paint import Paint, paint
from haul.shapes import Mesh, Model, Part, Skin, _round_rectangle, block, cylinder, join, moved, ring, rounded_block, split, tube
from haul.shards import _clip
from haul.stuff import _noise, real, scan, wide_of
from haul.things import BRASS, DARK, GOLD, PAPER, WOOD, ball, smooth

# ---------------------------------------------------------------- tools


def skin(grid, colour: Paint, around=True) -> Part:
    """A surface through rows of points, as `fine.net` has them, on which the photograph runs on without a seam."""
    g = np.asarray(grid, dtype=float)
    if around:
        g = np.concatenate([g[:, -1:], g, g[:, :2]], axis=1)
    out = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0))
    if around:
        g, out = g[:, 1:-1], out[:, 1:-1]
    out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-15)
    for end, near in ((0, 1), (-1, -2)):  # where all of a row is one point
        if np.ptp(g[end], axis=0).max() < 1e-7:
            out[end] = out[near, : -1 if around else None].mean(axis=0)
            out[end] /= max(float(np.linalg.norm(out[end, 0])), 1e-9)
    wide, along = wide_of(colour), np.linalg.norm(np.diff(g, axis=1), axis=2)
    times, place = float(along.sum(axis=1).max()) / wide[0], np.linspace(0, 1, g.shape[1])
    if around:  # a whole number of times, or once there and back
        u = place * round(times) if times >= 1 else times * (0.5 - np.abs(place - 0.5))
    else:
        u = np.concatenate([[0], np.cumsum(along[along.sum(axis=1).argmax()])]) / wide[0]
    up = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=2).mean(axis=1))]) / wide[1]
    uv = np.dstack(np.broadcast_arrays(u[None], up[:, None]))
    return Part(Skin(g.reshape(-1, 3), fine.net(g)[1], uv.reshape(-1, 2), out.reshape(-1, 3)), colour._replace(lay="own"))


def polar(r, a, z) -> np.ndarray:
    """Points from radii, angles and heights, in as many rows and columns as these have together."""
    return np.stack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a), z), axis=-1)


def spun(line, colour: Paint, sides=96, relief: Callable | None = None) -> Part:
    """Turned from (radius, height) points that go up on its outside. `relief` gets angles, radii and heights and says
    how far the surface stands out there."""
    line, a = np.asarray(line, dtype=float), np.arange(sides) * math.tau / sides
    way = np.gradient(line, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-12)
    out = relief(a[None], line[:, :1], line[:, 1:]) if relief else 0.0
    r, z = line[:, :1] + out * way[:, 1:], line[:, 1:] - out * way[:, :1]
    return skin(polar(r, a, z), colour)


def many(mesh: Mesh, at, out=(0, 0, 1.0), turn=0.0, size=1.0) -> Mesh:
    """Copies of something small that stands on z = 0, put on places where a surface faces `out`. Its y is up there."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    at = np.asarray(at, dtype=float)
    z = np.broadcast_to(np.asarray(out, dtype=float), at.shape)
    z = z / np.linalg.norm(z, axis=1, keepdims=True)
    x = np.column_stack([-z[:, 1], z[:, 0], np.zeros(len(z))])
    long = np.linalg.norm(x, axis=1, keepdims=True)
    x = np.where(long > 1e-6, x / np.maximum(long, 1e-9), (1.0, 0, 0))
    y = np.cross(z, x)
    c, s = np.cos(np.broadcast_to(turn, len(at)))[:, None], np.sin(np.broadcast_to(turn, len(at)))[:, None]
    x, y = c * x + s * y, c * y - s * x
    size = np.broadcast_to(size, len(at))[:, None, None]
    points = at[:, None] + size * (v[None, :, :1] * x[:, None] + v[None, :, 1:2] * y[:, None] + v[None, :, 2:] * z[:, None])
    return points.reshape(-1, 3), (f[None] + len(v) * np.arange(len(at))[:, None, None]).reshape(-1, 3)


def strands(lines, radius, out=(0.31, 0.22, 0.93), sides=6) -> Mesh:
    """Many round threads at once: lines x places x 3. `out` is a way in which they do not run, for all or for each."""
    p = np.asarray(lines, dtype=float)
    count, steps = p.shape[:2]
    along = np.gradient(p, axis=1)
    along /= np.maximum(np.linalg.norm(along, axis=2, keepdims=True), 1e-12)
    out = np.asarray(out, dtype=float)
    side = np.cross(along, np.broadcast_to(out[:, None] if out.ndim == 2 else out, p.shape))
    side /= np.maximum(np.linalg.norm(side, axis=2, keepdims=True), 1e-12)
    up, a = np.cross(along, side), np.arange(sides) * math.tau / sides
    r = np.broadcast_to(radius, (count, steps))[:, :, None, None]
    v = p[:, :, None] + r * (np.cos(a)[:, None] * side[:, :, None] + np.sin(a)[:, None] * up[:, :, None])
    i, j, k = (n.ravel() for n in np.mgrid[:count, : steps - 1, :sides])
    first = (i * steps + j) * sides
    a, b = first + k, first + (k + 1) % sides
    return v.reshape(-1, 3), np.vstack([np.column_stack([a, b, b + sides]), np.column_stack([a, b + sides, a + sides])])


def circle(radius: float, count: int, z=0.0, start=0.0) -> np.ndarray:
    return polar(radius, start + np.arange(count) * math.tau / count, z)


def rope(radius: float, thick: float, count: int, colour: Paint, z=0.0) -> Part:
    """A ring of two wires that are twisted around each other."""
    a, b = np.arange(8 * count) * math.tau / (8 * count), np.linspace(-math.pi, math.pi, 11)[:, None]
    t = thick * (0.72 + 0.34 * np.abs(np.cos((count * a + b) / 2)))
    return skin(polar(radius + t * np.cos(b), a, z + t * np.sin(b)), colour)


def facets(mesh: Mesh) -> Mesh:
    """With an edge between all of its faces."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    return v[f].reshape(-1, 3), np.arange(3 * len(f)).reshape(-1, 3)


def step_cut(x: float, y: float, corner: float, levels) -> Mesh:
    """A stone with eight sides, from below upwards: how far each edge lies further in, and how high it is."""
    def around(inset, z):
        a, b = x - inset, y - inset
        c = corner * min(a / x, b / y)
        return [(a, c - b, z), (a, b - c, z), (a - c, b, z), (c - a, b, z), (-a, b - c, z), (-a, c - b, z), (c - a, -b, z), (a - c, -b, z)]

    return facets(swept([around(*level) for level in levels]))


def parted(mesh: Skin, value: np.ndarray) -> tuple[Skin | None, Skin | None]:
    """What of a surface has a value below 0 and what has one above it, with a clean line between the two. Each point
    keeps its value as the second number of its uv."""
    v, f = mesh
    halves = split(Skin(np.column_stack([v[:, :2], value]), f, np.column_stack([v[:, 2], value]), mesh.normals), 0.0)
    return tuple(None if h is None else Skin(np.column_stack([h[0][:, :2], h.uv[:, 0]]), h[1], h.uv * (0, 1), h.normals) for h in halves)


def laid(mesh: Skin | None, colour: Paint) -> Model:
    """A smooth surface that keeps its own normals, with the photograph laid onto it from three sides."""
    if mesh is None or not len(mesh[1]):
        return []
    v, f = mesh
    way, wide, found = np.abs(mesh.normals[f].sum(axis=1)).argmax(axis=1), wide_of(colour), []
    for k, other in enumerate(([1, 2], [0, 2], [0, 1])):
        used, faces = np.unique(f[way == k], return_inverse=True)
        if len(used):
            found.append(Skin(v[used], faces.reshape(-1, 3), v[used][:, other] / wide, mesh.normals[used]))
    return [Part(join(*found), colour._replace(lay="own"))]


def as_skin(mesh: Mesh) -> Skin:
    """Any mesh with one smooth normal for each point."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    return Skin(v, f, np.zeros((len(v), 2)), fine.outward(v, f))


# Sculptures. All of these measure in millimetres.


def blended(far, soft: float) -> np.ndarray:
    """Bodies that have grown together, from how far places are outside of each one."""
    far = np.asarray(far)
    least = far.min(axis=0)
    return least - soft * np.log(np.exp((least - far) / soft).sum(axis=0))


def lumps(p: np.ndarray, balls=(), rods=(), soft=3.0) -> np.ndarray:
    """How far places are outside of balls (middle, radii) and rods (both ends, both radii) that have grown together."""
    found = []
    for at, radii in balls:
        q = (p - np.float32(at)) / np.float32(radii)
        k = np.sqrt((q * q).sum(axis=1) + 1e-6)
        q = q / np.float32(radii)
        found.append(k * (k - 1) / np.sqrt((q * q).sum(axis=1) + 1e-9))
    for a, b, start, end in rods:
        way, q = np.float32(np.subtract(b, a)), p - np.float32(a)
        t = np.clip(q @ way / (way @ way), 0, 1)
        q = q - t[:, None] * way
        found.append(np.sqrt((q * q).sum(axis=1)) - (start + (end - start) * t))
    return blended(found, soft)


def _onto(v: np.ndarray, far: Callable, cell: float) -> tuple[np.ndarray, np.ndarray]:
    """Places near a surface moved onto it, and which way it faces there."""
    here, step = far(v), np.float32(0.12 * cell)
    slope = np.stack([far(v + step * np.eye(3, dtype=np.float32)[k]) - here for k in range(3)], axis=1) / step
    v = v - np.clip(here / np.maximum((slope * slope).sum(axis=1), 0.05), -cell, cell)[:, None] * slope
    return v, slope / np.maximum(np.linalg.norm(slope, axis=1, keepdims=True), 1e-9)


def cast(far: Callable, low, high, cell: float) -> Skin:
    """The surface of a sculpture, from a function that says how far places are outside of it. In metres."""
    counts = [2 * math.ceil((b - a) / cell / 2) + 5 for a, b in zip(low, high)]
    start = np.array(low, dtype=np.float32) - 2 * cell
    p = np.stack(np.meshgrid(*(start[k] + cell * np.arange(n, dtype=np.float32) for k, n in enumerate(counts)), indexing="ij"), axis=3).astype(np.float32)
    value = np.empty(counts, dtype=np.float32)  # roughly at first, then exactly wherever the surface is near
    value[::2, ::2, ::2] = far(p[::2, ::2, ::2].reshape(-1, 3)).reshape(value[::2, ::2, ::2].shape)
    value[1::2, ::2, ::2] = (value[:-1:2, ::2, ::2] + value[2::2, ::2, ::2]) / 2
    value[:, 1::2, ::2] = (value[:, :-1:2, ::2] + value[:, 2::2, ::2]) / 2
    value[:, :, 1::2] = (value[:, :, :-1:2] + value[:, :, 2::2]) / 2
    near = np.abs(value) < 1.8 * cell
    value[near] = far(p[near])
    inside = value < 0
    inside[[0, -1]] = inside[:, [0, -1]] = inside[:, :, [0, -1]] = False  # what goes on beyond the space that was given is closed there
    count = sum(inside[i : i - 1 or None, j : j - 1 or None, k : k - 1 or None].astype(np.int8) for i in (0, 1) for j in (0, 1) for k in (0, 1))
    mixed = (count > 0) & (count < 8)
    number = np.cumsum(mixed.ravel()).reshape(mixed.shape) - 1
    v, quads = start + cell * (np.argwhere(mixed).astype(np.float32) + 0.5), []
    for axis in range(3):
        b, c = (axis + 1) % 3, (axis + 2) % 3
        first, second = (np.take(inside, range(k, inside.shape[axis] - 1 + k), axis) for k in (0, 1))
        at = np.argwhere(first != second)
        cells = []
        for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)):
            q = at.copy()
            q[:, b] -= db
            q[:, c] -= dc
            cells.append(number[tuple(q.T)])
        quad = np.column_stack(cells)
        quads.append(np.where(first[tuple(at.T)][:, None], quad, quad[:, ::-1]))
    quads = np.concatenate(quads)
    one, other = quads.ravel(), np.roll(quads, -1, axis=1).ravel()
    near = np.maximum(np.bincount(one, minlength=len(v)), 1)[:, None]
    for turn in range(3):
        if turn:  # spread evenly, then back onto the surface
            v = (np.stack([np.bincount(one, v[other, k], len(v)) for k in range(3)], axis=1) / near).astype(np.float32)
        v, out = _onto(v, far, cell)
    return Skin(v.astype(float) / 1000, np.concatenate([quads[:, :3], quads[:, [0, 2, 3]]]), np.zeros((len(v), 2)), out.astype(float))


def _edges(mesh: Skin, sharp: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Both ends of all edges, along which of them the surface turns by more than so many degrees, and the edges of each triangle."""
    f, n, count = mesh[1], mesh.normals, len(mesh[0])
    ends = np.sort(np.stack([f, np.roll(f, -1, axis=1)], axis=2), axis=2).reshape(-1, 2)
    edges, which = np.unique(ends[:, 0] * count + ends[:, 1], return_inverse=True)
    one, other = np.divmod(edges, count)
    return one, other, (n[one] * n[other]).sum(axis=1) < math.cos(math.radians(sharp)), which.reshape(-1, 3)


def _cut_up(mesh: Skin, cut: np.ndarray, which: np.ndarray) -> np.ndarray:
    """Its triangles, with some of the edges cut in two at new points that come after the others."""
    middle = np.where(cut, np.cumsum(cut) - 1 + len(mesh[0]), -1)[which]
    count = (middle >= 0).sum(axis=1)
    first = np.where(count == 1, (middle >= 0).argmax(axis=1), (middle < 0).argmax(axis=1) + 1)  # with two of them, the edge that stays whole comes last
    turn = (first[:, None] + np.arange(3)) % 3
    (a, b, c), (ab, bc, ca) = np.take_along_axis(mesh[1], turn, 1).T, np.take_along_axis(middle, turn, 1).T
    pieces = [[(a, b, c)], [(a, ab, c), (ab, b, c)], [(ab, b, bc), (a, ab, bc), (a, bc, c)], [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]]
    return np.vstack([np.column_stack(corners)[count == k] for k, found in enumerate(pieces) for corners in found])


def refined(mesh: Skin, far: Callable, sharp=18.0) -> Skin:
    """A sculpture with a point more on each edge along which its surface turns by more than so many degrees."""
    v, (one, other, cut, which) = mesh[0], _edges(mesh, sharp)
    more, out = _onto(((v[one[cut]] + v[other[cut]]) * 500).astype(np.float32), far, 0.3)
    return Skin(np.vstack([v, more / 1000.0]), _cut_up(mesh, cut, which), np.zeros((len(v) + len(more), 2)), np.vstack([mesh.normals, out]))


def rounder(mesh: Skin, sharp=7.0) -> Skin:
    """A scan with few points gets more of them, as far out as the directions at the ends of its edges say it is round."""
    v, n, uv, (one, other, cut, which) = mesh[0], mesh.normals, mesh.uv, _edges(mesh, sharp)
    half = (v[other] - v[one]) / 2
    out = ((half * n[other]).sum(axis=1)[:, None] * n[other] - (half * n[one]).sum(axis=1)[:, None] * n[one]) / 4
    place = np.unique(np.round(v, 7), axis=0, return_inverse=True)[1].ravel()  # two pieces stay together along their seam
    a, b = np.sort([place[one], place[other]], axis=0)
    seam = np.unique(a * len(v) + b, return_inverse=True)[1].ravel()
    count = np.bincount(seam)
    cut = (np.bincount(seam, cut) > 0)[seam]
    out = np.column_stack([np.bincount(seam, out[:, k]) / count for k in range(3)])[seam]
    one, other = one[cut], other[cut]
    way = n[one] + n[other]
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    return Skin(np.vstack([v, (v[one] + v[other]) / 2 + out[cut]]), _cut_up(mesh, cut, which), np.vstack([uv, (uv[one] + uv[other]) / 2]), np.vstack([n, way]))


def hollows(mesh: Skin, times=18) -> np.ndarray:
    """How strongly a surface is bent inwards at each of its points: 1 over the radius in millimetres, halved."""
    v, f = mesh
    one, other = np.concatenate([f, f[:, ::-1]]).ravel(), np.concatenate([np.roll(f, -1, axis=1), np.roll(f[:, ::-1], -1, axis=1)]).ravel()
    way = v[other] - v[one]
    bent_in = (way * mesh.normals[one]).sum(axis=1) / np.maximum((way * way).sum(axis=1), 1e-12) / 1000
    count = np.maximum(np.bincount(one, minlength=len(v)), 1)
    found = np.bincount(one, bent_in, len(v)) / count
    for _ in range(times):
        found = np.bincount(one, found[other], len(v)) / count
    return found


def aged(mesh: Skin, colours: Sequence[Paint], limits: Sequence[float]) -> Model:
    """Metal that nobody polishes in its folds: brightest first, then what is hollow by more than each limit. It takes so
    many colours that one does not see where one ends."""
    hollow = hollows(mesh, 30) + 0.004 * fine.humps(mesh[0], 0.007, 8)
    which = np.searchsorted(limits, hollow[mesh[1]].mean(axis=1))
    return [part for k, colour in enumerate(colours) for part in laid(Skin(mesh[0], mesh[1][which == k], mesh.uv, mesh.normals), colour)]


def scanned(model: Model) -> bool:
    """Whether the photographs and scans are on this computer."""
    return all(isinstance(p.mesh, Skin) for p in model)


# ---------------------------------------------------------------- what they are made of


def _old_gold(t: float) -> Paint:
    """Worn bright where t is 0, and what lies in its folds where it is 1."""
    tone = "".join(f"{round(a + (b - a) * t):02x}" for a, b in ((222, 96), (178, 69), (100, 36)))
    return real("Metal042A", tone, rough=0.24 + 0.26 * t, wide=0.10, bump=0.6)


FOIL = real("Metal049B", "dfe6df", rough=0.10)  # behind stones, so that they sparkle
GREEN_STONE = real("Metal049B", "149a58", rough=0.07, coat=1.0)  # as a mirror of its colour a cut stone sparkles more than as glass
GARNET = paint("4d080e", rough=0.05, coat=1.0)
DIAMOND = paint("eef3f5", rough=0.02, clear=0.92)
JEWEL = real("Metal042A", "d2a04a", rough=0.17, wide=0.10, bump=0.5)  # gold as a jeweller leaves it


def cabochon(radius: float, high: float, n=10) -> Mesh:
    """A stone with a round top."""
    a = np.linspace(0, math.pi / 2, n)
    return fine.lathe([(0, -0.2 * high), (radius, -0.2 * high), *((radius * math.cos(t), high * math.sin(t)) for t in a)], 24)


# ---------------------------------------------------------------- tiny


def bracelet() -> Model:
    """A hinged bangle: emeralds with small diamonds between them, on a band whose edges are beaded."""
    middle, count = 0.007, 10
    turns = np.arange(count) * math.tau / count
    # The band, a little hollow between its two rails
    corded, chasing = [(r, 0.0002) for r in np.linspace(0.0333, 0.0351, 9)], finer([(0.0350, 0.0026), (0.0346, 0.0040), (0.0345, middle)], 0.0004)
    out = [(0.0312, 0.0016), (0.0312, 0.0010), (0.0318, 0.0002), (0.0327, 0.0002), (0.0330, 0.0006), *corded, (0.0354, 0.0006), (0.0357, 0.0003), (0.0361, 0.0008), (0.0361, 0.0020), *chasing]
    line = bent([*out, *((r, 2 * middle - z) for r, z in out[-2::-1])], 0.00035, 1)
    line = np.vstack([line, line[:1]])  # its plain inner side in one piece

    def chased(a, r, z):  # a row of leaves above the small stones and one below them
        y = np.abs(z - middle) - 0.0031
        u = (a * 0.0347 / (math.tau * 0.0347 / 90) + 180 * y) % 1 - 0.5
        leaf = np.maximum(0, 1 - (2.3 * u) ** 2 - (y / 0.0012) ** 2)
        reeded = 0.00022 * np.sin(90 * a + 2200 * (r - 0.0342)) * np.clip((0.0009 - np.abs(r - 0.0342)) / 0.0003, 0, 1) * (np.abs(z - middle) > 0.0065)
        return np.where((r > 0.0343) & (np.abs(z - middle) < 0.0050), 0.00060 * np.sqrt(leaf) - 0.00022 * np.exp(-((u / 0.07) ** 2)) * (leaf > 0.1), reeded)

    model = [spun(line, JEWEL, 540, chased)]
    beads = [circle(0.03635, 150, z) for z in (0.0014, 2 * middle - 0.0014)]
    model.append(Part(many(ball(0.00050, sides=7), np.vstack(beads)), JEWEL))
    # Emeralds, each in a box of gold with a claw at every corner
    out = polar(1.0, turns, 0.0)
    at = out * 0.0349 + (0, 0, middle)
    box = join(*(rounded_block((w, h, d), 0.0012, (0, 0, z)) for w, h, d, z in ((0.0057, 0.0047, 0.0007, 0.0006), (0.0051, 0.0041, 0.0009, 0.0018))))
    claws = [m for x in (-0.0050, 0.0050) for y in (-0.0040, 0.0040) for m in (tube([(x, y, 0.0002), (x, y, 0.0024), (x * 0.95, y * 0.95, 0.0033), (x * 0.88, y * 0.88, 0.0038)], 0.00048, 8), ball((0.00062, 0.00062, 0.00050), (x * 0.88, y * 0.88, 0.0038), 8))]
    model.append(Part(many(join(box, *claws), at, out), JEWEL))
    crown = step_cut(0.0054, 0.0044, 0.0016, [(0.0002, 0.0026), (0, 0.0030), (0.0008, 0.0039), (0.0016, 0.0046), (0.0024, 0.0050)])
    model.append(Part(many(crown, at, out), GREEN_STONE))
    # Three small diamonds between two of them
    a = (turns + math.pi / count)[:, None] + np.array([-0.052, 0, 0.052])
    side = polar(1.0, a, 0.0).reshape(-1, 3)
    size = np.tile([0.8, 1.15, 0.8], count)
    rough_cut = [(1.0, 0.0002), (1.0, 0.0004), (0.80, 0.0008), (0.52, 0.0010)]
    small = facets(swept([[(0.00115 * s * math.cos(t), 0.00115 * s * math.sin(t), z) for t in np.arange(9) * math.tau / 9 + 0.35 * k] for k, (s, z) in enumerate(rough_cut)]))
    cup = fine.lathe([(0.0009, -0.0006), (0.0015, -0.0002), (0.00152, 0.0003), (0.00118, 0.0004), (0.00105, 0.0001)], 14)
    grains = many(ball(0.00026, sides=6), circle(0.00128, 4, 0.0005, math.pi / 4))
    places = side * 0.0348 + (0, 0, middle)
    model += [Part(many(small, places + side * 0.0001, side, size=size), DIAMOND), Part(many(facets(cylinder(0.0010, 0.0001, sides=8, top_radius=0.0002)), places + side * 0.0003, side, size=size), FOIL)]
    model.append(Part(many(join(cup, grains), places, side, size=size), JEWEL))
    # The hinge, and the clasp across from it with its safety chain
    for angle, knuckles in ((math.radians(108), 5), (math.radians(288), 3)):
        way = np.array([math.cos(angle), math.sin(angle), 0])
        pins = [cylinder(0.0010, 0.0009 if knuckles == 5 else 0.0017, (0, 0, z), 14) for z in np.linspace(0.0022, 0.0118, knuckles)]
        slit = moved(block((0.0030, 0.00012, 0.0064)), (0.0334, 0, middle), angle)
        model += [Part(moved(join(*pins), way * 0.0357), JEWEL), Part(slit, DARK)]
    links = np.linspace(-0.15, 0.15, 13)
    chain = [moved(ring(0.00085, 0.00024, sides=10, around=6), (0.0372 * math.cos(math.radians(288) + t), 0.0372 * math.sin(math.radians(288) + t), 0.0030 - 0.0021 * math.cos(t / 0.15 * math.pi / 2)), math.radians(288) + t, math.pi / 2 if k % 2 else 0.35, 0.5) for k, t in enumerate(links)]
    return [*model, Part(join(*chain), JEWEL)]


GLAZE = real("grey_plaster", "2b5669", rough=0.16, wide=0.16, bump=0.35, coat=0.9)
CLAY = real("grey_plaster", "8a4f34", rough=0.72, wide=0.10)


def ocarina() -> Model:
    """Glazed clay, thin and brown at its edges, with holes that go into the dark."""
    holes = [(-41.5, 0.5, 2.3), (-32.5, -5.5, 3.1), (-21.5, -8.5, 3.7), (-10.5, -8.0, 3.3), (7.0, -8.0, 3.9), (18.0, -8.5, 3.5), (28.5, -6.0, 3.1), (38.0, 0.0, 2.4), (-25.5, -2.0, 1.3), (22.5, -1.8, 1.3)]
    tip, root = np.array([36.0, 41.5, 25.5]), np.array([6.0, 18.0, 22.0])
    way = (tip - root) / np.linalg.norm(tip - root)
    side = np.cross((0, 0, 1.0), way)

    def whole(p):  # without its holes
        q = p - np.float32((0, 0, 21.6))
        x = q[:, 0] / 52
        fat = 1 - 0.07 * x - 0.05 * x * x  # thicker at one end
        q = q / np.column_stack([np.full(len(p), np.float32(52.0)), 28.6 * fat, 21.6 * fat]).astype(np.float32)
        k = np.sqrt((q * q).sum(axis=1) + 1e-6)
        body = (k - 1) * 23
        r = p - np.float32(root)
        along = np.clip(r @ np.float32(way), 0, np.float32(np.linalg.norm(tip - root)))
        r = r - along[:, None] * np.float32(way)
        r[:, 2] *= 1.35  # flat, as lips want it
        spout = np.sqrt((r * r).sum(axis=1)) - (12.5 - 0.115 * along)
        end = (p - np.float32(tip)) @ np.float32(way) - 1.0
        spout = blended([-spout, -end], 1.0) * -1
        return blended([body, spout], 3.2)

    def carved(p):
        far = whole(p)
        cuts = []
        for x, y, r in holes:
            cuts.append(np.maximum(np.hypot(p[:, 0] - x, p[:, 1] - y) - r, 30 - p[:, 2]))
        q = p - np.float32(tip)
        slit = np.maximum(np.maximum(np.abs(q @ np.float32(side)) - 4.6, np.abs(q[:, 2]) - 0.9), -(q @ np.float32(way)) - 9)
        cuts.append(slit)
        deepest = -far - 6.5  # none goes further in than this
        cut = np.maximum(np.min(cuts, axis=0), deepest)
        return -blended([-far, cut], 0.45)

    skin_ = cast(carved, (-54, -30, 0), (54, 52, 45), 1.15)
    far = whole((skin_[0] * 1000).astype(np.float32)).astype(float)
    dark, rest = parted(skin_, far + 3.6)
    low = rest[0][:, 2] * 1000 - 5.5 - 1.6 * np.sin(rest[0][:, 0] * 70) - 1.1 * np.sin(rest[0][:, 0] * 163 + 1)
    bare, glazed = parted(rest, np.minimum(whole((rest[0] * 1000).astype(np.float32)) + 0.42, low))
    model = [*laid(dark, paint("120b08", rough=1.0)), *laid(bare, CLAY), *laid(glazed, GLAZE)]
    # Two lines and a row of leaves in slip around its widest part, drawn on the glaze
    def on(points, lift=0.10):
        """Places above the body, brought down onto it."""
        p = np.asarray(points, dtype=np.float32).copy()
        for _ in range(14):
            p[:, 2] -= 0.9 * (whole(p) - lift)
        return p.astype(float) / 1000

    cream, rng, x = real("Paper003", "cfbf9c", rough=0.35, coat=0.6), np.random.default_rng(4), np.linspace(-43, 45, 90)
    middle = lambda x: -18.6 + 0.0046 * x * x + 0.25 * np.sin(x / 5.3) + 0.15 * np.sin(x / 2.1)  # noqa: E731
    stem = on(np.column_stack([x, middle(x), 0 * x + 48]))
    model.append(Part(strands([stem], 0.00030 * (1 + 0.35 * np.sin(x / 3.7) + 0.2 * np.sin(x / 1.3))), cream))
    leaves, t = [], np.linspace(0, 1, 7)
    for k, at in enumerate(np.arange(-40, 43, 4.6)):  # a brush pressed down and lifted
        s, long = (1 if k % 2 else -1), rng.uniform(3.4, 4.6)
        slant = 0.9 + rng.uniform(-0.15, 0.15)
        dx, dy = at + long * t * math.cos(slant), middle(at) + s * (0.5 + long * t * math.sin(slant) - 0.9 * t * t)
        leaves.append(on(np.column_stack([dx, dy, 0 * t + 48]), 0.02))
    model.append(Part(strands(leaves, [0.0001, 0.00055, 0.00085, 0.00090, 0.00070, 0.00040, 0.00005], sides=8), cream))
    return model


CLEAR = paint("f4f6f6", rough=0.02, clear=0.95)  # the glass of a watch


def goblet() -> Model:
    """A scanned goblet, gilded, with garnets in twisted wire around its cup."""
    cup = scan("brass_goblets", (0.0655, 0.0655, 0.1335), back=False, only="brass_goblet_02", tint="d6b06a")
    if not scanned(cup):
        return []
    light, model = paint("f2dca6"), []
    for mesh, colour in cup:  # lighter inside: gold that mirrors gold would look like copper
        mesh = rounder(rounder(mesh))
        (x, y, z), n = mesh[0].T, mesh.normals
        inside = ((x * n[:, 0] + y * n[:, 1] < 0.15 * np.hypot(x, y)) & (z > 0.076))[mesh[1]].all(axis=1)
        pale = colour._replace(red=light.red, green=light.green, blue=light.blue)
        model += [Part(Skin(mesh[0], mesh[1][some], mesh.uv, mesh.normals), tone) for some, tone in ((~inside, colour), (inside, pale)) if some.any()]
    turns = np.arange(6) * math.pi / 3 + 0.02
    out = polar(1.0, turns, -0.23)
    at = out * (0.0297, 0.0297, 0) + (0, 0, 0.1035)
    bezel = fine.lathe(finer(bent([(0.0053, -0.0012), (0.0053, 0.0006), (0.0049, 0.0018), (0.0044, 0.0020), (0.0042, 0.0006)], 0.0003, 3), 0.0006), 40)
    gold = GOLD._replace(rough=0.18)
    wire = rope(0.0056, 0.00055, 34, gold, 0.0004)
    beads = many(ball(0.00062, sides=8), circle(0.0067, 4, 0.0004, math.pi / 4))
    stones = many(cabochon(0.0043, 0.0030), at + out * 0.0012, out, turns, (1, 0.97, 1, 1.02, 0.98, 1))
    return [*model, Part(many(join(bezel, tuple(wire.mesh), beads), at, out), gold), Part(stones, GARNET)]


def pocket_watch() -> Model:
    """A scanned watch that lies on its back."""
    model = scan("vintage_pocket_watch", (0.056, 0.0165, 0.0729), back=False)
    if not scanned(model):
        return []
    found = []
    for mesh, colour in model:
        v, n = mesh[0][:, [2, 0, 1]] - (0.0280, 0, -0.00825), mesh.normals[:, [2, 0, 1]]
        found.append(Part(Skin(v, mesh[1], mesh.uv, n), CLEAR if "glass" in colour.stuff else colour))
    return found


def small_vase() -> Model:
    """Blue flowers on white china, from the photograph of an old vase, and lines drawn by hand."""
    china = scan("antique_ceramic_vase_01", back=False)
    if not scanned(china):
        return []
    cold = china[0].colour
    glazed = cold._replace(rough=0.09, red=cold.red * 0.93, blue=min(cold.blue * 1.02, 1.0))
    outline = smooth([(0.0305, 0.0045), (0.050, 0.030), (0.056, 0.062), (0.044, 0.098), (0.021, 0.128), (0.019, 0.142), (0.0272, 0.154), (0.0274, 0.1700)], 12)
    foot = np.array([(0.0, 0.0030), (0.0270, 0.0030), (0.0276, 0.0004), (0.0282, 0.0), (0.0296, 0.0), (0.0304, 0.0005), (0.0307, 0.0018), (0.0305, 0.0045)])
    rim = np.array([(0.0272, 0.1714), (0.0266, 0.1719), (0.0256, 0.1719), (0.0250, 0.1712)])
    inside = [(max(r - 0.0032, 0.003), z) for r, z in outline[::-6] if z > 0.012] + [(0.0, 0.008)]
    line = np.vstack([foot, outline[1:], rim, inside])
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    up = np.where(np.arange(len(line)) < len(foot) + len(outline), line[:, 1], 1.0)

    def places(kind, along):
        """Where each kind of decoration lies in the photograph."""
        return {"flowers": 0.105 + 2.05 * along, "plain": 0.60 + 1.5 * along, "blue": 0.9155 + 0 * along, "waves": 0.9200 + 3.6 * along}[kind], {"flowers": 0.748, "plain": 0.715}.get(kind, 0.571)

    sides, model = 97, []
    a = np.linspace(0, math.tau, sides)
    uneven = 1 + 0.004 * np.cos(2 * a + 0.4) * np.clip(line[:, 1:] / 0.06, 0, 1)  # thrown by hand
    whole = skin(polar(line[:, :1] * uneven, a, line[:, 1:]), glazed, False)
    grid, normals = (np.asarray(x).reshape(len(line), sides, 3) for x in (whole.mesh[0], whole.mesh.normals))
    normals = normals.copy()
    normals[:, [0, -1]] = (normals[:, :1] + normals[:, -1:]) / 2

    def piece(low, high, kind, times=1.0):
        """What lies between two lengths along the outline, in a decoration of its own."""
        s = np.unique(np.concatenate([[low], long[(long > low) & (long < high)], [high]]))
        p, n = (np.stack([[np.interp(s, long, x[:, j, k]) for k in range(3)] for j in range(sides)]).transpose(2, 0, 1) for x in (grid, normals))
        u, around = places(kind, s - low)
        v = (0.004 if kind == "flowers" else 0.012) + around * a / math.tau
        uv = np.dstack(np.broadcast_arrays(u[:, None], v[None]))
        return Part(Skin(p.reshape(-1, 3), fine.net(p)[1], uv.reshape(-1, 2), n.reshape(-1, 3)), glazed._replace(lay="own"))

    def at(z):
        return float(np.interp(z, up[: len(foot) + len(outline)][6:], long[: len(foot) + len(outline)][6:]))

    cuts = [(0, "plain"), (at(0.0049), "blue"), (at(0.0072), "plain"), (at(0.0085), "flowers"), (at(0.0985), "plain"), (at(0.0995), "blue"), (at(0.1012), "plain"), (at(0.1022), "blue"), (at(0.1028), "plain"), (at(0.1505), "blue"), (at(0.1513), "plain"), (at(0.1545), "waves"), (at(0.1632), "plain"), (at(0.1695), "blue"), (long[len(foot) + len(outline) + 1], "plain")]
    for (low, kind), high in zip(cuts, [c[0] for c in cuts[1:]] + [long[-1]]):
        model.append(piece(low, high, kind))
    return model


VASELINE = paint("a4de45", rough=0.02, clear=0.88)  # uranium glass


def _pressed_glass(line, relief, sides=192) -> Part:
    return spun(line, VASELINE, sides, relief)


def _gilded(glass: Part, some: np.ndarray, seed: int) -> Part:
    """Gold on some neighbouring rows of a piece of turned glass, with a border that is worn unevenly."""
    g, n = (np.asarray(x).reshape(len(some), -1, 3)[some, :-1] for x in (glass.mesh[0], glass.mesh.normals))
    g = g + 0.00012 * n
    for end, near in ((0, 1), (-1, -2)):
        there = polar(9.0, np.linspace(0, math.tau, g.shape[1], endpoint=False), seed + end)
        g[end] += (g[near] - g[end]) * np.clip(2.6 * (_noise(there, seed) - 0.30), 0, 0.9)[:, None]
    return skin(g, JEWEL)


def mug() -> Model:
    """Pressed glass: thick below, with twelve flutes and a ring of diamonds over them, and a line of gold at its rim."""
    outer = finer(bent([(0.0, 0.0012), (0.0225, 0.0012), (0.0245, 0.0), (0.0290, 0.0), (0.0320, 0.0040), (0.0320, 0.0790), (0.0306, 0.0802), (0.0274, 0.0800), (0.0262, 0.0786), (0.0254, 0.0190), (0.0215, 0.0145), (0.0, 0.0135)], 0.0012, 4), 0.0016)

    def pressed(a, r, z):
        s = (a * 12 / math.tau) % 1 - 0.5  # across a flute
        top = 0.050 - 0.010 * (2 * s) ** 2  # they end in arches
        flute = 0.0024 * np.sqrt(np.maximum(1 - (2 * s) ** 2, 0)) * np.clip((top - z) / 0.004, 0, 1) * np.clip((z - 0.004) / 0.006, 0, 1)
        u, w = a * 24 / math.tau, (z - 0.0585) / 0.0077
        diamond = np.maximum(0, 1 - 2 * np.maximum(np.abs((u + w) % 1 - 0.5), np.abs((u - w) % 1 - 0.5)))
        band = 0.0010 * diamond * (np.abs(z - 0.0585) < 0.0058) - 0.0006 * (np.abs(np.abs(z - 0.0585) - 0.0066) < 0.0009)
        star = 0.0009 * np.abs(np.cos(8 * a)) * np.clip(r / 0.02, 0, 1)
        return np.where(r > 0.0300, band - flute, np.where(z < 0.002, np.where(r < 0.0225, -star, 0), 0))

    body = _pressed_glass(outer, pressed)
    path = curve([(0.0272, 0, 0.0650), (0.0320, 0, 0.0667), (0.040, 0, 0.0690), (0.050, 0, 0.0675), (0.0572, 0, 0.0590), (0.0570, 0, 0.0450), (0.0510, 0, 0.0310), (0.0420, 0, 0.0215), (0.0320, 0, 0.0170), (0.0272, 0, 0.0158)], 64)
    t = np.linspace(0, 1, len(path))
    along = np.gradient(path, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    in_ = np.cross((0, 1.0, 0), along)  # towards the hand
    flare = 1 + 0.80 * np.exp(-t / 0.05) + 0.80 * np.exp(-(1 - t) / 0.05)
    b = np.arange(28) * math.tau / 28
    rings = [p + f * (0.0046 * np.cos(b)[:, None] * (0, -1.0, 0) + (0.0034 + 0.0006 * np.abs(np.cos(2 * b)))[:, None] * np.sin(b)[:, None] * n) for p, n, f in zip(path, in_, flare)]
    ear = skin(np.array(rings), VASELINE)  # one with the body, as it has to count as thick glass
    return [Part(join(body.mesh, ear.mesh), body.colour), _gilded(body, (outer[:, 1] > 0.0775) & (outer[:, 0] > 0.0304), 2)]


def plate() -> Model:
    """A pressed glass plate with a gilded edge and gilded lines, on a small easel."""
    def stand_up(mesh):
        return moved(mesh, (-0.004, 0, 0.094), 0, math.radians(82))

    line = finer(bent([(0.0, -0.0004), (0.0400, -0.0004), (0.0425, -0.0016), (0.0450, -0.0016), (0.0475, -0.0004), (0.0560, 0.0008), (0.0815, 0.0066), (0.0830, 0.0094), (0.0820, 0.0122), (0.0800, 0.0125), (0.0560, 0.0088), (0.0470, 0.0078), (0.0, 0.0078)], 0.0011, 4), 0.0021)

    def pressed(a, r, z):
        below = np.arange(len(r))[:, None] < len(r) * 0.52
        ribs = np.abs(np.cos(24 * a)) * np.clip((r - 0.048) / 0.004, 0, 1) * np.clip((0.0800 - r) / 0.004, 0, 1)
        star = np.abs(np.cos(8 * a)) * np.clip(r / 0.012, 0, 1) * np.clip((0.036 - r) / 0.010, 0, 1)
        edge = 0.0006 * np.cos(24 * a) * np.clip((r - 0.0790) / 0.003, 0, 1)
        return np.where(below, 0.0016 * ribs - 0.0014 * star, 0) + edge

    glass = _pressed_glass(line, pressed, 240)
    edge = _gilded(glass, line[:, 0] > 0.0790, 7)
    model = [Part(stand_up(p.mesh), p.colour) for p in (glass, edge)]
    # Gilding on its upper side, worn off here and there
    a = np.linspace(0, math.tau, 361)
    top = line[len(line) // 2 :]
    top = top[np.argsort(top[:, 0])]
    for r, wide, seed in ((0.0405, 0.0010, 3), (0.0655, 0.0022, 5), (0.0677, 0.0006, 8)):
        there = polar(9.0, a, 0.0) + seed
        w = wide * np.clip(9 * (0.5 * _noise(there, seed) + 0.5 * _noise(3.3 * there, seed) - 0.21), 0, 1)
        rows = r + np.array([[1], [-1]]) * w / 2
        gilt = skin(polar(rows, a, np.interp(rows, *top.T) + 0.00008), JEWEL, False)
        model.append(Part(stand_up(gilt.mesh), gilt.colour))
    # The easel: two sawn sides, joined by turned rods
    p = [(-0.0380, 0.0), (0.0370, 0.0), (0.0385, 0.0060), (0.0375, 0.0150), (0.0345, 0.0245), (0.0300, 0.0272), (0.0262, 0.0245), (0.0250, 0.0160), (0.0195, 0.0118), (0.0030, 0.0112), (-0.0080, 0.0150), (-0.0128, 0.0280), (-0.0160, 0.0560), (-0.0172, 0.0745), (-0.0205, 0.0785), (-0.0240, 0.0750), (-0.0262, 0.0540), (-0.0300, 0.0280), (-0.0370, 0.0120), (-0.0395, 0.0050)]
    side = curve([(*q, 0) for q in [*p, p[0]]], 70)[:-1, :2]
    arch = np.array([(x, max(z, 0.0045 * max(0, 1 - (x / 0.024) ** 2)) if z < 0.005 and abs(x) < 0.026 else z) for x, z in side])
    wood = WOOD._replace(coat=0.25, wide=0.24)
    for s in (1, -1):
        rounded = []  # its edges are
        for y, share in ((0.0042, 0.965), (0.0036, 0.99), (0.0024, 1.0), (-0.0024, 1.0), (-0.0036, 0.99), (-0.0042, 0.965)):
            q = arch.mean(axis=0) * (1 - share) + arch * share
            rounded.append(np.column_stack([q[:, 0], np.full(len(q), s * 0.040 + y), np.maximum(q[:, 1], 0)]))
        model.append(Part(_board(rounded), wood))
    rod = [(0.0, -0.0365), (0.0030, -0.0365), (0.0030, -0.0300), (0.0038, -0.0290), (0.0038, -0.0270), (0.0026, -0.0255), (0.0032, -0.0100), (0.0044, 0.0)]
    rod = np.array([*rod, *((r, -z) for r, z in rod[-2::-1])])
    for x, z in ((-0.0300, 0.0150), (0.0060, 0.0062)):
        turned_rod = moved(fine.lathe(finer(bent(rod, 0.0004, 2), 0.002), 20), (x, 0, z), 0, 0, math.pi / 2)
        model.append(Part(turned_rod, wood))
    pins = [moved(cylinder(0.0012, 0.0003, sides=10), (x, s * 0.0443, z), 0, 0, math.pi / 2) for s in (1, -1) for x, z in ((-0.0300, 0.0150), (0.0060, 0.0062))]
    model.append(Part(join(*pins), BRASS))
    return model


def _board(rings) -> Mesh:
    """A sawn board: the same outline, which may have dents, several times behind each other along y."""
    rings = [np.asarray(r) for r in rings]
    v, f = swept(rings)
    count, n = len(rings), len(rings[0])
    v, sides = v[:-2], f[: 2 * n * (count - 1)]
    lid = _filled(rings[0][:, [0, 2]])
    return v, np.vstack([sides, lid, lid[:, ::-1] + (count - 1) * n])


def _filled(p: np.ndarray, outline=None) -> np.ndarray:
    """Triangles that fill an outline, which may have dents, between its own corners or between these points."""
    f = Delaunay(p).simplices
    f = f[within(p[f].mean(axis=1), p if outline is None else outline)]
    a, b, c = p[f].transpose(1, 0, 2)
    left = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) > 0
    return np.where(left[:, None], f, f[:, ::-1])


def within(points: np.ndarray, outline: np.ndarray) -> np.ndarray:
    """Which places are inside of an outline."""
    p, a = np.asarray(points), np.asarray(outline)
    b = np.roll(a, -1, axis=0)
    x, y = p[:, :1], p[:, 1:]
    crosses = (a[:, 1] > y) != (b[:, 1] > y)
    rise = np.where(a[:, 1] == b[:, 1], 1.0, b[:, 1] - a[:, 1])
    return (crosses & (x < a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / rise)).sum(axis=1) % 2 == 1


# ---------------------------------------------------------------- small


NOTE, INK = real("Paper003", "a5ab88", rough=0.8, wide=0.2), paint("2c4735", rough=0.75)
STACKED = real("white_maple_veneer", "a7a98a", rough=0.95, wide=0.07)  # the edges of a hundred notes
KRAFT = real("Paper004", "a47c45", rough=0.75, wide=0.25)
WAX = real("Plastic018A", "5a0d0e", rough=0.30, bump=0.4)
DIGITS = {  # strokes of the numbers on notes
    "0": [[(0.31 + 0.23 * math.cos(t), 0.5 + 0.42 * math.sin(t)) for t in np.linspace(0, math.tau, 17)]],
    "1": [[(0.12, 0.72), (0.32, 0.92), (0.32, 0.08)], [(0.12, 0.08), (0.52, 0.08)]],
    "4": [[(0.48, 0.30), (0.06, 0.30), (0.40, 0.92), (0.40, 0.08)]],
    "7": [[(0.08, 0.92), (0.54, 0.92), (0.24, 0.08)]],
}


def ribbons(lines, wide, lift) -> Mesh:
    """Printed lines: lines x places x 2, so `wide`, laid onto the surface whose height `lift` tells."""
    p = np.asarray(lines, dtype=float)
    along = np.gradient(p, axis=1)
    side = np.stack([-along[..., 1], along[..., 0]], axis=2)
    side *= (np.broadcast_to(wide, p.shape[:2]) / 2)[..., None] / np.maximum(np.linalg.norm(side, axis=2, keepdims=True), 1e-12)
    v = np.stack([p - side, p + side], axis=2)  # lines x places x 2 x 2
    count, steps = p.shape[:2]
    i, j = (n.ravel() for n in np.mgrid[:count, : steps - 1])
    a = 2 * (i * steps + j)
    v = v.reshape(-1, 2)
    return np.column_stack([v, lift(v[:, 0], v[:, 1])]), np.vstack([np.column_stack([a, a + 2, a + 3]), np.column_stack([a, a + 3, a + 1])])


def numbers(words: str, high: float, at, lift, thick=0.17) -> Mesh:
    """Numbers on something flat, their middle at a place."""
    found, x = [], at[0] - 0.31 * high * len(words)
    for c in words:
        for stroke in DIGITS[c]:
            p = finer(stroke, 0.2) * high + (x, at[1] - high / 2)
            found.append(ribbons(p[None], thick * high, lift))
        x += 0.62 * high
    return join(*found)


def _engraving(at, x: float, y: float, lift) -> Mesh:
    """A country house, as notes show them: level lines that are the thicker the darker it is there."""
    v = np.linspace(-0.96, 0.96, 62)
    s = np.linspace(-1, 1, 72)
    u, w = s[None] * np.sqrt(1 - v[:, None] ** 2), np.repeat(v[:, None], len(s), axis=1)
    tone = 0.16 + 0.10 * (w > 0.3)
    house = (np.abs(u) < 0.62) & (w > -0.34) & (w < 0.16)
    tone = np.where(house, 0.24, tone)
    tone = np.where(house & (np.abs((u * 6.45) % 1 - 0.5) < 0.24) & (np.abs((w + 0.34) * 4 % 1 - 0.5) < 0.30), 0.85, tone)
    tone = np.where((np.abs(u) < 0.24 * (0.52 - w) / 0.30) & (w >= 0.16) & (w < 0.52), 0.30, tone)
    tone = np.where((np.abs(u) < 0.66) & (np.abs(w - 0.18) < 0.03), 0.70, tone)
    roof = (w >= 0.20) & (w < 0.38) & (np.abs(u) < 0.62 - 0.5 * (w - 0.20)) & (np.abs(u) >= 0.24 * (0.52 - w) / 0.30)
    tone = np.where(roof, 0.62, tone)
    tree = ((np.abs(u) - 0.80) / 0.17) ** 2 + ((w + 0.02) / 0.40) ** 2 < 1
    tone = np.where(tree, 0.78, tone)
    tone = np.where(w <= -0.34, 0.45 + 0.25 * np.sin(17 * u + 9 * w) * (np.abs(u) > 0.16 * (0.2 - w)), tone)
    lines = np.stack([at[0] + x * u, at[1] + y * w], axis=2)
    return ribbons(lines, 2 * y * 0.96 / len(v) * 1.15 * tone, lift)


def money() -> Model:
    """Six packs of a hundred notes, tied with cord and sealed with wax."""
    rng = np.random.default_rng(12)
    each, model, sheets = 0.0101, [], []
    straps, stripes = [], []
    for k in range(6):
        x, y, yaw = rng.uniform(-0.0012, 0.0012), rng.uniform(-0.0004, 0.0004), rng.uniform(-0.007, 0.007)
        z = (k + 0.5) * each + 0.0001
        turn = lambda mesh: moved(mesh, (x, y, 0), yaw)  # noqa: E731
        model.append(Part(turn(block((0.0732, 0.0319, each / 2 - 0.0004), (0, 0, z))), STACKED))
        for _ in range(11):
            dx, dy = rng.uniform(-0.0009, 0.0009), rng.uniform(-0.0004, 0.0004)
            sheets.append(turn(moved(block((0.0735, 0.0322, 0.00006), (dx, dy, z + rng.uniform(-1, 1) * (each / 2 - 0.0003))), yaw=rng.uniform(-0.003, 0.003))))
        straps.append(turn(block((0.0160, 0.0326, each / 2 - 0.0002), (rng.uniform(-0.002, 0.002), 0, z))))
        stripes += [turn(block((0.0007, 0.03266, each / 2 - 0.00016), (s * 0.0130, 0, z))) for s in (1, -1)]
    curls = rng.uniform(0.0004, 0.0022, 4)

    def top(x, y, less=1.0):
        """The uppermost note: flat under its strap, and turned up a little at its corners."""
        out = np.clip((np.abs(x) - 0.020) / 0.054, 0, 1)
        corner = np.where(x > 0, np.where(y > 0, curls[0], curls[1]), np.where(y > 0, curls[2], curls[3]))
        side = np.clip(np.abs(y) / 0.0325, 0, 1)
        return 6 * each + 0.0002 + less * (0.0006 * out + corner * out**3 * (0.25 + 0.75 * side**2))

    x, y = np.meshgrid(np.linspace(-0.0737, 0.0737, 33), np.linspace(-0.0323, 0.0323, 11), indexing="ij")
    for k, less in enumerate((1.0, 0.72, 0.40)):
        sheets.append(sheet(np.stack([x + 0.0003 * k, y - 0.0002 * k, top(x, y, less) - 0.00022 * k], axis=2), 0.00012))
    sheets.append(sheet(np.stack([x, y, 0 * x + 0.00018], axis=2), 0.0001))
    model.append(Part(join(*sheets), NOTE))
    lift = lambda x, y: top(x, y) + 0.00011  # noqa: E731
    higher = lambda x, y: top(x, y) + 0.00016  # noqa: E731
    # What is printed on it: a frame of woven lines, a rosette with the number, a picture in an oval
    t = np.linspace(-1, 1, 241)
    waves = [np.column_stack([0.0695 * t, s * 0.0277 + 0.0016 * np.sin(1.05 * 138 * t / 5 * math.pi + p)]) for s in (1, -1) for p in np.arange(4) * math.pi / 2]
    waves += [np.column_stack([s * 0.0695 + 0.0014 * np.sin(1.05 * 55 * t / 5 * math.pi + p), 0.0277 * t]) for s in (1, -1) for p in np.arange(4) * math.pi / 2]
    frame = [[(0.0717 * a - 0.0 * b, 0.0299 * b) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1))], [(0.0672 * a, 0.0254 * b) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1))]]
    a = np.linspace(0, math.tau, 217)
    rosette = [np.column_stack([-0.0450 + r * np.cos(a), r * 0.95 * np.sin(a)]) for p in np.arange(6) * math.tau / 72 for r in (0.0130 + 0.0040 * np.cos(12 * (a + p)), 0.0066 + 0.0026 * np.cos(12 * (a - p)))]
    oval = [np.column_stack([0.0440 + f * 0.0150 * np.cos(a), f * 0.0200 * np.sin(a)]) for f in (1.0, 1.05, 1.10)]
    fine_ = [np.column_stack([-0.0690 + 0.1380 * (t + 1) / 2, 0 * t + h]) for h in (0.0215, 0.0208, -0.0212, -0.0219)]
    straight = [ribbons(finer(f, 0.004)[None], 0.0004, lift) for f in frame]
    model.append(Part(join(ribbons(waves, 0.00026, lift), ribbons(rosette, 0.00024, lift), ribbons(oval, 0.00034, lift), ribbons(fine_, 0.00018, lift), *straight, _engraving((0.0440, 0), 0.0143, 0.0193, lift)), INK))
    corners = [numbers("100", 0.0058, (sx * 0.0600, sy * 0.0180), higher) for sx in (1, -1) for sy in (1, -1)]
    model.append(Part(join(numbers("100", 0.0125, (-0.0450, 0), higher, 0.20), *corners), paint("16291d", rough=0.7)))
    model.append(Part(join(numbers("0471740", 0.0030, (-0.0300, 0.0235 - 0.0075), higher, 0.16), numbers("0471740", 0.0030, (0.0268, -0.0165), higher, 0.16)), paint("8c2a22", rough=0.7)))
    for (v, f), colour in model[-3:]:  # the same on the lowest note, which lies face down
        model.append(Part((np.column_stack([v[:, 0], -v[:, 1], 0.00019 - v[:, 2] + top(v[:, 0], v[:, 1])]), f), colour))
    model += [Part(join(*straps), KRAFT), Part(join(*stripes), paint("5b2f1a", rough=0.8))]
    # Cord both ways around, and wax where it crosses
    high, w = 6 * each + 0.0012, 0.0326
    across = bent([(0.0006, -w - 0.0008, 0.030), (0, -w - 0.0008, high), (-0.0005, w + 0.0008, high), (0, w + 0.0008, 0.0006), (0, -w - 0.0008, 0.0006), (0.0006, -w - 0.0008, 0.030)], 0.0022, 5)
    ways = [finer(across, 0.0016), finer(np.column_stack([across[:, 1] * 0.0748 / (w + 0.0008), -across[:, 0], np.where(across[:, 2] > high - 0.0002, across[:, 2] + 0.0006, across[:, 2])]), 0.0016)]
    cords = []
    for path in ways:
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        along = np.gradient(path, axis=0)
        along /= np.linalg.norm(along, axis=1, keepdims=True)
        one = np.cross(along, (0.0, 1.0, 0.0) if np.ptp(path[:, 0]) > 0.1 else (1.0, 0, 0))
        two = np.cross(along, one)
        plies = [path + 0.00042 * (np.cos(s / 0.0011 + p)[:, None] * one + np.sin(s / 0.0011 + p)[:, None] * two) for p in np.arange(3) * math.tau / 3]
        cords.append(strands(plies, 0.00046, one[None], 6))
    model.append(Part(join(*cords), real("rough_linen", "cdbd98", rough=0.95, wide=0.1)))
    a = np.arange(90) * math.tau / 90

    def pressed(a, r, z):
        run = 0.0011 * np.sin(2 * a + 1) + 0.0007 * np.sin(5 * a) + 0.0004 * np.sin(9 * a + 2)  # how it ran before it was cold
        star = np.clip((0.0052 * (1 + 0.42 * np.cos(5 * a)) - r) / 0.0008, 0, 1)
        return np.where(z < 0.0021, run * np.clip(r / 0.011, 0, 1) ** 3, 0) + 0.00045 * star * (z > 0.0012)

    seal = finer(bent([(0.0106, 0.0), (0.0114, 0.0008), (0.0104, 0.0020), (0.0090, 0.0022), (0.0084, 0.0014), (0.0074, 0.0013), (0.0, 0.0013)], 0.0004, 3), 0.0005)
    seal = spun(seal, WAX, 90, pressed)
    model.append(Part(moved(seal.mesh, (0.0006, -0.0004, high + 0.0002)), seal.colour))
    return model


def frog() -> Model:
    """Cast in gold and worn bright, dark in its folds, with garnet eyes under their lids."""
    rng = np.random.default_rng(5)
    warts = np.column_stack([rng.uniform(-40, 26, 46), rng.uniform(1, 25, 46), np.zeros(46)])
    warts = warts[(warts[:, 0] < 6) | (warts[:, 1] < 17)]  # none where a front leg begins
    eye, look = np.array([39.0, 18.6, 58.5]), np.array([0.62, 0.70, 0.36])
    askew = lambda x, z: 0.7 * np.sin(x / 23) - 0.3 * np.sin(z / 11)  # not quite the same on both sides  # noqa: E731

    def body(q):
        big = lumps(q, [((-9, 0, 26), (36, 27, 22)), ((17, 0, 30), (25, 24, 22)), ((32, 0, 43), (23, 25, 15)), ((43, 0, 40), (13.5, 19, 9.5)), ((35, 0, 31), (16, 17, 11)), ((-14, 0, 38), (19, 14, 12)), ((34, 16, 57), (10, 8.5, 9.5))],
                    [((-31, 14, 22), (-6, 25.5, 23), 11.5, 8), ((-6, 26, 19), (-37, 29, 9), 7.0, 5), ((20, 19, 30), (14, 28, 18), 9, 6.5), ((14, 28, 17), (31, 28, 6), 6, 4.6)], 2.6)
        pads = [(12.5, 27), (15.5, 33), (11.5, 38.2), (46.5, 23), (49.5, 28.3), (47.5, 33.6), (39.4, 36.8)]
        small = lumps(q, [((1, 33.5, 2.2), (10, 5.5, 1.3)), ((40, 29.5, 2.1), (6.5, 5.6, 1.3)), *(((x, y, 1.8), (3.0, 2.8, 1.75)) for x, y in pads)],
                      [((-38, 30, 6), (-9, 32, 4), 4.6, 3.8), ((-9, 32, 3.6), (12, 27, 2.0), 2.9, 1.8), ((-9, 33, 3.6), (15, 33, 2.0), 2.9, 1.7), ((-9, 33.5, 3.6), (11, 38, 2.0), 2.9, 1.7),
                       ((31, 28, 5), (46, 23, 2.0), 3.0, 1.7), ((31, 28, 5), (49, 28.3, 2.0), 3.0, 1.7), ((31, 29, 5), (47, 33.4, 2.0), 3.0, 1.7), ((31, 29.5, 5), (39, 36.5, 2.0), 2.8, 1.7)
                       ], 0.9)
        return blended([big, small], 1.1)

    for w in warts:  # they sit on its back
        up = np.linspace(20, 62, 85, dtype=np.float32)
        far = body(np.column_stack([np.full(85, w[0]), np.full(85, w[1]), up]).astype(np.float32))
        w[2] = up[np.flatnonzero(far < 0)[-1]] if (far < 0).any() else -50
    sizes, grown = np.append(rng.uniform(0.9, 2.1, len(warts)), 1.0), cKDTree(warts)

    def far(p):
        q = p.copy()
        q[:, 1] = np.abs(q[:, 1] + askew(q[:, 0], q[:, 2]))
        found = body(q)
        away, which = grown.query(q, distance_upper_bound=5)
        lift = 0.13 * (np.sin(p @ np.float32((0.51, 0.33, 0.12)) + 1.7 * np.sin(p[:, 2] / 6)) + np.sin(p @ np.float32((-0.24, 0.47, 0.41)) + 1.3 * np.sin(p[:, 0] / 5)))
        lift += np.where(away < 5, np.exp(-((away / (0.88 * sizes[which])) ** 2)) * 0.55 * np.sqrt(sizes[which]), 0)
        x = q[:, 0]
        ridge = np.where(x > 2, 20.5, 20.5 + (x - 2) * 0.27)  # a fold runs down its back on either side
        lift += 1.5 * np.exp(-(((q[:, 1] - ridge) / 1.5) ** 2)) * np.clip((27 - x) / 5, 0, 1) * np.clip((x + 34) / 8, 0, 1) * (q[:, 2] > 30)
        mouth = q[:, 2] - (38.2 + 0.0075 * q[:, 1] ** 2 + 0.03 * (56 - x))
        lift -= 1.3 * np.exp(-((mouth / 1.25) ** 2)) * np.clip((x - 23) / 6, 0, 1) * (q[:, 2] > 30)
        for at, r in (((55.5, 5.2, 46.5), 1.0),):
            lift -= 1.3 * np.exp(-((q - np.float32(at)) ** 2).sum(axis=1) / (2 * r * r))
        ear = np.sqrt(((q - np.float32((21.5, 23.5, 47.0))) ** 2).sum(axis=1))
        lift += 0.60 * np.exp(-(((ear - 4.0) / 1.0) ** 2))
        found = found - lift
        e = q - np.float32(eye)
        along = e @ np.float32(look / np.linalg.norm(look))
        off = np.sqrt(np.maximum((e * e).sum(axis=1) - along**2, 0))
        socket = np.maximum(off - 6.9 - 0.6 * np.maximum(along - 1, 0), 0.1 - along)
        found = blended([-blended([-found, socket], 0.4), np.sqrt((off - 6.15) ** 2 + (along - 0.6) ** 2) - 0.75], 0.8)
        return np.maximum(found, 0.02 - q[:, 2])

    gold = refined(refined(cast(far, (-46, -42, 0), (60, 42, 70), 1.15), far, 22), far, 22)
    model = aged(gold, [_old_gold(t) for t in np.linspace(0, 1, 18)], np.linspace(0.002, 0.038, 17))
    for s in (1, -1):
        way = look / np.linalg.norm(look) * (1, s, 1)
        at = (eye * (1, s, 1) - (0, askew(eye[0], eye[2]), 0)) / 1000
        gem = as_skin(fine.globe(16))
        model.append(Part(Skin(gem[0] * 0.0059 + at, gem[1], gem.uv, gem.normals), paint("3a0508", rough=0.05, coat=1.0)))
        lid = circle(0.0060, 64, 0.0009)
        model.append(Part(many(strands([np.vstack([lid, lid[:1]])], 0.00145, (0, 0, 1.0), 16), [at], [way]), _old_gold(0.0)))
        model.append(Part(many(ball((0.0028, 0.0013, 0.0006), (0, 0, 0.0056), 14), [at], [way]), paint("0b0303", rough=0.05, coat=1.0)))
    return model


def _muslin(tone: str) -> Paint:
    """What a doll's skin is made of."""
    return real("rough_linen", tone, rough=0.95, wide=0.15, bump=3.0)


MUSLIN = _muslin("cda184")
LINEN, LACE = real("rough_linen", "c6b393", rough=0.95, wide=0.16, bump=3.0), real("cotton_jersey", "d3c4a8", rough=0.95, wide=0.13, bump=1.5)
CALICO = real("vintage_oil_lamp:vintage_oil_lamp", "b68370", rough=0.95, metal=0.0)  # roses, as they are printed on an old lamp
YARN = [real("Rope001", c, rough=0.97, bump=0.9) for c in ("5c3722", "69412a", "4d2d1c", "764a30")]
THREAD = real("rough_linen", "3d2415", rough=0.95, wide=0.05, bump=1.5)
SATIN = real("crepe_satin", "6b2229", rough=0.45, metal=0.0, wide=0.12)


def bow(size: float, colour: Paint) -> Part:
    """A bow of ribbon that lies on z = 0: two loops, two ends and a knot, for a `size` from its middle to where it ends."""
    t, wide, found = np.linspace(0, 1, 17), np.linspace(-0.5, 0.5, 5), []
    for s in (1, -1):
        loop = np.column_stack([s * size * 0.92 * np.sin(math.pi * t) ** 0.8, 0.10 * size * np.sin(math.tau * t) * s, 0.10 * size + 0.42 * size * np.sin(math.pi * t) * (0.5 - 0.5 * np.cos(math.tau * t)) ** 0.5 * np.where(t < 0.5, 0.2, 1.0)])
        broad = 0.22 * size + 0.50 * size * np.sin(math.pi * t) ** 0.7
        found.append(sheet([[p + (0, w * b, 0.05 * size * math.cos(9 * w + 2 * s)) for w in wide] for p, b in zip(loop, broad)], 0.0003))
        end = np.column_stack([s * size * (0.05 + 0.75 * t), -size * (0.15 + 0.85 * t), size * (0.10 + 0.07 * np.sin(7 * t + s))])
        found.append(sheet([[p + (0.75 * w * size * 0.42, 0.55 * s * w * size * 0.42, 0.03 * size * math.cos(8 * w)) for w in wide] for p in end], 0.0003))
    return Part(join(*found, ball((0.17 * size, 0.20 * size, 0.16 * size), (0, 0, 0.17 * size), 14)), colour)


def stitches(line, out, thick=0.00028, long=0.33) -> Mesh:
    """A seam along a line: threads whose ends go into the cloth, which faces `out` at each of them."""
    middle, way = (line[1:] + line[:-1]) / 2, (line[1:] - line[:-1]) * long
    up = out / np.linalg.norm(out, axis=1, keepdims=True) * thick
    return strands(np.stack([middle + way * x + up * y for x, y in ((-1, -1), (-0.8, 0.3), (0, 0.6), (0.8, 0.3), (1, -1))], axis=1), np.array([0.6, 0.95, 1, 0.95, 0.6]) * thick, out, 6)


def yarn(lines, radius, out, colour: Paint, plies=3) -> Part:
    """Threads of twisted wool that lie on something: only the upper half of each, with the photograph of a rope along it.
    `out` says for all of their places where up is."""
    p, b = np.asarray(lines, dtype=float), np.linspace(-1.9, 1.9, 5)[:, None]
    along = np.gradient(p, axis=1)
    side = np.cross(along, np.broadcast_to(out, p.shape))
    side /= np.maximum(np.linalg.norm(side, axis=2, keepdims=True), 1e-12)
    up = np.cross(side, along)
    up /= np.maximum(np.linalg.norm(up, axis=2, keepdims=True), 1e-12)
    n = np.sin(b) * side[:, :, None] + np.cos(b) * up[:, :, None]
    r = np.broadcast_to(radius, p.shape[:2])
    s = np.cumsum(np.linalg.norm(np.diff(p, axis=1, prepend=p[:, :1]), axis=2), axis=1) / (29 * r.max()) + 0.37 * np.arange(len(p))[:, None]
    uv = np.stack(np.broadcast_arrays(s[:, :, None], plies / 7 * b[:, 0] / math.tau), axis=3)
    i, j, k = (m.ravel() for m in np.mgrid[: len(p), : p.shape[1] - 1, :4])
    a = (i * p.shape[1] + j) * 5 + k
    faces = np.vstack([np.column_stack([a, a + 1, a + 6]), np.column_stack([a, a + 6, a + 5])])
    return Part(Skin((p[:, :, None] + r[:, :, None, None] * n).reshape(-1, 3), faces, uv.reshape(-1, 2), n.reshape(-1, 3)), colour._replace(lay="own"))


def printed(part: Part, gores: int, columns: int, first=0.0) -> Part:
    """A surface of so many columns of points in flowered cotton, sewn from gores. Each shows the flowers from the middle of
    the photograph, from `first` metres on, upright, upside down or mirrored, so that none is like the one beside it."""
    v, n = (np.asarray(x).reshape(-1, columns, 3) for x in (part.mesh[0], part.mesh.normals))
    up = first + np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(v, axis=0), axis=2).mean(axis=1))])
    step, found = (columns - 1) // gores, []
    for k in range(gores):
        p = v[:, k * step : (k + 1) * step + 1]
        across = np.cumsum(np.linalg.norm(np.diff(p, axis=1, prepend=p[:, :1]), axis=2), axis=1)
        across = (across - across[:, -1:] / 2) * (1 if k % 4 < 2 else -1)
        uv = np.dstack(np.broadcast_arrays(0.4385 + across / 0.155, 0.008 + (0.108 - up if k % 2 else up)[:, None] / 0.155))
        found.append(Skin(p.reshape(-1, 3), fine.net(p)[1], uv.reshape(-1, 2), n[:, k * step : (k + 1) * step + 1].reshape(-1, 3)))
    return Part(join(*found), CALICO._replace(lay="own"))


def doll() -> Model:
    """Sewn by hand: a head of muslin, hair of thick wool in two buns, a gathered dress of printed cotton with an apron and lace."""
    rng = np.random.default_rng(7)
    head, round_, cap, over = np.array([0, 0, 0.1755]), np.array([0.0320, 0.0318, 0.0335]), np.array([-0.0045, 0, 0.1800]), np.array([0.0325, 0.0338, 0.0335])
    model: Model = []

    def sewn(line, out, colour, thick=0.00028, long=0.33) -> None:
        model.append(Part(stitches(line, out, thick, long), colour))

    # The dress. Its cloth is gathered at the waist and falls in folds.
    line = smooth([(0.0542, 0.0015), (0.0535, 0.0100), (0.0440, 0.0420), (0.0335, 0.0720), (0.0238, 0.0960), (0.0205, 0.1030)], 9)
    phase = rng.uniform(0, math.tau, 6)

    def folded(a, r, z):
        down = np.clip((0.1030 - z) / 0.09, 0, 1)
        deep = 0.0008 * np.sin(math.pi * np.clip(down * 3, 0, 1)) + 0.0030 * down
        return deep * (0.62 * np.sin(17 * a + 1.3 * np.sin(3 * a + phase[0])) + 0.38 * np.sin(29 * a + phase[1] + 1.1 * np.sin(5 * a + phase[2])) * (1 - 0.5 * down)) - 0.6 * deep

    model.append(printed(spun(line, CALICO, 200, folded), 10, 201))
    # Its hem is turned in, and a round bottom of linen with a weight in it is sewn to that, on which she stands
    a = np.linspace(0, math.tau, 201)[:-1]
    for low, colour in (([(0.0, 0.0003), (0.0200, 0.0003), (0.0380, 0.0004), (0.0445, 0.0010), (0.0472, 0.0026)], LINEN), ([(0.0472, 0.0026), (0.0492, 0.0014), (0.0520, 0.0009), (0.0540, 0.0018), (0.0547, 0.0042)], LACE)):
        r, z = smooth(low, 4).T[..., None]
        under = skin(polar(r + np.clip(r / 0.0135 - 3, 0, 1) * folded(a, None, 0.002), a, z), colour)
        model.append(Part(tuple(under.mesh), LINEN) if colour is LINEN else under)
    turn = np.linspace(0, math.tau, 77)[:, None]
    seam = polar(0.0466 + 0.45 * folded(turn, None, 0.002), turn, 0.0021)[:, 0]
    sewn(seam, np.tile((0, 0, -1.0), (76, 1)), SATIN)
    # Lace along its hem: a strip whose lower edge is scalloped, with holes that show as dark dots
    a = np.linspace(0, math.tau, 481)[:-1]
    rows = []
    for k, z in enumerate((0.0135, 0.0100, 0.0065, 0.0022)):
        r = np.interp(z, line[:, 1], line[:, 0]) + folded(a[None], None, np.array([[z]]))[0] + 0.0010
        low = 0.0020 * np.abs(np.sin(24 * a)) if k == 3 else 0.0
        rows.append(polar(r, a, z - low + (0.0012 if k == 3 else 0)))
    model.append(skin(np.stack(rows[::-1]), LACE))
    dots = np.arange(48) * math.tau / 48 + math.tau / 96
    r = np.interp(0.0060, line[:, 1], line[:, 0]) + folded(dots[None], None, np.array([[0.0060]]))[0] + 0.0011
    model.append(Part(many(cylinder(0.0006, 0.0001, sides=8), polar(r, dots, 0.0060), polar(1.0, dots, 0.0)), DARK))
    # The bodice with its buttons, a sash with a bow at the back
    bodice = smooth([(0.0212, 0.1015), (0.0228, 0.1120), (0.0236, 0.1240), (0.0200, 0.1360), (0.0125, 0.1440)], 6)
    model.append(printed(spun(bodice, CALICO, 72, lambda a, r, z: 0.0003 * np.sin(23 * a + phase[3]) * np.clip((0.112 - z) / 0.01, 0, 1)), 4, 73, 0.03))
    high = np.array([0.1110, 0.1190, 0.1270])
    model.append(Part(many(ball((0.0015, 0.0015, 0.0009), sides=12), np.column_stack([np.interp(high, bodice[:, 1], bodice[:, 0]) + 0.0002, [0.0002, -0.0002, 0.0001], high]), (1.0, 0, 0.05)), PEARL))
    sash = [(0.0222, 0.0975), (0.0236, 0.0985), (0.0238, 0.1015), (0.0236, 0.1045), (0.0226, 0.1055)]
    model.append(spun(finer(sash, 0.001), SATIN, 90, lambda a, r, z: 0.0003 * np.sin(1500 * z + 2 * np.sin(3 * a))))
    tied = bow(0.0165, SATIN)
    model.append(Part(many(tied.mesh, [(-0.0232, 0, 0.1015)], [(-1.0, 0, 0.10)]), SATIN))
    # An apron over it, stitched down along its edge, with a pocket of the same cloth as the dress
    angles, high = np.linspace(-0.74, 0.74, 61), np.linspace(0.0215, 0.0985, 24)

    def apron(angle, z, out=0.0011):
        narrow, close = angle * (0.50 + 0.50 * np.clip((0.0985 - z) / 0.045, 0, 1)), np.clip((np.abs(angle) - 0.56) / 0.16, 0, 1)  # at its sides
        r = np.interp(z, line[:, 1], line[:, 0]) + (0.60 + 0.40 * close) * folded(narrow, None, z) + (0.0010 + out) * (1 - 0.70 * close)
        return polar(r, narrow, z - 0.0022 * np.abs(np.sin(8 * angle)) * np.exp(-((z - 0.0215) / 0.003) ** 2))

    model.append(skin(apron(angles[None], high[:, None]), LINEN, False))
    model.append(Part(sheet(apron(angles[None], high[:, None], 0.0007), 0.0006), LINEN))
    across, pocket = np.linspace(-0.23, 0.23, 13)[None], np.linspace(0.044, 0.064, 8)[:, None]
    model.append(printed(skin(apron(across, pocket, 0.0022), CALICO, False), 1, 13, 0.046))
    model.append(Part(join(sheet(apron(across * 1.03, pocket, 0.0016), 0.0008), sheet(apron(across * 1.03, np.linspace(0.0618, 0.0648, 4)[:, None], 0.0021), 0.0009)), LINEN))
    for wide, low, top, step, out in ((0.70, 0.026, 0.096, 0.0028, 0.0011), (0.212, 0.0453, 0.0610, 0.0020, 0.0023)):
        t = np.concatenate([np.full(int((top - low) / step), -wide), np.linspace(-wide, wide, int(0.10 * wide / step))[1:-1], np.full(int((top - low) / step), wide)])
        z = np.full(len(t), low)
        z[t == -wide], z[t == wide] = np.linspace(top, low, (t == -wide).sum()), np.linspace(low, top, (t == wide).sum())
        seam = apron(t[:, None], z[:, None], out)[:, 0]
        sewn(seam, (seam[1:] + seam[:-1]) * (1, 1, 0), SATIN)
    # Arms in puffed sleeves
    for s in (1, -1):
        path = curve([(0.000, s * 0.0170, 0.1310), (0.0055, s * 0.0310, 0.1160), (0.0140, s * 0.0405, 0.0995), (0.0290, s * 0.0430, 0.0835)], 26)
        t = np.linspace(0, 1, 26)
        arm = tube(path, 0.0062 + 0.0009 * np.exp(-(((t - 0.97) / 0.09) ** 2)) - 0.0012 * np.exp(-(((t - 0.80) / 0.06) ** 2)), 18)
        thumb = tube([path[-5] + (0, -s * 0.004, 0.003), path[-3] + (0.001, -s * 0.0075, 0.0045), path[-2] + (0.001, -s * 0.0088, 0.0048)], [0.0026, 0.0024, 0.0012], 9)
        model.append(Part(join(arm, thumb, ball(0.0076, path[-1], 20)), MUSLIN))
        part = path[:17]
        along = np.gradient(part, axis=0)
        along /= np.linalg.norm(along, axis=1, keepdims=True)
        side = np.cross(along, (1.0, 0, 0.2))
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        up, b, u = np.cross(along, side), np.arange(48) * math.tau / 48, np.linspace(0, 1, 17)
        fat = np.interp(u, [0, 0.25, 0.60, 0.86, 0.90, 0.95, 1.0], [0.0085, 0.0112, 0.0112, 0.0076, 0.0072, 0.0086, 0.0090])[:, None]
        fat = fat + 0.0006 * np.cos(14 * b + s) * np.interp(u, [0, 0.5, 0.86, 1], [0.8, 0.3, 1.3, 1.6])[:, None]
        rings = part[:, None] + fat[:, :, None] * (np.cos(b)[None, :, None] * side[:, None] + np.sin(b)[None, :, None] * up[:, None])
        model.append(printed(skin(rings, CALICO), 2, 49, 0.02))
        model.append(Part(strands([np.vstack([rings[14], rings[14][:1]])], 0.0007, along[14], 6), LACE))
    # A collar of lace in two layers, gathered around the neck
    a, q = np.linspace(0, math.tau, 433)[:-1], np.linspace(0, 1, 6)[:, None]
    for wide, low, waves, start in ((0.0100, 0.0046, 15, 0.4), (0.0064, 0.0014, 12, 2.1)):
        wave = waves * a + 0.8 * np.sin(2 * a + start) + 0.5 * np.sin(3 * a + 2 * start)
        frill = polar(0.0118 + wide * q + 0.0005 * np.abs(np.sin(36 * a)) * (q > 0.95), a - 0.30 / waves * q * np.sin(2 * wave), 0.1450 - low * q**1.4 + (0.0017 + 0.0005 * np.sin(4 * a + start)) * q * np.sin(wave))
        above = skin(frill[::-1], LACE)
        model += [above, skin(frill - (0, 0, 0.0004), LACE)]
        eyes, ways = (np.asarray(x).reshape(6, -1, 3)[1, 3:-1:6] for x in (above.mesh[0], above.mesh.normals))
        model.append(Part(many(cylinder(0.00042, 0.00005, sides=8), eyes + 0.0001 * ways, ways), paint("6e4d44", rough=0.9)))
    # The head, stuffed not quite evenly, and a face that is sewn on
    def shaped(ways, out=0.0) -> np.ndarray:
        """Where the cloth of the head is: with a nose, full cheeks and a chin, and drawn in where eyes and mouth are sewn on."""
        v = np.atleast_2d(np.asarray(ways, dtype=float))
        v = v / np.linalg.norm(v, axis=1, keepdims=True)

        def near(x, y, z, wide):
            return np.exp(-((v - np.array([x, y, z]) / math.hypot(x, y, z)) ** 2).sum(axis=1) / wide)

        out = out + 0.0005 * fine.humps(v, 1.1, 4) + 0.0018 * near(1, 0, -0.09, 0.013) + 0.0024 * near(0.78, 0, -0.64, 0.05) - 0.0011 * near(0.95, 0, 0.36, 0.16)
        for s in (1, -1):
            out = out + 0.0030 * near(0.78, s * 0.54, -0.30, 0.08) - 0.0017 * near(0.925, s * 0.345, 0.115, 0.013) - 0.0012 * near(0.90, s * 0.275, -0.375, 0.006)
        slim = 1 - 0.13 * np.clip(-v[:, 2:] - 0.40, 0, 1)
        return head + v * round_ * np.hstack([slim**0, slim, slim**0]) + v * np.broadcast_to(out, len(v))[:, None]

    v, f = fine.globe(36)
    face = as_skin((shaped(v), f))

    def from_cheeks(p):
        way = (p - head) / round_
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        return np.minimum(*(np.linalg.norm(way - (0.86, s * 0.44, -0.26), axis=1) for s in (1, -1)))

    rest = face
    for limit, tone in ((0.10, "c17f6a"), (0.15, "c4866f"), (0.20, "c68d74"), (0.25, "c99479"), (0.30, "cb9a7e"), (None, None)):
        inner, rest = parted(rest, from_cheeks(rest[0]) - limit) if limit else (rest, None)
        model += laid(inner, _muslin(tone) if tone else MUSLIN)
    for s in (1, -1):
        way = np.array([0.925, s * 0.345, 0.115])
        out = way / np.linalg.norm(way)
        model.append(Part(many(ball((0.0034, 0.0038, 0.0021), (0, 0, 0.0006), 20), shaped(way, 0.0002), [out]), paint("15100e", rough=0.06, coat=1.0)))
        for high, bend, count in ((0.0, 0.150, 8), (0.215, 0.055, 7)):  # lashes and a brow
            t = np.linspace(-1.15, 1.15, count)
            sewn(shaped(way + np.column_stack([0 * t, 0.140 * np.sin(t), high + bend * np.cos(t)]), 0.0002), np.tile(out, (count - 1, 1)), THREAD, 0.00034, 0.47)
    t = np.linspace(-1.35, 1.35, 13)
    line = shaped(np.column_stack([0 * t + 0.93, 0.265 * np.sin(t), -0.36 - 0.085 * np.cos(t)]), 0.0003)
    sewn(line, np.tile((1.0, 0, -0.3), (12, 1)), real("crepe_satin", "7a2c30", rough=0.45, metal=0.0, wide=0.12), 0.00052, 0.47)
    # Hair of thick wool: from the parting, and from where it grows around the face and the neck, up to a bun on each side
    edge = curve([(0.80, 0.06, 0.585), (0.80, 0.34, 0.50), (0.66, 0.68, 0.30), (0.50, 0.86, 0.02), (0.22, 0.93, -0.28), (-0.25, 0.82, -0.50), (-0.66, 0.40, -0.64), (-0.77, 0.03, -0.64)], 38)

    def crown(ways, lift=0.0) -> np.ndarray:
        """Places on the head or on the cap of hair over it, each way from the middle of the head."""
        w = np.asarray(ways, dtype=float)
        w = w / np.linalg.norm(w, axis=-1, keepdims=True)
        far = []
        for at, radii in ((head, round_), (cap, over)):
            q, o = w / radii, (head - at) / radii
            a, b = (q * q).sum(axis=-1), (q * o).sum(axis=-1)
            far.append((np.sqrt(b * b - a * (o @ o - 1)) - b) / a)
        return head + w * (np.maximum(*far) + lift)[..., None]

    grown, t = [], np.linspace(0, 1, 13)[:, None]
    root, count = 0.0024 * np.exp(-t[:, 0] / 0.05), 36  # how deep their ends are in
    for s in (1, -1):
        parting = np.radians(np.linspace(36, 214, 46) + s)
        for start in np.vstack([np.column_stack([np.cos(parting), 0 * parting - 0.02 * s, np.sin(parting)]), edge * (1, s, 1)]):
            way = start * (1 - t) + np.array([-0.17, 0.79 * s, 0.59]) * t + np.sin(math.pi * t) * (rng.normal(0, 0.022, 3) + (0, 0.10 * s, -0.04))
            grown.append(crown(way, 0.0010 + rng.uniform(-0.0004, 0.0006) - root))
    for y in np.linspace(-0.72, 0.72, count) + rng.uniform(-0.015, 0.015, count):  # the fringe
        way = np.array([0.50, 0.45 * y, 0.86]) * (1 - t) + np.array([0.92 - 0.2 * y * y, y + rng.uniform(-0.03, 0.03), 0.42 + 0.10 * y * y + rng.uniform(-0.05, 0.04)]) * t
        grown.append(crown(way, 0.0022 + rng.uniform(-0.0003, 0.0007) - 1.5 * root - 0.0006 * t[:, 0] ** 3))
    grown, thick = np.array(grown), np.full((len(grown), 13), 0.00112)
    thick[-count:, -2:] *= (0.90, 0.40)
    for k, wool in enumerate(YARN):
        model.append(yarn(grown[k::4], thick[k::4], grown[k::4] - head, wool))
    first, which = rng.integers(1, 7, 240), rng.choice(len(grown), 240)  # single hairs that stand off, and frayed ends
    loose, off = grown[which[:, None], first[:, None] + np.arange(6)], np.linspace(0, 1, 6)[None, :, None] ** 1.5
    loose = loose + (loose - head) * (0.03 + rng.uniform(0.01, 0.07, (240, 1, 1)) * off) + rng.normal(0, 0.0014, (240, 1, 3)) * off
    ends, way = (np.repeat(x, 7, axis=0) for x in (grown[-count:, -2], grown[-count:, -1] - grown[-count:, -3]))
    way = way / np.linalg.norm(way, axis=1, keepdims=True) + rng.normal(0, 0.30, way.shape)
    frayed = ends[:, None] + rng.normal(0, 0.0004, (len(ends), 1, 3)) + way[:, None] * np.linspace(0, 1, 4)[None, :, None] * rng.uniform(0.0025, 0.0050, (len(ends), 1, 1))
    model.append(Part(join(strands(loose, 0.00009, loose - head, 3), strands(frayed, 0.00013, frayed - head, 3)), YARN[3]._replace(stuff="", lay="")))

    def turned(ways):  # as an angle from the crown, and around it
        w = ways / np.linalg.norm(ways, axis=1, keepdims=True)
        return np.arctan2(w[:, 1], w @ (0.7071, 0, 0.7071)), np.arccos(np.clip(w @ (-0.7071, 0, 0.7071), -1, 1))

    v, f = fine.globe(16)
    here, there = turned(v), turned(np.vstack([edge, edge * (1, -1, 1)]))
    grows = here[1] < np.interp(here[0], there[0], there[1], period=math.tau) - 0.12
    model.append(Part((crown(v, 0.0001), f[grows[f].all(axis=1)]), YARN[2]._replace(wide=0.03)))  # what shows between them
    t = np.linspace(0, 1, 220)
    for s in (1, -1):
        at, out = np.array([-0.0065, s * 0.0305, 0.1985]), np.array([-0.05, s * 0.84, 0.54])
        place = lambda q: many((q.reshape(-1, 3), np.zeros((0, 3), dtype=int)), [at], [out])[0].reshape(q.shape)  # noqa: B023,E731
        turns, p = 5.6 * math.tau * t * s, np.arange(3)[:, None] * math.tau / 3 + 112 * t  # three threads around each other
        r, rise = 0.0112 * np.sqrt(1 - t * 0.985), 0.0012 + 0.0112 * t**0.8
        coil, up = place(polar(r + 0.00112 * np.cos(p), turns, rise + 0.00112 * np.sin(p))), place(polar(np.cos(p), turns, np.sin(p))) - at
        model += [yarn(coil[k : k + 1], 0.00118, up[k : k + 1], YARN[k]) for k in range(3)]
        model.append(Part(many(ball((0.0095, 0.0095, 0.0095), (0, 0, 0.001), 12), [at], [out]), YARN[2]))
        tied = bow(0.0095, SATIN)
        model.append(Part(many(tied.mesh, [at + np.array([0.0092, s * 0.0025, -0.0075])], [(0.80, s * 0.55, -0.10)], 0.3 * s), SATIN))
    return model


FUR = [real("curly_teddy_natural", c, rough=0.95, wide=0.16) for c in ("2e1c11", "4a2f1c", "5f3f27")]
VINYL = real("Plastic010", "b98560", rough=0.42, wide=0.2)
VELVET = real("velour_velvet", "6b1b22", rough=0.90, wide=0.17, bump=1.5)
BRAID, GILT = real("Metal048C", "b98f43", rough=0.42, wide=0.05), real("Rope001", "c0923f", rough=0.42, metal=0.9)
TICKING = [real("rough_linen", c, rough=0.95, wide=0.06, bump=2.0) for c in ("bdb096", "6a2422")]


def combed(mesh: Mesh, way, count: int, long: float, seed: int, wide=0.00022, keep=None) -> Mesh:
    """Hairs all over a surface. They lie down the way that `way` says for a place, and no two are alike."""
    rng, (v, f) = np.random.default_rng(seed), mesh
    corners = np.asarray(v)[np.asarray(f)]
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    some, share = rng.choice(len(f), count, p=area / area.sum()), rng.dirichlet((1, 1, 1), count)
    at = np.einsum("ij,ijk->ik", share, corners[some])
    out = np.einsum("ij,ijk->ik", share, mesh.normals[np.asarray(f)[some]])
    if keep is not None:
        good = keep(at)
        at, out = at[good], out[good]
    lie = way(at)
    lie = lie - out * (lie * out).sum(axis=1, keepdims=True)
    return blades(at - 0.0004 * out, 0.62 * out + lie + rng.normal(0, 0.22, at.shape), long * rng.uniform(0.55, 1.15, len(at)), rng, wide)


def toy_monkey() -> Model:
    """Plush with a face and paws of vinyl, dressed for the circus, a cymbal strapped to each hand."""
    rng = np.random.default_rng(3)

    def mirrored(p):
        q = p.copy()
        q[:, 1] = np.abs(q[:, 1])
        return q

    def fur(p):
        q = mirrored(p)
        head = lumps(q, [((-4, 0, 135), (27.5, 30, 27)), ((0, 0, 121), (24, 27, 17))], [((0, 0, 100), (0, 0, 122), 17, 18)], 5.0)
        arm = lumps(q, (), [((2, 27, 93), (16, 40, 79), 10.5, 8.6), ((16, 40, 79), (43, 33, 75.5), 8.8, 7.0), ((0, 18, 92), (2, 27, 93), 13, 10.5)], 3.0)
        found = blended([head, arm], 3.0)
        return found + 1.1 * fine.humps(p, 14.0, 6, 2).astype(np.float32)

    coat = cast(fur, (-38, -52, 64), (54, 52, 168), 2.2)
    model = laid(coat, FUR[0])
    centre = np.array([0, 0, 0.128])

    def lie(at):  # down the head and along the arms
        arm = np.abs(at[:, 1]) * 1000 + at[:, 0] * 200 > 34
        arm &= at[:, 2] < 0.100
        s = np.sign(at[:, 1])
        tufts = np.column_stack([fine.humps(at, 0.008, seed, 2) for seed in (21, 22, 23)])
        return 0.55 * tufts + np.where(arm[:, None], np.column_stack([np.full(len(at), 1.0), 0.25 * s, np.full(len(at), -0.7)]), (at - centre) * (12, 14, 0) + (-0.25, 0, -1.0))

    def bare(at):  # none where the face, the hat and the cymbals are
        x, y, z = at.T * 1000
        face = (x > 9) & ((np.abs(y) / 20.5) ** 2 + ((z - 130.5) / 24) ** 2 < 1)
        arm = np.maximum(np.abs(y) - 26, x - 12) > 0
        return ~face & ~((np.hypot(x + 3, y) < 13) & (z > 158)) & ~((x > 41) & (z < 100)) & ((z > 97) | arm)

    for k, (colour, count) in enumerate(zip(FUR, (7000, 9000, 5000))):
        model.append(Part(combed(coat, lie, count, 0.0062, 11 + k, 0.00013, bare), colour._replace(stuff="", lay="")))

    # The face, moulded in one piece: brows, a muzzle and a grin
    def face(p):
        q = mirrored(p)
        found = lumps(q, [((16, 0, 132), (15.5, 21.5, 25)), ((25.5, 0, 121.5), (13.5, 18.5, 12.5)), ((25, 9.5, 143), (8.5, 10.5, 9.5)), ((36.5, 0, 131), (3.4, 5.4, 3.2))], [((33, 0, 152), (30, 15, 150), 2.4, 1.8)], 2.4)
        mouth = np.sqrt((q[:, 1] / 13.8) ** 2 + ((q[:, 2] - 120.2 - 0.022 * q[:, 1] ** 2) / 5.2) ** 2 + 1e-6)
        found = -blended([-found, np.maximum((mouth - 1) * 4.6, 33.5 - q[:, 0])], 0.7)
        eye = np.sqrt(((q - np.float32((30.5, 9.6, 143.0))) ** 2).sum(axis=1))
        found = np.maximum(found, 7.3 - eye)
        lid = np.sqrt((np.sqrt(((q - np.float32((30.5, 9.6, 143.0)))[:, 1:] ** 2).sum(axis=1) + 1e-6) - 6.6) ** 2 + (q[:, 0] - 32.6) ** 2) - 1.15
        nostril = np.exp(-((q - np.float32((39.2, 2.6, 129.6))) ** 2).sum(axis=1) / 2.8)
        return blended([found, lid], 0.8) + 2.2 * nostril

    model += laid(refined(cast(face, (6, -23, 104), (43, 23, 160), 1.15), face), VINYL)

    def ears(p):  # hollowed out like a spoon
        q = mirrored(p)
        whole, bowl = lumps(q, [((-3, 35.5, 139), (5.0, 11.0, 12.5))], (), 1.0), 9.0 - np.sqrt(((q - np.float32((6.5, 39.5, 138.5))) ** 2 / np.float32((1.0, 1.25, 1.35))).sum(axis=1))
        return -blended([-whole, -bowl], 0.9)

    model += laid(cast(ears, (-10, -48, 125), (6, 48, 153), 1.1), VINYL)
    model.append(Part(moved(ball((0.0040, 0.0130, 0.0054), (0, 0, 0), 18), (0.0312, 0, 0.1212)), paint("4a0f10", rough=0.5)))
    # Big teeth of ivory in two rows of gum
    ivory, gums = [], []
    for z, lift, up in ((0.1234, 18.5, 1), (0.1184, 21.5, -1)):
        wide = np.array([1.20, 1.30, 1.45, 1.65, 1.60, 1.45, 1.25, 1.20]) / 1000 if up > 0 else np.array([1.25, 1.35, 1.40, 1.45, 1.40, 1.45, 1.30, 1.20]) / 1000
        middle = np.cumsum(2 * wide - 0.00012) - wide
        for y, w in zip(middle - (middle[-1] + wide[-1]) / 2, wide):
            place = 0.0374 - 40 * y * y, y, z + lift * y * y + rng.uniform(-0.00015, 0.00015)
            ivory.append(moved(rounded_block((0.0014, w, 0.0024 - 9.0 * y * y), 0.00042), place, -y * 60 + rng.uniform(-0.04, 0.04)))
        y = np.linspace(-0.0104, 0.0104, 15)
        gums.append(np.column_stack([0.0377 - 40 * y * y - 0.0030 * (np.abs(y) / 0.0104) ** 8, y, z + lift * y * y + up * (0.0025 - 9.0 * y * y + 0.0003 * np.cos(math.tau * y / 0.0028))]))
    model += [Part(join(*ivory), real("Plastic010", "d8c59c", rough=0.24, coat=0.5)), Part(strands(gums, 0.0012, (1.0, 0, 0), 8), real("Plastic010", "8a3a36", rough=0.30, coat=0.5))]
    for s in (1, -1):
        at, out = np.array([0.0300, s * 0.0096, 0.1430]), np.array([1.0, s * 0.10, -0.05])
        white = as_skin((fine.globe(18)[0] * 0.0066 + at, fine.globe(18)[1]))
        out /= np.linalg.norm(out)
        side = np.linalg.norm(white[0] - at - out * 0.0066, axis=1)
        pupil, more = parted(white, side - 0.0024)
        iris, eye = parted(more, np.linalg.norm(more[0] - at - out * 0.0066, axis=1) - 0.0043)
        for part, colour in ((pupil, "0a0807"), (iris, "8a4a14"), (eye, "e9dfc6")):
            model.append(Part(tuple(part), paint(colour, rough=0.05, coat=1.0)))
    # Trousers of striped ticking on two short legs, sewn from strips
    body = [(0.0405, 0.0010), (0.0425, 0.0080), (0.0428, 0.0200), (0.0418, 0.0330), (0.0400, 0.0420)]
    line, count = smooth(body, 6), 30
    line = np.vstack([[(0.0, 0.0012), (0.030, 0.0006)], line])

    def legs(a, r, z):
        front = np.maximum(np.cos(a - 0.50), np.cos(a + 0.50))
        leg = 0.0058 * np.clip((front - 0.80) / 0.20, 0, 1) ** 0.7 * np.clip((0.032 - z) / 0.014, 0, 1)
        return leg - 0.0016 * np.exp(-((a - math.tau * np.round(a / math.tau)) / 0.10) ** 2) * (z < 0.035) + 0.0005 * np.sin(9 * a + 160 * z) + 0.0004 * np.sin(23 * a)

    for k in (0, 1):
        strips = []
        for i in range(k, count, 2):
            a = (i + np.linspace(0, 1, 7)) * math.tau / count
            out = legs(a[None], line[:, :1], line[:, 1:]) * (line[:, :1] > 0.036)
            strips.append(skin(polar(line[:, :1] + out, a, line[:, 1:]), TICKING[k], False).mesh)
        model.append(Part(join(*strips), TICKING[k]._replace(lay="own")))
    # Its feet, whose soles one sees, with toes like fingers
    foot = lambda p: lumps(mirrored(p), [((46.5, 21.5, 10.0), (4.6, 7.6, 9.6)), ((49.3, 21.5, 8.0), (2.6, 5.6, 6.0))], [((47.0, 16.5 + 3.3 * k, 15.5), (50.0 - 0.3 * abs(k - 1.5), 15.6 + 3.9 * k, 20.0 - 0.5 * abs(k - 1.5)), 2.6, 1.9) for k in range(4)] + [((47.0, 15.5, 9.0), (51.0, 11.8, 12.0), 2.7, 2.0)], 0.9)  # noqa: E731
    model += laid(cast(foot, (38, -34, 0), (56, 34, 26), 1.2), VINYL)
    # A waistcoat of velvet, open in front, with braid along its edges, buttons of brass
    cut = np.unique(np.concatenate([np.linspace(0.30, math.tau - 0.30, 181), math.pi + np.linspace(-0.07, 0.07, 29)]))
    shape = smooth([(0.0418, 0.0360), (0.0405, 0.0500), (0.0385, 0.0640), (0.0360, 0.0760), (0.0325, 0.0870), (0.0262, 0.0965), (0.0185, 0.1020)], 5)
    spread = np.linspace(0, 1, len(shape))[:, None]
    angle = math.pi + (cut[None] - math.pi) * (1 - 0.055 * np.sin(math.pi * spread) + 0.02 * spread)
    wavy = 0.0007 * np.sin(5 * cut + 1)[None] * (1 - spread) + 0.0004 * np.sin(13 * cut)[None] * (1 - spread) ** 2
    wavy = wavy + 0.0009 * np.sin(9 * cut + 14 * spread) * np.sin(math.pi * spread) * np.exp(-((np.abs(cut - math.pi) - 0.85) / 0.50) ** 2)
    away = cut - math.pi  # from the seam down its back; below a half belt the cloth falls in folds
    wavy = wavy + 0.0004 * np.exp(-(((np.abs(away) - 0.045) / 0.028) ** 2)) - 0.0009 * np.exp(-((away / 0.013) ** 2))
    wavy = wavy + 0.0013 * np.cos(15 * away) * np.exp(-((away / 0.45) ** 2)) * np.clip((0.0535 - shape[:, 1:]) / 0.013, 0, 1)
    outside, middle, inside = (polar(shape[:, :1] + lift + wavy, angle, shape[:, 1:]) for lift in (0.0018, 0.0012, 0.0006))
    model += [skin(outside, VELVET, False), skin(inside[::-1, ::3], VELVET, False)]

    def braided(edge, size=1.0) -> Part:
        """Three gilded threads, plaited along an edge."""
        edge = finer(edge, 0.0010 * size)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))]) / 0.00085 / size
        out = edge * (1, 1, 0) / np.linalg.norm(edge[:, :2], axis=1, keepdims=True)
        side = np.cross(out, np.gradient(edge, axis=0))
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        plaits = [edge + size * (0.00075 * np.cos(s + p)[:, None] * side + 0.00045 * np.sin(2 * s + 2 * p)[:, None] * out) for p in np.arange(3) * math.tau / 3]
        return yarn(plaits, 0.00064 * size, out, GILT)

    model.append(braided(np.vstack([middle[:, 0], middle[-1, 1:-1], middle[::-1, -1], middle[0, ::-1]])))
    for side in (0.058, -0.058):  # stitches beside the seam
        z = np.arange(0.0385, 0.0985, 0.0023)
        seam = polar(np.interp(z, shape[:, 1], outside[:, np.abs(away - side).argmin(), :2] @ (-1.0, 0)) / math.cos(side) + 0.0002, math.pi + side, z)
        model.append(Part(stitches(seam, np.tile((-1.0, 0, 0.15), (len(z) - 1, 1)), 0.00034, 0.34), BRAID))
    button = fine.lathe([(0, 0), (0.0030, 0), (0.0033, 0.0006), (0.0031, 0.0013), (0.0024, 0.0014), (0.0021, 0.0009), (0.0008, 0.0009), (0, 0.0012)], 22)
    at = outside[[6, 13, 20], 10]
    model.append(Part(many(button, at, at * (1, 1, 0)), BRASS))
    a, z = np.linspace(-0.50, 0.50, 41), np.linspace(-1, 1, 9)[:, None]  # the belt, with round ends
    belt = polar(np.interp(0.0562 + 0.0040 * z, shape[:, 1], shape[:, 0]) + 0.0034, math.pi + a * (1 - 0.10 * z**2), 0.0562 + 0.0040 * z)
    model.append(Part(sheet(belt, 0.0012), VELVET))
    model.append(braided(np.vstack([belt[0], belt[1:-1, -1], belt[-1, ::-1], belt[-2::-1, 0]]) * (1.014, 1.014, 1), 0.65))
    at = belt[4, [4, -5]] * (1.014, 1.014, 1)
    model.append(Part(many(button, at, at * (1, 1, 0)), BRASS))
    # A shirt under it, and a bow
    shirt = smooth([(0.0398, 0.0400), (0.0372, 0.0640), (0.0310, 0.0880), (0.0205, 0.1010)], 6)
    front = np.linspace(-0.42, 0.42, 17)
    model.append(skin(polar(shirt[:, :1] + 0.0004 * np.cos(30 * front), front, shirt[:, 1:]), TICKING[0], False))
    tied = bow(0.0125, SATIN)
    model.append(Part(many(tied.mesh, [(0.0232, 0, 0.1025)], [(1.0, 0, 0.42)]), SATIN))
    # The hat: a fez with braid and a tassel
    hat = finer(bent([(0.0168, 0.1515), (0.0172, 0.1565), (0.0168, 0.1600), (0.0142, 0.1792), (0.0, 0.1800)], 0.0012, 4), 0.0015)
    tilt = lambda mesh: moved(mesh, (-0.003, 0, -0.0004), 0, 0.02, 0.06)  # noqa: E731
    found = [spun(hat, VELVET, 60), rope(0.0174, 0.0008, 40, BRAID, 0.1600)]
    model += [Part(tilt(p.mesh), p.colour) for p in found]
    cord = curve([(0, 0, 0.1805), (-0.006, 0.006, 0.1812), (-0.0115, 0.0115, 0.1790), (-0.0130, 0.0130, 0.1715)], 20)
    ends = [np.linspace(cord[-1] + (0.0004 * math.cos(t), 0.0004 * math.sin(t), 0), cord[-1] + (0.0016 * math.cos(t) - 0.0006, 0.0016 * math.sin(t) + 0.0006, -0.0085), 5) for t in np.linspace(0, math.tau, 16)[:-1]]
    model.append(Part(tilt(join(strands([cord], 0.0006), strands(ends, 0.00036), ball(0.0016, (0, 0, 0.1805), 10), ball((0.0014, 0.0014, 0.0018), tuple(cord[-1]), 10))), BRAID))
    # Cymbals of spun brass, each held by a strap of leather
    profile = [(0.0020, 0.0052), (0.0052, 0.0048), (0.0070, 0.0030), (0.0082, 0.0020), (0.0120, 0.0016), (0.0180, 0.0008), (0.0236, -0.0004), (0.0240, -0.0007), (0.0236, -0.0010), (0.0180, 0.0002), (0.0120, 0.0010), (0.0080, 0.0014), (0.0066, 0.0024), (0.0050, 0.0042), (0.0020, 0.0046)]
    disc = spun(finer(bent(profile[::-1], 0.0012, 2), 0.0011), BRASS._replace(rough=0.20, wide=0.25), 80, lambda a, r, z: 0.00006 * np.sin(r / 0.00022))
    path = curve([(0.0030, 0, 0.0050), (0.0035, 0, 0.0082), (0, 0, 0.0098), (-0.0035, 0, 0.0082), (-0.0030, 0, 0.0050)], 14)
    leather = sheet([[p + (0, w, 0) for w in (-0.0028, 0, 0.0028)] for p in path], 0.0008)
    for s, lean in ((1, 0.10), (-1, -0.04)):
        there = lambda mesh: moved(moved(mesh, roll=-s * math.pi / 2), (0.0535, s * 0.0150, 0.0765), lean, 0.05 * s)  # noqa: B023,E731
        model += [Part(there(disc.mesh), disc.colour), Part(there(leather), real("Leather037", "4a2a18", rough=0.5, wide=0.12))]
        hand = cast(lambda p: lumps(p, [((45, s * 30.5, 76), (8.0, 6.2, 7.6))], [((47, s * 27.5, 80 - 4.4 * k), (55.5, s * 23.5, 80.5 - 4.0 * k), 2.5, 2.1) for k in range(4)] + [((44, s * 29, 81), (50, s * 25.5, 85.5), 2.5, 2.1)], 1.1), (34, min(20 * s, 40 * s), 64), (60, max(20 * s, 40 * s), 90), 1.1)  # noqa: B023
        model += laid(hand, VINYL)
    return model


# The land of the earth: degrees to the east and north of the corners of its coasts, each land on a line
COASTS = [[tuple(map(float, corner.split(","))) for corner in land.split()] for land in """
-17,15 -17,21 -13,28 -10,30 -6,35.5 0,36 10,37 11,34 15,32 20,31 23,33 29,31 32.5,31 34,28 37,21 39,16 43,12 45,10.5 51,12 50,8 47,3 42,-1 39,-6 40.5,-11 40,-15 35,-20 35,-24 32.5,-29 28,-33 22,-34 18.5,-34 17,-29 14.5,-22 12,-17 13.5,-11 12,-6 9,-1 9.5,3.5 6,4.5 1,6 -4,5 -8,4.5 -13,8.5 -16.5,12
-9,37 -9,43 -2,43.5 -1,46 -4.5,48.5 1.5,50 4,52 8,54 8.5,57 10.5,57.5 10.5,54.5 14,54 19,54.5 21,57 24,58 28,60 23,60 21.5,62 25,65 22,66 17.5,62 18,60 16.5,57 13,55.5 11,59 7,58 5,61 10,64 15,68.5 25,71 31,70 41,67 38,64.5 44,66 46,68 54,68.5 60,69 68,68.5 67,72 73,72 76,69 80,73 87,75 104,77.5 113,74 127,72.5 140,72.5 160,70 178,69 190,66 179,62.5 170,60 163,59.5 162,56 157,51 156,57 163,61.5 155,59.5 142,59 135,54.5 141,52.5 140,48 135,43.5 130,42.5 127.5,39.5 129.5,36 126.5,34.5 125,38 121.5,39 118,39 122,37 119.5,35 122,31 120,27 116,23 110,21 108,21.5 106,18.5 109,13 107,10.5 105,9 102,12.5 100,13 99.5,9 103.5,1.5 100.5,5 98.5,9 97.5,16.5 94.5,16 91.5,22.5 87,21 80.5,15.5 80,10.5 77.5,8 74,15 72.5,21 70,21 66.5,25 57.5,25.5 56.5,27 50,30 48,30 51,25 54,24 56.5,26 59.5,22.5 55,17.5 45,13 43,13 42.5,16.5 39,21.5 35,28 34.5,31.5 36,36 30.5,36.5 27,37 26.5,40 31,41.3 35,42 41.5,41.5 37,45 39,47 35,46 33.5,45 31,46.5 28.5,43.5 28,41.5 23.5,40.5 24,38 22.5,36.5 19.5,41 14,45 12.5,44 16,41.5 18.5,40 16,38 15.5,40 12,42 9,44.5 3.5,43.5 0,40.5 -0.5,38 -2,36.5 -5.5,36
-168,66 -157,71 -140,70 -128,70 -115,68 -108,68 -95,68 -94,72 -85,70 -82,68 -87,64 -94,61 -94,58.5 -88,56.5 -82,55 -80,51.5 -79,54.5 -77,57 -78,62 -71,61.5 -65,59 -60,55 -56,52 -60,50 -66,50 -65,48 -61,46 -66,44 -70,43.5 -70,41.5 -74,40.5 -76,37 -76,35 -81,31.5 -80,27 -81,25 -83,29 -89,30 -94,29.5 -97.5,26 -97.5,21 -95,18.5 -91,18.5 -90.5,21 -87,21.5 -88.5,16 -83.5,15 -83.5,11 -79.5,9.5 -77,8.5 -78.5,7.5 -83,8.5 -86,11 -91,14 -96,16 -105,20 -109,26 -113,31 -114.5,30 -110,23 -112,26 -117,32.5 -121,35 -124,40 -124,47 -127,51 -132,56 -140,60 -148,60.5 -152,59 -158,56.5 -163,55 -158,58.5 -162,60 -165,62 -161,64.5
-77,8.5 -72,12 -62,10.5 -52,5 -50,0 -44,-2.5 -35,-5.5 -35,-9 -39,-14 -41,-22 -48,-26 -53,-33.5 -58,-34.5 -57,-38 -62,-39 -65,-42 -66,-46 -69,-51 -66,-55 -71,-54.5 -75,-50 -74,-42 -73.5,-37 -71,-30 -70,-19 -76,-14 -81,-6 -80,-2.5 -78.5,1.5 -77.5,5
114,-22 113.5,-26 115.5,-32 118,-35 124,-33.5 131,-31.5 135,-34.5 138,-33.5 140.5,-38 146,-39 150,-37.5 153,-31 153,-25.5 146,-19 145,-15 142.5,-10.8 141,-16 139.5,-17.5 135.5,-15 136.5,-12 131,-11.5 129,-15 125,-14 122,-18
-73,78 -60,82 -35,83.5 -20,81 -19,75 -24,70 -32,68 -40,65 -43.5,60 -49,62 -53,67 -54,71 -60,76
-80,73 -70,70.5 -62,66.5 -66,62.5 -73,64.5 -73,67 -85,70 -88,73
-90,76.5 -78,76.5 -64,82.5 -90,82 -95,80
-117,73 -105,73 -102,69.5 -115,69.5
-5.5,50 1,51 0,53.5 -2,56 -4,58.5 -6,56.5 -3,54 -4.5,52.5
-10,52 -6,52.5 -6,55 -9.5,54
-24,65.5 -14,66 -14.5,64.5 -22,63.8
130.5,31.5 135.5,33.5 140.5,35.5 142,39.5 141.5,43 145,43.5 142,45.5 140,42 139.5,38.5 133,35.5 130,33.5
44,-25 47,-25 50,-15.5 49,-12.3 44.5,-16.5 43.5,-22
95.5,5.5 103.5,-1 106,-5.8 102,-4 98,2
105.5,-6.5 114.5,-7.8 114,-8.6 106,-7.5
109,1.5 113,3.5 117,7 119,5 117.5,0.5 116,-4 110.5,-3
119.5,-5.5 121,-1 124.5,1.3 120,1 119,-3
131,-1 138,-1.7 144.5,-4 150.5,-10.5 145,-8 139,-8 134,-4
120.5,18.5 122,17 124,12.5 126.5,7.5 122,7 120.5,14
80,9.5 81.8,7 80.5,6
173,-34.5 178,-38 175,-41.5 174.5,-38
172.5,-40.5 174,-42 170.5,-46 167,-46
-85,22 -77,20 -74.5,20.2 -81,23.2
-74,18.5 -68.5,18.5 -70,20
145,-41 148,-41 147,-43.5
12,78 20,77 26,80 12,80
52,71 56,71 68,76.5 60,76
-178,-78 -150,-77 -130,-74 -100,-72.5 -75,-73 -65,-67 -57,-63 -62,-70 -62,-75 -40,-78 -25,-75 -10,-71 10,-70 35,-69 55,-66.5 80,-68 95,-66 115,-66.5 135,-66 150,-68.5 170,-72 165,-78
""".strip().splitlines()]
MAPPED = [real("Paper005", c, rough=0.55, wide=0.30, bump=0.4, coat=0.55) for c in ("b09a68", "a27a5e", "898f68", "a98348", "9c8d74")]  # what countries were painted with
OCEAN, DEEP = real("Paper005", "5b7876", rough=0.55, wide=0.30, bump=0.4, coat=0.55), real("Paper005", "3d5c60", rough=0.55, wide=0.30, bump=0.4, coat=0.55)


def _lands(rng) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """For each land its corners and triangles, on a ball with a radius of 1, and the line of its coast."""
    found = []
    for land in COASTS:
        p = np.array(land)
        pole = p[:, 1].max() < -60
        if pole:  # flat around it
            p = polar(90 + p[:, 1], np.radians(p[:, 0]), 0.0)[:, :2]
        coast = finer(np.vstack([p, p[:1]]), 1.6)[:-1]
        coast = coast + 0.55 * np.column_stack([fine.humps(np.column_stack([coast, np.full(len(coast), float(k))]), 3.2, 40 + k, 2) for k in (0, 1)])
        low, high = coast.min(axis=0), coast.max(axis=0)
        x, y = np.meshgrid(np.arange(low[0], high[0], 4.2), np.arange(low[1], high[1], 4.2))
        grid = np.column_stack([(x + 2.1 * (np.arange(len(x))[:, None] % 2)).ravel(), y.ravel()]) + rng.uniform(-0.3, 0.3, (x.size, 2))
        grid = grid[within(grid, coast)] if len(grid) else grid
        if len(grid):
            apart = np.min(np.hypot(grid[:, :1] - coast[:, 0], grid[:, 1:] - coast[:, 1]), axis=1)
            grid = grid[apart > 1.2]
        p = np.vstack([coast, grid])
        f = _filled(p, coast)
        east, north = (np.arctan2(p[:, 1], p[:, 0]), np.radians(np.hypot(*p.T) - 90)) if pole else np.radians(p).T
        v = polar(np.cos(north), east, np.sin(north))
        a, b, c = v[f].transpose(1, 0, 2)
        outward = (np.cross(b - a, c - a) * a).sum(axis=1) > 0
        found.append((v, np.where(outward[:, None], f, f[:, ::-1]), v[: len(coast)]))
    return found


def globe() -> Model:
    """An old map glued onto a ball, varnished and gone yellow, in a ring of brass with degrees on it."""
    rng, middle, r = np.random.default_rng(9), np.array([0, 0, 0.112]), 0.0605
    lands = _lands(rng)
    tilt = lambda mesh: moved(moved(mesh, yaw=0.9), tuple(middle), 0, math.radians(23.4))  # noqa: E731
    v, f = fine.globe(26)

    def paper(points, faces, high, colour):
        """Something on the ball, so many metres above it, with the photograph laid around it like the strips of a map."""
        way = np.asarray(points) / np.linalg.norm(points, axis=1, keepdims=True)
        a, b = np.arctan2(way[:, 1], way[:, 0]), np.arcsin(np.clip(way[:, 2], -1, 1))
        corners = a[faces]
        over = (np.ptp(corners, axis=1) > math.pi)[:, None] & (corners < 0)
        extra = np.flatnonzero(np.isin(np.arange(len(way)), faces[over]))
        number = np.arange(len(way))
        number[extra] = len(way) + np.arange(len(extra))
        faces = np.where(over, number[faces], faces)
        way, a, b = np.vstack([way, way[extra]]), np.concatenate([a, a[extra] + math.tau]), np.concatenate([b, b[extra]])
        uv = np.column_stack([a, b]) * r / wide_of(colour)
        return tilt(Skin(way * (r + high), faces, uv, way))

    model = [Part(paper(v, f, 0.0, OCEAN), OCEAN._replace(lay="own"))]
    under, coasts = [], []
    for points, faces, coast in lands:
        under.append(paper(points, faces, 0.00009, PAPER))
        coasts.append(coast)

    def lines(paths, wide, high, closed=False):
        """Lines drawn on the ball."""
        found = []
        for path in paths:
            p = np.vstack([path, path[:1]]) if closed else np.asarray(path)
            along = np.gradient(p, axis=0)
            side = np.cross(p, along)
            side *= wide / 2 / r / np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
            strip = np.stack([p + side, p - side])
            strip /= np.linalg.norm(strip, axis=2, keepdims=True)
            v_, f_ = fine.net(strip)
            found.append((v_ * (r + high), f_))
        return tilt(join(*found))

    ink = paint("4a3b28", rough=0.6)
    model.append(Part(lines(coasts, 0.0022, 0.00005, True), DEEP._replace(stuff="", lay="")))
    model.append(Part(join(*under), real("Paper005", "6b5532", rough=0.6)._replace(lay="own")))
    # Countries: each takes the land that is closest to its middle
    bend = lambda p: 0.055 * np.column_stack([fine.humps(p, 0.30, seed, 2) for seed in (61, 62, 63)])  # borders are never straight  # noqa: E731
    corners = np.concatenate([v_[f_] for v_, f_, _ in lands])
    corners = corners + bend(corners.reshape(-1, 3)).reshape(corners.shape)
    seeds = corners.mean(axis=1)
    seeds /= np.linalg.norm(seeds, axis=1, keepdims=True)
    chosen = [seeds[0]]
    order = rng.permutation(len(seeds))
    for k in order:
        if ((np.array(chosen) - seeds[k]) ** 2).sum(axis=1).min() > (0.17 + 0.16 * rng.uniform()) ** 2:
            chosen.append(seeds[k])
    chosen = np.array(chosen)
    centres = corners.mean(axis=1)
    centres /= np.linalg.norm(centres, axis=1, keepdims=True)
    by_colour: dict[int, list] = {}
    tones: list[int] = []
    for k, seed in enumerate(chosen):
        near = np.argsort(np.linalg.norm(chosen - seed, axis=1))
        mine = corners[np.linalg.norm(centres - seed, axis=1) < 0.55]
        for j in near[1:16]:
            if not len(mine):
                break
            way = chosen[j] - seed
            mine = _clip(mine, np.zeros(len(mine), dtype=int), way / np.linalg.norm(way), -0.0011)[0]
        beside = {tones[j] for j in near[1:7] if j < len(tones)}
        tone = next((c for c in rng.permutation(5) if c not in beside), int(rng.integers(5)))
        tones.append(int(tone))
        if len(mine):
            by_colour.setdefault(int(tone), []).append(mine)
    for tone, some in by_colour.items():
        c = straight = np.concatenate(some).reshape(-1, 3)
        for _ in range(4):
            c = straight - bend(c)
        model.append(Part(paper(c, np.arange(len(c)).reshape(-1, 3), 0.00013, MAPPED[tone]), MAPPED[tone]._replace(lay="own")))
    model.append(Part(lines(coasts, 0.00030, 0.00017, True), ink))
    # Meridians, circles of latitude, and the equator in black and white
    up, around = np.radians(np.linspace(-80, 80, 49)), np.linspace(0, math.tau, 97)
    grid = [polar(np.cos(up), a, np.sin(up)) for a in np.radians(np.arange(0, 360, 15))]
    grid += [polar(np.cos(b), around, np.sin(b)) for b in np.radians((-66.5, -45, -30, -23.4, -15, 15, 23.4, 30, 45, 66.5))]
    model.append(Part(lines(grid, 0.00017, 0.00020), ink))
    parts = [polar(1.0, np.radians(np.linspace(d, d + 5, 4)), 0.0) for d in range(0, 360, 5)]
    model.append(Part(lines(parts[::2], 0.0007, 0.00022), ink))
    model.append(Part(lines(parts[1::2], 0.0007, 0.00022), MAPPED[0]._replace(stuff="", lay="")))
    # A title in the southern sea, in a frame
    a = np.linspace(0, math.tau, 49)
    centre = np.radians((-128.0, -34.0))

    def spot(x, y):
        lon, lat = centre[0] + np.asarray(x) / math.cos(centre[1]), centre[1] + np.asarray(y)
        return polar(np.cos(lat), lon, np.sin(lat))

    disc = np.vstack([spot([0.0], [0.0]), spot(0.24 * np.cos(a[:-1]), 0.15 * np.sin(a[:-1]))])
    k = np.arange(48)
    model.append(Part(paper(disc, np.column_stack([np.zeros(48, dtype=int), 1 + k, 1 + (k + 1) % 48]), 0.00021, MAPPED[0]), MAPPED[0]._replace(lay="own")))
    frame = [spot(f_ * 0.24 * np.cos(a), f_ * 0.15 * np.sin(a)) for f_ in (1.0, 0.90)]
    words = [spot(np.linspace(-w, w, 9), np.full(9, y)) for w, y in ((0.11, 0.060), (0.13, -0.012), (0.09, -0.045), (0.06, -0.078))]
    model.append(Part(join(lines(frame, 0.00030, 0.00025), lines(words, 0.0004, 0.00025), lines([spot(np.linspace(-0.15, 0.15, 9), np.full(9, 0.028))], 0.0016, 0.00025)), ink))
    # The ring around it, with degrees, and the axis that it turns on
    brass = BRASS._replace(rough=0.24)
    band = finer(bent([(0.0655, -0.0013), (0.0715, -0.0013), (0.0715, 0.0013), (0.0655, 0.0013), (0.0655, -0.0013)], 0.0004, 3), 0.004)
    upright = lambda mesh: moved(mesh, tuple(middle), 0, 0, math.pi / 2)  # noqa: E731
    hoop = spun(band, brass, 160)
    model.append(Part(upright(hoop.mesh), hoop.colour))
    ticks = []
    for d in np.arange(0, 360, 2.5):
        long = 0.0030 if d % 30 == 0 else 0.0021 if d % 10 == 0 else 0.0012
        for side in (1, -1):
            ticks.append(moved(block((long / 2, 0.00013 if d % 10 else 0.0002, 0.00003), (0.0712 - long / 2, 0, side * 0.00131)), yaw=math.radians(d)))
    lines_ = [ring(0.0680, 0.00012, (0, 0, side * 0.00126), 120, 5) for side in (1, -1)]
    model.append(Part(upright(join(*ticks, *lines_)), DARK))
    pole = np.array([math.sin(math.radians(23.4)), 0, math.cos(math.radians(23.4))])
    pin = fine.lathe(finer(bent([(0.0, 0.0), (0.0062, 0.0), (0.0062, 0.0008), (0.0030, 0.0014), (0.0026, 0.0040), (0.0017, 0.0044), (0.0017, 0.0118), (0.0030, 0.0120), (0.0033, 0.0128), (0.0027, 0.0146), (0.0, 0.0152)], 0.0003, 3), 0.001), 24)
    model.append(Part(join(*(many(pin, [middle + s * pole * (r + 0.0002)], [s * pole]) for s in (1, -1))), brass))
    # The knob on top, milled for the fingers, and the foot: brass on turned wood
    knob = finer(bent([(0.0, 0.1815), (0.0060, 0.1815), (0.0062, 0.1838), (0.0045, 0.1856), (0.0048, 0.1872), (0.0084, 0.1886), (0.0085, 0.2095), (0.0074, 0.2112), (0.0052, 0.2120), (0.0046, 0.2140), (0.0030, 0.2162), (0.0, 0.2168)], 0.0006, 3), 0.0012)
    model.append(spun(knob, brass, 120, lambda a, r_, z: -0.00045 * np.abs(np.sin(20 * a)) * ((z > 0.1896) & (z < 0.2085))))
    column = finer(bent([(0.0, 0.0190), (0.0150, 0.0190), (0.0152, 0.0210), (0.0125, 0.0222), (0.0085, 0.0240), (0.0066, 0.0285), (0.0060, 0.0315), (0.0082, 0.0330), (0.0084, 0.0345), (0.0062, 0.0358), (0.0066, 0.0385), (0.0092, 0.0405), (0.0094, 0.0440), (0.0070, 0.0452), (0.0, 0.0452)], 0.0006, 3), 0.0015)
    model.append(spun(column, brass, 72))
    base = finer(bent([(0.0, 0.0016), (0.0450, 0.0016), (0.0462, 0.0), (0.0490, 0.0), (0.0502, 0.0016), (0.0500, 0.0056), (0.0482, 0.0076), (0.0452, 0.0080), (0.0440, 0.0092), (0.0420, 0.0116), (0.0340, 0.0134), (0.0250, 0.0142), (0.0236, 0.0158), (0.0205, 0.0180), (0.0170, 0.0192), (0.0, 0.0192)], 0.0009, 4), 0.0015)
    wood = real("rosewood_veneer1", "4e2a18", rough=0.30, wide=0.5, coat=0.6)
    model.append(Part(fine.lathe(base, 96), wood))
    return model


LACQUER = real("rosewood_veneer1", "4a2018", rough=0.20, wide=0.55, coat=1.0, bump=0.5)
EBONY = real("flamed_black_veneer", "241812", rough=0.22, wide=0.35, coat=1.0, bump=0.5)
MAPLE = real("white_maple_veneer", "d8b682", rough=0.24, wide=0.30, coat=1.0, bump=0.5)
SMOKED = real("teak_veneer", "9a6234", rough=0.24, wide=0.30, coat=1.0, bump=0.5)
PEARL = paint("d9dcd2", rough=0.16, metal=0.25, coat=1.0)


def music_box() -> Model:
    """Lacquered rosewood with a star and lines of lighter wood let into it, hinges, a lock and a crank of brass."""
    brass = BRASS._replace(rough=0.24)
    model: Model = []

    def lofted(x, y, corner, levels, steps=5):
        return swept([np.column_stack([_round_rectangle(x - i, y - i, max(corner - i, 0.0004), steps), np.full(4 * (steps + 1), z)]) for i, z in levels])

    # The case on its plinth, and the lid with a dark line of air under it
    model.append(Part(lofted(0.0594, 0.0320, 0.0022, [(0.0006, 0.0100), (0, 0.0106), (0, 0.0598), (0.0005, 0.0604)]), LACQUER))
    model.append(Part(lofted(0.0585, 0.0311, 0.0020, [(0, 0.0590), (0, 0.0630)]), DARK))
    model.append(Part(lofted(0.0618, 0.0336, 0.0034, [(0.0012, 0.0062), (0.0002, 0.0068), (0, 0.0076), (0, 0.0096), (0.0004, 0.0104), (0.0014, 0.0110), (0.0019, 0.0120), (0.0024, 0.0124)]), EBONY))
    model.append(Part(lofted(0.0620, 0.0336, 0.0040, [(0.0020, 0.0616), (0.0006, 0.0618), (0, 0.0625), (0, 0.0672), (0.0003, 0.0681), (0.0011, 0.0688), (0.0014, 0.0699), (0.0022, 0.0716), (0.0036, 0.0732), (0.0054, 0.0742), (0.0066, 0.0744), (0.0066, 0.0762), (0.0070, 0.0768), (0.0078, 0.0770)], 6), LACQUER))
    top = 0.0770

    def strip(points, wide, z, high=0.00010):
        """A line of veneer, let in flush."""
        p = np.asarray(points, dtype=float)
        half = np.gradient(p, axis=0)
        half = np.column_stack([-half[:, 1], half[:, 0]]) / np.linalg.norm(half, axis=1, keepdims=True) * wide / 2
        q = np.stack([p + half, p - half])
        return fine.net(np.concatenate([q, np.full((2, len(p), 1), z + high)], axis=2)[::-1])

    def framed(x, y, wide, z, notch=0.0):
        """The four sides of a rectangle, with hollow corners."""
        found = []
        for k, (a, b) in enumerate((((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, -y)), ((-x, -y), (x, -y)))):
            a, b = np.array(a), np.array(b)
            way = (b - a) / np.linalg.norm(b - a)
            found.append(strip([a + way * (notch - wide / 2 if not notch else notch), b - way * (notch - wide / 2 if not notch else notch)], wide, z))
        if notch:
            for sx, sy, start in ((1, 1, math.pi), (-1, 1, 1.5 * math.pi), (-1, -1, 0), (1, -1, 0.5 * math.pi)):
                t = np.linspace(start, start + math.pi / 2, 12)
                found.append(strip(np.column_stack([sx * x + notch * np.cos(t), sy * y + notch * np.sin(t)]), wide, z))
        return join(*found)

    model.append(Part(join(framed(0.0500, 0.0216, 0.0008, top, 0.0050), framed(0.0482, 0.0198, 0.0003, top, 0.0050)), MAPLE))
    model.append(Part(framed(0.0491, 0.0207, 0.0006, top, 0.0050), EBONY))
    # The oval in its middle: a darker ground, a star of light and shaded points, a wreath of leaves
    a = np.linspace(0, math.tau, 73)
    oval = lambda x, y, z: (np.vstack([[(0, 0, z)], np.column_stack([x * np.cos(a[:-1]), y * np.sin(a[:-1]), np.full(72, z)])]), np.column_stack([np.zeros(72, dtype=int), 1 + np.arange(72), 1 + (np.arange(72) + 1) % 72]))  # noqa: E731
    model.append(Part(oval(0.0235, 0.0150, top + 0.00006), EBONY))
    model.append(Part(strip(np.column_stack([0.0240 * np.cos(a), 0.0155 * np.sin(a)]), 0.0010, top, 0.00012), MAPLE))
    light, shade = [], []
    for long, short, first, z in ((0.0098, 0.0036, math.pi / 4, 0.00012), (0.0142, 0.0036, 0.0, 0.00016)):
        for t in first + np.arange(4) * math.pi / 2:
            tip = np.array([math.cos(t), math.sin(t)]) * long * (1.0 if abs(math.sin(t)) < 0.5 or first else 0.68)
            for s, some in ((1, light), (-1, shade)):
                side = np.array([math.cos(t + s * math.pi / 4), math.sin(t + s * math.pi / 4)]) * short
                corners = np.array([(0, 0), tip, side] if s > 0 else [(0, 0), side, tip])
                some.append((np.column_stack([corners, np.full(3, top + z)]), np.array([[0, 1, 2]])))
    leaves = []
    for t in np.arange(20) * math.tau / 20:
        at = np.array([0.0202 * math.cos(t), 0.0118 * math.sin(t)])
        way = math.atan2(0.0118 * math.cos(t), -0.0202 * math.sin(t)) + 0.35
        b = np.linspace(0, math.tau, 13)[:-1]
        leaf = np.column_stack([0.0024 * np.cos(b), 0.0009 * np.sin(b) * (1 - 0.5 * np.cos(b))])
        c, s = math.cos(way), math.sin(way)
        leaf = leaf @ np.array([[c, s], [-s, c]]) + at
        leaves.append((np.column_stack([np.vstack([[at], leaf]), np.full(13, top + 0.00012)]), np.column_stack([np.zeros(12, dtype=int), 1 + np.arange(12), 1 + (np.arange(12) + 1) % 12])))
    model += [Part(join(*light), MAPLE), Part(join(*shade, *leaves[::2]), SMOKED), Part(join(*leaves[1::2]), MAPLE)]
    pearls = [cylinder(0.0011, 0.00005, (*q, top + 0.0001), 14) for q in ((0, 0), (0.0335, 0), (-0.0335, 0))]
    model.append(Part(join(*pearls), PEARL))
    fans = []
    for s in (1, -1):  # a fan on both sides of the oval
        for k, t in enumerate(np.linspace(-1.05, 1.05, 7)):
            p, q = np.array([s * 0.0335, 0.0]), 0.0085
            one = [p + s * np.array([math.cos(t + d) * r_, math.sin(t + d) * r_]) for d, r_ in ((-0.02, 0.0016), (-0.15, q * 0.92), (0.0, q), (0.15, q * 0.92), (0.02, 0.0016))]
            fans.append((k % 2, (np.column_stack([one, np.full(5, top + 0.0001)]), np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4]]))))
    for kind, wood in enumerate((MAPLE, SMOKED)):
        model.append(Part(join(*(m for k, m in fans if k == kind)), wood))
    # Lines on the sides
    for y, turn in ((0.0320, 0.0), (0.0320, math.pi)):
        flat = framed(0.0530, 0.0190, 0.0007, 0.0, 0.0040), framed(0.0516, 0.0176, 0.0003, 0.0, 0.0040)
        model.append(Part(moved(moved(join(*flat), (0, 0, y)), (0, 0, 0.0355), turn, 0, math.pi / 2), MAPLE))
    for turn in (0.0, math.pi):
        flat = join(framed(0.0190, 0.0255, 0.0007, 0.0594, 0.0040), framed(0.0176, 0.0241, 0.0003, 0.0594, 0.0040))
        model.append(Part(moved(flat, (0, 0, 0.0355), turn, math.pi / 2), MAPLE))
    # Brass: four feet, two hinges with their screws, a lock with a keyhole
    foot = fine.lathe(finer(bent([(0, 0), (0.0030, 0), (0.0052, 0.0012), (0.0060, 0.0030), (0.0050, 0.0046), (0.0036, 0.0052), (0.0042, 0.0062), (0, 0.0064)], 0.0010, 3), 0.0008), 24)
    model.append(Part(many(foot, [(x, y, 0) for x in (-0.051, 0.051) for y in (-0.0245, 0.0245)]), brass))
    for x in (-0.036, 0.036):
        leaf = [rounded_block((0.0065, 0.00035, 0.0036), 0.0004, (x, 0.0321, z)) for z in (0.0565, 0.0655)]
        leaf[1] = moved(leaf[1], (0, 0.0014, 0))
        pin = [moved(cylinder(0.0013, 0.00125, sides=14), (x + (k - 2) * 0.0026, 0.0333, 0.0610), 0, math.pi / 2) for k in range(5)]
        heads = [moved(screw(0.0010, 0.0004, 12), (x + d, y, z), 0, 0, -math.pi / 2) for d in (-0.0042, 0.0042) for y, z in ((0.0324, 0.0556), (0.0338, 0.0664))]
        model += [Part(join(*leaf, *pin, *heads), brass)]
    shield = np.array([(0.0, -0.0085), (0.0035, -0.0065), (0.0062, -0.0030), (0.0066, 0.0010), (0.0052, 0.0034), (0.0060, 0.0056), (0.0040, 0.0068), (0.0, 0.0078)])
    shield = np.vstack([shield, (shield * (-1, 1))[-2:0:-1]])
    shield = curve([(*q, 0) for q in np.vstack([shield, shield[:1]])], 60)[:-1, :2]
    rows = [np.column_stack([shield[:, 0] * f_, np.full(len(shield), y), shield[:, 1] * f_]) for y, f_ in ((0.0, 1.0), (0.0005, 1.0), (0.0008, 0.95))]
    model.append(Part(moved(_board(rows[::-1]), (0, -0.0320, 0.0500), math.pi), brass))
    hole = join(moved(cylinder(0.0013, 0.0003, sides=16), (0, -0.03285, 0.0512), 0, 0, math.pi / 2), block((0.00055, 0.0003, 0.0018), (0, -0.03285, 0.0488)))
    model.append(Part(hole, DARK))
    model.append(Part(many(ball((0.0006, 0.0006, 0.0003), sides=8), [(x, -0.0328, 0.0500 + z) for x, z in ((0, -0.0070), (0, 0.0064), (0.0048, 0.0005), (-0.0048, 0.0005))], (0, -1.0, 0)), brass))
    hasp = [rounded_block((0.0030, 0.0004, 0.0032), 0.0010, (0, -0.0340, 0.0650)), moved(cylinder(0.0014, 0.0012, sides=14), (0, -0.0340, 0.0606), 0, 0, math.pi / 2)]
    model.append(Part(join(*hasp), brass))
    # The crank
    rose = finer(bent([(0, 0), (0.0068, 0), (0.0068, 0.0007), (0.0056, 0.0011), (0.0048, 0.0022), (0.0030, 0.0028), (0.0030, 0.0036), (0, 0.0036)], 0.0004, 3), 0.0006)
    model.append(Part(many(fine.lathe(rose, 36), [(0.0592, 0, 0.0360)], [(1.0, 0, 0)]), brass))
    arm = curve([(0.0600, 0, 0.0360), (0.0690, 0, 0.0360), (0.0726, 0, 0.0368), (0.0736, 0, 0.0400), (0.0728, 0, 0.0470), (0.0728, 0, 0.0520), (0.0730, 0, 0.0556)], 40)
    t = np.linspace(0, 1, 40)
    b = np.arange(14) * math.tau / 14
    along = np.gradient(arm, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    thin, broad = np.interp(t, [0, 0.45, 0.55, 1], [0.0019, 0.0019, 0.0011, 0.0011]), np.interp(t, [0, 0.45, 0.60, 0.9, 1], [0.0019, 0.0019, 0.0024, 0.0030, 0.0024])
    rings = [p + th * np.cos(b)[:, None] * np.cross((0, 1.0, 0), w) + br * np.sin(b)[:, None] * (0, 1.0, 0) for p, w, th, br in zip(arm, along, thin, broad)]
    model.append(Part(swept(np.array(rings)[:, ::-1]), brass))
    handle = finer(bent([(0, 0), (0.0022, 0), (0.0024, 0.0008), (0.0019, 0.0018), (0.0030, 0.0036), (0.0047, 0.0066), (0.0046, 0.0090), (0.0030, 0.0108), (0, 0.0113)], 0.0014, 4), 0.0006)
    model.append(Part(many(fine.lathe(handle, 28), [(0.0738, 0, 0.0538)], [(1.0, 0, 0)]), EBONY))
    model.append(Part(many(ball((0.0016, 0.0016, 0.0008), sides=12), [(0.0716, 0, 0.0538)], [(-1.0, 0, 0)]), brass))
    return model
