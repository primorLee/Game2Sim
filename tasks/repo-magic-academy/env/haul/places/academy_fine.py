"""How the goods of the school of magic look from close by. The plain ones in haul.places.academy_goods say how large they
are and where a hand holds them; what is here fills the same space, and only cameras see it.

Each function has the name of the builder whose looks it makes. Without the photographs it gives an empty model, and the
plain one is shown.
"""

from __future__ import annotations

import math
from functools import cache, wraps

import numpy as np
from scipy.spatial import ConvexHull, HalfspaceIntersection

from haul import fine
from haul.cabinets import HAND
from haul.forms import curve
from haul.hardware import bent, finer, put, screw, sheet, swept
from haul.paint import Paint, paint
from haul.shapes import Mesh, Model, Part, Skin, _round_rectangle, block, cylinder, ellipsoid, join, moved, placed, ring, rounded_block, scaled, tube
from haul.small_goods import GARNET, GREEN_STONE, JEWEL, SATIN, WAX, aged, blended, bow, cabochon, cast, circle, facets, hollows, laid, lumps, many, parted, polar, refined, rope, skin, spun, step_cut, strands
from haul.stuff import photographs, real, scan
from haul.things import smooth

ACROSS = math.pi / 2

RUBY, SAPPHIRE = real("Metal049B", "a3122c", rough=0.07, coat=1.0), real("Metal049B", "1d469c", rough=0.07, coat=1.0)
CRYSTAL, BLOWN, LIP = paint("e9e6f4", rough=0.01, clear=0.95), paint("dbe7e0", rough=0.02, clear=0.90), paint("c4d8cd", rough=0.02, clear=0.86)
GILT = real("Metal042A", "b5853c", rough=0.36, wide=0.07, bump=0.9)  # that hands have rubbed dull
OLD_BRASS, DARK_BRASS = real("Metal007", "9a7540", rough=0.30, wide=0.12), real("Metal007", "4d3a22", rough=0.50, wide=0.12)
COPPER_WIRE = real("Metal035", "8a5232", rough=0.36, wide=0.05)
ROSEWOOD = real("rosewood_veneer1", "3e2117", rough=0.34, wide=0.20, coat=0.35)
WALNUT = real("american_walnut_veneer", "4c2e1c", rough=0.34, wide=0.22, coat=0.45)
OILED = real("dark_wood", "553823", rough=0.55, wide=0.14)
SHELLAC = real("rosewood_veneer1", "36232f", rough=0.24, wide=0.30, coat=0.8)  # wood stained violet, and varnished
TWINE = real("Rope001", "8a6c42", rough=0.95, bump=0.9, wide=0.05)
SAND = real("coast_sand_01", "dcb066", rough=0.9, wide=0.05, glow=0.04)
DUST = [paint("aaa48f", rough=1.0, clear=1 - round(k, 3), glow=0.002) for k in np.linspace(0.04, 0.24, 9).tolist()]
LABEL, INK = real("Paper003", "b79a68", rough=0.85, wide=0.10), paint("2a1a10", rough=0.7)


def _shown(build):
    """Nothing, if the photographs are not on this computer."""
    return wraps(build)(lambda *given: build(*given) if photographs("Metal042A") else [])


class Whole(list):
    """A model that is put together."""

    def add(self, colour: Paint, *meshes: Mesh) -> None:
        self.extend(Part(mesh, colour) for mesh in meshes)


def _tones(name: str, bright: str, dark: str, count: int, rough=(0.3, 0.6), **more) -> list[Paint]:
    """One material from one colour to another, such as from where hands rub it to where nobody cleans it."""
    a, b = (np.array([int(c[k : k + 2], 16) for k in (0, 2, 4)]) for c in (bright, dark))
    return [real(name, "".join(f"{round(x):02x}" for x in a + (b - a) * t), rough=rough[0] + (rough[1] - rough[0]) * t, **more) for t in np.linspace(0, 1, count)]


def _toned(mesh: Skin, value, tones) -> Model:
    """A surface in those tones, the first where a number for each of its points is 0, the last where it is 1."""
    which = np.clip(np.asarray(value).ravel()[mesh[1]].mean(axis=1) * len(tones), 0, len(tones) - 1).astype(int)
    return [part for k, tone in enumerate(tones) for part in laid(Skin(mesh[0], mesh[1][which == k], mesh.uv, mesh.normals), tone)]


def _line(points, r=0.0006, step=0.0020) -> np.ndarray:
    """A cross section with its corners a little round, in steps, which must be small where something is cut into it."""
    return finer(bent(points, r, 3), step)


def _within(line, wall) -> np.ndarray:
    """The inner side of a wall, from (radius, height) points on its outer one."""
    way = np.gradient(line, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-12)
    return line + np.reshape(wall, (-1, 1)) * np.column_stack([-way[:, 1], way[:, 0]])


def _uneven(seed: int, much=0.00025):
    """Blown glass is never quite round."""
    a0, b0, c0 = np.random.default_rng(seed).uniform(0, math.tau, 3)
    return lambda a, r, z: much * np.clip(r / 0.01, 0, 1) * (np.sin(2 * a + 45 * z + a0) + 0.6 * np.sin(3 * a - 80 * z + b0) + 0.4 * np.sin(130 * z + a + c0))


def _blown(line, wall: float, floor: float, seed=0, colour=BLOWN, sides=128) -> tuple[Part, np.ndarray]:
    """A vessel of glass, from its outline that begins in the middle of its foot and ends at its lip. Its floor is thicker.
    Also the line of its inner side, from below."""
    line = np.asarray(line, dtype=float)
    inside = _within(line, wall)
    inside = inside[(inside[:, 1] > floor + 0.0004) & (inside[:, 0] > 0.0008)]
    inside = np.vstack([[(0, floor + 0.0016), (0.45 * inside[0, 0], floor + 0.0010), (0.85 * inside[0, 0], floor)], inside])
    lip = [(line[-1, 0] - 0.5 * wall, line[-1, 1] + 0.35 * wall)]
    return spun(np.vstack([line, lip, inside[::-1]]), colour, sides, _uneven(seed)), inside


def _dusty(line, low: float, seed: int, much=0.00025) -> Model:
    """A film of dust on the upper part of a vessel, thicker where it slopes. It shows where the glass is."""
    line = np.asarray(line, dtype=float)
    mesh = spun(line[line[:, 1] > low] + (0.00015, 0), BLOWN, 128, _uneven(seed, much)).mesh
    value = 0.25 + 0.8 * np.clip(mesh.normals[:, 2], 0, 1) + 0.35 * fine.humps(mesh[0], 0.011, seed)
    which = np.clip(value[mesh[1]].mean(axis=1) * len(DUST), 0, len(DUST) - 1).astype(int)
    return [Part(Skin(mesh[0], mesh[1][which == k], mesh.uv, mesh.normals), tone) for k, tone in enumerate(DUST) if (which == k).any()]


def _liquid(inside, level: float, colour: Paint, sides=112) -> Part:
    """What stands in a vessel up to some height. It climbs a little at the wall."""
    edge = float(np.interp(level, inside[2:, 1], inside[2:, 0]))
    some = inside[inside[:, 1] < level - 0.0003] + (0.0003, -0.0001)
    some[0, 0] = 0
    return spun(np.vstack([some, [(edge + 0.0003, level + 0.0007), (edge - 0.0006, level + 0.0003), (edge - 0.0020, level), (0, level)]]), colour, sides)


def _motes(rng, count: int, where, size=(0.00015, 0.00050)) -> Mesh:
    """Specks that hang in something. `where` turns three random numbers of each, 0 to 1, into its place."""
    return many(fine.globe(2), where(*rng.uniform(size=(3, count))), size=size[0] + (size[1] - size[0]) * rng.uniform(size=count) ** 2.5)


def _shimmer(rng, count: int, colours, arms: int, turns: float, at, thick=(0.0010, 0.0032), size=(0.00006, 0.00026)) -> Model:
    """Dust of mica that turns in something clear, in arms of these colours: from the inner end of each, `at` tells for numbers
    from 0 to 1 how far out it is, and how high."""
    speck = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]) * 0.7, np.array([[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]])
    found = Whole()
    for k in range(arms):
        t = rng.uniform(size=count) ** 0.75
        far, up = at(t)
        a = turns * math.tau * t + math.tau * k / arms + rng.normal(0, 0.12, count)
        off = rng.normal(size=(count, 3)) * (thick[0] + (thick[1] - thick[0]) * t)[:, None] * (1, 1, 0.6)
        found.add(colours[k % len(colours)], many(speck, polar(far, a, up) + off, rng.normal(size=(count, 3)), size=size[0] + (size[1] - size[0]) * rng.uniform(size=count) ** 2))
    return found


def _cork(name: str, wide: float, high: float, z: float) -> Model:
    """A scanned one, that stands at that height."""
    return placed(scan("chemistry_set", (wide, wide, high), only=f"chemistry_set_bottle_dark_{name}_cork", back=False), (0, 0, z))


def _wound(line, thick: float, turns: int, colour: Paint, seed=0) -> Part:
    """A thread around something turned, several times over the (radius, height) points of a line, loosely."""
    rng, t = np.random.default_rng(seed), np.linspace(0, 1, 40 * turns)
    line = np.asarray(line, dtype=float)
    s = np.linspace(0, 1, len(line))
    r, z = np.interp(t, s, line[:, 0]) + thick, np.interp(t, s, line[:, 1])
    a = math.tau * turns * t
    wave = 0.25 * thick * (np.sin(1.7 * a + rng.uniform(0, 6)) + np.sin(2.9 * a))
    return _cord(np.column_stack([r * np.cos(a), r * np.sin(a), z + wave]), thick, colour)


def _cord(points, thick: float, colour: Paint, twist=5.0, sides=10) -> Part:
    """Twine along a line: three threads that run around each other."""
    p = np.asarray(points, dtype=float)
    p = finer(p, 0.8 * thick)
    along = np.gradient(p, axis=0)
    along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-12)
    side = np.cross(along, (0.21, 0.13, 0.97))
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-12)
    up, far = np.cross(along, side), np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    b = np.arange(12) * math.tau / 12
    r = thick * (0.70 + 0.34 * np.abs(np.cos(1.5 * b - (far / (twist * thick))[:, None])))
    return skin(p[:, None] + r[..., None] * (np.cos(b)[:, None] * side[:, None] + np.sin(b)[:, None] * up[:, None]), colour)


def _traced(lines, place, wide=0.0005, step=0.0006) -> Mesh:
    """Flat strokes along lines (u, v). `place` says where points of the drawing lie on a thing, and looks out along u x v."""
    found = []
    for line in lines:
        p = finer(np.asarray(line, dtype=float), step)
        way = np.gradient(p, axis=0)
        side = np.column_stack([-way[:, 1], way[:, 0]]) * wide / 2 / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-12)
        found.append(fine.net(np.stack([np.column_stack(np.broadcast_arrays(*place(*(p + s * side).T))) for s in (-1, 1)])))
    return join(*found)


def _round(x=0.0, y=0.0, r=1.0, first=0.0, last=360.0, n=40) -> np.ndarray:
    a = np.radians(np.linspace(first, last, n))
    return np.column_stack([x + r * np.cos(a), y + r * np.sin(a)])


def _corners(n: int, r=1.0, turn=90.0, step=1) -> np.ndarray:
    """A regular figure, or a star if it leaves out corners."""
    a = np.radians(turn) + np.arange(n + 1) * step * math.tau / n
    return np.column_stack([r * np.cos(a), r * np.sin(a)])


# Signs of alchemists: gold, silver, fire, water, air, earth, quicksilver, copper, sulphur, salt, tin and a rune
SIGNS = [[np.array(line, dtype=float) for line in sign] for sign in (
    [_round(r=0.9), _round(r=0.12, n=10)], [_round(r=0.9, first=50, last=310), _round(0.42, 0, 0.72, 74, 286)], [_corners(3)], [_corners(3, turn=270)],
    [_corners(3), [(-0.62, 0.12), (0.62, 0.12)]], [_corners(3, turn=270), [(-0.62, -0.12), (0.62, -0.12)]],
    [_round(0, 0.12, 0.42), _round(0, 0.94, 0.42, 200, 340, 16), [(0, -0.30), (0, -1.0)], [(-0.34, -0.64), (0.34, -0.64)]], [_round(0, 0.42, 0.50), [(0, -0.08), (0, -1.0)], [(-0.40, -0.55), (0.40, -0.55)]],
    [_corners(3, 0.62) + (0, 0.38), [(0, 0.06), (0, -1.0)], [(-0.36, -0.50), (0.36, -0.50)]], [_round(r=0.85), [(-0.85, 0), (0.85, 0)]],
    [[(-0.7, 0.55), (-0.45, 0.85), (-0.15, 0.6), (-0.7, -0.35), (0.75, -0.35)], [(0.40, 0.75), (0.40, -0.95)]], [[(-0.25, -1), (-0.25, 1), (0.5, 0.45), (-0.25, 0.0), (0.55, -1)]],
)]


def _sign(k: int, x: float, y: float, size: float) -> list[np.ndarray]:
    return [line * size + (x, y) for line in SIGNS[k % len(SIGNS)]]


def _script(letters: str, x: float, y: float, size: float, seed=0) -> list[np.ndarray]:
    """Words in a quick hand, from the letters e l n u a o g t i s, which begin at x: one line for each."""
    rng, found, word = np.random.default_rng(seed), [], []
    for c in letters + " ":
        if c == " ":
            found, word, x = [*found, np.concatenate(word)], [], x + 0.6 * size
            continue
        p = HAND["elnuaogtis".index(c)] * (1, rng.uniform(0.9, 1.15))
        word.append(p @ ((1, 0), (0.30, 1)) * size + (x, y))
        x += float(p[-1, 0]) * size
    return found


# ---------------------------------------------------------------- glass


@_shown
def crystal_ball() -> Model:
    """Clear all through, with a mist in it that turns, and a few sparks."""
    m, r, high, rng = Whole(), 0.033, 0.0325, np.random.default_rng(33)
    b = np.linspace(-ACROSS, ACROSS, 96)
    m += [spun(np.column_stack([r * np.cos(b), np.maximum(high + r * np.sin(b), 0)]), CRYSTAL, 160)]
    violet, teal, pale = paint("6f48c8", rough=0.4, glow=0.50), paint("3a94b4", rough=0.4, glow=0.45), paint("c9bdf0", rough=0.4, glow=0.7)
    for count, colours, arms, turns, far, tilt in ((9000, (violet, teal), 2, 0.85, 0.0215, (0.3, 0.45, 0.2)), (4000, (teal, violet, pale), 3, 0.55, 0.0165, (1.9, -0.7, 0.3))):
        m += placed(_shimmer(rng, count, colours, arms, turns, lambda t, far=far: (0.0015 + far * t, 0.0045 * np.sin(5 * t)), (0.0007, 0.0026), (0.00003, 0.00013)), (0, 0, high), *tilt)
    m += placed(_shimmer(rng, 1500, (pale,), 1, 0.3, lambda t: (0.004 * t, 0 * t), (0.0009, 0.0020), (0.00003, 0.00013)), (0, 0, high))
    m.add(paint("e8f4ff", glow=1.6), _motes(rng, 60, lambda a, b, c: polar(0.024 * a**0.6 * np.sqrt(1 - (1.7 * c - 0.85) ** 2), math.tau * b, high + 0.024 * (1.7 * c - 0.85)), (0.00008, 0.00026)))
    return m


@_shown
def floating_flask() -> Model:
    """Hung on two pins in a gilded ring with signs, as a ship's lamp is."""
    m, rng = Whole(), np.random.default_rng(5)
    outer = np.vstack([[(0, 0.0006), (0.008, 0.0004)], smooth([(0.0150, 0.0), (0.0310, 0.0070), (0.0425, 0.0300), (0.0405, 0.0540), (0.0240, 0.0780), (0.0142, 0.0900), (0.0137, 0.1040), (0.0137, 0.1340)], 8)])
    glass, inside = _blown(outer, 0.0019, 0.0040, 5)
    m += [glass, spun(np.array([(0.0137 + 0.0034 * math.cos(a) - 0.0008, 0.1370 + 0.0030 * math.sin(a)) for a in np.linspace(-math.pi, math.pi, 25)]), LIP, 96, _uneven(9, 0.0002)), *_dusty(outer, 0.0620, 5)]
    m += [_liquid(inside, 0.0585, paint("7650cc", rough=0.01, clear=0.60))]

    def rising(a, b, c):  # sparks go round, and up
        t, far = 11 * a + 0.9 * c, 0.006 + 0.022 * b
        return np.column_stack([far * np.cos(t), far * np.sin(t), 0.008 + 0.049 * a])

    m.add(paint("cbb2ff", glow=2.2), _motes(rng, 170, rising, (0.00010, 0.00042)))
    m += _shimmer(rng, 2300, (paint("8a5cf0", rough=0.4, glow=0.6), paint("c9a8ff", rough=0.4, glow=0.6), paint("5a78f0", rough=0.4, glow=0.6)), 3, 1.1, lambda t: (0.003 + 0.031 * np.sin(math.pi * (0.08 + 0.80 * t)), 0.009 + 0.046 * t), (0.0012, 0.0034))
    m += _cork("b", 0.0258, 0.0235, 0.1385) + _cork("b", 0.0234, 0.0160, 0.1240)
    # The hoop around it, and the ring with its signs
    m += [spun(_line([(0.0416, 0.0375), (0.0430, 0.0376), (0.0434, 0.0384), (0.0434, 0.0416), (0.0430, 0.0424), (0.0416, 0.0425)], 0.0003, 0.0008), JEWEL, 160)]
    tilt = lambda mesh: moved(moved(mesh, lean=0.33, yaw=0.4), (0, 0, 0.040))  # noqa: E731
    m.add(JEWEL, tilt(fine.lathe(_line([(0.0514, -0.0020), (0.0516, -0.0024), (0.0541, -0.0024), (0.0545, -0.0021), (0.0541, -0.0018), (0.0541, 0.0018), (0.0545, 0.0021), (0.0541, 0.0024), (0.0516, 0.0024), (0.0514, 0.0020), (0.0514, -0.0020)], 0.0002, 0.0008), 220)))
    around = lambda u, v: polar(0.0542, u / 0.0542, v).T  # noqa: E731
    marks = [line for k in range(26) for line in _sign(k, k * math.tau * 0.0542 / 26, 0, 0.00125)]
    m.add(INK, tilt(_traced(marks, around, 0.00042, 0.0004)))
    for s in (1, -1):
        way = np.array([-math.sin(0.4), math.cos(0.4), 0]) * s
        m.add(OLD_BRASS, put(cylinder(0.0011, 0.0046, (0, 0, 0.0046), 16), 0.0430 * way + (0, 0, 0.040), way), put(screw(0.0021, 0.0013, 20), 0.0541 * way + (0, 0, 0.040), way), put(fine.lathe([(0, 0), (0.0026, 0), (0.0026, 0.0010), (0.0018, 0.0017), (0, 0.0017)], 24), 0.0432 * way + (0, 0, 0.040), way))
    return m


