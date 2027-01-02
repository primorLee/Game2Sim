"""What the old mine is built of: rock, timber, rails and signs, and what stands in its rooms.

Pieces are made as in haul.furniture: the back at y = 0, the middle at x = 0, and they reach into the room
along y. So who looks at them sees their +x on the left. `tall` puts what is higher than the walls are seen
from outside into `Piece.high`. All of it is our own design.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import replace
from functools import cache

import numpy as np

from haul.forms import awning, beam, blades, curve, normals_of, printed, sheet
from haul.furniture import EDGE, IRON, Glow, Piece, Spot, _slab, _solid
from haul.house import CUT, WALL_HIGH
from haul.paint import Paint, paint
from haul.shapes import (
    Box,
    Mesh,
    Model,
    Part,
    Skin,
    apart,
    block,
    cylinder,
    ellipsoid,
    join,
    merged,
    moved,
    placed,
    prism,
    ring,
    rounded_block,
    scaled,
    split,
    tube,
    turned,
    upright,
)
from haul.stuff import SINKS, real, scan, wide_of
from haul.things import BRASS, CREAM, DARK, PAPER, full

# ---------------------------------------------------------------- colours

ROCKS = {  # dark, that of walls, light, and very light
    "red": [real("rock_face_03", c, lay="rock") for c in ("5a4335", "7f6250", "917260", "a48873")],
    "dark": [real("rock_face", c, lay="rock") for c in ("3b2e27", "534036", "655146", "7a6556")],
    "earth": [real("rock_face", c, lay="rock") for c in ("4f3a2e", "6b5140", "806350", "957a64")],
    "sand": [real("rock_face_03", c, lay="rock") for c in ("7a5f45", "9c7f5e", "b3956f", "c7ab84")],
    "grey": [real("rock_boulder_dry", c, lay="rock") for c in ("5a544d", "777068", "8b847a", "a39c90")],
}
GROUNDS = {  # what one walks on
    "red": real("red_laterite_soil_stones", "6b4a38"), "dark": real("brown_mud_dry", "54412f"), "earth": real("rocky_trail", "6f5a46"),
    "sand": real("gravelly_sand", "9a7a55"), "grey": real("gravel_floor", "7d746a"),
}
FENCE = [real("rough_wood", c, wide=0.8) for c in ("6f5d49", "5d4b3b", "7a6751", "50402f", "86725a")]
HEWN = real("rock_boulder_dry", "777068"), real("rock_boulder_dry", "8b847a")  # by a mason
CUT_ROCK = paint("2e211b", rough=1.0)  # seen from above, where the rock is cut
TIMBER, TIMBER_DARK, TIMBER_PALE = real("rough_wood", "75604c", wide=0.7), real("rough_wood", "53402f", wide=0.7), real("rough_wood", "927a5f", wide=0.7)
BOARDS = [real("rough_wood", c, wide=0.8) for c in ("7d674f", "6e573f", "8a7358", "604a36")]
RUST, RUST_DARK = real("rust_coarse_01", "7a4a2c"), real("Rust004", "4c2a1a")
TURQUOISE, TURQUOISE_DARK = real("worn_metal_turquoise", wide=1.3), real("worn_metal_teal", wide=1.3)
OCHRE, SUNSET, BRICK = real("painted_wood_ochre"), real("painted_wood_orange"), real("painted_wood_brick")
ENAMEL = real("used_metal_cream", wide=1.4)  # signs of sheet metal
RAIL = real("Metal038", "8d8780", rough=0.34)
YELLOW, BLACK = real("used_metal_yellow", wide=1.4), real("Metal028", "232326", rough=0.5, metal=0.4)
FLAME = paint("ffc25e", glow=9.0)
WINDOW = paint("ffb85a", glow=1.3)
WATER = paint("24302b", rough=0.02, coat=1.0)
GREEN, SPINES = real("plastered_wall_04", "65784a", rough=0.62, wide=0.8), paint("cbbb92", rough=0.75)
FRAMES = real("painted_wood_cream", wide=1.2)  # of windows
CLOTH = [real("rough_linen", c, rough=0.95) for c in ("cdc1a8", "7c2f27", "3f6d68", "a9813c")]  # cream, red, blue-green, ochre
FELT = ("5b4331", "8d7350", "35302c", "a08f74")  # hats
BONE, FOSSIL = real("sandstone_cracks", "cdbd9c", rough=0.75, wide=0.6), real("rock_surface", "7d6a53", rough=0.55, wide=0.35)
NUGGET = real("Metal048C", "e2b45c", rough=0.34, lay="rock")
CRYSTALS = {  # the stone, and the light of the lamps before it
    "turquoise": (real("Ice004", "a9cdc6", rough=0.05, wide=0.6, coat=1.0), (0.62, 1.0, 0.93)),
    "violet": (real("Ice004", "b6a2d4", rough=0.05, wide=0.6, coat=1.0), (0.90, 0.80, 1.0)),
    "amber": (real("Ice004", "d3b183", rough=0.05, wide=0.6, coat=1.0), (1.0, 0.82, 0.56)),
}
LAMPLIGHT = (1.0, 0.80, 0.56)


# ---------------------------------------------------------------- helpers for shapes


def faceted(mesh: Mesh) -> Mesh:
    """With edges that can be seen, as on stone that was split."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    return v[f].reshape(-1, 3), np.arange(3 * len(f)).reshape(-1, 3)


def spike(radius: float, long: float, sides: int = 6) -> Mesh:
    """A crystal that stands on z = 0."""
    tip = min(0.45 * long, 2.2 * radius)
    straight = long - tip
    v = np.vstack([cylinder(radius * 0.92, straight / 2, (0, 0, straight / 2), sides, radius)[0][: 2 * sides], [(0.12 * radius, 0, long)], [(0, 0, 0)]])
    faces = []
    for j in range(sides):
        k = (j + 1) % sides
        faces += [[j, k, sides + k], [j, sides + k, sides + j], [sides + j, sides + k, 2 * sides], [2 * sides + 1, k, j]]
    return v, np.array(faces)


def stone(seed: int, size: Sequence[float], at=(0, 0, 0)) -> Mesh:
    """A boulder that lies on the floor."""
    rng = np.random.default_rng(seed)
    v, f = ellipsoid((1, 1, 1), rings=5, sides=8)
    v = v * rng.uniform(0.80, 1.12, (len(v), 1))
    v[:, 2] = np.maximum(v[:, 2], -0.55) + 0.55
    v = v * np.asarray(size) * (1, 1, 1 / 1.55)
    return faceted(moved((v, f), at, rng.uniform(0, math.tau)))


def boards(x0, x1, z0, z1, y0, y1, wide=0.16, seed=0, shades=BOARDS, lying=False, ragged=0.0) -> Model:
    """A wall of boards that stand, or lie on top of each other."""
    rng = np.random.default_rng(seed)
    a, b = (z0, z1) if lying else (x0, x1)
    count = max(1, round((b - a) / wide))
    lines = np.linspace(a, b, count + 1)
    found: Model = []
    for i, (p, q) in enumerate(zip(lines, lines[1:])):
        out = rng.uniform(0, 0.006)
        low, high = rng.uniform(0, ragged, 2) if ragged else (0.0, 0.0)
        if lying:
            mesh = _slab(x0 + low, x1 - high, y0, y1 + out, p + 0.002, q - 0.002)
        else:
            mesh = _slab(p + 0.002, q - 0.002, y0, y1 + out, z0 + low, z1 - high)
        found.append(Part(mesh, shades[rng.integers(len(shades))]))
    return found


def _filled(outline: np.ndarray) -> np.ndarray:
    """Triangles that fill an outline, which runs counter-clockwise and may have dents."""
    p, left, found = np.asarray(outline, dtype=float), list(range(len(outline))), []

    def cross(a, b, c):
        return (b[0] - a[0]) * (c[..., 1] - a[1]) - (b[1] - a[1]) * (c[..., 0] - a[0])

    while len(left) > 3:
        for k in range(len(left)):
            a, b, c = left[k - 1], left[k], left[(k + 1) % len(left)]
            if cross(p[a], p[b], p[c]) <= 1e-10:
                continue
            rest = p[[i for i in left if i not in (a, b, c)]]
            if not ((cross(p[a], p[b], rest) >= 0) & (cross(p[b], p[c], rest) >= 0) & (cross(p[c], p[a], rest) >= 0)).any():
                found.append((a, b, c))
                left.pop(k)
                break
        else:
            break
    return np.array([*found, tuple(left[:3])])


def _parted(mesh: Mesh, high: float) -> tuple[Mesh | None, Mesh | None]:
    """What of a mesh is below a height and what is above it. The lower part gets a flat top."""
    if isinstance(mesh, Skin):
        return split(mesh, high)
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    up = v[:, 2] - high
    up[np.abs(up) < 1e-7] = 0.0
    sides = up[f]
    under, over = (sides <= 0).all(axis=1), (sides >= 0).all(axis=1)
    if under.all():
        return mesh, None
    if over.all():
        return None, mesh
    shapes = apart(mesh)
    if len(shapes) > 1:
        halves = [_parted(shape, high) for shape in shapes]
        return tuple(join(*some) if (some := [h[k] for h in halves if h[k] is not None]) else None for k in (0, 1))
    same = np.arange(len(v))
    if len(v) >= 3 * len(f):  # every triangle has corners of its own, see `faceted`
        _, first, which = np.unique(np.round(v, 5), axis=0, return_index=True, return_inverse=True)
        same = first[which.ravel()]
    points, number = [*v], {}
    halves: dict[bool, list] = {False: [*map(tuple, f[under])], True: [*map(tuple, f[over & ~under])]}
    after: dict[int, int] = {}
    for face in f[~under & ~over]:
        corners: dict[bool, list[int]] = {False: [], True: []}
        cut = []
        for k in range(3):
            i, j = int(face[k]), int(face[(k + 1) % 3])
            if up[i] <= 0:
                corners[False].append(i)
            if up[i] >= 0:
                corners[True].append(i)
            if up[i] == 0:
                cut.append((int(same[i]), None))
            if up[i] * up[j] < 0:
                key = tuple(sorted((int(same[i]), int(same[j]))))
                if key not in number:
                    number[key] = len(points)
                    points.append(v[i] + (v[j] - v[i]) * up[i] / (up[i] - up[j]))
                corners[False].append(number[key])
                corners[True].append(number[key])
                cut.append((number[key], bool(up[i] < 0)))
        for above, line in corners.items():
            halves[above] += [(line[0], line[k], line[k + 1]) for k in range(1, len(line) - 1)]
        if len(cut) == 2:  # the lid runs from where this triangle comes down to where it goes up
            (a, a_rises), (b, b_rises) = cut
            a_rises = not b_rises if a_rises is None else a_rises
            after.update({b: a} if a_rises else {a: b})
    points = np.array(points)
    while after:
        start = at = next(iter(after))
        loop = []
        while at in after:
            loop.append(at)
            at = after.pop(at)
        if at == start and len(loop) > 2:
            middle = len(points)
            points = np.vstack([points, points[loop].mean(axis=0)])
            halves[False] += [(middle, a, b) for a, b in zip(loop, loop[1:] + loop[:1])]
    return tuple((points, np.array(faces)) if faces else None for faces in halves.values())


def tall(piece: Piece) -> Piece:
    """The same piece, ready to be drawn, and what is higher than CUT is not in the way of cameras
    that look into the house from outside."""
    low, high = [], list(piece.high)
    for mesh, colour in piece.model:
        for half, model in zip(_parted(mesh, CUT), (low, high)):
            if half is not None:
                model.append(Part(half, colour))
    return replace(piece, model=merged(low), high=merged(high))


# ---------------------------------------------------------------- letters

_T, _S = 0.17, 0.12  # how thick upright strokes and feet are


def _bar(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _bow(cx, cy, rx, ry, start, end, count, thick=0.16, thin=0.12):
    a = np.radians(np.linspace(start, end, count + 1))
    out = [(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in a]
    into = [(cx + (rx - thick) * math.cos(t), cy + (ry - thin) * math.sin(t)) for t in a]
    return [[out[i], out[i + 1], into[i + 1], into[i]] for i in range(count)]


def _feet(*spans, top=False):
    return [_bar(x0, 1 - _S if top else 0, x1, 1 if top else _S) for x0, x1 in spans]


# Letters as they were cut in wood for posters: how wide each one is, and its strokes, for a height of 1.
_LETTERS = {
    " ": (0.36, []),
    "A": (0.80, [[(0.08, 0), (0.20, 0), (0.43, 1), (0.34, 1)], [(0.53, 0), (0.72, 0), (0.49, 1), (0.34, 1)], _bar(0.22, 0.28, 0.60, 0.39), *_feet((0, 0.29), (0.44, 0.80))]),
    "B": (0.70, [_bar(0.10, 0, 0.27, 1), *_bow(0.30, 0.745, 0.31, 0.255, -90, 90, 7, 0.15, 0.11), *_bow(0.30, 0.265, 0.37, 0.265, -90, 90, 7), *_feet((0, 0.32)), *_feet((0, 0.32), top=True), _bar(0.25, 0.45, 0.32, 0.56)]),
    "C": (0.70, [*_bow(0.37, 0.5, 0.35, 0.5, 48, 312, 12), _bar(0.55, 0.68, 0.67, 0.98), _bar(0.55, 0.04, 0.64, 0.30)]),
    "D": (0.76, [_bar(0.10, 0, 0.27, 1), *_bow(0.30, 0.5, 0.43, 0.5, -90, 90, 9), *_feet((0, 0.32)), *_feet((0, 0.32), top=True)]),
    "E": (0.64, [_bar(0.10, 0, 0.27, 1), *_feet((0, 0.62)), *_feet((0, 0.60), top=True), _bar(0.49, 0.70, 0.60, 1), _bar(0.51, 0, 0.62, 0.30), _bar(0.27, 0.45, 0.46, 0.56), _bar(0.39, 0.37, 0.47, 0.64)]),
    "F": (0.60, [_bar(0.10, 0, 0.27, 1), *_feet((0, 0.38)), *_feet((0, 0.58), top=True), _bar(0.47, 0.70, 0.58, 1), _bar(0.27, 0.45, 0.45, 0.56), _bar(0.38, 0.37, 0.46, 0.64)]),
    "G": (0.76, [*_bow(0.37, 0.5, 0.35, 0.5, 48, 320, 12), _bar(0.55, 0.68, 0.67, 0.98), _bar(0.46, 0.36, 0.76, 0.47), _bar(0.55, 0.04, 0.70, 0.47)]),
    "H": (0.78, [_bar(0.09, 0, 0.26, 1), _bar(0.52, 0, 0.69, 1), _bar(0.26, 0.44, 0.52, 0.56), *_feet((0, 0.34), (0.44, 0.78)), *_feet((0, 0.34), (0.44, 0.78), top=True)]),
    "I": (0.46, [_bar(0.145, 0, 0.315, 1), *_feet((0.03, 0.43)), *_feet((0.03, 0.43), top=True)]),
    "K": (0.78, [_bar(0.10, 0, 0.27, 1), [(0.25, 0.38), (0.37, 0.47), (0.66, 1), (0.52, 1)], [(0.33, 0.55), (0.54, 0), (0.74, 0), (0.45, 0.62)], *_feet((0, 0.36), (0.46, 0.78)), *_feet((0, 0.36), (0.43, 0.74), top=True)]),
    "L": (0.62, [_bar(0.10, 0, 0.27, 1), *_feet((0, 0.60)), *_feet((0, 0.37), top=True), _bar(0.49, 0, 0.60, 0.32)]),
    "M": (0.94, [_bar(0.09, 0, 0.20, 1), _bar(0.67, 0, 0.84, 1), [(0.41, 0), (0.51, 0), (0.26, 1), (0.09, 1)], [(0.41, 0), (0.51, 0), (0.84, 1), (0.70, 1)], *_feet((0, 0.30), (0.57, 0.94)), *_feet((0, 0.26), (0.68, 0.94), top=True)]),
    "N": (0.78, [_bar(0.09, 0, 0.20, 1), _bar(0.57, 0, 0.68, 1), [(0.51, 0), (0.68, 0), (0.27, 1), (0.09, 1)], *_feet((0, 0.30)), *_feet((0, 0.27), (0.47, 0.78), top=True)]),
    "O": (0.74, _bow(0.37, 0.5, 0.36, 0.5, 0, 360, 18, 0.17)),
    "P": (0.68, [_bar(0.10, 0, 0.27, 1), *_bow(0.30, 0.72, 0.36, 0.28, -90, 90, 7), *_feet((0, 0.38)), *_feet((0, 0.32), top=True), _bar(0.25, 0.44, 0.32, 0.56)]),
    "R": (0.76, [_bar(0.10, 0, 0.27, 1), *_bow(0.30, 0.73, 0.35, 0.27, -90, 90, 7), [(0.30, 0.48), (0.53, 0), (0.71, 0), (0.46, 0.48)], *_feet((0, 0.36), (0.49, 0.76)), *_feet((0, 0.32), top=True), _bar(0.25, 0.46, 0.32, 0.58)]),
    "S": (0.64, [*_bow(0.32, 0.735, 0.29, 0.265, 25, 270, 9, 0.15), *_bow(0.32, 0.265, 0.30, 0.265, -155, 90, 9, 0.15), _bar(0.49, 0.70, 0.59, 0.98), _bar(0.04, 0.02, 0.14, 0.30)]),
    "T": (0.68, [_bar(0.255, 0, 0.425, 1), *_feet((0.13, 0.55)), *_feet((0.02, 0.66), top=True), _bar(0.02, 0.68, 0.13, 1), _bar(0.55, 0.68, 0.66, 1)]),
    "U": (0.76, [_bar(0.09, 0.32, 0.26, 1), _bar(0.55, 0.32, 0.66, 1), *_bow(0.375, 0.33, 0.285, 0.33, 180, 360, 9, 0.15), *_feet((0, 0.34), (0.46, 0.76), top=True)]),
    "V": (0.76, [[(0.33, 0), (0.44, 0), (0.24, 1), (0.06, 1)], [(0.33, 0), (0.44, 0), (0.69, 1), (0.59, 1)], *_feet((0, 0.32), (0.47, 0.76), top=True)]),
    "W": (1.06, [[(0.25, 0), (0.36, 0), (0.23, 1), (0.06, 1)], [(0.25, 0), (0.36, 0), (0.56, 1), (0.47, 1)], [(0.67, 0), (0.78, 0), (0.62, 1), (0.45, 1)], [(0.67, 0), (0.78, 0), (0.98, 1), (0.89, 1)], *_feet((0, 0.31), (0.78, 1.06), top=True)]),
    "X": (0.76, [[(0.51, 0), (0.71, 0), (0.25, 1), (0.05, 1)], [(0.07, 0), (0.18, 0), (0.67, 1), (0.56, 1)], *_feet((0, 0.28), (0.44, 0.76)), *_feet((0, 0.32), (0.48, 0.74), top=True)]),
    "Y": (0.76, [[(0.30, 0.40), (0.46, 0.44), (0.23, 1), (0.05, 1)], [(0.33, 0.40), (0.46, 0.40), (0.70, 1), (0.59, 1)], _bar(0.295, 0, 0.465, 0.46), *_feet((0.16, 0.60)), *_feet((0, 0.31), (0.48, 0.76), top=True)]),
    "0": (0.66, _bow(0.33, 0.5, 0.31, 0.5, 0, 360, 16, 0.16)),
    "2": (0.62, [*_bow(0.30, 0.71, 0.28, 0.29, -30, 170, 8, 0.15), [(0.03, 0.0), (0.24, 0.10), (0.55, 0.55), (0.40, 0.62)], *_feet((0.03, 0.60)), _bar(0.49, 0, 0.60, 0.30)]),
    "5": (0.62, [_bar(0.10, 0.86, 0.55, 1), _bar(0.10, 0.50, 0.21, 1), *_bow(0.29, 0.32, 0.30, 0.33, -150, 125, 10, 0.15)]),
    "$": (0.66, [*_bow(0.33, 0.715, 0.27, 0.225, 25, 270, 9, 0.14, 0.11), *_bow(0.33, 0.285, 0.28, 0.225, -155, 90, 9, 0.14, 0.11), _bar(0.29, -0.06, 0.37, 1.06)]),
    "!": (0.32, [[(0.12, 0.30), (0.20, 0.30), (0.25, 1), (0.07, 1)], _bar(0.09, 0, 0.23, 0.15)]),
}


def writing(words: str, high: float, at=(0, 0, 0), arch: float = 0.0, bent: float = 0.0) -> Mesh:
    """Flat letters that look along +y, with the middle of their lower edge at a point. `arch` lifts
    the middle of a line over its ends, and `bent` lays it around something round of that radius."""
    space = 0.07
    long = sum(_LETTERS[c][0] + space for c in words) - space
    points, faces, x = [], [], 0.0
    for c in words:
        wide, strokes = _LETTERS[c]
        lift = arch * (1 - (2 * (x + wide / 2) / long - 1) ** 2)
        for quad in strokes:
            n = len(points)
            points += [(-(x + u - long / 2) * high, 0.0, v * high + lift) for u, v in quad]
            faces += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
        x += wide + space
    v = np.array(points)
    if bent:
        turn = v[:, 0] / bent
        v = np.column_stack([bent * np.sin(turn), bent * np.cos(turn), v[:, 2]])
    return v + np.asarray(at, dtype=float), np.array(faces)


def wide_as(words: str, high: float) -> float:
    return high * (sum(_LETTERS[c][0] + 0.07 for c in words) - 0.07)


def sign(words: str, high: float, back: Paint = OCHRE, ink: Paint = CREAM, edge: Paint = TIMBER_DARK, at=(0, 0, 0), more=0.45, arch=0.0, thick=0.03) -> Model:
    """A board with letters, its back at y = 0 and its middle at a point."""
    w, h = wide_as(words, high) / 2 + more * high, high * (0.5 + 0.42) + arch / 2
    x, y, z = at
    model = [Part(rounded_block((w, thick / 2, h), 0.004, (x, y + thick / 2, z)), back)]
    lines = [((w, thick / 2 + 0.006, 0.014), (0, h)), ((w, thick / 2 + 0.006, 0.014), (0, -h)), ((0.014, thick / 2 + 0.006, h + 0.014), (w, 0)), ((0.014, thick / 2 + 0.006, h + 0.014), (-w, 0))]
    model.append(Part(join(*(block(half, (x + dx, y + thick / 2, z + dz)) for half, (dx, dz) in lines)), edge))
    model.append(Part(writing(words, high, (x, y + thick + 0.0015, z - high / 2 - arch / 2), arch), ink))
    return model


# ---------------------------------------------------------------- rock and floors


@cache
def cliff(path, solid=(), seed=0, shades="red", rough=0.13, low=0.0, close=(), step=0.27, high=WALL_HIGH + 0.02) -> Piece:
    """Rock in front of a wall, which is at y = 0. Its face follows a path, seen from above, that goes
    from the side of -x to that of +x. The rock may be up to `rough` behind the path, never in front of
    it, and its cracks a little more. `solid` has rectangles x0, x1, y0, y1, and `close` is where the
    path would go on behind walls."""
    rng = np.random.default_rng(seed)
    path = np.asarray(path, dtype=float)
    points, ways = [path[0]], []
    for a, b in zip(path, path[1:]):
        count = max(1, round(float(np.linalg.norm(b - a)) / step))
        points += [a + (b - a) * k / count for k in range(1, count + 1)]
    points = np.array(points)
    ways = np.diff(points, axis=0) / np.linalg.norm(np.diff(points, axis=0), axis=1)[:, None]
    out = np.vstack([ways[:1], ways[:-1] + ways[1:], ways[-1:]])
    out = np.column_stack([-out[:, 1], out[:, 0]]) / np.maximum(np.linalg.norm(out, axis=1), 0.35)[:, None]
    gone = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    rows = np.concatenate([np.linspace(low, CUT, max(2, round((CUT - low) / 0.21) + 1)), np.linspace(CUT, high, round((high - CUT) / 0.21) + 1)[1:]])
    cut = int(np.argmin(np.abs(rows - CUT)))
    ledge = rng.uniform(0, 1, len(rows))
    waves = [(rng.uniform(1.2, 3.4), rng.uniform(1.0, 3.0), rng.uniform(0, math.tau)) for _ in range(5)]
    grid = np.zeros((len(rows), len(points), 3))
    straight = np.concatenate([[0], np.linalg.norm(np.diff(ways, axis=0), axis=1) < 0.1, [0]])
    taper = np.minimum(1.0, np.minimum(gone, gone[-1] - gone) / 0.25)
    for j, z in enumerate(rows):
        soft = np.mean([np.sin(a * gone + b * z + c) for a, b, c in waves], axis=0) * 0.5 + 0.5
        back = rough * taper * np.clip(0.55 * soft + 0.30 * ledge[j] + 0.30 * rng.uniform(0, 1, len(points)) - 0.08, 0, 1)
        slide = rng.uniform(-0.3, 0.3, len(points)) * step * taper * straight
        along = np.vstack([ways[:1], ways])
        grid[j, :, :2] = points - out * back[:, None] + along * slide[:, None]
        grid[j, :, 2] = z + (0 if j in (0, cut, len(rows) - 1) else rng.uniform(-0.05, 0.05, len(points)))
    colour = ROCKS[shades][1]
    wide = wide_of(colour)
    normals = normals_of(grid)
    uv = np.dstack([np.broadcast_to(0.37 * seed - gone / wide[0], grid.shape[:2]), 0.23 * seed + grid[..., 2] / wide[1]])
    lower, upper = ([Part(sheet(grid[part], normals[part], uv[part]), colour)] for part in (slice(None, cut + 1), slice(cut, None)))
    inner = grid[cut, :, :2] - SINKS * taper[:, None] * normals[cut, :, :2]  # so that it stays behind the deepest cracks
    edge = np.vstack([inner, np.asarray(close, dtype=float).reshape(-1, 2)])[::-1]
    lid = _filled(edge)
    lower.append(Part((np.column_stack([edge, np.full(len(edge), CUT)]), lid), CUT_ROCK))
    solids = [_solid(x0, x1, y0, y1, 0, WALL_HIGH) for x0, x1, y0, y1 in solid]
    size = path.max(axis=0) - path.min(axis=0)
    return Piece("rock", merged(lower), solids, float(size[0]), float(size[1]), high=merged(upper))


def facing(wide: float, deep: float, seed: int, shades="red", rough=0.12, low=0.0, on=0) -> Piece:
    """Rock along a piece of wall. With `on` it does not go back to the wall at its end towards +x or -x,
    but goes on a little, for there is more rock beside it."""
    w = wide / 2
    left, right = (((s * w, 0.0), (s * (w - 0.04), 0.45 * deep), (s * (w - 0.22), deep)) if on != s else ((s * (w + 0.10), deep - 0.05), (s * (w - 0.22), deep)) for s in (-1, 1))
    solid = ((-w + 0.05, w - 0.05, 0.0, deep - 0.06),) if low >= 0 else ()
    return cliff((*left, *right[::-1]), solid, seed, shades, rough, low, close=((on * (w + 0.10), 0.0),) if on else ())


@cache
def lagging(seed: int = 0, wide: float = 1.40) -> Piece:
    """Boards that hold the rock over a doorway."""
    rough_ = boards(-wide / 2, wide / 2, 2.185, WALL_HIGH + 0.01, 0.0, 0.032, 0.145, seed, [*BOARDS, TIMBER_DARK], lying=True, ragged=0.03)
    return Piece("lagging", [], [], wide, 0.05, high=merged(rough_))


@cache
def ground(x0, x1, y0, y1, seed=0, shades="red", step=0.40, rise=0.007) -> Piece:
    """Trodden earth over a floor. It is only seen."""
    rng = np.random.default_rng(seed)
    nx, ny = max(2, round((x1 - x0) / step)), max(2, round((y1 - y0) / step))
    x, y = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1), indexing="ij")
    z = rng.uniform(0.002, rise, x.shape)
    x[1:-1] += rng.uniform(-0.28, 0.28, x[1:-1].shape) * step
    y[:, 1:-1] += rng.uniform(-0.28, 0.28, y[:, 1:-1].shape) * step
    grid, colour = np.dstack([x, y, z]), GROUNDS[shades]
    uv = np.dstack([x, y]) / wide_of(colour) + 0.37 * seed
    return Piece("ground", [Part(sheet(grid, normals_of(grid), uv), colour)], [], x1 - x0, y1 - y0)


