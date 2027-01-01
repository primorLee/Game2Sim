"""The dust sheets of the old manor, and other cloth that has fallen over something and has come to rest there. All of it is only
seen: what is solid below it is in haul.places.manor_rooms.

How a cloth lies takes some seconds to work out, so it is kept among the photographs, if there is a place for them.
"""

from __future__ import annotations

import hashlib
import inspect
import os
from functools import cache
from typing import NamedTuple

import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter, zoom

from haul.fine import humps
from haul.forms import normals_of, sheet
from haul.paint import Paint
from haul.shapes import Model, Part, Skin
from haul.stuff import ROOT, wide_of

THICK = 0.006  # how far the threads stay away from what is below them
SHADES = 18  # of dirt, so many that no line is seen between them


class Under(NamedTuple):
    """What stands below a cloth, and how that is put over it."""

    blocks: tuple  # with round edges: where they begin and end along x, y and z, and how round they are
    bars: tuple  # round ones: two ends, and the radius at each of them
    wide: float  # the cloth, to both sides
    back: float  # and from the line on which it is laid down first
    front: float
    line: tuple[float, float]  # where that line lies: y and z
    held: tuple[float, float]  # how far from the middle of that line it does not slip
    limits: tuple[float, float, float, float]  # it stays within these: x0, x1, y0, y1
    wall: bool = False  # it stands with its back to one
    corners: float = 0.13  # how much of the corners is missing
    cell: float = 0.045
    floor: float = 0.0
    grain: float = 0.0175
    tuck: float = 1.0  # how firmly it was pushed into its corners


BODIES = {
    "sofa": Under(
        ((-0.835, 0.835, 0.020, 0.780, 0.05, 0.420, 0.05), (-0.855, 0.855, 0.022, 0.262, 0.20, 0.900, 0.075), (0.672, 0.898, 0.065, 0.838, 0.20, 0.622, 0.075), (-0.898, -0.672, 0.065, 0.838, 0.20, 0.622, 0.075), (-0.665, -0.004, 0.25, 0.852, 0.24, 0.452, 0.045), (0.004, 0.665, 0.25, 0.852, 0.24, 0.452, 0.045)),
        (), 1.830, 0.02, 1.760, (0.035, 0.905), (0.80, 0.03), (-0.950, 0.950, 0.004, 0.905), True, tuck=3.0),
    "chair": Under(
        ((-0.340, 0.340, 0.060, 0.730, 0.05, 0.440, 0.05), (-0.315, 0.315, 0.022, 0.245, 0.20, 1.018, 0.080), (0.215, 0.392, 0.070, 0.772, 0.22, 0.660, 0.070), (-0.392, -0.215, 0.070, 0.772, 0.22, 0.660, 0.070), (-0.212, 0.212, 0.23, 0.800, 0.26, 0.486, 0.045)),
        (), 1.330, 1.150, 1.680, (0.110, 1.024), (0.20, 0.05), (-0.445, 0.445, -0.025, 0.855), tuck=4.0),
    "figure": Under(
        ((-0.180, 0.180, 0.140, 0.500, 0.0, 0.57, 0.02),),
        (((0, 0.318, 1.662), (0, 0.336, 1.744), 0.084, 0.072), ((0, 0.32, 1.47), (0, 0.322, 1.64), 0.056, 0.052), ((-0.128, 0.32, 1.452), (0.132, 0.32, 1.470), 0.058, 0.062), ((0, 0.326, 1.36), (0, 0.32, 1.02), 0.128, 0.115),
         ((0.178, 0.330, 1.42), (0.196, 0.352, 1.13), 0.044, 0.040), ((0.196, 0.352, 1.13), (0.045, 0.462, 1.245), 0.040, 0.038), ((-0.172, 0.325, 1.41), (-0.196, 0.335, 0.96), 0.044, 0.040), ((0, 0.32, 1.02), (0, 0.32, 0.60), 0.135, 0.155)),
        1.72, 1.70, 1.74, (0.330, 1.822), (0.05, 0.05), (-0.280, 0.280, 0.040, 0.600), corners=0.20, grain=0.022),
    "table": Under(
        ((-0.388, 0.388, 0.012, 0.448, 0.69, 0.734, 0.012), (-0.345, 0.345, 0.012, 0.405, 0.0, 0.70, 0.01)),
        (), 1.180, 0.015, 1.225, (0.022, 0.740), (0.36, 0.03), (-0.430, 0.430, 0.004, 0.490), True),
}


