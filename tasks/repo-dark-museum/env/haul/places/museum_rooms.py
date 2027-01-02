"""What stands in the dark museum: sculptures, paintings, neon, televisions, and what was left behind when
it was given up.

As all furniture (see haul.furniture) a piece has its back at y = 0, reaches into the room along y and is
centred on x = 0. Those that stand freely are centred on both. What of a piece is higher than the walls
are for cameras from outside goes into its `high` part, so that nothing hangs in the air there.
"""

from __future__ import annotations

import hashlib
import inspect
import math
import os
import shutil
from functools import cache
from pathlib import Path

import numpy as np

from haul import decor
from haul.fine import humps, net
from haul.forms import curve, normals_of
from haul.furniture import Glow, Piece, Spot, _slab, _solid
from haul.hardware import hanging, nut, put, screw, sheet, slotted
from haul.house import CUT, DOOR_WIDE, SIDES, WALL_HIGH
from haul.joinery import box_of, cushion, edging, even, framed, loft, moulding, tiled, woven
from haul.paint import Paint, paint
from haul.places import museum_art as art
from haul.places import museum_things as look
from haul.places.museum_goods import broken, chain, cut, disc, egg, limb, melted, soft, without
from haul.places.museum_paintings import cloud
from haul.places.station_rooms import letters
from haul.shapes import Box, Mesh, Model, Part, Skin, block, cylinder, ellipsoid, join, moved, placed, parted, prism, ring, rounded_block, scaled, tube, turned, upright
from haul.stuff import ROOT, known, photographs, real, scan, wide_of
from haul.things import full


def lacquer(code: str, wide: float = 0.5, rough: float = 0.40) -> Paint:
    """Sprayed colour that has been handled for years."""
    return real("Plastic018A", code, wide=wide, rough=rough, coat=0.25)


WHITE = real("painted_plaster_wall", "cfcbc3", rough=0.70)
CONCRETE, CONCRETE_DARK, SEAM = real("concrete_wall_008", "888884", lay="upright"), real("concrete_floor_worn_001", "505255", rough=0.62), real("hangar_concrete_floor", "3a3a3b")
BLACK, MATT = real("Metal028", "232427", rough=0.46, metal=0.3), real("Plastic012A", "151517", rough=0.92)
STEEL, CHROME = real("Metal009", "8b8d8f", rough=0.36), real("Metal012", "c0c4c7", rough=0.14)
BRONZE, GILT = real("Metal007", "7d5a36", rough=0.36), real("Metal007", "b08a4c", rough=0.28)
CLOTH, CARD = real("rough_linen", "bcb5a5", wide=0.4, rough=0.9), real("Cardboard004", "a5814f")
PINE, PINE_DARK, PLY = real("teak_veneer", "a78250", wide=0.9, rough=0.72), real("wood_table_worn", "6f512f", wide=0.9, rough=0.75), real("plywood", "a68959", wide=1.0, rough=0.70)
RED, YELLOW, BLUE = lacquer("94271f"), lacquer("c4932a"), lacquer("23467c")
PINK, TEAL, ORANGE, VIOLET = lacquer("b97288"), lacquer("236760"), lacquer("b35c26"), lacquer("4e3f78")
CREAM, GLASS = real("Paper001", "d5cab2", rough=0.62), paint("d8e8ea", rough=0.04, clear=0.88)
BULB, DEAD = paint("ffdc9c", glow=5.0), paint("a9a69e", rough=0.22, coat=0.5)
SIGN, SIGN_PALE, SAFE = real("Plastic010", "0f7a35", rough=0.25, glow=0.9), paint("e4fbe9", glow=1.1), paint("cfe0ff", rough=0.3, glow=0.25)
FAINT, FILM_DIRT = real("Plastic010", "a4d6aa", rough=0.45, glow=0.12), paint("191a18", rough=0.95)  # film that glows in the dark, and what sticks to its edges
SKIM, RIM, BRICK = real("white_plaster_02", "bfb6a4", rough=0.9), real("white_plaster_02", "c2b9a8", rough=0.95), real("red_brick", "a08573", rough=0.95)  # what is under the paint of a wall
RENDER, RENDER_DARK = real("garage_floor", "9c9383", wide=0.7, rough=0.95), real("garage_floor", "7a7163", wide=0.7, rough=0.95)
GLUE, BISCUIT = real("plastered_wall_04", "8d887c", rough=0.95), real("plastered_wall", "a78f76", rough=0.9)  # behind tiles, and what these are made of
GRIME = (0.0, 0.97, 0.01), (0.014, 0.94, 0.02), (0.030, 0.90, 0.04), (0.050, 0.85, 0.06), (0.074, 0.79, 0.08), (0.102, 0.72, 0.10)  # dirt above a floor: where it is so strong, how dark, and how much of its own colour
DIRT, WATER, CRACK = paint("2f2a22"), paint("4a3a26"), paint("1f1b17", rough=1.0)
FRAME, TRIM, SKIRTING = real("Metal028", "303235", rough=0.40, metal=0.35), real("Metal009", "77797a", rough=0.42), real("Plastic012A", "202022", rough=0.55)
POST, SMOKED, LENS = real("Metal028", "1c1d1f", rough=0.44, metal=0.35), paint("14090a", rough=0.06, coat=1.0), paint("7a0d0a", rough=0.08, coat=1.0)
CEILING, ZINC, RUSTY = real("concrete_slab_wall", "1c1d20", rough=0.9), real("Metal038", "8a8d8e", rough=0.42, wide=0.8), real("rusty_painted_metal", "5a5148", rough=0.7)
OLD_GLASS, FALLEN, LEAF = paint("9fb3ad", rough=0.12, clear=0.80), paint("8fa39c", rough=0.10, glow=0.001, clear=0.80, coat=1.0), paint("3d2c1a", rough=0.9)
GLASS_EDGE = paint("9dbab0", rough=0.16, coat=1.0)  # broken glass is green at its edges
FIBRE, INK, LEATHER = real("worn_plaster_wall", "8b6d49", wide=0.45, rough=0.95), paint("1d1c1e", rough=0.7), real("Leather026", "1d1c1d", rough=0.38)
CASING, ENAMEL = real("Plastic012A", "2b2c2e", rough=0.5), real("used_lacquer", "8d908d", rough=0.40)
ORANGE_WOOD, TOP, VELVET = real("oak_veneer_01", "9d6034", wide=1.2, rough=0.45), real("used_lacquer", "b5afa3", rough=0.34), real("velour_velvet", "6d1722", wide=0.2, rough=0.8)
DIODE, STRIP, FILAMENT = paint("ff2a1c", glow=1.6), paint("ffe6c0", glow=0.45), paint("ffcb80", glow=2.4)
ACRYLIC, FACE_WHITE = paint("eaf4f2", rough=0.04, clear=0.9), real("worn_metal_cream", "c2b799", rough=0.5)
PRINT, PRINT_PALE = real("Paper001", "1f3038", rough=0.2, glow=0.20, coat=0.25), real("Paper001", "ccd6d4", rough=0.25, glow=0.24)  # film with lamps behind it
PRINT_GREEN, PRINT_RED = real("Paper001", "1f9a4b", rough=0.25, glow=0.42), paint("e02a1e", glow=0.9)
RUBBER, TAPE = real("Plastic012A", "19191a", rough=0.75), real("Fabric028", "8a8a84", rough=0.6)
VENT, CREAM_PLASTIC = real("Plastic018A", "8c8b86", rough=0.45), real("Plastic018A", "bfb8a6", rough=0.42)
NEON_LIGHT = {"pink": (1.0, 0.22, 0.55), "cyan": (0.20, 0.75, 1.0), "yellow": (1.0, 0.72, 0.18), "green": (0.30, 1.0, 0.50), "violet": (0.55, 0.30, 1.0), "white": (0.85, 0.92, 1.0)}


def shine(at, colour, power: float, radius: float = 0.05) -> Glow:
    """A small lamp. The one of an ordinary room has a power of 1600."""
    return Glow(tuple(at), radius, tuple(colour), power / (2.5 * radius**2))


def halves(model: Model) -> tuple[Model, Model]:
    """What of it is below the height where the walls end for cameras from outside, and the rest."""
    low, high = [], []
    for mesh, colour in model:
        under, over = cut(mesh, CUT)
        low += [Part(under, colour)] if under else []
        high += [Part(over, colour)] if over else []
    return low, high


def fronted(model: Model) -> Model:
    """Drawn as one sees it, with x to the right and the front towards -y: turned to look along y."""
    return placed(model, yaw=math.pi)


def facing(mesh: Mesh, way: float) -> Mesh:
    """Only what of a flat thing looks along y (way = 1) or against it (-1)."""
    points, faces = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    area = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    used, faces = np.unique(faces[area[:, 1] * way > 0.7 * np.linalg.norm(area, axis=1)], return_inverse=True)
    return points[used], faces.reshape(-1, 3)


def stroke(x0, z0, x1, z1, wide, half=0.001) -> Mesh:
    """A straight bar in an upright picture."""
    long = math.hypot(x1 - x0, z1 - z0)
    x, z = (x1 - x0) / long * wide / 2, (z1 - z0) / long * wide / 2
    return upright([(x0 + z, z0 - x), (x1 + z, z1 - x), (x1 - z, z1 + x), (x0 - z, z0 + x)], half)


# ---------------------------------------------------------------- walls, signs and lamps


FACE = 0.0785  # metres, by which the smooth walls lie in front of the middle of the walls


def _on_wall(mesh: Mesh, colour: Paint, begins: float = 0.0, normals=None) -> Part:
    """Something flat on a wall that looks along y, with that piece of the wall's photograph which is there."""
    v, faces = np.asarray(mesh[0], dtype=float), mesh[1]
    wide, high = wide_of(colour)
    uv = np.column_stack([(begins - v[:, 0]) / wide, v[:, 2] / high])
    return Part(Skin(v, faces, uv, np.tile((0.0, 1.0, 0.0), (len(v), 1)) if normals is None else normals), colour._replace(lay="own"))


def _raster(x0, x1, z0, z1, step: float, y: float = FACE + 0.0003) -> tuple[np.ndarray, int, int]:
    """Points on a wall, about that far from each other."""
    n, m = (max(2, round(long / step) + 1) for long in (x1 - x0, z1 - z0))
    x, z = np.meshgrid(np.linspace(x0, x1, n), np.linspace(z0, z1, m), indexing="ij")
    return np.stack([x, np.full(x.shape, y), z], axis=2), n, m


def _traces(ground: Paint, begins: float, field, box, step: float, levels, tint: Paint | None = None, y: float = FACE + 0.0003) -> Model:
    """What the years have left on a wall within a box. `field` says how strong it is at each point. Each level begins where that passes
    a number, and says how dark the wall is there and how much of a tint is on it."""
    grid, n, m = _raster(*box, step, y)
    model, shade, share, rest = [], None, 0.0, woven(grid.reshape(-1, 3), n, m)
    for begin, *more in [*levels, (math.inf, 1.0, 0.0)]:
        if rest is None:
            break
        under, rest = parted(rest, field(rest[0]) - begin) if begin < math.inf else (rest, None)
        if under is not None and shade:
            colour = decor.darker(ground, shade)
            model.append(_on_wall(under, decor.mixed(colour, tint, share) if tint else colour, begins))
        shade, share = more
    return model


def _rim(mesh: Mesh, box, high: float, slant: float, rng) -> Mesh | None:
    """The broken edge of something flat on a wall, which is so thick: along every line where it ends within its box. It slants a little."""
    v, same = np.unique(np.asarray(mesh[0]).round(6), axis=0, return_inverse=True)
    f = same.ravel()[np.asarray(mesh[1])]
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    _, first, count = np.unique(np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True)
    edges = edges[first[count == 1]]
    ends = [np.abs(v[:, k] - at) < 1e-5 for k, at in zip((0, 0, 2, 2), box)]
    edges = edges[(edges[:, 0] != edges[:, 1]) & ~np.any([end[edges].all(axis=1) for end in ends], axis=0)]
    if not len(edges):
        return None
    used, edges = np.unique(edges, return_inverse=True)
    top, (a, b) = v[used], edges.reshape(-1, 2).T
    n, out = len(top), np.zeros((len(top), 3))
    for k in (a, b):
        np.add.at(out, k, np.cross(top[b] - top[a], (0.0, 1.0, 0.0)))
    out *= slant * rng.uniform(0.1, 1.0, (n, 1)) / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    return np.vstack([top, top + out - (0, high, 0)]), np.vstack([np.column_stack([a + n, b + n, b]), np.column_stack([a + n, b, a])])


def _curls(rim: Mesh, count: int, rng) -> Mesh:
    """Paint along a broken edge that still holds on to the wall with one side and curls away from it."""
    top, low = np.split(rim[0], 2)
    found, s, t = [], np.linspace(-1, 1, 5)[:, None], np.linspace(0, 1, 7)[None, :]
    for i in rng.choice(len(top), min(count, len(top)), replace=False):
        out = (low[i] - top[i]) * (1, 0, 1) / max(np.linalg.norm((low[i] - top[i]) * (1, 0, 1)), 1e-9)
        wide, long = rng.uniform(0.006, 0.022), rng.uniform(0.005, 0.016)
        turn = rng.uniform(0.1, 0.6) + rng.uniform(0.6, 2.4) * t + 0.25 * s
        along, up = (np.cumsum(way(turn), axis=1) * long / 7 for way in (np.cos, np.sin))
        half = wide / 2 * (1 - rng.uniform(0.2, 0.9) * t**1.5) + rng.normal(0, 0.0012, (1, 7))
        flat = top[i] + (s * half)[..., None] * np.cross(out, (0, 1, 0)) + (along - along[:, :1] - 0.002)[..., None] * out
        found.append(sheet(flat + (up - up[:, :1] + 0.0006)[..., None] * np.array((0, 1, 0)), 0.0005))
    return join(*found)


def _come_off(wall: Paint, begins: float, x: float, z: float, wide: float, high: float, seed: int) -> tuple[tuple, Model]:
    """Where paint has flaked off a wall around a place, and in the middle of it the plaster too, down to the bricks: what there is
    in a box, layer behind layer, each with a broken edge."""
    box, rng = (x - 1.45 * wide, x + 1.45 * wide, z - 1.45 * high, z + 1.45 * high), np.random.default_rng([seed, 9])
    grid, n, m = _raster(*box, float(np.clip(0.06 * wide, 0.0075, 0.012)))

    def bare(v):
        """How far inside places are of what the paint, the white skim and the rendering have left."""
        p, q = (v[:, 0] - x) / wide, (v[:, 2] - z) / high
        cloud = lambda often, more: decor._clouds(often * p, often * q, seed + more)
        first = np.minimum(1 - p * p - q * q + 0.42 * cloud(0.6, 0) + 0.13 * cloud(2.2, 1) + 0.05 * cloud(8, 2), 6 * (1.42 - np.maximum(np.abs(p), np.abs(q))))
        second = first - np.maximum(0.10, 0.30 - 0.28 * cloud(0.9, 3) - 0.09 * cloud(5, 4))
        return first, second, second - np.maximum(0.05, (0.26 if wide > 0.2 else 9.0) - 0.24 * cloud(1.2, 5) - 0.10 * cloud(6, 6))

    beam_ = box[2] < 0.95 + 0.06 and box[3] > 0.95 - 0.01  # there the wall behind is nearer
    deep, model = (0.0, 0.0008, 0.0034, 0.0066 if beam_ else 0.0130), []
    flat = grid.reshape(-1, 3)
    first, uneven = bare(flat)[0], decor._clouds(50 * flat[:, 0], 50 * flat[:, 2], seed + 7)
    humps_ = 0.0016 * np.exp(-((np.minimum(first, 0) / 0.10) ** 2)) * (first < 0.05), 0.0002 * uneven, 0.0009 * uneven, 0 * uneven
    old = lambda colour: decor.darker(colour, 0.55 + 0.45 * min(wall.green / 0.65, 1.0))  # behind a dark paint white would cry out
    for k, (colour, section) in enumerate(((wall, old(RIM)), (old(SKIM), old(RIM)), (old(RENDER), RENDER_DARK), (BRICK, None))):
        v = np.column_stack([flat[:, 0], FACE - deep[k] + humps_[k], flat[:, 2]])
        out = normals_of(v.reshape(grid.shape)).reshape(-1, 3)
        mesh = Skin(*woven(v, n, m), np.zeros((len(v), 2)), out * np.sign(out[:, 1:2]))
        mesh = parted(mesh, bare(mesh[0])[k - 1])[1] if k else mesh
        mesh = parted(mesh, bare(mesh[0])[k])[0] if mesh and k < 3 else mesh
        if not mesh:
            continue
        model.append(_on_wall(mesh, colour, begins, mesh.normals))
        rim = _rim(mesh, box, deep[k + 1] - deep[k] + 0.0018, (0.0008, 0.0025, 0.0050)[k], rng) if section else None
        if rim:
            model.append(Part(rim, section))
            if not k:
                model.append(Part(_curls(rim, round(60 * wide), rng), decor.darker(wall, 0.93)))
    return box, model


TILE = (1.27 / 33, 0.0180), (0.12675, 0.1141)  # of the long tiles in their photograph: from joint to joint, and where the first one is, along and up


def _tiles_off(tiles: Paint, begins: float, x: float, z: float, wide: float, high: float, seed: int) -> tuple[tuple, Model]:
    """Where tiles have fallen off a wall around a place, some of them only in part: those that are left in a box, and the combed glue behind."""
    rng, ((step, first), (tall, low)) = np.random.default_rng([seed, 4]), TILE
    lines = begins - first - step * np.arange(math.floor((begins - first - x - 1.3 * wide) / step), math.ceil((begins - first - x + 1.3 * wide) / step) + 1)[::-1]
    rows = low + tall * np.arange(max(0, round((z - high - low) / tall)), min(5, round((z + high - low) / tall)) + 1)
    box, thick = (lines[0], lines[-1], rows[0], rows[-1]), 0.0072
    left, broken = [], []
    for a, b in zip(lines, lines[1:]):
        for c, d in zip(rows, rows[1:]):
            p, q = ((a + b) / 2 - x) / wide, ((c + d) / 2 - z) / high
            gone = 1 - p * p - q * q + 0.55 * decor._clouds(0.9 * p, 0.9 * q, seed) + rng.normal(0, 0.10)
            tile = tiled([box_of(a, b, c, d)], depth=FACE)
            if gone < 0 or a == lines[0] or b == lines[-1]:
                left.append(tile)
            elif gone < 0.5 and rng.random() < 0.55:  # a corner of it still holds
                way = rng.choice([-1, 1]) * rng.uniform(0.5, 1.4), rng.choice([-1, 1])
                broken.append(parted(tile, (tile[0][:, 0] - (a + b) / 2) * way[0] / step + (tile[0][:, 2] - (c + d) / 2) * way[1] / tall + rng.uniform(-0.2, 0.3))[0])
    seen = [mesh for mesh in (join(*left), *broken) if mesh]
    model = [_on_wall(mesh, tiles, begins) for mesh in seen]
    model.append(Part(join(*(rim for mesh in seen if (rim := _rim(mesh, box, thick, 0.0004, rng)))), BISCUIT))
    # A comb has drawn ridges into the glue. Where it came off with its tile it is flat
    teeth, up = np.arange(box[0], box[1], 0.0085), np.linspace(box[2], box[3], 14)
    across = (teeth[:, None] + np.array((0.0, 0.0020, 0.0042, 0.0062))).ravel()
    grid = np.stack([*np.meshgrid(across, up, indexing="ij")], axis=2)
    ridge = np.tile((0.0, 1.0, 1.0, 0.0), len(teeth))[:, None] * np.clip(0.9 + 1.1 * decor._clouds(5 * grid[..., 0], 5 * grid[..., 1], seed + 3), 0.05, 1.0)
    v = np.stack([np.clip(grid[..., 0] + 0.012 * np.sin(5 * grid[..., 1] + seed), box[0], box[1]), FACE - thick + 0.0024 * ridge, grid[..., 1]], axis=2)
    p, q = ((grid[..., k].ravel() - at) / half for k, at, half in ((0, x, wide), (1, z, high)))
    model.append(Part(parted(woven(v.reshape(-1, 3), len(across), len(up)), p * p + q * q - 1.5 - 0.55 * decor._clouds(0.9 * p, 0.9 * q, seed))[0], GLUE))
    return box, model