@cache
def roof(x0, x1, y0, y1, seed=0, shades="dark", hang=0.28, arch=0.0, step=0.55) -> Piece:
    """Rock over a room. With `arch` it comes down so far at the sides of y."""
    rng = np.random.default_rng(seed)
    nx, ny = max(2, round((x1 - x0) / step)), max(2, round((y1 - y0) / step))
    x, y = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1), indexing="ij")
    away = np.abs(2 * (y - y0) / (y1 - y0) - 1)
    drop = rng.uniform(0, hang - 0.05, x.shape)
    drop[[0, -1]] = 0.4 * hang  # the same as that of the room beside it
    z = WALL_HIGH - 0.005 - SINKS - drop - arch * away**2  # below the ceiling even where it sinks in
    x[1:-1] += rng.uniform(-0.25, 0.25, x[1:-1].shape) * step
    y[:, 1:-1] += rng.uniform(-0.25, 0.25, y[:, 1:-1].shape) * step
    grid, colour = np.dstack([x, y, z]), ROCKS[shades][1]
    uv = np.dstack([-x, y]) / wide_of(colour) + 0.37 * seed
    return Piece("roof", [], [], x1 - x0, y1 - y0, high=[Part(sheet(grid, normals_of(grid, True), uv, True), colour)])


@cache
def pebbles(x0, x1, y0, y1, seed, count=16, shades="red", most=0.05) -> Piece:
    """Loose stones on the floor, along walls and beside rails. They are only seen."""
    rng = np.random.default_rng(seed)
    found: dict[int, list[Mesh]] = {}
    for i in range(count):
        r = rng.uniform(0.35, 1.0) * most
        mesh = stone(1000 * seed + i, (r, r * rng.uniform(0.6, 1.0), r * rng.uniform(0.6, 1.0)), (rng.uniform(x0, x1), rng.uniform(y0, y1), 0.0))
        found.setdefault(int(rng.integers(1, 4)), []).append(mesh)
    return Piece("pebbles", [Part(join(*m), ROCKS[shades][k]) for k, m in found.items()], [], x1 - x0, y1 - y0)


@cache
def crystals(seed: int, kind="turquoise", size=0.30, count=7, strength=0.0, solid=False, at=(0.0, 0.0, 0.0), roll=0.0) -> Piece:
    """A bunch of crystals that grows out of the rock, with a small lamp before it if it has `strength`.
    `roll` tips it over towards the room."""
    rng, more = np.random.default_rng(seed), np.random.default_rng([seed, 1])
    colour, light = CRYSTALS[kind]
    found = []
    for k in range(count):
        a, far = k * 2.4 + rng.uniform(-0.3, 0.3), 0.30 * size * math.sqrt(k / count)
        long = size * rng.uniform(0.75, 1.0) * (1 - 0.55 * k / count)
        found.append(moved(spike(0.095 * size * rng.uniform(0.8, 1.25), long), (far * math.cos(a), far * math.sin(a), -0.04 * size), a, 0.75 * (k / count) + rng.uniform(-0.08, 0.08)))
    for k in range(5 * count):  # small ones between and around them
        a, far = more.uniform(0, math.tau), size * more.uniform(0.10, 0.44)
        long = size * more.uniform(0.10, 0.34) * (1.25 - 1.6 * far / size)
        found.append(moved(spike(more.uniform(0.20, 0.34) * long, long), (far * math.cos(a), far * math.sin(a), -0.03 * size), a, 1.5 * far / size + more.uniform(-0.25, 0.25)))
    model = [Part(faceted(moved(mesh, at, 0, 0, roll)), colour) for mesh in found]
    bed = stone(seed, (0.50 * size, 0.46 * size, 0.17 * size))
    model.append(Part(moved(moved(bed, (0, 0, -0.10 * size)), at, 0, 0, roll), ROCKS["grey"][1]))
    glows = ()
    if strength:
        lens = np.asarray(at) + ((0.10 * size, 0.58 * size, -0.46 * size) if roll else (0.15 * size, 0.85 * size, 0.10))
        to = np.asarray(at) + ((0, 0.20 * size, 0) if roll else (0, 0, 0.35 * size)) - lens
        to /= np.linalg.norm(to)
        r, back = 0.020 + 0.034 * size, lens - to * (0.05 + 0.08 * size)
        foot = np.array([lens[0], at[1] - 0.04, lens[2] - 0.10]) if roll else np.array([*back[:2], at[2]])
        model.append(Part(join(tube([back, lens], [0.82 * r, r], 24), tube([foot, back], 0.35 * r, 10)), BLACK))
        model.append(Part(tube([lens - 0.002 * to, lens + 0.003 * to], 0.86 * r, 24), paint("%02x%02x%02x" % tuple(round(255 * c**0.45) for c in light), glow=7.0)))
        glows = (Glow(tuple(lens + (0.05 + r) * to), 0.045, light, 45000 * strength),)
    r = 0.30 * size
    solids = [_solid(at[0] - r, at[0] + r, at[1] - r, at[1] + r, at[2], at[2] + 0.8 * size)] if solid else []
    return tall(Piece("crystals", merged(model), solids, size, size, (), glows))


# ---------------------------------------------------------------- light


def lamp_model(at, scale: float = 1.0) -> Model:
    """A miner's lamp that hangs by its ring. `at` is the middle of its flame."""
    x, y, z = at
    s = scale
    body = placed(scan("Lantern_01", (None, None, 0.29 * s), back=False, only="Lantern_01"), (x, y, z - 0.106 * s))
    flame = turned([(0.0, -0.020 * s), (0.007 * s, -0.014 * s), (0.0095 * s, -0.004 * s), (0.007 * s, 0.010 * s), (0.003 * s, 0.024 * s), (0.0, 0.034 * s)], 12)
    return [*body, Part(moved(flame, (x, y, z)), FLAME)]


def lamplight(at, strength: float = 1.0, colour=LAMPLIGHT) -> Glow:
    return Glow(tuple(at), 0.045, colour, 85000 * strength)


@cache
def hanging_lamp(high=2.05, strength=1.0, rope=WALL_HIGH) -> Piece:
    model = lamp_model((0, 0, high), 1.25)
    model.append(Part(cylinder(0.005, (rope - high - 0.22) / 2, (0, 0, (rope + high + 0.22) / 2), 6), DARK))
    return Piece("lamp", [], [], 0.2, 0.2, (), (lamplight((0, 0, high), strength),), high=merged(model))


@cache
def lamp_post(strength=1.0, high=1.92) -> Piece:
    """A post with an arm, from which a lamp hangs."""
    y = 0.12
    post = [beam((0, y, 0), (0.02, y, high + 0.20), 0.09), beam((0.02, y, high + 0.10), (0.02, y + 0.36, high + 0.17), 0.055), beam((0.02, y, high - 0.22), (0.02, y + 0.24, high + 0.12), 0.040)]
    stones = [stone(60 + k, (0.10, 0.08, 0.10), (0.12 * math.cos(a), y + 0.10 * math.sin(a), 0)) for k, a in enumerate((0.3, 1.7, 3.0, 4.4, 5.5))]
    lamp = lamp_model((0.02, y + 0.32, high - 0.06), 1.15)
    model = [Part(join(*post), TIMBER_DARK), Part(join(*stones), ROCKS["red"][1]), *lamp]
    solids = [_solid(-0.05, 0.07, y - 0.05, y + 0.05, 0, high + 0.2), _solid(-0.15, 0.15, max(0, y - 0.13), y + 0.13, 0, 0.09)]
    return tall(Piece("lamp post", model, solids, 0.3, 0.3, (), (lamplight((0.02, y + 0.32, high - 0.06), strength),)))


@cache
def bulbs(long: float, seed=0, high=2.45, sag=0.30, flags=False) -> Piece:
    """A line with coloured bulbs across a place, some of them broken, or with little flags."""
    rng = np.random.default_rng(seed)
    x = np.linspace(-long / 2, long / 2, 21)
    z = high - sag * (1 - (2 * x / long) ** 2)
    model: Model = [Part(tube(np.column_stack([x, 0 * x, z]), 0.006, 5), DARK)]
    colours = [paint("ffa04a", glow=1.1), paint("ff7a34", glow=1.0), paint("ffc777", glow=1.1), paint("ffb060", glow=1.0)]
    for i, at in enumerate(np.linspace(-long / 2 + 0.2, long / 2 - 0.2, max(3, round(long / (0.26 if flags else 0.34))))):
        down = float(np.interp(at, x, z))
        if flags:
            colour = CLOTH[i % 4]
            model.append(Part(moved(upright([(-0.09, 0.0), (0.0, -0.20), (0.09, 0.0)], 0.002), (at, 0, down)), colour))
        else:
            colour = paint("d8d2c4", rough=0.02, clear=0.92) if rng.random() < 0.2 else colours[i % 4]
            model += [Part(moved(turned([(0.0, -0.040), (0.016, -0.036), (0.027, -0.022), (0.030, -0.005), (0.026, 0.013), (0.015, 0.030), (0.011, 0.040), (0.0, 0.040)], 18), (at, 0, down - 0.055)), colour), Part(cylinder(0.014, 0.014, (at, 0, down - 0.014), 8), DARK)]
    return Piece("line", [], [], long, 0.05, high=merged(model))


# ---------------------------------------------------------------- timber and rails


@cache
def portal(wide=1.72, high=2.12, seed=0, lamp=0.0, posts=True) -> Piece:
    """Two props and the beam that they carry, across a tunnel along y. `lamp` hangs beside its middle."""
    rng = np.random.default_rng(seed)
    x = wide / 2 + 0.08
    lean = rng.uniform(-0.03, 0.03, 4)
    props = [beam((s * (x + 0.03) + lean[0], 0, 0), (s * (x - 0.03), lean[1], high), 0.16) for s in (1, -1)]
    cap = [beam((-x - 0.28, lean[2], high + 0.10), (x + 0.28, lean[3], high + 0.09), 0.20, 0.18)]
    braces = [beam((s * (x - 0.02), 0, high - 0.36), (s * (x - 0.36), 0, high + 0.02), 0.09) for s in (1, -1)]
    wedges = [block((0.10, 0.10, 0.03), (s * x, 0, high + 0.22)) for s in (1, -1)]
    bands = [block((0.088, 0.088, 0.02), (s * (x + 0.028), 0, z)) for s in (1, -1) for z in (0.30, 1.75)]
    model = [Part(join(*(props if posts else []), *cap), TIMBER), Part(join(*braces, *wedges), TIMBER_DARK), Part(join(*bands), IRON)]
    glows = ()
    if lamp:
        at = (0.30, 0.0, high - 0.22)
        model += lamp_model(at, 1.15)
        glows = (lamplight(at, lamp),)
    solids = [_solid(s * x - 0.09, s * x + 0.09, -0.09, 0.09, 0, high) for s in (1, -1)] if posts else []
    return tall(Piece("portal", model, solids, wide, 0.2, (), glows))


GAUGE, RAIL_HIGH = 0.25, 0.022


@cache
def track(long: float, seed=0, over=False, bare=False) -> Piece:
    """Rails along x, sunk into the floor so that wheels roll over them. With `over` they cross a pit
    on beams, and there is nothing below that would carry a robot. `bare` leaves out all but the rails."""
    rng = np.random.default_rng(seed)
    x = long / 2
    rails = [block((x, 0.016, 0.004), (0, s * GAUGE, RAIL_HIGH - 0.004)) for s in (1, -1)]
    webs = [block((x, 0.006, 0.012), (0, s * GAUGE, 0.008)) for s in (1, -1)]
    count = round(long / 0.42)
    at = -x + (np.arange(count) + 0.5) * long / count
    deep = 0.05 if over else 0.004
    sleepers = [moved(block((0.075, 0.44 + rng.uniform(-0.03, 0.03), deep), (0, 0, 0.008 - deep)), (a, 0, 0), rng.uniform(-0.05, 0.05)) for a in at]
    model = [Part(join(*rails), RAIL), Part(join(*webs), RUST_DARK)]
    if not bare:
        model.append(Part(join(*sleepers), TIMBER_DARK))
    if over:
        girders = [block((x + 0.05, 0.06, 0.08), (0, s * GAUGE, -0.17)) for s in (1, -1)]
        for a in (-x * 0.36, x * 0.36):
            girders += [beam((a, s * 0.30, -0.24), (a, s * 0.62, -2.2), 0.10) for s in (1, -1)]
            girders += [beam((a, -s * 0.36, -0.55), (a, s * 0.52, -1.45), 0.06) for s in (1, -1)]
            girders.append(beam((a, -0.42, -0.26), (a, 0.42, -0.26), 0.10))
        girders += [beam((-x * 0.36, s * 0.42, -0.5), (x * 0.36, s * 0.52, -1.5), 0.06) for s in (1, -1)]
        model.append(Part(join(*girders), TIMBER))
    elif not bare:
        gravel: list[list[Mesh]] = [[], []]
        for k in range(round(long * 9)):
            r = rng.uniform(0.010, 0.026)
            y = rng.choice([-1, 1]) * rng.uniform(0.33, 0.58)
            gravel[k % 2].append(stone(int(rng.integers(1e6)), (r, r, 0.5 * r), (rng.uniform(-x, x), y, 0.0)))
        model += [Part(join(*g), ROCKS["grey"][k + 1]) for k, g in enumerate(gravel)]
    return Piece("track", merged(model), [], long, 1.0)


@cache
def buffer() -> Piece:
    """What stops a wagon at the end of its rails, which come from the side of +y."""
    posts = [beam((s * 0.30, 0.09, 0), (s * 0.30, 0.09, 0.52), 0.12) for s in (1, -1)]
    stays = [beam((s * 0.30, -0.22, 0.02), (s * 0.30, 0.06, 0.40), 0.08) for s in (1, -1)]
    bar = _slab(-0.42, 0.42, 0.10, 0.20, 0.30, 0.48, 0.01)
    stripes = [moved(block((0.035, 0.003, 0.088), (x, 0.202, 0.39)), (0, 0, 0)) for x in np.arange(-0.36, 0.40, 0.145)]
    model = [Part(join(*posts, *stays), TIMBER_DARK), Part(bar, YELLOW), Part(join(*stripes), BLACK)]
    return Piece("buffer", merged(model), [_solid(-0.40, 0.40, 0.02, 0.20, 0, 0.50)], 0.84, 0.3)


