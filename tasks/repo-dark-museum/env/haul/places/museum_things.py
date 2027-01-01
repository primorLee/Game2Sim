"""How the store, the café, the rooms of film and of light and the ways out of the dark museum look. All of it is only seen,
never felt: what is solid of these things is in haul.places.museum_rooms, and they fill that.

As there, a thing has its back at y = 0 and looks along y, or it is centred.
"""

from __future__ import annotations

import hashlib
import inspect
import math
import os
from collections.abc import Sequence
from functools import cache

import numpy as np
from scipy.ndimage import zoom

from haul import cabinets
from haul.decor import darker
from haul.fine import humps, net
from haul.forms import blades, curve, normals_of, sheet
from haul.furniture import _shelving, _slab
from haul.hardware import bent, castor, hanging, nut, pipe, put, screw
from haul.joinery import box_of, disc, edging, loft, moulding, picture, tiled
from haul.paint import Paint, paint
from haul.places import museum_art as art
from haul.places.museum_paintings import painted, within
from haul.places.museum_prints import SLAT, WOOL, shown
from haul.places.station_rooms import LINES
from haul.shapes import Mesh, Model, Part, Skin, block, cylinder, join, moved, parted, placed, ring, rounded_block, scaled, tube, turned
from haul.small_goods import many, spun
from haul.stuff import ROOT, real, scan

BLACK, MATT = real("Metal028", "232427", rough=0.46, metal=0.3), real("Plastic012A", "151517", rough=0.92)
STEEL, CHROME, BRASS = real("Metal009", "8b8d8f", rough=0.36), real("Metal012", "c0c4c7", rough=0.14), real("Metal007", "8a6a3a", rough=0.34)
ZINC, RUBBER = real("Metal038", "85888a", rough=0.44, wide=0.8), real("Plastic012A", "1a1a1b", rough=0.8)
PLY = [real("plywood", code, wide=1.1, rough=0.78) for code in ("94784f", "8a6f49")]
PINE = [real("rough_wood", code, wide=0.8, rough=0.80) for code in ("9b7b4c", "8c6d43", "a5865a")]
DARK_WOOD = [real("rough_wood", code, wide=0.9, rough=0.82) for code in ("57432c", "4c3a27", "614b32")]
STRAW = [real("thatch_roof_angled", code, rough=0.95) for code in ("8f7a4c", "a48c58", "76643d")]
GLASS, OLD_GLASS = paint("dfeae8", rough=0.03, clear=0.9), paint("b9b6ae", rough=0.16, coat=0.7)
INK, PAPER, HOLE = paint("1b1a1a", rough=0.9), real("Paper001", "c4bba4", rough=0.7), paint("0c0b0b", rough=0.95)


def brushed(places, y: float, box, seed: int, step: float = 0.0035) -> Mesh:
    """What somebody has brushed on through a stencil, on something that looks along y. `places` says how far points (to the right of
    who looks at it, and up) are inside of it. It has come off here and there, along the grain."""
    x0, x1, z0, z1 = box
    right, up = np.meshgrid(np.arange(x0, x1, step), np.arange(z0, z1, step))
    p = np.column_stack([right.ravel(), up.ravel()])
    worn = 0.62 - humps(np.column_stack([p[:, 0], 6.0 * p[:, 1], np.zeros(len(p))]) * 11.0, 0.9, 90 + seed)
    grid = np.dstack([-right, np.full(right.shape, float(y)), up])
    return parted(net(grid), -np.minimum(places(p), 0.004 * worn))[0]


def _written(words: str, high: float, x: float, z: float, thick: float = 0.17):
    """Letters for `brushed`, with their middle at x and their lower edge at z."""
    long, lines = sum(LINES[c][0] + 0.26 for c in words), []
    at = -long / 2 + 0.13
    for c in words:
        wide, strokes = LINES[c]
        lines += [(bent(line, round_by, 5) + (at, 0)) * high + (x, z) for line, round_by in strokes]
        at += wide + 0.26

    def inside(p):
        far = np.full(len(p), 9.0)
        for q in lines:
            way = np.diff(q, axis=0)
            t = np.clip(((p[:, None] - q[:-1]) * way).sum(axis=2) / np.maximum((way**2).sum(axis=1), 1e-12), 0, 1)
            far = np.minimum(far, np.linalg.norm(p[:, None] - q[:-1] - t[..., None] * way, axis=2).min(axis=1))
        return thick * high / 2 - far

    return inside


# ---------------------------------------------------------------- dust sheets

BODIES = {  # what stands below a sheet: its outline from the top down (how far out, how high), round bars (two ends and their radii), blocks (middle and half sizes);
    # then half the length of the sheet, how far it may reach, and whether it is held on the top of a head
    "figure": ([(0, 1.712), (0.06, 1.70), (0.10, 1.65), (0.12, 1.56), (0.17, 1.46), (0.25, 1.40), (0.29, 1.30), (0.30, 0.95), (0.31, 0.45), (0.34, 0.02)],
               [((0.01, 0.02, 1.55), (0.0, 0.035, 1.615), 0.092, 0.088), ((0, 0, 1.36), (0, 0.01, 1.54), 0.060, 0.055), ((-0.155, 0, 1.355), (0.155, 0, 1.370), 0.066, 0.070), ((0, 0.01, 1.24), (0, 0, 0.98), 0.150, 0.130),
                ((0.225, 0.02, 1.32), (0.245, 0.04, 1.06), 0.050, 0.045), ((0.245, 0.04, 1.06), (0.09, 0.185, 1.15), 0.045, 0.045), ((-0.220, 0, 1.31), (-0.250, 0.01, 0.92), 0.050, 0.045), ((0, 0, 0.95), (0, 0, 0.36), 0.165, 0.200)],
               [((0, 0, 0.17), (0.250, 0.215, 0.17))], 1.62, (0.350, 0.285), True),
    "bust": ([(0, 1.206), (0.06, 1.195), (0.10, 1.14), (0.11, 1.04), (0.17, 0.94), (0.23, 0.86), (0.25, 0.72), (0.26, 0.40), (0.29, 0.02)],
             [((0, 0.01, 1.045), (0, 0.025, 1.110), 0.090, 0.088), ((0, 0, 0.88), (0, 0.01, 1.03), 0.060, 0.055), ((-0.150, 0, 0.835), (0.150, 0, 0.845), 0.075, 0.080), ((0, 0.01, 0.80), (0, 0, 0.74), 0.140, 0.120)],
             [((0, 0, 0.36), (0.205, 0.175, 0.36)), ((0, 0, 0.05), (0.245, 0.200, 0.05))], 1.04, (0.300, 0.245), True),
    "dog": ([(0, 0.82), (0.25, 0.80), (0.42, 0.62), (0.46, 0.30), (0.49, 0.02)],
            [((-0.230, 0, 0.46), (0.200, 0, 0.50), 0.205, 0.195), ((0.300, 0.05, 0.60), (0.240, 0.03, 0.66), 0.095, 0.105), ((0.27, 0.12, 0.36), (0.30, 0.17, 0.20), 0.060, 0.050)],
            [((0, 0, 0.09), (0.420, 0.330, 0.09)), ((-0.02, 0, 0.30), (0.300, 0.220, 0.16))], 1.06, (0.500, 0.400), False),
}


def _flat(half: float, n: int) -> np.ndarray:
    """Where the points of a sheet are when it lies on the floor. Its corners are a little rounded."""
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
    return np.dstack([u, v]) * half * (1 - 0.13 * (u * v) ** 2)[..., None]


def _fallen(what: str, seed: int, fine: bool = True) -> np.ndarray:
    """A sheet that somebody has put over something, after it has come to rest: rows of points. Threads can hardly be stretched, but give way when they are pushed."""
    outline, bars, blocks, half, (far_x, far_y), held = BODIES[what]
    top, crown = outline[0][1], np.array([0.0, 0.03 * held, outline[0][1]])

    def settle(p: np.ndarray, times: int, turns: int, calm: float) -> np.ndarray:
        flat, views = _flat(half, len(p)), []
        cut = [(slice(None), slice(f, -1, 2), slice(None), slice(f + 1, None, 2), 0.5, 0.07) for f in (0, 1)] + [(slice(f, -1, 2), slice(None), slice(f + 1, None, 2), slice(None), 0.5, 0.07) for f in (0, 1)]
        cut += [(slice(f, -1, 2), slice(None, -1), slice(f + 1, None, 2), slice(1, None), 0.20, 0.04) for f in (0, 1)] + [(slice(f, -1, 2), slice(1, None), slice(f + 1, None, 2), slice(None, -1), 0.20, 0.04) for f in (0, 1)]
        cut += [(slice(None), slice(f, -2, 4), slice(None), slice(f + 2, None, 4), 0.10, 0.10) for f in range(4)] + [(slice(f, -2, 4), slice(None), slice(f + 2, None, 4), slice(None), 0.10, 0.10) for f in range(4)]
        for i, j, k, m, pull, push in cut:
            views.append((p[i, j], p[k, m], np.linalg.norm(flat[i, j] - flat[k, m], axis=2), pull, push))
        q, reach = p.reshape(-1, 3), np.linalg.norm(flat, axis=2).ravel()
        old, pinned, pins = q.copy(), np.flatnonzero(reach < 0.055 * held), q[reach < 0.055 * held].copy()
        for _ in range(times):
            move = np.clip((q - old) * calm, -0.02, 0.02)
            old[:] = q
            q += move
            q[:, 2] -= 0.0011
            touched = np.zeros(len(q), dtype=bool)
            for _ in range(turns):
                for a, b, long, pull, push in views:
                    way = b - a
                    share = 1 - long / np.maximum(np.sqrt((way * way).sum(axis=-1)), 1e-9)
                    way *= (np.where(share > 0, pull, push) * share)[..., None]
                    a += way
                    b -= way
                if held:  # no thread reaches further from the top than it is long
                    away = q - crown
                    q[:] = crown + away * np.minimum(1.0, (1.01 * reach + 0.01) / np.maximum(np.sqrt((away * away).sum(axis=1)), 1e-6))[:, None]
                for a, b, r, s in bars:
                    a, b = np.array(a), np.array(b)
                    t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
                    out = q - a - t[:, None] * (b - a)
                    far, wide = np.sqrt((out * out).sum(axis=1)), r + (s - r) * t + 0.006
                    near = far < wide
                    q[near] += out[near] * ((wide - far) / np.maximum(far, 1e-6))[near, None]
                    touched |= near
                for middle, sizes in blocks:
                    off = q - np.array(middle)
                    deep = np.abs(off) - np.array(sizes) - 0.006
                    near = np.flatnonzero(deep.max(axis=1) < 0)
                    axis = deep[near].argmax(axis=1)
                    q[near, axis] -= np.sign(off[near, axis]) * deep[near, axis]
                    touched[near] = True
                share = np.sqrt((q[:, 0] / far_x) ** 2 + (q[:, 1] / far_y) ** 2)
                q[:, :2] /= np.where(q[:, 2] < top - 0.12, np.maximum(share, 1.0), 1.0)[:, None]
                low = q[:, 2] < 0.006
                q[low, 2] = 0.006
                touched |= low
                q[pinned] = pins
            old[touched] += 0.6 * (q - old)[touched]
        return p

    n, turn = 49, 0.55 + 0.45 * seed
    flat, line = _flat(half, n), np.array(outline)
    s, a = np.hypot(flat[..., 0], flat[..., 1]), np.arctan2(flat[..., 1], flat[..., 0]) + turn
    along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    more = np.maximum(s - along[-1], 0.0)
    r = np.interp(s, along, line[:, 0]) + more
    r *= 1 + 0.16 * art.swell(s, 0.25, 0.9) * (humps(np.column_stack([np.cos(a).ravel(), np.sin(a).ravel(), 0.25 * s.ravel()]), 0.55, seed, 3).reshape(n, n) + 0.6 * np.sin(9 * a + seed))
    p = np.dstack([r * np.cos(a), far_y / far_x * r * np.sin(a) + crown[1] * art.swell(s, 0.4, 0.0), np.interp(s, along, line[:, 1]) + 0.1 * more])
    p = settle(np.ascontiguousarray(p), 260, 9, 0.985)
    if fine:
        p = settle(np.ascontiguousarray(zoom(p, (97 / 49, 97 / 49, 1), order=3)), 80, 12, 0.93)
        for _ in range(2):
            p[1:-1, 1:-1] += 0.35 * ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4 - p[1:-1, 1:-1])
    return zoom(p, (145 / len(p), 145 / len(p), 1), order=3)


@cache
def dust_sheet(what: str, seed: int) -> Skin:
    """How it lies. That takes some seconds to work out, so it is kept among the photographs, if there is a place for them."""
    edition = hashlib.sha1((inspect.getsource(_fallen) + inspect.getsource(_flat) + repr(BODIES[what])).encode()).hexdigest()[:8]
    file = ROOT / "made" / f"sheet_{what}_{seed}_{edition}.npy"
    try:
        p = np.load(file).astype(float)
    except OSError:
        p = _fallen(what, seed, file.parent.exists())
        try:
            draft = file.with_suffix(f".{os.getpid()}")
            with draft.open("wb") as f:
                np.save(f, p.astype(np.float32))
            draft.rename(file)
        except OSError:
            pass
    share = np.linspace(0, 1, len(p))
    return sheet(p, normals_of(p, True), np.dstack(np.meshgrid(share, share)), True)


