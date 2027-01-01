"""What lies in the crypt of a manor: bones, carved stone, and a queen who sleeps on her grave. All of it is only seen,
never felt. Bones and old stones are fields (see haul.places.museum_goods), which gives them their hollows and their
broken edges; the queen is a scanned statue that was laid down."""

from __future__ import annotations

import math
from functools import cache

import numpy as np

from haul.fine import humps, net
from haul.forms import curve
from haul.furniture import _slab
from haul.hardware import put, swept
from haul.joinery import cushion, edging, moulding, tiled
from haul.paint import Paint, paint
from haul.places import academy_art as art
from haul.places.museum_art import aged, carved, chipped, either, grime
from haul.places.museum_goods import Field, chain, egg, limb, soft
from haul.shapes import Mesh, Model, Part, Skin, bumpy, join, merged, moved, parted, placed, scaled, tube, turned, upright
from haul.stuff import real, scan

BONES = [real("plastered_wall", c, rough=0.80, wide=0.30, bump=1.6) for c in ("a99a77", "8f7f60", "655640", "2a2218")]  # as it was, old, dirty, and what one sees of its inside
OLDER, DUST = real("plastered_wall", "75674a", rough=0.85, wide=0.30, bump=1.6), real("brown_mud_dry", "4b4236", rough=1.0, wide=0.4)
RUST = real("rust_coarse_01", "46301f", rough=0.9, metal=0.2, wide=0.3)
INK = real("sandstone_cracks", "2f2d29", rough=1.0, wide=1.5)  # the ground of letters in stone

# ---------------------------------------------------------------- bones


def _bone(field: Field, low, high, step: float, seed: int, wide: float = 0.05) -> tuple[Part, ...]:
    far = lambda p: field(p) + 0.10 * step * humps(p, 5 * step, seed)
    return tuple(aged(carved(far, low, high, step, 1, 0.55, wide=0.3), grime(far, seed, wide, 2.6 * step, 0.10), BONES[:3], (0.34, 0.80)))


@cache
def long_bone(long: float, t: float, ball: bool = False, seed: int = 0) -> tuple[Part, ...]:
    """Along z from 0 to its length, about 2t thick: with the two knuckles of a joint at its low end, which are thickest
    towards -y, and at the other one a flat joint or a round head on a neck that looks to +x."""
    parts = chain([(0, 0, 0.05 * long), (0.10 * t, 0.25 * t, 0.35 * long), (0.10 * t, 0.30 * t, 0.62 * long), (0, 0, 0.95 * long)], [1.30 * t, 0.92 * t, 0.90 * t, 1.25 * t])
    parts += [egg((1.25 * t, 1.75 * t, 1.35 * t), (s * 1.15 * t, -0.30 * t, 1.25 * t)) for s in (1, -1)]
    if ball:
        parts += [*chain([(0, 0, long - 2.6 * t), (1.9 * t, 0, long - 1.7 * t)], [1.2 * t, 1.0 * t]), egg((1.75 * t,) * 3, (2.8 * t, 0, long - 1.3 * t)), egg((1.3 * t, 1.4 * t, 1.9 * t), (-0.7 * t, 0, long - 2.0 * t))]
    else:
        parts += [egg((2.05 * t, 1.65 * t, 1.05 * t), (0, 0, long - 1.05 * t)), egg((1.4 * t, 1.3 * t, 1.6 * t), (0, 0, long - 2.2 * t))]
    return _bone(soft(1.0 * t, *parts), (-4.2 * t, -3.2 * t, -1.0 * t), (5.2 * t, 3.2 * t, long + 1.2 * t), 0.46 * t, seed)


def between(model: Model, a, b, turn: float = 0.0) -> Model:
    """A bone from one place to another; `turn` is about its own axis."""
    way = np.subtract(b, a)
    return [Part(put(moved(mesh, yaw=turn), a, way), colour) for mesh, colour in model]


def _small(a, b, r: float) -> Mesh:
    """One of the little bones of hands and feet: waisted, with a knob at each end."""
    way = np.subtract(b, a).astype(float)
    long = np.linalg.norm(way)
    line = [(0.0, 0.0), (0.75 * r, 0.02 * long), (1.15 * r, 0.10 * long), (1.0 * r, 0.20 * long), (0.68 * r, 0.42 * long), (0.68 * r, 0.62 * long), (0.95 * r, 0.82 * long), (1.02 * r, 0.92 * long), (0.65 * r, 0.985 * long), (0.0, long)]
    return put(turned(line, 9), a, way)


