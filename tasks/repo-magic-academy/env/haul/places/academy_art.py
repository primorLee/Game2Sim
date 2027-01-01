"""What is cast, carved, sewn, grown and drawn by hand in the school of magic. All of it is only seen, never felt.

A body is a field (see haul.places.museum_goods): how far places are from its surface, below zero inside. Metres everywhere.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import Delaunay, cKDTree

from haul.cabinets import lighter
from haul.fine import folds, humps, lathe, net, outward
from haul.forms import blades, curve
from haul.paint import Paint, paint
from haul.places.museum_art import aged, carved, chipped, grime, swell
from haul.places.museum_goods import Field, chain, egg, limb, soft, without
from haul.shapes import Mesh, Model, Part, Skin, block, bounds, ellipsoid, join, moved, parted, placed, scaled, tube
from haul.stuff import real, scan, wide_of

UP = math.pi / 2
BRONZE = [real(name, c, rough=r, metal=m, wide=0.45, bump=1.2) for name, c, r, m in (("Metal007", "8f7046", 0.40, 1.0), ("Metal007", "5b4730", 0.52, 1.0), ("Metal038", "38302a", 0.64, 0.8), ("Metal038", "3c4f45", 0.80, 0.3))]  # rubbed, as it is, in its folds, and green where water stood
EYE = paint("7d3c0e", rough=0.08, coat=1.0, glow=0.06)
RIND, DULL = (real("Lava005", c, rough=0.8, glow=g, wide=0.7) for c, g in (("c2300c", 0.7), ("4e180d", 0.22)))  # lava that is about to become stone
PLATES = [real(name, c, rough=r, wide=w, bump=1.8) for name, c, r, w in (("Lava005", "151210", 0.62, 0.9), ("lichen_rock", "110f0e", 0.82, 0.8), ("Lava005", "1d1917", 0.70, 0.7))]  # and what has become it


def on_all_sides(mesh: Mesh, colour: Paint, sharp: bool = False) -> Model:
    """A smooth body with its photograph laid onto it from three sides, or one whose edges are all `sharp`."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    if sharp:
        v, f = v[f].reshape(-1, 3), np.arange(3 * len(f)).reshape(-1, 3)
        n = np.cross(v[1::3] - v[::3], v[2::3] - v[::3])
        n = np.repeat(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12), 3, axis=0)
    else:
        n = mesh.normals if isinstance(mesh, Skin) else outward(v, f)
    way, wide, found = np.abs(n[f].sum(axis=1)).argmax(axis=1), wide_of(colour), []
    for k, other in enumerate(([1, 2], [0, 2], [0, 1])):
        used, faces = np.unique(f[way == k], return_inverse=True)
        if len(used):
            found.append(Skin(v[used], faces.reshape(-1, 3), v[used][:, other] / wide, n[used]))
    return [Part(join(*found), colour._replace(lay="own"))]


def in_tones(mesh: Mesh, field, levels, paints, sharp: bool = False) -> Model:
    """A surface in several paints, the next one wherever a field of its points is higher than the next level. See `on_all_sides`."""
    model = []
    for colour, level in zip(paints, (*levels, math.inf)):
        part, mesh = parted(mesh, field(np.asarray(mesh[0], dtype=float)) - level) if level < math.inf else (mesh, None)
        if part is not None:
            model += on_all_sides(part, colour, sharp)
        if mesh is None:
            break
    return model


# ---------------------------------------------------------------- the dragon


def _scales(p: np.ndarray, size: float) -> np.ndarray:
    """Rows of scales around a neck along y, between 0 and 1 high, each a little over the next."""
    u, v = np.arctan2(p[:, 0], p[:, 2] + 0.02) * 0.165 / size, p[:, 1] / (0.72 * size)
    high = np.zeros(len(p))
    for k in (np.floor(v), np.floor(v) + 1):
        across, along = u - 0.5 * (k % 2), v - k
        high = np.maximum(high, np.clip(1.15 - 3.4 * (across - np.round(across)) ** 2 - 1.1 * along**2, 0, 1) - 0.25 * along)
    return np.clip(high, 0, 1.2)


def _dragon_field() -> Field:
    neck = chain([(0, -0.06, -0.060), (0, 0.10, -0.020), (0, 0.22, 0.020), (0, 0.33, 0.045)], [0.190, 0.182, 0.156, 0.120])
    muzzle = [*chain([(0, 0.42, 0.055), (0, 0.54, 0.036), (0, 0.655, 0.014), (0, 0.698, 0.004)], [0.094, 0.074, 0.058, 0.050]), *chain([(0.040, 0.46, 0.020), (0.038, 0.58, 0.006), (0.034, 0.688, -0.006)], [0.058, 0.049, 0.045])]
    head = soft(0.045, *neck, egg((0.120, 0.160, 0.100), (0, 0.355, 0.058)), egg((0.058, 0.095, 0.074), (0.088, 0.318, -0.024)), *muzzle)
    ridges = [
        *chain([(0.026, 0.600, 0.070), (0.060, 0.520, 0.108), (0.102, 0.445, 0.134), (0.142, 0.370, 0.138), (0.168, 0.300, 0.118)], [0.009, 0.018, 0.025, 0.022, 0.010]),  # brow
        *chain([(0.082, 0.520, 0.074), (0.112, 0.482, 0.060), (0.128, 0.432, 0.070)], [0.005, 0.010, 0.006]),
        *chain([(0.120, 0.440, 0.048), (0.138, 0.36, 0.024), (0.146, 0.27, 0.012)], [0.010, 0.019, 0.010]),
        *chain([(0, 0.40, 0.156), (0, 0.52, 0.118), (0, 0.63, 0.080)], [0.013, 0.012, 0.006]),
        *chain([(0.112, 0.350, -0.044), (0.102, 0.450, -0.046), (0.086, 0.560, -0.050), (0.064, 0.655, -0.054), (0.032, 0.708, -0.054), (0, 0.718, -0.052)], [0.012, 0.014, 0.014, 0.014, 0.014, 0.013]),  # lip
        egg((0.025, 0.032, 0.022), (0.037, 0.700, 0.038)),
        *(limb((0, y, z), (0, y - 0.055, z + 0.070), 0.020, 0.004) for y, z in ((0.32, 0.150), (0.225, 0.165), (0.13, 0.155), (0.035, 0.130))),
        egg((0.050, 0.050, 0.040), (0.078, 0.270, 0.118)),  # where a horn grows
    ]
    head = without(without(soft(0.014, head, *ridges), egg((0.026, 0.044, 0.025), (0.118, 0.468, 0.088)), 0.008), egg((0.009, 0.020, 0.010), (0.042, 0.724, 0.044), -0.5), 0.004)
    jaw = soft(0.024, *chain([(0.090, 0.300, -0.075), (0.084, 0.420, -0.137), (0.068, 0.540, -0.177), (0.047, 0.635, -0.197), (0.018, 0.678, -0.200), (0, 0.683, -0.200)], [0.040, 0.030, 0.025, 0.023, 0.022, 0.022]), egg((0.072, 0.19, 0.018), (0, 0.49, -0.178), roll=-0.22), limb((0, 0.630, -0.206), (0, 0.655, -0.258), 0.017, 0.004))
    whole = without(soft(0.018, head, jaw), egg((0.074, 0.230, 0.043), (0, 0.585, -0.108), roll=-0.16), 0.012)

    def far(points):
        p = points.copy()
        p[:, 0] = np.abs(p[:, 0])
        d = whole(p)
        near = np.abs(d) < 0.03
        q = p[near]
        back = 1 - swell(q[:, 1], 0.30, 0.44)
        snarl = swell(q[:, 1], 0.50, 0.56) * (1 - swell(q[:, 1], 0.655, 0.69)) * swell(q[:, 2], 0.012, 0.045)
        d[near] -= 0.0055 * _scales(q, 0.036) * back + 0.0016 * _scales(q + (0, 0.01, 0), 0.019) * (1 - back) * swell(q[:, 2], -0.03, 0.02) * (1 - snarl)
        d[near] -= 0.0035 * snarl * np.cos(math.tau * (q[:, 1] + 0.35 * q[:, 0]) / 0.030)
        d[near] += 0.0012 * humps(points[near], 0.045, 3)
        return d

    return far


