"""What stands in the rooms of the school of magic, hangs on their walls and under their ceilings.

As in haul.furniture every piece has its back at y = 0 and reaches into the room along y; those that
belong into the middle of something are seen from there. Sizes are metres. `Maker` puts what is higher
than CUT to where the cameras that look at the house from outside do not see it.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np

from haul import fine
from haul.cabinets import CLOTHS, SPINES, _handwriting, _lines, books, drawer, front, keyhole, lighter, mitred, moulded, plinth, stretched, volume
from haul.fire import candle_flame, fire, puffs
from haul.forms import beam, curve
from haul.furniture import EDGE, IRON, LEAF, LEAF_DARK, LINEN, OAK, OAK_DARK, WALNUT, WALNUT_DARK, Glow, Piece, Spot, _slab, _solid, _solid_legs, replace_shade
from haul.house import CUT, LAMP, LAVA_DEEP, PIT_DEEP, WALL_HIGH
from haul.joinery import RAISED, cased, curtain, cushion, edging, framed, moulding, tiled
from haul.paint import Paint, paint
from haul.parlour import burning_log, sawn, turned_leg
from haul.places import academy_art as art
from haul.places import glasshouse as g
from haul.places import trophies
from haul.shapes import Box, Mesh, Model, Part, Skin, _skin, block, bounds, bumpy, cylinder, ellipsoid, join, moved, parted, placed, prism, ring, rounded_block, scaled, split, tube, turned, upright
from haul.small_goods import strands
from haul.stuff import real, scan, wide_of
from haul.things import CREAM, DARK, PAPER, ball, smooth

UP = math.pi / 2
WALL_FACE = -0.021  # where the wall is, seen from a piece that stands against it


def velvet(code: str) -> Paint:
    return real("velour_velvet", code, rough=0.82)


# Dressed stone. Each block is cut from another place of the photograph.
STONE, STONE_LIGHT, STONE_DARK = real("rock_surface", "6f6b63", rough=0.9, wide=1.6, lay="grain"), real("white_plaster_02", "8a867c", rough=0.88, wide=1.2, lay="grain"), real("rock_surface", "4f4c47", rough=0.93, wide=1.6, lay="grain")
MORTAR = real("plastered_wall", "3f3c37", rough=1.0)
SLATE, LEAD = real("slate_floor_02", "33363a", rough=0.6, lay="grain"), real("Metal038", "3b3e42", rough=0.62)
VIOLET, VIOLET_DARK, TEAL, WINE, MIDNIGHT, INK = (velvet(c) for c in ("43305a", "281d3b", "1f4b4c", "511c29", "1f2745", "141829"))
THREAD, THREAD_SILVER = real("crepe_satin", "84693d", rough=0.7, metal=0.1), real("crepe_satin", "8d9094", rough=0.65, metal=0.1)  # embroidery
BONE, STRAW = real("plastered_wall", "cdbf9f", rough=0.7, wide=0.5), real("thatch_roof_angled", "97794a", rough=0.95, lay="grain")
GOLD, BRASS = real("Metal048C", "9c7a3c", rough=0.45), real("Metal007", "8d6c3b", rough=0.42)  # old gilding, and brass that nobody rubs
COPPER, SILVER = real("Metal035", "8a5535", rough=0.42), real("Metal049A", "9f9e98", rough=0.38)
WAX, WICK, SEAL = real("Plastic010", "dccda9", rough=0.45), paint("161210", rough=0.9), real("Plastic010", "6b1b20", rough=0.35)
CORD, SOOT = real("Rope001", "7d6a45", rough=0.9), paint("0e0d0c", rough=0.95, metal=1.0)
WALLING = real("stone_brick_wall_001", "6b675c", rough=0.95, bump=1.3)  # what stairs and big blocks are built of
COURSES = 0.62  # so high above the foot of their photograph walls of squared blocks begin, so that their courses meet in the corners
WATER, FALLING = paint("1d3b39", rough=0.02, coat=1.0), paint("d3e8e6", rough=0.06, clear=0.42)
OLD_OAK = real("dark_wood", "3f3024", rough=0.6, wide=0.9)
GREEN_FIRE, GREEN_CORE = paint("22c45e", glow=1.5, clear=0.80), paint("8dfbb4", glow=4.0)  # the clear outside of a fire, and its bright inside
FIRE, WARM = paint("ff5e12", glow=2.2, clear=0.80), paint("ffbe68", glow=6.0)
LAVA, LAVA_MID, LAVA_HOT = (real("Lava004", c, rough=0.7, glow=g, wide=w) for c, g, w in (("ff4a12", 3.0, 1.3), ("ff6418", 4.0, 1.1), ("ff8a2c", 5.5, 0.8)))
CRUSTS = [real("dark_rock", c, rough=0.95, wide=1.6, lay="grain") for c in ("2b221e", "3a2e28", "1e1917")]
POTION = paint("58b862", rough=0.08, glow=0.35, coat=0.6)
SPIRIT = paint("a4fff2", glow=5.0)  # the spark in a ball of glass
TEAL_GLOW, VIOLET_GLOW = paint("8fe9dd", rough=0.2, glow=2.6), paint("b79bf5", rough=0.2, glow=2.4)  # enchanted light
GLASS = paint("e2eae8", rough=0.02, clear=0.90)
STAINED = [real("Ice001", c, rough=0.36, metal=1.0, glow=4.8, wide=1.6, lay="grain") for c in ("0c1737", "1b112a", "0a2019", "442b0a", "31090d", "2e3538")]  # blue, violet, green, gold, red and clear glass with the moon behind it
OLD_GLASS = [real("Ice001", c, rough=0.36, metal=0.7, glow=g, wide=2.4, lay="grain") for c, g in (("4c564e", 0.80), ("555446", 0.70), ("455155", 0.80), ("50584b", 0.62), ("49535a", 0.92))]
PANES = [paint(c, rough=0.45, clear=k, glow=0.01) for c, k in (("6f7a74", 0.93), ("66706a", 0.84), ("747d80", 0.88), ("5f6b6b", 0.80))]  # dusty, some more than others
ROBES = [real("Fabric022", c, rough=0.95, wide=0.45, bump=1.5) for c in ("30263d", "1c2337", "1e3839", "3f1c22")]  # wool of the four houses
BOOKS = [real("Leather026" if i % 2 else "brown_leather", c, rough=0.55, wide=0.3) for i, c in enumerate(("4a2a54", "26404f", "2c4a3c", "72552a", "5f2430", "2f2b45", "56616a"))]

# The colours of lights
GREEN_LIGHT, VIOLET_LIGHT, MOON_LIGHT = (0.52, 1.0, 0.62), (0.76, 0.60, 1.0), (0.62, 0.77, 1.0)
FIRE_LIGHT, LAVA_LIGHT, TEAL_LIGHT, CANDLE_LIGHT = (1.0, 0.60, 0.28), (1.0, 0.36, 0.09), (0.52, 0.98, 0.90), (1.0, 0.66, 0.34)


# ---------------------------------------------------------------- making pieces


class Maker:
    def __init__(self):
        self._low: dict[Paint, list[Mesh]] = {}
        self._high: dict[Paint, list[Mesh]] = {}

    def add(self, colour: Paint, *meshes: Mesh, high: bool | None = None) -> None:
        for mesh in meshes:
            above = mesh[0][:, 2].min() > CUT - 0.07 if high is None else high
            (self._high if above else self._low).setdefault(colour, []).append(mesh)

    def slab(self, colour: Paint, x0, x1, y0, y1, z0, z1, round_by=0.0) -> None:
        if z0 < CUT - 0.07 and z1 > CUT + 0.15:
            self.slab(colour, x0, x1, y0, y1, z0, CUT, round_by)
            z0 = CUT
        self.add(colour, _slab(x0, x1, y0, y1, z0, z1, round_by))

    def post(self, colour: Paint, radius, z0, z1, at=(0.0, 0.0), sides=14, top=None) -> None:
        top = radius if top is None else top
        if z0 < CUT - 0.07 and z1 > CUT + 0.15:
            middle = radius + (top - radius) * (CUT - z0) / (z1 - z0)
            self.post(colour, radius, z0, CUT, at, sides, middle)
            radius, z0 = middle, CUT
        self.add(colour, cylinder(radius, (z1 - z0) / 2, (*at, (z0 + z1) / 2), sides, top))

    def put(self, model: Model, at=(0.0, 0.0, 0.0), yaw=0.0, lean=0.0, roll=0.0, high: bool | None = None) -> None:
        """A whole model, such as a scan. What reaches past CUT is divided there."""
        for mesh, colour in placed(model, at, yaw, lean, roll):
            halves = split(mesh, CUT) if high is None else (None, mesh) if high else (mesh, None)
            for half, above in zip(halves, (False, True)):
                if half is not None:
                    self.add(colour, half, high=above)

    def candle(self, x, y, z, high, radius=0.011, lit=True, above: bool | None = None, flame: Paint | None = None) -> None:
        """It stands on z, and its wax has run down on some sides. The flame is a photograph, or of a paint if it is a
        magic one. `above` is the `high` of `add`."""
        rng, at = np.random.default_rng([abs(round(1e4 * x)), abs(round(1e4 * y)), round(1e3 * high)]), (x, y, z)
        body, wick = candle((0, 0, 0), high, radius)[0], tube([(0, 0, high - 0.004), (0.001, 0, high + 0.007)], 0.0009, 5)
        self.add(WAX, moved(body, at, rng.uniform(0, math.tau)), high=above)
        self.add(WICK, moved(wick, at), high=above)
        if lit and flame:
            self.add(flame, moved(scaled(candle((0, 0, 0), 0, 0.01)[1], 1.35), (x, y, z + high)), high=above)
        elif lit:
            self.put(candle_flame(), (x, y, z + high + 0.002), rng.uniform(0, math.tau), high=z > CUT if above is None else above)

    def piece(self, name: str, solids=(), width=0.0, depth=0.0, spots=(), glows=()) -> Piece:
        low, high = ([Part(join(*some), colour) for colour, meshes in side.items() for some in _alike(meshes)] for side in (self._low, self._high))
        return Piece(name, low, list(solids), width, depth, tuple(spots), tuple(glows), high)


def _alike(meshes: list[Mesh]) -> list[list[Mesh]]:
    """Those that know their places in a photograph, apart from those that do not."""
    return [some for some in ([m for m in meshes if isinstance(m, Skin)], [m for m in meshes if not isinstance(m, Skin)]) if some]


def lathe(points, sides=18, steps=2, at=(0, 0, 0)) -> Mesh:
    line = smooth(points, steps) if steps else np.asarray(points, dtype=float)
    return moved(turned([(0, line[0][1]), *map(tuple, line), (0, line[-1][1])], sides), at)


def folded(points, folds: int, deep: float, sides=40, steps=2, at=(0, 0, 0)) -> Mesh:
    """The same with folds, as cloth has them. They are deepest at its first point."""
    v, f = lathe(points, sides, steps)
    high = np.asarray(points, dtype=float)[:, 1]
    fade = np.clip((high[-1] - v[:, 2]) / (high[-1] - high[0]), 0, 1)
    a = np.arctan2(v[:, 1], v[:, 0])
    by = 1 + deep * fade * np.cos(folds * a) + 0.4 * deep * fade * np.cos((folds // 2 + 1) * a + 1.0)
    return moved((v * np.column_stack([by, by, np.ones(len(v))]), f), at)


def outward(mesh: Mesh) -> Mesh:
    """With all faces of something closed to the outside."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return (v, f) if np.einsum("ij,ij->", a, np.cross(b, c)) > 0 else (v, f[:, ::-1])


def ribbed(points, outs, line, stones: int = 1, seed: int = 0, gap: float = 0.0014) -> list[Mesh]:
    """A moulding along points in space, of so many stones with fine joints. `line` goes around its cross section: how
    far to the outer side of an arch, and how far out of what it lies on. `outs` says for every point where that is."""
    p, line, rng = np.asarray(points, dtype=float), np.asarray(line, dtype=float), np.random.default_rng([seed, 17])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    way = np.gradient(p, far, axis=0)
    side = np.cross(np.broadcast_to(np.asarray(outs, dtype=float), p.shape), way)
    out = np.cross(way, side)
    side, out = (each / np.linalg.norm(each, axis=1, keepdims=True) for each in (side, out))
    cuts, found = np.linspace(0, far[-1], stones + 1), []
    cuts[1:-1] += rng.uniform(-0.1, 0.1, stones - 1) * far[-1] / stones
    for a, b in zip(cuts, cuts[1:]):
        s = np.linspace(a + gap, b - gap, max(2, round((b - a) / 0.05) + 1, round(len(p) * (b - a) / far[-1])))
        at, u, w = (np.column_stack([np.interp(s, far, each[:, k]) for k in range(3)]) for each in (p, side, out))
        rings = at[:, None] + line[None, :, :1] * u[:, None] + (line[None, :, 1:] + rng.uniform(-0.0012, 0.0012)) * w[:, None]
        found.append(outward(_skin(rings.reshape(-1, 3), len(s), len(line))))
    return found


def band(inside, outside, y0: float, y1: float) -> Mesh:
    """What lies between two lines of points in the x-z plane, from y0 to y1."""
    rows = [row for (a, b), (c, d) in zip(inside, outside) for row in ((a, y0, b), (a, y1, b), (c, y1, d), (c, y0, d))]
    return outward(_skin(np.array(rows, dtype=float), len(inside), 4))


def circle(radius: float, steps=24, start=0.0, end=2 * math.pi, at=(0.0, 0.0)) -> np.ndarray:
    a = np.linspace(start, end, steps + 1)
    return np.column_stack([radius * np.cos(a) + at[0], radius * np.sin(a) + at[1]])


def disc(radius: float, y0: float, y1: float, at=(0.0, 0.0), sides=24) -> Mesh:
    """Upright, looking along y. `at` is its middle in the x-z plane."""
    return moved(cylinder(radius, (y1 - y0) / 2, sides=sides), (at[0], (y0 + y1) / 2, at[1]), 0, 0, UP)


def pointed(half: float, rise: float, steps=6) -> np.ndarray:
    """The line of a pointed arch over z = 0, from its right foot over its tip to the left one."""
    r = (half**2 + rise**2) / (2 * half)
    a = np.linspace(0, math.asin(min(rise / r, 1.0)), steps)
    right = np.column_stack([r * np.cos(a) - (r - half), r * np.sin(a)])
    return np.vstack([right, right[::-1][1:] * (-1, 1)])


def wider(half: float, rise: float, by: float) -> tuple[float, float]:
    """The same arch, farther out by so much everywhere."""
    r = (half**2 + rise**2) / (2 * half)
    return half + by, math.sqrt((r + by) ** 2 - (r - half) ** 2)


def arch(half, foot, spring, rise, steps=6) -> np.ndarray:
    return np.vstack([(half, foot), pointed(half, rise, steps) + (0, spring), (-half, foot)])


def arch_frame(half, foot, spring, rise, thick, y0, y1, steps=6) -> Mesh:
    far, high = wider(half, rise, thick)
    return band(arch(half, foot, spring, rise, steps), arch(far, foot, spring, high, steps), y0, y1)


def flat(points, y: float, thick=0.003) -> Mesh:
    """A figure in the x-z plane that has all of its outline in sight of its middle."""
    p = np.asarray(points, dtype=float)
    x, z = p[:, 0], p[:, 1]
    if np.sum(x * np.roll(z, -1) - z * np.roll(x, -1)) < 0:
        p = p[::-1]
    return moved(upright(p, thick), (0, y, 0))


def star(points: int, far: float, near: float, at=(0.0, 0.0), start=UP) -> np.ndarray:
    a = start + np.arange(2 * points) * math.pi / points
    r = np.where(np.arange(2 * points) % 2, near, far)
    return np.column_stack([r * np.cos(a) + at[0], r * np.sin(a) + at[1]])


def crescent(size: float, y0: float, y1: float, at=(0.0, 0.0), steps=26) -> Mesh:
    out = circle(size, steps, math.radians(45.1), math.radians(314.9), at)
    inside = circle(0.78 * size, steps, math.radians(65.3), math.radians(294.7), (at[0] + 0.38 * size, at[1]))
    return band(inside, out, y0, y1)


def sign(name: str, size: float, y: float, at=(0.0, 0.0), thick=0.003) -> list[Mesh]:
    """The figures on banners and shields."""
    x, z = at
    if name == "moon":
        return [crescent(size, y - thick, y + thick, at), flat(star(5, 0.36 * size, 0.15 * size, (x + 0.45 * size, z)), y, thick)]
    if name == "star":
        return [flat(star(8, size, 0.42 * size, at), y, thick)]
    if name == "flame":
        tongues = (((0, -0.98), (0.13, -0.50), (-0.07, 0.00), (0.13, 0.50), (-0.03, 1.10)), (0.05, 0.27, 0.25, 0.14, 0.004)), (((-0.10, -0.96), (-0.45, -0.60), (-0.47, -0.12), (-0.30, 0.22), (-0.47, 0.66)), (0.04, 0.16, 0.16, 0.10, 0.004)), (((0.10, -0.96), (0.48, -0.62), (0.56, -0.18), (0.40, 0.12), (0.55, 0.50)), (0.04, 0.15, 0.14, 0.09, 0.004)), (((-0.14, -0.99), (-0.64, -0.86), (-0.83, -0.52), (-0.74, -0.14)), (0.03, 0.08, 0.075, 0.004))
        found = []
        for line, half in tongues:  # each winds, and gets thinner up to its end
            p = curve([(a, b, 0.0) for a, b in line], 15)[:, :2]
            way = np.gradient(p, axis=0)
            side = np.column_stack([-way[:, 1], way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True) * np.interp(np.linspace(0, 1, 15), np.linspace(0, 1, len(half)), half)[:, None]
            found.append(band((p - side) * size + at, (p + side) * size + at, y - thick, y + thick))
        return found
    if name == "eye":
        a = np.linspace(-1, 1, 9)
        lid = np.vstack([np.column_stack([a, 0.52 * (1 - a**2)]), np.column_stack([a[::-1], -0.52 * (1 - a[::-1] ** 2)])[1:-1]])
        out = np.vstack([lid, lid[:1]])
        rays = [flat(np.array([(-0.05, 0.68), (0.05, 0.68), (0, 1.05)]) @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]) * size + at, y, thick) for t in (-0.6, 0, 0.6)]
        return [band(0.80 * size * out + at, size * out + at, y - thick, y + thick), disc(0.27 * size, y - thick, y + thick, at, 16), *rays]
    if name == "leaf":
        side = np.array([(0, -0.95), (0.30, -0.62), (0.52, -0.10), (0.40, 0.42), (0, 1.0)])
        whole = np.vstack([side, side[::-1][1:-1] * (-1, 1)])
        return [flat(whole * size + at, y, thick), band(np.array([(-0.03, -1.3), (-0.03, -0.9)]) * size + at, np.array([(0.05, -1.3), (0.05, -0.9)]) * size + at, y - thick, y + thick)]
    raise ValueError(name)


def cloth(xs, top, bottom, wave, thick=0.004, rows=7) -> Mesh:
    """It hangs between two lines, `top` and `bottom`, which are numbers or functions of x. `wave` says
    how far it stands out at x, and at a share of the way down."""
    xs, found = np.asarray(xs, dtype=float), []
    high, low = (np.broadcast_to(line(xs) if callable(line) else line, len(xs)) for line in (top, bottom))
    for t in np.linspace(0, 1, rows):
        y, z = np.broadcast_to(wave(xs, t), len(xs)), high + (low - high) * t
        found += [np.column_stack([xs, y + thick, z]), np.column_stack([xs, y, z])[::-1]]
    return outward(_skin(np.vstack(found), rows, 2 * len(xs)))


def candle(at, high=0.12, radius=0.014) -> tuple[Mesh, Mesh]:
    """Its wax, which has run down here and there, and its flame."""
    x, y, z = at
    body = fine.lathe([(0.0, 0.0), (1.03 * radius, 0.0), (radius, 0.2 * high), (0.97 * radius, high - 0.004), (0.86 * radius, high), (0.5 * radius, high - 0.003), (0.0, high - 0.004)], 20)
    runs = []
    for a, long in ((0.4, 0.42 * high), (2.1, 0.20 * high), (3.3, 0.31 * high), (5.2, 0.14 * high)):
        line = [(0.93 * radius, 0, high - 0.001), (1.00 * radius, 0, high - 0.35 * long), (1.02 * radius, 0, high - 0.85 * long), (1.02 * radius, 0, high - long)]
        runs.append(moved(tube(line, [0.10 * radius, 0.13 * radius, 0.17 * radius, 0.06 * radius], 7), yaw=a))
    flame = fine.lathe([(0.0, 0.0), (0.0030, 0.002), (0.0052, 0.008), (0.0056, 0.013), (0.0045, 0.021), (0.0026, 0.030), (0.0010, 0.037), (0.0, 0.041)], 14)
    return moved(join(body, *(runs if high > 0.01 else ())), at), moved(flame, (x, y, z + high + 0.003))


def chain(a, b, link: float = 0.034, wire: float = 0.0028) -> list[Mesh]:
    """Links from one place to another."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    long = np.linalg.norm(b - a)
    count, (x, y, z) = max(1, round(long / (0.72 * link))), (b - a) / long
    yaw, lean = math.atan2(y, x), math.asin(np.clip(z, -1, 1))
    one = scaled(ring(link / 2, wire, sides=12, around=5), (1.0, 0.68, 1.0))
    return [moved(moved(moved(one, roll=UP * (k % 2)), roll=0.0, lean=-lean), a + (b - a) * (k + 0.5) / count, yaw) for k in range(count)]


def gown(rows, folds: int = 11, seed: int = 0, deep: float = 0.16, sides: int = 132, steps: int = 44) -> Mesh:
    """Cloth that hangs around somebody, or stone carved like it. Each row from the foot up is a height, the middle x and
    y, half the width and depth, and how much of the folds there is."""
    rng, rows = np.random.default_rng([seed, 21]), np.asarray(rows, dtype=float)
    z, a = np.linspace(rows[0, 0], rows[-1, 0], steps), np.arange(sides) * math.tau / sides
    x, y, w, d, much = (np.convolve(np.pad(np.interp(z, rows[:, 0], rows[:, k]), 2, mode="edge"), np.ones(5) / 5, "valid") for k in range(1, 6))
    start, found = rng.uniform(0, math.tau, 4), []
    bent = a + 0.22 * np.sin(2 * a + start[0]) + 0.12 * np.sin(3 * a + start[1])  # no two folds are as wide
    for k, t in enumerate(np.linspace(0, 1, steps)):
        wave = np.cos(folds * bent + 0.8 * math.sin(6.9 * t + start[2]))
        by = 1 + deep * much[k] * (np.sign(wave) * np.abs(wave) ** 0.7 + 0.45 * np.cos((folds + 4) * bent + start[3] + 2.0 * t) - 0.4)
        found.append(np.column_stack([x[k] + w[k] * by * np.cos(a), y[k] + d[k] * by * np.sin(a), np.full(sides, z[k])]))
    return _skin(np.concatenate(found), steps, sides)


def rippled(radius: float, z: float, seed: int = 0, high: float = 0.0011) -> Mesh:
    """Water that is not quite still, in something round."""
    r, a = np.linspace(radius, 0.002, 34)[:, None], np.arange(84)[None] * math.tau / 84
    x, y = r * np.cos(a), r * np.sin(a)
    wave = np.sin(95 * r + 1.4 * np.sin(3 * a + seed)) * np.exp(-(((r / radius - 0.78) / 0.35) ** 2)) + 0.8 * np.sin(41 * x + 23 * y + seed) * np.sin(37 * y - 9 * x)
    return fine.net(np.stack([x, y, z + high * wave * (r < 0.985 * radius)], axis=2), True)


def orb(m: Maker, at, radius: float, high: bool | None = None) -> None:
    """A ball of glass in which mist turns around a spark."""
    (v, f), at = fine.globe(16), np.asarray(at, dtype=float)
    m.add(GLASS, (v * radius + at, f), high=high)
    m.add(SPIRIT, (v * 0.055 * radius + at, f), high=high)
    for far, size, count, glow, colour in ((0.46, 0.72, 22, 0.10, "2f6f6a"), (0.18, 0.46, 10, 0.55, "79c4b8")):
        m.put(puffs("smoke", count, far * radius, size * radius, 3, glow, colour, 0.9), at, high=high)


def round_solids(radius: float, z0: float, z1: float, at=(0.0, 0.0), turns=3) -> list[Box]:
    """Blocks that together are about as round as a disc."""
    a = math.pi / (2 * turns)
    return [Box((radius * math.cos(a / 2), radius * math.sin(a / 2) * 1.6, (z1 - z0) / 2), (*at, (z0 + z1) / 2), k * a) for k in range(2 * turns)]


# ---------------------------------------------------------------- walls


PORTAL = 0.735, 1.52, 0.92, 0.12  # half of its width, where its arch begins, how high that is, how thick
# The sound stones in the photograph of a wall, by the height of the course that they fit: from where to where each goes, with half
# of the joints around it, to the right and up, in centimetres. The others in it are burnt or white, and caught the eye at every repeat.
SOUND = {"stone_brick_wall_001": (
    (0.22, ((52, 87, 145, 163), (191, 229, 113, 140), (189, 268, 140, 162), (17, 39, 147, 164), (116, 171, 164, 186), (171, 232, 164, 187), (78, 122, 233, 249), (-8, 65, 28, 51), (-9, 42, 0, 22), (42, 65, 0, 22), (208, 262, 54, 80))),
    (0.31, ((38, 114, 82, 112), (166, 229, 81, 112), (52, 87, 115, 145), (-17, 37, 165, 198), (52, 116, 164, 199), (94, 139, 200, 232), (199, 245, 198, 232), (98, 186, 33, 65), (139, 186, 0, 32), (65, 139, 0, 32), (12, 65, 50, 79))),
    (0.53, ((114, 164, 66, 112), (229, 288, 81, 139), (87, 190, 113, 162), (140, 199, 187, 231), (186, 240, 0, 51), (66, 97, 33, 81))),
)}


def _stones_laid(photo: str, start: float, end: float, foot: float, rng) -> list[tuple]:
    """A wall of such stones as a mason builds it: some joints go through, and between them stand high stones and pairs of courses.
    For each stone, from where to where it goes along the wall and up, and the same in its photograph."""
    (low, small), (_, big), (tall, high) = SOUND[photo]
    found = []

    def row(some, a, b, z, up):
        """Those that fill it best as they are."""
        tries = []
        for _ in range(60):
            line = []
            while (long := sum(s[1] - s[0] for s in line) / 100) < b - a - 0.12:
                one = some[rng.integers(len(some))]
                line += [one] if one not in line[-2:] else []
            tries.append((abs(math.log(long / (b - a))), line))
        line = min(tries, key=lambda each: each[0])[1]
        ends = a + (b - a) * np.cumsum([0, *(s[1] - s[0] for s in line)]) / sum(s[1] - s[0] for s in line)
        found.extend(((p, q, z, z + up), np.array(s) / 100) for p, q, s in zip(ends, ends[1:], line))

    for z in np.arange(foot, WALL_HIGH, tall):
        whole = [high[k] for k in rng.permutation(len(high))[: max(round((end - start) / 2.6 + rng.uniform(-0.7, 0.7)), 0)]]
        share, at = rng.uniform(0.7, 1.3, len(whole) + 1), start
        for part, one in zip((end - start - sum(s[1] - s[0] for s in whole) / 100) * share / share.sum(), [*whole, None]):
            (some, up), (others, more) = ((small, low), (big, tall - low))[:: rng.choice((1, -1))]
            row(some, at, at + part, z, up)
            row(others, at, at + part, z + up, more)
            at += part
            if one:
                found.append(((at, at + (one[1] - one[0]) / 100, z, z + tall), np.array(one) / 100))
                at += (one[1] - one[0]) / 100
    return found


def _hewn(shade: Paint, place, cut, low: float, top: float, front: float, out: float, seed: int, start, end) -> Skin | None:
    """One of these stones between two heights, or None if nothing of it is there. It stands about `out` in front of its joints.
    `start` and `end` say for every height where the wall does, as an arch may cut into it."""
    (x0, x1, z0, z1), (u0, u1, v0, v1) = place, cut
    if top - low < 0.002:
        return None
    x, z = (np.r_[a, a + 0.013, a + 0.026, np.linspace(a + 0.07, b - 0.07, max(2, round((b - a) / 0.13))), b - 0.026, b - 0.013, b] for a, b in ((x0, x1), (z0, z1)))
    if start(low) > x0 or end(low) < x1:
        z = np.r_[z, np.linspace(low, top, round((top - low) / 0.03) + 1)]
    z = np.unique(np.clip(z, low, top))
    a, b = (np.array([side(each) for each in z])[:, None] for side in (start, end))
    x = np.clip(np.broadcast_to(x, (len(z), len(x))), np.minimum(a, x1), np.maximum(b, x0))
    if np.ptp(x, axis=1).max() < 0.002:
        return None
    z = np.broadcast_to(z[:, None], x.shape)
    inside = np.clip((np.minimum.reduce([x - x0, x1 - x, z - z0, z1 - z]) - 0.012) / 0.014, 0, 1) ** 0.6
    y = front + inside * (out + 0.0034 * fine.humps(np.stack([x + 9 * seed, z, 0 * x], axis=2).reshape(-1, 3), 0.22, 5).reshape(x.shape))
    v, f = fine.net(np.stack([x, y, z], axis=2)[:, ::-1])
    f = f[np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) > 1e-7]
    n = fine.outward(v, f)
    n[np.linalg.norm(n, axis=1) < 0.5] = 0, 1, 0  # where the arch has cut everything away
    uv = np.column_stack([u0 + (x1 - v[:, 0]) / (x1 - x0) * (u1 - u0), v0 + (v[:, 2] - z0) / (z1 - z0) * (v1 - v0)])
    return Skin(v, f, uv / wide_of(shade), n)


@cache
def stones(door: bool, seed: int, *shades: Paint, whole: bool = False) -> Piece:
    """The masonry of a wall above its panels, or of the `whole` wall, around the arch over a doorway if there is one.
    It is a photograph on a face as uneven as that of an old wall, or stone by stone out of one, over a course of bigger stones."""
    m, rng = Maker(), np.random.default_rng([seed, 5])
    half, spring, rise, thick = PORTAL
    far, high = wider(half, rise, thick - 0.02)
    r = (far**2 + high**2) / (2 * far)
    shade, front = shades[0], 0.002 if whole else -0.012
    shift = rng.uniform(0, 2), COURSES if "blocks" in shade.stuff else rng.uniform(0, 2)  # rubble has no courses, and no stone of it should come back at the same height

    def edge(z):
        return 0.0 if not door or z >= spring + high else far if z <= spring else math.sqrt(r**2 - (z - spring) ** 2) - (r - far)

    halves = ((0.0, CUT), (CUT, WALL_HIGH)) if whole else ((CUT, WALL_HIGH),)
    for start, end in ((lambda z: -2.94, lambda z: -edge(z)), (edge, lambda z: 2.94)) if door else ((lambda z: -2.94, lambda z: 2.94),):
        if shade.stuff in SOUND:
            for place, cut in _stones_laid(shade.stuff, start(WALL_HIGH), end(WALL_HIGH), 0.16, rng):
                out = rng.uniform(0.0025, 0.0085)
                for low, top in halves:
                    stone = _hewn(shade, place, cut, max(low, place[2]), min(top, place[3]), front, out, seed, start, end)
                    if stone:
                        m.add(shade, stone, high=low >= CUT)
            continue
        for low, top in halves:
            rows = np.linspace(low, top, round((top - low) / 0.05) + 1)
            x = np.stack([np.linspace(start(z), end(z), 32 if door else 60) for z in rows])
            z = np.broadcast_to(rows[:, None], x.shape)
            y = front + 0.0038 * fine.humps(np.stack([x + 9 * seed, z, 0 * x], axis=2).reshape(-1, 3), 0.6, 5).reshape(x.shape)
            v, f = fine.net(np.stack([x, y, z], axis=2)[:, ::-1])
            m.add(shade, Skin(v, f, (v[:, [0, 2]] * (-1, 1) + shift) / wide_of(shade), fine.outward(v, f)), high=low >= CUT)
    if whole:
        for a, b in ((-2.94, -far), (far, 2.94)) if door else ((-2.94, 2.94),):
            ends = np.concatenate([[a], a + np.cumsum(rng.uniform(0.42, 0.78, 12))])
            for x0, x1 in zip(ends, ends[1:]):
                if x0 < b - 0.10:
                    out = rng.uniform(0.004, 0.009)
                    m.add(shades[1], moulding([(-0.02, 0.0), (out, 0.0), (out, 0.150), (out - 0.014, 0.178), (-0.02, 0.178)], x0 + 0.002, min(x1, b) - 0.002))
    return m.piece("stones")


@cache
def portal(stone: Paint = STONE_LIGHT, dark: Paint = STONE_DARK, figure: str = "star") -> Piece:
    """A doorway in a pointed arch: two rows of moulded wedges on slim columns with leaves around their heads, and a
    carved field over the lintel."""
    m = Maker()
    half, spring, rise, thick = PORTAL
    for s in (1, -1):
        x = s * 0.795
        for k, (z0, z1) in enumerate(((0, 0.33), (0.33, 0.61), (0.61, 1.0), (1.0, 1.29), (1.29, spring))):  # the jamb
            wide = 0.003 * (k % 2)
            m.add(stone if k % 3 else dark, _slab(x - 0.060, x + 0.060, -0.02, 0.018 + wide, z0 + 0.001, z1 - 0.001))
        m.slab(stone, x - 0.064, x + 0.064, -0.02, 0.095, 0, 0.055)
        at = (x, 0.035, 0)
        m.add(stone, moved(fine.lathe([(0.0, 0.05), (0.057, 0.052), (0.061, 0.062), (0.059, 0.074), (0.050, 0.080), (0.048, 0.088), (0.054, 0.095), (0.053, 0.104), (0.0455, 0.112), (0.045, 0.45), (0.0435, 0.452), (0.045, 0.454), (0.045, CUT)], 32), at))
        m.add(stone, moved(fine.lathe([(0.045, CUT), (0.0435, CUT + 0.002), (0.045, CUT + 0.004), (0.0445, 1.392), (0.051, 1.396), (0.053, 1.403), (0.051, 1.410), (0.044, 1.414), (0.045, 1.440), (0.052, 1.470), (0.066, 1.495), (0.0, 1.497)], 32), at))
        for k, a in enumerate(np.arange(8) * math.pi / 4 + 0.39):  # leaves that curl over
            line = [(0.046, 1.418), (0.056, 1.446), (0.068, 1.470), (0.076, 1.480), (0.074, 1.470)]
            m.add(stone, moved(tube([(r, 0, z - 0.012 * (k % 2)) for r, z in line], [0.012, 0.014, 0.012, 0.009, 0.004], 8), at, a))
        m.add(stone, _slab(x - 0.068, x + 0.068, -0.02, 0.098, 1.492, 1.508), _slab(x - 0.075, x + 0.075, -0.02, 0.105, 1.510, spring + 0.012))
    line = np.insert(pointed(half, rise, 24) + (0, spring), 1, 0.0, axis=1)
    m.add(stone, *ribbed(line, (0, 1, 0), [(0.0, -0.02), (0.0, 0.026), (0.010, 0.036), (0.016, 0.036), (0.020, 0.050), (0.030, 0.058), (0.042, 0.058), (0.052, 0.050), (0.056, 0.036), (0.062, 0.034), (0.062, -0.02)], 14, 1))
    m.add(dark, *ribbed(line, (0, 1, 0), [(0.062, -0.02), (0.062, 0.050), (0.070, 0.070), (0.084, 0.078), (0.100, 0.074), (0.112, 0.058), (0.120, 0.038), (0.120, -0.02)], 11, 2))
    field = (pointed(half, rise, 24) + (0, spring))
    for colour, z0, z1, y in ((stone, 2.155, 2.212, 0.028), (dark, 2.212, 9.0, 0.010)):
        some = field[(field[:, 1] > z0) & (field[:, 1] < z1)]
        ends = [np.interp(z0, field[:24, 1], field[:24, 0])] + ([np.interp(z1, field[:24, 1], field[:24, 0])] if z1 < 3 else [])
        right = some[some[:, 0] > 1e-6]
        half_line = np.vstack([(ends[0], z0), right, *([(ends[1], z1)] if z1 < 3 else [(0.0, spring + rise)])])
        whole = np.vstack([half_line, half_line[::-1] * (-1, 1)])
        whole = whole[np.r_[True, np.linalg.norm(np.diff(whole, axis=0), axis=1) > 1e-6]]
        m.add(colour, flat(whole, y - 0.012, 0.012))
    round_ = np.insert(circle(0.098, 40, at=(0.0, 2.305)), 1, 0.022, axis=1)
    m.add(stone, *ribbed(round_, (0, 1, 0), [(-0.010, -0.004), (-0.010, 0.006), (-0.004, 0.012), (0.004, 0.012), (0.010, 0.006), (0.010, -0.004)], 1, gap=0.0))
    m.add(GOLD, *sign(figure, 0.062, 0.027, (0.0, 2.305), 0.005))
    return m.piece("portal", [_solid(s * 0.795 - 0.06, s * 0.795 + 0.06, 0, 0.095, 0, 1.55) for s in (1, -1)], 1.7, 0.10)


def _clipped(cell, outline) -> np.ndarray | None:
    """What of a convex figure lies inside of another one, which goes around to the left."""
    p = np.asarray(cell, dtype=float)
    for a, b in zip(outline, np.roll(outline, -1, axis=0)):
        d = (b[0] - a[0]) * (p[:, 1] - a[1]) - (b[1] - a[1]) * (p[:, 0] - a[0])
        if (d >= -1e-9).all():
            continue
        if (d <= 1e-9).all():
            return None
        out = []
        for k in range(len(p)):
            j = (k + 1) % len(p)
            if d[k] >= 0:
                out.append(p[k])
            if d[k] * d[j] < 0:
                out.append(p[k] + (p[j] - p[k]) * d[k] / (d[k] - d[j]))
        p = np.array(out)
    keep = np.linalg.norm(p - np.roll(p, 1, axis=0), axis=1) > 1e-4
    return p[keep] if keep.sum() > 2 else None


def _glazed(m: Maker, panes, y: float, rng, lead: float = 0.0032, uneven: float = 0.014) -> None:
    """Pieces of glass, each a little askew, and the lead that holds them. `panes` are outlines and paints."""
    seen, lines = set(), []
    for outline, colour in panes:
        p = np.asarray(outline, dtype=float)
        middle, (a, b) = p.mean(axis=0), rng.normal(0, uneven, 2)
        pane, f = flat(p - middle, 0.0, 0.0012)
        pane = pane + np.column_stack([0 * pane[:, 0], a * pane[:, 0] + b * pane[:, 2], 0 * pane[:, 0]])
        m.add(colour, moved((pane, f), (middle[0], y, middle[1])))
        for u, w in zip(p, np.roll(p, -1, axis=0)):
            key = tuple(sorted((tuple((u * 400).round().astype(int)), tuple((w * 400).round().astype(int)))))
            if key not in seen and np.linalg.norm(w - u) > 0.004:
                seen.add(key)
                lines.append(tube([(u[0], y, u[1]), (w[0], y, w[1])], lead, 6))
    m.add(LEAD, *lines)


@cache
def lancet(seed: int = 0, stained: bool = False, light=MOON_LIGHT, strength: float = 5200.0, half: float = 0.30, foot: float = 1.10) -> Piece:
    """A tall window with a pointed arch. Behind its old glass is the night, or it is stained, with a figure in its middle."""
    m, rng = Maker(), np.random.default_rng([seed, 9])
    spring, rise = 1.86, 0.52

    def around(by, steps=18):
        w, h = wider(half, rise, by)
        up = np.linspace(foot - by, spring, 9)[:-1]
        return np.vstack([np.column_stack([0 * up + w, up]), pointed(w, h, steps) + (0, spring), np.column_stack([0 * up - w, up[::-1]])])

    def diamonds(inside, wide, high):
        cells = [_clipped([(x - wide / 2, z), (x, z - high / 2), (x + wide / 2, z), (x, z + high / 2)], inside) for j, z in enumerate(np.arange(foot - 0.02, spring + rise + 0.1, high / 2)) for x in np.arange(-4, 5) * wide + (j % 2) * wide / 2]
        return [cell for cell in cells if cell is not None]

    if stained:
        inside, edge = around(-0.050), around(-0.006)
        cells = diamonds(inside, 0.110, 0.150)
        panes = [(cell, OLD_GLASS[rng.integers(len(OLD_GLASS))]) for cell in cells]
        first, second = ((0, 4), (1, 3), (4, 0), (0, 2), (2, 1))[seed % 5]
        for k, a in enumerate(range(0, len(edge) - 1, 2)):  # a border of small pieces
            b = min(a + 2, len(edge) - 1)
            panes.append((np.vstack([edge[a : b + 1], inside[a : b + 1][::-1]]), STAINED[first if k % 2 else second]))
        ends = np.linspace(-half + 0.050, half - 0.050, 7)
        panes += [([(x0, foot + 0.006), (x1, foot + 0.006), (x1, foot + 0.050), (x0, foot + 0.050)], STAINED[second if k % 2 else first]) for k, (x0, x1) in enumerate(zip(ends, ends[1:]))]
        _glazed(m, panes, 0.0145, rng)
        for z, r, ground, figure in ((1.60, 0.150, first, ("moon", "star", "flame", "eye", "leaf")[seed % 5]), (2.06, 0.072, second, "star"), (1.25, 0.072, second, "star")):
            out, c = circle(r, 32, at=(0.0, z)), (0.0, z)
            wedges = [np.vstack([out[4 * k : 4 * k + 5], 0.70 * (out[4 * k : 4 * k + 5][::-1] - c) + c]) for k in range(8)]
            _glazed(m, [*((w, STAINED[3 if k % 2 else second if z == 1.60 else first]) for k, w in enumerate(wedges)), (0.70 * (out[:-1] - c) + c, STAINED[ground])], 0.0225, rng, uneven=0.004)
            m.add(LEAD, moved(ring(r, 0.0048, sides=40, around=6), (0, 0.0225, z), 0, 0, UP))
            m.add(STAINED[3], *sign(figure, 0.56 * r, 0.0265, (0, z), 0.0014))
    else:
        m.add(real(("winter_valley", "night_hills", "winter_wood", "winter_valley")[seed % 4], lay="fit", glow=(0.30, 0.9, 0.40, 0.30)[seed % 4]), flat(around(0.0), 0.0115, 0.0010))
        _glazed(m, [(cell, PANES[rng.integers(len(PANES))]) for cell in diamonds(around(-0.004), 0.100, 0.145)], 0.0195, rng)
        bar = [(-0.013, 0.010), (-0.013, 0.036), (-0.005, 0.054), (0.005, 0.054), (0.013, 0.036), (0.013, 0.010)]
        m.add(STONE_LIGHT, *ribbed(np.column_stack([np.zeros(9), np.zeros(9), np.linspace(foot, spring, 9)]), (0, 1, 0), bar, 3, seed))
        r = (half**2 + rise**2) / (2 * half)
        a = np.linspace(0, math.asin(math.sqrt(r**2 - (r - half / 2) ** 2) / r), 14)
        for s in (1, -1):
            m.add(STONE_LIGHT, *ribbed(np.column_stack([s * (r * np.cos(a) - r), 0 * a, spring + r * np.sin(a)]), (0, 1, 0), bar, 2, seed + 1))
    line = np.insert(around(0.0), 1, 0.0, axis=1)
    m.add(STONE_LIGHT, *ribbed(line, (0, 1, 0), [(-0.006, -0.02), (-0.006, 0.026), (0.026, 0.068), (0.034, 0.080), (0.066, 0.080), (0.074, 0.072), (0.078, 0.050), (0.078, -0.02)], 13, seed))
    m.add(STONE_DARK, *ribbed(np.insert(around(0.078)[6:-6], 1, 0.0, axis=1), (0, 1, 0), [(0.0, -0.02), (0.0, 0.050), (0.010, 0.060), (0.024, 0.050), (0.030, 0.034), (0.030, -0.02)], 9, seed + 3))
    for a, b in ((-half - 0.12, -0.05), (-0.047, half + 0.12)):
        m.add(STONE_LIGHT, moulding([(-0.02, foot - 0.062), (0.088, foot - 0.062), (0.092, foot - 0.052), (0.112, foot - 0.042), (0.114, foot - 0.022), (0.030, foot + 0.004), (-0.02, foot + 0.004)], a, b))
    return m.piece("window", (), 0.9, 0.12, (), (Glow((0, 0.48, 1.72), 0.08, light, strength),))


@cache
def rose_window(radius: float = 0.70, middle: float = 1.72) -> Piece:
    """A big round window: twelve lights between bars of stone, as the spokes of a wheel, and small round ones at its rim."""
    m, at, rng = Maker(), np.array([0.0, middle]), np.random.default_rng(3)
    step = math.tau / 12

    def ray(r, a):
        return at + r * np.array([math.cos(a), math.sin(a)])

    panes = []
    for k in range(24):
        a, b = k * step / 2, (k + 1) * step / 2
        for i, (r0, r1, colours) in enumerate(((0.235, 0.36, (3, 5)), (0.36, 0.50, (0, 1)), (0.50, 0.63, (2, 0)), (0.63, 0.735, (1, 2)), (0.735, 0.86, (4, 0)), (0.86, 1.0, (0, 4)))):
            colour = STAINED[colours[(k // 2) % 2]]
            panes.append(([ray(radius * r0, b), ray(radius * r0, a), *(ray(radius * r1, c) for c in np.linspace(a, b, 4))], replace_shade(colour, rng.uniform(0.75, 1.2))))
    panes += [([ray(0.0, 0.0), *(ray(0.235 * radius, c) for c in np.linspace(k * step, (k + 1) * step, 5))], STAINED[0 if k % 2 else 1]) for k in range(12)]
    _glazed(m, panes, 0.0135, rng, uneven=0.010)
    m.add(STAINED[3], *sign("star", 0.17 * radius, 0.0185, at, 0.002))

    def bar(points, line, count, seed=0, gap=0.0014, colour=STONE_LIGHT):
        m.add(colour, *ribbed(np.insert(np.asarray(points), 1, 0.0, axis=1), (0, 1, 0), line, count, seed, gap))

    thin = [(-0.013, -0.004), (-0.013, 0.022), (-0.006, 0.040), (0.006, 0.040), (0.013, 0.022), (0.013, -0.004)]
    bar(circle(0.235 * radius, 48, at=at), [(-0.012, -0.004), (-0.012, 0.030), (-0.004, 0.046), (0.006, 0.050), (0.016, 0.040), (0.018, -0.004)], 6)
    r = 0.70 * radius
    for k in range(12):
        a = k * step
        bar([ray(u, a) for u in np.linspace(0.25 * radius, r, 7)], thin, 1, k)
        head = r * math.cos(step / 2) + r * math.sin(step / 2) * np.sin(np.linspace(0, math.pi, 17))
        aside = r * math.sin(step / 2) * np.cos(np.linspace(0, math.pi, 17))
        c, s = math.cos(a + step / 2), math.sin(a + step / 2)
        bar(np.column_stack([head * c + aside * s, head * s - aside * c]) + at, thin, 1, k + 20)
        bar(circle(0.068 * radius, 20, at=ray(0.905 * radius, a)), [(-0.004, -0.004), (-0.004, 0.024), (0.004, 0.032), (0.012, 0.024), (0.012, -0.004)], 1, k + 40, 0.0)
        m.add(STONE_LIGHT, moved(fine.lathe([(0.0, -0.006), (0.021, -0.006), (0.021, 0.034), (0.014, 0.044), (0.0, 0.047)], 24), (ray(r, a)[0], 0, ray(r, a)[1]), 0, 0, -UP))
    bar(circle(radius, 96, at=at), [(-0.008, -0.02), (-0.008, 0.026), (0.018, 0.060), (0.026, 0.078), (0.040, 0.086), (0.060, 0.086), (0.072, 0.074), (0.078, 0.052), (0.085, 0.050), (0.085, -0.02)], 18, 60)
    bar(circle(radius + 0.085, 96, at=at), [(0.0, -0.02), (0.0, 0.048), (0.012, 0.060), (0.026, 0.050), (0.035, 0.030), (0.035, -0.02)], 14, 61, colour=STONE_DARK)
    return m.piece("rose window", (), 1.7, 0.1, (), (Glow((-0.42, 0.88, middle - 0.10), 0.09, (0.62, 0.50, 1.0), 6500), Glow((0.42, 0.88, middle - 0.10), 0.09, (0.45, 0.85, 1.0), 5000)))


def sewn(figure: Mesh, wave, lift: float = 0.0026) -> Mesh:
    """A flat figure, laid onto a cloth whose front is at y = wave(x, z)."""
    corners = np.asarray(figure[0])[figure[1]]
    for _ in range(2):  # smaller triangles follow it better
        p, q, r = corners.transpose(1, 0, 2)
        pq, qr, rp = (p + q) / 2, (q + r) / 2, (r + p) / 2
        corners = np.concatenate([np.stack(t, axis=1) for t in ((p, pq, rp), (pq, q, qr), (rp, qr, r), (pq, qr, rp))])
    v = corners.reshape(-1, 3).copy()
    v[:, 1] += wave(v[:, 0], v[:, 2]) + lift
    v, same = np.unique(v.round(7), axis=0, return_inverse=True)
    return v, same.ravel().reshape(-1, 3)


def seam(points, wide: float, wave, lift: float = 0.0032) -> Mesh:
    """A woven band, sewn onto such a cloth along places (x, z)."""
    p = np.asarray(points, dtype=float)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    s = np.linspace(0, far[-1], round(far[-1] / 0.018) + 1)
    p = np.column_stack([np.interp(s, far, p[:, k]) for k in (0, 1)])
    y, way = wave(p[:, 0], p[:, 1]) + lift, np.gradient(p, axis=0)
    out = np.column_stack([-way[:, 1], way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True) * wide / 2
    v, f = fine.net(np.stack([np.column_stack([p[:, 0] + u * out[:, 0], y + w, p[:, 1] + u * out[:, 1]]) for u, w in ((-1, -0.003), (-0.9, 0.0), (0, 0.0012), (0.9, 0.0), (1, -0.003))], axis=1))
    return v, f if fine.outward(v, f)[:, 1].mean() > 0 else f[:, ::-1]


@cache
def _nail(head: float = 0.006) -> Mesh:
    """A forged nail that stands on z = 0 and has its head above it."""
    return fine.lathe([(0.0, -1.5 * head), (0.4 * head, -1.4 * head), (0.4 * head, 0.9 * head), (head, head), (0.95 * head, 1.35 * head), (0.4 * head, 1.7 * head), (0.0, 1.75 * head)], 12)


@cache
def banner(colour: Paint, trim: Paint, figure: str, wide: float = 0.56, foot: float = 1.14) -> Piece:
    """A long heavy cloth with two tails that hangs from an iron rod. Its border and its figure are sewn on."""
    m, half, top = Maker(), wide / 2, 2.27
    rng = np.random.default_rng([ord(figure[0]), round(1e4 * colour.red), round(1e4 * colour.green)])
    a, b, c = rng.uniform(0, math.tau, 3)
    thread = THREAD_SILVER if trim is SILVER else THREAD

    def tails(x):
        return foot + 0.17 * (1 - np.abs(x) / half)

    def wave(x, z):
        t = np.clip((top - z) / (top - foot), 0, 1)
        return 0.040 + (0.013 * np.sin(8.0 * x / wide + a + 0.5 * t) + 0.009 * np.sin(17.0 * x / wide + b + 1.7 * t) + 0.004 * np.sin(33.0 * x / wide + c - 2.0 * t)) * (0.22 + 0.78 * t) + 0.012 * t**2

    xs = np.linspace(-half, half, 57)
    rows = [np.column_stack([np.r_[xs, xs[::-1]], np.r_[wave(xs, z), wave(xs, z)[::-1] - 0.004], np.r_[z, z[::-1]]]) for t in np.linspace(1, 0, 26) for z in [top + (tails(xs) - top) * t]]
    v, f = fine.net(np.stack(rows), True)
    m.add(colour, (v, f[:, ::-1]), fine.net(np.stack([rows[0][:57], rows[0][57:][::-1]])))  # and the hem below, as thick as the cloth is
    m.add(colour, moved(cylinder(0.0165, half, sides=20), (0, 0.034, top + 0.004), 0, UP))
    side, low = half - 0.032, tails(half - 0.032)
    m.add(thread, seam([(-side, top - 0.02), (-side, low + 0.028), (0, tails(0) + 0.030), (side, low + 0.028), (side, top - 0.02)], 0.020, wave))
    side -= 0.026
    m.add(thread, seam([(-side, top - 0.045), (-side, low + 0.070), (0, tails(0) + 0.062), (side, low + 0.070), (side, top - 0.045), (-side, top - 0.045)], 0.006, wave))
    size = 0.40 * half + 0.05
    m.add(thread, *(sewn(each, wave) for each in sign(figure, size, 0.0, (0, 1.83), 0.0016)), seam(circle(1.30 * size, 60, at=(0, 1.83)), 0.007, wave))
    for x in np.linspace(-half + 0.003, half - 0.003, 90):  # a fringe
        z, long, by = float(tails(x)) + 0.004, rng.uniform(0.030, 0.040), rng.uniform(-0.004, 0.004)
        y = float(wave(x, z)) - 0.001
        m.add(thread, tube([(x, y, z), (x + by, y + 0.001, z - long)], [0.0022, 0.0014], 4))
    m.add(IRON, moved(cylinder(0.0085, half + 0.055, sides=14), (0, 0.034, top + 0.004), 0, UP))
    for s in (1, -1):
        m.add(IRON, moved(fine.lathe([(0.0, 0.0), (0.011, 0.001), (0.011, 0.008), (0.007, 0.012), (0.013, 0.024), (0.010, 0.038), (0.0, 0.058)], 20), (s * (half + 0.050), 0.034, top + 0.004), 0, s * UP))
    m.add(CORD, tube([(-half - 0.03, 0.034, top + 0.014), (-0.008, 0.004, top + 0.118), (0, 0.002, top + 0.122), (0.008, 0.004, top + 0.118), (half + 0.03, 0.034, top + 0.014)], 0.0042, 8))
    m.add(IRON, moved(_nail(0.010), (0, 0, top + 0.124), 0, 0, -UP))
    return m.piece("banner", (), wide, 0.08)


@cache
def sconce(green: bool = False, strength: float = 8000.0) -> Piece:
    """A torch in an iron holder at the wall."""
    m = Maker()
    m.add(IRON, _slab(-0.030, 0.030, -0.021, -0.013, 1.38, 1.62), _slab(-0.022, 0.022, -0.013, -0.009, 1.39, 1.61), *(ellipsoid((0.007, 0.005, 0.007), (x, -0.009, z), 6, 10) for x in (-0.020, 0.020) for z in (1.40, 1.60)))
    foot, way = np.array([0.0, 0.055, 1.36]), np.array([0.0, 0.30, 0.95]) / math.hypot(0.30, 0.95)
    for far, r in ((0.05, 0.024), (0.22, 0.026)):  # rings on arms, in which the stick stands
        at = foot + far * way
        m.add(IRON, moved(ring(r, 0.0042, sides=24, around=8), at, 0, 0, -0.30), tube([(0, -0.012, at[2] + 0.010), (0, 0.5 * (at[1] - r), at[2] + 0.004), (0, at[1] - r, at[2])], 0.0055, 8))
    m.add(real("rough_wood", "4a3727", rough=0.85, wide=0.4), tube([foot + far * way + (0.002 * math.sin(40 * far), 0, 0) for far in np.linspace(0, 0.34, 9)], [0.012, 0.0145, 0.0155, 0.0155, 0.016, 0.0165, 0.017, 0.018, 0.018], 14))
    head = foot + 0.36 * way
    wrap = moved(ellipsoid((0.034, 0.034, 0.058), rings=16, sides=28), (0, 0, 0))
    v = wrap[0] * (1 + 0.10 * np.sin(9 * np.arctan2(wrap[0][:, 1], wrap[0][:, 0]) + 130 * wrap[0][:, 2]))[:, None]
    m.add(real("hessian_230", "2a201a", rough=1.0), moved((v, wrap[1]), head, 0, 0, -0.30))
    for k in range(5):  # an iron basket around the rags
        a = k * math.tau / 5
        m.add(IRON, tube([head + (r * math.cos(a), r * math.sin(a) + 0.30 * z, z) for r, z in ((0.017, -0.055), (0.036, -0.034), (0.044, 0.004), (0.040, 0.030), (0.046, 0.046))], [0.0035, 0.0035, 0.0035, 0.003, 0.002], 7))
    m.add(IRON, moved(ring(0.043, 0.003, sides=28, around=8), head + (0, 0.001, 0.002), 0, 0, -0.30))
    m.put(fire(0.25, 0.115, 3, green), head + (0, 0.004, 0.006), high=True)
    return m.piece("torch", (), 0.15, 0.2, (), (Glow((0, 0.205, 1.80), 0.015, GREEN_LIGHT if green else FIRE_LIGHT, 11 * strength),))


# ---------------------------------------------------------------- ceilings and lamps


def _crown(u):
    """How high the vault of a room is, so far from the middle of a wall."""
    return 1.92 + 0.665 * np.sqrt(np.maximum(1 - (np.abs(u) / 2.94) ** 4, 0))


@cache
def vault(stone: Paint = STONE_LIGHT, boss: Paint = GOLD, more: bool = False) -> Piece:
    """The vault of a room, seen from its middle: four curved fields of small stones, ribs from the corners to a carved
    stone in the middle, others along the ridges and the walls, and between them if there are `more`."""
    m = Maker()
    field = real("medieval_blocks_03", rough=0.95, bump=0.7, wide=1.35)._replace(**{k: 0.74 * getattr(stone, k) for k in ("red", "green", "blue")})
    t, x = np.sin(np.linspace(-1, 1, 49) * UP), np.linspace(0.02, 2.94, 14)
    y, x = t[None] * x[:, None], np.repeat(x[:, None], 49, axis=1)
    z = _crown(y)
    along = np.cumsum(np.hypot(np.diff(y, axis=1, prepend=y[:, :1]), np.diff(z, axis=1, prepend=z[:, :1])), axis=1)
    along -= along[:, 24:25]
    v, f = fine.net(np.stack([x, y, z], axis=2))
    n = fine.outward(v, f)
    f, n = (f, n) if n[:, 2].mean() < 0 else (f[:, ::-1], -n)
    for k in range(4):
        m.add(field, moved(Skin(v, f, np.stack([x + 1.3 * k, along], axis=2).reshape(-1, 2) / wide_of(field), n), yaw=k * UP))
    big = [(-0.054, -0.03), (-0.054, 0.028), (-0.040, 0.044), (-0.030, 0.045), (-0.026, 0.058), (-0.017, 0.073), (0.0, 0.080), (0.017, 0.073), (0.026, 0.058), (0.030, 0.045), (0.040, 0.044), (0.054, 0.028), (0.054, -0.03)]
    small = [(0.62 * a, 0.62 * b) for a, b in big]
    down = (0.0, 0.0, -1.0)
    for k in range(4):
        sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[k]
        u = 2.90 * np.sin(np.linspace(1, 0.03, 60) * UP)
        m.add(stone, *ribbed(np.column_stack([sx * u, sy * u, _crown(u)]), down, big, 12, k))
        if more:
            for a, b in ((1.0, 0.0), (0.0, 1.0)):  # to the middle of the ridges beside it
                s = np.sin(np.linspace(0.02, 1, 50) * UP)
                p = np.column_stack([2.88 * sx * (1 - s * (1 - 0.5 * a)), 2.88 * sy * (1 - s * (1 - 0.5 * b))])
                m.add(stone, *ribbed(np.column_stack([p, _crown(np.minimum(np.abs(p[:, 0]), np.abs(p[:, 1])))]), down, small, 8, k + 10))
        c, s = round(math.cos(k * UP)), round(math.sin(k * UP))
        u = np.linspace(0.13, 2.90, 30)
        m.add(stone, *ribbed(np.column_stack([c * u, s * u, 0 * u + _crown(0)]), down, small, 7, k + 20))
        u = 2.90 * np.sin(np.linspace(-1, 1, 70) * UP)
        m.add(stone, *ribbed(np.column_stack([2.93 * c - s * u, 2.93 * s + c * u, _crown(u)]), down, small, 17, k + 30))
        m.add(stone, moved(fine.lathe([(0.0, 1.795), (0.020, 1.797), (0.028, 1.808), (0.022, 1.820), (0.034, 1.835), (0.060, 1.880), (0.098, 1.935), (0.104, 1.950), (0.120, 1.955), (0.124, 1.975), (0.140, 1.980), (0.146, 2.005), (0.146, 2.045), (0.0, 2.047)], 40), (2.885 * sx, 2.885 * sy, 0)))
    m.add(stone, fine.lathe([(0.0, 2.496), (0.040, 2.496), (0.052, 2.504), (0.118, 2.512), (0.128, 2.498), (0.144, 2.500), (0.152, 2.514), (0.150, 2.535), (0.164, 2.545), (0.166, 2.60)], 64))
    for k in range(12):  # leaves around the middle
        leaf = scaled(ellipsoid((0.036, 0.013, 0.010), rings=10, sides=14), 1.0)
        m.add(stone if k % 2 else boss, moved(leaf, (0.084 * math.cos(k * math.pi / 6), 0.084 * math.sin(k * math.pi / 6), 2.502), k * math.pi / 6, 0.12))
    m.add(boss, ring(0.136, 0.0045, (0, 0, 2.4965), 64, 8), fine.lathe([(0.0, 2.468), (0.016, 2.470), (0.026, 2.480), (0.028, 2.492), (0.036, 2.498)], 32))
    return m.piece("vault")


@cache
def beams(wood: Paint = OAK_DARK) -> Piece:
    """Hewn timbers under a flat ceiling, on stones that stick out of the walls."""
    m, old = Maker(), paint("463a2f")
    tones = [real("rough_wood", rough=0.9, wide=1.1, bump=1.3)._replace(**{k: f * (0.25 * getattr(wood, k) + 0.75 * getattr(old, k)) for k in ("red", "green", "blue")}) for f in (1.0, 0.82, 1.16)]
    around = [(-0.085, 0.012), (-0.085, 0.155), (-0.073, 0.170), (0.073, 0.170), (0.085, 0.155), (0.085, 0.012), (0.074, 0.0), (-0.074, 0.0)]
    outline = np.array([p + (q - p) * t for p, q in zip(np.array(around), np.roll(around, -1, axis=0)) for t in (0.0, 0.34, 0.67)])
    x = np.linspace(-2.94, 2.94, 60)
    for k, y in enumerate((-2.75, -1.65, -0.55, 0.55, 1.65, 2.75)):
        rows = np.stack([np.column_stack([np.full(len(outline), at), y + outline[:, 0], 2.43 + outline[:, 1]]) for at in x])
        rough = fine.humps(rows.reshape(-1, 3) * (0.35, 1, 1), 0.16, k).reshape(rows.shape[:2])
        rows[..., 1] += 0.0045 * rough * np.sign(outline[:, 0]) * (np.abs(outline[:, 0]) > 0.08)
        rows[..., 2] -= 0.006 * np.cos(x * UP / 2.94)[:, None] * (outline[:, 1] < 0.1) + 0.004 * rough * (outline[:, 1] < 0.02)
        m.add(tones[k % 3], outward(_skin(rows.reshape(-1, 3), len(x), len(outline))))
        for s in (1, -1):
            m.add(STONE, moved(moulding([(-0.02, 2.300), (0.030, 2.302), (0.070, 2.325), (0.105, 2.365), (0.125, 2.372), (0.130, 2.385), (0.130, 2.428), (-0.02, 2.428)], -0.105, 0.105), (s * 2.92, y, 0), s * UP))
    return m.piece("beams")


BY_DAY = (1.0, 0.80, 0.57), 1.0  # the colour and strength of a lamp, if nothing else is said


def _below(z: float, light, strength: float, radius: float = 0.07) -> list[Glow]:
    """The light of a room, as strong as the usual one under a ceiling. It shines from right below the lamp, whose
    plate keeps it off the ceiling above."""
    return [Glow((0, 0, z), radius, light, LAMP * strength * (0.16 / radius) ** 2 / 2.5)]


def _hoop(radius: float, z: float, high: float, thick: float = 0.005) -> Mesh:
    """A flat iron band bent to a ring."""
    a, b = radius - thick / 2, radius + thick / 2
    return fine.lathe([(a, z - high / 2), (b, z - high / 2), (b, z + high / 2), (a, z + high / 2), (a, z - high / 2)], 96)


def _shine(m: Maker, metal: Paint, bulb: Paint, z: float, wide: float, light, strength: float) -> list[Glow]:
    """The lamp of a room: a small ball that shines under a dish, which keeps its light off the ceiling
    right above it. Returns the light, which is as strong as the usual one under a ceiling."""
    m.add(metal, lathe([(wide, z), (wide * 0.97, z + 0.012), (wide * 0.45, z + 0.040), (0.02, z + 0.055)], 24, 2))
    m.add(bulb, ball(0.045, (0, 0, z - 0.040), 12))
    radius = 0.09
    return [Glow((0, 0, z - 0.105), radius, light, LAMP * strength * (0.16 / radius) ** 2 / 2.5)]


@cache
def wheel_lamp(metal: Paint = IRON, green: bool = False, light=BY_DAY[0], strength: float = BY_DAY[1]) -> Piece:
    """A forged wheel on chains with a ring of candles, black with soot."""
    m, z, r = Maker(), 2.17, 0.50
    metal = replace_shade(metal, 0.62)
    m.add(metal, _hoop(r, z, 0.052), _hoop(r + 0.003, z - 0.022, 0.008, 0.008), _hoop(r + 0.003, z + 0.022, 0.008, 0.008), _hoop(0.150, z, 0.036))
    m.add(SOOT, fine.lathe([(0.0, z - 0.040), (0.010, z - 0.038), (0.016, z - 0.030), (0.010, z - 0.022), (0.020, z - 0.018), (0.149, z - 0.012), (0.149, z - 0.008), (0.0, z - 0.006)], 64))
    for a in np.arange(8) * math.tau / 8:
        c, s = math.cos(a), math.sin(a)
        m.add(metal, tube([(0.148 * c, 0.148 * s, z), (0.324 * c, 0.324 * s, z), (0.500 * c, 0.500 * s, z)], [0.0062, 0.0050, 0.0062], 10), moved(ellipsoid((0.004, 0.008, 0.008), rings=6, sides=12), ((r + 0.004) * c, (r + 0.004) * s, z), a))
        curl = curve(np.array([(0.20, 0, 0.004), (0.26, 0, 0.030), (0.33, 0, 0.042), (0.385, 0, 0.030), (0.396, 0, 0.008), (0.376, 0, -0.002), (0.362, 0, 0.010), (0.368, 0, 0.020)]), 30)
        m.add(metal, moved(tube(curl + (0, 0, z), np.linspace(0.0042, 0.0024, len(curl)), 7), yaw=a))
    for a in np.arange(4) * UP + 0.39:
        c, s = math.cos(a), math.sin(a)
        m.add(metal, *chain((r * c, r * s, z + 0.034), (0.028 * c, 0.028 * s, 2.462)), moved(ring(0.011, 0.003, sides=16, around=6), (r * c, r * s, z + 0.032), a, 0, UP))
    m.add(metal, ring(0.030, 0.005, (0, 0, 2.462), 28, 8), cylinder(0.0065, 0.055, (0, 0, 2.515), 12), *(tube([(0.030 * math.cos(a), 0.030 * math.sin(a), 2.462), (0, 0, 2.485)], 0.004, 6) for a in np.arange(3) * math.tau / 3))
    for k, a in enumerate(np.arange(10) * math.tau / 10 + 0.2):
        x, y = r * math.cos(a), r * math.sin(a)
        m.add(metal, moved(fine.lathe([(0.0, 0.0), (0.012, 0.0), (0.030, 0.006), (0.037, 0.014), (0.036, 0.015), (0.028, 0.009), (0.013, 0.006), (0.013, 0.026), (0.0115, 0.026), (0.0115, 0.008), (0.0, 0.008)], 28), (x, y, z + 0.026)))
        m.candle(x, y, z + 0.036, 0.070 + 0.03 * math.sin(5.3 * k) ** 2, 0.0112, flame=GREEN_CORE if green else None)
    return m.piece("lamp", glows=_below(z - 0.17, light, strength))


def scaled_at(mesh: Mesh, by: float, at) -> Mesh:
    """Larger, seen from a place of its own."""
    return moved(scaled(moved(mesh, -np.asarray(at, dtype=float)), by), at)


@cache
def ringed_lamp(metal: Paint = BRASS, shine: Paint = WARM, light=BY_DAY[0], strength: float = BY_DAY[1]) -> Piece:
    """An armillary sphere of graduated bands, each in another plane, around a globe that shines."""
    m, at = Maker(), np.array([0.0, 0.0, 2.155])
    metal, pearl = replace_shade(metal, 0.55), replace_shade(shine, 0.17)._replace(glow=14.0, rough=0.5, metal=1.0)  # so dark that the lamp below does not bleach it
    m.add(pearl, moved(fine.lathe([(0.0, -0.066), (0.028, -0.060), (0.050, -0.045), (0.063, -0.022), (0.067, 0.0), (0.063, 0.022), (0.050, 0.045), (0.028, 0.060)], 48), at))
    m.add(metal, moved(fine.lathe([(0.0, 0.052), (0.034, 0.052), (0.037, 0.058), (0.024, 0.068), (0.012, 0.074), (0.010, 0.094), (0.0, 0.094)], 32), at), moved(fine.lathe([(0.0, -0.090), (0.006, -0.086), (0.012, -0.076), (0.020, -0.070), (0.022, -0.062), (0.0, -0.062)], 32), at))
    for k, (r, roll, yaw, wide) in enumerate(((0.266, 0.45, 0.0, 0.013), (0.232, 1.25, 0.8, 0.010), (0.200, -0.7, 1.9, 0.009), (0.290, UP, 0.35, 0.013))):
        mark, a = block((0.0006, 0.0008, 0.30 * wide), (r + 0.0020, 0, 0.10 * wide)), 1.1 + 2.0 * k
        m.add(metal, moved(join(_hoop(r, 0.0, wide, 0.0036), _hoop(r, 0.44 * wide, 0.0018, 0.0052), _hoop(r, -0.44 * wide, 0.0018, 0.0052)), at, yaw, 0, roll))
        m.add(DARK, moved(join(*(moved(mark, yaw=a) for a in np.arange(72) * math.tau / 72)), at, yaw, 0, roll))
        m.add(metal if k % 2 else pearl, moved(ellipsoid((0.0115, 0.0115, 0.0115), (r * math.cos(a), r * math.sin(a), 0), 12, 20), at, yaw, 0, roll))
    m.add(metal, cylinder(0.0045, 0.110, (0, 0, 2.335), 14), fine.lathe([(0.0, 2.424), (0.012, 2.428), (0.016, 2.440), (0.010, 2.450), (0.008, 2.60), (0.0, 2.60)], 24))
    up = Glow((0, 0, at[2] + 0.17), 0.05, light, 0.035 * LAMP * strength * (0.16 / 0.05) ** 2 / 2.5)  # what the globe sheds on the ceiling
    return m.piece("lamp", glows=[*_below(at[2] - 0.155, light, strength, 0.06), up])


def _cage(m: Maker, metal: Paint, shine: Paint, r: float, low: float, high: float, y: float = 0.0, seed: int = 6, whole: bool | None = None) -> None:
    """A forged lantern with six sides around a fire. Its foot is at `low`, and up to its roof it is so `high`."""
    top, bend, inside = low + high, low + 0.31 * high, Maker()

    def corners(far, z):
        return [np.array([far * r * math.cos(a), far * r * math.sin(a), z]) for a in np.arange(7) * math.tau / 6]

    inside.add(SOOT, cylinder(0.74 * r, 0.003, (0, 0, low - 0.002), 6))
    inside.add(metal, cylinder(0.72 * r, 0.004, (0, 0, low + 0.005), 6))
    for (a, b, c), turn in zip(zip(corners(0.71, low), corners(1.0, bend), corners(0.96, top)), np.arange(6) * math.tau / 6):
        for p, q in ((a, b), (b, c)):
            way = q - p
            lean = math.atan2((1 if np.hypot(*q[:2]) > np.hypot(*p[:2]) else -1) * math.hypot(way[0], way[1]), way[2])
            inside.add(metal, moved(block((0.017 * r, 0.040 * r, np.linalg.norm(way) / 2 + 0.002)), (p + q) / 2, turn, lean))
        inside.add(metal, ellipsoid((0.034 * r, 0.034 * r, 0.034 * r), b, 8, 12))
    for far, z, wide in ((1.0, bend, 0.075), (0.965, top, 0.10), (0.72, low + 0.03 * r, 0.065)):
        p = corners(far, z)
        for a, b in zip(p, p[1:]):
            inside.add(metal, moved(block((np.linalg.norm(b - a) / 2 + 0.001, 0.014 * r, wide * r / 2)), (a + b) / 2, math.atan2(*(b - a)[[1, 0]])))
    p, q = corners(1.10, top + 0.03 * r), corners(0.22, top + 0.58 * r)
    for a, b, c, d in zip(p, p[1:], q[1:], q):  # its roof, of six sheets with seams
        v = np.array([a, b, c, d, *(each - (0, 0, 0.003) for each in (a, b, c, d))])
        inside.add(metal, (v, np.array([[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6], [0, 4, 5], [0, 5, 1], [2, 6, 7], [2, 7, 3]])), tube([a, d], 0.020 * r, 8))
    inside.add(metal, fine.lathe([(0.22 * r, top + 0.57 * r), (0.24 * r, top + 0.60 * r), (0.14 * r, top + 0.64 * r), (0.07 * r, top + 0.70 * r), (0.05 * r, top + 0.74 * r), (0.0, top + 0.75 * r)], 28), moved(ring(0.075 * r, 0.017 * r, sides=24, around=8), (0, 0, top + 0.81 * r), 0, 0, UP))
    for k, a in enumerate(np.arange(6) * math.tau / 6):
        inside.add(CRUSTS[k % 3], bumpy((0.15 * r, 0.13 * r, 0.09 * r), (0.30 * r * math.cos(a), 0.30 * r * math.sin(a), low + 0.09 * r), 0.2, k, 7, 10))
    inside.put(fire(0.86 * high, min(0.50 * high, 1.0 * r), seed, shine.green > shine.red), (0, 0, low + 0.06 * r))
    for side in (inside._low, inside._high):
        for colour, meshes in side.items():
            m.add(colour, *(moved(mesh, (0, y, 0)) for mesh in meshes), high=whole)


@cache
def cage_lamp(metal: Paint = IRON, shine: Paint = GREEN_CORE, light=BY_DAY[0], strength: float = BY_DAY[1]) -> Piece:
    """A big forged lantern with six sides, in which a fire burns."""
    m = Maker()
    _cage(m, metal, shine, 0.185, 2.105, 0.225)
    m.add(metal, *chain((0, 0, 2.489), (0, 0, 2.60)))
    return m.piece("lamp", glows=_below(2.00, light, strength, 0.06))


@cache
def floating_candles(seed: int, count: int = 14, strength: float = 4500.0) -> Piece:
    """Candles that hang in the air under the ceiling. Seen from the middle of the room."""
    m, rng, found = Maker(), np.random.default_rng([seed, 2]), []
    while len(found) < count:
        x, y = rng.uniform(-2.3, 2.3, 2)
        if math.hypot(x, y) > 0.75 and all(math.hypot(x - a, y - b) > 0.55 for a, b, _ in found):
            found.append((x, y, rng.uniform(1.88, 2.20)))
    for x, y, z in found:
        m.candle(x, y, z, rng.uniform(0.10, 0.20), rng.uniform(0.014, 0.018))
    glows = [Glow((x, y, z + 0.32), 0.05, CANDLE_LIGHT, strength) for x, y, z in (found[0], found[count // 2])]
    return m.piece("candles", (), 0, 0, (), glows)


@cache
def starry_sky(seed: int = 1) -> Piece:
    """Gilded stars, their constellations and a moon on a painted ceiling, seen from the middle of the room. The smallest
    stars shine a little by themselves."""
    m, rng = Maker(), np.random.default_rng([seed, 4])
    z, found = WALL_HIGH - 0.002, []
    while len(found) < 150:
        at = rng.uniform(-2.8, 2.8, 2)
        if math.hypot(*at) > 0.30 and math.hypot(at[0] + 1.5, at[1] - 1.4) > 0.50 and all(math.hypot(*(at - p)) > 0.16 for p in found):
            found.append(at)

    def leaf(outline, at, high):
        """A figure of gold leaf on plaster, raised toward its middle."""
        p = np.asarray(outline)
        n = len(p)
        v = np.vstack([np.column_stack([p + at, np.full(n, z)]), (*at, z - high)])
        return outward((v, np.array([[(k + 1) % n, k, n] for k in range(n)] + [[0, k, k + 1] for k in range(1, n - 1)])))

    for k, at in enumerate(found[:70]):
        far = 0.018 + 0.034 * rng.random() ** 2
        m.add(GOLD, leaf(star(6 if k % 4 else 8, far, far * 0.36, start=rng.uniform(0, 1)), at, 0.16 * far))
    m.add(paint("ffe2ad", glow=1.6), *(cylinder(rng.uniform(0.0016, 0.0032), 0.0006, (*at, z - 0.0006), 8) for at in found[70:]))
    for i in range(0, 26, 2):
        a = found[i]
        for b in sorted(found[1:70], key=lambda p: np.linalg.norm(p - a))[1:3]:
            if np.linalg.norm(b - a) < 0.9:
                m.add(BRASS, tube([(*(a + 0.05 * (b - a) / np.linalg.norm(b - a)), z), (*(b - 0.05 * (b - a) / np.linalg.norm(b - a)), z)], 0.0012, 5))
    m.add(GOLD, moved(crescent(0.30, -0.004, 0.004, steps=40), (-1.5, 1.4, z - 0.003), 0.5, 0, -UP))
    for r, thick in ((0.40, 0.0035), (0.425, 0.002)):
        m.add(BRASS, ring(r, thick, (-1.5, 1.4, z), 72, 6))
    for k in range(24):
        a, far = k * math.tau / 24, 0.52 if k % 2 else 0.48
        m.add(GOLD, leaf(np.array([(0.0, 0.0), (0.030, -0.006), (0.030 + far - 0.46, 0.0), (0.030, 0.006)]) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]), np.array([-1.5 + 0.43 * math.cos(a), 1.4 + 0.43 * math.sin(a)]), 0.002))
    return m.piece("stars")


# ---------------------------------------------------------------- the hall behind the gate


@cache
def _courses(side: int) -> list[tuple]:
    """The stones of all blocks as they are seen from one side."""
    return _stones_laid("stone_brick_wall_001", -3.2, 3.2, 0.0, np.random.default_rng([side, 43]))


def _built(m: Maker, x0, x1, y0, y1, z0, z1) -> None:
    """A block of the same masonry as the walls, whose courses go on from one block to the next."""
    corners = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], dtype=float)
    for low, top in ((z0, CUT), (CUT, z1)) if z0 < CUT - 0.07 and z1 > CUT + 0.15 else ((z0, z1),):
        points, uv, normals = [np.column_stack([corners, np.full(4, top)])], [corners], [np.tile((0.0, 0.0, 1.0), (4, 1))]
        for side, (a, b) in enumerate(zip(corners, np.roll(corners, -1, axis=0))):
            way = (b - a) / np.linalg.norm(b - a)
            for (p, q, c, d), (u0, u1, v0, v1) in _courses(side):
                at = np.clip([(p, c), (q, c), (q, d), (p, d)], (a @ way, low), (b @ way, top))
                if (np.ptp(at, axis=0) > 1e-4).all():
                    points.append(np.column_stack([a + (at[:, :1] - a @ way) * way, at[:, 1]]))
                    uv.append((u0, v0) + (at - (p, c)) / (q - p, d - c) * (u1 - u0, v1 - v0))
                    normals.append(np.tile((way[1], -way[0], 0.0), (4, 1)))
        faces = np.arange(len(points))[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])
        m.add(WALLING, Skin(np.concatenate(points), faces.reshape(-1, 3), np.concatenate(uv) / wide_of(WALLING), np.concatenate(normals)))


def _steps(m: Maker, solids, boxes, light, runner) -> None:
    """Steps from the floor up: where each is, how high, and whether one climbs to the east, else to the south. On them
    lies a carpet with a woven edge, which rods of brass hold down."""
    for (x0, x1, y0, y1, z), east in boxes:
        long = 0.5 * (y1 - y0) if east else 0.5 * (x1 - x0)
        middle = ((x0 if east else (x0 + x1) / 2), ((y0 + y1) / 2 if east else y1), 0)
        turn = UP if east else 0.0  # to where one comes from

        def on(mesh):
            return moved(mesh, middle, turn)

        _built(m, x0, x1, y0, y1, 0, z - 0.035)
        deep = (x1 - x0) if east else (y1 - y0)
        half, lip = long + 0.010, [(-deep, z - 0.035), (0.012, z - 0.035), (0.020, z - 0.030), (0.024, z - 0.020), (0.024, z - 0.012), (0.018, z - 0.004), (0.008, z), (-deep, z)]
        m.add(light, on(moulding(lip, -half, half - 0.010 if east else half)))
        wide = long - 0.17
        carpet = [(-deep, z), (0.012, z), (0.024, z - 0.003), (0.030, z - 0.012), (0.030, z - 0.024), (0.022, z - 0.036), (0.006, z - 0.044), (0.005, z - 0.20), (0.0, z - 0.20), (0.0, z - 0.04), (-deep, z - 0.002)]
        top = [(y, h + 0.006) if k < 2 else (y + 0.002, h) for k, (y, h) in enumerate(carpet[:8])]
        m.add(runner, on(moulding([*top, (0.0, z - 0.20), (0.0, z - 0.05), (-deep, z - 0.001)], -wide, wide)))
        for s in (1, -1):
            for off, w in ((0.030, 0.009), (0.052, 0.003)):
                m.add(THREAD, on(moulding([(y + (0.0009 if k > 1 else 0), h + (0.0009 if k <= 2 else 0)) for k, (y, h) in enumerate(top)] + [(0.004, z - 0.19), (0.004, z - 0.05), (-deep, z + 0.002)], s * (wide - off) - w, s * (wide - off) + w)))
        m.add(BRASS, on(moved(cylinder(0.0055, wide + 0.035, sides=16), (0, 0.012, z - 0.186), 0, UP)), *(on(ellipsoid((0.010, 0.009, 0.009), (s * (wide + 0.040), 0.011, z - 0.186), 8, 14)) for s in (1, -1)))
        solids.append(_solid(x0, x1, y0, y1, 0, z))


@cache
def stair() -> Piece:
    """It rises along two walls of a corner and goes on through the ceiling. Seen from the middle of the
    room; the corner is the one to the north-east."""
    m, solids, rise = Maker(), [], 0.215
    y0, x0, wall = 2.03, 2.05, 2.93
    first = [((0.97 + 0.216 * i, 0.97 + 0.216 * (i + 1), y0, wall, rise * (i + 1)), True) for i in range(5)]
    second = [((x0, wall, y0 - 0.178 * (i + 1), y0 - 0.178 * i, rise * (7 + i)), False) for i in range(6)]
    _steps(m, solids, first, STONE_LIGHT, VIOLET)
    top = rise * 6
    _built(m, x0, wall, y0, wall, 0, top - 0.035)
    m.add(STONE_LIGHT, _slab(x0 - 0.018, wall, y0 - 0.010, wall, top - 0.035, top, 0.007))
    m.add(VIOLET, _slab(x0 + 0.02, wall - 0.17, y0 + 0.17, wall - 0.17, top, top + 0.006))
    solids.append(_solid(x0, wall, y0, wall, 0, top))
    _steps(m, solids, second, STONE_LIGHT, VIOLET)

    def baluster(x, y, z, high, above):
        """Turned from oak, on a square foot."""
        line = [(0.0, 0.0), (0.0165, 0.0), (0.0165, 0.045), (0.010, 0.052), (0.015, 0.060), (0.015, 0.068), (0.009, 0.078), (0.013, 0.12), (0.0205, 0.19), (0.0195, 0.235), (0.011, 0.31), (0.009, 0.345), (0.014, 0.355), (0.014, 0.363), (0.009, 0.372), (0.011, 0.42), (0.013, 0.46), (0.016, 0.468), (0.016, 0.50), (0.0, 0.50)]
        m.add(OLD_OAK, moved(fine.lathe([(r, u * high / 0.50) for r, u in line], 24), (x, y, z)), high=above)

    grip = [(-0.030, 0.0), (-0.031, 0.012), (-0.024, 0.018), (-0.027, 0.028), (-0.024, 0.040), (-0.013, 0.048), (0.0, 0.050), (0.013, 0.048), (0.024, 0.040), (0.027, 0.028), (0.024, 0.018), (0.031, 0.012), (0.030, 0.0)]

    def rail(points, above):
        p = np.asarray(points, dtype=float)
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        s = np.linspace(0, far[-1], 40)
        m.add(OLD_OAK, *ribbed(np.column_stack([np.interp(s, far, p[:, k]) for k in range(3)]), (0, 0, 1), grip, 1), high=above)

    slope = rise / 0.216
    for i in range(5):
        for off in (0.055, 0.163):
            x, z = 0.97 + 0.216 * i + off, rise * (i + 1)
            baluster(x, y0 + 0.045, z, 0.555 + slope * (off - 0.108), z >= 0.6)
    rail([(0.945, y0 + 0.045, rise + 0.545 - slope * 0.133), (0.97 + 0.216 * 5, y0 + 0.045, 5 * rise + 0.545 + slope * 0.108)], True)
    # The pier at its foot, with a ball of glass in claws of brass
    x, y = 0.88, y0 + 0.04
    m.slab(STONE, x - 0.088, x + 0.088, y - 0.088, y + 0.088, 0, 0.10)
    m.slab(STONE_LIGHT, x - 0.075, x + 0.075, y - 0.075, y + 0.075, 0.102, 0.80)
    for turn in (0, UP, math.pi, -UP):
        m.add(STONE_LIGHT, moved(framed([(0.0, 0.0), (0.004, 0.0065), (0.010, 0.0065), (0.014, 0.0)], -0.052, 0.052, 0.16, 0.74, 0.075), (x, y, 0), turn))
    m.add(STONE_LIGHT, _slab(x - 0.082, x + 0.082, y - 0.082, y + 0.082, 0.802, 0.818, 0.005), _slab(x - 0.092, x + 0.092, y - 0.092, y + 0.092, 0.820, 0.862, 0.010))
    solids.append(_solid(0.80, 0.96, y0 - 0.04, y0 + 0.12, 0, 0.92))
    m.add(BRASS, moved(fine.lathe([(0.0, 0.86), (0.060, 0.862), (0.062, 0.870), (0.040, 0.878), (0.022, 0.892), (0.020, 0.905), (0.030, 0.918), (0.050, 0.932), (0.053, 0.940), (0.046, 0.940), (0.0, 0.922)], 40), (x, y, 0)), high=False)
    for a in np.arange(4) * UP + 0.5:
        m.add(BRASS, moved(tube([(0.046, 0, 0.935), (0.073, 0, 0.962), (0.081, 0, 1.000), (0.077, 0, 1.030), (0.070, 0, 1.040)], [0.0055, 0.0055, 0.005, 0.004, 0.002], 10), (x, y, 0), a), high=False)
    orb(m, (x, y, 1.012), 0.075, high=False)
    slope = rise / 0.178
    for i in range(3):
        for off in (0.045, 0.134):
            baluster(x0 + 0.045, y0 - 0.178 * i - off, rise * (7 + i), 0.50 + slope * (off - 0.089), True)
    rail([(x0 + 0.045, y0 + 0.01, rise * 7 + 0.49 - slope * 0.10), (x0 + 0.045, y0 - 0.178 * 2.9, rise * 7 + 0.49 + slope * 0.178 * 2.4)], True)
    m.add(OLD_OAK, _slab(x0 + 0.005, x0 + 0.085, y0 + 0.005, y0 + 0.085, top, top + 0.86, 0.004), _slab(x0 - 0.002, x0 + 0.092, y0 - 0.002, y0 + 0.092, top + 0.862, top + 0.89, 0.008))
    return m.piece("stair", solids, 0, 0, (), (Glow((0.86, y0 - 0.22, 1.10), 0.05, TEAL_LIGHT, 5000), Glow((2.35, 2.35, 2.10), 0.06, CANDLE_LIGHT, 5200)))


@cache
def fountain() -> Piece:
    """A basin with eight carved sides, a lobed bowl above it and a ball of glass on top. Seen from its middle."""
    m, solids, r, rng = Maker(), [], 0.56, np.random.default_rng(8)
    share, wet = math.tan(math.pi / 8), replace_shade(STONE, 0.72)

    def ring_part(inner, outer, z):
        return np.array([(-inner * share, inner, z), (inner * share, inner, z), (outer * share, outer, z), (-outer * share, outer, z)])

    for k in range(8):
        a = k * math.pi / 4

        def side(mesh):
            return moved(mesh, yaw=a - UP)

        m.add(STONE, side(_skin(np.vstack([ring_part(0.51, 0.609, 0.05), ring_part(0.51, 0.609, 0.379)]), 2, 4)), side(_skin(np.vstack([ring_part(0.51, 0.626, 0.0), ring_part(0.51, 0.626, 0.034), ring_part(0.51, 0.610, 0.050)]), 3, 4)))
        m.add(STONE_LIGHT, side(_skin(np.vstack([ring_part(i, o - 0.001, z) for i, o, z in ((0.500, 0.612, 0.380), (0.492, 0.626, 0.388), (0.488, 0.634, 0.398), (0.488, 0.637, 0.410), (0.491, 0.634, 0.421), (0.499, 0.624, 0.428))]), 6, 4)))
        m.add(STONE_LIGHT, side(framed(RAISED, -0.205, 0.205, 0.078, 0.350, 0.609)))
        m.add(STONE_LIGHT, *(side(each) for each in sign("moon" if k % 2 else "star", 0.078, 0.617, (0, 0.214), 0.007)))
        solids.append(Box((0.062, 0.240, 0.214), (r * math.cos(a), r * math.sin(a), 0.214), a))
    m.add(wet, fine.lathe([(0.545, 0.05), (0.545, 0.06), (0.0, 0.061)], 48))
    m.add(WATER, rippled(0.555, 0.335, 1))
    solids += round_solids(0.50, 0.0, 0.335, turns=2)
    m.add(STONE_LIGHT, fine.lathe([(0.150, 0.26), (0.152, 0.372), (0.146, 0.384), (0.128, 0.390), (0.122, 0.402), (0.128, 0.416), (0.118, 0.430), (0.088, 0.446), (0.074, 0.478), (0.070, 0.520), (0.076, 0.600), (0.086, 0.660), (0.096, 0.700), (0.090, 0.722), (0.070, 0.738), (0.066, 0.752), (0.076, 0.764), (0.076, 0.776), (0.062, 0.786)], 56), high=False)
    v, f = fine.lathe([(0.060, 0.780), (0.100, 0.792), (0.165, 0.816), (0.225, 0.850), (0.272, 0.888), (0.302, 0.918), (0.316, 0.924), (0.322, 0.934), (0.334, 0.940), (0.336, 0.950), (0.326, 0.956), (0.312, 0.954), (0.300, 0.944), (0.292, 0.920), (0.0, 0.900)], 160)
    lobes = np.clip(np.minimum((v[:, 2] - 0.784) / 0.03, (0.920 - v[:, 2]) / 0.03), 0, 1) * (np.hypot(v[:, 0], v[:, 1]) > 0.05)
    by = 1 + 0.055 * lobes * (np.abs(np.cos(10 * np.arctan2(v[:, 1], v[:, 0]))) ** 0.6 - 0.75)
    m.add(STONE_LIGHT, (v * np.column_stack([by, by, np.ones(len(v))]), f), high=False)
    m.add(WATER, rippled(0.300, 0.945, 2, 0.0009), high=False)
    solids += [Box((0.10, 0.10, 0.25), (0, 0, 0.55)), *round_solids(0.33, 0.83, 0.955, turns=2)]
    m.add(STONE_LIGHT, fine.lathe([(0.088, 0.930), (0.086, 0.955), (0.070, 0.968), (0.050, 0.985), (0.042, 1.020), (0.044, 1.060), (0.060, 1.085), (0.064, 1.096), (0.056, 1.106), (0.0, 1.108)], 48), high=False)
    m.add(BRASS, fine.lathe([(0.0, 1.106), (0.050, 1.107), (0.052, 1.114), (0.034, 1.122), (0.036, 1.134), (0.052, 1.144), (0.050, 1.150), (0.0, 1.140)], 40), high=False)
    for a in np.arange(5) * math.tau / 5:
        m.add(BRASS, moved(tube([(0.045, 0, 1.140), (0.084, 0, 1.166), (0.102, 0, 1.212), (0.100, 0, 1.254), (0.090, 0, 1.274)], [0.007, 0.0068, 0.006, 0.005, 0.002], 10), yaw=a), high=False)
    orb(m, (0, 0, 1.235), 0.095, high=False)
    for a in np.arange(8) * math.pi / 4 + math.pi / 8:  # thin threads of water that break into drops
        t = np.linspace(0, 1, 15)
        far, high = 0.330 + 0.098 * t + 0.0015 * np.sin(17 * t + a), 0.957 + 0.010 * t - 0.632 * t**2
        line = np.column_stack([far * np.cos(a + 0.006 * np.sin(11 * t + 3 * a)), far * np.sin(a + 0.006 * np.sin(11 * t + 3 * a)), high])
        m.add(FALLING, tube(line[:12], 0.0052 - 0.0026 * t[:12] + 0.0006 * np.sin(23 * t[:12] + a), 10), high=False)
        for u in rng.uniform(0.70, 1.0, 9):
            at = [np.interp(u, t, line[:, k]) + rng.normal(0, 0.004) for k in range(3)]
            m.add(FALLING, ellipsoid((0.0026, 0.0026, 0.0045), at, 6, 9), high=False)
        for r1 in (0.022, 0.040):
            m.add(FALLING, ring(r1, 0.0013, (0.428 * math.cos(a), 0.428 * math.sin(a), 0.3365), 28, 6))
    glows = (Glow((0, 0, 1.46), 0.06, TEAL_LIGHT, 11000), Glow((0.30, -0.30, 0.62), 0.05, TEAL_LIGHT, 5200))
    return m.piece("fountain", solids, 1.3, 1.3, (), glows)


def _face(w: float, h: float) -> Mesh:
    """The face of an old man, carved in stone, that looks along y with closed eyes. Below its nose there is only what a beard covers."""
    x, z = np.meshgrid(np.linspace(1, -1, 49), np.linspace(-1, 1, 57))

    def hill(a, b, wide, high):
        return np.exp(-(((np.abs(x) - a) / wide) ** 2) - ((z - b) / high) ** 2)

    nose = np.interp(z, [-0.30, -0.21, -0.12, 0.34, 0.50], [0, 0.17, 0.21, 0.06, 0]) * np.exp(-((x / np.interp(z, [-0.25, -0.08, 0.35], [0.22, 0.18, 0.10])) ** 2)) + 0.05 * hill(0.16, -0.17, 0.08, 0.07)
    brow = 0.095 * np.exp(-(((z - 0.40 + 0.10 * np.abs(x) ** 2) / 0.080) ** 2) - (x / 0.78) ** 4) + 0.018 * np.sin(34 * z + 3 * x**2) * hill(0.0, 0.68, 0.45, 0.16)
    y = 0.80 * w / h * np.sqrt(np.maximum(1 - np.abs(x) ** 2.4 - 0.6 * np.abs(z) ** 3.2, 0)) + nose + brow
    y += -0.19 * hill(0.40, 0.20, 0.20, 0.12) + 0.080 * hill(0.40, 0.17, 0.14, 0.055) - 0.02 * hill(0.40, 0.13, 0.15, 0.016) + 0.085 * hill(0.56, -0.02, 0.20, 0.12) - 0.10 * hill(0.52, -0.38, 0.18, 0.20)
    return fine.net(np.stack([w * x, h * y, h * z], axis=2))


@cache
def mage(green: bool = True, stone: Paint = STONE) -> Piece:
    """The statue of a hooded mage that holds a bowl of fire. Its face lies in the shade of the hood."""
    m, y = Maker(), 0.27

    def add(colour, *meshes):
        m.add(colour, *meshes, high=False)

    m.slab(STONE_DARK, -0.275, 0.275, 0, 0.545, 0, 0.085)
    m.add(STONE, cased(-0.225, 0.225, 0.045, 0.495, [(0.045, 0.086), (0.045, 0.100), (0.036, 0.108), (0.030, 0.122), (0.016, 0.130), (0.014, 0.138), (0.0, 0.140)], True))
    m.add(STONE, _slab(-0.225, 0.225, 0.045, 0.495, 0.086, 0.280))
    m.add(STONE_LIGHT, framed(RAISED, -0.185, 0.185, 0.146, 0.270, 0.495), *sign("eye", 0.052, 0.503, (0, 0.203), 0.006))
    m.add(STONE, cased(-0.225, 0.225, 0.045, 0.495, [(0.0, 0.278), (0.008, 0.281), (0.018, 0.292), (0.028, 0.296), (0.028, 0.310), (0.020, 0.3195), (0.0, 0.320)], True))
    # A long robe, gathered by a cord, and over it a cape with a hood
    add(stone, gown([(0.315, 0, y, 0.168, 0.150, 1.0), (0.42, 0, y, 0.160, 0.142, 1.0), (0.70, 0, y, 0.146, 0.128, 0.85), (0.96, 0, y, 0.134, 0.116, 0.55), (1.02, 0, y, 0.130, 0.112, 0.4), (1.10, 0, y, 0.140, 0.118, 0.4), (1.25, 0, y, 0.140, 0.110, 0.2)], 13, 3, 0.17, 150, 44))
    add(stone, gown([(1.075, 0, y - 0.010, 0.176, 0.140, 1.0), (1.16, 0, y - 0.010, 0.174, 0.132, 0.8), (1.26, 0, y - 0.012, 0.158, 0.118, 0.45), (1.33, 0, y - 0.012, 0.122, 0.100, 0.2), (1.375, 0, y - 0.012, 0.088, 0.084, 0.08), (1.41, 0, y - 0.012, 0.078, 0.078, 0.0)], 9, 5, 0.10, 120, 30))
    t = np.linspace(0, 1, 14)
    rope = [(0.138 * math.cos(a), y + 0.120 * math.sin(a), 1.012 + 0.004 * math.sin(3 * a)) for a in np.linspace(0, math.tau, 49)]
    add(STONE_LIGHT, tube(rope, 0.0095, 10), *(tube(np.column_stack([s * 0.018 + s * 0.014 * t + 0.004 * np.sin(9 * t), y + 0.128 + 0.016 * np.sin(2.2 * t), 1.010 - 0.30 * t]), np.r_[np.full(11, 0.0075), 0.012, 0.013, 0.010], 10) for s in (1, -1)))
    # The hood: rings around an opening that looks forward and down, wide in front and pointed behind
    rings = []
    for depth, w, h, up in ((-0.010, 0.050, 0.080, 1.494), (0.050, 0.070, 0.104, 1.495), (0.105, 0.073, 0.109, 1.496), (0.132, 0.075, 0.111, 1.497), (0.141, 0.082, 0.119, 1.498), (0.132, 0.091, 0.130, 1.500), (0.095, 0.101, 0.143, 1.506), (0.040, 0.106, 0.150, 1.512), (-0.015, 0.101, 0.144, 1.516), (-0.062, 0.080, 0.118, 1.520), (-0.092, 0.050, 0.075, 1.530), (-0.112, 0.022, 0.032, 1.548), (-0.122, 0.006, 0.008, 1.560)):
        a = np.linspace(0, math.tau, 65)[:-1]
        point = 0.16 * np.exp(-((np.angle(np.exp(1j * (a - UP))) / 0.32) ** 2))  # it comes to a point on top
        crease = 1 + 0.022 * np.sin(6 * a + 25 * depth) * (np.sin(a) < 0.6)
        rings.append(np.column_stack([w * np.cos(a) * crease, np.full(64, y + depth), up + h * np.sin(a) * (1 + point) * crease]))
    v, f = _skin(np.concatenate(rings[::-1]), len(rings), 64)
    add(stone, outward((v, f)))
    add(stone, moved(_face(0.062, 0.092), (0, y + 0.050, 1.492)))
    add(stone, gown([(1.150, 0.006, y + 0.150, 0.004, 0.004, 0.6), (1.19, 0.004, y + 0.150, 0.017, 0.012, 1.0), (1.27, 0, y + 0.146, 0.036, 0.022, 1.0), (1.35, 0, y + 0.136, 0.047, 0.028, 0.9), (1.40, 0, y + 0.122, 0.050, 0.028, 0.6), (1.435, 0, y + 0.105, 0.046, 0.022, 0.25), (1.462, 0, y + 0.090, 0.034, 0.014, 0.0)], 9, 8, 0.20, 72, 34))
    for s in (1, -1):  # a long moustache
        line = curve(np.array([(s * 0.002, y + 0.117, 1.466), (s * 0.020, y + 0.122, 1.458), (s * 0.038, y + 0.124, 1.430), (s * 0.044, y + 0.138, 1.380), (s * 0.036, y + 0.150, 1.335)]), 18)
        add(stone, tube(line, 0.0095 * np.sin(np.linspace(0.5, math.pi, len(line))) ** 0.7 + 0.0012, 12))
    for s in (1, -1):  # wide sleeves, and hands under the bowl
        line = np.array([(s * 0.118, y + 0.005, 1.285), (s * 0.168, y + 0.030, 1.200), (s * 0.176, y + 0.090, 1.110), (s * 0.140, y + 0.170, 1.050), (s * 0.098, y + 0.232, 1.034)])
        line = curve(line, 26)
        k = np.linspace(0, 1, len(line))
        arm, faces = tube(line, 0.046 + 0.030 * k + 0.004 * np.sin(17 * k), 40)
        a, row = np.tile(np.arange(40) * math.tau / 40, len(line)), np.repeat(k, 40)
        middle = np.repeat(line, 40, axis=0)
        body = arm[: len(middle)] - middle
        body *= (1 + (0.03 + 0.11 * row) * np.cos(7 * a + 5 * row))[:, None]
        body[:, 2] -= 0.055 * row**2 * (body[:, 2] < 0)
        add(stone, (np.vstack([middle + body, arm[len(middle):]]), faces))
        add(stone, ellipsoid((0.030, 0.050, 0.020), (s * 0.066, y + 0.290, 1.046), 12, 20), *(tube([(s * (0.050 + 0.017 * i), y + 0.300 + 0.006 * i, 1.050), (s * (0.068 + 0.019 * i), y + 0.330 - 0.012 * i, 1.062), (s * (0.084 + 0.017 * i), y + 0.332 - 0.022 * i, 1.086)], [0.0095, 0.009, 0.006], 10) for i in range(3)))
    add(IRON, moved(fine.lathe([(0.0, 1.046), (0.034, 1.046), (0.036, 1.052), (0.030, 1.058), (0.062, 1.066), (0.094, 1.084), (0.114, 1.108), (0.120, 1.126), (0.126, 1.130), (0.125, 1.135), (0.116, 1.133), (0.106, 1.110), (0.0, 1.100)], 56), (0, y + 0.315, 0)))
    for k, a in enumerate(np.arange(7) * math.tau / 7):
        add(CRUSTS[k % 3], bumpy((0.032, 0.028, 0.020), (0.055 * math.cos(a), y + 0.315 + 0.055 * math.sin(a), 1.118), 0.2, k, 7, 10))
    for part in fire(0.33, 0.19, 2, green, at=(0, y + 0.315, 1.108)):
        add(part.colour, part.mesh)
    solids = [_solid(-0.26, 0.26, 0, 0.53, 0, 0.32), _solid(-0.17, 0.17, y - 0.16, y + 0.16, 0.32, 1.40), _solid(-0.11, 0.11, y - 0.10, y + 0.13, 1.40, 1.66), _solid(-0.13, 0.13, y + 0.15, y + 0.43, 0.96, 1.13)]
    return m.piece("statue", solids, 0.56, 0.72, (), (Glow((0, y + 0.52, 1.44), 0.018, GREEN_LIGHT if green else FIRE_LIGHT, 122000),))


@cache
def notice_board() -> Piece:
    """Planks in a carved frame, and on them sheets of old paper, written on by hand, nailed down and sealed with wax."""
    m, rng = Maker(), np.random.default_rng(12)
    m.slab(DARK, -0.58, 0.58, -0.02, 0.004, 1.19, 1.99)
    for k, x in enumerate(np.linspace(-0.585, 0.585, 7)[:-1]):
        m.slab(real("old_planks_02", ("6a4a30", "5c4029", "745338")[k % 3], rough=0.85, wide=1.0, lay="grain"), x + 0.0012, x + 0.1938, 0.0, 0.0165 + 0.0015 * (k % 3), 1.19, 1.99, 0.002)
    frame = [(-0.032, -0.012), (-0.032, 0.026), (-0.028, 0.034), (-0.018, 0.036), (-0.012, 0.030), (0.0, 0.034), (0.014, 0.046), (0.024, 0.048), (0.032, 0.042), (0.036, 0.030), (0.036, -0.012)]
    m.add(OLD_OAK, edging([(-0.594, 1.19), (0.594, 1.19), (0.594, 1.985), (-0.594, 1.985)], [(-u, w) for u, w in frame][::-1], closed=True))
    top = np.vstack([(0.42, 2.012), pointed(0.40, 0.25, 14) + (0, 2.012), (-0.42, 2.012)])
    m.add(OLD_OAK, flat(top, 0.010, 0.016), *ribbed(np.column_stack([top[:, 0], np.full(len(top), 0.024), top[:, 1]]), (0, 1, 0), [(-0.016, -0.03), (-0.016, 0.004), (-0.008, 0.012), (0.006, 0.012), (0.014, 0.018), (0.022, 0.012), (0.022, -0.03)]))
    m.add(GOLD, *sign("moon", 0.080, 0.0275, (0, 2.12), 0.004))
    ink = paint("2b2019", rough=0.9)
    places = [(-0.40, 1.74, 0.13, 0.17), (-0.10, 1.80, 0.12, 0.12), (0.19, 1.72, 0.14, 0.18), (0.44, 1.80, 0.09, 0.13), (-0.42, 1.38, 0.11, 0.12), (-0.13, 1.44, 0.14, 0.19), (0.17, 1.36, 0.11, 0.11), (0.42, 1.42, 0.12, 0.17)]
    for k, (x, z, w, h) in enumerate(places):
        turn, a, b = rng.uniform(-0.09, 0.09), *rng.uniform(0.4, 1.0, 2)
        w, h = 0.93 * w, 0.93 * h
        xs, ragged = np.linspace(-w, w, 25), 0.0022 * fine.humps(np.column_stack([np.linspace(0, 1, 25), np.zeros((25, 2))]) + 3 * k, 0.06, k)

        def on(mesh):
            return moved(mesh, (x, 0.021, z), 0, turn)

        def curl(u, t):  # its lower corners have come loose
            return 0.001 + 0.030 * (a * np.clip(u / w - 0.45, 0, 1) ** 2 + b * np.clip(-u / w - 0.45, 0, 1) ** 2) * np.clip(2.4 * t - 1.4, 0, 1) ** 1.5 + 0.004 * t**3

        m.add(real(("Paper005", "Paper004", "Paper001")[k % 3], ("b8a279", "a98f68", "b3a583")[k % 3], rough=0.9), on(cloth(xs, h + ragged, -h - ragged[::-1], curl, 0.0008, 14)))
        words = []
        for big, lines, broad, tall, up in ((1.75, max(round((0.90 * h - 0.062) / 0.0088), 3), 1.10 * w, 0.90 * h, -0.20 * h), (2.5, 1, 0.084, 0.064, 0.80 * h))[: 1 + k % 2]:  # the text, and over some a heading
            v, f = _handwriting(k + 20 * lines, lines, broad, tall)
            v = v * big
            words.append(on((np.column_stack([v[:, 0], curl(v[:, 0], (h - up + v[:, 1]) / (2 * h)) + 0.0011, up - v[:, 1]]), f)))
        words += [] if k % 2 else [on(moved(each, (0, 0.0019, 0))) for each in sign(("star", "eye", "flame", "leaf")[k // 2], 0.018, 0.0, (0, 0.82 * h), 0.0002)]
        m.add(ink, join(*words))
        if k % 3 != 1:
            wax = bumpy((0.0125, 0.0045, 0.0125), (0.35 * w, 0.003, -0.80 * h), 0.16, k, 10, 18)
            m.add(SEAL, on(wax), on(moved(ring(0.0075, 0.0011, sides=24, around=6), (0.35 * w, 0.0068, -0.80 * h), 0, 0, UP)))
        for s in (1, -1) if w > 0.12 else (0,):
            m.add(IRON, on(moved(_nail(0.0042), (0.8 * s * w, 0.0012, 0.95 * h), 0, 0, -UP)))
    return m.piece("notice board", (), 1.26, 0.06)


@cache
def arcade_table(stone: Paint, top: Paint, runner: Paint, wide=1.20, deep=0.44, high=0.80, bays=3, spots=((-0.38, "small"), (0.0, "tiny"), (0.38, "small"))) -> Piece:
    """A table on little columns and pointed arches with a velvet cloth over it."""
    m, y, x0, x1, low = Maker(), deep, -wide / 2, wide / 2, high - 0.046
    m.add(top, cased(x0 + 0.030, x1 - 0.030, 0, y - 0.030, [(0.0, low), (0.010, low), (0.012, low + 0.006), (0.020, low + 0.012), (0.026, low + 0.015), (0.030, low + 0.021), (0.030, high - 0.005), (0.0265, high - 0.001), (0.024, high)]))
    m.add(stone, cased(x0 + 0.045, x1 - 0.045, 0, y - 0.045, [(0.020, 0.0), (0.020, 0.052), (0.014, 0.060), (0.014, 0.068), (0.004, 0.078), (0.0, 0.088), (0.0, 0.090)]))
    m.slab(replace_shade(stone, 0.72), x0 + 0.05, x1 - 0.05, 0.0, y - 0.15, 0.09, low)
    bay, spring, front = (wide - 0.11) / bays, high - 0.205, y - 0.048
    half = bay / 2 - 0.024
    rise = min(low - spring - 0.028, 1.25 * half)
    column = [(0.0, 0.090), (0.034, 0.090), (0.034, 0.102), (0.029, 0.108), (0.032, 0.118), (0.025, 0.126), (0.0205, 0.138), (0.0195, 0.3), (0.0195, spring - 0.075), (0.024, spring - 0.071), (0.024, spring - 0.064), (0.0200, spring - 0.060), (0.0225, spring - 0.040), (0.034, spring - 0.018), (0.034, spring - 0.014), (0.0, spring - 0.013)]
    for i in range(bays + 1):
        x = x0 + 0.055 + bay * i
        m.add(stone, moved(fine.lathe(column, 28), (x, y - 0.078, 0)), _slab(x - 0.036, x + 0.036, y - 0.114, y - 0.042, spring - 0.013, spring + 0.001, 0.003))
    curve = pointed(half, rise, 14)
    for i in range(bays):
        x = x0 + 0.055 + bay * (i + 0.5)
        line = np.vstack([(bay / 2 - 0.0006, 0), curve, (0.0006 - bay / 2, 0)]) + (x, spring)
        rows = [row for a, b in line for row in ((a, y - 0.108, b), (a, front, b), (a, front, low), (a, y - 0.108, low))]
        m.add(stone, outward(_skin(np.array(rows), len(line), 4)))
        m.add(stone, *ribbed(np.column_stack([curve[:, 0] + x, np.full(len(curve), front), curve[:, 1] + spring]), (0, 1, 0), [(-0.004, -0.02), (-0.004, 0.002), (0.002, 0.008), (0.008, 0.003), (0.012, 0.007), (0.017, 0.003), (0.018, -0.01)]))
        for s in (1, -1):  # a small carved circle in every corner between the arches
            m.add(stone, moved(ring(min(0.017, 0.12 * bay), 0.0032, sides=28, around=8), (x + s * (bay / 2 - 0.30 * half), front, low - 0.034), 0, 0, UP))

    def wave(x, z):
        """The front of the cloth, which bends over the edge and falls in soft folds."""
        t, over = np.clip((high - z) / 0.30, 0, 1), np.clip((z - high + 0.0085) / 0.012, 0, 1)
        return y + 0.0055 + (0.0045 * np.sin(26 * x + 0.6) + 0.0030 * np.sin(47 * x + 2 + 2 * t)) * t - 0.012 * (1 - np.sqrt(1 - over**2))

    def edge(x):
        return high - 0.30 + 0.09 * np.abs(x) / 0.20

    xs, share = np.linspace(-0.20, 0.20, 41), np.r_[0, 0.004, 0.009, 0.016, 0.026, 0.040, np.linspace(0.08, 1, 14)]
    rows = [np.column_stack([np.r_[xs, xs[::-1]], np.r_[wave(xs, z), wave(xs, z)[::-1] - 0.0035], np.r_[z, z[::-1] - 0.0030 * (t < 0.02)]]) for t in share[::-1] for z in [high + 0.0035 - (high + 0.0035 - edge(xs)) * t]]
    m.add(runner, _slab(-0.20, 0.20, 0.0, y - 0.0063, high, high + 0.0035), outward(_skin(np.vstack(rows), len(share), 82)))
    inner = 0.180
    m.add(THREAD, seam([(-inner, high - 0.012), (-inner, edge(inner) + 0.012), (0, edge(0) + 0.018), (inner, edge(inner) + 0.012), (inner, high - 0.012)], 0.012, wave, 0.0028), seam([(-inner + 0.018, high - 0.012), (-inner + 0.018, edge(inner) + 0.038), (0, edge(0) + 0.044), (inner - 0.018, edge(inner) + 0.038), (inner - 0.018, high - 0.012)], 0.004, wave, 0.0028))
    m.add(THREAD, *(_slab(s * x - w, s * x + w, 0.0, y - 0.004, high + 0.0030, high + 0.0044) for s in (1, -1) for x, w in ((inner, 0.006), (inner - 0.018, 0.002))))
    m.add(THREAD, *(sewn(each, wave) for each in sign("star", 0.058, 0.0, (0, high - 0.125), 0.0014)), *(tube([(x, float(wave(x, edge(x))), float(edge(x)) + 0.003), (x, float(wave(x, edge(x))), float(edge(x)) - 0.024)], [0.0020, 0.0013], 4) for x in np.linspace(-0.198, 0.198, 60)))
    return m.piece("table", [_solid(x0, x1, 0, y, 0, high)], wide, y, [Spot((x, y - EDGE, high), size) for x, size in spots])


@cache
def trunks(seed: int = 0) -> Piece:
    """What pupils bring along: a crate, a worn case on it, and a box for hats."""
    m = Maker()
    m.put(scan("wooden_crate_02", (1.03, 0.54, 0.43), turn=90 if seed % 2 else -90, tint=("4a392b", "3e3229", "544330", "44382d")[seed % 4]), (-0.01, 0.01, 0))
    m.put(scan("vintage_suitcase", (0.60, 0.281, 0.455), only=[f"vintage_suitcase_01_{part}" for part in ("bottom", "top", "handle", "clasp")], tint=("4c3022", "33382a", "452426", "2c363c")[seed % 4]), (-0.19, 0.05, 0.43 + 0.282), roll=-UP)
    for y0, y1, c in ((0.085, 0.276, "5b4530"), (0.279, 0.475, "6a5038")):  # boards on it, so that something can stand there
        m.slab(real("old_planks_02", c, rough=0.8, wide=1.0, lay="grain"), -0.455, 0.075, y0, y1, 0.711, 0.727, 0.0015)
    skin, r = real("Leather026", ("5a3a26", "3b4540", "4a3340", "54442c")[seed % 4], rough=0.6, wide=0.5), 0.148
    box = [(0.0, 0.0), (r - 0.004, 0.0), (r, 0.004), (r, 0.146), (r + 0.005, 0.146), (r + 0.0062, 0.149), (r + 0.0062, 0.181), (r + 0.004, 0.188), (r - 0.004, 0.193), (0.6 * r, 0.1965), (0.0, 0.1975)]
    m.add(skin, moved(fine.lathe(box, 72), (0.31, 0.29, 0.43)), high=False)
    belt = [(-r - 0.0035, 0.002), (-r - 0.0035, 0.144), (-r - 0.0095, 0.147), (-r - 0.0095, 0.182), (-r - 0.002, 0.1935), (-0.6 * r, 0.1995), (0, 0.2005), (0.6 * r, 0.1995), (r + 0.002, 0.1935), (r + 0.0095, 0.182), (r + 0.0095, 0.147), (r + 0.0035, 0.144), (r + 0.0035, 0.002)]
    strap = real("Leather030", "2e2018", rough=0.6, wide=0.3)
    m.add(strap, moved(outward(_skin(np.array([row for u, z in belt for row in ((u, -0.013, z), (u, 0.013, z), (0.984 * u, 0.013, z - 0.003), (0.984 * u, -0.013, z - 0.003))]), len(belt), 4)), (0.31, 0.29, 0.43), 1.1), high=False)
    m.add(strap, moved(tube([(-0.055, 0, 0.198), (-0.048, 0, 0.216), (-0.02, 0, 0.229), (0.02, 0, 0.229), (0.048, 0, 0.216), (0.055, 0, 0.198)], 0.0062, 10), (0.31, 0.29, 0.43), 1.1 + UP), high=False)
    m.add(BRASS, *(moved(ring(0.0165, 0.0021, sides=20, around=6), (0.31 + (r + 0.0115) * math.cos(1.1 + a), 0.29 + (r + 0.0115) * math.sin(1.1 + a), 0.43 + 0.105), 1.1 + a, UP) for a in (0, math.pi)), high=False)
    solids = [_solid(-0.53, 0.51, 0.01, 0.55, 0, 0.43), _solid(-0.49, 0.11, 0.05, 0.51, 0.43, 0.727), _solid(0.16, 0.46, 0.14, 0.44, 0.43, 0.63)]
    return m.piece("trunks", solids, 1.06, 0.56, (Spot((-0.19, 0.33, 0.727), "small"),))


@cache
def star_floor(light: Paint = real("Marble020", "a29a88", rough=0.42, wide=0.9, lay="grain"), dark: Paint = real("Marble016", "2c3038", rough=0.42, wide=0.9, lay="grain"), metal: Paint = BRASS, size: float = 1.0) -> Piece:
    """A star of inlaid marble in the floor, worn by many feet. Every ray has a light and a dark side, as if it were
    cut like a gem. Seen from the middle of the room."""
    m, rng, step = Maker(), np.random.default_rng(5), math.tau / 16
    warm, ground = real("marble_01", "6d5138", rough=0.45, wide=0.9, lay="grain"), real("Travertine009", "746a59", rough=0.5, wide=0.9, lay="grain")

    def tile(points, colour):
        """Stones of about the same height, a hair apart, each cut from another place."""
        p = np.asarray(points, dtype=float) * size
        inward = p.mean(axis=0) - p
        p = p + inward * 0.0016 / np.maximum(np.linalg.norm(inward, axis=1, keepdims=True), 1e-6)
        x, y = p.T
        p = p if np.sum(x * np.roll(y, -1) - y * np.roll(x, -1)) > 0 else p[::-1]
        m.add(replace_shade(colour, rng.uniform(0.86, 1.10)), prism(p, 0.0002, 0.0030 + rng.uniform(-0.0002, 0.0002)))

    def at(r, a):
        return np.array([r * math.cos(a), r * math.sin(a)])

    m.add(real("smooth_concrete_floor", "3a352d", rough=0.9), cylinder(0.995 * size, 0.0010, (0, 0, 0.0010), 96))  # the bed they lie in
    for k in range(32):  # slabs all around it
        a = k * math.tau / 32
        tile([at(r, a + u * math.tau / 32) for r, u in [(0.905, u) for u in np.linspace(0, 1, 5)] + [(0.985, u) for u in np.linspace(1, 0, 5)]], ground if k % 2 else dark)
    near, far, short = 0.33, 0.878, 0.63
    for k in range(16):
        a = k * step
        for side, big, small in ((1, light, warm), (-1, replace_shade(light, 0.45), replace_shade(warm, 0.55))):
            if k % 2 == 0:
                tile([(0, 0), at(far, a), at(near, a + side * step)], big)
                continue
            foot = 0.76 * at(near, a) + 0.24 * at(far, a + side * step)
            tile([at(near, a), at(short, a), foot], small)
            tile([foot, at(far, a + side * step), *(at(0.888, a + u * side * step) for u in np.linspace(0.96, 0, 6)), at(short, a)], dark)
    for r, w in ((0.994, 0.006), (0.895, 0.005)):
        m.add(metal, fine.lathe([((r - w) * size, 0.0005), ((r - w) * size, 0.0034), ((r + w) * size, 0.0034), ((r + w) * size, 0.0005)], 128))
    m.add(metal, cylinder(0.045 * size, 0.0017, (0, 0, 0.0018), 40))
    return m.piece("star")


@cache
def _hat(seed: int) -> Mesh:
    """A pointed hat of felt that has seen better days, standing on z = 0."""
    rng = np.random.default_rng([seed, 31])
    way, bend, a, b = rng.uniform(0, math.tau), rng.uniform(0.045, 0.085), *rng.uniform(0, math.tau, 2)
    t = np.linspace(0, 1, 30)
    lean = bend * np.clip(t - 0.35, 0, 1) ** 1.7 / 0.65**1.7
    rows = [(0.004 + 0.33 * u - 0.03 * max(u - 0.8, 0), s * math.cos(way), s * math.sin(way), 0.088 * (1 - u) ** 0.92 + 0.004, 0.088 * (1 - u) ** 0.92 + 0.004, 1.2 * min(max(5 * u - 0.5, 0), 1) * (1 - 0.6 * u)) for u, s in zip(t, lean)]
    cone = gown(rows, 4, seed, 0.13, 44, 26)
    v, f = fine.lathe([(0.080, 0.0), (0.110, -0.001), (0.147, 0.0), (0.1485, 0.0015), (0.147, 0.003), (0.110, 0.0030), (0.092, 0.005), (0.080, 0.010)], 72)
    angle, far = np.arctan2(v[:, 1], v[:, 0]), np.hypot(v[:, 0], v[:, 1]) / 0.148
    v = v + np.column_stack([0 * angle, 0 * angle, 0.012 * far**3 * (np.sin(2 * angle + a) + 0.6 * np.sin(3 * angle + b)) + 0.004])
    return join(cone, (v, f))


@cache
def pegs(seed: int = 0, wide: float = 1.5) -> Piece:
    """Robes on their pegs, and pointed hats on a board above them."""
    m = Maker()
    m.add(OLD_OAK, moulding([(-0.02, 1.620), (0.018, 1.622), (0.024, 1.630), (0.024, 1.642), (0.030, 1.648), (0.030, 1.712), (0.024, 1.718), (0.024, 1.730), (0.018, 1.738), (-0.02, 1.740)], -wide / 2, wide / 2))
    m.add(OLD_OAK, moulding([(-0.02, 1.846), (0.262, 1.846), (0.270, 1.851), (0.270, 1.862), (0.264, 1.868), (0.258, 1.870), (-0.02, 1.870)], -wide / 2, wide / 2))
    for x in (-wide / 2 + 0.08, 0, wide / 2 - 0.08):  # carved brackets
        a = np.linspace(0, UP, 12)
        line = np.vstack([(0.0, 1.742), (0.022, 1.742), np.column_stack([0.235 - 0.205 * np.cos(a), 1.752 + 0.080 * np.sin(a)]), (0.240, 1.846), (0.0, 1.846)])
        m.add(OLD_OAK, moulding(line, x - 0.013, x + 0.013))
    for i in range(4):
        x, k = -wide / 2 + wide / 4 * (i + 0.5), i + seed
        colour, thread, lining = ROBES[k % 4], (THREAD, THREAD_SILVER)[k % 2], replace_shade(ROBES[(k + 1) % 4], 0.6)

        def worn(mesh, seed, low):
            """Cloth with creases, and a hem that hangs unevenly."""
            v, f = np.array(mesh[0], dtype=float), mesh[1]
            v += fine.outward(v, f) * (0.0042 * fine.humps(v * (1, 1, 0.4), 0.07, seed) - 0.0045 * fine.folds(v * (1, 1, 0.3), 0.10, seed + 5, 0.10))[:, None]
            v[:, 2] += 0.014 * np.sin(9 * v[:, 0] + seed) * np.clip(1 - (v[:, 2] - low) / 0.30, 0, 1)
            return v, f

        rows = [(0.535, x, 0.092, 0.142, 0.068, 1.0), (0.80, x, 0.092, 0.138, 0.066, 1.0), (1.15, x, 0.090, 0.130, 0.058, 0.85), (1.38, x, 0.088, 0.132, 0.052, 0.6), (1.47, x, 0.086, 0.118, 0.048, 0.5), (1.53, x, 0.088, 0.086, 0.046, 0.5), (1.58, x, 0.086, 0.040, 0.038, 0.5), (1.625, x, 0.082, 0.022, 0.026, 0.3), (1.655, x, 0.078, 0.010, 0.012, 0.0)]
        body = worn(gown(rows, 9, 7 * k + 1, 0.22, 96, 30), k, 0.535)
        m.add(colour, body, high=False)
        m.add(colour, worn(gown([(1.330, x + 0.004, 0.128, 0.030, 0.010, 0.4), (1.37, x + 0.003, 0.128, 0.062, 0.022, 0.8), (1.45, x, 0.124, 0.084, 0.034, 0.8), (1.52, x, 0.116, 0.078, 0.038, 0.7), (1.58, x, 0.104, 0.048, 0.034, 0.6), (1.63, x, 0.092, 0.022, 0.022, 0.2)], 5, 7 * k + 5, 0.20, 44, 14), k + 9, 1.33), high=False)  # its hood
        front = body[0][: 96 * 30].reshape(30, 96, 3)
        for first, last, trim in ((22, 23, replace_shade(thread, 0.6)), (23, 25, lining), (25, 26, replace_shade(thread, 0.6))):  # it stands open a little, between two narrow borders
            strip = front[1:22, first : last + 1] + (0, 0.0012, 0)
            v, f = fine.net(np.concatenate([strip[:, :1] - (0, 0.004, 0), strip, strip[:, -1:] - (0, 0.004, 0)], axis=1))
            m.add(trim, (v, f if fine.outward(v, f)[:, 1].mean() > 0 else f[:, ::-1]), high=False)
        for s in (1, -1):
            sleeve = [(0.86, x + s * 0.133, 0.118, 0.052, 0.036, 1.0), (0.96, x + s * 0.135, 0.118, 0.047, 0.036, 1.0), (1.20, x + s * 0.133, 0.110, 0.037, 0.034, 0.8), (1.36, x + s * 0.124, 0.100, 0.034, 0.034, 0.6), (1.45, x + s * 0.106, 0.092, 0.029, 0.034, 0.4), (1.49, x + s * 0.088, 0.088, 0.018, 0.022, 0.2)]
            arm = worn(gown(sleeve, 4, 7 * k + 2 + s, 0.26, 32, 18), k + 2 + s, 0.86)
            m.add(colour, arm, high=False)
            cuff = arm[0][: 32 * 2].reshape(2, 32, 3)
            mid = cuff.mean(axis=1, keepdims=True)
            m.add(lining, fine.net(mid + (cuff - mid) * (1.022, 1.022, 1.0), True), high=False)
        m.add(OLD_OAK, moved(fine.lathe([(0.0, 0.0), (0.017, 0.0), (0.017, 0.008), (0.010, 0.014), (0.009, 0.060), (0.013, 0.074), (0.016, 0.086), (0.013, 0.096), (0.0, 0.099)], 20), (x, 0.028, 1.676), 0, 0, -UP + 0.12))
        at = (x, 0.140, 1.873)
        m.add((MIDNIGHT, VIOLET, WINE, TEAL)[k % 4], moved(_hat(k), at, k))
        m.add(thread, moved(fine.lathe([(0.0905, 0.010), (0.0925, 0.012), (0.0860, 0.032), (0.0835, 0.033)], 48), at, k))
    return m.piece("pegs", [_solid(-wide / 2, wide / 2, 0, 0.17, 0.52, 1.74)], wide, 0.27)


# ---------------------------------------------------------------- the hall for duels


def _dyed(name: str, colour: Paint, by: float = 1.0, faded: float = 0.0, **more) -> Paint:
    """A photograph in the colour of another paint, or a little lighter or darker, or faded by the years."""
    grey = (colour.red + colour.green + colour.blue) / 3
    return real(name, **more)._replace(**{k: min(1.0, by * ((1 - faded) * getattr(colour, k) + faded * grey)) for k in ("red", "green", "blue")})


# Rough wood that nobody has oiled for a century, benches and desks that generations have sat at, and what a figure is made of
ROUGH, WORN_TOP, WORN_OAK = real("rough_wood", "54432f", rough=0.88, wide=0.45), real("wood_table_worn", "6e5135", rough=0.62, wide=0.8), real("wood_table_worn", "4a3625", rough=0.74, wide=0.8)
SACK, SACK_DARK = real("hessian_230", "7d6e54", rough=1.0, bump=1.6), real("hessian_230", "5b4e3a", rough=1.0, bump=1.6)


@cache
def long_carpet(long: float = 5.5, wide: float = 1.28, colour: Paint = VIOLET, edge: Paint = VIOLET_DARK, across: bool = False) -> Piece:
    """It lies along y, seen from its middle, with the phases of the moon woven into it. It is worn where everybody walks, and does not lie quite flat."""
    if across:
        lying = long_carpet(long, wide, colour, edge)
        return Piece(lying.name, [Part(moved(mesh, yaw=UP), paint_) for mesh, paint_ in lying.model], [], 0, 0)
    m, x, y, rng = Maker(), wide / 2, long / 2, np.random.default_rng([round(100 * long), 19])
    wool = lambda dye, by: _dyed("Carpet012", dye, by, 0.32, rough=1.0, wide=0.8, bump=1.5)
    trodden = lambda p: 0.75 * np.exp(-((p[:, 0] / (0.45 * x)) ** 2)) + 0.65 * fine.humps(p * (1.3, 1, 0), 0.30, 9)

    def lying(mesh, lift=0.0):
        """Onto the floor, over small waves and between edges that are not quite straight."""
        v, f = np.array(mesh[0], dtype=float), mesh[1]
        flat = v * (1, 1, 0)
        v[:, 0] += 0.007 * fine.humps(flat * (0, 1, 0), 0.9, 3, 2) * v[:, 0] / x
        v[:, 2] = 0.0031 + lift + 0.0011 * fine.humps(flat * (0.6, 1, 1), 0.36, 5, 2)
        return v, f

    def figure(dye, at, outer, inner=None, lift=0.0005):
        """What is woven between two outlines, or around a middle. It has lost its wool in places."""
        p = np.asarray(outer, dtype=float)
        q = np.broadcast_to(p.mean(axis=0), p.shape) if inner is None else np.asarray(inner, dtype=float)
        v, f = fine.net(np.stack([np.column_stack([q + (p - q) * u + (0, at), 0 * p[:, 0]]) for u in np.linspace(0.02 if inner is None else 0, 1, 7)]))
        f = f if fine.outward(v, f)[:, 2].mean() > 0 else f[:, ::-1]
        m.put(art.in_tones(lying((v, f), lift), trodden, (0.20, 0.70, 1.12), [*(wool(dye, by) for by in (0.68, 0.55, 0.42)), wool(colour, 0.86)]))

    steps = np.array([0, 0.011, 0.050, 0.057, 0.073, 0.080])  # where the lines of its border are
    xs, ys = (np.unique(np.concatenate([steps - far, np.linspace(0.080 - far, far - 0.080, round(2 * far / 0.045)), far - steps]).round(5)) for far in (x, y))
    v, f = fine.net(np.stack([*np.meshgrid(xs, ys), np.zeros((len(ys), len(xs)))], axis=2))
    middle = v[f].mean(axis=1)
    lines = np.searchsorted(steps[1:], np.minimum(x - np.abs(middle[:, 0]), y - np.abs(middle[:, 1])))
    dark, gold = wool(edge, 0.9), wool(THREAD, 0.66)
    for part, tone in fine.shaded(lying((v, f)), lines, (wool(edge, 0.7), dark, gold, dark, gold, colour)):
        m.put(art.on_all_sides(part, tone) if tone is not colour else art.in_tones(part, trodden, (0.0, 0.42, 0.80), [wool(colour, by) for by in (0.62, 0.70, 0.80, 0.93)]))
    m.slab(edge, -x + 0.012, x - 0.012, -y + 0.004, y - 0.004, 0, 0.0008)
    closed = lambda *how: np.vstack([star(*how), star(*how)[:1]])
    for share, phase in ((-0.73, 0), (-0.44, -1), (0.0, 2), (0.44, 1), (0.73, 0)):
        at = share * y
        if phase == 2:
            figure(THREAD, at, circle(0.395, 72), circle(0.365, 72))
            figure(THREAD, at, closed(8, 0.33, 0.15))
            figure(colour, at, circle(0.078, 40), circle(0.062, 40), 0.0009)
        elif phase:
            figure(THREAD_SILVER, at, circle(0.24, 40, math.radians(45.1), math.radians(314.9)) * (-phase, 1), (circle(0.187, 40, math.radians(65.3), math.radians(294.7)) + (0.091, 0)) * (-phase, 1))
        else:
            figure(THREAD_SILVER, at, circle(0.155, 48), circle(0.135, 48))
            figure(THREAD_SILVER, at, closed(4, 0.11, 0.04))
    ends, t, fringe = np.linspace(-x + 0.006, x - 0.006, round(wide / 0.0075)), np.linspace(0, 1, 6), []
    for s in (1, -1):
        far, side, turn = 0.060 * rng.uniform(0.82, 1.08, (len(ends), 1)), rng.normal(0, 0.007, (len(ends), 1)), rng.uniform(0, math.tau, (len(ends), 1))
        fringe.append(np.stack([ends[:, None] + side * t + 0.0022 * np.sin(7 * t + turn), s * (y - 0.004 + far * t), 0.0022 + 0.0012 * np.sin(3 * t + turn) * (1 - t)], axis=2))
    m.add(gold, strands(np.concatenate(fringe), 0.0012, sides=5))
    return m.piece("carpet")


@cache
def dragon_spout() -> Piece:
    """The head of a dragon at a wall. Lava runs out of its mouth, down into a pool."""
    m, z = Maker(), 1.66
    m.put(art.roundel(0.56, STONE, IRON), (0, 0, z), high=True)
    m.put(art.dragon(), (0, 0, z), high=True)
    m.put(art.lava_fall(z + LAVA_DEEP - 0.018, (LAVA_HOT, LAVA_MID, LAVA, art.RIND)), (0, 0, z), high=False)
    solids = [_solid(-0.20, 0.20, 0, 0.72, z - 0.25, z + 0.22)]
    return m.piece("dragon", solids, 1.1, 0.8, (), (Glow((0, 0.60, 0.90), 0.10, LAVA_LIGHT, 7000),))  # between the lava and the wall, which gets no shadow of it


@cache
def lava_skin(wide: float, long: float, seed: int = 4) -> Piece:
    """A pool of lava, with a dark crust that has broken up, and what it lights up. Seen from its middle."""
    m = Maker()
    m.put(art.bound((-wide / 2, -long / 2), (wide / 2, long / 2), BRASS), high=False)
    m.put(art.lava_pool(wide, long, (wide / 2 - 0.36, 0.0), seed, (LAVA_HOT, LAVA_MID, LAVA), (art.RIND, art.DULL), art.PLATES), (0, 0, 0.016 - LAVA_DEEP), high=False)
    return m.piece("lava", (), 0, 0, (), [Glow((0, y, -0.06), 0.13, (1.0, 0.27, 0.045), 2300) for y in np.linspace(-long * 0.36, long * 0.36, 3)])


@cache
def dummy(colour: Paint = VIOLET) -> Piece:
    """A figure of sackcloth on a post, to practise spells on, with a hat, a shield and a wand."""
    m, y, rng = Maker(), 0.27, np.random.default_rng(33)
    m.add(ROUGH, _slab(-0.27, 0.27, y - 0.040, y + 0.040, 0, 0.056, 0.004), _slab(-0.038, 0.038, 0, 0.54, 0.005, 0.061, 0.004))
    m.add(ROUGH, tube([(0.003, y, 0.03), (-0.002, y + 0.002, 0.30), (0.002, y, 0.55), (0, y, 0.80)], [0.031, 0.029, 0.030, 0.028], 18), high=False)
    for s in (1, -1):
        m.add(ROUGH, beam((s * 0.185, y, 0.052), (s * 0.020, y, 0.335), 0.034, 0.040))
        m.add(IRON, *(moved(_nail(0.007), at, yaw, 0, -UP) for at, yaw in (((s * 0.160, y + 0.020, 0.092), 0), ((s * 0.040, y + 0.020, 0.300), 0))), moved(_nail(0.008), (s * 0.014, y + 0.018 * s, 0.061)))
    m.put(art.sack_figure(SACK, SACK_DARK, real("hessian_230", "6d2b26", rough=1.0, bump=1.6), real("hessian_230", "aaa081", rough=1.0, bump=1.6)), (0, y, 0))
    t = np.linspace(0, 1, 60)
    for z, r, turns in ((0.785, 0.053, 2.3), (1.258, 0.049, 2.6)):  # tied with cord
        m.add(CORD, tube(np.column_stack([r * np.cos(math.tau * turns * t), y + 0.92 * r * np.sin(math.tau * turns * t), z + 0.006 * turns * (t - 0.5)]), 0.0044, 8))
        m.add(CORD, tube([(0.010, y + r, z), (0.020, y + r + 0.010, z - 0.020), (0.024, y + r + 0.012, z - 0.055)], [0.0042, 0.0040, 0.0034], 7), tube([(0.004, y + r, z), (-0.006, y + r + 0.012, z - 0.016), (-0.012, y + r + 0.010, z - 0.042)], [0.0042, 0.0040, 0.0034], 7))
    for s in (1, -1):
        m.add(CORD, tube(np.column_stack([s * (0.342 + 0.005 * 2.2 * (t - 0.5)), y + 0.034 * np.cos(math.tau * 2.2 * t), 1.190 + 0.034 * np.sin(math.tau * 2.2 * t)]), 0.0040, 8))
        m.add(STRAW, art.tuft((s * 0.395, y, 1.190), (s, 0, 0), 60, 0.075, 0.22, rng))
        m.add(STRAW, art.tuft((s * 0.045, y + 0.012, 1.476), (s, 0.6, -0.9), 16, 0.055, 0.35, rng))
        m.add(real("Leather026", "221c18", rough=0.5), moved(fine.lathe([(0.0, 0.0), (0.0130, 0.0), (0.0132, 0.0022), (0.0112, 0.0038), (0.0080, 0.0026), (0.0, 0.0026)], 22), (s * 0.034, y + 0.0815, 1.405), -s * 0.35, 0, -UP))
        m.add(THREAD, *(tube([(s * 0.034 + a, y + 0.0862, 1.405 + b), (s * 0.034 - a, y + 0.0862, 1.405 - b)], 0.0010, 5) for a, b in ((0.0035, 0.0035), (0.0035, -0.0035))))
    m.add(STRAW, art.tuft((0, y, 0.722), (0, 0, -1), 90, 0.090, 0.30, rng), art.tuft((-0.105, y + 0.085, 0.945), (-0.5, 1, -0.25), 26, 0.055, 0.35, rng), high=False)
    mouth = np.column_stack([np.linspace(-0.040, 0.044, 9), y + 0.006 + 0.083 * np.sqrt(1 - (np.linspace(-0.040, 0.044, 9) / 0.088) ** 2 - 0.13), 1.350 - 0.010 * np.cos(np.linspace(-1.2, 1.3, 9))])
    m.add(CORD, tube(mouth, 0.0015, 6), *(tube([at + (-0.002, -0.001, 0.010), at + (0, 0.0022, 0), at + (0.002, -0.001, -0.010)], 0.0012, 5) for at in mouth[1:-1]))
    m.add(colour, moved(_hat(5), (0, y, 1.452), 2.2, 0.05, -0.06))
    m.add(replace_shade(THREAD, 0.8), moved(fine.lathe([(0.0905, 0.010), (0.0925, 0.012), (0.0860, 0.034), (0.0835, 0.035)], 48), (0, y, 1.452), 2.2, 0.05, -0.06))
    at, turn = (0.405, 1.170), np.linspace(-0.155, 0.155, 5)  # its shield: four boards in an iron rim
    for a, b in zip(turn, turn[1:]):
        xs = np.linspace(a + 0.0008, b - 0.0008, 7)
        line = np.vstack([np.column_stack([xs, np.sqrt(0.155**2 - np.minimum(np.abs(xs), 0.1549) ** 2)]), np.column_stack([xs[::-1], -np.sqrt(0.155**2 - np.minimum(np.abs(xs[::-1]), 0.1549) ** 2)])])
        m.add(real("peeling_wood_teal", "293d3b", rough=0.85, wide=0.5), flat(line + at, y + 0.053, 0.007))
    rim, boss = fine.lathe([(0.144, -0.002), (0.162, -0.002), (0.1635, 0.004), (0.1620, 0.0175), (0.1560, 0.0195), (0.1460, 0.0180), (0.1440, 0.0145)], 72), fine.lathe([(0.052, 0.0), (0.052, 0.0025), (0.045, 0.0040), (0.040, 0.0045), (0.036, 0.013), (0.025, 0.024), (0.010, 0.030), (0.0, 0.031)], 48)
    m.add(IRON, moved(rim, (at[0], y + 0.045, at[1]), 0, 0, -UP), moved(boss, (at[0], y + 0.060, at[1]), 0, 0, -UP))
    m.add(IRON, *(moved(_nail(0.0052), (at[0] + r * math.cos(a), y + d, at[1] + r * math.sin(a)), 0, 0, -UP) for r, d, n in ((0.153, 0.062, 14), (0.0465, 0.060, 6)) for a in (np.arange(n) + 0.5) * math.tau / n))
    m.add(real("brown_leather", "3b2818", rough=0.6), _slab(0.375, 0.412, y - 0.052, y - 0.049, 1.085, 1.255), *(_slab(0.375, 0.412, y - 0.050, y + 0.046, z - 0.0015, z + 0.0015) for z in (1.087, 1.253)))
    m.add(ROUGH, tube([(-0.36, y + 0.01, 1.185), (-0.405, y + 0.10, 1.215), (-0.424, y + 0.20, 1.250)], [0.0100, 0.0095, 0.0085], 10))  # a stick for a hand, and the wand tied to it
    m.add(WALNUT_DARK, tube(curve([(-0.409, y + 0.115, 1.232), (-0.425, y + 0.20, 1.262), (-0.436, y + 0.30, 1.290), (-0.446, y + 0.41, 1.318)], 14), np.linspace(0.0085, 0.0030, 14), 12))
    m.add(CORD, tube(np.column_stack([-0.4165 + 0.0145 * np.cos(math.tau * 5 * t), y + 0.150 + 0.030 * (t - 0.5), 1.241 + 0.018 * np.sin(math.tau * 5 * t) + 0.010 * (t - 0.5)]), 0.0022, 6))
    solids = [_solid(-0.27, 0.27, y - 0.04, y + 0.04, 0, 0.06), _solid(-0.04, 0.04, 0, 0.54, 0, 0.055), _solid(-0.03, 0.03, y - 0.03, y + 0.03, 0.05, 0.78), _solid(-0.17, 0.17, y - 0.12, y + 0.13, 0.76, 1.26), _solid(-0.43, 0.43, y - 0.03, y + 0.03, 1.15, 1.23), _solid(-0.10, 0.10, y - 0.10, y + 0.10, 1.26, 1.62), _solid(0.25, 0.56, y + 0.03, y + 0.08, 1.02, 1.33)]
    return m.piece("dummy", solids, 0.86, 0.54)


RUNE = paint("a98bf0", rough=0.3, glow=1.5)  # what shines in signs that are cut into stone


def _napped(mesh: Mesh, colour: Paint, seed: int = 5) -> Model:
    """Velvet, whose nap lies this way here and that way there."""
    return art.in_tones(mesh, lambda p: fine.humps(p * (1.6, 0.7, 0.7), 0.17, seed) + 0.25 * fine.humps(p, 0.03, seed + 4, 1), (-0.45, -0.10, 0.25), [_dyed("velour_velvet", colour, by, 0.28, rough=0.90, bump=1.7) for by in (0.93, 0.98, 1.03, 1.08)])


def _runner(m: Maker, half: float, d: float, h: float, long: float, point: float, colour: Paint, figure: str | None = None) -> None:
    """A cloth of damask, 4 mm thick, over a table that is d deep and h high, with seams and a fringe of gold. In front it hangs down by `long`, and by `point` more in its middle."""
    wave, low = lambda x, t: d + 0.004 + t * (0.004 + 0.007 * np.sin(17 * x + 1.0) + 0.004 * np.sin(31 * x)), lambda x: h - long - point * (1 - np.abs(x) / half)
    lay = lambda x, z: wave(x, np.clip((h - z) / (h - low(x)), 0, 1))
    xs = np.linspace(-half, half, 2 * round(42 * half) + 1)
    over = [np.column_stack([xs, np.full(len(xs), y), np.full(len(xs), z)]) for y, z in ((0.016, h - 0.03), (0.017, h - 0.004), (0.021, h + 0.0030), *((y, h + 0.0034) for y in np.linspace(0.05, d - 0.03, 14)), (d - 0.008, h + 0.0030), (d, h + 0.0005))]
    v, f = fine.net(np.stack([*over, *(np.column_stack([xs, wave(xs, t), h - 0.004 + (low(xs) - h + 0.004) * t]) for t in np.linspace(0, 1, 22))]))
    f = f if fine.outward(v, f)[9 * len(xs), 2] > 0 else f[:, ::-1]
    v = v + (0.0007 * fine.humps(v, 0.11, 7, 2) * (np.arange(len(v)) >= 4 * len(xs)))[:, None] * fine.outward(v, f)  # it lay folded in a chest for years
    long_way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(v.reshape(-1, len(xs), 3)[:, len(xs) // 2], axis=0), axis=1))])
    damask = _dyed("floral_jacquard", colour, 0.88, 0.28, rough=0.72, metal=0.0, wide=0.19, bump=1.6)
    m.put([Part(Skin(v, f, np.column_stack([v[:, 0], np.repeat(-long_way, len(xs))]) / wide_of(damask), fine.outward(v, f)), damask._replace(lay="own"))])
    m.add(_dyed("velour_velvet", colour, 0.5, 0.25), (v - 0.0030 * fine.outward(v, f), f[:, ::-1]))
    for s in (1, -1):  # its hem, folded over and sewn down
        m.put(art.on_all_sides(moved(fine.net(np.stack([np.column_stack([np.full(60, s * (half - far)), np.linspace(0.018, d - 0.006, 60), np.full(60, h + 0.0034 + high)]) for far, high in ((-0.0010, -0.0030), (-0.0010, 0.0006), (0.0, 0.0014), (0.013, 0.0014), (0.0145, 0.0001))])[::s]), (0, 0, 0)), _dyed("crepe_satin", THREAD, 0.80, rough=0.7, metal=0.1)))
    if figure:
        m.add(THREAD, *(sewn(each, lay, 0.0022) for each in sign(figure, 0.095, 0.0, (0, h - 0.200), 0.0014)), seam(circle(0.122, 60, at=(0, h - 0.200)), 0.005, lay, 0.0024))
    a = half - 0.020
    m.add(THREAD, seam([(-a, h - 0.012), (-a, low(a) + 0.028), (0, low(0) + 0.030), (a, low(a) + 0.028), (a, h - 0.012)], 0.013, lay, 0.0024))
    edge = np.linspace(0.002 - half, half - 0.002, round(340 * half))
    m.add(THREAD, strands(np.stack([np.stack([np.full(4, x), np.full(4, float(wave(x, 1.0))), low(x) + 0.003 - np.linspace(0, 0.034, 4)], axis=1) + 0.0015 * np.sin(np.arange(4)[:, None] * 1.3 + 9 * x) for x in edge]), 0.0012, sides=5))


def _wand(kind: int, long: float) -> list[tuple[Paint, Mesh]]:
    """One of seven that lie along x, with the thick end at the origin: turned, twisted, knotted, or crooked as it grew."""
    z, a = np.linspace(0, 1, 120)[:, None] * long, np.arange(18)[None] * math.tau / 18
    t, grip = z / long, z < 0.30 * long
    bump = lambda *some: sum(high * np.exp(-(((z - at) / wide) ** 2)) for at, wide, high in some)
    r = 0.0074 * (1 - t) ** 0.75 + 0.0017
    if kind in (0, 4):
        r = r + bump((0.004, 0.006, 0.0040), (0.022, 0.0025, 0.0022), (0.058, 0.026, 0.0024), (0.094, 0.0025, 0.0030), (0.102, 0.0022, 0.0022))
    elif kind == 1:
        r = r * (1 + 0.20 * np.cos(2 * a - 150 * z) * (1 - t) ** 0.6) + bump((0.0, 0.007, 0.0030), (0.105, 0.0035, 0.0030))
    elif kind == 2:
        r = r + bump(*((at, 0.009, 0.0042) for at in (0.004, 0.066, 0.122, 0.172, 0.215)), *((at + 0.030, 0.003, 0.0012) for at in (0.004, 0.066, 0.122))) + 0.0006 * np.cos(9 * a) * np.sin(700 * z) * grip
    elif kind == 5:
        r = (r + 0.0022 * grip) * (1 - 0.10 * np.abs(np.cos(4 * a)) * grip) + bump((0.0, 0.004, 0.0030), (0.30 * long, 0.0040, 0.0034))
    r = r * np.clip(np.minimum(z / 0.004, (long - z) / 0.003), 0, 1) ** 0.5
    way = np.concatenate([z, 0 * z, 0 * z], axis=1)
    crooked = (0.0075 if kind == 3 else 0.0008) * np.column_stack([fine.humps(way, 0.12, 5 + kind), fine.humps(way, 0.12, 25 + kind)])
    if kind == 3:
        r = r * (1 + 0.10 * fine.humps(np.stack([z + 0 * a, 0.02 * np.cos(a) + 0 * z, 0.02 * np.sin(a) + 0 * z], axis=2).reshape(-1, 3), 0.020, 7).reshape(120, 18))
    r = np.broadcast_to(r, (120, 18))
    v, f = fine.net(np.stack([r * np.cos(a) + crooked[:, :1], r * np.sin(a) + crooked[:, 1:], np.broadcast_to(z, r.shape)], axis=2), True)
    whole = moved((v, f), lean=UP)
    wood = (real("dark_wood", "5d3318", rough=0.42), real("dark_wood", "231812", rough=0.38), real("rough_wood", "8a6a40", rough=0.55), real("rough_wood", "4b3423", rough=0.7), real("dark_wood", "3d1a12", rough=0.35), real("dark_wood", "1c1614", rough=0.32), real("rough_wood", "6a4a2c", rough=0.6))[kind]
    found = [(wood, whole)]
    if kind == 4:  # with a grip of bone
        handle, rest = parted(whole, whole[0][:, 0] - 0.098)
        found = [(BONE, handle), (wood, rest)]
    if kind in (5, 6):
        found.append((SILVER if kind == 5 else BRASS, moved(fine.lathe([(0.0070, 0.0), (0.0098, 0.0), (0.0106, 0.0020), (0.0098, 0.0040), (0.0108, 0.0062), (0.0096, 0.0080), (0.0070, 0.0080)], 30), (0.300 * long - 0.004, 0, 0), 0, UP)))
    if kind == 6:  # bound with leather
        s = np.linspace(0, 1, 260)
        found.append((real("brown_leather", "3a2618", rough=0.6), tube(np.column_stack([0.012 + 0.076 * s, 0.0082 * np.cos(math.tau * 17 * s), 0.0082 * np.sin(math.tau * 17 * s)]), 0.0024, 6)))
    return found


def _besom(seed: int) -> list[tuple[Paint, Mesh]]:
    """Along z, with its twigs down: a stick as it grew, and birch twigs tied around it."""
    rng, t = np.random.default_rng([seed, 23]), np.linspace(0, 1, 40)
    stick = np.column_stack([np.zeros(40), np.zeros(40), np.linspace(-0.40, 0.57, 40)])
    stick[:, :2] += 0.007 * np.column_stack([fine.humps(stick, 0.30, seed), fine.humps(stick, 0.30, seed + 9)])
    count, s = 210, np.linspace(0, 1, 9)[None]
    a, out, long = rng.uniform(0, math.tau, (count, 1)), np.sqrt(rng.uniform(0.02, 1, (count, 1))), rng.uniform(0.25, 0.345, (count, 1))
    wide = np.interp(s, (0, 0.10, 0.22, 0.6, 1.0), (0.030, 0.019, 0.022, 0.050, 0.062)) * out + rng.normal(0, 0.006, (count, 1)) * s**2
    turn = a + rng.normal(0, 0.25, (count, 1)) * s
    twigs = np.stack([wide * np.cos(turn) + 0.004 * np.sin(9 * s + 7 * a), wide * np.sin(turn), -0.335 - long * s], axis=2)
    ties = [tube(np.column_stack([(0.0235 + b) * np.cos(math.tau * 4 * t), (0.0235 + b) * np.sin(math.tau * 4 * t), z + 0.013 * (t - 0.5)]), 0.0023, 6) for z, b in ((-0.360, 0.0), (-0.395, 0.0020))]
    return [(real("rough_wood", "5b432c", rough=0.7), tube(stick, 0.0115 + 0.0012 * np.sin(23 * t) - 0.002 * t, 14)), (real("bark_brown_02", "54402c", rough=0.95, wide=0.3), strands(twigs, 0.0017, sides=5)), (CORD, join(*ties))]


def _cushion(m: Maker, at, half, colour: Paint, trim: Paint, yaw: float = 0.0, seed: int = 0) -> None:
    """Of velvet, with a cord around it, a little flattened where somebody has sat on it. `at` is its middle."""
    v, f = cushion(*half, sides=60)
    v = np.column_stack([v[:, :2], v[:, 2] * (1 - 0.22 * (v[:, 2] > 0) * np.exp(-((v[:, 0] / (0.6 * half[0])) ** 2) - (v[:, 1] / (0.6 * half[1])) ** 2))])
    m.put(_napped(moved((v, f), at, yaw), colour, seed + 3))
    a = np.linspace(0, math.tau, 65)
    round_ = lambda c, far: np.sign(c) * np.abs(c) ** 0.28 * far
    m.add(trim, moved(tube(np.column_stack([round_(np.cos(a), half[0]), round_(np.sin(a), half[1]), 0 * a]), 0.0030, 8), at, yaw))


@cache
def wand_rack() -> Piece:
    """Seven wands on a board of velvet at the wall, between candles, and under it a chest with a cloth on it where one can lay them out."""
    m, rng, w, d, h = Maker(), np.random.default_rng(21), 1.10, 0.44, 0.82
    m.add(OLD_OAK, _slab(-w / 2 + 0.034, w / 2 - 0.034, 0, d - 0.046, 0.02, h - 0.034))
    m.add(WORN_OAK, moulded(w, d, h, 0.034), plinth(-w / 2 + 0.014, w / 2 - 0.014, d - 0.022, 0.085))
    m.put(_panels(-w / 2 + 0.012, w / 2 - 0.012, d - 0.044, 0.080, h - 0.170, 4))
    m.put(front(-w / 2 + 0.012, w / 2 - 0.012, d - 0.045, h - 0.170, h - 0.034, [(h - 0.160, h - 0.044, 3, None)], WORN_OAK, WORN_OAK, IRON, thick=0.021))
    for s in (1, -1):
        m.put(placed(_panels(-0.197, 0.197, 0, 0.080, h - 0.034, 1), (s * (w / 2 - 0.034), 0.197, 0), -s * UP))
    _runner(m, 0.43, d, h, 0.105, 0.0, WINE)
    outline = arch(0.50, 1.08, 1.70, 0.64, 18)
    m.add(OLD_OAK, flat(outline, -0.002, 0.010))
    m.put(_napped(flat(arch(0.462, 1.11, 1.70, 0.59, 18), 0.0085, 0.0015), MIDNIGHT))
    line = [(-0.046, 0.0), (-0.046, 0.007), (-0.040, 0.012), (-0.030, 0.013), (-0.024, 0.019), (-0.010, 0.022), (0.002, 0.021), (0.006, 0.015), (0.006, -0.020), (-0.046, -0.020)]
    m.add(WORN_OAK, *ribbed(np.column_stack([outline[:, 0], np.full(len(outline), 0.009), outline[:, 1]]), (0, 1, 0), line), moulding([(-0.010, 1.066), (0.040, 1.066), (0.046, 1.074), (0.044, 1.084), (0.034, 1.090), (0.031, 1.112), (0.022, 1.122), (0.009, 1.126), (-0.010, 1.126)], -0.512, 0.512))
    m.add(GOLD, *sign("eye", 0.100, 0.0115, (0, 2.055), 0.0022))
    for k in range(7):
        z, side, long = 1.175 + 0.112 * k, 1 if k % 2 else -1, 2 * rng.uniform(0.30, 0.36)
        x = side * rng.uniform(-0.03, 0.05)
        for colour, mesh in _wand(k, long):
            m.add(colour, moved(mesh, (x - side * long / 2, 0.047, z), 0 if side > 0 else math.pi))
        for u in (-0.29 * long, 0.27 * long):
            m.add(BRASS, tube(curve([(x + u, 0.008, z - 0.012), (x + u, 0.044, z - 0.0135), (x + u, 0.058, z - 0.009), (x + u, 0.062, z + 0.004)], 14), np.linspace(0.0027, 0.0020, 14), 8), moved(fine.lathe([(0.0, 0.0), (0.0085, 0.0), (0.0080, 0.0016), (0.0045, 0.0026), (0.0, 0.0028)], 22), (x + u, 0.0098, z - 0.012), 0, 0, -UP))
        m.add(BRASS, _slab(-0.034, 0.034, 0.0098, 0.0110, z - 0.0520, z - 0.0375, 0.0004), *(moved(_nail(0.0020), (s * 0.030, 0.0108, z - 0.0447), 0, 0, -UP) for s in (1, -1)))
        words = _handwriting(k + 40, 1, 0.075, 0.062)
        m.add(PEN_INK, moved((words[0] - (*(words[0].min(axis=0) + words[0].max(axis=0))[:2] / 2, 0), words[1]), (0, 0.0113, z - 0.0447), 0, 0, -UP))
    for s in (1, -1):
        wall_candles(m, s * 0.66, 1.62)
    spots = (Spot((-0.30, d - EDGE, h + 0.004), "medium"), Spot((0.30, d - EDGE, h + 0.004), "tiny"))
    return m.piece("wands", [_solid(-w / 2, w / 2, 0, d, 0, h + 0.004)], w, d, spots, tuple(Glow((s * 0.66, 0.20, 1.80), 0.045, CANDLE_LIGHT, 2800) for s in (1, -1)))


@cache
def stands(wide: float = 1.80) -> Piece:
    """Two benches of oak, one above the other, for those who watch, with the cushions of the four houses."""
    m, w, rng = Maker(), wide / 2, np.random.default_rng(12)
    for y0, y1, h in ((0.0, 0.42, 0.78), (0.42, 0.82, 0.42)):
        gap = y0 + 0.53 * (y1 - y0)
        m.add(WORN_TOP, *(_slab(-w - 0.018, w + 0.018, a, b, h - 0.034, h, 0.005) for a, b in ((y0 + 0.001, gap - 0.001), (gap + 0.001, y1 - 0.001))))
        m.add(WORN_OAK, moulding([(y1 - 0.045, h - 0.034), (y1 - 0.045, h - 0.062), (y1 - 0.026, h - 0.062), (y1 - 0.022, h - 0.056), (y1 - 0.020, h - 0.046), (y1 - 0.012, h - 0.040), (y1 - 0.010, h - 0.034)], -w - 0.002, w + 0.002))
    m.put(_panels(-w, w, 0.774, 0.040, 0.386, 5))
    m.put(_panels(-w, w, 0.374, 0.420, 0.746, 5, arches=False))
    m.add(WORN_OAK, plinth(-w + 0.002, w - 0.002, 0.796, 0.046, 0.012))
    for s in (1, -1):
        m.put([*placed(_panels(-0.387, 0.387, 0, 0.040, 0.386, 2, arches=False), (s * (w - 0.019), 0.387, 0), -s * UP), *placed(_panels(-0.187, 0.187, 0, 0.386, 0.746, 1, arches=False), (s * (w - 0.019), 0.187, 0), -s * UP)])
    colours = (VIOLET, TEAL, WINE, MIDNIGHT)
    for i in range(4):
        x = -w + wide / 4 * (i + 0.5)
        for y, h, colour in ((0.625, 0.42, colours[i]), (0.215, 0.78, colours[3 - i])):
            _cushion(m, (x + rng.uniform(-0.02, 0.02), y + rng.uniform(-0.012, 0.012), h + 0.0245), (0.185, 0.155, 0.0245), colour, THREAD, rng.uniform(-0.09, 0.09), 2 * i)
    return m.piece("stands", [_solid(-w - 0.02, w + 0.02, 0, 0.42, 0, 0.83), _solid(-w - 0.02, w + 0.02, 0.42, 0.82, 0, 0.47)], wide, 0.82)


@cache
def brazier(green: bool = True, strength: float = 14000.0) -> Piece:
    """A bowl of coals on three legs that a smith has bent out of flat iron."""
    m, y, rng = Maker(), 0.26, np.random.default_rng(14)
    bar = np.array([(-0.5, -0.88), (-0.36, -1.0), (0.36, -1.0), (0.5, -0.88), (0.5, 0.88), (0.36, 1.0), (-0.36, 1.0), (-0.5, 0.88)]) * (0.0095, 0.0115)
    leg = curve([(0.196, 0.036), (0.206, 0.045), (0.220, 0.041), (0.226, 0.024), (0.214, 0.0075), (0.190, 0.012), (0.158, 0.070), (0.112, 0.200), (0.080, 0.360), (0.068, 0.500), (0.078, 0.610), (0.118, 0.712), (0.164, 0.778), (0.190, 0.830), (0.205, 0.866), (0.219, 0.872), (0.226, 0.860), (0.220, 0.850)], 130)
    for a in np.arange(3) * math.tau / 3 + UP:
        way = np.array([math.cos(a), math.sin(a), 0.0])
        m.add(IRON, *ribbed(leg[:, :1] * way + leg[:, 1:] * (0, 0, 1) + (0, y, 0), (-way[1], way[0], 0), bar), high=False)
        m.add(IRON, *(moved(_nail(0.0075), way * r + (0, y, z), a, UP - tilt) for r, z, tilt in ((0.0735, 0.502, 0.0), (0.171, 0.779, -0.7))), high=False)
    m.add(IRON, moved(_hoop(0.063, 0.490, 0.024, 0.005), (0, y, 0)), high=False)
    line = curve([(0.030, 0.716), (0.085, 0.727), (0.132, 0.756), (0.165, 0.800), (0.1815, 0.845), (0.186, 0.861)], 22)
    pot = fine.lathe(np.vstack([[(0, 0.7155)], line, [(0.1935, 0.8625), (0.1985, 0.8690), (0.1960, 0.8765), (0.1885, 0.8785), (0.1825, 0.8735), (0.1795, 0.850), (0.160, 0.806), (0.125, 0.768), (0.0, 0.742)]]), 72)
    m.add(IRON, moved((pot[0] * np.where(np.arange(3) < 2, 1 + 0.010 * fine.humps(pot[0], 0.055, 4)[:, None], 1.0), pot[1]), (0, y, 0)), high=False)
    coal, ember = real("dark_rock", "17130f", rough=0.95, wide=0.35, lay="grain"), real("Lava004", "2fb866" if green else "ff4a14", glow=1.0, wide=0.22)
    v, f = fine.globe(4)
    for k in range(46):
        r, a = 0.150 * math.sqrt(rng.uniform(0, 1)), rng.uniform(0, math.tau)
        lump = v * (1 + 0.22 * fine.humps(v, 0.9, 3 * k, 2))[:, None] * rng.uniform(0.016, 0.032, 3)
        lump = moved((lump, f), (r * math.cos(a), y + r * math.sin(a), 0.846 + 0.030 * (1 - (r / 0.15) ** 2) + rng.uniform(-0.006, 0.006)), rng.uniform(0, 6), rng.uniform(-0.5, 0.5))
        m.put(art.in_tones(lump, lambda p: 0.9 * fine.humps(p, 0.030, k, 2) + 1.4 * (0.858 - p[:, 2]) / 0.02 - 0.2 + 1.0 * (1 - r / 0.15), (1.15,), (coal, ember)), high=False)
    m.put(fire(0.60, 0.30, 5, green, 1.3), (0, y, 0.862), high=False)
    return m.piece("fire bowl", [_solid(-0.15, 0.15, y - 0.15, y + 0.15, 0, 0.88)], 0.5, 0.5, (), (Glow((0, y, 1.55), 0.05, GREEN_LIGHT if green else FIRE_LIGHT, strength),))


@cache
def crossed() -> Piece:
    """An old shield with two besoms behind it."""
    m, z = Maker(), 1.80
    for s in (1, -1):
        for colour, mesh in _besom(3 + s):
            m.add(colour, moved(scaled(mesh, (1, 0.62, 1)), (0, 0.020 + 0.006 * s, z + 0.02), 0, s * 0.85))
    s, t = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 48))
    t_wide, half = curve([(0, 0.236), (0.15, 0.244), (0.38, 0.236), (0.60, 0.190), (0.80, 0.112), (0.93, 0.044), (1.0, 0.004)], 60).T
    wide = np.interp(t, t_wide, half)
    top = z + 0.24 + 0.050 * (1 - np.abs(s) ** 1.6)
    x, zz = s * wide, top * (1 - t) + (z - 0.33) * t
    bow = lambda s, t: 0.046 + 0.034 * (1 - s**2) * (1 - (1 - t) ** 5) * (1 - t**8)
    face = fine.net(np.stack([x, bow(s, t) + 0.0012 * fine.humps(np.stack([x, 0 * x, zz], axis=2).reshape(-1, 3), 0.09, 2).reshape(x.shape), zz], axis=2)[::-1])
    face = face if fine.outward(*face)[:, 1].mean() > 0 else (face[0], face[1][:, ::-1])
    m.add(real("peeling_wood_teal", "263a39", rough=0.8, wide=0.6), face)

    def lies(a, b):
        """How far out the shield is at a place."""
        s = a / 0.24
        for _ in range(4):
            high = z + 0.24 + 0.050 * (1 - np.abs(s) ** 1.6)
            t = (high - b) / (high - z + 0.33)
            s = np.clip(a / np.interp(t, t_wide, half), -1, 1)
        return bow(s, t)

    m.add(GOLD, *(sewn(each, lies, 0.0030) for each in sign("flame", 0.125, 0.0, (0, z + 0.005), 0.0014)))
    edge = np.vstack([np.column_stack([x[0], zz[0]]), np.column_stack([x[1:, -1], zz[1:, -1]]), np.column_stack([x[1:, 0], zz[1:, 0]])[::-1]])
    line = [(-0.018, -0.026), (-0.018, 0.0035), (-0.013, 0.0060), (0.004, 0.0072), (0.0085, 0.0045), (0.0095, -0.002), (0.0095, -0.026)]
    m.add(IRON, *ribbed(np.column_stack([edge[::-1, 0], np.full(len(edge), 0.046), edge[::-1, 1]]), (0, 1, 0), line))
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))])
    m.add(IRON, *(moved(_nail(0.0062), (np.interp(a, far, edge[:, 0]) * 0.975, 0.0525, z + (np.interp(a, far, edge[:, 1]) - z) * 0.975), 0, 0, -UP) for a in np.linspace(0, far[-1], 27)[:-1]))
    return m.piece("shield", (), 1.2, 0.1)


@cache
def perch() -> Piece:
    """A stand for a besom, which rests in the air above it: a turned foot, a bar with two forks of brass, and between them the ball of glass that holds it up there. The besom lies along x. Seen from its middle."""
    m = Maker()
    m.add(WORN_OAK, fine.lathe([(0.0, 0.0), (0.158, 0.0), (0.160, 0.004), (0.160, 0.013), (0.155, 0.018), (0.148, 0.020), (0.149, 0.026), (0.143, 0.032), (0.118, 0.040), (0.082, 0.050), (0.055, 0.062), (0.046, 0.068), (0.0, 0.068)], 80))
    stem = [(0.0, 0.066), (0.036, 0.066), (0.040, 0.072), (0.036, 0.079), (0.024, 0.085), (0.021, 0.095), (0.026, 0.120), (0.035, 0.165), (0.037, 0.195), (0.031, 0.225), (0.022, 0.245), (0.020, 0.252), (0.029, 0.257), (0.031, 0.264), (0.028, 0.271), (0.019, 0.276), (0.0175, 0.300), (0.019, 0.340), (0.024, 0.365), (0.031, 0.375), (0.033, 0.384), (0.029, 0.392), (0.026, 0.396), (0.0, 0.396)]
    m.add(WORN_OAK, fine.lathe(stem, 48))
    bar = [(0.0, -0.198), (0.012, -0.198), (0.019, -0.193), (0.021, -0.186), (0.019, -0.179), (0.013, -0.175), (0.0135, -0.160), (0.017, -0.120), (0.0185, -0.060), (0.0190, -0.030), (0.0225, -0.026), (0.0225, 0.0)]
    m.add(WORN_OAK, moved(fine.lathe([*bar, *((r, -a) for r, a in bar[-2::-1])], 40), (0, 0, 0.415), 0, UP))
    for s in (1, -1):
        fork = curve([(0, 0.064, 0.548), (0, 0.072, 0.540), (0, 0.070, 0.528), (0, 0.060, 0.524), (0, 0.056, 0.500), (0, 0.047, 0.465), (0, 0.020, 0.440), (0, 0, 0.436), (0, -0.020, 0.440), (0, -0.047, 0.465), (0, -0.056, 0.500), (0, -0.060, 0.524), (0, -0.070, 0.528), (0, -0.072, 0.540), (0, -0.064, 0.548)], 70)
        m.add(BRASS, moved(tube(fork, 0.0062 - 0.0022 * np.abs(np.linspace(-1, 1, 70)) ** 3, 12), (s * 0.17, 0, 0)), moved(_hoop(0.0145, -0.011, 0.022, 0.004), (s * 0.17, 0, 0.415), 0, UP))
        m.add(BRASS, moved(_nail(0.0055), (s * 0.17, 0, 0.440)))
    m.add(BRASS, fine.lathe([(0.0, 0.434), (0.017, 0.434), (0.0175, 0.437), (0.012, 0.441), (0.0155, 0.446), (0.0215, 0.451), (0.0225, 0.4545), (0.0205, 0.4550), (0.0, 0.447)], 40))
    orb(m, (0, 0, 0.4665), 0.0215)
    solids = [Box((0.12, 0.12, 0.03), (0, 0, 0.03)), Box((0.028, 0.028, 0.19), (0, 0, 0.24)), Box((0.19, 0.020, 0.020), (0, 0, 0.415)), *(Box((0.012, 0.062, 0.058), (s * 0.17, 0, 0.490)) for s in (1, -1))]
    return m.piece("perch", solids, 0.4, 0.34, (), (Glow((0, 0, 0.60), 0.035, TEAL_LIGHT, 5200),))


@cache
def rune_stone(high: float = 0.50) -> Piece:
    """A short column of old stone, over which something floats: light comes out of the signs that are cut into it. Seen from its middle."""
    m = Maker()
    m.put(art.rune_block(high, (_dyed("rock_surface", STONE, 1.08, rough=0.9), STONE, STONE_DARK), RUNE))
    return m.piece("rune stone", [*round_solids(0.165, 0, 0.06, turns=2), Box((0.10, 0.10, high / 2), (0, 0, high / 2)), *round_solids(0.142, high - 0.05, high, turns=2)], 0.34, 0.34, (), (Glow((0, 0, high + 0.10), 0.03, VIOLET_LIGHT, 7000),))


# ---------------------------------------------------------------- the hall whose floor is gone


SPARS = {of: [real("Ice001", c, rough=r, coat=k, glow=g, clear=q, wide=0.22) for c, (r, k, g, q) in zip(shades, ((0.45, 0.0, 0.05, 0.0), (0.12, 1.0, 0.16, 0.0), (0.05, 1.0, 0.22, 0.15)))]  # how crystals look: cloudy where they grew, deep and glassy at their points
         for of, shades in ((VIOLET_GLOW, ("a79fb8", "6d55a6", "432c8c")), (TEAL_GLOW, ("a0b5b1", "44908a", "186f6d")))}
TORN = real("worn_tile_floor", "5d6269", rough=0.6), real("rock_surface", "5b5f65", rough=0.9), real("rock_surface", "5a554d", rough=0.97, bump=1.4)  # the floor of the hall with the bridge, its stone, and what is under it


@cache
def abyss(low, high, seed: int, floating: bool = True, colours=(VIOLET_GLOW, TEAL_GLOW), light=VIOLET_LIGHT) -> Piece:
    """What is to be seen in a hole of the floor: crystals on its sides, two of which shine, and pieces of the floor that hang in the air.
    Seen from the middle of the room."""
    m, rng = Maker(), np.random.default_rng([seed, 13])
    m.put(art.bound(low, high, BRASS), high=False)
    m.put(art.rubble(tuple(low), tuple(high), seed, *TORN), (0, 0, -PIT_DEEP), high=False)
    (x0, y0), (x1, y1) = low, high
    around = 2 * (x1 - x0 + y1 - y0)
    count, lamps, hanging = round(around / 0.75), [], []
    for i in range(count):
        t = (i + rng.uniform(0.2, 0.8)) / count * around
        for a, b, way, length in ((x0, y0, 0, x1 - x0), (x1, y0, UP, y1 - y0), (x1, y1, 2 * UP, x1 - x0), (x0, y1, 3 * UP, y1 - y0)):
            if t < length:
                break
            t -= length
        along, into, lit = np.array([math.cos(way), math.sin(way), 0]), np.array([-math.sin(way), math.cos(way), 0]), i % math.ceil(count / 2) == 0
        at = (a, b, -rng.uniform(0.40, 0.62) if lit else -rng.uniform(0.32, 1.25)) + t * along
        size, colour = (rng.uniform(0.36, 0.42), colours[0]) if lit else (rng.uniform(0.22, 0.36), colours[rng.integers(len(colours))])
        m.put(art.in_tones(art.druse(rng, size, 17), lambda p: p[:, 2] / size + 0.10 * fine.humps(p, 0.05, i), (0.16, 0.48), SPARS[colour], sharp=True), at + 0.03 * into, way + UP, rng.uniform(0.7, 0.9), high=False)
        m.put(art.outcrop((0.21, 0.095, 0.17), i + 7 * seed, TORN[2]), at - 0.01 * into - (0, 0, 0.03), way, high=False)
        if lit:
            lamps.append(at + 0.34 * into + (0, 0, 0.10))
    for i in range(max(2, round((x1 - x0) * (y1 - y0) / 0.75)) if floating else 0):
        r = round(rng.uniform(0.11, 0.20), 2)
        places = rng.uniform((x0 + 0.22 + r, y0 + 0.22 + r, -0.75), (x1 - 0.22 - r, y1 - 0.22 - r, 0.02), (40, 3))
        place = places[np.minimum(np.linalg.norm(places[:, None] - np.array(lamps + hanging), axis=2).min(axis=1), 0.48).argmax()]  # one that has enough air around it
        hanging.append(place)
        m.put(art.torn_floor(r, i + 5 * seed, *TORN), place, rng.uniform(0, math.tau), *rng.uniform(-0.24, 0.24, 2), high=False)
        for k in range(5):  # and what has come off it
            a, far = rng.uniform(0, math.tau), r * rng.uniform(1.1, 1.7)
            m.put(art.stone(place + (far * math.cos(a), far * math.sin(a), -rng.uniform(0.05, 0.50)), rng.uniform(0.015, 0.050, 3), 3 * i + k, "57534c", light=True), high=False)
    return m.piece("abyss", (), 0, 0, (), [Glow(tuple(at), 0.05, light, 3200) for at in lamps])


@cache
def fallen(seed: int = 0) -> Piece:
    """What is left of the statue of a mage: the hem of its gown on a block, its head, and a drum of the column that fell on it."""
    m, rng = Maker(), np.random.default_rng([seed, 9])
    base = ((0.0, 0.0), (0.0, 0.052), (-0.006, 0.060), (-0.010, 0.074), (-0.020, 0.084), (-0.030, 0.088), (-0.032, 0.098), (-0.032, 0.246), (-0.026, 0.254), (-0.014, 0.262), (-0.008, 0.270), (-0.006, 0.292), (-0.010, 0.300))
    tones = tuple(_dyed("rock_surface", STONE, by, rough=0.93, wide=1.6, bump=1.3) for by in (1.12, 1.0, 0.80))
    m.put(art.old_block(0.26, base, tones, (((0.25, 0.26, 0.30), 0.075), ((-0.255, 0.255, 0.285), 0.030), ((0.10, 0.262, 0.29), 0.024), ((0.262, -0.06, 0.03), 0.040), ((-0.10, 0.268, 0.02), 0.034)), 3), (-0.36, 0.28, 0))
    mage = art.held(scan("gothic_statue", back=False), (-0.250, 0.024, -1), (0.232, 1, 0.490))
    deep = art.hollows(mage[0].mesh)
    mage = art.in_tones(mage[0].mesh, lambda p: 0.75 * deep(p) + 0.35 * fine.humps(p, 0.09, 6), (-0.06, 0.40), tones)
    for axis, side, at, seed in ((2, 1, 0.472, 3), (0, 1, 0.215, 5), (0, -1, -0.232, 6), (1, -1, 0.040, 8)):
        mage = art.broken_off(mage, axis, side, at, seed, STONE)
    m.put([Part(scaled(mesh, 0.9), colour) for mesh, colour in mage], (-0.347, 0.017, 0.298))
    z, a = np.linspace(-0.30, 0.30, 40)[:, None], np.arange(200)[None] * math.tau / 200
    r = 0.1560 * (1 - 0.085 * np.abs(np.cos(10 * a)) ** 0.45)
    flutes = np.stack([r * np.cos(a) + 0 * z, r * np.sin(a) + 0 * z, z + 0 * a], axis=2)
    v, f = fine.net(flutes, True)
    drum = art.broken_off(art.broken_off(art.on_all_sides((v * (1 + 0.012 * fine.humps(v, 0.09, 5))[:, None], f), STONE_LIGHT), 2, 1, 0.165, 7, STONE), 2, -1, -0.165, 12, STONE)
    m.put(placed(drum, lean=UP), (0.24, 0.24, 0.152), 0.35)
    head = art.broken_off(scan("marble_bust_01", back=False, tint="8a857a", rough=0.85), 2, -1, 0.262, 8, STONE)
    head = placed(placed(head, (0, 0, -0.39), 0.62), lean=UP - 0.10)
    m.put([Part(scaled(mesh, 1.10), colour) for mesh, colour in head], (0.36, 0.62, 0.103), 0.5)
    for i, (x, y, r) in enumerate(((0.02, 0.62, 0.075), (-0.24, 0.72, 0.055), (0.58, 0.40, 0.065), (0.10, 0.80, 0.045), (-0.05, 0.50, 0.034), (0.50, 0.17, 0.036), (0.16, 0.66, 0.026))):
        m.put(art.stone((x, y, 0.62 * r), (2 * r, 1.7 * r, 1.3 * r), i + 4, "7d796f", light=r < 0.05), high=False)
    for _ in range(46):  # chips
        x, y, r = rng.uniform(-0.12, 0.62), rng.uniform(0.40, 0.88), rng.uniform(0.003, 0.012)
        m.add(STONE_LIGHT, moved(bumpy((r, 0.8 * r, 0.55 * r), (0, 0, 0.35 * r), 0.35, int(rng.integers(99)), 4, 6), (x, y, 0), rng.uniform(0, 6)))
    solids = [_solid(-0.62, -0.10, 0.02, 0.54, 0, 0.30), _solid(-0.53, -0.19, 0.11, 0.45, 0.30, 0.76), Box((0.18, 0.15, 0.155), (0.24, 0.24, 0.155), 0.35), Box((0.14, 0.12, 0.11), (0.36, 0.62, 0.11), 0.5)]
    return m.piece("ruin", solids, 1.25, 0.8)


@cache
def candle_tree(count: int = 9) -> Piece:
    """A tall stand of brass with three rows of arms, as they stand beside an altar. Its candles have burnt down more or less, and wax hangs from their pans."""
    m, y, rng = Maker(), 0.25, np.random.default_rng(17)
    foot = [(0.0, 0.010), (0.140, 0.010), (0.146, 0.013), (0.148, 0.019), (0.144, 0.024), (0.134, 0.027), (0.131, 0.034), (0.122, 0.040), (0.095, 0.048), (0.066, 0.062), (0.046, 0.084), (0.036, 0.108), (0.034, 0.118), (0.042, 0.124), (0.045, 0.131), (0.042, 0.138), (0.028, 0.144), (0.021, 0.152), (0.0, 0.152)]
    knop = lambda z, r: [(0.0145, z - 0.030), (0.017, z - 0.026), (0.015, z - 0.021), (0.62 * r, z - 0.014), (r, z - 0.004), (r, z + 0.004), (0.62 * r, z + 0.014), (0.015, z + 0.021), (0.017, z + 0.026), (0.0145, z + 0.030)]
    stem = [(0.0, 0.148), (0.020, 0.150), (0.0145, 0.165), (0.0150, 0.30), *knop(0.40, 0.034), (0.0140, 0.62), *knop(0.70, 0.028), (0.0135, 0.86), *(p for k in range(3) for p in knop(0.925 + 0.18 * k, 0.027)), (0.0125, 1.36), (0.013, 1.384), (0.0, 1.386)]
    foot = join(moved(fine.lathe(foot, 80), (0, y, 0)), *(moved(ellipsoid((0.024, 0.017, 0.0125), rings=10, sides=18), (0.128 * math.cos(a), y + 0.128 * math.sin(a), 0.0115), a) for a in np.arange(3) * math.tau / 3 + 0.5))
    brass = [moved(fine.lathe(stem, 32), (0, y, 0))]
    tarnished = lambda mesh: art.in_tones(mesh, lambda p: 0.8 * fine.humps(p, 0.085, 4) + 0.35 * fine.humps(p, 0.018, 8, 2), (-0.32, 0.30), (art.BRONZE[0], BRASS, art.BRONZE[1]))
    pan = fine.lathe([(0.0, -0.008), (0.0050, -0.008), (0.0085, -0.004), (0.0110, 0.0), (0.0230, 0.0015), (0.0285, 0.0065), (0.0278, 0.0080), (0.0225, 0.0034), (0.0125, 0.0024), (0.0125, 0.0165), (0.0138, 0.0180), (0.0118, 0.0185), (0.0112, 0.0030), (0.0, 0.0030)], 40)
    drop = lambda r: tube([(r, 0, 0.004), (r + 0.0015, 0, -0.004), (r + 0.0010, 0, -0.016), (r + 0.0005, 0, -0.021)], [0.0022, 0.0030, 0.0024, 0.0008], 8)
    for k in range(3):
        z, r = 0.98 + 0.18 * k, 0.24 - 0.06 * k
        for a in np.arange(4) * UP + 0.4 * k:
            arm = curve([(0.010, 0, -0.056), (0.25 * r, 0, -0.030), (0.52 * r, 0, -0.062), (0.80 * r, 0, -0.072), (0.98 * r, 0, -0.040), (r, 0, -0.006)], 44)
            t = np.linspace(0, 1, 30)
            curl = np.column_stack([0.60 * r + (0.024 - 0.020 * t) * np.cos(5.6 * t + 2.0), 0 * t, -0.036 + (0.024 - 0.020 * t) * np.sin(5.6 * t + 2.0)])
            brass += [moved(mesh, (0, y, z), a) for mesh in (tube(arm, np.interp(np.linspace(0, 1, 44), (0, 0.5, 1), (0.0062, 0.0052, 0.0044)), 10), tube(curl, 0.0040 - 0.0018 * t, 8), moved(pan, (r, 0, 0)))]
            if rng.random() < 0.6:
                m.add(WAX, moved(moved(drop(0.0272), yaw=rng.uniform(0, math.tau)), (r * math.cos(a), y + r * math.sin(a), z)))
            m.candle(r * math.cos(a), y + r * math.sin(a), z + 0.003, rng.uniform(0.062, 0.108), 0.0108)
    m.put(tarnished(foot), high=False)
    m.put(tarnished(join(*brass, moved(scaled(pan, (1.25, 1.25, 1.25)), (0, y, 1.394)))))
    m.candle(0, y, 1.398, 0.125, 0.0135)
    return m.piece("candles", [_solid(-0.13, 0.13, y - 0.13, y + 0.13, 0, 0.05), _solid(-0.02, 0.02, y - 0.02, y + 0.02, 0.05, 1.40), _solid(-0.22, 0.22, y - 0.22, y + 0.22, 0.95, 1.40)], 0.5, 0.5, (), (Glow((0, y, 1.72), 0.05, CANDLE_LIGHT, 11000),))


@cache
def bowl_stand(high: float = 0.80, stone: Paint = STONE_LIGHT) -> Piece:
    """A baluster of stone with a shallow bowl of bronze on it, that is flat inside. Seen from its middle."""
    m, r = Maker(), 0.165
    m.add(STONE_DARK, cased(-0.17, 0.17, -0.17, 0.17, [(-0.003, 0.0), (0.0, 0.004), (0.0, 0.034), (-0.004, 0.040), (-0.012, 0.043), (-0.016, 0.050), (-0.026, 0.056), (-0.030, 0.060)], True))
    line = [(0.0, 0.058), (0.122, 0.058), (0.130, 0.064), (0.132, 0.074), (0.126, 0.084), (0.108, 0.090), (0.092, 0.100), (0.085, 0.112), (0.088, 0.118), (0.098, 0.122), (0.100, 0.130), (0.094, 0.137), (0.080, 0.141), (0.062, 0.160), (0.056, 0.185)]
    belly = [(0.060, 0.215), (0.074, 0.280), (0.083, 0.340), (0.080, 0.400), (0.066, 0.480), (0.053, 0.560), (0.049, high - 0.190), (0.050, high - 0.168), (0.062, high - 0.160), (0.066, high - 0.151), (0.062, high - 0.142), (0.054, high - 0.136), (0.060, high - 0.122), (0.078, high - 0.112), (0.082, high - 0.104), (0.0, high - 0.104)]
    v, f = fine.lathe(np.vstack([line, curve([line[-1], *belly[:7]], 40)[1:], belly[7:]]), 88)
    a, waist = np.arctan2(v[:, 1], v[:, 0]), np.clip(np.minimum(v[:, 2] - 0.20, high - 0.21 - v[:, 2]) / 0.05, 0, 1)
    v = v * np.column_stack([*(1 - 0.045 * waist * (1 - np.abs(np.cos(8 * a)) ** 0.5) + 0.006 * fine.humps(v, 0.05, 6),) * 2, np.ones(len(v))])
    m.put(art.on_all_sides((v, f), stone), high=False)
    bowl = [(0.0, high - 0.108), (0.050, high - 0.108), (0.062, high - 0.104), (0.066, high - 0.098), (0.090, high - 0.092), (0.122, high - 0.074), (0.147, high - 0.046), (0.160, high - 0.014), (r - 0.001, high + 0.006), (r + 0.003, high + 0.012), (r + 0.004, high + 0.018), (r, high + 0.0215), (r - 0.007, high + 0.0205), (r - 0.0125, high + 0.012), (r - 0.017, high + 0.0030), (r - 0.021, high + 0.0006), (0.0, high + 0.0004)]
    v, f = fine.lathe(bowl, 96)
    outside = v[:, 2] < high - 0.005
    v[:, :2] *= 1 + 0.010 * (outside * fine.humps(v, 0.030, 4))[:, None]
    m.put(art.in_tones((v, f), lambda p: 0.8 * fine.humps(p, 0.05, 9) + 0.7 * (p[:, 2] < high - 0.06) + 0.5 * (np.hypot(p[:, 0], p[:, 1]) > r - 0.022) * (p[:, 2] < high + 0.004), (0.45, 1.25), (art.BRONZE[1], art.BRONZE[2], art.BRONZE[3])), high=False)
    lines = [(np.vstack([star(8, a, b), star(8, a, b)[:1]]) for a, b in ((0.082, 0.030), (0.092, 0.036))), *((circle(a, 72), circle(b, 72)) for a, b in ((0.098, 0.101), (0.128, 0.1295), (0.134, 0.1355)))]
    m.add(GOLD, *(moved(band(*line, -0.0004, 0.0004), (0, 0, high + 0.0008), 0, 0, UP) for line in lines), high=False)
    rim = [Box((0.007, 0.065, 0.016), ((r - 0.004) * math.cos(a), (r - 0.004) * math.sin(a), high + 0.004), a) for a in np.arange(8) * math.pi / 4]
    solids = [Box((0.17, 0.17, 0.03), (0, 0, 0.03)), Box((0.065, 0.065, high / 2 - 0.02), (0, 0, high / 2 - 0.02)), *round_solids(r, high - 0.05, high, turns=2), *rim]
    return m.piece("bowl", solids, 0.34, 0.34, (Spot((0, 0, high), "small"),))


# ---------------------------------------------------------------- the classroom


CHALK, CHALK_BLUE, CHALK_ROSE = (real("plastered_wall", c, rough=1.0, wide=0.3) for c in ("aeada2", "7c969f", "a27f7c"))
BOARD = [real("SurfaceImperfections003", c, rough=0.90, wide=0.95) for c in ("1c1e1f", "212425", "272a2b")]  # slate, and the dust that no cloth takes away
BREWS = [paint(c, rough=0.16, coat=1.0) for c in ("1f2f1a", "152f2e", "231a2e", "3f260f")]  # what pupils have cooked
PARCHMENT, OLD_PAGE, PAGE_EDGES = real("Paper004", "a08a62", rough=0.9), real("Paper001", "b7aa8c", rough=0.9), real("Paper001", "94866a", rough=0.95)
PEN_INK, PEWTER = paint("231d1a", rough=0.85), real("Metal038", "55565a", rough=0.5)


def wall_candles(m: Maker, x: float, z: float, y: float = 0.0) -> None:
    """Two candles on a bracket of forged iron at a wall, or at whatever stands out of it to y. Their feet are at z."""
    leaf = np.array([(0, -0.150), (0.012, -0.130), (0.020, -0.100), (0.013, -0.070), (0.017, -0.030), (0.017, 0.030), (0.013, 0.060), (0.021, 0.088), (0.010, 0.110), (0, 0.135)])
    m.add(IRON, flat(np.vstack([leaf, leaf[-2:0:-1] * (-1, 1)]) + (x, z - 0.03), y - 0.010, 0.0035), *(moved(_nail(0.006), (x, y - 0.007, z - 0.03 + up), 0, 0, -UP) for up in (-0.085, 0.080)))
    for s in (1, -1):
        way = curve([(0, -0.006, -0.075), (0.030 * s, 0.040, -0.092), (0.070 * s, 0.085, -0.082), (0.100 * s, 0.112, -0.045), (0.105 * s, 0.118, -0.004)], 30)
        turn = np.linspace(0, 4.4, 26)
        curl = np.column_stack([s * (0.052 + (0.017 - 0.0028 * turn) * np.sin(turn)), 0.062 + 0.6 * (0.017 - 0.0028 * turn) * np.sin(turn), -0.066 + (0.017 - 0.0028 * turn) * (np.cos(turn) - 1) + 0.004])
        at = (x + 0.105 * s, y + 0.118, z)
        m.add(IRON, tube(way + (x, y, z), np.interp(np.linspace(0, 1, 30), (0, 0.5, 1), (0.0062, 0.0050, 0.0042)), 10), tube(curl + (x, y, z), np.linspace(0.0042, 0.0022, 26), 8))
        m.add(IRON, moved(fine.lathe([(0.0, -0.006), (0.007, -0.006), (0.012, -0.001), (0.030, 0.001), (0.036, 0.007), (0.0355, 0.0085), (0.0295, 0.0035), (0.0135, 0.0020), (0.0140, 0.018), (0.0125, 0.018), (0.0120, 0.0020), (0.0, 0.0020)], 40), at))
        m.candle(*at, (0.105, 0.078)[s > 0], 0.0105)


@cache
def blackboard(wide: float = 2.10) -> Piece:
    """Slate in an oak frame, full of what was explained in the last lesson, with candles on both sides of it."""
    m, w, z0, z1, y = Maker(), wide / 2, 1.06, 2.20, 0.0262
    m.put(art.slate_board(-w, w, z0, z1, 0.026, BOARD), high=True)
    m.slab(OLD_OAK, -w, w, -0.015, 0.020, z0, z1)
    line = [(-0.052, -0.02), (-0.052, 0.034), (-0.046, 0.041), (-0.034, 0.044), (-0.022, 0.042), (-0.014, 0.047), (-0.004, 0.049), (0.003, 0.045), (0.006, 0.037), (0.014, 0.034), (0.016, 0.026)]
    m.add(WORN_OAK, *mitred(line, -w, w, z0, z1, 0.0))
    m.add(WORN_OAK, moulding([(-0.01, z0 - 0.052), (0.092, z0 - 0.052), (0.098, z0 - 0.046), (0.098, z0 - 0.030), (0.092, z0 - 0.027), (0.086, z0 - 0.034), (0.052, z0 - 0.034), (0.046, z0 - 0.028), (-0.01, z0 - 0.028)], -w - 0.02, w + 0.02))
    for x in (-0.72 * w, 0, 0.72 * w):  # brackets under the ledge
        a = np.linspace(0, UP, 10)
        m.add(WORN_OAK, moulding(np.vstack([(-0.01, z0 - 0.052), np.column_stack([0.080 - 0.066 * np.sin(a), z0 - 0.052 - 0.070 * (1 - np.cos(a))]), (-0.01, z0 - 0.124)]), x - 0.012, x + 0.012))
    m.add(WORN_OAK, flat(np.vstack([pointed(0.34, 0.21, 14) + (0, z1 + 0.050)]), 0.002, 0.012))
    arch_ = pointed(0.325, 0.20, 16) + (0, z1 + 0.052)
    m.add(WORN_OAK, *ribbed(np.column_stack([arch_[:, 0], np.full(len(arch_), 0.013), arch_[:, 1]]), (0, 1, 0), [(-0.016, -0.004), (-0.016, 0.004), (-0.008, 0.012), (0.004, 0.016), (0.012, 0.010), (0.020, 0.018), (0.028, 0.012), (0.028, -0.018), (-0.016, -0.018)]))
    m.add(GOLD, *sign("eye", 0.082, 0.0155, (0, z1 + 0.120), 0.0035))
    rng, chalks = np.random.default_rng(4), {CHALK: [], CHALK_BLUE: [], CHALK_ROSE: []}
    for i, share in enumerate((-0.86, -0.67, -0.48, -0.29, -0.10)):  # the moon in a month
        at = np.array((share * w, z1 - 0.17))
        chalks[CHALK].append(circle(0.060, 40, 0.3 * i, 0.3 * i + 6.5, at))
        for k in range(17):  # and its shadow, hatched
            h = -0.055 + 0.110 * (k + 0.5) / 17
            half = math.sqrt(0.057**2 - h**2)
            a, b = {0: (0, 0), 1: (-half, half - 1.15 * half), 2: (-half, half), 3: (0.15 * half, half), 4: (0, 0)}[i]
            if b > a:
                chalks[CHALK].append(np.array([(a, h - 0.004), (b, h + 0.006)]) + at)
        chalks[CHALK].append(np.array([(-0.012, -0.085), (0.0, -0.105), (0.013, -0.084)]) + at)
    t = np.linspace(0, 1, 90)  # how the wand has to move
    spin = np.column_stack([-0.62 * w + 0.30 * t * np.cos(1.0 + 9.5 * t), 1.47 + 0.27 * t * np.sin(1.0 + 9.5 * t)])
    chalks[CHALK_BLUE] += [spin, spin[-1] + np.array([(-0.045, -0.004), (0, 0), (-0.016, 0.044)]), spin[-1] + np.array([(-0.040, 0.002), (0.002, -0.002), (-0.010, 0.040)])]
    middle = np.array((0.02 * w, 1.42))
    points = [middle + 0.255 * np.array((math.cos(UP + 3 * k * math.tau / 7), math.sin(UP + 3 * k * math.tau / 7))) for k in range(8)]
    chalks[CHALK] += [circle(0.255, 90, 0.4, 0.4 + 6.42, middle), circle(0.296, 90, 2.0, 2.0 + 6.35, middle), *(np.array([a, b]) for a, b in zip(points, points[1:]))]
    chalks[CHALK_ROSE] += [circle(0.016, 14, at=p) for p in points[:-1]] + [circle(0.009, 9, at=p) for p in points[:-1]] + [circle(0.066, 26, at=middle)]
    for k in range(7):  # the signs of the seven planets, more or less
        a = UP + (k + 0.5) * math.tau / 7
        p = middle + 0.276 * np.array((math.cos(a), math.sin(a)))
        chalks[CHALK].append(p + 0.012 * np.array([((-1, -1), (1, 1), (0, 0), (-1, 1), (1, -1)), ((0, -1), (0, 1), (-0.8, 0.2), (0.8, 0.2)), ((-1, 0), (0, 1), (1, 0), (0, -1), (-1, 0)), ((-0.6, 1), (-0.6, -1), (0.8, -0.2), (-0.6, 0.3))][k % 4]))
    flask = np.array([(-0.045, 0.30), (-0.045, 0.16), (-0.150, -0.10), (-0.120, -0.16), (0.120, -0.16), (0.150, -0.10), (0.045, 0.16), (0.045, 0.30)]) + (0.52 * w, 1.52)
    chalks[CHALK] += [curve(flask, 60), np.array([(-0.060, 0.300), (0.062, 0.302)]) + (0.52 * w, 1.52)]
    chalks[CHALK_BLUE] += [curve(np.array([(-0.105, 0.0), (-0.05, 0.015), (0.0, -0.005), (0.05, 0.015), (0.105, 0.0)]) + (0.52 * w, 1.52), 24), *(circle(r, 14, at=(0.52 * w + a, 1.52 + b)) for a, b, r in ((0.02, 0.05, 0.014), (-0.02, 0.10, 0.010), (0.01, 0.36, 0.016), (0.05, 0.42, 0.011)))]
    chalks[CHALK_BLUE] += [np.array([(-0.095 + 0.02 * k, -0.02 - 0.012 * (k % 3)), (-0.060 + 0.02 * k, -0.02 - 0.012 * (k % 3))]) + (0.52 * w, 1.50) for k in range(8)]
    words = []
    for (v, _), size, x, z in ((_handwriting(8, 9, 0.062, 0.165), 5.6, 0.875, 1.62), (_handwriting(5, 3, 0.085, 0.100), 4.2, 0.58, 1.200), (_handwriting(9, 2, 0.090, 0.090), 4.6, -0.66, 1.215)):  # and what it says in words
        for a, _, b, _ in (np.asarray(v).reshape(-1, 4, 3)[:, :, :2] * (size, -size) + (x, z))[:, [0, 3, 1, 2]]:
            joined = words and len(words[-1]) < 60 and np.linalg.norm(words[-1][-1] - a) < 0.0035
            words[-1:] = [np.vstack([words[-1], b])] if joined else [*words[-1:], np.array([a, b])]
    m.add(CHALK, art.chalked(words, 0.0040, 15, y + 0.0004, 0.0013), high=True)
    for number, (colour, lines) in enumerate(chalks.items()):
        m.add(colour, art.chalked(lines, 0.0058, 11 + number, y + 0.0004), high=True)
    stick = fine.lathe([(0.0, 0.0), (0.0042, 0.0), (0.0052, 0.0012), (0.0055, 0.062), (0.0048, 0.0635), (0.0, 0.0635)], 16)
    for x, a, long, colour in ((-0.70, 0.15, 1.0, CHALK), (-0.56, -0.5, 0.5, CHALK), (0.62, 0.1, 0.75, CHALK), (0.75, 0.6, 0.6, CHALK_ROSE), (0.31, -0.2, 0.35, CHALK_BLUE)):
        m.add(colour, moved(scaled(stick, (1, 1, long)), (x, 0.070, z0 - 0.0285), a, UP))
    m.add(CHALK, *(moved(ellipsoid((r, 0.7 * r, 0.0016), rings=6, sides=14), (x, 0.068, z0 - 0.0338)) for x, r in ((-0.63, 0.030), (0.66, 0.024), (0.20, 0.022))))  # dust on the ledge
    m.add(real("Fabric028", "6b6a60", rough=1.0), cushion(0.066, 0.023, 0.016, (0.22, 0.066, z0 - 0.019)))
    m.add(WORN_OAK, _slab(0.156, 0.284, 0.044, 0.088, z0 - 0.006, z0 + 0.008, 0.004))
    for s in (1, -1):
        wall_candles(m, s * (w + 0.21), 1.82)
    return m.piece("blackboard", (), wide, 0.1, (), tuple(Glow((s * (w + 0.21), 0.20, 2.00), 0.045, CANDLE_LIGHT, 3800) for s in (1, -1)))


def _open_book(at, wide=0.30, long=0.22, yaw=0.0, skin: Paint = WINE, lean=0.0, thick=0.022) -> list[tuple[Paint, Mesh]]:
    """Seen from above, its lines along x, for a reader at its -y side."""
    found, high = [], lambda u: 0.004 + thick * np.sin(np.pi * (0.12 + 0.80 * np.clip(np.abs(u), 0, 1))) ** 0.8
    u, v = np.linspace(0, 1, 18), np.linspace(-1, 1, 9)
    seed = round(100 * wide + 1000 * abs(at[0]))
    pages, edges = [], []
    for s in (1, -1):
        grid = np.stack([np.broadcast_to(s * u * wide / 2, (9, 18)), np.broadcast_to(v[:, None] * long / 2, (9, 18)), high(u) + 0.0006 * np.sin(9 * u + 3 * v[:, None] + seed)], axis=2)
        pages.append(fine.net(grid if s > 0 else grid[::-1]))
        loose = np.stack([s * u * (wide / 2 - 0.004) * (0.985 - 0.03 * u), np.zeros(18), high(u) + 0.0035 * np.sin(np.pi * u) + 0.006 * u**3], axis=1)  # a leaf that does not lie down
        leaf = loose[None] + v[:, None, None] * np.array([0.002 * s, long / 2 - 0.0015, 0.0])
        pages += [fine.net(leaf if s > 0 else leaf[::-1]), fine.net(leaf[::-1] if s > 0 else leaf)]
        for end in (1, -1):
            wall_ = np.stack([np.column_stack([s * u * wide / 2, np.full(18, end * long / 2), z]) for z in (np.full(18, 0.003), high(u))])
            edges.append(fine.net(wall_ if s * end < 0 else wall_[:, ::-1]))
        side = np.stack([np.column_stack([np.full(9, s * wide / 2), v * long / 2, np.full(9, z)]) for z in (0.003, float(high(1.0)))])
        edges.append(fine.net(side if s > 0 else side[:, ::-1]))
        (p, f), size = _handwriting(seed % 7 + 3 * (s > 0), min(max(7, round(long / 0.018)), 15), wide / 2 * 0.98, long), 1.0
        q = np.column_stack([-p[:, 0] + s * wide / 4, -p[:, 1], 0 * p[:, 0]]) * size
        q[:, 2] = high(q[:, 0] / (wide / 2)) + 0.0012 + 0.0006 * np.sin(9 * np.abs(q[:, 0]) / (wide / 2) + 6 * q[:, 1] / long + seed)
        q[:, 2] += 0.0035 * np.sin(np.pi * np.abs(q[:, 0]) / (wide / 2)) + 0.006 * (np.abs(q[:, 0]) / (wide / 2)) ** 3
        found.append((PEN_INK, (q, f)))
    found += [(OLD_PAGE, join(*pages)), (PAGE_EDGES, join(*edges))]
    found.append((skin, join(*(_slab(min(a, b), max(a, b), -long / 2 - 0.007, long / 2 + 0.007, 0.0, 0.0034, 0.0012) for a, b in ((0.004, wide / 2 + 0.008), (-0.004, -wide / 2 - 0.008))), _slab(-0.006, 0.006, -long / 2 - 0.007, long / 2 + 0.007, 0.0, 0.0020))))
    ribbon = curve([(0.004, long / 2 - 0.004, 0.0085 + 0.3 * thick), (0.012, 0.1 * long, 0.0075 + 0.55 * thick), (0.006, -0.35 * long, 0.0070 + 0.45 * thick), (0.010, -long / 2 - 0.004, 0.006 + 0.3 * thick), (0.016, -long / 2 - 0.022, 0.0012)], 26)
    band_ = fine.net(np.stack([ribbon - (0.003, 0, 0), ribbon + (0.003, 0, 0)], axis=1))
    found.append((WINE, join(band_, (band_[0], band_[1][:, ::-1]))))
    return [(colour, moved(mesh, at, yaw, 0, lean)) for colour, mesh in found]


def _stirred(fluid: Paint, r: float, z: float, seed: int) -> list[tuple[Paint, Mesh]]:
    """The top of something that was cooked and stirred, r wide: scum that still turns in it, and froth, most of it at the rim."""
    rng, froth = np.random.default_rng([seed, 27]), []

    def scum(p):
        far = np.hypot(p[:, 0], p[:, 1]) / r
        a = np.arctan2(p[:, 1], p[:, 0]) + 3.0 * far
        return fine.humps(np.column_stack([far * np.cos(a), 1.8 * far * np.sin(a), 0 * a]), 0.6, seed % 11, 2) + 4.5 * np.clip(far - 0.82, 0, 1)

    for _ in range(46):
        a, b = rng.uniform(0, math.tau), r * rng.uniform(0.014, 0.050)
        far = (0.985 * r - b) * (1 - 0.55 * rng.random() ** 3)
        froth.append(moved(ellipsoid((b, b, 0.62 * b), rings=6, sides=12), (far * math.cos(a), far * math.sin(a), z)))
    tone = lambda by, faded, **more: _dyed("SurfaceImperfections015", fluid, min(by, 0.6 / max(fluid[:3])), faded, wide=0.25, **more)
    return [*((colour, mesh) for mesh, colour in art.in_tones(rippled(r, z, seed % 7, 0.0009), scum, (0.25, 0.60), (fluid, tone(1.35, 0.25, rough=0.25, coat=0.6), tone(1.8, 0.35, rough=0.45)))), (tone(2.2, 0.4, rough=0.12, coat=1.0), join(*froth))]


def _small_cauldron(at, size=0.085, fluid: Paint = POTION) -> list[tuple[Paint, Mesh]]:
    """Of cast iron, on three feet, with two ears and a ring in each. Its fluid stands a little below the rim."""
    x, y, z = at
    out = np.array([(0.02, 0.20), (0.35, 0.20), (0.68, 0.31), (0.92, 0.55), (1.00, 0.85), (0.96, 1.10), (0.88, 1.27), (0.87, 1.33), (0.95, 1.42), (0.985, 1.47), (0.975, 1.51), (0.93, 1.52), (0.885, 1.49), (0.83, 1.38), (0.82, 1.25)]) * size
    pot = fine.lathe(curve(out, 46), 56)
    v = pot[0] * (1 + 0.010 * fine.humps(pot[0] / size, 0.35, 3))[:, None] * (1, 1, 0) + pot[0] * (0, 0, 1)
    seams = [moved(tube([(1.012 * size * r, 0, h * size) for r, h in ((0.40, 0.205), (0.68, 0.31), (0.92, 0.55), (1.0, 0.85), (0.96, 1.10), (0.88, 1.27))], 0.012 * size, 6), yaw=a) for a in (0.3, 0.3 + math.pi)]
    legs = [moved(tube([(0.52 * size, 0, 0.34 * size), (0.66 * size, 0, 0.16 * size), (0.72 * size, 0, 0.05 * size), (0.76 * size, 0, 0.0)], [0.13 * size, 0.095 * size, 0.080 * size, 0.095 * size], 10), yaw=a) for a in np.arange(3) * math.tau / 3 + 0.5]
    ears = []
    for a in (0.0, math.pi):
        ears += [moved(join(tube(curve([(0.86 * size, -0.13 * size, 1.30 * size), (1.06 * size, -0.10 * size, 1.31 * size), (1.12 * size, 0, 1.31 * size), (1.06 * size, 0.10 * size, 1.31 * size), (0.86 * size, 0.13 * size, 1.30 * size)], 16), 0.045 * size, 8), moved(ring(0.17 * size, 0.026 * size, sides=26, around=8), (1.13 * size, 0, 1.15 * size), 0, 0, UP)), yaw=a)]
    seed = round(1e3 * abs(x + y))
    inside = _stirred(fluid, 0.86 * size, 1.42 * size, seed) if fluid.coat else [(fluid, rippled(0.86 * size, 1.42 * size, seed % 7, 0.0009))]
    return [(colour, moved(mesh, at)) for colour, mesh in [(IRON, join((v, pot[1]), *seams, *legs, *ears)), *inside]]


def _quill(at, colour: Paint = LINEN) -> list[tuple[Paint, Mesh]]:
    """In an inkwell of pewter."""
    well = fine.lathe([(0.0, 0.0), (0.0215, 0.0), (0.0225, 0.0015), (0.0220, 0.0045), (0.0190, 0.0070), (0.0185, 0.0190), (0.0205, 0.0225), (0.0200, 0.0245), (0.0120, 0.0275), (0.0085, 0.0280), (0.0082, 0.0350), (0.0095, 0.0362), (0.0078, 0.0366), (0.0064, 0.0350), (0.0062, 0.0200), (0.0, 0.0200)], 44)
    shaft, vane = art.feather(0.215, round(1e3 * abs(at[0])) % 5)
    turn = 0.6 + 2.0 * (round(1e3 * abs(at[0])) % 3)
    return [(PEWTER, moved(well, at)), (BONE, moved(shaft, np.add(at, (-0.004, 0, 0.012)), turn, 0.34)), (_dyed("Paper001", colour, 0.85, rough=0.95), moved(vane, np.add(at, (-0.004, 0, 0.012)), turn, 0.34))]


def _panels(x0, x1, y, z0, z1, count: int, wood: Paint | None = None, arches: bool = True) -> Model:
    """A front of oak: a frame of boards, and in it panels, each with a pointed arch carved into it. y is its back, and it is 20 mm thick."""
    wood, stile = wood or WORN_OAK, 0.050
    boards = [_slab(x0, x1, y, y + 0.020, z0, z0 + 0.055), _slab(x0, x1, y, y + 0.020, z1 - 0.045, z1)]
    wide = (x1 - x0 - stile) / count
    boards += [_slab(x0 + k * wide, x0 + k * wide + stile, y, y + 0.020, z0 + 0.055, z1 - 0.045) for k in range(count + 1)]
    fields, carved_ = [], []
    for k in range(count):
        a, b, low, top = x0 + k * wide + stile, x0 + (k + 1) * wide, z0 + 0.055, z1 - 0.045
        fields += [_slab(a - 0.004, b + 0.004, y + 0.002, y + 0.009, low - 0.004, top + 0.004), *mitred([(0.0, 0.0), (0.0, -0.002), (0.004, -0.004), (0.008, -0.010), (0.011, -0.011)], a, b, low, top, y + 0.020)]
        if arches:
            half, foot = 0.5 * (b - a) - 0.036, low + 0.022
            rise = min(0.62 * half, 0.45 * (top - low))
            p = arch(half, foot, top - 0.030 - rise, rise, 9)
            carved_ += ribbed(np.column_stack([p[:, 0] + (a + b) / 2, np.full(len(p), y + 0.009), p[:, 1]]), (0, 1, 0), [(-0.004, -0.001), (-0.004, 0.003), (0.0, 0.0065), (0.006, 0.0075), (0.011, 0.0045), (0.013, -0.001)])
    return [Part(join(*boards), wood), Part(join(*fields, *carved_), wood)]


def _sheet(x, y, z, turn: float, seed: int, wide=0.15, high=0.20) -> Model:
    """A piece of parchment with writing on it. It was rolled up, and its ends still remember that."""
    u, t = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 22), indexing="ij")
    ragged = 1 + 0.018 * np.sin(23 * t + seed) * (np.abs(u) > 0.9)
    rise = lambda b: 0.0008 + 0.020 * np.clip(np.abs(b) - 0.55, 0, 1) ** 2 * (1.6 if seed % 2 else 1.0) * (b > 0) + 0.010 * np.clip(np.abs(b) - 0.6, 0, 1) ** 2
    v, f = fine.net(np.stack([u * wide / 2 * ragged, t * high / 2, rise(t)], axis=2))
    f = f if fine.outward(v, f)[:, 2].mean() > 0 else f[:, ::-1]
    p, g = _handwriting(seed + 20, max(6, round(high / 0.017)), wide, high)
    ink = np.column_stack([p[:, 0], p[:, 1], rise(2 * p[:, 1] / high) + 0.0005])
    return placed([Part(join((v, f), (v - (0, 0, 0.0004), f[:, ::-1])), PARCHMENT), Part((ink, g), PEN_INK)], (x, y, z), turn)


def _carved_in(rng, y0, y1) -> list[tuple]:
    """What pupils have cut into a desk with their knives: letters, stars and strokes, each as lines from place to place."""
    star_ = [(math.cos(UP + 2 * k * math.tau / 5), math.sin(UP + 2 * k * math.tau / 5)) for k in range(6)]
    signs = [list(zip(star_, star_[1:])), [((-1, -1), (-1, 1)), ((-1, 1), (0, -0.4)), ((0, -0.4), (1, 1)), ((1, 1), (1, -1))], [((-0.6, 1), (-0.6, -1)), ((-0.6, 1), (0.6, 0.4)), ((0.6, 0.4), (-0.6, 0)), ((-0.6, 0), (0.7, -1))],
             [((0, 1), (-0.8, -1)), ((0, 1), (0.8, -1)), ((-0.45, -0.2), (0.45, -0.2))], [((k * 0.5 - 1, 1), (k * 0.5 - 1.05, -1)) for k in range(4)] + [((-1.4, -0.7), (0.9, 0.8))]]
    return [([(np.multiply(a, size), np.multiply(b, size)) for a, b in signs[rng.integers(5)]], x, rng.uniform(y0 + 0.05, y1 - 0.05), rng.uniform(-0.6, 0.6)) for x, size in zip(rng.uniform(-0.46, 0.46, 6), rng.uniform(0.010, 0.022, 6))]


@cache
def school_desk(seed: int = 0) -> Piece:
    """A desk for two with the bench behind it, of oak that generations of pupils have worn and carved into."""
    m, w, h, y0, y1, rng = Maker(), 1.04, 0.74, 0.42, 0.90, np.random.default_rng([seed, 71])
    gap = (y0 + y1) / 2 + 0.03 * (seed % 3 - 1)
    m.add(WORN_TOP, _slab(-w / 2, w / 2, y0, gap - 0.0006, h - 0.034, h, 0.005), _slab(-w / 2, w / 2, gap + 0.0006, y1, h - 0.034, h, 0.005))
    m.add(WORN_TOP, _slab(-w / 2, w / 2, 0.020, 0.270, 0.411, 0.445, 0.006))
    m.put(_panels(-w / 2 + 0.072, w / 2 - 0.072, y1 - 0.047, 0.262, h - 0.034, 3))
    for x in (-w / 2 + 0.05, w / 2 - 0.05):  # the ends, sawn out of thick boards, on a foot that joins them to the bench
        half, mid = (y1 - y0) / 2 - 0.03, (y0 + y1) / 2
        side = [(half, 0.058), (half, 0.095), (half - 0.012, 0.120), (half - 0.026, 0.160), (half - 0.028, 0.32), (half - 0.028, 0.50), (half - 0.018, 0.575), (half - 0.004, 0.610), (half, 0.640), (half, h - 0.034)]
        m.add(WORN_OAK, sawn([(mid + a, z) for a, z in side] + [(mid - a, z) for a, z in side[::-1]], x - 0.019, x + 0.019, 0.003))
        short = [(0.092, 0.058), (0.092, 0.085), (0.070, 0.125), (0.064, 0.24), (0.070, 0.345), (0.090, 0.380), (0.090, 0.411)]
        m.add(WORN_OAK, sawn([(0.140 + a, z) for a, z in short] + [(0.140 - a, z) for a, z in short[::-1]], x - 0.018, x + 0.018, 0.003))
        foot = [(0.004, 0.0), (0.110, 0.0), (0.125, 0.010), (y1 - 0.130, 0.010), (y1 - 0.115, 0.0), (y1 - 0.010, 0.0), (y1 - 0.010, 0.030), (y1 - 0.030, 0.050), (y1 - 0.055, 0.058), (0.045, 0.058), (0.018, 0.050), (0.004, 0.030)]
        m.add(WORN_OAK, sawn(foot, x - 0.029, x + 0.029, 0.004))
        s = math.copysign(1, x)
        for yy, z in ((y0 + 0.10, h), (y1 - 0.10, h), (0.09, 0.445), (0.20, 0.445)):  # wooden pegs that hold the boards
            m.add(WORN_OAK, cylinder(0.0065, 0.0008, (x + 0.002, yy, z + 0.0002), 14))
        m.add(IRON, *(moved(_nail(0.0055), (x + s * 0.018, yy, 0.60), 0, s * UP) for yy in (y1 - 0.055, y1 - 0.075)))
    side = 1 if seed % 2 else -1
    things = _small_cauldron((side * 0.36, y0 + 0.12, h), 0.076, BREWS[seed % 4])
    things += _open_book((-side * 0.30, y0 + 0.14, h), 0.29, 0.205, 0.12 * side, BOOKS[seed % 7], thick=0.015)
    things += _quill((side * 0.06, y0 + 0.08, h), (LINEN, real("Fabric022", "3c4a55"), LINEN, real("Fabric022", "4d3a2a"))[seed % 4])
    for colour, mesh in things:
        m.add(colour, mesh)
    m.put(_sheet(side * 0.10, y0 + 0.235, h, math.pi + 0.3 * side + 0.1 * seed, seed, 0.15, 0.20))
    if seed % 3 == 0:
        m.put(_sheet(-side * 0.02, y0 + 0.350, h, math.pi - 0.5 * side, seed + 4, 0.11, 0.16))
    a, blots = np.arange(30) * math.tau / 30, []
    for x, y, r in zip(rng.uniform(-0.45, 0.45, 13), rng.uniform(y0 + 0.02, y1 - 0.03, 13), 0.0012 + 0.0085 * rng.uniform(0, 1, 13) ** 2.5):
        blots.append(np.column_stack([np.cos(a), np.sin(a)]) * (r * (1 + sum(high * np.sin(k * a + rng.uniform(0, 6)) for k, high in ((2, 0.16), (3, 0.09), (5, 0.06)))))[:, None] + (x, y))
    m.add(PEN_INK, tiled(blots, depth=h + 0.0003, lying=True))
    cuts = [moved(_lines(*np.array(some, dtype=float).transpose(1, 0, 2), 0.0016), (x, y, h + 0.0003), a) for some, x, y, a in _carved_in(rng, y0, y1)]
    m.add(real("dark_wood", "1f1610", rough=0.95), *cuts)
    solids = [_solid(-w / 2, w / 2, y0, y1, h - 0.035, h), _solid(-w / 2 + 0.03, w / 2 - 0.03, y1 - 0.045, y1 - 0.025, 0.26, h - 0.035), _solid(-w / 2, w / 2, 0.02, 0.27, 0.41, 0.445)]
    solids += [_solid(x - 0.02, x + 0.02, a, b, 0, c) for x in (-w / 2 + 0.05, w / 2 - 0.05) for a, b, c in ((0.05, 0.23, 0.41), (y0 + 0.03, y1 - 0.03, h - 0.035))]
    solids += [_solid(side * 0.36 - 0.075, side * 0.36 + 0.075, y0 + 0.045, y0 + 0.195, h, h + 0.12), _solid(-side * 0.30 - 0.16, -side * 0.30 + 0.16, y0 + 0.03, y0 + 0.25, h, h + 0.022), _solid(side * 0.06 - 0.02, side * 0.06 + 0.02, y0 + 0.06, y0 + 0.10, h, h + 0.036)]
    return m.piece("desk", solids, w, y1, (Spot((-side * 0.10, y1 - EDGE, h), "small"), Spot((side * 0.33, y1 - EDGE, h), "tiny")))


def _closed_book(wide: float, long: float, thick: float, skin: Paint, number: int = 3) -> Model:
    """A bound book that lies on z = 0, `wide` along x, with its back towards y."""
    left, right = SPINES[number % len(SPINES)]
    half = (right - left) / 1.26
    flat_ = placed(list(volume(number, round(wide, 3), round(long, 3), skin, number % 2 == 0)), (-wide / 2, long / 2, half), 0, UP)
    return [Part(scaled(mesh, np.array([1.0, 1.0, thick / 2 / half])), colour) for mesh, colour in flat_]


@cache
def masters_desk() -> Piece:
    """What the teacher stands behind: two pedestals with carved fronts, a top with a moulded edge, and a cloth over it."""
    m, w, d, h = Maker(), 1.50, 0.64, 0.80
    m.add(real("wood_table_worn", "54392a", rough=0.5, wide=0.8, coat=0.12), moulded(w - 0.004, d - 0.002, h, 0.036))
    m.add(WORN_OAK, _slab(-w / 2 + 0.030, w / 2 - 0.030, 0.026, d - 0.034, h - 0.050, h - 0.034))
    for s in (1, -1):
        x0, x1 = s * 0.54 - 0.165, s * 0.54 + 0.165
        m.add(OLD_OAK, _slab(x0 + 0.012, x1 - 0.012, 0.046, d - 0.074, 0.02, h - 0.048))
        m.put(_panels(x0, x1, d - 0.076, 0.085, h - 0.050, 1))
        for side in (1, -1):
            m.put(placed(_panels(-0.255, 0.255, 0, 0.085, h - 0.050, 1), (s * 0.54 + side * 0.150, 0.305, 0), -side * UP))
        m.add(WORN_OAK, moved(cased(-0.167, 0.167, 0, d - 0.094, [(0.012, 0.0), (0.012, 0.055), (0.010, 0.062), (0.004, 0.070), (0.003, 0.078), (0.0, 0.086)], True), (s * 0.54, 0.042, 0)))
        m.add(GOLD, *sign("leaf" if s > 0 else "flame", 0.052, d - 0.0645, (s * 0.54, 0.36), 0.0022))
    m.put(_panels(-0.380, 0.380, d - 0.098, 0.10, h - 0.050, 2))
    m.add(WORN_OAK, _slab(-0.375, 0.375, 0.060, 0.080, h - 0.130, h - 0.050, 0.003))  # a drawer for the teacher
    m.add(BRASS, moved(fine.lathe([(0.0, 0.0), (0.010, 0.0), (0.006, 0.004), (0.005, 0.012), (0.012, 0.018), (0.0135, 0.024), (0.009, 0.029), (0.0, 0.031)], 28), (0, 0.060, h - 0.090), 0, 0, UP))
    _runner(m, 0.27, d, h, 0.32, 0.14, VIOLET, "moon")
    for colour, mesh in _open_book((0.0, 0.22, h + 0.004), 0.40, 0.28, 0.0, BOOKS[5], thick=0.024) + _quill((0.36, 0.14, h), LINEN):
        m.add(colour, mesh)
    m.put(_sheet(0.30, 0.33, h, 2.9, 3, 0.15, 0.21))
    z, rng = h, np.random.default_rng(3)
    for k in range(4):
        thick, turn = rng.uniform(0.028, 0.045), rng.uniform(-0.3, 0.3)
        m.put(_closed_book(0.250 - 0.016 * k, 0.180, thick, _dyed("Leather026", BOOKS[(5, 2, 3, 4)[k]], 0.72, 0.3, rough=0.6, wide=0.3), (3, 8, 13, 6)[k]), (-0.55, 0.18, z), turn)
        z += thick
    m.add(BRASS, moved(fine.lathe([(0.0, 0.0), (0.042, 0.0), (0.050, 0.004), (0.054, 0.012), (0.0530, 0.0135), (0.046, 0.006), (0.016, 0.004), (0.015, 0.016), (0.0135, 0.016), (0.0130, 0.004), (0.0, 0.004)], 48), (-0.55, 0.18, z)), moved(ring(0.013, 0.003, sides=26, around=8), (-0.55 - 0.066, 0.18, z + 0.011)))
    m.candle(-0.55, 0.18, z + 0.004, 0.085, 0.0125)
    solids = [_solid(-w / 2, w / 2, 0, d, h - 0.045, h), *(_solid(s * 0.54 - 0.17, s * 0.54 + 0.17, 0.04, d - 0.05, 0, h - 0.045) for s in (1, -1)), _solid(-0.38, 0.38, d - 0.10, d - 0.06, 0.10, h - 0.045), _solid(-0.21, 0.21, 0.07, 0.37, h, h + 0.03), _solid(-0.68, -0.42, 0.08, 0.28, h, z)]
    return m.piece("master's desk", solids, w, d, (Spot((0.38, d - EDGE, h), "small"), Spot((-0.24, d - EDGE + 0.03, h + 0.004), "tiny"), Spot((-0.56, d - EDGE, h), "tiny")), (Glow((-0.55, 0.30, z + 0.34), 0.04, CANDLE_LIGHT, 8000),))


@cache
def high_chair(cloth_colour: Paint = VIOLET) -> Piece:
    """The teacher's: a scanned chair of carved oak, brought to our measures, with a cushion."""
    m, w = Maker(), 0.29
    model = scan("WoodenChair_01", size=(2 * w, 0.53, None), tint="3d2a1f", rough=0.62)
    share = np.array([0.0, 0.66, 0.98, 2.274]) / 2.274
    m.put(stretched(model, 2, share * float(bounds(model)[1][2]), (0.0, 0.462, 0.690, 1.625)), (0, 0.012, 0))
    _cushion(m, (0, 0.300, 0.476), (w - 0.055, 0.205, 0.022), cloth_colour, THREAD)
    return m.piece("chair", [_solid(-w, w, 0.02, 0.54, 0, 0.49), _solid(-w, w, 0.02, 0.09, 0.49, 1.60)], 2 * w, 0.54)


def _jar(m: Maker, x, y, z, fluid: Paint, inside: Model, wide=0.050, high=0.165) -> None:
    """Something that is kept in spirit, under a waxed cork."""
    m.put(inside, (x, y, z + 0.012))
    wall_ = np.array([(0.0, 0.0), (0.92, 0.0), (1.0, 0.03), (1.0, 0.80), (0.93, 0.88), (0.76, 0.93), (0.74, 0.97), (0.80, 0.985), (0.80, 1.0), (0.72, 1.0), (0.70, 0.95), (0.88, 0.86), (0.945, 0.79), (0.945, 0.05), (0.0, 0.035)]) * (wide, high)
    m.add(GLASS, moved(fine.lathe(wall_, 40), (x, y, z)))
    m.add(fluid, moved(fine.lathe(np.array([(0.0, 0.04), (0.935, 0.05), (0.935, 0.74), (0.0, 0.742)]) * (wide, high), 40), (x, y, z)))
    m.add(real("hangar_concrete_floor", "7a5b3a", rough=0.95, wide=0.3), moved(fine.lathe(np.array([(0.0, 0.93), (0.69, 0.93), (0.71, 1.0), (0.78, 1.0), (0.78, 1.075), (0.74, 1.09), (0.0, 1.09)]) * (wide, high), 32), (x, y, z)))
    m.add(real("Plastic010", "35130f", rough=0.5), moved(fine.lathe(np.array([(0.80, 0.985), (0.83, 1.0), (0.80, 1.085), (0.74, 1.10), (0.0, 1.10)]) * (wide, high), 32), (x, y, z)))
    a = np.linspace(-0.62, 0.62, 12) + UP
    label = np.stack([np.column_stack([x + 1.006 * wide * np.cos(a), y + 1.006 * wide * np.sin(a), np.full(12, z + high * up)]) for up in (0.26, 0.58)])
    v, f = fine.net(label)
    m.add(PARCHMENT, (v, f if fine.outward(v, f)[:, 1].mean() > 0 else f[:, ::-1]))
    p, g = _handwriting(round(100 * abs(x)) + 3, 3, 0.075, 0.075)
    b = UP + p[:, 0] / wide
    m.add(PEN_INK, (np.column_stack([x + 1.012 * wide * np.cos(b), y + 1.012 * wide * np.sin(b), z + 0.42 * high - 0.62 * p[:, 1]]), g))


@cache
def curiosities(seed: int = 0, wide: float = 1.16) -> Piece:
    """An open cabinet of old oak with instruments, bones and jars, behind doors of brass bars, and a candle among them."""
    m, w, d, h, y = Maker(), wide / 2, 0.36, 2.02, 0.17
    for s in (1, -1):
        m.slab(WORN_OAK, s * w - 0.019, s * w + 0.019, 0, d - 0.024, 0.0, h, 0.0)
        for z0, z1 in ((0.13, 0.95), (1.04, h - 0.06)):
            m.put(placed(_panels(-0.158, 0.158, 0, z0, z1, 1, WORN_OAK, False), (s * (w + 0.002), 0.170, 0), -s * UP))
    for x in np.linspace(-w + 0.02, w - 0.02, 9)[:-1]:  # boards behind it
        m.slab(replace_shade(OLD_OAK, 0.8), x + 0.001, x + (2 * w - 0.04) / 8 - 0.001, 0, 0.012, 0.1, h)
    levels = (0.10, 0.55, 1.00, 1.42)
    for z in levels:
        m.slab(WORN_OAK, -w + 0.019, w - 0.019, 0.012, d - 0.030, z - 0.024, z, 0.003)
    m.add(WORN_OAK, cased(-w - 0.004, w + 0.004, 0, d - 0.008, [(0.012, 0.0), (0.012, 0.060), (0.010, 0.068), (0.004, 0.075), (0.0, 0.084)]))
    m.add(WORN_OAK, cased(-w - 0.006, w + 0.006, 0, d - 0.012, [(0.0, h - 0.055), (0.0, h - 0.040), (0.006, h - 0.032), (0.008, h - 0.020), (0.020, h - 0.006), (0.026, h - 0.002), (0.026, h + 0.014), (0.018, h + 0.020), (0.0, h + 0.020)]))
    gable = pointed(w - 0.03, 0.30, 18) + (0, h + 0.020)
    m.add(WORN_OAK, flat(gable, d - 0.055, 0.013), *ribbed(np.column_stack([gable[:, 0], np.full(len(gable), d - 0.042), gable[:, 1]]), (0, 1, 0), [(-0.030, -0.004), (-0.030, 0.003), (-0.022, 0.010), (-0.010, 0.013), (-0.004, 0.008), (0.006, 0.020), (0.018, 0.020), (0.024, 0.012), (0.024, -0.030), (-0.030, -0.030)]))
    m.add(GOLD, *sign("eye", 0.105, d - 0.0395, (0, h + 0.120), 0.003))
    for low, top in ((0.090, 0.968), (1.004, h - 0.058)):  # two doors above and two below, each a frame with bars in it
        for s in (1, -1):
            x0, x1 = sorted((s * 0.0015, s * (w + 0.017)))
            for a, b, c, e in ((x0, x0 + 0.040, low, top), (x1 - 0.040, x1, low, top), (x0 + 0.040, x1 - 0.040, low, low + 0.040), (x0 + 0.040, x1 - 0.040, top - 0.040, top)):
                m.add(WORN_OAK, _slab(a, b, d - 0.023, d, c, e, 0.003))
            m.add(BRASS, *(cylinder(0.0042, (top - low - 0.076) / 2, (x, d - 0.0115, (low + top) / 2), 12) for x in np.linspace(x0 + 0.040, x1 - 0.040, 7)[1:-1]), *(moved(ellipsoid((0.0075, 0.0075, 0.010), rings=8, sides=14), (x, d - 0.0115, (low + top) / 2)) for x in np.linspace(x0 + 0.040, x1 - 0.040, 7)[1:-1]), moved(cylinder(0.0042, (x1 - x0 - 0.078) / 2, sides=12), ((x0 + x1) / 2, d - 0.0115, (low + top) / 2), 0, UP))
            m.add(BRASS, *(cylinder(0.0055, 0.028, (s * (w + 0.018), d - 0.002, z), 12) for z in (low + 0.12, top - 0.12)))
        m.put(keyhole(0.022, d, (low + top) / 2, BRASS, True))
        m.add(BRASS, moved(fine.lathe([(0.0, 0.0), (0.012, 0.0), (0.012, 0.002), (0.005, 0.005), (0.005, 0.011), (0.010, 0.015), (0.0115, 0.020), (0.008, 0.024), (0.0, 0.0255)], 26), (-0.022, d, (low + top) / 2), 0, 0, -UP))
    rng = np.random.default_rng([seed, 5])
    amber, green, rose = (paint(c, rough=0.05, coat=1.0, clear=0.5, glow=0.015) for c in ("94703a", "6f7a4a", "85594a"))
    turn = np.linspace(0, 1, 70)
    snake = [Part(tube(np.column_stack([(0.030 - 0.010 * turn) * np.cos(17 * turn), (0.030 - 0.010 * turn) * np.sin(17 * turn), 0.012 + 0.085 * turn]), 0.0075 * np.sin(np.pi * np.clip(0.06 + 0.93 * turn, 0, 1)) ** 0.5, 10), real("Leather008", "5b563c", rough=0.4, wide=0.1))]
    gems = lambda colour, size: [*art.on_all_sides(art.druse(rng, size, 12, root=0.10), real("Ice001", colour, rough=0.10, coat=1.0, wide=0.15), sharp=True), *art.stone((0, 0, 0.0), (0.9 * size, 0.8 * size, 0.35 * size), 2, "5a554c", light=True)]
    found = lambda name, **how: lighter(scan(name, back=False, **how), 0.0042)
    shelf = [
        lambda z: (m.put(found("concrete_cat_statue", size=(None, None, 0.27), turn=20, tint="6f6a5e"), (-0.40, y, z)), _jar(m, -0.13, y + 0.02, z, amber, found("lambis_shell", size=(0.078, None, None))), _jar(m, 0.02, y - 0.02, z, green, snake), m.put(found("brass_vase_03", tint="6e4d2c"), (0.19, y, z)), m.put(found("lion_head", size=(None, None, 0.30)), (0.40, y - 0.01, z))),
        lambda z: (m.put(found("vintage_microscope", size=(None, None, 0.35), turn=-35), (-0.38, y, z)), m.put(art.skull(BONE), (-0.13, y, z), 0.25), m.put(gems("7d5fb0", 0.12), (0.13, y, z + 0.018)), m.put(found("seadogs_compass", turn=-20), (0.32, y + 0.03, z)), m.put(_closed_book(0.20, 0.145, 0.036, BOOKS[1]), (0.44, y - 0.03, z), UP - 0.2)),
        lambda z: (m.put(found("horse_statue_01", tint="54412c", turn=25), (-0.40, y, z)), _jar(m, -0.20, y, z, rose, gems("b56a4c", 0.07)), m.put(found("vintage_binocular", turn=15), (0.02, y, z)), m.put(art.skull(BONE), (0.24, y, z), -0.35), _jar(m, 0.43, y - 0.01, z, green, found("lambis_shell", size=(0.075, None, None)))),
        lambda z: (m.put(found("mantel_clock_01", turn=8), (-0.34, y, z)), m.put(found("brass_goblets", only="brass_goblet_01", tint="7d5f35", size=(None, None, 0.21)), (-0.04, y - 0.02, z)), _jar(m, 0.12, y, z, amber, snake), m.put(gems("4f8f86", 0.13), (0.44, y - 0.03, z + 0.018))),
    ]
    for k, z in enumerate(levels):
        shelf[(k + seed) % 4](z)
    m.add(BRASS, moved(fine.lathe([(0.0, 0.0), (0.036, 0.0), (0.044, 0.004), (0.047, 0.010), (0.046, 0.0115), (0.040, 0.005), (0.015, 0.0035), (0.014, 0.015), (0.0125, 0.015), (0.012, 0.0035), (0.0, 0.0035)], 44), (0.342, y + 0.06, levels[3])))
    m.candle(0.342, y + 0.06, levels[3] + 0.0035, 0.115, 0.0115)
    return m.piece("cabinet", [_solid(-w - 0.02, w + 0.02, 0, d, 0, h)], wide, d, (), (Glow((0.342, y + 0.07, levels[3] + 0.185), 0.030, CANDLE_LIGHT, 4200),))


# ---------------------------------------------------------------- where potions are made


CAST_IRON = _dyed("Metal038", IRON, 1.33, rough=0.60, metal=0.8, wide=0.4, bump=2.2)


@cache
def great_cauldron() -> Piece:
    """Cast iron over a fire that is green from salts of copper, under a hood of beaten copper. Seen from its middle."""
    m, r, rng = Maker(), 0.45, np.random.default_rng(9)
    belly = curve([(0.10, 0.262), (0.22, 0.274), (0.335, 0.318), (0.418, 0.400), (0.452, 0.505), (0.457, 0.605), (0.440, 0.700), (0.412, 0.768), (0.403, 0.806)], 44)
    rim = [(0.408, 0.826), (0.430, 0.844), (0.447, 0.855), (0.4535, 0.868), (0.4490, 0.881), (0.434, 0.888), (0.416, 0.884), (0.404, 0.868), (0.395, 0.840), (0.392, 0.800), (0.400, 0.760)]
    v, f = fine.lathe([(0.0, 0.260), *belly, *rim], 104)
    uneven = lambda v: v * np.column_stack([*(1 + 0.0045 * fine.humps(v, 0.045, 3) + 0.006 * fine.humps(v, 0.20, 5),) * 2, np.ones(len(v))])
    v = uneven(v)
    wide_at = lambda z: np.interp(z, belly[6:, 1], belly[6:, 0])
    cast = [*(ring(wide_at(z) + 0.0015, 0.0060, (0, 0, z), 104, 8) for z in (0.535, 0.672)), *(moved(tube(np.column_stack([belly[4:, 0] + 0.0015, 0 * belly[4:, 0], belly[4:, 1]]), 0.0034, 6), yaw=a) for a in np.arange(3) * math.tau / 3 + 0.2)]
    for a in np.arange(3) * math.tau / 3 + 0.5:
        leg = curve([(0.345, 0, 0.360), (0.418, 0, 0.275), (0.446, 0, 0.160), (0.438, 0, 0.060), (0.452, 0, 0.0)], 20)
        cast.append(moved(tube(leg, np.interp(np.linspace(0, 1, 20), (0, 0.3, 0.75, 0.9, 1), (0.056, 0.040, 0.027, 0.029, 0.037)), 14), yaw=a))
    for a in (2.9, 2.9 + math.pi):
        ear = tube(curve([(0.402, -0.062, 0.808), (0.452, -0.056, 0.822), (0.480, 0, 0.826), (0.452, 0.056, 0.822), (0.402, 0.062, 0.808)], 24), 0.0125, 12)
        cast += [moved(mesh, yaw=a) for mesh in (ear, moved(ring(0.058, 0.0070, sides=40, around=10), (0.483, 0, 0.774), 0, 0.10, UP))]
    rust = _dyed("Rust004", paint("3a2b23"), rough=0.9, metal=0.2, wide=0.6)
    m.put(art.in_tones(join((v, f), *cast), lambda p: 0.75 * fine.humps(p, 0.13, 4) + 0.3 * fine.humps(p, 0.030, 8) + 1.9 * np.clip((0.53 - p[:, 2]) / 0.24, 0, 1), (0.42, 1.0), (CAST_IRON, rust, _dyed("Metal038", paint("211e1b"), rough=0.88, metal=0.2, wide=0.4, bump=2.2))), high=False)
    path, boiled, over = curve([*rim[8:0:-1], *belly[:5:-4]], 90), np.random.default_rng(77), []
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    for a in np.arange(17) * 2.4:  # what boiled over and dried on the iron
        long, wide = boiled.uniform(0.07, 0.50), boiled.uniform(0.0025, 0.0085)
        t, s = np.linspace(0, long, 32)[:, None], np.linspace(-1, 1, 5)
        out, z = (np.interp(t, far, path[:, axis]) for axis in (0, 1))
        half = wide * (1 + 0.45 * np.sin(70 * t + 5 * a) * np.sin(31 * t + a) - 0.5 * np.sqrt(t / long) + 0.5 * np.exp(-(((long - t) / 0.009 - 0.7) ** 2))) * np.sqrt(np.clip((long - t) / 0.005, 0, 1))
        turn, thick = a + 0.030 * np.sin(11 * t + a) + s * half / out, 0.0004 + 0.0015 * (1 - s**2)
        slope = np.arctan2(np.gradient(z[:, 0]), np.gradient(out[:, 0]))[:, None]
        up, z = out - thick * np.sin(slope), z + thick * np.cos(slope)
        v, f = fine.net(np.stack([up * np.cos(turn), up * np.sin(turn), z], axis=2))
        over.append((uneven(v), f if (fine.outward(v, f)[:, :2] * v[:, :2]).sum() > 0 else f[:, ::-1]))
    m.add(real("SurfaceImperfections015", "27301c", rough=0.38, coat=0.3, wide=0.25), *over, high=False)

    def bent(mesh, a, z):
        """A figure that was cast onto the belly."""
        q = np.asarray(mesh[0], dtype=float)
        far, turn = wide_at(z + q[:, 2]) + q[:, 1] + 0.001, a - q[:, 0] / 0.455
        return np.column_stack([far * np.cos(turn), far * np.sin(turn), z + q[:, 2]]), mesh[1]

    m.add(_dyed("Metal007", BRASS, 0.62, rough=0.62, metal=0.8, wide=0.3), *(bent(mesh, a, 0.604) for k, a in enumerate(np.arange(10) * math.tau / 10 + 0.1) for mesh in sign(("moon", "star", "leaf", "star")[k % 4], 0.046, 0.0, thick=0.0042)), high=False)
    brew = paint("1b3814", rough=0.10, coat=1.0, glow=0.03)
    for colour, mesh in _stirred(brew, 0.394, 0.838, 4):
        m.add(colour, mesh, high=False)
    m.add(_dyed("SurfaceImperfections015", brew, 1.3, 0.15, rough=0.10, coat=1.0, wide=0.25, glow=0.03), *(ellipsoid((s, s, 0.62 * s), (far * math.cos(a), far * math.sin(a), 0.836), 8, 16) for s, far, a in zip(0.009 + 0.030 * rng.uniform(0, 1, 24) ** 2, 0.34 * np.sqrt(rng.uniform(0, 1, 24)), rng.uniform(0, math.tau, 24))), high=False)
    m.put(puffs("smoke", 32, 0.17, 0.27, 8, 0.02, "3c463c", 1.9), (0.06, 0.06, 1.36), high=True)
    t = np.linspace(0, 1, 40)[:, None]
    paddle = np.array([(-0.10, 0.08, 0.76)]) * (1 - t) + np.array([(-0.385, 0.465, 1.285)]) * t + 0.008 * np.sin(8 * t) * (1, 0.5, 0)
    m.add(ROUGH, tube(paddle, 0.0165 + 0.0020 * np.sin(17 * t[:, 0]) + 0.003 * t[:, 0] ** 6, 16), high=False)
    # The hearth: stones around ashes, coals and logs
    for i, a in enumerate(np.arange(11) * math.tau / 11):
        m.put(art.stone((0.555 * math.cos(a), 0.555 * math.sin(a), 0.050), rng.uniform((0.17, 0.17, 0.12), (0.22, 0.22, 0.16)), i, ("57534c", "4a4742", "625c52")[i % 3], light=True), high=False)
    far, turn = np.meshgrid(np.linspace(0.52, 0.004, 26), np.arange(72) * math.tau / 72, indexing="ij")
    bed = np.stack([far * np.cos(turn), far * np.sin(turn), 0.030 * np.cos(far / 0.52 * UP) + 0.004], axis=2)
    bed[..., 2] += 0.007 * fine.humps(bed.reshape(-1, 3), 0.05, 6).reshape(far.shape)
    m.add(real("brown_mud_dry", "2b2826", rough=1.0, wide=0.35, bump=1.5), fine.net(bed, True), high=False)
    coal, ember, (v, f) = real("dark_rock", "17130f", rough=0.95, wide=0.35, lay="grain"), real("Lava004", "35c37c", glow=0.5, wide=0.22), fine.globe(2)
    lumps = {coal: [], ember: []}
    for k in range(150):
        far, a = 0.44 * math.sqrt(rng.random()), rng.uniform(0, math.tau)
        lumps[ember if rng.random() < 0.40 - 1.1 * far else coal].append(moved((v * rng.uniform(0.010, 0.030, 3) * (1 + rng.uniform(-0.2, 0.2, (len(v), 1))), f), (far * math.cos(a), far * math.sin(a), 0.030 + 0.03 * (1 - far / 0.44)), a))
    for colour, some in lumps.items():
        m.add(colour, *some, high=False)
    for k, a in enumerate((0.2, 1.3, 2.7, 3.9, 5.1)):
        m.put(burning_log(0.40, 0.038 + 0.006 * (k % 3), k + 2, k % 2 == 1), (0.235 * math.cos(a), 0.235 * math.sin(a), 0.082 + 0.012 * (k % 2)), a, -0.10, high=False)
    for i, a in enumerate(np.arange(10) * math.tau / 10 + 0.35):  # one fire, whose tongues spread below the pot and lick up around its belly
        far, wide, high = (0.35, 0.18, rng.uniform(0.17, 0.32)) if i % 2 else (0.20, 0.35, rng.uniform(0.24, 0.32))
        m.put(fire(high, wide, i, True, 0.55), (far * math.cos(a), far * math.sin(a), 0.030), high=False)
    # The hood: sheets that were beaten by hand and riveted together, green at the lower edge where steam runs down
    line = curve([(0.603, 1.752), (0.588, 1.795), (0.520, 1.890), (0.420, 2.020), (0.320, 2.160), (0.240, 2.290), (0.197, 2.400), (0.182, 2.500), (0.180, 2.600)], 34)
    v, f = fine.lathe(line, 88)
    v = v * np.column_stack([*(1 + 0.0055 * fine.humps(v, 0.050, 8, 2) + 0.006 * fine.humps(v, 0.25, 3),) * 2, np.ones(len(v))])
    old = [real("Metal035", "734a33", rough=0.46), real("Metal035", "4d3326", rough=0.56), real("Metal038", "46503f", rough=0.75, metal=0.4)]
    m.put(art.in_tones((v, f), lambda p: 0.75 * fine.humps(p, 0.22, 6) + 0.25 * fine.humps(p, 0.05, 2) + 1.1 * np.clip((1.90 - p[:, 2]) / 0.16, 0, 1), (0.30, 1.05), old), high=True)
    m.add(real("Metal035", "2c1f18", rough=0.85), fine.lathe([(a - 0.007, z) for a, z in line[::-3]], 64), high=True)
    slope = np.arctan2(-np.gradient(line[:, 0]), np.gradient(line[:, 1]))
    for a in np.arange(6) * math.tau / 6 + 0.3:
        way = np.array([math.cos(a), math.sin(a), 0.0])
        m.add(old[1], *ribbed((line[:, :1] + 0.003) * way + line[:, 1:] * (0, 0, 1), way, [(-0.015, -0.004), (-0.015, 0.0030), (0.015, 0.0030), (0.015, -0.004)]), high=True)
        m.add(COPPER, *(moved(_nail(0.0055), (np.interp(z, line[:, 1], line[:, 0]) + 0.006) * way + (0, 0, z), a, UP - np.interp(z, line[:, 1], slope)) for z in np.linspace(1.79, 2.56, 15)), high=True)
    m.add(old[1], ring(0.603, 0.0095, (0, 0, 1.752), 132, 10), _hoop(0.186, 2.425, 0.030, 0.004), _hoop(0.184, 2.560, 0.040, 0.004), high=True)
    for a in np.arange(3) * math.tau / 3 + 0.8:  # rods that hold it
        c, s = math.cos(a), math.sin(a)
        m.add(IRON, tube([(0.505 * c, 0.505 * s, 1.915), (0.505 * c, 0.505 * s, 2.600)], 0.0055, 8), ellipsoid((0.013, 0.013, 0.013), (0.505 * c, 0.505 * s, 1.918), 8, 12), high=True)
    solids = [*round_solids(0.62, 0, 0.11), *round_solids(r, 0.11, 0.89)]
    glows = (Glow((-0.44, -0.44, 1.32), 0.05, GREEN_LIGHT, 30000), Glow((-0.62, -0.62, 0.32), 0.018, GREEN_LIGHT, 136000))  # the first in front of the steam, through which one would see it
    return m.piece("great cauldron", solids, 1.3, 1.3, (), glows)


# Old glass, clear, dusty, green, brown and blue; stoneware with its glaze; what was brewed, and what was dried and ground
FLASKS = [paint(c, rough=r, clear=k) for c, r, k in (("dfe7e2", 0.03, 0.90), ("bfc6ba", 0.32, 0.80), ("7f9a7c", 0.05, 0.70), ("6b4d28", 0.05, 0.52), ("4f6b7c", 0.06, 0.60))]
CROCKS = [real("SurfaceImperfections015", c, rough=0.36, coat=0.45, wide=0.4) for c in ("5c452f", "6e6a60", "8c7d64", "3e4a4a")]
FLUIDS = [paint(c, rough=0.08, coat=1.0, glow=0.018) for c in ("3f5c39", "4b3b60", "7d4a29", "2f4e60", "6b3246", "8c6a30", "5f7a6d", "938c74")]
DRIED = [real(name, c, rough=0.95, wide=0.2, glow=0.02) for name, c in (("thatch_roof_angled", "8f8f4e"), ("bark_brown_02", "745439"), ("brown_mud_dry", "c4aa66"), ("brown_mud_dry", "9b4e3a"), ("gravel_floor", "b0ada3"))]
CORK = real("hangar_concrete_floor", "7a5b3a", rough=0.95, wide=0.3)
SEALS = [real("Plastic010", c, rough=0.45) for c in ("4e1518", "1f1a17", "5a4a2c")]
# Vessels from their foot over the shoulder to the neck: (radius, height) as shares of the widest place and of the whole
BOTTLES = {
    "round": [(0.0, 0.02), (0.46, 0.0), (0.70, 0.03), (0.95, 0.16), (1.0, 0.28), (0.92, 0.42), (0.62, 0.55), (0.34, 0.63), (0.25, 0.71), (0.235, 0.94)],
    "tall": [(0.0, 0.015), (0.90, 0.0), (0.99, 0.02), (1.0, 0.06), (1.0, 0.60), (0.95, 0.67), (0.68, 0.75), (0.40, 0.80), (0.33, 0.85), (0.33, 0.94)],
    "cone": [(0.0, 0.02), (0.90, 0.0), (1.0, 0.03), (0.97, 0.09), (0.40, 0.66), (0.29, 0.75), (0.27, 0.94)],
    "wide": [(0.0, 0.015), (0.92, 0.0), (1.0, 0.03), (1.0, 0.76), (0.94, 0.84), (0.80, 0.89), (0.78, 0.94)],
    "squat": [(0.0, 0.02), (0.62, 0.0), (0.72, 0.02), (0.97, 0.30), (1.0, 0.48), (0.90, 0.68), (0.62, 0.82), (0.50, 0.88), (0.50, 0.94)],
}


def _bottle(m: Maker, kind: str, at, r: float, high: float, glass: Paint, fluid: Paint | None = None, full: float = 0.6, stop: str = "cork", label: bool = True, sides: int = 16) -> None:
    """A vessel that was blown or thrown by hand, r wide to each side, with what is in it, what closes it, and a label or a tag that somebody wrote."""
    at, line, seed = np.asarray(at, dtype=float), np.array(BOTTLES[kind]), round(1e3 * abs(at[0]) + 3e3 * abs(at[2]))
    body, n = curve(line[1:], 26 if sides > 20 else 12), line[-1, 0]
    round_ = lambda points: moved(fine.lathe(np.multiply(points, (r, high)), sides), at, 0.7 * seed)
    m.add(glass, round_([line[0], *body, (n + 0.05, 0.945), (n + 0.085, 0.965), (n + 0.06, 1.0), (n - 0.03, 1.0), (n - 0.06, 0.95)]))
    if fluid:
        up = np.linspace(0.025, full, 8 if sides > 20 else 5)
        m.add(fluid, round_([(0.0, 0.025), *zip(0.93 * np.interp(up, body[:, 1], body[:, 0]), up), (0.0, full + 0.004)]))
    if stop == "glass":
        m.add(glass, round_([(0.0, 0.93), (0.90 * n, 0.93), (0.95 * n, 1.0), (0.60 * n, 1.02), (1.25 * n, 1.05), (1.35 * n, 1.085), (0.90 * n, 1.115), (0.0, 1.12)]))
    elif stop == "cloth":
        m.add(_dyed("rough_linen", (SACK, WINE, LINEN)[seed % 3], 0.8, 0.3, rough=1.0), folded(np.multiply([(n + 0.30, 0.885), (n + 0.17, 0.925), (n + 0.115, 0.955), (n + 0.10, 1.005), (0.7 * n, 1.022), (0.01, 1.026)], (r, high)), 8, 0.10, 48 if sides > 20 else 32, 0, at))
        m.add(CORD, ring((n + 0.15) * r, 0.0014, at + (0, 0, 0.94 * high), 18, 5))
    elif stop:
        m.add(CORK, round_([(0.0, 0.90), (0.90 * n, 0.90), (0.96 * n, 1.0), (1.01 * n, 1.055), (0.80 * n, 1.07), (0.0, 1.07)]))
        if stop == "wax":
            m.add(SEALS[seed % 3], round_([(n + 0.07, 0.945), (n + 0.11, 0.962), (n + 0.09, 1.003), (1.10 * n, 1.05), (0.80 * n, 1.078), (0.0, 1.082)]), *(moved(tube([(1.06 * (n + 0.06) * r, 0, 0.965 * high), (1.05 * (n + 0.05) * r, 0, (0.965 - long) * high)], [0.0018, 0.0011], 6), at, a) for a, long in ((1.2, 0.05), (2.6, 0.09), (4.4, 0.03))))
    if label and kind in ("tall", "wide"):
        a = np.linspace(-0.80, 0.80, 9) + UP
        v, f = fine.net(np.stack([np.column_stack([1.012 * r * np.cos(a), 1.012 * r * np.sin(a), np.full(9, share * high)]) for share in (0.17, 0.47)]))
        m.add(_dyed("Paper004", PARCHMENT, (0.72, 0.92)[seed % 2], rough=0.95), moved((v, f if fine.outward(v, f)[:, 1].mean() > 0 else f[:, ::-1]), at))
        if sides > 12:
            p, g = _handwriting(seed % 9, 1, 0.052, 0.062)
            b = UP + p[:, 0] / r
            m.add(PEN_INK, moved((np.column_stack([1.022 * r * np.cos(b), 1.022 * r * np.sin(b), 0.325 * high - p[:, 1] + p[:, 1].mean()]), g), at))
    elif label:
        slope, far = math.atan2((np.interp(0.36, body[:, 1], body[:, 0]) - np.interp(0.50, body[:, 1], body[:, 0])) * r, 0.14 * high), np.interp(0.43, body[:, 1], body[:, 0]) * r
        m.add(PARCHMENT, moved(moved(block((0.010, 0.0003, 0.0155)), (0, far + 0.0035, 0.43 * high), 0, 0, slope), at, 0.5 * math.sin(seed)))
        m.add(CORD, ring((n + 0.02) * r + 0.001, 0.0009, at + (0, 0, 0.80 * high), 16, 5), moved(tube([(0, n * r, 0.79 * high), (0, 0.55 * far + 0.5 * n * r, 0.62 * high), (0, far + 0.002, 0.43 * high + 0.013)], 0.0007, 4), at, 0.5 * math.sin(seed)))


def _case(m: Maker, w: float, d: float, h: float, levels, posts=(), figure: str = "star", rise: float = 0.24) -> None:
    """An open case of old oak, w wide to each side: boards behind it, shelves with a moulded edge, stiles, a plinth, a cornice, and on that a pointed gable with a sign."""
    for s in (1, -1):
        m.slab(WORN_OAK, s * w - 0.015, s * w + 0.015, 0, d - 0.016, 0, h)
    for x in posts:
        m.slab(OLD_OAK, x - 0.012, x + 0.012, 0.012, d - 0.018, 0.07, h)
    for x in (w - 0.007, 0.007 - w, *posts):
        m.slab(WORN_OAK, x - 0.023, x + 0.023, d - 0.020, d - 0.002, 0.07, h)
        m.post(WORN_OAK, 0.0085, 0.10, h - 0.01, (x, d - 0.0045), 12)
    edges = np.linspace(-w + 0.012, w - 0.012, round(2 * w / 0.155) + 1)
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        m.slab(_dyed("dark_wood", OLD_OAK, (0.92, 1.20, 1.05)[k * 5 % 3], rough=0.75, wide=0.9), a + 0.0008, b - 0.0008, 0.003, 0.012, 0.05, h)
    m.slab(OLD_OAK, 0.014 - w, w - 0.014, 0, 0.005, 0.05, h)
    for z in levels:
        m.add(WORN_OAK, moulding([(0.012, z - 0.026), (d - 0.026, z - 0.026), (d - 0.015, z - 0.021), (d - 0.010, z - 0.013), (d - 0.012, z - 0.004), (d - 0.018, z), (0.012, z)], -w + 0.014, w - 0.014))
    m.add(WORN_OAK, cased(-w - 0.003, w + 0.003, 0, d - 0.008, [(0.012, 0.0), (0.012, 0.050), (0.010, 0.058), (0.004, 0.066), (0.0, 0.074)]), cased(-w - 0.004, w + 0.004, 0, d - 0.010, [(0.0, h - 0.055), (0.0, h - 0.040), (0.006, h - 0.032), (0.008, h - 0.020), (0.020, h - 0.006), (0.026, h - 0.002), (0.026, h + 0.014), (0.018, h + 0.020), (0.0, h + 0.020)]))
    right = curve([(0.90 * w, 0, 0.0), (0.885 * w, 0, 0.10 * rise), (0.80 * w, 0, 0.22 * rise), (0.60 * w, 0, 0.34 * rise), (0.38 * w, 0, 0.48 * rise), (0.19 * w, 0, 0.70 * rise), (0.07 * w, 0, 0.90 * rise), (0.0, 0, 1.02 * rise)], 22)[:, [0, 2]]
    gable = np.vstack([right, right[::-1][1:] * (-1, 1)]) + (0, h + 0.020)
    m.add(WORN_OAK, flat(gable, d - 0.055, 0.013), *ribbed(np.column_stack([gable[:, 0], np.full(len(gable), d - 0.042), gable[:, 1]]), (0, 1, 0), [(-0.030, -0.004), (-0.030, 0.003), (-0.022, 0.010), (-0.010, 0.013), (-0.004, 0.008), (0.006, 0.020), (0.018, 0.020), (0.024, 0.012), (0.024, -0.030), (-0.030, -0.030)]))
    m.add(GOLD, *sign(figure, 0.36 * rise, d - 0.0395, (0, h + 0.40 * rise), 0.003))


@cache
def bottles(seed: int = 0, wide: float = 1.20) -> Piece:
    """A case with all that potions are made of: sets of bottles with labels, jars of dried things, flasks, crocks, and big ones at the bottom."""
    m, rng, w, d, h = Maker(), np.random.default_rng([seed, 31]), wide / 2, 0.30, 2.06
    levels = np.array([0.08, 0.48, 0.84, 1.20, 1.55, 1.88])
    _case(m, w, d, h, levels, (0.0,), ("flame", "leaf", "moon")[seed % 3], 0.22)
    pick = lambda some: some[rng.integers(len(some))]

    def one(kind, x, y, z, r, high, own=None):
        """`own` is what all bottles of a set have in common."""
        glass, stop = own or (pick(FLASKS[:2]), pick(("cork", "wax")))
        if kind == "squat":
            _bottle(m, kind, (x, y, z), r, high, pick(CROCKS), None, stop="cloth" if rng.random() < 0.7 else "cork", label=False)
        elif kind == "wide":
            _bottle(m, kind, (x, y, z), r, high, glass, pick(DRIED), rng.uniform(0.30, 0.72), stop)
        else:
            _bottle(m, kind, (x, y, z), r, high, glass, pick(FLUIDS), rng.uniform(0.25, 0.52) if kind != "tall" else rng.uniform(0.35, 0.66), stop, kind == "tall" or rng.random() < 0.45)

    sorts = {  # what stands together: its kind, how wide and how high it is
        "tall": (0.034, 0.041, 0.190, 0.235), "wide": (0.045, 0.054, 0.150, 0.190), "round": (0.052, 0.063, 0.180, 0.225), "cone": (0.050, 0.060, 0.165, 0.205), "squat": (0.052, 0.068, 0.150, 0.200),
    }
    rows = rng.permutation(["tall", "tall", "wide", "round", "mixed", "squat", "cone", "wide"])
    for k, z in enumerate(levels):
        for side in (0, 1):
            x0, x1 = (-w + 0.034, -0.026) if side == 0 else (0.026, w - 0.034)
            x, low = x0 + rng.uniform(0.004, 0.018), k == 0
            if low:  # big ones that are too heavy for a higher shelf
                for r in (0.108, 0.088, 0.062):
                    kind = "squat" if rng.random() < 0.65 or r > 0.1 else "round"
                    glass = FLASKS[2 + int(rng.integers(3))] if rng.random() < 0.6 else pick(CROCKS)
                    _bottle(m, kind, (x + r, 0.150 + rng.uniform(-0.01, 0.02), z), r, 2.9 * r * rng.uniform(0.9, 1.05), glass, pick(FLUIDS) if glass.clear else None, 0.55, "wax" if glass.clear else "cloth", False, 34)
                    x += 2 * r + rng.uniform(0.006, 0.022)
                continue
            if k == 5:  # small ones under the cornice
                while x < x1 - 0.06:
                    r = rng.uniform(0.018, 0.027)
                    _bottle(m, "tall", (x + r, 0.19 + rng.uniform(-0.03, 0.03), z), r, rng.uniform(0.085, 0.118), FLASKS[1 + int(rng.integers(3))], pick(FLUIDS), 0.5, sides=10)
                    x += 2 * r + rng.uniform(0.004, 0.030)
                continue
            sort = str(rows[2 * (k - 1) + side])
            own = (FLASKS[(3, 2, 4)[rng.integers(3)]], pick(("glass", "cork", "wax"))) if sort == "tall" else (FLASKS[0], pick(("cloth", "cork"))) if sort == "wide" else None
            a, b = rng.random(2)
            while True:
                kind = pick(list(sorts)) if sort == "mixed" else sort
                r0, r1, h0, h1 = sorts[kind]
                a, b = rng.random(2) if sort == "mixed" or kind == "squat" else (a, b)  # those of a set are of one size
                r = r0 + (r1 - r0) * a
                if x + 2 * r > x1:
                    break
                one(kind, x + r, d - 0.050 - r + rng.uniform(-0.022, 0.0), z, r, min(h0 + (h1 - h0) * b, levels[k + 1] - z - 0.055), own)
                x += 2 * r + rng.uniform(0.003, 0.016)
        if 0 < k < 5:  # a rail that holds them
            m.add(BRASS, moved(cylinder(0.0032, w - 0.026, sides=8), (0, d - 0.016, z + 0.052), 0, UP))
    return m.piece("bottles", [_solid(-w - 0.016, w + 0.016, 0, d, 0, h)], wide, d)


@cache
def still() -> Piece:
    """A bench of masonry with a top of slate. Something boils on it over a small lamp, and drips out of a coil of copper."""
    m, w, d, h, y, rng = Maker(), 1.50, 0.62, 0.86, 0.18, np.random.default_rng(13)
    m.add(SLATE, _slab(-w / 2, w / 2, 0, d, h - 0.05, h, 0.008))
    for x in (-w / 2 + 0.20, w / 2 - 0.20):
        _built(m, x - 0.17, x + 0.17, 0.03, d - 0.06, 0.0, h - 0.050)
    m.add(WORN_OAK, _slab(-w / 2 + 0.366, w / 2 - 0.366, 0.05, d - 0.10, 0.302, 0.33, 0.004), *(_slab(s * 0.372 - 0.010, s * 0.372 + 0.010, 0.07, d - 0.14, 0.262, 0.302, 0.003) for s in (1, -1)))
    m.put(scan("brass_pot_02", size=(0.30, None, None), back=False, tint="6e4a30", turn=12), (-0.20, 0.27, 0.33))
    _bottle(m, "squat", (0.055, 0.25, 0.33), 0.070, 0.20, CROCKS[0], stop="cloth", label=False, sides=36)
    _bottle(m, "round", (0.235, 0.28, 0.33), 0.076, 0.25, FLASKS[2], FLUIDS[0], 0.45, "wax", sides=36)

    def on(colour, *meshes):
        m.add(colour, *meshes, high=False)

    # The lamp, the round flask over it, the coil, and the flask that takes what comes out
    x = -0.50
    on(BRASS, moved(fine.lathe([(0.0, 0.0), (0.044, 0.0), (0.047, 0.003), (0.046, 0.008), (0.036, 0.013), (0.031, 0.018), (0.038, 0.024), (0.044, 0.034), (0.041, 0.046), (0.028, 0.055), (0.014, 0.059), (0.011, 0.063), (0.0125, 0.066), (0.0125, 0.073), (0.0070, 0.0745), (0.0, 0.0745)], 40), (x, y, h)))
    on(WICK, cylinder(0.0045, 0.004, (x, y, h + 0.077), 10))
    m.put(candle_flame(0.062), (x, y, h + 0.078), high=False)
    feet = [curve([(0.064 * math.cos(a), 0.064 * math.sin(a), 0.150), (0.072 * math.cos(a), 0.072 * math.sin(a), 0.110), (0.086 * math.cos(a), 0.086 * math.sin(a), 0.030), (0.100 * math.cos(a), 0.100 * math.sin(a), 0.003)], 14) + (x, y, h) for a in np.arange(3) * math.tau / 3 + 0.4]
    on(IRON, ring(0.064, 0.0045, (x, y, h + 0.150), 40, 8), ring(0.030, 0.0030, (x, y, h + 0.1495), 24, 6), *(tube(each, 0.0040, 8) for each in feet), *(tube([(x + 0.030 * math.cos(a), y + 0.030 * math.sin(a), h + 0.1495), (x + 0.064 * math.cos(a), y + 0.064 * math.sin(a), h + 0.1495)], 0.0028, 6) for a in np.arange(3) * math.tau / 3 + 0.4))
    belly = curve([(0.012, -0.0870), (0.050, -0.0725), (0.0885, -0.002), (0.066, 0.058), (0.036, 0.086), (0.0235, 0.108), (0.0220, 0.158)], 34)
    on(GLASS, moved(fine.lathe([(0.0, -0.088), *belly, (0.0265, 0.161), (0.0265, 0.165), (0.0205, 0.166), (0.0200, 0.160)], 44), (x, y, h + 0.241)))
    v, f = fine.globe(9)
    on(FLUIDS[5]._replace(glow=0.06), (np.column_stack([v[:, :2] * 0.0835, np.minimum(v[:, 2] * 0.0835, 0.008)]) + (x, y, h + 0.241), f))
    on(_dyed("SurfaceImperfections015", FLUIDS[5], 1.35, 0.2, rough=0.15, coat=1.0, wide=0.2), *(ellipsoid((r, r, 0.7 * r), (x + (0.080 - r) * math.cos(a), y + (0.080 - r) * math.sin(a), h + 0.2495), 6, 10) for a, r in zip(rng.uniform(0, math.tau, 26), rng.uniform(0.003, 0.009, 26))))
    on(CORK, moved(fine.lathe([(0.0, 0.142), (0.0195, 0.142), (0.0215, 0.166), (0.0225, 0.176), (0.0, 0.178)], 26), (x, y, h + 0.241)))
    on(GLASS, tube(curve([(x, y, h + 0.375), (x, y, h + 0.432), (x + 0.012, y, h + 0.461), (x + 0.042, y, h + 0.474), (x + 0.12, y, h + 0.470), (x + 0.22, y, h + 0.458), (x + 0.285, y, h + 0.450)], 44), 0.0068, 14))
    t = np.linspace(0, 1, 230)
    coil = np.column_stack([-0.165 + 0.046 * np.cos(44 * t + 2.8), y + 0.046 * np.sin(44 * t + 2.8), h + 0.436 - 0.262 * t])
    on(COPPER, tube(np.vstack([[(-0.225, y, h + 0.450)], coil, curve([coil[-1], coil[-1] + (0.012, 0.018, -0.006), (-0.098, y + 0.022, h + 0.156), (-0.100, y + 0.011, h + 0.140), (-0.100, y + 0.010, h + 0.122)], 16)[1:]]), 0.0062, 12))
    on(IRON, cylinder(0.0048, 0.232, (-0.165, y - 0.078, h + 0.238), 14), moved(fine.lathe([(0.0, 0.0), (0.046, 0.0), (0.048, 0.003), (0.046, 0.008), (0.014, 0.012), (0.009, 0.018), (0.0, 0.018)], 36), (-0.165, y - 0.078, h)), ellipsoid((0.0085, 0.0085, 0.0085), (-0.165, y - 0.078, h + 0.472), 8, 14))
    for up in (0.398, 0.215):  # what holds the coil
        on(BRASS, cylinder(0.0095, 0.011, (-0.165, y - 0.078, h + up), 14), tube([(-0.165, y - 0.078, h + up), (-0.165, y - 0.050, h + up)], 0.0038, 8), ring(0.0530, 0.0024, (-0.165, y, h + up), 40, 6))
    _bottle(m, "cone", (-0.100, y + 0.010, h), 0.052, 0.145, FLASKS[0], FLUIDS[1]._replace(glow=0.10), 0.36, "", False, 36)
    # Small glasses in a rack, and a mortar
    on(WORN_OAK, _slab(0.10, 0.42, y - 0.03, y + 0.03, h, h + 0.013, 0.002), _slab(0.10, 0.42, y - 0.028, y + 0.028, h + 0.086, h + 0.095, 0.002), *(_slab(x - 0.006, x + 0.006, y - 0.028, y + 0.028, h + 0.012, h + 0.112, 0.002) for x in (0.108, 0.412)))
    for k, (colour, full) in enumerate(((0, 0.075), (4, 0.050), (3, 0.088), (5, 0.030), (7, 0.064))):
        x = 0.15 + 0.055 * k
        on(GLASS, moved(fine.lathe([(0.0, 0.0), (0.0055, 0.0008), (0.0105, 0.005), (0.0125, 0.012), (0.0125, 0.128), (0.0145, 0.1305), (0.0140, 0.1325), (0.0118, 0.1325), (0.0115, 0.1260)], 20), (x, y, h + 0.013)))
        on(FLUIDS[colour], moved(fine.lathe([(0.0, 0.0015), (0.0050, 0.0022), (0.0095, 0.006), (0.0113, 0.013), (0.0113, full), (0.0, full + 0.0006)], 18), (x, y, h + 0.013)))
        if k % 2 == 0:
            on(CORK, moved(fine.lathe([(0.0, 0.122), (0.0112, 0.122), (0.0125, 0.140), (0.0, 0.141)], 16), (x, y, h + 0.013)))
    marble = real("Marble020", "8f8b82", rough=0.45, wide=0.5, lay="grain")
    bowl = fine.lathe([(0.0, 0.0), (0.040, 0.0), (0.045, 0.003), (0.045, 0.010), (0.038, 0.015), (0.036, 0.021), (0.044, 0.030), (0.057, 0.050), (0.064, 0.074), (0.0685, 0.079), (0.0690, 0.084), (0.0650, 0.087), (0.0590, 0.084), (0.0540, 0.072), (0.0430, 0.048), (0.0280, 0.034), (0.0, 0.030)], 52)
    m.put(art.on_all_sides(moved(bowl, (0.60, y, h)), marble), high=False)
    on(DRIED[0], moved(ellipsoid((0.036, 0.036, 0.010), rings=8, sides=20), (0.60, y, h + 0.043)))
    m.put(art.on_all_sides(moved(fine.lathe([(0.0, -0.020), (0.010, -0.018), (0.0165, -0.008), (0.0160, 0.006), (0.0105, 0.022), (0.0085, 0.060), (0.0090, 0.098), (0.0120, 0.108), (0.0110, 0.118), (0.0, 0.122)], 28), (0.606, y + 0.004, h + 0.066), 0.6, 0.62), marble), high=False)
    wall_candles(m, 0.36, 1.60)
    solids = [_solid(-w / 2, w / 2, 0, d, h - 0.05, h), *(_solid(x - 0.17, x + 0.17, 0.03, d - 0.06, 0, h - 0.05) for x in (-w / 2 + 0.20, w / 2 - 0.20)), _solid(-w / 2 + 0.36, w / 2 - 0.36, 0.05, d - 0.10, 0.30, 0.33)]
    solids += [_solid(-0.60, -0.40, y - 0.10, y + 0.10, h, h + 0.33), _solid(-0.53, -0.10, y - 0.03, y + 0.03, h + 0.40, h + 0.49), _solid(-0.23, -0.04, y - 0.10, y + 0.07, h, h + 0.45), _solid(0.10, 0.42, y - 0.03, y + 0.03, h, h + 0.16), _solid(0.53, 0.67, y - 0.07, y + 0.07, h, h + 0.13)]
    spots = (Spot((-0.54, d - EDGE, h), "small"), Spot((-0.05, d - EDGE, h), "medium"), Spot((0.45, d - EDGE, h), "small"))
    return m.piece("still", solids, w, d, spots, (Glow((-0.50, 0.30, h + 0.13), 0.018, CANDLE_LIGHT, 9000), Glow((0.36, 0.20, 1.785), 0.045, CANDLE_LIGHT, 6500)))


@cache
def drawers(wide: float = 1.24) -> Piece:
    """An apothecary's chest: many small drawers with what is in them written on a card, and on it scales and some jars."""
    m, rng, w, d, h, y = Maker(), np.random.default_rng(19), wide / 2, 0.44, 0.92, 0.15
    m.add(OLD_OAK, _slab(-w + 0.012, w - 0.012, 0, d - 0.050, 0.02, h - 0.034))
    m.add(WORN_OAK, moulded(2 * w + 0.036, d, h, 0.034), plinth(-w, w, d - 0.022, 0.066))
    for s in (1, -1):
        m.put(placed(_panels(-0.197, 0.197, 0, 0.060, h - 0.034, 1, arches=False), (s * (w - 0.020), 0.197, 0), -s * UP))
    face, xs, zs = d - 0.026, np.linspace(-w + 0.009, w - 0.009, 7), np.linspace(0.072, h - 0.042, 7)
    m.add(WORN_OAK, *(_slab(x - 0.008, x + 0.008, face - 0.024, face, 0.064, h - 0.034) for x in xs), *(_slab(-w + 0.010, w - 0.010, face - 0.024, face - 0.0006, z - 0.007, z + 0.007) for z in zs))
    tones = [real("oak_veneer_01", c, rough=0.55, wide=0.7, bump=1.4) for c in ("4a3524", "553e2b", "5f4731")]
    pull = moved(fine.lathe([(0.0, 0.0), (0.0095, 0.0), (0.0095, 0.0014), (0.0050, 0.0034), (0.0040, 0.0080), (0.0056, 0.0115), (0.0100, 0.0145), (0.0114, 0.0180), (0.0098, 0.0220), (0.0, 0.0242)], 12), roll=-UP)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for j, (low, top) in enumerate(zip(zs, zs[1:])):
            out = face - 0.017 + rng.uniform(0, 0.0025) + 0.016 * ((i, j) in ((1, 4), (4, 2)))  # two of them were not closed
            m.put(drawer(a + 0.0095, b - 0.0095, out, low + 0.0085, top - 0.0085, tones[rng.integers(3)], 0.021))
            x, z, out = (a + b) / 2, (low + top) / 2, out + 0.0186
            m.add(BRASS, moved(pull, (x, out, z - 0.020), rng.uniform(-0.05, 0.05)), *(_slab(x - u, x + u, out, out + 0.0022, z + p, z + q) for u, p, q in ((0.036, 0.0105, 0.0135), (0.036, 0.0365, 0.0395))), *(_slab(x + s * 0.0345 - 0.0015, x + s * 0.0345 + 0.0015, out, out + 0.0022, z + 0.0105, z + 0.0395) for s in (1, -1)))
            m.add((PARCHMENT, OLD_PAGE)[rng.integers(2)], _slab(x - 0.034, x + 0.034, out, out + 0.0009, z + 0.013, z + 0.037))
            p, g = _handwriting(int(rng.integers(12)), 1, 0.075, 0.062)
            m.add(PEN_INK, moved((p - (*(p.min(axis=0) + p.max(axis=0))[:2] / 2, 0), g), (x, out + 0.0011, z + 0.025), 0, 0, -UP))

    def on(colour, *meshes):
        m.add(colour, *meshes, high=False)

    x = -0.06
    on(BRASS, moved(fine.lathe([(0.0, 0.0), (0.070, 0.0), (0.074, 0.004), (0.072, 0.010), (0.060, 0.014), (0.034, 0.020), (0.016, 0.030), (0.0105, 0.042), (0.013, 0.049), (0.0085, 0.057), (0.0072, 0.200), (0.0095, 0.282), (0.0155, 0.290), (0.0160, 0.298), (0.0095, 0.306), (0.0065, 0.318), (0.0065, 0.342), (0.0110, 0.349), (0.0100, 0.359), (0.0, 0.366)], 40), (x, y, h)))
    arm = curve([(-0.235, y, h + 0.325), (-0.18, y, h + 0.3335), (-0.10, y, h + 0.3345), (x, y, h + 0.3290), (-0.02, y, h + 0.3225), (0.06, y, h + 0.3075), (0.115, y, h + 0.300)], 50)
    on(BRASS, tube(arm, 0.0024 + 0.0042 * (1 - np.abs(np.linspace(-1, 1, 50))), 12), tube([(x, y + 0.006, h + 0.329), (x - 0.007, y + 0.008, h + 0.250)], [0.0022, 0.0006], 6))
    pan = fine.lathe([(0.0, 0.0), (0.022, 0.0012), (0.044, 0.0075), (0.058, 0.0180), (0.0620, 0.0240), (0.0625, 0.0255), (0.0605, 0.0252), (0.0565, 0.0190), (0.043, 0.0090), (0.022, 0.0028), (0.0, 0.0016)], 48)
    for x, z in ((-0.235, h + 0.325), (0.115, h + 0.300)):
        on(BRASS, moved(pan, (x, y, z - 0.232)), ring(0.0050, 0.0011, (x, y, z - 0.0055), 16, 6), *(tube([(x, y, z - 0.010), (x + 0.0605 * math.cos(a), y + 0.0605 * math.sin(a), z - 0.2070)], 0.0008, 5) for a in np.arange(3) * math.tau / 3 + 0.3))
    gem = real("Ice001", "6a549c", rough=0.12, coat=1.0, glow=0.04, wide=0.22)
    m.put(art.on_all_sides(art.druse(rng, 0.042, 7, root=0.12), gem, sharp=True), (0.112, y, h + 0.074), high=False)
    for k, r in enumerate((0.0130, 0.0105, 0.0085)):  # weights, some in the pan and some beside it
        weight = fine.lathe(np.multiply([(0.0, 0.0), (0.95, 0.0), (1.0, 0.05), (1.0, 1.35), (0.90, 1.45), (0.35, 1.50), (0.30, 1.75), (0.48, 1.95), (0.42, 2.20), (0.0, 2.30)], r), 24)
        on(BRASS, moved(weight, (-0.250 + 0.026 * k, y + 0.012 * (k % 2), h + 0.0955)), moved(weight, (-0.205 + 0.034 * k, y + 0.040, h)))
    _bottle(m, "wide", (-0.505, y, h), 0.060, 0.185, FLASKS[0], DRIED[2], 0.62, "cloth", sides=36)
    _bottle(m, "tall", (-0.370, y + 0.01, h), 0.040, 0.205, FLASKS[3], FLUIDS[2], 0.55, "glass", sides=32)
    _bottle(m, "round", (0.355, y, h), 0.066, 0.210, FLASKS[0], FLUIDS[4], 0.42, "wax", sides=40)
    _bottle(m, "squat", (0.520, y, h), 0.063, 0.170, CROCKS[2], stop="cloth", label=False, sides=40)
    solids = [_solid(-w - 0.02, w + 0.02, 0, d, 0, h), _solid(-0.30, 0.18, y - 0.06, y + 0.06, h, h + 0.34), _solid(-0.58, -0.32, y - 0.07, y + 0.07, h, h + 0.20), _solid(0.28, 0.60, y - 0.07, y + 0.07, h, h + 0.22)]
    return m.piece("drawers", solids, 2 * w + 0.04, d, (Spot((-0.42, d - EDGE + 0.02, h), "tiny"), Spot((0.40, d - EDGE + 0.02, h), "small")))


@cache
def herbs(seed: int = 0, long: float = 2.4) -> Piece:
    """Bunches of herbs that dry on a pole under the ceiling, and strings of garlic. Seen from below its middle, the pole along x."""
    m, rng, z, t = Maker(), np.random.default_rng([seed, 17]), 2.38, np.linspace(-1, 1, 40)
    pole = np.column_stack([t * long / 2, 0 * t, z + 0 * t])
    pole[:, 1:] += 0.007 * np.column_stack([fine.humps(pole, 0.45, seed), fine.humps(pole, 0.45, seed + 5)])
    m.add(ROUGH, tube(pole, 0.0190 + 0.0022 * fine.humps(pole, 0.12, seed + 9), 16))
    turn = np.linspace(0, 1, 60)
    for x in (0.40 * long, -0.40 * long):  # ropes that hold it
        m.add(CORD, tube([(x, 0.012, z + 0.018), (x + 0.004, 0.004, 2.49), (x, 0, 2.60)], 0.0052, 8), tube(np.column_stack([x - 0.014 + 0.028 * turn, 0.0235 * np.cos(17 * turn), z + 0.0235 * np.sin(17 * turn)]), 0.0048, 8))
    dry = lambda c, name="Paper001": real(name, c, rough=0.95, wide=0.2)
    sage, bay, lavender, straw, brown, heads, umbels, husk = (dry(c) for c in ("6f7657", "4c5431", "5f6350", "87754a", "6b5236", "584a66", "8f6d35", "b3a68b"))

    def leaves(lines, start, count, size, colour):
        """Pointed leaves along some stalks, each folded along its middle and turned its own way. One sees them from both sides."""
        n, steps = lines.shape[:2]
        k, u = np.repeat(np.arange(n), count), rng.uniform(start, 0.999, n * count) * (steps - 1)
        low = np.minimum(u.astype(int), steps - 2)
        at = lines[k, low] + (lines[k, low + 1] - lines[k, low]) * (u - low)[:, None]
        way = (lines[k, low + 1] - lines[k, low]) / np.linalg.norm(lines[k, low + 1] - lines[k, low], axis=1, keepdims=True) + rng.normal(0, 0.62, (n * count, 3))
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        side = np.cross(way, rng.normal(size=(n * count, 3)))
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        up, (a, b) = np.cross(side, way), np.multiply(size, rng.uniform(0.6, 1.15, (n * count, 1)))[:, :, None].transpose(1, 0, 2)
        v = np.stack([at, at + 0.45 * a * way + b * side + 0.35 * b * up, at + a * way - 0.25 * a * up, at + 0.45 * a * way - b * side + 0.35 * b * up], axis=1).reshape(-1, 3)
        f = np.arange(n * count)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]])
        m.add(colour, (v, f.reshape(-1, 3)))

    for i, x in enumerate(np.linspace(-long / 2 + 0.12, long / 2 - 0.12, 11)):
        x, sort = x + rng.uniform(-0.03, 0.03), (0, 1, 2, 5, 3, 0, 4, 2, 5, 1, 3)[(i + 4 * seed) % 11]
        if sort == 5:  # garlic, by its dry leaves
            bulb = fine.lathe(curve([(0.004, -0.021), (0.018, -0.018), (0.0265, -0.004), (0.0225, 0.011), (0.0090, 0.021), (0.0042, 0.034), (0.0030, 0.050)], 12), 21)
            a = np.arctan2(bulb[0][:, 1], bulb[0][:, 0])
            bulb = bulb[0] * np.column_stack([*(1 + 0.07 * np.abs(np.cos(3.5 * a)) ** 0.6 - 0.05,) * 2, np.ones(len(a))]), bulb[1]
            for k in range(9):
                a = 2.4 * k
                m.add(husk, moved(scaled(bulb, rng.uniform(0.82, 1.12)), (x + 0.024 * math.cos(a), 0.024 * math.sin(a), 2.285 - 0.033 * k), a, 1.1 + rng.uniform(-0.2, 0.2)))
            s = np.linspace(0, 1, 40)
            m.add(straw, *(tube(np.column_stack([x + 0.0055 * np.cos(26 * s + b), 0.0055 * np.sin(26 * s + b), 2.352 - 0.365 * s]), 0.0044, 7) for b in (0.0, 2.1, 4.2)))
        else:
            count, down = (30, 26, 44, 34, 22)[sort], rng.uniform(0.27, 0.38)
            s = np.linspace(0, 1, 12)[None]
            a, far = rng.uniform(0, math.tau, (count, 1)), np.sqrt(rng.uniform(0.02, 1, (count, 1)))
            out = 0.011 * far + (0.040, 0.075, 0.052, 0.070, 0.105)[sort] * far * np.clip(s - 0.14, 0, 1) ** 1.25 + rng.normal(0, 0.007, (count, 1)) * s
            long_ = down * rng.uniform(0.72, 1.05, (count, 1))
            lines = np.stack([x + out * np.cos(a) + 0.006 * np.sin(5 * s + 7 * a) * s, out * np.sin(a) + 0.006 * np.cos(4 * s + 5 * a) * s, z - 0.026 - (long_ + 0.05) * s], axis=2)
            m.add((lavender, bay, lavender, straw, brown)[sort], strands(lines, (0.0011, 0.0015, 0.0010, 0.0011, 0.0014)[sort], sides=3))
            if sort == 0:
                leaves(lines, 0.24, 11, (0.034, 0.0062), sage)
            elif sort == 1:
                leaves(lines, 0.20, 9, (0.046, 0.0105), bay)
            elif sort == 2:  # lavender
                ear = lines[:, 7:].copy()
                m.add(heads, strands(ear, np.array([0.0012, 0.0036, 0.0026, 0.0038, 0.0014]), sides=6))
                leaves(lines, 0.66, 9, (0.0085, 0.0026), heads)
                leaves(lines, 0.2, 2, (0.030, 0.0016), sage)
            elif sort == 3:  # some grass with its ears
                ear = lines[:, 8:].copy()
                m.add(straw, strands(ear, np.array([0.0012, 0.0034, 0.0032, 0.0008]), sides=5))
                leaves(lines, 0.70, 12, (0.030, 0.0007), straw)
                leaves(lines, 0.15, 1, (0.150, 0.0024), straw)
            else:  # yarrow
                v, f = fine.globe(1)
                for end in lines[:, -1]:
                    for _ in range(14):
                        b, r = rng.uniform(0, math.tau), 0.021 * math.sqrt(rng.random())
                        m.add(umbels, (v * rng.uniform(0.0022, 0.0040) + end + (r * math.cos(b), r * math.sin(b), -0.004 + 12 * r * r), f))
                leaves(lines, 0.2, 5, (0.040, 0.0035), sage)
        m.add(CORD, *(ring(0.0135, 0.0017, (x, 0, z - 0.066 + 0.0034 * k), 14, 5) for k in range(4)), tube([(x + 0.010, 0.006, z - 0.060), (x + 0.004, 0.0225, z - 0.004), (x, 0.004, z + 0.0225), (x - 0.004, -0.0225, z - 0.004), (x - 0.010, -0.006, z - 0.060)], 0.0016, 6))
    return m.piece("herbs")


@cache
def mixing_table() -> Piece:
    """A heavy table that stands free, with stools behind it: what is brewed in here gets cut, ground and stirred on it."""
    m, w, y0, d, h, rng = Maker(), 1.40, 0.42, 1.12, 0.80, np.random.default_rng(29)
    edges = (y0, y0 + 0.215, y0 + 0.490, d)
    m.add(WORN_TOP, *(_slab(-w / 2 + rng.uniform(0, 0.004), w / 2 - rng.uniform(0, 0.004), a + 0.0008, b - 0.0008, h - 0.058, h, 0.007) for a, b in zip(edges, edges[1:])))
    mid = (y0 + d) / 2
    for x in (-w / 2 + 0.12, w / 2 - 0.12):
        side = [(0.262, 0.070), (0.262, 0.105), (0.235, 0.140), (0.190, 0.200), (0.165, 0.300), (0.165, 0.420), (0.190, 0.540), (0.240, 0.620), (0.272, 0.655), (0.272, h - 0.058)]
        m.add(WORN_OAK, sawn([(mid + a, z) for a, z in side] + [(mid - a, z) for a, z in side[::-1]], x - 0.034, x + 0.034, 0.005))
        m.add(WORN_OAK, sawn([(y0 + 0.022, 0.0), (y0 + 0.150, 0.0), (y0 + 0.165, 0.012), (d - 0.165, 0.012), (d - 0.150, 0.0), (d - 0.022, 0.0), (d - 0.022, 0.040), (d - 0.050, 0.062), (d - 0.080, 0.072), (y0 + 0.080, 0.072), (y0 + 0.050, 0.062), (y0 + 0.022, 0.040)], x - 0.056, x + 0.056, 0.006))
        s = math.copysign(1, x)
        m.add(OLD_OAK, _slab(x + s * 0.036 - 0.004, x + s * 0.036 + 0.052, mid - 0.0275, mid + 0.0275, 0.228, 0.292, 0.004) if s > 0 else _slab(x - 0.088, x - 0.032, mid - 0.0275, mid + 0.0275, 0.228, 0.292, 0.004), moved(_slab(-0.007, 0.007, -0.012, 0.012, -0.075, 0.070, 0.002), (x + s * 0.052, mid, 0.262), 0, s * 0.06))  # the end of the stretcher, and its wedge
        m.add(IRON, *(moved(scaled(_nail(0.0062), (1, 1, 0.5)), (x + a, yy, h - 0.0030)) for a in (-0.018, 0.018) for yy in (y0 + 0.10, mid - 0.02, d - 0.12)))
    m.add(WORN_OAK, _slab(-w / 2 + 0.12, w / 2 - 0.12, mid - 0.036, mid + 0.036, 0.222, 0.298, 0.006))
    solids = [_solid(-w / 2, w / 2, y0, d, h - 0.06, h), _solid(-w / 2 + 0.12, w / 2 - 0.12, (y0 + d) / 2 - 0.04, (y0 + d) / 2 + 0.04, 0.22, 0.30), *(_solid(x - 0.06, x + 0.06, y0 + 0.02, d - 0.02, 0, h - 0.06) for x in (-w / 2 + 0.12, w / 2 - 0.12))]
    stool = lighter(scan("wooden_stool_01", size=(0.292, 0.292, 0.518), back=False, tint="4f3c2b", rough=0.7), 0.008)
    for x, turn in ((-0.42, 0.3), (0.0, 1.2), (0.42, 2.4)):
        m.put(stool, (x, 0.18, 0), turn)
        solids.append(Box((0.115, 0.115, 0.26), (x, 0.18, 0.26)))
    for colour, mesh in _small_cauldron((-0.44, y0 + 0.18, h), 0.105, BREWS[0]) + _open_book((0.0, y0 + 0.17, h), 0.36, 0.25, 0.05, WINE, thick=0.020):
        m.add(CAST_IRON if colour is IRON else colour, mesh)
    dish = fine.lathe([(0.0, 0.0), (0.050, 0.0), (0.054, 0.003), (0.062, 0.006), (0.084, 0.012), (0.0885, 0.015), (0.0880, 0.017), (0.082, 0.0145), (0.060, 0.0085), (0.052, 0.0050), (0.0, 0.0045)], 60)
    m.add(PEWTER, moved(dish, (0.46, y0 + 0.17, h)))
    for a, far, high, r in ((0.4, 0.034, 0.112, 0.0165), (2.5, 0.036, 0.070, 0.0190), (4.3, 0.037, 0.090, 0.0150)):  # candles in their own wax
        x, y = 0.46 + far * math.cos(a), y0 + 0.17 + far * math.sin(a)
        m.add(WAX, moved(ellipsoid((1.75 * r, 1.6 * r, 0.0060), rings=8, sides=22), (x, y, h + 0.0055), a))
        m.candle(x, y, h + 0.0045, high, r)
    solids += [_solid(-0.55, -0.33, y0 + 0.07, y0 + 0.29, h, h + 0.16), _solid(0.37, 0.55, y0 + 0.08, y0 + 0.26, h, h + 0.14), _solid(-0.19, 0.19, y0 + 0.04, y0 + 0.30, h, h + 0.024)]
    m.add(real("wood_table_worn", "8a6a45", rough=0.75, wide=0.5), moved(rounded_block((0.138, 0.098, 0.008), 0.004), (0.28, d - 0.19, h + 0.008), 0.02))
    flesh, skin = real("Paper001", "a88a5c", rough=0.7, wide=0.2), real("rough_wood", "6d4a33", rough=0.85, wide=0.25)
    for k, (x, y, turn, long) in enumerate(((0.205, d - 0.215, 0.5, 0.060), (0.225, d - 0.155, -0.3, 0.045))):  # roots, one of them cut into slices
        v, f = fine.globe(6)
        root = v * (long, 0.0125, 0.0115) * (1 + 0.24 * fine.humps(v * (2, 1, 1), 0.9, 7 + k, 2)[:, None])
        root[:, 1] += 0.010 * np.sin(38 * root[:, 0])
        m.put(art.on_all_sides(moved((root, f), (x, y, h + 0.0265), turn), skin))
    m.add(flesh, *(moved(cylinder(0.0105 + 0.001 * math.sin(k), 0.0016, sides=18), (0.293 + 0.0125 * k, d - 0.210 + 0.004 * math.sin(2.0 * k), h + 0.0195 + 0.0008 * (k % 3)), k, 0.18 * math.sin(3 * k)) for k in range(6)))
    blade = np.array([(0.0, -0.0125), (0.075, -0.0125), (0.104, -0.0065), (0.118, 0.0075), (0.0, 0.0090)])
    m.add(PEWTER, moved(moved(upright(blade[:, ::1], 0.0009), (0, 0, 0), 0, 0, UP), (0.300, d - 0.137, h + 0.0180), 0.22))
    m.add(OLD_OAK, moved(moved(ellipsoid((0.0100, 0.0068, 0.046), rings=12, sides=16), (-0.042, 0, 0), 0, UP), (0.300, d - 0.137, h + 0.0225), 0.22))
    solids.append(_solid(0.14, 0.42, d - 0.29, d - 0.09, h, h + 0.040))
    return m.piece("work table", solids, w, d, (Spot((-0.44, d - EDGE, h), "small"), Spot((-0.08, d - EDGE, h), "tiny")), (Glow((0.46, y0 + 0.19, h + 0.24), 0.030, CANDLE_LIGHT, 11000),))


@cache
def kettles() -> Piece:
    """Small cauldrons, one in the other, that nobody needs now. They are empty, and rust where they stood in the wet."""
    m, y = Maker(), 0.36
    rust = [_dyed("Rust004", paint(c), 1.0, rough=0.92, metal=0.2, wide=0.6) for c in ("2b221d", "3f2a1e")]
    for k, (x, yy, size, z) in enumerate(((-0.20, y, 0.215, 0.0), (0.27, y - 0.04, 0.170, 0.0), (-0.20, y, 0.165, 0.32))):
        iron = _small_cauldron((0, 0, 0), size, DARK)[0][1]
        inside = fine.lathe(np.array([(0.835, 1.36), (0.82, 1.24), (0.88, 1.06), (0.92, 0.84), (0.84, 0.56), (0.60, 0.36), (0.30, 0.27), (0.0, 0.265)]) * size, 56)
        field = lambda p: 0.70 * fine.humps(p, 0.10, k + 2) + 0.38 * fine.humps(p, 0.028, k + 5) + 0.9 * np.clip(0.55 - p[:, 2] / size, 0, 1) + 0.35 * (np.hypot(p[:, 0], p[:, 1]) < 0.80 * size)
        m.put(art.in_tones(join(iron, inside), field, (0.55, 1.05), (CAST_IRON, *rust)), (x, yy, z), 0.8 * k)
    t = np.linspace(0, 1, 40)[:, None]
    stick = np.array([(0.330, y - 0.010, 0.060)]) * (1 - t) + np.array([(0.470, y - 0.262, 0.965)]) * t + 0.006 * np.sin(9 * t) * (1, 0.4, 0)
    m.add(ROUGH, tube(stick, 0.0125 + 0.002 * np.sin(14 * t[:, 0]), 14), moved(rounded_block((0.036, 0.006, 0.075), 0.005), (0.335, y - 0.018, 0.115), 0.9, 0.15, 0.28), high=False)
    ladle = fine.lathe([(0.0, -0.034), (0.020, -0.031), (0.038, -0.018), (0.047, 0.002), (0.0480, 0.006), (0.0462, 0.006), (0.0365, -0.016), (0.019, -0.0285), (0.0, -0.0315)], 40)
    m.add(COPPER, *(moved(mesh, (0.215, y - 0.060, 0.262), 2.3, 0.35) for mesh in (ladle, tube(curve([(0.046, 0, 0.004), (0.062, 0, 0.060), (0.074, 0, 0.170), (0.080, 0, 0.255), (0.070, 0, 0.274), (0.058, 0, 0.262)], 40), 0.0042, 10))), high=False)
    solids = [_solid(-0.40, 0.0, y - 0.20, y + 0.20, 0, 0.33), _solid(-0.34, -0.06, y - 0.14, y + 0.14, 0.33, 0.57), _solid(0.12, 0.42, y - 0.19, y + 0.11, 0, 0.26)]
    return m.piece("kettles", solids, 0.95, 0.6)


# ---------------------------------------------------------------- where the stars are read


def _gear(r: float, teeth: int, z: float, at=(0.0, 0.0), thick: float = 0.0045) -> Mesh:
    """A toothed wheel that lies in a clockwork."""
    k = np.arange(4 * teeth)
    a, far = (k + 0.5) * math.tau / (4 * teeth), np.where(k // 2 % 2, r, r - 0.0045)
    return prism(np.column_stack([far * np.cos(a) + at[0], far * np.sin(a) + at[1]]), z - thick / 2, z + thick / 2)


def _laid(mesh: Mesh, x: float = 0.0, y: float = 0.0, z: float = 0.0, yaw: float = 0.0) -> Mesh:
    """What was drawn upright, such as a sign, lying on z."""
    return moved(moved(mesh, roll=-UP), (x, y, z), yaw)


@cache
def orrery() -> Piece:
    """The sun and its planets on arms of brass that a clockwork turns, within two graduated hoops, on a round foot of oak. Seen from its middle."""
    m, sun = Maker(), 1.20
    step = lambda r, z0, z1: fine.lathe([(0.0, z0), (r - 0.016, z0), (r - 0.002, z0 + 0.003), (r, z0 + 0.012), (r - 0.003, z0 + 0.021), (r - 0.013, z0 + 0.027), (r - 0.018, z0 + 0.034), (r - 0.018, z1 - 0.032), (r - 0.012, z1 - 0.026), (r - 0.003, z1 - 0.022), (r, z1 - 0.012), (r - 0.003, z1 - 0.003), (r - 0.010, z1), (0.0, z1)], 128)
    around = lambda a, b, z0, z1: fine.lathe([(a, z0), (b, z0), (b, z1), (a, z1), (a, z0)], 128)
    m.add(real("oak_veneer_01", "46301f", rough=0.42, wide=1.2, bump=1.4), step(0.930, 0.0, 0.1145), step(0.725, 0.1145, 0.1995))
    m.add(real("SurfaceImperfections015", "1a2442", rough=0.32, coat=0.6, wide=0.6), around(0.757, 0.885, 0.112, 0.1156))
    m.add(BRASS, around(0.885, 0.894, 0.112, 0.1166), around(0.748, 0.757, 0.112, 0.1166), around(0.862, 0.8635, 0.112, 0.1160), around(0.660, 0.668, 0.198, 0.2005))
    m.add(BRASS, *(moved(block((0.004 + 0.004 * (k % 6 == 0), 0.0009, 0.0004), (0.874, 0, 0.1158)), yaw=k * math.tau / 144) for k in range(144)))
    m.add(GOLD, *(_laid(join(*sign(name, 0.036, 0.0, thick=0.0005)), 0.812 * math.cos(a), 0.812 * math.sin(a), 0.1160, a - UP) for name, a in zip(("star", "moon", "flame", "leaf", "eye", "star") * 2, np.arange(12) * math.pi / 6 + math.pi / 12)))
    for k in range(16):  # a compass star, one half of each point of light wood and the other of dark
        a, b, far = k // 2 * math.tau / 8, (k // 2 + (0.5 if k % 2 else -0.5)) * math.tau / 8, 0.41 if k // 2 % 2 else 0.63
        tip, dip = (far * math.cos(a), far * math.sin(a)), (0.265 * math.cos(b), 0.265 * math.sin(b))
        m.add(real("wood_table_worn", "8b6b45" if k % 2 else "1f1712", rough=0.6, wide=0.6), prism([(0, 0), tip, dip] if k % 2 else [(0, 0), dip, tip], 0.199, 0.2003))
    stem = curve([(0.230, 0.200), (0.237, 0.212), (0.225, 0.226), (0.194, 0.234), (0.172, 0.250), (0.118, 0.282), (0.076, 0.330), (0.057, 0.400), (0.049, 0.470), (0.060, 0.535), (0.077, 0.600), (0.073, 0.655), (0.052, 0.710), (0.041, 0.780), (0.038, 0.882)], 48)
    m.add(BRASS, fine.lathe([(0.0, 0.200), *stem, (0.0, 0.882)], 56), *(ring(r, wire, (0, 0, z), 56, 8) for r, wire, z in ((0.196, 0.0060, 0.236), (0.054, 0.0075, 0.415), (0.049, 0.0085, 0.470), (0.077, 0.0040, 0.612), (0.052, 0.0070, 0.712), (0.042, 0.0050, 0.780))))
    # The clockwork: a wheel for each planet, and beside them those that turn them
    x, y = 0.106 * math.cos(-1.9), 0.106 * math.sin(-1.9)
    m.add(BRASS, fine.lathe([(0.0, 0.880), (0.128, 0.880), (0.132, 0.883), (0.132, 0.889), (0.128, 0.892), (0.0, 0.892)], 72), moved(_slab(-0.014, 0.122, -0.011, 0.011, 1.003, 1.008, 0.002), yaw=-1.9), cylinder(0.0040, 0.062, (x, y, 0.952), 16), cylinder(0.0120, 0.085, (0, 0, 0.972), 24), *(moved(_nail(0.0045), (0.112 * math.cos(a), 0.112 * math.sin(a), 0.890)) for a in np.arange(6) * math.tau / 6))
    for k in range(6):
        m.add(_dyed("Metal007", BRASS, 0.7, rough=0.5) if k % 2 else BRASS, _gear(0.088 - 0.008 * k, 44 - 4 * k, 0.930 + 0.012 * k), _gear(0.0205 + 0.008 * k, 10 + 4 * k, 0.930 + 0.012 * k, (x, y)))
    v, f = fine.globe(14)
    m.add(real("Onyx010", "a85a18", rough=0.28, coat=0.5, glow=0.8, wide=0.5, lay="grain"), (0.140 * v + (0, 0, sun), f))
    v, f = fine.globe(9)
    m.add(GOLD, _hoop(0.1425, sun, 0.013, 0.0035), *(_hoop(0.1205, sun + s * 0.075, 0.006, 0.0030) for s in (1, -1)), *(moved(ring(0.1420, 0.0021, sides=64, around=8), (0, 0, sun), a, 0, UP) for a in np.arange(4) * math.pi / 4))
    m.add(GOLD, *(fine.lathe([(0.0, sun + s * 0.139 - 0.006), (0.024, sun + s * 0.139 - 0.006), (0.026, sun + s * 0.139 - 0.002), (0.022, sun + s * 0.139 + 0.003), (0.010, sun + s * 0.139 + 0.006), (0.0, sun + s * 0.139 + 0.007)], 32) for s in (1, -1)))

    def ray(long, wavy):
        """Of gilded brass, with an edge along its middle."""
        t = np.linspace(0, 1, 14)
        half, side = 0.0125 * (1 - t) ** 0.75 + 0.0005, wavy * np.sin(2.3 * math.pi * t) * (0.3 + 0.7 * t)
        return outward(fine.net(np.stack([np.column_stack([0.1405 + long * t, side + half * u, 0.36 * half * w]) for u, w in ((-1, 0), (0, -1), (1, 0), (0, 1))], axis=1), True))

    for b, count, long in ((0.0, 16, 0.076), (0.56, 10, 0.058), (-0.56, 10, 0.058), (1.12, 5, 0.050), (-1.12, 5, 0.050)):
        m.add(GOLD, *(moved(ray(long * (0.84 if k % 2 else 1.0), 0.0052 * (k % 2)), (0, 0, sun), (k + 0.5 * (b != 0)) * math.tau / count, b) for k in range(count)), high=False)
    bands = [real("Onyx013", c, rough=0.25, coat=0.5, wide=0.3, lay="grain") for c in ("6b452c", "a5825a", "c2ab84")]
    skins = (real("rock_surface", "8b8073", rough=0.55, wide=0.3), real("Onyx010", "b0763f", rough=0.22, coat=0.6, wide=0.3), real("Marble016", "3a5f8f", rough=0.15, coat=0.8, wide=0.25), real("Travertine009", "8e4027", rough=0.40, wide=0.3), None, real("Onyx010", "b39a68", rough=0.22, coat=0.6, wide=0.4))
    for k, (far, a, size) in enumerate(((0.26, 0.6, 0.026), (0.36, 2.3, 0.038), (0.47, 4.0, 0.042), (0.58, 5.4, 0.034), (0.70, 1.4, 0.080), (0.84, 3.2, 0.064))):
        z, at = 0.93 + 0.012 * k, np.array([far * math.cos(a), far * math.sin(a), sun])
        long, planet = sun - size - z, (size * v + at, f)
        rod = fine.lathe([(0.0, -0.010), (0.0062, -0.010), (0.0080, -0.005), (0.0080, 0.005), (0.0052, 0.010), (0.0031, 0.018), (0.0027, long - 0.014), (0.0048, long - 0.010), (0.0036, long - 0.006), (0.30 * size, long + 0.05 * size), (0.0, long + 0.05 * size)], 20)
        m.add(BRASS, moved(rod, (at[0], at[1], z)), moved(prism([(-0.105, -0.0060), (far, -0.0032), (far, 0.0032), (-0.105, 0.0060)], z - 0.0017, z + 0.0017), yaw=a), moved(fine.lathe([(0.0, -0.007), (0.012, -0.007), (0.015, -0.004), (0.015, 0.004), (0.012, 0.007), (0.0, 0.007)], 24), (-0.105 * math.cos(a), -0.105 * math.sin(a), z)), moved(fine.lathe([(0.0, 0.0), (0.0052, 0.0), (0.0058, 0.002), (0.0032, 0.005), (0.0, 0.0056)], 16), at + (0, 0, size - 0.0008)), high=False)
        if k == 4:
            m.put(art.in_tones(planet, lambda p: np.sin((p[:, 2] - sun) * 125 + 0.5 * fine.humps(p, 0.05, 3)) + 0.35 * fine.humps(p, 0.02, 4), (-0.35, 0.45), bands))
        else:
            m.add(skins[k], planet)
        if k == 5:
            m.add(BRASS, *(moved(fine.lathe([(p, -0.0006), (q, -0.0006), (q, 0.0006), (p, 0.0006), (p, -0.0006)], 72), at, 0.3, 0.35) for p, q in ((0.082, 0.093), (0.0945, 0.104), (0.1055, 0.109))))
        if k == 2:
            t = np.linspace(-UP, 0.1, 14)
            m.add(BRASS, tube(at + np.column_stack([0.064 * np.cos(t), 0 * t, 0.064 * np.sin(t) + 0.006]), 0.0012, 8))
            m.add(real("rock_surface", "a8a397", rough=0.7, wide=0.2), (0.0115 * v + at + (0.064, 0, 0.012), f))
    # Two hoops: the wide one rests on arms like those of a globe, and the other turns on pins within it
    for r, roll, yaw in ((0.90, 0.42, 0.3), (0.868, 1.15, 1.6)):
        m.add(BRASS, moved(join(_hoop(r, 0.0, 0.030, 0.0038), _hoop(r, 0.0138, 0.0024, 0.0066), _hoop(r, -0.0138, 0.0024, 0.0066)), (0, 0, sun), yaw, 0, roll), high=False)
        m.add(DARK, *(moved(moved(block((0.0005, 0.0007, 0.0030 + 0.0035 * (k % 5 == 0)), (r + 0.0017, 0, -0.0095 + 0.0035 * (k % 5 == 0))), yaw=k * math.tau / 120), (0, 0, sun), yaw, 0, roll) for k in range(120)), high=False)
    out = lambda yaw, roll: np.array([math.sin(yaw) * math.sin(roll), -math.cos(yaw) * math.sin(roll), math.cos(roll)])
    pin = np.cross(out(0.3, 0.42), out(1.6, 1.15))
    pin /= np.linalg.norm(pin)
    for s in (1, -1):
        m.add(BRASS, tube(np.array([0.858, 0.916])[:, None] * s * pin + (0, 0, sun), 0.0055, 14), ellipsoid((0.0095, 0.0095, 0.0095), 0.916 * s * pin + (0, 0, sun), 10, 16), high=False)
        arm = curve([(0.046, 0, 0.470), (0.20, 0, 0.462), (0.46, 0, 0.545), (0.70, 0, 0.720), (0.855, 0, 0.950), (0.912, 0, sun)], 44)
        m.add(BRASS, *(moved(mesh, yaw=0.3 + (s < 0) * math.pi) for mesh in (tube(arm, np.linspace(0.0125, 0.0070, 44), 14), ellipsoid((0.0125, 0.0125, 0.0125), (0.913, 0, sun), 10, 16), *(ellipsoid((0.016, 0.016, 0.016), arm[k], 10, 16) for k in (9, 30)))), high=False)
    solids = [*round_solids(0.93, 0, 0.115), *round_solids(0.72, 0.115, 0.20), Box((0.09, 0.09, 0.40), (0, 0, 0.60)), *round_solids(0.40, 0.90, 1.36, turns=2)]
    return m.piece("orrery", solids, 1.9, 1.9, (), (Glow((-0.30, -0.30, 1.70), 0.05, (1.0, 0.76, 0.36), 38000), Glow((-0.26, -0.26, 1.04), 0.03, (1.0, 0.76, 0.36), 13000)))


@cache
def seers_table(colour: Paint = VIOLET, cushions=((2.4, WINE), (3.6, TEAL)), high: float = 0.68) -> Piece:
    """A round table with a cloth of velvet down to the floor and a low rim of brass, and cushions around it. Seen from its
    middle; the cushions lie in the directions that are given."""
    m, r, seed = Maker(), 0.34, round(100 * abs(cushions[0][0]))
    v, f = gown([(0.034, 0, 0, 0.420, 0.420, 1.0), (0.12, 0, 0, 0.414, 0.414, 1.0), (0.32, 0, 0, 0.394, 0.394, 0.95), (0.50, 0, 0, 0.368, 0.368, 0.70), (0.60, 0, 0, 0.352, 0.352, 0.40), (high - 0.018, 0, 0, 0.344, 0.344, 0.08), (high - 0.001, 0, 0, 0.342, 0.342, 0.0)], 10, seed, 0.105, 144, 30)
    m.put(_napped((v, f), colour, seed % 7))
    rows = v[:30 * 144].reshape(30, 144, 3)
    beside = lambda z, out: np.stack([*(np.interp(z, rows[:, 0, 2], rows[:, k, axis]) * (1 + out / 0.42) for axis in (0, 1) for k in range(144)), *[z] * 144]).reshape(3, 144).T  # so far in front of the cloth at that height
    m.add(THREAD, *(fine.net(np.stack([beside(z + dz, out) for dz, out in ((-high_, -0.001), (0.7 * -high_, 0.0022), (0.7 * high_, 0.0022), (high_, -0.001))]), True) for z, high_ in ((0.046, 0.011), (0.082, 0.003))))
    foot = beside(0.036, 0.0008)
    m.add(THREAD, strands(np.stack([np.vstack([p + (0.0012 * math.sin(5 * k), 0.0012 * math.cos(7 * k), -dz) for dz in (0.0, 0.016, 0.031)]) for k, p in enumerate(np.vstack([foot, (foot + np.roll(foot, -1, axis=0)) / 2]))]), 0.0013, sides=4))
    rim = [(r - 0.021, high - 0.004), (r + 0.003, high - 0.004), (r + 0.007, high - 0.001), (r + 0.006, high + 0.003), (r + 0.001, high + 0.007), (r + 0.001, high + 0.013), (r + 0.004, high + 0.016), (r + 0.002, high + 0.020), (r - 0.006, high + 0.021), (r - 0.011, high + 0.018), (r - 0.012, high + 0.005), (r - 0.021, high + 0.0015), (r - 0.021, high - 0.004)]
    m.add(BRASS, fine.lathe(rim, 80), *(moved(ellipsoid((0.0035, 0.0055, 0.0055), (r + 0.0015, 0, high + 0.010), 6, 10), yaw=a) for a in np.arange(36) * math.tau / 36))
    m.put(_napped(fine.net(np.stack([np.column_stack([circle(far, 64), np.full(65, high + 0.0006)]) for far in np.linspace(r - 0.016, 0.002, 12)])), replace_shade(colour, 1.15), 3))
    on = lambda mesh, x=0.0, y=0.0, yaw=0.0: _laid(mesh, x, y, high + 0.0011, yaw)
    m.add(THREAD, *(on(band(circle(a, 72), circle(b, 72), -0.0004, 0.0004)) for a, b in ((0.250, 0.256), (0.260, 0.2615), (0.108, 0.1115), (0.1145, 0.1155))))
    m.add(THREAD, *(on(join(*sign(("star", "moon")[k % 2], 0.026, 0.0, thick=0.0004)), 0.184 * math.cos(a), 0.184 * math.sin(a), a - UP) for k, a in enumerate(np.arange(8) * math.pi / 4)))
    solids = [*round_solids(r + 0.02, 0, high), *(Box((0.007, 0.135, 0.018), ((r - 0.008) * math.cos(a), (r - 0.008) * math.sin(a), high), a) for a in np.arange(8) * math.pi / 4)]
    for k, (a, cushion) in enumerate(cushions):
        x, y = 0.80 * math.cos(a), 0.80 * math.sin(a)
        _cushion(m, (x, y, 0.082), (0.220, 0.215, 0.082), cushion, THREAD, a, seed + k)
        _cushion(m, (x + 0.015, y - 0.015, 0.210), (0.190, 0.185, 0.062), replace_shade(cushion, 0.8), THREAD, a + 0.35, seed + k + 5)
        solids.append(Box((0.20, 0.20, 0.13), (x, y, 0.13), a))
    return m.piece("seer's table", solids, 0.9, 0.9, (Spot((0, 0, high), "small"),))


@cache
def telescope() -> Piece:
    """Of brass and leather, on three legs of oak. It looks up and out, over the wall behind it."""
    m, y, z = Maker(), 0.74, 1.12
    for a in (UP, UP + math.tau / 3, UP - math.tau / 3):  # two bars to each leg, which meet in a shoe of brass
        limb = lambda mesh: moved(mesh, (0, y, 0), a)
        m.add(WORN_TOP, *(limb(beam((0.058, s * 0.026, z - 0.135), (0.392, s * 0.010, 0.050), 0.013, 0.024)) for s in (1, -1)), limb(beam((0.170, -0.020, 0.673), (0.170, 0.020, 0.673), 0.010, 0.020)))
        m.add(BRASS, limb(tube([(0.374, 0, 0.082), (0.398, 0, 0.028), (0.404, 0, 0.010), (0.407, 0, 0.0)], [0.0195, 0.0180, 0.0090, 0.0030], 16)), *(limb(moved(fine.lathe([(0.0, -0.036), (0.0065, -0.036), (0.0065, 0.036), (0.0, 0.036)], 12), at, 0, 0, UP)) for at in ((0.066, 0, z - 0.150), (0.170, 0, 0.673))), limb(tube([(0.222, 0, 0.500), (0.030, 0, 0.462)], 0.0040, 8)))
    m.add(BRASS, moved(fine.lathe([(0.0, 0.452), (0.030, 0.452), (0.034, 0.456), (0.034, 0.468), (0.030, 0.472), (0.0, 0.472)], 40), (0, y, 0)), moved(fine.lathe([(0.0, z - 0.182), (0.030, z - 0.182), (0.058, z - 0.170), (0.064, z - 0.160), (0.064, z - 0.128), (0.058, z - 0.120), (0.036, z - 0.112), (0.027, z - 0.098), (0.030, z - 0.082), (0.040, z - 0.076), (0.040, z - 0.066), (0.0, z - 0.066)], 56), (0, y, 0)), high=False)
    fork = curve([(0.0, 0, z - 0.070), (0.060, 0, z - 0.062), (0.092, 0, z - 0.020), (0.094, 0, z + 0.075)], 20)
    m.add(BRASS, *(moved(tube(fork * (s, 1, 1), np.linspace(0.0125, 0.0095, 20), 12), (0, y, 0)) for s in (1, -1)), *(moved(fine.lathe([(0.0, 0.0), (0.017, 0.0), (0.019, 0.003), (0.019, 0.009), (0.015, 0.013), (0.0, 0.014)], 28), (s * 0.090, y, z + 0.06), 0, s * UP) for s in (1, -1)), high=False)
    lean = math.radians(-58)

    def on(mesh):
        """Seen from the middle of the tube, whose front end is up."""
        return moved(moved(mesh, roll=-lean), (0, y, z + 0.06))

    turned_ = lambda *line: on(fine.lathe(line, 72))
    m.add(BRASS, turned_((0.0125, -0.600), (0.0125, -0.613), (0.0290, -0.6255), (0.0340, -0.6260), (0.0365, -0.6230), (0.0350, -0.6160), (0.0275, -0.6020), (0.0255, -0.5900), (0.0255, -0.545), (0.030, -0.540), (0.036, -0.534), (0.038, -0.526), (0.038, -0.505), (0.050, -0.498), (0.053, -0.492), (0.053, -0.352), (0.060, -0.346), (0.066, -0.338), (0.067, -0.328), (0.067, -0.140), (0.076, -0.132), (0.080, -0.124), (0.080, -0.100), (0.077, -0.094)), turned_((0.077, 0.094), (0.080, 0.100), (0.080, 0.124), (0.076, 0.132)), turned_((0.077, 0.560), (0.084, 0.566), (0.087, 0.574), (0.087, 0.588), (0.092, 0.596), (0.0945, 0.606), (0.0945, 0.672), (0.0965, 0.676), (0.0955, 0.683), (0.0900, 0.684), (0.0870, 0.678), (0.0870, 0.630)), high=False)
    m.add(BRASS, *(on(ring(r, wire, (0, 0, u), 72, 10)) for u, r, wire in ((-0.330, 0.0660, 0.0035), (-0.150, 0.0665, 0.0030), (-0.060, 0.0765, 0.0032), (0.060, 0.0765, 0.0032), (0.200, 0.0775, 0.0018), (0.500, 0.0775, 0.0018), (0.640, 0.0940, 0.0022))), high=False)
    m.add(real("Leather026", "2b2130", rough=0.55, wide=0.35), turned_((0.077, 0.130), (0.0772, 0.562)), high=False)
    m.add(real("Leather026", "33251d", rough=0.60, wide=0.35), turned_((0.0758, -0.096), (0.0762, 0.096)), high=False)
    m.add(SOOT, turned_((0.0868, 0.680), (0.0868, 0.640)), high=False)
    m.add(paint("141c2b", rough=0.03, coat=1.0, metal=0.3), on(fine.lathe([(0.0868, 0.640), (0.070, 0.6455), (0.045, 0.6500), (0.020, 0.6525), (0.0, 0.6530)], 72)), on(fine.lathe([(0.0, -0.6035), (0.0126, -0.6010)], 32)), high=False)  # its lenses
    m.add(BRASS, on(moved(fine.lathe([(0.0, -0.110), (0.0085, -0.110), (0.0110, -0.106), (0.0110, -0.084), (0.0090, -0.078), (0.0125, -0.070), (0.0125, 0.100), (0.0145, 0.106), (0.0150, 0.128), (0.0125, 0.130), (0.0115, 0.112), (0.0, 0.110)], 32), (0, -0.106, 0.22))), *(on(join(moved(ring(0.0150, 0.0030, sides=32, around=8), (0, -0.106, u)), tube([(0, -0.091, u), (0, -0.074, u)], [0.0040, 0.0058], 10))) for u in (0.165, 0.285)), high=False)
    m.add(BRASS, *(on(moved(fine.lathe([(0.0, 0.0), (0.0055, 0.0), (0.0055, 0.018), (0.0170, 0.020), (0.0185, 0.022), (0.0185, 0.030), (0.0165, 0.033), (0.0, 0.034)], 30), (s * 0.064, 0, -0.235), 0, s * UP)) for s in (1, -1)), high=False)
    solids = [Box((0.05, 0.05, z / 2 - 0.05), (0, y, z / 2 - 0.05)), Box((0.32, 0.30, 0.10), (0, y, 0.10))]
    for u in (-0.45, -0.15, 0.15, 0.45):
        solids.append(Box((0.085, 0.13, 0.13), (0, y - u * math.sin(-lean), z + 0.06 + u * math.cos(lean))))
    return m.piece("telescope", solids, 0.8, 1.2)


@cache
def star_rug(radius: float = 1.02) -> Piece:
    """A round carpet with the sun, the moon and the signs of the sky woven into it. It is worn in its middle, and has a fringe."""
    m, rng = Maker(), np.random.default_rng(17)
    wool = lambda dye, by: _dyed("Carpet012", dye, by, 0.32, rough=1.0, wide=0.8, bump=1.5)
    trodden = lambda p: 0.70 * np.exp(-((np.hypot(p[:, 0], p[:, 1]) / (0.62 * radius)) ** 2)) + 0.62 * fine.humps(p * (1, 1, 0), 0.30, 9)
    height = lambda x, y: 0.0031 + 0.0011 * fine.humps(np.column_stack([x, y, 0 * x]), 0.36, 5, 2)

    def woven(dye, outer, inner, lift=0.0005, rows=7):
        """What is of one colour between two outlines. It has lost its wool in places, and shows its ground there."""
        p = np.stack([inner + (outer - inner) * u for u in np.linspace(0, 1, rows)])
        v, f = fine.net(np.concatenate([p, (height(*p.reshape(-1, 2).T) + lift).reshape(rows, -1, 1)], axis=2))
        f = f if fine.outward(v, f)[:, 2].mean() > 0 else f[:, ::-1]
        ground = lift == 0
        m.put(art.in_tones((v, f), trodden, (0.0, 0.42, 0.80) if ground else (0.20, 0.70, 1.12), [*(wool(dye, by) for by in ((0.66, 0.74, 0.84, 0.97) if ground else (0.68, 0.55, 0.42))), *(() if ground else (wool(MIDNIGHT, 0.90),))]))

    ring_ = lambda share: circle(share * radius, 145)
    for dye, near, far, rows in ((MIDNIGHT, 0.002, 0.655, 22), (INK, 0.655, 0.945, 12), (VIOLET_DARK, 0.945, 1.0, 4)):
        woven(dye, ring_(far), ring_(near), 0.0, rows)
    for near, far in ((0.955, 0.972), (0.640, 0.655), (0.622, 0.628)):
        woven(THREAD, ring_(far), ring_(near), rows=3)
    points = star(16, 0.575 * radius, 0.27 * radius)
    points = np.vstack([points, points[:1]]) * np.where(np.arange(33) % 4 == 2, 0.80, 1.0)[:, None]
    woven(THREAD, points, 0.215 / 0.575 * 0.0 * points + 0.212 * radius * points / np.linalg.norm(points, axis=1, keepdims=True))
    woven(THREAD_SILVER, circle(0.150 * radius, 40, math.radians(45.1), math.radians(314.9)), circle(0.117 * radius, 40, math.radians(65.3), math.radians(294.7)) + (0.057 * radius, 0))
    for k, a in enumerate(np.arange(12) * math.pi / 6):
        for each in sign(("moon", "star", "eye", "flame", "leaf", "star")[k % 6], 0.090 * radius, 0.0, thick=0.0002):
            v, f = _laid(sewn(each, lambda x, z: 0 * x, 0.0), 0.80 * radius * math.cos(a), 0.80 * radius * math.sin(a), 0.0, a - UP)
            f = f[np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, 2] > 1e-9]  # only what faces up
            m.put(art.in_tones((v + np.column_stack([0 * v[:, :2], height(v[:, 0], v[:, 1]) + 0.0005]), f), trodden, (0.20, 0.70, 1.12), [*(wool(THREAD_SILVER if k % 2 else THREAD, by) for by in (0.68, 0.55, 0.42)), wool(INK, 0.9)]))
        c, s = math.cos(a + math.pi / 12), math.sin(a + math.pi / 12)
        far = np.linspace(0.665, 0.935, 12)[:, None] * radius
        woven(THREAD, far * (c, s) + (-0.0028 * s, 0.0028 * c), far * (c, s) - (-0.0028 * s, 0.0028 * c), rows=2)
    a, t = np.arange(400)[:, None] * math.tau / 400 + rng.normal(0, 0.003, (400, 1)), np.linspace(0, 1, 4)
    far, turn = radius - 0.004 + 0.046 * rng.uniform(0.82, 1.08, (400, 1)) * t, a + rng.normal(0, 0.007, (400, 1)) * t
    m.add(wool(THREAD, 0.66), strands(np.stack([far * np.cos(turn), far * np.sin(turn), 0.0024 + 0 * far], axis=2), 0.0015, sides=4))
    return m.piece("rug")


@cache
def drapes(colour: Paint, wide: float = 1.10) -> Piece:
    """A curtain of velvet that hangs in rings from a pole under the ceiling, and is tied back with a cord at one side."""
    m, w = Maker(), wide / 2
    m.put([Part(curtain(w, -w, 0.072, 0.012, 2.462, 9, 0.034, 0.44), _dyed("velour_velvet", colour, 1.06, 0.25, rough=0.88))])
    m.add(WORN_OAK, moved(fine.lathe([(0.0, -w - 0.045), (0.0150, -w - 0.045), (0.0150, w + 0.045), (0.0, w + 0.045)], 32), (0, 0.072, 2.500), 0, UP), high=True)
    knob = fine.lathe([(0.0150, 0.0), (0.0200, 0.002), (0.0200, 0.008), (0.0140, 0.012), (0.0130, 0.018), (0.0220, 0.028), (0.0270, 0.042), (0.0240, 0.056), (0.0140, 0.066), (0.0060, 0.071), (0.0, 0.072)], 32)
    m.add(WORN_OAK, *(moved(knob, (s * (w + 0.040), 0.072, 2.500), 0, s * UP) for s in (1, -1)), high=True)
    m.add(BRASS, *(moved(ring(0.0215, 0.0023, sides=24, around=6), (x, 0.072, 2.4925), 0.12 * math.sin(40 * x), UP) for x in np.linspace(-w + 0.02, w - 0.02, 11)), *(tube([(s * (w - 0.075), 0.0, 2.44), (s * (w - 0.075), 0.040, 2.455), (s * (w - 0.075), 0.072, 2.483)], 0.0060, 10) for s in (1, -1)), *(moved(scaled(_nail(0.022), (1, 1, 0.3)), (s * (w - 0.075), 0.002, 2.44), 0, 0, -UP) for s in (1, -1)), high=True)
    # The cord: twice around the cloth and up to a hook in the wall, with a tassel
    a, x0, x1 = np.linspace(-0.9, math.tau * 2 - 2.2, 150), w + 0.012, w - 0.44 * wide - 0.012
    around = np.column_stack([(x0 + x1) / 2 + (x0 - x1) / 2 * np.cos(a), 0.071 + 0.056 * np.sin(a), 1.035 + 0.040 * np.cos(a) + 0.010 * a / math.tau])
    lay = lambda line, r: [tube(line + r * np.column_stack([0 * t, np.cos(t + b), np.sin(t + b)]), 0.95 * r, 7) for t in [np.linspace(0, 1, len(line)) * 1.9 * len(line)] for b in (0.0, math.tau / 3, 2 * math.tau / 3)]
    m.add(THREAD, *(mesh for mesh in lay(around, 0.0042)), *lay(curve([around[0], (w + 0.030, 0.040, 1.080), (w + 0.036, 0.014, 1.120)], 20), 0.0036), high=False)
    m.add(BRASS, tube([(w + 0.036, 0.0, 1.110), (w + 0.036, 0.024, 1.112), (w + 0.036, 0.030, 1.126)], 0.0045, 10), high=False)
    x, y, z = around[108] + (0, 0.008, 0)
    m.add(THREAD, tube([(x, y, z), (x + 0.004, y + 0.010, z - 0.06), (x + 0.004, y + 0.006, z - 0.12)], 0.0036, 8), moved(fine.lathe([(0.0, -0.034), (0.0135, -0.034), (0.0150, -0.026), (0.0120, -0.016), (0.0150, -0.010), (0.0120, -0.002), (0.0, 0.0)], 24), (x + 0.004, y + 0.006, z - 0.115)), high=False)
    turn, far, t = np.random.default_rng(3).uniform(0, math.tau, (70, 1)), np.random.default_rng(4).uniform(0.2, 1.0, (70, 1)), np.linspace(0, 1, 5)[None]
    m.add(THREAD, strands(np.stack([x + 0.004 + (0.012 + 0.006 * t) * far * np.cos(turn), y + 0.006 + (0.012 + 0.006 * t) * far * np.sin(turn), z - 0.146 - 0.085 * t + 0 * far], axis=2), 0.0013, sides=5), high=False)
    return m.piece("curtain", [_solid(-w * 0.6, w * 0.8, 0.01, 0.13, 0, 2.2)], wide, 0.14)


def _scroll(long: float, r: float, seed: int, colour: Paint = OLD_PAGE) -> list[tuple[Paint, Mesh]]:
    """A roll of parchment around the x axis, whose end one sees wound up, with a ribbon around it."""
    t = np.linspace(0, 1, 52)
    a, far = math.tau * 3.2 * t + seed, r * (0.34 + 0.66 * t)
    ends = 0.0035 * np.sin(3.1 * a + seed) * t  # it was not rolled up quite straight
    outside, inside = (fine.net(np.stack([np.column_stack([s * long / 2 + ends, (far - by) * np.cos(a), (far - by) * np.sin(a)]) for s in (-1, 1)])) for by in (0, 0.0005))
    turned_ = [(v, f if (fine.outward(v, f)[:, 1:] * v[:, 1:]).sum() * side > 0 else f[:, ::-1]) for (v, f), side in ((outside, 1), (inside, -1))]
    tie = moved(fine.lathe([(r, -0.0055), (r + 0.0012, -0.0050), (r + 0.0012, 0.0050), (r, 0.0055)], 28), lean=UP)
    bow = [tube(np.array([(0, 0, r), (0.004 * s, 0.014 * s, r + 0.009), (0.003 * s, 0.026 * s, r + 0.004), (0, 0.012 * s, r + 0.0005), (0, 0, r)]), 0.0017, 6) for s in (1, -1)]
    return [(colour, join(*turned_)), (WINE if seed % 2 else VIOLET, join(tie, *bow))]


@cache
def chart_table() -> Piece:
    """Maps of the sky on a table of oak, with what one needs to read them, and more of them in a basket under it."""
    m, w, d, h, rng = Maker(), 1.34, 0.64, 0.80, np.random.default_rng(6)
    for k in range(3):
        m.add(_dyed("wood_table_worn", WORN_TOP, (0.82, 0.92, 0.86)[k], rough=0.6, wide=0.8), _slab(-w / 2, w / 2, k * d / 3 + 0.0004, (k + 1) * d / 3 - 0.0004, h - 0.026, h, 0.004))
    m.add(WORN_OAK, cased(-w / 2 + 0.014, w / 2 - 0.014, 0.014, d - 0.014, [(-0.020, h - 0.050), (0.0, h - 0.050), (0.001, h - 0.044), (0.008, h - 0.036), (0.010, h - 0.026)], True))
    m.add(WORN_OAK, *(moved(turned_leg(h - 0.040, 0.062), (x, y, 0)) for x in (0.072 - w / 2, w / 2 - 0.072) for y in (0.072, d - 0.072)), _slab(-w / 2 + 0.05, w / 2 - 0.05, 0.05, d - 0.064, h - 0.128, h - 0.040))
    for x in (-0.292, 0.292):  # two drawers
        m.put(drawer(x - 0.276, x + 0.276, d - 0.066, h - 0.122, h - 0.052, WORN_TOP, 0.016))
        m.add(BRASS, *(moved(fine.lathe([(0.0, 0.0), (0.0105, 0.0), (0.0110, 0.002), (0.0045, 0.005), (0.0045, 0.011), (0.0095, 0.016), (0.0105, 0.021), (0.0070, 0.026), (0.0, 0.027)], 24), (x + s * 0.13, d - 0.050, h - 0.087), 0, 0, -UP) for s in (1, -1)))
    m.add(WORN_OAK, *(_slab(-w / 2 + 0.07, w / 2 - 0.07, a, a + 0.1655, 0.160, 0.180, 0.003) for a in (0.070, 0.2370, 0.4040)))

    def sheet(at, turn, wide, long, skin, lift, curl):
        """A chart whose corners do not want to lie flat."""
        x, y = np.meshgrid(np.linspace(-1, 1, 29), np.linspace(-1, 1, 21))
        up = 0.0009 + lift + curl * np.clip(np.abs(x) - 0.62, 0, 1) ** 2 * (0.35 + 0.65 * np.abs(y) ** 3)
        v, f = fine.net(np.stack([x * wide / 2 * (1 + 0.004 * np.sin(9 * y)), y * long / 2, up], axis=2))
        f = f if fine.outward(v, f)[:, 2].mean() > 0 else f[:, ::-1]
        m.add(skin, *(moved(mesh, (*at, h), turn) for mesh in ((v, f), (v - (0, 0, 0.0004), f[:, ::-1]))))

    blue, ink, chalk = _dyed("Paper004", MIDNIGHT, 1.5, 0.2, rough=0.95), PEN_INK, real("Paper001", "a9a899", rough=0.95)
    sheet((0.15, 0.225), -0.16, 0.60, 0.36, blue, 0.0, 0.05)
    sheet((-0.02, 0.215), 0.07, 0.56, 0.34, PARCHMENT, 0.0014, 0.09)
    on = lambda mesh, x=0.0, y=0.0: moved(_laid(mesh, x, y, h + 0.0029), (0, 0, 0))
    middle = np.array([-0.02, 0.215])
    m.add(ink, *(on(band(circle(r, 90), circle(r + by, 90), -0.0002, 0.0002), *middle) for r, by in ((0.050, 0.0008), (0.088, 0.0008), (0.126, 0.0012), (0.1305, 0.0005))))
    line = lambda a, b, thick: moved(block((np.linalg.norm(b - a) / 2, thick, 0.0002), (0, 0, 0)), (*(a + b) / 2, h + 0.0029), math.atan2(*(b - a)[::-1]))
    round_ = lambda r, a: middle + r * np.array([math.cos(a), math.sin(a)])
    m.add(ink, *(line(round_(0.126, a), round_(0.1305, a), 0.0003) for a in np.arange(72) * math.tau / 72), *(line(round_(0.050, a), round_(0.126, a), 0.0003) for a in np.arange(12) * math.tau / 12 + 0.1))
    for _ in range(6):  # pictures in the stars
        a, far = rng.uniform(0, math.tau), rng.uniform(0.03, 0.10)
        points = [round_(far, a)]
        for _ in range(4):
            points.append(points[-1] + 0.026 * np.array([math.cos(a := a + rng.uniform(-1.1, 1.1)), math.sin(a)]))
        points = [p for p in points if np.linalg.norm(p - middle) < 0.12]
        m.add(ink, *(line(p, q, 0.0003) for p, q in zip(points, points[1:])), *(on(flat(star(4, s, 0.36 * s), 0.0, 0.0002), *p) for p, s in zip(points, rng.uniform(0.003, 0.0055, 5))))
    write, g = _handwriting(3, 7, 0.10, 0.20)
    m.add(ink, *(moved((write, g), (x, 0.215, h + 0.0030), 0.07) for x in (-0.225,)))
    m.add(chalk, *(moved(_laid(flat(star(4, s, 0.36 * s), 0.0, 0.0002)), (x, y, h + 0.0014 + 0.0006)) for x, y, s in zip(rng.uniform(0.29, 0.40, 16), rng.uniform(0.09, 0.32, 16), rng.uniform(0.003, 0.007, 16))))
    # Dividers, a compass, two rolls, and a candle to read by
    top = np.array([0.150, 0.150, h + 0.0125])
    m.add(BRASS, *(tube(np.array([top, top + (0.030 * s + 0.026, 0.062, -0.003), top + (0.046 * s + 0.040, 0.098, -0.0085)]), [0.0040, 0.0033, 0.0020], 10) for s in (1, -1)), moved(fine.lathe([(0.0, -0.006), (0.0085, -0.006), (0.0095, -0.004), (0.0095, 0.004), (0.0085, 0.006), (0.0, 0.006)], 24), top))
    m.add(SILVER, *(tube(np.array([top + (0.046 * s + 0.040, 0.098, -0.0085), top + (0.054 * s + 0.047, 0.116, -0.0098)]), [0.0016, 0.0003], 8) for s in (1, -1)))
    m.put(lighter(scan("seadogs_compass", size=(0.085, None, None), back=False, turn=-25), 0.0022), (0.345, 0.150, h + 0.0022))
    for k in range(2):
        for colour, mesh in _scroll(0.40, 0.027 - 0.003 * k, k + 3, (OLD_PAGE, PARCHMENT)[k]):
            m.add(colour, moved(mesh, (-0.455, 0.135 + 0.064 * k, h + 0.0272 - 0.003 * k), 0.14 * k))
    stick = [(0.0, 0.0), (0.046, 0.0), (0.0485, 0.002), (0.0480, 0.006), (0.0420, 0.010), (0.0300, 0.014), (0.0160, 0.020), (0.0100, 0.028), (0.0095, 0.034), (0.0135, 0.038), (0.0140, 0.042), (0.0090, 0.047), (0.0070, 0.060), (0.0095, 0.078), (0.0130, 0.086), (0.0090, 0.093), (0.0085, 0.098), (0.0290, 0.101), (0.0325, 0.105), (0.0330, 0.110), (0.0315, 0.110), (0.0290, 0.106), (0.0160, 0.105), (0.0155, 0.124), (0.0165, 0.127), (0.0140, 0.127), (0.0135, 0.112), (0.0, 0.112)]
    m.add(BRASS, moved(fine.lathe(stick, 44), (0.55, 0.14, h)), high=False)
    m.candle(0.55, 0.14, h + 0.112, 0.112, 0.0118, above=False)
    m.put(lighter(scan("wicker_basket_02", size=(0.27, 0.27, 0.22), only="wicker_basket_02_base", back=False, tint="8a6c45"), 0.004), (-0.36, 0.32, 0.180))
    for k, a in enumerate(np.arange(6) * 1.05):
        for colour, mesh in _scroll(0.35 + 0.02 * (k % 3), 0.021 + 0.002 * (k % 2), k, (OLD_PAGE, PARCHMENT)[k % 2]):
            m.add(colour, moved(moved(mesh, lean=-UP + 0.10 + 0.05 * (k % 2)), (-0.36 + 0.055 * math.cos(a), 0.32 + 0.050 * math.sin(a), 0.385), a + math.pi))
    solids = [_solid(-w / 2, w / 2, 0, d, h - 0.04, h), _solid(-w / 2 + 0.05, w / 2 - 0.05, 0.05, d - 0.05, h - 0.12, h - 0.04), _solid(-w / 2 + 0.07, w / 2 - 0.07, 0.07, d - 0.07, 0.16, 0.18), *_solid_legs(w, d, h - 0.04, 0.030, 0.07), _solid(-0.50, -0.22, 0.18, 0.46, 0.18, 0.60), _solid(-0.69 + 0.02, -0.24, 0.09, 0.26, h, h + 0.06), _solid(0.50, 0.60, 0.09, 0.19, h, h + 0.23)]
    return m.piece("charts", solids, w, d, (Spot((-0.36, d - EDGE, h), "medium"), Spot((0.02, d - EDGE, h), "medium"), Spot((0.42, d - EDGE, h), "small")), (Glow((0.53, 0.18, h + 0.42), 0.045, CANDLE_LIGHT, 8500),))


# ---------------------------------------------------------------- the library


def _links(places, link: float, wire: float) -> list[Mesh]:
    """A chain along some places, which lie 0.72 of a link apart."""
    one, found = scaled(ring(link / 2, wire, sides=12, around=5), (1.0, 0.68, 1.0)), []
    for k, (a, b) in enumerate(zip(places, places[1:])):
        x, y, z = (b - a) / np.linalg.norm(b - a)
        found.append(moved(moved(moved(one, roll=UP * (k % 2)), lean=-math.asin(z)), (a + b) / 2, math.atan2(y, x)))
    return found


# The cloths of the shared books, dyed as in a school of magic but long ago: violet, green, blue, wine, teal, ochre. And how the books are bound that lie about.
DYES = {old._replace(lay="own"): old._replace(lay="own", **dict(zip(("red", "green", "blue"), paint(c)[:3]))) for old, c in zip(CLOTHS, ("352e3b", "323a31", "2f3541", "452a2a", "313a38", "594a33"))}
BOUND = [real("brown_leather" if i % 2 else "Leather026", c, rough=0.62, wide=0.3) for i, c in enumerate(("3b3041", "4a3322", "2f3a31", "5a4630", "4a2a2a", "33291f", "2f3745"))]


@cache
def tall_case(seed: int = 0, wide: float = 1.0, ladder: bool = False, chained: bool = False) -> Piece:
    """Books up to the ceiling, bound in the cloths and leathers of the school. Some cases have a ladder on wheels that hangs from a rail, others are locked with a chain."""
    m, rng, w, d, h = Maker(), np.random.default_rng([seed, 41]), wide / 2, 0.32, 2.28
    posts = (-w / 3, w / 3) if wide > 1.5 else (0.0,)
    levels = (0.09, 0.47, 0.82, 1.17, 1.50, 1.82)
    _case(m, w, d, h, levels, posts, ("moon", "star", "eye", "flame", "leaf")[seed % 5], 0.24)
    ends, rolls = [-w, *posts, w], [tuple(rng.integers((2, 0), (6, len(posts) + 1))) for _ in range(1 + (seed % 3 == 0))]
    for k, (z, top) in enumerate(zip(levels, (*levels[1:], h - 0.045))):
        for b, (x0, x1) in enumerate(zip(ends, ends[1:])):
            x0 += 0.026
            if (k, b) in rolls:  # a heap of parchments among them
                for row, count in enumerate((4, 3, 2)):
                    for i in range(count):
                        for colour, mesh in _scroll(0.22 + 0.02 * ((i + row) % 3), 0.0225, 3 * row + i, (OLD_PAGE, PARCHMENT, PAPER)[(i + row) % 3]):
                            m.add(colour, moved(mesh, (x0 + 0.028 + 0.047 * (i + row / 2), d - 0.165, z + 0.0235 + 0.0405 * row), UP + 0.05 * math.sin(7 * i + row)))
                x0 += 0.215
            m.put([Part(mesh, DYES.get(colour, colour)) for mesh, colour in books(x0, x1 - 0.026, d - 0.040, z, top - z - 0.040, rng)], high=z > CUT - 0.07)
    solids = [_solid(-w - 0.022, w + 0.022, 0, d, 0, h)]
    if chained:  # two chains that cross in front of it, and a lock
        for z0, z1 in ((0.95, 1.75), (1.75, 0.95)):
            t = np.linspace(0, 1, 400)
            line = np.column_stack([-w + 2 * w * t, d + 0.014 + 0.016 * np.sin(np.pi * t), z0 + (z1 - z0) * t - 0.10 * np.sin(np.pi * t)])
            far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
            places = np.column_stack([np.interp(np.linspace(0, far[-1], round(far[-1] / 0.036) + 1), far, line[:, axis]) for axis in range(3)])
            m.add(IRON, *_links(places, 0.050, 0.0042), high=True)
            m.add(IRON, *(moved(tube([(0, -0.006, 0), (0, 0.010, 0), (0, 0.022, 0.008), (0, 0.016, 0.020), (0, 0.004, 0.018)], 0.0045, 8), (s * w, d, z + 0.004)) for s, z in ((-1, z0), (1, z1))), high=True)
        plate = [(-0.050, 1.196), (-0.030, 1.186), (0.0, 1.180), (0.030, 1.186), (0.050, 1.196), (0.053, 1.250), (0.046, 1.284), (-0.046, 1.284), (-0.053, 1.250)]
        m.add(IRON, flat(plate, d + 0.052, 0.013), *(flat(np.array(plate) * 0.99 + (0, 0.0123), d + 0.052 + s * 0.0145, 0.0020) for s in (1, -1)), tube(curve([(-0.031, 0, 1.276), (-0.032, 0, 1.318), (-0.020, 0, 1.350), (0, 0, 1.360), (0.020, 0, 1.350), (0.032, 0, 1.318), (0.031, 0, 1.276)], 26) + (0, d + 0.052, 0), 0.0078, 12), high=True)
        m.add(BRASS, flat(circle(0.017, 25)[:-1] * (0.8, 1.0) + (0, 1.234), d + 0.0695, 0.0012), *(moved(scaled(_nail(0.0055), (1, 1, 0.5)), (x, d + 0.068, z), 0, 0, -UP) for x, z in ((-0.040, 1.206), (0.040, 1.206), (-0.038, 1.272), (0.038, 1.272))), high=True)
        m.add(DARK, disc(0.0042, d + 0.070, d + 0.0712, (0, 1.238), 14), flat([(-0.0020, 1.238), (0.0020, 1.238), (0.0034, 1.224), (-0.0034, 1.224)], d + 0.0706, 0.0006), high=True)
    if ladder:
        foot, top = 0.84, 2.14
        at = lambda s, t: np.array([s * 0.19, d + 0.03 + (foot - d - 0.03) * (1 - t), top * t])
        way = at(0, 1) - at(0, 0)
        lean = math.atan2(way[1], way[2])
        for s in (1, -1):
            m.put([Part(moved(rounded_block((0.0125, 0.026, np.linalg.norm(way) / 2 + 0.010), 0.004), at(s, 0.514), 0, 0, -lean), WORN_TOP)])
            m.add(IRON, moved(fine.lathe([(0.0, -0.009), (0.026, -0.009), (0.029, -0.007), (0.027, 0.0), (0.029, 0.007), (0.026, 0.009), (0.0, 0.009)], 32), at(s, 0.0) + (0, 0.004, 0.029), 0, UP), *(_slab(s * 0.19 + a - 0.0015, s * 0.19 + a + 0.0015, foot - 0.014, foot + 0.020, 0.018, 0.085) for a in (-0.0145, 0.0145)))
            m.add(BRASS, tube(curve([at(s, 0.965) + (0, 0.010, 0), at(s, 1.0) + (0, 0.004, 0.012), (s * 0.19, d + 0.030, top + 0.040), (s * 0.19, d + 0.013, top + 0.036), (s * 0.19, d + 0.010, top + 0.016)], 18), 0.0055, 10), high=True)
        for t in np.linspace(0.10, 0.92, 8):
            rung = fine.lathe([(0.0, -0.182), (0.0095, -0.182), (0.0105, -0.150), (0.0140, -0.060), (0.0145, 0.0), (0.0140, 0.060), (0.0105, 0.150), (0.0095, 0.182), (0.0, 0.182)], 20)
            m.add(WORN_TOP, moved(rung, at(0, t), 0, UP), high=top * t > CUT)
        m.add(BRASS, moved(cylinder(0.0095, w + 0.004, sides=20), (0, d + 0.020, top + 0.024), 0, UP), *(tube([(x, d - 0.012, top + 0.024), (x, d + 0.020, top + 0.024)], 0.0065, 10) for x in (-w, *posts, w)), *(ellipsoid((0.014, 0.014, 0.014), (s * (w + 0.008), d + 0.020, top + 0.024), 10, 16) for s in (1, -1)), high=True)
        solids += [_solid(-0.21, 0.21, d + (foot - d) * (1 - (k + 1) / 5), d + 0.05 + (foot - d) * (1 - k / 5), top * k / 5, top * (k + 1) / 5) for k in range(5)]
    return m.piece("tall case", solids, wide, d)


@cache
def lectern() -> Piece:
    """A big old book on a turned stand of oak, chained to it, under a lantern that hangs from the ceiling."""
    m, y, lean = Maker(), 0.30, 0.42
    m.add(WORN_OAK, cased(-0.215, 0.215, y - 0.215, y + 0.215, [(-0.03, 0.018), (0.010, 0.018), (0.015, 0.024), (0.015, 0.044), (0.010, 0.050), (0.0, 0.054), (-0.006, 0.066), (-0.024, 0.078), (-0.030, 0.090), (-0.050, 0.098), (-0.090, 0.102), (-0.215, 0.102)], True))
    m.add(WORN_OAK, *(moved(fine.lathe([(0.0, 0.0), (0.020, 0.0), (0.028, 0.006), (0.028, 0.013), (0.020, 0.020), (0.0, 0.020)], 24), (sx * 0.18, y + sy * 0.18, 0)) for sx in (1, -1) for sy in (1, -1)))
    stem = curve([(0.086, 0.100), (0.090, 0.114), (0.074, 0.130), (0.053, 0.165), (0.043, 0.240), (0.048, 0.330), (0.063, 0.430), (0.061, 0.510), (0.045, 0.580), (0.038, 0.660), (0.041, 0.740), (0.053, 0.800), (0.074, 0.860), (0.078, 0.900), (0.070, 0.930)], 44)
    m.add(WORN_OAK, moved(fine.lathe([(0.0, 0.100), *stem, (0.0, 0.930)], 44), (0, y, 0)), *(ring(r, wire, (0, y, z), 44, 8) for r, wire, z in ((0.050, 0.0085, 0.158), (0.047, 0.0075, 0.575), (0.040, 0.0080, 0.728))), high=False)
    on = lambda mesh: moved(mesh, (0, y + 0.02, 1.02), 0, 0, -lean)
    m.add(WORN_OAK, on(cased(-0.352, 0.352, -0.240, 0.240, [(-0.012, -0.040), (-0.004, -0.038), (0.0, -0.030), (0.002, -0.020), (0.008, -0.014), (0.008, -0.004), (0.004, 0.0), (-0.24, 0.0)], True)), on(moulding([(0.226, -0.002), (0.248, -0.002), (0.250, 0.020), (0.246, 0.030), (0.238, 0.034), (0.230, 0.030), (0.226, 0.020)], -0.350, 0.350)), high=False)
    m.add(WORN_OAK, *(sawn([(y + 0.040, 0.925), (y + 0.155, 0.935), (y + 0.150, 0.918), (y + 0.115, 0.890), (y + 0.085, 0.845), (y + 0.060, 0.800), (y + 0.040, 0.790)], x - 0.012, x + 0.012, 0.003) for x in (-0.024, 0.024)), high=False)
    for colour, mesh in _open_book((0, 0, 0.0), 0.60, 0.42, math.pi, WINE, thick=0.050):
        m.add(colour, on(mesh), high=False)
    corner = np.array([(0.0, 0.0), (0.060, 0.0), (0.046, 0.010), (0.022, 0.016), (0.016, 0.022), (0.010, 0.046), (0.0, 0.060)])
    for sx in (1, -1):  # brass on the corners of its cover
        for sy in (1, -1):
            p = (0.309 * sx, 0.218 * sy) - corner * (sx, sy)
            m.add(BRASS, on(prism(p if sx * sy > 0 else p[::-1], 0.0, 0.0048)), high=False)
    # Its chain, and the lantern over it
    line = curve([(0.300, y + 0.10, 0.985), (0.345, y + 0.09, 0.86), (0.310, y + 0.05, 0.62), (0.19, y + 0.02, 0.60), (0.075, y, 0.735)], 200)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    places = np.column_stack([np.interp(np.linspace(0, far[-1], round(far[-1] / 0.021) + 1), far, line[:, axis]) for axis in range(3)])
    m.add(IRON, *_links(places, 0.030, 0.0026), ring(0.043, 0.0050, (0, y, 0.742), 48, 10), high=False)
    _cage(m, IRON, WARM, 0.088, 1.800, 0.150, y + 0.12, 4, True)
    m.add(IRON, *chain((0, y + 0.12, 2.030), (0, y + 0.12, 2.60), 0.030, 0.0026), high=True)
    solids = [_solid(-0.23, 0.23, y - 0.23, y + 0.23, 0, 0.10), _solid(-0.06, 0.06, y - 0.06, y + 0.06, 0.10, 0.95), Box((0.36, 0.24, 0.10), (0, y + 0.02, 1.02))]
    return m.piece("lectern", solids, 0.74, 0.62, (), (Glow((0, y + 0.14, 1.70), 0.03, CANDLE_LIGHT, 27000),))


@cache
def reading_table(lamp: Paint = paint("12311f", rough=0.08, coat=1.0, glow=0.03)) -> Piece:
    """A table of oak with leather on it, two lamps with shades of green glass, and two chairs behind it. It stands free."""
    m, w, y0, d, h = Maker(), 1.40, 0.50, 1.20, 0.76
    m.add(WORN_OAK, cased(-w / 2 + 0.010, w / 2 - 0.010, y0 + 0.010, d - 0.010, [(-0.060, h - 0.046), (-0.030, h - 0.044), (-0.020, h - 0.036), (0.0, h - 0.030), (0.008, h - 0.024), (0.010, h - 0.014), (0.007, h - 0.003), (0.002, h), (-0.35, h)], True))
    m.add(real("Leather026", "242e27", rough=0.58, wide=0.4), _slab(-w / 2 + 0.070, w / 2 - 0.070, y0 + 0.070, d - 0.070, h, h + 0.0015))
    for edge, thick in ((0.082, 0.0014), (0.088, 0.0005)):  # tooled in gold
        a, b, c, e = -w / 2 + edge, w / 2 - edge, y0 + edge, d - edge
        m.add(GOLD, *(_slab(p - thick, q + thick, r - thick, s + thick, h + 0.0014, h + 0.0017) for p, q, r, s in ((a, b, c, c), (a, b, e, e), (a, a, c, e), (b, b, c, e))))
    m.add(WORN_OAK, *(_slab(-w / 2 + 0.05, w / 2 - 0.05, a, a + 0.022, h - 0.110, h - 0.040, 0.003) for a in (y0 + 0.05, d - 0.072)), _slab(-w / 2 + 0.12, w / 2 - 0.12, (y0 + d) / 2 - 0.045, (y0 + d) / 2 + 0.045, 0.100, 0.128, 0.004))
    solids = [_solid(-w / 2, w / 2, y0, d, h - 0.04, h), _solid(-w / 2 + 0.05, w / 2 - 0.05, y0 + 0.05, d - 0.05, h - 0.11, h - 0.04)]
    side = [(0.350, 0.0), (0.350, 0.030), (0.322, 0.052), (0.285, 0.066), (0.268, 0.100), (0.262, 0.180), (0.270, 0.260), (0.282, 0.330), (0.270, 0.400), (0.262, 0.480), (0.272, 0.560), (0.300, 0.605), (0.312, 0.630), (0.312, h - 0.045)]
    for x in (-w / 2 + 0.09, w / 2 - 0.09):  # its ends, with a pointed hole like that of a church
        half = [(0.35 + s * (p - 0.02), z) for s in (1, -1) for p, z in side[::s]]
        whole = [(y0 + p, z) for p, z in half]
        hole = np.array(arch(0.075, 0.16, 0.36, 0.15, 10)) + (y0 + 0.35, 0)
        m.add(WORN_OAK, sawn(whole, x - 0.022, x + 0.022, 0.004), *(_slab(x + s * 0.028 - 0.006, x + s * 0.028 + 0.006, y0 + 0.055, d - 0.055, 0.010, 0.058, 0.004) for s in (1, -1)))
        m.add(OLD_OAK, *(moved(flat(hole - (y0 + 0.35, 0), 0.0, 0.0006), (x + s * 0.0222, y0 + 0.35, 0), UP) for s in (1, -1)))
        solids.append(_solid(x - 0.04, x + 0.04, y0 + 0.02, d - 0.02, 0, h - 0.10))
    chair = lighter(scan("gallinera_chair", size=(0.43, 0.41, 1.05), back=False, tint="4a3526", rough=0.6), 0.005)
    for x, turn in ((-0.36, 0.05), (0.36, -0.03)):
        m.put(chair, (x, 0.285, 0), turn, high=False)
        solids += [_solid(x - 0.21, x + 0.21, 0.08, 0.48, 0, 0.485), _solid(x - 0.20, x + 0.20, 0.08, 0.11, 0.485, 1.05)]
    z, a = h + 0.0015, np.linspace(-0.22, math.pi + 0.22, 30)
    stand = [(0.0, 0.0), (0.0620, 0.0), (0.0640, 0.003), (0.0630, 0.008), (0.0540, 0.013), (0.0400, 0.016), (0.0260, 0.021), (0.0140, 0.032), (0.0100, 0.046), (0.0140, 0.052), (0.0145, 0.057), (0.0095, 0.062), (0.0080, 0.080), (0.0105, 0.105), (0.0125, 0.120), (0.0090, 0.135), (0.0070, 0.160), (0.0100, 0.168), (0.0070, 0.176), (0.0065, 0.205), (0.0, 0.207)]
    for s in (1, -1):
        x, y = s * 0.33, y0 + 0.13
        m.add(BRASS, moved(fine.lathe(stand, 40), (x, y, z)), tube(curve([(x, y, z + 0.200), (x, y + 0.004, z + 0.236), (x, y + 0.026, z + 0.254), (x, y + 0.050, z + 0.244)], 18), 0.0050, 10), moved(fine.lathe([(0.0, 0.0), (0.012, 0.0), (0.014, 0.003), (0.010, 0.007), (0.007, 0.012), (0.0, 0.014)], 24), (x, y + 0.050, z + 0.2385)), high=False)
        shade = lambda wide, high_, long, back: fine.net(np.stack([np.column_stack([np.full(30, x + side_ * long * (0.88 + 0.12 * np.sin(np.clip(a, 0, math.pi)) ** 0.5)), y + 0.050 - wide * np.cos(a), z + 0.183 + high_ * np.sin(a)])[::back] for side_ in np.linspace(-1, 1, 9)]))
        for wide, high_, paint_, back in ((0.066, 0.056, lamp, 1), (0.0635, 0.0535, paint("d9cfa8", rough=0.5, glow=1.5), -1)):
            v, f = shade(wide, high_, 0.128 if back > 0 else 0.1265, 1)
            out = (fine.outward(v, f) * (v - (x, y + 0.05, z + 0.185))).sum()
            m.add(paint_, (v, f if out * back > 0 else f[:, ::-1]), high=False)
        for end in (-1, 1):  # its ends are closed, and bound with brass
            ring_ = np.column_stack([np.full(30, x + end * 0.1270), y + 0.050 - 0.066 * np.cos(a), z + 0.183 + 0.056 * np.sin(a)])
            m.add(BRASS, tube(ring_, 0.0020, 8), high=False)
            m.add(lamp, moved(upright(np.column_stack([-0.066 * np.cos(a), 0.056 * np.sin(a)])[::-1], 0.0008), (x + end * 0.1262, y + 0.050, z + 0.183), UP), high=False)
        m.add(paint("ffdca0", glow=6.0), moved(cylinder(0.0085, 0.060, sides=14), (x, y + 0.050, z + 0.206), 0, UP), high=False)
        m.add(BRASS, *(moved(cylinder(0.0105, 0.014, sides=16), (x + e * 0.066, y + 0.050, z + 0.206), 0, UP) for e in (1, -1)), tube([(x + 0.05, y + 0.082, z + 0.205), (x + 0.05, y + 0.082, z + 0.120)], 0.0008, 6), ellipsoid((0.0035, 0.0035, 0.0055), (x + 0.05, y + 0.082, z + 0.116), 8, 12), high=False)
        solids.append(_solid(x - 0.13, x + 0.13, y - 0.05, y + 0.12, h + 0.17, h + 0.25))
        solids.append(_solid(x - 0.05, x + 0.05, y - 0.05, y + 0.05, h, h + 0.17))
    z = h
    for colour, mesh in _open_book((0.0, y0 + 0.24, z + 0.0015), 0.34, 0.24, 0.10, BOOKS[0], thick=0.020):
        m.add(colour, mesh)
    solids.append(_solid(-0.18, 0.18, y0 + 0.11, y0 + 0.37, z, z + 0.026))
    spots = (Spot((-0.45, d - EDGE, z + 0.0015), "small"), Spot((0.0, d - EDGE + 0.02, z + 0.0015), "tiny"), Spot((0.45, d - EDGE, z + 0.0015), "small"))
    return m.piece("reading table", solids, w, d, spots, tuple(Glow((s * 0.33, y0 + 0.26, z + 0.12), 0.035, (1.0, 0.86, 0.58), 9000) for s in (1, -1)))


@cache
def book_tower(seed: int = 0, count: int = 15) -> Piece:
    """Books on books, and a candle on top. Seen from its middle."""
    m, rng, z = Maker(), np.random.default_rng([seed, 23]), 0.0
    for k in range(count):
        thick, half = rng.uniform(0.034, 0.062), (rng.uniform(0.115, 0.15) - 0.002 * k, rng.uniform(0.085, 0.11) - 0.0015 * k)
        turn, x, y = rng.uniform(-0.5, 0.5), 0.012 * math.sin(0.6 * k + seed), 0.012 * math.cos(0.5 * k)
        colour = BOUND[rng.integers(len(BOUND))]
        m.put(_closed_book(2 * half[0], 2 * half[1], thick, colour, 7 * k + seed), (x, y, z), turn + (0, 2, 1, 2, 3, 0, 2)[(k + seed) % 7] * UP, high=False)
        z += thick
    m.add(BRASS, moved(fine.lathe([(0.0, 0.0), (0.034, 0.0), (0.040, 0.002), (0.052, 0.006), (0.057, 0.011), (0.0565, 0.0125), (0.050, 0.009), (0.038, 0.0045), (0.018, 0.004), (0.0175, 0.016), (0.0185, 0.018), (0.0160, 0.018), (0.0155, 0.005), (0.0, 0.005)], 48), (0, 0, z)), moved(ring(0.013, 0.0022, sides=26, around=8), (0.066, 0, z + 0.012), 0, 0, UP), high=False)
    m.candle(0, 0, z + 0.005, 0.095, 0.0150, above=False)
    return m.piece("pile of books", [Box((0.13, 0.12, z / 2), (0, 0, z / 2))], 0.3, 0.3, (), (Glow((0, 0, z + 0.34), 0.04, CANDLE_LIGHT, 6500),))


@cache
def flying_books(seed: int = 0) -> Piece:
    """Open books that flap about under the ceiling, with leaves that lag behind their covers. Seen from the middle of the room."""
    m, rng = Maker(), np.random.default_rng([seed, 29])

    def leaf(side, near, far, long, foot, bow, thick, wave=0.0):
        """A sheet that starts at the back of a book at the angle `near` and has bent to `far` at its edge, seen from both sides."""
        t, v = np.linspace(0, 1, 14), np.linspace(-1, 1, 7)
        a = near + (far - near) * t**1.4
        x, z = (np.concatenate([[0], np.cumsum(turn(a[:-1]) * np.diff(t) * long)]) for turn in (np.cos, np.sin))
        grid = np.stack([np.broadcast_to(side * (x + 0.004), (7, 14)), np.broadcast_to(v[:, None] * bow, (7, 14)), foot + z + wave * np.sin(3 * v[:, None] + 4 * t) * t**2], axis=2)
        front, back = fine.net(grid), fine.net(grid[::-1] - (0, 0, thick))
        return front, back

    for k, (x, y, z) in enumerate(((-1.25, 0.95, 2.12), (1.05, 1.35, 1.98), (1.30, -1.05, 2.16), (-0.90, -1.40, 2.02), (0.25, 0.75, 2.22))):
        yaw, up, at = rng.uniform(0, 6.28), rng.uniform(0.35, 0.75), (x, y, z)
        for s in (1, -1):
            for colour, meshes in ((BOUND[2 * k % len(BOUND)], leaf(s, up - 0.08, up + 0.10, 0.176, 0.0, 0.122, 0.0032)), (PAGE_EDGES, leaf(s, up + 0.05, up + 0.16, 0.166, 0.010, 0.116, 0.0085)), (OLD_PAGE, [mesh for i in range(6) for mesh in leaf(s, up + 0.10 + 0.13 * i, up + 0.02 + 0.10 * i + rng.uniform(-0.10, 0.16), 0.164, 0.011, 0.1155, 0.0004, 0.006)])):
                m.add(colour, *(moved(mesh, at, yaw, 0.15, 0.12) for mesh in meshes))
        spine = np.linspace(-1.1, 1.1, 9)
        m.add(BOUND[2 * k % len(BOUND)], *(moved(fine.net(np.stack([np.column_stack([0.010 * np.sin(spine), np.full(9, end * 0.122), 0.0045 - (0.010 + by) * np.cos(spine)]) for end in ((-1, 1) if by else (1, -1))])), at, yaw, 0.15, 0.12) for by in (0.0, 0.002)))
        ribbon = curve([(0, -0.10, 0.012), (0.004, -0.135, 0.004), (0.014, -0.150, -0.050), (0.004, -0.158, -0.110)], 16)
        strip = fine.net(np.stack([ribbon - (0.004, 0, 0), ribbon + (0.004, 0, 0)], axis=1))
        m.add(WINE, *(moved(mesh, at, yaw, 0.15, 0.12) for mesh in (strip, (strip[0], strip[1][:, ::-1]))))
    return m.piece("flying books")


# ---------------------------------------------------------------- the hall of fame


# What is cast, turned and carved for it is in trophies.py.


@cache
def cups(wide: float = 1.70, seed: int = 0) -> Piece:
    """An open cabinet of old oak with everything the school has ever won."""
    m, rng, w, d, h, deep, top = Maker(), np.random.default_rng([seed, 37]), wide / 2, 0.42, 0.80, 0.34, 2.08
    m.slab(OLD_OAK, 0.006 - w, w - 0.006, 0, d - 0.036, 0.02, h - 0.03)
    m.put(_panels(-w, w, d - 0.036, 0.07, h - 0.036, 4), high=False)
    for i in range(4):
        x = -w + wide / 4 * (i + 0.5)
        m.add(GOLD, *sign(("moon", "star", "flame", "leaf")[i], 0.052, d - 0.0245, (x + 0.012, 0.405)))
        m.add(BRASS, moved(fine.lathe([(0.0, 0.0), (0.011, 0.0), (0.011, 0.002), (0.0045, 0.004), (0.0045, 0.010), (0.0095, 0.015), (0.0105, 0.020), (0.0070, 0.025), (0.0, 0.026)], 24), (x + 0.176 * (1 - 2 * (i % 2)), d - 0.017, 0.52), roll=-UP))
    m.add(WORN_OAK, cased(-w - 0.004, w + 0.004, 0, d - 0.022, [(0.018, 0.0), (0.018, 0.052), (0.014, 0.060), (0.006, 0.068), (0.0, 0.074)]), cased(-w, w, 0, d - 0.022, [(0.0, h - 0.040), (0.004, h - 0.036), (0.008, h - 0.028), (0.020, h - 0.020), (0.022, h - 0.008), (0.018, h - 0.002), (0.012, h), (0.0, h)]))
    case = Maker()
    _case(case, w, deep, top - h, (0.075, 0.42, 0.85), (0.0,), "star" if seed % 2 else "moon", 0.24)
    case = case.piece("case")
    m.put([*case.model, *case.high], (0, 0, h))
    kinds = [str(k) for k in rng.permutation(trophies.PRIZES)] * 4
    for z, high in ((h + 0.075, 0.285), (h + 0.42, 0.365), (h + 0.85, 0.325)):
        for middle in (-w / 2, w / 2):
            row, room, tried = [], w - 0.085, 0
            while room > 0.13 and tried < 9:
                kind, tall = kinds.pop(0), round(high * rng.uniform(0.66, 0.98), 2)
                kinds.append(kind)
                model, across = trophies.prize(kind, tall, int(rng.choice(4, p=(0.42, 0.24, 0.24, 0.10))), int(rng.integers(3)))
                tried += 1
                if across + 0.015 < room:
                    row.append((model, across))
                    room -= across + 0.015
            x, step = middle - (w - 0.085) / 2, room / len(row) + 0.015
            for model, across in row:
                m.put(model, (x + step / 2 + across / 2, 0.165 + rng.uniform(-0.015, 0.02), z), rng.uniform(-0.12, 0.12))
                x += across + step
    wall_candles(m, 0.0, 1.50, deep - 0.002)
    glows = tuple(Glow((s * 0.105, deep + 0.116, 1.52 + high), 0.018, CANDLE_LIGHT, 36000) for s, high in ((-1, 0.105), (1, 0.078)))
    return m.piece("cups", [_solid(-w - 0.02, w + 0.02, 0, d, 0, h), _solid(-w, w, 0, deep, h, top)], wide, d, (), glows)


@cache
def dragon_skull(middle: float = 1.78) -> Piece:
    """The skull of a dragon on a board at the wall, between two pairs of candles."""
    m, z = Maker(), middle
    m.put(trophies.dragon_skull(), (0, 0, z), high=True)
    for s in (1, -1):
        wall_candles(m, s * 0.56, z - 0.36)
    glows = tuple(Glow((s * 0.56 - 0.105, 0.118, z - 0.235), 0.018, CANDLE_LIGHT, 36000) for s in (1, -1))
    return m.piece("dragon skull", [_solid(-0.20, 0.20, 0, 0.58, z - 0.24, z + 0.18)], 1.1, 0.6, (), glows)


@cache
def griffin() -> Piece:
    """A griffin of old bronze that sits on a block of stone, with candles at its feet."""
    m, y, z = Maker(), 0.42, 0.47
    m.slab(STONE_DARK, -0.42, 0.42, 0, 0.84, 0, 0.085)
    m.add(STONE, cased(-0.36, 0.36, 0.06, 0.78, [(0.045, 0.086), (0.045, 0.104), (0.034, 0.112), (0.028, 0.124), (0.014, 0.132), (0.0, 0.142)], True))
    m.add(STONE, _slab(-0.36, 0.36, 0.06, 0.78, 0.086, 0.400))
    m.add(STONE_LIGHT, framed(RAISED, -0.300, 0.300, 0.160, 0.384, 0.78))
    m.add(STONE, cased(-0.36, 0.36, 0.06, 0.78, [(0.0, 0.394), (0.008, 0.398), (0.020, 0.412), (0.034, 0.420), (0.036, 0.428), (0.036, 0.460), (0.030, z - 0.001), (0.0, z)], True))
    m.add(GOLD, *sign("star", 0.070, 0.788, (0, 0.272), 0.005))
    m.put(trophies.griffin(), (0, y, z))
    flames = []
    for x, at, high, r in ((0.330, 0.730, 0.115, 0.017), (0.280, 0.768, 0.066, 0.014), (0.345, 0.655, 0.048, 0.015), (-0.325, 0.735, 0.082, 0.016), (-0.270, 0.765, 0.128, 0.015)):
        m.candle(x, at, z, high, r, above=False)
        flames.append((x, at, z + high + 0.020))
    glows = tuple(Glow(at, 0.018, CANDLE_LIGHT, 26000) for at in (flames[0], flames[4]))
    solids = [_solid(-0.40, 0.40, 0, 0.82, 0, 0.47), _solid(-0.24, 0.24, y - 0.34, y + 0.30, 0.47, z + 0.60), _solid(-0.12, 0.12, y - 0.05, y + 0.26, z + 0.60, z + 1.05), _solid(-0.46, 0.46, y - 0.30, y - 0.06, z + 0.60, z + 1.05)]
    return m.piece("griffin", solids, 0.84, 0.84, (), glows)


@cache
def portraits(seed: int = 0) -> Piece:
    """Three masters of old in oval frames, and under each a plate with the years when he was one."""
    from haul.places.manor_rooms import portrait  # painted as those of the manor are

    m = Maker()
    for k, (x, z, size) in enumerate(((-0.62, 1.72, 0.27), (0.0, 1.84, 0.31), (0.62, 1.72, 0.27))):
        painted = portrait(((3, 7, 2), (13, 10, 0), (6, 3, 16))[seed % 3][k], 1.52 * size, 2 * size, z, True)
        m.put([*painted.model, *painted.high], (x, 0, 0), high=True)
        m.put(trophies._plate_of(("MCDXII", "MDCVI", "MDLX", "MDCCXI", "MCDLX", "MDCLI")[(k + 2 * seed) % 6], 0.014, (x, 0, z - size - 0.145)), high=True)
    return m.piece("portraits", (), 1.6, 0.06)


@cache
def show_column(high: float = 0.86) -> Piece:
    """A column of marble with a cushion on it, for the finest thing in a room. Seen from its middle."""
    m, marble = Maker(), real("Marble020", "b5ad9f", rough=0.32, coat=0.25, wide=0.8)
    m.add(marble, cased(-0.19, 0.19, -0.19, 0.19, [(-0.002, 0.0), (0.0, 0.003), (0.0, 0.056), (-0.004, 0.061), (-0.012, 0.064), (-0.018, 0.070)], True), high=False)
    m.put(art.on_all_sides(trophies.marble_shaft(0.068, high - 0.100), marble), high=False)
    m.add(marble, cased(-0.17, 0.17, -0.17, 0.17, [(-0.026, high - 0.112), (-0.022, high - 0.106), (-0.008, high - 0.098), (0.0, high - 0.092), (0.0, high - 0.062), (-0.003, high - 0.056), (-0.010, high - 0.054)], True), high=False)
    m.put(trophies.velvet_cushion(0.148, 0.054, WINE, THREAD), (0, 0, high - 0.054), high=False)
    solids = [Box((0.19, 0.19, 0.035), (0, 0, 0.035)), Box((0.11, 0.11, high / 2 - 0.05), (0, 0, high / 2 - 0.05)), Box((0.17, 0.17, 0.055), (0, 0, high - 0.055))]
    return m.piece("column", solids, 0.38, 0.38, (Spot((0, 0, high), "tiny"),))


# ---------------------------------------------------------------- the greenhouse
# What it is made of is in glasshouse.py.

OLD_IRON = real("worn_metal_green", "35423a", rough=0.5, wide=0.7, lay="upright")
GREY_BOARDS = [real("weathered_planks", c, rough=0.9, wide=0.8) for c in ("5f5546", "544a3c", "6a5f4e")]
MOONLIGHT, POND_LIGHT = (0.60, 0.76, 1.0), (0.45, 0.95, 0.80)


@cache
def glass_wall(number: int = 0, wood: str = "winter_forest", lit: float = 0.0) -> Piece:
    """A part of a wall of old panes in iron, with a wood in the snow behind it. The four of a wall see one wood together."""
    m, w, foot, bays = Maker(), 0.73, 0.52, 3
    m.put([g.night(wood, (number / 4, (number + 1) / 4), -w, w, foot - 0.02, 2.56, 0.002, 0.55, "3b5074")])
    m.put(g.glazed(-w, w, foot, 1.80, 0.60, bays, 1 + number % 2, (0.86, 1.18, 1.50), True, OLD_IRON, 40 + number, ((number % 3, 0, 3),), 0.034))
    m.put(g.plinth(-w, w, 0.11, foot, (STONE_DARK, STONE, STONE_DARK), STONE_LIGHT, 60 + number))
    for i in range(bays + 1):
        m.put(g.column(2.50 - foot, 0.0145, OLD_IRON), (min(max(-w + 2 * w * i / bays, -w + 0.020), w - 0.020), 0.070, foot))
    m.add(OLD_IRON, moulding([(-0.02, 2.48), (0.082, 2.48), (0.088, 2.486), (0.090, 2.502), (0.096, 2.514), (0.106, 2.524), (0.110, 2.548), (0.118, 2.562), (0.120, 2.598), (-0.02, 2.598)], -w, w))
    lines = [[(w - 0.03, 0.10, foot + 0.02), (w - 0.06, 0.09, 1.15), (w - 0.02, 0.10, 1.75), (w - 0.22, 0.12, 2.44)], [(0.24, 0.12, 2.47), (0.26, 0.11, 2.12)], [(-w + 0.10, 0.12, 2.47), (-w + 0.04, 0.10, 2.05), (-w + 0.07, 0.10, 1.70)]]
    m.put(g.creeping(g.IVY if number % 2 else g.CREEPER, lines[number % 2 :], 70 + number, (0.045, 0.085), 0.032))
    glows = (Glow((0, 0.42, 2.10), 0.020, MOONLIGHT, 16.0 * lit),) if lit else ()
    return m.piece("glass wall", [_solid(-w, w, 0, 0.13, 0, foot)], 2 * w, 0.14, (), glows)


@cache
def plant_bench(seed: int = 0, wide: float = 1.50) -> Piece:
    """A bench of old boards with pots, in which grows what grows nowhere else."""
    m, rng, w, d, h = Maker(), np.random.default_rng([seed, 53]), wide / 2, 0.58, 0.78
    for k, y0 in enumerate(np.linspace(0, d - 0.112, 5)):
        m.slab(GREY_BOARDS[(k + seed) % 3], -w + rng.uniform(-0.005, 0.004), w + rng.uniform(-0.004, 0.005), y0, y0 + 0.108, h - 0.03, h - rng.uniform(0, 0.0015), 0.003)
    for x in (-w + 0.06, w - 0.06):
        for y in (0.055, d - 0.055):
            m.slab(GREY_BOARDS[1], x - 0.03, x + 0.03, y - 0.027, y + 0.027, 0.0, h - 0.03, 0.003)
        m.slab(GREY_BOARDS[2], x - 0.022, x + 0.022, 0.05, d - 0.05, h - 0.10, h - 0.032, 0.003)
        m.slab(GREY_BOARDS[0], x - 0.022, x + 0.022, 0.05, d - 0.05, 0.17, 0.219, 0.003)
    for k, y0 in enumerate((0.05, 0.195, 0.342)):
        m.slab(GREY_BOARDS[k], -w + 0.03, w - 0.03, y0, y0 + 0.140, 0.22, 0.25, 0.003)
    m.slab(GREY_BOARDS[2], -w + 0.01, w - 0.01, d - 0.045, d - 0.022, h - 0.105, h - 0.031, 0.003)
    solids = [_solid(-w, w, 0, d, h - 0.03, h), _solid(-w + 0.06, w - 0.06, 0.05, d - 0.08, 0.22, 0.25), *(_solid(x - 0.03, x + 0.03, 0.03, d - 0.03, 0, h - 0.03) for x in (-w + 0.06, w - 0.06))]
    clays = ("8a5a42", "7d5641", "96694d", "6d5a4a")
    for k, x in enumerate(np.linspace(-w + 0.22, w - 0.22, 5)):
        size = rng.uniform(0.070, 0.095)
        kind = ("", "small fern", "", "calathea c", "anthurium c")[(k + 2 * seed) % 5]
        m.put(g.potted(kind, 1.75 * size, 0.17, rng.uniform(0, 6), clays[(k + seed) % 4]) if kind else g.pot(1.75 * size, clays[(k + seed) % 4]), (x, 0.27, 0.25), high=False)
        solids.append(_solid(x - size, x + size, 0.27 - size, 0.27 + size, 0.25, 0.25 + 1.2 * size))
    violet, pale = paint("7466a8", rough=0.55, glow=0.22), paint("cfc2ff", rough=0.5, glow=2.2)
    for k, x in enumerate(np.linspace(-w + 0.17, w - 0.17, 5)):
        size, y = rng.uniform(0.062, 0.080), 0.14
        m.put(g.pot(1.75 * size, clays[(3 * k + seed + 1) % 4]), (x, y, h), rng.uniform(0, 6), high=False)
        solids.append(_solid(x - size, x + size, y - size, y + size, h, h + 1.2 * size))
        top, kind = h + 1.75 * g.EARTH_AT * size, (k + seed) % 5
        if kind == 0:  # ferns that open
            for a, high in zip(np.arange(5) * math.tau / 5 + 0.3, (0.30, 0.22, 0.27, 0.17, 0.25)):
                m.put(g.fiddlehead(high, round(10 * a)), (x + 0.022 * math.cos(a), y + 0.022 * math.sin(a), top - 0.004), a + math.pi, high=False)
        elif kind == 1:  # flowers that look back
            for a, high in ((0.4, 0.30), (2.3, 0.21), (4.3, 0.36)):
                m.put(g.watcher(high, round(10 * a)), (x + 0.032 * math.cos(a), y + 0.028 * math.sin(a), top - 0.004), 0.5 * math.sin(3 * a), high=False)
            m.put(g.grown("anthurium c", 0.11, (0, 0, 0), 1.0), (x, y, top - 0.004), high=False)
        elif kind == 2:  # bells of light
            for a, high in ((0.2, 0.34), (1.7, 0.27), (3.0, 0.38), (4.6, 0.30)):
                m.put(g.bells(high, round(10 * a), violet, pale), (x + 0.018 * math.cos(a), y + 0.018 * math.sin(a), top - 0.004), 0.6 * a + 0.5, high=False)
        elif kind == 3:  # thorns
            m.put(g.cactus(0.23, 0.050, seed, paint("a8486c", rough=0.6)), (x - 0.008, y, top - 0.006), high=False)
            m.put(g.cactus(0.10, 0.026, seed + 1), (x + 0.048, y + 0.012, top - 0.006), 0.5, high=False)
        else:  # broad leaves
            m.put(g.grown("calathea", 0.30, (0, 0, 0), 2.0), (x, y, top - 0.006), high=False)
    m.put([g.fallen(np.column_stack([rng.uniform(-w, w, 7), rng.uniform(0.24, d, 7), np.full(7, h)]), seed, (0.025, 0.045)), g.fallen(np.column_stack([rng.uniform(-w, w, 9), rng.uniform(0.1, d + 0.25, 9), np.zeros(9)]), seed + 1)])
    spots = (Spot((-0.45 * wide / 1.5, d - EDGE, h), "small"), Spot((0.0, d - EDGE, h), "tiny"), Spot((0.45 * wide / 1.5, d - EDGE, h), "small"))
    return m.piece("plants", solids, wide, d, spots, (Glow((0.1, 0.45, h + 0.62), 0.018, (0.76, 0.76, 1.0), 4500 * (0.04 / 0.018) ** 2),))


@cache
def glass_roof() -> Piece:
    """The bars of one over the whole room. Its panes are gone, and creepers have come in."""
    m, lines = Maker(), np.linspace(-2.93, 2.93, 6)
    for a in lines:
        m.slab(OLD_IRON, a - 0.016, a + 0.016, -2.95, 2.95, 2.535, 2.600, 0.003)
        m.slab(OLD_IRON, a - 0.026, a + 0.026, -2.95, 2.95, 2.530, 2.538)
        m.slab(OLD_IRON, -2.95, 2.95, a - 0.012, a + 0.012, 2.552, 2.596, 0.003)
    for a, b in zip(lines, lines[1:]):
        for t in (1 / 3, 2 / 3):
            m.slab(OLD_IRON, a + (b - a) * t - 0.006, a + (b - a) * t + 0.006, -2.95, 2.95, 2.572, 2.594)
    over = [[(-2.90, 2.8, 2.52), (-1.8, 2.5, 2.54), (-0.7, 2.7, 2.53), (0.2, 2.3, 2.54)], [(-2.8, -0.4, 2.52), (-2.5, 0.8, 2.54), (-1.9, 1.7, 2.53)], [(2.9, 1.0, 2.52), (2.0, 1.16, 2.53), (1.1, 1.2, 2.54), (0.4, 0.9, 2.53)], [(2.8, -2.0, 2.52), (1.76, -1.8, 2.53), (0.8, -1.9, 2.54)]]
    m.put(g.creeping(g.IVY, over, 80, (0.05, 0.095), 0.036, (0, 0, -1.0)))
    drops = [[(x, y, 2.53), (x + 0.02, y + 0.01, 2.53 - 0.45 * d), (x - 0.01, y, 2.53 - d)] for x, y, d in ((-1.76, 2.45, 0.42), (-0.6, 2.65, 0.30), (0.62, 1.12, 0.38), (1.75, 1.18, 0.28), (1.72, -1.82, 0.45), (-2.42, 0.6, 0.50))]
    m.put(g.creeping(g.IVY, drops, 81, (0.045, 0.085), 0.036, (0.2, -1.0, 0.1)))
    return m.piece("glass roof")


@cache
def vine_lamp(light=BY_DAY[0], strength: float = BY_DAY[1]) -> Piece:
    """The lamp of the room: a ring of iron grown over by a creeper, with winter cherries that shine in it."""
    m, rng, z, r = Maker(), np.random.default_rng(73), 2.24, 0.30
    m.add(OLD_IRON, ring(r, 0.007, (0, 0, z), 64, 10), ring(0.62 * r, 0.005, (0, 0, z + 0.085), 48, 8))
    for a in np.arange(3) * math.tau / 3:
        m.add(OLD_IRON, tube([(r * math.cos(a), r * math.sin(a), z), (0.62 * r * math.cos(a), 0.62 * r * math.sin(a), z + 0.085), (0.010 * math.cos(a), 0.010 * math.sin(a), z + 0.20)], 0.0045, 8))
    m.add(OLD_IRON, tube([(0, 0, z + 0.195), (0, 0, 2.55)], 0.005, 8), ring(0.018, 0.004, (0, 0, z + 0.205), 20, 8))
    around = [[(r * math.cos(b) * k, r * math.sin(b) * k, z + 0.012 * math.sin(5 * b)) for b in np.linspace(a, a + 2.2, 9)] for a, k in ((0.0, 1.0), (2.1, 1.02), (4.2, 0.98))]
    up = [[(r * math.cos(a), r * math.sin(a), z), (0.6 * r * math.cos(a + 0.4), 0.6 * r * math.sin(a + 0.4), z + 0.09), (0.02, 0, z + 0.19), (0.01, 0.01, 2.50)] for a in (1.0, 3.6)]
    m.put(g.creeping(g.IVY, [*around, *up], 74, (0.040, 0.075), 0.026, (0, 0, -0.6)))
    m.put(g.trailing(g.IVY, r, z, 75, 7, (0.16, 0.42), (0.035, 0.070)))
    skin, veins = paint("a8430f", rough=0.7, glow=0.22), paint("6d2a0c", rough=0.8)
    for k, a in enumerate(np.arange(11) * math.tau / 11 + 0.2):
        far, size = r * rng.uniform(0.86, 1.10), rng.uniform(0.040, 0.056)
        m.put(g.lantern_fruit(size, k, skin, veins), (far * math.cos(a), far * math.sin(a), z - rng.uniform(0.0, 0.05)), rng.uniform(0, 6), rng.normal(0, 0.12))
    radius = 0.018
    glows = [Glow((0.13 * math.cos(a), 0.13 * math.sin(a), z - 0.115), radius, light, LAMP * strength * (0.16 / radius) ** 2 / 2.5 / 3) for a in np.arange(3) * math.tau / 3 + 0.4]
    return m.piece("lamp", glows=glows)


@cache
def snapper() -> Piece:
    """A plant that eats what comes near, in a great pot of stone."""
    m, y, rng = Maker(), 0.44, np.random.default_rng(83)
    outside = [(0.245, 0.0), (0.262, 0.010), (0.262, 0.035), (0.248, 0.050), (0.262, 0.085), (0.300, 0.170), (0.322, 0.280), (0.318, 0.380), (0.296, 0.440), (0.300, 0.456), (0.330, 0.472), (0.342, 0.490), (0.342, 0.522), (0.330, 0.538), (0.296, 0.540), (0.286, 0.524), (0.284, 0.480)]
    m.add(_dyed("rock_surface", STONE, 0.92, rough=0.9), moved(turned([(0.0, 0.0), *map(tuple, smooth(outside, 3)), (0.0, 0.480)], 96), (0, y, 0)), high=False)
    m.put([Part(g._ground(0.284, 0.515, 5), g.EARTH)], (0, y, 0), high=False)
    a = rng.uniform(0, math.tau, 46)
    m.put(g.tufts(np.column_stack([0.325 * np.cos(a), y + 0.325 * np.sin(a), np.full(46, 0.538)]), 6), high=False)
    heads = [((0.05, 0.16, 1.55), 1.0, 0.0, 0.62), ((-0.32, 0.20, 1.12), 0.66, 0.55, 0.50), ((0.36, 0.12, 1.22), 0.72, -0.55, 0.74)]
    for k, ((x, out, z), size, turn, wide) in enumerate(heads):
        end = np.array([x, y + out, z])
        back = np.array([math.sin(turn), -math.cos(turn), 0.0])  # away from where it looks
        line = curve([(0.10 * x, y, 0.505), (0.55 * x - 0.03, y - 0.09, 0.505 + 0.33 * (z - 0.505)), (0.95 * x, y - 0.06, 0.505 + 0.80 * (z - 0.505)), tuple(end + 0.07 * size * back - (0, 0, 0.03 * size)), tuple(end + 0.004 * back)], 40)
        thick = np.interp(np.linspace(0, 1, 40), (0, 0.15, 0.7, 0.92, 1.0), (0.046, 0.034, 0.024, 0.026, 0.016)) * (0.55 + 0.45 * size)
        m.put([Part(tube(line, thick, 18), g.SKIN_GREEN)])
        for i in range(5, 34, 3):  # thorns and small buds on its stalk
            b = rng.uniform(0, math.tau)
            way = np.array([math.cos(b), math.sin(b), 0.45])
            m.put([Part(tube([line[i] + 0.8 * thick[i] * way, line[i] + (thick[i] + 0.016) * way, line[i] + (thick[i] + 0.026) * way - (0, 0, 0.004)], [0.0042, 0.0022, 0.0004], 6), g.TOOTH)])
        m.put(g.trap(1.02 * size, wide, 0.62 * wide, k), tuple(end), -turn, 0.0, 0.10)
    for i, b in enumerate(np.arange(9) * math.tau / 9 + 0.2):  # leaves with a broad stalk lie around it, each with a small trap that has not opened
        out, up = np.array([math.cos(b), math.sin(b), 0.0]), rng.uniform(0.5, 1.0)
        long = rng.uniform(0.24, 0.34)
        t = np.linspace(0, 1, 16)
        middle = np.array([0, y, 0.515]) + np.outer(long * t, out) + np.outer(long * (up * t - 0.55 * up * t**2), (0, 0, 1))
        half = 0.050 * np.sin(math.pi * np.clip(0.10 + 0.82 * t, 0, 1)) ** 0.8 * (1 - 0.35 * t) + 0.004
        side = np.array([-out[1], out[0], 0.0])
        u = np.linspace(-1, 1, 9)
        leaf = middle[:, None] + (half[:, None] * u)[..., None] * side + (0.10 * half[:, None] * np.abs(u))[..., None] * np.array([0, 0, 1.0])
        mesh = fine.net(leaf)
        paint_ = g.SKIN_GREEN if i % 2 else g.SKIN_DARK
        m.put([Part(mesh, paint_), Part((mesh[0], mesh[1][:, ::-1]), paint_), Part(tube(middle, np.linspace(0.006, 0.0025, 16), 7), g.SKIN_DARK)], high=False)
        if i % 2:
            m.put(g.trap(0.26, 0.24, 0.20, 10 + i), tuple(middle[-1]), b - UP, 0.0, 0.35, high=False)
    solids = [_solid(-0.29, 0.29, y - 0.29, y + 0.29, 0, 0.54), _solid(-0.07, 0.07, y - 0.16, y + 0.06, 0.54, 1.45), _solid(-0.45, 0.50, y - 0.10, y + 0.34, 1.02, 1.36), _solid(-0.16, 0.24, y + 0.02, y + 0.48, 1.40, 1.72)]
    return m.piece("snapper", solids, 0.9, 0.95)


@cache
def toadstools(seed: int = 0) -> Piece:
    """Mushrooms as high as a table, whose gills shine. Seen from their middle."""
    m, rng, solids = Maker(), np.random.default_rng([seed, 59]), []
    for i, (x, y, high, wide) in enumerate(((0.0, 0.0, 0.86, 0.30), (0.33, -0.16, 0.56, 0.20), (-0.30, -0.20, 0.48, 0.18), (0.12, -0.38, 0.30, 0.13), (-0.12, 0.34, 0.62, 0.20), (0.40, 0.20, 0.36, 0.14), (-0.42, 0.12, 0.28, 0.11))):
        r = 0.20 * wide + 0.012
        m.put(g.toadstool(high, wide, seed + i), (x, y, 0), rng.uniform(0, 6), high=False)
        solids += [Box((r, r, high / 2), (x, y, high / 2)), Box((0.75 * wide, 0.75 * wide, 0.20 * wide), (x, y, high + 0.12 * wide), 0.4 * i)]
    a, far = rng.uniform(0, math.tau, 90), np.sqrt(rng.uniform(0.01, 0.42, 90))
    m.put(g.tufts(np.column_stack([far * np.cos(a), 0.9 * far * np.sin(a), np.full(90, -0.004)]), seed, (1.0, 2.6)), high=False)
    b, away = rng.uniform(0, math.tau, 11), rng.uniform(0.42, 0.66, 11)
    m.put(g.cluster(np.column_stack([away * np.cos(b), 0.9 * away * np.sin(b), np.zeros(11)]), seed, (0.014, 0.038)), high=False)
    for k, (x, y) in enumerate(((0.20, 0.48), (-0.52, -0.10), (0.52, -0.02))):
        m.put(g.grown(("small fern", "young fern", "small fern")[k], (0.20, 0.18, 0.16)[k], (0, 0, 0), k), (x, y, 0), high=False)
    m.put([g.fallen(g.strewn((0, 0), 0.25, 0.80, 26, seed), seed)], high=False)
    small = lambda at, radius, power: Glow(at, 0.016, POND_LIGHT, 0.55 * power * (radius / 0.016) ** 2)  # below the caps, as it is the gills that shine
    return m.piece("toadstools", solids, 1.0, 1.0, (), (small((0.13, -0.13, 0.74), 0.07, 12000), small((0.30, -0.45, 0.42), 0.04, 5200), small((-0.22, 0.20, 0.50), 0.04, 5200)))


@cache
def hanging_pots(seed: int = 0) -> Piece:
    """Pots of clay in rings of iron on chains, with ferns and long shoots. Seen from the middle of the room."""
    m, rng = Maker(), np.random.default_rng([seed, 61])
    for k, (x, y) in enumerate(((1.35, 0.95), (0.95, -1.35), (-1.35, -1.45), (2.1, -0.95), (-0.35, 1.7))):
        z = rng.uniform(1.98, 2.12)
        m.put(g.pot(0.26, ("8a5a42", "7d5641", "96694d")[k % 3]), (x, y, z), 1.7 * k, high=True)
        brim = z + 0.26 * g.POT_HIGH
        m.add(OLD_IRON, ring(0.128, 0.0035, (x, y, brim - 0.030), 48, 8), ring(0.012, 0.0025, (x, y, brim + 0.300), 16, 6), tube([(x, y, brim + 0.31), (x, y, 2.55)], 0.0028, 6))
        for a in np.arange(3) * math.tau / 3 + k:
            for i, t in enumerate(np.linspace(0.0, 0.97, 17)):
                link = scaled(ring(0.0085, 0.0014, sides=10, around=5), (1.0, 1.5, 1.0))
                m.add(OLD_IRON, moved(link, (x + 0.130 * (1 - t) * math.cos(a), y + 0.130 * (1 - t) * math.sin(a), brim - 0.025 + 0.325 * t), a, UP - 0.38, i % 2 * UP))
        m.put(g.grown(("fern", "wide fern", "calathea b", "fern", "wide fern")[k], (0.30, 0.22, 0.24, 0.27, 0.24)[k], (0, 0, 0), 2.1 * k), (x, y, brim - 0.035), high=True)
        m.put(g.trailing(g.IVY if k % 2 else g.CREEPER, 0.120, brim - 0.010, 90 + k, 8, (0.18, 0.55), (0.040, 0.085)), (x, y, 0), high=True)
    return m.piece("hanging pots")


@cache
def roots(low, high, seed: int = 0) -> Piece:
    """Roots around a hole and down into it, with moss and small mushrooms that shine there. Seen from the middle of the room."""
    m, rng = Maker(), np.random.default_rng([seed, 67])
    (x0, y0), (x1, y1) = low, high
    barks = [real("bark_brown_02", c, rough=0.95, wide=0.35) for c in ("4f4434", "3e352a")]
    moss, homes = [], []
    for i in range(26):
        side = i % 4
        t = rng.uniform(0.06, 0.94)
        if side in (0, 2):
            edge, way = np.array([x0 + (x1 - x0) * t, y0 if side == 0 else y1]), np.array([0.0, 1.0 if side == 0 else -1.0])
        else:
            edge, way = np.array([x1 if side == 1 else x0, y0 + (y1 - y0) * t]), np.array([-1.0 if side == 1 else 1.0, 0.0])
        across = np.array([-way[1], way[0]])
        back, r = rng.uniform(0.10, 0.30), rng.uniform(0.014, 0.034)
        bend = rng.uniform(-0.25, 0.25)
        deep = -rng.uniform(0.8, 1.3)
        corners = [(*(edge - back * way + bend * across), 0.002), (*(edge - 0.5 * back * way + 0.4 * bend * across), 0.4 * r), (*(edge + 0.02 * way), 0.3 * r), (*(edge + 0.07 * way), -0.16), (*(edge + 0.10 * way + 0.3 * bend * across), 0.42 * deep), (*(edge + 0.13 * way + 0.1 * bend * across), 0.7 * deep), (*(edge + rng.uniform(0.10, 0.24) * way), deep)]
        line = curve(corners, 44)
        line[2:, :2] += np.cumsum(rng.normal(0, 0.0022, (42, 2)), axis=0)
        thick = r * np.interp(np.linspace(0, 1, 44), (0, 0.12, 0.35, 0.6, 1.0), (0.35, 0.85, 1.0, 0.72, 0.10)) * (1 + 0.10 * np.sin(np.linspace(0, 21, 44) + i))
        m.put([Part(tube(line, thick, 12), barks[i % 2])], high=False)
        for _ in range(3):  # it branches
            j = rng.integers(14, 38)
            twig = np.cumsum(np.vstack([line[j], np.column_stack([rng.normal(0.004, 0.012, (9, 1)) * way[0] + rng.normal(0, 0.012, (9, 1)), rng.normal(0.004, 0.012, (9, 1)) * way[1] + rng.normal(0, 0.012, (9, 1)), -np.abs(rng.normal(0.028, 0.010, (9, 1)))])]), axis=0)
            m.put([Part(tube(twig, np.linspace(0.42 * thick[j], 0.0008, 10), 7), barks[1 - i % 2])], high=False)
        for j in rng.integers(6, 30, 5):
            moss.append(line[j] + (0, 0, 0.8 * thick[j]))
        if i % 2:
            homes.append((line[rng.integers(18, 30)], way))
    m.put(g.tufts(moss, seed, (0.8, 1.8)), high=False)
    for at, way in homes[:11]:
        near = [at + 0.012 * np.array([*way, 0]) + rng.normal(0, 0.030, 3) * (1, 1, 0.8) for _ in range(4)]
        m.put(g.cluster(near, seed + len(near), (0.012, 0.030)), high=False)
    b = rng.uniform(0, math.tau, 40)
    rim = np.column_stack([(x0 + x1) / 2 + ((x1 - x0) / 2 + rng.uniform(0.03, 0.30, 40)) * np.sign(np.cos(b)) * np.minimum(1, 1.3 * np.abs(np.cos(b))), (y0 + y1) / 2 + ((y1 - y0) / 2 + rng.uniform(0.03, 0.30, 40)) * np.sign(np.sin(b)) * np.minimum(1, 1.3 * np.abs(np.sin(b))), np.zeros(40)])
    m.put([g.fallen(rim, seed)], high=False)
    radius = 0.022
    return m.piece("roots", (), 0, 0, (), (Glow(((x0 + x1) / 2, (y0 + y1) / 2, -0.55), radius, POND_LIGHT, 11000 * (0.10 / radius) ** 2),))


@cache
def sacks() -> Piece:
    """Earth in sacks, a can and a spade."""
    from haul.places.mine_rooms import _sack  # the same coarse cloth

    m = Maker()
    cloths = [real("hessian_230", c, rough=0.95) for c in ("7d6847", "6b5a3e", "8b7550")]
    for i, (x, y, z, lean) in enumerate(((-0.27, 0.25, 0.0, 0.0), (0.18, 0.24, 0.0, 0.05), (-0.08, 0.24, 0.270, 0.03))):
        mesh, colour = _sack((0.250, 0.165, 0.165), 30 + i, cloths[i])
        m.put([Part(mesh, colour)], (x, y, z), 0.2 * i - 0.1, lean, high=False)
    m.put([Part(g._ground(0.10, 0.012, 7), g.EARTH)], (-0.42, 0.46, 0), high=False)
    m.put(scan("watering_can_metal_01", back=False), (0.62, 0.30, 0), UP + 0.35, high=False)
    m.put(scan("rusted_spade_01", back=False), (0.36, 0.055, 0.0), 0.1, high=False)
    m.put([g.fallen(np.column_stack([np.linspace(-0.6, 0.9, 8), np.linspace(0.50, 0.62, 8) + 0.08 * np.sin(np.arange(8) * 2.1), np.zeros(8)]), 12)], high=False)
    solids = [_solid(-0.53, 0.42, 0.07, 0.42, 0, 0.33), _solid(-0.30, 0.14, 0.08, 0.40, 0.33, 0.58), _solid(0.50, 0.70, 0.20, 0.40, 0, 0.21)]
    return m.piece("sacks", solids, 1.4, 0.5)


# ---------------------------------------------------------------- the yards at the ends


@cache
def gate(colour: Paint = OAK) -> Piece:
    """Two heavy wings of old wood with iron on them, under an arch of big stones. They stay shut."""
    m, half, spring, rise, away = Maker(), 0.945, 1.83, 0.435, 0.19
    for mesh, wood in scan("large_castle_door", (1.90, 0.113, 2.46)):  # its lowest part is left out, or it would be too high
        above = split(mesh, away)[1]
        if above is not None:
            m.add(wood, moved(above, (0, -0.025, -away)), high=False)
    m.slab(SOOT, -0.90, 0.90, -0.02, -0.012, 0.0, 1.9)
    r = (half**2 + rise**2) / (2 * rise)
    a = np.linspace(-1, 1, 41) * math.asin(half / r)
    bow = np.column_stack([r * np.sin(a), 0 * a, spring + rise - r * (1 - np.cos(a))])
    line = [(-0.003, -0.06), (-0.003, 0.036), (0.020, 0.066), (0.030, 0.072), (0.142, 0.072), (0.150, 0.064), (0.150, -0.06)]
    m.add(STONE_LIGHT, *ribbed(bow[::-1], (0, 1, 0), line, 11, 3, 0.002), high=False)
    for s in (1, -1):
        up = np.column_stack([np.full(12, s * half), np.zeros(12), np.linspace(0.0, spring + 0.018, 12)])
        m.add(STONE_LIGHT, *ribbed(up if s > 0 else up[::-1], (0, 1, 0), line, 6, 5 + s, 0.002), high=False)
    top = spring + rise
    m.add(STONE_LIGHT, outward(_skin(np.array([row for u, w, z in ((0.074, 0.080, top - 0.012), (0.080, 0.092, top + 0.010), (0.098, 0.092, top + 0.146), (0.094, 0.084, top + 0.153)) for row in ((-u, -0.05, z), (u, -0.05, z), (u, w, z), (-u, w, z))]), 4, 4)), high=False)
    m.add(GOLD, *sign("moon", 0.048, 0.0935, (-0.006, top + 0.074), 0.0035), high=False)
    return m.piece("gate", [_solid(-1.05, 1.05, 0, 0.05, 0, 2.3)], 2.2, 0.14)


@cache
def lantern_post(green: bool = False) -> Piece:
    """A twisted iron bar on a heavy foot, with a lantern on top."""
    m, y = Maker(), 0.20
    m.add(IRON, moved(fine.lathe([(0.0, 0.0), (0.128, 0.0), (0.130, 0.006), (0.130, 0.022), (0.122, 0.030), (0.098, 0.036), (0.070, 0.050), (0.050, 0.070), (0.034, 0.085), (0.030, 0.105), (0.034, 0.112), (0.034, 0.124), (0.022, 0.134), (0.0, 0.135)], 48), (0, y, 0)))
    z = np.linspace(0.12, 1.36, 110)
    turn = 9.0 * np.clip((z - 0.35) / 0.75, 0, 1)
    rows = np.array([(0.0165 * math.cos(t + a) * 1.41, y + 0.0165 * math.sin(t + a) * 1.41, h) for h, t in zip(z, turn) for a in np.arange(4) * UP + UP / 2])
    m.put([Part(outward(_skin(rows, len(z), 4)), IRON)])
    for at in (0.33, 1.12):
        m.add(IRON, moved(fine.lathe([(0.018, -0.022), (0.028, -0.018), (0.024, -0.010), (0.034, 0.0), (0.024, 0.010), (0.028, 0.018), (0.018, 0.022)], 28), (0, y, at)))
    m.add(IRON, moved(fine.lathe([(0.0, 1.34), (0.024, 1.342), (0.030, 1.352), (0.024, 1.362), (0.034, 1.372), (0.060, 1.392), (0.066, 1.404), (0.048, 1.410), (0.030, 1.424), (0.0, 1.426)], 36), (0, y, 0)))
    for a in np.arange(4) * UP + UP / 2:  # scrolls that carry the lantern
        s = np.linspace(0, 1, 26)
        spin = -1.9 + 5.6 * s
        far = 0.030 * (1 - 0.72 * s)
        curl = np.column_stack([0.072 + far * np.cos(spin) - 0.024 * (1 - s) ** 3, 0 * s, 1.345 + 0.030 * s + far * np.sin(spin)])
        m.add(IRON, moved(tube(np.vstack([(0.020, 0, 1.262), (0.034, 0, 1.290), curl]), np.r_[0.0065, 0.0065, np.linspace(0.0065, 0.0040, 26)], 9), (0, y, 0), a))
    _cage(m, IRON, GREEN_CORE if green else WARM, 0.122, 1.436, 0.245, y, 4)
    return m.piece("lantern", [_solid(-0.10, 0.10, y - 0.10, y + 0.10, 0, 0.08), _solid(-0.03, 0.03, y - 0.03, y + 0.03, 0.08, 1.42), _solid(-0.10, 0.10, y - 0.10, y + 0.10, 1.42, 1.82)], 0.4, 0.4, (), (Glow((0, y + 0.26, 1.62), 0.06, GREEN_LIGHT if green else FIRE_LIGHT, 11000),))