def covered(what: str, seed: int) -> Model:
    """A sculpture that waits under a sheet, on its block of stone."""
    bars, blocks = BODIES[what][1:3]
    stones = [_slab(x - a, x + a, y - b, y + b, z - c, z + c, 0.012) for (x, y, z), (a, b, c) in blocks]
    if what == "figure":
        stones.append(cylinder(bars[-1][3] - 0.004, 0.25, (0, 0, 0.58), 40, bars[-1][2]))
    return [Part(dust_sheet(what, seed), shown("cloth")), Part(join(*stones), real("Marble020", "7f786b", rough=0.5, wide=1.2))]


# ---------------------------------------------------------------- crates


def wound(line, high: float, sides: int = 32) -> Skin:
    """A turned shape with one picture around it that is `high` metres high. The middle of the picture looks along y."""
    line, a = np.asarray(line, dtype=float), np.linspace(0, math.tau, sides + 1)
    way = np.gradient(line, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    around = lambda r, z: np.dstack([np.outer(r, np.sin(a)), -np.outer(r, np.cos(a)), np.outer(z, np.ones(sides + 1))])
    return sheet(around(*line.T), around(way[:, 1], -way[:, 0]), np.dstack([np.outer(np.ones(len(line)), a / math.tau), np.outer((line[:, 1] - line[0, 1]) / high, np.ones(sides + 1))]), True)


def _screws(at, out=(0, 1, 0), radius=0.0048) -> Mesh:
    return many(screw(radius, 0.0012, 10), at, out)


def art_crate(w: float, d: float, h: float, seed: int, lid: bool = True) -> Model:
    """Made to measure for a work of art: sheets of plywood, and battens that are screwed onto them. Its lid is at h, that of its battens."""
    rng, b, t = np.random.default_rng([seed, 61]), 0.018, 0.012
    wide, x, top = 0.072, w / 2, h - 0.014
    panels = [_slab(-x + b, x - b, b, b + t, 0.006, top), _slab(-x + b, x - b, d - b - t, d - b, 0.006, top), _slab(-x + b, -x + b + t, b + t, d - b - t, 0.006, top), _slab(x - b - t, x - b, b + t, d - b - t, 0.006, top)]
    if lid:
        panels.append(_slab(-x + 0.002, x - 0.002, 0.002, d - 0.002, top - 0.012, top))
    boards, heads = [], []
    for side, (y0, y1) in ((-1, (0, b)), (1, (d - b, d))):
        boards += [_slab(-x, x, y0, y1, z, z + wide) for z in (0.0, top - 0.013 - wide)] + [_slab(a, a + wide, y0, y1, wide + 0.001, top - 0.014 - wide) for a in (-x, x - wide)]
        if w > 0.75:
            boards.append(_slab(-wide / 2, wide / 2, y0, y1, wide + 0.001, top - 0.014 - wide))
        if side > 0:
            heads.append(_screws([(a, d, z + rng.uniform(-0.004, 0.004)) for z in (wide / 2, top - 0.013 - wide / 2) for a in np.linspace(-x + 0.035, x - 0.035, round(w / 0.17))]))
            heads.append(_screws([(s * (x - wide / 2), d, z) for s in (1, -1) for z in np.linspace(wide + 0.06, top - wide - 0.07, max(2, round(h / 0.2)))]))
    for s in (1, -1):
        a, c = sorted((s * x, s * (x - b)))
        boards += [_slab(a, c, b + 0.001, d - b - 0.001, z, z + wide) for z in (0.0, top - 0.013 - wide)] + [_slab(a, c, d / 2 - wide / 2, d / 2 + wide / 2, wide + 0.001, top - 0.014 - wide)]
        heads.append(_screws([(s * x, y, z) for z in (wide / 2, top - 0.013 - wide / 2) for y in np.linspace(0.05, d - 0.05, 4)], (s, 0, 0)))
    if lid:
        boards += [_slab(-x, x, y, y + wide, top, h) for y in (0.0, d - wide)]
        heads.append(_screws([(a, y, h - 0.0008) for y in (wide / 2, d - wide / 2) for a in np.linspace(-x + 0.04, x - 0.04, round(w / 0.2))], (0, 0, 1)))
    woods = [PINE[i] for i in rng.integers(3, size=len(boards))]
    model = [Part(join(*panels), PLY[seed % 2]), *(Part(join(*(m for m, c in zip(boards, woods) if c is wood)), wood) for wood in PINE if wood in woods), Part(join(*heads), ZINC)]
    return model


def handle_with_care(w: float, d: float, h: float, seed: int, y: float | None = None) -> Model:
    """The marks on the front of such a crate: a glass and two arrows, a number, and the slip of a carrier."""
    y, s = (d - 0.018 if y is None else y) + 0.0006, min(w * 0.55, h) * 0.17
    left, z = -w * 0.21 if w > 0.75 else 0.0, h * 0.55
    shapes = [within([(left + a * s, z + b * s) for a, b in line]) for line in (
        [(-0.52, 1.0), (-0.36, 0.12), (-0.08, 0.02), (-0.08, -0.66), (-0.40, -0.78), (-0.40, -0.92), (0.40, -0.92), (0.40, -0.78), (0.08, -0.66), (0.08, 0.02), (0.36, 0.12), (0.52, 1.0)],
        *([(c - 0.09, -0.92), (c - 0.09, 0.40), (c - 0.32, 0.40), (c, 1.0), (c + 0.32, 0.40), (c + 0.09, 0.40), (c + 0.09, -0.92)] for c in (-1.12, 1.12)))]
    glass = lambda p: np.max([-shape(p) for shape in shapes], axis=0)
    marks = [brushed(glass, y, (left - 1.6 * s, left + 1.6 * s, z - 1.1 * s, z + 1.15 * s), seed)]
    words, high = ("HAUL 20", "NO 17", "ROOM 3", "L 208")[seed % 4], 0.42 * s
    marks.append(brushed(_written(words, high, left, z - 1.75 * s), y, (left - 2.6 * s, left + 2.6 * s, z - 1.9 * s, z - 1.3 * s), seed + 5, 0.0028))
    model = [Part(join(*(m for m in marks if m is not None)), INK)]
    if w > 0.75:
        x, up, tilt = -w * 0.24, h * 0.56, 0.05 * math.sin(3 * seed + 1)
        flat = picture(shown("notice"), (0, 1, 0, 1), box_of(-0.08, 0.08, -0.055, 0.055), 0.0)
        model += placed([flat], (x, y, up), 0.0, tilt)
    return model


def crate(w: float, d: float, h: float, seed: int) -> Model:
    """One of those in which things wait: of plywood with battens, or of rough boards. Its upper side is at h."""
    if seed % 4 < 2:
        return [*art_crate(w, d, h, seed), *handle_with_care(w, d, h, seed)]
    ropes = [cabinets.handle_of_rope(s * w / 2, d / 2, 0.66 * h, s) for s in (1, -1)]
    boards = cabinets.crate(w, d, h, (PINE if seed % 2 else DARK_WOOD), real("Rust004", "3a2a20", rough=0.8), STRAW[2], seed, 4 if h < 0.4 else 5)
    mark = brushed(_written(("NO 4", "UP")[seed % 2], 0.085, 0.0, 0.42 * h), d - 0.0125, (-0.24, 0.24, 0.40 * h, 0.42 * h + 0.10), seed)
    return [*boards, Part(join(*ropes), real("Rope001", "7a6847", rough=0.95)), Part(mark, INK)]


def straw(x0, x1, y0, y1, z: float, count: int, seed: int, over: float = 0.05) -> Model:
    """A bed of it whose top is about at z, with single straws that stick out."""
    rng = np.random.default_rng([seed, 12])
    x, y = np.meshgrid(np.linspace(x0, x1, 40), np.linspace(y0, y1, 30))
    p = np.column_stack([x.ravel(), y.ravel(), np.zeros(x.size)])
    rise = 0.020 * humps(p, 0.20, seed, 4)
    bed = np.dstack([x, y, z + rise.reshape(x.shape)])
    model = [Part(net(bed), STRAW[2])]
    for k, colour in enumerate(STRAW):
        n = count // 3
        at = np.column_stack([rng.uniform(x0, x1, n), rng.uniform(y0, y1, n), np.zeros(n)])
        at[:, 2] = z + 0.020 * humps(at, 0.20, seed, 4) + rng.uniform(-0.004, 0.012, n)
        to = np.column_stack([rng.normal(0, 1, (n, 2)), rng.normal(0.03, 0.16, n)])
        long = rng.uniform(0.04, 0.17, n)
        end = at + to / np.linalg.norm(to, axis=1, keepdims=True) * long[:, None]
        inside = (end[:, 0] > x0 - 0.01) & (end[:, 0] < x1 + 0.01) & (end[:, 1] > y0 - 0.01) & (end[:, 1] < y1 + over)
        model.append(Part(blades(at[inside], to[inside], long[inside], rng, 0.0014), colour))
    return model


def open_crate(w: float, d: float, h: float) -> Model:
    """What was in it is gone. Its lid leans on it, and straw hangs over the edge."""
    model = [*art_crate(w, d, h + 0.014, 0, lid=False), *handle_with_care(w, d, h, 0)]
    x = w / 2
    inner = [_slab(-x + 0.020, x - 0.020, y, y + 0.003, 0.30, h - 0.006) for y in (0.031, d - 0.034)]
    panel = [_slab(-x, x, 0, 0.012, 0, d)]
    battens = [_slab(-x, x, 0.012, 0.030, z, z + 0.072) for z in (0.0, d - 0.072)] + [_slab(a, a + 0.072, 0.012, 0.030, 0.073, d - 0.073) for a in (-x, x - 0.072)]
    heads = [_screws([(a, 0.030, z) for z in (0.036, d - 0.036) for a in np.linspace(-x + 0.05, x - 0.05, 5)])]
    lid = placed([Part(join(*panel), PLY[0]), Part(join(*battens), PINE[1]), Part(join(*heads), ZINC)], (0.10, d + 0.185, 0.004), 0.0, 0.0, 0.30)
    return [*model, Part(join(*inner), PLY[0]), *lid, *straw(-x + 0.032, x - 0.032, 0.035, d - 0.035, h - 0.075, 2400, 12, 0.0)]


# ---------------------------------------------------------------- racks

KRAFT, TWINE, LINEN = real("Paper004", "7a5f3f", rough=0.75), real("Rope001", "a3967a", wide=0.02), real("rough_linen", "8f8470", wide=0.3, rough=0.95)
WRAPS = KRAFT, real("Fabric028", "55585a", wide=0.5, rough=0.95), KRAFT, real("Paper003", "8e8c82", wide=0.5, rough=0.35, coat=0.25)  # paper, a blanket, foil
SERIES = ("stripes", 1.40, 1.60, 3), ("planes", 1.90, 1.80, 0), ("bands", 1.70, 1.30, 2), ("arcs", 1.70, 1.45, 4), ("circles", 1.70, 1.62, 1)  # as they hang in the rooms. What is in the store was painted beside them
RAW = ("back", 1.60, 1.50, 5), ("back", 1.72, 1.70, 2)
CARVED = {  # frames that were scanned: how deep they are here, how much of their width and height is picture, and how far in that lies
    "fancy_picture_frame_01": (0.024, 0.894, 0.862, 0.25), "fancy_picture_frame_02": (0.034, 0.594, 0.649, 0.09),
}


def _side(which, x: float, y0: float, y1: float, z0: float, z1: float, s: int, seed: int) -> Part:
    """One side of a picture on edge that looks along x or, with `s` below 0, against it: a piece of a painting as large as that was
    painted, or the raw back of one."""
    design, wide, high, _ = which
    rng, a, b = np.random.default_rng([seed, 45]), y1 - y0, z1 - z0
    along, up = np.array([0.0, 1, 1, 0]) if s > 0 else np.array([1.0, 0, 0, 1]), np.array([0.0, 0, 1, 1])
    if design != "back":
        if b > high or seed % 3 == 0:  # it was painted lying on its side
            along, up, a, b = up, 1 - along, b, a
        along, up = rng.uniform(0, 1 - a / wide) + along * a / wide, rng.uniform(0, 1 - b / high) + up * b / high
    v = np.array([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)])
    return Part(Skin(v, np.array([(0, 1, 2), (0, 2, 3)])[:, ::s], np.column_stack([along, up]), np.tile((float(s), 0.0, 0.0), (4, 1))), painted(*which))