@_shown
def small_potion() -> Model:
    """A flask of the laboratory, corked, sealed and labelled by hand."""
    m, rng = Whole(), np.random.default_rng(61)
    outer = np.vstack([[(0, 0.0008), (0.018, 0.0006)], _line([(0.0290, 0.0), (0.0333, 0.0006), (0.0341, 0.0050), (0.0325, 0.0110)], 0.0020, 0.0015), smooth([(0.0290, 0.0220), (0.0212, 0.0430), (0.0142, 0.0605), (0.0125, 0.0700), (0.0124, 0.0860), (0.0124, 0.1050)], 7)])
    glass, inside = _blown(outer, 0.0016, 0.0032, 2)
    m += [glass, spun(np.array([(0.0128 + 0.0028 * math.cos(a), 0.1072 + 0.0026 * math.sin(a)) for a in np.linspace(-math.pi, math.pi, 25)]), LIP, 96, _uneven(4, 0.0002)), *_dusty(outer, 0.0440, 2)]
    m += [_liquid(inside, 0.0405, paint("27b59a", rough=0.01, clear=0.60))]
    m += [spun(finer([(0.0300, 0.0044), (0.0290, 0.0060), (0.0180, 0.0076), (0, 0.0080)], 0.0012), real("coast_sand_01", "4fd0ac", rough=0.6, wide=0.04, glow=0.10), 90, lambda a, r, z: 0.0004 * np.sin(4 * a + 300 * r) * np.clip(r / 0.01, 0, 1))]  # what has settled
    m.add(paint("a6ffe6", glow=1.6), _motes(rng, 110, lambda a, b, c: polar(0.027 * np.sqrt(a) * (1 - 0.55 * c), math.tau * b, 0.005 + 0.034 * c).reshape(-1, 3), (0.00010, 0.00036)))
    m += _shimmer(rng, 1800, (paint("3fd8b4", rough=0.4, glow=0.6), paint("b4ffe6", rough=0.4, glow=0.6)), 2, 1.0, lambda t: (0.021 - 0.012 * t, 0.007 + 0.031 * t), (0.0012, 0.0026))
    m += _cork("b", 0.0242, 0.0210, 0.1090) + _cork("b", 0.0214, 0.0140, 0.0965)
    # The label: rag paper that has gone brown, glued on a little askew
    a, t = np.linspace(-1.05, 1.05, 60), np.linspace(0, 1, 16)[:, None]
    torn = lambda k: 0.00035 * (np.sin(9 * a + k) + 0.7 * np.sin(23 * a + 2 * k) + 0.5 * np.sin(51 * a + k))  # noqa: E731
    z = (0.0185 + torn(1.0) + 0.0012 * a) * (1 - t) + (0.0410 + torn(2.0) + 0.0012 * a) * t
    out = lambda z: np.interp(z, outer[2:, 1], outer[2:, 0])  # noqa: E731
    m += [skin(polar(out(z) + 0.00035, a, z), LABEL, False)]
    on = lambda u, v: polar(out(v + 0.0012 * u / 0.024) + 0.0006, u / 0.0245, v + 0.0012 * u / 0.024).T  # noqa: E731
    words = [*_script("solutio", -0.0172, 0.0322, 0.0036, 3), *_script("lunae ii", -0.0135, 0.0246, 0.0029, 4)]
    m.add(INK, _traced(words, on, 0.00042, 0.0004), _traced([*_sign(1, 0.0170, 0.0255, 0.0028), [(-0.0165, 0.0222), (0.0085, 0.0220)]], on, 0.00032, 0.0004))
    # Twine around its neck, and a seal of wax on it
    m += [_wound([(0.0126, 0.0672), (0.0124, 0.0715)], 0.00075, 4, TWINE, 2)]
    m += [_cord(curve([(0.0132, 0.002, 0.0690), (0.0152, 0.0050, 0.0640), (0.0186, 0.0062, 0.0560), (0.0216, 0.0082, 0.0480)], 40), 0.00065, TWINE), _cord(curve([(0.0132, -0.002, 0.0690), (0.0154, -0.0046, 0.0640), (0.0182, -0.0072, 0.0585), (0.0206, -0.0080, 0.0530)], 40), 0.00065, TWINE)]
    m += [_seal(0.0066, (0.0140, 0, 0.0660), (1, 0, 0.35), 7)]
    return m


def _seal(radius: float, at, out, number: int) -> Part:
    """Wax with an uneven edge, into which a sign was pressed."""
    r, a = np.linspace(0, 1.28, 44)[:, None], np.arange(144) * math.tau / 144
    edge = 1 + 0.10 * np.sin(2 * a + 1) + 0.06 * np.sin(5 * a) + 0.03 * np.sin(9 * a + 2)
    x, y = r * edge * np.cos(a), r * edge * np.sin(a)
    x, y = np.where(r < 0.85, r * np.cos(a), x), np.where(r < 0.85, r * np.sin(a), y)
    near = np.full(x.shape, 9.0)
    for line in SIGNS[number]:
        for p, q in zip(np.asarray(line)[:-1] * 0.52, np.asarray(line)[1:] * 0.52):
            way = q - p
            t = np.clip(((x - p[0]) * way[0] + (y - p[1]) * way[1]) / max(way @ way, 1e-9), 0, 1)
            near = np.minimum(near, np.hypot(x - p[0] - t * way[0], y - p[1] - t * way[1]))
    z = np.interp(r, (0, 0.76, 0.84, 0.95, 1.08, 1.20, 1.28), (0.20, 0.20, 0.40, 0.46, 0.40, 0.20, -0.10)) + 0.13 * np.exp(-((near / 0.075) ** 2)) * (r < 0.8) + 0.05 * np.exp(-(((r - 0.68) / 0.03) ** 2))
    lying = skin(np.dstack(np.broadcast_arrays(x, y, z))[::-1] * radius, WAX)
    return Part(put(lying.mesh, at, out), lying.colour)


def _heart(p: np.ndarray, z0: float, size: float, flat: float) -> np.ndarray:
    """How many millimetres places are outside of a heart that looks along x, its tip below at a height."""
    q = np.abs(p) * np.float32((flat, 1, 0)) + (p - np.float32((0, 0, z0))) * np.float32((0, 0, 1))
    return lumps(q, [((0, 0.44 * size, 1.24 * size), (0.52 * size,) * 3)], [((0, 0.44 * size, 1.20 * size), (0, 0, 0.12 * size), 0.52 * size, 0.09 * size), ((0, 0, 0.95 * size), (0, 0, 0.3 * size), 0.42 * size, 0.2 * size)], 0.06 * size)


@_shown
def love_potion() -> Model:
    """A blown heart with leaf of gold in what it holds, on a gilded foot, with a bow and a garnet."""
    m, rng = Whole(), np.random.default_rng(14)

    def far(p, inwards=0.0):
        wave = 0.35 * np.sin(p[:, 1] / 9 + 1) * np.sin(p[:, 2] / 11)
        heart = _heart(p, 12.0, 40.5, 0.86) + inwards + wave
        neck = np.maximum(np.hypot(p[:, 0], p[:, 1]) - 12.7 + inwards, 66 - p[:, 2])
        return blended([heart, neck], 2.6)

    lip = lambda p: np.hypot(np.hypot(p[:, 0], p[:, 1]) - 13.2, p[:, 2] - 126.8) - 2.7  # noqa: E731
    glass = lambda p: np.minimum(np.maximum(np.maximum(far(p), p[:, 2] - 126.8), -far(p, 2.1)), lip(p))  # noqa: E731
    shell = cast(glass, (-26, -42, 11), (26, 42, 131), 1.15)
    m.add(paint("f6e4e8", rough=0.02, clear=0.93), shell)
    m += _dusty([(0.0127, z) for z in np.linspace(0.0930, 0.1235, 24)], 0.0, 14, 0.0)
    fluid = cast(lambda p: np.maximum(far(p, 1.8), p[:, 2] - 78.0), (-26, -42, 11), (26, 42, 80), 1.3)
    m.add(paint("a80f3a", rough=0.01, clear=0.60), fluid)
    p = rng.uniform((-20, -36, 16), (20, 36, 77), (2600, 3))
    p = p[far(p.astype(np.float32), 4.5) < 0][:420] / 1000
    flake = (np.array([(0.9, 0, 0), (0.2, 0.6, 0.1), (-0.8, 0.3, 0), (-0.4, -0.6, 0.12), (0.4, -0.5, 0)]), np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4], [2, 1, 0], [3, 2, 0], [4, 3, 0]]))
    m.add(real("Metal042A", "e0b25a", rough=0.2, wide=0.05, glow=0.12), many(flake, p, rng.normal(size=p.shape), rng.uniform(0, 6, len(p)), rng.uniform(0.0005, 0.0017, len(p))))
    m.add(paint("ff9ab8", glow=1.6), _motes(rng, 60, lambda a, b, c: p[(a * len(p)).astype(int)] + 0.002, (0.0001, 0.0003)))
    # The foot, with four leaves that hold the heart
    foot = [(0, 0.0010), (0.0240, 0.0010), (0.0250, 0.0), (0.0266, 0.0004), (0.0270, 0.0020), (0.0262, 0.0038), (0.0240, 0.0048), (0.0232, 0.0060), (0.0170, 0.0078), (0.0110, 0.0102), (0.0084, 0.0128), (0.0096, 0.0142), (0.0084, 0.0156), (0.0100, 0.0176), (0.0126, 0.0200), (0.0116, 0.0207), (0.0098, 0.0194), (0.0050, 0.0150), (0, 0.0140)]
    m += [spun(_line(foot, 0.0006, 0.0010), JEWEL, 132, lambda a, r, z: 0.0007 * (np.abs(np.sin(9 * a)) - 0.5) * np.interp(z, (0.0052, 0.0062, 0.0094, 0.0106), (0, 1, 1, 0))), rope(0.0258, 0.0009, 44, JEWEL, 0.0046)]
    t, s = np.linspace(0, 1, 14)[:, None], np.linspace(-1, 1, 9)[None]
    for k in range(4):
        half = 0.0052 * np.sin(math.pi * (0.20 + 0.79 * t)) ** 0.7
        path = curve([(0.0104, 0.0170), (0.0120, 0.0215), (0.0157, 0.0270), (0.0200, 0.0330)] if k % 2 else [(0.0100, 0.0170), (0.0108, 0.0215), (0.0125, 0.0270), (0.0150, 0.0330)], 14)
        leaf = np.dstack(np.broadcast_arrays(path[:, :1] + 0.0009 * (1 - s**2) + 0.0005 * np.exp(-((s / 0.16) ** 2)), half * s, path[:, 1:]))
        m.add(JEWEL, moved(sheet(leaf, 0.0007), yaw=k * ACROSS))
    # Its collar, the bow and the stone
    m += [spun(_line([(0.0129, 0.0862), (0.0142, 0.0864), (0.0147, 0.0874), (0.0138, 0.0884), (0.0138, 0.0906), (0.0147, 0.0916), (0.0142, 0.0926), (0.0129, 0.0928)], 0.0003, 0.0007), JEWEL, 96)]
    ribbon = bow(0.0165, SATIN)
    m.add(SATIN, put(moved(ribbon.mesh, yaw=math.pi / 2), (0.0134, 0, 0.0900), (1, 0, 0.05)))
    m += [spun(_line([(0.0, 0.1240), (0.0104, 0.1242), (0.0106, 0.1290), (0.0128, 0.1300), (0.0132, 0.1312), (0.0120, 0.1326), (0.0080, 0.1336), (0.0052, 0.1352), (0, 0.1356)], 0.0004, 0.0008), JEWEL, 96, lambda a, r, z: 0.0003 * np.cos(30 * a) * (np.abs(z - 0.1311) < 0.0008))]
    a = np.linspace(0, math.tau, 24, endpoint=False)
    outline = np.column_stack([16 * np.sin(a) ** 3, 13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)])[::-1] * 0.00066
    stone = facets(swept([np.column_stack([np.full(24, x), outline * k + (0, 0.1440)]) for k, x in ((0.40, -0.0056), (0.74, -0.0044), (1.0, -0.0010), (1.0, 0.0010), (0.74, 0.0044), (0.40, 0.0056))]))
    m.add(RUBY, stone)
    m.add(JEWEL, *(tube(curve([(x, y, 0.1335), (1.5 * x, 1.35 * y, 0.1372), (0.9 * x, 1.05 * y, 0.1405)], 10), np.linspace(0.0009, 0.0005, 10), 8) for x, y in ((0.0046, 0.0018), (0.0046, -0.0018), (-0.0046, 0.0018), (-0.0046, -0.0018))))
    return m


@_shown
def master_potion() -> Model:
    """Three globes on top of each other, blown in one piece, in a cage of brass with a handle."""
    m, rng = Whole(), np.random.default_rng(3)
    outer, cells = np.array([(0, 0.0090)]), []
    for r, z, low, high, waist in ((0.0470, 0.0560, 0.0091, 0.0975, [(0.0204, 0.0984), (0.0196, 0.0992), (0.0200, 0.1000)]), (0.0340, 0.1280, 0.1010, 0.1580, [(0.0132, 0.1588), (0.0124, 0.1596), (0.0128, 0.1604)]), (0.0220, 0.1780, 0.1612, 0.1980, [(0.0086, 0.1995), (0.0086, 0.2030)])):
        arc = lambda r, a, b, z=z: np.array([(r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(math.asin((a - z) / r), math.asin((b - z) / r), 48)])  # noqa: E731
        outer = np.vstack([outer, arc(r, low, high), waist])
        cells.append(np.vstack([[(0, low + 0.0012)], arc(r - 0.0017, low + 0.0018, high - 0.0006)]))
    m += [spun(outer, BLOWN, 128, _uneven(3, 0.0002))]
    for (r, z, colour, light, level), inside in zip(((0.0470, 0.0560, "dc7a1e", "ffc27a", 0.0700), (0.0340, 0.1280, "2a78cc", "a8d8ff", 0.1315), (0.0220, 0.1780, "5ea82c", "d2ff9a", 0.1835)), cells):
        m += [spun(np.vstack([inside, [(0, inside[-1, 1] + 0.0003)]])[::-1], BLOWN, 112), _liquid(inside, level, paint(colour, rough=0.01, clear=0.60))]
        low = float(inside[0, 1])

        def hanging(a, b, c, r=r, z=z, low=low, level=level):
            up = low + 0.001 + (level - low - 0.002) * c
            return polar(0.92 * np.sqrt(np.maximum((r - 0.0025) ** 2 - (up - z) ** 2, 0) * a), math.tau * b, up)

        m.add(paint(light, glow=1.7), _motes(rng, 90, hanging, (0.00010, 0.0085 * r + 0.0001)))
        m += _shimmer(rng, round(50000 * r), (paint(light, rough=0.4, glow=0.5), paint(colour, rough=0.4, glow=0.9)), 2, 0.9, lambda t, r=r, low=low, level=level: (0.10 * r + 0.62 * r * t, low + 0.12 * r + (level - low - 0.20 * r) * (0.5 + 0.4 * np.sin(4 * t))), (0.02 * r, 0.07 * r))
    # The cage: a foot with a moulded edge, four bands that are bowed around the globes, hoops, and rivets where they cross
    m += [spun(_line([(0.0, 0.0016), (0.0540, 0.0016), (0.0552, 0.0), (0.0590, 0.0), (0.0600, 0.0010), (0.0600, 0.0034), (0.0588, 0.0046), (0.0566, 0.0052), (0.0560, 0.0066), (0.0540, 0.0082), (0.0512, 0.0092), (0.0500, 0.0108), (0.0470, 0.0114), (0.0400, 0.0104), (0.0200, 0.0092), (0, 0.0090)], 0.0006, 0.0012), OLD_BRASS, 160), rope(0.0592, 0.0009, 90, OLD_BRASS, 0.0048)]
    line = finer(curve([(0.0530, 0.0095), (0.0560, 0.0250), (0.0566, 0.0560), (0.0510, 0.0900), (0.0420, 0.1120), (0.0398, 0.1290), (0.0352, 0.1560), (0.0268, 0.1850), (0.0205, 0.2060)], 90), 0.0015)
    way = np.gradient(line, axis=0)
    out = np.column_stack([way[:, 1], -way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True)
    s = np.array([(-1, -0.35), (-0.86, -0.5), (0.86, -0.5), (1, -0.35), (1, 0.20), (0.80, 0.5), (0.45, 0.32), (-0.45, 0.32), (-0.80, 0.5), (-1, 0.20)])[::-1] * (0.0031, 0.0021)
    band = [np.column_stack([p[0] + o[0] * s[:, 1], s[:, 0], p[1] + o[1] * s[:, 1]]) for p, o in zip(line, out)]
    m.add(OLD_BRASS, *(moved(swept(band), yaw=ACROSS * k + math.pi / 4) for k in range(4)))
    hoops = ((0.0548, 0.0560, 0.0034), (0.0384, 0.1280, 0.0030), (0.0192, 0.2060, 0.0040))
    for r, z, wide in hoops:
        m += [spun(_line([(r - 0.0006, z - wide), (r + 0.0005, z - wide), (r + 0.0011, z - wide + 0.0006), (r + 0.0005, z - wide + 0.0014), (r + 0.0005, z + wide - 0.0014), (r + 0.0011, z + wide - 0.0006), (r + 0.0005, z + wide), (r - 0.0006, z + wide)], 0.0003, 0.0008), OLD_BRASS, 144)]
        a = np.arange(4) * ACROSS + math.pi / 4
        m.add(DARK_BRASS, many(cabochon(0.0019, 0.0012, 7), polar(float(np.interp(z, line[:, 1], line[:, 0])) + 0.0010, a, z), polar(1.0, a, 0)))
    m += [spun(_line([(0, 0.2020), (0.0190, 0.2024), (0.0204, 0.2036), (0.0204, 0.2082), (0.0190, 0.2094), (0.0120, 0.2110), (0.0066, 0.2140), (0.0050, 0.2180), (0.0066, 0.2200), (0.0040, 0.2226), (0, 0.2230)], 0.0006, 0.0010), OLD_BRASS, 96)]
    arms = bent([(-0.0215, 0, 0.2062), (-0.0350, 0, 0.2062), (-0.0355, 0, 0.2470), (-0.0315, 0, 0.2500), (-0.0240, 0, 0.2500)], 0.008, 10)
    for s in (1, -1):
        m.add(OLD_BRASS, tube(finer(arms * (s, 1, 1), 0.002), 0.0042, 18), moved(ellipsoid((0.0058, 0.0058, 0.0044), rings=12, sides=24), (s * 0.0352, 0, 0.2140)))
    m += [Part(moved(part.mesh, (-0.0270, 0, 0.2500), 0, ACROSS), part.colour) for part in (
        spun(_line([(0, 0.0014), (0.0060, 0.0014), (0.0068, 0.0040), (0.0072, 0.0100), (0.0068, 0.0160), (0.0072, 0.0270), (0.0068, 0.0380), (0.0072, 0.0440), (0.0068, 0.0500), (0.0060, 0.0526), (0, 0.0526)], 0.0020, 0.0012), OILED, 64),
        *(spun(_line([(0, z), (0.0060, z), (0.0070, z + 0.0006), (0.0070, z + 0.0020), (0.0060, z + 0.0026), (0, z + 0.0026)], 0.0004, 0.0008), OLD_BRASS, 64) for z in (-0.0008, 0.0522)))]
    return m


def _mushroom(cap: float, high: float, foot, lean, colours, seed: int, dome=0.75, gills=34) -> Model:
    """A thin one with gills. Its foot is at a place, and its head so far off to a side. `colours` are those of its cap, as
    tones from its middle to its edge, of its gills and of its stem."""
    rng, m = np.random.default_rng(seed), Whole()
    top = np.array([foot[0] + lean[0], foot[1] + lean[1], foot[2] + high])
    path = curve([foot, (foot[0] + 0.15 * lean[0], foot[1] + 0.15 * lean[1], foot[2] + 0.5 * high), top], 18)
    stem = 0.16 * cap
    m.add(colours[2], tube(path, np.interp(np.linspace(0, 1, 18), (0, 0.12, 0.6, 1), (1.9 * stem, 1.25 * stem, stem, 0.9 * stem)), 14))
    t = np.linspace(0, ACROSS, 18)
    line = np.vstack([[(0.20 * cap, 0.02 * cap)], [(0.80 * cap, 0.02 * cap), (0.955 * cap, -0.03 * cap)], np.column_stack([cap * np.cos(t) ** 0.8, dome * cap * np.sin(t) + 0.10 * cap * np.exp(-((t - ACROSS) / 0.25) ** 2)])])
    phase = rng.uniform(0, 6)
    hood = spun(line, colours[1], 90, lambda a, r, z: 0.045 * cap * (r / cap) ** 2 * np.sin(3 * a + phase) + 0.02 * cap * (r / cap) ** 3 * np.sin(40 * a))
    p = hood.mesh[0] / cap
    streaks = 0.10 * np.sin(23 * np.arctan2(p[:, 1], p[:, 0]) + 3 * np.sin(5 * p[:, 0] + seed)) * np.hypot(p[:, 0], p[:, 1])
    hood = _toned(hood.mesh, 0.02 + 0.86 * np.hypot(p[:, 0], p[:, 1]) ** 2.2 + streaks + 0.10 * fine.humps(p, 0.5, seed), colours[0])
    a = np.arange(gills) * math.tau / gills
    s = np.linspace(0, 1, 6)
    r, up = (0.20 + 0.72 * s) * cap, (0.02 + 0.0 * s) * cap
    sheets = [fine.net(np.stack([np.column_stack([r * math.cos(b), r * math.sin(b), up - d * 0.16 * cap * np.sin(math.pi * (0.10 + 0.88 * s)) ** 0.7]) for d in (1, 0)])) for b in a]
    v, f = join(*sheets)
    tilt = (0.5 * rng.normal(0, 0.25) + 3.0 * lean[0], rng.normal(0, 0.12))
    m += placed([*hood, Part((np.vstack([v, v]), np.vstack([f, f[:, ::-1] + len(v)])), colours[1])], top - (0, 0, 0.02 * cap), rng.uniform(0, 6), tilt[0], tilt[1])
    return m


def _moss(spots, size: float, seed: int, **more) -> Model:
    """Tufts of scanned moss at places, about so high."""
    rng, found = np.random.default_rng(seed), []
    names = "abcdefhi"
    for at in spots:
        name = f"moss_01_{names[rng.integers(len(names))]}_LOD0"
        found += placed(scan("moss_01", (None, None, size * rng.uniform(0.7, 1.25)), only=name, back=False, **more), (at[0], at[1], at[2] - 0.10 * size), rng.uniform(0, math.tau), rng.normal(0, 0.15), rng.normal(0, 0.15))
    return found


@_shown
def glowing_jar() -> Model:
    """Moss and mushrooms that shine in the dark, in a jar with a lid of wood, and glow-worms that somebody caught."""
    m, rng = Whole(), np.random.default_rng(8)
    outer = np.vstack([[(0, 0.0012), (0.020, 0.0010)], _line([(0.0290, 0.0002), (0.0325, 0.0), (0.0364, 0.0050), (0.0365, 0.0740)], 0.0030, 0.0022), smooth([(0.0364, 0.0755), (0.0340, 0.0825), (0.0302, 0.0870), (0.0298, 0.0930)], 6)])
    glass, _ = _blown(outer, 0.0018, 0.0034, 8, paint("e4f2ea", rough=0.02, clear=0.93))
    m += [glass]
    ground = lambda r, a: 0.0125 + 0.0030 * np.sin(2 * a + 0.6) * r / 0.034 + 0.0040 * (1 - (r / 0.034) ** 2)  # noqa: E731
    r, a = np.linspace(0, 0.0344, 26)[::-1, None], np.arange(90) * math.tau / 90
    top = np.dstack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a), ground(r, a) + 0.0011 * fine.humps(np.dstack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a), 0 * a)).reshape(-1, 3), 0.007, 4).reshape(26, 90)))
    m += [skin(np.concatenate([top[:1] * (1, 1, 0) + (0, 0, 0.0042), top]), real("gravelly_sand", "2c2016", rough=0.95, wide=0.09))]
    spots = [(q * math.cos(b), q * math.sin(b), float(ground(q, b))) for q, b in zip(0.0310 * np.sqrt(rng.uniform(0.02, 1, 120)), rng.uniform(0, math.tau, 120))]
    m += _moss(spots, 0.0125, 3, tint="34501c")
    colours = _tones("grey_plaster", "1f5f4c", "8fd8b4", 7, (0.30, 0.45), wide=0.03, coat=0.5, glow=0.12), paint("86ecc4", rough=0.6, glow=0.60), real("grey_plaster", "a9c9b0", rough=0.6, wide=0.03, glow=0.07)
    for k, (a, far, high, cap) in enumerate(((0.3, 0.013, 0.050, 0.0100), (2.3, 0.015, 0.038, 0.0092), (4.2, 0.012, 0.060, 0.0112), (5.3, 0.019, 0.030, 0.0080), (1.4, 0.020, 0.024, 0.0058), (3.3, 0.022, 0.021, 0.0046), (4.7, 0.022, 0.018, 0.0040))):
        x, y = far * math.cos(a), far * math.sin(a)
        m += _mushroom(cap, high - 0.012, (0.82 * x, 0.82 * y, 0.0125), (0.18 * x, 0.18 * y), colours, k)
    # Glow-worms: a dark back, and light behind it
    at = np.column_stack([*(0.028 * np.sqrt(rng.uniform(0.1, 1, 9)) * f(b) for b in [rng.uniform(0, math.tau, 9)] for f in (np.cos, np.sin)), rng.uniform(0.030, 0.080, 9)])
    way = rng.normal(size=(9, 3)) * (1, 1, 0.4)
    m.add(paint("eaf56a", glow=3.0), many(ellipsoid((0.0008, 0.0008, 0.0011), (0, 0, -0.0009), 7, 10), at, way))
    m.add(paint("20170f", rough=0.35), many(ellipsoid((0.0009, 0.0009, 0.0018), (0, 0, 0.0008), 7, 10), at, way))
    wing = ellipsoid((0.0009, 0.0001, 0.0024), (0, 0, -0.0022), 6, 8)
    m.add(paint("b9b28a", rough=0.3, glow=0.05, clear=0.6), *(many(moved(wing, (s * 0.0005, 0.0006, 0.0014), 0, -s * 0.9, 0.5), at, way) for s in (1, -1)))
    # A turned lid on a disc of cork, and copper wire around the neck
    m += _cork("b", 0.0560, 0.0150, 0.0830)
    m += [spun(_line([(0, 0.0930), (0.0314, 0.0930), (0.0325, 0.0938), (0.0328, 0.0955), (0.0322, 0.0972), (0.0328, 0.0988), (0.0326, 0.1012), (0.0312, 0.1034), (0.0290, 0.1044), (0.0160, 0.1052), (0.0092, 0.1066), (0.0080, 0.1086), (0.0104, 0.1102), (0.0122, 0.1132), (0.0125, 0.1180), (0.0124, 0.1250), (0.0116, 0.1300), (0.0092, 0.1336), (0.0050, 0.1350), (0, 0.1352)], 0.0007, 0.0010), OILED, 112, lambda a, r, z: 0.00012 * np.sin(5200 * z) * (r > 0.012))]
    m += [_wound([(0.0301, 0.0872), (0.0299, 0.0915)], 0.00055, 5, COPPER_WIRE, 1)]
    t = np.linspace(0, 1, 60)
    twist = lambda k: np.column_stack([0.0312 + 0.0070 * t + 0.0008 * np.cos(34 * t + k), 0.0008 * np.sin(34 * t + k), 0.0893 - 0.0060 * t**2])  # noqa: E731
    m.add(COPPER_WIRE, *(tube(twist(k), 0.0005, 8) for k in (0, math.pi)))
    return m