def _claw(at, way, long: float, thick: float) -> Mesh:
    """A tooth or a claw: round, bent a little, and with a sharp end."""
    at, way = np.asarray(at, dtype=float), np.asarray(way, dtype=float) / np.linalg.norm(way)
    t = np.linspace(-0.15, 1, 8)
    line = at + long * t[:, None] * way + 0.16 * long * np.clip(t, 0, 1)[:, None] ** 2 * (0, -1.0, 0)
    return tube(line, thick * np.interp(t, (-0.15, 0.15, 0.5, 0.8, 1.0), (1.0, 1.0, 0.72, 0.38, 0.05)), 12)


@cache
def dragon() -> tuple[Part, ...]:
    """The head of a dragon as a spout: cast in bronze, with its mouth open, and out of a wall at y = 0. Its middle is at z = 0."""
    field = _dragon_field()
    body = carved(field, (-0.21, -0.03, -0.29), (0.21, 0.76, 0.26), 0.0075, 1, 0.40, wide=0.45)
    model = aged(body, grime(field, 5, 0.16, 0.022, 0.05), BRONZE, (-0.06, 0.16, 0.46))
    lip, low = np.array([(0.35, 0.102, -0.050), (0.45, 0.096, -0.052), (0.56, 0.080, -0.056), (0.655, 0.058, -0.060), (0.708, 0.026, -0.060)]), np.array([(0.42, 0.082, -0.112), (0.54, 0.068, -0.156), (0.635, 0.047, -0.178), (0.678, 0.018, -0.182)])
    teeth, horns, fins = [], [], []
    for s in (1, -1):
        for y, long in ((0.425, 0.014), (0.460, 0.018), (0.496, 0.020), (0.532, 0.023), (0.568, 0.025), (0.603, 0.026), (0.646, 0.050), (0.684, 0.028), (0.706, 0.022)):
            x, z = (np.interp(y, lip[:, 0], lip[:, k]) for k in (1, 2))
            teeth.append(_claw((s * x, y, z), (0.10 * s, 0.10, -1), long, 0.17 * long + 0.0035))
        for y, long in ((0.47, 0.015), (0.51, 0.018), (0.55, 0.020), (0.59, 0.022), (0.632, 0.038)):
            x, z = (np.interp(y, low[:, 0], low[:, k]) for k in (1, 2))
            teeth.append(_claw((s * x, y, z), (0.18 * s, 0.05, 1), long, 0.17 * long + 0.0035))
        for line, thick in (([(0.074, 0.285, 0.110), (0.118, 0.195, 0.205), (0.176, 0.130, 0.300), (0.228, 0.105, 0.400), (0.258, 0.128, 0.492), (0.264, 0.180, 0.560)], 0.040), ([(0.112, 0.300, 0.070), (0.170, 0.225, 0.110), (0.225, 0.170, 0.165), (0.262, 0.150, 0.225)], 0.021)):
            p = curve(line, 90) * (s, 1, 1)
            t = np.linspace(0, 1, 90)
            rings = 1 + 0.055 * (1 - t) * np.abs(np.sin(26 * t**0.8 * math.pi)) ** 0.5
            horns.append(tube(p, thick * (1 - t**1.7) ** 0.8 * rings + 0.0008, 22))
        tips = [np.array([(0.120, 0.290, z0), (0.195, 0.215, z1), (x2, 0.170, z2)]) for z0, z1, x2, z2 in ((0.030, 0.052, 0.292, 0.088), (-0.008, -0.006, 0.312, 0.004), (-0.045, -0.062, 0.296, -0.080), (-0.080, -0.112, 0.250, -0.150))]
        for tip in tips:
            fins.append(tube(curve(tip * (s, 1, 1), 16), 0.0105 * np.linspace(1, 0.12, 16) ** 0.8, 10))
        t = np.linspace(0, 1, 16)[:, None]
        for a, b in zip(tips, tips[1:]):  # a skin between them, drawn in between their tips
            one, other = curve(a, 16), curve(b, 16)
            grid = np.stack([one + (other - one) * u - 0.30 * (4 * u * (1 - u)) * t**2.5 * ((one + other) / 2 - (0.12, 0.29, -0.02)) + 0.010 * math.sin(math.pi * u) * np.array([0, 1, 0]) for u in np.linspace(0, 1, 9)])
            for back in (0.0, 0.0022):
                fins.append(net((grid - (0, back, 0)) * (s, 1, 1)))
                fins.append((fins[-1][0], fins[-1][1][:, ::-1]))
    eyes, pupils = [], []
    for s in (1, -1):
        at, way = np.array([s * 0.0965, 0.466, 0.0875]), np.array([s * 0.80, 0.55, 0.20])
        eyes.append(ellipsoid((0.0225, 0.0225, 0.0215), at, 12, 20))
        pupils.append(moved(ellipsoid((0.0030, 0.0022, 0.0135), rings=8, sides=10), at + 0.0212 * way / np.linalg.norm(way), -s * 0.97))
    return tuple([*model, *on_all_sides(join(*teeth), BRONZE[0]), *on_all_sides(join(*horns), BRONZE[1]), *on_all_sides(join(*fins), BRONZE[2]), Part(join(*eyes), EYE), Part(join(*pupils), paint("0d0805", rough=0.2))])


@cache
def roundel(radius: float, stone: Paint, metal: Paint) -> tuple[Part, ...]:
    """A disc of eight stones on a wall at y = 0, with a moulded rim, a row of beads and iron bolts."""
    line = np.array([(1.0, -0.03), (1.0, 0.034), (0.990, 0.052), (0.965, 0.066), (0.935, 0.070), (0.905, 0.066), (0.888, 0.056), (0.878, 0.046), (0.866, 0.046), (0.852, 0.052), (0.836, 0.058), (0.818, 0.058), (0.802, 0.052), (0.790, 0.040), (0.778, 0.026), (0.760, 0.020), (0.55, 0.018), (0.30, 0.017), (0.02, 0.017)])
    line = np.vstack([line[0], curve(line[1:16], 60), line[16:]])
    a = np.sort(np.concatenate([np.linspace(0, math.tau, 288, endpoint=False), (np.arange(8) + 0.5) * UP / 2 + 0.006, (np.arange(8) + 0.5) * UP / 2 - 0.006, (np.arange(8) + 0.5) * UP / 2 + 0.0005]))
    r, high = radius * line[:, :1], line[:, 1:]
    joint = np.exp(-((np.abs((a / (UP / 2)) % 1 - 0.5) * UP / 2 / 0.004) ** 2))
    beads = np.abs(np.cos(36 * a)) ** 0.6 * np.exp(-(((line[:, :1] - 0.827) / 0.020) ** 2))
    p = np.stack([r * np.cos(a), r * np.sin(a), np.broadcast_to(high, (len(r), len(a)))], axis=2)
    p[:, :, 2] += 0.007 * (beads - 0.5) * (np.abs(line[:, :1] - 0.827) < 0.045) - 0.005 * joint * (line[:, :1] < 0.99) + 0.0022 * humps(p.reshape(-1, 3), 0.07, 2).reshape(p.shape[:2])
    disc = net(p, True)
    bolt = lathe([(0.0195, 0.0), (0.0195, 0.003), (0.0180, 0.0055), (0.0125, 0.0065), (0.0120, 0.012), (0.0085, 0.0165), (0.0, 0.018)], 18)
    bolts = [moved(bolt, (0.935 * radius * math.cos(b), 0.935 * radius * math.sin(b), 0.068), b) for b in np.arange(8) * UP / 2]
    return tuple([*on_all_sides(moved(disc, roll=-UP), stone), *on_all_sides(moved(join(*bolts), roll=-UP), metal)])