def packed_picture(x: float, y1: float, z: float, tall: float, pick: int, seed: int) -> Model:
    """One painting on edge between y = 0.05 and y1: bare on its stretcher, in a frame, or wrapped up for a journey. Some show their backs."""
    rng, t, y0, top, kind, s = np.random.default_rng([seed, 44]), 0.0125, 0.05, z + tall, seed % 5, 1 if seed % 2 else -1
    which, middle, far = SERIES[pick % 5], (y0 + y1) / 2, lambda way, off: x + way * off

    def slab(way, off0, off1, *rest, round_by=0.0) -> Mesh:
        return _slab(*sorted((far(way, off0), far(way, off1))), *rest, round_by)

    def slip(way, off, y, up, tilt) -> Model:
        return placed([picture(shown("notice"), (0, 1, 0, 1), box_of(-0.075, 0.075, -0.052, 0.052), 0.0)], (far(way, off), y, up), -way * math.pi / 2, tilt)

    if kind in (0, 3):  # a canvas: its linen goes around the edges and is held there by tacks
        sides = [slab(s, -t, t, y0, y1, a, a + 0.003) for a in (z, top - 0.003)] + [slab(s, -t, t, a, a + 0.003, z, top) for a in (y0, y1 - 0.003)]
        bars = [slab(s, -t, 0.006, *ends) for ends in ((y1 - 0.055, y1 - 0.003, z + 0.003, top - 0.003), (y0 + 0.003, y0 + 0.055, z + 0.003, top - 0.003), (y0 + 0.055, y1 - 0.055, z + 0.003, z + 0.055), (y0 + 0.055, y1 - 0.055, top - 0.055, top - 0.003), (y0 + 0.055, y1 - 0.055, z + tall / 2 - 0.025, z + tall / 2 + 0.025))]
        tacks = _screws([(far(s, 0.004 + rng.normal(0, 0.0012)), y1 + 0.0004, a) for a in np.arange(z + 0.03, top - 0.02, 0.066)], (0, 1, 0), 0.0036)
        model = [Part(join(*sides), LINEN), Part(join(*bars), PINE[seed % 3]), _side(which, far(s, t + 0.0003), y0, y1, z, top, s, seed), _side(RAW[seed % 2], far(s, t - 0.003), y0 + 0.003, y1 - 0.003, z + 0.003, top - 0.003, -s, seed), Part(tacks, STEEL)]
        if seed % 3 == 0:  # the paint has run around its edge
            u = rng.uniform(0.05, 0.9)
            model.append(picture(painted(*which), (u, u + 0.6 * tall / which[1], 0.30, 0.31), [(x - t, z), (x + 0.3 * t * s, z), (x + 0.3 * t * s, top), (x - t, top)] if s < 0 else [(x - 0.3 * t, z), (x + t, z), (x + t, top), (x - 0.3 * t, top)], y1 + 0.0003))
        return [*model, *slip(-s, -t + 0.0156, y1 - 0.17, top - 0.15, 0.03)]
    if kind == 1:  # wrapped up
        wrap = WRAPS[seed // 5 % 4]
        model = [Part(rounded_block((t + 0.002, (y1 - y0) / 2, tall / 2), 0.006, (x, middle, z + tall / 2)), wrap), *slip(1, t + 0.0026, y1 - 0.15, z + 0.62 * tall, 0.04), *slip(-1, t + 0.0026, y1 - 0.15, z + 0.55 * tall, -0.03)]
        if wrap is WRAPS[1]:  # with two belts around it
            return [*model, Part(join(*(_slab(x - t - 0.0032, x + t + 0.0032, y0, y1 + 0.0013, a, a + 0.036) for a in (z + 0.24 * tall, z + 0.76 * tall))), real("Carpet001", "8a4a22", rough=0.8))]
        if wrap is WRAPS[3]:  # with tape
            return [*model, Part(join(_slab(x - t - 0.0024, x + t + 0.0024, y0, y1 + 0.0004, z + 0.44 * tall, z + 0.44 * tall + 0.048), _slab(x - t - 0.0024, x + t + 0.0024, middle - 0.024, middle + 0.024, z, top + 0.0004)), real("Plastic018A", "6f5434", rough=0.25, coat=0.4))]
        up, along, out = z + tall * rng.uniform(0.35, 0.65), y0 + (y1 - y0) * rng.uniform(0.35, 0.65), t + 0.003
        lines = [(x - out, y0, up), (x - out, y1 + 0.002, up), (x + out, y1 + 0.002, up), (x + out, y0, up)], [(x - out, along, z), (x - out, along, top + 0.002), (x + out, along, top + 0.002), (x + out, along, z)]
        return [*model, Part(join(*(tube(line, 0.0016, 6) for line in lines)), TWINE)]
    if kind == 2:  # in a frame of carved and gilded wood
        name = "fancy_picture_frame_02" if seed % 10 == 7 else "fancy_picture_frame_01"
        deep, a, b, share = CARVED[name]
        half_y, half_z = a * (y1 - y0) / 2, b * tall / 2
        model = [*placed(scan(name, (y1 - y0, deep, tall), only=name, rough=0.42), (far(s, -t), middle, z), -s * math.pi / 2), _side(which, far(s, share * deep - t + 0.001), middle - half_y, middle + half_y, z + tall / 2 - half_z, z + tall / 2 + half_z, s, seed)]
    else:  # in a plain black one, with a border of card around it
        v, f = edging([(-tall / 2, y0), (tall / 2, y0), (tall / 2, y1), (-tall / 2, y1)], [(0.0, -t), (0.0, t - 0.002), (0.002, t), (0.022, t), (0.024, t - 0.002), (0.024, -t)], closed=True)  # looks along its y; turned so that this becomes x
        m = 0.15
        model = [Part((np.column_stack([far(s, v[:, 1]), v[:, 2], z + tall / 2 + v[:, 0]]), np.asarray(f)[:, ::s]), art.EBONY), Part(slab(s, -0.7 * t, 0.2 * t, y0 + 0.022, y1 - 0.022, z + 0.022, top - 0.022), real("Paper001", "a1967e", rough=0.8)), _side(which, far(s, 0.2 * t + 0.0006), y0 + m, y1 - m, z + 1.2 * m, top - m, s, seed)]
    # its back: a sheet of brown paper that keeps the dust out, and the wire it hung on
    back = [slab(-s, t - 0.003, t + 0.0006, y0 + 0.012, y1 - 0.012, z + 0.012, top - 0.012)]
    wire = tube(hanging([(far(-s, t + 0.003), y0 + 0.03, z + 0.70 * tall), (far(-s, t + 0.004), middle, z + 0.70 * tall + 0.045), (far(-s, t + 0.003), y1 - 0.03, z + 0.70 * tall)], 8), 0.0011, 6)
    return [*model, Part(join(*back), KRAFT), Part(wire, STEEL), *slip(-s, t + 0.0012, y1 - 0.16, z + 0.83 * tall, -0.02)]


def tag(x: float, y: float, z: float, seed: int) -> Model:
    """A number on a string. It hangs on something that looks along y."""
    a = 0.25 * math.sin(5 * seed)
    card = [_slab(-0.016, 0.016, 0.0, 0.0008, -0.062, -0.022)]
    lines = [box_of(-0.011, -0.011 + long, -0.040 - 0.007 * k, -0.0385 - 0.007 * k) for k, long in enumerate((0.020, 0.014, 0.018))]
    string = tube([(0, 0.0004, -0.026), (0.001, 0.0006, 0.0)], 0.0005, 5)
    return placed([Part(join(*card), PAPER), Part(tiled(lines, depth=0.0010), INK), Part(string, TWINE)], (x, y, z), 0.0, a)


def rack_frame(w: float, d: float, h: float, bays) -> Model:
    """Posts of rough timber with rails between them, a floor of boards with felt on it, and screws."""
    posts = [_slab(x - 0.02, x + 0.02, y, y + 0.04, 0, h) for x in bays for y in (0.0, d - 0.04)]
    rails = [_slab(-w / 2, w / 2, y, y + 0.022, z, z + 0.05) for y in (0.040, d - 0.062) for z in (0.03, h - 0.05)] + [_slab(x - 0.011, x + 0.011, 0.04, d - 0.04, h - 0.045, h - 0.005) for x in bays]
    floor = [_slab(-w / 2 + 0.002, w / 2 - 0.002, y, y + 0.088, 0.080, 0.098) for y in np.arange(0.003, d - 0.08, 0.0935)]
    felt = [_slab(-w / 2 + 0.02, w / 2 - 0.02, y, y + 0.10, 0.098, 0.109) for y in (0.10, d - 0.22)]
    heads = _screws([(x + a, d, z) for x in bays for a in (-0.008, 0.008) for z in (0.055, h - 0.025)])
    return [Part(join(*posts[::2]), DARK_WOOD[0]), Part(join(*posts[1::2], *rails[1::2]), DARK_WOOD[1]), Part(join(*rails[::2], *floor), DARK_WOOD[2]), Part(join(*felt), real("dirty_carpet", "4a463d", rough=0.95)), Part(heads, ZINC)]


@cache
def small_casts() -> dict[str, Model]:
    """Plaster casts for a shelf: heads, animals and feet, each standing on z = 0, no more than 0.3 m high and looking along y."""
    plaster = dict(rough=0.85, metal=0.0)
    foot, head = scaled(art.small_foot(0.040), 0.27), art.statue_head()
    return {
        "bust": scan("marble_bust_01", (None, None, 0.30), tint="b9b1a0", **plaster), "lion": scan("lion_head", (None, None, 0.25), tint="aea593", **plaster), "horse": scan("horse_head", (None, None, 0.285), tint="b5ac9a", **plaster),
        "foot": [Part(moved(foot, (0, 0, -foot[0][:, 2].min())), art.CASTS[1])], "head": placed(head, (0, 0, -min(p.mesh[0][:, 2].min() for p in head))),
    }


def cast_shelf(w: float, d: float, h: float, levels) -> Model:
    """Casts of plaster on racking of sheet steel, with tags on them, and a box of what broke off."""
    model = [*_shelving(w, d, h, [z + 0.002 for z in levels])]
    casts = small_casts()
    rows = ((0, -0.44, 0.35, "foot"), (0, -0.05, -0.25, "lion"), (0, 0.32, 0.15, "foot"), (1, -0.49, 0.25, "bust"), (1, -0.22, -0.30, "head"), (1, 0.34, 0.10, "lion"), (2, 0.52, 0.30, "bust"), (3, -0.36, -0.35, "horse"), (3, 0.0, 0.2, "head"), (3, 0.36, 0.15, "foot"))
    for k, (level, x, yaw, what) in enumerate(rows):
        z = levels[level] + 0.022
        one = casts[what]
        middle = np.mean([p.mesh[0].mean(axis=0) for p in one], axis=0)
        model += placed(placed(one, (-middle[0], -middle[1], 0)), (x, 0.20, z), yaw)
        model += tag(x + 0.09, d - 0.004, z - 0.005, k) if k % 2 == 0 else []
    return model


def fallen_lamp() -> Model:
    """A builder's lamp on its stand has fallen over and still burns. It shines along y."""
    light = scan("flood_lights", (0.268, None, None), only="flood_lights_standing_single_light")
    high = max(p.mesh[0][:, 1].max() for p in light)
    model = placed(light, (0, 0.022 - high, 0.030))
    stand = scan("flood_lights", (0.60, 0.40, 0.84), turn=180, only="flood_lights_standing_single_stand", back=False)
    stand = placed(stand, (0, 0, 0), 0, 0, -math.pi / 2 - 0.085)
    low = min(p.mesh[0][:, 2].min() for p in stand)
    model += placed(stand, (0, -1.045, 0.004 - low))
    fork = [(-0.128, -0.085, 0.120), (-0.128, -0.215, 0.120), (0.128, -0.215, 0.120), (0.128, -0.085, 0.120)]
    metal = [pipe(fork, 0.007, 0.03, 10), tube([(0, -0.212, 0.120), (0, -0.33, 0.125)], 0.014, 14)]
    knobs = [put(turned([(0, 0), (0.017, 0), (0.018, 0.004), (0.015, 0.016), (0, 0.018)], 10), (s * 0.128, -0.085, 0.120), (s, 0, 0)) for s in (1, -1)]
    lead = hanging([(0.05, -0.17, 0.10), (0.16, -0.22, 0.02), (0.27, -0.42, 0.006), (0.20, -0.66, 0.006), (0.28, -0.90, 0.006), (0.18, -1.02, 0.006)], 8)
    return [*model, Part(join(*metal), STEEL), Part(join(*knobs, tube(lead, 0.0045, 8)), RUBBER)]


# ---------------------------------------------------------------- the café

CREAM_TILE, TEAL_TILE = ([real("used_lacquer", code, wide=0.5, rough=0.24, coat=0.4) for code in codes] for codes in (("a1967c", "958a70", "a99f86", "7d725b"), ("384f49", "324740", "405850", "2b3a35")))  # the last of each is for what is near the floor
GROUT, BAR = real("grey_plaster", "5d574d", wide=0.5), real("wood_table_001", "4a2a18", rough=0.32, coat=0.35)
INOX, BAKELITE = real("Metal009", "9b9d9e", rough=0.28, wide=0.4), real("Plastic006", "17171a", rough=0.30, coat=0.4)
CHINA = real("used_lacquer", "c9c3b4", wide=0.4, rough=0.16, coat=0.5)


def _cup(sides: int = 28) -> Mesh:
    """An espresso cup with its ear, on z = 0."""
    body = turned([(0, 0), (0.019, 0), (0.020, 0.004), (0.029, 0.022), (0.0325, 0.045), (0.0330, 0.056), (0.0312, 0.0565), (0.0305, 0.045), (0.0270, 0.024), (0.018, 0.008), (0, 0.007)], sides)
    ear = tube(curve([(0.031, 0, 0.044), (0.044, 0, 0.044), (0.047, 0, 0.032), (0.040, 0, 0.020), (0.028, 0, 0.018)], 12), 0.0032, 8)
    return join(body, ear)


def espresso_machine(x0: float, x1: float, y0: float, y1: float, z: float) -> Model:
    """For two baristas, of bent stainless steel, 0.42 m high without the cups that dry on it."""
    rng, w, middle = np.random.default_rng(31), x1 - x0, (x0 + x1) / 2
    side = [[(y1 - 0.175, z + 0.262), (y1 - 0.030, z + 0.285), (y1 - 0.022, z + 0.300), (y1 - 0.040, z + 0.372), (y1 - 0.055, z + 0.385), (y0 + 0.012, z + 0.385), (y0, z + 0.373), (y0, z + 0.262)], [(y0, z + 0.135), (y1 - 0.175, z + 0.135), (y1 - 0.175, z + 0.262), (y0, z + 0.262)], [(y0, z + 0.045), (y1 - 0.022, z + 0.045), (y1 - 0.010, z + 0.055), (y1 - 0.010, z + 0.100), (y1 - 0.175, z + 0.135), (y0, z + 0.135)]]
    hood = [(y0, z + 0.240), (y1 - 0.170, z + 0.240), (y1 - 0.170, z + 0.262), (y1 - 0.032, z + 0.285), (y1 - 0.024, z + 0.300), (y1 - 0.042, z + 0.370), (y1 - 0.057, z + 0.383), (y0 + 0.014, z + 0.383), (y0, z + 0.370)]
    foot = [(y0, z + 0.045), (y1 - 0.020, z + 0.045), (y1 - 0.012, z + 0.053), (y1 - 0.012, z + 0.092), (y1 - 0.020, z + 0.100), (y0, z + 0.100)]
    steel = [moulding(hood, x0 + 0.014, x1 - 0.014), moulding(foot, x0 + 0.014, x1 - 0.014), _slab(x0 + 0.014, x1 - 0.014, y0, y1 - 0.180, z + 0.100, z + 0.240)]
    cheeks = [moulding(part, a, a + 0.0135) for part in side for a in (x0, x1 - 0.0135)]
    grid = [_slab(a, a + 0.004, y1 - 0.170, y1 - 0.022, z + 0.100, z + 0.104) for a in np.arange(x0 + 0.03, x1 - 0.03, 0.013)]
    rail = [pipe([(x0 + 0.02, y0 + 0.02, z + 0.425), (x1 - 0.02, y0 + 0.02, z + 0.425), (x1 - 0.02, y1 - 0.075, z + 0.425), (x0 + 0.02, y1 - 0.075, z + 0.425)], 0.0045, 0.02, 10, closed=True), *(cylinder(0.004, 0.021, (a, b, z + 0.404), 10) for a in (x0 + 0.025, middle, x1 - 0.025) for b in (y0 + 0.02, y1 - 0.075))]
    chrome, black = [*rail], [_slab(x0 + 0.02, x1 - 0.02, y1 - 0.166, y1 - 0.024, z + 0.094, z + 0.0995)]
    feet = [cylinder(0.018, 0.0225, (a, b, z + 0.0225), 18, 0.014) for a in (x0 + 0.05, x1 - 0.05) for b in (y0 + 0.04, y1 - 0.07)]
    for a in (middle - 0.125, middle + 0.125):  # a group: its head, and the holder that is locked into it
        at = y1 - 0.105
        chrome += [moved(turned([(0, 0.030), (0.030, 0.030), (0.034, 0.034), (0.034, 0.064), (0.028, 0.070), (0.028, 0.092), (0, 0.092)], 32), (a, at, z + 0.175)), moved(turned([(0, 0.0), (0.022, 0.0), (0.031, 0.008), (0.033, 0.030), (0, 0.030)], 32), (a, at, z + 0.176))]
        chrome += [tube([(a, at + 0.030, z + 0.190), (a, at + 0.062, z + 0.187)], 0.0065, 12), tube([(a - 0.012, at, z + 0.180), (a - 0.013, at, z + 0.160)], 0.005, 10), tube([(a + 0.012, at, z + 0.180), (a + 0.013, at, z + 0.160)], 0.005, 10)]
        black.append(moved(turned([(0, 0), (0.0085, 0), (0.0125, 0.008), (0.0115, 0.034), (0.0145, 0.064), (0.0110, 0.074), (0, 0.075)], 20), (a, at + 0.050, z + 0.188), 0, 0, -math.pi / 2 - 0.10))
        black += [_slab(a - 0.045 + 0.024 * k, a - 0.027 + 0.024 * k, y1 - 0.031, y1 - 0.0245, z + 0.313, z + 0.329, 0.002) for k in range(4)]
    for s, a in ((-1, x0 + 0.045), (1, x1 - 0.045)):  # steam
        chrome.append(pipe([(a, y1 - 0.12, z + 0.262), (a, y1 - 0.085, z + 0.235), (a + 0.006 * s, y1 - 0.060, z + 0.120)], 0.0045, 0.02, 10))
        black.append(put(turned([(0, 0), (0.019, 0), (0.020, 0.006), (0.017, 0.020), (0, 0.022)], 8), (a, y1 - 0.033, z + 0.342), (0, 1, 0.26)))
    gauge = [put(turned([(0, 0), (0.030, 0), (0.030, 0.010), (0.026, 0.0125), (0.0255, 0.008), (0, 0.008)], 32), (middle, y1 - 0.036, z + 0.332), (0, 1, 0.24))]
    face = placed([picture(shown("dial"), (0, 1, 0, 1), disc(0, 0, 0.0256, n=28), 0.0)], (middle, y1 - 0.0265, z + 0.3345), 0, 0, 0.24)
    cups, one = [], _cup()
    for i in range(6):
        for j in range(3):
            if rng.random() < 0.82:
                cups.append(moved(one, (x0 + 0.065 + 0.085 * i + rng.uniform(-0.006, 0.006), y0 + 0.065 + 0.088 * j, z + 0.386 + 0.057), rng.uniform(0, math.tau), math.pi))
    heads = [put(screw(0.0042, 0.0016, 12), (s * (w / 2 + 0.0002) + middle, b, c), (s, 0, 0)) for s in (1, -1) for b, c in ((y0 + 0.03, z + 0.08), (y0 + 0.03, z + 0.35), (y1 - 0.08, z + 0.35), (y1 - 0.09, z + 0.08))]
    return [Part(join(*steel), INOX), Part(join(*cheeks), real("PaintedMetal004", "6d1f1b", rough=0.30, coat=0.4)), Part(join(*grid, *chrome, *gauge, *heads), CHROME), Part(join(*black, *feet), BAKELITE), Part(join(*cups), CHINA), *face]


def cake_case(x0: float, x1: float, y0: float, y1: float, z: float) -> Model:
    """A box of glass with a lamp in it, and what nobody bought."""
    t, h = 0.009, 0.318
    posts = [_slab(a, a + t, b, b + t, z + 0.016, z + h - 0.010) for a in (x0, x1 - t) for b in (y0, y1 - t)]
    rims = [_slab(x0, x1, b, b + t, c, c + t) for b in (y0, y1 - t) for c in (z + 0.016, z + h - 0.010)] + [_slab(a, a + t, y0 + t, y1 - t, c, c + t) for a in (x0, x1 - t) for c in (z + 0.016, z + h - 0.010)]
    middle = (x0 + x1) / 2  # its front is of two panes that slide. Somebody has pushed one behind the other
    panes = [_slab(middle - 0.02, x1 - t, y1 - 0.0045, y1 - 0.0015, z + 0.025, z + h - 0.010), _slab(middle + 0.01, x1 - t, y1 - 0.0090, y1 - 0.0060, z + 0.025, z + h - 0.010), *(_slab(a, a + 0.004, y0 + t, y1 - t, z + 0.025, z + h - 0.010) for a in (x0 + 0.0025, x1 - 0.0065)), _slab(x0 + t, x1 - t, y0 + t, y1 - t, z + h - 0.008, z + h - 0.003)]
    model = [Part(join(*posts, *rims), CHROME), Part(_slab(x0, x1, y0, y1, z, z + 0.016, 0.003), INOX), *(Part(pane, GLASS) for pane in panes)]
    lamp = [Part(moved(cylinder(0.0065, 0.28, sides=14), ((x0 + x1) / 2, y0 + 0.030, z + h - 0.026), 0, math.pi / 2), paint("ffdca6", glow=3.0)), Part(join(_slab(x0 + 0.05, x1 - 0.05, y0 + 0.012, y0 + 0.022, z + h - 0.045, z + h - 0.011), *(_slab(a, a + 0.012, y0 + 0.012, y0 + 0.042, z + h - 0.038, z + h - 0.012) for a in (x0 + 0.085, x1 - 0.097))), INOX)]
    stands = [moved(turned([(0, 0), (r * 0.55, 0), (r * 0.50, 0.006), (0.012, 0.012), (0.012, 0.030), (r * 0.9, 0.036), (r, 0.042), (r, 0.045), (0, 0.041)], 48), (a, b, z + 0.016)) for a, b, r in ((x0 + 0.135, 0.215, 0.112), (x0 + 0.375, 0.205, 0.098))]
    cakes = [*placed(scan("strawberry_chocolate_cake", (0.200, None, None), back=False), (x0 + 0.135, 0.215, z + 0.058)), *placed(scan("carrot_cake", (0.172, None, None), back=False), (x0 + 0.375, 0.205, z + 0.058))]
    board = _slab(x1 - 0.255, x1 - 0.030, 0.095, 0.345, z + 0.016, z + 0.030, 0.006)
    rolls = [p for k, (a, b, turn, up) in enumerate(((0.195, 0.140, 0.3, 0), (0.085, 0.150, 1.9, 0), (0.190, 0.220, 2.6, 0), (0.090, 0.235, 0.1, 0), (0.145, 0.300, 0.25, 0), (0.140, 0.185, 1.2, 0.042))) for p in placed(scan("croissant", (0.125, None, None), back=False), (x1 - a, b, z + 0.0302 + up), turn)]
    slips = [Part(moved(_slab(-0.022, 0.022, 0, 0.0012, 0, 0.030), (a, 0.352, z + 0.017), 0, 0, 0.25), PAPER) for a in (x0 + 0.135, x0 + 0.375, x1 - 0.14)]
    return [*model, *lamp, Part(join(*stands), CHINA), *cakes, Part(board, BAR), *rolls, *slips]


def bar(w: float, d: float, h: float) -> Model:
    """The counter: tiles in two colours, some of them broken, under a top of dark wood."""
    rng, x = np.random.default_rng(8), w / 2
    tiles: dict[Paint, list[Mesh]] = {}
    size, count = (w - 0.036) / 17, 5
    for i in range(17):
        for j in range(count):
            gone = (i, j) in ((3, 0), (4, 0), (11, 0), (15, 1), (16, 0))
            if gone:
                continue
            colour = (CREAM_TILE if (i + j + ((i, j) in ((6, 1), (13, 2)))) % 2 else TEAL_TILE)[3 if rng.random() < 0.75 - 0.45 * j else rng.integers(3)]  # two were put in later, and not where they belong
            a, c = -x + 0.018 + i * size, 0.100 + j * (h - 0.150) / count
            half = ((size - 0.004) / 2, 0.0045, ((h - 0.150) / count - 0.004) / 2)
            tiles.setdefault(colour, []).append(moved(block(half), (a + size / 2, d - 0.0225 + rng.uniform(-0.0004, 0.0004), c + half[2] + 0.002), rng.normal(0, 0.004), 0, rng.normal(0, 0.004)))
    for s in (1, -1):  # its ends
        for i in range(4):
            for j in range(count):
                half = (0.0045, (d - 0.045) / 8 - 0.002, ((h - 0.150) / count - 0.004) / 2)
                tiles.setdefault((CREAM_TILE if (i + j) % 2 else TEAL_TILE)[3 if rng.random() < 0.75 - 0.45 * j else rng.integers(3)], []).append(block(half, (s * (x - 0.0055), 0.010 + (2 * i + 1) * (d - 0.045) / 8, 0.100 + (j + 0.5) * (h - 0.150) / count)))
    core = _slab(-x + 0.010, x - 0.010, 0.0, d - 0.027, 0.095, h - 0.040)
    edges = [_slab(s * (x - 0.009) - 0.009, s * (x - 0.009) + 0.009, d - 0.030, d - 0.014, 0.095, h - 0.040, 0.004) for s in (1, -1)] + [_slab(-x, x, d - 0.030, d - 0.014, 0.080, 0.098)]
    nose = [(0.0, h - 0.040), (d - 0.012, h - 0.040), (d - 0.004, h - 0.036), (d, h - 0.026), (d, h - 0.012), (d - 0.003, h - 0.003), (d - 0.010, h), (0.0, h)]
    top = moulding(nose, -x - 0.010, x + 0.010)
    kick = [_slab(-x + 0.03, x - 0.03, 0.02, d - 0.07, 0.0, 0.095)]
    return [*(Part(join(*some), colour) for colour, some in tiles.items()), Part(core, GROUT), Part(join(*edges), BRASS), Part(top, BAR), Part(join(*kick), INOX)]


def menu(w: float = 1.90, h: float = 0.60) -> Model:
    """A board with the prices of long ago in chalk. Its lower edge is at z = 0."""
    x = w / 2
    frame = edging([(-x, 0), (x, 0), (x, h), (-x, h)], [(-0.034, 0.0), (-0.034, 0.018), (-0.028, 0.024), (-0.006, 0.022), (0.0, 0.016), (0.004, 0.008)], closed=True)
    hooks = [pipe([(s * 0.7, 0.012, h + 0.030), (s * 0.7, 0.012, h + 0.075), (s * 0.7, 0.0, h + 0.085)], 0.0025, 0.01, 8) for s in (1, -1)]
    return [picture(shown("card"), (0, 1, 0, 1), box_of(-x, x, 0, h), 0.008), Part(_slab(-x, x, 0.0, 0.007, 0, h), PLY[1]), Part(frame, PINE[1]), Part(join(*hooks), BLACK)]


def trolley(w: float, d: float, h: float) -> Model:
    """For cakes: two enamelled trays in a frame of brass tube, on castors. Its upper side is at h."""
    x, frame = w / 2 - 0.014, []
    for s in (1, -1):
        frame.append(pipe([(s * x, 0.018, 0.062), (s * x, 0.018, h + 0.100), (s * x, 0.018, h + 0.104)], 0.0095, 0.0, 14))
        frame.append(tube([(s * x, d - 0.018, 0.062), (s * x, d - 0.018, h - 0.004)], 0.0095, 14))
        frame.append(moved(turned([(0, 0), (0.0095, 0), (0.0115, 0.003), (0.006, 0.009), (0, 0.010)], 16), (s * x, d - 0.018, h - 0.005)))
        frame.append(tube([(s * x, 0.018, 0.300), (s * x, d - 0.018, 0.300)], 0.006, 12))
    frame.append(tube([(-x, 0.018, h + 0.104), (x, 0.018, h + 0.104)], 0.0095, 14))
    frame += [cylinder(0.0125, 0.007, (s * x, y, z), 18) for s in (1, -1) for y in (0.018, d - 0.018) for z in (0.150, h - 0.020)]
    trays = []
    for z in (0.166, h):
        trays += [_slab(-w / 2 + 0.024, w / 2 - 0.024, 0.026, d - 0.026, z - 0.010, z, 0.004), *(_slab(-w / 2 + 0.024, w / 2 - 0.024, y, y + 0.004, z - 0.016, z + (0.0 if z == h else 0.012)) for y in (0.022, d - 0.026)), *(_slab(a, a + 0.004, 0.022, d - 0.022, z - 0.016, z + (0.0 if z == h else 0.012)) for a in (-w / 2 + 0.020, w / 2 - 0.024))]
    plate = turned([(0, 0), (0.048, 0), (0.050, 0.004), (0.082, 0.010), (0.090, 0.014), (0.0895, 0.0155), (0.080, 0.012), (0.048, 0.006), (0, 0.006)], 48)
    plates = [moved(plate, (-0.13 + 0.0015 * math.sin(4 * i), 0.215 + 0.0015 * math.cos(5 * i), 0.1665 + 0.0072 * i), i) for i in range(6)] + [moved(scaled(plate, (0.80, 0.80, 1)), (0.13, 0.22, 0.1665 + 0.0072 * i), i) for i in range(4)]
    wheels = [p for s in (1, -1) for y in (0.018, d - 0.018) for p in placed(castor(0.026, 0.068, RUBBER, ZINC, STEEL, 0.018, 0.012), (s * x, y, 0), 0.5 * s + 2 * y)]
    return [Part(join(*frame), BRASS), Part(join(*trays), real("used_lacquer", "bdb7a8", rough=0.28, coat=0.3)), Part(join(*plates), CHINA), *wheels]


BENTWOOD, CANE = real("wood_table_001", "3b2013", wide=0.6, rough=0.34, coat=0.35), real("Wicker010A", "a08458", wide=0.10, rough=0.6)


@cache
def cafe_chair() -> tuple[Part, ...]:
    """Of bent beech with a seat of cane, looking along y, with its seat at 0.47 m and its middle over the origin."""
    back = [(-0.150, -0.185, 0.0), (-0.158, -0.168, 0.26), (-0.165, -0.172, 0.46), (-0.170, -0.196, 0.66), (-0.135, -0.216, 0.82), (0.0, -0.222, 0.868), (0.135, -0.216, 0.82), (0.170, -0.196, 0.66), (0.165, -0.172, 0.46), (0.158, -0.168, 0.26), (0.150, -0.185, 0.0)]
    inner = [(-0.092, -0.158, 0.455), (-0.100, -0.176, 0.60), (-0.074, -0.198, 0.735), (0.0, -0.206, 0.775), (0.074, -0.198, 0.735), (0.100, -0.176, 0.60), (0.092, -0.158, 0.455)]
    rods = [tube(curve(back, 72), 0.0135 - 0.0025 * np.abs(np.linspace(-1, 1, 72)) ** 4, 14), tube(curve(inner, 48), 0.0095, 12)]
    rods += [tube(curve([(s * 0.128, 0.128, 0.452), (s * 0.140, 0.146, 0.25), (s * 0.158, 0.172, 0.0)], 16), np.linspace(0.0155, 0.0105, 16), 14) for s in (1, -1)]
    rods.append(moved(ring(0.158, 0.0085, (0, 0, 0.245), 56, 12)))
    a = np.arange(56) * math.tau / 56
    round_ = np.column_stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.88 * 0.186, np.sin(a) * 0.186])
    seat = loft([np.column_stack([round_ * s, np.full(56, z)]) for s, z in ((0.80, 0.440), (0.985, 0.440), (1.0, 0.446), (1.0, 0.464), (0.985, 0.470), (0.84, 0.470), (0.80, 0.450))])
    dip = [np.column_stack([round_ * s, np.full(56, 0.464 - 0.008 * (1 - (s / 0.82) ** 2))]) for s in (0.82, 0.6, 0.35, 0.12, 0.01)]
    return Part(join(*rods, seat), BENTWOOD), Part(net(np.stack(dip), around=True), CANE)