@_shown
def hourglass() -> Model:
    """Turned rosewood and brass, glass with a neck as thin as a needle, and sand that runs."""
    m, rng = Whole(), np.random.default_rng(80)
    plate = _line([(0, 0.0006), (0.0385, 0.0006), (0.0398, 0.0), (0.0414, 0.0006), (0.0420, 0.0022), (0.0418, 0.0038), (0.0404, 0.0048), (0.0396, 0.0054), (0.0392, 0.0064), (0.0398, 0.0074), (0.0410, 0.0082), (0.0414, 0.0096), (0.0406, 0.0112), (0.0388, 0.0122), (0.0378, 0.0130), (0, 0.0130)], 0.0005, 0.0012)
    for line in (plate, (plate * (1, -1) + (0, 0.1590))[::-1]):
        m += laid(spun(line, ROSEWOOD, 144).mesh, ROSEWOOD)
    m += [spun(_line([(0.0386, z - 0.0011), (0.0400, z - 0.0010), (0.0405, z), (0.0400, z + 0.0010), (0.0386, z + 0.0011)], 0.0002, 0.0006), JEWEL, 144) for z in (0.0063, 0.1527)]
    half = [(0, 0), (0.0052, 0), (0.0055, 0.0008), (0.0052, 0.0022), (0.0038, 0.0030), (0.0034, 0.0042), (0.0044, 0.0054), (0.0040, 0.0066), (0.0027, 0.0080), (0.0025, 0.0120), (0.0030, 0.0240), (0.0036, 0.0400), (0.0034, 0.0500), (0.0027, 0.0560), (0.0040, 0.0572), (0.0044, 0.0584), (0.0036, 0.0596), (0.0046, 0.0616), (0.0060, 0.0665)]
    post = fine.lathe(_line([*half, *((r, 0.1330 - z) for r, z in half[-2::-1])], 0.0004, 0.0010), 36)
    corners = circle(0.0345, 4, 0.0130, math.pi / 4)
    m.add(OLD_BRASS, many(post, corners))
    m.add(OLD_BRASS, many(screw(0.0030, 0.0012, 20), corners * (1, 1, 0) + (0, 0, 0.1583)))
    outer = smooth([(0.0240, 0.0128), (0.0268, 0.0200), (0.0277, 0.0310), (0.0262, 0.0450), (0.0190, 0.0620), (0.0090, 0.0735), (0.0050, 0.0800), (0.0090, 0.0865), (0.0190, 0.0980), (0.0262, 0.1150), (0.0277, 0.1290), (0.0268, 0.1400), (0.0240, 0.1462)], 9)
    inner = _within(outer, np.interp(np.abs(outer[:, 1] - 0.080), (0, 0.006, 0.016), (0.0040, 0.0026, 0.0014)))
    m += [spun(np.vstack([outer, inner[::-1]]), BLOWN, 128, _uneven(80, 0.0002))]
    m += [spun(_line([(0.0236, z - 0.0016), (0.0276, z - 0.0016), (0.0284, z), (0.0276, z + 0.0016), (0.0236, z + 0.0016)], 0.0008, 0.0008), OLD_BRASS, 96) for z in (0.0146, 0.1444)]
    # Sand: a heap below with a small hollow where it falls, a funnel above, and what falls between
    wall = lambda z: np.maximum(np.interp(z, inner[:, 1], inner[:, 0]) - 0.0004, 0.0005)  # noqa: E731
    grainy = lambda a, r, z: np.clip(r / 0.002, 0, 1) * (0.00016 * np.sin(61 * a + 2100 * r) * np.sin(43 * a - 1700 * z) + 0.0002 * np.sin(3 * a + 500 * r))  # noqa: E731
    up, down = np.linspace(0.0150, 0.0330, 14), np.linspace(0.0812, 0.1130, 26)
    m += [spun(np.vstack([[(0, 0.0148)], np.column_stack([wall(up), up]), finer([(float(wall(0.0335)) - 0.0008, 0.0336), (0.0140, 0.0405), (0.0050, 0.0462), (0.0022, 0.0476), (0.0010, 0.0472), (0, 0.0468)], 0.0010)]), SAND, 120, grainy)]
    m += [spun(np.vstack([[(0, 0.0810)], np.column_stack([wall(down), down]), finer([(float(wall(0.1132)) - 0.0010, 0.1132), (0.0140, 0.1085), (0.0050, 0.1030), (0.0016, 0.1004), (0, 0.1000)], 0.0010)]), SAND, 120, grainy)]
    z = np.linspace(0.0815, 0.0470, 60)
    m.add(SAND, tube(np.column_stack([0.0001 * np.sin(900 * z), 0.0001 * np.cos(700 * z), z]), np.interp(z, (0.047, 0.060, 0.080), (0.00085, 0.00055, 0.00080)) * rng.uniform(0.8, 1.15, 60), 10))
    grains = np.column_stack([*(rng.normal(0, 0.0010, 150) for _ in range(2)), rng.uniform(0.0475, 0.0790, 150)])
    m.add(SAND, many(facets(fine.globe(1)), grains, size=rng.uniform(0.00008, 0.0002, 150)))
    a, q = rng.uniform(0, math.tau, 260), 0.022 * rng.uniform(0.05, 1, 260)
    m.add(SAND, many(facets(fine.globe(1)), np.column_stack([q * np.cos(a), q * np.sin(a), np.interp(q, (0, 0.0022, 0.0050, 0.0140, 0.0250), (0.0470, 0.0476, 0.0462, 0.0405, 0.0336))]), size=rng.uniform(0.0001, 0.0003, 260)))
    m.add(paint("ffdc8a", glow=1.8), many(fine.globe(2), np.column_stack([*(rng.normal(0, 0.0014, 30) for _ in range(2)), rng.uniform(0.0480, 0.0990, 30)]), size=rng.uniform(0.00010, 0.00024, 30)))
    knob = [(0.0, 0.1586), (0.0098, 0.1588), (0.0104, 0.1600), (0.0096, 0.1614), (0.0062, 0.1626), (0.0056, 0.1640), (0.0074, 0.1652), (0.0104, 0.1668), (0.0120, 0.1696), (0.0125, 0.1740), (0.0125, 0.1905), (0.0118, 0.1944), (0.0098, 0.1972), (0.0060, 0.1986), (0, 0.1988)]
    m += [spun(_line(knob, 0.0007, 0.0010), OLD_BRASS, 144, lambda a, r, z: 0.0004 * (np.abs(np.sin(12 * a)) - 1) * np.interp(z, (0.1690, 0.1712, 0.1910, 0.1935), (0, 1, 1, 0)))]
    return m


# ---------------------------------------------------------------- goldsmith's work


SILVER = _tones("Metal049A", "b4aea1", "26241f", 12, (0.24, 0.60), wide=0.10, bump=0.6)
PEARLS = paint("a59680", rough=0.30, coat=0.8)
WORN_GOLD = _tones("Metal042A", "d2a04a", "50300f", 9, (0.17, 0.48), wide=0.10, bump=0.5)
VELVET = real("velour_velvet", "431f50", rough=0.90, wide=0.17, bump=1.5)
LAPIS = real("Marble016", "1e2f6e", rough=0.13, wide=0.09, coat=0.5)


def _cut_stone(r: float, high: float, n=10) -> Mesh:
    """A round stone with facets, its edge on z = 0."""
    a = np.arange(n) * math.tau / n
    rows = [np.column_stack([r * k * np.cos(a + turn * math.pi / n), r * k * np.sin(a + turn * math.pi / n), np.full(n, high * z)]) for k, z, turn in ((0.90, -0.30, 0), (1.0, 0.0, 0), (0.99, 0.12, 0), (0.80, 0.66, 1), (0.50, 1.0, 0))]
    return facets(swept(rows))


def _bezel(r: float, beads=22) -> Mesh:
    """What holds a round stone: a wall of gold with a thin edge that leans over it, and beads around its foot."""
    wall = fine.lathe(_line([(0, -0.10 * r), (1.16 * r, -0.10 * r), (1.16 * r, 0.10 * r), (1.09 * r, 0.24 * r), (1.0 * r, 0.27 * r), (0.96 * r, 0.20 * r)], 0.0002, 0.0005), 40)
    return join(wall, *(ellipsoid((0.115 * r,) * 3, at, 5, 8) for at in circle(1.26 * r, beads, 0.02 * r)))


@_shown
def star_wand() -> Model:
    """Violet lacquer with gold wire and small stars let into it, and a star of gold around a stone that glows."""
    m, z, rng = Whole(), 0.0098, np.random.default_rng(47)
    lying = lambda part, x=-0.158, way=1: Part(moved(part.mesh, (x, 0, z), 0, way * ACROSS), part.colour)  # noqa: E731
    line = _line([(0, 0), (0.0076, 0), (0.0092, 0.0060), (0.0093, 0.0170), (0.0087, 0.0182), (0.0087, 0.0200), (0.0093, 0.0212), (0.0093, 0.0240), (0.0087, 0.0252), (0.0087, 0.0270), (0.0092, 0.0282), (0.0091, 0.1000), (0.0086, 0.1500), (0.0081, 0.2000), (0.0076, 0.2440), (0.0076, 0.2560), (0, 0.2560)], 0.0008, 0.0012)
    m += [lying(spun(line, real("rosewood_veneer1", "2f2238", rough=0.24, wide=0.30, coat=0.8), 72))]
    s = np.linspace(0.034, 0.236, 420)
    r = np.interp(s, line[:, 1], line[:, 0])
    for turn, thick in ((0.0, 0.00085), (0.55, 0.00040), (-0.55, 0.00040)):
        a = 70 * s + turn
        m += [lying(Part(tube(np.column_stack([(r + 0.0001) * np.cos(a), (r + 0.0001) * np.sin(a), s]), thick, 8), JEWEL))]
    # Stars of leaf gold in the lacquer, where the wires leave room
    s = rng.uniform(0.0350, 0.2350, 230)
    a, at_ = 70 * s + math.pi + rng.uniform(-2.3, 2.3, 230), np.interp(s, line[:, 1], line[:, 0]) + 0.00004
    points = np.arange(10) * math.pi / 5
    leaf = np.vstack([[(0, 0, 0.14)], np.column_stack([np.cos(points), np.sin(points)]) * np.array([1, 0.42] * 5)[:, None] @ np.eye(2, 3)]), np.column_stack([np.zeros(10, dtype=int), 1 + np.arange(10), 1 + (np.arange(10) + 1) % 10])
    where = lambda some: (polar(at_[some], a[some], s[some]), polar(1.0, a[some], 0.0))  # noqa: E731
    m += [lying(Part(many(facets(leaf), *where(slice(0, 80)), rng.uniform(0, 6, 80), 0.0007 + 0.0013 * rng.uniform(size=80) ** 2), JEWEL)), lying(Part(many(ellipsoid((1, 1, 0.5), rings=4, sides=7), *where(slice(80, None)), 0.0, rng.uniform(0.00012, 0.00030, 150)), JEWEL))]
    m += [lying(spun(_line([(0.0086, at - 0.0011), (0.0096, at - 0.0008), (0.0098, at), (0.0096, at + 0.0008), (0.0086, at + 0.0011)], 0.0003, 0.0005), JEWEL, 64)) for at in (0.0191, 0.0261, 0.0330, 0.2370)]
    m += [lying(spun(_line([(0.0078, -0.0010), (0.0096, -0.0006), (0.0097, 0.0008), (0.0082, 0.0018), (0.0060, 0.0024), *((0.0096 * math.cos(b), 0.0084 + 0.0066 * math.sin(b)) for b in np.linspace(-0.95, 1.25, 30)), (0.0024, 0.0150), (0, 0.0156)], 0.0003, 0.0005), JEWEL, 96, lambda a, r, z: 0.0005 * (np.abs(np.sin(5 * a)) - 0.7) * np.interp(z, (0.0040, 0.0056, 0.0110, 0.0130), (0, 1, 1, 0))), -0.158, -1)]
    # The cup of leaves out of which the star grows
    leaves = lambda a, r, z: 0.0009 * (np.abs(np.cos(3 * a)) - 0.6) * np.interp(z, (0.006, 0.010, 0.017, 0.020), (0, 1, 1, 0.4))  # noqa: E731
    m += [lying(spun(_line([(0.0074, 0), (0.0094, 0.0004), (0.0097, 0.0016), (0.0090, 0.0028), (0.0076, 0.0034), (0.0070, 0.0052), (0.0076, 0.0080), (0.0092, 0.0130), (0.0096, 0.0170), (0.0086, 0.0196), (0.0060, 0.0200), (0.0046, 0.0220), (0.0040, 0.0300), (0, 0.0300)], 0.0005, 0.0007), JEWEL, 96, leaves), 0.0975)]
    at, turns = np.array([0.146, 0, 0]), np.arange(10) * math.pi / 5
    corners = np.column_stack([np.cos(turns), np.sin(turns)]) * np.array([0.0470, 0.0200] * 5)[:, None]
    star = facets(swept([np.column_stack([corners * k, np.full(10, h)]) for k, h in ((0.35, 0.0), (0.96, 0.0042), (1.0, 0.0058), (1.0, 0.0078), (0.95, 0.0090), (0.03, 0.0158))]))
    m.add(JEWEL, moved(star, at))
    edge = finer(np.vstack([corners, corners[:1]]) * 0.985, 0.0016)
    m.add(JEWEL, moved(many(ellipsoid((0.00062, 0.00062, 0.00055), rings=5, sides=8), np.column_stack([edge, np.full(len(edge), 0.0084)])), at))
    opal = real("Ice002", "9fd6da", rough=0.05, wide=0.030, coat=1.0, glow=0.30)
    m.add(opal, moved(fine.lathe([(0.0086 * math.cos(b), 0.0145 + 0.0047 * math.sin(b)) for b in np.linspace(0, ACROSS, 14)], 48), at))
    m.add(JEWEL, moved(_bezel(0.0086, 26), at + (0, 0, 0.0144)))
    small = at + np.column_stack([0.0285 * np.cos(turns[::2]), 0.0285 * np.sin(turns[::2]), np.full(5, 0.0116)])
    m.add(opal, many(cabochon(0.0024, 0.0015), small))
    m.add(JEWEL, many(_bezel(0.0024, 14), small))
    return m