# ---------------------------------------------------------------- the painted sky and signs


def drawn(line, y: float = 0.0) -> Mesh:
    """A flat shape that looks along +y, given counter-clockwise as who looks at it sees it: how far to
    the right, and how high."""
    p = np.array([(-u, v) for u, v in line], dtype=float)[::-1]
    return np.column_stack([p[:, 0], np.full(len(p), y), p[:, 1]]), _filled(p)[:, ::-1]


def horse(size: float, at=(0, 0, 0)) -> Mesh:
    """The outline of a horse's head, which looks to the left of who sees it."""
    line = [(-0.30, 0.0), (0.34, 0.0), (0.30, 0.22), (0.22, 0.46), (0.10, 0.68), (0.02, 0.86), (0.02, 1.0), (-0.07, 0.90), (-0.16, 0.86), (-0.32, 0.66), (-0.50, 0.46), (-0.55, 0.36), (-0.50, 0.27), (-0.38, 0.27), (-0.24, 0.40), (-0.12, 0.42), (-0.16, 0.24)]
    v, f = drawn(line)
    return v * size + np.asarray(at, dtype=float), f


@cache
def palisade(wide: float, seed=0) -> Piece:
    """A fence of rough boards before a wall, higher than that and uneven against the sky. It fills the two
    centimetres that are free behind other pieces."""
    rng = np.random.default_rng([seed, 5])
    x = wide / 2
    steps = rng.uniform(0.11, 0.20, round(wide / 0.155))
    lines = -x + np.concatenate([[0.0], np.cumsum(steps)]) * wide / steps.sum()
    low, high, nails = [], [], []
    for a, b in zip(lines, lines[1:]):
        colour, out, gap = FENCE[rng.integers(len(FENCE))], rng.uniform(-0.007, 0.002), rng.uniform(0.001, 0.004)
        low.append(Part(_slab(a + gap, b - gap, -0.018, out, 0.0, 0.998), colour))
        high.append(Part(_slab(a + gap, b - gap, -0.018, out, 1.002, rng.uniform(2.61, 2.83)), colour))
        for px in (a + 0.028, b - 0.028):
            nails += [moved(cylinder(0.0045, 0.0015, sides=7), (px, 0.021, z + rng.uniform(-0.012, 0.012)), 0, 0, math.pi / 2) for z in (1.00, 2.30)]
    rails = [_slab(-x, x, -0.004, 0.020, z - 0.048, z + 0.048) for z in (1.00, 2.30)]  # the lower one hides where the boards are cut
    high += [Part(join(*rails), TIMBER_DARK), Part(join(*nails), RUST_DARK)]
    return Piece("fence", merged(low), [], wide, 0.03, high=merged(high))


@cache
def posters(count=3, seed=0) -> Piece:
    """WANTED: the horse."""
    rng = np.random.default_rng(seed)
    model: Model = []
    for k in range(count):
        page: Model = [
            Part(block((0.155, 0.002, 0.215), (0, 0.004, 0)), PAPER),
            Part(writing("WANTED", 0.066, (0, 0.0075, 0.120)), DARK),
            Part(join(horse(0.170, (0.0, 0.0075, -0.075)), block((0.115, 0.0005, 0.002), (0, 0.0075, 0.105)), block((0.115, 0.0005, 0.002), (0, 0.0075, -0.090))), DARK),
            Part(writing("$5000" if k % 2 == 0 else "$2500", 0.062, (0, 0.0075, -0.180)), BRICK),
        ]
        at = ((k - (count - 1) / 2) * 0.42 + rng.uniform(-0.03, 0.03), 0.0, 1.50 + rng.uniform(-0.10, 0.10))
        model += placed(page, at, 0, rng.uniform(-0.10, 0.10))
    return Piece("posters", [], [], 0.42 * count, 0.02, high=merged(model))


@cache
def hanging_sign(words: str, high=0.16, z=2.30, back=OCHRE, ink=TIMBER_DARK, arch=0.0, lean=0.0) -> Piece:
    """A sign on a wall."""
    model = placed(sign(words, high, back, ink, at=(0, 0, 0), arch=arch), (0, 0.0, z), 0, lean)
    return tall(Piece("sign", model, [], wide_as(words, high) + 0.2, 0.05))


@cache
def warning(words="DANGER", seed=0, on_rock=0.0) -> Piece:
    """A yellow sign on a post, with the horse on it. `on_rock` is how far rock reaches beyond the post, on which it is
    seen to hang then."""
    y, z = 0.05, 1.28
    model: Model = [Part(beam((0, y, 0), (0, y, 1.52), 0.06), TIMBER_DARK)]
    diamond = [(0.30, z), (0.0, z + 0.30), (-0.30, z), (0.0, z - 0.30)]
    inner = [(x * 0.88, z + (zz - z) * 0.88) for x, zz in diamond]
    model += [Part(moved(upright(diamond, 0.008), (0, y + 0.045, 0)), BLACK), Part(moved(upright(inner, 0.008), (0, y + 0.047, 0)), YELLOW)]
    model.append(Part(horse(0.27, (0.02, y + 0.057, z - 0.14)), BLACK))
    model += sign(words, 0.085, ENAMEL, BLACK, BLACK, at=(0, y + 0.032, z - 0.43), thick=0.006)
    bolts = [(0.0, z + 0.235), (0.0, z - 0.235), (0.235, z), (-0.235, z)]
    model.append(Part(join(*(moved(cylinder(0.011, 0.004, sides=6), (x, y + 0.057, h), 0, 0, math.pi / 2) for x, h in bolts)), RAIL))
    solids = [_solid(-0.035, 0.035, y - 0.035, y + 0.035, 0, 1.5), _solid(-0.28, 0.28, y + 0.03, y + 0.06, 0.78, 1.52)]
    return tall(Piece("warning", placed(model, (0, on_rock, 0)), solids, 0.6, 0.12))


# ---------------------------------------------------------------- on the main street


def _hat(at, felt: str, turn=0.3) -> Model:
    """A hat with a wide brim."""
    return placed(scan("fishermans_hat", (0.27, None, 0.105), back=False, tint=felt), at, turn)


def _mug(at, colour: Paint) -> Model:
    x, y, z = at
    side = turned([(0.0, 0.0), (0.034, 0.0), (0.037, 0.004), (0.037, 0.088), (0.034, 0.088), (0.033, 0.006), (0.0, 0.006)], 20)
    return [Part(join(moved(side, at), moved(ring(0.024, 0.0055, sides=16, around=7), (x + 0.044, y, z + 0.045), 0, 0, math.pi / 2)), colour)]


@cache
def _tiny_cactus(seed: int) -> tuple[Part, ...]:
    """In a pot of clay, for those who want to take one home."""
    found = _stem([(0, 0, 0.045), (0, 0, 0.09), (0, 0, 0.165)], [0.022, 0.029, 0.022], 9, seed)
    if seed % 2:
        found += _stem([(0.015, 0, 0.085), (0.040, 0, 0.092), (0.046, 0, 0.135)], [0.010, 0.012, 0.010], 8, seed + 1)
    return (*scan("planter_pot_clay", (0.086, 0.086, 0.062), back=False), Part(cylinder(0.035, 0.002, (0, 0, 0.052), 16), GROUNDS["earth"]), *merged(found))


def _little_cactus(at, seed=0) -> Model:
    return placed(list(_tiny_cactus(seed % 3)), at, 1.7 * seed)


def _window(cx, y, z0, z1, wide, frame: Paint = FRAMES, pane: Paint = WINDOW) -> Model:
    x0, x1 = cx - wide / 2, cx + wide / 2
    bars = [_slab(x0 - 0.04, x0, y, y + 0.03, z0 - 0.04, z1 + 0.04), _slab(x1, x1 + 0.04, y, y + 0.03, z0 - 0.04, z1 + 0.04)]
    bars += [_slab(x0, x1, y, y + 0.03, z1, z1 + 0.04), _slab(x0 - 0.06, x1 + 0.06, y, y + 0.055, z0 - 0.05, z0)]
    bars += [_slab(cx - 0.010, cx + 0.010, y, y + 0.020, z0, z1), _slab(x0, x1, y, y + 0.020, z0 + 0.58 * (z1 - z0) - 0.010, z0 + 0.58 * (z1 - z0) + 0.010)]
    return [Part(_slab(x0, x1, y, y + 0.006, z0, z1), pane), Part(join(*bars), frame)]


@cache
def saloon() -> Piece:
    """The front of a saloon. What one sees behind its doors and panes is a photograph."""
    x, y = 1.10, 0.10
    blues = [real("painted_wood_teal", c) for c in ("456f6a", "3b625e", "4f7b75", "34574f")]
    model = [*boards(-x, -0.47, 0, 2.08, 0.02, y, 0.155, 1, blues), *boards(0.47, x, 0, 2.08, 0.02, y, 0.155, 2, blues)]
    model += [*boards(-0.47, 0.47, 1.98, 2.08, 0.02, y, 1.0, 3, blues), *boards(-x, x, 2.08, 2.585, 0.02, y, 0.17, 4, blues, lying=True)]
    model.append(Part(_slab(-0.47, 0.47, 0.004, 0.012, 0, 1.98), real("saloon_inside", lay="fit")))
    frame = [_slab(s * 0.47 - 0.05, s * 0.47 + 0.05, y - 0.02, y + 0.03, 0, 2.0) for s in (1, -1)] + [_slab(-0.56, 0.56, y - 0.02, y + 0.04, 1.96, 2.06)]
    model.append(Part(join(*frame), FRAMES))
    leaf = [(0.0, 0.46), (0.42, 0.46), (0.42, 1.28), (0.32, 1.31), (0.18, 1.40), (0.0, 1.46)]
    for s in (1, -1):
        door = scaled(upright(leaf, 0.013), (-s, 1, 1))
        slats = [scaled(_slab(0.06, 0.36, 0.013, 0.022, z, z + 0.055), (-s, 1, 1)) for z in np.arange(0.54, 1.22, 0.085)]
        model += placed([Part(door, real("dark_wood", "4f3020")), Part(join(*slats), real("dark_wood", "6b442c"))], (s * 0.45, y + 0.02, 0), -s * 0.30)
        model += _window(s * 0.80, y, 0.98, 1.66, 0.36, pane=real("saloon_left" if s > 0 else "saloon_right", lay="fit"))
    planks = [_slab(-x, x, 0.12 + 0.118 * i, 0.12 + 0.118 * i + 0.113, 0.0, 0.055) for i in range(4)]
    model.append(Part(join(*planks), BOARDS[1]))
    tiles = [beam((tx, y, 2.10), (tx, 0.66, 1.94), 0.022, 0.196) for tx in np.linspace(-1.0, 1.0, 11)]
    model += [Part(join(*tiles[::2]), RUST), Part(join(*tiles[1::2]), RUST_DARK)]
    posts = [beam((s * 1.03, 0.56, 0), (s * 1.03, 0.56, 1.93), 0.075) for s in (1, -1)]
    posts += [beam((-x, 0.58, 1.91), (x, 0.58, 1.91), 0.06), *(beam((s * 1.03, 0.56, 1.62), (s * 0.78, 0.57, 1.90), 0.045) for s in (1, -1))]
    model.append(Part(join(*posts), TIMBER_DARK))
    model += sign("SALOON", 0.255, BRICK, CREAM, OCHRE, (0, y + 0.004, 2.335), 0.9)
    lamp = (-0.60, 0.42, 1.66)
    model += lamp_model(lamp, 1.1)
    model.append(Part(cylinder(0.004, 0.04, (lamp[0], lamp[1], 1.88), 6), DARK))
    solids = [_solid(-x, x, 0, 0.14, 0, WALL_HIGH), _solid(-x, x, 0.14, 0.60, 0, 0.055), _solid(-0.46, 0.46, 0.14, 0.24, 0.46, 1.44)]
    solids += [_solid(s * 1.03 - 0.04, s * 1.03 + 0.04, 0.52, 0.60, 0, 1.94) for s in (1, -1)]
    return tall(Piece("saloon", model, solids, 2 * x, 0.66, (), (lamplight(lamp, 1.0),)))


@cache
def gift_shop() -> Piece:
    """A stall with a striped awning, which sells what nobody needs."""
    x, front, h = 1.05, 0.92, 0.90
    model = [*boards(-x, x, 0.0, h - 0.04, front - 0.05, front - 0.02, 0.15, 5, [OCHRE, real("painted_wood_ochre", "9c7230"), real("painted_wood_yellow", "b08a45")])]
    model += [Part(_slab(-x - 0.03, x + 0.03, front - 0.42, front, h - 0.04, h, 0.008), TIMBER_PALE)]
    sides = [_slab(s * x - 0.02, s * x + 0.02, 0.0, front - 0.02, 0.0, h - 0.04) for s in (1, -1)]
    shelves = [_slab(-x, x, 0.0, 0.24, z, z + 0.025) for z in (0.98, 1.36, 1.74)] + [_slab(sx - 0.015, sx + 0.015, 0, 0.24, 0, 1.76) for sx in (-x, 0.0, x)]
    model.append(Part(join(*sides, *shelves), TIMBER_DARK))
    glaze = [paint(c, rough=0.10, coat=1.0) for c in ("c9bfa6", "27405a", "6d2a22")]
    for k, hx in enumerate((-0.80, -0.40, 0.30, 0.72)):
        model += _hat((hx, 0.145, 1.385 if k % 2 else 1.765), FELT[k], 0.3 + 0.5 * k)
    for k, hx in enumerate((-0.86, -0.72, -0.58, 0.16, 0.30, 0.44)):
        model += placed(_mug((0, 0, 0), glaze[k % 3]), (hx, 0.12, 1.005), 0.9 * k)
    for k, hx in enumerate((-0.36, -0.22, 0.62, 0.78, 0.92)):
        model += _little_cactus((hx, 0.12, 1.005), k)
    for k, hx in enumerate((-0.92, -0.58, 0.52, 0.94)):
        model += _little_cactus((hx, 0.12, 1.385 if k % 2 == 0 else 1.765), k + 5)
    model += awning(1.10, (0.04, 2.30), (1.06, 2.03), 0.13, CLOTH[:2], 11, TIMBER_DARK)
    posts = [beam((s * 1.06, front + 0.02, 0), (s * 1.06, front + 0.02, 2.04), 0.055) for s in (1, -1)]
    model.append(Part(join(*posts), TIMBER_DARK))
    model += placed(scan("CashRegister_01", (0.31, 0.30, 0.30), turn=180), (-0.81, front - 0.37, h))
    model += sign("GIFTS", 0.185, TURQUOISE, CREAM, TIMBER_DARK, (0, 0.03, 2.42), 0.7)
    lamp = (0.55, 0.55, 1.76)
    model += lamp_model(lamp, 1.0)
    model.append(Part(cylinder(0.004, 0.10, (lamp[0], lamp[1], 2.03), 6), DARK))
    solids = [_solid(-x - 0.03, x + 0.03, front - 0.42, front, h - 0.04, h), _solid(-x, x, front - 0.06, front - 0.02, 0, h - 0.04)]
    solids += [_solid(s * x - 0.02, s * x + 0.02, 0, front - 0.02, 0, h - 0.04) for s in (1, -1)]
    solids += [_solid(-x, x, 0, 0.24, 0.98, 1.95), _solid(-x, x, 0, 0.24, 0, 0.98), _solid(-0.97, -0.65, front - 0.37, front - 0.07, h, h + 0.30)]
    solids += [_solid(s * 1.06 - 0.03, s * 1.06 + 0.03, front - 0.01, front + 0.05, 0, 2.04) for s in (1, -1)]
    y = front - EDGE
    spots = (Spot((-0.36, y, h), "small"), Spot((0.10, y, h), "tiny"), Spot((0.62, y, h), "small"))
    return tall(Piece("gift shop", model, solids, 2.2, 1.1, spots, (lamplight(lamp, 0.8),)))


@cache
def ticket_booth() -> Piece:
    """The middle of its floor is at x = 0 and y = 0.52."""
    s, c = 0.50, 0.52
    reds = [real("painted_wood_orange", k) for k in ("a35a2b", "965024", "ad6734")]
    model: Model = []
    for yaw in (0, math.pi / 2, math.pi, -math.pi / 2):
        holes = yaw == 0
        side = boards(-s, s, 0.0, 0.98 if holes else 2.0, s - 0.03, s, 0.143, 7, reds)
        if holes:
            side += [*boards(-s, -0.31, 0.98, 2.0, s - 0.03, s, 0.143, 8, reds), *boards(0.31, s, 0.98, 2.0, s - 0.03, s, 0.143, 9, reds), *boards(-0.31, 0.31, 1.62, 2.0, s - 0.03, s, 0.143, 10, reds)]
        model += placed(side, (0, c, 0), yaw)
    inside = [_slab(-0.31, 0.31, c + s - 0.20, c + s - 0.19, 0.98, 1.62)]
    model.append(Part(join(*inside), real("wood_planks_dirt", "7d5a38", glow=0.12)))
    posts = [_slab(sx * s - 0.035, sx * s + 0.035, c + sy * s - 0.035, c + sy * s + 0.035, 0, 2.02) for sx in (1, -1) for sy in (1, -1)]
    trims = [_slab(-0.36, 0.36, c + s - 0.02, c + s + 0.16, 0.945, 0.975), _slab(-0.35, 0.35, c + s, c + s + 0.02, 1.62, 1.67), *(_slab(q * 0.33 - 0.02, q * 0.33 + 0.02, c + s, c + s + 0.02, 0.98, 1.64) for q in (1, -1))]
    model.append(Part(join(*posts, *trims), FRAMES))
    bars = [cylinder(0.006, 0.32, (bx, c + s - 0.012, 1.30), 8) for bx in np.linspace(-0.24, 0.24, 6)]
    model.append(Part(join(*bars), IRON))
    top = moved(cylinder(0.90, 0.13, sides=4, top_radius=0.16), (0, c, 2.19), math.pi / 4)
    knob = [cylinder(0.17, 0.02, (0, c, 2.34), 14), ellipsoid((0.07, 0.07, 0.07), (0, c, 2.42), 8, 12)]
    model += [Part(join(top), RUST), Part(join(*knob), CREAM)]
    model += sign("TICKETS", 0.150, CREAM, BRICK, TIMBER_DARK, (0, c + s + 0.002, 1.845), 0.35)
    shut = placed(sign("CLOSED", 0.060, PAPER, DARK, TIMBER_DARK, more=0.4, thick=0.008), (0.03, c + s + 0.004, 1.20), 0, 0.12)
    model += shut
    lamp = (0.44, c + s + 0.15, 1.56)
    model += lamp_model(lamp, 0.9)
    model.append(Part(tube([(0.44, c + s, 1.80), (0.44, c + s + 0.12, 1.80), (0.44, c + s + 0.15, 1.74)], 0.008, 6), IRON))
    return tall(Piece("ticket booth", model, [_solid(-s - 0.02, s + 0.02, 0, c + s + 0.02, 0, 2.3)], 1.1, 1.1, (), (lamplight(lamp, 0.8),)))


def _disc(u, v, r, y, count=22):
    a = np.arange(count) * math.tau / count
    return drawn([(u + r * math.cos(t), v + r * math.sin(t)) for t in a], y)


def _miner(u0: float, y: float, s: float = 1.0, hole=True) -> Model:
    """A painted old miner with his pick. With `hole` a visitor's face goes where his should be."""

    def at(k, *points):
        return drawn([(u0 + u * s, v * s) for u, v in points], y + 0.0022 * k)

    legs = at(1, (-0.17, 0.10), (-0.02, 0.10), (0.0, 0.52), (0.02, 0.10), (0.17, 0.10), (0.18, 0.72), (-0.18, 0.72))
    boots = [at(2, (-0.24, 0.02), (-0.02, 0.02), (-0.02, 0.17), (-0.16, 0.17)), at(2, (0.02, 0.02), (0.24, 0.02), (0.16, 0.17), (0.02, 0.17))]
    shirt = at(2, (-0.20, 0.68), (0.20, 0.68), (0.23, 1.02), (0.14, 1.21), (-0.14, 1.21), (-0.23, 1.02))
    arms = [at(3, (0.15, 1.18), (0.20, 1.00), (0.42, 1.14), (0.37, 1.25)), at(3, (-0.34, 0.78), (-0.24, 0.74), (-0.13, 1.17), (-0.22, 1.06))]
    straps = [at(4, (q * 0.09 - 0.02, 0.68), (q * 0.09 + 0.02, 0.68), (q * 0.09 + 0.02, 1.20), (q * 0.09 - 0.02, 1.20)) for q in (1, -1)]
    handle = at(4, (0.36, 0.86), (0.40, 0.85), (0.49, 1.66), (0.45, 1.67))
    head = at(5, (0.20, 1.50), (0.34, 1.56), (0.48, 1.585), (0.62, 1.55), (0.74, 1.47), (0.63, 1.62), (0.49, 1.68), (0.33, 1.64))
    hands = [_disc(u0 + 0.40 * s, 1.18 * s, 0.05 * s, y + 0.013, 12), _disc(u0 - 0.30 * s, 0.75 * s, 0.05 * s, y + 0.013, 12)]
    beard = at(5, (-0.15, 1.30), (-0.13, 1.10), (-0.05, 0.99), (0.0, 0.94), (0.05, 0.99), (0.13, 1.10), (0.15, 1.30), (0.0, 1.22))
    brim = at(7, (-0.27, 1.42), (0.27, 1.42), (0.30, 1.47), (-0.30, 1.47))
    crown = at(7, (-0.14, 1.46), (0.14, 1.46), (0.12, 1.62), (0.02, 1.59), (-0.11, 1.64))
    face = _disc(u0, 1.32 * s, 0.105 * s, y + 0.0132)
    skin = real("painted_wood_cream", "c39a78")
    model = [Part(legs, real("painted_wood_blue")), Part(join(*boots), real("painted_wood_brick", "4a2f1e")), Part(join(shirt, *arms), BRICK), Part(join(*straps), DARK), Part(handle, TIMBER_PALE), Part(head, real("painted_wood_grey")), Part(join(*hands), skin), Part(beard, FRAMES), Part(join(brim, crown), real("painted_wood_ochre", "6d4a2c"))]
    if hole:
        return [*model, Part(face, paint("0c0a0a", rough=1.0))]
    eyes = [_disc(u0 + q * 0.040 * s, 1.35 * s, 0.013 * s, y + 0.0165, 10) for q in (1, -1)]
    nose = _disc(u0, 1.31 * s, 0.026 * s, y + 0.0165, 12)
    return [*model, Part(face, skin), Part(join(*eyes), DARK), Part(nose, BRICK)]