def bistro_table(h: float, r: float) -> Model:
    """A top of marble in a ring of brass, on a foot of cast iron."""
    top = turned([(0, h - 0.020), (r - 0.006, h - 0.020), (r - 0.006, h - 0.002), (r - 0.008, h), (0, h)], 72)
    band = turned([(r - 0.006, h - 0.026), (r, h - 0.026), (r, h - 0.003), (r - 0.002, h - 0.001), (r - 0.006, h - 0.0008)], 72)
    foot = spun([(0.205, 0.0), (0.208, 0.006), (0.204, 0.014), (0.180, 0.020), (0.120, 0.030), (0.070, 0.044), (0.040, 0.066), (0.030, 0.085), (0.036, 0.092), (0.036, 0.104), (0.024, 0.112), (0.021, 0.150), (0.021, 0.560), (0.030, 0.580), (0.030, 0.600), (0.022, 0.615), (0.022, 0.690), (0.060, 0.706), (0.115, 0.712), (0.115, 0.7195)], real("Metal028", "26262a", rough=0.5, metal=0.4), 56)
    heads = _screws([(0.095 * math.cos(a), 0.095 * math.sin(a), 0.7118) for a in np.arange(3) * math.tau / 3], (0, 0, -1))
    return [Part(top, real("Marble020", "b3aa9a", wide=1.0, rough=0.16, coat=0.2)), Part(band, BRASS), foot, Part(heads, STEEL)]


