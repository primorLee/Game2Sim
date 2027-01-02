"""The paintings of the dark museum. The computer paints them stroke by stroke: bristles leave streaks and ridges, two
colours on a brush lie side by side, paint runs out towards the end of a stroke, and what is old has cracked. What comes
out is a picture with its relief and its shine. It is kept among the photographs of haul.stuff and lies on a canvas like
one of them.

    python -m haul.places.museum_paintings OUT       paints all that hang in the house, and puts small copies into OUT

A picture is seen from the front, in metres: x to the right from -w/2 to w/2, z up from 0 to h. The relief is in
millimetres. Where there are no photographs a picture is a plain colour.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import sys
from collections.abc import Callable
from functools import cache
from pathlib import Path
from typing import NamedTuple

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, zoom
from scipy.spatial import cKDTree
from scipy.special import ndtr

from haul.fine import humps
from haul.forms import curve
from haul.joinery import even
from haul.paint import Paint
from haul.stuff import ROOT, known, real

FINE = 1000.0  # points of a picture for each metre
COARSE = 6  # points from one place to the next where it is known how far the edge of a field is
LONG, BROAD = 2048, 512  # points along and across the marks of the bristles
PIGMENTS = dict(red="8f3b2f", yellow="b8954a", blue="374866", teal="446b65", pink="b3908d", orange="a3633f", violet="574f69", black="272527", cream="cdc2a9", white="cfcabd", sky="8c9fa7", green="556b50", sand="ac956e", wine="502c32", night="282d3c", linen="a39275", bronze="5b4630")

Region = Callable[[np.ndarray], np.ndarray]  # how far places (x, z) are from its edge, below zero inside


# ---------------------------------------------------------------- colours and what is uneven


@cache
def rgb(name: str) -> np.ndarray:
    """A pigment, or a code like "8f3b2f", as it looks on a screen."""
    code = PIGMENTS.get(name, name)
    return np.array([int(code[i : i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float32)


def mixed(a, b, share) -> np.ndarray:
    """Between two colours, or two lists of them, for each of some places."""
    a, b = (rgb(c) if isinstance(c, str) else c for c in (a, b))
    return a + (b - a) * np.clip(np.asarray(share), 0, 1)[..., None]


def uneven(p: np.ndarray, wide: float, seed: int, times: int = 2) -> np.ndarray:
    return humps(np.column_stack([p, np.zeros(len(p))]), wide, seed, times)


def cloud(size, wide: float, rng, times: int = 3) -> np.ndarray:
    """The same for all points of a picture, with spots that are about so many points wide."""
    total = np.zeros(size, dtype=np.float32)
    for k in range(times):
        step = max(wide / 2**k, 3.0)
        few = rng.normal(size=[int(n / step) + 4 for n in size]).astype(np.float32)
        total += zoom(few, step, order=2)[: size[0], : size[1]] / 1.8**k
    return total


@cache
def marks(kind: str) -> np.ndarray:
    """What a brush leaves behind, along it and across it, from 0 to 1: grooves of its hairs, or broader veins of colour."""
    rng, total = np.random.default_rng([5, len(kind)]), 0
    for share, long, broad in ((0.7, 40, 0.6), (0.8, 110, 1.5), (0.5, 160, 5.0)) if kind == "hair" else ((0.8, 220, 2.5), (1.0, 320, 9.0)):
        some = gaussian_filter(rng.normal(size=(LONG, BROAD)), (long, broad), mode="wrap", truncate=3.0)
        total = total + share * some / some.std()
    return ndtr(total / total.std()).astype(np.float32)


def linen(size, rng, wide: float = 2.7) -> np.ndarray:
    """Threads that go over and under each other, from 0 to 1."""
    fat = [rng.uniform(0.65, 1.0, int(n / wide) + 9) for n in size]
    v, u = (np.arange(n) / wide + 0.5 * np.interp(np.arange(n), np.linspace(0, n, 40), rng.normal(size=40)) + 3 for n in size)
    down, along = (np.abs(np.sin(math.pi * w)) * f[w.astype(int)] for w, f in ((v, fat[0]), (u, fat[1])))
    return np.where((v.astype(int)[:, None] + u.astype(int)) % 2, down[:, None], along[None]).astype(np.float32)


# ---------------------------------------------------------------- fields


def everywhere(p: np.ndarray) -> np.ndarray:
    return np.full(len(p), -9.0)


def circle(x: float, z: float, r: float) -> Region:
    return lambda p: np.hypot(p[:, 0] - x, p[:, 1] - z) - r


def within(points) -> Region:
    """A field with corners."""
    a = np.asarray(points, dtype=float)
    b = np.roll(a, -1, axis=0)
    way = b - a

    def far(p):
        off = p[:, None] - a
        t = np.clip((off * way).sum(axis=2) / np.maximum((way**2).sum(axis=1), 1e-12), 0, 1)
        gap = np.linalg.norm(off - t[..., None] * way, axis=2).min(axis=1)
        x, z = p[:, :1], p[:, 1:]
        slope = way[:, 0] / np.where(np.abs(way[:, 1]) < 1e-12, 1e-12, way[:, 1])
        hits = ((a[:, 1] > z) != (b[:, 1] > z)) & (x < a[:, 0] + (z - a[:, 1]) * slope)
        return np.where(hits.sum(axis=1) % 2 == 1, -gap, gap)

    return far


def rounded(points) -> Region:
    """A field with a smooth edge through some points."""
    p = np.asarray([*points, points[0]], dtype=float)
    return within(curve(p, 6 * len(p))[:-1])


def tilted(x: float, z: float, wide: float, high: float, turn: float) -> Region:
    """A field with four corners around a place, half as wide and high as that."""
    a, b = math.cos(turn), math.sin(turn)
    return within([(x + a * u - b * v, z + b * u + a * v) for u, v in ((-wide, -high), (wide, -high), (wide, high), (-wide, high))])


def wedge(x: float, z: float, start: float, end: float) -> Region:
    """What one sees from a place between two directions."""
    return lambda p: np.maximum((p[:, 0] - x) * math.sin(start) - (p[:, 1] - z) * math.cos(start), (p[:, 1] - z) * math.cos(end) - (p[:, 0] - x) * math.sin(end))


def common(*regions: Region) -> Region:
    return lambda p: np.max([region(p) for region in regions], axis=0)


def around(x: float, z: float) -> Callable:
    """Strokes that go around a place."""
    return lambda p: np.arctan2(p[:, 1] - z, p[:, 0] - x) + math.pi / 2


def _ahead(region: Region, q, d, stride, fat) -> np.ndarray:
    """One step of a brush. It turns along the edge of its field and does not leave it."""

    def edge(at):
        here = region(at)
        out = np.column_stack([region(at + (0.002, 0)) - here, region(at + (0, 0.002)) - here])
        return here, out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)

    here, out = edge(q)
    along = np.column_stack([-out[:, 1], out[:, 0]])
    along *= np.where((along * d).sum(axis=1) < 0, -1, 1)[:, None]
    t = np.clip((here + 2.6 * fat) / (1.6 * fat), 0, 1)
    near = (t * t * (3 - 2 * t))[:, None]
    d = d * (1 - near) + along * near
    q = q + d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9) * stride[:, None]
    here, out = edge(q)
    return q - out * np.maximum(here + 0.88 * fat, 0)[:, None]


# ---------------------------------------------------------------- the brush


class Easel:
    """A canvas, point by point: its colour, how thick the paint is on it and how rough that is."""

    def __init__(self, wide: float, high: float, seed: int, ground: str = "linen"):
        self.wide, self.high, self.seed, self.rng = wide, high, seed, np.random.default_rng([seed, 11])
        self.size = round(high * FINE), round(wide * FINE)
        weave, bare = linen(self.size, self.rng), ground == "linen"
        self.thick = (0.35 if bare else 0.20) * weave
        self.colour = rgb(ground) * ((0.62 if bare else 0.90) + (0.50 if bare else 0.13) * weave[..., None])
        self.rough = np.full(self.size, 0.88 if bare else 0.75, dtype=np.float32)
        self.metal = np.zeros(self.size, dtype=np.float32)
        x, z = np.meshgrid(np.arange(-3, wide / 0.02 + 4), np.arange(-3, high / 0.02 + 4))
        self.waves = uneven(0.02 * np.column_stack([x.ravel(), z.ravel()]), 0.09, seed).reshape(x.shape)

    def waving(self, p: np.ndarray) -> np.ndarray:
        """How far the edge of a field is off, between about -1 and 1."""
        return map_coordinates(self.waves, [p[:, 1] / 0.02 + 3, (p[:, 0] + self.wide / 2) / 0.02 + 3], order=1, mode="nearest")

    def shades(self, colours, p: np.ndarray, vary: float) -> tuple[np.ndarray, np.ndarray]:
        """The two colours that are on the brush, for strokes that begin at some places: one pigment for all, one of several, or what a function says."""
        n, rng = len(p), self.rng
        if callable(colours):
            base = np.asarray(colours(p), dtype=np.float32)
        else:
            base = np.stack([rgb(c) for c in ((colours,) if isinstance(colours, str) else colours)])
            base = base[rng.integers(len(base), size=n)]
        one = base * (1 + rng.normal(0, vary, (n, 1))) * (1 + rng.normal(0, 0.35 * vary, (n, 3)))
        two = one * (1 + rng.normal(0, 1.5 * vary, (n, 1))) * (1 + rng.normal(0, 0.60 * vary, (n, 3)))
        return np.clip(one, 0.04, 0.92).astype(np.float32), np.clip(two, 0.04, 0.92).astype(np.float32)

    def stroke(self, line, half, one, two, load=1.25, dry=1.0, body=1.0, wet=0.15, clear=0.0, streak=1.0, rough=0.54, tape=None, slack=0.0, thrown=False) -> None:
        """Along a line. `half` is half the width of the brush, for all of it or for each point. `load` says how much paint
        is on it at first, `dry` how much of that is gone at its end, `body` how thick it is, `wet` how much it takes along
        of what is there already, `clear` how much of that can be seen through it, and `streak` how plain its hairs are to see. It ends where its
        field does (`tape`, see `taped`): sharply, or up to `slack` mm behind that. Paint that is `thrown` was never under a brush: it is round and smooth."""
        (tall, broad), rng = self.size, self.rng
        line = np.asarray(line, dtype=float)
        far = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        n = max(int(far[-1] * FINE / 3), 6)
        s = np.linspace(0.0, far[-1], n)
        h = np.interp(s, far, half) if np.ndim(half) else np.full(n, float(half))
        p = np.column_stack([np.interp(s, far, line[:, k]) for k in (0, 1)])
        way = np.gradient(gaussian_filter1d(p, 0.45 * h.max() / max(s[1], 1e-9), axis=0, mode="nearest", truncate=2.5) if h.max() > 0.004 else p, axis=0)
        side = np.column_stack([-way[:, 1], way[:, 0]]) / np.maximum(np.hypot(*way.T), 1e-12)[:, None] * h[:, None]
        run = np.concatenate([[0.0], np.cumsum(np.max([np.hypot(*np.diff(p + k * side, axis=0).T) for k in (-1, 0, 1)], axis=0))])
        n, m = max(int(run[-1] * FINE / 0.8), 4), max(int(2 * h.max() * FINE / 0.8), 3)  # so that no point is left out where it turns
        t, to = np.linspace(-1.0, 1.0, m), np.linspace(0.0, run[-1], n)
        s, h, x, z, dx, dz = (np.interp(to, run, k) for k in (s, h, *p.T, *side.T))
        column = ((x[:, None] + dx[:, None] * t + self.wide / 2) * FINE).astype(np.int64).clip(0, broad - 1)
        row = ((self.high - z[:, None] - dz[:, None] * t) * FINE).astype(np.int64).clip(0, tall - 1)
        at = row * broad + column
        thick, colour, shine = self.thick.reshape(-1), self.colour.reshape(-1, 3), self.rough.reshape(-1)
        s, h, t = (s * FINE).astype(np.float32)[:, None], (h * FINE).astype(np.float32)[:, None], t.astype(np.float32)
        under, below, u, side = thick[at], colour[at], s / s[-1], np.abs(t)
        level = under.mean(axis=1, keepdims=True)
        some = np.ix_((rng.integers(LONG) + (s[:, 0] / 0.8).astype(int)) % LONG, (rng.integers(BROAD) + np.arange(m)) % BROAD)
        hair, vein = marks("hair")[some], marks("vein")[some]
        tint = one + (two - one) * np.clip(1.8 * vein - 0.4, 0, 1)[..., None]
        if thrown:
            cover = np.clip((1 - side) * h, 0, 1)
            rise = 0.4 * level + body * np.sqrt(np.maximum(1 - t * t, 0)) * np.minimum(0.40 * h, 1.5)
        else:
            ends = np.minimum(s - 0.7 * h * t * t, s[-1] - s - h * (0.15 + 1.4 * hair[-1]))  # it sets in round and ends in bristles
            full = load - dry * u * u + 0.9 * (hair - 0.5) - 2.0 * np.clip((side - 0.76) / 0.24, 0, 1) ** 2
            full += 0.7 * u * np.clip((under - level) / 0.3, -1, 1) + np.clip(ends / 3, -3, 0)
            cover = np.clip(4 * full - 1.4, 0, 1)
            ridge = np.exp(-(((side - 0.80) / 0.09) ** 2)) * (0.2 + 0.9 * vein) + 0.6 * u * np.exp(-(((ends - 3) / 2.5) ** 2))
            rise = 0.55 * under + 0.20 * level + 0.42 * body * ((0.2 + 0.9 * hair) * (1.1 - 0.5 * u) + 0.8 * ridge)
            if wet:
                took = np.cumsum(below.mean(axis=1), axis=0) / np.arange(1, n + 1, dtype=np.float32)[:, None]
                tint = tint + (took[:, None] - tint) * (wet * np.sqrt(u))[..., None]
            tint = tint * (1 + streak * (0.15 * hair - 0.09))[..., None]
        if tape is not None:
            out = map_coordinates(tape, [row / COARSE, column / COARSE], order=1).astype(np.float32) * FINE - slack
            cover = cover * np.clip(0.5 - out + (0.9 + 1.5 * slack) * (hair - 0.5), 0, 1)
            if not slack:
                rise = rise + 0.25 * body * np.exp(-(((out + 2.0) / 1.5) ** 2))
        cover = cover * (1 - clear)
        thick[at] = under + (rise - under) * cover
        colour[at] = below + (tint - below) * cover[..., None]
        shine[at] += (rough - shine[at]) * cover

    def taped(self, region: Region) -> np.ndarray:
        """How far each place is from the edge of a field, for `stroke`."""
        down, along = (np.arange(n // COARSE + 2) * COARSE / FINE for n in self.size)
        x, z = np.meshgrid(along - self.wide / 2, self.high - down)
        return region(np.column_stack([x.ravel(), z.ravel()])).reshape(x.shape).astype(np.float32)

    def box(self, tape: np.ndarray, more: float = 0.004):
        """Where a field is: rows and columns of the picture, and how far each point there is from its edge, in points."""
        rows, columns = np.flatnonzero((tape < more).any(axis=1)), np.flatnonzero((tape < more).any(axis=0))
        if not len(rows):
            return None
        r, c = ((max(k[0] - 1, 0) * COARSE, min((k[-1] + 2) * COARSE, n)) for k, n in zip((rows, columns), self.size))
        y, x = np.mgrid[r[0] : r[1], c[0] : c[1]].astype(np.float32)
        return (slice(*r), slice(*c)), y, x, map_coordinates(tape, [y / COARSE, x / COARSE], order=1) * FINE

    def wash(self, region: Region, colours, strong: float = 0.92) -> None:
        """A field in one thin coat, as a broad soft brush leaves it: the threads still show."""
        found = self.box(self.taped(region))
        if found is None:
            return
        box, y, x, out = found
        if callable(colours):
            down, along = (np.arange(0, n + 24, 24) for n in y.shape)
            p = np.column_stack([k.ravel() for k in np.meshgrid((along + x[0, 0]) / FINE - self.wide / 2, self.high - (down + y[0, 0]) / FINE)])
            few = np.asarray(colours(p), dtype=np.float32).reshape(len(down), len(along), 3)
            tint = np.stack([map_coordinates(few[..., k], [(y - y[0, 0]) / 24, (x - x[0, 0]) / 24], order=1) for k in range(3)], axis=2)
        else:
            tint = np.mean([rgb(c) for c in ((colours,) if isinstance(colours, str) else colours)], axis=0)
        under = self.thick[box]
        cover = np.clip(0.5 - out, 0, 1) * np.clip(strong * (0.80 + 0.25 * np.clip(under / 0.25, 0, 1)) * (1 + 0.05 * cloud(y.shape, 90, self.rng, 3)), 0, 1)
        self.colour[box] += (tint * (1 + 0.04 * cloud(y.shape, 160, self.rng, 3))[..., None] - self.colour[box]) * cover[..., None]
        self.thick[box] += (0.04 - 0.25 * under) * cover
        self.rough[box] += (0.60 - self.rough[box]) * cover

    def strokes(self, lines, half, colours, vary=0.06, load=1.25, **brush) -> None:
        """Along many lines (strokes x points x 2), one after the other."""
        one, two = self.shades(colours, lines[:, 0], vary)
        for line, fat, a, b, full in zip(lines, half, one, two, load * self.rng.uniform(0.82, 1.15, len(lines))):
            self.stroke(line, fat, a, b, full, **brush)

    def fill(self, inside: Region, colours, way=0.0, half=0.020, long=0.22, coats=2.4, wild=0.20, vary=0.06, first=True, edge=0.003, tape=False, follow=True, **brush) -> None:
        """A field of colour, on a thin first coat of the same. `way` is the direction of the strokes, as an angle or as a function
        of places. They `follow` its edge, or go straight on. With `tape` around it that is sharp."""
        rng = self.rng
        region = (lambda p: inside(p) + edge * self.waving(p)) if edge else inside
        if first:
            self.wash(region, colours, 0.92 * (1 - brush.get("clear", 0.0)))
            self.fill(inside, colours, way, 1.5 * half, 1.4 * long, 2.4, 1.6 * wild, 0.5 * vary, False, edge, tape, follow, **{**brush, "load": 1.7, "dry": 0.4, "body": 0.35 * brush.get("body", 1.0)})
        step = math.sqrt(long * 2 * half / coats)
        x, z = np.meshgrid(np.arange(-self.wide / 2, self.wide / 2, step), np.arange(0, self.high, step))
        p = np.column_stack([x.ravel(), z.ravel()]) + rng.uniform(0, step, (x.size, 2))
        p = p[inside(p) < half]
        p = p[region(p) < (-0.20 if follow else 0.5) * half] if len(p) else p
        n, turns = len(p), 3
        if not n:
            return
        p = p[rng.permutation(n)]
        off, fat, stride = rng.normal(0, wild, n), half * rng.uniform(0.7, 1.2, n), long * rng.uniform(0.5, 1.15, n) / 2 / turns

        def heading(q):
            a = (way(q) if callable(way) else way) + off
            return np.column_stack([np.cos(a), np.sin(a)])

        start = heading(p)
        ahead = _ahead if follow else lambda region, q, d, stride, fat: q + d * stride[:, None]
        p = ahead(region, p, start, 0 * stride, fat)
        lines = [p]
        for sign in (-1, 1):
            q, d = p, sign * start
            for _ in range(turns):
                new = heading(q)
                d = new * np.where((new * d).sum(axis=1) < 0, -1, 1)[:, None]
                q = ahead(region, q, d, stride, fat)
                lines.insert(0 if sign < 0 else len(lines), q)
        smooth = curve(np.stack(lines).reshape(2 * turns + 1, -1), 8 * turns + 1).reshape(-1, n, 2).transpose(1, 0, 2)
        self.strokes(smooth, fat, colours, vary, tape=self.taped(region), slack=0.0 if tape else 3.0, **brush)

    def line(self, points, colours, half=0.010, vary=0.04, smooth=True, wild=0.004, long=0.60, **brush) -> None:
        """A drawn line, with the brush pressed down more here and less there, and filled anew after a while."""
        p = even(curve(points, 14 * len(points)) if smooth else points, 0.010)
        p = p + wild * np.column_stack([uneven(p, 0.12, self.seed + 1), uneven(p, 0.12, self.seed + 2)])
        n = len(p)
        press = half * np.clip(0.95 + 0.42 * uneven(p, 0.17, self.seed + 3), 0.35, 1.5) * np.minimum(1, (4 + np.minimum(np.arange(n), n - 1 - np.arange(n))) / 9)
        each = max(6, round(long / 0.010))
        for a in range(0, max(1, n - 5), each - 5):
            one, two = self.shades(colours, p[a : a + 1], vary)
            self.stroke(p[a : a + each], press[a : a + each], one[0], two[0], **{"load": 1.45, "dry": 0.7, "body": 0.8, **brush})

    def pour(self, colours, count: int, long=(0.5, 1.8), half=(0.0010, 0.0060), calm=1.0, **more) -> None:
        """Paint that was poured from above: threads that swing over the canvas, thick where the hand was slow."""
        rng, k = self.rng, 90
        bends = sum(np.stack([np.interp(np.linspace(0, n, k), np.arange(n + 1), row) for row in rng.normal(0, much / calm, (count, n + 1))]) for n, much in ((9, 0.085), (30, 0.10)))
        a = rng.uniform(0, math.tau, (count, 1)) + np.cumsum(bends, axis=1)
        step = rng.uniform(*long, (count, 1)) / k
        start = np.column_stack([rng.uniform(-0.55, 0.55, count) * self.wide, rng.uniform(-0.05, 1.05, count) * self.high])
        lines = start[:, None] + np.cumsum(np.stack([np.cos(a), np.sin(a)], axis=2) * step[..., None], axis=1)
        fat = np.stack([np.interp(np.linspace(0, 26, k), np.arange(27), row) for row in rng.uniform(0, 1, (count, 27)) ** 3])
        fat = 0.75 * fat + 0.25 * np.minimum(np.abs(bends) / 0.15, 1.5)  # where the hand turned it was slow
        fat = (half[0] + (half[1] - half[0]) * fat) * np.minimum(1, 8 * np.minimum(np.linspace(0.03, 1, k), np.linspace(1, 0.03, k)))
        self.strokes(np.stack([curve(line, 260) for line in lines]), np.stack([np.interp(np.linspace(0, k - 1, 260), np.arange(k), row) for row in fat]), colours, 0.03, thrown=True, **{"rough": 0.24, **more})

    def dots(self, at, r, colours, body=1.0, rough=0.24) -> None:
        """Drops, none of them quite round."""
        at, r = np.atleast_2d(np.asarray(at, dtype=float)), np.atleast_1d(np.asarray(r, dtype=float))
        one, _ = self.shades(colours, at, 0.04)
        for (x, z), big, tint in zip(at, r * FINE, one):
            i, j, k = int((self.high - z) * FINE), int((x + self.wide / 2) * FINE), int(1.4 * big) + 2
            rows, columns = np.arange(max(i - k, 0), min(i + k + 1, self.size[0])), np.arange(max(j - k, 0), min(j + k + 1, self.size[1]))
            if not len(rows) or not len(columns):
                continue
            y, x_, box = (rows - i)[:, None], columns - j, np.ix_(rows, columns)
            a, turn = np.arctan2(y, x_), self.rng.uniform(0, 6, 3)
            edge = big * (1 + 0.10 * np.cos(2 * a + turn[0]) + 0.05 * np.cos(3 * a + turn[1]) + 0.035 * np.cos(7 * a + turn[2]))
            gone = np.hypot(y, x_) / edge
            cover = np.clip((1 - gone) * edge + 0.5, 0, 1).astype(np.float32)
            self.thick[box] += (0.4 * self.thick[box].mean() + body * min(0.4 * big, 1.3) * np.sqrt(np.maximum(1 - gone**4, 0)) - self.thick[box]) * cover
            self.colour[box] += (tint - self.colour[box]) * cover[..., None]
            self.rough[box] += (rough - self.rough[box]) * cover

    def splat(self, x: float, z: float, r: float, colours) -> None:
        """Where a ladle of paint has hit the canvas: a puddle with fingers that it threw out, and drops further off."""
        rng, big, count = self.rng, r * FINE, 44
        tint, _ = self.shades(colours, np.array([[x, z]]), 0.03)
        i, j, k = int((self.high - z) * FINE), int((x + self.wide / 2) * FINE), int(3.4 * big) + 4
        rows, columns = np.arange(max(i - k, 0), min(i + k + 1, self.size[0])), np.arange(max(j - k, 0), min(j + k + 1, self.size[1]))
        y, x_, box = (rows - i)[:, None], columns - j, np.ix_(rows, columns)
        a, far, turn = np.arctan2(-y, x_), np.hypot(y, x_), rng.uniform(0, math.tau, 5)
        edge = big * (0.74 + sum(share * np.cos(n * a + turn[n - 1]) for n, share in ((1, 0.12), (2, 0.13), (3, 0.09), (4, 0.05), (5, 0.05))))
        to, long, thin = rng.uniform(0, math.tau, count), big * (0.04 + 1.5 * rng.uniform(0, 1, count) ** 4), rng.uniform(0.018, 0.075, count)
        for way, more, fat in zip(to, long, thin):
            off = np.angle(np.exp(1j * (a - way)))
            edge = edge + more * np.exp(-np.abs(off / fat) ** 1.3)
        inner = edge - far
        cover = np.clip(inner * 0.8, 0, 1).astype(np.float32)
        dome = 0.45 + 0.55 * np.exp(-(((inner - 4) / 4) ** 2)) + 0.10 * cloud(cover.shape, 0.8 * big, rng, 2)
        self.thick[box] += (0.4 * self.thick[box].mean() + 1.1 * dome * np.sqrt(1 - (1 - np.clip(inner / 4, 0, 1)) ** 2) - self.thick[box]) * cover
        self.colour[box] += (tint[0] * (1 + 0.05 * cloud(cover.shape, 0.7 * big, rng, 3))[..., None] - self.colour[box]) * cover[..., None]
        self.rough[box] += (0.26 - self.rough[box]) * cover
        some = to[long > 0.5 * big]
        off = np.concatenate([0.95 * r + long[long > 0.5 * big] / FINE * rng.uniform(1.0, 1.5, len(some)), r * (1.1 + 3.2 * rng.uniform(0, 1, 55) ** 2)])
        ways = np.concatenate([some, rng.uniform(0, math.tau, 55)])
        self.dots(np.column_stack([x + off * np.cos(ways), z + off * np.sin(ways)]), r * 0.075 * rng.uniform(0.2, 1.3, len(ways)) ** 1.6 + 0.0005, colours)

    def run(self, x: float, z: float, long: float, half: float, colours) -> None:
        """Paint that has run down, with a drop at its end."""
        s = np.linspace(0, 1, 30)
        line = np.column_stack([x + 0.004 * np.sin(5 * s + 40 * x), z - long * s])
        self.strokes(line[None], (half * (1 - 0.45 * s))[None], colours, 0.02, thrown=True, rough=0.28)
        self.dots(line[-1:], half * 1.15, colours)

    def craze(self, inside: Region, cell: float, show="sand", deep=0.5, share=0.7, wide=0.45, patchy=0.6) -> None:
        """Cracks, as old paint has them, in some places more than in others. Along them it has curled up, and what is below comes through."""
        rng, (box, y, x, out) = self.rng, self.box(self.taped(inside), 0.0)
        size, (r0, c0), (r1, c1) = cell * FINE, (int(y[0, 0]), int(x[0, 0])), (int(y[-1, 0]) + 1, int(x[0, -1]) + 1)
        p = np.column_stack([(k + 0.10 * size * cloud(y.shape, 0.6 * size, rng, 3)).ravel() for k in (x, y)])
        seeds = rng.uniform((c0 - size, r0 - size), (c1 + size, r1 + size), (int((c1 - c0 + 2 * size) * (r1 - r0 + 2 * size) / size**2), 2))
        d, near = cKDTree(seeds).query(p, k=2)
        gap = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * np.maximum(np.linalg.norm(seeds[near[:, 0]] - seeds[near[:, 1]], axis=1), 1e-6))
        luck = np.sin(near.min(axis=1) * 12.9898 + near.max(axis=1) * 78.233) * 43758.5453
        gap, luck = gap.reshape(y.shape), (luck - np.floor(luck)).reshape(y.shape)
        inner = np.clip(-out / 8, 0, 1) * (luck < share * (1 + patchy * cloud(y.shape, 5 * size, rng, 2)))
        cracked = (np.clip(wide * (0.5 + luck) * (1 + 0.4 * cloud(y.shape, 9, rng, 2)) - gap + 0.45, 0, 1) * inner).astype(np.float32)
        self.thick[box] += 0.16 * np.exp(-gap / 3).astype(np.float32) * inner - deep * cracked
        self.colour[box] += (rgb(show) - self.colour[box]) * (0.8 * cracked)[..., None]
        self.rough[box] += (0.9 - self.rough[box]) * cracked

    def flaked(self, share: float, show: str = "white") -> None:
        """Here and there, most of all at its edges, paint has come off."""
        (tall, broad), rng = self.size, self.rng
        y, x = np.arange(tall)[:, None], np.arange(broad)
        rim = np.minimum(np.minimum(y, tall - y), np.minimum(x, broad - x)) / FINE
        spots = cloud(self.size, 26, rng, 3) + 0.9 * np.exp(-rim / 0.035) + 0.35 * cloud(self.size, 240, rng, 1)
        gone = np.clip((spots - np.quantile(spots[::7, ::7], 1 - share)) * 9, 0, 1).astype(np.float32)
        self.thick += (0.05 - self.thick) * gone
        self.colour += (rgb(show) * (0.93 + 0.08 * cloud(self.size, 5, rng, 1))[..., None] - self.colour) * gone[..., None]
        self.rough += (0.85 - self.rough) * gone

    def hurt(self, far: Region, wide: float = 0.012) -> None:
        """Along a tear paint has come off: first one sees the white below it, and then the threads."""
        box, y, _, out = self.box(self.taped(far), 3 * wide)
        rag, close = cloud(y.shape, 22, self.rng, 4), linen(y.shape, self.rng)
        for share, rough, colour in ((1.0, 0.8, rgb("white") * (0.88 + 0.12 * close[..., None])), (0.45, 0.95, rgb("linen") * (0.60 + 0.50 * close[..., None]))):
            gone = np.clip((share * wide * FINE * (0.55 + 0.75 * rag) - out) / 1.5, 0, 1).astype(np.float32)
            self.thick[box] += (0.25 * close * (1.4 - share) - self.thick[box]) * gone
            self.colour[box] += (colour - self.colour[box]) * gone[..., None]
            self.rough[box] += (rough - self.rough[box]) * gone

    def signed(self, x: float, z: float, long: float, colour: str) -> None:
        """The painter's name, which nobody can read."""
        t = np.linspace(0, 1, 150)
        up = np.abs(np.sin(26 * t + 1.6 * np.sin(9 * t))) * (0.35 + 0.65 * (np.sin(11 * t + 1) > 0.55) + 0.5 * (t < 0.06))
        self.line(np.column_stack([x + long * (t + 0.022 * np.sin(52 * t)), z + 0.17 * long * up + 0.06 * long * t]), colour, 0.0017, smooth=False, wild=0.0, long=9.0, body=0.4)

    def finished(self) -> dict[str, np.ndarray]:
        """What a renderer wants of it: colour with old varnish on it, which way the relief faces, and its corners, roughness and metal."""
        low = np.clip((gaussian_filter(self.thick, 3.5) - self.thick) / 0.5, 0, 1)
        old = np.array([0.945, 0.920, 0.855]) * (1 + 0.035 * cloud(self.size, 500, self.rng, 2))[..., None]
        colour = np.clip(self.colour * old * (1 - 0.30 * low[..., None]), 0, 1)
        down, along = np.gradient(gaussian_filter(self.thick, 0.6) * FINE / 1000)
        facing = np.stack([-along, down, np.ones_like(down)], axis=2)
        facing /= np.linalg.norm(facing, axis=2, keepdims=True)
        return {"Diffuse": colour, "nor_gl": facing / 2 + 0.5, "arm": np.stack([1 - 0.6 * low, np.clip(self.rough, 0, 1), np.clip(self.metal, 0, 1)], axis=2)}


