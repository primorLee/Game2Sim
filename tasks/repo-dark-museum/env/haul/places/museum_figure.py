"""What is seen of the Listener: a tall thin figure in a heavy old gown, on the round pedestal of a statue. Its hands are dry
skin, and its neck goes on into the dented horn of a gramophone. It looks along +x.

Its clothes are cloth that has really fallen: nets of threads that hang on a body until they lie still (see `_hung`). That
takes some seconds, so what comes of it is kept beside the photographs.
"""

from __future__ import annotations

import hashlib
import inspect
import math
import os
from collections.abc import Callable, Sequence
from functools import cache
from zipfile import BadZipFile

import numpy as np
from scipy.ndimage import map_coordinates

from haul.fine import humps
from haul.forms import curve
from haul.hardware import screw, sheet
from haul.paint import Paint, paint
from haul.places.museum_art import digit
from haul.shapes import Mesh, Model, Part, Skin, cylinder, join, moved, tube
from haul.shapes import parted as split_by
from haul.small_goods import blended, cast, hollows, laid, lumps, many, polar, refined, skin, spun, strands
from haul.stuff import ROOT, _noise, real
from haul.things import ball


def _between(name: str, codes: Sequence[str], count: int, **more) -> list[Paint]:
    """One photograph in many colours that go over into each other, so that one does not see where one ends."""
    c = np.array([[int(code[i : i + 2], 16) for i in (0, 2, 4)] for code in codes])
    t = np.linspace(0, len(c) - 1, count)
    return [real(name, "".join(f"{round(np.interp(x, range(len(c)), c[:, k])):02x}" for k in range(3)), **more) for x in t]


CLOTH = _between("rough_linen", ("5d5446", "4a4236", "38322a", "28241e"), 9, wide=0.30, rough=0.96, bump=2.2)  # from where it is worn thin to where it is filthy
CORD = real("rough_linen", "6b5b41", wide=0.08, rough=0.95, bump=1.5)
FLESH = _between("leather_white", ("917d68", "7c6654", "5f4b3e", "432f27"), 9, wide=0.13, rough=0.66, bump=1.6)
NAIL = real("leather_white", "6e5c40", wide=0.05, rough=0.38, bump=0.6)
BRASS = [*_between("Metal048C", ("9a7638", "7f602f"), 3, wide=0.30, rough=0.32), *_between("Metal007", ("6e5530", "3f311f"), 4, wide=0.35, rough=0.46)]  # from where it is handled to where it has turned brown
STONE = _between("lacquered_cherry_wood", ("2a1a10", "33251a", "4b4238"), 5, wide=0.5, rough=0.30)  # dust lies on the last of them
INK = paint("1d150b", rough=0.8)
EMBER, RED_HOT = paint("ffa04c", glow=0.8), paint("ff1608", glow=1.5)

LONG, WIDE = 0.36, 0.22  # the horn: how long it is, and how wide at its end
UP = math.radians(14)  # so much it looks up
NECK = np.array([0.03, 0.0, 1.455])  # where it begins
WAIST = 0.985


def along_horn(far: float) -> np.ndarray:
    return NECK + far * np.array([math.cos(UP), 0.0, math.sin(UP)])


def _clouds(p: np.ndarray, wide: float, seed: int, times=4) -> np.ndarray:
    """Patches of many sizes, the biggest about so wide, that lie in no common direction: between -1 and 1 or so."""
    rng, total = np.random.default_rng([seed, 77]), 0.0
    for k in range(times):
        total = total + (2 * _noise(np.asarray(p, dtype=float) @ np.linalg.qr(rng.normal(size=(3, 3)))[0] * 2**k / wide + 3.7 * k, seed + k) - 1) / 1.5**k
    return total


# ---------------------------------------------------------------- cloth


def _solid(far: Callable, low, high, cell=0.008) -> Callable:
    """Says of places how far they are outside of a body, given in millimetres, and which way is out: from a table, because cloth asks often."""
    low = np.asarray(low, dtype=float)
    counts = [int((b - a) / cell) + 2 for a, b in zip(low, high)]
    grid = np.stack(np.meshgrid(*(low[k] + cell * np.arange(n) for k, n in enumerate(counts)), indexing="ij"), axis=-1)
    value = far((1000 * grid.reshape(-1, 3)).astype(np.float32)).reshape(counts) / 1000
    table = [value, *np.gradient(value, cell)]

    def ask(p):
        at = ((p - low) / cell).reshape(-1, 3).T
        d, *n = (map_coordinates(t, at, order=1, mode="nearest").reshape(p.shape[:-1]) for t in table)
        n = np.stack(n, axis=-1)
        return d, n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)

    return ask


def _doubled(p: np.ndarray) -> np.ndarray:
    """A net with twice as many threads both ways."""
    side = np.empty((len(p), 2 * p.shape[1], 3))
    side[:, ::2], side[:, 1::2] = p, (9 * (p + np.roll(p, -1, 1)) - np.roll(p, 1, 1) - np.roll(p, -2, 1)) / 16
    q = np.concatenate([2 * side[:1] - side[1:2], side, 2 * side[-1:] - side[-2:-1]])
    out = np.empty((2 * len(p) - 1, side.shape[1], 3))
    out[::2], out[1::2] = side, (9 * (q[1:-2] + q[2:-1]) - q[:-3] - q[3:]) / 16
    return out