# ---------------------------------------------------------------- lava


def lava_fall(drop: float, paints) -> Model:
    """What runs out of the mouth of the dragon and `drop` down, in strands that wind around each other: hot where it comes out, and with a skin
    further down. `paints` go from the hottest to the coldest."""
    line = np.array([(0.40, -0.128), (0.55, -0.150), (0.655, -0.160), (0.708, -0.170), (0.742, -0.212), (0.762, -0.36), (0.782, -0.72), (0.794, -1.20), (0.800, -drop + 0.04), (0.800, -drop)])
    size = np.array([(0.052, 0.010), (0.047, 0.012), (0.041, 0.013), (0.037, 0.014), (0.036, 0.015), (0.033, 0.019), (0.029, 0.022), (0.026, 0.023), (0.029, 0.027), (0.052, 0.050)])
    p = curve(np.column_stack([line, size]), 170)
    a = np.arange(40) * math.tau / 40
    way = np.gradient(p[:, :2], axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1))])[:, None]
    by = 1 + 0.17 * np.cos(3 * a + 7.0 * far) + 0.12 * np.cos(5 * a - 9.0 * far + 1.0) + 0.09 * np.cos(2 * a - 16 * far)
    x, out = p[:, 2:3] * by * np.cos(a), p[:, 3:4] * by * np.sin(a)
    q = np.stack([x + 0.004 * np.sin(6 * far), p[:, :1] - way[:, 1:] * out, p[:, 1:2] + way[:, :1] * out], axis=2)
    v, f = net(q, True)
    streak = humps(np.column_stack([v[:, 0] / 0.016, v[:, 1] / 0.016, v[:, 2] / 0.20]), 1.0, 4) + 0.9 * np.repeat(np.clip(far[:, 0] / 2.2, 0, 1), len(a)) - 0.25
    model, rest = [], Skin(v, f, np.column_stack([np.tile(a / math.tau * 0.30, len(p)), np.repeat(far, len(a))]) / 0.8, outward(v, f))
    for colour, level in zip(paints, (-0.10, 0.28, 0.66)):
        part, rest = parted(rest, streak_of(rest, v, streak) - level)
        if part is not None:
            model.append(Part(part, colour._replace(lay="own")))
    return [*model, Part(rest, paints[-1]._replace(lay="own"))] if rest is not None else model


def streak_of(mesh: Mesh, v: np.ndarray, value: np.ndarray) -> np.ndarray:
    """A number of each point of a surface, for what was cut out of it: that of the nearest point, or the same if it is still there."""
    if len(mesh[0]) == len(v):
        return value
    far, near = cKDTree(v).query(mesh[0], k=2)
    weight = 1 / np.maximum(far, 1e-9)
    return (value[near] * weight).sum(axis=1) / weight.sum(axis=1)


def lava_pool(wide: float, long: float, at, seed: int, lava, rinds, plates) -> Model:
    """A pool of lava, seen from its middle, with its level at z = 0: a crust of black stone that broke into plates, drifts and breaks on. It is
    open and hottest around `at`, where more pours in."""
    rng, half, seeds = np.random.default_rng([seed, 31]), np.array([wide / 2, long / 2]), []
    for size, tries in ((0.80, 6), (0.50, 14), (0.30, 40), (0.17, 120)):  # big plates, and the pieces that broke off between them
        for place in rng.uniform(-half, half, (tries, 2)):
            if all(np.linalg.norm(place - other) > 0.5 * (size + its) for other, its in seeds):
                seeds.append((place, size))
    middles, sizes = np.array([place for place, _ in seeds]), np.array([size for _, size in seeds])
    sown = np.stack(np.meshgrid(*(np.arange(-h - 0.05, h + 0.05, 0.036) for h in half), indexing="ij"), axis=2).reshape(-1, 2)
    grit = sown + rng.uniform(-0.016, 0.016, sown.shape)  # whole grains go with one plate or the other, so that both sides of a crack are jagged and fit
    spot = np.column_stack([grit, 0 * grit[:, 0]])
    bent = grit + 0.05 * np.column_stack([humps(spot, 0.35, 7, 2), humps(spot, 0.35, 17, 2)])
    lumps = rng.uniform(-half, half, (round(wide * long / 0.045), 2))
    plate, piece = ((np.linalg.norm(bent[:, None] - middles, axis=2) ** 2 - (0.5 * sizes) ** 2).argmin(axis=1), np.linalg.norm(bent[:, None] - lumps, axis=2).argmin(axis=1))

    x, y = np.meshgrid(*(np.linspace(-h, h, round(2 * h / 0.0135) + 1) for h in half), indexing="ij")
    flat = np.column_stack([x.ravel(), y.ravel(), np.zeros(x.size)])
    far, near = cKDTree(grit).query(flat[:, :2], k=16)
    until = (far[:, 1:] ** 2 - far[:, :1] ** 2) / (2 * np.linalg.norm(grit[near[:, 1:]] - grit[near[:, :1]], axis=2))  # the border to each other grain
    whose, hot = plate[near[:, 0]], np.hypot(flat[:, 0] - at[0], flat[:, 1] - at[1]) + 0.06 * humps(flat, 0.25, 97, 2)
    crack, vein = (np.where(those[near[:, 1:]] != those[near[:, :1]], until, 0.07).min(axis=1) for those in (plate, piece))
    edge = crack - (0.0035 + 0.015 * np.clip(humps(flat, 0.55, 27, 2) + 0.35, 0, 1.3) ** 1.5 + 0.15 * np.exp(-((np.maximum(hot, 0) / 0.26) ** 2)))
    broken = swell(humps(flat, 0.50, 107, 2), -0.25, 0.10)

    pushed = middles + rng.uniform(0.35, 0.80, len(seeds))[:, None] * np.column_stack([np.cos(a := rng.uniform(0, math.tau, len(seeds))), np.sin(a)])
    ropes = np.abs(np.sin(math.pi * (np.linalg.norm(flat[:, :2] - pushed[whose], axis=1) / 0.052 + 0.55 * humps(flat, 0.30, 37, 2)))) ** 0.6
    ropes = 0.010 * (ropes - 0.75) * rng.uniform(0.05, 1.0, len(seeds))[whose] * swell(humps(flat, 0.38, 47, 2), -0.45, 0.15) * swell(edge, 0.004, 0.030)  # its skin was pushed together while it was soft
    high = -0.005 + rng.uniform(0.012, 0.026, len(seeds))[whose] * (1 - np.exp(-np.maximum(edge, 0) / 0.008)) + ropes - 0.009 * broken * np.exp(-((vein / 0.007) ** 2)) + 0.0028 * humps(flat, 0.035, 67, 2) * swell(edge, 0, 0.01)
    high += ((rng.uniform(-0.05, 0.05, (len(seeds), 2))[whose] * (flat[:, :2] - middles[whose])).sum(axis=1) + 0.007 * humps(flat, 0.22, 57, 2)) * swell(edge, 0, 0.03)
    v, f = net(np.stack([x, y, high.reshape(x.shape)], axis=2))
    model, crust = [], parted(Skin(v, f, v[:, :2], outward(v, f)), -edge)[0]
    if crust is not None:
        warm = np.minimum(edge, vein + 0.002 + 0.05 * (1 - broken)) + 0.0045 * humps(flat, 0.055, 87, 2)
        glowing, crust = parted(crust, streak_of(crust, v, warm) - 0.005)
        model += on_all_sides(glowing, rinds[0]) if glowing is not None else []
        dull, crust = parted(crust, streak_of(crust, v, warm) - 0.013)
        model += on_all_sides(dull, rinds[1]) if dull is not None else []
        solid = np.flatnonzero(edge > 0)
        mine = whose[solid[cKDTree(flat[solid, :2]).query(crust[0][:, :2])[1]]]
        turn, kind = rng.uniform(0, math.tau, len(seeds))[mine], np.where(sizes > 0.4, rng.integers(0, 2, len(seeds)) * 2, rng.integers(0, 3, len(seeds)))[mine]
        q = crust[0][:, :2] - middles[mine]
        uv = np.column_stack([np.cos(turn) * q[:, 0] - np.sin(turn) * q[:, 1], np.sin(turn) * q[:, 0] + np.cos(turn) * q[:, 1]]) + rng.uniform(0, 1, (len(seeds), 2))[mine]
        for k, colour in enumerate(plates):
            used, faces = np.unique(crust[1][kind[crust[1][:, 0]] == k], return_inverse=True)
            if len(used):
                model.append(Part(Skin(crust[0][used], faces.reshape(-1, 3), uv[used] / wide_of(colour), crust.normals[used]), colour._replace(lay="own")))
    wave = 0.0025 * humps(flat, 0.09, 77) + 0.007 * np.exp(-((hot / 0.16) ** 2)) * np.cos(hot * 60)
    v, f = net(np.stack([x, y, wave.reshape(x.shape)], axis=2))
    cool = np.minimum(hot, 0.50) + 0.08 * humps(flat, 0.20, 87, 2) + 4 * np.clip(edge + 0.018, 0, 0.02)  # brightest in the middle of a crack
    return model + in_tones(parted((v, f), edge - 0.006)[0], lambda p: streak_of((p, None), v, cool), (0.27, 0.51), lava)