@_shown
def crown() -> Model:
    """Gold with rubies, sapphires and pearls, over a cap of velvet."""
    m, r0 = Whole(), 0.0512
    turns = np.arange(8) * math.pi / 4

    def chased(a, r, z):  # a wreath of leaves between the stones
        t = (a * 8 / math.tau + 0.5) % 1 - 0.5
        vine = np.abs(z - 0.0110 - 0.0026 * np.sin(math.tau * 1.5 * (np.abs(t) - 0.17) / 0.33))
        leaf = np.exp(-((vine / 0.0006) ** 2)) + 0.8 * np.exp(-((np.hypot((np.abs(t) - 0.26) * 0.040, z - 0.0085) / 0.0013) ** 4)) + 0.8 * np.exp(-((np.hypot((np.abs(t) - 0.38) * 0.040, z - 0.0135) / 0.0013) ** 4))
        return 0.00055 * leaf * (np.abs(t) > 0.15) * np.clip((0.0065 - np.abs(z - 0.0110)) / 0.001, 0, 1) * (r > 0.0505)

    inner, outer = [(0.0478, 0.0220), (0.0478, 0.0004)], [(0.0486, 0.0), (0.0522, 0.0), (0.0530, 0.0010), (0.0530, 0.0024), (0.0522, 0.0034), (0.0513, 0.0040)]
    line = np.vstack([_line([*inner, *outer], 0.0004, 0.0008), finer([(0.0512, 0.0042), (0.0512, 0.0180)], 0.0005), _line([(0.0513, 0.0182), (0.0524, 0.0188), (0.0531, 0.0200), (0.0526, 0.0216), (0.0508, 0.0222), (0.0478, 0.0220)], 0.0004, 0.0008)])
    band = spun(line, JEWEL, 480, chased)
    x, y, z = band.mesh[0].T
    m += _toned(band.mesh, 0.04 + 0.64 * (np.abs(z - 0.0110) < 0.0066) * (np.hypot(x, y) > 0.0505) * (1 - np.clip(chased(np.arctan2(y, x), np.hypot(x, y), z) / 0.0004, 0, 1)), WORN_GOLD)
    m += [rope(0.0524, 0.0008, 150, JEWEL, 0.0042), rope(0.0524, 0.0008, 150, JEWEL, 0.0178)]
    at, out = polar(0.0514, turns, 0.0110), polar(1.0, turns, 0.0)
    for some, colour in ((slice(0, None, 2), RUBY), (slice(1, None, 2), SAPPHIRE)):
        m.add(colour, many(_cut_stone(0.0052, 0.0026), at[some] + 0.0006 * out[some], out[some], 0.2))
    m.add(JEWEL, many(_bezel(0.0052, 26), at, out))
    # Eight points like lilies, each with a stone and a pearl
    t, s = np.linspace(0, 1, 34)[:, None], np.linspace(-1, 1, 15)
    half = np.interp(t, (0, 0.06, 0.16, 0.27, 0.36, 0.45, 0.55, 0.68, 0.84, 1), (0.0165, 0.0150, 0.0088, 0.0052, 0.0060, 0.0082, 0.0080, 0.0058, 0.0030, 0.0014))
    for k, a in enumerate(turns):
        r, z = r0 + 0.0014 * t, 0.0205 + 0.0290 * t
        front = polar(r + 0.0006 + 0.0009 * (1 - s**2) + 0.0005 * np.exp(-((s / 0.14) ** 2)), a + half * s / r0, z)
        back = polar(r - 0.0006, a + half * s[::-1] / r0, z)
        m += [skin(np.concatenate([front, back], axis=1), JEWEL)]
        m.add(JEWEL, *(tube(polar(r[:, 0] + 0.0005, a + e * half[:, 0] / r0, z[:, 0]), 0.0007, 8) for e in (1, -1)))
    lilies = polar(r0 + 0.0022, turns, 0.0205 + 0.0290 * 0.48)
    m.add(SAPPHIRE, many(_cut_stone(0.0026, 0.0014, 8), lilies[::2] + 0.0004 * out[::2], out[::2]))
    m.add(RUBY, many(_cut_stone(0.0026, 0.0014, 8), lilies[1::2] + 0.0004 * out[1::2], out[1::2]))
    m.add(JEWEL, many(_bezel(0.0026, 16), lilies, out))
    v, f = fine.globe(12)  # grown in shells, so no two are alike, and each is pinned from above
    m.add(PEARLS, *((v * 0.0045 * (1 + 0.035 * fine.humps(v, 1.2, 90 + k))[:, None] + (0.0526 * math.cos(a), 0.0526 * math.sin(a), 0.0533), f) for k, a in enumerate(turns)))
    m.add(JEWEL, *(moved(cabochon(0.0012, 0.0009, 6), (0.0526 * math.cos(a), 0.0526 * math.sin(a), 0.0577)) for a in turns))
    m.add(JEWEL, many(fine.lathe(_line([(0, -0.0008), (0.0030, -0.0002), (0.0036, 0.0012), (0.0030, 0.0014), (0, 0.0006)], 0.0002, 0.0006), 24), polar(0.0526, turns, 0.0488)))
    # Four arches with rails, and pearls between them
    path = finer(curve([(0.0498, 0.0215), (0.0504, 0.0330), (0.0482, 0.0540), (0.0400, 0.0725), (0.0250, 0.0832), (0.0085, 0.0862)], 60), 0.0010)
    way = np.gradient(path, axis=0)
    n = np.column_stack([way[:, 1], -way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True)
    wide = np.interp(np.linspace(0, 1, len(path)), (0, 1), (0.0031, 0.0020))
    spots = np.array([[np.interp(x, np.linspace(0, 1, len(path)), c) for c in (path[:, 0], path[:, 1], n[:, 0], n[:, 1])] for x in np.linspace(0.07, 0.93, 21)])
    for a in np.arange(4) * ACROSS + math.pi / 8:
        turn = lambda mesh, a=a: moved(mesh, yaw=a)  # noqa: E731
        m.add(JEWEL, turn(sheet([[(p[0], w * u, p[1]) for u in (-1, 0, 1)] for p, w in zip(path, wide)], 0.0010)), *(turn(tube(np.column_stack([path[:, 0] + 0.0006 * n[:, 0], e * wide, path[:, 1] + 0.0006 * n[:, 1]]), 0.0008, 9)) for e in (1, -1)))
        m.add(PEARLS, turn(many(fine.globe(5), np.column_stack([spots[:, 0] + 0.0012 * spots[:, 2], 0 * spots[:, 0], spots[:, 1] + 0.0012 * spots[:, 3]]), size=np.linspace(0.0014, 0.0010, 21))))

    def pleats(a, r, z):  # the cap is drawn together at its top, and bulges between the arches
        up = np.clip((z - 0.020) / 0.050, 0, 1)
        return 0.0016 * np.cos(4 * a + ACROSS) * np.sin(math.pi * up) + 0.0010 * up * np.sin(26 * a + 1.5 * np.sin(3 * a)) * np.clip(r / 0.012, 0, 1) + 0.0007 * np.sin(5 * a + 160 * z) * np.sin(3 * a - 90 * z) * np.clip(r / 0.012, 0, 1)

    cap = finer(smooth([(0.0470, 0.0040), (0.0474, 0.0200), (0.0466, 0.0350), (0.0432, 0.0500), (0.0368, 0.0615), (0.0270, 0.0705), (0.0150, 0.0752), (0.0, 0.0765)], 6), 0.0016)
    m += [spun(np.vstack([[(0, 0.0040)], cap]), VELVET, 260, pleats)]
    # The orb
    m += [spun(_line([(0, 0.0840), (0.0082, 0.0843), (0.0090, 0.0854), (0.0082, 0.0866), (0.0058, 0.0874), *((0.0118 * math.cos(b), 0.1010 + 0.0132 * math.sin(b)) for b in np.linspace(-1.12, 1.18, 40)), (0.0040, 0.1144), (0.0052, 0.1156), (0.0050, 0.1168), (0.0028, 0.1178), (0, 0.1180)], 0.0006, 0.0008), JEWEL, 128, lambda a, r, z: -0.0003 * np.exp(-(((np.abs(z - 0.1010) - 0.0024) / 0.0003) ** 2)) - 0.0003 * np.exp(-((np.abs(np.sin(2 * a)) * r / 0.0003) ** 2)) * (np.abs(z - 0.1010) > 0.0026) * (z > 0.090) * (z < 0.1120))]
    m.add(PEARLS, many(fine.globe(4), circle(0.0118, 20, 0.1010), size=0.0008))
    return m


def _case(x: float, y: float, corner: float, levels) -> Mesh:
    """A box with round corners, from below upwards: how far its sides lie further in, and how high."""
    rows = [np.column_stack([_round_rectangle(x - i, y - i, max(corner - i, 0.0003), 5), np.full(24, z)]) for i, z in levels]
    return swept(rows)


@_shown
def gem_box() -> Model:
    """A small chest of violet wood in gilded straps. Its lid does not quite shut, and what is in it shines."""
    m = Whole()
    joint = lambda z: [(0, z - 0.0005), (0.0005, z), (0, z + 0.0005)]  # between two boards  # noqa: E731
    m.add(SHELLAC, _case(0.0580, 0.0400, 0.0020, [(0.0010, 0.0066), (0, 0.0078), *joint(0.0240), *joint(0.0415), (0, 0.0566), (0.0008, 0.0574)]))
    m.add(paint("150c10", rough=0.9), *(_case(0.0579, 0.0399, 0.0019, [(0, z - 0.0005), (0, z + 0.0005)]) for z in (0.0240, 0.0415)))
    m.add(paint("ffcf7a", glow=0.55), _case(0.0550, 0.0372, 0.0015, [(0, 0.0560), (0, 0.0625)]))
    m.add(JEWEL, *(_case(0.0586, 0.0406, 0.0024, [(0.0010, z - h), (0, z - h + 0.0006), (0, z + h - 0.0006), (0.0010, z + h)]) for z, h in ((0.0568, 0.0013), (0.0616, 0.0012))), _case(0.0592, 0.0412, 0.0030, [(0.0014, 0.0058), (0.0002, 0.0064), (0, 0.0078), (0.0002, 0.0092), (0.0012, 0.0100)]))
    a = np.linspace(0, math.pi, 97)
    split_ = sum(np.exp(-(((a - k) / 0.014) ** 2)) for k in (0.52, 1.05, ACROSS, math.pi - 1.05, math.pi - 0.52))
    bow_ = lambda out: np.column_stack([(0.0398 + out) * np.cos(a), 0.0612 + (0.0226 + out) * np.sin(a)])  # noqa: E731
    lid = [np.column_stack([np.full(97, x), bow_(out - 0.0007 * split_)]) for x, out in ((-0.0584, -0.0010), (-0.0576, 0.0), (0.0, 0.0), (0.0576, 0.0), (0.0584, -0.0010))]
    m += [skin(np.stack(lid), SHELLAC, False)]
    ends = bow_(-0.0010 - 0.0007 * split_)
    fan = np.column_stack([np.zeros(95, dtype=int), np.arange(1, 96), np.arange(2, 97)])
    m.add(SHELLAC, *((np.column_stack([np.full(97, s * 0.0584), ends]), fan[:, ::s]) for s in (1, -1)))
    m.add(JEWEL, *(tube(np.column_stack([np.full(97, s * 0.0581), bow_(-0.0002)]), 0.0010, 9) for s in (1, -1)))
    # Straps with a raised rim and rivets, hinges behind, and a hasp in front
    for x in (-0.036, 0.036):
        front = [(-0.0374, 0.0062), (-0.0404, 0.0066), (-0.0406, 0.0090), (-0.0406, 0.0566)]
        for line in (front, [(-y, z) for y, z in front[::-1]], [tuple(p) for p in bow_(0.0005)[2:-2:3]]):
            m.add(GILT, sheet([[(x + w, y, z) for y, z in line] for w in (-0.0050, 0.0050)], 0.0010))
            m.add(JEWEL, *(sheet([[(x + s * 0.0045 + w, y, z) for y, z in line] for w in (-0.0006, 0.0006)], 0.0020) for s in (1, -1)))
        rivets = np.array([(x, s * 0.0411, z) for s in (1, -1) for z in (0.0165, 0.0325, 0.0490)])
        m.add(OLD_BRASS, many(cabochon(0.0017, 0.0010, 6), rivets, rivets * (0, 1, 0)))
        lid_ = np.array([(x, 0.0403 * math.cos(b), 0.0612 + 0.0231 * math.sin(b)) for b in (0.30, 0.80, 1.25, math.pi - 1.25, math.pi - 0.80, math.pi - 0.30)])
        m.add(OLD_BRASS, many(cabochon(0.0017, 0.0010, 6), lid_, (lid_ - (x, 0, 0.0612)) * (0, 1, 1.7)))
        for k, w in enumerate((-0.0040, 0.0, 0.0040)):
            m.add(OLD_BRASS, moved(cylinder(0.0023, 0.0018, sides=20), (x + w, 0.0420, 0.0592), 0, ACROSS))
    # Corners of sheet brass, cut in a curve
    s = np.linspace(-1, 1, 25)
    corner = np.vstack([np.column_stack([np.linspace(0.0440, 0.0562, 9)[:-1], np.full(8, 0.0404)]), [(0.0562 + 0.0022 * math.cos(b), 0.0382 + 0.0022 * math.sin(b)) for b in np.linspace(ACROSS, 0, 9)], np.column_stack([np.full(8, 0.0584), np.linspace(0.0382, 0.0262, 9)[1:]])])
    high = 0.0100 + 0.0135 * (1 - np.abs(s) ** 1.4) + 0.0012 * np.cos(9 * s) * (1 - np.abs(s))
    plate = np.stack([np.column_stack([corner, 0.0090 + (high - 0.0090) * t]) for t in np.linspace(0, 1, 7)])
    for sx in (1, -1):
        for sy in (1, -1):
            m.add(GILT, sheet(plate * (sx, sy, 1), 0.0009))
            m.add(OLD_BRASS, many(cabochon(0.0011, 0.0007, 6), [(sx * 0.0505, sy * 0.0408, 0.0138), (sx * 0.0588, sy * 0.0325, 0.0138), (sx * 0.0578, sy * 0.0398, 0.0190)], [(0, sy, 0), (sx, 0, 0), (sx, sy, 0)]))
    foot = fine.lathe(_line([(0, 0), (0.0036, 0), (0.0060, 0.0010), (0.0070, 0.0030), (0.0062, 0.0050), (0.0044, 0.0058), (0.0050, 0.0066), (0, 0.0070)], 0.0005, 0.0007), 36)
    m.add(OLD_BRASS, many(foot, [(x, y, 0) for x in (-0.048, 0.048) for y in (-0.031, 0.031)]))
    m.add(JEWEL, moved(rounded_block((0.0042, 0.0009, 0.0074), 0.0008), (0, -0.0414, 0.0584)), moved(ellipsoid((0.0018, 0.0016, 0.0018), rings=8, sides=16), (0, -0.0428, 0.0560)), moved(ring(0.0030, 0.0007, sides=24, around=8), (0, -0.0420, 0.0508), roll=ACROSS))
    # Three stones in front, each in a frame of beads and wire
    gems = np.array([(x, -0.0402, 0.0320) for x in (-0.019, 0.0, 0.019)])
    out = np.tile((0, -1.0, 0), (3, 1))
    stone = step_cut(0.0062, 0.0076, 0.0024, [(0.0004, 0.0006), (0, 0.0014), (0.0009, 0.0025), (0.0018, 0.0033), (0.0024, 0.0035), (0.0033, 0.0031), (0.0043, 0.0025), (0.0055, 0.0016)])  # and down again, as one looks into it
    for k, colour in enumerate((RUBY, GREEN_STONE, SAPPHIRE)):
        m.add(colour, many(stone, gems[k : k + 1], out[k : k + 1]))
    frame = lambda x, y, r, z: np.array([(*p, z) for p in _round_rectangle(x, y, r, 6)])  # noqa: E731
    setting = join(swept([frame(x, y, 0.0030, z) for x, y, z in ((0.0070, 0.0084, -0.0006), (0.0070, 0.0084, 0.0010), (0.0064, 0.0078, 0.0016), (0.0056, 0.0070, 0.0012))]), many(ellipsoid((0.0006,) * 3, rings=5, sides=8), finer(np.vstack([frame(0.0078, 0.0092, 0.0034, 0.0003)] * 2)[:29], 0.0013)))
    m.add(JEWEL, many(setting, gems, out))
    m.add(JEWEL, *(many(ellipsoid((0.0013, 0.0013, 0.0010), rings=8, sides=12), [(x + dx, -0.0402, 0.0320 + dz) for dx, dz in ((0, 0.0108), (0, -0.0108))], [(0, -1, 0)] * 2) for x in (-0.019, 0.0, 0.019)))
    # A handle that turns in two eyes on the lid
    grip = spun(_line([(0, -0.0225), (0.0056, -0.0225), (0.0066, -0.0205), (0.0070, -0.0150), (0.0070, 0.0150), (0.0066, 0.0205), (0.0056, 0.0225), (0, 0.0225)], 0.0010, 0.0008), JEWEL, 96, lambda a, r, z: 0.0006 * (np.abs(np.sin(3 * a + 420 * z)) - 1) * np.clip((0.0195 - np.abs(z)) / 0.002, 0, 1) * (r > 0.005))
    m += [Part(moved(grip.mesh, (0, 0, 0.1130), 0, ACROSS), grip.colour)]
    for s in (1, -1):
        m.add(JEWEL, tube(curve([(s * 0.0215, 0, 0.1130), (s * 0.0285, 0, 0.1115), (s * 0.0312, 0, 0.1040), (s * 0.0312, 0, 0.0930), (s * 0.0305, 0, 0.0868)], 30), np.interp(np.linspace(0, 1, 30), (0, 0.3, 1), (0.0048, 0.0042, 0.0034)), 16))
        m.add(OLD_BRASS, moved(fine.lathe(_line([(0, -0.0010), (0.0066, -0.0010), (0.0070, 0.0004), (0.0062, 0.0014), (0.0042, 0.0020), (0.0036, 0.0036), (0, 0.0040)], 0.0004, 0.0006), 32), (s * 0.0305, 0, 0.0835)), moved(ellipsoid((0.0050, 0.0034, 0.0040), rings=12, sides=20), (s * 0.0305, 0, 0.0880)))
    return m


@_shown
def cube_of_knowledge() -> Model:
    """Lapis in a frame of gold. On each of its sides a figure of another number, and a little light in the lines."""
    m, z0, rng = Whole(), 0.0352, np.random.default_rng(9)
    m.add(LAPIS, block((0.0326, 0.0326, 0.0326), (0, 0, z0)))
    sides = [((math.cos(k * ACROSS), math.sin(k * ACROSS), 0), (-math.sin(k * ACROSS), math.cos(k * ACROSS), 0), (0, 0, 1)) for k in range(4)] + [((0, 0, 1), (0, 1, 0), (-1, 0, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0))]
    glow, gold = paint("58d8d0", rough=0.3, glow=0.50), []
    flake = np.array([(0.9, 0, 0), (0.2, 0.7, 0), (-0.8, 0.3, 0), (-0.4, -0.6, 0), (0.5, -0.5, 0)]), np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4]])
    for k, (n, u, v) in enumerate(np.array(sides, dtype=float)):
        on = lambda x, y, lift=0.0002, n=n, u=u, v=v: (np.outer(n, np.full(np.shape(x), 0.0326 + lift)) + np.outer(u, x) + np.outer(v, y)) + np.array([[0], [0], [z0]])  # noqa: E731
        count, step = ((5, 2), (6, 2), (7, 3), (8, 3), (9, 4), (12, 5))[k]
        star = [_corners(count, 0.0188, 90, step)] if math.gcd(count, step) == 1 else [_corners(count // 2, 0.0188, 90 + t * 360 / count) for t in range(2)]
        m.add(glow, _traced([*star, _round(r=0.0204, n=90)], on, 0.00055), _traced([line for i in range(count) for line in _sign(i + 3 * k, *(0.0228 * np.array([math.cos(math.tau * (i + 0.5) / count + ACROSS), math.sin(math.tau * (i + 0.5) / count + ACROSS)])), 0.0011)] if k < 5 else [_round(r=0.01)], on, 0.00030, 0.0004), _traced(_sign(2 * k + 6, 0, 0, 0.0036), on, 0.00055))
        ticks = [np.array([(math.cos(b), math.sin(b))]) * [[0.0252], [0.0264 if i % 5 else 0.0274]] for i, b in enumerate(np.arange(60) * math.tau / 60)]
        gold += [_traced([_round(r=0.0252, n=100), _round(r=0.0215, n=90), _round(r=0.0066, n=48), *ticks], on, 0.00042), *(_traced([_round(sx * 0.0252, sy * 0.0252, 0.0022, n=24), _round(sx * 0.0252, sy * 0.0252, 0.0008, n=12)], on, 0.00040) for sx in (1, -1) for sy in (1, -1))]
        p = rng.normal(0, 0.006, (260, 2)) + rng.uniform(-0.028, 0.028, (13, 2)).repeat(20, axis=0)
        p = p[np.abs(p).max(axis=1) < 0.0295]
        gold.append(many(flake, np.array(on(p[:, 0], p[:, 1], 0.00008)).T, np.tile(n, (len(p), 1)), rng.uniform(0, 6, len(p)), 0.0001 + 0.0006 * rng.uniform(size=len(p)) ** 3))
    m.add(JEWEL, *gold)
    # The frame: bars with a rounded edge, a thin rope inside of them, and caps on the corners
    bar = _line([(-0.0026, -0.0026), (0.0012, -0.0026), (0.0012, -0.0016), (0.0022, -0.0008), (0.0022, 0.0022), (-0.0008, 0.0022), (-0.0016, 0.0012), (-0.0026, 0.0012)], 0.0007, 0.0008)
    beams = []
    for k in range(4):
        c, s = math.cos(k * ACROSS), math.sin(k * ACROSS)
        section = bar @ np.array([[c, s], [-s, c]]) + 0.0328 * np.array([c - s, s + c])
        beams.append(swept([np.column_stack([section, np.full(len(section), x)]) for x in np.linspace(-0.0290, 0.0290, 5)]))
    beams = join(*beams)
    m.add(JEWEL, *(moved(beams, (0, 0, z0), yaw, lean) for yaw, lean in ((0, 0), (0, ACROSS), (ACROSS, ACROSS))))
    cap = rounded_block((0.0058, 0.0058, 0.0058), 0.0014, steps=5)
    for sx in (1, -1):
        for sy in (1, -1):
            for sz in (1, -1):
                at = np.array([0.0300 * sx, 0.0300 * sy, z0 + (0.0300 if sz > 0 else -0.0293)])
                m.add(JEWEL, moved(cap, at))
                m.add(OLD_BRASS, *(put(fine.lathe([(0, -0.0002), (0.0030, -0.0002), (0.0030, 0.0003), (0.0022, 0.0008), (0.0010, 0.0011), (0, 0.0011)], 24), at + 0.0058 * np.array(way), way) for way in ((sx, 0, 0), (0, sy, 0), (0, 0, sz)) if not (sz < 0 and way[2] < 0)))
    return m


def _creature(path, wide, high, relief, colour: Paint, sides=36) -> Part:
    """A long body along a line, wider than high or higher than wide, whose belly looks to the axis of the thing that it winds around."""
    p = np.asarray(path, dtype=float)
    along = np.gradient(p, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    out = p * (1, 1, 0) / np.linalg.norm(p[:, :2], axis=1, keepdims=True)
    out = out - along * (out * along).sum(axis=1, keepdims=True)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    side, b = np.cross(out, along), np.arange(sides) * math.tau / sides
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])[:, None]
    lift = relief(b[None], far)
    x, y = (np.asarray(wide)[:, None] + lift) * np.sin(b), (np.asarray(high)[:, None] + lift) * np.cos(b)
    return skin((p[:, None] + x[..., None] * side[:, None] + y[..., None] * out[:, None])[:, ::-1], colour)


@_shown
def poison_chalice() -> Model:
    """Old silver, black in its folds. A snake winds around its foot, a skull looks out of its cup, and it is too full."""
    m, rng = Whole(), np.random.default_rng(66)
    foot = _line([(0, 0.0014), (0.0345, 0.0014), (0.0358, 0.0), (0.0376, 0.0003), (0.0382, 0.0018), (0.0376, 0.0040), (0.0354, 0.0050), (0.0344, 0.0063)], 0.0010, 0.0011)
    outer = finer(smooth([(0.0344, 0.0064), (0.0300, 0.0086), (0.0220, 0.0124), (0.0150, 0.0172), (0.0106, 0.0240), (0.0088, 0.0330), (0.0094, 0.0392), (0.0124, 0.0436), (0.0134, 0.0476), (0.0124, 0.0516), (0.0094, 0.0552), (0.0090, 0.0590), (0.0118, 0.0622), (0.0190, 0.0668), (0.0268, 0.0742), (0.0320, 0.0860), (0.0342, 0.1000), (0.0347, 0.1200), (0.0349, 0.1400), (0.0354, 0.1455), (0.0360, 0.1486), (0.0352, 0.1502)], 7), 0.0011)
    inner = _line([(0.0340, 0.1498), (0.0333, 0.1470), (0.0329, 0.1400), (0.0326, 0.1200), (0.0320, 0.1000), (0.0296, 0.0880), (0.0240, 0.0790), (0.0120, 0.0735), (0, 0.0730)], 0.0010, 0.0020)

    def chased(a, r, z):
        outside = r > np.interp(z, (0.073, 0.079, 0.088, 0.100, 0.150), (0.0, 0.0255, 0.0308, 0.0331, 0.0345))
        lobes = np.abs(np.sin(9 * a)) ** 0.6 - 0.75
        u = 14 * a / math.tau
        band = np.interp(z, (0.1255, 0.1265, 0.1395, 0.1405), (0, 1, 1, 0))
        w = (z - 0.1330) / 0.0062
        plait = np.maximum(np.exp(-(((w - 0.75 * np.sin(math.tau * u)) / 0.20) ** 2)), np.exp(-(((w + 0.75 * np.sin(math.tau * u)) / 0.20) ** 2)))
        rails = np.exp(-(((np.abs(z - 0.1330) - 0.0076) / 0.0006) ** 2))
        return outside * (0.0013 * lobes * (np.interp(z, (0.0640, 0.0680, 0.0860, 0.0960), (0, 1, 1, 0)) + np.interp(z, (0.0072, 0.0090, 0.0150, 0.0190), (0, 1, 1, 0))) + 0.0006 * (plait * band + rails) + 0.0006 * (np.abs(np.sin(6 * a)) - 0.5) * np.interp(z, (0.0425, 0.0445, 0.0505, 0.0525), (0, 1, 1, 0)))

    line = np.vstack([foot, outer, inner])
    cup = spun(line, SILVER[0], 300, chased)
    p = np.asarray(cup.mesh[0])
    r, z, a = np.repeat(line[:, 0], 301), np.repeat(line[:, 1], 301), np.arctan2(p[:, 1], p[:, 0])
    near = lambda low, high, soft: np.clip(np.minimum(z - low, high - z) / soft, 0, 1)  # noqa: E731
    folds_ = near(0.1255, 0.1405, 0.0008) * 0.85 * (r > 0.0343) + near(0.0655, 0.0960, 0.006) * 0.42 + near(0.0068, 0.0200, 0.004) * 0.42 + near(0.0400, 0.0560, 0.004) * 0.3 + near(0.0190, 0.0440, 0.004) * 0.25
    grime = 0.06 + folds_ * (1 - np.clip(chased(a, r, z) / 0.00045, -0.4, 1)) + 0.05 * fine.humps(p, 0.012, 8)
    m += _toned(cup.mesh, np.where(r < np.interp(z, (0.070, 0.090, 0.150), (0.02, 0.0310, 0.0341)), 0.30, grime), SILVER)
    m += [rope(0.0378, 0.0008, 110, SILVER[1], 0.0044)]

    def skull(p):  # it looks along x, and half of it is in the silver
        q = np.abs(p) * np.float32((0, 1, 0)) + p * np.float32((1, 0, 1))
        head = lumps(q, [((33.0, 0, 119.5), (6.6, 9.8, 9.6)), ((35.0, 0, 113.0), (4.8, 7.4, 6.0)), ((35.6, 5.6, 112.4), (3.2, 2.6, 1.8)), ((35.8, 0, 107.0), (4.0, 4.9, 4.4)), ((35.8, 0, 102.6), (3.6, 4.6, 2.4))], [((39.0, 1.0, 118.2), (36.6, 7.4, 118.0), 1.2, 1.1), ((34.0, 7.6, 111.5), (35.4, 4.8, 102.8), 1.3, 1.3)], 0.8)
        holes = [((40.2, 3.7, 115.0), (4.2, 2.7, 2.5)), ((40.6, 0.7, 110.4), (2.6, 0.9, 1.9)), ((41.5, 0, 104.75), (3.2, 4.3, 0.35))]
        teeth = 0.28 * np.exp(-((np.sin(p[:, 1] * 2.1) / 0.35) ** 2)) * np.exp(-(((p[:, 2] - 104.8) / 1.5) ** 2))
        return np.maximum(np.maximum(head + teeth, 0.5 - lumps(q, holes, (), 0.5)), 31.8 - p[:, 0])

    m += aged(cast(skull, (31, -12, 98), (42, 12, 131), 0.42), SILVER, np.linspace(0.01, 0.22, 11))
    # The snake, with its tail on the foot and its head under the cup
    t = np.linspace(0, 1, 420)
    z = np.interp(t, (0, 0.18, 0.80, 0.93, 1), (0.0128, 0.0200, 0.0590, 0.0665, 0.0650))
    stem = np.interp(z, outer[:, 1], outer[:, 0])
    r = np.interp(t, (0, 0.10, 0.22, 0.80, 0.92, 1), (0.0265, 0.0235, 0.0, 0.0, 0.0215, 0.0300))
    r = np.maximum(r, np.maximum(stem + 0.0032, 0.0136) * (t < 0.85))
    k = np.ones(25) / 25
    r = np.convolve(np.pad(r, 12, mode="edge"), k, mode="valid")
    a = 12.6 * t + 0.9
    wide = np.interp(t, (0, 0.05, 0.25, 0.80, 0.915, 0.945, 0.975, 1), (0.0006, 0.0015, 0.0034, 0.0037, 0.0027, 0.0048, 0.0040, 0.0014))
    high = np.interp(t, (0, 0.05, 0.25, 0.80, 0.915, 0.945, 0.975, 1), (0.0006, 0.0014, 0.0032, 0.0034, 0.0025, 0.0032, 0.0025, 0.0010))

    def scales(b, s):
        u, w = 14 * b / math.tau, s / 0.0019
        return 0.00028 * (1 - 2.4 * np.maximum(np.abs((u + w) % 1 - 0.5), np.abs((u - w) % 1 - 0.5))) * np.interp(s, (0.010, 0.030), (0.3, 1)) * (np.cos(b) > -0.55)

    path = polar(r, a, z)
    body = _creature(path, wide, high, scales, OLD_BRASS)
    m += aged(body.mesh, [real("Metal007", "8c7a48", rough=0.34, wide=0.10), real("Metal007", "5d5a34", rough=0.42, wide=0.10), real("painted_concrete", "3d6a55", rough=0.8, wide=0.10), real("painted_concrete", "1f3a30", rough=0.85, wide=0.10)], (0.03, 0.12, 0.24))
    way = path[400] - path[390]
    way /= np.linalg.norm(way)
    out = path[400] * (1, 1, 0) / np.linalg.norm(path[400, :2])
    side = np.cross(way, out)
    m.add(GARNET, *(moved(scaled(fine.globe(5), 0.00085), path[400] + s * 0.0033 * side + 0.0018 * out) for s in (1, -1)))
    m.add(GARNET, *(tube(curve([path[-1], path[-1] + 0.0040 * way, path[-1] + 0.0070 * way + s * 0.0014 * side], 10), np.linspace(0.00042, 0.00016, 10), 6) for s in (1, -1)))
    # Poison: its surface, foam at the edge, and what ran over
    poison = paint("2c4d14", rough=0.06, coat=1.0, glow=0.04)
    m += [spun(np.vstack([finer([(0.0334, 0.1450), (0.0326, 0.1441), (0.0300, 0.1438), (0, 0.1438)], 0.0010)]), poison, 120, lambda a, r, z: 0.00025 * np.sin(3 * a + 300 * r) * np.clip(r / 0.01, 0, 1))]
    b, q = rng.uniform(0, math.tau, 60), 0.0322 - 0.013 * rng.uniform(size=60) ** 2.2
    size = 0.0006 + 0.0030 * rng.uniform(size=60) ** 3
    m.add(paint("b9d98c", rough=0.02, clear=0.90), many(ellipsoid((1.0, 1.0, 0.8), rings=10, sides=18), np.column_stack([(q - 0.5 * size) * np.cos(b), (q - 0.5 * size) * np.sin(b), np.full(60, 0.1441)]), size=size))
    runs = [(1.3, 24), (2.1, 9), (4.0, 31), (4.13, 12), (4.7, 15)]

    def dripping(p):
        rods, balls = [], []
        for a, long in runs:
            c, s = math.cos(a), math.sin(a)
            rods += [((33.6 * c, 33.6 * s, 145.5), (35.4 * c, 35.4 * s, 150.2), 1.2, 0.9), ((35.4 * c, 35.4 * s, 150.0), (35.6 * c, 35.6 * s, 147), 0.9, 0.9), ((35.6 * c, 35.6 * s, 147), (34.6 * c, 34.6 * s, 150 - long), 0.9, 0.7)]
            balls += [((34.7 * c, 34.7 * s, 149.5 - long), (1.25, 1.25, 2.1)), ((33.4 * c, 33.4 * s, 144.6), (2.6, 2.6, 1.6))]
        return lumps(p, balls, rods, 0.6)

    drops = cast(dripping, (-39, -39, 112), (39, 39, 153), 0.60)
    m.add(poison, drops)
    return m


# ---------------------------------------------------------------- what lived once, or still does


BONES = _tones("plastered_wall", "a3946f", "312518", 10, (0.55, 0.75), wide=0.16)
FANGS = _tones("Plastic010", "b8a980", "4c3820", 10, (0.30, 0.55))
FLESH = _tones("Leather037", "84403a", "2b0d10", 24, (0.30, 0.42), wide=0.06, coat=0.5, bump=1.5)
BLACK = paint("0b0705", rough=0.04, coat=1.0)


def _limb(path, across, colour: Paint, up=(0, 0, 1.0), sides=32) -> Part:
    """A body along a line. `across` gets angles from `up`, and how far along each place is, and says how far its surface lies to the side there and how far up."""
    p = np.asarray(path, dtype=float)
    along = np.gradient(p, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.cross(along, up)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    top, b = np.cross(side, along), np.arange(sides) * math.tau / sides
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])[:, None]
    x, y = np.broadcast_arrays(*across(b[None], far))
    return skin(p[:, None] + x[..., None] * side[:, None] + y[..., None] * top[:, None], colour)