@cache
def _bottle(kind: str) -> tuple[Part, ...]:
    """Of glass, full, with a label and a cap, 0.24 m high. Its front looks along y."""
    line = [(0.0275, 0.0), (0.0305, 0.004), (0.0310, 0.012), (0.0310, 0.036), (0.0310, 0.110), (0.0310, 0.130), (0.0304, 0.141), (0.0288, 0.152), (0.0254, 0.166), (0.0202, 0.180), (0.0162, 0.191), (0.0140, 0.201), (0.0131, 0.213), (0.0128, 0.225), (0.0145, 0.227), (0.0145, 0.232)]
    body = wound(line, 0.232)
    crown = turned([(0, 0.226), (0.0158, 0.226), (0.0152, 0.231), (0.0135, 0.2355), (0, 0.2365)], 21)
    return Part(body, shown(f"bottle {kind}", 0.07, coat=1.0)), Part(crown, CHROME)


def fridge(w: float, d: float, h: float) -> Model:
    """For bottles, with a door of glass, a lit sheet above it, and nobody who fills it any more."""
    red, x, rng = real("PaintedMetal004", "661b17", rough=0.34, wide=1.3, coat=0.3), w / 2, np.random.default_rng(2)
    low, high, front = 0.150, h - 0.215, d - 0.045
    shell = [_slab(-x, x, 0.004, 0.024, 0.05, h), *(_slab(*sorted((s * x, s * (x - 0.030))), 0.024, front, 0.05, h - 0.022) for s in (1, -1)), _slab(-x, x, 0.024, front, h - 0.022, h), _slab(-x + 0.030, x - 0.030, 0.024, front, 0.05, low), _slab(-x + 0.030, x - 0.030, 0.024, front, high, h - 0.022)]
    crown = [_slab(-x + 0.022, x - 0.022, front, d - 0.010, high + 0.018, h - 0.002, 0.008), _slab(-x + 0.004, x - 0.004, front, d - 0.018, 0.055, low - 0.012, 0.006)]
    a, c, e, f = -x + 0.004, x - 0.004, low - 0.006, high + 0.012
    door = edging([(a, e), (c, e), (c, f), (a, f)], [(0.0, front - d + 0.006), (0.0, 0.0), (0.004, 0.004), (0.036, 0.004), (0.040, 0.0), (0.040, front - d + 0.006)], closed=True)
    door = moved(door, (0, d - 0.008, 0))
    seal = moved(edging([(a + 0.036, e + 0.036), (c - 0.036, e + 0.036), (c - 0.036, f - 0.036), (a + 0.036, f - 0.036)], [(0.0, -0.030), (0.0, -0.004), (0.010, -0.006), (0.010, -0.030)], closed=True), (0, d - 0.008, 0))
    pane = _slab(a + 0.040, c - 0.040, d - 0.028, d - 0.022, e + 0.040, f - 0.040)
    grip = [pipe([(-x + 0.026, d - 0.006, 0.78), (-x + 0.026, d + 0.020, 0.78), (-x + 0.026, d + 0.020, 1.14), (-x + 0.026, d - 0.006, 1.14)], 0.008, 0.014, 12)]
    liner = [_slab(-x + 0.032, x - 0.032, 0.026, 0.030, low, high), *(_slab(*sorted((s * (x - 0.032), s * (x - 0.036))), 0.030, front - 0.004, low, high) for s in (1, -1)), _slab(-x + 0.036, x - 0.036, 0.030, front - 0.004, high - 0.004, high), _slab(-x + 0.036, x - 0.036, 0.030, front - 0.004, low, low + 0.004)]
    shelves, rails, bottles = [], [], []
    for z in (low + 0.006, 0.500, 0.840, 1.175):
        shelves += [tube([(b, 0.034, z + 0.004), (b, front - 0.020, z + 0.004)], 0.0018, 6) for b in np.linspace(-x + 0.045, x - 0.045, 22)] + [tube([(-x + 0.040, b, z), (x - 0.040, b, z)], 0.0028, 8) for b in (0.05, 0.24, front - 0.022)]
        rails.append(_slab(-x + 0.040, x - 0.040, front - 0.018, front - 0.015, z - 0.014, z + 0.020))
        kind = ("cola", "soda", "mint", "lemon")[int(z * 3) % 4]
        for i in range(7):
            for j in range(3):
                if rng.random() < (0.80 if j else 0.62) - 0.10 * (z > 1):
                    kind = kind if rng.random() < 0.8 else ("cola", "lemon", "mint", "soda")[rng.integers(4)]
                    bottles += placed(_bottle(kind), (-0.225 + 0.075 * i + rng.uniform(-0.003, 0.003), front - 0.060 - 0.085 * j, z + 0.006), rng.normal(0, 0.3))
    tubes = [cylinder(0.007, (high - low) / 2 - 0.05, (s * (x - 0.052), front - 0.030, (low + high) / 2), 12) for s in (1, -1)]
    grille = [_slab(-x + 0.05, x - 0.05, d - 0.020, d - 0.0165, z, z + 0.005) for z in np.arange(0.066, low - 0.022, 0.011)]
    feet = [cylinder(0.018, 0.026, (s * (x - 0.05), y, 0.026), 16) for s in (1, -1) for y in (0.06, d - 0.10)]
    sheet_ = picture(shown("header", 0.55), (0, 1, 0, 1), box_of(-x + 0.040, x - 0.040, high + 0.034, h - 0.018), d - 0.0085)
    return [Part(join(*shell, *crown), red), Part(join(door, *grip), INOX), Part(join(seal, *grille, *feet), RUBBER), Part(pane, GLASS), Part(join(*liner), real("Plastic018A", "c3c6c4", rough=0.35, glow=0.10)), Part(join(*shelves), CHROME), Part(join(*rails), PAPER._replace(glow=0.03)), Part(join(*tubes), paint("e6f2ff", glow=1.8)), *bottles, sheet_]


def card_stand(h: float) -> Model:
    """A stand of wire that turns, with postcards that have faded."""
    rng = np.random.default_rng(6)
    base = [turned([(0, 0), (0.198, 0), (0.200, 0.006), (0.194, 0.016), (0.050, 0.026), (0.030, 0.040), (0, 0.040)], 48)]
    wires, model = [cylinder(0.0125, (h - 0.03) / 2, (0, 0, 0.03 + (h - 0.03) / 2 - 0.004), 18), cylinder(0.020, 0.012, (0, 0, h - 0.060), 18), cylinder(0.020, 0.012, (0, 0, 0.260), 18)], []
    for a in np.arange(4) * math.pi / 2 + 0.3:
        mine = []
        for s in (-1, 1):
            x = 0.083 * s
            mine += [tube([(x + b, 0.118, 0.280), (x + b, 0.118, 1.440)], 0.0016, 6) for b in (-0.060, 0.060)]
            for j in range(6):
                z = 0.38 + 0.19 * j
                mine.append(tube([(x - 0.074, 0.120, z + 0.030), (x - 0.074, 0.150, z - 0.052), (x + 0.074, 0.150, z - 0.052), (x + 0.074, 0.120, z + 0.030)], 0.0015, 6))
                mine.append(tube([(x - 0.074, 0.146, z - 0.030), (x + 0.074, 0.146, z - 0.030)], 0.0015, 6))
                mine += [tube([(x + b, 0.118, z - 0.056), (x + b, 0.150, z - 0.052)], 0.0015, 6) for b in (-0.05, 0.05)]
                if rng.random() < 0.88:
                    n = int(rng.integers(1, 7))
                    card = scan("postcard_set_01", (0.148, None, None), only=f"postcard_{int(rng.integers(20)) + 1:02d}", rough=0.5, metal=0.0)
                    pile, at = [Part(_slab(-0.074, 0.074, -0.0006 * n - 0.0006, -0.0005, 0.0006, 0.0925), PAPER)], (x + rng.uniform(-0.002, 0.002), 0.1335 + 0.0006 * n, z - 0.050)
                    model += placed([*placed(card, at, 0, rng.normal(0, 0.012), 0.16), *placed(pile, at, 0, 0, 0.16)], yaw=a)
        mine += [tube([(-0.150, 0.118, z), (0.150, 0.118, z)], 0.0020, 6) for z in (0.282, 1.438)] + [tube([(0, 0.0, z), (0, 0.118, z)], 0.0025, 8) for z in (0.270, 1.430)]
        wires += [moved(m, yaw=a) for m in mine]
    sign = [Part(_slab(-0.115, 0.115, 0.018, 0.022, h - 0.075, h - 0.002), art.EBONY), Part(brushed(_written("CARDS", 0.040, 0, h - 0.058), 0.0225, (-0.11, 0.11, h - 0.065, h - 0.01), 2, 0.0022), PAPER)]
    return [Part(join(*base), BLACK), Part(join(*wires), CHROME), *model, *placed(sign, yaw=0.3)]


