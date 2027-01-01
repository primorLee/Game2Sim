"""The old travelling coach of a manor, and what stands around it in its carriage house. All of it is only seen, never felt.
The coach looks along +x, and its middle is at y = 0 here."""

from __future__ import annotations

import math
from functools import cache

import numpy as np

from haul.fine import humps, net
from haul.forms import blades, curve
from haul.furniture import _slab
from haul.hardware import put, swept
from haul.joinery import cased, curtain, cushion, edging, loft, tiled
from haul.paint import paint
from haul.places.crypt import shield
from haul.shapes import Mesh, Model, Part, block, bumpy, cylinder, ellipsoid, join, merged, moved, placed, ring, rounded_block, scaled, tube, turned, upright
from haul.stuff import real, scan

ACROSS = math.pi / 2
LACQUER, WINE = real("used_lacquer", "1b1a1d", rough=0.26, wide=1.0, coat=0.5), real("used_lacquer", "4c1820", rough=0.28, wide=1.0, coat=0.5)
GOLD, BRASS = real("Metal048C", "9c7a42", rough=0.45), real("Metal007", "9a7540", rough=0.36)
IRON, TYRE = real("Metal028", "2a2928", rough=0.6), real("rust_coarse_01", "4a3b31", rough=0.8, metal=0.4, wide=0.4)
SPOKES, BARE = real("used_lacquer", "4a1a1f", rough=0.42, wide=0.7, coat=0.25), real("wood_table_worn", "75624a", rough=0.88, wide=0.6)
HIDE, HIDE_WORN = real("Leather026", "2b2320", rough=0.55, wide=0.4), real("brown_leather", "4e3325", rough=0.55, wide=0.5)
SILK, LINING = real("crepe_satin", "7a4a45", rough=0.6, wide=0.5), real("velour_velvet", "3f1a20", rough=0.85, wide=0.6)
DARK = paint("0c0b0b", rough=1.0)
OLD_WOOD = [real("weathered_brown_planks", t, rough=0.92, wide=1.1) for t in ("6b5a45", "5d4c39", "7a684f")]
STEEL, ASH = real("Metal049A", "8d8a84", rough=0.42), real("wood_table_worn", "7d5f3f", rough=0.6, wide=0.5)
STRAW = [real("thatch_roof_angled", t, rough=0.95, wide=0.45) for t in ("8d7a50", "7c6943", "9a885f")]
STALK, TWINE = paint("a3916a", rough=0.9), real("Rope001", "6b5a3c")

# ---------------------------------------------------------------- wheels


def _swept(rings) -> Mesh:
    """A skin over rings, whichever way they run."""
    v, f = swept(rings)
    p = v - v.mean(axis=0)
    return (v, f) if np.einsum("ij,ij->", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])) > 0 else (v, f[:, ::-1])


def _axle(mesh: Mesh) -> Mesh:
    """What was turned around z, with its upper end towards +y."""
    return moved(mesh, roll=-ACROSS)