def _lengthwise(part: Part) -> Part:
    """With the grain of its photograph along it, not around it."""
    mesh = part.mesh
    return Part(Skin(mesh[0], mesh[1], mesh.uv[:, ::-1], mesh.normals), part.colour)


def _mirrored(model: Model) -> Model:
    return [Part(scaled(p.mesh, (1, -1, 1)), p.colour) for p in model]


def _eye(deep: float, wide: float, pupil, colours, limits, more) -> Model:
    """An eye of glass that looks along x: a slit so wide and high in parts of its radius, then rings of the iris out to each limit, and what is around it."""
    v, f = fine.globe(24)
    n, v = v / (deep, wide, wide), np.where(v[:, :1] < 0, v * (0.2, 1, 1), v)  # flat behind
    mesh = Skin(v * (deep, wide, wide), f, np.zeros((len(v), 2)), n / np.linalg.norm(n, axis=1, keepdims=True))
    dark, rest = parted(mesh, np.where(v[:, 0] > 0, (v[:, 1] / pupil[0]) ** 2 + (v[:, 2] / pupil[1]) ** 2 - 1, 9.0))
    found = laid(dark, BLACK)
    for limit, tone in zip((*limits, None), colours):
        far = np.where(rest[0][:, 0] > 0, np.hypot(rest[0][:, 1], rest[0][:, 2]) / wide, 2.0)
        ring_, rest = parted(rest, far - limit) if limit else (rest, None)
        found += laid(ring_, real("Ice001", tone, rough=0.05, wide=0.03, coat=1.0, **more))
    return found


def _capitals(words: str, x: float, y: float, high: float) -> list[np.ndarray]:
    """Engraved letters, of which there are B G I L N and O, with their middle at x."""
    table = {
        "G": (0.62, [np.vstack([_round(0.34, 0.5, 0.5, 48, 325, 26) * (0.64, 1) + (0.12, 0), [(0.62, 0.30), (0.62, 0.46), (0.40, 0.46)]])]), "O": (0.64, [_round(0.5, 0.5, 0.5) * (0.64, 1)]), "I": (0.0, [[(0, 0), (0, 1)]]),
        "B": (0.55, [[(0, 0), (0, 1), (0.28, 1), (0.44, 0.92), (0.49, 0.76), (0.44, 0.60), (0.28, 0.52), (0, 0.52)], [(0.28, 0.52), (0.48, 0.43), (0.55, 0.26), (0.48, 0.08), (0.30, 0), (0, 0)]]), "L": (0.48, [[(0, 1), (0, 0), (0.48, 0)]]), "N": (0.58, [[(0, 0), (0, 1), (0.58, 0), (0.58, 1)]]),
    }
    x, found = x - high * (sum(table[c][0] for c in words) + 0.26 * (len(words) - 1)) / 2, []
    for c in words:
        found += [np.asarray(line) * high + (x, y) for line in table[c][1]]
        x += (table[c][0] + 0.26) * high
    return found


TWIGS = [paint(c, rough=0.9) for c in ("3a2618", "553a22", "735434", "927147")]


@_shown
def flying_besom() -> Model:
    """A branch that grew crooked, varnished and bound in gold and leather, and birch twigs tied to it with wire."""
    m, rng, z, tail = Whole(), np.random.default_rng(3), 0.062, -0.155
    path = finer(curve([(-0.19, 0, z), (-0.05, 0, z + 0.001), (0.08, 0, z + 0.001), (0.22, 0, z - 0.005), (0.34, 0, z + 0.002), (0.44, 0, z + 0.022)], 120), 0.0016)
    knots = [(0.190, 1.1, 0.0012), (0.232, 4.4, 0.0009), (0.392, 2.7, 0.0014), (0.425, 5.6, 0.0009), (0.452, 0.4, 0.0012), (0.520, 3.6, 0.0014), (0.570, 1.5, 0.0009)]

    def grown(b, s):
        r = np.interp(s, (0, 0.062, 0.066, 0.146, 0.150, 0.28, 0.41, 0.53, 0.64), (0.0120, 0.0122, 0.0106, 0.0106, 0.0122, 0.0120, 0.0117, 0.0112, 0.0102))
        r = r + 0.00030 * np.sin(3 * b + 14 * s) + 0.00022 * np.sin(5 * b - 21 * s + 1) + 0.00010 * np.sin(17 * b + 9 * s) + 0.00025 * np.sin(55 * s + b)
        for at, a, size in knots:
            d = np.hypot((s - at) / 0.0085, ((b - a + math.pi) % math.tau - math.pi) / 0.62)
            r = r + size * (np.exp(-(d**2)) - 0.9 * np.exp(-((d / 0.38) ** 2)) + 0.18 * np.exp(-(((d - 1.15) / 0.16) ** 2)))
        return r * np.sin(b), r * np.cos(b)

    m += [_lengthwise(_limb(path, grown, real("dark_wood", "6b452a", rough=0.30, wide=0.12, coat=0.5), sides=56))]

    def wrapped(b, s):  # a strip of leather that goes around it, each turn over the edge of the last one
        t = (s / 0.0125 - b / math.tau) % 1
        r = 0.0117 + 0.0010 * (1 - t) ** 0.7 * np.clip(t / 0.05, 0, 1) + 0.00012 * np.sin(9 * b + 300 * s) * np.sin(5 * b - 170 * s)
        return r * np.sin(b), r * np.cos(b)

    m += [_limb(finer(path[(path[:, 0] > -0.127) & (path[:, 0] < -0.043)], 0.0006), wrapped, real("Leather026", "3c2417", rough=0.55, wide=0.07), sides=72)]
    on = lambda x: np.array([x, 0, np.interp(x, path[:, 0], path[:, 2])])  # noqa: E731
    lying = lambda part, at, lean=ACROSS: Part(moved(part.mesh, at, 0, lean), part.colour)  # noqa: E731
    collar = _line([(0.0110, -0.0030), (0.0128, -0.0030), (0.0134, -0.0022), (0.0126, -0.0012), (0.0126, 0.0012), (0.0134, 0.0022), (0.0128, 0.0030), (0.0110, 0.0030)], 0.0003, 0.0006)
    m += [lying(spun(collar, JEWEL, 80), on(x)) for x in (-0.1275, -0.0425)]
    hoop = _line([(0.0112, -0.0015), (0.0126, -0.0013), (0.0130, 0), (0.0126, 0.0013), (0.0112, 0.0015)], 0.0003, 0.0005)
    m += [lying(spun(hoop, JEWEL, 80), on(x)) for x in (0.100, 0.115, 0.130, 0.180, 0.195)]
    # Signs cut into it, with a little light in them
    around = lambda lift, turn: (lambda u, v: (u, (0.0123 + lift) * np.sin(v / 0.0123 + turn), np.interp(u, path[:, 0], path[:, 2]) + (0.0123 + lift) * np.cos(v / 0.0123 + turn)))  # noqa: E731
    for turn in np.arange(3) * math.tau / 3:
        signs = [line for k, x in enumerate((0.1415, 0.1550, 0.1685)) for line in _sign(3 * k + round(turn) + 6, x, 0, 0.0040)]
        m.add(paint("140c06", rough=0.8), _traced(signs, around(0.00030, turn), 0.0011))
        m.add(paint("58d8d0", rough=0.3, glow=0.45), _traced(signs, around(0.00036, turn), 0.00042))
    end = [(0.0100, -0.0215), (0.0126, -0.0210), (0.0136, -0.0192), (0.0126, -0.0176), (0.0106, -0.0168), (0.0098, -0.0150)]
    end = np.vstack([_line(end, 0.0005, 0.0006), [(0.0163 * math.cos(b), 0.0163 * math.sin(b)) for b in np.linspace(-0.93, 1.36, 60)], _line([(0.0030, 0.0166), (0.0036, 0.0176), (0.0028, 0.0188), (0, 0.0192)], 0.0004, 0.0004)])
    m += [lying(spun(end, JEWEL, 144, lambda a, r, h: 0.0009 * (np.abs(np.sin(6 * a + 90 * h)) ** 0.7 - 1) * np.clip((0.0135 - np.abs(h)) / 0.004, 0, 1) * (r > 0.0090)), (0.4515, 0, z + 0.0245), ACROSS - 0.2)]
    # The tail: how far out its twigs are, so far behind the first binding
    ways, wide = (0, 0.003, 0.017, 0.032, 0.060, 0.100, 0.150, 0.210, 0.280, 0.330), (0.0165, 0.0170, 0.0240, 0.0310, 0.0440, 0.0530, 0.0570, 0.0555, 0.0480, 0.0400)
    count, t = 520, np.linspace(0, 1, 17)
    share, turn = np.sqrt(rng.uniform(0.10, 1.0, count))[:, None], 2.399963 * np.arange(count)[:, None] + rng.normal(0, 0.1, (count, 1))
    s = t * rng.uniform(0.215, 0.322, (count, 1))
    a, b, c = rng.uniform(0, math.tau, (3, count, 1))
    r = np.interp(s, ways, wide) * share + 0.0016 * np.clip(s / 0.06, 0, 1) * (np.sin(70 * s + a) + 0.5 * np.sin(160 * s + b)) + rng.normal(0, 0.0045, (count, 1)) * t**2
    turn = turn + 0.05 * np.clip(s / 0.05, 0, 1) * np.sin(45 * s + c) + rng.normal(0, 0.10, (count, 1)) * t**2
    twigs = np.dstack([tail - s, np.minimum(r, 0.0580) * np.cos(turn), z + np.minimum(r, 0.0580) * np.sin(turn)])
    thick = rng.uniform(0.0011, 0.0019, (count, 1)) * (1 - 0.68 * t)
    m += [Part(strands(twigs[k::4], thick[k::4], sides=6), colour) for k, colour in enumerate(TWIGS)]
    count, u = 1500, np.linspace(0, 1, 6)[:, None]  # and what branches off from them
    which, first = rng.integers(len(twigs), size=count), rng.integers(4, 15, count)
    at, way = twigs[which, first], twigs[which, first + 1] - twigs[which, first]
    way = way / np.linalg.norm(way, axis=1, keepdims=True) + rng.normal(0, 0.24, (count, 3))
    fine_ = at[:, None] + way[:, None] * u * rng.uniform(0.020, 0.055, (count, 1, 1)) + rng.normal(0, 0.0035, (count, 1, 3)) * u**2
    far = np.hypot(fine_[..., 1], fine_[..., 2] - z)
    k = np.minimum(1, 0.0590 / np.maximum(far, 1e-6))[..., None]
    fine_ = np.concatenate([np.where(fine_[..., :1] < -0.478, -0.478 + 0.25 * (fine_[..., :1] + 0.478), fine_[..., :1]), fine_[..., 1:2] * k, z + (fine_[..., 2:] - z) * k], axis=2)
    m += [Part(strands(fine_[k::4], 0.00055 * (1 - 0.75 * u[:, 0]), sides=4), colour) for k, colour in enumerate(TWIGS)]
    core = np.array([(0, -0.001), *((0.80 * np.interp(x, ways, wide), x) for x in np.linspace(0, 0.20, 20)), (0.018, 0.235), (0, 0.245)])
    m += [Part(moved(fine.lathe(core, 40), (tail, 0, z), 0, -ACROSS), paint("1d130b", rough=1.0))]
    for at, r in ((0.003, 0.0174), (0.017, 0.0246), (0.032, 0.0318)):
        m += [lying(_wound([(r - 0.0012, at - 0.0042), (r + 0.0012, at + 0.0042)], 0.0011, 5, OLD_BRASS, round(9000 * r)), (tail, 0, z), -ACROSS)]
    # A stone on the binding, in a setting that is tied down with it
    at = np.array([-0.1720, 0, z + 0.0272])
    m += [Part(moved(part.mesh, at, 0, -0.42), part.colour) for part in (Part(fine.lathe(_line([(0, -0.0020), (0.0126, -0.0020), (0.0134, -0.0008), (0.0128, 0.0006), (0.0100, 0.0010), (0, 0.0010)], 0.0004, 0.0008), 64), JEWEL), Part(moved(_bezel(0.0102, 30), (0, 0, 0.0022)), JEWEL), Part(moved(cabochon(0.0103, 0.0080, 16), (0, 0, 0.0026)), real("Metal049B", "158a84", rough=0.06, coat=1.0, glow=0.10)))]
    return m