def _mug(glaze: Paint) -> Model:
    """Thrown by hand and dipped into its glaze, all but the foot."""
    body = turned([(0, 0), (0.0315, 0), (0.0330, 0.002), (0.0335, 0.009), (0.0362, 0.015), (0.0374, 0.030), (0.0366, 0.058), (0.0370, 0.0862), (0.0358, 0.0885), (0.0342, 0.086), (0.0335, 0.016), (0, 0.011)], 36)
    foot, cup = art.halved([Part(body, glaze)], 0.0125)
    grip = tube(curve([(0.035, 0, 0.074), (0.055, 0, 0.076), (0.061, 0, 0.052), (0.053, 0, 0.026), (0.035, 0, 0.022)], 16), np.linspace(0.0054, 0.0038, 16), 10)
    return [Part(foot[0].mesh, real("Cardboard001", "8a6f56", rough=0.95, wide=0.2)), Part(join(cup[0].mesh, grip), glaze)]


def souvenirs(w: float, d: float, h: float) -> Model:
    """What is left in the shop: catalogues, mugs that nobody wanted, posters in tubes, and boxes."""
    rng, x = np.random.default_rng(15), w / 2
    wood, dark = real("oak_veneer_01", "786449", rough=0.5, wide=1.0), real("oak_veneer_01", "5f4f3a", rough=0.6, wide=1.0)
    boards = [_slab(-x + 0.025, x - 0.025, 0.012, d, z, z + 0.025) for z in (0.06, 0.42)] + [_slab(-x, x, 0, d, h - 0.025, h)]
    sides = [_slab(a - 0.0125, a + 0.0125, 0.0, d - (0.004 if a == 0 else 0), 0, h - 0.025) for a in (-x + 0.0125, 0, x - 0.0125)]
    model = [Part(join(*boards), wood), Part(join(*sides), dark), Part(_slab(-x + 0.02, x - 0.02, 0.004, 0.010, 0.06, h - 0.03), PLY[1]), Part(_slab(-x + 0.02, x - 0.02, d - 0.055, d - 0.040, 0.0, 0.060), dark)]
    model += cabinets.books(-0.60, -0.11, 0.335, 0.445, 0.33, np.random.default_rng(4))
    mugs = [_mug(real("used_lacquer", code, wide=0.4, rough=0.18, coat=0.5)) for code in ("a0967f", "2c2f34", "3d4a55")]
    for i in range(6):
        for j in range(3):
            if rng.random() < 0.72:
                model += placed(mugs[(i + j) % 3], (0.075 + 0.094 * i + rng.uniform(-0.004, 0.004), 0.292 - 0.086 * j, 0.445), rng.uniform(-0.6, 1.4))
    card, caps = real("Cardboard001", "9a7c50", rough=0.85), [real("Plastic018A", code, rough=0.45) for code in ("8b887d", "8b887d", "2b2b2c")]
    for j in range(3):
        for i in range(7 - j):
            at, long = (-0.555 + 0.0665 * i + 0.033 * (j % 2) + 0.0665 * (j // 2), 0.030 + rng.uniform(0, 0.02), 0.1175 + 0.0565 * j), 0.330
            model.append(Part(moved(turned([(0.0290, 0), (0.0320, 0), (0.0320, long), (0.0290, long)], 28), at, 0, 0, -math.pi / 2), card))
            if rng.random() < 0.75:
                model.append(Part(moved(turned([(0, long - 0.001), (0.0315, long - 0.001), (0.0325, long + 0.001), (0.0325, long + 0.004), (0.027, long + 0.004), (0.026, long - 0.004), (0, long - 0.004)], 28), at, 0, 0, -math.pi / 2), caps[(i + 2 * j) % 3]))
    model += placed(scan("cardboard_box_01", (0.245, 0.255, 0.185), turn=180), (0.205, 0.083, 0.085), 0.03)
    for i in range(18):  # bags of linen, each folded once and again
        body = rounded_block((0.112 - rng.uniform(0, 0.007), 0.122 - rng.uniform(0, 0.008), 0.0049), 0.0045, (0, 0, 0))
        model.append(Part(moved(body, (0.475 + rng.uniform(-0.004, 0.004), 0.215 + rng.uniform(-0.004, 0.004), 0.0900 + 0.0091 * i), rng.normal(0, 0.02)), real("rough_linen", ("8d8168", "8d8168", "3d4847", "8d8168", "5a3a32")[i // 3 % 5], wide=0.3, rough=0.95)))
    return model


# ---------------------------------------------------------------- neon

NEON = {  # what burns in a tube, and the coloured glass or sleeve around it
    colour: (paint(core, glow=1.25), paint(sleeve, rough=0.15, glow=1.8, clear=0.4))
    for colour, core, sleeve in (("pink", "ffb8d8", "ff2a86"), ("cyan", "c4f0ff", "1fb4f2"), ("yellow", "ffe9b0", "f59a14"), ("green", "c8ffd8", "24e06a"), ("violet", "d6c4ff", "7a3cff"), ("white", "f6f9ff", "b9ccf2"))
}
NEON_LINES = {  # how a tube is bent for each letter, one line for each piece of glass
    "C": [[(0.56, 0.76), (0.56, 1.0), (0.0, 1.0), (0.0, 0.0), (0.56, 0.0), (0.56, 0.24)]],
    "A": [[(0.0, 0.0), (0.30, 1.02), (0.60, 0.0)], [(0.15, 0.36), (0.45, 0.36)]],
    "F": [[(0.0, 0.0), (0.0, 1.0), (0.54, 1.0)], [(0.06, 0.52), (0.44, 0.52)]],
    "E": [[(0.54, 1.0), (0.0, 1.0), (0.0, 0.0), (0.54, 0.0)], [(0.06, 0.52), (0.44, 0.52)]],
}
PORCELAIN = real("used_lacquer", "c4beb0", wide=0.3, rough=0.2, coat=0.4)


def alight(colour: str, tube_of, radius: float) -> Model:
    """A tube that burns: it is pale in its middle and has its colour at its sides. `tube_of` makes it as thick as it is told."""
    return [Part(tube_of(thick), one) for thick, one in zip((0.56 * radius, radius), NEON[colour])]


def _glass_line(line, tall: float, out: float, radius: float, round_by: float) -> tuple[np.ndarray, Mesh, Mesh]:
    """A bent tube in front of a wall: the line of what burns, what is blacked out, and the caps where its two ends go into that."""
    p = np.array([(-x * tall, out, z * tall) for x, z in line])  # who looks at it has x to the left
    whole = np.vstack([p[0] + (0, 0.018 - out, 0), p, p[-1] + (0, 0.018 - out, 0)])
    q = bent(whole, [0.018, *[round_by] * (len(p) - 2), 0.018], 8)
    fine = np.concatenate([np.linspace(a, b, max(2, int(np.linalg.norm(b - a) / 0.012)), endpoint=False) for a, b in zip(q, q[1:])] + [q[-1:]])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
    dark = 0.036
    lit = (far > dark) & (far < far[-1] - dark)
    first, last = np.flatnonzero(lit)[[0, -1]]
    ends = [tube(fine[: first + 1], radius * 1.04, 14), tube(fine[last:], radius * 1.04, 14)]
    caps = [moved(cylinder(radius * 1.55, 0.012, sides=16), (at[0], 0.013, at[2]), 0, 0, math.pi / 2) for at in (whole[0], whole[-1])]
    return fine[first : last + 1], join(*ends), join(*caps)


def neon_word(word: str, tall: float, up: float, colour: str, dead: str) -> Model:
    """On a wall: glass bent into letters, on small feet, with its ends blacked out, and the cables and the box that feed it."""
    step, burning, out, black, feet = 0.86 * tall, [], [], [], []
    for i, letter in enumerate(word):
        left = (i - len(word) / 2) * step + 0.12 * tall
        for line in NEON_LINES[letter]:
            lit, dark, caps = _glass_line(line, tall, 0.048, 0.0068, 0.10 * tall if letter in "CE" and len(line) > 3 else 0.06 * tall)
            shift = (-left, 0.0, up)
            (out if letter in dead else burning).append(lit + shift)
            black += [moved(dark, shift), moved(caps, shift)]
            p = np.array([(-x * tall - left, z * tall + up) for x, z in line])
            for a, b in zip(p, p[1:]):
                for t in ((0.5,) if np.linalg.norm(b - a) < 0.3 else (0.22, 0.78)):
                    x, z = a + (b - a) * t
                    feet.append(moved(turned([(0, 0), (0.009, 0), (0.009, 0.003), (0.0032, 0.005), (0.0032, 0.036), (0.0060, 0.040), (0.0060, 0.044), (0, 0.044)], 14), (x, 0, z), 0, 0, -math.pi / 2))
    box = [_slab(-0.10, 0.10, 0.0, 0.070, up - 0.300, up - 0.200, 0.006)]
    fins = [_slab(-0.085 + 0.017 * k, -0.081 + 0.017 * k, 0.068, 0.074, up - 0.285, up - 0.215) for k in range(11)]
    wires = [tube(hanging([(a, 0.030, up - 0.204), (a, 0.012, up - 0.170), (a + 0.01, 0.007, up - 0.085)], 8), 0.0026, 8) for a in (-0.05, 0.05)] + [moved(cylinder(0.009, 0.004, sides=16), (a + 0.01, 0.004, up - 0.082), 0, 0, math.pi / 2) for a in (-0.05, 0.05)]
    wires.append(tube(hanging([(0.09, 0.02, up - 0.27), (0.125, 0.008, up - 0.30), (0.130, 0.006, up - 0.56), (0.130, 0.006, up - 0.93)], 8), 0.0040, 8))
    clips = [_slab(0.121, 0.139, 0.0, 0.0115, up - a, up - a + 0.008, 0.002) for a in (0.42, 0.62, 0.82)]
    glass = lambda lines: lambda radius: join(*(tube(p, radius, 14) for p in lines))
    return [*alight(colour, glass(burning), 0.0068), *([Part(glass(out)(0.0068), OLD_GLASS)] if out else []), Part(join(*black, *wires, *clips), RUBBER), Part(join(*feet), PORCELAIN), Part(join(*box, *fins), BLACK)]


def neon_gate(colour: str, x: float, tall: float, alive: bool) -> Model:
    """A gutter of black steel that stands over the way, with a tube of glass in it. The way goes along y."""
    gutter = [(-0.026, -0.016), (0.026, -0.016), (0.026, 0.004), (0.0235, 0.004), (0.0235, -0.0135), (-0.0235, -0.0135), (-0.0235, 0.004), (-0.026, 0.004)]  # seen along it: across the way, and inwards

    def along(path) -> Mesh:
        """The gutter, mitred in its corners: its open side looks to the middle of the way."""
        p = np.asarray(path, dtype=float)
        rings = []
        for i, at in enumerate(p):
            ways = [w / np.linalg.norm(w) for w in ((at - p[i - 1]) if i else None, (p[i + 1] - at) if i + 1 < len(p) else None) if w is not None]
            left = [np.array([-w[1], w[0]]) for w in ways]
            side = sum(left) * len(left) / max(np.linalg.norm(sum(left)) ** 2, 1e-9) if len(left) > 1 else left[0]
            rings.append([(at[0] + side[0] * inward, across, at[1] + side[1] * inward) for across, inward in gutter])
        v, n = np.asarray(rings, dtype=float), len(gutter)
        faces = [t for k in range(len(p) - 1) for j in range(n) for t in ((k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n), (k * n + j, (k + 1) * n + (j + 1) % n, (k + 1) * n + j))]
        return v.reshape(-1, 3), np.array(faces)

    frame = [along([(x, 0.012), (x, tall), (-x, tall), (-x, 0.012)])]
    line = bent([(x - 0.004, 0, 0.115), (x - 0.004, 0, tall - 0.006), (-x + 0.004, 0, tall - 0.006), (-x + 0.004, 0, 0.115)], 0.045, 10)
    glass = lambda radius: tube(line, radius, 16)
    ends = [cylinder(0.0105, 0.022, (s * (x - 0.004), 0, 0.098), 16) for s in (1, -1)]
    clips = [_slab(s * (x - 0.004) - 0.0125, s * (x - 0.004) + 0.0125, -0.0115, 0.0115, z, z + 0.010, 0.003) for s in (1, -1) for z in np.linspace(0.42, tall - 0.32, 4)] + [_slab(a, a + 0.010, -0.0115, 0.0115, tall - 0.0185, tall + 0.004, 0.003) for a in np.linspace(-x + 0.30, x - 0.31, 4)]
    feet = [_slab(s * x - 0.040, s * x + 0.040, -0.070, 0.070, 0, 0.012, 0.003) for s in (1, -1)]
    bolts = [moved(nut(0.0065, 0.005), (s * x + a, b, 0.012), a * 40) for s in (1, -1) for a in (-0.026, 0.026) for b in (-0.052, 0.052)]
    return [Part(join(*frame), real("Metal028", "18191b", rough=0.42, metal=0.4)), *(alight(colour, glass, 0.0085) if alive else [Part(glass(0.0085), OLD_GLASS)]), Part(join(*ends, *clips), RUBBER), Part(join(*feet), BLACK), Part(join(*bolts), ZINC)]


def light_tubes(rods) -> Model:
    """Long tubes in coloured sleeves, which stand in sockets on a box of steel."""
    model = [Part(_slab(-0.56, 0.60, -0.100, 0.100, 0.004, 0.058, 0.004), BLACK), Part(join(_slab(-0.565, 0.605, -0.105, 0.105, 0.0, 0.006), *(moved(screw(0.0048, 0.0018, 12), (x, y, 0.0578)) for x in np.linspace(-0.53, 0.57, 6) for y in (-0.085, 0.085))), ZINC)]
    sockets, caps, dirt = [], [], []
    for x, colour, tall in rods:
        sockets.append(moved(turned([(0, 0), (0.030, 0), (0.030, 0.006), (0.0235, 0.010), (0.0235, 0.036), (0.0185, 0.036), (0.0185, 0.020), (0, 0.020)], 28), (x, 0, 0.058)))
        glass = lambda radius: cylinder(radius, tall / 2 - 0.045, (x, 0, 0.058 + tall / 2 + 0.010), 24)
        model += alight(colour, glass, 0.0165) if colour else [Part(glass(0.0165), OLD_GLASS)]
        for z, s in ((0.058 + 0.036, 1), (0.058 + tall, -1)):
            caps.append(cylinder(0.0172, 0.016, (x, 0, z + 0.010 * s), 24))
            dirt.append(cylinder(0.0168, 0.010, (x, 0, z + 0.036 * s), 24))  # the ends of a tube go black with the years
        caps += [cylinder(0.0014, 0.006, (x + a, 0, 0.058 + tall + 0.012), 8) for a in (-0.006, 0.006)]
    lead = tube(hanging([(0.58, -0.06, 0.020), (0.66, -0.12, 0.006), (0.60, -0.26, 0.006), (0.40, -0.31, 0.006)], 8), 0.0045, 8)
    return [*model, Part(join(*sockets, lead), RUBBER), Part(join(*caps), STEEL), Part(join(*dirt), paint("3a3634", rough=0.3, coat=0.4))]


# ---------------------------------------------------------------- films and televisions


def film_screen(w: float, h: float) -> Model:
    """A cloth on a frame that is covered in black velvet, with an old film on it. Its lower edge is at z = 0."""
    x = w / 2
    n, m = 25, 15
    a, b = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m))
    grid = np.dstack([-a * x, 0.034 - 0.003 * np.exp(-((np.abs(a) - 1) / 0.05) ** 2), b * h])
    cloth = sheet(grid, np.broadcast_to((0.0, 1.0, 0.0), grid.shape), np.dstack([a / 2 + 0.5, b]), True)
    velvet = real("velour_velvet", "0d0c0e", rough=0.95)
    frame = edging([(-x, 0), (x, 0), (x, h), (-x, h)], [(-0.050, 0.0), (-0.050, 0.046), (-0.046, 0.052), (-0.006, 0.052), (0.0, 0.044), (0.001, 0.030)], closed=True)
    back = _slab(-x - 0.02, x + 0.02, 0.002, 0.024, -0.02, h + 0.02)
    return [Part(cloth, shown("eye", 0.50)), Part(frame, velvet), Part(back, MATT)]


def film_projector(h: float) -> Model:
    """For narrow film, on a stand of steel, shining along y. The lens is at (0.05, 0.16, h + 0.11)."""
    big = 1.30
    names = "filmstrip_projector_8mm", *(f"filmstrip_projector_8mm_{part}" for part in ("spool_feed", "spool_takeup", "spool_arm", "switch", "dial_speed", "dial_mode", "focus", "feed_roller", "feed_holder", "takeup_holder", "film", "01_film_side"))
    whole = [Part(scaled(p.mesh, (big, big, big)), p.colour) for p in scan("filmstrip_projector_8mm", only=names, tint="4f382e")]
    highest = max(p.mesh[0][:, 2].max() for p in whole)
    whole = [Part(p.mesh, darker(p.colour, 0.62)) if p.mesh[0][:, 2].max() == highest else p for p in whole]  # the reel above all the rest is a very bright red
    model = placed(whole, (0.05 - 0.0555 * big, 0.160 - 0.319 * big, h))
    lens = [moved(turned([(0.0115, 0), (0.0150, 0), (0.0150, 0.012), (0.0135, 0.014), (0.0115, 0.012)], 28), (0.05, 0.158, h + 0.084 * big), 0, 0, -math.pi / 2)]
    light = Part(moved(cylinder(0.0115, 0.001, sides=28), (0.05, 0.166, h + 0.084 * big), 0, 0, math.pi / 2), paint("dff0ff", glow=8.0))
    top = [_slab(-0.185, 0.185, -0.220, 0.215, h - 0.022, h, 0.010)]
    brim = [_slab(-0.150, 0.150, -0.180, 0.175, h - 0.050, h - 0.022, 0.004), _slab(-0.034, 0.034, -0.034, 0.034, h - 0.095, h - 0.050, 0.004)]
    post = [_slab(-0.020, 0.020, -0.020, 0.020, 0.52, h - 0.060, 0.003)]
    sleeve = [_slab(-0.028, 0.028, -0.028, 0.028, 0.070, 0.560, 0.004), _slab(-0.033, 0.033, -0.033, 0.033, 0.530, 0.572, 0.004)]
    knob = [moved(turned([(0, 0), (0.006, 0), (0.006, 0.016), (0.020, 0.018), (0.021, 0.030), (0, 0.032)], 8), (0.030, 0, 0.55), 0, math.pi / 2)]
    legs = [moved(_slab(0.015, 0.235, -0.016, 0.016, 0.030, 0.072, 0.004), (0, 0.02, 0), a) for a in np.radians((40, 140, 220, 320))]
    pads = [cylinder(0.018, 0.016, (0.215 * math.cos(a), 0.02 + 0.215 * math.sin(a), 0.016), 18) for a in np.radians((40, 140, 220, 320))]
    lead = tube(hanging([(-0.06, -0.19, h + 0.03), (-0.07, -0.235, h - 0.05), (-0.045, -0.12, 0.70), (-0.035, -0.045, 0.40), (-0.06, -0.12, 0.06), (-0.10, -0.23, 0.006), (0.05, -0.34, 0.006)], 9), 0.0040, 8)
    ply = real("wood_cabinet_worn_long", "3a2a1c", rough=0.6, wide=0.8)
    return [*model, light, Part(join(*lens), BAKELITE), Part(join(*top), ply), Part(join(*brim, *sleeve, *legs), real("used_metal_grey", "3c4245", rough=0.45, metal=0.2)), Part(join(*post), CHROME), Part(join(*knob, *pads, lead), RUBBER)]


SETS = {  # a scan, where its glass is (x, z), how deep in its front, and its size as wide, deep and high for a screen that was asked for
    "wide": ("Television_01", (-0.1263, 0.2571, 0.1142, 0.3720), 0.420, (1.0, 0.72, 0.80), (None, "7a5a3e", "8b8474")),
    "small": ("television_02", (-0.1583, 0.1583, 0.1402, 0.3774), 0.312, (0.93, 0.72, 0.80), (None, "a29a88", "4c4f55")),
}


@cache
def television(size: float, seed: int, on: str) -> tuple[Part, ...]:
    """An old one, looking along y, standing on z = 0 and centred on x and y. What it shows is on the glass of the scan itself."""
    name, (x0, x1, z0, z1), deep, share, tints = SETS["small" if seed % 5 in (1, 3) else "wide"]
    found = []
    raw = np.concatenate([p.mesh[0] for p in scan(name)])
    factors = np.array(share) * size / (raw.max(axis=0) - raw.min(axis=0))
    for mesh, colour in scan(name, tint=tints[seed % 3], rough=0.5):
        if isinstance(mesh, Skin) and on != "dead":
            v, f, n, m = mesh[0], mesh[1], mesh.normals, 0.004
            inside = (v[:, 0] > x0 - m) & (v[:, 0] < x1 + m) & (v[:, 2] > z0 - m) & (v[:, 2] < z1 + m) & (v[:, 1] > deep) & (n[:, 1] > 0.8)
            face = inside[f].all(axis=1)
            used, faces = np.unique(f[face], return_inverse=True)
            glass = Skin(v[used] * factors, faces.reshape(-1, 3), np.column_stack([(x1 - v[used, 0]) / (x1 - x0), (v[used, 2] - z0) / (z1 - z0)]), n[used])
            found.append(Part(glass, shown(f"tube {on}", 0.42)))
            mesh = Skin(v * factors, f[~face], mesh.uv, n)
        else:
            mesh = Skin(mesh[0] * factors, mesh[1], mesh.uv, mesh.normals) if isinstance(mesh, Skin) else scaled(mesh, factors)
        found.append(Part(mesh, colour))
    return tuple(placed(found, (0, -share[1] * size / 2, 0)))


def cords() -> Model:
    """The leads of all televisions, and what they are plugged into."""
    x, y = -0.42, 0.660
    strip = [_slab(x - 0.05, x + 0.33, y - 0.027, y + 0.027, 0.0, 0.032, 0.005)]
    holes = [moved(cylinder(0.017, 0.0006, sides=18), (x + 0.055 * k, y, 0.0322)) for k in range(6)]
    leads = [hanging([(x + 0.055 * k, y, 0.048), (x + 0.06 * k - 0.02, y + 0.06, 0.030), (x - 0.10 + 0.22 * k, y + 0.12 + 0.03 * k, 0.006), (x - 0.30 + 0.45 * k, y + 0.03, 0.006), (x - 0.13 + 0.33 * k, 0.34, 0.006)], 8) for k in range(4)]
    leads.append(hanging([(x - 0.05, y, 0.016), (x - 0.20, y + 0.05, 0.006), (x - 0.60, y + 0.02, 0.006), (x - 0.84, 0.45, 0.006), (x - 0.90, 0.08, 0.006)], 10))
    plugs = [moved(turned([(0, 0), (0.0185, 0), (0.0185, 0.012), (0.010, 0.026), (0.006, 0.030), (0, 0.030)], 16), (x + 0.055 * k, y, 0.032)) for k in range(4)]
    return [Part(join(*strip), real("Plastic018A", "a9a596", rough=0.45)), Part(join(*holes), HOLE), Part(join(*(tube(p, 0.0038, 8) for p in leads), *plugs), RUBBER)]


def cube_seat(colour: Paint, size: float, high: float) -> Model:
    """Upholstered in wool that has been sat on for years, with a seam along each edge."""
    grey = 0.40 * (colour.red + colour.green + colour.blue) / 3
    faded = dict(red=0.46 * colour.red + grey, green=0.46 * colour.green + grey, blue=0.46 * colour.blue + grey)
    a, s = np.linspace(0, math.tau, 2001), size / 2 - 0.004
    edge = np.column_stack([np.sign(way) * np.abs(way) ** 0.20 for way in (np.cos(a), np.sin(a))])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))])
    edge = np.column_stack([np.interp(np.linspace(0, far[-1], 97), far, edge[:, k]) for k in (0, 1)])
    rows = [(0.93, 0.016), (0.985, 0.019), (0.995, 0.028), (1.012, 0.12), (1.018, 0.21), (1.010, 0.30), (0.995, high - 0.028), (0.985, high - 0.019), (0.955, high - 0.013), (0.88, high - 0.008), (0.70, high - 0.010), (0.45, high - 0.016), (0.20, high - 0.020), (0.02, high - 0.021)]
    grid = np.array([np.column_stack([edge * s * k, np.full(97, z)]) for k, z in rows])
    sides, lid = grid[:8], grid[7:]
    around, over = np.dstack([np.tile(np.linspace(0, 1, 97), (8, 1)), sides[..., 2] / WOOL[1]]), lid[..., :2] / size * (0.25, 0.5) + (0.125, 0.65 / WOOL[1])
    body = [Part(sheet(some, normals_of(some, True), uv, True), shown("wool")._replace(**faded)) for some, uv in ((sides, around), (lid, over))]
    seams = [tube(np.column_stack([edge * s * 0.992, np.full(97, z)]), 0.0034, 8) for z in (0.024, high - 0.023)] + [tube([(*edge[k] * s * (wide - 0.004), z) for wide, z in rows[1:8]], 0.0026, 6) for k in (12, 36, 60, 84)]
    feet = [cylinder(0.018, 0.009, (x * (s - 0.05), y * (s - 0.05), 0.009), 14) for x in (1, -1) for y in (1, -1)]
    return [*body, Part(join(*seams), darker(real("caban", rough=0.95)._replace(**faded), 0.72)), Part(join(*feet), RUBBER)]