def _crumbs(at: np.ndarray, size: np.ndarray, rng) -> Mesh:
    """A crooked little lump at each of some places on the floor."""
    corners = np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], dtype=float)
    faces = np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)])
    n, turn = len(at), rng.uniform(0, math.tau, len(at))
    v = (corners + rng.uniform(-0.45, 0.45, (n, 6, 3))) * size[:, None, None] * (1.0, 0.8, 0.62)
    c, s = np.cos(turn)[:, None], np.sin(turn)[:, None]
    v = np.stack([v[..., 0] * c - v[..., 1] * s + at[:, :1], v[..., 0] * s + v[..., 1] * c + at[:, 1:2], v[..., 2] - v[..., 2].min(axis=1, keepdims=True)], axis=2)
    return v.reshape(-1, 3), (faces + 6 * np.arange(n)[:, None, None]).reshape(-1, 3)


def _clod(big: float, thick: float, up: bool, rng) -> tuple[Mesh, Mesh]:
    """A broken piece of plaster on the floor: the coarse rendering, and the white skim that was painted, which lies on top or below."""
    corners = int(rng.integers(3, 7))
    turn = (np.arange(corners) + rng.uniform(-0.36, 0.36, corners)) * math.tau / corners
    line = even(np.column_stack([np.cos(turn), rng.uniform(0.5, 1.0) * np.sin(turn)]) * (big * rng.uniform(0.50, 1.15, corners))[:, None], max(big / 3.6, 0.004), closed=True)
    line = line + rng.normal(0, 0.055 * big, line.shape)
    n = len(line)
    row = lambda share, low, high: np.column_stack([line * (share + rng.normal(0, 0.035, (n, 1))), thick * rng.uniform(low, high, n)])
    coarse = loft([row(0.42, 0.0, 0.25), row(0.80, 0.0, 0.30), row(1.02, 0.34, 0.62), np.column_stack([0.975 * line, np.full(n, 0.80 * thick)])])
    white = loft([np.column_stack([share * line, np.full(n, z * thick)]) for share, z in ((0.985, 0.80), (0.97, 0.98), (0.95, 1.0))])
    lean, roll = min(0.40, 0.0036 / big) * np.clip(rng.normal(0, 1, 2), -1.3, 1.3)  # the big ones lie flat
    pair = [moved(mesh, lean=lean, roll=roll + (0.0 if up else math.pi)) for mesh in (coarse, white)]
    down = min(mesh[0][:, 2].min() for mesh in pair)
    return tuple(moved(mesh, (0, 0, -down - 0.0008)) for mesh in pair)


def _fading(kind: str, folder: Path, n: int = 2048) -> None:
    """Draws how thick something lies. Dust and damp are in the middle of a floor, "swept" at the foot of a wall, which is below; it goes on at its sides. On a "pane" it is along the frame."""
    from PIL import Image

    rng = np.random.default_rng([len(kind), 7])
    y, x = np.mgrid[1 : -1 : n * 1j, -1 : 1 : n * 1j]
    side = (x[0] + 1) / 2
    around = lambda wide, times=3: (lambda c: c[:, :n] * side + c[:, n:] * (1 - side))(cloud((n, 2 * n), wide * n / 1024, rng, times)) if kind == "swept" else cloud((n, n), wide * n / 1024, rng, times)
    coarse, fine = around(1.5, 1), around(2.2, 1)
    if kind == "damp":
        there = 0.62 * np.clip((0.78 - np.hypot(x, y) + 0.13 * around(300) + 0.03 * around(60)) / 0.16, 0, 1) ** 0.8
        colour = 1 + 0.05 * coarse
    elif kind == "pane":
        edge = np.minimum(1 - np.abs(x), 1 - np.abs(y))
        there = np.clip(np.exp(-edge / (0.10 + 0.03 * around(120))) + 0.13 + 0.06 * around(260) + 0.03 * around(12) + np.clip(0.9 * (around(26) - 2.1), 0, 0.6), 0, 0.92)
        colour = 1 + 0.12 * around(40)
    else:
        near = np.exp(-(y + 1) / 0.42) * (1.0 + 0.30 * around(170)) if kind == "swept" else np.clip(1.02 - np.hypot(x, y) + 0.17 * around(330) + 0.08 * around(90), 0, 1) ** 1.5
        veil = np.clip(0.72 * near * (1 + 0.25 * around(45) + 0.10 * around(9)) - 0.03, 0, 0.72)
        grains = np.clip(np.clip(3 * (coarse - 2.9 + 2.1 * near), 0, 1) + np.clip(3 * (fine - 3.2 + 1.7 * near), 0, 1), 0, 1) * np.clip(0.6 + 0.3 * around(5, 1), 0.2, 1)  # single ones lie farther out
        there, colour = np.maximum(veil, 0.9 * grains), np.clip(1 + 0.14 * coarse + 0.10 * around(40) + 0.30 * grains, 0.3, 2.2)
        there = there * (np.clip((1 - y) / 0.15, 0, 1) if kind == "swept" else np.clip((0.99 - np.maximum(np.abs(x), np.abs(y))) / 0.12, 0, 1))
    draft = folder.with_name(f"{folder.name}.{os.getpid()}")
    draft.mkdir(parents=True, exist_ok=True)
    Image.fromarray((255 * np.clip(0.2195 * colour / colour.mean(), 0, 1) ** (1 / 2.2) + 0.5).astype(np.uint8)).convert("RGB").save(draft / "Diffuse.png")
    Image.fromarray((255 * np.clip(there, 0, 1) + 0.5).astype(np.uint8)).save(draft / "Opacity.png")
    try:
        draft.rename(folder)
    except OSError:  # somebody else was faster
        shutil.rmtree(draft)


@cache
def _film(kind: str, colour: str, rough: float = 1.0) -> Paint:
    """What lies on a floor and gets thinner and thinner to its edge: "dust", "swept", "damp" or "pane", see above. It is kept among the photographs."""
    name = f"film_{kind}_{hashlib.sha1(inspect.getsource(_fading).encode()).hexdigest()[:8]}"
    try:
        if ROOT.exists() and not (ROOT / "made" / name).exists():
            _fading(kind, ROOT / "made" / name)
    except OSError:  # no place to keep it
        pass
    if known()["surfaces"]:
        known()["surfaces"][name] = {"diffuse": f"made/{name}/Diffuse.png", "cut": f"made/{name}/Opacity.png", "soft": True, "colour": "808080", "rough": rough, "metal": 0.0, "wide": [1.0, 1.0]}
    return real(name, colour, lay="own", rough=rough) if photographs(name) else paint(colour, clear=0.97, glow=0.0001)


LIES = 0.0030  # so high above a floor are the pictures of what lies on it: nearer, and from far above one sees black instead of the floor


def _lying(colour: Paint, x0: float, x1: float, y0: float, y1: float, z: float, u=(0.0, 1.0), v=(0.0, 1.0)) -> Part:
    """A piece of such a picture on the floor."""
    square = [(0, 0), (1, 0), (1, 1), (0, 1)]
    return Part(Skin(np.array([((x0, x1)[i], (y0, y1)[k], z) for i, k in square], dtype=float), np.array([(0, 1, 2), (0, 2, 3)]), np.array([(u[i], v[k]) for i, k in square], dtype=float), np.tile((0.0, 0.0, 1.0), (4, 1))), colour)


def _debris(count: int, wide: float, deep: float, big: float, seed: int, skin: Paint, wall: bool = False) -> Model:
    """What comes down when plaster falls: clods, many crumbs and dust, on z = 0 around the origin, or in front of a wall behind it."""
    rng, spots = np.random.default_rng([seed, 13]), []
    parts: dict[str, list] = {"coarse": [], "dark": [], "white": []}

    def place(far: float) -> np.ndarray:
        x, y = rng.normal(0, 0.46, 2) * (wide, deep) * far
        return np.array((x, abs(y) if wall else y))

    for i in range(count):
        size = 0.009 + (big - 0.009) * (rng.uniform(0, 1) ** 2.4 if i > 2 else rng.uniform(0.7, 1.0))
        for _ in range(12):
            at = place(1.0)
            if all(np.linalg.norm(at - other) > 0.72 * (size + r) for other, r in spots) and (not wall or at[1] > 0.7 * size):
                break
        else:
            continue
        spots.append((at, size))
        coarse, white = _clod(size, min(rng.uniform(0.006, 0.010) + 0.16 * size, 0.018), rng.random() < 0.40, rng)
        turn = rng.uniform(0, math.tau)
        parts["dark" if rng.random() < 0.4 else "coarse"].append(moved(coarse, (*at, 0), turn))
        parts["white"].append(moved(white, (*at, 0), turn))
    for name, number, sizes in (("coarse", 9 * count, (0.0016, 0.0075)), ("white", 6 * count, (0.0014, 0.0060)), ("dark", 6 * count, (0.0012, 0.0050))):
        at = np.array([place(1.1) for _ in range(number)])
        parts[name].append(_crumbs(at, sizes[0] + (sizes[1] - sizes[0]) * rng.uniform(0, 1, number) ** 2.5, rng))
    u, reach = int(rng.integers(2)), (1.45 * wide, 1.45 * deep)
    dust = _lying(_film("dust", "b3aca0"), -reach[0], reach[0], 0.0 if wall else -reach[1], reach[1], LIES + 0.0008, (u, 1 - u), (0.5 if wall else 0.0, 1.0))
    return [dust, Part(join(*parts["coarse"]), RENDER), Part(join(*parts["dark"]), RENDER_DARK), Part(join(*parts["white"]), decor.darker(skin, 0.84))]


def _crack(x: float, z: float, way: float, long: float, rng, wide=0.0016) -> Mesh:
    """It wanders over a wall and gets thinner."""
    n = max(4, round(long / 0.022))
    turn = way + np.convolve(rng.normal(0, 0.75, n + 4), np.ones(5) / 5, "valid") + rng.normal(0, 0.25, n)
    p = np.cumsum(np.column_stack([np.cos(turn), np.sin(turn)]) * long / n, axis=0) + (x, z)
    side = np.column_stack([-np.sin(turn), np.cos(turn)]) * (wide / 2 * (1 - np.linspace(0, 1, n) ** 1.6) * rng.uniform(0.45, 1.2, n) + 0.00012)[:, None]
    rows = np.stack([p + side, p - side], axis=1)
    return woven(np.column_stack([rows[..., 0].ravel(), np.full(2 * n, FACE + 0.0005), rows[..., 1].ravel()]), n, 2)


def _around(x0, x1, z0, z1, boxes) -> list[tuple]:
    """What is left of a field of a wall without some boxes that lie next to each other."""
    found, x = [], x0
    for a, b, c, d in sorted(boxes):
        found += [(x, a, z0, z1), (a, b, z0, c), (a, b, d, z1)]
        x = b
    return [(a, b, c, d) for a, b, c, d in [*found, (x, x1, z0, z1)] if b - a > 1e-6 and d - c > 1e-6]


def _doorway() -> Model:
    """The steel around a doorway on one side of its wall, over the plain frame of the house, and half of the strip on the floor that covers where two floors meet."""
    x, top, y = DOOR_WIDE / 2, 2.150, 0.0915
    casing = edging([(-x - 0.002, 0.0), (-x - 0.002, top + 0.002), (x + 0.002, top + 0.002), (x + 0.002, 0.0)], [(0.0, -0.001), (0.0, y - 0.006), (0.006, y), (0.0630, y), (0.0665, y + 0.0080), (0.0875, y + 0.0080), (0.0925, y + 0.0030), (0.0925, -0.001)])
    stop = [(x - 0.028, -0.001), (x + 0.001, -0.001), (x + 0.001, y - 0.013), (x - 0.022, y - 0.013), (x - 0.028, y - 0.019)]
    way = prism(stop, 0.0, top - 0.004)
    posts, head = [casing, way, scaled(way, (-1, 1, 1))], [_slab(-x, x, -0.001, y - 0.013, top - 0.028, top + 0.002)]
    boots = [_slab(s * x - (0.004 if s > 0 else 0.097), s * x + (0.097 if s > 0 else 0.004), 0.050, y + 0.011, 0.0, 0.006) for s in (1, -1)]
    screws = [put(screw(0.0055, 0.0022), (s * (x + 0.036), y - 0.0004, z), (0, 1, 0)) for s in (1, -1) for z in (0.16, 0.78, 1.44, 2.02)]
    screws += [put(screw(0.0045, 0.0018), (s * (x - 0.0283), 0.036, z), (-s, 0, 0)) for s in (1, -1) for z in (0.20, 0.90, 1.60)]
    strip = moulding([(-0.001, 0.0), (0.052, 0.0), (0.0515, 0.0014), (0.042, 0.0036), (-0.001, 0.0040)], -x + 0.004, x - 0.004)
    pins = [moved(screw(0.0052, 0.0012), (dx, 0.030, 0.0036), i) for i, dx in enumerate(np.linspace(-x + 0.07, x - 0.07, 5))]
    return [Part(join(*posts, *head), FRAME), Part(join(*screws, *pins), STEEL), Part(join(strip, *boots), TRIM)]


def _fitting(name: str) -> Model:
    """What is screwed onto the walls of a public house, with its back at y = 0 and seen from its middle."""
    plate = [(0.0, 0.0), (0.0, 0.007), (0.004, 0.0095), (0.02, 0.0095)]
    if name == "alarm":
        pipe_ = [cylinder(0.0085, 0.60, (0, 0.011, 0.665), 14)] + [_slab(-0.013, 0.013, 0.0, 0.021, z, z + 0.008, 0.002) for z in (0.20, 0.62, 1.04)]
        return [*scan("fire_alarm", (0.105, None, None)), Part(join(*pipe_), RED)]
    if name == "camera":
        return scan("security_camera_02", (0.13, None, None))
    if name == "switch":
        rockers = [_slab(x - 0.016, x + 0.016, 0.008, 0.0125 + 0.001 * i, -0.030, 0.030, 0.003) for i, x in enumerate((-0.018, 0.018))]
        return [Part(join(framed(plate, -0.043, 0.043, -0.043, 0.043), *rockers), CREAM_PLASTIC)]
    if name == "socket":
        wells = [moved(turned([(0.0175, 0.0100), (0.0215, 0.0100), (0.0215, 0.0118), (0.0195, 0.0125), (0.0175, 0.0118)], 30), (x, 0, 0), roll=-math.pi / 2) for x in (-0.036, 0.036)]
        holes = [moved(cylinder(r, 0.0004, sides=18), (x + dx, 0.0098, 0), roll=math.pi / 2) for x in (-0.036, 0.036) for dx, r in ((0.0095, 0.0025), (-0.0095, 0.0025))]
        return [Part(join(framed(plate, -0.076, 0.076, -0.041, 0.041), *wells), CREAM_PLASTIC), Part(join(*holes), MATT)]
    if name == "grille":
        w, h = 0.24, 0.13
        blades_ = [moved(block((w - 0.022, 0.0007, 0.0080), (0, 0, 0)), (0, 0.0085, z), roll=-0.70) for z in np.arange(-h + 0.028, h - 0.016, 0.0165)] + [_slab(x - 0.002, x + 0.002, 0.003, 0.0125, -h + 0.02, h - 0.02) for x in (-0.076, 0.076)]
        frame = edging([(-w, -h), (w, -h), (w, h), (-w, h)], [(0.0, 0.0), (0.0, 0.009), (0.003, 0.012), (0.022, 0.012), (0.024, 0.004)], closed=True)
        heads = [put(screw(0.0042, 0.0018), (s * (w - 0.012), 0.0116, t * (h - 0.012)), (0, 1, 0)) for s in (1, -1) for t in (1, -1)]
        return [Part(join(frame, *blades_), VENT), Part(join(*heads), STEEL), Part(_slab(-w + 0.01, w - 0.01, 0.0004, 0.0012, -h + 0.01, h - 0.01), MATT)]
    if name == "box":
        return [*placed(scan("power_box_01", (None, None, 0.44), only="power_box_01_box"), (0, 0, -0.22)), Part(join(cylinder(0.011, 0.55, (0.06, 0.020, 0.77), 16), cylinder(0.017, 0.012, (0.06, 0.020, 0.232), 16)), STEEL)]
    raise KeyError(name)