# ---------------------------------------------------------------- crystals


def crystal(rng, thick: float, high: float, root: float = 0.25) -> Mesh:
    """A crystal that grew at z = 0: six sides of different widths, and a crooked point of six more. `root` of its height is below that."""
    a = (np.arange(6) + rng.uniform(-0.16, 0.16, 6)) * math.tau / 6
    r = thick * rng.uniform(0.78, 1.10, 6)
    ring = np.column_stack([r * np.cos(a), r * np.sin(a)])
    foot, neck = np.column_stack([1.06 * ring, np.full(6, -root * high)]), np.column_stack([0.93 * ring, high * rng.uniform(0.60, 0.84, 6)])
    tip = np.array([[*rng.uniform(-0.35, 0.35, 2) * thick, high]])
    k = np.arange(6)
    j = (k + 1) % 6
    faces = np.vstack([np.column_stack([k, j, j + 6]), np.column_stack([k, j + 6, k + 6]), np.column_stack([k + 6, j + 6, np.full(6, 12)])])
    v = np.vstack([foot, neck, tip])
    return v[faces].reshape(-1, 3), np.arange(3 * len(faces)).reshape(-1, 3)  # every face for itself, so that its edges stay sharp


def druse(rng, size: float, count: int, spread: float = 0.75, root: float = 0.55) -> Mesh:
    """Crystals that grew out of one place at z = 0, up and to all sides, a few big ones and many small ones."""
    found = []
    for k in range(count):
        big = 1.0 if k == 0 else rng.uniform(0.62, 0.92) if k < 4 else rng.uniform(0.20, 0.52)
        turn, lean = 2.4 * k + rng.uniform(-0.5, 0.5), 0.12 * rng.normal() if k == 0 else rng.uniform(0.25, 1.0) * spread * (1.25 - 0.4 * big)
        far = 0.0 if k == 0 else size * rng.uniform(0.10, 0.34)
        found.append(moved(crystal(rng, size * big * rng.uniform(0.115, 0.165), size * big, root), (far * math.cos(turn), far * math.sin(turn), 0), turn, lean))
    return join(*found)


def stone(at, size, seed: int, tone: str = "4b4844", light: bool = False) -> Model:
    """A scanned stone, about as wide, deep and high as that, with its middle at `at` and turned in some way. A `light` one has few triangles."""
    rng = np.random.default_rng([seed, 41])
    model = scan(("moon_rock_02", "moon_rock_02", "moon_rock_03")[seed % 3], back=False, tint=tone, rough=0.95)
    low, high = bounds(model)
    model = lighter(model, 0.12 * float((high - low).max())) if light else model
    model = placed(model, -(low + high) / 2)
    model = placed(model, (0, 0, 0), *rng.uniform(0, math.tau, 3))
    low, high = bounds(model)
    by = np.asarray(size, dtype=float) / (high - low)
    return placed([Part(scaled(mesh, by), colour) for mesh, colour in model], np.asarray(at, dtype=float) - by * (low + high) / 2)


# ---------------------------------------------------------------- a figure of sackcloth


