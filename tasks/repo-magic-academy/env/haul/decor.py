"""What is seen of the rooms of an old villa besides their furniture: the papers, panels and mouldings of their walls,
their ceilings, doorways, windows and lamps, and what hangs on their walls. None of it is solid.

On a wall x goes along it, z goes up, and it looks along y. y = 0 is the middle of the wall, and whoever looks at it has
x to the left.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np

from haul.hardware import folded, pipe, put, sheet
from haul.joinery import BASE, CORNICE, LEAFY, RAIL, RAISED, box_of, cased, cornice, disc, edging, framed, moulding, picture, tiled, woven
from haul.paint import Paint, paint
from haul.shapes import Mesh, Model, Part, Skin, block, bounds, cylinder, join, moved, parted, placed, ring, split, tube, turned
from haul.stuff import drawn, real, scan, wide_of

WALL, WALL_HIGH, DOOR_HIGH, DOOR_WIDE = 0.12, 2.6, 2.15, 1.30
CUT = 1.0  # walls above this height are left out in pictures from above
PAPER, PANEL = WALL / 2 - 0.001, WALL / 2 + 0.001  # how far out the faces of paper and of panels are

PLASTER = real("plastered_wall_04", "a89d89", lay="upright")
BRASS, IRON = real("Metal007", "94713f", rough=0.36), real("Metal028", "2b2b2b", rough=0.5)
WHITE = real("white_maple_veneer", "b9b1a0", rough=0.45, wide=0.8)  # old paint on wood
BAKELITE, OAK = real("Plastic012A", "2a1d16", rough=0.3, coat=0.4), real("oak_veneer_01", "4a3625", rough=0.55, wide=0.9)
PAGE, BARE = real("grey_plaster", "857962", rough=0.95, wide=0.7), real("grey_plaster", "675c4a", rough=1.0)  # the back of a paper, and what is behind it
# What water and what old engines leave behind: from its edge inwards, up to where, how dark and with how much of its colour
DAMP = paint("5b4326"), ((0.0, 1.0, 0.0), (0.03, 0.87, 0.16), (0.07, 0.90, 0.13), (0.13, 0.93, 0.09), (0.46, 0.96, 0.05), (0.49, 0.92, 0.10), (0.56, 0.945, 0.07), (9.0, 0.965, 0.045))
OIL = paint("17140f"), ((-0.20, 1.0, 0.0), (-0.12, 0.99, 0.03), (-0.04, 0.97, 0.07), (0.06, 0.945, 0.12), (0.20, 0.92, 0.18), (9.0, 0.90, 0.25))
NIGHT = real("night_trees", glow=0.3)
PANE = paint("dfe7e6", rough=0.22, clear=0.93)  # smoother, and the lamps would be hard white discs in it
WEB = paint("a09d95", rough=1.0)
BULB, AMBER = paint("ffe0b0", rough=0.3, glow=7.0), paint("e39a4e")  # shades of cloth and of glass are not white, or they burn out

# ---------------------------------------------------------------- papers


def _leaf(x0, z0, x1, z1, wide, n=4) -> list:
    """A pointed leaf from one place to another."""
    t, way = np.linspace(0, 1, n + 2)[:, None], np.array([x1 - x0, z1 - z0])
    side = np.array([-way[1], way[0]]) / np.linalg.norm(way) * wide / 2 * np.sin(math.pi * t) ** 0.8
    line = (x0, z0) + t * way
    return [*(line - side), *(line + side)[-2:0:-1]]


def _both(*shapes) -> list:
    """Shapes and their mirror images."""
    return [*shapes, *([(-x, z) for x, z in shape] for shape in shapes)]


def _ogee(w, h, wide=0.009, n=6) -> list:
    """The lower half of the two waves around a field of a pattern, in short pieces."""
    t = np.linspace(-0.5, 0.0, n + 1)
    x, z = w / 4 * (1 + 0.94 * np.cos(math.tau * t)), h * t
    return _both(*([(x[i] - wide / 2, z[i]), (x[i] + wide / 2, z[i]), (x[i + 1] + wide / 2, z[i + 1]), (x[i + 1] - wide / 2, z[i + 1])] for i in range(n)))


# How wide and high a pattern is until it repeats, half a step higher in between, and what is printed: in its own colour, in that
# of the paper over it, and once more in its own.
PATTERNS = {
    "damask": (0.36, 0.52, (
        [_leaf(0, -0.055, 0, 0.115, 0.080, 6), *_both(_leaf(0.012, -0.060, 0.082, 0.082, 0.036), _leaf(0.016, -0.072, 0.112, 0.018, 0.032), _leaf(0.014, -0.084, 0.104, -0.046, 0.026), _leaf(0.008, -0.096, 0.066, -0.108, 0.020), _leaf(0.004, 0.122, 0.034, 0.172, 0.017), _leaf(0.003, -0.108, 0.040, -0.166, 0.018)), _leaf(0, 0.118, 0, 0.198, 0.020), _leaf(0, -0.100, 0, -0.205, 0.012), *_ogee(0.36, 0.52)],
        [_leaf(0, -0.034, 0, 0.088, 0.050, 6), *_both(_leaf(0.024, -0.036, 0.070, 0.060, 0.008), _leaf(0.036, -0.052, 0.094, 0.006, 0.007))],
        [_leaf(0, -0.016, 0, 0.066, 0.024)],
    )),
    "trellis": (0.26, 0.40, (
        [*_ogee(0.26, 0.40, 0.007), *(_leaf(0.010 * math.cos(a), 0.010 * math.sin(a), 0.052 * math.cos(a), 0.052 * math.sin(a), 0.026) for a in np.arange(6) * math.tau / 6 + math.pi / 6), _leaf(0, -0.020, 0, -0.120, 0.007), *_both(_leaf(0.002, -0.082, 0.034, -0.052, 0.013))],
        [_leaf(0.012, 0, -0.012, 0, 0.022)],
    )),
    "sprigs": (0.24, 0.34, (
        [_leaf(0, -0.075, 0.006, 0.030, 0.006), _leaf(0.001, -0.050, 0.044, -0.020, 0.016), _leaf(0.001, -0.030, -0.040, 0.004, 0.016), _leaf(0.003, -0.008, 0.036, 0.022, 0.013), *(_leaf(0.006 + 0.005 * math.cos(a), 0.044 + 0.005 * math.sin(a), 0.006 + 0.025 * math.cos(a), 0.044 + 0.025 * math.sin(a), 0.019) for a in np.arange(5) * math.tau / 5 + 0.3)],
    )),
    "stripes": (0.23, 0.0, ([one for z in np.arange(20) * 0.071 for one in (box_of(-0.044, 0.044, z, z + 0.071), *_both(box_of(0.052, 0.055, z, z + 0.071), box_of(0.110, 0.115, z, z + 0.071)))],)),
}


@cache
def _printed(kind: str) -> tuple[Mesh, ...]:
    """The pattern of a paper on a whole wall."""
    w, h, layers = PATTERNS[kind]
    rows = range(8 if h else 1)
    at = np.array([(i * w / 2, CUT + 0.10 + j * h / 2) for i in range(-60, 61) for j in rows if (i + j) % 2 == 0 and abs(i * w / 2) < 3.2 and j * h / 2 < 1.6]) - (0, 0 if h else 0.10)
    found = []
    for i, outlines in enumerate(layers):
        v, f = tiled(outlines, depth=PAPER + 0.0008 + 0.0003 * i)
        found.append(((v + np.column_stack([at[:, 0], 0 * at[:, 0], at[:, 1]])[:, None]).reshape(-1, 3), (f + len(v) * np.arange(len(at))[:, None, None]).reshape(-1, 3)))
    return tuple(found)


def _within(mesh: Mesh, x0, x1, z0, z1) -> Mesh | None:
    """What of something flat on a wall lies between these lines."""
    for axes, low, high in (((0, 1, 2), z0, z1), ((2, 1, 0), x0, x1)):
        mesh = mesh and split((np.asarray(mesh[0])[:, axes], mesh[1]), low)[1]
        mesh = mesh and split(mesh, high)[0]
        mesh = mesh and (mesh[0][:, axes], mesh[1])
    return mesh


def darker(colour: Paint, share: float) -> Paint:
    return colour._replace(red=share * colour.red, green=share * colour.green, blue=share * colour.blue)


def mixed(colour: Paint, other: Paint, share: float) -> Paint:
    """A colour with so much of another one in it."""
    return colour._replace(**{k: (1 - share) * getattr(colour, k) + share * getattr(other, k) for k in ("red", "green", "blue")})


def _clouds(x, z, number: int) -> np.ndarray:
    """A number around 0 for each place on a wall, which changes slowly and unevenly from one to the next."""
    rng = np.random.default_rng([number, 5])
    long, turn, start = 0.22 * 8 ** rng.random(10), rng.uniform(0, math.pi, 10), rng.uniform(0, math.tau, 10)
    return sum(w**0.5 * np.sin(math.tau / w * (x * math.cos(t) + z * math.sin(t)) + s) for w, t, s in zip(long, turn, start)) / math.sqrt(long.sum() / 2)


@cache
def _papered(kind: str, x0, x1, z0, z1, age: int) -> tuple[tuple[Mesh, int, int], ...]:
    """The pattern on a part of a wall in pieces, each with the number of its layer and with how far it has faded there, 0 to 3."""
    found = []
    for i, mesh in enumerate(_printed(kind)):
        mesh = _within(mesh, x0, x1, z0, z1)
        for k, edge in enumerate((-0.4, 0.4, 1.1)):
            under, mesh = parted(mesh, _clouds(mesh[0][:, 0], mesh[0][:, 2], age) - edge) if mesh else (None, None)
            found.append((under, i, k))
        found.append((mesh, i, 3))
    return tuple(piece for piece in found if piece[0])


def papered(kind: str, print_: Paint, ground: Paint, x0, x1, z0, rng) -> Model:
    """The pattern on a part of a wall, which has the ground's colour already. It has faded unevenly, its lengths are not equally
    worn, and between them are seams."""
    fades = [mixed(print_, ground, 0.21 * k)._replace(stuff=print_.stuff and "Wallpaper002" + "ABBC"[k]) for k in range(4)]
    model = [Part(mesh, ground if i % 2 else fades[k]) for mesh, i, k in _papered(kind, x0, x1, z0, 2.41, int(rng.integers(6)))]
    seams = [x for x in np.arange(-2.65, 2.7, 0.53) if x0 + 0.05 < x < x1 - 0.05]
    for a, b in zip([x0, *seams], [*seams, x1]):
        k = rng.integers(5)
        if k < 3:
            worn = darker(ground, (0.93, 1.0, 1.05)[k])._replace(stuff=ground.stuff and "Wallpaper00" + ("1C", "2B", "1B")[k])
            model.append(skin(worn, a, b, z0, 2.41, PAPER + 0.0003, rng.uniform(0, 0.9)))
    return model + ([Part(tiled([box_of(-0.0006, 0.0006, z0, 2.41)], [(x, 0.0) for x in seams], PAPER + 0.0018), darker(ground, 0.7))] if seams else [])


def skin(colour: Paint, x0, x1, z0, z1, y, begins: float, up: float = 0.0, turned_: int = 1) -> Part:
    """The face of a wall in a photographed surface. Each wall shows another part of it: `begins` and `up` say which, in metres,
    and with `turned_` = -1 it is seen as in a mirror."""
    wide, high = wide_of(colour)
    return picture(colour, ((begins - turned_ * x1) / wide, (begins - turned_ * x0) / wide, (z0 + up) / high, (z1 + up) / high), box_of(x0, x1, z0, z1), y)


def stain(ground: Paint, x, z, wide, high, limits, rng, dirt=DAMP) -> Model:
    """What has left its trace on a wall around this place, as far as it is within the limits. Water leaves a dark rim, paler
    within, and another where it dried before."""
    n, kind, model = 80, int(rng.integers(1000)), []
    a, b = (each.ravel() for each in np.meshgrid(np.linspace(-1.6, 1.6, n), np.linspace(-1.6, 1.6, n), indexing="ij"))
    rest = _within(woven(np.column_stack([x + wide * a, np.full(n * n, PAPER + 0.0004), z + high * b]), n, n), *limits)
    for edge, dark, share in dirt[1]:
        if rest:
            p, q = (rest[0][:, 0] - x) / wide, (rest[0][:, 2] - z) / high
            under, rest = parted(rest, 1 - p * p - q * q + 0.45 * _clouds(0.8 * p, 0.8 * q, kind) + 0.10 * _clouds(2.6 * p, 2.6 * q, kind + 1) - edge)
            model += [Part(under, mixed(darker(ground, dark), dirt[0], share))] if under and share else []
    return model


def loose(x: float, wide: float, long: float, less: float) -> Model:
    """The upper end of a length of paper, which begins at x, has come off the wall and hangs over: the bare plaster behind it,
    and its back. At its other side it is loose for less of its length."""
    along, t = np.linspace(0, 1, 80)[:, None, None], np.linspace(0, 1, 30)[None, :, None]
    t = t * (0.94 + 0.028 * _clouds(2.0 * along, 5 * along, int(40 * abs(x))) + 0.011 * _clouds(9 * along, 23 * along, 7))  # it was torn off below the cornice
    a, b, top = np.array((x, 2.41 - long)), np.array((x + wide, 2.41 - long + less)), np.array((x, 2.41)) + along * (wide, 0)
    crease, off = a + (b - a) * along, np.array([-less, wide]) / math.hypot(less, wide)
    far = t * ((top - crease) @ off)[..., None]
    foot = (1 - t) * crease + t * top - far * off  # where it would be if it were folded flat
    bend, most = 0.030 + 0.014 * along + 0.005 * np.sin(5 * along + 9 * x), 2.92 - 0.22 * along
    turn, rest = np.minimum(far / bend, most), np.maximum(far - bend * most, 0)
    flat = foot + off * (bend * np.sin(turn) + rest * np.cos(turn))
    out = bend * (1 - np.cos(turn)) + rest * np.sin(turn) + 0.016 * np.sin(6.5 * along + 9 * far + x) * (far / far.max()) ** 1.5
    grid = np.concatenate([flat[..., :1], PAPER + 0.0022 + np.maximum(out, 0), flat[..., 1:]], axis=2)
    return [Part(tiled([[(x, 2.41), (x + wide, 2.41), b, a]], depth=PAPER + 0.0021), BARE), Part(sheet(grid, 0.0005), PAGE)]


def gone(ground: Paint, x: float, low: float, wide: float, high: float) -> Model:
    """Where a picture hung for so long that the paper has kept its colour behind it, and the nail."""
    nail = moved(cylinder(0.0024, 0.009, sides=10), (x, PAPER + 0.009, low + high + 0.035), roll=math.pi / 2)
    return [Part(tiled([box_of(x - wide / 2, x + wide / 2, low, low + high)], depth=PAPER + 0.0006), darker(ground, 1.08)), Part(nail, IRON)]


# ---------------------------------------------------------------- wood and plaster


@cache
def dado(x0: float, x1: float) -> Mesh:
    """The lower part of a wall: boards around raised fields, with a skirting and a rail."""
    ends, y = np.linspace(x0, x1, max(1, round((x1 - x0) / 0.66)) + 1), PANEL
    low, high, half = 0.235, 0.850, 0.052
    boards = [block(((x1 - x0) / 2, 0.003, (b - a) / 2), ((x0 + x1) / 2, y + 0.002, (a + b) / 2)) for a, b in ((0.13, low), (high, 0.955))]
    boards += [block((half, 0.003, (high - low) / 2), (x, y + 0.002, (low + high) / 2)) for x in np.clip(ends, x0 + half, x1 - half)]
    fields = [framed(RAISED, a + half * (1 if i else 2), b - half * (1 if i < len(ends) - 2 else 2), low, high, y) for i, (a, b) in enumerate(zip(ends, ends[1:]))]
    return join(moulding([(y + out, z) for out, z in BASE], x0, x1), moulding([(y + out, z - 0.012) for out, z in RAIL], x0, x1), *boards, *fields)


@cache
def crown() -> Mesh:
    """A cornice with teeth along a whole wall."""
    end, count = 2.94, 106
    teeth = [block((0.0145, 0.010, 0.0115), (-end + (i + 0.5) * 2 * end / count, PAPER + 0.021, 2.4335)) for i in range(count)]
    return join(moulding([(PAPER + out, z) for out, z in CORNICE], -end, end), *teeth)


@cache
def cove() -> Mesh:
    """The plainer one of a kitchen."""
    return moulding([(PAPER + out, z) for out, z in [(0.0, 2.500), (0.012, 2.502), (0.014, 2.516), (0.020, 2.520), (0.034, 2.545), (0.058, 2.566), (0.074, 2.572), (0.078, 2.588), (0.090, 2.590), (0.090, 2.602), (0.0, 2.602)]], -2.94, 2.94)


@cache
def ceiling() -> Mesh:
    """What is raised on a ceiling: a frame, and a rose of leaves in its middle. It is seen from the middle of the room's floor."""
    line = [(-0.050, 0.0), (-0.046, 0.007), (-0.034, 0.009), (-0.028, 0.004), (-0.018, 0.013), (0.0, 0.019), (0.018, 0.013), (0.028, 0.004), (0.034, 0.009), (0.046, 0.007), (0.050, 0.0)]
    parts = [edging(box_of(-a, a, -a, a), np.array(line) * share, closed=True) for a, share in ((2.32, 1.0), (2.18, 0.45))]
    t = np.linspace(0, 1, 7)
    for i in range(24):
        a, long, wide = i * math.tau / 24, *((0.165, 0.028) if i % 2 else (0.120, 0.018))
        parts.append(edging(np.outer(0.155 + long * t, (math.cos(a), math.sin(a))), LEAFY, wide * np.sin(math.pi * (0.12 + 0.86 * t)) ** 0.8, 0.010 + 0.014 * t))
    parts = [moved(join(*parts), roll=-math.pi / 2)]
    rose = [(0.0, 0.0), (0.0, -0.046), (0.062, -0.044), (0.090, -0.034), (0.112, -0.022), (0.150, -0.018), (0.166, -0.022), (0.182, -0.014), (0.190, 0.0)]
    rim = [(0.330, 0.0), (0.336, -0.014), (0.350, -0.020), (0.366, -0.012), (0.372, 0.0)]
    parts += [turned(rose, 72), turned(rim, 72)]
    return moved(join(*parts), (0, 0, WALL_HIGH))


