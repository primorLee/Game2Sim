"""How the works of the dark museum are made: bodies that are carved or cast, with joints, nails, creases and
breaks, and pictures on their stretchers, some of them torn. All of it is only seen, never felt.

A body is a field (see haul.places.museum_goods): how far places are from its surface, below zero inside. What is on
the pictures is painted in haul.places.museum_paintings.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from functools import cache

import numpy as np
from scipy.interpolate import PchipInterpolator

from haul.fine import humps, net
from haul.forms import blades, curve, sheet
from haul.joinery import edging, even
from haul.paint import Paint, paint
from haul.places.museum_goods import Field, broken, chain, egg, limb, melted, soft
from haul.places.museum_paintings import PIGMENTS, cuts, loose, painted
from haul.shapes import Mesh, Model, Part, Skin, block, join, merged, moved, parted, scaled, split, tube
from haul.stuff import real, scan

CASTS = [real("white_plaster_02", c, wide=1.1, rough=0.82) for c in ("cdc6b7", "bbb3a3", "a39b8b", "847b6d")]  # clean, handled, dusty and grimy plaster
FRESH = real("white_plaster_02", "d9d4c8", wide=0.7, rough=0.92)  # where it broke
MARBLES = [real("Marble012", c, wide=1.1, rough=r) for c, r in (("bdb7ab", 0.34), ("aca598", 0.42), ("938b7d", 0.55), ("766e61", 0.7))]
MARBLE_FRESH = real("Marble012", "d3cfc6", wide=0.6, rough=0.8, bump=2.0)
IRON = real("rust_coarse_01", "6b412a")
CRACK = paint("6a6052", rough=1.0)


def swell(x, a: float, b: float) -> np.ndarray:
    """From 0 at a to 1 at b, softly."""
    t = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- fields


def either(*fields: Field) -> Field:
    """All of them, side by side."""
    return lambda points: np.min([field(points) for field in fields], axis=0)


def digit(line, pads, sizes, tip: float, creases=(), wrinkles=(), nail=None, seed: int = 0) -> Field:
    """A finger, a toe or a whole limb: its joints from the root to the end, which way its soft side looks between them,
    and its size as rows of (share of its length, half its width, how thick it is towards the soft side, and towards the
    back). `creases` across the soft side and `wrinkles` across the back are (share, depth, breadth), a `nail` on the
    back is (from, to, half its width)."""
    line, sizes = np.asarray(line, dtype=float), np.asarray(sizes, dtype=float)
    steps = np.diff(line, axis=0)
    long = np.linalg.norm(steps, axis=1)
    ways, begins, whole = steps / long[:, None], np.concatenate([[0], np.cumsum(long)]), long.sum()
    pad = np.broadcast_to(np.asarray(pads, dtype=float), steps.shape)
    pad = pad - (pad * ways).sum(axis=1)[:, None] * ways
    pad /= np.linalg.norm(pad, axis=1)[:, None]
    frames, size = np.stack([pad, np.cross(ways, pad), ways], axis=2), PchipInterpolator(sizes[:, 0] * whole, sizes[:, 1:])
    fat = sizes[:, 1].mean()

    def marks(along, up, side, across, points) -> np.ndarray:
        wavy = along + 0.09 * fat * humps(points, 1.1 * fat, seed, 3) + 0.10 * fat * side**2
        broken_up = 0.75 + 0.45 * humps(points, 0.55 * fat, seed + 3, 2)
        low, high, deep = swell(up, -0.25, 0.45), swell(-up, 0.05, 0.75) * broken_up, np.zeros(len(points))
        for some, mask in ((creases, low), (wrinkles, high)):
            for share, depth, broad in some:
                deep += depth * np.exp(-(((wavy - share * whole) / broad) ** 2)) * mask
        if nail:
            first, last, half = nail
            middle, reach, thin = whole * (first + last) / 2, whole * (last - first) / 2, 0.11 * half
            edge = ((np.abs(across / half) ** 3.2 + np.abs((along - middle) / reach) ** 3.2) ** (1 / 3.2) - 1) * half
            sides = (up < 0) * (1 - swell(along, middle + 0.35 * reach, middle + 0.75 * reach))
            deep += sides * (0.095 * half * np.exp(-((edge / thin) ** 2)) - 0.045 * half * np.exp(-(((edge - 2.4 * thin) / (1.6 * thin)) ** 2)))
            deep -= (up < 0) * swell(-edge, 0, thin) * 0.055 * half * swell(along, middle, middle + reach)
        return deep

    def far(points):
        off = points[:, None] - line[:-1]
        on = np.clip((off * ways).sum(axis=2), 0, long)
        rest = off - on[..., None] * ways
        which = (rest**2).sum(axis=2).argmin(axis=1)
        row = np.arange(len(points))
        q, along = np.einsum("nk,nkj->nj", rest[row, which], frames[which]), begins[which] + on[row, which]
        half = size(along)
        beyond = np.where(which == len(long) - 1, np.maximum(q[:, 2], 0), 0)
        thick = np.where(q[:, 0] > 0, half[:, 1], half[:, 2])
        r = np.column_stack([thick, half[:, 0], np.where(beyond > 0, tip, half[:, 2])])
        one, two = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / r**2, axis=1)
        d = np.where(two < 1e-9, -r.min(axis=1), one * (one - 1) / np.maximum(two, 1e-9))
        close = np.abs(d) < 0.5 * fat
        if (creases or wrinkles or nail) and close.any():
            d[close] += marks((along + beyond)[close], (q[:, 0] / thick)[close], (q[:, 1] / half[:, 0])[close], q[close, 1], points[close])
        return d

    return far


def scored(field: Field, lines, axis: int = 2, above: float = -9.0, close: float = 0.05, wavy: float = 0.004) -> Field:
    """Lines on whatever of a body is above some place along an axis, each as its points in the two other directions, its
    depth and its breadth: creases, or tendons and seams, which stand out and have a depth below 0."""
    others, paths = [k for k in range(3) if k != axis], []
    for points, deep, broad in lines:
        p = curve(points, 5 * len(points))
        paths.append((p[:-1], np.diff(p, axis=0), np.sin(np.pi * np.linspace(0.06, 0.94, len(p) - 1)) ** 0.5, deep, broad, p.min(axis=0) - 2.5 * broad, p.max(axis=0) + 2.5 * broad))

    def far(points):
        d = field(points)
        some = np.flatnonzero((np.abs(d) < close) & (points[:, axis] > above))
        if len(some):
            q = points[some][:, others] + wavy * humps(points[some], 0.10, 5, 2)[:, None]
            for a, way, fade, deep, broad, low, high in paths:
                here = np.flatnonzero((q[:, 0] > low[0]) & (q[:, 0] < high[0]) & (q[:, 1] > low[1]) & (q[:, 1] < high[1]))
                x, z = q[here, :1] - a[:, 0], q[here, 1:] - a[:, 1]
                t = np.clip((x * way[:, 0] + z * way[:, 1]) / (way**2).sum(axis=1), 0, 1)
                gap = (x - t * way[:, 0]) ** 2 + (z - t * way[:, 1]) ** 2
                k = gap.argmin(axis=1)
                d[some[here]] += deep * np.exp(-gap[np.arange(len(here)), k] / broad**2) * fade[k]
        return d

    return far


def snapped(field: Field, at, normal, rough: float, seed: int, skin: float = 0.03, deep: float = 0.025) -> Field:
    """Broken off at a plane. Its core, which is coarser than the skin, has crumbled a little further in."""
    at, normal = np.asarray(at, dtype=float), np.asarray(normal, dtype=float) / np.linalg.norm(normal)

    def far(points):
        d, out = field(points), (points - at) @ normal
        near = np.abs(out) < 4 * rough + deep
        if near.any():
            p = points[near]
            wild = rough * (0.7 * humps(p, 4 * rough, seed, 4))
            inner = np.maximum(d[near] + skin * (1 + 0.5 * humps(p, 2.5 * skin, seed + 7, 2)), -(out[near] + wild * 1.6 + deep))
            d[near] = np.maximum(np.maximum(d[near], out[near] + wild), -inner)
        far_out = out >= 4 * rough + deep
        d[far_out] = np.maximum(d[far_out], out[far_out])
        return d

    return far


def chipped(field: Field, places, seed: int = 0) -> Field:
    """With pieces knocked off, each given as a place and how big it is."""

    def far(points):
        d = field(points)
        for k, (at, size) in enumerate(places):
            gap = np.linalg.norm(points - np.asarray(at, dtype=float), axis=1)
            some = np.flatnonzero(gap < 2 * size)
            if len(some):
                d[some] = np.maximum(d[some], size * (1 + 0.45 * humps(points[some], 1.1 * size, seed + k, 3)) - gap[some])
        return d

    return far


# ---------------------------------------------------------------- from a field to what is seen


def _near(field: Field, step: float) -> Field:
    """The same field, worked out in full only close to its surface."""
    cell = 3 * step

    def far(points):
        where = np.floor(points / cell).astype(int)
        low = where.min(axis=0)
        size = where.max(axis=0) - low + 1
        value = field((np.indices(size).reshape(3, -1).T + low + 0.5) * cell)[np.ravel_multi_index((where - low).T, size)]
        close = np.abs(value) < 1.5 * cell
        value[close] = field(points[close])
        return value

    return far


def settled(field: Field, v: np.ndarray, eps: float, times: int = 2) -> tuple[np.ndarray, np.ndarray]:
    """Places brought onto the surface of a field, and which way it faces there."""
    for turn in range(times + 1):
        here = field(v)
        slope = np.stack([field(v + eps * axis) - here for axis in np.eye(3)], axis=1) / eps
        size = np.maximum(np.linalg.norm(slope, axis=1, keepdims=True), 1e-9)
        if turn < times:
            v = v - slope / size * np.clip(here[:, None] / np.maximum(size, 0.4), -4 * eps, 4 * eps)
    return v, slope / size


def _finer(field: Field, v, n, f, some, eps: float):
    """Some faces divided in four, their new corners laid onto the surface. Those on the rim stay where they are, so that no gap opens."""
    chosen = f[some]
    pairs = np.sort(np.concatenate([chosen[:, [0, 1]], chosen[:, [1, 2]], chosen[:, [2, 0]]]), axis=1)
    key, where, shared = np.unique(pairs[:, 0] * len(v) + pairs[:, 1], return_inverse=True, return_counts=True)
    pairs = np.column_stack([key // len(v), key % len(v)])
    more, ways = v[pairs].mean(axis=1), n[pairs].sum(axis=1)
    ways /= np.maximum(np.linalg.norm(ways, axis=1, keepdims=True), 1e-9)
    inner = shared > 1
    if inner.any():
        more[inner], ways[inner] = settled(field, more[inner], eps, 1)
    a, b, c = where.reshape(3, -1) + len(v)
    faces = [f[~some], np.column_stack([chosen[:, 0], a, c]), np.column_stack([a, chosen[:, 1], b]), np.column_stack([c, b, chosen[:, 2]]), np.column_stack([a, b, c])]
    return np.concatenate([v, more]), np.concatenate([n, ways]), np.concatenate(faces)


def laid(v: np.ndarray, f: np.ndarray, n: np.ndarray, wide: float) -> Skin:
    """With a photograph on it from all six sides."""
    way = n[f].sum(axis=1)
    side = np.abs(way).argmax(axis=1)
    side = 2 * side + (np.take_along_axis(way, side[:, None], axis=1)[:, 0] > 0)
    key, mine = np.unique(f.ravel() * 6 + np.repeat(side, 3), return_inverse=True)
    who, side = key // 6, key % 6
    right, up = np.array([1, 1, 0, 0, 0, 0])[side], np.array([2, 2, 2, 2, 1, 1])[side]
    row, sign = np.arange(len(who)), np.array([-1, 1, 1, -1, -1, 1])[side]
    return Skin(v[who], mine.reshape(-1, 3), np.column_stack([v[who][row, right] * sign, v[who][row, up]]) / wide, n[who])


def carved(field: Field, low, high, step: float, rounds: int = 1, bend: float = 0.32, wide: float = 1.1) -> Skin:
    """The surface of a field, with smaller triangles where it bends more."""
    v, f = melted(_near(field, step), low, high, step)
    v, n = settled(field, v, 0.25 * step, 1)
    for k in range(rounds):
        turn = np.min([(n[f[:, i]] * n[f[:, i - 1]]).sum(axis=1) for i in range(3)], axis=0)
        v, n, f = _finer(field, v, n, f, turn < math.cos(bend), 0.25 * step / 2 ** (k + 1))
    return laid(v, f, n, wide)


def grime(field: Field, seed: int, wide: float = 0.35, deep: float = 0.04, dust: float = 0.16) -> Callable:
    """How dirty a body is: in its hollows, where dust can lie, and in patches."""

    def much(v, n) -> np.ndarray:
        hollow = 1 - np.clip(field(v + deep * n) / deep, -0.5, 1)
        return 0.75 * hollow + 0.20 * humps(v, wide, seed) + dust * swell(n[:, 2], 0.2, 0.95)

    return much


def aged(skin: Skin | None, much: Callable, paints: Sequence[Paint], levels) -> Model:
    """In several paints, the next one wherever it is dirtier than the next level."""
    model = []
    for colour, level in zip(paints, levels):
        under, skin = parted(skin, much(skin[0], skin.normals) - level)
        if under is not None:
            model.append(Part(under, colour))
        if skin is None:
            return model
    return [*model, Part(skin, paints[-1])]


def crack(field: Field, line, seed: int, radius: float = 0.0016, wild: float = 0.012) -> Mesh:
    """A crooked line on a body, thinner towards its end."""
    rng = np.random.default_rng(seed)
    p = curve(line, 16 * len(line))
    p = p + 0.6 * wild * np.cumsum(rng.normal(0, 1, p.shape), axis=0) / 3 * np.sin(np.linspace(0, 3.1, len(p)))[:, None] + rng.normal(0, 0.12 * wild, p.shape)
    p, n = settled(field, p, 0.003, 3)
    return tube(p - 0.4 * radius * n, radius * np.linspace(1.0, 0.25, len(p)), 5)


def halved(model: Model, high: float) -> tuple[Model, Model]:
    """What of it is below a height, and what is above. Photographs stay where they are."""
    sides: tuple[Model, Model] = [], []
    for mesh, colour in model:
        for side, half in zip(sides, split(mesh, high)):
            if half is not None:
                side.append(Part(half, colour))
    return sides


# ---------------------------------------------------------------- a hand, a foot, an ear

FINGER = np.array([(0.0, 0.086, 0.085, 0.085), (0.25, 0.079, 0.080, 0.070), (0.40, 0.073, 0.077, 0.065), (0.52, 0.079, 0.067, 0.072), (0.67, 0.069, 0.071, 0.058), (0.81, 0.067, 0.057, 0.058), (0.92, 0.062, 0.064, 0.046), (1.0, 0.052, 0.050, 0.040)])
THUMB = np.array([(0.0, 0.105, 0.110, 0.095), (0.28, 0.098, 0.112, 0.086), (0.45, 0.090, 0.088, 0.086), (0.61, 0.079, 0.085, 0.071), (0.76, 0.082, 0.072, 0.071), (0.90, 0.080, 0.074, 0.050), (1.0, 0.064, 0.054, 0.042)])
FOLDS = [(0.270, 0.005, 0.008), (0.300, 0.007, 0.008), (0.500, 0.007, 0.008), (0.535, 0.007, 0.008), (0.800, 0.008, 0.008)]  # across the soft side of a finger
KNUCKLES = [(0.462, 0.0018, 0.007), (0.489, 0.0030, 0.006), (0.507, 0.0024, 0.005), (0.531, 0.0034, 0.006), (0.556, 0.0020, 0.007), (0.792, 0.0020, 0.005), (0.812, 0.0028, 0.005), (0.826, 0.0018, 0.005)]


def finger(line, fat: float = 1.0, seed: int = 0, pads=(-1.0, 0, 1.0)) -> Field:
    return digit(line, pads, FINGER * (1, fat, fat, fat), 0.052 * fat, FOLDS, KNUCKLES, (0.930, 1.050, 0.044 * fat), seed)


@cache
def hand() -> tuple[Part, ...]:
    """The left one, more than a metre long, on its back and half open. Its fingers point along x, its thumb is at +y. One finger
    has broken off, and so has the arm."""
    lines = {
        0.280: [(0.315, 0.280, 0.330), (0.755, 0.300, 0.480), (0.862, 0.296, 0.725), (0.868, 0.286, 0.945)],
        0.095: [(0.330, 0.095, 0.335), (0.790, 0.100, 0.505), (0.880, 0.098, 0.775), (0.868, 0.094, 0.985)],
        -0.092: [(0.320, -0.092, 0.330), (0.765, -0.098, 0.490), (0.852, -0.100, 0.745), (0.850, -0.098, 0.930)],
        -0.262: [(0.285, -0.262, 0.320), (0.670, -0.282, 0.462), (0.775, -0.281, 0.660), (0.790, -0.274, 0.805)],
    }
    fingers = [finger(line, fat, k) for k, (line, fat) in enumerate(zip(lines.values(), (1.0, 1.04, 1.0, 0.87)))]
    fingers[2] = snapped(fingers[2], (0.80, -0.098, 0.600), (0.28, 0.12, 1), 0.016, 3, 0.022, 0.016)
    thumb = digit([(-0.270, 0.170, 0.325), (0.020, 0.420, 0.380), (0.162, 0.535, 0.575), (0.186, 0.545, 0.772)], [(0.30, -0.50, 0.80), (0.35, -0.75, 0.30), (0.52, -0.85, 0.0)], THUMB, 0.060, [(0.470, 0.005, 0.009), (0.740, 0.007, 0.008), (0.765, 0.008, 0.008)], [(0.728, 0.0024, 0.006), (0.750, 0.0034, 0.006), (0.768, 0.0030, 0.006), (0.796, 0.0022, 0.006)], (0.905, 1.060, 0.057), 8)
    bones = [limb((-0.36, 0.5 * y, 0.285), (0.30, y, 0.295), 0.110, 0.090) for y in lines]
    pads = [egg((0.085, 0.080, 0.075), (0.335, y, 0.350)) for y in (0.190, 0.002, -0.178)]
    balls = [egg((0.240, 0.132, 0.122), (-0.150, 0.212, 0.360), 0.66), egg((0.250, 0.112, 0.112), (-0.120, -0.238, 0.340), -0.08), egg((0.170, 0.120, 0.070), (0.110, 0.305, 0.335), -0.5)]
    arm = digit([(-0.28, 0, 0.290), (-0.90, 0, 0.282)], (0, 0, 1), [(0, 0.225, 0.135, 0.120), (0.3, 0.205, 0.128, 0.120), (1, 0.200, 0.128, 0.120)], 0.1)
    whole = soft(0.050, soft(0.075, *bones, *balls, *pads, arm), either(*fingers), thumb)

    def hollow(points):  # the middle of the palm, and a skin that is nowhere quite even
        x, y, z = points.T
        return whole(points) + 0.030 * np.exp(-(((x + 0.02) / 0.19) ** 2) - ((y + 0.02) / 0.11) ** 2) * swell(z, 0.28, 0.36) + 0.0022 * humps(points, 0.16, 21, 3)

    life = [(0.215, 0.375), (0.120, 0.215), (0.000, 0.085), (-0.130, 0.035), (-0.250, 0.045), (-0.350, 0.095)]
    head = [(0.200, 0.365), (0.135, 0.190), (0.080, 0.020), (0.005, -0.130), (-0.060, -0.235)]
    heart = [(0.150, -0.370), (0.205, -0.240), (0.215, -0.080), (0.250, 0.060), (0.345, 0.185)]
    creases = [(life, 0.012, 0.010), (head, 0.010, 0.009), (heart, 0.011, 0.009), ([(-0.352, -0.2), (-0.345, 0.0), (-0.352, 0.2)], 0.009, 0.008), ([(-0.385, -0.2), (-0.375, 0.02), (-0.390, 0.2)], 0.007, 0.007)]
    creases += [([(0.02, -0.02), (0.13, -0.10), (0.20, -0.13)], 0.004, 0.006), ([(-0.20, -0.10), (-0.05, -0.05), (0.06, -0.06)], 0.004, 0.006), ([(-0.30, 0.20), (-0.12, 0.19), (0.02, 0.27)], 0.004, 0.007)]
    tendons = [([(-0.60, 0.030), (-0.40, 0.030), (-0.26, 0.020)], -0.013, 0.020), ([(-0.60, 0.085), (-0.40, 0.080), (-0.27, 0.085)], -0.010, 0.018)]
    field = scored(hollow, creases + tendons, 2, 0.34)
    chips = [((0.055, 0.525, 0.470), 0.030), ((0.905, 0.330, 0.560), 0.024), ((-0.02, -0.352, 0.330), 0.040), ((0.30, 0.375, 0.300), 0.028), ((0.800, -0.330, 0.545), 0.020), ((0.850, 0.135, 0.985), 0.017)]
    field = chipped(snapped(field, (-0.415, 0, 0.3), (-1, 0.10, 0.15), 0.022, 1, 0.034, 0.030), chips, 40)
    skin = carved(field, (-0.52, -0.42, 0.10), (1.02, 0.68, 1.10), 0.0160, 1, 0.42)
    soiled = grime(field, 3, 0.30, 0.040)

    def much(v, n):  # broken places are clean
        new = np.max([swell(1.35 * size - np.linalg.norm(v - np.array(at), axis=1), 0, 0.004) for at, size in chips], axis=0)
        return soiled(v, n) - 0.9 * new

    model = aged(skin, much, [FRESH, *CASTS], (-0.42, 0.10, 0.30, 0.55))
    some = [([(-0.02, 0.36, 0.45), (0.05, 0.20, 0.42), (0.16, 0.12, 0.42), (0.20, -0.02, 0.42), (0.29, -0.08, 0.43)], 1, 0.0022), ([(0.16, 0.12, 0.42), (0.22, 0.19, 0.42), (0.30, 0.20, 0.42)], 2, 0.0014), ([(0.92, 0.10, 0.62), (0.80, 0.18, 0.66), (0.79, 0.10, 0.70)], 3, 0.0014), ([(-0.40, -0.15, 0.42), (-0.28, -0.19, 0.42), (-0.20, -0.30, 0.40), (-0.18, -0.35, 0.30)], 4, 0.0020)]
    rods = [tube([(0.800, -0.110, 0.52), (0.835, -0.108, 0.65), (0.862, -0.100, 0.682)], 0.0085, 8), tube([(-0.30, 0.09, 0.285), (-0.475, 0.10, 0.280)], 0.013, 8), tube([(-0.30, -0.08, 0.300), (-0.455, -0.085, 0.318), (-0.468, -0.07, 0.330)], 0.013, 8)]
    return *model, Part(join(*(crack(field, *each) for each in some)), CRACK), Part(join(*rods), IRON)


@cache
def lost_finger() -> tuple[Part, ...]:
    """The one that broke off, along x and with its nail up. It lies on z = 0."""
    whole = finger([(-0.62, 0, 0.080), (-0.14, 0, 0.072), (0.085, 0, 0.082), (0.200, 0, 0.060)], 1.0, 2, (0, 0, -1.0))
    field = chipped(snapped(lambda p: np.maximum(whole(p) + 0.0018 * humps(p, 0.12, 9), -p[:, 2]), (-0.165, 0, 0.07), (-1, 0.25, 0.30), 0.014, 5, 0.022, 0.016), [((0.05, 0.066, 0.13), 0.018)], 4)
    skin = carved(field, (-0.26, -0.11, -0.02), (0.30, 0.11, 0.18), 0.0095, 1, 0.30)
    return *aged(skin, grime(field, 8, 0.2, 0.03), CASTS, (0.10, 0.30, 0.55)), Part(tube([(-0.12, 0, 0.075), (-0.215, 0.008, 0.082), (-0.232, 0.02, 0.075)], 0.0085, 8), IRON)


TOES = [  # joints, half the width, how thick, and how far beyond its last joint it goes
    ([(0.360, 0.140, 0.105), (0.555, 0.166, 0.086), (0.664, 0.163, 0.066)], [(0, 0.082, 0.075, 0.075), (0.35, 0.064, 0.064, 0.052), (0.62, 0.069, 0.060, 0.054), (0.88, 0.070, 0.062, 0.050), (1, 0.058, 0.055, 0.040)], 0.056),
    ([(0.385, 0.042, 0.098), (0.545, 0.050, 0.108), (0.640, 0.051, 0.072), (0.688, 0.050, 0.046)], [(0, 0.052, 0.060, 0.050), (0.30, 0.040, 0.046, 0.036), (0.54, 0.043, 0.040, 0.038), (0.75, 0.039, 0.037, 0.034), (0.90, 0.042, 0.040, 0.034), (1, 0.037, 0.040, 0.029)], 0.036),
    ([(0.360, -0.048, 0.092), (0.507, -0.045, 0.104), (0.597, -0.046, 0.069), (0.640, -0.047, 0.044)], [(0, 0.050, 0.056, 0.048), (0.30, 0.038, 0.044, 0.034), (0.54, 0.041, 0.038, 0.036), (0.75, 0.037, 0.035, 0.032), (0.90, 0.040, 0.038, 0.032), (1, 0.035, 0.038, 0.028)], 0.034),
    ([(0.300, -0.128, 0.084), (0.447, -0.133, 0.096), (0.530, -0.136, 0.064), (0.570, -0.137, 0.042)], [(0, 0.048, 0.052, 0.046), (0.30, 0.037, 0.042, 0.033), (0.54, 0.040, 0.037, 0.035), (0.75, 0.036, 0.034, 0.031), (0.90, 0.039, 0.037, 0.031), (1, 0.034, 0.036, 0.027)], 0.033),
    ([(0.215, -0.190, 0.076), (0.360, -0.210, 0.086), (0.438, -0.212, 0.058), (0.474, -0.210, 0.040)], [(0, 0.048, 0.050, 0.044), (0.30, 0.036, 0.040, 0.031), (0.54, 0.039, 0.036, 0.034), (0.75, 0.035, 0.033, 0.030), (0.90, 0.038, 0.035, 0.029), (1, 0.033, 0.034, 0.025)], 0.032),
]


@cache
def foot_field() -> Field:
    """The right one, on z = 0 with its toes along x and the big one at +y, broken off above the ankle. 1.4 m long."""
    toes = [digit(line, (0, 0, -1.0), sizes, tip, [(0.40, 0.004, 0.006)], [(0.36, 0.0025, 0.006), (0.42, 0.0035, 0.006), (0.48, 0.003, 0.006)] if k else [(0.58, 0.003, 0.007), (0.63, 0.004, 0.007), (0.68, 0.003, 0.006)], (0.880, 1.090, 0.044) if k == 0 else (0.915, 1.065, 0.0225 - 0.0010 * k), 20 + k) for k, (line, sizes, tip) in enumerate(TOES)]
    ball = chain([(0.415, 0.134, 0.104), (0.455, 0.046, 0.094), (0.435, -0.042, 0.084), (0.380, -0.118, 0.075), (0.300, -0.172, 0.068)], (0.100, 0.088, 0.080, 0.073, 0.065))
    arch = [limb((-0.24, 0.045, 0.250), (0.40, 0.105, 0.112), 0.130, 0.088), limb((-0.22, -0.02, 0.235), (0.40, -0.005, 0.104), 0.135, 0.080), limb((-0.38, -0.055, 0.120), (0.30, -0.155, 0.070), 0.115, 0.068)]
    heel = [egg((0.190, 0.150, 0.170), (-0.448, 0.000, 0.160)), egg((0.110, 0.125, 0.120), (-0.500, 0.000, 0.110))]
    leg = [digit([(-0.355, 0, 0.300), (-0.385, 0, 1.100)], (-1.0, 0, 0), [(0, 0.140, 0.150, 0.135), (0.25, 0.128, 0.140, 0.132), (0.45, 0.132, 0.150, 0.140), (1, 0.170, 0.190, 0.165)], 0.1), limb((-0.560, 0.000, 0.200), (-0.545, 0.000, 0.800), 0.050, 0.058)]
    bones = [egg((0.080, 0.040, 0.100), (-0.330, 0.110, 0.420), 0, 0.2), egg((0.070, 0.038, 0.108), (-0.385, -0.113, 0.368), 0, -0.1)]
    whole = soft(0.050, soft(0.075, soft(0.080, *heel, *arch, *leg), *bones), *ball)
    whole = soft(0.026, whole, either(*toes))

    def standing(points):
        x, y, z = points.T
        under = 0.060 * np.exp(-(((x + 0.03) / 0.22) ** 2) - ((y - 0.19) / 0.10) ** 2) * swell(-z, -0.16, -0.02)  # the arch does not touch the ground
        return np.maximum(whole(points) + under + 0.0020 * humps(points, 0.14, 31, 3), 0.004 - z)

    tendons = [([(-0.200, 0.040), (-0.02, 0.085), (0.18, 0.125), (0.42, 0.145)], -0.009, 0.022)]
    tendons += [([(-0.170, 0.2 * y), (-0.02, 0.6 * y), (0.18, 0.95 * y), (x, y)], -0.005, 0.018) for x, y in ((0.46, 0.047), (0.44, -0.045), (0.38, -0.125), (0.31, -0.180))]
    veins = [([(-0.12, 0.150), (-0.02, 0.075), (0.05, 0.070), (0.14, 0.020), (0.25, 0.010)], -0.0045, 0.011), ([(0.05, 0.070), (0.13, 0.100), (0.22, 0.090)], -0.004, 0.010), ([(-0.10, -0.10), (0.02, -0.075), (0.10, -0.105), (0.20, -0.085)], -0.004, 0.010)]
    return scored(standing, tendons + veins, 2, 0.13)


FOOT_CHIPS = [((-0.24, -0.150, 0.690), 0.035), ((0.10, -0.250, 0.115), 0.030), ((0.735, 0.130, 0.075), 0.018), ((-0.640, 0.05, 0.10), 0.028), ((-0.330, 0.190, 0.430), 0.020)]


@cache
def foot() -> tuple[Part, ...]:
    """As a big cast of plaster."""
    field = chipped(snapped(foot_field(), (-0.38, 0, 0.735), (0.30, 0.10, 1), 0.022, 6, 0.034, 0.030), FOOT_CHIPS, 60)
    skin = carved(field, (-0.72, -0.32, -0.02), (0.80, 0.32, 0.86), 0.0145, 1, 0.42)
    soiled = grime(field, 13, 0.30, 0.040)

    def much(v, n):
        new = np.max([swell(1.35 * size - np.linalg.norm(v - np.array(at), axis=1), 0, 0.004) for at, size in FOOT_CHIPS], axis=0)
        return soiled(v, n) - 0.9 * new + 0.35 * swell(-v[:, 2], -0.10, 0.0)

    model = aged(skin, much, [FRESH, *CASTS], (-0.42, 0.10, 0.30, 0.55))
    some = [([(-0.24, -0.12, 0.70), (-0.26, -0.13, 0.55), (-0.22, -0.13, 0.45), (-0.12, -0.12, 0.33), (-0.05, -0.16, 0.22)], 1, 0.0022), ([(-0.22, -0.13, 0.45), (-0.17, -0.05, 0.40), (-0.14, 0.03, 0.40)], 2, 0.0014), ([(0.30, 0.22, 0.10), (0.27, 0.15, 0.20), (0.30, 0.05, 0.20), (0.24, -0.02, 0.21)], 3, 0.0017)]
    rods = [tube([(-0.40, 0.03, 0.62), (-0.40, 0.03, 0.80), (-0.385, 0.045, 0.835)], 0.013, 8), tube([(-0.44, -0.05, 0.62), (-0.445, -0.05, 0.765)], 0.013, 8)]
    return *model, Part(join(*(crack(field, *each) for each in some)), CRACK), Part(join(*rods), IRON)


@cache
def small_foot(step: float) -> Mesh:
    """The same foot with few triangles, for casts on shelves."""
    return melted(broken(foot_field(), (-0.38, 0, 0.72), (0.35, 0.1, 1), 0.04, 6), (-0.72, -0.34, -0.03), (0.80, 0.34, 0.90), step)


@cache
def ear() -> tuple[Part, ...]:
    """1.25 m high, standing out from a wall at y = 0. Its middle is at the origin, and it looks along -y."""

    def path(points, radii, count) -> list[Field]:
        line = curve(points, count)
        return chain(line, np.interp(np.linspace(0, 1, count), np.linspace(0, 1, len(radii)), radii))

    helix = path([(-0.060, -0.052, 0.045), (-0.150, -0.072, 0.080), (-0.250, -0.092, 0.200), (-0.272, -0.110, 0.390), (-0.190, -0.126, 0.550), (-0.020, -0.134, 0.632), (0.155, -0.135, 0.602), (0.275, -0.129, 0.480), (0.325, -0.119, 0.290), (0.312, -0.104, 0.080), (0.258, -0.086, -0.105), (0.200, -0.066, -0.255), (0.130, -0.050, -0.365)], (0.030, 0.036, 0.041, 0.043, 0.045, 0.047, 0.048, 0.047, 0.044, 0.040, 0.036, 0.031, 0.020), 44)
    stem = path([(0.050, -0.076, -0.215), (0.118, -0.092, -0.115), (0.165, -0.101, 0.030), (0.160, -0.101, 0.165), (0.112, -0.090, 0.300), (0.050, -0.074, 0.400), (-0.010, -0.058, 0.480)], (0.042, 0.050, 0.060, 0.064, 0.056, 0.044, 0.030), 22)
    fork = path([(0.150, -0.096, 0.190), (0.055, -0.080, 0.255), (-0.055, -0.064, 0.295), (-0.170, -0.048, 0.315)], (0.054, 0.048, 0.040, 0.028), 12)
    plate = soft(0.060, egg((0.325, 0.074, 0.505), (0.020, -0.012, 0.150)), egg((0.162, 0.066, 0.145), (-0.004, -0.036, -0.335)), egg((0.215, 0.066, 0.200), (0.050, -0.026, -0.190)))
    bowl, canal = egg((0.150, 0.092, 0.205), (-0.015, -0.118, 0.005)), limb((-0.085, -0.070, -0.055), (-0.165, -0.054, -0.045), 0.046, 0.030)
    flaps = [egg((0.046, 0.052, 0.098), (-0.190, -0.074, -0.080), 0.55, 0.0, 0.10), egg((0.060, 0.044, 0.046), (0.058, -0.074, -0.238))]

    def whole(points):
        d = plate(points)
        for hole, reach in ((bowl, 0.040), (canal, 0.022)):
            other = hole(points)
            near = np.maximum(reach - np.abs(d + other), 0) / reach
            d = np.maximum(d, -other) + near * near * reach / 4
        ridges = soft(0.050, lambda p: d, soft(0.006, *stem), soft(0.006, *fork), *flaps)(points)
        return soft(0.026, lambda p: ridges, soft(0.004, *helix))(points) + 0.0018 * humps(points, 0.13, 41, 3)

    hollows = [([(0.015, 0.530), (0.135, 0.492), (0.222, 0.375), (0.246, 0.205), (0.234, 0.035), (0.192, -0.110), (0.140, -0.215)], 0.030, 0.030), ([(0.035, 0.345), (-0.055, 0.378), (-0.150, 0.385)], 0.028, 0.036), ([(-0.125, -0.215), (-0.078, -0.190), (-0.050, -0.140)], 0.026, 0.026)]
    folded = scored(whole, hollows, 1, -9.0, 0.07)
    seams = [([(-0.60, 0.252), (0.60, 0.246)], 0.005, 0.0045), ([(-0.60, -0.168), (0.60, -0.176)], 0.005, 0.0045), ([(0.052, 0.70), (0.046, 0.24)], 0.005, 0.0045)]
    chips = [((0.350, -0.130, 0.330), 0.030), ((-0.130, -0.160, 0.600), 0.022), ((0.070, -0.085, -0.545), 0.026), ((0.330, -0.120, -0.010), 0.018)]
    field = chipped(lambda p: np.maximum(scored(folded, seams, 1, -9.0, 0.05, 0.0)(p), p[:, 1]), chips, 70)
    skin = carved(field, (-0.42, -0.24, -0.62), (0.44, 0.03, 0.74), 0.0135, 1, 0.42)
    soiled = grime(field, 17, 0.25, 0.040, 0.24)

    def much(v, n):
        new = np.max([swell(1.35 * size - np.linalg.norm(v - np.array(at), axis=1), 0, 0.004) for at, size in chips], axis=0)
        return soiled(v, n) - 0.9 * new + 1.2 * swell(0.062 - np.linalg.norm(v - (-0.148, -0.045, -0.048), axis=1), 0, 0.02)

    return *aged(skin, much, [FRESH, *CASTS], (-0.42, 0.12, 0.36, 0.62)), Part(crack(field, [(0.33, -0.14, 0.20), (0.25, -0.09, 0.17), (0.20, -0.14, 0.20), (0.12, -0.11, 0.12), (0.05, -0.05, 0.10)], 5, 0.0018), CRACK)


@cache
def ring_stone(polished: Paint, rough: Paint) -> tuple[Part, ...]:
    """A stone with a hole, ground and polished by hand, so that it is nowhere quite round. It stands upright along x, with its middle at the origin."""

    def whole(points):
        x, y, z = points.T
        a = np.arctan2(z, x)
        far = 0.243 + 0.007 * np.sin(2 * a + 0.6) + 0.004 * np.sin(3 * a)
        thick = 0.110 + 0.011 * np.sin(a - 0.9) + 0.005 * np.sin(2 * a + 2)
        return np.hypot(np.hypot(x, z) - far, 1.06 * y) - thick + 0.0010 * humps(points, 0.12, 51, 2)

    chips = [((0.300, -0.080, 0.160), 0.024), ((-0.310, 0.075, -0.120), 0.030), ((0.05, -0.100, 0.320), 0.014)]
    skin = carved(chipped(whole, chips, 90), (-0.40, -0.16, -0.40), (0.40, 0.16, 0.40), 0.013, 1, 0.40)
    under, over = parted(skin, np.max([size * 1.38 - np.linalg.norm(skin[0] - np.array(at), axis=1) for at, size in chips], axis=0))
    return Part(under, polished), Part(over, rough)


# ---------------------------------------------------------------- a statue that fell


def _capped(mesh: Mesh, way, rough: float, seed: int) -> Mesh:
    """What closes a mesh where a piece broke off: a rough face that looks along `way`."""
    v, f = np.asarray(mesh[0]), np.asarray(mesh[1])
    same = np.unique(v.round(6), axis=0, return_inverse=True)[1].ravel()[f]
    edges = np.sort(np.concatenate([same[:, [0, 1]], same[:, [1, 2]], same[:, [2, 0]]]), axis=1)
    kinds, first, count = np.unique(edges[:, 0] * len(v) + edges[:, 1], return_index=True, return_counts=True)
    corners = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    rim = v[np.unique(corners[first[count == 1]])]
    way = np.asarray(way, dtype=float) / np.linalg.norm(way)
    middle, right = rim.mean(axis=0), np.cross(way, (0.3, 0.9, 0.2))
    right /= np.linalg.norm(right)
    turn = np.arctan2((rim - middle) @ np.cross(way, right), (rim - middle) @ right)
    rim = rim[np.argsort(turn)]
    grid = np.stack([middle + (rim - middle) * share for share in (1.0, 0.94, 0.82, 0.66, 0.46, 0.24, 0.02)])
    grid[1:] += way * (rough * humps(grid[1:].reshape(-1, 3), 5 * rough, seed, 3)).reshape(6, -1, 1)
    return net(grid, True)


@cache
def statue_head() -> tuple[Part, ...]:
    """A Roman's, broken off at the neck, 0.2 m high. It looks along +y, and its middle is at the origin."""
    mesh, colour = scan("marble_bust_01", back=False, metal=0.0, rough=0.46)[0]
    way = np.array([0.10, -0.25, 1.0])
    up = (mesh[0] - (0.02, 0.02, 0.268)) @ way + 0.012 * humps(mesh[0], 0.05, 3, 3)
    head = parted(mesh, up)[1]
    middle, small = np.array([0.018, 0.020, 0.392]), 0.82
    return Part(scaled(moved(head, -middle), small), colour), Part(scaled(moved(_capped(head, -way, 0.006, 4), -middle), small), MARBLE_FRESH)