def _cowgirl(u0: float, y: float, s: float = 1.0) -> Model:
    def at(k, *points):
        return drawn([(u0 + u * s, v * s) for u, v in points], y + 0.0022 * k)

    boots = [at(1, (q * 0.09 - 0.07, 0.02), (q * 0.09 + 0.07, 0.02), (q * 0.09 + 0.045, 0.34), (q * 0.09 - 0.045, 0.34)) for q in (1, -1)]
    skirt = at(2, (-0.26, 0.32), (-0.19, 0.28), (-0.13, 0.32), (-0.06, 0.28), (0.0, 0.32), (0.06, 0.28), (0.13, 0.32), (0.19, 0.28), (0.26, 0.32), (0.13, 0.80), (-0.13, 0.80))
    top = at(3, (-0.13, 0.76), (0.13, 0.76), (0.17, 1.08), (0.08, 1.14), (-0.08, 1.14), (-0.17, 1.08))
    arms = [at(4, *((q * u, v) for u, v in line[::q])) for q in (1, -1) for line in [[(0.12, 1.08), (0.30, 0.92), (0.14, 0.76), (0.12, 0.82), (0.22, 0.92), (0.13, 1.00)][::-1]]]
    braids = [at(5, (q * 0.12 - 0.035, 0.92), (q * 0.12 + 0.035, 0.92), (q * 0.12 + 0.045, 1.28), (q * 0.12 - 0.045, 1.28)) for q in (1, -1)]
    scarf = at(6, (-0.10, 1.13), (0.0, 1.00), (0.10, 1.13))
    brim = at(8, (-0.27, 1.32), (0.27, 1.32), (0.30, 1.38), (-0.30, 1.38))
    crown = at(8, (-0.13, 1.37), (0.13, 1.37), (0.11, 1.52), (0.0, 1.49), (-0.11, 1.52))
    face = _disc(u0, 1.22 * s, 0.100 * s, y + 0.0155)
    return [
        Part(join(*boots), BRICK), Part(skirt, real("painted_wood_turquoise")), Part(join(top, *arms), OCHRE), Part(join(*braids), real("painted_wood_brick", "4c2a1a")),
        Part(scarf, BRICK), Part(join(brim, crown), FRAMES), Part(face, paint("0c0a0a", rough=1.0)),
    ]


@cache
def photo_board() -> Piece:
    """Visitors put their faces through the two holes."""
    x, y = 0.80, 0.16
    bands = [("c9a066", 1.05, 1.76), ("b8794a", 0.72, 1.05), ("8f6440", 0.0, 0.72)]
    model = [Part(_slab(-x, x, y - 0.03, y - 0.004, 0.0, 1.76), TIMBER), *(Part(_slab(-x, x, y - 0.004, y, z0, z1), real("painted_wood_ochre", c, lay="upright")) for c, z0, z1 in bands)]
    model.append(Part(drawn([(-0.80, 0.70), (0.80, 0.70), (0.80, 0.98), (0.62, 1.00), (0.55, 1.30), (0.36, 1.32), (0.30, 0.96), (0.02, 0.92), (-0.06, 1.18), (-0.24, 1.20), (-0.32, 0.94), (-0.80, 0.90)], y + 0.001), real("painted_wood_brick", "7f4632", lay="upright")))
    model += [*_miner(-0.34, y + 0.002), *_cowgirl(0.42, y + 0.002)]
    frame = [_slab(-x - 0.03, x + 0.03, y - 0.035, y + 0.012, 1.74, 1.79), *(_slab(s * x - 0.03, s * x + 0.03, y - 0.035, y + 0.012, 0, 1.76) for s in (1, -1))]
    model.append(Part(join(*frame, *(beam((s * 0.6, 0.02, 0.0), (s * 0.6, y - 0.03, 1.1), 0.05) for s in (1, -1))), TIMBER_DARK))
    model += sign("SAY GOLD!", 0.135, CREAM, BRICK, TIMBER_DARK, (0, y - 0.02, 1.93), 0.5)
    return tall(Piece("photo board", model, [_solid(-x - 0.03, x + 0.03, 0.02, y + 0.03, 0, 1.79)], 1.7, 0.25))


@cache
def cutout() -> Piece:
    """A wooden miner who shows the way."""
    y = 0.10
    model = [*_miner(0.0, y, 1.0, hole=False), Part(_slab(-0.24, 0.24, y - 0.016, y, 0, 1.45), TIMBER)]
    model += [Part(beam((0, 0.0, 0.0), (0, y - 0.02, 0.9), 0.05), TIMBER_DARK), Part(_slab(-0.32, 0.32, 0.0, 0.24, 0.0, 0.03), TIMBER_DARK)]
    return tall(Piece("cut-out", model, [_solid(-0.30, 0.30, 0.0, 0.22, 0, 0.9), _solid(-0.24, 0.24, 0.05, 0.14, 0.9, 1.6)], 0.8, 0.25))