def hand(wrist, knuckles, side: int, curl: float = 0.35, seed: int = 0) -> Model:
    """From the wrist to a row of knuckles, with fingers that curl down over whatever is below them. `side` is where the thumb is."""
    rng, wrist, knuckles = np.random.default_rng([seed, 3]), np.asarray(wrist, dtype=float), np.asarray(knuckles, dtype=float)
    ahead = (knuckles - wrist) / np.linalg.norm(knuckles - wrist)
    across = np.cross(ahead, (0, 0, 1.0))
    across *= side / np.linalg.norm(across)
    up = np.cross(across, ahead) * side
    found = [moved(bumpy((0.0085, 0.0075, 0.0070), (0, 0, 0), 0.22, k + seed, 6, 9), wrist + 0.016 * (k // 4) * ahead + (0.011 * (k % 4) - 0.0165) * across + rng.normal(0, 0.001, 3)) for k in range(8)]
    for k, (long, off) in enumerate(((1.0, 0.021), (1.07, 0.007), (1.0, -0.007), (0.80, -0.020))):
        root = wrist + 0.030 * ahead + 0.72 * off * across
        joint = knuckles + 1.05 * off * across + 0.004 * (long - 1) * ahead
        found.append(_small(root, joint, 0.0048))
        way, bend = ahead + 0.10 * off / 0.02 * across, curl * rng.uniform(0.8, 1.25)
        for size, r in ((0.040, 0.0045), (0.024, 0.0040), (0.018, 0.0034)):
            way = way - bend * up
            way /= np.linalg.norm(way)
            tip = joint + size * long * way
            found.append(_small(joint, tip, r))
            joint = tip + 0.001 * way
    joint, way = wrist + 0.012 * ahead + 0.018 * across, 0.75 * ahead + 0.72 * across
    for size, r in ((0.042, 0.0052), (0.030, 0.0048), (0.023, 0.0042)):
        way = way / np.linalg.norm(way)
        found.append(_small(joint, joint + size * way, r))
        joint, way = joint + (size + 0.001) * way, way + 0.25 * ahead - 0.2 * up
    return [Part(join(*found), BONES[0])]


def foot(ankle, toes, side: int, seed: int = 0) -> Model:
    """It stands on its heel; `toes` is where the middle one of their roots is, and `side` where the big one is."""
    rng, ankle, toes = np.random.default_rng([seed, 5]), np.asarray(ankle, dtype=float), np.asarray(toes, dtype=float)
    ahead = toes - ankle
    long = np.linalg.norm(ahead)
    ahead /= long
    across = np.cross(ahead, (0, 1.0, 0))
    across *= side / np.linalg.norm(across)
    sole = np.cross(across, ahead) * side
    sole *= 1 if sole[2] < 0 or sole[1] > 0 else -1
    knob = lambda size, at, k: moved(bumpy(size, (0, 0, 0), 0.16, k + seed, 8, 12), at, rng.uniform(-0.3, 0.3))
    found = [knob((0.022, 0.026, 0.020), ankle + 0.004 * ahead, 1), knob((0.020, 0.024, 0.028), ankle - 0.012 * ahead + 0.030 * sole, 2)]
    found += [knob((0.0125, 0.0125, 0.0115), ankle + (0.034 + 0.018 * (k % 2)) * ahead + (0.013 * (k // 2) - 0.014) * across + 0.006 * sole, 3 + k) for k in range(5)]
    for k, off in enumerate((0.027, 0.012, -0.002, -0.015, -0.027)):
        root, joint = ankle + 0.056 * ahead + 0.60 * off * across + 0.004 * sole, toes + off * across
        found.append(_small(root, joint, (0.0085, 0.0055, 0.0052, 0.0050, 0.0052)[k]))
        way = ahead + 0.10 * across * off / 0.02
        for size, r in (((0.030, 0.0080), (0.022, 0.0070)) if k == 0 else ((0.022, 0.0046), (0.012, 0.0040), (0.009, 0.0036))):
            way = way / np.linalg.norm(way)
            found.append(_small(joint, joint + size * way, r))
            joint, way = joint + (size + 0.001) * way, way + 0.22 * sole
    return [Part(join(*found), BONES[0])]


@cache
def _vertebra(seed: int = 0) -> tuple[Part, ...]:
    """Its body on the origin; the thorn on its back looks to -y."""
    field = soft(0.006, egg((0.0185, 0.0150, 0.0108), (0, 0.004, 0)), *chain([(0.009, -0.007, 0.002), (0.013, -0.018, 0.003), (0.0, -0.026, 0.002)], [0.0052, 0.0050, 0.0048]), *chain([(-0.009, -0.007, 0.002), (-0.013, -0.018, 0.003), (0.0, -0.026, 0.002)], [0.0052, 0.0050, 0.0048]),
                 *chain([(0, -0.024, 0.001), (0, -0.040, -0.008), (0, -0.047, -0.013)], [0.0045, 0.0036, 0.0046]), *(c for s in (1, -1) for c in chain([(s * 0.012, -0.017, 0.004), (s * 0.026, -0.021, 0.006), (s * 0.033, -0.022, 0.007)], [0.0048, 0.0038, 0.0050])))
    return _bone(field, (-0.041, -0.056, -0.022), (0.041, 0.023, 0.017), 0.0042, 7 + seed, 0.02)


@cache
def _pelvis() -> tuple[Part, ...]:
    """The bones of the hips, around x = 0, on which it sits at z = 0. Its front looks to +y."""
    parts = [egg((0.040, 0.016, 0.052), (0, -0.052, 0.118), roll=0.30), egg((0.022, 0.012, 0.026), (0, -0.050, 0.062), roll=-0.25)]
    for s in (1, -1):
        parts += [egg((0.0095, 0.058, 0.050), (s * 0.098, -0.010, 0.165), yaw=-s * 0.55, lean=s * 0.42), egg((0.0095, 0.042, 0.034), (s * 0.066, -0.040, 0.142), yaw=-s * 0.9, lean=s * 0.30), egg((0.026, 0.028, 0.028), (s * 0.090, 0.012, 0.086)),
                  *chain([(s * 0.132, 0.024, 0.176), (s * 0.128, -0.006, 0.205), (s * 0.104, -0.048, 0.206)], [0.0075, 0.0085, 0.0085]),
                  *chain([(s * 0.088, 0.000, 0.066), (s * 0.066, -0.016, 0.030), (s * 0.054, 0.010, 0.016), (s * 0.030, 0.040, 0.048)], [0.0150, 0.0150, 0.0125, 0.0080]), *chain([(s * 0.086, 0.032, 0.092), (s * 0.044, 0.056, 0.078), (s * 0.004, 0.058, 0.066)], [0.0110, 0.0085, 0.0120])]
    return _bone(soft(0.013, *parts), (-0.165, -0.095, -0.010), (0.165, 0.085, 0.225), 0.0062, 11)


@cache
def _blade(side: int) -> tuple[Part, ...]:
    """The bone behind a shoulder: thin, with a ridge across it. The shoulder is on the origin."""
    s = side
    field = soft(0.010, egg((0.046, 0.0042, 0.066), (-s * 0.052, 0.0, -0.062), lean=-s * 0.22), *chain([(-s * 0.098, -0.006, -0.020), (-s * 0.040, -0.018, -0.006), (s * 0.010, -0.014, 0.016)], [0.0040, 0.0052, 0.0072]), egg((0.013, 0.012, 0.018), (-s * 0.006, 0.004, -0.012)), *chain([(-s * 0.016, 0.006, 0.002), (-s * 0.012, 0.030, 0.004)], [0.0065, 0.0055]))
    return _bone(field, (-0.125, -0.036, -0.145), (0.125, 0.045, 0.036), 0.0050, 13)


@cache
def jaw() -> tuple[Part, ...]:
    """What belongs under the skull of haul.places.academy_art, in its places."""
    parts = [egg((0.017, 0.012, 0.012), (0, 0.083, -0.022))]
    for s in (1, -1):
        parts += [*chain([(s * 0.0505, -0.006, 0.048), (s * 0.0500, -0.002, 0.022), (s * 0.0470, 0.006, -0.006)], [0.0070, 0.0085, 0.0090]), *chain([(s * 0.0470, 0.006, -0.006), (s * 0.0380, 0.044, -0.017), (s * 0.0180, 0.077, -0.020), (0, 0.083, -0.019)], [0.0090, 0.0078, 0.0080, 0.0082]), *chain([(s * 0.0480, 0.012, 0.020), (s * 0.0475, 0.014, 0.036)], [0.0060, 0.0035])]
    a = np.linspace(-1.0, 1.0, 12)
    teeth = join(*(moved(turned([(0.0, -0.008), (0.0032, -0.006), (0.0036, 0.001), (0.0030, 0.0055), (0.0, 0.0065)], 8), (0.0275 * math.sin(t), 0.044 + 0.037 * math.cos(t), -0.009), -t) for t in a if abs(t) > 0.12))
    return *_bone(soft(0.008, *parts), (-0.064, -0.022, -0.040), (0.064, 0.102, 0.062), 0.0046, 17, 0.03), Part(teeth, BONES[1])


@cache
def skull(open_: float | None = 0.10) -> tuple[Part, ...]:
    """It looks along y and stands on z = 0 with its teeth, or with its lower jaw if it has not lost that."""
    found = list(art.skull(BONES[0]))
    if open_ is not None:
        hinge = np.array([0, -0.006, 0.046])
        found += placed(placed(list(jaw()), -hinge), hinge, 0, 0, -open_)
        found = placed(found, (0, 0, 0.034 + 0.085 * open_))
    return tuple(found)


def _rib(s: int, wide: float, deep: float, y: float, z: float, drop: float, end: float) -> Mesh:
    """A flat one, from the spine around to the front."""
    a = np.linspace(-1.52, end, 26)
    line = np.column_stack([s * wide * np.cos(a), y + deep * np.sin(a), z - drop * ((a + 1.52) / 2.7) ** 1.15 + 0.004 * np.sin(2.2 * a)])
    out = np.column_stack([s * np.cos(a) / wide, np.sin(a) / deep, 0 * a])
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    along = np.gradient(line, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    up = np.cross(along, out) * s
    t, size = np.arange(8) * math.tau / 8, np.interp(np.linspace(0, 1, 26), (0, 0.08, 0.2, 0.8, 1.0), (1.1, 0.8, 1.0, 1.0, 1.15))
    rings = line[:, None] + size[:, None, None] * (0.0032 * np.cos(t)[None, :, None] * out[:, None] + 0.0066 * np.sin(t)[None, :, None] * up[:, None])
    v, f = swept(rings)
    return (v, f) if s < 0 else (v, f[:, ::-1])


def skeleton_model() -> Model:
    """It has sat for a long time with its back against a wall, which is at y = 0."""
    model: Model = [*placed(list(_pelvis()), (0, 0.130, 0.002), 0, 0, 0.10)]
    spine = curve([(0, 0.072, 0.155), (0, 0.090, 0.28), (0.003, 0.074, 0.44), (0.010, 0.082, 0.58), (0.022, 0.116, 0.70)], 22)
    ways = np.gradient(spine, axis=0)
    for k, (p, way) in enumerate(zip(spine, ways)):
        size = np.interp(k, (0, 5, 16, 21), (1.22, 1.10, 0.86, 0.70))
        model += [Part(moved(scaled(mesh, size), p, 0.05 * math.sin(2.0 * k), 0, -math.atan2(way[1], way[2])), colour) for mesh, colour in _vertebra(k % 3)]
    wide = (0.060, 0.084, 0.102, 0.114, 0.121, 0.125, 0.125, 0.121, 0.113, 0.100)
    ribs = []
    for i, w in enumerate(wide):
        at = spine[17 - i]
        ribs += [_rib(s, w, 0.78 * w, at[1] + 0.62 * w, at[2], 0.030 + 0.0085 * i, (0.95, 1.05, 1.1, 1.12, 1.12, 1.08, 0.98, 0.80, 0.55, 0.25)[i] - (0.75 if (i, s) in ((3, 1), (7, -1)) else 0.0)) for s in (1, -1) if (i, s) != (5, -1)]
    model.append(Part(join(*ribs), BONES[0]))
    head = placed(list(skull(0.16)), (0, 0.022, -0.030))
    model += placed(head, (0.028, 0.118, 0.708), 0.30, 0.13, -0.30)
    for s in (1, -1):
        shoulder, elbow = np.array([s * 0.150, 0.086, 0.598]), np.array([s * 0.262, 0.215, 0.352])
        wrist, knuckles = np.array([s * 0.206, 0.420, 0.318 + 0.045 * s]), np.array([s * 0.190, 0.486, 0.350 + 0.050 * s])
        model += placed(list(_blade(s)), tuple(shoulder + (0, -0.018, 0.012)), -s * 0.35)
        model.append(Part(tube(curve([shoulder + (s * 0.004, 0.006, 0.020), (s * 0.090, 0.130, 0.612), (s * 0.045, 0.142, 0.600), (s * 0.012, 0.165, 0.590)], 16), np.interp(np.linspace(0, 1, 16), (0, 0.2, 0.7, 1), (0.0075, 0.0055, 0.0055, 0.0085)), 9), BONES[0]))
        model += between(list(long_bone(0.300, 0.0098, True, 2)), elbow, shoulder, 0.4 if s < 0 else 2.7)
        off = np.array([0.012 * s, 0.004, 0.004])
        model += between(list(long_bone(0.215, 0.0062, False, 3)), wrist + off, elbow + off, 0.2) + between(list(long_bone(0.215, 0.0058, False, 4)), wrist - off, elbow - off, 1.9)
        model += hand(wrist, knuckles, -s, 0.42, 3 + s)
        hip, knee, ankle = np.array([s * 0.094, 0.150, 0.092]), np.array([s * 0.172, 0.548, 0.304 + 0.050 * s]), np.array([s * 0.204, 0.884, 0.052])
        long = float(np.linalg.norm(hip - knee))
        model += between(list(long_bone(round(long, 3), 0.0135, True, 5)), knee - (0, 0.004, 0.006), hip, math.pi if s > 0 else 0.0)
        shin = float(np.linalg.norm(knee - ankle))
        model += between(list(long_bone(round(shin, 3), 0.0118, False, 6)), ankle, knee + (0, 0.010, -0.016), 0.5) + between(list(long_bone(round(0.94 * shin, 3), 0.0058, False, 7)), ankle + (s * 0.026, -0.004, 0.006), knee + (s * 0.028, 0.030, -0.050), 1.2)
        model.append(Part(moved(bumpy((0.021, 0.013, 0.022), (0, 0, 0), 0.10, 3, 9, 13), knee + (0, 0.022, 0.028), 0, 0, -0.7), BONES[0]))
        model += foot(ankle + (0, 0.014, 0.0), (s * 0.236, 0.940, 0.160 if s > 0 else 0.132), -s, 5 + s)
    return merged(model)


def remains(wide: float, deep: float, seed: int, head: bool = True) -> Model:
    """What is left in an open grave after many years: a skull, a few long bones, a rib or two, and dust. It lies on z = 0 around x = 0 with its front at y = deep."""
    rng, model = np.random.default_rng([seed, 23]), []
    for k in range(5):
        long, t = ((0.31, 0.0088), (0.25, 0.0056), (0.33, 0.0096), (0.22, 0.0050), (0.28, 0.0078))[k]
        a = rng.uniform(-0.42, 0.42) + (math.pi if rng.random() < 0.5 else 0)
        x, y, z = rng.uniform(-0.5, 0.5) * max(wide - long - 0.10, 0.02), rng.uniform(0.35, 0.72) * deep, 1.4 * t + 0.021 * (k // 2)
        half = 0.5 * long * np.array([math.cos(a), math.sin(a), 0.10 * rng.normal()])
        half[1] *= 0.55
        model += between(list(long_bone(long, t, k in (0, 2), k)), (x, y, z) - half, (x, y, z) + half, rng.uniform(0, 6))
    model.append(Part(join(*(moved(_rib(1, 0.10, 0.075, 0, 0, 0.02, 0.9), (rng.uniform(-0.3, 0.3) * wide, 0.5 * deep, 0.008), rng.uniform(0, 6)) for _ in range(3))), BONES[1]))
    if head:
        at = rng.uniform(-0.22, 0.22) * wide
        model += placed(list(skull(None if seed % 2 else 0.05)), (at, 0.50 * deep, 0.004 if seed % 3 else 0.030), rng.uniform(-0.35, 0.35), rng.uniform(-0.12, 0.12), 0.06)
    x, y = rng.uniform(-0.46, 0.46, 60) * wide, rng.uniform(0.15, 0.95, 60) * deep
    model.append(Part(join(*(moved(bumpy((r, 0.8 * r, 0.6 * r), (0, 0, 0.4 * r), 0.4, k % 7, 4, 6), (a, b, 0)) for k, (a, b, r) in enumerate(zip(x, y, rng.uniform(0.0015, 0.006, 60))))), BONES[2]))
    older = {BONES[0]: BONES[1], BONES[1]: OLDER, BONES[2]: BONES[2]}
    dust = np.stack(np.meshgrid(np.linspace(-0.5, 0.5, 40) * wide, np.linspace(0.02, 0.98, 16) * deep), axis=-1)
    flat = np.column_stack([dust.reshape(-1, 2), np.zeros(640)])
    high = 0.004 + 0.007 * humps(flat, 0.11, seed) + 0.003 * humps(flat, 0.03, seed + 2)
    model.append(Part(net((flat + high[:, None] * (0, 0, 1)).reshape(16, 40, 3)), DUST))
    return merged([Part(mesh, older.get(colour, colour)) for mesh, colour in model])


# ---------------------------------------------------------------- stone


@cache
def slab(x: float, y: float, line: tuple, step: float, seed: int, corners: tuple = (), wide: float = 1.5, worn: float = 1.0) -> Skin:
    """An old one, half so wide and deep, that lies on z = 0. `line` says how far out its moulding reaches at which height. Its edges
    are chipped, and pieces of it are gone at `corners`, each a place and a size."""
    out, z = np.array(line).T

    def whole(p):
        ledge = np.interp(p[:, 2], z, out)
        three = np.sort(np.column_stack([np.abs(p[:, 0]) - x - ledge, np.abs(p[:, 1]) - y - ledge, p[:, 2] - z[-1]]), axis=1)
        return np.maximum(three[:, 2], -p[:, 2]) + worn * (0.0050 * np.exp(-(three[:, 2] - three[:, 1]) / 0.006) * (0.45 + 0.75 * humps(p, 0.07, seed, 2)).clip(0, 1.3) + 0.0012 * humps(p, 0.06, seed + 4))

    reach = float(out.max()) + 2.2 * step
    return carved(chipped(whole, corners, seed + 7), (-x - reach, -y - reach, -2.2 * step), (x + reach, y + reach, z[-1] + 2.2 * step), step, 1, 0.45, wide)


def upright_slab(outline, thick: float, step: float, seed: int, wide: float = 1.2) -> Skin:
    """The same as a stone that stands: an outline of points (x, z), rounded and worn. It looks along y, and its middle is at y = 0."""
    p = np.asarray(outline, dtype=float)
    a, way = p, np.roll(p, -1, axis=0) - p

    def flat(q):  # how far from the outline, below 0 inside
        off = q[:, None] - a
        t = np.clip((off * way).sum(axis=2) / np.maximum((way**2).sum(axis=1), 1e-12), 0, 1)
        far = np.linalg.norm(off - t[..., None] * way, axis=2).min(axis=1)
        x0, z0, x1, z1 = a[:, 0], a[:, 1], a[:, 0] + way[:, 0], a[:, 1] + way[:, 1]
        cross = ((z0 > q[:, 1:2]) != (z1 > q[:, 1:2])) & (q[:, :1] < (x1 - x0) * (q[:, 1:2] - z0) / np.where(z1 == z0, 1e-9, z1 - z0) + x0)
        return np.where(cross.sum(axis=1) % 2, -far, far)

    def whole(q):
        one, two = flat(q[:, [0, 2]]), np.abs(q[:, 1]) - thick / 2
        high, low = np.maximum(one, two), np.minimum(one, two)
        return high + 0.0045 * np.exp(-(high - low) / 0.006) * (0.4 + 0.8 * humps(q, 0.05, seed, 2)).clip(0, 1.3) + 0.0014 * humps(q, 0.05, seed + 4)

    (x0, z0), (x1, z1) = p.min(axis=0), p.max(axis=0)
    r = 2.2 * step
    return carved(whole, (x0 - r, -thick / 2 - r, z0 - r), (x1 + r, thick / 2 + r, z1 + r), step, 1, 0.45, wide)


def arch(half: float, spring: float, rise: float, foot: float = 0.0, n: int = 11) -> np.ndarray:
    """The outline of a pointed arch, from its left foot to its right one."""
    r = (half**2 + rise**2) / (2 * half)
    a = np.linspace(0, math.asin(min(rise / r, 1.0)), n)
    left = np.column_stack([r - half - r * np.cos(a), spring + r * np.sin(a)])
    return np.vstack([[(-half, foot)], left, left[::-1][1:] * (-1, 1), [(half, foot)]])


def _strip(a, b) -> Mesh:
    """The skin between two lines of equally many points. It looks up if the first one is ahead, and both run to the right."""
    n = len(a)
    i = np.arange(n - 1)
    return np.vstack([a, b]), np.vstack([np.column_stack([i, i + 1, n + i + 1]), np.column_stack([i, n + i + 1, n + i])])


ROLL = np.array([(-0.004, -0.004), (-0.004, 0.006), (0.000, 0.011), (0.007, 0.012), (0.012, 0.008), (0.014, 0.003), (0.020, 0.003), (0.022, -0.004)])  # around an arch: how far outside its line, and out


def arcade(x0: float, x1: float, z0: float, z1: float, bays: int, y: float, deep: float, stone: Paint, behind: Paint) -> Model:
    """Blind arches on small columns in a wall that looks along y. Its front is at y, and the fields in the arches lie `deep` behind it."""
    w = (x1 - x0) / bays
    half, spring = 0.5 * w - 0.026, z0 + 0.52 * (z1 - z0)
    rise = min(1.2 * half, z1 - spring - 0.030)
    line = arch(half, spring, rise, z0)
    m = len(line) // 2
    u = np.linspace(0, 1, m)
    left = np.vstack([[(-w / 2, z0)], np.column_stack([np.where(u < 0.5, -w / 2, -w / 2 + w * (u - 0.5)), np.where(u < 0.5, spring + (z1 - spring) * 2 * u, z1)])])
    outer = np.vstack([left, left[::-1][1:] * (-1, 1)])
    at = lambda p, d: np.column_stack([p[:, 0], np.full(len(p), d), p[:, 1]])
    lobe = lambda x, z, a, b: _bend(x, z, 0.40 * half, 0.40 * half, a, b)
    leaf = np.array([(-0.97 * half, spring - 0.030), *lobe(-0.56 * half, spring - 0.004, 180, 35), *lobe(0, spring + 0.42 * rise, 205, -25), *lobe(0.56 * half, spring - 0.004, 145, 0), (0.97 * half, spring - 0.030)])  # a clover leaf in the head of the arch
    r = 0.42 * half
    rose = [moved(bumpy((0.40 * r, 0.010, 0.24 * r), (0.52 * r, 0, 0), 0.10, k, 6, 10), (0, y - deep + 0.004, z0 + 0.62 * (spring - z0)), 0, -k * math.tau / 6 - 0.3) for k in range(6)] + [moved(bumpy((0.20 * r, 0.013, 0.20 * r), (0, 0, 0), 0.10, 9, 6, 10), (0, y - deep + 0.004, z0 + 0.62 * (spring - z0)))]
    column = [(0.0, z0), (0.027, z0), (0.027, z0 + 0.016), (0.020, z0 + 0.022), (0.023, z0 + 0.030), (0.0145, z0 + 0.038), (0.0140, spring - 0.050), (0.0185, spring - 0.046), (0.0150, spring - 0.040), (0.0190, spring - 0.022), (0.0275, spring - 0.012), (0.0275, spring + 0.002), (0.0, spring + 0.002)]
    fronts, backs = [], []
    for k in range(bays):
        x = x0 + w * (k + 0.5)
        some = [_strip(at(outer, y), at(line, y)), _strip(at(line, y), at(line, y - deep)), moved(edging(line, ROLL), (0, y, 0)),
                moved(edging(leaf, 0.62 * ROLL), (0, y - 0.55 * deep, 0)), *rose]
        fronts += [moved(mesh, (x, 0, 0)) for mesh in some]
        backs.append(moved(tiled([line], depth=y - deep), (x, 0, 0)))
    fronts += [moved(turned(column, 14), (x0 + w * k, y + 0.002, 0)) for k in range(bays + 1)]
    return [Part(join(*fronts), stone), Part(join(*backs), behind)]


def _bend(x, z, a, b, start, end) -> list[tuple[float, float]]:
    t = np.radians(np.linspace(start, end, max(5, round(abs(end - start) / 15))))
    return [*zip(x + a * np.cos(t), z + b * np.sin(t))]


_BOWL = [(0.12, 1), *_bend(0.28, 0.74, 0.24, 0.26, 90, -90), (0.12, 0.48)]
_SIX = [[(0.44, 0.98), (0.30, 0.90), (0.15, 0.66), (0.07, 0.40), *_bend(0.30, 0.29, 0.23, 0.29, 170, 530)]]
_ROMAN = {  # how wide a letter is, the strokes of the chisel, and where a stroke ends in a small foot
    " ": (0.30, [], []), "A": (0.70, [[(0.03, 0), (0.35, 1)], [(0.33, 1), (0.66, 0)], [(0.13, 0.34), (0.54, 0.34)]], [(0.03, 0), (0.67, 0)]),
    "B": (0.60, [[(0.12, 0), (0.12, 1)], [(0.12, 1), *_bend(0.27, 0.76, 0.21, 0.24, 90, -90), (0.12, 0.52)], [(0.12, 0.52), *_bend(0.29, 0.26, 0.26, 0.26, 90, -90), (0.12, 0)]], [(0.12, 0), (0.12, 1)]),
    "C": (0.76, [_bend(0.43, 0.5, 0.39, 0.5, 48, 312), [(0.70, 0.90), (0.70, 0.74)], [(0.70, 0.10), (0.70, 0.24)]], []), "D": (0.80, [[(0.12, 0), (0.12, 1)], [(0.12, 1), *_bend(0.34, 0.5, 0.40, 0.5, 90, -90), (0.12, 0)]], [(0.12, 0), (0.12, 1)]),
    "E": (0.58, [[(0.12, 0), (0.12, 1)], [(0.12, 1), (0.50, 1), (0.50, 0.86)], [(0.12, 0.52), (0.42, 0.52)], [(0.12, 0), (0.52, 0), (0.52, 0.15)]], [(0.12, 0), (0.12, 1)]), "F": (0.54, [[(0.12, 0), (0.12, 1)], [(0.12, 1), (0.50, 1), (0.50, 0.86)], [(0.12, 0.52), (0.42, 0.52)]], [(0.12, 0), (0.12, 1)]),
    "G": (0.80, [_bend(0.43, 0.5, 0.39, 0.5, 48, 308), [(0.70, 0.90), (0.70, 0.74)], [(0.69, 0.42), (0.69, 0.08)]], [(0.69, 0.42)]), "H": (0.80, [[(0.12, 0), (0.12, 1)], [(0.66, 0), (0.66, 1)], [(0.12, 0.52), (0.66, 0.52)]], [(0.12, 0), (0.12, 1), (0.66, 0), (0.66, 1)]),
    "I": (0.24, [[(0.12, 0), (0.12, 1)]], [(0.12, 0), (0.12, 1)]), "J": (0.30, [[(0.18, 1), (0.18, 0.08), (0.12, -0.10), (0.0, -0.18)]], [(0.18, 1)]), "K": (0.70, [[(0.12, 0), (0.12, 1)], [(0.60, 1), (0.14, 0.46)], [(0.24, 0.56), (0.66, 0)]], [(0.12, 0), (0.12, 1), (0.60, 1), (0.66, 0)]),
    "L": (0.56, [[(0.12, 0), (0.12, 1)], [(0.12, 0), (0.52, 0), (0.52, 0.16)]], [(0.12, 0), (0.12, 1)]), "M": (0.94, [[(0.08, 0), (0.17, 1)], [(0.17, 1), (0.46, 0.04)], [(0.46, 0.04), (0.76, 1)], [(0.76, 1), (0.84, 0)]], [(0.08, 0), (0.84, 0)]),
    "N": (0.82, [[(0.12, 0), (0.12, 1)], [(0.12, 1), (0.69, 0)], [(0.69, 0), (0.69, 1)]], [(0.12, 0), (0.69, 1)]), "O": (0.88, [_bend(0.44, 0.5, 0.40, 0.5, 0, 360)], []), "P": (0.58, [[(0.12, 0), (0.12, 1)], _BOWL], [(0.12, 0), (0.12, 1)]),
    "Q": (0.88, [_bend(0.44, 0.5, 0.40, 0.5, 0, 360), [(0.48, 0.12), (0.88, -0.16)]], []), "R": (0.68, [[(0.12, 0), (0.12, 1)], _BOWL, [(0.30, 0.48), (0.64, 0)]], [(0.12, 0), (0.12, 1), (0.64, 0)]), "S": (0.56, [[*_bend(0.28, 0.745, 0.20, 0.255, 38, 262), *_bend(0.27, 0.255, 0.22, 0.255, 80, -142)]], []),
    "T": (0.66, [[(0.33, 0), (0.33, 1)], [(0.03, 0.85), (0.03, 1), (0.63, 1), (0.63, 0.85)]], [(0.33, 0)]), "U": (0.78, [[(0.12, 1), (0.12, 0.32), *_bend(0.39, 0.32, 0.27, 0.32, 180, 360), (0.66, 1)]], [(0.12, 1), (0.66, 1)]), "V": (0.70, [[(0.04, 1), (0.36, 0)], [(0.34, 0), (0.66, 1)]], [(0.04, 1), (0.66, 1)]),
    "W": (1.04, [[(0.04, 1), (0.29, 0)], [(0.28, 0), (0.52, 1)], [(0.51, 1), (0.77, 0)], [(0.76, 0), (1.00, 1)]], [(0.04, 1), (1.00, 1)]), "X": (0.70, [[(0.05, 1), (0.65, 0)], [(0.62, 1), (0.05, 0)]], [(0.05, 1), (0.65, 0), (0.62, 1), (0.05, 0)]), "Y": (0.68, [[(0.04, 1), (0.34, 0.5), (0.34, 0)], [(0.64, 1), (0.34, 0.5)]], [(0.04, 1), (0.64, 1), (0.34, 0)]),
    "Z": (0.62, [[(0.06, 0.86), (0.06, 1), (0.56, 1)], [(0.56, 1), (0.05, 0)], [(0.05, 0), (0.58, 0), (0.58, 0.14)]], []), "0": (0.62, [_bend(0.31, 0.5, 0.25, 0.5, 0, 360)], []), "1": (0.34, [[(0.03, 0.82), (0.18, 0.99), (0.18, 0)]], [(0.18, 0)]),
    "2": (0.58, [[*_bend(0.28, 0.74, 0.21, 0.26, 165, -25), (0.05, 0.0), (0.53, 0), (0.53, 0.14)]], []), "3": (0.54, [[*_bend(0.25, 0.77, 0.19, 0.23, 150, -90), *_bend(0.25, 0.27, 0.23, 0.27, 85, -150)]], []), "4": (0.60, [[(0.42, 0), (0.42, 1), (0.03, 0.30), (0.56, 0.30)]], [(0.42, 0)]),
    "5": (0.56, [[(0.47, 1), (0.15, 1), (0.11, 0.55), *_bend(0.25, 0.30, 0.24, 0.30, 105, -145)]], []), "6": (0.60, _SIX, []), "7": (0.54, [[(0.04, 0.86), (0.04, 1), (0.50, 1), (0.20, 0)]], []), "8": (0.58, [_bend(0.29, 0.76, 0.19, 0.24, 0, 360), _bend(0.29, 0.265, 0.24, 0.265, 0, 360)], []),
    "9": (0.60, [[(0.60 - x, 1 - z) for x, z in stroke] for stroke in _SIX], []),
}


def roman(words: str, high: float, at=(0.0, 0.0, 0.0), arched: float = 0.0) -> Mesh:
    """Capitals of a stonecutter that look along y, with the middle of their lower edge at a place. His broad pen gives them thick and
    thin strokes. `arched` lifts the middle of the line over its ends."""
    space, wide, thin = 0.14, 0.125 * np.array([math.cos(0.32), math.sin(0.32)]), 0.040 * np.array([-math.sin(0.32), math.cos(0.32)])
    long, x, quads = sum(_ROMAN[k][0] + space for k in words) - space, 0.0, []
    for k in words:
        size, strokes, feet = _ROMAN[k]
        for p in map(np.array, strokes):
            quads += [(a - pen / 2, b - pen / 2, b + pen / 2, a + pen / 2) + np.array([x, 0]) for a, b in zip(p, p[1:]) for pen in (wide, thin)]
        for u, v in feet:
            low, tall = (v - 0.018, v + 0.030) if v < 0.7 else (v - 0.030, v + 0.018)
            quads.append(np.array([(x + u - 0.135, low), (x + u + 0.135, low), (x + u + 0.095, tall), (x + u - 0.095, tall)] if v < 0.7 else [(x + u - 0.095, low), (x + u + 0.095, low), (x + u + 0.135, tall), (x + u - 0.135, tall)]))
        x += size + space
    q = np.array(quads)
    area = (q * np.roll(q[:, :, ::-1], -1, axis=1) * (1, -1)).sum(axis=(1, 2))
    q[area < 0] = q[area < 0][:, ::-1]
    v = np.stack([-(q[:, :, 0] - long / 2) * high, 0 * q[:, :, 0], q[:, :, 1] * high + arched * (1 - (2 * q[:, :, 0] / long - 1) ** 2)], axis=2)
    first = 4 * np.arange(len(q))[:, None]
    return v.reshape(-1, 3) + np.asarray(at, dtype=float), np.vstack([first + (0, 1, 2), first + (0, 2, 3)])


def cut_in(words: str, high: float, at, light: Paint, arch_: float = 0.0) -> Model:
    """Words that were cut into a stone that looks along y: their dark ground, and the lower edge on which light falls."""
    x, y, z = at
    return [Part(roman(words, high, (x - 0.018 * high, y, z - 0.022 * high), arch_), light), Part(roman(words, high, (x, y + 0.0006, z), arch_), INK)]


@cache
def shield(wide: float, stone: Paint) -> tuple[Part, ...]:
    """The arms of the family, carved: a chevron and three stars. Its middle is on the origin, and it looks along y."""
    a = np.linspace(0, 1, 9)
    right = np.column_stack([0.5 * wide * np.cos(1.35 * a) ** 0.8, 0.30 * wide - 0.98 * wide * np.sin(math.pi / 2 * a) * a**0.25])
    outline = np.vstack([[(0.5 * wide, 0.55 * wide)], right[:-1], [(0, -0.68 * wide)], right[:-1][::-1] * (-1, 1), [(-0.5 * wide, 0.55 * wide)]])
    chevron = [[(s * x, z) for x, z in ((0, 0.16 * wide), (0.40 * wide, -0.16 * wide), (0.40 * wide, -0.02 * wide), (0, 0.30 * wide))][::s] for s in (1, -1)]
    star = lambda x, z, r: [(x + (r if k % 2 else 0.42 * r) * math.sin(k * math.pi / 5 + math.pi / 5), z + (r if k % 2 else 0.42 * r) * math.cos(k * math.pi / 5 + math.pi / 5)) for k in range(10)]
    body = upright_slab(outline[::-1], 0.030, 0.0075, 4, 0.8)
    raised = [moved(upright(p[::-1] if k > 1 else p, 0.004), (0, 0.017, 0)) for k, p in enumerate((*chevron, star(-0.25 * wide, 0.36 * wide, 0.10 * wide), star(0.25 * wide, 0.36 * wide, 0.10 * wide), star(0, -0.34 * wide, 0.11 * wide)))]
    return Part(body, stone), Part(join(*raised), stone)


def _gown(p: np.ndarray) -> np.ndarray:
    """What he wears: close at the chest, and in folds that get deeper towards the feet."""
    x, xs = p[:, 0], (-0.62, -0.555, -0.46, -0.22, 0.05, 0.35, 0.60, 0.745)
    w, h = np.interp(x, xs, (0.075, 0.172, 0.200, 0.176, 0.170, 0.160, 0.160, 0.178)), np.interp(x, xs, (0.075, 0.098, 0.124, 0.114, 0.100, 0.090, 0.088, 0.100))
    a = np.arctan2(p[:, 2] / h, p[:, 1] / w)
    turn = a + 0.10 * np.sin(3 * a + 1.0 + 1.5 * x) + 0.05 * np.sin(7 * a + 3.0 * x)
    deep = np.interp(x, (-0.40, -0.18, -0.10, 0.25, 0.74), (0.003, 0.004, 0.010, 0.015, 0.021))
    far = (np.hypot(p[:, 1] / w, p[:, 2] / h) - 1) * np.minimum(w, h) - deep * (np.abs(np.sin(5.5 * turn)) ** 0.8 - 0.45)
    belt = 0.008 * np.clip(1.6 - np.abs(x + 0.165) / 0.012, 0, 1)
    return np.maximum(far - belt, np.maximum(-0.62 - x, x - 0.745 - 0.010 * np.sin(5.5 * turn)))


@cache
def sleeper(tones: tuple[Paint, ...]) -> tuple[Part, ...]:
    """The lord of the house as he was carved for the lid of his grave: along x with his head at -x, on z = 0, his hands folded
    and his sword at his side, a cushion under his head and a dog at his feet."""
    arms, hands = [], []
    ahead, up = np.array([-0.90, 0, 0.43]), np.array([0.43, 0, 0.90])
    for s in (1, -1):
        arms += chain([(-0.505, s * 0.170, 0.068), (-0.340, s * 0.198, 0.066), (-0.175, s * 0.188, 0.066)], [0.062, 0.056, 0.052])
        arms += chain([(-0.175, s * 0.188, 0.066), (-0.245, s * 0.110, 0.108), (-0.300, s * 0.040, 0.118)], [0.054, 0.050, 0.044])
        wrist = np.array([-0.300, s * 0.021, 0.120])
        hands += [limb(wrist - 0.02 * ahead + (0, s * 0.010, 0), wrist + 0.03 * ahead, 0.022, 0.019), egg((0.046, 0.0115, 0.036), wrist + 0.055 * ahead - (0, s * 0.009, 0), lean=-0.446)]
        for k in range(4):
            root = wrist + 0.085 * ahead + (0.0165 * (k - 1.5)) * up - (0, s * 0.0115, 0)
            hands.append(limb(root, root + (0.076, 0.086, 0.082, 0.062)[k] * ahead, 0.0092, 0.0070))
        hands.append(limb(wrist + 0.03 * ahead + 0.030 * up - (0, s * 0.006, 0), wrist + 0.085 * ahead + 0.040 * up - (0, s * 0.012, 0), 0.0095, 0.0075))
    shoes = [soft(0.02, *chain([(0.70, s * 0.058, 0.050), (0.765, s * 0.062, 0.052), (0.785, s * 0.074, 0.150)], [0.040, 0.041, 0.022])) for s in (1, -1)]
    dog = soft(0.022, egg((0.050, 0.120, 0.052), (0.862, -0.010, 0.050)), egg((0.044, 0.052, 0.050), (0.866, -0.105, 0.062)), egg((0.036, 0.040, 0.036), (0.850, 0.112, 0.104)), egg((0.020, 0.030, 0.018), (0.838, 0.148, 0.094)), limb((0.856, 0.080, 0.070), (0.852, 0.105, 0.095), 0.036, 0.030),
               *(limb((0.838 + 0.03 * k, 0.090, 0.022), (0.830 + 0.03 * k, 0.175, 0.018), 0.017, 0.015) for k in (0, 1)), *(limb((0.850 + 0.022 * s, 0.100, 0.128), (0.850 + 0.040 * s, 0.092, 0.092), 0.010, 0.013) for s in (1, -1)), *chain([(0.880, -0.140, 0.040), (0.850, -0.175, 0.030), (0.820, -0.160, 0.026)], [0.014, 0.011, 0.008]))
    body = either(soft(0.030, _gown, *arms), *shoes)
    model: Model = []
    for field, low, high, step, wide in ((body, (-0.66, -0.29, 0.0), (0.83, 0.29, 0.215), 0.0125, 1.0), (soft(0.006, *hands), (-0.52, -0.07, 0.06), (-0.24, 0.07, 0.24), 0.0060, 1.0), (dog, (0.78, -0.215, 0.0), (0.935, 0.215, 0.165), 0.0095, 1.0)):
        rough = lambda p, field=field: field(p) + 0.0010 * humps(p, 0.05, 3)
        model += aged(carved(rough, low, high, step, 1, 0.5, wide), grime(rough, 5, 0.25, 0.022, 0.0), tones, (0.30, 0.62))
    for at, size, turn in (((-0.760, 0.0, 0.020), (0.115, 0.205, 0.024), 0.0), ((-0.745, 0.0, 0.052), (0.105, 0.150, 0.020), 0.03)):
        model.append(Part(moved(cushion(*size), at, turn), tones[0]))
        model.append(Part(join(*(moved(moved(turned([(0.0, -0.026), (0.013, -0.024), (0.010, -0.004), (0.006, 0.0), (0.009, 0.006), (0.0, 0.012)], 9), lean=-1.75), (x * size[0] * 0.97 + at[0], y * size[1] * 0.97, at[2]), math.atan2(y, x)) for x in (1, -1) for y in (1, -1))), tones[1]))
    head = []
    for mesh, _ in scan("marble_bust_01", back=False):
        kept = parted(mesh, 0.222 - np.asarray(mesh[0])[:, 2])[0]
        v, n = np.asarray(kept[0]), kept.normals
        middle = float(np.median(v[:, 0]))
        head.append(Skin(np.column_stack([-0.845 + 0.86 * (0.515 - v[:, 2]), -0.86 * (v[:, 0] - middle), 0.086 + 0.86 * v[:, 1]]), kept[1], kept.uv, np.column_stack([-n[:, 2], -n[:, 0], n[:, 1]])))
    sword = [moved(moved(moved(scaled(mesh, 0.61), lean=math.pi / 2), roll=0.96), (-0.075, 0.150, 0.082), -0.03) for mesh, _ in scan("antique_estoc", back=False)]
    for mesh in (*head, *sword):
        model += art.on_all_sides(mesh, tones[0])
    return tuple(merged(model))


def cloth_over(x: float, y0: float, y1: float, h: float, drop: float, colour: Paint, gold: Paint) -> tuple[Model, np.ndarray]:
    """A cloth that lies on an altar and hangs down in front of it, with a border and a cross of gold thread, and its lower edge."""
    long = y1 - y0

    def at(u, v, off=0.0):
        """u across from -1 to 1, v in metres from its back edge."""
        u, v = np.broadcast_arrays(np.asarray(u, dtype=float), np.asarray(v, dtype=float))
        down, r = v - long + 0.008, 0.008
        turn = np.clip(down / r, 0, math.pi / 2)
        hang = np.maximum(down - r * math.pi / 2, 0)
        wave = np.minimum(hang / 0.10, 1.0) * (0.0075 * np.sin(9.0 * u + 0.7) + 0.0045 * np.sin(17.0 * u + 2.0) + 0.009)
        lie = 0.0022 + 0.0007 * np.sin(11 * u + 14 * v) * (down < 0)
        flat = np.minimum(v, long - 0.008)
        return np.stack([x * u * (1 - 0.04 * np.minimum(hang / 0.3, 1)), y0 + flat + (r + lie + off) * np.sin(turn) + wave, h - r + (r + lie + off) * np.cos(turn) - hang], axis=-1)

    vs = np.concatenate([np.linspace(0, long - 0.010, 12), long - 0.008 + 0.0126 * np.linspace(0, 1, 7), np.linspace(long + 0.012, long + drop, 14)])
    us = np.linspace(-1, 1, 61)
    strip = lambda a, b, c, d, n, k: net(at(np.linspace(a, b, n)[None, :], (np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(vs)), vs) if c is None else np.linspace(c, d, k))[:, None], 0.0007))
    end = long + drop
    borders = [strip(-1, 1, end - 0.036, end - 0.012, 61, 3), strip(-1, 1, end - 0.052, end - 0.046, 61, 2), strip(-0.985, -0.93, None, None, 3, 33), strip(0.93, 0.985, None, None, 3, 33)]
    cross = [strip(-0.045, 0.045, end - 0.245, end - 0.075, 5, 10), strip(-0.20, 0.20, end - 0.205, end - 0.183, 13, 3)]
    model = [Part(net(at(us[None, :], vs[:, None])), colour), Part(join(*borders, *cross), gold)]
    return model, at(us, np.full(61, end))


def rib_line(at: float, stones: int = 9) -> np.ndarray:
    """The line of a rib under the ceiling, as points (x, z)."""
    x = np.linspace(-2.93, 2.93, 6 * stones + 1)
    return np.column_stack([x, 2.52 - 0.72 * (np.abs(x) / 2.92) ** 5])


RIB = [(-0.115, 0.075), (-0.115, 0.055), (-0.055, 0.020), (-0.050, -0.012), (-0.030, -0.045), (0.0, -0.055), (0.030, -0.045), (0.050, -0.012), (0.055, 0.020), (0.115, 0.055), (0.115, 0.075)]  # across and up


def ribs(stones: tuple[Paint, ...], seed: int = 0) -> Model:
    """The ribs of a vault: each of a dozen cut stones on two consoles, and a carved boss where they cross."""
    rng, model = np.random.default_rng([seed, 29]), []
    section = np.array(RIB)
    for turn in (0.0, math.pi / 2):
        for at in (-1.45, 1.45):
            line = rib_line(at, 11)
            way = np.gradient(line, axis=0)
            way /= np.linalg.norm(way, axis=1, keepdims=True)
            up = np.column_stack([-way[:, 1], way[:, 0]])
            low = 0.004 if turn else 0.0
            for k in range(11):
                part = slice(6 * k, 6 * k + 7)
                p, u, w = line[part].copy(), up[part], way[part]
                p[0] += 0.0022 * w[0]
                p[-1] -= 0.0022 * w[-1]
                push = rng.uniform(-0.0015, 0.0015)
                rings = np.stack([np.column_stack([p[:, 0] + h * u[:, 0], np.full(7, at + a + push), p[:, 1] + h * u[:, 1] - low]) for a, h in section], axis=1)
                model.append(Part(moved(swept(rings[:, ::-1]), yaw=turn), stones[rng.integers(len(stones))]))
            for s in (1, -1):
                console = [(0.0, -0.30), (0.030, -0.285), (0.045, -0.25), (0.040, -0.23), (0.075, -0.16), (0.085, -0.10), (0.082, -0.085), (0.115, -0.05), (0.125, -0.02), (0.125, 0.0), (0.0, 0.0)]
                body = moulding(console, -0.125, 0.125)
                model.append(Part(moved(body, _wall(at, s, turn, 1.885), _facing(s, turn)), stones[0]))
    for x in (-1.45, 1.45):
        for y in (-1.45, 1.45):
            z = 2.52 - 0.72 * (1.45 / 2.92) ** 5 - 0.055
            model.append(Part(moved(turned([(0.0, -0.060), (0.030, -0.058), (0.040, -0.045), (0.060, -0.052), (0.085, -0.040), (0.098, -0.015), (0.092, 0.010), (0.092, 0.060), (0.0, 0.060)], 36), (x, y, z)), stones[-1]))
            model.append(Part(join(*(moved(bumpy((0.026, 0.013, 0.010), (0.052, 0, 0), 0.12, k, 6, 10), (x, y, z - 0.050), k * math.tau / 8) for k in range(8))), stones[-1]))
    return merged(model)


def _wall(at: float, s: int, turn: float, z: float):
    return (-at, s * 2.945, z) if turn else (s * 2.945, at, z)


def _facing(s: int, turn: float) -> float:
    """Towards the middle of the room, for what looks along y."""
    return (math.pi if s > 0 else 0.0) if turn else (math.pi / 2 if s > 0 else -math.pi / 2)


# ---------------------------------------------------------------- iron


@cache
def railing(wide: float, high: float, bars: int, iron: Paint, seed: int = 0) -> tuple[Part, ...]:
    """A low fence of wrought iron around a grave, with points like lilies, scrolls between its bars, and rust. It looks along y."""
    rng, metal, rusty = np.random.default_rng([seed, 31]), [], []
    point = turned([(0.0, 0.0), (0.0095, 0.004), (0.0110, 0.012), (0.0070, 0.018), (0.0062, 0.024), (0.0130, 0.046), (0.0100, 0.066), (0.0042, 0.088), (0.0006, 0.104), (0.0, 0.105)], 10)
    xs = np.linspace(-wide / 2, wide / 2, bars)
    for k, x in enumerate(xs):
        lean = rng.normal(0, 0.012) + (0.10 if k == 3 else 0.0)
        thick = 0.0125 if k in (0, bars - 1) else 0.0075
        metal.append(moved(_slab(-thick, thick, -thick, thick, 0.0, high - 0.10, 0.002), (x, 0, 0), 0, lean))
        metal.append(moved(moved(point, (0, 0, high - 0.105)), (x, 0, 0), 0, lean))
        rusty.append(moved(turned([(0.0, 0.0), (2.4 * thick, 0.0), (2.0 * thick, 0.012), (1.3 * thick, 0.020), (0.0, 0.020)], 10), (x, 0, 0)))
    for z in (0.13, 0.62 * high + 0.05, high - 0.135):
        metal.append(_slab(-wide / 2, wide / 2, -0.0045, 0.0045, z - 0.012, z + 0.012, 0.001))
    t = np.linspace(0, 1, 26)
    for a, b in zip(xs, xs[1:]):
        middle, r = (a + b) / 2, 0.30 * (b - a)
        z = (0.62 * high + 0.05 + high - 0.135) / 2
        for s in (1, -1):
            turn = 2.6 * math.pi * t
            size = r * (1.0 - 0.80 * t)
            line = np.column_stack([middle + s * (0.02 * r + size * np.cos(turn) * 0.9), np.zeros(26), z + s * (0.55 * r) + s * size * np.sin(turn)])
            metal.append(tube(line, np.linspace(0.0036, 0.0024, 26), 6))
    return Part(join(*metal), iron), Part(join(*rusty), RUST)