def _fallen(what: str, fine: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """A cloth after it has come to rest, as rows of points, and where these are when it lies flat. Threads can hardly be stretched, but
    give way when they are pushed. First it is laid into all the corners of what is below it, and then its sides fall."""
    u = BODIES[what]
    (y0, top), (x_held, y_held) = u.line, u.held
    low, high = np.min([b[::2][:3] for b in u.blocks], axis=0), np.max([b[1::2][:3] for b in u.blocks], axis=0)

    def flat(n: int, m: int) -> np.ndarray:
        a, b = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m))
        v = -u.back + b * (u.back + u.front)
        return np.dstack([a * u.wide, v]) * (1 - u.corners * (a * np.where(v < 0, v / u.back, v / u.front)) ** 2)[..., None]

    def settle(p: np.ndarray, steps: int, turns: int, calm: float, grip: float, laid: bool) -> np.ndarray:
        p = np.ascontiguousarray(p)
        at, views = flat(p.shape[1], p.shape[0]), []
        one, two, all_ = (lambda f: (slice(f, -1, 2), slice(f + 1, None, 2))), (lambda f: (slice(f, -2, 4), slice(f + 2, None, 4))), (slice(None), slice(None))
        first, last = slice(None, -1), slice(1, None)
        pairs = [(all_, one(f), 0.5, 0.30) for f in (0, 1)] + [(one(f), all_, 0.5, 0.30) for f in (0, 1)]
        pairs += [(one(f), side, 0.20, 0.10) for f in (0, 1) for side in ((first, last), (last, first))]
        pairs += [(all_, two(f), 0.12, 0.12) for f in range(4)] + [(two(f), all_, 0.12, 0.12) for f in range(4)]
        for (i, k), (j, m), pull, push in pairs:
            views.append((p[i, j], p[k, m], np.linalg.norm(at[i, j] - at[k, m], axis=2), pull, push))
        q, where = p.reshape(-1, 3), at.reshape(-1, 2)
        pinned = np.flatnonzero((np.abs(where[:, 0]) < x_held) & (np.abs(where[:, 1]) < y_held))
        pins, old = q[pinned].copy(), q.copy()
        for _ in range(steps):
            move = np.clip((q - old) * calm, -0.02, 0.02)
            old[:] = q
            q += move
            q[:, 2] -= 0.0011 if not laid else np.where((q[:, 0] > low[0]) & (q[:, 0] < high[0]) & (q[:, 1] > low[1]) & (q[:, 1] < high[1]), 0.0032 * u.tuck, 0.0002)
            touched = np.zeros(len(q), dtype=bool)
            for _ in range(turns):
                for a, b, long, pull, push in views:
                    way = b - a
                    share = 1 - long / np.maximum(np.sqrt((way * way).sum(axis=-1)), 1e-9)
                    way *= (np.where(share > 0, pull, push) * share)[..., None]
                    a += way
                    b -= way
                for a, b, r, s in u.bars:
                    a, b = np.array(a), np.array(b)
                    t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
                    out = q - a - t[:, None] * (b - a)
                    far, wide = np.sqrt((out * out).sum(axis=1)), r + (s - r) * t + THICK
                    near = far < wide
                    q[near] += out[near] * ((wide - far) / np.maximum(far, 1e-6))[near, None]
                    touched |= near
                for block in u.blocks:
                    middle, half, r = np.add(block[:6:2], block[1:6:2]) / 2, np.subtract(block[1:6:2], block[:6:2]) / 2, block[6]
                    off = q - middle
                    beyond = np.abs(off) - half + r
                    near = np.flatnonzero((beyond < r + THICK).all(axis=1))
                    off, beyond = off[near], beyond[near]
                    out = np.maximum(beyond, 0)
                    far = np.sqrt((out * out).sum(axis=1))
                    hit = (far > 1e-6) & (far < r + THICK)
                    q[near[hit]] += np.sign(off[hit]) * out[hit] * ((r + THICK) / far[hit] - 1)[:, None]
                    deep = np.flatnonzero(far <= 1e-6)
                    axis = beyond[deep].argmax(axis=1)
                    q[near[deep], axis] = middle[axis] + np.sign(off[deep, axis]) * (half[axis] + THICK)
                    touched[near[hit]] = touched[near[deep]] = True
                if u.wall:
                    q[:, 1] = np.maximum(q[:, 1], 0.005)
                if not laid:
                    x, y = q[:, 0], q[:, 1]
                    under, more = q[:, 2] < top - 0.05, 0.06 * np.clip(1 - (q[:, 2] - u.floor) / 0.07, 0, 1)
                    q[under, 0], q[under, 1] = (np.clip(a, near - more, far + more)[under] for a, near, far in ((x, *u.limits[:2]), (y, *u.limits[2:])))
                ground = q[:, 2] < u.floor + THICK
                q[ground, 2] = u.floor + THICK
                touched |= ground
                q[pinned] = pins
            slip = q - old
            stuck = np.where((slip * slip).sum(axis=1) < (0.0006 * (grip > 0)) ** 2, 1.0, np.where(q[:, 2] > u.floor + 0.02, 1.0, 0.6) * grip)
            q[touched] -= stuck[touched, None] * slip[touched]
            old[touched] += 0.6 * (q - old)[touched]
        return p

    n, m = round(2 * u.wide / u.cell) + 1, round((u.back + u.front) / u.cell) + 1
    at = flat(n, m)
    x, y = at[..., 0], y0 + at[..., 1]
    if u.bars:
        over = np.full(x.shape, top)
    else:  # its sides begin as high as the edge over which they will hang
        a, b, highest = np.clip(x, low[0] + 0.01, high[0] - 0.01), np.clip(y, low[1] + 0.01, high[1] - 0.01), np.zeros(x.shape)
        for block in u.blocks:
            highest = np.maximum(highest, np.where((a > block[0]) & (a < block[1]) & (b > block[2]) & (b < block[3]), block[5], 0))
        over = np.maximum(gaussian_filter(maximum_filter(highest, 3), 1.6), highest) + 0.012
    p = np.dstack([x, y, over + 0.004 * humps(np.dstack([at, 0 * at[..., :1]]).reshape(-1, 3), 0.5, len(what)).reshape(x.shape)])
    if u.wall:
        behind = np.maximum(0.008 - p[..., 1], 0)
        p[..., 1], p[..., 2] = np.maximum(p[..., 1], 0.008), p[..., 2] - behind
    p = settle(p, 160, 9, 0.75, 0.0, True)
    p = settle(p, 280, 9, 0.985, 0.97, False)
    if fine:
        p = settle(zoom(p, ((2 * m - 1) / m, (2 * n - 1) / n, 1), order=3), 90, 12, 0.93, 0.92, False)
        for _ in range(2):
            p[1:-1, 1:-1] += 0.30 * ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4 - p[1:-1, 1:-1])
    size = [round(long / u.grain) + 1 for long in (u.back + u.front, 2 * u.wide)]
    p = zoom(p, (size[0] / p.shape[0], size[1] / p.shape[1], 1), order=3)
    p[..., 2] = np.maximum(p[..., 2], u.floor + 0.002)
    return p, flat(size[1], size[0])