HIDE = _tones("Leather037", "301a29", "74533f", 18, (0.50, 0.75), wide=0.11, bump=1.6)  # and where it is worn through
GAPE = (-0.074, 0.024)  # where the covers turn


def _fang(root, tip, bow, radius: float) -> Model:
    path = curve([root, (np.asarray(root) + tip) / 2 + bow, tip], 30)
    t = np.linspace(0, 1, 30)
    r = radius * np.sqrt(np.clip(1 - t**1.7, 0.0004, 1))[:, None] * (1 - 0.25 * t[:, None])
    part = _limb(path, lambda b, s: (r * np.sin(b), 0.80 * r * np.cos(b)), FANGS[0], (0.1, 0.99, 0), 32)
    return _toned(part.mesh, np.repeat(0.85 - 1.15 * t, 33) + 0.16 * fine.humps(part.mesh[0] * (0.4, 1, 1), 0.004, round(1e6 * radius)), FANGS)


@cache
def _cover(s: int) -> Model:
    """A cover of the biting book while it is shut, at +y for 1: wrinkled hide with brass and gilding, an eye under its lids, and teeth in their gums."""
    m, y0, (x0, x1), (z0, z1), eye = Whole(), 0.0262, (-0.075, 0.076), (0.0065, 0.2075), (0.040, 0.140)

    def edge(x, z):
        return np.minimum(np.minimum(x - x0, x1 - x), np.minimum(z - z0, z1 - z))

    def high(x, z):
        p = np.dstack(np.broadcast_arrays(x, z, 0.3 * s)).reshape(-1, 3)
        shape = np.broadcast(x, z).shape
        crease, soft = fine.folds(p * (1.0, 0.7, 1.0), 0.013, 5 + s, 0.16).reshape(shape), fine.humps(p, 0.030, 9 + s).reshape(shape)
        d, far = edge(x, z), np.hypot(x - eye[0], z - eye[1])
        turn = np.arctan2(z - eye[1], x - eye[0])
        t = np.clip(((x - 0.018) * 0.048 + (z - 0.170) * -0.012) / (0.048**2 + 0.012**2), 0, 1)
        brow = np.hypot(x - 0.018 - 0.048 * t, z - 0.170 + 0.012 * t)
        calm = np.clip((np.hypot(x + 0.012, z - 0.166) - 0.010) / 0.012, 0.25, 1)  # where a hand is
        up = 0.0030 - 0.0030 * (1 - np.sqrt(1 - np.clip(1 - d / 0.0030, 0, 1) ** 2))
        up = up + calm * np.clip(d / 0.004, 0, 1) * (0.0004 * soft - 0.0004 * crease)
        up = up + 0.0040 * np.exp(-(((far - 0.0198) / 0.0042) ** 2)) + 0.0006 * np.cos(17 * turn + 2 * np.sin(3 * turn)) * np.exp(-(((far - 0.0275) / 0.0050) ** 2))
        return up + 0.0045 * np.exp(-((brow / 0.0050) ** 2)) * np.clip(d / 0.006, 0, 1)

    near = np.array([0, 0.0003, 0.0009, 0.0018, 0.0030])
    x, z = (np.unique(np.concatenate([a + near, np.linspace(a + 0.0045, b - 0.0045, n), b - near])) for a, b, n in ((x0, x1, 96), (z0, z1, 124)))
    x, z = np.meshgrid(x[::-1], z)
    part = skin(np.dstack([x, y0 + high(x, z), z]), HIDE[0], False)
    worn = 0.80 * np.exp(-edge(x, z) / 0.0040) + 0.11 * fine.humps(np.dstack([x, z, 0 * x]).reshape(-1, 3), 0.022, 21 + s, 5).reshape(x.shape) + 0.12 + 28 * np.maximum(high(x, z) - 0.0040, 0)
    m += _toned(part.mesh, worn, HIDE)
    x = x[:, ::-1]
    d, p = edge(x, z), np.dstack([x, z, 0 * x + s]).reshape(-1, 3)
    fold = fine.folds(p, 0.013, 31 + s, 0.20).reshape(x.shape)
    inner = y0 - 0.0030 * np.sqrt(1 - np.clip(1 - d / 0.0030, 0, 1) ** 2) + np.clip(d / 0.004, 0, 1) * (0.0016 * fold - 0.0005 * fine.humps(p, 0.007, 33 + s).reshape(x.shape))
    m += _toned(skin(np.dstack([x, inner, z]), FLESH[0], False).mesh, 0.28 + 0.55 * fold + 0.18 * fine.humps(p, 0.016, 35 + s).reshape(x.shape), FLESH)
    # Gilding: a frame of two lines with a curl in every corner
    lift = lambda u, v: (-u, y0 + high(-np.asarray(u), np.asarray(v)) + 0.00012, v)  # noqa: E731
    frame = lambda i: np.array([(-x0 - i, z0 + i), (-x0 - i, z1 - i), (-x1 + i, z1 - i), (-x1 + i, z0 + i), (-x0 - i, z0 + i)])  # noqa: E731
    m.add(JEWEL, _traced([frame(0.0068)], lift, 0.0009, 0.0010), _traced([frame(0.0086)], lift, 0.0004, 0.0010))
    # The eye, and lids that cover what they can of it
    m += [Part(p.mesh, p.colour) for p in placed(_eye(0.0088, 0.0160, (0.17, 0.66), ("d8ab45", "c08226", "8f5316", "5b2d0c", "1c0f08", "a48d5c"), (0.34, 0.50, 0.62, 0.71, 0.80), {"glow": 0.07}), (eye[0], y0 + 0.0024, eye[1]), ACROSS)]
    v, f = fine.globe(24)
    n, v = v / (0.0176, 0.0106, 0.0176), np.where(v[:, 1:2] < 0, v * (1, 0.2, 1), v)
    ball_ = Skin(v * (0.0176, 0.0106, 0.0176), f, np.zeros((len(v), 2)), n / np.linalg.norm(n, axis=1, keepdims=True))
    for way, line in ((1, lambda u: 0.0082 - 0.30 * u - 9 * u * u), (-1, lambda u: -0.0108 + 0.08 * u + 12 * u * u)):
        lid = parted(ball_, way * (ball_[0][:, 2] - line(ball_[0][:, 0])))[1]
        m += [Part(moved(p.mesh, (eye[0], y0 + 0.0024, eye[1])), p.colour) for p in laid(lid, HIDE[2])]
        u = np.linspace(-0.0150, 0.0150, 40)
        w = np.sqrt(np.maximum(1 - (u / 0.0176) ** 2 - (line(u) / 0.0176) ** 2, 0.02))
        m.add(FLESH[6], tube(np.column_stack([eye[0] + u, y0 + 0.0024 + 0.0106 * w, eye[1] + line(u)]), 0.0009 * np.interp(np.abs(u), (0, 0.010, 0.0150), (1, 0.9, 0.4)), 10))
    # Brass on its corners in front, straps of the hinges behind, all of it nailed on
    q, t = np.linspace(0, 1, 30)[:, None], np.linspace(0, 1, 26)[None]
    top = 0.0050 + 0.0215 * q**1.7 + 0.0014 * np.sin(math.pi * q) * np.cos(11 * q)
    d = np.minimum(np.minimum(0.0268 * q, 0.0268 * (1 - q)), np.minimum(t, 1 - t) * top)
    plate = sheet(np.dstack(np.broadcast_arrays(0.0500 + 0.0268 * q, 0.0008 * (1 - np.exp(-d / 0.0008)) - 0.0005 * np.exp(-(((d - 0.0026) / 0.0006) ** 2)), 0.0060 + top * t))[:, ::-1], 0.0010)
    s_ = np.linspace(-1, 1, 15)[None]
    x_ = -0.0755 + 0.0395 * q
    half = np.where(x_ < -0.0480, 0.0056 - 0.0010 * np.sin(math.pi * np.clip((x_ + 0.0755) / 0.0275, 0, 1)), 0.0066 * np.sqrt(np.clip(1 - ((x_ + 0.0425) / 0.0067) ** 2, 0.003, 1)))
    hinge = sheet(np.dstack(np.broadcast_arrays(x_, 0.0010 * (1 - np.abs(s_) ** 6) * np.clip(q * 30, 0, 1), half * s_))[:, ::-1], 0.0010)
    nails = []
    for up, at in ((1, 0), (-1, 0.2140)):
        turn = lambda mesh, up=up, at=at: moved(scaled(mesh, (1, 1, up)), (0, y0 + 0.0024, at))  # noqa: E731
        m.add(OLD_BRASS, turn(plate), moved(rounded_block((0.0006, 0.0036, 0.0130), 0.0004), (0.0767, y0, at + up * 0.0190)), moved(rounded_block((0.0132, 0.0036, 0.0006), 0.0004), (0.0636, y0, at + up * 0.0063)), turn(moved(hinge, (0, 0, 0.0200))))
        nails += [(px, y0 + 0.0038, at + up * pz) for px, pz in ((0.0730, 0.0255), (0.0722, 0.0105), (0.0555, 0.0105), (-0.0425, 0.0200), (-0.0560, 0.0200), (-0.0690, 0.0200))]
    m.add(OLD_BRASS, many(cabochon(0.0014, 0.0011, 7), nails, np.tile((0, 1.0, 0), (len(nails), 1))))
    # A medal with a sign
    disc = fine.lathe(_line([(0, 0.0012), (0.0088, 0.0012), (0.0094, 0.0018), (0.0100, 0.0030), (0.0112, 0.0034), (0.0124, 0.0028), (0.0130, 0.0012), (0.0130, -0.0010), (0, -0.0010)][::-1], 0.0004, 0.0008), 72)
    m.add(OLD_BRASS, many(disc, [(-0.012, y0 + 0.0026, 0.070)], [(0, 1.0, 0)]))
    m.add(INK, _traced([*(line * (-1, 1) for line in _sign(8, -0.012, 0.070, 0.0062)), *(np.array([(0.012 + 0.0066 * math.cos(b), 0.070 + 0.0066 * math.sin(b)), (0.012 + 0.0084 * math.cos(b), 0.070 + 0.0084 * math.sin(b))]) for b in np.arange(16) * math.tau / 16)], lambda u, v: (-u, np.full(np.shape(u), y0 + 0.0040), v), 0.0007))
    # Gums, and teeth that nobody ever straightened
    rng, at = np.random.default_rng(40 + s), 0.022 + 0.0225 * np.arange(8) + (0.0112 if s < 0 else 0.0)
    line = np.linspace(0.0115, 0.2030, 150)
    swell = np.exp(-(((line[:, None] - at) / 0.0058) ** 2)).sum(axis=1)[:, None] * np.clip(np.minimum(line - 0.010, 0.2045 - line) / 0.004, 0, 1)[:, None]
    m += [_limb(np.column_stack([0.0705 + 0 * line, 0.0238 + 0 * line, line]), lambda b, far: ((0.0020 + 0.0024 * swell) * np.sin(b), (0.0026 + 0.0030 * swell) * np.cos(b)), FLESH[6], (1.0, -0.4, 0), 24)]
    for h in at:
        long = rng.uniform(0.80, 1.08)
        m += _fang((0.0712, 0.0236, h), (0.0745 + 0.0179 * long, 0.0236 - 0.0110 * long, h + rng.normal(0, 0.0014)), (0.0012, 0.0016, rng.normal(0, 0.0006)), 0.0054 * rng.uniform(0.86, 1.08))
    return list(m) if s > 0 else _mirrored(m)


@_shown
def jaws(angle: float) -> Model:
    """Both covers, each turned about its hinge."""
    x, y = GAPE
    return [part for s in (1, -1) for part in placed(placed(_cover(s), (-x, -s * y, 0)), (x, s * y, 0), s * angle)]


@_shown
def biting_book() -> Model:
    """What is between the covers: leaves that have seen much, flesh behind them, a tongue, and a spine with raised bands."""
    m, rng = Whole(), np.random.default_rng(12)
    papers = [real("Paper001", c, rough=0.9, wide=0.12) for c in ("9c8559", "8a7248", "ab966b", "6f5834")]
    x, z = np.array([-0.062, 0.020, 0.050, 0.0645]), np.linspace(0.0180, 0.1960, 26)
    for k, y in enumerate(np.linspace(-0.0162, 0.0162, 112)):
        torn = np.where(rng.uniform() < 0.3, 0.0016 * np.clip(fine.humps(np.column_stack([z, 0 * z + k, 0 * z]), 0.02, k) - 0.35, 0, 1) * 3, 0) + rng.uniform(-0.0003, 0.0007)
        wave = 0.0005 * np.sin(38 * z + 0.05 * k + 1) + 0.00016 * np.sin(z * rng.uniform(70, 130) + rng.uniform(0, 6))
        rows = np.stack([np.column_stack([x * (1 - np.clip(torn[i], 0, 0.004) / 0.0645 * (x > 0)), y + wave[i] * np.clip(x / 0.06, 0, 1) ** 2, np.full(4, h + (rng.normal(0, 0.0004) if i in (0, 25) else 0))]) for i, h in enumerate(z)])
        m.add(papers[rng.choice(4, p=(0.45, 0.25, 0.22, 0.08))], sheet(rows, 0.00023))
    m.add(papers[1], block((0.0625, 0.0150, 0.0880), (-0.001, 0, 0.107)))
    # The flesh that covers its boards
    x, z = np.meshgrid(np.linspace(0.0700, -0.0680, 60), np.linspace(0.0120, 0.2020, 80))
    d = np.minimum(np.minimum(x + 0.0680, 0.0700 - x), np.minimum(z - 0.0120, 0.2020 - z))
    for s in (1, -1):
        p = np.dstack([x, z, 0 * x + 3 * s]).reshape(-1, 3)
        fold = fine.folds(p, 0.013, 41 + s, 0.20).reshape(x.shape)
        value = 0.28 + 0.55 * fold + 0.18 * fine.humps(p, 0.016, 45 + s).reshape(x.shape)
        for y, way in ((0.0195 + 0.0024 * np.sqrt(np.clip(d / 0.003, 0, 1)) - np.clip(d / 0.004, 0, 1) * 0.0014 * fold, 1), (0.0195 - 0.0022 * np.sqrt(np.clip(d / 0.003, 0, 1)), -1)):
            found = _toned(skin(np.dstack([x, y, z])[:, ::way], FLESH[0], False).mesh, value[:, ::way], FLESH)
            m += found if s > 0 else _mirrored(found)
    # The spine
    a, z = np.linspace(1.62, -1.62, 60), np.unique(np.concatenate([np.linspace(0.0080, 0.2060, 110), *(np.linspace(h - 0.006, h + 0.006, 13) for h in (0.030, 0.075, 0.139, 0.184))]))[:, None]
    lift = sum(0.0032 * np.exp(-((np.abs(z - h) / 0.0031) ** 4)) for h in (0.030, 0.075, 0.139, 0.184)) - 0.0020 * (1 - np.sqrt(np.clip(np.minimum(z - 0.0080, 0.2060 - z) / 0.003, 0, 1)))
    place = np.dstack(np.broadcast_arrays(-0.074 - (0.0132 + lift) * np.cos(a), (0.0258 + lift) * np.sin(a), z))
    creased = 0.0005 * fine.folds(place.reshape(-1, 3) * (1, 1, 0.6), 0.012, 60, 0.16).reshape(len(z), 60) + 0.0003 * fine.humps(place.reshape(-1, 3), 0.02, 61).reshape(len(z), 60)
    place = place - creased[..., None] * np.dstack(np.broadcast_arrays(-np.cos(a), np.sin(a), 0 * z))
    back = skin(place, HIDE[0], False)
    m += _toned(back.mesh, 200 * np.maximum(lift, 0) * np.abs(np.cos(a)) ** 0.5 * 0.9 + 0.12 + 0.11 * fine.humps(place.reshape(-1, 3), 0.02, 62, 5).reshape(len(z), 60), HIDE)
    m.add(HIDE[0], moved(scaled(cylinder(0.0255, 0.0982, sides=40), (0.50, 1, 1)), (-0.074, 0, 0.107)))
    b = np.linspace(-1.5, 1.5, 40)
    m.add(JEWEL, strands([np.column_stack([-0.074 - 0.0133 * np.cos(b), 0.0259 * np.sin(b), np.full(40, h + off)]) for h in (0.030, 0.075, 0.139, 0.184) for off in (-0.0062, 0.0062)], 0.00045, sides=6))
    m.add(JEWEL, *(_traced(_sign(k, 0, h, 0.0066), lambda u, v: (-0.0742 - 0.0133 * np.cos(-np.asarray(u) / 0.0262), 0.0262 * np.sin(-np.asarray(u) / 0.0262), v), 0.0009) for k, h in ((0, 0.107), (1, 0.162), (6, 0.0525))))
    # Its tongue, wet, with a furrow, and four paws of brass
    path = curve([(0.046, 0, 0.098), (0.064, 0.0005, 0.0985), (0.082, 0.0010, 0.0950), (0.098, 0.0014, 0.0855), (0.107, 0.0022, 0.0730), (0.1105, 0.0032, 0.0620)], 60)
    t = np.linspace(0, 1, 60)[:, None]
    w, h = 0.0098 * np.interp(t, (0, 0.5, 0.80, 0.93, 0.985, 1), (1, 1, 0.86, 0.60, 0.28, 0.03)), 0.0050 * np.interp(t, (0, 0.5, 0.85, 0.97, 1), (1, 0.92, 0.70, 0.40, 0.05))

    def licked(b, s):
        furrow = 1 - 0.42 * np.exp(-((np.sin(b) / 0.22) ** 2)) * np.interp(t, (0, 0.8, 0.95), (1, 1, 0.2))
        return w * np.sin(b), h * np.sign(np.cos(b)) * np.abs(np.cos(b)) ** 0.75 * furrow + 0.0007 * np.sin(150 * s) * np.sin(b) ** 2

    wet = _limb(path, licked, FLESH[0], (0, 1.0, 0), 64)
    m += _toned(wet.mesh, np.repeat(0.65 - 0.40 * t[:, 0], 65) + 0.12 * fine.humps(wet.mesh[0], 0.006, 71), _tones("Leather037", "a5605a", "5a1f26", 8, (0.24, 0.34), wide=0.04, coat=0.7, bump=2.0))
    paw = cast(lambda p: np.maximum(lumps(p, [((-2, 0, 4.2), (9, 6.2, 5.2)), *(((x, y, 2.6), (4.2, 2.0, 2.9)) for x, y in ((7.0, -4.2), (8.6, 0.0), (7.0, 4.2)))], (), 0.45), 0.02 - p[:, 2]), (-12, -8, 0), (14, 8, 10), 0.55)
    m += [part for x, yaw in ((-0.056, math.pi), (0.056, 0.0)) for s in (1, -1) for part in placed(aged(paw, [OLD_BRASS, DARK_BRASS], (0.09,)), (x, s * 0.0195, 0), yaw)]
    return m


