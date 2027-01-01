"""What is seen on the screens, the boards and the labels of the dark museum: a very old film, sculptures before a video camera,
the card of a café. The computer draws it, with the grain, the lines and the chalk that make such things look as they do, and
keeps it among the photographs of haul.stuff. Where there are no photographs a picture is a plain colour.

    python -m haul.places.museum_prints OUT.jpg       draws all of them, and shows them on one sheet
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

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, zoom

from haul.hardware import bent
from haul.paint import Paint
from haul.places.museum_art import swell
from haul.places.museum_paintings import cloud, linen, rgb
from haul.places.station_rooms import LINES
from haul.shapes import bounds
from haul.stuff import ROOT, known, real, scan


def hump(x, at, wide) -> np.ndarray:
    return np.exp(-(((x - at) / wide) ** 2))


def toned(light: np.ndarray, codes, at) -> np.ndarray:
    """A picture in grey, brought to the colours of a film or a tube: from dark to light."""
    tones = np.stack([rgb(code) for code in codes])
    return np.stack([np.interp(light, at, tones[:, k]) for k in range(3)], axis=2)


def hairs(size, roots, tips, sag, fat) -> np.ndarray:
    """Where many strokes are, which get thinner from their roots to their tips and are bent by `sag`. All in points of the picture."""
    from PIL import Image, ImageDraw

    high, wide = size
    picture = Image.new("L", (2 * wide, 2 * high))
    draw, t = ImageDraw.Draw(picture), np.linspace(0, 1, 9)[:, None]
    for a, b, c, half in zip(roots, tips, sag, fat):
        p = 2 * (a + (b - a) * t + 4 * c * t * (1 - t))
        way = np.gradient(p, axis=0)
        side = np.column_stack([-way[:, 1], way[:, 0]]) / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-6) * half * (1.06 - t)
        draw.polygon([tuple(q) for q in np.vstack([p + side, (p - side)[::-1]])], fill=255)
    return np.asarray(picture.resize((wide, high), Image.Resampling.BOX), dtype=np.float32) / 255


def photographed(name: str, size, metres: float) -> np.ndarray:
    """The light and dark of a photographed surface, around 1, repeated over a picture that is so many metres wide."""
    from PIL import Image

    about = known()["surfaces"][name]
    tile = round(about["wide"][0] / metres * size[1])
    with Image.open(ROOT / about["diffuse"]) as file:
        grey = np.asarray(file.convert("L").resize((tile, tile), Image.Resampling.BOX), dtype=np.float32)
    return np.tile(grey / grey.mean(), (size[0] // tile + 1, size[1] // tile + 1))[: size[0], : size[1]]


def relief(rise: np.ndarray) -> np.ndarray:
    """Which way a surface faces that rises so many points of its picture."""
    down, along = np.gradient(rise)
    facing = np.stack([-along, down, np.ones_like(down)], axis=2)
    return facing / np.linalg.norm(facing, axis=2, keepdims=True) / 2 + 0.5


def onto(colour: np.ndarray, code: str, share) -> np.ndarray:
    """Another colour laid over a picture, as much of it as `share` says."""
    return colour + (rgb(code) - colour) * np.clip(share, 0, 1)[..., None]


# ---------------------------------------------------------------- the film


def eye(rng) -> np.ndarray:
    """A still from a film without sound that has gone blue. An eye looks at whoever comes in."""
    high, wide = 896, 1536
    x, y = np.meshgrid(np.linspace(-1.714, 1.714, wide, dtype=np.float32), np.linspace(1, -1, high, dtype=np.float32))
    size = high, wide

    def points(px, py) -> np.ndarray:
        return np.column_stack([(np.asarray(px) / 3.428 + 0.5) * wide, (0.5 - np.asarray(py) / 2) * high])

    def lids(at):
        t = np.clip((at + 1.26) / 2.50, 0, 1)
        return -0.20 + 0.20 * t + 0.66 * np.maximum(np.sin(math.pi * t**0.88), 0) ** 0.80, -0.20 + 0.20 * t - 0.36 * np.maximum(np.sin(math.pi * t**1.12), 0) ** 0.85, t

    over, under, t = lids(x)
    arch = np.maximum(np.sin(math.pi * t), 0)
    big, fine = cloud(size, 260, rng, 4), cloud(size, 5, rng, 2)
    skin = 0.49 + 0.035 * big + 0.022 * fine + 0.13 * hump(y, over + 0.38, 0.17) - 0.16 * swell(-x, 0.9, 1.7) + 0.05 * swell(x, 0.8, 1.6)
    crease, ends = over + 0.10 + 0.07 * arch, swell(arch, 0.0, 0.30)
    skin -= (0.30 * hump(y, crease, 0.018) + 0.15 * hump(y, crease + 0.05, 0.07) - 0.12 * hump(y, over + 0.055, 0.035) * arch) * ends
    for drop, deep, broad in ((0.15, 0.13, 0.020), (0.28, 0.09, 0.030), (0.46, 0.06, 0.050)):
        skin -= deep * hump(y, under - drop * (0.5 + 0.5 * arch), broad) * swell(arch, 0.1, 0.6)
    skin += (0.17 * hump(y, under - 0.022, 0.014) - 0.20 * hump(y, over, 0.022)) * ends

    # The eye itself
    r, a = np.hypot(x - 0.02, y - 0.12), np.arctan2(y - 0.12, x - 0.02)
    fibres = gaussian_filter(rng.normal(size=(48, 900)), (7, 0.9), mode=("nearest", "wrap"))
    fibre = map_coordinates(fibres / fibres.std(), [np.clip(r / 0.52, 0, 1) * 47, a / math.tau % 1 * 899], order=1)
    iris = (0.36 + 0.09 * fibre + 0.13 * hump(r, 0.25, 0.045) + 0.18 * swell(0.12 - y, -0.1, 0.5)) * (1 - 0.78 * swell(r, 0.40, 0.53))
    veins = np.clip(1 - np.abs(cloud(size, 110, rng, 3)) / 0.05, 0, 1) * swell(np.abs(x), 0.55, 1.2)
    ball = iris + (0.82 - 0.11 * x * x + 0.02 * big - 0.12 * veins - iris) * swell(r, 0.485, 0.540)
    ball *= 0.03 + 0.97 * swell(r, 0.190, 0.215)
    ball *= 1 - 0.62 * np.exp(-np.maximum(over - y, 0) / 0.13) - 0.25 * np.exp(-np.maximum(y - under, 0) / 0.05)
    ball += (0.50 - ball) * np.exp(-(((x + 1.17) / 0.11) ** 2) - ((y + 0.17) / 0.09) ** 2)
    across, up = (x + 0.16 + 0.12 * (y - 0.30)) / 0.10, (y - 0.30) / 0.13  # a window is seen in it
    pane = swell(1 - np.abs(across), 0, 0.12) * swell(1 - np.abs(up), 0, 0.10) * swell(np.abs(across), 0.03, 0.10) * swell(np.abs(up + 0.1), 0.02, 0.08)
    ball += (0.97 - ball) * 0.9 * pane + 0.14 * np.exp(-((x - 0.24) ** 2 + (y + 0.10) ** 2) / 0.006)
    light = skin + (ball - skin) * swell(over - y, -0.006, 0.010) * swell(y - under, -0.006, 0.010) * (t > 0) * (t < 1)

    # Lashes and a brow
    s = rng.uniform(0.05, 0.985, 130)
    px, scale = -1.26 + 2.50 * s, high / 2
    top, low, _ = lids(px)
    way, long = np.radians(np.interp(s, (0, 0.5, 1), (130, 88, 36)) + rng.normal(0, 7, 130)), np.interp(s, (0, 0.3, 0.8, 1), (0.16, 0.26, 0.34, 0.26)) * rng.uniform(0.7, 1.15, 130)
    dark = hairs(size, points(px, top + 0.004), points(px + long * np.cos(way), top + long * np.sin(way)), np.column_stack([0.10 * long * np.cos(way), 0.13 * long]) * scale, rng.uniform(2.2, 3.4, 130))
    s = rng.uniform(0.14, 0.97, 80)
    px = -1.26 + 2.50 * s
    low = lids(px)[1]
    way, long = np.radians(np.interp(s, (0, 0.5, 1), (-128, -92, -42)) + rng.normal(0, 10, 80)), rng.uniform(0.07, 0.15, 80)
    dark = np.maximum(dark, 0.8 * hairs(size, points(px, low - 0.02), points(px + long * np.cos(way), low - 0.02 + long * np.sin(way)), np.column_stack([0.05 * long, -0.12 * long]) * scale, rng.uniform(1.2, 2.0, 80)))
    px = rng.uniform(-1.25, 1.45, 900)
    s = (px + 1.25) / 2.70
    py = 0.86 + 0.10 * np.sin(math.pi * s**0.8) + rng.normal(0, 0.050, 900) * np.interp(s, (0, 0.3, 1), (1.3, 1.0, 0.45))
    way, long = np.radians(np.interp(s, (0, 0.35, 1), (62, 24, -22)) + rng.normal(0, 9, 900)), rng.uniform(0.10, 0.22, 900)
    dark = np.maximum(dark, 0.75 * hairs(size, points(px, py), points(px + long * np.cos(way), py + long * np.sin(way)), np.zeros((900, 2)), rng.uniform(1.2, 2.3, 900)))
    return worn_film(light * (1 - 0.92 * dark), rng)


def worn_film(light: np.ndarray, rng) -> np.ndarray:
    """What happens to a strip of film: it gets grain, scratches and dust, and its picture was always darker towards the corners."""
    from PIL import Image, ImageDraw

    high, wide = light.shape
    y, x = np.mgrid[-1 : 1 : high * 1j, -1 : 1 : wide * 1j]
    light = np.clip((gaussian_filter(light, 1.2) - 0.09) * 1.22, 0, 1) ** 1.12
    light *= 1 - 0.50 * swell(0.50 * x * x + 0.42 * y * y, 0.05, 0.95)
    light += gaussian_filter(rng.normal(size=light.shape), 0.9) * 0.15
    columns = np.arange(wide)
    for k in range(9):
        at = rng.uniform(0, wide) + np.cumsum(rng.normal(0, 0.10, high))
        there = np.clip(3 * gaussian_filter1d(rng.normal(size=high), 60) * 14 + 0.4, 0, 1) * (0.32 if k % 3 else -0.35)
        light += there[:, None] * hump(columns, at[:, None], 0.9)
    specks = Image.new("L", (wide, high), 128)
    draw = ImageDraw.Draw(specks)
    for k in range(90):
        cx, cy, big = rng.uniform(0, wide), rng.uniform(0, high), rng.uniform(0.8, 3.2) ** 1.5
        draw.polygon([(cx + big * rng.uniform(0.4, 1.3) * math.cos(b), cy + big * rng.uniform(0.4, 1.3) * math.sin(b)) for b in np.linspace(0, math.tau, 8)[:-1]], fill=255 if k % 3 else 0)
    line = np.array([(0.93, 1.0), (0.90, 0.93), (0.915, 0.86), (0.88, 0.82), (0.875, 0.86)]) * (wide, high)  # a hair in the gate
    draw.line([tuple(p) for p in bent(line, 40, 8)], fill=0, width=3, joint="curve")
    light += (np.asarray(gaussian_filter(np.asarray(specks, dtype=np.float32), 0.7)) / 128 - 1) * 0.55
    rim = np.minimum((1 - np.abs(x)) * 1.714, 1 - np.abs(y)) + 0.006 * cloud(light.shape, 40, rng, 3)
    light *= swell(rim, 0.012, 0.045)
    return toned(light, ("04070d", "26475f", "7fb2c6", "eaf8ff"), (0.0, 0.32, 0.68, 1.0))


# ---------------------------------------------------------------- televisions

TUBES = {  # who is seen, how far turned, how much of the height, and where the middle of that is, and the tones of the picture
    "pink": ("marble_bust_01", 0.25, 0.62, 0.66, ("14040c", "b0366e", "f07ab0", "ffe9f3")),
    "blue": ("marble_bust_01", -0.85, 0.70, 0.64, ("03081a", "1f4fae", "6fa2f2", "eaf3ff")),
    "green": ("lion_head", 0.20, 1.10, 0.50, ("021008", "1f7a48", "5ccf8c", "e6fff0")),
    "amber": ("horse_head", 0.75, 1.10, 0.50, ("120802", "a05e1c", "eaa84c", "fff3dc")),
}


def portrait(name: str, turn: float, tall: float, up: float, rng) -> np.ndarray:
    """A sculpture before a video camera, in a lamp from the side: 240 lines of 320 points. `tall` is how much of its height is
    seen, and `up` where the middle of that is."""
    model = scan(name, back=False)
    low, high = bounds(model)
    turned = np.array([[math.cos(turn), -math.sin(turn), 0], [math.sin(turn), math.cos(turn), 0], [0, 0, 1.0]])
    points, normals = [], []
    for mesh, _ in model:
        v, f, n = np.asarray(mesh[0]) @ turned.T, np.asarray(mesh[1]), np.asarray(mesh.normals) @ turned.T
        area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
        some = f[rng.choice(len(f), 900000 // len(model), p=area / area.sum())]
        a, b = rng.uniform(size=(2, len(some), 1))
        a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
        points.append(v[some[:, 0]] * (1 - a - b) + v[some[:, 1]] * a + v[some[:, 2]] * b)
        normals.append(n[some[:, 0]] * (1 - a - b) + n[some[:, 1]] * a + n[some[:, 2]] * b)
    p, n = np.concatenate(points), np.concatenate(normals)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    scale = 240 / (tall * (high[2] - low[2]))
    column, row = (160 - p[:, 0] * scale).astype(int), (120 - (p[:, 2] - up * (high[2] - low[2])) * scale).astype(int)
    light = 0.08 + 0.78 * np.maximum(n @ (0.52, 0.62, 0.58), 0) + 0.20 * np.maximum(n @ (-0.9, 0.2, 0.3), 0) ** 2
    seen = np.flatnonzero((column >= 0) & (column < 320) & (row >= 0) & (row < 240))
    seen = seen[np.argsort(p[seen, 1], kind="stable")]  # the nearest come last
    picture, there = np.zeros((240, 320)), np.zeros((240, 320))
    picture[row[seen], column[seen]], there[row[seen], column[seen]] = light[seen], 1
    near = gaussian_filter(there, 1.0)
    filled = np.where(there > 0, picture, gaussian_filter(picture, 1.0) / np.maximum(near, 1e-6))
    cover = np.where(there > 0, 1, near > 0.35)
    ground = 0.10 + 0.06 * np.linspace(0, 1, 240)[:, None] + 0.03 * cloud((240, 320), 80, rng, 2)
    return ground + (filled - ground) * gaussian_filter(cover.astype(float), 0.7)


def broadcast(kind: str, rng) -> np.ndarray:
    """What a television of long ago shows."""
    if kind == "bars":
        codes = ("b4b4b4", "b0ae14", "16aeb0", "18ac1c", "ac18ae", "ae1a16", "1a18a8")
        signal = np.repeat(np.stack([rgb(c) for c in codes])[np.arange(320) * 7 // 320][None], 240, axis=0)
        signal[160:176] = np.stack([rgb(c) for c in ("1a18a8", "101010", "ac18ae", "101010", "16aeb0", "101010", "b4b4b4")])[np.arange(320) * 7 // 320]
        signal[176:] = np.stack([rgb(c) for c in ("0c2440", "f0f0f0", "2a0c50", "101010", "0a0a0a", "1c1c1c")])[np.arange(320) * 6 // 320]
    elif kind == "snow":
        noise = gaussian_filter1d(rng.uniform(size=(240, 320)), 0.6, axis=1)
        noise = np.clip(0.40 + (noise - 0.5) * 2.4 + 0.05 * cloud((240, 320), 60, rng, 2), 0, 1) + 0.25 * hump(np.arange(240), 150, 9)[:, None]
        signal = noise[..., None] * (0.86, 0.95, 1.05)
    else:
        name, turn, tall, up, codes = TUBES[kind]
        light = portrait(name, turn, tall, up, rng)
        signal = toned(np.clip(1.05 * light, 0, 1), codes, (0.0, 0.35, 0.68, 1.0))
    return tube(signal.astype(np.float32), rng)


def tube(signal: np.ndarray, rng) -> np.ndarray:
    """As a picture tube shows it: soft, in lines, with a ghost beside everything and a bar that rolls, and darker to its round corners."""
    grey = signal @ (0.30, 0.59, 0.11)
    colour = gaussian_filter(signal - grey[..., None], (0.6, 3.0, 0))
    grey = gaussian_filter1d(grey, 0.8, axis=1)
    grey = grey + 0.12 * np.roll(grey, 7, axis=1) - 0.05 * np.roll(grey, -3, axis=1)
    rows = np.arange(240)
    shown_ = (grey[..., None] + 1.1 * colour + rng.normal(0, 0.05, (240, 320, 1))) * (1 - 0.20 * hump(rows, 92, 20))[:, None, None]
    slip = 0.8 * np.sin(rows / 31) + 6.0 * hump(rows, 208, 2.5) + rng.normal(0, 0.22, 240)
    v, u = np.mgrid[-1:1:720j, -1:1:960j]
    row, column = (v * (1 + 0.045 * u * u) * 0.5 + 0.5) * 239, (u * (1 + 0.035 * v * v) * 0.5 + 0.5) * 319
    column = column + np.interp(row, rows, slip)
    out = np.stack([map_coordinates(shown_[..., k], [row, column], order=1, mode="nearest") for k in range(3)], axis=2)
    out = np.clip(out, 0, 1) * (0.80 + 0.20 * np.cos(math.tau * row))[..., None]
    out = out + 0.40 * gaussian_filter(out, (10, 10, 0))
    dim = (1 - 0.34 * (u * u + v * v) / 2) * (1 - swell(np.abs(u) ** 9 + np.abs(v) ** 9, 0.70, 1.0))
    return np.clip(out, 0, 1) * dim[..., None]


# ---------------------------------------------------------------- cloth and steel


def cloth(rng) -> dict[str, np.ndarray]:
    """A sheet of unbleached linen, spread out, that has lain over many things. It keeps the creases of where it was folded. What
    lay on top is grey with dust, its hem is brown from the floor, and somebody has painted a wall beside it."""
    from PIL import Image, ImageDraw

    n = 1800
    size, y, x = (n, n), *np.mgrid[1 : -1 : n * 1j, -1 : 1 : n * 1j].astype(np.float32)
    rim, far = np.minimum(1 - np.abs(x), 1 - np.abs(y)), np.hypot(x, y)
    big, mid, small = cloud(size, 520, rng, 4), cloud(size, 90, rng, 4), cloud(size, 6, rng, 2)
    slubs = sum(gaussian_filter1d(gaussian_filter1d(rng.normal(size=size), 24, axis=k), 0.7, axis=1 - k) for k in (0, 1))  # threads that are thicker for a while
    slubs /= slubs.std()
    rise, fold = 0.06 * linen(size, rng, 3.0) + 0.05 * slubs, np.zeros(size, dtype=np.float32)
    for k in range(-3, 4):  # folded three times each way
        for across, along, turn in ((x, y, 1), (y, x, 2)):
            strong = np.clip(0.55 + 0.5 * cloud((n, 1), 260, rng, 3), 0.1, 1.3)
            strong = strong if turn == 1 else strong.T
            off = np.abs(across - 0.25 * k - 0.0016 * mid) * n / 2
            fold += strong * np.exp(-off / 2.2)
            rise += (1 if (k + turn) % 2 else -1) * strong * 3.4 * np.exp(-off / 7)
    for wide, high in ((280, 7.0), (140, 2.4)):  # crumpled: sharp ridges between soft hollows
        ridge = np.abs(cloud(size, wide, rng, 1))
        rise -= high * np.minimum(ridge, 0.9) ** 0.85
        fold += 0.20 * np.exp(-ridge / 0.02)
    hem = 0.024
    rise += 1.6 * swell(hem - rim, -0.003, 0.0015) - 1.2 * hump(rim, hem - 0.003, 0.0014)
    stitches = hump(rim, hem - 0.004, 0.0012) * (np.sin(math.tau * np.where(1 - np.abs(x) < 1 - np.abs(y), y, x) * 150) > -0.2)
    dirt = 0.85 * np.exp(-np.maximum(rim + 0.05 * mid, 0) / 0.085) + 0.22 * swell(big + 0.25 * mid, 1.1, 2.8) + 0.09 * np.clip(fold, 0, 2) + 0.35 * hump(rim, hem, 0.003)
    colour = rgb("aaa08d") * (1 + 0.030 * big + 0.012 * small + 0.022 * slubs)[..., None]
    colour = onto(colour, "8b867c", 0.62 * swell(0.55 - far + 0.09 * big, 0.0, 0.55))
    colour = onto(colour, "57493a", 0.80 * dirt)
    for k in range(7):  # where it got wet and dried again
        a, b, r = rng.uniform(-0.85, 0.85), rng.uniform(-0.85, 0.85), rng.uniform(0.05, 0.17)
        out = np.hypot(x - a, y - b) - r * (1 + 0.20 * mid + 0.15 * big)
        colour = onto(colour, "7a6447", 0.20 * swell(-out, 0, 0.03) + 0.42 * np.exp(-((out / 0.006) ** 2)))
    for code, at, spread, count in (("c2c0b8", (0.42, -0.30), 0.16, 46), ("53606a", (-0.55, 0.36), 0.12, 26), ("8c6a3c", (-0.18, -0.62), 0.10, 18)):
        drops = Image.new("L", size)
        draw = ImageDraw.Draw(drops)
        for _ in range(count):
            (a, b), r = (np.array(at) + rng.normal(0, spread, 2) + 1) * n / 2, 1.4 * rng.lognormal(0.3, 0.65)
            draw.ellipse([a - r, b - r * rng.uniform(0.8, 1.6), a + r, b + r], fill=255)
        mark = gaussian_filter(np.asarray(drops, dtype=np.float32) / 255, 0.8)
        colour, rise = onto(colour, code, 0.85 * mark), rise + 0.5 * mark
    colour = onto(colour, "6d6252", 0.55 * stitches)
    return {"picture": colour, "normal": relief(gaussian_filter(rise, 0.7)), "arm": np.dstack([1 - 0.25 * np.clip(fold, 0, 1), np.full(size, 0.94), np.zeros(size)])}


WOOL = (1.76, 0.88)  # metres: how large the cover of a soft cube is, cut open


def wool(rng) -> dict[str, np.ndarray]:
    """That cover: its four sides next to each other, 0.4 m high, from the middle of one of them on, and above them on the left its
    lid, which begins at 0.43 m. It is grey, for cubes of any colour. It pulls at its seams, shoes have been at its foot, and there is lint on it."""
    from PIL import Image, ImageDraw

    size = high, wide = 880, 1760  # 1000 points for each metre
    z, x = np.meshgrid((high - 0.5 - np.arange(high)) / 1000, (np.arange(wide) + 0.5) / 1000, indexing="ij")
    loops, big, mid, small = photographed("wool_boucle", size, WOOL[0]), cloud(size, 260, rng, 4), cloud(size, 50, rng, 3), cloud(size, 8, rng, 2)
    lid, across = z > 0.42, (x + 0.22) % 0.44
    upright = np.where(lid, np.minimum(x, 0.44 - x), np.minimum(across, 0.44 - across))  # how far it is to the seams that stand upright here, and to those that lie
    level = np.where(lid, np.minimum(z - 0.43, 0.87 - z), np.minimum(z - 0.022, 0.379 - z))
    seam = np.maximum(np.minimum(upright, level), 0)
    waves = [cloud((n, 1), 26, rng, 2) for n in (wide, high)]
    pull = waves[0].T * np.exp(-np.maximum(level, 0) / 0.030) + waves[1] * np.exp(-np.maximum(upright, 0) / 0.030)
    sat = np.exp(-(((x - 0.22) / 0.13) ** 2) - ((z - 0.65) / 0.13) ** 2) * lid  # where people sit
    crease = np.exp(-np.abs(cloud(size, 190, rng, 1)) / 0.035) * np.where(lid, 0.8, 0.35)
    foot = np.exp(-z / 0.045) * (1 + 0.35 * mid)
    shoes = Image.new("L", (wide, high))
    for _ in range(26):
        a, b, long = rng.uniform(0, wide), high - rng.uniform(30, 210), rng.uniform(20, 110)
        ImageDraw.Draw(shoes).line([(a, b), (a + long, b + rng.normal(0, 16))], fill=int(rng.uniform(70, 200)), width=int(rng.integers(3, 11)))
    shoes = gaussian_filter(np.asarray(shoes, dtype=np.float32) / 255, 2.5) * swell(small, -1.2, 0.8)
    roots, way = rng.uniform((0, 0), (wide, high), (420, 2)), rng.uniform(0, math.tau, 420)
    lint = hairs(size, roots, roots + (rng.uniform(5, 22, 420) * (np.cos(way), np.sin(way))).T, rng.normal(0, 4, (420, 2)), np.full(420, 0.55))
    colour = rgb("85827c") * (0.52 + 0.48 * loops)[..., None] * (1 + 0.05 * big + 0.05 * mid)[..., None]
    colour = onto(colour, "a9a69e", 0.28 * sat * (0.7 + 0.3 * mid) + 0.40 * np.exp(-seam / 0.005) * swell(mid, -0.8, 1.2))
    colour = onto(colour, "2b2823", 0.62 * np.clip(foot, 0, 1.1) + 0.42 * shoes + 0.30 * hump(seam, 0.009, 0.005) + 0.16 * crease)
    for _ in range(6):  # something was spilled
        a, b, r = rng.uniform(0, wide) / 1000, rng.choice([0.65, 0.65, 0.25]) + rng.normal(0, 0.09), rng.uniform(0.015, 0.05)
        out = np.hypot(x - a, z - b) - r * (1 + 0.22 * mid + 0.1 * big)
        colour = onto(colour, "3d3830", 0.20 * swell(-out, 0, 0.012) + 0.34 * np.exp(-((out / 0.003) ** 2)))
    colour = onto(colour, "c9c6bd", 0.75 * lint)
    rise = 1.8 * gaussian_filter(loops, 0.8) + 2.6 * pull - 3.0 * crease + 0.6 * lint
    return {"picture": colour, "normal": relief(rise), "arm": np.dstack([1 - 0.40 * np.exp(-seam / 0.006), np.full(size, 0.93), np.zeros(size)])}


SLAT = 0.0915  # how high each slat of the gate is. The first begins 0.11 m above the floor


def gate(rng) -> dict[str, np.ndarray]:
    """The slats of a gate of galvanised steel. Dust and rain have run down from every joint, rust sits where water stands, trolleys
    have rubbed along it, and once somebody has brushed a warning on it."""
    from PIL import Image, ImageDraw

    size = high, wide = 1320, 1440  # 600 points for each metre
    z = ((np.arange(high)[::-1] + 0.5) / 600)[:, None]
    slat = np.maximum((z - 0.110) / SLAT, -0.999)
    number, up = np.floor(slat).astype(int) + 1, slat % 1
    joint = np.exp(-((np.minimum(up, 1 - up) / 0.055) ** 2))
    steel, big, mid, small = photographed("CorrugatedSteel005", size, 2.4), cloud(size, 420, rng, 3), cloud(size, 60, rng, 3), cloud(size, 5, rng, 2)
    runs = gaussian_filter1d(rng.normal(size=(number.max() + 1, wide)), 3.0, axis=1) * 3.2 + gaussian_filter1d(rng.normal(size=wide), 14) * 3.4
    streaks = swell(runs[number[:, 0]] + 0.35 * mid, 0.7, 2.6) * np.exp(-(1 - up) / 0.55)
    dirt = 0.42 * swell(big + 0.4 * mid, -0.6, 1.9) + 0.55 * streaks + 0.55 * np.exp(-z / 0.22) + 0.65 * joint
    rust = swell(1.05 * np.exp(-z / 0.13) + 0.50 * joint * swell(big, 0.2, 1.6) + 0.42 * streaks * swell(big, 0.4, 1.8) + 0.24 * mid + 0.10 * small, 0.78, 1.20)
    rubbed, scratched, letters = (Image.new("L", (wide, high)) for _ in range(3))
    for k in range(34):
        a, long, at = rng.uniform(-80, wide), rng.lognormal(4.6, 0.7), high - 600 * rng.choice([rng.normal(0.42, 0.05), rng.normal(0.88, 0.04), rng.uniform(0.2, 1.3)], p=[0.45, 0.35, 0.2])
        if k % 3:
            ImageDraw.Draw(rubbed).line([(a, at), (a + long, at + rng.normal(0, 5))], fill=int(rng.uniform(60, 190)), width=int(rng.integers(3, 12)))
        else:
            ImageDraw.Draw(scratched).line([(a, at), (a + 0.8 * long, at + rng.normal(0, 26))], fill=230, width=2)
    write(ImageDraw.Draw(letters), "KEEP CLEAR", 232, high - 600 * 1.375, 118, 22, None, 0.0)
    for at in (1.375 + 0.055, 1.375 + 0.142):  # what holds a stencil together
        ImageDraw.Draw(letters).rectangle([0, high - 600 * at - 3, wide, high - 600 * at + 3], fill=0)
    rubbed, scratched, letters = (gaussian_filter(np.asarray(p, dtype=np.float32) / 255, s) for p, s in ((rubbed, 2.0), (scratched, 0.6), (letters, 0.9)))
    letters = letters * swell(mid + 0.8 * small - 0.9 * steel + 0.9 - 1.2 * joint - 1.5 * rust, -1.5, -0.3) * 0.86
    colour = rgb("7f8385") * (0.35 + 0.65 * steel + 0.04 * big)[..., None]
    colour = onto(colour, "b08a35", letters)
    colour = onto(colour, "4b453b", 0.66 * dirt)
    colour = onto(colour, "242323", 0.60 * rubbed * swell(small, -1.6, 0.6))
    colour = onto(colour, "a4a8aa", 0.55 * scratched)
    colour = onto(onto(colour, "70432a", 0.90 * rust), "3f261a", 0.7 * rust * swell(mid + small, 0.3, 1.8))
    rise = 0.12 * small * rust + 0.35 * letters + 0.02 * small - 0.5 * scratched
    for _ in range(9):  # where something has run into it
        a, b, r = rng.uniform(0, wide), high - 600 * rng.uniform(0.2, 1.3), rng.uniform(18, 60)
        rise = rise - 0.16 * r * np.exp(-(((np.arange(wide) - a) / r) ** 2) - ((np.arange(high)[:, None] - b) / (0.7 * r)) ** 2)
    rough = 0.36 + 0.10 * steel + 0.20 * dirt + 0.30 * rust + 0.14 * letters - 0.12 * scratched
    return {"picture": colour, "normal": relief(rise), "arm": np.dstack([np.broadcast_to(1 - 0.55 * joint, size), rough, 0.55 * (1 - rust) * (1 - letters) * (1 - np.clip(0.8 * dirt, 0, 1))])}


# ---------------------------------------------------------------- what is written


def write(draw, words: str, x: float, y: float, high: float, fat: float, rng=None, slant: float = 0.10, ink=255) -> float:
    """Plain letters from their lower left corner on, as somebody writes them by hand or, without `rng`, as they are printed. Returns where they end."""
    for c in words:
        if c == ".":
            draw.ellipse([x, y - 1.3 * fat, x + 1.3 * fat, y], fill=ink)
            x += 0.30 * high
            continue
        wide, strokes = LINES[c]
        off, big = (rng.normal(0, 0.025, 2), rng.uniform(0.94, 1.06)) if rng is not None else ((0, 0), 1.0)
        for line, round_by in strokes:
            p = bent(line, round_by, 6)
            if rng is not None:
                p = p + rng.normal(0, 0.018, (1, 2)) + np.cumsum(rng.normal(0, 0.008, p.shape), axis=0)
            p = np.column_stack([x + (off[0] + big * 0.92 * p[:, 0] + slant * p[:, 1]) * high, y - (off[1] + big * p[:, 1]) * high])
            draw.line([tuple(q) for q in p], fill=ink, width=round(fat), joint="curve")
            for q in (p[0], p[-1]):
                draw.ellipse([*(q - fat / 2), *(q + fat / 2)], fill=ink)
        x += (wide + (0.24 if rng is None else 0.22 + rng.normal(0, 0.02))) * high
    return x


def card(rng) -> np.ndarray:
    """The card of the café in chalk on a board that has been wiped a hundred times."""
    from PIL import Image, ImageDraw

    size = high, wide = 600, 1900
    chalk = [Image.new("L", (wide, high)) for _ in range(3)]  # white, yellow, pink
    white, yellow, pink = (ImageDraw.Draw(picture) for picture in chalk)
    for x, rows in ((130, (("COFFEE", "2.40"), ("ESPRESSO", "1.90"), ("TEA", "1.80"), ("COCOA", "2.60"))), (1050, (("CARROT CAKE", "3.50"), ("CROISSANT", "2.10"), ("CHEESECAKE", "3.80"), ("SOUP", "4.50")))):
        for k, (what, price) in enumerate(rows):
            y = 280 + 82 * k + rng.normal(0, 3)
            end = write(white, what, x, y, 47, 7, rng)
            for dot in np.arange(end + 26, x + 500, 24):
                white.ellipse([dot, y - 6, dot + 5, y - 1], fill=200)
            write(yellow, price, x + 540, y, 47, 7, rng)
    write(pink, "TODAY", 780, 150, 82, 11, rng)
    for x0, x1 in ((180, 700), (1190, 1720)):
        pink.line([tuple(p) for p in np.column_stack([np.linspace(x0, x1, 40), 112 + 9 * np.sin(np.linspace(0, 18, 40)) + rng.normal(0, 1.2, 40)])], fill=230, width=7, joint="curve")
    cup = [(888, 300), (893, 352), (912, 372), (962, 372), (981, 352), (986, 300), (888, 300)]
    white.line(cup, fill=255, width=7, joint="curve")
    white.arc([972, 308, 1016, 352], -100, 110, fill=255, width=7)
    white.line([(868, 388), (1006, 388)], fill=255, width=7)
    for x in (914, 938, 962):
        white.line([tuple(p) for p in np.column_stack([x + 7 * np.sin(np.linspace(0, 6, 20)), np.linspace(286, 226, 20)])], fill=210, width=5, joint="curve")
    down, along = np.mgrid[:high, :wide].astype(np.float32)
    wiped = cloud(size, 200, rng, 4) + 0.7 * np.sin(0.035 * (along * 0.55 + down) + 2.2 * cloud(size, 420, rng, 2))
    board = rgb("22272a") * (1 + 0.05 * cloud(size, 7, rng, 2))[..., None] + (0.055 * swell(wiped, -0.8, 2.2) * (1 + 0.25 * cloud(size, 4, rng, 2)))[..., None]
    grain, gone = cloud(size, 3.0, rng, 2), 0.35 + 0.65 * swell(cloud(size, 90, rng, 3), -2.6, -1.0)
    for picture, code in zip(chalk, ("e3e0d6", "d9bf72", "cf8f9c")):
        mark = gaussian_filter(np.asarray(picture, dtype=np.float32) / 255, 0.8)
        board += (rgb(code) - board) * (0.10 * gaussian_filter(mark, 6) + 0.92 * mark * np.clip(0.72 + 0.55 * grain, 0, 1) * gone)[..., None]
    return board


def drink(ground: str, ink: str, word: str) -> Callable:
    """The label around a bottle, which shows its word twice."""
    def draw_it(rng) -> np.ndarray:
        from PIL import Image, ImageDraw

        picture = Image.new("L", (800, 300))
        draw = ImageDraw.Draw(picture)
        for x in (0, 400):
            high = min(92.0, 92 * 340 / write(ImageDraw.Draw(Image.new("L", (8, 8))), word, 0, 0, 92, 15))
            long = write(ImageDraw.Draw(Image.new("L", (8, 8))), word, 0, 0, high, 15)
            write(draw, word, x + 200 - long / 2, 150 + high / 2, high, 0.18 * high, None, 0.0)
            for k in range(3):
                draw.rectangle([x + 110 + 14 * k, 226 + 14 * k, x + 290 - 14 * k, 231 + 14 * k], fill=170)
            draw.ellipse([x + 176, 28, x + 224, 76], outline=255, width=7)
        for y in (10, 284):
            draw.rectangle([0, y, 800, y + 6], fill=255)
        mark = gaussian_filter(np.asarray(picture, dtype=np.float32) / 255, 0.7)[..., None]
        paper = rgb(ground) * (1 + 0.04 * cloud((300, 800), 90, rng, 3) + 0.02 * cloud((300, 800), 3, rng, 2))[..., None]
        return paper + (rgb(ink) - paper) * mark
    return draw_it


def bottle(glass: str, light: str, label: Callable) -> Callable:
    """All around a full bottle, 0.232 m high, that stands before a lit wall; its front is in the middle. One sees the light through
    its middle and hardly through its sides, where there is more glass in the way."""
    def draw_it(rng) -> dict[str, np.ndarray]:
        size = high, wide = 696, 768
        z, a = ((np.arange(high)[::-1] + 0.5) / high * 0.232)[:, None], np.abs((np.arange(wide) + 0.5) / wide - 0.5) * math.tau
        facing, streak = np.clip(np.cos(a), 0, 1), gaussian_filter1d(rng.normal(size=wide), 9, mode="wrap") * 3
        through = 0.05 + 0.75 * swell(facing, 0.36, 0.98) ** 1.4 + 0.40 * hump(a, 1.17, 0.07) + 0.08 * streak * facing
        through = through * (0.70 + 0.45 * swell(z, 0.0, 0.17)) * (1 - 0.75 * hump(z, 0.0, 0.007)) + 0.45 * facing * hump(z, 0.010, 0.0025)
        through = through * (1 - 0.6 * hump(z, 0.2035, 0.0012)) + 0.22 * facing * swell(z, 0.2035, 0.2045)  # it is not quite full
        paper = zoom(np.roll(label(rng), 200, axis=1), (222 / 300, wide / 800, 1), order=1)
        colour, lit = np.broadcast_to(rgb(glass), (*size, 3)).copy(), np.clip(through, 0, 1.2)[..., None] ** 0.6 * rgb(light)
        rows = slice(high - round(0.110 / 0.232 * high), high - round(0.110 / 0.232 * high) + 222)
        colour[rows], lit[rows] = paper, 0.16 * paper
        return {"picture": colour, "shine": lit}
    return draw_it


def amber(rng) -> dict[str, np.ndarray]:
    """All around the cap of a lamp that warns, 0.098 m high. The mirror behind its bulb has stopped turning and throws the light to one
    side, that in the middle; every rib shows the bulb once more, and dust has settled between them."""
    size = high, wide = 420, 1200
    z, a = ((np.arange(high)[::-1] + 0.5) / high)[:, None], np.abs((np.arange(wide) + 0.5) / wide - 0.5) * math.tau
    rib, bulb = 0.5 - 0.5 * np.cos(math.tau * (0.098 * z - 0.006) / 0.0104), hump(z, 0.46, 0.30)
    rib = np.where(z < 0.76, rib, 0.6)
    dust = swell(cloud(size, 70, rng, 4) + 1.2 * (1 - rib) - 0.6, -0.4, 2.2)
    light = (0.16 + 0.34 * hump(a, 0, 1.25) + 0.42 * hump(a, 0, 0.42)) * (0.30 + 0.70 * bulb) * (0.42 + 0.58 * rib) + 0.42 * hump(a, 0, 0.20) * hump(z, 0.46, 0.13) * (0.5 + 0.5 * rib)
    light = light * (1 - 0.45 * dust) * (1 - 0.6 * np.exp(-z / 0.03))
    return {"picture": onto(np.broadcast_to(rgb("4e2209"), (*size, 3)), "4d4232", 0.55 * dust), "shine": toned(light, ("0c0301", "7d2703", "de6c10", "ffcf7c"), (0.0, 0.26, 0.66, 1.0))}


def notice(rng) -> np.ndarray:
    """A slip that a carrier has glued onto a crate."""
    from PIL import Image, ImageDraw

    picture, red = Image.new("L", (640, 440)), Image.new("L", (640, 440))
    draw, band = ImageDraw.Draw(picture), ImageDraw.Draw(red)
    band.rectangle([14, 14, 626, 120], fill=255)
    write(band, "FRAGILE", 90, 96, 62, 12, None, 0.0, 0)
    for k, long in enumerate((330, 420, 260)):
        draw.rectangle([30, 160 + 34 * k, 30 + long, 166 + 34 * k], fill=120)
    write(draw, "NO 2207", 30, 330, 40, 6, rng)
    write(draw, "GALLERY 4", 30, 404, 40, 6, rng)
    x = 400
    while x < 600:
        broad = int(rng.integers(3, 11))
        draw.rectangle([x, 280, x + broad, 404], fill=255)
        x += broad + int(rng.integers(3, 10))
    paper = rgb("cbbf9f") * (1 + 0.05 * cloud((440, 640), 120, rng, 4) + 0.02 * cloud((440, 640), 3, rng, 2))[..., None]
    for mark, code in ((red, "9c3326"), (picture, "24262a")):
        paper = paper + (rgb(code) - paper) * 0.9 * gaussian_filter(np.asarray(mark, dtype=np.float32) / 255, 0.8)[..., None]
    return paper


def header(rng) -> np.ndarray:
    """The lit sheet on top of a fridge."""
    from PIL import Image, ImageDraw

    picture = Image.new("L", (1100, 280))
    draw = ImageDraw.Draw(picture)
    write(draw, "ICE COLD", 170, 190, 112, 22, None, 0.16)
    draw.line([(120, 232), (980, 232)], fill=255, width=9)
    mark = gaussian_filter(np.asarray(picture, dtype=np.float32) / 255, 0.8)[..., None]
    y, x = np.mgrid[-1:1:280j, -1:1:1100j]
    lit = (1 - 0.35 * x * x - 0.35 * y * y) * (1 + 0.03 * cloud((280, 1100), 120, rng, 3))  # there is one lamp behind it
    sheet = np.broadcast_to(rgb("8f271f"), (280, 1100, 3))
    return (sheet + (rgb("f4ead2") - sheet) * mark) * lit[..., None]


def dial(rng) -> np.ndarray:
    """The pressure of a boiler, which has none any more."""
    from PIL import Image, ImageDraw

    picture = Image.new("RGB", (320, 320), (214, 208, 192))
    draw = ImageDraw.Draw(picture)
    draw.arc([38, 38, 282, 282], 20, 65, fill=(160, 44, 34), width=16)
    for k in range(31):
        a, long = math.radians(135 + 9 * k), 26 if k % 5 == 0 else 14
        draw.line([(160 + r * math.cos(a), 160 + r * math.sin(a)) for r in (124, 124 - long)], fill=(30, 30, 32), width=5 if k % 5 == 0 else 3)
    a = math.radians(138)
    draw.line([(160 - 30 * math.cos(a), 160 - 30 * math.sin(a)), (160 + 104 * math.cos(a), 160 + 104 * math.sin(a))], fill=(24, 24, 26), width=8)
    draw.ellipse([146, 146, 174, 174], fill=(24, 24, 26))
    return np.asarray(picture, dtype=np.float32) / 255 * (1 + 0.04 * cloud((320, 320), 60, rng, 3))[..., None]


PRINTS = {  # who draws it, how wide and high it is, how rough, and its colour where it cannot be drawn
    "eye": (eye, (3.00, 1.75), 0.9, "4e7186"), "card": (card, (1.90, 0.60), 0.9, "2c3134"), "notice": (notice, (0.16, 0.11), 0.75, "a8916f"), "header": (header, (0.55, 0.14), 0.13, "7c2a22"), "dial": (dial, (0.06, 0.06), 0.3, "b8b2a4"),
    **{f"tube {kind}": ((lambda kind: lambda rng: broadcast(kind, rng))(kind), (0.4, 0.3), 0.12, colour) for kind, colour in (("bars", "7c7a78"), ("snow", "6c757e"), ("pink", "9c4a70"), ("blue", "355a9c"), ("green", "357a55"), ("amber", "96683a"))},
    "cloth": (cloth, (2.0, 2.0), 0.94, "8f8674"), "gate": (gate, (2.4, 2.2), 0.55, "6c6b68"), "amber": (amber, (0.28, 0.098), 0.16, "a4500f"), "wool": (wool, WOOL, 0.93, "7d7a74"),
    **{f"bottle {word.lower()}": (bottle(glass, light, drink(ground, ink, word)), (0.2, 0.232), 0.10, glass) for glass, light, ground, ink, word in (
        ("170b07", "7a3416", "7d3028", "d8cdb0", "COLA"), ("7d6a34", "d9b968", "b59a5c", "3a2a16", "LEMON"), ("16301f", "4f8f5e", "c9c0a4", "2d4a37", "MINT"), ("5d6a6b", "bccdd0", "c4c0b2", "2c4359", "SODA"))},
}
EDITION = hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:8]


def _draw(name: str, folder: Path) -> None:
    from PIL import Image

    draw, *_ = PRINTS[name]
    maps = draw(np.random.default_rng([len(name), *name.encode()]))
    maps = {key: np.clip(some, 0, 1) for key, some in (maps if isinstance(maps, dict) else {"picture": maps}).items()}
    draft = folder.with_name(f"{folder.name}.{os.getpid()}")
    draft.mkdir(parents=True, exist_ok=True)
    for key, some in maps.items():
        Image.fromarray((255 * some + 0.5).astype(np.uint8)).save(draft / f"{key}.jpg", quality=94, subsampling=0)
    mean = (maps["picture"].astype(float) ** 2.2).mean(axis=(0, 1)) ** (1 / 2.2)
    about = {"colour": "".join(f"{round(255 * float(k)):02x}" for k in mean), "maps": [*maps]}
    if "arm" in maps:
        about |= {"rough": round(float(maps["arm"][..., 1].mean()), 3), "metal": round(float(maps["arm"][..., 2].mean()), 3)}
    (draft / "about.json").write_text(json.dumps(about))
    try:
        draft.rename(folder)
    except OSError:  # somebody else was faster
        shutil.rmtree(draft)


@cache
def shown(name: str, glow: float = 0.0, **more) -> Paint:
    """One of these, for a shape that says itself how it lies there. With a `glow` it is a screen: the light comes from the picture."""
    _, wide, rough, colour = PRINTS[name]
    stuff = f"print_{name.replace(' ', '_')}_{EDITION}"
    folder, about = ROOT / "made" / stuff, {"colour": colour, "rough": rough, "metal": 0.0, "maps": ["picture"]}
    try:
        if ROOT.exists() and not folder.exists():
            _draw(name, folder)
        about |= json.loads((folder / "about.json").read_text())
    except OSError:  # there are no photographs on this computer, or no place to keep ours
        pass
    files, stuff = {key: f"made/{stuff}/{key}.jpg" for key in about.pop("maps")}, stuff + ("_lit" if glow else "")
    files["diffuse"] = files.pop("picture")
    lit = {"shine": files.pop("shine", files["diffuse"]), "strength": 1.0} if glow else {}
    if known()["surfaces"]:
        known()["surfaces"][stuff] = {**files, **lit, **about, "wide": [*wide]}
    return real(stuff, about["colour"], lay="own", glow=glow, **more)


def main() -> None:
    from concurrent.futures import ProcessPoolExecutor

    from PIL import Image

    with ProcessPoolExecutor(8) as pool:
        files = [ROOT / "made" / each.stuff / "picture.jpg" for each in pool.map(shown, PRINTS)]
    sheet, wide, high = Image.new("RGB", (3 * 640, 490 * math.ceil(len(files) / 3))), 640, 490
    for k, file in enumerate(files):
        picture = Image.open(file)
        picture.thumbnail((wide - 10, high - 10), Image.Resampling.LANCZOS)
        sheet.paste(picture, (k % 3 * wide, k // 3 * high))
    sheet.save(sys.argv[1], quality=90)
    print(len(PRINTS), "pictures, edition", EDITION)


if __name__ == "__main__":
    main()