# ---------------------------------------------------------------- the pictures


def planes(e: Easel) -> None:
    """Few and calm: tilted planes that float on white."""
    w, h = e.wide, e.high
    ground = lambda p: mixed(mixed("white", "cream", 0.25 + 0.5 * uneven(p, 0.45, 9)), "sky", 0.18 * uneven(p, 0.8, 10))
    e.fill(everywhere, ground, lambda p: 0.7 + 1.0 * uneven(p, 0.9, 3), 0.042, 0.34, 2.6, 0.30, 0.010, body=0.55, wet=0.6, streak=0.4, clear=0.25)
    e.fill(everywhere, ground, lambda p: 2.2 + 1.0 * uneven(p, 0.8, 4), 0.030, 0.26, 0.9, 0.35, 0.012, False, body=0.7, wet=0.5, streak=0.5, clear=0.35, load=1.0)
    shapes = [  # where (shares of the canvas), half its size in metres, its turn, its colour and half the width of the brush
        (0.24, 0.36, 0.52, 0.080, -0.62, "yellow", 0.022), (-0.19, 0.44, 0.33, 0.115, 0.52, "orange", 0.022), (-0.12, 0.62, 0.40, 0.39, 0.09, "black", 0.028), (0.29, 0.75, 0.145, 0.150, 0.36, "red", 0.021),
        (-0.24, 0.17, 0.34, 0.026, 0.30, "blue", 0.011), (0.03, 0.15, 0.17, 0.026, 0.30 + math.pi / 2, "teal", 0.011), (0.13, 0.925, 0.52, 0.0045, -0.10, "black", 0.0045), (-0.41, 0.885, 0.085, 0.028, 0.80, "violet", 0.012),
        *((0.335 + 0.012 * k, 0.135 + 0.042 * k, 0.125 - 0.02 * k, 0.0065, -0.62, "black", 0.0062) for k in range(3)), (0.445, 0.545, 0.032, 0.034, 0.20, "black", 0.012),
    ]
    for x, z, wide, high, turn, tone, half in shapes:
        e.fill(tilted(x * w, z * h, wide, high, turn), tone, turn, half, 0.26, 3.0, 0.07, 0.045, edge=0.0016, tape=True, follow=high < 0.02, body=0.8, wet=0.25)
    black = tilted(-0.12 * w, 0.62 * h, 0.40, 0.39, 0.09)
    e.fill(black, "black", 0.09 + math.pi / 2, 0.026, 0.24, 1.6, 0.10, 0.09, False, 0.0016, True, False, body=0.7)
    e.craze(black, 0.016, "85765f", 0.35, 0.55, 0.30, 0.9)
    e.craze(black, 0.070, "a89a80", 0.5, 0.75, 0.55, 0.5)
    e.craze(tilted(0.24 * w, 0.36 * h, 0.52, 0.080, -0.62), 0.030, "6b5030", 0.3, 0.5, 0.25)
    e.craze(everywhere, 0.150, "8d8068", 0.25, 0.35, 0.30, 0.9)
    e.flaked(0.0016, "sand")
    e.signed(0.36 * w, 0.035 * h, 0.13, "night")