@_shown
def goblin_head() -> Model:
    """Stuffed long ago: skin like old leather, eyes of glass, tusks, and red hair in a ring, on a round of wood with a plate."""
    m, rng = Whole(), np.random.default_rng(13)
    root, tip = np.array([-4.0, 27.0, 73.0]), np.array([-9.0, 97.0, 96.5])
    long = float(np.linalg.norm(tip - root))
    way = (tip - root) / long
    front = np.array([1.0, 0, 0]) - way * way[0]
    front /= np.linalg.norm(front)
    up = np.cross(front, way)
    eye_at, ahead = np.array([30.2, 15.3, 76.5]), np.array([0.92, 0.35, -0.12])
    ahead = ahead / np.linalg.norm(ahead)
    warts = np.vstack([[(36, 20, 56, 2.6), (30, -27, 66, 3.0), (60, 7.5, 70, 2.4), (28, 12, 101, 1.8)], np.column_stack([rng.uniform(5, 40, 26), rng.uniform(-34, 34, 26), rng.uniform(40, 108, 26), rng.uniform(0.7, 1.6, 26)])])

    def ear(q, ahead, wide, thick, start, stop):
        d = q - np.float32(root)
        t = (d @ np.float32(way)) / long
        k = np.clip(t, 0, 1)
        w = wide * (1 - k) ** 0.72 * (1 + 0.35 * np.sin(math.pi * k)) + 0.6
        x, y = (d @ np.float32(front) - ahead - 5 * np.sin(math.pi * k)) / (thick * (1 - 0.7 * k)), (d @ np.float32(up) + 3.5 * np.sin(math.pi * k)) / w
        r = np.sqrt(x * x + y * y + 1e-6)
        far = r * (r - 1) / np.sqrt((x / (thick * (1 - 0.7 * k))) ** 2 + (y / w) ** 2 + 1e-9)
        return np.maximum(np.maximum(far, (start - t) * long), (t - stop) * long)

    def far(p):
        q = p.copy()
        q[:, 1] = np.abs(p[:, 1] + 0.9 * np.sin(p[:, 2] / 15) - 0.5)
        head = lumps(q, [((-3, 0, 74), (35, 33, 39)), ((9, 0, 60), (27, 29.5, 25)), ((24, 20.5, 62.5), (11, 9.5, 8.0)), ((19, 0, 45), (20, 24, 13.5)), ((31, 0, 37.5), (9, 10.5, 7.5))],
                     [((20, 27, 86), (37, 5.5, 84), 5.2, 5.8), ((30, 0, 80), (52, 0, 71), 7.0, 6.6), ((52, 0, 71), (63.5, 0, 58.5), 6.6, 5.4), ((63.5, 0, 58.5), (62, 0, 48.5), 5.0, 2.2), ((44, 5, 63), (52, 7.0, 58.0), 3.6, 4.0)], 2.0)
        neck = lumps(q, (), [((-2, 0, 10), (-2, 0, 54), 25.5, 21)], 1.0)
        shell = -blended([-ear(q, 0.0, 15.5, 5.2, -0.05, 1.0), ear(q, 4.6, 11.5, 4.6, 0.10, 0.93)], 0.9)
        found = blended([head, neck, shell], 1.7)
        x, y, z = p[:, 0], q[:, 1], p[:, 2]
        lift = 0.35 * fine.humps(p, 13.0, 4, 2).astype(np.float32) + 0.16 * fine.humps(p, 3.6, 7, 2).astype(np.float32)
        for k, h in enumerate((93.5, 98.5, 103.5)):  # it frowned a lot
            lift -= 1.3 * np.exp(-(((z - h - 1.5 * np.sin(y / 7 + k) - 0.05 * y) / 0.95) ** 2)) * np.clip((x - 6) / 8, 0, 1) * np.clip((27 - y) / 6, 0, 1)
        lift -= 1.6 * np.exp(-(((y - 3.4 - 0.12 * (z - 84)) / 1.0) ** 2)) * np.exp(-(((z - 88) / 4.5) ** 2)) * (x > 28)
        for a, b, deep, wide in (((47, 9.5, 61), (31, 20, 41), 1.9, 1.3), ((40, 10, 66), (24, 25, 67), 1.2, 1.0), ((36, 13, 62), (20, 28, 60), 0.9, 1.0), ((27, 27, 80), (12, 33, 86), 1.0, 0.9), ((27, 27.5, 76), (11, 34, 75), 1.0, 0.9), ((26, 27, 72), (12, 33.5, 66), 0.9, 0.9)):
            lift -= deep * np.exp(-((np.maximum(lumps(q, (), [(a, b, 0.01, 0.01)], 0.5), 0) / wide) ** 2))
        for *at, r in warts:
            lift += 0.75 * r * np.exp(-((((p - np.float32(at)) ** 2).sum(axis=1) / (r * r)) ** 1.0))
        for k in range(5):  # creases around the neck
            lift -= 0.8 * np.exp(-(((z - 23 - 4.2 * k - 1.2 * np.sin(np.arctan2(p[:, 1], x) * 3 + 2 * k)) / 0.8) ** 2)) * (z < 44) * (x < 14)
        mouth = z - (42.6 + 0.0150 * y * y - 0.0004 * y**3)
        there = np.clip((x - 9) / 6, 0, 1) * np.clip((27 - y) / 4, 0, 1)
        lift += there * (1.5 * np.exp(-(((np.abs(mouth) - 3.4) / 1.7) ** 2)) - 5.0 * np.exp(-((mouth / 1.5) ** 2)))
        found = found - lift
        e = q - np.float32(eye_at)
        depth = e @ np.float32(ahead)
        off = np.sqrt(np.maximum((e * e).sum(axis=1) - depth**2, 0))
        socket = np.maximum(off - 8.3, 0.1 - depth)
        found = -blended([-found, socket], 0.6)
        for r, d, thick in ((8.6, 2.2, 2.4), (11.6, 0.6, 1.5)):  # a rim around it, and a bag under that
            found = blended([found, np.sqrt((off - r) ** 2 + (depth - d) ** 2) - thick - (0.5 if r > 9 else 0) * np.clip(-e[:, 2] / 6, -2, 1)], 0.8)
        return np.maximum(found, 19.4 - z)

    skin_ = refined(cast(far, (-42, -100, 17), (72, 100, 116), 1.15), far, 24)
    p, hollow = skin_[0] * 1000, hollows(skin_, 14)
    value = 0.34 + 5.5 * hollow + 0.16 * fine.humps(skin_[0], 0.011, 3) + 0.07 * fine.humps(skin_[0], 0.003, 5) + 0.30 * np.clip(fine.humps(skin_[0], 0.0045, 11) - 0.62, 0, 1)
    y = np.abs(p[:, 1])
    ruddy = 0.95 * np.exp(-((p - (62, 0, 58)) ** 2).sum(axis=1) / 11**2) + 0.55 * np.exp(-((np.column_stack([p[:, 0], y, p[:, 2]]) - (27, 23, 60)) ** 2).sum(axis=1) / 9**2) + 0.75 * np.clip((y - 40) / 45, 0, 1) + 0.45 * np.exp(-(((p[:, 2] - 43) / 5) ** 2)) * (p[:, 0] > 14) + 0.22 * fine.humps(skin_[0], 0.017, 9)
    level = np.clip(ruddy[skin_[1]].mean(axis=1) * 5, 0, 4).astype(int)
    for k, (bright, dark) in enumerate((("494c2e", "14160c"), ("504a31", "19170e"), ("574733", "1e160f"), ("5f4236", "22140f"), ("633c36", "25110f"))):
        m += _toned(Skin(skin_[0], skin_[1][level == k], skin_.uv, skin_.normals), value, _tones("Leather037", bright, dark, 12, (0.55, 0.85), wide=0.09, bump=2.6))
    eye = _eye(0.0080, 0.0081, (0.13, 0.60), ("d9a93a", "bd7a20", "8c4a12", "431d08", "a8946a"), (0.36, 0.52, 0.64, 0.74), {"glow": 0.04})
    v, f = fine.globe(20)
    ball_ = Skin(np.where(v[:, :1] < 0, v * (0.2, 1, 1), v) * 0.0088, f, np.zeros((len(v), 2)), v)
    for s in (1, -1):
        here = lambda model, s=s: placed(model, (eye_at[0] / 1000, s * eye_at[1] / 1000 + 0.0004, eye_at[2] / 1000), s * 0.36, 0.12)  # noqa: E731
        m += here(eye)
        for lid in (parted(ball_, v[:, 2] - 0.30 - s * 0.32 * v[:, 1])[1], parted(ball_, -v[:, 2] - 0.62)[1]):
            m += here(laid(lid, real("Leather037", "3c3c25", rough=0.6, wide=0.09, bump=2.6)))
        path = curve([(0.0335, s * 0.0130, 0.0400), (0.0385, s * 0.0138, 0.0450), (0.0392, s * 0.0134, 0.0510), (0.0372, s * 0.0124, 0.0565 + 0.001 * s)], 18)
        t = np.linspace(0, 1, 18)
        tusk = _limb(path, lambda b, far, t=t[:, None]: (0.0031 * np.interp(t, (0, 0.3, 0.7, 1), (1, 0.95, 0.6, 0.05)) * np.sin(b), 0.0031 * np.interp(t, (0, 0.3, 0.7, 1), (1, 0.95, 0.6, 0.05)) * np.cos(b)), FANGS[0], (0, 1.0, 0.1), 18)
        m += _toned(tusk.mesh, np.repeat(0.95 - 1.2 * t, 19), FANGS)
        for y, h in ((0.0045, 0.0050), (0.0088, 0.0038), (0.0188, 0.0042)):
            x = 0.0365 - 7 * y * y - 0.0010
            m.add(FANGS[1], tube([(x, s * y, 0.0410 + 15 * y * y), (x + 0.0012, s * y, 0.0425 + 15 * y * y), (x + 0.0008, s * y, 0.0410 + 15 * y * y + h)], [0.0017, 0.0015, 0.0003], 9))
    # Its hair, drawn through a ring
    count, t = 1300, np.linspace(0, 1, 13)
    end = 0.180 - 0.036 * rng.uniform(0, 1, (count, 1)) ** 1.6
    share, turn = np.sqrt(rng.uniform(0, 1, (count, 1))), rng.uniform(0, math.tau, (count, 1))
    z = 0.1050 + (end - 0.1050) * t
    r = share * np.interp(z, (0.105, 0.112, 0.120, 0.132, 0.150, 0.165, 0.180), (0.0150, 0.0120, 0.0104, 0.0118, 0.0124, 0.0150, 0.0215)) + 0.0006 * np.sin(300 * z + 9 * turn) * (z > 0.123)
    turn = turn + 0.9 * (z - 0.120) / 0.05 + 0.10 * np.sin(120 * z + 7 * share)
    z = z - 0.010 * np.clip((z - 0.160) / 0.02, 0, 1) ** 2 * share
    loose = np.clip((z - 0.135) / 0.045, 0, 1) ** 1.6 * rng.normal(0, 0.0030, (3, count, 1))
    hair = np.dstack([r * np.cos(turn) + loose[0] - 0.004 * np.clip((z - 0.14) / 0.04, 0, 1) ** 2, r * np.sin(turn) + loose[1], z + 0.5 * loose[2]])
    for k, tone in enumerate(("4a160c", "6b2413", "8a3519", "a34d26")):
        m.add(paint(tone, rough=0.55), strands(hair[k::4], 0.00026 * np.interp(t, (0, 0.8, 1), (1, 0.9, 0.2)), (0.31, 0.93, 0.22), 4))
    m.add(paint("2c0f08", rough=1.0), fine.lathe([(0, 0.103), (0.0125, 0.103), (0.0105, 0.112), (0.0090, 0.120), (0.0104, 0.132), (0.0108, 0.150), (0.004, 0.158), (0, 0.159)], 40))
    m += [spun(_line([(0.0098, 0.1168), (0.0122, 0.1168), (0.0132, 0.1174), (0.0128, 0.1186), (0.0128, 0.1212), (0.0132, 0.1224), (0.0122, 0.1230), (0.0098, 0.1230)], 0.0003, 0.0006), OLD_BRASS, 80), rope(0.0132, 0.0007, 40, OLD_BRASS, 0.1199)]
    # The round, with a plate and a row of tacks
    m += [spun(_line([(0, 0.0008), (0.0400, 0.0008), (0.0412, 0.0), (0.0436, 0.0010), (0.0440, 0.0034), (0.0432, 0.0052), (0.0418, 0.0060), (0.0414, 0.0078), (0.0424, 0.0098), (0.0438, 0.0112), (0.0440, 0.0136), (0.0432, 0.0156), (0.0410, 0.0166), (0.0390, 0.0182), (0.0368, 0.0198), (0, 0.0198)], 0.0006, 0.0010), OILED, 144)]
    a = np.linspace(-0.40, 0.40, 40)
    m += [skin(polar(np.interp(z, (0.0018, 0.0024, 0.0152, 0.0158), (0.0436, 0.0446, 0.0446, 0.0436))[:, None], a[None], z[:, None]), OLD_BRASS, False) for z in (np.array([0.0018, 0.0024, 0.0060, 0.0110, 0.0152, 0.0158]),)]
    m.add(OLD_BRASS, sheet([[(0.0440 * math.cos(b), 0.0440 * math.sin(b), z) for b in a] for z in (0.0020, 0.0156)], 0.0010))
    m.add(INK, _traced(_capitals("GOBLIN", 0, 0.0056, 0.0062), lambda u, v: polar(0.04475, u / 0.04475, v).T, 0.0009))
    tacks = polar(0.0263, np.arange(26) * math.tau / 26, 0.0215) - (0.002, 0, 0)
    m.add(OLD_BRASS, many(cabochon(0.0016, 0.0010, 6), tacks, polar(1.0, np.arange(26) * math.tau / 26, 0.0)), many(cabochon(0.0011, 0.0007, 6), polar(0.0446, np.array([-0.35, 0.35]), 0.0088), polar(1.0, np.array([-0.35, 0.35]), 0.0)))
    return m


@_shown
def bird_skull() -> Model:
    """A raven's, brown with age, on a turned foot, with three of somebody else's feathers behind it."""
    m = Whole()

    def far(p):
        q = p * np.float32((1, 0, 1)) + np.abs(p) * np.float32((0, 1, 0))
        upper = lumps(q, [((-5, 0, 75.5), (24.5, 22.8, 21.8)), ((9, 0, 83), (18, 16, 10.5)), ((3, 15.5, 59), (5.5, 4.5, 7))],
                      [((20, 0, 80.5), (44, 0, 77), 10.5, 7.8), ((44, 0, 77), (67, 0, 69.5), 7.8, 5.2), ((67, 0, 69.5), (85, 0, 55.5), 5.2, 1.0), ((24, 0, 72), (56, 0, 69), 8.5, 5.0), ((23, 13, 83.5), (4, 19.5, 86), 3.4, 2.6), ((4, 17, 57), (33, 9.5, 67), 1.7, 2.0)], 1.5)
        dome = 0.20 * fine.humps(p, 9.0, 3, 2).astype(np.float32)
        seams = -0.55 * np.exp(-(((p[:, 1] - 1.0 * np.sin(p[:, 0] / 1.7)) / 0.45) ** 2)) * (p[:, 0] < 14) * (p[:, 2] > 82) - 0.55 * np.exp(-(((p[:, 0] - 7 - 0.05 * q[:, 1] ** 2 - 0.9 * np.sin(q[:, 1] / 1.4)) / 0.45) ** 2)) * (p[:, 2] > 84)
        found = upper - dome - seams
        cuts = [((13.5, 21.5, 74.5), (11.2, 11.5, 10.2)), ((41.0, 8.8, 79.0), (7.0, 4.2, 2.1)), ((29.0, 11.5, 74.5), (4.6, 4.5, 3.2)), ((-14, 21.5, 66.5), (3.2, 4.5, 3.4))]
        found = -blended([-found, lumps(q, cuts, (), 0.4)], 0.55)
        found = np.maximum(found, 62.6 + 0.0016 * (p[:, 0] - 40) ** 2 * (p[:, 0] < 40) - 0.34 * np.maximum(p[:, 0] - 52, 0) - p[:, 2] - 40 * (p[:, 0] < 26))
        lower = lumps(q, (), [((2, 15.5, 53.5), (13, 14.0, 55.5), 2.2, 3.0), ((13, 14.0, 55.5), (32, 8.0, 57.5), 3.0, 2.6), ((32, 8.0, 57.5), (62, 0.6, 53.8), 2.6, 1.3)], 0.6)
        return np.minimum(found, lower - 0.10 * fine.humps(p, 7.0, 8, 2).astype(np.float32))

    bone = refined(cast(far, (-32, -26, 48), (88, 26, 98), 0.80), far, 24)
    value = 0.20 + 5.0 * hollows(bone, 16) + 0.20 * fine.humps(bone[0], 0.016, 5) + 0.10 * fine.humps(bone[0], 0.004, 6) + 0.35 * np.clip((0.060 - bone[0][:, 2]) / 0.02, 0, 1) + 0.38 * np.clip((bone[0][:, 0] - 0.050) / 0.036, 0, 1)
    m += _toned(bone, value, BONES)
    # The foot, a pin that goes up into it, and a small collar
    m += laid(spun(_line([(0, 0.0006), (0.0275, 0.0006), (0.0282, 0.0), (0.0298, 0.0010), (0.0300, 0.0030), (0.0292, 0.0044), (0.0280, 0.0050), (0.0276, 0.0066), (0.0284, 0.0084), (0.0288, 0.0104), (0.0278, 0.0122), (0.0250, 0.0134), (0.0190, 0.0146), (0.0160, 0.0162), (0.0172, 0.0176), (0.0168, 0.0192), (0.0130, 0.0206), (0.0092, 0.0218), (0, 0.0220)], 0.0006, 0.0009), WALNUT, 128).mesh, WALNUT)
    m += [spun(_line([(0.0262, 0.0129), (0.0276, 0.0128), (0.0281, 0.0134), (0.0274, 0.0141), (0.0258, 0.0141)], 0.0002, 0.0005), OLD_BRASS, 128)]
    m += [spun(_line([(0, 0.0215), (0.0072, 0.0215), (0.0078, 0.0226), (0.0066, 0.0238), (0.0040, 0.0246), (0.0032, 0.0270), (0.0032, 0.0480), (0.0046, 0.0490), (0.0050, 0.0504), (0.0070, 0.0520), (0.0095, 0.0545), (0, 0.0570)], 0.0004, 0.0008), OLD_BRASS, 64)]
    # Feathers: a shaft, and barbs that hold together here and have come apart there
    for s, lean, long in ((1, -0.92, 0.051), (0, -0.78, 0.058), (-1, -0.64, 0.049)):
        t = np.linspace(0, 1, 30)
        base, way = np.array([-0.0185, s * 0.0055, 0.0800]), np.array([math.sin(lean), 0.10 * s, math.cos(lean)])
        over = np.array([-math.cos(lean), 0, math.sin(lean)])  # it bends over backwards
        shaft = base + np.outer(long * t, way) + np.outer(0.010 * t**2, over) + np.outer(0.004 * t**2 * s, (0, 1, 0))
        m.add(real("Plastic010", "a99c80", rough=0.4), tube(shaft, np.interp(t, (0, 0.2, 1), (0.0010, 0.0008, 0.0002)), 8))
        for side in (1, -1):
            u = np.linspace(0.10, 0.995, 190)
            at = np.column_stack([np.interp(u, t, shaft[:, k]) for k in range(3)])
            wide = (0.0062 if side > 0 else 0.0046) * np.interp(u, (0.10, 0.22, 0.45, 0.80, 0.93, 1.0), (0.35, 0.85, 1.0, 0.90, 0.62, 0.20))
            gap = np.clip(fine.humps(np.column_stack([90 * u + 7 * s, 0 * u + side, 0 * u]), 6.0, 31 + s) - 0.35, 0, 1)
            q = np.linspace(0, 1, 7)[None, :, None]
            out = np.array([0, 1.0, 0]) * side
            barbs = at[:, None] + q * wide[:, None, None] * out + (q**1.3) * (0.0062 * np.interp(u, (0, 0.8, 1), (1, 1, 1.4)) + 0.0045 * gap)[:, None, None] * way - 0.16 * q**2 * wide[:, None, None] * over
            for k, tone in enumerate(("06191e", "0b2a31", "153f45")):
                m.add(paint(tone, rough=0.46), strands(barbs[k::3], 0.00024 * np.array([1, 1, 1, 0.95, 0.85, 0.7, 0.35]), (0.93, 0.05, 0.36), 4))
    return m