@cache
def statue_legs() -> Model:
    """What still stands: two feet and shins, side by side, on z = 0 and looking along -y."""
    shin = digit([(-0.385, 0, 0.70), (-0.420, 0, 2.50)], (-1.0, 0, 0), [(0, 0.150, 0.170, 0.155), (0.30, 0.205, 0.230, 0.185), (0.62, 0.275, 0.330, 0.215), (1, 0.255, 0.280, 0.225)], 0.15)
    whole, small, model = soft(0.12, foot_field(), shin), 0.155, []
    for side, step, high, way in ((1, -0.022, 1.98, (0.45, 0.30, 1)), (-1, 0.022, 1.50, (-0.35, 0.35, 1))):
        field = broken(whole, (-0.40, 0, high), way, 0.08, 9 + side)
        skin = carved(field, (-0.75, -0.40, -0.05), (0.82, 0.40, 2.45), 0.050, 1, 0.55, 1.1 / small)
        for mesh, colour in aged(skin, grime(field, 5 + side, 1.0, 0.10), MARBLES, (0.06, 0.26, 0.50)):
            model.append(Part(moved(scaled(mesh, (small, side * small, small)), (side * 0.082, step - 0.018, 0), -math.pi / 2), colour))
    return merged([*model, *_hem()])


def _hem() -> Model:
    """The cloak that fell behind these legs down to the base, in folds. It is broken off as high as they are."""
    rng, rolls = np.random.default_rng(66), []
    for k, x in enumerate(np.linspace(-0.112, 0.112, 9)):
        y, fat, lean = 0.060 + (0.015 if k % 2 else -0.004) - 1.3 * x**2, (0.013 if k % 2 else 0.019) * rng.uniform(0.9, 1.2), rng.normal(0, 0.006, 3)
        rolls += chain(curve([(0.80 * x, y + 0.004, 0.36), (0.88 * x + lean[0], y, 0.22), (x + lean[1], y - 0.003, 0.10), (1.10 * x + lean[2], y - 0.012 - 0.008 * (k % 2 == 0), 0.012), (1.12 * x + lean[2], y - 0.020, -0.03)], 16), np.interp(np.linspace(0, 1, 16), (0, 0.6, 1), (0.85 * fat, fat, 1.35 * fat)))
    cloth = soft(0.012, *rolls)
    field = broken(broken(lambda p: np.maximum(cloth(p), 0.0 - p[:, 2]) + 0.0010 * humps(p, 0.04, 62, 3), (0.02, 0, 0.285), (0.22, -0.2, 1), 0.012, 8), (-0.10, 0, 0.20), (-1.0, 0, 0.9), 0.010, 9)
    return aged(carved(field, (-0.17, -0.02, -0.01), (0.17, 0.13, 0.33), 0.0065, 1, 0.5), grime(field, 14, 0.12, 0.012), MARBLES, (0.06, 0.24, 0.46))