def circles(e: Easel) -> None:
    """Discs of light, each ring in quarters that answer each other."""
    w, h, rng = e.wide, e.high, e.rng
    pots = ["red", "sky", "yellow", "night", "orange", "teal", "cream", "wine", "green", "pink", "blue", "sand", "violet"]
    field = np.stack([rgb(t) for t in ("sand", "teal", "wine", "cream", "blue", "orange")])
    middle = (-0.24 * w, 0.60 * h)
    e.fill(everywhere, lambda p: field[np.floor((np.arctan2(p[:, 1] - middle[1], p[:, 0] - middle[0]) + 0.10 * uneven(p, 0.3, 4)) / (math.tau / 6) + e.seed).astype(int) % 6], around(*middle), 0.026, 0.24, 2.6, 0.22, 0.075, wet=0.3)
    for i, (x, z, r) in enumerate(((-0.24, 0.60, 0.35), (0.26, 0.36, 0.27), (0.10, 0.84, 0.13), (-0.36, 0.17, 0.14), (0.41, 0.78, 0.12))):
        x, z, r = x * w, z * h, r * h
        rings, turn = max(2, round(r / 0.095)), rng.uniform(0, 1.5)
        for k in range(rings):
            outer, inner = r * (1 - k / rings), r * (1 - (k + 1) / rings)
            for q in range(4):
                piece = common(circle(x, z, outer), lambda p, inner=inner: inner - np.hypot(p[:, 0] - x, p[:, 1] - z), wedge(x, z, turn + q * math.pi / 2, turn + (q + 1) * math.pi / 2))
                e.fill(piece, pots[(5 * i + 3 * k + 4 * q + e.seed) % 13], around(x, z), 0.24 * (outer - inner), min(0.20, 1.1 * outer), 3.0, 0.08, 0.075, edge=0.003, wet=0.2)
    e.signed(0.30 * w, 0.03 * h, 0.15, "wine")
    e.flaked(0.0008, "cream")