@cache
def wheel(r: float, spokes: int = 12, bare: bool = False, broken: tuple = ()) -> tuple[Part, ...]:
    """It stands upright with its middle on the origin, and shows its outer side to +y: spokes of ash between a nave with iron
    bands and felloes with an iron tyre. The numbers of the spokes that broke are in `broken`."""
    wood, trim = (BARE, None) if bare else (SPOKES, GOLD)
    rim = _axle(turned([(r - 0.060, -0.019), (r - 0.056, -0.023), (r - 0.010, -0.023), (r - 0.010, 0.023), (r - 0.056, 0.023), (r - 0.060, 0.019)], 72))
    nave = _axle(turned([(0.0, -0.072), (0.040, -0.072), (0.046, -0.050), (0.060, -0.024), (0.064, 0.0), (0.060, 0.024), (0.049, 0.046), (0.043, 0.066), (0.0, 0.066)], 32))
    woods, irons, golds, long = [rim, nave], [], [], r - 0.057 - 0.052
    line = [(0.0, 0.0), (0.0165, 0.0), (0.0180, 0.05), (0.0150, 0.16), (0.0118, 0.42), (0.0112, 0.66), (0.0128, 0.90), (0.0150, 0.985), (0.0, 1.0)]
    for k in range(spokes):
        share = 0.42 if k in broken else 1.0
        spoke = scaled(turned([(a, b * long * share) for a, b in line], 12), (0.82, 1.20, 1.0))
        woods.append(moved(moved(spoke, (0, 0.010 * (-1) ** k, 0.052)), lean=k * math.tau / spokes))
        if k in broken:  # it splintered
            woods += [moved(moved(cylinder(0.0035, 0.03, (dx, 0.010 * (-1) ** k + dy, 0.052 + long * share + 0.006), 5, 0.0005), roll=0.1 * dx), lean=k * math.tau / spokes) for dx, dy in ((0.004, 0.003), (-0.005, 0.0), (0.0, -0.005))]
    a = np.arange(spokes // 2) * math.tau / (spokes // 2) + math.pi / spokes
    irons.append(_axle(turned([(r - 0.0105, -0.0235), (r, -0.0225), (r, 0.0225), (r - 0.0105, 0.0235)], 72)))
    irons += [_axle(turned([(q, y - 0.007), (q + 0.0045, y - 0.006), (q + 0.0045, y + 0.006), (q, y + 0.007)], 32)) for q, y in ((0.0505, -0.043), (0.0505, 0.043), (0.0405, 0.063))]
    irons += [moved(moved(put(ellipsoid((0.006, 0.006, 0.003), rings=4, sides=9), (0, 0.0235, r - 0.036), (0, 1, 0)), (d, 0, 0)), lean=t) for t in a for d in (-0.022, 0.022)]
    dark = [moved(block((0.0008, 0.0236, 0.0245), (0, 0, r - 0.034)), lean=t) for t in a]  # between the felloes
    model = [Part(join(*woods), wood), Part(join(*irons), TYRE), Part(join(*dark), DARK)]
    if trim:
        golds.append(_axle(turned([(r - 0.047, 0.0228), (r - 0.0435, 0.0236), (r - 0.0435, 0.0228)], 72)))
        cap = _axle(turned([(0.0, 0.060), (0.036, 0.060), (0.037, 0.084), (0.034, 0.090), (0.022, 0.094), (0.020, 0.099), (0.0, 0.101)], 28))
        model += [Part(join(*golds), trim), Part(cap, BRASS)]
    return tuple(model)


# ---------------------------------------------------------------- the coach


def leaves(half: float, low: float, high: float, wide: float, count: int, y: float = 0.0) -> Mesh:
    """Half of a spring: strips of steel on one another, the longest from end to end, bent from one height in the middle to
    another one at its ends."""
    found, up = [], 1.0 if high > low else -1.0
    for k in range(count):
        t = np.linspace(-1, 1, 15) * (1 - 0.17 * k)
        x, z = half * t, low + (high - low) * t**2 - up * 0.0068 * k
        found.append(_swept([[(a, y - wide / 2, b - 0.003), (a, y - wide / 2, b + 0.003), (a, y + wide / 2, b + 0.003), (a, y + wide / 2, b - 0.003)] for a, b in zip(x, z)]))
    found += [_slab(-0.026, 0.026, y - wide / 2 - 0.007, y + wide / 2 + 0.007, min(low, low - up * 0.0068 * count) - 0.006, max(low, low - up * 0.0068 * count) + 0.006, 0.002)]
    return join(*found, *(moved(_axle(cylinder(0.0095, wide / 2 + 0.006, sides=14)), (s * half, y, high)) for s in (1, -1)))


def domed(outline, y: float, up: float) -> Mesh:
    """A field with that outline (x, z), which runs to the left, on something that looks along y; it swells towards its middle."""
    p = np.asarray(outline, dtype=float)
    middle, rings = p.mean(axis=0), []
    for s in (1.0, 0.985, 0.95, 0.85, 0.65, 0.40, 0.15):
        q = middle + s * (p - middle)
        rings.append(np.column_stack([q[:, 0], np.full(len(q), y + up * (1 - s**4)), q[:, 1]]))
    grid = np.stack(rings)
    v, f = net(np.concatenate([grid, grid[:, :1]], axis=1))
    n = len(p) + 1
    last = (len(rings) - 1) * n
    lid = np.column_stack([np.full(n - 1, len(v)), last + np.arange(n - 1), last + 1 + np.arange(n - 1)])
    v = np.vstack([v, [[middle[0], y + up, middle[1]]]])
    f = np.vstack([f, lid])
    a, b, c = v[f[len(f) // 2]]
    return (v, f) if np.cross(b - a, c - a)[1] > 0 else (v, f[:, ::-1])


BEAD = [(0.006, -0.003), (0.006, 0.003), (0.0035, 0.0062), (0.0, 0.0072), (-0.0035, 0.0062), (-0.006, 0.003), (-0.006, -0.003)][::-1]  # half round

REAR = [(-0.775, 1.905), (-0.812, 1.62), (-0.848, 1.36), (-0.866, 1.16), (-0.862, 1.00), (-0.815, 0.83), (-0.70, 0.705), (-0.52, 0.655)]
FRONT = [(0.30, 0.652), (0.46, 0.685), (0.590, 0.785), (0.672, 0.94), (0.710, 1.13), (0.706, 1.40), (0.684, 1.66), (0.655, 1.905)]


@cache
def outline() -> np.ndarray:
    """The body from its side: down its back, along below, and up in front."""
    return np.vstack([curve(REAR, 34), np.column_stack([np.linspace(-0.44, 0.22, 8), np.full(8, 0.650)]), curve(FRONT, 34)])


def _at(z: float, front: bool) -> float:
    """Where the back or the front of the body is at some height above its belly."""
    p = outline()
    side = p[len(p) // 2 :] if front else p[: len(p) // 2][::-1]
    keep = np.concatenate([[True], np.diff(np.maximum.accumulate(side[:, 1])) > 1e-6])
    return float(np.interp(z, side[keep, 1], side[keep, 0]))


@cache
def body(half: float = 0.50) -> tuple[Part, ...]:
    """The cabin: black lacquer with wine red fields between gilt beads, silk curtains in open windows, and its lining."""
    line = outline()
    way = np.gradient(line, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    left = np.column_stack([-way[:, 1], way[:, 0]])  # into the cabin
    across = [(-half, 0.020), (-half + 0.006, 0.006), (-half + 0.020, 0.0), (0.0, 0.0), (half - 0.020, 0.0), (half - 0.006, 0.006), (half, 0.020)]
    shell = np.stack([np.column_stack([line[:, 0] + d * left[:, 0], np.full(len(line), y), line[:, 1] + d * left[:, 1]]) for y, d in across], axis=1)
    inside = np.stack([np.column_stack([line[:, 0] + 0.030 * left[:, 0], np.full(len(line), y), line[:, 1] + 0.030 * left[:, 1]]) for y in (half - 0.02, -half + 0.02)], axis=1)
    black, red, gold, cloth, silk = [net(shell[:, ::-1])], [], [], [net(inside[:, ::-1])], []
    v, f = black[0]
    n = np.cross(v[f[40, 1]] - v[f[40, 0]], v[f[40, 2]] - v[f[40, 0]])
    if n @ (v[f[40, 0]] - (0.0, 0.0, 1.2)) < 0:  # it has to look outwards, and its lining inwards
        black[0], cloth[0] = (v, f[:, ::-1]), (cloth[0][0], cloth[0][1][:, ::-1])
    low, high, belt = 1.215, 1.800, 1.135
    posts = [(-0.31 - 0.052, -0.31 + 0.052), (0.27 - 0.048, 0.27 + 0.048)]
    windows = [(_at(1.5, False) + 0.155, posts[0][0]), (posts[0][1], posts[1][0]), (posts[1][1], _at(1.5, True) - 0.130)]

    def clip(x0, x1, z0, z1, inset, k=9):
        """A field of the side between two places along it, as far as the body goes there."""
        zs = np.linspace(z0, z1, k)
        back, front = np.array([max(x0, _at(z, False) + inset) for z in zs]), np.array([min(x1, _at(z, True) - inset) for z in zs])
        return [*zip(front, zs), *zip(back[::-1], zs[::-1])]

    def below(x0, x1, z1, inset):
        """The same down to the belly."""
        p = line + inset * left
        p = p[p[:, 1] < z1]
        p = p[np.argsort(p[:, 0])]
        xs = np.linspace(max(x0, p[0, 0]), min(x1, p[-1, 0]), 22)
        return [*zip(xs, np.interp(xs, p[:, 0], p[:, 1])), (xs[-1], z1), (xs[0], z1)]

    sides: Model = []
    y = half
    rim = line + 0.015 * left
    plates = [moved(upright([(x, z) for x, z in rim[rim[:, 1] < 1.215]], 0.008), (0, y - 0.008, 0)), moved(upright(clip(-9, 9, 1.80, 1.905, 0.015), 0.008), (0, y - 0.008, 0))]
    plates += [moved(upright(clip(-9, windows[0][0], 1.20, 1.81, 0.015), 0.008), (0, y - 0.008, 0)), moved(upright(clip(windows[2][1], 9, 1.20, 1.81, 0.015), 0.008), (0, y - 0.008, 0))]
    plates += [_slab(a, b, y - 0.016, y, 1.20, 1.81, 0.001) for a, b in posts]
    fields = [below(-9, -0.335, belt - 0.024, 0.052), below(-0.283, 0.243, belt - 0.024, 0.052), below(0.297, 9, belt - 0.024, 0.052)]
    red += [domed(q, y + 0.0005, 0.010) for q in fields]
    gold += [moved(edging(q, BEAD, closed=True), (0, y + 0.0015, 0)) for q in fields]
    for x0, x1 in windows:
        frame = [(x0, low), (x1, low), (x1, high - 0.045), (x1 - 0.013, high - 0.013), (x1 - 0.045, high), (x0 + 0.045, high), (x0 + 0.013, high - 0.013), (x0, high - 0.045)]
        gold.append(moved(edging(frame, BEAD, closed=True), (0, y + 0.001, 0)))
        corner = lambda s, x: [(x, high), (x - s * 0.045, high), (x - s * 0.013, high - 0.013), (x, high - 0.045)]
        plates += [moved(upright(corner(1, x1), 0.008), (0, y - 0.008, 0)), moved(upright(corner(-1, x0)[::-1], 0.008), (0, y - 0.008, 0))]
        half_way = (x0 + x1) / 2
        silk += [moved(curtain(x0 - 0.01, half_way + 0.012, y - 0.034, low - 0.03, high + 0.01, 6, 0.012), (0, 0, 0)), curtain(half_way - 0.012, x1 + 0.01, y - 0.036, low - 0.03, high + 0.01, 6, 0.012)]
        gold.append(moved(cylinder(0.0045, (x1 - x0) / 2 + 0.01, sides=10), (half_way, y - 0.030, high - 0.022), 0, ACROSS))
    beads = [[(_at(z, False) + 0.012, z), (_at(z, True) - 0.012, z)] for z in (belt, 1.196, 1.822)]
    gold += [moved(edging(q, BEAD), (0, y + 0.001, 0)) for q in beads]
    black += [_slab(_at(1.166, False) + 0.004, _at(1.166, True) - 0.004, y - 0.004, y + 0.006, belt + 0.008, 1.188, 0.003)]
    seams = [_slab(x - 0.0012, x + 0.0012, y, y + 0.0012, 0.665, 1.800) for x in (-0.31, 0.27)]
    handle = [moved(_axle(turned([(0.0, 0.0), (0.019, 0.0), (0.017, 0.004), (0.007, 0.008), (0.006, 0.026), (0.0, 0.028)], 18)), (0.225, y + 0.006, 1.165)), tube(curve([(0.226, y + 0.031, 1.166), (0.180, y + 0.034, 1.168), (0.135, y + 0.032, 1.160)], 9), [0.0060, 0.0050, 0.0058, 0.0062, 0.0062, 0.0060, 0.0058, 0.0062, 0.0072], 10)]
    handle += [_slab(-0.332, -0.288, y, y + 0.012, z - 0.022, z + 0.022, 0.003) for z in (0.80, 1.05, 1.70)]
    sides += [Part(join(*plates), LACQUER), Part(join(*red), WINE), Part(join(*gold), GOLD), Part(join(*silk), SILK), Part(join(*seams), DARK), Part(join(*handle), BRASS), *placed(list(shield(0.135, GOLD)), (-0.02, y + 0.004, 0.925))]
    sides.append(Part(black[1], LACQUER))
    mirrored = [Part(scaled(mesh, (1, -1, 1)), colour) for mesh, colour in sides]
    seat = [Part(cushion(0.17, half - 0.05, 0.055, (-0.62, 0, 1.02)), HIDE_WORN), Part(cushion(0.13, half - 0.05, 0.055, (0.50, 0, 1.02)), HIDE_WORN), Part(moved(cushion(half - 0.05, 0.26, 0.05), (-0.755, 0, 1.35), ACROSS, 0, ACROSS), HIDE_WORN)]
    return tuple(merged([Part(black[0], LACQUER), *sides, *mirrored, Part(cloth[0], LINING), *seat]))


@cache
def roof(half: float = 0.50) -> tuple[Part, ...]:
    """A leather lid with a moulding, and a rail of brass around it for the luggage."""
    lines = [(0.004, 1.888), (0.012, 1.892), (0.014, 1.902), (0.026, 1.908), (0.036, 1.918), (0.034, 1.930), (0.020, 1.936)]
    top = [(0.020, 1.936), (0.004, 1.946), (-0.060, 1.957), (-0.180, 1.967), (-0.330, 1.972), (-0.470, 1.974)]
    x0, x1 = -0.785, 0.665
    model = [Part(cased(x0, x1, -half, half, lines, True), LACQUER), Part(cased(x0, x1, -half, half, top, True), HIDE)]
    px, py, z = 0.055, 0.050, 2.010
    corners = [(x0 + px, -half + py), (x1 - px, -half + py), (x1 - px, half - py), (x0 + px, half - py)]
    around = []
    for k, (a, b) in enumerate(corners):
        c, d = corners[(k + 1) % 4]
        n = 5 if k % 2 == 0 else 4
        around += [(a + (c - a) * t, b + (d - b) * t) for t in np.arange(n) / n]
    posts = [moved(turned([(0.0, 0.0), (0.014, 0.0), (0.012, 0.004), (0.005, 0.009), (0.0045, 0.030), (0.0085, 0.040), (0.0045, 0.049), (0.0045, z - 1.948), (0.0, z - 1.948)], 12), (a, b, 1.948)) for a, b in around]
    rail = tube([(a, b, z) for a, b in [*around, *around[:2]]], 0.0065, 10)
    nails = [ellipsoid((0.0042, 0.0042, 0.0026), (x, s * (half + 0.027), 1.9345), 4, 8) for s in (1, -1) for x in np.linspace(x0, x1, 38)] + [ellipsoid((0.0042, 0.0042, 0.0026), (x, y, 1.9345), 4, 8) for x in (x0 - 0.027, x1 + 0.027) for y in np.linspace(-half, half, 26)]
    return tuple([*model, Part(join(rail, *posts, *nails), BRASS)])


def lamp(s: int) -> Model:
    """Of brass, on an iron arm; its candle stands at z = 0. `s` is the side of the coach."""
    a = 0.046
    square = lambda rows: loft([[(-w, -w, z), (w, -w, z), (w, w, z), (-w, w, z)] for w, z in rows])
    foot = square([(0.0, -0.052), (0.012, -0.050), (0.016, -0.040), (0.010, -0.034), (0.030, -0.022), (a + 0.004, -0.014), (a + 0.006, -0.006), (a + 0.001, 0.0), (a - 0.006, 0.0015), (0.0, 0.0015)])
    hood = square([(a - 0.006, 0.146), (a + 0.002, 0.148), (a + 0.010, 0.153), (a + 0.009, 0.160), (a - 0.004, 0.170), (0.026, 0.188), (0.022, 0.198), (0.022, 0.212), (0.029, 0.215), (0.029, 0.220), (0.010, 0.230), (0.0, 0.231)])
    bars = [block((0.0034, 0.0034, 0.073), (i * (a - 0.0034), j * (a - 0.0034), 0.073)) for i in (1, -1) for j in (1, -1)]
    socket = turned([(0.0, 0.0), (0.021, 0.0), (0.022, 0.006), (0.0165, 0.009), (0.0165, 0.016), (0.0, 0.016)], 18)
    arm = tube(curve([(-0.105, -s * 0.022, -0.075), (-0.055, -s * 0.010, -0.085), (-0.010, 0, -0.072), (0, 0, -0.045)], 14), 0.0075, 10)
    back = _slab(-a + 0.003, a - 0.003, -s * (a - 0.0025) - 0.001, -s * (a - 0.0025) + 0.001, 0.0, 0.146)  # throws the light outwards
    return [Part(join(foot, hood, *bars, socket), BRASS), Part(arm, IRON), Part(back, STEEL)]


@cache
def under() -> tuple[Part, ...]:
    """What carries the cabin: two beams, axles, springs, the turning frame, the pole, and a step below each door."""
    wood, iron, brass = [], [], []
    for s in (1, -1):
        wood.append(_swept([[(x, s * 0.36 - 0.030, z), (x, s * 0.36 - 0.030, z + h), (x, s * 0.36 + 0.030, z + h), (x, s * 0.36 + 0.030, z)] for x, z, h in ((-1.15, 0.640, 0.030), (-1.10, 0.605, 0.052), (-0.50, 0.592, 0.056), (0.40, 0.592, 0.056), (0.80, 0.600, 0.052), (1.24, 0.612, 0.046))]))
        iron += [moved(leaves(0.27, 0.530, 0.602, 0.048, 4), (-0.88, s * 0.36, 0)), moved(leaves(0.24, 0.440, 0.520, 0.044, 4), (0.98, s * 0.36, 0)), moved(leaves(0.24, 0.590, 0.520, 0.044, 3), (0.98, s * 0.36, 0))]
        iron += [tube(curve([(-1.10, s * 0.36, 0.63), (-1.165, s * 0.36, 0.60), (-1.170, s * 0.36, 0.555), (-1.150, s * 0.36, 0.60)], 12), 0.009, 8)]
        iron += [_slab(-0.15, 0.12, *sorted((s * 0.470, s * 0.575)), 0.400, 0.408, 0.003), *(tube(curve([(x, s * 0.42, 0.60), (x, s * 0.475, 0.545), (x, s * 0.480, 0.43), (x, s * 0.535, 0.398)], 12), 0.0075, 8) for x in (-0.12, 0.09))]
        iron += [_slab(-0.142, 0.112, *sorted((s * (0.487 + 0.017 * k) - 0.0035, s * (0.487 + 0.017 * k) + 0.0035)), 0.408, 0.4115) for k in range(5)]
        for x, r in ((-0.88, 0.50), (0.98, 0.40)):
            iron.append(moved(_axle(turned([(0.0, -0.09), (0.019, -0.09), (0.019, 0.05), (0.0, 0.05)], 16)), (x, s * 0.55, r)))
    for x, r in ((-0.88, 0.50), (0.98, 0.40)):
        wood.append(_slab(x - 0.034, x + 0.034, -0.500, 0.500, r - 0.022, r + 0.034, 0.010))
        iron.append(_slab(x - 0.020, x + 0.020, -0.505, 0.505, r - 0.036, r - 0.020, 0.004))
    wood += [tube(curve([(-0.88, 0, 0.485), (-0.40, 0, 0.44), (0.35, 0, 0.43), (0.98, 0, 0.445)], 16), 0.034, 12)]
    iron += [moved(ring(0.235, 0.013, sides=44, around=8), (0.98, 0, 0.600 - 0.020 * k)) for k in (0, 1)] + [cylinder(0.022, 0.10, (0.98, 0, 0.52), 16)]
    pole = tube([(0.93, 0, 0.415), (1.15, 0, 0.415), (1.40, 0, 0.412)], [0.036, 0.034, 0.029], 14)
    iron += [moved(turned([(0.0, -0.012), (0.033, -0.010), (0.033, 0.020), (0.026, 0.030), (0.0, 0.032)], 16), (1.395, 0, 0.412), 0, ACROSS), moved(ring(0.026, 0.006, sides=20, around=8), (1.36, 0, 0.372), 0, 0, ACROSS)]
    return Part(join(*wood, pole), SPOKES), Part(join(*iron), TYRE)


@cache
def box_seat() -> tuple[Part, ...]:
    """Where the coachman sat: a boot of black lacquer, a buttoned seat of worn leather with a low rail, and a board for his feet."""
    side = [(0.700, 0.800), (0.980, 0.775), (1.110, 0.820), (1.170, 0.905), (1.185, 1.010), (0.712, 1.020)]
    model = [Part(moved(upright(side, 0.395), (0, 0, 0)), LACQUER)]
    field = [(0.745, 0.840), (0.970, 0.818), (1.085, 0.856), (1.130, 0.920), (1.140, 0.975), (0.752, 0.982)]
    for s in (1, -1):
        parts = [Part(domed(field, 0.3955, 0.007), WINE), Part(moved(edging(field, BEAD, closed=True), (0, 0.3965, 0)), GOLD)]
        model += parts if s > 0 else [Part(scaled(mesh, (1, -1, 1)), colour) for mesh, colour in parts]
    nx, ny = 5, 9
    xs, ys = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(-1, 1, 85))
    edge = np.minimum((1 - np.abs(xs)) / 0.24, (1 - np.abs(ys)) / 0.11).clip(0, 1)
    tuft = np.abs(np.cos(0.5 * np.pi * (xs * (nx - 1) / 2 + ys * (ny - 1) / 2))) ** 0.5 * np.abs(np.cos(0.5 * np.pi * (xs * (nx - 1) / 2 - ys * (ny - 1) / 2))) ** 0.5
    worn = lambda i, j: 0.066 - 0.012 * np.exp(-((i / 0.5) ** 2 + ((j - 0.25) / 0.35) ** 2))  # he always sat on the same place
    z = 1.022 + worn(xs, ys) * np.sqrt(1 - (1 - edge) ** 2) + 0.016 * tuft * edge
    model.append(Part(net(np.stack([0.945 + 0.205 * xs, 0.385 * ys, z], axis=2)), HIDE_WORN))
    dips = [(i, j) for i in np.linspace(-1, 1, nx) for j in np.linspace(-1, 1, ny) if abs(i) < 0.9 and abs(j) < 0.9 and (round((i + 1) * (nx - 1) / 2) + round((j + 1) * (ny - 1) / 2)) % 2 == 1]
    model.append(Part(join(*(ellipsoid((0.0075, 0.0075, 0.0035), (0.945 + 0.205 * i, 0.385 * j, 1.0235 + worn(i, j)), 5, 10) for i, j in dips)), HIDE))
    model.append(Part(tube([(x, y, 1.024) for x, y in [(0.735, -0.385), (1.155, -0.385), (1.155, 0.385), (0.735, 0.385), (0.735, -0.385)]], 0.006, 8), HIDE))
    model.append(Part(moved(cushion(0.375, 0.085, 0.022), (0.752, 0, 1.215), ACROSS, 0, ACROSS - 0.10), HIDE_WORN))
    rails = [tube(curve([(0.745, s * 0.375, 1.02), (0.735, s * 0.385, 1.16), (0.740, s * 0.370, 1.310), (0.742, s * 0.330, 1.322)], 14), 0.0075, 8) for s in (1, -1)] + [tube([(0.742, -0.332, 1.322), (0.742, 0.332, 1.322)], 0.0075, 8)]
    rails += [tube(curve([(0.745, s * 0.390, 1.13), (0.95, s * 0.395, 1.160), (1.10, s * 0.390, 1.110), (1.135, s * 0.385, 1.02)], 16), 0.0065, 8) for s in (1, -1)]
    path = curve([(1.10, 0, 0.800), (1.20, 0, 0.765), (1.31, 0, 0.785), (1.405, 0, 0.865), (1.435, 0, 0.955)], 18)
    way = np.gradient(path, axis=0)
    up = np.column_stack([-way[:, 2], 0 * way[:, 0], way[:, 0]])
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    board = _swept([[p + (0, -0.370, 0) - 0.007 * u, p + (0, -0.370, 0) + 0.007 * u, p + (0, 0.370, 0) + 0.007 * u, p + (0, 0.370, 0) - 0.007 * u] for p, u in zip(path, up)])
    model += [Part(board, HIDE), Part(join(*rails, *(tube([p - 0.010 * u + (0, y, 0) for p, u in zip(path, up)], 0.0085, 8) for y in (-0.33, 0.0, 0.33)), tube([path[-1] + (0, -0.374, 0), path[-1] + (0, 0.374, 0)], 0.0095, 8)), IRON)]
    return tuple(model)


def coach_model() -> Model:
    """All of it, without its candles."""
    model = [*body(), *roof(), *under(), *box_seat()]
    for s in (1, -1):
        for x, r, n in ((-0.88, 0.50, 14), (0.98, 0.40, 12)):
            model += placed(list(wheel(r, n)), (x, s * 0.60, r), 0.0 if s > 0 else math.pi)
        model += placed(lamp(s), (0.78, s * 0.44, 1.250))
    return merged(model)


# ---------------------------------------------------------------- around it


def bale(half, seed: int) -> Model:
    """Old straw that two strings hold together. It lies on z = 0."""
    rng, half = np.random.default_rng([seed, 3]), np.asarray(half, dtype=float)
    body_ = rounded_block(tuple(half - 0.006), 0.05, (0, 0, half[2]), 5)
    way = rng.choice(3, 2400, p=(0.22, 0.38, 0.40))  # the side of the bale on which each straw lies
    sign, at = rng.choice([-1.0, 1.0], len(way)), rng.uniform(-1, 1, (len(way), 3)) * (half - 0.012)
    sign[way == 2] = np.abs(sign[way == 2])  # none below
    rows = np.arange(len(way))
    at[rows, way] = sign * (half[way] - 0.010)
    to = rng.normal(0, 1, at.shape) * (1.0, 0.34, 0.34)
    to[rows, way] = sign * rng.uniform(0.02, 0.30, len(way)) * np.linalg.norm(to, axis=1)
    loose = blades(at + (0, 0, half[2]), to, rng.uniform(0.03, 0.10, len(way)), rng)
    cut = len(loose[1]) // 2
    y, z = half[1] + 0.001, 2 * half[2] - 0.004
    cords = [tube([(x, -y, 0.004), (x + 0.004, -y, z), (x - 0.004, y, z), (x, y, 0.004)], 0.0032, 6) for x in (-0.46 * half[0], 0.46 * half[0])]
    return [Part(body_, STRAW[seed % 3]), Part((loose[0], loose[1][:cut]), STRAW[(seed + 1) % 3]), Part((loose[0], loose[1][cut:]), STALK), Part(join(*cords), TWINE)]


def wisps(x: float, y0: float, y1: float, count: int, seed: int) -> Part:
    """Loose straws on the floor."""
    rng = np.random.default_rng([seed, 5])
    at = np.column_stack([rng.uniform(-x, x, count), y0 + (y1 - y0) * rng.random(count) ** 1.8, rng.uniform(0.004, 0.012, count)])
    return Part(blades(at, np.column_stack([rng.normal(0, 1, (count, 2)), rng.normal(0, 0.04, count)]), rng.uniform(0.04, 0.12, count), rng, 0.0018), STALK)


def pitchfork(foot, top) -> Model:
    """Three tines of steel at its foot, on a shaft of ash."""
    foot, way = np.asarray(foot, dtype=float), np.subtract(top, foot)
    long = float(np.linalg.norm(way))
    shaft = put(turned([(0.0, 0.26), (0.0165, 0.26), (0.0155, 0.5 * long), (0.0150, 0.8 * long), (0.0165, long - 0.02), (0.0120, long), (0.0, long)], 14), foot, way)
    tines = [tube(curve([(0, 0, 0.250), (s * 0.055, 0, 0.225), (s * 0.075, 0.004, 0.16), (s * 0.072, 0.012, 0.02)] if s else [(0, 0, 0.25), (0, 0.002, 0.16), (0, 0.012, 0.015)], 16), np.interp(np.linspace(0, 1, 16), (0, 0.7, 1), (0.0060, 0.0050, 0.0015)), 8) for s in (-1, 0, 1)]
    socket = turned([(0.0, 0.235), (0.010, 0.235), (0.0135, 0.27), (0.0185, 0.33), (0.0175, 0.335), (0.0, 0.335)], 14)
    return [Part(shaft, ASH), Part(put(join(*tines, socket), foot, way), STEEL)]


def plank(wide: float, high: float, thick: float = 0.024, seed: int = 0) -> Model:
    """An old board that stands on z = 0, with split ends and the holes of its nails."""
    rng = np.random.default_rng([seed, 7])
    x, z = np.linspace(-wide / 2, wide / 2, 33), np.linspace(0, high, 24)
    worn = lambda deep: deep * (0.35 * (x / wide + 0.5) * rng.random() + 0.25 * np.repeat(rng.random(9), 4)[:33] + 0.15 * rng.random(33) + 0.6 * np.exp(-(((x - rng.uniform(-0.4, 0.4) * wide) / 0.006) ** 2)))  # sawn a little askew, splintered here and there, with a crack
    ends = high - worn(0.022), worn(0.012)
    grid = np.array([[(a, 0.0, ends[1][i] + (ends[0][i] - ends[1][i]) * b / high) for i, a in enumerate(x)] for b in z])
    warp = 0.006 * np.sin(2.2 * grid[..., 2] + seed)
    face = lambda y: grid + np.stack([0 * warp, warp + y, 0 * warp], axis=2)
    front, back = face(thick / 2), face(-thick / 2)
    rim = lambda g: np.concatenate([g[0], g[1:, -1], g[-1, -2::-1], g[-2:0:-1, 0]])
    a, b = rim(front), rim(back)
    n = len(a)
    i = np.arange(n)
    j = (i + 1) % n
    edges = np.vstack([a, b]), np.vstack([np.column_stack([i, j, n + j]), np.column_stack([i, n + j, n + i])])
    f = net(front)
    meshes = [(f[0], f[1][:, ::-1]), net(back), edges]
    holes = [moved(_axle(cylinder(0.003, 0.0006, sides=8)), (s * (wide / 2 - 0.025), thick / 2 + 0.006 * math.sin(2.2 * h + seed) + 0.0004, h)) for h in (0.06, high - 0.09) for s in (1, -1)]
    return [Part(join(*meshes), (BARE, *OLD_WOOD)[1 + seed % 3 if seed > 9 else 0]), Part(join(*holes), DARK)]


def collar() -> Model:
    """Of a draught horse, hung up: black leather over straw, with iron-bound hames. It looks along y, its top at z = 0, 0.56 m high."""
    a = np.linspace(0, math.tau, 41)[:-1]
    wide, z = 0.150 * np.sin(a) * (1 - 0.16 * np.cos(a)), -0.29 + 0.245 * np.cos(a)
    r = 0.040 + 0.014 * (1 - np.cos(a)) / 2
    middle = np.column_stack([wide, np.full(40, 0.055), z])
    pad = tube([*middle, middle[0]], [*r, r[0]], 14)
    hames = [tube(curve([(s * 0.018, 0.098, -0.010), (s * 0.120, 0.104, -0.130), (s * 0.168, 0.106, -0.330), (s * 0.060, 0.104, -0.545)], 20), 0.0105, 10) for s in (1, -1)]
    knobs = [ellipsoid((0.013, 0.013, 0.013), (s * 0.018, 0.098, -0.004), 8, 12) for s in (1, -1)] + [moved(ring(0.024, 0.0045, sides=20, around=8), (s * 0.160, 0.118, -0.30), 0.4 * s, 0, 0.2) for s in (1, -1)]
    return [Part(pad, HIDE), Part(join(*hames), SPOKES), Part(join(*knobs), BRASS)]


def horseshoe(wide: float = 0.125) -> Mesh:
    """It hangs with its ends down, and looks along y."""
    a = np.linspace(-0.62 * math.pi, 0.62 * math.pi, 24)
    r = wide / 2
    out, within = np.column_stack([r * np.sin(a), 1.10 * r * np.cos(a)]), np.column_stack([0.66 * r * np.sin(a), 0.80 * r * np.cos(a)])
    return _swept([[(p[0], 0.0, p[1]), (p[0], 0.009, p[1]), (q[0], 0.009, q[1]), (q[0], 0.0, q[1])] for p, q in zip(out, within)])


def strap(line, wide: float = 0.022, thick: float = 0.004) -> Mesh:
    """Of leather, along points, flat against what looks along y."""
    p = curve(line, 8 * len(line))
    way = np.gradient(p, axis=0)
    side = np.cross(way, (0, 1.0, 0))
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    y = np.array([0, thick / 2, 0])
    return _swept([[q - wide / 2 * s - y, q - wide / 2 * s + y, q + wide / 2 * s + y, q + wide / 2 * s - y] for q, s in zip(p, side)])


def chisel(long: float, blade: float, seed: int) -> Model:
    """Its handle up, its edge at z = 0."""
    grip = turned([(0.0, 0.52 * long), (0.0090, 0.52 * long), (0.0125, 0.60 * long), (0.0100, 0.72 * long), (0.0135, 0.90 * long), (0.0120, 0.985 * long), (0.0, long)], 14)
    steel = [_swept([[(-w, -t, z), (-w, t, z), (w, t, z), (w, -t, z)] for w, t, z in ((blade / 2, 0.0004, 0.0), (blade / 2, 0.0018, 0.012), (blade / 2, 0.0022, 0.40 * long), (0.0045, 0.0040, 0.46 * long), (0.0045, 0.0045, 0.53 * long))]), cylinder(0.0098, 0.004, (0, 0, 0.525 * long), 14)]
    return [Part(grip, ASH), Part(join(*steel), STEEL)]
