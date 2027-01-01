"""The big things of the polar station of level 8: laboratory, garage, machine hall, and what is outside."""

from __future__ import annotations

import math

import numpy as np
from scipy.spatial import cKDTree

from haul import fine, forms, joinery
from haul import hardware as hw
from haul.fine import humps, lathe, net, patchy, shaded, thinned, worn
from haul.furniture import Piece, _slab
from haul.paint import Paint, paint
from haul.places.station_rooms import (
    AMBER_LIGHT, BLACK, BLUE, DARK_PANE, GREEN, GREY, GUN, ICE, ICE_DARK, ICE_DEEP, LAMP_ORANGE, LAMP_WARM, LAMP_WHITE, LED_AMBER, LED_BLUE,
    LED_GREEN, LED_RED, LINEN, ORANGE, PANE, PLATE, RED, RED_LIGHT, RUBBER, RUST, SCREEN, SNOW, STEEL, TEAL, TEAL_LIGHT, VIAL_AMBER, VIAL_GREEN, VIAL_TEAL,
    WARM_LIGHT, WHITE, WOOD, WOOD_DARK, YELLOW, Kit, _flash, _leds, _stripes, _wheel, chunk, disc, enamel, field, flat, heap, hull, letters, patch, rock, sheet, wide_as,
)
from haul.shapes import Mesh, Model, Part, Skin, block, cylinder, ellipsoid, join, merged, moved, placed, ring, scaled, split, turned, upright
from haul.stuff import real, scan, wide_of

# ---------------------------------------------------------------- what the laboratory and the garage are made of


def _coat(colour: str, rough=0.45, **more):
    """Thick paint on a machine or a cupboard, whose every part is worn in another way."""
    return real("green_metal_rust", colour, rough=rough, lay="grain", **more)


LAB, LAB_GREEN, FRIDGE = real("Wallpaper001A", "c6c7c0", rough=0.42, lay="grain"), _coat("4b5d57"), real("Wallpaper001B", "cccdc7", rough=0.32, lay="grain", coat=0.2)
RUSTY, WORN = real("rust_coarse_01", "5b4132", rough=0.85, wide=0.7), real("Metal038", "6b6966", rough=0.5, metal=0.5, wide=0.6, lay="grain")
BRUSHED, ZINC, CAST =real("Metal009", "9c9fa1", rough=0.36, metal=0.55), real("Metal038", "8c8f91", rough=0.46, metal=0.5, wide=0.6, lay="grain"), real("Wallpaper002C", "3c4141", rough=0.5, lay="grain")
GREY_COAT, SILVER = real("Wallpaper002C", "8d9394", rough=0.42, lay="grain"), real("Metal009", "b4b7b8", rough=0.48, metal=0.3)
JET, EPOXY, PVC = real("Plastic012A", "1f2022", rough=0.46, lay="grain"), real("Plastic012A", "25292b", rough=0.30, lay="grain", coat=0.15), real("weathered_pvc_tank", "c9c5ba", rough=0.5)
BRASS, HOLE, FOAM = real("Metal007", "a08048", rough=0.36), paint("0b0c0d", rough=0.95), real("polystyrene", "d0d1cf", lay="grain")
SHEET, INK, BOARD = real("Paper001", "d6d3c6", rough=0.8), paint("26282c", rough=0.8), real("Cardboard004", "857052", rough=0.75)
GLASS, WATER, BROWN_GLASS = paint("eef4f4", rough=0.02, clear=0.92), paint("dcecee", rough=0.02, clear=0.90), paint("4a2409", rough=0.04, clear=0.42)
FROST, CLEAR_ICE = real("Snow010A", "ccd4d9", rough=0.95, wide=0.8), paint("d3e6ec", rough=0.15, clear=0.86)
MELTING, HAZY, AIR = paint("cfe5ea", rough=0.08, clear=0.86), paint("dfebee", rough=0.42, clear=0.80), paint("dfe8ea", rough=0.6)
CORES = real("Marble012", "a9bcc4", rough=0.20, wide=0.7, coat=0.6), real("Ice001", "a3b4ba", rough=0.22, wide=2.4, coat=0.5), real("Snow006", "c3ced3", rough=0.45, coat=0.3)

_LINES = hw.STROKES | {  # plain letters, as hardware.STROKES has them
    "-": (0.34, (([(0, 0.44), (0.34, 0.44)], 0),)),
    "B": (0.60, (([(0, 0.5), (0, 1), (0.54, 1), (0.54, 0.52), (0, 0.52)], (0, 0.22, 0.22)), ([(0, 0.52), (0.60, 0.52), (0.60, 0), (0, 0), (0, 0.52)], (0.25, 0.25, 0)))),
    "C": (0.60, (([(0.60, 0.68), (0.60, 1), (0, 1), (0, 0), (0.60, 0), (0.60, 0.32)], 0.28),)),
    "D": (0.62, (([(0, 0.5), (0, 1), (0.62, 1), (0.62, 0), (0, 0), (0, 0.5)], (0, 0.30, 0.30, 0)),)),
    "E": (0.50, (([(0, 0), (0, 1)], 0), ([(-0.08, 1), (0.50, 1)], 0), ([(0, 0.52), (0.43, 0.52)], 0), ([(-0.08, 0), (0.50, 0)], 0))),
    "F": (0.48, (([(0, 0), (0, 1)], 0), ([(-0.08, 1), (0.48, 1)], 0), ([(0, 0.52), (0.42, 0.52)], 0))),
    "G": (0.62, (([(0.60, 0.72), (0.60, 1), (0, 1), (0, 0), (0.60, 0), (0.60, 0.46), (0.34, 0.46)], (0.28, 0.28, 0.28, 0.28, 0)),)),
    "I": (0.10, (([(0.05, 0), (0.05, 1)], 0),)),
    "K": (0.60, (([(0, 0), (0, 1)], 0), ([(0.56, 1), (0, 0.38)], 0), ([(0.20, 0.60), (0.60, 0)], 0))),
    "M": (0.74, (([(0, 0), (0, 1)], 0), ([(0, 1), (0.37, 0.3), (0.74, 1)], 0), ([(0.74, 1), (0.74, 0)], 0))),
    "N": (0.62, (([(0, 0), (0, 1)], 0), ([(0, 1), (0.62, 0)], 0), ([(0.62, 0), (0.62, 1)], 0))),
    "O": (0.64, (([(0.32, 0), (0.64, 0), (0.64, 1), (0, 1), (0, 0), (0.32, 0)], 0.30),)),
    "P": (0.58, (([(0, 0), (0, 1)], 0), ([(-0.08, 1), (0.58, 1), (0.58, 0.45), (0, 0.45)], 0.26))),
    "R": (0.60, (([(0, 0), (0, 1)], 0), ([(-0.08, 1), (0.57, 1), (0.57, 0.46), (0, 0.46)], 0.26), ([(0.28, 0.46), (0.60, 0)], 0))),
    "S": (0.56, (([(0.56, 0.74), (0.56, 1), (0, 1), (0, 0.51), (0.56, 0.51), (0.56, 0), (0, 0), (0, 0.26)], 0.23),)),
    "T": (0.58, (([(-0.02, 1), (0.60, 1)], 0), ([(0.29, 1), (0.29, 0)], 0))),
    "1": (0.30, (([(0, 0.76), (0.20, 1), (0.20, 0)], 0),)),
    "3": (0.56, (([(0, 0.78), (0, 1), (0.54, 1), (0.54, 0.53), (0.18, 0.53)], (0.2, 0.22, 0.22)), ([(0.18, 0.53), (0.56, 0.53), (0.56, 0), (0, 0), (0, 0.22)], (0.24, 0.24, 0.2)))),
    "6": (0.58, (([(0.54, 0.80), (0.54, 1), (0, 1), (0, 0), (0.58, 0), (0.58, 0.56), (0, 0.56)], (0.2, 0.28, 0.28, 0.26, 0.26)),)),
    "8": (0.58, (([(0.29, 0.53), (0.54, 0.53), (0.54, 1), (0.04, 1), (0.04, 0.53), (0.29, 0.53)], 0.22), ([(0.29, 0), (0.58, 0), (0.58, 0.53), (0, 0.53), (0, 0), (0.29, 0)], 0.25))),
}


def _stencil(text: str, high: float, at, thick=0.17, rows=2, step=0.5) -> Mesh:
    """Plain painted letters with the middle of their lower edge there, to be read by whoever looks along -y. With more
    `rows` across a stroke and shorter steps along it they can be bent afterwards."""
    found, x = [], 0.12 - sum(_LINES[c][0] + 0.24 for c in text) / 2
    for c in text:
        wide, strokes = _LINES[c]
        for line, round_by in strokes:
            p = hw.finer(hw.bent(line, round_by, 6), step)
            along = np.gradient(p, axis=0)
            side = np.column_stack([-along[:, 1], along[:, 0]]) * thick / 2 / np.linalg.norm(along, axis=1, keepdims=True)
            rim = np.stack([p + s * side for s in np.linspace(-1, 1, rows)])
            found.append(net(np.stack([-(x + rim[..., 0]), 0 * rim[..., 0], rim[..., 1]], axis=2) * high + np.asarray(at, dtype=float)))
        x += wide + 0.24
    return join(*found)


def _have(k: Kit, model: Model, at=(0, 0, 0), yaw=0.0, lean=0.0, roll=0.0) -> None:
    """Something whole, such as a scan, as a part of a piece."""
    for mesh, colour in placed(model, at, yaw, lean, roll):
        k.add(colour, mesh)


def _thin(model: Model, cell=0.009) -> Model:
    """A scan with fewer triangles, for what is small or far from the eye."""
    return [Part(thinned(p.mesh, cell), p.colour) if isinstance(p.mesh, Skin) else p for p in model]


def _lay(mesh: Mesh, at, axis="y") -> Mesh:
    """What stands on z = 0, laid along x or y with its foot there."""
    return moved(mesh, at, *{"x": (0, math.pi / 2, 0), "y": (0, 0, -math.pi / 2), "z": (0, 0, 0)}[axis])


def _rime(at, along, up, high=0.008, much=0.1, seed=0, step=0.02, wide=0.30) -> Mesh:
    """Frost or blown snow on something flat: a corner of it, its two sides, and how thick it lies. Between the
    patches it is thinner than nothing, so that one sees what is below."""
    at, along, up = (np.asarray(v, dtype=float) for v in (at, along, up))
    long, tall = np.linalg.norm(along), np.linalg.norm(up)
    s, t = np.meshgrid(*(np.linspace(0, 1, max(4, round(v / step) + 1)) for v in (long, tall)))
    p = at + s[..., None] * along + t[..., None] * up
    edge = np.minimum(np.minimum(s, 1 - s) * long, np.minimum(t, 1 - t) * tall) / min(0.08, tall / 3)
    thick = np.minimum(humps(p.reshape(-1, 3), wide, seed).reshape(s.shape) + much, 2.0 * edge - 0.3)
    return net(p + (high * np.clip(thick, -0.25, 1.0))[..., None] * np.cross(along, up) / (long * tall))


def _chips(k: Kit, grid, colour, above=0.5, wide=0.1, seed=0, more=0.0) -> None:
    """Where paint has come off, or dirt sticks: spots on a surface that is given as rows of places, each above the one before.
    They are where uneven relief is higher than that, and `more` is added to it, for each place."""
    p = np.asarray(grid, dtype=float)
    relief = (humps(p.reshape(-1, 3), wide, seed).reshape(p.shape[:2]) + more).ravel()
    _have(k, [q for q in shaded(net(p), patchy(relief, above), (HOLE, colour)) if q.colour is colour])


def _denser(grid, step: float) -> np.ndarray:
    """The same surface with its rows and its columns no further apart than that."""
    p = np.asarray(grid, dtype=float)
    for axis in (0, 1):
        far = np.linalg.norm(np.diff(p, axis=axis), axis=2).max(axis=1 - axis)
        at = np.concatenate([*(np.linspace(i, i + 1, math.ceil(f / step + 1e-6), endpoint=False) for i, f in enumerate(far)), [len(far)]])
        low = np.minimum(at.astype(int), len(far) - 1)
        share = (at - low).reshape((-1, 1, 1) if axis == 0 else (1, -1, 1))
        p = p.take(low, axis) * (1 - share) + p.take(low + 1, axis) * share
    return p


def _band(r, z0, z1, a0, a1) -> Mesh:
    """A strip around something round, from one angle to another, in degrees."""
    a = np.radians(np.linspace(a0, a1, max(2, round(abs(a1 - a0) / 9) + 1)))
    return net(np.stack([np.column_stack([r * np.cos(a), r * np.sin(a), np.full(len(a), z)]) for z in (z0, z1)]))


def _note(k: Kit, x, z, y, wide=0.09, high=0.06, seed=0, paper=SHEET) -> None:
    """A paper label that looks along y, its lower edge at z: a heading, some lines and a bar code."""
    rng, left, ink = np.random.default_rng([7, seed]), x + 0.43 * wide, []
    k.add(paper, field(x - wide / 2, x + wide / 2, z, z + high, y))
    ink.append(field(left - rng.uniform(0.45, 0.75) * wide, left, z + 0.74 * high, z + 0.88 * high, y + 0.0004))
    for share in (0.58, 0.47, 0.36):
        ink.append(field(left - rng.uniform(0.35, 0.86) * wide, left, z + share * high, z + (share + 0.045) * high, y + 0.0004))
    at = left
    while at > x + 0.02 * wide:
        bar = rng.uniform(0.008, 0.026) * wide
        ink.append(field(at - bar, at, z + 0.08 * high, z + 0.27 * high, y + 0.0004))
        at -= bar + rng.uniform(0.010, 0.026) * wide
    k.add(INK, *ink)


def _grip(k: Kit, a, b, out=0.028, radius=0.005, colour=BRUSHED) -> None:
    """A handle of bent wire on a front that looks along y."""
    (xa, ya, za), (xb, yb, zb) = a, b
    k.add(colour, hw.pipe([a, (xa, ya + out, za), (xb, yb + out, zb), b], radius, 2.4 * radius, 10, 3))


def _bolts(k: Kit, colour, places, out=(0, 1, 0), radius=0.007) -> None:
    k.add(colour, *(hw.put(hw.nut(radius, 0.7 * radius), at, out) for at in places))


def _socket(k: Kit, x, z, y, wide=0.034) -> None:
    """For a plug, on a front that looks along y: a round well with two holes, and a spring of brass above and below them."""
    k.slab(PVC, x - wide, x + wide, y, y + 0.004, z - 0.034, z + 0.034, 0.004)
    k.add(PVC, _lay(lathe([(0.0250, 0.003), (0.0245, 0.0105), (0.0235, 0.0115), (0.0220, 0.0110), (0.0208, 0.0042)], 40), (x, y, z)))
    k.add(real("Plastic010", "75736c", rough=0.6), disc(0.0212, (x, y + 0.0043, z), 40)), k.add(HOLE, *(disc(0.0029, (x + s * 0.0095, y + 0.0046, z), 16) for s in (1, -1)))
    k.add(BRASS, *(moved(block((0.0035, 0.0028, 0.0011)), (x, y + 0.0072, z + s * 0.0196)) for s in (1, -1)))


def _slotted(k: Kit, colour, x, y, z0, z1, s, t, wide=0.040, thick=0.0025) -> None:
    """An upright of angle steel with its corner there, whose sides go towards s along x and t along y, full of holes."""
    k.slab(colour, *sorted((x, x + s * wide)), *sorted((y, y + t * thick)), z0, z1)
    k.slab(colour, *sorted((x, x + s * thick)), *sorted((y, y + t * wide)), z0, z1)
    for z in np.arange(z0 + 0.05, z1 - 0.04, 0.05):
        if t < 0:
            k.add(HOLE, field(x + s * wide / 2 - 0.004, x + s * wide / 2 + 0.004, z, z + 0.022, y + 0.0004))
        k.add(HOLE, moved(field(-0.004, 0.004, z, z + 0.022, 0.0004), (x, y + t * wide / 2, 0), s * math.pi / 2))


def _vessel(line, thick=0.0016, sides=32) -> Mesh:
    """Turned from glass or sheet metal and open at its upper end: its outside, as (radius, height) that go up from the middle of its foot."""
    p = np.asarray(line, dtype=float)
    return lathe([*p, *np.column_stack([np.maximum(p[::-1, 0] - thick, 0), np.maximum(p[::-1, 1], thick)])], sides)


def _filled(line, to: float, less=0.0020, sides=32) -> Mesh:
    """What stands in such a vessel, up to that height."""
    p = np.asarray(line, dtype=float)
    p = p[1:][p[1:, 1] < to]
    more = np.asarray(line, dtype=float)
    rim = float(np.interp(to, more[1:, 1] + 1e-6 * np.arange(len(more) - 1), more[1:, 0]))
    return lathe([(0, less), *np.column_stack([p[:, 0] - less, np.maximum(p[:, 1], less)]), (rim - less, to), (0, to)], sides)


def _erlenmeyer(r: float, high: float) -> list:
    return [(0, 0), (0.94 * r, 0), (r, 0.03 * high), (0.97 * r, 0.09 * high), (0.34 * r, 0.70 * high), (0.31 * r, 0.76 * high), (0.31 * r, 0.96 * high), (0.38 * r, high)]


def _flask(k: Kit, line, at, to: float, what: Paint, turn=90) -> None:
    """A vessel of glass with a scale printed on it, and what stands in it. `turn` is where the scale is, in degrees."""
    p, foot = np.asarray(line, dtype=float), max(1, len(line) - 6)
    k.add(paint("c6d4d2", rough=0.03, clear=0.82), moved(_vessel(line, 0.0018, 40), at)), k.add(what, moved(_filled(line, to, 0.0024, 40), at))
    k.add(paint("93a5a2", rough=0.03, clear=0.36), moved(ring(p[-1, 0] - 0.0008, 0.0017, (0, 0, p[-1, 1]), 40, 8), at), moved(ring(p[foot, 0] - 0.0012, 0.0019, (0, 0, p[foot, 1] + 0.001), 40, 8), at))

    def printed(z0, z1, half):
        a = np.radians(np.linspace(turn - half, turn + half, 9))
        return moved(net(np.stack([np.column_stack([(r + 0.0005) * np.cos(a), (r + 0.0005) * np.sin(a), 0 * a + z]) for z in (z0, z1) for r in [np.interp(z, p[1:, 1], p[1:, 0])]])), at)

    k.add(SHEET, *(printed(z, z + 0.0009, (20, 9)[i % 2]) for i, z in enumerate(np.linspace(0.16, 0.62, 8) * p[-1, 1])), printed(0.655 * p[-1, 1], 0.70 * p[-1, 1], 32))


def _bottle(k: Kit, x, y, z, r, high, glass=BROWN_GLASS, cap=JET, label=True, seed=0) -> None:
    """For chemicals, with a paper label around its front."""
    k.add(glass, moved(lathe([(0, 0), (0.93 * r, 0), (r, 0.03 * high), (r, 0.62 * high), (0.93 * r, 0.70 * high), (0.62 * r, 0.77 * high), (0.44 * r, 0.82 * high), (0.44 * r, 0.90 * high), (0, 0.90 * high)], 28), (x, y, z)))
    k.add(cap, moved(lathe([(0.50 * r, 0.845 * high), (0.54 * r, 0.85 * high), (0.54 * r, 0.985 * high), (0.49 * r, high), (0, high)], 24), (x, y, z)))
    if label:
        turn = 90 + np.random.default_rng([3, seed]).uniform(-28, 28)
        k.add(SHEET, moved(_band(r + 0.0004, 0.14 * high, 0.56 * high, turn - 66, turn + 66), (x, y, z)))
        lines = ((0.45, 0.51, 44), (0.37, 0.395, 50), (0.31, 0.335, 36), (0.25, 0.275, 52))
        k.add(INK, *(moved(_band(r + 0.0008, a * high, b * high, turn + 56 - 2 * half, turn + 56), (x, y, z)) for a, b, half in lines))


# ---------------------------------------------------------------- ice cores and the laboratory


def core_shelf(seed=0) -> Piece:
    """Ice from three kilometres below, every core in its own tube."""
    k, w, d, h, r = Kit(), 1.90, 0.56, 2.04, 0.0665
    rng, frame = np.random.default_rng(seed), GREY_COAT
    k.slab(ZINC, -w / 2 + 0.003, w / 2 - 0.003, 0.004, 0.006, 0.06, h - 0.01)
    for x, s in ((-w / 2, 1), (-0.001, -1), (0.001, 1), (w / 2, -1)):
        for y, t in ((0, 1), (d, -1)):
            _slotted(k, frame, x, y, 0, h, s, t)
    # A tube stands on its hind end until it is laid down. Some have a lid, in others one sees the sawn ice
    shut, lid = lathe([(r, 0), (r, 0.47)], 32), lathe([(r, 0.440), (r + 0.0028, 0.441), (r + 0.0028, 0.476), (r, 0.479), (0.88 * r, 0.479), (0.84 * r, 0.472), (0, 0.472)], 32)
    bare, core = lathe([(r, 0), (r, 0.47), (r - 0.0045, 0.47), (r - 0.0045, 0.36)], 32), lathe([(0.052, 0.36), (0.052, 0.452), (0.050, 0.455), (0, 0.4545)], 32)
    shells, lids = (SILVER, SILVER, BOARD, PVC), (PVC, PVC, PVC, real("Plastic010", "44596a", rough=0.5), real("Plastic010", "7c4333", rough=0.5))
    levels = (0.06, 0.45, 0.84, 1.23, 1.62, h - 0.03)
    for n, z in enumerate(levels):
        k.slab(frame, -w / 2, w / 2, 0.002, d, z + 0.0275, z + 0.030), k.slab(frame, -w / 2, w / 2, d, d + 0.002, z, z + 0.030)
        k.slab(frame, -w / 2, w / 2, 0.26, 0.30, z + 0.004, z + 0.0275)
        _bolts(k, ZINC, [(s * x, d + 0.002, z + 0.015) for s in (1, -1) for x in (0.02, w / 2 - 0.02)])
        k.add(FROST, _rime((w / 2, d + 0.0015, z - 0.002), (-w, 0, 0), (0, 0, 0.036), 0.005, 0.0, 10 * seed + n, 0.012, 0.22))
        if n == len(levels) - 1:
            break
        for half in (-1, 1):
            _note(k, half * w / 4 + rng.uniform(-0.2, 0.2), z + 0.003, d + 0.0032, 0.085, 0.024, rng.integers(99))
            lower = rng.random(6) < 0.90
            upper = (rng.random(5) < 0.72) & lower[1:] & lower[:-1]
            for row, there in enumerate((lower, upper)):
                for i in np.flatnonzero(there):
                    x, y, up = half * w / 4 + (i - (5 - row) / 2) * 0.1345, 0.075 + rng.uniform(-0.035, 0.028), z + 0.030 + r + 0.1155 * row
                    kind, shell = rng.random(), shells[rng.integers(4)]
                    if kind < 0.34:
                        k.add(shell, _lay(bare, (x, y, up))), k.add(CORES[rng.integers(3)], _lay(core, (x, y, up)))
                    else:
                        k.add(shell, _lay(shut, (x, y, up))), k.add(lids[rng.integers(5)], _lay(lid, (x, y, up)))
                        _note(k, x, up - 0.022, y + 0.4726, 0.074, 0.046, rng.integers(999))
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    return k.piece("ice cores", w, d, cut=2.1)


def core_table() -> Piece:
    """Here the cores are sawn and looked at, with a light from below."""
    k, w, d, h = Kit(), 1.70, 0.76, 0.86
    k.slab(real("Metal009", "8f9396", rough=0.55, metal=0.4), -w / 2, w / 2, 0, d, h - 0.04, h, 0.005, solid=True)
    k.slab(BRUSHED, -w / 2 + 0.03, w / 2 - 0.03, 0.03, d - 0.05, 0.22, 0.25, 0.004, solid=True)
    for x in (-w / 2 + 0.05, w / 2 - 0.05):
        for y in (0.05, d - 0.05):
            k.slab(ZINC, x - 0.021, x + 0.021, y - 0.021, y + 0.021, 0.045, h - 0.04)
            k.add(JET, cylinder(0.024, 0.009, (x, y, 0.009), 28)), k.add(BRUSHED, cylinder(0.007, 0.018, (x, y, 0.032), 12))
            k.solid(x - 0.025, x + 0.025, y - 0.025, y + 0.025, 0, h - 0.04)
        k.slab(ZINC, x - 0.015, x + 0.015, 0.07, d - 0.07, h - 0.085, h - 0.04)
    k.slab(ZINC, -w / 2 + 0.07, w / 2 - 0.07, d - 0.065, d - 0.035, h - 0.085, h - 0.04)
    # Over a lamp under milk glass lies a core, of ice from many winters
    k.slab(BRUSHED, -0.78, 0.46, 0.09, 0.29, h, h + 0.044, 0.003), k.slab(paint("c9dade", rough=0.4, glow=0.30), -0.765, 0.445, 0.105, 0.275, h + 0.044, h + 0.0465)
    k.slab(JET, 0.36, 0.40, 0.29, 0.294, h + 0.012, h + 0.032), _note(k, -0.60, h + 0.009, 0.2905, 0.10, 0.026, 5)
    k.rod(JET, hw.hanging([(-0.78, 0.15, h + 0.02), (-0.815, 0.10, h + 0.008), (-0.80, 0.03, h + 0.005), (-0.79, 0.0, h - 0.05), (-0.79, -0.004, h - 0.3)]), 0.0035, 8)
    for x in (-0.62, -0.26, 0.09, 0.33):
        k.slab(PVC, x - 0.008, x + 0.008, 0.125, 0.255, h + 0.0465, h + 0.0575)
        for s in (1, -1):
            k.add(PVC, moved(block((0.008, 0.013, 0.014)), (x, 0.19 + s * 0.046, h + 0.0705), 0, 0, s * 0.7))
    rng, x = np.random.default_rng(5), -0.72
    while x < 0.399:
        long = min(rng.choice((0.012, 0.03, 0.05, 0.075)) * rng.uniform(0.8, 1.2), 0.40 - x)
        k.drum((*CORES, CLEAR_ICE)[rng.integers(4)], (x + long / 2, 0.19, h + 0.1105), 0.053, long / 2 - 0.0002, "x", 40)
        x += long
    k.drum(real("Snow006", "4c4a46", rough=0.7), (-0.33, 0.19, h + 0.1105), 0.0533, 0.0022, "x", 40)  # the ash of a volcano
    k.slab(BRUSHED, -0.74, 0.42, 0.306, 0.334, h, h + 0.0012)  # a ruler
    k.add(INK, *(sheet((x, 0.334, h + 0.0014), (x, 0.334 - deep, h + 0.0014), (x + 0.0009, 0.334 - deep, h + 0.0014), (x + 0.0009, 0.334, h + 0.0014)) for i, x in enumerate(np.arange(-0.73, 0.42, 0.01)) for deep in [0.014 if i % 5 == 0 else 0.007]))
    k.solid(-0.78, 0.46, 0.09, 0.29, h, h + 0.165)
    # The saw: its blade runs in a guard, and beside it sits the motor
    k.slab(CAST, 0.585, 0.825, 0.045, 0.355, h, h + 0.020, 0.012), k.slab(CAST, 0.592, 0.622, 0.225, 0.345, h + 0.020, h + 0.062, 0.004)
    k.add(BRUSHED, _lay(lathe([(0, 0), (0.118, 0), (0.121, 0.0011), (0.118, 0.0022), (0, 0.0022)], 60), (0.636, 0.19, h + 0.135), "x"))
    k.add(ORANGE, _lay(hw.cover([(0.022, -0.021), (0.126, -0.021), (0.132, -0.015), (0.132, 0.017), (0.126, 0.023), (0.022, 0.023)], 62, 292, 0.0025), (0.636, 0.19, h + 0.135), "x"))
    ribs = [(r, 0.018 + 0.013 * i + dz) for i in range(8) for r, dz in ((0.054, 0), (0.054, 0.005), (0.047, 0.0055), (0.047, 0.0125))]
    k.add(CAST, _lay(lathe([(0, 0), (0.040, 0), (0.054, 0.010), *ribs, (0.054, 0.123), (0.050, 0.139), (0.040, 0.145), (0, 0.145)], 40), (0.662, 0.19, h + 0.135), "x"))
    k.add(BRUSHED, _lay(hw.nut(0.012, 0.010), (0.638, 0.19, h + 0.135), "x")), k.slab(CAST, 0.70, 0.78, 0.13, 0.25, h + 0.018, h + 0.095, 0.006)
    k.add(JET, hw.pipe([(0.636, 0.20, h + 0.262), (0.636, 0.245, h + 0.292), (0.636, 0.325, h + 0.262), (0.636, 0.340, h + 0.215)], 0.0125, 0.03, 16, 5))
    k.rod(JET, hw.hanging([(0.775, 0.16, h + 0.10), (0.80, 0.08, h + 0.06), (0.79, 0.02, h + 0.02), (0.78, -0.004, h - 0.05), (0.78, -0.004, h - 0.4)]), 0.004, 8)
    k.add(FROST, _rime((0.52, 0.16, h), (0.31, 0, 0), (0, 0.30, 0), 0.012, -0.12, 31, 0.007, 0.05))
    k.solid(0.58, 0.83, 0.04, 0.36, h, h + 0.30)
    for x, colour in ((-0.55, "7f8688"), (-0.05, "565d60"), (0.45, "7f8688")):
        _have(k, scan("plastic_crate_02", (0.38, 0.52, 0.25), 90, tint=colour), (x, 0.10, 0.25))
        k.solid(x - 0.19, x + 0.19, 0.10, d - 0.14, 0.25, 0.50)
    for dx, dz in ((-0.10, 0), (0.0, 0.004), (0.10, 0.002), (-0.05, 0.081), (0.05, 0.083)):
        k.drum(CORES[round(20 * abs(dx)) % 3], (-0.05 + dx, 0.36, 0.322 + dz), 0.047, 0.21, "y", 32)
    k.glow((-0.15, 0.32, h + 0.32), 0.10, (0.78, 0.92, 1.0), 1800)
    k.spot(-0.46, d - 0.17, h, "small")
    k.spot(0.20, d - 0.17, h, "small")
    return k.piece("core table", w, d)


def freezer() -> Piece:
    """For samples, as deep as a chest, with rime where its lid does not quite shut."""
    k, w, d, h = Kit(), 1.25, 0.66, 0.84
    y, lid = d - 0.028, h - 0.088
    k.slab(FRIDGE, -w / 2 + 0.004, w / 2 - 0.004, 0.02, y, 0.085, lid - 0.012, 0.022)
    k.slab(JET, -w / 2 + 0.014, w / 2 - 0.014, 0.03, y - 0.010, lid - 0.014, lid + 0.004, 0.010), k.slab(CAST, -w / 2 + 0.03, w / 2 - 0.03, 0.05, y - 0.03, 0.06, 0.09)
    k.slab(PVC, -w / 2 - 0.006, w / 2 + 0.006, 0.006, d - 0.004, lid, lid + 0.018, 0.020), k.slab(FRIDGE, -w / 2 - 0.004, w / 2 + 0.004, 0.008, d - 0.006, lid + 0.018, h, 0.022)
    for x in (-0.44, 0.44):
        k.slab(BRUSHED, x - 0.04, x + 0.04, 0.0, 0.018, lid - 0.10, h - 0.02, 0.003)
    # Its handle with the lock
    k.slab(JET, -0.13, 0.13, d - 0.010, d + 0.012, lid - 0.012, lid + 0.048, 0.008), k.slab(HOLE, -0.112, 0.112, d + 0.004, d + 0.0125, lid - 0.013, lid + 0.012)
    k.add(BRUSHED, _lay(hw.screw(0.012, 0.004, 24), (0.0, d + 0.012, lid + 0.032)))
    # The machine behind its grille, and what tells how cold it is
    k.slab(JET, 0.20, 0.575, y - 0.006, y + 0.005, 0.12, 0.34, 0.006)
    for z in np.arange(0.142, 0.325, 0.0155):
        k.add(CAST, moved(block((0.170, 0.0065, 0.0013)), (0.3875, y + 0.006, z), 0, 0, -0.6))
    k.slab(BRUSHED, 0.20, 0.575, y - 0.004, y + 0.002, 0.375, 0.465, 0.004), k.slab(JET, 0.215, 0.375, y, y + 0.006, 0.390, 0.450, 0.004)
    k.add(paint("ff4a30", glow=0.9), _stencil("-60 C", 0.030, (0.295, y + 0.0066, 0.405)))
    k.add(JET, _lay(lathe([(0.019, 0), (0.019, 0.003), (0.014, 0.004), (0.012, 0.016), (0, 0.017)], 32), (0.420, y + 0.002, 0.420)))
    for x, colour in ((0.475, paint("4dd880", glow=0.8)), (0.505, paint("5a1512", rough=0.2)), (0.535, paint("5a3c10", rough=0.2))):
        k.add(colour, _lay(lathe([(0.0055, 0), (0.0055, 0.003), (0.003, 0.0055), (0, 0.006)], 16), (x, y + 0.002, 0.420)))
    _note(k, -0.38, 0.47, y + 0.0004, 0.21, 0.148, 2), _note(k, -0.13, 0.56, y + 0.0004, 0.105, 0.074, 8, real("Paper003", "c9b24a", rough=0.8))
    for x in (-w / 2 + 0.09, w / 2 - 0.09):
        _have(k, hw.castor(0.030, 0.076, RUBBER, JET, BRUSHED, 0.024), (x, y - 0.085, 0), 0.5)
        k.drum(RUBBER, (x, 0.09, 0.032), 0.032, 0.012, "x", 32)
    k.add(FROST, _rime((-w / 2 + 0.02, 0.02, h), (w - 0.04, 0, 0), (0, 0.25, 0), 0.010, 0.05, 41, 0.014, 0.24))
    k.add(FROST, _rime((w / 2 - 0.01, y + 0.0005, lid - 0.075), (-w + 0.02, 0, 0), (0, 0, 0.066), 0.008, 0.05, 42, 0.012, 0.20))
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    k.spot(0.05, d - 0.18, h, "small")
    return k.piece("freezer", w, d)


def lab_bench(seed=0) -> Piece:
    """A microscope, a burner and much glass."""
    k, w, d, h = Kit(), 2.20, 0.72, 0.90
    rng, y = np.random.default_rng(seed), d - 0.046
    k.slab(LAB, -w / 2 + 0.002, w / 2 - 0.002, 0.004, y - 0.002, 0.09, h - 0.036), k.slab(JET, -w / 2 + 0.03, w / 2 - 0.03, 0.02, d - 0.11, 0, 0.09)
    k.slab(EPOXY, -w / 2 - 0.006, w / 2 + 0.006, 0, d, h - 0.036, h, 0.005), k.slab(EPOXY, -w / 2 - 0.004, w / 2 + 0.004, 0, 0.018, h, h + 0.09)
    for i in range(5):  # drawers and doors, with a card on each
        x = -w / 2 + w / 5 * (i + 0.5)
        for n, (z0, z1) in enumerate(((0.10, 0.63), (0.636, 0.855)) if i % 2 else ((0.10, 0.35), (0.356, 0.603), (0.609, 0.855))):
            k.slab(LAB if i % 2 else LAB_GREEN, x - w / 10 + 0.003, x + w / 10 - 0.003, y, y + 0.019, z0, z1)
            if z1 - z0 > 0.4:
                _grip(k, (x + 0.16, y + 0.019, z1 - 0.20), (x + 0.16, y + 0.019, z1 - 0.06))
                k.add(BRUSHED, *(cylinder(0.0045, 0.028, (x - w / 10 + 0.004, y + 0.020, z), 12) for z in (z0 + 0.07, z1 - 0.07)))
            else:
                _grip(k, (x - 0.065, y + 0.019, (z0 + z1) / 2 - 0.01), (x + 0.065, y + 0.019, (z0 + z1) / 2 - 0.01))
                k.slab(BRUSHED, x - 0.042, x + 0.042, y + 0.018, y + 0.0205, z1 - 0.062, z1 - 0.024), _note(k, x, z1 - 0.058, y + 0.0208, 0.074, 0.030, 10 * i + n)
    # A shelf along the wall, with a rail for when the building shakes in the wind
    k.slab(LAB, -w / 2, w / 2, 0.004, 0.196, 1.360, 1.378)
    k.add(BRUSHED, hw.pipe([(-w / 2 + 0.012, 0.012, 1.425), (-w / 2 + 0.012, 0.190, 1.425), (w / 2 - 0.012, 0.190, 1.425), (w / 2 - 0.012, 0.012, 1.425)], 0.0045, 0.015, 10))
    for x in (-w / 2 + 0.03, 0.0, w / 2 - 0.03):
        k.slab(ZINC, x - 0.0125, x + 0.0125, 0.001, 0.024, h + 0.09, 1.595), k.add(HOLE, *(field(x - 0.003, x + 0.003, z, z + 0.016, 0.0245) for z in np.arange(h + 0.12, 1.33, 0.032)))
        k.add(ZINC, moved(upright([(0.02, 1.30), (0.185, 1.345), (0.185, 1.358), (0.02, 1.358)], 0.0015), (x, 0, 0), math.pi / 2)), k.add(BRUSHED, cylinder(0.004, 0.026, (x, 0.190, 1.402), 10))
    k.solid(-w / 2, w / 2, 0, 0.20, 1.34, 1.58)
    x, n = -w / 2 + 0.09, 0
    while x < w / 2 - 0.07:
        kind, r, n = rng.random(), rng.uniform(0.030, 0.046), n + 1
        if kind < 0.50:
            _bottle(k, x, 0.095, 1.378, r, rng.uniform(3.4, 4.2) * r, seed=10 * seed + n, cap=(JET, JET, PVC)[rng.integers(3)])
        elif kind < 0.72:
            _bottle(k, x, 0.095, 1.378, r, 3.9 * r, PVC, (real("Plastic010", "2f5684", rough=0.45), real("Plastic010", "8a3328", rough=0.45), PVC)[rng.integers(3)], seed=10 * seed + n)
        elif kind < 0.86:
            r = 0.050
            _flask(k, _erlenmeyer(r, 0.150), (x, 0.095, 1.378), (0.022, 0.054, 0.036)[n % 3], (paint("7d6a2c", rough=0.05, coat=1.0), WATER, paint("35586a", rough=0.05, coat=1.0), WATER)[n % 4], 75 + 40 * (n % 2))
        else:
            r = 0.062
            k.slab(BOARD, x - r, x + r, 0.03, 0.17, 1.378, 1.378 + 0.085), _note(k, x, 1.388, 0.1704, 0.10, 0.060, n)
        x += 2 * r + rng.uniform(0.004, 0.05)
    # The rail for current and gas on the wall
    k.slab(LAB, -0.98, 0.98, 0.0, 0.028, 1.065, 1.150)
    for x in (-0.86, -0.78, 0.30, 0.38, 0.80):
        _socket(k, x, 1.108, 0.028)
    for x, colour in ((-0.30, "8d7630"), (-0.22, "34506b"), (0.55, "8d7630")):
        k.add(BRASS, _lay(lathe([(0.013, 0), (0.013, 0.004), (0.007, 0.006), (0.007, 0.016), (0, 0.016)], 24), (x, 0.028, 1.105))), k.add(real("Plastic010", colour, rough=0.5), _lay(lathe([(0.014, 0.016), (0.015, 0.018), (0.015, 0.026), (0.012, 0.029), (0, 0.029)], 10), (x, 0.028, 1.105)))
    # The microscope, tubes in their stand, and a flask on a tripod
    _have(k, scan("industrial_microscope", (0.18, None, None), only="industrial_microscope"), (0.10, 0.0, h))
    k.solid(0.01, 0.19, 0.10, 0.38, h, h + 0.46)
    _have(k, scan("chemistry_set", (0.38, None, None), only="chemistry_set_test_tube_stand_a"), (-0.61, 0.159, h))
    for i, x in enumerate(np.linspace(-0.755, -0.465, 7)):
        line = [(0, 0), (0.005, 0.001), (0.0086, 0.006), (0.0095, 0.012), (0.0095, 0.142), (0.0112, 0.145)]
        if i not in (2, 5):
            k.add(GLASS, moved(_vessel(line, 0.0012, 20), (x, 0.20, h + 0.013))), k.add((WATER, paint("a8743a", rough=0.02, clear=0.7), paint("b9c9a0", rough=0.02, clear=0.75))[rng.integers(3)], moved(_filled(line, rng.uniform(0.03, 0.09), 0.0014, 20), (x, 0.20, h + 0.013)))
    k.solid(-0.80, -0.42, 0.14, 0.26, h, h + 0.16)
    _have(k, scan("bunsen_burner", (0.155, None, None), back=False, tint="6a6553"), (0.66, 0.20, h))
    _flask(k, _erlenmeyer(0.056, 0.112), (0.66, 0.20, h + 0.194), 0.034, paint("5f3d16", rough=0.05, coat=1.0), 80)
    k.solid(0.575, 0.745, 0.115, 0.285, h, h + 0.31)
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    for x in (-0.86, -0.38, 0.12, 0.62):
        k.spot(x, d - 0.17, h, "small")
    return k.piece("lab bench", w, d, cut=1.65)


def _dial(k: Kit, x, z, y, r=0.04, turn=0.6) -> None:
    """A round gauge on a front that looks along y, its needle turned so far to the right."""
    k.add(JET, _lay(lathe([(r, 0), (r, 0.011), (0.93 * r, 0.015), (0.87 * r, 0.012), (0.87 * r, 0.006)], 40), (x, y, z)))
    k.add(SHEET, disc(0.88 * r, (x, y + 0.006, z), 40))
    marks = []
    for i, a in enumerate(np.linspace(-2.2, 2.2, 21)):
        wide, deep = (0.022 * r, 0.20 * r) if i % 5 == 0 else (0.012 * r, 0.11 * r)
        way, side = np.array([-math.sin(a), math.cos(a)]), np.array([math.cos(a), math.sin(a)]) * wide
        marks.append(flat([(x + px, z + pz) for px, pz in (0.78 * r * way + side, 0.78 * r * way - side, (0.78 * r - deep) * way - side, (0.78 * r - deep) * way + side)], y + 0.0066))
    way, side = np.array([-math.sin(turn), math.cos(turn)]) * r, np.array([math.cos(turn), math.sin(turn)]) * r
    k.add(INK, *marks, flat([(x + px, z + pz) for px, pz in (0.035 * side - 0.15 * way, 0.70 * way, -0.035 * side - 0.15 * way)], y + 0.0072), disc(0.09 * r, (x, y + 0.0076, z), 16))


def _dial_on(k: Kit, at, r) -> None:
    """The same gauge, let into something level and to be read by who looks along x."""
    own = Kit()
    _dial(own, 0, 0, 0, r, -1.5)
    _have(k, [Part(*p) for p in own.parts], at, math.pi / 2, 0, math.pi / 2)


def fume_hood() -> Piece:
    """Whatever smokes or smells is done behind this pane."""
    k, w, d, z0 = Kit(), 1.30, 0.82, 0.900
    y = d - 0.046
    k.slab(LAB, -w / 2 + 0.002, w / 2 - 0.002, 0.004, y - 0.002, 0.10, 0.860), k.slab(JET, -w / 2 + 0.03, w / 2 - 0.03, 0.02, d - 0.12, 0, 0.10)
    for s in (1, -1):
        k.slab(LAB_GREEN, *sorted((s * 0.0015, s * (w / 2 - 0.004))), y, y + 0.019, 0.108, 0.852)
        _grip(k, (s * 0.050, y + 0.019, 0.60), (s * 0.050, y + 0.019, 0.76))
        k.add(BRUSHED, *(cylinder(0.0045, 0.030, (s * (w / 2 - 0.002), y + 0.020, z), 12) for z in (0.20, 0.76)))
        k.add(HOLE, *(field(s * 0.33 - 0.09, s * 0.33 + 0.09, z, z + 0.006, y + 0.0194) for z in np.arange(0.17, 0.27, 0.018)))
        # The posts beside the pane, with taps for gas and water
        a, b = sorted((s * w / 2 - s * 0.002, s * 0.578))
        k.slab(LAB, a, b, 0.004, d - 0.006, z0 - 0.014, 1.645), k.slab(BRUSHED, *sorted((s * 0.578, s * 0.562)), d - 0.078, d - 0.030, z0, 1.645)
        for z, colour in ((1.00, "8d7630"), (1.075, "34506b"), (1.15, "46583f")):
            k.add(BRASS, _lay(lathe([(0.014, 0), (0.014, 0.004), (0.007, 0.006), (0.007, 0.014), (0, 0.014)], 24), (s * 0.614, d - 0.006, z)))
            k.add(real("Plastic010", colour, rough=0.5), _lay(lathe([(0.015, 0.012), (0.0165, 0.014), (0.0165, 0.022), (0.013, 0.025), (0, 0.025)], 10), (s * 0.614, d - 0.006, z)))
        _socket(k, s * 0.614, 1.33, d - 0.006, 0.027)
    k.slab(EPOXY, -w / 2 - 0.002, w / 2 + 0.002, 0, d, 0.860, z0 - 0.014, 0.005), k.slab(EPOXY, -0.578, 0.578, d - 0.09, d - 0.002, z0 - 0.014, z0, 0.004)
    # Behind the pane: the wall with slots through which the air is drawn, a lamp, and work that was left standing
    k.slab(CAST, -0.578, 0.578, 0.004, 0.012, z0 - 0.014, 1.65)
    for low, high in ((z0 + 0.02, 1.17), (1.19, 1.42), (1.44, 1.60)):
        k.slab(PVC, -0.572, 0.572, 0.050, 0.056, low, high), _bolts(k, BRUSHED, [(s * 0.54, 0.056, z) for s in (1, -1) for z in (low + 0.03, high - 0.03)], radius=0.005)
    k.slab(LAB, -0.578, 0.578, 0.05, d - 0.08, 1.628, 1.645), k.slab(PVC, -0.46, 0.46, 0.38, 0.50, 1.612, 1.628)
    k.drum(paint("f2f7f5", glow=5.0), (0, 0.44, 1.594), 0.013, 0.42, "x", 24)
    for s in (1, -1):
        k.slab(PVC, s * 0.432 - 0.014, s * 0.432 + 0.014, 0.415, 0.465, 1.574, 1.614, 0.005)
    k.slab(FRIDGE, -0.41, -0.22, 0.27, 0.49, z0 - 0.014, z0 + 0.052, 0.010), k.add(CAST, moved(lathe([(0.082, 0), (0.082, 0.008), (0.078, 0.011), (0, 0.011)], 40), (-0.315, 0.38, z0 + 0.052)))
    for x in (-0.36, -0.27):
        k.add(JET, _lay(lathe([(0.013, 0), (0.012, 0.012), (0, 0.013)], 24), (x, 0.49, z0 + 0.018)))
    for x, yy, z, r, high, to, what in ((-0.315, 0.38, z0 + 0.063, 0.062, 0.165, 0.055, "85571f"), (0.00, 0.33, z0 - 0.014, 0.056, 0.150, 0.034, "7d6a2c"), (0.10, 0.44, z0 - 0.014, 0.046, 0.125, 0.045, "1f4560")):
        _flask(k, _erlenmeyer(r, high), (x, yy, z), to, paint(what, rough=0.05, coat=1.0), 70 + 400 * x)
    _have(k, scan("chemistry_set", only=("chemistry_set_clamp_stand", "chemistry_set_clamp")), (0.34, 0.22, z0 - 0.014)), _have(k, scan("chemistry_set", only="chemistry_set_beaker_large"), (0.46, 0.33, z0 - 0.014))
    for x, yy, r, n in ((-0.50, 0.16, 0.044, 1), (-0.40, 0.14, 0.040, 2), (-0.12, 0.13, 0.044, 3), (-0.02, 0.15, 0.036, 4)):
        _bottle(k, x, yy, z0 - 0.014, r, 4.0 * r, (BROWN_GLASS, PVC)[n % 2], seed=n)
    k.rod(real("Plastic010", "8f4f35", rough=0.6), hw.hanging([(0.560, 0.60, 1.0), (0.50, 0.60, 0.985), (0.44, 0.55, 0.905), (0.25, 0.50, 0.892), (0.12, 0.55, 0.892), (0.02, 0.50, 0.892)], 10), 0.0055, 10)
    # The pane itself, almost shut
    k.slab(GLASS, -0.564, 0.564, d - 0.058, d - 0.0538, 0.986, 1.640), k.slab(BRUSHED, -0.564, 0.564, d - 0.074, d - 0.038, 0.952, 0.988, 0.007), k.slab(BRUSHED, -0.20, 0.20, d - 0.040, d - 0.014, 0.956, 0.962)
    # Above it: the fan's switch, a gauge, and slots
    k.slab(LAB, -w / 2 + 0.002, w / 2 - 0.002, 0.004, d - 0.022, 1.645, 2.118), k.slab(LAB, -w / 2 + 0.006, w / 2 - 0.006, d - 0.022, d - 0.004, 1.651, 2.112)
    _bolts(k, BRUSHED, [(s * 0.62, d - 0.004, z) for s in (1, -1) for z in (1.675, 2.088)], radius=0.005)
    k.slab(HOLE, -0.22, 0.22, d - 0.005, d - 0.0035, 1.88, 2.06)
    for z in np.arange(1.892, 2.055, 0.020):
        k.add(LAB, moved(block((0.222, 0.0095, 0.0012)), (0, d - 0.002, z), 0, 0, -0.7))
    k.slab(JET, 0.30, 0.57, d - 0.004, d + 0.004, 1.70, 1.85, 0.006), _dial(k, 0.375, 1.775, d + 0.004, 0.050, 0.5)
    for x, colour in ((0.462, paint("4dd880", glow=0.9)), (0.500, paint("5a1512", rough=0.2)), (0.538, paint("5a3c10", rough=0.2))):
        k.add(colour, _lay(lathe([(0.0055, 0), (0.0055, 0.003), (0.003, 0.0055), (0, 0.006)], 16), (x, d + 0.004, 1.812))), k.slab(CAST, x - 0.010, x + 0.010, d + 0.004, d + 0.009, 1.732, 1.768, 0.003)
    _note(k, -0.46, 1.70, d - 0.0036, 0.19, 0.13, 21), _note(k, -0.30, 1.72, d - 0.0036, 0.074, 0.074, 22, real("Paper003", "c9b24a", rough=0.8))
    tube = [(r, 0.012 + 0.079 * i + dz) for i in range(6) for r, dz in ((0.130, 0), (0.130, 0.070), (0.1335, 0.0735), (0.1335, 0.0755))]
    k.add(ZINC, moved(lathe([(0.165, 0), (0.165, 0.004), (0.132, 0.006), *tube, (0.130, 0.482)], 48), (0, 0.36, 2.118))), _bolts(k, ZINC, [(0.149 * math.cos(a), 0.36 + 0.149 * math.sin(a), 2.122) for a in np.arange(8) * math.pi / 4], (0, 0, 1), 0.006)
    k.solid(-w / 2, w / 2, 0, d, 0, 2.12)
    k.glow((0, 0.44, 1.594), 0.016, (0.92, 1.0, 0.97), 120000)
    return k.piece("fume hood", w, d, cut=2.0)


def sample_fridge(seed=0) -> Piece:
    """Behind its door stand hundreds of samples in the light of a tube."""
    k, w, d, h = Kit(), 0.90, 0.72, 2.00
    rng, y, top = np.random.default_rng(seed), d - 0.052, h - 0.215
    k.slab(FRIDGE, -w / 2 + 0.002, w / 2 - 0.002, 0.004, 0.05, 0.07, h - 0.004), k.slab(JET, -w / 2 + 0.02, w / 2 - 0.02, 0.02, d - 0.05, 0, 0.07)
    for s in (1, -1):
        k.slab(FRIDGE, *sorted((s * (w / 2 - 0.002), s * (w / 2 - 0.046))), 0.05, y - 0.006, 0.07, h - 0.004)
        k.add(BRUSHED, *(field(s * 0.396 - 0.004, s * 0.396 + 0.004, z, z + 0.012, y - 0.055) for z in np.arange(0.28, top - 0.05, 0.025)))
    k.slab(FRIDGE, -w / 2 + 0.046, w / 2 - 0.046, 0.05, y - 0.006, 0.07, 0.205), k.slab(FRIDGE, -w / 2 + 0.046, w / 2 - 0.046, 0.05, y - 0.006, top, h - 0.004)
    k.slab(FRIDGE, -w / 2 + 0.002, w / 2 - 0.002, y - 0.006, d - 0.006, top + 0.006, h - 0.004, 0.012), k.slab(FRIDGE, -w / 2 + 0.002, w / 2 - 0.002, y - 0.006, d - 0.012, 0.07, 0.196, 0.010)
    k.add(HOLE, *(field(-0.30, 0.30, z, z + 0.005, d - 0.0116) for z in np.arange(0.095, 0.17, 0.014)))
    # The door: a frame with a seal, a pane, and its hinges
    for grown, colour, y0, y1 in ((0.006, JET, y - 0.006, y), (0.0, BRUSHED, y, d - 0.012)):
        for s in (1, -1):
            k.slab(colour, *sorted((s * (w / 2 - 0.004 - grown), s * (w / 2 - 0.062 + grown))), y0, y1, 0.204 + grown, top - grown)
        k.slab(colour, -w / 2 + 0.062, w / 2 - 0.062, y0, y1, 0.204 + grown, 0.264), k.slab(colour, -w / 2 + 0.062, w / 2 - 0.062, y0, y1, top - 0.060, top - grown)
    k.slab(GLASS, -w / 2 + 0.060, w / 2 - 0.060, d - 0.030, d - 0.0255, 0.262, top - 0.058)
    k.add(JET, *(moved(block(half, at)) for half, at in (((w / 2 - 0.064, 0.002, 0.003), (0, d - 0.021, 0.267)), ((w / 2 - 0.064, 0.002, 0.003), (0, d - 0.021, top - 0.063)), ((0.003, 0.002, 0.63), (w / 2 - 0.065, d - 0.021, 1.0)), ((0.003, 0.002, 0.63), (0.065 - w / 2, d - 0.021, 1.0)))))
    for z in (0.26, top - 0.06):
        k.add(BRUSHED, cylinder(0.008, 0.035, (w / 2 - 0.004, d - 0.012, z), 16))
    _grip(k, (0.033 - w / 2, d - 0.012, 0.88), (0.033 - w / 2, d - 0.012, 1.26), 0.034, 0.009, JET)
    # What it holds: racks with little tubes, bottles, and boxes
    k.drum(paint("eef7f8", glow=4.0), (0, y - 0.045, top - 0.022), 0.012, 0.37, "x", 20), k.slab(PVC, -0.40, 0.40, y - 0.075, y - 0.020, top - 0.008, top)
    for i, z in enumerate((0.235, 0.535, 0.835, 1.135, 1.435)):
        k.add(BRUSHED, *(hw.pipe([(-0.402, yy, z - 0.004), (0.402, yy, z - 0.004)], 0.004, sides=8) for yy in (0.10, 0.36, y - 0.10)))
        k.add(BRUSHED, *(hw.pipe([(x, 0.08, z - 0.001), (x, y - 0.095, z - 0.001), (x, y - 0.090, z - 0.012)], 0.0016, sides=5) for x in np.arange(-0.39, 0.395, 0.026)))
        kind = (i + seed) % 3
        if kind == 0:
            for x in (-0.262, 0.0, 0.262):
                if rng.random() < 0.88:
                    k.slab(FOAM, x - 0.122, x + 0.122, 0.28, y - 0.105, z, z + 0.052), k.add(BROWN_GLASS if rng.random() < 0.3 else GLASS, *(cylinder(0.0125, 0.040, (x + dx, yy, z + 0.052), 14) for dx in np.linspace(-0.098, 0.098, 6) for yy in (0.40, 0.48, 0.535)))
                    lids = [cylinder(0.0145, 0.011, (x + dx, yy, z + 0.100), 14) for dx in np.linspace(-0.098, 0.098, 6) for yy in (0.40, 0.48, 0.535) if rng.random() < 0.93]
                    k.add((real("Plastic010", "38597f", rough=0.45), PVC, real("Plastic010", "86382c", rough=0.45), JET)[rng.integers(4)], *lids)
        elif kind == 1:
            for x in np.linspace(-0.34, 0.34, 8):
                if rng.random() < 0.88:
                    r = rng.uniform(0.032, 0.038)
                    _bottle(k, x, y - 0.155 + rng.uniform(-0.02, 0.02), z, r, 4.4 * r, (paint("d4e2e2", rough=0.03, clear=0.85), PVC, BROWN_GLASS)[rng.integers(3)], (real("Plastic010", "38597f", rough=0.45), PVC, JET)[rng.integers(3)], seed=rng.integers(999))
        else:
            x = -0.385
            while x < 0.25:
                wide, high = rng.uniform(0.12, 0.17), rng.uniform(0.06, 0.13)
                for n in range(rng.integers(1, 3)):
                    k.slab((PVC, BOARD, FOAM)[rng.integers(3)], x, x + wide, 0.30, y - 0.13 + rng.uniform(0, 0.02), z + n * (high + 0.001), z + n * (high + 0.001) + high), _note(k, x + wide / 2, z + n * (high + 0.001) + 0.012, y - 0.1085, 0.6 * wide, 0.6 * high, rng.integers(999))
                x += wide + rng.uniform(0.006, 0.03)
    # How cold it is, and a list of what is where
    k.slab(JET, 0.10, 0.34, d - 0.008, d - 0.001, h - 0.165, h - 0.055, 0.006), k.add(paint("ff4a30", glow=0.9), _stencil("-18 C", 0.040, (0.22, d - 0.0004, h - 0.130)))
    k.add(BRUSHED, _lay(hw.screw(0.010, 0.003, 20), (-0.395, d - 0.006, h - 0.11))), _note(k, -0.20, h - 0.170, d - 0.0054, 0.21, 0.125, 31 + seed)
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    k.glow((0, y - 0.045, top - 0.022), 0.016, (0.86, 0.97, 1.0), 120000)
    return k.piece("fridge", w, d, cut=2.05)


def specimen_tank() -> Piece:
    """What the drill brought up two winters ago. Nobody has given it a name yet."""
    k, y = Kit(), 0.52
    base = [(0.480, 0), (0.480, 0.030), (0.455, 0.036), (0.455, 0.255), (0.500, 0.262), (0.505, 0.268), (0.505, 0.290), (0.500, 0.296), (0.470, 0.297), (0.470, 0.318), (0, 0.318)]
    head = [(0, 1.952), (0.470, 1.952), (0.470, 1.973), (0.500, 1.974), (0.505, 1.980), (0.505, 2.002), (0.500, 2.008), (0.462, 2.012), (0.462, 2.120), (0.440, 2.150), (0.300, 2.185), (0, 2.196)]
    k.add(CAST, moved(lathe(base, 72), (0, y, 0)), moved(lathe(head, 72), (0, y, 0))), k.add(real("rubber_tiles", "1c1d1e", rough=0.8), moved(lathe([(0.4735, 0.300), (0.4735, 0.316)], 72), (0, y, 0)), moved(lathe([(0.4735, 1.954), (0.4735, 1.971)], 72), (0, y, 0)))
    for turn, z, up in ((0.0, 0.297, 1), (0.08, 1.973, -1)):
        _bolts(k, ZINC, [(0.488 * math.cos(a), y + 0.488 * math.sin(a), z) for a in np.arange(20) * math.tau / 20 + turn], (0, 0, up), 0.009)
    for a in np.arange(4) * math.pi / 2 + 0.55:
        k.add(ZINC, moved(cylinder(0.009, 0.84, sides=20), (0.488 * math.cos(a), y + 0.488 * math.sin(a), 1.135)))
    k.add(paint("a8872c", rough=0.6), *(moved(_band(0.4555, 0.150, 0.185, a, a + 6), (0, y, 0)) for a in np.arange(0, 360, 12)))
    # Old spirit behind thick glass, and in it the animal, with a lamp above
    k.add(GLASS, moved(lathe([(0.4660, 0.319), (0.4660, 1.951), (0.4610, 1.951), (0.4610, 0.319), (0.4660, 0.319)], 96), (0, y, 0)))
    k.add(paint("d9e2c6", rough=0.02, clear=0.86), moved(lathe([(0, 0.320), (0.459, 0.320), (0.459, 1.951), (0, 1.951)], 96), (0, y, 0)))
    k.add(CAST, moved(lathe([(0.076, 1.850), (0.100, 1.862), (0.120, 1.900), (0.120, 1.950)], 40), (0, y + 0.27, 0)), moved(lathe([(0.115, 1.948), (0.112, 1.902), (0.092, 1.868), (0.076, 1.853)], 40), (0, y + 0.27, 0)))
    k.add(real("Wallpaper001A", "75806c", rough=0.6), moved(hw.cover([(0.451, 0.330), (0.451, 1.945)], 190, 350, 0.002), (0, y, 0)))  # its hind wall is painted
    _have(k, _woodlouse(0.98), (0.0, y + 0.01, 1.08), math.radians(-118), -math.pi / 2 + 0.36)
    k.add(ZINC, *(hw.pipe([(-0.007 + s * 0.088, y - 0.020 - s * 0.047, 1.95), (-0.007 + s * 0.088, y - 0.020 - s * 0.047, 1.36)], 0.0012, sides=6) for s in (1, -1)))  # it hangs on wires
    rng = np.random.default_rng(2)
    k.add(real("Snow006", "b9b79f", rough=0.8), *(ellipsoid((rng.uniform(0.002, 0.005),) * 3, (r * math.cos(a), y + r * math.sin(a), 0.325 + 1.4 * rng.random() ** 3), 4, 6) for a, r in zip(rng.uniform(0, math.tau, 60), rng.uniform(0.05, 0.42, 60))))
    # In front: how full and how warm it is, and a tap
    k.slab(CAST, -0.15, 0.15, y + 0.42, y + 0.482, 0.060, 0.235, 0.012), _dial(k, -0.075, 0.150, y + 0.482, 0.050, -0.7), _note(k, 0.070, 0.105, y + 0.4824, 0.105, 0.090, 77)
    k.add(BRASS, moved(lathe([(0.016, 0), (0.016, 0.012), (0.011, 0.014), (0.011, 0.050), (0, 0.050)], 24), (0.30, y + 0.33, 0.12), math.radians(-42), 0, -math.pi / 2))
    _wheel(k, (0.334, y + 0.368, 0.12), 0.030, RED)
    for x in (-0.24, 0.24):
        k.add(ZINC, hw.pipe([(x, y, 2.14), (x, y, 2.50), (x * 1.5, 0.30, 2.50), (x * 1.5, 0.0, 2.50)], 0.042, 0.09, 32, 6)), k.add(ZINC, moved(lathe([(0.066, 0), (0.066, 0.012), (0.045, 0.014), (0.045, 0.03)], 32), (x, y, 2.165)))
        _bolts(k, ZINC, [(x + 0.055 * math.cos(a), y + 0.055 * math.sin(a), 2.178) for a in np.arange(6) * math.pi / 3], (0, 0, 1), 0.006)
    k.solid(-0.44, 0.44, 0.06, 0.98, 0, 2.20)
    k.add(paint("f0f6ea", glow=5.0), moved(lathe([(0, 1.800), (0.034, 1.806), (0.058, 1.824), (0.070, 1.850), (0.066, 1.872)], 40), (0, y + 0.27, 0)))
    k.glow((0, y + 0.27, 1.835), 0.042, (0.90, 1.0, 0.84), 90000)
    return k.piece("tank", 1.04, 1.04, cut=2.21)


def _woodlouse(long: float) -> Model:
    """An animal of the deep sea, a woodlouse as big as a dog: lying with its back up and its head at +x, its middle at 0."""
    shell, spots, soft, eye = real("brown_leather", "43392f", rough=0.42, coat=0.3, wide=0.3), real("brown_leather", "352d25", rough=0.42, coat=0.3, wide=0.3), real("brown_leather", "4a3e33", rough=0.5, wide=0.3), paint("0d0c0b", rough=0.08)
    plates, legs, u = [], [], np.linspace(-1, 1, 33)

    def broad(t):  # half as wide as it is, from its tail (0) to its head (1)
        return 0.215 * long * max(1 - abs((t - 0.50) / 0.54) ** 2.3, 0.02) ** 0.6

    joints = [0.17, 0.215, 0.26, 0.305, 0.35, 0.44, 0.53, 0.62, 0.71, 0.795, 0.875, 0.945]
    for a, b in zip(joints, joints[1:]):  # each plate lies over the one behind it, and its ends point to the tail
        rows = []
        for v in np.linspace(-0.12, 1.12, 9):
            wide = broad(a + (b - a) * v) * (1.030 - 0.045 * v)
            x = (a + (b - a) * v - 0.5 - 0.030 * np.abs(u) ** 3.5 * (1.4 - v)) * long
            rows.append(np.column_stack([x, wide * u, 0.120 * long * (wide / (0.215 * long)) ** 0.7 * (1 - 0.98 * np.abs(u) ** 2.3) + 0.0070 * long * (0.7 - v) + 0.0085 * long * math.sin(math.pi * min(max(v, 0), 1)) ** 0.7]))
        plates.append(hw.sheet(rows, 0.0045 * long))
    tail = []
    for v in np.linspace(0, 1, 9):  # its shield behind, with thorns
        wide = broad(0.19) * (1 - 0.28 * v**2)
        tail.append(np.column_stack([(-0.315 - 0.155 * v * (1 - 0.22 * np.abs(u) ** 2.5)) * long, wide * u, (0.062 * (1 - v) ** 0.7 + 0.014) * long * (1 - 0.85 * np.abs(u) ** 2.5) + 0.002 * long]))
    plates.append(hw.sheet(tail, 0.0045 * long))
    plates += [hw.pipe([((-0.462 + 0.03 * s * s) * long, s * 0.72 * broad(0.19), 0.013 * long), ((-0.492 + 0.03 * s * s) * long, s * 0.76 * broad(0.19), 0.012 * long)], [0.006 * long, 0.0008 * long], sides=8) for s in np.linspace(-0.85, 0.85, 11)]
    skull = [np.column_stack([(0.425 + 0.075 * v * (1 - 0.35 * np.abs(u) ** 2.2)) * long, broad(0.93) * u * (1 - 0.12 * v), 0.074 * long * (1 - 0.92 * np.abs(u) ** 2.4) * (1 - v**2.6) + 0.018 * long * (1 - v)]) for v in np.linspace(0, 1, 9)]
    plates.append(hw.sheet(skull, 0.0045 * long))
    c = np.arange(20) * math.tau / 20
    body = [np.column_stack([np.full(20, t - 0.5) * long, 0.80 * broad(t) * np.cos(c), 0.030 * long + 0.042 * long * np.sin(c)]) for t in np.linspace(0.06, 0.95, 16)]
    for s in (1, -1):
        for i, t in enumerate(np.linspace(0.38, 0.88, 7)):
            out, x, back = broad(t), (t - 0.5) * long, (0.5 - i / 6) * 0.10 * long
            way = hw.hanging([(x, s * 0.45 * out, 0.02 * long), (x - 0.2 * back, s * 0.95 * out, 0.012 * long), (x - 0.8 * back, s * (out + 0.055 * long), -0.030 * long), (x - 1.5 * back, s * (out + 0.030 * long), -0.085 * long), (x - 1.9 * back, s * (out - 0.02 * long), -0.115 * long)], 5)
            thick = np.interp(np.arange(len(way)), [0, 6, 12, 18, 20], np.array([0.0105, 0.0095, 0.0070, 0.0040, 0.0012]) * long)
            legs.append(hw.pipe(way, thick * (0.74 + 0.36 * np.abs(np.cos(math.pi * np.arange(len(way)) / 5)) ** 3), sides=10))
        feeler = hw.hanging([(0.47 * long, s * 0.035 * long, 0.030 * long), (0.54 * long, s * 0.09 * long, 0.045 * long), (0.56 * long, s * 0.17 * long, 0.030 * long), (0.48 * long, s * 0.25 * long, 0.0), (0.33 * long, s * 0.29 * long, -0.03 * long)], 6)
        legs.append(hw.pipe(feeler, np.linspace(0.0085, 0.0014, len(feeler)) * long, sides=10))
        legs.append(hw.pipe([(0.48 * long, s * 0.02 * long, 0.02 * long), (0.53 * long, s * 0.045 * long, 0.012 * long), (0.55 * long, s * 0.075 * long, -0.004 * long)], np.array([0.005, 0.004, 0.0015]) * long, sides=8))
        fan = [np.column_stack([(-0.40 - 0.105 * v) * long + 0 * u[::4], s * (0.62 + 0.42 * v) * broad(0.19) + 0.020 * long * u[::4] * (1 - 0.5 * v), 0.010 * long + 0 * u[::4]]) for v in np.linspace(0, 1, 5)]
        plates.append(hw.sheet(fan, 0.004 * long))
    eyes = [moved(ellipsoid((0.022 * long, 0.034 * long, 0.012 * long), rings=10, sides=20), (0.462 * long, s * 0.72 * broad(0.93), 0.040 * long), s * 0.5, 0.25, -s * 0.5) for s in (1, -1)]
    v, f = join(*plates)
    return [*shaded((v, f), patchy(humps(v, 0.030 * long, 17, 5) + 0.6 * humps(v, 0.15 * long, 18), 0.22), (shell, spots)), Part(join(hw.swept(body), *legs), soft), Part(join(*eyes), eye)]


def printer_stand() -> Piece:
    """A low table on wheels, with reels of plastic below."""
    k, w, d, h = Kit(), 0.90, 0.62, 0.52
    for z in (0.10, h - 0.03):
        k.slab(BRUSHED, -w / 2, w / 2, 0, d, z, z + 0.03, 0.005, solid=True)
    for x in (-w / 2 + 0.03, w / 2 - 0.03):
        for y in (0.03, d - 0.03):
            k.slab(ZINC, x - 0.015, x + 0.015, y - 0.015, y + 0.015, 0.074, h - 0.03)
            _have(k, hw.castor(0.030, 0.078, RUBBER, JET, BRUSHED, 0.022, 0.018), (x - 0.012, y, 0), 0.6 if x < 0 else 2.2)
            k.solid(x - 0.018, x + 0.018, y - 0.018, y + 0.018, 0.0, h - 0.03)
    # Reels on a bar, as wide as a hand
    k.add(ZINC, hw.pipe([(-0.38, 0.36, 0.235), (0.38, 0.36, 0.235)], 0.009, sides=20)), k.add(ZINC, *(hw.pipe([(s * 0.38, 0.36, 0.130), (s * 0.38, 0.36, 0.235)], 0.007, sides=12) for s in (1, -1)))
    flange = lathe([(0.027, 0), (0.100, 0), (0.1005, 0.0015), (0.100, 0.003), (0.027, 0.003), (0.027, 0)], 48)
    wound = [(0.082 + 0.0012 * (n % 2), 0.0035 + 0.00175 * n) for n in range(31)]
    for x, colour in ((-0.24, "a4562a"), (0.0, "3f6d6b"), (0.24, "c9c6bd")):
        k.add(JET, _lay(flange, (x - 0.030, 0.36, 0.235), "x"), _lay(flange, (x + 0.027, 0.36, 0.235), "x"), _lay(lathe([(0.028, 0), (0.028, 0.06)], 32), (x - 0.030, 0.36, 0.235), "x"))
        k.add(real("Plastic010", colour, rough=0.4), _lay(lathe([(0.027, 0.0035), *wound, (0.027, 0.0560)], 48), (x - 0.030, 0.36, 0.235), "x"))
        k.solid(x - 0.03, x + 0.03, 0.26, 0.46, 0.13, 0.34)
    k.spot(0, d / 2 + 0.05, h, "medium")
    return k.piece("stand", w, d)


def thaw_table() -> Piece:
    """A block of ice is melting here, and something in it comes to light."""
    k, w, d, h = Kit(), 1.60, 0.80, 0.78
    k.slab(BRUSHED, -w / 2, w / 2, 0, d, h - 0.05, h, 0.008, solid=True)
    lip = [(0.0, 0.0), (0.0, 0.032), (0.004, 0.036), (0.016, 0.036), (0.018, 0.033)]  # a rim of bent sheet, seen from its end
    k.add(BRUSHED, hw.folded([(a, h + b) for a, b in lip], -w / 2, w / 2, 0.002), hw.folded([(d - a, h + b) for a, b in lip], -w / 2, w / 2, 0.002))
    for s in (1, -1):
        k.add(BRUSHED, moved(hw.folded([(a, h + b) for a, b in lip], -d / 2, d / 2, 0.002), (s * w / 2, d / 2, 0), s * math.pi / 2))
    for x in (-w / 2 + 0.06, w / 2 - 0.06):
        for y in (0.06, d - 0.06):
            k.add(ZINC, cylinder(0.020, (h - 0.10) / 2, (x, y, (h - 0.05) / 2 + 0.020), 32)), k.add(JET, cylinder(0.025, 0.012, (x, y, 0.012), 28, 0.021))
            k.solid(x - 0.022, x + 0.022, y - 0.022, y + 0.022, 0, h - 0.05)
        k.add(ZINC, hw.pipe([(x, 0.06, 0.20), (x, d - 0.06, 0.20)], 0.012, sides=20))
    k.add(ZINC, hw.pipe([(-w / 2 + 0.06, 0.06, 0.20), (w / 2 - 0.06, 0.06, 0.20)], 0.012, sides=20))
    # Clear ice, melting at its edges, and in it an animal whose back is free by now, and threads of old air
    rng = np.random.default_rng(12)
    for seed, (x0, x1, y0, y1, high) in enumerate(((-0.54, 0.46, 0.12, 0.66, 0.345), (0.34, 0.63, 0.20, 0.60, 0.21))):
        ice, faces = worn(chunk(x0, x1, y0, y1, h - 0.03, h + high, 21 + seed, 0.12), (48, 26)[seed], 16)
        out = ice - ice.mean(axis=0)
        ice += out / np.linalg.norm(out, axis=1, keepdims=True) * (0.014 * humps(ice, 0.16, seed) - 0.006)[:, None]
        ice[:, 2] = np.maximum(ice[:, 2], h + 0.0025)
        _have(k, shaded((ice, faces), patchy(humps(ice, 0.17, 40 + seed, 5), 0.10), (MELTING, HAZY)))
        size, middle = np.array([x1 - x0, y1 - y0, high]) / 2, np.array([(x0 + x1) / 2, (y0 + y1) / 2, h + high / 2])
        for way in rng.normal(size=((160, 40)[seed], 3)):
            way = way / np.linalg.norm(way)
            a, b = np.sort(rng.uniform(0.25, 0.85, 2))
            k.add(AIR, hw.pipe(middle + size * way * np.array([[a], [(a + b) / 2], [b]]) + rng.normal(0, 0.003, (3, 3)), np.array([0.0004, rng.uniform(0.0012, 0.0028), 0.0004]), sides=4))
        for i in range((9, 2)[seed]):  # cracks inside it, white with air
            u, v = np.meshgrid(np.linspace(-1, 1, 44), np.linspace(-1, 1, 44))
            p = moved((np.column_stack([u.ravel(), v.ravel(), 0.12 * (u * v).ravel()]) * rng.uniform(0.05, 0.14), None), middle + size * rng.uniform((-0.8, -0.6, -0.6), (0.8, 0.6, 0.5)), *rng.uniform(0, math.pi, 3))[0]
            lace = 1.0 - 1.5 * np.hypot(u, v).ravel() + 0.75 * humps(p, 0.045, 60 + i, 5)
            _have(k, [q for q in shaded(net(p.reshape(44, 44, 3)), patchy(lace, 0.35), (HOLE, AIR)) if q.colour is AIR])
    _have(k, _woodlouse(0.92), (-0.03, 0.39, h + 0.270), 0.06, -0.05)
    k.add(CLEAR_ICE, *(moved(rock((0.05, 0.035, 0.018), seed=i), (x, y, h + z)) for i, (x, y, z) in enumerate(((-0.30, 0.27, 0.355), (0.12, 0.52, 0.350), (0.30, 0.30, 0.345), (-0.10, 0.23, 0.345)))))
    k.add(real("Metal009", "7b8082", rough=0.04, metal=0.6), moved(patch(0.70, 0.31, 4, 0.0012, 64), (0, 0.40, h))), k.add(HOLE, cylinder(0.022, 0.0006, (0.52, 0.42, h + 0.0002), 32))
    # What melts runs into a pail
    pail = [(0, 0), (0.118, 0), (0.121, 0.004), (0.131, 0.110), (0.134, 0.112), (0.135, 0.118), (0.133, 0.122), (0.149, 0.318), (0.1545, 0.321), (0.156, 0.327), (0.1545, 0.332)]
    k.add(real("Metal038", "90938f", rough=0.5, metal=0.45, wide=0.4), moved(_vessel(pail, 0.0015, 48), (0.52, 0.42, 0))), k.add(WATER, moved(_filled(pail, 0.12, sides=48), (0.52, 0.42, 0)))
    k.add(ZINC, hw.pipe(hw.hanging([(0.52 - 0.156, 0.42, 0.310), (0.40, 0.55, 0.300), (0.52, 0.585, 0.296), (0.64, 0.55, 0.300), (0.52 + 0.156, 0.42, 0.310)], 8), 0.0032, sides=10))
    k.add(ZINC, cylinder(0.026, 0.020, (0.52, 0.42, h - 0.068), 32)), k.add(JET, hw.pipe(hw.hanging([(0.52, 0.42, h - 0.07), (0.522, 0.418, 0.58), (0.50, 0.43, 0.42), (0.535, 0.41, 0.25), (0.53, 0.40, 0.17)], 8), 0.015, sides=20))
    k.solid(0.36, 0.68, 0.26, 0.58, 0, 0.34)
    k.solid(-0.50, 0.58, 0.14, 0.62, h, h + 0.44)
    # A lamp on a post hangs over it, in a shade of enamelled sheet metal
    k.add(ZINC, cylinder(0.012, 0.40, (-0.72, 0.06, h + 0.40), 24), moved(lathe([(0.045, 0), (0.045, 0.005), (0.018, 0.008), (0.018, 0.045), (0.012, 0.047)], 32), (-0.72, 0.06, h)), hw.pipe([(-0.72, 0.06, h + 0.74), (-0.05, 0.42, h + 1.02)], 0.008, sides=16))
    k.add(JET, moved(cylinder(0.021, 0.028, sides=24), (-0.72, 0.06, h + 0.74)), hw.pipe(hw.hanging([(-0.05, 0.42, h + 1.02), (-0.24, 0.33, h + 0.93), (-0.52, 0.17, h + 0.82), (-0.735, 0.045, h + 0.70), (-0.735, 0.045, h + 0.05)], 8), 0.0035, sides=8))
    shade = [(0, 0.105), (0.050, 0.104), (0.126, 0.028), (0.1275, 0), (0.130, 0), (0.1285, 0.031), (0.055, 0.112), (0.034, 0.124), (0.034, 0.165), (0, 0.170)]
    k.add(_coat("5d6d66", 0.35), moved(lathe(shade[3:], 48), (-0.05, 0.42, h + 0.85))), k.add(FRIDGE, moved(lathe(shade[:4], 48), (-0.05, 0.42, h + 0.85)))
    k.add(JET, moved(cylinder(0.017, 0.018, sides=20), (-0.05, 0.42, h + 0.937))), k.add(paint("f4f8ff", glow=7.0), moved(ellipsoid((0.030, 0.030, 0.034), rings=12, sides=24), (-0.05, 0.42, h + 0.888)))
    k.glow((-0.05, 0.42, h + 0.888), 0.034, (0.86, 0.96, 1.0), 38000)
    k.solid(-0.74, -0.70, 0.04, 0.08, h, h + 0.80)
    return k.piece("thaw table", w, d, cut=2.0)


# ---------------------------------------------------------------- the garage


def _loop(wheels, count: int) -> np.ndarray:
    """A belt around wheels, seen from the side: (x, z, radius) of each, and so many steps of the same length, counter-clockwise."""
    c, a = np.asarray(wheels, dtype=float), np.linspace(0, math.tau, 1441)
    u = np.column_stack([np.cos(a), np.sin(a)])
    at = np.argmax(u @ c[:, :2].T + c[:, 2], axis=1)
    p = c[at, :2] + c[at, 2:] * u
    far = np.append(0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)))
    return np.column_stack([np.interp(np.linspace(0, far[-1], count + 1), far, q) for q in p.T])


def _track(k: Kit, wheels, strips, cleat: Mesh, count: int, colour=ZINC, thick=0.012) -> None:
    """Belts of rubber between these places across, and so many cleats: one is given as it is below, with the belt at z = 0."""
    line, along = _loop(wheels, 160), _loop(wheels, 2 * count)
    k.add(RUBBER, *(hw.sheet([np.column_stack([line[:, 0], np.full(161, y), line[:, 1]]) for y in strip], thick) for strip in strips))
    for i in range(count):
        way = along[2 * i + 1] - along[(2 * i - 1) % (2 * count)]
        k.add(colour, moved(cleat, (along[2 * i, 0], 0, along[2 * i, 1]), 0, -math.atan2(way[1], way[0])))


def _runner(k: Kit, at, r, s=1, wide=0.075, coat=GREY_COAT) -> None:
    """A wheel with a tyre that rolls inside a track; its better side looks along y or against it."""
    tyre = [(0.64, -0.75), (0.70, -0.92), (0.87, -1.0), (0.97, -0.88), (1.0, -0.6), (1.0, 0.6), (0.97, 0.88), (0.955, 0.90), (0.94, 0.93), (0.87, 1.0), (0.80, 0.99), (0.79, 0.96), (0.70, 0.92), (0.64, 0.75), (0.64, -0.75)]
    rim = [(0.655, -0.8), (0.655, 0.72), (0.675, 0.84), (0.650, 0.90), (0.595, 0.62), (0.52, 0.10), (0.44, 0.02), (0.30, 0.16), (0.25, 0.18), (0.24, 0.50), (0.21, 0.58), (0.09, 0.60), (0.08, 0.66), (0, 0.66)]
    for line, colour in ((tyre, RUBBER), (rim, coat)):
        k.add(colour, moved(lathe([(a * r, b * wide) for a, b in line], 40), at, 0, 0, -s * math.pi / 2))
    x, y, z = at
    _bolts(k, ZINC, [(x + 0.36 * r * math.cos(a), y + s * 0.10 * wide, z + 0.36 * r * math.sin(a)) for a in np.arange(6) * math.pi / 3], (0, s, 0), 0.010)
    k.add(HOLE, *(moved(cylinder(0.045 * r, 0.0006, sides=16), (x + 0.485 * r * math.cos(a), y + s * 0.075 * wide, z + 0.485 * r * math.sin(a)), 0, 0, math.pi / 2) for a in np.arange(6) * math.pi / 3 + 0.5))


def _soft(line, round_by: float) -> np.ndarray:
    """An outline with round corners."""
    p = np.asarray(line, dtype=float)
    mid = (p[0] + p[1]) / 2
    return hw.bent(np.vstack([mid, p[1:], p[:1], mid]), round_by, 5)[:-1]


def _window(k: Kit, coat, outline, hole, place, round_by=0.05, thick=0.012, pane=None) -> None:
    """A panel of sheet metal with a pane in a rubber seal: two outlines that go around the same way, and where a place (a, b) of theirs is."""
    line, rim, found = _soft(hole, round_by), np.asarray(outline, dtype=float), []
    mid = line.mean(axis=0)
    turns = np.unique(np.round(np.concatenate([np.linspace(-math.pi, math.pi, 25), *(np.arctan2(*(v - mid).T[::-1]) for v in (rim, line))]), 4))
    u = np.column_stack([np.cos(turns), np.sin(turns)])
    for v in (rim, line):  # how far each outline is from the middle, in all directions
        p, e = v - mid, np.roll(v, -1, axis=0) - v
        down = u[:, :1] * e[:, 1] - u[:, 1:] * e[:, 0]
        down = np.where(np.abs(down) < 1e-12, 1e-12, down)
        far, on = (p[:, 0] * e[:, 1] - p[:, 1] * e[:, 0]) / down, (p[:, 0] * u[:, 1:] - p[:, 1] * u[:, :1]) / down
        far = np.where((far > 0) & (on > -1e-3) & (on < 1.001), far, np.inf).min(axis=1)
        found.append([place(*(mid + f * w)) for f, w in zip(far, u)])
    k.add(coat, hw.sheet(found, thick)), k.add(RUBBER, hw.pipe([place(*p) for p in line], 0.009, sides=10, closed=True))
    k.add(pane or paint("9fabad", rough=0.03, clear=0.80), hw.sheet([[place(*(mid + f * (p - mid))) for p in (*line, line[0])] for f in (0.002, 1.0)], 0.004))


MIRROR, RIBBED = paint("c9cccc", rough=0.14, metal=1.0), paint("e9eeee", rough=0.02, clear=0.90)


def _round_lamp(k: Kit, at, out, r, lit=0.0, shell=JET) -> None:
    """A round lamp whose ribbed glass stands there and looks along `out`. When it is lit its mirror is bright around the bulb."""
    bowl = [(0, -0.82), (0.34, -0.82), (0.40, -0.79), (0.44, -0.70), (0.70, -0.46), (0.90, -0.22), (0.97, -0.10), (1.08, -0.09), (1.11, -0.06), (1.11, 0.05), (1.06, 0.075), (0.97, 0.06), (0.95, -0.02)]
    k.add(shell, hw.put(lathe([(a * r, b * r) for a, b in bowl], 36), at, out))
    dish = [(0.95, -0.02), (0.82, -0.20), (0.66, -0.33), (0.48, -0.43), (0.30, -0.49), (0, -0.52)]
    for i, (a, b) in enumerate(zip(dish, dish[1:])):
        k.add(paint("ffdfae", glow=lit * (0.05, 0.12, 0.30, 0.65, 1.0)[i]) if lit and i else MIRROR, hw.put(lathe([(a[0] * r, a[1] * r), (b[0] * r, b[1] * r)], 36), at, out))
    k.add(paint("fff0d0", glow=8.0) if lit else paint("d8d4c8", rough=0.1), hw.put(ellipsoid((0.14 * r, 0.14 * r, 0.20 * r), (0, 0, -0.32 * r), 8, 14), at, out))
    k.add(GLASS, hw.put(lathe([(0, -0.002), (0.955 * r, -0.002), (0.955 * r, 0.0), (0, 0.0)], 36), at, out))
    if r > 0.08:
        k.add(RIBBED, *(hw.put(hw.pipe([(-e, y, -0.0092), (e, y, -0.0092)], 0.0070, sides=12), at, out) for y in np.arange(-5, 6) * 0.0141 for e in [math.sqrt((0.93 * r) ** 2 - y * y)]))


def snowcat() -> Piece:
    """It carries six people over the ice and pushes the snow aside. Centred, with its nose along x."""
    k = Kit()
    coat, pale, tread, yellow = _coat("73402a", 0.5), real("Wallpaper001A", "a5a192", rough=0.45, lay="grain"), real("DiamondPlate009", "6d7172", rough=0.45, metal=0.5), real("used_metal_yellow", "806027", rough=0.5, wide=1.3, lay="grain")
    wheels = [(-1.42, 0.47, 0.22), *((x, 0.285, 0.235) for x in (-1.02, -0.50, 0.02, 0.54, 1.02)), (1.40, 0.44, 0.20)]
    cleat = upright([(-0.030, 0), (-0.030, -0.005), (-0.009, -0.010), (-0.006, -0.040), (0.006, -0.040), (0.009, -0.010), (0.030, -0.005), (0.030, 0)], 0.208)
    teeth = upright([((0.212, 0.212, 0.172, 0.172)[i % 4] * math.cos(i * math.tau / 72), (0.212, 0.212, 0.172, 0.172)[i % 4] * math.sin(i * math.tau / 72)) for i in range(72)], 0.012)
    k.slab(CAST, -1.60, 1.50, -0.57, 0.57, 0.36, 0.84, 0.02)
    for s in (1, -1):
        y = s * 0.83
        _track(k, wheels, [(s * (0.625 + 0.108 * i), s * (0.710 + 0.108 * i)) for i in range(4)], moved(cleat, (0, y, 0)), 60)
        k.slab(CAST, -1.42, 1.38, *sorted((s * 0.57, s * 0.64)), 0.34, 0.50)
        for x, z, r in wheels[1:]:
            _runner(k, (x, s * 0.90, z), r - 0.007, s, coat=pale), k.rod(CAST, [(x + 0.17, s * 0.62, 0.44), (x, s * 0.84, z)], 0.030, 12)
        k.add(CAST, *(moved(teeth, (-1.42, s * v, 0.47)) for v in (0.80, 0.965)), moved(lathe([(0.10, -0.24), (0.10, 0.10), (0.12, 0.104), (0.12, 0.124), (0.06, 0.13), (0.05, 0.16), (0, 0.16)], 32), (-1.42, s * 0.85, 0.47), 0, 0, -s * math.pi / 2))
        _bolts(k, ZINC, [(-1.42 + 0.10 * math.cos(a), s * 0.976, 0.47 + 0.10 * math.sin(a)) for a in np.arange(8) * math.pi / 4], (0, s, 0), 0.009)
        # Tread plates over the tracks, on which one climbs in, with old snow on them
        k.add(tread, hw.folded([(s * 0.57, 0.835), (s * 1.045, 0.835), (s * 1.045, 0.785)], -1.70, 1.56, 0.004)), k.add(tread, moved(block((0.12, 0.235, 0.002)), (1.655, s * 0.808, 0.775), 0, 0.53))
        k.add(FROST, _rime((-1.68, s * 0.83 - 0.21, 0.8375), (3.20, 0, 0), (0, 0.42, 0), 0.022, 0.10, 40 + s, 0.035, 0.34), _rime((-1.60, s * 0.605 - 0.03, 0.502), (2.9, 0, 0), (0, 0.06, 0), 0.02, 0.4, 44 + s, 0.03))
    # Behind: an open bed with what one needs out there
    k.slab(tread, -1.71, -0.215, -0.955, 0.955, 0.86, 0.915), k.slab(CAST, -1.60, -0.22, -0.55, 0.55, 0.80, 0.86)
    board = [(0.950, 0.905), (0.978, 0.905), (0.978, 0.985), (0.970, 0.993), (0.970, 1.155), (0.978, 1.163), (0.978, 1.275), (0.940, 1.275), (0.940, 1.255)]  # how the sheet of the boards is folded
    for s in (1, -1):
        k.add(coat, hw.folded([(s * a, b) for a, b in board], -1.70, -0.215, 0.004)), k.add(coat, *(_slab(x - 0.016, x + 0.016, *sorted((s * 0.968, s * 0.982)), 0.92, 1.265, 0.004) for x in (-1.68, -1.20, -0.72, -0.235)))
        for x in (-1.45, -0.95, -0.47):
            k.add(ZINC, _lay(cylinder(0.009, 0.05, sides=14), (x - 0.05, s * 0.985, 0.900), "x"), _slab(x - 0.030, x + 0.030, *sorted((s * 0.978, s * 0.983)), 0.900, 0.975, 0.002))
        k.slab(CAST, -1.712, -1.690, *sorted((s * 0.80, s * 0.94)), 0.70, 0.80, 0.006), k.slab(paint("7a1410", rough=0.12), -1.722, -1.712, *sorted((s * 0.81, s * 0.93)), 0.715, 0.785, 0.004)
        k.add(ZINC, hw.pipe([(-1.722, s * 0.90, 1.21), (-1.735, s * 0.90, 1.21), (-1.735, s * 0.90, 1.11), (-1.722, s * 0.90, 1.11)], 0.007, 0.012, 10))
    k.add(coat, moved(hw.folded([(a - 0.978, b) for a, b in board], -0.945, 0.945, 0.004), (-1.716, 0, 0), math.pi / 2))
    k.slab(CAST, -1.72, -1.58, -0.09, 0.09, 0.50, 0.66, 0.01), k.add(CAST, hw.pipe([(-1.70, 0, 0.56), (-1.755, 0, 0.56), (-1.765, 0, 0.62), (-1.735, 0, 0.65)], 0.016, 0.02, 14))
    _have(k, scan("wooden_crate_01", (0.80, 0.42, 0.36), back=False), (-1.24, -0.46, 0.916), 0.03), _have(k, scan("plastic_crate_02", (0.50, 0.40, 0.25), back=False), (-1.38, 0.42, 0.916), 0.06)
    for i, (x, y) in enumerate(((-0.45, 0.70), (-0.66, 0.71), (-0.87, 0.69))):
        _have(k, _thin(scan("metal_jerrycan_green" if i else "metal_jerrycan", (None, None, 0.45), 90, back=False)), (x, y, 0.916), 0.05 * (i - 1))
    k.add(real("rough_linen", "6a6a55", rough=0.95), _lay(lathe([(0, 0.010), (0.100, 0.004), (0.122, 0.002), (0.130, 0.010), (0.131, 0.05), (0.124, 0.12), (0.131, 0.22), (0.131, 0.44), (0.124, 0.52), (0.130, 0.60), (0.122, 0.636), (0.10, 0.632), (0, 0.630)], 40), (-0.62, -0.90, 1.048), "y"))
    k.add(JET, *(moved(lathe([(0.1262, -0.016), (0.1275, -0.016), (0.1275, 0.016), (0.1262, 0.016)], 40), (-0.62, y, 1.048), 0, 0, math.pi / 2) for y in (-0.78, -0.38)))
    k.add(FROST, _rime((-1.66, -0.93, 0.918), (1.40, 0, 0), (0, 1.86, 0), 0.03, 0.12, 51, 0.04, 0.36))
    # In front: the cabin, of panels with windows in them
    k.slab(CAST, -0.19, 1.02, -0.90, 0.90, 0.86, 0.89), k.slab(CAST, 0.92, 1.03, -0.89, 0.89, 0.89, 1.32)
    tall = math.hypot(0.30, 0.68)
    for s in (1, -1):
        def on_side(a, b, y=s * 0.914):
            return a, y, b

        def on_front(a, b, s=s):
            return 1.036 - 0.30 * b / tall, s * a, 1.30 + 0.68 * b / tall

        _window(k, coat, [(-0.205, 0.86), (0.386, 0.86), (0.386, 1.985), (-0.205, 1.985)], [(-0.125, 1.37), (0.318, 1.37), (0.318, 1.91), (-0.125, 1.91)], on_side)
        _window(k, coat, [(0.394, 0.90), (1.022, 0.90), (1.022, 1.32), (0.732, 1.985), (0.394, 1.985)], [(0.462, 1.37), (0.948, 1.37), (0.712, 1.91), (0.462, 1.91)], on_side)
        _window(k, coat, [(0.004, 0), (0.905, 0), (0.905, tall), (0.004, tall)], [(0.045, 0.055), (0.840, 0.055), (0.825, tall - 0.055), (0.045, tall - 0.055)], on_front)
        k.slab(HOLE, 0.36, 0.42, *sorted((s * 0.895, s * 0.905)), 0.88, 1.98), k.slab(coat, 0.394, 1.022, *sorted((s * 0.905, s * 0.914)), 0.866, 0.893)
        k.add(pale, _slab(-0.204, 0.3855, *sorted((s * 0.9195, s * 0.9208)), 1.06, 1.17), _slab(0.3945, 1.0215, *sorted((s * 0.9195, s * 0.9208)), 1.06, 1.17), _slab(1.032, 1.60, *sorted((s * 0.9145, s * 0.9180)), 1.06, 1.17))
        k.add(INK, moved(_stencil("08", 0.20, (0, 0.9213, 0)), (0.09, 0, 1.115 - 0.10), 0 if s > 0 else math.pi))
        for x0, x1, y, z0, z1 in ((-0.203, 0.385, 0.9204, 0.862, 1.05), (0.395, 1.021, 0.9204, 0.902, 1.05), (1.04, 1.56, 0.9146, 0.912, 1.05), (-1.69, -0.225, 0.9804, 0.907, 0.984)):  # stones and salt have been at its lower edges
            x, z = np.meshgrid(np.arange(x0, x1, 0.011)[::-s], np.arange(z0, z1, 0.011))
            _chips(k, np.stack([x, s * np.interp(x, (1.04, 1.30, 1.56), (y, y - 0.002, y - 0.006)), z], axis=2), RUSTY, 0.62, 0.10, 70 + s, 0.30 - 3.5 * (z - z0))
        k.add(JET, *(_slab(0.386, 0.418, *sorted((s * 0.918, s * 0.934)), z, z + 0.07, 0.006) for z in (1.02, 1.28, 1.84)), _slab(0.86, 0.98, *sorted((s * 0.919, s * 0.924)), 1.20, 1.262, 0.004))
        k.add(BRUSHED, hw.pipe([(0.875, s * 0.922, 1.236), (0.875, s * 0.950, 1.236), (0.965, s * 0.950, 1.236), (0.965, s * 0.922, 1.236)], 0.006, 0.012, 12), hw.pipe([(1.045, s * 0.90, 1.30), (1.045, s * 0.955, 1.32), (0.86, s * 0.955, 1.74), (0.845, s * 0.90, 1.76)], 0.010, 0.025, 14))
        # A mirror, a wiper, and a seat
        k.add(JET, hw.pipe([(1.00, s * 0.91, 1.42), (1.10, s * 1.06, 1.46), (1.10, s * 1.08, 1.50)], 0.009, 0.03, 12), hw.pipe([(1.00, s * 0.91, 1.60), (1.10, s * 1.06, 1.68), (1.10, s * 1.08, 1.70)], 0.009, 0.03, 12), _slab(1.090, 1.118, *sorted((s * 1.00, s * 1.155)), 1.49, 1.75, 0.012))
        k.slab(paint("a9b4b8", rough=0.04, metal=1.0), 1.0888, 1.090, *sorted((s * 1.010, s * 1.145)), 1.502, 1.738)
        k.add(JET, hw.pipe([(1.055, s * 0.42, 1.315), (0.925, s * 0.56, 1.60)], 0.005, sides=8), moved(block((0.004, 0.004, 0.21)), (0.93, s * 0.58, 1.565), 0, -0.415))
        k.slab(real("Leather026", "2a2928", rough=0.55), 0.18, 0.62, *sorted((s * 0.24, s * 0.72)), 1.20, 1.33, 0.05), k.add(real("Leather026", "2a2928", rough=0.55), moved(_slab(-0.05, 0.05, *sorted((s * 0.24, s * 0.72)), 0, 0.50, 0.045), (0.19, 0, 1.31), 0, -0.15)), k.slab(CAST, 0.22, 0.56, *sorted((s * 0.30, s * 0.66)), 0.89, 1.20)
    k.add(coat, _slab(-0.206, 0.76, -0.905, 0.905, 1.972, 1.987)), k.slab(pale, -0.235, 0.775, -0.935, 0.935, 1.986, 2.028, 0.018)
    k.add(JET, moved(ring(0.17, 0.012, sides=40, around=10), (0.80, 0.46, 1.46), 0, -0.55), hw.pipe([(0.80, 0.46, 1.46), (0.93, 0.46, 1.30)], 0.018, sides=12))
    _window(k, coat, [(-0.905, 0.92), (0.905, 0.92), (0.905, 1.975), (-0.905, 1.975)], [(-0.55, 1.42), (0.55, 1.42), (0.55, 1.88), (-0.55, 1.88)], lambda a, b: (-0.200, a, b))
    # Its nose, over the engine
    def boxed(x, w, top, r=0.05, low=0.86):
        return [(x, a, b) for a, b in _soft([(-w, low), (w, low), (w, top), (-w, top)], r)]

    k.add(coat, hw.swept([boxed(1.030, 0.914, 1.298), boxed(1.30, 0.912, 1.262), boxed(1.56, 0.908, 1.222), boxed(1.625, 0.900, 1.206), boxed(1.655, 0.884, 1.186, 0.06), boxed(1.668, 0.858, 1.160, 0.06, 0.87)]))
    slope = math.atan2(0.036, 0.27)
    k.add(coat, moved(block((0.245, 0.56, 0.005)), (1.31, 0, 1.2655), 0, slope)), k.add(JET, *(moved(_slab(0.215, 0.285, y - 0.022, y + 0.022, 0.004, 0.018, 0.005), (1.31, 0, 1.2655), 0, slope) for y in (-0.46, 0.46)))
    for y in (-0.30, 0.30):
        k.add(HOLE, *(moved(_slab(x, x + 0.010, y - 0.16, y + 0.16, 0.005, 0.0056), (1.31, 0, 1.2655), 0, slope) for x in np.arange(-0.15, 0.12, 0.032)))
        k.add(coat, *(moved(block((0.011, 0.162, 0.0012)), (1.31 + (x - 0.004) * math.cos(slope), y, 1.2655 + 0.0105 - (x - 0.004) * math.sin(slope)), 0, slope - 0.35) for x in np.arange(-0.15, 0.12, 0.032)))
    face = Kit()  # what is on its front, here as if that looked along y
    face.slab(JET, -0.44, 0.44, 0, 0.014, 0.90, 1.12, 0.006), face.add(HOLE, field(-0.42, 0.42, 0.92, 1.10, 0.0145)), face.add(ZINC, *(moved(block((0.422, 0.0085, 0.0013)), (0, 0.018, z), 0, 0, 0.6) for z in np.arange(0.930, 1.10, 0.021)))
    _bolts(face, ZINC, [(x, 0.014, z) for x in (-0.43, 0.43) for z in (0.91, 1.11)], radius=0.005)
    for x in (-0.655, 0.655):
        _round_lamp(face, (x, 0.054, 1.015), (0, 1, 0), 0.084, 3.0, ZINC), face.add(coat, moved(_vessel([(0.106, 0.002), (0.106, 0.046), (0.102, 0.056), (0.096, 0.058)], 0.004, 40), (x, 0, 1.015), 0, 0, -math.pi / 2)), face.slab(paint("a85c12", rough=0.12), x - 0.045, x + 0.045, 0.0, 0.022, 0.880, 0.912, 0.006)
    _have(k, [Part(*p) for p in face.parts], (1.668, 0, 0), -math.pi / 2)
    # On its roof: lamps, a beacon, snow. Behind: the exhaust, in a guard
    k.add(CAST, hw.pipe([(0.66, -0.80, 2.03), (0.66, -0.80, 2.075), (0.66, 0.80, 2.075), (0.66, 0.80, 2.03)], 0.014, 0.03, 14))
    for y in (-0.62, -0.21, 0.21, 0.62):
        _round_lamp(k, (0.735, y, 2.125), (1, 0, -0.08), 0.066, 0.0), k.slab(CAST, 0.642, 0.679, y - 0.018, y + 0.018, 2.056, 2.095, 0.003), k.slab(ZINC, 0.6675, 0.6705, y - 0.014, y + 0.014, 2.08, 2.139, 0.001)
        strap = hw.bent([(0.733, y - 0.079), (0.672, y - 0.079), (0.672, y + 0.079), (0.733, y + 0.079)], 0.016, 4)
        k.add(ZINC, hw.sheet([[(a, b, z) for a, b in strap] for z in (2.117, 2.136)], 0.003)), _bolts(k, ZINC, [(0.6675, y, 2.127)], (-1, 0, 0), 0.008)
        for s in (1, -1):
            _bolts(k, ZINC, [(0.724, y + s * 0.0805, 2.1265)], (0, s, 0), 0.008), k.drum(ZINC, (0.724, y + s * 0.074, 2.1265), 0.005, 0.007, "y", 12)
        k.add(JET, hw.pipe(hw.hanging([(0.686, y + 0.012, 2.110), (0.655, y + 0.030, 2.116), (0.640, y + 0.062, 2.098), (0.652, y + 0.100, 2.088)], 8), 0.0035, sides=8))
    # The beacon: a bulb with a mirror that turns around it, under ribbed glass
    on, line, a = (0.10, 0.60, 2.028), hw.bent([(0, 0.033), (0.055, 0.033), (0.055, 0.098), (0.036, 0.128), (0, 0.132)], (0.003, 0.034, 0.020), 6), np.linspace(0, math.tau, 145)
    far = line[:, :1] * (1 + 0.028 * np.cos(24 * a) * np.clip((0.108 - line[:, 1:]) / 0.02, 0, 1))
    k.add(paint("f07a1c", rough=0.04, clear=0.62), moved(net(np.stack([far * np.cos(a), far * np.sin(a), np.repeat(line[:, 1:], len(a), axis=1)], axis=2)), on))
    k.add(JET, moved(lathe([(0.075, 0), (0.075, 0.02), (0.066, 0.03), (0, 0.03)], 32), on)), k.add(BRUSHED, moved(lathe([(0.063, 0.028), (0.063, 0.038), (0.058, 0.040), (0.056, 0.036)], 40), on))
    k.add(paint("ffc37a", glow=9.0), moved(ellipsoid((0.009, 0.009, 0.019), (0, 0, 0.076), 8, 14), on)), k.add(MIRROR, moved(hw.cover([(0.034, 0.042), (0.025, 0.076), (0.034, 0.110)], 130, 290, 0.001), on))
    k.add(FROST, _rime((-0.22, -0.92, 2.0275), (0.84, 0, 0), (0, 1.84, 0), 0.040, 0.12, 21, 0.03, 0.40))
    k.add(RUST, hw.pipe([(-0.285, -0.80, 0.90), (-0.285, -0.80, 2.10), (-0.36, -0.80, 2.19)], 0.032, 0.05, 28)), k.add(ZINC, moved(hw.cover([(0.056, 1.20), (0.056, 1.92)], 95, 325, 0.0015), (-0.285, -0.80, 0)), *(moved(lathe([(0.057, z), (0.059, z), (0.059, z + 0.02), (0.057, z + 0.02)], 32), (-0.285, -0.80, 0)) for z in (1.26, 1.84)))
    k.add(HOLE, *(moved(_band(0.0572, z, z + 0.05, a, a + 14), (-0.285, -0.80, 0)) for z in np.arange(1.32, 1.80, 0.075) for a in range(110, 310, 28)))
    # The blade: a bent sheet, stiff behind, with an edge that is bolted on
    line = hw.hanging([(2.03, 0.92), (1.915, 0.68), (1.890, 0.40), (1.985, 0.15), (2.13, 0.035)], 6)
    k.add(yellow, hw.sheet([[(x, y, z) for x, z in line] for y in np.linspace(-1.15, 1.15, 5)], 0.008), hw.pipe([(2.025, -1.155, 0.918), (2.025, 1.155, 0.918)], 0.017, sides=20))
    front = _denser([[(x, y, z) for y in (-1.15, 1.15)] for x, z in line[::-1]], 0.011)
    front -= 0.0046 * forms.normals_of(front)
    scraped = humps(front.reshape(-1, 3) * (1, 0.30, 1), 0.13, 62, 5).reshape(front.shape[:2]) - 0.80 + 1.9 * np.exp((0.035 - front[..., 2]) / 0.105)
    _have(k, [q for q in shaded(net(front), patchy(scraped.ravel(), 0.5), (HOLE, WORN)) if q.colour is WORN])
    back = np.column_stack([np.full(len(line), 1.835) + 0.10 * np.linspace(0, 1, len(line)) ** 3, line[:, 1]])
    k.add(yellow, *(hw.sheet([[(x, y, z) for x, z in rows] for rows in (line, back)], 0.010) for y in (-1.15, -0.78, -0.50, 0.0, 0.50, 0.78, 1.15)), _slab(1.80, 1.89, -1.12, 1.12, 0.40, 0.50, 0.008), _slab(1.83, 1.90, -1.12, 1.12, 0.66, 0.72, 0.008))
    k.add(WORN, hw.sheet([[(x + 0.009, y, z + 0.004) for x, z in line[-7:]] for y in (-1.155, 1.155)], 0.012)), _bolts(k, ZINC, [(line[-5][0] + 0.013, y, line[-5][1] + 0.008) for y in np.arange(-1.05, 1.06, 0.21)], (0.72, 0, 0.69), 0.013)
    k.add(FROST, _rime((1.985, -1.10, 0.925), (0, 2.2, 0), (-0.09, 0, -0.10), 0.03, 0.25, 61, 0.03))
    for y in (-0.50, 0.50):
        k.slab(CAST, 1.40, 1.86, y - 0.045, y + 0.045, 0.40, 0.50, 0.006), k.add(ZINC, _lay(cylinder(0.022, 0.065, sides=20), (1.845, y - 0.065, 0.45), "y"))
        k.add(CAST, hw.pipe([(1.52, y, 0.76), (1.70, y, 0.715)], 0.034, sides=24)), k.add(paint("c4c9cb", rough=0.12, metal=1.0), hw.pipe([(1.70, y, 0.715), (1.84, y, 0.68)], 0.017, sides=20))
        k.add(JET, hw.pipe(hw.hanging([(1.56, y + 0.03, 0.79), (1.60, y + 0.05, 0.86), (1.55, y + 0.12, 0.80), (1.48, y + 0.13, 0.70)], 8), 0.009, sides=12))
    k.solid(-1.72, 1.68, -1.04, 1.04, 0, 0.86)
    k.solid(-1.72, 1.68, -0.98, 0.98, 0.86, 1.30)
    k.solid(-0.20, 0.96, -0.92, 0.92, 1.30, 2.02)
    k.solid(1.68, 2.16, -1.16, 1.16, 0.02, 0.92)
    k.glow((2.42, 0.0, 1.20), 0.07, WARM_LIGHT, 32000)
    k.glow((0.10, 0.60, 2.28), 0.05, AMBER_LIGHT, 26000)
    return k.piece("snow cat", 4.0, 2.1, cut=2.3)


def snowmobile(colour=_coat("33485b", 0.36, wide=1.2, coat=0.25)) -> Piece:
    """Centred, with its nose along x."""
    k = Kit()
    wheels = [(-0.90, 0.185, 0.145), (-0.58, 0.097, 0.065), (-0.28, 0.097, 0.065), (0.02, 0.115, 0.080), (0.22, 0.240, 0.095)]
    lug = join(*(block((0.006, wide, 0.011), (0, y, -0.012)) for y, wide in ((-0.135, 0.045), (0.0, 0.070), (0.135, 0.045))), *(block((0.014, 0.012, 0.007), (0, y, -0.008)) for y in (-0.085, 0.085)))
    _track(k, wheels, [(-0.188, 0.188)], lug, 46, RUBBER, 0.008)
    for s in (1, -1):
        for x, z, r in wheels:
            _runner(k, (x, s * 0.125, z), r - 0.006, s, 0.012, CAST)
        k.slab(ZINC, -0.80, 0.02, *sorted((s * 0.085, s * 0.098)), 0.045, 0.105, 0.004), k.slab(PVC, -0.80, 0.03, *sorted((s * 0.080, s * 0.103)), 0.036, 0.046, 0.003)
        k.add(CAST, hw.pipe([(-0.62, s * 0.150, 0.10), (-0.44, s * 0.150, 0.31)], 0.011, sides=14), hw.pipe([(-0.22, s * 0.150, 0.10), (-0.02, s * 0.150, 0.31)], 0.011, sides=14))
        k.add(BRUSHED, hw.folded([(s * 0.212, 0.425), (s * 0.212, 0.292), (s * 0.268, 0.292), (s * 0.268, 0.310)], -0.92, 0.12, 0.0022)), k.add(FROST, _rime((-0.90, s * 0.240 - 0.026, 0.2935), (1.0, 0, 0), (0, 0.052, 0), 0.012, 0.35, 90 + s, 0.02, 0.22))
    k.slab(BRUSHED, -1.03, 0.30, -0.2125, 0.2125, 0.4235, 0.426), k.slab(BRUSHED, -1.030, -1.027, -0.2125, 0.2125, 0.330, 0.425)

    def lofted(rows, r, steps=5) -> Mesh:  # a hollow body: where along x, half as wide below and above, and how low and high
        return hw.swept([[(x, a, b) for a, b in _soft([(-w, low), (w, low), (u, top), (-u, top)], r)] for x, w, u, low, top in hw.hanging(rows, steps)])

    # The seat of black vinyl with its seams
    vinyl, seat = real("Leather026", "222223", rough=0.5), [(-1.02, 0.125, 0.105, 0.44, 0.585), (-0.98, 0.150, 0.125, 0.43, 0.635), (-0.82, 0.168, 0.135, 0.426, 0.662), (-0.50, 0.170, 0.135, 0.426, 0.640), (-0.24, 0.165, 0.128, 0.426, 0.655), (-0.06, 0.150, 0.115, 0.426, 0.695), (0.03, 0.135, 0.100, 0.426, 0.700)]
    k.add(vinyl, lofted(seat, 0.040))
    smooth = hw.hanging(seat, 5)
    k.add(JET, *(hw.pipe([(x, s * (u + 0.012), top - 0.010) for x, w, u, low, top in smooth], 0.0035, sides=8) for s in (1, -1)), hw.sheet([[(x + 0.0, y, z) for y, z in ((-0.171, 0.45), (-0.140, 0.652), (0.140, 0.652), (0.171, 0.45))] for x in (-0.44, -0.41)], 0.004))
    # The hood: where along x, half as wide at its foot, at its edge and on top, and how high these three are
    rows = hw.hanging([(0.06, 0.232, 0.240, 0.165, 0.365, 0.600, 0.775), (0.20, 0.240, 0.249, 0.185, 0.350, 0.592, 0.790), (0.40, 0.243, 0.252, 0.195, 0.335, 0.566, 0.752), (0.58, 0.240, 0.249, 0.190, 0.322, 0.528, 0.684), (0.74, 0.226, 0.236, 0.174, 0.315, 0.484, 0.606), (0.86, 0.200, 0.210, 0.148, 0.315, 0.446, 0.532), (0.94, 0.166, 0.176, 0.118, 0.320, 0.414, 0.470), (0.985, 0.122, 0.132, 0.082, 0.334, 0.388, 0.424)], 6)
    hood = []
    for x, foot, edge, flat_top, low, mid, top in rows:
        half = hw.bent([(0, top), (flat_top, top), (edge, mid), (foot, low), (0, low)], (0.045, 0.014, 0.012), 4)
        half = np.vstack([np.linspace((0, top), half[1], 5)[:-1], half[1:]])
        half[:, 1] += 0.014 * (1 - (half[:, 0] / edge) ** 2) * (half[:, 1] - low) / (top - low)
        hood.append([(x, a, b) for a, b in (*half[::-1], *(half[1:-1] * (-1, 1)))])
    hood = np.array(hood)
    k.add(colour, hw.swept(hood)), k.add(JET, hw.swept([[(x, 0.97 * y, z) for _, y, z in hood[0]] for x in (0.046, 0.063)]), lofted([(x - 0.004, foot + 0.001, foot + 0.004, low - 0.075 * min(1, 2.2 * foot / 0.25 - 0.6), low + 0.022) for x, foot, edge, _, low, _, _ in rows[::6]], 0.012))

    def along(s, i, out=0.0):
        """A line over the hood from behind to its nose. i: 0 in the middle of its top, 8 to 9 over its flank, 13 to 14 down its side."""
        return (1 - i % 1) * hood[:, 19 - s * int(i)] + (i % 1) * hood[:, 19 - s * (int(i) + 1)] + (0, 0.8 * s * out, 0.6 * out)

    skin = _denser(hood[:, 4:35], 0.009)
    out = skin - np.stack([skin[..., 0], 0 * skin[..., 0], 0.10 + np.interp(skin[..., 0], rows[:, 0], rows[:, 4])], axis=2)
    crease, nose = np.exp(-(((skin[..., 2] - np.interp(skin[..., 0], rows[:, 0], rows[:, 5])) / 0.010) ** 2)), np.exp((skin[..., 0] - 0.985) / 0.07)
    _chips(k, skin + 0.0009 * out / np.linalg.norm(out, axis=2, keepdims=True), real("Wallpaper002C", "7f827f", rough=0.6), 0.95, 0.025, 81, 0.42 * crease + 0.42 * nose)
    k.add(HOLE, hw.pipe(hood[33, 5:34], 0.0024, sides=8))
    for s in (1, -1):
        k.add(HOLE, hw.pipe(along(s, 13.10)[2:-1], 0.0024, sides=8), hw.pipe([along(s, i)[9] for i in (13.10, 13.98)], 0.0024, sides=8))
        for i, j, what in ((8.40, 8.60, real("Wallpaper001A", "a19d90", rough=0.45)), (8.66, 8.73, real("Wallpaper001A", "7c3527", rough=0.45))):
            k.add(what, net(np.stack([along(s, j, 0.0007), along(s, i, 0.0007)])[:, 1:33][:, ::-s]))
        # A grille in its side, a strap of rubber that holds it down, and slits on top
        foot, head = (along(s, i, 0.0009)[14:24] for i in (13.82, 13.30))
        k.add(HOLE, net(np.stack([foot, head])[:, ::-s])), k.add(JET, hw.pipe([*foot, *head[::-1]], 0.0045, sides=8, closed=True))
        k.add(JET, *(hw.sheet([[p, p + (0.012, s * 0.006, 0)] for p in (np.array([np.interp(q, np.arange(10), v) for v in line.T]) for line in (foot, head))], 0.0014) for q in np.linspace(0.3, 8.7, 15)))
        for i in (11, 29):
            at = along(s, 13.22)[i]
            k.add(RUBBER, hw.sheet([[at + (a * w, s * b, -c) for a in (-1, 1)] for w, b, c in ((0.011, 0.004, 0), (0.010, 0.007, 0.030), (0.008, 0.007, 0.055), (0.008, 0.004, 0.6 * (at[2] - 0.32) + 0.05))], 0.004)), k.add(ZINC, hw.put(hw.screw(0.0065, 0.004), at + (0, s * 0.006, -0.008), (0, s, 0)), moved(block((0.014, 0.004, 0.006)), at + (0, s * 0.006, -0.055)))
        for x in np.arange(0.51, 0.63, 0.024):
            z = np.interp(x, rows[:, 0], rows[:, 6]) + 0.0092
            k.add(HOLE, moved(_slab(-0.005, 0.005, -0.028, 0.028, 0.0002, 0.0010), (x, s * 0.152, z), 0, 0.38)), k.add(colour, moved(block((0.009, 0.030, 0.0011)), (x - 0.002, s * 0.152, z + 0.0045), 0, 0.10))
        x, z = np.asarray(_stencil("PB-02", 0.052, (0, 0, 0))[0])[:, ::2].T
        there = [np.interp(0.20 + s * x, rows[:, 0], v) for v in rows.T]
        k.add(real("Wallpaper001A", "a19d90", rough=0.45), (np.column_stack([0.20 + s * x, s * (there[2] + (there[1] - there[2]) * (there[5] - 0.430 - z) / (there[5] - there[4]) + 0.0009), 0.430 + z]), _stencil("PB-02", 0.052, (0, 0, 0))[1]))
    # Its lamp, in a hump of the hood behind ribbed glass; the nose with a grille and a bar before it
    k.add(colour, hw.swept([[(x, a, b) for a, b in _soft([(-w, low), (w, low), (w - 0.008, top), (-w + 0.008, top)], (0.012, 0.022, 0.022, 0.012))] for x, w, low, top in hw.hanging([(0.40, 0.112, 0.660, 0.748), (0.50, 0.113, 0.620, 0.752), (0.62, 0.113, 0.560, 0.732), (0.74, 0.111, 0.520, 0.704), (0.822, 0.108, 0.500, 0.684)], 5)]))
    k.slab(JET, 0.815, 0.832, -0.103, 0.103, 0.560, 0.678, 0.008), k.add(JET, hw.pipe([(0.843, y, z) for y, z in ((-0.095, 0.573), (0.095, 0.573), (0.095, 0.665), (-0.095, 0.665))], 0.0105, 0.012, 10, closed=True))
    a, b = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(-1, 1, 11))
    k.add(MIRROR, net(np.dstack([0.8335 + 0.010 * np.maximum(a * a, b * b), 0.088 * a, 0.619 + 0.040 * b]))), k.add(paint("cfcabb", rough=0.12), ellipsoid((0.005, 0.011, 0.011), (0.836, 0, 0.619), 8, 14))
    k.add(RIBBED, *(hw.pipe([(0.8465, y, 0.580), (0.8465, y, 0.658)], 0.0066, sides=12) for y in np.arange(-6, 7) * 0.0133)), k.slab(GLASS, 0.8535, 0.8555, -0.090, 0.090, 0.578, 0.660)
    k.slab(JET, 0.982, 0.990, -0.092, 0.092, 0.340, 0.386, 0.006), k.add(HOLE, *(moved(field(-0.082, 0.082, z, z + 0.005, 0.0), (0.9905, 0, 0), -math.pi / 2) for z in np.arange(0.346, 0.380, 0.009)))
    k.add(ZINC, hw.pipe([(0.84, -0.219, 0.352), (0.955, -0.200, 0.348), (1.006, -0.125, 0.346), (1.006, 0.125, 0.346), (0.955, 0.200, 0.348), (0.84, 0.219, 0.352)], 0.0095, 0.05, 14), *(_slab(0.986, 1.004, s * 0.070 - 0.012, s * 0.070 + 0.012, 0.341, 0.351, 0.002) for s in (1, -1)))
    # The windscreen, in a rim of rubber and held by screws
    pane = np.array([[(0.425 - 0.235 * v - 0.13 * a * a, 0.215 * a * (1 - 0.14 * v), 0.748 + 0.262 * v - 0.055 * (1 - v) * a * a) for a in np.linspace(-1, 1, 17)] for v in np.linspace(0, 1, 9)])
    k.add(paint("8e9da1", rough=0.06, clear=0.78), hw.sheet(pane, 0.0035)), k.add(JET, hw.pipe([*pane[:-1, 0], *pane[-1], *pane[-2::-1, -1]], 0.0042, sides=8))
    k.add(JET, *(hw.put(hw.screw(0.0070, 0.004), pane[1 + (abs(j - 8) > 5), j] + (0.003, 0, 0.002), (0.75, 0.5 * (j - 8) / 8, 0.6)) for j in (1, 4, 8, 12, 15)))
    for s in (1, -1):
        # Skis of steel on springs, each with its keel and a loop to pull it by
        y, way = s * 0.44, [(0.19, 0.034), (0.30, 0.014), (0.60, 0.012), (0.92, 0.012), (1.06, 0.022), (1.17, 0.052), (1.26, 0.105), (1.315, 0.165)]
        k.add(real("PaintedMetal004", "583029", rough=0.5), hw.sheet([[(x - e * z_, y + b * (1 if x < 1.2 else 1 - 2.2 * (x - 1.2)), z + e) for b, e in ((-0.066, 0.020), (-0.062, 0.002), (0.0, 0.0), (0.062, 0.002), (0.066, 0.020))] for (x, z), z_ in zip(hw.hanging(way, 5), np.linspace(0, 0.6, 36))], 0.003))
        k.add(ZINC, hw.pipe([(0.32, y, 0.008), (1.02, y, 0.010)], 0.0065, sides=10), hw.pipe(hw.hanging([(1.265, y - 0.035, 0.120), (1.215, y - 0.030, 0.185), (1.200, y, 0.200), (1.215, y + 0.030, 0.185), (1.265, y + 0.035, 0.120)], 5), 0.006, sides=12))
        for i, half in enumerate((0.27, 0.20, 0.13)):
            k.add(CAST, hw.sheet([[(0.66 + half * a, y + e, 0.108 - 0.012 * i - 0.075 * (half / 0.27) ** 2 * a * a) for a in np.linspace(-1, 1, 13)] for e in (-0.021, 0.021)], 0.005))
        k.add(CAST, _slab(0.625, 0.695, y - 0.026, y + 0.026, 0.080, 0.118, 0.004), hw.pipe([(0.66, y, 0.11), (0.625, y, 0.36)], 0.015, sides=18), hw.pipe([(0.640, y, 0.24), (0.42, s * 0.23, 0.345)], 0.012, sides=14), hw.pipe([(0.645, y, 0.20), (0.76, s * 0.21, 0.330)], 0.012, sides=14))
        k.add(ZINC, hw.pipe([(0.628, y, 0.345), (0.58, s * 0.20, 0.37)], 0.008, sides=12)), k.add(JET, hw.pipe([(0.655, s * 0.415, 0.175), (0.60, s * 0.27, 0.40)], 0.016, sides=18))
        turn = np.linspace(0, 7 * math.tau, 85)
        way, up = np.array([(0.655, s * 0.415, 0.175), (0.60, s * 0.27, 0.40)]), np.array([0.05, s * 0.84, 0.54])
        k.add(real("Plastic010", "a08428", rough=0.4), hw.pipe(way[0] + np.linspace(0.12, 0.88, 85)[:, None] * (way[1] - way[0]) + 0.026 * (np.cos(turn)[:, None] * np.array([1.0, 0, 0.1]) + np.sin(turn)[:, None] * up), 0.0038, sides=8))
        # What one holds
        k.add(RUBBER, hw.pipe([(0.145, s * 0.150, 0.928), (0.095, s * 0.262, 0.918)], 0.0165, sides=18)), k.add(CAST, hw.pipe([(0.185, s * 0.120, 0.925), (0.165, s * 0.185, 0.915), (0.140, s * 0.245, 0.905)], 0.005, 0.02, 10))
        k.add(JET, hw.pipe(hw.hanging([(0.175, s * 0.115, 0.92), (0.24, s * 0.105, 0.90), (0.265, s * 0.06, 0.82), (0.235, s * 0.04, 0.745)], 7), 0.004, sides=8))
    k.add(CAST, hw.pipe([(0.095, -0.262, 0.918), (0.165, -0.105, 0.932), (0.185, -0.05, 0.905), (0.185, 0.05, 0.905), (0.165, 0.105, 0.932), (0.095, 0.262, 0.918)], 0.0105, 0.03, 14), hw.pipe([(0.235, 0, 0.73), (0.185, 0, 0.90)], 0.017, sides=16)), k.slab(JET, 0.155, 0.215, -0.045, 0.045, 0.895, 0.935, 0.012)
    k.slab(JET, -0.02, 0.10, -0.10, 0.10, 0.728, 0.772, 0.010), _dial_on(k, (0.045, -0.045, 0.772), 0.032), _dial_on(k, (0.045, 0.045, 0.772), 0.032)
    # Behind: a rail to hold on to, a lamp, and a flap against the snow
    k.add(ZINC, hw.pipe([(-0.90, -0.158, 0.600), (-1.02, -0.158, 0.700), (-1.125, -0.145, 0.735), (-1.125, 0.145, 0.735), (-1.02, 0.158, 0.700), (-0.90, 0.158, 0.600)], 0.0095, 0.03, 14))
    k.slab(JET, -1.055, -1.015, -0.085, 0.085, 0.475, 0.545, 0.008), k.slab(paint("7a1410", rough=0.12), -1.061, -1.055, -0.075, 0.075, 0.485, 0.535, 0.002)
    k.add(RUBBER, hw.sheet([[(-1.032 - 0.10 * v**1.6, y, 0.415 - 0.29 * v) for y in (-0.195, 0.195)] for v in np.linspace(0, 1, 7)], 0.005))
    k.solid(-1.16, 0.98, -0.24, 0.24, 0, 0.70)
    k.solid(0.18, 1.32, -0.50, 0.50, 0, 0.20)
    k.solid(0.08, 0.40, -0.24, 0.24, 0.70, 1.00)
    return k.piece("snowmobile", 2.5, 1.0, cut=1.3)


def _coil(r, wire, turns, seed=0, at=(0, 0, 0)) -> Mesh:
    """A cable or a hose, coiled up by hand and lying there."""
    rng, n = np.random.default_rng([5, seed]), 22 * turns
    a, slow = np.arange(n + 1) * math.tau / 22, np.arange(turns + 2)
    far, high = (np.interp(a / math.tau, slow, rng.uniform(-1, 1, len(slow))) for _ in range(2))
    p = np.column_stack([(r + 1.4 * wire * far) * np.cos(a), (0.97 * r + 1.4 * wire * far) * np.sin(a), wire * (1 + np.maximum(0.9 * a / math.tau + 0.5 * high, 0))])
    return hw.pipe(p + at, wire, sides=8)


def _spanner(long: float, thick=0.007) -> Mesh:
    """Hanging by its ring at 0, flat against a wall: a ring, a shaft, and jaws at its lower end."""
    r = 0.075 * long
    jaws = moved(hw.cover([(0.62 * r, 0), (1.45 * r, 0)], -90 + 38, 270 - 38, thick), (0, 0, -long + 0.6 * r), 0, 0, -math.pi / 2)
    shaft = upright([(-0.42 * r, -long + 1.7 * r), (0.42 * r, -long + 1.7 * r), (0.55 * r, -1.0 * r), (-0.55 * r, -1.0 * r)], 0.42 * thick)
    return join(moved(hw.cover([(0.72 * r, 0), (1.25 * r, 0)], 0, 360, thick), (0, 0, 0), 0, 0, -math.pi / 2), jaws, shaft)


def _pliers(k: Kit, at, long, colour) -> None:
    """They hang with their mouth up."""
    x, y, z = at
    for s in (1, -1):
        way = hw.hanging([(s * 0.06 * long, 0, 0), (-s * 0.06 * long, 0, -0.10 * long), (-s * 0.17 * long, 0, -0.35 * long), (-s * 0.12 * long, 0, -0.68 * long)], 5) + (x, y, z)
        k.add(real("Plastic010", colour, rough=0.5), hw.pipe(way[4:], 0.0062, sides=10)), k.add(CAST, hw.pipe(way[:6], 0.0050, sides=8), moved(upright([(0.004, 0), (0.075 * long, 0.02 * long), (0.055 * long, 0.18 * long), (0.004, 0.27 * long)], 0.0045), (x, y, z), 0 if s > 0 else math.pi))
    k.add(BRUSHED, _lay(lathe([(0.0085, -0.007), (0.0085, 0.007), (0.006, 0.009), (0, 0.009)], 20), (x, y, z - 0.012)))


def _bin(k: Kit, x0, x1, y0, y1, z0, z1, colour, seed=0) -> None:
    """A box of plastic for small parts, whose front is low, and what is in it."""
    skin, t, rng = real("Plastic010", colour, rough=0.45, lay="grain"), 0.0025, np.random.default_rng([6, seed])
    high, low, deep = z1 - z0, 0.42 * (z1 - z0), y1 - y0
    side = [(0, 0), (0.88 * deep, 0), (deep, low), (0.72 * deep, 0.94 * high), (0, 0.94 * high)]
    k.add(skin, *(moved(upright(side, t / 2), (x, y0, z0), math.pi / 2) for x in (x0 + t / 2, x1 - t / 2)))
    k.slab(skin, x0, x1, y0, y0 + t, z0, z1), k.slab(skin, x0, x1, y0, y0 + 0.88 * deep, z0, z0 + t), k.add(skin, sheet((x1, y0 + 0.88 * deep, z0), (x0, y0 + 0.88 * deep, z0), (x0, y1, z0 + low), (x1, y1, z0 + low)), sheet((x0, y0 + 0.88 * deep - t, z0), (x1, y0 + 0.88 * deep - t, z0), (x1, y1 - t, z0 + low), (x0, y1 - t, z0 + low)))
    k.add(skin, hw.pipe([(x0, y1, z0 + low), (x1, y1, z0 + low)], 0.0032, sides=8), *(hw.pipe([(x, y1, z0 + low), (x, y0 + 0.72 * deep, z0 + 0.94 * high), (x, y0, z0 + 0.94 * high)], 0.0028, 0.01, 8) for x in (x0 + 0.002, x1 - 0.002)))
    _note(k, (x0 + x1) / 2, z0 + 0.12 * low, y0 + 0.955 * deep, 0.5 * (x1 - x0), 0.5 * low, seed + 60)
    wide = (x1 - x0) / 2 - 0.006
    k.add((ZINC, BRASS, CAST)[rng.integers(3)], *(moved(cylinder(size, long, sides=6), (rng.uniform(x0 + 0.2 * wide, x1 - 0.2 * wide), y0 + rng.uniform(0.12, 0.80) * deep, z0 + low * rng.uniform(0.45, 0.85)), rng.uniform(0, 6), rng.uniform(0.9, 1.6)) for size, long in zip(rng.uniform(0.0035, 0.007, 26), rng.uniform(0.004, 0.014, 26))))


def tool_bench() -> Piece:
    """Every tool has its shadow on the wall."""
    k, w, d, h = Kit(), 2.30, 0.72, 0.88
    top, red = real("old_wood_floor", "6f5a3f", rough=0.62, wide=1.3, lay="grain"), _coat("542c28", 0.42)
    for i in range(3):
        k.slab(top, -w / 2, w / 2, 0.2395 * i, 0.2395 * i + (0.2375 if i < 2 else 0.236), h - 0.055, h)
    k.slab(CAST, -w / 2, w / 2, d - 0.005, d, h - 0.062, h - 0.0005, 0.0015), k.slab(CAST, -w / 2 + 0.02, w / 2 - 0.02, 0.02, d - 0.06, h - 0.075, h - 0.055), _bolts(k, ZINC, [(x, d, h - 0.03) for x in np.arange(-1.05, 1.06, 0.35)], radius=0.006)
    for x0, x1 in ((-w / 2 + 0.05, -0.35), (0.55, w / 2 - 0.05)):
        k.slab(red, x0, x1, 0.01, d - 0.062, 0.05, h - 0.062), k.slab(JET, x0 + 0.03, x1 - 0.03, 0.04, d - 0.11, 0, 0.05)
        for z, high in ((0.060, 0.215), (0.282, 0.150), (0.439, 0.150), (0.596, 0.105), (0.708, 0.100)):
            k.slab(red, x0 + 0.004, x1 - 0.004, d - 0.062, d - 0.044, z, z + high)
            k.add(BRUSHED, hw.folded([(d - 0.0435, z + high - 0.004), (d - 0.020, z + high - 0.004), (d - 0.018, z + high - 0.012), (d - 0.024, z + high - 0.020)], x0 + 0.03, x1 - 0.03, 0.0018)), _note(k, x1 - 0.13, z + 0.030, d - 0.0436, 0.085, 0.030, int(1000 * z))
        k.add(BRUSHED, _lay(hw.screw(0.009, 0.004, 20), (x0 + 0.05, d - 0.044, 0.752)))
    k.slab(ZINC, -0.35, 0.55, 0.05, d - 0.10, 0.165, 0.168), k.slab(ZINC, -0.35, 0.55, d - 0.102, d - 0.10, 0.140, 0.168), k.slab(ZINC, -0.35, 0.55, 0.05, 0.052, 0.140, 0.168)
    _have(k, _thin(scan("metal_toolbox")), (-0.12, 0.24, 0.168), 0.08), _have(k, scan("plastic_crate_02", (0.34, 0.27, 0.17)), (0.30, 0.20, 0.168), -0.05), _have(k, scan("oil_tin"), (0.37, 0.30, 0.19), 0.4)
    k.add(real("Rope003", "4c4636", rough=0.95), _coil(0.10, 0.011, 5, 4, (0.25, 0.33, 0.20)))
    k.solid(-w / 2, w / 2, 0, d, h - 0.06, h)
    k.solid(-w / 2 + 0.05, -0.35, 0.0, d - 0.04, 0, h - 0.06)
    k.solid(0.55, w / 2 - 0.05, 0.0, d - 0.04, 0, h - 0.06)
    k.solid(-0.35, 0.55, 0.05, d - 0.10, 0.0, 0.48)
    # The wall of tools: three sheets of steel with holes for hooks, and what is missing shows as a black shape
    y, dark = 0.024, real("Wallpaper002C", "2a2d2e", rough=0.7)
    for i in range(3):
        k.slab(real("Wallpaper001A", "9aa096", rough=0.5, lay="grain"), -w / 2 + w / 3 * i + 0.001, -w / 2 + w / 3 * (i + 1) - 0.001, 0, y, h + 0.10, 2.00)
    k.add(HOLE, *(field(x - 0.0035, x + 0.0035, z - 0.0035, z + 0.0035, y + 0.0004) for x in np.arange(-1.12, 1.13, 0.04) for z in np.arange(h + 0.14, 1.99, 0.04)))
    for i, x in enumerate((-1.04, -0.97, -0.905, -0.845, -0.79, -0.74)):
        k.add(dark if i == 3 else BRUSHED, moved(_spanner(0.32 - 0.032 * i, 0.0004 if i == 3 else 0.007), (x, y + (0.0004 if i == 3 else 0.012), 1.90))), k.add(ZINC, hw.pipe([(x, y, 1.90), (x, y + 0.030, 1.895), (x, y + 0.034, 1.905)], 0.002, sides=6))
    hammer = scan("sledgehammer_01", (None, None, 0.34), back=False)
    for x, turn in ((-0.62, 0.0), (-0.48, 0.05)):
        _have(k, hammer, (x, y + 0.028, 1.52), 0, turn), k.add(ZINC, *(hw.pipe([(x + e, y, 1.775), (x + e, y + 0.05, 1.770), (x + e, y + 0.055, 1.782)], 0.0025, sides=6) for e in (-0.022, 0.022)))
    _have(k, scan("handsaw_wood", (0.60, None, None), 90, back=False), (-0.04, y + 0.022, 1.70)), _have(k, scan("crowbar_01", (None, None, 0.50), back=False), (0.40, y + 0.045, 1.46))
    _have(k, scan("vintage_hand_drill", (None, None, 0.36), back=False), (0.18, y + 0.050, 1.30))
    k.slab(ZINC, 0.52, 0.90, y, y + 0.045, 1.800, 1.803), k.slab(ZINC, 0.52, 0.90, y + 0.043, y + 0.045, 1.780, 1.803)
    for i, x in enumerate((0.555, 0.615, 0.675, 0.735, 0.795, 0.850)):
        size = 1.0 - 0.08 * i
        k.add(real("Plastic010", ("6b2e26", "876b2b", "2c4256")[i % 3], rough=0.35, coat=0.3), moved(lathe([(0, 0), (0.007, 0.0), (0.008, 0.008), (0.013, 0.020), (0.015, 0.045), (0.0135, 0.080), (0.010, 0.095), (0, 0.098)], 10), (x, y + 0.024, 1.804)))
        k.add(BRUSHED, cylinder(0.0033, 0.065 * size, (x, y + 0.024, 1.806 - 0.065 * size), 10))
    _pliers(k, (0.60, y + 0.012, 1.62), 0.18, "5f2c26"), _pliers(k, (0.72, y + 0.012, 1.63), 0.20, "2c4256")
    k.add(JET, moved(_coil(0.105, 0.0065, 6, 7), (1.00, y + 0.035, 1.62), 0, 0, -math.pi / 2)), k.add(real("Plastic010", "7a4726", rough=0.5), moved(_coil(0.085, 0.0045, 7, 8), (0.86, y + 0.030, 1.40), 0, 0, -math.pi / 2))
    k.add(ZINC, *(hw.pipe([(x, y, z), (x, y + 0.07, z - 0.002), (x, y + 0.075, z + 0.02)], 0.004, sides=8) for x, z in ((1.00, 1.70), (0.86, 1.465))))
    k.slab(ZINC, -1.08, -0.30, y, y + 0.006, 1.315, 1.345)
    for i in range(6):
        _bin(k, -1.075 + 0.130 * i, -0.955 + 0.130 * i, y + 0.006, 0.137, 1.215, 1.325, ("31475b", "31475b", "5f2d27", "31475b", "7f6a33", "5f2d27")[i], i)
    k.add(dark, _stencil("TOOLS", 0.055, (0.62, y + 0.0006, 1.30)))
    # On the bench, at its back, what belongs to no one. A vice at its end
    _have(k, scan("can_rusted"), (-1.02, 0.16, h), 0.5), _have(k, _thin(scan("small_oil_can_01", (None, None, 0.19)), 0.004), (0.17, 0.15, h), 2.6), _have(k, scan("oil_tin"), (-0.42, 0.16, h), -0.2)
    k.add(top, *(moved(cylinder(0.004, 0.09, sides=8), (-1.02 + dx, 0.22 + dy, h + 0.12), 0, 4 * dx, 4 * dy) for dx, dy in ((0.02, 0.01), (-0.02, 0.02), (0.0, -0.02))))
    _have(k, scan("bench_vice_01", (None, 0.35, None), tint="3d5468"), (0.93, 0.42, h - 0.077))
    k.solid(0.83, 1.03, 0.38, 0.78, h, h + 0.18)
    k.solid(-w / 2, w / 2, 0, 0.14, h, 2.00)
    # A lamp with one tube in a trough of white sheet metal
    k.add(LAB, hw.folded([(0.150, 2.055), (0.168, 2.095), (0.232, 2.095), (0.250, 2.055)], -0.62, 0.62, 0.0015)), k.slab(LAB, -0.61, 0.61, 0.180, 0.220, 2.095, 2.135, 0.004)
    k.add(paint("fff3dd", glow=5.0), _lay(cylinder(0.013, 0.565, (0, 0, 0.565), 24), (-0.565, 0.200, 2.066), "x")), k.add(JET, *(_slab(*sorted((s * 0.565, s * 0.595)), 0.183, 0.217, 2.045, 2.095, 0.004) for s in (1, -1)))
    k.add(ZINC, *(hw.pipe([(x, 0.0, 2.12), (x, 0.20, 2.145)], 0.007, sides=12) for x in (-0.45, 0.45)))
    k.glow((0, 0.36, 1.98), 0.05, (1.0, 0.92, 0.78), 30000)
    for x in (-0.72, -0.10, 0.46):
        k.spot(x, d - 0.18, h, "medium")
    return k.piece("tool bench", w, d, cut=2.02)


def fuel_tank() -> Piece:
    k, w, d, r, middle = Kit(), 2.00, 1.10, 0.478, (0, 0.55, 0.92)
    steel, stripe, dirty, red = real("PaintedMetal001", "a19e92", rough=0.5, wide=2.2), _coat("4f2e29", 0.5), real("brushed_concrete", "3b3733", rough=0.3), _coat("5c3327", 0.45)

    def around(line, sides=72) -> Mesh:  # turned around the axis of the tank, which lies along x
        return moved(lathe(line, sides), middle, 0, math.pi / 2)

    def bead(x) -> list:  # where two sheets are welded together
        return [(r, x - 0.010), (r + 0.0022, x - 0.005), (r + 0.0030, x), (r + 0.0022, x + 0.005), (r, x + 0.010)]

    end = [(r * math.sin(a) ** 0.72, -0.81 - 0.175 * math.cos(a)) for a in np.linspace(0.02, math.pi / 2, 12)]
    k.add(steel, around([(0, -0.985), *end[1:], *bead(-0.80), *bead(-0.40), *bead(0.40), *bead(0.80), *((a, -b) for a, b in end[:0:-1]), (0, 0.985)]))
    k.add(stripe, around([(r + 0.0003, -0.335), (r + 0.0011, -0.335), (r + 0.0011, 0.335), (r + 0.0003, 0.335)]))
    v, f = _stencil("FUEL", 0.17, (0, 0, 0), rows=5, step=0.08)
    a = v[:, 2] / r + math.radians(6)
    k.add(LAB, (np.column_stack([v[:, 0], middle[1] + (r + 0.0018) * np.cos(a), middle[2] + (r + 0.0018) * np.sin(a)]), f))
    # Two saddles on a sledge of steel beams, with a tray for what drips
    for x in (-0.62, 0.62):
        k.add(CAST, moved(hw.cover([(r + 0.005, x - 0.075), (r + 0.005, x + 0.075)], -62, 62, 0.008), middle, 0, math.pi / 2), *(_slab(x + e - 0.005, x + e + 0.005, 0.125, 0.975, 0.10, 0.690) for e in (-0.055, 0.055)))
        k.add(ZINC, around([(r + 0.0005, x - 0.028), (r + 0.0035, x - 0.028), (r + 0.0035, x + 0.028), (r + 0.0005, x + 0.028)]))
        k.slab(CAST, x - 0.07, x + 0.07, 1.020, 1.036, 0.80, 0.86, 0.003), _bolts(k, ZINC, [(x + e, 1.036, 0.83) for e in (-0.045, 0.045)], radius=0.011)
    for y in (0.09, 1.01):
        channel = [(y + s * 0.03, z) for s, z in ((1, 0.006), (-1, 0.006), (-1, 0.094), (1, 0.094))]
        k.add(CAST, hw.folded(channel if y > 0.5 else [(2 * y - a, b) for a, b in channel], -1.0, 1.0, 0.007))
    k.add(CAST, *(_slab(x - 0.03, x + 0.03, 0.10, 1.00, 0.03, 0.10) for x in (-0.96, -0.62, 0.62, 0.96)))
    k.slab(ZINC, -0.90, 0.90, 0.13, 0.97, 0.030, 0.033), k.add(dirty, moved(patch(0.34, 0.15, 9, 0.0012, 60), (-0.22, 0.62, 0.033)), moved(patch(0.10, 0.06, 4, 0.0012, 40), (0.35, 0.70, 0.033)))
    # On its back: a manhole, a pipe to let air in, and a gauge
    k.add(CAST, moved(lathe([(0.145, 1.375), (0.145, 1.425), (0.172, 1.427), (0.172, 1.443), (0.170, 1.445), (0.172, 1.447), (0.172, 1.461), (0.166, 1.464), (0, 1.464)], 48), (0.30, 0.55, 0))), _bolts(k, ZINC, [(0.30 + 0.157 * math.cos(a), 0.55 + 0.157 * math.sin(a), 1.464) for a in np.arange(12) * math.pi / 6], (0, 0, 1), 0.009)
    k.add(ZINC, hw.pipe([(-0.20, 0.55, 1.38), (-0.20, 0.55, 1.50), (-0.20, 0.63, 1.50), (-0.20, 0.63, 1.46)], 0.016, 0.03, 18), moved(lathe([(0.034, 1.392), (0.034, 1.404), (0.024, 1.410), (0.016, 1.43)], 28), (-0.20, 0.55, 0)))
    k.add(BRASS, moved(lathe([(0.030, 1.385), (0.030, 1.42), (0.022, 1.425), (0.022, 1.445)], 24), (0.68, 0.55, 0))), k.add(JET, moved(lathe([(0.048, 1.445), (0.050, 1.450), (0.050, 1.478), (0.044, 1.484), (0, 1.484)], 36), (0.68, 0.55, 0)))
    # The pump, with a counter and a hose with its nozzle
    k.slab(red, -0.985, -0.725, 0.80, 1.022, 0.10, 0.745, 0.012), k.slab(red, -0.978, -0.732, 1.022, 1.030, 0.125, 0.43), k.slab(JET, -0.968, -0.742, 1.022, 1.032, 0.47, 0.715, 0.008)
    k.slab(SHEET, -0.930, -0.780, 1.032, 1.0325, 0.625, 0.690), k.add(INK, *(field(-0.916 + 0.034 * i, -0.892 + 0.034 * i, 0.636, 0.680, 1.0328) for i in range(4))), k.add(LAB, *(_stencil(t, 0.026, (-0.904 + 0.034 * (3 - i), 1.0331, 0.645)) for i, t in enumerate("0208")))
    _dial(k, -0.855, 0.552, 1.032, 0.048, -1.4), _note(k, -0.855, 0.30, 1.0303, 0.13, 0.085, 81), _bolts(k, ZINC, [(x, 1.030, z) for x in (-0.965, -0.745) for z in (0.14, 0.415)], radius=0.005)
    k.add(ZINC, hw.pipe([(-0.80, 0.86, 0.73), (-0.80, 0.86, 0.86), (-0.62, 0.70, 0.86), (-0.62, 0.70, 0.52)], 0.017, 0.05, 18)), _wheel(k, (-0.70, 0.79, 0.90), 0.042, RED), k.add(BRASS, moved(cylinder(0.011, 0.025, sides=12), (-0.70, 0.79, 0.88)), moved(ellipsoid((0.030, 0.026, 0.026), rings=8, sides=16), (-0.70, 0.79, 0.855)))
    k.add(JET, hw.pipe(hw.hanging([(-0.90, 0.95, 0.74), (-0.90, 0.97, 0.80), (-0.965, 1.03, 0.76), (-0.985, 1.052, 0.50), (-0.93, 1.055, 0.22), (-0.82, 1.055, 0.17), (-0.735, 1.050, 0.27), (-0.712, 1.030, 0.48)], 9), 0.0125, sides=18))
    k.add(CAST, hw.pipe([(-0.712, 1.030, 0.47), (-0.712, 1.030, 0.62), (-0.735, 1.045, 0.68)], 0.015, 0.03, 16), hw.pipe([(-0.712, 1.042, 0.50), (-0.700, 1.062, 0.53), (-0.705, 1.058, 0.61)], 0.004, 0.01, 8)), k.add(BRUSHED, hw.pipe([(-0.735, 1.045, 0.67), (-0.765, 1.055, 0.705), (-0.795, 1.045, 0.66)], 0.0095, 0.03, 16))
    k.solid(-w / 2, w / 2, 0.05, 1.04, 0, 1.36)
    return k.piece("fuel tank", w, d, cut=1.5)


def parts_shelf(seed=0) -> Piece:
    """Boxes, bins, hoses and tins on steel shelves, all of them opened at some time."""
    k, w, d, h = Kit(), 1.80, 0.52, 1.92
    rng, own = np.random.default_rng(seed), np.random.default_rng([seed, 1])
    post, beam, deck = _coat("33424f", 0.45), _coat("6c432b", 0.48), real("plywood", "7b684b", rough=0.75, wide=0.9)
    for x in (-w / 2 + 0.025, w / 2 - 0.025):
        for y in (0.025, d - 0.025):  # a post is a folded sheet, open to the inside of the shelf, with slots for hooks
            s, t = math.copysign(1, x), 1 if y > d / 2 else -1
            k.slab(post, x - 0.025, x + 0.025, *sorted((y + t * 0.025, y + t * 0.0225)), 0.004, h), k.slab(post, *sorted((x + s * 0.025, x + s * 0.0225)), y - 0.025, y + 0.025, 0.004, h), k.slab(post, *sorted((x - s * 0.025, x - s * 0.0225)), y - 0.025, y + 0.025, 0.004, h)
            k.slab(ZINC, x - 0.036, x + 0.036, y - 0.030, y + 0.030, 0, 0.004)
            if t > 0:
                k.add(HOLE, *(field(x + e - 0.004, x + e + 0.004, z, z + 0.020, y + 0.0254) for e in (-0.012, 0.012) for z in np.arange(0.06, h - 0.04, 0.050)))
            k.solid(x - 0.025, x + 0.025, y - 0.025, y + 0.025, 0, h)
        k.add(ZINC, *(hw.pipe([(x, 0.05, a), (x, d - 0.05, b)], 0.005, sides=8) for a, b in ((0.14, 0.52), (0.98, 0.60), (1.06, 1.44), (1.88, 1.52))))
    levels = (0.10, 0.56, 1.02, 1.48)
    for z in levels:
        for y, t in ((0.0, 1), (d, -1)):
            k.add(beam, hw.folded([(y + t * 0.030, z - 0.050), (y + t * 0.001, z - 0.050), (y + t * 0.001, z - 0.0005), (y + t * 0.012, z - 0.0005)], -w / 2 + 0.05, w / 2 - 0.05, 0.002))
            k.add(beam, *(_slab(*sorted((s * (w / 2 - 0.052), s * (w / 2 - 0.049))), *sorted((y, y + t * 0.045)), z - 0.075, z + 0.012) for s in (1, -1)))
        k.slab(deck, -w / 2 + 0.052, w / 2 - 0.052, 0.013, d - 0.013, z - 0.018, z)
        k.solid(-w / 2, w / 2, 0, d, z - 0.05, z - 0.02), k.solid(-w / 2, w / 2, 0, d, z - 0.02, z)
        x = -w / 2 + 0.08
        while x < w / 2 - 0.22:
            kind = rng.integers(4)
            if kind == 0:
                wide, high = rng.uniform(0.26, 0.40), rng.uniform(0.18, 0.32)
                wide = min(wide, w / 2 - 0.06 - x)
                kind = rng.integers(3)
                if own.random() < 0.42:
                    name, turn, tint = (("cardboard_box_01", 0, "7c6343"), ("industrial_pastic_container", 180, "4c565b"), ("plastic_crate_03", 90, "5c4038"))[kind]
                    _have(k, _thin(scan(name, (wide, d - 0.11, high), turn, back=False, tint=tint), 0.007), (x + wide / 2, d / 2 + 0.005, z))
                else:
                    (_carton, _chest, _planks)[kind](k, x, x + wide, 0.06, d - 0.05, z, z + high, own.integers(999))
                k.solid(x, x + wide, 0.06, d - 0.05, z, z + high)
            elif kind == 1:
                wide, high = 0.20, 0.15
                for row in range(2):
                    zz = z + row * (high + 0.01)
                    _bin(k, x, x + wide, 0.08, d - 0.04, zz, zz + high, ("31475b", "7f6a33", "5f2d27")[rng.integers(3)], own.integers(999))
                k.solid(x, x + wide, 0.08, d - 0.04, z, z + 2 * high + 0.01)
            elif kind == 2:
                wide, first = 0.32, own.integers(3)
                for i in range(2):
                    k.add((JET, real("Plastic010", "5e2a20", rough=0.55), real("Plastic010", "8a6a26", rough=0.5))[(first + i) % 3], _coil(0.118 - 0.012 * i, 0.0115 - 0.003 * i, 7 + i, own.integers(999), (x + 0.16, 0.26, z + 0.092 * i)))
                k.solid(x + 0.02, x + 0.30, 0.12, 0.40, z, z + 0.19)
            else:
                wide = 0.24
                colours = [("522d29", "6c6245", None)[rng.integers(3)] for _ in range(2)]
                _on_shelf(k, x + 0.12, 0.30, z, colours, own)
                k.solid(x, x + wide, 0.24, 0.36, z, z + 0.20)
            x += wide + rng.uniform(0.03, 0.10)
    return k.piece("parts", w, d, cut=2.0)


def _on_shelf(k: Kit, x, y, z, colours, rng) -> None:
    """What takes a hand's width of a shelf: two tins, and what else drips or burns."""
    kind = rng.integers(7)
    if kind < 2:
        for dx, colour in zip((-0.060, 0.058), colours):
            r = rng.uniform(0.046, 0.057)
            _tin(k, x + dx, y + rng.uniform(-0.01, 0.01), z, r, 0.20 if dx < 0 else rng.uniform(0.13, 0.19), colour, rng.integers(999))
    elif kind == 2:
        _have(k, _thin(scan("small_oil_can_01", (0.235, None, None), back=False), 0.004), (x, y, z), rng.uniform(-0.2, 0.2))
    elif kind == 3:
        _have(k, _thin(scan("oil_tin", (None, None, 0.205), back=False), 0.004), (x - 0.055, y, z), rng.uniform(-0.3, 0.3)), _tin(k, x + 0.060, y, z, 0.050, 0.15, colours[1], rng.integers(999))
    elif kind == 4:
        _have(k, _thin(scan("can_rusted", (0.108, None, None), back=False), 0.004), (x - 0.060, y, z), rng.uniform(0, 6)), _tin(k, x + 0.058, y, z, 0.055, 0.20, colours[1], rng.integers(999))
    else:
        name, turn, high = (("brass_blowtorch", 90, 0.20), ("ammo_box", -90, 0.18))[kind - 5]
        _have(k, _thin(scan(name, (0.235, None, high), turn, back=False), 0.004), (x, y, z), rng.uniform(-0.15, 0.15))


def _carton(k: Kit, x0, x1, y0, y1, z0, z1, seed=0) -> None:
    """A box of cardboard: its flaps, a strip of tape, and a label."""
    rng, middle, tape = np.random.default_rng([8, seed]), (y0 + y1) / 2, paint("8d6c40", rough=0.22)
    k.slab(BOARD, x0 + 0.001, x1 - 0.001, y0, y1, z0, z1 - 0.004)
    if rng.random() < 0.6:  # shut
        k.slab(BOARD, x0, x1, y0, middle - 0.001, z1 - 0.004, z1), k.slab(BOARD, x0, x1, middle + 0.001, y1, z1 - 0.004, z1)
        k.slab(tape, x0 - 0.0006, x1 + 0.0006, middle - 0.025, middle + 0.025, z1, z1 + 0.0004)
    else:
        lift = rng.uniform(0.15, 0.5)
        k.slab(HOLE, x0 + 0.01, x1 - 0.01, y0 + 0.01, y1 - 0.01, z1 - 0.004, z1 - 0.003)
        k.add(BOARD, moved(_slab(x0, x1, 0, middle - y0, 0, 0.004), (0, y0, z1 - 0.004), 0, 0, lift), moved(_slab(x0, x1, y0 - middle, 0, 0, 0.004), (0, y1, z1 - 0.004), 0, 0, -0.6 * lift))
    _note(k, (x0 + x1) / 2 + rng.uniform(-0.05, 0.05), z0 + 0.22 * (z1 - z0), y1 + 0.0004, 0.11, 0.075, seed)
    k.add(INK, _stencil(("PARTS", "FILTERS", "SEALS", "BOLTS")[rng.integers(4)], 0.022, ((x0 + x1) / 2, y1 + 0.0006, z1 - 0.05)))


def _chest(k: Kit, x0, x1, y0, y1, z0, z1, seed=0) -> None:
    """A box of painted steel with a lid, two clasps and a handle."""
    coat, lid = _coat(("4a5550", "6d6f69")[seed % 2], 0.42), z1 - 0.055
    k.slab(coat, x0 + 0.003, x1 - 0.003, y0 + 0.003, y1 - 0.004, z0, lid - 0.001), k.slab(coat, x0, x1, y0, y1 - 0.001, lid, z1, 0.004)
    for x in (x0 + 0.22 * (x1 - x0), x1 - 0.22 * (x1 - x0)):
        k.add(ZINC, _slab(x - 0.014, x + 0.014, y1 - 0.004, y1 + 0.001, lid - 0.040, lid - 0.006, 0.001), hw.pipe([(x - 0.010, y1 + 0.001, lid - 0.012), (x - 0.010, y1 + 0.006, lid + 0.014), (x + 0.010, y1 + 0.006, lid + 0.014), (x + 0.010, y1 + 0.001, lid - 0.012)], 0.0018, 0.004, 8), _slab(x - 0.012, x + 0.012, y1 - 0.001, y1 + 0.003, lid + 0.008, lid + 0.024, 0.001))
    middle = (x0 + x1) / 2
    k.add(ZINC, *(_slab(middle + s * 0.045 - 0.008, middle + s * 0.045 + 0.008, y1 - 0.004, y1 + 0.004, lid - 0.075, lid - 0.050, 0.001) for s in (1, -1))), k.add(ZINC, hw.pipe([(middle - 0.045, y1 + 0.006, lid - 0.062), (middle - 0.045, y1 + 0.010, lid - 0.105), (middle + 0.045, y1 + 0.010, lid - 0.105), (middle + 0.045, y1 + 0.006, lid - 0.062)], 0.0035, 0.012, 10))
    _note(k, middle, z0 + 0.02, y1 - 0.0034, 0.09, 0.045, seed)


def _planks(k: Kit, x0, x1, y0, y1, z0, z1, seed=0) -> None:
    """A small crate of boards."""
    wood, rng = real("old_wood_floor", "75654d", rough=0.75, lay="grain", wide=1.2), np.random.default_rng([9, seed])
    n = max(2, round((z1 - z0) / 0.09))
    high = (z1 - z0) / n
    k.slab(HOLE, x0 + 0.022, x1 - 0.022, y0 + 0.016, y1 - 0.016, z0 + 0.01, z1 - 0.030)
    for i in range(n):
        a, b = z0 + high * i + 0.002, z0 + high * (i + 1) - 0.003
        k.slab(wood, x0, x1, y1 - 0.012, y1, a, b), k.slab(wood, x0, x1, y0, y0 + 0.012, a, b), k.slab(wood, x0, x0 + 0.012, y0 + 0.012, y1 - 0.012, a, b), k.slab(wood, x1 - 0.012, x1, y0 + 0.012, y1 - 0.012, a, b)
        _bolts(k, CAST, [(x, y1, (a + b) / 2 + rng.uniform(-0.01, 0.01)) for x in (x0 + 0.02, x1 - 0.02)], radius=0.003)
    k.add(CAST, *(moved(cylinder(size, long, sides=8), (rng.uniform(x0 + 0.05, x1 - 0.05), rng.uniform(y0 + 0.06, y1 - 0.06), z1 - 0.030 + size), rng.uniform(0, 6), math.pi / 2) for size, long in zip(rng.uniform(0.008, 0.020, 8), rng.uniform(0.03, 0.07, 8))))


def _tin(k: Kit, x, y, z, r, high, colour=None, seed=0) -> None:
    """For paint or oil: a can with a label, or of bare metal."""
    high -= 0.006 * (seed % 5)
    body = [(0, 0.003), (0.93 * r, 0.003), (0.95 * r, 0), (r, 0), (r, 0.006), (0.975 * r, 0.009), (0.975 * r, high - 0.010), (r, high - 0.007), (r, high), (0.93 * r, high), (0.91 * r, high - 0.007), (0.70 * r, high - 0.007), (0.68 * r, high - 0.002), (0, high - 0.002)]
    k.add(ZINC, moved(lathe(body, 36), (x, y, z)))
    if colour:
        turn = 50 + seed % 50
        k.add(real("Wallpaper001C", colour, rough=0.55, lay="grain"), moved(_band(0.978 * r, 0.14 * high, 0.86 * high, 0, 360), (x, y, z)))
        k.add(SHEET, moved(_band(0.982 * r, 0.40 * high, 0.68 * high, turn, turn + 66), (x, y, z)), moved(_band(0.982 * r, 0.76 * high, 0.79 * high, 0, 360), (x, y, z)))
        k.add(INK, *(moved(_band(0.986 * r, a * high, b * high, turn + 6, turn + long), (x, y, z)) for a, b, long in ((0.59, 0.64, 48), (0.52, 0.54, 58), (0.47, 0.49, 40), (0.42, 0.44, 54))))
    else:
        drip, rng = real("Plastic010", ("7d2f22", "b5aa8e", "35506b", "4d5b45")[seed % 4], rough=0.35), np.random.default_rng([4, seed])
        k.add(real("rust_coarse_01", "5d4130"), moved(_band(0.978 * r, 0.05 * high, 0.24 * high, 20, 200), (x, y, z)))
        k.add(drip, moved(ring(0.955 * r, 0.075 * r, (0, 0, high - 0.001), 36, 8), (x, y, z)), *(moved(_band(0.984 * r, high * (1 - long), high - 0.006, a, a + wide), (x, y, z)) for a, wide, long in zip(rng.uniform(0, 360, 7), rng.uniform(10, 34, 7), rng.uniform(0.08, 0.62, 7))))
    k.add(ZINC, hw.pipe(hw.hanging([(x - r, y, z + 0.86 * high), (x - 0.75 * r, y + 0.78 * r, z + 0.70 * high), (x, y + 1.06 * r, z + 0.62 * high), (x + 0.75 * r, y + 0.78 * r, z + 0.70 * high), (x + r, y, z + 0.86 * high)], 6), 0.0014, sides=6))


def tyres(count=4) -> Piece:
    k = Kit()
    for i in range(count):
        tyre = [Part(moved(p.mesh, (0, 0, 0), 0, 0, math.pi / 2), p.colour) for p in scan("old_tyre", (0.80, 0.212, 0.80), back=False)]
        low = min(np.asarray(p.mesh[0])[:, 2].min() for p in tyre)
        side = np.mean([(np.asarray(p.mesh[0])[:, 1].min() + np.asarray(p.mesh[0])[:, 1].max()) / 2 for p in tyre])
        turn = 1.7 * i
        _have(k, tyre, (0.012 * (-1) ** i + side * math.sin(turn), 0.43 - side * math.cos(turn), 0.215 * i - low), turn)
    k.solid(-0.37, 0.37, 0.06, 0.80, 0, 0.215 * count)
    return k.piece("tyres", 0.84, 0.84)


def hoist() -> Piece:
    """An engine hangs on it."""
    k, red, iron, alu = Kit(), _coat("522d28", 0.48), _coat("46534b", 0.5), real("Metal038", "858889", rough=0.58, metal=0.3, lay="grain")

    def strut(a, b, half, colour=red) -> None:  # a square tube from one place to another above the line x = 0
        (_, ya, za), (_, yb, zb) = a, b
        k.add(colour, moved(block((half, math.hypot(yb - ya, zb - za) / 2, half)), (0, (ya + yb) / 2, (za + zb) / 2), 0, 0, math.atan2(zb - za, yb - ya)))

    for s in (1, -1):
        k.slab(red, *sorted((s * 0.415, s * 0.355)), 0.05, 1.35, 0.085, 0.130), k.slab(JET, *sorted((s * 0.4155, s * 0.3545)), 1.345, 1.352, 0.0845, 0.1305)
        for y in (0.12, 1.28):
            _have(k, hw.castor(0.032, 0.086, RUBBER, CAST, ZINC, 0.024, 0.018), (s * 0.385, y, 0), 0.5 * s + y)
        k.solid(s * 0.385 - 0.04, s * 0.385 + 0.04, 0.05, 1.35, 0, 0.13)
        k.add(red, moved(upright([(0.040, 0.138), (0.21, 0.138), (0.040, 0.36)] if s > 0 else [(-0.21, 0.138), (-0.040, 0.138), (-0.040, 0.36)], 0.004), (0, 0.098, 0)))
        _bolts(k, ZINC, [(s * 0.050, y, z) for y, z in ((0.075, 0.115), (0.115, 0.115))], (s, 0, 0), 0.010)
    k.slab(red, -0.40, 0.40, 0.05, 0.14, 0.085, 0.14), k.solid(-0.40, 0.40, 0.05, 0.14, 0.06, 0.14)
    k.slab(red, -0.043, 0.043, 0.055, 0.141, 0.14, 1.55), k.solid(-0.05, 0.05, 0.05, 0.15, 0.13, 1.55)
    strut((0, 0.06, 1.506), (0, 0.98, 1.831), 0.038), strut((0, 0.90, 1.802), (0, 1.15, 1.890), 0.029, ZINC)
    k.add(red, *(_slab(s * 0.044 - 0.003, s * 0.044 + 0.003, 0.045, 0.155, 1.43, 1.60) for s in (1, -1))), _bolts(k, ZINC, [(0.047, 0.098, z) for z in (1.47, 1.53)], (1, 0, 0), 0.012), _bolts(k, ZINC, [(0.039, y, 1.506 + 0.353 * (y - 0.06)) for y in (0.86, 0.94)], (1, 0, 0), 0.009)
    # The jack that lifts it, and its lever
    k.add(CAST, hw.pipe([(0, 0.175, 0.62), (0, 0.375, 1.17)], 0.036, sides=28)), k.add(paint("c4c9cb", rough=0.12, metal=1.0), hw.pipe([(0, 0.375, 1.17), (0, 0.532, 1.60)], 0.016, sides=24)), k.add(ZINC, hw.pipe([(0, 0.366, 1.145), (0, 0.380, 1.183)], 0.040, sides=28))
    k.add(red, *(_slab(s * 0.026 - 0.003, s * 0.026 + 0.003, 0.13, 0.20, 0.58, 0.68) for s in (1, -1)), *(_slab(s * 0.026 - 0.003, s * 0.026 + 0.003, 0.50, 0.565, 1.565, 1.65) for s in (1, -1)))
    k.add(CAST, hw.pipe([(0, 0.20, 0.66), (0.07, 0.24, 0.65), (0.07, 0.25, 0.72)], 0.014, 0.02, 14)), k.add(ZINC, hw.pipe([(0.07, 0.25, 0.70), (0.07, 0.42, 1.10)], 0.0095, sides=14)), k.add(RUBBER, hw.pipe([(0.07, 0.375, 0.995), (0.07, 0.425, 1.112)], 0.014, sides=16))
    _note(k, 0, 1.00, 0.1414, 0.06, 0.10, 91)
    # A hook on a chain, and slings around the engine
    k.add(ZINC, _chain([(0, 1.10, 1.845), (0, 1.09, 1.50)]), _chain([(0, 1.09, 1.42), (0.03, 1.00, 1.32), (0.07, 0.925, 1.165)], 0.028, 0.003), _chain([(0, 1.09, 1.42), (-0.03, 1.16, 1.32), (-0.07, 1.225, 1.165)], 0.028, 0.003))
    k.add(CAST, hw.pipe([(0, 1.09, 1.500), (0, 1.09, 1.470), (0, 1.115, 1.445), (0, 1.110, 1.410), (0, 1.080, 1.402), (0, 1.062, 1.425)], 0.009, 0.02, 12))
    # The engine: its block and sump, the head, and all that is screwed to it
    k.slab(iron, -0.140, 0.140, 0.865, 1.300, 0.765, 1.015, 0.010), k.slab(iron, -0.155, 0.155, 0.862, 1.303, 0.752, 0.772), k.slab(CAST, -0.120, 0.120, 0.880, 1.285, 0.640, 0.752, 0.025), k.slab(CAST, -0.095, 0.095, 1.04, 1.275, 0.604, 0.650, 0.02)
    k.slab(alu, -0.125, 0.125, 0.868, 1.298, 1.018, 1.098, 0.006), k.slab(CAST, -0.128, 0.128, 0.866, 1.300, 1.0145, 1.0185), k.slab(iron, -0.082, 0.082, 0.885, 1.280, 1.100, 1.168, 0.018), k.slab(iron, -0.095, 0.095, 0.876, 1.290, 1.098, 1.108, 0.003)
    k.add(iron, *(_slab(x - 0.004, x + 0.004, 0.985, 1.255, 1.164, 1.174, 0.003) for x in np.linspace(-0.052, 0.052, 5)))
    _bolts(k, ZINC, [(x, y, 1.108) for x in (-0.089, 0.089) for y in (0.90, 1.02, 1.145, 1.265)], (0, 0, 1), 0.006), _bolts(k, ZINC, [(s * 0.148, y, 0.752) for s in (1, -1) for y in np.arange(0.885, 1.30, 0.066)], (0, 0, -1), 0.005)
    k.add(JET, moved(lathe([(0.022, 0), (0.022, 0.018), (0.027, 0.020), (0.027, 0.032), (0.022, 0.036), (0, 0.036)], 20), (0.0, 0.95, 1.168)))
    for s in (1, -1):
        k.add(iron, *(_slab(*sorted((s * 0.138, s * 0.150)), y - 0.007, y + 0.007, 0.775, 1.010, 0.003) for y in (0.88, 0.975, 1.08, 1.185, 1.285)))
        k.add(ZINC, *(moved(lathe([(0.021, 0), (0.021, 0.003), (0.018, 0.004), (0.017, 0.001), (0, 0.001)], 24), (s * 0.140, y, 0.90), 0, s * math.pi / 2) for y in (0.927, 1.028, 1.133, 1.235)))
    oil, rust = real("rust_coarse_01", "3a3026", rough=0.34), real("rust_coarse_01", "694632", rough=0.85)
    for s in (1, -1):  # it has leaked for years
        y, z = np.meshgrid(np.arange(0.868, 1.299, 0.008)[::s], np.arange(0.774, 1.013, 0.008))
        _chips(k, np.stack([s * 0.1405 + 0 * y, y, z], axis=2), oil, 0.42, 0.10, 30 + s, 0.9 * (0.90 - z) / 0.12)
    x, z = np.meshgrid(np.arange(0.113, -0.114, -0.007), np.arange(0.703, 1.088, 0.007))
    _chips(k, np.stack([x, 1.3224 + 0 * x, z], axis=2), oil, 0.80, 0.06, 33, 0.8 * (0.86 - z) / 0.16)
    k.add(rust, hw.pipe([(0.178, 0.89, 1.035), (0.178, 1.27, 1.035)], 0.024, sides=20), *(hw.pipe([(0.120, y, 1.062), (0.150, y, 1.062), (0.176, y, 1.040)], 0.017, 0.02, 16) for y in (0.927, 1.028, 1.133, 1.235)), hw.pipe([(0.178, 1.03, 1.03), (0.185, 1.03, 0.90), (0.175, 0.93, 0.72)], 0.024, 0.06, 20))
    k.add(alu, hw.pipe([(-0.172, 0.89, 1.060), (-0.172, 1.29, 1.060)], 0.026, sides=20), *(hw.pipe([(-0.120, y, 1.060), (-0.165, y, 1.060)], 0.018, sides=16) for y in (0.927, 1.028, 1.133, 1.235)))
    k.add(alu, _lay(lathe([(0, 0), (0.037, 0), (0.037, 0.009), (0.021, 0.009), (0.020, 0.003), (0, 0.003)], 32), (-0.172, 1.288, 1.060))), _bolts(k, ZINC, [(-0.172 + 0.029 * math.cos(a), 1.297, 1.060 + 0.029 * math.sin(a)) for a in (0.5, 2.1, 3.7, 5.3)], radius=0.005)
    k.add(alu, moved(_marked("D-2016", 0.030, thick=0.15), (0.015, 1.3228, 0.875))), k.add(CAST, *(_slab(x - 0.003, x + 0.003, 1.321, 1.3255, 0.895, 1.060, 0.002) for x in (-0.085, -0.062, 0.062)))
    k.slab(alu, -0.190, -0.142, 0.93, 1.13, 0.86, 0.93, 0.008), k.add(ZINC, *(hw.pipe(hw.hanging([(-0.166, 0.95 + 0.052 * i, 0.925), (-0.195, 0.95 + 0.055 * i, 0.985), (-0.150, 0.93 + 0.09 * i, 1.11), (-0.104, 0.927 + 0.103 * i, 1.115), (-0.104, 0.927 + 0.103 * i, 1.09)], 6), 0.0030, sides=8) for i in range(4)))
    k.add(real("Plastic010", "4b5a68", rough=0.4), moved(lathe([(0.030, 0), (0.038, 0.004), (0.038, 0.085), (0.034, 0.092), (0, 0.094)], 28), (-0.142, 1.19, 0.83), 0, -math.pi / 2))
    k.add(alu, _lay(lathe([(0, 0), (0.172, 0), (0.172, 0.010), (0.150, 0.022), (0.150, 0.040), (0, 0.040)], 48), (0, 0.825, 0.84))), k.add(CAST, _lay(lathe([(0, -0.008), (0.128, -0.008), (0.132, -0.004), (0.132, 0.0), (0, 0.0)], 60), (0, 0.825, 0.84))), _bolts(k, ZINC, [(0.161 * math.cos(a), 0.823, 0.84 + 0.161 * math.sin(a)) for a in np.arange(10) * math.pi / 5], (0, -1, 0), 0.007)
    k.slab(alu, -0.115, 0.115, 1.300, 1.322, 0.70, 1.09, 0.006), _bolts(k, ZINC, [(s * 0.103, 1.322, z) for s in (1, -1) for z in (0.73, 0.85, 0.97, 1.07)], radius=0.006)
    pulleys = ((0.0, 0.765, 0.072), (0.0, 0.985, 0.052), (0.128, 0.930, 0.032))
    for x, z, r in pulleys:
        k.add(CAST, _lay(lathe([(0.020, -0.02), (0.020, 0.010), (r + 0.004, 0.010), (r + 0.004, 0.013), (r - 0.006, 0.019), (r + 0.004, 0.025), (r + 0.004, 0.028), (0.75 * r, 0.028), (0.70 * r, 0.018), (0.45 * r, 0.018), (0.40 * r, 0.032), (0, 0.032)], 40), (x, 1.328, z)))
    line = _loop([(x, z, r) for x, z, r in pulleys], 90)
    k.add(RUBBER, hw.sheet([np.column_stack([line[:, 0], np.full(91, y), line[:, 1]]) for y in (1.342, 1.352)], 0.007))
    k.add(alu, _lay(lathe([(0, -0.10), (0.040, -0.098), (0.047, -0.088), (0.047, -0.020), (0.040, -0.008), (0.012, -0.006), (0.012, 0.01)], 32), (0.128, 1.322, 0.930)))
    k.solid(-0.20, 0.20, 0.82, 1.38, 0.60, 1.24)
    return k.piece("hoist", 0.9, 1.4, cut=2.0)


def _chain(way, long=0.036, wire=0.0036) -> Mesh:
    """Links of thick wire along a line, each turned against the one before."""
    p = np.asarray(way, dtype=float)
    far, links = np.append(0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))), []
    at = np.column_stack([np.interp(np.linspace(0, far[-1], max(2, round(far[-1] / (long - 2 * wire))) + 1), far, q) for q in p.T])
    turn = np.arange(10) * math.tau / 10 + math.pi / 10
    for i, (a, b) in enumerate(zip(at, at[1:])):
        along = (b - a) / np.linalg.norm(b - a)
        side = np.cross(along, (0.0, 0.0, 1.0) if abs(along[2]) < 0.8 else (1.0, 0.0, 0.0))
        side /= np.linalg.norm(side)
        across = math.cos(0.6 + i % 2 * math.pi / 2) * side + math.sin(0.6 + i % 2 * math.pi / 2) * np.cross(along, side)
        flat_ = np.cos(turn) * 0.27 * long + np.sign(np.cos(turn)) * 0.23 * long
        links.append(hw.pipe((a + b) / 2 + flat_[:, None] * along + (0.27 * long * np.sin(turn))[:, None] * across, wire, sides=6, closed=True))
    return join(*links)


def roller_door(w=3.2, text="") -> Piece:
    """The way out for the snow cat, down since the storm began."""
    k, h, coat = Kit(), 2.34, _coat("83898a", 0.5)
    slat = ((0.008, 0.0), (0.012, 0.005), (0.026, 0.012), (0.034, 0.028), (0.036, 0.046), (0.034, 0.064), (0.026, 0.080), (0.012, 0.087))
    line = np.array([(a, 0.112 + 0.092 * i + b) for i in range(25) for a, b in slat if 0.112 + 0.092 * i + b < h + 0.02])
    k.add(coat, hw.folded(line, -w / 2, w / 2, 0.0014))
    if text:  # painted on the slats, so it bends with them
        v, f = _stencil(text, 0.26, (0, 0, 1.22), 0.15, rows=7, step=0.05)
        k.add(real("Wallpaper002C", "2a3b48", rough=0.6), (np.column_stack([v[:, 0], np.interp(v[:, 2], line[:, 1], line[:, 0]) + 0.0016, v[:, 2]]), f))
    k.slab(BRUSHED, -w / 2, w / 2, 0.004, 0.046, 0.034, 0.112, 0.004), k.slab(RUBBER, -w / 2, w / 2, 0.010, 0.040, 0, 0.034, 0.006)
    _stripes(k, -w / 2 + 0.002, w / 2 - 0.002, 0.042, 0.104, 0.0465, 0.12)
    for s in (1, -1):
        _grip(k, (s * 0.55 - 0.08, 0.046, 0.074), (s * 0.55 + 0.08, 0.046, 0.074), 0.036, 0.007, ZINC)
        # A rail of folded steel on each side
        a, b = sorted((s * (w / 2 - 0.020), s * (w / 2 + 0.110)))
        k.slab(ZINC, a, b, 0.050, 0.054, 0, h), k.slab(ZINC, *sorted((s * (w / 2 + 0.106), s * (w / 2 + 0.110))), 0, 0.054, 0, h), k.slab(ZINC, *sorted((s * (w / 2 - 0.020), s * (w / 2 - 0.016))), 0.040, 0.054, 0, h)
        _stripes(k, *sorted((s * (w / 2 - 0.014), s * (w / 2 + 0.104))), 0.05, 1.60, 0.0546, 0.24), _bolts(k, ZINC, [(s * (w / 2 + 0.085), 0.0546, z) for z in np.arange(0.20, h, 0.42)], radius=0.009)
        k.add(ZINC, moved(upright([(0, h - 0.010), (0.234, h - 0.010), (0.234, h + 0.165), (0.165, h + 0.236), (0, h + 0.236)], 0.002), (s * (w / 2 + 0.118), 0, 0), math.pi / 2))
    k.add(ZINC, hw.folded([(0.0, h + 0.236), (0.165, h + 0.236), (0.234, h + 0.165), (0.234, h - 0.010), (0.215, h - 0.018)], -w / 2 - 0.118, w / 2 + 0.118, 0.0015)), k.add(CAST, *(_slab(x - 0.010, x + 0.010, 0.2345, 0.2365, h - 0.008, h + 0.160) for x in np.linspace(-w / 2 - 0.08, w / 2 + 0.08, 4)))
    _bolts(k, ZINC, [(x, 0.2350, h + 0.012) for x in np.arange(-w / 2, w / 2 + 0.01, 0.40)], radius=0.006)
    # Snow blows in below it and at its sides, and clings to the slats
    x, z = np.meshgrid(np.linspace(w / 2 - 0.02, 0.02 - w / 2, round(w / 0.022)), np.linspace(0.113, 1.30, 90))
    thick = 0.55 * humps(np.stack([x, 0 * x, z], axis=2).reshape(-1, 3), 0.20, 83).reshape(x.shape) + 1.0 * np.exp((0.113 - z) / 0.11) + 0.75 * np.exp((abs(x) - w / 2) / 0.06 + (0.113 - z) / 0.6) - 0.66
    k.add(FROST, net(np.stack([x, np.interp(z, line[:, 1], line[:, 0]) + 0.007 * np.clip(thick, -0.35, 1), z], axis=2)))
    k.solid(-w / 2 - 0.11, w / 2 + 0.11, 0, 0.06, 0, h)
    return k.piece("roller door", w + 0.24, 0.24)


def gas_cage() -> Piece:
    """Tall bottles of gas for welding, chained up. These do not blow up."""
    k, w, d, h = Kit(), 1.20, 0.56, 1.70
    yellow, tread = _coat("8f7029", 0.5), real("DiamondPlate009", "6d7172", rough=0.45, metal=0.5)
    k.slab(tread, -w / 2, w / 2, 0, d, 0.074, 0.080), k.slab(CAST, -w / 2 + 0.03, w / 2 - 0.03, 0.03, d - 0.03, 0.03, 0.074), k.solid(-w / 2, w / 2, 0, d, 0, 0.08)
    k.add(CAST, *(_slab(x0, x1, y0, y1, 0, 0.076) for x0, x1, y0, y1 in ((-w / 2, w / 2, d - 0.006, d), (-w / 2, w / 2, 0, 0.006), (-w / 2, -w / 2 + 0.006, 0, d), (w / 2 - 0.006, w / 2, 0, d))))
    body = [(0, 0.082), (0.098, 0.082), (0.112, 0.092), (0.115, 0.108), (0.115, 1.255)]
    top = [(0.1152, 1.250), (0.1152, 1.262), (0.111, 1.318), (0.092, 1.375), (0.064, 1.412), (0.043, 1.428), (0.040, 1.445), (0, 1.445)]
    for i, (x, colour, above) in enumerate(((-0.42, "3a5164", "3a5164"), (-0.14, "4a5f4d", "b5b2a6"), (0.14, "3a5164", "b5b2a6"), (0.42, "7c7f7c", "2d3032"))):
        k.add(_coat(colour, 0.42), moved(lathe(body, 48), (x, 0.24, 0), 1.3 * i)), k.add(_coat(above, 0.42), moved(lathe(top, 48), (x, 0.24, 0), 1.3 * i))
        k.add(ZINC, moved(lathe([(0.049, 1.424), (0.051, 1.428), (0.051, 1.446), (0.049, 1.450), (0.030, 1.450)], 32), (x, 0.24, 0)))
        k.add(SHEET, moved(_band(0.1156, 0.98, 1.10, 62, 118), (x, 0.24, 0))), k.add(INK, *(moved(_band(0.1159, 1.075 - 0.024 * j, 1.085 - 0.024 * j, 112 - long, 112), (x, 0.24, 0)) for j, long in enumerate((38, 44, 28, 41))))
        if i in (0, 3):  # one in use has a valve, the others wear their caps
            k.add(BRASS, moved(lathe([(0.017, 1.445), (0.017, 1.478), (0.012, 1.482), (0.012, 1.510), (0, 1.510)], 20), (x, 0.24, 0)), _lay(lathe([(0.011, 0), (0.011, 0.034), (0.014, 0.035), (0.014, 0.045), (0, 0.045)], 6), (x, 0.24, 1.468)))
            k.add(CAST, moved(lathe([(0.010, 1.508), (0.030, 1.510), (0.033, 1.515), (0.030, 1.522), (0, 1.524)], 9), (x, 0.24, 0)))
        else:
            k.add(_coat("62665f", 0.5), moved(lathe([(0.047, 1.446), (0.049, 1.450), (0.047, 1.535), (0.038, 1.566), (0.018, 1.582), (0, 1.585)], 32), (x, 0.24, 0))), k.add(HOLE, *(moved(_band(0.0482, 1.475, 1.500, a, a + 40), (x, 0.24, 0)) for a in (70, 250)))
    hung = [(x, 0.24 + 0.121 * math.sin(a), 0.93 - 0.035 * abs(math.sin(4 * a))) for x, a in ((-0.575, 0.0), *((m + 0.119 * math.cos(b), b) for m in (-0.42, -0.14, 0.14, 0.42) for b in np.linspace(2.2, 0.94, 5)), (0.575, 0.0))]
    k.add(ZINC, _chain(hung, 0.034, 0.0032))
    # The cage of angle steel and welded wire, with two doors in front and a lock
    for x, s in ((-w / 2, 1), (w / 2, -1)):
        for y, t in ((0, 1), (d - 0.026, -1)):
            k.slab(yellow, *sorted((x, x + s * 0.040)), *sorted((y, y + t * 0.004)), 0.08, h), k.slab(yellow, *sorted((x, x + s * 0.004)), *sorted((y, y + t * 0.040)), 0.08, h)
        k.slab(yellow, *sorted((x, x + s * 0.004)), 0, d - 0.026, h - 0.040, h), k.slab(yellow, *sorted((x, x + s * 0.004)), 0, d - 0.026, 0.08, 0.110)
        k.add(ZINC, *(hw.pipe([(x + s * 0.006, y, 0.10), (x + s * 0.006, y, h - 0.02)], 0.0018, sides=5) for y in np.arange(0.05, d - 0.05, 0.050)), *(hw.pipe([(x + s * 0.0085, 0.01, z), (x + s * 0.0085, d - 0.03, z)], 0.0018, sides=5) for z in np.arange(0.13, h - 0.03, 0.050)))
        # a door
        a, b = sorted((s * 0.004, s * (w / 2 - 0.004)))
        k.add(yellow, *(_slab(p, p + 0.022, d - 0.024, d - 0.002, 0.092, h - 0.006, 0.003) for p in (a, b - 0.022)), *(_slab(a + 0.022, b - 0.022, d - 0.024, d - 0.002, z, z + 0.022, 0.003) for z in (0.092, 0.86, h - 0.028)))
        k.add(ZINC, *(hw.pipe([(p, d - 0.012, 0.10), (p, d - 0.012, h - 0.02)], 0.0018, sides=5) for p in np.arange(a + 0.05, b - 0.02, 0.050)), *(hw.pipe([(a + 0.01, d - 0.0095, z), (b - 0.01, d - 0.0095, z)], 0.0018, sides=5) for z in np.arange(0.14, h - 0.03, 0.050)))
        k.add(ZINC, *(cylinder(0.009, 0.035, (s * (w / 2 - 0.004), d - 0.004, z), 16) for z in (0.35, 1.40)))
    k.slab(yellow, -w / 2, w / 2, 0, 0.004, h - 0.040, h)
    k.slab(ZINC, -0.045, 0.050, d - 0.002, d + 0.003, 0.955, 0.985, 0.001), k.slab(BRASS, -0.020, 0.020, d + 0.004, d + 0.018, 0.905, 0.945, 0.004), k.add(ZINC, hw.pipe([(-0.013, d + 0.011, 0.942), (-0.013, d + 0.011, 0.975), (0.013, d + 0.011, 0.975), (0.013, d + 0.011, 0.942)], 0.0035, 0.012, 10))
    k.slab(real("Wallpaper001A", "b9a03c", rough=0.5), 0.12, 0.42, d - 0.001, d + 0.001, 1.18, 1.36), k.add(INK, _stencil("GAS", 0.075, (0.27, d + 0.0014, 1.255)), *(field(0.15, 0.39, z, z + 0.008, d + 0.0014) for z in (1.225, 1.205)))
    k.solid(-w / 2, w / 2, 0, d, 0.08, h)
    return k.piece("gas cage", w, d, cut=1.75)


# ---------------------------------------------------------------- what big machines are put together from


SAFETY, HAZARD, SIGNAL = real("used_metal_yellow", "b07a26", rough=0.5, wide=1.3), real("used_metal_yellow", "b3893a", wide=1.6), real("used_metal_orange", "a0501f", rough=0.5, wide=1.4)
IRON, BARE, SHINY = real("Metal028", "303336", rough=0.5, metal=0.6), real("Metal009", "8b8e91", rough=0.36), real("Metal063", "9b9ea0", rough=0.26)
TREAD, DIAL, GAP = real("DiamondPlate009", "5d6265", rough=0.42, metal=0.6), real("Paper003", "d2cdbd", rough=0.3, coat=0.8), paint("0a0b0c", rough=0.9)
HOSE, ROPE = real("Plastic006", "191a1b", rough=0.62), real("corrugated_iron_02", "66686a", rough=0.45, metal=0.8, wide=0.5)
_LINES |= {  # letters that only machines and boxes need here
    "4": (0.60, (([(0.44, 1), (0, 0.26), (0.62, 0.26)], 0), ([(0.46, 0), (0.46, 0.56)], 0))),
    "5": (0.56, (([(0.53, 1), (0.04, 1), (0, 0.55), (0.56, 0.60), (0.56, 0), (0, 0), (0, 0.20)], (0, 0, 0.24, 0.24, 0.2)),)),
    "V": (0.66, (([(0, 1), (0.33, 0)], 0), ([(0.33, 0), (0.66, 1)], 0))),
    "X": (0.62, (([(0, 0), (0.62, 1)], 0), ([(0, 1), (0.62, 0)], 0))),
    "Y": (0.64, (([(0, 1), (0.32, 0.46)], 0), ([(0.64, 1), (0.32, 0.46)], 0), ([(0.32, 0.46), (0.32, 0)], 0))),
}


def _marked(text: str, high: float, at=(0, 0, 0), thick=0.17) -> Mesh:
    """Painted letters with their middle there, to be read by whoever looks along -y."""
    return moved(_stencil(text, high, (0, 0, -high / 2), thick), at)


def _own(colour: Paint) -> Paint:
    """The same for a skin, which says itself how its photograph lies."""
    return colour._replace(lay="own")


def _surface(grid, colour: Paint, back=False) -> Part:
    """A surface through rows and columns of points, over which a photograph lies without a seam."""
    grid = np.asarray(grid, dtype=float)
    far = [np.cumsum(np.insert(np.linalg.norm(np.diff(grid, axis=a), axis=2), 0, 0.0, axis=a), axis=a) for a in (0, 1)]
    return Part(forms.sheet(grid, forms.normals_of(grid, back), np.dstack(far[::-1] if back else far) / wide_of(colour), back), _own(colour))


def _lathed(line, sides=64, start=-math.pi / 2) -> np.ndarray:
    """Places on something turned from (radius, height) points that go up on its outside. A point that is there
    twice is a sharp edge. The two ends meet at the back."""
    line, a = np.asarray(line, dtype=float), start + np.linspace(0, math.tau, sides + 1)
    return np.stack([line[:, :1] * np.cos(a), line[:, :1] * np.sin(a), np.repeat(line[:, 1:], sides + 1, axis=1)], axis=2)


def _fitted(k: Kit, model, at=(0, 0, 0), yaw=0.0, lean=0.0, roll=0.0, cut=1.0) -> None:
    """Adds scans and skins. They are parted here where the piece will be, and so keep their photographs."""
    for mesh, colour in placed(model, at, yaw, lean, roll):
        k.add(colour, *(half for half in split(mesh, cut) if half is not None))


def _on_axis(profile, at, sides=48) -> Mesh:
    """Turned about an upright line through that x and y."""
    return moved(turned(profile, sides), (*at, 0))


def _circle_of(at, radius: float, count: int, axis="z", start=0.3) -> np.ndarray:
    """Places on a circle."""
    a = start + np.arange(count) * math.tau / count
    c, s, o = radius * np.cos(a), radius * np.sin(a), np.zeros(count)
    return np.asarray(at, dtype=float) + np.column_stack({"x": (o, c, s), "y": (c, o, s), "z": (c, s, o)}[axis])


def _heads(places, out, radius=0.011, high=0.008) -> Mesh:
    """Heads of bolts that all look the same way."""
    head = cylinder(radius, high / 2, (0, 0, high / 2), 6, 0.88 * radius)
    return join(*(hw.put(head, at, out) for at in places))


TURNS = {"x": (0, math.pi / 2, 0), "y": (0, 0, -math.pi / 2), "z": (0, 0, 0)}


def _coupling(k: Kit, at, axis: str, bore: float, colour=STEEL, thick=0.014) -> None:
    """Where two pipes are bolted together."""
    r, way = bore + 0.034, np.eye(3)["xyz".index(axis)]
    line = [(0, -thick), (r, -thick), (r, -0.0015), (bore + 0.012, -0.0015), (bore + 0.012, 0.0015), (r, 0.0015), (r, thick), (0, thick)]
    k.add(colour, moved(turned(line, 32), at, *TURNS[axis]))
    k.add(BARE, *(_heads(_circle_of(np.asarray(at) + s * thick * way, bore + 0.020, 8, axis), s * way, 0.008) for s in (1, -1)))


def _plating(k: Kit, colour, x0, x1, z0, z1, y=0.0, columns=1, rows=1, thick=0.004, gap=0.006) -> None:
    """Sheets of metal side by side on a front that looks along y, bolted on at their corners."""
    k.add(GAP, field(x0, x1, z0, z1, y + 0.0004))
    w, h = (x1 - x0) / columns, (z1 - z0) / rows
    for i, j in np.ndindex(columns, rows):
        a, b = x0 + (i + 0.5) * w, z0 + (j + 0.5) * h
        k.add(colour, block(((w - gap) / 2, thick / 2, (h - gap) / 2), (a, y + thick / 2, b)))
        k.add(BARE, _heads([(a + s * (w / 2 - 0.026), y + thick, b + t * (h / 2 - 0.026)) for s in (1, -1) for t in (1, -1)], (0, 1, 0), 0.0075, 0.004))


def _slats(k: Kit, colour, x0, x1, z0, z1, y=0.0, step=0.050) -> None:
    """Air goes in here: blades of sheet metal before the dark, in a frame."""
    k.add(GAP, field(x0, x1, z0, z1, y + 0.0006))
    k.add(colour, *(hw.folded([(y + 0.001, z + 0.8 * step), (y + 0.016, z + 0.12 * step), (y + 0.016, z)], x0 + 0.012, x1 - 0.012, 0.0014) for z in np.arange(z0 + 0.022, z1 - 0.9 * step, step)))
    for a, b, c, d in ((x0, x1, z0, z0 + 0.020), (x0, x1, z1 - 0.020, z1), (x0, x0 + 0.020, z0, z1), (x1 - 0.020, x1, z0, z1)):
        k.slab(colour, a, b, y, y + 0.019, c, d)


def _hatch(k: Kit, colour, x0, x1, z0, z1, y=0.0, hinge=1) -> None:
    """A door of sheet metal with two hinges, on the side of `hinge`, and a handle."""
    k.add(GAP, field(x0 - 0.005, x1 + 0.005, z0 - 0.005, z1 + 0.005, y + 0.0008))
    k.slab(colour, x0, x1, y, y + 0.016, z0, z1, 0.004)
    at, grip = (x1 if hinge > 0 else x0), (x0 + 0.055 if hinge > 0 else x1 - 0.055)
    for z in (z0 + 0.14 * (z1 - z0), z1 - 0.14 * (z1 - z0)):
        k.add(BARE, cylinder(0.008, 0.045, (at + hinge * 0.003, y + 0.014, z), 14))
    z = (z0 + z1) / 2
    k.slab(IRON, grip - 0.022, grip + 0.022, y + 0.016, y + 0.021, z - 0.085, z + 0.085, 0.004)
    k.add(BARE, hw.pipe([(grip, y + 0.018, z - 0.055), (grip, y + 0.046, z - 0.055), (grip, y + 0.046, z + 0.055), (grip, y + 0.018, z + 0.055)], 0.0065, 0.012, 10))


def _manometer(k: Kit, x, y, z, radius=0.05, turn=0.4) -> None:
    """A gauge. Its hand points straight up at 0 and to the left at 1.6."""
    line = [(0, 0), (1.18 * radius, 0), (1.18 * radius, 0.30 * radius), (1.08 * radius, 0.42 * radius), (0.96 * radius, 0.40 * radius), (0.96 * radius, 0.18 * radius), (0, 0.18 * radius)]
    k.add(IRON, moved(turned(line, 36), (x, y, z), *TURNS["y"]))
    face = y + 0.19 * radius + 0.0006
    k.add(DIAL, disc(0.955 * radius, (x, face, z), 36))
    marks = []
    for a in np.linspace(-2.2, 2.2, 12):
        c, s = math.sin(a), math.cos(a)
        marks.append([(x + r * radius * c + 0.018 * radius * t * s, z + r * radius * s - 0.018 * radius * t * c) for r, t in ((0.70, 1), (0.70, -1), (0.88, -1), (0.88, 1))])
    k.add(BLACK, *(flat(p, face + 0.0005) for p in marks))
    c, s = math.sin(turn), math.cos(turn)
    k.add(RED, flat([(x + (r * c + t * s) * radius, z + (r * s - t * c) * radius) for r, t in ((-0.22, 0.05), (-0.22, -0.05), (0.80, 0.0))], face + 0.0012))
    k.add(IRON, moved(cylinder(0.09 * radius, 0.0016, sides=14), (x, face + 0.0016, z), *TURNS["y"]))


def _pilot_lamps(k: Kit, x0, x1, z, y, count, seed=0, radius=0.007) -> None:
    """A row of round lamps in their sockets. Not all of them are lit."""
    rng = np.random.default_rng([seed, count])
    line = [(0, 0), (1.5 * radius, 0), (1.5 * radius, 0.4 * radius), (1.1 * radius, 0.7 * radius), (0, 0.7 * radius)]
    for x in np.linspace(x0, x1, count):
        k.add(BARE, moved(turned(line, 16), (x, y, z), *TURNS["y"]))
        lit, dark = ((LED_GREEN, "123a22"), (LED_AMBER, "4a3210"), (LED_RED, "42120e"))[rng.choice(3, p=(0.6, 0.25, 0.15))]
        k.add(lit if rng.random() < 0.55 else paint(dark, rough=0.15), moved(ellipsoid((radius, radius, 0.8 * radius), rings=6, sides=14), (x, y + 0.6 * radius, z), *TURNS["y"]))


def _warned(k: Kit, x0, x1, z0, z1, y, step=0.12) -> None:
    """A band of yellow and black on an edge that looks along y or against it."""
    slant = z1 - z0
    k.add(HAZARD, flat([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y))
    for x in np.arange(x0 + 0.02, x1 - step - slant, 2 * step):
        k.add(BLACK, flat([(x, z0), (x + step, z0), (x + step + slant, z1), (x + slant, z1)], y + math.copysign(0.0008, y)))


def _rope_on(k: Kit, colour, at, radius: float, half: float) -> None:
    """Rope on a drum that lies along x."""
    grid = _lathed([(radius, -half), (radius, half)], 48)
    far = np.stack(np.broadcast_arrays((grid[..., 2] + half), np.linspace(0, math.tau * radius, 49)[None, :]), axis=2)
    skin = forms.sheet(grid, forms.normals_of(grid, True), far / wide_of(colour), True)
    _fitted(k, [Part(skin, _own(colour))], at, *TURNS["x"])


DRIFT, RIME = real("Snow006", "b7c5cf", rough=0.85, wide=2.1), real("Snow006", "c0ced6", rough=0.8, wide=1.3)
HOAR = real("Snow006", "c2ced6", rough=0.82, wide=1.2)
DEEPER = [real("Snow006" if i < 5 else "Travertine009", colour, rough=round(0.42 - 0.018 * i, 3), coat=round(min(0.4 + 0.06 * i, 1.0), 2), lay="own") for i, colour in enumerate("bcc9ce b6c5cb b1c2c9 abbfc6 a5bbc3 9fb7c0 99b3bc 93afb9 8dabb6 87a7b2 81a3af 7b9fab 749aa7 6e95a3 67909e 608b99 598594 517f8f".split())]  # ice, from what is full of air to what is clear
MELT, SLUSH = paint("c4e0e8", rough=0.20, clear=0.86), real("snow_02", "9aa5aa", rough=0.8, wide=1.1)  # ice that one looks into, and snow that people have walked on
FIRN, SPRINKLED = real("Travertine009", "93a5af", rough=0.75, wide=2.6), real("asphalt_snow", "6f767b", rough=0.8, wide=1.5)  # snow that has become ice, and a floor with grains of snow on it
GLAZE, WET = real("Marble016", "565f63", rough=0.07, coat=1.0, wide=0.9), real("concrete_floor_02", "2f3538", rough=0.05, coat=1.0)
ICICLES = real("Snow006", "a9bcc4", rough=0.20, coat=1.0, wide=0.35)
OUTSIDE = real("used_metal_orange", "8a4722", rough=0.5, wide=2.4)  # the sheet metal of the station, as orange as it is so that one finds it in the snow
HOIST = real("worn_metal_red", "6d2a22", wide=1.6)
BELT = real("rough_linen", "80602f", rough=0.9)
COPPER, LAMP_COLD, STAR = real("Metal035", "a0623c", rough=0.4), paint("dcecff", glow=5.0), paint("ffffff", glow=2.0)
HALL = real("blue_metal_plate", "3b4852", rough=0.4, lay="upright"), real("worn_corrugated_iron", "626d75", lay="upright")  # its walls, below and above


def _kept(part: Part, inside: np.ndarray) -> Part:
    """What of a surface is where `inside`, a number for each of its points, is above zero. Its edge runs right along zero."""
    mesh, colour = part
    skin = isinstance(mesh, Skin)
    rows, corners, found = np.hstack([mesh[0], mesh.uv, mesh.normals]) if skin else np.asarray(mesh[0]), np.asarray(mesh[1]), []
    good = inside[corners] > 0
    found.append(corners[good.all(axis=1)])
    for some in (1, 2):  # so many of its corners are inside
        here = good.sum(axis=1) == some
        alone = (good if some == 1 else ~good)[here].argmax(axis=1)
        a, b, c = np.take_along_axis(corners[here], (alone[:, None] + np.arange(3)) % 3, axis=1).T
        ha, hb, hc = (inside[n][:, None] for n in (a, b, c))
        first = len(rows) + np.arange(len(a))
        second = first + len(a)
        rows = np.vstack([rows, rows[a] + (rows[b] - rows[a]) * ha / (ha - hb), rows[a] + (rows[c] - rows[a]) * ha / (ha - hc)])
        found += [np.column_stack([a, first, second])] if some == 1 else [np.column_stack([first, b, c]), np.column_stack([first, c, second])]
    used, number = np.unique(np.vstack(found), return_inverse=True)
    rows, number = rows[used], number.reshape(-1, 3)
    return Part(Skin(rows[:, :3], number, rows[:, 3:-3], rows[:, -3:]) if skin else (rows, number), colour)


def _in_steps(part: Part, field: np.ndarray, edges, paints) -> Model:
    """A surface in many paints. `field` has a number for each of its points, and between two `edges` lies one paint, or None for a hole."""
    mesh, _ = part
    found, whole = [], Skin(mesh[0], mesh[1], np.column_stack([mesh.uv, field]), mesh.normals)
    for colour, low, high in zip(paints, [-1e9, *edges], [*edges, 1e9]):
        some = _kept(Part(whole, colour), whole.uv[:, -1] - low).mesh if colour else whole
        some = _kept(Part(some, colour), high - some.uv[:, -1]).mesh if colour and len(some[1]) else some
        if colour and len(some[1]):
            found.append(Part(Skin(some[0], some[1], some.uv[:, :-1], some.normals), colour))
    return found


def _bowls(p, wide: float, seed: int) -> np.ndarray:
    """1 in the middle of the shallow bowls into which ice melts, and 0 on the ridges between them."""
    low, high = p.min(axis=0) - wide, p.max(axis=0) + wide
    near = cKDTree(np.random.default_rng(seed).uniform(low, high, (9 + int(1.3 * np.prod((high - low) / wide)), 3))).query(p, 2)[0]
    return np.clip((near[:, 1] - near[:, 0]) / (0.55 * wide), 0, 1) ** 0.7


def _melted(body: Mesh, seed: int, size: float, n: int, broken=0.0) -> Mesh:
    """A convex body of ice as wind and warm days leave it. It is `broken` where slabs have split off, and water has run down on it."""
    v, f = worn(body, n, 60.0)
    deep = 0.014 * humps(v, 0.45 * size, seed) - 0.014 * _bowls(v, 0.20 * size, seed + 5) - 0.012 * fine.folds(v, 0.7 * size, seed + 20, 0.05)
    deep = deep + broken * (0.25 * humps(v * (1, 1, 0.16), 0.17 * size, seed + 30, 2) + np.clip((humps(v * (1, 1, 0.55), 0.75 * size, seed + 33) - 0.1) / 0.09, -0.5, 0.5)) if broken else deep
    return v + fine.outward(v, f) * size * deep[:, None], f


def _layered(mesh: Mesh, deep, paints, size: float, i=0) -> Model:
    """A body whose surface goes through all `paints`, one for each step of `deep` from about -0.75 to 0.75, so that none of them ends anywhere."""
    v, f = mesh
    p, m = v[f].reshape(-1, 3), fine.outward(v, f)[f].reshape(-1, 3)
    side = np.abs(np.cross(p[1::3] - p[::3], p[2::3] - p[::3])).argmax(axis=1).repeat(3)[:, None]
    place = np.where(side == 0, p[:, 1:], np.where(side == 1, p[:, ::2], p[:, :2])) / (1.8 * size) + 0.37 * i
    return _in_steps(Part(Skin(p, np.arange(len(p)).reshape(-1, 3), place, m), None), deep[f].ravel(), np.linspace(-0.75, 0.75, len(paints) - 1), paints)


def _drift(high, x0, x1, y0, y1, step=0.05, colour=None, ends=0.002) -> Part:
    """Snow that the wind has left: how high it lies at each x and y. Where that is nothing it ends."""
    x, y = np.meshgrid(np.linspace(x0, x1, round((x1 - x0) / step) + 1), np.linspace(y0, y1, round((y1 - y0) / step) + 1), indexing="ij")
    z = high(x, y)
    return _kept(_surface(np.dstack([x, y, z]), colour or DRIFT), z.ravel() - ends)


def _uneven(x, y, wide: float, seed: int, times=3) -> np.ndarray:
    """Soft relief between about -1 and 1 on a plane."""
    return humps(np.column_stack([np.ravel(x), np.ravel(y), np.zeros(np.size(x))]), wide, seed, times).reshape(np.shape(x))


def _flecks(at, out, size, seed=0) -> Mesh:
    """Small flat heaps of snow, as the wind throws them on something. `at`: their places, `out`: which way the surface looks
    there, `size`: how wide each reaches."""
    at, n, rng = np.asarray(at, dtype=float), len(at), np.random.default_rng(seed)
    out, size = np.broadcast_to(np.asarray(out, dtype=float), (n, 3)), np.broadcast_to(size, n)[:, None]
    u = np.cross(out, (0.31, 0.47, 0.83))
    u = u / np.linalg.norm(u, axis=1)[:, None]
    a, i = np.arange(7) * math.tau / 7 + rng.uniform(0, 1, (n, 1)), np.arange(7)
    rim = at[:, None] + (size * rng.uniform(0.55, 1.35, (n, 7)))[..., None] * (np.cos(a)[..., None] * u[:, None] + np.sin(a)[..., None] * np.cross(out, u)[:, None])
    return np.concatenate([(at + 0.25 * size * out)[:, None], rim], axis=1).reshape(-1, 3), (np.column_stack([0 * i, i + 1, (i + 1) % 7 + 1]) + 8 * np.arange(n)[:, None, None]).reshape(-1, 3)


def old_ice(bodies, seed=0, size=1.0, clear=0.30, frost=0.30, n=30, broken=0.0, paints=None, seen=None) -> Model:
    """Convex bodies of ice from the depth of a glacier: in layers, white where it is full of air and blue where it has once
    been water, with snow on what looks up. `size` is how big all this is, in metres, `clear` and `frost` how much there is
    of it, from 0 to 1, and `broken` how far slabs have split off. `paints` go from white to blue.
    `seen` says where anybody can see it, from its points and from which way it looks there; the rest is left out."""
    found, rng = [], np.random.default_rng(seed)
    for i, body in enumerate(bodies):
        v, f = _melted(body, seed + i, size, n, broken)
        m, low, high = fine.outward(v, f), v[:, 2].min(), np.ptp(v[:, 2])
        f = f if seen is None else f[seen(v[f].mean(axis=1), m[f].mean(axis=1))]
        lies = v[:, 2] + 0.10 * v[:, 0] - 0.07 * v[:, 1] + 0.10 * size * humps(v, 0.9 * size, seed + 40)
        deep = 0.45 * humps(np.column_stack([0 * lies, 0 * lies, lies]), 0.34 * size, seed + 41) + 0.45 * humps(v, 0.5 * size, seed + 44, 4) - 0.9 * np.clip(((v[:, 2] - low) / high - 0.72) / 0.28, 0, 1) + 1.6 * (clear - 0.3)
        found += _layered((v, f), deep, paints or DEEPER, size, i)
        rime = 2.6 * (m[:, 2] - 0.72) + 0.7 * humps(v, 0.30 * size, seed + 43, 4) + 1.4 * (frost - 0.3)
        snow = v + (m * 0.35 + (0, 0, 0.65)) * (0.036 * size * np.minimum(rime / 0.45, 1))[:, None]
        found.append(_kept(Part(Skin(snow, f, v[:, :2] / wide_of(RIME), fine.outward(snow, f)), _own(RIME)), rime + 0.03))
        some = (rng.random(len(v)) < 260 / len(v) * np.clip(rime + 0.75, 0, 1)) & (np.bincount(f.ravel(), minlength=len(v)) > 0)
        found.append(Part(_flecks(v[some], m[some], size * (0.004 + 0.010 * rng.random(some.sum()) ** 3), seed + i), HOAR))
    return [part for part in found if len(part.mesh[1])]


def glazed(mesh: Mesh, colour=MELT) -> Part:
    """Something clear as a thin shell, so that light gets in to what is inside."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    return Part(join((v, f), (v - 0.0012 * fine.outward(v, f), f[:, ::-1])), colour)


def _blown(k: Kit, much, x0, x1, y0, y1, high=0.011, step=0.026, seed=0, colour=None) -> None:
    """Snow that the wind has left on a floor, wherever `much`, which gets x and y, is above 0: thin towards its edge, and beyond
    that single grains."""
    x, y = np.meshgrid(np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step), indexing="ij")
    here, rng, n = much(x, y), np.random.default_rng(seed), int(min(6000 * (x1 - x0) * (y1 - y0), 30000))
    _fitted(k, [_kept(_surface(np.dstack([x, y, 0 * x + 0.0010]), SPRINKLED), (here + 0.30 + 0.34 * _uneven(x, y, 0.16, seed + 9, 4)).ravel())])
    _fitted(k, [_kept(_surface(np.dstack([x, y, 0.0012 + high * np.clip(here / 0.45, -0.3, 1) * (1 + 0.30 * _uneven(x, y, 0.09, seed + 2))]), colour or DRIFT), (here + 0.02).ravel())])
    x, y = rng.uniform(x0, x1, n), rng.uniform(y0, y1, n)
    some = rng.random(n) < 0.45 * np.exp(-np.abs(much(x, y) + 0.1) / 0.30)
    k.add(HOAR, _flecks(np.column_stack([x, y, np.full(n, 0.0012)])[some], (0, 0, 1), 0.0015 + 0.0075 * rng.random(some.sum()) ** 4, seed))


def _capped(start, end, wide: float, high: float, seed=0) -> Part:
    """Snow that lies on top of something long."""
    a, b = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
    long = float(np.linalg.norm(b - a))
    t, s = np.linspace(0, 1, max(5, round(long / 0.03)))[:, None], np.linspace(-1, 1, 9)
    side = np.cross((0, 0, 1), (b - a) / long)
    ends = np.sqrt(1 - np.abs(2 * t - 1) ** 12) * (0.80 + 0.30 * _uneven(t * long, 0 * t, 0.12, seed))
    grid = a + (b - a) * t[..., None] + side * (s * ends * wide / 2)[..., None] + np.array([0, 0, 1.0]) * (high * ends * (1 - np.abs(s) ** 2.6) - 0.004)[..., None]
    return _surface(grid, DRIFT)


def _icicle(at, long: float, thick: float, seed=0) -> Mesh:
    """It hangs from there, with the ripples in it."""
    t = np.linspace(1, 0, 13)
    r = thick * ((1 - t) ** 0.7 * (1 + 0.10 * np.sin(17 * t + seed)) + 0.05)
    lean = 0.05 * long * math.sin(5.1 * seed)
    v, f = lathe(np.column_stack([r, -long * t]), 9)
    return moved((v + np.outer((v[:, 2] / long) ** 2, (lean, 0.6 * lean, 0)), f), at)


def _angle_iron(start, end, u, v, wide=0.06, thick=0.006) -> Mesh:
    """Steel with the profile of an L from one place to another. Its two sides reach along u and v."""
    a, b, u, v = (np.asarray(p, dtype=float) for p in (start, end, u, v))
    line = [(0, 0), (wide, 0), (wide, thick), (thick, thick), (thick, wide), (0, wide)]
    if np.dot(np.cross(u, v), b - a) < 0:
        line = line[::-1]
    return hw.swept([[p + u * i + v * j for i, j in line] for p in (a, b)])


def _valve_wheel(k: Kit, at, axis: str, radius: float, colour=RED) -> None:
    """The wheel of a valve on the end of its spindle."""
    spokes = [hw.pipe([(0.12 * radius * c, 0.12 * radius * s, 0), (0.55 * radius * c, 0.55 * radius * s, -0.10 * radius), (radius * c, radius * s, 0)], 0.055 * radius, 0, 8) for c, s in ((math.cos(a), math.sin(a)) for a in np.arange(5) * math.tau / 5 + 0.3)]
    k.add(colour, *(moved(mesh, at, *TURNS[axis]) for mesh in (ring(radius, 0.085 * radius, sides=40, around=10), cylinder(0.20 * radius, 0.09 * radius, sides=18), *spokes)))
    k.add(BARE, moved(hw.nut(0.13 * radius, 0.10 * radius), np.asarray(at) + 0.09 * radius * np.eye(3)["xyz".index(axis)], *TURNS[axis]))


def _electric(k: Kit, colour, at, long: float, radius: float) -> None:
    """An electric motor along x, with ribs that cool it and a cover over its fan on the side of -x."""
    half, on = long / 2, lambda mesh: moved(mesh, at, *TURNS["x"])
    k.add(colour, on(cylinder(radius, 0.72 * half, sides=40)), *(moved(moved(block((0.70 * half, 0.0022, 0.012), (0, 0, radius + 0.010)), roll=a), at) for a in np.arange(36) * math.tau / 36))
    for s in (1, -1):
        k.add(colour, on(turned([(0, 0), (1.10 * radius, 0), (1.10 * radius, 0.020), (0.90 * radius, 0.042), (0, 0.042)] if s > 0 else [(0, -0.042), (0.90 * radius, -0.042), (1.10 * radius, -0.020), (1.10 * radius, 0), (0, 0)], 40)) if s < 0 else moved(turned([(0, 0), (1.10 * radius, 0), (1.10 * radius, 0.020), (0.90 * radius, 0.042), (0, 0.042)], 40), np.asarray(at) + (0.70 * half, 0, 0), *TURNS["x"]))
    x = at[0] - 0.70 * half
    k.add(colour, moved(turned([(0, -0.30 * half), (0.84 * radius, -0.30 * half), (1.06 * radius, -0.22 * half), (1.06 * radius, 0), (0, 0)], 40), (x, at[1], at[2]), *TURNS["x"]))
    k.add(GAP, moved(cylinder(0.74 * radius, 0.001, sides=36), (x - 0.302 * half, at[1], at[2]), *TURNS["x"]))
    k.add(colour, *(moved(ring(r, 0.0022, sides=36, around=6), (x - 0.306 * half, at[1], at[2]), *TURNS["x"]) for r in np.linspace(0.16, 0.74, 6) * radius))
    k.slab(colour, at[0] - 0.055, at[0] + 0.055, at[1] - 0.045, at[1] + 0.045, at[2] + 0.9 * radius, at[2] + radius + 0.052, 0.006)
    k.add(BARE, _heads([(at[0] + p, at[1] + q, at[2] + radius + 0.052) for p in (-0.044, 0.044) for q in (-0.034, 0.034)], (0, 0, 1), 0.005, 0.003))


# ---------------------------------------------------------------- the machine hall


def drill_rig() -> Piece:
    """It has gone down three kilometres. Centred; its engine is on the side of -x."""
    k, coat, dark = Kit(), enamel("4b5f5b"), enamel("2c3d3b")
    k.slab(IRON, -1.55, 1.55, -1.50, 1.50, 0, 0.197)
    for y in (-1.501, 1.501):
        for x0, x1 in ((-1.53, -0.70), (-0.40, 0.40), (0.70, 1.53)):
            _warned(k, x0, x1, 0.035, 0.165, y)
        k.add(GAP, *(flat([(x - 0.11, 0.045), (x + 0.11, 0.045), (x + 0.11, 0.150), (x - 0.11, 0.150)], y) for x in (-0.55, 0.55)))  # for a fork
    for i, y in enumerate((-0.75, 0.75)):
        k.slab(TREAD, -0.16, 1.53, y - 0.745, y + 0.745, 0.197, 0.210)
    k.add(BARE, _heads([(x, y, 0.210) for x in (-0.10, 0.42, 0.95, 1.47) for y in (-1.44, -0.06, 0.06, 1.44)], (0, 0, 1), 0.012, 0.006))
    k.solid(-1.55, 1.55, -1.50, 1.50, 0, 0.21)
    # The engine in its housing
    k.slab(dark, -1.497, -0.283, -1.40, 1.40, 0.20, 1.72)
    for x in (-1.49, -0.29):
        for y in (-1.392, 1.392):
            k.slab(IRON, x - 0.022, x + 0.022, y - 0.022, y + 0.022, 0.20, 1.72, 0.004)
    k.slab(coat, -1.525, -0.255, -1.43, 1.43, 1.72, 1.775, 0.008)
    k.add(BARE, *(hw.pipe([(x, y - 0.05, 1.77), (x, y - 0.05, 1.835), (x, y + 0.05, 1.835), (x, y + 0.05, 1.77)], 0.010, 0.03, 10) for x in (-1.42, -0.36) for y in (-1.30, 1.30)))
    k.solid(-1.52, -0.26, -1.42, 1.42, 0.20, 1.78)
    side = Kit()  # its long side, looking along y, before it is turned to -x and x
    _plating(side, coat, -1.365, -0.16, 1.17, 1.70, 0, 2)
    _slats(side, dark, -1.365, -0.77, 0.25, 1.16), _slats(side, dark, -0.76, -0.16, 0.25, 1.16)
    _hatch(side, coat, -0.14, 0.46, 0.25, 1.70, 0.0, -1)
    _plating(side, coat, 0.48, 1.365, 0.25, 0.62, 0), _plating(side, coat, 0.48, 1.365, 1.52, 1.70, 0)
    side.slab(GUN, 0.52, 1.30, 0, 0.038, 0.63, 1.51, 0.010)
    side.add(BARE, _heads([(x, 0.038, z) for x in (0.55, 1.27) for z in (0.66, 1.48)], (0, 1, 0), 0.006, 0.003))
    side.slab(BLACK, 0.58, 0.92, 0.036, 0.046, 1.20, 1.45, 0.006), side.add(paint("0c1f17", rough=0.12, glow=0.35), field(0.605, 0.895, 1.225, 1.425, 0.0464))
    side.add(paint("7fe3a6", glow=0.9), *(field(0.62, 0.62 + w, z, z + 0.007, 0.0468) for w, z in zip((0.10, 0.17, 0.13, 0.21, 0.08, 0.15, 0.12), np.arange(1.395, 1.23, -0.024))))
    _manometer(side, 1.03, 0.038, 1.37, 0.055, -0.7), _manometer(side, 1.18, 0.038, 1.37, 0.055, 0.5), _manometer(side, 1.03, 0.038, 1.22, 0.055, 1.1), _manometer(side, 1.18, 0.038, 1.22, 0.055, -1.4)
    _pilot_lamps(side, 0.62, 1.20, 1.10, 0.038, 9, 1), _pilot_lamps(side, 0.62, 1.20, 1.03, 0.038, 9, 2)
    side.add(HAZARD, moved(cylinder(0.052, 0.003, sides=32), (0.72, 0.040, 0.84), *TURNS["y"]))
    side.add(RED, moved(turned([(0, 0), (0.018, 0), (0.018, 0.018), (0.036, 0.020), (0.038, 0.030), (0.030, 0.038), (0, 0.040)], 28), (0.72, 0.042, 0.84), *TURNS["y"]))
    for x, colour in ((0.88, LED_GREEN), (0.99, BLACK), (1.10, BLACK), (1.21, RED)):
        side.add(BARE, moved(cylinder(0.021, 0.005, sides=24), (x, 0.042, 0.84), *TURNS["y"])), side.add(colour, moved(cylinder(0.015, 0.006, sides=24), (x, 0.050, 0.84), *TURNS["y"]))
    side.add(WHITE, _marked("RIG 3", 0.21, (-0.76, 0.0045, 1.43)))
    for mesh, colour in side.parts:
        k.add(colour, moved(mesh, (-1.4975, 0, 0), math.pi / 2), moved(mesh, (-0.2825, 0, 0), -math.pi / 2))
    end = Kit()  # and its short side
    _slats(end, dark, -0.54, 0.54, 0.62, 1.66, 0.0, 0.065), _plating(end, coat, -0.54, 0.54, 0.24, 0.61, 0.0, 2)
    for mesh, colour in end.parts:
        k.add(colour, moved(mesh, (-0.89, 1.4005, 0)), moved(mesh, (-0.89, -1.4005, 0), math.pi))
    k.add(IRON, _on_axis([(0, 1.775), (0.115, 1.775), (0.115, 1.80), (0.075, 1.83), (0.075, 1.87), (0.130, 1.89), (0.130, 2.24), (0.075, 2.27), (0.060, 2.27), (0.060, 2.60), (0, 2.60)], (-1.10, 0.90), 32))
    k.add(BARE, ring(0.131, 0.006, (-1.10, 0.90, 1.95), 32, 8), ring(0.131, 0.006, (-1.10, 0.90, 2.18), 32, 8), _on_axis([(0.06, 2.585), (0.13, 2.585), (0.13, 2.598), (0.06, 2.598)], (-1.10, 0.90), 32))
    k.add(IRON, _on_axis([(0.36, 1.775), (0.40, 1.775), (0.40, 1.87), (0.385, 1.88), (0.36, 1.87)], (-0.90, -0.60), 48), cylinder(0.09, 0.03, (-0.90, -0.60, 1.82), 24)), k.add(GAP, cylinder(0.37, 0.002, (-0.90, -0.60, 1.779), 40))
    k.add(BARE, *(ring(r, 0.0022, (-0.90, -0.60, 1.878), 40, 6) for r in np.linspace(0.06, 0.36, 8)), *(hw.pipe([(-0.90, -0.60, 1.874), (-0.90 + 0.38 * math.cos(a), -0.60 + 0.38 * math.sin(a), 1.874)], 0.003, 0, 6) for a in np.arange(8) * math.pi / 4))
    k.add(GUN, *(moved(hw.sheet([[(r, -w, 1.80 + 0.035), (r, w, 1.80 - 0.02)] for r, w in ((0.08, 0.04), (0.22, 0.075), (0.35, 0.085))], 0.003), (-0.90, -0.60, 0), a) for a in np.arange(5) * math.tau / 5))
    # The tower of square tubes, with plates where they meet
    x0, foot, top = 0.68, 0.66, 0.44
    corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    at = lambda c, z: np.array([x0 + c[0] * (foot + (top - foot) * (z - 0.2) / 2.4), c[1] * (foot + (top - foot) * (z - 0.2) / 2.4), z])  # noqa: E731
    for c, e in zip(corners, corners[1:] + corners[:1]):
        k.add(SAFETY, forms.beam(at(c, 0.21), at(c, 2.6), 0.068))
        fx, fy, _ = at(c, 0.21)
        k.slab(SAFETY, fx - 0.085, fx + 0.085, fy - 0.085, fy + 0.085, 0.210, 0.224), k.add(BARE, _heads([(fx + 0.062 * a, fy + 0.062 * b, 0.224) for a, b in corners], (0, 0, 1), 0.012, 0.012))
        way = at(e, 1.0) - at(c, 1.0)
        out = np.array([way[1], -way[0], 0.0]) / np.linalg.norm(way)
        for i, z in enumerate((0.80, 1.40, 2.00, 2.50)):
            k.add(SAFETY, forms.beam(at(c, z), at(e, z), 0.040))
            if i < 2:
                k.add(SAFETY, forms.beam(at(c if i % 2 else e, z), at(e if i % 2 else c, z + 0.60), 0.030))
            for end_, t in ((c, 0.09), (e, 0.91)):
                middle = at(c, z) + t * (at(e, z) - at(c, z)) + 0.026 * out
                k.add(SAFETY, moved(block((0.075, 0.004, 0.055)), middle, math.atan2(way[1], way[0])))
                k.add(BARE, _heads([middle + 0.004 * out + s * 0.045 * way / np.linalg.norm(way) + (0, 0, h) for s in (1, -1) for h in (-0.03, 0.03)], out, 0.008, 0.006))
        k.solid(*sorted((x0 + c[0] * (foot + 0.03), x0 + c[0] * (foot - 0.16))), *sorted((c[1] * (foot + 0.03), c[1] * (foot - 0.16))), 0.2, 2.0)
    # The table, the drill, and what drives it from above
    k.add(IRON, _on_axis([(0, 0.21), (0.345, 0.21), (0.345, 0.25), (0.29, 0.28), (0.29, 0.40), (0.33, 0.41), (0.33, 0.455), (0.31, 0.465), (0.09, 0.465), (0.09, 0.44), (0, 0.44)], (x0, 0), 56))
    k.add(BARE, _heads(_circle_of((x0, 0, 0.465), 0.26, 10), (0, 0, 1), 0.016, 0.014), _heads(_circle_of((x0, 0, 0.25), 0.318, 12), (0, 0, 1), 0.013, 0.012))
    k.rod(SHINY, [(x0, 0, 0.20), (x0, 0, 2.10)], 0.052, 28)
    a = np.linspace(0, 8.6 * math.tau, 240)
    k.add(BARE, hw.sheet([[(x0 + r * math.cos(t), r * math.sin(t), 0.50 + 0.167 * t / math.tau) for r in (0.050, 0.11, 0.165)] for t in a], 0.007))
    k.slab(SIGNAL, x0 - 0.185, x0 + 0.185, -0.185, 0.185, 2.07, 2.33, 0.035)
    for s in (1, -1):
        k.add(SIGNAL, *(block((0.006, 0.19, 0.11), (x0 + s * u, 0, 2.20)) for u in (0.06, 0.13)), *(block((0.19, 0.006, 0.11), (x0, s * u, 2.20)) for u in (0.06, 0.13)))
        k.drum(IRON, (x0 + 0.11 * s, 0.09, 2.40), 0.062, 0.07, sides=28), k.add(IRON, *(ring(0.064, 0.004, (x0 + 0.11 * s, 0.09, z), 28, 6) for z in np.arange(2.35, 2.46, 0.022)))
    k.add(IRON, _on_axis([(0, 2.02), (0.165, 2.02), (0.165, 2.05), (0.12, 2.07), (0, 2.07)], (x0, 0), 40)), k.add(BARE, _heads(_circle_of((x0, 0, 2.05), 0.142, 8), (0, 0, 1), 0.012, 0.010))
    k.add(SHINY, hw.pipe([(x0, -0.05, 2.33), (x0, -0.05, 2.50), (x0 - 0.24, -0.05, 2.50), (x0 - 0.24, -0.05, 2.40)], 0.030, 0.09, 16))
    for i, (y, sag) in enumerate(((-0.05, 1.96), (0.06, 1.90), (0.12, 1.93))):
        k.add(HOSE, hw.pipe(hw.hanging([(x0 - 0.24, y, 2.42), (x0 - 0.30, 1.2 * y, 2.16), (x0 - 0.52, 2 * y, sag), (x0 - 0.86, 3 * y, 1.90), (x0 - 1.02, 3 * y, 1.78)], 8), 0.017 if i else 0.026, 0, 12))
    k.solid(x0 - 0.34, x0 + 0.34, -0.34, 0.34, 0.2, 0.47)
    k.solid(x0 - 0.12, x0 + 0.12, -0.12, 0.12, 0.47, 2.4)
    for s in (1, -1):  # winches
        y = s * 1.10
        _rope_on(k, ROPE, (x0, y, 0.50), 0.205, 0.50)
        k.drum(IRON, (x0, y, 0.50), 0.05, 0.60, "x", 24)
        for x in (x0 - 0.52, x0 + 0.52):
            k.add((GREY, SIGNAL)[s > 0], moved(turned([(0.05, -0.008), (0.250, -0.008), (0.250, 0.008), (0.215, 0.008), (0.210, 0.014), (0.10, 0.014), (0.09, 0.030), (0.05, 0.030)], 48), (x, y, 0.50), 0, math.copysign(math.pi / 2, x - x0)))
            k.add(BARE, _heads(_circle_of((x + math.copysign(0.014, x - x0), y, 0.50), 0.155, 8, "x"), (math.copysign(1, x - x0), 0, 0), 0.011, 0.008))
        for x in (x0 - 0.585, x0 + 0.585):
            k.slab(GUN, x - 0.030, x + 0.030, y - 0.10, y + 0.10, 0.21, 0.56, 0.02), k.slab(GUN, x - 0.034, x + 0.034, y - 0.20, y + 0.20, 0.21, 0.235)
        for dy, z in ((0.05, 0.42), (-0.05, 0.36)):
            k.add(HOSE, hw.pipe(hw.hanging([(x0 - 0.60, y + dy, z), (x0 - 0.72, y + dy, z + 0.02), (x0 - 0.86, 0.95 * y + dy, 0.62), (x0 - 0.97, 0.95 * y + dy, 0.70)], 6), 0.019, 0, 12))
        k.solid(x0 - 0.62, x0 + 0.62, y - 0.25, y + 0.25, 0.2, 0.75)
    for y in (-0.42, 0.42):  # lamps on the tower
        k.slab(IRON, x0 + 0.425, x0 + 0.51, y - 0.125, y + 0.125, 2.07, 2.23, 0.012), k.slab(IRON, x0 + 0.50, x0 + 0.532, y - 0.13, y + 0.13, 2.222, 2.232)
        k.add(LAMP_WARM, _slab(x0 + 0.508, x0 + 0.516, y - 0.108, y + 0.108, 2.088, 2.212))
        k.add(BARE, hw.pipe([(x0 + 0.45, y - 0.13, 2.15), (x0 + 0.45, y - 0.145, 2.15), (x0 + 0.45, y - 0.145, 2.02), (x0 + 0.45, y + 0.145, 2.02), (x0 + 0.45, y + 0.145, 2.15), (x0 + 0.45, y + 0.13, 2.15)], 0.006, 0.012, 8))
    k.glow((x0 + 0.95, 0.0, 2.05), 0.07, WARM_LIGHT, 34000)
    rng = np.random.default_rng(60)
    for a, far, r in zip(rng.uniform(0, math.tau, 34), rng.uniform(0.36, 0.62, 34), rng.uniform(0.012, 0.05, 34)):  # what the drill has brought up
        k.add(ICE, rock((r, r, 0.6 * r), (x0 + far * math.cos(a), far * math.sin(a), 0.21 + 0.35 * r), round(1e4 * r), 12))
    return k.piece("drill", 3.1, 3.0)


def ice_block() -> Piece:
    """They sawed it out of the ice shelf because something dark was in it. Now there is a hollow
    in it as big as a wardrobe, open towards -y. Centred."""
    k, rng = Kit(), np.random.default_rng(4)
    for y in (-1.02, 1.02):  # beams under it, and rails under them
        k.slab(PINE_DARK, -1.75, 1.75, y - 0.09, y + 0.09, 0.012, 0.15, 0.006)
    for x in (-1.40, 1.40):
        k.slab(IRON, x - 0.07, x + 0.07, -1.25, 1.25, 0.0, 0.012), k.slab(IRON, x - 0.004, x + 0.004, -1.25, 1.25, 0.012, 0.10), k.slab(IRON, x - 0.07, x + 0.07, -1.25, 1.25, 0.096, 0.108)
    deep = -0.10  # the back of the hollow
    big = chunk(-1.62, 1.60, deep + 0.12, 1.25, 0.13, 2.05, 1, 0.05), chunk(-1.67, -0.52, -1.21, deep + 0.25, 0.13, 1.96, 2, 0.06), chunk(0.50, 1.67, -1.18, deep + 0.25, 0.13, 2.02, 3, 0.07)
    joint = lambda p: np.abs(np.abs(p[:, 0]) - 1.05) < 0.30  # where one block stands before the other  # noqa: E731
    _fitted(k, old_ice(big[:1], 1, 1.0, 0.36, 0.42, 32, 0.016, seen=lambda p, m: (m[:, 2] > -0.7) & ((m[:, 1] > -0.7) | ~joint(p))))
    _fitted(k, old_ice(big[1:], 2, 1.0, 0.36, 0.42, 27, 0.016, seen=lambda p, m: (m[:, 2] > -0.7) & ((m[:, 1] < 0.7) | ~joint(p))))
    _fitted(k, old_ice([chunk(-0.74, 0.72, -0.98, deep + 0.3, 1.70, 2.07, 4, 0.06), chunk(-0.66, 0.62, 1.10, 1.41, 0.13, 1.42, 7, 0.10)], 1, 1.0, 0.36, 0.42, 18, seen=lambda p, m: (p[:, 1] < deep + 0.25) | (p[:, 1] > 1.15)))
    u, v = np.meshgrid(np.linspace(0.66, -0.66, 60), np.linspace(0.10, 1.80, 74), indexing="ij")  # what the sleeper has left: its bed, a head and two shoulders wide

    def lump(x, z, half, high, soft=3.0):
        return np.exp(-(np.hypot((u - x) / half, (v - z) / high) ** soft))

    bed = np.maximum.reduce([lump(0, 1.50, 0.15, 0.17), lump(0, 1.02, 0.36, 0.33), lump(0.13, 0.55, 0.15, 0.48), lump(-0.13, 0.55, 0.15, 0.48), lump(0.36, 0.86, 0.10, 0.36), lump(-0.36, 0.86, 0.10, 0.36)])
    crack = fine.folds(np.column_stack([u.ravel(), v.ravel(), 0 * u.ravel()]), 0.5, 5, 0.05).reshape(u.shape)
    grid = np.dstack([u, deep - 0.025 + 0.11 * bed + 0.018 * humps(np.column_stack([u.ravel(), v.ravel(), 0 * u.ravel()]), 0.45, 8).reshape(u.shape) + 0.010 * crack, v])
    v, f = _surface(grid, HOAR).mesh[:2]
    _fitted(k, _layered((v, f), 0.35 + 0.55 * humps(v, 0.30, 9, 4) - 0.9 * np.clip(crack.ravel(), 0, 1), DEEPER[5:], 0.6))
    top = lambda x, y: 0.050 * np.clip(1 - np.maximum(np.abs(x) / 1.58, np.abs(y - 0.55) / 0.68) ** 8, 0, 1) * (1 + 0.8 * _uneven(x, y, 0.5, 31)) - 0.016  # noqa: E731
    _fitted(k, [_drift(top, -1.60, 1.60, -0.16, 1.26, 0.05, RIME)], (0, 0, 2.040))
    for x0, x1, y0, y1, z1, clear, i in ((-0.92, -0.60, -1.63, -1.38, 0.18, 0.30, 41), (0.50, 0.75, -1.73, -1.51, 0.15, 0.46, 42), (-0.42, -0.31, -1.66, -1.57, 0.07, 0.40, 43), (0.84, 0.90, -1.52, -1.46, 0.045, 0.50, 44)):
        _fitted(k, old_ice([chunk(x0, x1, y0, y1, -0.01, z1 + 0.01, i, 0.30)], i, 0.4, clear, 0.30 if i == 41 else 0.12, 14))
    chips = rng.uniform(-1, 1, (60, 9, 3)) * (0.006 + 0.034 * rng.random((60, 1, 1)) ** 3) * (1, 0.8, 0.6)  # what the saw has left
    for i, chip in enumerate(chips):
        k.add(DEEPER[2 + i % 8]._replace(lay="upright") if i % 4 else ICICLES, moved(hull(chip), (rng.uniform(-1.5, 1.5), -1.28 - 0.42 * rng.uniform() ** 1.5, 0.5 * np.ptp(chip[:, 2])), rng.uniform(0, 6)))
    _blown(k, lambda x, y: 0.55 - np.maximum(np.abs(x) / 1.7, np.abs(y + 1.30) / 0.42) ** 4 + 0.55 * _uneven(x, y, 0.42, 33) - 0.25 * _uneven(x, y, 0.09, 34), -1.75, 1.75, -1.75, -0.86, 0.012, 0.030, 33, SLUSH)
    for x in (-1.12, 1.12):  # belts, and the beam on which it is lifted
        k.add(BELT, *(hw.folded(line, x - 0.030, x + 0.030, 0.004) for line in ([(1.272, 0.15), (1.272, 2.095), (0.40, 2.102), (0.030, 2.150)], [(-1.236, 0.15), (-1.236, 2.062), (-0.40, 2.076), (-0.030, 2.150)])))
        k.slab(IRON, x - 0.055, x + 0.055, -0.045, 0.045, 2.120, 2.160, 0.004)
        k.slab(IRON, x - 0.045, x + 0.045, -1.252, -1.236, 0.86, 1.00, 0.005), k.add(BARE, hw.pipe([(x - 0.03, -1.250, 0.90), (x - 0.03, -1.285, 0.93), (x + 0.03, -1.285, 0.93), (x + 0.03, -1.250, 0.90)], 0.005, 0.01, 8))
    k.slab(SAFETY, -1.22, 1.22, -0.022, 0.022, 2.105, 2.118), k.slab(SAFETY, -1.22, 1.22, -0.004, 0.004, 2.110, 2.146), k.slab(SAFETY, -1.22, 1.22, -0.022, 0.022, 2.140, 2.150)
    # A hand lamp, which somebody has left in it
    k.slab(BLACK, -0.030, 0.030, -0.665, -0.605, 0.0, 0.30, 0.010), k.slab(LAMP_COLD, -0.022, 0.022, -0.6685, -0.6645, 0.13, 0.285), k.add(BARE, hw.pipe([(-0.018, -0.635, 0.30), (-0.018, -0.635, 0.335), (0.018, -0.635, 0.335), (0.018, -0.635, 0.30)], 0.004, 0.012, 8))
    k.add(HOSE, hw.pipe(hw.hanging([(0.0, -0.61, 0.03), (0.10, -0.56, 0.008), (0.30, -0.80, 0.008), (0.16, -1.20, 0.008), (0.34, -1.62, 0.008), (0.10, -1.78, 0.008)], 9), 0.006, 0, 8))
    k.solid(-1.60, 1.58, deep, 1.25, 0, 2.05)
    k.solid(-1.70, -0.52, -1.22, deep, 0, 1.95)
    k.solid(0.50, 1.72, -1.20, deep, 0, 2.0)
    k.solid(-0.52, 0.50, -0.95, deep, 1.72, 2.05)
    k.solid(-0.60, 0.60, 1.25, 1.40, 0, 1.4)
    k.solid(-0.90, -0.60, -1.62, -1.38, 0, 0.18)
    k.solid(0.50, 0.74, -1.72, -1.52, 0, 0.15)
    k.glow((0, -0.72, 0.24), 0.05, (0.62, 0.86, 1.0), 12000)
    return k.piece("ice block", 3.5, 2.6)


def work_lamp(h=1.55) -> Piece:
    """Two floodlights on a stand, which shine along y."""
    k, names = Kit(), [f"flood_lights_standing_double_a_{part}" for part in ("bar", "cable", "handle_01", "handle_02", "light_01", "light_02", "stand", "support_01", "support_02")]
    for mesh, colour in scan("flood_lights", only=names, back=False):
        low, high = np.min(mesh[0], axis=0), np.max(mesh[0], axis=0)
        if low[2] > 1.4:  # one of the heads, which are a little smaller and closer to each other here
            s = 1 if low[0] > -0.047 else -1
            mesh = moved(scaled(moved(mesh, (-0.0485 - 0.2035 * s, -0.246, -1.57)), 0.82), (0.108 * s + 0.03, -0.01, h))
            colour = LAMP_WARM if high[2] - low[2] < 0.13 else colour
        else:
            mesh = scaled(moved(mesh, (0.047, -0.234, 0)), (0.56, 0.56, h / 1.55))
        _fitted(k, [Part(mesh, colour)])
    k.solid(-0.20, 0.20, -0.20, 0.20, 0, 0.30)
    k.solid(-0.05, 0.05, -0.05, 0.05, 0.30, h - 0.12)
    k.solid(-0.23, 0.23, -0.05, 0.06, h - 0.12, h + 0.09)
    k.glow((0, 0.28, h), 0.06, WARM_LIGHT, 38000)
    return k.piece("work lamp", 0.5, 0.5)


FREIGHT = {"P3": ("worn_metal_brick", "6c3529"), "P8": ("blue_metal_plate", "3a4853")}


def container(mark="P8", opened=False, long=3.4) -> Piece:
    """A box for freight. An open one has lost its doors and can be driven into, along -y."""
    k, w, h = Kit(), 2.24, 2.24
    name, code = FREIGHT[mark]
    colour, inside = real(name, code, wide=2.1, lay="upright", rough=0.55), real(name, code, wide=1.7, lay="upright", rough=0.6)

    def walled(start, end, low, high):
        """Sheet metal with folds, as a line seen from above: places along it, and how far out."""
        count = max(2, round((end - start) / 0.275))
        step = (end - start) / count
        line = [(start + step * (i + t), out) for i in range(count) for t, out in ((0.0, 0.0), (0.25, 0.0), (0.50, 1.0), (0.75, 1.0))]
        return [(a, low + (high - low) * out) for a, out in [*line, (end, 0.0)]]

    def on_folds(mesh, line, s):
        """What is painted on such a side follows its folds."""
        found = []
        for (a, p), (b, q) in zip(line, line[1:]):
            v, f = _kept(Part(mesh, colour), mesh[0][:, 1] - a).mesh
            v, f = _kept(Part((v, f), colour), b - v[:, 1]).mesh
            found.append((np.column_stack([p + (q - p) * (v[:, 1] - a) / (b - a) + 0.003 * s, v[:, 1:]]), f))
        return join(*(found_ for found_ in found if len(found_[1])))

    for s in (1, -1):
        line = walled(0.05, long - 0.10, s * (w / 2 - 0.012), s * (w / 2 + 0.022))
        k.add(colour, hw.sheet([[(x, y, z) for y, x in line] for z in (0.14, h - 0.09)], 0.002))
        for y in (0.045, long - 0.045):
            k.slab(inside, *sorted((s * (w / 2 - 0.055), s * (w / 2 + 0.030))), y - 0.045, y + 0.045, 0.10, h - 0.10, 0.006)
        for z0, z1 in ((0.03, 0.15), (h - 0.10, h - 0.02)):
            k.slab(inside, *sorted((s * (w / 2 - 0.04), s * (w / 2 + 0.028))), 0.05, long - 0.05, z0, z1)
        for y in (0.080, long - 0.080):  # the cast corners by which cranes hold it
            for z in (0.055, h - 0.055):
                k.slab(IRON, *sorted((s * (w / 2 - (0.075 if opened else 0.125)), s * (w / 2 + 0.035))), y - 0.085, y + 0.085, z - 0.055, z + 0.055, 0.008)
                a = np.linspace(0, math.tau, 20, endpoint=False)
                k.add(GAP, moved(flat(np.column_stack([0.050 * np.cos(a), z + 0.030 * np.sin(a)]), 0.0005), (s * (w / 2 + 0.035), y, 0), -s * math.pi / 2))
        k.add(WHITE, *(on_folds(moved(_marked(text, high), (0, long * 0.64, z), -s * math.pi / 2), line, s) for text, high, z in ((mark, 0.36, 1.50), ("POLAR 22 G1", 0.075, 1.20))))
    line = walled(-w / 2 + 0.05, w / 2 - 0.05, 0.008, -0.022)
    k.add(colour, hw.sheet([[(x, y, z) for x, y in line] for z in (0.14, h - 0.09)], 0.002))
    for z0, z1 in ((0.03, 0.15), (h - 0.10, h - 0.02)):
        k.slab(inside, -w / 2 + 0.05, w / 2 - 0.05, -0.020, 0.050, z0, z1)
    k.add(inside, hw.sheet([[(x, y, h - 0.030 - 0.012 * out) for y, out in walled(0.05, long - 0.10, 0.0, 1.0)] for x in (-w / 2, w / 2)], 0.002))
    k.slab(inside, -w / 2 + 0.04, w / 2 - 0.04, long - 0.085, long - 0.005, h - 0.115, h - 0.005, 0.006)
    if opened:
        for i, x in enumerate(np.arange(-w / 2 + 0.05, w / 2 - 0.10, 0.268)):
            k.slab(real("plywood", ("77603f", "6c5537", "80684a")[i % 3], rough=0.7, wide=1.1), x + 0.0015, x + 0.2665, 0.05, long, 0, 0.004)
        k.add(BARE, _heads([(x + dx, y, 0.004) for x in np.arange(-w / 2 + 0.05, w / 2 - 0.10, 0.268) for dx in (0.05, 0.22) for y in np.arange(0.25, long, 0.60)], (0, 0, 1), 0.007, 0.0012))
        k.solid(-w / 2 - 0.03, -w / 2 + 0.05, 0, long, 0, h), k.solid(w / 2 - 0.05, w / 2 + 0.03, 0, long, 0, h), k.solid(-w / 2, w / 2, -0.03, 0.05, 0, h)
        k.slab(GREY, -0.062, 0.062, 1.16, 2.04, h - 0.072, h - 0.050, 0.006)
        for x in (-0.028, 0.028):
            k.drum(LAMP_WARM, (x, 1.60, h - 0.090), 0.013, 0.40, "y", 16), k.slab(GREY, x - 0.017, x + 0.017, 1.175, 1.200, h - 0.108, h - 0.064), k.slab(GREY, x - 0.017, x + 0.017, 2.000, 2.025, h - 0.108, h - 0.064)
        k.add(HOSE, hw.pipe([(0, 1.16, h - 0.05), (0, 0.5, h - 0.05), (0, 0.064, h - 0.05), (0, 0.064, 1.20)], 0.007, 0.03, 8)), k.slab(GREY, -0.045, 0.045, 0.050, 0.078, 1.08, 1.22, 0.008)
        k.glow((0, 1.7, h - 0.28), 0.06, WARM_LIGHT, 30000)
    else:
        y = long - 0.055
        k.slab(colour, -w / 2 + 0.06, w / 2 - 0.06, 0.06, long - 0.06, 0.93, 0.99)  # from above it shall not look empty
        for s in (1, -1):
            x0, x1 = sorted((s * 0.006, s * (w / 2 - 0.062)))
            k.add(colour, hw.sheet([[(x, q, z) for x, q in walled(x0 + 0.06, x1 - 0.06, y - 0.024, y + 0.004)] for z in (0.17, h - 0.17)], 0.002))
            for a, b, c, d in ((x0, x0 + 0.065, 0.10, h - 0.12), (x1 - 0.065, x1, 0.10, h - 0.12), (x0, x1, 0.10, 0.19), (x0, x1, h - 0.21, h - 0.12)):
                k.slab(inside, a, b, y - 0.026, y + 0.026, c, d, 0.004)
            for x in (s * 0.32, s * 0.80):  # the bars that lock it
                k.rod(BARE, [(x, long + 0.004, 0.09), (x, long + 0.004, h - 0.10)], 0.0165, 18)
                for z in (0.115, h - 0.135):
                    k.slab(IRON, x - 0.045, x + 0.045, y + 0.026, long + 0.022, z - 0.024, z + 0.024, 0.006)
                for z in (0.45, 1.02, 1.66):
                    k.slab(IRON, x - 0.040, x + 0.040, y + 0.024, long - 0.010, z - 0.030, z + 0.030, 0.004), k.add(IRON, moved(ring(0.022, 0.006, sides=20, around=8), (x, long + 0.004, z)))
                k.add(BARE, moved(block((0.150, 0.004, 0.017)), (x - s * 0.145, long + 0.024, 1.13), 0, 0.0)), k.slab(IRON, x - 0.022, x + 0.022, long + 0.002, long + 0.030, 1.105, 1.155, 0.004)
                k.slab(IRON, *sorted((x - s * 0.245, x - s * 0.295)), y + 0.004, long + 0.034, 1.085, 1.150, 0.004)
            for z in (0.35, 0.90, 1.45, 1.95):
                k.drum(IRON, (s * (w / 2 - 0.035), long - 0.004, z), 0.014, 0.050, sides=14), k.slab(IRON, *sorted((s * (w / 2 - 0.035), s * (w / 2 - 0.125))), y + 0.026, y + 0.032, z - 0.035, z + 0.035)
        k.slab(HOSE, -0.007, 0.007, y - 0.02, y + 0.022, 0.10, h - 0.12)
        k.add(WHITE, _marked(mark, 0.24, (0.56, long - 0.028, 1.62)), _marked("22 G1", 0.075, (0.56, long - 0.028, 1.42)), *(_marked(text, 0.034, (0.56, long - 0.028, 0.80 - 0.052 * i)) for i, text in enumerate(("MAX GROSS 24000 KG", "TARE 2150 KG", "CU CAP 33 M3"))))
        k.add(HAZARD, flat([(-0.66, 1.54), (-0.46, 1.54), (-0.56, 1.72)], long - 0.028)), _flash(k, -0.56, 1.595, long - 0.0272, 0.62)
        k.solid(-w / 2 - 0.03, w / 2 + 0.03, -0.03, long + 0.04, 0, h)
    return k.piece("container", w + 0.06, long)


def vessels(texts=("N2", "O2")) -> Piece:
    """Two tanks as high as the hall, white with cold."""
    k, w, d = Kit(), 2.40, 1.16
    y, r = 0.58, 0.49
    dish = np.linspace(0, math.pi / 2, 9)
    for x, code, text, seed in zip((-0.60, 0.60), ("c6c9c5", "87969b"), texts, (1, 2)):
        colour = real("weathered_pvc_tank", code, rough=0.42, wide=2.0)
        low = [(max(r * math.sin(a), 0.001), 0.44 - 0.17 * math.cos(a)) for a in dish]
        high = [(max(r * math.sin(a), 0.001), 1.92 + 0.19 * math.cos(a)) for a in dish[::-1]]
        body = [_surface(_lathed([*low, *high], 72), colour, True)]
        _fitted(k, body, (x, y, 0))
        for a in np.arange(4) * math.pi / 2 + math.pi / 4:
            c, s = math.cos(a), math.sin(a)
            k.add(GUN, forms.beam((x + 0.40 * c, y + 0.40 * s, 0.0), (x + 0.40 * c, y + 0.40 * s, 0.62), 0.075), moved(block((0.075, 0.075, 0.006)), (x + 0.40 * c, y + 0.40 * s, 0.006), a), moved(block((0.030, 0.090, 0.10)), (x + 0.455 * c, y + 0.455 * s, 0.60), a))
            k.add(BARE, _heads([(x + 0.40 * c + p, y + 0.40 * s + q, 0.012) for p in (-0.05, 0.05) for q in (-0.05, 0.05)], (0, 0, 1), 0.010, 0.012))
        # The hole by which one gets in, and what is written on it
        k.drum(colour, (x, y + r - 0.075, 0.86), 0.150, 0.045, "y", 40), k.add(GUN, moved(turned([(0, 0), (0.172, 0), (0.172, 0.016), (0.150, 0.022), (0, 0.030)], 40), (x, y + r - 0.029, 0.86), *TURNS["y"]))
        k.add(BARE, _heads(_circle_of((x, y + r - 0.011, 0.86), 0.156, 14, "y"), (0, 1, 0), 0.011, 0.010))
        k.add(BLACK, forms.printed(moved(_marked(text, 0.20, thick=0.17), (x, 0, 1.50)), moved(_solid_of(r, 1.5), (x, y, 0))))
        _manometer(k, x + 0.20, y + r - 0.030, 1.20, 0.055, 0.8 - seed), k.rod(BARE, [(x + 0.20, y + 0.40, 1.20), (x + 0.20, y + r - 0.02, 1.20)], 0.012, 14)
        k.slab(DIAL, x - 0.27, x - 0.11, y + 0.445, y + 0.449, 1.12, 1.24), k.add(BLACK, *(flat([(x - 0.255, z), (x - 0.125 - 0.02 * (i % 2), z), (x - 0.125 - 0.02 * (i % 2), z + 0.007), (x - 0.255, z + 0.007)], y + 0.4496) for i, z in enumerate((1.135, 1.152, 1.169, 1.186, 1.203))))
        k.add(BARE, hw.pipe([(x, y, 2.09), (x, y, 2.40), (x, 0.0, 2.40)], 0.040, 0.10, 18)), _coupling(k, (x, y, 2.17), "z", 0.040), _coupling(k, (x, 0.22, 2.40), "y", 0.040)
        k.add(SHINY, hw.pipe([(x - 0.22, y, 2.05), (x - 0.22, y, 2.16)], 0.016, 0, 14)), k.add(RED, cylinder(0.026, 0.030, (x - 0.22, y, 2.18), 18))
        rng = np.random.default_rng(seed)
        for a in np.arange(26) * math.tau / 26 + rng.uniform(0, 0.1, 26):  # frost hangs from below it
            long = rng.uniform(0.02, 0.11)
            k.add(ICE, moved(cylinder(0.0015, long / 2, sides=8, top_radius=rng.uniform(0.006, 0.013)), (x + 0.43 * math.cos(a), y + 0.43 * math.sin(a), 0.375 - long / 2)))
        k.solid(x - 0.46, x + 0.46, y - 0.46, y + 0.46, 0, 2.12)
    line = [(-0.60, y + 0.10, 0.30), (-0.60, y + 0.10, 0.20), (-0.60, y + 0.54, 0.28), (0.60, y + 0.54, 0.28), (0.60, y + 0.10, 0.20), (0.60, y + 0.10, 0.30)]
    k.add(BARE, hw.pipe(line, 0.036, 0.07, 18))
    for x in (-0.34, 0.34):
        _coupling(k, (x, y + 0.54, 0.28), "x", 0.036)
    k.add(GUN, moved(turned([(0, -0.10), (0.050, -0.10), (0.050, -0.07), (0.078, -0.03), (0.078, 0.03), (0.050, 0.07), (0.050, 0.10), (0, 0.10)], 28), (0, y + 0.54, 0.28), *TURNS["x"]), _on_axis([(0, 0.30), (0.050, 0.30), (0.036, 0.35), (0.036, 0.37), (0, 0.37)], (0, y + 0.54), 24))
    k.rod(SHINY, [(0, y + 0.54, 0.36), (0, y + 0.54, 0.47)], 0.010, 12)
    k.add(RED, ring(0.085, 0.009, (0, y + 0.54, 0.462), 36, 10), *(moved(block((0.080, 0.007, 0.005)), (0, y + 0.54, 0.462), a) for a in (0.3, 0.3 + math.pi / 3, 0.3 + 2 * math.pi / 3)), cylinder(0.018, 0.010, (0, y + 0.54, 0.462), 16))
    k.solid(-0.62, 0.62, y + 0.40, y + 0.61, 0.0, 0.48)
    return k.piece("vessels", w, d)


def _solid_of(radius: float, high: float) -> Mesh:
    """Points all over an upright drum, on which letters can be laid."""
    return cylinder(radius, high / 2, (0, 0, high / 2), 8)


def pump_station() -> Piece:
    """Pumps before a wall of valves and gauges, higher than a man."""
    k, w, d = Kit(), 2.10, 1.00
    green, cast = enamel("4b6561", 0.45), enamel("3a4346", 0.5)
    for a, b, c, e in ((-w / 2, w / 2, 0, 0.07), (-w / 2, w / 2, d - 0.07, d), (-w / 2, -w / 2 + 0.07, 0, d), (w / 2 - 0.07, w / 2, 0, d)):
        k.slab(IRON, a, b, c, e, 0, 0.110, 0.004)
    k.slab(TREAD, -w / 2 + 0.005, w / 2 - 0.005, 0.005, d - 0.005, 0.108, 0.118)
    k.slab(PLATE, -w / 2, w / 2, 0, 0.028, 0.118, 1.80), k.slab(PLATE, -w / 2, w / 2, 0, 0.085, 1.780, 1.800)
    for s in (1, -1):
        k.slab(PLATE, *sorted((s * w / 2, s * (w / 2 - 0.004))), 0, 0.085, 0.118, 1.80)
    k.add(BARE, _heads([(x, 0.028, z) for x in np.linspace(-1.0, 1.0, 9) for z in (0.16, 0.86, 1.745)], (0, 1, 0), 0.008, 0.005))
    for i, (x, colour) in enumerate(((-0.55, enamel("43535c", 0.42)), (0.55, SIGNAL))):
        k.slab(IRON, x - 0.37, x + 0.38, 0.47, 0.77, 0.118, 0.205, 0.006)
        for dx in (-0.30, -0.02):
            k.slab(colour, x + dx - 0.022, x + dx + 0.022, 0.50, 0.74, 0.205, 0.32), k.add(BARE, _heads([(x + dx, y, 0.206) for y in (0.485, 0.755)], (0, 0, 1), 0.012, 0.014))
        _electric(k, colour, (x - 0.16, 0.62, 0.40), 0.38, 0.135)
        k.add(SAFETY, moved(hw.cover([(0.082, 0.0), (0.082, 0.135)], -30, 210, 0.002), (x + 0.02, 0.62, 0.40), *TURNS["x"])), k.drum(BARE, (x + 0.09, 0.62, 0.40), 0.024, 0.11, "x", 20)
        housing = [(0, -0.060), (0.085, -0.060), (0.10, -0.048), (0.155, -0.040), (0.180, -0.018), (0.180, 0.018), (0.155, 0.040), (0.10, 0.048), (0.085, 0.060), (0, 0.060)]
        k.add(cast, moved(turned(housing, 48), (x + 0.26, 0.62, 0.40), *TURNS["x"])), k.slab(cast, x + 0.225, x + 0.295, 0.52, 0.72, 0.205, 0.30, 0.01)
        k.add(BARE, _heads(_circle_of((x + 0.302, 0.62, 0.40), 0.150, 12, "x"), (1, 0, 0), 0.008, 0.010))
        k.drum(cast, (x + 0.345, 0.62, 0.40), 0.052, 0.045, "x", 28), _coupling(k, (x + 0.385, 0.62, 0.40), "x", 0.052, cast)
        k.add(green, hw.pipe([(x + 0.26, 0.62, 0.52), (x + 0.26, 0.62, 1.02), (x + 0.26, 0.22, 1.02)], 0.050, 0.10, 24))
        _coupling(k, (x + 0.26, 0.62, 0.625), "z", 0.050), _coupling(k, (x + 0.26, 0.62, 0.895), "z", 0.050), _coupling(k, (x + 0.26, 0.36, 1.02), "y", 0.050)
        k.add(cast, _on_axis([(0, 0.66), (0.060, 0.66), (0.086, 0.70), (0.086, 0.82), (0.060, 0.86), (0, 0.86)], (x + 0.26, 0.62), 32), moved(turned([(0, 0), (0.060, 0), (0.060, 0.070), (0.030, 0.095), (0.026, 0.13), (0, 0.13)], 28), (x + 0.26, 0.62, 0.76), *TURNS["y"]))
        _valve_wheel(k, (x + 0.26, 0.775, 0.76), "y", 0.090)
        k.add(HOSE, hw.pipe(hw.hanging([(x - 0.105, 0.62, 0.570), (x - 0.06, 0.55, 0.585), (x - 0.03, 0.34, 0.50), (x - 0.03, 0.12, 0.62), (x - 0.03, 0.03, 0.70)], 7), 0.010, 0, 10))
        k.add(WHITE, _marked(f"PUMP {i + 1}", 0.060, (x - 0.02, d + 0.0006, 0.060)))
    k.add(green, hw.pipe([(-w / 2 + 0.07, 0.20, 1.02), (w / 2 - 0.07, 0.20, 1.02)], 0.064, 0, 32))
    for s in (1, -1):
        _coupling(k, (s * (w / 2 - 0.075), 0.20, 1.02), "x", 0.064)
    for i, x in enumerate((-0.80, -0.25, 0.30, 0.85)):
        k.add(green, hw.pipe([(x, 0.20, 1.06), (x, 0.20, 1.63), (x, 0.02, 1.63)], 0.030, 0.07, 20)), _coupling(k, (x, 0.20, 1.155), "z", 0.030), _coupling(k, (x, 0.20, 1.465), "z", 0.030)
        k.add(cast, _on_axis([(0, 1.215), (0.034, 1.215), (0.054, 1.245), (0.054, 1.355), (0.034, 1.385), (0, 1.385)], (x, 0.20), 28)), k.drum(cast, (x, 0.255, 1.30), 0.026, 0.030, "y", 22)
        _valve_wheel(k, (x, 0.318, 1.30), "y", 0.064, SAFETY)
        k.add(BARE, _on_axis([(0.031, 1.10), (0.052, 1.10), (0.052, 1.118), (0.031, 1.118)], (x, 0.20), 24))
        if i < 3:
            _manometer(k, x + 0.275, 0.028, 1.50, 0.070, (0.5, -0.8, 1.2)[i])
    k.slab(BLACK, -0.62, 0.62, 0.028, 0.036, 1.675, 1.735, 0.003), _pilot_lamps(k, -0.57, 0.57, 1.705, 0.036, 15, 9)
    k.solid(-w / 2, w / 2, 0, d, 0, 0.62)
    k.solid(-w / 2, w / 2, 0, 0.36, 0.62, 1.80)
    k.solid(-0.40, -0.18, 0.30, 0.78, 0.62, 1.10), k.solid(0.70, 0.92, 0.30, 0.78, 0.62, 1.10)
    return k.piece("pumps", w, d)


def _wooden_box(k: Kit, x0, x1, y0, y1, z0, z1, boards, frame, text="", seed=0, planks=True, sides="nsew") -> None:
    """A box for freight: boards that lie one on the other, held by battens which are nailed on."""
    rng, t = np.random.default_rng(seed), 0.018
    if planks:
        count = max(3, round((z1 - z0) / 0.125))
        step = (z1 - z0 - 0.02) / count
        for i in range(count):
            shade = boards._replace(**{c: getattr(boards, c) * s for s in (rng.uniform(0.86, 1.10),) for c in ("red", "green", "blue")})
            k.slab(shade, x0, x1, y0, y1, z0 + step * i + 0.001, z0 + step * (i + 1) - 0.001)
        k.slab(boards, x0 - 0.004, x1 + 0.004, y0 - 0.004, y1 + 0.004, z1 - 0.02, z1)
    else:
        k.slab(boards, x0, x1, y0, y1, z0, z1)
    nails = []
    for name, at, yaw, half in (("n", ((x0 + x1) / 2, y1), 0.0, (x1 - x0) / 2), ("s", ((x0 + x1) / 2, y0), math.pi, (x1 - x0) / 2), ("e", (x1, (y0 + y1) / 2), -math.pi / 2, (y1 - y0) / 2), ("w", (x0, (y0 + y1) / 2), math.pi / 2, (y1 - y0) / 2)):
        if name not in sides:
            continue
        part, h = [], z1 - z0
        for a in (-half + 0.045, half - 0.045):
            part.append(_slab(a - 0.045, a + 0.045, 0, t, z0 + 0.092, z1 - 0.092))
        for b in (z0 + 0.046, z1 - 0.046):
            part.append(_slab(-half, half, 0, t, b - 0.045, b + 0.045))
        long, lean = math.hypot(2 * half - 0.18, h - 0.18), math.atan2(h - 0.18, 2 * half - 0.18)
        part.append(moved(block((long / 2 - 0.03, t / 2 - 0.001, 0.043)), (0, t / 2 - 0.001, (z0 + z1) / 2), 0, lean if (seed + len(name)) % 2 else -lean))
        k.add(frame, *(moved(mesh, (*at, 0), yaw) for mesh in part))
        nails += [hw.put(cylinder(0.0045, 0.0008, sides=8), moved((np.array([(a, t, b)]), np.zeros((0, 3), int)), (*at, 0), yaw)[0][0], (-math.sin(yaw), math.cos(yaw), 0)) for a in (-half + 0.03, -half + 0.065, half - 0.065, half - 0.03) for b in (z0 + 0.028, z0 + 0.062, z1 - 0.062, z1 - 0.028)]
        if text and name in "ns":
            high = min(0.11, 0.62 * half / (0.16 * len(text)) * 0.32)
            k.add(LINEN, moved(_slab(-0.17, 0.17, t, t + 0.0012, (z0 + z1) / 2 - 0.09, (z0 + z1) / 2 + 0.09), (*at, 0), yaw))
            k.add(BLACK, moved(moved(_marked(text, min(0.085, 0.29 / (0.72 * len(text)))), (0, t + 0.0018, (z0 + z1) / 2 + 0.022)), (*at, 0), yaw), moved(moved(_marked("STATION 8  KEEP DRY", 0.017), (0, t + 0.0018, (z0 + z1) / 2 - 0.055)), (*at, 0), yaw))
    k.add(IRON, *nails)


PINE, PINE_DARK = real("rough_wood", "8a6d4a", rough=0.75, wide=0.9), real("rough_wood", "6b5238", rough=0.75, wide=0.9)
DRAB, DRAB_DARK = real("painted_wood_grey", "71766a", rough=0.7), real("peeling_wood_olive", "585b4b", rough=0.7)
CHIPS, SLATE, SLATE_DARK = real("oriented_strand_board", "a5855a", rough=0.7, wide=1.6), real("painted_wood_grey", "56636a", rough=0.7), real("painted_wood_grey", "3d474c", rough=0.7)


def _plastic_case(k: Kit, colour, x0, x1, y0, y1, z0, z1, text="", latches=2) -> None:
    """A case of moulded plastic: ribs all around, a lid, latches and a handle in front."""
    lid = z1 - 0.28 * (z1 - z0)
    k.slab(colour, x0, x1, y0, y1, z0, lid - 0.006, 0.030), k.slab(colour, x0, x1, y0, y1, lid + 0.006, z1, 0.030)
    k.slab(BLACK, x0 + 0.006, x1 - 0.006, y0 + 0.006, y1 - 0.006, lid - 0.008, lid + 0.008, 0.024)
    for a, b in ((lid - 0.034, lid - 0.008), (lid + 0.008, lid + 0.034)):
        k.slab(colour, x0 - 0.011, x1 + 0.011, y0 - 0.011, y1 + 0.011, a, b, 0.036)
    for a, b in ((z0 + 0.02, lid - 0.034), (lid + 0.034, z1 - 0.02)):
        for x in np.linspace(x0 + 0.07, x1 - 0.07, max(2, round((x1 - x0) / 0.19))):
            k.slab(colour, x - 0.013, x + 0.013, y0 - 0.009, y1 + 0.009, a, b, 0.007)
        for y in np.linspace(y0 + 0.09, y1 - 0.09, max(2, round((y1 - y0) / 0.21))):
            k.slab(colour, x0 - 0.009, x1 + 0.009, y - 0.013, y + 0.013, a, b, 0.007)
    for x in np.linspace(x0, x1, latches + 2)[1:-1]:
        k.slab(BLACK, x - 0.038, x + 0.038, y1 + 0.006, y1 + 0.022, lid - 0.075, lid + 0.050, 0.007), k.slab(BARE, x - 0.030, x + 0.030, y1 + 0.020, y1 + 0.026, lid - 0.055, lid - 0.045)
    x, z = (x0 + x1) / 2, z0 + 0.60 * (lid - z0)
    k.add(BLACK, hw.pipe([(x - 0.075, y1 + 0.004, z), (x - 0.075, y1 + 0.022, z), (x + 0.075, y1 + 0.022, z), (x + 0.075, y1 + 0.004, z)], 0.008, 0.012, 10))
    if text:
        k.add(WHITE, _marked(text, 0.075, (x, y1 + 0.0098, z0 + 0.24 * (lid - z0))))


def crates(seed=0) -> Piece:
    """Freight, higher than one can look over, and lower on one side."""
    k = Kit()
    boards, frame = (PINE, PINE_DARK) if seed % 2 == 0 else (DRAB, DRAB_DARK)
    _wooden_box(k, -0.892, 0.052, 0.008, 0.952, 0, 0.86, boards, frame, "FRAGILE" if seed % 2 else "ICE LAB", seed)
    _plastic_case(k, (enamel("46535a"), enamel("4b5647"), enamel("67432f"))[seed % 3], -0.83, -0.01, 0.06, 0.865, 0.862, 1.68, f"P8-{seed + 1}")
    _plastic_case(k, SIGNAL, 0.15, 0.91, 0.07, 0.868, 0, 0.60, "P8")
    k.slab(GREY, 0.20, 0.62, 0.10, 0.38, 0.60, 0.855, 0.02), k.slab(RED, 0.196, 0.624, 0.225, 0.255, 0.601, 0.859, 0.004)  # a box for tools, with its strap
    k.slab(BLACK, 0.33, 0.49, 0.378, 0.390, 0.70, 0.74, 0.004)
    k.solid(-0.91, 0.07, -0.01, 0.97, 0, 0.86), k.solid(-0.84, 0.0, 0.05, 0.89, 0.86, 1.68)
    k.solid(0.14, 0.92, 0.06, 0.89, 0, 0.60), k.solid(0.20, 0.62, 0.10, 0.38, 0.60, 0.86)
    k.spot(0.56, 0.68, 0.60, "small")
    return k.piece("freight", 1.84, 0.98)


def stacked(seed=0) -> Piece:
    """Four boxes, two on two. Nobody looks over them."""
    k = Kit()
    kinds = (PINE, PINE_DARK, True), (DRAB, DRAB_DARK, True), (CHIPS, PINE_DARK, False), (SLATE, SLATE_DARK, True)
    for i, (x, z) in enumerate(((-0.52, 0.0), (0.52, 0.0), (-0.49, 0.90), (0.55, 0.90))):
        boards, frame, planks = kinds[(i + seed) % 4]
        _wooden_box(k, x - 0.478, x + 0.478, 0.040, 0.980, z + 0.004, z + 0.89, boards, frame, ("P8", "DRILL", "ICE LAB", "FOOD")[(i + 2 * seed) % 4], 10 * seed + i, planks)
    k.solid(-1.02, 1.05, 0.015, 1.005, 0, 1.79)
    return k.piece("boxes", 2.08, 1.02)


DRUMS = {"red": ("Barrel_01", "76291f"), "blue": ("barrel_03", None), "yellow": ("barrel_03", "97712c"), "grey": ("barrel_03", "767c80"), "rust": ("barrel_stove", None)}


def barrels(colours=("red", "blue", "red", "yellow")) -> Piece:
    """Drums of fuel on a pallet. Where None is, one is missing."""
    k, rng = Kit(), np.random.default_rng(len(colours[0] or ""))
    for x in (-0.55, 0.0, 0.55):
        k.slab(PINE_DARK, x - 0.05, x + 0.05, 0.0, 1.22, 0, 0.018)
        for y in (0.07, 0.61, 1.15):
            k.slab(PINE_DARK, x - 0.05, x + 0.05, y - 0.07, y + 0.07, 0.018, 0.074)
        k.slab(PINE, x - 0.05, x + 0.05, 0.0, 1.22, 0.074, 0.094)
    rows = np.linspace(0.055, 1.165, 9)
    for i, y in enumerate(rows):
        k.slab((PINE, PINE_DARK)[i in (2, 5)], -0.61, 0.61, y - 0.055, y + 0.055, 0.095, 0.115)
    k.add(IRON, *(cylinder(0.005, 0.0006, (x + d, y, 0.1152), 8) for x in (-0.55, 0.0, 0.55) for d in (-0.025, 0.025) for y in rows))
    for (sx, sy), colour in zip(((-1, -1), (1, -1), (-1, 1), (1, 1)), colours):
        if colour is None:
            continue
        x, y = sx * 0.30, 0.61 + sy * 0.30
        name, code = DRUMS[colour]
        _fitted(k, scan(name, (0.585, 0.585, 0.885), turn=float(rng.uniform(-60, 60)) if name != "Barrel_01" else float(rng.uniform(-25, 25)), back=False, tint=code), (x, y, 0.115))
        k.solid(x - 0.27, x + 0.27, y - 0.27, y + 0.27, 0, 1.0)
    k.solid(-0.61, 0.61, 0, 1.22, 0, 0.115)
    return k.piece("barrels", 1.24, 1.24)


def big_fan() -> Piece:
    """It blows the warm air of the hall outside."""
    k, z, r = Kit(), 1.36, 0.86
    a = np.linspace(0, math.tau, 65)
    c, s = np.cos(a), np.sin(a)
    square = 1.02 / np.maximum(np.abs(c), np.abs(s))
    k.add(GUN, hw.sheet([np.column_stack([q * c, np.full(65, 0.100), z + q * s]) for q in (np.full(65, r + 0.02), square)], 0.003))
    for x0, x1, z0, z1 in ((-1.02, 1.02, z - 1.02, z - 1.014), (-1.02, 1.02, z + 1.014, z + 1.02), (-1.02, -1.014, z - 1.02, z + 1.02), (1.014, 1.02, z - 1.02, z + 1.02)):
        k.slab(GUN, x0, x1, 0, 0.101, z0, z1)
    k.add(SAFETY, moved(turned([(r, -0.09), (r + 0.004, -0.09), (r + 0.006, 0.0), (r + 0.030, 0.035), (r + 0.060, 0.042), (r + 0.060, 0.050), (r + 0.026, 0.045), (r, 0.004)], 72), (0, 0.100, z), *TURNS["y"]))
    k.add(BARE, _heads([(q * t, 0.1015, z + u) for q in (-0.96, 0.96) for t in (1,) for u in (-0.96, -0.32, 0.32, 0.96)] + [(u, 0.1015, z + q) for q in (-0.96, 0.96) for u in (-0.32, 0.32)], (0, 1, 0), 0.012, 0.009))
    k.add(GAP, disc(r, (0, 0.003, z), 48))
    for up in np.arange(-0.91, 0.85, 0.13):  # flaps that the wind closes when it stands still
        k.add(GREY, hw.folded([(0.006, z + up + 0.125), (0.030, z + up + 0.012), (0.030, z + up)], -0.95, 0.95, 0.002))
    for turn in np.arange(6) * math.tau / 6 + 0.2:
        rows = []
        for far, chord, pitch in ((0.14, 0.20, 0.95), (0.30, 0.27, 0.80), (0.50, 0.32, 0.62), (0.68, 0.34, 0.50), (0.78, 0.31, 0.45), (0.825, 0.20, 0.43)):
            t = np.linspace(-0.5, 0.5, 7)
            rows.append(np.column_stack([chord * t * math.cos(pitch) + 0.10 * (far / r) ** 2, 0.185 + chord * t * math.sin(pitch) + 0.035 * (1 - 4 * t**2), np.sqrt(np.maximum(far**2 - (chord * t * math.cos(pitch)) ** 2, 0.01))]))
        k.add(BARE, moved(hw.sheet(rows, 0.005), (0, 0, z), 0, turn))
    k.add(GUN, moved(turned([(0, -0.09), (0.165, -0.09), (0.165, 0.045), (0.150, 0.085), (0.10, 0.115), (0, 0.125)], 48), (0, 0.185, z), *TURNS["y"]))
    out = lambda q: 0.335 - 0.165 * (q / 0.90) ** 12  # noqa: E731  (how far its guard stands before the wall)
    k.add(BARE, *(moved(ring(q, 0.003, sides=72, around=6), (0, out(q), z), *TURNS["y"]) for q in np.linspace(0.10, 0.90, 14)))
    k.add(BARE, *(hw.pipe([*((q * math.cos(t), out(q) - 0.004, z + q * math.sin(t)) for q in np.linspace(0.10, 0.90, 14)), (0.905 * math.cos(t), 0.146, z + 0.905 * math.sin(t))], 0.0045, 0, 8) for t in np.arange(8) * math.pi / 4 + math.pi / 8))
    for s in (-1, 1):
        k.add(IRON, _angle_iron((s * 0.90, 0.02, 0), (s * 0.90, 0.02, z - 1.0), (-s, 0, 0), (0, 1, 0), 0.08, 0.008), _angle_iron((s * 0.90, 0.28, 0.01), (s * 0.90, 0.09, z - 0.98), (-s, 0, 0), (0, -1, 0), 0.05, 0.006))
        k.slab(IRON, *sorted((s * 0.78, s * 0.96)), 0.0, 0.31, 0, 0.010), k.add(BARE, _heads([(s * 0.83, y, 0.010) for y in (0.14, 0.27)], (0, 0, 1), 0.012, 0.012))
    k.slab(GREY, 0.42, 0.66, 0.02, 0.13, 0.08, 0.29, 0.008), k.slab(RED, 0.52, 0.56, 0.13, 0.155, 0.16, 0.21, 0.006), k.add(HOSE, hw.pipe([(0.48, 0.07, 0.28), (0.48, 0.07, 0.345), (0.48, 0.09, 0.345)], 0.010, 0.02, 10))
    k.add(WHITE, _marked("FAN 2", 0.060, (-0.84, 0.103, z - 0.90)))
    k.solid(-1.02, 1.02, 0, 0.36, 0, 2.38)
    return k.piece("fan", 2.04, 0.36, cut=2.4)


def crane(long=11.8) -> Piece:
    """A beam across the hall with a hoist that runs on it."""
    k, half = Kit(), long / 2
    k.slab(SAFETY, -half, half, -0.006, 0.006, 2.352, 2.572)
    for z in (2.340, 2.568):
        k.slab(SAFETY, -half, half, -0.10, 0.10, z, z + 0.016, 0.003)
    for x in np.arange(-half + 1.15, half - 0.5, 1.18):
        for s in (1, -1):
            k.slab(SAFETY, x - 0.005, x + 0.005, *sorted((0.004 * s, 0.092 * s)), 2.355, 2.569)
    for x in (-1.98, 1.98):  # where it was screwed together
        for s in (1, -1):
            k.slab(SAFETY, x - 0.17, x + 0.17, *sorted((0.006 * s, 0.017 * s)), 2.385, 2.540), k.add(BARE, _heads([(x + dx, 0.017 * s, z) for dx in (-0.13, -0.05, 0.05, 0.13) for z in (2.415, 2.510)], (0, s, 0), 0.012, 0.012))
    for s in (1, -1):
        for y in (0.0075, -0.0075):
            _warned(k, *sorted((s * (half - 1.02), s * (half - 0.24))), 2.360, 2.566, y, 0.10)
        k.slab(IRON, *sorted((s * half, s * (half - 0.014))), -0.17, 0.17, 2.22, 2.60), k.add(BARE, _heads([(s * (half - 0.014), y, z) for y in (-0.14, 0.14) for z in (2.25, 2.41, 2.57)], (-s, 0, 0), 0.014, 0.014))
        k.slab(RUBBER, *sorted((s * (half - 0.16), s * (half - 0.22))), -0.07, 0.07, 2.358, 2.43, 0.012)
        k.add(BLACK, moved(_marked("5 T", 0.13), (1.42, 0.0075 * s, 2.462), 0 if s > 0 else math.pi))
    for s in (1, -1):  # the hoist
        k.slab(IRON, -0.24, 0.24, *sorted((s * 0.112, s * 0.122)), 2.265, 2.475, 0.004)
        for x in (-0.15, 0.15):
            k.add(BARE, moved(turned([(0, -0.020), (0.052, -0.020), (0.052, 0.012), (0.066, 0.014), (0.066, 0.022), (0, 0.022)], 32), (x, s * 0.082, 2.408), 0, 0, -s * math.pi / 2), hw.put(hw.nut(0.018, 0.014), (x, s * 0.122, 2.408), (0, s, 0)))
    for x in (-0.17, 0.17):
        k.drum(BARE, (x, 0, 2.292), 0.013, 0.135, "y", 16)
    _electric(k, HOIST, (0.02, -0.235, 2.385), 0.44, 0.095)
    k.slab(HOIST, -0.17, 0.19, 0.125, 0.305, 2.285, 2.485, 0.02), k.add(BARE, _heads([(x, 0.305, z) for x in (-0.14, 0.01, 0.16) for z in (2.31, 2.46)], (0, 1, 0), 0.008, 0.006))
    k.slab(HOIST, -0.085, 0.085, -0.070, 0.070, 2.262, 2.332, 0.012)
    links = [moved(moved(scaled(ring(0.0105, 0.0032, sides=14, around=7), (1.0, 1.55, 1.0)), roll=math.pi / 2), (x, 0, z), math.pi / 2 * (i % 2)) for x in (-0.030, 0.030) for i, z in enumerate(np.arange(2.262, 2.225, -0.018))]
    k.add(BARE, *links)
    k.slab(IRON, -0.052, 0.052, -0.022, 0.022, 2.196, 2.236, 0.010)
    a = np.linspace(-0.6, 3.9, 16)
    k.add(IRON, hw.pipe([(0, 0, 2.20), *((0.026 * math.sin(t) - 0.002, 0, 2.152 + 0.026 * math.cos(t)) for t in a)], 0.0085, 0, 12))
    k.add(HOSE, hw.pipe(hw.hanging([(0.18, 0.22, 2.29), (0.21, 0.22, 2.20), (0.24, 0.22, 1.95), (0.25, 0.22, 1.66)], 8), 0.007, 0, 10)), k.slab(SAFETY, 0.222, 0.278, 0.198, 0.242, 1.46, 1.68, 0.012)
    for i, z in enumerate((1.63, 1.59, 1.55, 1.51)):
        k.drum((RED, BLACK, BLACK, BLACK)[i], (0.25, 0.243, z), 0.011, 0.004, "y", 16)
    return k.piece("crane", long, 0.4)


def breach(seed=3) -> Piece:
    """What the storm has left of a wall. It stands on the line of the wall and looks to both sides."""
    k, rng = Kit(), np.random.default_rng(seed)
    foam = real("polystyrene", "a89a70", rough=0.95, wide=0.9)
    lines = np.arange(-15, 16) * 0.20
    fine_x = np.unique(np.concatenate([(lines[:, None] + 0.20 * np.array([0.0, 0.30, 0.44, 0.86])).ravel(), np.arange(-2.1, 2.1, 0.045)]).round(4))
    fine_x = np.concatenate([[-3.0], fine_x[(fine_x > -2.99) & (fine_x < 2.99)], [3.0]])
    high = np.linspace(0, 2.60, 60)

    def leaf(x, z, y, colour, inside, back=False) -> None:
        """One face of a layer: what is not torn away."""
        x = x[::-1] if back else x  # it is seen from the hall then
        X, Z = np.meshgrid(x, z, indexing="ij")
        _fitted(k, [_kept(_surface(np.dstack([X, np.broadcast_to(y(X), X.shape), Z]), colour), inside(X, Z).ravel())])

    outer, inner, core = (lambda x, z: _torn(x, z, seed, 0.0, 0.10)), (lambda x, z: _torn(x, z, seed + 1, -0.01, 0.12)), (lambda x, z: _torn(x, z, seed + 2, 0.055, 0.035, 90))
    leaf(fine_x, high, lambda x: -0.040 - _profiled(x), OUTSIDE, outer)
    leaf(fine_x, high, lambda x: -0.038 - _profiled(x), GREY, lambda x, z: np.minimum(outer(x, z), 0.30 - core(x, z)), True)
    for low, top, colour in ((0.0, 0.95, HALL[0]), (0.95, 2.60, HALL[1])):
        z = np.linspace(low, top, round((top - low) / 0.045))
        leaf(fine_x, z, lambda x: 0.055 + 0 * x, colour, inner, True), leaf(fine_x, z, lambda x: 0.0535 + 0 * x, GREY, lambda x, z: np.minimum(inner(x, z), 0.30 - core(x, z)))
    X, Z = np.meshgrid(np.arange(2.4, -2.41, -0.024), np.arange(0, 2.60, 0.024), indexing="ij")
    much = 0.055 - inner(X, Z) + 0.06 * _uneven(X, Z, 0.5, seed) + 0.06 * _uneven(X, Z, 0.09, seed + 6)
    lies = 0.0552 + 0.022 * np.clip(much / 0.09, -0.4, 1) * (1 + 0.40 * _uneven(X, Z, 0.07, seed + 8))
    _fitted(k, [_kept(_surface(np.dstack([X, lies, Z]), RIME), np.minimum(inner(X, Z) - 0.004, much + 0.004).ravel())])
    x, z = rng.uniform(-2.7, 2.7, 20000), 2.55 * rng.random(20000)
    for away, y, look in ((inner(x, z), 0.055 + 0 * x, 1), (outer(x, z), -0.040 - _profiled(x), -1)):
        some = (away > 0.01) & (rng.random(20000) < np.exp(-np.maximum(away, 0) / 0.09) * (0.55 + 0.5 * _uneven(x, z, 0.45, seed + 11 + look)))
        k.add(HOAR, _flecks(np.column_stack([x, y, z])[some], (0, look, 0), 0.0025 + 0.012 * rng.random(some.sum()) ** 5, seed + look))
    k.slab(IRON, 1.72, 3.0, 0.055, 0.069, 0.935, 0.965), k.slab(IRON, -3.0, -1.72, 0.055, 0.069, 0.935, 0.965)
    # The foam between them: its broken edge, and what can be seen of its two faces behind the torn metal
    a = np.linspace(-0.60, math.pi + 0.60, 300)
    way = np.column_stack([np.cos(a), np.sin(a)])
    far = np.full(len(a), 0.6)
    for _ in range(40):
        far = far - np.clip(core(0.03 + far * way[:, 0], 0.75 + far * way[:, 1]), -0.2, 0.2)
    rows = []
    for t in np.linspace(0, 1, 7):
        p = np.column_stack([0.03 + far * way[:, 0], np.full(len(a), -0.040 + 0.094 * t), 0.75 + far * way[:, 1]])
        out = 0.028 * humps(p, 0.11, seed + 9, 4) + 0.045 * (2 * t - 1) ** 2 * 0.4
        rows.append(np.column_stack([p[:, 0] + out * way[:, 0], p[:, 1], np.maximum(p[:, 2] + out * way[:, 1], -0.01)]))
    _fitted(k, [_surface(np.array(rows), foam, True)])
    for t, back in ((0, False), (-1, True)):
        ring_ = np.array([np.column_stack([rows[t][:, 0] + q * way[:, 0], rows[t][:, 1], np.maximum(rows[t][:, 2] + q * way[:, 1], -0.01)]) for q in (0.0, 0.10, 0.22)])
        _fitted(k, [_surface(ring_, foam, not back)])
    for s in (1, -1):  # what the panels were screwed to
        for z, long in ((0.52, 0.16), (1.18, 0.24), (1.62, 0.10)):
            start = np.array([s * 1.95, 0.005, z])
            tip = start + (-s * (0.30 + long), rng.uniform(-0.03, 0.03), rng.uniform(-0.05, 0.03))
            k.add(RUST, _angle_iron(start, tip, (0, 1, 0), (0, 0, -1), 0.045, 0.004))
        for z, big in ((0.74, 0.20), (1.40, 0.26), (1.78, 0.18)):  # sheet metal that has rolled itself up
            x, turn = s * (1.62 - 0.22 * (z > 1.7)), np.linspace(0, 4.6, 14)
            curl = [(x + s * 0.10, 0.057)] + [(x - s * 0.022 * math.sin(t) * (1 - 0.05 * t), 0.082 - 0.025 * math.cos(t) * (1 - 0.05 * t)) for t in turn]
            k.add(HALL[1] if z > 0.95 else HALL[0], hw.sheet([[(px, py, z - big / 2 + big * q * (1 - 0.4 * i / 14)) for i, (px, py) in enumerate(curl)] for q in np.linspace(0, 1, 5)], 0.0015))
        k.solid(*sorted((s * 3.0, s * 1.56)), -0.075, 0.075, 0, 2.60)
        k.solid(*sorted((s * 2.92, s * 1.70)), -0.40, 0.40, 0, 0.36)

    def snow(x, y):
        side = np.abs(x)
        lie = 0.50 * np.clip((side - 1.42) / 0.80, 0, 1) ** 1.5 * np.exp(-((np.abs(y) / 0.52) ** 2.0)) * (1 + 0.25 * _uneven(x, y, 0.7, seed)) + 0.020 * np.exp(-((y / 0.75) ** 2)) - 0.012
        return lie + 0.010 * _uneven(x, y, 0.35, seed + 4) + 0.004 * _uneven(x, y, 0.09, seed + 5, 2)

    _fitted(k, [_drift(snow, -2.97, 2.97, -1.35, 1.35, 0.040)])
    x, y = rng.uniform(-1.9, 1.9, 700), 0.70 + 0.95 * rng.random(700) ** 1.5
    k.add(HOAR, _flecks(np.column_stack([x, y, np.full(700, 0.0012)]), (0, 0, 1), 0.004 + 0.022 * rng.random(700) ** 4, seed))
    for i in range(34):
        x = rng.uniform(-1.32, 1.32)
        grid = np.linspace(1.6, 2.6, 60)
        top = grid[np.argmax(core(np.full(60, x), grid) > 0)]
        k.add(ICICLES, _icicle((x, rng.uniform(-0.03, 0.045), top + 0.015), 0.05 + 0.42 * rng.uniform(0, 1) ** 2.4, rng.uniform(0.007, 0.017), i))
    for x, long, sway in ((-0.92, 0.72, 0.09), (-0.84, 0.46, -0.07), (0.66, 0.38, 0.05)):  # cables that have lost their other end
        k.add(HOSE, hw.pipe(hw.hanging([(x, 0.02, 2.34), (x + 0.02, 0.06, 2.12), (x + sway, 0.08, 2.20 - 0.6 * long), (x + 0.6 * sway, 0.07, 2.20 - long)], 9), 0.0065, 0, 8))
        k.add(COPPER, *(hw.pipe([(x + 0.6 * sway, 0.07, 2.205 - long), (x + 0.6 * sway + d, 0.07 + 0.3 * d, 2.165 - long)], 0.0014, 0, 6) for d in (-0.010, 0.002, 0.013)))
    k.solid(-1.56, 1.56, -0.075, 0.075, 2.20, 2.60)
    return k.piece("breach", 6.0, 0.0)


def _torn(x, z, seed: int, more=0.0, teeth=0.0, count=54) -> np.ndarray:
    """How far places on a wall are from the hole in it, in metres. In the hole it is below zero."""
    rng = np.random.default_rng([seed, count])
    dx, dz = np.asarray(x) - 0.03, np.asarray(z) - 0.75
    a = np.arctan2(dz, dx)
    a = np.where(a < -math.pi / 2, a + math.tau, a)
    c, s = np.abs(np.cos(a)) + 1e-6, np.maximum(np.sin(a), 0.0) + 1e-6
    base = ((c / 1.60) ** 3.0 + (s / 1.43) ** 3.0) ** (-1 / 3.0)
    knots = np.sort(rng.uniform(-math.pi / 2, 3 * math.pi / 2, count))
    base = base + 0.05 * np.interp(a, knots[::4], rng.uniform(-1, 1, len(knots[::4]))) + teeth * np.interp(a, knots, rng.uniform(-1, 1, count) * rng.choice((0.45, 1.0, 1.5), count))
    return np.hypot(dx, dz) - np.where(np.asarray(z) < 1.7, np.maximum(base, 1.46 / np.maximum(c, 0.3)), base) - more


def _profiled(x, pitch=0.20, deep=0.032) -> np.ndarray:
    """How far folded sheet metal stands out at some x."""
    return deep * np.interp((x / pitch) % 1.0, (0.0, 0.30, 0.44, 0.86, 1.0), (0.0, 0.0, 1.0, 1.0, 0.0))


def chair(cloth="74462e") -> Piece:
    """Centred; whoever sits on it looks along y."""
    k, cover = Kit(), real("caban", cloth, rough=0.95)
    for a in np.arange(5) * math.tau / 5 + 0.3:
        c, s = math.cos(a), math.sin(a)
        k.add(BLACK, hw.swept([[(c * q - s * u, s * q + c * u, z) for u, z in ((-w, low), (w, low), (0.8 * w, top), (-0.8 * w, top))] for q, w, low, top in ((0.02, 0.026, 0.066, 0.112), (0.12, 0.021, 0.064, 0.094), (0.205, 0.016, 0.062, 0.078))]))
        for mesh, colour in placed(hw.castor(0.024, 0.066, RUBBER, BLACK, IRON, 0.036, 0.008), (0.205 * c, 0.205 * s, 0), a + 1.0):
            k.add(colour, mesh)
    k.add(BLACK, _on_axis([(0, 0.06), (0.036, 0.06), (0.036, 0.12), (0.027, 0.13), (0.027, 0.26), (0, 0.26)], (0, 0), 28)), k.rod(SHINY, [(0, 0, 0.25), (0, 0, 0.42)], 0.014, 20)
    k.slab(IRON, -0.085, 0.085, -0.10, 0.10, 0.405, 0.425, 0.004), k.add(BLACK, hw.pipe([(0.06, 0.03, 0.412), (0.20, 0.03, 0.405)], 0.005, 0, 8), hw.pipe([(0.19, 0.03, 0.405), (0.225, 0.03, 0.403)], 0.009, 0, 10))
    k.slab(BLACK, -0.198, 0.198, -0.19, 0.205, 0.424, 0.440, 0.007), k.add(cover, joinery.cushion(0.212, 0.212, 0.036, (0, 0.012, 0.466)))
    k.add(BLACK, hw.folded([(-0.06, 0.418), (-0.225, 0.418), (-0.262, 0.46), (-0.272, 0.80)], -0.032, 0.032, 0.006))
    back = moved(joinery.cushion(0.190, 0.165, 0.026), (0, -0.250, 0.805), 0, 0, -math.pi / 2)
    k.add(cover, back), k.slab(BLACK, -0.180, 0.180, -0.288, -0.272, 0.655, 0.955, 0.007)
    k.solid(-0.21, 0.21, -0.24, 0.23, 0, 0.50), k.solid(-0.20, 0.20, -0.29, -0.22, 0.45, 0.98)
    return k.piece("chair", 0.5, 0.5)


# ---------------------------------------------------------------- outside


def derrick() -> Piece:
    """The first tower they built, half blown over. Centred."""
    k = Kit()
    foot, top, high = 0.62, 0.20, 2.9
    corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    red, white = real("worn_metal_red", "7c2c20", wide=1.4), real("worn_metal_cream", "b3aea0", wide=1.4)

    def at(c, z):
        half = foot + (top - foot) * z / high
        return np.array([c[0] * half + 0.16 * z, c[1] * half, z])

    for n, (c, e) in enumerate(zip(corners, corners[1:] + corners[:1])):
        for i, (low, up) in enumerate(((-0.05, 0.85), (0.85, 1.85), (1.85, high))):
            k.add((red, white, red)[i], _angle_iron(at(c, low), at(c, up), (-c[0], 0, 0), (0, -c[1], 0), 0.070, 0.007))
        along = at(e, 1.0) - at(c, 1.0)
        along /= np.linalg.norm(along)
        out = np.array([along[1], -along[0], 0.0])
        for i, z in enumerate(np.arange(0.35, high - 0.2, 0.50)):
            colour = white if 0.85 < z + 0.01 < 1.85 else red
            a, b = at(c, z) - 0.004 * out, at(e, z) - 0.004 * out
            k.add(colour, _angle_iron(a, b, -out, (0, 0, -1), 0.042, 0.005))
            p, q = at(c if i % 2 else e, z), at(e if i % 2 else c, min(z + 0.50, high))
            k.add(colour, _angle_iron(p - 0.012 * out, q - 0.012 * out, -out, (0, 0, 1), 0.034, 0.004))
            for m, s in ((a, 1), (b, -1)):
                m = m + s * 0.075 * along
                k.add(colour, moved(block((0.070, 0.003, 0.050)), m + 0.007 * out, math.atan2(along[1], along[0]))), k.add(BARE, _heads([m + 0.010 * out + t * along + (0, 0, u) for t in (-0.04, 0.04) for u in (-0.028, 0.028)], out, 0.008, 0.006))
            _fitted(k, [_capped(a + 0.05 * along - 0.018 * out, b - 0.05 * along - 0.018 * out, 0.044, 0.016 + 0.012 * ((i + n) % 3), 7 * i + n)])
    x = 0.16 * high
    k.add(IRON, _on_axis([(0, high - 0.03), (0.30, high - 0.03), (0.30, high - 0.015), (0, high - 0.015)], (x, 0), 4), _on_axis([(0, high - 0.02), (0.062, high - 0.02), (0.062, high + 0.02), (0.050, high + 0.03), (0, high + 0.03)], (x, 0), 32))
    k.add(LED_RED, moved(lathe([(0.046, 0.03), (0.052, 0.045), (0.048, 0.058), (0.053, 0.070), (0.048, 0.083), (0.052, 0.096), (0.044, 0.118), (0.026, 0.136), (0.001, 0.142)], 28), (x, 0, high))), k.add(IRON, *(hw.pipe([(x + 0.058 * math.cos(t), 0.058 * math.sin(t), high + 0.02), (x + 0.060 * math.cos(t), 0.060 * math.sin(t), high + 0.11), (x, 0, high + 0.155)], 0.0028, 0.03, 6) for t in np.arange(4) * math.pi / 2 + 0.4))
    k.add(HOSE, hw.pipe(hw.hanging([(x - 0.05, 0.02, high), *(at((-1, 1), z) + (0.05, -0.05, 0) for z in (2.5, 1.7, 0.9, 0.02))], 8), 0.008, 0, 8))
    for i, (c, z, far) in enumerate((((1, 1), 2.6, (0.55, 0.50)), ((-1, -1), 2.3, (-0.42, -0.60)))):  # wires that held it, and hold no more
        a = at(c, z)
        k.add(BARE, hw.pipe(hw.hanging([a, a + (0.03 * c[0], 0.03 * c[1], -0.9), (far[0], far[1], 0.5), (0.9 * far[0], far[1], 0.03), (0.4 * far[0], 1.02 * far[1], 0.015)], 9), 0.0045, 0, 7))

    def snow(x, y):
        near = np.min([np.hypot(x - c[0] * foot, y - c[1] * foot) for c in corners], axis=0)
        return 0.20 * np.exp(-((near / 0.30) ** 2)) * (1 + 0.3 * _uneven(x, y, 0.3, 71)) + 0.075 * np.exp(-((np.hypot(x, y) / 0.75) ** 4)) + 0.018 * _uneven(x, y, 0.35, 72) - 0.022

    _fitted(k, [_drift(snow, -1.15, 1.15, -1.15, 1.15, 0.045)])
    k.glow((0.16 * high, 0.0, high + 0.22), 0.06, RED_LIGHT, 60000)
    k.solid(-0.66, 0.78, -0.66, 0.66, 0, 2.2)
    return k.piece("derrick", 1.4, 1.4)


def buried() -> Piece:
    """Crates that nobody has dug out."""
    k, box = Kit(), Kit()
    _plastic_case(box, SIGNAL, -0.36, 0.36, -0.26, 0.26, 0, 0.60, "P8")
    for mesh, colour in placed([Part(mesh, colour) for mesh, colour in box.parts], (-0.62, 0.42, -0.08), 0.35, 0.10, 0.10):
        k.add(colour, mesh)
    _wooden_box(k, 0.028, 0.892, 0.012, 0.852, 0.0, 0.480, PINE, PINE_DARK, "P8", 5)

    def snow(x, y):
        beside = np.maximum(np.abs(x - 0.46) - 0.46, np.abs(y - 0.43) - 0.44)
        lie = 0.30 * np.exp(-((np.maximum(beside, 0) / (0.15 + 0.11 * (y < 0.1))) ** 1.3)) * (0.55 + 0.45 * np.clip((0.75 - y) / 0.9, 0, 1))
        lie = np.maximum(lie, 0.34 * np.exp(-(np.hypot((x + 0.62) / 0.52, (y - 0.30) / 0.42) ** 3)))
        return lie * (1 + 0.22 * _uneven(x, y, 0.4, 9)) + 0.010 * _uneven(x, y, 0.16, 10) - 0.012

    _fitted(k, [_drift(snow, -1.35, 1.25, -0.42, 1.28, 0.040)])
    top = lambda x, y: 0.046 * np.clip(1.1 - np.maximum(np.abs(x + 0.03) / 0.33, np.abs(y) / 0.24) ** 4 + 0.75 * _uneven(x, y, 0.20, 12), 0, 1.5) - 0.014  # noqa: E731
    _fitted(k, [_drift(top, -0.40, 0.40, -0.30, 0.30, 0.025)], (-0.60, 0.42, 0.515), 0.35, 0.10, 0.10)
    k.solid(-1.02, -0.22, 0.02, 0.80, 0, 0.56), k.solid(0.01, 0.91, 0.0, 0.87, 0, 0.48)
    k.spot(0.46, 0.68, 0.48, "medium")
    return k.piece("buried crates", 2.0, 0.95)


def snow_field(seed=0, free="", dock=False) -> Piece:
    """Snow over a whole room, in small waves as the wind leaves them, and deeper at the walls, but
    not at the sides in `free`. It is too flat to be solid. With `dock` the truck has pressed it down."""
    k, n = Kit(), 148
    line = np.linspace(-2.95, 2.95, n)
    x, y = np.meshgrid(line, line, indexing="ij")
    c, s = math.cos(0.5 + seed), math.sin(0.5 + seed)
    along, over = x * c + y * s, y * c - x * s
    ridge = _uneven(along / 2.6, over, 0.42, seed, 3)  # long humps, steep on the side away from the wind
    z = 0.012 + 0.0065 * ridge + 0.0022 * _uneven(x, y, 0.10, seed + 7, 2)
    walls = {"e": 2.95 - x, "w": 2.95 + x, "n": 2.95 - y, "s": 2.95 + y}
    near = np.min([w for side, w in walls.items() if side not in free], axis=0)
    z = z + (0.13 + 0.05 * _uneven(x, y, 1.1, seed + 3)) * np.clip(1 - near / (0.60 + 0.12 * _uneven(x, y, 0.8, seed + 5)), 0, 1) ** 1.7
    if dock:  # its wheels have gone here again and again
        for lane in (-0.86, 0.86):
            inside = np.clip(1.6 - np.abs(x - lane - 0.03 * np.sin(1.3 * y)) / 0.13, 0, 1) * np.clip(0.4 - y, 0, 1)
            z = z * (1 - 0.7 * inside) + 0.0016 * inside * np.sign(np.sin(38 * (y + 0.6 * np.abs(x - lane))))
        z = np.where((np.abs(x) < 1.36) & (y < -0.10) & (y > -2.86), 0.001, z)
    else:  # and somebody has walked across
        rng = np.random.default_rng(seed)
        way = forms.curve([(-2.9, -0.5), (-1.2, -0.7), (0.4, 0.1), (1.0, 1.5), (0.7, 2.6)], 15)
        for i, (p, q) in enumerate(zip(way, way[1:])):
            a = math.atan2(*(q - p)[::-1])
            side = (-1) ** i * 0.10
            u, v = (x - p[0] + side * math.sin(a)) * math.cos(a) + (y - p[1] - side * math.cos(a)) * math.sin(a), (y - p[1] - side * math.cos(a)) * math.cos(a) - (x - p[0] + side * math.sin(a)) * math.sin(a)
            far = (np.abs(u) / 0.150) ** 3 + (np.abs(v) / (0.052 + 0.012 * np.sign(u))) ** 3
            z = np.where(far < 1.0, 0.003 + 0.002 * np.sin(60 * u), z + 0.008 * np.exp(-((far - 1.0) / 1.1) ** 2))
    _fitted(k, [_surface(np.dstack([x, y, np.maximum(z, 0.001)]), DRIFT)])
    return k.piece("snow field", 0.0, 0.0)


def ice_wall(w, d, h, seed=0, pieces=4, outside=False) -> Piece:
    """Where the ice shelf has been cut away for the station: broken blocks, and snow at their foot. `outside` there is firn
    behind them, and the wind has left a cornice on it."""
    k, rng, bodies, fronts = Kit(), np.random.default_rng(seed), [], []
    edges = np.linspace(-w / 2, w / 2, pieces + 1)
    for i, (x0, x1) in enumerate(zip(edges, edges[1:])):
        high, deep = h * rng.uniform(0.45, 1.0), d * rng.uniform(0.65, 1.0)
        rng.integers(3)
        bodies.append(chunk(x0 - 0.03, x1 + 0.03, 0, 0.93 * deep, 0, high, seed * 10 + i, 0.16))
        fronts.append((x0, x1, 0.92 * deep))
        k.solid(x0, x1, 0, 0.92 * deep, 0, 0.92 * high)
    _fitted(k, old_ice(bodies, seed, 1.0, 0.34, 0.46, 20 if outside else 24, 0.045, DEEPER[::2] if outside else DEEPER, lambda p, m: ((m[:, 1] > -0.7) | (np.abs(p[:, 0]) > 0.5 * w - 0.3)) & (m[:, 2] > -0.7)))

    def foot(x, y):
        """It lies along the blocks, and only a hand wide, for nobody can feel it."""
        beside = np.min([np.hypot(np.maximum(np.maximum(a - x, x - b), 0), np.maximum(y - c, 0)) for a, b, c in fronts], axis=0)
        return min(0.05 + 0.012 * h, 0.075) * np.exp(-beside / 0.12) * (1 + 0.30 * _uneven(x, y, 0.6, seed + 4)) + 0.006 * _uneven(x, y, 0.12, seed + 5) - 0.012

    _fitted(k, [_drift(foot, -w / 2, w / 2, 0.0, 1.25 * d, 0.04)])
    if outside:
        x, z = np.meshgrid(np.linspace(0.525, -0.525, 121) * w, np.linspace(0.3, 2.60, 47), indexing="ij")
        _fitted(k, [_surface(np.dstack([x, 0.016 + 0.010 * _uneven(x, 3 * z, 0.8, seed + 50) + 0.006 * _uneven(x, 2.5 * z, 0.16, seed + 51), z]), FIRN)])
        a, t = np.linspace(0, math.tau, 17), np.linspace(-0.525, 0.525, 100)[:, None] * w
        big = 1 + 0.45 * _uneven(t, 0 * t, 0.9, seed + 52)
        _fitted(k, [_surface(np.dstack([t + 0 * a, 0.02 + 0.11 * big * np.cos(a) + 0.02 * _uneven(t + 0.3 * np.cos(a), 0 * t + 0.3 * np.sin(a), 0.3, seed + 53), 2.60 + 0.085 * big * np.where(np.sin(a) > 0, 1, 0.45) * np.sin(a) * (1 + 0.3 * _uneven(t + 0.4 * np.cos(a), 0 * t + 0.4 * np.sin(a), 0.5, seed + 54))]), DRIFT)])
    return k.piece("ice", w, d)


def blown_in(rx, ry, seed=0, frozen=False) -> Piece:
    """A little snow on the floor, or water that has frozen there. It is too flat to be solid."""
    k, rng = Kit(), np.random.default_rng(seed)
    much = lambda x, y: 0.75 * (1 - np.hypot(x / rx, y / ry) ** 2) + 0.55 * _uneven(x, y, 0.6 * rx, seed) + (0.05 if frozen else 0.30) * _uneven(x, y, 0.13, seed + 1)  # noqa: E731
    if frozen:
        _fitted(k, [_drift(lambda x, y: 0.003 * np.clip(much(x, y), 0, 1) ** 0.6 * (1 + 0.1 * _uneven(x, y, 0.09, seed + 2)) - 0.0008, -1.5 * rx, 1.5 * rx, -1.5 * ry, 1.5 * ry, 0.026, GLAZE, 0.0)])
        a, far = rng.uniform(0, math.tau, 420), 0.75 + 0.95 * rng.random(420) ** 1.6
        k.add(HOAR, _flecks(np.column_stack([rx * far * np.cos(a), ry * far * np.sin(a), np.full(420, 0.0008)]), (0, 0, 1), 0.003 + 0.006 * rng.random(420) ** 4, seed))
    else:
        _blown(k, much, -1.6 * rx, 1.6 * rx, -1.6 * ry, 1.6 * ry, 0.011, 0.026, seed)
    return k.piece("ice" if frozen else "snow", 0.0, 0.0)


def meltwater(rx, ry, seed=0) -> Piece:
    """Water on the floor: concrete that is dark and shows the lamps."""
    k, rng = Kit(), np.random.default_rng(seed)
    for i in range(7):
        a, far = rng.uniform(0, math.tau), rng.uniform(1.05, 1.35) if i else 0.0
        x, y = far * rx * math.cos(a), far * ry * math.sin(a)
        wide, deep = np.array([rx, ry]) * (rng.uniform(0.04, 0.16) if i else 1.0)
        t = np.arange(120) * math.tau / 120
        edge = np.column_stack([np.cos(t), np.sin(t), 0 * t])
        edge = edge * (1 + 0.20 * humps(edge, 1.1, seed + i) + 0.07 * humps(edge, 0.25, seed + 30 + i))[:, None] * (wide, deep, 0) + (x, y, 0.0014 + 0.0001 * i)
        k.add(WET, (np.vstack([edge, [(x, y, 0.0016)]]), np.column_stack([np.arange(120), (np.arange(120) + 1) % 120, np.full(120, 120)])))
    return k.piece("water", 0.0, 0.0)


def aurora(seed=0) -> Piece:
    """The sky of the polar night: curtains of light far away, sharp below, in rays, and lost above; and stars.
    No camera from above sees it."""
    k, rng, many, levels = Kit(), np.random.default_rng(seed), 1200, 26
    a, up = np.linspace(0, math.tau, many), np.linspace(0, 1, 13) ** 1.5
    round_it = np.column_stack([np.cos(a), np.sin(a), 0 * a])
    for i, (far, low, high) in enumerate(((46, 11, 17), (54, 19, 22))):
        r, foot = far + 3.2 * np.sin(4 * a + i) + 1.1 * np.sin(11 * a + 2 * i), low + 2.2 * np.sin(3 * a + i) + 0.5 * np.sin(13 * a)
        tall = high * (1 + 0.35 * humps(round_it, 0.12, seed + i))
        rays = np.clip(0.60 + 0.26 * humps(round_it, 0.070, seed + 10 + i, 2) + 0.14 * humps(round_it, 0.021, seed + 15 + i, 2), 0.1, 1) * np.clip(0.85 * np.sin(2 * a + 1.3 + 2.2 * i) + 0.55 * humps(round_it, 0.5, seed + 20 + i), 0, 1)
        v, f = net(np.stack([np.column_stack([r * np.cos(a), r * np.sin(a), foot + tall * q]) for q in up]))
        for colour, much in (((0.30, 0.80, 0.50), np.minimum(up / 0.05, 1.0) * (1 - up) ** 1.9), ((0.46, 0.34, 0.72), 0.75 * up**1.3 * (1 - up) ** 1.4)):  # green, and violet above it
            shine = [None, *(Paint(*(0.5 * c for c in colour), 1.0, glow=round(0.42 * q, 4), clear=round(1 - 0.60 * q, 4)) for q in (np.arange(levels) + 0.5) / levels)]
            _fitted(k, _in_steps(Part(Skin(v, f[:, ::-1], np.zeros((len(v), 2)), -fine.outward(v, f)), None), np.outer(much, rays).ravel(), (np.arange(levels) + 0.3) / levels, shine))
            v = v * (1.004, 1.004, 1)
    for _ in range(200):
        b, high, size = rng.uniform(0, math.tau), math.asin(rng.uniform(0.12, 1.0)), 0.022 + 0.045 * rng.random() ** 3
        way = np.array([math.cos(high) * math.cos(b), math.cos(high) * math.sin(b), math.sin(high)])
        side = np.array([-math.sin(b), math.cos(b), 0.0])
        k.add(STAR, sheet(*(70 * way + size * q for q in (side, np.cross(side, way), -side, -np.cross(side, way)))))
    return Piece("aurora", [], [], 0.0, 0.0, (), (), merged([Part(mesh, colour) for mesh, colour in k.parts]))


def mast(z=4.2, strength=60000) -> Piece:
    """The lamp of the yard on its pole, which stands in the ice. Its light goes down along -x and -y."""
    k = Kit()
    k.rod(STEEL, [(0.24, 0.24, 1.2), (0.24, 0.24, z + 0.34)], 0.038, 20)
    k.add(STEEL, hw.pipe([(0.24, 0.24, z - 0.05), (0.24, 0.24, z + 0.40), (0.0, 0.0, z + 0.40)], 0.020, 0.10, 14))
    _fitted(k, [Part(mesh, LAMP_COLD if "glass" in colour.stuff else colour) for mesh, colour in scan("security_light", back=False)], (-0.02, -0.02, z), -0.8)
    k.glow((-0.24, -0.24, z - 0.16), 0.09, (0.66, 0.80, 1.0), strength)
    made = k.piece("mast", 0.0, 0.0)
    return Piece("mast", [], [], 0.0, 0.0, (), tuple(k.glows), [*made.model, *made.high])


def flag(h=1.9, seed=0) -> Piece:
    """It shows the way when the snow blows."""
    k, cloth = Kit(), real("caban", "b4501a", rough=0.95)
    z = np.linspace(0, h, 34)
    knots = 0.0105 * (1 + 0.16 * np.exp(-(((z * 5.2) % 1.0 - 0.5) / 0.07) ** 2)) * (1 - 0.18 * z / h)
    _fitted(k, [_surface(_lathed(np.column_stack([knots, z]), 14), real("plywood", "8d7446", rough=0.55, wide=0.9), True)])
    k.drum(BLACK, (0, 0, 1.0), 0.0122, 0.09, sides=16)
    u, v = np.meshgrid(np.linspace(0, 1, 34), np.linspace(0, 1, 46), indexing="ij")
    half = 0.145 - 0.085 * u
    wave = 0.034 * u ** 0.7 * np.sin(6.5 * u + 1.2 * v + seed) + 0.010 * np.sin(17 * u - 3 * v)
    hem = (0.006 * _uneven(9 * v, 0 * u, 1.0, 5 + seed) + 0.004 * np.sin(97 * v)) * u**12  # the wind has frayed its end
    grid = np.dstack([wave, 0.010 + 0.40 * u + hem, h - 0.19 - 0.055 * u**1.6 + half * (2 * v - 1)])
    _fitted(k, [_surface(grid, cloth), _surface(grid[::-1] - (0.0012, 0, 0), cloth)])
    k.add(HOSE, *(ring(0.0125, 0.0022, (0, 0, t), 14, 6) for t in (h - 0.065, h - 0.315)))
    k.solid(-0.02, 0.02, -0.02, 0.02, 0, h)
    return k.piece("flag", 0.1, 0.1)


def cladding(w=2.2) -> Piece:
    """The outside of the station, on both sides of its door."""
    k = Kit()
    lines = np.arange(-w / 2, w / 2 + 0.01, 0.20)
    x = np.unique(np.clip((lines[:, None] + 0.20 * np.array([0.0, 0.30, 0.44, 0.86])).ravel(), -w / 2, w / 2).round(4))[::-1]
    z = np.linspace(0, 2.60, 54)
    X, Z = np.meshgrid(x, z, indexing="ij")
    grid = np.dstack([X, 0.004 + _profiled(X), Z])
    _fitted(k, [_surface(grid, OUTSIDE)])
    band = np.linspace(1.52, 1.92, 6)
    XB, ZB = np.meshgrid(x, band, indexing="ij")
    _fitted(k, [_surface(np.dstack([XB, 0.0048 + _profiled(XB), ZB]), real("worn_metal_cream", "c2beb2", wide=1.6))])
    fx, fz = np.meshgrid(np.unique(np.concatenate([x, np.arange(-w / 2, w / 2, 0.020)]).round(4))[::-1], np.arange(0, 1.0, 0.020), indexing="ij")
    much = 0.20 - fz + 0.16 * _uneven(fx, fz, 0.8, 21) + 0.12 * _uneven(fx, fz, 0.10, 22) - 1.5 * _profiled(fx)
    _fitted(k, [_kept(_surface(np.dstack([fx, 0.0052 + _profiled(fx) + 0.014 * np.clip(much / 0.15, 0, 1) ** 0.6 * (1 + 0.4 * _uneven(fx, fz, 0.07, 23)), fz]), RIME), much.ravel())])
    rng = np.random.default_rng(24)
    fx, fz = rng.uniform(-w / 2 + 0.01, w / 2 - 0.01, 14000), 1.4 * rng.random(14000)
    some = rng.random(14000) < np.exp(-fz / 0.20) * (0.6 + 0.5 * _uneven(fx, fz, 0.5, 25))
    k.add(HOAR, _flecks(np.column_stack([fx, 0.0045 + _profiled(fx), fz])[some], (0, 1, 0), 0.0022 + 0.010 * rng.random(some.sum()) ** 5, 26))
    k.add(BARE, _heads([(t + 0.030, 0.004, u) for t in lines[:-1] for u in (0.30, 1.05, 2.00, 2.50)], (0, 1, 0), 0.008, 0.005))
    snow = lambda x, y: 0.36 * np.clip(1 - y / (0.40 + 0.06 * _uneven(x, 0 * x, 0.6, 6)), 0, 1) ** 1.3 * (1 - 0.94 * np.clip((np.abs(x) / w - 0.36) / 0.13, 0, 1) ** 1.5) * (1 + 0.18 * _uneven(x, y, 0.5, 8)) + 0.006 * _uneven(x, y, 0.12, 9) - 0.010  # noqa: E731
    _fitted(k, [_drift(snow, -w / 2, w / 2, 0.0, 0.70, 0.040)])
    k.solid(-0.42 * w, 0.42 * w, 0, 0.22, 0, 0.22)
    return k.piece("cladding", w, 0.05)