def _stem(points, radius, ribs=14, seed=0) -> Model:
    """A cactus along a line in a plane of x and z, with ribs, a round tip, and spines on the ribs."""
    rng = np.random.default_rng([seed, 9])
    line = curve(np.column_stack([points, radius]), 160)
    gone = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line[:, :3], axis=0), axis=1))])
    long, tip, r = gone[-1], line[-1, 3], float(line[:, 3].max())
    s = np.concatenate([np.linspace(0, long - tip, max(8, round(long / (0.25 * r)))), long - tip * (1 - np.sin(np.linspace(0, math.pi / 2, 9)[1:]))])
    p = np.column_stack([np.interp(s, gone, line[:, k]) for k in range(4)])
    far = p[:, 3] * np.sqrt(np.clip(1 - np.clip((s - long + tip) / tip, 0, 1) ** 2, 1e-4, 1))
    far = far * (1 + 0.025 * np.sin(s / r * 1.9 + seed) + 0.015 * np.sin(s / r * 4.3))
    way = np.gradient(p[:, :3], axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    side = np.broadcast_to([0.0, 1.0, 0.0], way.shape)
    other = np.cross(side, way)
    a = np.arange(8 * ribs + 1) * math.tau / (8 * ribs)
    out = np.cos(a)[None, :, None] * side[:, None] + np.sin(a)[None, :, None] * other[:, None]
    grid = p[:, None, :3] + (far[:, None] * (1 - 0.21 * (1 - np.abs(np.cos(ribs * a / 2)))))[..., None] * out  # round ridges, sharp valleys
    normals = normals_of(grid)
    normals[:, [0, -1]] = (normals[:, [0]] + normals[:, [-1]]) / np.linalg.norm(normals[:, [0]] + normals[:, [-1]], axis=2, keepdims=True)
    uv = np.dstack([np.broadcast_to(a * r, grid.shape[:2]), np.broadcast_to(s[:, None], grid.shape[:2])]) / 0.8
    # Spines in small bunches
    step = 0.21 * r
    at = np.arange(0.6 * step, long - 0.25 * tip, step)
    foot = np.concatenate([np.column_stack([np.interp(at + 0.5 * step * (k % 2), s, grid[:, 8 * k, j]) for j in range(3)]) for k in range(ribs)])
    up = np.concatenate([np.column_stack([np.interp(at + 0.5 * step * (k % 2), s, out[:, 8 * k, j]) for j in range(3)]) for k in range(ribs)])
    foot, up = np.repeat(foot, 7, axis=0), np.repeat(up, 7, axis=0)
    to = up + rng.normal(0, 0.62, up.shape)
    to /= np.linalg.norm(to, axis=1, keepdims=True)
    size = np.clip(r / 0.11, 0.35, 1.0)
    reach = (rng.uniform(0.007, 0.021, len(foot)) * size)[:, None]
    b = np.cross(to, rng.normal(0, 1, to.shape))
    b /= np.linalg.norm(b, axis=1, keepdims=True)
    c, thin = np.cross(to, b), 0.00075 * size
    corners = np.stack([foot + thin * b, foot + thin * (-0.5 * b + 0.87 * c), foot + thin * (-0.5 * b - 0.87 * c), foot + reach * to], axis=1)
    faces = np.arange(len(foot))[:, None, None] * 4 + np.array([[0, 1, 3], [1, 2, 3], [2, 0, 3]])
    return [Part(sheet(grid, normals, uv), GREEN), Part((corners.reshape(-1, 3), faces.reshape(-1, 3)), SPINES)]


@cache
def saguaro(seed=0, high=1.45, pot=True) -> Piece:
    """A cactus with arms, in a tub or in the sand."""
    rng = np.random.default_rng(seed)
    y, foot = 0.28, 0.25 if pot else -0.01
    tall_ = high - foot
    model = _stem([(0, y, foot), (0.012, y, foot + 0.35 * tall_), (0.0, y, foot + 0.72 * tall_), (0.004, y, high)], [0.092, 0.112, 0.108, 0.088], 15, seed)
    for s, z in ((1, rng.uniform(0.40, 0.52)), (-1, rng.uniform(0.56, 0.66))):
        z = foot + z * tall_
        up = rng.uniform(0.30, 0.42) * high * 0.75
        model += _stem([(s * 0.05, y, z), (s * 0.165, y, z + 0.004), (s * 0.236, y, z + 0.070), (s * 0.250, y, z + 0.6 * up), (s * 0.250, y, z + up)], [0.046, 0.054, 0.060, 0.060, 0.048], 11, 10 * seed + 3 + s)
    if pot:
        model += placed(scan("wooden_bucket_02", (0.47, 0.47, 0.30), back=False), (0, y, 0), 0.7 * seed)
        model.append(Part(moved(ellipsoid((0.205, 0.205, 0.030), sides=24), (0, y, 0.245)), GROUNDS["sand"]))
    stones = [stone(90 * seed + k, (r, r * 0.8, r * 0.7), (d * math.cos(t), y + d * math.sin(t), 0.262 if pot else 0.0)) for k, (t, d, r) in enumerate(zip(rng.uniform(0, math.tau, 7), rng.uniform(0.125, 0.17, 7) + (0 if pot else 0.03), rng.uniform(0.016, 0.034, 7) * (1 if pot else 1.7)))]
    model.append(Part(join(*stones), ROCKS["sand"][1]))
    solids = [_solid(-0.20, 0.20, y - 0.20, y + 0.20, 0, 0.30)] if pot else []
    foot = 0.26 if pot else 0.0
    solids += [_solid(-0.10, 0.10, y - 0.10, y + 0.10, 0.0, high), _solid(-0.29, 0.29, y - 0.05, y + 0.05, foot + 0.35 * (high - foot), foot + 0.92 * (high - foot))]
    return tall(Piece("cactus", model, solids, 0.6, 0.55))


@cache
def keg(spot=True) -> Piece:
    """A barrel that serves as a table."""
    y, h = 0.30, 0.78
    side = [(0.21, 0.0), (0.255, 0.20), (0.268, 0.39), (0.255, 0.58), (0.21, h)]
    hoops = [ring(r, 0.009, (0, y, z), 28, 7) for r, z in ((0.243, 0.12), (0.268, 0.30), (0.268, 0.48), (0.243, 0.66))]
    model = [Part(moved(full(side, sides=26), (0, y, 0)), BOARDS[0]), Part(join(*hoops), IRON), Part(cylinder(0.185, 0.003, (0, y, h + 0.001), 24), BOARDS[2])]
    cards = [moved(block((0.031, 0.044, 0.0006)), (cx, y + cy, h + 0.0046 + 0.0002 * k), a) for k, (cx, cy, a) in enumerate(((-0.13, 0.03, 0.3), (-0.11, 0.05, 0.7), (-0.13, -0.06, -0.4)))]
    model.append(Part(join(*cards), CREAM))
    return Piece("keg", merged(model), [_solid(-0.225, 0.225, y - 0.225, y + 0.225, 0, h)], 0.56, 0.58, (Spot((0.03, y + 0.02, h + 0.004), "medium"),) if spot else ())


@cache
def trough() -> Piece:
    """Water for horses, and a rail to tie them to."""
    x, h = 0.66, 0.44
    sides = [_slab(-x, x, 0.16, 0.19, 0.05, h), _slab(-x, x, 0.53, 0.56, 0.05, h), *(_slab(s * x - 0.02, s * x + 0.02, 0.16, 0.56, 0.0, h + 0.03) for s in (1, -1)), _slab(-x, x, 0.17, 0.55, 0.05, 0.08)]
    rail = [beam((s * 0.80, 0.07, 0), (s * 0.80, 0.07, 1.0), 0.085) for s in (1, -1)] + [beam((-0.92, 0.07, 0.92), (0.92, 0.07, 0.93), 0.065)]
    rope = tube([(0.25, 0.07, 0.96), (0.25, 0.115, 0.92), (0.26, 0.11, 0.70), (0.22, 0.10, 0.50)], 0.010, 6)
    model = [Part(join(*sides), BOARDS[3]), Part(_slab(-x + 0.02, x - 0.02, 0.19, 0.53, 0.33, 0.36), WATER), Part(join(*rail), TIMBER_DARK), Part(rope, real("Rope001", "a8936a"))]
    solids = [_solid(-x - 0.02, x + 0.02, 0.15, 0.57, 0, h), *(_solid(s * 0.80 - 0.045, s * 0.80 + 0.045, 0.02, 0.12, 0, 1.0) for s in (1, -1)), _solid(-0.92, 0.92, 0.03, 0.11, 0.88, 0.97)]
    return tall(Piece("trough", model, solids, 1.85, 0.57))


@cache
def skull(high=1.45, size=1.0) -> Piece:
    """Of a longhorn, on a wall."""
    s = size
    head = [ellipsoid((0.10 * s, 0.05 * s, 0.09 * s), (0, 0.05 * s, 0.02 * s), 9, 14), ellipsoid((0.055 * s, 0.045 * s, 0.13 * s), (0, 0.055 * s, -0.12 * s), 9, 12)]
    horns = [tube([(q * 0.08 * s, 0.045 * s, 0.05 * s), (q * 0.20 * s, 0.05 * s, 0.05 * s), (q * 0.33 * s, 0.07 * s, 0.10 * s), (q * 0.40 * s, 0.10 * s, 0.20 * s)], [0.030 * s, 0.027 * s, 0.018 * s, 0.004 * s], 9) for q in (1, -1)]
    dark = [ellipsoid((0.024 * s, 0.012 * s, 0.028 * s), (q * 0.055 * s, 0.092 * s, 0.0), 7, 10) for q in (1, -1)] + [ellipsoid((0.010 * s, 0.010 * s, 0.022 * s), (q * 0.018 * s, 0.098 * s, -0.18 * s), 6, 8) for q in (1, -1)]
    model = [Part(join(*head), BONE), Part(join(*horns), real("Travertine009", "8f7a5a", rough=0.5, wide=0.4)), Part(join(*dark), DARK)]
    return tall(Piece("skull", placed(model, (0, 0, high)), [], 0.8 * s, 0.15 * s))


@cache
def tumbleweed(seed=0, r=0.22) -> Piece:
    """A dry bush that the wind has torn off."""
    rng = np.random.default_rng(seed)
    twigs = []

    def grow(at, way, long, thick, parts):
        bend, line = rng.normal(0, 1, 3), [at]
        for _ in range(parts):
            way = way + 0.42 * np.cross(bend, way) / np.linalg.norm(bend) + rng.normal(0, 0.10, 3)
            far = np.linalg.norm(line[-1]) / r
            way = way - max(0.0, far - 0.75) * 2.2 * line[-1] / r  # it is round, for it rolls
            way /= np.linalg.norm(way)
            line.append(line[-1] + way * long / parts)
        twigs.append(moved(tube(line, np.linspace(thick, 0.45 * thick, parts + 1), 4), (0, 0, 0.98 * r)))
        return line, way

    for _ in range(46):
        way = rng.normal(0, 1, 3)
        line, _ = grow(rng.normal(0, 0.10 * r, 3), way / np.linalg.norm(way), r * rng.uniform(1.0, 1.9), 0.0024, 9)
        for at in rng.integers(2, 9, 5):
            way = line[at] - line[at - 1] + rng.normal(0, 0.10 * r, 3)
            grow(line[at], way / np.linalg.norm(way), r * rng.uniform(0.25, 0.60), 0.0014, 4)
    return Piece("tumbleweed", [Part(join(*twigs[::2]), real("rough_wood", "94784f")), Part(join(*twigs[1::2]), real("rough_wood", "76603f"))], [], 2 * r, 2 * r)


@cache
def cart_wheel(r=0.46, lean=0.22) -> Piece:
    """A wheel of a coach that leans on a wall."""
    parts = [ring(r - 0.03, 0.030, sides=32, around=6), cylinder(0.065, 0.055, sides=14)]
    parts += [beam((0.05 * math.cos(a), 0.05 * math.sin(a), 0), ((r - 0.03) * math.cos(a), (r - 0.03) * math.sin(a), 0), 0.028) for a in np.arange(12) * math.tau / 12]
    tyre = ring(r - 0.004, 0.012, sides=32, around=6)

    def up(mesh):
        return moved(moved(mesh, roll=math.pi / 2 + lean), (0, 0.10 + 0.5 * r * lean, r * math.cos(lean) + 0.004))

    return Piece("wheel", [Part(up(join(*parts)), TIMBER), Part(up(tyre), IRON)], [_solid(-0.8 * r, 0.8 * r, 0.02, 0.22, 0, 0.85 * r)], 2 * r, 0.3)


# ---------------------------------------------------------------- where gold is washed


@cache
def sluice() -> Piece:
    """Water runs down over bars that hold back the gold, from +x to a tub at -x."""
    x, y, tilt = 2.05, 0.36, -0.075

    def lay(mesh):
        return moved(mesh, (0.10, 0, 0.72), 0, tilt)

    bed = [lay(block((x, 0.235, 0.012), (0, y, 0))), *(lay(block((x, 0.014, 0.095), (0, y + s * 0.235, 0.075))) for s in (1, -1))]
    bars = [lay(block((0.014, 0.220, 0.030), (a, y, 0.035))) for a in np.arange(-x + 0.2, x - 0.1, 0.27)]
    water = lay(block((x, 0.218, 0.004), (0, y, 0.058)))
    foam = [lay(ellipsoid((0.030, 0.20, 0.008), (a - 0.045, y, 0.062), 5, 12)) for a in np.arange(-x + 0.2, x - 0.1, 0.27)]
    rng = np.random.default_rng(4)
    gold = [lay(ellipsoid((r, r, 0.6 * r), (rng.choice(np.arange(-x + 0.2, x - 0.1, 0.27)) + 0.035, y + rng.uniform(-0.19, 0.19), 0.064), 5, 7)) for r in rng.uniform(0.008, 0.016, 26)]
    legs = []
    for a in np.linspace(-x + 0.25, x - 0.15, 5):
        z = 0.72 - math.sin(tilt) * a
        legs += [beam((a + 0.10, y + s * 0.28, 0), (a + 0.10, y + s * 0.21, z), 0.055) for s in (1, -1)]
        legs.append(beam((a + 0.10, y - 0.26, 0.22), (a + 0.10, y + 0.24, z - 0.16), 0.04))
    tub = moved(full([(0.24, 0.0), (0.285, 0.36)], curved=False, sides=22), (-2.30, y, 0))
    pool = cylinder(0.265, 0.004, (-2.30, y, 0.362), 22)
    fall = tube([(-1.92, y, 0.61), (-2.02, y, 0.60), (-2.10, y, 0.50), (-2.13, y, 0.36)], [0.030, 0.05, 0.05, 0.06], 8)
    v, f = fall
    fall = (v - (0, y, 0)) * (1, 2.4, 1) + (0, y, 0), f
    head = [_slab(2.05, 2.50, y - 0.27, y + 0.27, 0.0, 0.66), _slab(2.05, 2.50, y - 0.27, y - 0.24, 0.66, 1.06), _slab(2.05, 2.50, y + 0.24, y + 0.27, 0.66, 1.06), _slab(2.47, 2.50, y - 0.27, y + 0.27, 0.66, 1.06), _slab(2.05, 2.08, y - 0.27, y + 0.27, 0.66, 0.90)]
    model = [
        Part(join(*bed, *head), BOARDS[0]), Part(join(*bars), TIMBER_DARK), Part(join(water, pool, _slab(2.08, 2.47, y - 0.24, y + 0.24, 0.90, 0.94)), WATER), Part(join(fall, *foam), paint("dfeae6", rough=0.05, clear=0.75)),
        Part(join(*gold), NUGGET), Part(join(*legs), TIMBER), Part(tub, BOARDS[3]), Part(join(ring(0.262, 0.009, (-2.30, y, 0.12), 22, 6), ring(0.283, 0.009, (-2.30, y, 0.31), 22, 6)), IRON),
    ]
    solids = []
    for a in np.linspace(-1.55, 1.55, 4):
        z = 0.72 - math.sin(tilt) * a
        solids.append(_solid(a - 0.52 + 0.10, a + 0.52 + 0.10, y - 0.25, y + 0.25, z - 0.03, z + 0.17))
    for a in np.linspace(-x + 0.25, x - 0.15, 5):
        solids.append(_solid(a + 0.06, a + 0.14, y - 0.29, y + 0.29, 0, 0.60))
    solids += [_solid(-2.56, -2.04, y - 0.26, y + 0.26, 0, 0.37), _solid(2.05, 2.50, y - 0.27, y + 0.27, 0, 1.06)]
    return tall(Piece("sluice", model, solids, 5.1, 0.72))


@cache
def sorting_table(scale=True) -> Piece:
    w, d, h = 1.40, 0.62, 0.76
    top = [_slab(-w / 2, w / 2, 0.02 + 0.15 * i, 0.02 + 0.15 * i + 0.146, h - 0.045, h) for i in range(4)]
    legs = [beam((s * 0.58, a, 0), (s * 0.58, b, h - 0.045), 0.06) for s in (1, -1) for a, b in ((0.06, 0.52), (0.56, 0.10))] + [beam((-0.58, 0.31, 0.36), (0.58, 0.31, 0.36), 0.05)]
    model = [Part(join(*top), BOARDS[2]), Part(join(*legs), TIMBER_DARK)]
    solids = [_solid(-w / 2, w / 2, 0, d, h - 0.045, h), *(_solid(s * 0.58 - 0.035, s * 0.58 + 0.035, 0.03, 0.59, 0, h - 0.045) for s in (1, -1))]
    if scale:
        x, y = -0.44, 0.27
        arm = [cylinder(0.055, 0.010, (x, y, h + 0.010), 18), cylinder(0.008, 0.17, (x, y, h + 0.18), 10), beam((x - 0.17, y, h + 0.325), (x + 0.17, y, h + 0.355), 0.012)]
        pans = []
        for s, z in ((-1, 0.10), (1, 0.13)):
            pans.append(cylinder(0.035, 0.010, (x + s * 0.17, y, h + z), 18, 0.060))
            pans += [tube([(x + s * 0.17 + 0.05 * math.cos(a), y + 0.05 * math.sin(a), h + z), (x + s * 0.17, y, h + z + 0.225)], 0.0015, 4) for a in (0.5, 2.6, 4.7)]
        lumps = [ellipsoid((0.016, 0.013, 0.012), (x - 0.17 + dx, y + dy, h + 0.118), 6, 8) for dx, dy in ((0.0, 0.0), (0.02, 0.012), (-0.015, 0.014))]
        model += [Part(join(*arm, *pans), BRASS), Part(join(*lumps), NUGGET)]
        solids.append(_solid(x - 0.23, x + 0.23, y - 0.06, y + 0.06, h, h + 0.37))
    y = d - EDGE
    return Piece("table", merged(model), solids, w, d, (Spot((0.04, y, h), "medium"), Spot((0.46, y, h), "medium")))


@cache
def water_tower() -> Piece:
    """A tank on four legs."""
    s, y = 0.44, 0.60
    legs = [beam((a * (s + 0.06), y + b * (s + 0.06), 0), (a * (s - 0.02), y + b * (s - 0.02), 1.40), 0.10) for a in (1, -1) for b in (1, -1)]
    braces = [beam((-s, y + b * s, 0.25), (s, y + b * s, 1.15), 0.05) for b in (1, -1)] + [beam((a * s, y - s, 1.15), (a * s, y + s, 0.25), 0.05) for a in (1, -1)]
    floor = [_slab(-0.56, 0.56, y - 0.56, y + 0.56, 1.38, 1.44)]
    staves = [moved(block((0.012, 0.079, 0.42)), (0.52 * math.cos(a), y + 0.52 * math.sin(a), 1.86), a) for a in np.arange(20) * math.tau / 20]
    hoops = [ring(0.534, 0.011, (0, y, z), 28, 6) for z in (1.52, 1.72, 1.96, 2.18)]
    lid = [cylinder(0.60, 0.10, (0, y, 2.38), 20, 0.10)]
    pipe = tube([(0, y + 0.50, 1.55), (0, y + 0.60, 1.55), (0, y + 0.62, 1.48), (0, y + 0.62, 1.22)], 0.035, 10)
    drops = [ellipsoid((0.010, 0.010, 0.022), (0, y + 0.62, z), 6, 8) for z in (1.12, 0.95, 0.70)]
    puddle = cylinder(0.24, 0.002, (0.05, y + 0.62, 0.010), 18)
    model = [
        Part(join(*legs, *floor), TIMBER), Part(join(*braces), TIMBER_DARK), Part(join(*staves[::2]), BOARDS[0]), Part(join(*staves[1::2]), BOARDS[1]),
        Part(join(*hoops, pipe), IRON), Part(join(*lid), RUST), Part(join(*drops, puddle), WATER),
    ]
    solids = [_solid(a * 0.46 - 0.07, a * 0.46 + 0.07, y + b * 0.46 - 0.07, y + b * 0.46 + 0.07, 0, 1.4) for a in (1, -1) for b in (1, -1)]
    solids.append(_solid(-0.53, 0.53, y - 0.53, y + 0.53, 1.38, 2.4))
    return tall(Piece("water tower", model, solids, 1.2, 1.2))


@cache
def pan_wall() -> Piece:
    """Pans, a sieve and shovels to borrow, on a wall."""
    pan = turned([(0.0, 0.0), (0.105, 0.0), (0.175, 0.045), (0.180, 0.045), (0.180, 0.050), (0.170, 0.050), (0.100, 0.005), (0.0, 0.005)], 26)
    model = [Part(join(_slab(-0.95, 0.95, 0.0, 0.03, 1.16, 1.24), _slab(-0.95, 0.95, 0.0, 0.03, 1.70, 1.78)), TIMBER_DARK)]
    pans = [moved(scaled(pan, s), (x, 0.03, z), 0, 0, -math.pi / 2) for x, z, s in ((-0.72, 1.46, 1.0), (-0.32, 1.50, 0.86), (0.06, 1.45, 1.05))]
    model.append(Part(join(*pans[::2]), real("Metal038", "6d7072", rough=0.36)))
    model.append(Part(pans[1], COPPERISH))
    for x, colour in ((0.42, TIMBER_PALE), (0.68, TIMBER)):
        blade = drawn([(-x - 0.09, 1.08), (-x, 1.02), (-x + 0.09, 1.08), (-x + 0.10, 1.30), (-x - 0.10, 1.30)], 0.055)
        v, f = blade
        model += [Part(join(blade, (v + (0, -0.012, 0), f[:, ::-1])), IRON), Part(join(cylinder(0.015, 0.36, (x, 0.05, 1.62), 8), _slab(x - 0.06, x + 0.06, 0.035, 0.065, 1.96, 1.99)), colour)]
    model += sign("PAN FOR GOLD", 0.125, BRICK, CREAM, TIMBER_DARK, (0, 0, 2.28), 0.6)
    return tall(Piece("pans", model, [], 1.9, 0.1))


COPPERISH = real("Metal035", "a5683f", rough=0.32)


@cache
def heap(seed=0, radius=0.62, high=0.48, shades="sand", kind="gold") -> Piece:
    """What came out of the mine, tipped on a heap."""
    rng = np.random.default_rng(seed)
    y = radius
    v, f = ellipsoid((1, 1, 1), rings=10, sides=17)
    keep = np.maximum(v[:, 2], 0.0)
    out = np.linalg.norm(v[:, :2], axis=1)
    top = np.where(v[:, 2] > 0, 1 - out ** 1.3, 0.0)
    v = np.column_stack([v[:, :2] * radius * rng.uniform(0.90, 1.04, (len(v), 1)), np.maximum(top, 0) * high * rng.uniform(0.88, 1.08, len(v))])
    v[keep <= 0, 2] = 0.0
    model = [Part(faceted(moved((v, f), (0, y, 0))), ROCKS[shades][1])]
    stones: dict[int, list[Mesh]] = {}
    for k in range(26):
        a, r = rng.uniform(0, math.tau), math.sqrt(rng.uniform(0.02, 1.05)) * radius
        size = rng.uniform(0.035, 0.085)
        z = max(0.0, 1 - (r / radius) ** 1.3) * high - 0.35 * size
        stones.setdefault(int(rng.integers(4)), []).append(stone(77 * seed + k, (size, size * 0.8, size * 0.8), (r * math.cos(a), max(0.03, y + r * math.sin(a)), max(z, 0.0))))
    model += [Part(join(*m), ROCKS[shades][k]) for k, m in stones.items()]
    grains = []
    for k in range(18):
        a, r = rng.uniform(0, math.tau), math.sqrt(rng.uniform(0.0, 0.9)) * radius
        z = max(0.0, 1 - (r / radius) ** 1.3) * high
        size = rng.uniform(0.012, 0.026)
        grains.append(ellipsoid((size, size, 0.8 * size), (r * math.cos(a), y + r * math.sin(a), z + 0.015), 5, 7))
    model.append(Part(join(*grains), NUGGET if kind == "gold" else CRYSTALS[kind][0]))
    r = radius
    solids = [_solid(-0.74 * r, 0.74 * r, y - 0.74 * r, y + 0.74 * r, 0, 0.30 * high), _solid(-0.46 * r, 0.46 * r, y - 0.46 * r, y + 0.46 * r, 0.30 * high, 0.72 * high)]
    return Piece("heap", merged(model), solids, 2 * r, 2 * r)


# ---------------------------------------------------------------- where goods are sent off


@cache
def strongbox() -> Piece:
    """The safe of the mine's bank."""
    w, d, h = 0.86, 0.68, 1.18
    black, trim = real("worn_metal_black", wide=1.8), BRASS
    y = d
    model = [Part(_slab(-w / 2, w / 2, 0.03, d - 0.02, 0.08, h, 0.02), black), Part(_slab(-w / 2 + 0.05, w / 2 - 0.05, d - 0.03, d, 0.14, h - 0.06, 0.012), real("worn_metal_black", wide=1.5))]
    lines = [_slab(-w / 2 + 0.09, w / 2 - 0.09, y, y + 0.004, z, z + 0.012) for z in (0.20, h - 0.13)] + [_slab(s * (w / 2 - 0.095) - 0.006, s * (w / 2 - 0.095) + 0.006, y, y + 0.004, 0.20, h - 0.12) for s in (1, -1)]
    wheel = [moved(ring(0.085, 0.010, sides=24, around=7), (0.10, y + 0.06, 0.60), 0, 0, math.pi / 2), moved(cylinder(0.020, 0.035, sides=12), (0.10, y + 0.03, 0.60), 0, 0, math.pi / 2)]
    wheel += [beam((0.10, y + 0.06, 0.60), (0.10 + 0.13 * math.cos(a), y + 0.06, 0.60 + 0.13 * math.sin(a)), 0.014) for a in np.arange(5) * math.tau / 5 + 0.3]
    dial = [moved(cylinder(0.050, 0.012, sides=24), (-0.14, y + 0.010, 0.66), 0, 0, math.pi / 2)]
    hinges = [cylinder(0.018, 0.05, (-w / 2 + 0.03, y + 0.004, z), 10) for z in (0.30, h - 0.24)]
    feet = [cylinder(0.05, 0.04, (sx * (w / 2 - 0.08), sy, 0.04), 12) for sx in (1, -1) for sy in (0.12, d - 0.12)]
    ticks = [moved(block((0.0015, 0.001, 0.008), (0, 0, 0.040)), (-0.14, y + 0.023, 0.66), 0, a) for a in np.arange(12) * math.tau / 12]
    model += [Part(join(*lines, *wheel, *hinges), trim), Part(join(*dial, *feet), DARK), Part(join(*ticks), CREAM)]
    model.append(Part(writing("GOLD", 0.10, (0, y + 0.004, 0.90)), trim))
    return tall(Piece("safe", model, [_solid(-w / 2, w / 2, 0, d + 0.02, 0, h)], w, d + 0.1))


def _sack(half, seed: int, colour: Paint) -> Part:
    """Coarse cloth full of ore, sewn shut at its ends. It lies along x on z = 0."""
    rng = np.random.default_rng([seed, 3])
    x, y, z = half
    u, a = np.linspace(-1, 1, 45), np.linspace(0, math.tau, 73)
    s, c, w = np.abs(u)[:, None], np.cos(a), np.sin(a)
    wide = y * (1 - 0.30 * s**3)
    thick = z * np.sqrt(np.maximum(1 - s**3.4, 0)) + 0.005
    grid = np.dstack([np.broadcast_to(x * u[:, None] * (1 - 0.05 * np.abs(c)), (45, 73)), np.sign(c) * np.abs(c) ** 0.70 * wide, np.sign(w) * np.abs(w) ** 0.78 * thick])
    lumps = sum(np.sin(grid @ rng.normal(0, 1, 3) * rng.uniform(32, 60) + rng.uniform(0, 7)) for _ in range(6)) / 6
    folds = np.sin(9 * a + rng.uniform(0, 6)) * np.clip((s - 0.55) / 0.45, 0, 1) * (1 - 0.6 * s**8)
    normals = normals_of(grid, True)
    grid = grid + normals * (0.024 * lumps * (1 - s**6) + 0.010 * folds)[..., None]
    grid[..., 2] = np.maximum(grid[..., 2], -0.84 * z) + 0.84 * z  # flat below
    grid[:, -1] = grid[:, 0]
    around = np.linalg.norm(np.diff(grid[22], axis=0), axis=1)
    uv = np.dstack([grid[..., 0], np.broadcast_to(np.concatenate([[0], np.cumsum(around)]), (45, 73))]) / wide_of(colour)
    return Part(sheet(grid, normals_of(grid, True), uv, True), colour)


@cache
def sacks(seed=0) -> Piece:
    cloth = [real("hessian_230", c, rough=0.95) for c in ("8d7550", "7d6745", "9b8560")]
    model: Model = []
    for k, (x, y, z, yaw) in enumerate(((-0.42, 0.26, 0, 0.1), (0.05, 0.28, 0, -0.1), (0.50, 0.26, 0, 0.15), (-0.18, 0.26, 0.205, 0.0), (0.28, 0.27, 0.205, 0.1))):
        body = _sack((0.245, 0.160, 0.128), 10 * seed + k, cloth[k % 3])
        model.append(Part(moved(body.mesh, (x, y, z), yaw), body.colour))
    model.append(Part(printed(writing("ORE", 0.085, (0.05, 0.40, 0.065)), model[1].mesh), real("hessian_230", "33271d", rough=0.95)))
    return Piece("sacks", merged(model), [_solid(-0.66, 0.74, 0.08, 0.44, 0, 0.23), _solid(-0.40, 0.50, 0.10, 0.42, 0.23, 0.46)], 1.4, 0.45)


@cache
def dynamite(open_=True) -> Piece:
    """Two boxes of dynamite, and the plunger that sets it off. Only to look at."""
    red, fuse = real("Paper004", "93352a", rough=0.75), real("Rope001", "b5a57e", rough=0.9)
    model: Model = []
    for x, z, yaw in ((-0.30, 0.0, 0.0), (0.32, 0.0, 0.12), (-0.26, 0.30, -0.10)):
        model += placed([*boards(-0.27, 0.27, 0.0, 0.29, 0.02, 0.05, 0.095, 3, BOARDS, lying=True), *boards(-0.27, 0.27, 0.0, 0.29, 0.40, 0.43, 0.095, 4, BOARDS, lying=True)], (x, 0, z), yaw)
        ends = [_slab(s * 0.26 - 0.015, s * 0.26 + 0.015, 0.05, 0.40, 0, 0.29) for s in (1, -1)] + [_slab(-0.25, 0.25, 0.05, 0.40, 0, 0.02 if (x > 0 and open_) else 0.28)]
        model += placed([Part(join(*ends), BOARDS[1]), Part(writing("TNT", 0.13, (0, 0.438, 0.08)), BRICK)], (x, 0, z), yaw)
    sticks = [moved(cylinder(0.021, 0.10, sides=10), (0.14 + 0.055 * i, 0.10 + 0.055 * j, 0.21)) for i in range(7) for j in range(6) if (i * 7 + j * 3) % 11 > 0]
    fuses = [tube([(0.14 + 0.055 * i, 0.10 + 0.055 * j, 0.31), (0.145 + 0.055 * i, 0.105 + 0.055 * j, 0.335), (0.155 + 0.055 * i, 0.10 + 0.055 * j, 0.35)], 0.003, 4) for i in range(7) for j in range(6) if (i * 7 + j * 3) % 11 > 0]
    model += [Part(join(*sticks), red), Part(join(*fuses), fuse)]
    box = [_slab(-0.38, -0.20, 0.12, 0.30, 0.60, 0.78, 0.006)]
    rod = [cylinder(0.009, 0.09, (-0.29, 0.21, 0.86), 8), moved(cylinder(0.013, 0.085, sides=10), (-0.29, 0.21, 0.95), 0, math.pi / 2)]
    model += [Part(join(*box), BRICK), Part(join(*rod), IRON), Part(writing("BOOM", 0.045, (-0.29, 0.3015, 0.665)), CREAM)]
    solids = [_solid(-0.58, -0.02, 0.0, 0.45, 0, 0.59), _solid(0.02, 0.64, 0.0, 0.47, 0, 0.30), _solid(-0.38, -0.20, 0.12, 0.30, 0.59, 0.96)]
    return Piece("dynamite", merged(model), solids, 1.25, 0.47)


@cache
def helmet(turn: float, leather: str) -> Model:
    """What miners wore: a cap of hard leather with a small carbide lamp in front, which looks along +y."""
    a = np.linspace(0, math.pi / 2, 9)
    dome = [(0.106 * math.cos(t) ** 0.8, 0.028 + 0.098 * math.sin(t)) for t in a]
    shell = turned([(0.0, 0.020), (0.128, 0.004), (0.137, 0.006), (0.128, 0.018), (0.110, 0.026), *dome[1:-1], (0.0, dome[-1][1])], 44)
    ridge = tube([(0.0, -0.110 * math.cos(t) * 1.16, 0.030 + 0.100 * math.sin(t)) for t in np.linspace(0.25, math.pi - 0.25, 15)], 0.004, 8)
    lamp = [moved(cylinder(0.016, 0.020), (0, 0.132, 0.052)), moved(cylinder(0.012, 0.012), (0, 0.132, 0.083)), _slab(-0.012, 0.012, 0.108, 0.122, 0.035, 0.080)]
    mirror = moved(turned([(0.0, 0.0), (0.008, 0.0), (0.024, 0.006), (0.033, 0.015), (0.031, 0.016), (0.022, 0.009), (0.007, 0.003), (0.0, 0.003)], 28), (0, 0.146, 0.074), 0, 0, -math.pi / 2)
    hide = real("Leather026", leather, rough=0.42, wide=0.5)
    return placed([Part(join(scaled(shell, (1.0, 1.16, 1.0)), ridge), hide), Part(join(*lamp, mirror), BRASS)], yaw=turn)


@cache
def shelf(seed=0) -> Piece:
    """Lamps, tins and helmets for the miners."""
    w, d = 1.50, 0.36
    rng = np.random.default_rng(seed)
    levels = (0.10, 0.52, 0.94, 1.36, 1.78)
    posts = [_slab(s * w / 2 - 0.03, s * w / 2 + 0.03, y, y + 0.05, 0, 1.90) for s in (1, -1) for y in (0.0, d - 0.05)]
    rows = [_slab(-w / 2, w / 2, 0, d, z, z + 0.03) for z in levels]
    model = [Part(join(*posts), TIMBER_DARK), Part(join(*rows), BOARDS[1])]
    solids = [_solid(-w / 2 - 0.03, w / 2 + 0.03, 0, d, 0, 1.35)]
    for z in levels:
        for x in np.linspace(-0.55, 0.55, 5):
            what = rng.integers(5)
            turn, on = rng.uniform(-0.5, 0.5), z + 0.03
            if what == 0:
                model += placed(helmet(turn, ("3a2a20", "24211f", "5a3a26")[rng.integers(3)]), (x, 0.17, on))
            elif what == 1:
                model += placed(scan("Lantern_01", back=False), (x, 0.18, on), 3 * turn)
            elif what == 2:
                name, wide = (("wooden_crate_01", 0.27), ("ammo_box", 0.11), ("oil_tin", 0.13), ("small_oil_can_01", 0.20))[rng.integers(4)]
                model += placed(scan(name, (wide, None, None), back=False), (x, 0.18, on), 0.4 * turn)
            elif what == 3:
                model += [part for k, dx in enumerate((-0.060, 0.062)) for part in placed(scan("can_rusted", (0.105, None, None), back=False), (x + dx, 0.18 + 0.03 * k, on), 5 * turn + 2 * k)]
            else:
                model.append(Part(join(*(ring(0.055 + 0.004 * k, 0.016, (x, 0.19, z + 0.045 + 0.028 * k), 28, 8) for k in range(4))), real("Rope001", "a8936a")))
    solids.append(_solid(-w / 2 - 0.03, w / 2 + 0.03, 0, d, 1.35, 1.9))
    return tall(Piece("shelf", model, solids, w + 0.06, d))


@cache
def corrugated(wide: float, seed=0, low=0.0, high=2.585) -> Piece:
    """Sheets of rusty iron on a wall."""
    rng = np.random.default_rng(seed)
    tones = [real("rust_coarse_01", "7d5238"), real("worn_metal_grey", "7f7468", wide=1.7), real("Rust007", "7a4c30"), real("rusty_metal_sheet", "766c55"), real("worn_metal_turquoise", wide=1.7), real("rust_coarse_01", "643f2b")]
    count = max(1, round(wide / 0.78))
    model: Model = []
    for k in range(count):
        x0, x1 = -wide / 2 + wide * k / count, -wide / 2 + wide * (k + 1) / count
        cuts = [low, low + (high - low) * rng.uniform(0.42, 0.60), high]
        for j, (z0, z1) in enumerate(zip(cuts, cuts[1:])):
            x = np.linspace(x0 - 0.015, x1 + 0.015, round((x1 - x0) / 0.033) + 1)
            y = 0.018 + 0.006 * (k % 2) + 0.010 * j + 0.011 * np.sin(x * math.tau / 0.13)
            v = np.vstack([np.column_stack([x, y, np.full(len(x), z0 - 0.02 * j)]), np.column_stack([x, y, np.full(len(x), z1)])])
            n = len(x)
            f = [t for i in range(n - 1) for t in ((i, n + i + 1, i + 1), (i, n + i, n + i + 1))]
            model.append(Part((v, np.array(f)), tones[rng.integers(len(tones))]))
    return tall(Piece("sheets", model, [], wide, 0.04))


# ---------------------------------------------------------------- the fossil hall


def _coil(radius: float, thick: float, turns=2.9, steps=170, sides=28, ribs=34.0) -> Mesh:
    """An ammonite in the x-z plane."""
    t = np.linspace(0, turns, round(turns * steps) + 1)
    shrink = np.exp(-0.62 * t)
    wide = 0.30 * radius * shrink * (1 + 0.035 * np.cos(math.tau * ribs * t) + 0.02 * np.cos(math.tau * 5 * t))
    out = 0.70 * radius * shrink
    line = np.column_stack([out * np.cos(math.tau * t), np.zeros(len(t)), out * np.sin(math.tau * t)])
    v, f = tube(line, wide, sides)
    return v * (1, thick / (0.30 * radius), 1), f


@cache
def great_ammonite() -> Piece:
    """The pride of the hall, in the stone in which it was found."""
    y, z = 0.34, 1.20
    rng = np.random.default_rng(2)
    a = np.arange(15) * math.tau / 15
    slab = [(1.10 * math.cos(t) * r, z + 1.02 * math.sin(t) * r) for t, r in zip(a, rng.uniform(0.90, 1.05, 15))]
    slab = [(u, max(v, 0.24)) for u, v in slab]
    model = [Part(faceted(moved(upright(slab, 0.10), (0, 0.18, 0))), ROCKS["grey"][1])]
    model.append(Part(moved(_coil(0.80, 0.17), (0, y, z), 0, math.radians(140)), real("rock_surface", "9d7a52", wide=0.9, coat=0.3)))
    model.append(Part(moved(cylinder(0.52, 0.03, sides=30), (0, y - 0.02, z), 0, 0, math.pi / 2), real("rock_face", "69503c")))
    small = [moved(_coil(r, 0.05, 2.4, 110, 16, 26.0), (x, 0.30, zz), 0, b) for x, zz, r, b in ((0.86, 0.62, 0.17, 0.5), (-0.84, 0.55, 0.14, 2.0), (-0.88, 1.78, 0.15, 4.0), (0.82, 1.84, 0.12, 1.0))]
    model.append(Part(join(*small), real("rock_surface", "a98a62", wide=0.7, coat=0.2)))
    foot = [_slab(-1.05, 1.05, 0.0, 0.58, 0.0, 0.20, 0.02), _slab(-0.98, 0.98, 0.0, 0.50, 0.20, 0.28, 0.02)]
    model += [Part(join(*foot), TIMBER_DARK), Part(_slab(-0.30, 0.30, 0.575, 0.590, 0.05, 0.16), BRASS), Part(writing("GRANDPA", 0.055, (0, 0.5925, 0.078)), DARK)]
    lamps, glows = [], []
    for s in (1, -1):
        lamps += [moved(cylinder(0.045, 0.05, sides=14, top_radius=0.060), (s * 0.62, 0.70, 0.07), 0, 0, 0.5)]
        glows.append(Glow((s * 0.62, 0.70, 0.185), 0.035, (1.0, 0.84, 0.62), 85000))
    model.append(Part(join(*lamps), IRON))
    solids = [_solid(-1.05, 1.05, 0, 0.58, 0, 0.28), _solid(-1.0, 1.0, 0.05, 0.50, 0.28, 2.1), *(_solid(s * 0.62 - 0.06, s * 0.62 + 0.06, 0.64, 0.76, 0, 0.14) for s in (1, -1))]
    return tall(Piece("great ammonite", model, solids, 2.2, 0.8, (), tuple(glows)))


def _skull(x: float, y: float, z: float) -> tuple[list[Mesh], list[Mesh]]:
    """The head of a sea dragon, which looks along -x: bones, and what is dark in it."""
    far = np.linspace(0, 1, 91)
    knots = np.linspace(0, 1, 11)
    wide = np.interp(far, knots, (0.050, 0.100, 0.118, 0.116, 0.100, 0.078, 0.062, 0.052, 0.044, 0.032, 0.004))
    top = np.interp(far, knots, (0.075, 0.120, 0.140, 0.137, 0.112, 0.070, 0.036, 0.012, -0.010, -0.030, -0.052))
    low = np.interp(far, knots, (-0.020, -0.050, -0.068, -0.074, -0.076, -0.080, -0.085, -0.090, -0.094, -0.092, -0.070))
    soft = np.array([0.25, 0.5, 0.25])
    for _ in range(12):
        wide, top, low = (np.concatenate([v[:1], np.convolve(v, soft, "valid"), v[-1:]]) for v in (wide, top, low))
    a = np.linspace(0, math.tau, 97)
    c, s = np.cos(a), np.sin(a)
    px = np.broadcast_to((0.21 - 0.71 * far)[:, None], (91, 97))
    py = wide[:, None] * np.sign(c) * np.abs(c) ** 0.80
    pz = (top + low)[:, None] / 2 + (top - low)[:, None] / 2 * np.sign(s) * np.abs(s) ** 0.75
    grid = np.dstack([px, py, pz])
    normals = normals_of(grid)
    rng = np.random.default_rng(4)
    rough = sum(np.sin(grid @ rng.normal(0, 1, 3) * f + rng.uniform(0, 7)) / f for f in (38, 47, 71, 95, 130, 160)) * 0.10
    sink = np.zeros((91, 97))
    holes = ((-0.040, 0.098, 0.052, 0.052, 0.050), (0.085, 0.085, 0.060, 0.044, 0.040), (-0.255, 0.050, 0.020, 0.018, 0.016))  # eyes, behind them, and the nose
    for hx, hy, hz, r, deep in holes:
        for side in (1, -1):
            d = np.linalg.norm((grid - (hx, side * hy, hz)) * (1, 0.6, 1.15), axis=2) / r
            sink -= deep * np.clip(1 - d**4, 0, 1) ** 0.6 - 0.16 * r * np.exp(-(((d - 1.12) / 0.16) ** 2))
    grid = grid + normals * (sink + rough)[..., None]
    grid[:, -1] = grid[:, 0]
    normals = normals_of(grid)
    around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(grid[30], axis=0), axis=1))])
    uv = np.dstack([grid[..., 0], np.broadcast_to(around, (91, 97))]) / wide_of(FOSSIL)
    bones = [sheet(grid + (x, y, z), normals, uv)]
    dark = [ellipsoid((r * 0.72, 0.010, r * 0.66), (x + hx, y + side * (hy - deep * 0.72), z + hz), 6, 14) for hx, hy, hz, r, deep in holes[:2] for side in (1, -1)]
    jaws = {}
    for side in (1, -1):  # they meet in front
        line = curve([(0.175, side * 0.086, -0.062), (0.10, side * 0.100, -0.092), (-0.08, side * 0.092, -0.122), (-0.28, side * 0.048, -0.160), (-0.42, side * 0.024, -0.186), (-0.485, side * 0.010, -0.194)], 34)
        jaws[side] = line
        bones.append(moved(tube(line, np.interp(np.arange(34), (0, 6, 14, 33), (0.018, 0.030, 0.025, 0.012)), 14), (x, y, z)))
    fang = [(0.0, 0.0), (0.0075, 0.0), (0.0066, 0.012), (0.0040, 0.026), (0.0, 0.036)]
    for side in (1, -1):
        for k, at in enumerate(np.linspace(-0.09, -0.465, 17)):
            i = (0.21 - at) / 0.71
            long = 0.75 + 0.45 * math.sin(2.1 * k + side) ** 2
            tooth = [(r * (0.8 + 0.3 * long), h * long) for r, h in fang]
            if k % 2:
                foot = (x + at, y + side * 0.80 * float(np.interp(i, far, wide)), z + float(np.interp(i, far, low)) + 0.008)
                bones.append(moved(turned(tooth, 9), foot, 0, math.pi - 0.12))
            else:
                line = jaws[side]
                foot = [float(np.interp(-at, -line[:, 0], line[:, j])) for j in (1, 2)]
                bones.append(moved(turned(tooth, 9), (x + at, y + foot[0], z + foot[1] + 0.010), 0, 0.12))
    return bones, dark