def lining(doors, open_sides, wall: Paint, foot: Paint | None = None, seams: float = 0.0, ties: bool = False, stripe: Paint | None = None, seed: int = 0, holes: int = 3, fit=(), whole=(), bare: bool = False, dust: str = "") -> Piece:
    """Smooth walls in front of the panelled ones, steel around every doorway, and what the years have done to them: plaster that has come
    off, cracks, water, dirt above the floor and pale fields where pictures hung. With `seams` they are plates so wide, and `ties` are the
    plugs in cast concrete. `fit` names what is screwed on: a side, what, and where on it; `whole` a side and where nothing has come off, as something stands before it. `dust` is the colour of what lies on the floor along them. It is centred on the room."""
    low: Model = []
    high: Model = []
    glazed = foot is not None and foot.stuff == "long_white_tiles"
    for number, (side, direction) in enumerate(SIDES.items()):
        if side in open_sides:
            continue
        rng = np.random.default_rng([seed, 5, number])
        into = -np.array(direction, dtype=float)
        yaw, line = math.atan2(into[1], into[0]) - math.pi / 2, (*(-3.0 * into), 0.0)
        begins, open_, end = rng.uniform(0, 5), side in doors, 3.0 - FACE
        gap = DOOR_WIDE / 2 + 0.066
        left, right = (3.0 if any(np.dot(SIDES[other], (math.cos(yaw), math.sin(yaw))) * s > 0.5 for other in open_sides) else end for s in (-1, 1))  # there it goes on in the next room
        spans = [(-left, -gap, 0.0), (gap, right, 0.0), (-gap, gap, 2.21)] if open_ else [(-left, right, 0.0)]
        seen: Model = []

        # Where something has happened to it, so that nothing lies on something else
        places = list(rng.permutation([-2.35, -1.45, 1.45, 2.35] if open_ else [-2.30, -1.25, 0.0, 1.25, 2.30]) + rng.uniform(-0.12, 0.12, 4 if open_ else 5))
        taken = [x for s, *_, x in (*(f[:3] for f in fit), *whole) if s == side]
        places = [x for x in places if all(abs(x - t) > 0.40 for t in taken)]
        torn = []
        for k, x in enumerate([places.pop() for _ in range(min(holes, len(places)))]):
            big = rng.uniform(0.24, 0.38) if not k and not foot and rng.random() < 0.75 else rng.uniform(0.07, 0.18)
            deep = big * rng.uniform(0.7, 1.0)
            z = rng.uniform(0.20 + 1.45 * deep, 2.2 - 1.45 * deep) if rng.random() < 0.6 else 0.20 + 1.45 * deep
            x, kind, low_ = math.copysign(float(np.clip(abs(x), (gap if open_ else -1.0) + 1.5 * big, end - 1.7 * big)), x), int(rng.integers(900)), z - 1.45 * deep < CUT
            if any(abs(x - p) < 1.45 * big + 0.24 and abs(z - q) < 1.45 * deep + 0.28 for s, _, p, q in fit if s == side) or any(box[0] < x + 1.5 * big and x - 1.5 * big < box[1] for box in torn):
                continue
            if low_ and glazed:
                box, model = _tiles_off(foot, begins, x, min(z, 0.60), 1.2 * big, 1.2 * deep, kind)
            else:
                box, model = _come_off(foot if foot and low_ else wall, begins, x, z, big, deep, kind)
            if not (foot and box[2] < CUT < box[3]):
                torn.append(box)
                seen += model
                if big > 0.10:
                    seen += placed(_debris(round(16 + 60 * big), 1.2 * big, 0.11, 0.034, kind, foot if foot and low_ else wall, True), (x, FACE + 0.012, 0))

        for x0, x1, z0 in spans:
            for a, b, colour in ((z0, CUT, foot or wall), (max(z0, CUT), WALL_HIGH, wall)) if z0 < CUT and foot else ((z0, WALL_HIGH, wall),):
                if seams and not z0:
                    count = max(1, round((x1 - x0) / seams))
                    lines = np.linspace(x0, x1, count + 1)
                    for c, d in zip(lines, lines[1:]):
                        for e, f in ((a, min(b, 1.80)), (max(a, 1.80), b)):
                            if f - e > 0.01:
                                shade = decor.darker(colour, rng.choice([0.92, 1.0, 1.07]))
                                seen.append(_on_wall(tiled([box_of(c + 0.003, d - 0.003, e + (0.003 if e else 0), f - 0.003)], depth=FACE), shade, begins + rng.uniform(0, 3)))
                    if ties:
                        spots = [(c + dx, z) for c, d in zip(lines, lines[1:]) for dx in (0.22, d - c - 0.22) for z in (0.42, 1.36, 2.18)]
                        cup = moved(turned([(0.0120, 0.0), (0.0175, 0.0), (0.0165, 0.0011), (0.0135, 0.0011)], 26), roll=-math.pi / 2)
                        seen += [Part(join(*(moved(cup, (x, FACE - 0.0002, z)) for x, z in spots)), wall), Part(tiled([disc(0, 0, 0.0126, 20)], spots, FACE + 0.0003), SEAM)]
                    seen.append(Part(_slab(x0, x1, 0.060, FACE - 0.005, a, b), SEAM))
                else:
                    mine = [box for box in torn if x0 < box[0] < x1 and a - 0.01 < box[2] < b]
                    seen += [_on_wall(tiled([box_of(*box[:2], *box[2:])], depth=FACE), colour, begins) for box in _around(x0, x1, a, b, mine)]
            if z0:
                continue
            seen.append(Part(moulding([(0.056, 0.0), (FACE + 0.011, 0.0), (FACE + 0.011, 0.062), (FACE + 0.008, 0.068), (FACE, 0.070), (0.056, 0.070)], x0, x1), SKIRTING))
            if foot:
                seen.append(Part(moulding([(0.056, CUT - 0.030), (FACE + 0.006, CUT - 0.030), (FACE + 0.013, CUT - 0.022), (FACE + 0.013, CUT - 0.007), (FACE + 0.006, CUT - 0.001), (0.056, CUT - 0.001)], x0, x1), decor.darker(foot, 0.55)._replace(stuff="", rough=0.35)))
            if stripe and glazed:
                (tall, first), z = TILE[1], TILE[1][1] + 5 * TILE[1][0]
                seen.append(_on_wall(tiled([box_of(x0, x1, z, z + tall)], depth=FACE + 0.0003), stripe, begins))
            elif stripe:
                kind = int(rng.integers(900))
                seen += _traces(stripe, begins, lambda v: 0.62 + 0.42 * decor._clouds(1.7 * v[:, 0], 1.7 * v[:, 2], kind) + 0.30 * decor._clouds(9 * v[:, 0], 9 * v[:, 2], kind + 1), (x0, x1, 0.80, 0.94), 0.02, ((0.0, 1.0, 0.0),))
            if dust:  # most of it in the corners
                y0, u = FACE + 0.011, rng.uniform(0, 1)
                seen.append(_lying(_film("swept", dust), x0, x1, y0, y0 + rng.uniform(0.18, 0.28), LIES, (u, u + (x1 - x0) / 1.6)))
                for s, x in ((-1, x0), (1, x1)):
                    if 2.8 < abs(x) < 3.0:
                        big = rng.uniform(0.25, 0.45)
                        seen.append(_lying(_film("dust", dust), min(x, x - s * big), max(x, x - s * big), y0, y0 + big, LIES + 0.0004, (0.5, 0.0) if s > 0 else (0.0, 0.5), (0.5, 1.0)))
            # Dirt above the floor, where shoes, mops and water have been
            kind = int(rng.integers(900))
            reach = lambda v: 0.080 + 0.040 * decor._clouds(1.1 * v[:, 0], 0 * v[:, 0], kind) + 0.018 * decor._clouds(6 * v[:, 0], 4 * v[:, 2], kind + 1) + 0.014 * decor._clouds(19 * v[:, 0], 13 * v[:, 2], kind + 2) - (v[:, 2] - 0.068)
            free = [box for box in torn if x0 < box[0] < x1 and box[2] < 0.34]
            for a, b, top in [(a, b, 0.30) for a, b, *_ in _around(x0, x1, 0.0, 1.0, [(p, q, 0.0, 1.0) for p, q, *_ in free])] + [(p, q, low_) for p, q, low_, _ in free if low_ > 0.12]:
                seen += _traces(foot or wall, begins, reach, (a, b, 0.068, top), 0.028, GRIME, DIRT)

        # Water that has run down, and where pictures hung
        for x in places[:1] if rng.random() < 0.7 and not foot else ():
            kind, wide, long = int(rng.integers(900)), rng.uniform(0.18, 0.42), rng.uniform(0.5, 1.5)
            wet = lambda v: 1.0 - ((v[:, 0] - x) / wide) ** 2 - ((WALL_HIGH - v[:, 2]) / long) ** 2 + 0.42 * decor._clouds((v[:, 0] - x) / wide, 0.35 * (WALL_HIGH - v[:, 2]) / wide, kind) + 0.14 * decor._clouds(4 * v[:, 0] / wide, 0.7 * v[:, 2] / wide, kind + 1)
            box = max(x - 1.35 * wide, -end), min(x + 1.35 * wide, end), max(WALL_HIGH - 1.35 * long, 0.40), WALL_HIGH - 0.001
            seen += _traces(wall, begins, wet, box, 0.026, ((0.0, 0.80, 0.16), (0.05, 0.86, 0.12), (0.12, 0.92, 0.07), (0.62, 0.88, 0.12), (0.68, 0.94, 0.05)), WATER)
            places = places[1:]
        for x in places[:1] if bare else ():
            wide, tall = rng.uniform(0.55, 0.90) / 2, rng.uniform(0.50, 0.85)
            z = 1.18 + rng.uniform(0, 0.15)
            seen += [_on_wall(tiled([box_of(x - wide - e, x + wide + e, z - e, z + tall + e)], depth=FACE + 0.0002 + 0.0001 * i), decor.darker(wall, s), begins) for i, (e, s) in enumerate(((0.022, 0.93), (0.007, 0.86), (0.0, 1.05)))]
            seen += [Part(put(screw(0.0045, 0.012), (x + s * 0.7 * wide, FACE, z + tall - 0.05), (0, 1, 0)), STEEL) for s in (1, -1)]
        cracks = [_crack(s * (gap + 0.004), 2.20, math.pi / 2 - s * rng.uniform(0.3, 1.0), rng.uniform(0.3, 0.6), rng) for s in (1, -1) if rng.random() < 0.5] if open_ and not seams else []
        for box in torn:
            cracks += [_crack((box[0] + box[1]) / 2 + 0.33 * (box[1] - box[0]) * math.cos(t), (box[2] + box[3]) / 2 + 0.33 * (box[3] - box[2]) * math.sin(t), t, rng.uniform(0.2, 0.7), rng) for t in rng.uniform(0, math.tau, 2)]
        if cracks:
            line_ = decor._within(join(*cracks), -end, end, 0.08, WALL_HIGH - 0.01)
            seen += [Part(line_, CRACK)] if line_ else []
        for s, name, x, z in fit:
            if s == side:
                seen += placed(_fitting(name), (x, FACE, z))
        for half, bucket in zip(art.halved(placed(seen, line, yaw), CUT), (low, high)):
            bucket += half
        if open_:
            for half, bucket in zip(halves(placed(_doorway(), line, yaw)), (low, high)):
                bucket += half
    return Piece("walls", low, [], 6.0, 6.0, high=high)


def exit_sign() -> Piece:
    """Over a doorway that leads to an exit: a case of aluminium with a lit film behind acrylic."""
    z = 2.40
    man = [
        upright(disc(-0.050, z + 0.050, 0.014, 22), 0.0005),
        stroke(-0.060, z + 0.030, -0.078, z - 0.010, 0.024, 0.0005),
        stroke(-0.078, z - 0.010, -0.052, z - 0.030, 0.013, 0.0005), stroke(-0.052, z - 0.030, -0.058, z - 0.058, 0.012, 0.0005),
        stroke(-0.080, z - 0.010, -0.100, z - 0.036, 0.013, 0.0005), stroke(-0.100, z - 0.036, -0.124, z - 0.040, 0.012, 0.0005),
        stroke(-0.060, z + 0.028, -0.034, z + 0.006, 0.010, 0.0005), stroke(-0.066, z + 0.028, -0.096, z + 0.020, 0.010, 0.0005),
        *(moved(upright(disc(0, 0, r, 14), 0.0005), (x, 0, z + dz)) for x, dz, r in ((-0.078, -0.010, 0.0085), (-0.052, -0.030, 0.0062), (-0.100, -0.036, 0.0062))),
    ]
    arrow = [stroke(0.095, z - 0.052, 0.095, z + 0.020, 0.024, 0.0005), upright([(0.050, z + 0.012), (0.140, z + 0.012), (0.095, z + 0.060)], 0.0005)]
    border = edging([(-0.163, z - 0.066), (0.163, z - 0.066), (0.163, z + 0.066), (-0.163, z + 0.066)], [(0.0, 0.0), (0.0, 0.0005), (0.0025, 0.0005), (0.0025, 0.0)], closed=True)
    rim = edging([(-0.185, z - 0.082), (0.185, z - 0.082), (0.185, z + 0.082), (-0.185, z + 0.082)], [(0.0, -0.005), (0.0, 0.0270), (0.003, 0.0300), (0.011, 0.0300), (0.012, 0.0262)], closed=True)
    screws = [put(screw(0.0036, 0.0014), (s * 0.179, 0.0296, z + t * 0.076), (0, 1, 0)) for s in (1, -1) for t in (1, -1)]
    case = [Part(join(rim, _slab(-0.180, 0.180, -0.005, 0.020, z - 0.077, z + 0.077)), BLACK), Part(join(*screws), STEEL), Part(_slab(-0.1735, 0.1735, 0.020, 0.0262, z - 0.0705, z + 0.0705), SIGN)]
    return Piece("exit sign", [], [], 0.37, 0.04, (), (shine((0, 0.16, z - 0.05), (0.25, 1.0, 0.5), 9, 0.03),), [*case, Part(moved(border, (0, 0.0262, 0)), SIGN_PALE), *fronted([Part(moved(join(*man, *arrow), (0, -0.0267, 0)), SIGN_PALE)])])


def floor_arrow() -> Piece:
    """Film on the floor that glows for a long time after the lamps went out. Shoes have worn it. It points along y."""
    x, y = np.meshgrid(np.linspace(-0.126, 0.126, 43), np.linspace(-0.062, 0.412, 80), indexing="ij")
    p = np.column_stack([x.ravel(), y.ravel()])
    inside = np.max([np.minimum(0.112 - np.abs(p[:, 0]), 0.0205 - np.abs(p[:, 1] - at - 0.050 + 0.68 * np.abs(p[:, 0])) / 1.21) for at in (0.0, 0.16, 0.32)], axis=0)
    worn_ = 0.030 * (1.90 + 0.8 * decor._clouds(9 * p[:, 0], 6 * p[:, 1], 31) + 0.70 * decor._clouds(42 * p[:, 0], 22 * p[:, 1], 32))
    model = []
    for field, up, colour in ((inside + 0.0028 + 0.002 * decor._clouds(30 * p[:, 0], 30 * p[:, 1], 33), 0.0007, FILM_DIRT), (np.minimum(inside, worn_), 0.0013, FAINT)):
        v, faces = woven(np.column_stack([p, np.full(len(p), up)]), *x.shape)
        model.append(Part(parted((v, np.asarray(faces)[:, ::-1]), -field)[0], colour))
    return Piece("arrow", model, [], 0.2, 0.4)


def spotlight(way, alive: bool = True) -> Piece:
    """Hangs from a rail under the ceiling and points in a direction. Centred on its joint."""
    way = np.asarray(way, dtype=float) / np.linalg.norm(way)
    lean, yaw = math.acos(-way[2]), math.atan2(-way[1], -way[0])
    ribs = [p for z in (0.024, 0.032, 0.040, 0.048) for p in ((0.036, z), (0.036, z + 0.0035), (0.0295, z + 0.0045), (0.0295, z + 0.0075))]
    can = turned([(0.0, -0.046), (0.0265, -0.046), (0.0325, -0.068), (0.0365, -0.068), (0.0365, -0.036), (0.0345, -0.034), (0.0345, 0.022), *ribs, (0.030, 0.058), (0.0, 0.058)], 40)
    yoke = [_slab(-0.009, 0.009, s * 0.0395 - 0.001, s * 0.0395 + 0.001, -0.012, 0.063, 0.0008) for s in (1, -1)] + [_slab(-0.009, 0.009, -0.0405, 0.0405, 0.061, 0.063)]
    knobs = [put(screw(0.0065, 0.004), (0, s * 0.0405, 0), (0, s, 0)) for s in (1, -1)]
    rail = moulding([(-0.018, 2.500), (-0.006, 2.500), (-0.006, 2.512), (0.006, 2.512), (0.006, 2.500), (0.018, 2.500), (0.018, 2.535), (-0.018, 2.535)], -0.45, 0.45)
    hangers = [cylinder(0.0035, 0.033, (s * 0.33, 0, 2.567), 10) for s in (1, -1)] + [cylinder(0.020, 0.004, (s * 0.33, 0, 2.596), 20) for s in (1, -1)]
    box = [_slab(-0.055, 0.055, -0.0165, 0.0165, 2.484, 2.503, 0.003), cylinder(0.0065, 0.006, (0, 0, 2.478), 14)]
    lens = turned([(0.0, -0.0463), (0.0262, -0.0463), (0.0262, -0.0480), (0.018, -0.0502), (0.0, -0.0515)], 32)
    model = [
        Part(join(rail, *box, *(moved(part, (0, 0, 2.41), yaw) for part in yoke), moved(can, (0, 0, 2.41), yaw, lean)), BLACK),
        Part(join(*hangers, *(moved(part, (0, 0, 2.41), yaw) for part in knobs)), STEEL), Part(moved(lens, (0, 0, 2.41), yaw, lean), BULB if alive else DEAD),
    ]
    return Piece("spotlight", [], [], 0.9, 0.1, high=model)


def safety_light() -> Piece:
    """On the ceiling: it runs on a battery, and its few cold diodes are all that is still on in most rooms."""
    top = WALL_HIGH
    body = [_slab(-0.180, 0.180, -0.065, 0.065, top - 0.030, top + 0.001, 0.012), *(_slab(s * 0.176 - 0.006, s * 0.176 + 0.006, -0.060, 0.060, top - 0.052, top - 0.028, 0.004) for s in (1, -1))]
    ribs = [moved(cylinder(0.0042, 0.168, sides=8), (0, y, top - 0.050), 0, math.pi / 2) for y in np.linspace(-0.048, 0.048, 13)]
    glass = [_slab(-0.172, 0.172, -0.056, 0.056, top - 0.050, top - 0.029, 0.010), *ribs]
    pins = [put(screw(0.005, 0.002), (s * 0.176, 0, top - 0.052), (0, 0, -1)) for s in (1, -1)]
    return Piece("safety light", [], [], 0.36, 0.13, high=[Part(join(*body), VENT), Part(join(*glass), SAFE), Part(join(*pins), STEEL)])


def ducts(long: float) -> Piece:
    """A winding pipe for air under the ceiling with an opening, pipes for water with sprinklers, and cables that hang out. Centred, along x."""
    rng = np.random.default_rng(round(long * 10))
    half, z, r = long / 2, 2.42, 0.148
    t = np.arange(0, long / 0.105, 1 / 20)
    seam = tube(np.column_stack([t * 0.105 - half, r * np.cos(math.tau * t), z + r * np.sin(math.tau * t)]), 0.0024, 4)
    joints = np.arange(-half + 0.55, half, 1.5)
    flange = moved(turned([(r - 0.002, -0.017), (r + 0.006, -0.017), (r + 0.008, -0.012), (r + 0.004, -0.004), (r + 0.004, 0.004), (r + 0.008, 0.012), (r + 0.006, 0.017), (r - 0.002, 0.017)], 48), lean=math.pi / 2)
    strap = moved(turned([(r + 0.001, -0.013), (r + 0.0035, -0.013), (r + 0.0035, 0.013), (r + 0.001, 0.013)], 48), lean=math.pi / 2)
    metal = [moved(cylinder(r, half, sides=48), (0, 0, z), 0, math.pi / 2), seam, *(moved(flange, (x, 0, z)) for x in joints), *(moved(strap, (x + 0.75, 0, z)) for x in joints if x + 0.75 < half)]
    rods = [cylinder(0.0036, 0.022, (x + 0.75, 0, z + r + 0.018), 10) for x in joints if x + 0.75 < half]
    air = placed([*_fitting("grille"), Part(_slab(-0.225, 0.225, -0.110, 0.001, -0.115, 0.115), ZINC)], (0.35, -(r + 0.015) * 0.87, z - (r + 0.015) * 0.5), math.pi, roll=-0.52)
    small = [moved(cylinder(0.0240 if y < 0.3 else 0.0135, half, sides=20), (0, y, 2.53), 0, math.pi / 2) for y in (0.26, 0.36)]
    collars = [moved(cylinder(0.0300, 0.020, sides=20), (x, 0.26, 2.53), 0, math.pi / 2) for x in (-half + 1.2, half - 1.4)]
    clamps = [part for x in np.arange(-half + 0.4, half, 1.2) for part in (moved(ring(0.026, 0.0022, sides=24, around=6), (x, 0.26, 2.53), 0, math.pi / 2), cylinder(0.0035, 0.022, (x, 0.26, 2.578), 10), moved(ring(0.0150, 0.0018, sides=20, around=6), (x, 0.36, 2.53), 0, math.pi / 2), cylinder(0.0030, 0.028, (x, 0.36, 2.572), 10))]
    heads = [moved(turned([(0.0, 0.0), (0.017, 0.0), (0.017, -0.0015), (0.005, -0.0015), (0.005, -0.018), (0.0085, -0.019), (0.0085, -0.034), (0.0, -0.034)][::-1], 18), (x, 0.26, 2.508)) for x in (-half + 1.2, half - 1.4)]
    loose = []
    for i in range(4):
        x, y, down = rng.uniform(-half, half), rng.choice([-0.24, 0.42]) + rng.uniform(-0.03, 0.03), rng.uniform(0.20, 0.50)
        loose.append(tube(curve([(x, y, 2.60), (x + 0.02, y, 2.60 - 0.3 * down), (x - 0.02, y + 0.02, 2.60 - 0.7 * down), (x + 0.03, y + 0.05, 2.60 - down)], 18), 0.0042, 8))
    return Piece("ducts", [], [], long, 0.4, high=[Part(join(*metal), ZINC), *air, Part(join(small[0], *collars), RED), Part(join(small[1], *clamps, *rods, *heads), STEEL), Part(join(*loose), MATT)])