ARCHITRAVE = [(0.0, -0.010), (0.0, 0.014), (0.006, 0.019), (0.014, 0.019), (0.020, 0.013), (0.066, 0.017), (0.072, 0.026), (0.084, 0.030), (0.102, 0.030), (0.108, 0.022), (0.110, -0.010)]


def _whole(colour: Paint, *meshes: Mesh) -> Model:
    """Shapes with their photograph on them already, so that its grain goes on where walls are cut for pictures from above."""
    mesh = join(*meshes)
    at = drawn(mesh, colour)
    return [Part(mesh if at.uv is None else Skin(at.points, at.faces, at.uv, at.normals), colour)]


@cache
def casing(plain: bool, colour: Paint) -> Model:
    """The wood around a doorway on one side of its wall."""
    x, high, y = DOOR_WIDE / 2 - 0.014, DOOR_HIGH - 0.014, WALL / 2
    deep = 0.0100 if plain else 0.0065
    lids = [block((0.049, deep, 0.001), (s * (x + 0.051), y - 0.002 + deep, CUT - 0.001)) for s in (1, -1)]  # for whoever looks into the house from above
    if plain:
        return _whole(colour, *lids, *(block((0.050, 0.011, high / 2), (s * (x + 0.050), y + 0.008, high / 2)) for s in (1, -1)), block((x + 0.112, 0.013, 0.055), (0, y + 0.010, high + 0.055)))
    u, out = np.array(ARCHITRAVE).T
    boards = [(-1, 0 * u + 0.15, high + u), (1, high + u, 0 * u + 0.15)]  # their ends are mitred
    frame = [woven(np.concatenate([np.column_stack([s * (x + u), y + out, z]) for z in ends]), 2, len(u)) for s, *ends in boards]
    frame.append(woven(np.concatenate([np.column_stack([s * (x + u), y + out, high + u]) for s in (-1, 1)]), 2, len(u)))
    feet = [block((0.058, 0.021, 0.085), (s * (x + 0.055), y + 0.018, 0.085)) for s in (1, -1)]
    head = cased(-x - 0.112, x + 0.112, y - 0.01, y + 0.024, cornice(high + 0.108, high + 0.182, 0.046))
    return _whole(colour, *frame, *feet, *lids, head)