# ---------------------------------------------------------------- the ways out


def shutter(w: float, h: float) -> Model:
    """A gate of steel slats that hook into each other, in its rails and under its box. Something has run into it more than once."""
    x, pitch = w / 2, SLAT
    line = [(0.030, 0.000), (0.036, 0.004), (0.046, 0.022), (0.050, 0.045), (0.046, 0.068), (0.036, 0.086), (0.030, 0.090)]  # one slat, seen from its end
    count = int((h - 0.10) / pitch)
    joints = [tube([(-x + 0.012, 0.0325, 0.1092 + k * pitch), (x - 0.012, 0.0325, 0.1092 + k * pitch)], 0.0048, 8) for k in range(count + 1)]
    side = np.array([(y, 0.110 + k * pitch + up) for k in range(count + 1) for y, up in line])
    across, up = np.meshgrid(np.linspace(-x + 0.012, x - 0.012, 65), side[:, 1])
    pushed = sum(deep * np.exp(-(((across - a) / wide) ** 2) - ((up - b) / (0.55 * wide)) ** 2) for a, b, wide, deep in ((0.42, 0.52, 0.20, 0.016), (-0.70, 0.60, 0.14, 0.012), (-0.16, 0.36, 0.26, 0.010), (0.86, 1.02, 0.12, 0.009)))
    grid = np.dstack([across, side[:, :1] - pushed + 0.0012 * np.sin(5.1 * across + 2.0 * np.floor((up - 0.11) / pitch)), up])
    steel = sheet(grid, normals_of(grid), np.dstack([0.5 - across / 2.4, up / 2.2]))
    rail = [(-0.004, 0.0), (0.056, 0.0), (0.056, 0.086), (0.050, 0.090), (-0.004, 0.090), (-0.004, 0.066), (0.0015, 0.066), (0.0015, 0.0845), (0.050, 0.0845), (0.050, 0.006), (0.0015, 0.006), (0.0015, 0.020), (-0.004, 0.020)]
    rails = []
    for s in (1, -1):
        v, f = moulding([(b, a) for a, b in rail], 0.0, h + 0.04)
        v = np.column_stack([s * (x - 0.006 + v[:, 2]), v[:, 1], v[:, 0]])
        rails.append((v, f if s < 0 else f[:, ::-1]))
    bolts = [put(nut(0.0085, 0.006), (s * (x + 0.024), 0.090, z), (0, 1, 0)) for s in (1, -1) for z in np.linspace(0.12, h - 0.1, 5)]
    box = [moulding([(0.0, h - 0.040), (0.150, h - 0.040), (0.196, h + 0.010), (0.200, h + 0.022), (0.200, h + 0.186), (0.194, h + 0.198), (0.0, h + 0.198)], -x - 0.060, x + 0.060)]
    seams = [_slab(a - 0.0012, a + 0.0012, 0.1995, 0.2006, h + 0.022, h + 0.186) for a in (-0.42, 0.42)]
    heads = [put(screw(0.0055, 0.002, 12), (a, 0.200, z), (0, 1, 0)) for a in (-x - 0.03, -0.45, -0.39, 0.39, 0.45, x + 0.03) for z in (h + 0.045, h + 0.165)]
    bar_ = moulding([(0.022, 0.016), (0.066, 0.016), (0.066, 0.104), (0.058, 0.110), (0.030, 0.110), (0.022, 0.104)], -x + 0.010, x - 0.010)
    foot = moulding([(0.028, 0.0), (0.060, 0.0), (0.058, 0.018), (0.030, 0.018)], -x + 0.012, x - 0.012)
    grips = [pipe([(a - 0.055, 0.064, 0.060), (a - 0.055, 0.088, 0.060), (a + 0.055, 0.088, 0.060), (a + 0.055, 0.064, 0.060)], 0.0055, 0.012, 10) for a in (-0.55, 0.55)]

    def slanted(p) -> np.ndarray:  # stripes
        phase = np.abs(((p[:, 0] + p[:, 1]) / 0.18) % 1 - 0.5)
        return np.minimum((0.25 - phase) * 0.18, np.minimum(p[:, 1] - 0.022, 0.100 - p[:, 1]))

    stripes = brushed(slanted, 0.0667, (-x + 0.012, x - 0.012, 0.018, 0.104), 3, 0.006)
    return [Part(steel, shown("gate")), Part(join(*joints), real("CorrugatedSteel005", "474645", rough=0.6, metal=0.3)), Part(join(*rails), real("worn_metal_black", "2c2b2a", rough=0.5, metal=0.2)), Part(join(*box), real("used_metal_grey", "4c4e4f", rough=0.5, metal=0.2)), Part(join(*seams, foot), RUBBER), Part(join(*heads, *bolts), ZINC), Part(bar_, real("worn_metal_black", "302e2c", rough=0.5)), Part(join(*grips), STEEL), Part(stripes, real("worn_metal_yellow", "a37a26", rough=0.55))]


