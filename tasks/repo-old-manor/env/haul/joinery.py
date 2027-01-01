"""What joiners, plasterers and upholsterers make: panels, mouldings, carvings, cushions, curtains and covers.
All of it is only seen, never felt.

If nothing else is said, a shape is something on a wall: x goes along the wall, z up, and it looks along y.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np

from haul.paint import Paint
from haul.shapes import Mesh, Part, Skin, _skin, ellipsoid, join, moved, prism, tube

# How far in from its edge, and how far out, each step of a panel is: a moulding, a groove, a slope and the field.
RAISED = [(0.0, 0.0), (0.0, 0.006), (0.004, 0.010), (0.010, 0.010), (0.015, 0.005), (0.018, 0.002), (0.024, 0.002), (0.056, 0.008), (0.060, 0.012)]
FIELDED = [(0.0, 0.012), (0.002, 0.017), (0.009, 0.019), (0.015, 0.013), (0.019, 0.004), (0.022, 0.001), (0.028, 0.001), (0.032, 0.004), (0.070, 0.010), (0.074, 0.014)]
LEAFY = [(-1.0, 0.0), (-0.7, 0.75), (-0.3, 1.0), (0.0, 0.68), (0.3, 1.0), (0.7, 0.75), (1.0, 0.0)]  # across a carved leaf

# Cross sections of mouldings: how far out they reach, and at what height.
BASE = [(-0.003, 0.0), (0.016, 0.0), (0.016, 0.114), (0.013, 0.124), (0.008, 0.130), (0.007, 0.142), (0.004, 0.148), (-0.003, 0.150)]
RAIL = [(-0.003, 0.945), (0.005, 0.949), (0.007, 0.962), (0.013, 0.970), (0.014, 0.984), (0.020, 0.990), (0.022, 0.998), (0.020, 1.006), (0.014, 1.012), (-0.003, 1.012)]
CORNICE = [(0.0, 2.400), (0.009, 2.401), (0.013, 2.408), (0.009, 2.416), (0.016, 2.421), (0.016, 2.446), (0.024, 2.449), (0.033, 2.462), (0.047, 2.473), (0.068, 2.481), (0.068, 2.489), (0.098, 2.492), (0.104, 2.510), (0.118, 2.532), (0.140, 2.550), (0.140, 2.560), (0.152, 2.566), (0.156, 2.580), (0.156, 2.602), (0.0, 2.602)]
FILLET = [(-0.007, 0.0), (-0.005, 0.005), (0.0, 0.0075), (0.005, 0.005), (0.007, 0.0)]


def framed(line, x0, x1, z0, z1, y=0.0) -> Mesh:
    """A field with a moulded edge on something that looks along y."""
    line = np.asarray(line, dtype=float)
    line = line * (min(1.0, 0.42 * min(x1 - x0, z1 - z0) / line[:, 0].max()), 1.0)
    v = np.array([p for u, out in line for p in ((x0 + u, y + out, z0 + u), (x0 + u, y + out, z1 - u), (x1 - u, y + out, z1 - u), (x1 - u, y + out, z0 + u))])
    i, j = (k.ravel() for k in np.meshgrid(np.arange(len(line) - 1), np.arange(4), indexing="ij"))
    a, b, last = 4 * i + j, 4 * i + (j + 1) % 4, len(v) - 4
    return v, np.vstack([np.column_stack([a, b, b + 4]), np.column_stack([a, b + 4, a + 4]), [(last, last + 1, last + 2), (last, last + 2, last + 3)]])


def edging(path, line, wide=1.0, high=1.0, closed=False) -> Mesh:
    """A moulding along points (x, z) on something that looks along y. `line` is its cross section: how far to the
    left of a path along x, and how far out. `wide` and `high` make it bigger or smaller on its way."""
    p, line = np.asarray(path, dtype=float), np.asarray(line, dtype=float)
    n, k = len(p), len(line)
    steps = np.roll(p, -1, axis=0) - p
    if not closed:
        steps[-1] = steps[-2]
    steps /= np.maximum(np.linalg.norm(steps, axis=1, keepdims=True), 1e-9)
    left = np.column_stack([-steps[:, 1], steps[:, 0]])
    side = left + np.roll(left, 1, axis=0) if closed else left + np.vstack([left[:1], left[:-1]])
    side *= 2 / np.maximum((side**2).sum(axis=1, keepdims=True), 0.8)  # corners are mitred
    wide, high = (np.broadcast_to(np.asarray(size, dtype=float), n)[:, None] for size in (wide, high))
    v = np.stack([p[:, :1] + side[:, :1] * line[:, 0] * wide, line[:, 1] * high, p[:, 1:] + side[:, 1:] * line[:, 0] * wide], axis=2)
    return woven(v.reshape(-1, 3), n, k, closed)


def woven(v, n: int, k: int, closed=False) -> Mesh:
    """Faces between n lines of k points each. They look along y if the lines follow each other along x and their points go up."""
    i, j = (each.ravel() for each in np.meshgrid(np.arange(n if closed else n - 1), np.arange(k - 1), indexing="ij"))
    a, b = i * k + j, (i + 1) % n * k + j
    return v, np.vstack([np.column_stack([a, a + 1, b + 1]), np.column_stack([a, b + 1, b])])


def even(line, step: float, closed=False) -> np.ndarray:
    """Points along a line, about that far from each other."""
    line = np.asarray(line, dtype=float)
    line = np.vstack([line, line[:1]]) if closed else line
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    t = np.linspace(0, far[-1], max(2, round(far[-1] / step)) + (not closed), endpoint=not closed)
    return np.column_stack([np.interp(t, far, line[:, k]) for k in range(line.shape[1])])


def moulding(line, x0, x1, corners=(0, 0)) -> Mesh:
    """A strip along x. `line` goes all around its cross section, as places (y, z). With `corners` its ends are cut
    askew, to go on around a corner that sticks out."""
    p = np.asarray(line, dtype=float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0:
        p = p[::-1]
    v, f = prism(p, x0, x1)
    way = np.roll(p, -1, axis=0) - p
    out = np.column_stack([way[:, 1], -way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True)
    spots = p.min(axis=0) + np.ptp(p, axis=0) * (np.stack(np.mgrid[:24, :24], axis=2).reshape(-1, 1, 2) + 0.5) / 24
    v[2 * len(p) :, :2] = spots[((spots - p) * out).sum(axis=2).max(axis=1).argmin(), 0]  # the whole outline can be seen from there
    v = v[:, [2, 0, 1]]
    v[:, 0] += np.where(v[:, 0] < (x0 + x1) / 2, -corners[0], corners[1]) * v[:, 1]
    return v, f


def cased(x0, x1, y0, y1, line, around=False) -> Mesh:
    """A block with a moulding along its front and its sides, or all around: `line` says how far out it reaches at each height."""
    return loft([[(x0 - out, y0 - out * around, z), (x1 + out, y0 - out * around, z), (x1 + out, y1 + out, z), (x0 - out, y1 + out, z)] for out, z in line])


def cornice(low, high, out) -> list[tuple[float, float]]:
    """How far out a cornice reaches at each height."""
    return [(out * a, low + (high - low) * b) for a, b in ((0.0, 0.0), (0.12, 0.0), (0.16, 0.08), (0.12, 0.16), (0.20, 0.22), (0.42, 0.34), (0.52, 0.48), (0.52, 0.56), (0.72, 0.58), (0.72, 0.72), (0.78, 0.74), (0.90, 0.82), (1.0, 0.94), (1.0, 1.0))]


@cache
def foliage(wide, high, deep=0.009) -> Mesh:
    """A carved frieze: leaves grow from its middle to both sides and curl in, again and again. It is centred on
    x, stands on z = 0 and looks along y."""
    t = np.linspace(0, 1, 7)
    swell = np.sin(math.pi * (0.08 + 0.92 * t)) ** 0.7
    strokes = []

    def leaf(x, z, way, bend, long, broad):
        a = way + bend * t
        path = np.array([x, z]) + np.column_stack([np.cumsum(np.cos(a)), np.cumsum(np.sin(a))]) * long / 7
        strokes.append(edging(path, LEAFY, broad * swell, deep * (1.15 - 0.6 * t)))

    count = max(1, round(wide / 2 / high))
    step = wide / 2 / count
    s = np.linspace(0, 1, 20)
    for side in (1, -1):
        for i in range(count):
            up, middle = (-1) ** i, np.array([step * (i + 0.52), 0.5 * high])
            a, far = math.pi * (1 - 2.75 * s), 1 - 0.84 * s**0.8
            curl = middle + np.column_stack([0.47 * step * far * np.cos(a), up * 0.43 * high * far * np.sin(a)])
            strokes.append(edging(curl * (side, 1), LEAFY, 0.052 * high * (1.15 - 0.6 * s), deep))
            strokes.append(moved(ellipsoid((0.085 * high, deep, 0.085 * high), rings=6, sides=10), (side * middle[0], 0.4 * deep, middle[1])))
            for at, long, bend in ((3, 0.50, 0.9), (6, 0.46, 1.1), (9, 0.40, 1.2), (12, 0.30, 1.0)):
                along = curl[at + 1] - curl[at - 1]
                way = math.atan2(along[1], along[0] * side) + up * side * 0.65
                leaf(side * curl[at][0], curl[at][1], way, -up * side * bend, long * high, 0.095 * high)
    for a in np.radians((24, 48, 70, 90, 110, 132, 156)):
        leaf(0.0, 0.10 * high, a, 0.35 * math.copysign(1, a - 1.571) * (abs(a - 1.571) > 0.1), high * (0.62 + 0.28 * math.sin(a) ** 3), 0.085 * high)
    return join(*strokes)


def fluted(x0, x1, deep, flutes=5, sunk=0.009) -> list[tuple[float, float]]:
    """The outline of a pillar with grooves on its front and on its back."""
    t, step = np.linspace(0, math.pi, 7), (x1 - x0 - 0.020) / flutes
    front = [(x0 + 0.010 + step * (i + 0.5) - 0.36 * step * math.cos(a), -deep + sunk * math.sin(a)) for i in range(flutes) for a in t]
    return [(x0, -deep), *front, (x1, -deep), (x1, deep), *((x, -y) for x, y in front[::-1]), (x0, deep)]


def picture(stuff: Paint, part, outline, y) -> Part:
    """A part of a photograph (its left, right, low and high end, from 0 to 1) within an outline on something that looks along y."""
    p = np.asarray(outline, dtype=float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) > 0:
        p = p[::-1]
    low, high = p.min(axis=0), p.max(axis=0)
    p = np.vstack([(low + high) / 2, p])
    x, z = ((p - low) / (high - low)).T
    left, right, bottom, top = part
    uv = np.column_stack([right + (left - right) * x, bottom + (top - bottom) * z])  # who looks at it has x to the left
    faces = [(0, k, k % (len(p) - 1) + 1) for k in range(1, len(p))]
    return Part(Skin(np.column_stack([p[:, 0], np.full(len(p), float(y)), p[:, 1]]), faces, uv, np.tile((0.0, 1.0, 0.0), (len(p), 1))), stuff._replace(lay="own"))


def cushion(x, y, z, at=(0.0, 0.0, 0.0), sides=44) -> Mesh:
    """Upholstery, half as wide, deep and high as that: round at its edges, and swelling to the middle."""
    a = np.arange(sides) * math.tau / sides
    edge = np.column_stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.28 * x, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.28 * y])
    steps = ((0.03, -1.0), (0.0, -0.8), (0.0, 0.0), (0.012, 0.30), (0.04, 0.52), (0.09, 0.68), (0.19, 0.82), (0.37, 0.93), (0.64, 0.985), (0.9, 1.0))
    return loft([np.column_stack([edge * (1 - inward), np.full(sides, up * z)]) + at for inward, up in steps])


def tiled(outlines, at=((0.0, 0.0),), depth: float = 0.0, lying: bool = False) -> Mesh:
    """Shapes without thickness, each at many places: on a wall and looking along y, or lying on a floor."""
    points, faces, count = [], [], 0
    for outline in outlines:
        p = np.asarray(outline, dtype=float)
        area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
        if (area > 0) != lying:
            p = p[::-1]
        fan = np.array([[0, i, i + 1] for i in range(1, len(p) - 1)])
        for shift in at:
            q, flat = p + np.asarray(shift, dtype=float), np.full(len(p), depth)
            points.append(np.column_stack([q, flat] if lying else [q[:, 0], flat, q[:, 1]]))
            faces.append(fan + count)
            count += len(p)
    return np.concatenate(points), np.concatenate(faces)


def disc(x, z, a, b=None, n=18) -> list[tuple[float, float]]:
    b = a if b is None else b
    return [(x + a * math.cos(t), z + b * math.sin(t)) for t in np.arange(n) * math.tau / n]


def box_of(x0, x1, z0, z1) -> list[tuple[float, float]]:
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def loft(rows) -> Mesh:
    """A skin over outlines from low to high, each going around to the left seen from above."""
    rows = [np.asarray(row, dtype=float) for row in rows]
    return _skin(np.concatenate(rows), len(rows), len(rows[0]))


def curtain(x0, x1, y, z0, z1, folds=5, deep=0.030, tied: float | None = None) -> Mesh:
    """Cloth in folds between x0 and x1, no two of which are alike. If it is tied, only that share of it is left
    at 1.05 m, near x0."""
    rng = np.random.default_rng([folds, abs(round(1e3 * x0)), abs(round(1e3 * x1))])
    wide = rng.uniform(0.65, 1.35, folds)
    u = np.linspace(0, 1, folds * 12 + 1)
    phase = math.tau * np.interp(u, np.concatenate([[0], np.cumsum(wide) / wide.sum()]), np.arange(folds + 1))
    big, more = (np.interp(u, np.linspace(0, 1, folds + 3), rng.uniform(*span, folds + 3)) for span in ((0.55, 1.0), (-0.22, 0.22)))
    start, rows = rng.uniform(0, math.tau), []
    for z in np.linspace(z0, z1, 30 if tied else 4):
        share = 1.0 if tied is None else 1 - (1 - tied) * math.exp(-(((z - 1.05) / 0.42) ** 2))
        x = x0 + u * share * (x1 - x0)
        wave = np.cos(phase + 0.5 * math.sin(1.7 * z + start) * np.sin(math.pi * u))
        front = y + deep * (big * np.sign(wave) * np.abs(wave) ** 0.75 + more * np.cos(2 * phase + 2.3 * z))
        line = np.column_stack([np.concatenate([x, x[::-1]]), np.concatenate([front - 0.008, front[::-1]]), np.full(2 * len(u), z)])
        rows.append(line if x1 > x0 else line[::-1])
    return loft(rows)


def draped(rows, folds=9, seed=0, sides=54, loose=0.030) -> Mesh:
    """A cloth over something. Each row is a height, the middle x and y, and half the width and depth."""
    a = np.arange(sides) * math.tau / sides
    round_ = np.column_stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.45, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.45])
    rng = np.random.default_rng([seed, 2])
    start, more, top = rng.uniform(0, math.tau), rng.uniform(0, math.tau), rows[-1][0]
    out = []
    for z, x, y, w, d in rows:
        push = loose * (1 - z / top) ** 1.3 * (np.cos(folds * a + start) + 0.5 * np.cos((folds + 4) * a + more))
        out.append(np.column_stack([x + round_[:, 0] * (w + push), y + round_[:, 1] * (d + push), np.full(sides, float(z))]))
    return loft(out)


def thread(a, b, sag=0.0, radius=0.0011, parts=1) -> Mesh:
    t = np.linspace(0, 1, parts + 1)
    line = np.asarray(a, dtype=float) + t[:, None] * (np.asarray(b, dtype=float) - np.asarray(a, dtype=float))
    line[:, 2] -= sag * 4 * t * (1 - t)
    return tube(line, radius, 3)


def web(size: float) -> Mesh:
    """A cobweb in an upper corner of a room, whose walls go along x and along y."""
    heart = np.array([0.27, 0.27, -0.24]) * size
    ends = [np.array(p) * size for p in ((1.0, 0.0, 0.0), (0.85, 0.0, -0.55), (0.40, 0.0, -0.95), (0.0, 0.0, -1.15), (0.0, 0.42, -0.90), (0.0, 0.85, -0.50), (0.0, 1.0, 0.0), (0.55, 0.62, 0.05))]
    lines = [thread(heart, end) for end in ends]
    for share in (0.18, 0.36, 0.54, 0.74):
        around = [heart + share * (end - heart) for end in ends]
        lines += [thread(a, b, 0.05 * size * share, 0.0008, 3) for a, b in zip(around, [*around[1:], around[0]])]
    return join(*lines)