@cache
def lying(what: str) -> tuple[np.ndarray, np.ndarray]:
    edition = hashlib.sha1((inspect.getsource(_fallen) + repr(BODIES[what])).encode()).hexdigest()[:8]
    file = ROOT / "made" / f"cloth_{what}_{edition}.npy"
    try:
        p, at = np.split(np.load(file).astype(float), [3], axis=2)
    except OSError:
        p, at = _fallen(what, file.parent.exists())
        try:
            draft = file.with_suffix(f".{os.getpid()}")
            with draft.open("wb") as f:
                np.save(f, np.dstack([p, at]).astype(np.float32))
            draft.rename(file)
        except OSError:
            pass
    return p, at


def fallen(what: str, colour: Paint, dirty: Paint, seed: int = 0, flip: bool = False, level: float | None = None, creases: float = 0.30) -> Model:
    """The cloth over one of these things, or its mirror image. Its hem is dirty, dust has made it darker where it lies flat, and one still
    sees how it was folded in the cupboard. With `level` its upper side is quite even there, for what is put down on it."""
    p, at = lying(what)
    if level is not None:
        p = np.dstack([p[..., :2], np.where(p[..., 2] > level - 0.012, level - 0.0004 * np.clip((level - p[..., 2]) / 0.004 - 0.5, 0, 3), p[..., 2])])
    n = normals_of(p, True)
    for k, (step, start) in enumerate(((0.46, 0.11), (0.39, 0.05))):
        way = np.gradient(p, axis=1 - k)
        way /= np.maximum(np.linalg.norm(way, axis=2, keepdims=True), 1e-9)
        far = (at[..., k] - start) / step
        number = np.round(far)
        off = (far - number) * step / 0.017
        n = n + creases * ((-1) ** number * off * np.exp(-(off**2)))[..., None] * way
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    uv = at / wide_of(colour)
    if flip:
        p, n, uv = p[:, ::-1] * (-1, 1, 1), n[:, ::-1] * (-1, 1, 1), uv[:, ::-1]
        at = at[:, ::-1]
    cloth = sheet(p, n, uv, True)
    up, z, even = n[..., 2].ravel(), p[..., 2].ravel(), np.column_stack([at.reshape(-1, 2), np.zeros(p[..., 0].size)])
    edge = np.minimum(np.abs(at[..., 0]).max() - np.abs(at[..., 0]), np.minimum(at[..., 1] - at[..., 1].min(), at[..., 1].max() - at[..., 1])).ravel()
    dirt = np.maximum(0.9 * np.exp(-(z - BODIES[what].floor) / 0.05), 0.40 * np.clip(up - 0.55, 0, 1) / 0.45 + 0.05) + 0.24 * humps(even, 0.30, 7 + seed) + 0.16 * humps(even, 0.05, 9 + seed) + 0.22 * (edge < 0.022)
    f = np.asarray(cloth[1])
    number, model = np.clip(np.round(SHADES * dirt[f].mean(axis=1)), 0, SHADES).astype(int), []
    for k in range(SHADES + 1):
        used, some = np.unique(f[number == k], return_inverse=True)
        if len(used):
            mixed = {c: (1 - k / SHADES) * getattr(colour, c) + k / SHADES * getattr(dirty, c) for c in ("red", "green", "blue")}
            model.append(Part(Skin(cloth[0][used], some.reshape(-1, 3), cloth.uv[used], cloth.normals[used]), colour._replace(lay="own", **mixed)))
    return model