@cache
def skeleton() -> Piece:
    """A sea dragon on a bed of sand. Its head is on the side of -x."""
    w, d, y = 4.70, 1.50, 0.80
    model = [Part(join(_slab(-w / 2, w / 2, 0.02, 0.10, 0, 0.16), _slab(-w / 2, w / 2, d - 0.08, d, 0, 0.16), *(_slab(s * w / 2 - (0.08 if s > 0 else 0), s * w / 2 + (0.08 if s < 0 else 0), 0.10, d - 0.08, 0, 0.16) for s in (1, -1))), TIMBER)]
    bed = ground(-w / 2 + 0.08, w / 2 - 0.08, 0.10, d - 0.08, 31, "sand", 0.17, 0.05)
    model += placed(bed.model, (0, 0, 0.085))

    def spine(x):  # its height
        return float(np.interp(x, (-1.75, -1.2, -0.6, 0.2, 0.9, 1.6, 2.15), (0.56, 0.78, 0.98, 1.02, 0.80, 0.44, 0.20)))

    bones, dark = [], []
    waist = [(0.0, -0.046), (0.94, -0.046), (1.0, -0.036), (0.80, -0.012), (0.80, 0.012), (1.0, 0.036), (0.94, 0.046), (0.0, 0.046)]  # of a joint of the spine
    for k, x in enumerate(np.arange(-1.624, 2.16, 0.112)):
        size = float(np.interp(x, (-1.4, -0.4, 0.6, 2.15), (0.050, 0.064, 0.060, 0.022)))
        z, tip = spine(x), 0.35 + 0.05 * math.sin(2.3 * k)
        bones.append(moved(turned([(size * r, h) for r, h in waist], 18), (x, y, z), 0, math.pi / 2 + 0.3 * (spine(x + 0.05) - spine(x - 0.05)) / -0.1))
        fin = [(-0.022, 0.0), (0.024, 0.0), (0.030 + 0.6 * tip * size, 1.9 * size), (0.020 + 0.8 * tip * size, 2.6 * size), (-0.012 + 0.7 * tip * size, 2.5 * size)]
        bones.append(moved(upright(fin, 0.0075), (x, y, z + 0.78 * size)))
        bones += [tube(curve([(x, y + s * 0.7 * size, z + 0.4 * size), (x + 0.010, y + s * 1.25 * size, z + 0.75 * size), (x + 0.018, y + s * 1.9 * size, z + 0.70 * size)], 7), np.linspace(0.013, 0.007, 7) * size / 0.06, 8) for s in (1, -1)]
    for x in np.arange(-0.98, 0.95, 0.205):
        z = spine(x)
        big = float(np.interp(x, (-1.0, -0.3, 0.3, 1.0), (0.72, 1.0, 1.0, 0.55)))
        for s in (1, -1):
            line = [(x, y + s * 0.05, z), (x + 0.03, y + s * 0.26 * big, z - 0.02), (x + 0.07, y + s * 0.43 * big, z - 0.26 * big), (x + 0.09, y + s * 0.42 * big, z - 0.55 * big), (x + 0.06, y + s * 0.27 * big, max(0.13, z - 0.80 * big))]
            bones.append(tube(curve(line, 26), np.interp(np.linspace(0, 4, 26), range(5), [0.021, 0.019, 0.017, 0.016, 0.013]) * (1 + 0.05 * np.sin(np.arange(26))), 10))
    for x, side, long in ((-0.72, 1, 0.62), (-0.72, -1, 0.50), (0.92, 1, 0.50)):  # its paddles lie on the sand
        for k in range(5):
            for j in range(6):
                size, step = 0.027 - 0.0032 * j, 0.082 - 0.007 * j
                at = (x + 0.082 * j - 0.0038 * j * j + 0.02 * k, y + side * (0.36 + 0.050 * (k - 2) * (1 - 0.09 * j) + 0.02 * j), 0.140 - 0.002 * j)
                bones.append(moved(turned([(size * r, step * 0.46 * h) for r, h in ((0, -1), (0.85, -1), (1, -0.82), (0.62, -0.2), (0.62, 0.2), (1, 0.82), (0.85, 1), (0, 1))], 12), at, side * (0.10 - 0.05 * (k - 2)), math.pi / 2))
        bones.append(moved(turned([(0.0, -0.10), (0.040, -0.10), (0.046, -0.08), (0.028, -0.02), (0.026, 0.02), (0.044, 0.09), (0.0, 0.10)], 16), (x - 0.115, y + side * 0.335, 0.150), side * 0.25, math.pi / 2))
    hx, hz = -1.80, 0.52
    head, holes = _skull(hx, y, hz)
    bones += head
    dark += holes
    rods = [cylinder(0.012, spine(x) / 2, (x, y, spine(x) / 2), 8) for x in (-1.25, -0.2, 0.75)] + [cylinder(0.012, 0.21, (hx, y, 0.21), 8)]
    model += [Part(join(*bones), FOSSIL), Part(join(*dark), DARK), Part(join(*rods), IRON)]
    model += placed(sign("DO NOT TOUCH", 0.065, CREAM, BRICK, TIMBER_DARK, more=0.5, thick=0.015), (0.35, d + 0.002, 0.075))
    solids = [_solid(-w / 2, w / 2, 0, d, 0, 0.15), _solid(-1.05, 1.05, y - 0.38, y + 0.38, 0.15, 1.05), _solid(-2.30, -1.55, y - 0.12, y + 0.12, 0.30, 0.68), _solid(1.05, 2.1, y - 0.06, y + 0.06, 0.15, 0.70), _solid(-1.55, -1.05, y - 0.08, y + 0.08, 0.50, 0.95)]
    return tall(Piece("sea dragon", model, solids, w, d))


@cache
def plinth(seed=0, high=0.80) -> Piece:
    """Stone, with a brass plate, for a find."""
    s = 0.22
    core = faceted(cylinder(0.27, (high - 0.13) / 2, (0, 0, 0), 4, 0.24))
    model = [Part(moved(core, (0, s, 0.07 + (high - 0.13) / 2), math.pi / 4), HEWN[1])]
    model += [Part(join(_slab(-s, s, 0, 2 * s, 0, 0.07, 0.01), _slab(-s, s, 0, 2 * s, high - 0.06, high, 0.01)), HEWN[0])]
    plate = [_slab(-0.11, 0.11, 2 * s - 0.040, 2 * s - 0.028, 0.50, 0.60)]
    model += [Part(join(*plate), BRASS), Part(join(*(_slab(-0.08, 0.08 - 0.03 * (k % 2), 2 * s - 0.028, 2 * s - 0.0265, z, z + 0.008) for k, z in enumerate((0.575, 0.555, 0.535)))), DARK)]
    solids = [_solid(-s, s, 0, 2 * s, 0, 0.07), _solid(-0.185, 0.185, 0.035, 0.405, 0.07, high - 0.06), _solid(-s, s, 0, 2 * s, high - 0.06, high)]
    return Piece("plinth", merged(model), solids, 2 * s, 2 * s, (Spot((0, s, high), "medium"),))


@cache
def showcase(seed=0) -> Piece:
    """Small finds under glass."""
    w, d, h = 1.50, 0.62, 0.92
    rng = np.random.default_rng(seed)
    legs = [_slab(sx * (w / 2 - 0.05) - 0.03, sx * (w / 2 - 0.05) + 0.03, y, y + 0.06, 0, 0.70) for sx in (1, -1) for y in (0.02, d - 0.08)]
    box = [_slab(-w / 2, w / 2, 0, d, 0.66, 0.72), _slab(-w / 2, w / 2, 0, 0.025, 0.72, h), _slab(-w / 2, w / 2, d - 0.025, d, 0.72, h - 0.05), *(_slab(s * w / 2 - (0.025 if s > 0 else 0), s * w / 2 + (0.025 if s < 0 else 0), 0, d, 0.72, h - 0.02) for s in (1, -1))]
    model = [Part(join(*legs, *box), TIMBER_DARK), Part(_slab(-w / 2 + 0.03, w / 2 - 0.03, 0.03, d - 0.03, 0.72, 0.728), real("velour_velvet", "5f2623"))]
    glass = moved(block((w / 2 - 0.004, d / 2, 0.004)), (0, d / 2, h - 0.02), 0, 0, -0.08)
    finds = []
    for x in np.linspace(-0.62, 0.62, 7):
        for y in (0.18, 0.40):
            what = rng.integers(3)
            if what == 0:
                finds.append(moved(_coil(rng.uniform(0.040, 0.062), 0.014, 2.2, 60, 10, 18.0), (x, y, 0.744), rng.uniform(0, 6), 0, math.pi / 2))
            elif what == 1:
                finds.append(moved(cylinder(0.022, 0.045, sides=8, top_radius=0.002), (x, y, 0.748), rng.uniform(0, 6), math.pi / 2))
            else:
                finds.append(faceted(ellipsoid((0.038, 0.028, 0.018), (x, y, 0.742), 5, 7)))
    labels = [_slab(x - 0.035, x + 0.035, y - 0.075, y - 0.055, 0.7285, 0.7295) for x in np.linspace(-0.62, 0.62, 7) for y in (0.18, 0.40)]
    model += [Part(join(*finds), real("rock_surface", "b0946c", wide=0.6)), Part(join(*labels), CREAM), Part(glass, paint("cfe6e4", rough=0.04, clear=0.82))]
    return Piece("showcase", merged(model), [_solid(-w / 2, w / 2, 0, d, 0.66, h), *(_solid(sx * (w / 2 - 0.05) - 0.03, sx * (w / 2 - 0.05) + 0.03, 0.02, d - 0.02, 0, 0.66) for sx in (1, -1))], w, d)


@cache
def pendant(high=2.0, strength=1.0) -> Piece:
    """A lamp with an enamelled shade, over something that is worth to be seen."""
    above = [(0.206, -0.018), (0.200, -0.006), (0.186, 0.016), (0.155, 0.048), (0.112, 0.076), (0.066, 0.096), (0.040, 0.108), (0.034, 0.122), (0.033, 0.150), (0.0, 0.156)]
    below = [(0.0, 0.092), (0.050, 0.090), (0.100, 0.072), (0.148, 0.044), (0.180, 0.012), (0.194, -0.010), (0.206, -0.018)]
    bulb = [(0.0, -0.040), (0.014, -0.037), (0.025, -0.026), (0.030, -0.010), (0.028, 0.006), (0.020, 0.024), (0.013, 0.040), (0.013, 0.050)]
    shade = [Part(turned(above, 48), real("used_metal_teal", wide=0.9, coat=0.5)), Part(turned(below, 48), real("used_metal_cream", "d9d1be", rough=0.3, wide=0.9)), Part(turned(bulb, 24), paint("ffdfae", glow=6.0)), Part(join(cylinder(0.017, 0.022, (0, 0, 0.070), 20), cylinder(0.020, 0.012, (0, 0, 0.164), 20)), BRASS)]
    model = [*placed(shade, (0, 0, high)), Part(cylinder(0.004, (WALL_HIGH - high - 0.17) / 2, (0, 0, (WALL_HIGH + high + 0.17) / 2), 8), DARK)]
    return Piece("lamp", [], [], 0.4, 0.4, (), (Glow((0, 0, high - 0.010), 0.045, (1.0, 0.83, 0.60), 85000 * strength),), high=merged(model))