@cache
def column() -> tuple[Part, ...]:
    """Five pieces of cast bronze on top of each other, 2.5 m high, each of them wide in its middle and nowhere quite even."""
    side, arc = np.linspace(-1, 1, 15), np.linspace(0, math.pi / 2, 7)[1:-1]
    flat, bow = np.r_[side, np.ones(5)], np.r_[np.zeros(15), arc]  # along one side and around the next corner
    share = np.concatenate([np.linspace(0, 0.03, 4)[:-1], np.linspace(0.03, 0.47, 17)[:-1], np.linspace(0.47, 0.53, 7)[:-1], np.linspace(0.53, 0.97, 17)[:-1], np.linspace(0.97, 1, 4)[:-1]])
    z = np.append((np.arange(5)[:, None] + share).ravel(), 5.0)
    off = np.abs(z - np.round(z))  # from the nearest joint
    half = (0.0915 + 0.1505 * (0.5 - np.sqrt((0.5 - off) ** 2 + 0.013**2) + 0.004) - 0.004 * np.exp(-((off / 0.006) ** 2)))[:, None]
    corner = 0.004 + 0.03 * (half - 0.09)
    x, y = half - corner + corner * np.cos(bow), (half - corner) * flat + corner * np.sin(bow)
    grid = np.concatenate([np.stack([c * x - s * y, s * x + c * y, np.broadcast_to(0.5 * z[:, None], x.shape)], axis=2) for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 0))], axis=1)[:, :81]
    out = grid * (1, 1, 0) / np.maximum(np.linalg.norm(grid[..., :2], axis=2, keepdims=True), 1e-9)
    grid = grid + out * (0.0012 * humps(grid.reshape(-1, 3), 0.13, 71, 2) + 0.0004 * humps(grid.reshape(-1, 3), 0.03, 73, 1)).reshape(*x.shape[:1], -1, 1)
    around = np.gradient(np.concatenate([grid[:, -3:-1], grid, grid[:, 1:3]], axis=1), axis=1)[:, 2:-2]
    normals = np.cross(around, np.gradient(grid, axis=0))
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    skin = sheet(grid, normals, np.stack([np.broadcast_to(np.linspace(0, 1, 81), grid.shape[:2]), grid[..., 2] / 2.5], axis=2))
    return (Part(skin, painted("bronze", 1.04, 2.5, 0)),)


