"""What cabinets, desks and shelves are put together from, and what lies on them: fronts with doors and drawers,
their handles, hinges and locks, moulded tops, feet, crates, old books, letters. All of it is only seen, never felt.

As furniture has it, x goes along a wall, z up, and a front looks along y.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np

from haul.fine import humps, net, shaded, thinned
from haul.hardware import STROKES, bent, pipe, put, sheet
from haul.joinery import box_of, cased, disc, framed, tiled
from haul.paint import Paint, paint
from haul.shapes import Mesh, Model, Part, Skin, block, cylinder, join, moved, parted, placed, turned, upright
from haul.stuff import real

ACROSS = math.pi / 2
GAP = 0.0025  # around a door or a drawer
HOLE, CUT = paint("0b0908", rough=0.9), paint("5f4a30", rough=0.9)  # in a keyhole, and of a knife
INK = paint("2a2936", rough=0.8)
SHEET = real("Paper001", "cfc4a8", rough=0.85)

# Cross sections: how far in or out, and how far out of the front or how high up, the last as a share of the whole
BEADING = [(0.0, 0.0), (0.0, 0.0030), (0.0020, 0.0052), (0.0050, 0.0058), (0.0078, 0.0046), (0.0102, 0.0010), (0.0125, -0.0040), (0.0145, -0.0076), (0.0165, -0.0085)]  # around a field
BEAD = [(0.0, 0.0), (0.0, 0.0030), (0.0018, 0.0048), (0.0040, 0.0048), (0.0058, 0.0030), (0.0058, 0.0004), (0.0180, 0.0004)]
OGEE = [(-0.0150, 0.0), (-0.0145, 0.10), (-0.0110, 0.26), (-0.0060, 0.36), (-0.0035, 0.42), (-0.0035, 0.50), (0.0, 0.54), (0.0, 0.88), (-0.0012, 0.96), (-0.0035, 1.0)]
KNOB = [(0, 0), (0.0110, 0), (0.0110, 0.0016), (0.0060, 0.0040), (0.0046, 0.0095), (0.0062, 0.0135), (0.0120, 0.0170), (0.0138, 0.0215), (0.0122, 0.0265), (0.0070, 0.0295), (0, 0.0302)]
ROSE = [(0, 0), (0.0100, 0), (0.0100, 0.0012), (0.0072, 0.0030), (0.0042, 0.0034), (0.0038, 0.0110), (0.0050, 0.0130), (0.0038, 0.0160), (0, 0.0165)]
WING = [(0, -0.0165), (0.0060, -0.0125), (0.0135, -0.0140), (0.0215, -0.0105), (0.0300, -0.0125), (0.0385, -0.0090), (0.0445, -0.0035), (0.0500, 0.0005), (0.0455, 0.0060), (0.0375, 0.0085), (0.0290, 0.0068), (0.0195, 0.0090), (0.0110, 0.0100), (0.0060, 0.0145), (0, 0.0190)]  # half of a plate behind a handle
BUN = [(0, 0), (0.62, 0), (0.90, 0.20), (1.0, 0.45), (0.90, 0.70), (0.55, 0.86), (0.72, 0.90), (0.72, 1.0), (0, 1.0)]


# ---------------------------------------------------------------- fronts


def board(x0, x1, y0, y1, z0, z1) -> Mesh:
    return block(((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def mitred(line, x0, x1, z0, z1, y) -> list[Mesh]:
    """A moulding around a field: four strips that meet askew in its corners. `line` says how far in and how far out it goes."""
    low = 2 * np.arange(len(line) - 1)
    faces = np.vstack([np.column_stack([low, low + 1, low + 3]), np.column_stack([low, low + 3, low + 2])])
    ways = [((x0 + u, y + out, z0 + u), (x0 + u, y + out, z1 - u), (x1 - u, y + out, z1 - u), (x1 - u, y + out, z0 + u)) for u, out in line]
    return [(np.array([way[i] for way in ways for i in (k, (k + 1) % 4)]), faces) for k in range(4)]


def raised(x0, x1, z0, z1, y, wide=0.030, high=0.0070, step=0.0022) -> Mesh:
    """A raised field, all of one board: a slope that comes out all around, and a small step to its flat middle."""
    wide = min(wide, 0.30 * min(x1 - x0, z1 - z0))
    strips = join(*(m for line in ([(0, 0), (wide, high)], [(wide, high), (wide, high + step)]) for m in mitred(line, x0, x1, z0, z1, y)))
    middle, last = [(x, y + high + step, z) for x, z in ((x0 + wide, z0 + wide), (x0 + wide, z1 - wide), (x1 - wide, z1 - wide), (x1 - wide, z0 + wide))], len(strips[0]) + 3
    return np.vstack([middle[:2], strips[0], middle[2:]]), np.vstack([[(0, 1, last - 1), (0, last - 1, last)], strips[1] + 2])


def door(x0, x1, y, z0, z1, wood: Paint, field: Paint, stile=0.055, thick=0.021, shares=(1.0,)) -> Model:
    """A frame of boards around raised fields, one above the other. `shares` says how high these are. y is its back."""
    face, rail, edge = y + thick, 1.2 * stile, BEADING[-1][0]
    a, b, high = x0 + stile, x1 - stile, z1 - z0 - rail - stile * len(shares)
    boards, fields, z = [board(x0, a, y, face, z0, z1), board(b, x1, y, face, z0, z1), board(a, b, y, face, z0, z0 + rail)], [], z0 + rail
    for share in np.asarray(shares) / sum(shares):
        top = z + share * high
        boards += [*mitred(BEADING, a, b, z, top, face), board(a, b, y, face, top, top + stile)]
        fields.append(raised(a + edge, b - edge, z + edge, top - edge, face + BEADING[-1][1]))
        z = top + stile
    return [Part(join(*boards), wood), Part(join(*fields), field)]


def drawer(x0, x1, y, z0, z1, wood: Paint, thick=0.021) -> Model:
    """Its front, with a small bead around it."""
    return [Part(join(board(x0, x1, y, y + thick - 0.003, z0, z1), framed(BEAD, x0, x1, z0, z1, y + thick - 0.003)), wood)]


def bail(x, y, z, wide=0.074, plate=True) -> Mesh:
    """A bow that hangs from two roses, on a plate that was sawn out of sheet brass, or without it."""
    if plate:
        behind = moved(upright([*WING, *((-a, b) for a, b in WING[-2:0:-1])], 0.0007), (x, y + 0.0007, z - 0.002))
        return join(behind, bail(x, y + 0.0014, z, wide, False))
    s, ways = wide / 2, (-1, 1)
    left = [(-s, 0.0125, 0.0), (-s - 0.003, 0.0135, -0.010), (-s + 0.010, 0.0150, -0.026)]
    bow = pipe([(x + a, y + b, z + c) for a, b, c in (*left, *((-a, b, c) for a, b, c in left[::-1]))], 0.0026, 0.010, 8)
    return join(bow, *(put(turned(ROSE, 14), (x + s * way, y, z), (0, 1, 0)) for way in ways))


def knob(x, y, z, size=1.0) -> Mesh:
    return put(turned(np.multiply(KNOB, size), 20), (x, y, z), (0, 1, 0))


def keyhole(x, y, z, metal: Paint, key=False) -> Model:
    """A small plate with a hole, and perhaps the key in it."""
    model = [Part(moved(upright(disc(0, 0, 0.0085, 0.0165, 20), 0.0006), (x, y + 0.0006, z)), metal)]
    if key:
        bow = pipe([(x + 0.0085 * math.sin(t) * 0.8, y + 0.022 + 0.0085 * (1 - math.cos(t)), z + 0.002) for t in np.linspace(0.3, math.tau - 0.3, 12)], 0.0016, 0, 6)
        return [*model, Part(join(moved(cylinder(0.0024, 0.012, sides=8), (x, y + 0.012, z + 0.002), 0, 0, ACROSS), bow), metal)]
    return [*model, Part(tiled([disc(x, z + 0.003, 0.0026, n=10), box_of(x - 0.0012, x + 0.0012, z - 0.0065, z + 0.003)], depth=y + 0.0015), HOLE)]


def hinge(x, y, z, long=0.055) -> Mesh:
    return join(cylinder(0.0042, long / 2, (x, y + 0.0012, z), 10), cylinder(0.0028, long / 2 + 0.005, (x, y + 0.0012, z), 8))


def front(x0, x1, y, z0, z1, rows, frame: Paint, wood: Paint, metal: Paint, stile=0.045, post=0.028, thick=0.021, knobs=False) -> Model:
    """The front of a cabinet: a frame of boards, and in it doors and drawers with all that belongs to them. Each row says from
    where to where it goes in height, how many of them stand side by side, and how the fields of a door share its height, or
    None for drawers."""
    edges = [z0, *(z for row in rows for z in row[:2]), z1]
    boards = [board(x0, x0 + stile, y, y + thick, z0, z1), board(x1 - stile, x1, y, y + thick, z0, z1)]
    boards += [board(x0 + stile, x1 - stile, y, y + thick, a, b) for a, b in zip(edges[::2], edges[1::2]) if b - a > 0.001]
    model, metals, face = [], [], y + thick
    for low, high, count, shares in rows:
        wide = (x1 - x0 - 2 * stile - post * (count - 1)) / count
        for i in range(count):
            a = x0 + stile + i * (wide + post)
            b, z = a + wide, (low + high) / 2
            if i:
                boards.append(board(a - post, a, y, face, low, high))
            leaf = a + GAP, b - GAP, y, low + GAP, high - GAP
            if shares is None:
                model += drawer(*leaf, wood)
                places = (a + 0.24 * wide, b - 0.24 * wide) if wide > 0.46 else ((a + b) / 2,)
                metals += [knob(x, face - 0.003, z) if knobs else bail(x, face - 0.003, z + 0.012) for x in places]
                if wide > 0.46:
                    model += keyhole((a + b) / 2, face - 0.0025, high - 0.030, metal)
                continue
            side = min(0.055, 0.16 * wide)
            model += door(*leaf, frame, wood, side, thick, shares)
            free, held = (b - GAP - side / 2, a + 0.5 * GAP) if i % 2 == 0 else (a + GAP + side / 2, b - 0.5 * GAP)
            up = high - 0.30 * (high - low) if high < 1.0 else 1.02
            metals += [knob(free, face, up + 0.035), *(hinge(held, face, at) for at in (low + 0.10, high - 0.10))]
            model += keyhole(free, face, up - 0.020, metal, key=i == 1)
    return [Part(join(*boards), frame), *model, Part(join(*metals), metal)]


def flanks(x, deep, z0, z1, wood: Paint, field: Paint, thick=0.014, **more) -> Model:
    """Both sides of a cabinet, each a frame around raised fields, that reach out as far as x."""
    leaf = door(-deep / 2, deep / 2, 0, z0, z1, wood, field, thick=thick, **more)
    return [*placed(leaf, (x - thick, deep / 2, 0), -ACROSS), *placed(leaf, (thick - x, deep / 2, 0), ACROSS)]


def moulded(w, d, h, thick=0.028) -> Mesh:
    """The top of a table or a cabinet, with a moulding around its edge. Its upper side is at h."""
    return cased(-w / 2, w / 2, 0, d, [(out, h + thick * (up - 1)) for out, up in OGEE])


def plinth(x0, x1, d, high, out=0.012, low=0.0) -> Mesh:
    return cased(x0, x1, 0, d, [(out * a, low + (high - low) * b) for a, b in ((1, 0), (1, 0.70), (0.85, 0.77), (0.45, 0.84), (0.35, 0.92), (0, 1))])


def bun(x, y, high=0.060, radius=0.032) -> Mesh:
    """A turned foot."""
    return moved(turned(np.multiply(BUN, (radius, high)), 22), (x, y, 0))


# ---------------------------------------------------------------- scans that are brought to our measures


def stretched(model: Model, axis: int, have, want) -> Model:
    """A model whose points are moved along one axis, evenly between some places."""
    found = []
    for mesh, colour in model:
        v = np.array(mesh[0], dtype=float)
        v[:, axis] = np.interp(v[:, axis], have, want)
        found.append(Part(Skin(v, mesh[1], mesh.uv, mesh.normals) if isinstance(mesh, Skin) else (v, mesh[1]), colour))
    return found


def lighter(model: Model, cell: float) -> Model:
    """Scans with fewer triangles, none smaller than that."""
    return [Part(thinned(mesh, cell) if isinstance(mesh, Skin) else mesh, colour) for mesh, colour in model]


def cut_out(model: Model, *planes) -> Model:
    """What is left of a model without what lies beyond all of these planes. Each has an axis, a side (1 or -1) and a place."""
    found = []
    for mesh, colour in model:
        for axis, side, at in planes:
            left, mesh = parted(mesh, side * (np.asarray(mesh[0])[:, axis] - at))
            if left is not None:
                found.append(Part(left, colour))
            if mesh is None:
                break
    return found


def bleached(model: Model, above: float, tint: str) -> Model:
    """Brought to another colour above some height, as a worktop that was scrubbed for years."""
    new, found = paint(tint), []
    for mesh, colour in model:
        low, high = parted(mesh, np.asarray(mesh[0])[:, 2] - above)
        found += [Part(some, own) for some, own in ((low, colour), (high, colour._replace(red=new.red, green=new.green, blue=new.blue))) if some is not None]
    return found


# ---------------------------------------------------------------- books and papers

# Where the spines of twenty scanned volumes lie in their photograph, from left to right. Its lower part is plain leather.
SPINES = (
    (0.5883, 0.6124), (0.6151, 0.6329), (0.6369, 0.6513), (0.6558, 0.6713), (0.6753, 0.6875), (0.6920, 0.7037), (0.7088, 0.7239), (0.7281, 0.7418), (0.7460, 0.7597), (0.7640, 0.7777),
    (0.7816, 0.7930), (0.7979, 0.8122), (0.8171, 0.8399), (0.8444, 0.8648), (0.8704, 0.8924), (0.8979, 0.9134), (0.9186, 0.9408), (0.9453, 0.9591), (0.9637, 0.9759), (0.9809, 0.9959),
)
SPINE_HIGH, PLAIN = (0.8458, 0.9958), (0.222, 0.304, 0.465, 0.592)
_SET = "book_encyclopedia_set_01:book_encyclopedia_set_01_"
# A spine is twice as bright as its photograph is on average
LEATHERS = [real(_SET + "cover", c, rough=0.6, metal=0.0, lay="own") for c in ("2f2721", "2a1c1a", "2b1b1c", "20241e", "1d2026", "3a322c")]
PAGES = real(_SET + "paper", "a8977a", rough=0.85, metal=0.0, lay="own")
CLOTHS = [real(name, c, rough=0.7, wide=0.3) for name, c in (("fabric_leather_01", "4a2825"), ("Leather014", "382823"), ("fabric_leather_01", "2e3831"), ("brown_leather", "4f3825"), ("fabric_leather_01", "2f363f"), ("Leather037", "5c4636"))]
GILDING, LABEL = real("Metal048C", "7c6335", rough=0.45), real("Leather026", "241c1a", rough=0.5)
# Lines of gold, a label and raised bands on the back of a book, as shares of its height. A label may have the letters of a scanned volume.
BACKS = (((0.05, 0.30, 0.64, 0.80, 0.94), (0.655, 0.785), ()), ((0.035, 0.955), (0.625, 0.745), (0.10, 0.27, 0.44, 0.60, 0.77, 0.92)), ((0.045, 0.060, 0.70, 0.715, 0.93, 0.945), None, ()))
LETTERED = (0.8745, 0.8955)


def _patches(rows) -> Skin:
    """Flat patches with four corners. Each has these from its lower left one against the clock, the part of a photograph that lies on
    it (left, right, low, high), and the way it looks, or that of each corner."""
    uv = [(u, v) for _, (left, right, low, high), _ in rows for u, v in ((left, low), (right, low), (right, high), (left, high))]
    faces = np.arange(len(rows))[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])
    return Skin(np.concatenate([row[0] for row in rows]).astype(float), faces.reshape(-1, 3), uv, np.concatenate([np.broadcast_to(np.asarray(row[2], dtype=float), (4, 3)) for row in rows]))


@cache
def volume(number: int, high=0.24, deep=0.16, cloth: Paint | None = None, lettered=False) -> tuple[Part, ...]:
    """An old book that stands on z = 0, centred on x. Its spine looks along y and reaches as far as y = 0. The scanned ones have a
    number, others are bound in some cloth and have gold on their backs, in a way that goes by their height."""
    left, right = SPINES[number % len(SPINES)]
    x = (right - left) / 0.63 / 2
    bulge, skin, t = min(0.4 * x, 0.006), 0.0025, np.linspace(1, -1, 7)
    arc, out = np.column_stack([x * t, -bulge * t**2]), np.column_stack([2 * bulge * t / x, np.ones(7)])
    out = np.column_stack([out / np.linalg.norm(out, axis=1, keepdims=True), np.zeros(7)])
    plain = (0.0, deep / 0.3, 0.0, high / 0.3) if cloth else PLAIN

    def back(z0, z1, part, low=0.0, up=0.0):
        """A piece of the spine that lies so far above it at its lower and at its upper edge."""
        p, q, u, n = arc + low * out[:, :2], arc + up * out[:, :2], np.linspace(part[0], part[1], 7), out * (z1 - z0) + (0, 0, low - up)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        return [([(*p[i], z0), (*p[i + 1], z0), (*q[i + 1], z1), (*q[i], z1)], (u[i], u[i + 1], *part[2:]), n[[i, i + 1, i + 1, i]]) for i in range(6)]

    rows = back(0.0, high, (0.0, 2 * x / 0.3, 0.0, high / 0.3) if cloth else (left, right, *SPINE_HIGH))
    rows.append(([(x, -deep, 0), (x, -bulge, 0), (x, -bulge, high), (x, -deep, high)], plain, (1, 0, 0)))
    rows.append(([(-x, -bulge, 0), (-x, -deep, 0), (-x, -deep, high), (-x, -bulge, high)], plain, (-1, 0, 0)))
    small = plain[0], plain[0] + 0.02, plain[2], plain[2] + 0.02
    for z, up in ((0.0, -1), (high, 1)):  # the edges of the covers and of the spine
        strips = [[(a, -deep), (b, -deep), (b, -bulge), (a, -bulge)] for a, b in ((-x, skin - x), (x - skin, x))]
        strips += [[(arc[i + 1][0], -bulge - skin), (arc[i][0], -bulge - skin), arc[i], arc[i + 1]] for i in range(6)]
        rows += [([(*p, z) for p in strip[::up]], small, (0, 0, up)) for strip in strips]
    a, y0, y1, z0, z1, lines = x - skin, 0.004 - deep, -bulge - skin, 0.003, high - 0.003, (0.0, 0.5, 0.1, 0.1 + 14 * x)
    pages = [([(a, y0, z1), (a, y1, z1), (-a, y1, z1), (-a, y0, z1)], lines, (0, 0, 1)), ([(-a, y0, z0), (-a, y1, z0), (a, y1, z0), (a, y0, z0)], lines, (0, 0, -1)), ([(a, y0, z0), (a, y0, z1), (-a, y0, z1), (-a, y0, z0)], lines, (0, -1, 0))]
    if not cloth:
        return Part(_patches(rows), LEATHERS[0]._replace(lay="own")), Part(_patches(pages), PAGES)
    lines, label, bands = BACKS[round(100 * high) % 3]
    for z in (band * high for band in bands):
        rows += [*back(z - 0.0025, z, small, 0.0, 0.0022), *back(z, z + 0.0025, small, 0.0022, 0.0)]
    gold = [row for z in (*(line * high for line in lines), *(band * high + off for band in bands for off in (-0.0050, 0.0036))) for row in back(z, z + 0.0014, (0, 0.05, 0, 0.01), 0.0003, 0.0003)]
    found = [Part(_patches(rows), cloth._replace(lay="own")), Part(_patches(pages), PAGES), Part(_patches(gold), GILDING._replace(lay="own"))]
    if label:
        found.append(Part(_patches(back(label[0] * high, label[1] * high, (left, right, *LETTERED) if lettered else (0, 0.1, 0, 0.1), 0.0003, 0.0003)), (LEATHERS[0] if lettered else LABEL)._replace(lay="own")))
    return tuple(found)


def _bound(number: int, high, deep, colour: Paint, lettered=False) -> tuple[Model, float]:
    """A volume in some colour, and half its thickness."""
    left, right = SPINES[number % len(SPINES)]
    cover, *rest = volume(number, high, deep, colour if colour in CLOTHS else None, lettered)
    return [Part(cover.mesh, colour._replace(lay="own")), *rest], (right - left) / 1.26


def books(x0, x1, y, z, tall, rng) -> Model:
    """A shelf full, from x0 to x1, with the spines about at y: whole sets, single ones, some that lean, and some that lie."""
    model, x, last = [], x0, 0.0
    while x1 - x > 0.045:
        some, room = rng.random(), x1 - x
        if some < 0.14 and room > 0.25:  # a few lie on top of each other
            up, long = z, rng.uniform(0.21, 0.25)
            for _ in range(rng.integers(3, 7)):
                number, colour = int(rng.integers(20)), (CLOTHS + LEATHERS)[rng.integers(12)]
                book, half = _bound(number, round(long - 0.01 * rng.integers(3), 3), 0.16, colour)
                if up + 2 * half > z + tall - 0.01:
                    break
                model += placed(book, (x + 0.002, y - rng.uniform(0, 0.012), up + half), rng.uniform(-0.03, 0.03), ACROSS)
                up += 2 * half
            x, last = x + long + 0.006, 0.0
            continue
        if some < 0.62:  # a set
            first, colour, high, deep = int(rng.integers(20)), (CLOTHS * 2 + LEATHERS)[rng.integers(18)], round(float(rng.uniform(0.215, 0.27)), 2), 0.16
            many = int(rng.integers(4, 11))
            row = [(min(first, 20 - many) + many - 1 - k, colour, high, deep) for k in range(many)]  # who stands in front of them reads from +x to -x
        else:
            row = [(int(rng.integers(20)), CLOTHS[rng.integers(6)], round(float(rng.uniform(0.17, 0.29)), 2), round(float(rng.uniform(0.13, 0.19)), 2)) for _ in range(rng.integers(1, 5))]
        for number, colour, high, deep in row:
            book, half = _bound(number, high, deep, colour, some < 0.62)
            if x + 2 * half > x1:
                return model
            model += placed(book, (x + half, y - 0.006 - (0.004 if some < 0.62 else 0.03) * rng.random(), z))
            x, last = x + 2 * half + 0.0006, high
        if last and rng.random() < 0.30 and x1 - x > 0.10:  # one leans on them
            a, high, deep = rng.uniform(0.10, 0.24), round(float(rng.uniform(0.19, 0.25)), 2), 0.15
            book, half = _bound(int(rng.integers(20)), high, deep, CLOTHS[rng.integers(6)])
            x += math.tan(a) * min(last, high * math.cos(a))
            model += placed(book, (x + half * math.cos(a), y - 0.015, z + half * math.sin(a)), 0, -a)
            x, last = x + 2 * half * math.cos(a) + 0.012, 0.0
    return model


def pile(x, y, z, count: int, seed=0, yaw=0.0, size=0.25) -> Model:
    """Some books that lie on each other, the big ones below, with their middle at x and y. Their spines look along y."""
    rng, model = np.random.default_rng([seed, 77]), []
    for k in range(count):
        long = round(size - 0.012 * k - 0.01 * int(rng.integers(2)), 3)
        book, half = _bound(int(rng.integers(20)), long, round(0.68 * size - 0.006 * k, 3), (CLOTHS + LEATHERS)[rng.integers(12)])
        turn = yaw + rng.uniform(-0.16, 0.16)
        flat = placed(book, (-long / 2, 0.32 * size, half), 0, ACROSS)
        model += placed(flat, (x, y, z), turn)
        z += 2 * half
    return model


def _lines(a: np.ndarray, b: np.ndarray, thick: float) -> Mesh:
    """Thin straight lines from each a to its b, that lie on z = 0."""
    side = (b - a)[:, ::-1] * (-1, 1)
    side *= thick / 2 / np.linalg.norm(side, axis=1, keepdims=True)
    corners = np.stack([a - side, b - side, b + side, a + side], axis=1).reshape(-1, 2)
    faces = np.arange(len(a))[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])
    return np.column_stack([corners, np.zeros(len(corners))]), faces.reshape(-1, 3)


# Letters of a quick hand, e l n u a o g t i s, each one line: how far in its direction, and how high, where small ones are 1 high
HAND = [np.array(line, dtype=float) for line in (
    ((0, 0.3), (0.42, 0.62), (0.36, 1), (0.10, 0.72), (0.14, 0.1), (0.36, 0), (0.70, 0.3)), ((0, 0.3), (0.40, 1.5), (0.34, 2.3), (0.14, 1.9), (0.10, 0.15), (0.26, 0), (0.55, 0.3)),
    ((0, 0.3), (0.16, 1), (0.14, 0), (0.40, 0.95), (0.52, 0.8), (0.48, 0.1), (0.62, 0), (0.85, 0.3)), ((0, 0.3), (0.16, 1), (0.14, 0.1), (0.30, 0), (0.50, 1), (0.48, 0.1), (0.62, 0), (0.85, 0.3)),
    ((0, 0.3), (0.50, 0.95), (0.22, 0.98), (0.05, 0.45), (0.18, 0), (0.50, 0.9), (0.46, 0.1), (0.60, 0), (0.85, 0.3)), ((0, 0.3), (0.34, 1), (0.08, 0.7), (0.14, 0.05), (0.36, 0.1), (0.44, 0.75), (0.34, 1), (0.80, 0.8)),
    ((0, 0.3), (0.50, 0.95), (0.20, 0.95), (0.08, 0.3), (0.48, 0.85), (0.36, -1.0), (0.10, -1.1), (0.80, 0.3)), ((0, 0.3), (0.26, 1.8), (0.16, 0.15), (0.30, 0), (0.55, 0.3)), ((0, 0.3), (0.16, 1), (0.14, 0.1), (0.28, 0), (0.55, 0.3)), ((0, 0.3), (0.28, 1.1), (0.40, 0.4), (0.20, 0), (0.60, 0.3)),
)]


@cache
def _handwriting(seed: int, lines: int, wide: float, high: float) -> Mesh:
    """What somebody wrote on a sheet, as thin strokes of a pen that lie on z = 0: a date, a greeting, a page of text and a name,
    or just one line."""
    rng, strokes = np.random.default_rng([seed, 78]), []
    for k in range(lines):
        at, down = 0.022 + (0.010 if k == 2 else 0.0), 0.032 + k * (high - 0.062) / lines
        end = (0.72 if lines == 1 else {0: 0.40, 1: 0.35, lines - 2: 0.45, lines - 1: 0.55}.get(k, 0.86 + rng.uniform(-0.05, 0.03))) * wide
        while at < end:
            word = [np.empty((0, 2))]
            for i in rng.choice(10, rng.integers(2, 9), p=(0.18, 0.09, 0.14, 0.08, 0.10, 0.09, 0.06, 0.08, 0.10, 0.08)):
                start = word[-1][-1, 0] if len(word) > 1 else 0.0
                word.append(HAND[i][0 if len(word) == 1 else 1 :] * (1, rng.uniform(0.85, 1.12)) + (start, rng.normal(0, 0.05)))
            p = np.concatenate(word) @ ((1, 0), (0.32, 1)) * 0.0027 + (at, 0.0008 * math.sin(40 * at + k))  # it leans to the right
            strokes.append(np.stack([p[:-1], p[1:]], axis=1) * (-1, -1) + (wide / 2, down - high / 2))
            at += float(np.ptp(p[:, 0])) + rng.uniform(0.0030, 0.0052)
    return _lines(*np.concatenate(strokes).transpose(1, 0, 2), 0.00042)


def letter(x, y, z, turn=0.0, seed=0, bend=0.045, lines=15, wide=0.21, high=0.29) -> Model:
    """A sheet of paper with writing on it, for who stands in front of it. One of its corners has bent up."""
    corner = np.array([1 if seed % 2 else -1, 1 if seed % 3 else -1]) / (wide, high)
    grid = np.stack(np.meshgrid(np.linspace(-wide / 2, wide / 2, 12), np.linspace(-high / 2, high / 2, 16), [0.0002], indexing="ij"), axis=-1)[:, :, 0]
    model = []
    for (v, f), colour, up in ((sheet(grid, 0.0002), SHEET, 0.0), (_handwriting(seed, lines, wide, high), INK, 0.0005)):
        lifted = np.column_stack([v[:, :2], v[:, 2] + up + bend * np.maximum(v[:, :2] @ corner - 0.62, 0) ** 2])
        model.append(Part(moved((lifted, f), (x, y, z), turn), colour))
    return model


def pen(x, y, z, turn, wood: Paint, ring: Paint, nib: Paint) -> Model:
    """One that is dipped into ink. Its end lies at that place, and it points in that direction."""
    lines = [(0, 0), (0.0028, 0.001), (0.0032, 0.004), (0.0034, 0.060), (0.0043, 0.120), (0.0040, 0.146)], [(0.0043, 0.146), (0.0043, 0.158), (0.0036, 0.159)], [(0.0034, 0.156), (0.0034, 0.166), (0.0026, 0.176), (0.0004, 0.189)]
    return [Part(moved(turned(line, 12), (x, y, z + 0.0043), turn, ACROSS), colour) for line, colour in zip(lines, (wood, ring, nib))]


def cutting_board(x, z, wood: Paint) -> Model:
    """It stands on its long edge at that height and leans on the wall, full of cuts. Its handle points to -x."""
    round_off = lambda corners: [(a + 0.025 * math.cos(t), b + 0.025 * math.sin(t)) for a, b, first in corners for t in first + np.linspace(0, ACROSS, 7)]
    body = round_off([(0.15, -0.09, -ACROSS), (0.15, 0.09, 0), (-0.10, 0.09, ACROSS), (-0.10, -0.09, 2 * ACROSS)])
    grip = round_off([(0.0, -0.007, -ACROSS), (0.0, 0.007, 0), (-0.225, 0.007, ACROSS), (-0.225, -0.007, 2 * ACROSS)])
    rng = np.random.default_rng(81)
    at, turn = np.clip(rng.normal(0, (0.050, 0.030), (170, 2)), (-0.11, -0.070), (0.13, 0.070)), rng.normal(ACROSS, 0.22, 170)
    way = np.column_stack([np.cos(turn), np.sin(turn)]) * rng.uniform(0.004, 0.033, (170, 1))
    cuts = moved(_lines(at - way, at + way, 0.00026), (0, 0.0101, 0), 0, 0, -ACROSS)
    model = [Part(join(upright(body, 0.010), upright(grip, 0.0094)), wood), Part(tiled([disc(-0.226, 0, 0.0075, n=14)], depth=0.0098), HOLE), Part(cuts, CUT)]
    return placed(model, (x, 0.030, z + 0.1152), 0, 0, 0.16)


# ---------------------------------------------------------------- cloths


def towel(x, y, z, wide, long, back, cloth: Paint, stripes: Paint, round_by=0.0165) -> Model:
    """A tea towel over a bar along x at y and z. It falls in folds, so far in front of the bar and so far behind it, and has stripes near its end."""
    ends, over = long - np.array([0.085, 0.073, 0.066, 0.060, 0.054, 0.042, 0.0]), round_by * ACROSS
    s = np.concatenate([np.linspace(-back, -over, 5), np.linspace(-over, over, 9)[1:-1], np.linspace(over, ends[0], 10)[:-1], ends])
    u, loose, around = np.linspace(-1, 1, 45)[:, None], np.clip(s / 0.28, 0, 1) ** 0.8, np.clip(s, -over, over) / round_by
    wave = 0.55 * np.sin(4.4 * u + 0.6 + 2 * s) + 0.35 * np.sin(7.9 * u + 2.1 - 3 * s) + 0.15 * np.sin(12.6 * u + 4.0)
    p = np.stack([
        x + 0.5 * wide * u * (1 - 0.07 * loose) + 0 * s,
        y + round_by * np.sin(around) + (0.0015 + 0.0105 * loose) * wave - 0.006 * loose,
        z + round_by * np.cos(around) - np.maximum(np.abs(s) - over, 0) - loose * (0.010 * u + 0.004 * np.sin(5 * u)),
    ], axis=-1)
    first = len(s) - len(ends)
    bands = [sheet(p[:, a : b + 1], 0.0022) for a, b in ((0, first), *((k, k + 1) for k in range(first, len(s) - 1)))]
    return [Part(join(*bands[::2]), cloth), Part(join(*bands[1::2]), stripes)]


def runner(x0, x1, y0, y1, h, drop, cloth: Paint, border: Paint) -> Model:
    """A strip of linen that lies a little askew on a cabinet and hangs down at both ends of it, with a woven border, lace along
    its sides and a fringe, and with creases where it was folded."""
    middle, half, between, askew = (x0 + x1) / 2, (x1 - x0) / 2, (y0 + y1) / 2, 0.009
    crease, lines = 0.004 * np.arange(-3, 4), np.array([0.012, 0.0175, 0.022, 0.0245])  # how the border lies at each edge
    flat = np.unique(np.concatenate([np.linspace(0, half - 0.005, 8), half / 2 + crease, half - 0.045 - lines]))[::-1]
    end = [(half + a, h - 0.003 - (drop - 0.003) * b, b) for a, b in ((0.0022, 1.0), (0.0024, 0.5), (0.0024, 0.0))] + [(half + 0.0016, h - 0.0012, 0), (half - 0.0006, h - 0.0002, 0)]
    end = np.array([*end, *((x, h + 0.0002 + 0.0008 * math.exp(-(((x - half / 2) / 0.006) ** 2)), 0) for x in flat)])
    line = np.vstack([end * (-1, 1, 1), end[-2::-1]])
    y = np.unique(np.concatenate([[y0, y1], y0 + lines, y1 - lines, np.linspace(y0 + 0.03, y1 - 0.03, 12), between + crease]))[:, None]
    x, hangs = line[:, 0], line[:, 2]
    bulge = lambda x, y, hangs: middle + x + np.sign(x) * hangs * 0.0045 * (1 + np.sin(37 * y + 2 * np.sign(x)))
    p = np.stack(np.broadcast_arrays(
        bulge(x, y, hangs), y + askew * x,
        line[:, 1] + 0.0006 * np.exp(-(((y - between) / 0.006) ** 2)) * (line[:, 1] > h),
    ), axis=-1)
    woven = [np.any([(at > a) & (at < b) for a, b in (lines[:2], lines[2:])], axis=0) for at in (np.minimum(y[1:, 0] - y0, y1 - y[:-1, 0]), half - 0.045 - np.abs(x[1:] + x[:-1]) / 2)]
    mesh = sheet(p, 0.0006)
    number = np.zeros(len(mesh[1]), dtype=int)
    number[: 4 * woven[0].size * woven[1].size] = np.tile((woven[0][:, None] | woven[1]).ravel(), 4)
    fringe = [block((0.0004, 0.0009, 0.012), (float(np.interp(at, y[:, 0], p[:, k, 0])), at + askew * x[k], h - drop - 0.011)) for k in (0, -1) for at in np.arange(y0 + 0.002, y1, 0.0042)]
    turn, loops = np.linspace(0, math.pi, 6), np.arange(0.006 - half - drop, half + drop - 0.006, 0.012)
    bows = np.concatenate([np.stack([(loops[:, None] + s + 0.0063 * np.cos(turn)), np.full((len(loops), 6), 0.0002 + 0.9 * s) + 0.0068 * np.sin(turn)], axis=-1) for s in (0, 0.006)])
    (v, f), lace = _lines(bows[:, :-1].reshape(-1, 2), bows[:, 1:].reshape(-1, 2), 0.0012), []
    for side, edge, faces in ((1, y1, f), (-1, y0, f[:, ::-1])):
        over = np.maximum(np.abs(v[:, 0]) - half, 0)
        x, y = np.clip(v[:, 0], -half, half) + np.where(over > 0, 0.0028 * np.sign(v[:, 0]), 0), edge + side * v[:, 1]
        lace.append((np.column_stack([bulge(x, y, over / drop), y + askew * x, h + 0.0004 - over]), faces))
    return [*shaded(mesh, number, (cloth, border)), Part(join(*fringe, *lace), cloth)]


# ---------------------------------------------------------------- crates

UP = 0.62, (([(0.31, 0), (0.31, 0.56)], 0), ([(0, 0.60), (0.31, 0.95), (0.62, 0.60)], 0))  # an arrow, for the side that is to stay up


def stencilled(words: str, high: float, x, y, z, seed=0, thick=0.17) -> Mesh:
    """Letters that somebody brushed through a stencil, so that they have gaps, and that have come off here and there along the grain.
    They look along y, with the middle of their lower edge there. ^ is an arrow."""
    marks, step = [UP if c == "^" else STROKES[c] for c in words], 0.04
    long = sum(wide + 0.26 for wide, _ in marks)
    right, up = np.meshgrid(np.arange(0, long + step, step), np.arange(-0.12, 1.12 + step, step))
    p, ink, at = np.stack([right, up], axis=2).reshape(-1, 1, 2), np.full(right.size, -1.0), 0.13
    for wide, strokes in marks:
        bridge = 0.04 if strokes is not UP[1] else -1.0
        for line, round_by in strokes:
            q = bent(line, round_by, 6) + (at, 0)
            way = np.diff(q, axis=0)
            along = np.clip(((p - q[:-1]) * way).sum(axis=2) / (way**2).sum(axis=1), 0, 1)
            inside = thick / 2 - np.linalg.norm(p - q[:-1] - along[..., None] * way, axis=2).min(axis=1)
            ink = np.maximum(ink, np.minimum(inside, np.abs(p[:, 0, 0] - at - wide / 2) - bridge))
        at += wide + 0.26
    worn = 0.70 - humps(np.column_stack([p[:, 0] * (1.0, 5.0), np.zeros(len(p))]), 0.9, 90 + seed)
    grid = np.dstack([x - (right - long / 2) * high, np.full(right.shape, float(y)), z + up * high])
    return parted(net(grid), -np.minimum(ink, 0.25 * worn))[0]


def tea_chest(w, d, h, ply: Paint, tin: Paint, seed=0) -> Model:
    """A box of plywood whose edges are covered with tin, centred on x and with its back at y = 0. Its lid is at h."""
    rng, s, wide, thin = np.random.default_rng([seed, 80]), w / 2, 0.025, 0.0008
    sides = [board(-s, s, 0, d, h - 0.005, h), board(-s, s, 0, 0.005, 0, h - 0.005), board(-s, s, d - 0.005, d, 0, h - 0.005), *(board(a, a + 0.005, 0.005, d - 0.005, 0, h - 0.005) for a in (-s, s - 0.005))]
    strips, nails = [], []

    def edge(at, along, out) -> None:
        """A strip of tin on one face, a little askew, with a row of nails. It lies around `at`, reaches that far along and faces out."""
        half = np.where(np.abs(out) > 0, thin / 2, np.where(np.abs(along) > 0, np.abs(along), wide / 2))
        strips.append(moved(block(tuple(half)), np.add(at, np.multiply(out, thin / 2 + rng.uniform(0, 0.0004))), *rng.normal(0, 0.0012, 3)))
        for t in np.linspace(-1, 1, max(2, round(2 * np.abs(along).max() / 0.062)))[1:-1] + rng.normal(0, 0.02):
            nails.append(put(cylinder(0.0034, 0.0007, sides=7), np.add(at, np.multiply(along, t)) + np.multiply(out, thin + 0.0007), out))

    for z in (wide / 2, h - wide / 2):
        edge((0, d, z), (s, 0, 0), (0, 1, 0))
        for a in (1, -1):
            edge((a * s, d / 2, z), (0, d / 2, 0), (a, 0, 0))
    for b in (wide / 2, d - wide / 2):
        edge((0, b, h), (s, 0, 0), (0, 0, 1))
        for a in (1, -1):
            edge((a * s, b, h / 2), (0, 0, h / 2), (a, 0, 0))
    for x in (s - wide / 2, wide / 2 - s):
        edge((x, d, h / 2), (0, 0, h / 2), (0, 1, 0))
        edge((x, d / 2, h), (0, d / 2, 0), (0, 0, 1))
    return [Part(join(*sides), ply), Part(join(*strips, *nails), tin)]


def crate(w, d, h, woods, nail: Paint, inside: Paint, seed=0, slats=5, battens=True) -> Model:
    """A box of rough boards that are nailed together, centred on x and with its back at y = 0. Its lid is at h."""
    rng, thick, wide = np.random.default_rng([seed, 79]), 0.013, 0.055
    boards: dict[Paint, list[Mesh]] = {}
    nails: list[Mesh] = []

    def nailed(x0, x1, y0, y1, z0, z1, level=False) -> None:
        """One board, a little askew."""
        turns = rng.normal(0, 0.0025, 3) * ((1, 0, 0) if level else (1, 1, 1))
        half, at = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        boards.setdefault(woods[rng.integers(len(woods))], []).append(moved(block(half), at, *turns))

    x, step, rows = w / 2, (h - thick) / slats, 5
    for k in range(slats):
        low, high = k * step + rng.uniform(0.002, 0.005), (k + 1) * step - rng.uniform(0.002, 0.005)
        for y0 in (thick, d - 2 * thick):
            nailed(rng.uniform(0, 0.003) - x, x - rng.uniform(0, 0.003), y0, y0 + thick, low, high)
        for x0 in (-x, x - thick):
            nailed(x0, x0 + thick, 2 * thick, d - 2 * thick, low, high)
        for s in (1, -1):
            for z in (low + 0.22 * step, high - 0.22 * step):
                at = (s * (x - 0.5 * wide + rng.uniform(-0.012, 0.012)), d if battens else d - thick, z)
                nails.append(put(cylinder(0.0036, 0.0008, sides=7), at, (0, 1, 0)))
                nails.append(put(cylinder(0.0036, 0.0008, sides=7), (s * x, d - rng.uniform(0.032, 0.045), z), (s, 0, 0)))
    if battens:
        for y0 in (0.0, d - thick):
            for a in (-x, x - wide):
                nailed(a, a + wide, y0, y0 + thick, 0.0, h - thick - 0.002)
    across = d / rows
    for k in range(rows):
        nailed(rng.uniform(-0.002, 0.004) - x, x - rng.uniform(-0.002, 0.004), k * across + rng.uniform(0.001, 0.004), (k + 1) * across - rng.uniform(0.001, 0.004), h - thick, h, True)
        for s in (1, -1):
            nails += [cylinder(0.0036, 0.0008, (s * (x - rng.uniform(0.012, 0.020)), (k + b) * across, h - 0.0002), 7) for b in (0.28, 0.72)]
    filled = board(0.024 - x, x - 0.024, 0.036, d - 0.036, 0.004, h - 0.022)
    return [*(Part(join(*some), wood) for wood, some in boards.items()), Part(join(*nails), nail), Part(filled, inside)]


def handle_of_rope(x, y, z, side: int, wide=0.13) -> Mesh:
    """It hangs from two holes in the side of a crate at x."""
    s = np.linspace(-1, 1, 15)
    hang = np.column_stack([x + side * (0.004 + 0.012 * np.sqrt(np.maximum(1 - s**2, 0))), y + 0.5 * wide * s, z - 0.062 * np.sqrt(np.maximum(1 - s**4, 0))])
    return pipe([(x - 0.005 * side, y - 0.5 * wide, z), *hang, (x - 0.005 * side, y + 0.5 * wide, z)], 0.0085, 0.0, 10)
