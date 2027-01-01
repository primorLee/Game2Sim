"""What is worth something in the old mine: ore, crystals, fossils and things that visitors and miners left.

The sources name shovels, crystals and fossils for this map of the original, but no numbers. So value, mass
and toughness are our own here. They lie in the range of what the other maps hold.

Everything has two shapes that fill the same space: a plain one, by which hands and sums go, and one that
cameras see. The second begins with a scanned stone where there is one, and minerals grow on it.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.spatial import ConvexHull, HalfspaceIntersection, cKDTree

from haul.fine import net as _net, globe as _globe, lathe as _lathe, outward as _outward, humps as _humps, folds as _folds, shaded as _shaded, patchy, reach as _reach, centre as _middle, worn as _worn, pressed as _stone, crust as _crust, some_of as _some, grown as _grown
from haul.paint import paint
from haul.places.mine_rooms import faceted, spike, writing
from haul.rules import DELICATE, GLASS, NORMAL, STURDY, THIN
from haul.shapes import Box, Mesh, Model, Part, Skin, block, bumpy, cylinder, ellipsoid, join, merged, moved, prism, ring, rounded_block, scaled, tube, turned, upright
from haul.shapes import _round_rectangle, _skin  # as things.py does
from haul.stuff import _halved, _noise, real, scan
from haul.things import BRASS, COPPER, DARK, GOLD, RED, WOOD, WOOD_DARK, Hold, Kind, ball, full, stack

STEEL = paint("9aa1a6", rough=0.35, metal=0.5)
IRON = paint("4a4b50", rough=0.5, metal=0.3)
SLATE, SLATE_PALE = paint("4d5459", rough=0.9), paint("6b7276", rough=0.9)
FLAME = paint("ffc25e", glow=4.0)
VEIN = paint("ffbe3c", rough=0.28, metal=0.35)
ACROSS = math.pi / 2  # the fingers close along y

NATIVE_GOLD = real("Metal048C", "e2b661", rough=0.32, wide=0.06)
NATIVE_COPPER, TARNISHED = real("Metal035", "b87a55", rough=0.34, wide=0.08), real("Metal035", "6b4433", rough=0.55, wide=0.08)
GALENA = real("Metal038", "a0a2a8", rough=0.15, wide=0.09), real("Metal038", "85878d", rough=0.30, wide=0.07), real("Metal063", "5c5e63", rough=0.45, wide=0.06)
MILKY = real("Marble021", "dcd5ca", rough=0.30, wide=0.16, coat=0.25)  # quartz that light does not get through
MALACHITE = real("painted_concrete", "7d9c88", rough=0.85, wide=0.35), real("painted_concrete", "3f7a60", rough=0.55, wide=0.12), real("painted_concrete", "2a5a48", rough=0.40, wide=0.12)
AZURITE = real("blue_metal_plate", "2a4270", rough=0.32, wide=0.15), real("blue_metal_plate", "1c2c50", rough=0.25, wide=0.15)
QUARTZ, VIOLET = paint("f1f4f4", rough=0.03, clear=0.94), paint("7a4fb0", rough=0.03, clear=0.62)
BRIMSTONE, HONEY = paint("e6cf3e", rough=0.16, clear=0.60), paint("e39a35", rough=0.02, clear=0.62)
FLAW = paint("f3f1ec", rough=0.6)  # a crack inside of a crystal
SHOWN = WOOD_DARK._replace(coat=0.30, wide=0.30, rough=0.42)  # the stands of a collector
PLATE, INK = BRASS._replace(wide=0.12), paint("1d1712", rough=0.6)


# ---------------------------------------------------------------- scanned stones, and what grows on them


def _seam(p: np.ndarray, low: float, high: float, lean: float, seed: int, torn=1.0, bent=1.0) -> np.ndarray:
    """How deep inside of a vein places are, in metres. It is the strip of `_between`, but bent, now wide
    and now narrow, and `torn` into pieces."""
    off = p[:, 0] * math.cos(lean) + p[:, 2] * math.sin(lean) - (low + high) / 2
    off = off + bent * (0.016 * (_noise(p / 0.030, seed) - 0.5) + 0.006 * (_noise(p / 0.009, seed + 1) - 0.5))
    wide = 1 + torn * (3.4 * _noise(p / 0.013, seed + 2) + 1.2 * _noise(p / 0.0035, seed + 3) - 2.3)
    return (high - low) / 2 * wide - np.abs(off)


def _heads(p: np.ndarray, at: np.ndarray, radii: np.ndarray) -> np.ndarray:
    """How high round heads around these points stand over a surface, as malachite grows."""
    away, which = cKDTree(at).query(p, k=min(6, len(at)))
    return np.sqrt(np.maximum(radii[which] ** 2 - away**2, 0)).max(axis=1)


# ---------------------------------------------------------------- crystals and grains


def _hull(points: np.ndarray) -> Mesh:
    """What some points span, with flat faces."""
    hull = ConvexHull(points)
    f = hull.simplices.copy()
    wrong = (np.cross(points[f[:, 1]] - points[f[:, 0]], points[f[:, 2]] - points[f[:, 0]]) * hull.equations[:, :3]).sum(axis=1) < 0
    f[wrong] = f[wrong][:, ::-1]
    return faceted((points, f))


def _behind(normals, far) -> Mesh:
    """What is behind all of these planes, each so far from the origin: crystals are bounded like that."""
    normals = np.asarray(normals, dtype=float)
    normals = normals / np.linalg.norm(normals, axis=1, keepdims=True)
    planes = np.column_stack([normals, -np.broadcast_to(far, len(normals))])
    return _hull(np.unique(HalfspaceIntersection(planes, np.zeros(3)).intersections.round(7), axis=0))


def _point(r: float, long: float, rng, uneven=0.16) -> Mesh:
    """A crystal of quartz that stands on z = 0: six sides, and six faces that meet in a tip, of which
    three are larger. No side is as wide as the next."""
    a, lean = np.arange(6) * math.pi / 3, math.radians(51.8)
    sides = np.column_stack([np.cos(a), np.sin(a), 0 * a])
    tip = np.column_stack([np.cos(a) * math.sin(lean), np.sin(a) * math.sin(lean), 0 * a + math.cos(lean)])
    away = r * (1 + rng.uniform(-uneven, uneven / 2, 6))
    high = long / 2 + r * np.where(np.arange(6) % 2, 0.0, rng.uniform(0.0, 0.9)) * rng.uniform(0.3, 1.0, 6)
    return moved(_behind(np.vstack([sides, tip, [(0, 0, -1.0)]]), np.concatenate([away, high * math.cos(lean), [long / 2]])), (0, 0, long / 2))


def _tip(rng) -> Mesh:
    """The upper end of such a crystal, about as wide and as high as one unit: more of it is not to be seen in a hollow stone."""
    a, lean = np.arange(6) * math.pi / 3, math.radians(51.8)
    tip = np.column_stack([np.cos(a) * math.sin(lean), np.sin(a) * math.sin(lean), 0 * a + math.cos(lean)])
    sides = np.column_stack([np.cos(a), np.sin(a), 0 * a])
    far = np.where(np.arange(6) % 2, rng.uniform(0.30, 0.36, 6), rng.uniform(0.34, 0.46, 6))
    return moved(_behind(np.vstack([tip, sides, [(0, 0, -1.0)]]), np.concatenate([far, rng.uniform(0.42, 0.52, 6), [0.45]])), (0, 0, 0.45))


def _flaws(r: float, long: float, rng, veils=4, each=90, root=260) -> Mesh:
    """What clouds a crystal that stands on z = 0: tiny cracks that lie together in thin veils, and very
    many of them at its root."""
    found = []
    for _ in range(veils):
        way = rng.normal(size=3) * (1, 1, 0.6)
        a = np.cross(way, (0.3, 0.2, 1.0))
        a /= np.linalg.norm(a)
        b = np.cross(way, a) / np.linalg.norm(way)
        flat = rng.normal(0, 0.55 * r, (each, 1)) * a + rng.normal(0, 0.9 * r, (each, 1)) * b
        found.append((0, 0, long * rng.uniform(0.15, 0.75)) + flat + 0.03 * r * rng.normal(size=(each, 3)))
    a, far = rng.uniform(0, math.tau, root), 0.85 * r * np.sqrt(rng.uniform(size=root))
    found.append(np.column_stack([far * np.cos(a), far * np.sin(a), 0.13 * long * rng.exponential(size=root)]))
    at = np.vstack(found)
    at = at[(np.hypot(at[:, 0], at[:, 1]) < 0.84 * r) & (at[:, 2] > 0) & (at[:, 2] < long - 1.2 * r)]
    size = 0.0002 + 0.0009 * rng.uniform(size=(len(at), 1, 1)) ** 2
    return (at[:, None] + size * rng.normal(size=(len(at), 3, 3))).reshape(-1, 3), np.arange(3 * len(at)).reshape(-1, 3)


def _grain(rng) -> Mesh:
    """A small broken lump, about one unit big, with its middle at the origin."""
    p = rng.normal(size=(10, 3))
    return _hull(p / np.linalg.norm(p, axis=1, keepdims=True) * rng.uniform(0.35, 0.5, (10, 1)) * (1, rng.uniform(0.6, 1), rng.uniform(0.45, 0.8)))


def _leaf(rng) -> Mesh:
    """A torn and crumpled leaf of metal, one unit high."""
    z, x = np.mgrid[0:1:7j, -0.5:0.5:6j]
    wide = np.interp(z, np.linspace(0, 1, 5), rng.uniform(0.35, 1.0, 5) * (1, 1, 1, 0.9, 0.4))
    p = np.stack([x * wide + rng.normal(0, 0.05, x.shape), 0.10 * rng.normal(size=x.shape) + rng.uniform(-0.4, 0.4) * z**2 + 0.35 * rng.uniform(-1, 1) * x**2, z + rng.normal(0, 0.05, x.shape)], axis=2)
    return faceted(_net(p))


def _galena(half: float, rng, steps=True) -> Mesh:
    """A cube of lead ore with blunt corners, whose faces have grown in terraces."""
    corners = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
    found = [_behind(np.vstack([np.eye(3), -np.eye(3), corners]), np.concatenate([half * rng.uniform(0.90, 1.0, 6), half * rng.uniform(1.42, 1.72, 8)]))]
    for axis in range(3 if steps else 0):
        for way in (-1, 1):
            to, part, at = rng.choice((-1, 1), 3), rng.uniform(0.45, 0.90, 3), 0.93
            for _ in range(rng.integers(1, 5)):
                size, middle = half * 0.93 * part, half * 0.93 * to * (1 - part)
                size[axis], middle[axis] = half * 0.5, way * half * (at - 0.5 + rng.uniform(0.02, 0.06))
                at, part = at + rng.uniform(0.02, 0.05), part * rng.uniform(0.55, 0.95, 3)
                found.append(block(tuple(size), tuple(middle)))
    return join(*found)


# ---------------------------------------------------------------- stands


def _stand(x: float, y: float, high: float, words="", tall=0.0045) -> Model:
    """A varnished board with a moulded edge, half as wide and deep as that, on which a collector shows
    a thing, and a plate of brass with its name."""
    edge = ((0.9, 0.0), (0.0006, 0.0), (0.0, 0.06), (0.0, 0.40), (0.0008, 0.46), (0.0020, 0.47), (0.0022, 0.55), (0.0031, 0.72), (0.0050, 0.86), (0.0056, 0.88), (0.0056, 0.96), (0.0062, 1.0), (0.9, 1.0))
    rows = [np.column_stack([_round_rectangle(max(x - by, 1e-4), max(y - by, 1e-4), 0.0015, 3), np.full(16, z * high)]) for by, z in edge]
    model = [Part(_net(np.stack(rows), True), SHOWN)]
    if words:
        wide, z = 0.5 * tall * (0.79 * len(words)) + 0.0035, 0.23 * high
        model.append(Part(block((wide, 0.0005, 0.19 * high), (0, y + 0.0004, z)), PLATE))
        model.append(Part(writing(words, tall, (0, y + 0.0011, z - tall / 2)), INK))
        pins = [moved(_lathe([(0, 0), (0.0008, 0), (0.0008, 0.0003), (0.0004, 0.0006), (0, 0.0007)], 12), (s * (wide - 0.0016), y + 0.0008, z), 0, 0, -ACROSS) for s in (1, -1)]
        model.append(Part(join(*pins), GOLD))
    return model


# ---------------------------------------------------------------- lumps of rock


def _outline(seed: int, wide: float, high: float) -> np.ndarray:
    """What a lump looks like from the side, in x and z. It has a flat foot and no dents."""
    rng = np.random.default_rng(seed)
    turns = np.radians([14, 40, 66, 92, 118, 143, 168]) + rng.uniform(-0.10, 0.10, 7)
    far = rng.uniform(0.86, 1.0, 7)
    round_ = np.column_stack([wide / 2 * np.cos(turns) * far, 0.10 * high + 0.90 * high * np.sin(turns) * far])
    points = np.vstack([[(-0.40 * wide, 0.0), (0.40 * wide, 0.0)], round_])
    return points[ConvexHull(points).vertices]


def _lump(outline, half: float, keep: float = 0.84, bulge: float = 0.0) -> Mesh:
    """A chunk with this outline and with two flat sides that fingers can hold. `bulge` lets it stand
    out a little from another one with the same outline."""
    p = np.asarray(outline, dtype=float)
    rows = [(-half - bulge, keep), (-0.5 * half, 1.0), (0.5 * half, 1.0), (half + bulge, keep)]
    out = 1 + bulge / 0.05
    v = np.vstack([np.column_stack([p[:, 0] * by * out, p[:, 1] * by * out, np.full(len(p), y)]) for y, by in rows])
    v, f = _skin(v, len(rows), len(p))
    return faceted((np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]), f))


def _between(outline, low: float, high: float, lean: float) -> np.ndarray:
    """The strip of an outline between two parallel lines."""
    p = [np.asarray(q, dtype=float) for q in outline]
    way = np.array([math.cos(lean), math.sin(lean)])
    for sign, limit in ((1, low), (-1, -high)):
        kept = []
        for a, b in zip(p, p[1:] + p[:1]):
            da, db = sign * (a @ way) - limit, sign * (b @ way) - limit
            if da >= 0:
                kept.append(a)
            if da * db < 0:
                kept.append(a + (b - a) * da / (da - db))
        p = kept
    return np.array(p)


def _veins(outline, half: float, *lines) -> Mesh:
    strips = [_between(outline, low, high, lean) for low, high, lean in lines]
    return join(*(_lump(strip, half, bulge=0.0009) for strip in strips if len(strip) > 2))


def _nuggets(outline, half: float, seed: int, count: int, size=(0.006, 0.012)) -> Mesh:
    """Grains along the edge of a lump, where no finger touches them."""
    rng = np.random.default_rng(seed)
    p, found = np.asarray(outline), []
    for _ in range(count):
        k = rng.integers(len(p))
        a, b = p[k], p[(k + 1) % len(p)]
        x, z = a + (b - a) * rng.uniform(0.1, 0.9)
        r = rng.uniform(*size)
        if z > r:
            found.append(ellipsoid((r, r * rng.uniform(0.7, 1.0), r * 0.8), (x * 0.97, rng.uniform(-0.45, 0.45) * half, z * 0.97), 5, 8))
    return join(*found)


def _ore(seed: int, wide: float, high: float, half: float, rock, vein, lines, grains: int, size=(0.006, 0.012)):
    outline = _outline(seed, wide, high)
    body = _lump(outline, half)
    model = [Part(body, rock), Part(join(_veins(outline, half, *lines), _nuggets(outline, half, seed + 1, grains, size)), vein)]
    return model, [body], Hold((0, 0, 0.62 * high), 2 * half, across=ACROSS)


def gold_ore():
    """Brown rock with veins of milky quartz, and in the quartz gold: crusts, leaves and grains."""
    lines = ((-0.008, 0.012, 0.35), (0.036, 0.042, 0.55), (-0.052, -0.045, 0.2))
    model, solids, hold = _ore(3, 0.150, 0.122, 0.034, paint("7d6a5c", rough=0.9), VEIN, lines, 16)
    rock, rng = _stone("rock_07", solids[0], hold, turn=(ACROSS, ACROSS, 0.0)), np.random.default_rng(4)

    def quartz(p):
        return np.max([_seam(p, low - 0.002, high + 0.002, lean, 20 + k, 0.6) for k, (low, high, lean) in enumerate(lines)], axis=0)

    def golden(p):
        return np.minimum(quartz(p) - 0.0010, 0.006 * (_humps(p, 0.013, 33, 4) - 0.12))

    veins = _crust(rock.mesh, quartz, lambda p, inside: np.minimum(0.8 * inside, 0.0012) + 0.0010 * _humps(p, 0.007, 36) * np.minimum(inside / 0.002, 1), 0.0013)
    native = _crust(rock.mesh, golden, lambda p, inside: 0.0012 + np.minimum(1.2 * inside, 0.0013) + 0.0007 * _humps(p, 0.0026, 39, 2), 0.0009)
    leaves = _grown([_leaf(rng) for _ in range(9)], rock.mesh, lambda p: golden(p) - 0.0004, 60, (0.0025, 0.0060), rng, 0.7, sunk=-0.05)
    grains = _grown([_grain(rng) for _ in range(9)], rock.mesh, lambda p: golden(p) + 0.0020, 90, (0.0008, 0.0030), rng, sunk=-0.6)
    return model, solids, hold, [rock, Part(faceted(veins), MILKY), Part(join(faceted(native), leaves, grains), NATIVE_GOLD)]


def silver_ore():
    """Galena, which silver is won from: cubes of the colour of lead, on rock and among quartz."""
    shine = paint("d5dbe2", rough=0.2, metal=0.7)
    model, solids, hold = _ore(8, 0.145, 0.116, 0.034, paint("3d4047", rough=0.8), shine, ((-0.030, -0.018, -0.5), (0.022, 0.029, -0.45)), 6)
    rng = np.random.default_rng(5)
    big = ((-0.022, 0.008, 0.108, 0.013), (0.004, -0.010, 0.114, 0.015), (0.026, 0.009, 0.105, 0.011), (0.044, -0.004, 0.084, 0.010))
    cubes = [moved(block((s, s, s)), (x, y, z), *rng.uniform(-0.6, 0.6, 3)) for x, y, z, s in big]
    rock = _stone("namaqualand_rocks_01", solids[0], hold, "namaqualand_rocks_02_c", (0.0, 0.0, ACROSS), rough=0.62)

    def seams(p):
        return np.maximum(np.maximum(_seam(p, -0.034, -0.014, -0.5, 31, 0.8), _seam(p, 0.018, 0.034, -0.45, 32, 0.8)), 0.4 * (p[:, 2] - 0.088 + 0.012 * _humps(p, 0.02, 33)))

    lead: list[list[Mesh]] = [[], [], []]
    for (x, y, z, size), turn in zip(big, ((0.3, 0.35, 0.2), (0.9, -0.2, 0.35), (0.2, -0.5, -0.25), (1.2, 0.3, 0.5))):
        lead[0].append(moved(_galena(size, rng), (x, y, z - 0.004), *turn))
        for k in range(9):  # smaller ones have grown on it, nearly the same way
            way = rng.normal(size=3) * (1, 1, 0.7) - (0, 0, 0.5)
            lead[k % 2].append(moved(_galena(size * rng.uniform(0.25, 0.60), rng), (x, y, z - 0.004) + size * way / np.abs(way).max(), *(turn + rng.normal(0, 0.10, 3))))
    kinds = [moved(_galena(0.5, rng, k < 4), (0, 0, 0.5)) for k in range(9)]
    for k, count in enumerate((90, 110, 110)):
        lead[k].append(_grown(kinds, rock.mesh, seams, count, (0.0018, 0.0095), rng, 0.45, sunk=0.45))
    druse = _grown([_point(0.22, 1.0, rng) for _ in range(6)], rock.mesh, lambda p: 0.004 - np.abs(seams(p) + 0.002), 160, (0.0018, 0.0060), rng, 0.4)
    return [*model, Part(join(*cubes), shine)], solids, hold, [rock, *(Part(join(*some), colour) for some, colour in zip(lead, GALENA)), Part(druse, MILKY)]


def copper_ore():
    """Brown rock with a little copper in it, on which malachite and azurite have grown."""
    model, solids, hold = _ore(13, 0.150, 0.112, 0.034, paint("5b5046", rough=0.9), COPPER, ((0.028, 0.040, 0.9),), 12)
    outline = _outline(13, 0.150, 0.112)
    green, blue = paint("3f9a72", rough=0.7), paint("2f7fa0", rough=0.6)
    model += [Part(_veins(outline, 0.034, (-0.046, -0.014, 0.75)), green), Part(_nuggets(outline, 0.034, 40, 9, (0.007, 0.013)), green)]
    model.append(Part(_veins(outline, 0.034, (-0.012, -0.004, 0.75)), blue))
    rock, rng = _stone("boulder_01", solids[0], hold, cell=0.0022, tint="7a614c"), np.random.default_rng(14)

    def greens(p):
        return np.maximum(_seam(p, -0.052, -0.014, 0.75, 41, 0.7, 1.5), _seam(p, 0.046, 0.058, 0.4, 42, 0.9)) + 0.004 * _humps(p, 0.006, 45)

    def blues(p):
        return np.minimum(_seam(p, -0.014, 0.002, 0.75, 43, 0.9, 1.5) + 0.002 * _humps(p, 0.004, 46), 0.0035 + 0.006 * _humps(p, 0.02, 47, 1))

    def metal(p):
        return _seam(p, 0.024, 0.034, 0.9, 44, 1.5) + 0.002 * _humps(p, 0.003, 48)

    at = np.asarray(rock.mesh[0])[_some(rock.mesh, lambda p: greens(p) - 0.003, 700, rng)]
    radii = 0.0009 + 0.0036 * rng.uniform(size=len(at)) ** 3
    crust = _crust(rock.mesh, lambda p: greens(p) - 0.003, lambda p, inside: 0.0001 + 0.8 * np.minimum(1, inside / 0.0015) * _heads(p, at, radii), 0.0011)
    needles = _grown([_grain(rng) for _ in range(9)], rock.mesh, blues, 420, (0.0014, 0.0042), rng, 0.6, sunk=-0.1)
    copper = _crust(rock.mesh, metal, lambda p, inside: np.minimum(inside, 0.0014) * (0.6 + _humps(p, 0.0025, 49)), 0.0007)
    return model, solids, hold, [
        rock,
        Part(_crust(rock.mesh, lambda p: greens(p) - 0.0015 + 0.004 * _humps(p, 0.0022, 50, 2), lambda p, inside: np.full(len(p), 0.00012), 0.0014), MALACHITE[0]),
        *_shaded(crust, patchy(_humps(crust[0], 0.012, 51), 0.15), MALACHITE[1:]),
        Part(faceted(_crust(rock.mesh, blues, lambda p, inside: 0.0002 + np.minimum(0.5 * inside, 0.0008) + 0.0005 * _humps(p, 0.002, 52, 1), 0.0010)), AZURITE[1]),
        Part(needles, AZURITE[0]),
        *_shaded(copper, (_humps(copper[0], 0.004, 53) > -0.2).astype(int), (NATIVE_COPPER, TARNISHED)),
    ]


def turquoise():
    outline = _outline(21, 0.110, 0.088)
    body = _lump(outline, 0.031, 0.80)
    web = _veins(outline, 0.031, (-0.022, -0.0195, 0.3), (0.010, 0.0125, 1.1), (0.030, 0.032, -0.4), (0.052, 0.054, 1.4))
    model, hold = [Part(body, paint("35b8ae", rough=0.25)), Part(web, paint("5a3b26", rough=0.7))], Hold((0, 0, 0.054), 0.062, across=ACROSS)
    v, f = _worn(body, 40)
    v = v - _outward(v, f) * (0.0007 * (1 + _humps(v, 0.024, 61)) + 0.0012 * _folds(v, 0.030, 64, 0.10))[:, None]
    seeds = np.random.default_rng(22).uniform(v.min(axis=0), v.max(axis=0), (150, 3))

    def cracks(p):
        near = cKDTree(seeds).query(p + 0.0016 * np.column_stack([_humps(p, 0.008, 65 + k, 2) for k in range(3)]), k=2)[0]
        return 0.0007 + 0.0006 * _humps(p, 0.015, 68, 2) - (near[:, 1] - near[:, 0]) / 2

    def host(p):
        return 0.012 * (_humps(p, 0.045, 70) - 0.42) + 0.010 * np.clip(-0.030 - p[:, 0], 0, 1) / 0.02

    looks = [
        Part((v, f), real("dry_ground_01", "57a398", rough=0.36, wide=0.30, coat=0.25, bump=0.5)),
        Part(_crust((v, f), cracks, lambda p, inside: np.full(len(p), 0.00012), 0.0011), real("rust_coarse_01", "3d2a1e", rough=0.6, wide=0.4)),
        Part(_crust((v, f), host, lambda p, inside: np.minimum(0.5 * inside, 0.0012) + 0.0007 * _humps(p, 0.004, 73), 0.0012), real("rock_surface", "80654d", rough=0.85, wide=0.35)),
    ]
    return model, [body], hold, looks


def sulphur():
    yellow, pale = paint("f2dc2f", rough=0.35), paint("f8ee8a", rough=0.3)
    foot = _lump(_outline(31, 0.120, 0.050), 0.040, 0.9)
    middle = faceted(moved(join(cylinder(0.034, 0.028, (0, 0, 0.0), 4, 0.040), cylinder(0.040, 0.020, (0, 0, 0.048), 4, 0.012)), (0, 0, 0.060), math.pi / 4))
    rng = np.random.default_rng(7)
    places = ((0.043, 0.010), (0.040, -0.014), (-0.044, 0.004), (-0.036, -0.018), (-0.038, 0.020))
    small = [moved(spike(0.011, 0.034, 4), (x, y, 0.034), rng.uniform(0, 3), rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5)) for x, y in places]
    model = [Part(foot, paint("8b877c", rough=0.95)), Part(middle, yellow), Part(join(*small), pale)]
    solids = [_lump(_outline(31, 0.120, 0.050), 0.040, 0.9), Box((0.028, 0.028, 0.030), (0, 0, 0.076))]
    hold = Hold((0, 0, 0.082), 0.056, across=ACROSS)

    def crystal(flat=0.9):
        """As sulphur grows: eight steep faces, and flatter ones above and below them."""
        faces = [(x, y, z) for x in (-0.0955, 0.0955) for y in (-0.0777, 0.0777) for z in (-0.0408, 0.0408, -0.1225, 0.1225)]
        far = [(0.0250 if abs(z) < 0.1 else 0.0400) * rng.uniform(0.96, 1.04) for _, _, z in faces]
        ends = [(0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0), (0, 0.0777, 0.0408), (0, -0.0777, 0.0408), (0, 0.0777, -0.0408), (0, -0.0777, -0.0408)]
        return _behind([*faces, *ends], [*far, 0.048, 0.052, 0.0282, 0.0282, *rng.uniform(0.0285, 0.0310, 4)])

    rock = _stone("namaqualand_rocks_01", foot, None, "namaqualand_rocks_02_d")
    crystals = [moved(crystal(), (0, 0, 0.074)), *(moved(scaled(crystal(), rng.uniform(0.34, 0.50)), (0.92 * x, 1.2 * y, 0.046), rng.uniform(0, 3), rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6)) for x, y in places)]
    crystals.append(_grown([moved(scaled(crystal(), 10), (0, 0, 0.35)) for _ in range(5)], rock.mesh, lambda p: p[:, 2] - 0.026, 60, (0.003, 0.012), rng, 0.4))
    v, f = _worn(moved(scaled(crystal(), 0.80), (0, 0, 0.070)), 20)
    cloud = v - _outward(v, f) * (0.004 * (1 + _humps(v, 0.018, 75)))[:, None], f
    return model, solids, hold, [rock, Part(cloud, real("worn_plaster_wall", "d6c25a", rough=0.8, wide=0.25)), Part(join(*crystals), BRIMSTONE)]


def gold_nugget():
    v, f = bumpy((0.047, 0.036, 0.042), (0, 0, 0.040), 0.16, 9, 14, 22)
    v = v.copy()
    v[:, 1] = np.clip(v[:, 1], -0.0300, 0.0300)  # worn flat on two sides
    v[:, 2] = np.maximum(v[:, 2], 0.004) - 0.004
    knobs = ((0.014, (0.038, 0.004, 0.050)), (0.012, (-0.036, -0.006, 0.054)), (0.011, (0.012, 0.004, 0.076)), (0.010, (-0.030, 0.012, 0.020)))
    model, hold = [Part(join((v, f), *(ball(r, at, 10) for r, at in knobs)), paint("ffb92e", rough=0.22, metal=0.55))], Hold((0, 0, 0.042), 0.060, across=ACROSS)
    p, faces = bumpy((0.047, 0.036, 0.042), (0, 0, 0.040), 0.16, 9, 100, 150)
    p = p / (1 + (p / (1.0, 0.0302, 1.0)) ** 10 * (0, 1, 0)) ** 0.1
    p[:, 2] = np.maximum(p[:, 2], 0.004) - 0.004
    way = p - (0, 0, 0.038)
    far = np.linalg.norm(way, axis=1)
    way /= far[:, None]
    for r, at in knobs:
        along = way @ (np.array(at) - (0, 0, 0.038))
        inside = r**2 - np.sum((np.array(at) - (0, 0, 0.038)) ** 2) + along**2
        reach = np.where((inside > 0) & (along > 0), along + np.sqrt(np.maximum(inside, 0)), 0)
        far = np.logaddexp(far / 0.0015, reach / 0.0015) * 0.0015
    p = (0, 0, 0.038) + way * far[:, None]
    deep = 0.0024 * _folds(p, 0.022, 81, 0.13) + 0.0011 * _folds(p, 0.010, 82, 0.16) + 0.010 * np.maximum(_noise(p / 0.0055, 83) - 0.66, 0) + 0.0004 * _humps(p, 0.004, 84)
    p = p - _outward(p, faces) * deep[:, None]
    p[:, 2] -= p[:, 2].min()
    dirt = _folds(p, 0.022, 81, 0.05) + 0.6 * _folds(p, 0.010, 82, 0.05) + 0.4 * _humps(p, 0.003, 85, 2) > 0.95
    worn = (deep < 0.0004) & (_humps(p, 0.012, 86) > -0.1)
    looks = _shaded((p, faces), np.where(dirt, 2, np.where(worn, 1, 0)), (real("Metal007", "d3a755", rough=0.34, wide=0.14), real("Metal048C", "e4bd70", rough=0.24, wide=0.10), real("brown_mud_dry", "4e3826", rough=0.9, wide=0.3)))
    return model, [(v, f)], hold, looks


# ---------------------------------------------------------------- crystals


def quartz():
    glass, milk = paint("e9f1f4", rough=0.06, clear=0.5), paint("cfd9de", rough=0.3)
    foot = _lump(_outline(17, 0.150, 0.046), 0.046, 0.9)
    middle = faceted(moved(spike(0.0325, 0.158), (0, 0, 0.024), math.pi / 6))
    sides = [((0.040, 0.010), 0.017, 0.088, 0.38, 0.10), ((-0.040, -0.008), 0.019, 0.098, -0.34, -0.08), ((0.058, -0.012), 0.011, 0.060, 0.75, -0.1), ((-0.060, 0.012), 0.012, 0.056, -0.72, 0.1), ((0.028, -0.022), 0.010, 0.060, 0.22, 0.28), ((-0.026, 0.022), 0.010, 0.056, -0.2, -0.3)]
    small = [faceted(moved(spike(r, long), (*at, 0.026), 0, lean, roll)) for at, r, long, lean, roll in sides]
    solids = [foot, moved(cylinder(0.030, 0.068, (0, 0, 0.092), 6), (0, 0, 0), math.pi / 6), Box((0.058, 0.014, 0.024), (0, 0, 0.060))]
    hold, rng = Hold((0, 0, 0.128), 0.0563, across=ACROSS), np.random.default_rng(18)
    rock = _stone("namaqualand_rocks_01", foot, None, "namaqualand_rocks_02_a")
    points, clouds = [], []
    for (x, y), r, long, lean, roll, turn in (((0, 0), 0.0285, 0.158, 0.0, 0.0, math.pi / 6), *((*side, rng.uniform(0, 1)) for side in sides)):
        place = (x, y, 0.024 if r > 0.02 else 0.018), turn, lean, roll
        points.append(moved(_point(r, long + (0.0 if r > 0.02 else 0.006), rng, 0.05 if r > 0.02 else 0.16), *place))
        clouds.append(moved(_flaws(r, long, rng, 5 if r > 0.02 else 3, 150 if r > 0.02 else 60, 900 if r > 0.02 else 260), *place))
    shapes = [_point(rng.uniform(0.16, 0.26), 1.0, rng) for _ in range(9)]
    points.append(_grown(shapes, rock.mesh, lambda p: p[:, 2] - 0.026, 90, (0.006, 0.026), rng, 0.30, 0.4))
    crumbs = _grown(shapes, rock.mesh, lambda p: p[:, 2] - 0.020, 260, (0.003, 0.012), rng, 0.35, 0.3)
    return [Part(foot, paint("8a7f76", rough=0.95)), Part(middle, glass), Part(join(*small), milk)], solids, hold, [rock, Part(join(*points), QUARTZ), Part(join(*clouds), FLAW), Part(crumbs, MILKY)]


def amethyst():
    """Half of a hollow stone that is full of violet crystals."""
    arch = [(0.070, 0.0), (0.076, 0.050), (0.070, 0.100), (0.052, 0.145), (0.022, 0.172), (-0.022, 0.172), (-0.052, 0.145), (-0.070, 0.100), (-0.076, 0.050), (-0.070, 0.0)]
    inner = [(x * 0.74, 0.030 + (z - 0.0) * 0.70) for x, z in arch]
    shell = faceted(upright(arch, 0.033))
    violet, deep = paint("a566f0", rough=0.12), paint("5b2a92", rough=0.4)
    hollow = moved(upright(inner, 0.0008), (0, 0.0334, 0))
    rim = [tube([(x, 0.033, z), (x2, 0.033, z2)], 0.0040, 6) for (x, z), (x2, z2) in zip(inner, inner[1:] + inner[:1])]
    rng = np.random.default_rng(12)
    spikes = []
    for _ in range(46):
        x, z = rng.uniform(-0.050, 0.050), rng.uniform(0.036, 0.130)
        if abs(x) < 0.050 * min(1.0, (0.158 - z) / 0.055):  # and none where fingers go
            spikes.append(moved(spike(rng.uniform(0.005, 0.009), rng.uniform(0.012, 0.020)), (x, 0.032, z), rng.uniform(-0.5, 0.5), 0, -math.pi / 2 + rng.uniform(-0.4, 0.4)))
    model = [Part(shell, paint("6a6a63", rough=0.95)), Part(hollow, deep), Part(join(*rim), paint("d9d2de", rough=0.3)), Part(join(*spikes), violet)]
    hold = Hold((0, 0, 0.150), 0.066, across=ACROSS)
    # Seen from the front there are rings of agate around the hollow, between the inner outline and the arch.
    a, middle = np.arange(180) * math.tau / 180, np.array([0.0, 0.080])
    ways = np.column_stack([np.cos(a), np.sin(a)])
    within, without = (_reach(np.array(line) - middle, ways, 22) for line in (inner, arch))

    def around(by, y=0.0335):
        """A line around the hollow: 0 is its edge, and 1 that of the stone."""
        far = within + (without - within) * (by + 0.07 * _humps(np.column_stack([ways, 0 * a]), 0.9, 90, 4))
        return np.column_stack([ways[:, 0] * far, np.full(len(a), y), np.maximum(middle[1] + ways[:, 1] * far, 0)])

    bands, agate = (0.0, 0.22, 0.30, 0.36, 0.50, 0.56, 0.80), ("cbbfd4", "8e93a0", "e0dad2", "6e7682", "d3cbc4", "57554f", "3e3b37")
    lines = [[around(low), around(high)] for low, high in zip(bands, bands[1:])] + [[around(0.80), around(0.95), around(0.98, 0.031), around(1.02, 0.024)]]
    face = [Part(_net(np.stack(line), True), real("Marble021", colour, rough=0.10, wide=0.25, coat=0.6)) for line, colour in zip(lines, agate)]
    s = np.linspace(0, 1, 15)[:, None, None]
    bowl = np.array([0, 0, middle[1]]) * (1 - s) + around(0.0) * s
    bowl[:, :, 1] = 0.033 - 0.045 * (1 - s[:, :, 0] ** 3)
    bed = _net(bowl, True)
    bed = bed[0] + _outward(*bed) * (0.002 * _humps(bed[0], 0.02, 95))[:, None], bed[1]
    tips = [_tip(rng) for _ in range(14)]
    points = _grown(tips, bed, lambda p: 0.026 - p[:, 1], 190, (0.010, 0.021), rng, 0.25, sunk=0.25)
    crumbs = _grown(tips, bed, lambda p: 0.0325 - p[:, 1], 500, (0.004, 0.010), rng, 0.30, sunk=0.25)
    core = _net(np.concatenate([bowl[:14] - (0, 0.003, 0), bowl[13::-1] * (1, 0, 1) - (0, 0.0265, 0)]), True)  # nobody sees it, but light bends only in what is solid for the most part
    rock = _stone("namaqualand_boulders_01", shell, hold, "namaqualand_rocks_01_b", deep=0.005, tint="5a564e")
    v, f = mesh = rock.mesh
    at = np.asarray(v)[np.asarray(f)].mean(axis=1)
    off = at[:, [0, 2]] - middle
    far = np.linalg.norm(off, axis=1)
    f = np.asarray(f)[(at[:, 1] < 0) | (far > _reach(np.array(inner) - middle, off / far[:, None], 22) + 0.004)]
    rock = Part(Skin(v, f, mesh.uv, mesh.normals) if isinstance(mesh, Skin) else (v, f), rock.colour)
    looks = [rock, *face, Part(moved(bed, (0, -0.001, 0)), real("Marble021", "a893c4", rough=0.4, wide=0.2)), Part(crumbs, real("Marble021", "a58cc6", rough=0.15, wide=0.1, coat=0.6)), Part(join(points, core), VIOLET)]
    return model, [upright(arch, 0.033)], hold, looks


# ---------------------------------------------------------------- fossils

FOSSIL = real("rock_surface", "93775a", rough=0.62, wide=0.30), real("rock_surface", "4f3d2e", rough=0.85, wide=0.30), real("rock_surface", "b59b7b", rough=0.45, wide=0.30)  # as it is, in its grooves, and where it is worn


def shell_of(radius: float, thick: float, turns: float = 2.6, steps: int = 30, sides: int = 12, ribs: float = 11.0) -> Mesh:
    """The coil of an ammonite in the x-z plane, around the origin."""
    t = np.linspace(0, turns, round(turns * steps) + 1)
    shrink = np.exp(-0.62 * t)
    wide = 0.30 * radius * shrink * (1 + 0.10 * np.cos(math.tau * ribs * t * 1.0))
    out = radius * shrink - 0.30 * radius * shrink
    line = np.column_stack([out * np.cos(math.tau * t), np.zeros(len(t)), out * np.sin(math.tau * t)])
    v, f = tube(line, wide, sides)
    return v * (1, thick / (0.30 * radius), 1), f


def _ribbed(radius: float, thick: float) -> Model:
    """The same coil as it turned to stone: with ribs that bend forward, worn here and dirty there."""
    turned_by, ribs = 3.3, 36.0
    count = ribs / 0.25 * (1 - math.exp(-0.25 * turned_by))  # inner turns have fewer ribs
    rib = np.linspace(0, count, round(7 * count) + 1)[:, None]
    t = -np.log(1 - 0.25 * rib / ribs) / 0.25
    a = np.radians(np.linspace(-158, 158, 31))[None]
    size, flank = np.exp(-0.62 * t), (1 + np.cos(a)) / 2  # 0 at the middle of the coil and 1 at its back
    place = np.stack(np.broadcast_arrays(np.cos(a) * size, np.sin(a) * size, 5 * t), axis=2).reshape(-1, 3)
    wave = (0.5 + 0.5 * np.cos(math.tau * (rib + 0.55 * flank**2))) ** 1.4
    crest = wave * np.clip(flank / 0.16, 0, 1) * (1 - 0.45 * np.clip((flank - 0.90) / 0.10, 0, 1))
    crest = crest * (0.75 + 0.35 * _humps(place, 0.5, 101).reshape(crest.shape))
    out = 1 + 0.085 * crest - 0.045 + 0.012 * _humps(place, 0.12, 104).reshape(crest.shape)
    round_ = lambda x: np.sign(x) * np.abs(x) ** 0.82
    far = radius * size * (0.70 + 0.30 * round_(np.cos(a)) * out)
    p = np.stack([far * np.cos(math.tau * t), thick * size * round_(np.sin(a)) * out, far * np.sin(math.tau * t)], axis=2)
    mouth = np.stack([p[0] * 0 + p[0].mean(axis=0) + (0, 0, 0.002), p[0].mean(axis=0) + 0.6 * (p[0] - p[0].mean(axis=0)), p[0]])
    number = np.where(crest < 0.10 + 0.12 * _humps(place, 0.3, 107).reshape(crest.shape), 1, np.where(crest > 0.62, 2, 0))
    return [*_shaded(_net(p), number.ravel(), FOSSIL), Part(_net(mouth, True), FOSSIL[1])]


def ammonite():
    body, dark = paint("c79a5e", rough=0.3), paint("6e4a2c", rough=0.6)
    coil = moved(shell_of(0.076, 0.0235, 2.8, 26, 12), (0, 0, 0.092), 0, math.radians(150))
    core = moved(cylinder(0.052, 0.0075, sides=26), (0, 0, 0.092), 0, 0, ACROSS)
    foot = [rounded_block((0.050, 0.032, 0.009), 0.005, (0, 0, 0.009)), block((0.026, 0.020, 0.006), (0, 0, 0.022))]
    plaque = block((0.020, 0.0008, 0.0050), (0, 0.0325, 0.009))
    model = [Part(coil, body), Part(core, dark), Part(join(*foot), WOOD_DARK), Part(plaque, BRASS)]
    solids = [moved(cylinder(0.074, 0.0225, sides=20), (0, 0, 0.092), 0, 0, ACROSS), Box((0.050, 0.032, 0.013), (0, 0, 0.013))]
    looks = [Part(moved(mesh, (0, 0, 0.092), 0, math.radians(150)), colour) for mesh, colour in _ribbed(0.076, 0.0235)]
    looks += [*_stand(0.050, 0.032, 0.018, "AMMONITE"), Part(block((0.026, 0.020, 0.006), (0, 0, 0.0215)), SHOWN)]
    return model, solids, Hold((0, 0, 0.140), 0.045, across=ACROSS), looks


def _creature(x: np.ndarray, s: np.ndarray):
    """How high a trilobite stands over its stone, in mm: `x` runs across it and `s` from its tail to its
    head, 112 mm long. And how deep in a furrow each place is, from 0 to 1."""
    far = np.abs(x)
    tail, head = np.clip((22 - s) / 22, 0, 1), np.clip((s - 76) / 36, 0, 1)
    back = s + 0.55 * np.maximum(far - 15, 0)  # the outer ends of its ribs point back
    ring_ = (back - 22) / 4.0
    part, body = ring_ - np.floor(ring_), (back > 22) & (s < 74)
    wide = np.where(s < 22, 25 * np.sqrt(1 - tail**2) ** 0.9, np.where(s < 76, 25 + 0.12 * (s - 22), 32 + 2.5 * (s < 200)))
    wide = np.where(s >= 76, 34 * np.sqrt(np.maximum(1 - head**2, 0)) ** 0.95, wide + np.where(body, 1.6 * (0.5 - part), 0))
    axis = np.interp(s, [2, 22, 74, 80, 98, 104], [2.5, 6.5, 10.0, 11.0, 9.0, 0.1])
    inside = wide - far
    high = 4.4 * np.maximum(1 - (far / np.maximum(wide, 0.1)) ** 2.8, 0) ** 0.7
    middle = np.sqrt(np.maximum(1 - (far / axis) ** 2, 0)) * np.clip((s - 1) / 8, 0, 1) * np.clip((105 - s) / 3, 0, 1)
    high = high + (2.4 + 1.2 * (s > 78)) * middle
    gap = np.minimum(part, 1 - part)
    furrow = np.exp(-(((far - axis) / 0.8) ** 2)) * (s < 104) * (s > 4)
    furrow = np.maximum(furrow, np.where(body, np.exp(-((gap / 0.11) ** 2)), 0))  # between the rings
    furrow = np.maximum(furrow, np.where(body & (far > axis + 1), 0.55 * np.exp(-(((part - 0.55) / 0.12) ** 2)) * np.clip((inside - 2) / 4, 0, 1), 0))
    rib = (s + 0.75 * np.maximum(far - axis, 0) - 1) / 3.8
    furrow = np.maximum(furrow, np.where((back <= 22) & (inside > 2.2), 0.6 * np.exp(-(((rib - np.round(rib)) / 0.16) ** 2)), 0))  # on its tail
    is_head = s > 75
    furrow = np.maximum(furrow, np.where(is_head, np.exp(-(((s - 79.5) / 0.8) ** 2)) * (far < axis + 1), 0))
    for at in (85.0, 90.5, 96.0):
        furrow = np.maximum(furrow, np.where(is_head & (far < axis), 0.8 * np.exp(-(((s - at + 0.35 * (axis - far)) / 0.8) ** 2)) * np.clip((far / axis - 0.35) / 0.2, 0, 1), 0))
    furrow = np.maximum(furrow, np.where(is_head, np.exp(-(((inside - 3.4) / 0.8) ** 2)), 0))  # behind its rim
    eye = np.exp(-(((far - 17.5 + 0.05 * (s - 89) ** 2) / 1.9) ** 2)) * np.clip((6.5 - np.abs(s - 89)) / 2, 0, 1)
    high = high - 1.05 * furrow + 2.3 * eye + 0.35 * np.where(body, part - 0.5, 0)
    spine = np.clip((s - 56) / 18, 0, 1)
    horn = np.where((s > 56) & (s < 78), 2.0 * spine - np.abs(far - 33.5 + 0.05 * (76 - s)), -9)  # at the corners of its head
    return np.where(inside > 0, np.maximum(high, 1.0 * np.sqrt(np.maximum(horn, 0))), np.where(horn > 0, 1.3 * np.sqrt(np.maximum(horn, 0)), -1.5)), furrow, np.maximum(inside, horn)


def trilobite():
    slab = [(0.074, 0.016), (0.080, 0.080), (0.068, 0.150), (0.030, 0.176), (-0.034, 0.172), (-0.072, 0.140), (-0.078, 0.070), (-0.070, 0.016)]
    animal = paint("c98d4c", rough=0.45)
    y = 0.0125
    head = moved(prism([(0.034 * math.cos(a), 0.026 * math.sin(a)) for a in np.linspace(-0.25, math.pi + 0.25, 12)], -0.006, 0), (0, y - 0.001, 0.112), 0, 0, ACROSS)
    middle = [ellipsoid((0.0085, 0.0065, 0.0050), (0, y, z), 6, 10) for z in np.arange(0.044, 0.112, 0.0085)]
    ribs = [ellipsoid((0.0125 * (0.75 + 0.35 * k), 0.0042, 0.0034), (s * (0.018 + 0.004 * k), y, z), 6, 10) for s in (1, -1) for z, k in zip(np.arange(0.044, 0.112, 0.0085), np.linspace(0, 1, 8))]
    eyes = [ellipsoid((0.0055, 0.0040, 0.0070), (s * 0.018, y + 0.005, 0.120), 6, 10) for s in (1, -1)]
    tail = ellipsoid((0.016, 0.005, 0.012), (0, y, 0.036), 6, 12)
    foot = [rounded_block((0.066, 0.034, 0.009), 0.005, (0, 0, 0.009)), *(block((0.066, 0.006, 0.010), (0, s * 0.019, 0.024)) for s in (1, -1))]
    model = [Part(faceted(upright(slab, 0.0125)), SLATE_PALE), Part(join(head, *middle, *ribs, tail), animal), Part(join(*eyes), DARK), Part(join(*foot), WOOD)]
    solids, hold = [upright(slab, 0.0125), Box((0.066, 0.034, 0.017), (0, 0, 0.017))], Hold((0, 0, 0.158), 0.025, across=ACROSS)
    stone = _stone("namaqualand_stones_01", model[0].mesh, hold, "namaqualand_stones_01_d", (0.0, 0.0, -ACROSS), deep=0.005, tint="8d8573")
    v = np.asarray(stone.mesh[0])
    front = v[v[:, 1] > 0.004]
    x, s = np.meshgrid(np.arange(36, -36.1, -0.62), np.arange(-1.5, 113.1, 0.62))
    high, furrow, inside = _creature(x, s)
    at = np.column_stack([x.ravel(), s.ravel() + 26]) / 1000
    away, near = cKDTree(front[:, [0, 2]]).query(at, k=8)
    weight = 1 / (away + 0.002) ** 2
    lies = np.minimum((front[near, 1] * weight).sum(axis=1) / weight.sum(axis=1), 0.0125) - 0.0004
    bent = 0.0012 * _humps(np.column_stack([at, 0 * lies]), 0.05, 111, 1)
    p = np.column_stack([at[:, 0], lies + high.ravel() / 1000 + bent + 0.00012 * _humps(np.column_stack([at, 0 * lies]), 0.002, 112), at[:, 1]])
    v, f = _net(p.reshape(*x.shape, 3))
    f = f[(inside.ravel()[f] > -0.7).any(axis=1)]
    rubbed = _humps(p, 0.016, 113)
    number = np.where(furrow.ravel() > 0.45 + 0.25 * rubbed, 1, np.where((high.ravel() > 5.2 - 1.2 * rubbed), 2, 0))
    shades = real("dark_rock", "4a3a2d", rough=0.46, wide=0.40), real("dark_rock", "211a15", rough=0.8, wide=0.40), real("dark_rock", "7a644e", rough=0.36, wide=0.40)
    looks = [stone, *_shaded((v, f), number, shades), *_stand(0.066, 0.034, 0.018, "TRILOBITE"), Part(join(*(block((0.062, 0.005, 0.008), (0, side * 0.0195, 0.0255)) for side in (1, -1))), SHOWN)]
    return model, solids, hold, looks


def fossil_egg():
    egg, spots, nest = paint("d8c4a0", rough=0.55), paint("8a5f43", rough=0.7), paint("a2694a", rough=0.95)
    middle, radii = np.array([0, 0, 0.066]), np.array([0.0355, 0.0355, 0.052])
    rng = np.random.default_rng(3)
    dots = []
    for _ in range(26):
        way = rng.normal(size=3)
        way /= np.linalg.norm(way)
        r = rng.uniform(0.0025, 0.0055)
        dots.append(moved(ellipsoid((r * 0.35, r, r * 1.3), rings=5, sides=8), middle + radii * way * 0.985, math.atan2(way[1], way[0]), -math.asin(way[2])))
    crack = [middle + radii * 1.004 * np.array([math.cos(u) * math.cos(a), math.cos(u) * math.sin(a), math.sin(u)]) for a, u in ((1.15, 0.95), (1.30, 0.72), (1.12, 0.52), (1.42, 0.36), (1.25, 0.12), (1.52, -0.05))]
    bowl = [ellipsoid((0.015, 0.019, 0.012), (0.036 * math.cos(a), 0.036 * math.sin(a), 0.012), 6, 9) for a in np.arange(9) * math.tau / 9]
    model = [Part(ellipsoid(radii, middle, 16, 26), egg), Part(join(*dots), spots), Part(tube(crack, 0.0011, 5), DARK), Part(join(cylinder(0.044, 0.005, (0, 0, 0.005), 20), *bowl), nest)]
    solids = [ellipsoid(radii, middle, 10, 16), cylinder(0.050, 0.012, (0, 0, 0.012), 16)]
    # Its shell has burst into many plates. Some have sunk in or are gone, and between them there is sand.
    ways, f = _globe(54)
    bent = ways + 0.05 * np.column_stack([_humps(ways, 0.35, 120 + k) for k in range(3)])
    seeds = _globe(5)[0]
    seeds = seeds[rng.permutation(len(seeds))[:95]] + rng.normal(0, 0.12, (95, 3))
    away, cell = cKDTree(seeds / np.linalg.norm(seeds, axis=1, keepdims=True)).query(bent, k=2)
    gap, cell = away[:, 1] - away[:, 0], cell[:, 0]
    lost, tilt = rng.uniform(size=95) < 0.09, rng.normal(0, 0.0028, (95, 3))
    open_ = gap < 0.020 + 0.014 * _humps(ways, 0.3, 123)
    grain = 0.00022 * _humps(ways * (1, 1, 0.45), 0.055, 126, 2)
    high = np.where(lost[cell], -0.0017 + 0.0008 * _humps(ways, 0.1, 129), np.where(open_, -0.0012, rng.uniform(-0.0004, 0.0003, 95)[cell] + ((ways - seeds[cell]) * tilt[cell]).sum(axis=1) + grain))
    p = middle + ways * radii + ways / radii / np.linalg.norm(ways / radii, axis=1, keepdims=True) * high[:, None]
    shade = np.where(lost[cell] | open_, 2, (rng.uniform(size=95)[cell] + 0.25 * _humps(ways, 0.4, 132) > 0.72).astype(int))
    shell = real("rock_surface", "655a4f", rough=0.60, wide=0.35), real("rock_surface", "7b6c5b", rough=0.55, wide=0.35), real("red_sand", "96704f", rough=0.95, wide=0.45)
    sand = _stone("namaqualand_rocks_01", cylinder(0.050, 0.0125, (0, 0, 0.0125), 16, 0.044), None, "namaqualand_rocks_02_b", deep=0.006, tint="a07a58")
    chips = _grown([_hull(np.column_stack([rng.uniform(-0.5, 0.5, (7, 2)), rng.choice((0.0, 0.10), 7)])) for _ in range(6)], sand.mesh, lambda q: q[:, 2] - 0.018, 9, (0.004, 0.011), rng, 0.2, sunk=-0.02)
    return model, solids, Hold((0, 0, 0.070), 0.071), [*_shaded((p, f), shade, shell), sand, Part(chips, shell[0])]


def _fly() -> Model:
    """A gnat that looks along +x, in mm, with its back up."""
    s = np.linspace(0, 1, 37)
    belly = np.column_stack([-2.6 - 9.4 * s, 0 * s, 0.4 - 1.6 * s**1.6])
    rings = np.interp(s, [0, 0.12, 0.35, 0.7, 0.92, 1], [1.3, 2.3, 2.6, 2.0, 1.0, 0.2]) * (1 - 0.13 * np.exp(-(((6 * s) % 1 - 0.5) / 0.13) ** 2))
    body = [ellipsoid((3.5, 2.6, 2.9), (0, 0, 0.6), 12, 18), tube(belly, rings, 16), ellipsoid((1.5, 1.7, 1.6), (4.1, 0, 0.0), 10, 14), tube([(4.9, 0, -1.0), (5.4, 0, -2.2), (5.2, 0, -3.2)], [0.35, 0.22, 0.12], 7)]
    eyes = [ellipsoid((1.35, 1.0, 1.55), (4.4, side * 1.15, 0.45), 10, 14) for side in (1, -1)]
    legs = []
    for side in (1, -1):
        legs.append(tube([(5.2, side * 0.4, 0.9), (6.4, side * 0.9, 1.6), (8.4, side * 1.9, 1.2)], [0.22, 0.17, 0.07], 6))
        for x, to in ((1.8, 4.6), (0.2, 0.8), (-1.5, -5.2)):
            hip, knee, heel = (x, side * 1.5, -1.6), (x + 0.45 * to, side * 5.0, 0.7), (x + 0.9 * to, side * 7.4, -4.0)
            legs.append(tube([hip, knee, heel, (x + 1.25 * to, side * 9.0, -5.2), (x + 1.4 * to, side * 10.2, -5.0)], [0.46, 0.36, 0.22, 0.14, 0.09], 7))
    wings, veins = [], []
    for side in (1, -1):
        u = np.linspace(0, 1, 15)
        lead, trail = 1.3 * np.sin(math.pi * np.minimum(u * 1.15, 1)) ** 0.7, -3.4 * np.sin(math.pi * u**0.75) ** 0.8
        rows = [np.column_stack([-12.5 * u, lead * (1 - k) + trail * k, 0.35 * np.sin(3 * u + 4 * k)]) for k in np.linspace(0, 1, 6)]
        place = {"offset": (0.2, side * 1.6, 2.9), "yaw": -side * 0.42, "lean": -0.16, "roll": -side * 0.25}
        flip = (1, -side, 1)
        wings.append(moved(scaled(_net(np.stack(rows)), flip), **place))
        for k in (0, 1, 2, 3, 5):
            veins.append(moved(scaled(tube(rows[k][:15 - k], np.linspace(0.13, 0.05, 15 - k), 5), flip), **place))
    return [Part(join(*body), real("Leather026", "2a1c12", rough=0.4, wide=0.03)), Part(join(*eyes), paint("4a1c12", rough=0.2, coat=0.6)), Part(join(*legs, *veins), paint("22160e", rough=0.45)), Part(join(*wings), paint("cbb48c", rough=0.25, clear=0.72, glow=0.01))]


def amber():
    honey = paint("f29a1c", rough=0.05, clear=0.55)
    stone = rounded_block((0.038, 0.027, 0.036), 0.020, (0, 0, 0.053), 5)
    fly = [ellipsoid((0.0115, 0.0060, 0.0060), (-0.004, 0, 0.054), 8, 12), ellipsoid((0.0058, 0.0058, 0.0055), (0.0115, 0, 0.056), 8, 10)]
    legs = [tube([(x, s * 0.004, 0.050), (x + 0.002, s * 0.012, 0.051), (x + 0.004, s * 0.015, 0.042)], 0.0008, 5) for x in (-0.008, 0.0, 0.007) for s in (1, -1)]
    wings = [moved(ellipsoid((0.0125, 0.0050, 0.0008), rings=5, sides=10), (-0.012, s * 0.008, 0.062), s * 0.45) for s in (1, -1)]
    foot = [rounded_block((0.044, 0.032, 0.007), 0.005, (0, 0, 0.007)), cylinder(0.024, 0.0035, (0, 0, 0.0165), 20)]
    model = [Part(join(*fly, *legs), DARK), Part(join(*wings), paint("ece6d8", rough=0.4)), Part(join(*foot), WOOD_DARK), Part(stone, honey)]
    solids, hold = [Box((0.036, 0.0268, 0.034), (0, 0, 0.053)), Box((0.044, 0.032, 0.010), (0, 0, 0.010))], Hold((0, 0, 0.058), 0.054, across=ACROSS)
    rng = np.random.default_rng(9)
    v, f = _worn(stone, 40, 9.0)
    v = v - _outward(v, f) * (0.0008 * (1 + _humps(v, 0.030, 141, 2)))[:, None]
    inside = lambda count, by=0.8: _middle(stone) + rng.uniform(-by, by, (count, 3)) * (0.031, 0.020, 0.029)
    bubbles = [moved(scaled(_globe(4), 0.0002 + 0.0010 * rng.uniform() ** 3), at) for at in inside(34)]
    crumbs = [moved(scaled(_grain(rng), rng.uniform(0.0004, 0.0018)), at) for at in inside(60)]
    a = np.arange(28) * math.tau / 28
    flakes = []  # small round cracks, that glitter
    for at in inside(7, 0.75):
        r = rng.uniform(0.002, 0.0055) * (1 + 0.12 * rng.normal(size=28))
        flakes.append(moved(_net(np.stack([np.column_stack([by * r * np.cos(a), by * r * np.sin(a), 0.00035 * rng.normal(size=28) * by]) for by in (0.0, 0.35, 0.7, 1.0)]), True), at, *rng.uniform(-1.2, 1.2, 3)))
    looks = [Part(moved(scaled(p.mesh, 0.00105), (0.003, 0.002, 0.055), 0.25, -0.18, -0.85), p.colour) for p in _fly()]
    looks += [Part(join(*bubbles), paint("ffe2a8", rough=0.05, metal=0.8)), Part(join(*crumbs), paint("2c1a0c", rough=0.8)), Part(faceted(join(*flakes)), paint("ffce7e", rough=0.15, metal=0.9, clear=0.45, glow=0.01))]
    disc = _lathe([(0, 0.012), (0.024, 0.012), (0.0245, 0.0135), (0.0235, 0.0155), (0.0225, 0.0190), (0.021, 0.0200), (0, 0.0200)], 72)
    return model, solids, hold, [*looks, *_stand(0.044, 0.032, 0.014, "AMBER", 0.0036), Part(disc, PLATE), Part((v, f), HONEY)]


# ---------------------------------------------------------------- what people left

FORGED = real("Rust004", "3f3029", rough=0.72, metal=0.35, wide=0.25), real("rust_coarse_01", "6d4227", rough=0.85, wide=0.35), real("Metal063", "7d7a76", rough=0.42, wide=0.15)  # iron: with its old skin, rusty, and worn bright


def gold_pan():
    """It stands on its edge in a wooden stand and shows what was found in it."""
    iron, sand = paint("5b5f63", rough=0.4, metal=0.45), paint("9a7a4e", rough=0.95)
    lean = math.radians(-80)
    rim, deep = 0.098, 0.024
    dish = turned([(0.0, 0.0), (0.054, 0.0), (0.077, deep - 0.002), (rim, deep), (rim, deep + 0.006), (0.075, deep + 0.004), (0.053, 0.004), (0.0, 0.004)], 36)
    grit = ellipsoid((0.050, 0.050, 0.0065), (0, 0, 0.004), 6, 20)
    rng = np.random.default_rng(6)
    flakes = [ellipsoid((r, r * 0.8, r * 0.5), (0.040 * math.sqrt(u) * math.cos(a), 0.040 * math.sqrt(u) * math.sin(a), 0.0095), 5, 7) for u, a, r in zip(rng.uniform(0, 1, 15), rng.uniform(0, math.tau, 15), rng.uniform(0.003, 0.007, 15))]

    def up(mesh):
        return moved(mesh, (-0.012, 0, 0.106), 0, -lean)

    feet = [block((0.046, 0.007, 0.006), (0.004, s * 0.044, 0.006)) for s in (1, -1)]
    posts = [moved(block((0.005, 0.007, 0.036)), (-0.030, s * 0.044, 0.046), 0, math.radians(-10)) for s in (1, -1)]
    stops = [block((0.005, 0.007, 0.008), (0.032, s * 0.044, 0.018)) for s in (1, -1)]
    bar = block((0.005, 0.051, 0.005), (-0.036, 0, 0.012))
    model = [Part(up(dish), iron), Part(up(grit), sand), Part(join(*(up(m) for m in flakes)), GOLD), Part(join(*feet, *posts, *stops, bar), WOOD)]
    solids = [up(cylinder(rim, 0.0045, (0, 0, deep + 0.002), 24)), up(cylinder(0.055, 0.011, (0, 0, 0.011), 18, 0.077)), Box((0.046, 0.051, 0.006), (0.004, 0, 0.006)), Box((0.006, 0.051, 0.030), (-0.034, 0, 0.040))]
    top = up((np.array([[-(rim - 0.007), 0, deep + 0.002]]), np.zeros((0, 3))))[0][0]
    # A sheet of steel, drawn into shape, dented, and rolled around a wire at its edge
    line = [*((r, 0.0) for r in np.linspace(0, 0.050, 15)), (0.0545, 0.0012), *((0.0545 + 0.036 * u, 0.0012 + 0.0225 * u**1.12) for u in np.linspace(0.06, 1, 26)[:-1])]
    wire = [(0.0945 + 0.0038 * math.cos(a), 0.0262 + 0.0038 * math.sin(a)) for a in np.radians(np.linspace(-150, 172, 15))]
    a = np.arange(132) * math.tau / 132

    def sheet(points, by=0.0):
        r, z = np.array(points).T[..., None]
        flat = np.stack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a), 0 * r), axis=2)
        lift = 0.0011 * _humps(flat.reshape(-1, 3), 0.05, 151).reshape(flat.shape[:2]) * np.clip(1.6 - r / 0.06, 0.15, 1)
        steps = (r - 0.060) / 0.0052  # four steps on one side, which hold the gold back
        saw = np.where((steps > 0) & (steps < 4), steps - np.floor(steps), 0) * np.clip(1.3 - np.abs((a - 4.4) / 0.62), 0, 1) ** 0.4
        return flat + np.stack([0 * lift, 0 * lift, z + lift + by + 0.0019 * saw], axis=2)

    outside, inside = sheet(line), sheet(line[::-1], 0.0011)
    edge = sheet(wire)
    pan = _net(np.concatenate([outside, edge, inside]), True)
    floor = _net(inside[::-1] * 1.0, True)

    def pocket(p):  # wet black sand has slid into the lowest corner
        return 0.0065 - 0.55 * np.maximum(np.abs(np.hypot(p[:, 0], p[:, 1]) - 0.053) - 0.004, 0) - 0.30 * np.maximum(0.052 - p[:, 0], 0) + 0.0016 * _humps(p, 0.014, 154)

    def patina(p):
        return _humps(p, 0.040, 157, 4) + 0.5 * _folds(p, 0.03, 161, 0.2)

    heap = _crust(floor, pocket, lambda p, within: np.minimum(within, 0.0075) + 0.0005 * _humps(p, 0.0022, 163, 2), 0.0014)
    pebbles = [_grown([_worn(_grain(rng), 5, 5.0) for _ in range(6)], heap, lambda p: p[:, 0] - 0.030, 26, (0.0022, 0.0085), rng, sunk=-0.25) for _ in range(3)]
    gold = _grown([_grain(rng) for _ in range(9)] + [scaled(_worn(_grain(rng), 5, 6.0), (1, 1, 0.5)) for _ in range(5)], heap, lambda p: p[:, 0] - 0.034, 46, (0.0014, 0.0068), rng, sunk=-0.25)
    looks = _shaded(pan, patchy(patina(pan[0]), 0.42), (real("Metal038", "6d6a66", rough=0.36, wide=0.30), real("Rust004", "52301e", rough=0.8, wide=0.25)))
    looks += [Part(heap, real("sandy_gravel", "3b3530", rough=0.55, wide=0.30)), Part(gold, NATIVE_GOLD), *(Part(m, real("rock_surface", c, rough=0.6, wide=0.2)) for m, c in zip(pebbles, ("8f8577", "5d4a3b", "b7ab98")))]
    pins = [moved(_lathe([(0, 0), (0.0016, 0), (0.0014, 0.0005), (0, 0.0008)], 12), (x, side * 0.051, z), 0, 0, -side * ACROSS) for side in (1, -1) for x, z in ((-0.028, 0.006), (0.032, 0.012))]
    wood = real("rough_wood", "7a5d41", wide=0.35)
    looks = [Part(up(mesh), colour) for mesh, colour in looks] + [Part(join(*feet, *posts, *stops, bar), wood), Part(join(*pins), FORGED[0])]
    return model, solids, Hold((float(top[0]), 0, float(top[2])), 0.013, across=0.0), looks


def lantern():
    tin = paint("8c3f2b", rough=0.5, metal=0.2)
    tank = full([(0.044, 0.0), (0.050, 0.008), (0.050, 0.030), (0.034, 0.042), (0.024, 0.052)], curved=False, sides=26)
    cap = full([(0.036, 0.142), (0.038, 0.150), (0.022, 0.166), (0.020, 0.180), (0.024, 0.183), (0.008, 0.190)], curved=False, sides=26)
    glass = turned([(0.022, 0.052), (0.037, 0.080), (0.038, 0.108), (0.026, 0.142), (0.024, 0.142), (0.036, 0.108), (0.035, 0.080), (0.020, 0.052)], 26)
    wires = [tube([(0.047 * math.cos(a), 0.047 * math.sin(a), 0.030), (0.052 * math.cos(a), 0.052 * math.sin(a), 0.095), (0.036 * math.cos(a), 0.036 * math.sin(a), 0.150)], 0.0024, 6) for a in np.arange(4) * math.pi / 2 + math.pi / 4]
    flame = ellipsoid((0.009, 0.009, 0.020), (0, 0, 0.088), 8, 12)
    bail = tube([(-0.034, 0, 0.158), (-0.042, 0, 0.200), (-0.030, 0, 0.226), (0.030, 0, 0.226), (0.042, 0, 0.200), (0.034, 0, 0.158)], 0.0042, 8)
    grip = moved(cylinder(0.0085, 0.030, sides=14), (0, 0, 0.226), 0, ACROSS)
    model = [Part(join(tank, cap), tin), Part(join(*wires, bail), IRON), Part(flame, FLAME), Part(grip, WOOD), Part(glass, paint("ffe9c4", rough=0.05, clear=0.72))]
    solids = [*stack([(0.046, 0.0), (0.050, 0.010), (0.050, 0.150), (0.024, 0.186)], 14), Box((0.030, 0.0085, 0.0085), (0, 0, 0.226)), Box((0.005, 0.005, 0.030), (0.038, 0, 0.192)), Box((0.005, 0.005, 0.030), (-0.038, 0, 0.192))]
    hold, found, tall = Hold((0, 0, 0.226), 0.017, across=ACROSS), scan("Lantern_01", back=False), 0.90
    if not all(isinstance(p.mesh, Skin) for p in found):
        return model, solids, hold
    looks = []
    for mesh, colour in found:
        v, f = mesh
        bail = (v[:, 2] > 0.157) & (np.abs(v[:, 1]) < 0.0015) & ((np.abs(v[:, 0]) > 0.0155) | (v[:, 2] > 0.2385))
        f = f[~bail[f].all(axis=1)]  # its own bail is too high for us
        looks.append(Part(scaled(Skin(v, f, mesh.uv, mesh.normals), (0.95, 0.95, tall)), colour))
    ears = [moved(_lathe([(0, 0), (0.0042, 0), (0.0042, 0.0016), (0.0024, 0.0026), (0, 0.0030)], 16), (s * 0.0525, 0, 0.146), 0, s * ACROSS) for s in (1, -1)]
    wire = tube([(-0.0545, 0, 0.146), (-0.0550, 0, 0.165), (-0.0520, 0, 0.190), (-0.0455, 0, 0.212), (-0.0385, 0, 0.2235), (-0.0330, 0, 0.226), (0.0330, 0, 0.226), (0.0385, 0, 0.2235), (0.0455, 0, 0.212), (0.0520, 0, 0.190), (0.0550, 0, 0.165), (0.0545, 0, 0.146)], 0.0016, 10)
    wood = moved(_lathe([(0.0018, -0.031), (0.0062, -0.031), (0.0072, -0.0295), (0.0072, -0.027), (0.0064, -0.026), (0.0076, -0.020), (0.0084, -0.008), (0.0084, 0.008), (0.0076, 0.020), (0.0064, 0.026), (0.0072, 0.027), (0.0072, 0.0295), (0.0062, 0.031), (0.0018, 0.031)], 28), (0, 0, 0.226), 0, ACROSS)
    fire = _lathe([(0.0, -0.013), (0.0052, -0.009), (0.0068, -0.002), (0.0052, 0.007), (0.0024, 0.017), (0.0, 0.025)], 16)
    looks += [Part(join(*ears, wire), real("Metal007", "7d6038", rough=0.42, wide=0.12)), Part(wood, real("wood_table_worn", "4a2a16", rough=0.45, wide=0.16)), Part(moved(scaled(fire, (1.0, 0.45, 1.0)), (0, 0, 0.092)), FLAME)]
    return model, solids, hold, looks


def pickaxe():
    high = 0.0145
    handle = moved(full([(0.0115, 0.0), (0.0145, 0.012), (0.0110, 0.080), (0.0130, 0.200), (0.0125, 0.330)], sides=18), (-0.185, 0, high), 0, ACROSS)
    head = []
    for s in (1, -1):
        line = [(0.125, 0, high), (0.122, s * 0.045, high), (0.108, s * 0.095, high), (0.082, s * 0.138, high)]
        head.append(tube(line, [0.0142, 0.0135, 0.0095, 0.0022], 8))
    eye = rounded_block((0.021, 0.022, 0.0143), 0.006, (0.125, 0, high))
    tape = [moved(cylinder(0.0140, 0.006, sides=16), (x, 0, high), 0, ACROSS) for x in (-0.165, -0.145)]
    model = [Part(handle, WOOD), Part(join(*head, eye), STEEL), Part(join(*tape), RED)]
    solids = [Box((0.160, 0.0125, 0.0120), (-0.025, 0, high)), Box((0.018, 0.050, 0.0140), (0.122, 0, high)), *(moved(block((0.012, 0.045, 0.009)), (0.100, s * 0.093, high), s * 0.42) for s in (1, -1))]
    hold, (part, *_) = Hold((0.045, 0, high), 0.025, across=ACROSS), scan("picke_dirty_01", back=False)
    if not isinstance(part.mesh, Skin):
        return model, solids, hold
    # The scanned one lies down, its handle shorter for its head than it was. Its middle is where the handle is.
    v, f = part.mesh
    x, y, z = v.T
    on_head = np.clip((z - 0.90) / 0.08, 0, 1)
    x, y = x - np.interp(z, [0, 0.95, 1.05], [0.010, 0.012, 0.0]), y - np.interp(z, [0, 0.95, 1.05], [-0.017, -0.001, 0.0])
    along = np.interp(z, [0.0, 0.93, 1.12], [-0.185, 0.062, 0.147]) - 0.030 * (x / 0.275) ** 2 * (np.abs(x) > 0.05)
    across, up = x * (0.40 + 0.10 * on_head), y * (0.70 - 0.29 * on_head)
    p = np.column_stack([along, across, up])
    p[:, 2] = np.maximum(p[:, 2] + high, 0)
    return model, solids, hold, [Part(Skin(p, f, part.mesh.uv, _outward(p, f)), part.colour)]


def sheriff_star():
    points = []
    for k in range(10):
        r, a = (0.047 if k % 2 == 0 else 0.0215), math.radians(90 + 36 * k)
        points.append((r * math.cos(a), 0.079 + r * math.sin(a)))
    tips = [ball(0.0068, (x, 0, z), 10) for x, z in points[::2]]
    rim = moved(ring(0.0185, 0.0016, sides=26, around=6), (0, 0.0050, 0.079), 0, 0, ACROSS)
    foot = [rounded_block((0.036, 0.027, 0.010), 0.005, (0, 0, 0.010)), block((0.030, 0.0085, 0.010), (0, 0, 0.028))]
    small = [(x * 0.30, 0.079 + (z - 0.079) * 0.30) for x, z in points]
    model = [
        Part(join(upright(points, 0.0045), *tips, rim), paint("f3c04a", rough=0.18, metal=0.55)),
        Part(join(upright(small, 0.0056)), paint("8a5b1e", rough=0.4)),
        Part(join(*foot), WOOD_DARK),
        Part(block((0.018, 0.0008, 0.0045), (0, 0.0275, 0.010)), BRASS),
    ]
    solids = [Box((0.022, 0.0055, 0.034), (0, 0, 0.072)), Box((0.040, 0.0055, 0.010), (0, 0, 0.092)), Box((0.036, 0.027, 0.019), (0, 0, 0.019))]
    # Struck from sheet brass: rays from the middle to the edge, and how high each place stands
    line = np.array(points) - (0, 0.079)
    edge = np.concatenate([a + (b - a) * np.linspace(0, 1, 14)[:-1, None] for a, b in zip(line, np.roll(line, -1, axis=0))])
    s = np.concatenate([[0], np.linspace(0.06, 0.80, 26), np.linspace(0.82, 1, 14)])[:, None, None]
    flat = (edge[None] * s).reshape(-1, 2)
    a, way = line, np.roll(line, -1, axis=0) - line
    along = np.clip(np.einsum("nkj,kj->nk", flat[:, None] - a, way) / (way**2).sum(axis=1), 0, 1)
    near = np.linalg.norm(flat[:, None] - a - along[..., None] * way, axis=2).min(axis=1)
    out = np.linalg.norm(flat, axis=1)
    rise = np.clip(near / 0.0020, 0, 1)
    face = 0.0016 + 0.0028 * np.sqrt(1 - (1 - rise) ** 2) - 0.0007 * np.exp(-(((near - 0.0033) / 0.0004) ** 2))
    disc = np.clip((0.0205 - out) / 0.0006, 0, 1)
    face = face * (1 - disc) + disc * (0.0048 + 0.0008 * np.exp(-(((out - 0.0193) / 0.0008) ** 2)) - 0.0005 * np.exp(-(((out - 0.0092) / 0.0004) ** 2)))
    face = face + 0.00010 * _humps(np.column_stack([flat, 0 * out]), 0.012, 171)
    shape = (len(s), len(edge), 3)
    front = _net(np.column_stack([flat[:, 0], face, flat[:, 1] + 0.079]).reshape(shape), True)
    back = _net(np.column_stack([flat[:, 0], np.minimum(-0.0016 - 0.0026 * rise, 0), flat[:, 1] + 0.079]).reshape(shape)[::-1], True)
    dirty = (np.abs(near - 0.0033) < 0.0006) & (disc < 0.5) | (np.abs(out - 0.0211) < 0.0007) | (np.abs(out - 0.0092) < 0.0005)
    dirty |= _humps(np.column_stack([flat, 0 * out]), 0.010, 174) + 0.5 * np.exp(-near / 0.002) > 0.95
    star = [(0.0088 * (1 if k % 2 == 0 else 0.40) * math.sin(math.radians(36 * k)), 0.0088 * (1 if k % 2 == 0 else 0.40) * math.cos(math.radians(36 * k))) for k in range(10)]
    boss = faceted(_net(np.stack([np.array([(x * by, y, 0.079 + z * by) for x, z in star]) for by, y in ((1.0, 0.0042), (0.97, 0.0052), (0.001, 0.0074))])[::-1], True))
    a = [math.radians(90 + 72 * k) for k in range(5)]
    balls = [ellipsoid((0.0050, 0.0042, 0.0050), (0.0468 * math.cos(t), 0.0003, 0.079 + 0.0468 * math.sin(t)), 14, 20) for t in a]
    words = []
    for text, start, sign in (("DEPUTY", 90, 1), ("SHERIFF", 270, -1)):
        long = 0.0
        for k, letter in enumerate(text):
            turn = math.radians(start + sign * 21.5 * ((len(text) - 1) / 2 - k))
            lies = writing(letter, 0.0056, (0, 0, -0.0028))
            r = 0.0148
            words.append(moved(lies, (r * math.cos(turn), 0.0052, 0.079 + r * math.sin(turn)), 0, -(turn - math.radians(start))))
    metal = real("Metal007", "c39a50", rough=0.27, wide=0.10), real("Metal007", "4a3518", rough=0.55, wide=0.10)
    looks = [*_shaded(front, dirty.astype(int), metal), Part(join(back, boss, *balls), metal[0]), Part(join(*words), INK), *_stand(0.036, 0.027, 0.020, "LAWMAN", 0.0045), Part(block((0.030, 0.0085, 0.009), (0, 0, 0.0285)), SHOWN)]
    return model, solids, Hold((0, 0, 0.082), 0.0112, across=ACROSS), looks


def moonshine_jug():
    clay, brown = paint("d9c39a", rough=0.35), paint("6b3a1f", rough=0.25)
    low = [(0.052, 0.0), (0.060, 0.010), (0.063, 0.060), (0.062, 0.105)]
    top = [(0.0625, 0.105), (0.056, 0.130), (0.036, 0.152), (0.0185, 0.166), (0.0170, 0.196), (0.0200, 0.200), (0.0200, 0.208)]
    ear = tube([(-0.018, 0, 0.194), (-0.044, 0, 0.194), (-0.060, 0, 0.176), (-0.058, 0, 0.148), (-0.046, 0, 0.136)], 0.0068, 10)
    cork = cylinder(0.0135, 0.011, (0, 0, 0.217), 18, 0.0155)
    words = writing("XXX", 0.034, (0, 0, 0.044), bent=0.0637)
    model = [Part(full(low), clay), Part(join(full(top), ear), brown), Part(cork, paint("b98a5a", rough=0.9)), Part(words, brown)]
    solids = [*stack([(0.054, 0.0), (0.062, 0.012), (0.062, 0.110), (0.036, 0.152), (0.0185, 0.168), (0.0185, 0.226)]), Box((0.020, 0.007, 0.030), (-0.044, 0, 0.166))]
    # Thrown on a wheel, so that rings are left and nothing is quite round, then dipped into brown slip
    out = np.array([(0.0500, 0.0), (0.0545, 0.0008), (0.0558, 0.0030), (0.0600, 0.0110), (0.0622, 0.030), (0.0632, 0.060), (0.0630, 0.090), (0.0618, 0.108), (0.0575, 0.128), (0.0480, 0.1435), (0.0355, 0.1535), (0.0245, 0.1605), (0.0190, 0.1670), (0.0176, 0.1760), (0.0174, 0.1900), (0.0180, 0.1955), (0.0202, 0.1985), (0.0208, 0.2030), (0.0200, 0.2070), (0.0180, 0.2085), (0.0150, 0.2075), (0.0140, 0.2030)])
    a = np.arange(128) * math.tau / 128

    def wall(low_at, high_at, rows, thick=0.0):
        """What of the jug lies between two heights, which may differ all around it."""
        z = low_at + (high_at - low_at) * np.linspace(0, 1, rows)[:, None] * np.ones(len(a))
        r = np.interp(z, out[:18, 1], out[:18, 0])
        for _ in range(3):
            r[1:-1] = (r[:-2] + 2 * r[1:-1] + r[2:]) / 4
        place = np.stack(np.broadcast_arrays(np.cos(a), np.sin(a), z / 0.06), axis=2).reshape(-1, 3)
        r = r + 0.00022 * np.sin(z / 0.0055 * math.tau * 0.8 + 0.5 * np.sin(a)) + 0.0006 * _humps(place, 1.1, 181, 2).reshape(r.shape) + thick
        return np.stack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a), z), axis=2)

    drips = 0.106 + 0.0028 * _humps(np.column_stack([3 * np.cos(a), 3 * np.sin(a), 0 * a]), 0.9, 184) - 0.010 * np.maximum(_noise(np.column_stack([3 * np.cos(a), 3 * np.sin(a), 0 * a]) / 0.55, 187) - 0.62, 0) / 0.2
    foot = _net(np.concatenate([wall(0.0, 0.0006, 2) * (0, 0, 1), wall(0.0, 0.0050, 8)]), True)
    body = _net(wall(0.0050, drips + 0.002, 60, 0.0003), True)
    lip = [np.column_stack([r * np.cos(a), r * np.sin(a), np.full(128, z)]) for r, z in out[17:]]
    slip = _net(np.concatenate([wall(drips, drips + 0.0006, 2, 0.0001), wall(drips + 0.0014, 0.2030, 84, 0.0009), np.stack(lip)]), True)
    line = np.array([(-0.0150, 0, 0.1890), (-0.0300, 0, 0.1935), (-0.0450, 0, 0.1920), (-0.0565, 0, 0.1810), (-0.0600, 0, 0.1660), (-0.0580, 0, 0.1500), (-0.0520, 0, 0.1360)])
    t, even = np.linspace(0, 1, len(line)), np.linspace(0, 1, 40)
    line = np.column_stack([np.interp(even, t, column) for column in line.T])
    for _ in range(12):
        line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    v, f = tube(line, np.interp(even, [0, 0.12, 0.85, 1], [0.0078, 0.0058, 0.0058, 0.0095]), 18)
    strap = v + (np.abs(v[:, 1:2]) < 0.0030) * (line[np.abs(v[:, None, ::2] - line[None, :, ::2]).sum(axis=2).argmin(axis=1)] - v) * 0.16, f  # with a groove where the thumb went
    strap = strap[0] * (1, 1.25, 1), f
    v, f = moved(writing("XXX", 0.036), (0, 0, 0.042))
    n = np.zeros_like(v)
    for _ in range(3):
        v, f, n, _ = _halved(v, f, n, None)
    v = v + 0.0011 * np.column_stack([_humps(v, 0.010, 190), 0 * v[:, 0], _humps(v, 0.010, 193)])  # by hand, with a brush
    turn = v[:, 0] / 0.0637
    r = np.interp(v[:, 2], out[:18, 1], out[:18, 0]) + 0.0013
    brushed = np.column_stack([r * np.sin(turn), r * np.cos(turn), v[:, 2]]), f
    stopper = _lathe([(0, 0.196), (0.0132, 0.196), (0.0140, 0.206), (0.0151, 0.2262), (0.0147, 0.2278), (0, 0.2282)], 40)
    stopper = stopper[0] + 0.00035 * _humps(stopper[0], 0.004, 196)[:, None] * (1, 1, 0.4), stopper[1]
    glaze = real("grey_plaster", "c3b492", rough=0.22, wide=0.55, bump=0.25, coat=0.75), real("smooth_concrete_floor", "4a2816", rough=0.20, wide=0.45, bump=0.20, coat=0.9)
    looks = [Part(foot, real("sandstone_cracks", "a88f6e", rough=0.9, wide=0.25)), Part(body, glaze[0]), Part(join(slip, strap), glaze[1]), Part(brushed, real("smooth_concrete_floor", "2b2a33", rough=0.25, wide=0.3, bump=0.2, coat=0.6)), Part(stopper, real("dirt_floor", "a07a50", rough=0.9, wide=0.22))]
    return model, solids, Hold((0, 0, 0.190), 0.037, across=ACROSS), looks


def horseshoe():
    """For luck, on a stand."""
    iron = paint("6a5a50", rough=0.45, metal=0.35)
    turns = np.radians(np.linspace(-52, 232, 17))
    line = [(0.050 * math.cos(a), 0, 0.093 + 0.056 * math.sin(a)) for a in turns]
    v, f = tube(line, 0.0135, 8)
    shoe = v * (1, 0.60, 1), f
    nails = [ball((0.0030, 0.0020, 0.0030), (0.050 * math.cos(a), s * 0.0082, 0.093 + 0.056 * math.sin(a)), 7) for a in np.radians((10, 40, 70, 110, 140, 170)) for s in (1, -1)]
    foot = [rounded_block((0.058, 0.030, 0.010), 0.005, (0, 0, 0.010)), block((0.050, 0.013, 0.016), (0, 0, 0.034))]
    model = [Part(shoe, iron), Part(join(*nails), DARK), Part(join(*foot), WOOD_DARK), Part(block((0.022, 0.0008, 0.0050), (0, 0.0305, 0.010)), BRASS)]
    solids = [Box((0.032, 0.0080, 0.0120), (0, 0, 0.149)), *(Box((0.0125, 0.0080, 0.046), (s * 0.050, 0, 0.096)) for s in (1, -1)), Box((0.058, 0.030, 0.025), (0, 0, 0.025))]
    # Forged from a flat bar: broad at the toe, narrower at the heels, with a groove for the nails in front
    a = np.radians(np.linspace(-52, 232, 170))[:, None]
    heel = np.minimum(np.degrees(a) + 52, 232 - np.degrees(a))  # degrees from the closer end
    half, thick = 0.0088 + 0.0036 * np.clip(heel / 110, 0, 1) ** 0.8, 0.0068
    groove = 0.0034 * np.clip((heel - 16) / 8, 0, 1) * np.clip((133 - heel) / 8, 0, 1)
    q = np.array([-1, -1, -0.86, -0.4, 0.02, 0.10, 0.22, 0.34, 0.42, 0.60, 0.86, 1, 1, 0.86, 0.4, -0.4, -0.86])[None] * half
    y = np.array([-0.78, 0.78, 1, 1, 1, 0, 0, 0, 1, 1, 1, 0.78, -0.78, -1, -1, -1, -1])[None] * thick
    y = np.where(np.isin(np.arange(17), (5, 6, 7))[None], thick - groove, y)
    way = np.stack(np.broadcast_arrays(np.cos(a), 0 * a, np.sin(a)), axis=2)
    p = np.array([0, 0, 0.093]) + way * (0.050, 0, 0.056) + way * q[..., None] + (0, 1, 0) * y[..., None]
    v, f = _net(np.concatenate([p[:1].mean(axis=1, keepdims=True) + 0 * p[:1], p, p[-1:].mean(axis=1, keepdims=True) + 0 * p[-1:]])[::-1, ::-1], True)
    v, f, n, _ = _halved(v, f, np.zeros_like(v), None)
    v = v + _outward(v, f) * (0.00045 * _humps(v, 0.010, 201))[:, None]
    rusty = patchy(_humps(v, 0.022, 204, 4), 0.30)
    holes, heads = [], []
    for k, t in enumerate(np.radians((12, 32, 52, 72, 108, 128, 148, 168))):
        out = 0.22 * (0.0088 + 0.0036)
        at = np.array([(0.050 + out) * math.cos(t), thick - 0.0034, 0.093 + (0.056 + out) * math.sin(t)])
        holes.append(moved(block((0.0018, 0.0004, 0.0030)), at, 0, -t))
        if k in (1, 4, 7):
            heads.append(moved(_worn(block((0.0019, 0.0022, 0.0031)), 6, 8.0), at + (0, 0.0014, 0), 0, -t + 0.1))
    looks = [*_shaded((v, f), rusty, FORGED), Part(join(*holes), INK), Part(join(*heads), FORGED[1])]
    looks += [*_stand(0.058, 0.030, 0.020, "GOOD LUCK", 0.0050), Part(block((0.050, 0.0125, 0.0155), (0, 0, 0.0342)), SHOWN)]
    return model, solids, Hold((0, 0, 0.149), 0.0165, across=ACROSS), looks


# ---------------------------------------------------------------- all of them


def _kinds() -> dict[str, Kind]:
    # All of these numbers are our own.
    table = [
        (gold_ore, "medium", (7000, 9000), 3.2, STURDY),
        (silver_ore, "medium", (4500, 6000), 3.0, STURDY),
        (copper_ore, "medium", (2500, 3500), 2.8, STURDY),
        (turquoise, "small", (3000, 4200), 2.0, NORMAL),
        (sulphur, "small", (1500, 2200), 2.2, THIN),
        (gold_nugget, "tiny", (12000, 15000), 2.6, STURDY),
        (quartz, "medium", (5000, 6500), 2.4, THIN),
        (amethyst, "medium", (8000, 10000), 2.6, DELICATE),
        (ammonite, "medium", (5000, 6500), 1.6, DELICATE),
        (trilobite, "medium", (6000, 8000), 1.8, THIN),
        (fossil_egg, "medium", (9000, 12000), 2.0, GLASS),
        (amber, "tiny", (4000, 5500), 0.6, NORMAL),
        (gold_pan, "small", (900, 1300), 0.8, STURDY),
        (lantern, "medium", (1200, 1800), 1.2, GLASS),
        (pickaxe, "medium", (700, 1000), 1.5, STURDY),
        (sheriff_star, "tiny", (1800, 2500), 0.4, STURDY),
        (moonshine_jug, "medium", (1500, 2200), 1.2, GLASS),
        (horseshoe, "small", (500, 700), 0.9, STURDY),
    ]
    kinds = {}
    for build, size, worth, mass, tough in table:
        model, solids, hold, *looks = build()
        name = build.__name__.replace("_", " ")
        kinds[name] = Kind(name, size, worth, mass, tough, hold, merged(model), tuple(solids), looks=merged(*looks))
    return kinds


KINDS = _kinds()