def bands(e: Easel) -> None:
    """The sun comes up over a harbour, in short and broad strokes."""
    w, h, rng = e.wide, e.high, e.rng
    sun, horizon = (0.17 * w, 0.725 * h), 0.52 * h

    def glow(p, big):
        return np.exp(-((np.hypot(p[:, 0] - sun[0], 1.25 * (p[:, 1] - sun[1])) / (big * h)) ** 2))

    def air(p):
        up = np.clip((p[:, 1] - horizon) / (h - horizon), 0, 1)
        drift = uneven(p * (1.0, 2.8) + (0, 0.25) * p[:, :1], 0.50, 21, 4)
        c = mixed(mixed("c39a7c", "8996a4", 1.25 * up**0.8), "66738a", 1.5 * drift - 0.05)
        c = mixed(c, "d9b98e", np.clip(-1.4 * drift - 0.05, 0, 0.7) * (0.35 + 0.65 * glow(p, 0.60)))
        return mixed(c, "d98f52", 0.80 * glow(p, 0.20))

    def water(p):
        deep = np.clip((horizon - p[:, 1]) / horizon, 0, 1)
        wave = uneven(p * (1.0, 5.5), 0.30, 22, 3)
        c = mixed(mixed("a2a39d", "41626b", 1.5 * deep**0.6), "263a4b", 1.5 * wave - 0.1)
        c = mixed(c, "9db0aa", -1.3 * wave - 0.15)
        return mixed(c, "cf8a55", 0.50 * np.exp(-(((p[:, 0] - sun[0]) / ((0.03 + 0.11 * deep) * w)) ** 2)))

    e.fill(lambda p: horizon - p[:, 1], air, lambda p: 0.14 * np.sin(4 * p[:, 0] / w) + 0.30 * uneven(p, 0.4, 7), 0.026, 0.21, 3.0, 0.22, 0.050, wet=0.35)
    e.fill(lambda p: horizon - 0.02 - p[:, 1], air, lambda p: 0.25 + 0.6 * uneven(p, 0.35, 8), 0.014, 0.12, 1.3, 0.30, 0.070, False, wet=0.3, load=1.0)
    e.fill(lambda p: p[:, 1] - horizon, water, lambda p: 0.10 * np.sin(17 * p[:, 0] / w + 9 * p[:, 1] / h), 0.020, 0.17, 3.0, 0.08, 0.065, wet=0.25)
    e.fill(lambda p: p[:, 1] - horizon + 0.015, water, lambda p: 0.12 * np.sin(23 * p[:, 0] / w - 7 * p[:, 1] / h), 0.009, 0.10, 1.2, 0.08, 0.110, False, load=1.05)
    coast = [(-0.52 * w, horizon - 0.012), (-0.52 * w, horizon + 0.070 * h), (-0.43 * w, horizon + 0.085 * h), (-0.37 * w, horizon + 0.052 * h), (-0.27 * w, horizon + 0.058 * h), (-0.20 * w, horizon + 0.028 * h), (-0.04 * w, horizon + 0.020 * h), (0.06 * w, horizon - 0.006)]
    e.fill(within(coast), lambda p: mixed("6f7787", "8b8792", 1.0 + 1.5 * p[:, 0] / w), 0.05, 0.012, 0.10, 3.0, 0.15, 0.05, clear=0.12)
    e.fill(within([(0.27 * w, horizon - 0.006), (0.30 * w, horizon + 0.030 * h), (0.40 * w, horizon + 0.038 * h), (0.52 * w, horizon + 0.060 * h), (0.52 * w, horizon - 0.010)]), "82828e", 0.05, 0.010, 0.10, 3.0, 0.15, 0.05, clear=0.2)
    for x, tall, lean in ((-0.455, 0.250, 0.02), (-0.410, 0.215, -0.03), (-0.335, 0.170, 0.04), (-0.300, 0.190, -0.02), (-0.235, 0.120, 0.03), (0.365, 0.130, -0.03), (0.425, 0.160, 0.02)):  # masts and chimneys in the haze
        e.line([(x * w, horizon - 0.06 * h), (x * w, horizon), ((x + lean * 0.3) * w, horizon + tall * h)], "5d6679", 0.0042, clear=0.30, load=1.1)
        e.line([((x - 0.035) * w, horizon + 0.62 * tall * h), ((x + 0.03 + lean) * w, horizon + 0.70 * tall * h)], "5d6679", 0.0026, clear=0.40, load=1.0)
    for x, z, big in ((-0.115, 0.335, 1.0), (0.075, 0.445, 0.55), (-0.285, 0.440, 0.42)):  # boats, and who stands in them
        x, z, big, dark = x * w, z * h, big * h, ("1f2733", "27303c", "2b2c38")
        s = np.linspace(-1, 1, 14)
        e.stroke(np.column_stack([x + 0.125 * big * s, z + 0.016 * big * s**2 - 0.006 * big]), 0.0125 * big * np.sqrt(1.06 - s**2) + 0.002, rgb(dark[0]), rgb(dark[1]), 1.6, 0.4)
        for dx, tall, fat in ((-0.030, 0.062, 0.011), (0.045, 0.044, 0.012)):
            e.stroke([(x + dx * big, z), (x + (dx + 0.004) * big, z + 0.55 * tall * big), (x + (dx + 0.006) * big, z + tall * big)], np.array([1.0, 0.95, 0.5]) * fat * big, rgb(dark[2]), rgb(dark[0]), 1.6, 0.4)
        e.line([(x - 0.085 * big, z - 0.045 * big), (x - 0.020 * big, z + 0.075 * big)], dark, 0.0022 * big + 0.001)
        for k in range(9):  # broken up below
            y = z - (0.022 + 0.012 * k) * big
            c = x + 0.05 * big * math.sin(2.7 * k)
            e.stroke([(c - 0.055 * big, y), (c, y - 0.003 * big), (c + 0.055 * big, y + 0.001)], (0.0065 - 0.0004 * k) * big, rgb("2c3d49"), rgb("3e5a63"), 1.15, 0.9)
    e.fill(circle(*sun, 0.040 * h), ("d0632f", "c9552b"), 0.35, 0.0095, 0.08, 4.0, 0.25, 0.05, edge=0.002, body=1.4, wet=0.0)
    e.fill(circle(sun[0] - 0.006, sun[1] + 0.006, 0.022 * h), ("d9793f", "d36c36"), 0.5, 0.0085, 0.05, 2.0, 0.3, 0.05, False, edge=0.002, body=1.6, wet=0.2)
    count = 85  # and what it does on the water
    deep = rng.uniform(0.0, 0.93, count) ** 1.2
    at = np.column_stack([sun[0] + rng.normal(0, 1, count) * (0.008 + 0.038 * deep) * w, horizon * (0.985 - deep)])
    long = (0.018 + 0.040 * deep) * rng.uniform(0.6, 1.3, count)
    t = np.linspace(-1, 1, 7)
    lines = np.stack([at[:, :1] + long[:, None] * t, at[:, 1:] + 0.08 * long[:, None] * np.sin(2.5 * t + rng.uniform(0, 6, (count, 1)))], axis=2)
    e.strokes(lines, 0.0032 + 0.0060 * deep, ("d27a42", "dba06c", "c9683a", "dcb488"), 0.05, body=1.4, wet=0.05)
    e.signed(-0.46 * w, 0.045 * h, 0.17, "night")