@cache
def sack_figure(cloth: Paint, dark: Paint, red: Paint, pale: Paint) -> tuple[Part, ...]:
    """A body, arms and a head of stuffed sackcloth, tied where they end, with a target painted on its chest. It looks along y, its middle is at y = 0."""
    whole = soft(0.035, soft(0.06, egg((0.150, 0.104, 0.200), (0, 0, 1.02)), egg((0.148, 0.112, 0.125), (0, 0.006, 0.905)), egg((0.165, 0.090, 0.075), (0, 0, 1.160))), limb((0, 0, 1.18), (0, 0, 1.30), 0.052, 0.044), egg((0.086, 0.084, 0.104), (0, 0.006, 1.388)),
                 limb((0, 0, 0.785), (0, 0, 0.86), 0.052, 0.10), limb((0, 0, 0.725), (0, 0, 0.785), 0.082, 0.048), *chain([(0.09, 0, 1.185), (0.23, 0, 1.190), (0.342, 0, 1.190)], [0.062, 0.050, 0.032]), limb((0.342, 0, 1.190), (0.402, 0, 1.190), 0.030, 0.050))

    def far(points):
        p = points.copy()
        p[:, 0] = np.abs(p[:, 0])
        d = whole(p)
        near = np.abs(d) < 0.03
        q, x = points[near], p[near, 0]
        a, b = np.arctan2(q[:, 1], q[:, 0]), np.arctan2(q[:, 2] - 1.19, q[:, 1])
        z, body = q[:, 2], 1 - swell(x, 0.16, 0.22)
        d[near] += body * (0.0062 * np.cos(13 * a + 1.5 * np.sin(2 * a)) * np.exp(-(((z - 1.262) / 0.050) ** 2)) + 0.0075 * np.cos(12 * a + np.sin(3 * a)) * np.exp(-(((z - 0.785) / 0.070) ** 2)))
        d[near] += (1 - body) * 0.0055 * np.cos(9 * b) * np.exp(-(((x - 0.342) / 0.050) ** 2))
        d[near] += 0.0055 * humps(q * (1, 1, 0.7), 0.11, 3) + 0.0045 * folds(q * (1, 1, 0.5), 0.085, 8, 0.22) * swell(np.abs(z - 1.05), 0.02, 0.12)
        return d

    skin = carved(far, (-0.47, -0.14, 0.63), (0.47, 0.15, 1.51), 0.0095, 1, 0.45, wide=wide_of(cloth))
    model, rest = [], skin
    for limit, colour in ((0.040, red), (0.070, pale), (0.100, red)):  # old paint, thin on the rough cloth
        v = rest[0]
        ring = np.where(v[:, 1] > 0.02, np.hypot(v[:, 0], v[:, 2] - 1.04), 9.0)
        part, rest = parted(rest, ring + 0.0035 * humps(v, 0.020, 9) - limit)
        if part is not None:
            for some, tone in zip(parted(part, humps(part[0], 0.028, 12) - 0.42), (colour, cloth)):
                model += [Part(some, tone._replace(lay="own"))] if some is not None else []
    whole = rest[0]
    dirt = 0.7 * humps(whole, 0.16, 14) + 0.25 * humps(whole, 0.03, 17, 2) + 1.4 * swell(-whole[:, 2], -0.90, -0.74)  # grimy below, and here and there
    for share, level in ((0.0, 0.10), (0.3, 0.35), (0.6, 0.62), (1.0, math.inf)):
        part, rest = parted(rest, streak_of(rest, whole, dirt) - level) if level < math.inf else (rest, None)
        tone = cloth._replace(lay="own", **{k: (1 - share) * getattr(cloth, k) + share * getattr(dark, k) for k in ("red", "green", "blue")})
        model += [Part(part, tone)] if part is not None else []
        if rest is None:
            break
    return tuple(model)


def tuft(at, way, count: int, long: float, spread: float, rng, wide: float = 0.0011) -> Mesh:
    """Straws that stick out somewhere."""
    way = np.asarray(way, dtype=float) / np.linalg.norm(way)
    return blades(np.asarray(at, dtype=float) + rng.normal(0, 0.012, (count, 3)), way + rng.normal(0, spread, (count, 3)), long * rng.uniform(0.5, 1.1, count), rng, wide)


# ---------------------------------------------------------------- pens, chalk and ink


@cache
def feather(long: float = 0.21, seed: int = 0) -> tuple[Mesh, Mesh]:
    """A quill that was cut for writing, with its point at the origin and up along z: its shaft, and its vane, which has split here and there."""
    rng, t = np.random.default_rng([seed, 51]), np.linspace(0, 1, 60)
    bow = lambda s: np.column_stack([0.10 * long * s**2.2, 0 * s, long * s])
    shaft = tube(bow(t), 0.0021 * np.clip(1.15 - t, 0.12, 1) ** 0.8, 8)
    splits, vanes = np.sort(rng.uniform(0.40, 0.95, 5)), []
    for s, wide in ((1, 0.125), (-1, 0.075)):
        u = np.linspace(0.30, 1.0, 90)
        half = wide * long * np.sin(math.pi * np.clip((u - 0.28) / 0.75, 0, 1) ** 0.62) ** 0.62 * (1 - 0.35 * u)
        for place in splits[:: 1 if s > 0 else 2]:
            half = half * (1 - 0.55 * np.exp(-(((u - place) / 0.010) ** 2)))
        half *= 1 + 0.05 * humps(np.column_stack([u, 0 * u, 0 * u]), 0.03, seed + s)
        share = np.linspace(0, 1, 6)
        rows = [bow(np.minimum(u + 0.10 * k * (1 - 0.5 * u), 1.03)) + np.column_stack([-0.004 * k * np.sin(9 * u), s * half * k, 0 * u]) + (0.0009 * k * np.sin(np.arange(90) * 2.1))[:, None] * (1, 0, 0) for k in share]
        v, f = net(np.stack(rows, axis=1))
        vanes += [(v, f), (v, f[:, ::-1])]
    return shaft, join(*vanes)


