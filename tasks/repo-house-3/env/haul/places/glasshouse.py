"""What two houses of glass are made of: the conservatory of the old manor and the greenhouse of the school of magic.

Walls of iron and old panes with the night behind them, plants that are scans of living ones, creepers whose leaves are
photographs, pots, troughs, garden furniture, and what has fallen on the ground. All of it is only seen; what can be
touched is said by the rooms that use it. Walls look along y with their back at y = 0, everything else is centred.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np

from haul.fine import humps, net
from haul.forms import curve
from haul.furniture import _slab
from haul.joinery import edging, moulding, picture
from haul.paint import Paint, paint
from haul.shapes import Mesh, Model, Part, Skin, block, cylinder, join, merged, moved, parted, placed, ring, tube, upright
from haul.stuff import real, scan
from haul.things import full, smooth

ACROSS = math.pi / 2
PANES = [paint(c, rough=r, clear=k) for c, r, k in (("dfe7e4", 0.16, 0.94), ("d3ddd6", 0.24, 0.90), ("c9d3c8", 0.34, 0.86))]  # old glass, some of it dusty
EARTH, PEBBLES = real("brown_mud_dry", "2b2118", rough=1.0, wide=0.5), real("gravel_floor", "5d574c", rough=0.95, wide=0.5)
COIR = real("thatch_roof_angled", "4d3b25", rough=1.0, wide=0.35)
STEM, TWIG = real("bark_brown_02", "4a4230", rough=0.95, wide=0.2), real("bark_brown_02", "5a4c39", rough=0.95, wide=0.2)

# ---------------------------------------------------------------- iron and glass


def bow(half: float, rise: float, sharp: bool, n: int = 15) -> np.ndarray:
    """The line of an arch over z = 0, from its left foot over its top to the right one: half an ellipse, or with a point."""
    if not sharp:
        a = np.linspace(math.pi, 0, 2 * n - 1)
        return np.column_stack([half * np.cos(a), rise * np.sin(a)])
    r = (half**2 + rise**2) / (2 * half)
    a = np.linspace(0, math.asin(min(rise / r, 1.0)), n)
    left = np.column_stack([r - half - r * np.cos(a), r * np.sin(a)])
    return np.vstack([left, left[::-1][1:] * (-1, 1)])


BAR = np.array([(-0.0075, -0.010), (-0.0075, 0.004), (-0.0035, 0.013), (0.0035, 0.013), (0.0075, 0.004), (0.0075, -0.010)])  # a glazing bar, across and out
FRAME = np.array([(-0.026, -0.016), (-0.026, 0.006), (-0.018, 0.010), (-0.012, 0.020), (0.004, 0.026), (0.018, 0.020), (0.024, 0.010), (0.030, 0.008), (0.030, -0.016)])


def _pane(a, b, low, high, y, rng) -> Mesh:
    """One of many, each a little askew in its putty, so that every one mirrors something else."""
    return moved(block(((b - a) / 2 - 0.004, 0.0013, (high - low) / 2 - 0.004)), ((a + b) / 2, y, (low + high) / 2), rng.normal(0, 0.007), 0, rng.normal(0, 0.007))


def _shards(a, b, low, high, y, rng) -> Mesh:
    """What is left in its frame of a pane that somebody has broken."""
    corners, found = [(a, low), (b, low), (b, high), (a, high)], []
    for k, (x, z) in enumerate(corners):
        (x1, z1), (x2, z2) = corners[k - 1], corners[(k + 1) % 4]
        s, t = rng.uniform(0.25, 0.85, 2)
        tip = np.array([x + 0.55 * s * (x1 - x) + 0.30 * t * (x2 - x), z + 0.55 * s * (z1 - z) + 0.30 * t * (z2 - z)])
        shape = [(x, z), (x + t * (x2 - x), z + t * (z2 - z)), tuple(tip), (x + s * (x1 - x), z + s * (z1 - z))]
        found.append(moved(upright(shape, 0.0013), (0, y, 0)))
    return join(*found)


@cache
def glazed(x0: float, x1: float, foot: float, spring: float, rise: float, bays: int, bars: int, rows: tuple, sharp: bool, iron: Paint, seed: int = 0, broken: tuple = (), y: float = 0.030) -> tuple[Part, ...]:
    """Bays of old panes in frames of cast iron, each under an arch. `bars` is how many panes lie side by side in a bay, and
    `rows` how high the bars across are; `broken` names panes by bay, column and row."""
    rng, metal, panes = np.random.default_rng([seed, 11]), [], [[] for _ in PANES]
    wide = (x1 - x0) / bays
    half = wide / 2 - 0.016
    levels = [foot, *rows, spring]
    for i in range(bays):
        middle = x0 + wide * (i + 0.5)
        top = bow(half, rise, sharp) + (middle, spring)
        metal.append(edging(np.vstack([[(middle - half, foot)], top, [(middle + half, foot)]]), FRAME))
        metal.append(edging([(middle - half, foot), (middle + half, foot)], FRAME))
        ends = np.linspace(middle - half, middle + half, bars + 1)
        for x in ends[1:-1]:
            high = float(np.interp(x, top[:, 0], top[:, 1]))
            metal.append(edging([(x, foot), (x, spring if not sharp else high)], BAR))
        metal += [edging([(middle - half, z), (middle + half, z)], BAR) for z in [*rows, spring]]
        if sharp:  # two smaller arches cross in it
            inner = bow(half, 0.86 * rise, True)
            for s in (1, -1):
                line = np.array([p for p in inner * (s, 1) + (middle + s * half, spring) if abs(p[0] - middle) < half and p[1] < np.interp(p[0], top[:, 0], top[:, 1])])
                if len(line) > 2:
                    metal.append(edging(line, BAR))
        else:  # a fan
            hub = 0.26 * half
            metal += [edging([(middle + hub * math.cos(a), spring + hub * rise / half * math.sin(a)), (middle + half * math.cos(a), spring + rise * math.sin(a))], BAR) for a in np.radians((36, 72, 108, 144))]
            metal.append(edging(bow(hub, hub * rise / half, False, 8) + (middle, spring), BAR))
        for j in range(bars):
            for k, (low, high) in enumerate(zip(levels, levels[1:])):
                if (i, j, k) in broken:
                    panes[0].append(_shards(ends[j], ends[j + 1], low, high, y, rng))
                else:
                    panes[rng.choice(3, p=(0.5, 0.32, 0.18))].append(_pane(ends[j], ends[j + 1], low, high, y, rng))
        panes[rng.integers(2)].append(moved(upright([tuple(p) for p in bow(half - 0.004, rise - 0.004, sharp)[::-1]], 0.0013), (middle, y, spring + 0.002)))
    return (Part(moved(join(*metal), (0, y, 0)), iron), *(Part(join(*some), glass) for some, glass in zip(panes, PANES) if some))


@cache
def column(high: float, radius: float, iron: Paint) -> tuple[Part, ...]:
    """A slender one of cast iron, with rings and a small capital."""
    r = radius
    line = [(2.1 * r, 0.0), (2.1 * r, 0.02), (1.5 * r, 0.035), (1.7 * r, 0.05), (1.05 * r, 0.075), (1.0 * r, 0.30 * high), (1.35 * r, 0.30 * high + 0.008), (1.35 * r, 0.30 * high + 0.022), (0.95 * r, 0.30 * high + 0.03),
            (0.88 * r, high - 0.13), (1.25 * r, high - 0.122), (1.25 * r, high - 0.108), (0.9 * r, high - 0.10), (1.1 * r, high - 0.07), (1.9 * r, high - 0.03), (2.1 * r, high - 0.024), (2.1 * r, high)]
    return (Part(full(line, False, 20), iron),)


def plinth(x0: float, x1: float, deep: float, high: float, stones: tuple[Paint, ...], sill: Paint, seed: int = 0) -> Model:
    """The low wall below it, of two courses of stone, with a sill that sheds the rain."""
    rng, model = np.random.default_rng([seed, 13]), []
    for row, (low, top) in enumerate(((0.0, 0.52 * (high - 0.05)), (0.52 * (high - 0.05), high - 0.05))):
        ends = [x0]
        while ends[-1] < x1 - 0.01:
            step = rng.uniform(0.38, 0.72) * (0.6 if len(ends) == 1 and row else 1.0)
            ends.append(x1 if ends[-1] + step > x1 - 0.3 else ends[-1] + step)
        for a, b in zip(ends, ends[1:]):
            model.append(Part(_slab(a + 0.002, b - 0.002, -0.02, deep - 0.02 + rng.uniform(-0.004, 0.004), low + 0.002, top - 0.002, 0.004), stones[rng.integers(len(stones))]))
    ends = np.linspace(x0, x1, max(2, round((x1 - x0) / 0.9) + 1))
    line = [(-0.02, high - 0.05), (deep - 0.012, high - 0.05), (deep - 0.010, high - 0.042), (deep, high - 0.038), (deep + 0.002, high - 0.012), (deep - 0.006, high - 0.004), (-0.02, high)]
    return [*model, *(Part(moulding(line, a + 0.0012, b - 0.0012), sill) for a, b in zip(ends, ends[1:]))]


def night(view: str, share: tuple[float, float], x0: float, x1: float, low: float, high: float, y: float, glow: float = 0.30, colour: str | None = None) -> Part:
    """What lies behind a wall of glass: a part of a wide photograph."""
    return picture(real(view, colour, glow=glow), (*share, 0.0, 1.0), [(x0, low), (x1, low), (x1, high), (x0, high)], y)


# ---------------------------------------------------------------- plants

SCANS = {  # which part of which scan
    "fern": ("fern_02", "fern_02_b"), "wide fern": ("fern_02", "fern_02_c"), "small fern": ("fern_02", "fern_02_d"), "young fern": ("fern_02", "fern_02_a"),
    "tree": ("pachira_aquatica_01", ("pachira_aquatica_01_bark_d", "pachira_aquatica_01_leaves_d")), "braided": ("pachira_aquatica_01", ("pachira_aquatica_01_bark_a", "pachira_aquatica_01_leaves_a")),
    "shrub": ("pachira_aquatica_01", ("pachira_aquatica_01_bark_c", "pachira_aquatica_01_leaves_c")), "young tree": ("pachira_aquatica_01", ("pachira_aquatica_01_bark_b", "pachira_aquatica_01_leaves_b")),
    "calathea": ("calathea_orbifolia_01", "calathea_orbifolia_01_a"), "calathea b": ("calathea_orbifolia_01", "calathea_orbifolia_01_b"), "calathea c": ("calathea_orbifolia_01", "calathea_orbifolia_01_c"),
    "seedling": ("calathea_orbifolia_01", "calathea_orbifolia_01_d"), "seedling b": ("calathea_orbifolia_01", "calathea_orbifolia_01_e"),
    "anthurium": ("anthurium_botany_01", "anthurium_botany_01_a"), "anthurium b": ("anthurium_botany_01", "anthurium_botany_01_b"), "anthurium c": ("anthurium_botany_01", "anthurium_botany_01_c"),
    "small anthurium": ("anthurium_botany_01", "anthurium_botany_04_d"), "arrow": ("potted_plant_02", "potted_plant_02_leaves"), "aloe": ("potted_plant_04", ("potted_plant_04_plant", "potted_plant_04_ground")),
    "heath": ("wild_rooibos_bush", "wild_rooibos_bush_c"), "dry heath": ("wild_rooibos_bush", "wild_rooibos_bush_e"),
}


def grown(kind: str, high: float, at=(0.0, 0.0, 0.0), yaw: float = 0.0, lean: float = 0.0, roll: float = 0.0, tint: str | None = None) -> Model:
    """A living plant of some height, whose roots are at that place."""
    name, parts = SCANS[kind]
    return placed(scan(name, (None, None, high), only=parts, back=False, tint=tint), at, yaw, lean, roll)


POT_HIGH, EARTH_AT = 0.83, 0.70  # of a pot, as shares of its width


@cache
def pot(wide: float, tint: str | None = None) -> tuple[Part, ...]:
    """A pot of clay with earth in it."""
    return (*scan("planter_pot_clay", (wide, wide, None), back=False, tint=tint), Part(_ground(0.40 * wide, EARTH_AT * wide, round(1e3 * wide)), EARTH))


def _ground(radius: float, z: float, seed: int) -> Mesh:
    """Loose earth in something round."""
    r, a = np.meshgrid(np.linspace(radius, 0.004, 7), np.arange(18) * math.tau / 18, indexing="ij")
    p = np.stack([r * np.cos(a), r * np.sin(a), np.full(r.shape, z)], axis=2)
    p[..., 2] += (0.05 * humps(p.reshape(-1, 3), 0.5 * radius, seed, 3).reshape(r.shape) + 0.08 * (1 - (r / radius) ** 2)) * radius
    return net(p, True)


def potted(kind: str, wide: float, high: float, yaw: float = 0.0, tint: str | None = None) -> Model:
    """A plant in a pot; `high` is what stands out of it."""
    return [*pot(wide, tint), *grown(kind, high, (0, 0, EARTH_AT * wide), yaw)]


# The leaves of two scans, as places in their photographs: left, right, low and high end, and where the stalk begins in that
IVY, CREEPER = "potted_plant_01:potted_plant_01_leaves", "potted_plant_02:potted_plant_02_leaves"
BLADES = {
    IVY: [((0.022, 0.452, 0.596, 0.985), (0.50, 0.28)), ((0.520, 0.820, 0.703, 0.988), (0.50, 0.25)), ((0.442, 0.818, 0.232, 0.622), (0.52, 0.30)), ((0.022, 0.300, 0.030, 0.296), (0.52, 0.20))],
    CREEPER: [((0.030, 0.445, 0.385, 0.990), (0.51, 0.34)), ((0.427, 0.716, 0.520, 0.980), (0.50, 0.30)), ((0.716, 0.966, 0.625, 0.985), (0.50, 0.30)), ((0.090, 0.380, 0.028, 0.440), (0.48, 0.32)), ((0.392, 0.905, 0.018, 0.536), (0.50, 0.24))],
}
DARK_GREEN = {IVY: "3e4a24", CREEPER: "44562f"}  # as they are in the shade of a house
ROUND = np.column_stack([0.5 + 0.515 * np.sin(np.arange(12) * math.tau / 12), 0.5 + 0.515 * np.cos(np.arange(12) * math.tau / 12)])
ARROW = np.array([(0.5, 1.0), (0.70, 0.86), (0.90, 0.62), (1.0, 0.32), (1.0, 0.0), (0.72, 0.02), (0.5, 0.20), (0.28, 0.02), (0.0, 0.0), (0.0, 0.32), (0.10, 0.62), (0.30, 0.86)])


def leaves(kind: str, at, tips, faces, long, rng, colour: str | None = None, flat: float = 1.0) -> Part:
    """Many single leaves: where their stalks end, to where their tips point, to where they look, and how long they are."""
    at, tips, faces = (np.asarray(each, dtype=float).reshape(-1, 3) for each in (at, tips, faces))
    long = np.broadcast_to(np.asarray(long, dtype=float), len(at))
    points, uvs, normals, sides = [], [], [], []
    for number, (p, tip, face, size) in enumerate(zip(at, tips, faces, long)):
        (left, right, low, high), (cx, cz) = BLADES[kind][rng.integers(len(BLADES[kind]))]
        outline = np.vstack([[(cx, cz)], ROUND if kind == IVY else ARROW])
        shape = (right - left) / (high - low)
        s, t = (outline[:, 0] - cx) * shape * size, (outline[:, 1] - cz) * size
        tip = tip / np.linalg.norm(tip)
        side = np.cross(tip, face)
        side /= max(np.linalg.norm(side), 1e-9)
        face = np.cross(side, tip)
        fold, droop = flat * rng.uniform(0.10, 0.42), flat * rng.uniform(0.1, 0.9)
        up = -fold * np.abs(s) - droop * np.maximum(t, 0) ** 2 / max(size, 1e-6) * 0.45
        points.append(p + s[:, None] * side + t[:, None] * tip + up[:, None] * face)
        uvs.append(np.column_stack([left + (right - left) * outline[:, 0], low + (high - low) * outline[:, 1]]))
        bend = face + fold * np.sign(s)[:, None] * side + (0.9 * droop * np.maximum(t, 0) / max(size, 1e-6))[:, None] * tip
        normals.append(bend / np.linalg.norm(bend, axis=1, keepdims=True))
        k, n = np.arange(1, len(outline)), len(outline)
        sides.append(np.column_stack([np.zeros(n - 1, int), k, k % (n - 1) + 1]) + number * n)
    mesh = Skin(np.vstack(points), np.vstack(sides), np.vstack(uvs), np.vstack(normals))
    a, b, c = (mesh[0][mesh[1][:, k]] for k in range(3))
    wrong = np.einsum("ij,ij->i", np.cross(b - a, c - a), mesh.normals[mesh[1][:, 0]]) < 0
    mesh[1][wrong] = mesh[1][wrong][:, ::-1]
    return Part(mesh, real(kind, colour or DARK_GREEN[kind], rough=0.48, metal=0.0, lay="own"))


def creeping(kind: str, lines, seed: int, size=(0.05, 0.10), step: float = 0.035, out=(0.0, 1.0, 0.0), away: float = 0.03, colour: str | None = None, thick: float = 0.0035) -> Model:
    """Shoots along some lines, with leaves on both sides of them. `out` is where the light comes from: there the leaves look."""
    rng, out = np.random.default_rng([seed, 29]), np.asarray(out, dtype=float)
    at, tips, faces, long, wood = [], [], [], [], []
    for line in lines:
        line = np.asarray(line, dtype=float)
        n = max(5, round(float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum()) / step))
        p = curve(line, n)
        wood.append(tube(p, np.linspace(thick, 0.3 * thick, n), 6))
        way = np.gradient(p, axis=0)
        way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
        for k in range(1, n):
            face = out + rng.normal(0, 0.38, 3) + (0, 0, 0.35)
            face /= np.linalg.norm(face)
            side = np.cross(way[k], face) * (1 if k % 2 else -1)
            tip = 0.75 * side + 0.35 * way[k] + rng.normal(0, 0.35, 3) + (0, 0, -0.55)
            tip -= face * (tip @ face)
            here = p[k] + away * (0.45 * face + 0.8 * side / max(np.linalg.norm(side), 1e-9)) * rng.uniform(0.6, 1.3)
            wood.append(tube([p[k], 0.5 * (p[k] + here) + 0.004 * face, here], [0.0013, 0.0011, 0.0009], 4))
            at.append(here)
            tips.append(tip)
            faces.append(face)
            long.append(rng.uniform(*size) * (1.0 - 0.45 * (k / n) ** 3))
    return [Part(join(*wood), STEM), leaves(kind, at, tips, faces, long, rng, colour)]


def climbing(kind: str, wide: float, high: float, seed: int, shoots: int, size=(0.05, 0.10), low: float = 0.0, step: float = 0.035, colour: str | None = None) -> Model:
    """A creeper on a wall: old wood at its foot, from which shoots go up and to the sides."""
    rng, lines = np.random.default_rng([seed, 31]), []
    for k in range(shoots):
        x, z = rng.uniform(-0.16, 0.16) * wide, low
        goal, tall = (2 * (k + rng.uniform(0.2, 0.8)) / shoots - 1) * 0.5 * wide, low + (high - low) * rng.uniform(0.55, 1.0)
        t = np.linspace(0, 1, 8)
        line = np.column_stack([x + (goal - x) * t**0.8 + np.cumsum(rng.normal(0, 0.028, 8)) * t, 0.012 + 0.006 * rng.random(8), z + (tall - z) * t])
        lines.append(line)
        for j in rng.choice(np.arange(3, 7), 2, replace=False):  # and what branches off
            to = line[j] + (rng.choice((-1, 1)) * rng.uniform(0.15, 0.42), 0.0, rng.uniform(-0.05, 0.40))
            to[2] = min(to[2], high)
            lines.append(np.array([line[j], 0.5 * (line[j] + to) + (0, 0.004, 0.05), to]))
    wood = [tube(curve(line[:6], 24), np.linspace(0.011, 0.004, 24) * rng.uniform(0.7, 1.2), 8) for line in lines[::3]]
    return [Part(join(*wood), TWIG), *creeping(kind, lines, seed, size, step, colour=colour)]


def trailing(kind: str, radius: float, z: float, seed: int, shoots: int, long=(0.25, 0.6), size=(0.045, 0.085), arc=(0.0, math.tau), colour: str | None = None) -> Model:
    """Shoots that hang over the rim of a round thing."""
    rng, model = np.random.default_rng([seed, 37]), []
    for k in range(shoots):
        a, down = arc[0] + (arc[1] - arc[0]) * (k + rng.uniform(0.2, 0.8)) / shoots, rng.uniform(*long)
        way, r = np.array([math.cos(a), math.sin(a)]), radius
        line = [(*(0.55 * r * way), z), (*(1.02 * r * way), z + 0.035), (*(1.22 * r * way + rng.normal(0, 0.015, 2)), z - 0.10 * down), (*(1.24 * r * way + rng.normal(0, 0.025, 2)), z - 0.55 * down), (*(1.20 * r * way + rng.normal(0, 0.035, 2)), z - down)]
        model += creeping(kind, [line], 100 * seed + k, size, 0.038, (*way, 0.1), 0.024, colour, 0.0026)
    return model


def fallen(places, seed: int, size=(0.04, 0.085), colour: str = "6a5433") -> Part:
    """Dry leaves on the ground."""
    rng, places = np.random.default_rng([seed, 41]), np.asarray(places, dtype=float).reshape(-1, 3)
    a = rng.uniform(0, math.tau, len(places))
    tips = np.column_stack([np.cos(a), np.sin(a), rng.uniform(0.0, 0.16, len(places))])
    return leaves(IVY, places + (0, 0, 0.006), tips, np.column_stack([rng.normal(0, 0.16, (len(places), 2)), np.ones(len(places))]), rng.uniform(*size, len(places)), rng, colour, 0.5)


def strewn(middle, inner: float, outer: float, count: int, seed: int, z: float = 0.0, arc=(0.0, math.tau)) -> np.ndarray:
    """Places around something, thicker near it."""
    rng = np.random.default_rng([seed, 43])
    a, r = rng.uniform(*arc, count), inner + (outer - inner) * rng.random(count) ** 1.7
    return np.column_stack([middle[0] + r * np.cos(a), middle[1] + r * np.sin(a), np.full(count, z)])


def tufts(places, seed: int, size=(0.7, 1.5)) -> Model:
    """Cushions of moss, each on a place and as it was scanned, a few centimetres wide."""
    rng, names = np.random.default_rng([seed, 47]), [f"moss_01_{k}_LOD0" for k in "abcdefghij"]
    found: Model = []
    for p in np.asarray(places, dtype=float).reshape(-1, 3):
        s = rng.uniform(*size)
        found += placed(scan("moss_01", (None, None, 0.022 * s), only=names[rng.integers(len(names))], back=False), p - (0, 0, 0.002), rng.uniform(0, math.tau))
    return merged(found)


# ---------------------------------------------------------------- things of a garden


def bistro_table(high: float, radius: float, metal: Paint, legs: Paint) -> Model:
    """A round table of sheet iron, with a rolled rim and three legs of flat bar that cross in a ring. Its top is at `high`."""
    r, steps = radius, 72
    line = smooth([(0.0, high), (0.55 * r, high), (0.93 * r, high), (0.985 * r, high - 0.001), (r, high - 0.006), (r, high - 0.013), (0.985 * r, high - 0.017), (0.965 * r, high - 0.013), (0.95 * r, high - 0.004), (0.5 * r, high - 0.003), (0.0, high - 0.003)], 2)
    top = full(line[::-1], False, steps)
    bars = []
    for k in range(3):
        a = k * math.tau / 3 + 0.4
        path = curve([(0.80 * r, 0, high - 0.004), (0.45 * r, 0, 0.62 * high), (0.16 * r, 0, 0.42 * high), (0.50 * r, 0, 0.16 * high), (0.92 * r, 0, 0.012), (1.0 * r, 0, 0.004)], 26)
        flat = np.stack([np.column_stack([path[:, 0] + dx, np.full(len(path), dy), path[:, 2] + dz]) for dx, dy, dz in ((0, -0.0095, 0), (0, 0.0095, 0), (0.0035, 0.0095, 0.002), (0.0035, -0.0095, 0.002))], axis=1)
        bars.append(moved(net(flat[:, ::-1], True), yaw=a))
        bars.append(moved(cylinder(0.006, 0.003, sides=12), (0.80 * r * math.cos(a), 0.80 * r * math.sin(a), high + 0.0008)))
    bars += [ring(0.17 * r, 0.0045, (0, 0, 0.42 * high), 32, 8), ring(0.52 * r, 0.0045, (0, 0, 0.165 * high), 44, 8)]
    return [Part(top, metal), Part(join(*bars), legs)]


def folding_chair(wide: float, deep: float, high: float, tint: str = "5f5140") -> Model:
    """One of slats on a frame of iron, as they stand in parks. It looks along y."""
    return scan("outdoor_table_chair_set_01", (wide, deep, high), turn=0, only="outdoor_table_chair_set_01_chair_01", back=False, tint=tint)


def finial(radius: float, high: float, stone: Paint) -> Part:
    """A pineapple of stone, as it crowns fountains and gateposts."""
    t, a = np.meshgrid(np.linspace(0, 1, 60), np.arange(80) * math.tau / 80, indexing="ij")
    r = np.interp(t, (0, 0.10, 0.16, 0.24, 0.42, 0.62, 0.80, 0.92, 1.0), (0.80, 0.60, 0.42, 0.78, 1.0, 0.95, 0.70, 0.36, 0.03))
    body = np.clip((t - 0.22) / 0.06, 0, 1) * np.clip((0.97 - t) / 0.08, 0, 1)
    scales = np.abs(np.sin(5 * a + 26 * t) * np.sin(5 * a - 26 * t)) ** 0.55
    r = radius * r * (1 - 0.16 * body * (1 - scales))
    return Part(net(np.stack([r * np.cos(a), r * np.sin(a), high * t], axis=2), True), stone)


def lobed(line, count: int, deep: float, low: float, high: float, sides: int = 192) -> Mesh:
    """Turned, with rounded lobes all around between two heights, as the under side of a stone bowl has them."""
    line = smooth(line, 5)
    a = np.arange(sides) * math.tau / sides
    fade = np.clip(np.minimum(line[:, 1] - low, high - line[:, 1]) / (0.35 * (high - low)), 0, 1)
    r = line[:, :1] * (1 - deep * fade[:, None] * (1 - np.abs(np.sin(count / 2 * a))[None, :] ** 0.7))
    return net(np.stack([r * np.cos(a), r * np.sin(a), np.repeat(line[:, 1:], sides, axis=1)], axis=2), True)


# ---------------------------------------------------------------- what grows in a greenhouse of magicians

CAPS = [real("leather_white", c, rough=0.55, coat=0.10, glow=g, wide=0.22, bump=1.6) for c, g in (("544b3c", 0.0), ("5b5343", 0.0), ("645c4b", 0.01))]  # from its middle to its rim
GILLS, VEIL = paint("9fdccb", rough=0.6, glow=0.9), paint("b9b8a4", rough=0.9)
STALK = real("plastered_wall", "bdb8a4", rough=0.85, wide=0.25)
SKIN_GREEN, SKIN_DARK = real("leather_white", "4c5c2a", rough=0.62, coat=0.06, wide=0.22, bump=2.0), real("leather_white", "323f20", rough=0.66, coat=0.04, wide=0.22, bump=2.0)
MAW, LIP = real("leather_white", "661a22", rough=0.42, coat=0.35, wide=0.16, bump=2.4), real("leather_white", "7a7c40", rough=0.55, coat=0.08, wide=0.20, bump=1.6)
TOOTH, DROP = paint("b9bd7c", rough=0.40, coat=0.3), paint("e4efe2", rough=0.02, clear=0.90)


def toadstool(high: float, wide: float, seed: int, fine: float = 1.0, caps=CAPS, gills=GILLS) -> Model:
    """A mushroom whose gills shine, as some in woods really do. `wide` is the radius of its cap."""
    rng = np.random.default_rng([seed, 53])
    n, rows = max(20, round(72 * fine)), max(8, round(22 * fine))
    a, t = np.arange(n) * math.tau / n, np.linspace(0, 1, rows)
    top = np.column_stack([np.interp(t, (0, 0.25, 0.5, 0.75, 0.9, 1.0), (0.004, 0.30, 0.58, 0.83, 0.95, 1.0)), np.interp(t, (0, 0.25, 0.5, 0.75, 0.9, 1.0), (0.47, 0.435, 0.34, 0.19, 0.075, -0.02))])[::-1]
    wave = 1 + 0.030 * np.cos(3 * a + rng.uniform(0, 6)) + 0.016 * np.cos(7 * a + rng.uniform(0, 6))
    dip = 0.05 * np.cos(2 * a + rng.uniform(0, 6)) + 0.03 * np.cos(5 * a + rng.uniform(0, 6))
    r = top[:, :1] * (1 + (wave[None] - 1) * top[:, :1])
    p = wide * np.stack([r * np.cos(a), r * np.sin(a), top[:, 1:] + dip[None] * top[:, :1] ** 3], axis=2)
    cap = net(p, True)
    out = lambda v: np.hypot(v[:, 0], v[:, 1]) / wide + 0.07 * humps(v / wide, 0.35, seed) + 0.02 * np.cos(12 * np.arctan2(v[:, 1], v[:, 0]))
    model, rest = [], cap
    for colour, above in zip(caps, (0.50, 0.88)):  # one shade after the other, so that no line is seen
        inside, rest = parted((rest[0], rest[1]), out(np.asarray(rest[0])) - above)
        model += [Part(inside, colour)] if inside is not None else []
        if rest is None:
            break
    model += [Part(rest, caps[-1])] if rest is not None else []
    under = np.stack([np.concatenate([[c * wave * math.cos(0)], [0.16 * np.ones(n)]]) for c in (0.985,)], axis=0)[0]
    q = wide * np.stack([under * np.cos(a), under * np.sin(a), np.stack([-0.03 + dip, 0.05 * np.ones(n)])], axis=2)
    model.append(Part(net(q[::-1], True), caps[-1]))
    count = max(18, round(84 * fine))
    g, w, d = np.arange(count) * math.tau / count, np.interp(np.arange(count) * math.tau / count, a, wave, period=math.tau), np.interp(np.arange(count) * math.tau / count, a, dip, period=math.tau)
    plates = []
    for angle, far, low in zip(g, w, d):
        s = np.linspace(0.17, 0.965 * far, 5)
        up = np.interp(s, (0.16, 0.985 * far), (0.05, -0.03 + low))
        deep = 0.075 * np.sin(math.pi * np.linspace(0.14, 0.97, 5)) + 0.008
        plates.append(wide * np.stack([np.stack([s * math.cos(angle), s * math.sin(angle), z], axis=1) for z in (up, up - deep)]))
    k = np.arange(4)
    faces = np.vstack([np.column_stack([k, k + 1, k + 6]), np.column_stack([k, k + 6, k + 5])])
    model.append(Part((np.concatenate([x.reshape(-1, 3) for x in plates]), np.vstack([np.vstack([faces, faces[:, ::-1]]) + 10 * i for i in range(count)])), gills))
    r = 0.20 * wide + 0.004
    lean = rng.uniform(-0.05, 0.05, 2) * high
    height = np.linspace(0, 1, max(8, round(26 * fine)))
    b = np.arange(max(12, round(40 * fine))) * math.tau / max(12, round(40 * fine))
    size = r * np.interp(height, (0, 0.06, 0.18, 0.55, 0.93, 1.0), (1.65, 1.55, 1.12, 0.86, 0.92, 1.12))[:, None] * (1 + 0.022 * np.cos(17 * b + 3 * np.sin(9 * height[:, None])) + 0.02 * np.cos(5 * b))
    bend = np.outer(np.sin(math.pi * height), lean)
    foot = -high  # its foot lies so far below the cap
    model.append(Part(net(np.stack([size * np.cos(b) + bend[:, :1], size * np.sin(b) + bend[:, 1:], np.broadcast_to((foot + (high + 0.05 * wide) * height)[:, None], size.shape)], axis=2), True), STALK))
    if fine > 0.6:  # the skirt that is left of its veil, and some of it on the cap
        s = np.linspace(0, 1, 7)[:, None]
        skirt = r * (0.90 + 1.25 * s**1.4) * (1 + 0.05 * s * np.cos(9 * a + 1) + 0.07 * s * np.cos(4 * a + seed) + 0.05 * s * np.cos(13 * a + 2 * seed))
        model.append(Part(net(np.stack([skirt * np.cos(a) + bend[-6, 0], skirt * np.sin(a) + bend[-6, 1], np.broadcast_to(-0.20 * high - 0.55 * r * s**1.3, skirt.shape)], axis=2)[::-1], True), VEIL))
        for _ in range(round(26 * fine)):
            at, far = rng.uniform(0, math.tau), rng.uniform(0.05, 0.86) ** 0.8
            z = float(np.interp(far, top[::-1, 0], top[::-1, 1]))
            flat = 0.035 * rng.uniform(0.5, 1.4) * wide
            slope = math.atan2(float(np.interp(far - 0.03, top[::-1, 0], top[::-1, 1])) - z, 0.03)
            patch = cylinder(flat, 0.16 * flat, sides=7, top_radius=0.72 * flat)
            model.append(Part(moved(moved(patch, yaw=rng.uniform(0, 6)), (wide * far * math.cos(at), wide * far * math.sin(at), wide * z + 0.10 * flat), at, slope), VEIL))
    return placed(merged(model), (0, 0, high))


def cluster(places, seed: int, size=(0.012, 0.034)) -> Model:
    """Small ones that shine, close together, each standing up from its place."""
    rng, found = np.random.default_rng([seed, 59]), []
    for k, p in enumerate(np.asarray(places, dtype=float).reshape(-1, 3)):
        wide = rng.uniform(*size)
        found += placed(toadstool(wide * rng.uniform(1.4, 2.8), wide, 7 * seed + k % 5, 0.30), p, rng.uniform(0, 6), rng.normal(0, 0.18), rng.normal(0, 0.18))
    return merged(found)


def trap(size: float, above: float = 0.62, below: float = 0.42, seed: int = 0) -> Model:
    """The jaws of a plant that eats flies, only far too big: two leaves on a hinge along x that open to +y, 0.40 wide and
    0.36 long at size 1, with long bristles along their edges."""
    from haul.fine import patchy, shaded

    rng, model = np.random.default_rng([seed, 61]), []
    u, v = np.meshgrid(np.linspace(-1, 1, 57), np.linspace(0, 1, 27), indexing="xy")
    rim = np.sqrt(np.maximum(1 - np.abs(u) ** 2.6, 0))
    for angle, up in ((above, 1.0), (below, -1.0)):
        x = 0.185 * u * (1 + 0.16 * np.sin(math.pi * v))
        s = 0.012 + 0.31 * v * rim
        out = 0.085 * np.sin(math.pi * 0.90 * v**0.75) * (1 - 0.55 * u**2) + 0.006 * np.sin(9 * u + 2) * v**2
        along, normal = np.array([0, math.cos(angle), math.sin(angle)]), np.array([0, -math.sin(angle), math.cos(angle)])
        middle = np.stack([x, 0 * x, 0 * x], axis=2) + s[..., None] * along + out[..., None] * normal
        thick = (0.0085 * (1 - v) + 0.0035)[..., None] * normal
        flip = np.array([1.0, 1.0, up])
        outer, inner = (middle + thick) * flip, (middle - 0.3 * thick) * flip
        for grid, back in ((outer, up > 0), (inner, up < 0)):
            mesh = net(grid)
            faces = mesh[1] if back else mesh[1][:, ::-1]
            mesh = (mesh[0], faces)
            if grid is outer:
                model.append(Part(mesh, SKIN_GREEN))
            else:
                model += shaded(mesh, patchy(v.ravel() * rim.ravel() ** 0.3 + 0.05 * humps(mesh[0], 0.05, seed), 0.80), (MAW, LIP))
        model.append(Part(tube((middle[-1] * flip)[1:-1], 0.0052, 8), LIP))
        for k in np.linspace(3, 53, 23).round().astype(int):
            base, way = middle[-1, k], along + np.array([0.75 * u[-1, k] ** 3, 0, 0]) + rng.normal(0, 0.05, 3)
            way /= np.linalg.norm(way)
            long = 0.105 * (1 - 0.45 * abs(u[-1, k]) ** 2) * rng.uniform(0.85, 1.1)
            line = [base, base + 0.45 * long * way, base + 0.80 * long * way - 0.10 * long * normal, base + 1.0 * long * way - 0.34 * long * normal]
            model.append(Part(tube(curve(np.array(line) * flip, 9), np.linspace(0.0052, 0.0007, 9), 7), TOOTH))
        for k in (18, 28, 39):  # the hairs that shut it
            base = middle[12, k]
            model.append(Part(tube(np.array([base, base - 0.014 * normal, base - 0.030 * normal + 0.004 * along]) * flip, [0.0014, 0.0010, 0.0004], 5), SKIN_DARK))
        if up < 0:
            for k in (14, 25, 33, 43):
                p = middle[-1, k] * flip
                model.append(Part(tube([p + (0, 0, -0.002), p + (0, 0, -0.011), p + (0, 0, -0.018), p + (0, 0, -0.023)], [0.0012, 0.0022, 0.0040, 0.0010], 9), DROP))
    model.append(Part(tube([(-0.17, 0.008, 0), (-0.09, -0.004, 0), (0, -0.008, 0), (0.09, -0.004, 0), (0.17, 0.008, 0)], [0.006, 0.014, 0.018, 0.014, 0.006], 12), SKIN_DARK))
    return [Part((np.asarray(mesh[0]) * size, mesh[1]), colour) for mesh, colour in merged(model)]


def fiddlehead(high: float, seed: int = 0) -> Model:
    """A fern that has not opened yet: a coil on a hairy stalk."""
    rng = np.random.default_rng([seed, 67])
    a = np.linspace(0, 1.9 * math.tau, 60)
    r = 0.17 * high * np.exp(-a / 4.6)
    coil = np.column_stack([r * np.cos(a) - 0.17 * high, 0.02 * high * np.sin(0.5 * a), 0.80 * high + r * np.sin(a)])
    stem = np.column_stack([0.05 * high * np.sin(np.linspace(0, 2.6, 16)) - 0.025 * high, np.zeros(16), np.linspace(0, 0.80 * high, 16)])
    stem[:, 0] += np.linspace(0, coil[0, 0] - stem[-1, 0], 16)
    line = np.vstack([stem[:-1], coil])
    thick = high * np.concatenate([np.linspace(0.024, 0.020, 15), np.linspace(0.020, 0.006, 60)])
    buds = [moved(cylinder(0.0075 * high * (1 - k / 70), 0.012 * high * (1 - k / 75), sides=7, top_radius=0.002 * high), p, rng.uniform(0, 6), rng.normal(0, 0.5)) for k, p in enumerate(coil[4:52:2])]
    hairs = [tube([line[k], line[k] + 0.035 * high * w / np.linalg.norm(w) + (0, 0, 0.01 * high)], [0.0009, 0.0003], 3) for k in rng.integers(0, 15, 34) for w in [rng.normal(0, 1, 3) * (1, 1, 0.3)]]
    return [Part(join(tube(line, thick, 10), *buds), SKIN_GREEN), Part(join(*hairs), TWIG)]


def bells(high: float, seed: int, petals: Paint, light: Paint, count: int = 4) -> Model:
    """A stalk that bends over, with flowers hanging from it that shine from within."""
    rng, model = np.random.default_rng([seed, 71]), []
    line = curve([(0, 0, 0), (0.02 * high, 0, 0.45 * high), (0.10 * high, 0.01, 0.82 * high), (0.30 * high, 0.02, 1.0 * high), (0.55 * high, 0.02, 0.90 * high)], 40)
    model.append(Part(tube(line, np.linspace(0.0035, 0.0014, 40), 8), SKIN_GREEN))
    a, t = np.arange(40) * math.tau / 40, np.linspace(0, 1, 14)
    for k, i in enumerate(np.linspace(20, 39, count).round().astype(int)):
        size, p = 0.15 * high * (1 - 0.10 * k), line[i]
        r = np.interp(t, (0, 0.12, 0.45, 0.78, 1.0), (0.05, 0.30, 0.40, 0.46, 0.72))[:, None] * (1 + 0.17 * np.clip(t - 0.6, 0, 1)[:, None] * 2.5 * np.cos(5 * a) + 0.03 * np.cos(5 * a))
        z = -1.25 * t[:, None] - 0.10 * np.clip(t - 0.7, 0, 1)[:, None] * np.cos(5 * a) * 3
        bell = size * np.stack([r * np.cos(a), r * np.sin(a), np.broadcast_to(z, r.shape)], axis=2)
        at, yaw, tilt = p + (0, 0, -0.012 * high / 0.25), rng.uniform(0, 6), rng.normal(0, 0.16)
        model += [Part(moved(net(bell[::-1], True), at, yaw, tilt), petals), Part(moved(net(0.96 * bell, True), at, yaw, tilt), petals)]
        model.append(Part(moved(join(*(tube([(0, 0, -0.2 * size), (0.10 * size * math.cos(b), 0.10 * size * math.sin(b), -0.95 * size)], [0.02 * size, 0.055 * size], 6) for b in np.arange(3) * math.tau / 3)), at, yaw, tilt), light))
        model.append(Part(join(tube([p, 0.5 * (p + at) + (0.002, 0, 0), at], 0.0010, 5), moved(cylinder(0.07 * size + 0.001, 0.05 * size, sides=9), at)), SKIN_GREEN))
    return merged(model)


def watcher(high: float, seed: int = 0) -> Model:
    """A flower that looks back."""
    rng, r = np.random.default_rng([seed, 73]), 0.115 * high
    t, a = np.meshgrid(np.linspace(math.pi, 0, 26), np.arange(36) * math.tau / 36, indexing="ij")
    ball = net(r * np.stack([np.sin(t) * np.cos(a), np.sin(t) * np.sin(a), np.cos(t)], axis=2), True)
    white, veins = paint("cfc6b4", rough=0.16, coat=1.0), paint("8c3a34", rough=0.3, coat=0.6)
    model = [Part(ball, white)]
    for b in rng.uniform(0, math.tau, 13):  # fine veins, from behind towards the iris
        s = np.linspace(1.9, rng.uniform(0.75, 1.15), 9)
        w = b + np.cumsum(rng.normal(0, 0.09, 9))
        model.append(Part(tube(1.003 * r * np.column_stack([np.sin(s) * np.cos(w), np.sin(s) * np.sin(w), np.cos(s)]), np.linspace(0.010, 0.004, 9) * r, 4), veins))
    n = 72
    b, inner = np.arange(n) * math.tau / n, 0.20 * r
    for shade, colour in enumerate((paint("3f7f78", rough=0.1, coat=1.0), paint("8db89a", rough=0.1, coat=1.0))):
        outline = np.vstack([np.column_stack([0.52 * r * np.cos(b), 0.52 * r * np.sin(b)]), np.column_stack([inner * np.cos(b), inner * np.sin(b)])])
        z = np.sqrt(np.maximum(r * r - (outline**2).sum(axis=1), 0)) + 0.012 * r
        k = np.arange(n)[rng.random(n) < 0.55] if shade else np.arange(n)
        faces = np.vstack([np.column_stack([k, (k + 1) % n, n + (k + 1) % n]), np.column_stack([k, n + (k + 1) % n, n + k])])
        model.append(Part((np.column_stack([outline, z + 0.004 * r * shade]), faces), colour))
    model.append(Part(moved(cylinder(1.06 * inner, 0.006 * r, sides=28), (0, 0, 1.0 * r)), paint("0b0a0a", rough=0.08, coat=1.0)))
    for s in (1, -1):  # lids like petals
        w, q = np.meshgrid(np.linspace(-1.35, 1.35, 25), np.linspace(0.62, 1.75, 12), indexing="xy")
        lid = 1.10 * r * np.stack([np.sin(q) * np.sin(w), s * np.sin(q) * np.cos(w), np.cos(q)], axis=2)
        mesh = net(lid)
        model += [Part(mesh, SKIN_DARK), Part((mesh[0], mesh[1][:, ::-1]), SKIN_DARK)]
        model.append(Part(tube(lid[0], 0.055 * r, 7), SKIN_GREEN))
        model += [Part(tube([p, p + 0.20 * r * np.array([0, s, 0.7]) + 0.12 * r * p / r, p + 0.42 * r * np.array([0, s, 0.5]) + 0.24 * r * p / r], [0.022 * r, 0.014 * r, 0.004 * r], 4), SKIN_DARK) for p in lid[0, 3:-3:2]]
    head = placed(model, (0.0, 0.16 * high, 0.86 * high), 0.0, 0.0, -1.15)
    return merged([*head, Part(tube(curve([(0, 0, 0), (0.02 * high, -0.03 * high, 0.35 * high), (0, -0.02 * high, 0.72 * high), (0, 0.05 * high, 0.875 * high), (0, 0.13 * high, 0.87 * high)], 26), np.linspace(0.017, 0.012, 26) * high, 9), SKIN_GREEN)])


def cactus(high: float, radius: float, seed: int = 0, flower: Paint | None = None) -> Model:
    """With ribs, woolly spots, thorns in tufts, and a flower on top."""
    rng, ribs = np.random.default_rng([seed, 79]), 13
    t, a = np.meshgrid(np.linspace(0, 1, 34), np.arange(13 * 10) * math.tau / 130, indexing="ij")
    line = np.interp(t, (0, 0.08, 0.3, 0.7, 0.9, 0.97, 1.0), (0.72, 0.90, 1.0, 0.95, 0.66, 0.34, 0.05))
    r = radius * line * (0.80 + 0.20 * np.abs(np.cos(ribs / 2 * a)) ** 0.8)
    model: Model = [Part(net(np.stack([r * np.cos(a), r * np.sin(a), high * t], axis=2), True), SKIN_DARK)]
    needles, wool = [], []
    for k in range(ribs):
        b = k * math.tau / ribs
        for s in np.linspace(0.10, 0.96, 12):
            far = radius * float(np.interp(s, (0, 0.08, 0.3, 0.7, 0.9, 0.97, 1.0), (0.72, 0.90, 1.0, 0.95, 0.66, 0.34, 0.05)))
            p, out = np.array([far * math.cos(b), far * math.sin(b), high * s]), np.array([math.cos(b), math.sin(b), 1.4 * (s - 0.45)])
            wool.append(moved(cylinder(0.030 * radius, 0.022 * radius, sides=6, top_radius=0.016 * radius), p, b, 1.2))
            for _ in range(6):
                way = out / np.linalg.norm(out) + rng.normal(0, 0.55, 3)
                needles.append(tube([p, p + 0.26 * radius * rng.uniform(0.6, 1.3) * way / np.linalg.norm(way)], [0.0006, 0.0002], 3))
    model += [Part(join(*needles), paint("b7a987", rough=0.6)), Part(join(*wool), paint("c9c1ab", rough=1.0))]
    if flower:
        for ring_, (count, tilt, long) in enumerate(((11, 0.35, 0.62), (9, 0.75, 0.52), (7, 1.10, 0.40))):
            for k in range(count):
                u, v = np.meshgrid(np.linspace(0, 1, 8), np.linspace(-1, 1, 5), indexing="ij")
                wide = 0.17 * radius * np.sin(math.pi * np.clip(0.12 + 0.86 * u, 0, 1)) ** 0.7
                leaf = np.stack([long * radius * u, wide * v, 0.10 * radius * v**2 + 0.16 * radius * u**2], axis=2)
                mesh = moved(net(leaf), (0, 0, high * 0.985), (k + 0.5 * ring_) * math.tau / count, -tilt)
                model += [Part(mesh, flower), Part((mesh[0], mesh[1][:, ::-1]), flower)]
        model.append(Part(join(*(tube([(0, 0, high), (0.10 * radius * math.cos(b), 0.10 * radius * math.sin(b), high + 0.30 * radius)], [0.0008, 0.0012], 4) for b in np.arange(9) * math.tau / 9)), paint("c7a24a", rough=0.7)))
    return merged(model)


def lantern_fruit(size: float, seed: int, skin: Paint, core: Paint) -> Model:
    """The papery lantern of a winter cherry, with its berry inside. It hangs from the origin."""
    t, a = np.meshgrid(np.linspace(0, 1, 16), np.arange(60) * math.tau / 60, indexing="ij")
    r = size * 0.5 * np.interp(t, (0, 0.06, 0.25, 0.5, 0.8, 0.95, 1.0), (0.10, 0.50, 0.92, 1.0, 0.55, 0.14, 0.01)) * (0.86 + 0.14 * np.abs(np.cos(2.5 * a)))
    p = np.stack([r * np.cos(a), r * np.sin(a), -0.25 * size - 1.2 * size * t], axis=2)
    ridges = [tube(np.column_stack([1.01 * p[:, k, 0], 1.01 * p[:, k, 1], p[:, k, 2]]), 0.010 * size, 4) for k in range(0, 60, 12)]
    return [Part(net(p[::-1], True), skin), Part(join(*ridges), core), Part(tube([(0, 0, 0), (0.03 * size, 0, -0.12 * size), (0, 0, -0.27 * size)], 0.022 * size, 5), SKIN_GREEN)]