@cache
def statue_torso() -> tuple[Part, ...]:
    """A man's, with a cloak around his hips. Neck and arms are broken off. It looks along +y, and its hips are at the origin."""
    both = (1, -1)
    body = [egg((0.150, 0.096, 0.190), (0, -0.008, 0.420)), egg((0.114, 0.078, 0.170), (0, 0, 0.220)), egg((0.146, 0.098, 0.110), (0, -0.006, 0.060)), limb((0, -0.010, 0.560), (0, 0.004, 0.740), 0.056, 0.052)]
    body += [part for k in both for part in (egg((0.064, 0.062, 0.074), (0.176 * k, -0.004, 0.515)), egg((0.040, 0.066, 0.130), (0.126 * k, -0.020, 0.395)), limb((0.125 * k, -0.012, 0.560), (0.02 * k, -0.012, 0.628), 0.034, 0.044), limb((0.190 * k, -0.004, 0.510), (0.240 * k, -0.012, 0.350), 0.054, 0.048), egg((0.040, 0.056, 0.060), (0.106 * k, 0.006, 0.150)))]
    muscles = [part for k in both for part in (egg((0.086, 0.030, 0.058), (0.069 * k, 0.070, 0.470)), *(egg((0.037, 0.012, 0.035), (0.037 * k, 0.070, z)) for z in (0.322, 0.252, 0.184)))] + [egg((0.055, 0.015, 0.060), (0, 0.064, 0.105))]
    nude = soft(0.030, soft(0.050, *body), *muscles)
    lines = [([(0, 0.550), (0, 0.470), (0.001, 0.415)], 0.005, 0.009), ([(0, 0.400), (0.001, 0.260), (0, 0.130)], 0.005, 0.009), ([(0, 0.160), (0.001, 0.148)], 0.013, 0.008)]
    for k in both:
        lines += [([(0.008 * k, 0.426), (0.055 * k, 0.408), (0.110 * k, 0.420), (0.146 * k, 0.462)], 0.006, 0.009), ([(0.010 * k, 0.392), (0.050 * k, 0.356), (0.084 * k, 0.290), (0.094 * k, 0.220)], 0.005, 0.011), ([(0.138 * k, 0.140), (0.092 * k, 0.090), (0.040 * k, 0.050)], 0.008, 0.012), ([(0.012 * k, 0.578), (0.080 * k, 0.590), (0.150 * k, 0.576)], -0.006, 0.010)]
    nude = scored(nude, lines, 1, 0.0, 0.05, 0.0)
    wrap = soft(0.05, egg((0.168, 0.118, 0.110), (0, -0.004, 0.020)), *(limb((0.070 * k, 0, 0.0), (0.082 * k, 0.018, -0.34), 0.112, 0.100) for k in both))
    turns = np.linspace(0, math.tau, 25)
    roll = soft(0.006, *chain(np.column_stack([0.152 * np.cos(turns), 0.106 * np.sin(turns) - 0.004, 0.084 + 0.030 * np.cos(turns - 0.5)]), 0.021))

    def cloth(points):
        x, y, z = points.T
        a, wild = np.arctan2(x, y), humps(points, 0.14, 15, 2)
        ridge = np.abs(np.sin(7.0 * a + 11.0 * z + 1.6 * wild))
        falling = 0.013 * (1 - ridge) ** 1.4 + 0.006 * np.abs(np.sin(15.0 * a + 17.0 * z + 2.2 * wild)) + 0.004 * wild
        twisted = 0.007 * (1 - np.abs(np.sin(7.0 * a + 55.0 * (z - 0.084) + 1.4 * wild))) + 0.003 * wild
        return np.minimum(wrap(points) - falling + 0.008, roll(points) - twisted)

    field = soft(0.004, nude, cloth)
    for at, way, seed in (((0, 0, 0.645), (0.2, -0.1, 1), 4), ((0, 0, -0.215), (0.15, 0, -1), 5), ((0.236, 0, 0), (1, 0, -0.35), 6), ((-0.218, 0, 0), (-1, 0, -0.6), 7)):
        field = broken(field, at, way, 0.014, seed)
    field = chipped(field, [((0.08, 0.112, 0.50), 0.014), ((-0.15, 0.09, 0.08), 0.020), ((0.02, 0.125, -0.06), 0.017)], 80)
    skin = carved(field, (-0.31, -0.18, -0.27), (0.31, 0.19, 0.70), 0.0110, 1, 0.55)
    return tuple(aged(skin, grime(field, 25, 0.18, 0.022, 0.0), MARBLES, (0.08, 0.28, 0.52)))