@_shown
def red_mushroom() -> Model:
    """A fly agaric in an old pot of clay, with moss and two young ones."""
    m, rng = Whole(), np.random.default_rng(29)
    line = _line([(0, 0.0010), (0.0270, 0.0010), (0.0284, 0.0), (0.0292, 0.0010), (0.0338, 0.0350), (0.0350, 0.0362), (0.0374, 0.0366), (0.0382, 0.0378), (0.0383, 0.0452), (0.0377, 0.0468), (0.0360, 0.0474), (0.0344, 0.0468), (0.0338, 0.0440), (0.0330, 0.0400)], 0.0008, 0.0012)
    thrown = lambda a, r, z: 0.00018 * np.sin(2600 * z + 2 * np.sin(2 * a)) + 0.0004 * np.sin(2 * a + 1) * np.clip(z / 0.02, 0, 1) - 0.0016 * np.exp(-(((a - 2.2) / 0.10) ** 2 + ((z - 0.0466) / 0.0022) ** 2))  # lines of the wheel, and a chip  # noqa: E731
    pot = spun(line, CLAY[0], 132, thrown)
    stained = 0.30 + 0.30 * fine.humps(pot.mesh[0], 0.018, 3) + 0.14 * fine.humps(pot.mesh[0], 0.004, 5) + 0.35 * np.exp(-(((pot.mesh[0][:, 2] - 0.030) / 0.007) ** 2)) + 0.35 * np.exp(-pot.mesh[0][:, 2] / 0.004)
    m += _toned(pot.mesh, stained, CLAY)
    r, a = np.linspace(0, 0.0340, 24)[::-1, None], np.arange(90) * math.tau / 90
    flat = np.dstack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a), 0.0 * r))
    m += [skin(flat + np.dstack(np.broadcast_arrays(0, 0, (0.0430 + 0.0035 * (1 - (r / 0.034) ** 2) + 0.0012 * fine.humps(flat.reshape(-1, 3), 0.008, 4).reshape(24, 90)))), real("gravelly_sand", "2a1d13", rough=0.95, wide=0.09))]
    spots = [(q * math.cos(b), q * math.sin(b), 0.0438 + 0.0032 * (1 - (q / 0.034) ** 2)) for q, b in zip(0.0325 * np.sqrt(rng.uniform(0.16, 1, 150)), rng.uniform(0, math.tau, 150))]
    m += _moss(spots, 0.0095, 6, tint="34501c")
    # The stem, with scales in rings at its foot, and a torn skirt
    lean = lambda z: np.array([0.0014 * math.sin(60 * (z - 0.045)), 0.0010 * math.sin(75 * (z - 0.045) + 1), 0])  # noqa: E731
    z = np.linspace(0.0420, 0.0860, 90)
    scaly = lambda b, s: (s < 0.017) * 0.0013 * np.maximum(0, np.sin(1250 * s + 0.9 * np.sin(3 * b))) * (0.6 + 0.4 * np.sin(11 * b + 400 * s))  # noqa: E731
    bulk = lambda b, s: np.interp(s, (0, 0.006, 0.014, 0.022, 0.034, 0.045), (0.0136, 0.0142, 0.0122, 0.0106, 0.0102, 0.0112)) + scaly(b, s) + 0.00022 * np.sin(23 * b + 2 * np.sin(90 * s)) + 0.0003 * np.sin(4 * b + 60 * s)  # noqa: E731
    stem = _limb(np.array([lean(h) + (0, 0, h) for h in z]), lambda b, s: (bulk(b, s) * np.sin(b), bulk(b, s) * np.cos(b)), PALE[0], (1.0, 0, 0), 84)
    m += _toned(stem.mesh, 0.25 + 0.45 * np.clip((0.056 - stem.mesh[0][:, 2]) / 0.012, 0, 1) + 0.18 * fine.humps(stem.mesh[0] * (3, 3, 1), 0.012, 8), PALE)
    t = np.linspace(0, 1, 16)[:, None]
    b = np.arange(180) * math.tau / 180
    torn = 0.0022 * np.clip(fine.humps(polar(0.02, b, 0.0), 0.012, 12), -0.4, 1)
    hang = polar(0.0106 + 0.0088 * t**0.8 + 0.0008 * t * np.sin(15 * b + np.sin(4 * b)), b, 0.0735 - (0.0062 + torn) * t**1.7 - 0.0008 * t * np.cos(7 * b)) + lean(0.070)
    m += [skin(hang[::-1], PALE[0]), skin(hang - (0, 0, 0.0004), PALE[1])]
    # Gills, seventy long ones and as many short ones
    under = lambda r: 0.0895 - 0.0042 * (r / 0.0338) ** 3  # noqa: E731
    for k, turn in enumerate(np.arange(140) * math.pi / 70):
        r = np.linspace(0.0118 if k % 2 == 0 else 0.0225, 0.0338, 9)
        deep = (0.0062 if k % 2 == 0 else 0.0042) * np.sin(math.pi * np.linspace(0.12, 0.97, 9)) ** 0.6
        c, s = math.cos(turn), math.sin(turn)
        m.add(PALE[0 if k % 2 == 0 else 1], sheet([np.column_stack([r * c, r * s, h]) for h in (under(r) - deep, under(r) + 0.0004)], 0.00030))
    # The cap: deep red, paler at its edge, with crumbs of the skin that it broke through
    cap = np.vstack([_line([(0.0090, 0.0898), (0.0200, 0.0892), (0.0310, 0.0868), (0.0336, 0.0836), (0.0346, 0.0834), (0.0353, 0.0846)], 0.0004, 0.0010), smooth([(0.0355, 0.0870), (0.0353, 0.0940), (0.0336, 0.1022), (0.0290, 0.1112), (0.0205, 0.1184), (0.0100, 0.1222), (0.0, 0.1233)], 9)])
    waved = lambda a, r, z: np.clip(r / 0.01, 0, 1) * (0.00030 * np.sin(3 * a + 1) + 0.00016 * np.sin(7 * a + 150 * z)) + 0.00016 * np.sin(84 * a) * np.exp(-(((z - 0.0868) / 0.0030) ** 2)) * (r > 0.030)  # noqa: E731
    hood = spun(cap, REDS[0], 168, waved)
    x, y, h = hood.mesh[0].T
    inside = (h < 0.0899) & (np.hypot(x, y) < 0.0343)
    value = 0.12 + 0.62 * np.clip((0.1000 - h) / 0.016, 0, 1) ** 1.3 + 0.16 * fine.humps(hood.mesh[0], 0.014, 14) + 0.10 * fine.humps(hood.mesh[0] * (1, 1, 0.4), 0.004, 15)
    whole = lambda some: Skin(hood.mesh[0], hood.mesh[1][some], hood.mesh.uv, hood.mesh.normals)  # noqa: E731
    below = inside[hood.mesh[1]].all(axis=1)
    m += _toned(whole(~below), value, REDS) + laid(whole(below), PALE[1])
    outer = cap[(cap[:, 1] > 0.0866) & (np.arange(len(cap)) > 12)]
    slope = np.gradient(outer, axis=0)
    slope = np.column_stack([slope[:, 1], -slope[:, 0]]) / np.linalg.norm(slope, axis=1, keepdims=True)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(outer, axis=0), axis=1))])
    spots, sizes = [], []
    for _ in range(6000):  # as many as find room
        s, a = far[-1] * (1 - math.sqrt(rng.uniform(0.0, 0.97))), rng.uniform(0, math.tau)
        k = [np.interp(s, far, c) for c in (outer[:, 0], outer[:, 1], slope[:, 0], slope[:, 1])]
        at, size = np.array([k[0] * math.cos(a), k[0] * math.sin(a), k[1], k[2] * math.cos(a), k[2] * math.sin(a), k[3]]), 0.0008 + 0.0030 * rng.uniform() ** 1.6
        if all(np.linalg.norm(at[:3] - o[:3]) > 1.12 * (size + q) + 0.0006 for o, q in zip(spots, sizes)):
            spots.append(at)
            sizes.append(size)
        if len(spots) > 120:
            break
    spots, sizes, kind = np.array(spots), np.array(sizes), rng.integers(5, size=len(spots))
    v, f = fine.globe(10)
    for k in range(5):  # crumbs of five shapes
        q = v * (1 + 0.30 * fine.humps(v, 1.3, 50 + k)[:, None] + 0.13 * fine.humps(v, 0.45, 60 + k)[:, None])
        q[:, 2] = np.clip(q[:, 2], -0.4, 0.62) * 0.75
        some = kind == k
        m.add(PALE[k % 2], many((q, f), spots[some, :3], spots[some, 3:], rng.uniform(0, 6, some.sum()), sizes[some]))
    for (x, y), cap_, seed in (((0.0240, 0.0100), 0.0094, 3), ((-0.0210, -0.0160), 0.0080, 5)):
        m += _mushroom(cap_, 0.0205, (0.92 * x, 0.92 * y, 0.0445), (0.08 * x, 0.08 * y), (REDS, PALE[0], PALE[0]), seed, 0.85, 26)
        w = rng.normal(size=(26, 3))
        w[:, 2] = np.abs(w[:, 2]) + 0.25
        w /= np.linalg.norm(w, axis=1, keepdims=True)
        m.add(PALE[0], many((v * (1, 1, 0.5), f), np.array([x, y, 0.0648]) + w * cap_ * (0.97, 0.97, 0.84), w, rng.uniform(0, 6, 26), rng.uniform(0.0005, 0.0012, 26)))
    return m


CLAY = _tones("grey_plaster", "874c31", "a99378", 6, (0.80, 0.92), wide=0.08)
PALE = _tones("grey_plaster", "c2b696", "7c6848", 5, (0.80, 0.90), wide=0.05)
REDS = _tones("Plastic010", "740f0b", "a23c1a", 9, (0.26, 0.40), wide=0.05, coat=0.4)


def _crystal(corner: float, high: float, seed: int, uneven=0.06, across=None) -> Mesh:
    """A crystal of quartz that grows upwards from z = 0: six sides of which no two are equally wide, two of its corners along
    x, and a point of six faces. `across` is how far its flat sides at y are from its middle."""
    rng, a = np.random.default_rng(seed), np.radians(30 + 60 * np.arange(6))
    far = corner * math.cos(math.pi / 6) * (1 - uneven * rng.uniform(0, 1, 6))
    if across:
        far[[1, 4]] = across
    steep = math.radians(52)
    planes = [(math.cos(b), math.sin(b), 0, -d) for b, d in zip(a, far)] + [(0, 0, -1, 0)]
    lower = np.where(np.arange(6) % 2 == seed % 2, 0.0, rng.uniform(0.10, 0.38, 6)) * corner
    planes += [(math.cos(b) * math.sin(steep), math.sin(b) * math.sin(steep), math.cos(steep), -(high * math.cos(steep) - k)) for b, k in zip(a, lower[::-1])]
    points = HalfspaceIntersection(np.array(planes), np.array([0, 0, 0.4 * high])).intersections
    points = np.unique(points.round(7), axis=0)
    hull = ConvexHull(points)
    f = hull.simplices.copy()
    n = np.cross(points[f[:, 1]] - points[f[:, 0]], points[f[:, 2]] - points[f[:, 0]])
    turned_ = (n * hull.equations[:, :3]).sum(axis=1) < 0
    f[turned_] = f[turned_][:, ::-1]
    return facets((points, f))


@_shown
def power_crystal() -> Model:
    """Blue quartz on the rock that it grew on, with veils in it and some light at its root, and a clamp of brass around its foot."""
    m, rng = Whole(), np.random.default_rng(77)
    v, f = ellipsoid((0.0430, 0.0410, 0.0250), rings=14, sides=28)
    body = np.column_stack([v[:, :2], np.maximum(v[:, 2], 0)]), f
    m += [fine.pressed("rock_07", body, deep=0.006, tint="4a4644")]
    blue, pale = paint("58b4e4", rough=0.015, clear=0.80), paint("a4dcf2", rough=0.015, clear=0.84)
    big = _crystal(0.0205, 0.1430, 4, 0.05, 0.01775)
    m.add(blue, moved(big, (0, 0, 0.0190)))
    around = [(0.5, 0.0100, 0.062, 0.42), (1.7, 0.0085, 0.048, 0.55), (2.9, 0.0110, 0.070, 0.40), (4.0, 0.0085, 0.044, 0.60), (5.2, 0.0100, 0.058, 0.48)]
    small = [moved(moved(_crystal(r, h, 11 + k, 0.16), yaw=a + 0.4 * k), (0.022 * math.cos(a), 0.022 * math.sin(a), 0.0140), a, lean) for k, (a, r, h, lean) in enumerate(around)]
    m.add(blue, small[1], small[3])
    m.add(pale, small[0], small[2], small[4])
    # In it: the ghost of a smaller crystal, veils along old cracks, and light at the root
    flake = np.array([(0.9, 0, 0), (0.2, 0.7, 0.1), (-0.8, 0.3, 0), (-0.4, -0.6, 0.1), (0.5, -0.5, 0)]), np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4], [2, 1, 0], [3, 2, 0], [4, 3, 0]])

    def dusted(mesh, count, size, keep=lambda p: np.ones(len(p), dtype=bool)):
        """Flakes all over the faces of something."""
        corners = np.asarray(mesh[0])[np.asarray(mesh[1])]
        out = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        area = np.linalg.norm(out, axis=1)
        some = rng.choice(len(area), count, p=area / area.sum())
        p = np.einsum("ij,ijk->ik", rng.dirichlet((1, 1, 1), count), corners[some]) + rng.normal(0, 0.00025, (count, 3))
        some, p = some[keep(p)], p[keep(p)]
        return many(flake, p, out[some] / area[some][:, None], rng.uniform(0, 6, len(p)), size * rng.uniform(0.3, 1.0, len(p)))

    ghost = moved(_crystal(0.0132, 0.0900, 4, 0.05), (0, 0, 0.0200))
    m.add(paint("bfe6f6", rough=0.3, glow=0.12), dusted(ghost, 2600, 0.00045, lambda p: p[:, 2] > 0.050))
    inner = (np.asarray(big[0]) * 0.94 + (0, 0, 0.0232), big[1])
    faces = ConvexHull(np.unique(np.asarray(inner[0]).round(7), axis=0)).equations
    inside = lambda p: (p @ faces[:, :3].T + faces[:, 3]).max(axis=1) < 0  # noqa: E731
    for at, way, wide, count in (((0.004, 0.002, 0.060), (0.5, 0.3, 0.8), 0.020, 1500), ((-0.003, 0.0, 0.096), (-0.6, 0.35, 0.7), 0.017, 1100), ((0.0, -0.003, 0.125), (0.2, -0.75, 0.6), 0.012, 500), ((0.002, 0.004, 0.038), (-0.2, 0.5, 0.9), 0.022, 1800)):
        way = np.array(way) / np.linalg.norm(way)
        e = np.cross(way, (0.3, 0.9, 0.1))
        e /= np.linalg.norm(e)
        a, r = rng.uniform(0, math.tau, count), wide * np.sqrt(rng.uniform(0, 1, count))
        p = np.array(at) + np.outer(r * np.cos(a), e) + np.outer(r * np.sin(a), np.cross(way, e))
        p = p + np.outer(0.0022 * fine.humps(p, 0.012, count), way)
        p = p[inside(p) & (fine.humps(p, 0.009, count + 1) > -0.25)]
        m.add(paint("d3edf8", rough=0.2, glow=0.10), many(flake, p, way + rng.normal(0, 0.12, p.shape), rng.uniform(0, 6, len(p)), 0.00045 * rng.uniform(0.3, 1.0, len(p))))
    count = 1500
    up = 0.0225 + 0.060 * rng.uniform(size=count) ** 2.6
    p = np.column_stack([*(rng.normal(0, 0.0052, count) for _ in range(2)), up])
    m.add(paint("7fd8ff", rough=0.4, glow=0.9), many(flake, p[inside(p)], rng.normal(size=(inside(p).sum(), 3)), size=rng.uniform(0.00010, 0.00036, inside(p).sum())))
    # A crust of small ones on the rock
    tiny = _crystal(1.0, 3.2, 5, 0.18)
    a, q = rng.uniform(0, math.tau, 130), rng.uniform(0.35, 0.72, 130)
    at = np.column_stack([0.0400 * q * np.cos(a), 0.0380 * q * np.sin(a), 0.0225 * np.sqrt(1 - q**2) - 0.0030])
    m.add(real("Ice003", "7fb6d2", rough=0.08, wide=0.02, coat=1.0), many(tiny, at, at * (1, 1, 1.9) + rng.normal(0, 0.012, at.shape), rng.uniform(0, 6, 130), 0.0006 + 0.0018 * rng.uniform(size=130) ** 2))
    # The clamp: a band in two halves with lugs and screws, and three claws
    m += [spun(_line([(0.0318, 0.0148), (0.0342, 0.0148), (0.0350, 0.0156), (0.0344, 0.0166), (0.0344, 0.0194), (0.0350, 0.0204), (0.0342, 0.0212), (0.0318, 0.0212)], 0.0003, 0.0007), OLD_BRASS, 144)]
    for a in (0.95, 0.95 + math.pi):
        way = np.array([math.cos(a), math.sin(a), 0])
        side = np.array([-way[1], way[0], 0])
        m.add(OLD_BRASS, *(moved(rounded_block((0.0042, 0.0011, 0.0034), 0.0006), 0.0378 * way + e * 0.0016 * side + (0, 0, 0.0180), a) for e in (1, -1)))
        m.add(DARK_BRASS, put(cylinder(0.0011, 0.0048, sides=12), 0.0390 * way + (0, 0, 0.0180), side), put(screw(0.0021, 0.0011, 18), 0.0390 * way + 0.0028 * side + (0, 0, 0.0180), side))
    for a in np.array([0.0, 2.09, 4.19]) + 2.35:
        c, s = math.cos(a), math.sin(a)
        hook = curve([(0.0346, 0, 0.0170), (0.0356, 0, 0.0235), (0.0322, 0, 0.0292), (0.0262, 0, 0.0318), (0.0228, 0, 0.0305)], 24)
        m.add(OLD_BRASS, moved(tube(hook, np.interp(np.linspace(0, 1, 24), (0, 0.5, 1), (0.0020, 0.0017, 0.0010)), 14), yaw=a), put(cabochon(0.0021, 0.0011, 7), (0.0348 * c, 0.0348 * s, 0.0180), (c, s, 0)))
    return m