def _hung(p: np.ndarray, across, along, ask: Callable, keep: Callable, times: Sequence[int], stiff=0.12) -> np.ndarray:
    """A net of threads (rows from top to bottom x places around x 3) that falls until it lies on a body and hangs from its first
    row. `across` and `along` say how far its threads are from each other in each row and below it. `keep` puts places back where
    they have to stay. It is made finer for each but the first of `times`."""
    across, along = np.asarray(across, dtype=float), np.asarray(along, dtype=float)
    for level, count in enumerate(times):
        if level:
            p, rows = _doubled(p), len(across)
            across = np.interp(np.linspace(0, rows - 1, 2 * rows - 1), np.arange(rows), across) / 2
            along = np.repeat(np.repeat(along, 2, axis=0), 2, axis=1) / 2
        old, top = p.copy(), p[0].copy()
        reach = np.concatenate([np.zeros((1, p.shape[1])), np.cumsum(along, axis=0)])[..., None]
        links = [(0, 1, across[:, None], 1.0), (1, 0, along, 1.0), (1, 1, np.hypot(across[1:, None], along), 0.35), (1, -1, np.hypot(across[1:, None], along), 0.35), (0, 2, 2 * across[:, None], stiff), (2, 0, along[1:] + along[:-1], stiff)]
        for turn in range(count):
            speed, old = np.clip(0.98 * (p - old), -0.008, 0.008), p.copy()
            p = p + speed - (0, 0, 0.0005)
            for _ in range(4):
                push = np.zeros_like(p)
                for down, side, long, force in links:
                    gap = np.roll(p, -side, axis=1)[down:] - p[: len(p) - down]
                    size = np.sqrt((gap * gap).sum(axis=2)) + 1e-9
                    pull = size - long
                    if force == stiff:
                        pull = np.minimum(pull, 0)  # it only does not like to be bent
                    pull = (0.24 * force * pull / size)[..., None] * gap
                    push[: len(p) - down] += pull
                    push[down:] -= np.roll(pull, side, axis=1)
                p = p + push
            off = p - top
            p = top + off * np.minimum(1, reach / np.maximum(np.linalg.norm(off, axis=2, keepdims=True), 1e-9))
            d, n = ask(p)
            touch = np.maximum(0.004 - d, 0)[..., None]
            p = p + touch * n
            slid = p - old
            slid = slid - (slid * n).sum(axis=2, keepdims=True) * n
            p = p - slid * np.minimum(1, 0.9 * touch / np.maximum(np.linalg.norm(slid, axis=2, keepdims=True), 1e-9))  # it is rough
            old = np.where(touch > 0, p - 0.3 * (p - old), old)
            p = keep(p)
            p[0] = top
    return p


def _kept(name: str, make: Callable, *more: Callable) -> list[np.ndarray]:
    """What takes long is worked out once, and kept, if there is a place for it. It is made anew when what makes it has changed."""
    told = "".join(inspect.getsource(f) for f in (make, _torso, _solid, _doubled, _hung, *more)) + f"{HANGING}{AT_EAR}{UPLIFTED}{SHOULDER}"
    file = ROOT / "made" / f"{name}_{hashlib.sha1(told.encode()).hexdigest()[:8]}.npz"
    try:
        with np.load(file) as kept:
            return [kept[key] for key in kept.files]
    except (OSError, ValueError, BadZipFile):
        found = [array.astype(np.float32 if array.dtype.kind == "f" else np.int32) for array in make()]
    try:
        draft = file.with_name(f"{file.stem}.{os.getpid()}.npz")
        np.savez(draft, *found)
        draft.replace(file)
    except OSError:
        pass
    return found


def _torso(p) -> np.ndarray:
    return lumps(p, [((0, 0, 1090), (82, 118, 130)), ((0, 0, 975), (74, 92, 120)), ((0, 0, 800), (92, 118, 185))],
                 [((-4, -128, 1160), (-4, 128, 1160), 46, 46), ((0, 0, 800), (0, 0, 120), 112, 150), ((-10, 0, 1150), (-24, 0, 1290), 52, 38)], 12.0)