def laser_post(heights) -> Piece:
    """Sends beams to the next one: a black aluminium post with a smoked window on each side, and behind these the lenses. Centred."""
    half, turns = 0.026, np.arange(4) * math.pi / 2
    body = [prism(slotted(half, (0.0,), wide=0.031, deep=0.004), 0.010, 1.156), rounded_block((0.055, 0.055, 0.0045), 0.010, (0, 0, 0.0045)), rounded_block((0.0315, 0.0315, 0.021), 0.004, (0, 0, 0.030))]
    body += [rounded_block((0.0285, 0.0285, 0.009), 0.005, (0, 0, 1.163))]
    panes = [moved(_slab(half - 0.0038, half - 0.0008, -0.0145, 0.0145, 0.054, 1.152), yaw=a) for a in turns]
    steel = [moved(nut(0.0075, 0.0055), (0.041 * x, 0.041 * y, 0.009), 0.4 * x + y) for x in (1, -1) for y in (1, -1)] + [moved(put(screw(0.0035, 0.0016), (0.0312, 0.017, z), (1, 0, 0)), yaw=a) for a in turns for z in (0.021, 0.040)]
    steel += [moved(put(turned([(0.0062, 0.0), (0.0100, 0.0), (0.0100, 0.0012), (0.0088, 0.0020), (0.0062, 0.0008)], 24), (half - 0.0010, 0, z), (1, 0, 0)), yaw=a) for a in turns for z in heights]
    lenses = [moved(put(turned([(0.0, 0.0), (0.0062, 0.0), (0.0050, 0.0010), (0.0, 0.0016)], 20), (half - 0.0010, 0, z), (1, 0, 0)), yaw=a) for a in turns for z in heights]
    signs = [moved(prism([(-0.0115 * k, -0.0068 * k), (0.0115 * k, -0.0068 * k), (0.0, 0.0132 * k)], 0.0, 0.0003 + 0.0002 * i), (half - 0.0008, 0, 0.885), math.pi / 2, 0, math.pi / 2) for i, k in enumerate((1.0, 0.78))]
    rays = [moved(moved(block((0.0004, 0.0036, 0.0001), (0, 0, 0.0006)), (0, 0.0, 0), i * math.pi / 4), (half - 0.0008, 0, 0.8865), math.pi / 2, 0, math.pi / 2) for i in range(4)]
    model = [
        Part(join(*body), POST), Part(join(*panes), SMOKED), Part(join(*steel), STEEL), Part(join(*lenses), LENS),
        Part(join(*(moved(signs[0], yaw=a) for a in turns)), YELLOW), Part(join(*(moved(mesh, yaw=a) for mesh in rays for a in turns)), MATT),
    ]
    return Piece("laser post", model, [_solid(-0.030, 0.030, -0.030, 0.030, 0, 1.20)], 0.06, 0.06)


def _split(p: np.ndarray, side: np.ndarray) -> list[np.ndarray | None]:
    """A pane cut along a straight line: what is before it and what is behind. `side` says for each corner how far before it that is."""
    found = []
    for s in (1, -1):
        kept = [q for a, b, i, j in zip(p, np.roll(p, -1, axis=0), side, np.roll(side, -1)) for q in ([a] if s * i >= 0 else []) + ([a + (b - a) * i / (i - j)] if i * j < 0 else [])]
        found.append(np.array(kept) if len(kept) > 2 else None)
    return found


def _splinters(outline, count: int, rng) -> list[np.ndarray]:
    """A pane broken into so many pieces, each with its middle at the origin."""
    parts = [np.asarray(outline, dtype=float)]
    while len(parts) < count:
        size = np.array([abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) for p in parts]) ** 0.75
        p = parts.pop(rng.choice(len(parts), p=size / size.sum()))
        turn = rng.uniform(0, math.pi)
        parts += [q for q in _split(p, (p - rng.dirichlet(np.full(len(p), 1.5)) @ p) @ (-math.sin(turn), math.cos(turn))) if q is not None]
    return [p - p.mean(axis=0) for p in parts]


def _struck(lo: np.ndarray, hi: np.ndarray, rng) -> tuple[list, list]:
    """A pane through which something fell. Cracks run from there to all sides and across from one to the next: the pieces that
    are still in the frame, and those that fell out from between the wires."""
    c, n, left, bare = lo + (hi - lo) * rng.uniform(0.32, 0.68, 2), int(rng.integers(8, 13)), [], []
    turns = (np.arange(n) + rng.uniform(-0.38, 0.38, n)) * math.tau / n
    for a, b in zip(turns, np.append(turns[1:], turns[0] + math.tau)):
        p = np.array([lo, (hi[0], lo[1]), hi, (lo[0], hi[1])])
        for turn, s in ((a, 1), (b, -1)):
            p = _split(p, s * (p - c) @ (-math.sin(turn), math.cos(turn)))[0]
        way = np.array([math.cos((a + b) / 2 + rng.normal(0, 0.3)), math.sin((a + b) / 2 + rng.normal(0, 0.3))])
        long = ((p - c) @ way).max()
        p, _ = _split(p, (p - c) @ way - long * rng.uniform(0.10, 0.42))
        for far, falls, held in ((rng.uniform(0.45, 0.85), 0.72, 0.35), (None, 0.30, 0.7)):
            rest, p = _split(p, (p - c) @ way - long * far) if far and p is not None else (None, p)
            if p is not None and rng.random() < falls:
                bare += [p] if rng.random() < held else []
            elif p is not None:
                turn = rng.uniform(0, math.pi)
                left += [q for q in (_split(p, (p - p.mean(axis=0)) @ (math.cos(turn), math.sin(turn))) if rng.random() < 0.5 else [p]) if q is not None]
            p = rest
    return left, bare


def _pane(lo, hi, z: float, broken: bool, rng) -> tuple[list, list, list]:
    """An old pane of wired glass that lies at a height: glass, wires, and the dirt on it, most of it along its putty."""
    lo, hi = np.asarray(lo), np.asarray(hi)
    left, bare = _struck(lo, hi, rng) if broken else ([np.array([lo, (hi[0], lo[1]), hi, (lo[0], hi[1])])], [])
    glass, wires, dirt = [], [], []
    for p in left:
        c = p.mean(axis=0)
        p = p - c
        p = p * (1 - 0.0006 / np.linalg.norm(p, axis=1, keepdims=True))
        lean, roll = rng.normal(0, 0.010, 2) if broken else (0.0, 0.0)  # each hangs a little differently in the wires
        glass.append(moved(prism(p, 0, 0.006), (*c, z), 0, lean, roll))
        under, n = moved((np.column_stack([p, np.full(len(p), -0.002)]), np.array([(0, i + 1, i) for i in range(1, len(p) - 1)])), (*c, z), 0, lean, roll), len(p)
        dirt.append(Skin(*under, (p + c - lo) / (hi - lo), np.tile((0.0, 0.0, -1.0), (n, 1))))
    for k in (0, 1):
        for s in np.arange(lo[1 - k] + 0.012, hi[1 - k] - 0.005, 0.025):
            line = np.arange(lo[k] + 0.004, hi[k], 0.008)
            p = np.column_stack([line, np.full(len(line), s)][:: 1 if k == 0 else -1])
            held = np.concatenate([[False], _shape(p, left + bare) > 0 if broken else np.ones(len(p), dtype=bool), [False]])
            for i, j in zip(np.flatnonzero(~held[:-1] & held[1:]), np.flatnonzero(held[:-1] & ~held[1:]) - 1):
                half = np.array([0.0005, 0.0005, 0.0005])
                half[k] = (line[j] - line[i]) / 2 + 0.004
                wires.append(block(half, (*(p[i] + p[j]) / 2, z + 0.003)))
                for end, out in ((i, -1), (j, 1)):
                    if 0 < end < len(line) - 1 and rng.random() < 0.4:
                        u, long = np.linspace(0, 1, 5), rng.uniform(0.01, 0.07)
                        loose = np.column_stack([np.zeros((5, 2)), z + 0.003 - 0.5 * long * u**2])
                        loose[:, k], loose[:, 1 - k] = p[end, k] + out * 0.8 * long * u, s + rng.normal(0, 0.2) * long * u**2
                        wires.append(tube(loose, 0.0006, 4))
    return glass, wires, dirt


def _puddle(wide: float, deep: float, seed: int, floor: Paint) -> Model:
    """Rain on a floor: it is damp around, and within that lies water that mirrors what is above."""
    x, y = np.meshgrid(np.linspace(-1.4 * wide, 1.4 * wide, 72), np.linspace(-1.4 * deep, 1.4 * deep, 72), indexing="ij")
    p, q = x.ravel() / wide, y.ravel() / deep
    v, faces = woven(np.column_stack([x.ravel(), y.ravel(), np.full(x.size, LIES + 0.0012)]), *x.shape)
    water = parted((v, np.asarray(faces)[:, ::-1]), p * p + q * q - 1 - 0.40 * decor._clouds(0.8 * p, 0.8 * q, seed) - 0.05 * decor._clouds(2.6 * p, 2.6 * q, seed + 1))[0]
    return [_lying(_film("damp", "17150f", 0.4), -1.75 * wide, 1.75 * wide, -1.75 * deep, 1.75 * deep, LIES + 0.0002), Part(water, decor.darker(floor, 0.70)._replace(rough=0.05, coat=1.0, bump=0.0))]


def skylight(wide: float, deep: float, hole, floor: Paint | None = None) -> Piece:
    """The dark ceiling of a hall with an old window of steel and wired glass in it, half of which is broken and
    lies on the floor. Centred. `hole` is x0, x1, y0 and y1. With `floor`, the paint of that, it has rained in."""
    x0, x1, y0, y1 = hole
    w, d, z = wide / 2, deep / 2, WALL_HIGH
    slabs = [_slab(-w, x0, -d, d, z, z + 0.05), _slab(x1, w, -d, d, z, z + 0.05), _slab(x0, x1, -d, y0, z, z + 0.05), _slab(x0, x1, y1, d, z, z + 0.05)]
    curb = [_slab(x0 - 0.04, x0, y0 - 0.04, y1 + 0.04, z - 0.03, z + 0.35), _slab(x1, x1 + 0.04, y0 - 0.04, y1 + 0.04, z - 0.03, z + 0.35), _slab(x0, x1, y0 - 0.04, y0, z - 0.03, z + 0.35), _slab(x0, x1, y1, y1 + 0.04, z - 0.03, z + 0.35)]
    across, along = max(2, round((x1 - x0) / 0.62)), max(2, round((y1 - y0) / 0.75))
    u, v = (x1 - x0) / across, (y1 - y0) / along
    tee = [(-0.004, 0.232), (0.004, 0.232), (0.004, 0.270), (0.020, 0.270), (0.020, 0.276), (-0.020, 0.276), (-0.020, 0.270), (-0.004, 0.270)]
    bars = [moved(moulding([(a, z + b) for a, b in tee], y0, y1), (x, 0, 0), math.pi / 2) for x in np.linspace(x0, x1, across + 1)[1:-1]]
    bars += [moulding([(y + a, z + b) for a, b in tee], x0, x1) for y in np.linspace(y0, y1, along + 1)[1:-1]]
    rng = np.random.default_rng(4)
    glass, wires, dirt, leaves = [], [], [], []
    for i in range(across):
        for j in range(along):
            a, b, luck = x0 + u * i, y0 + v * j, rng.random()
            if luck > 0.86:  # nothing is left of it
                continue
            found = _pane((a + 0.006, b + 0.006), (a + u - 0.006, b + v - 0.006), z + 0.277, luck > 0.42, rng)
            glass, wires, dirt = glass + found[0], wires + found[1], dirt + found[2]
            for _ in range(rng.integers(2, 7) if luck <= 0.42 else 0):
                at, turn, big = (a + rng.uniform(0.05, u - 0.05), b + rng.uniform(0.05, v - 0.05), z + 0.284), rng.uniform(0, 6), rng.uniform(0.018, 0.045)
                leaves.append(moved(prism([(-big, 0), (-0.3 * big, -0.42 * big), (0.5 * big, -0.33 * big), (big, 0), (0.5 * big, 0.33 * big), (-0.3 * big, 0.42 * big)], 0, 0.0006), at, turn, rng.uniform(-0.2, 0.2)))
    faces, edges, ends = [], [], []
    for piece in [piece for _ in range(4) for piece in _splinters([(0, 0), (u, 0), (u, 0.8 * v), (0, 0.8 * v)], 42, rng)]:
        if (big := np.ptp(piece, axis=0).max()) > 0.30:
            continue
        at, turn, lean = (rng.normal((x0 + x1) / 2, 0.29 * (x1 - x0)), rng.normal((y0 + y1) / 2, 0.27 * (y1 - y0)), 0.0008), rng.uniform(0, 6), rng.normal(0, 0.012 / max(big, 0.02) * 0.4)
        points, sides = prism(piece, 0, 0.0058)
        points = moved((points, sides), (*at[:2], at[2] + big / 2 * abs(math.sin(lean))), turn, lean)[0]
        edges.append((points, sides.reshape(-1, 4, 3)[:, :2].reshape(-1, 3)))
        faces.append((points, sides.reshape(-1, 4, 3)[:, 3]))
        for s in np.arange(-big, big, 0.025) if big > 0.09 else ():  # the wires in it stick out where it broke
            line = np.column_stack([np.linspace(-0.55 * big, 0.55 * big, 24), np.full(24, s)])
            held = line[_shape(line, [piece]) > -0.012]
            if len(held) > 2:
                ends.append(moved(block((np.ptp(held[:, 0]) / 2, 0.0005, 0.0005), (held[:, 0].mean(), s, 0.0030)), (*at[:2], at[2] + big / 2 * abs(math.sin(lean))), turn, lean))
    high = [Part(join(*slabs), CEILING), Part(join(*curb), CONCRETE_DARK), Part(join(*bars, *wires), RUSTY), Part(join(*glass), OLD_GLASS), Part(join(*dirt), _film("pane", "2a2a1f")), Part(join(*leaves), LEAF)]
    low = [Part(join(*faces), FALLEN), Part(join(*edges), GLASS_EDGE), Part(join(*ends), RUSTY)]
    for i, (x, y, w, d) in enumerate(((-0.15, 0.40, 0.55, 0.26), (-0.98, 0.92, 0.24, 0.30), (0.62, 0.24, 0.13, 0.08)) if floor else ()):  # it has rained in
        low += placed(_puddle(w, d, 70 + i, floor), (x, y, 0))
    return Piece("skylight", low, [], wide, deep, high=high)


def rubble(seed: int, wide: float = 0.5, skin: Paint = WHITE) -> Piece:
    """Plaster that has come down, with the paint `skin` on one side. Centred. It is so low that wheels go over it."""
    return Piece("rubble", _debris(round(64 * wide), wide, 0.85 * wide, 0.060, seed, skin), [], wide, wide)