# ---------------------------------------------------------------- at the rails


@cache
def ore_chute() -> Piece:
    """Ore comes out of the rock and slides down to where wagons stand."""
    x, y0, y1, z0, z1 = 0.46, 0.10, 1.16, 1.72, 1.05
    tilt = math.atan2(z0 - z1, y1 - y0)
    long = math.hypot(y1 - y0, z0 - z1)

    def lay(mesh):
        return moved(mesh, (0, (y0 + y1) / 2, (z0 + z1) / 2), 0, 0, -tilt)

    bed = [lay(block((x / 4 - 0.004, long / 2, 0.016), (-x + x / 4 + k * x / 2, 0, 0))) for k in range(4)]
    sides = [lay(block((0.020, long / 2, 0.10), (s * x, 0, 0.10))) for s in (1, -1)]
    gate = [_slab(-x, x, y1 - 0.01, y1 + 0.025, z1 - 0.02, z1 + 0.17)]
    legs = [beam((s * (x + 0.06), y1 - 0.12, 0), (s * (x - 0.02), y1 - 0.12, z1 + 0.05), 0.085) for s in (1, -1)] + [beam((-x, y1 - 0.12, z1 - 0.10), (x, y1 - 0.12, z1 - 0.10), 0.07)]
    legs += [beam((-x, y1 - 0.12, 0.25), (x, y1 - 0.12, z1 - 0.16), 0.05), beam((x, y1 - 0.12, 0.25), (-x, y1 - 0.12, z1 - 0.16), 0.05)]
    rng = np.random.default_rng(8)
    lumps: dict[int, list[Mesh]] = {}
    for k in range(22):
        size = rng.uniform(0.06, 0.12)
        lumps.setdefault(int(rng.integers(4)), []).append(lay(stone(500 + k, (size, size * 0.8, size * 0.9), (rng.uniform(-0.34, 0.34), rng.uniform(-long / 2 + 0.1, long / 2 - 0.10), 0.012))))
    gold = [lay(stone(900 + k, (1.3 * r, r, 0.9 * r), (rng.uniform(-0.35, 0.35), rng.uniform(-long / 2 + 0.1, long / 2 - 0.1), 0.014))) for k, r in enumerate(rng.uniform(0.007, 0.017, 14))]
    model = [Part(join(*bed, *gate), BOARDS[1]), Part(join(*sides), TIMBER_DARK), Part(join(*legs), TIMBER), *(Part(join(*m), ROCKS["red"][k]) for k, m in lumps.items()), Part(join(*gold), NUGGET)]
    solids = [_solid(s * (x + 0.02) - 0.05, s * (x + 0.02) + 0.05, y1 - 0.17, y1 - 0.07, 0, z1) for s in (1, -1)]
    for k in range(3):
        a, b = y0 + (y1 - y0) * k / 3, y0 + (y1 - y0) * (k + 1) / 3 + (0.03 if k == 2 else 0)
        high = z0 - (a - y0) * math.tan(tilt)
        solids.append(_solid(-x - 0.02, x + 0.02, a, b, high - 0.26, high + 0.16))
    return tall(Piece("ore chute", model, solids, 1.1, 1.2))


@cache
def loading_bench(w=1.90) -> Piece:
    """A low stage on which ore waits for the wagon."""
    d, h = 0.62, 0.56
    top = [_slab(-w / 2, w / 2, 0.0 + 0.155 * k, 0.155 * k + 0.150, h - 0.05, h) for k in range(4)]
    legs = [beam((x, y, 0), (x, y, h - 0.05), 0.10) for x in (-w / 2 + 0.10, 0.0, w / 2 - 0.10) for y in (0.10, d - 0.10)]
    ties = [beam((-w / 2 + 0.10, d - 0.10, 0.08), (0.0, d - 0.10, h - 0.10), 0.05), beam((w / 2 - 0.10, d - 0.10, 0.08), (0.0, d - 0.10, h - 0.10), 0.05)]
    straps = [_slab(x - 0.025, x + 0.025, d - 0.012, d + 0.006, h - 0.055, h + 0.004) for x in (-w / 2 + 0.12, w / 2 - 0.12)]
    model = [Part(join(*top[::2]), BOARDS[0]), Part(join(*top[1::2]), BOARDS[2]), Part(join(*legs, *ties), TIMBER_DARK), Part(join(*straps), IRON)]
    solids = [_solid(-w / 2, w / 2, 0, d, h - 0.05, h), *(_solid(x - 0.05, x + 0.05, 0.05, d - 0.05, 0, h - 0.05) for x in (-w / 2 + 0.10, 0.0, w / 2 - 0.10))]
    y = d - EDGE
    return Piece("loading bench", merged(model), solids, w, d, tuple(Spot((k * (w / 2 - 0.34), y, h), "medium") for k in (1, 0, -1)))


@cache
def tools() -> Piece:
    """Picks, shovels and a hammer that lean on a rail."""
    model = [Part(join(beam((-0.60, 0.07, 0.78), (0.60, 0.07, 0.78), 0.06), *(beam((s * 0.55, 0.06, 0), (s * 0.55, 0.06, 0.95), 0.07) for s in (1, -1))), TIMBER_DARK)]
    leaning = ("picke_dirty_01", -0.36, 0.05), ("rusted_spade_01", -0.10, -0.03), ("sledgehammer_01", 0.10, 0.06), ("rusted_spade_01", 0.27, 0.02), ("picke_dirty_01", 0.42, -0.04)
    for name, x, aside in leaning:
        model += placed(scan(name, back=False), (x, 0.32, 0.005), 0.0, aside, 0.22)
    return tall(Piece("tools", model, [_solid(-0.60, 0.60, 0.02, 0.36, 0, 0.98)], 1.25, 0.37))


@cache
def railing(w=1.3, broken=False) -> Piece:
    """It keeps visitors from the edge, where it still stands."""
    posts = [beam((x, 0.05, 0), (x + (0.05 if broken and k == 1 else 0), 0.05, 1.0 if not (broken and k == 2) else 0.55), 0.075) for k, x in enumerate((-w / 2 + 0.05, 0.0, w / 2 - 0.05))]
    rails = [beam((-w / 2, 0.05, z), (w / 2 if not broken else 0.12, 0.05, z - (0.10 if broken else 0)), 0.055) for z in (0.52, 0.92)]
    model = [Part(join(*posts), TIMBER_DARK), Part(join(*rails), TIMBER)]
    if broken:
        model.append(Part(beam((0.10, 0.05, 0.80), (0.42, 0.22, 0.02), 0.055), TIMBER))
    return Piece("railing", merged(model), [_solid(-w / 2, w / 2, 0.01, 0.10, 0, 1.0)], w, 0.12)


@cache
def telescope() -> Piece:
    """For a coin one may look into the depths."""
    y = 0.16
    post = [cylinder(0.11, 0.008, (0, y, 0.008), 40), cylinder(0.055, 0.014, (0, y, 0.028), 32, 0.036), cylinder(0.030, 0.54, (0, y, 0.58), 28)]
    bolts = [cylinder(0.009, 0.005, (0.088 * math.cos(a), y + 0.088 * math.sin(a), 0.021), 6) for a in np.arange(4) * math.pi / 2 + 0.4]
    box = rounded_block((0.058, 0.062, 0.050), 0.008, (0, y, 1.155))  # for the coins
    yoke = [_slab(-0.10, 0.10, y - 0.02, y + 0.02, 1.205, 1.213), *(_slab(s * 0.104 - 0.004, s * 0.104 + 0.004, y - 0.02, y + 0.02, 1.205, 1.262) for s in (1, -1))]
    slot = [_slab(-0.020, 0.020, y + 0.061, y + 0.065, 1.160, 1.185), _slab(-0.014, 0.014, y + 0.061, y + 0.068, 1.120, 1.140)]
    model = [Part(join(*post, *yoke), IRON), Part(join(*bolts), RAIL), Part(box, TURQUOISE), Part(join(*slot), BRASS), Part(_slab(-0.0015, 0.0015, y + 0.0645, y + 0.0656, 1.163, 1.182), BLACK)]
    model += placed(scan("vintage_binocular", (0.205, None, None), back=False), (0, y + 0.02, 1.212), 0, 0, 0.10)
    return tall(Piece("telescope", model, [_solid(-0.10, 0.10, y - 0.10, y + 0.10, 0, 0.04), _solid(-0.035, 0.035, y - 0.035, y + 0.035, 0.04, 1.14), _solid(-0.115, 0.115, y - 0.13, y + 0.20, 1.14, 1.32)], 0.25, 0.37))


@cache
def signal_post(lamp=True) -> Piece:
    """A bell that rings, and a lamp that is lit, before the wagon starts."""
    y = 0.10
    model = [Part(join(beam((0, y, 0), (0, y, 1.98), 0.085), beam((0, y, 1.90), (0, y + 0.34, 1.90), 0.055), beam((0, y, 1.62), (0, y + 0.22, 1.88), 0.04)), TIMBER_DARK)]
    bell = turned([(0.0, 0.17), (0.030, 0.165), (0.050, 0.10), (0.062, 0.045), (0.095, 0.0), (0.086, 0.0), (0.052, 0.045), (0.040, 0.10), (0.022, 0.155), (0.0, 0.158)], 22)
    model += [Part(join(moved(bell, (0, y + 0.28, 1.69)), ellipsoid((0.018, 0.018, 0.022), (0, y + 0.28, 1.68), 6, 9)), BRASS)]
    model += [Part(rounded_block((0.075, 0.055, 0.115), 0.012, (0, y + 0.02, 1.38)), BLACK), Part(moved(cylinder(0.052, 0.012, sides=32), (0, y + 0.082, 1.38), 0, 0, math.pi / 2), paint("a8661e", rough=0.12, clear=0.6))]
    model.append(Part(moved(ring(0.055, 0.007, sides=32, around=8), (0, y + 0.082, 1.38), 0, 0, math.pi / 2), RAIL))
    model += [Part(join(*(block((0.046, 0.003, 0.030), (0, y + 0.044, z)) for z in (0.45, 0.65, 0.85))), YELLOW)]
    return tall(Piece("signal", model, [_solid(-0.05, 0.05, y - 0.05, y + 0.05, 0, 1.98), _solid(-0.08, 0.08, y - 0.03, y + 0.09, 1.26, 1.50)], 0.2, 0.45))


# ---------------------------------------------------------------- the engine house


def _bricks(x0, x1, z0, z1, y, seed=0, hole=None) -> Model:
    """A layer of bricks that ends at y."""
    rng = np.random.default_rng(seed)
    tones = [real("red_sand", c, wide=0.5, bump=1.5) for c in ("7c4b3b", "6b3f31", "8d5a46")]
    found: list[list[Mesh]] = [[], [], []]
    rows = round((z1 - z0) / 0.078)
    for j in range(rows):
        z = z0 + (z1 - z0) * j / rows
        x = x0 - (0.12 if j % 2 else 0.0)
        while x < x1 - 0.01:
            a, b = max(x, x0), min(x + 0.24, x1)
            if hole and a < hole[1] and b > hole[0] and hole[2] - 0.04 < z + 0.04 < hole[3]:
                a, b = (a, min(b, hole[0])) if a < hole[0] else (max(a, hole[1]), b)
            if b - a > 0.02:
                found[rng.integers(3)].append(_slab(a + 0.004, b - 0.004, y - 0.05, y + rng.uniform(-0.004, 0.004), z + 0.004, z + (z1 - z0) / rows - 0.004))
            x += 0.24
    return [Part(join(*m), c) for m, c in zip(found, tones) if m]


def _gauge(at, r=0.075, turn=0.6) -> Model:
    x, y, z = at
    face = moved(cylinder(r, 0.010, sides=22), (x, y, z), 0, 0, math.pi / 2)
    rim = moved(ring(r, 0.010, sides=24, around=7), (x, y + 0.008, z), 0, 0, math.pi / 2)
    marks = [moved(block((0.002, 0.001, 0.009), (0, 0, 0.80 * r)), (x, y + 0.0115, z), 0, a) for a in np.linspace(-2.2, 2.2, 9)]
    needle = moved(block((0.0035, 0.001, 0.36 * r), (0, 0, 0.30 * r)), (x, y + 0.0125, z), 0, turn)
    return [Part(face, CREAM), Part(rim, BRASS), Part(join(*marks), DARK), Part(needle, BRICK)]


@cache
def boiler() -> Piece:
    """It makes steam for the engine that pulls the wagon."""
    x, y, z, r = 1.18, 0.60, 1.02, 0.44
    front = y + r + 0.06
    iron, dark = real("worn_metal_teal", wide=1.6), real("Rust004", "2f211b")
    model = [Part(_slab(-x, x, 0.04, front - 0.05, 0, 0.60), real("castle_brick_07", "5f3a2c")), *_bricks(-x, x, 0.0, 0.62, front, 3, (-0.30, 0.30, 0.12, 0.47))]
    model += [Part(_slab(-0.30, 0.30, front - 0.055, front - 0.045, 0.12, 0.47), real("Lava004", "ff6a1f", glow=2.4, wide=0.6)), Part(join(*(cylinder(0.009, 0.175, (gx, front - 0.012, 0.295), 8) for gx in np.linspace(-0.24, 0.24, 7))), DARK)]
    door = [Part(_slab(0.0, 0.30, -0.012, 0.012, 0.13, 0.46, 0.008), IRON), Part(ellipsoid((0.02, 0.02, 0.02), (0.25, 0.03, 0.30), 6, 9), BRASS)]
    model += placed(door, (0.32, front + 0.015, 0), 0.9)
    drum = moved(cylinder(r, x - 0.04, sides=34), (0, y, z), 0, math.pi / 2)
    ends = [moved(ellipsoid((r, r, 0.10), (0, 0, 0), 10, 28), (s * (x - 0.04), y, z), 0, math.pi / 2) for s in (1, -1)]
    model.append(Part(join(drum, *ends), iron))
    straps = [moved(ring(r + 0.004, 0.012, sides=34, around=6), (sx, y, z), 0, math.pi / 2) for sx in (-x + 0.08, -0.40, 0.40, x - 0.08)]
    rivets = [block((0.010, 0.010, 0.010), (sx + d, y + (r + 0.008) * math.sin(a), z + (r + 0.008) * math.cos(a))) for sx in (-x + 0.08, -0.40, 0.40, x - 0.08) for d in (-0.035, 0.035) for a in np.linspace(-0.2, 2.2, 11)]
    model += [Part(join(*straps), RUST), Part(join(*rivets), dark)]
    stack = [cylinder(0.13, 0.62, (-0.72, y, 2.02), 20), cylinder(0.17, 0.03, (-0.72, y, 1.50), 20)]
    dome = [cylinder(0.15, 0.09, (0.10, y, z + r + 0.04), 20), ellipsoid((0.15, 0.15, 0.10), (0.10, y, z + r + 0.13), 8, 20)]
    model += [Part(join(*stack), dark), Part(join(*dome), BRASS)]
    pipe = [(0.72, y, z + r - 0.03), (0.72, y, 1.78), (0.72, y - 0.02, 1.86), (0.80, y - 0.06, 1.92), (1.00, y - 0.06, 1.92), (1.35, y - 0.06, 1.92)]
    valve = [moved(ring(0.060, 0.009, sides=18, around=6), (0.72, y + 0.09, 1.66), 0, 0, math.pi / 2), moved(cylinder(0.010, 0.045, sides=8), (0.72, y + 0.05, 1.66), 0, 0, math.pi / 2)]
    model += [Part(tube(pipe, 0.035, 12), COPPERISH), Part(join(*valve), BRICK)]
    model += [*_gauge((-0.16, y + r - 0.02, z + 0.20), 0.080, 0.9), *_gauge((0.16, y + r - 0.02, z + 0.20), 0.080, -1.1)]
    glow = Glow((0.0, front - 0.002, 0.27), 0.040, (1.0, 0.42, 0.14), 90000)
    solids = [_solid(-x, x, 0.0, front, 0, 0.62), _solid(-x - 0.05, x + 0.05, y - r + 0.05, y + r - 0.02, 0.62, z + r), _solid(-0.88, -0.56, y - 0.15, y + 0.15, z + r, 2.6), _solid(0.32, 0.54, front, front + 0.24, 0.12, 0.47)]
    return tall(Piece("boiler", model, solids, 2.5, 1.2, (), (glow,)))


WHEEL = 0.80  # radius of the winding wheel
WHEEL_AT = (0.0, 0.80, 1.10)  # its middle, in the piece that carries it


def winding_wheel() -> Model:
    """Around the origin, in the x-z plane. It turns while the wagon runs."""
    rim = [moved(ring(WHEEL, 0.040, sides=44, around=8), (0, 0, 0), 0, 0, math.pi / 2)]
    lips = [moved(ring(WHEEL + 0.030, 0.016, sides=44, around=6), (0, dy, 0), 0, 0, math.pi / 2) for dy in (0.038, -0.038)]
    spokes = [beam((0.06 * math.cos(a), 0, 0.06 * math.sin(a)), ((WHEEL - 0.02) * math.cos(a), 0, (WHEEL - 0.02) * math.sin(a)), 0.046, 0.034) for a in np.arange(8) * math.tau / 8 + 0.2]
    hub = [moved(cylinder(0.105, 0.075, sides=20), (0, 0, 0), 0, 0, math.pi / 2)]
    bolts = [moved(cylinder(0.014, 0.012, sides=8), (0.072 * math.cos(a), 0.08, 0.072 * math.sin(a)), 0, 0, math.pi / 2) for a in np.arange(6) * math.tau / 6]
    return merged([Part(join(*rim, *spokes), BRICK), Part(join(*lips, *bolts), IRON), Part(join(*hub), RUST_DARK)])


@cache
def winding_engine() -> Piece:
    """The frame, drum and cable. The wheel itself is drawn by who turns it."""
    x, y, z = WHEEL_AT
    legs = [beam((s * 0.52, yy, 0), (s * 0.05, yy, z + 0.04), 0.10) for s in (1, -1) for yy in (0.16, 0.62)]
    legs += [beam((-0.36, yy, 0.42), (0.36, yy, 0.42), 0.07) for yy in (0.16, 0.62)] + [beam((s * 0.52, 0.10, 0.05), (s * 0.52, 0.98, 0.05), 0.10) for s in (1, -1)]
    axle = moved(cylinder(0.038, 0.44, sides=14), (0, 0.50, z), 0, 0, math.pi / 2)
    drum = [moved(cylinder(0.24, 0.17, sides=26), (0, 0.39, z), 0, 0, math.pi / 2), *(moved(cylinder(0.32, 0.012, sides=28), (0, yy, z), 0, 0, math.pi / 2) for yy in (0.215, 0.565))]
    cable = [moved(ring(0.252, 0.013, sides=26, around=5), (0, yy, z), 0, 0, math.pi / 2) for yy in np.linspace(0.24, 0.54, 11)]
    line = tube([(0.25, 0.45, z), (0.40, 0.45, 1.9), (0.44, 0.45, 2.40)], 0.012, 6)
    pulley = [moved(ring(0.11, 0.02, sides=20, around=6), (0.55, 0.45, 2.42), 0, 0, math.pi / 2), moved(cylinder(0.03, 0.05, sides=10), (0.55, 0.45, 2.42), 0, 0, math.pi / 2), _slab(0.52, 0.58, 0.41, 0.49, 2.42, 2.6)]
    levers = [beam((0.92 + 0.10 * k, 0.55, 0.12), (0.92 + 0.10 * k, 0.55 + 0.16 * (k - 1), 0.98), 0.026) for k in range(3)]
    grips = [ellipsoid((0.026, 0.026, 0.040), (0.92 + 0.10 * k, 0.55 + 0.17 * (k - 1), 1.01), 7, 10) for k in range(3)]
    model = [
        Part(join(*legs), TIMBER_DARK), Part(join(axle, *drum, *pulley), IRON), Part(join(*cable, line), real("Metal063", "77756f", rough=0.4)),
        Part(join(*levers, _slab(0.84, 1.20, 0.36, 0.74, 0.0, 0.14)), IRON), *(Part(g, c) for g, c in zip(grips, (BRICK, YELLOW, TURQUOISE))),
    ]
    solids = [_solid(-0.55, 0.55, 0.08, 0.68, 0, 1.45), _solid(-0.86, 0.86, 0.74, 0.88, 0.25, 1.95), *(_solid(s * 0.52 - 0.05, s * 0.52 + 0.05, 0.08, 0.98, 0, 0.12) for s in (1, -1)), _solid(0.84, 1.20, 0.34, 0.76, 0, 1.03)]
    return tall(Piece("winding engine", model, solids, 1.9, 1.0))