def arcs(e: Easel) -> None:
    """Quarters of circles in squares. Bare canvas is left between them, where the tape was."""
    w, h, rng = e.wide, e.high, e.rng
    pots, rows = ["red", "yellow", "blue", "teal", "pink", "orange", "black", "violet", "sky", "green"], 4
    size, bare = h / rows, 0.0022
    columns = math.ceil(w / size)
    for i in range(columns):
        for j in range(rows):
            x, z = -columns * size / 2 + i * size, j * size
            a, b, d = rng.choice(10, 3, replace=False)
            turn = int(rng.integers(4))
            cx, cz = x + size * (turn in (1, 2)), z + size * (turn in (2, 3))
            square = tilted(x + size / 2, z + size / 2, size / 2, size / 2, 0.0)
            rings = [(9.0, 0.95, pots[a] if rng.random() < 0.45 else "cream"), (0.95, 0.67, pots[b]), (0.67, 0.37, pots[d]), (0.37, 0.0, pots[b] if rng.random() < 0.5 else "cream")]
            for outer, inner, tone in rings:
                field = lambda p, o=outer * size, i=inner * size: np.max([square(p), np.hypot(p[:, 0] - cx, p[:, 1] - cz) - o, i - np.hypot(p[:, 0] - cx, p[:, 1] - cz)], axis=0) + bare
                e.fill(field, tone, around(cx, cz), 0.022, 0.20, 2.8, 0.06, 0.028, edge=0.0006, tape=True, follow=False, body=0.55, wet=0.35, rough=0.55)
    e.craze(everywhere, 0.110, "5a4a3c", 0.25, 0.35, 0.25, 0.9)
    e.flaked(0.0010, "sand")
    e.signed(0.36 * w, 0.025 * h, 0.12, "night")