def _gown_hung() -> np.ndarray:
    """From the neck over the shoulders down to the pedestal, held by a cord at the waist."""
    rows, a = 30, np.arange(60) * math.tau / 60
    t, z = np.linspace(0, 1, 7), np.linspace(1.10, 0.150, rows - 6)[1:]
    front = np.column_stack([np.interp(t, (0, 0.33, 0.67, 1), k) for k in ((0.058, 0.078, 0.102, 0.114), (1.246, 1.208, 1.165, 1.10))])
    aside = np.column_stack([np.interp(t, (0, 0.33, 0.67, 1), k) for k in ((0.060, 0.118, 0.186, 0.200), (1.246, 1.238, 1.205, 1.10))])
    front = np.vstack([front, np.column_stack([np.interp(-z, (-1.10, -WAIST, -0.86, -0.5, -0.15), (0.114, 0.100, 0.122, 0.166, 0.196)), z])])
    aside = np.vstack([aside, np.column_stack([np.interp(-z, (-1.10, -WAIST, -0.86, -0.5, -0.15), (0.200, 0.116, 0.142, 0.176, 0.200)), z])])
    full = np.interp(np.arange(rows), (0, 3, 6, 9, 14, rows - 1), (1.55, 1.25, 1.18, 1.55, 1.60, 1.80))
    bent = a + 0.20 * np.sin(2 * a + 0.7) + 0.13 * np.sin(3 * a + 2.1)
    wave = np.stack([np.cos(13 * bent + 0.5 * math.sin(k / 4)) + 0.4 * np.cos(8 * bent + 1.0 + k / 9) for k in range(rows)])
    wide = 1 + (2 * np.sqrt(full - 1) / 13)[:, None] * wave
    share = np.sin(a) ** 2
    p = np.stack([front[:, :1] * np.cos(a) * wide, aside[:, :1] * np.sin(a) * wide, front[:, 1:] * (1 - share) + aside[:, 1:] * share], axis=2)
    smooth = np.stack([front[:, :1] * np.cos(a), aside[:, :1] * np.sin(a), p[..., 2]], axis=2)
    across = full * np.linalg.norm(np.roll(smooth, -1, 1) - smooth, axis=2).mean(axis=1)
    along = np.linalg.norm(np.diff(smooth, axis=0), axis=2) * np.where(np.arange(rows - 1) < 9, 1.05, 1.012)[:, None]
    belt = 6 + int(np.abs(z - WAIST).argmin()) + 1

    def keep(p):
        p[..., 2] = np.maximum(p[..., 2], 0.1505)
        p[..., :2] *= np.minimum(1, 0.236 / np.maximum(np.hypot(p[..., 0], p[..., 1]), 1e-6))[..., None]
        fine_ = (len(p) - 1) // (rows - 1)
        q = p[(belt - 2) * fine_ : (belt + 3) * fine_ + 1]
        wide = 1 + 0.30 * np.maximum(np.abs(np.arange(len(q)) / fine_ - 2) - 0.25, 0)[:, None]
        q[..., :2] /= np.maximum(np.hypot(q[..., 0] / 0.092, q[..., 1] / 0.106) / wide, 1)[..., None]
        return p

    return _hung(p, across, along, _solid(_torso, (-0.26, -0.26, 0.10), (0.26, 0.26, 1.34)), keep, (700, 350, 160))


def _in_bands(mesh: Skin, value: np.ndarray, paints: Sequence[Paint], levels) -> Model:
    """A surface in several paints, the next one wherever a number of its points passes the next level."""
    model = []
    for colour, level in zip(paints, levels):
        under, over = split_by(mesh, value - level)
        if under is not None:
            model.append(Part(under, colour._replace(lay="own")))
        if over is None:
            return model
        value = split_by(Skin(np.column_stack([mesh[0][:, :2], value]), mesh[1], mesh.uv, mesh.normals), value - level)[1][0][:, 2]  # cut in the same places
        mesh = over
    return [*model, Part(mesh, paints[len(levels)]._replace(lay="own"))]


def _sewn(p: np.ndarray, colours: Sequence[Paint], dirt: Callable, levels, turned: int, thick=0.0045) -> Model:
    """Cloth from its threads, from top to bottom, with an edge that is turned up on the inside. `dirt` gets the places of the
    threads and how deep in a fold they are, and says how soiled they are; each next colour begins at the next level."""
    g = p[::-1].astype(float)
    if ((g - g.mean(axis=1, keepdims=True)) * np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0))).sum() < 0:
        g = g[:, ::-1]  # so that its outside looks out
    round_ = np.concatenate([g[:, -1:], g, g[:, :1]], axis=1)
    out = np.cross(np.gradient(round_, axis=1), np.gradient(round_, axis=0))[:, 1:-1]
    out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-12)
    smooth = g.copy()
    for _ in range(10):
        smooth = (np.roll(smooth, 1, 1) + np.roll(smooth, -1, 1)) / 2
    deep = ((smooth - g) * out).sum(axis=2) / 0.010
    how = dirt(g.reshape(-1, 3), deep.ravel()).reshape(deep.shape)
    edge = g[:1] - 0.5 * thick * out[:1] + 0.35 * (g[:1] - g[1:2])
    part = skin(np.concatenate([(g - thick * out)[turned::-1], edge, g]), colours[0])
    how = np.concatenate([how[turned::-1] + 0.5, how[:1], how])
    return _in_bands(part.mesh, np.column_stack([how, how[:, :1]]).ravel(), colours, levels)


SOILED = np.linspace(-0.42, 1.0, 8)


def _gown() -> Model:
    def dirt(p, deep):
        low = np.exp(-(p[:, 2] - 0.15) / 0.12)
        return 0.75 * low + 0.35 * np.clip(deep, -1, 1.2) + 0.32 * _clouds(p, 0.22, 4, 6)

    p, = _kept("listener_gown", lambda: [_gown_hung()], _gown_hung)
    return [*_sewn(p, CLOTH, dirt, SOILED, 8), *_cords(p.reshape(-1, 3))]