@cache
def lining(colour: Paint) -> Model:
    """The boards inside of a doorway."""
    x, high = DOOR_WIDE / 2, DOOR_HIGH
    sides = [block((0.010 - less, WALL / 2 + 0.004 - less, half), (s * (x - 0.013), 0, z)) for s in (1, -1) for half, z, less in ((high / 2, high / 2, 0.0), (0.001, CUT - 0.001, 0.0005))]
    stops = [block((0.007 - less, 0.018 - less, half), (s * (x - 0.029), 0, z)) for s in (1, -1) for half, z, less in ((high / 2 - 0.01, high / 2 - 0.01, 0.0), (0.001, CUT - 0.001, 0.0005))]
    return _whole(colour, *sides, *stops, block((x - 0.003, WALL / 2 + 0.004, 0.010), (0, 0, high - 0.013)), block((x - 0.036, 0.018, 0.007), (0, 0, high - 0.029)))


@cache
def hinges() -> Model:
    """What is left of a door that somebody took out: the plates of its hinges and of its lock, and holes for screws."""
    x, y, z = DOOR_WIDE / 2 - 0.0235, WALL / 2 - 0.016, (0.26, 1.08, 1.88)
    plates = [block((0.0008, 0.017, 0.045), (x, y, h)) for h in z] + [cylinder(0.0062, 0.046, (x - 0.002, WALL / 2 + 0.008, h), 14) for h in z] + [block((0.0008, 0.011, 0.080), (-x, y, 1.02))]
    holes = [moved(cylinder(0.0032, 0.0002, sides=10), (x - 0.0009, y + dy, h + dz), lean=math.pi / 2) for h in z for dy, dz in ((-0.008, 0.030), (0.006, 0.0), (-0.008, -0.030))]
    holes += [block((0.0002, 0.0055, half), (0.0009 - x, y, h)) for h, half in ((1.050, 0.012), (0.985, 0.016))]
    return [Part(join(*plates), BRASS), Part(join(*holes), paint("0b0906", rough=1.0))]