def visage(e: Easel) -> None:
    """A woman with a hat, seen from the front and from the side at once."""
    h = e.high

    def at(points):
        return [(x * h, z * h) for x, z in points]

    profile = [(0.020, 0.860), (0.004, 0.770), (-0.014, 0.690), (0.006, 0.640), (-0.030, 0.570), (-0.078, 0.500), (-0.046, 0.476), (-0.020, 0.470), (-0.036, 0.436), (-0.014, 0.406), (-0.040, 0.376), (-0.010, 0.338), (-0.030, 0.286), (0.000, 0.228)]
    left = [(-0.100, 0.250), (-0.190, 0.345), (-0.238, 0.500), (-0.236, 0.660), (-0.170, 0.800), (-0.080, 0.850)]
    right = [(0.110, 0.258), (0.195, 0.365), (0.242, 0.520), (0.236, 0.690), (0.170, 0.810), (0.090, 0.852)]
    edge = lambda p: -0.13 * h + 0.05 * h * np.sin(4 * p[:, 1] / h) - p[:, 0]
    e.fill(lambda p: -edge(p), lambda p: mixed(mixed("blue", "teal", 0.5 + 1.2 * uneven(p, 0.4, 4)), "night", 0.2 + 0.9 * uneven(p, 0.7, 14)), lambda p: 1.25 + 0.5 * uneven(p, 0.6, 2), 0.034, 0.28, 2.8, 0.25, 0.10, wet=0.35)
    e.fill(edge, lambda p: mixed(mixed("orange", "sand", 0.4 + 1.2 * uneven(p, 0.4, 5)), "red", 0.2 + 0.9 * uneven(p, 0.6, 15)), lambda p: 0.6 + 0.6 * uneven(p, 0.6, 3), 0.034, 0.28, 2.8, 0.25, 0.09, wet=0.35)
    for i, x in enumerate((0.352, 0.440, 0.528)):  # sprigs on the paper of the wall behind
        for z in np.arange(0.300 + 0.065 * (i % 2), 1.02, 0.130):
            ways = np.array([1.57, 0.75, 2.40, -1.40])
            t = np.linspace(0.25, 1.0, 6)
            lines = np.array([(x * h, z * h)]) + np.stack([np.outer(np.cos(ways), t), np.outer(np.sin(ways), t)], axis=2) * 0.036 * h
            e.strokes(lines, np.tile(0.0085 * np.sin(np.linspace(0.5, 2.9, 6)), (4, 1)), ("wine", "wine", "red"), 0.10, clear=0.10, wet=0.25)
    dress = [(-0.62, -0.02), (-0.50, 0.075), (-0.36, 0.140), (-0.20, 0.182), (-0.100, 0.215), (0.010, 0.120), (0.120, 0.215), (0.24, 0.175), (0.38, 0.125), (0.52, 0.050), (0.62, -0.02)]
    e.fill(within(at(dress)), lambda p: mixed("violet", "wine", 0.4 + 1.4 * uneven(p, 0.18, 6)), lambda p: math.pi / 2 + 0.9 * p[:, 0] / h, 0.026, 0.24, 2.8, 0.15, 0.09, wet=0.25)
    for k in range(11):
        x = -0.50 + 0.10 * k
        e.line(at([(x, -0.01), (0.80 * x, 0.07), (0.62 * x, 0.145 - 0.10 * abs(x))]), ("yellow", "sand"), 0.0075)
    hair = [(-0.290, 0.300), (-0.335, 0.450), (-0.325, 0.640), (-0.270, 0.810), (-0.120, 0.930), (0.120, 0.935), (0.285, 0.800), (0.330, 0.620), (0.325, 0.420), (0.270, 0.230), (0.180, 0.215), (0.140, 0.330), (-0.150, 0.330), (-0.215, 0.225)]
    e.fill(rounded(at(hair)), ("night", "black", "black", "night"), around(0, 0.60 * h), 0.022, 0.34, 2.8, 0.10, 0.10, wet=0.2)
    for k in range(13):  # combed
        for side in (-1, 1):
            r = 0.246 + 0.0068 * k
            a = np.linspace(0.55, -0.72 - 0.012 * k, 9)
            e.line(at([(side * r * math.cos(b) * (1.02 + 0.05 * (b < -0.3)), 0.565 + 1.12 * r * math.sin(b)) for b in a]), ("wine", "blue", "sky") if k % 4 == 1 else ("wine", "blue", "night"), 0.0028, 0.10, load=1.0, dry=0.8)
    neck = within(at([(-0.092, 0.150), (-0.088, 0.330), (0.105, 0.330), (0.115, 0.150), (0.010, 0.085)]))
    e.fill(neck, lambda p: np.where(p[:, :1] < 0.01 * h, mixed("sand", "pink", 0.5 + uneven(p, 0.1, 31)), mixed("green", "teal", 0.4 + uneven(p, 0.1, 32))), 1.5, 0.018, 0.18, 3.0, 0.12, 0.06)
    shade = lambda p: np.clip(-1.0 - (p[:, 0] / h + 0.05) / 0.10 + 1.3 * uneven(p, 0.12, 33), 0, 1)
    e.fill(within(at([*profile, *left])), lambda p: mixed(mixed("pink", "cream", 0.42 + 0.8 * uneven(p, 0.20, 34)), "violet", 0.85 * shade(p)), lambda p: 1.5 + 1.8 * p[:, 0] / h, 0.021, 0.17, 3.4, 0.22, 0.045, wet=0.3)
    dark = lambda p: np.clip((p[:, 0] / h - 0.165 + 0.10 * (p[:, 1] / h - 0.5)) / 0.05 + 1.2 * uneven(p, 0.12, 35), 0, 1)
    e.fill(within(at([*profile, *right])), lambda p: mixed(mixed("yellow", "cream", 0.40 + 0.9 * uneven(p, 0.20, 36)), "green", 0.9 * dark(p)), lambda p: 1.6 + 1.8 * p[:, 0] / h, 0.021, 0.17, 3.4, 0.22, 0.050, wet=0.3)
    e.fill(within(at([(0.004, 0.640), (-0.030, 0.570), (-0.078, 0.500), (-0.040, 0.480), (0.012, 0.484), (0.030, 0.560)])), lambda p: mixed("cream", "yellow", 0.25 + uneven(p, 0.06, 37)), 1.1, 0.012, 0.10, 3.4, 0.10, 0.05)
    e.fill(circle(-0.142 * h, 0.430 * h, 0.046 * h), lambda p: mixed("red", "pink", np.hypot(p[:, 0] + 0.142 * h, p[:, 1] - 0.430 * h) / (0.050 * h)), 1.1, 0.013, 0.07, 2.4, 0.3, 0.05, False, 0.010, follow=False, wet=0.5, clear=0.20)
    hat = [(-0.292, 0.775), (-0.250, 0.900), (-0.150, 0.985), (0.00, 1.02), (0.150, 0.995), (0.245, 0.920), (0.300, 0.780), (0.160, 0.846), (0.010, 0.868), (-0.150, 0.842)]
    e.fill(within(at(hat)), lambda p: mixed(mixed("red", "wine", 0.3 + 1.3 * uneven(p, 0.14, 7)), "orange", 2.2 * uneven(p, 0.10, 38) - 0.5), lambda p: 1.2 * p[:, 0] / h, 0.024, 0.22, 3.0, 0.16, 0.07, wet=0.25)
    e.line(at([(-0.268, 0.805), (-0.140, 0.876), (0.010, 0.903), (0.155, 0.878), (0.276, 0.810)]), ("night", "blue"), 0.027, body=1.0)
    for k in range(12):  # a plume
        a, x = 2.2 - 0.12 * k, 0.215 - 0.016 * k
        e.line(at([(x, 0.862 + 0.004 * k), (x + 0.05 * math.cos(a), 0.905 + 0.05 * math.sin(a)), (x + 0.10 * math.cos(a - 0.5), 0.925 + 0.075 * math.sin(a - 0.3))]), ("yellow", "cream", "sand"), 0.0052, 0.08, load=1.15)
    for x, z, wide, tall, iris, tilt in ((-0.128, 0.598, 0.078, 0.032, "blue", 0.14), (0.120, 0.622, 0.086, 0.045, "green", -0.12)):
        rim = [(x + wide * math.cos(a), z + tilt * wide * math.cos(a) + tall * math.sin(a) * (1 - 0.35 * abs(math.cos(a)))) for a in np.arange(20) * math.tau / 20]
        lid, high = within(at(rim)), z + 0.16 * tall
        e.fill(lid, lambda p: mixed("white", "sky", 0.25 + uneven(p, 0.05, 39) + 1.2 * np.clip((p[:, 1] / h - high) / tall, 0, 1)), 0.1, 0.010, 0.09, 3.2, 0.15, 0.03)
        e.fill(common(circle((x - 0.006) * h, high * h, 0.94 * tall * h), lid), iris, lambda p: np.arctan2(p[:, 1] - high * h, p[:, 0] - (x - 0.006) * h), 0.0060, 0.05, 3.4, 0.15, 0.14)
        e.fill(common(circle((x - 0.006) * h, high * h, 0.46 * tall * h), lid), "black", 1.2, 0.0075, 0.04, 3.4, 0.1, 0.02)
        e.dots([[(x + 0.006) * h, (high + 0.010) * h]], [0.0042 * h], "white", rough=0.4)
        e.line(at([*rim, rim[0]]), "black", 0.0068, 0.02, load=1.6)
        e.line(at([(x - 1.10 * wide, z + 0.050 - tilt * wide), (x - 0.4 * wide, z + 0.082), (x + 0.5 * wide, z + 0.084), (x + 1.15 * wide, z + 0.056 + tilt * wide)]), "black", 0.0115, 0.02)
        for k in range(6):
            u = -0.75 + 0.30 * k
            e.line(at([(x + u * wide, z + 0.86 * tall), (x + 1.22 * u * wide, z + 1.50 * tall)]), "black", 0.0028, smooth=False)
    e.fill(within(at([(-0.092, 0.384), (-0.050, 0.413), (-0.016, 0.402), (0.018, 0.414), (0.080, 0.388), (0.000, 0.388)])), "wine", 0.0, 0.009, 0.09, 3.2, 0.15, 0.08)
    e.fill(within(at([(-0.092, 0.382), (0.000, 0.386), (0.080, 0.386), (0.036, 0.350), (-0.036, 0.348)])), lambda p: mixed("red", "pink", 0.2 + uneven(p, 0.05, 40)), 0.0, 0.010, 0.10, 3.2, 0.15, 0.07)
    for points, half in (([(-0.098, 0.386), (-0.010, 0.384), (0.086, 0.390)], 0.0045), (profile, 0.0078), ([profile[-1], *left], 0.0082), ([profile[-1], *right], 0.0082), ([(0.020, 0.555), (0.045, 0.500), (0.030, 0.470), (0.004, 0.474)], 0.0060), ([(-0.046, 0.492), (-0.034, 0.500), (-0.022, 0.492)], 0.0050)):
        e.line(at(points), ("black", "black", "night"), half, 0.05, load=1.3, dry=0.9, long=0.45)
    for k in range(6):  # shadow, as with a pen
        e.line(at([(-0.224 + 0.010 * k, 0.560 - 0.026 * k), (-0.178 + 0.010 * k, 0.520 - 0.026 * k)]), "night", 0.0030, smooth=False)
        e.line(at([(0.232 - 0.012 * k, 0.520 - 0.028 * k), (0.182 - 0.010 * k, 0.490 - 0.028 * k)]), "night", 0.0030, smooth=False)
    e.line(at([(0.252, 0.590), (0.290, 0.572), (0.288, 0.500), (0.254, 0.478)]), ("sand", "cream"), 0.014)
    e.line(at([(0.258, 0.572), (0.276, 0.556), (0.270, 0.512)]), "wine", 0.0040)
    e.line(at([(0.266 + 0.024 * math.sin(a), 0.420 + 0.032 * math.cos(a)) for a in np.linspace(0.2, 6.1, 14)]), ("yellow", "cream"), 0.0050, body=1.4)
    e.line(at([(-0.104, 0.216), (0.010, 0.120), (0.124, 0.216)]), ("cream", "white"), 0.0125, body=1.3)
    e.craze(everywhere, 0.150, "3a2a26", 0.25, 0.30, 0.25, 0.9)
    e.signed(0.40 * h, 0.030 * h, 0.21, "cream")