# ---------------------------------------------------------------- pictures: canvas, stretcher and frame

FRONT = 0.0364  # where a canvas ends
LINEN, BARS = real("rough_linen", "a39275", rough=0.95), real("rough_wood", "7d6547", wide=0.8)
EBONY, BOARD = real("wood_table_worn", "1f1b19", wide=0.9, rough=0.5), real("plywood", "2c231a", rough=0.95)
CARD, INK = real("Paper001", "d9d3c4", rough=0.7), paint("2a2826", rough=0.8)


@cache
def oil(tone: str, shade: int = 0) -> Paint:
    """Paint with the marks of bristles in it: darker, as it is, or with white in it."""
    code = [int(PIGMENTS[tone][i : i + 2], 16) for i in (0, 2, 4)]
    code = [c * 0.72 if shade < 0 else c + (236 - c) * 0.20 if shade > 0 else c for c in code]
    return real("rough_wood", "".join(f"{round(c):02x}" for c in code), wide=0.15, rough=0.50, metal=0.0, coat=0.08, bump=1.2)


def _flat(x, z, wide: float, high: float) -> Skin:
    """Canvas through rows and columns of points, looking along -y, with its picture on it."""
    p = np.stack(np.meshgrid(x, z), axis=2)
    grid = np.insert(p, 1, -FRONT, axis=2)
    return sheet(grid, np.broadcast_to((0.0, -1.0, 0.0), grid.shape), p / (wide, high) + (0.5, 0.0), back=True)


