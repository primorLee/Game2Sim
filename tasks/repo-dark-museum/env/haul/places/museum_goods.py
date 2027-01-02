"""The small works of art that can be carried out of the dark museum, and how soft shapes are made.

Names, values, masses and toughness are those of the goods that the dark museum of R.E.P.O. holds. What
they look like is our own. Every thing stands on z = 0 and looks along x.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from functools import cached_property

import numpy as np

from haul.paint import paint
from haul.places import museum_fine as fine
from haul.rules import DELICATE, GLASS, NORMAL, STURDY, THIN, Toughness
from haul.shapes import Box, Mesh, Model, Part, block, cylinder, ellipsoid, join, merged, moved, ring, rounded_block, scaled, tube, upright
from haul.things import DARK, EMERALD, GOLD, SILVER, URANIUM, Hold, Kind, ball, full, hollow, smooth, stack

# ---------------------------------------------------------------- soft shapes

Field = Callable[[np.ndarray], np.ndarray]  # how far points are from a surface, below zero inside


def egg(radii, center=(0, 0, 0), yaw=0.0, lean=0.0, roll=0.0) -> Field:
    radii, center = np.broadcast_to(np.asarray(radii, dtype=float), 3), np.asarray(center, dtype=float)
    axes = moved((np.eye(3), None), yaw=yaw, lean=lean, roll=roll)[0]

    def far(points):
        inside = (points - center) @ axes.T
        one, two = np.linalg.norm(inside / radii, axis=1), np.linalg.norm(inside / radii**2, axis=1)
        return np.where(two < 1e-9, -radii.min(), one * (one - 1) / np.maximum(two, 1e-9))

    return far


def limb(start, end, radius: float, last: float | None = None) -> Field:
    """A round bar with round ends."""
    start, way = np.asarray(start, dtype=float), np.subtract(end, start).astype(float)
    last = radius if last is None else last

    def far(points):
        along = np.clip((points - start) @ way / (way @ way), 0, 1)
        return np.linalg.norm(points - start - along[:, None] * way, axis=1) - (radius + along * (last - radius))

    return far


def chain(points, radii) -> list[Field]:
    """Bars one after another, as in a finger."""
    radii = np.broadcast_to(np.asarray(radii, dtype=float), len(points))
    return [limb(a, b, r, s) for a, b, r, s in zip(points, points[1:], radii, radii[1:])]


def soft(within: float, *fields: Field) -> Field:
    """All of them, flowing together where they are so close."""

    def far(points):
        total = fields[0](points)
        for field in fields[1:]:
            other = field(points)
            near = np.maximum(within - np.abs(total - other), 0) / within
            total = np.minimum(total, other) - near * near * within / 4
        return total

    return far


def without(field: Field, other: Field, within: float) -> Field:
    """The first one with the second one carved out of it."""

    def far(points):
        a, b = field(points), other(points)
        near = np.maximum(within - np.abs(a + b), 0) / within
        return np.maximum(a, -b) + near * near * within / 4

    return far


def broken(field: Field, at, normal, rough: float, seed: int = 0) -> Field:
    """Only what is behind a plane, with a rough edge as of stone that broke."""
    at, normal = np.asarray(at, dtype=float), np.asarray(normal, dtype=float) / np.linalg.norm(normal)
    rng = np.random.default_rng(seed)
    waves, shift = rng.normal(size=(6, 3)) * 1.1 / rough, rng.uniform(0, math.tau, 6)

    def far(points):
        return np.maximum(field(points), (points - at) @ normal + rough * np.mean(np.sin(points @ waves.T + shift), axis=1) * 1.6)

    return far


def melted(field: Field, low, high, step: float) -> Mesh:
    """The surface of a field: a net with one point in every cell of a grid that it goes through."""
    low = np.asarray(low, dtype=float)
    count = np.ceil((np.asarray(high, dtype=float) - low) / step).astype(int) + 1
    grid = np.stack(np.meshgrid(*(np.arange(n) for n in count), indexing="ij"), axis=-1)
    value = field(low + step * grid.reshape(-1, 3)).reshape(count)
    total, hits = np.zeros((*(count - 1), 3)), np.zeros(count - 1)
    crossed = []
    for axis in range(3):
        order = axis, (axis + 1) % 3, (axis + 2) % 3
        lined = np.moveaxis(value, order, (0, 1, 2))
        a, b = lined[:-1], lined[1:]
        cross = (a < 0) != (b < 0)
        part = np.where(cross, a / np.where(cross, a - b, 1.0), 0.0)
        sums, sizes = np.moveaxis(total, order, (0, 1, 2)), np.moveaxis(hits, order, (0, 1, 2))
        for u in (0, 1):
            for w in (0, 1):
                here = (slice(None), slice(u, u + lined.shape[1] - 1), slice(w, w + lined.shape[2] - 1))
                sums[..., order[0]] += part[here]
                sums[..., order[1]] += u * cross[here]
                sums[..., order[2]] += w * cross[here]
                sizes += cross[here]
        crossed.append((order, cross, a < 0))
    used = hits > 0
    number = np.full(hits.shape, -1)
    number[used] = np.arange(int(used.sum()))
    points = low + step * (np.argwhere(used) + total[used] / hits[used][:, None])
    faces = []
    for order, cross, first in crossed:
        cells = np.moveaxis(number, order, (0, 1, 2))
        i, j, k = (np.argwhere(cross[:, 1:-1, 1:-1]) + (0, 1, 1)).T
        around = np.column_stack([cells[i, j - 1, k - 1], cells[i, j, k - 1], cells[i, j, k], cells[i, j - 1, k]])
        turned_round = ~first[i, j, k]
        around[turned_round] = around[turned_round][:, ::-1]
        faces += [around[:, [0, 1, 2]], around[:, [0, 2, 3]]]
    return points, np.vstack(faces)


def cut(mesh: Mesh, at: float, axis: int = 2) -> tuple[Mesh | None, Mesh | None]:
    """What of a closed mesh is below a plane, and what is above it. Both are closed again."""
    points, faces = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    off = points[:, axis] - (at + 1.3e-6)
    if off.max() <= 0:
        return mesh, None
    if off.min() >= 0:
        return None, mesh
    halves = []
    for side in (-1, 1):
        kept = side * off > 0
        count = kept[faces].sum(axis=1)
        more, triangles, made, lid = list(points), [*map(tuple, faces[count == 3])], {}, {}

        def between(a, b):
            key = (min(a, b), max(a, b))
            if key not in made:
                made[key] = len(more)
                more.append(points[a] + off[a] / (off[a] - off[b]) * (points[b] - points[a]))
            return made[key]

        for triangle in faces[(count == 1) | (count == 2)]:
            alone = kept[triangle].sum() == 1
            k = int(np.flatnonzero(kept[triangle] == alone)[0])
            a, b, c = (int(triangle[(k + i) % 3]) for i in range(3))
            ab, ac = between(a, b), between(a, c)
            if alone:
                triangles.append((a, ab, ac))
                lid[ac] = ab
            else:
                triangles += [(ab, b, c), (ab, c, ac)]
                lid[ab] = ac
        while lid:
            first = here = next(iter(lid))
            loop = []
            while here in lid:
                loop.append(here)
                here = lid.pop(here)
            if here != first:  # an open sheet has no inside to close
                continue
            middle = len(more)
            more.append(np.mean([more[i] for i in loop], axis=0))
            triangles += [(middle, a, b) for a, b in zip(loop, [*loop[1:], first])]
        triangles = np.array(triangles)
        used, triangles = np.unique(triangles, return_inverse=True)
        halves.append((np.array(more)[used], triangles.reshape(-1, 3)))
    return halves[0], halves[1]


def disc(x: float, z: float, radius: float, sides: int = 28, turn: float = 0.0) -> list[tuple[float, float]]:
    """An outline to stand upright."""
    return [(x + radius * math.cos(a), z + radius * math.sin(a)) for a in np.arange(sides) * math.tau / sides + turn]


def lathe(points, sides: int = 24, steps: int = 3) -> Mesh:
    """Turned and filled, with fewer triangles than haul.things.full."""
    return full(smooth(points, steps), False, sides)


def pearl(radius: float, center, rings: int = 4, sides: int = 6) -> Mesh:
    """A ball so small that nobody counts its edges."""
    return ellipsoid((radius,) * 3, center, rings, sides)


# ---------------------------------------------------------------- the goods

ENAMEL, GUM = paint("f8f3e6", rough=0.10), paint("e58a93", rough=0.35)
POP_RED, POP_YELLOW, POP_BLUE = paint("d9362c", rough=0.22), paint("f6c62a", rough=0.25), paint("2558b4", rough=0.22)
POP_PINK, POP_TEAL, POP_WHITE, POP_BLACK = paint("f07fa5", rough=0.3), paint("1fa79c", rough=0.25), paint("f5f2ea", rough=0.35), paint("1b1b20", rough=0.25)
GLASSY = paint("dff4f6", rough=0.04, clear=0.76)
ACROSS_Y = math.pi / 2


def car():
    body = [rounded_block((0.068, 0.030, 0.012), 0.012, (0, 0, 0.028)), rounded_block((0.026, 0.027, 0.005), 0.010, (0.036, 0, 0.0425))]
    cabin = rounded_block((0.031, 0.0255, 0.015), 0.009, (-0.012, 0, 0.055))
    panes = [block((0.0316, 0.019, 0.0065), (-0.012, 0, 0.0565)), block((0.0215, 0.0261, 0.0065), (-0.012, 0, 0.0565))]
    wheels = [moved(cylinder(0.0165, 0.0065, sides=22), (x, s * 0.0305, 0.0165), 0, 0, math.pi / 2) for x in (-0.040, 0.042) for s in (1, -1)]
    hubs = [moved(cylinder(0.0085, 0.0074, sides=16), (x, s * 0.0305, 0.0165), 0, 0, math.pi / 2) for x in (-0.040, 0.042) for s in (1, -1)]
    lights = [ball((0.004, 0.0066, 0.0066), (0.0675, s * 0.019, 0.031), 12) for s in (1, -1)]
    stripes = [block((0.0265, 0.007, 0.0006), (0.036, 0, 0.0478)), block((0.031, 0.007, 0.0006), (-0.012, 0, 0.0703)), block((0.013, 0.007, 0.0006), (-0.055, 0, 0.0403))]
    key = [tube([(-0.066, 0, 0.032), (-0.084, 0, 0.032)], 0.003), *(moved(ring(0.0085, 0.0028, sides=18, around=8), (-0.090, 0, 0.032 + s * 0.0095), 0, 0, math.pi / 2) for s in (1, -1))]
    model = [
        Part(join(*body, cabin), POP_RED),
        Part(join(*panes), paint("1d3547", rough=0.06)),
        Part(join(*wheels), DARK),
        Part(join(*hubs, *key, moved(cylinder(0.003, 0.029, sides=10), (0.069, 0, 0.022), 0, 0, math.pi / 2)), SILVER),
        Part(join(*lights), paint("ffe9a6", rough=0.2, glow=0.8)),
        Part(join(*stripes), POP_WHITE),
    ]
    solids = [Box((0.068, 0.036, 0.020), (0, 0, 0.020)), Box((0.026, 0.027, 0.004), (0.036, 0, 0.043)), Box((0.031, 0.0255, 0.0155), (-0.012, 0, 0.0545))]
    return model, solids, Hold((-0.012, 0, 0.056), 0.051, ACROSS_Y), fine.car()


def tooth():
    roots = [limb((0.014 * x, 0.011 * y, 0.046), (0.021 * x, 0.012 * y, 0.0075), 0.0135, 0.0075) for x in (1, -1) for y in (1, -1)]
    crown = egg((0.031, 0.0275, 0.026), (0, 0, 0.060))
    cusps = [egg((0.014, 0.0125, 0.012), (0.0145 * x, 0.0125 * y, 0.080)) for x in (1, -1) for y in (1, -1)]
    whole = melted(soft(0.010, crown, *cusps, *roots), (-0.042, -0.036, -0.006), (0.042, 0.036, 0.100), 0.0056)
    whole = whole[0] - (0, 0, whole[0][:, 2].min()), whole[1]
    low, high = cut(whole, 0.040)
    cap = scaled(ball(0.0118, sides=14), (1.0, 0.95, 0.62))
    model = [
        Part(high, ENAMEL),
        Part(low, paint("e8cf98", rough=0.35)),
        Part(join(moved(cap, (0.0145, 0.0125, 0.0862))), GOLD),
        Part(ball((0.0042, 0.0042, 0.0015), (-0.0150, -0.0120, 0.0920), 10), DARK),
    ]
    solids = [Box((0.027, 0.020, 0.020), (0, 0, 0.020)), cylinder(0.0275, 0.024, (0, 0, 0.064), 18)]
    return model, solids, Hold((0, 0, 0.063), 0.055, ACROSS_Y), fine.tooth()


def cocktail():
    outline = [(0.033, 0.0), (0.032, 0.005), (0.009, 0.012), (0.007, 0.030), (0.020, 0.046), (0.0325, 0.075), (0.0265, 0.110), (0.0300, 0.158)]
    low = lathe([(0.004, 0.041), (0.018, 0.049), (0.0295, 0.075), (0.0245, 0.102)])
    top = lathe([(0.0245, 0.102), (0.0235, 0.112), (0.0262, 0.142)])
    straws = [tube([(x, y, 0.070), (x - 0.008, y, 0.166), (x - 0.020, y, 0.186), (x - 0.032, y, 0.190)], 0.0026, 6) for x, y in ((-0.004, 0.005), (-0.006, -0.004))]
    shade = [moved(cylinder(0.024, 0.006, sides=10, top_radius=0.0012), (0.040, 0, 0.178), 0, 0.45), tube([(0.020, 0, 0.128), (0.043, 0, 0.186)], 0.0012, 6)]
    slice_ = moved(cylinder(0.0175, 0.0022, sides=20), (-0.0300, 0, 0.156), 0, 0, math.pi / 2)
    flesh = moved(cylinder(0.0145, 0.0026, sides=20), (-0.0300, 0, 0.156), 0, 0, math.pi / 2)
    ice = [moved(block((0.0065,) * 3), at, yaw, lean) for at, yaw, lean in (((0.008, 0.007, 0.139), 0.5, 0.4), ((-0.007, -0.009, 0.141), 1.1, 0.2))]
    model = [
        Part(low, paint("ff4a3a", rough=0.1, glow=0.35)),
        Part(top, paint("ffc23a", rough=0.1, glow=0.35)),
        Part(join(*straws), POP_TEAL),
        Part(join(*shade), POP_PINK),
        Part(slice_, paint("f08a1d", rough=0.5)),
        Part(flesh, paint("ffd071", rough=0.5)),
        Part(join(*ice), paint("eaf7ff", rough=0.05, clear=0.5)),
        Part(ball(0.0068, (0.012, -0.011, 0.146), 12), POP_RED),
        Part(hollow(smooth(outline, 3), 0.0024, False, 28), GLASSY),
    ]
    return model, stack(outline), Hold((0, 0, 0.134), 0.058), fine.cocktail()


def wire_figure():
    wire = 0.0030
    hip, neck = (0.0, 0.0, 0.112), (0.004, 0.0, 0.168)
    lines = [
        [(0.0, 0, 0.012), (0.010, 0.002, 0.060), hip],
        [hip, (-0.036, 0, 0.118), (-0.070, 0, 0.142), (-0.084, 0, 0.150)],
        [hip, (0.001, 0.013, 0.140), neck],
        [hip, (0.001, -0.013, 0.140), neck],
        [(0.002, 0.004, 0.160), (0.034, 0.008, 0.158), (0.064, 0.006, 0.182)],
        [(0.002, -0.004, 0.160), (-0.030, -0.010, 0.170), (-0.052, -0.008, 0.196)],
        [neck, (0.004, 0, 0.176)],
    ]
    coil = [(r * math.cos(a), r * math.sin(a), z) for a, r, z in zip(np.linspace(0, 9 * math.tau / 2, 50), np.linspace(0.012, 0.040, 50), np.linspace(0.126, 0.096, 50))]
    head = [moved(ring(0.0200, 0.0024, sides=20, around=6), (0.004, 0, 0.196), yaw, 0, roll) for yaw, roll in ((0, 0), (0, math.pi / 2), (math.pi / 2, math.pi / 2), (math.pi / 4, math.pi / 2))]
    model = [
        Part(join(rounded_block((0.036, 0.030, 0.006), 0.004, (0, 0, 0.006))), POP_WHITE),
        Part(join(*(tube(line, wire, 7) for line in lines), *head), paint("23232a", rough=0.35, metal=0.4)),
        Part(tube(coil, 0.0020, 5), POP_RED),
        Part(join(ball(0.0055, (0.066, 0.006, 0.184), 10), ball(0.0055, (-0.054, -0.008, 0.198), 10)), GOLD),
    ]
    solids = [
        Box((0.036, 0.030, 0.006), (0, 0, 0.006)),
        Box((0.005, 0.005, 0.045), (0.006, 0, 0.056)),
        cylinder(0.036, 0.010, (0, 0, 0.108), 14),
        Box((0.006, 0.012, 0.026), (0.002, 0, 0.144)),
        cylinder(0.0220, 0.016, (0.004, 0, 0.196), 16),
        Box((0.030, 0.004, 0.006), (-0.052, 0, 0.135)),
    ]
    return model, solids, Hold((0.004, 0, 0.195), 0.045), fine.wire_figure()


def goldfish():
    outline = [(0.036, 0.0), (0.053, 0.020), (0.0585, 0.046), (0.050, 0.076), (0.0335, 0.094), (0.0325, 0.116)]
    water = lathe([(0.033, 0.004), (0.050, 0.020), (0.0555, 0.046), (0.0485, 0.074)], 26)
    body = melted(
        soft(0.008, egg((0.022, 0.0085, 0.0135), (0.006, 0, 0.046)), egg((0.015, 0.0022, 0.012), (-0.023, 0, 0.052), 0, 0.6), egg((0.015, 0.0022, 0.011), (-0.023, 0, 0.041), 0, -0.6), egg((0.010, 0.0020, 0.008), (0.002, 0, 0.060), 0, 0.3)),
        (-0.044, -0.014, 0.024), (0.034, 0.014, 0.074), 0.0044,
    )
    eyes = [ball(0.0034, (0.0200, s * 0.0066, 0.050), 10) for s in (1, -1)]
    rng = np.random.default_rng(3)
    stones = [[], []]
    for i in range(24):
        a, r = rng.uniform(0, math.tau), 0.034 * math.sqrt(rng.uniform())
        stones[i % 2].append(pearl(rng.uniform(0.004, 0.0065), (r * math.cos(a), r * math.sin(a), 0.0085)))
    weed = [tube([(x, y, 0.008), (x + 0.005, y - 0.003, 0.028), (x - 0.003, y + 0.004, 0.046), (x + 0.003, y, 0.062)], 0.0022, 5) for x, y in ((-0.014, 0.024), (-0.022, 0.018), (0.012, -0.027))]
    model = [
        Part(body, paint("ff8a1e", rough=0.2, glow=0.45)),
        Part(join(*eyes), POP_BLACK),
        Part(join(*stones[0]), POP_PINK),
        Part(join(*stones[1]), POP_WHITE),
        Part(join(*weed), EMERALD),
        Part(water, paint("7fd3e8", rough=0.03, clear=0.80)),
        Part(join(hollow(smooth(outline, 3), 0.0024, False, 28), ring(0.0325, 0.0024, (0, 0, 0.1155), 28, 6)), GLASSY),
    ]
    return model, stack(outline), Hold((0, 0, 0.105), 0.066), fine.goldfish()


def cool_brain():
    halves = [egg((0.041, 0.0185, 0.030), (0, s * 0.0135, 0.047)) for s in (1, -1)]
    plain = soft(0.004, *halves, egg((0.018, 0.022, 0.014), (-0.026, 0, 0.026)), limb((-0.010, 0, 0.030), (-0.014, 0, 0.012), 0.009))

    def wrinkled(points):
        x, y, z = points.T
        waves = np.sin(230 * x + 2.4 * np.sin(170 * z + 60 * y)) * np.sin(205 * z + 2.2 * np.sin(190 * x) + 90 * np.abs(y))
        return plain(points) + 0.0021 * np.where(z > 0.022, waves, 0.0)

    brain = melted(wrinkled, (-0.050, -0.040, -0.002), (0.050, 0.040, 0.086), 0.0046)
    lenses = [moved(rounded_block((0.0145, 0.0100, 0.0022), 0.006), (0.0405, s * 0.0165, 0.052), math.pi / 2, 0, math.pi / 2) for s in (1, -1)]
    bows = [tube([(0.040, s * 0.030, 0.056), (0.022, s * 0.0335, 0.056), (-0.012, s * 0.0335, 0.050)], 0.0018, 6) for s in (1, -1)]
    model = [
        Part(brain, paint("f28fa9", rough=0.28)),
        Part(join(*lenses, *bows, block((0.0016, 0.006, 0.0022), (0.0420, 0, 0.055))), POP_BLACK),
        Part(full([(0.026, 0.0), (0.026, 0.006), (0.010, 0.012), (0.008, 0.016)], curved=False, sides=28), POP_TEAL),
    ]
    solids = [cylinder(0.026, 0.004, (0, 0, 0.004), 16), cylinder(0.012, 0.007, (-0.006, 0, 0.014), 12), Box((0.032, 0.0325, 0.023), (0, 0, 0.044)), Box((0.041, 0.020, 0.014), (0.001, 0, 0.050))]
    return model, solids, Hold((-0.004, 0, 0.050), 0.066, ACROSS_Y), fine.cool_brain()


def toast():
    def slice_(wide, high, thick, x=0.0, z=0.0):
        side = wide * 0.84
        outline = [(side, 0), (side, high * 0.58), *((wide * 0.62 * s + 0.41 * wide * math.cos(a) * 1.0, high * 0.76 + high * 0.24 * math.sin(a)) for s, angles in ((1, np.linspace(-0.5, 1.9, 6)), (-1, np.linspace(1.24, 3.64, 6))) for a in angles), (-side, high * 0.58), (-side, 0)]
        return moved(upright(outline, thick), (x, 0, z))

    crust, crumb = paint("a8642c", rough=0.7), paint("f3d9a0", rough=0.85)
    smile = tube([(0.024 * math.sin(a), 0, 0.050 - 0.014 * math.cos(a)) for a in np.linspace(-1.2, 1.2, 9)], 0.0032, 8)
    faces = []
    for s in (1, -1):
        faces += [moved(smile, (0, s * 0.0125, 0)), *(ball((0.0052, 0.0022, 0.0070), (x, s * 0.0125, 0.070), 12) for x in (-0.017, 0.017))]
    butter = [moved(rounded_block((0.013, 0.012, 0.004), 0.003), (0.016, 0, 0.116), 0.0, 0.0), ball((0.0050, 0.0030, 0.010), (0.024, 0.0122, 0.107), 10)]
    model = [
        Part(slice_(0.052, 0.108, 0.0115, z=0.010), crust),
        Part(slice_(0.0455, 0.097, 0.0125, z=0.015), crumb),
        Part(join(*faces), paint("4b2414", rough=0.5)),
        Part(join(*butter), POP_YELLOW),
        Part(join(rounded_block((0.050, 0.026, 0.0055), 0.005, (0, 0, 0.0055)), *(block((0.040, 0.003, 0.005), (0, s * 0.0155, 0.014)) for s in (1, -1))), SILVER),
    ]
    solids = [Box((0.050, 0.026, 0.0055), (0, 0, 0.0055)), Box((0.047, 0.0125, 0.052), (0, 0, 0.062))]
    return model, solids, Hold((-0.004, 0, 0.092), 0.026, ACROSS_Y), fine.toast()


def banana_bow():
    angles, far = np.linspace(-0.93, 0.93, 15), 0.100
    line = [(far * math.cos(a) - 0.080, 0.0, 0.096 + far * math.sin(a)) for a in angles]
    fat = np.interp(angles, [-0.93, -0.75, -0.35, 0.2, 0.62, 0.80, 0.93], [0.006, 0.0125, 0.0185, 0.0190, 0.0150, 0.0070, 0.0055])
    skin = tube(line, fat, 7)
    bow = [scaled(ring(0.0135, 0.0058, sides=20, around=8), (1.0, 1.25, 1.0))]
    loops = [moved(bow[0], (0.0445, s * 0.0205, 0.092), 0, math.pi / 2, s * 0.22) for s in (1, -1)]
    tails = [moved(rounded_block((0.0022, 0.0052, 0.020), 0.002), (0.0420, s * 0.0110, 0.068), 0, 0.10, s * 0.40) for s in (1, -1)]
    band = moved(ring(0.0202, 0.0034, sides=26, around=8), (line[7][0], 0, 0.092), 0, 0.03)
    model = [
        Part(skin, paint("f8d22f", rough=0.35)),
        Part(join(ball((0.007, 0.007, 0.007), line[-1], 10), ball(0.0062, line[0], 10)), paint("5b3b1c", rough=0.7)),
        Part(join(*loops, *tails, ball((0.0070, 0.0085, 0.0095), (0.0450, 0, 0.092), 12), band), POP_RED),
        Part(join(rounded_block((0.040, 0.034, 0.0075), 0.004, (-0.006, 0, 0.0075))), POP_WHITE),
        Part(cylinder(0.0035, 0.010, (line[0][0], 0, 0.018), 10), SILVER),
    ]
    solids = [Box((0.040, 0.034, 0.0075), (-0.006, 0, 0.0075))]
    solids += [Box((0.014, 0.0165, 0.018), (float(np.mean([p[0] for p in line[i : j + 1]])), 0, float(np.mean([p[2] for p in line[i : j + 1]])))) for i, j in ((2, 5), (6, 8), (9, 11))]
    solids += [Box((0.006, 0.006, 0.016), (line[0][0], 0, 0.028)), Box((0.010, 0.034, 0.018), (0.043, 0, 0.088))]
    return model, solids, Hold((line[10][0], 0, line[10][2]), 0.035, ACROSS_Y), fine.banana_bow()


def cubic_tower():
    model, solids, z = [], [], 0.0
    for half, yaw, colour in ((0.034, 0.0, POP_BLUE), (0.028, 0.42, POP_YELLOW), (0.0235, -0.30, POP_RED), (0.0195, 0.55, POP_WHITE), (0.0165, 0.0, POP_BLACK)):
        model.append(Part(moved(rounded_block((half, half, half), 0.0025), (0, 0, z + half), yaw), colour))
        solids.append(Box((half, half, half), (0, 0, z + half), yaw))
        holes = [moved(cylinder(half * 0.45, 0.0006, sides=20), (0, s * (half + 0.0002), z + half), 0, 0, math.pi / 2) for s in (1, -1)]
        model.append(Part(moved(join(*holes), yaw=yaw), POP_BLACK if colour is not POP_BLACK else POP_YELLOW))
        z += 2 * half
    return model, solids, Hold((0, 0, z - 0.017), 0.033, 0.0), fine.cubic_tower()


def plane():
    body = moved(full([(0.004, -0.088), (0.011, -0.070), (0.0170, -0.020), (0.0175, 0.035), (0.0155, 0.062), (0.008, 0.074)], sides=22), (0, 0, 0.046), 0, math.pi / 2)
    wings = [rounded_block((0.023, 0.108, 0.0035), 0.018, (0.018, 0, 0.0330)), rounded_block((0.013, 0.040, 0.0028), 0.010, (-0.076, 0, 0.0500))]
    fin = upright([(-0.092, 0.050), (-0.064, 0.050), (-0.080, 0.083), (-0.094, 0.083)], 0.0026)
    stripes = [block((0.0236, 0.006, 0.0038), (0.018, s * 0.080, 0.0330)) for s in (1, -1)]
    propeller = [moved(rounded_block((0.0014, 0.040, 0.0050), 0.0012), (0.078, 0, 0.046), 0, 0, 0.6), ball((0.008, 0.0062, 0.0062), (0.078, 0, 0.046), 12)]
    wheels = [moved(cylinder(0.0115, 0.0045, sides=18), (0.030, s * 0.030, 0.0115), 0, 0, math.pi / 2) for s in (1, -1)]
    struts = [tube([(0.030, s * 0.030, 0.0115), (0.026, s * 0.014, 0.034)], 0.0022, 6) for s in (1, -1)]
    skid = tube([(-0.074, 0, 0.040), (-0.082, 0, 0.0035)], 0.0032, 8)
    window = ball((0.016, 0.0125, 0.0105), (0.020, 0, 0.0610), 16)
    model = [
        Part(join(body), POP_YELLOW),
        Part(join(*wings, fin), POP_BLUE),
        Part(join(*stripes, moved(ring(0.0168, 0.0016, sides=26, around=8), (-0.030, 0, 0.046), 0, math.pi / 2)), POP_WHITE),
        Part(join(*propeller, *struts, skid), SILVER),
        Part(join(*wheels), DARK),
        Part(window, paint("20394c", rough=0.05)),
    ]
    solids = [
        Box((0.080, 0.0170, 0.0165), (-0.008, 0, 0.0460)),
        Box((0.023, 0.108, 0.0040), (0.018, 0, 0.0330)),
        Box((0.013, 0.040, 0.0030), (-0.076, 0, 0.0500)),
        Box((0.013, 0.0026, 0.0150), (-0.080, 0, 0.0680)),
        Box((0.012, 0.034, 0.0120), (0.030, 0, 0.0120)),
        Box((0.004, 0.004, 0.0180), (-0.080, 0, 0.0180)),
    ]
    return model, solids, Hold((-0.012, 0, 0.0520), 0.035, ACROSS_Y), fine.plane()


def ladybug():
    shell = cut(melted(egg((0.066, 0.053, 0.050), (-0.006, 0, 0.022)), (-0.084, -0.066, -0.040), (0.074, 0.066, 0.084), 0.0065), 0.014)[1]
    dots = []
    for a, b in ((0.55, 0.45), (1.55, 0.42), (2.55, 0.45), (0.95, 0.95), (2.15, 0.95)):
        for s in (1, -1):
            way = np.array([math.cos(a) * math.cos(b), s * math.sin(a) * math.cos(b), math.sin(b)])
            at = way / np.linalg.norm(way / (0.066, 0.053, 0.050))
            dots.append(moved(ellipsoid((0.0105, 0.0105, 0.0030), rings=4, sides=14), at + (-0.006, 0, 0.022), math.atan2(way[1], way[0]), math.pi / 2 - math.asin(way[2] / np.linalg.norm(way))))
    seam = tube([(-0.006 + 0.0665 * math.cos(a), 0, 0.022 + 0.0505 * math.sin(a)) for a in np.linspace(0.35, math.pi - 0.05, 18)], 0.0016, 6)
    head = ball((0.021, 0.028, 0.021), (0.062, 0, 0.026), 18)
    eyes = [ball(0.0075, (0.076, s * 0.0125, 0.035), 12) for s in (1, -1)]
    pupils = [ball(0.0036, (0.0826, s * 0.0135, 0.0365), 8) for s in (1, -1)]
    feelers = [tube([(0.066, s * 0.010, 0.044), (0.076, s * 0.018, 0.058), (0.088, s * 0.022, 0.060)], 0.0018, 6) for s in (1, -1)]
    legs = [tube([(x, s * 0.040, 0.016), (x + 0.004, s * 0.058, 0.014), (x + 0.004, s * 0.064, 0.003)], 0.0040, 6) for x in (-0.036, 0.0, 0.036) for s in (1, -1)]
    key = [cylinder(0.0042, 0.011, (-0.006, 0, 0.080), 12), rounded_block((0.007, 0.0052, 0.010), 0.002, (-0.006, 0, 0.096))]
    key += [moved(ring(0.0100, 0.0046, sides=18, around=7), (-0.006 + s * 0.0145, 0, 0.097), 0, 0, math.pi / 2) for s in (1, -1)]
    model = [
        Part(shell, POP_RED),
        Part(join(*dots, seam, head, *feelers, *legs, *pupils, rounded_block((0.056, 0.044, 0.007), 0.020, (-0.006, 0, 0.014))), POP_BLACK),
        Part(join(*eyes), POP_WHITE),
        Part(join(*key), GOLD),
    ]
    solids = [
        *(moved(cylinder(a, (z1 - z0) / 2, sides=16, top_radius=b), (-0.006, 0, (z0 + z1) / 2)) for a, b, z0, z1 in ((0.050, 0.050, 0.0, 0.036), (0.050, 0.030, 0.036, 0.062), (0.030, 0.008, 0.062, 0.072))),
        Box((0.020, 0.026, 0.018), (0.060, 0, 0.022)),
        Box((0.0265, 0.0050, 0.0165), (-0.006, 0, 0.0920)),
    ]
    return model, solids, Hold((-0.006, 0, 0.096), 0.011, ACROSS_Y), fine.ladybug()


def gumball():
    rng = np.random.default_rng(8)
    colours = [POP_RED, POP_YELLOW, POP_BLUE, POP_PINK, POP_TEAL, POP_WHITE]
    balls: list[list[Mesh]] = [[] for _ in colours]
    placed: list[np.ndarray] = []
    while len(placed) < 42:
        at = rng.uniform(-1, 1, 3) * 0.036
        if np.linalg.norm(at) < 0.0365 and at[2] < 0.017 and all(np.linalg.norm(at - o) > 0.0125 for o in placed):
            balls[len(placed) % 6].append(pearl(0.0082, at + (0, 0, 0.110), 5, 8))
            placed.append(at)
        elif rng.uniform() < 0.0002:
            break
    base = [rounded_block((0.041, 0.041, 0.028), 0.008, (0, 0, 0.033)), rounded_block((0.046, 0.046, 0.005), 0.008, (0, 0, 0.005))]
    collar = [cylinder(0.034, 0.005, (0, 0, 0.066), 30), cylinder(0.0315, 0.0165, (0, 0, 0.1685), 30, 0.0305), ball((0.030, 0.030, 0.010), (0, 0, 0.184), 24), ball(0.0085, (0, 0, 0.196), 14)]
    knob = [moved(cylinder(0.0135, 0.004, sides=22), (0.044, 0, 0.042), 0, math.pi / 2), block((0.004, 0.011, 0.003), (0.049, 0, 0.042))]
    model = [
        Part(join(*base, *collar), POP_RED),
        Part(join(*knob, ring(0.0345, 0.0028, (0, 0, 0.0715), 30, 8), ring(0.0320, 0.0024, (0, 0, 0.1515), 30, 8)), SILVER),
        Part(block((0.004, 0.012, 0.009), (0.0395, 0, 0.018)), DARK),
        *(Part(join(*some), colour) for some, colour in zip(balls, colours)),
        Part(ellipsoid((0.0465,) * 3, (0, 0, 0.1105), 11, 26), GLASSY),
    ]
    solids = [Box((0.045, 0.045, 0.0305), (0, 0, 0.0305)), *(cylinder(a, (z1 - z0) / 2, (0, 0, (z0 + z1) / 2), 16, b) for a, b, z0, z1 in ((0.034, 0.0465, 0.061, 0.108), (0.0465, 0.031, 0.108, 0.152))), cylinder(0.0310, 0.0175, (0, 0, 0.1695), 20)]
    return model, solids, Hold((0, 0, 0.170), 0.062), fine.gumball()


def cubic_sculpture():
    stone, gold = paint("ece8df", rough=0.18), GOLD
    cubes = [
        ((-0.020, -0.012, 0.034), 0.034, 0.0, stone), ((0.034, 0.016, 0.025), 0.025, 0.0, stone), ((-0.014, 0.036, 0.019), 0.019, 0.0, gold),
        ((0.030, -0.030, 0.015), 0.015, 0.0, gold), ((0.000, 0.002, 0.092), 0.030, 0.45, stone), ((-0.036, -0.004, 0.084), 0.016, 0.0, gold),
        ((0.026, 0.016, 0.070), 0.021, 0.0, POP_BLACK), ((0.004, -0.002, 0.143), 0.024, -0.20, stone), ((0.024, 0.012, 0.128), 0.012, 0.45, gold),
    ]
    model = [Part(moved(rounded_block((h, h, h), 0.0018), at, yaw), colour) for at, h, yaw, colour in cubes]
    solids = [Box((h, h, h), at, yaw) for at, h, yaw, _ in cubes]
    return model, solids, Hold((0.004, -0.002, 0.150), 0.048, -0.20), fine.cubic_sculpture()


def pacifier():
    shield = melted(egg((0.074, 0.055, 0.013), (0, 0, 0.050)), (-0.084, -0.066, 0.030), (0.084, 0.066, 0.070), 0.0078)
    holes = [ball((0.011, 0.015, 0.0065), (s * 0.044, 0, 0.0545), 14) for s in (1, -1)]
    handle = [ring(0.034, 0.0085, (0, 0, 0.0085), 28, 10), lathe([(0.020, 0.012), (0.024, 0.020), (0.022, 0.034), (0.030, 0.042)])]
    teat = lathe([(0.022, 0.056), (0.0150, 0.066), (0.0170, 0.076), (0.0255, 0.092), (0.0262, 0.108), (0.0200, 0.122), (0.0060, 0.129)], 26)
    model = [
        Part(shield, paint("56c2e6", rough=0.2)),
        Part(join(*holes), paint("173f55", rough=0.5)),
        Part(join(*handle), POP_PINK),
        Part(teat, paint("efb35a", rough=0.12)),
        Part(moved(ring(0.0235, 0.0030, sides=24, around=6), (0, 0, 0.060)), POP_WHITE),
    ]
    solids = [
        cylinder(0.042, 0.0085, (0, 0, 0.0085), 18), cylinder(0.023, 0.012, (0, 0, 0.029), 14),
        Box((0.052, 0.050, 0.009), (0, 0, 0.050)), Box((0.071, 0.028, 0.007), (0, 0, 0.050)),
        *(cylinder(a, (z1 - z0) / 2, (0, 0, (z0 + z1) / 2), 18, b) for a, b, z0, z1 in ((0.016, 0.016, 0.059, 0.078), (0.018, 0.0258, 0.078, 0.092), (0.0258, 0.0258, 0.092, 0.112), (0.0255, 0.010, 0.112, 0.128))),
    ]
    return model, solids, Hold((0, 0, 0.101), 0.052), fine.pacifier()


def monkey_box():
    fur = paint("7c4a26", rough=0.85)
    sides = [moved(rounded_block((0.036, 0.0022, 0.034), 0.002), at, yaw) for at, yaw in (((0, 0.0455, 0.044), 0), ((0, -0.0455, 0.044), 0), ((0.0455, 0, 0.044), math.pi / 2), ((-0.0455, 0, 0.044), math.pi / 2))]
    stars = []
    for a in np.arange(5) * math.tau / 5:
        stars.append(upright([(0.0, 0.0), (0.020 * math.sin(a + 0.63) * 0.5, 0.020 * math.cos(a + 0.63) * 0.5), (0.020 * math.sin(a), 0.020 * math.cos(a)), (0.020 * math.sin(a - 0.63) * 0.5, 0.020 * math.cos(a - 0.63) * 0.5)], 0.0010))
    star = join(*stars)
    lid = [moved(rounded_block((0.045, 0.045, 0.0035), 0.004), (-0.062, 0, 0.128), 0, math.radians(-78))]
    spring = tube([(0.016 * math.cos(a), 0.016 * math.sin(a), 0.078 + 0.048 * a / (5 * math.tau)) for a in np.linspace(0, 5 * math.tau, 52)], 0.0024, 5)
    head = [ball((0.031, 0.034, 0.031), (0, 0, 0.158), 22), *(ball((0.006, 0.0125, 0.0135), (-0.004, s * 0.036, 0.162), 14) for s in (1, -1))]
    face = [ball((0.014, 0.022, 0.0155), (0.0215, 0, 0.150), 16), ball((0.010, 0.010, 0.011), (0.0230, 0.0095, 0.167), 12), ball((0.010, 0.010, 0.011), (0.0230, -0.0095, 0.167), 12)]
    eyes = [ball(0.0042, (0.0325, s * 0.0095, 0.168), 10) for s in (1, -1)]
    collar = [moved(ellipsoid((0.017, 0.008, 0.005), (0.021, 0, 0.128), 4, 8), yaw=a) for a in np.arange(9) * math.tau / 9]
    crank = [tube([(0, -0.046, 0.044), (0, -0.060, 0.044), (0.018, -0.060, 0.044), (0.018, -0.074, 0.044)], 0.0026, 8), ball(0.0062, (0.018, -0.076, 0.044), 10)]
    model = [
        Part(rounded_block((0.045, 0.045, 0.041), 0.004, (0, 0, 0.041)), POP_YELLOW),
        Part(join(*sides[:2], *lid), POP_RED),
        Part(join(*sides[2:]), POP_BLUE),
        Part(join(*(moved(star, (s * 0.0480, 0, 0.044), math.pi / 2) for s in (1, -1)), *(moved(star, (0, s * 0.0480, 0.044)) for s in (1, -1))), POP_WHITE),
        Part(join(spring, *crank), SILVER),
        Part(join(*head), fur),
        Part(join(*face), paint("eebd8f", rough=0.6)),
        Part(join(*eyes, tube([(0.0345, -0.010, 0.147), (0.0365, 0, 0.143), (0.0345, 0.010, 0.147)], 0.0014, 6)), POP_BLACK),
        Part(join(*collar), POP_PINK),
    ]
    solids = [Box((0.0460, 0.0460, 0.0410), (0, 0, 0.0410)), cylinder(0.017, 0.024, (0, 0, 0.106), 14), cylinder(0.0320, 0.0270, (0.001, 0, 0.158), 16), Box((0.009, 0.045, 0.040), (-0.062, 0, 0.128))]
    return model, solids, Hold((0.001, 0, 0.160), 0.065, 0.0), fine.monkey_box()


def handface():
    fingers = []
    for y, top, fat in ((-0.0290, 0.168, 0.0090), (-0.0098, 0.186, 0.0098), (0.0098, 0.182, 0.0098), (0.0285, 0.160, 0.0085)):
        fingers += chain([(0, y * 0.94, 0.108), (0, y, 0.142), (0.001, y, top)], (0.0108, fat, fat * 0.9))
    thumb = chain([(0.002, 0.026, 0.078), (0.004, 0.050, 0.098), (0.004, 0.058, 0.124)], (0.013, 0.0105, 0.0088))
    palm = [egg((0.0190, 0.0400, 0.0420), (0, 0, 0.088)), limb((0, 0, 0.016), (0, 0, 0.060), 0.0215, 0.0200)]
    hand = melted(soft(0.010, *palm, *fingers, *thumb), (-0.034, -0.052, 0.006), (0.034, 0.078, 0.204), 0.0064)
    eyes = [ball((0.0060, 0.0100, 0.0100), (0.0165, s * 0.0150, 0.100), 16) for s in (1, -1)]
    pupils = [ball((0.0032, 0.0046, 0.0046), (0.0212, s * 0.0135, 0.1000), 10) for s in (1, -1)]
    lids = [moved(ball((0.0066, 0.0108, 0.0050), (0.0165, s * 0.0150, 0.1080), 14)) for s in (1, -1)]
    mouth = [ball((0.0055, 0.0135, 0.0040), (0.0165, 0, 0.0690), 14), ball((0.0060, 0.0110, 0.0040), (0.0165, 0, 0.0635), 14)]
    model = [
        Part(join(hand, *lids, ball((0.0080, 0.0056, 0.0110), (0.0205, 0, 0.0840), 12)), paint("f3a93c", rough=0.45)),
        Part(join(*eyes), POP_WHITE),
        Part(join(*pupils), POP_BLACK),
        Part(join(*mouth), POP_RED),
        Part(full([(0.040, 0.0), (0.040, 0.012), (0.034, 0.016)], curved=False, sides=30), POP_BLACK),
    ]
    solids = [cylinder(0.040, 0.0075, (0, 0, 0.0075), 18), cylinder(0.021, 0.022, (0, 0, 0.037), 14), Box((0.0165, 0.0365, 0.0270), (0, 0, 0.0860)), Box((0.0095, 0.0370, 0.0290), (0, 0, 0.1410)), Box((0.0100, 0.0120, 0.0240), (0.004, 0.0540, 0.1080))]
    return model, solids, Hold((0, 0, 0.150), 0.020, 0.0), fine.handface()


def uranium_mug():
    body = [(0.0290, 0.0), (0.0345, 0.008), (0.0345, 0.112)]
    ear = tube(smooth([(0.033, 0.096), (0.052, 0.102), (0.068, 0.088), (0.069, 0.062), (0.058, 0.036), (0.033, 0.022)], 3)[:, [0, 0, 1]] * (1, 0, 1), 0.0060, 10)
    curls = [ball(0.0078, (0.050, 0, 0.1075), 12), ball(0.0068, (0.064, 0, 0.030), 12)]
    orbit = scaled(ring(0.0205, 0.0014, sides=24, around=5), (1.0, 0.42, 1.0))
    atom = [moved(moved(orbit, yaw=a), (-0.0352, 0, 0.060), 0, math.pi / 2) for a in np.arange(3) * math.pi / 3]
    model = [
        Part(join(hollow(smooth(body, 3), 0.004, False, 32), ear), URANIUM._replace(glow=0.8)),
        Part(join(*curls, *atom, ball((0.0030, 0.0048, 0.0048), (-0.0352, 0, 0.060), 12), *(turned_ring(r, z) for r, z in ((0.0312, 0.0045), (0.0346, 0.1125)))), GOLD),
        Part(cylinder(0.0300, 0.0010, (0, 0, 0.098), 30), paint("c8ff6a", rough=0.05, glow=1.6)),
        Part(join(*(ball(r, (x, y, 0.0990), 8) for r, x, y in ((0.0045, 0.010, 0.006), (0.0032, -0.012, 0.010), (0.0038, -0.004, -0.015)))), paint("e6ffb0", rough=0.05, glow=1.6)),
    ]
    return model, [cylinder(0.0345, 0.0560, (0, 0, 0.0560), 20), Box((0.0170, 0.0060, 0.0360), (0.0520, 0, 0.0640))], Hold((0, 0, 0.0850), 0.070, ACROSS_Y), fine.uranium_mug()


def turned_ring(radius: float, z: float) -> Mesh:
    return ring(radius, 0.0018, (0, 0, z), 32, 6)


def gem_burger():
    bun, ruby, topaz = paint("e2a03f", rough=0.22, metal=0.35), paint("b0183a", rough=0.05, glow=0.25), paint("ffb21e", rough=0.05, glow=0.3)
    plate = full([(0.022, 0.0), (0.020, 0.004), (0.010, 0.010), (0.012, 0.016), (0.046, 0.022), (0.047, 0.025)], curved=False, sides=30)
    low, high = lathe([(0.0330, 0.025), (0.0350, 0.030), (0.0345, 0.038)], 26), lathe([(0.0350, 0.068), (0.0345, 0.080), (0.0270, 0.094), (0.0100, 0.101)], 26)
    leaf = [moved(ellipsoid((0.0070, 0.0095, 0.0040), (0.0290, 0, 0.0440 + 0.0016 * (-1) ** i), 4, 8), yaw=a) for i, a in enumerate(np.arange(14) * math.tau / 14)]
    cheese = moved(block((0.0265, 0.0265, 0.0016), (0, 0, 0.0570)), yaw=math.pi / 4)
    rng = np.random.default_rng(5)
    seeds = []
    for i in range(16):
        a, up = 2.4 * i, 0.55 + 0.85 * rng.uniform()
        at = np.array([0.0335 * math.cos(up) * math.cos(a), 0.0335 * math.cos(up) * math.sin(a), 0.068 + 0.0335 * math.sin(up)])
        seeds.append(moved(ellipsoid((0.0036, 0.0022, 0.0022), rings=4, sides=6), at, a))
    model = [
        Part(join(low, high), bun),
        Part(plate, SILVER),
        Part(join(*leaf), EMERALD),
        Part(cylinder(0.0345, 0.0048, (0, 0, 0.0515), 10), paint("5b2416", rough=0.12)),
        Part(cheese, topaz),
        Part(cylinder(0.0335, 0.0044, (0, 0, 0.0632), 10), ruby),
        Part(join(*seeds), paint("f3fbff", rough=0.02, glow=0.5)),
    ]
    solids = [cylinder(0.0220, 0.0110, (0, 0, 0.0110), 14), cylinder(0.0460, 0.0015, (0, 0, 0.0235), 18), cylinder(0.0350, 0.0240, (0, 0, 0.0490), 20), cylinder(0.0350, 0.0140, (0, 0, 0.0870), 20, 0.0140)]
    return model, solids, Hold((0, 0, 0.0610), 0.071), fine.gem_burger()


def _kinds() -> dict[str, Kind]:
    # Value, mass and toughness are those of the game.
    table: list[tuple[Callable, str, tuple[int, int], float, Toughness]] = [
        (car, "small", (850, 1100), 0.5, NORMAL),
        (tooth, "tiny", (500, 650), 0.5, NORMAL),
        (cocktail, "small", (4500, 5000), 0.5, GLASS),
        (wire_figure, "small", (2000, 3000), 0.65, THIN),
        (goldfish, "small", (1200, 2000), 0.5, THIN),
        (cool_brain, "tiny", (500, 650), 0.5, NORMAL),
        (toast, "tiny", (500, 650), 0.5, NORMAL),
        (banana_bow, "small", (850, 1100), 0.8, NORMAL),
        (cubic_tower, "small", (850, 1100), 0.65, NORMAL),
        (plane, "medium", (1200, 2000), 0.5, NORMAL),
        (ladybug, "medium", (1200, 2000), 2.0, STURDY),
        (gumball, "medium", (5500, 7500), 2.0, NORMAL),
        (cubic_sculpture, "medium", (4500, 5000), 3.0, THIN),
        (pacifier, "medium", (3500, 4500), 3.0, NORMAL),
        (monkey_box, "medium", (2000, 3000), 2.0, DELICATE),
        (handface, "medium", (2000, 3000), 3.0, NORMAL),
        (uranium_mug, "medium", (5500, 7500), 3.5, DELICATE),
        (gem_burger, "medium", (5500, 7500), 3.5, DELICATE),
    ]
    kinds = {}
    for build, size, worth, mass, tough in table:
        model, solids, hold, *looks = build()
        name = build.__name__.replace("_", " ")
        kinds[name] = Kind(name, size, worth, mass, tough, hold, merged(model), tuple(solids), looks=merged(*looks))
    return kinds


class _Goods(Mapping):
    """The goods by their names. They are made when somebody first asks for one: others take only the soft shapes from here."""

    @cached_property
    def made(self) -> dict[str, Kind]:
        return _kinds()

    def __getitem__(self, name: str) -> Kind:
        return self.made[name]

    def __iter__(self):
        return iter(self.made)

    def __len__(self) -> int:
        return len(self.made)


KINDS = _Goods()