def splash(e: Easel) -> None:
    """Thrown, poured and left to run, on black."""
    w, h, rng = e.wide, e.high, e.rng
    e.fill(everywhere, lambda p: mixed("black", "night", 0.4 + 1.2 * uneven(p, 0.4, 7)), lambda p: 1.5 + 0.8 * uneven(p, 0.8, 2), 0.045, 0.40, 2.0, 0.5, 0.08, body=0.6, rough=0.55)
    pots = ["yellow", "white", "teal", "red", "sky", "orange", "cream"]
    e.pour(("teal", "wine", "blue", "violet"), 60, (0.8, 2.2), (0.0015, 0.009))
    for tone, count, thick in (("black", 40, 0.010), ("white", 55, 0.0060), ("yellow", 30, 0.0065), ("black", 30, 0.0070), ("red", 20, 0.0060), ("sky", 26, 0.0045), ("white", 45, 0.0028), ("cream", 14, 0.0075), ("black", 24, 0.0045)):
        e.pour(tone, count, (0.7, 2.6), (0.0006, thick))
    for i in range(16):  # where a whole ladle came down
        x, z, r, tone = rng.uniform(-0.45, 0.45) * w, rng.uniform(0.15, 0.95) * h, 0.062 * rng.uniform(0.2, 1.0) ** 1.8 + 0.008, pots[i % 7]
        if r > 0.024:  # it runs down
            for x1 in x + rng.uniform(-0.6, 0.6, rng.integers(1, 5)) * r:
                e.run(x1, z, rng.uniform(0.08, 0.50), rng.uniform(0.0022, 0.0044), tone)
        e.splat(x, z, r, tone)
    count = 1500
    at = np.column_stack([rng.uniform(-0.5, 0.5, count) * w, rng.uniform(0, 1, count) * h])
    e.dots(at, 0.0006 + 0.0065 * rng.uniform(0, 1, count) ** 6, pots)
    e.signed(-0.45 * w, 0.03 * h, 0.16, "cream")


def stripes(e: Easel) -> None:
    """Broad fields of thin colour from top to bottom, whose edges breathe, and what came on top of them later."""
    w, h, rng = e.wide, e.high, e.rng
    pots, x, i = ["wine", "red", "orange", "pink", "violet", "night", "red"], -w / 2, 0
    e.fill(everywhere, ("wine", "wine", "night"), math.pi / 2, 0.050, 0.60, 2.0, 0.06, 0.06, body=0.3, rough=0.62)
    while x < w / 2:
        wide = rng.uniform(0.05, 0.30)
        a, b = x + 0.004, x + wide - 0.004
        field = lambda p, a=a, b=b: np.maximum(a - p[:, 0], p[:, 0] - b) + 0.007 * uneven(p, 0.25, 8)
        for turn in range(3):
            e.fill(field, lambda p: mixed(pots[i % 7], pots[(i + 1) % 7], 0.12 + 0.35 * uneven(p * (1, 0.35), 0.35, 12 + turn)), math.pi / 2, min(0.050, 0.40 * wide), 1.9, 2.2, 0.02, 0.05, False, 0.004, body=0.35, clear=0.35, wet=0.4, load=1.35, dry=0.75, rough=0.62)
        x, i = x + wide, i + 1
    e.line([(-0.30 * w, -0.05 * h), (-0.06 * w, 0.50 * h), (0.18 * w, 1.05 * h)], "yellow", 0.021, 0.05, smooth=False, long=9.0, dry=0.35, body=1.1)
    e.line([(-0.293 * w, -0.05 * h), (-0.053 * w, 0.50 * h), (0.187 * w, 1.05 * h)], "c9ae74", 0.011, 0.05, smooth=False, long=9.0, load=1.0, dry=0.9, wet=0.3)
    ball = 0.27 * w, 0.30 * h
    e.fill(circle(*ball, 0.17 * h), lambda p: mixed(mixed("white", "sky", 0.10 + 0.6 * uneven(p, 0.20, 13)), "sand", 0.5 * uneven(p, 0.3, 14)), lambda p: 0.9 + 1.3 * uneven(p, 0.30, 15), 0.034, 0.24, 3.0, 0.20, 0.020, edge=0.006, follow=False, wet=0.35, streak=0.7)
    for x, z, long in ((0.16, 0.185, 0.21), (0.205, 0.150, 0.10), (0.31, 0.142, 0.17), (0.335, 0.150, 0.06), (0.385, 0.190, 0.12)):
        e.run(x * w, z * h, long, rng.uniform(0.0024, 0.0036), "white")
    e.signed(0.28 * w, 0.020 * h, 0.12, "sand")


# ---------------------------------------------------------------- canvases that somebody tore