def _bent(flat: Skin, to: np.ndarray, raw: np.ndarray, colour: Paint, back: Paint) -> Model:
    """Canvas whose points have moved. One sees its back too, where `raw` says so for its points."""
    f = flat[1]

    def facing(v):
        total, out = np.zeros_like(v), np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        np.add.at(total, f.ravel(), np.repeat(out, 3, axis=0))
        return total / np.maximum(np.linalg.norm(total, axis=1, keepdims=True), 1e-12)

    if facing(flat[0])[:, 1].sum() > 0:
        f = f[:, ::-1]
    n = facing(to)
    model = [Part(Skin(to, f, flat.uv, n), colour)]
    if raw.any():
        model.append(Part(Skin(to - 0.0012 * n, f[raw[f].any(axis=1)][:, ::-1], flat.uv, -n), back))
    return model


def _slashed(wide: float, high: float, colour: Paint, back: Paint) -> Model:
    """Somebody went at it with a knife. Below a cut the canvas has rolled forward, above it only a little, and threads hang out."""
    each, rng = cuts(wide, high), np.random.default_rng(23)
    ends = np.array([p for cut in each for p in (cut.start, cut.end)])
    (x0, z0), (x1, z1) = np.maximum(ends.min(axis=0) - 0.12, (-wide / 2, 0)), np.minimum(ends.max(axis=0) + 0.12, (wide / 2, high))
    model = [Part(_flat(x, z, wide, high), colour) for x, z in (((-wide / 2, x0), (0, high)), ((x1, wide / 2), (0, high)), ((x0, x1), (0, z0)), ((x0, x1), (z1, high)))]
    pieces = [(_flat(np.linspace(x0, x1, round((x1 - x0) / 0.0075)), np.linspace(z0, z1, round((z1 - z0) / 0.0075)), wide, high), ())]
    for cut in each:  # its two sides, without what gapes
        halves = [(half, (*sides, sign)) for mesh, sides in pieces for sign, half in zip((-1, 1), parted(mesh, cut.beside(mesh[0][:, [0, 2]])[1])) if half is not None]
        pieces = []
        for half, sides in halves:
            _, v, lens = cut.beside(half[0][:, [0, 2]])
            rest = parted(half, sides[-1] * v - cut.gap * lens**0.7)[1]
            pieces += [(rest, sides)] if rest is not None else []

    def rolled(p, sides) -> tuple[np.ndarray, np.ndarray]:
        to, much = np.insert(p, 1, -FRONT, axis=1), np.zeros(len(p))
        for k, (cut, sign) in enumerate(zip(each, sides)):
            u, v, lens = cut.beside(p)
            left = np.array([cut.start[1] - cut.end[1], cut.end[0] - cut.start[0]]) / math.dist(cut.start, cut.end)
            long, turn = (0.082 if sign < 0 else 0.060) * lens**0.7 + 1e-6, (3.5 if sign < 0 else 1.1) * lens**0.5 * (1 + 0.14 * np.sin(8 * u + 2.1 * k)) + 1e-6
            t = np.where(lens > 0, np.clip(1 - (sign * v - cut.gap * lens**0.7) / long, 0, 1), 0.0)
            to[:, [0, 2]] -= sign * (long * (np.sin(turn * t) / turn - t))[:, None] * left
            to[:, 1] -= long * (1 - np.cos(turn * t)) / turn
            much = np.maximum(much, t)
        return to, much

    for mesh, sides in pieces:
        to, much = rolled(mesh[0][:, [0, 2]], sides)
        model += _bent(mesh, to, much > 0.02, colour, back)
    for cut in each:
        for sign in (-1, 1):
            u = rng.uniform(0.04, 0.96, 60)
            sides = [sign if other is cut else int(np.sign(np.median(other.beside(cut.rim(u, sign, 0))[1]))) for other in each]
            a, b = (rolled(cut.rim(u, sign, more), sides)[0] for more in (0.0005, 0.004))
            on = (a - b) / np.maximum(np.linalg.norm(a - b, axis=1, keepdims=True), 1e-9)
            model.append(Part(blades(a - 0.002 * on, (on + rng.normal(0, 0.55, on.shape)) * (1, 0.12, 1) + (0, 0, -0.35), 0.004 + 0.034 * rng.uniform(0, 1, len(a)) ** 3, rng, 0.0004), LINEN))
    return [*model, Part(block((wide / 2 - 0.02, 0.001, high / 2 - 0.02), (0, -0.007, high / 2)), BOARD)]