THRESHOLD = Part(block((DOOR_WIDE / 2 - 0.023, WALL / 2 + 0.012, 0.004), (0, 0, -0.0025)), OAK)


# ---------------------------------------------------------------- what hangs on the walls


def _drape(x0: float, x1: float, y: float, z0: float, z1: float, rng) -> Mesh:
    """One half of a heavy curtain, whose back is at y: narrow pleats where it hangs on its rings, of which some run out below
    and others become broad folds."""
    n, u, t, deep = 9, np.linspace(0, 1, 127)[:, None], np.linspace(0, 1, 16)[None, :], 0.0
    for k in range(n):
        at = (k + 0.5 + rng.uniform(-0.15, 0.15)) / n + rng.normal(0, 0.028) * t**0.8
        wide = (0.29 + rng.uniform(0.02, 0.24) * t) / n
        deep = deep + (rng.uniform(0.55, 0.85) * (1 - t) + rng.uniform(0.25, 1.15) * t) * np.exp(-(((u - at) / wide) ** 2))
    hem = 0.004 * np.sin(9 * u + rng.uniform(0, 6)) + 0.003 * deep
    return sheet(np.stack([x0 + (x1 - x0) * u + 0 * t, y + 0.036 * np.tanh(deep), z1 + (z0 + hem - z1) * t], axis=2), 0.0014)