def cable(points) -> Piece:
    """A rubber cable that lies on the floor, taped down here and there."""
    line = hanging([(x, y, 0.0052) for x, y in points], 9)
    way = np.gradient(line, axis=0)
    tapes = [moved(rounded_block((0.030, 0.052, 0.0009), 0.001, (0, 0, 0)), (*line[i, :2], 0.0010), math.atan2(way[i, 1], way[i, 0]) + 0.1 * (-1) ** k) for k, i in enumerate((len(line) // 4, 2 * len(line) // 3))]
    humps_ = [moved(scaled(cylinder(1.0, 0.030, sides=16), (0.0075, 0.0135, 1.0)), (*line[i, :2], 0.0035), math.atan2(way[i, 1], way[i, 0]) + 0.1 * (-1) ** k, math.pi / 2) for k, i in enumerate((len(line) // 4, 2 * len(line) // 3))]
    return Piece("cable", [Part(tube(line, 0.0050, 10), RUBBER), Part(join(*tapes, *humps_), TAPE)], [], 1.0, 1.0)


# ---------------------------------------------------------------- plinths and what stands on them


def _shard(big: float, thick: float, rng) -> Mesh:
    """A broken piece of something flat that lies on z = 0. `thick` is a share of its size, or metres if that is less."""
    sides = int(rng.integers(4, 8))
    turn = np.sort((np.arange(sides) + rng.uniform(-0.32, 0.32, sides)) * math.tau / sides)
    out = big * rng.uniform(0.6, 1.1, sides)
    x, y, thick = out * np.cos(turn), out * np.sin(turn) * rng.uniform(0.55, 1.0), thick if thick < 0.01 else thick * big
    return loft([np.column_stack([x * k, y * k, np.full(sides, up)]) for k, up in ((0.86, 0.0), (1.0, 0.35 * thick), (0.97, thick))])


def _box(x0, x1, y0, y1, z0, z1, edge: float = 0.002) -> Mesh:
    """A box whose upright edges and upper edges are broken a little, as with sandpaper."""
    def around(inward):
        a, b, c, d, e = x0 + inward, x1 - inward, y0 + inward, y1 - inward, edge
        return [(a + e, c), (b - e, c), (b, c + e), (b, d - e), (b - e, d), (a + e, d), (a, d - e), (a, c + e)]
    return loft([[(*p, z) for p in around(inward)] for inward, z in ((0.0, z0), (0.0, z1 - edge), (edge, z1))])


def _foot_marks(colour: Paint, sides, z0: float, high: float, seed: int) -> Model:
    """Dirt at the foot of something that stands in a public room: on each side, given as its middle, half its width and where it looks."""
    model = []
    for i, (x, y, half, yaw) in enumerate(sides):
        reach = lambda v: 0.060 + 0.030 * decor._clouds(3 * v[:, 0], 2 * v[:, 2], seed + i) + 0.022 * decor._clouds(13 * v[:, 0], 8 * v[:, 2], seed + 20 + i) + 0.014 * decor._clouds(40 * v[:, 0], 30 * v[:, 2], seed + 40 + i) - 0.75 * (v[:, 2] - z0)
        model += placed(_traces(colour, 0.37 * i, reach, (-half, half, z0, z0 + high), 0.012, GRIME, DIRT, 0.0003), (x, y, 0), yaw)
    return model


def _card(x: float, y: float, z: float, seed: int) -> Model:
    """What an exhibit is called, on a card under a small plate of acrylic, on something that looks along y."""
    rng, ink = np.random.default_rng([seed, 3]), []
    for up, tall, long in ((0.018, 0.0052, 0.052), (0.008, 0.0026, 0.068), (0.001, 0.0022, 0.074), (-0.005, 0.0022, 0.070), (-0.011, 0.0022, 0.074), (-0.017, 0.0022, 0.031)):
        at = 0.040
        while at > 0.040 - long:
            word = min(rng.uniform(1.6, 6.0) * tall, at - 0.040 + long + 0.004)
            ink.append(box_of(at - word, at, up, up + tall))
            at -= word + 0.9 * tall
    pins = [put(screw(0.0030, 0.0018), (s * 0.0455, 0.0028, 0.0245), (0, 1, 0)) for s in (1, -1)]
    return placed([Part(_slab(-0.050, 0.050, 0.0, 0.0028, -0.0300, 0.0300, 0.001), CREAM), Part(tiled(ink, depth=0.0031), INK), Part(join(*pins), STEEL)], (x, y, z), lean=rng.normal(0, 0.008))


def _dense(mesh: Mesh, places, far: float, step: float) -> Mesh:
    """The same surface with smaller faces near some places, for what is to be uneven there."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    for _ in range(40):
        corners = v[f]
        long = np.linalg.norm(corners - np.roll(corners, -1, axis=1), axis=2)
        near = np.any([np.linalg.norm(np.clip(at, corners.min(axis=1), corners.max(axis=1)) - at, axis=1) < far for at in places], axis=0)
        some = near & (long.max(axis=1) > step)
        if not some.any():
            break
        first, of = long[some].argmax(axis=1), np.arange(some.sum())
        a, b, c = (f[some][of, (first + k) % 3] for k in range(3))
        v, middle = np.vstack([v, (v[a] + v[b]) / 2]), len(v) + of
        f = np.vstack([f[~some], np.column_stack([a, middle, c]), np.column_stack([middle, b, c])])
    return v, f


def plinth(high: float, wide: float = 0.38, chipped: bool = False, colour: Paint = WHITE) -> Piece:
    """A box of painted board that stands on a dark foot, with a card about what is on it. Its edges have been knocked, and a corner may be off."""
    w, seed = wide / 2, round(100 * high + 1000 * wide)
    rng = np.random.default_rng(seed)
    body, core = _box(-w, w, 0.0, wide, 0.030, high), _box(-w + 0.001, w - 0.001, 0.001, wide - 0.001, 0.031, high - 0.001, 0.0005)
    planes, bites = [], []
    for way, back in (((1.0, 1.0, 0.75), 0.062), ((0.55, 1.0, 1.35), 0.050), ((1.0, 0.45, 0.30), 0.040), ((0.30, 0.75, 1.0), 0.030)) if chipped else ():
        way = np.array(way) / np.linalg.norm(way) + rng.normal(0, 0.05, 3)
        way /= np.linalg.norm(way)
        planes.append((way, float(way @ (w, wide, high)) - back))
    for i in range(7):  # upright edges and upper ones
        s, t, r = rng.choice([-1, 1]), rng.choice([0, 1]), rng.uniform(0.018, 0.055)
        at, out = ((s * w, t * wide, rng.uniform(0.30, 1.0) * high), (s, 2 * t - 1, 0)) if i < 4 else ((rng.uniform(-w, w), t * wide, high), (0, 2 * t - 1, 1)) if i < 6 else ((s * w, rng.uniform(0, wide), high), (s, 0, 1))
        bites.append((np.array(at) + np.array(out) / math.sqrt(2) * (r - rng.uniform(0.003, 0.008)), r))
    places = [c - (c - (0, w, 0.6 * high)) / np.linalg.norm(c - (0, w, 0.6 * high)) * r for c, r in bites]
    dense = lambda mesh: _dense(_dense(mesh, [np.array((w, wide, high))], 0.21, 0.011) if chipped else mesh, places, 0.026, 0.0065)
    body, core = dense(body), dense(core)
    off = np.max([body[0] @ way - far for way, far in planes] + [r - np.linalg.norm(body[0] - c, axis=1) for c, r in bites], axis=0)
    body = parted(body, off + 0.0010 + 0.0030 * humps(body[0], 0.020, seed))[0]
    p = core[0]
    for way, far in planes:
        p = p - np.maximum(p @ way - far + 0.0035 * humps(p, 0.030, seed + 5) + 0.0012 * humps(p, 0.008, seed + 6), 0)[:, None] * way
    for c, r in bites:
        off = np.linalg.norm(p - c, axis=1, keepdims=True)
        p = p + (p - c) / off * np.maximum(r - off + 0.0012 * humps(p, 0.008, seed + 7)[:, None], 0)
    seams = [_slab(s * (w - 0.017) - 0.0004, s * (w - 0.017) + 0.0004, wide - 0.001, wide + 0.0002, 0.032, high - 0.030 - 0.16 * (chipped and s > 0)) for s in (1, -1)]
    dark = [_slab(-w + 0.020, w - 0.020, 0.020, wide - 0.020, 0, 0.031)]
    model = [Part(body, colour), Part((p, core[1]), FIBRE), Part(join(*dark), MATT), Part(join(*seams), decor.darker(colour, 0.55)), *_card(0.0, wide, high - 0.090, seed)]
    model += _foot_marks(colour, ((0, wide, w - 0.002, 0.0), (0, 0, w - 0.002, math.pi), (w, w, w - 0.002, -math.pi / 2), (-w, w, w - 0.002, math.pi / 2)), 0.031, 0.20, seed)
    return Piece("plinth", model, [_solid(-w, w, 0, wide, 0, high)], wide, wide, (Spot((0, w, high), "small"),))


def tipped_plinth() -> Piece:
    """It lies on its side. It is hollow, and open below."""
    long, w, t = 0.86, 0.34, 0.016
    skins = [_box(-long / 2, long / 2, 0, w, w - 0.0012, w), _slab(-long / 2, long / 2, w - 0.0012, w, 0.002, w - 0.001), _slab(-long / 2, long / 2, 0, 0.0012, 0.002, w - 0.001), _slab(long / 2 - 0.0012, long / 2, 0.001, w - 0.001, 0.002, w - 0.001)]
    boards = [_slab(-long / 2, long / 2 - 0.0012, a, b, c, e) for a, b, c, e in ((0.001, t, 0.002, w - 0.0012), (w - t, w - 0.001, 0.002, w - 0.0012), (t, w - t, 0.002, t), (t, w - t, w - t, w - 0.0012))]
    boards += [_slab(long / 2 - t, long / 2 - 0.0012, t, w - t, t, w - t), *(_slab(-long / 2 + 0.05, long / 2 - 0.05, y, y + 0.025, z, z + 0.025) for y in (t, w - t - 0.025) for z in (t, w - t - 0.025))]
    rng = np.random.default_rng(8)
    crumbs = []
    for i in range(30):
        crumbs.append(moved(_shard(rng.uniform(0.004, 0.034) * (1 if i < 9 else 0.35), rng.uniform(0.35, 0.8), rng), (long / 2 + rng.exponential(0.09), rng.uniform(0, w), 0.0006), rng.uniform(0, 6)))
    card = placed(_card(0, 0, 0, 5), (long / 2 - 0.095, w, 0.20), 0.0, math.pi / 2)
    marks = _foot_marks(WHITE, ((0, w, long / 2 - 0.004, 0.0),), 0.004, 0.16, 61)
    return Piece("tipped plinth", [Part(join(*skins), WHITE), Part(join(*boards), FIBRE), *card, *marks, Part(join(*crumbs), FIBRE)], [_solid(-long / 2, long / 2, 0, w, 0, w)], long, w)


def bench(colour: Paint | None = None) -> Piece:
    """Four cushions of leather with piping, on a frame of steel."""
    w, d, h = 1.40, 0.46, 0.43
    colour, each = colour or LEATHER, w / 4
    pads = [cushion(each / 2 - 0.0025, d / 2 - 0.004, 0.0390, (-w / 2 + (i + 0.5) * each, d / 2, h - 0.0395)) for i in range(4)]
    outline = [(math.copysign(abs(math.cos(a)) ** 0.28, math.cos(a)) * (each / 2 - 0.002), math.copysign(abs(math.sin(a)) ** 0.28, math.sin(a)) * (d / 2 - 0.0035)) for a in np.linspace(0, math.tau, 49)]
    piping = [tube([(x - w / 2 + (i + 0.5) * each, y + d / 2, h - 0.0395 + z) for x, y in outline], 0.0030, 6) for i in range(4) for z in (0.0095, -0.0290)]
    buttons = [moved(turned([(0.0, 0.0), (0.0115, 0.0), (0.0100, 0.0030), (0.0, 0.0048)], 20), (-w / 2 + (i + 0.5) * each, d / 2 + y, h - 0.0024)) for i in range(4) for y in (-0.095, 0.095)]
    frame = [_slab(-w / 2 + 0.012, w / 2 - 0.012, y, y + 0.028, h - 0.100, h - 0.080, 0.002) for y in (0.028, d - 0.056)] + [_slab(-w / 2 + 0.03, w / 2 - 0.03, 0.05, d - 0.05, h - 0.085, h - 0.079)]
    feet = [part for x in (-w / 2 + 0.16, w / 2 - 0.16) for part in (_slab(x - 0.020, x + 0.020, 0.030, 0.052, 0.004, h - 0.100, 0.002), _slab(x - 0.020, x + 0.020, d - 0.052, d - 0.030, 0.004, h - 0.100, 0.002), _slab(x - 0.020, x + 0.020, 0.030, d - 0.030, h - 0.118, h - 0.098, 0.002), _slab(x - 0.020, x + 0.020, 0.030, d - 0.030, 0.004, 0.016, 0.002))]
    pads_ = [cylinder(0.014, 0.0025, (x, y, 0.0025), 16) for x in (-w / 2 + 0.16, w / 2 - 0.16) for y in (0.041, d - 0.041)]
    solids = [_solid(-w / 2, w / 2, 0, d, h - 0.10, h), *(_solid(x - 0.02, x + 0.02, 0.03, d - 0.03, 0, h - 0.10) for x in (-w / 2 + 0.16, w / 2 - 0.16))]
    return Piece("bench", [Part(join(*pads, *buttons), colour), Part(join(*piping), decor.darker(colour, 0.7)), Part(join(*frame, *feet), TRIM), Part(join(*pads_), MATT)], solids, w, d)


# ---------------------------------------------------------------- the entrance


def _shape(p: np.ndarray, loops) -> np.ndarray:
    """How far points are within an outline with holes in it, and below 0 how far outside of it."""
    near, inside = np.full(len(p), np.inf), np.zeros(len(p), dtype=bool)
    for loop in loops:
        a = np.asarray(loop, dtype=float)
        way = np.roll(a, -1, axis=0) - a
        off = p[:, None] - a
        t = np.clip((off * way).sum(axis=2) / (way**2).sum(axis=1), 0, 1)
        near = np.minimum(near, np.linalg.norm(off - t[..., None] * way, axis=2).min(axis=1))
        crosses = (off[..., 1] >= 0) != (off[..., 1] - way[:, 1] >= 0)
        inside ^= (crosses & (off[..., 0] < off[..., 1] * way[:, 0] / np.where(way[:, 1] == 0, 1, way[:, 1]))).sum(axis=1) % 2 == 1
    return np.where(inside, near, -near)


def ticket_desk() -> Piece:
    """Battens of painted wood around a carcass of black board, some of them knocked off, under a worn top. Who sold the tickets sat at its back."""
    w, d, h = 1.70, 0.72, 0.94
    edge = np.array([(-w / 2, 0.0), (w / 2, 0.0), (w / 2, 0.42), (w / 2 - 0.28, d), (-w / 2, d)])
    middle, rng = np.array([-0.06, 0.34]), np.random.default_rng(12)
    inward = lambda by: middle + (edge - middle) * (1 - by / np.array((0.85, 0.36)))
    battens: list[list[Mesh]] = [[], [], []]
    glue, corners = [], [edge[4] + (0, -d + 0.004), edge[4], edge[3], edge[2], edge[1] + (0, 0.004)]
    for side, (p, q) in enumerate(zip(corners, corners[1:])):
        long, way = np.linalg.norm(q - p), (q - p) / np.linalg.norm(q - p)
        count, yaw = round(long / 0.0345), math.atan2(way[1], way[0])
        for i in range(count):
            at = p + (q - p) * (i + 0.5) / count + 0.0225 * np.array([way[1], -way[0]])
            low, high = 0.072, h - 0.040
            if side == 1 and i in (13, 14) or side == 2 and i == 7:  # gone: only the glue is left
                glue += [moved(_slab(-0.0035, 0.0035, -0.0110, -0.0086, a, a + rng.uniform(0.03, 0.09), 0.0008), (*(at + rng.normal(0, 0.0015, 2)), 0), yaw, rng.normal(0, 0.02)) for a in np.arange(low + 0.02, high - 0.09, 0.105)]
                continue
            low = 0.44 if side == 1 and i == 15 else low
            stave = rounded_block((0.0125, 0.0085, (high - low) / 2), 0.0035, (0, 0, (low + high) / 2))
            if low > 0.4:  # broken off
                stave = parted(stave, 0.475 + 0.9 * np.asarray(stave[0])[:, 0] - np.asarray(stave[0])[:, 2])[0]
            battens[rng.integers(3)].append(moved(stave, (*(at + rng.normal(0, 0.0006, 2)), 0), yaw + rng.normal(0, 0.006)))
    top = loft([np.column_stack([inward(by), np.full(5, z)]) for by, z in ((0.012, h - 0.040), (0.0, h - 0.036), (0.0, h - 0.004), (0.004, h))])
    foot = prism(inward(0.062), 0.0, 0.075)
    rail = _slab(-w / 2 + 0.012, w / 2 - 0.29, d - 0.0145, d - 0.003, h - 0.058, h - 0.039, 0.001)
    lamps = [_slab(x + 0.004, x + 0.226, d - 0.006, d - 0.0015, h - 0.054, h - 0.044) for x in np.arange(-w / 2 + 0.02, w / 2 - 0.50, 0.23)]

    # A screen that shows the public its back, with its cable, a drawer for the money with a reader for cards on it, and leaflets
    shell = [_slab(-0.172, 0.172, -0.012, 0.010, 0.0, 0.252, 0.006), _slab(-0.118, 0.118, 0.008, 0.032, 0.045, 0.200, 0.010), _slab(-0.022, 0.022, 0.020, 0.034, -0.085, 0.10, 0.004), rounded_block((0.095, 0.070, 0.005), 0.022, (0, 0.022, -0.082))]
    vents = [_slab(-0.085, 0.085, 0.0315, 0.0326, 0.150 + 0.007 * i, 0.1525 + 0.007 * i) for i in range(6)]
    pane = _slab(-0.160, 0.160, -0.0128, -0.0115, 0.014, 0.240)
    screen = placed([Part(join(*shell), CASING), Part(join(*vents), MATT), Part(pane, SMOKED)], (-0.56, 0.185, h + 0.088), 0.25)
    wire = tube(hanging([(-0.57, 0.222, h + 0.13), (-0.60, 0.25, h + 0.05), (-0.63, 0.19, h + 0.006), (-0.68, 0.06, h + 0.006), (-0.69, -0.012, h - 0.03), (-0.69, -0.016, h - 0.25)], 7), 0.0032, 8)
    till = [_slab(0.282, 0.618, 0.062, 0.338, h + 0.004, h + 0.082, 0.004), _slab(0.278, 0.622, 0.058, 0.342, h + 0.080, h + 0.090, 0.004)]
    reader = placed([Part(_slab(-0.040, 0.040, -0.082, 0.082, 0.0, 0.024, 0.008), CASING), Part(_slab(-0.029, 0.029, -0.066, -0.022, 0.0236, 0.0246), SMOKED), Part(join(*(_slab(x - 0.0068, x + 0.0068, y - 0.0050, y + 0.0050, 0.0225, 0.0262, 0.002) for x in (-0.021, 0.0, 0.021) for y in (-0.004, 0.013, 0.030, 0.047))), CREAM_PLASTIC)], (0.37, 0.225, h + 0.090), math.pi - 0.35, roll=-0.16)
    roll = Part(moved(cylinder(0.020, 0.028, sides=24), (0.545, 0.21, h + 0.110), 0.5, math.pi / 2), CREAM)
    rack = [_slab(-0.268, 0.073, 0.0715, 0.0740, h, h + 0.150), _slab(-0.268, 0.073, 0.186, 0.1885, h, h + 0.058), _slab(-0.268, 0.073, 0.0715, 0.1885, h, h + 0.0025), *(_slab(x - 0.0012, x + 0.0012, 0.074, 0.186, h + 0.002, h + 0.062) for x in (-0.268, -0.154, -0.041, 0.072))]
    prints = []
    for i, (paper, word) in enumerate(((TEAL, "ART"), (PINK, "NOW"), (YELLOW, "FILM"))):
        paper = real("Paper001", rough=0.45)._replace(red=paper.red, green=paper.green, blue=paper.blue)
        sheaf = [Part(join(*(moved(_slab(-0.049, 0.049, -0.0003, 0.0003, 0, 0.165), (0.0015 * (-1) ** k, -0.0022 * k, 0.0015 * (k % 3)), 0, 0.006 * (k - 1)) for k in range(1 + i, 5))), paper), Part(join(_slab(-0.049, 0.049, -0.0004, 0.0008, 0, 0.165)), paper)]
        ink = [letters(word, 0.0052, (0, 0.0013, 0.136)), tiled([disc(0.010 - 0.012 * i, 0.075, 0.026, 24), box_of(-0.040, 0.041, 0.012, 0.014), box_of(-0.012, 0.041, 0.018, 0.020), box_of(0.000, 0.041, 0.024, 0.026)], depth=0.0013)]
        prints += placed([*sheaf, Part(join(*ink), INK if i else CREAM)], (-0.211 + 0.113 * i, 0.150, h + 0.004), roll=0.34 - 0.03 * i)
    pad = placed(scan("office_notepads", (0.150, None, None), only="office_notepads_note_stack"), (0.175, 0.13, h), 0.25)

    # The lamp, which still burns
    knee, neck = np.array((0.735, 0.095, h + 0.300)), np.array((0.585, 0.235, h + 0.372))
    arms = [tube([(0.720 + x, 0.130, h + 0.020), knee + (x, 0, 0)], 0.0036, 8) for x in (-0.009, 0.009)] + [tube([knee + (x, 0, 0), neck + (x, 0, 0)], 0.0036, 8) for x in (-0.009, 0.009)]
    joints = [put(turned([(0.0, -0.013), (0.0105, -0.013), (0.0105, 0.013), (0.0, 0.013)], 20), at, (1, 0, 0)) for at in (knee, neck)] + [tube([neck, (0.553, 0.262, h + 0.352)], 0.0055, 10)]
    base = turned([(0.0, 0.0), (0.062, 0.0), (0.062, 0.010), (0.057, 0.016), (0.018, 0.021), (0.014, 0.034), (0.0, 0.034)], 44)
    shade = turned([(0.0510, -0.042), (0.0535, -0.042), (0.0500, -0.018), (0.0385, 0.010), (0.0235, 0.028), (0.0205, 0.056), (0.0, 0.058), (0.0, 0.055), (0.0185, 0.053), (0.0215, 0.026), (0.0365, 0.008), (0.0480, -0.018)], 44)
    white = turned([(0.0505, -0.0415), (0.0474, -0.018), (0.0358, 0.0072), (0.0208, 0.0250), (0.0, 0.0262), (0.0, 0.0255), (0.0203, 0.0243), (0.0352, 0.0066), (0.0468, -0.0182), (0.0498, -0.0415)][::-1], 44)
    head = (0.545, 0.270, h + 0.310), 0.6, -0.45
    model = [
        *(Part(join(*some), colour) for some, colour in zip(battens, (ORANGE_WOOD, decor.darker(ORANGE_WOOD, 0.88), decor.darker(ORANGE_WOOD, 0.76)))),
        Part(join(prism(inward(0.032), 0.070, h - 0.039), foot, *till, *arms, *joints, moved(base, (0.720, 0.130, h)), moved(shade, *head), rail), BLACK), Part(join(*glue), decor.darker(FIBRE, 0.8)), Part(top, TOP),
        Part(join(*lamps[:3], lamps[4]), STRIP), Part(join(lamps[3], *lamps[5:]), DEAD), *screen, Part(wire, RUBBER), *reader, roll, Part(join(*rack), ACRYLIC), *prints, *pad,
        Part(moved(white, *head), CREAM_PLASTIC), Part(moved(ellipsoid((0.021, 0.021, 0.025), (0, 0, -0.012), 10, 18), *head), BULB),
    ]
    solids = [_solid(-w / 2, w / 2 - 0.28, 0, d, 0, h), _solid(w / 2 - 0.28, w / 2, 0, 0.50, 0, h), _solid(-0.74, -0.38, 0.10, 0.30, h, h + 0.35), _solid(0.28, 0.62, 0.06, 0.34, h, h + 0.09), _solid(-0.27, 0.075, 0.07, 0.19, h, h + 0.17), _solid(0.70, 0.74, 0.11, 0.15, h, h + 0.32)]
    spots = (Spot((-0.16, d - 0.17, h), "small"), Spot((0.32, d - 0.17, h), "tiny"))
    return Piece("ticket desk", model, solids, w, d, spots, (shine((0.52, 0.29, h + 0.23), (1.0, 0.76, 0.45), 22, 0.02),))


def turnstile(broken_arms: bool = False) -> Piece:
    """People walk past it along y. Its arms are on the side of x, and at both ends a cross of red diodes says that nobody gets in."""
    w, d, h = 0.17, 0.95, 0.93
    body = [rounded_block((w / 2, d / 2, 0.4125), 0.028, (0, d / 2, 0.4745)), rounded_block((w / 2 + 0.003, d / 2 + 0.003, 0.006), 0.030, (0, d / 2, 0.066))]
    lid = [loft([[(x * (w / 2 - i), d / 2 + y * (d / 2 - i), z) for x, y in _rounded(w, d, 0.030)] for i, z in ((0.004, h - 0.046), (-0.006, h - 0.042), (-0.006, h - 0.014), (0.001, h - 0.004), (0.012, h))])]
    foot = [_slab(-w / 2 + 0.014, w / 2 - 0.014, 0.014, d - 0.014, 0.0, 0.066)]
    lines = [_slab(s * (w / 2 + 0.0001) - 0.0005, s * (w / 2 + 0.0001) + 0.0005, *at) for s in (1, -1) for at in ((0.120, 0.122, 0.115, 0.800), (0.828, 0.830, 0.115, 0.800), (0.120, 0.830, 0.113, 0.115), (0.120, 0.830, 0.798, 0.800))]
    locks = [put(turned([(0.0, 0.0), (0.010, 0.0), (0.010, 0.0022), (0.007, 0.0032), (0.0, 0.0032)], 22), (s * w / 2, 0.790 if s > 0 else 0.160, 0.70), (s, 0, 0)) for s in (1, -1)]
    locks += [put(screw(0.0048, 0.0020), (s * w / 2, y, z), (s, 0, 0)) for s in (1, -1) for y in (0.140, 0.810) for z in (0.135, 0.780)]
    glass, dots = [], []
    for y, way in ((d, 1), (0.0, -1)):
        glass.append(_slab(-0.046, 0.046, *sorted((y - way * 0.004, y + way * 0.0016)), h - 0.186, h - 0.094, 0.001))
        cross = sorted({(i, t * i) for i in range(-5, 6) for t in (1, -1)})
        dots.append(moved(tiled([disc(0, 0, 0.0030, 10)], [(0.0074 * i, 0.0074 * j) for i, j in cross], 0.0), (0, y + way * 0.0020, h - 0.140), 0.0 if way > 0 else math.pi))
    top = [_slab(-0.050, 0.050, 0.150, 0.800, h - 0.0008, h + 0.0006)]
    marks = [_slab(-0.018, 0.018, y, y + 0.0035, h + 0.0004, h + 0.0009) for y in (0.560, 0.700)] + [_slab(x, x + 0.0035, 0.560, 0.7035, h + 0.0004, h + 0.0009) for x in (-0.018, 0.0145)]
    waves = [tube([(-0.016 + r * math.cos(a), 0.300 + r * math.sin(a), h + 0.0002) for a in np.linspace(-0.8, 0.8, 11)], 0.0015, 6) for r in (0.012, 0.022, 0.032)]
    hub = [put(turned([(0.0, -0.002), (0.066, -0.002), (0.066, 0.006), (0.060, 0.014), (0.044, 0.024), (0.040, 0.040), (0.030, 0.050), (0.0, 0.052)], 44), (w / 2, d / 2, 0.78), (1, 0, 0))]
    hub += [put(nut(0.0065, 0.005), (w / 2 + 0.0085, d / 2 + 0.055 * math.sin(a), 0.78 + 0.055 * math.cos(a)), (1, 0, 0)) for a in np.arange(6) * math.tau / 6]
    ways = [((w / 2 + 0.024, d / 2, 0.78), (w / 2 + 0.426, d / 2, 0.78)), ((w / 2 + 0.030, d / 2 + 0.012, 0.77), (w / 2 + 0.187, d / 2 + 0.255, 0.505)), ((w / 2 + 0.030, d / 2 - 0.012, 0.77), (w / 2 + 0.187, d / 2 - 0.255, 0.505))][int(broken_arms):]
    arms, ends = [tube([a, b], 0.0162, 20) for a, b in ways], []
    for a, b in ways:
        ends.append(put(turned([(0.0, -0.030), (0.0174, -0.030), (0.0174, 0.004), (0.0140, 0.011), (0.0, 0.013)], 20), b, np.subtract(b, a)))
    stump = [tube([(w / 2 + 0.024, d / 2, 0.78), (w / 2 + 0.085, d / 2 + 0.002, 0.779), (w / 2 + 0.106, d / 2 - 0.006, 0.768)], [0.0162, 0.0162, 0.0120], 20)] if broken_arms else []
    solids = [_solid(-w / 2, w / 2, 0, d, 0, h)] + ([] if broken_arms else [_solid(w / 2, w / 2 + 0.44, d / 2 - 0.02, d / 2 + 0.02, 0.76, 0.80)])
    model = [
        Part(join(*body), ENAMEL), Part(join(*lid, *locks), TRIM), Part(join(*foot, *lines, *ends), MATT), Part(join(*glass, *top), SMOKED), Part(join(*dots), paint("3a1512", rough=0.3) if broken_arms else DIODE),
        Part(join(*marks, *waves), CREAM_PLASTIC), Part(join(*hub, *arms, *stump), CHROME),
    ]
    return Piece("turnstile", model, solids, w, d)


def _rounded(wide: float, deep: float, corner: float) -> list[tuple[float, float]]:
    """A rectangle with round corners whose sides are 1 away from its middle, going around to the left."""
    a, b = 1 - 2 * corner / wide, 1 - 2 * corner / deep
    return [(sx * a + (1 - a) * math.cos(t), sy * b + (1 - b) * math.sin(t)) for (sx, sy), start in zip(((1, -1), (1, 1), (-1, 1), (-1, -1)), (-math.pi / 2, 0, math.pi / 2, math.pi)) for t in start + np.linspace(0, math.pi / 2, 6)]


STROKES = {
    "A": [(0.0, 0.0, 0.30, 1.0), (0.60, 0.0, 0.30, 1.0), (0.12, 0.36, 0.48, 0.36)],
    "C": [(0.58, 0.82, 0.42, 1.0), (0.42, 1.0, 0.18, 1.0), (0.18, 1.0, 0.0, 0.80), (0.0, 0.80, 0.0, 0.20), (0.0, 0.20, 0.18, 0.0), (0.18, 0.0, 0.42, 0.0), (0.42, 0.0, 0.58, 0.18)],
    "E": [(0.0, 0.0, 0.0, 1.0), (0.0, 1.0, 0.55, 1.0), (0.0, 0.52, 0.45, 0.52), (0.0, 0.0, 0.55, 0.0)],
    "F": [(0.0, 0.0, 0.0, 1.0), (0.0, 1.0, 0.55, 1.0), (0.0, 0.52, 0.45, 0.52)],
    "R": [(0.0, 0.0, 0.0, 1.0), (0.0, 1.0, 0.40, 1.0), (0.40, 1.0, 0.56, 0.86), (0.56, 0.86, 0.56, 0.64), (0.56, 0.64, 0.40, 0.50), (0.40, 0.50, 0.0, 0.50), (0.28, 0.50, 0.58, 0.0)],
    "T": [(0.30, 0.0, 0.30, 1.0), (0.0, 1.0, 0.60, 1.0)],
}


def _bow(x, z, r, start, end, n=14) -> list[tuple[float, float]]:
    return [(x + r * math.cos(a), z + r * math.sin(a)) for a in np.radians(np.linspace(start, end, n))]


# Letters of sheet metal: their outline, the holes in it, and the rows of their bulbs, in metres to the right and up
SIGNS = {
    "A": ([(-0.320, 0), (-0.155, 0), (-0.103, 0.190), (0.103, 0.190), (0.155, 0), (0.320, 0), (0.085, 0.860), (-0.085, 0.860)], [[(-0.065, 0.330), (0.065, 0.330), (0, 0.568)]], [[(-0.226, 0.045), (-0.046, 0.700), (0, 0.800), (0.046, 0.700), (0.226, 0.045)], [(-0.090, 0.262), (0.090, 0.262)]]),
    "R": ([(-0.280, 0), (-0.120, 0), (-0.120, 0.385), (-0.035, 0.385), (0.115, 0), (0.295, 0), (0.139, 0.400), *_bow(0.055, 0.6225, 0.2375, -60, 90), (-0.280, 0.860)], [[(-0.120, 0.515), *_bow(0.055, 0.6225, 0.1075, -90, 90), (-0.120, 0.730)]], [[(-0.200, 0.045), (-0.200, 0.795), *_bow(0.055, 0.6225, 0.1725, 90, -90, 7), (-0.200, 0.450)], [(0.050, 0.350), (0.198, 0.045)]]),
    "T": ([(-0.082, 0), (0.082, 0), (0.082, 0.700), (0.315, 0.700), (0.315, 0.860), (-0.315, 0.860), (-0.315, 0.700), (-0.082, 0.700)], [], [[(0, 0.045), (0, 0.680)], [(-0.275, 0.780), (0.275, 0.780)]]),
}


def big_letter(letter: str, colour: Paint, lying: bool = False) -> Piece:
    """From the roof of the museum, nearly as high as the robot: a case of sheet metal with bulbs in it, of which some still burn."""
    high, deep, rng = 0.86, 0.24, np.random.default_rng(ord(letter))
    outer, holes, rows = SIGNS[letter]
    turned_ = lambda loop: [(-x, z) for x, z in loop][::-1]  # who looks at it has x to the left
    loops = [turned_(outer), *(turned_(hole)[::-1] for hole in holes)]
    half = deep / 2
    wall = [(0.0, -half), (0.0, half - 0.0025), (0.0012, half - 0.0004), (0.0035, half), (0.0060, half - 0.0008), (0.0060, half - 0.004), (0.0022, half - 0.006), (0.0022, half - 0.034)]
    walls = [edging(loop, wall, closed=True) for loop in loops]
    seam = [edging(loop, [(-0.0008, -half + 0.022), (-0.0008, -half + 0.034), (0.0, -half + 0.036)], closed=True) for loop in loops]
    x, z = np.meshgrid(np.linspace(-0.34, 0.34, 58), np.linspace(-0.01, 0.87, 75), indexing="ij")
    flat = np.column_stack([x.ravel(), np.zeros(x.size), z.ravel()])
    face = parted(woven(flat, *x.shape), -_shape(flat[:, [0, 2]], loops) - 0.003)[0]
    back = moved((np.asarray(face[0]), np.asarray(face[1])[:, ::-1]), (0, -half + 0.004, 0))
    lit, dark, sockets = [], [], []
    cup = turned([(0.0, 0.0), (0.0165, 0.0), (0.0165, 0.004), (0.0135, 0.006), (0.0125, 0.012), (0.0, 0.012)], 18)
    for row in rows:
        for at in even(turned_(row), 0.088):
            luck, front = rng.random(), half - 0.030
            sockets.append(put(cup, (at[0], front, at[1]), (0, 1, 0)))
            if luck < 0.88:
                bulb = turned([(0.0, 0.010), (0.0090, 0.010), (0.0100, 0.014), (0.0155, 0.024), (0.0165, 0.031), (0.0140, 0.039), (0.0080, 0.0445), (0.0, 0.046)], 16)
                (lit if luck < 0.56 else dark).append(put(bulb, (at[0], front, at[1]), (0, 1, 0)))
    model = [Part(join(*walls, *seam), colour), Part(moved(face, (0, half - 0.030, 0)), FACE_WHITE), Part(back, decor.darker(colour, 0.6)), Part(join(*sockets), CREAM_PLASTIC), Part(join(*lit), FILAMENT), Part(join(*dark), DEAD)]
    solids = [_solid(-0.33, 0.33, -half, half, 0, high)]
    if lying:  # on its back
        solids = [_solid(-0.33, 0.33, -high / 2, high / 2, 0, deep)]
        return Piece(f"letter {letter}", placed(fronted(model), (0, -high / 2, half), 0, 0, -math.pi / 2), solids, 0.66, high, (), (shine((0, 0, 0.62), (1.0, 0.78, 0.45), 26, 0.02),))
    return Piece(f"letter {letter}", model, solids, 0.66, deep, (), (shine((0, 0.45, 0.50), (1.0, 0.78, 0.45), 26, 0.02),))


def plan_board(cells, doors, exits, here) -> Piece:
    """A plan of the house, printed on film with lamps behind it, in a case of steel. `cells` are its rooms, `doors` pairs of rooms next to each other."""
    w, h, size, y = 0.66, 1.0, 0.108, 0.0570
    middle = np.mean([np.min(cells, axis=0), np.max(cells, axis=0)], axis=0)

    def spot(cell):  # who looks at it has x to the left
        return -(cell[0] - middle[0]) * size, 0.632 + (cell[1] - middle[1]) * size

    fields = {True: [], False: []}
    for cell in cells:
        x, z = spot(cell)
        fields[cell in exits].append(box_of(x - 0.41 * size, x + 0.41 * size, z - 0.41 * size, z + 0.41 * size))
    for a, b in doors:
        (x0, z0), (x1, z1) = spot(a), spot(b)
        across, up = (0.13, 0.10) if x0 == x1 else (0.10, 0.13)
        fields[False].append(box_of((x0 + x1) / 2 - across * size, (x0 + x1) / 2 + across * size, (z0 + z1) / 2 - up * size, (z0 + z1) / 2 + up * size))
    x, z = spot(here)
    words = [letters("MUSEUM OF ART", 0.0072, (0, y + 0.0006, 0.893)), letters("YOU ARE HERE", 0.0040, (0.085, y + 0.0006, 0.437)), letters("EXIT", 0.0040, (-0.175, y + 0.0006, 0.437)), *(letters("EXIT", 0.0044, (*np.insert(spot(cell), 1, y + 0.0009),)) for cell in exits)]
    rim = edging([(-w / 2 + 0.008, 0.388), (w / 2 - 0.008, 0.388), (w / 2 - 0.008, h - 0.014), (-w / 2 + 0.008, h - 0.014)], [(0.0, 0.052), (0.0, 0.0600), (0.003, 0.0630), (0.019, 0.0630), (0.022, 0.0590), (0.022, 0.0560)], closed=True)
    case = [_slab(-w / 2, w / 2, -0.055, 0.055, 0.020, h, 0.010), _slab(-0.24, 0.24, -0.095, 0.095, 0.0, 0.008, 0.012), _slab(-0.20, 0.20, -0.040, 0.040, 0.006, 0.022)]
    plate = [_slab(-w / 2 + 0.012, w / 2 - 0.012, 0.0545, 0.0565, 0.040, 0.376, 0.001)]
    slots = [_slab(x - 0.0025, x + 0.0025, 0.0562, 0.0568, 0.070, 0.120) for x in np.arange(-0.10, 0.101, 0.0125)]
    screws = [put(screw(0.0050, 0.0022), (s * (w / 2 - 0.026), 0.0562, z), (0, 1, 0)) for s in (1, -1) for z in (0.054, 0.362)] + [moved(nut(0.008, 0.006), (sx * 0.215, sy * 0.075, 0.008)) for sx in (1, -1) for sy in (1, -1)]
    wire = tube(hanging([(0.10, -0.050, 0.06), (0.11, -0.085, 0.03), (0.16, -0.12, 0.006), (0.28, -0.15, 0.006), (0.40, -0.13, 0.006)], 7), 0.0046, 8)
    model = [
        Part(join(*case, rim), BLACK), Part(join(*plate), TRIM), Part(join(*slots), MATT), Part(join(*screws), STEEL), Part(wire, RUBBER),
        Part(_slab(-w / 2 + 0.026, w / 2 - 0.026, 0.050, y, 0.405, h - 0.032), PRINT), Part(tiled(fields[False], depth=y + 0.0003), PRINT_PALE),
        Part(join(tiled(fields[True], depth=y + 0.0003), tiled([box_of(-0.142, -0.118, 0.425, 0.449)], depth=y + 0.0003)), PRINT_GREEN), Part(join(*words), PRINT_PALE),
        Part(tiled([disc(x, z, 0.0150, 26), disc(0.197, 0.437, 0.0095, 22)], depth=y + 0.0009), PRINT_RED), Part(tiled([disc(x, z, 0.0060, 18)], depth=y + 0.0012), PRINT_PALE),
    ]
    return Piece("plan", model, [_solid(-w / 2, w / 2, -0.055, 0.055, 0, h)], w, 0.11, (), (shine((0, 0.35, 0.70), (0.75, 0.88, 1.0), 16, 0.02),))


def rope(long: float, colour: Paint | None = None) -> Piece:
    """A cord of velvet between two posts of brass, centred, along x."""
    ends = (-long / 2, long / 2)
    post = turned([
        (0.0, 0.0), (0.130, 0.0), (0.130, 0.006), (0.126, 0.011), (0.105, 0.0155), (0.050, 0.0215), (0.034, 0.030), (0.0240, 0.046), (0.0195, 0.052), (0.0195, 0.060), (0.0142, 0.066), (0.0142, 0.868), (0.0200, 0.872), (0.0200, 0.900), (0.0142, 0.904),
        (0.0142, 0.916), (0.0190, 0.920), (0.0240, 0.930), (0.0255, 0.942), (0.0215, 0.956), (0.0110, 0.966), (0.0, 0.968)], 48)
    line = [(x, 0, 0.862 - 0.185 * (1 - (2 * x / long) ** 2)) for x in np.linspace(ends[0] + 0.062, ends[1] - 0.062, 27)]
    hooks, caps = [], []
    for s, (end, before) in ((-1, (line[0], line[1])), (1, (line[-1], line[-2]))):
        way = np.subtract(end, before) / np.linalg.norm(np.subtract(end, before))
        caps.append(put(turned([(0.0, -0.030), (0.0195, -0.030), (0.0205, -0.026), (0.0205, 0.002), (0.0150, 0.010), (0.0060, 0.013), (0.0, 0.013)], 26), end, way))
        hooks.append(tube(hanging([np.add(end, 0.010 * way), np.add(end, 0.026 * way), (s * (long / 2 - 0.0225), 0, 0.905), (s * (long / 2 - 0.0165), 0, 0.888)], 6), 0.0034, 8))
    solids = [_solid(x - 0.10, x + 0.10, -0.10, 0.10, 0, 0.02) for x in ends] + [_solid(x - 0.016, x + 0.016, -0.016, 0.016, 0.02, 0.96) for x in ends] + [_solid(*ends, -0.012, 0.012, 0.66, 0.86)]
    return Piece("rope", [Part(join(*(moved(post, (x, 0, 0)) for x in ends), *hooks, *caps), GILT), Part(tube(line, 0.0165, 18), colour or VELVET)], solids, long, 0.2)


# ---------------------------------------------------------------- the hall of sculptures

VERDE, VERDE_BROKEN = real("Marble016", "48564f", wide=0.9, rough=0.18, coat=0.3), real("Marble016", "7f8f87", wide=0.5, rough=0.9)
SPRAYED = [real(f"worn_metal_{name}", wide=1.5, rough=0.55) for name in ("red", "blue", "ochre", "cream", "teal")]  # sheet steel


def _shown(name: str, model: Model, solids, width: float, depth: float, spots=()) -> Piece:
    """What is above the height of the cut walls becomes its high part."""
    low, high = art.halved(model, CUT)
    return Piece(name, low, solids, width, depth, spots, (), high)


def _plaque(x: float, y: float, z: float, way: float) -> Model:
    """A small sign of brass on the side of a base that looks along y (way = 1) or against it (-1)."""
    text = [_slab(-0.055, 0.055 - 0.022 * (i == 2), 0.002, 0.0026, 0.012 - 0.014 * i, 0.017 - 0.014 * i) for i in range(3)]
    pins = [moved(cylinder(0.0035, 0.0015, sides=10), (s * 0.067, 0.003, 0.004), 0, 0, math.pi / 2) for s in (1, -1)]
    return placed([Part(_slab(-0.075, 0.075, 0, 0.002, -0.028, 0.032), GILT), Part(join(*text, *pins), BLACK)], (x, y, z), 0.0 if way > 0 else math.pi)


def giant_hand() -> Piece:
    """It lies on its back, open, with its fingers along x. One of them has broken off."""
    stand = turned([(0, 0.380), (0.058, 0.380), (0.058, 0.428), (0.066, 0.438), (0.080, 0.443), (0.083, 0.447), (0.083, 0.471), (0.080, 0.475), (0, 0.475)], 60)
    model = [*art.hand(), *placed(list(art.lost_finger()), (0.58, -0.53, 0), 0.5), Part(moved(stand, (-0.13, 0, 0)), GILT), Part(_slab(-0.41, 0.52, -0.36, 0.36, 0, 0.17, 0.005), CONCRETE_DARK), *_plaque(0.30, -0.36, 0.09, -1)]
    solids = [
        _solid(-0.41, 0.52, -0.36, 0.36, 0, 0.17), _solid(-0.43, 0.42, -0.34, 0.34, 0.17, 0.42), _solid(-0.20, -0.06, -0.07, 0.07, 0.42, 0.475),
        _solid(-0.36, -0.05, 0.13, 0.31, 0.42, 0.475), _solid(-0.33, 0.06, -0.32, -0.16, 0.42, 0.455),
        *(_solid(0.40, 0.72, y - 0.085, y + 0.085, 0.28, 0.47) for y in (0.295, 0.098, -0.098, -0.283)),
        *(_solid(0.72, 0.93, y - 0.075, y + 0.075, 0.42, top) for y, top in ((0.290, 1.02), (0.098, 1.05), (-0.098, 0.62), (-0.272, 0.86))),
        _solid(-0.16, 0.10, 0.30, 0.52, 0.26, 0.48), _solid(0.08, 0.25, 0.46, 0.64, 0.46, 0.85),
        Box((0.20, 0.08, 0.08), (0.58, -0.53, 0.085), 0.5),
    ]
    return _shown("giant hand", model, solids, 1.4, 1.2, (Spot((-0.13, 0, 0.475), "medium"),))


def _foot(step: float) -> Mesh:
    """It stands on z = 0, with its toes along x, and is broken off above the ankle."""
    return art.small_foot(step)


def giant_foot() -> Piece:
    """Its toes point along x."""
    lift = 0.13
    solids = [_solid(-0.74, 0.86, -0.38, 0.38, 0, lift), _solid(-0.62, 0.50, -0.17, 0.17, lift, lift + 0.30), _solid(0.16, 0.56, -0.24, 0.24, lift, lift + 0.20), _solid(0.50, 0.73, -0.15, 0.24, lift, lift + 0.13), _solid(-0.54, -0.22, -0.16, 0.16, lift + 0.30, lift + 0.76)]
    model = [*placed(list(art.foot()), (0, 0, lift - 0.004)), Part(_slab(-0.74, 0.86, -0.38, 0.38, 0, lift, 0.005), CONCRETE_DARK), *_plaque(0.62, -0.38, 0.068, -1)]
    return _shown("giant foot", model, solids, 1.6, 0.76)


def giant_ear() -> Piece:
    """On a wall, higher than a man."""
    dark = Part(moved(cylinder(0.026, 0.0005, sides=20), (-0.160, -0.0330, 1.375), 0, 0, math.pi / 2), MATT)
    return _shown("giant ear", fronted([*placed(list(art.ear()), (0, 0, 1.42)), dark]), [_solid(-0.36, 0.36, 0, 0.19, 0.86, 2.10)], 0.8, 0.2)


def endless_column() -> Piece:
    """Five pieces of cast bronze on top of each other, each of them wide in its middle."""
    foot = [_slab(-0.13, 0.13, -0.13, 0.13, 0, 0.010, 0.002)] + [moved(cylinder(0.009, 0.004, sides=6), (x, y, 0.013)) for x in (0.115, -0.115) for y in (0.115, -0.115)]
    return _shown("column", [*art.column(), Part(join(*foot), STEEL)], [_solid(-0.13, 0.13, -0.13, 0.13, 0, 2.5)], 0.34, 0.34)


def stone_ring() -> Piece:
    """A stone with a hole that one can look through."""
    ball_ = ellipsoid((0.085, 0.085, 0.085), (0.05, -0.01, 0.395 + 0.085), 26, 44)
    solids = [_solid(-0.30, 0.30, -0.22, 0.22, 0, 0.32), Box((0.24, 0.10, 0.10), (0, 0, 0.42), 0.25), Box((0.11, 0.10, 0.22), (-0.24, -0.06, 0.66), 0.25), Box((0.11, 0.10, 0.22), (0.24, 0.06, 0.66), 0.25), Box((0.24, 0.10, 0.09), (0, 0, 0.93), 0.25)]
    base = [Part(_slab(-0.28, 0.28, -0.20, 0.20, 0, 0.03), MATT), Part(_slab(-0.30, 0.30, -0.22, 0.22, 0.03, 0.32, 0.003), WHITE)]
    return _shown("stone ring", [*placed(art.ring_stone(VERDE, VERDE_BROKEN), (0, 0, 0.66), 0.25), Part(ball_, GILT), *base], solids, 0.62, 0.45)


def _pierced(half: float, hole: float, thick: float = 0.010) -> Mesh:
    """A box of sheet metal with a round hole in each of its sides but the lowest."""
    a = np.arange(48) * math.tau / 48
    way = np.column_stack([np.cos(a), np.sin(a)])
    square = way / np.abs(way).max(axis=1, keepdims=True)
    c = 0.004
    rows = [(square * (half - 0.3 * c), half - 0.3 * c), (square * (half - c), half), (way * hole, half), (way * hole, half - thick), (square * (half - thick), half - thick)]
    side = np.stack([np.column_stack([flat, np.full(48, z)]) for flat, z in rows])
    lid = net(side, True)
    turned_ = [lid, *(moved(lid, yaw=k * math.pi / 2, lean=math.pi / 2) for k in range(4))]
    return join(*turned_, _slab(-half + 0.001, half - 0.001, -half + 0.001, half - 0.001, -half + 0.0006, -half + thick))


def cube_heap() -> Piece:
    """Boxes of sheet steel, welded and sprayed, that one can look into."""
    cubes = [((-0.05, 0.02, 0.21), 0.21, 0.18), ((0.36, 0.16, 0.16), 0.16, -0.35), ((0.04, 0.03, 0.57), 0.15, 0.75), ((-0.36, -0.20, 0.12), 0.12, 0.55), ((0.30, -0.24, 0.10), 0.10, 0.15)]
    model = [Part(moved(_pierced(half, 0.60 * half), at, yaw), colour) for (at, half, yaw), colour in zip(cubes, SPRAYED)]
    return Piece("cubes", model, [Box((half, half, half), at, yaw) for at, half, yaw in cubes], 1.0, 0.8)


def _face(step: float = 0.0165) -> Mesh:
    """A head that broke off at the neck, looking along -y."""
    head = scaled(moved(join(*(part.mesh for part in art.statue_head())), yaw=math.pi), 1.36)
    return moved(head, (0, 0, -0.155 - head[0][:, 2].min()))


def _down(model: Model, at, yaw: float, lean: float, roll: float) -> Model:
    """Turned over and laid on the floor."""
    model = placed(model, (0, 0, 0), yaw, lean, roll)
    return placed(model, (*at, 0.001 - min(part.mesh[0][:, 2].min() for part in model)))


def fallen_statue() -> Piece:
    """Two feet are still up there. The rest lies on the floor."""
    h = 0.46
    torso = _down([Part(scaled(mesh, (0.69, 0.86, 0.80)), colour) for mesh, colour in placed(list(art.statue_torso()), (0, 0, -0.215))], (0.10, 0.72), math.pi + 0.55, 0.10, math.pi / 2 - 0.05)
    head = _down(placed(list(art.statue_head()), lean=-1.35), (-0.42, 0.52), -0.35, 0.0, 0.55)  # on its side, with the face to the room
    solids = [_solid(-0.22, 0.22, -0.20, 0.20, 0, h), _solid(-0.14, 0.14, -0.14, 0.09, h, h + 0.32), Box((0.17, 0.34, 0.11), (0.10, 0.72, 0.11), 0.55), Box((0.10, 0.10, 0.10), (-0.42, 0.52, 0.10))]
    base = [Part(_slab(-0.22, 0.22, -0.20, 0.20, 0.03, h, 0.003), WHITE), Part(_slab(-0.20, 0.20, -0.18, 0.18, 0, 0.03), MATT), Part(_slab(-0.165, 0.165, -0.160, 0.145, h - 0.002, h + 0.014, 0.003), art.MARBLE_FRESH)]
    return Piece("fallen statue", [*placed(art.statue_legs(), (0, -0.035, h + 0.012), math.pi), *torso, *head, *base], solids, 1.0, 1.2)


def mobile() -> Piece:
    """Leaves of sheet metal on arms of wire. It hangs from the ceiling, centred, and nobody can run into it."""
    wires, model = [tube([(0, 0, 2.60), (0, 0, 2.392)], 0.0016, 6), cylinder(0.022, 0.004, (0, 0, 2.594), 20), ring(0.007, 0.0016, (0, 0, 0), 14, 6)], []
    wires[2] = moved(wires[2], (0, 0, 2.385), 0.4, 0, math.pi / 2)

    def hook(at, yaw) -> None:
        wires.append(moved(ring(0.0065, 0.0016, sides=14, around=6), (at[0], at[1], at[2] - 0.006), yaw, 0, math.pi / 2))

    def arm(at, yaw, left, right):
        """A bent wire that hangs in its balance, with an eye at each end."""
        c, s = math.cos(yaw), math.sin(yaw)
        line = [(-left, -0.052), (-0.6 * left, -0.018), (-0.03, 0.004), (0, 0.010), (0.03, 0.004), (0.6 * right, -0.010), (right, -0.032)]
        wires.append(tube(curve([(at[0] + u * c, at[1] + u * s, at[2] - 0.014 + v) for u, v in line], 40), 0.0026, 8))
        ends = [(at[0] + u * c, at[1] + u * s, at[2] - 0.014 + v) for u, v in (line[0], line[-1])]
        for end in ends:
            hook(end, yaw)
        return [(x, y, z - 0.012) for x, y, z in ends]

    def leaf(at, down, wide, long, colour, yaw, seed) -> None:
        wires.append(tube([at, (at[0], at[1], at[2] - down)], 0.0012, 6))
        rng = np.random.default_rng(seed)
        a = np.arange(56) * math.tau / 56
        r = 1 + sum(rng.normal(0, 0.10 / k) * np.cos(k * a + rng.uniform(0, 6)) for k in (2, 3, 4)) - 0.16 * np.cos(a)
        rows = np.stack([np.column_stack([long * r * np.cos(a) * t, wide * r * np.sin(a) * t]) for t in (0.002, 0.35, 0.7, 1.0)])
        flat = np.concatenate([rows, np.full((4, 56, 1), 0.0)], axis=2)
        flat[..., 2] = 0.9 * flat[..., 1] ** 2 - 0.35 * flat[..., 0] ** 2
        top, low = flat[::-1] + (0, 0, 0.0011), flat - (0, 0, 0.0011)
        plate = net(np.concatenate([low, top]), True)
        rivet = [cylinder(0.006, 0.0022, sides=12), moved(ring(0.005, 0.0012, sides=12, around=5), (0, 0, 0.006), 0, 0, math.pi / 2)]
        model.append(Part(moved(plate, (at[0], at[1], at[2] - down - 0.008), yaw, 0.30), colour))
        wires.extend(moved(part, (at[0], at[1], at[2] - down - 0.008), yaw, 0.30) for part in rivet)

    a, b = arm((0, 0, 2.385), 0.4, 0.55, 0.42)
    leaf(a, 0.09, 0.13, 0.19, RED, 0.4, 1)
    c, d = arm(b, 1.7, 0.38, 0.30)
    leaf(d, 0.12, 0.09, 0.13, YELLOW, 1.2, 2)
    wires.append(tube([c, (c[0], c[1], c[2] - 0.10)], 0.0012, 6))
    e, g = arm((c[0], c[1], c[2] - 0.10), 2.6, 0.26, 0.24)
    leaf(e, 0.09, 0.07, 0.10, BLUE, 2.0, 3)
    leaf(g, 0.05, 0.08, 0.08, BLACK, 0.2, 4)
    return Piece("mobile", [], [], 1.0, 1.0, high=[Part(join(*wires), BLACK), *model])


# ---------------------------------------------------------------- paintings

TONES = {tone: art.oil(tone) for tone in art.PIGMENTS}


class _Canvas:
    """Shapes on top of each other, drawn as one sees them, with x from -w/2 to w/2 and z from 0 to h."""

    def __init__(self, wide: float, high: float, ground: Paint):
        self.wide, self.high, self.parts = wide, high, [Part(block((wide / 2, 0.018, high / 2), (0, -0.018, high / 2)), ground)]
        self.level = 0

    def add(self, colour: Paint, *meshes: Mesh, up: bool = True) -> None:
        """Flat meshes around y = 0. What reaches over the edge is cut off."""
        self.level += up
        for mesh in meshes:
            v = mesh[0].copy()
            v[:, 1] = np.where(v[:, 1] < 0, -0.0362 - 0.00028 * self.level, -0.034)
            shape = v, mesh[1]
            for axis, low, high in ((0, -self.wide / 2, self.wide / 2), (2, 0.0, self.high)):
                shape = shape and cut(shape, low, axis)[1]
                shape = shape and cut(shape, high, axis)[0]
            if shape:
                self.parts.append(Part(facing(shape, -1), colour))


def painting(design: str, wide: float, high: float, up: float = 0.40, seed: int = 0, torn: bool = False, frame: Paint | None = BLACK, solid: bool = True) -> Piece:
    """On a wall, `up` above the floor, with a label beside it. How it is painted: see haul.places.museum_paintings."""
    kind = "" if frame is None else "gilt" if frame == GILT else "black"
    model = fronted([*placed(art.picture(design, wide, high, seed, torn, kind), (0, 0, up)), *art.label(wide / 2 + 0.19, seed)])
    return _shown("painting", model, [_solid(-wide / 2 - 0.04, wide / 2 + 0.04, -0.02, 0.062, up - 0.04, up + high + 0.04)] if solid else [], wide, 0.06)


def leaning_painting(design: str, wide: float, high: float, seed: int = 0, torn: bool = False, lean: float = 0.24) -> Piece:
    """It has come off its hook and stands on the floor, leaning against the wall."""
    foot = high * math.sin(lean) + 0.02
    model = placed(art.picture(design, wide, high, seed, torn, "black"), (0, 0, 0.044))
    model = fronted(placed(model, (0, -foot, 0), 0, 0, -lean))
    slices = [(z, foot - (z + 0.1) * math.tan(lean)) for z in np.arange(0, high * math.cos(lean), 0.2)]
    return _shown("leaning painting", model, [_solid(-wide / 2 - 0.04, wide / 2 + 0.04, max(y - 0.05, 0.0), y + 0.11, z, z + 0.2) for z, y in slices], wide, foot + 0.1)


# ---------------------------------------------------------------- the store


def _sorted(model: Model) -> tuple[Model, Model]:
    """What is low and what is high of it, for pictures from above. Only long parts are cut there, of small ones nothing is left out or all."""
    low, high = [], []
    for part in model:
        z0, z1 = part.mesh[0][:, 2].min(), part.mesh[0][:, 2].max()
        for bucket, some in zip((low, high), ([], [part]) if z0 > CUT - 0.10 else ([part], []) if z1 < CUT + 0.10 else art.halved([part], CUT)):
            bucket += some
    return low, high


SHROUDS = {  # how wide at which height something is under its sheet, from the top down
    "figure": [(0.01, 1.72), (0.09, 1.70), (0.125, 1.60), (0.115, 1.48), (0.21, 1.38), (0.27, 1.20), (0.27, 0.90), (0.30, 0.45), (0.36, 0.0)],
    "bust": [(0.01, 1.22), (0.10, 1.20), (0.135, 1.08), (0.13, 0.97), (0.24, 0.86), (0.25, 0.70), (0.25, 0.40), (0.30, 0.0)],
    "dog": [(0.05, 0.78), (0.20, 0.76), (0.36, 0.66), (0.42, 0.45), (0.45, 0.20), (0.52, 0.0)],
}


def covered(what: str, seed: int = 0) -> Piece:
    """Something that waits under a sheet, centred."""
    profile = SHROUDS[what]
    top = profile[0][1]
    wide = [np.interp(z, [p[1] for p in profile[::-1]], [p[0] for p in profile[::-1]]) for z in (0.0, top * 0.55, top * 0.80)]
    solids = [Box((w * 0.92, w * 0.74, (z1 - z0) / 2), (0, 0, (z0 + z1) / 2)) for w, z0, z1 in zip(wide, (0, top * 0.45, top * 0.78), (top * 0.45, top * 0.78, top - 0.02))]
    return Piece(f"covered {what}", look.covered(what, seed), solids, 2 * wide[0], 1.6 * wide[0])


def crate(wide: float, deep: float, high: float, seed: int = 0) -> Piece:
    """For works of art. The glass on it means: handle with care."""
    size = "medium" if min(wide, deep) > 0.45 else "small"
    return Piece("crate", look.crate(wide, deep, high + 0.014, seed), [_solid(-wide / 2, wide / 2, 0, deep, 0, high + 0.014)], wide, deep, (Spot((0, deep - 0.18, high + 0.014), size),))


def crate_wall() -> Piece:
    """Crates on top of each other, against a wall."""
    boxes = [(-0.62, 0.0, 0.88, 0.62, 0.80), (0.34, 0.0, 0.92, 0.55, 0.62), (0.28, 0.03, 0.62, 0.46, 0.46), (-0.66, 0.04, 0.60, 0.50, 0.34)]
    at = [0.0, 0.0, 0.634, 0.814]
    model, solids = [], []
    for i, ((x, y, w, d, h), z) in enumerate(zip(boxes, at)):
        one = crate(w, d, h, i)
        turned = 0.0 if z == 0 else (0.10 if i == 2 else -0.14)
        model += placed(one.model, (x, y + 0.03 * (z > 0), z), turned)
        solids.append(Box((w / 2, d / 2, (h + 0.014) / 2), (x, y + d / 2 + 0.03 * (z > 0), z + (h + 0.014) / 2), turned))
    return Piece("crates", model, solids, 2.0, 0.65)


def open_crate() -> Piece:
    """Its lid leans on it, and straw hangs out."""
    w, d, h = 0.92, 0.66, 0.50
    solids = [_solid(-w / 2, w / 2, 0, d, 0, h - 0.075), *(_solid(*s) for s in ((-w / 2, w / 2, 0, 0.02, h - 0.075, h), (-w / 2, w / 2, d - 0.02, d, h - 0.075, h), (-w / 2, -w / 2 + 0.02, 0.02, d - 0.02, h - 0.075, h), (w / 2 - 0.02, w / 2, 0.02, d - 0.02, h - 0.075, h))), _solid(0.10 - w / 2, 0.10 + w / 2, d, d + 0.22, 0, 0.60)]
    return Piece("open crate", look.open_crate(w, d, h), solids, w + 0.2, d + 0.22)


def canvas_rack() -> Piece:
    """Paintings that nobody has hung up, on edge between posts."""
    w, d, h = 1.70, 0.95, 1.55
    rng, bays = np.random.default_rng(21), np.linspace(-w / 2 + 0.02, w / 2 - 0.02, 6)
    model, solids, count = look.rack_frame(w, d, h, bays), [_solid(-w / 2, w / 2, 0, d, 0, 0.11)], 0
    for a, b in zip(bays, bays[1:]):
        x, top = a + 0.045, 0.0
        while x < b - 0.06:
            tall, out = rng.uniform(0.75, 1.35), rng.uniform(-0.05, 0.10)
            model += look.packed_picture(x, d - 0.03 + min(out, 0.06), 0.11, tall, int(rng.integers(8)), count)
            x, top, count = x + rng.uniform(0.045, 0.085), max(top, tall), count + 1
        solids.append(_solid(a + 0.02, b - 0.02, 0.0, d + 0.03, 0.11, 0.11 + top))
    return _shown("rack of paintings", model, solids, w, d + 0.1)


def cast_shelf() -> Piece:
    """Heads, feet and animals of plaster on boards of sheet steel."""
    w, d, h = 1.50, 0.42, 1.75
    levels = (0.10, 0.52, 0.96, 1.40)
    solids = [_solid(x - 0.018, x + 0.018, y - 0.018, y + 0.018, 0, h) for x in (-w / 2 + 0.018, w / 2 - 0.018) for y in (0.018, d - 0.018)]
    solids += [_solid(-w / 2, w / 2, 0, d, z, z + 0.022) for z in levels]
    solids += [_solid(-0.68, 0.52, 0.10, 0.32, 0.122, 0.40), _solid(-0.64, -0.08, 0.08, 0.32, 0.542, 0.86), _solid(0.12, 0.58, 0.10, 0.32, 0.542, 0.80), _solid(0.40, 0.64, 0.08, 0.32, 0.982, 1.29), _solid(-0.50, 0.52, 0.08, 0.32, 1.422, 1.72)]
    low, high = _sorted(look.cast_shelf(w, d, h, levels))
    return Piece("shelf of casts", low, solids, w, d, (Spot((-0.28, d - 0.17, 0.982), "small"), Spot((0.10, d - 0.17, 0.982), "small")), (), high)


def work_lamp() -> Piece:
    """A builder's lamp that has fallen over and still burns. It shines along y."""
    return Piece("work lamp", look.fallen_lamp(), [_solid(-0.14, 0.14, -0.20, 0.03, 0, 0.25), _solid(-0.30, 0.30, -1.05, -0.20, 0, 0.16)], 0.6, 1.1, (), (shine((0, 0.13, 0.16), (1.0, 0.72, 0.38), 60, 0.03),))


# ---------------------------------------------------------------- the café


def cafe_counter() -> Piece:
    """With a machine for coffee and what is left of the cakes. The prices hang on the wall behind it."""
    w, d, h = 2.60, 0.62, 0.92
    model = [*look.bar(w, d, h), *look.espresso_machine(-1.14, -0.56, 0.05, 0.50, h), *look.cake_case(0.44, 1.20, 0.05, 0.40, h)]
    solids = [_solid(-w / 2, w / 2, 0, d, 0, h), _solid(-1.14, -0.56, 0.05, 0.50, h, h + 0.48), _solid(0.44, 1.20, 0.05, 0.40, h, h + 0.32)]
    return Piece("bar", model, solids, w, d, (Spot((-0.02, d - 0.17, h), "small"), Spot((0.24, d - 0.17, h), "tiny")), (shine((0.82, 0.094, h + 0.280), (1.0, 0.80, 0.52), 20, 0.004),), placed(look.menu(1.90, 0.60), (0, 0, 1.42)))


def cake_trolley() -> Piece:
    """A low one. Its glass bell is not part of it."""
    w, d, h = 0.62, 0.46, 0.47
    solids = [_solid(-w / 2, w / 2, 0, d, h - 0.018, h), _solid(-w / 2, w / 2, 0, d, 0.0, 0.24), _solid(-w / 2, w / 2, 0.015, 0.045, h, h + 0.115)]
    return Piece("cake trolley", look.trolley(w, d, h), solids, w, d, (Spot((0, d / 2 + 0.03, h), "medium"),))


def bistro(fallen: bool = True) -> Piece:
    """A small table with two chairs, one of which may lie on the floor. Centred on the table."""
    h, r, turn = 0.74, 0.30, math.pi * 0.95
    model = [*look.bistro_table(h, r), *placed(look.cafe_chair(), (0.10, 0.62, 0), turn)]
    solids = [Box((0.215, 0.215, 0.012), (0, 0, h - 0.012), a) for a in (0, math.pi / 4)] + [Box((0.29, 0.10, 0.012), (0, 0, h - 0.012), a) for a in (0, math.pi / 2)]
    solids += [_solid(-0.022, 0.022, -0.022, 0.022, 0.02, h - 0.02), _solid(-0.14, 0.14, -0.14, 0.14, 0, 0.024), Box((0.18, 0.18, 0.235), (0.10, 0.62, 0.235), turn), Box((0.17, 0.02, 0.20), (0.10 + 0.20 * math.sin(turn), 0.62 - 0.20 * math.cos(turn), 0.65), turn)]
    if fallen:  # on its back
        model += placed(placed(look.cafe_chair(), (0, 0, -0.44)), (-0.72, 0.02, 0.216), 0.7 + math.pi, 0.0, math.pi / 2 - 0.047)
        solids.append(Box((0.19, 0.42, 0.19), (-0.72, 0.02, 0.19), 0.7))
    return Piece("bistro table", model, solids, 1.2, 1.2, (Spot((0.0, -r + 0.16, h), "tiny"),))


def bottle_fridge() -> Piece:
    """For bottles. The lamps in it still burn. What stands for them outside is tiny, as the glass of the door mirrors it."""
    w, d, h = 0.62, 0.58, 1.70
    low, high = art.halved(look.fridge(w, d, h), CUT)
    return Piece("fridge", low, [_solid(-w / 2, w / 2, 0, d, 0, h)], w, d, (), (shine((0, d + 0.12, 0.85), (0.75, 0.90, 1.0), 26, 0.004),), high)


def postcards() -> Piece:
    """A stand that turns, with cards in all colours. Centred."""
    h = 1.55
    return Piece("postcards", look.card_stand(h), [Box((0.15, 0.15, h / 2), (0, 0, h / 2), 0.3), _solid(-0.14, 0.14, -0.14, 0.14, 0, 0.024)], 0.4, 0.4)


def shop_shelf() -> Piece:
    """Souvenirs."""
    w, d, h = 1.30, 0.42, 0.80
    solids = [_solid(-w / 2, w / 2, 0, d, z, z + 0.025) for z in (0.06, 0.42, h - 0.025)] + [_solid(x - 0.0125, x + 0.0125, 0, d, 0, h - 0.025) for x in (-w / 2 + 0.0125, 0, w / 2 - 0.0125)]
    solids += [_solid(-0.60, -0.08, 0.03, 0.37, 0.085, 0.28), _solid(0.06, 0.55, 0.10, 0.30, 0.445, 0.53), _solid(-0.56, -0.10, 0.10, 0.34, 0.445, 0.70), _solid(0.08, 0.60, 0.08, 0.34, 0.085, 0.27)]
    return Piece("shop shelf", look.souvenirs(w, d, h), solids, w, d, (Spot((-0.36, d - 0.17, h), "small"), Spot((0.30, d - 0.17, h), "small")))


def neon_word(word: str, tall: float, up: float, colour: str, dead: str = "") -> Piece:
    """On a wall. The letters in `dead` have gone out."""
    low, high = art.halved(look.neon_word(word, tall, up, colour, dead), CUT)
    return Piece("neon", low, [], 0.86 * tall * len(word), 0.06, (), (shine((0, 0.22, up + tall / 2), NEON_LIGHT[colour], 60, 0.03),), high)


# ---------------------------------------------------------------- the room of films


def film_screen() -> Piece:
    """An eye looks at whoever comes in. On a wall."""
    w, h, up = 3.00, 1.75, 0.48
    low, high = art.halved(placed(look.film_screen(w, h), (0, 0, up)), CUT)
    lights = (shine((-0.75, 0.42, 1.30), (0.45, 0.72, 1.0), 55, 0.03), shine((0.75, 0.42, 1.30), (0.55, 0.60, 1.0), 55, 0.03))
    return Piece("screen", low, [_solid(-w / 2 - 0.05, w / 2 + 0.05, 0, 0.06, up - 0.05, up + h + 0.05)], w, 0.06, (), lights, high)


def projector() -> Piece:
    """On a high stand, centred. It shines along y."""
    h = 1.02
    return Piece("projector", look.film_projector(h), [_solid(-0.19, 0.19, -0.24, 0.32, h - 0.10, h + 0.45), _solid(-0.05, 0.05, -0.05, 0.05, 0.3, h), _solid(-0.20, 0.20, -0.16, 0.20, 0, 0.30)], 0.5, 0.5)


def light_cone(start, end, wide: float, tall: float) -> Mesh:
    """What dust shows of the light on its way to a screen that looks along y: specks of it, as many at the lens as at the screen."""
    rng, count = np.random.default_rng(40), 12000
    a, b = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
    along = rng.uniform(0.02, 0.97, count)[:, None]
    middle = a + along * (b - a) + along * rng.uniform(-0.5, 0.5, (count, 3)) * (wide, 0, tall)
    big = np.clip(0.00027 * np.exp(rng.normal(0, 0.45, (count, 1)) + rng.normal(0, 0.30, (count, 3))), 0.00014, 0.00055)
    corners, faces = np.vstack([np.eye(3), -np.eye(3)]), np.array([(0, 1, 2), (1, 3, 2), (3, 4, 2), (4, 0, 2), (1, 0, 5), (3, 1, 5), (4, 3, 5), (0, 4, 5)])
    return (middle[:, None] + corners * big[:, None]).reshape(-1, 3), (faces + 6 * np.arange(count)[:, None, None]).reshape(-1, 3)


def seat(colour: Paint, size: float = 0.44, high: float = 0.40) -> Piece:
    """A soft cube to sit on, centred."""
    return Piece("seat", look.cube_seat(colour, size, high), [_solid(-size / 2, size / 2, -size / 2, size / 2, 0, high)], size, size)


# ---------------------------------------------------------------- the room of light


def television_pile() -> Piece:
    """Against a wall. Each of them shows something else. Those who look at it have x to the left."""
    rows = [
        [(-0.86, 0.02, 0.62, "snow"), (-0.22, -0.02, 0.58, "bars"), (0.40, 0.03, 0.60, "blue"), (0.96, 0.00, 0.50, "dead")],
        [(-0.70, 0.02, 0.52, "pink"), (-0.14, 0.03, 0.50, "dead"), (0.42, 0.00, 0.54, "snow")],
        [(-0.42, 0.02, 0.48, "green"), (0.14, 0.00, 0.44, "bars")],
        [(-0.18, 0.02, 0.40, "amber")],
    ]
    low, high, solids, seed, under = look.cords(), [], [], 0, []

    def put_down(x, y, z, turn, size, on):
        (low if z + 0.4 * size < CUT else high).extend(placed(look.television(size, seed, on), (x, y, z), turn))
        solids.append(Box((size / 2, 0.36 * size, 0.40 * size), (x, y, z + 0.40 * size), turn))

    for j, row in enumerate(rows):
        tops = []
        for x, y, size, on in row:
            seed += 1
            z = 0.0 if j == 0 else max(h for a, b, h in under if a < x + size / 2 and b > x - size / 2)
            put_down(-x, 0.36 - y, z, 0.0 if j == 0 else 0.10 * math.sin(3.7 * seed), size, on)
            tops.append((x - size / 2, x + size / 2, z + 0.8 * size))
        under = tops + [t for t in under if t[2] > 0.44]
    seed = 14
    put_down(1.30, 0.78, 0.0, -0.5, 0.46, "snow")
    lights = (shine((0.35, 1.05, 0.55), (0.55, 0.75, 1.0), 42, 0.03), shine((-0.35, 0.95, 1.25), (1.0, 0.55, 0.75), 26, 0.03))
    return Piece("televisions", low, solids, 2.4, 0.75, (), lights, high)


def neon_gate(colour: str, wide: float = 1.72, tall: float = 2.16, alive: bool = True) -> Piece:
    """A frame of light over the way along y, centred."""
    x = wide / 2
    lights = (shine((0, 0, tall - 0.16), NEON_LIGHT[colour], 26, 0.02), shine((x - 0.10, 0, 0.9), NEON_LIGHT[colour], 12, 0.02)) if alive else ()
    return Piece("neon gate", look.neon_gate(colour, x, tall, alive), [_solid(s * x - 0.035, s * x + 0.035, -0.06, 0.06, 0, tall) for s in (1, -1)], wide, 0.1, (), lights)


def light_tubes() -> Piece:
    """Tubes of light in a corner, each in its own colour. Centred, looking along y."""
    rods = [(-0.42, "pink", 1.55), (-0.24, "yellow", 1.90), (-0.06, "white", 1.35), (0.12, "cyan", 1.90), (0.30, "violet", 1.60), (0.46, None, 1.75)]
    lights = (shine((-0.25, 0.22, 0.95), NEON_LIGHT["pink"], 34, 0.02), shine((0.22, 0.22, 0.95), NEON_LIGHT["cyan"], 34, 0.02))
    return Piece("tubes of light", look.light_tubes(rods), [_solid(-0.56, 0.60, -0.10, 0.10, 0, 0.06), _solid(-0.45, 0.49, -0.025, 0.025, 0.06, 1.9)], 1.2, 0.2, (), lights)


def hanging_shapes() -> Piece:
    """Balls, cones and rings on threads, too high for anyone. Centred."""
    worn = [real(f"worn_metal_{name}", code, wide=0.6, rough=0.5) for name, code in (("red", "7d2b22"), ("ochre", "a07a30"), ("teal", "2f5852"), ("cream", "96707a"))]
    rng, colours, rows = np.random.default_rng(17), [CHROME, *worn[:2], CHROME, *worn[2:]], []
    for i in range(13):
        a, far = 2.4 * i, 0.30 * math.sqrt(i + 0.6)
        rows.append(((far * math.cos(a), far * math.sin(a), rng.uniform(1.78, 2.30)), rng.uniform(0.055, 0.12), i % 3, colours[i % 6], a))
    return Piece("hanging shapes", [], [], 2.0, 2.0, high=look.hanging_shapes(rows))


# ---------------------------------------------------------------- the ways out


def shutter() -> Piece:
    """The gate of the loading bay, against a wall."""
    w, h = 2.40, 2.20
    return _shown("shutter", look.shutter(w, h), [_solid(-w / 2 - 0.05, w / 2 + 0.05, 0, 0.09, 0, h)], w + 0.1, 0.1)


def pallets() -> Piece:
    """With two rolled carpets on them."""
    solids = [_solid(-0.60, 0.64, 0, 0.80, 0, 0.43), Box((0.72, 0.12, 0.125), (0.02, 0.26, 0.555), 0.05), Box((0.60, 0.095, 0.095), (-0.05, 0.54, 0.525), -0.08)]
    return Piece("pallets", look.pallets(), solids, 1.4, 0.8)


def beacon() -> Piece:
    """A lamp on a stand that says where the platform is. Centred."""
    h = 1.02
    return Piece("beacon", look.beacon(h), [_solid(-0.10, 0.10, -0.10, 0.10, 0, 0.024), _solid(-0.045, 0.045, -0.045, 0.045, 0.024, h + 0.12)], 0.26, 0.26, (), (shine((0, 0, h + 0.36), (1.0, 0.62, 0.20), 90, 0.03),))


def oil_drums() -> Piece:
    """Three, close together."""
    solids = [_solid(x - 0.24, x + 0.24, y - 0.24, y + 0.24, 0, 0.85) for x, y in ((-0.30, 0.31), (0.31, 0.33), (0.0, 0.86))]
    return Piece("drums", look.drums(), solids, 1.2, 1.1)
