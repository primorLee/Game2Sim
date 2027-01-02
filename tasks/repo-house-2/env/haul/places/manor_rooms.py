"""What stands in the old manor, what hangs on its walls, and what gives light there.

As all furniture (see haul.furniture) a piece has its back at y = 0, reaches into the room along y and is
centred on x = 0. Those that stand freely or hang from the ceiling are centred on both. Whatever is higher
than the walls are for cameras from outside goes into the upper part of a piece.

Nothing here looks like one of the goods, so that nobody tries to carry a piece of furniture away.
"""

from __future__ import annotations

import math
from functools import cache
from itertools import takewhile
from typing import NamedTuple

import numpy as np

from haul import small_goods
from haul.cabinets import board, flanks, front, hinge, keyhole, knob, lighter, moulded, plinth
from haul.cabinets import books, door as cabinet_door, drawer, letter, pen, pile, runner as table_runner
from haul.fine import folds as creases, humps, lathe, net, outward, shaded, thinned
from haul.decor import ARCHITRAVE, PAPER as PAPERED, cobweb, papered
from haul.fire import candle_flame
from haul.forms import beam, curve, normals_of
from haul.furniture import Glow, Piece, Spot, _bankers_lamp as bankers_lamp, _slab, _solid, replace_shade
from haul.hardware import bent, finer, pipe, put, screw, sheet, swept
from haul.house import CUT, DOOR_WIDE, SIDES
from haul.joinery import BASE, CORNICE, FIELDED, FILLET, LEAFY, RAIL, RAISED, box_of, cased, cornice, curtain, cushion, disc, edging, even, fluted, foliage, framed, loft, moulding, picture, thread, tiled, woven
from haul.paint import Paint, paint
from haul.places import coach as co, crypt as c, glasshouse as g
from haul.parlour import AGED, SOOT, brickwork, hearth, pillow, sawn, sooty, spread, turned_leg, velvet
from haul.places import manor_beasts
from haul.places.manor_sheets import fallen
from haul.places.mine_rooms import writing
from haul.shapes import Box, Mesh, Model, Part, Skin, _round_rectangle, block, bounds, bumpy, cylinder, ellipsoid, join, merged, moved, parted, placed, prism, ring, rounded_block, scaled, split, tube, turned, upright
from haul.small_goods import DIGITS, many, ribbons, spun
from haul.stuff import drawn, real, scan, wide_of
from haul.things import full, smooth
from haul.turns import turn_z

OAK, OAK_LIT, OAK_BLACK = (real("oak_veneer_01", c, rough=0.42, wide=1.2, coat=0.25) for c in ("5a3c26", "7a5636", "35271d"))
PANEL = real("oak_veneer_01", "664630", rough=0.42, wide=1.2, coat=0.25)  # lighter than what stands before it
MAHOGANY, MAHOGANY_LIT = (real("rosewood_veneer1", c, rough=0.3, wide=1.4, coat=0.45) for c in ("452719", "5c3522"))
GILT, BRASS, PEWTER = real("Metal048C", "a88650", rough=0.42), real("Metal007", "a37e48", rough=0.32), real("Metal049A", "a3a19a", rough=0.36)
IRON, GREEN_IRON, TIN = real("Metal028", "2b2b2b", rough=0.55), real("Metal028", "2f4038", rough=0.5, metal=0.0), real("Metal049A", "b0aca2", rough=0.27)
FORGED = real("Metal028", "24211e", rough=0.58, wide=0.4)  # iron from a smithy
MARBLE, MARBLE_DARK = real("Marble012", "cdc7ba", rough=0.2, wide=1.1), real("Marble006", "2b2826", rough=0.14, wide=1.0)
STONE, STONE_LIT, STONE_DARK = (real("sandstone_cracks", c, rough=0.92, wide=1.5) for c in ("75726a", "8d897f", "57554f"))
MORTAR, PLASTER = real("plastered_wall", "3b3935", rough=1.0), real("plastered_wall", "aa9d87", rough=0.92)
BRICK, BRICK_DARK = (real("sandstone_cracks", c, rough=0.92, wide=0.8) for c in ("7a4435", "5f352b"))
BURGUNDY, WINE, FOREST, PLUM = (real("velour_velvet", c, rough=0.75) for c in ("551b25", "40131b", "20352a", "3e2a42"))
THREAD = real("crepe_satin", "8f723f", rough=0.5)  # gold in cloth
SHEET, SHEET_DARK = real("rough_linen", "c9c1b1", rough=0.95), real("rough_linen", "a29a8a", rough=0.95)
LINEN, LINEN_DIRTY = real("rough_linen", "bdb4a2", rough=0.95, wide=0.5), real("rough_linen", "6f6350", rough=0.95, wide=0.5)
SATIN = real("crepe_satin", "6e5777", rough=0.5, wide=0.5)
BLACK_CLOTH = real("velour_velvet", "1b191b", rough=0.85)
STATUARY = real("Marble020", "cbc5b8", rough=0.24, wide=0.9)  # white marble with fine veins
BOXWOOD, EBONY = real("oak_veneer_01", "a98a5c", rough=0.34, wide=0.5, coat=0.3), real("rosewood_veneer1", "24160f", rough=0.3, wide=0.5, coat=0.4)
BLIND = paint("3f3a31", rough=0.6)  # where a mirror has lost its silver
LAGGING, COPPER, WIRE = real("rough_linen", "857b66", rough=0.95, wide=0.4), real("Metal035", "6e4a34", rough=0.45), real("Metal035", "8a5c3e", rough=0.4)
TOOLED = real("leather_white", "2c3f33", rough=0.5, wide=0.4)  # the green leather of a desk
WOOL = real("Carpet012", rough=0.95, wide=0.7)
WEB = paint("6f6c64", rough=0.9)
WAX, FLAME, EMBER = real("Plastic010", "dccda9", rough=0.45), paint("ffc766", glow=7.0), paint("ff6a1e", glow=6.0)
NIGHT = real("night_trees", glow=0.3)  # what is seen from the windows
PANE = paint("dfe7e6", rough=0.0, clear=0.93)
LEAF, LEAF_DARK, LEAF_DRY = paint("48733f", rough=0.7), paint("2c4f30", rough=0.7), paint("8a7438", rough=0.8)
EARTH, CLAY, BONE = real("brown_mud_dry", "33261b", rough=1.0), real("painted_plaster_wall", "95583c", rough=0.85, wide=0.5), real("plastered_wall", "cdc0a2", rough=0.7, wide=0.5)
BLACK, IVORY = paint("121012", rough=0.7), paint("e0d3b2", rough=0.3, coat=0.2)
PAGE, PAGE_OLD = real("Paper001", "d8cbab", rough=0.85), real("Paper001", "9c8d6e", rough=0.95)
FUR, FUR_LIT, HORN = real("curly_teddy_natural", "4a3020", wide=0.3), real("curly_teddy_natural", "7a5a3c", wide=0.3), real("plastered_wall", "b99a6c", rough=0.6, wide=0.6)
MIRROR = paint("c6cbca", rough=0.03, metal=1.0)
SPINES = [real("Leather026" if i % 2 else "brown_leather", c, rough=0.55, wide=0.3) for i, c in enumerate(("5f2026", "26394e", "304a38", "6e5028", "45304a", "2b2320", "7c6040", "4c3020"))]
CANDLE, LAMP, MOONLIGHT, FIRE = (1.0, 0.68, 0.37), (1.0, 0.80, 0.56), (0.55, 0.70, 1.0), (1.0, 0.45, 0.16)
ACROSS = math.pi / 2


def dyed(stuff: Paint, colour: Paint) -> Paint:
    """Some stuff in the colour of another one."""
    return stuff._replace(red=colour.red, green=colour.green, blue=colour.blue)


# ---------------------------------------------------------------- tools


def shine(at, power: float, colour=CANDLE, radius: float = 0.03) -> Glow:
    """A lamp. The one of an ordinary room has a power of 1600."""
    return Glow(tuple(map(float, at)), radius, colour, power / (2.5 * radius**2))


def _lid(mesh: Mesh, z: float) -> Mesh | None:
    """What closes a convex shape that is cut through at a height."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    d = v[:, 2] - z
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    a, b = edges[(d[edges[:, 0]] > 0) & (d[edges[:, 1]] <= 0)].T
    if len(a) < 3:
        return None
    rim = v[a] + (d[a] / (d[a] - d[b]))[:, None] * (v[b] - v[a])
    middle, n = rim.mean(axis=0), len(rim)
    rim = rim[np.argsort(np.arctan2(rim[:, 1] - middle[1], rim[:, 0] - middle[0]))]
    return np.vstack([middle, rim]), np.array([(0, 1 + k, 1 + (k + 1) % n) for k in range(n)])


class Making:
    """Collects what a piece is made of, and sorts it by height."""

    def __init__(self):
        self.low: list[Part] = []
        self.high: list[Part] = []
        self.solids: list[Box] = []
        self.spots: list[Spot] = []
        self.glows: list[Glow] = []

    def add(self, colour: Paint, *meshes: Mesh, cap: bool = True) -> None:
        """What reaches past the height where walls are cut is divided there, and closed if it is convex."""
        for mesh in meshes:
            z = mesh[0][:, 2]
            if z.max() <= CUT + 0.12:
                self.low.append(Part(mesh, colour))
            elif z.min() >= CUT - 0.12:
                self.high.append(Part(mesh, colour))
            else:
                lid, laid = _lid(mesh, CUT) if cap else None, colour
                seen = drawn(mesh, colour) if colour.stuff and not isinstance(mesh, Skin) else None
                if seen and seen.uv is not None:  # its photograph runs on across the cut
                    mesh, laid = Skin(seen.points, seen.faces, seen.uv, seen.normals), colour._replace(lay="own")
                under, over = split(mesh, CUT)
                self.low += [Part(under, laid), *([Part(lid, colour)] if lid else [])]
                self.high.append(Part(over, laid))

    def model(self, model: Model, at=(0.0, 0.0, 0.0), yaw=0.0) -> None:
        for mesh, colour in placed(model, at, yaw):
            self.add(colour, mesh, cap=False)

    def solid(self, x0, x1, y0, y1, z0, z1) -> None:
        self.solids.append(_solid(x0, x1, y0, y1, z0, z1))

    def box(self, colour: Paint, x0, x1, y0, y1, z0, z1, round_by=0.0, solid=False) -> None:
        self.add(colour, _slab(x0, x1, y0, y1, z0, z1, round_by))
        if solid:
            self.solid(x0, x1, y0, y1, z0, z1)

    def lathe(self, colour: Paint, points, x=0.0, y=0.0, z=0.0, sides=28, curved=True) -> None:
        self.add(colour, moved(full(points, curved, sides), (x, y, z)))

    def candle(self, x, y, z, high, radius=0.011, lit=True) -> None:
        """Its wax has run down on some sides."""
        rng = np.random.default_rng([abs(round(1e4 * x)), abs(round(1e4 * y)), round(1e3 * high)])
        body = full([(1.03 * radius, 0.0), (radius, 0.2 * high), (0.97 * radius, high - 0.004), (0.86 * radius, high), (0.5 * radius, high - 0.003)], False, 20)
        runs = []
        for a in rng.uniform(0, math.tau, 4):
            long = high * rng.uniform(0.12, 0.45)
            line = [(0.93 * radius, 0, high - 0.001), (1.00 * radius, 0, high - 0.35 * long), (1.02 * radius, 0, high - 0.85 * long), (1.02 * radius, 0, high - long)]
            runs.append(moved(tube(line, [0.10 * radius, 0.13 * radius, 0.17 * radius, 0.06 * radius], 7), yaw=a))
        self.add(WAX, *(moved(mesh, (x, y, z)) for mesh in (body, *runs)))
        self.add(BLACK, tube([(x, y, z + high - 0.004), (x + 0.001, y, z + high + 0.007)], 0.0009, 5))
        if lit:
            self.model(candle_flame(), (x, y, z + high + 0.002), rng.uniform(0, math.tau))

    def fields(self, colour: Paint, x0, x1, y, z0, z1, wide=0.60, edge=0.045) -> None:
        """Raised fields side by side on something flat that looks along y."""
        count = max(1, round((x1 - x0) / wide))
        step = (x1 - x0) / count
        self.add(colour, *(framed(RAISED, x0 + step * i + edge, x0 + step * (i + 1) - edge, z0 + edge, z1 - edge, y) for i in range(count)))

    def panelled(self, colour: Paint, x0, x1, y, z0, z1, wide=0.60, board=0.075) -> None:
        """Boards with fielded panels between them, on something flat that looks along y. They stand 12 mm out of it."""
        count = max(1, round((x1 - x0 - board) / wide))
        ends = np.linspace(x0, x1 - board, count + 1)
        for a in ends:
            self.box(colour, a, a + board, y - 0.004, y + 0.012, z0, z1)
        for a, b in zip(ends[:-1] + board, ends[1:]):
            for low, high in ((z0, z0 + board), (z1 - board, z1)):
                self.box(colour, a, b, y - 0.004, y + 0.012, low, high)
            self.add(colour, framed(FIELDED, a, b, z0 + board, z1 - board, y))

    def put(self, other: Making | Piece, at=(0.0, 0.0, 0.0), yaw=0.0) -> None:
        turn, at = turn_z(yaw), np.asarray(at, dtype=float)
        low = other.model if isinstance(other, Piece) else other.low
        self.low += [Part(moved(mesh, at, yaw), colour) for mesh, colour in low]
        self.high += [Part(moved(mesh, at, yaw), colour) for mesh, colour in other.high]
        self.solids += [Box(b.half, tuple(turn @ np.array(b.center) + at), b.yaw + yaw) for b in other.solids]
        self.glows += [g._replace(at=tuple(turn @ np.array(g.at) + at)) for g in other.glows]
        self.spots += [s._replace(at=tuple(turn @ np.array(s.at) + at)) for s in other.spots]

    def piece(self, name: str, width: float = 1.0, depth: float = 1.0) -> Piece:
        return Piece(name, merged(self.low), self.solids, width, depth, tuple(self.spots), tuple(self.glows), merged(self.high) if self.high else [])


def _nails(m: Making, line, radius=0.0055) -> None:
    """Brass ones, side by side along points in space."""
    m.add(BRASS, *(ellipsoid((radius,) * 3, at, 4, 7) for at in line))


# ---------------------------------------------------------------- walls


class Paper(NamedTuple):
    """What the upper part of a room's walls is like, and its floor."""

    kind: str  # damask, stripes, boards, stones, plain, or one of the patterns of haul.decor that is printed on its `ground`
    tone: Paint  # of the pattern, or of all of it if the photograph has the pattern
    rail: Paint = OAK
    wood: Paint | None = None  # panels above the lower ones, up to `wood_to`
    wood_to: float = 1.92
    under: Paint = real("plastered_wall", "66593f", rough=1.0, wide=0.7)  # where the paper has come off
    torn: int = 1
    floor: Paint | None = None  # a parquet, laid over the boards of the house
    ground: Paint | None = None


RUBBLE = [real("rock_surface", c, rough=0.95, wide=1.1, lay="grain") for c in ("423e35", "504b40", "5e584b", "6b6456", "787061", "867e6e")]  # the stones of a cellar, damp ones and dry ones
LIME, SOOTY_LIME = real("plastered_wall", "6b6454", rough=1.0, wide=0.8), real("plastered_wall", "4b463d", rough=1.0, wide=0.9, bump=2.5)


def _stones(m: Making, x0, x1, z0, z1, y, rng) -> None:
    """Old stones with lime in their joints, on a wall that looks along y. They are darker where it is damp, and over a door
    they lean against each other."""
    m.add(LIME, tiled([box_of(x0, x1, z0, z1)], depth=y + 0.0005))
    if z0 > CUT:
        low = np.linspace(1, -1, 2 * round((x1 - x0) / 0.5) + 2)
        low, top = ((x0 + x1) / 2 + (x1 - x0) / 2 * u for u in (low, low * (1.3 - 0.3 * np.abs(low))))
        found = [mesh for k in range(len(low) - 1) for mesh in _ashlar([(low[k], y + 0.005, z0), (low[k + 1], y + 0.005, z0), (top[k + 1], y + 0.005, z1), (top[k], y + 0.005, z1)], rng, (1.0, 1.0), uneven=0.0045)]
    else:
        found = _ashlar([(x1, y + 0.006, z0), (x0, y + 0.006, z0), (x0, y + 0.006, z1), (x1, y + 0.006, z1)], rng, (0.44, 0.235), 0.013, 0.0045, 0.0042, 0.24)
    middle = np.array([mesh[0].mean(axis=0) for mesh in found])
    dry = 3.1 + 1.5 * humps(middle * (1, 0, 1), 1.5, int(rng.integers(1000)), 2) + rng.normal(0, 0.55, len(found)) - 2.4 * np.exp(-middle[:, 2] / 0.40)
    for mesh, k in zip(found, np.clip(np.round(dry), 0, 5).astype(int)):
        m.add(RUBBLE[k], mesh, cap=False)


def _flagged(m: Making, rng) -> None:
    """Flagstones all over the floor of a room, which many feet have worn. They lie less than 4 mm above it."""
    end = 2.935
    m.add(MORTAR, tiled([box_of(-end, end, -end, end)], depth=0.0004, lying=True))
    found = _ashlar([(-end, -end, 0.0024), (end, -end, 0.0024), (end, end, 0.0024), (-end, end, 0.0024)], rng, (0.80, 0.54), 0.0036, 0.0040, 0.0007, 0.24)
    shade = 1.9 + 1.1 * humps(np.array([mesh[0].mean(axis=0) for mesh in found]), 1.3, int(rng.integers(1000)), 2) + rng.normal(0, 0.5, len(found))
    for mesh, k in zip(found, np.clip(np.round(shade), 0, 4).astype(int)):
        m.add(RUBBLE[k], mesh, cap=False)


def _limed(m: Making, rng) -> None:
    """A ceiling of old plaster, which nobody ever made smooth."""
    y, x = np.meshgrid(np.linspace(2.94, -2.94, 64), np.linspace(-2.94, 2.94, 64), indexing="ij")
    flat = np.stack([x, y, 0 * x], axis=2)
    m.model([small_goods.skin(flat + (0, 0, 2.588) - np.multiply.outer(0.0085 * humps(flat.reshape(-1, 3), 0.75, int(rng.integers(1000)), 4).reshape(x.shape), (0, 0, 1)), SOOTY_LIME, around=False)])


def _torn(m: Making, x, top, y, big: float, under: Paint, rng) -> None:
    """Where paper has come loose along a seam, at the top of a wall that looks along y: bare plaster, and the corner of the
    paper that hangs down over its fold, with its back to the room."""
    corner, r = np.array([x, top]), rng.uniform(0.011, 0.018)
    p, q = corner - (rng.choice((-1, 1)) * big * rng.uniform(1.0, 1.5), 0), corner - (0, big * rng.uniform(1.8, 2.8))
    m.add(under, tiled([[p, q, corner]], depth=y + 0.0004))
    foot = np.dot(corner - p, q - p) / np.dot(q - p, q - p)
    out = corner - p - foot * (q - p)  # square to the fold
    high = np.linalg.norm(out)
    u, v = np.meshgrid(np.linspace(0.001, 0.999, 34), np.linspace(0, 1, 26), indexing="ij")
    way = v * high * np.minimum(u / foot, (1 - u) / (1 - foot))
    turn, down = np.minimum(way / r, math.pi), np.maximum(way - math.pi * r, 0)
    flat = p + u[..., None] * (q - p) + ((r * np.sin(turn) - down) / high)[..., None] * out
    loose = r * (1 - np.cos(turn)) + down * (0.22 + 0.10 * humps(np.column_stack([flat.reshape(-1, 2), 0 * u.ravel()]), 0.12, int(rng.integers(1000)), 2).reshape(u.shape))
    m.add(PAGE_OLD, sheet(np.stack([flat[..., 0], y + 0.0008 + loose, flat[..., 1]], axis=2), 0.0007), cap=False)


def _hung(colour: Paint, x0, x1, z0, z1, y) -> Part:
    """Silk on a wall that looks along y. In its photograph the pattern lies on its side."""
    v = np.array([(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)])
    return Part(Skin(v, [(0, 1, 2), (0, 2, 3)], v[:, [2, 0]] / wide_of(colour), np.tile((0.0, 1.0, 0.0), (4, 1))), colour._replace(lay="own"))


def _wall(m: Making, x0, x1, z0, paper: Paper, rng, y=0.0605) -> None:
    """What is on a wall from x0 to x1 and from z0 up. Its face is at y, and looks along y."""
    if paper.kind == "stones":
        _stones(m, x0, x1, 0.0 if z0 <= CUT else z0, 2.60, y + 0.013, rng)
        return
    low, top = z0, 2.41
    if paper.wood and z0 <= CUT:
        m.panelled(paper.wood, x0, x1, y, CUT, paper.wood_to, 0.62)
        m.add(paper.rail, moulding([(y + out, z + paper.wood_to - 0.985) for out, z in RAIL], x0, x1))
        low = paper.wood_to + 0.03
    if paper.kind == "damask":
        silk, colour = _hung(paper.tone, x0, x1, low, top, y)
        m.add(colour, silk, cap=False)
    elif paper.ground:
        m.model(papered(paper.kind, paper.tone, paper.ground, x0, x1, low, rng), (0, y - PAPERED - 0.0004, 0))
        y += 0.0012
    elif paper.kind == "stripes":
        step, wide = 0.21, 0.040
        count = max(1, int((x1 - x0 - 0.10) / step))
        bars = [box_of(-wide, wide, low, top)] + [box_of(s * 0.058 - 0.003, s * 0.058 + 0.003, low, top) for s in (1, -1)]
        m.add(paper.tone, tiled(bars, [((x0 + x1) / 2 + (i - (count - 1) / 2) * step, 0.0) for i in range(count)], y))
    elif paper.kind == "boards":
        ends = np.linspace(x0, x1, max(1, round((x1 - x0) / 0.15)) + 1)
        for a, b in zip(ends, ends[1:]):
            m.box(paper.tone, a + 0.0015, b - 0.0015, y - 0.004, y + 0.009 + 0.003 * rng.random(), low, 2.60)
    if z0 <= CUT:
        for _ in range(rng.integers(0, paper.torn + 1)):
            _torn(m, rng.uniform(x0 + 0.3, x1 - 0.3), 2.369 if paper.kind == "damask" else top, y, rng.uniform(0.12, 0.25), paper.under, rng)


def _dressed(m: Making, panel: Paint, rail: Paint, x0, x1, y=0.0735, corners=(0, 0)) -> None:
    """The lower part of a wall that looks along y: panels, a base and a rail."""
    m.add(panel, moulding([(y + out, z) for out, z in BASE], x0, x1, corners))
    m.add(rail, moulding([(y + out, z) for out, z in RAIL], x0, x1, corners))
    m.panelled(panel, x0, x1, y, 0.140, 0.955, 0.62)


def _crowned(m: Making, x0, x1, y=0.0, corners=(0, 0)) -> None:
    """Plaster along the ceiling. `corners` says at which ends it goes on around a corner that sticks out."""
    m.add(PLASTER, moulding([(y + out, z) for out, z in CORNICE], x0, x1, corners))
    count = round((x1 - x0) / 0.052)
    m.add(PLASTER, *(block((0.0145, 0.009, 0.0115), (x0 + (i + 0.5) * (x1 - x0) / count, y + 0.020, 2.4335)) for i in range(count)))


def _ceiling(m: Making) -> None:
    """A frame of plaster, and a rose from which a lamp hangs. Drawn as if they lay on a floor."""
    frame = edging([(-2.3, -2.3), (2.3, -2.3), (2.3, 2.3), (-2.3, 2.3)], [(-0.050, 0.0), (-0.046, 0.007), (-0.034, 0.009), (-0.028, 0.004), (-0.018, 0.013), (0.0, 0.019), (0.018, 0.013), (0.028, 0.004), (0.034, 0.009), (0.046, 0.007), (0.050, 0.0)], closed=True)
    m.add(PLASTER, moved(frame, (0, 0, 2.60), roll=-ACROSS))
    rose = full([(0.370, 0.0), (0.365, 0.010), (0.350, 0.016), (0.335, 0.010), (0.325, 0.006), (0.195, 0.008), (0.186, 0.016), (0.170, 0.022), (0.150, 0.018), (0.110, 0.022), (0.085, 0.034), (0.060, 0.040)], False, 72)
    m.add(PLASTER, moved(rose, (0, 0, 2.60), roll=math.pi))
    t = np.linspace(0, 1, 8)
    for i in range(24):
        long, wide = (0.150, 0.026) if i % 2 else (0.115, 0.018)
        leaf = edging(np.column_stack([0.175 + long * t, 0 * t]), LEAFY, wide * np.sin(math.pi * (0.12 + 0.86 * t)) ** 0.8, 0.008 + 0.010 * t)
        m.add(PLASTER, moved(moved(leaf, roll=-ACROSS), (0, 0, 2.595), i * math.tau / 24))


def _parquet(m: Making, floor: Paint) -> None:
    """Over all of a room, with straight boards along its walls."""
    ends = [2.94, 2.83, 2.72, 2.61, 2.575]
    m.add(floor, tiled([box_of(-ends[-1], ends[-1], -ends[-1], ends[-1])], depth=0.0008, lying=True))
    boards = [[(-a, -a), (a, -a), (b, -b), (-b, -b)] for a, b in zip(ends, ends[1:])]
    for i in range(4):
        m.add(OAK, moved(tiled([[(x, y + 0.0015) if k < 2 else (x, y - 0.0015) for k, (x, y) in enumerate(line)] for line in boards[:-1]], depth=0.0008, lying=True), yaw=i * ACROSS))
        m.add(OAK_BLACK, moved(tiled(boards[-1:], depth=0.0008, lying=True), yaw=i * ACROSS))


def lining(doors, paper: Paper, seed: int = 0, webs: str = "", panel: Paint = PANEL) -> Piece:
    """The four walls of a room, its ceiling and its floor, with cobwebs in some of its corners. It is centred on the room."""
    m, rng = Making(), np.random.default_rng([seed, 11])
    end, gap = 2.94, DOOR_WIDE / 2 + 0.065
    for side, direction in SIDES.items():
        into = -np.array(direction, dtype=float)
        wall = Making()
        spans = [(-end, -gap, CUT), (gap, end, CUT), (-gap, gap, 2.20)] if side in doors else [(-end, end, CUT)]
        for x0, x1, z0 in spans:
            _wall(wall, x0, x1, z0, paper, rng)
            if z0 == CUT and paper.kind != "stones":
                _dressed(wall, panel, paper.rail, x0, x1)
                if paper.kind == "damask":
                    low = paper.wood_to + 0.06 if paper.wood else 1.035
                    wall.add(GILT, moved(edging([(x0 + 0.040, low), (x1 - 0.040, low), (x1 - 0.040, 2.375), (x0 + 0.040, 2.375)], FILLET, closed=True), (0, 0.0605, 0)), cap=False)
        if paper.kind not in ("stones", "boards"):
            _crowned(wall, -end, end, 0.059)
        m.put(wall, (*(-3.0 * into), 0.0), math.atan2(into[1], into[0]) - math.pi / 2)
    if paper.kind not in ("stones", "boards"):
        _ceiling(m)
    if paper.kind == "stones":
        _flagged(m, rng)
        _limed(m, rng)
    if paper.floor:
        _parquet(m, paper.floor)
    for i, corner in enumerate(webs.split()):
        x, y = SIDES[corner[1]][0], SIDES[corner[0]][1]
        turn = {(-1, -1): 0.0, (1, -1): 0.5, (1, 1): 1.0, (-1, 1): 1.5}[x, y] * math.pi
        m.add(WEB, moved(cobweb(0.50 + 0.14 * (i % 2), np.random.default_rng([seed, i, 6])), (2.93 * x, 2.93 * y, 2.44), turn), cap=False)
    return m.piece("walls", 6.0, 6.0)


def beams(count=5, wood=OAK_BLACK, along="x", deep=0.10) -> Piece:
    """Under the ceiling."""
    m = Making()
    for at in np.linspace(-2.3, 2.3, count):
        m.box(wood, *((-2.94, 2.94, at - 0.06, at + 0.06) if along == "x" else (at - 0.06, at + 0.06, -2.94, 2.94)), 2.60 - deep, 2.60)
    return m.piece("beams", 6, 6)


def inner_wall(x0, x1, paper: Paper, panel: Paint, wall: Paint, seed=0, deep=0.12, corners=(0, 0)) -> Making:
    """A wall inside of a room, dressed like the outer ones. Its face is at y = 0 and looks along y. `corners` says
    at which of its ends it goes on around a corner that sticks out."""
    m, rng = Making(), np.random.default_rng([seed, 23])
    m.box(OAK_BLACK, x0, x1, -deep, -0.004, 0, 2.60)
    m.box(wall, x0, x1, -0.004, 0.0, CUT, 2.60)
    _dressed(m, panel, paper.rail, x0, x1, 0.0005, corners)
    _wall(m, x0, x1, CUT, paper, rng, 0.0008)
    _crowned(m, x0, x1, 0.0, corners)
    return m


def doorcase(wood=OAK, lit=OAK_LIT, crest=GILT, *, free: float, deep: float = 0.15) -> Piece:
    """Carved pillars on both sides of a doorway and a beam that lies on them. They stand closer to each other
    than the walls do. It is centred on the doorway, and the wall goes along x."""
    m = Making()
    x0, x1, top = free / 2, DOOR_WIDE / 2 + 0.10, 2.07
    for s in (1, -1):
        a, b = sorted((s * x0, s * x1))
        m.add(wood, prism(fluted(a, b, deep), 0.20, 1.91), cased(a, b, -deep, deep, [(0.014, 0.0), (0.014, 0.16), (0.010, 0.17), (0.007, 0.185), (0.0, 0.20)], True))
        m.add(lit, cased(a, b, -deep, deep, [(0.0, 1.90), (0.007, 1.903), (0.009, 1.910), (0.007, 1.917), (0.001, 1.920), (0.001, 1.978), (0.008, 1.981), (0.013, 1.990), (0.021, 2.006), (0.024, 2.018), (0.024, 2.048), (0.028, 2.052), (0.028, top)], True))
        for z0, z1 in ((0.24, 0.92), (1.02, 1.86)):  # and a field on the side that everybody passes
            m.add(lit, moved(framed(RAISED, 0.045 - deep, deep - 0.045, z0, z1), (s * x0, 0, 0), s * ACROSS))
        m.solid(a, b, -deep, deep, 0, top)
    m.box(wood, -x0, x0, -deep, deep, 0, 0.004)
    m.add(wood, cased(-x1, x1, -deep, deep, [(0.0, top), (0.0, 2.093), (0.006, 2.096), (0.006, 2.114), (0.002, 2.118), (0.002, 2.205), (0.008, 2.208), (0.013, 2.217), (0.018, 2.230), (0.018, 2.242), (0.034, 2.245), (0.037, 2.257), (0.045, 2.270), (0.045, 2.290), (0.050, 2.294), (0.050, 2.305)], True))
    m.solid(-x1, x1, -deep, deep, top, top + 0.235)
    face = Making()
    face.add(crest, moved(foliage(1.42, 0.074, 0.008), (0, deep + 0.002, 2.125)))
    for s in (1, -1):
        face.add(crest, moved(foliage(0.20, 0.050, 0.005), (s * (x0 + x1) / 2, deep + 0.001, 1.924)))
    for turn in (0.0, math.pi):
        m.put(face, yaw=turn)
    return m.piece("doorcase", 2 * x1, 2 * deep)


def wall_end(x, paper: Paper) -> Making:
    """A post that covers where an inner wall ends, at x and 12 cm behind y = 0."""
    m = Making()
    m.box(OAK_LIT, x - 0.012, x + 0.012, -0.135, 0.015, 0, 2.60)
    return m


# ---------------------------------------------------------------- lamps


def _chain(m: Making, metal: Paint, x, y, z0, z1) -> None:
    m.add(metal, moved(_links(z1 - z0), (x, y, z0)))


def _links(long: float) -> Mesh:
    """A chain that goes up from the origin, each link through the next."""
    count = max(1, round(long / 0.0225))
    link = scaled(ring(0.0135, 0.0023, sides=12, around=6), (0.68, 1.0, 1.0))
    return join(*(moved(link, (0, 0, long * (i + 0.5) / count), ACROSS * (i % 2) + 0.12 * math.sin(3.7 * i), 0, ACROSS) for i in range(count)))


class Hanging(NamedTuple):
    """How a scanned lamp is made to fit under a low ceiling, in shares of its width."""

    name: str
    body: float  # what is higher than that is left out,
    cup: float  # but for what is higher than that, which goes to the ceiling
    shines: object  # says of heights, distances from its middle and places in its photograph whether it is lit there
    glow: float
    lamps: tuple[tuple[float, float, float], ...]  # turn in degrees, distance and height


HANGING = [
    Hanging("Chandelier_03", 0.640, 1.223, lambda z, r, u, v: (u > 0.887) & (u < 0.991) & (v > 0.721) & (v < 0.814), 7.0, tuple((30.0 + 60 * i, 0.38, 0.39) for i in range(6))),
    Hanging("Chandelier_01", 0.616, 0.985, lambda z, r, u, v: (z > 0.250) & (r > 0.27), 1.6, tuple((60.0 * i + 27, 0.405, 0.52) for i in range(6))),
    Hanging("Chandelier_02", 0.560, 1.140, lambda z, r, u, v: (z > 0.270) & (r > 0.22), 1.6, tuple((60.0 * i, 0.39, 0.45) for i in range(6))),
]
BULB = paint("ffe0b0", rough=0.3, glow=7.0)


def chandelier(arms=6, power=560.0, reach=0.36, metal=BRASS, colour=LAMP, z=2.05) -> Piece:
    """An old one of brass that has got electric bulbs."""
    m = Making()
    lamp, wide = HANGING[0 if arms > 6 else 1 if arms == 6 else 2], 2 * reach
    model = scan(lamp.name, (wide, None, None), back=False)
    top = bounds(model)[1][2]
    for mesh, shown in model:
        paint_ = shown if "bulb" in shown.stuff or "lamps" in shown.stuff else replace_shade(shown, 0.45)  # old brass
        body, rest = split(mesh, lamp.body * wide)
        cup = split(rest, lamp.cup * wide)[1] if rest else None
        if cup:
            m.add(paint_, moved(cup, (0, 0, 2.60 - top)))
        if not body:
            continue
        body = moved(body, (0, 0, z))
        if not isinstance(body, Skin):
            m.add(paint_, body)
            continue
        if "bulb" in paint_.stuff or "lamps" in paint_.stuff:
            m.add(BULB, body, cap=False)
            continue
        at, (u, v) = body[0][body[1]].mean(axis=1), body.uv[body[1]].mean(axis=1).T
        lit = lamp.shines((at[:, 2] - z) / wide, np.hypot(at[:, 0], at[:, 1]) / wide, u % 1, v % 1)
        for some, there in ((lit, True), (~lit, False)):
            if some.any():
                mine = BULB if there and lamp.glow > 3 else shown._replace(glow=lamp.glow) if there else paint_
                m.add(mine, Skin(body[0], body[1][some], body.uv, body.normals), cap=False)
    m.add(metal, cylinder(0.006, (2.60 - z - lamp.body * wide) / 2, (0, 0, (2.60 + z + lamp.body * wide) / 2), 12))
    for turn, far, high in lamp.lamps:
        m.glows.append(shine((far * wide * math.cos(math.radians(turn)), far * wide * math.sin(math.radians(turn)), z + high * wide), 0.20 * power / len(lamp.lamps), colour, 0.012))
    m.glows.append(shine((0, 0, z - 0.24), 0.80 * power, colour, 0.050))  # what they throw down, from where it does not burn the brass
    return m.piece("chandelier", wide, wide)


def wheel_lamp(power=520.0, radius=0.46, z=2.10) -> Piece:
    """A hoop of forged iron full of candles, that hangs from three chains."""
    m, r = Making(), radius
    m.add(FORGED, moved(turned([(r - 0.004, -0.026), (r + 0.003, -0.026), (r + 0.0045, -0.024), (r + 0.0045, 0.024), (r + 0.003, 0.026), (r - 0.004, 0.026)], 120), (0, 0, z)))
    m.add(FORGED, moved(rounded_block((r - 0.003, 0.013, 0.0035), 0.0015), (0, 0, z - 0.014)), moved(rounded_block((r - 0.003, 0.013, 0.0035), 0.0015), (0, 0, z - 0.007), ACROSS))
    m.lathe(FORGED, [(0.0, -0.088), (0.006, -0.085), (0.010, -0.077), (0.006, -0.068), (0.005, -0.060), (0.012, -0.052), (0.020, -0.040), (0.018, -0.030), (0.026, -0.024), (0.030, -0.018), (0.030, 0.000), (0.020, 0.008), (0.0, 0.010)], z=z, sides=32, curved=False)
    rivet = turned([(0, 0), (0.0072, 0), (0.0066, 0.0024), (0.0040, 0.0044), (0, 0.0050)], 14)
    pan = [(0.0, 0.0), (0.012, 0.0), (0.030, 0.0025), (0.039, 0.008), (0.0415, 0.0085), (0.0410, 0.0110), (0.030, 0.0055), (0.0165, 0.0035), (0.0155, 0.006), (0.0155, 0.026), (0.0172, 0.0285), (0.0170, 0.0305), (0.0140, 0.0305), (0.0, 0.0290)]
    for k, a in enumerate(np.arange(8) * math.tau / 8 + 0.2):
        x, y = math.cos(a), math.sin(a)
        m.lathe(FORGED, pan, (r + 0.004) * x, (r + 0.004) * y, z + 0.034, 32, False)
        m.add(FORGED, tube(curve([((r + 0.007) * x, (r + 0.007) * y, z - 0.012), ((r + 0.016) * x, (r + 0.016) * y, z + 0.004), ((r + 0.014) * x, (r + 0.014) * y, z + 0.022), ((r + 0.004) * x, (r + 0.004) * y, z + 0.036)], 12), 0.0048, 10), put(rivet, ((r + 0.004) * x, (r + 0.004) * y, z - 0.014), (x, y, 0)))
        m.candle((r + 0.004) * x, (r + 0.004) * y, z + 0.063, 0.082 + 0.024 * math.sin(5 * a), 0.0135)
        if k % 2:
            m.glows.append(shine(((r + 0.004) * x, (r + 0.004) * y, z + 0.165), 0.05 * power, CANDLE, 0.012))
    for a in np.arange(3) * math.tau / 3 + 0.35:
        x, y, long = math.cos(a), math.sin(a), math.hypot(r - 0.03, 0.31)
        m.add(FORGED, moved(_links(long), ((r - 0.006) * x, (r - 0.006) * y, z + 0.030), a, -math.atan2(r - 0.03, 0.31)), put(rivet, ((r + 0.004) * x, (r + 0.004) * y, z + 0.012), (x, y, 0)), moved(block((0.0016, 0.011, 0.020), (0, 0, 0)), ((r - 0.005) * x, (r - 0.005) * y, z + 0.016), a))
    m.add(FORGED, moved(ring(0.026, 0.0040, (0, 0, 0), 32, 8), (0, 0, z + 0.346)))
    _chain(m, FORGED, 0, 0, z + 0.340, 2.575)
    m.lathe(FORGED, [(0.0, -0.030), (0.010, -0.028), (0.014, -0.018), (0.040, -0.008), (0.046, 0.0), (0.0, 0.0)], z=2.60, sides=32, curved=False)
    m.glows.append(shine((0, 0, z - 0.32), 0.80 * power, CANDLE, 0.050))  # what they throw down, from where it does not burn the iron
    return m.piece("ring of candles", 1.0, 1.0)


def lantern(power=260.0, z=2.02, colour=CANDLE, metal=FORGED) -> Piece:
    """A cage of angle iron with a candle in it, hanging from the ceiling. Its panes are gone."""
    m = Making()
    s, h = 0.085, 0.24
    square = lambda rows: loft([[(-w, -w, up), (w, -w, up), (w, w, up), (-w, w, up)] for w, up in rows])  # noqa: E731
    foot = square([(s + 0.001, -0.014), (s + 0.006, -0.012), (s + 0.007, -0.007), (s + 0.005, -0.001), (s + 0.002, 0.002), (s + 0.0015, 0.010), (s - 0.004, 0.011)])
    roof = square([(s - 0.004, h - 0.010), (s + 0.0015, h - 0.009), (s + 0.004, h - 0.003), (s + 0.016, h), (s + 0.021, h + 0.004), (s + 0.021, h + 0.007), (s + 0.010, h + 0.012), (0.066, h + 0.030), (0.046, h + 0.056), (0.036, h + 0.078), (0.034, h + 0.084), (0.034, h + 0.088), (0.022, h + 0.089), (0.022, h + 0.104), (0.036, h + 0.107), (0.037, h + 0.111), (0.020, h + 0.122), (0.004, h + 0.129)])
    side = [block((0.0085, 0.0010, h / 2), (s - 0.0085, s, h / 2)), block((0.0010, 0.0085, h / 2), (s, s - 0.0085, h / 2)), tube([(-s, s, 0.62 * h), (s, s, 0.62 * h)], 0.0021, 8), tube([(0, s, 0.62 * h), (0, s, h - 0.008)], 0.0018, 8), ellipsoid((0.007, 0.007, 0.008), (s - 0.004, s - 0.004, -0.018), 8, 12)]
    hinges = [cylinder(0.0042, 0.016, (s + 0.002, s + 0.002, share * h), 12) for share in (0.18, 0.82)]
    m.add(metal, *(moved(mesh, (0, 0, z)) for mesh in (foot, roof, *hinges)), *(moved(mesh, (0, 0, z), turn * ACROSS) for turn in range(4) for mesh in side))
    m.add(metal, moved(ring(0.0165, 0.0030, sides=24, around=8), (0, 0, z + h + 0.143), roll=ACROSS))
    m.lathe(metal, [(0.0, 0.0), (0.034, 0.0), (0.040, 0.007), (0.0385, 0.008), (0.032, 0.0025), (0.0, 0.0025)], z=z + 0.011, sides=32, curved=False)
    m.candle(0, 0, z + 0.013, 0.112, 0.022)
    _chain(m, metal, 0, 0, z + h + 0.155, 2.575)
    m.lathe(metal, [(0.0, -0.030), (0.010, -0.028), (0.014, -0.018), (0.034, -0.008), (0.040, 0.0), (0.0, 0.0)], z=2.60, sides=28, curved=False)
    m.glows.append(shine((0, 0, z + 0.158), power, colour, 0.018))
    return m.piece("lantern", 0.2, 0.2)


def sconce(power=70.0, z=1.52, metal=BRASS, lit=True) -> Piece:
    """Three candles on a bracket."""
    m = Making()
    for mesh, colour in scan("brass_candleholders", only="brass_candleholder_02", back=False):
        arms = split(mesh, 0.062)[1]
        if arms and (lit or "flame" not in colour.stuff):
            m.add(colour, moved(arms, (0, 0.125, z - 0.235)), cap=False)
    a = np.arange(40) * math.tau / 40
    plate = loft([np.column_stack([share * 0.046 * np.cos(a), share * 0.098 * np.sin(a), np.full(40, out)]) for share, out in ((1.0, -0.018), (1.0, 0.004), (0.95, 0.009), (0.88, 0.007), (0.80, 0.005), (0.72, 0.010), (0.58, 0.014), (0.30, 0.017), (0.10, 0.018))])
    m.add(metal, moved(plate, (0, 0, z - 0.085), roll=-ACROSS), tube([(0, 0.010, z - 0.085), (0, 0.045, z - 0.112), (0, 0.090, z - 0.110), (0, 0.127, z - 0.084)], [0.0075, 0.0055, 0.0050, 0.0055], 12))
    if lit:
        m.glows.append(shine((0, 0.25, z + 0.16), power, CANDLE, 0.012))
    return m.piece("candles", 0.25, 0.15)


def grave_candles(count=7, power=90.0, seed=0, spread=0.26) -> Piece:
    """Thick candles on the floor, in their own wax."""
    m, rng = Making(), np.random.default_rng([seed, 31])
    for i in range(count):
        far, a = spread * math.sqrt((i + 0.4) / count), i * 2.4
        x, y, high, r = far * math.cos(a), far * math.sin(a), rng.uniform(0.05, 0.26), rng.uniform(0.020, 0.034)
        m.add(WAX, cylinder(r * 1.7, 0.003, (x, y, 0.003), 14, r * 1.4))
        m.candle(x, y, 0.004, high, r, rng.random() < 0.85)
    m.solid(-spread, spread, -spread, spread, 0, 0.16)
    m.glows.append(shine((0.02, 0.02, 0.36), power, CANDLE, 0.012))
    return m.piece("candles on the floor", 2 * spread, 2 * spread)


# ---------------------------------------------------------------- pictures on the walls


GILDED = [(-1.0, 0.0), (-1.0, 0.30), (-0.95, 0.58), (-0.87, 0.82), (-0.77, 0.96), (-0.67, 1.0), (-0.59, 0.95), (-0.54, 0.84), (-0.50, 0.80), (-0.42, 0.62), (-0.34, 0.50), (-0.26, 0.44), (-0.22, 0.44), (-0.20, 0.51), (-0.16, 0.54), (-0.12, 0.49), (-0.10, 0.36), (-0.02, 0.30), (0.0, 0.10)]  # from its outer to its inner edge
CARVED = {  # scanned frames: how wide and high the picture in them is, in shares of the whole, and their colour if not their own
    True: ("hanging_picture_frame_03", 0.690, 0.730, "33251c"),  # oval
    False: ("fancy_picture_frame_02", 0.625, 0.672, None),
}


@cache
def _carved(oval: bool, wide: float, high: float) -> Model:
    """A scanned frame without what was in it, and with fewer triangles than it had."""
    (name, share, tall, tint), found = CARVED[oval], []
    for mesh, colour in scan(name, (wide, None, high), tint=tint):
        if isinstance(mesh, Skin) and not any(word in colour.stuff for word in ("canvas", "artwork", "glass")):
            x, _, z = np.abs(mesh[0][mesh[1]].mean(axis=1) - (0, 0, high / 2)).T / np.array([[share * wide / 2], [1], [tall * high / 2]])
            outside = (np.hypot(x, z) if oval else np.maximum(x, z)) > 1
            found.append(Part(thinned(Skin(mesh[0], mesh[1][outside], mesh.uv, mesh.normals), 0.0090 * max(wide, high)), colour))
    return found


def _frame(m: Making, w, h, z, oval: bool, wide=0.055, metal=GILT) -> list[tuple[float, float]]:
    """A carved frame that is `wide` metres wider than w and h on each side. Returns the outline of what it leaves free."""
    across, along = (w + 2 * wide, h + 2 * wide) if h >= w else (h + 2 * wide, w + 2 * wide)
    if along >= 0.48 and along < 1.6 * across and (carved := _carved(oval, across, along)):
        _, share, tall, _ = CARVED[oval]
        for mesh, colour in carved:
            mesh = moved(mesh, (0, 0, -along / 2))
            m.add(colour, moved(mesh if h >= w else moved(mesh, lean=ACROSS), (0, -0.012, z)), cap=False)
        w, h = (share * across, tall * along) if h >= w else (tall * along, share * across)
        if oval:  # and gold between the wood and the picture
            m.add(metal, edging(disc(0, z, w / 2, h / 2, 72), [(-0.016, 0.0), (-0.016, 0.012), (-0.010, 0.017), (-0.004, 0.015), (0.001, 0.009), (0.002, 0.0)], closed=True), cap=False)
            return disc(0, z, w / 2, h / 2, 72)
        return box_of(-w / 2, w / 2, z - h / 2, z + h / 2)
    path = disc(0, z, w / 2, h / 2, 72) if oval else box_of(-w / 2, w / 2, z - h / 2, z + h / 2)
    m.add(metal, edging(path, [(-wide, -0.018)] + [(wide * u, 0.80 * wide * out) for u, out in GILDED[1:]], closed=True), cap=False)
    t = np.linspace(0, 1, 6)
    swell = np.sin(math.pi * (0.10 + 0.88 * t)) ** 0.7
    ends = [(0, h / 2, 90), (0, -h / 2, 270)] if oval else [(sx * w / 2, sz * h / 2, a) for sx, sz, a in ((1, 1, 45), (-1, 1, 135), (-1, -1, 225), (1, -1, 315))]
    for x, dz, way in ends:
        out, far = math.radians(way), 0.52 * wide * (1.0 if oval else 1.414)
        start = np.array([x + far * math.cos(out), z + dz + far * math.sin(out)])
        for turn, long, bend in ((0, 0.50, 0), (50, 0.75, 1), (-50, 0.75, -1), (100, 1.0, -1), (-100, 1.0, 1), (135, 1.7, -0.2), (-135, 1.7, 0.2)):
            a = out + math.radians(turn) + 0.7 * bend * t
            m.add(metal, moved(edging(start + np.column_stack([np.cumsum(np.cos(a)), np.cumsum(np.sin(a))]) * long * wide / 6, LEAFY, 0.17 * wide * swell, 0.22 * wide * (1.1 - 0.7 * t)), (0, 0.70 * wide, 0)))
        m.add(metal, ellipsoid((0.17 * wide, 0.22 * wide, 0.17 * wide), (start[0], 0.76 * wide, start[1]), 6, 12))
    return path


OLD = {"rough": 0.32, "metal": 0.0, "coat": 0.6}  # varnish that has gone brown
PAINTINGS = [  # and which part of the photograph is good: left, right, low and high
    (real("fancy_picture_frame_02:fancy_picture_frame_02_canvas", "5b5040", **OLD), (0.13, 0.87, 0.05, 0.96)),
    (real("fancy_picture_frame_01:fancy_picture_frame_01_canvas", "594a38", **OLD), (0.02, 0.98, 0.18, 0.88)),
    (real("hanging_picture_frame_02:hanging_picture_frame_02_artwork", "544936", **OLD), (0.04, 0.96, 0.04, 0.96)),
    (real("standing_picture_frame_02:standing_picture_frame_02_artwork", "4a4a42", **OLD), (0.10, 0.90, 0.10, 0.96)),
]


def _painting(which: int, outline, y) -> Part:
    """As much of an old painting as fits into an outline. Every second time it is seen in a mirror, and it differs which end is cut off."""
    stuff, (left, right, low, high) = PAINTINGS[which % len(PAINTINGS)]
    have, want = (right - left) / (high - low), float(np.divide(*np.ptp(np.asarray(outline), axis=0)))
    if want < have:
        spare = (right - left) * (1 - want / have) * ((0.62 * which) % 1.0)
        left, right = left + spare, left + spare + (high - low) * want
    else:
        spare = (high - low) * (1 - have / want) / 2
        low, high = low + spare, high - spare
    return picture(stuff, (right, left, low, high) if which // len(PAINTINGS) % 2 else (left, right, low, high), outline, y)


# In a photograph there is still water that goes from black at its lower end to light grey: how light it is, and at which height there.
WATER = "standing_picture_frame_01:standing_picture_frame_01_artwork"
SHADES = np.array([0.029, 0.038, 0.051, 0.073, 0.100, 0.123, 0.163, 0.206, 0.253, 0.308, 0.364, 0.420, 0.470]), np.linspace(0.01, 0.37, 13)


def _tone(code: str) -> Paint:
    """What the darker and lighter shades of a colour are taken from. This is the lightest."""
    return replace_shade(real(WATER, code, **OLD), 0.71)


class Painted(NamedTuple):
    """One shape in a portrait. The eyes of who sits there are at the origin, and look along y."""

    mesh: Mesh
    code: str  # its colour
    light: object = 1.0  # how much of the light it gets, or what says so of its points
    rough: float = 0.10  # how uneven the paint is laid on


@cache
def _head() -> tuple[Skin, np.ndarray]:
    """The scanned one that is on the bust, and what each of its faces is: 0 skin, 1 hair, 2 lips."""
    mesh = drawn(moved(moved(scan("marble_bust_01", back=False)[0].mesh, yaw=0.218), (-0.0185, -0.125, -0.387)), MARBLE)
    mesh = thinned(Skin(mesh.points, mesh.faces, np.zeros((len(mesh.points), 2)), mesh.normals), 0.0034)
    x, y, z = mesh[0][mesh[1]].mean(axis=1).T
    edge = np.select([y > -0.055, y > -0.112, (y > -0.158) & (np.abs(x) > 0.070)], [0.052 - np.maximum(np.abs(x) - 0.045, 0), np.full(len(x), 0.012), np.full(len(x), 0.026)], -0.075 - 0.3 * (y + 0.105))
    lips = (np.hypot(x / 0.026, (z + 0.0735) / 0.0105) < 1) & (y > -0.01)
    return mesh, np.where(lips, 2, z > edge)


def _gown(*rows, y=-0.135, folds=0, deep=0.0) -> Mesh:
    """Cloth around somebody: heights, half its width and depth there, and where its middle is."""
    a = np.arange(96) * math.tau / 96
    out = []
    for z, w, d, *more in rows:
        fold = deep * np.cos(folds * a + 1.3 * np.sin(3 * a + 7 * z) + 4 * z)
        out.append(np.column_stack([(w + fold) * np.cos(a), (more[0] if more else y) + (d + fold) * np.sin(a), np.full(96, z)]))
    return loft(out)


def _locks(radii, at, count: float, deep=0.05, fine=20) -> Mesh:
    """Hair that is combed to both sides, away from the middle."""
    v, f = ellipsoid(radii, (0, 0, 0), fine, 2 * fine + 8)
    u = v / radii
    return v * (1 + deep * np.cos(count * u[:, 1] + 1.7 * np.sin(2.3 * u[:, 2] + count) + 0.8 * u[:, 0]))[:, None] + at, f


def _sitter(who: int) -> list[Painted]:
    """Somebody of the family."""
    kind, rng = who % 7, np.random.default_rng([who, 41])
    skin, linen, gold, dark = "c99c78", "cfc5ae", "a98546", ("3f2a1d", "2e211a", "533c27")[who % 3]
    wig = {1: "4c3727", 4: "8f8777"}.get(kind)
    head, sort = _head()
    keep = head[0][head[1]].mean(axis=1)[:, 2] > (-0.27 if kind == 2 else -0.140)
    below = lambda p: np.interp(p[:, 2], (-0.20, -0.160, -0.122, -0.104), (1.0, 0.62, 0.42, 1.0)) * (np.interp(p[:, 2], (0.0, 0.04), (1.0, 0.55)) if kind == 3 else 1.0)  # in the shadow of the chin, and of a hat
    found = [Painted(Skin(head[0], head[1][keep & (sort == k)], head.uv, head.normals), code, light, rough) for k, code, light, rough in ((0, skin, below, 0.07), (1, wig or dark, 0.8, 0.3), (2, "945f4c", 0.85, 0.05)) if (keep & (sort == k)).any()]
    for s in (1, -1):  # eyes that see, their lids, and brows
        found += [
            Painted(tiled([disc(s * 0.0335, -0.0004, 0.0130, 0.0055, 16)], depth=-0.0016), "b7a88f", 0.9, 0.0),
            Painted(tiled([disc(s * 0.0335, 0.0005, 0.0064, 0.0056, 14)], depth=-0.0008), "33241a", 0.4, 0.0),
            Painted(tiled([disc(s * 0.0335 + 0.002, 0.0025, 0.0013, n=8)], depth=0.0), linen, 1.2, 0.0),
            Painted(tube([(s * 0.0190, -0.004, -0.0015), (s * 0.0265, 0.002, 0.0052), (s * 0.0335, 0.003, 0.0068), (s * 0.0415, 0.001, 0.0050), (s * 0.0490, -0.006, -0.0020)], [0.0007, 0.0013, 0.0014, 0.0013, 0.0008], 6), "2e1e14", 0.6, 0.0),
            Painted(tube([(s * 0.014, 0.006, 0.0165), (s * 0.034, 0.004, 0.0210), (s * 0.053, -0.012, 0.0140)], [0.0018, 0.0026, 0.0010], 6), dark, 0.6, 0.3),
        ]
    beard = [Painted(_locks((0.041, 0.035, 0.052), (0, -0.022, -0.108), 9), dark, 0.75, 0.3)]
    lip = [Painted(tube([(0, 0.013, -0.060), (s * 0.018, 0.011, -0.064), (s * 0.040, -0.012, -0.080)], [0.0055, 0.0070, 0.0018], 8), dark, 0.75, 0.3) for s in (1, -1)]

    def coat(code: str, folds=0, deep=0.0) -> list[Painted]:
        body = _gown((-0.95, 0.262, 0.160), (-0.60, 0.244, 0.153), (-0.42, 0.234, 0.146), (-0.33, 0.224, 0.136), (-0.27, 0.204, 0.122), (-0.235, 0.178, 0.110), (-0.205, 0.142, 0.098), (-0.175, 0.100, 0.085), (-0.150, 0.080, 0.078), folds=folds, deep=deep)
        t = np.linspace(0, 1, 22)
        wrinkles = 1 + 0.055 * np.cos(27 * t + 2.0 * np.sin(9 * t)) * np.sin(math.pi * np.clip(1.3 * t, 0, 1))
        arms = []
        for s in (1, -1):
            line = np.array([(s * 0.172, -0.135, -0.300), (s * 0.236, -0.122, -0.420), (s * 0.254, -0.060, -0.600), (s * 0.165, 0.048, -0.715), (s * 0.055, 0.082, -0.690)])
            path = np.column_stack([np.interp(t, np.linspace(0, 1, 5), column) for column in line.T])
            path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
            arms.append(Painted(tube(path, np.interp(t, np.linspace(0, 1, 5), (0.070, 0.069, 0.060, 0.050, 0.042)) * wrinkles, 20), code, 0.9))
        return [Painted(body, code), *arms]

    def buttons(x, z0, z1, step=0.050) -> list[Painted]:
        return [Painted(ellipsoid((0.0080, 0.0045, 0.0080), (x, 0.016 + np.interp(z, (-0.5, -0.27), (0.012, 0.0)), z), 6, 10), gold, 1.1, 0.0) for z in np.arange(z0, z1, -step)]

    if wig:  # long curls, a cravat, and a coat that is open over a waistcoat
        code, vest = ("55201b", "7d6a49") if kind == 1 else ("3f3325", "655d4c")
        found.append(Painted(_locks((0.106, 0.122, 0.086), (0, -0.112, 0.064), 19, 0.035), wig, 0.85, 0.25))
        found += [Painted(_locks((0.031, 0.050, 0.027), (s * (0.094 + 0.010 * math.sin(2.3 * k + who)), -0.085 + 0.008 * math.cos(1.9 * k), 0.044 - 0.030 * k), 7, 0.10, 11), wig, 0.85 - 0.045 * k, 0.25) for s in (1, -1) for k in range(8)]
        found += coat(code)
        found.append(Painted(_gown((-0.95, 0.095, 0.020, 0.013), (-0.50, 0.076, 0.020, 0.002), (-0.34, 0.058, 0.018, -0.009), (-0.20, 0.040, 0.016, -0.040), folds=9, deep=0.0015), vest, 0.9, 0.35))
        found += [Painted(tube([(s * 0.046, -0.040, -0.195), (s * 0.064, 0.002, -0.300), (s * 0.084, 0.018, -0.500), (s * 0.102, 0.026, -0.950)], [0.008, 0.012, 0.012, 0.012], 10), code, 1.15) for s in (1, -1)]
        found += [Painted(_gown((-0.182, 0.086, 0.084), (-0.160, 0.084, 0.084), (-0.126, 0.074, 0.079), y=-0.118, folds=9, deep=0.003), linen), Painted(_gown((-0.37, 0.050, 0.012), (-0.31, 0.044, 0.016), (-0.22, 0.032, 0.022), (-0.165, 0.040, 0.026), y=-0.016, folds=6, deep=0.006), linen)]
        found += buttons(0.004, -0.40, -0.95)
    elif kind == 0:  # a ruff
        r, a = np.meshgrid([0.070, 0.150, 0.160, 0.150, 0.070], np.linspace(0, -math.tau, 241))
        z = np.broadcast_to([-0.024, -0.018, 0.0, 0.018, 0.022], r.shape) + 0.013 * np.cos(30 * a) * (r > 0.1)
        ruff = woven(np.stack([r * np.cos(a), r * np.sin(a), z], axis=2).reshape(-1, 3), 241, 5)
        found += beard + lip + coat("2d2926", 11, 0.007) + [Painted(moved(ruff, (0, -0.112, -0.150), roll=0.12), linen, 0.95)] + buttons(0.012, -0.32, -0.90)
    elif kind == 2:  # ringlets, pearls, and lace on her shoulders
        t = np.linspace(0, 1, 40)
        for s in (1, -1):
            for x, y, long, turn in ((0.082, -0.045, 0.125, 0.0), (0.096, -0.075, 0.150, 2.0), (0.094, -0.110, 0.165, 4.0)):
                a = turn + 26 * t
                found.append(Painted(tube(np.column_stack([s * (x + 0.012 * np.sin(2.2 * t)) + 0.0075 * np.cos(a), y + 0.0075 * np.sin(a), 0.035 - long * t]), 0.0135 - 0.0055 * t, 9), dark, 0.9, 0.25))
        found.append(Painted(_gown((-0.95, 0.260, 0.175), (-0.55, 0.200, 0.150), (-0.40, 0.205, 0.152), (-0.30, 0.216, 0.142), (-0.262, 0.205, 0.122), folds=15, deep=0.006), "26343d", 1.0, 0.2))
        found.append(Painted(_gown((-0.358, 0.238, 0.163), (-0.350, 0.238, 0.163), (-0.300, 0.228, 0.152), (-0.262, 0.202, 0.124), (-0.250, 0.182, 0.112), folds=30, deep=0.004), linen, 0.95, 0.25))
        found += [Painted(ellipsoid((0.0072,) * 3, (0.088 * math.sin(a), -0.118 + 0.100 * math.cos(a), -0.165 - 0.045 * math.cos(a)), 6, 10), linen, 1.2, 0.0) for a in np.linspace(-1.35, 1.35, 21)]
    elif kind == 3:  # a tall hat and a broad collar
        a, r = np.meshgrid(np.linspace(0, math.tau, 73), np.linspace(0.09, 0.212, 5), indexing="ij")
        brim = np.stack([r * np.cos(a), 0.92 * r * np.sin(a), 0.75 * (r - 0.09) * np.cos(2 * a) ** 2 * 0.5], axis=2)
        hat = [woven(brim.reshape(-1, 3), 73, 5), cylinder(0.103, 0.058, (0, 0, 0.056), 40, 0.088), ellipsoid((0.088, 0.088, 0.012), (0, 0, 0.114), 8, 40)]
        found += lip + coat("2b2724", 9, 0.006) + [Painted(moved(mesh, (0.004, -0.115, 0.076), 0, 0.10, -0.10), "2a2623", 1.0) for mesh in hat]
        found.append(Painted(moved(cylinder(0.106, 0.010, (0, 0, 0.014), 40), (0.004, -0.115, 0.076), 0, 0.10, -0.10), "4a3b27", 1.0))
        found.append(Painted(_gown((-0.268, 0.176, 0.150), (-0.258, 0.176, 0.150), (-0.215, 0.150, 0.128), (-0.170, 0.106, 0.100), (-0.132, 0.078, 0.080), y=-0.122, folds=7, deep=0.003), linen, 0.85, 0.2))
        found += [Painted(tube([(0.000, -0.018, -0.165), (0.004, 0.018, -0.215), (0.012, 0.034, -0.272)], 0.0016, 6), "4d463b", 0.5, 0.0), Painted(tube([(-0.012, 0.030, -0.240), (-0.016, 0.036, -0.330)], [0.0025, 0.0060], 8), linen, 0.9)]
    else:  # a flat cap, and fur on his shoulders
        found += beard + coat("38281f", 10, 0.006) + [Painted(moved(_locks((0.160, 0.150, 0.046), (0, 0, 0), 5, 0.03), (0.020, -0.105, 0.088), 0, 0.24, -0.06), "4f1f1b", 1.0, 0.2), Painted(_gown((-0.175, 0.090, 0.086), (-0.150, 0.082, 0.082), (-0.132, 0.076, 0.079), y=-0.118, folds=12, deep=0.002), linen, 0.9)]
        found += [Painted(tube([(s * 0.075, -0.105, -0.155), (s * 0.118, -0.050, -0.235), (s * 0.086, 0.014, -0.40), (s * 0.066, 0.026, -0.90)], [0.026, 0.044, 0.046, 0.042], 28), "5a4029", 0.95, 0.65) for s in (1, -1)]
    turn = rng.uniform(0.18, 0.42) * (-1) ** (who // 7 + who)
    return [shape._replace(mesh=moved(shape.mesh, yaw=turn)) for shape in found]


def _painted(who: int, outline, y) -> Model:
    """A portrait as it was painted long ago: flat on its canvas, lit from the upper left, and the rest in the dark."""
    outline = np.asarray(outline, dtype=float)
    low, high = outline.min(axis=0), outline.max(axis=0)
    middle, half = (low + high) / 2, (high - low) / 2
    size = 2 * half[1] / (0.60 if half[1] < 0.30 else 0.78 if half[1] < 0.5 else 0.95)
    eyes, oval = low[1] + 1.27 * half[1], len(outline) > 4

    def shown(x, z, out, faces, shade, code, rough) -> Part:
        far = (np.hypot(x / half[0], (z - middle[1]) / half[1]) if oval else np.maximum(np.abs(x) / half[0], np.abs(z - middle[1]) / half[1])) / 1.02
        far = np.maximum(far, 1.0)  # what the frame covers is pushed under its edge
        shade = shade * (1 + rough * humps(np.column_stack([x, 0.35 * z, 0 * x]), 0.010, who))
        points = np.column_stack([x / far, y + out, middle[1] + (z - middle[1]) / far])
        uv = np.column_stack([0.66 + 0.10 * x, np.interp(0.47 * shade, *SHADES)])
        return Part(Skin(points, faces, uv, np.tile((0.0, 1.0, 0.0), (len(x), 1))), _tone(code)._replace(lay="own"))

    x, z = (g.ravel() for g in np.meshgrid(np.linspace(1.04, -1.04, 31), np.linspace(-1.04, 1.04, 41)))
    ground = 0.035 + 0.21 * np.exp(-(((x - 0.15) / 0.80) ** 2) - ((z - 0.25) / 0.70) ** 2)
    faces = net(np.zeros((41, 31, 3)))[1]
    found = [shown(x * half[0], middle[1] + z * half[1], 0 * x, faces, ground, "75603f", 0.22)]
    for mesh, code, light, rough in _sitter(who):
        seen = drawn(mesh, paint(code))
        p, a, b, c = seen.points, *seen.faces.T
        used, front = np.unique(seen.faces[np.cross(p[b] - p[a], p[c] - p[a])[:, 1] > 0], return_inverse=True)
        p = p[used]
        shade = (light(p) if callable(light) else light) * (0.05 + 0.95 * np.clip(seen.normals[used] @ (0.56, 0.52, 0.65), 0, 1) ** 1.2) * np.interp(p[:, 2], (-0.75, -0.25, -0.02), (0.25, 0.70, 1.0))
        found.append(shown(size * p[:, 0], eyes + size * p[:, 2], 0.0014 + 0.0025 * np.clip(p[:, 1], -0.35, 0.16), front.reshape(-1, 3), shade, code, rough))
    return found


def portrait(sitter=0, w=0.50, h=0.66, z=1.66, oval=False, eyes: Paint | None = None) -> Piece:
    """An old painting in a gilded frame: somebody of the family, or if it is wide, some place."""
    m = Making()
    outline = _frame(m, w, h, z, oval)
    for canvas, stuff in [_painting(sitter, outline, 0.004)] if w > h or sitter % 7 == 5 else _painted(sitter, outline, 0.003):
        m.add(stuff._replace(rough=0.62, coat=0.05) if w > 1 else stuff, canvas, cap=False)  # varnish on a big one would only show the lamp
    return m.piece("portrait", w + 0.1, 0.05)


def view_of_the_house(w=2.30, h=1.25, z=1.70) -> Piece:
    """A big painting: the house itself on its river, in the evening."""
    m = Making()
    canvas, stuff = _painting(1, box_of(-w / 2, w / 2, z - h / 2, z + h / 2), 0.004)
    m.add(stuff, canvas, cap=False)
    _frame(m, w, h, z, False, 0.085)
    return m.piece("big painting", w + 0.2, 0.08)


def _plaque(m: Making, z, size=1.0) -> None:
    """A board of oak shaped like a shield, for trophies. It is 2 cm thick."""
    side = curve([(0.0, -0.300), (0.095, -0.232), (0.168, -0.115), (0.204, 0.050), (0.214, 0.190), (0.188, 0.246), (0.100, 0.222), (0.0, 0.232)], 34) * size
    path = np.vstack([side, side[-2:0:-1] * (-1, 1)])
    m.add(OAK, moved(upright(path, 0.010), (0, 0.010, z)), cap=False)
    m.add(OAK_BLACK, moved(edging(path, [(0.010, 0.0), (0.011, 0.006), (0.016, 0.009), (0.022, 0.008), (0.026, 0.004), (0.027, 0.0)], closed=True), (0, 0.020, z)), cap=False)


def moose_head(z=1.86) -> Piece:
    m = Making()
    _plaque(m, z)
    m.model(list(manor_beasts.moose()), (0, 0.018, z))
    return m.piece("moose", 1.2, 0.8)


def antlers(z=1.95) -> Piece:
    """A stag's, with its skull."""
    m = Making()
    _plaque(m, z, 0.62)
    m.add(AGED, board(-0.034, 0.034, 0.019, 0.0212, z - 0.150, z - 0.136))
    m.model(list(manor_beasts.stag()), (0, 0.018, z + 0.055))
    return m.piece("antlers", 0.7, 0.3)


def arms_of_the_house(z=1.78) -> Piece:
    """Two swords behind a shield that has been in a war."""
    m = Making()
    for s in (1, -1):
        m.model(placed(placed(scan("antique_estoc", (0.31, 0.048, 1.24), back=False), (0, 0, -0.60)), (0, 0.025 - 0.006 * s, z), 0, 0.66 * s))
    m.model(scan("kite_shield", (0.385, 0.055, 0.98)), (0, 0.032, z - 0.50))
    return m.piece("coat of arms", 0.8, 0.06)


def _fringe(m: Making, line, long, colour=THREAD, pitch=0.0062, thread=0.0048) -> None:
    """Threads that hang from a braid along points in space."""
    line, at = np.asarray(line, dtype=float), even(line, pitch)
    count, rng = len(at), np.random.default_rng(len(at))
    way = np.gradient(at, axis=0)[:, :2]
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    along = thread * np.array([-0.5, 0.5, 0.375, -0.375]) + rng.uniform(-0.0025, 0.0025, count)[:, None] * (0, 0, 1, 1)
    down = -long * rng.uniform(0.86, 1.0, count)[:, None] * (0, 0, 1, 1)
    v = np.stack([at[:, :1] + along * way[:, :1], at[:, 1:2] + along * way[:, 1:], at[:, 2:] + down], axis=2)
    first = 4 * np.arange(count)[:, None]
    m.add(colour, (v.reshape(-1, 3), np.vstack([first + (0, 1, 2), first + (0, 2, 3)])), cap=False)
    m.add(colour, tube(line, 0.0052, 8), cap=False)


def _swag(x0, x1, y, z, drop, folds=5) -> tuple[Mesh, np.ndarray]:
    """Cloth that hangs in a bow between two points and looks along y, and the points of its lower edge."""
    s, t = np.meshgrid(np.linspace(0, 1, 37), np.linspace(1, 0, folds * 9 + 1), indexing="ij")
    bow = (4 * s * (1 - s)) ** 0.85
    wave = np.cos(math.tau * folds * t**0.9 + 1.4 * (s - 0.5))
    v = np.stack([x0 + (x1 - x0) * s, y + 0.030 * bow * np.sin(0.75 * math.pi * t) + 0.013 * wave * (0.35 + 0.65 * bow), z - 0.030 * t - drop * t * bow], axis=2)
    return woven(v.reshape(-1, 3), *s.shape), v[:, 0]


def tall_window(cloth=BURGUNDY, wide=1.10, power=230.0, seed=0, pelmet=MAHOGANY) -> Piece:
    """It looks out into the park by moonlight, and has long curtains."""
    m, window = Making(), Making()
    x, low, arch, top = wide / 2, 0.50, 1.78, 2.24
    curve = [(x * math.cos(t), arch + (top - arch) * math.sin(t)) for t in np.linspace(0, math.pi, 33)]
    hole = [(-x, low), (x, low), *curve]
    night, stuff = picture(NIGHT, (0.0, 1.0, 0.0, 1.0), hole, -0.014)
    window.add(stuff, night, cap=False)
    window.add(PANE, block((x, 0.0015, (arch - low) / 2), (0, 0.006, (low + arch) / 2)), moved(upright(curve, 0.0015), (0, 0.006, 0)), cap=False)
    frame = [(-0.082, -0.032), (-0.082, 0.024), (-0.072, 0.034), (-0.060, 0.037), (-0.050, 0.031), (-0.044, 0.025), (-0.014, 0.025), (-0.008, 0.031), (0.0, 0.033), (0.006, 0.027), (0.006, 0.020), (0.036, 0.020), (0.042, 0.012), (0.042, -0.016)]
    window.add(OAK, edging(hole, frame, closed=True), cap=False)
    bar = np.array([(-0.011, -0.014), (-0.011, 0.012), (-0.005, 0.019), (0.005, 0.019), (0.011, 0.012), (0.011, -0.014)])
    lines = [[(at, low), (at, arch)] for at in (-x / 2, x / 2)] + [[(-x, z), (x, z)] for z in (0.93, 1.36)]
    lines += [[(0.10 * math.cos(a), arch + 0.10 * math.sin(a)), (x * math.cos(a), arch + (top - arch) * math.sin(a))] for a in np.radians((45, 90, 135))]
    lines.append([(0.10 * math.cos(a), arch + 0.10 * math.sin(a)) for a in np.linspace(0, math.pi, 13)])
    window.add(OAK, *(edging(line, bar) for line in lines), edging([(0, low), (0, arch)], bar * (2.6, 1.35)), edging([(-x, arch), (x, arch)], bar * (2.4, 1.5)), cap=False)
    window.add(BRASS, tube([(0, 0.030, 0.62), (0, 0.030, 1.66)], 0.0055, 10), tube([(0, 0.030, 1.10), (0.004, 0.052, 1.10), (0.030, 0.056, 1.085), (0.075, 0.052, 1.075)], [0.006, 0.006, 0.005, 0.007], 10), *(block((0.010, 0.004, 0.018), (0, 0.027, z)) for z in (0.62, 1.10, 1.66)), cap=False)
    window.box(OAK, -x - 0.10, x + 0.10, -0.034, 0.074, low - 0.030, low)
    window.add(OAK, moulding([(-0.034, low - 0.075), (0.046, low - 0.075), (0.052, low - 0.060), (0.062, low - 0.048), (0.066, low - 0.030), (-0.034, low - 0.030)], -x - 0.08, x + 0.08))
    m.put(window, (0, 0.034, 0))  # in front of the panels that are on the wall below it
    for s in (1, -1):
        m.add(cloth, curtain(s * (x + 0.255), s * (x - 0.22), 0.140, 0.012, 2.35, 7, 0.024, 0.42), cap=False)
        a = np.linspace(0, math.tau, 26)
        rope = np.column_stack([s * (x + 0.145) + 0.112 * np.cos(a), 0.140 + 0.043 * np.sin(a), 1.05 - s * 0.045 * np.cos(a)])
        m.add(THREAD, tube(rope, 0.0085, 10), cap=False)
        for dx, dz in ((0.030, 0.0), (0.052, 0.022)):
            m.add(THREAD, moved(full([(0.003, 0.0), (0.016, 0.004), (0.013, 0.060), (0.009, 0.068), (0.012, 0.078), (0.009, 0.090), (0.003, 0.096), (0.003, 0.150)], False, 14), (s * (x + dx), 0.190, 0.905 + dz)))
    m.add(cloth, curtain(-x - 0.25, x + 0.25, 0.168, 2.16, 2.37, 17, 0.007))
    ends = np.linspace(-x - 0.262, x + 0.262, 4)
    for i in (0, 2, 1):
        bow, edge = _swag(ends[i] + 0.004, ends[i + 1] - 0.004, 0.186 + 0.006 * (i == 1), 2.365, 0.155)
        m.add(cloth, bow, cap=False)
        _fringe(m, edge, 0.034)
    for at, low_ in zip(ends, (1.98, 2.06, 2.06, 1.98)):  # and where the bows meet, a short end hangs down
        m.add(cloth, curtain(at - 0.045, at + 0.045, 0.212, low_, 2.365, 3, 0.009))
        _fringe(m, [(at - 0.045, 0.212, low_ + 0.003), (at + 0.045, 0.212, low_ + 0.003)], 0.030)
    m.add(pelmet, cased(-x - 0.262, x + 0.262, -0.018, 0.200, cornice(2.352, 2.440, 0.026)))
    m.add(GILT, cased(-x - 0.262, x + 0.262, -0.018, 0.200, [(0.0, 2.348), (0.005, 2.350), (0.007, 2.355), (0.005, 2.360), (0.0, 2.362)]), moved(foliage(0.62, 0.070, 0.010), (0, 0.206, 2.366)))
    m.glows.append(shine((0, 0.105, 2.27), power, MOONLIGHT, 0.014))
    m.solid(-x - 0.28, x + 0.28, 0, 0.16, 0, 2.40)
    return m.piece("window", wide + 0.6, 0.2)


# ---------------------------------------------------------------- on the floors


MADDER, INDIGO, FLAX, OCHRE, RUST, SAGE, SKY = (dyed(WOOL, paint(c)) for c in ("51211d", "1d242f", "9d9077", "7d6441", "6f3727", "565c43", "55656c"))


def _strewn(outline, places, z, standing=False) -> Mesh:
    """A small flat shape at many places (x, y, turn, size). All of its edge can be seen from its middle. It lies on
    a floor, or is upright and looks along y."""
    p = np.vstack([[(0, 0)], np.asarray(outline, dtype=float)])
    x, y, turn, size = np.asarray(places, dtype=float).T[:, :, None]
    c, s, n, count = size * np.cos(turn), size * np.sin(turn), len(p), len(places)
    a, b = x + c * p[:, 0] - s * p[:, 1], y + s * p[:, 0] + c * p[:, 1]
    fan = np.array([(0, k, k % (n - 1) + 1) for k in range(1, n)])
    faces = (fan + n * np.arange(count)[:, None, None]).reshape(-1, 3)
    flat = np.full(a.size, float(z))
    return (np.column_stack([a.ravel(), flat, b.ravel()]), faces[:, ::-1]) if standing else (np.column_stack([a.ravel(), b.ravel(), flat]), faces)


def _ribbon(path, wide, z, closed=False) -> Mesh:
    """A flat band along points on a floor, or many such bands."""
    p = np.asarray(path, dtype=float)
    p = p.reshape(-1, *p.shape[-2:])
    p = np.concatenate([p, p[:, :1]], axis=1) if closed else p
    way = np.gradient(p, axis=1)
    if closed:
        way[:, 0] = way[:, -1] = p[:, 1] - p[:, -2]
    side = np.stack([-way[..., 1], way[..., 0]], axis=2) / np.maximum(np.linalg.norm(way, axis=2, keepdims=True), 1e-9) * wide / 2
    v = np.stack([p - side, p + side], axis=2).reshape(-1, 2)
    a = 2 * (np.arange(p.shape[0])[:, None] * p.shape[1] + np.arange(p.shape[1] - 1)).ravel()
    return np.column_stack([v, np.full(len(v), float(z))]), np.vstack([np.column_stack([a, a + 2, a + 3]), np.column_stack([a, a + 3, a + 1])])


def _petals(count, deep=0.3, fine=4) -> np.ndarray:
    t = np.arange(fine * count) * math.tau / (fine * count)
    return ((1 - deep / 2 + deep / 2 * np.cos(count * t))[:, None]) * np.column_stack([np.cos(t), np.sin(t)])


def _lobes(*edge) -> np.ndarray:
    """An outline that is alike on both sides of x, from its tip back: angles in degrees, and how far it is there."""
    a, far = np.radians([e[0] for e in edge]), np.array([e[1] for e in edge])
    half = np.column_stack([far * np.cos(a), far * np.sin(a)])
    return np.vstack([half, half[-2:0:-1] * (1, -1)])


LOTUS = _lobes((0, 1.0), (16, 0.72), (28, 0.90), (44, 0.60), (62, 0.80), (80, 0.52), (102, 0.62), (128, 0.38), (180, 0.30)) * (1, 0.80)
BLADE = _lobes((0, 0.5), (22, 0.33), (48, 0.24), (90, 0.18), (132, 0.24), (158, 0.33), (180, 0.5))


def rug(wide, long, field=MADDER, border=INDIGO, round_=False) -> Piece:
    """A Persian carpet: many small figures of dyed wool, each a little higher than what it lies on."""
    m, rng = Making(), np.random.default_rng([round(100 * wide), round(100 * long)])
    x, y = wide / 2, long / 2
    big = float(np.clip(min(x, y) / 1.6, 0.42, 1.0))  # the figures of a small one are smaller
    field, border = dyed(WOOL, field), dyed(WOOL, border)
    grounds = [(0.0, border), (0.022, FLAX), (0.029, OCHRE), (0.103, FLAX), (0.110, border), (0.488, FLAX), (0.495, OCHRE), (0.569, FLAX), (0.576, field)]
    height = {inward: 0.0030 + 0.00025 * i for i, (inward, _) in enumerate(grounds)}
    m.add(border, cylinder(x, 0.0015, (0, 0, 0.0015), 120) if round_ else block((x, y, 0.0015), (0, 0, 0.0015)))
    for inward, colour in grounds[1:]:
        a, b = x - big * inward, y - big * inward
        m.add(colour, tiled([disc(0, 0, a, n=120) if round_ else box_of(-a, a, -b, b)], depth=height[inward], lying=True))
        if colour in (field, border):  # the wool was not dyed all at once
            z = -b
            while z < b - 0.005:
                top, shade = min(z + rng.uniform(0.02, 0.17) * (1 + b) / 2, b), rng.choice((0.86, 0.93, 1.07, 1.15))
                t = np.linspace(math.asin(max(z / b, -1.0)), math.asin(min(top / b, 1.0)), 7)
                line = [(a * math.cos(s), a * math.sin(s)) for s in t] + [(-a * math.cos(s), a * math.sin(s)) for s in t[::-1]] if round_ else box_of(-a, a, z, top)
                m.add(replace_shade(colour, float(shade)), tiled([line], depth=height[inward] + 0.00012, lying=True))
                z = top

    def around(inward, step, more=1):
        """Points along a line that far in from the edge, which way it goes there, and how many figures of that length it has room for."""
        a, b = x - big * inward, y - big * inward
        line = _round_rectangle(a, b, a if round_ else 0.12 * big, 30)
        long_ = np.linalg.norm(np.roll(line, -1, axis=0) - line, axis=1).sum()
        count = max(2, 2 * round(long_ / (2 * big * step)))
        p = even(line, long_ / (count * more), True)
        way = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
        return p, np.arctan2(way[:, 1], way[:, 0]), count

    def strew(colour, shape, at, turn, size, up, on=0.576):
        if len(at):
            shape = shape[::2] if shape is not LOTUS and np.max(size) * big < 0.028 else shape  # on tiny ones half of the corners are enough
            m.add(colour, _strewn(shape, np.column_stack([at, np.broadcast_to(turn, len(at)), np.broadcast_to(size * big, len(at))]), height[on] + 0.00025 * up))

    for inward, on in ((0.066, 0.029), (0.532, 0.495)):  # flowers and buds in the two narrow bands
        p, way, _ = around(inward, 0.060)
        for some, dye, heart in ((p[::2], border, FLAX), (p[1::2], RUST, border)):
            strew(dye, _petals(8), some, way[::2], 0.0265, 1, on)
            strew(heart, _petals(5), some, way[::2], 0.0125, 2, on)
        half, turned_ = (p + np.roll(p, -1, axis=0)) / 2, way + 0.9 * np.where(np.arange(len(p)) % 2, 1, -1)
        strew(SAGE, BLADE, half, turned_, 0.052, 1, on)

    more = 16  # two vines in the wide band, which cross each other, with a big flower wherever they are far apart
    p, way, count = around(0.299, 0.27, more)
    left = np.column_stack([-np.sin(way), np.cos(way)])
    wave = 0.118 * big * np.sin(np.arange(len(p)) * math.pi / more)[:, None]
    for s, colour in ((1, SAGE), (-1, OCHRE)):
        m.add(colour, _ribbon(p + s * left * wave, 0.0085 * big, height[0.110] + 0.00025 * (1.5 - 0.3 * s), True))
    cross, open_ = np.arange(count) * more, np.arange(count) * more + more // 2
    side = np.where(np.arange(count) % 2, 1.0, -1.0)
    for size, colour, up in ((0.043, OCHRE, 2), (0.036, RUST, 3), (0.017, FLAX, 4)):
        strew(colour, _petals(8), p[cross], way[cross], size, up, 0.110)
    root = p[open_] - left[open_] * (0.022 * big * side)[:, None]
    for size, colour, up in ((0.104, FLAX, 2), (0.092, RUST, 3), (0.066, OCHRE, 4), (0.044, border, 5), (0.021, FLAX, 6)):
        strew(colour, LOTUS, root, way[open_] + side * ACROSS, size, up, 0.110)
    for shift, far, turn, size, colour in ((3, 1.45, 0.95, 0.072, SAGE), (-3, 1.45, 2.19, 0.072, SAGE), (8, 1.36, 0.0, 0.058, OCHRE), (3, -1.45, -0.95, 0.072, OCHRE), (-3, -1.45, -2.19, 0.072, OCHRE), (8, -1.36, 0.0, 0.058, SAGE)):
        i = (cross + shift) % len(p)
        strew(colour, BLADE, p[i] + left[i] * wave[i % more] * far, way[i] + turn, size, 2, 0.110)
        if shift != 8:
            strew(border, BLADE, p[i] + left[i] * wave[i % more] * far, way[i] + turn, 0.55 * size, 3, 0.110)
    for s in (1, -1):
        strew(SKY, _petals(5), p[cross] + s * left[cross] * 0.120 * big, way[cross], 0.026, 2, 0.110)
        strew(FLAX, _petals(4), p[cross] + s * left[cross] * 0.120 * big, way[cross], 0.011, 3, 0.110)

    # The field: vines from flower to flower, in rings around the middle of a round one, and else in rows
    a, b = x - 0.576 * big, y - 0.576 * big
    r = 0.47 * min(a, b)
    hearts = max(1, 2 * int((b / r - 2.0) / 3.6) + 1) if b > a else 1
    middles = np.column_stack([np.zeros(hearts), 2 * b * ((np.arange(hearts) + 0.5) / hearts - 0.5)])
    if round_:
        rows, columns = 6, 32
        far = np.linspace(1.13 * r, 0.955 * a, rows)[:, None]
        turn = (np.arange(columns) + np.arange(rows)[:, None] % 2 / 2) * math.tau / columns
        nodes, scale = np.stack([far * np.cos(turn), far * np.sin(turn)], axis=2), np.broadcast_to(1.25 * far / a, turn.shape)
        there = np.ones((rows, columns), dtype=bool)
    else:
        dx, dy = (size * max(big, 0.6) for size in (0.150, 0.105))
        rows, columns = 2 * int(0.96 * b / dy) + 1, 2 * int(0.96 * a / dx) + 1
        i, j = np.arange(columns) - columns // 2, np.arange(rows)[:, None] - rows // 2
        nodes = np.stack(np.broadcast_arrays((i + np.abs(j) % 2 / 2) * dx, j * dy), axis=2).astype(float)
        turn, scale = np.full((rows, columns), ACROSS), np.full((rows, columns), max(big, 0.6) / big)
        there = (np.abs(nodes[..., 0]) < 0.97 * a) & (np.linalg.norm(nodes[:, :, None] - middles, axis=3).min(axis=2) > 1.10 * r)
    j, i = (k.ravel() for k in np.mgrid[: rows - 1, :columns])
    odd = (j if round_ else np.abs(j - rows // 2)) % 2
    t = np.linspace(0, 1, 9)
    for s, colour in ((-1, SAGE), (1, OCHRE)):
        k = i + odd + (s - 1) // 2
        good = (there[j, i] & there[j + 1, k % columns]) & (round_ | ((k >= 0) & (k < columns)))
        start, step = nodes[j, i][good], (nodes[j + 1, k % columns] - nodes[j, i])[good]
        beside = np.column_stack([-step[:, 1], step[:, 0]])
        line = start[:, None] + step[:, None] * t[:, None] + s * 0.17 * beside[:, None] * np.sin(math.tau * t)[:, None]
        m.add(colour, _ribbon(line, 0.0036 * max(big, 0.6), height[0.576] + 0.00025 * (1.3 + 0.2 * s)))
        size = 0.046 * scale[j, i][good]
        for at, bend in ((2, 0.75), (5, -0.75)):
            along = line[:, at + 1] - line[:, at - 1]
            way = np.arctan2(along[:, 1], along[:, 0]) - s * bend
            strew(SAGE if at == 5 else colour, BLADE, line[:, at] + 0.46 * big * size[:, None] * np.column_stack([np.cos(way), np.sin(way)]), way, size, 2)
    kind = (np.arange(columns) + 2 * np.arange(rows)[:, None]) % 4
    for k, dyes in enumerate(((FLAX, RUST, OCHRE), (OCHRE, border, FLAX), (SKY, FLAX, RUST), (RUST, FLAX, border))):
        some = there & (kind == k)
        for size, colour, shape, up in zip((0.034, 0.022, 0.010), dyes, (_petals(8), _petals(8), _petals(5)), (3, 4, 5)):
            strew(colour, shape, nodes[some], turn[some], size * scale[some] * (1.12 if k in (0, 3) else 0.86), up)

    # A star in its middle, with a wreath
    for far, colour, shape, up in ((1.0, FLAX, _petals(16, 0.15, 8), 1), (0.972, border, _petals(16, 0.15, 8), 2), (0.60, OCHRE, _petals(8, 0.26, 8), 3), (0.578, field, _petals(8, 0.26, 8), 4), (0.20, FLAX, _petals(8, 0.34, 6), 5), (0.175, border, _petals(8, 0.34, 6), 6), (0.075, OCHRE, _petals(8), 7)):
        strew(colour, shape, middles, 0.0, far * r / big, up)
    turns = np.arange(16) * math.tau / 16
    circle = np.column_stack([np.cos(turns), np.sin(turns)])
    fine = np.arange(192) * math.tau / 192
    wreath = (0.765 + 0.050 * np.cos(16 * fine))[:, None] * np.column_stack([np.cos(fine), np.sin(fine)])
    m.add(SAGE, _ribbon(middles[:, None] + r * wreath, 0.0055 * big, height[0.576] + 0.00025 * 2.5, True))
    for far, every, off, shape, turned_, sizes in (
        (0.765, slice(None, None, 2), 0.0, LOTUS, 0.0, ((0.120, FLAX, 3), (0.100, RUST, 4), (0.060, OCHRE, 5))),
        (0.755, slice(1, None, 2), 0.0, _petals(8), 0.0, ((0.066, SKY, 3), (0.044, FLAX, 4), (0.020, RUST, 5))),
        (0.700, slice(None), 0.098, BLADE, 1.0, ((0.085, SAGE, 3),)), (0.840, slice(None), 0.098, BLADE, 0.6, ((0.085, OCHRE, 3),)), (0.905, slice(None), 0.0, _petals(5), 0.0, ((0.026, OCHRE, 3),)),
        (0.400, slice(None, None, 2), 0.0, _petals(8), 0.0, ((0.062, OCHRE, 5), (0.044, border, 6), (0.020, FLAX, 7))), (0.330, slice(1, None, 2), 0.0, BLADE, 0.0, ((0.150, SAGE, 5),)), (0.480, slice(1, None, 2), 0.0, _petals(5), 0.0, ((0.036, FLAX, 5),)),
    ):
        way = turns[every] + off
        places = (middles[:, None] + far * r * np.column_stack([np.cos(way), np.sin(way)])).reshape(-1, 2)
        for size, colour, up in sizes:
            strew(colour, shape, places, np.tile(way + turned_, hearts), size * r / big, up)

    turns = even([(0.0,), (math.tau,)], 0.011 / x)[:, 0]  # threads at its ends
    across = np.arange(-x + 0.006, x, 0.011)
    ends = [np.column_stack([x * np.cos(turns), x * np.sin(turns), turns])] if round_ else [np.column_stack([across, np.full(len(across), s * y), np.full(len(across), s * ACROSS)]) for s in (1, -1)]
    ends = np.concatenate(ends)
    ends = np.column_stack([ends[:, :2], ends[:, 2] + rng.uniform(-0.25, 0.25, len(ends)), rng.uniform(0.7, 1.1, len(ends))])
    m.add(FLAX, _strewn([(-0.004, -0.0028), (0.040, -0.0022), (0.040, 0.0022), (-0.004, 0.0028)], ends, 0.0022))
    return m.piece("carpet", wide, long)


def runner(long, wide=1.10, field=BURGUNDY, edge=INDIGO) -> Piece:
    """A narrow carpet along y."""
    return rug(wide, long, field, edge)


# ---------------------------------------------------------------- the entrance hall


NOSING = [(0.0, -0.052), (0.005, -0.050), (0.012, -0.041), (0.015, -0.033), (0.022, -0.031), (0.028, -0.026), (0.031, -0.018), (0.031, -0.011), (0.028, -0.004), (0.022, -0.0005), (0.012, 0.0)]  # the edge of a step
HANDRAIL = [(-0.022, -0.034), (0.022, -0.034), (0.025, -0.022), (0.019, -0.014), (0.022, -0.005), (0.031, 0.005), (0.032, 0.016), (0.026, 0.026), (0.012, 0.031), (-0.012, 0.031), (-0.026, 0.026), (-0.032, 0.016), (-0.031, 0.005), (-0.022, -0.005), (-0.019, -0.014), (-0.025, -0.022)]
BALUSTER = [(0.0120, 0.098), (0.0170, 0.103), (0.0170, 0.111), (0.0110, 0.118), (0.0100, 0.127), (0.0145, 0.142), (0.0200, 0.175), (0.0195, 0.205), (0.0130, 0.258), (0.0095, 0.300), (0.0095, 0.308), (0.0138, 0.313), (0.0138, 0.322), (0.0098, 0.328), (0.0120, 0.350), (0.0142, 0.420), (0.0120, 0.620)]
STAIR_CLOTH, STRIPE = real("Carpet012", "4b1b20", rough=0.95, wide=0.7), real("Carpet012", "7a6238", rough=0.95, wide=0.7)
BRICKS = [real("rock_surface", c, rough=0.95, wide=0.7, lay="grain") for c in ("6b4c3f", "5f4336", "755747", "513a31")]


def _sloping_field(path, y) -> Mesh:
    """A raised field with any number of straight sides, on something that looks along y."""
    v, f = edging(path, RAISED, closed=True)
    inner = v[: len(path) * len(RAISED)].reshape(len(path), len(RAISED), 3)[:, -1]
    return join(moved((v, f), (0, y, 0)), tiled([inner[:, [0, 2]]], depth=y + RAISED[-1][1]))


def _candelabrum(m: Making, at, high: float) -> None:
    """A brass one with two arms. Its candles burn."""
    model = placed(scan("brass_candleholders", (None, None, high), only="brass_candleholder_02", back=False), at)
    m.model([part for part in model if "flame" not in part.colour.stuff])
    tips = [mesh[0] for mesh, colour in model if "flame" in colour.stuff] or [np.array([(*at[:2], at[2] + high)])]
    v = np.concatenate(tips)
    for k in np.unique(np.round(v[:, 0] / 0.05)):
        tip = v[np.round(v[:, 0] / 0.05) == k]
        m.model(candle_flame(), (*tip[:, :2].mean(axis=0), tip[:, 2].min() + 0.002), float(k))


def staircase() -> Piece:
    """It climbs towards +x along a wall, to a door that was bricked up."""
    m, rng = Making(), np.random.default_rng(3)
    wide, run, rise, x0, end = 1.35, 0.23, 0.17, -1.00, 1.06
    slope, y, landing = rise / run, 1.30, 6 * rise + 0.84
    rail = np.linspace(x0 - 0.05, end, 36)
    rail = np.column_stack([rail, -0.03 * np.logaddexp(-(rise + 0.78 + 0.725 * (rail - x0 + 0.05)) / 0.03, -landing / 0.03)])  # it runs out level above
    m.add(OAK_BLACK, swept([[(x, y + across, z + 1.1 * up) for across, up in HANDRAIL] for x, z in rail]), cap=False)
    bracket = [(0.014, 0.0), (0.030, -0.052), (0.044, -0.088), (0.064, -0.098), (0.084, -0.086), (0.104, -0.054), (0.146, -0.030), (0.200, -0.018), (0.200, 0.0)]

    def cloth(up: float) -> np.ndarray:
        """How the carpet goes over the steps, when it is so thick."""
        line = []
        for i in range(6):
            a, h = x0 + run * i, rise * (i + 1)
            line += [(a - up, h - rise + 0.016), (a - up, h - 0.066), (a - 0.013 - 0.5 * up, h - 0.050), (a - 0.030 - 0.6 * up, h - 0.034), (a - 0.031 - up, h - 0.017), (a - 0.030 - 0.5 * up, h + 0.001), (a - 0.018, h + up), (a + 0.012, h + up), (a + run - 0.034, h + up), (a + run - 0.013, h + up + 0.0015)]
        return np.array([*line[:-2], (end, 6 * rise + up)])

    for i in range(6):
        a, b, h = x0 + run * i, x0 + run * (i + 1) if i < 5 else end, rise * (i + 1)
        m.box(OAK, a, b, 0, wide, 0, h - 0.046)
        m.add(OAK_LIT, cased(a, b, 0, wide, [(out, h + up) for out, up in NOSING]), moved(upright(bracket, 0.005), (a, wide + 0.005, h - 0.050)))
        m.add(AGED, pipe([(a - 0.014, 0.170, h - rise + 0.017), (a - 0.014, 1.110, h - rise + 0.017)], 0.0055, 0, 14), *(ellipsoid((0.0095, 0.012, 0.0095), (a - 0.014, at, h - rise + 0.017), 8, 14) for at in (0.166, 1.114)))
        m.solid(a, b, 0, wide, 0, h)
        for x in (a + 0.055, a + 0.17) if i < 5 else np.arange(a + 0.055, end - 0.02, 0.115):
            long = float(np.interp(x, *rail.T)) - 0.030 - h
            m.add(OAK_BLACK, moved(join(board(-0.017, 0.017, -0.017, 0.017, 0, 0.100), lathe([*BALUSTER, (0.0092, long - 0.075), (0.0092, long - 0.066), (0.0135, long - 0.061), (0.0135, long - 0.052), (0.0100, long - 0.046), (0.0115, long)], 24)), (x, y, h)))
        m.solid(a, b, 1.27, 1.33, h, h + 0.84)
    for y0, y1, up, colour in ((0.22, 1.06, 0.007, STAIR_CLOTH), *((*sorted((0.64 + s * p, 0.64 + s * q)), 0.0078, STRIPE) for s in (1, -1) for p, q in ((0.372, 0.386), (0.352, 0.357)))):
        line, across = cloth(up), np.linspace(y0, y1, 9)
        grid = np.stack([np.broadcast_to(line[:, :1], (len(line), 9)), np.broadcast_to(across, (len(line), 9)), np.broadcast_to(line[:, 1:], (len(line), 9))], axis=2)
        m.model([spread(grid, colour)])
    for at, ends in ((1.06, (0.007, 0.0)), (0.22, (0.0, 0.007))):  # its cut edges
        m.model([spread(np.stack([np.column_stack([line[:, 0], np.full(len(line), at), line[:, 1]]) for line in map(cloth, ends)], axis=1), STAIR_CLOTH)])
    top = lambda x: min(slope * (x - x0) - 0.145, 0.80)  # noqa: E731  of the fields below the steps
    level = x0 + 0.945 / slope
    m.add(OAK_LIT, _sloping_field([(x0 + 0.225 / slope, 0.08), (-0.16, 0.08), (-0.16, top(-0.16))], wide), _sloping_field([(-0.08, 0.08), (0.46, 0.08), (0.46, 0.80), (level, 0.80), (-0.08, top(-0.08))], wide), _sloping_field(box_of(0.54, 0.98, 0.08, 0.80), wide))
    m.add(OAK_LIT, moved(edging([(x0 + 0.145 / slope, 0.02), (level - 0.02, 0.828), (end, 0.828)], np.multiply(FILLET, 1.5)), (0, wide, 0)), board(x0 + 0.14, end, wide, wide + 0.009, 0, 0.050))
    a, b = x0 - 0.115, x0 - 0.005  # the post at its foot
    m.add(OAK, cased(a, b, 1.245, 1.355, [(0.012, 0), (0.012, 0.100), (0.010, 0.108), (0.004, 0.114), (0, 0.122), (0, 1.030), (0.006, 1.034), (0.012, 1.044), (0.014, 1.052), (0.026, 1.060), (0.030, 1.068), (0.030, 1.078), (0.022, 1.087), (0.010, 1.090)], True))
    m.add(OAK_LIT, *(moved(framed(RAISED, -0.043, 0.043, 0.155, 0.985, 0.0548), (x0 - 0.06, y, 0), k * ACROSS) for k in range(4)))
    m.solid(a, b, 1.245, 1.355, 0, 1.06)
    _candelabrum(m, (x0 - 0.06, y, 1.0895), 0.38)
    m.glows.append(shine((x0 - 0.06, y, 1.53), 210.0, CANDLE, 0.016))
    door = Making()
    for mesh in brickwork(-0.37, 0.37, 1.02, 2.32, 5):
        door.add(BRICKS[rng.integers(4)], moved(mesh, (0, 0.017, 0)), cap=False)
    door.add(LIME, tiled([box_of(-0.37, 0.37, 1.02, 2.32)], depth=0.0115))
    door.add(OAK_LIT, edging([(-0.37, 1.02), (-0.37, 2.32), (0.37, 2.32), (0.37, 1.02)], [(0.0, 0.0), (0.0, 0.020), (0.006, 0.026), (0.013, 0.024), (0.019, 0.030), (0.060, 0.034), (0.066, 0.041), (0.078, 0.047), (0.090, 0.045), (0.092, 0.0)]), cased(-0.46, 0.46, 0, 0.040, cornice(2.412, 2.490, 0.042)))
    m.put(door, (end, 0.66, 0), ACROSS)
    return m.piece("stairs that lead nowhere", 2.1, 1.4)


def _acanthus(high: float, wide: float, over: float) -> Mesh:
    """A carved leaf that stands on z = 0 before something round, looks along y and bends over at its tip."""
    t, s = np.linspace(0, 1, 17), np.linspace(-1, 1, 9)
    way = 0.06 + over * np.clip((t - 0.50) / 0.50, 0, 1) ** 1.4  # how far it has turned over, and so where its middle goes
    out, up = (np.cumsum(f(way)) * 1.15 * high / len(t) for f in (np.sin, np.cos))
    broad = wide / 2 * (0.70 + 0.42 * np.sin(math.pi * np.clip(1.1 * t, 0, 1))) * (1 + 0.13 * np.cos(math.tau * 4 * t)) * np.sqrt(np.clip(1.03 - t**5, 0, 1))
    x = broad[:, None] * s
    lift = 0.0045 * np.exp(-((s / 0.16) ** 2)) + 0.0035 * np.cos(math.tau * 4 * t[:, None] - 5 * np.abs(s)) * np.abs(s) - 5.0 * x**2
    return sheet(np.stack([x, out[:, None] + lift * np.cos(way)[:, None], up[:, None] - lift * np.sin(way)[:, None]], axis=2)[:, ::-1], 0.005)


def column() -> Piece:
    """A fluted pillar of oak on a panelled foot, with a gilded capital."""
    m = Making()
    m.add(OAK, cased(-0.118, 0.118, -0.118, 0.118, [(0.012, 0), (0.012, 0.085), (0.009, 0.094), (0.003, 0.100), (0.003, 0.108), (0, 0.112), (0, 0.760), (0.003, 0.765), (0.006, 0.775), (0.012, 0.785), (0.014, 0.795), (0.014, 0.812), (0.006, 0.820), (-0.004, 0.824)], True))
    m.add(OAK_LIT, *(moved(framed(RAISED, -0.090, 0.090, 0.148, 0.728, 0.1175), yaw=k * ACROSS) for k in range(4)))
    shaft = [(r, z) for r, z in zip(np.interp(np.linspace(0, 1, 12), (0, 0.35, 1), (0.1005, 0.0995, 0.090)), np.r_[0.925, 0.945, 0.965, np.linspace(1.05, 2.02, 6), 2.10, 2.12, 2.14])]
    line = [(0.112, 0.820), (0.123, 0.825), (0.127, 0.837), (0.123, 0.849), (0.113, 0.854), (0.108, 0.861), (0.107, 0.871), (0.111, 0.878), (0.117, 0.883), (0.118, 0.891), (0.113, 0.899), (0.104, 0.904), *shaft, (0.0900, 2.158), (0.0975, 2.163), (0.1005, 2.171), (0.0975, 2.179), (0.0900, 2.184), (0.0880, 2.20), (0.0890, 2.30), (0.0980, 2.38), (0.1160, 2.43)]
    hollows = lambda a, r, z: -0.0085 * np.sqrt(np.clip(1 - (((20 * a / math.tau) % 1 - 0.5) / 0.40) ** 2, 0, 1)) * np.clip(np.minimum(z - 0.930, 2.135 - z) / 0.030, 0, 1) ** 0.5  # noqa: E731
    shaft, colour = spun(line, OAK, 160, hollows)
    m.add(colour, shaft, cap=False)
    for count, start, z, r, leaf in ((8, 0.0, 2.186, 0.090, _acanthus(0.135, 0.076, 2.3)), (8, math.pi / 8, 2.250, 0.088, _acanthus(0.190, 0.080, 2.0))):
        for a in start + np.arange(count) * math.tau / count:
            m.add(GILT, moved(leaf, (-r * math.sin(a), r * math.cos(a), z), a), cap=False)
    m.add(OAK, cased(-0.118, 0.118, -0.118, 0.118, [(-0.004, 2.425), (0.006, 2.429), (0.014, 2.438), (0.014, 2.450), (0.004, 2.456), (0.004, 2.560), (0.008, 2.566), (0.016, 2.578), (0.018, 2.590), (0.018, 2.602)], True))
    m.solid(-0.13, 0.13, -0.13, 0.13, 0, 2.60)
    return m.piece("column", 0.26, 0.26)


def bear_butler() -> Piece:
    """A stuffed bear that holds a tray for letters."""
    m = Making()
    m.add(MAHOGANY, cased(-0.31, 0.31, 0.0, 0.62, [(0.0, 0.0), (0.0, 0.028), (-0.005, 0.034), (-0.007, 0.042), (-0.013, 0.048), (-0.018, 0.055)], True))
    m.model(list(manor_beasts.bear()))
    plush, ribbon = real("velour_velvet", "19181a", rough=0.85), real("crepe_satin", "4f191f", rough=0.55, wide=0.3)
    v, f = lathe([(0.064, -0.002), (0.100, -0.001), (0.121, 0.004), (0.1245, 0.0065), (0.1225, 0.0085), (0.100, 0.0035), (0.084, 0.004), (0.0785, 0.009), (0.0765, 0.030), (0.0765, 0.070), (0.080, 0.110), (0.084, 0.128), (0.0825, 0.1325), (0.078, 0.1335), (0.040, 0.1325), (0, 0.1322)], 72)
    hat = (v * (0.94, 1.06, 1) + np.outer(1.5 * v[:, 0] ** 2 * (np.hypot(v[:, 0], v[:, 1]) > 0.085), (0, 0, 1)), f), scaled(lathe([(0.0780, 0.008), (0.0800, 0.010), (0.0792, 0.032), (0.0768, 0.034)], 72), (0.94, 1.06, 1))
    for mesh, colour in zip(hat, (plush, ribbon)):
        m.add(colour, moved(mesh, (0.004, 0.298, 1.684), 0.1, 0.07, 0.05), cap=False)
    u, w = np.meshgrid(np.linspace(0, 1, 12), np.linspace(-1, 1, 15))
    for s in (1, -1):
        for way in (1, -1):
            bow = np.stack([s * (0.008 + 0.070 * u), way * (0.003 + 0.014 * np.sin(math.pi * np.clip(1.05 * u, 0, 1)) * (1 - 0.5 * w**2)) + 0.0035 * np.cos(3 * math.pi * w) * (1 - u), w * (0.013 + 0.029 * u**0.8)], axis=2)
            m.add(ribbon, moved(sheet(bow[:, :: s], 0.0022), (0, 0.418, 1.346), 0, -s * 0.05, 0.12), cap=False)
    m.add(ribbon, moved(rounded_block((0.0125, 0.011, 0.0140), 0.006), (0, 0.420, 1.346)), moved(lathe([(0.138, -0.011), (0.1415, -0.009), (0.1415, 0.009), (0.138, 0.011)], 60), (0, 0.272, 1.362), 0, 0, -0.16))
    tray = [(0.0, 0.0), (0.180, 0.0), (0.192, 0.0015), (0.206, 0.010), (0.214, 0.0125), (0.2155, 0.0140), (0.2140, 0.0150), (0.205, 0.0128), (0.191, 0.0055), (0.182, 0.0050), (0.0, 0.0050)]
    m.add(PEWTER, moved(lathe(tray, 96), (0, 0.690, 0.920)))
    m.spots.append(Spot((0, 0.700, 0.9255), "tiny"))
    m.solid(-0.31, 0.31, 0, 0.60, 0, 0.055)
    m.solid(-0.25, 0.25, 0.06, 0.46, 0.055, 1.30)
    m.solid(-0.13, 0.13, 0.18, 0.54, 1.30, 1.80)
    for s in (1, -1):
        m.solid(min(s * 0.17, s * 0.36), max(s * 0.17, s * 0.36), 0.20, 0.68, 0.83, 1.20)
    m.solids.append(Box((0.150, 0.150, 0.004), (0, 0.690, 0.9215)))
    m.solids.append(Box((0.150, 0.150, 0.004), (0, 0.690, 0.9215), math.pi / 4))
    return m.piece("bear with a tray", 0.72, 0.90)


def hall_table(wide=1.15) -> Piece:
    """A slab of white marble on a carved console."""
    m = Making()
    x, d, h = wide / 2, 0.40, 0.80
    m.model(scan("ClassicConsole_01", (wide - 0.012, d - 0.006, h - 0.022)))
    m.add(STATUARY, cased(-x, x, 0, d, [(-0.008, h - 0.028), (-0.002, h - 0.025), (0.0, h - 0.019), (0.0, h - 0.007), (-0.002, h - 0.002), (-0.005, h)]))
    m.solid(-x, x, 0, d, h - 0.030, h)
    m.solid(-x + 0.04, x - 0.04, 0.02, d - 0.03, h - 0.12, h - 0.030)
    for s in (1, -1):
        for y in (0.055, d - 0.070):
            m.solid(s * (x - 0.078) - 0.030, s * (x - 0.078) + 0.030, y - 0.030, y + 0.030, 0, h - 0.12)
    m.spots += [Spot((-0.26, d - 0.17, h), "medium"), Spot((0.26, d - 0.17, h), "small")]
    return m.piece("hall table", wide, d)


LODEN, MELTON = real("wool_boucle", "2b2f22", rough=0.95, wide=0.30), real("wool_boucle", "232226", rough=0.95, wide=0.30)  # wool for coats
SILK = [real("crepe_satin", c, rough=0.62, wide=0.4) for c in ("17171a", "3a1a1e", "1f2b24")]  # of umbrellas


def _overcoat(cloth: Paint, seed: int, long=1.0) -> Model:
    """An old coat that hangs from a hook at the origin by the loop in its collar, before a wall behind it. Its shoulders are
    slack and its sleeves empty."""
    high = np.array([-long, -0.72 * long, -0.44, -0.25, -0.155, -0.100, -0.050, -0.018])  # from its hem to its collar
    z, a = np.linspace(high[0], high[-1], 48)[:, None], np.arange(97) * math.tau / 96
    w, d = np.interp(z, high, (0.200, 0.180, 0.162, 0.158, 0.142, 0.114, 0.084, 0.066)), np.interp(z, high, (0.066, 0.062, 0.060, 0.058, 0.052, 0.046, 0.042, 0.038))
    dip = lambda b: 0.17 * np.clip(np.sin(b), 0, 1) ** 3  # noqa: E731  its neck is open in front
    t, c, s = (z - z[0]) / long, np.cos(a), np.sin(a)
    p = np.stack(np.broadcast_arrays(np.sign(c) * np.abs(c) ** 0.8 * w, np.sign(s) * np.abs(s) ** 0.8 * d, z), axis=2)
    q = p.reshape(-1, 3) + (3.0 * seed, 0, 0)
    still = 1 - 0.65 * np.clip((t - 0.55) / 0.25, 0, 1)  # its front is stiff
    out = (0.011 * humps(q * (1, 1, 0.45), 0.14, seed) - 0.013 * creases(q * (1, 1.2, 0.5), 0.15, seed + 5, 0.22)).reshape(len(z), -1) * still
    out = out + 0.015 * (1 - t) * np.cos(5 * a + seed + 1.8 * z) + 0.0045 * ((p[..., 0] < 0.022) & (s > 0))  # one side of it lies over the other
    n = np.stack(np.broadcast_arrays(c / w, s / d, 0 * z), axis=2)
    n = n / np.linalg.norm(n, axis=2, keepdims=True)
    p = p + n * out[..., None]
    p[..., 1] = np.maximum(p[..., 1] + 0.074, 0.004)
    before = lambda x, z_: float(np.interp(x, *(p[np.argmin(np.abs(z[:, 0] - z_)), 48:0:-1, k] for k in (0, 1))))  # noqa: E731  how far its front is from the wall
    front = {(side, h): max(before(side * x, h), 0.05) for side in (1, -1) for h, x in ((-0.350, 0.01), (-0.300, 0.04), (-0.240, 0.06), (-0.180, 0.07), (-0.150, 0.08), (-0.146, 0.07), (-0.100, 0.06), (-0.070, 0.06))}
    p[..., 2] -= np.clip((z + 0.30) / 0.282, 0, 1) ** 1.2 * dip(a)
    found = [small_goods.skin(p[:, :-1], cloth), small_goods.skin((p - 0.004 * n)[-22:, -2::-1], SILK[1])]
    for side in (1, -1):  # lapels, sleeves with their cuffs
        rows = [[(side * (0.005 + 0.175 * (h + 0.350) + across * wide), front[side, h] + 0.005 + 0.007 * across * (1 - across) + 0.004 * (across > 0), h) for across in (0.0, 0.25, 0.5, 0.75, 1.0)][::side] for h, wide in ((-0.350, 0.006), (-0.300, 0.034), (-0.240, 0.056), (-0.180, 0.070), (-0.150, 0.074), (-0.146, 0.044), (-0.100, 0.034), (-0.070, 0.022))]
        found.append(Part(sheet(np.array(rows)[::-1], 0.0035), cloth))
        line = curve([(side * 0.086, 0.072, -0.128), (side * 0.146, 0.078, -0.200), (side * 0.182, 0.090, -0.36), (side * 0.196, 0.104, -0.56), (side * 0.200, 0.112, -0.735)], 30)
        v, f = tube(line, np.interp(np.linspace(0, 1, 30), (0, 0.18, 0.6, 1), (0.026, 0.045, 0.047, 0.045)), 26)
        q = v + (5.0 * seed + side, 0, 0)
        found.append(Part((v + outward(v, f) * (0.005 * humps(q * (1, 1, 1.3), 0.07, seed) - 0.010 * creases(q * (0.6, 0.6, 1.5), 0.08, seed + 7, 0.22))[:, None], f), cloth))
        found.append(Part(moved(cylinder(0.039, 0.002, sides=22), line[-1] - (0, 0, 0.002)), BLACK))
    neck, b = [(1.46, -0.066), (1.52, -0.068), (1.49, -0.052), (1.36, -0.018), (1.19, 0.010), (1.08, 0.018), (1.00, 0.011), (0.97, -0.012), (0.95, -0.050)], np.radians(np.linspace(124, 416, 60))
    fall = np.clip(np.sin(b), 0, 1) ** 2  # the points of its collar
    found.append(small_goods.skin([np.column_stack([0.066 * r * np.cos(b), 0.074 + 0.038 * r * np.sin(b) + 0.004 * (r > 1.1), h - dip(b) + 0.003 * np.cos(2 * b + seed) - 0.030 * fall * (r > 1.3)]) for r, h in neck], cloth, around=False))
    button = turned([(0, 0), (0.0105, 0), (0.0115, 0.0016), (0.0100, 0.0030), (0.0070, 0.0022), (0, 0.0022)], 20)
    found.append(Part(join(*(put(button, (-0.036, before(-0.036, h) + 0.0035, h), (0, 1, 0)) for h in np.arange(-0.385, -0.75, -0.115))), OAK_BLACK))
    return found


def hall_stand() -> Piece:
    """Where the coats of guests still hang."""
    m = Making()
    m.box(OAK, -0.57, 0.57, 0, 0.022, 0.40, 2.02)
    m.panelled(OAK, -0.57, 0.57, 0.026, 0.475, 1.235, 0.36, 0.060)
    m.panelled(OAK, -0.57, 0.57, 0.026, 1.800, 2.020, 0.36, 0.045)
    for x0, x1 in ((-0.57, -0.24), (0.24, 0.57)):
        m.panelled(OAK, x0, x1, 0.026, 1.235, 1.800, 0.30, 0.050)
    frame = Making()
    outline = _frame(frame, 0.30, 0.42, 1.525, True, 0.062, OAK_BLACK)
    frame.add(MIRROR, tiled([outline], depth=0.004))
    m.put(frame, (0, 0.024, 0))
    for s in (1, -1):
        m.box(OAK_BLACK, *sorted((s * 0.600, s * 0.566)), 0, 0.058, 0, 2.02)
    m.add(OAK_BLACK, cased(-0.585, 0.585, 0, 0.055, cornice(2.020, 2.100, 0.030)))
    x = np.linspace(-0.44, 0.44, 41)
    top = 0.018 + 0.135 * np.cos(math.pi * x / 0.88) ** 2
    m.add(OAK, moved(_sawn_out(x, 0, top, 0.018, 0.042), (0, 0, 2.098)))
    m.add(OAK_BLACK, moved(edging(np.column_stack([x, top]), [(-0.012, 0.0), (-0.012, 0.006), (-0.004, 0.012), (0.004, 0.012), (0.007, 0.006), (0.007, 0.0)]), (0, 0.042, 2.098)), moved(foliage(0.46, 0.085, 0.010), (0, 0.042, 2.106)))
    m.box(OAK, -0.55, 0.55, 0, 0.420, 0.080, 0.450)
    m.panelled(OAK, -0.55, 0.55, 0.422, 0.085, 0.450, 0.36, 0.055)
    m.add(OAK_BLACK, plinth(-0.55, 0.55, 0.434, 0.085), moved(moulded(1.14, 0.445, 0.475, 0.026)))
    hook = join(tube(curve([(0, 0.000, 0.004), (0, 0.030, -0.010), (0, 0.062, -0.008), (0, 0.086, 0.018), (0, 0.092, 0.046)], 14), np.linspace(0.0062, 0.0046, 14), 12), tube(curve([(0, 0.000, -0.026), (0, 0.020, -0.042), (0, 0.040, -0.038), (0, 0.048, -0.018)], 10), 0.0045, 12), ellipsoid((0.0095, 0.0095, 0.0095), (0, 0.092, 0.052), 10, 14), ellipsoid((0.0075, 0.0075, 0.0075), (0, 0.049, -0.014), 10, 14), moved(upright(disc(0, -0.010, 0.013, 0.036, 24), 0.0018), (0, 0.0018, 0)))
    for x in (-0.50, -0.375, -0.25, 0.25, 0.365, 0.50):
        m.add(AGED, moved(hook, (x, 0.038, 1.655)))
    m.model(_overcoat(LODEN, 1, 0.94), (-0.375, 0.036, 1.690), 0.05)
    m.model(_overcoat(MELTON, 4, 1.06), (0.365, 0.036, 1.690), -0.04)
    m.model(placed(scan("fishermans_hat", (0.30, None, 0.125), back=False, tint="2a2624"), (0, 0, 0), 0.4, 0, -0.30), (0.365, 0.155, 1.690))
    m.solid(-0.57, 0.57, 0, 0.445, 0, 0.475)
    m.solid(-0.60, 0.60, 0, 0.17, 0.475, 2.10)
    return m.piece("hall stand", 1.2, 0.45)


def _umbrella(silk: Paint, seed: int) -> Model:
    """A rolled one that stands on its tip, with its ribs in it and a crook for a handle."""
    z, a = np.linspace(0.055, 0.600, 30)[:, None], np.arange(64)[None] * math.tau / 64
    r = np.interp(z, (0.055, 0.10, 0.45, 0.555, 0.600), (0.008, 0.013, 0.029, 0.034, 0.031))
    turn = a + 2.6 * z + 0.15 * np.sin(3 * a + seed)
    r = r * (1 + 0.17 * np.abs(np.sin(4 * turn)) ** 0.7 - 0.08) + 0.0012 * humps(np.stack(np.broadcast_arrays(np.cos(a), np.sin(a), 8 * z), axis=2).reshape(-1, 3), 0.8, seed).reshape(30, -1)
    z = z + (z > 0.55) * 0.010 * np.cos(8 * turn)  # the points of its cloth
    ribs = [tube([(0.034 * math.cos(b), 0.034 * math.sin(b), 0.585), (0.028 * math.cos(b), 0.028 * math.sin(b), 0.615)], 0.0014, 6) for b in np.arange(8) * math.tau / 8]
    crook = [(0, 0, 0.58), (0, 0, 0.70), (0, 0, 0.795), (0.006, 0, 0.822), (0.026, 0, 0.840), (0.050, 0, 0.838), (0.068, 0, 0.820), (0.072, 0, 0.795), (0.070, 0, 0.782)]
    band = lathe([(0.0325, 0.440), (0.0345, 0.442), (0.0350, 0.456), (0.0330, 0.458)], 32)
    return [small_goods.skin(small_goods.polar(r, a, z), silk), Part(tube(curve(crook, 40), 0.0082, 14), OAK_BLACK if seed % 2 else MAHOGANY), Part(join(*ribs, lathe([(0, 0), (0.0042, 0.001), (0.0052, 0.030), (0.0070, 0.060), (0.0060, 0.070)], 16), lathe([(0.0092, 0.690), (0.0102, 0.694), (0.0102, 0.712), (0.0092, 0.716)], 20)), AGED), Part(band, silk)]


def umbrella_stand() -> Piece:
    """Of beaten brass, with what guests forgot in the rain."""
    m = Making()
    ribbed = lambda a, r, z: 0.0022 * np.cos(24 * a) * np.exp(-(((z - 0.235) / 0.120) ** 6)) + 0.0010 * humps(np.stack(np.broadcast_arrays(0.12 * np.cos(a), 0.12 * np.sin(a), z), axis=2).reshape(-1, 3), 0.05, 3).reshape(np.broadcast(a, z).shape)  # noqa: E731
    line = [(0.0, 0.0), (0.112, 0.0), (0.118, 0.004), (0.119, 0.016), (0.113, 0.024), (0.109, 0.040), (0.108, 0.060), (0.110, 0.066), (0.110, 0.074), (0.107, 0.080), *((0.107 + 0.004 * k / 14, 0.095 + 0.020 * k) for k in range(15)), (0.111, 0.392), (0.114, 0.398), (0.114, 0.406), (0.111, 0.412), (0.111, 0.440), (0.116, 0.452), (0.121, 0.456), (0.121, 0.462), (0.116, 0.464), (0.109, 0.452), (0.104, 0.400), (0.101, 0.020), (0.0, 0.016)]
    m.model([spun(line, AGED, 144, ribbed)])
    for seed, (turn, lean) in enumerate(((0.3, 0.115), (2.5, 0.100), (4.3, 0.125))):
        m.model(placed(_umbrella(SILK[seed], seed), (-0.050 * math.cos(turn) + 0.030 * math.cos(turn + 1.6), -0.050 * math.sin(turn) + 0.030 * math.sin(turn + 1.6), 0.022), turn, lean))
    m.solid(-0.12, 0.12, -0.12, 0.12, 0, 0.70)
    return m.piece("umbrellas", 0.25, 0.25)


# ---------------------------------------------------------------- the dining room


def _napped(mesh: Mesh, cloth: Paint, seed: int, wide=0.15) -> Model:
    """Velvet that shines more here and less there, as its nap lies this way or that way."""
    rest, found = mesh if isinstance(mesh, Skin) else small_goods.as_skin(mesh), []
    for shade, up_to in zip(np.linspace(0.90, 1.12, 7), (-0.45, -0.27, -0.09, 0.09, 0.27, 0.45, 9.0)):
        part, rest = parted(rest, humps(rest[0], wide, seed, 2) - up_to)
        colour = replace_shade(cloth, float(shade))
        if part is not None:
            found += [Part(part, colour)] if isinstance(mesh, Skin) else small_goods.laid(part, colour)
        if rest is None:
            break
    return found


def _padded(x, y, z, seed: int) -> Mesh:
    """Upholstery, half as wide, deep and high as that, and a little uneven from a hundred years of use."""
    a, k = np.arange(48) * math.tau / 48, np.concatenate([[0, 1, 2], np.linspace(3, 9, 12)])
    edge = np.column_stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.28 * x, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.28 * y])
    inward, up = (np.interp(k, np.arange(10), line) for line in ((0.03, 0.0, 0.0, 0.012, 0.04, 0.09, 0.19, 0.37, 0.64, 0.9), (-1.0, -0.8, 0.0, 0.30, 0.52, 0.68, 0.82, 0.93, 0.985, 1.0)))
    v, f = loft([np.column_stack([edge * (1 - i), np.full(48, u * z)]) for i, u in zip(inward, up)])
    return v + np.outer((v[:, 2] > 0.4 * z) * 0.12 * z * humps(v, 0.13, seed, 2), (0, 0, 1)), f


def _chair(wood=MAHOGANY, cloth=WINE, back=1.20, gilded=False) -> Making:
    """A chair with a padded seat and back, centred on its seat. It looks along y."""
    m = Making()
    s, h = 0.215, 0.455
    trim = GILT if gilded else wood
    m.add(wood, cased(-s + 0.004, s - 0.004, -s + 0.004, s - 0.004, [(0.0, h - 0.062), (0.004, h - 0.059), (0.004, h - 0.052), (0.0, h - 0.046), (0.0, h - 0.018), (0.005, h - 0.014), (0.005, h - 0.004), (0.0, h)], True))
    m.model(_napped(moved(_padded(s - 0.008, s - 0.008, 0.030, 1), (0, 0, h + 0.004)), cloth, 3))
    side = np.linspace(-s + 0.022, s - 0.022, 22)
    _nails(m, [(x, s - 0.006, h + 0.005) for x in side] + [(sx * (s - 0.006), y, h + 0.005) for y in side for sx in (1, -1)])
    leg = [(0.009, 0.0), (0.013, 0.010), (0.014, 0.026), (0.010, 0.040), (0.012, 0.052), (0.018, 0.290), (0.020, 0.340), (0.015, 0.350), (0.023, 0.360), (0.023, 0.376), (0.018, 0.384), (0.020, h - 0.060)]
    for sx in (1, -1):
        m.lathe(wood, leg, sx * (s - 0.030), s - 0.030, sides=20, curved=False)
        m.add(wood, tube([(sx * (s - 0.024), -s - 0.030, 0.0), (sx * (s - 0.024), -s + 0.012, 0.20), (sx * (s - 0.024), -s + 0.020, h - 0.02), (sx * (s - 0.024), -s + 0.006, h + 0.12)], [0.012, 0.016, 0.018, 0.015], 14))
    lean, long = math.atan2(0.055, back - h), back - h - 0.085
    at, up = (0, -s - 0.012, h + 0.085 + long / 2), long / 2 - 0.016
    rim = np.pad(even(_round_rectangle(s - 0.026, up, 0.075, 8), 0.018, True), ((0, 0), (0, 1)))
    m.add(trim, moved(tube(np.vstack([rim, rim[:2]]), 0.0165, 14), at, roll=lean - ACROSS), cap=False)
    for mesh, seed in ((_padded(s - 0.030, up - 0.004, 0.024, 2), 5), (moved(_padded(s - 0.032, up - 0.006, 0.018, 4), (0, 0, -0.010), roll=math.pi), 9)):
        m.model(_napped(moved(mesh, at, roll=lean - ACROSS), cloth, seed))
    for deep in (0.013, -0.0225):
        _nails(m, moved((rim * (0.89, 0.95, 1) + (0, 0, deep), ()), at, roll=lean - ACROSS)[0])
    m.add(trim, moved(foliage(0.20, 0.060, 0.010), (0, at[1] - math.sin(lean) * (up - 0.02) + 0.014, at[2] + math.cos(lean) * (up - 0.02)), roll=lean), cap=False)
    m.solid(-s, s, -s, s, h - 0.060, h + 0.035)
    m.solid(-s, s, -s - 0.050, -s + 0.035, h + 0.035, back)
    m.solids += [Box((0.024, 0.024, (h - 0.060) / 2), (sx * (s - 0.027), sy * (s - 0.027), (h - 0.060) / 2)) for sx in (1, -1) for sy in (1, -1)]
    return m


def chair(wood=MAHOGANY, cloth=WINE, back=1.20, gilded=False) -> Piece:
    return _chair(wood, cloth, back, gilded).piece("chair", 0.45, 0.45)


CREAM, COBALT = (real("grey_plaster", c, rough=0.14, wide=0.16, bump=0.25, coat=0.8) for c in ("bfb8a4", "31435f"))  # old china
OLD_LINEN = real("rough_linen", "8d836c", rough=0.95, wide=0.36, bump=2.0)
DULL_PEWTER = real("Metal049A", "8c8a83", rough=0.46, metal=0.55)  # that nobody has polished for years


@cache
def _plate(radius: float, china=True) -> tuple[Part, ...]:
    """A plate that lies on z = 0: of pewter, or of china with a tendril that was painted on its rim by hand."""
    r = radius * np.array([0.0, 0.54, 0.60, 0.70, 0.98, 1.0, 1.0, 0.985, 0.70, 0.60, 0.54, 0.0])
    z = radius / 0.115 * np.array([0.0, 0.0, 0.0012, 0.0082, 0.0158, 0.0166, 0.0182, 0.0190, 0.0118, 0.0044, 0.0032, 0.0030])
    mesh = lathe(list(zip(r, z)), 56)
    if not china:
        return (Part(mesh, DULL_PEWTER),)
    lift = lambda a, b: np.interp(np.hypot(a, b), r[:6:-1], z[:6:-1]) + 0.0004  # noqa: E731
    line = lambda t, far: radius * np.asarray(far)[..., None] * np.stack([np.cos(t), np.sin(t)], axis=-1)  # noqa: E731
    t, s, k = np.linspace(0, math.tau, 121), np.linspace(0, 1, 7), np.arange(22)[:, None]
    bands = line(np.broadcast_to(t, (3, 121)), [np.full(121, 0.725), np.full(121, 0.972), 0.845 + 0.050 * np.sin(11 * t)])
    leaves = line(math.pi / 11 * (k + 0.1 + 0.75 * s), 0.845 - (-1.0) ** k * 0.075 * np.sin(0.6 * math.pi * s))
    petals = line(math.tau / 9 * np.arange(9)[:, None] + 0.35 * s, np.outer([1.0, 0.6, 0.6] * 3, 0.03 + 0.20 * s))
    drawn_on = join(ribbons(bands, radius * np.array([[0.010], [0.022], [0.010]]), lift), ribbons(leaves, 0.042 * radius * np.sin(math.pi * s) ** 0.7, lift), ribbons(petals, 0.060 * radius * np.sin(math.pi * s) ** 0.7, lift))
    return Part(mesh, CREAM), Part(drawn_on, COBALT)


@cache
def _setting(seed: int) -> tuple[Part, ...]:
    """What lies on a table before one chair: a plate of pewter, a knife, a fork and a spoon. The edge of the table is at y = 0,
    and who sits there looks along y."""
    model = placed(_plate(0.116, False), (0.004 * seed, 0.140, 0))
    knife = [prism([(-0.0080, 0.0), (0.0078, 0.0), (0.0086, 0.075), (0.0040, 0.112), (-0.0025, 0.118), (-0.0075, 0.080)], 0.0010, 0.0026), ellipsoid((0.0068, 0.046, 0.0050), (0, -0.040, 0.0052), 10, 16)]
    grip = lambda y: tube([(0, -0.082, 0.0040), (0, -0.070, 0.0040), (0, -0.020, 0.0034), (0, 0.030, 0.0044), (0, y, 0.0072)], [0.0050, 0.0052, 0.0030, 0.0024, 0.0030], 12)  # noqa: E731
    fork = [grip(0.045), *(tube([(0.0, 0.042, 0.0072), (0.8 * a, 0.056, 0.0070), (a, 0.072, 0.0052), (a, 0.108, 0.0062)], [0.0024, 0.0018, 0.0016, 0.0008], 8) for a in (-0.0085, 0.0, 0.0085))]
    spoon = [grip(0.052), moved(scaled(lathe([(0, 0), (0.0090, 0.0010), (0.0165, 0.0050), (0.0180, 0.0088), (0.0170, 0.0088), (0.0085, 0.0022), (0, 0.0012)], 28), (1.0, 1.45, 0.9)), (0, 0.074, 0.0006))]
    for x, turn, what in ((-0.146, 0.05, fork), (0.146, -0.04, knife), (0.180, 0.03 * seed, spoon)):
        model += [Part(moved(mesh, (x, 0.110 + 0.006 * seed, 0), turn), BONE if mesh is knife[1] else PEWTER) for mesh in what]
    return tuple(merged(model))


def long_table() -> Piece:
    """Laid for guests that never came. It is centred, 3.4 m long, and goods stand at its northern edge."""
    m, rng = Making(), np.random.default_rng(17)
    x, d, h = 1.70, 0.47, 0.76
    m.solid(-x, x, -d, d, h - 0.045, h)
    edge = [(out, h - 0.0015 - 0.040 * (1 - up)) for out, up in ((-0.024, 0.0), (-0.022, 0.12), (-0.016, 0.30), (-0.008, 0.42), (-0.005, 0.50), (0.0, 0.55), (0.0, 0.90), (-0.0015, 0.97), (-0.004, 1.0))]
    m.add(MAHOGANY, cased(-x, x, -d, d, edge, True), moulding([(d - 0.090, h - 0.140), (d - 0.066, h - 0.140), (d - 0.060, h - 0.136), (d - 0.060, h - 0.130), (d - 0.066, h - 0.126), (d - 0.066, h - 0.041), (d - 0.090, h - 0.041)], -x + 0.09, x - 0.09))
    m.add(MAHOGANY, board(-x + 0.09, x - 0.09, -d + 0.066, -d + 0.090, h - 0.140, h - 0.041), *(board(*sorted((s * (x - 0.085), s * (x - 0.110))), -d + 0.07, d - 0.07, h - 0.140, h - 0.041) for s in (1, -1)))
    for a, b in ((-0.462, -0.232), (-0.231, -0.002), (-0.001, 0.229), (0.230, 0.462)):  # the boards of its top
        m.add([MAHOGANY, MAHOGANY_LIT][rng.random() < 0.35], board(-x + 0.008, x - 0.008, a, b, h - 0.012, h))
    for sx in (-1, 0, 1):
        for sy in (1, -1):
            at = sx * (x - 0.20), sy * (d - 0.13)
            m.add(MAHOGANY, moved(turned_leg(h - 0.042, 0.098), (*at, 0)))
            m.solid(at[0] - 0.05, at[0] + 0.05, at[1] - 0.05, at[1] + 0.05, 0, h - 0.045)
    m.model(table_runner(-x, x, -0.27, 0.05, h, 0.24, OLD_LINEN, THREAD))
    for at, dy, high in ((-1.30, -0.10, 0.17), (-1.21, -0.17, 0.10), (-1.24, -0.03, 0.07), (0.02, -0.13, 0.20), (0.10, -0.06, 0.12), (-0.08, -0.08, 0.09), (1.24, -0.13, 0.15), (1.33, -0.05, 0.08)):
        m.add(WAX, _puddle((at, dy, h + 0.0008), 0.044, round(1e3 * high)))
        m.candle(at, dy, h + 0.002, high, 0.024)
        m.solid(at - 0.027, at + 0.027, dy - 0.027, dy + 0.027, h, h + high)
    seats = ((-1.42, 0.55, 180), (0.0, 0.58, 180), (1.42, 0.55, 180), (-1.10, -0.60, 0), (-0.35, -0.58, 0), (0.42, -0.60, 0), (1.15, -0.58, 0))
    for k, (x_, y_, turn) in enumerate(seats):
        m.put(_chair(), (x_, y_, 0), math.radians(turn))
        m.model(_setting(k % 3), (x_ + rng.normal(0, 0.012), math.copysign(d - 0.020 - 0.012 * rng.random(), y_), h + 0.0006), math.radians(turn) + rng.normal(0, 0.05))
    ends = [np.array([a, b, h + c]) for a, b, c in ((-1.30, -0.10, 0.15), (0.02, -0.13, 0.17), (1.24, -0.13, 0.13), (-1.45, 0.455, 0), (1.50, -0.455, 0), (0.10, -0.06, 0.09), (0.45, 0.45, 0))]
    m.add(WEB, *(thread(ends[a] + rng.normal(0, 0.012, 3), ends[b] + rng.normal(0, 0.012, 3), rng.uniform(0.02, 0.11), 0.0004, 8) for a, b in ((0, 1), (0, 1), (1, 2), (1, 2), (0, 3), (2, 4), (5, 6), (0, 3))))
    for x_, power in ((-1.25, 60.0), (0.02, 90.0), (1.27, 60.0)):
        m.glows.append(shine((x_, -0.10, h + 0.30), power, CANDLE, 0.012))
    m.spots += [Spot((-0.72, d - 0.17, h), "medium"), Spot((0.72, d - 0.17, h), "medium")]
    return m.piece("long table", 3.4, 1.9)


ASHLAR = [real("rock_surface", c, rough=0.92, wide=1.1, lay="grain") for c in ("978c79", "897f6d", "7b7161", "675e51", "4c453b", "332e27")]  # cut stone, the last ones with soot on them


def _ashlar(corners, rng, size=(0.34, 0.17), worn=0.011, joint=0.0035, uneven=0.0024, spread=0.12) -> list[Mesh]:
    """Cut stones in courses on a flat face, with worn edges, and none quite like the next. Its corners go against the clock
    for whoever looks at it, beginning on the left below. `spread` says how much the courses differ in height."""
    a, b, c, d = np.asarray(corners, dtype=float)
    out, high, seed, found = np.cross(b - a, d - a), np.linalg.norm((c + d - a - b) / 2), int(rng.integers(1000)), []
    out, edge, deep = out / np.linalg.norm(out), np.array([0, 0.25, 1.0]) * worn, np.array([1.0, 0.30, 0.0]) * worn
    courses = np.cumsum([0, *rng.uniform(1 - spread, 1 + spread, max(1, round(high / size[1])))])
    for j, (low, top) in enumerate(zip(courses * high / courses[-1], courses[1:] * high / courses[-1])):
        long = np.linalg.norm((b - a) + (low + top) / 2 / high * (c - b - d + a))
        shares = rng.uniform(0.75, 1.25, max(1, round(long / size[0])) + j % 2)
        if j % 2:
            shares[[0, -1]] *= 0.5
        cuts = np.cumsum([0, *shares]) * long / shares.sum()
        for p, q in zip(cuts, cuts[1:]):
            s, t = np.meshgrid(*(np.concatenate([u + joint + edge, np.linspace(u + joint + worn, v - joint - worn, n)[1:-1], v - joint - edge[::-1]]) for u, v, n in ((p, q, 7), (low, top, 4))))
            back = np.maximum(np.interp(np.minimum(s - p, q - s) - joint, edge, deep), np.interp(np.minimum(t - low, top - t) - joint, edge, deep))
            left = a + (t / high)[..., None] * (d - a)
            v = left + (s / long)[..., None] * (b + (t / high)[..., None] * (c - b) - left)
            rough = uneven * humps(v.reshape(-1, 3), 0.09, seed).reshape(s.shape) * (back < 0.5 * worn)
            found.append(net(v + (uneven * rng.uniform(-0.8, 1.2) + rough - back)[..., None] * out))
    return found


def great_fireplace() -> Piece:
    """Of cut stone, with a hood up to the ceiling. Above the fire all of it has gone black."""
    m, rng = Making(), np.random.default_rng(31)
    w, d, inner = 0.92, 0.50, 0.60

    def stones(*corners, **more):
        for mesh in _ashlar(corners, rng, **more):
            x, _, z = mesh[0].mean(axis=0)
            soot = 3.2 * math.exp(-((x / 0.50) ** 2) - ((z - 0.95) / 0.50) ** 2)
            m.add(ASHLAR[min(int(rng.uniform(0, 2.7) + soot), 5)], mesh, cap=False)

    for s in (1, -1):
        a, b, at = s * w, s * inner, s * (w - 0.16)
        m.box(MORTAR, *sorted((a - s * 0.010, b + s * 0.010)), 0, d - 0.010, 0, 0.90)
        m.solid(*sorted((a, b)), 0, d, 0, 1.04)
        stones((max(a, b), d, 0), (min(a, b), d, 0), (min(a, b), d, 0.90), (max(a, b), d, 0.90), size=(0.32, 0.22))
        for x, y0, y1, top in ((a, 0, d, 0.90), (b, d, 0.38, 0.77)):  # its outer side, and what is seen of the inner one
            y0, y1 = (y0, y1)[::s]
            stones((x, y0, 0), (x, y1, 0), (x, y1, top), (x, y0, top), size=(0.24, 0.22))
        m.box(ASHLAR[1], at - 0.105, at + 0.105, d - 0.12, d + 0.085, 0, 0.100)
        shaft, colour = spun([(0.090, 0.098), (0.094, 0.104), (0.095, 0.114), (0.091, 0.124), (0.083, 0.129), (0.076, 0.136), (0.075, 0.143), (0.081, 0.149), (0.084, 0.157), (0.080, 0.165), (0.072, 0.170), (0.068, 0.180), (0.0695, 0.32), (0.069, 0.50), (0.064, 0.738), (0.068, 0.742), (0.070, 0.749), (0.067, 0.756), (0.062, 0.761), (0.063, 0.785), (0.071, 0.800), (0.083, 0.815), (0.089, 0.829), (0.087, 0.840)], ASHLAR[0], 64)
        m.add(colour, moved(shaft, (at, d - 0.015, 0)), cap=False)
        m.add(ASHLAR[0], cased(at - 0.082, at + 0.082, d - 0.097, d + 0.067, [(0.002, 0.838), (0.006, 0.841), (0.010, 0.846), (0.010, 0.862), (0.016, 0.866), (0.018, 0.872), (0.018, 0.900)], True))
    m.add(ASHLAR[1], cased(-w, w, 0, d + 0.06, [(0.0, 0.894), (0.004, 0.897), (0.008, 0.906), (0.004, 0.915), (0.012, 0.921), (0.024, 0.932), (0.034, 0.950), (0.038, 0.966), (0.038, 0.974), (0.050, 0.980), (0.050, 1.032), (0.045, 1.040)]))
    m.solid(-w - 0.05, w + 0.05, 0, d + 0.11, 0.90, 1.04)
    m.box(ASHLAR[5], -inner, inner, 0, d - 0.068, 0.762, 0.90)
    stones((inner, d - 0.06, 0.76), (-inner, d - 0.06, 0.76), (-inner, d - 0.06, 0.90), (inner, d - 0.06, 0.90), size=(0.20, 0.14))
    m.solid(-inner, inner, 0, d - 0.06, 0.76, 0.92)
    for a in (-0.98, -0.33, 0.33):
        m.box(ASHLAR[3], a + 0.002, a + 0.65, 0, d + 0.24, 0, 0.012)
    walls = [(brickwork(-0.46, 0.46, 0.005, 0.765, 1), (0, 0.050, 0), 0.0), (brickwork(0, 0.370, 0.005, 0.765, 2), (0.460, 0.050, 0), 1.205), (brickwork(0, 0.370, 0.005, 0.765, 3), (-0.592, 0.3955, 0), -1.205)]
    m.model(sooty([moved(mesh, at, yaw) for wall, at, yaw in walls for mesh in wall], 4))
    m.add(SOOT[-1], board(-inner, inner, 0, 0.040, 0, 0.77), board(-inner, inner, 0.04, d - 0.06, 0.752, 0.764), *(moved(board(0, 0.370, -0.030, -0.008, 0, 0.765), at, yaw) for _, at, yaw in walls[1:]))
    m.solid(-inner, inner, 0, 0.05, 0, 0.78)
    m.model([Part(scaled(mesh, 1.28), colour) for mesh, colour in hearth() if colour not in SOOT])  # the fire of a smaller one
    m.solid(-0.42, 0.42, 0.05, 0.48, 0, 0.24)
    m.glows += [shine((0.02, 0.33, 0.50), 205.0, FIRE, 0.050), shine((-0.03, 0.33, 0.64), 125.0, FIRE, 0.045)]
    x0, y0, x1, y1 = 0.78, 0.42, 0.42, 0.22  # the hood below and above
    m.add(MORTAR, loft([[(-x, 0, z), (x, 0, z), (x, y, z), (-x, y, z)] for x, y, z in ((x0 - 0.01, y0 - 0.01, 1.04), (x0 - 0.01, y0 - 0.01, 1.19), (x1 - 0.01, y1 - 0.01, 2.60))]))
    for (xa, ya, za), (xb, yb, zb) in (((x0, y0, 1.04), (x0, y0, 1.165)), ((x0, y0, 1.198), (x1, y1, 2.60))):
        stones((xa, ya, za), (-xa, ya, za), (-xb, yb, zb), (xb, yb, zb), size=(0.36, 0.19))
        stones((xa, 0, za), (xa, ya, za), (xb, yb, zb), (xb, 0, zb), size=(0.30, 0.19))
        stones((-xa, ya, za), (-xa, 0, za), (-xb, 0, zb), (-xb, yb, zb), size=(0.30, 0.19))
    m.add(ASHLAR[2], cased(-x0, x0, 0, y0, [(-0.004, 1.158), (0.010, 1.162), (0.020, 1.171), (0.022, 1.182), (0.016, 1.192), (0.006, 1.198), (-0.004, 1.206)]))
    for mesh, colour in lighter(scan("lion_head", (0.29, None, None), tint="857a68", metal=0.0), 0.0032):  # carved, over the middle of it
        m.add(colour, moved(split(mesh, 0.05)[1], (0, 0.295, 1.40), roll=0.14), cap=False)
    for x, high in ((-0.74, 0.16), (-0.65, 0.10), (0.62, 0.13), (0.74, 0.08)):
        m.add(WAX, _puddle((x, 0.530, 1.0395), 0.040, round(1e3 * high)))
        m.candle(x, 0.530, 1.040, high, 0.022, high > 0.09)
    return m.piece("great fireplace", 1.95, 0.75)


def _sawn_out(x, low, high, y0, y1) -> Mesh:
    """A board along x that was sawn out between two lines: how high it begins and ends at each place."""
    return swept([[(a, y0, b), (a, y1, b), (a, y1, c), (a, y0, c)] for a, b, c in zip(*np.broadcast_arrays(x, low, high))])


def _glazed(x0, x1, y, z0, z1, wood: Paint, metal: Paint, left: bool) -> Model:
    """A door with thin bars that cross in pointed arches. Panes would keep the light from what is behind them, so there are none."""
    a, b, low, t, middle = x0 + 0.042, x1 - 0.042, z0 + 0.055, 0.021, (x0 + x1) / 2
    w, x, s = middle - a, np.linspace(a, b, 17), np.linspace(0, 1, 10)
    boards = [board(x0, a, y, y + t, z0, z1), board(b, x1, y, y + t, z0, z1), board(a, b, y, y + t, z0, low), _sawn_out(x, z1 - 0.050 - 0.080 * np.abs((x - middle) / w) ** 2.2, z1, y, y + t)]
    at, foot = y + 0.6 * t, z1 - 0.052 - w
    lines = [[(middle, at, low), (middle, at, z1 - 0.05)], *([(a, at, z), (b, at, z)] for z in np.linspace(low, foot, 4)[1:])]
    for side in (1, -1):
        lines += [np.column_stack([middle + side * w * across, 0 * s + at, foot + w * np.sin(turn * s)]) for turn, across in ((1.5, np.cos(1.5 * s)), (1.25, 1 - np.cos(1.25 * s)))]
    free, held, up = *((x1 - 0.021, x0) if left else (x0 + 0.021, x1)), z0 + 0.42 * (z1 - z0)
    return [Part(join(*boards, *(tube(line, 0.0058, 8) for line in lines)), wood), Part(join(knob(free, y + t, up, 0.7), *(hinge(held, y + t, z) for z in (z0 + 0.10, z1 - 0.10))), metal), *keyhole(free, y + t, up - 0.050, metal)]


def china_cabinet() -> Piece:
    """The good china stands behind bars, as if it could run away."""
    m, rng = Making(), np.random.default_rng(8)
    x, d, up = 0.62, 0.42, 0.330  # half its width, how deep it is below and above
    face = d - 0.021
    m.model(flanks(x, face, 0.070, 0.872, MAHOGANY, MAHOGANY_LIT, stile=0.07))
    m.model(front(-x, x, face, 0.070, 0.872, [(0.112, 0.655, 3, (1.0,)), (0.683, 0.838, 3, None)], MAHOGANY, MAHOGANY_LIT, AGED, stile=0.050, post=0.032))
    m.add(MAHOGANY, plinth(-x, x, d, 0.078))
    m.add(MAHOGANY_LIT, moulded(2 * x + 0.04, d + 0.02, 0.90))
    for i in range(8):
        m.box(MAHOGANY, -0.60 + 0.15 * i, -0.4515 + 0.15 * i, 0, 0.012, 0.90, 2.03)
    for z0, z1 in ((1.260, 1.278), (1.620, 1.638), (2.012, 2.032)):
        m.box(MAHOGANY, -x + 0.02, x - 0.02, 0.012, up - 0.004, z0, z1, 0.002)
    for s in (1, -1):
        m.box(MAHOGANY, *sorted((s * x, s * (x - 0.020))), 0, up, 0.90, 2.032)
        m.model(_glazed(*sorted((s * x, s * 0.001)), up, 0.903, 2.028, MAHOGANY, AGED, s < 0))
        side = curve([(0.60, 0.010), (0.46, 0.018), (0.30, 0.058), (0.17, 0.120), (0.085, 0.142), (0.050, 0.122)], 24)[::-s]
        m.add(MAHOGANY, moved(_sawn_out(s * side[:, 0], 0, side[:, 1], up - 0.030, up - 0.008), (0, 0, 2.118)), cap=False)
        m.add(MAHOGANY_LIT, moved(edging(np.column_stack([s * side[:, 0], side[:, 1]]), [(-0.014, 0.0), (-0.014, 0.006), (-0.006, 0.013), (0.003, 0.014), (0.006, 0.008), (0.006, 0.0)]), (0, up - 0.008, 2.118)), cap=False)
        m.add(MAHOGANY_LIT, moved(lathe([(0, 0), (0.021, 0), (0.023, 0.005), (0.018, 0.011), (0.010, 0.010), (0.007, 0.015), (0, 0.017)], 28), (s * 0.068, up - 0.008, 2.235), roll=-ACROSS))
    m.add(MAHOGANY_LIT, cased(-x, x, 0, up + 0.021, cornice(2.032, 2.120, 0.034)), moved(foliage(0.50, 0.046, 0.007), (0, up - 0.008, 2.122)))
    m.lathe(MAHOGANY_LIT, [(0.024, 0), (0.024, 0.010), (0.010, 0.016), (0.008, 0.026), (0.022, 0.044), (0.028, 0.064), (0.026, 0.080), (0.016, 0.088), (0.019, 0.093), (0.012, 0.100), (0.006, 0.112), (0.008, 0.120), (0, 0.126)], 0, up - 0.022, 2.150)
    m.box(MAHOGANY, -0.030, 0.030, up - 0.044, up - 0.004, 2.118, 2.150)
    cups = [lighter(scan("tea_set_01", only=f"tea_set_01_{part}", back=False), 0.005) for part in ("cup_small_01", "cup_small_02", "saucer_circular_03")]
    for k, z in enumerate((0.900, 1.278, 1.638)):
        for i in range(5):
            r, lean, at = (0.112, 0.097)[(i + k) % 2], rng.uniform(0.17, 0.24), -0.47 + 0.235 * i + rng.uniform(-0.006, 0.006)
            m.model(placed(placed(_plate(r), yaw=rng.uniform(0, 6)), (at, 0.016 + r * math.sin(lean), z + r * math.cos(lean)), roll=lean - ACROSS))
        for i in range(4):
            at, y, some = -0.42 + 0.28 * i + rng.uniform(-0.03, 0.03), 0.225 + rng.uniform(-0.012, 0.012), rng.random()
            if some < 0.70:
                m.model(cups[2], (at, y, z), rng.uniform(0, 6)), m.model(cups[i % 2], (at, y, z + 0.005), rng.uniform(-0.9, 0.9))
            else:  # a pile of small plates
                for j in range(4):
                    m.model(_plate(0.076), (at + rng.normal(0, 0.0015), y, z + 0.0052 * j), rng.uniform(0, 6))
    m.solid(-x - 0.02, x + 0.02, 0, d + 0.02, 0, 0.90)
    m.solid(-x, x, 0, d - 0.07, 0.90, 2.12)
    return m.piece("china cabinet", 1.28, 0.44)


def _gothic_door(which: int, x0, x1, y0, y1, z0, z1) -> Model:
    """One of the carved doors of a scanned cupboard, shut, and brought to our measures. Its hinges are on the left if `which` is 1."""
    model = scan("GothicCabinet_01", only=f"GothicCabinet_01_door{which}", back=False, tint="3f281b")
    v = np.concatenate([mesh[0] for mesh, _ in model])
    model = placed(model, yaw=-math.atan(np.polyfit(v[:, 0], v[:, 1], 1)[0]))
    low, high = bounds(model)
    by = np.array([x1 - x0, y1 - y0, z1 - z0]) / (high - low)
    return [Part(moved(scaled(mesh, by), np.array([x0, y0, z0]) - low * by), colour) for mesh, colour in model]


def carved_sideboard() -> Piece:
    """Its doors come from a Gothic cupboard that was two hundred years older."""
    m = Making()
    x, d, h = 0.75, 0.44, 0.86
    a, face, wide = x - 0.022, d - 0.050, 0.4087
    m.model(flanks(a, face, 0.085, h - 0.034, MAHOGANY, MAHOGANY_LIT, stile=0.07))
    m.model(front(-a, a, face, 0.585, h - 0.034, [(0.618, 0.796, 3, None)], MAHOGANY, MAHOGANY_LIT, AGED, stile=0.075, post=0.040))
    m.add(MAHOGANY, board(-a + 0.014, a - 0.014, 0, face - 0.001, 0.085, h - 0.034), board(-a, a, face, face + 0.021, 0.085, 0.118), plinth(-x + 0.012, x - 0.012, d - 0.024, 0.088))
    m.add(MAHOGANY_LIT, moulded(2 * x, d, h, 0.034))
    for i in range(3):
        x0 = -a + 0.075 + i * (wide + 0.040)
        m.model(_gothic_door((1, 1, 2)[i], x0 + 0.003, x0 + wide - 0.003, face - 0.004, d - 0.012, 0.120, 0.583))
    for at in (-0.6905, -0.2243, 0.2243, 0.6905):
        m.add(MAHOGANY, board(at - 0.020 - 0.0175 * (abs(at) > 0.5), at + 0.020 + 0.0175 * (abs(at) > 0.5), face, face + 0.021, 0.118, 0.585))
        for low, high in ((0.088, 0.128), (0.572, 0.612)):
            m.add(MAHOGANY_LIT, board(at - 0.024, at + 0.024, face + 0.010, d - 0.004, low, high))
        _twisted(m, MAHOGANY_LIT, at, face + 0.027, 0.128, 0.572, 0.0185)
    m.model(table_runner(-x, x, 0.080, 0.350, h, 0.15, OLD_LINEN, dyed(OLD_LINEN, BURGUNDY)))
    m.solid(-x, x, 0, d, 0, h)
    m.spots += [Spot((-0.42, d - 0.17, h), "medium"), Spot((0.42, d - 0.17, h), "small")]
    return m.piece("carved sideboard", 1.5, d)


def wing_chair(cloth=FOREST) -> Piece:
    """A high one with a carved frame, whose velvet has seen better days."""
    m = Making()
    x, d = 0.36, 0.74
    grey = (cloth.red + cloth.green + cloth.blue) / 3
    tint = "".join(f"{round(255 * (0.60 * c + 0.26 * grey)):02x}" for c in cloth[:3])  # the frame is in it too, and darker
    for mesh, colour in scan("ArmChair_01", (2 * x + 0.03, d + 0.01, 1.17), tint=tint, rough=0.9):
        m.model(_napped(mesh, colour, 8))
    m.solid(-x, x, 0.06, d, 0, 0.47)
    m.solid(-x, x, 0.0, 0.24, 0.47, 1.18)
    for s in (1, -1):
        m.solid(*sorted((s * x, s * (x - 0.13))), 0.10, d, 0.47, 0.64)
    return m.piece("wing chair", 0.72, 0.74)


# ---------------------------------------------------------------- the wine cellar


CASK = [real("wood_cabinet_worn_long", c, rough=0.72, wide=0.9) for c in ("5a432d", "4b3726", "664e35", "41301f")]
DAMP = [real("rough_wood", c, rough=0.85, wide=0.55) for c in ("594733", "4a3a2a", "665440")]  # boards that have stood in a cellar for long
HOOP, CHALK, DUST = real("rust_coarse_01", "3d322a", rough=0.6, metal=0.55, wide=0.6), paint("b5ae9c", rough=1.0), real("grey_plaster", "6b6151", rough=1.0, wide=0.3)
BOTTLES = [real("Plastic006", c, rough=0.10, coat=0.6) for c in ("131c14", "1c150e", "10150f")]
CAPSULES = [real("Metal049A", c, rough=0.62, metal=0.3) for c in ("3d211e", "2b2825", "564c37", "4b4a45")]


def _plank(grid, colour: Paint, rng) -> Part:
    """A board or a stave through rows of points along its grain, each cut from another place in the wood."""
    mesh, colour = spread(grid, colour)
    return Part(Skin(mesh[0], mesh[1], mesh.uv + rng.uniform(0, 1, 2), mesh.normals), colour)


def _cask(long, end, middle, hoops, seed=0, staves=28, inset=0.036) -> Model:
    """A barrel as a cooper puts it together, standing on z = 0: staves with joints between them, hoops of flat iron with their
    rivets, and boards let into its upper end. It is as thick as `end` there and as `middle` in between."""
    rng, found, iron = np.random.default_rng([seed, 17]), [], []
    size = lambda z: end + (middle - end) * (1 - (2 * np.asarray(z, dtype=float) / long - 1) ** 2)  # noqa: E731
    up = np.linspace(0, long - 0.003, 13)
    line = np.array([*zip(size(up), up), (end - 0.003, long), (end - 0.021, long), (end - 0.024, long - 0.003), (end - 0.027, long - inset - 0.010)])
    for i in range(staves):
        a = (i + np.array([1.0, 0.96, 0.5, 0.04, 0.0])) * math.tau / staves
        r = line[:, :1] + rng.uniform(-0.0012, 0.0012) - 0.005 * np.array([1, 0, 0, 0, 1])
        found.append(_plank(np.stack([r * np.cos(a), r * np.sin(a), np.repeat(line[:, 1:], 5, axis=1)], axis=2), CASK[rng.integers(4)], rng))
    r, cuts = end - 0.026, np.cumsum([0, *rng.uniform(0.8, 1.2, 6)])
    cuts = r * (2 * cuts / cuts[-1] - 1)
    for a, b in zip(cuts, cuts[1:]):
        x, t = np.array([b, b - 0.004, (a + b) / 2, a + 0.004, a]), np.linspace(-1, 1, 9)[:, None]
        z = long - inset - 0.003 * np.array([1, 0, 0, 0, 1]) + rng.uniform(-0.001, 0.001)
        found.append(_plank(np.stack(np.broadcast_arrays(x, t * np.sqrt(np.maximum(r * r - x * x, 0)), z), axis=2), CASK[rng.integers(4)], rng))
    dome, t = turned([(0, 0), (0.0060, 0), (0.0048, 0.0028), (0, 0.0038)], 12), 0.0028
    for low, high in hoops:
        (r0, r1), turns = size((low, high)) + 0.001, rng.uniform(0, math.tau) + np.array([-0.09, 0.0, 0.09])
        found.append(spun([(r0 - 0.003, low), (r0 + t, low), (r0 + t, low + 0.002), (r1 + t, high - 0.002), (r1 + t, high), (r1 - 0.003, high)], HOOP, 72))
        iron.append(sheet([[(q * math.cos(a), q * math.sin(a), z) for q, z in ((r0 + 1.6 * t, low + 0.002), (r1 + 1.6 * t, high - 0.002))] for a in turns], t))
        at = np.array([(((r0 + r1) / 2 + 2 * t) * math.cos(a), ((r0 + r1) / 2 + 2 * t) * math.sin(a), (low + high) / 2) for a in turns[[0, 2]] * 0.6 + 0.4 * turns[1]])
        iron.append(many(dome, at, at * (1, 1, 0)))
    return [*found, Part(join(*iron), HOOP)]


def _chalked(m: Making, words: str, strokes: int, x, y, z, high=0.075, seed=0) -> None:
    """A year, and tallies below it, on wood that looks along y. They were written by hand, and the chalk did not take everywhere."""
    rng = np.random.default_rng([seed, 3])
    lines = [np.asarray(stroke) + (0.72 * k - 0.36 * len(words) + rng.normal(0, 0.04), rng.normal(0, 0.07)) for k, c in enumerate(words) for stroke in DIGITS[c]]
    lines += [np.array([(0.24 * k - 0.5 + rng.normal(0, 0.03), -0.15), (0.24 * k - 0.55 + rng.normal(0, 0.03), -0.85 + rng.normal(0, 0.05))]) for k in range(strokes)]
    for line in lines:
        p = finer(line * high, 0.0035)
        flat = np.column_stack([p, 0 * p[:, 0]])
        v, f = ribbons(p[None], 0.0075 * np.clip(0.95 + 1.2 * humps(flat, 0.016, seed), 0, 1.4)[None], lambda a, b: 0 * a)
        m.add(CHALK, (np.column_stack([x - v[:, 0], np.full(len(v), float(y)), z + v[:, 1]]), f), cap=False)


def big_cask(mark=0) -> Piece:
    """It lies on a cradle and shows the end with the tap. Its year is on it in chalk."""
    m = Making()
    r, z, d, inset, end = 0.495, 0.64, 0.92, 0.042, 0.428
    cask = _cask(d, end, r, ((0.006, 0.056), (0.12, 0.165), (0.29, 0.335), (d - 0.335, d - 0.29), (d - 0.165, d - 0.12), (d - 0.056, d - 0.006)), mark, 30, inset)
    m.model(placed(placed(cask, yaw=0.05 * (mark - 1)), (0, 0, z), roll=-ACROSS))
    face, low = d - inset, 0.345
    m.add(CASK[1], swept([[(x, face - 0.004, z - b), (x, face + t, z - b), (x, face + t, z + b), (x, face - 0.004, z + b)] for x, b, t in ((-0.392, 0.026, 0.008), (-0.35, 0.046, 0.028), (0.35, 0.046, 0.028), (0.392, 0.026, 0.008))]), cap=False)
    m.add(CASK[3], *(put(turned([(0, 0), (0.010, 0), (0.009, 0.003), (0, 0.004)], 14), (s * at, face + 0.028, z), (0, 1, 0)) for s in (1, -1) for at in (0.11, 0.29)))
    m.box(CASK[2], -0.115, 0.115, face - 0.004, face + 0.020, 0.29, 0.52)
    m.add(HOOP, board(-0.135, 0.135, face + 0.020, face + 0.025, 0.445, 0.470), *(put(turned([(0, 0), (0.011, 0), (0.011, 0.008), (0, 0.009)], 6), (at, face + 0.025, 0.4575), (0, 1, 0)) for at in (-0.085, 0.085)))
    y = face + 0.020
    m.add(AGED, put(turned([(0, 0), (0.024, 0), (0.024, 0.005), (0.013, 0.009), (0.0115, 0.028), (0.016, 0.031), (0.016, 0.052), (0.0115, 0.055), (0, 0.055)], 28), (0, y, low), (0, 1, 0)))
    m.lathe(AGED, [(0.007, -0.028), (0.011, -0.024), (0.012, 0.022), (0.014, 0.024), (0.014, 0.029), (0.006, 0.031), (0.005, 0.048)], 0, y + 0.042, low, 24, False)
    m.add(AGED, pipe([(0, y + 0.050, low), (0, y + 0.068, low), (0, y + 0.068, low - 0.042)], 0.0085, 0.013, 16), pipe([(-0.030, y + 0.042, low + 0.050), (0.030, y + 0.042, low + 0.050)], 0.0050, 0, 12))
    _chalked(m, ("1747", "1771", "1714")[mark % 3], 3 + mark, 0.02, face + 0.0022, z + 0.22, 0.090, mark)
    for k, y in enumerate((0.17, d - 0.17)):
        m.box(DAMP[k], -0.52, 0.52, y - 0.055, y + 0.055, 0, 0.115)
        under = end + (r - end) * (1 - (2 * y / d - 1) ** 2) + 0.004
        for s in (1, -1):
            x = np.sort(s * np.linspace(0.17, 0.50, 10))
            top = np.minimum(z - np.sqrt(under**2 - np.minimum(np.abs(x), 0.44) ** 2), 0.40 - 1.6 * np.maximum(np.abs(x) - 0.42, 0))
            m.add(DAMP[2 - k], swept([[(a, y - 0.045, 0.115), (a, y + 0.045, 0.115), (a, y + 0.045, b), (a, y - 0.045, b)] for a, b in zip(x, top)]))
    m.solid(-0.52, 0.52, 0, d + 0.03, 0, z + 0.36)
    m.solid(-0.30, 0.30, 0, d, z + 0.36, z + 0.50)
    return m.piece("cask", 1.04, 0.96)


@cache
def _bottle(kind: int) -> tuple[Part, ...]:
    """Wine that nobody has touched for years. The bottle lies along y with its bottom at y = 0, and dust on its upper side."""
    r = 0.0372
    glass = [(0.013, 0.011), (0.030, 0.001), (r, 0.008), (r, 0.180), (0.0335, 0.203), (0.0225, 0.222), (0.0155, 0.241), (0.0148, 0.262)]
    cap = [(0.0152, 0.240), (0.0148, 0.284), (0.0162, 0.286), (0.0162, 0.2945), (0.0148, 0.297), (0.0, 0.2972)]
    found = []
    for line, colour, clean in ((glass, BOTTLES[kind % 3], 0.24), (cap, CAPSULES[kind % 4], 0.40)):
        mesh = moved(lathe(line, 13), roll=-ACROSS)
        found += shaded(mesh, np.clip(0.5 + 0.8 * mesh[0][:, 2] / r - clean + 0.45 * humps(mesh[0], 0.045, kind), 0, 1), (colour, DUST))
    return tuple(found)


def bottle_rack(wide=2.2) -> Piece:
    """Old bottles in a lattice of boards, some of them with a tag on the neck."""
    m, rng = Making(), np.random.default_rng(12)
    x, d, h, rows, high = wide / 2, 0.34, 1.92, 3, 0.29
    columns = round((wide - 0.1) / 0.30)
    step = (wide - 0.1) / columns
    m.box(DAMP[1], -x + 0.05, x - 0.05, 0, 0.006, 0.05, h - 0.05)
    for a in np.linspace(-x + 0.05, x - 0.05, 13)[:-1]:
        m.box(DAMP[rng.integers(3)], a, a + (2 * x - 0.1) / 12 - 0.002, 0.006, 0.020, 0.05, h - 0.05)
    for s in (1, -1):
        m.box(DAMP[0], *sorted((s * x, s * (x - 0.05))), 0, d, 0, h)
    for k, z in enumerate((0.0, 0.92, h - 0.05)):
        m.box(DAMP[k], -x + 0.05, x - 0.05, 0, d - 0.003, z, z + 0.05)
    places = [(0.0, 0.062), (-0.054, 0.1125), (0.054, 0.1125), (0.0, 0.163)]  # of the bottles over a crossing
    for z0 in (0.05, 0.97):
        for way in (1, -1):
            for k in range(1 - rows, columns):
                i, j = max(k, 0), max(-k, 0)
                n = min(columns - i, rows - j)
                at = way * (-x + 0.05 + step * (i + n / 2)), 0.178 + 0.0015 * way, z0 + high * (j + n / 2)
                m.add(DAMP[rng.integers(3)], moved(block((n * math.hypot(step, high) / 2 - 0.004, 0.156, 0.0075)), at, 0, -way * math.atan2(high, step)))
        apexes = [(i, j) for i in range(1, columns) for j in range(rows)] + [(i + 0.5, j + 0.5) for i in range(columns) for j in range(rows)]
        for i, j in apexes:
            most = 1 if j == rows - 0.5 else 4
            for dx, dz in places[: min(most, rng.choice(5, p=(0.12, 0.13, 0.15, 0.25, 0.35)))]:
                at, turned_round = np.array([-x + 0.05 + step * i + dx, 0.022 + 0.012 * rng.random(), z0 + high * j + dz]), rng.random() < 0.18
                bottle = _bottle(int(rng.integers(12)))
                for mesh, colour in bottle:
                    m.add(colour, moved(mesh, at + (0, 0.30 * turned_round, 0), math.pi * turned_round), cap=False)
                if not turned_round and rng.random() < 0.10:
                    tilt = rng.normal(0, 0.10)
                    m.add(PAGE, moved(block((0.016, 0.0004, 0.024)), at + (0.026 * math.sin(tilt), 0.272, -0.042), rng.normal(0, 0.2), tilt))
                    m.add(BLACK, pipe([at + (0.003, 0.272, -0.020), at + (0.014, 0.271, 0.010), at + (0, 0.271, 0.0165), at + (-0.014, 0.271, 0.010), at + (-0.003, 0.272, -0.020)], 0.0006, 0, 4))
    m.solid(-x, x, 0, d, 0, h)
    return m.piece("bottle rack", wide, d)


def _puddle(at, radius: float, seed: int) -> Mesh:
    """Wax that ran down from a candle and has become hard around it."""
    a, start = np.arange(48) * math.tau / 48, np.random.default_rng([seed, 6]).uniform(0, math.tau, 4)
    edge = radius * (1 + sum(k * np.sin(n * a + s) for n, k, s in zip((2, 3, 5, 8), (0.16, 0.10, 0.09, 0.05), start)))
    return moved(loft([np.column_stack([share * edge * np.cos(a), share * edge * np.sin(a), np.full(48, z)]) for share, z in ((1.0, 0.0), (1.0, 0.0012), (0.94, 0.0030), (0.72, 0.0036), (0.35, 0.0062))]), at)


def small_barrels(seed=0) -> Piece:
    """Three upright barrels, with thick candles on one of them."""
    m = Making()
    kinds = [("wine_barrel_01", None), ("wooden_barrels_01", "wooden_barrels_01_barrel01"), ("wooden_barrels_01", "wooden_barrels_01_barrel02")]
    for i, (x, y) in enumerate(((-0.26, 0.26), (0.24, 0.27), (-0.02, 0.72))[: 3 - seed % 2]):
        name, part = kinds[(i + seed) % 3 if i else 0]
        m.model(scan(name, (0.45, 0.45, 0.62), only=part, back=False), (x, y, 0), 1.3 * i + 2.1 * seed + 0.4)
        m.solid(x - 0.19, x + 0.19, y - 0.19, y + 0.19, 0, 0.62)
    lid = 0.5955
    for x, y, high, r in ((-0.26, 0.26, 0.19, 0.030), (-0.18, 0.21, 0.10, 0.024)):
        m.add(WAX, _puddle((x, y, lid - 0.001), 1.9 * r, seed + round(100 * r)))
        m.candle(x, y, lid, high, r)
    m.solid(-0.30, -0.15, 0.18, 0.30, 0.62, 0.79)
    m.glows.append(shine((-0.24, 0.24, 0.94), 95.0, CANDLE, 0.012))
    return m.piece("barrels", 0.95, 0.95)


# ---------------------------------------------------------------- the parlour, under dust sheets


def covered_sofa(seed=0, wide=1.85) -> Piece:
    m = Making()
    x = wide / 2
    m.model(fallen("sofa", LINEN, LINEN_DIRTY, seed, seed % 2 > 0))
    m.solid(-x, x, 0, 0.88, 0, 0.46)
    m.solid(-x + 0.05, x - 0.05, 0, 0.29, 0.46, 0.92)
    for s in (1, -1):
        m.solid(*sorted((s * x, s * (x - 0.27))), 0.05, 0.86, 0.46, 0.64)
    return m.piece("sofa under a sheet", wide, 0.9)


def covered_chair(seed=0) -> Piece:
    m = Making()
    m.model(fallen("chair", LINEN, LINEN_DIRTY, seed, seed % 2 > 0))
    m.solid(-0.42, 0.42, 0, 0.83, 0, 0.50)
    m.solid(-0.34, 0.34, 0, 0.27, 0.50, 1.04)
    for s in (1, -1):
        m.solid(*sorted((s * 0.42, s * 0.20)), 0.05, 0.80, 0.50, 0.68)
    return m.piece("armchair under a sheet", 0.84, 0.83)


def covered_figure(seed=0, high=1.82) -> Piece:
    """Something tall under a sheet. It is a lamp. Surely."""
    m = Making()
    m.model(fallen("figure", LINEN, LINEN_DIRTY, seed, seed % 2 > 0))
    m.solid(-0.25, 0.25, 0.07, 0.57, 0, 0.60)
    m.solid(-0.19, 0.19, 0.14, 0.50, 0.60, high)
    return m.piece("something under a sheet", 0.6, 0.64)


def covered_table(seed=0, wide=0.80) -> Piece:
    """A low cabinet under a cloth. Goods can stand on it."""
    m = Making()
    x, d, h = wide / 2, 0.46, 0.74
    m.model(fallen("table", LINEN, LINEN_DIRTY, seed, seed % 2 > 0, h))
    m.solid(-x, x, 0, d, 0, h)
    m.spots.append(Spot((0, d - 0.17, h), "medium"))
    return m.piece("table under a cloth", wide, d)


def _rosette(radius: float, petals=8, deep=0.008) -> Mesh:
    """A carved flower on something that looks along y."""
    r, a = np.linspace(0, 1, 15)[:, None], np.arange(12 * petals)[None] * math.tau / (12 * petals)
    leaf = np.abs(np.cos(petals * a / 2)) ** 0.5
    high = deep * (0.30 + 0.70 * leaf) * np.sin(math.pi * np.clip((r - 0.18) / 0.82, 0, 1)) ** 0.6
    high = np.where(r < 0.25, deep * (0.55 + 0.75 * np.sqrt(np.clip(1 - (r / 0.25) ** 2, 0, 1))), high)
    out = radius * r * (0.80 + 0.20 * leaf)
    return net(np.stack([out * np.cos(a), high, out * np.sin(a)], axis=2), True)


def _looking_glass(m: Making, outline, y, seed=0) -> None:
    """An old mirror. Along its edges the silver has come off in spots."""
    m.add(MIRROR, tiled([outline], depth=y))
    p, rng = even(outline, 0.004, True), np.random.default_rng([seed, 4])
    at = p[rng.integers(len(p), size=170)]
    way, far = p.mean(axis=0) - at, rng.exponential(0.013, len(at))
    at = at + way / np.linalg.norm(way, axis=1, keepdims=True) * far[:, None]
    a = np.arange(11) * math.tau / 11
    ring_ = np.column_stack([np.cos(a), np.sin(a)])
    m.add(BLIND, tiled([p_ + ring_ * (r * rng.uniform(0.55, 1.2, 11))[:, None] * (1, rng.uniform(0.7, 1.8)) for p_, r in zip(at, 0.0068 * np.exp(-far / 0.02) * rng.uniform(0.25, 1.0, len(at)))], depth=y + 0.0004), cap=False)


def marble_mantel() -> Piece:
    """A cold fireplace with a big mirror."""
    m = Making()
    w, d, h = 0.78, 0.34, 1.08
    face, inner = d - 0.05, w - 0.26
    for s in (1, -1):
        a, b = sorted((s * w, s * inner))
        flat = sorted((s * (w - 0.014), s * (inner + 0.044)))
        m.add(STATUARY, _slab(a, b, 0, face - 0.012, 0.0, 0.990), moved(prism(fluted(*flat, 0.040, 5, 0.0085), 0.200, 0.780), (0, face - 0.040, 0)), cased(*sorted((s * w, s * (inner + 0.014))), 0, face, [(0.014, 0.0), (0.014, 0.128), (0.011, 0.138), (0.004, 0.144), (0.002, 0.152), (0.002, 0.160), (-0.004, 0.166)]))
        m.add(STATUARY, *(_slab(*flat, 0.1, face, *z, 0.0015) for z in ((0.150, 0.202), (0.778, 0.815))), cased(*flat, 0.1, face - 0.004, [(0.0, 0.800), (0.007, 0.803), (0.009, 0.809), (0.007, 0.815), (0.0, 0.818)]))
        m.add(STATUARY, _slab(*flat, 0.1, face, 0.822, 0.980, 0.002), moved(edging(box_of(*(flat - 0.012 * np.array([-1, 1])), 0.834, 0.968), FILLET, closed=True), (0, face - 0.001, 0)), moved(_rosette(0.052, 10, 0.013), (sum(flat) / 2, face - 0.001, 0.901)))
        m.solid(a, b, 0, face, 0, h - 0.06)
    m.box(STATUARY, -inner - 0.05, inner + 0.05, 0, face - 0.012, 0.745, 0.990)
    m.add(STATUARY, moved(foliage(0.93, 0.112, 0.011), (0, face - 0.013, 0.826)), moved(_rosette(0.046, 12, 0.015), (0, face - 0.012, 0.884)))
    m.solid(-w, w, 0, face, 0.74, h - 0.06)
    m.add(STATUARY, cased(-w, w, 0, face, [(-0.008, 0.978), (0.004, 0.982), (0.008, 0.990), (0.006, 0.998), (0.014, 1.003), (0.026, 1.010), (0.034, 1.020), (0.036, 1.030), (0.046, 1.032), (0.050, 1.038), (0.0505, 1.052), (0.050, 1.068), (0.046, 1.076), (0.040, h)]))
    m.solid(-w - 0.05, w + 0.05, 0, d, h - 0.06, h)
    around = [(-inner, 0.0), (-inner, 0.745), (inner, 0.745), (inner, 0.0)]
    m.add(STATUARY, edging(around, [(-0.001, face - 0.04), (-0.001, face + 0.004), (0.005, face + 0.010), (0.014, face + 0.009), (0.021, face + 0.003), (0.034, face), (0.040, face - 0.013)]))
    m.add(AGED, edging(around, [(-0.026, face - 0.055), (-0.026, face - 0.018), (-0.020, face - 0.012), (-0.008, face - 0.010), (0.0, face - 0.012)]))
    # Fire bricks inside, black from all the winters before
    walls = [(brickwork(-inner, inner, 0.012, 0.75, 1), (0, 0.050, 0), 0.0), (brickwork(0, face - 0.075, 0.012, 0.75, 2), (inner - 0.014, 0.050, 0), ACROSS), (brickwork(0, face - 0.075, 0.012, 0.75, 3), (0.014 - inner, face - 0.025, 0), -ACROSS)]
    m.model(sooty([moved(mesh, at, yaw) for wall, at, yaw in walls for mesh in wall], 7))
    m.add(SOOT[-1], _slab(-inner, inner, 0, 0.042, 0, 0.76), _slab(-inner, inner, 0.03, face - 0.02, 0.742, 0.750), *(_slab(*sorted((s * inner, s * (inner - 0.006))), 0.03, face - 0.02, 0, 0.75) for s in (1, -1)))
    m.box(MARBLE_DARK, -w - 0.02, w + 0.02, 0, d + 0.22, 0, 0.012, 0.002)
    m.solid(-inner, inner, 0, 0.05, 0, 0.76)
    # A fan of pleated brass stands before it in summer
    t, r = np.linspace(-1.53, 1.53, 61), np.linspace(0.050, 0.386, 8)[:, None]
    odd = np.arange(61) % 2
    fan = np.stack([r * (1 - 0.016 * odd) * np.sin(t), 0.182 + (2 * odd - 1) * np.interp(r, (0.050, 0.386), (0.002, 0.0135)), 0.012 + r * (1 - 0.016 * odd) * np.cos(t)], axis=2)
    m.add(AGED, sheet(fan, 0.0010), tube(fan[-1], 0.0021, 7), moved(_rosette(0.062, 14, 0.016), (0, 0.194, 0.040)), cased(-0.165, 0.165, 0.150, 0.214, [(0.004, 0.012), (0.006, 0.016), (0.004, 0.022), (-0.006, 0.026), (-0.012, 0.034)], True), cap=False)
    m.solid(-0.42, 0.42, 0.10, 0.26, 0, 0.40)
    free = _frame(m, 1.115, 1.150, 1.785, False, 0.068)
    _looking_glass(m, free, 0.012, 3)
    for at, high in ((-0.62, 0.20), (-0.52, 0.12), (0.55, 0.16), (0.65, 0.09)):
        m.lathe(AGED, [(0.030, 0.0), (0.043, 0.001), (0.046, 0.005), (0.045, 0.008), (0.036, 0.005), (0.026, 0.005), (0.024, 0.009), (0.0235, 0.022), (0.0250, 0.024), (0.0250, 0.026), (0.0215, 0.026)], at, 0.19, h, 40, False)
        m.add(AGED, moved(pipe([(0.044, 0, 0.006), (0.062, 0, 0.012), (0.066, 0, 0.026), (0.046, 0, 0.030), (0.040, 0, 0.012)], 0.0022, 0.006, 8), (at, 0.19, h), 0.7 + 9 * at))
        m.candle(at, 0.19, h + 0.005, high, 0.021)
    m.glows += [shine((-0.56, 0.22, h + 0.30), 75.0, CANDLE, 0.012), shine((0.59, 0.22, h + 0.27), 60.0, CANDLE, 0.012)]
    return m.piece("mantel with a mirror", 1.66, 0.56)


def chess_table() -> Piece:
    """A game that nobody has finished. One piece stands on it that is worth taking."""
    m = Making()
    s, h = 0.31, 0.68
    m.add(MAHOGANY, moved(cased(-s, s, -s, s, [(-0.018, h - 0.032), (-0.017, h - 0.027), (-0.010, h - 0.024), (-0.004, h - 0.018), (-0.003, h - 0.015), (0.0, h - 0.013), (0.0, h - 0.004), (-0.0035, h)], True), (0, s, 0)))
    m.add(MAHOGANY, moved(cased(-s + 0.045, s - 0.045, -s + 0.045, s - 0.045, [(-0.003, h - 0.072), (0.003, h - 0.069), (0.003, h - 0.063), (0.0, h - 0.060), (0.0, h - 0.031)], True), (0, s, 0)))
    m.solid(-s, s, 0, 2 * s, h - 0.045, h)
    m.add(MAHOGANY_LIT, moved(cased(-0.262, 0.262, -0.262, 0.262, [(0.0, h - 0.001), (0.0, h + 0.0005), (-0.0005, h + 0.0008)], True), (0, s, 0)))
    m.add(EBONY, moved(cased(-0.2245, 0.2245, -0.2245, 0.2245, [(0.0, h - 0.001), (0.0, h + 0.0015), (-0.0008, h + 0.0021)], True), (0, s, 0)))
    dark, light = [], []
    for i in range(8):
        for j in range(8):
            (light if (i + j) % 2 else dark).append(box_of(-0.2197 + 0.055 * i, -0.1653 + 0.055 * i, s - 0.2197 + 0.055 * j, s - 0.1653 + 0.055 * j))
    m.add(BOXWOOD, tiled(light, depth=h + 0.0026, lying=True))
    m.add(EBONY, tiled(dark, depth=h + 0.0026, lying=True))
    line = curve([(0.044, 0.108), (0.049, 0.112), (0.049, 0.128), (0.037, 0.136), (0.030, 0.150), (0.034, 0.175), (0.052, 0.220), (0.060, 0.255), (0.054, 0.290), (0.036, 0.325), (0.026, 0.345), (0.034, 0.352), (0.034, 0.362), (0.026, 0.370), (0.023, 0.400), (0.027, 0.500), (0.036, 0.540), (0.044, 0.552), (0.044, 0.564), (0.034, 0.572), (0.060, 0.582), (0.095, 0.592), (0.112, 0.600), (0.112, h - 0.062)], 70)
    m.add(MAHOGANY, moved(lathe([(0, 0.108), *line, (0, h - 0.062)], 40), (0, s, 0)))
    leg = np.vstack([curve([(0.026, 0.205), (0.062, 0.200), (0.104, 0.168), (0.146, 0.108), (0.187, 0.055), (0.216, 0.042), (0.233, 0.031), (0.235, 0.012), (0.226, 0.0)], 30), curve([(0.202, 0.0), (0.193, 0.014), (0.168, 0.031), (0.128, 0.068), (0.092, 0.112), (0.060, 0.135), (0.026, 0.140)], 22)])
    m.add(MAHOGANY, *(moved(sawn(leg, -0.016, 0.016, 0.005), (0, s, 0), a - ACROSS) for a in np.arange(3) * math.tau / 3 + 0.5))
    m.solid(-0.10, 0.10, s - 0.10, s + 0.10, 0, h - 0.045)
    m.solid(-0.20, 0.20, s - 0.20, s + 0.20, 0, 0.12)
    man = lambda name, high: lighter(scan("chess_set", (None, None, high), only=f"piece_{name}", back=False, tint="33231a", rough=0.35), 0.0022)
    for name, high, i, j, turn in (("rook_black_01", 0.049, 0, 0, 0.0), ("king_black", 0.076, 3, 0, 0.0), ("knight_black_01", 0.060, 1, 2, 0.6), ("pawn_black_01", 0.043, 5, 1, 0.0), ("pawn_black_01", 0.043, 2, 1, 0.0)):
        m.model(man(name, high), (-0.1925 + 0.055 * i, s - 0.1925 + 0.055 * j, h + 0.0026), turn)  # what is left of the black ones
    m.model(placed(man("pawn_black_01", 0.043), (-0.150, s + 0.075, h + 0.0140), 2.3, 0, ACROSS))
    m.spots.append(Spot((0.055, 2 * s - 0.20, h + 0.0026), "tiny"))
    return m.piece("chess table", 0.62, 0.62)


# ---------------------------------------------------------------- the bedroom


def _spindle(line, sides=32) -> Mesh:
    """Something slender that was turned, with a smooth outline."""
    p = curve(line, 2 * len(line))
    return lathe([(0, p[0, 1]), *p, (0, p[-1, 1])], sides)


def _reeded(line, reeds: int, deep, sides=144) -> Mesh:
    """Turned, and with reeds cut into it where `deep` is not 0. `line` and `deep` go up together."""
    line, a = np.asarray(line, dtype=float), np.arange(sides) * math.tau / sides
    r = line[:, :1] - np.asarray(deep, dtype=float)[:, None] * (1 - np.abs(np.sin(reeds * a / 2)))
    return net(np.stack([r * np.cos(a), r * np.sin(a), np.repeat(line[:, 1:], sides, axis=1)], axis=2), True)


def _pillow(m: Making, colour: Paint, wide, long, high, at, yaw=0.0, roll=0.0, seed=0, cord: Paint | None = None) -> None:
    grid = pillow(wide, long, high, seed)[::2, ::2]
    m.model(placed([spread(grid, colour), spread(grid * (1, 1, -0.55), colour, True)], at, yaw, 0, roll))
    if cord:
        edge = np.vstack([grid[:-1, 0], grid[-1, :-1], grid[:0:-1, -1], grid[0, ::-1]])
        m.model(placed([Part(tube(edge[::3], 0.0042, 8), cord)], at, yaw, 0, roll))


def _over(far, r):
    """How far in from an edge with this radius cloth lies that reaches so far beyond it, and how far down."""
    turn = np.clip((far + r) / r, 0, ACROSS)
    return np.minimum(far, -r) + r * np.sin(turn), r * (1 - np.cos(turn)) + np.maximum(far + r - r * ACROSS, 0)


def _over_bed(y0, y1, half, z, hang, colour: Paint, seed=0) -> Part:
    """A strip of cloth that lies across a mattress and hangs down at both sides."""
    t, v = np.linspace(-1, 1, 91) * (half + hang), np.linspace(0, 1, 15)[:, None]
    x, down = _over(np.abs(t) - half, 0.055)
    grid = np.stack([np.sign(t) * (half + x) + 0 * v, y0 + (y1 - y0) * v + 0.006 * np.sin(5 * t + seed), z - down - 0.020 * np.abs(2 * v - 1) ** 6], axis=2)
    rough = humps(grid.reshape(-1, 3), 0.16, seed, 3).reshape(grid.shape[:2])
    side = np.clip(down / 0.05, 0, 1)
    grid += np.stack([np.sign(t) * side * (0.006 * rough + 0.007 * np.sin(22 * (y0 + v) + 3)), 0 * rough, (1 - side) * 0.0045 * rough], axis=2)
    return spread(grid, colour, True)


def _quilt(colour: Paint, cord: Paint, seed=0) -> Model:
    """A thick quilt of satin on a bed, stitched in diamonds. It hangs down at both sides, and is tucked in at the foot."""
    half, end = 0.768, 1.988
    s, t = np.meshgrid(np.linspace(-1, 1, 137) * (half + 0.275), np.linspace(0.590, end + 0.270, 109))
    (x, side), (y, foot) = _over(np.abs(s) - half, 0.070), _over(t - end, 0.070)
    p = np.stack([np.sign(s) * (half + x), end + y, 0.578 - np.maximum(side, foot)], axis=2)
    flat = np.stack([s, t, 0 * s], axis=2).reshape(-1, 3)
    bumps = lambda wide, more: humps(flat, wide, seed + more, 2).reshape(s.shape)
    puff = 0.019 * np.abs(np.sin(math.pi * (s + t) / 0.23) * np.sin(math.pi * (s - t) / 0.23)) ** 0.45 + 0.009 * bumps(0.40, 0) + 0.0035 * bumps(0.07, 1)
    puff -= 0.022 * np.exp(-(((s - 0.34) / 0.24) ** 2) - ((t - 1.15) / 0.30) ** 2)  # somebody has sat there
    puff *= np.clip((half + 0.275 - np.abs(s)) / 0.03, 0.25, 1) * ~((side > 0.02) & (foot > 0.02))
    p += normals_of(p, True) * puff[..., None]
    return [spread(p, colour, True), Part(join(*(tube(p[:92:2, k], 0.0055, 8) for k in (0, -1))), cord)]


def four_poster(cloth=BURGUNDY, cover=SATIN) -> Piece:
    m = Making()
    x, d = 0.78, 2.05
    shaft = [(0.030, 0.790), (0.031, 0.830), (0.0305, 1.10), (0.027, 1.55), (0.0225, 1.930), (0.0215, 1.960)]
    lower = [(0.026, 0.0), (0.036, 0.010), (0.040, 0.036), (0.034, 0.060), (0.028, 0.072), (0.036, 0.084), (0.036, 0.100)]
    urn = [(0.036, 0.385), (0.041, 0.396), (0.038, 0.410), (0.027, 0.424), (0.029, 0.440), (0.041, 0.500), (0.0445, 0.560), (0.041, 0.606), (0.028, 0.652), (0.024, 0.672), (0.034, 0.684), (0.036, 0.698), (0.030, 0.712), (0.024, 0.726), (0.028, 0.748), (0.036, 0.762), (0.034, 0.780), (0.030, 0.792)]
    upper = [(0.0215, 1.955), (0.031, 1.966), (0.032, 1.980), (0.024, 1.994), (0.021, 2.010), (0.026, 2.060), (0.034, 2.105), (0.030, 2.126), (0.040, 2.140), (0.040, 2.200)]
    for sx in (1, -1):
        for y in (0.045, d - 0.045):
            at = (sx * (x - 0.004), y, 0)
            m.add(MAHOGANY, *(moved(_spindle(line, 36), at) for line in (lower, urn, upper)), moved(_reeded(even(shaft, 0.03), 12, [0, 0, *[0.0032] * (len(even(shaft, 0.03)) - 4), 0, 0], 96), at))
            m.box(MAHOGANY, at[0] - 0.041, at[0] + 0.041, y - 0.041, y + 0.041, 0.100, 0.386, 0.004)
            for way in ((sx, 0, 0), (0, 1, 0)) if y > 1 else ((sx, 0, 0),):  # a rosette where the rails are screwed to it
                m.add(BRASS, put(turned([(0, 0), (0.017, 0), (0.017, 0.0015), (0.012, 0.0045), (0.009, 0.0035), (0.006, 0.0060), (0, 0.0068)], 24), np.add(at, np.multiply(way, 0.041)) + (0, 0, 0.265), way))
            m.solid(sx * x - 0.045, sx * x + 0.045, y - 0.045 + (0.005 if y > 1 else -0.005), y + 0.045 + (0.005 if y > 1 else -0.005), 0, 2.20)
        rail = [(0.0, 0.170), (0.014, 0.170), (0.017, 0.182), (0.012, 0.192), (0.012, 0.322), (0.017, 0.332), (0.021, 0.346), (0.015, 0.360), (0.0, 0.360)]
        m.add(MAHOGANY, moved(moulding(rail, -d / 2 + 0.085, d / 2 - 0.085), (sx * (x - 0.034), d / 2, 0), -sx * ACROSS))
    m.add(MAHOGANY, moulding([(d - 0.066 + out, z) for out, z in rail], -x + 0.036, x - 0.036), _slab(-x + 0.03, x - 0.03, 0.06, d - 0.06, 0.20, 0.30))
    # The head of the bed: boards, three fields and carving under a bow
    bow = curve([(-0.735, 1.185), (-0.690, 1.232), (-0.560, 1.262), (-0.420, 1.312), (-0.250, 1.428), (-0.110, 1.492), (0, 1.508), (0.110, 1.492), (0.250, 1.428), (0.420, 1.312), (0.560, 1.262), (0.690, 1.232), (0.735, 1.185)], 61)
    m.add(MAHOGANY, moved(upright([(-0.735, 0.30), (0.735, 0.30), *bow[::-1]], 0.015), (0, 0.024, 0)), edging(bow[::-1], [(-0.020, 0.036), (-0.020, 0.046), (-0.012, 0.056), (0.0, 0.060), (0.010, 0.054), (0.016, 0.044), (0.016, 0.004)]))
    for a, b in ((-0.700, -0.262), (-0.232, 0.232), (0.262, 0.700)):
        m.add(MAHOGANY_LIT, framed(FIELDED, a, b, 0.640, 1.165, 0.039))
    m.add(MAHOGANY_LIT, moved(foliage(0.68, 0.150, 0.013), (0, 0.040, 1.225)))
    # What one sleeps in: mattress, sheet and pillows, and a heavy cover that somebody has turned down
    m.add(LINEN, _slab(-0.742, 0.742, 0.055, 0.600, 0.300, 0.565, 0.06), _slab(-0.742, 0.742, 0.300, d - 0.075, 0.300, 0.530, 0.06))
    m.model([*_quilt(cover, THREAD, 3), _over_bed(0.465, 0.700, 0.792, 0.620, 0.205, LINEN, 2)])
    for s in (1, -1):
        _pillow(m, LINEN, 0.66, 0.44, 0.125, (s * 0.360, 0.292, 0.600), 0.03 * s, 0.10, 4 + s)
        _pillow(m, LINEN, 0.64, 0.42, 0.120, (s * 0.355, 0.170, 0.800), -0.04 * s, 1.18, 8 + s)
    _pillow(m, cloth, 0.40, 0.38, 0.100, (-0.150, 0.330, 0.805), 0.10, 1.02, 3, THREAD)
    _pillow(m, cloth, 0.36, 0.34, 0.095, (0.235, 0.390, 0.785), -0.22, 0.92, 5, THREAD)
    # The canopy, with bows of cloth on three sides, and curtains at the posts
    m.add(cloth, curtain(-x + 0.05, x - 0.05, 0.012, 0.55, 2.190, 17, 0.011), _slab(-x, x, 0.004, d, 2.188, 2.194))
    m.add(MAHOGANY, cased(-x - 0.032, x + 0.032, 0, d + 0.008, cornice(2.186, 2.278, 0.034)))
    m.add(GILT, cased(-x - 0.032, x + 0.032, 0, d + 0.008, [(0.0, 2.182), (0.005, 2.184), (0.007, 2.189), (0.005, 2.194), (0.0, 2.196)]))
    for long, at, turn in ((2 * x + 0.04, (0, d - 0.004, 0), 0.0), (d - 0.02, (x + 0.016, d / 2, 0), -ACROSS), (d - 0.02, (-x - 0.016, d / 2, 0), ACROSS)):
        side, count = Making(), 3 if turn == 0 else 4
        side.add(cloth, curtain(-long / 2, long / 2, 0.004, 2.030, 2.188, round(long / 0.055), 0.0055), cap=False)
        ends = np.linspace(-long / 2, long / 2, count + 1)
        for i in range(count):
            hung, edge = _swag(ends[i] + 0.003, ends[i + 1] - 0.003, 0.012 + 0.004 * (i % 2), 2.186, 0.115, 4)
            side.add(cloth, hung, cap=False)
            _fringe(side, edge, 0.030)
        m.put(side, at, turn)
    for sx in (1, -1):
        for y0, y1 in ((0.075, 0.500), (d - 0.075, d - 0.500)):
            m.add(cloth, moved(curtain(y0, y1, 0.0, 0.035, 2.170, 7, 0.021, 0.36), (sx * (x + 0.012), 0, 0), ACROSS), cap=False)
            a, middle = np.linspace(0, math.tau, 26), y0 + math.copysign(0.085, y1 - y0)
            m.add(THREAD, tube(np.column_stack([sx * (x + 0.012) + 0.034 * np.cos(a), middle + 0.094 * np.sin(a), 1.05 + 0.030 * np.sin(a) * math.copysign(1, y1 - y0)]), 0.0075, 10), cap=False)
            m.add(THREAD, *(moved(full([(0.003, 0.0), (0.015, 0.004), (0.012, 0.055), (0.008, 0.063), (0.011, 0.072), (0.008, 0.084), (0.003, 0.090), (0.003, 0.130)], False, 16), (sx * (x + 0.050), middle + dy, 0.920 + dz)) for dy, dz in ((0.004, 0.0), (0.026, 0.018))))
    m.solid(-x, x, 0, d, 0, 0.62)
    m.solid(-x, x, 0, 0.06, 0.62, 1.54)
    return m.piece("four-poster bed", 1.65, 2.1)


def dressing_table() -> Piece:
    """With three mirrors and two small lamps."""
    m = Making()
    x, d, h = 0.56, 0.46, 0.76
    y, low = d - 0.047, h - 0.030
    m.add(MAHOGANY_LIT, moulded(2 * x, d, h, 0.030))
    m.solid(-x, x, 0, d, h - 0.03, h)
    for s in (1, -1):
        chest = [Part(join(_slab(-0.140, 0.140, 0.008, y, 0.10, low), cased(-0.148, 0.148, 0.004, y + 0.021, [(0.0, 0.086), (0.006, 0.088), (0.008, 0.096), (0.004, 0.106), (0.0, 0.112)])), MAHOGANY), *flanks(0.150, y, 0.108, low, MAHOGANY, MAHOGANY_LIT, stile=0.040), *front(-0.150, 0.150, y, 0.108, low, [(z, z + tall, 1, None) for z, tall in ((0.122, 0.196), (0.332, 0.196), (0.542, 0.172))], MAHOGANY, MAHOGANY_LIT, BRASS, stile=0.018)]
        m.model(chest, (s * (x - 0.17), 0, 0))
        foot = [(0.010, 0.0), (0.016, 0.006), (0.019, 0.020), (0.014, 0.034), (0.012, 0.042), (0.022, 0.056), (0.026, 0.072), (0.024, 0.090)]
        m.add(MAHOGANY, *(moved(full(foot, True, 24), (s * (x - 0.17) + a, b, 0)) for a in (-0.112, 0.112) for b in (0.045, y - 0.020)))
        m.solid(*sorted((s * (x - 0.02), s * (x - 0.32))), 0, d - 0.02, 0, h - 0.03)
    m.model(front(-x + 0.32, x - 0.32, y - 0.030, h - 0.130, low, [(h - 0.119, low - 0.009, 1, None)], MAHOGANY, MAHOGANY_LIT, BRASS, stile=0.012))
    m.box(MAHOGANY, -x + 0.32, x - 0.32, 0.012, y - 0.031, h - 0.122, low)
    m.model(scan("ornate_mirror_01", (0.445, 0.026, 0.690)), (0, 0.052, h + 0.004))
    m.add(MAHOGANY, cased(-0.150, 0.150, 0.030, 0.105, [(0.0, h), (0.006, h + 0.003), (0.006, h + 0.012), (0.0, h + 0.018)]))
    m.solid(-0.20, 0.20, 0.03, 0.10, h, h + 0.70)
    rim = [(-0.011, 0.0), (-0.011, 0.010), (-0.007, 0.015), (0.001, 0.017), (0.006, 0.013), (0.009, 0.015), (0.012, 0.010), (0.012, 0.0)]
    for s in (1, -1):
        glass, a, b, z = Making(), 0.112, 0.168, h + 0.262
        oval = disc(0, z, a, b, 72)
        glass.add(MIRROR, tiled([oval], depth=0.0065))
        glass.add(MAHOGANY, moved(upright(disc(0, z, a + 0.002, b + 0.002, 72), 0.004), (0, 0.0, 0)))
        glass.add(GILT, edging(oval[::-1], rim, closed=True), *(ellipsoid((0.0055, 0.0045, 0.0055), (1.055 * px, 0.0125, z + 1.04 * (pz - z)), 6, 10) for px, pz in oval[::3]))
        glass.add(GILT, moved(foliage(0.090, 0.036, 0.007), (0, 0.004, z + b + 0.004)))
        glass.lathe(BRASS, [(0.044, 0.0), (0.044, 0.004), (0.040, 0.008), (0.020, 0.012), (0.010, 0.022), (0.007, 0.034), (0.011, 0.044), (0.007, 0.054), (0.006, 0.082)], 0, 0, h, 36, False)
        m.put(glass, (s * 0.40, 0.080, 0), -0.42 * s)
        m.solid(*sorted((s * 0.27, s * 0.53)), 0.02, 0.14, h, h + 0.46)
        m.lathe(BRASS, [(0.032, 0.0), (0.032, 0.004), (0.029, 0.008), (0.014, 0.013), (0.007, 0.022), (0.006, 0.040), (0.010, 0.048), (0.006, 0.056), (0.006, 0.090), (0.014, 0.098), (0.023, 0.108), (0.025, 0.118), (0.022, 0.119)], s * 0.24, 0.13, h, 32, False)
        # A small tulip of milk glass with ribs. It is inside of its own light, all but the rim
        turn, tulip = np.linspace(0, math.tau, 61), curve([(0.012, 0.118), (0.020, 0.122), (0.0265, 0.131), (0.0280, 0.143), (0.0258, 0.155), (0.0262, 0.163), (0.0300, 0.170), (0.0350, 0.174)], 13)
        ribs = np.interp(tulip[:, 1:], (0.120, 0.135, 0.174), (0.0, 0.0008, 0.0024)) * np.cos(12 * turn)
        for wall, light in ((0.0, 2.6), (0.0014, 3.4)):  # from outside and from inside
            r = tulip[:, :1] - wall + ribs
            glass = np.stack([s * 0.24 + r * np.cos(turn), 0.13 + r * np.sin(turn), h + tulip[:, 1:] + 0.7 * ribs], axis=2)
            m.add(paint("ffd9ac", rough=0.35, glow=light), net(glass[:, ::-1] if wall else glass), cap=False)
        m.glows.append(shine((s * 0.24, 0.13, h + 0.142), 75.0, (1.0, 0.72, 0.58), 0.030))
        m.solid(s * 0.24 - 0.025, s * 0.24 + 0.025, 0.105, 0.155, h, h + 0.17)
    lace = np.array(disc(0, 0.0, 0.170, 0.085, 160)) * (1 + 0.045 * np.abs(np.cos(np.arange(160) * math.tau / 160 * 13)))[:, None]
    m.add(LINEN, _strewn(lace, [(0, 0.285, 0, 1)], h + 0.0008), *(_ribbon(share * lace + (0, 0.285), 0.0018, h + 0.0010, True) for share in (0.96, 0.86, 0.55)))
    m.spots += [Spot((-0.36, d - 0.15, h), "tiny"), Spot((0.36, d - 0.15, h), "tiny")]
    return m.piece("dressing table", 1.12, d)


def stool(cloth=BURGUNDY, high=0.46, wide=0.50) -> Piece:
    """A low bench with a cushion. Goods can stand on it."""
    m = Making()
    x, d = wide / 2, 0.38
    m.add(MAHOGANY, cased(-x + 0.010, x - 0.010, 0.010, d - 0.010, [(0.0, high - 0.106), (0.005, high - 0.103), (0.006, high - 0.096), (0.0, high - 0.090), (0.0, high - 0.062), (0.006, high - 0.058), (0.006, high - 0.050), (0.0, high - 0.046)], True))
    m.add(cloth, cushion(x - 0.004, d / 2 - 0.004, 0.0275, (0, d / 2, high - 0.0275), 72))
    across, along = np.arange(-x + 0.022, x - 0.015, 0.0185), np.arange(0.022, d - 0.015, 0.0185)
    _nails(m, [(a, y, high - 0.040) for a in across for y in (0.002, d - 0.002)] + [(sx * (x - 0.002), b, high - 0.040) for b in along for sx in (1, -1)])
    for s in (1, -1):
        for y in (0.045, d - 0.045):
            m.lathe(MAHOGANY, [(0.012, 0.0), (0.018, 0.012), (0.019, 0.030), (0.012, 0.048), (0.013, 0.070), (0.021, 0.150), (0.023, 0.200), (0.014, 0.225), (0.022, 0.240), (0.022, 0.252), (0.013, 0.262), (0.020, 0.300), (0.022, high - 0.100)], s * (x - 0.045), y)
            m.solid(s * (x - 0.045) - 0.022, s * (x - 0.045) + 0.022, y - 0.022, y + 0.022, 0, high - 0.09)
    m.add(MAHOGANY, *(tube([(s * (x - 0.045), 0.045, 0.245), (s * (x - 0.045), d - 0.045, 0.245)], 0.0085, 12) for s in (1, -1)), tube([(-x + 0.045, d / 2, 0.245), (x - 0.045, d / 2, 0.245)], 0.0085, 12))
    m.solid(-x, x, 0, d, high - 0.09, high)
    m.spots.append(Spot((0, d / 2, high), "medium"))
    return m.piece("stool", wide, d)


def wardrobe() -> Piece:
    """One of its doors stands ajar."""
    m = Making()
    x, d, h = 0.62, 0.54, 2.04
    y = d - 0.048
    for i, a in enumerate(np.linspace(-x + 0.02, x - 0.02, 9)[:-1]):
        m.box(OAK_BLACK if i % 2 else OAK, a, a + (2 * x - 0.04) / 8 - 0.0015, 0.002, 0.014, 0.10, h - 0.02)
    m.box(MAHOGANY, -0.013, 0.013, 0.014, y - 0.004, 0.13, h - 0.03)
    m.box(OAK_BLACK, -x + 0.02, x - 0.02, 0.014, y, 0.108, 0.130)
    m.model(flanks(x, y, 0.10, h - 0.02, MAHOGANY, MAHOGANY_LIT, stile=0.070, shares=(0.42, 0.58)))
    m.box(MAHOGANY, -x, x, y, y + 0.021, 0.095, 0.150)
    m.box(MAHOGANY, -x, x, y, y + 0.021, h - 0.055, h - 0.010)
    for a, b in ((-x, -x + 0.028), (x - 0.028, x), (-0.016, 0.016)):
        m.box(MAHOGANY, a, b, y, y + 0.021, 0.150, h - 0.055)
    m.add(MAHOGANY, plinth(-x, x, y + 0.021, 0.110, 0.016), cased(-x, x, 0, y + 0.021, cornice(h - 0.045, h + 0.060, 0.044)))
    # The closed door, with a mirror that has gone blind at its edges
    a, b, z0, z1, stile = -x + 0.030, -0.018, 0.153, h - 0.058, 0.070
    m.add(MAHOGANY, *(_slab(p, q, y + 0.001, y + 0.022, z0, z1) for p, q in ((a, a + stile), (b - stile, b))), *(_slab(a + stile, b - stile, y + 0.001, y + 0.022, *z) for z in ((z0, z0 + 0.085), (z1 - 0.075, z1))))
    hole = [(a + stile, z0 + 0.085), (b - stile, z0 + 0.085), (b - stile, z1 - 0.075), (a + stile, z1 - 0.075)]
    m.add(MAHOGANY_LIT, edging(hole, [(-0.002, 0.022 + y), (-0.002, 0.026 + y), (0.004, 0.028 + y), (0.010, 0.024 + y), (0.014, 0.012 + y), (0.016, 0.010 + y)], closed=True), cap=False)
    for low, top in ((hole[0][1], CUT), (CUT, hole[2][1])):
        m.add(MIRROR, tiled([box_of(a + stile, b - stile, low, top)], depth=y + 0.0105))
    m.add(BRASS, knob(b - stile / 2, y + 0.022, 1.000), *(hinge(a, y + 0.022, z) for z in (0.36, 1.68)))
    m.model(keyhole(b - stile / 2, y + 0.022, 0.945, BRASS, True))
    door = Making()
    door.model(cabinet_door(-0.578, 0.0, 0.0, z0, z1, MAHOGANY, MAHOGANY_LIT, 0.070, 0.021, (0.42, 0.58)))
    door.box(MAHOGANY, -0.570, -0.008, -0.004, 0.0005, z0 + 0.01, z1 - 0.01)
    door.add(BRASS, knob(-0.543, 0.021, 1.000), *(cylinder(0.005, 0.030, (0.003, 0.019, z), 12) for z in (0.36, 1.68)))
    door.model(keyhole(-0.543, 0.021, 0.945, BRASS))
    m.put(door, (x - 0.030, y + 0.001, 0), -0.55)
    # Clothes that nobody wears any more
    for i, (colour, low, folds, broad) in enumerate(((PLUM, 0.34, 6, 0.150), (FOREST, 0.52, 5, 0.165), (SHEET_DARK, 0.26, 8, 0.140), (WINE, 0.62, 5, 0.160), (BLACK_CLOTH, 0.46, 6, 0.155))):
        rows = [(low, 0.062, broad), (low + 0.25, 0.056, broad - 0.010), (1.05, 0.044, 0.118), (1.25, 0.042, 0.126), (1.46, 0.040, 0.168), (1.55, 0.034, 0.160), (1.605, 0.022, 0.110), (1.640, 0.015, 0.050), (1.655, 0.010, 0.030)]
        z, a, rng = np.linspace(low, rows[-1][0], 22), np.arange(80) * math.tau / 80, np.random.default_rng([i, 8])
        w, far = (np.interp(z, [row[0] for row in rows], [row[k] for row in rows])[:, None] for k in (1, 2))
        much, start = np.clip((1.45 - z) / 0.7, 0.06, 1)[:, None], rng.uniform(0, 6, 3)
        wave = np.cos(2 * folds * (a + 0.2 * np.sin(2 * a + start[0])) + start[1] + 1.2 * z[:, None]) * 0.24 + 0.12 * np.cos((folds + 3) * a + start[2])
        m.add(colour, moved(net(np.stack([w * (1 + 1.5 * much * wave) * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.8, far * (1 + 0.25 * much * wave) * np.sin(a), z[:, None] + 0.012 * np.sin(3 * a + start[0]) * (z[:, None] == low)], axis=2), True), (0.085 + 0.108 * i, 0.262, 0), rng.normal(0, 0.10)), cap=False)
        m.add(OAK_LIT, tube([(0.085 + 0.108 * i, 0.262 + b, 1.640 - 0.9 * b * b / 0.15) for b in np.linspace(-0.17, 0.17, 9)], 0.0065, 8))
        m.add(BRASS, pipe([(0.085 + 0.108 * i, 0.262, 1.640), (0.085 + 0.108 * i, 0.262, 1.700), (0.085 + 0.108 * i, 0.280, 1.725), (0.085 + 0.108 * i, 0.268, 1.757), (0.085 + 0.108 * i, 0.246, 1.745)], 0.0018, 0.012, 7))
    m.add(BRASS, tube([(0.014, 0.262, 1.744), (x - 0.016, 0.262, 1.744)], 0.0095, 14))
    m.add(MAHOGANY_LIT, moved(foliage(0.70, 0.120, 0.014), (0, d - 0.026, h + 0.064)))
    bow = curve([(-0.52, h + 0.060), (-0.44, h + 0.074), (-0.28, h + 0.130), (-0.12, h + 0.205), (0.0, h + 0.226), (0.12, h + 0.205), (0.28, h + 0.130), (0.44, h + 0.074), (0.52, h + 0.060)], 41)
    m.add(MAHOGANY, moved(upright(bow[::-1], 0.011), (0, d - 0.040, 0)), moved(edging(bow[::-1], [(-0.012, 0.0), (-0.012, 0.016), (-0.004, 0.022), (0.006, 0.018), (0.010, 0.0)]), (0, d - 0.036, 0)))
    m.solid(-x - 0.02, x + 0.02, 0, d, 0, h + 0.06)
    m.solids.append(Box((0.29, 0.02, 0.95), (x - 0.01 - 0.295 * math.cos(0.55) + 0.01, d - 0.05 + 0.295 * math.sin(0.55), 1.07), -0.55))
    return m.piece("wardrobe", 1.3, 0.85)


def folding_screen() -> Piece:
    """Three leaves of lacquer that stand in a zigzag, centred."""
    m = Making()
    wide, high = 0.52, 1.72
    panel = scan("chinese_screen_panels", (wide - 0.004, 0.030, high), only="chinese_screen_panels_a", back=False)
    corner, turn = np.array([-0.68, 0.16]), -0.55
    for i in range(3):
        leaf = Making()
        leaf.model(panel, (wide / 2, 0, 0), math.pi * (i % 2))
        if i:
            leaf.add(BRASS, *(cylinder(0.0055, 0.032, (0.0, 0.0, z), 12) for z in (0.30, 0.86, 1.42)))
        leaf.solid(0, wide, -0.02, 0.02, 0, high)
        m.put(leaf, (*corner, 0), turn)
        corner = corner + wide * np.array([math.cos(turn), math.sin(turn)])
        turn = -turn
    return m.piece("folding screen", 1.4, 0.4)


def trunk() -> Piece:
    """For long journeys by ship. Its lid is flat."""
    m = Making()
    x, d, h = 0.42, 0.46, 0.494
    canvas, trim, strap = real("rough_linen", "7b684c", rough=0.8, wide=0.35), real("brown_leather", "3a2618", rough=0.6, wide=0.35), real("brown_leather", "472c1a", rough=0.55, wide=0.3)
    y0, y1, seam = 0.012, d - 0.012, 0.372
    m.add(canvas, _slab(-x + 0.010, x - 0.010, y0, y1, 0.020, seam - 0.0015, 0.006), _slab(-x + 0.010, x - 0.010, y0, y1, seam + 0.0015, h, 0.006))
    bound = [(-0.028, 0.0006), (-0.027, 0.0024), (0.0, 0.0024), (0.0, -0.028), (-0.0005, -0.028)]  # leather around the edges, nailed down
    for z, up in ((h, 1), (0.020, -1), (seam + 0.0005, 0)):
        low, top = (z - 0.030, z + 0.0002) if up > 0 else (z - 0.0005, z + 0.030) if up < 0 else (z - 0.020, z + 0.020)
        m.add(trim, *(_slab(-x + 0.0085, x - 0.0085, a, b, low, top, 0.0008) for a, b in ((y0 - 0.0018, y0 + 0.004), (y1 - 0.004, y1 + 0.0018))), *(_slab(*sorted((s * (x - 0.0145), s * (x - 0.0080))), y0 - 0.0018, y1 + 0.0018, low, top, 0.0008) for s in (1, -1)))
        rows = [(z - 0.022,)] if up > 0 else [(z + 0.022,)] if up < 0 else [(z - 0.013,), (z + 0.013,)]
        nail = scaled(ellipsoid((1, 1, 1), rings=5, sides=9), (0.0036, 0.0036, 0.0022))
        for (height,) in rows:
            m.add(BRASS, *(put(nail, (a, y1 + 0.0018, height), (0, 1, 0)) for a in np.arange(-x + 0.030, x - 0.020, 0.030)), *(put(nail, (s * (x - 0.0078), b, height), (s, 0, 0)) for s in (1, -1) for b in np.arange(y0 + 0.020, y1 - 0.010, 0.030)))
    for s in (1, -1):
        m.add(trim, *(_slab(*sorted((s * (x - 0.0145), s * (x - 0.0080))), a, b, 0.05, h - 0.03, 0.0008) for a, b in ((y0 - 0.0018, y0 + 0.026), (y1 - 0.026, y1 + 0.0018))), _slab(*sorted((s * (x - 0.036), s * (x - 0.0083))), y1 - 0.004, y1 + 0.0018, 0.05, h - 0.03, 0.0008))
        # caps on the corners, a strap around all of it, and a handle on each side
        for b, way in ((y0 + 0.018, -1), (y1 - 0.018, 1)):
            m.add(BRASS, *(rounded_block((0.0225, 0.0225, 0.0225), 0.007, (s * (x - 0.0275), b - way * 0.001, z)) for z in (0.0395, h - 0.0218)))
            m.add(BRASS, *(put(nail, (s * (x - 0.0275) + a, y1 + 0.0036, z + c), (0, 1, 0)) for z in (0.0395, h - 0.0218) for a, c in ((-0.012, -0.012), (0.012, 0.012), (0.012, -0.012), (-0.012, 0.012)) if way > 0))
        at = s * 0.262
        band = [(y0 - 0.0045, 0.0165), (y0 - 0.0045, h + 0.0018), (y1 + 0.0045, h + 0.0018), (y1 + 0.0045, 0.0165), (y0 - 0.0045, 0.0165)]
        inside = [(y0 + 0.002, 0.0225), (y0 + 0.002, h - 0.004), (y1 - 0.002, h - 0.004), (y1 - 0.002, 0.0225), (y0 + 0.002, 0.0225)]
        m.add(strap, *(join(*(_slab(at - 0.019, at + 0.019, *sorted((p[0], r[0])), *sorted((p[1], r[1]))) for p, r in ((band[0], (inside[1][0], band[1][1])), ((band[0][0], inside[1][1]), band[2]), ((inside[2][0], inside[0][1]), band[2]), ((band[0][0], band[0][1]), (band[3][0], inside[0][1])))),) for _ in (0,)))
        m.add(BRASS, pipe([(at - 0.026, y1 + 0.0075, 0.285), (at + 0.026, y1 + 0.0075, 0.285), (at + 0.026, y1 + 0.0075, 0.322), (at - 0.026, y1 + 0.0075, 0.322)], 0.0022, 0.004, 8, closed=True), tube([(at, y1 + 0.0085, 0.322), (at, y1 + 0.0095, 0.287)], 0.0018, 8))
        m.add(strap, _slab(at - 0.017, at + 0.017, y1 + 0.0040, y1 + 0.0075, 0.205, 0.330, 0.0015), _slab(at - 0.021, at + 0.021, y1 + 0.0040, y1 + 0.0095, 0.248, 0.260, 0.0015))
        grip = [(s * (x - 0.006), 0.150, 0.300), (s * (x + 0.012), 0.165, 0.296), (s * (x + 0.020), 0.230, 0.290), (s * (x + 0.012), 0.295, 0.296), (s * (x - 0.006), 0.310, 0.300)]
        m.add(strap, tube(curve(grip, 17), [0.007, *[0.0095] * 15, 0.007], 12))
        m.add(BRASS, *(put(moved(rounded_block((0.013, 0.017, 0.002), 0.0015), (0, 0, 0.002)), (s * (x - 0.0085), b, 0.300), (s, 0, 0)) for b in (0.143, 0.317)))
    for words, long, at, up, turn, colour in (("HOTEL ROMA", 0.086, 0.165, 0.175, 0.09, "9a8a62"), ("CAIRO", 0.062, -0.105, 0.130, -0.14, "8f5b40"), ("PARIS", 0.056, -0.335, 0.240, 0.05, "6e7a78")):  # labels of the hotels where it has been
        label = join(*(_ribbon(np.multiply(share, box_of(-long / 2, long / 2, -0.026, 0.026)), 0.0012, 0.0004, True) for share in (0.95, 0.88)))
        for mesh, ink in ((board(-long / 2, long / 2, -0.001, 0, -0.026, 0.026), real("Paper001", colour, rough=0.9)), (moved(label, roll=-ACROSS), BLACK), (writing(words, 0.0095, (0, 0.0004, -0.005)), BLACK)):
            m.add(ink, moved(mesh, (at, y1 + 0.0008, up), lean=turn), cap=False)
    # The lock, and two bolts that hold the lid
    m.add(BRASS, _slab(-0.034, 0.034, y1 + 0.0010, y1 + 0.0050, 0.300, 0.366, 0.0015), _slab(-0.017, 0.017, y1 + 0.0040, y1 + 0.0085, 0.325, 0.415, 0.002), _slab(-0.028, 0.028, y1 + 0.0010, y1 + 0.0042, 0.390, 0.430, 0.0015), *(put(nail, (a, y1 + 0.0050, z), (0, 1, 0)) for a in (-0.027, 0.027) for z in (0.307, 0.359)))
    m.model(keyhole(0, y1 + 0.0085, 0.338, AGED))
    for at in (-0.150, 0.150):
        m.add(BRASS, _slab(at - 0.011, at + 0.011, y1 + 0.0010, y1 + 0.0040, 0.320, 0.366, 0.001), _slab(at - 0.011, at + 0.011, y1 + 0.0010, y1 + 0.0040, 0.380, 0.420, 0.001), _slab(at - 0.006, at + 0.006, y1 + 0.0038, y1 + 0.0085, 0.330, 0.412, 0.0015), moved(cylinder(0.0035, 0.013, sides=10), (at, y1 + 0.0075, 0.333), 0, ACROSS))
    m.solid(-x, x, 0, d, 0, h)
    m.spots.append(Spot((0, d - 0.18, h), "small"))
    return m.piece("trunk", 0.86, d)


def rocking_chair() -> Piece:
    """An old one, with a blanket over its back."""
    m = Making()
    m.model(scan("Rockingchair_01", (0.60, 0.86, 1.155), back=False), (0, -0.015, 0))
    m.solid(-0.27, 0.27, -0.42, 0.40, 0, 0.46)
    m.solid(-0.26, 0.26, -0.42, -0.20, 0.46, 1.17)
    for s in (1, -1):
        m.solid(s * 0.25 - 0.02, s * 0.25 + 0.02, -0.24, 0.24, 0.46, 0.64)
    return m.piece("rocking chair", 0.56, 0.9)


# ---------------------------------------------------------------- the music room


def _notes(m: Making, w, h, seed=0, at=(0.0, 0.0, 0.0), yaw=0.0, roll=0.0) -> None:
    """A sheet of music, upright and printed on both sides, that looks along y. Its edges have come forward a little."""
    rng = np.random.default_rng([seed, 17])
    ends = np.linspace(-0.43 * w, 0.43 * w, 9)
    ink = [box_of(-0.12 * w, 0.12 * w, 0.435 * h, 0.445 * h)] if seed % 2 else []
    for z in np.linspace(0.36, -0.40, 6) * h:
        ink += [box_of(a, b, z + 0.0022 * k, z + 0.0022 * k + 0.0006) for k in range(5) for a, b in zip(ends, ends[1:])]
        x = -0.38 * w
        while x < 0.41 * w:
            up = z + 0.0011 * rng.integers(-1, 9)
            ink += [disc(x, up, 0.0017, 0.0012, 8), box_of(x + 0.0012, x + 0.0018, up, up + 0.0085)]
            if rng.random() < 0.5:  # two of them are tied together
                ink += [disc(x + 0.009, up + 0.0011, 0.0017, 0.0012, 8), box_of(x + 0.0102, x + 0.0108, up + 0.001, up + 0.0085), box_of(x + 0.0012, x + 0.0108, up + 0.0070, up + 0.0085)]
                x += 0.009
            x += rng.uniform(0.007, 0.013)
    x = np.linspace(-w / 2, w / 2, 11)
    side = woven(np.array([(a, 0.0002, b) for a in x for b in (-h / 2, h / 2)]), 11, 2)
    for colour, mesh in ((PAGE, side), (BLACK, tiled(ink, depth=0.0005))):
        v, f = join(mesh, moved(mesh, yaw=math.pi))
        v = v + np.outer(rng.uniform(0.010, 0.022) * (2 * v[:, 0] / w) ** 2 + 0.004 * (v[:, 2] / h + 0.5) * v[:, 0] / w, (0, 1, 0))
        m.add(colour, moved((v, f), at, yaw, 0, roll), cap=False)


def _candlestick(m: Making, x, y, z, high) -> None:
    """A small one of brass, with its candle and a flame."""
    holder = [part for part in scan("brass_candleholders", (None, None, high), only="brass_candleholder_01", back=False) if "flame" not in part.colour.stuff]
    m.model(holder, (x, y, z))
    m.model(candle_flame(), (x, y, z + bounds(holder)[1][2] - 0.004))


def _twisted(m: Making, colour: Paint, x, y, z0, z1, r=0.018) -> None:
    """A thin column that winds upwards."""
    z = np.linspace(z0 + 0.03, z1 - 0.03, max(8, round((z1 - z0) / 0.010)))
    m.add(colour, tube(np.column_stack([x + 0.42 * r * np.cos(z * 68), y + 0.42 * r * np.sin(z * 68), z]), 0.62 * r, 10), cap=False)
    for end, way in ((z0, 1), (z1, -1)):
        line = [(1.15 * r, 0.0), (1.15 * r, 0.012), (0.80 * r, 0.018), (1.05 * r, 0.026), (0.70 * r, 0.036)]
        m.add(colour, moved(full(line if way > 0 else [(a, -b) for a, b in line[::-1]], False, 20), (x, y, end)))


LIP = replace_shade(GILT, 0.5)


def _organ_pipe(m: Making, x, y, low, top, r, foot) -> None:
    """It stands on a cone, and above that has a mouth with two lips, which looks along y."""
    z = low + foot
    m.lathe(TIN, [(0.26 * r, 0.0), (0.30 * r, 0.010), (r, foot), (r, top - low - 0.004), (0.94 * r, top - low)], x, y, low, 28, False)
    plate = lambda points, deep, front: moved(upright([(a * r, b * r) for a, b in points], deep / 2), (x, y + r + front - deep / 2, z))
    m.add(BLACK, plate([(-0.64, 0.0), (0.64, 0.0), (0.64, 0.46), (-0.64, 0.46)], 0.30 * r, 0.0004))
    m.add(LIP, plate([(-0.66, 0.42), (0.66, 0.42), (0.66, 1.10), (0.56, 1.70), (0.34, 2.30), (0.0, 2.95), (-0.34, 2.30), (-0.56, 1.70), (-0.66, 1.10)], 0.30 * r, 0.0020))
    m.add(TIN, plate([(-0.64, 0.02), (-0.40, -1.10), (0.0, -2.00), (0.40, -1.10), (0.64, 0.02)], 0.42 * r, 0.0014), *(block((0.05 * r, 0.22 * r, 0.42 * r), (x + s * 0.70 * r, y + 0.86 * r, z + 0.24 * r)) for s in (1, -1)))


def pipe_organ() -> Piece:
    m = Making()
    x, d, front = 1.12, 0.44, 0.427
    wood, lit = MAHOGANY, MAHOGANY_LIT
    # The lower case, with stops above the keys
    m.box(wood, -x + 0.004, x - 0.004, 0, front, 0, 1.045)
    m.add(wood, cased(-x, x, 0, d - 0.004, [(0.008, 0.0), (0.008, 0.088), (0.004, 0.098), (0.0, 0.102), (0.0, 0.112)]))
    m.add(lit, cased(-x, x, 0, d, [(0.0, 1.032), (0.006, 1.035), (0.010, 1.046), (0.022, 1.056), (0.024, 1.066), (0.030, 1.070), (0.030, 1.084), (0.026, 1.090)]))
    for a, b in ((-x, -0.60), (0.60, x)):
        m.panelled(wood, a, b, front, 0.112, 1.034, 0.7, 0.070)
    m.panelled(wood, -0.545, 0.545, front, 0.112, 0.660, 0.4, 0.060)
    m.box(lit, -0.545, 0.545, front - 0.004, front + 0.010, 0.800, 1.034)
    for s in (1, -1):
        for i in range(5):
            for z in (0.900, 0.975):
                at = s * (0.255 + 0.062 * i)
                m.add(OAK_BLACK, moved(full([(0.013, 0.0), (0.013, 0.004), (0.0065, 0.007), (0.0065, 0.030), (0.0125, 0.036)], False, 20), (at, front + 0.010, z), roll=-ACROSS))
                m.add(IVORY, moved(full([(0.0130, 0.0), (0.0135, 0.004), (0.0115, 0.008), (0.006, 0.0095)], False, 20), (at, front + 0.046, z), roll=-ACROSS))
    # The keys, between two carved sides
    m.add(wood, moulding([(d - 0.02, 0.652), (0.780, 0.652), (0.792, 0.660), (0.798, 0.674), (0.798, 0.698), (0.790, 0.710), (0.776, 0.714), (d - 0.02, 0.714)], -0.545, 0.545))
    for s in (1, -1):
        cheek = [(d - 0.02, 0.0), (0.800, 0.0), (0.800, 0.070), (0.782, 0.085), (0.752, 0.130), (0.738, 0.220), (0.738, 0.420), (0.752, 0.520), (0.785, 0.590), (0.800, 0.640), (0.800, 0.780), (0.794, 0.800), (0.800, 0.822), (0.800, 0.905), (0.788, 0.920), (d - 0.02, 0.920)]
        m.add(wood, moulding(cheek, *sorted((s * 0.600, s * 0.546))))
        m.add(lit, moulding([(d, 0.704), (0.772, 0.704), (0.772, 0.765), (0.660, 0.770), (0.650, 0.825), (d, 0.830)], *sorted((s * 0.545, s * 0.418))))
        for z0, z1, y1 in ((0.150, 0.560, 0.700), (0.680, 0.880, 0.765)):
            m.add(lit, moved(framed(RAISED, 0.480, y1, z0, z1), (s * 0.600, 0, 0), -s * ACROSS) if s < 0 else moved(framed(RAISED, -y1, -0.480, z0, z1), (0.600, 0, 0), -ACROSS))
    for y0, z in ((0.645, 0.730), (0.535, 0.785)):
        m.box(OAK_BLACK, -0.418, 0.418, d, y0 + 0.120, z - 0.022, z + 0.004)
        for k in range(35):
            a = 0.413 - 0.0236 * (k + 1)  # the low notes are on the left of who plays
            m.box(IVORY, a + 0.0004, a + 0.0232, y0, y0 + 0.125, z + 0.002, z + 0.018)
            if k % 7 in (0, 1, 3, 4, 5):
                m.add(BLACK, loft([[(a + sx * w, b, z + up) for sx, b in ((-1, y0), (1, y0), (1, y0 + e), (-1, y0 + e))] for w, e, up in ((0.0058, 0.080, 0.014), (0.0052, 0.077, 0.026), (0.0042, 0.072, 0.0285))]))
    m.box(wood, -0.418, 0.418, d, 0.533, 0.770, 0.830)
    # A desk for the notes
    m.add(lit, moved(join(_slab(-0.215, 0.215, -0.012, -0.002, -0.105, 0.110), _slab(-0.215, 0.215, -0.004, 0.022, -0.113, -0.105)), (0, 0.500, 0.965), roll=0.22))
    for s in (1, -1):
        _notes(m, 0.165, 0.200, 2 + s, (s * 0.083, 0.510, 0.972), 0.09 * s, 0.22)
    # The upper case: three towers, and lower fields between them
    m.box(OAK_BLACK, -x + 0.02, x - 0.02, 0, 0.040, 1.09, 2.20)
    towers = ((0.0, 0.275, 2.50, 7), (-1.005, 0.115, 2.38, 3), (1.005, 0.115, 2.38, 3))
    for at, w, top, count in towers:
        m.add(wood, cased(at - w, at + w, 0, 0.300, [(0.0, 1.088), (0.012, 1.092), (0.014, 1.104), (0.012, 1.118), (0.004, 1.126), (0.0, 1.142), (0.004, 1.158), (0.010, 1.168), (0.010, 1.180), (0.0, 1.184)]))
        m.box(OAK_BLACK, at - w, at + w, 0, 0.060, 1.18, top - 0.08)
        m.add(lit, cased(at - w, at + w, 0, 0.300, cornice(top - 0.100, top, 0.040)))
        m.add(GILT, moved(foliage(2 * w - 0.045, 0.110, 0.010), (at, 0.294, top - 0.208)), moved(foliage(1.5 * w, 0.085, 0.012), (at, 0.300, top)))
        for s in (1, -1):
            m.box(wood, *sorted((at + s * w, at + s * (w - 0.028))), 0, 0.276, 1.18, top - 0.10)
            _twisted(m, lit, at + s * (w - 0.014), 0.284, 1.184, top - 0.10, 0.017)
        step = 2 * (w - 0.030) / count
        for k in range(count):
            off = k - (count - 1) / 2
            _organ_pipe(m, at + step * off, 0.190 + 0.045 * math.cos(0.42 * off), 1.186, top - 0.125, 0.465 * step, 0.250 - 0.026 * abs(off))
    for s in (1, -1):
        a, b = sorted((s * 0.275, s * 0.890))
        m.add(wood, moulding([(0, 1.088), (0.232, 1.088), (0.240, 1.100), (0.232, 1.112), (0.226, 1.120), (0.226, 1.160), (0.236, 1.166), (0.236, 1.180), (0, 1.184)], a, b))
        m.add(lit, moulding([(0, 2.130), (0.200, 2.130), (0.206, 2.140), (0.206, 2.152), (0.214, 2.160), (0.230, 2.172), (0.234, 2.186), (0.248, 2.192), (0.250, 2.206), (0.246, 2.215), (0, 2.215)], a, b))
        m.add(GILT, moved(foliage(b - a - 0.02, 0.100, 0.010), ((a + b) / 2, 0.222, 2.028)))
        at = 0.306
        for k in range(10):
            r = 0.0295 - 0.0009 * k
            at += r
            _organ_pipe(m, s * at, 0.182, 1.186, 2.115, r, 0.160 + 0.016 * k)
            at += r + 0.0035
    # Pedals and a bench
    for k in range(18):
        at = 0.4505 - 0.053 * k
        m.box(OAK_LIT, at - 0.011, at + 0.011, d + 0.02, 0.865, 0.043, 0.066)
        if k % 7 in (0, 1, 3, 4, 5) and k < 17:
            m.box(OAK_BLACK, at - 0.035, at - 0.018, d + 0.02, 0.660, 0.050, 0.092)
    m.box(OAK, -0.500, 0.500, 0.845, 0.880, 0.0, 0.040)
    m.add(wood, cased(-0.452, 0.452, 1.048, 1.332, [(0.0, 0.470), (0.006, 0.474), (0.008, 0.484), (0.004, 0.492), (0.004, 0.503), (0.0, 0.508)], True))
    m.add(BURGUNDY, cushion(0.425, 0.128, 0.013, (0, 1.190, 0.512), 72))
    m.solid(-0.46, 0.46, 1.04, 1.34, 0.47, 0.515)
    leg = [(1.075, 0.0), (1.125, 0.0), (1.150, 0.035), (1.190, 0.050), (1.230, 0.035), (1.255, 0.0), (1.305, 0.0), (1.300, 0.050), (1.262, 0.110), (1.250, 0.180), (1.262, 0.270), (1.292, 0.340), (1.305, 0.470), (1.075, 0.470), (1.088, 0.340), (1.118, 0.270), (1.130, 0.180), (1.118, 0.110), (1.080, 0.050)]
    for s in (1, -1):
        m.add(wood, moulding(leg, *sorted((s * 0.405, s * 0.435))))
        m.solid(s * 0.42 - 0.02, s * 0.42 + 0.02, 1.07, 1.31, 0, 0.47)
    m.box(wood, -0.405, 0.405, 1.170, 1.210, 0.165, 0.235)
    m.solid(-x, x, 0, d, 0, 1.09)
    m.solid(-x, x, 0, 0.34, 1.09, 2.50)
    m.solid(-0.60, 0.60, d, 0.80, 0.60, 0.92)
    for s in (1, -1):
        m.solid(*sorted((s * 0.60, s * 0.545)), d, 0.80, 0, 0.60)
        _candlestick(m, s * 0.573, 0.700, 0.920, 0.220)
        m.glows.append(shine((s * 0.50, 0.74, 1.14), 55.0, CANDLE, 0.012))
    return m.piece("pipe organ", 2.3, 1.35)


def music_stand(seed=0) -> Piece:
    """Of brass, with a lyre for a desk."""
    m = Making()
    m.lathe(BRASS, [(0.010, 0.085), (0.021, 0.100), (0.024, 0.130), (0.013, 0.150), (0.010, 0.165), (0.016, 0.180), (0.0095, 0.200), (0.0085, 0.560), (0.0165, 0.580), (0.0165, 0.600), (0.0085, 0.620), (0.0080, 0.900), (0.0150, 0.915), (0.0150, 0.930), (0.0080, 0.945), (0.0080, 0.985)], curved=False)
    for a in np.arange(3) * math.tau / 3 + 0.5:
        m.add(BRASS, moved(tube([(0.012, 0, 0.125), (0.055, 0, 0.128), (0.105, 0, 0.085), (0.150, 0, 0.030), (0.195, 0, 0.016)], [0.0095, 0.0090, 0.0075, 0.0070, 0.0085], 12), yaw=a), moved(ellipsoid((0.016, 0.012, 0.009), (0.200, 0, 0.009), 6, 12), yaw=a))
    lean, at = 0.35, (0, 0.012, 1.070)
    desk = [_slab(-0.200, 0.200, -0.004, 0.034, -0.122, -0.117), _slab(-0.200, 0.200, 0.030, 0.034, -0.122, -0.104)]
    for s in (1, -1):
        lyre = [(0.030, -0.110), (0.125, -0.095), (0.170, -0.040), (0.140, 0.030), (0.105, 0.080), (0.120, 0.125), (0.155, 0.132), (0.158, 0.105), (0.138, 0.102)]
        desk.append(tube([(s * a, 0, b - 0.2) for a, b in smooth([(a, b + 0.2) for a, b in lyre])], 0.0048, 10))
    desk += [tube([(a, 0, -0.112), (a, 0, 0.088)], 0.0028, 8) for a in (-0.045, -0.015, 0.015, 0.045)] + [tube([(-0.108, 0, 0.088), (0.108, 0, 0.088)], 0.0045, 8), ellipsoid((0.014, 0.008, 0.014), (0, 0, 0.102), 8, 14)]
    m.add(BRASS, *(moved(mesh, at, roll=lean) for mesh in desk), cap=False)
    for s in (1, -1):
        _notes(m, 0.165, 0.225, 5 + s, (s * 0.082, 0.026, 1.068), 0.10 * s, lean)
    m.solid(-0.13, 0.13, -0.13, 0.13, 0, 0.06)
    m.solid(-0.02, 0.02, -0.02, 0.02, 0.06, 0.95)
    m.solid(-0.19, 0.19, -0.05, 0.08, 0.95, 1.20)
    return m.piece("music stand", 0.4, 0.3)


def bust(seed=0, high=1.02) -> Piece:
    """Somebody important, of marble, on a pillar."""
    m = Making()
    y = 0.19
    m.box(MARBLE_DARK, -0.17, 0.17, 0.02, 0.36, 0, 0.062)
    m.lathe(MARBLE_DARK, [(0.158, 0.062), (0.164, 0.072), (0.162, 0.086), (0.148, 0.096), (0.140, 0.104), (0.146, 0.114), (0.144, 0.126), (0.128, 0.134), (0.120, 0.150), (0.116, 0.200), (0.112, high - 0.130), (0.122, high - 0.120), (0.122, high - 0.108), (0.114, high - 0.102), (0.120, high - 0.076), (0.146, high - 0.056), (0.152, high - 0.044)], 0, y, sides=56, curved=False)
    m.box(MARBLE_DARK, -0.165, 0.165, y - 0.165, y + 0.165, high - 0.044, high)
    m.model(scan("marble_bust_01", back=False, tint="cbc4b6", metal=0.0, rough=0.36), (0, y + 0.01, high), 0.25 * (-1) ** seed)
    m.solid(-0.17, 0.17, 0.02, 0.36, 0, high)
    m.solid(-0.14, 0.14, y - 0.08, y + 0.11, high, high + 0.52)
    return m.piece("bust", 0.36, 0.38)


# ---------------------------------------------------------------- the library


def shelves(wide, high=2.28, d=0.33, seed=0, rail=True) -> Piece:
    """Full of old books. A ladder hangs on the rail before it."""
    m, rng = Making(), np.random.default_rng([seed, 41])
    x, bays, top = wide / 2, max(1, round(wide / 0.95)), high - 0.055
    levels = [0.105, 0.475, 0.830, 1.175, 1.515, 1.855] if high > 2.2 else [0.105, 0.485, 0.860, 1.230, 1.600]
    ends = np.linspace(-x + 0.012, x - 0.012, bays + 1)
    for i, a in enumerate(np.linspace(-x + 0.01, x - 0.01, 7 * bays + 1)[:-1]):  # boards at its back
        m.box((OAK_BLACK if i % 3 else OAK)._replace(rough=0.85, coat=0.0), a, a + (wide - 0.02) / 7 / bays - 0.0015, 0.001, 0.011, 0.02, top)
    for at in ends:
        m.box(OAK, at - 0.012, at + 0.012, 0.011, d - 0.012, 0, top)
        half = 0.024
        middle = min(max(at, -x + half), x - half)
        m.add(OAK, moved(prism(fluted(middle - half, middle + half, 0.0075, 3, 0.004), 0.118, top - 0.030), (0, d - 0.0095, 0)), _slab(middle - half - 0.003, middle + half + 0.003, d - 0.020, d + 0.002, top - 0.034, top - 0.002, 0.003))
    for i, z in enumerate(levels):
        nose = [(0.011, z - 0.022), (d - 0.022, z - 0.022), (d - 0.016, z - 0.019), (d - 0.0135, z - 0.011), (d - 0.016, z - 0.003), (d - 0.022, z), (0.011, z)]
        for k, (a, b) in enumerate(zip(ends[:-1] + 0.012, ends[1:] - 0.012)):
            m.add(OAK_LIT if (i + k) % 3 == 1 else OAK, moulding(nose, a, b))
            m.model(books(a + 0.014, b - 0.014, d - 0.034, z, 0.335, rng))
    m.add(OAK, cased(-x, x, 0, d - 0.004, [(0.010, 0.0), (0.010, 0.074), (0.008, 0.082), (0.003, 0.088), (0.002, 0.096), (0.0, 0.100)]), cased(-x, x, 0, d - 0.002, cornice(top - 0.004, high + 0.06, 0.028)))
    if rail:
        m.add(BRASS, tube([(-x, d + 0.014, top + 0.012), (x, d + 0.014, top + 0.012)], 0.0085, 14), *(moved(cylinder(0.013, 0.006, sides=16), (at, d + 0.004, top + 0.012), 0, 0, ACROSS) for at in np.linspace(-x + 0.10, x - 0.10, 3)))
    m.solid(-x, x, 0, d, 0, high + 0.06)
    return m.piece("bookshelves", wide, d)


def book_island(wide, seed=0, high=2.05) -> Piece:
    """Shelves back to back, centred."""
    m = Making()
    for s, turn in ((1, 0.0), (-1, math.pi)):
        m.put(shelves(wide, high, 0.20, seed + s + 1, False), (0, 0, 0), turn)
        side = cabinet_door(-0.186, 0.186, 0, 0.110, high - 0.060, OAK, OAK, 0.060, 0.016, (0.42, 0.58))
        m.model(side, (s * (wide / 2 - 0.001), 0, 0), -s * ACROSS)
        m.model([Part(join(_slab(-0.030, 0.030, 0.0, 0.0012, -0.020, 0.020), *(put(screw(0.0026, 0.0010, 10), (a, 0.0012, 0), (0, 1, 0)) for a in (-0.025, 0.025))), BRASS)], (s * (wide / 2 + 0.015), 0, 1.50), -s * ACROSS)
    m.solids = [Box((wide / 2, 0.20, high / 2 + 0.03), (0, 0, high / 2 + 0.03))]
    return m.piece("double bookshelf", wide, 0.4)


def library_ladder() -> Piece:
    """Of oak, with flat treads. It hangs on a rail with two hooks, and has small wheels."""
    m = Making()
    foot, head = np.array([0.20, 0.42, 0.045]), np.array([0.18, 0.03, 2.16])
    lean = math.atan2(foot[1] - head[1], head[2] - foot[2])
    for s in (1, -1):
        m.add(OAK, beam(foot * (s, 1, 1) - (0, 0.004, -0.020), head * (s, 1, 1), 0.052, 0.022))
        wheel = [(0.0, -0.007), (0.020, -0.007), (0.026, -0.005), (0.028, 0.0), (0.026, 0.005), (0.020, 0.007), (0.0, 0.007)]
        m.add(IRON, moved(full(wheel, False, 24), (s * 0.20, 0.424, 0.029), 0, ACROSS))
        m.add(BRASS, *(_slab(s * 0.20 + a, s * 0.20 + a + 0.002, 0.408, 0.436, 0.022, 0.118, 0.0008) for a in (-0.0135, 0.0115)), moved(cylinder(0.005, 0.017, sides=12), (s * 0.20, 0.424, 0.029), 0, ACROSS))
        m.add(BRASS, pipe([(s * 0.18, 0.045, 2.09), (s * 0.18, 0.025, 2.175), (s * 0.18, -0.030, 2.20), (s * 0.18, -0.052, 2.175)], 0.0055, 0.02, 10), *(put(screw(0.0055, 0.0025, 12), (s * 0.18, 0.062 + dy, z), (0, 1, 0.2)) for dy, z in ((0.004, 2.07), (0.0, 2.095))))
    for i, t in enumerate(np.linspace(0.105, 0.945, 9)):
        x, y, z = foot + (head - foot) * t
        m.add(OAK if i % 4 else OAK_LIT, _slab(-x + 0.010, x - 0.010, y - 0.052, y + 0.036, z - 0.011, z + 0.011, 0.003))
        m.add(OAK, moulding([(y + 0.034, z - 0.011), (y + 0.040, z - 0.009), (y + 0.043, z), (y + 0.040, z + 0.009), (y + 0.034, z + 0.011)], -x + 0.011, x - 0.011))
        if i in (0, 4, 8):
            m.add(IRON, tube([(-x - 0.012, y - 0.004, z - 0.022), (x + 0.012, y - 0.004, z - 0.022)], 0.0040, 10))
        m.add(BRASS, *(put(screw(0.0045, 0.0014, 10), (s * (x + 0.0112), y + dy, z), (s, 0, 0)) for s in (1, -1) for dy in (-0.012, 0.010)))
    for z0, z1, y in ((0, 0.75, 0.42), (0.75, 1.5, 0.28), (1.5, 2.16, 0.15)):
        m.solid(-0.22, 0.22, y - 0.14, y + 0.02, z0, z1)
    return m.piece("ladder", 0.44, 0.45)


def reading_desk() -> Piece:
    """With a green lamp, pigeonholes at its back and room for something at its front."""
    m, rng = Making(), np.random.default_rng(12)
    x, d, h = 0.65, 0.66, 0.76
    y, low = d - 0.052, h - 0.035
    m.add(OAK, moulded(2 * x, d, h, 0.035))
    m.solid(-x, x, 0, d, h - 0.035, h)
    m.box(TOOLED, -x + 0.065, x - 0.065, 0.225, d - 0.045, h - 0.002, h + 0.0015)
    a, b, c, e = -x + 0.082, x - 0.082, 0.242, d - 0.062
    m.add(GILT, *(_slab(*box, h + 0.0014, h + 0.0017) for f in (0.0, 0.010) for box in ((a + f, b - f, c + f, c + f + 0.0014), (a + f, b - f, e - f - 0.0014, e - f), (a + f, a + f + 0.0014, c + f, e - f), (b - f - 0.0014, b - f, c + f, e - f))))
    for s in (1, -1):
        chest = [Part(join(_slab(-0.155, 0.155, 0.022, y, 0.02, low), plinth(-0.170, 0.170, y + 0.021, 0.078)), OAK), *flanks(0.170, y, 0.078, low, OAK, PANEL, stile=0.045), *front(-0.170, 0.170, y, 0.074, low, [(z, z + 0.190, 1, None) for z in (0.094, 0.306, 0.518)], OAK, PANEL, BRASS, stile=0.020)]
        m.model(chest, (s * (x - 0.19), 0, 0))
        m.solid(*sorted((s * (x - 0.02), s * (x - 0.36))), 0.02, d - 0.03, 0, h - 0.035)
    m.model(front(-x + 0.36, x - 0.36, y - 0.025, h - 0.125, low, [(h - 0.116, low - 0.009, 1, None)], OAK, PANEL, BRASS, stile=0.012))
    m.box(OAK_BLACK, -x + 0.36, x - 0.36, 0.03, y - 0.03, h - 0.115, low)
    m.box(OAK, -x + 0.36, x - 0.36, 0.022, 0.040, 0.30, low)
    # What stands at its back: six small drawers, and pigeonholes with letters above them
    top, wide, deep = h + 0.21, 2 * x - 0.04, 0.198
    m.box(OAK, -wide / 2 + 0.01, wide / 2 - 0.01, 0.002, 0.012, h, top - 0.012)
    m.add(OAK, cased(-wide / 2, wide / 2, 0, deep - 0.004, [(0.0, top - 0.016), (0.004, top - 0.013), (0.005, top - 0.006), (0.002, top)]))
    m.box(OAK, -wide / 2 + 0.010, wide / 2 - 0.010, 0.012, deep - 0.006, h + 0.074, h + 0.082)
    ends = np.linspace(-wide / 2 + 0.006, wide / 2 - 0.006, 9)
    for k, at in enumerate(ends):
        m.box(OAK, at - (0.006 if k in (0, 8) else 0.0035), at + (0.006 if k in (0, 8) else 0.0035), 0.012, deep - (0.003 if k in (0, 8) else 0.010), h + (0.0 if k in (0, 2, 4, 6, 8) else 0.082), top - 0.014)
    m.box(OAK_BLACK, -wide / 2 + 0.012, wide / 2 - 0.012, 0.0125, 0.0135, h + 0.082, top - 0.014)
    for k in range(4):
        m.model(drawer(ends[2 * k] + 0.006, ends[2 * k + 2] - 0.006, deep - 0.024, h + 0.003, h + 0.072, PANEL, 0.016))
        m.add(BRASS, *(knob((ends[2 * k] + ends[2 * k + 2]) / 2 + side * 0.075, deep - 0.0085, h + 0.037, 0.55) for side in (1, -1)))
    for k in range(8):
        a, b, up = ends[k] + 0.006, ends[k + 1] - 0.006, h + 0.0825
        for _ in range(int(rng.integers(0, 9))):  # letters that lie, and some that lean
            t, long = rng.uniform(0.0006, 0.0035), rng.uniform(0.11, 0.15)
            m.add(PAGE if rng.random() < 0.7 else LINEN_DIRTY, moved(block(((b - a) / 2 * rng.uniform(0.78, 0.94), long / 2, t / 2)), ((a + b) / 2 + rng.uniform(-0.003, 0.003), deep - 0.020 - long / 2 - rng.uniform(0, 0.03), up + t / 2), rng.normal(0, 0.03)))
            up += t + 0.0004
        if k in (2, 5, 6):
            m.add(PAGE, *(moved(cylinder(0.011, 0.075, sides=18), (a + 0.024 + 0.026 * j, 0.105, up + 0.0115), ACROSS + rng.normal(0, 0.05), ACROSS) for j in range(3)), moved(cylinder(0.011, 0.075, sides=18), (a + 0.037, 0.103, up + 0.031), ACROSS, ACROSS))
    m.solid(-x + 0.02, x - 0.02, 0.0, 0.20, h, h + 0.21)
    m.model([Part(scaled(mesh, 0.92), colour) for mesh, colour in bankers_lamp((0.0, 0.080), (0.0, 0.158), 0.0)], (-0.36, 0.0, top))
    m.model(pile(0.40, 0.100, top, 3, 5, 0.10, 0.23))
    m.model(pile(0.12, 0.095, top, 2, 8, -0.07, 0.22))
    m.model([*letter(-0.330, 0.400, h + 0.0018, 0.16, 3, 0), *letter(-0.300, 0.415, h + 0.0026, -0.10, 6), *pen(-0.190, 0.400, h + 0.0030, 1.10, OAK_BLACK, BRASS, PEWTER)])
    m.glows.append(shine((-0.36, 0.165, h + 0.445), 150.0, (1.0, 0.82, 0.55), 0.022))
    m.solid(-0.49, -0.23, 0.05, 0.24, h + 0.21, h + 0.54)
    m.spots += [Spot((0.05, d - 0.17, h + 0.0015), "small"), Spot((0.42, d - 0.17, h + 0.0015), "small")]
    return m.piece("reading desk", 1.3, d)


def round_table(cloth=BURGUNDY, high=0.72, radius=0.34) -> Piece:
    """With a cloth to the floor. Goods can stand on it. It is centred."""
    m, rng = Making(), np.random.default_rng(round(1000 * radius))
    n = 240
    a = np.arange(n) * math.tau / n
    wide = np.cumsum(rng.uniform(0.6, 1.4, 15))
    phase = math.tau * np.interp(a, np.concatenate([[0], wide]) * math.tau / wide[-1], np.arange(16))
    big = 0.75 + 0.25 * np.cos(3 * a + 1.0) * np.cos(5 * a)
    rows = []
    for t in np.linspace(0, 1, 15):  # from the floor up to where it lies on the edge of the table
        z, open_ = 0.010 + t * (high - 0.026), (1 - t) ** 0.8
        far = radius + 0.004 + open_ * (0.024 + 0.026 * big * np.sign(np.cos(phase)) * np.abs(np.cos(phase)) ** 0.8)
        rows.append(np.column_stack([far * np.cos(a), far * np.sin(a), np.full(n, z)]))
    edge = [np.column_stack([r * np.cos(a), r * np.sin(a), np.full(n, z)]) for r, z in ((radius + 0.002, high - 0.008), (radius - 0.004, high - 0.002), (radius - 0.012, high))]
    m.add(cloth, loft(rows + edge))
    _fringe(m, np.vstack([rows[1][::-1], rows[1][-1:]]), 0.052)
    lace = np.column_stack([radius * 0.70 * np.cos(a), radius * 0.70 * np.sin(a)]) * (1 + 0.035 * np.abs(np.cos(14 * a)))[:, None]
    m.add(SHEET, _strewn(lace, [(0, 0, 0, 1)], high + 0.0010), *(_ribbon(share * lace, 0.0022, high + 0.0012, True) for share in (0.97, 0.90, 0.62)))
    for turn in np.arange(3) * math.pi / 6:
        m.solids.append(Box((radius * 0.93, radius * 0.93 * 0.36, high / 2), (0, 0, high / 2), float(turn)))
        m.solids.append(Box((radius * 0.93 * 0.36, radius * 0.93, high / 2), (0, 0, high / 2), float(turn)))
    m.spots.append(Spot((0, 0, high + 0.0012), "medium"))
    return m.piece("round table", 2 * radius, 0.0)


def globe() -> Piece:
    """The world as it was, in a stand of turned wood, and centred."""
    m = Making()
    z, r = 0.70, 0.265
    ball = [Part(scaled(moved(mesh, (0, 0, -0.112)), r / 0.0605), replace_shade(colour, 0.92)) for mesh, colour in takewhile(lambda part: not part.colour.stuff.startswith("Metal"), small_goods.globe())]
    m.model(ball, (0, 0, z), 2.2)
    wood = [(0.268, -0.030), (0.330, -0.030), (0.334, -0.024), (0.330, -0.016), (0.338, -0.010), (0.340, -0.003), (0.336, 0.0), (0.271, 0.0), (0.268, -0.003), (0.268, -0.030)]
    m.add(MAHOGANY, moved(lathe(wood, 120), (0, 0, z)), cap=False)
    m.add(PAGE, moved(lathe([(0.326, -0.0005), (0.326, 0.0006), (0.279, 0.0006), (0.279, -0.0005)], 120), (0, 0, z)), cap=False)  # the horizon, with the months on it
    marks = [moved(block(((0.0035 if k % 5 else 0.0085 if k % 15 else 0.022) / 2, 0.0004, 0.0001)), ((0.322 - (0.0035 if k % 5 else 0.0085 if k % 15 else 0.022) / 2) * math.cos(k * math.tau / 180), (0.322 - (0.0035 if k % 5 else 0.0085 if k % 15 else 0.022) / 2) * math.sin(k * math.tau / 180), z + 0.0008), k * math.tau / 180) for k in range(180)]
    m.add(BLACK, *marks, *(ring(a, 0.0004, (0, 0, z + 0.0007), 120, 4) for a in (0.284, 0.301, 0.3125, 0.322)))
    hoop = [(0.2685, -0.0030), (0.2905, -0.0030), (0.2915, 0.0), (0.2905, 0.0030), (0.2685, 0.0030), (0.2685, -0.0030)]
    m.add(BRASS, moved(lathe(hoop, 144), (0, 0, z), 2.2, 0, ACROSS), cap=False)
    pole = np.array([math.sin(math.radians(23.4)) * math.cos(2.2), math.sin(math.radians(23.4)) * math.sin(2.2), math.cos(math.radians(23.4))])
    m.add(BRASS, *(put(full([(0.012, 0.0), (0.012, 0.004), (0.006, 0.007), (0.005, 0.024), (0.009, 0.028), (0.007, 0.036)], False, 24), np.array([0, 0, z]) + side * pole * r, side * pole) for side in (1, -1)))
    leg = [(0.012, 0.0), (0.019, 0.010), (0.022, 0.026), (0.017, 0.042), (0.012, 0.052), (0.014, 0.070), (0.021, 0.130), (0.024, 0.160), (0.015, 0.176), (0.024, 0.186), (0.024, 0.254), (0.015, 0.264), (0.020, 0.280), (0.013, 0.300), (0.018, 0.360), (0.025, 0.470), (0.026, 0.520), (0.016, 0.560), (0.013, 0.580), (0.021, 0.592), (0.021, 0.604), (0.014, 0.614), (0.020, 0.660), (0.022, z - 0.030)]
    rail = [(0.011, 0.0), (0.012, 0.020), (0.017, 0.040), (0.011, 0.056), (0.014, 0.100), (0.017, 0.140), (0.011, 0.180), (0.016, 0.196), (0.012, 0.210), (0.012, 0.262)]
    for a in np.arange(4) * ACROSS + 0.5:
        m.add(MAHOGANY, moved(_spindle(leg), (0.300 * math.cos(a), 0.300 * math.sin(a), 0)), moved(_spindle(rail, 24), (0.028 * math.cos(a), 0.028 * math.sin(a), 0.220), a, ACROSS))
    m.lathe(MAHOGANY, [(0.014, 0.170), (0.030, 0.180), (0.044, 0.200), (0.046, 0.222), (0.040, 0.244), (0.022, 0.256), (0.018, 0.270), (0.024, 0.284), (0.014, 0.300), (0.004, 0.312)], sides=36)
    m.solid(-0.23, 0.23, -0.23, 0.23, 0, 0.92)
    m.solids.append(Box((0.23, 0.23, 0.46), (0, 0, 0.46), math.pi / 4))
    return m.piece("globe", 0.66, 0.66)


def book_pile(seed=0) -> Piece:
    m, rng = Making(), np.random.default_rng([seed, 5])
    for k, (x, y, count) in enumerate(((-0.17, -0.05, 9), (0.16, 0.06, 6), (0.02, 0.28, 4))):
        z = 0.0
        for _ in range(count):
            z += 2 * rng.uniform((0.10, 0.075, 0.016), (0.14, 0.10, 0.030))[2]
            rng.integers(len(SPINES)), rng.uniform(size=3)
        low, i = 0.0, 0
        while low < z - 0.022:
            a = 2.4 * i + k + seed
            book = pile(x + 0.010 * math.cos(a), y + 0.010 * math.sin(a), low, 1, 100 * seed + 20 * k + i, 0.5 * (k - 1) + 0.12 * math.sin(2 * a), (0.262, 0.240, 0.252, 0.215, 0.245)[(i + k) % 5])
            m.model(book)
            low, i = bounds(book)[1][2], i + 1
        m.solid(x - 0.13, x + 0.13, y - 0.11, y + 0.11, 0, z)
    return m.piece("pile of books", 0.6, 0.6)


# ---------------------------------------------------------------- the gallery


def _cord(path, radius: float, strands=3, pitch=0.055) -> Mesh:
    """A twisted cord through points in space."""
    p = even(path, 0.007)
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    side = np.cross(way, (0.02, 0.05, 1.0) if abs(way[:, 2]).max() < 0.9 else (0, 1.0, 0.03))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up, a = np.cross(way, side), np.arange(6 * strands)[None] * math.tau / (6 * strands)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])[:, None]
    r = radius * (0.78 + 0.22 * np.abs(np.cos(strands / 2 * (a + math.tau * far / pitch))))
    return net(p[:, None] + (r * np.cos(a))[..., None] * side[:, None] + (r * np.sin(a))[..., None] * up[:, None], True)


def round_settee(cloth=WINE) -> Piece:
    """A round sofa with a buttoned back and a fern in its middle, centred."""
    m = Making()
    a = np.linspace(0, math.tau, 97)
    line = curve([(0.578, 0.160), (0.592, 0.178), (0.600, 0.230), (0.602, 0.330), (0.594, 0.392), (0.566, 0.432), (0.510, 0.449), (0.420, 0.452), (0.320, 0.446), (0.255, 0.436)], 16)
    way = np.gradient(line, axis=0)
    out = np.column_stack([way[:, 1], -way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True)
    part = (a * 8 / math.tau + 0.5) % 1 - 0.5  # it is sewn from eight pieces
    swell = 0.008 * (1 - (2 * part) ** 2) - 0.014 * np.exp(-((part / 0.045) ** 2))
    swell = swell[None] * np.sin(math.pi * np.linspace(0.06, 0.94, 16))[:, None] ** 0.5
    r, z = line[:, :1] + swell * out[:, :1], line[:, 1:] + swell * out[:, 1:]
    m.model(velvet(spread(np.stack([r * np.cos(a), r * np.sin(a), z], axis=2), cloth).mesh, cloth, 2))
    m.add(cloth, *(tube(np.column_stack([line[:, 0] * math.cos(b), line[:, 0] * math.sin(b), line[:, 1]]) - 0.004 * np.column_stack([out[:, 0] * math.cos(b), out[:, 0] * math.sin(b), out[:, 1]]), 0.0042, 7) for b in np.arange(8) * math.tau / 8), cap=False)
    # The back: folds that run from button to button
    count, rows, a = 14, 4.0, np.linspace(0, math.tau, 169)
    t = np.linspace(0, 1, 46)[:, None]
    r0 = np.interp(t, (0, 0.12, 0.60, 0.90, 1.0), (0.262, 0.246, 0.206, 0.186, 0.172))
    u, v = a[None] * count / math.tau, rows * t
    puff = 0.026 * np.abs(np.sin(math.pi * (u + v)) * np.sin(math.pi * (u - v))) ** 0.42 * np.minimum(1, 9 * np.minimum(t, 1 - t)) + 0.012 * np.minimum(1, 6 * np.minimum(t, 1 - t))
    m.model([spread(np.stack([(r0 + puff) * np.cos(a), (r0 + puff) * np.sin(a), 0.436 + 0.420 * t + 0 * a], axis=2), cloth)])
    button = scaled(ellipsoid((1, 1, 1), rings=4, sides=10), (0.0098, 0.0098, 0.0058))
    for k in range(1, int(2 * rows)):
        at = np.interp(k / 2 / rows, t[:, 0], r0[:, 0]) + 0.014
        m.add(cloth, *(put(button, (at * math.cos(b), at * math.sin(b), 0.436 + 0.420 * k / 2 / rows), (math.cos(b), math.sin(b), 0.10)) for b in (np.arange(count) + (k % 2) / 2) * math.tau / count))
    m.lathe(cloth, curve([(0.176, 0.846), (0.192, 0.856), (0.190, 0.872), (0.168, 0.880), (0.120, 0.880), (0.080, 0.878)], 16), sides=60, curved=False)
    circle = np.column_stack([np.cos(a), np.sin(a), 0 * a])
    m.add(THREAD, tube(0.190 * circle + (0, 0, 0.850), 0.0050, 8), tube(0.264 * circle + (0, 0, 0.449), 0.0060, 8), cap=False)
    # A rail below, with a long fringe, and feet behind it
    m.lathe(MAHOGANY, [(0.540, 0.110), (0.582, 0.112), (0.590, 0.120), (0.590, 0.140), (0.584, 0.150), (0.590, 0.156), (0.590, 0.168), (0.560, 0.172)], sides=96, curved=False)
    for r_, light in ((0.6020, 1.0), (0.5985, 0.62), (0.5950, 0.34)):  # one sees into it, and it gets darker there
        _fringe(m, r_ * circle + (0, 0, 0.176), 0.120, replace_shade(THREAD, light), 0.0042, 0.0026)
    m.add(OAK_BLACK, cylinder(0.548, 0.032, (0, 0, 0.086), 48))
    m.add(MAHOGANY, *(moved(lathe([(0, 0), (0.017, 0.0), (0.024, 0.008), (0.033, 0.026), (0.034, 0.036), (0.027, 0.048), (0.020, 0.054), (0.026, 0.060), (0, 0.060)], 28), (0.50 * math.cos(b), 0.50 * math.sin(b), 0)) for b in np.arange(8) * math.tau / 8 + 0.2))
    m.lathe(COBALT, [*curve([(0.088, 0.878), (0.092, 0.886), (0.082, 0.896), (0.090, 0.912), (0.118, 0.950), (0.137, 0.992), (0.141, 1.010)], 26), (0.150, 1.014), (0.152, 1.019), (0.150, 1.025), (0.143, 1.027), (0.136, 1.022), (0.128, 0.985)], sides=60, curved=False)
    m.add(EARTH, lathe([(0.134, 1.002), (0.090, 1.010), (0.040, 1.012), (0, 1.010)], 30))
    m.model(scan("fern_02", (0.98, None, None), only="fern_02_b", back=False), (0, 0, 0.985), 0.6)
    for turn in np.arange(3) * math.pi / 6:
        m.solids += [Box((0.57, 0.20, 0.225), (0, 0, 0.225), float(turn)), Box((0.20, 0.57, 0.225), (0, 0, 0.225), float(turn))]
    m.solid(-0.22, 0.22, -0.22, 0.22, 0.45, 1.03)
    return m.piece("round settee", 1.2, 1.2)


def ropes(long=2.0) -> Piece:
    """They keep visitors away from a wall, along x and centred."""
    m = Making()
    at = np.linspace(-long / 2, long / 2, 3)
    post = [(0, 0), (0.122, 0.0), (0.125, 0.003), (0.125, 0.010), (0.121, 0.015), (0.101, 0.019), (0.088, 0.020), (0.080, 0.0235), (0.058, 0.0275), (0.040, 0.034), (0.026, 0.045), (0.0195, 0.058), (0.0165, 0.070), (0.0215, 0.077), (0.0225, 0.081), (0.0215, 0.085), (0.0162, 0.092), (0.0150, 0.110), (0.0142, 0.780), (0.0155, 0.798), (0.0205, 0.804), (0.0205, 0.811), (0.0168, 0.817), (0.0168, 0.846), (0.0205, 0.852), (0.0205, 0.859), (0.0150, 0.865), (0.0125, 0.870), (0.0180, 0.877), (0.0250, 0.891), (0.0275, 0.905), (0.0250, 0.919), (0.0170, 0.930), (0.0085, 0.9365), (0, 0.938)]
    cap = lathe([(0, 0), (0.007, 0.0), (0.008, 0.004), (0.0075, 0.010), (0.013, 0.014), (0.0185, 0.022), (0.0195, 0.040), (0.0205, 0.044), (0.0195, 0.048), (0, 0.048)], 28)
    for x in at:
        m.add(AGED, moved(lathe(post, 44), (x, 0, 0)))
        m.solid(x - 0.12, x + 0.12, -0.12, 0.12, 0, 0.03)
        m.solid(x - 0.02, x + 0.02, -0.02, 0.02, 0.03, 0.93)
    for a, b in zip(at, at[1:]):
        t = np.linspace(0, 1, 40)
        line = np.column_stack([a + 0.052 + t * (b - a - 0.104), 0.004 * np.sin(5 * t + a), 0.818 - 0.52 * t * (1 - t) - 0.05 * (1 - (2 * t - 1) ** 8)])
        m.add(BURGUNDY, _cord(line, 0.0175))
        for end, step in ((line[0], line[2] - line[0]), (line[-1], line[-3] - line[-1])):
            step = step / np.linalg.norm(step)
            m.add(AGED, put(cap, end - 0.030 * step, step), pipe([end - 0.030 * step + p for p in np.array([(0, 0, 0.004), (0, 0, -0.004)])] + [end - 0.045 * step + (0, 0, -0.008), end - 0.058 * step + (0, 0, 0.0), end - 0.045 * step + (0, 0, 0.008)], 0.0024, 0.004, 8, closed=True))
        m.solid(a, b, -0.015, 0.015, 0.68, 0.84)
    return m.piece("rope", long, 0.25)


def _butterfly(rim: str, ground: str, lit: str, size=1.0) -> Model:
    """One that was pinned down long ago. It lies on z = 0, with its head along +y."""
    fore = curve([(0.0015, 0.004), (0.010, 0.018), (0.026, 0.031), (0.038, 0.034), (0.0415, 0.030), (0.038, 0.019), (0.034, 0.008), (0.028, 0.000), (0.013, -0.002), (0.0015, -0.001)], 30)
    hind = curve([(0.0015, 0.001), (0.014, 0.000), (0.027, -0.004), (0.0315, -0.014), (0.027, -0.025), (0.020, -0.030), (0.016, -0.034), (0.013, -0.028), (0.006, -0.022), (0.0015, -0.008)], 30)
    cells = [curve(np.array(p) / 1000, 14) for p in ([(6, 6), (16, 18), (27, 26), (22, 15), (12, 5)], [(16, 6), (26, 15), (33, 22), (31, 11), (24, 4)], [(7, -3), (18, -4), (25, -9), (20, -16), (9, -12)])]
    dots = [disc(x / 1000, y / 1000, 0.0011, 0.0014, 10) for x, y in ((37.5, 28), (36, 21), (33.5, 14), (30.5, 7), (29.5, -14), (26.5, -20.5), (22, -26))]
    shrunk = lambda p, k: p[0] + (p - p[0]) * k
    layers, model = [(rim, [hind, fore], 0.0), (ground, [shrunk(hind, 0.84), shrunk(fore, 0.86)], 0.0003), (lit, cells, 0.0006), (lit, dots, 0.0006)], []
    for colour, shapes, up in layers:
        both = [np.asarray(p) * (s, 1) for p in shapes for s in (1, -1)]
        v, f = tiled(both, lying=True)
        v[:, 2] = 0.006 + up + 0.22 * np.abs(v[:, 0]) - 1.6 * v[:, 0] ** 2
        model.append(Part((size * v, f), paint(colour, rough=0.6, glow=0.03)))
    body = [ellipsoid((0.0021, 0.0050, 0.0021), (0, 0.004, 0.0065), 8, 12), ellipsoid((0.0016, 0.0095, 0.0015), (0, -0.0095, 0.0060), 8, 12), ellipsoid((0.0015, 0.0014, 0.0014), (0, 0.0098, 0.0068), 6, 10)]
    body += [tube([(s * 0.0006, 0.0108, 0.0072), (s * 0.004, 0.018, 0.009), (s * 0.0085, 0.0255, 0.0098)], [0.0002, 0.0002, 0.0006], 5) for s in (1, -1)]
    pin = join(cylinder(0.00035, 0.011, (0, 0.003, 0.012), 6), ellipsoid((0.0011, 0.0011, 0.0011), (0, 0.003, 0.0232), 6, 8))
    return [*model, Part(scaled(join(*body), (size,) * 3), real("velour_velvet", "2c2119", rough=0.9)), Part(pin, PEWTER)]


def show_case() -> Piece:
    """A glass box on legs with dried butterflies in it. Goods can stand on it."""
    m = Making()
    x, d, h = 0.45, 0.46, 0.84
    low, sill = h - 0.160, h - 0.122
    m.add(OAK, cased(-x + 0.004, x - 0.004, 0.0, d - 0.004, [(-0.004, low), (0.0, low + 0.003), (0.0, low + 0.024), (0.004, low + 0.028), (0.004, low + 0.034), (0.0, sill)]))
    m.box(real("Paper001", "b9ad8f", rough=0.9, wide=0.5, glow=0.03), -x + 0.022, x - 0.022, 0.020, d - 0.022, sill, sill + 0.004)  # little light comes through the glass
    frame, posts = [(-x, x, 0, 0.034), (-x, x, d - 0.034, d), (-x, -x + 0.034, 0.034, d - 0.034), (x - 0.034, x, 0.034, d - 0.034)], [(s * (x - 0.011), y) for s in (1, -1) for y in (0.011, d - 0.011)]
    m.add(OAK, *(_slab(*bar, h - 0.022, h, 0.0015) for bar in frame), *(_slab(a - 0.011, a + 0.011, b - 0.011, b + 0.011, sill, h - 0.020, 0.0015) for a, b in posts))
    m.add(OAK_LIT, *(_slab(*bar, sill - 0.001, sill + 0.009, 0.001) for bar in ((-x + 0.018, x - 0.018, 0.012, 0.022), (-x + 0.018, x - 0.018, d - 0.022, d - 0.012), (-x + 0.012, -x + 0.022, 0.018, d - 0.018), (x - 0.022, x - 0.012, 0.018, d - 0.018))))
    glass = paint("dde8e8", rough=0.02, clear=0.92)
    m.add(glass, _slab(-x + 0.030, x - 0.030, 0.030, d - 0.030, h - 0.006, h - 0.0008), _slab(-x + 0.022, x - 0.022, d - 0.012, d - 0.009, sill, h - 0.022), *(_slab(*sorted((s * (x - 0.012), s * (x - 0.009))), 0.022, d - 0.022, sill, h - 0.022) for s in (1, -1)))
    m.model(keyhole(0, d - 0.004, low + 0.0145, AGED))
    for sx in (1, -1):
        for y in (0.035, d - 0.035):
            m.add(OAK, moved(turned_leg(low, 0.050), (sx * (x - 0.035), y, 0)))
            m.solid(sx * (x - 0.035) - 0.025, sx * (x - 0.035) + 0.025, y - 0.025, y + 0.025, 0, h - 0.16)
    m.add(OAK, *(_slab(-x + 0.055, x - 0.055, y - 0.009, y + 0.009, low - 0.070, low, 0.002) for y in (0.035, d - 0.035)), *(_slab(s * (x - 0.035) - 0.009, s * (x - 0.035) + 0.009, 0.055, d - 0.055, low - 0.070, low, 0.002) for s in (1, -1)))
    kinds = [("14161c", "2c549c", "5f8fc4"), ("1d1410", "a4521a", "cf8a3c"), ("191713", "b39a4a", "d8c98c"), ("2a1d14", "6b4a30", "a8855a"), ("23211e", "b9b3a2", "d9d4c4")]
    rng = np.random.default_rng(9)
    for i, (a, b) in enumerate((a, b) for b in (0.335, 0.150) for a in (-0.31, -0.155, 0.0, 0.155, 0.31)):
        a, b = a + rng.normal(0, 0.004), b + rng.normal(0, 0.003)
        m.model(_butterfly(*kinds[(3 * i + i // 5) % 5], rng.uniform(1.0, 1.45)), (a, b, sill + 0.004), math.pi + rng.normal(0, 0.05))
        m.model(placed([Part(_slab(-0.017, 0.017, -0.006, 0.006, 0, 0.0005), PAGE._replace(glow=0.03)), Part(join(*(_slab(-0.013, 0.013 - 0.006 * k, 0.0014 - 0.0034 * k, 0.0022 - 0.0034 * k, 0.0005, 0.0007) for k in range(2))), BLACK)], (a, b + 0.066, sill + 0.004), rng.normal(0, 0.05)))
    m.solid(-x, x, 0, d, h - 0.16, h)
    m.spots += [Spot((-0.23, d - 0.17, h), "small"), Spot((0.23, d - 0.17, h), "medium")]
    return m.piece("show case", 0.9, d)


def pillar(high=0.80, stone=None) -> Piece:
    """A short column for something precious."""
    m, stone = Making(), stone or STATUARY
    w = 0.36
    m.add(stone, moved(cased(-w / 2, w / 2, -w / 2, w / 2, [(-0.002, 0.0), (0.0, 0.002), (0.0, 0.052), (-0.002, 0.056), (-0.030, 0.060)], True), (0, w / 2, 0)))
    m.lathe(stone, curve([(0.156, 0.058), (0.165, 0.066), (0.167, 0.078), (0.160, 0.088), (0.146, 0.092), (0.138, 0.100), (0.140, 0.110), (0.146, 0.116), (0.142, 0.126), (0.128, 0.130), (0.122, 0.142)], 40), 0, w / 2, sides=60, curved=False)
    shaft, a = np.array([(0.120, 0.140), (0.118, 0.160), (0.117, 0.168), (0.108, high - 0.150), (0.108, high - 0.142), (0.110, high - 0.125)]), np.arange(200) * math.tau / 200
    groove = 0.0085 * np.sqrt(np.clip(1 - (((a * 20 / math.tau) % 1 - 0.5) / 0.40) ** 2, 0, 1))
    r = shaft[:, :1] - groove * np.array([0, 0, 1, 1, 0, 0])[:, None]
    m.add(stone, moved(net(np.stack([r * np.cos(a), r * np.sin(a), np.repeat(shaft[:, 1:], 200, axis=1)], axis=2), True), (0, w / 2, 0)), cap=False)
    m.lathe(stone, curve([(0.110, high - 0.128), (0.117, high - 0.122), (0.117, high - 0.114), (0.110, high - 0.108), (0.114, high - 0.092), (0.136, high - 0.066), (0.150, high - 0.054), (0.152, high - 0.044)], 30), 0, w / 2, sides=60, curved=False)
    m.add(stone, moved(cased(-w / 2, w / 2, -w / 2, w / 2, [(-0.022, high - 0.046), (-0.016, high - 0.040), (-0.004, high - 0.036), (0.0, high - 0.032), (0.0, high - 0.003), (-0.003, high)], True), (0, w / 2, 0)))
    m.solid(-w / 2, w / 2, 0, w, 0, 0.06)
    m.solid(-0.12, 0.12, w / 2 - 0.12, w / 2 + 0.12, 0.06, high - 0.045)
    m.solid(-w / 2, w / 2, 0, w, high - 0.045, high)
    m.spots.append(Spot((0, w / 2, high), "medium"))
    return m.piece("pillar", w, w)


# ---------------------------------------------------------------- the conservatory
# What it is made of is in glasshouse.py.

CAST = real("worn_metal_cream", "a3957d", rough=0.55, wide=0.8, lay="upright")  # white paint on iron, a hundred years old
SHEET_IRON, FLAT_IRON = real("worn_metal_green", "4b5038", rough=0.5, wide=0.7), real("Metal028", "2c332d", rough=0.5, metal=0.0, wide=0.4)
HOUSE_WALL = real("castle_brick_07", "4a4340", rough=0.95, lay="upright")
GREY_BOARDS = [real("weathered_planks", c, rough=0.9, wide=0.8) for c in ("6d6254", "625848", "766b5c")]


def glass_wall() -> Piece:
    """A whole side of a room of iron and old panes, with the garden behind them by night."""
    m, x, foot, bays = Making(), 2.92, 0.58, 6
    m.model([g.night("night_garden", (0.0, 1.0), -x, x, foot - 0.02, 2.52, 0.002, 0.38, "6a6a74")])
    m.model(g.glazed(-x, x, foot, 2.02, 0.44, bays, 2, (0.94, 1.30, 1.66), False, CAST, 15, ((1, 1, 3), (4, 0, 1)), 0.036))
    m.model(g.plinth(-x, x, 0.13, foot, (STONE_DARK, STONE, STONE), STONE_LIT, 5))
    for i in range(bays + 1):
        m.model(g.column(2.50 - foot, 0.0165, CAST), (min(max(-x + 2 * x * i / bays, -x + 0.036), x - 0.036), 0.086, foot))
    m.add(CAST, moulding([(-0.02, 2.48), (0.098, 2.48), (0.104, 2.484), (0.106, 2.500), (0.112, 2.512), (0.124, 2.522), (0.128, 2.545), (0.136, 2.560), (0.138, 2.600), (-0.02, 2.600)], -x, x))
    m.add(CAST, *(moved(foliage(0.90, 0.060, 0.008), (at, 0.108, 2.522)) for at in np.linspace(-2.44, 2.44, 6)))
    lines = [[(2.86, 0.10, 0.60), (2.80, 0.11, 1.30), (2.88, 0.11, 2.00), (2.55, 0.13, 2.44), (1.90, 0.13, 2.47)], [(2.84, 0.10, 0.60), (2.62, 0.09, 1.05), (2.70, 0.10, 1.70)], [(-2.88, 0.10, 0.60), (-2.84, 0.11, 1.40), (-2.70, 0.12, 2.20), (-2.10, 0.13, 2.46), (-1.30, 0.13, 2.45)],
             [(0.98, 0.12, 2.47), (0.93, 0.12, 2.20), (0.99, 0.11, 1.95)], [(-0.96, 0.12, 2.47), (-1.00, 0.12, 2.28)]]
    m.model(g.creeping(g.IVY, lines, 3, (0.045, 0.085), 0.030))
    for at, kind, high, wide in ((-2.28, "small anthurium", 0.20, 0.115), (-0.42, "aloe", 0.13, 0.120), (0.52, "seedling", 0.14, 0.105), (1.62, "small fern", 0.13, 0.115)):
        m.model(g.potted(kind, wide, high, at), (at, 0.070, foot))
    m.solid(-x, x, 0, 0.12, 0, 2.60)
    return m.piece("glass wall", 5.88, 0.14)


def glass_roof() -> Piece:
    """The bare ribs of one, centred. The panes have fallen out long ago, and creepers came in. On three sides the walls of
    the house go on above it."""
    m = Making()
    for x0, x1, y0, y1 in ((-3.0, 3.0, -3.06, -2.95), (-3.06, -2.95, -3.0, 3.0), (2.95, 3.06, -3.0, 3.0)):
        m.box(HOUSE_WALL, x0, x1, y0, y1, 2.602, 4.30)
    eaves = moulding([(0, 2.60), (0.050, 2.60), (0.056, 2.612), (0.056, 2.640), (0.040, 2.662), (0, 2.668)], -2.95, 2.95)
    m.add(STONE_DARK, *(moved(eaves, at, yaw) for at, yaw in (((0, -2.95, 0), 0.0), ((2.95, 0, 0), ACROSS), ((-2.95, 0, 0), -ACROSS))))
    height = lambda y: 2.56 + 0.62 * math.cos(y / 2.94 * ACROSS)
    rib = np.array([(-0.016, -0.030), (0.016, -0.030), (0.016, -0.022), (0.004, -0.018), (0.004, 0.026), (-0.004, 0.026), (-0.004, -0.018), (-0.016, -0.022)])
    ys = np.linspace(-2.94, 2.94, 41)
    for at in np.linspace(-2.75, 2.75, 7):
        rows = np.stack([np.column_stack([np.full(41, at + u), ys, [height(y) for y in ys] + w * np.ones(41)]) for u, w in rib], axis=1)
        m.add(CAST, net(rows[:, ::-1], True))
    for y in (-2.45, -1.65, -0.85, 0.0, 0.85, 1.65, 2.45):
        m.box(CAST, -2.94, 2.94, y - 0.007, y + 0.007, height(y) - 0.012, height(y) + 0.014)
    for y in (-0.425, 0.425, -1.25, 1.25, -2.05, 2.05):
        m.box(CAST, -2.94, 2.94, y - 0.0035, y + 0.0035, height(y) - 0.006, height(y) + 0.008)
    over = lambda x, ys: [(x + 0.05 * math.sin(7 * y), y, height(y) - 0.03) for y in ys]
    m.model(g.creeping(g.IVY, [over(-2.75, (2.9, 2.2, 1.5, 0.8, 0.1)), over(1.0, (2.9, 2.3, 1.6, 1.1)), over(2.75, (2.9, 2.0, 1.2, 0.2, -0.6)), [(-2.7, 1.2, height(1.2)), (-2.0, 0.9, height(0.9) - 0.04), (-1.2, 0.86, height(0.86) - 0.03)]], 8, (0.05, 0.095), 0.034, (0, 0, -1.0)))
    drops = [[(x, y, height(y) - 0.02), (x + 0.02, y + 0.01, height(y) - 0.3 * d), (x - 0.01, y, height(y) - d)] for x, y, d in ((-2.72, 1.5, 0.62), (-1.90, 0.88, 0.75), (1.02, 1.7, 0.55), (2.70, 0.9, 0.80), (2.74, -0.2, 0.45), (-2.2, 2.6, 0.5))]
    m.model(g.creeping(g.IVY, drops, 9, (0.05, 0.09), 0.036, (0.2, -1.0, 0.1)))
    m.high, m.low = [*m.high, *m.low], []
    return m.piece("glass roof", 6, 6)


def palm(high=1.75, seed=0) -> Piece:
    """A tree in a wooden tub, centred."""
    m = Making()
    m.model(scan("wooden_bucket_02", (0.43, 0.43, 0.36), back=False), yaw=0.7 * seed)
    m.model([Part(g._ground(0.186, 0.315, seed), g.EARTH)])
    m.model(g.grown("tree" if seed % 2 else "braided", high - 0.29, (0, 0, 0.312), 1.9 * seed))
    m.model(g.grown("small fern", 0.15, (0.07, 0.06, 0.315), 2.0 + seed))
    m.model([g.fallen(g.strewn((0, 0), 0.22, 0.80, 16, seed), seed)])
    m.solid(-0.17, 0.17, -0.17, 0.17, 0, 0.36)
    m.solid(-0.05, 0.05, -0.05, 0.05, 0.36, high)
    return m.piece("palm", 0.42, 0.42)


def plant_bed(wide, d=0.60, seed=0, tall=0.5) -> Piece:
    """A stone trough in which everything grows as it likes."""
    m, rng = Making(), np.random.default_rng([seed, 61])
    x = wide / 2
    for low, top in ((0.0, 0.19), (0.19, 0.36)):  # two courses
        ends = np.concatenate([[-x], np.sort(rng.uniform(-x + 0.2, x - 0.2, max(1, round(2.0 * wide) - 1))), [x]])
        ends = ends[np.concatenate([[True], np.diff(ends) > 0.12])]
        ends[-1] = x
        for a, b in zip(ends, ends[1:]):
            m.box((STONE, STONE_DARK, STONE)[rng.integers(3)], a + 0.002, b - 0.002, d - 0.08, d + rng.uniform(-0.004, 0.003), low + 0.002, top - 0.001, 0.006)
        for s in (1, -1):
            m.box((STONE, STONE_DARK)[rng.integers(2)], *sorted((s * x, s * (x - 0.08))), 0, d - 0.082, low + 0.002, top - 0.001, 0.006)
    ends = np.linspace(-x - 0.02, x + 0.02, max(2, round(wide / 0.7) + 1))
    nose = [(d - 0.10, 0.36), (d + 0.010, 0.36), (d + 0.018, 0.368), (d + 0.021, 0.385), (d + 0.018, 0.402), (d + 0.008, 0.410), (d - 0.10, 0.412)]
    m.add(STONE_LIT, *(moulding(nose, a + 0.001, b - 0.001) for a, b in zip(ends, ends[1:])))
    for s in (1, -1):
        m.box(STONE_LIT, *sorted((s * (x + 0.02), s * (x - 0.10))), 0, d - 0.102, 0.36, 0.411, 0.008)
    u, v = np.meshgrid(np.linspace(-x + 0.05, x - 0.05, round(24 * wide)), np.linspace(0.0, d - 0.07, 16), indexing="xy")
    soil = np.stack([u, v, np.full(u.shape, 0.355)], axis=2)
    soil[..., 2] += 0.022 * humps(soil.reshape(-1, 3), 0.16, seed).reshape(u.shape)
    m.add(g.EARTH, net(soil), cap=False)
    back, front = ["calathea", "young tree", "anthurium", "shrub", "calathea", "arrow"], ["fern", "small anthurium", "wide fern", "calathea b", "small fern", "calathea c", "anthurium c"]
    size = {"calathea": 0.50, "young tree": 0.70, "anthurium": 0.48, "shrub": 0.80, "arrow": 0.52, "fern": 0.36, "small anthurium": 0.26, "wide fern": 0.30, "calathea b": 0.30, "small fern": 0.22, "calathea c": 0.28, "anthurium c": 0.32}
    for row, y, step, first in ((back, 0.17, 0.34, 0.16), (front, d - 0.22, 0.29, 0.10)):
        for k, at in enumerate(np.arange(-x + first, x - first + 0.02, step)):
            kind = row[(k + seed) % len(row)]
            m.model(g.grown(kind, size[kind] * tall / 0.5 * rng.uniform(0.85, 1.1), (at + rng.uniform(-0.04, 0.04), y + rng.uniform(-0.03, 0.03), 0.345), rng.uniform(0, math.tau)))
    shoots = [[(at, d - 0.14, 0.37), (at + 0.01, d - 0.03, 0.425), (at + 0.02, d + 0.045, 0.40), (at + 0.03 * s, d + 0.040, 0.25), (at + 0.05 * s, d + 0.035, low)] for at, s, low in ((a, rng.choice((-1, 1)), rng.uniform(0.04, 0.18)) for a in rng.uniform(-x + 0.12, x - 0.12, round(3.2 * wide)))]
    m.model(g.creeping(g.IVY, shoots, seed, (0.04, 0.075), 0.032))
    m.model(g.tufts(np.column_stack([rng.uniform(-x, x, round(20 * wide)), d + rng.uniform(-0.09, 0.012, round(20 * wide)), np.full(round(20 * wide), 0.409)]), seed))
    m.model([g.fallen(np.column_stack([rng.uniform(-x, x, 12), d + 0.05 + 0.4 * rng.random(12) ** 2, np.zeros(12)]), seed)])
    m.solid(-x - 0.02, x + 0.02, 0, d + 0.02, 0, 0.56)
    return m.piece("plant bed", wide, d)


def fountain() -> Piece:
    """It has not run for a hundred years, but rain stands in it. Centred."""
    m, rng = Making(), np.random.default_rng(3)
    wet, dark = replace_shade(STONE, 0.62), replace_shade(STONE_DARK, 0.6)
    outside = [(0.60, 0.0), (0.625, 0.015), (0.625, 0.055), (0.605, 0.075), (0.565, 0.105), (0.555, 0.16), (0.565, 0.27), (0.59, 0.315), (0.625, 0.335), (0.645, 0.355), (0.645, 0.392), (0.630, 0.410), (0.555, 0.412), (0.540, 0.400), (0.525, 0.36)]
    m.add(STONE_LIT, turned([(0.0, 0.0), *map(tuple, smooth(outside, 3)), (0.0, 0.36)], 96))
    m.add(dark, turned([(0.0, 0.361), (0.530, 0.361)][::-1], 64))
    m.add(paint("121a15", rough=0.03, coat=1.0), cylinder(0.531, 0.0015, (0, 0, 0.372), 72))
    m.add(wet, full([(0.17, 0.36), (0.17, 0.385), (0.135, 0.41), (0.095, 0.47), (0.080, 0.54), (0.105, 0.575), (0.105, 0.60), (0.078, 0.625), (0.070, 0.70), (0.095, 0.745), (0.13, 0.775), (0.13, 0.795)], False, 48))
    m.add(STONE, g.lobed([(0.06, 0.785), (0.13, 0.790), (0.22, 0.825), (0.29, 0.875), (0.325, 0.925), (0.345, 0.940), (0.348, 0.955), (0.335, 0.965)], 20, 0.075, 0.80, 0.925), turned([(0.0, 0.905), (0.20, 0.915), (0.30, 0.945), (0.336, 0.965)][::-1], 72))
    m.add(paint("121a15", rough=0.03, coat=1.0), cylinder(0.297, 0.001, (0, 0, 0.944), 60))
    m.add(STONE, full([(0.085, 0.93), (0.085, 0.965), (0.055, 0.985), (0.045, 1.04), (0.070, 1.065), (0.070, 1.085), (0.050, 1.095)], False, 40))
    top, stone = g.finial(0.078, 0.215, STONE_LIT)
    m.add(stone, moved(top, (0, 0, 1.095)))
    a, r = rng.uniform(0, math.tau, 120), np.concatenate([rng.uniform(0.545, 0.64, 80), rng.uniform(0.575, 0.66, 40)])
    m.model(g.tufts(np.column_stack([r * np.cos(a), r * np.sin(a), np.concatenate([np.full(80, 0.408), np.zeros(40)])]), 4, (0.8, 1.9)))
    b = rng.uniform(0, math.tau, 26)
    m.model(g.tufts(np.column_stack([0.332 * np.cos(b), 0.332 * np.sin(b), np.full(26, 0.963)]), 5))
    m.model([g.fallen(np.vstack([g.strewn((0, 0), 0.18, 0.52, 22, 1, 0.370), g.strewn((0, 0), 0.10, 0.28, 7, 2, 0.942), g.strewn((0, 0), 0.66, 1.25, 40, 3)]), 6)])
    m.model(g.trailing(g.IVY, 0.300, 0.955, 7, 7, (0.20, 0.50), (0.04, 0.075), (0.4, 5.6)))
    m.model(g.creeping(g.IVY, [[(0.66 * math.cos(a), 0.66 * math.sin(a), 0.01), (0.60 * math.cos(a + 0.1), 0.60 * math.sin(a + 0.1), 0.20), (0.665 * math.cos(a + 0.2), 0.665 * math.sin(a + 0.2), 0.40), (0.57 * math.cos(a + 0.5), 0.57 * math.sin(a + 0.5), 0.43)] for a in (3.6, 4.0, 5.3)], 8, (0.04, 0.07), 0.03, (-0.3, -1.0, 0.2)))
    for turn in np.arange(3) * math.pi / 6:
        m.solids += [Box((0.61, 0.17, 0.205), (0, 0, 0.205), float(turn)), Box((0.17, 0.61, 0.205), (0, 0, 0.205), float(turn))]
    m.solid(-0.09, 0.09, -0.09, 0.09, 0.41, 1.30)
    m.solid(-0.25, 0.25, -0.25, 0.25, 0.80, 0.95)
    return m.piece("dry fountain", 1.28, 1.28)


def wire_table() -> Piece:
    """A round one of sheet iron, as cafés have them, centred. Goods can stand on it."""
    m, h, r = Making(), 0.70, 0.31
    m.model(g.bistro_table(h, r + 0.008, SHEET_IRON, FLAT_IRON))
    m.model([g.fallen([(0.21, 0.14, h), (-0.19, 0.19, h)], 4, (0.04, 0.06))])
    for turn in np.arange(3) * math.pi / 6:
        m.solids += [Box((r * 0.94, r * 0.34, 0.006), (0, 0, h - 0.006), float(turn)), Box((r * 0.34, r * 0.94, 0.006), (0, 0, h - 0.006), float(turn))]
    m.solid(-0.17, 0.17, -0.17, 0.17, 0, 0.22)
    m.solid(-0.02, 0.02, -0.02, 0.02, 0.22, h - 0.012)
    m.spots.append(Spot((0, 0, h), "medium"))
    return m.piece("garden table", 0.62, 0.0)


def wire_chair() -> Piece:
    """It belongs to that table, and looks along y."""
    m = Making()
    m.model(g.folding_chair(0.42, 0.46, 0.90), (0, -0.01, 0))
    m.solid(-0.17, 0.17, -0.17, 0.17, 0, 0.45)
    m.solid(-0.18, 0.18, -0.21, -0.14, 0.45, 0.90)
    return m.piece("garden chair", 0.4, 0.4)


def plant_steps(seed=0) -> Piece:
    """Pots on a stand with three steps."""
    m, rng = Making(), np.random.default_rng([seed, 71])
    x, kinds = 0.55, ["arrow", "fern", "calathea", "small anthurium", "aloe", "calathea b", "small fern", "anthurium c", "heath"]
    size = {"arrow": 0.34, "fern": 0.24, "calathea": 0.32, "small anthurium": 0.24, "aloe": 0.16, "calathea b": 0.26, "small fern": 0.17, "anthurium c": 0.25, "heath": 0.27}
    number = seed
    for i, (y0, z) in enumerate(((0.0, 0.84), (0.24, 0.56), (0.48, 0.28))):
        for k in range(2):
            m.box(GREY_BOARDS[(i + k) % 3], -x + rng.uniform(-0.006, 0.006), x + rng.uniform(-0.006, 0.006), y0 + 0.117 * k, y0 + 0.117 * k + 0.112, z - 0.022, z, 0.003)
        m.box(GREY_BOARDS[i], -x + 0.02, x - 0.02, y0 + 0.205, y0 + 0.225, z - 0.075, z - 0.024, 0.003)
        m.solid(-x, x, y0, y0 + 0.23, 0, z + 0.16)
        for at in (-0.38, 0.0, 0.38) if i % 2 == 0 else (-0.20, 0.20):
            kind, wide = kinds[(3 * number + number // 3) % 9], rng.uniform(0.155, 0.185)
            number += 1
            m.model(g.potted(kind, wide, size[kind] * rng.uniform(0.9, 1.1), rng.uniform(0, math.tau), rng.choice(("8a5a42", "7d5641", "96694d"))), (at + rng.uniform(-0.03, 0.03), y0 + 0.115, z))
    for s in (1, -1):
        for y, high in ((0.03, 0.818), (0.27, 0.538), (0.51, 0.258), (0.66, 0.258)):
            m.box(GREY_BOARDS[1], *sorted((s * (x - 0.02), s * (x - 0.055))), y - 0.018, y + 0.018, 0, high, 0.003)
        m.box(GREY_BOARDS[2], *sorted((s * (x - 0.055), s * (x - 0.075))), 0.02, 0.70, 0.08, 0.13, 0.003)
    m.model(g.trailing(g.IVY, 0.075, 0.84 + 0.13, seed, 4, (0.25, 0.45), (0.035, 0.065), (0.6, 2.4)), (0.38, 0.115, 0))
    m.model([g.fallen(np.column_stack([rng.uniform(-x, x, 10), rng.uniform(0.72, 1.0, 10), np.zeros(10)]), seed)])
    return m.piece("pots on steps", 1.1, 0.72)


def hanging_basket(seed=0) -> Piece:
    """Of wire and coir, with ferns and a creeper, in a chain from the roof."""
    m, z = Making(), 2.02
    line = [(0.045, z - 0.135), (0.100, z - 0.120), (0.145, z - 0.075), (0.168, z - 0.01), (0.172, z + 0.02)]
    p = turned([(0.0, z - 0.137), *map(tuple, smooth(line, 5)), (0.150, z + 0.015), (0.0, z + 0.010)], 48)
    m.add(g.COIR, (np.asarray(p[0]) * (1 + 0.035 * humps(np.asarray(p[0]), 0.05, seed))[:, None] * (1, 1, 0) + np.asarray(p[0]) * (0, 0, 1), p[1]))
    bars = [tube(np.column_stack([1.02 * r * math.cos(a) * np.ones(len(r)), 1.02 * r * math.sin(a) * np.ones(len(r)), h]), 0.0018, 6) for r, h in (smooth(line, 5).T,) for a in np.arange(12) * math.tau / 12]
    m.add(FLAT_IRON, *bars, ring(0.178, 0.004, (0, 0, z + 0.022), 48, 8), ring(0.150, 0.002, (0, 0, z - 0.075), 40, 6), ring(0.172, 0.002, (0, 0, z - 0.015), 40, 6))
    for a in np.arange(3) * math.tau / 3 + seed:
        m.add(FLAT_IRON, *(moved(scaled(ring(0.0085, 0.0014, sides=10, around=5), (1.0, 1.5, 1.0)), (0.176 * (1 - t) * math.cos(a), 0.176 * (1 - t) * math.sin(a), z + 0.03 + 0.40 * t), a, -0.42 + ACROSS, k % 2 * ACROSS) for k, t in enumerate(np.linspace(0.02, 0.98, 21))))
    m.add(FLAT_IRON, tube([(0, 0, z + 0.43), (0, 0, 3.0)], 0.003, 6), ring(0.012, 0.0025, (0, 0, z + 0.43), 16, 6))
    m.model(g.grown("fern", 0.34, (0, 0, z + 0.01), 1.1 * seed))
    m.model(g.grown("wide fern", 0.24, (0.02, 0.03, z + 0.01), 2.0 + 1.7 * seed))
    m.model(g.trailing(g.CREEPER if seed % 2 else g.IVY, 0.170, z + 0.015, seed, 8, (0.25, 0.62), (0.05, 0.10)))
    m.high, m.low = [*m.high, *m.low], []
    return m.piece("hanging basket", 0.5, 0.5)


def vines(wide=1.6, seed=0) -> Piece:
    """They have grown up a wall."""
    m = Making()
    m.model(g.climbing(g.CREEPER, wide, 2.45, seed, round(4.5 * wide), (0.055, 0.115), step=0.036))
    return m.piece("vines", wide, 0.02)


# ---------------------------------------------------------------- the crypt


CRYPT_STONES = tuple(real("sandstone_cracks", t, rough=0.94, wide=1.5, bump=1.2) for t in ("8b877d", "7b776d", "6b675f", "5b5851"))
GRAVE_TONES = tuple(real("sandstone_cracks", t, rough=0.90, wide=1.0, bump=0.8) for t in ("a5a094", "7f7a6f", "4d4a43"))  # carved: as it is, in shade, and where dirt has gathered
GROUND = real("brown_mud_dry", "2a2219", rough=1.0, wide=0.8)
BRONZE, ROTTEN = real("Metal048C", "5b4a30", rough=0.62), real("weathered_planks", "4a3d30", rough=0.95)


def sarcophagus() -> Piece:
    """A knight lies on its lid, which somebody has pushed aside. Along x."""
    m = Making()
    x, d = 1.02, 0.84
    light, stone, dark = CRYPT_STONES[0], CRYPT_STONES[1], CRYPT_STONES[3]
    foot = ((0.0, 0.0), (0.0, 0.048), (-0.010, 0.056), (-0.016, 0.066), (-0.034, 0.076), (-0.036, 0.090))
    m.model([Part(c.slab(x + 0.05, (d + 0.06) / 2, foot, 0.018, 3, (((-1.07, 0.45, 0.09), 0.055), ((0.42, 0.455, 0.088), 0.030))), stone)], (0, (d + 0.06) / 2, 0))
    front, deep = 0.838, 0.034
    chest = ((0.0, 0.0), (0.0, 0.40), (0.010, 0.408), (0.024, 0.424), (0.030, 0.440), (0.030, 0.470))
    m.model([Part(c.slab(0.962, (front - deep - 0.05) / 2, chest, 0.018, 5, (((0.99, 0.40, 0.47), 0.045),)), stone)], (0, (front - deep + 0.05) / 2, 0.09))
    m.model(c.arcade(-0.965, 0.965, 0.100, 0.500, 6, front, deep, light, dark))
    m.model([Part(moulding([(-0.010, 0.0), (0.014, 0.0), (0.018, 0.012), (0.010, 0.022), (0.022, 0.040), (0.026, 0.060), (-0.010, 0.060)], -0.972, 0.972), light)], (0, front - 0.010, 0.500))
    for s in (1, -1):
        m.model(c.arcade(-0.36, 0.36, 0.100, 0.500, 2, 0.0, 0.020, light, dark), (s * 0.984, 0.43, 0.0), -s * ACROSS)
    m.add(BLACK, _slab(-x + 0.12, x - 0.12, 0.12, d - 0.10, 0.553, 0.5605))
    lid = Making()
    edge = ((0.0, 0.0), (0.0, 0.010), (0.014, 0.020), (0.030, 0.030), (0.032, 0.046), (0.032, 0.062), (0.022, 0.074), (0.006, 0.083), (-0.030, 0.092), (-0.062, 0.115))
    lid.model([Part(c.slab(0.985, 0.388, edge, 0.016, 1, (((1.0, 0.40, 0.03), 0.060), ((-0.55, 0.42, 0.075), 0.028))), light)])
    lid.model(c.cut_in("HERE LIES EDMUND LORD OF THIS HOUSE", 0.030, (0, 0.4215, 0.039), light))
    lid.model(list(c.sleeper(GRAVE_TONES)), (0, 0, 0.112))
    m.put(lid, (0.05, 0.47, 0.565), 0.07)
    m.solid(-x - 0.05, x + 0.05, 0, d + 0.06, 0, 0.09)
    m.solid(-x, x, 0.02, d + 0.02, 0.09, 0.68)
    m.solid(-0.90, 0.92, 0.25, 0.70, 0.68, 0.88)
    return m.piece("sarcophagus", 2.14, 0.92)


def burial_wall(wide=2.55, seed=0) -> Piece:
    """Graves in three rows. Some are closed, and in some lies what is left."""
    m, rng = Making(), np.random.default_rng([seed, 13])
    x, d, columns = wide / 2, 0.32, 3
    step, shades = wide / columns, CRYPT_STONES
    m.box(shades[3], -x + 0.01, x - 0.01, 0, 0.03, 0, 2.30)
    levels = [0.16, 0.86, 1.56]

    def course(z0, z1, y1, count, shift=0.0):
        """A row of cut stones with thin joints."""
        ends = np.concatenate([[-x], np.sort(np.linspace(-x, x, count + 1)[1:-1] + shift + rng.uniform(-0.03, 0.03, count - 1)), [x]])
        for a, b in zip(ends, ends[1:]):
            m.box(shades[rng.integers(3)], a + 0.0022, b - 0.0022, 0, y1 + rng.uniform(-0.003, 0.003), z0 + 0.0015, z1 - 0.0015)

    course(0, 0.16, d + 0.04, 4)
    for k, z in enumerate((0.68, 1.38, 2.08)):
        course(z, z + 0.18, d, 5, 0.12 if k % 2 else 0.0)
    ends = [min(max(-x + step * i, -x + 0.06), x - 0.06) for i in range(columns + 1)]
    for at in ends:
        for z in levels:
            half = z + rng.uniform(0.22, 0.30)
            for low, high in ((z, half), (half, z + 0.52)):
                m.box(shades[rng.integers(3)], at - 0.06, at + 0.06, 0, d + rng.uniform(-0.004, 0.002), low + 0.0015, high - 0.0015)
    top = [(0.0, 0.0), (d + 0.004, 0.0), (d + 0.010, 0.022), (d + 0.030, 0.040), (d + 0.044, 0.050), (d + 0.050, 0.066), (d + 0.050, 0.100), (0.0, 0.100)]
    m.model([Part(moulding(top, -x - 0.02, x + 0.02), shades[0])], (0, 0, 2.26))
    names = iter((("THOMAS", "1688"), ("AGNES", "1702"), ("HENRY", "1731"), ("ELINOR", "1746"), ("GEORGE", "1779")))
    for i in range(columns):
        for j, z in enumerate(levels):
            middle = -x + step * (i + 0.5)
            if (i + 2 * j + seed) % 4 in (0, 1):
                name, year = next(names)
                x0, x1, face = middle - step / 2 + 0.064, middle + step / 2 - 0.064, d - 0.045
                plate = c.upright_slab([(x0, z + 0.004), (x1, z + 0.004), (x1, z + 0.516), (x0, z + 0.516)], 0.05, 0.013, 7 * i + j)
                m.model([Part(plate, shades[0])], (0, face - 0.025, 0))
                line = [(x0 + 0.045, z + 0.048), (x1 - 0.045, z + 0.048), (x1 - 0.045, z + 0.472), (x0 + 0.045, z + 0.472)]
                m.model([Part(moved(edging(line, 0.9 * c.ROLL, closed=True), (0, face, 0)), shades[0])])
                m.model(list(c.shield(0.105, shades[0])), (middle, face + 0.006, z + 0.375))
                m.model(c.cut_in(name, 0.066, (middle, face + 0.0022, z + 0.190), shades[0]) + c.cut_in(year, 0.044, (middle, face + 0.0022, z + 0.112), shades[0]))
                for s in (1, -1):
                    at = (middle + s * 0.255, face, z + 0.29)
                    m.model([Part(moved(turned([(0.0, 0.0), (0.024, 0.0), (0.022, 0.005), (0.013, 0.008), (0.011, 0.016), (0.0, 0.018)], 18), at, 0, 0, -ACROSS), BRONZE), Part(moved(ring(0.032, 0.0052, sides=30, around=9), (at[0], face + 0.016, at[2] - 0.029), 0, 0, ACROSS + 0.10), BRONZE)])
            else:
                bed = [_slab(middle - step / 2 + 0.085 + 0.004 * k, middle + step / 2 - 0.080 - 0.02 * (k % 2), 0.045 + 0.082 * k, 0.122 + 0.082 * k, z + 0.001, z + 0.014) for k in range(3)]
                m.model([Part(join(*(moved(mesh, yaw=0.0) for mesh in bed)), ROTTEN)])
                m.model(c.remains(step - 0.16, 0.26, 3 * i + j + 1, head=j > 0), (middle, 0.03, z + 0.015))
                for s in (1, -1):
                    m.model([Part(moved(cobweb(0.17, rng), (s * (step / 2 - 0.062) + middle, 0.034, z + 0.515), 0.0 if s < 0 else ACROSS), WEB)])
                if rng.random() < 0.6:
                    m.candle(middle + rng.choice((-1, 1)) * 0.24, 0.255, z + 0.001, rng.uniform(0.06, 0.12), 0.018)
    m.solid(-x, x, 0, d + 0.04, 0, 2.36)
    return m.piece("graves in a wall", wide, d)


def altar() -> Piece:
    """A stone table with candles at its back. Goods can stand on it."""
    m = Making()
    x, d, h = 0.58, 0.48, 0.80
    light, stone, dark = CRYPT_STONES[0], CRYPT_STONES[1], CRYPT_STONES[3]
    foot = ((0.0, 0.0), (0.0, 0.050), (-0.012, 0.062), (-0.020, 0.080), (-0.040, 0.100))
    m.model([Part(c.slab(x - 0.03, 0.205, foot, 0.015, 9), stone)], (0, 0.225, 0))
    m.model([Part(c.slab(0.478, 0.150, ((0.0, 0.0), (0.0, h - 0.18)), 0.016, 11), stone)], (0, 0.190, 0.10))
    m.model(c.arcade(-0.482, 0.482, 0.102, h - 0.085, 3, d - 0.082, 0.040, light, dark))
    top = ((-0.058, 0.0), (-0.050, 0.010), (-0.030, 0.020), (-0.012, 0.030), (-0.006, 0.040), (-0.006, 0.0795))
    m.model([Part(c.slab(x, d / 2, top, 0.0145, 13, (((x, d / 2, 0.075), 0.040), ((-0.30, d / 2, 0.078), 0.020))), light)], (0, d / 2, h - 0.080))
    cloth, low = c.cloth_over(0.24, 0.028, d, h, 0.300, PLUM, THREAD)
    m.model(cloth)
    _fringe(m, low, 0.045)
    for at, high, r in ((-0.50, 0.24, 0.028), (-0.42, 0.13, 0.024), (-0.33, 0.18, 0.022), (0.34, 0.12, 0.024), (0.43, 0.21, 0.028), (0.51, 0.10, 0.022)):
        m.add(WAX, moved(turned([(0.0, 0.0), (1.75 * r, 0.0), (1.60 * r, 0.0022), (1.15 * r, 0.0038), (0.0, 0.0040)], 22), (at + 0.002, 0.083, h - 0.0005)))
        m.candle(at, 0.08, h, high, r)
        m.solid(at - r, at + r, 0.08 - r, 0.08 + r, h, h + high)
    m.glows += [shine((-0.42, 0.12, h + 0.33), 80.0, CANDLE, 0.012), shine((0.43, 0.12, h + 0.31), 70.0, CANDLE, 0.012)]
    m.solid(-x, x, 0, d, 0, h)
    m.spots += [Spot((-0.22, d - 0.17, h + 0.004), "medium"), Spot((0.22, d - 0.17, h + 0.004), "small")]
    return m.piece("altar", 1.16, d)


def gravestones(seed=0) -> Piece:
    """Old ones that were put against a wall, behind an iron fence."""
    m, rng = Making(), np.random.default_rng([seed, 17])
    light, stone = CRYPT_STONES[0], CRYPT_STONES[1]
    a = np.linspace(0, math.pi, 17)
    shoulder = np.linspace(0, math.pi / 2, 6)
    tops = [[(-0.22, -0.05), (0.22, -0.05), *zip(0.22 * np.cos(a), 0.66 + 0.20 * np.sin(a))],
            [(-0.18, -0.05), (0.18, -0.05), *map(tuple, c.arch(0.18, 0.60, 0.26, 0.0)[1:-1][::-1])],
            [(-0.20, -0.05), (0.20, -0.05), (0.20, 0.50), *zip(0.20 - 0.055 * np.sin(shoulder), 0.555 - 0.055 * np.cos(shoulder)), *zip(0.145 * np.cos(a), 0.555 + 0.085 * np.sin(a)), *zip(-0.145 - 0.055 * (1 - np.cos(shoulder)), 0.555 - 0.055 * np.sin(shoulder)), (-0.20, 0.50)]]
    half = 0.045
    bar = lambda x0, x1, z0, z1: _slab(x0, x1, half - 0.004, half + 0.009, z0, z1, 0.003)
    for i, (at, lean, turn, colour) in enumerate(((-0.62, 0.10, 0.06, light), (0.02, 0.16, -0.10, stone), (0.60, 0.07, 0.12, light))):
        body, ink = c.upright_slab(tops[i], 2 * half, 0.0125, 3 + i), lambda words, high, z, bend=0.0: c.cut_in(words, high, (0, half + 0.0026, z), colour, bend)
        if i == 0:
            skull = [Part(moved(scaled(mesh, (0.80, 0.42, 0.80)), (0, half - 0.012, 0.640)), light) for mesh, _ in c.skull(None)]
            feathers = [moved(bumpy((0.062 - 0.006 * k, 0.0065, 0.0125), (0, 0, 0), 0.08, k, 8, 12), (s * (0.112 + 0.006 * (k % 2)), half + 0.002, 0.655 + 0.021 * k), 0, s * (0.30 - 0.20 * k)) for k in range(5) for s in (1, -1)]
            parts = [Part(body, light), *(part for mesh, _ in skull for part in c.art.on_all_sides(mesh, light)), Part(join(*feathers), light), *ink("HERE RESTS", 0.036, 0.535), *ink("MARGERY", 0.062, 0.440), *ink("1694", 0.050, 0.355), *ink("AS I AM NOW", 0.026, 0.270), *ink("SO SHALL YOU BE", 0.026, 0.228)]
        elif i == 1:
            cross = [bar(-0.017, 0.017, 0.40, 0.76), bar(-0.095, 0.095, 0.615, 0.650), moved(ring(0.062, 0.0095, sides=36, around=8), (0, half + 0.003, 0.632), 0, 0, ACROSS)]
            parts = [Part(body, stone), Part(join(*cross), stone), *ink("WALTER", 0.056, 0.300), *ink("1658", 0.046, 0.225)]
        else:
            urn = turned([(0.0, 0.0), (0.020, 0.0), (0.018, 0.010), (0.008, 0.018), (0.024, 0.042), (0.034, 0.066), (0.030, 0.082), (0.022, 0.088), (0.026, 0.094), (0.010, 0.106), (0.006, 0.116), (0.0, 0.118)], 20)
            parts = [Part(body, light), Part(moved(scaled(urn, (1, 0.45, 1)), (0, half, 0.490)), light), *ink("BELOVED", 0.044, 0.405), *ink("CECILY", 0.056, 0.315), *ink("1731", 0.046, 0.240)]
        m.model(placed(parts, (0, 0, 0), 0, 0, lean), (at, 0.20, 0.0), turn)
    gx, gy = np.meshgrid(np.linspace(-0.97, 0.97, 78), np.linspace(0.012, 0.785, 34))
    flat = np.column_stack([gx.ravel(), gy.ravel(), 0 * gx.ravel()])
    edge = np.minimum(np.minimum((0.97 - np.abs(gx)) / 0.16, (0.785 - gy) / 0.20), 1.0).clip(0, 1).ravel()
    mound = edge**0.7 * (0.052 + 0.045 * np.exp(-((flat[:, 1] - 0.36) / 0.20) ** 2) + 0.022 * humps(flat, 0.22, 5) + 0.007 * humps(flat, 0.045, 9))
    earth = flat + mound[:, None] * (0, 0, 1)
    m.model([Part(net(earth.reshape(34, 78, 3)), GROUND)])
    top = lambda x, y: (x, y, float(mound[np.argmin((flat[:, 0] - x) ** 2 + (flat[:, 1] - y) ** 2)]))
    m.model(g.tufts([top(x, y) for x, y in [*((0.02 + sx, 0.31 + sy) for sx, sy in zip(rng.uniform(-0.24, 0.24, 5), rng.uniform(-0.02, 0.05, 5))), *((-0.62 + sx, 0.29) for sx in rng.uniform(-0.24, 0.24, 4)), *zip(rng.uniform(-0.85, 0.85, 7), rng.uniform(0.40, 0.70, 7))]], 3, (0.6, 1.3)))
    m.add(g.PEBBLES, *(moved(bumpy((r, 0.8 * r, 0.62 * r), (0, 0, 0), 0.25, k % 9, 6, 9), top(px, py), 2.0 * k) for k, (px, py, r) in enumerate(zip(rng.uniform(-0.90, 0.90, 26), rng.uniform(0.36, 0.76, 26), rng.uniform(0.006, 0.026, 26)))), cap=False)
    m.model([g.fallen([top(px, py) for px, py in zip(rng.uniform(-0.90, 0.90, 46), rng.uniform(0.34, 0.77, 46))], 5)])
    tilt = lambda x, z, y=half: (np.array([x, y * math.cos(0.16) - z * math.sin(0.16), y * math.sin(0.16) + z * math.cos(0.16)]))
    shoots = [[tilt(-0.15, 0.02, 0.055), tilt(-0.17, 0.20, 0.052), tilt(-0.13, 0.40, 0.050), tilt(-0.15, 0.60, 0.050), tilt(-0.09, 0.74, 0.050)], [tilt(-0.12, 0.02, 0.055), tilt(-0.05, 0.12, 0.052), tilt(0.06, 0.17, 0.050), tilt(0.15, 0.30, 0.050)], [tilt(-0.17, 0.03, 0.055), tilt(-0.19, 0.30, 0.04), tilt(-0.185, 0.52, 0.03)]]
    m.model(placed(g.creeping(g.IVY, shoots, 11, (0.035, 0.065), colour="3f3a20"), (0, 0, 0)), (0.02, 0.20, 0.0), -0.10)
    m.solid(-0.90, 0.90, 0, 0.34, 0, 0.86)
    y = 0.80
    m.model(list(c.railing(1.94, 0.865, 13, IRON)), (0, y, 0.0))
    m.solid(-0.98, 0.98, y - 0.02, y + 0.02, 0, 0.86)
    return m.piece("gravestones", 1.96, 0.84)


def vault(stone=STONE_DARK) -> Piece:
    """Stone ribs under the ceiling of a cellar, from its corners and across, centred."""
    m = Making()
    m.high = c.ribs(CRYPT_STONES[1:])
    return m.piece("vault", 6, 6)


def skeleton(seed=0) -> Piece:
    """It has sat there for a long time, with its back against a wall."""
    m = Making()
    m.model(c.skeleton_model())
    m.solid(-0.28, 0.28, 0.04, 0.98, 0, 0.36)
    m.solid(-0.28, 0.28, 0.04, 0.30, 0.36, 0.66)
    m.solid(-0.08, 0.12, 0.06, 0.26, 0.66, 0.88)
    return m.piece("skeleton", 0.6, 1.0)


# ---------------------------------------------------------------- the carriage house


def coach() -> Piece:
    """The family's old coach, along x."""
    m = Making()
    y = 0.78
    m.model(co.coach_model(), (0, y, 0))
    for s in (1, -1):
        lamp = (0.78, y + s * 0.44, 1.32)
        m.candle(lamp[0], lamp[1], 1.256, 0.055, 0.013)
        m.glows.append(shine((lamp[0], lamp[1], 1.345), 120.0, CANDLE, 0.014))
    m.solid(-0.86, 0.72, y - 0.55, y + 0.55, 0.60, 2.0)
    m.solid(0.72, 1.45, y - 0.44, y + 0.44, 0.40, 1.36)
    for s in (1, -1):
        m.solid(-1.40, -0.36, y + s * 0.60 - 0.06, y + s * 0.60 + 0.06, 0, 1.0)
        m.solid(0.56, 1.40, y + s * 0.60 - 0.06, y + s * 0.60 + 0.06, 0, 0.8)
    m.solid(-1.20, 1.30, y - 0.50, y + 0.50, 0.30, 0.60)
    return m.piece("old coach", 2.8, 1.5)


def workbench() -> Piece:
    """Where the coach was mended: thick old boards with a vice, tools and harness over them on the wall."""
    m, rng = Making(), np.random.default_rng(6)
    x, d, h = 0.80, 0.52, 0.84
    wood = co.OLD_WOOD
    for k in range(4):
        m.box(wood[k % 3], -x + rng.uniform(0, 0.012), x - rng.uniform(0, 0.012), d * k / 4 + 0.0015, d * (k + 1) / 4 - 0.0015, h - 0.052, h - rng.uniform(0, 0.003), 0.004)
    m.box(wood[1], -x + 0.03, x - 0.03, d - 0.050, d - 0.016, h - 0.165, h - 0.053, 0.003)
    for s in (1, -1):
        for y in (0.045, d - 0.130):
            m.box(wood[2], s * (x - 0.09) - 0.041, s * (x - 0.09) + 0.041, y, y + 0.080, 0, h - 0.053, 0.004)
        m.box(wood[0], s * (x - 0.09) - 0.022, s * (x - 0.09) + 0.022, 0.12, d - 0.125, 0.135, 0.200, 0.003)
    for k in range(3):
        m.box(wood[(k + 1) % 3], -x + 0.05, x - 0.05, 0.052 + 0.134 * k, 0.183 + 0.134 * k, 0.202, 0.235 - 0.002 * k, 0.003)
    for k in range(9):  # the boards behind it
        m.model(co.plank(1.6 / 9 - 0.004, 0.84, 0.018, 20 + k), (-x + 1.6 / 9 * (k + 0.5), 0.014, 1.02))
    hang = lambda at, z: m.model([Part(join(tube([(at, 0.018, z), (at, 0.046, z - 0.002), (at, 0.052, z + 0.008)], 0.0030, 7)), co.IRON)])  # noqa: E731
    flat = lambda model, at, turn=0.0: m.model(placed(model, (0, 0, 0), 0, turn), at)  # noqa: E731
    flat(scan("handsaw_wood", turn=90), (-0.60, 0.030, 1.455), 1.52)
    flat(scan("wooden_axe", turn=90), (-0.35, 0.030, 1.19), 0.05)
    flat(scan("crowbar_01", turn=90), (-0.19, 0.030, 1.24), -0.04)
    for at, z in ((-0.60, 1.795), (-0.33, 1.775), (-0.19, 1.80), (0.06, 1.795), (0.085, 1.795), (0.44, 1.80), (0.68, 1.79), (0.70, 1.62)):
        hang(at, z)
    m.box(wood[0], -0.115, 0.275, 0.024, 0.050, 1.135, 1.160, 0.003)  # a rail for chisels
    for k, (long, blade) in enumerate(((0.25, 0.030), (0.24, 0.022), (0.26, 0.016), (0.22, 0.010), (0.25, 0.036), (0.23, 0.013))):
        m.model(co.chisel(long, blade, k), (-0.085 + 0.066 * k, 0.062, 1.150 - 0.53 * long), rng.uniform(-0.15, 0.15))
    m.box(wood[2], -0.115, 0.275, 0.074, 0.086, 1.135, 1.160, 0.003)
    m.model([Part(moved(co.strap(line, 0.020), (0, y, 0)), colour) for line, y, colour in (
        ([(0.055, 0, 1.800), (0.020, 0, 1.66), (0.010, 0, 1.42), (0.060, 0, 1.27), (0.115, 0, 1.40), (0.105, 0, 1.64), (0.070, 0, 1.800)], 0.044, co.HIDE), ([(0.080, 0, 1.800), (0.040, 0, 1.62), (0.055, 0, 1.36), (0.105, 0, 1.31), (0.150, 0, 1.47), (0.125, 0, 1.67), (0.095, 0, 1.800)], 0.053, co.HIDE_WORN),
        ([(0.022, 0, 1.52), (0.070, 0, 1.505), (0.122, 0, 1.525)], 0.058, co.HIDE))])
    m.model([Part(join(*(moved(ring(0.020, 0.0035, sides=20, around=7), (at, 0.060, z), 0, 0, ACROSS) for at, z in ((0.020, 1.52), (0.124, 1.525)))), co.BRASS)])
    m.model([Part(scaled(mesh, 0.86), colour) for mesh, colour in co.collar()], (0.44, 0.018, 1.795))
    m.model([Part(moved(co.horseshoe(wide), (at, 0.026, z), 0, turn), co.TYRE) for at, z, turn, wide in ((0.68, 1.715, 0.05, 0.13), (0.70, 1.548, -0.09, 0.12))])
    for name, at, turn, size in (("wooden_bucket_01", -0.54, 25, (None, None, 0.50)), ("planter_pot_clay", -0.20, 0, (0.24, None, None)), ("metal_toolbox", 0.17, 8, (0.42, None, None)), ("oil_tin", 0.47, -20, (None, None, 0.22)), ("can_rusted", 0.585, 40, (None, None, 0.15))):
        m.model(scan(name, size, turn=turn, back=False), (at, 0.255, 0.2345))
    m.model(scan("bench_vice_01", (0.185, 0.325, 0.200), back=False), (0.52, d + 0.040, h - 0.060))
    for k, (at, y, turn) in enumerate(((-0.62, 0.20, 0.3), (-0.55, 0.33, 1.9))):
        m.model(placed(co.chisel(0.24, 0.02 + 0.01 * k, k), (0, 0, 0), 0, ACROSS), (at, y, h + 0.012), turn)
    m.model([Part(moved(co.horseshoe(0.125), (0, 0, 0), roll=-ACROSS), co.TYRE)], (-0.24, 0.26, h + 0.001), 0.8)
    m.add(co.IRON, *(moved(moved(join(cylinder(0.0016, 0.028, (0, 0, 0.028), 6), cylinder(0.0038, 0.0008, (0, 0, 0.056), 8)), lean=ACROSS), (at, y, h + 0.0035), turn) for at, y, turn in zip(rng.uniform(-0.12, 0.26, 17), rng.uniform(0.18, 0.42, 17), rng.uniform(0, math.tau, 17))))
    m.solid(-x, x, 0, d + 0.06, 0, h)
    m.solid(0.42, 0.62, d - 0.12, d + 0.20, h, h + 0.11)
    m.solid(-x, x, 0, 0.07, h, 1.86)
    return m.piece("workbench", 1.6, 0.6)


def hay() -> Piece:
    """Three bales, with a pitchfork in one of them."""
    m = Making()
    for k, (x, y, z, turn) in enumerate(((-0.42, 0.28, 0.0, 0.05), (0.42, 0.30, 0.0, -0.06), (-0.05, 0.27, 0.40, 0.12))):
        m.model(co.bale((0.405, 0.245, 0.200), k), (x, y, z), turn)
    m.model([co.wisps(0.95, 0.52, 0.98, 300, 3)])
    m.model(co.pitchfork((0.545, 0.345, 0.30), (0.68, 0.20, 1.55)))
    m.solid(-0.84, 0.84, 0, 0.56, 0, 0.40)
    m.solid(-0.47, 0.37, 0, 0.54, 0.40, 0.80)
    m.solid(0.52, 0.72, 0.16, 0.36, 0.40, 1.56)
    return m.piece("hay", 1.7, 0.58)


def leaning_wheel() -> Piece:
    """A wheel that waits for a new spoke, and two boards."""
    m = Making()
    m.model(placed([Part(moved(mesh, (0, 0, 0.47), 0, 0.35), colour) for mesh, colour in co.wheel(0.46, 12, True, (4,))], (0, 0.20, 0), 0, 0, 0.17))
    m.model(placed(co.plank(0.18, 0.75, 0.032, 1), (0, 0, 0), 0, 0, 0.12), (0.62, 0.12, 0.0), 0.2)
    m.model(placed(co.plank(0.14, 0.92, 0.032, 2), (0, 0, 0), 0, 0, 0.12), (0.80, 0.14, 0.0), -0.1)
    m.solid(-0.48, 0.48, 0, 0.26, 0, 0.95)
    m.solid(0.50, 0.90, 0, 0.22, 0, 0.92)
    return m.piece("old wheel", 1.0, 0.26)


# ---------------------------------------------------------------- the two passages


def bell_board() -> Piece:
    """Bells on springs with which the servants were called, and below each the name of a room."""
    m = Making()
    z, wood = 1.96, CASK[0]
    m.box(wood, -0.62, 0.62, 0, 0.020, z - 0.160, z + 0.120, 0.003)
    m.add(wood, cased(-0.62, 0.62, 0, 0.018, cornice(z + 0.108, z + 0.146, 0.030)), moulding([(0.0, z - 0.176), (0.026, z - 0.176), (0.031, z - 0.170), (0.031, z - 0.163), (0.025, z - 0.156), (0.0, z - 0.156)], -0.632, 0.632), _slab(-0.60, 0.60, 0, 0.028, 2.292, 2.330, 0.003))
    bell = lathe([(0, 0.0400), (0.010, 0.0395), (0.018, 0.0340), (0.0225, 0.0240), (0.0268, 0.0120), (0.0325, 0.0020), (0.0342, 0.0), (0.0360, 0.0012), (0.0342, 0.0060), (0.0288, 0.0160), (0.0247, 0.0270), (0.0204, 0.0370), (0.0125, 0.0430), (0.0060, 0.0455), (0.0060, 0.0510), (0, 0.0520)], 40)
    clapper = join(tube([(0, 0, 0.040), (0.002, 0, 0.016), (0.003, 0, 0.0)], 0.0011, 6), ellipsoid((0.0058, 0.0058, 0.0062), (0.003, 0, -0.003), 8, 12))
    a = np.linspace(0, 1, 46)
    spiral = np.column_stack([np.cos(-4.5 * math.pi * a), np.sin(-4.5 * math.pi * a)]) * (0.005 + 0.018 * a)[:, None]
    strip = np.vstack([spiral, curve([(0.0, -0.023), (-0.017, -0.0245), (-0.034, -0.030), (-0.043, -0.041), (-0.044, -0.052)], 16)[1:]])
    for i, (x, name) in enumerate(zip(np.linspace(0.52, -0.52, 7), ("DRAWING RM", "LIBRARY", "PARLOUR", "BEDROOM", "GALLERY", "MUSIC RM", "HALL"))):
        at, size = np.array([x + 0.022, 0.0, z + 0.052]), (0.92, 1.08, 1.0, 1.12, 0.96, 1.04, 0.90)[i]
        m.add(IRON, sheet(np.stack([np.column_stack([at[0] + strip[:, 0], np.full(len(strip), y), at[2] + strip[:, 1]]) for y in (0.040, 0.049)], axis=1), 0.0012), moved(cylinder(0.0042, 0.026, sides=12), (at[0], 0.026, at[2]), 0, 0, ACROSS), cap=False)
        m.add(AGED, _slab(at[0] - 0.013, at[0] + 0.013, 0.0195, 0.0225, at[2] - 0.030, at[2] + 0.030, 0.001), *(put(screw(0.0034, 0.0014, 12), (at[0], 0.0225, at[2] + s * 0.022), (0, 1, 0)) for s in (1, -1)))
        arm = [(at[0], 0.031, at[2]), (at[0] + 0.020, 0.031, at[2] + 0.012), (at[0] + 0.034, 0.031, at[2] + 0.004)]  # the crank, and the wire that pulls it
        m.add(AGED, beam(arm[0], arm[1], 0.0024, 0.008), beam(arm[1], arm[2], 0.0024, 0.008))
        m.add(WIRE, tube([arm[2], (at[0] + 0.035, 0.030, z + 0.100), (at[0] + 0.035, 0.0335, z + 0.150), (at[0] + 0.033, 0.030, 2.300), (at[0] + 0.033, 0.030, 2.325), (at[0] + 0.033, 0.002, 2.345)], 0.0010, 6), cap=False)
        swing = 0.32 if i == 4 else 0.05 * math.sin(5.0 * i)
        hung = [Part(scaled(moved(mesh, (0, 0, -0.050)), (size,) * 3), colour) for mesh, colour in ((bell, AGED), (clapper, IRON))]
        m.model(placed(hung, (at[0] - 0.044, 0.0445, at[2] - 0.050), 0, swing))
        m.box(CREAM, x - 0.054, x + 0.054, 0.0190, 0.0222, z - 0.132, z - 0.100, 0.001)
        m.add(BLACK, writing(name, 0.0112, (x, 0.0226, z - 0.1216)), cap=False)
        m.add(AGED, *(put(screw(0.0021, 0.0010, 10), (x + s * 0.0495, 0.0222, z - 0.116), (0, 1, 0)) for s in (1, -1)))
    m.add(AGED, *(put(screw(0.0045, 0.0018, 14), (s * 0.600, 0.020, z + dz), (0, 1, 0)) for s in (1, -1) for dz in (-0.135, 0.090)))
    return m.piece("servants' bells", 1.24, 0.1)


def pipes(points, into=True) -> Piece:
    """Old pipes along a wall, over places (x, z): a thick one wrapped in canvas, and to its left, seen along it, a thin one of
    copper. Their ends bend `into` the wall, or go on straight."""
    m, points = Making(), np.asarray(points, dtype=float)
    way = np.diff(points, axis=0)
    left = np.column_stack([-way[:, 1], way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True)
    aside = np.array([left[max(i - 1, 0)] if i in (0, len(left)) else left[i - 1] + left[i] for i in range(len(points))])
    for far, r, colour in ((0.0, 0.026, LAGGING), (0.075, 0.0150, COPPER)):
        path = np.insert(points + far * aside, 1, 0.045, axis=1)
        ends = np.vstack([path[:1] * (1, 0, 1), path, path[-1:] * (1, 0, 1)]) if into else path
        if far:
            m.add(colour, pipe(ends, r, 0.036, 18, 7), cap=False)
        else:
            p = even(bent(ends, 0.044, 9), 0.0135)
            m.add(colour, tube(p, r * (1 + 0.075 * ((np.arange(len(p)) % 5) / 5) + 0.03 * humps(p, 0.07, 5)), 18), cap=False)
        for a, b in zip(path, path[1:]):
            long, way = np.linalg.norm(b - a), (b - a) / np.linalg.norm(b - a)
            for k in range(1, 2 + int(long / 0.9)):
                at = a + way * long * (k - 0.35) / (1 + int(long / 0.9))
                m.add(IRON, *(put(ring(r + 0.0035, 0.0022, (0, 0, z), 26, 6), at, way) for z in (0, 0.012)), put(lathe([(r + 0.0015, 0.0), (r + 0.0045, 0.0), (r + 0.0045, 0.012), (r + 0.0015, 0.012)], 26), at, way), beam(at * (1, 0, 1), at - (0, r, 0), 0.012, 0.016))
                if far:
                    m.add(BRASS, put(lathe([(r, -0.024), (r + 0.004, -0.023), (r + 0.004, -0.012), (r + 0.0015, -0.011), (r + 0.0015, 0.011), (r + 0.004, 0.012), (r + 0.004, 0.023), (r, 0.024)], 24), at + 0.16 * way, way))
    return m.piece("pipes", 1.0, 0.1)


def sham_door(wood=OAK) -> Piece:
    """A door that nobody can open, on a wall."""
    m = Making()
    x, top, y = 0.395, 2.030, 0.038
    sides, middle = 0.110, 0.0475
    for a, b, z0, z1 in ((-x, -x + sides, 0.012, top), (x - sides, x, 0.012, top), (-x + sides, x - sides, 0.012, 0.225), (-x + sides, x - sides, 0.880, 1.050), (-x + sides, x - sides, top - 0.115, top), (-middle, middle, 0.225, 0.880), (-middle, middle, 1.050, top - 0.115)):
        m.box(wood, a + 0.0004, b - 0.0004, 0.004, y, z0 + 0.0004, z1 - 0.0004, 0.0012)
    for a, b in ((-x + sides, -middle), (middle, x - sides)):
        for z0, z1 in ((0.225, 0.880), (1.050, top - 0.115)):
            m.add(wood, framed(FIELDED, a, b, z0, z1, y - 0.014))
    m.box(BLACK, -x - 0.006, x + 0.006, 0, 0.012, 0.0, top + 0.006)
    around = [(-x - 0.006, 0.0), (-x - 0.006, top + 0.006), (x + 0.006, top + 0.006), (x + 0.006, 0.0)]
    m.add(OAK_BLACK, moved(edging(around, [(0.0, -0.034), *ARCHITRAVE[1:-1], (0.110, -0.034)]), (0, 0.034, 0)), cap=False)
    m.box(OAK_BLACK, *(-x - 0.122, -x - 0.004), 0, 0.068, 0, 0.175, 0.003)
    m.box(OAK_BLACK, *(x + 0.004, x + 0.122), 0, 0.068, 0, 0.175, 0.003)
    m.add(OAK_BLACK, cased(-x - 0.112, x + 0.112, 0, 0.058, cornice(top + 0.112, top + 0.158, 0.026)))
    m.add(BRASS, put(lathe([(0, 0), (0.026, 0.0), (0.026, 0.003), (0.021, 0.006), (0.010, 0.009), (0.0085, 0.024), (0.012, 0.031), (0.022, 0.038), (0.0275, 0.048), (0.0265, 0.057), (0.018, 0.064), (0, 0.066)], 36), (x - 0.055, y, 0.965), (0, 1, 0)), *(hinge(-x - 0.002, y + 0.001, z, 0.10) for z in (0.28, 1.02, 1.80)))
    m.model(keyhole(x - 0.055, y, 0.895, BRASS))
    return m.piece("shut door", 1.0, 0.06)


def corner_passage(paper: Paper, panel: Paint, wall: Paint, free=0.80) -> Piece:
    """The inner walls of a room in which a passage leads from its eastern door to its northern one. What is
    behind them is closed for good."""
    m = Making()
    end = 2.94
    m.put(inner_wall(-free, end, paper, panel, wall, 1), (0, -free, 0), 0.0)
    m.put(inner_wall(-end, free, paper, panel, wall, 2), (-free, 0, 0), -ACROSS)
    m.put(inner_wall(-end, -free, paper, panel, wall, 3, corners=(0, 1)), (0, free, 0), math.pi)
    m.put(inner_wall(free, end, paper, panel, wall, 4, corners=(1, 0)), (free, 0, 0), ACROSS)
    m.box(OAK_LIT, free - 0.012, free + 0.030, free - 0.012, free + 0.030, 0, 2.42)
    m.box(OAK_BLACK, -free - 0.12, -free, -free - 0.12, -free, 0, 2.60)
    m.solid(-end, end, -end, -free, 0, 2.60)
    m.solid(-end, -free, -free, end, 0, 2.60)
    m.solid(free, end, free, end, 0, 2.60)
    return m.piece("inner walls", 6, 6)


def zigzag_passage(paper: Paper, panel: Paint, wall: Paint, over=0.20, at=0.75, outer=1.90) -> Piece:
    """Two inner walls, one from each side, that have to be walked around, between the northern and the southern
    door. The first comes from the east at y = `at` and goes `over` beyond the middle, the second from the west."""
    m = Making()
    end, half = 2.94, 0.06
    m.put(inner_wall(-end, end, paper, panel, wall, 5), (-outer, 0, 0), -ACROSS)
    m.put(inner_wall(-end, end, paper, panel, wall, 6), (outer, 0, 0), ACROSS)
    for s in (1, -1):  # the first, and then the same one turned around
        side = Making()
        side.put(inner_wall(-over + 0.012, outer, paper, panel, wall, 7, half, (1, 0)), (0, at + half, 0), 0.0)
        side.put(inner_wall(-outer, over - 0.012, paper, panel, wall, 8, half, (0, 1)), (0, at - half, 0), math.pi)
        side.box(OAK_LIT, -over, -over + 0.024, at - half - 0.012, at + half + 0.012, 0, 2.42)
        tip = Making()  # where the mouldings go around its end
        for line, colour in ((BASE, panel), (RAIL, paper.rail), (CORNICE, PLASTER)):
            tip.add(colour, moulding(line, -half, half, (1, 1)))
        side.put(tip, (-over + 0.012, at, 0), ACROSS)
        m.put(side, yaw=0.0 if s > 0 else math.pi)
        m.solids.append(Box(((outer + over) / 2, half, 1.30), (s * (outer - over) / 2, s * at, 1.30)))
        m.solid(*sorted((s * outer, s * end)), -end, end, 0, 2.60)
    return m.piece("inner walls", 6, 6)