class Cut(NamedTuple):
    """Of a knife, from one place to another. It is a little bent, and gapes."""

    start: tuple[float, float]
    end: tuple[float, float]
    bow: float
    gap: float

    def beside(self, p: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """How far along it places are, from 0 to 1, how far to its left in metres, and how open it is there, from 0 to 1."""
        way = np.subtract(self.end, self.start)
        long, q = math.hypot(*way), p - self.start
        u = q @ way / long**2
        lens = np.sin(math.pi * np.clip(u, 0, 1))
        return u, (q[:, 1] * way[0] - q[:, 0] * way[1]) / long - (self.bow + 0.0025 * np.sin(23 * u)) * lens, lens

    def rim(self, u: np.ndarray, side: int, more: float) -> np.ndarray:
        """Places beside its edge, to its left (1) or right (-1), and `more` away from it."""
        way, lens = np.subtract(self.end, self.start), np.sin(math.pi * u)
        off = (self.bow + 0.0025 * np.sin(23 * u)) * lens + side * (self.gap * lens**0.7 + more)
        return self.start + u[:, None] * way + off[:, None] * np.array([-way[1], way[0]]) / math.hypot(*way)

    def far(self, p: np.ndarray) -> np.ndarray:
        """From its edge, below zero where it is open."""
        u, v, lens = self.beside(p)
        return np.hypot(v, np.maximum(np.maximum(-u, u - 1), 0) * math.dist(self.start, self.end)) - self.gap * lens**0.7


def cuts(wide: float, high: float) -> list[Cut]:
    shares = ((-0.24, 0.84, 0.04, 0.36, 0.016, 0.010), (0.01, 0.90, 0.27, 0.43, -0.012, 0.012), (-0.34, 0.55, -0.21, 0.32, 0.008, 0.007))
    return [Cut((a * wide, b * high), (c * wide, d * high), bow, gap) for a, b, c, d, bow, gap in shares]


def loose(wide: float, high: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Where a corner has come off its stretcher and folds over: two places on that fold, and the way from it to the corner."""
    a, b = np.array([0.12 * wide, high]), np.array([wide / 2, 0.60 * high])
    return a, b, np.array([a[1] - b[1], b[0] - a[0]]) / math.dist(a, b)


def reverse(e: Easel) -> None:
    """The back of any of them: raw linen, brown with age but where the bars lay on it, with stains of water and glue."""
    down, along = (np.arange(n, dtype=np.float32) / FINE for n in e.size)
    rim = np.minimum(np.minimum(down, e.high - down)[:, None], np.minimum(along, e.wide - along))
    old = np.clip((rim - 0.058) / 0.006, 0, 1) * (0.75 + 0.20 * cloud(e.size, 420, e.rng, 4))
    e.colour *= 1.05 - 0.40 * old[..., None] * np.array([0.8, 1.0, 1.25])
    e.colour *= (1 - 0.35 * np.exp(-(((rim - 0.061) / 0.005) ** 2)) * (0.7 + 0.3 * cloud(e.size, 60, e.rng, 2)))[..., None]
    for _ in range(9):  # tide marks
        x, z, r = e.rng.uniform(-0.5, 0.5) * e.wide, e.rng.uniform(0, 1) * e.high, e.rng.uniform(0.05, 0.22)
        far = np.hypot(along - e.wide / 2 - x, (e.high - down)[:, None] - z) - r * (1 + 0.22 * cloud(e.size, 260, e.rng, 3))
        e.colour *= (1 - 0.08 * np.clip(-far / 0.02, 0, 1) - 0.17 * np.exp(-((far / 0.0045) ** 2)) * (far < 0.012))[..., None]
    e.colour *= (1 - 0.28 * np.clip(cloud(e.size, 15, e.rng, 3) - 1.9, 0, 1))[..., None]
    e.rough[:] = 0.95


def patina(e: Easel) -> None:
    """Not a picture but the skin of a column of bronze, unrolled: five pieces above each other with four sides each. It is
    brown and black where nobody touches it, bright along its edges, and green where water stood on a joint and ran down."""
    rng, down, along = e.rng, np.arange(e.size[0], dtype=np.float32)[:, None] / FINE, np.arange(e.size[1], dtype=np.float32) / FINE
    z, quarter = (e.high - down) / 0.5, 4 * along / e.wide
    joint, below = 0.5 * np.abs(z - np.round(z)), 0.5 * (np.ceil(z) - z)  # metres from the nearest one, and below the next
    corner = np.minimum(np.abs(quarter % 1 - 0.85), 1 - np.abs(quarter % 1 - 0.85)) * e.wide / 4
    big, mid, small = cloud(e.size, 330, rng, 6), cloud(e.size, 46, rng, 4), cloud(e.size, 5, rng, 2)

    def share(x, a, b):
        t = np.clip((x - a) / (b - a), 0, 1)
        return (t * t * (3 - 2 * t)).astype(np.float32)

    wear = np.exp(-(((0.25 - joint) / 0.010) ** 2)) + np.exp(-((corner / 0.007) ** 2)) + 0.5 * np.exp(-(((0.5 * z - 1.15) / 0.40) ** 2)) * share(big, -0.4, 1.2)
    bright = share(wear + 0.30 * mid + 0.16 * small, 0.45, 1.25)
    black = share(0.8 * big + 0.35 * mid + 0.22 * small, 0.1, 1.1)
    stripes = gaussian_filter1d(rng.normal(size=e.size[1]), 9, mode="wrap") * 5.6 + gaussian_filter1d(rng.normal(size=e.size[1]), 2.5, mode="wrap") * 1.5
    run = (stripes + 0.35 * mid) * np.exp(-below / 0.13) * (0.7 + 0.5 * np.sin(9 * np.round(z) + 7 * quarter))
    green = np.maximum(share(np.exp(-((joint / 0.008) ** 2)) + 0.35 * mid + 0.15 * small, 0.55, 1.3), share(run + 0.20 * small, 0.75, 1.5))
    pits = share(cloud(e.size, 7, rng, 2) + 0.35 * mid, 1.7, 2.2)
    e.colour, e.rough, e.metal = np.broadcast_to(rgb("6a4c2c"), e.colour.shape).copy(), np.full(e.size, 0.40, dtype=np.float32), np.ones(e.size, dtype=np.float32)
    for much, colour, rough, metal in ((black, "2c241c", 0.56, 0.75), (bright, "a07b46", 0.29, 1.0), (0.85 * pits, "231d17", 0.8, 0.3), (0.9 * green, "4a6657", 0.88, 0.0), (0.7 * green * share(small + mid, 0.6, 1.6), "7c9886", 0.92, 0.0)):
        e.colour += (rgb(colour) * (1 + 0.10 * mid[..., None]) - e.colour) * much[..., None]
        e.rough += (rough - e.rough) * much
        e.metal += (metal - e.metal) * much
    e.rough += 0.045 * small + 0.03 * mid
    e.thick = 0.030 * small + 0.10 * mid - 0.35 * pits + 0.10 * green * (1 + small)


DESIGNS = {"planes": (planes, "white"), "circles": (circles, "sand"), "bands": (bands, "sky"), "arcs": (arcs, "sand"), "face": (visage, "sand"), "splash": (splash, "black"), "stripes": (stripes, "wine"), "back": (reverse, "linen"), "bronze": (patina, "bronze")}
GROUNDS = {"arcs": "linen", "stripes": "linen", "back": "linen"}  # the others are on white
HANGING = [("face", 2.30, 1.95, 1, ""), ("circles", 1.70, 1.62, 1, ""), ("arcs", 1.70, 1.45, 4, ""), ("splash", 1.72, 1.70, 2, "cut"), ("stripes", 1.40, 1.60, 3, ""), ("bands", 1.70, 1.30, 2, ""), ("circles", 1.60, 1.50, 5, "loose"), ("back", 1.60, 1.50, 5, ""), ("back", 1.72, 1.70, 2, ""), ("bronze", 1.04, 2.50, 0, ""), ("planes", 1.90, 1.80, 0, "")]
EDITION = hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:8]


def _name(design: str, wide: float, high: float, seed: int, torn: str) -> str:
    return f"painted_{design}_{round(100 * wide)}x{round(100 * high)}_{seed}{torn and '_' + torn}_{EDITION}"


def _paint(design: str, wide: float, high: float, seed: int, torn: str, folder: Path, small: Path | None = None) -> None:
    """Paint one, and keep it in a folder. `small` is where a copy goes, as it looks under a lamp from the upper left."""
    from PIL import Image

    easel = Easel(wide, high, seed, GROUNDS.get(design, "white"))
    DESIGNS[design][0](easel)
    if torn == "cut":
        each = cuts(wide, high)
        easel.hurt(lambda p: np.min([cut.far(p) for cut in each], axis=0), 0.011)
    elif torn:
        a, _, way = loose(wide, high)
        easel.hurt(lambda p: np.abs((p - a) @ way - 0.012) - 0.002, 0.016)
    maps = easel.finished()
    draft = folder.with_name(f"{folder.name}.{os.getpid()}")
    draft.mkdir(parents=True, exist_ok=True)
    for name, picture in maps.items():
        Image.fromarray((255 * picture + 0.5).astype(np.uint8)).save(draft / f"{name}.jpg", quality=92, subsampling=0)
    mean = [float(k) for k in (maps["Diffuse"].astype(float) ** 2.2).mean(axis=(0, 1)) ** (1 / 2.2)]
    about = {"colour": "".join(f"{round(255 * k):02x}" for k in mean), "rough": round(float(maps["arm"][..., 1].mean()), 3), "metal": round(float(maps["arm"][..., 2].mean()), 3)}
    (draft / "about.json").write_text(json.dumps(about))
    if small:
        n, way = 2 * maps["nor_gl"] - 1, np.array([-0.45, 0.50, 1.0]) / 1.2055
        light = np.clip(n @ way, 0, 1) / way[2]
        shine = np.clip(n @ (way + (0, 0, 1)) / np.linalg.norm(way + (0, 0, 1)), 0, 1) ** 40 * (0.8 - maps["arm"][..., 1])
        seen = np.clip(maps["Diffuse"] ** 2.2 * light[..., None] * 1.25 + 0.10 * shine[..., None], 0, 1) ** (1 / 2.2)
        picture = Image.fromarray((255 * seen).astype(np.uint8))
        picture.resize((round(700 * wide), round(700 * high)), Image.Resampling.LANCZOS).save(small / f"{design}_{seed}.jpg", quality=90)
        picture.crop((round(0.45 * easel.size[1]), round(0.30 * easel.size[0]), round(0.45 * easel.size[1]) + 700, round(0.30 * easel.size[0]) + 500)).save(small / f"{design}_{seed}_near.jpg", quality=90)
    try:
        draft.rename(folder)
    except OSError:  # somebody else was faster
        shutil.rmtree(draft)


@cache
def painted(design: str, wide: float, high: float, seed: int, torn: str = "") -> Paint:
    """What lies on a canvas. It is painted now if nobody has done that before. `torn` is "", "cut" or "loose"."""
    name = _name(design, wide, high, seed, torn)
    folder, about = ROOT / "made" / name, {"colour": PIGMENTS[DESIGNS[design][1]], "rough": 0.5, "metal": float(design == "bronze")}
    try:
        if ROOT.exists() and not folder.exists():
            _paint(design, wide, high, seed, torn, folder)
        about = json.loads((folder / "about.json").read_text())
    except OSError:  # there are no photographs on this computer, or no place to keep ours: then it is drawn in one colour
        pass
    files = {key: f"made/{name}/{file}.jpg" for key, file in (("diffuse", "Diffuse"), ("normal", "nor_gl"), ("arm", "arm"))}
    if known()["surfaces"]:
        known()["surfaces"][name] = {**files, **about, "wide": [wide, high]}
    return real(name, about["colour"], lay="own")


def main() -> None:
    from concurrent.futures import ProcessPoolExecutor

    small = Path(sys.argv[1])
    small.mkdir(parents=True, exist_ok=True)
    some = [row for row in HANGING if len(sys.argv) < 3 or row[0] in sys.argv[2:]]
    with ProcessPoolExecutor(8) as pool:
        for job in [pool.submit(_paint, *row, ROOT / "made" / _name(*row), small) for row in some]:
            job.result()
    print(len(some), "pictures painted, edition", EDITION)


if __name__ == "__main__":
    main()