def chalked(lines, wide: float, seed: int, y: float, grain: float = 0.0021) -> Mesh:
    """What was drawn with chalk along places (x, z) on a board that looks along y: by a hand that is not quite steady, and only the high places of the board took it."""
    found, rng = [], np.random.default_rng([seed, 61])
    for number, line in enumerate(lines):
        p = np.asarray(line, dtype=float)
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        if far[-1] < 0.002:
            continue
        s = np.linspace(0, far[-1], max(round(far[-1] / grain), 2) + 1)
        p = np.column_stack([np.interp(s, far, p[:, k]) for k in (0, 1)])
        at = np.column_stack([p + 3.7 * number, 0 * s])
        p = p + 0.0032 * np.column_stack([humps(at, 0.11, seed), humps(at, 0.11, seed + 9)]) + 0.0006 * np.column_stack([humps(at, 0.012, seed + 3), humps(at, 0.012, seed + 5)])
        way = np.gradient(p, axis=0)
        side = np.column_stack([-way[:, 1], way[:, 0]]) / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
        half = wide / 2 * (1 + 0.28 * humps(at, 0.05, seed + 7))[:, None]
        columns = max(3, round(wide / grain))
        rows = np.stack([p + side * half * u for u in np.linspace(-1, 1, columns + 1)], axis=1)
        corners = np.stack([rows[:-1, :-1], rows[1:, :-1], rows[1:, 1:], rows[:-1, 1:]], axis=2).reshape(-1, 4, 2)
        rim = np.abs(np.linspace(-1, 1, columns))[None] ** 2
        kept = (rng.random((len(s) - 1, columns)) > 0.10 + 0.42 * rim + 0.30 * np.clip(humps(at[:-1], 0.035, seed + 11), 0, 1)[:, None]).ravel()
        found.append(corners[kept])
    p = np.concatenate(found)
    v = np.stack([p[..., 0], np.full(p.shape[:2], y), p[..., 1]], axis=2).reshape(-1, 3)
    f = (np.arange(len(p))[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, 1]
    return v, np.where((n < 0)[:, None], f[:, ::-1], f)


def slate_board(x0, x1, z0, z1, y: float, tones, seed: int = 0) -> Model:
    """A board that was wiped a thousand times with a dusty cloth: its streaks run in bows, as an arm swings, and it is darker where one seldom writes."""
    x, z = np.meshgrid(np.linspace(x0, x1, round((x1 - x0) / 0.022) + 1), np.linspace(z0, z1, round((z1 - z0) / 0.022) + 1), indexing="ij")
    v, f = net(np.stack([x, np.full(x.shape, float(y)), z], axis=2)[::-1])
    p = np.column_stack([v[:, 0] - (x0 + x1) / 2 - 0.2, v[:, 2] - z0 + 0.9, 0 * v[:, 0]])  # from the shoulder of the one who wipes
    far, turn = np.linalg.norm(p, axis=1) + 0.03 * humps(p, 0.6, seed + 2, 1), np.arctan2(p[:, 0], p[:, 1])
    edge = np.minimum.reduce([v[:, 0] - x0, x1 - v[:, 0], v[:, 2] - z0, z1 - v[:, 2]])
    dust = 0.6 * humps(np.column_stack([far / 0.12, 2.6 * turn, 0 * far]), 1.0, seed) + 0.5 * humps(p, 0.55, seed + 4, 2) - 0.6 * np.exp(-edge / 0.05)
    model, rest = [], Skin(v, f if outward(v, f)[:, 1].mean() > 0 else f[:, ::-1], np.column_stack([far, 1.5 * turn]) / wide_of(tones[0]), np.tile([0.0, 1.0, 0.0], (len(v), 1)))
    for colour, level in zip(tones, (-0.30, 0.22, math.inf)):
        part, rest = parted(rest, streak_of(rest, v, dust) - level) if level < math.inf else (rest, None)
        model += [Part(part, colour._replace(lay="own"))] if part is not None else []
    return model



@cache
def skull(bone: Paint) -> tuple[Part, ...]:
    """An old human one without its lower jaw, that stands on z = 0 and looks along y."""
    head = soft(0.018, egg((0.069, 0.088, 0.062), (0, -0.018, 0.090)), egg((0.050, 0.044, 0.044), (0, 0.040, 0.092)), egg((0.046, 0.034, 0.026), (0, 0.040, 0.056)), egg((0.030, 0.031, 0.030), (0, 0.054, 0.033)), egg((0.044, 0.050, 0.030), (0, -0.020, 0.042)))
    head = without(head, egg((0.017, 0.030, 0.026), (0.075, 0.034, 0.068)), 0.016)  # the temple
    face = [*chain([(0.004, 0.081, 0.078), (0.022, 0.081, 0.082), (0.040, 0.072, 0.081), (0.0515, 0.056, 0.072)], [0.0065, 0.0070, 0.0065, 0.0060]),  # brow
            *chain([(0.0520, 0.054, 0.058), (0.0500, 0.058, 0.044), (0.0360, 0.071, 0.037)], [0.0060, 0.0100, 0.0085]),  # the cheekbone below the eye, and its arch, which stands off the temple
            *chain([(0.0520, 0.052, 0.044), (0.0640, 0.028, 0.046), (0.0655, 0.004, 0.049), (0.0590, -0.014, 0.053)], [0.0080, 0.0046, 0.0044, 0.0062]),
            *chain([(0.0, 0.078, 0.078), (0.0, 0.086, 0.064), (0.0, 0.091, 0.055)], [0.0090, 0.0075, 0.0058]), egg((0.028, 0.025, 0.011), (0, 0.062, 0.011)), limb((0.052, -0.026, 0.044), (0.047, -0.022, 0.022), 0.013, 0.008)]
    head = soft(0.012, head, *face)
    sockets, nose = egg((0.0190, 0.042, 0.0162), (0.0300, 0.084, 0.0600), 0.22), soft(0.004, egg((0.0118, 0.024, 0.0092), (0, 0.090, 0.0330)), egg((0.0070, 0.024, 0.0130), (0, 0.092, 0.0445)))
    head = without(without(head, sockets, 0.006), nose, 0.004)

    def far(points):
        p = points.copy()
        p[:, 0] = np.abs(p[:, 0])
        d = head(p)
        seams = np.exp(-(((p[:, 1] + 0.004 + 0.003 * np.sin(p[:, 0] * 900)) / 0.0012) ** 2)) * (p[:, 2] > 0.11) + np.exp(-(((p[:, 0] - 0.001 - 0.002 * np.sin(p[:, 1] * 900)) / 0.0010) ** 2)) * (p[:, 2] > 0.12) * (p[:, 1] < 0.0)
        return d + 0.0009 * seams + 0.0008 * humps(points, 0.030, 2)

    body = carved(far, (-0.075, -0.110, -0.004), (0.075, 0.100, 0.165), 0.0045, 1, 0.5, wide=0.4)
    tones = [bone._replace(**{k: by * getattr(bone, k) for k in ("red", "green", "blue")}) for by in (0.90, 0.78, 0.52, 0.14)]
    a = np.linspace(-1.05, 1.05, 10)
    teeth = join(*(moved(ellipsoid((0.0041, 0.0036, 0.0085), rings=6, sides=10), (0.0275 * math.sin(t), 0.050 + 0.036 * math.cos(t), 0.0070), -t) for t in a))
    dirt = grime(far, 4, 0.10, 0.012, 0.0)

    def much(v, n):
        """Darkest at the bottom of what is hollow."""
        p = v * np.where(v[:, :1] < 0, (-1, 1, 1), 1)
        return dirt(v, n) + 1.3 * np.maximum((sockets(p) < 0.004) * swell(0.070 - v[:, 1], 0.0, 0.020), (nose(p) < 0.003) * swell(0.080 - v[:, 1], 0.0, 0.010))

    return tuple([*aged(body, much, tones, (0.16, 0.48, 0.90)), Part(teeth, tones[1])])


# ---------------------------------------------------------------- stone


@cache
def old_block(half: float, line: tuple, tones: tuple[Paint, ...], corners: tuple = (), seed: int = 0) -> tuple[Part, ...]:
    """A square block with a moulding on z = 0. `line` says how far out it reaches at which height. Its edges are chipped, and some of its `corners`, each a
    place and a size, are gone."""
    out, z = np.array(line).T

    def whole(p):
        three = np.sort(np.column_stack([np.abs(p[:, :2]) - half - np.interp(p[:, 2], z, out)[:, None], p[:, 2] - z[-1]]), axis=1)
        return np.maximum(three[:, 2], -p[:, 2]) + 0.0055 * np.exp(-(three[:, 2] - three[:, 1]) / 0.005) * (0.45 + 0.75 * humps(p, 0.05, seed, 2)).clip(0, 1.3) + 0.0014 * humps(p, 0.045, seed + 4)

    field, reach = chipped(whole, corners, seed + 7), half + 0.012
    body = carved(field, (-reach, -reach, -0.008), (reach, reach, z[-1] + 0.010), 0.0095, 1, 0.45, 1.4)
    return tuple(aged(body, grime(field, seed + 9, 0.22, 0.018, 0.10), list(tones), (0.02, 0.30)))


RUNES = [  # each some strokes (from there to there), as wide as they are high
    [((-1, -1), (-1, 1)), ((-1, 1), (0.8, 0.45)), ((0.8, 0.45), (-1, 0.0))], [((0, -1), (0, 1)), ((0, 1), (-0.8, 0.35)), ((0, 1), (0.8, 0.35))],
    [((-0.8, -1), (-0.8, 1)), ((0.8, -1), (0.8, 1)), ((-0.8, 0.45), (0.8, -0.45))], [((-0.8, -1), (0.8, 1)), ((-0.8, 1), (0.8, -1)), ((-0.8, -1), (-0.8, 1)), ((0.8, -1), (0.8, 1))],
]


def _off(p: np.ndarray, strokes) -> np.ndarray:
    """How far places in a plane are from the nearest of some strokes."""
    best = np.full(len(p), 9.0)
    for a, b in np.asarray(strokes, dtype=float):
        t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        best = np.minimum(best, np.linalg.norm(p - a - t[:, None] * (b - a), axis=1))
    return best


@cache
def rune_block(high: float, tones: tuple[Paint, ...], light: Paint) -> tuple[Part, ...]:
    """A short column with eight sides, hewn out of one stone and worn at its edges, with a sign cut into every other side and a wheel into its top."""
    ways, size = np.arange(8) * math.pi / 4, 0.034
    out = lambda z: np.interp(z, (0, 0.050, 0.064, 0.105, high - 0.110, high - 0.062, high - 0.046, high), (0.158, 0.156, 0.120, 0.103, 0.097, 0.116, 0.136, 0.137))
    marks = [np.array(RUNES[k]) * (0.75 * size, size) + (0, 0.5 * high + 0.012) for k in range(4)]
    wheel = [((0.052 * math.cos(a), 0.052 * math.sin(a)), (0.098 * math.cos(a), 0.098 * math.sin(a))) for a in np.arange(6) * math.pi / 3]

    def far(p):
        across = p[:, :2] @ np.array([np.cos(ways), np.sin(ways)])
        first = np.sort(across, axis=1)
        side = 0.93 * (first[:, -1] + 0.004 * np.exp(-(first[:, -1] - first[:, -2]) / 0.006) - out(p[:, 2]))
        rough = 0.0040 * humps(p, 0.10, 3) + 0.0012 * humps(p, 0.018, 8)
        top = p[:, 2] - high + 0.001
        d = np.maximum(np.maximum(side + rough, top + 0.35 * rough), -p[:, 2] - 0.002) + 0.006 * np.exp(-np.abs(side - top) / 0.006) * (0.55 + 0.6 * humps(p, 0.05, 13)).clip(0, 1.2)
        near = np.abs(d) < 0.02
        q, cut = p[near], np.zeros(near.sum())
        for k in range(4):
            a = ways[2 * k]
            u, r = -q[:, 0] * math.sin(a) + q[:, 1] * math.cos(a), q[:, 0] * math.cos(a) + q[:, 1] * math.sin(a)
            cut = np.maximum(cut, np.exp(-((_off(np.column_stack([u, q[:, 2]]), marks[k]) / 0.0052) ** 2)) * (r > 0.05))
        r = np.hypot(q[:, 0], q[:, 1])
        cut = np.maximum(cut, np.exp(-((np.minimum(np.minimum(np.abs(r - 0.103), np.abs(r - 0.046)), _off(q[:, :2], wheel)) / 0.0045) ** 2)) * (q[:, 2] > high - 0.012))
        d[near] += 0.0062 * cut
        return d

    body = carved(far, (-0.175, -0.175, -0.008), (0.175, 0.175, high + 0.008), 0.0078, 1, 0.45)
    lines = []
    for k in range(4):
        way, side = np.array([math.cos(ways[2 * k]), math.sin(ways[2 * k]), 0]), np.array([-math.sin(ways[2 * k]), math.cos(ways[2 * k]), 0])
        for a, b in marks[k]:
            p = np.linspace(a, b, 9)
            lines.append(tube(p[:, :1] * side + (out(p[:, 1]) - 0.0052)[:, None] * way + p[:, 1:] * (0, 0, 1), 0.0019, 8))
    lines += [tube(np.column_stack([r * np.cos(a), r * np.sin(a), np.full(65, high - 0.0050)]), 0.0017, 8) for r in (0.103, 0.046) for a in (np.linspace(0, math.tau, 65),)]
    lines += [tube([(*a, high - 0.0050), (*b, high - 0.0050)], 0.0017, 8) for a, b in wheel]
    return tuple([*aged(body, grime(far, 6, 0.10, 0.010, 0.05), list(tones), (0.10, 0.45)), Part(join(*lines), light)])


def _welded(v: np.ndarray, f: np.ndarray) -> np.ndarray:
    """The faces of a mesh by places instead of points, of which a scan has several at one place."""
    return np.unique(np.asarray(v).round(5), axis=0, return_inverse=True)[1].ravel()[f]


def broken_off(model: Model, axis: int, side: int, at: float, seed: int, inside: Paint, step: float = 0.009) -> Model:
    """A scan without what lies beyond a crooked plane, and with the rough stone that shows where it broke, whatever outlines it has there."""
    flat, others = (np.arange(3) != axis).astype(float), [k for k in range(3) if k != axis]
    rough = lambda p: at + 0.020 * humps(p * flat, 0.16, seed) + 0.006 * humps(p * flat, 0.035, seed + 3)
    found, rim = [], []
    for mesh, colour in model:
        v = np.asarray(mesh[0], dtype=float)
        left, _ = parted(mesh, side * (v[:, axis] - rough(v)))
        if left is None:
            continue
        found.append(Part(left, colour))
        same, f = _welded(*left), np.asarray(left[1])
        edges, first, count = np.unique(np.sort(np.concatenate([same[:, [0, 1]], same[:, [1, 2]], same[:, [2, 0]]]), axis=1), axis=0, return_index=True, return_counts=True)
        ends = left[0][np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])[first[count == 1]]]
        rim.append(ends[(np.abs(ends[:, :, axis] - rough(ends.reshape(-1, 3)).reshape(-1, 2)) < 0.004).all(axis=1)])
    rim = np.concatenate(rim)
    ring, much = np.unique(rim.reshape(-1, 3).round(5), axis=0, return_counts=True)
    loose = list(ring[much % 2 == 1])  # where an outline is open, as at the ground
    while len(loose) > 1:
        end = loose.pop()
        rim = np.concatenate([rim, [[end, loose.pop(int(np.argmin(np.linalg.norm(np.array(loose) - end, axis=1))))]]])
    (a, b), points = rim[:, :, others].transpose(1, 0, 2), ring[:, others]

    def within(q):
        """Whether places are inside of these outlines: a line from there to one side crosses them an odd number of times."""
        over = (a[:, 1] > q[:, 1:]) != (b[:, 1] > q[:, 1:])
        with np.errstate(divide="ignore", invalid="ignore"):
            return (over & (q[:, :1] < a[:, 0] + (q[:, 1:] - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0]))).sum(axis=1) % 2 == 1

    q = np.stack(np.meshgrid(*(np.arange(low, high, step) for low, high in zip(points.min(axis=0), points.max(axis=0)))), axis=2).reshape(-1, 2)
    q = q + np.random.default_rng(seed).uniform(-0.3 * step, 0.3 * step, q.shape)
    q = q[within(q)]
    q = q[cKDTree(points).query(q)[0] > 0.4 * step]
    v = np.zeros((len(points) + len(q), 3))
    v[:, others] = np.concatenate([points, q])
    v[:, axis] = rough(v) - side * 0.004 * (1 + humps(v, 0.022, seed + 5)) * (np.arange(len(v)) >= len(points))
    v[: len(points)] = ring
    f = Delaunay(v[:, others], qhull_options="QJ").simplices
    f = f[within(v[f].mean(axis=1)[:, others])]
    normal = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, axis]
    return found + on_all_sides((v, np.where((side * normal < 0)[:, None], f[:, ::-1], f)), inside)