def window(cloth: Paint, rng) -> Model:
    """A sash window at night, between curtains that nobody has quite closed."""
    x, z0, z1, y = 0.50, 1.10, 2.20, PAPER
    hole, start = box_of(-x, x, z0, z1), rng.uniform(0.0, 0.5)
    frame = [(-0.078, -0.004), (-0.078, 0.010), (-0.070, 0.017), (-0.054, 0.018), (-0.046, 0.012), (-0.012, 0.012), (-0.004, 0.016), (0.004, 0.014), (0.032, 0.010), (0.037, 0.004), (0.037, 0.0)]
    bar = np.array([(-0.010, 0.002), (-0.010, 0.006), (-0.004, 0.011), (0.004, 0.011), (0.010, 0.006), (0.010, 0.002)])
    lines = [([(0, z0), (0, z1)], 1.0), ([(-x, 1.62), (x, 1.62)], 2.0), *(([(-x, z), (x, z)], 1.0) for z in (1.36, 1.91))]
    wood = join(edging(hole, frame, closed=True), *(edging(line, bar * (wide, 1.0)) for line, wide in lines))
    model = [picture(NIGHT, (start, start + 0.45, 0.04, 0.96), hole, y + 0.0012), Part(block((x, 0.0008, (z1 - z0) / 2), (0, y + 0.004, (z0 + z1) / 2)), PANE)]
    model += [Part(moved(wood, (0, y, 0)), WHITE), Part(block((x + 0.12, 0.024, 0.011), (0, y + 0.018, 1.012)), WHITE)]
    gap, shift = rng.uniform(0.04, 0.34), rng.uniform(-0.10, 0.10)
    folds = np.random.default_rng([round(1e4 * gap), 3])
    sheets = [_drape(a, b, y + 0.0195, 1.040, 2.330, folds) for a, b in ((-0.76, shift - gap), (shift + gap, 0.76))]
    rings = [moved(ring(0.017, 0.0022, sides=16, around=6), (a, y + 0.032, 2.338), 0, math.pi / 2) for side in (-1, 1) for a in np.linspace(side * 0.755, shift + side * gap, 8)]
    knob = turned([(0.0, 0.0), (0.012, 0.0), (0.013, 0.006), (0.009, 0.010), (0.018, 0.022), (0.021, 0.034), (0.016, 0.046), (0.006, 0.054), (0.0, 0.055)], 20)
    rod = [tube([(-0.83, y + 0.032, 2.345), (0.83, y + 0.032, 2.345)], 0.010, 14), *(put(knob, (s * 0.83, y + 0.032, 2.345), (s, 0, 0)) for s in (1, -1)), *(tube([(s * 0.79, y - 0.004, 2.325), (s * 0.79, y + 0.030, 2.332)], 0.006, 8) for s in (1, -1))]
    return [*model, Part(join(*sheets), cloth), Part(join(*rings, *rod), BRASS)]


_OLD = {"rough": 0.46, "metal": 0.0}
ART = [  # paintings, and which part of each photograph is good: left, right, low and high
    (real("fancy_picture_frame_02:fancy_picture_frame_02_canvas", "685c49", **_OLD), (0.13, 0.87, 0.05, 0.96)),
    (real("fancy_picture_frame_01:fancy_picture_frame_01_canvas", "66543f", **_OLD), (0.02, 0.98, 0.18, 0.88)),
    (real("hanging_picture_frame_02:hanging_picture_frame_02_artwork", "61553f", **_OLD), (0.04, 0.96, 0.04, 0.96)),
    (real("standing_picture_frame_02:standing_picture_frame_02_artwork", "565651", **_OLD), (0.10, 0.90, 0.10, 0.96)),
]