@cache
def workbench() -> Piece:
    w, d, h = 1.80, 0.64, 0.86
    top = [_slab(-w / 2, w / 2, 0.16 * k, 0.16 * k + 0.156, h - 0.06, h) for k in range(4)]
    legs = [_slab(s * (w / 2 - 0.10) - 0.045, s * (w / 2 - 0.10) + 0.045, y, y + 0.09, 0, h - 0.06) for s in (1, -1) for y in (0.03, d - 0.12)] + [_slab(-w / 2 + 0.10, w / 2 - 0.10, 0.06, d - 0.06, 0.20, 0.23)]
    model = [Part(join(*top), BOARDS[0]), Part(join(*legs), TIMBER_DARK)]
    vice = [_slab(0.60, 0.74, d - 0.20, d + 0.04, h, h + 0.05), _slab(0.60, 0.74, d - 0.08, d - 0.05, h + 0.05, h + 0.13), _slab(0.60, 0.74, d + 0.01, d + 0.04, h + 0.05, h + 0.13), moved(cylinder(0.008, 0.09, sides=8), (0.67, d + 0.12, h + 0.05), 0, math.pi / 2)]
    board = [_slab(-0.80, 0.80, 0.0, 0.02, 1.16, 1.86)]
    model += [Part(join(*vice), TURQUOISE_DARK), Part(join(*board), BOARDS[3])]
    hung = [_slab(x - 0.012, x + 0.012, 0.022, 0.040, 1.26, 1.62) for x in (-0.62, -0.46, 0.46)] + [_slab(-0.68, -0.56, 0.022, 0.045, 1.60, 1.68), moved(ring(0.035, 0.010, sides=14, around=6), (-0.46, 0.032, 1.66), 0, 0, math.pi / 2), moved(ring(0.10, 0.012, sides=22, around=6), (0.02, 0.032, 1.56), 0, 0, math.pi / 2), _slab(0.40, 0.52, 0.022, 0.034, 1.60, 1.74)]
    crate = [_slab(-0.70, -0.30, 0.10, 0.46, 0.23, 0.50), _slab(0.10, 0.55, 0.12, 0.50, 0.23, 0.44)]
    model += [Part(join(*hung), real("Metal038", "6f7173", rough=0.36)), Part(join(*crate), BOARDS[2])]
    solids = [_solid(-w / 2, w / 2, 0, d, h - 0.06, h), *(_solid(s * (w / 2 - 0.10) - 0.045, s * (w / 2 - 0.10) + 0.045, 0.03, d - 0.03, 0, h - 0.06) for s in (1, -1)), _solid(-w / 2 + 0.10, w / 2 - 0.10, 0.06, d - 0.06, 0.20, 0.50), _solid(0.58, 0.76, d - 0.20, d + 0.04, h, h + 0.13)]
    y = d - EDGE
    return tall(Piece("workbench", model, solids, w, d, (Spot((-0.56, y, h), "medium"), Spot((-0.02, y, h), "medium"))))


@cache
def pipes(wide: float, seed=0) -> Piece:
    """Steam pipes high on a wall, with valves and gauges."""
    rng = np.random.default_rng(seed)
    x = wide / 2
    lines = [(2.36, 0.045, COPPERISH), (2.20, 0.032, IRON), (2.06, 0.024, BRASS)]
    model: Model = []
    for z, r, colour in lines:
        model.append(Part(moved(cylinder(r, x, sides=12), (0, 0.075, z), 0, math.pi / 2), colour))
        model.append(Part(join(*(moved(cylinder(r + 0.014, 0.018, sides=12), (a, 0.075, z), 0, math.pi / 2) for a in np.arange(-x + rng.uniform(0.2, 0.5), x, 0.95))), RUST_DARK))
    model.append(Part(join(*(_slab(a - 0.02, a + 0.02, 0.0, 0.10, 2.00, 2.44) for a in np.arange(-x + 0.15, x, 1.3))), TIMBER_DARK))
    at = rng.uniform(-0.4, 0.4) * wide / 2
    model += [*_gauge((at, 0.12, 1.86), 0.085, 0.5), Part(cylinder(0.012, 0.08, (at, 0.085, 1.98), 8), BRASS)]
    model.append(Part(moved(ring(0.075, 0.011, sides=20, around=6), (at + 0.6, 0.17, 2.20), 0, 0, math.pi / 2), BRICK))
    return Piece("pipes", [], [], wide, 0.2, high=merged(model))


# ---------------------------------------------------------------- the horse's home, and where it runs


@cache
def hay(seed=0) -> Piece:
    """Three bales of straw."""
    straw = [real("thatch_roof_angled", c, rough=0.9, wide=0.45) for c in ("a68c55", "967c48", "b59b63")]
    rng = np.random.default_rng(seed)
    half = np.array([0.43, 0.23, 0.175])
    model: Model = []
    for k, (x, y, z, yaw) in enumerate(((-0.46, 0.26, 0, 0.05), (0.46, 0.27, 0, -0.06), (0.02, 0.27, 0.36, 0.10))):
        body = rounded_block(tuple(half - 0.006), 0.05, (0, 0, half[2]), 5)
        way = rng.choice(3, 2600, p=(0.22, 0.38, 0.40))  # the side of the bale on which each straw lies
        sign_, at = rng.choice([-1.0, 1.0], len(way)), rng.uniform(-1, 1, (len(way), 3)) * (half - 0.012)
        sign_[way == 2] = np.abs(sign_[way == 2])  # none below
        rows = np.arange(len(way))
        at[rows, way] = sign_ * (half[way] - 0.010)
        to = rng.normal(0, 1, at.shape) * (1.0, 0.34, 0.34)
        to[rows, way] = sign_ * rng.uniform(0.02, 0.30, len(way)) * np.linalg.norm(to, axis=1)
        loose = blades(at + (0, 0, half[2]), to, rng.uniform(0.03, 0.10, len(way)), rng)
        cut = len(loose[1]) // 2
        cords = [tube([(cx, -half[1] - 0.001, 0.004), (cx, -half[1] - 0.001, 2 * half[2] - 0.004), (cx, half[1] + 0.001, 2 * half[2] - 0.004), (cx, half[1] + 0.001, 0.004)], 0.0035, 6) for cx in (-0.20, 0.20)]
        parts = [Part(body, straw[k]), Part((loose[0], loose[1][:cut]), straw[(k + 1) % 3]), Part((loose[0], loose[1][cut:]), paint("c4a869", rough=0.85)), Part(join(*cords), real("Rope001", "77603c"))]
        model += placed(parts, (x, y, z), yaw)
    at = np.column_stack([rng.uniform(-1.0, 1.0, 420), 0.46 + np.abs(rng.normal(0, 0.22, 420)), rng.uniform(0.009, 0.016, 420)])
    to = np.column_stack([rng.normal(0, 1, (420, 2)), rng.normal(0, 0.04, 420)])
    wisps = blades(at, to, rng.uniform(0.04, 0.12, 420), rng, 0.0018)
    model.append(Part(wisps, paint("b0955a", rough=0.9)))
    return Piece("hay", merged(model), [_solid(-0.90, 0.90, 0.02, 0.50, 0, 0.35), _solid(-0.40, 0.45, 0.03, 0.50, 0.35, 0.71)], 1.85, 0.52)


@cache
def pony_ride() -> Piece:
    """The stand at which the horse once rocked for a coin. Its place is in front, at y = 1.5."""
    model: Model = []
    x = 1.25
    model += boards(-x, x, 0.0, 1.05, 0.02, 0.05, 0.18, 6, [real("painted_wood_turquoise"), FRAMES])
    sun = [drawn([(0.62 * math.cos(a - 0.07), 1.08 + 0.62 * math.sin(a - 0.07)), (0.98 * math.cos(a - 0.05), 1.08 + 0.98 * math.sin(a - 0.05)), (0.98 * math.cos(a + 0.05), 1.08 + 0.98 * math.sin(a + 0.05)), (0.62 * math.cos(a + 0.07), 1.08 + 0.62 * math.sin(a + 0.07))], 0.058) for a in np.linspace(0.12, math.pi - 0.12, 9)]
    half = drawn([(0.55 * math.cos(a), 1.08 + 0.55 * math.sin(a)) for a in np.linspace(0, math.pi, 18)], 0.058)
    model += [*boards(-x, x, 1.05, 2.06, 0.02, 0.05, 0.25, 7, [BRICK, real("painted_wood_brick", "66392c")], lying=True), Part(join(half, *sun), real("painted_wood_yellow", "c79c4a"))]
    model += awning(1.25, (0.05, 2.36), (1.03, 2.16), 0.15, (CLOTH[0], CLOTH[2]), 10, TIMBER_DARK, True)
    posts = [beam((s * x, 0.98, 0), (s * x, 0.98, 2.16), 0.07) for s in (1, -1)]
    fence = [beam((s * x, 0.10, z), (s * x, 0.96, z), 0.05) for s in (1, -1) for z in (0.45, 0.80)]
    model.append(Part(join(*posts, *fence), TIMBER_DARK))
    model += sign("PONY RIDES", 0.165, OCHRE, BRICK, TIMBER_DARK, (0, 0.06, 1.90), 0.6)
    coin = [_slab(-1.02, -0.74, 0.80, 1.00, 0, 0.78, 0.02)]
    model += [Part(join(*coin), BRICK), Part(join(_slab(-0.92, -0.84, 1.0, 1.006, 0.62, 0.635), _slab(-0.98, -0.78, 1.0, 1.004, 0.20, 0.32)), BRASS), Part(writing("25", 0.13, (-0.88, 1.004, 0.41)), CREAM)]
    solids = [_solid(-x, x, 0, 0.08, 0, 2.1), *(_solid(s * x - 0.04, s * x + 0.04, 0.05, 1.02, 0, 0.9) for s in (1, -1)), *(_solid(s * x - 0.04, s * x + 0.04, 0.94, 1.02, 0.9, 2.1) for s in (1, -1)), _solid(-1.02, -0.74, 0.80, 1.0, 0, 0.78)]
    return tall(Piece("pony ride", model, solids, 2.6, 1.1))


@cache
def torn_gate() -> Piece:
    """What is left of the gate through which it broke. It lies flat on the floor."""
    rng = np.random.default_rng(3)
    planks = [moved(block((rng.uniform(0.35, 0.55), 0.055, 0.010)), (rng.uniform(-0.25, 0.25), 0.13 * k - 0.3, 0.012 + 0.006 * (k % 2)), rng.uniform(-0.25, 0.25)) for k in range(6)]
    brace = moved(block((0.52, 0.04, 0.008)), (0, 0, 0.030), 0.75)
    chips = [moved(prism([(0, 0), (rng.uniform(0.06, 0.16), 0.01), (0.02, 0.03)], 0, 0.010), (rng.uniform(-1.0, 1.0), rng.uniform(-0.5, 0.5), 0.004), rng.uniform(0, 6)) for _ in range(16)]
    return Piece("torn gate", merged([Part(join(*planks), BOARDS[0]), Part(join(brace, *chips), BOARDS[2])]), [], 1.2, 0.9)


@cache
def battered_wall(wide=1.90) -> Piece:
    """The end of the tunnel, where it hits the wall every time."""
    rng = np.random.default_rng(11)
    x = wide / 2
    model = boards(-x, x, 0.0, 2.2, 0.10, 0.16, 0.19, 12, BOARDS)
    centre = np.array([0.0, 0.85])
    for k in range(15):  # splinters around a hole
        a = k * math.tau / 15 + rng.uniform(-0.1, 0.1)
        far, near = rng.uniform(0.42, 0.70), rng.uniform(0.16, 0.24)
        p, q = centre + far * np.array([math.cos(a), math.sin(a)]), centre + near * np.array([math.cos(a), math.sin(a)])
        side = 0.055 * np.array([-math.sin(a), math.cos(a)])
        v, f = drawn([tuple(q), tuple(p - side), tuple(p + side)], 0.0)
        v = v + np.array([0, 0.18, 0]) + np.outer(np.where(np.linalg.norm(v[:, [0, 2]] * (-1, 1) - centre, axis=1) < 0.3, 1.0, 0.0), (0, 0.09, 0))
        model.append(Part((v, f), BOARDS[2] if k % 2 else TIMBER_PALE))
    model.append(Part(drawn([(centre[0] + r * math.cos(a), centre[1] + r * math.sin(a)) for a, r in zip(np.arange(16) * math.tau / 16, rng.uniform(0.22, 0.40, 16))], 0.171), paint("120d0b", rough=1.0)))
    beams = [beam((-x, 0.20, 0.30), (-0.55, 0.20, 1.35), 0.09), beam((x, 0.20, 0.30), (0.55, 0.20, 1.35), 0.09), beam((-x, 0.20, 1.75), (x, 0.20, 1.72), 0.12)]
    marks = [moved(ring(0.055, 0.010, sides=14, around=5), (mx, 0.172, mz), 0, 0, math.pi / 2) for mx, mz in ((-0.62, 1.55), (0.66, 0.55), (0.52, 1.52), (-0.66, 0.20))]
    model += [Part(join(*beams), TIMBER_DARK), Part(join(*marks), DARK)]
    return tall(Piece("battered wall", model, [_solid(-x, x, 0, 0.18, 0, 2.2)], wide, 0.3))


@cache
def hopper() -> Piece:
    """Where ore is sorted by size."""
    y = 0.62
    funnel = moved(cylinder(0.16, 0.38, sides=4, top_radius=0.78), (0, y, 1.62), math.pi / 4)
    spout = _slab(-0.13, 0.13, y - 0.13, y + 0.13, 1.02, 1.26)
    legs = [beam((a * 0.50, y + b * 0.50, 0), (a * 0.46, y + b * 0.46, 1.90), 0.075) for a in (1, -1) for b in (1, -1)] + [beam((-0.48, y + b * 0.48, 0.30), (0.48, y + b * 0.48, 1.20), 0.045) for b in (1, -1)]
    pile = heap(5, 0.36, 0.42, "red").model
    model = [Part(faceted(funnel), RUST), Part(join(spout), IRON), Part(join(*legs), TIMBER_DARK), *placed(pile, (0, y - 0.36, 0))]
    solids = [_solid(a * 0.48 - 0.05, a * 0.48 + 0.05, y + b * 0.48 - 0.05, y + b * 0.48 + 0.05, 0, 1.9) for a in (1, -1) for b in (1, -1)] + [_solid(-0.40, 0.40, y - 0.40, y + 0.40, 0, 0.30), _solid(-0.35, 0.35, y - 0.35, y + 0.35, 1.02, 2.0)]
    return tall(Piece("hopper", model, solids, 1.15, 1.15))


# ---------------------------------------------------------------- small things on floors and ceilings


@cache
def rafters(wide=5.9, deep=5.9, count=4, seed=0, z=2.46) -> Piece:
    """Beams under a ceiling, along x."""
    rng = np.random.default_rng(seed)
    beams = [beam((-wide / 2, y, z + rng.uniform(-0.02, 0.02)), (wide / 2, y + rng.uniform(-0.03, 0.03), z + rng.uniform(-0.02, 0.02)), 0.17, 0.15) for y in np.linspace(-deep / 2 + 0.7, deep / 2 - 0.7, count)]
    return Piece("rafters", [], [], wide, deep, high=[Part(join(*beams), TIMBER_DARK)])


def _crumbs(x: np.ndarray, y: np.ndarray, rng, amount: float) -> np.ndarray:
    """Small unevenness of loose ground."""
    ways = rng.normal(0, 1, (7, 2)) * rng.uniform(45, 130, (7, 1))
    return amount * sum(np.sin(a * x + b * y + p) for (a, b), p in zip(ways, rng.uniform(0, 7, 7))) / 3.5


@cache
def tyre_tracks(long=2.6) -> Piece:
    """What a truck left in the sand, along y: its treads are pressed in, and sand is pushed up beside them."""
    rng, colour = np.random.default_rng(6), GROUNDS["sand"]
    x, y = np.meshgrid(np.linspace(-0.20, 0.20, 53), np.linspace(-long / 2 - 0.15, long / 2 + 0.15, round((long + 0.3) / 0.0105)), indexing="ij")
    found = []
    for s in (1, -1):
        crumbs = _crumbs(x, y, rng, 0.0022)
        swing = 0.012 * np.sin(1.7 * y + s) + 0.004 * np.sin(6.1 * y)
        away = np.abs(x)
        lugs = 0.5 + 0.5 * np.tanh(3.5 * np.sin(math.tau * (y + 0.62 * away + 0.021 * np.sign(x)) / 0.088))
        tread = 0.0082 + 0.0062 * np.where(away < 0.013, 0.8, lugs)
        z = np.where(away < 0.128, tread, 0.0075)
        z = z + 0.0125 * np.exp(-(((away - 0.146) / 0.017) ** 2)) * (0.75 + 0.25 * np.sin(9 * y + 2 * s) * np.sin(23 * y)) + crumbs
        out = np.clip((0.20 - away) / 0.038, 0, 1) * np.clip((long / 2 + 0.15 - np.abs(y)) / 0.40, 0, 1)
        z = -0.004 + (z + 0.004) * out * out * (3 - 2 * out)
        grid = np.dstack([s * 0.78 + x + swing, y, z])
        found.append(sheet(grid, normals_of(grid), grid[..., :2] / wide_of(colour), False))
    return Piece("tracks", [Part(mesh, colour) for mesh in found], [], 1.96, long)


@cache
def hoof_prints(long=9.0, seed=0) -> Piece:
    """Along x, in the dust."""
    rng, colour = np.random.default_rng(seed), GROUNDS["earth"]
    a, b = np.meshgrid(np.linspace(-0.125, 0.125, 23), np.linspace(-0.110, 0.110, 21), indexing="ij")
    model: Model = []
    for x in np.arange(-long / 2, long / 2, 0.34):
        for s in (1, -1):
            at = (x + rng.uniform(-0.06, 0.06), s * 0.16 + rng.uniform(-0.08, 0.08), 0.0)
            far, turn = np.hypot(a / 0.062, b / 0.054), np.abs(np.arctan2(b, a))
            shoe = np.exp(-(((far - 0.86) / 0.17) ** 4)) * np.clip((2.45 - turn) / 0.25, 0, 1)  # open behind
            z = 0.0125 - 0.0065 * shoe + 0.0055 * np.exp(-(((far - 1.24) / 0.16) ** 2)) * (1 + 0.5 * np.sin(3 * turn + s)) + _crumbs(a, b, rng, 0.0016)
            out = np.clip((1.95 - far) / 0.55, 0, 1)
            grid = np.dstack([a, b, -0.004 + (z + 0.004) * out * out * (3 - 2 * out)])
            uv = (grid[..., :2] + at[:2]) / wide_of(colour)
            model += placed([Part(sheet(grid, normals_of(grid), uv), colour)], at, rng.uniform(-0.25, 0.25))
    return Piece("prints", merged(model), [], long, 0.5)


@cache
def cable_drum(r=0.46, wide=0.50) -> Piece:
    """A drum of steel cable that lies on its rims."""
    y = 0.02 + r

    def along(mesh, x):
        return moved(mesh, (x, y, r), 0, math.pi / 2)

    rims = [along(cylinder(r, 0.022, sides=30), s * (wide / 2 - 0.022)) for s in (1, -1)]
    planks = [moved(block((0.006, 0.010, r - 0.03)), (s * (wide / 2 + 0.003), y + d, r)) for s in (1, -1) for d in (-0.18, 0.0, 0.18)]
    coils = [along(ring(0.60 * r + 0.012 * (k % 2), 0.016, sides=26, around=5), x) for k, x in enumerate(np.arange(-wide / 2 + 0.062, wide / 2 - 0.05, 0.031))]
    core = along(cylinder(0.60 * r, wide / 2 - 0.044, sides=26), 0.0)
    hubs = [along(cylinder(0.075, 0.010, sides=14), s * (wide / 2 + 0.008)) for s in (1, -1)]
    end = tube([(0.10, y + 0.58 * r, r), (0.11, y + 0.66 * r, 0.10), (0.16, y + 0.62, 0.018), (0.34, y + 0.70, 0.016), (0.42, y + 0.62, 0.016)], 0.010, 6)
    model = [Part(join(*rims), BOARDS[1]), Part(join(*planks), TIMBER_DARK), Part(join(*coils, core, end), real("Metal063", "77756f", rough=0.4)), Part(join(*hubs), IRON)]
    solids = [_solid(-wide / 2, wide / 2, y - 0.72 * r, y + 0.72 * r, 0, 2 * r - 0.05), _solid(-wide / 2, wide / 2, y - r, y + r, 0.28 * r, 1.72 * r)]
    return tall(Piece("cable drum", model, solids, wide, 2 * r))


@cache
def barrels(seed=0) -> Piece:
    """Two barrels, one of them with something strong in it."""
    model: Model = []
    for k, (x, y) in enumerate(((-0.27, 0.27), (0.27, 0.28))):
        model += placed(scan("wine_barrel_01", (0.52, 0.52, 0.70), back=False), (x, y, 0), 1.3 * seed + 2.1 * k)
    model.append(Part(writing("XXX", 0.12, (0.27, 0.28, 0.29), bent=0.264), CREAM))
    return Piece("barrels", merged(model), [_solid(-0.49, 0.49, 0.06, 0.49, 0, 0.70)], 1.02, 0.54)