def held(model: Model, low, high, share: float = 0.2) -> Model:
    """What of a scan lies between two corners, without what hangs in the air there: only what holds together with a good part of the rest."""
    for axis in range(3):
        for side, at in ((1, high[axis]), (-1, low[axis])):
            model = [Part(left, colour) for mesh, colour in model if (left := parted(mesh, side * (np.asarray(mesh[0])[:, axis] - at))[0]) is not None]
    kept = []
    for mesh, colour in model:
        same, f = _welded(*mesh), np.asarray(mesh[1])
        size = same.max() + 1
        whose = connected_components(coo_matrix((np.ones(2 * len(same)), (np.r_[same[:, 0], same[:, 1]], np.r_[same[:, 1], same[:, 2]])), (size, size)), False)[1][same[:, 0]]
        many = np.bincount(whose)[whose]
        used, faces = np.unique(f[many > share * len(f)], return_inverse=True)
        kept += [Part(Skin(mesh[0][used], faces.reshape(-1, 3), mesh.uv[used], mesh.normals[used]), colour)] if len(used) else []
    return kept


@cache
def torn_floor(r: float, seed: int, worn: Paint, flag: Paint, rubble: Paint, step: float = 0.0155) -> tuple[Part, ...]:
    """A piece that was torn out of a floor, about 2 r wide: two worn flags, and under them what they lay in, broken off on all sides.
    The middle of its upper side is at the origin."""
    rng = np.random.default_rng([seed, 71])
    a, b, steep = (np.arange(7) + rng.uniform(-0.3, 0.3, 7)) * math.tau / 7, (np.arange(9) + rng.uniform(-0.3, 0.3, 9)) * math.tau / 9, rng.uniform(0.35, 0.95, 9)
    sides, out = np.array([np.cos(a), np.sin(a)]), r * rng.uniform(0.76, 1.06, 7)
    under, deep = np.array([np.cos(steep) * np.cos(b), np.cos(steep) * np.sin(b), -np.sin(steep)]), 0.90 * r * np.cos(steep) * rng.uniform(0.85, 1.1, 9) + 0.055 * np.sin(steep)

    def far(p):
        rough = 0.011 * humps(p, 0.07, seed) + 0.006 * folds(p, 0.05, seed + 5, 0.3)
        side = (p[:, :2] @ sides - out).max(axis=1) + 0.018 * swell(-p[:, 2], 0.038, 0.050)
        return np.maximum(np.maximum(side, (p @ under - deep).max(axis=1)) + rough, p[:, 2] + 0.0015 * humps(p, 0.06, seed + 3))

    body = carved(far, (-1.3 * r, -1.3 * r, -1.7 * r - 0.03), (1.3 * r, 1.3 * r, 0.02), step, 1, 0.5, 0.9)
    top, rest = parted(body, -0.004 - body[0][:, 2])
    edge, core = parted(rest, -0.043 - rest[0][:, 2])
    across = Skin(top[0], top[1], (top[0][:, :2] + (0.35 * r, 0.25)) / wide_of(worn), top.normals)  # its photograph shows flags of half a metre
    return tuple(Part(mesh, colour._replace(lay="own")) for mesh, colour in ((across, worn), (edge, flag), (core, rubble)))


