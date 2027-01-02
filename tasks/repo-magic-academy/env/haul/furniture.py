"""What stands in the rooms. Every piece has its back at y = 0, reaches into the room along y, and
is centred on x = 0. Some of them have spots where a valuable may stand.

Where a picture shows open space, under a table for example, nothing is solid. Only the low gaps
under cabinets, sofas and beds are filled.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import NamedTuple

import numpy as np

from haul.cabinets import HOLE, bleached, books, bun, crate, cut_out, cutting_board, flanks, front, handle_of_rope, letter, lighter, moulded, pen, pile, plinth, runner, stencilled, stretched, tea_chest, towel
from haul.fine import folds, humps, lathe, net, shaded
from haul.forms import curve
from haul.hardware import pipe, put, screw, sheet
from haul.joinery import FIELDED, RAISED, box_of, cased, cornice, edging, even, fluted, foliage, framed, loft, moulding, tiled
from haul.paint import Paint, paint
from haul.parlour import AGED, SOOT, STRAP, WICK, bent, candlestick, flame, harness, hearth, pillow, sawn, spread, turned_leg, velvet
from haul.shapes import (
    Box,
    Mesh,
    Model,
    Part,
    Skin,
    _round_rectangle,
    block,
    bounds,
    cylinder,
    ellipsoid,
    join,
    merged,
    moved,
    parted,
    placed,
    prism,
    ring,
    rounded_block,
    scaled,
    tube,
    turned,
    upright,
)
from haul.stuff import real, scan
from haul.things import BRASS, CREAM, DARK, GOLD, PAPER, WOOD, full

OAK, OAK_DARK = real("oak_veneer_01", "7d5733", rough=0.42, wide=0.9, coat=0.25), real("dark_wood", "4a2d1c", rough=0.42, wide=0.9, coat=0.25)
WALNUT, WALNUT_DARK = real("rosewood_veneer1", "5c3420", rough=0.35, wide=1.1, coat=0.4), real("lacquered_cherry_wood", "331d12", rough=0.32, wide=0.8, coat=0.4)
CHERRY = real("lacquered_cherry_wood", "43281b", rough=0.38, wide=0.8, coat=0.25)
MARBLE = real("Marble020", "c4bdb0", rough=0.2)
STEEL, IRON = real("Metal009", "8f9294", rough=0.38), real("Metal028", "2d2e2f", rough=0.5)
LINEN = real("rough_linen", "d9d1c1", rough=0.9)
LEAF, LEAF_DARK = paint("4f7d46", rough=0.7), paint("35592f", rough=0.7)
BOOKS = [real("fabric_leather_01", c, rough=0.62, wide=0.3) for c in ("6a2a28", "2f4256", "3a4d36", "7a5f36", "4a3550")]
MARBLE_DARK, LACQUER = real("Marble006", "2b2826", rough=0.52), real("Plastic006", "1f1b18", rough=0.24, coat=0.5)
IVORY, EBONY = real("Plastic010", "d6cab0", rough=0.36, coat=0.2), real("Plastic006", "100f0e", rough=0.3)
BROCADE, RUNNER = (real("floral_jacquard", c, rough=0.8, metal=0.0, wide=0.4) for c in ("43344a", "4b1c1f"))
SHEETS, TARTAN, THREAD = real("rough_linen", "bdb4a4", rough=0.95, bump=2.5), real("wool_boucle", "4a3d30", rough=0.95, metal=0.0), real("crepe_satin", "675230", rough=0.6, metal=0.1)
EDGE = 0.17  # a spot's distance from the front edge


class Spot(NamedTuple):
    at: tuple[float, float, float]
    size: str  # of what may stand there


class Glow(NamedTuple):
    """A light that belongs to a piece."""

    at: tuple[float, float, float]
    radius: float
    colour: tuple[float, float, float]
    strength: float


@dataclass(frozen=True)
class Piece:
    name: str
    model: Model
    solids: list[Box]
    width: float
    depth: float
    spots: tuple[Spot, ...] = ()
    glows: tuple[Glow, ...] = field(default=())
    high: Model = field(default_factory=list)  # what of it is hidden, as upper walls are, from cameras outside


def _slab(x0, x1, y0, y1, z0, z1, round_by=0.0):
    half = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    middle = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    return rounded_block(half, round_by, middle) if round_by else block(half, middle)


def _solid(x0, x1, y0, y1, z0, z1) -> Box:
    half = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    return Box(half, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def _solid_legs(w, d, h, thick=0.022, inset=0.03, at=(0.0, 0.0)) -> list[Box]:
    return [
        Box((thick, thick, h / 2), (at[0] + x, at[1] + y, h / 2))
        for x in (-w / 2 + inset, w / 2 - inset)
        for y in (inset, d - inset)
    ]


def _legs(*sizes, **more):
    return [block(leg.half, leg.center) for leg in _solid_legs(*sizes, **more)]


# ---------------------------------------------------------------- along the walls

OLD_OAK, OLD_OAK_DARK = (real("oak_veneer_01", c, rough=0.5, wide=0.8, coat=0.15) for c in ("6d5139", "553e29"))
MAHOGANY, MAHOGANY_DARK = (real("rosewood_veneer1", c, rough=0.42, wide=1.4, coat=0.2) for c in ("523525", "3d271a"))
OLD_MARBLE = real("Marble020", "aea08f", rough=0.24, wide=1.1)
HANDLES, NICKEL = real("Metal007", "86683a", rough=0.42), real("Metal038", "8d8b86", rough=0.34)  # of brass that nobody polishes
CERAMIC, TOWEL, STRIPES = real("Plastic010", "d9d4c6", rough=0.14, lay="grain", coat=0.5), real("rough_linen", "b3ab99", rough=0.95, wide=0.36, bump=2.0), real("rough_linen", "6b3833", rough=0.95, wide=0.36, bump=2.0)
PALE, WEATHERED = ([real(name, c, rough=0.82, wide=1.6) for c in colours] for name, colours in (("raw_plank_wall", ("8a7050", "7a6246", "857054")), ("weathered_brown_planks", ("85745e", "746450", "917f69"))))
PLYWOOD, TIN, BEECH = real("plywood", "a3937a", rough=0.75, wide=0.6), real("rusty_metal_sheet", "85827a", rough=0.5, wide=0.8), real("oak_veneer_01", "8a6f4b", rough=0.8, wide=0.55)
RACKING = real("green_metal_rust", "5c645b", rough=0.5)
STRAW, ROPE = real("thatch_roof_angled", "7d6c48", rough=0.95), real("Rope001", "6b5b42", rough=0.95)
ENAMEL = real("Metal028", "2b2f33", rough=0.28, metal=0.0, lay="own", coat=0.6)


def sideboard(light=OLD_OAK, dark=OLD_OAK_DARK) -> Piece:
    w, d, h = 1.30, 0.45, 0.84
    x, y = w / 2 - 0.024, d - 0.045
    model = [
        Part(join(_slab(0.012 - x, x - 0.012, 0, y, 0.06, h - 0.028), plinth(-x, x, y + 0.021, 0.128, low=0.055), *(bun(s * (x - 0.05), b) for s in (1, -1) for b in (0.05, y - 0.03))), dark),
        Part(moulded(w, d, h), light),
        *flanks(x, y, 0.128, h - 0.028, dark, light),
        *front(-x, x, y, 0.125, h - 0.028, [(0.150, 0.630, 3, (1.0,)), (0.656, 0.788, 3, None)], dark, light, HANDLES),
        *runner(-w / 2, w / 2, 0.095, 0.365, h, 0.13, TOWEL, STRIPES),
        *pile(0.205, 0.105, h + 0.0005, 2, 3, 0.12),
    ]
    y = d - EDGE
    spots = (Spot((-0.45, y, h), "medium"), Spot((0.0, y, h), "tiny"), Spot((0.42, y, h), "small"))
    return Piece("sideboard", model, [_solid(-w / 2, w / 2, 0, d, 0, h)], w, d, spots)


def dresser() -> Piece:
    w, d, h = 1.10, 0.46, 0.90
    model = [*scan("GothicCommode_01", (w, d, h), tint="452c1e"), *placed(scan("ornate_mirror_01", (0.53, None, 0.63)), (0, 0.040, h), 0, 0, 0.055)]  # it leans on the wall
    y = d - EDGE
    spots = (Spot((-0.38, y, h), "small"), Spot((0.0, y, h), "tiny"), Spot((0.38, y, h), "tiny"))
    solids = [_solid(-w / 2, w / 2, 0, d, 0, h), _solid(-0.29, 0.29, 0.0, 0.06, h, h + 0.63)]
    return Piece("dresser", model, solids, w, d, spots)


def desk() -> Piece:
    w, d, h = 1.30, 0.62, 0.75
    y, low = d - 0.055, h - 0.035
    chest = [
        Part(join(_slab(-0.153, 0.153, 0, y, 0.02, low), plinth(-0.165, 0.165, y + 0.021, 0.075)), MAHOGANY_DARK),
        *flanks(0.165, y, 0.075, low, MAHOGANY_DARK, MAHOGANY, stile=0.045),
        *front(-0.165, 0.165, y, 0.070, low, [(z, z + 0.185, 1, None) for z in (0.092, 0.300, 0.508)], MAHOGANY_DARK, MAHOGANY, HANDLES, stile=0.020),
    ]
    lines = [_slab(-0.545, 0.545, b, b + 0.002, h, h + 0.0004) for b in (0.085, 0.523)] + [_slab(a, a + 0.002, 0.085, 0.525, h, h + 0.0004) for a in (-0.545, 0.543)]
    model = [
        *placed(chest, (0.468, 0, 0)), *placed(chest, (-0.468, 0, 0)),
        Part(_slab(-0.31, 0.31, 0, 0.018, 0.28, low), MAHOGANY_DARK),
        Part(moulded(w, d, h, 0.035), MAHOGANY),
        Part(_slab(-0.56, 0.56, 0.07, 0.54, h - 0.002, h + 0.0002), real("leather_white", "2c3f33", rough=0.5, wide=0.4)),
        Part(join(*lines), HANDLES),
        *_bankers_lamp((-0.50, 0.14), (-0.42, 0.22), h),
        *letter(0.06, 0.215, h + 0.0004, 0.10, 1, 0), *letter(0.10, 0.225, h + 0.0012, -0.13, 2), *letter(-0.43, 0.42, h + 0.0004, 0.30, 5), *pen(-0.500, 0.510, h + 0.0010, -0.94, EBONY, HANDLES, NICKEL),
        *pile(0.50, 0.12, h, 3, 4, -0.12),
    ]
    y = d - EDGE
    solids = [
        _solid(-w / 2, w / 2, 0, d, h - 0.035, h),
        _solid(-w / 2, -w / 2 + 0.36, 0, d - 0.03, 0, h - 0.035),
        _solid(w / 2 - 0.36, w / 2, 0, d - 0.03, 0, h - 0.035),
        _solid(-0.56, -0.44, 0.08, 0.20, h, h + 0.016),
        _solid(-0.51, -0.49, 0.13, 0.15, h, h + 0.28),
        _solid(-0.51, -0.33, 0.13, 0.31, h + 0.26, h + 0.36),
    ]
    glow = Glow((-0.42, 0.23, h + 0.25), 0.03, (1.0, 0.78, 0.48), 9000)
    spots = (Spot((-0.02, y, h), "tiny"), Spot((0.40, y, h), "small"))
    return Piece("desk", model, solids, w, d, spots, (glow,))


def _bankers_lamp(foot, over, z) -> Model:
    """A lamp of brass on a table at that height, whose green glass shade hangs over some place."""
    (x, y), (a, b), up = foot, over, z + 0.292
    base = moved(full([(0.060, 0.0), (0.060, 0.006), (0.052, 0.011), (0.022, 0.015), (0.012, 0.027), (0.008, 0.034)], False, 32), (x, y, z))
    stem = pipe([(x, y, z + 0.02), (x, y, z + 0.374), (a, b, z + 0.374), (a, b, z + 0.345)], 0.005, 0.028, 12, 8)
    t = np.linspace(-1.62, 1.62, 33)

    def bent(r) -> Skin:
        """Half a pipe of glass."""
        v, f = sheet([np.column_stack([np.full(33, end), b + r * np.sin(t), up + 1.12 * r * np.cos(t)]) for end in np.linspace(a - 0.09, a + 0.09, 13)], 0.0022)
        out = np.column_stack([0 * v[:, 0], v[:, 1] - b, (v[:, 2] - up) / 1.12**2])
        outside = np.where(np.hypot(v[:, 1] - b, (v[:, 2] - up) / 1.12) > r, 1, -1)
        return Skin(v, f, np.zeros((len(v), 2)), out * (outside / np.linalg.norm(out, axis=1))[:, None])

    shade, rest = [], bent(0.055)
    for k in range(9):  # the closer to the bulb, the more light comes through
        near = np.exp(-(((rest[0][:, 0] - a) / 0.08) ** 2)) * (0.5 + 0.5 * np.clip((rest[0][:, 2] - up) / 0.06, 0, 1))
        glass, rest = parted(rest, near - 0.14 - 0.86 * (k + 1) / 9) if k < 8 else (rest, None)
        shade.append(Part(glass, paint("114825", rough=0.06, glow=0.028 * 1.2**k, coat=1.0, lay="own")))
    half = [(0.054 * math.sin(s), 0.060 * math.cos(s)) for s in t[::-1]]
    ends = [moved(upright(half, 0.0015), (end, b, up), math.pi / 2) for end in (a - 0.09, a + 0.09)]
    bulb = moved(cylinder(0.012, 0.045, sides=16), (a, b, up + 0.018), 0, math.pi / 2)
    caps = [moved(turned([(0, 0), (0.0105, 0), (0.0105, 0.003), (0.0070, 0.006), (0.0050, 0.012), (0, 0.013)], 16), (a + 0.090 * s, b, up + 0.030), 0, s * math.pi / 2) for s in (1, -1)]
    chain = pipe([(a + 0.05, b + 0.052, up + 0.004), (a + 0.05, b + 0.053, up - 0.060)], 0.0011, 0, 6), cylinder(0.0032, 0.0075, (a + 0.05, b + 0.053, up - 0.066), 10)
    return [Part(join(base, stem, *caps, *chain), HANDLES), *shade, Part(join(*ends), paint("114825", rough=0.06, glow=0.028, coat=1.0)), Part(bent(0.051), paint("f0e2bd", rough=0.6, glow=1.6, lay="own")), Part(bulb, paint("ffd9a0", glow=7.0))]


def kitchen_counter(stove=False) -> Piece:
    """Old painted cupboards, one of them around a stone sink, or beside a stove."""
    w, d, h = 1.40, 0.60, 0.90

    def cupboard(wide, *only) -> Model:
        """A scanned one, but its doors are almost as far out as its top. `only` names what it shall have besides its body."""
        name = "painted_wooden_cabinet"
        model = scan(name, (wide, d, h), only=[name, *(f"{name}_{part}" for part in only)])
        return stretched(bleached(model, h - 0.002, "b3bdb0"), 1, (0.0, 0.05, 0.48, d), (0.0, 0.05, 0.555, d + 0.003))

    def pot(wide) -> Model:
        return [Part(mesh, ENAMEL) for mesh, _ in lighter(scan("pot_enamel_01", (None, wide, None), only="pot_enamel_01_base", back=False), 0.004)]

    y = d - EDGE
    if stove:
        half = cut_out(cupboard(0.735, "door_02", "drawer_02"), (0, 1, 0.0))
        model = [
            *stretched(half, 0, (-0.3675, -0.300, -0.060, 0.0), (-0.700, -0.664, -0.602, -0.565)), *placed(cupboard(0.735, "door_01", "door_02", "drawer_01", "drawer_02"), (0.3325, 0, 0)),
            *placed(stretched(scan("electric_stove", (0.52, 0.615, h)), 1, (0.0, 0.06, 0.246, 0.60, 0.65), (0.0, 0.04, 0.192, 0.60, 0.65)), (-0.30, 0, 0)),  # so that a hob is under the pot
            *placed(pot(0.165), (-0.409, 0.189, h)),
            *towel(-0.27, 0.602, 0.7395, 0.27, 0.36, 0.14, TOWEL, STRIPES),
        ]
        solids = [_solid(-w / 2, w / 2, 0, d, 0, h), _solid(-0.51, -0.33, 0.08, 0.26, h, h + 0.12)]
        spots = (Spot((0.16, y, h), "tiny"), Spot((0.50, y, h), "medium"))
        return Piece("stove", model, solids, w, d, spots)
    rims = (0.0, h - 0.210), (0.0, h - 0.014), (0.002, h - 0.008), (0.007, h - 0.005), (0.021, h - 0.005), (0.026, h - 0.008), (0.028, h - 0.014), (0.034, h - 0.170), (0.044, h - 0.184), (0.070, h - 0.190)
    basin = loft([np.column_stack([_round_rectangle(0.316 - a, 0.237 - a, 0.016 + 0.5 * a, 4), np.full(20, z)]) + (0.350, 0.352, 0) for a, z in rims])
    tap = [pipe([(0.34, 0.065, h), (0.34, 0.065, h + 0.25), (0.34, 0.195, h + 0.25), (0.34, 0.195, h + 0.15)], 0.0085, 0.064, 14, 10), moved(full([(0.024, 0.0), (0.024, 0.005), (0.014, 0.012), (0.013, 0.050), (0.009, 0.058)], False, 24), (0.34, 0.065, h))]
    for x in (0.285, 0.395):  # the two valves
        tap += [moved(full([(0.018, 0.0), (0.018, 0.004), (0.010, 0.010), (0.010, 0.040), (0.006, 0.052), (0.008, 0.060)], False, 20), (x, 0.065, h)), *(moved(cylinder(0.004, 0.026, sides=10), (x, 0.065, h + 0.054), a, math.pi / 2) for a in (0.4, 0.4 + math.pi / 2))]
    hole = (2, 1, h - 0.200), (1, 1, 0.121), (0, 1, -0.308), (0, -1, 0.308)
    model = [
        *placed(cupboard(0.70, "door_01", "door_02", "drawer_01", "drawer_02"), (-0.35, 0, 0)), *placed(cut_out(cupboard(0.70, "door_01", "door_02"), *hole), (0.35, 0, 0)),
        Part(basin, CERAMIC), Part(join(*tap), NICKEL),
        *cutting_board(-0.33, h, BEECH),
        *placed(pot(0.17), (0.44, 0.36, h - 0.190), 0.7),
    ]
    solids = [_solid(-w / 2, w / 2, 0, d, 0, h), _solid(0.31, 0.37, 0.04, 0.20, h, h + 0.26)]
    return Piece("counter", model, solids, w, d, (Spot((-0.48, y, h), "small"), Spot((-0.12, y, h), "tiny")))


def bookcase(seed=0) -> Piece:
    w, d, h = 1.20, 0.32, 2.05
    rng = np.random.default_rng([seed, 6])
    levels = np.linspace(0.05, h - 0.03, 6)[:-1] + 0.028
    sides = [_slab(x - 0.015, x + 0.015, 0, d - 0.004, 0, h) for x in (-w / 2 + 0.015, 0, w / 2 - 0.015)]
    strips = [_slab(x - half, x + half, d - 0.020, d, 0.05, h - 0.05) for x, half in ((-w / 2 + 0.024, 0.024), (0, 0.019), (w / 2 - 0.024, 0.024))]
    boards = [_slab(a, b, 0.012, d - 0.012, z - 0.028, z) for z in levels for a, b in ((-w / 2 + 0.03, -0.015), (0.015, w / 2 - 0.03))]
    crown = cased(-w / 2, w / 2, 0, d, cornice(h - 0.065, h + 0.05, 0.026))
    back = [_slab(a, a + 0.198, 0, 0.012, 0, h) for a in np.linspace(-0.6, 0.4, 6)] + [_slab(-0.59, 0.59, 0.002, 0.007, 0.01, h - 0.01)]  # the last one closes the gaps
    model = [Part(join(*sides, *strips, *boards, crown, plinth(-w / 2, w / 2, d, 0.074, 0.010)), OAK_DARK), Part(join(*back), OLD_OAK_DARK)]
    solids = [_solid(x - 0.015, x + 0.015, 0, d, 0, h) for x in (-w / 2 + 0.015, 0, w / 2 - 0.015)]
    solids += [_solid(-w / 2, w / 2, 0, d, z, z + 0.028) for z in np.linspace(0.05, h - 0.03, 6)]
    for z in levels:
        for x0, x1 in ((-w / 2 + 0.035, -0.02), (0.02, w / 2 - 0.035)):
            solids.append(_solid(x0, x1, 0, 0.24, z, z + 0.26))
            model += books(x0, x1, 0.262, z, 0.36, rng)
    return Piece("bookcase", model, solids, w, d)


def console() -> Piece:
    w, d, h = 1.00, 0.34, 0.80
    low = h - 0.03
    square = lambda *line: loft([[(-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z)] for a, z in line])
    leg = square((0.0110, 0.0), (0.0112, 0.20), (0.0162, 0.645), (0.0190, 0.650), (0.0190, 0.660), (0.0155, 0.666), (0.0155, 0.674), (0.0185, 0.680), (0.0185, low))
    shoe = square((0.0105, 0.0), (0.0135, 0.004), (0.0135, 0.050), (0.0120, 0.056))
    feet = [(x, y, 0) for x in (-0.47, 0.47) for y in (0.03, 0.31)]
    apron = [_slab(-0.452, 0.452, 0.020, 0.040, 0.692, low)] + [_slab(*x, 0.048, 0.292, 0.692, low) for x in ((-0.478, -0.460), (0.460, 0.478))]
    shelf = cased(-0.462, 0.462, 0.03, 0.302, [(-0.006, 0.180), (0.0, 0.185), (0.0, 0.196), (-0.003, 0.200)])
    model = [
        Part(join(*(moved(leg, at) for at in feet), *apron, shelf), MAHOGANY_DARK),
        *front(-0.452, 0.452, 0.289, 0.692, low, [(0.700, 0.763, 3, None)], MAHOGANY_DARK, MAHOGANY, HANDLES, stile=0.012, post=0.016, knobs=True),
        Part(join(*(moved(shoe, at) for at in feet), _slab(-0.452, 0.452, 0.3095, 0.3125, 0.692, 0.6955)), HANDLES),
        Part(moulded(w, d, h, 0.03), OLD_MARBLE),
        *pile(0.24, 0.165, 0.20, 4, 8, 0.1), *letter(-0.24, 0.166, 0.2002, 1.50, 9, 0), *letter(-0.22, 0.160, 0.2010, 1.64, 10),
    ]
    solids = [
        _solid(-w / 2, w / 2, 0, d, h - 0.03, h),
        _solid(-w / 2 + 0.03, w / 2 - 0.03, 0.02, d - 0.03, h - 0.11, h - 0.03),
        _solid(-w / 2 + 0.03, w / 2 - 0.03, 0.02, d - 0.03, 0.18, 0.20),
        *_solid_legs(w, d, h - 0.03, 0.016),
    ]
    y = d - EDGE
    return Piece("console", model, solids, w, d, (Spot((-0.26, y, h), "tiny"), Spot((0.24, y, h), "small")))


def fireplace() -> Piece:
    """Of marble, with logs that have burnt for a while."""
    w, d, h = 1.40, 0.36, 1.18
    face = d - 0.055
    petals = [moved(ellipsoid((0.021, 0.0095, 0.006), (0.027, 0, 0.006), 8, 14), yaw=t) for t in np.arange(8) * math.tau / 8]
    rose = join(lathe([(0, 0), (0.058, 0.0), (0.058, 0.004), (0.054, 0.008), (0.050, 0.005), (0.046, 0.002), (0, 0.002)], 48), *petals, lathe([(0, 0), (0.013, 0.004), (0.012, 0.012), (0.006, 0.016), (0, 0.017)], 24))
    white = [_slab(-0.46, 0.46, 0, face, 0.80, 1.04), framed(RAISED, -0.445, 0.445, 0.822, 1.022, face), moved(foliage(0.66, 0.120, 0.012), (0, face + 0.009, 0.862))]
    for a, b in ((0.46, 0.70), (-0.70, -0.46)):
        white += [_slab(a, b, 0, face, 0, 1.04), cased(a + 0.018, b - 0.018, 0, face - 0.002, [(0.016, 0.0), (0.016, 0.105), (0.013, 0.112), (0.006, 0.118), (0.004, 0.128), (0.007, 0.134), (0.0, 0.140)])]
        white.append(moved(prism(fluted(a + 0.030, b - 0.030, 0.014, 6, 0.008), 0.138, 0.800), (0, face, 0)))
        white.append(cased(a + 0.020, b - 0.020, 0, face, [(0.0, 0.796), (0.010, 0.800), (0.014, 0.807), (0.010, 0.814), (0.012, 0.822), (0.020, 0.834), (0.020, 0.846), (0.0, 0.848)]))
        white += [framed(RAISED, a + 0.022, b - 0.022, 0.862, 1.022, face), put(rose, ((a + b) / 2, face + 0.010, 0.942), (0, 1, 0))]
    white += [cased(-0.700, 0.700, 0, face, cornice(1.030, 1.140, 0.030)), cased(-0.726, 0.726, 0, d - 0.018, [(0.0, 1.136), (0.010, 1.138), (0.016, 1.145), (0.018, 1.155), (0.016, 1.166), (0.010, 1.176), (0.004, h)])]
    black = [_slab(*sorted((s * 0.395, s * 0.462)), 0.04, face - 0.006, 0, 0.80) for s in (1, -1)] + [_slab(-0.395, 0.395, 0.04, face - 0.006, 0.715, 0.80), _slab(-0.72, 0.72, 0.02, d + 0.24, 0, 0.007)]
    iron = [_slab(*sorted((s * 0.390, s * 0.397)), 0.255, face - 0.002, 0.006, 0.716, 0.002) for s in (1, -1)] + [_slab(-0.397, 0.397, 0.255, face - 0.002, 0.7085, 0.7155, 0.002)]
    model = [Part(join(*white), MARBLE), Part(join(*black), MARBLE_DARK), Part(join(*iron), SOOT[-1]), *hearth(), *candlestick(-0.56, 0.17, h, 0.115), *candlestick(0.55, 0.19, h, 0.070)]
    solids = [
        _solid(-w / 2, -w / 2 + 0.30, 0, d - 0.04, 0, h - 0.07),
        _solid(w / 2 - 0.30, w / 2, 0, d - 0.04, 0, h - 0.07),
        _solid(-w / 2, w / 2, 0, d - 0.04, 0.72, h - 0.07),
        _solid(-w / 2, w / 2, 0, d, h - 0.07, h),
        _solid(-0.41, 0.41, 0, 0.05, 0, 0.73),
        _solid(-0.37, 0.37, 0.05, 0.30, 0, 0.17),
    ]
    glows = tuple(Glow((x, 0.240, z), r, (1.0, 0.45, 0.16), power) for x, z, r, power in ((0.02, 0.410, 0.055, 26500), (-0.03, 0.520, 0.050, 20000)))  # a floor mirrors them, and flames are tall
    return Piece("fireplace", model, solids, w, d, (), glows)


def piano() -> Piece:
    """An old upright one, black, with its lid open."""
    w, d, h = 1.44, 0.60, 1.22
    x, front = w / 2, 0.315
    case = [_slab(*sorted((s * x, s * (x - 0.028))), 0, front, 0, h - 0.022) for s in (1, -1)]
    case += [_slab(-x + 0.028, x - 0.028, 0, 0.02, 0.06, h - 0.022), _slab(-x + 0.028, x - 0.028, 0.02, front - 0.022, 0.02, 0.105), _slab(-x + 0.028, x - 0.028, 0.02, front - 0.016, 0.075, 0.110)]
    case += [cased(-x, x, 0, front, [(0.0, h - 0.024), (0.006, h - 0.023), (0.010, h - 0.018), (0.012, h - 0.010), (0.010, h - 0.003), (0.005, h)]), _slab(-x + 0.012, x - 0.012, 0.150, 0.1515, h - 0.001, h + 0.0004)]
    panels = [_slab(-x + 0.030, x - 0.030, front - 0.048, front - 0.030, 0.112, 0.600), _slab(-x + 0.030, x - 0.030, front - 0.048, front - 0.030, 0.800, h - 0.026)]
    for a, b, z0, z1 in ((-0.66, -0.235, 0.140, 0.585), (-0.215, 0.215, 0.140, 0.585), (0.235, 0.66, 0.140, 0.585), (-0.66, -0.300, 0.865, 1.165), (-0.280, 0.280, 0.865, 1.165), (0.300, 0.66, 0.865, 1.165)):
        panels.append(framed(FIELDED, a, b, z0, z1, front - 0.031))
    case += [moved(foliage(0.20, 0.070, 0.006), (s * 0.48, front - 0.020, 0.980)) for s in (1, -1)]
    bed = [cased(-x + 0.004, x - 0.004, 0.28, d - 0.012, [(0.0, 0.630), (0.006, 0.632), (0.010, 0.640), (0.010, 0.668), (0.006, 0.676), (0.0, 0.680)]), _slab(-x + 0.070, x - 0.070, d - 0.034, d - 0.014, 0.676, 0.712, 0.004)]
    leg = [(0.300, 0.632), (0.300, 0.0), (0.585, 0.0), (0.585, 0.045), *curve([(0.572, 0.054), (0.505, 0.078), (0.452, 0.140), (0.428, 0.235), (0.432, 0.335), (0.458, 0.430), (0.505, 0.510), (0.560, 0.566), (0.580, 0.590)], 40), (0.585, 0.598), (0.585, 0.632)]
    arm = [(0.300, 0.850), (0.300, 0.676), (d - 0.012, 0.676), (d - 0.006, 0.690), *curve([(d - 0.006, 0.718), (d - 0.014, 0.736), (d - 0.040, 0.745), (0.440, 0.748), (0.385, 0.764), (0.340, 0.802), (0.306, 0.850)], 30)]
    for s in (1, -1):
        bed += [sawn(arm, *sorted((s * x, s * (x - 0.052)))), _slab(*sorted((s * (x - 0.052), s * (x - 0.104))), 0.400, d - 0.034, 0.676, 0.722, 0.003)]
        bed += [sawn(leg, *sorted((s * (x - 0.008), s * (x - 0.056)))), cased(*sorted((s * (x - 0.002), s * (x - 0.062))), 0.300, 0.590, [(0.0, 0.030), (0.004, 0.032), (0.004, 0.046), (0.0, 0.052)])]
    fall = moved(_slab(-x + 0.054, x - 0.054, -0.007, 0.007, 0, 0.118, 0.003), (0, 0.404, 0.722), 0, 0, 0.42)
    bed += [fall, _slab(-x + 0.054, x - 0.054, 0.404, 0.424, 0.690, 0.727, 0.002)]
    white, yellow, black, pitch, rng = [], [], [], 1.225 / 52, np.random.default_rng(3)
    for i in range(52):  # the lowest is on the left of the player, who looks along -y
        at = 1.225 / 2 - pitch * (i + 0.5)
        low = 0.0010 * rng.uniform() + 0.002 * (i == 30)
        (yellow if rng.random() < 0.3 else white).append(_slab(at - pitch / 2 + 0.0005, at + pitch / 2 - 0.0005, 0.424, d - 0.036, 0.692 - low, 0.7205 - low))
        if i % 7 in (0, 2, 3, 5, 6) and i < 51:
            black.append(loft([[(at - pitch / 2 + sx * u, y, z) for sx, y in ((-1, 0.430), (1, 0.430), (1, v), (-1, v))] for u, v, z in ((0.0056, 0.528, 0.715), (0.0054, 0.526, 0.728), (0.0045, 0.520, 0.7325))]))

    def page(s, a, z, more=0.0) -> tuple[float, float, float]:
        """A place on the open sheet music: a share of the way from its fold to the edge, and how high."""
        return s * (0.003 + 0.186 * a), front + 0.026 + 0.014 * math.sin(math.pi * a) ** 0.8 * (1 - 0.35 * a) - 0.085 * z + more, 0.873 + z

    pages, lines = [], []
    for s in (1, -1):
        pages.append(sheet([[page(s, a, z) for a in np.linspace(0, 1, 14)] for z in np.linspace(0, 0.262, 6)[::s]], 0.0007))
        for k in range(7):
            lines += [tube([page(s, a, 0.028 + 0.031 * k + 0.0026 * j, 0.0007) for a in np.linspace(0.08, 0.90, 7)], 0.00030, 3) for j in range(5)]
            lines += [moved(ellipsoid((0.0019, 0.0006, 0.0014), rings=4, sides=7), page(s, a, 0.028 + 0.031 * k + 0.0013 * rng.integers(0, 9), 0.0008)) for a in rng.uniform(0.11, 0.87, 13)]
    shelf = [_slab(-0.30, 0.30, front - 0.030, front + 0.046, 0.856, 0.868, 0.003), _slab(-0.30, 0.30, front + 0.041, front + 0.046, 0.866, 0.878, 0.002)]
    brass = [*(moved(cylinder(0.0045, 0.030, sides=12), (at, 0.1505, h + 0.0020), 0, math.pi / 2) for at in (-0.62, -0.558, 0.558, 0.62)), *(put(screw(0.0045, 0.0022), (at, front - 0.0305, z), (0, 1, 0)) for at in (-0.672, 0.672) for z in (0.20, 0.53))]
    pedals = [loft([[(at + u * a, y, z) for u, y in ((-1, 0.24), (1, 0.24), (1.7, front + b), (1.4, front + b + 0.010), (-1.4, front + b + 0.010), (-1.7, front + b))] for a, b, z in ((0.010, 0.044, 0.044), (0.010, 0.043, 0.052))]) for at in (-0.070, 0.0, 0.070)]
    brass.append(put(lathe([(0, 0), (0.011, 0.0), (0.011, 0.0014), (0.009, 0.0022), (0, 0.0022)], 28), (0, d - 0.0135, 0.694), (0, 1, 0)))
    felt = _slab(-x + 0.106, x - 0.106, 0.422, 0.434, 0.690, 0.7185)
    model = [Part(join(*case, *panels, *bed, *shelf), LACQUER), Part(felt, real("velour_velvet", "5a1a20", rough=0.9)), Part(join(*white), IVORY), Part(join(*yellow), replace_shade(IVORY, 0.90)), Part(join(*black), EBONY)]
    model += [Part(join(*pages), real("Paper001", "cdbf9c", rough=0.85)), Part(join(*lines), WICK), Part(join(*brass), AGED), Part(join(*pedals), real("Metal007", "a8844c", rough=0.5, metal=0.45))]
    solids = [
        _solid(-w / 2, w / 2, 0, 0.34, 0, h),
        _solid(-w / 2, w / 2, 0.30, d, 0.62, 0.72),
        _solid(-w / 2, -w / 2 + 0.06, 0.30, d, 0, 0.62),
        _solid(w / 2 - 0.06, w / 2, 0.30, d, 0, 0.62),
    ]
    return Piece("piano", model, solids, w, d)


def wardrobe() -> Piece:
    w, d, h = 1.20, 0.58, 2.00
    x, y, top = w / 2 - 0.025, d - 0.045, h - 0.085
    crown = cased(-x, x, 0, y + 0.021, cornice(top, h + 0.06, 0.048))
    case = scan("vintage_suitcase", (0.66, None, None), only=[f"vintage_suitcase_01_{part}" for part in ("bottom", "clasp", "handle", "top")])
    model = [
        Part(join(_slab(0.012 - x, x - 0.012, 0, y, 0, h), plinth(-x, x, y + 0.021, 0.125, 0.016), crown), MAHOGANY_DARK),
        *flanks(x, y, 0.125, top, MAHOGANY_DARK, MAHOGANY, stile=0.07, shares=(0.42, 0.58)),
        *front(-x, x, y, 0.125, top, [(0.150, 0.345, 2, None), (0.378, 1.880, 2, (0.42, 0.58))], MAHOGANY_DARK, MAHOGANY, HANDLES, stile=0.055, post=0.040),
        *placed(case, (-0.16, 0.03, h + 0.06 + float(bounds(case)[1][1])), 0.05, 0, -math.pi / 2),  # it lies on top
    ]
    return Piece("wardrobe", model, [_solid(-w / 2, w / 2, 0, d, 0, h)], w, d)


def _in_colour(cloth, usual: str) -> str:
    """The colour of a cloth, for a scan, or else the usual one. Old velvet is darker than it is on paper."""
    return "".join(f"{round(180 * c):02x}" for c in (cloth.red, cloth.green, cloth.blue)) if cloth else usual


def sofa(cloth=None) -> Piece:
    """With a carved frame, and velvet that has been sat on for a long time."""
    w, d = 1.40, 0.72
    model = []
    for mesh, colour in bent(scan("Sofa_01", (w, d, 0.83), tint=_in_colour(cloth, "4a2024"), rough=0.9), w, 0.585, 0.565, ((0.55, 0.040), (0.225, 0.006))):
        if not isinstance(mesh, Skin):
            model.append(Part(mesh, colour))
            continue
        u, v = mesh.uv.T % 1.0
        soft, wood = shaded(mesh, ((v > 0.93) | (u < 0.255) & (v > 0.685)).astype(float), (colour, colour._replace(red=0.90, green=0.86, blue=0.86, rough=0.55, coat=0.15)))  # where its photograph has wood
        model += [*velvet(*soft, 4), wood]
    solids = [
        _solid(-w / 2, w / 2, 0, d, 0, 0.44),
        _solid(-w / 2 + 0.05, w / 2 - 0.05, 0, 0.20, 0.44, 0.82),
        _solid(-w / 2, -w / 2 + 0.14, 0.04, d - 0.02, 0.44, 0.58),
        _solid(w / 2 - 0.14, w / 2, 0.04, d - 0.02, 0.44, 0.58),
    ]
    return Piece("sofa", model, solids, w, d)


def replace_shade(colour: Paint, factor: float) -> Paint:
    return colour._replace(**{k: min(1.0, getattr(colour, k) * factor) for k in ("red", "green", "blue")})


def armchair(cloth=None) -> Piece:
    wide = 0.78
    big = sofa()
    smaller = np.array([wide / 1.40, 0.95, 1.0])
    solids = [Box(tuple(b.half * smaller), tuple(b.center * smaller)) for b in big.solids]
    model = bent(scan("ArmChair_01", (wide, big.depth * 0.95, 0.83), tint=_in_colour(cloth, "26392f"), rough=0.9), wide, 0.26, 0.28, ((0.34, 0.020),))
    return Piece("armchair", model, solids, wide, big.depth * 0.95)


def nightstand() -> Piece:
    w, d, h = 0.46, 0.40, 0.56
    x, y = w / 2 - 0.020, d - 0.041
    model = [
        Part(join(_slab(0.012 - x, x - 0.012, 0, y, 0.05, h - 0.026), plinth(-x, x, y + 0.021, 0.110, low=0.050), *(bun(s * (x - 0.036), b, 0.055, 0.026) for s in (1, -1) for b in (0.04, y - 0.022))), MAHOGANY_DARK),
        *flanks(x, y, 0.110, h - 0.026, MAHOGANY_DARK, MAHOGANY, stile=0.045),
        *front(-x, x, y, 0.108, h - 0.026, [(0.126, 0.370, 1, (1.0,)), (0.392, 0.512, 1, None)], MAHOGANY_DARK, MAHOGANY, HANDLES, stile=0.030),
        Part(moulded(w, d, h, 0.026), MAHOGANY),
        *pile(0.120, 0.080, h, 1, 7, 0.1, 0.18),
    ]
    return Piece("nightstand", model, [_solid(-w / 2, w / 2, 0, d, 0, h)], w, d, (Spot((0, d - EDGE, h), "tiny"),))


def crates(seed=0) -> Piece:
    """One of boards and a chest for tea, and with an odd `seed` the other way round."""
    w, d = 1.25, 0.58
    rust, mark = real("Rust004", "3a2a20", rough=0.8), paint("24211d", rough=0.95)
    big, small = (0.54, 0.56, 0.523), (0.48, 0.50, 0.463)
    if seed % 2 == 0:
        boxes = [*placed(crate(*big, PALE, rust, STRAW, seed), (-0.33, 0, 0)), *placed(tea_chest(*small, PLYWOOD, TIN, seed), (0.33, 0, 0))]
        marks = stencilled("HAUL 02", 0.064, -0.33, 0.5478, 0.224, seed), stencilled("^  ^", 0.060, -0.33, 0.5478, 0.330, seed), stencilled("HAUL 20", 0.070, 0.33, 0.5004, 0.215, seed)
        ropes = handle_of_rope(-0.60, 0.28, 0.40, -1), handle_of_rope(-0.06, 0.28, 0.40, 1)
    else:
        boxes = [*placed(tea_chest(*big, PLYWOOD, TIN, seed), (-0.33, 0, 0)), *placed(crate(*small, WEATHERED, rust, STRAW, seed, 4, False), (0.33, 0, 0))]
        marks = stencilled("HAUL 22", 0.080, -0.33, 0.5604, 0.270, seed), stencilled("^  ^", 0.070, -0.33, 0.5604, 0.130, seed), stencilled("HAUL 20", 0.064, 0.33, 0.4878, 0.249, seed)
        ropes = handle_of_rope(0.09, 0.25, 0.35, -1), handle_of_rope(0.57, 0.25, 0.35, 1)
    model = [*boxes, Part(join(*marks), mark), Part(join(*ropes), ROPE)]
    solids = [_solid(-0.60, -0.06, 0, 0.56, 0, 0.523), _solid(0.09, 0.57, 0, 0.50, 0, 0.463)]
    return Piece("crates", model, solids, w, d, (Spot((-0.33, 0.33, 0.523), "medium"), Spot((0.33, 0.28, 0.463), "tiny")))


def rack() -> Piece:
    w, d, h = 1.20, 0.40, 1.85
    levels = (0.12, 0.62, 1.12, 1.62)
    rng, boxes, tins = np.random.default_rng(5), 0, 0
    model = _shelving(w, d, h, levels)
    solids = [_solid(x - 0.015, x + 0.015, y - 0.015, y + 0.015, 0, h) for x in (-w / 2 + 0.015, w / 2 - 0.015) for y in (0.015, d - 0.015)]
    solids += [_solid(-w / 2, w / 2, 0, d, z, z + 0.02) for z in levels]
    for z in levels:
        for x in (-0.38, 0.0, 0.38):
            if rng.random() < 0.6:
                box = x - 0.15, x + 0.15, 0.06, 0.34, z + 0.02, z + rng.uniform(0.16, 0.32)
                name, only, turn = STORED[boxes % len(STORED)]
                paper = "cardboard" in name
                model += placed(lighter(scan(name, (0.30, 0.28, box[5] - box[4]), turn, only, tint="8f7c60" if paper else None), 0.013 if paper else 0.003), (x, 0.06, z + 0.02))
                solids.append(_solid(*box))
                boxes += 1
            else:
                for dx in (-0.07, 0.07):
                    name, only = TINS[tins % len(TINS)]
                    model += placed(lighter(scan(name, (0.09, None, None), 90.0 * tins, only, False), 0.004), (x + dx, 0.22, z + 0.02))
                    tins += 1
                solids.append(_solid(x - 0.12, x + 0.12, 0.17, 0.27, z + 0.02, z + 0.16))
    return Piece("rack", model, solids, w, d)


# What stands on a rack: a scan, which part of it, and how it is turned. And tins.
STORED = [("plastic_crate_02", None, 0.0), ("cardboard_box_01", None, 0.0), ("wicker_basket_02", "wicker_basket_02_base", 0.0), *(("cardboard_box_01", None, turn) for turn in (90.0, 180.0, 270.0))]
TINS = [("long_life_food", "long_life_food_tomatoes"), ("can_rusted", None), ("oil_tin", None), ("long_life_food", "long_life_food_beans"), ("can_rusted", None)]


def _shelving(w, d, h, levels) -> Model:
    """Racking of folded sheet steel: four posts with slots, trays that are screwed to them, and two straps across the back."""
    metal = []
    for x, sx in ((-w / 2, 1), (w / 2, -1)):
        for y, sy in ((0.0, 1), (d, -1)):
            metal += [_slab(*sorted((x, x + 0.032 * sx)), *sorted((y, y + 0.002 * sy)), 0, h), _slab(*sorted((x, x + 0.002 * sx)), *sorted((y, y + 0.032 * sy)), 0, h)]
    for z in levels:
        metal += [_slab(-w / 2 + 0.002, w / 2 - 0.002, 0.002, d - 0.002, z + 0.0185, z + 0.020)]
        metal += [_slab(-w / 2 + 0.002, w / 2 - 0.002, y, y + 0.0015, z - 0.014, z + 0.020) for y in (0.0025, d - 0.004)] + [_slab(x, x + 0.0015, 0.004, d - 0.004, z - 0.014, z + 0.020) for x in (-w / 2 + 0.0025, w / 2 - 0.004)]
    long, a = math.hypot(1.14, 1.42), math.atan2(1.42, 1.14)
    metal += [moved(block((long / 2, 0.0008, 0.010)), (0, 0.0045 + 0.002 * (s > 0), 0.88), 0, s * a) for s in (1, -1)]
    bolts = [put(screw(0.0048, 0.0035), (s * (w / 2 - 0.016), d, z + up), (0, 1, 0)) for s in (1, -1) for z in levels for up in (-0.008, 0.013)]
    slots = tiled([box_of(-0.0042, 0.0042, -0.0095, 0.0095)], [(s * (w / 2 - 0.016), z) for s in (1, -1) for z in np.arange(0.05, h, 0.05) if min(abs(z - 0.002 - level) for level in levels) > 0.022], d + 0.0003)
    return [Part(join(*metal), RACKING), Part(join(*bolts), NICKEL), Part(slots, HOLE)]


# ---------------------------------------------------------------- in the corners


def pedestal() -> Piece:
    """A fluted column of marble that carries something precious."""
    w, h = 0.36, 0.78
    line = curve([(0.1220, 0.138), (0.1130, 0.150), (0.1090, 0.170), (0.1080, 0.30), (0.1050, 0.45), (0.1000, 0.60), (0.0975, 0.640), (0.0985, 0.652), (0.1040, 0.660)], 34)
    a = np.arange(192) * math.tau / 192
    deep = 0.0100 * np.clip((line[:, 1] - 0.158) / 0.022, 0, 1) ** 0.5 * np.clip((0.640 - line[:, 1]) / 0.022, 0, 1) ** 0.5
    groove = np.sqrt(np.maximum(1 - (np.abs((a * 16 / math.tau) % 1 - 0.5) / 0.42) ** 2, 0))
    shaft = [np.column_stack([(r - g * groove) * np.cos(a), (r - g * groove) * np.sin(a), np.full(len(a), z)]) for (r, z), g in zip(line, deep)]
    base = [(0, 0.050), (0.162, 0.050), (0.169, 0.056), (0.171, 0.066), (0.169, 0.076), (0.162, 0.082), (0.152, 0.084), (0.152, 0.088), (0.146, 0.091), (0.139, 0.098), (0.137, 0.106), (0.140, 0.112), (0.140, 0.116), (0.146, 0.118), (0.149, 0.125), (0.146, 0.132), (0.138, 0.134), (0.128, 0.135), (0.126, 0.139), (0, 0.139)]
    head = [(0, 0.656), (0.105, 0.656), (0.110, 0.660), (0.111, 0.665), (0.108, 0.670), (0.103, 0.672), (0.103, 0.690), (0.107, 0.692), (0.107, 0.697), (0.112, 0.699), (0.126, 0.708), (0.139, 0.722), (0.144, 0.734), (0.144, 0.739), (0, 0.739)]
    column = [moved(mesh, (0, w / 2, 0)) for mesh in (lathe(base, 72), loft(shaft), lathe(head, 72))]
    foot = cased(-w / 2 + 0.003, w / 2 - 0.003, 0.003, w - 0.003, [(0.0, 0.0), (0.003, 0.003), (0.003, 0.047), (0.0, 0.050)], True)
    top = cased(-w / 2 + 0.014, w / 2 - 0.014, 0.014, w - 0.014, [(-0.006, h - 0.044), (0.0, h - 0.042), (0.006, h - 0.036), (0.012, h - 0.030), (0.014, h - 0.024), (0.014, h - 0.004), (0.011, h)], True)
    model = [Part(join(*column, foot, top), MARBLE)]
    solids = [
        _solid(-w / 2, w / 2, 0, w, 0, 0.05),
        _solid(-0.115, 0.115, w / 2 - 0.115, w / 2 + 0.115, 0.05, h - 0.04),
        _solid(-w / 2, w / 2, 0, w, h - 0.04, h),
    ]
    return Piece("pedestal", model, solids, w, w, (Spot((0, w / 2, h), "small"),))


def clock() -> Piece:
    """A long case clock that still goes."""
    w, d, h = 0.46, 0.30, 1.95
    model = []
    for mesh, colour in scan("vintage_grandfather_clock_01", (0.52, 0.33, h + 0.01)):
        if "glass" not in colour.stuff:  # it would keep the light from the dial, which is an old one
            dial = (np.abs(mesh[0] - (0, 0.2285, 1.62)) < (0.15, 0.0075, 0.225)).all(axis=1)
            model += shaded(mesh, dial.astype(float), (colour, replace_shade(colour, 0.62)))
    solids = [
        _solid(-w / 2, w / 2, 0, d, 0, 0.35),
        _solid(-0.17, 0.17, 0, d - 0.03, 0.35, 1.38),
        _solid(-w / 2, w / 2, 0, d, 1.38, h),
    ]
    return Piece("clock", model, solids, w, d)


def plant(seed=0) -> Piece:
    """A money tree in a pot of clay."""
    y, rng = 0.22, np.random.default_rng(seed)
    model = placed(scan("planter_pot_clay", (0.345, 0.345, 0.300), back=False), (0, y, 0), 0.7 + seed)
    a, r = np.arange(48) * math.tau / 48, np.linspace(0.150, 0.002, 14)[:, None]
    p = np.stack([r * np.cos(a), r * np.sin(a), np.broadcast_to(0.262 + 0.012 * (1 - (r / 0.15) ** 2), (len(r), len(a)))], axis=2)
    p[..., 2] += 0.004 * humps(p.reshape(-1, 3), 0.025, 8 + seed).reshape(p.shape[:2])
    stones = [moved(ellipsoid(tuple(rng.uniform(0.006, 0.013, 3) * (1, 1, 0.7)), rings=6, sides=9), (t * math.cos(b), y + t * math.sin(b), 0.268), rng.uniform(0, 3)) for t, b in zip(rng.uniform(0.05, 0.135, 34), rng.uniform(0, math.tau, 34))]
    model += [Part(moved(net(p, True), (0, y, 0)), real("brown_mud_dry", "3a2b1f", rough=1.0, wide=0.5)), Part(join(*stones), real("grey_plaster", "6f6b64", rough=0.9, wide=0.4))]
    tree = scan("pachira_aquatica_01", (None, None, 1.00), only=("pachira_aquatica_01_bark_a", "pachira_aquatica_01_leaves_a"), back=False)
    low, high = bounds([part for part in tree if "bark" in part.colour.stuff] or tree)
    model += placed([Part(moved(mesh, -(low + high) / 2 * (1, 1, 0)), colour) for mesh, colour in tree], (0, y, 0.245), 0.9 + 2.1 * seed)
    solids = [_solid(-0.15, 0.15, y - 0.15, y + 0.15, 0, 0.30), _solid(-0.02, 0.02, y - 0.02, y + 0.02, 0.30, 0.95)]
    return Piece("plant", model, solids, 0.44, 0.44)  # leaves give way


def floor_lamp() -> Piece:
    """Of brass, with a pleated shade. Its light comes out of the shade above and below."""
    y = 0.2
    foot = [(0, 0), (0.128, 0.0), (0.130, 0.004), (0.128, 0.010), (0.118, 0.015), (0.112, 0.016), (0.108, 0.021), (0.092, 0.026), (0.060, 0.032), (0.036, 0.042), (0.024, 0.056), (0.022, 0.066), (0.027, 0.074), (0.028, 0.082), (0.020, 0.092), (0.0125, 0.104), (0.0115, 0.130), (0.0115, 0.50), (0.015, 0.508), (0.022, 0.520), (0.024, 0.534), (0.020, 0.548), (0.013, 0.558), (0.0165, 0.566), (0.0165, 0.572), (0.0105, 0.580), (0.0100, 0.98), (0.0140, 0.988), (0.0195, 1.000), (0.0140, 1.012), (0.0095, 1.022), (0.0090, 1.42), (0.0130, 1.428), (0.0160, 1.440), (0.0110, 1.452), (0.0080, 1.462), (0.0080, 1.500), (0.0165, 1.506), (0.0175, 1.512), (0.0175, 1.546), (0.0150, 1.552), (0, 1.552)]
    a = np.arange(420) * math.tau / 420
    pleat = 0.0022 * np.abs(((a * 84 / math.tau) % 1) * 2 - 1)

    def linen(low, high, shine, inside=0.0) -> Part:
        """A strip of the shade."""
        rows = [np.column_stack([(r + pleat - inside) * np.cos(a), (r + pleat - inside) * np.sin(a), np.full(len(a), z)]) for z in (low, high) for r in (0.168 - 0.255 * (z - 1.470),)]
        v, f = net(np.stack(rows), True)
        return Part((v, f[:, ::-1] if inside else f), real("rough_linen", "d0934c", rough=0.95, glow=round(shine, 3)))

    heights = np.linspace(1.470, 1.725, 16)
    shade = [linen(low, high, 0.17 + 0.30 * math.exp(-(((low + high) / 2 - 1.592) / 0.060) ** 2)) for low, high in zip(heights, heights[1:])]  # it is brightest around the bulb
    shade.append(linen(1.470, 1.725, 0.55, 0.0012))
    trims = [ring(r, s, (0, 0, z), 72, 8) for r, z, s in ((0.1705, 1.472, 0.0045), (0.1690, 1.479, 0.0028), (0.1052, 1.724, 0.0040), (0.1065, 1.717, 0.0026))]
    harp = [tube(curve([(s * 0.012, 0, 1.512), (s * 0.034, 0, 1.530), (s * 0.052, 0, 1.590), (s * 0.044, 0, 1.660), (s * 0.018, 0, 1.706), (0.0, 0, 1.714)], 20), 0.0017, 8) for s in (1, -1)]
    harp += [tube([(0.103 * math.cos(t), 0.103 * math.sin(t), 1.722), (0, 0, 1.716)], 0.0014, 6) for t in np.arange(3) * math.tau / 3 + 0.4]
    knob = lathe([(0, 1.712), (0.007, 1.714), (0.004, 1.722), (0.006, 1.728), (0.0105, 1.738), (0.0085, 1.748), (0.003, 1.756), (0, 1.757)], 24)
    bulb = lathe([(0, 1.548), (0.0135, 1.550), (0.0145, 1.566), (0.022, 1.582), (0.0295, 1.600), (0.0300, 1.612), (0.0240, 1.628), (0.0120, 1.638), (0, 1.640)], 28)
    chain = [ellipsoid((0.0019,) * 3, (0.026, 0.004, 1.512 - 0.0042 * k), 5, 7) for k in range(26)] + [tube([(0.016, 0.003, 1.514), (0.026, 0.004, 1.513)], 0.0022, 7), moved(lathe([(0, 1.386), (0.005, 1.388), (0.0045, 1.398), (0.002, 1.404), (0, 1.404)], 14), (0.026, 0.004, 0))]
    cord = tube(curve([(0.02, -0.110, 0.010), (0.05, -0.150, 0.005), (0.10, -0.175, 0.005), (0.16, -0.160, 0.005), (0.20, -0.180, 0.005)], 26), 0.0032, 8)
    model = placed([Part(join(lathe(foot, 64), *harp, knob, *chain), AGED), *shade, Part(join(*trims), THREAD), Part(bulb, paint("ffd9a0", glow=8.0)), Part(cord, STRAP)], (0, y, 0))
    glow = Glow((0, y, 1.606), 0.045, (1.0, 0.78, 0.50), 100000)
    solids = [
        _solid(-0.12, 0.12, y - 0.12, y + 0.12, 0, 0.024),
        _solid(-0.012, 0.012, y - 0.012, y + 0.012, 0.024, 1.52),
        _solid(-0.14, 0.14, y - 0.14, y + 0.14, 1.48, 1.72),
    ]
    return Piece("lamp", model, solids, 0.4, 0.4, (), (glow,))


def armour() -> Piece:
    y = 0.22
    solids = [
        _solid(-0.22, 0.22, 0, 0.44, 0, 0.08),
        _solid(-0.155, 0.155, y - 0.065, y + 0.065, 0.08, 0.80),
        _solid(-0.28, 0.28, y - 0.12, y + 0.13, 0.77, 1.31),
        _solid(-0.085, 0.085, y - 0.10, y + 0.10, 1.31, 1.62),
        _solid(0.228, 0.252, y + 0.148, y + 0.172, 0.08, 2.0),
    ]
    return Piece("armour", harness(y), solids, 0.56, 0.46)


def barrels() -> Piece:
    """A wine barrel with a lid of boards."""
    y, h, r = 0.27, 0.68, 0.212
    model = placed(scan("wine_barrel_01", (0.50, 0.50, h - 0.022), back=False), (0, y, 0), 0.6)
    ends = np.linspace(-r, r, 6)
    for i, (a, b) in enumerate(zip(ends + 0.0022, ends[1:] - 0.0022)):
        xs = np.linspace(a, b, 9)
        far = np.sqrt(np.maximum(r**2 - xs**2, 0.012**2))
        outline, low = np.array([*zip(xs, -far), *zip(xs[::-1], far[::-1])]), 0.0006 * (i % 2)
        lid = loft([np.column_stack([outline * k, np.full(len(outline), z)]) for k, z in ((0.985, h - 0.022), (1.0, h - 0.019), (1.0, h - 0.0045 - low), (0.985, h - low))])
        model.append(Part(moved(lid, (0, y, 0)), real("rough_wood", ("6a5641", "594531", "756049", "61503b", "6d5a45")[i], wide=0.5, lay="upright")))
    model.append(Part(cylinder(0.205, 0.002, (0, y, h - 0.018), 40), SOOT[-1]))
    return Piece("barrel", model, [_solid(-0.21, 0.21, y - 0.21, y + 0.21, 0, h)], 0.52, 0.54, (Spot((0, y, h), "tiny"),))


# ---------------------------------------------------------------- big ones that need a whole corner


def bed() -> Piece:
    """With a carved head, and made up, but not today."""
    w, d = 1.40, 2.00
    x = w / 2
    wood, carved = [], []
    knobs = [(0, 0), (0.017, 0.0), (0.012, 0.005), (0.012, 0.010), (0.022, 0.020), (0.026, 0.033), (0.021, 0.046), (0.010, 0.054), (0.006, 0.060), (0, 0.061)], [(0, 0), (0.017, 0.0), (0.013, 0.004), (0.021, 0.010), (0.024, 0.018), (0.018, 0.027), (0, 0.030)]
    foot = lathe([(0, 0), (0.020, 0.0), (0.025, 0.010), (0.022, 0.026), (0.015, 0.040), (0.026, 0.052), (0.028, 0.064), (0.024, 0.076), (0, 0.076)], 32)
    for sx in (1, -1):
        for y0, y1, top, knob in ((0.0, 0.062, 1.085, knobs[0]), (d - 0.062, d + 0.004, 0.520, knobs[1])):
            a, b = sorted((sx * (x + 0.028), sx * (x - 0.040)))
            wood += [_slab(a, b, y0, y1, 0.075, top), cased(a + 0.004, b - 0.004, y0 + 0.004, y1 - 0.004, [(0.004, top - 0.03), (0.009, top - 0.026), (0.009, top - 0.018), (0.004, top - 0.012), (0.008, top - 0.004), (0.008, top + 0.002), (0.0, top + 0.004)], True)]
            wood += [moved(lathe(knob, 32), ((a + b) / 2, (y0 + y1) / 2, top + 0.004)), moved(foot, ((a + b) / 2, (y0 + y1) / 2, 0))]
    crest = [(q * (x - 0.040), 0.985 + 0.135 * math.cos(0.5 * math.pi * q) ** 0.8 + 0.018 * math.cos(3 * math.pi * q) * (1 - abs(q))) for q in np.linspace(-1, 1, 61)]
    wood += [_slab(-x + 0.03, x - 0.03, 0.014, 0.040, 0.30, 0.99), moved(upright([(-x + 0.040, 0.96), (x - 0.040, 0.96), *crest[::-1]], 0.013), (0, 0.027, 0))]
    wood += [_slab(-x + 0.03, x - 0.03, 0.036, 0.046, z0, z1) for z0, z1 in ((0.52, 0.585), (0.915, 0.985))] + [_slab(at - 0.032, at + 0.032, 0.036, 0.046, 0.585, 0.915) for at in (-0.628, -0.2095, 0.2095, 0.628)]
    wood.append(moved(edging(crest, [(-0.004, 0.0), (-0.004, 0.010), (0.002, 0.016), (0.010, 0.017), (0.015, 0.012), (0.018, 0.004), (0.018, -0.030)]), (0, 0.034, 0)))
    carved += [framed(FIELDED, a, b, 0.585, 0.915, 0.036) for a, b in ((-0.596, -0.2415), (-0.1775, 0.1775), (0.2415, 0.596))] + [moved(foliage(0.52, 0.105, 0.010), (0, 0.0395, 0.996))]
    y0 = d - 0.046
    wood += [_slab(-x + 0.03, x - 0.03, y0, y0 + 0.024, 0.20, 0.50), moulding([(y0 - 0.010, 0.498), (y0 + 0.036, 0.498), (y0 + 0.040, 0.506), (y0 + 0.040, 0.520), (y0 + 0.034, 0.530), (y0 + 0.012, 0.536), (y0 - 0.006, 0.530), (y0 - 0.012, 0.516)], -x + 0.030, x - 0.030)]
    wood += [_slab(-x + 0.03, x - 0.03, y0 + 0.018, y0 + 0.030, a, b) for a, b in ((0.195, 0.255), (0.445, 0.500))] + [_slab(at - 0.030, at + 0.030, y0 + 0.018, y0 + 0.030, 0.255, 0.445) for at in (-0.632, 0.0, 0.632)]
    carved += [framed(RAISED, a, b, 0.255, 0.445, y0 + 0.018) for a, b in ((-0.602, -0.030), (0.030, 0.602))]
    wood += [_slab(*sorted((s * (x - 0.004), s * (x - 0.028))), 0.05, d - 0.05, 0.165, 0.330) for s in (1, -1)]

    def over(y_from, y_to, lift, seed, hem, columns, loose=1.0) -> np.ndarray:
        """Cloth over the mattress, from one side to the other: rows across the bed, columns along it."""
        half = [(x + 0.014, hem), (x + 0.011, 0.36), (x + 0.004, 0.430), (x - 0.030, 0.482), (x - 0.10, 0.503), (0.32, 0.512)]
        line = even(curve([(-a, b) for a, b in half] + [(0.0, 0.514)] + half[::-1], 160), 0.0165)
        y_ = np.linspace(y_from, y_to, columns)
        g = np.stack([np.repeat(line[:, :1], columns, 1), np.repeat(y_[None], len(line), 0), np.repeat(line[:, 1:], columns, 1)], axis=2)
        points = g.reshape(-1, 3)
        rough = humps(points * (1.0, 0.8, 1.0), 0.23, seed).reshape(g.shape[:2])
        pulled = folds(points @ np.array([[1.0, 0.35, 0], [-0.35, 1.0, 0], [0, 0, 1]]) * (0.45, 1.0, 0.6), 0.17, seed + 4, 0.22).reshape(g.shape[:2])
        down = np.clip((0.46 - g[..., 2]) / (0.46 - hem), 0, 1)
        wave = np.sin(y_[None] * 31 + 1.7 * np.sin(y_[None] * 7 + seed) + 0.8 * np.sign(g[..., 0]) + 2.0 * down)
        flat = np.clip((g[..., 2] - 0.44) / 0.05, 0, 1)
        g[..., 0] += np.sign(g[..., 0]) * (down * (0.004 + 0.011 * wave * loose) + lift * (1 - flat))
        g[..., 2] += flat * (lift + loose * (0.0065 * rough + 0.0075 * pulled * np.clip(rough + 0.6, 0, 1))) - 0.006 * down * wave
        return g

    cover, fold, throw = over(0.66, d - 0.052, 0.0, 3, 0.135, 90), over(0.545, 0.735, 0.0115, 3, 0.215, 18, 0.8), over(1.50, 1.86, 0.0125, 3, 0.120, 28, 0.8)
    for cloth, thick in ((fold, 0.0100), (throw, 0.0110)):  # its ends lie on what is below
        sunk, lies = thick * np.clip(1 - np.minimum(np.arange(cloth.shape[1]), np.arange(cloth.shape[1])[::-1]) / 2.0, 0, 1), cloth[..., 2] > 0.46
        cloth[..., 0] -= np.where(lies, 0, np.sign(cloth[..., 0]) * sunk)
        cloth[..., 2] -= np.where(lies, sunk, 0)
    model = [Part(join(*wood), WALNUT_DARK), Part(join(*carved), replace_shade(WALNUT, 0.85)), Part(_slab(-x + 0.012, x - 0.012, 0.064, d - 0.056, 0.285, 0.470, 0.055), SHEETS), spread(cover, BROCADE), spread(fold, SHEETS), spread(throw, TARTAN)]
    for sx, turn, seed, lean in ((1, 0.03, 1, 0.10), (-1, -0.05, 2, 0.11)):
        top = pillow(0.63, 0.41, 0.115, seed)
        for g, back in ((top, False), (top * (1, 1, -0.25), True)):
            mesh, colour = spread(g, SHEETS, back)
            model.append(Part(moved(mesh, (sx * 0.335, 0.260, 0.488), turn, 0, -lean), colour))
    fringe = [tube([p, p + (0.001 * sx, 0.0010, -0.016), p + (0.002 * sx, -0.0012, -0.034)], [0.0016, 0.0013, 0.0008], 4) for sx, row in ((-1, throw[0]), (1, throw[-1])) for p in even(row, 0.009)]
    model.append(Part(join(*fringe), replace_shade(TARTAN, 1.25)))
    solids = [_solid(-w / 2, w / 2, 0, d, 0, 0.50), _solid(-w / 2 - 0.03, w / 2 + 0.03, 0, 0.06, 0, 1.15), _solid(-w / 2, w / 2, d - 0.05, d, 0, 0.55)]
    return Piece("bed", model, solids, w, d)


def dining_table() -> Piece:
    """A table with a runner and candles on it, and two chairs behind it."""
    w, y0, d, h = 1.50, 0.62, 1.44, 0.74
    x, cy = w / 2, (y0 + d) / 2
    top = cased(-x + 0.014, x - 0.014, y0 + 0.014, d - 0.014, [(-0.012, h - 0.036), (0.0, h - 0.035), (0.004, h - 0.032), (0.006, h - 0.026), (0.004, h - 0.021), (0.010, h - 0.018), (0.014, h - 0.011), (0.013, h - 0.004), (0.009, h)], True)
    apron = [_slab(-x + 0.13, x - 0.13, y - 0.011, y + 0.011, h - 0.100, h - 0.034) for y in (y0 + 0.095, d - 0.095)] + [_slab(s * (x - 0.095) - 0.011, s * (x - 0.095) + 0.011, y0 + 0.13, d - 0.13, h - 0.100, h - 0.034) for s in (1, -1)]
    legs = [moved(turned_leg(h - 0.035, 0.080), (s * (x - 0.10), y, 0)) for s in (1, -1) for y in (y0 + 0.10, d - 0.10)]
    chairs, solids = [], []
    for at, turn in ((-0.38, 0.02), (0.38, -0.03)):
        chairs += placed(scan("dining_chair_02", (0.42, 0.52, 0.96), tint="2c1513"), (at, 0.062, 0), turn)
        solids += [_solid(at - 0.21, at + 0.21, 0.16, 0.58, 0.43, 0.48), _solid(at - 0.21, at + 0.21, 0.16, 0.20, 0.48, 0.96)]
        solids += _solid_legs(0.42, 0.40, 0.44, 0.016, 0.02, at=(at, 0.18))
    line, y_ = even([(-x - 0.007, h - 0.200), (-x - 0.006, h - 0.02), (-x - 0.001, h - 0.002), (-x + 0.010, h + 0.0012), (x - 0.010, h + 0.0012), (x + 0.001, h - 0.002), (x + 0.006, h - 0.02), (x + 0.007, h - 0.200)], 0.012), np.linspace(-0.120, 0.120, 17)
    runner = np.stack([np.repeat(line[:, :1], 17, 1), np.repeat(cy - 0.040 + y_[None], len(line), 0), np.repeat(line[:, 1:], 17, 1)], axis=2)
    lies = runner[..., 2] > h - 0.004  # and at both ends it hangs down
    runner[..., 2] += lies * np.clip(humps(runner.reshape(-1, 3), 0.16, 6).reshape(lies.shape), 0, 1) * 0.0022
    runner[..., 0] += ~lies * np.sign(runner[..., 0]) * np.clip((h - runner[..., 2]) / 0.200, 0, 1) * (0.004 + 0.004 * np.sin(38 * y_))
    off = np.where(lies[:, :1, None], (0, 0, 0.0005), np.sign(runner[:, :1, :1]) * (0.0006, 0, 0))
    fringe = [tube([p, p + (0.0006, 0.0006, -0.018), p + (0.0004, -0.0010, -0.040)], [0.0017, 0.0014, 0.0009], 4) for row in (runner[0], runner[-1]) for p in even(row, 0.0055)]
    holder, burns = placed(scan("brass_candleholders", (0.205, 0.085, 0.300), only="brass_candleholder_02", back=False), (0, y0 + 0.20, h + 0.0015)), ((-0.083, 0.268), (0.0, 0.280), (0.083, 0.268))
    if any("flame" in part.colour.stuff for part in holder):  # they are a little small
        holder = [part for part in holder if "flame" not in part.colour.stuff]
        for side, low in burns:
            holder += flame(side, y0 + 0.20, h + low, 0.036)
    model = [Part(top, CHERRY), Part(join(*apron, *legs), replace_shade(CHERRY, 0.85)), *chairs, *holder]
    model += [spread(runner, RUNNER), *(spread(runner[:, k : k + 2] + off, THREAD) for k in (1, 14)), Part(join(*fringe), THREAD)]
    solids += [_solid(-w / 2, w / 2, y0, d, h - 0.035, h), _solid(-0.09, 0.09, y0 + 0.15, y0 + 0.25, h, h + 0.22)]
    solids += _solid_legs(w, d - y0, h - 0.035, 0.04, 0.10, at=(0, y0))
    y = d - EDGE
    spots = (Spot((-0.55, y, h), "small"), Spot((-0.18, y, h), "tiny"), Spot((0.18, y, h), "tiny"), Spot((0.55, y, h), "medium"))
    glows = tuple(Glow((side, y0 + 0.20, h + low + 0.050), 0.008, (1.0, 0.66, 0.34), 200000) for side, low in burns)
    return Piece("table", model, solids, w, d, spots, glows)


def sitting_group() -> Piece:
    """A sofa with a low table and a rug in front of it."""
    from haul.places.manor_rooms import rug

    seat = sofa()
    w, y0, d, h = 0.95, 1.12, 1.64, 0.42
    x = w / 2
    top = cased(-x + 0.012, x - 0.012, y0 + 0.012, d - 0.012, [(-0.010, h - 0.031), (0.0, h - 0.030), (0.005, h - 0.026), (0.004, h - 0.020), (0.009, h - 0.017), (0.012, h - 0.010), (0.011, h - 0.003), (0.008, h)], True)
    rails = [_slab(-x + 0.065, x - 0.065, y - 0.009, y + 0.009, h - 0.075, h - 0.029) for y in (y0 + 0.050, d - 0.050)] + [_slab(s * (x - 0.050) - 0.009, s * (x - 0.050) + 0.009, y0 + 0.065, d - 0.065, h - 0.075, h - 0.029) for s in (1, -1)]
    legs = [moved(turned_leg(h - 0.030, 0.042), (s * (x - 0.05), y, 0)) for s in (1, -1) for y in (y0 + 0.05, d - 0.05)]
    shelf = cased(-x + 0.054, x - 0.054, y0 + 0.054, d - 0.054, [(0.0, 0.120), (0.004, 0.123), (0.004, 0.136), (0.0, 0.140)], True)
    model = [*seat.model, Part(top, MAHOGANY), Part(join(shelf, *rails, *legs), MAHOGANY_DARK), *placed(rug(1.90, 1.40).model, (0, 1.30, 0))]
    z = 0.140
    for name, turn, side in (("13", 1.35, 0.0), ("17", 1.19, 0.004), ("05", 1.47, -0.006)):  # books that lie on the shelf
        book = placed(scan("book_encyclopedia_set_01", only=f"book_encyclopedia_set_01_book{name}", back=False), lean=math.pi / 2)
        low, high = bounds(book)
        model += placed([Part(moved(mesh, (-(low[0] + high[0]) / 2, 0, -low[2])), colour) for mesh, colour in book], (side - 0.17, (y0 + d) / 2 + 0.01, z), turn)
        z += high[2] - low[2]
    solids = [
        *seat.solids,
        _solid(-w / 2, w / 2, y0, d, h - 0.03, h),
        _solid(-w / 2 + 0.05, w / 2 - 0.05, y0 + 0.05, d - 0.05, 0.12, 0.14),
        *_solid_legs(w, d - y0, h - 0.03, 0.02, 0.05, at=(0, y0)),
    ]
    y = d - EDGE
    spots = (Spot((-0.26, y, h), "small"), Spot((0.20, y, h), "tiny"))
    return Piece("sofa and table", model, solids, seat.width, d, spots)


def finished(piece: Piece) -> Piece:
    """With one part for every colour."""
    return replace(piece, model=merged(piece.model))