def _twisted(path, thick: float, turn=0.024) -> Mesh:
    """A cord of three strands along a line."""
    p = np.asarray(path, dtype=float)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    p = np.column_stack([np.interp(np.linspace(0, far[-1], int(far[-1] / 0.0048) + 2), far, p[:, k]) for k in range(3)])
    along = np.gradient(p, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.cross(along, (0.12, 0.09, 1.0) if abs(along[0, 2]) < 0.7 else (1.0, 0.2, 0.1))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up, whole = np.cross(along, side), max(1, round(far[-1] / turn))
    a = [math.tau * (whole * np.linspace(0, 1, len(p)) + k / 3) for k in range(3)]
    return strands([p + 0.52 * thick * (np.cos(b)[:, None] * side + np.sin(b)[:, None] * up) for b in a], 0.56 * thick, along[:1].repeat(3, 0)[:, [1, 2, 0]] + 0.1, 6)


def _cords(cloth: np.ndarray) -> Model:
    """A cord around the waist, knotted in front, with both of its ends hanging down, and one that gathers the gown at the neck."""

    def outside(a, z, near=0.09, high=0.008):
        some = cloth[(np.abs(np.remainder(np.arctan2(cloth[:, 1], cloth[:, 0]) - a + math.pi, math.tau) - math.pi) < near) & (np.abs(cloth[:, 2] - z) < high)]
        return np.hypot(some[:, 0], some[:, 1]).max() if len(some) else 0.10

    a = np.linspace(0, math.tau, 73)
    r = np.array([outside(b, WAIST) for b in a[:-1]])
    r = np.convolve(np.concatenate([r[-3:], r, r[:3]]), np.ones(5) / 5, "same")[3:-3] + 0.002
    belt = polar(np.append(r, r[0]), a, WAIST + 0.004 * np.sin(2 * a + 1))
    first, found = 0.42, [_twisted(belt, 0.0052), _twisted(belt + (0, 0, 0.0095), 0.0052)]
    knot = polar(outside(first, WAIST) + 0.010, first, WAIST + 0.004)
    turn = np.linspace(0, 1, 40)
    found.append(_twisted(knot + np.column_stack([0.004 * np.sin(9.4 * turn), 0.013 * np.cos(9.4 * turn), 0.017 * np.sin(6.3 * turn) - 0.002]), 0.0056))
    ends = []
    for way, long in ((-0.05, 0.36), (0.07, 0.29)):
        z = WAIST - 0.006 - long * np.linspace(0, 1, 24)
        b = first + way * np.linspace(0.3, 1.4, 24) + 0.012 * np.sin(np.linspace(0, 7, 24))
        far = np.array([outside(x, y, 0.05, 0.012) for x, y in zip(b, z)])
        far = np.maximum(far, np.convolve(np.pad(far, 3, mode="edge"), np.ones(7) / 7, "valid")) + 0.006
        line = polar(far, b, z)
        found += [_twisted(line, 0.0050), moved(ball(0.0095, sides=16), line[-1])]
        rng = np.random.default_rng(int(1000 * long))
        out = rng.normal(0, 0.0035, (26, 2))
        t = np.linspace(0, 1, 6)[:, None]
        ends.append(strands([line[-1] + np.column_stack([t * x + 0.004 * t**2 * rng.normal(), t * y, -0.006 - 0.045 * t * rng.uniform(0.7, 1.0)]) for x, y in out], 0.0007, sides=4))
    top = polar(0.0615, a, 1.238 + 0.004 * np.cos(a))
    return [Part(join(*found, _twisted(top * (1, 1.04, 1), 0.0045)), CORD), Part(join(*ends), CORD)]


# ---------------------------------------------------------------- skin


def _bone(p, line, sizes, soft=3.0) -> np.ndarray:
    return lumps(p, (), [(a, b, r, s) for a, b, r, s in zip(line, line[1:], sizes, sizes[1:])], soft)


def _neck() -> Model:
    """Thin, with its cords and its throat standing out. It ends in the horn."""
    line = [(0, 0, 1190), (-26, 0, 1290), (-27, 0, 1385), (6, 0, 1436), (36, 0, 1457)]

    def far(p):
        body = _bone(p, line, (46, 36, 31, 29, 27), 6.0)
        cords = lumps(p, [((2, 0, 1322), (9, 8, 13))], [((-20, s * 30, 1398), (26, s * 11, 1238), 5.0, 5.5) for s in (1, -1)] + [((8, 0, 1240), (0, 0, 1385), 9, 8)], 2.0)
        spine = lumps(p, [((-66 + 0.10 * abs(z - 1320), 0, z), (5.5, 6.5, 8.0)) for z in range(1262, 1400, 21)], (), 2.0)
        d = blended([body, cords, spine], 4.0)
        lines = np.sin((p[:, 2] + 3.5 * humps(p, 60.0, 3, 2) + 0.10 * p[:, 0]) / 1.9)
        return d + 0.45 * np.clip(lines, 0.2, 1) * np.clip((p[:, 2] - 1240) / 40, 0, 1) + 0.35 * humps(p, 9.0, 5, 3)

    def made():
        mesh = cast(far, (-90, -60, 1215), (44, 60, 1492), 3.0)
        return *mesh, mesh.normals

    v, f, n = _kept("listener_neck", made, _neck)
    f = f[(v[f].mean(axis=1) - NECK) @ (along_horn(1.0) - NECK) < 0.004]
    return _dry(Skin(v.astype(float), f, np.zeros((len(v), 2)), n.astype(float)), 1)


def _dry(mesh: Skin, seed: int) -> Model:
    """Old skin: dark in its folds, blotched, and paler where the bones press."""
    dirt = 8.0 * hollows(mesh, 4) + 0.24 * _clouds(mesh[0], 0.05, seed, 5)
    return [part for mesh, colour in _in_bands(mesh, dirt, FLESH, np.linspace(-0.40, 0.62, 8)) for part in laid(mesh, colour)]


THIN = np.array([(0, 9.0, 8.6, 8.6), (0.20, 7.4, 7.6, 6.8), (0.40, 6.9, 7.2, 6.3), (0.487, 8.1, 6.8, 8.6), (0.58, 6.7, 6.7, 5.9), (0.70, 6.1, 6.3, 5.3), (0.79, 7.0, 5.8, 6.8), (0.90, 6.1, 5.9, 4.7), (1.0, 4.9, 4.7, 3.8)])
CREASES = [(0.27, 0.6, 1.1), (0.30, 0.7, 1.1), (0.475, 0.8, 1.1), (0.502, 0.7, 1.1), (0.785, 0.8, 1.1)]
WRINKLES = [(0.440, 0.35, 1.0), (0.462, 0.5, 0.9), (0.481, 0.6, 0.9), (0.499, 0.5, 0.9), (0.518, 0.6, 0.9), (0.540, 0.4, 1.0), (0.772, 0.4, 0.8), (0.790, 0.5, 0.8), (0.808, 0.4, 0.8)]
# From the first finger to the little one: where it begins, how it is spread, and how long its bones are
FINGERS = ((80, 28, -3), 0.10, (58, 36, 27)), ((84, 9, -7), 0.02, (65, 41, 28)), ((79, -10, -5), -0.05, (61, 39, 28)), ((69, -27, 0), -0.14, (47, 29, 24))


def _hand(name: str, elbow: np.ndarray, shoulder: np.ndarray, bends, seed: int) -> Model:
    """A left one in millimetres: its fingers along x, its thumb at +y, its palm looks along +z. `elbow` and `shoulder` are where the arm
    comes from, `bends` how far each joint of a finger is bent, and the thumb."""
    rng, digits, nails = np.random.default_rng(seed), [], []
    for (foot, spread, bones), much in zip(FINGERS, rng.uniform(0.78, 1.22, (4, 3))):
        turn, line, pads = 0.0, [np.array(foot, dtype=float)], []
        ahead = np.array([math.cos(spread * bends[4]), math.sin(spread * bends[4]), 0.0])
        for bone, bend, more in zip(bones, bends[:3], much):
            turn += bend * more
            line.append(line[-1] + bone * (math.cos(turn) * ahead + (0, 0, math.sin(turn))))
            pads.append(-math.sin(turn) * ahead + (0, 0, math.cos(turn)))
        fat = 0.86 if bones[0] < 50 else 1.0
        digits.append(digit(line, pads, THIN * (1, fat, fat, fat), 5.0 * fat, CREASES, WRINKLES, (0.915, 1.05, 4.6 * fat), seed + len(line)))
        nails.append((line[-1], line[-1] - line[-2], pads[-1], fat))
    thumb = [np.array(p, dtype=float) for p in ((12, 15, 7), (43, 40, 14), (43 + 27 * math.cos(bends[3]), 58, 14 + 27 * math.sin(bends[3])), (43 + 50 * math.cos(bends[3]), 65, 14 + 52 * math.sin(bends[3])))]
    soft = np.array([(-0.1, -0.55, 0.8), (-0.35, -0.7, 0.6), (-0.4, -0.75, 0.5)])
    digits.append(digit(thumb, soft, [(0, 11, 11, 10), (0.30, 9.5, 11, 8.4), (0.42, 9.6, 8.6, 9.6), (0.58, 7.4, 8.0, 6.6), (0.74, 8.4, 7.0, 8.0), (0.88, 7.6, 7.0, 5.0), (1, 6.0, 5.4, 4.2)], 5.6, [(0.44, 0.7, 1.2), (0.735, 0.8, 1.1)], [(0.715, 0.5, 0.9), (0.735, 0.6, 0.9), (0.755, 0.5, 0.9)], (0.88, 1.06, 5.6), seed + 9))
    nails.append((thumb[-1], thumb[-1] - thumb[-2], soft[-1], 1.15))
    feet = [np.array(foot, dtype=float) for foot, *_ in FINGERS]
    way = elbow / np.linalg.norm(elbow)
    rods = [((3, 0.42 * k[1], -1), k, 9.0, 8.2) for k in feet] + [((10, 14, 5), (46, 36, 11), 11, 8.5), ((12, -16, 4), (52, -27, 5), 10, 8)]
    side = np.cross(way, (0, 0, 1.0))
    rods += [((-4, s * 10, 0), tuple(elbow + s * 11 * side), 11.5, 14.5) for s in (1, -1)]
    rods += [(tuple(0.62 * elbow + (0, 0, 9)), tuple(0.93 * elbow + (0, 0, 7)), 11.0, 15.0), (tuple(0.70 * elbow - 12 * side), tuple(0.97 * elbow - 9 * side), 10.0, 13.0), (tuple(elbow), tuple(shoulder), 19.0, 27.0)]
    cords = [((2, 0.30 * k[1], -9.5), k + (-6, 0, -8.5), 2.2, 2.6) for k in feet] + [((6, s, 11), tuple(way * 90 + (0, s, 13.5)), 2.6, 3.4) for s in (4, -5)]
    veins = [((40, 14, -14.5), (18, 2, -12.5), 1.5, 1.7), ((58, -2, -15), (40, 14, -14.5), 1.3, 1.5), ((18, 2, -12.5), tuple(way * 40 + (0, 6, -15.0)), 1.7, 1.6), ((44, -18, -12.5), (18, 2, -12.5), 1.3, 1.6)]
    knob = elbow + 13 * (elbow - shoulder) / np.linalg.norm(elbow - shoulder) + 9 * way
    balls = [((42, 2, 5), (34, 27, 8)), ((-13, -15, -9), (9, 8, 8)), *((k + (-1, 0, -4), (8.5, 8.0, 7.6)) for k in feet), (tuple(knob), (15, 15, 14))]

    def far(p):
        palm = blended([lumps(p, balls, rods, 4.5), lumps(p, (), cords + veins, 1.0)], 1.6)
        d = blended([palm, *(np.float32(one(p.astype(float))) for one in digits)], 2.2)
        near = np.abs(d) < 4
        d[near] += 0.30 * humps(p[near], 7.0, seed, 3) + 0.22 * np.clip(np.sin((p[near] @ np.float32(way) + 3 * humps(p[near], 30.0, seed + 1, 2)) / 1.5), 0.3, 1) * (p[near, 0] < 30)
        return d

    ends = np.array([line for line, *_ in nails] + [elbow, (0, 0, 0)])
    low, high = ends.min(axis=0) - 32, ends.max(axis=0) + 32
    upper = np.vstack([elbow, shoulder, (0, 0, 0)])

    def both():
        hand = refined(cast(lambda p: np.maximum(far(p), p @ np.float32(way) - 40), np.maximum(low, -75), high, 2.5), far, 24)
        arm = cast(lambda p: np.maximum(far(p), 20 - p @ np.float32(way)), upper.min(axis=0) - 34, upper.max(axis=0) + 34, 3.4)
        return [array for mesh in (hand, arm) for array in (*mesh, mesh.normals)]

    v, f, n, *arm = _kept(name, both, _hand, digit)
    model = [part for v, f, n in ((v, f, n), arm) for part in _dry(Skin(v.astype(float), f, np.zeros((len(v), 2)), n.astype(float)), seed)]
    return [*model, Part(join(*(_nail(*nail) for nail in nails)), NAIL)]


def _nail(tip, along, soft, size: float) -> Mesh:
    """Long, thick and ridged, on the back of the last bone of a finger."""
    along, back = along / np.linalg.norm(along), -np.asarray(soft, dtype=float)
    back = back - (back @ along) * along
    back /= np.linalg.norm(back)
    side = np.cross(along, back)
    a, t = np.linspace(-1.15, 1.15, 13), np.linspace(0, 1, 9)[:, None]
    wide = 4.5 * size * (0.94 + 0.10 * t - 0.42 * t**6)
    long = size * (-7.5 + 15.5 * t) - 1.4 * (a / 1.15) ** 2 * t * size
    high = size * (4.55 + 0.35 * t - 1.6 * t**2) - wide * 0.62 * (1 - np.cos(a)) + 0.05 * np.sin(19 * a)
    grid = np.asarray(tip) + long[..., None] * along + (wide * np.sin(a) / math.sin(1.15))[..., None] * side + high[..., None] * back
    return sheet(grid[::-1] / 1000, 0.0006)


# ---------------------------------------------------------------- arms


CALM, CUPPED, CLAWED = (0.30, 0.42, 0.22, 0.5, 1.0), (0.12, 0.26, 0.16, 0.35, 0.7), (0.05, 0.92, 0.62, 0.9, 2.0)
# Where the elbow and the wrist are, which way the fingers and the palm look, all for the left arm, how the fingers are bent, how long its sleeve is
HANGING = (-0.045, 0.235, 0.880), (0.055, 0.235, 0.640), (0.22, 0.0, -0.97), (0.45, -0.90, 0.0), CALM, 0.47
AT_EAR = (0.050, 0.365, 1.060), (0.095, 0.330, 1.330), (0.10, -0.20, 0.97), (0.35, -0.94, 0.0), CUPPED, 0.42
UPLIFTED = (0.075, 0.335, 1.330), (0.190, 0.275, 1.620), (0.86, -0.10, 0.10), (0.25, 0.0, -0.97), CLAWED, 0.42


SHOULDER = -0.004, 0.110, 1.162


def _sleeve_hung(elbow, wrist, long: float, seed: int) -> np.ndarray:
    """A wide sleeve for a left arm, that is held at the shoulder and slides down wherever the arm goes up."""
    joints = np.array([SHOULDER, elbow, wrist], dtype=float)
    line = curve([joints[0], *(joints[0] + (joints[1] - joints[0]) * t for t in (0.5, 0.85)), *(joints[1] + (joints[2] - joints[1]) * t for t in (0.15, 0.5, 1.0))], 60)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    rows, around = 27, 30
    s = np.linspace(0, long, rows)
    p = np.column_stack([np.interp(s, far, line[:, k]) for k in range(3)])
    along = np.gradient(p, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = [np.cross(along[0], (1.0, 0.0, 0.3))]
    for t in along:
        side.append(side[-1] - (side[-1] @ t) * t)
        side[-1] /= np.linalg.norm(side[-1])
    side = np.array(side[1:])
    a, r = np.arange(around) * math.tau / around, np.interp(s / long, (0, 0.12, 0.5, 1), (0.040, 0.052, 0.055, 0.070))
    wave = 1 + (0.17 * np.cos(6 * a + seed) + 0.10 * np.cos(4 * a + 2 * seed + 1))[None] * np.interp(s / long, (0, 0.15, 1), (0.3, 1, 1.2))[:, None] + 0.05 * np.random.default_rng(seed).normal(size=(rows, around))
    grid = p[:, None] + (r[:, None] * wave)[..., None] * (np.cos(a)[:, None] * side[:, None] + np.sin(a)[:, None] * np.cross(along, side)[:, None])

    def solid(q):
        arm = _bone(q, 1000 * joints, (36, 33, 22), 5.0)
        return np.minimum(arm, _torso(q) - 22.0 + 1.5 * np.maximum(q[:, 2] - 1050, 0))

    low, high = np.minimum(grid.min(axis=(0, 1)), joints.min(axis=0)) - 0.12, np.maximum(grid.max(axis=(0, 1)), joints.max(axis=0)) + 0.05
    low[2] -= 0.10
    full = np.interp(s / long, (0, 0.2, 0.6, 1), (1.30, 1.55, 1.50, 1.45))
    p = _hung(grid, full * math.tau * r / around, np.full((rows - 1, around), 1.10 * long / (rows - 1)), _solid(solid, low, high), lambda q: q, (500, 300, 160), 0.10)
    # Long folds, for which the net is too coarse, stand out from it
    s, a = np.linspace(0, 1, len(p))[:, None], np.arange(p.shape[1])[None] * math.tau / p.shape[1]
    out = np.cross(np.gradient(p, axis=0), np.roll(p, -1, 1) - np.roll(p, 1, 1))
    out *= np.sign((out * (p - p.mean(axis=1, keepdims=True))).sum()) / np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-12)
    turn = 7 * a + 1.3 * np.sin(2 * a + seed) + 1.6 * np.sin(2.4 * s + seed) + 0.7 * np.sin(3 * a - 4 * s)
    fold = (0.5 + 0.5 * np.sin(turn)) ** 2 * (0.75 + 0.25 * np.sin(5 * s + 3 * a)) + 0.25 * (0.5 + 0.5 * np.sin(1.9 * turn + 2 + 3 * s)) ** 2
    return p + (0.012 * np.clip(6 * s, 0, 1) * (0.55 + 0.45 * s) * fold)[..., None] * out


@cache
def arm(name: str, side: int) -> tuple[Part, ...]:
    """The left one (1) or the right one (-1), and no two of them alike."""
    elbow, wrist, out, palm, bends, long = {"hanging": HANGING, "at_ear": AT_EAR, "uplifted": UPLIFTED}[name]
    seed, flip = 3 if side > 0 else 8, np.array([1.0, side, 1.0])
    out, palm = np.array(out) / np.linalg.norm(out), np.array(palm)
    palm = palm - (palm @ out) * out
    palm /= np.linalg.norm(palm)
    turn = np.column_stack([out, np.cross(palm, out), palm])
    skin_ = _hand(f"listener_{name}_hand_{seed}", 1000 * (np.array(elbow) - wrist) @ turn, 1000 * (np.array(SHOULDER) - wrist) @ turn, bends, seed)
    cloth, = _kept(f"listener_{name}_{seed}", lambda: [_sleeve_hung(elbow, wrist, long, seed)], _sleeve_hung)
    low = cloth[-1].mean(axis=0)

    def dirt(p, deep):
        end = np.exp(-np.linalg.norm(p - low, axis=1) / 0.08)
        return 0.60 * end + 0.35 * np.clip(deep, -1, 1.2) + 0.32 * _clouds(p, 0.20, seed, 6)

    model = []
    for mesh, colour in skin_:
        v = (np.asarray(mesh[0]) @ turn.T + wrist) * flip
        f = mesh[1] if side > 0 else np.asarray(mesh[1])[:, ::-1]
        model.append(Part(Skin(v, f, mesh.uv, mesh.normals @ turn.T * flip) if isinstance(mesh, Skin) else (v, f), colour))
    for mesh, colour in _sewn(cloth, CLOTH, dirt, SOILED, 16):
        f = mesh[1] if side > 0 else mesh[1][:, ::-1]
        model.append(Part(Skin(mesh[0] * flip, f, mesh.uv, mesh.normals * flip), colour))
    return tuple(model)


# ---------------------------------------------------------------- the horn and the pedestal


DENTS = ((0.86, 0.55, 0.013, 0.045), (0.70, 2.30, 0.010, 0.038), (0.93, 3.60, 0.016, 0.040), (0.55, 4.60, 0.007, 0.028), (0.88, 5.35, 0.010, 0.050), (0.38, 1.20, 0.005, 0.022), (0.97, 1.55, 0.008, 0.024))  # how far along, where around, how deep, how wide



def _horn() -> Model:
    """As that of an old gramophone: eight petals of thin brass, soldered together, their rim rolled around a wire. It has been dropped."""
    s, a = (1 - np.linspace(1, 0, 44) ** 1.5)[:, None], (np.arange(200) * math.tau / 200)[None]
    petal = np.abs(np.sin(4 * a))
    r = (0.026 + 0.034 * s + (WIDE - 0.060) * s**3.0) * (1 + 0.085 * s**4 * (petal**0.7 - 0.6))
    p = polar(r, a, LONG * s - 0.030 * s**6 * (petal**1.5 - 0.5) * 0.6)
    for share, where, deep, wide in DENTS:
        at = polar(0.026 + 0.034 * share + (WIDE - 0.060) * share**3, where, LONG * share)
        gap = np.linalg.norm(p - at, axis=2)
        p[..., :2] *= (1 - deep * np.exp(-((gap / wide) ** 2)) / np.maximum(r, 0.02))[..., None]
    p[..., :2] *= (1 + 0.0009 * humps(p.reshape(-1, 3), 0.045, 6, 3).reshape(r.shape) / r)[..., None]
    ridge = np.exp(-((petal / 0.055) ** 2)) * 0.0011 * np.clip(8 * s - 1, 0, 1)
    edges = np.concatenate([p[:, -1:], p, p[:, :1]], axis=1)
    out = np.cross(np.gradient(edges, axis=1), np.gradient(edges, axis=0))[:, 1:-1]
    out /= np.linalg.norm(out, axis=2, keepdims=True)
    model = []
    for grid, inner in ((p + ridge[..., None] * out, False), ((p - 0.0012 * out)[::-1], True)):
        part = skin(grid, BRASS[0])
        v = part.mesh[0]
        far = np.clip(v[:, 2] / LONG, 0, 1)
        dirt = 0.34 * _clouds(v, 0.07, 3 + inner, 6) + (0.85 * (1 - far) ** 1.2 + 0.1 if inner else 0.35 * (1 - far))
        seam_ = np.exp(-((np.abs(np.sin(4 * np.arctan2(v[:, 1], v[:, 0]))) / 0.16) ** 2)) * np.clip(6 * far - 1, 0, 1)
        dirt = dirt + 0.55 * seam_ - 0.25 * np.clip(far - 0.9, 0, 1) * 10 * (not inner)
        model += _in_bands(part.mesh, dirt, BRASS, np.linspace(-0.12, 0.85, 6))
    rim = np.concatenate([p[-1], p[-1, :2]])
    model.append(Part(tube(rim, 0.0027, 10), BRASS[1]))
    a, grille = np.arange(4) * math.pi / 4 + 0.2, []
    for k in a:
        grille.append(tube([polar(s * 0.052, k, 0.166 - 0.004 * abs(s) ** 2) for s in np.linspace(-1, 1, 7)], 0.0013, 8))
    grille += [tube(np.concatenate([polar(far, np.linspace(0, math.tau, 49), 0.166), polar(far, np.array([0.13]), 0.166)]), 0.0011, 8) for far in (0.015, 0.031)]
    model.append(Part(join(*grille), BRASS[-1]))
    ferrule = spun([(0.0265, -0.012), (0.0315, -0.012), (0.0335, -0.009), (0.0315, -0.006), (0.0300, 0.004), (0.0325, 0.007), (0.0325, 0.012), (0.0290, 0.014), (0.0280, 0.030)], BRASS[3], 64)
    screws = many(screw(0.0026, 0.0016), polar(0.0305, np.arange(6) * math.tau / 6, 0.0), polar(1.0, np.arange(6) * math.tau / 6, 0.0))
    model += [ferrule, Part(screws, BRASS[-1])]
    return [Part(moved(mesh, NECK, 0, math.pi / 2 - UP), colour) for mesh, colour in model]


def _pedestal() -> Model:
    line = [(0.0, 0.006), (0.236, 0.006), (0.2445, 0.013), (0.2450, 0.020), (0.2450, 0.060), (0.2425, 0.066), (0.2370, 0.070), (0.2350, 0.078), (0.2370, 0.086), (0.2385, 0.092), (0.2370, 0.098), (0.2260, 0.0985), (0.2240, 0.102), (0.2240, 0.138), (0.2225, 0.144), (0.2180, 0.1475), (0.0, 0.148)]
    fine_ = np.vstack([np.linspace(a, b, max(2, int(np.hypot(*np.subtract(b, a)) / 0.006)), endpoint=False) for a, b in zip(line, line[1:])] + [line[-1:]])
    part = spun(fine_, STONE[0], 104, lambda a, r, z: 0.0007 * np.minimum(humps(np.stack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a), z), axis=2).reshape(-1, 3), 0.05, 2, 3).reshape(np.broadcast_shapes(a.shape, r.shape)), 0))
    mesh = part.mesh
    dusty = 0.9 * np.clip(mesh.normals[:, 2], 0, 1) + 0.30 * _clouds(mesh[0], 0.10, 7, 5)
    model = _in_bands(mesh, dusty, STONE, (0.25, 0.5, 0.75, 1.0))
    band = spun([(0.2375, 0.0725), (0.2395, 0.0735), (0.2400, 0.0780), (0.2395, 0.0825), (0.2375, 0.0835)], BRASS[3], 104)
    a = np.linspace(-0.23, 0.23, 25)
    plate = sheet(np.stack([polar(0.2462, a, z) for z in (0.024, 0.056)]), 0.0014)
    lines = [sheet(np.stack([polar(0.24705, x, z + h) for h in (0, tall)]), 0.0002) for z, tall, x in ((0.0425, 0.0052, np.linspace(-0.13, 0.13, 9)), (0.0350, 0.0018, np.linspace(-0.17, 0.02, 7)), (0.0350, 0.0018, np.linspace(0.04, 0.16, 7)), (0.0300, 0.0018, np.linspace(-0.09, 0.09, 7)))]
    pins = many(screw(0.0022, 0.0012), polar(0.2470, np.array([-0.21, 0.21]), 0.040), polar(1.0, np.array([-0.21, 0.21]), 0.0))
    return [*model, band, Part(plate, BRASS[1]), Part(join(*lines), INK), Part(pins, BRASS[-1])]


@cache
def figure() -> tuple[Part, ...]:
    """All of it but its arms."""
    return *_gown(), *_neck(), *_horn(), *_pedestal()


def _glow(colour) -> Part:
    """What shines at the bottom of the horn."""
    return Part(moved(cylinder(0.041, 0.004, sides=24), along_horn(0.150), 0, math.pi / 2 - UP), colour)


def faces() -> dict[str, Model]:
    """What is seen of it besides its body: "calm", "hears" with a hand at the horn, and "raised"."""
    return {
        "calm": [*arm("hanging", 1), *arm("hanging", -1), _glow(EMBER)],
        "hears": [*arm("at_ear", 1), *arm("hanging", -1), _glow(RED_HOT)],
        "raised": [*arm("uplifted", 1), *arm("uplifted", -1), _glow(RED_HOT)],
    }