@cache
def outcrop(half: tuple, seed: int, colour: Paint, step: float = 0.025) -> tuple[Part, ...]:
    """Broken rock around the origin, about as far as `half` to all sides, as where a piece of a wall has come off."""
    rng, half = np.random.default_rng([seed, 83]), np.asarray(half, dtype=float)
    out, far = rng.normal(size=(22, 3)), rng.uniform(0.60, 0.96, 22)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    field = lambda p: (p / half @ out.T - far).max(axis=1) * half.min() + 0.014 * humps(p, 0.08, seed) + 0.009 * folds(p, 0.06, seed + 3, 0.3)
    return tuple(on_all_sides(carved(field, -1.2 * half, 1.2 * half, step, 1, 0.5, 0.9), colour))


def hollows(mesh: Skin):
    """A field for `in_tones`: about 1 at the bottom of the folds of a surface, where dirt gathers, and -1 on its ridges."""
    v = np.asarray(mesh[0], dtype=float)
    tree = cKDTree(v)
    far, near = tree.query(v, 40)
    deep = (np.einsum("nkj,nj->n", v[near] - v[:, None], mesh.normals) / np.maximum(far.sum(axis=1), 1e-9))[near].mean(axis=1)
    return lambda p: np.clip(deep[tree.query(p)[1]] / 0.22, -1, 1)


@cache
def rubble(low: tuple, high: tuple, seed: int, worn: Paint, flag: Paint, earth: Paint) -> tuple[Part, ...]:
    """What has fallen into a hole of a floor, on z = 0: earth that lies higher along the walls, broken stones and pieces of the floor."""
    rng = np.random.default_rng([seed, 61])

    def high_up(p):
        near = np.minimum(p[:, :2] - low, np.subtract(high, p[:, :2])).min(axis=1)
        return np.maximum(0.11 + 0.36 * np.exp(-near / 0.30) * (0.65 + 0.6 * humps(p, 0.8, seed)) + 0.09 * humps(p, 0.32, seed + 2), 0.02)

    x, y = np.meshgrid(np.linspace(low[0], high[0], 46), np.linspace(low[1], high[1], 46))
    ground = np.stack([x, y, 0 * x], axis=2)
    ground[..., 2] = high_up(ground.reshape(-1, 3)).reshape(x.shape)
    model = [Part(net(ground), earth)]
    for k in range(21):
        p, big = np.array([[*rng.uniform(low, high), 0.0]]), k < 5
        turn, lean, by = rng.uniform(0, math.tau), 0.32 * rng.normal(size=2), rng.uniform(0.7, 1.5)
        some = torn_floor((0.16, 0.20, 0.24)[k % 3], 90 + k % 3, worn, flag, earth, 0.023) if big else outcrop((0.09, 0.07, 0.055), 200 + k % 6, flag, 0.020)
        model += placed(some if big else [Part(scaled(mesh, by), colour) for mesh, colour in some], (*p[0, :2], high_up(p)[0] + (0.06 if big else 0.02)), turn, *lean)
    return tuple(model)


def bound(low, high, brass: Paint) -> Model:
    """What belongs to the strip of brass that a house has around a hole of its floor (8 cm wide, 6 mm high): the joints between its pieces, their screws,
    and the dirt that gathers along it."""
    joints, dirt, heads, slots = [], [], [], []
    head = lathe([(0.0068, -0.0005), (0.0066, 0.0006), (0.0048, 0.0016), (0.0, 0.0021)], 12)
    middle, half = (np.array(low) + high) / 2, (np.array(high) - low) / 2
    for k, turn in enumerate((0, UP, math.pi, -UP)):
        w, d = half if k % 2 == 0 else half[::-1]
        at = lambda x, y, z: (middle[0] + x * math.cos(turn) - (d + y) * math.sin(turn), middle[1] + x * math.sin(turn) + (d + y) * math.cos(turn), z)  # y is how far out
        count, end = max(1, round(2 * w / 0.62)), w if k % 2 == 0 else w + 0.07
        ends = np.linspace(-end, end, count + 1)
        joints += [moved(block((0.0009, 0.0402, 0.0004)), at(x, 0.03, 0.0061), turn) for x in (ends if k % 2 == 0 else ends[1:-1])]
        dirt.append(moved(block((end + 0.004, 0.0035, 0.0005)), at(0, 0.0725, 0.0004), turn))
        for x in np.concatenate([ends[:-1] + 0.040, ends[1:] - 0.040, (ends[:-1] + ends[1:]) / 2]):
            place = at(x, 0.03 + 0.004 * math.sin(97 * x + k), 0.0060)
            heads.append(moved(head, place))
            slots.append(moved(block((0.0056, 0.0007, 0.0002)), np.add(place, (0, 0, 0.0020)), 41 * x + k))
    return [Part(join(*heads), brass), Part(join(*joints, *slots), paint("120e09", rough=1.0)), Part(join(*dirt), real("dirt", "1d1814", rough=1.0))]