def _shown(which: int, outline, y: float) -> Part:
    """As much of a painting as fits into an outline. Half of them are seen as in a mirror."""
    stuff, (left, right, low, top) = ART[which % len(ART)]
    wide, high = np.ptp(np.asarray(outline), axis=0)
    shape, have = wide / high, (right - left) / (top - low)
    if shape < have:
        left += (right - left) * (1 - shape / have) * (0.62 * which % 1.0)
        right = left + (top - low) * shape
    else:
        spare = (top - low) * (1 - have / shape) / 2
        low, top = low + spare, top - spare
    return picture(stuff, (right, left, low, top) if which // len(ART) % 2 else (left, right, low, top), outline, y)


# Frames: a scan, how wide it is for its height, how deep in metres, how wide and high the picture in it is, in shares of the whole, and its form
FRAMES = {
    "carved": ("fancy_picture_frame_02", 0.857, 0.050, 0.606, 0.650, box_of),
    "gilded": ("fancy_picture_frame_01", 1.304, 0.024, 0.900, 0.870, box_of),
    "oval": ("hanging_picture_frame_03", 0.780, 0.030, 0.690, 0.735, lambda x0, x1, z0, z1: disc((x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2, 48)),
}


def painting(which: int, high: float, frame: str) -> Model:
    """An old painting in a frame, with its lower edge at z = 0."""
    name, wide, deep, across, up, form = FRAMES[frame]
    a, b = across * wide * high / 2 + 0.003, up * high / 2 + 0.003
    parts = scan(name, (wide * high, deep, high), only=name)
    parts = [Part(mesh, darker(colour, 0.35) if "artwork" in colour.stuff else colour) for mesh, colour in parts]
    return [*parts, _shown(which, form(-a, a, high / 2 - b, high / 2 + b), 0.022 if frame == "oval" else 0.008)]


def hung(number: int, high: float) -> Model:
    """What hangs on a wall. Numbers that follow each other look different."""
    kind = number % 7
    if kind == 3:
        return scan("ornate_mirror_01", (None, 0.03, high))
    frame = {1: "oval", 5: "oval", 2: "gilded", 6: "gilded"}.get(kind, "carved")
    return painting(number - (number + 3) // 7, high * (0.72 if frame == "oval" else 0.85 if frame == "gilded" else 1.0), frame)


def towel() -> Model:
    """A tea towel over a rail of brass, which is at z = 0."""
    rail = [tube([(-0.25, 0.042, 0), (0.25, 0.042, 0)], 0.0055, 12)]
    for x in (-0.23, 0.23):
        rail += [tube([(x, 0, 0), (x, 0.042, 0)], 0.0045, 10), put(turned([(0.0, 0.0), (0.017, 0.0), (0.017, 0.002), (0.009, 0.006), (0.0, 0.007)], 24), (x, 0, 0), (0, 1, 0))]
    over = [(0.0535, -0.46), (0.0545, -0.30), (0.0520, -0.12), (0.0500, 0.0), (0.0465, 0.0058), (0.0420, 0.0075), (0.0375, 0.0058), (0.0340, 0.0), (0.0325, -0.12), (0.0320, -0.33)]
    return [Part(join(*rail), BRASS), Part(folded(over, -0.17, 0.13, 0.0014), real("gingham_check", "7d8478", rough=0.9, wide=0.5))]


def switch() -> Model:
    """A round light switch of bakelite with a lever of brass, and its wire, which goes up under the cornice."""
    body = turned([(0.0, 0.0), (0.043, 0.0), (0.043, 0.006), (0.040, 0.010), (0.034, 0.011), (0.031, 0.017), (0.022, 0.021), (0.010, 0.022), (0.009, 0.019), (0.0, 0.019)], 40)
    lever = tube([(0, 0.016, 0), (0, 0.030, 0.007), (0, 0.040, 0.014)], [0.0035, 0.0040, 0.0060], 12)
    turns = np.linspace(0, 1, 90)
    wire = [np.column_stack([0.0017 * np.cos(130 * turns + a), 0.0040 + 0.0017 * np.sin(130 * turns + a), 0.040 + 1.26 * turns]) for a in (0, math.pi)]
    holders = [put(turned([(0.0, 0.0), (0.006, 0.0), (0.005, 0.004), (0.006, 0.007), (0.0, 0.008)], 12), (0, 0, z), (0, 1, 0)) for z in (0.30, 0.78, 1.22)]
    return [Part(join(moved(body, roll=-math.pi / 2), *holders), BAKELITE), Part(lever, BRASS), Part(join(*(tube(line, 0.0017, 6) for line in wire)), real("hessian_230", "3f3126", rough=0.9, wide=0.1))]


def socket() -> Model:
    """A round socket of bakelite."""
    body = turned([(0.0, 0.0), (0.034, 0.0), (0.034, 0.010), (0.031, 0.015), (0.022, 0.016), (0.021, 0.010), (0.0, 0.010)], 32)
    holes = [cylinder(0.0032, 0.0004, (s * 0.0095, 0, 0.0102), 10) for s in (1, -1)]
    return [Part(moved(body, roll=-math.pi / 2), BAKELITE), Part(moved(join(*holes), roll=-math.pi / 2), paint("050505", rough=1.0))]


def cable(high: float = 1.10) -> Model:
    """A switch in a store, and the cable that is clamped to the wall above it."""
    box = scan("modular_electric_cables", (0.075, 0.045, None), only="cable_lightswitch")
    top = bounds(box)[1][2]
    line = [part for i in range(4) for part in placed(scan("modular_electric_cables", (None, 0.018, 0.40), only="cable_straight_long"), (0, 0, top - 0.01 + 0.395 * i))]
    return placed([Part(under, colour) for mesh, colour in [*box, *line] if (under := split(mesh, WALL_HIGH - high)[0])], (0, 0, high))


@cache
def pipes() -> Model:
    """A thick pipe that runs along a whole wall below the ceiling, on brackets."""
    one = placed(scan("modular_industrial_pipes_01", (0.15, 0.15, 1.96), only="modular_industrial_pipes_01_pipe02"), lean=math.pi / 2)
    y, z, found = PAPER + 0.055, 2.42, []
    for i in range(3):
        found += placed(one, (-2.94 + 1.96 * i - bounds(one)[0][0], y, z))
    straps = [moved(ring(0.062, 0.005, sides=32, around=6), (x, y + 0.075, z), lean=math.pi / 2) for x in (-2.2, -0.75, 0.75, 2.2)]
    arms = [block((0.016, 0.028, 0.006), (x, PAPER + 0.027, z)) for x in (-2.2, -0.75, 0.75, 2.2)]
    return [*found, Part(join(*straps, *arms), IRON)]


def fuses(low: float) -> Model:
    """An open fuse box whose lower edge is so high on a wall, and the pipe for its wires, which goes up to the ceiling."""
    box, high = scan("power_box_01", (None, None, 0.44), only="power_box_01_box"), WALL_HIGH - low - 0.44
    tube_ = [cylinder(0.011, high / 2, (0.06, 0.020, low + 0.44 + high / 2), 16), cylinder(0.017, 0.012, (0.06, 0.020, low + 0.452), 16)]
    clips = [block((0.022, 0.0025, 0.009), (0.06, 0.0025, low + 0.44 + share * high)) for share in (0.35, 0.80)]
    return [*placed(box, (0, 0, low)), Part(join(*tube_, *clips), real("Metal009", "7d8183", rough=0.42))]


# ---------------------------------------------------------------- lamps

# Scanned chandeliers: how wide, how high their lowest point hangs, in shares of their width what is left out below the piece at the
# ceiling, where they are lit, and where their lamps are: turn in degrees, distance and height.
CHANDELIERS = {
    "candles": ("Chandelier_03", 0.76, 2.03, 0.640, 1.223, lambda z, r, u, v: (u > 0.887) & (u < 0.991) & (v > 0.721) & (v < 0.814), 7.0, [(30.0 + 60 * i, 0.38, 0.39) for i in range(6)]),
    "shades": ("Chandelier_01", 0.74, 2.03, 0.616, 0.985, lambda z, r, u, v: (z > 0.250) & (r > 0.27), 3.0, [(27.0 + 60 * i, 0.405, 0.52) for i in range(6)]),
    "glasses": ("Chandelier_02", 0.70, 2.06, 0.560, 1.140, lambda z, r, u, v: (z > 0.270) & (r > 0.22), 4.6, [(60.0 * i, 0.39, 0.45) for i in range(6)]),
}
TUBES = 1.66  # how far from the middle of a room its two long lamps hang, so that a press fits in between


def _chain(a, b, link=0.024) -> Mesh:
    """Links between two places."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    count = max(1, round(np.linalg.norm(b - a) / (0.76 * link)))
    one = pipe([(0.32 * link, 0, -link / 2), (0.32 * link, 0, link / 2), (-0.32 * link, 0, link / 2), (-0.32 * link, 0, -link / 2)], 0.0017, 0.30 * link, 6, 3, closed=True)
    return join(*(put(moved(one, yaw=i % 2 * math.pi / 2), a + (b - a) * (i + 0.5) / count, b - a) for i in range(count)))


@cache
def ceiling_lamp(kind: str) -> Model:
    """What gives the light of a room, seen from where it is fixed to the ceiling."""
    if kind == "cage":
        bars = [moved(tube([(0.106 * math.cos(t), 0, -0.036 - 0.112 * math.sin(t)) for t in np.linspace(0, math.pi, 15)], 0.003, 8), yaw=a) for a in (0, math.pi / 3, 2 * math.pi / 3)]
        glass = turned([(0.0, -0.135), (0.05, -0.128), (0.078, -0.10), (0.086, -0.036), (0.0, -0.036)], 32)
        return [Part(cylinder(0.135, 0.018, (0, 0, -0.018), 40), IRON), Part(glass, paint("fff1d8", rough=0.3, glow=2.6)), Part(join(*bars, ring(0.107, 0.004, (0, 0, -0.06), 40, 6)), real("Metal009", "8f9294", rough=0.38))]
    if kind in CHANDELIERS:
        return _chandelier(*CHANDELIERS[kind][:-1])
    if kind == "bowl":  # of alabaster, on three chains
        shell = turned([(0.0, -0.560), (0.050, -0.557), (0.110, -0.540), (0.160, -0.508), (0.192, -0.462), (0.200, -0.430), (0.194, -0.430), (0.186, -0.460), (0.156, -0.502), (0.108, -0.533), (0.050, -0.550), (0.0, -0.553)], 64)
        cup = turned([(0.0, -0.060), (0.020, -0.058), (0.030, -0.044), (0.052, -0.030), (0.064, -0.012), (0.066, 0.0), (0.0, 0.0)], 40)
        boss = turned([(0.0, -0.592), (0.007, -0.588), (0.010, -0.578), (0.005, -0.570), (0.018, -0.562), (0.0, -0.556)], 20)
        turns = np.arange(3) * math.tau / 3 + 0.4
        chains = [_chain((0.198 * math.cos(a), 0.198 * math.sin(a), -0.418), (0.022 * math.cos(a), 0.022 * math.sin(a), -0.060)) for a in turns]
        clips = [moved(block((0.006, 0.009, 0.014), (0.199, 0, -0.430)), yaw=a) for a in turns]
        return [Part(shell, real("Marble020", "a5845a", rough=0.35, wide=0.45, glow=2.2, coat=0.3)), Part(join(cup, boss, ring(0.200, 0.0045, (0, 0, -0.430), 64, 8), *chains, *clips), BRASS)]
    if kind == "globe":
        lamp = scan("modern_ceiling_lamp_01", (0.34, None, None), back=False)
        lamp = [Part(mesh, darker(colour, 0.5)._replace(glow=6.0) if "globe" in colour.stuff else colour) for mesh, colour in lamp]
        low = 1.96
    elif kind == "enamel":
        lamp, low = scan("hanging_industrial_lamp", (0.46, None, None), back=False), 1.98
    else:  # two long ones, to both sides of the press
        one = scan("caged_hanging_light", back=False, turn=90, glow=5.0)
        lamp, low = placed(one, (TUBES, 0, 0)) + placed(one, (-TUBES, 0, 0)), 2.06
    return [Part(under, colour) for mesh, colour in placed(lamp, (0, 0, low - WALL_HIGH)) if (under := split(mesh, 0.0)[0])]


GATE_LAMP = 2.27  # how high the lamp above the way out of the garage begins


@cache
def gate_lamp() -> Model:
    """A lamp on a wall, with its lower edge at z = 0."""
    return scan("industrial_wall_lamp", (0.20, None, None))


def _chandelier(name, wide, low, body, cup, lit, glow) -> Model:
    """A scan that is made to fit under a low ceiling, with its candles or shades alight."""
    model, found = scan(name, (wide, None, None), back=False), []
    top = bounds(model)[1][2]
    for mesh, colour in model:
        under, rest = split(mesh, body * wide)
        over = split(rest, cup * wide)[1] if rest else None
        found += [Part(moved(over, (0, 0, -top)), colour)] if over else []
        if under and ("bulb" in colour.stuff or "lamps" in colour.stuff):
            found.append(Part(under, BULB))
        elif under and isinstance(under, Skin):
            v, f = under
            at, (u, w) = v[f].mean(axis=1), under.uv[f].mean(axis=1).T
            here = lit(at[:, 2] / wide, np.hypot(at[:, 0], at[:, 1]) / wide, u % 1, w % 1)
            shining = BULB if glow > 6 else darker(mixed(colour, AMBER, 0.35), 0.34)._replace(glow=glow)
            found += [Part(Skin(v, f[some], under.uv, under.normals), stuff) for some, stuff in ((here, shining), (~here, colour)) if some.any()]
        elif under:
            found.append(Part(under, colour))
    down = low - WALL_HIGH
    found = [Part(mesh, colour) if mesh[0][:, 2].max() < 1e-3 else Part(moved(mesh, (0, 0, down)), colour) for mesh, colour in found]
    return [*found, Part(cylinder(0.0055, -(down + body * wide) / 2, (0, 0, (down + body * wide) / 2), 12), BRASS)]


def shines(kind: str) -> list[tuple[tuple[float, float, float], float, float]]:
    """Where the light of a lamp comes from, seen from the floor below it: places, how big they are, and their shares of it."""
    if kind in CHANDELIERS:  # below its arms and between them, so that these throw no shadows that anybody would notice
        _, wide, low, *_, at = CHANDELIERS[kind]
        return [((far * wide * math.cos(math.radians(a + 30)), far * wide * math.sin(math.radians(a + 30)), low - 0.16), 0.12, 1 / 3) for a, far, _ in at[::2]]
    if kind == "bowl":
        return [((0.0, 0.0, 2.26), 0.060, 0.13), ((0.0, 0.0, 1.90), 0.120, 0.87)]
    if kind == "tubes":
        return [((s * TUBES, y, 2.01), 0.060, 0.25) for s in (1, -1) for y in (-0.28, 0.28)]
    if kind == "globe":
        return [((0.0, 0.0, 1.88), 0.080, 0.90), ((0.0, 0.0, 2.32), 0.050, 0.10)]
    return [((0.0, 0.0, 1.93), 0.15, 1.0) if kind == "enamel" else ((0.0, 0.0, 2.35), 0.16, 1.0)]


# ---------------------------------------------------------------- one side of a room


class Seen:
    """What stands at a wall: from where to where along it, and how high it is."""

    def __init__(self, things):
        self.things = things

    def top(self, x0: float, x1: float) -> float:
        return max((high for a, b, high in self.things if a < x1 and b > x0), default=0.0)


def face(style, door: bool, outer: bool, things, number: int, rng) -> Model:
    """What is on one side of a room: its panels and its paper, the wood around its door, a window, pictures and switches.
    `number` says with which picture it begins."""
    seen, model, hole = Seen(things), [], DOOR_WIDE / 2 + 0.05
    old = np.random.default_rng([number, 11])  # what the years have done to it
    spans = [(-3.0 + WALL / 2, -hole), (hole, 3.0 - WALL / 2)] if door else [(-3.0 + WALL / 2, 3.0 - WALL / 2)]
    if door:
        model += casing(style.plain, style.frame)
    if style.plain:
        stripe = [block(((b - a) / 2, 0.0003, 0.020), ((a + b) / 2, PANEL + 0.0006, CUT - 0.020)) for a, b in spans]
        model += [Part(join(*stripe), darker(style.panel, 0.4))] + ([Part(cove(), PLASTER)] if style.ceiling == PLASTER else [])
        low, high, up = old.uniform(0, 9, 3)
        up, way = up if style.panel.stuff in ("painted_concrete", "grey_plaster") else 0.0, old.choice([1, -1])  # but rows of tiles go on around a room
        model += [skin(style.panel, a, b, 0.0, CUT, PANEL + 0.0003, low, up, way) for a, b in spans]
        model += [skin(style.wall, a, b, z, WALL_HIGH, PAPER + 0.0003, high) for a, b, z in [*((*span, CUT) for span in spans), *([(-hole, hole, DOOR_HIGH)] if door else [])]]
        if door and seen.top(0.80, 0.98) < 1.05:
            model += placed(cable(), (0.89, PAPER, 0))
        if style.pipes and number // 3 % 4 == 1:
            model += pipes()
        if style.pipes and number // 3 % 4 == 3:
            model += next((placed(fuses(1.42), (x, PAPER, 0)) for x in (1.9, -1.9, 1.3, -1.3) if seen.top(x - 0.25, x + 0.25) < 1.35), [])
        if style.ceiling != PLASTER:
            return model
    if not style.plain:
        model += [Part(dado(a, b), style.panel) for a, b in spans] + [Part(crown(), style.ceiling)]
    if style.paper:
        kind, print_ = style.paper
        for a, b in spans:
            model += papered(kind, print_, style.wall, a, b, CUT, old)
        if door:
            model += papered(kind, print_, style.wall, -hole, hole, DOOR_HIGH + 0.15, old)
    if style.ceiling == PLASTER and old.random() < 0.5:
        a, b = spans[old.integers(len(spans))]
        model += stain(style.wall, old.uniform(a + 0.1, b - 0.1), 2.44, old.uniform(0.22, 0.55), old.uniform(0.15, 0.50), (a, b, CUT, 2.42 if style.paper else 2.51), old)
    free = [] if door else [0.0]
    if not door and outer and rng.random() < 0.75:
        model += window(style.cloth, rng)
        free = []
    if style.plain:
        if free and number % 2:
            clock = [part for part in scan("wall_clock", (0.30, 0.045, None), metal=0.0, rough=0.4) if "glass" not in part.colour.stuff]
            model += placed(clock, (0.0, PAPER, 1.72))
        for x in (1.42, -1.42):
            if seen.top(x - 0.3, x + 0.3) < 1.0 and rng.random() < 0.5:
                model += placed(towel(), (x, PAPER, 1.58))
        return model
    if door:
        side = next((s for s in (1, -1) if seen.top(*sorted((s * 0.78, s * 0.92))) < 1.05), 0)
        if side:
            model += placed(switch(), (side * 0.85, PAPER, 1.13))
            if seen.top(*sorted((-side * 0.80, -side * 0.94))) < 0.2:
                model += placed(socket(), (-side * 0.87, PANEL + 0.005, 0.175))
    for i, x in enumerate([*free, 1.48, -1.48]):
        if seen.top(x - 0.30, x + 0.30) > 1.45:
            continue
        low = max(seen.top(x - 0.30, x + 0.30) + 0.12, 1.24)
        high = min(rng.uniform(0.58, 0.80) if x else rng.uniform(0.78, 0.98), 2.32 - low)
        if high > 0.42 and rng.random() < 0.8:
            low += 0.35 * (2.32 - low - high)
            model += placed(hung(number + i, high), (x + rng.normal(0, 0.02), PAPER + 0.002, low), lean=rng.normal(0, 0.008))
        elif seen.top(x - 0.3, x + 0.3) < 1.3 and rng.random() < 0.3:
            model += loose(-2.65 + 0.53 * math.floor((x + 2.65) / 0.53 + 0.01), 0.53, old.uniform(0.26, 0.46), old.uniform(0.01, 0.06))
        elif high > 0.42 and rng.random() < 0.7:
            model += gone(style.wall, x, low + 0.35 * (2.32 - low - high), 0.74 * high, high)
    return model


def cobweb(size: float, rng) -> Mesh:
    """Slack old threads across an upper corner of a room, whose walls go along x and along y: from wall to wall, from one
    to another, and a few that only hang down."""
    def line(a, b, sag):
        t = np.linspace(0, 1, 8)[:, None]
        return a + t * (b - a) - np.array([0, 0, 4 * sag * np.linalg.norm(b - a)]) * t * (1 - t)

    far, low = size * rng.uniform(0.15, 1.0, 13) ** 1.3 * rng.uniform(0.7, 1.3, (2, 13)), -size * rng.uniform(0.0, 0.8, 13) ** 2 * rng.uniform(0.6, 1.4, (2, 13))
    lines = [line(np.array([a, 0, i]), np.array([0, b, k]), rng.uniform(0.06, 0.26)) for a, b, i, k in zip(*far, *low)]
    some = lambda i: lines[i][rng.integers(1, 7)]
    between = [line(some(i), some(k), rng.uniform(0.05, 0.25)) for i, k in (rng.choice(13, 2, replace=False) for _ in range(16))]
    hang = [line(p, p + [*rng.normal(0, 0.02, 2), -rng.uniform(0.06, 0.24)], 0.0) + 0.006 * np.sin(np.linspace(0, 5, 8))[:, None] * [1, 1, 0] for p in map(some, rng.integers(13, size=4))]
    return join(*(tube(p, r, 3) for r, group in ((0.0006, lines), (0.0004, between), (0.0010, hang)) for p in group))


def webs(cell, above: Paint) -> Model:
    """Cobwebs in one or two of the upper corners of a room, and often a stain on its ceiling, seen from its middle."""
    rng = np.random.default_rng([abs(cell[0]) + 3, abs(cell[1]) + 5, 1])
    turns = rng.permutation(4)[: rng.integers(1, 3)]
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    found = [Part(join(*(moved(cobweb(rng.uniform(0.40, 0.70), np.random.default_rng([*map(abs, cell), k])), (2.938 * corners[k][0], 2.938 * corners[k][1], 2.44), k * math.pi / 2) for k in turns)), WEB)]
    if rng.random() < 0.65:
        x, y = rng.uniform(1.0, 2.3, 2) * rng.choice([-1, 1], 2)
        found += placed(stain(above, x, y, *rng.uniform(0.25, 0.60, 2), (-2.80, 2.80, -2.80, 2.80), rng), (0, 0, WALL_HIGH + PAPER), roll=-math.pi / 2)
    return found