CARPETS = {"red": (real("Carpet001", "6b1f1c", rough=0.95), real("hessian_230", "85735a", rough=0.95)), "violet": (real("Carpet001", "43365e", rough=0.95), real("hessian_230", "7a6c58", rough=0.95))}


def rolled_carpet(radius: float, long: float, colour: str, seed: int) -> Model:
    """A runner, rolled up with its pile inside, along x and with its middle at the origin. Its loose end lies on top of it."""
    rng, pile_, back = np.random.default_rng([seed, 3]), *CARPETS[colour]
    thick, inner = 0.0105, 0.028
    turns = (radius - inner) / thick
    a = np.linspace(0, turns * math.tau, int(turns * 40))
    r = inner + thick * a / math.tau
    r = r * (1 + 0.012 * np.sin(2 * a + 1) + 0.008 * np.sin(3.3 * a))
    ends = 0.006 * np.sin(1.7 * a) + 0.004 * rng.normal(size=len(a)).cumsum() / 12
    away = 0.9 - a[-1]
    y, z = r * np.cos(a + away), r * np.sin(a + away)
    y1, z1 = (r - 0.25 * thick) * np.cos(a + away), (r - 0.25 * thick) * np.sin(a + away)
    y2, z2 = (r - thick * 0.96) * np.cos(a + away), (r - thick * 0.96) * np.sin(a + away)

    def strip(first, second, x0, x1, flip) -> Mesh:
        v = np.stack([np.column_stack([x0, *first]), np.column_stack([x1, *second])])
        m = net(v)
        return (m[0], m[1][:, ::-1]) if flip else m

    left, right = -long / 2 + ends, long / 2 + ends[::-1]
    whole = slice(-84, None)  # only the last two turns are seen from outside
    outer = strip((y[whole], z[whole]), (y[whole], z[whole]), left[whole], right[whole], False)
    wool = strip((y2[whole], z2[whole]), (y2[whole], z2[whole]), left[whole], right[whole], True)
    rims_back = [strip((y1, z1), (y, z), s, s, f) for s, f in ((left, False), (right, True))]
    rims_wool = [strip((y2, z2), (y1, z1), s, s, f) for s, f in ((left, False), (right, True))]
    ties = []
    for x in (-0.30 * long, 0.27 * long):
        b = np.linspace(0, math.tau, 49)
        ties.append(tube(np.column_stack([x + 0.004 * np.sin(3 * b), 1.022 * radius * np.cos(b), 1.022 * radius * np.sin(b)]), 0.0028, 7))
    return [Part(join(outer, *rims_back), back), Part(join(wool, *rims_wool), pile_), Part(join(*ties), TWINE)]


def pallets() -> Model:
    """Three of them, of boards that were nailed together in a hurry, and two carpets on top."""
    woods = [real("weathered_brown_planks", code, wide=1.5, rough=0.88) for code in ("7d6a50", "6d5a43", "8a7759")]
    rng, parts, blocks_, nails = np.random.default_rng(9), {}, [], []
    for k, z0 in enumerate((0.0, 0.144, 0.288)):
        turn, shift = rng.normal(0, 0.006), (0.02 * k, rng.uniform(-0.004, 0.004) if k else 0.0, z0)
        for level, ys in ((0.0, (0.0, 0.350, 0.700)), (0.122, (0.0, 0.168, 0.3275, 0.487, 0.655))):
            for y in ys:
                wide = 0.145 if level and y in (0.0, 0.3275, 0.655) else 0.100
                board = moved(block((0.60, wide / 2, 0.0108)), (rng.uniform(-0.003, 0.003), y + wide / 2, level + 0.0108), *rng.normal(0, 0.0016, 3) * (1, 0.4, 0.6))
                parts.setdefault(woods[rng.integers(3)], []).append(moved(board, shift, turn))
                if level:
                    nails.append(moved(many(cylinder(0.0040, 0.0007, sides=7), [(x + rng.uniform(-0.03, 0.03), y + wide * share, 0.1441) for x in (-0.54, 0, 0.54) for share in (0.25, 0.75)]), shift, turn))
        for x in (-0.55, 0.0, 0.55):
            parts.setdefault(woods[1], []).append(moved(_slab(x - 0.050, x + 0.050, 0.0, 0.80, 0.1000, 0.1215), shift, turn))
            blocks_ += [moved(_slab(x - 0.050, x + 0.050, y, y + 0.100, 0.0218, 0.1000), shift, turn) for y in (0.0, 0.350, 0.700)]
    model = [*(Part(join(*some), wood) for wood, some in parts.items()), Part(join(*blocks_), real("oriented_strand_board", "8d7350", wide=0.9, rough=0.85)), Part(join(*nails), real("Rust004", "3a2a20", rough=0.8))]
    model += placed(rolled_carpet(0.122, 1.42, "red", 1), (0.02, 0.26, 0.432 + 0.124), 0.05)
    model += placed(rolled_carpet(0.092, 1.18, "violet", 2), (-0.05, 0.54, 0.432 + 0.094), -0.08)
    return model


def beacon(h: float) -> Model:
    """An amber lamp that says where the platform is, on a post with a heavy foot."""
    a = np.arange(48) * math.tau / 48
    ribs = [(0.0440 if k % 2 else 0.0414, h + 0.052 + 0.0052 * k) for k in range(14)]
    cap = wound([(0.0400, h + 0.046), *ribs, (0.0408, h + 0.125), (0.0370, h + 0.133), (0.0290, h + 0.139), (0.0160, h + 0.1430), (0.0001, h + 0.144)], 0.098, 48)
    post = [tube([(0, 0, 0.03), (0, 0, h - 0.004)], 0.0165, 20)]
    foot = [turned([(0, 0), (0.127, 0), (0.130, 0.005), (0.128, 0.016), (0.110, 0.024), (0.030, 0.030), (0.026, 0.060), (0.017, 0.062), (0, 0.062)], 48)]
    base = [turned([(0, -0.004), (0.050, -0.004), (0.052, 0.0), (0.052, 0.030), (0.048, 0.040), (0.046, 0.047), (0, 0.047)], 40)]
    bolts = [put(screw(0.0045, 0.002, 12), (0.052 * math.cos(b), 0.052 * math.sin(b), h + 0.015), (math.cos(b), math.sin(b), 0)) for b in a[::12] + 0.4]
    bands = [turned([(0.0168, z), (0.0174, z), (0.0174, z + 0.10), (0.0168, z + 0.10)], 24) for z in (0.30, 0.50, 0.70)]
    lead = tube(hanging([(0.0, -0.050, h + 0.010), (0.0, -0.062, h - 0.03), (0.0, -0.026, h - 0.12), (0.0, -0.022, 0.50), (0.0, -0.024, 0.10), (0.02, -0.12, 0.030), (0.06, -0.20, 0.006)], 8), 0.0034, 8)
    return [Part(join(*foot, *(moved(m, (0, 0, h)) for m in base), lead), RUBBER), Part(join(*post), real("worn_metal_black", "2a2928", rough=0.5)), Part(join(*bands), real("worn_metal_yellow", "a37a26", rough=0.5)), Part(join(*bolts), ZINC), Part(moved(cap, yaw=math.pi), shown("amber", 1.3, coat=0.8))]


def drums() -> Model:
    """Of oil, and nobody knows what is in them now."""
    size = (0.555, 0.555, 0.858)
    return [*placed(scan("Barrel_02", (0.52, 0.52, 0.858), turn=40, back=False, tint="2b4866"), (-0.30, 0.31, 0)), *placed(scan("Barrel_01", size, turn=200, back=False, tint="65322a"), (0.31, 0.33, 0)), *placed(scan("Barrel_01", size, turn=95, back=False, tint="8f6c22"), (0.0, 0.86, 0))]


def hanging_shapes(rows: Sequence[tuple]) -> Model:
    """Balls of polished steel, cones and hoops of painted sheet, each on a wire with a small sleeve. A row is a place, a radius, a kind and a colour."""
    model, wires = [], []
    for (x, y, z), r, kind, colour, turn in rows:
        if kind == 0:
            shape = turned([(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(0, math.pi, 25)], 48)
            shape = join(shape, turned([(r * 0.999, -0.0008), (r * 1.004, -0.0008), (r * 1.004, 0.0008), (r * 0.999, 0.0008)], 48))
            high = r
        elif kind == 1:
            shape = turned([(0, -r * 1.10), (r - 0.002, -r * 1.10), (r, -r * 1.10 + 0.002), (r * 0.985, -r * 1.06), (0.004, r * 1.10), (0, r * 1.10)], 48)
            high = r * 1.10
        else:
            hoop, bolts = turned([(r - 0.0015, -0.018), (r + 0.0015, -0.018), (r + 0.0015, 0.018), (r - 0.0015, 0.018)], 72), [put(screw(0.0035, 0.0018, 10), (0.0, r + 0.0015, b), (0, 1, 0)) for b in (-0.010, 0.010)]
            weld = tube([(-0.018, r + 0.0010, -0.018), (-0.018, r + 0.0010, 0.018)], 0.0016, 6)
            shape = moved(join(hoop, *bolts, weld), roll=math.pi / 2, yaw=turn)
            high = r + 0.0015
        model.append(Part(moved(shape, (x, y, z)), colour))
        wires += [tube([(x, y, z + high - 0.002), (x, y, 2.60)], 0.0008, 5), cylinder(0.0028, 0.006, (x, y, z + high + 0.012), 10), moved(ring(0.005, 0.0011, sides=14, around=6), (x, y, z + high + 0.003), turn, 0, math.pi / 2)]
    return [*model, Part(join(*wires), STEEL)]