def _come_off(wide: float, high: float, colour: Paint, back: Paint) -> Model:
    """One corner has come off the stretcher and hangs over, so that one sees its raw back and the bars."""
    a, b, way = loose(wide, high)
    long, radius, turn = math.dist(a, b), 0.016, 0.985 * math.pi
    along, deep = (b - a) / long, (np.array([wide / 2, high]) - a) @ way
    whole = _flat((-wide / 2, wide / 2), (0, high), wide, high)
    off = np.concatenate([np.linspace(0, turn * radius, 16), np.linspace(turn * radius, deep + 0.04, 16)[1:]])
    p = a + np.linspace(-0.06, long + 0.06, 48)[:, None] * along + off[:, None, None] * way
    grid = np.insert(p, 1, -FRONT, axis=2)
    flap = sheet(grid, np.broadcast_to((0.0, -1.0, 0.0), grid.shape), p / (wide, high) + (0.5, 0.0))
    p = flap[0][:, [0, 2]]
    flap = parted(flap, np.max(p - (wide / 2, high), axis=1) - 0.020 - 0.004 * humps(flap[0], 0.03, 5))[0]  # with the strip that was nailed to the side

    def folded(p) -> np.ndarray:
        far, side = (p - a) @ way, (p - a) @ along
        bend, rest = np.minimum(far / radius, turn), np.maximum(far - turn * radius, 0)
        wave = 0.006 * np.sin(13 * side + 9 * rest + 1) * np.clip(rest / 0.12, 0, 1)
        rim = np.min((wide / 2, high) - p, axis=1)  # it still knows how it went around the bars
        wave = wave - 0.012 * np.clip((0.012 - rim) / 0.02, 0, 1) * np.clip(rest / 0.05, 0, 1)
        return np.insert(p + way * (radius * np.sin(bend) + rest * math.cos(turn) - far)[:, None], 1, -FRONT - radius * (1 - np.cos(bend)) - rest * math.sin(turn) - wave, axis=1)

    rng = np.random.default_rng(29)
    u = rng.uniform(0, 1, (240, 1))
    corner = np.array([wide / 2, high]) + 0.018
    ends = np.where(np.arange(240)[:, None] % 2, a + (0, 0.018), b + (0.018, 0))
    rim = corner + (ends - corner) * u
    out = folded(rim) - folded(rim - np.where(np.arange(240)[:, None] % 2, (0, 0.006), (0.006, 0)))
    threads = blades(folded(rim), out / np.linalg.norm(out, axis=1, keepdims=True) + rng.normal(0, 0.45, out.shape) + (0, 0, -0.3), 0.004 + 0.030 * u[:, 0] ** 4 + 0.01 * rng.uniform(0, 1, 240) ** 2, rng, 0.0004)
    bent = _bent(flap, folded(flap[0][:, [0, 2]]), np.ones(len(flap[0]), dtype=bool), colour, back)
    return [Part(parted(whole, (whole[0][:, [0, 2]] - a) @ way)[0], colour), *bent, Part(threads, LINEN)]


def picture(design: str, wide: float, high: float, seed: int, torn: bool, frame: str) -> Model:
    """On its stretcher, with its back at y = 0 and its lower edge at z = 0, looking along -y. `frame` is "", "black" or "gilt".
    A torn one has been cut with a knife, or a corner of it has come off. How it is painted: see haul.places.museum_paintings."""
    kind = "" if not torn else "cut" if seed % 2 == 0 else "loose"
    colour, w, t = painted(design, wide, high, seed, kind), wide / 2, 0.0012
    model = {"": lambda: [Part(_flat((-w, w), (0, high), wide, high), colour)], "cut": lambda: _slashed(wide, high, colour, painted("back", wide, high, seed)), "loose": lambda: _come_off(wide, high, colour, painted("back", wide, high, seed))}[kind]()
    sides = join(*(block((t, 0.0175, high / 2), (s * (w - t), -0.0186, high / 2)) for s in (1, -1)), *(block((w, 0.0175, t), (0, -0.0186, at)) for at in (t, high - t)))
    if kind == "loose":
        a, _, way = loose(wide, high)
        sides = parted(sides, (sides[0][:, [0, 2]] - a) @ way)[0]
    bars = [block((0.027, 0.009, high / 2 - 0.004), (s * (w - 0.031), -0.0220, high / 2)) for s in (1, -1)] + [block((w - 0.060, 0.009, 0.027), (0, -0.0220, at)) for at in (0.031, high / 2 - 0.06, high - 0.031)]
    model += [Part(sides, LINEN), Part(join(*bars), BARS)]
    if frame == "gilt":
        gilt = scan("fancy_picture_frame_01", ((wide - 0.06) / 0.8945, 0.060, (high - 0.10) / 0.862), only="fancy_picture_frame_01", rough=0.42)
        high_ = max(p.mesh[0][:, 2].max() for p in gilt)
        model += [Part(moved(mesh, (0, -0.022, (high - high_) / 2), math.pi), colour) for mesh, colour in gilt]
    elif frame:
        path = [(-w, 0), (w, 0), (w, high), (-w, high)]
        line = [(-0.040, 0.0), (-0.040, 0.050), (-0.0385, 0.0525), (-0.0125, 0.0525), (-0.011, 0.051), (-0.011, 0.003), (0.004, 0.003)]
        model.append(Part(moved(edging(path, line, closed=True), yaw=math.pi), EBONY))
    return model


def label(x: float, seed: int) -> Model:
    """A card beside a picture, printed, a little yellow and not quite straight. It looks along -y."""
    rng, lines = np.random.default_rng([seed, 31]), []
    for z, tall, long in ((0.032, 0.0050, 0.070), (0.021, 0.0032, 0.090), (0.010, 0.0024, 0.105), (0.004, 0.0024, 0.100), (-0.002, 0.0024, 0.108), (-0.008, 0.0024, 0.050), (-0.022, 0.0024, 0.062)):
        at = -0.060
        while at < -0.060 + long:
            word = rng.uniform(1.5, 6.0) * tall
            lines.append(block((word / 2, 0.0002, tall / 2), (at + word / 2, -0.0062, z)))
            at += word + 0.8 * tall
    tilt = rng.normal(0, 0.012)
    return [Part(moved(mesh, (x, 0, 1.225), 0, tilt), colour) for mesh, colour in ((block((0.070, 0.003, 0.046), (0, -0.003, 0)), CARD), (join(*lines), INK))]
