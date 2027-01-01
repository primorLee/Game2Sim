"""What stands in the polar station of level 8: machines, containers, bunks, racks, ice and snow.

As in haul.furniture a piece has its back at y = 0, reaches into the room along y and is centred on
x = 0. Those that stand freely are centred on both axes. All of it is our own design.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull

from haul import forms, joinery, parlour
from haul import hardware as hw
from haul.fine import folds, humps, lathe, net, thinned
from haul.furniture import Glow, Piece, Spot, _slab, _solid
from haul.house import CUT, DOOR_HIGH
from haul.paint import Paint, paint
from haul.shapes import Box, Mesh, Model, Part, Skin, apart, block, cylinder, ellipsoid, join, merged, moved, parted, placed, prism, ring, scaled, split, tube, turned, upright
from haul.small_goods import combed
from haul.stuff import real, scan, wide_of


def enamel(colour: str, rough=0.48, wide=0.5, **more) -> Paint:
    """Paint on steel that has been washed and bumped for thirty years."""
    return real("PaintedMetal001", colour, rough=rough, wide=wide, **{"lay": "grain", **more})



def sprayed(colour: str, rough=0.42) -> Paint:
    """The paint of cabinets and lockers, which has only become dull."""
    return real("painted_plaster_wall", colour, rough=rough, wide=1.2, lay="grain")


STEEL, PLATE = real("Metal038", "8b8e91", rough=0.42, wide=0.8, lay="grain"), enamel("66707a")
GUN, BLACK, RUBBER = enamel("30353a", 0.52), real("Plastic012A", "1d1d1f", rough=0.48, lay="grain"), real("Plastic006", "202022", rough=0.85, lay="grain")
WHITE, GREY = real("Wallpaper001B", "c6c7c0", rough=0.42, lay="grain"), enamel("9aa0a2")
ORANGE, RUST, YELLOW = enamel("9a5834"), real("rust_coarse_01", "7a4a2c"), real("used_metal_yellow", "b3893a", rough=0.5, wide=1.6, lay="grain")
BLUE, TEAL, RED, GREEN = enamel("2f5375"), enamel("35605f"), enamel("8e2f26"), enamel("44604a")
WOOD, WOOD_DARK = real("plywood", "93724a", rough=0.62, wide=0.8), real("old_wood_floor", "5f4a38", rough=0.7, wide=1.4)
CLOTH, LINEN = real("Fabric022", "35485c", rough=0.95), real("rough_linen", "bfbcb0", rough=0.95)
SNOW = real("Snow010A", "d3dce3", rough=0.9)
ICE, ICE_DARK, ICE_DEEP = real("Ice004", "a3c6d2", rough=0.10, wide=0.9, coat=0.8), real("Ice003", "64899c", rough=0.10, wide=0.9, coat=0.8), real("Ice003", "2f5468", rough=0.12, wide=0.9, coat=0.8)
PANE, DARK_PANE = paint("a8dcec", rough=0.04, clear=0.72), paint("13212b", rough=0.06)
LED_GREEN, LED_RED = paint("4dff8a", glow=3.0), paint("ff3b2a", glow=3.5)
LED_AMBER, LED_BLUE = paint("ffb02e", glow=3.0), paint("46b4ff", glow=3.0)
LAMP_WHITE, LAMP_WARM, LAMP_ORANGE = paint("e8f5ff", glow=5.0), paint("ffd9a0", glow=5.0), paint("ff8a1e", glow=5.0)
SCREEN, SCREEN_BLUE, SCREEN_DARK = paint("38e883", glow=1.3), paint("5cc0ff", glow=1.4), paint("0a1f16", rough=0.08, glow=0.15)
VIAL_TEAL, VIAL_GREEN, VIAL_AMBER = paint("42e0cf", glow=1.2), paint("9be24b", glow=1.2), paint("ffb347", glow=1.0)

COLD, AMBER_LIGHT, WARM_LIGHT = (0.62, 0.80, 1.0), (1.0, 0.55, 0.18), (1.0, 0.78, 0.50)
TEAL_LIGHT, GREEN_LIGHT, RED_LIGHT = (0.35, 1.0, 0.90), (0.40, 1.0, 0.55), (1.0, 0.22, 0.12)

# What only the pieces below are made of
FRAME, ZINC, BRUSHED = real("used_metal_grey", "626a6e", rough=0.5, wide=1.3, lay="grain"), real("Metal038", "8c8f91", rough=0.46, metal=0.5, wide=0.6, lay="grain"), real("Metal009", "9c9fa1", rough=0.36, metal=0.55)
CHROME, IRON, BRASS = real("Metal063", "a3a6a8", rough=0.22, metal=0.7), real("Metal028", "303336", rough=0.5, metal=0.5), real("Metal007", "a08048", rough=0.36)
TREAD, HOLE = real("DiamondPlate009", "5d6265", rough=0.42, metal=0.5), paint("0b0c0d", rough=0.95)
BEIGE, IVORY = real("Plastic010", "a9a18c", rough=0.55, lay="grain"), real("Paper003", "cdc7b4", rough=0.3, coat=0.7)
SHEET, INK, CHALK = real("Paper001", "d0cdc0", rough=0.8), paint("26282c", rough=0.8), paint("c9cac4", rough=0.6)
PEBBLE, PEBBLE_DARK = sprayed("8d918b"), sprayed("6d726e", 0.45)


# ---------------------------------------------------------------- shapes


def hull(points) -> Mesh:
    """The smallest convex shape around points, with flat faces like broken ice."""
    found = ConvexHull(np.asarray(points, dtype=float))
    faces = np.array([t if np.dot(np.cross(*(found.points[t[1:]] - found.points[t[0]])), e[:3]) > 0 else t[::-1] for t, e in zip(found.simplices, found.equations)])
    kept, faces = np.unique(faces, return_inverse=True)
    return found.points[kept], faces.reshape(-1, 3)


def rock(radii, center=(0, 0, 0), seed=0, count=26) -> Mesh:
    """Something round with flat faces."""
    p = np.random.default_rng(seed).normal(size=(count, 3))
    return hull(p / np.linalg.norm(p, axis=1)[:, None] * radii + center)


def chunk(x0, x1, y0, y1, z0, z1, seed=0, rough=0.10) -> Mesh:
    """A block of ice as a saw and a hammer leave it: with a flat foot and corners broken off."""
    rng = np.random.default_rng(seed)
    low, size = np.array([x0, y0, z0]), np.array([x1 - x0, y1 - y0, z1 - z0])
    points = []
    for corner in np.ndindex(2, 2, 2):
        for k in range(3):
            p = np.array(corner, dtype=float)
            p[k] = abs(p[k] - rng.uniform(0.3, 1.6) * rough)
            points.append(low + p * size)
    return hull(points)


def spike(at, tip, radius, seed=0, sides=5) -> Mesh:
    """A crystal from one point to another."""
    rng = np.random.default_rng(seed)
    at, tip = np.asarray(at, dtype=float), np.asarray(tip, dtype=float)
    way = tip - at
    side = np.cross(way, (0.3, 0.9, 0.2))
    side /= np.linalg.norm(side)
    up = np.cross(way / np.linalg.norm(way), side)
    a = np.arange(sides) * math.tau / sides + rng.uniform(0, 1)
    around = [math.cos(t) * side + math.sin(t) * up for t in a]
    points = [at + radius * 0.8 * r for r in around] + [at + way * rng.uniform(0.25, 0.45) + radius * rng.uniform(0.85, 1.15) * r for r in around]
    return hull([*points, tip])


def sheet(*points) -> Mesh:
    """A flat field with these corners, counter-clockwise for whoever looks at it."""
    return np.array(points, dtype=float), np.array([[0, i, i + 1] for i in range(1, len(points) - 1)])


def flat(points, y) -> Mesh:
    """A flat upright field with corners at these x and z. It looks away from y = 0."""
    p = np.asarray(points, dtype=float)
    x, z = p.T
    if (np.dot(x, np.roll(z, -1)) > np.dot(np.roll(x, -1), z)) == (y > 0):
        p = p[::-1]
    return sheet(*np.column_stack([p[:, 0], np.full(len(p), y), p[:, 1]]))


def field(x0, x1, z0, z1, y) -> Mesh:
    """A flat upright field that looks along y."""
    return sheet((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1))


def disc(radius, at, sides=20) -> Mesh:
    """A flat round field that looks along y."""
    a = -np.arange(sides) * math.tau / sides
    return sheet(*(np.column_stack([radius * np.cos(a), np.zeros(sides), radius * np.sin(a)]) + at))


def patch(rx, ry, seed=0, thick=0.004, sides=22) -> Mesh:
    """Something spilt or blown onto the floor."""
    rng = np.random.default_rng(seed)
    a = np.arange(sides) * math.tau / sides
    r = 1 + sum(rng.uniform(0.05, 0.16) * np.sin(k * a + rng.uniform(0, 6)) for k in (2, 3, 5))
    return prism(np.column_stack([rx * r * np.cos(a), ry * r * np.sin(a)]), 0.0, thick)


def heap(w, d, h, seed=0, nx=18, ny=9) -> Mesh:
    """Snow blown against a wall, which is at y = 0."""
    rng = np.random.default_rng(seed)
    x, y = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, ny), indexing="ij")
    waves = sum(rng.uniform(0.05, 0.14) * np.sin(rng.uniform(1.5, 5) * x + rng.uniform(1, 4) * y + rng.uniform(0, 6)) for _ in range(4))
    z = h * np.clip((1 - np.abs(x) ** 2.4) * (1 - y) ** 1.5 * (1 + waves), 0, None)
    v = np.column_stack([(w / 2 * x).ravel(), (d * y).ravel(), z.ravel()])
    i, j = (k.ravel() for k in np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="ij"))
    a = i * ny + j
    return v, np.vstack([np.column_stack([a, a + ny, a + ny + 1]), np.column_stack([a, a + ny + 1, a + 1])])


LINES = hw.STROKES | {  # plain letters as on road signs, in the way of hardware.STROKES
    "-": (0.40, (([(0, 0.44), (0.40, 0.44)], 0),)),
    "B": (0.60, (([(0, 0.5), (0, 1), (0.54, 1), (0.54, 0.52), (0, 0.52)], (0, 0.22, 0.22)), ([(0, 0.52), (0.60, 0.52), (0.60, 0), (0, 0), (0, 0.52)], (0.25, 0.25, 0)))),
    "C": (0.60, (([(0.60, 0.68), (0.60, 1), (0, 1), (0, 0), (0.60, 0), (0.60, 0.32)], 0.28),)),
    "D": (0.62, (([(0, 0.5), (0, 1), (0.62, 1), (0.62, 0), (0, 0), (0, 0.5)], (0, 0.30, 0.30, 0)),)),
    "E": (0.50, (([(0, 0), (0, 1)], 0), ([(-0.08, 1), (0.50, 1)], 0), ([(0, 0.52), (0.43, 0.52)], 0), ([(-0.08, 0), (0.50, 0)], 0))),
    "F": (0.48, (([(0, 0), (0, 1)], 0), ([(-0.08, 1), (0.48, 1)], 0), ([(0, 0.52), (0.42, 0.52)], 0))),
    "G": (0.62, (([(0.60, 0.72), (0.60, 1), (0, 1), (0, 0), (0.60, 0), (0.60, 0.46), (0.34, 0.46)], (0.28, 0.28, 0.28, 0.28, 0)),)),
    "I": (0.10, (([(0.05, 0), (0.05, 1)], 0),)),
    "J": (0.48, (([(0.48, 1), (0.48, 0), (0, 0), (0, 0.24)], 0.24),)),
    "K": (0.60, (([(0, 0), (0, 1)], 0), ([(0.56, 1), (0, 0.38)], 0), ([(0.20, 0.60), (0.60, 0)], 0))),
    "M": (0.74, (([(0, 0), (0, 1)], 0), ([(0, 1), (0.37, 0.3), (0.74, 1)], 0), ([(0.74, 1), (0.74, 0)], 0))),
    "N": (0.62, (([(0, 0), (0, 1)], 0), ([(0, 1), (0.62, 0)], 0), ([(0.62, 0), (0.62, 1)], 0))),
    "O": (0.64, (([(0.32, 0), (0.64, 0), (0.64, 1), (0, 1), (0, 0), (0.32, 0)], 0.30),)),
    "P": (0.58, (([(0, 0), (0, 1)], 0), ([(-0.08, 1), (0.58, 1), (0.58, 0.45), (0, 0.45)], 0.26))),
    "Q": (0.66, (([(0.32, 0), (0.64, 0), (0.64, 1), (0, 1), (0, 0), (0.32, 0)], 0.30), ([(0.38, 0.26), (0.68, -0.06)], 0))),
    "R": (0.60, (([(0, 0), (0, 1)], 0), ([(-0.08, 1), (0.57, 1), (0.57, 0.46), (0, 0.46)], 0.26), ([(0.28, 0.46), (0.60, 0)], 0))),
    "S": (0.56, (([(0.56, 0.74), (0.56, 1), (0, 1), (0, 0.51), (0.56, 0.51), (0.56, 0), (0, 0), (0, 0.26)], 0.23),)),
    "T": (0.58, (([(-0.02, 1), (0.60, 1)], 0), ([(0.29, 1), (0.29, 0)], 0))),
    "V": (0.66, (([(0, 1), (0.33, 0)], 0), ([(0.33, 0), (0.66, 1)], 0))),
    "W": (0.94, (([(0, 1), (0.23, 0)], 0), ([(0.23, 0), (0.47, 0.92)], 0), ([(0.47, 0.92), (0.71, 0)], 0), ([(0.71, 0), (0.94, 1)], 0))),
    "X": (0.62, (([(0, 0), (0.62, 1)], 0), ([(0, 1), (0.62, 0)], 0))),
    "Y": (0.64, (([(0, 1), (0.32, 0.46)], 0), ([(0.64, 1), (0.32, 0.46)], 0), ([(0.32, 0.46), (0.32, 0)], 0))),
    "Z": (0.58, (([(0, 1), (0.60, 1)], 0), ([(0.55, 1), (0.03, 0)], 0), ([(-0.02, 0), (0.60, 0)], 0))),
    "1": (0.30, (([(0, 0.76), (0.20, 1), (0.20, 0)], 0),)),
    "3": (0.56, (([(0, 0.78), (0, 1), (0.54, 1), (0.54, 0.53), (0.18, 0.53)], (0.2, 0.22, 0.22)), ([(0.18, 0.53), (0.56, 0.53), (0.56, 0), (0, 0), (0, 0.22)], (0.24, 0.24, 0.2)))),
    "4": (0.60, (([(0.44, 1), (0, 0.26), (0.62, 0.26)], 0), ([(0.46, 0), (0.46, 0.56)], 0))),
    "5": (0.56, (([(0.53, 1), (0.04, 1), (0, 0.55), (0.56, 0.60), (0.56, 0), (0, 0), (0, 0.20)], (0, 0, 0.24, 0.24, 0.2)),)),
    "6": (0.58, (([(0.54, 0.80), (0.54, 1), (0, 1), (0, 0), (0.58, 0), (0.58, 0.56), (0, 0.56)], (0.2, 0.28, 0.28, 0.26, 0.26)),)),
    "7": (0.54, (([(0, 1), (0.56, 1)], 0), ([(0.52, 1), (0.16, 0)], 0))),
    "8": (0.58, (([(0.29, 0.53), (0.54, 0.53), (0.54, 1), (0.04, 1), (0.04, 0.53), (0.29, 0.53)], 0.22), ([(0.29, 0), (0.58, 0), (0.58, 0.53), (0, 0.53), (0, 0), (0.29, 0)], 0.25))),
    "9": (0.58, (([(0.04, 0.20), (0.04, 0), (0.58, 0), (0.58, 1), (0, 1), (0, 0.44), (0.58, 0.44)], (0.2, 0.28, 0.28, 0.26, 0.26)),)),
}
DOTS = {"M": 5, "W": 5, "N": 4, "Q": 4, "I": 1, " ": 2, "1": 2}  # how wide each letter is, if it is five high. The others are 3


def wide_as(text: str) -> int:
    return sum(DOTS.get(c, 3) + 1 for c in text) - 1


def letters(text: str, size: float, at=(0, 0, 0), thick=0.18) -> Mesh:
    """Painted with their middle there, to be read by whoever looks along -y. They are five times `size` high."""
    high, wides = 5 * size, [LINES[c][0] for c in text]
    space = (wide_as(text) / 5 - sum(wides)) / max(len(text) - 1, 1)
    x, found = -(sum(wides) + space * (len(text) - 1)) / 2, []
    for c, wide in zip(text, wides):
        for line, round_by in LINES[c][1]:
            p = hw.bent(line, round_by, 5)
            along = np.gradient(p, axis=0)
            side = np.column_stack([-along[:, 1], along[:, 0]]) * thick / 2 / np.linalg.norm(along, axis=1, keepdims=True)
            rim = np.stack([p - side, p + side])
            found.append(net(np.stack([-(x + rim[..., 0]), 0 * rim[..., 0], rim[..., 1] - 0.5], axis=2) * high + np.asarray(at, dtype=float)))
        x += wide + space
    return join(*found)


def writing(x0, x1, z, high, seed=0, full=1.0, y=0.0) -> Mesh:
    """A line of small print that nobody could read from where he stands. It begins at x1, its lower edge is at z and
    it looks along y. `full` is how far across it goes."""
    rng, wide, found = np.random.default_rng([seed, round(1e4 * abs(z)), round(1e4 * abs(x1))]), 0.66 * high, []
    at, end, t = x1, x1 - full * (x1 - x0), 0.22 * high
    while at - wide > end:
        if rng.random() > 0.17:
            a, b, kind = at, at - 0.74 * wide, rng.integers(5)
            found.append(field(a - t, a, z, z + high, y) if kind else field((a + b - t) / 2, (a + b + t) / 2, z, z + high, y))
            found += [field(b, a, z + h * (high - t), z + h * (high - t) + t, y) for h in ((0.0, 1.0), (1.0, 0.5), (0.0, 0.5), (1.0,), (0.0,))[kind]]
            if kind in (0, 2) and rng.random() < 0.7:
                found.append(field(b, b + t, z, z + high, y))
        at -= wide
    return join(*found) if found else field(x1 - t, x1, z, z + high, y)


def _lay(mesh: Mesh, at, axis="y") -> Mesh:
    """What stands on z = 0, laid along x or y with its foot there."""
    return moved(mesh, at, *{"x": (0, math.pi / 2, 0), "y": (0, 0, -math.pi / 2), "z": (0, 0, 0)}[axis])


def _surface(grid, colour: Paint, back=False) -> Part:
    """A surface through rows and columns of points, over which a photograph lies without a seam."""
    grid = np.asarray(grid, dtype=float)
    far = [np.cumsum(np.insert(np.linalg.norm(np.diff(grid, axis=a), axis=2), 0, 0.0, axis=a), axis=a) for a in (0, 1)]
    return Part(forms.sheet(grid, forms.normals_of(grid, back), np.dstack(far[::-1] if back else far) / wide_of(colour), back), colour._replace(lay="own"))


def _dyed(cloth: Paint, colour: Paint) -> Paint:
    """A cloth in the colour of some other paint."""
    return cloth._replace(red=colour.red, green=colour.green, blue=colour.blue)


def _halves(mesh: Mesh, z: float) -> tuple[Mesh | None, Mesh | None]:
    """What of a mesh is below a height and what is above it. Our own shapes are closed again there, scans stay open."""
    v, z = np.asarray(mesh[0], dtype=float), z + 0.0007  # hardly any corner is exactly there
    if v[:, 2].max() <= z or v[:, 2].min() >= z or isinstance(mesh, Skin) or len(mesh[1]) > 4000:
        return split(mesh, z)
    halves = [], []
    for one in apart(mesh):
        for half, found, turn in zip(split(one, z), halves, (1, -1)):
            if half is None:
                continue
            v, f = np.asarray(half[0], dtype=float), np.asarray(half[1])
            a, b, c = (v[f[:, i]] - (0, 0, z) for i in range(3))  # seen from the cut its volume is right, although it is open there
            if abs((a * np.cross(b, c)).sum()) / 3 < 0.006 * np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2:  # as thin as sheet metal
                found.append((v, f))
                continue
            found.append((v, f))
            there = np.abs(v[:, 2] - z) < 1e-6
            if not there.any():
                continue
            places, which = np.unique(v[there].round(6), axis=0, return_inverse=True)
            number = np.full(len(v), -1)
            number[there] = np.ravel(which)
            edges = number[f[:, [0, 1, 1, 2, 2, 0]]].reshape(-1, 2)
            edges = edges[(edges >= 0).all(axis=1)]
            loops, loop = connected_components(coo_matrix((np.ones(len(edges)), edges.T), shape=(len(places),) * 2), directed=False)
            for rim in (places[loop == i] for i in range(loops)):  # a hoop is cut at two places
                if len(rim) > 2:
                    middle = rim.mean(axis=0)
                    rim = rim[np.argsort(np.arctan2(*(rim - middle)[:, 1::-1].T))][::turn]
                    i = np.arange(len(rim))
                    found.append((np.vstack([middle, rim]), np.column_stack([0 * i, i + 1, (i + 1) % len(rim) + 1])))
    return tuple(join(*found) if found else None for found in halves)


class Kit:
    """Puts a piece together."""

    def __init__(self):
        self.parts: list[tuple[Mesh, Paint]] = []
        self.solids: list[Box] = []
        self.spots: list[Spot] = []
        self.glows: list[Glow] = []

    def add(self, colour: Paint, *meshes: Mesh) -> None:
        self.parts += [(mesh, colour) for mesh in meshes]

    def have(self, model: Model, at=(0, 0, 0), yaw=0.0, lean=0.0, roll=0.0, cell=0.0) -> None:
        """Something whole, such as a scan. With `cell` it gets fewer triangles, which are about that long."""
        self.parts += [(thinned(mesh, cell) if cell and isinstance(mesh, Skin) else mesh, colour) for mesh, colour in placed(model, at, yaw, lean, roll)]

    def slab(self, colour: Paint, x0, x1, y0, y1, z0, z1, round_by=0.0, solid=False) -> None:
        self.add(colour, _slab(x0, x1, y0, y1, z0, z1, round_by))
        if solid:
            self.solid(x0, x1, y0, y1, z0, z1)

    def solid(self, *sides) -> None:
        self.solids.append(_solid(*sides))

    def drum(self, colour: Paint, at, radius, half, axis="z", sides=20, top=None) -> None:
        turn = {"x": (0, 0, math.pi / 2, 0), "y": (0, 0, 0, -math.pi / 2), "z": (0, 0, 0, 0)}[axis]
        self.add(colour, moved(cylinder(radius, half, sides=sides, top_radius=top), at, *turn[1:]))

    def rod(self, colour: Paint, points, radius, sides=8) -> None:
        self.add(colour, tube(points, radius, sides))

    def bolts(self, places, out=(0, 1, 0), radius=0.007, colour=ZINC) -> None:
        """Heads of bolts that all look the same way."""
        head = turned([(0, 0), (radius, 0), (radius, 0.5 * radius), (0.84 * radius, 0.66 * radius), (0, 0.66 * radius)], 6)
        self.add(colour, join(*(hw.put(head, at, out) for at in places)))

    def screws(self, places, out=(0, 1, 0), radius=0.0045, colour=ZINC) -> None:
        """Round heads with a slot, as they hold the sheet metal of fronts."""
        head = lathe([(radius, 0), (radius, 0.25 * radius), (0.6 * radius, 0.62 * radius), (0, 0.72 * radius)], 10)
        self.add(colour, join(*(hw.put(head, at, out) for at in places)))
        self.add(HOLE, join(*(hw.put(moved(block((0.72 * radius, 0.11 * radius, 0.02 * radius), (0, 0, 0.73 * radius)), yaw=1.7 * i), at, out) for i, at in enumerate(places))))

    def spot(self, x, y, z, size="small") -> None:
        self.spots.append(Spot((x, y, z), size))

    def glow(self, at, radius, colour, strength) -> None:
        self.glows.append(Glow(at, radius, colour, strength))

    def piece(self, name: str, width: float, depth: float, cut: float = CUT) -> Piece:
        """What is above `cut` is hidden from the cameras outside."""
        low, high = [], []
        for mesh, colour in self.parts:
            for half, bucket in zip(_halves(mesh, cut), (low, high)):
                if half is not None:
                    bucket.append(Part(half, colour))
        return Piece(name, merged(low), self.solids, width, depth, tuple(self.spots), tuple(self.glows), merged(high))


def piece(make, *given, **more) -> Piece:
    """The same piece for all that ask for it."""
    return _made(make, given, tuple(sorted(more.items())))


@cache
def _made(make, given, more) -> Piece:
    return make(*given, **dict(more))


# ---------------------------------------------------------------- small parts of machines. They look along y, with their back at y = 0


def _out(colour: Paint) -> Paint:
    """The lens of a lamp that is not lit."""
    return paint("%02x%02x%02x" % tuple(round(255 * (0.05 + 0.20 * c)) for c in (colour.red, colour.green, colour.blue)), rough=0.12)


@cache
def pilot(colour: Paint, r=0.007, lit=True) -> Model:
    """A round lamp in its socket."""
    return [Part(_lay(lathe([(1.55 * r, 0), (1.55 * r, 0.35 * r), (1.3 * r, 0.7 * r), (1.06 * r, 0.7 * r), (1.06 * r, 0.3 * r)], 16), (0, 0, 0)), CHROME),
            Part(_lay(lathe([(1.06 * r, 0.3 * r), (1.0 * r, 0.68 * r), (0.72 * r, 0.92 * r), (0, 1.02 * r)], 14), (0, 0, 0)), colour._replace(glow=min(colour.glow, 1.0), rough=0.15) if lit else _out(colour))]  # fmt: skip


def _leds(k: Kit, x0, x1, z, y, count, seed=0, colours=(LED_GREEN, LED_AMBER, LED_RED), size=0.008) -> None:
    """A row of little lamps on a front. Not all of them are lit."""
    rng = np.random.default_rng([seed, round(1000 * abs(z)), round(100 * abs(x0))])
    for x in np.linspace(x0, x1, count):
        k.have(pilot(colours[rng.integers(len(colours))], 0.62 * size, bool(rng.random() < 0.6)), (x, y, z))


@cache
def dial(r=0.06, turn=0.4, rim=BLACK, count=6) -> Model:
    """A round gauge. Its hand points straight up at 0 and to the left at -1.6."""
    case = turned([(0, 0), (1.16 * r, 0), (1.16 * r, 0.26 * r), (1.09 * r, 0.36 * r), (0.98 * r, 0.36 * r), (0.95 * r, 0.14 * r), (0, 0.14 * r)], 40)
    y, ends, many = 0.15 * r, 2.2, 5 * count
    marks = []
    for i, a in enumerate(np.linspace(-ends, ends, many + 1)):
        s, c, low, t = math.sin(a), math.cos(a), 0.70 if i % 5 == 0 else 0.79, (0.017 if i % 5 == 0 else 0.008) * r
        marks.append(flat([(-(q * r * s + p * t * c), q * r * c - p * t * s) for q, p in ((low, 1), (low, -1), (0.88, -1), (0.88, 1))], y))
    marks += [letters(str(2 * i), 0.030 * r, (-0.54 * r * math.sin(a), y, 0.54 * r * math.cos(a))) for i, a in enumerate(np.linspace(-ends, ends, count + 1))]
    a = np.linspace(0.62 * ends, ends, 9)
    warn = net(np.stack([np.column_stack([-q * r * np.sin(a), np.full(9, y), q * r * np.cos(a)]) for q in (0.89, 0.94)]))
    s, c = math.sin(turn), math.cos(turn)
    hand = flat([(-(q * s + p * c) * r, (q * c - p * s) * r) for q, p in ((-0.24, 0.045), (-0.24, -0.045), (0.45, -0.026), (0.80, 0.0), (0.45, 0.026))], y + 0.05 * r)
    return [Part(_lay(case, (0, 0, 0)), rim), Part(disc(0.96 * r, (0, y - 0.004 * r, 0), 40), IVORY), Part(join(*marks), INK), Part(warn, RED), Part(join(hand, _lay(cylinder(0.075 * r, 0.03 * r, sides=14), (0, y + 0.05 * r, 0))), BLACK)]


@cache
def meter(w=0.096, turn=0.3) -> Model:
    """A square one, as they sit in the doors of cabinets, with its hand behind a window."""
    h, y = w / 2, 0.010
    frame = join(*(_slab(*q, 0, 0.012, *z) for q, z in (((-h, h), (-h, -0.24 * h)), ((-h, h), (0.90 * h, h)), ((-h, -0.90 * h), (-0.24 * h, 0.90 * h)), ((0.90 * h, h), (-0.24 * h, 0.90 * h)))))
    pivot, far, marks = -0.60 * h, 1.18 * h, []
    for i, a in enumerate(np.linspace(-0.78, 0.78, 21)):
        s, c, low, t = math.sin(a), math.cos(a), far * (0.86 if i % 5 == 0 else 0.93), (0.020 if i % 5 == 0 else 0.009) * h
        marks.append(flat([(-(q * s + p * t * c), pivot + q * c - p * t * s) for q, p in ((low, 1), (low, -1), (far, -1), (far, 1))], y))
    a = np.linspace(-0.80, 0.80, 15)
    marks.append(net(np.stack([np.column_stack([-q * np.sin(a), np.full(15, y), pivot + q * np.cos(a)]) for q in (far, far + 0.018 * h)])))
    marks.append(letters("AV"[int(1000 * w) % 2], 0.045 * h, (0, y, -0.02 * h)))
    s, c = math.sin(turn), math.cos(turn)
    hand = flat([(-(q * s + p * c), pivot + q * c - p * s) for q, p in ((0.36 * h, 0.018 * h), (0.36 * h, -0.018 * h), (0.97 * far, 0.0))], y + 0.001)
    return [Part(frame, BLACK), Part(field(-0.92 * h, 0.92 * h, -0.26 * h, 0.92 * h, y - 0.0006), IVORY), Part(join(*marks), INK), Part(hand, RED), Part(_lay(cylinder(0.10 * h, 0.001, (0, 0, 0.001), 14), (0, 0.012, -0.60 * h)), IRON)]


@cache
def knob(r=0.018, turn=0.5) -> Model:
    """It is turned to one of several places."""
    s, c = math.sin(turn), math.cos(turn)
    a = np.arange(48) * math.tau / 48
    grip = joinery.loft([np.column_stack([q * r * (1 - 0.06 * (np.arange(48) % 4 < 2)) * np.cos(a), q * r * (1 - 0.06 * (np.arange(48) % 4 < 2)) * np.sin(a), np.full(48, z * r)]) for q, z in ((0.80, 0.22), (0.74, 1.05), (0.66, 1.15))])
    line = flat([(-(q * s + p * c) * r, (q * c - p * s) * r) for q, p in ((0.05, 0.07), (0.05, -0.07), (0.64, -0.07), (0.64, 0.07))], 1.16 * r)
    return [Part(join(_lay(turned([(0, 0), (r, 0), (r, 0.12 * r), (0.84 * r, 0.24 * r), (0, 0.24 * r)], 28), (0, 0, 0)), _lay(grip, (0, 0, 0))), BLACK), Part(line, CHALK),
            Part(join(*(flat([(-(q * math.sin(b) + p * math.cos(b)) * r, (q * math.cos(b) - p * math.sin(b)) * r) for q, p in ((1.15, 0.05), (1.15, -0.05), (1.42, -0.05), (1.42, 0.05))], 0.0006) for b in np.linspace(-2.1, 2.1, 7))), CHALK)]  # fmt: skip


@cache
def toggle(up=True, size=1.0) -> Model:
    """A switch with a small lever."""
    z = 0.62 if up else -0.62
    lever = tube([(0, 0.004, 0), (0, 0.004 + 0.012 * math.cos(z), 0.012 * math.sin(z)), (0, 0.004 + 0.020 * math.cos(z), 0.020 * math.sin(z)), (0, 0.004 + 0.0225 * math.cos(z), 0.0225 * math.sin(z))], (0.0016, 0.0022, 0.0030, 0.0016), 10)
    return [Part(scaled(join(_lay(hw.nut(0.0078, 0.003), (0, 0, 0)), _lay(cylinder(0.0045, 0.003, (0, 0, 0.004), 14), (0, 0, 0)), lever), size), CHROME)]


@cache
def push(colour: Paint, r=0.015, big=False) -> Model:
    """A button. A big one stops everything and sits on a yellow plate."""
    ring_ = Part(_lay(turned([(0, 0), (1.28 * r, 0), (1.28 * r, 0.25 * r), (1.12 * r, 0.42 * r), (0, 0.42 * r)], 26), (0, 0, 0)), YELLOW if big else CHROME)
    cap = [(0.70 * r, 0.42 * r), (0.70 * r, 0.9 * r), (1.25 * r, 1.0 * r), (1.34 * r, 1.25 * r), (1.10 * r, 1.62 * r), (0.6 * r, 1.80 * r), (0, 1.85 * r)] if big else [(0.98 * r, 0.42 * r), (0.98 * r, 0.62 * r), (0.90 * r, 0.72 * r), (0, 0.66 * r)]
    return [ring_, Part(_lay(lathe(cap, 26), (0, 0, 0)), colour)]


def _tag(k: Kit, x, z, y, wide=0.05, high=0.013, seed=0, text="", board=BLACK, ink=CHALK) -> None:
    """An engraved label on a front."""
    k.slab(board, x - wide / 2, x + wide / 2, y, y + 0.0012, z - high / 2, z + high / 2)
    k.add(ink, letters(text, 0.115 * high, (x, y + 0.0016, z), 0.2) if text else writing(x - 0.42 * wide, x + 0.42 * wide, z - 0.22 * high, 0.44 * high, seed, y=y + 0.0016))


def _note(k: Kit, x, z, y, wide=0.09, high=0.06, seed=0, paper=SHEET) -> None:
    """A piece of paper that looks along y, its lower edge at z: a heading and lines of print."""
    k.add(paper, field(x - wide / 2, x + wide / 2, z, z + high, y))
    rng, step = np.random.default_rng([7, seed]), max(0.0055, 0.095 * high)
    k.add(INK, writing(x - 0.4 * wide, x + 0.4 * wide, z + high - 1.9 * step, 1.05 * step, seed, rng.uniform(0.5, 0.9), y + 0.0004))
    k.add(INK, *(writing(x - 0.42 * wide, x + 0.42 * wide, t, 0.46 * step, seed, rng.uniform(0.55, 1.0), y + 0.0004) for t in np.arange(z + high - 3.0 * step, z + 0.6 * step, -step)))


def _grip(k: Kit, a, b, out=0.030, radius=0.0055, colour=CHROME) -> None:
    """A handle of bent wire on a front."""
    (xa, ya, za), (xb, yb, zb) = a, b
    k.add(colour, hw.pipe([a, (xa, ya + out, za), (xb, yb + out, zb), b], radius, 2.2 * radius, 10, 4))


def _louvres(k: Kit, colour, x0, x1, heights, y, high=0.016, out=0.008) -> None:
    """Slots that a press has cut into sheet metal and pushed out above, so that air gets in and no water."""
    for z in heights:
        k.add(HOLE, field(x0 + 0.004, x1 - 0.004, z - 0.45 * high, z + 0.1 * high, y + 0.0005))
        k.add(colour, hw.folded([(y + 0.0004, z + 0.5 * high), (y + 0.72 * out, z + 0.22 * high), (y + out, z - 0.12 * high), (y + out, z - 0.42 * high)], x0, x1, 0.0012))


def _hatch(k: Kit, colour, x0, x1, z0, z1, y, hinge=1, thick=0.016, handle=True) -> None:
    """A door of sheet metal over a dark gap, with hinges on the side of `hinge` and a lever to open it."""
    k.add(HOLE, field(x0 - 0.004, x1 + 0.004, z0 - 0.004, z1 + 0.004, y + 0.0006))
    k.slab(colour, x0, x1, y, y + thick, z0, z1, 0.003)
    at = x1 if hinge > 0 else x0
    for z in (z0 + 0.12 * (z1 - z0), z1 - 0.12 * (z1 - z0)):
        k.add(ZINC, *(cylinder(0.0065, 0.014, (at + hinge * 0.004, y + thick - 0.002, z + q), 12) for q in (-0.015, 0.015)))
    if handle:
        x, z = (x0 + 0.045 if hinge > 0 else x1 - 0.045), (z0 + z1) / 2
        k.slab(IRON, x - 0.014, x + 0.014, y + thick, y + thick + 0.006, z - 0.070, z + 0.070, 0.004)
        k.add(CHROME, _lay(turned([(0, 0), (0.009, 0), (0.009, 0.010), (0.006, 0.013), (0, 0.013)], 18), (x, y + thick + 0.006, z + 0.045)))
        k.add(IRON, hw.swept([[(x + p * 0.008 * w, y + thick + 0.006 + d + 0.004 * q, z + t) for p, q in ((1, 0), (1, 1), (-1, 1), (-1, 0))][::-1] for t, d, w in ((0.040, 0.004, 1.0), (0.020, 0.012, 1.0), (-0.045, 0.014, 0.9), (-0.060, 0.010, 0.7))]))


def _wheel(k: Kit, at, radius=0.09, colour=RED, axis="y") -> None:
    """The wheel of a valve on the end of its spindle."""
    spokes = [hw.pipe([(0.14 * radius * c, 0.14 * radius * s, 0), (0.55 * radius * c, 0.55 * radius * s, -0.09 * radius), (radius * c, radius * s, 0)], 0.055 * radius, 0, 8) for c, s in ((math.cos(a), math.sin(a)) for a in np.arange(5) * math.tau / 5 + 0.3)]
    k.add(colour, *(_lay(mesh, at, axis) for mesh in (ring(radius, 0.082 * radius, sides=36, around=10), cylinder(0.20 * radius, 0.10 * radius, sides=16), *spokes)))
    k.add(ZINC, _lay(moved(hw.nut(0.13 * radius, 0.10 * radius), (0, 0, 0.09 * radius)), at, axis))


def _stripes(k: Kit, x0, x1, z0, z1, y, step=0.16) -> None:
    """Yellow and black, on a front that looks along y or against it."""
    k.add(YELLOW, flat([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y))
    wide = x1 - x0
    for z in np.arange(z0, z1 - wide - step / 2, step):
        k.add(BLACK, flat([(x0, z), (x1, z + wide), (x1, z + wide + step / 2), (x0, z + step / 2)], y + math.copysign(0.0008, y)))


def _flash(k: Kit, x, z, y, size=1.0) -> None:
    """Danger: electricity."""
    for points in (((0.020, 0.078), (0.030, 0.072), (0.013, 0.012), (-0.012, 0.004)), ((0.013, 0.012), (0.013, 0.002), (-0.020, 0.008), (-0.030, 0.018)), ((-0.018, 0.009), (-0.028, 0.017), (-0.004, -0.045), (0.001, -0.040)), ((0.011, -0.036), (-0.008, -0.074), (-0.014, -0.030))):
        k.add(BLACK, flat([(x + size * px, z + size * pz) for px, pz in points], y))


def _rounded(points, radius: float) -> np.ndarray:
    """The corners of an outline rounded off."""
    p = np.asarray(points, dtype=float)
    first = (p[0] + p[-1]) / 2
    return hw.bent([first, *p, first], radius, 5)[:-1]


# ---------------------------------------------------------------- everywhere


def door_frame(light=LAMP_ORANGE) -> Piece:
    """Pressed steel around a doorway, with a rubber seal in its corner and a lamp over it. It stands on the line of the
    wall and looks to both sides."""
    k, t, top = Kit(), 0.108, DOOR_HIGH + 0.14
    for s in (1, -1):
        k.slab(FRAME, *sorted((s * 0.612, s * 0.760)), -t, 0.026, 0, DOOR_HIGH - 0.0205)
        k.slab(FRAME, *sorted((s * 0.634, s * 0.760)), 0.0265, t, 0, DOOR_HIGH + 0.0015)
        k.slab(RUBBER, *sorted((s * 0.621, s * 0.634)), 0.0265, 0.036, 0, DOOR_HIGH - 0.02)
    k.slab(FRAME, -0.760, 0.760, -t, 0.026, DOOR_HIGH - 0.02, top), k.slab(FRAME, -0.760, 0.760, 0.0265, t, DOOR_HIGH + 0.002, top)
    k.slab(RUBBER, -0.634, 0.634, 0.0265, 0.036, DOOR_HIGH - 0.011, DOOR_HIGH + 0.002)
    k.slab(TREAD, -0.634, 0.634, -t, t, 0, 0.0022)
    for s in (1, -1):
        y = s * t
        for a, b, z0, z1 in ((0.747, 0.760, 0, top), (-0.760, -0.747, 0, top), (-0.747, 0.747, top - 0.013, top)):  # its edge is folded over
            k.slab(FRAME, a, b, *sorted((y, y + s * 0.005)), z0, z1)
        for x in (1, -1):
            _stripes(k, *sorted((x * 0.634, x * 0.732)), 0.30, 0.98, y + s * 0.0008, 0.21)
        k.screws([(x * 0.690, y, z) for x in (1, -1) for z in (0.14, 1.12, 1.52, 1.92)] + [(x, y, DOOR_HIGH + 0.06) for x in (-0.45, 0.45)], (0, s, 0), 0.0065)
        k.slab(BLACK, -0.180, 0.180, *sorted((y, y + s * 0.026)), DOOR_HIGH + 0.024, DOOR_HIGH + 0.096)
        for i in range(6):  # its bulb is in the middle
            k.slab(light._replace(glow=(0.10, 0.17, 0.30)[min(i, 5 - i)] * light.glow, rough=0.3), -0.162 + 0.054 * i, -0.108 + 0.054 * i, *sorted((y + s * 0.026, y + s * 0.036)), DOOR_HIGH + 0.036, DOOR_HIGH + 0.084, 0.003)
        k.add(BLACK, *(_slab(x - 0.0022, x + 0.0022, *sorted((y + s * 0.026, y + s * 0.0385)), DOOR_HIGH + 0.034, DOOR_HIGH + 0.086) for x in (-0.108, -0.054, 0.0, 0.054, 0.108)))
    return k.piece("door frame", 1.52, 0.0)


def sign(text: str, size=0.036, board=GUN, ink=WHITE, z=2.40, bar=ORANGE) -> Piece:
    """An enamelled plate with folded edges."""
    k = Kit()
    w, h, e, t = size * wide_as(text) / 2 + 0.09, 3.7 * size, 0.42 * size, 0.11 * size
    k.slab(board, -w, w, 0.012, 0.0145, z - h, z + h)
    for x0, x1, z0, z1 in ((-w, w, z - h, z - h + 0.002), (-w, w, z + h - 0.002, z + h), (-w, -w + 0.002, z - h, z + h), (w - 0.002, w, z - h, z + h)):
        k.slab(board, x0, x1, 0.0, 0.013, z0, z1)
    a, b, y = w - e, h - e, 0.0151
    k.add(ink, field(-a, a, z - b, z - b + t, y), field(-a, a, z + b - t, z + b, y), field(-a, -a + t, z - b, z + b, y), field(a - t, a, z - b, z + b, y))
    k.add(bar, field(-a + t, a - t, z - b + t, z - b + t + 0.48 * size, y))
    k.add(ink, letters(text, size, (0, y, z + 0.28 * size)))
    k.screws([(p * (w - 0.45 * e), 0.0145, z + q * (h - 0.45 * e)) for p in (1, -1) for q in (1, -1)], radius=min(0.0055, 0.16 * size))
    return k.piece("sign", 2 * w, 0.02)


def warning(z=1.55, size=0.16) -> Piece:
    """A yellow triangle with a flash of lightning, on a plate of tin."""
    k, r = Kit(), size
    corners = np.array([(r * math.sin(a), r * math.cos(a)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)])
    k.add(BLACK, moved(upright(_rounded(1.22 * corners, 0.020), 0.001), (0, 0.004, z)))
    k.add(YELLOW, flat(_rounded(0.98 * corners, 0.012) + (0, z), 0.0056))
    _flash(k, 0, z - 0.004, 0.0064, r / 0.13)
    k.screws([(0.98 * x, 0.005, z + 0.98 * h) for x, h in 1.05 * corners], radius=0.004)
    return k.piece("warning", 2 * r, 0.01, cut=9)


def beacon(z=1.95, colour=LAMP_ORANGE, light=AMBER_LIGHT, strength=42000) -> Piece:
    """A warning lamp under ribbed glass, on a bracket."""
    k, at = Kit(), (0, 0.075, z - 0.050)
    k.slab(FRAME, -0.060, 0.060, 0, 0.004, z - 0.16, z + 0.04, 0.003), k.screws([(x, 0.004, z + h) for x in (-0.046, 0.046) for h in (-0.145, 0.025)], radius=0.006)
    k.add(FRAME, hw.folded([(0.003, z - 0.052), (0.132, z - 0.052), (0.135, z - 0.055), (0.135, z - 0.072)], -0.052, 0.052, 0.003))
    k.add(FRAME, *(joinery.moulding([(0.004, z - 0.054), (0.112, z - 0.054), (0.004, z - 0.138)], x - 0.0015, x + 0.0015) for x in (-0.050, 0.050)))
    k.add(RUBBER, moved(turned([(0, 0), (0.060, 0), (0.060, 0.012), (0.055, 0.020), (0, 0.020)], 32), at))
    t = np.linspace(0, 1, 45)
    side = np.column_stack([0.0490 - 0.005 * t + 0.0011 * np.cos(math.tau * 9 * t), 0.018 + 0.074 * t])
    k.add(colour._replace(glow=min(0.3 * colour.glow, 1.4), rough=0.12), moved(lathe([*side, (0.041, 0.100), (0.030, 0.108), (0.014, 0.1115), (0, 0.112)], 36), at))
    for a in (0.4, 0.4 + math.pi / 2):
        c, s = 0.056 * math.cos(a), 0.056 * math.sin(a)
        k.add(ZINC, moved(hw.pipe([(c, s, 0.012), (c, s, 0.116), (-c, -s, 0.116), (-c, -s, 0.012)], 0.0017, 0.026, 8), at))
    k.add(RUBBER, hw.pipe(hw.hanging([(0.030, 0.075, z - 0.050), (0.034, 0.060, z - 0.088), (0.028, 0.012, z - 0.120), (0.026, 0.004, z - 0.118)], 5), 0.0042, 0, 8))
    k.glow((0, 0.24, z + 0.02), 0.06, light, strength)
    return k.piece("beacon", 0.14, 0.13)


def strip_light(long=1.4, colour=LAMP_WHITE) -> Piece:
    """Two fluorescent tubes under a reflector of white sheet metal, on the ceiling."""
    k, half, old = Kit(), long / 2, colour._replace(glow=0.35 * colour.glow)
    k.add(WHITE, hw.folded([(-0.130, 2.541), (-0.129, 2.549), (-0.050, 2.583), (0.050, 2.583), (0.129, 2.549), (0.130, 2.541)], -half, half, 0.0014))
    k.slab(WHITE, -half + 0.004, half - 0.004, -0.050, 0.050, 2.584, 2.600), k.slab(WHITE, -half + 0.03, half - 0.03, -0.026, 0.026, 2.556, 2.584)
    for s in (1, -1):
        k.add(WHITE, joinery.moulding([(-0.130, 2.541), (0.130, 2.541), (0.130, 2.552), (0.052, 2.586), (-0.052, 2.586), (-0.130, 2.552)], *sorted((s * half, s * (half - 0.002)))))
    for y in (-0.064, 0.064):
        k.drum(colour, (0, y, 2.533), 0.0130, half - 0.085, "x", 20)
        for s in (1, -1):  # both ends of a tube go dark with the years, then come its cap, two pins and the socket
            k.drum(old, (s * (half - 0.073), y, 2.533), 0.0130, 0.012, "x", 20), k.drum(BRUSHED, (s * (half - 0.050), y, 2.533), 0.0133, 0.0115, "x", 20)
            k.slab(BEIGE, *sorted((s * (half - 0.0385), s * (half - 0.022))), y - 0.012, y + 0.012, 2.517, 2.580)
    k.screws([(x, 0.0, 2.556) for x in (-0.42 * long, 0.42 * long)], (0, 0, -1), 0.005)
    return k.piece("strip light", long, 0.26)


def cage_lamp(colour=LAMP_WARM) -> Piece:
    """A bulb behind bars under an enamelled shade. It hangs in the middle of a room."""
    k = Kit()
    k.add(IRON, moved(turned([(0, 0), (0.052, 0), (0.052, 0.012), (0.030, 0.022), (0, 0.022)], 32), (0, 0, 2.600), roll=math.pi)), k.rod(IRON, [(0, 0, 2.59), (0, 0, 2.53)], 0.0075, 12)
    outside = [(0.030, 2.540), (0.034, 2.522), (0.060, 2.510), (0.130, 2.492), (0.196, 2.466), (0.226, 2.446)]
    k.add(GREEN, lathe([(r, z) for r, z in outside[::-1]], 56), ring(0.226, 0.0026, (0, 0, 2.446), 56, 8))
    k.add(enamel("3a3b37", 0.4), lathe([(r - 0.0015, z - 0.002) for r, z in outside], 56))
    k.add(BLACK, moved(turned([(0, 0), (0.0215, 0), (0.0235, 0.012), (0.0235, 0.042), (0, 0.042)], 28), (0, 0, 2.484)))
    bulb = [(0, -0.0595), (0.012, -0.0575), (0.0225, -0.049), (0.0290, -0.036), (0.0300, -0.026), (0.0275, -0.012), (0.0200, 0.004), (0.0145, 0.018), (0.0135, 0.026)]
    k.add(colour, moved(lathe(bulb, 28), (0, 0, 2.466)))
    k.add(ZINC, ring(0.052, 0.0022, (0, 0, 2.490), 36, 8), ring(0.056, 0.0018, (0, 0, 2.436), 36, 8), ring(0.044, 0.0018, (0, 0, 2.394), 36, 8))
    for a in np.arange(6) * math.tau / 6:
        c, s = math.cos(a), math.sin(a)
        k.add(ZINC, hw.pipe([(q * c, q * s, z) for q, z in ((0.052, 2.490), (0.058, 2.440), (0.050, 2.398), (0.022, 2.376), (0.004, 2.374))], 0.0018, 0.02, 7))
    return k.piece("cage lamp", 0.4, 0.4)


def _coupling(k: Kit, at, bore: float, colour) -> None:
    """Where two pipes along x are bolted together."""
    x, y, z = at
    for s in (1, -1):
        k.add(colour, moved(turned([(0, 0), (bore + 0.028, 0), (bore + 0.028, 0.010), (bore + 0.012, 0.013), (bore + 0.004, 0.024), (0, 0.024)], 32), (x + s * 0.0012, y, z), 0, s * math.pi / 2))
        a = np.arange(8) * math.tau / 8 + 0.2
        k.bolts([(x + s * 0.0112, y + (bore + 0.018) * math.cos(t), z + (bore + 0.018) * math.sin(t)) for t in a], (s, 0, 0), 0.0062)


def pipes(long=5.6, seed=0, colours=(STEEL, ORANGE, GREY)) -> Piece:
    """Pipes along the upper part of a wall, in clamps on steel channels: one with flanges, a thin one with a valve, and
    one that is wrapped against the frost."""
    k, rng, z, half, laid = Kit(), np.random.default_rng(seed), 2.46, long / 2, []
    for i, (colour, r) in enumerate(zip(colours, (0.055, 0.035, 0.070))):
        z -= r
        y, bend = 0.03 + r, rng.uniform(-half + 0.8, half - 0.8)
        laid.append((y, z, r))
        ends = (-half + 0.5, bend, half - 0.6)
        if i == 2 and colour == GREY:  # tin around it, each length slid over the next one, with bands
            seams = np.linspace(-half + 2 * r, half - 2 * r, max(2, round(long / 0.7)) + 1)
            k.add(BRUSHED, *(hw.pipe([(s * (half - r), 0, z), (s * (half - r), y, z), (s * (half - 2.3 * r), y, z)], r - 0.002, 0.8 * r, 28, 6) for s in (1, -1)))
            for a, b in zip(seams, seams[1:]):
                k.add(BRUSHED, moved(lathe([(r - 0.0035, 0), (r - 0.0008, 0.004), (r - 0.0008, b - a - 0.014), (r + 0.0012, b - a - 0.010), (r + 0.0012, b - a)], 32), (a, y, z), 0, math.pi / 2))
                k.add(ZINC, *(moved(turned([(r - 0.002, -0.007), (r + 0.0014, -0.007), (r + 0.0014, 0.007), (r - 0.002, 0.007)], 32), (a + q * (b - a), y, z), 0, math.pi / 2) for q in (0.25, 0.75)))
                k.add(ZINC, *(_slab(a + q * (b - a) - 0.009, a + q * (b - a) + 0.009, y + r - 0.001, y + r + 0.0045, z - 0.012, z + 0.010) for q in (0.25, 0.75)))
        else:
            k.add(colour, hw.pipe([(-half + r, 0, z), (-half + r, y, z), (half - r, y, z), (half - r, 0, z)], r, 0.8 * r, 28, 6))  # both ends go into the wall
            k.add(ZINC, *(_lay(turned([(r, 0), (r + 0.022, 0), (r + 0.018, 0.004), (r, 0.006)], 28), (s * (half - r), 0, z)) for s in (1, -1)))
            for x in ends:
                if i == 1:
                    k.drum(STEEL, (x, y, z), r + 0.009, 0.022, "x", 6), k.drum(STEEL, (x, y, z), r + 0.0045, 0.031, "x", 28)
                else:
                    _coupling(k, (x, y, z), r, colour)
        if i == 1:
            x = bend + 0.25
            k.add(BRASS, ellipsoid((0.052, 0.046, 0.046), (x, y, z), 12, 24), *(moved(cylinder(r + 0.010, 0.013, sides=6), (x + s * 0.056, y, z), 0, math.pi / 2) for s in (1, -1)))
            k.add(BRASS, _lay(turned([(0, 0.02), (0.026, 0.02), (0.026, 0.052), (0.031, 0.052), (0.031, 0.064), (0.017, 0.068), (0.015, 0.086), (0, 0.086)], 24), (x, y, z)))
            k.rod(STEEL, [(x, y + 0.08, z), (x, y + 0.108, z)], 0.0055, 10), _wheel(k, (x, y + 0.108, z), 0.062)
        z -= r + 0.035
    for x in np.linspace(-half + 0.25, half - 0.25, max(2, round(long / 1.4))):
        k.slab(ZINC, x - 0.020, x + 0.020, 0, 0.020, z + 0.02, 2.50)
        k.add(HOLE, *(field(x - 0.0055, x + 0.0055, t, t + 0.026, 0.0206) for t in np.arange(z + 0.035, 2.46, 0.048)))
        for y, h, r in laid:
            k.add(ZINC, moved(turned([(r, -0.013), (r + 0.0035, -0.013), (r + 0.0035, 0.013), (r, 0.013)], 32), (x, y, h), 0, math.pi / 2))
            for s in (1, -1):
                k.slab(ZINC, x - 0.013, x + 0.013, 0.020, y, *sorted((h + s * (r + 0.0002), h + s * (r + 0.0042)))), k.slab(ZINC, x - 0.013, x + 0.013, 0.020, 0.0235, *sorted((h + s * r, h + s * (r + 0.024))))
                k.bolts([(x, 0.0235, h + s * (r + 0.015))], radius=0.006)
    return k.piece("pipes", long, 0.2)


def duct(long=5.8, vents=2) -> Piece:
    """An air duct of zinc-coated sheet metal under the ceiling, across a room, in four lengths that hang in straps."""
    k, half, low, high, w = Kit(), long / 2, 2.20, 2.47, 0.21
    joints = np.linspace(-half, half, 5)
    for a, b in zip(joints, joints[1:]):
        points = []
        for c0, c1, out in (((-w, low), (w, low), (0, 0, -1)), ((w, low), (w, high), (0, 1, 0)), ((w, high), (-w, high), (0, 0, 1)), ((-w, high), (-w, low), (0, -1, 0))):
            p = np.array([(a, *c0), (b, *c0), (b, *c1), (a, *c1)])
            points += [*p, p.mean(axis=0) + 0.007 * np.array(out)]  # each sheet is creased from corner to corner, so that it does not drum
        n = np.arange(4)
        k.add(ZINC, (np.array(points), np.vstack([np.column_stack([5 * s + n, 5 * s + 0 * n + 4, 5 * s + (n + 1) % 4]) for s in range(4)])))
        m = (a + b) / 2 + 0.31
        for y0, y1, z0, z1 in ((-w - 0.010, w + 0.010, low - 0.0100, low - 0.0085), (w + 0.0085, w + 0.010, low - 0.010, 2.60), (-w - 0.010, -w - 0.0085, low - 0.010, 2.60)):
            k.slab(STEEL, m - 0.013, m + 0.013, y0, y1, z0, z1)
        k.bolts([(m, s * (w + 0.010), z) for s in (1,) for z in (low + 0.04, high - 0.03)], (0, 1, 0), 0.006), k.bolts([(m, -w - 0.010, z) for z in (low + 0.04, high - 0.03)], (0, -1, 0), 0.006)
    for x in joints:
        for s in (1, -1):
            for y0, y1, z0, z1 in ((-w - 0.026, w + 0.026, low - 0.026, low), (-w - 0.026, w + 0.026, high, high + 0.026), (-w - 0.026, -w, low, high), (w, w + 0.026, low, high)):
                k.slab(ZINC, *sorted((x + s * 0.0008, x + s * 0.0040)), y0, y1, z0, z1)
            k.bolts([(x + s * 0.004, y, z) for y in (-w - 0.013, -w / 3, w / 3, w + 0.013) for z in (low - 0.013, high + 0.013)] + [(x + s * 0.004, y, (low + high) / 2) for y in (-w - 0.013, w + 0.013)], (s, 0, 0), 0.0055)
    for x in np.linspace(-long / 4, long / 4, vents) + 0.35:
        k.add(HOLE, moved(field(-0.155, 0.155, -0.125, 0.125, 0.0), (x, 0, low - 0.0085), roll=-math.pi / 2))
        for x0, x1, y0, y1 in ((-0.175, 0.175, -0.145, -0.118), (-0.175, 0.175, 0.118, 0.145), (-0.175, -0.148, -0.145, 0.145), (0.148, 0.175, -0.145, 0.145)):
            k.slab(WHITE, x + x0, x + x1, y0, y1, low - 0.0125, low - 0.004)
        k.add(WHITE, *(hw.folded([(y, low - 0.0125), (y + 0.014, low - 0.024)], x - 0.150, x + 0.150, 0.0011) for y in np.arange(-0.116, 0.105, 0.022)))
        k.screws([(x + p, q, low - 0.0125) for p in (-0.161, 0.161) for q in (-0.131, 0.131)], (0, 0, -1), 0.004)
    return k.piece("duct", long, 0.42)


def ribs(colour=PLATE, long=5.88) -> Piece:
    """What holds the roof of a large room: four girders across it and sheet metal with trapezoid waves over them."""
    k, half = Kit(), long / 2
    for y in (-2.25, -0.75, 0.75, 2.25):
        k.slab(colour, -half, half, y - 0.0035, y + 0.0035, 2.497, 2.572), k.slab(colour, -half, half, y - 0.050, y + 0.050, 2.490, 2.4975), k.slab(colour, -half, half, y - 0.050, y + 0.050, 2.5715, 2.578)
        for x in (-1.47, 0.0, 1.47):  # stiffeners
            k.slab(colour, x - 0.003, x + 0.003, y - 0.047, y + 0.047, 2.4975, 2.5715)
        for s in (1, -1):
            k.slab(colour, *sorted((s * half, s * (half - 0.010))), y - 0.075, y + 0.075, 2.470, 2.590)
            k.bolts([(s * (half - 0.010), y + p, z) for p in (-0.062, 0.062) for z in (2.485, 2.575)], (-s, 0, 0), 0.008)
    n = int(long / 0.21)
    wave = np.array([(i * 0.21 + q, z) for i in range(n) for q, z in ((0.0, 2.579), (0.075, 2.579), (0.105, 2.599), (0.180, 2.599))])
    wave[:, 0] -= n * 0.21 / 2
    k.add(ZINC, moved(hw.folded(wave, -2.94, 2.94, 0.0012), yaw=math.pi / 2))
    return k.piece("ribs", long, 5.88)


PANEL_LEDS = [(x, z) for z in (1.13, 1.19, 1.25) for x in np.arange(-0.40, 0.02, 0.045)]  # those of a control panel that blink, see station.Signals
PANEL_DEEP = 0.108
PANEL_LENS = _lay(lathe([(0.0082, 0.0), (0.0078, 0.0035), (0.0052, 0.0068), (0, 0.0082)], 14), (0, 0.0022, 0))  # what lights up of one, for x = 0 and z = 0


def _tube(k: Kit, x0, x1, z0, z1, y, glass=SCREEN_DARK, frame=BLACK, rim=0.028, out=0.014):
    """The front of a picture tube: curved glass that is set into a frame. Says how far out something on the glass is
    at an x and a z."""
    ring_ = [np.array([(x0 + e + q * (x1 - x0 - 2 * e), z0 + e + p * (z1 - z0 - 2 * e)) for q, p in ((0, 0), (1, 0), (1, 1), (0, 1))]) for e in (0.0, 0.004, rim - 0.008, rim)]
    lines = [np.array([(x, y + deep, z) for x, z in _rounded(p, r)])[::-1] for p, deep, r in zip(ring_, (0.0, out, out, 0.002), (0.012, 0.012, 0.016, 0.018))]
    k.add(frame, net(np.stack([np.vstack([line, line[:1]]) for line in lines])))
    u, v = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(-1, 1, 11), indexing="ij")
    w, h, x, z = (x1 - x0) / 2 - rim, (z1 - z0) / 2 - rim, (x0 + x1) / 2, (z0 + z1) / 2
    deep = lambda a, b: y + 0.003 + 0.026 * (w * w - (a - x) ** 2 + h * h - (b - z) ** 2) / max(w, h)  # noqa: E731
    k.add(glass, net(np.dstack([x - u * w, deep(x - u * w, z + v * h), z + v * h]).transpose(1, 0, 2)))
    return lambda a, b: deep(a, b) + 0.0012


def control_panel(seed=0) -> Piece:
    """Dials, switches and lamps in a box of sheet metal on a wall, with its cables in pipes above it."""
    k, rng, y = Kit(), np.random.default_rng(seed), PANEL_DEEP
    k.slab(PLATE, -0.48, 0.48, 0, 0.100, 1.02, 1.80), k.slab(PEBBLE, -0.452, 0.452, 0.100, y, 1.048, 1.772)
    k.screws([(x, y, z) for x in (-0.436, 0.0725, 0.436) for z in (1.066, 1.410, 1.754)], radius=0.0055)
    k.add(HOLE, *(field(x0, x1, z0, z1, 0.1006) for x0, x1, z0, z1 in ((-0.458, 0.458, 1.042, 1.778),)))
    # Lamps in rows, with a word under each
    k.slab(BLACK, -0.427, 0.052, y, y + 0.0014, 1.098, 1.288, 0.004)
    socket = _lay(lathe([(0.0115, 0), (0.0112, 0.0028), (0.0086, 0.0034), (0.0084, 0.0008), (0, 0.0008)], 16), (0, y + 0.0014, 0))
    k.add(CHROME, join(*(moved(socket, (x, 0, z)) for x, z in PANEL_LEDS)))
    k.add(paint("4a4f4c", rough=0.15), join(*(moved(scaled(PANEL_LENS, 0.93), (x, y, z)) for x, z in PANEL_LEDS)))
    k.add(CHALK, join(*(writing(x - 0.017, x + 0.017, z - 0.0225, 0.0055, round(1e3 * (x + z)) + seed, 0.95, y + 0.0020) for x, z in PANEL_LEDS)))
    # The screen
    deep = _tube(k, -0.440, 0.060, 1.335, 1.725, y)
    line = np.linspace(-0.40, 0.02, 90)
    thin = paint("1c5a3a", glow=0.35)
    k.add(thin, *(tube([(x, deep(x, z), z) for x in np.linspace(-0.40, 0.02, 9)], 0.0006, 4) for z in np.arange(1.41, 1.66, 0.04)), *(tube([(x, deep(x, z), z) for z in np.linspace(1.38, 1.68, 7)], 0.0006, 4) for x in np.arange(-0.39, 0.02, 0.04)))
    wave = 1.53 + 0.055 * np.sin(9 * line + seed) * np.sin(23 * line) + 0.022 * np.sin(71 * line + 2 * seed) * np.sin(5 * line) + rng.normal(0, 0.0035, len(line))
    k.rod((SCREEN, SCREEN_BLUE, LED_AMBER)[seed % 3], [(x, deep(x, z), z) for x, z in zip(line, wave)], 0.0013, 5)
    # Two instruments, four switches and three buttons
    for x in (0.165, 0.330):
        k.have(meter(0.140, float(rng.uniform(-0.6, 0.6))), (x, y, 1.615)), _tag(k, x, 1.722, y, 0.09, 0.016, seed + round(100 * x))
    for i, x in enumerate((0.12, 0.21, 0.30, 0.39)):
        up = rng.random() < 0.6
        k.have(knob(0.021, (-0.7, 0.0, 0.7)[(i + seed) % 3]) if (i + seed) % 2 else toggle(up, 1.7), (x, y, 1.395)), _tag(k, x, 1.450, y, 0.062, 0.013, seed + i)
    for i, x in enumerate((0.13, 0.25, 0.37)):
        first = (i + seed) % 3 == 0
        k.have(push(RED if first else (GREEN, YELLOW)[i % 2], 0.026 if first else 0.019, first), (x, y, 1.175)), _tag(k, x, 1.246, y, 0.075, 0.015, seed + 9 + i)
    k.add(BLACK, field(0.095, 0.425, 1.3050, 1.3075, y + 0.0006), field(0.095, 0.425, 1.5050, 1.5075, y + 0.0006))
    for x, r in ((-0.30, 0.0165), (-0.18, 0.0125)):
        k.rod(ZINC, [(x, 0.05, 1.80), (x, 0.05, 2.60)], r, 18), k.drum(ZINC, (x, 0.05, 1.812), r + 0.008, 0.012, sides=6), k.drum(ZINC, (x, 0.05, 2.20), r + 0.004, 0.030, sides=20)
        for z in (1.98, 2.46):
            k.slab(ZINC, x - r - 0.014, x + r + 0.014, 0.03, 0.034, z - 0.009, z + 0.009), k.add(ZINC, moved(turned([(r, -0.009), (r + 0.002, -0.009), (r + 0.002, 0.009), (r, 0.009)], 18), (x, 0.05, z)))
            k.slab(ZINC, x - 0.008, x + 0.008, 0, 0.032, z - 0.008, z + 0.008), k.screws([(x + s * (r + 0.008), 0.034, z) for s in (1, -1)])
    k.solid(-0.48, 0.48, 0, 0.12, 1.02, 1.80)
    return k.piece("panel", 0.96, 0.12)


def _worn(x0, x1, y0, y1, seed=0, step=0.022, much=0.60, within=None) -> Mesh:
    """Paint on a floor, as far as feet and wheels have left it."""
    x, y = np.meshgrid(np.linspace(x0, x1, max(2, round((x1 - x0) / step) + 1)), np.linspace(y0, y1, max(4, round((y1 - y0) / step) + 1)))
    p = np.column_stack([x.ravel(), y.ravel(), np.full(x.size, 0.0024)])
    left = much + 0.62 * humps(p, 0.30, seed) + 0.45 * humps(p, 0.05, seed + 1) - 0.25 * np.clip(1 - np.minimum(y - y0, y1 - y).ravel() / 0.012, 0, 1)
    if within is not None:
        left = np.minimum(left, 20 * within(p[:, 0], p[:, 1]))
    return parted(net(p.reshape(*x.shape, 3)), left)[1]


KILIM = [real("rough_linen", code, rough=1.0, wide=0.30, lay="upright") for code in ("572620", "8f7d61", "26323e", "71552d", "191b1d")]  # madder, wool as it is, indigo, ochre, black


def _kilim(x, y, w, d) -> np.ndarray:
    """Which wool is where in a rug of that half width and half depth: bands with steps and diamonds in them."""
    far, across = w - np.abs(x), np.abs(y)
    found = np.zeros(x.shape, dtype=int)
    at = 0.0
    for wide, wool in ((0.050, 4), (0.030, 1), (0.090, 2), (0.018, 1), (0.120, 0), (0.018, 1), (0.055, 3), (0.018, 4), (0.170, 2), (0.018, 4), (0.055, 3), (0.018, 1)):
        found[(far >= at) & (far < at + wide)] = wool
        middle, half = far - at - wide / 2, wide / 2
        if wide > 0.10:  # a row of diamonds, one in the other
            tile = np.abs((y + 0.13) % 0.26 - 0.13)
            for size, inner in ((1.0, 1), (0.72, 3), (0.42, 4)):
                found[(np.abs(middle) / half + tile / 0.125 < size) & (np.abs(middle) < half)] = inner
        at += wide
    field_ = far >= at
    tile, along = np.abs((y + 0.29) % 0.58 - 0.29), np.abs(x)
    for size, wool in ((1.0, 4), (0.93, 1), (0.84, 2), (0.56, 3), (0.48, 0), (0.22, 1)):
        found[field_ & (along / max(w - at, 0.1) + tile / 0.27 < size)] = wool
    found[across > d - 0.028] = 2
    return found


def on_floor(what: str, *sizes, seed=0) -> Piece:
    """What is flat on the floor: oil, painted lines, a grate, a rug."""
    k = Kit()
    if what == "oil":
        from haul.places import station_halls as halls

        rx, ry = sizes
        rng, oil = np.random.default_rng(seed + 50), paint("0a0a0b", rough=0.07)
        much = lambda x, y: 0.80 * (1 - np.hypot(x / rx, y / ry) ** 2) + 0.42 * halls._uneven(x, y, 0.80 * rx, seed) + 0.13 * halls._uneven(x, y, 0.09, seed + 1)  # noqa: E731
        k.have([halls._drift(lambda x, y: 0.0026 * np.clip(6 * much(x, y) + 0.80, -1, 1), -1.7 * rx, 1.7 * rx, -1.7 * ry, 1.7 * ry, 0.014, real("concrete_floor_02", "161617", rough=0.55), 0.0)])
        k.have([halls._drift(lambda x, y: 0.0027 + 0.0012 * np.clip(6 * much(x, y), -1, 1), -1.7 * rx, 1.7 * rx, -1.7 * ry, 1.7 * ry, 0.014, oil, 0.0027)])
        for i in range(24):
            a, far, r = rng.uniform(0, math.tau), rng.uniform(1.15, 1.95), 0.003 + 0.021 * rng.random() ** 3
            k.add(oil, moved(patch(r, r * rng.uniform(0.6, 1.0), seed + i + 1, 0.0016, 16), (far * rx * math.cos(a), far * ry * math.sin(a), 0)))
    elif what == "frame":  # a field with yellow and black around it
        w, d = sizes[0] / 2, sizes[1] / 2
        for i, (x0, x1, y0, y1) in enumerate(((-w, w, -d, -d + 0.10), (-w, w, d - 0.10, d), (-w, -w + 0.10, -d + 0.10, d - 0.10), (w - 0.10, w, -d + 0.10, d - 0.10))):
            left = _worn(x0, x1, y0, y1, seed + 3 * i, 0.025, 0.62) if i < 2 else moved(_worn(y0, y1, -x1, -x0, seed + 3 * i, 0.025, 0.62), yaw=math.pi / 2)
            slant = (left[0][:, 0] + left[0][:, 1]) % 0.30
            for part, colour in zip(parted(left, np.minimum(slant - 0.075, 0.225 - slant)), (YELLOW, BLACK)):
                if part is not None:
                    k.add(colour, part)
    elif what == "line":
        long, wide = sizes
        k.add(YELLOW, _worn(-long / 2, long / 2, -wide / 2, wide / 2, seed + round(10 * long)))
    elif what == "arrow":
        k.add(WHITE, _worn(-0.6, 0.6, -0.20, 0.20, seed, 0.02, 0.62, lambda x, y: np.where(x < 0.2, 0.06, 0.5 * (0.6 - x)) - np.abs(y)))
    elif what == "grate":  # flat bars on edge, a finger apart, over a channel
        w, d = sizes[0] / 2, sizes[1] / 2
        k.add(HOLE, sheet((-w, -d, 0.0012), (w, -d, 0.0012), (w, d, 0.0012), (-w, d, 0.0012)))
        long, short = max(w, d), min(w, d)
        bars = [block((0.0022, short - 0.02, 0.0026), (t, 0, 0.0030)) for t in np.arange(-long + 0.045, long - 0.02, 0.0335)] + [block((long - 0.02, 0.0022, 0.0018), (0, t, 0.0026)) for t in np.linspace(-short, short, 2 * round(short / 0.10) + 1)[1:-1]]
        frame = [block((long, 0.014, 0.0033), (0, s * (short - 0.014), 0.0033)) for s in (1, -1)] + [block((0.014, short, 0.0033), (s * (long - 0.014), 0, 0.0033)) for s in (1, -1)]
        k.add(ZINC, *(moved(mesh, yaw=0.0 if w >= d else math.pi / 2) for mesh in (join(*bars), *frame)))
    elif what == "rug":
        w, d, step = sizes[0] / 2 - 0.05, sizes[1] / 2, 0.0145
        x, y = np.meshgrid(np.linspace(-w, w, round(2 * w / step) + 1), np.linspace(-d, d, round(2 * d / step) + 1))
        p = np.column_stack([x.ravel(), y.ravel(), 0 * x.ravel()])
        edge = np.minimum(w - np.abs(p[:, 0]), d - np.abs(p[:, 1]))
        p[:, 2] = 0.0052 + 0.0022 * humps(p, 0.45, 3) - 0.0036 * np.clip(1 - edge / 0.012, 0, 1)
        v, f = net(p.reshape(*x.shape, 3))
        middle = v[f].mean(axis=1)
        wool = _kilim((np.floor(middle[:, 0] / step) + 0.5) * step, (np.floor(middle[:, 1] / step) + 0.5) * step, w, d)
        for number, colour in enumerate(KILIM):
            k.add(colour, (v, f[wool == number]))
        rng = np.random.default_rng(5)
        ends = [(s, t, rng.uniform(-0.016, 0.016), rng.uniform(0.032, 0.050)) for s in (1, -1) for t in np.arange(-d + 0.008, d - 0.004, 0.011)]
        k.add(KILIM[1], join(*(sheet(*[(s * q, r, 0.0024) for q, r in ((w - 0.004, t - 0.0022), (w + far, t + lean - 0.0012), (w + far, t + lean + 0.0012), (w - 0.004, t + 0.0022))][::s]) for s, t, lean, far in ends)))
    return k.piece(what, 0.0, 0.0)


def snow(w, d, h, seed=0, solid=True) -> Piece:
    """Snow that the wind has left at a wall."""
    from haul.places import station_halls as halls  # it begins with this file, and all the snow of the place is made there

    k, uneven = Kit(), halls._uneven

    def lies(x, y):
        near = np.clip(1 - y / (d * (0.96 + 0.16 * uneven(x, 0 * x, 0.50, seed + 1))), 0, 1)
        soft = np.cos(np.clip(np.abs(x) / w, 0, 0.5) * math.pi) ** 0.8 * near**1.3 * (1.6 - 0.6 * near)
        return h * soft * (1 + 0.16 * uneven(x, y, 0.75, seed + 2)) + np.minimum(6 * soft, 1) * (0.012 * uneven(x, y, 0.17, seed + 3) + 0.006 * uneven(x + 0.4 * y, 3 * y - x, 0.15, seed + 4) + 0.0025 * uneven(x, y, 0.035, seed + 5)) - 0.004

    k.have([halls._drift(lies, -w / 2, w / 2, 0.0, 1.10 * d, 0.019)])
    halls._blown(k, lambda x, y: 0.9 - 0.9 * np.hypot(x / (0.60 * w), (y - 0.15 * d) / (0.98 * d)) ** 3 + 0.34 * uneven(x, y, 0.32, seed + 6) + 0.24 * uneven(x, y, 0.10, seed + 7), -0.72 * w, 0.72 * w, 0.0, 1.45 * d, 0.008, 0.024, seed)
    if solid:
        k.solid(-0.40 * w, 0.40 * w, 0, 0.45 * d, 0, 0.55 * h)
    return k.piece("snow", w, d)


def icicles(long=1.6, seed=0, z=2.58) -> Piece:
    """They hang from a ridge of ice where warm air gets out under the roof."""
    from haul.places import station_halls as halls

    k, rng, x = Kit(), np.random.default_rng(seed), -long / 2 + 0.02
    along = np.linspace(-long / 2, long / 2, round(long / 0.035))
    k.rod(halls.ICICLES, [(t, 0.050 + 0.008 * math.sin(9 * t + seed), z + 0.006) for t in along], 0.020 + 0.009 * np.sin(23 * along + seed) * np.sin(7 * along) + rng.uniform(-0.003, 0.003, len(along)), 12)
    while x < long / 2 - 0.02:
        h = (0.05 + 0.33 * rng.random() ** 1.7) * (0.55 + 0.45 * math.sin(4.3 * x + 2 * seed) ** 2)
        k.add(halls.ICICLES, halls._icicle((x, 0.050 + rng.uniform(-0.016, 0.020), z), h, 0.0065 + 0.042 * h, seed + 7.3 * x))
        x += rng.uniform(0.020, 0.075)
    return k.piece("icicles", long, 0.1)


# ---------------------------------------------------------------- the snow lock and the quarters


FUR, LINING, KNIT = paint("8f7a5e", rough=1.0), real("Fabric022", "3c3a36", rough=1.0), real("Fabric022", "1d1f22", rough=1.0)
LAMINATE, BOARD = real("Plastic010", "76877e", rough=0.42, lay="grain"), real("plywood", "8a7a5e", rough=0.55, wide=0.8, coat=0.25)
SEAT = real("fabric_leather_01", "6e3a22", rough=0.5)


def _cloth(grid, colour: Paint, towards=None) -> Part:
    """Cloth through rows of points, seen from the side of `towards`. Without that the rows are rings, seen from outside."""
    g = np.asarray(grid, dtype=float)
    to = g - g.mean(axis=1, keepdims=True) if towards is None else np.broadcast_to(np.asarray(towards, dtype=float), g.shape)
    return _surface(g, colour, bool((forms.normals_of(g, False) * to).sum() < 0))


def _limb(line, wide, deep, bulge, sides=26) -> np.ndarray:
    """Rings of points around a line, for a sleeve: `bulge` says for places how far they stick out."""
    p, a = np.asarray(line, dtype=float), np.linspace(0, math.tau, sides + 1)
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    side = np.cross(way, (0.0, 1.0, 0.0))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    out = np.cos(a)[:, None] * side[:, None] + np.sin(a)[:, None] * np.cross(side, way)[:, None]
    size = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(wide)), wide)[:, None] * np.cos(a) ** 2 + np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(deep)), deep)[:, None] * np.sin(a) ** 2
    skin = p[:, None] + size[..., None] * out
    return skin + bulge(skin.reshape(-1, 3)).reshape(size.shape)[..., None] * out


def _parka(k: Kit, x, colour: Paint, seed=0, quilted=False) -> None:
    """A parka that hangs from a hook by the loop in its collar: slack shoulders, empty sleeves, pockets with flaps, fur
    around the hood."""
    cloth, low, high, seam = _dyed(real("Fabric028", "808080", rough=0.9), colour), 0.885, 1.535, 0.086
    wide = lambda z: np.interp(z, (low, 1.02, 1.28, 1.40, 1.48, high), (0.205, 0.200, 0.186, 0.160, 0.108, 0.080))  # noqa: E731

    def shell(a, z, out=0.0):
        t, w, d = (z - low) / (high - low), wide(z), np.interp(z, (low, 1.02, 1.28, 1.42, high), (0.092, 0.092, 0.086, 0.074, 0.058))
        c, s = np.cos(a), np.sin(a)
        p = np.stack([np.sign(c) * np.abs(c) ** 0.8 * w, np.sign(s) * np.abs(s) ** 0.8 * d, z], axis=-1)
        q = p.reshape(-1, 3) + (3.0 * seed, 0, 0)
        bulge = 0.012 * humps(q * (1, 1, 0.5), 0.15, seed) - 0.015 * folds(q * (1, 1.3, 0.7), 0.15, seed + 5, 0.24)
        bulge = bulge.reshape(a.shape) + 0.010 * (1 - t) * np.cos(5 * a + seed + 2.5 * z) - (0.016 + 0.004 * np.cos(44 * a)) * np.exp(-(((z - 1.17) / 0.016) ** 2))
        if quilted:
            bulge = bulge + 0.014 * np.abs(np.sin(math.pi * (z - low) / seam)) ** 0.55 - 0.006
        m = np.stack([c / w, s / d, 0 * c], axis=-1)
        p = p + m / np.linalg.norm(m, axis=-1, keepdims=True) * (bulge + out)[..., None]
        return np.stack([x + p[..., 0], np.maximum(0.128 - 0.016 * t + p[..., 1], 0.010), p[..., 2]], axis=-1)

    def sewn(u0, u1, z0, z1, out, stuff=cloth, n=12):  # onto its front, this far from its middle
        u, z = np.meshgrid(*(np.concatenate([[a], np.linspace(a + 0.0015, b - 0.0015, n), [b]]) for a, b in ((u0, u1), (z0, z1))))
        edge = np.minimum(np.minimum(u - u0, u1 - u), np.minimum(z - z0, z1 - z))
        a = np.arccos(np.sign(u) * np.minimum(np.abs(u) / wide(z), 1) ** 1.25)
        k.have([_cloth(shell(a, z, np.where(edge < 1e-6, -0.003, 0.0022 + out * np.clip(edge / 0.014, 0, 1) ** 0.5)), stuff, (0, 1, 0))])

    z = np.linspace(low, high, 74 if quilted else 50)
    k.have([_cloth(shell(*np.meshgrid(np.linspace(0, math.tau, 73), z)), cloth)])
    a, h = np.meshgrid(np.linspace(0, math.tau, 73), np.array([0.930, 0.932, 0.958, 0.960]))
    k.have([_cloth(shell(a, h, np.array([[-0.002], [0.0025], [0.0025], [-0.002]])), paint("a3a6a4", rough=0.25, metal=0.4))])
    sewn(-0.026, 0.026, low + 0.004, high - 0.01, 0.006)
    for s in (1, -1):
        sewn(*sorted((s * 0.052, s * 0.158)), 0.985, 1.120, 0.013), sewn(*sorted((s * 0.049, s * 0.161)), 1.098, 1.140, 0.017)
        sewn(*sorted((s * 0.048, s * 0.128)), 1.245, 1.335, 0.007), sewn(*sorted((s * 0.046, s * 0.130)), 1.318, 1.350, 0.010)
        line = hw.hanging([(x + s * 0.085, 0.112, 1.490), (x + s * 0.176, 0.124, 1.395), (x + s * 0.217, 0.142, 1.24), (x + s * 0.226, 0.156, 1.10), (x + s * 0.228, 0.168, 1.005)], 9)

        def creased(p, s=s):
            q = p + (5.0 * seed + s, 0, 0)
            puffs = 0.010 * np.abs(np.sin(math.pi * (p[:, 2] - 1.0) / 0.075)) ** 0.55 - 0.004 if quilted else 0.0
            return 0.005 * humps(q * (1, 1, 1.3), 0.07, seed) - 0.011 * folds(q * (0.55, 0.55, 1.5), 0.075, seed + 7, 0.22) + puffs

        k.have([_cloth(_limb(line, (0.050, 0.060, 0.056, 0.053, 0.050, 0.047), (0.050, 0.055, 0.052, 0.048, 0.046, 0.043), creased), cloth)])
        k.have([_cloth(_limb([line[-1] + (0, 0, h) for h in (0.012, 0.0, -0.030, -0.050, -0.052)], (0.044, 0.040, 0.038, 0.037, 0.030), (0.040, 0.036, 0.034, 0.033, 0.026), lambda p: 0.0016 * np.sign(np.cos(26 * np.arctan2(p[:, 1] - line[-1][1], p[:, 0] - line[-1][0]))), 78), KNIT)])
        k.add(HOLE, moved(cylinder(0.034, 0.001, sides=20), line[-1] - (0, 0, 0.047)))
    k.screws([tuple(shell(np.array(math.pi / 2), np.array(h), 0.0085)) for h in np.arange(low + 0.06, high - 0.05, 0.105)], radius=0.0062, colour=CHROME)
    a = np.linspace(0, math.tau, 49)
    c, s = np.cos(a), np.sin(a)
    droop = 0.016 * np.sin(2 * a + seed)

    def hood(f, y, less=0.0):
        g = np.column_stack([x + (0.090 * f - less) * c * (1 - 0.18 * s), y + 0.020 * s + 0.4 * droop, 1.553 + (0.094 * f - less) * s + droop * f])
        return g + (0.010 * humps(g + (seed, 0, 0), 0.09, seed + 3) - 0.010 * folds(g + (seed, 0, 0), 0.09, seed + 4, 0.25))[:, None] * np.column_stack([c, 0 * c, s]) * min(1.0, 12 * abs(0.2 - y))

    steps = ((1.0, 0.200), (1.05, 0.180), (1.09, 0.145), (1.06, 0.105), (0.92, 0.065), (0.66, 0.036), (0.33, 0.020), (0.02, 0.014))
    k.have([_cloth([hood(f, y) for f, y in steps], cloth), _cloth([hood(f, y + 0.006, 0.006 * min(1, f)) for f, y in steps], LINING, (0, 1, 0))])
    rim, b = hood(1.0, 0.203), np.linspace(0, math.tau, 13)
    out = np.column_stack([c, 0.15 + 0 * c, s])
    thick = 0.016 * (1 + 0.25 * humps(rim + (0, seed, 0), 0.05, seed))
    ruff = _cloth(rim[:, None] + thick[:, None, None] * (np.cos(b)[:, None] * out[:, None] + np.sin(b)[:, None] * np.array([0.0, 1.0, 0.0])), real("curly_teddy_natural", "86705a", rough=1.0, wide=0.25))
    middle = rim.mean(axis=0)
    k.have([ruff]), k.add(FUR, combed(ruff.mesh, lambda p: (p - middle) * (9, 2, 9) + (0, 0.25, -0.15), 1300, 0.030, seed, 0.0011))


def _boot(k: Kit, x, y, yaw, left=True, dirty=False, tint=None) -> None:
    k.have(scan("rubber_boots", (None, None, 0.345), only=("rubber_boots_dirty_l" if left else "rubber_boots_dirt_r") if dirty else ("rubber_boots_l" if left else "rubber_boots_r"), back=False, tint=tint), (x, y, 0.006), yaw, cell=0.011)


def coat_rack() -> Piece:
    """Parkas on hooks, and boots under a bench."""
    k, w, d = Kit(), 1.70, 0.42
    for y0, y1 in ((0.022, 0.146), (0.158, 0.282), (0.294, d)):
        k.slab(BOARD, -w / 2, w / 2, y0, y1, 0.433, 0.460, 0.003)
    for x in (-w / 2 + 0.06, 0.12, w / 2 - 0.06):
        for y in (0.050, d - 0.035):
            k.slab(GUN, x - 0.015, x + 0.015, y - 0.015, y + 0.015, 0.004, 0.403), k.slab(RUBBER, x - 0.019, x + 0.019, y - 0.019, y + 0.019, 0, 0.012)
        k.slab(GUN, x - 0.015, x + 0.015, 0.035, d - 0.020, 0.403, 0.433), k.slab(GUN, x - 0.012, x + 0.012, 0.065, d - 0.050, 0.085, 0.109)
        k.screws([(x, y, 0.460) for y in (0.084, 0.220, 0.357)], (0, 0, 1), 0.0045)
    k.slab(GUN, -w / 2 + 0.06, w / 2 - 0.06, 0.043, 0.067, 0.085, 0.109)
    k.slab(RUBBER, -0.80, 0.80, 0.045, 0.405, 0, 0.005)  # a mat for what drips from the boots
    k.add(RUBBER, *(_slab(-0.80, 0.80, y, y + 0.006, 0.005, 0.0085) for y in np.arange(0.045, 0.40, 0.0175)))
    for i, (x, dirty, tint) in enumerate(((-0.52, True, None), (-0.12, False, "2a2c2b"), (0.42, True, "2f3426"))):
        _boot(k, x - 0.062, 0.215 + 0.01 * i, 0.10 - 0.06 * i, False, dirty, tint), _boot(k, x + 0.062, 0.225 - 0.02 * i, -0.08 + 0.10 * i, True, dirty, tint)
    k.slab(BOARD, -w / 2, w / 2, 0, 0.022, 1.62, 1.74, 0.003), k.screws([(x, 0.022, 1.68) for x in (-0.80, -0.28, 0.28, 0.80)], radius=0.005)
    for x in (-0.56, 0.0, 0.56):
        k.slab(IRON, x - 0.014, x + 0.014, 0.022, 0.026, 1.635, 1.725, 0.002), k.screws([(x, 0.026, z) for z in (1.645, 1.715)], radius=0.0045)
        k.rod(IRON, hw.hanging([(x, 0.025, 1.700), (x, 0.070, 1.690), (x, 0.108, 1.712), (x, 0.112, 1.738)], 5), 0.0052, 9), k.add(IRON, ellipsoid((0.0095, 0.0095, 0.0095), (x, 0.112, 1.742), 8, 12))
        k.rod(IRON, hw.hanging([(x, 0.025, 1.660), (x, 0.048, 1.640), (x, 0.066, 1.656), (x, 0.066, 1.668)], 5), 0.0045, 9), k.add(IRON, ellipsoid((0.008, 0.008, 0.008), (x, 0.066, 1.671), 8, 12))
    _parka(k, -0.56, ORANGE, 1), _parka(k, 0.0, CLOTH, 2, True), _parka(k, 0.56, ORANGE, 3)
    k.solid(-w / 2, w / 2, 0.0, d, 0, 0.46)
    k.solid(-0.82, 0.82, 0, 0.27, 0.86, 1.66)
    return k.piece("coats", w, d, cut=1.8)


NAMES = ("BERG", "OLSEN", "KATO", "WEISS", "DUPONT", "NOVAK", "REID", "SILVA")


def lockers(count=3, colour=TEAL, open_one=False) -> Piece:
    """Steel lockers with slots for air, each with a number and a name, some with a padlock."""
    from haul.places import station_halls as halls

    k, one, d, h = Kit(), 0.42, 0.50, 1.90
    w, colour, primer = one * count, colour._replace(stuff=PEBBLE.stuff, wide=PEBBLE.wide), real("rust_coarse_01", "4c382c", rough=0.8)
    k.slab(PEBBLE_DARK, -w / 2, w / 2, 0, d - 0.022, 0.07, h), k.slab(BLACK, -w / 2 + 0.01, w / 2 - 0.01, 0.01, d - 0.05, 0.0, 0.07)
    for i in range(count):
        x0, x1, y = -w / 2 + one * i + 0.0115, -w / 2 + one * (i + 1) - 0.0115, d - 0.002
        x = (x0 + x1) / 2
        k.add(HOLE, field(x0 - 0.004, x1 + 0.004, 0.0835, h - 0.0145, d - 0.0214)), k.slab(colour, x0, x1, d - 0.021, y, 0.0875, h - 0.0185)
        for a, b, z0, z1 in ((x0, x0 + 0.013, 0.0875, h - 0.0185), (x1 - 0.013, x1, 0.0875, h - 0.0185), (x0, x1, 0.0875, 0.1005), (x0, x1, h - 0.0315, h - 0.0185)):
            k.slab(colour, a, b, y - 0.001, y + 0.0022, z0, z1)
        _louvres(k, colour, x - 0.095, x + 0.095, (h - 0.17, h - 0.205, h - 0.24, h - 0.275, 0.27, 0.305, 0.34), y)
        # Boots, wet floors and keys have taken some of the paint off
        p, q = np.meshgrid(np.linspace(x0 + 0.001, x1 - 0.001, 58), np.linspace(0.0885, h - 0.020, 260))
        rim = np.minimum(np.minimum(p - x0, x1 - p), np.minimum(q - 0.0875, h - 0.0185 - q))
        more = 0.75 * np.exp(-(q - 0.0875) / 0.045) + 0.55 * np.exp(-rim / 0.006) + 0.60 * np.exp(-((p - x0 - 0.055) ** 2 + 0.4 * (q - 1.02) ** 2) / 0.05**2) - 0.35
        halls._chips(k, np.dstack([p, np.where(rim < 0.0135, y + 0.0025, y + 0.0004), q]), primer, 0.72, 0.028, 7 * i + count, more)
        k.add(ZINC, *(cylinder(0.0055, 0.030, (x1 + 0.0045, y + 0.001, z), 12) for z in (0.30, 0.98, h - 0.30)))
        k.slab(IRON, x0 + 0.030, x0 + 0.072, y, y + 0.0022, 0.985, 1.125, 0.002), k.slab(HOLE, x0 + 0.038, x0 + 0.064, y + 0.001, y + 0.0026, 1.000, 1.110)
        k.add(CHROME, hw.pipe([(x0 + 0.051, y, 1.095), (x0 + 0.051, y + 0.020, 1.088), (x0 + 0.051, y + 0.020, 1.022), (x0 + 0.051, y, 1.015)], 0.0050, 0.012, 9))
        if (i + count) % 2:
            k.slab(BRASS, x0 + 0.036, x0 + 0.066, y + 0.008, y + 0.020, 0.940, 0.968, 0.003), k.add(CHROME, hw.pipe([(x0 + 0.042, y + 0.014, 0.966), (x0 + 0.042, y + 0.014, 0.998), (x0 + 0.060, y + 0.014, 0.998), (x0 + 0.060, y + 0.014, 0.966)], 0.0023, 0.008, 8))
            k.slab(ZINC, x0 + 0.044, x0 + 0.058, y, y + 0.016, 0.990, 0.9925)
        k.slab(IVORY, x - 0.030, x + 0.030, y, y + 0.0012, h - 0.385, h - 0.345, 0.0), k.add(INK, letters(str(i + 1), 0.0052, (x, y + 0.0017, h - 0.365)))
        k.slab(ZINC, x - 0.052, x + 0.052, y, y + 0.0010, h - 0.440, h - 0.412), k.add(SHEET, field(x - 0.049, x + 0.049, h - 0.437, h - 0.415, y + 0.0015)), k.add(INK, letters(NAMES[(i + 3 * count) % len(NAMES)], 0.0026, (x, y + 0.002, h - 0.426)))
        if i == 1:
            k.have([joinery.picture(real("winter_valley", "ffffff", rough=0.6), (0.1, 0.9, 0.3, 0.7), [(x - 0.09, 1.215), (x + 0.09, 1.215), (x + 0.09, 1.335), (x - 0.09, 1.335)], y + 0.0012)])
            k.add(CHALK, *(field(x + p - 0.018, x + p + 0.018, z, z + 0.013, y + 0.0016) for p, z in ((-0.085, 1.330), (0.085, 1.330))))
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    return k.piece("lockers", w, d, cut=2.0)


def _tyre(k: Kit, at, r, half, rim=ZINC) -> None:
    """A small wheel of rubber, whose axle goes along y."""
    k.add(RUBBER, moved(turned([(0.62 * r, -half), (0.90 * r, -half), (r, -0.55 * half), (r, 0.55 * half), (0.90 * r, half), (0.62 * r, half)], 36), at, roll=-math.pi / 2))
    k.add(rim, moved(turned([(0, -0.7 * half), (0.30 * r, -0.7 * half), (0.36 * r, -0.2 * half), (0.56 * r, -0.2 * half), (0.62 * r, -0.85 * half), (0.65 * r, -0.85 * half), (0.65 * r, 0.85 * half), (0.62 * r, 0.85 * half), (0.56 * r, 0.2 * half), (0.36 * r, 0.2 * half), (0.30 * r, 0.7 * half), (0, 0.7 * half)], 30), at, roll=-math.pi / 2))
    for s in (1, -1):
        k.bolts([(at[0], at[1] + s * 0.7 * half, at[2])], (0, s, 0), 0.12 * r)


def heater() -> Piece:
    """An oil heater with a fan, as it stands in tents and sheds. It blows along x."""
    k, y, z = Kit(), 0.27, 0.55
    along = lambda line, sides=44: moved(lathe(line, sides), (0, y, z), 0, math.pi / 2)  # noqa: E731
    k.add(ORANGE, along([(0.166, -0.395), (0.171, -0.391), (0.171, -0.385), (0.168, -0.381), (0.168, 0.372), (0.171, 0.376), (0.171, 0.384), (0.166, 0.388)]))
    hot = real("Metal038", "57504a", rough=0.42, metal=0.7)
    k.add(hot, along([(0.150, 0.36), (0.150, 0.440), (0.153, 0.446), (0.153, 0.452), (0.149, 0.455)]), moved(lathe([(0.147, 0.455), (0.147, 0.30)], 44), (0, y, z), 0, math.pi / 2), along([(0.168, 0.386), (0.150, 0.388)]))
    k.add(paint("ff6a22", glow=3.2), moved(lathe([(0.108, 0.300), (0.090, 0.309), (0, 0.312)], 32), (0, y, z), 0, math.pi / 2))
    k.add(hot, *(moved(turned([(q - 0.006, a), (q + 0.006, a), (q + 0.004, a + 0.016), (q - 0.004, a + 0.016)], 36), (0, y, z), 0, math.pi / 2) for q, a in ((0.030, 0.345), (0.062, 0.340), (0.094, 0.335), (0.124, 0.330))))
    k.add(hot, *(moved(_slab(0.358, 0.363, -0.006, 0.006, -0.146, 0.146), (0, y, z), roll=t) for t in (0.4, 0.4 + math.pi / 3, 0.4 + 2 * math.pi / 3)))
    k.add(ZINC, *(moved(ring(q, 0.0017, sides=40, around=6), (-0.402 - 0.012 * (1 - q / 0.16), y, z), 0, math.pi / 2) for q in np.arange(0.030, 0.166, 0.0152)))
    k.add(ZINC, *(tube([(-0.396, y + 0.166 * c, z + 0.166 * s), (-0.411, y + 0.05 * c, z + 0.05 * s), (-0.413, y, z)], 0.002, 6) for c, s in ((math.cos(a), math.sin(a)) for a in np.arange(6) * math.tau / 6 + 0.2)))
    k.drum(BLACK, (-0.372, y, z), 0.040, 0.014, "x", 24)
    for a in np.arange(5) * math.tau / 5:
        blade = np.array([[(-0.375 + 0.018 * (q - 0.5) * (1.4 - r / 0.15), r * math.cos(b), r * math.sin(b)) for q, b in ((0.0, a), (0.5, a + 0.34), (1.0, a + 0.70))] for r in (0.035, 0.09, 0.150)])
        k.add(BRUSHED, moved(hw.sheet(blade, 0.0015), (0, y, z)))
    # Its tank, on a frame with two wheels
    k.slab(GUN, -0.35, 0.29, 0.10, 0.44, 0.14, 0.345, 0.028), k.slab(IRON, -0.352, 0.292, 0.098, 0.442, 0.2415, 0.2455, 0.002)
    k.slab(ORANGE, -0.20, 0.20, 0.17, 0.37, 0.345, 0.392, 0.006)
    k.drum(BLACK, (-0.27, 0.36, 0.352), 0.032, 0.010, sides=24), k.add(BLACK, moved(turned([(0, 0), (0.028, 0), (0.030, 0.004), (0.030, 0.016), (0.024, 0.020), (0, 0.020)], 12), (-0.27, 0.36, 0.361)))
    k.have(dial(0.022, 0.6), (0.20, 0.446, 0.29)), k.have(knob(0.021, 0.9), (0.12, 0.370, 0.374)), k.have(pilot(LED_AMBER, 0.006), (0.05, 0.370, 0.374)), k.have(toggle(True, 1.5), (0.00, 0.370, 0.374))
    _note(k, -0.10, 0.352, 0.3712, 0.13, 0.034, 5, YELLOW)
    k.rod(RUBBER, hw.hanging([(-0.18, 0.40, 0.345), (-0.20, 0.445, 0.36), (-0.15, 0.450, 0.42), (-0.16, 0.436, 0.47)], 6), 0.0055, 8)
    for s in (1, -1):
        q = y + s * 0.185
        k.add(BLACK, hw.pipe([(-0.42, q, 0.40), (-0.36, q, 0.115), (0.36, q, 0.115), (0.43, q, 0.015), (0.455, q, 0.015)], 0.0125, 0.05, 12)), _tyre(k, (-0.30, y + s * 0.200, 0.092), 0.092, 0.018)
    k.add(BLACK, tube([(-0.42, y - 0.185, 0.40), (-0.42, y + 0.185, 0.40)], 0.0125, 12), tube([(0.40, y - 0.185, 0.054), (0.40, y + 0.185, 0.054)], 0.010, 10)), k.rod(ZINC, [(-0.30, y - 0.215, 0.092), (-0.30, y + 0.215, 0.092)], 0.007, 10)
    k.add(BLACK, *(_slab(x - 0.016, x + 0.016, y - 0.19, y + 0.19, 0.122, 0.142) for x in (-0.22, 0.20)))
    k.rod(BLACK, hw.bent([(-0.19, y, 0.716), (-0.16, y, 0.745), (0.16, y, 0.745), (0.19, y, 0.716)], 0.02), 0.010, 12), k.add(RUBBER, _lay(cylinder(0.0155, 0.075, sides=16), (0, y, 0.745), "x"))
    k.screws([(x, y + 0.1685 * math.cos(a), z + 0.1685 * math.sin(a)) for x in (-0.34,) for a in (0.5, -0.5)], (0, 1, 0), 0.005)
    _tag(k, 0.02, 0.555, y + 0.1688, 0.17, 0.040, text="POLAR 30", board=BLACK)
    k.solid(-0.44, 0.47, 0.06, 0.48, 0, 0.72)
    k.glow((0.62, 0.27, 0.52), 0.06, (1.0, 0.42, 0.12), 42000)
    return k.piece("heater", 0.95, 0.52)


def _ski(k: Kit, x, long, colour: Paint, lean, seed=0, edge=WOOD) -> None:
    """One that stands against a wall, its tip bent forwards."""
    z = np.concatenate([np.linspace(0, long - 0.30, 9), np.linspace(long - 0.27, long, 14)])
    half = np.interp(z, (0, 0.02, 0.10, 0.45 * long, long - 0.22, long - 0.07, long - 0.02, long), (0.024, 0.034, 0.0375, 0.0330, 0.0410, 0.030, 0.016, 0.004))
    thick = np.interp(z, (0, 0.45 * long, long - 0.25, long), (0.0045, 0.0125, 0.0045, 0.0035))
    y = 0.125 - lean * (z - 0.5 * long) + 0.38 * np.maximum(z - (long - 0.24), 0) ** 1.7
    for stuff, a, b in ((edge, -1.0, 0.55), (colour, 0.55, 1.0)):  # wood, and lacquer on it
        k.add(stuff, hw.swept([[(x + h, m + a * t, q), (x + h, m + b * t, q), (x - h, m + b * t, q), (x - h, m + a * t, q)] for h, t, m, q in zip(half, thick, y, z)]))
    on = lambda q: float(np.interp(q, z, y + thick))  # noqa: E731
    k.add(CHALK, *(net(np.stack([[(x + s * 0.023 + 0.0012, on(q) + 0.0006, q) for q in z[1:14]], [(x + s * 0.023 - 0.0012, on(q) + 0.0006, q) for q in z[1:14]]])) for s in (1, -1)))
    k.add(CHALK, moved(letters(("NORD", "TUNDRA", "FJELL")[seed % 3], 0.0052, (0, 0, 0)), (x, on(long - 0.42) + 0.0014, long - 0.42), 0, math.pi / 2))
    m, foot = 0.45 * long, on(0.45 * long)
    k.slab(BRUSHED, x - 0.030, x + 0.030, foot - 0.002, foot + 0.004, m - 0.06, m + 0.07, 0.002), k.slab(RUBBER, x - 0.028, x + 0.028, foot - 0.002, foot + 0.007, m - 0.26, m - 0.16, 0.003)
    k.add(BRUSHED, *(_slab(x + s * 0.034 - 0.0012, x + s * 0.034 + 0.0012, foot, foot + 0.028, m - 0.045, m + 0.060, 0.001) for s in (1, -1)))
    k.add(CHROME, hw.pipe([(x + 0.034, foot + 0.018, m + 0.035), (x + 0.030, foot + 0.030, m + 0.085), (x - 0.030, foot + 0.030, m + 0.085), (x - 0.034, foot + 0.018, m + 0.035)], 0.0022, 0.015, 8))
    k.add(IRON, hw.pipe([(x + 0.036, foot + 0.010, m - 0.02), (x + 0.037, foot + 0.010, m - 0.24), (x, foot + 0.018, m - 0.285), (x - 0.037, foot + 0.010, m - 0.24), (x - 0.036, foot + 0.010, m - 0.02)], 0.0020, 0.03, 7))
    k.screws([(x + p, foot + 0.004, m + q) for p in (-0.018, 0.018) for q in (-0.045, 0.05)], radius=0.0038)


def skis() -> Piece:
    """Skis, poles and snow shoes against a wall."""
    k, w = Kit(), 1.15
    for z in (0.42, 1.42):
        k.slab(WOOD_DARK, -w / 2, w / 2, 0, 0.040, z - 0.045, z + 0.045, 0.003), k.bolts([(x, 0.040, z) for x in (-0.52, 0.0, 0.52)], radius=0.008)
    k.add(BOARD, *(_lay(cylinder(0.0105, 0.040, (0, 0, 0.040), 14), (x, 0.035, 1.42)) for x in (-0.515, -0.27, 0.01, 0.255, 0.44, 0.62) if x < w / 2))
    k.slab(BOARD, -0.55, 0.26, 0.06, 0.15, 0.0, 0.0035)
    for i, (x, colour) in enumerate(((-0.46, RED), (-0.36, RED), (-0.18, WOOD), (-0.08, WOOD), (0.10, BLUE), (0.20, BLUE))):
        _ski(k, x, 1.72 + 0.06 * (i // 2), colour, 0.012 * (1 - i % 3) + 0.018, i // 2)
    for x, more in ((0.335, 0.0), (0.405, 0.006)):
        k.rod(BRUSHED, [(x, 0.130 + more, 0.012), (x, 0.112 + more, 0.70), (x, 0.100 + more, 1.22)], (0.0055, 0.0075, 0.0085), 14), k.add(IRON, moved(lathe([(0.0045, 0.020), (0, 0.0)], 10), (x, 0.130 + more, 0.0)))
        k.add(BLACK, moved(ring(0.050, 0.0042, sides=30, around=8), (x, 0.128 + more, 0.095)), *(tube([(x + 0.007 * c, 0.128 + more + 0.007 * s, 0.103), (x + 0.050 * c, 0.128 + more + 0.050 * s, 0.095)], 0.0032, 7) for c, s in ((math.cos(a), math.sin(a)) for a in np.arange(5) * math.tau / 5)))
        k.add(RUBBER, moved(lathe([(0.0095, 0), (0.0135, 0.004), (0.0125, 0.02), (0.0150, 0.034), (0.0130, 0.048), (0.0150, 0.064), (0.0135, 0.084), (0.0175, 0.104), (0.0150, 0.114), (0, 0.117)], 18), (x, 0.099 + more, 1.200)))
        k.add(KNIT, hw.sheet([[(x + q, 0.099 + more + 0.013 + 0.018 * math.sin(3.1 * t), 1.305 - 0.17 * t) for t in np.linspace(0, 1, 9)] for q in (-0.0065, 0.0065)], 0.0016))
    # A snow shoe: a bent stick, webbing, and the strap for the foot
    a = np.linspace(0, math.tau, 41)[:-1]
    rim = lambda t: np.array([0.53 + 0.098 * math.cos(t) * (1 - 0.26 * math.sin(t)), 0.085, 1.05 + 0.232 * math.sin(t)])  # noqa: E731
    line = [rim(t) for t in a if math.sin(t) > -0.93]
    first = int(np.argmin([p[2] for p in line]))
    line = line[first:] + line[:first]
    k.rod(BOARD, [(0.522, 0.085, 0.745), *line[1:], (0.538, 0.085, 0.745)], 0.0078, 10), k.add(BOARD, *(tube([(0.53 - h, 0.085, z), (0.53 + h, 0.085, z)], 0.0062, 8) for z, h in ((1.13, 0.088), (0.955, 0.090))))
    inside = lambda px, pz: ((px - 0.53) / (0.092 * (1 - 0.26 * (pz - 1.05) / 0.232))) ** 2 + ((pz - 1.05) / 0.226) ** 2 < 1  # noqa: E731
    strings = []
    for s in (1, -1):
        for c in np.arange(-0.36, 0.37, 0.022):
            t = np.linspace(-0.3, 0.3, 121)
            px, pz = 0.53 + 0.62 * t, 1.05 + s * t * 1.0 + c
            some = inside(px, pz)
            if some.sum() > 3:
                i = np.flatnonzero(some)
                strings.append(tube([(px[i[0]], 0.0845 + 0.001 * s, pz[i[0]]), (px[i[-1]], 0.0845 + 0.001 * s, pz[i[-1]])], 0.0011, 4))
    k.add(paint("9a7a4c", rough=0.7), *strings), k.add(paint("3b2a1c", rough=0.7), hw.sheet([[(0.53 + 0.055 * math.cos(t), 0.088 + 0.040 * math.sin(t), 1.055 + q) for t in np.linspace(0, math.pi, 9)] for q in (-0.016, 0.016)], 0.003))
    k.rod(IRON, [(0.53, 0.040, 1.296), (0.53, 0.092, 1.290), (0.53, 0.096, 1.306)], 0.004, 8)
    k.solid(-w / 2, w / 2 + 0.08, 0, 0.18, 0, 1.75)
    return k.piece("skis", w, 0.2, cut=2.0)


def _cover(k: Kit, x0, x1, d, z, colour: Paint, seed, hang, out=0.0) -> None:
    """A blanket over a mattress: smooth where it is tucked in at the wall, creased, and hanging over the front edge."""
    path = np.array(hw.finer(hw.bent([(0.040, z + 0.094), (d - 0.022, z + 0.108), (d - 0.008, z + 0.02), (d - 0.003, z - hang)], (0.045, 0.01), 7), 0.020))
    x, i = np.meshgrid(np.linspace(x0, x1, round((x1 - x0) / 0.022) + 1), np.arange(len(path)), indexing="ij")
    g = np.dstack([x, path[i, 0], path[i, 1]])
    q = g.reshape(-1, 3) + (0, 0, 4.0 * seed)
    lift = (0.0035 * humps(q, 0.20, seed) + 0.012 * folds(q * (1.0, 0.45, 0.45), 0.24, seed + 2, 0.13) + 0.005 * folds(q * (0.5, 1.0, 1.0), 0.13, seed + 6, 0.15)).reshape(x.shape)
    down = np.clip((d - 0.018 - path[i, 0]) / 0.05, 0, 1)
    g[..., 2] += down * (lift + out) - (1 - down) * (path[i, 1] < z) * 0.010 * humps(np.column_stack([x.ravel(), 0 * x.ravel(), 0 * x.ravel()]), 0.35, seed + 8).reshape(x.shape)
    g[..., 1] += (1 - down) * (np.abs(lift) + out + 0.010 * np.clip((z + 0.04 - path[i, 1]) / 0.10, 0, 1) * (1 + np.sin(17 * x + seed)) / 2)
    k.have([_cloth(g, colour, (0, 0.6, 1))])
    k.add(colour._replace(lay="upright"), tube(g[::2, -1], 0.0028, 6))


def bunk(one=ORANGE, other=CLOTH) -> Piece:
    """Two beds, one over the other, along a wall."""
    k, w, d = Kit(), 2.02, 0.90
    for x in (-w / 2 + 0.025, w / 2 - 0.025):
        for y in (0.03, d - 0.03):
            k.drum(FRAME, (x, y, 0.905), 0.0215, 0.870, sides=24), k.drum(BLACK, (x, y, 1.775), 0.0225, 0.006, sides=24), k.add(RUBBER, moved(turned([(0, 0), (0.027, 0), (0.025, 0.045), (0, 0.045)], 20), (x, y, 0)))
            k.solid(x - 0.025, x + 0.025, y - 0.025, y + 0.025, 0, 1.78)
        for z in (0.66, 0.31, 1.62, 1.19):
            k.rod(FRAME, [(x, 0.03, z), (x, d - 0.03, z)], 0.013, 14)
        k.add(FRAME, *(tube([(x, y, top), (x, y, low)], 0.007, 9) for low, top in ((0.31, 0.66), (1.19, 1.62)) for y in np.linspace(0.15, d - 0.15, 5)))
    for z, colour, seed in ((0.36, one, 1), (1.24, other, 2)):
        for y0, y1, s in ((d - 0.046, d - 0.014, 1), (0.014, 0.046, -1)):  # the long sides of the frame are bent from sheet metal
            path = [(y0, z - 0.024), (y1, z - 0.024), (y1, z - 0.090), (y0, z - 0.090)]
            k.add(FRAME, hw.folded(path if s > 0 else [(y0 + y1 - a, b) for a, b in path], -w / 2 + 0.045, w / 2 - 0.045, 0.003))
        k.bolts([(x, d - 0.014, z - 0.057) for x in (-w / 2 + 0.075, w / 2 - 0.075)], radius=0.008)
        k.add(ZINC, *(_slab(x - 0.012, x + 0.012, 0.03, d - 0.03, z - 0.040, z - 0.038) for x in np.linspace(-0.85, 0.85, 11)))
        tick = real("rough_linen", "a9a79c", rough=1.0)
        k.add(tick, joinery.cushion(w / 2 - 0.055, d / 2 - 0.038, 0.056, (0, d / 2 + 0.002, z + 0.032)))
        k.add(LINEN, tube([(-w / 2 + 0.07, d - 0.042, z + 0.080), (w / 2 - 0.07, d - 0.042, z + 0.080)], 0.004, 6))
        sheet_ = real("rough_linen", "b9b7ad", rough=1.0)
        _cover(k, -w / 2 + 0.060, -0.40, d, z - 0.010, sheet_, seed + 20, 0.040), _cover(k, -0.44, w / 2 - 0.045, d, z, _dyed(real("wool_boucle", "808080", rough=1.0, wide=0.5), colour), seed, 0.115 if z < 1 else 0.075)
        _cover(k, -0.58, -0.36, d, z, sheet_, seed + 30, 0.075, 0.006)
        k.have([_cloth(parlour.pillow(0.36, 0.58, 0.115, seed), LINEN, (0, 0, 1))], (-w / 2 + 0.265, d / 2 + 0.01, z + 0.080), 0.06 * (1 if z < 1 else -1.5))
        k.solid(-w / 2, w / 2, 0.0, d, (0 if z < 1 else z - 0.09), z + 0.13)
    k.slab(BOARD, -1.00, -0.10, d + 0.001, d + 0.019, 1.262, 1.390, 0.004), k.bolts([(x, d + 0.019, z) for x in (-0.985, -0.145) for z in (1.295, 1.360)], radius=0.007), k.slab(FRAME, -0.160, -0.130, d - 0.013, d + 0.001, 1.17, 1.385)
    # What is kept under the bed
    k.have(scan("vintage_suitcase", (0.70, None, None), only=[f"vintage_suitcase_01_{part}" for part in ("bottom", "top", "handle", "clasp")], tint="4c3626"), (0.26, 0.84, 0.002), roll=math.pi / 2)
    k.have(scan("cardboard_box_01", (0.40, 0.30, 0.22)), (-0.45, 0.45, 0.0), 0.12, cell=0.012)
    y = d + 0.012
    for x in (w / 2 - 0.42, w / 2 - 0.08):
        k.rod(FRAME, hw.bent([(x, y - 0.030, 1.715), (x, y, 1.690), (x, y, 0.004)], 0.02), 0.0125, 14), k.add(RUBBER, moved(cylinder(0.0155, 0.014), (x, y, 0.014)))
    for z in (0.34, 0.62, 0.90, 1.21, 1.52):
        k.rod(FRAME, [(w / 2 - 0.42, y, z), (w / 2 - 0.08, y, z)], 0.0105, 12), k.slab(RUBBER, w / 2 - 0.385, w / 2 - 0.115, y - 0.013, y + 0.013, z + 0.006, z + 0.0125, 0.002)
    # A lamp to read by, and what somebody has pinned up
    x, z = -w / 2 + 0.15, 0.90
    k.add(WHITE, moved(joinery.loft([[(0.078 * c * q, 0.048 * s * q, h) for c, s in ((math.cos(a), math.sin(a)) for a in np.arange(28) * math.tau / 28)] for q, h in ((1, 0), (1, 0.020), (0.92, 0.028))]), (x, 0, z), roll=-math.pi / 2))
    k.add(LAMP_WARM._replace(glow=2.6, rough=0.25), moved(ellipsoid((0.064, 0.036, 0.026), rings=12, sides=26), (x, 0.027, z), roll=-math.pi / 2))
    k.add(WHITE, *(moved(ring(0.030, 0.0022, sides=20, around=6), (x + q, 0.027, z), 0, math.pi / 2) for q in (-0.030, 0.0, 0.030))), k.add(BLACK, _slab(x - 0.105, x - 0.085, 0, 0.014, z - 0.02, z + 0.02))
    k.rod(WHITE, [(x, 0.006, z + 0.045), (x, 0.006, 1.15)], 0.0035, 6)
    k.glow((x + 0.01, 0.20, 0.93), 0.04, WARM_LIGHT, 12000)
    for i, (px, pz, lean) in enumerate(((-0.42, 0.80, 0.03), (-0.26, 0.92, -0.05), (-0.09, 0.79, 0.02), (0.10, 0.90, -0.02))):
        k.have(scan("postcard_set_01", only=f"postcard_0{i + 1}"), (px, 0.0025, pz), lean=lean)
    k.have([joinery.picture(real("winter_wood", "ffffff", rough=0.7), (0.0, 1.0, 0.0, 1.0), [(0.36, 0.64), (0.76, 0.64), (0.76, 1.08), (0.36, 1.08)], 0.0035)])
    return k.piece("bunk", w, d, cut=1.45)


def _mug(k: Kit, at, colour: Paint, yaw=0.0, rim=BLUE) -> None:
    """Enamel on steel, with a rolled rim."""
    k.add(colour, moved(lathe([(0.030, 0.0), (0.0355, 0.004), (0.0365, 0.074), (0.0350, 0.074), (0.0340, 0.004), (0, 0.004)], 28), at), moved(hw.pipe([(0.036, 0, 0.064), (0.060, 0, 0.062), (0.060, 0, 0.022), (0.036, 0, 0.018)], 0.0042, 0.014, 8), at, yaw))
    k.add(rim, moved(ring(0.0360, 0.0016, sides=32, around=7), (at[0], at[1], at[2] + 0.0745)))


def _front(k: Kit, x0, x1, y, z0, z1, handle=True, low=False) -> None:
    """The laminated front of a cupboard with a dark edge and a bar to pull."""
    k.slab(LAMINATE, x0, x1, y, y + 0.0165, z0, z1, 0.0015)
    if handle:
        z, x = (z0 + 0.045 if low else z1 - 0.045), (x0 + x1) / 2
        k.add(BRUSHED, hw.pipe([(x - 0.056, y + 0.014, z), (x - 0.056, y + 0.034, z), (x + 0.056, y + 0.034, z), (x + 0.056, y + 0.014, z)], 0.0045, 0.010, 10))


def galley() -> Piece:
    """A small kitchen with a machine for coffee."""
    k, w, d, h = Kit(), 1.50, 0.60, 0.90
    k.slab(LAMINATE, -w / 2, w / 2, 0, d - 0.0255, 0.085, h - 0.038), k.slab(BLACK, -w / 2, w / 2, 0, d - 0.08, 0, 0.085), k.add(HOLE, field(-w / 2 + 0.004, w / 2 - 0.004, 0.090, h - 0.042, d - 0.0250))
    for i in range(3):
        x = -w / 2 + w / 3 * (i + 0.5)
        _front(k, x - w / 6 + 0.002, x + w / 6 - 0.002, d - 0.0245, 0.092, 0.700, low=False), _front(k, x - w / 6 + 0.002, x + w / 6 - 0.002, d - 0.0245, 0.704, h - 0.044)
    # The counter around the sink, which is full of dishes in grey water
    top, (a, b, c, e) = real("Plastic010", "a19a86", rough=0.38), (-0.61, -0.21, 0.13, 0.45)
    for x0, x1, y0, y1 in ((-w / 2 - 0.01, a, 0, d - 0.004), (b, w / 2 + 0.01, 0, d - 0.004), (a, b, 0, c), (a, b, e, d - 0.004)):
        k.slab(top, x0, x1, y0, y1, h - 0.038, h)
    k.slab(BRUSHED, -w / 2 - 0.0105, w / 2 + 0.0105, d - 0.004, d, h - 0.038, h + 0.0008)
    for x0, x1, y0, y1 in ((a - 0.018, a + 0.004, c - 0.018, e + 0.018), (b - 0.004, b + 0.018, c - 0.018, e + 0.018), (a, b, c - 0.018, c + 0.004), (a, b, e - 0.004, e + 0.018)):
        k.slab(BRUSHED, x0, x1, y0, y1, h - 0.03, h + 0.0022, 0.001)
    k.add(paint("6f7168", rough=0.06), sheet((a, c, h - 0.022), (b, c, h - 0.022), (b, e, h - 0.022), (a, e, h - 0.022)))
    plate = [(0, 0.004), (0.070, 0.004), (0.098, 0.015), (0.100, 0.0165), (0.098, 0.018), (0.070, 0.0085), (0, 0.0085)]
    k.add(real("Plastic010", "c3c0b4", rough=0.2, coat=0.6), moved(turned(plate, 40), (-0.48, 0.27, h - 0.030), 0, 0.10, 0.05), moved(turned(plate, 40), (-0.46, 0.29, h - 0.020), 0, -0.05, 0.12))
    _mug(k, (-0.29, 0.38, h - 0.062), WHITE, 2.0), k.add(BRUSHED, hw.pipe([(-0.25, 0.20, h - 0.018), (-0.30, 0.27, h - 0.012), (-0.36, 0.35, h - 0.020)], 0.003, 0.02, 8))
    k.add(CHROME, moved(turned([(0, 0), (0.026, 0), (0.026, 0.006), (0.018, 0.012), (0.016, 0.050), (0, 0.050)], 28), (-0.41, 0.075, h)), hw.pipe([(-0.41, 0.075, h + 0.03), (-0.41, 0.075, h + 0.255), (-0.41, 0.20, h + 0.255), (-0.41, 0.205, h + 0.205)], 0.0090, 0.055, 16, 8), moved(turned([(0, 0), (0.0115, 0), (0.0115, 0.022), (0, 0.022)], 20), (-0.41, 0.205, h + 0.190)))
    for s, colour in ((1, RED), (-1, BLUE)):
        k.add(CHROME, _lay(cylinder(0.009, 0.020, (0, 0, 0.020), 14), (-0.41 + s * 0.016, 0.075, h + 0.032), "x") if s > 0 else moved(cylinder(0.009, 0.020, (0, 0, -0.020), 14), (-0.41 + s * 0.016, 0.075, h + 0.032), 0, math.pi / 2), moved(block((0.006, 0.022, 0.0045)), (-0.41 + s * 0.052, 0.080, h + 0.034), 0.3 * s))
        k.drum(colour, (-0.41 + s * 0.052, 0.080, h + 0.0388), 0.004, 0.0006, sides=12)
    # The machine for coffee
    k.slab(BLACK, 0.345, 0.655, 0.05, 0.335, h, h + 0.042, 0.012), k.slab(BLACK, 0.350, 0.650, 0.05, 0.150, h + 0.03, h + 0.33, 0.010), k.slab(RED, 0.340, 0.660, 0.05, 0.325, h + 0.292, h + 0.402, 0.014), k.slab(BLACK, 0.352, 0.648, 0.058, 0.316, h + 0.398, h + 0.415, 0.006)
    k.add(BLACK, moved(turned([(0, 0), (0.036, 0), (0.070, 0.062), (0.072, 0.070), (0, 0.070)], 36), (0.50, 0.235, h + 0.224)), moved(turned([(0, 0), (0.066, 0), (0.066, 0.005), (0, 0.005)], 32), (0.50, 0.235, h + 0.042)))
    jug = [(0.050, 0.0), (0.066, 0.008), (0.072, 0.040), (0.066, 0.080), (0.050, 0.108), (0.046, 0.128)]
    k.add(PANE._replace(red=0.80, green=0.84, blue=0.84, clear=0.85), moved(lathe(jug, 36), (0.50, 0.235, h + 0.048)))
    k.add(paint("1a0d07", rough=0.05), moved(lathe([(0.048, 0.002), (0.0635, 0.010), (0.0695, 0.040), (0.0668, 0.060), (0, 0.060)], 36), (0.50, 0.235, h + 0.048)))
    k.add(BLACK, moved(turned([(0, 0.124), (0.050, 0.124), (0.050, 0.136), (0, 0.142)], 32), (0.50, 0.235, h + 0.048)), hw.folded([(0.283, h + 0.168), (0.330, h + 0.160), (0.334, h + 0.100), (0.303, h + 0.082)], 0.489, 0.511, 0.007))
    k.have(push(LED_AMBER._replace(glow=1.3), 0.011), (0.60, 0.325, h + 0.345)), _tag(k, 0.44, h + 0.350, 0.325, 0.10, 0.020, text="AROMAT", board=BRUSHED, ink=INK), k.add(BRUSHED, _slab(0.340, 0.660, 0.3245, 0.3262, h + 0.300, h + 0.306))
    k.rod(BLACK, hw.hanging([(0.36, 0.06, h + 0.05), (0.315, 0.03, h + 0.010), (0.29, 0.012, h + 0.10), (0.29, 0.02, h + 0.24)], 6), 0.0035, 7), k.slab(WHITE, 0.25, 0.33, 0, 0.010, h + 0.20, h + 0.28, 0.003), k.slab(BLACK, 0.272, 0.308, 0.010, 0.032, h + 0.225, h + 0.256, 0.006)
    # Cupboards, with a lamp and a shelf below them
    k.slab(LAMINATE, -w / 2, w / 2, 0, 0.300, 1.56, 2.10), k.add(HOLE, field(-w / 2 + 0.003, w / 2 - 0.003, 1.563, 2.097, 0.3004))
    for i in range(3):
        x = -w / 2 + w / 3 * (i + 0.5)
        _front(k, x - w / 6 + 0.002, x + w / 6 - 0.002, 0.3010, 1.564, 2.096, low=True)
    k.slab(BRUSHED, -w / 2, w / 2, 0, 0.0025, h, 1.56), k.slab(BOARD, -0.70, 0.14, 0.0025, 0.130, 1.424, 1.438, 0.002)
    k.add(BRUSHED, *(hw.folded([(0.0035, 1.36), (0.0035, 1.4225), (0.115, 1.4225)], x - 0.011, x + 0.011, 0.002) for x in (-0.64, 0.08))), k.rod(BRUSHED, [(-0.70, 0.126, 1.466), (0.14, 0.126, 1.466)], 0.0025, 8), k.add(BRUSHED, *(tube([(x, 0.126, 1.43), (x, 0.126, 1.466)], 0.0022, 7) for x in (-0.695, -0.28, 0.135)))
    for i, (x, colour, rim, yaw) in enumerate(((-0.62, WHITE, BLUE, 1.2), (-0.51, ORANGE, BLACK, 0.5), (-0.40, BLUE, BLACK, 2.2), (-0.29, WHITE, RED, 0.9))):
        _mug(k, (x, 0.066, 1.438), colour, yaw, rim)
    k.have(scan("russian_food_cans_01", (None, None, 0.112), only="russian_food_cans_01_salt_box"), (-0.185, 0.030, 1.438), 0.2), k.have(scan("long_life_food", (None, None, 0.108), only="long_life_food_beans"), (-0.105, 0.028, 1.438), 0.4), k.have(scan("long_life_food", (None, None, 0.100), only="long_life_food_tomatoes"), (-0.005, 0.022, 1.438), -0.3)
    k.have(scan("russian_food_cans_01", (0.075, None, None), only="russian_food_cans_01_can_fish"), (0.090, 0.028, 1.438), 0.2), k.have(scan("russian_food_cans_01", (0.075, None, None), only="russian_food_cans_01_can_fish"), (0.088, 0.030, 1.464), -0.25)
    k.slab(WHITE, -0.56, 0.56, 0.205, 0.268, 1.546, 1.560, 0.002), k.add(LAMP_WARM, _lay(cylinder(0.0080, 0.505, sides=16), (0, 0.236, 1.537), "x")), k.add(BEIGE, *(_slab(x - 0.012, x + 0.012, 0.222, 0.250, 1.525, 1.548, 0.002) for x in (-0.518, 0.518)))
    k.have([_cloth([[(x, y + 0.004 * math.sin(41 * x) * (0.75 - z) / 0.3, z) for x in np.linspace(0.44, 0.66, 16)] for y, z in ((0.594, 0.60), (0.596, 0.70), (0.599, 0.80), (0.606, 0.838), (0.613, 0.842), (0.619, 0.836), (0.621, 0.80), (0.622, 0.70), (0.623, 0.565), (0.624, 0.50))], real("gingham_check", "8f9a93", rough=1.0, wide=0.5), (0, 1, 0))])
    k.glow((0.0, 0.34, 1.48), 0.05, WARM_LIGHT, 14000)
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    k.solid(0.33, 0.67, 0.04, 0.35, h, h + 0.42)
    k.solid(-0.44, -0.38, 0.05, 0.22, h, h + 0.28)
    k.solid(-w / 2, w / 2, 0, 0.32, 1.42, 2.10)
    k.spot(0.06, d - 0.17, h, "tiny")
    k.spot(-0.10, d - 0.15, h, "tiny")
    return k.piece("galley", w, d, cut=1.4)


def mess_table() -> Piece:
    """A table for four with stools at its ends, cards and a lamp on it."""
    k, w, d, h = Kit(), 1.30, 0.80, 0.75
    k.slab(real("Plastic010", "8e9490", rough=0.36), -w / 2 + 0.004, w / 2 - 0.004, 0.004, d - 0.004, h - 0.028, h, 0.0)
    k.add(BRUSHED, joinery.loft([[(x, y + d / 2, z) for x, y in _rounded([(w / 2 - e, d / 2 - e), (-w / 2 + e, d / 2 - e), (-w / 2 + e, -d / 2 + e), (w / 2 - e, -d / 2 + e)], 0.035)] for e, z in ((0.002, h - 0.032), (0.0, h - 0.030), (0.0, h - 0.002), (0.002, h + 0.0004), (0.005, h + 0.0004))]))
    k.slab(GUN, -w / 2 + 0.10, w / 2 - 0.10, d / 2 - 0.020, d / 2 + 0.020, h - 0.062, h - 0.028)
    for x in (-0.42, 0.42):
        k.slab(GUN, x - 0.030, x + 0.030, 0.10, d - 0.10, 0.006, 0.030, 0.004), k.slab(GUN, x - 0.024, x + 0.024, d / 2 - 0.038, d / 2 + 0.038, 0.030, h - 0.028), k.slab(GUN, x - 0.030, x + 0.030, 0.12, d - 0.12, h - 0.044, h - 0.028)
        k.add(RUBBER, *(cylinder(0.021, 0.004, (x, y, 0.004), 18) for y in (0.13, d - 0.13))), k.bolts([(x, y, 0.030) for y in (d / 2 - 0.09, d / 2 + 0.09)], (0, 0, 1), 0.008)
        k.solid(x - 0.03, x + 0.03, 0.10, d - 0.10, 0, 0.03)
        k.solid(x - 0.025, x + 0.025, d / 2 - 0.04, d / 2 + 0.04, 0, h - 0.04)
    k.solid(-w / 2, w / 2, 0, d, h - 0.045, h)
    for x in (-0.92, 0.92):
        seat = [(0.0, 0.0), (0.150, 0.0), (0.166, 0.006), (0.170, 0.020), (0.166, 0.034), (0.150, 0.042), (0.10, 0.045), (0.0, 0.044)]
        k.add(SEAT, moved(turned(seat, 44), (x, 0.40, 0.426))), k.add(SEAT, moved(ring(0.1545, 0.0024, sides=44, around=7), (x, 0.40, 0.467))), k.add(BRUSHED, moved(turned([(0.0, -0.006), (0.158, -0.006), (0.160, 0.0), (0.160, 0.007), (0.0, 0.007)], 44), (x, 0.40, 0.424)))
        k.drum(CHROME, (x, 0.40, 0.315), 0.0140, 0.105, sides=24), k.drum(GUN, (x, 0.40, 0.135), 0.0240, 0.125, sides=24), k.drum(GUN, (x, 0.40, 0.255), 0.0285, 0.010, sides=24), k.add(GUN, moved(turned([(0, 0), (0.150, 0), (0.150, 0.005), (0.142, 0.010), (0.034, 0.018), (0.026, 0.030), (0, 0.030)], 40), (x, 0.40, 0)))
        k.rod(CHROME, [(x + 0.02, 0.40, 0.255), (x + 0.060, 0.40, 0.262)], 0.004, 8), k.add(BLACK, ellipsoid((0.009, 0.009, 0.009), (x + 0.064, 0.40, 0.263), 8, 12)), k.bolts([(x + 0.118 * math.cos(a), 0.40 + 0.118 * math.sin(a), 0.0105) for a in np.arange(4) * math.pi / 2 + 0.7], (0, 0, 1), 0.007)
        k.solid(x - 0.14, x + 0.14, 0.26, 0.54, 0, 0.47)
    # A game that nobody has finished
    rng, face, back = np.random.default_rng(4), paint("c8c6ba", rough=0.35), paint("27405e", rough=0.35)
    for i in range(12):
        at, yaw, up = (rng.uniform(-0.16, 0.20), rng.uniform(0.15, 0.33), h + 0.0009 + 0.0007 * i) if i < 9 else (0.155 + 0.0006 * i, 0.235, h + 0.0011 + 0.004 * (i - 8)), rng.uniform(0, 3) if i < 9 else 0.25, i % 3 > 0 and i < 9
        k.add(face, moved(prism(_rounded([(0.0285, 0.0435), (-0.0285, 0.0435), (-0.0285, -0.0435), (0.0285, -0.0435)], 0.0035), -0.00025 if i < 9 else -0.0020, 0.00025 if i < 9 else 0.0020), at, yaw))
        lies = lambda x0, x1, y0, y1: sheet((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0))  # noqa: E731
        z = at[2] + (0.0005 if i < 9 else 0.0023)
        if up:
            pip = prism([(0.0045 * math.cos(t) * (1.0 + 0.2 * math.cos(2 * t)), 0.0055 * math.sin(t)) for t in np.arange(10) * math.tau / 10], 0, 0.00005)
            k.add(RED if i % 2 else INK, *(moved(moved(pip, (px, py, 0)), (at[0], at[1], z), yaw) for px, py in [(p, q) for p in (-0.011, 0.011) for q in (-0.026, -0.009, 0.009, 0.026)][: 2 + 2 * (i % 4)] + [(-0.023, 0.036), (0.023, -0.036)]))
        else:
            k.add(back, moved(lies(-0.0245, 0.0245, -0.0395, 0.0395), (at[0], at[1], z), yaw)), k.add(face, *(moved(lies(-0.022, 0.022, q - 0.0006, q + 0.0006), (at[0], at[1], z + 0.0002), yaw) for q in (-0.036, -0.018, 0.0, 0.018, 0.036)))
    # The lamp
    foot = (-0.50, 0.13, h)
    k.add(GUN, moved(turned([(0, 0), (0.060, 0), (0.060, 0.006), (0.052, 0.014), (0.016, 0.020), (0.011, 0.034), (0, 0.034)], 36), foot)), k.have(toggle(True, 1.4), (foot[0] + 0.025, foot[1] + 0.030, h + 0.016), roll=math.pi / 2)
    neck = hw.finer(hw.bent([(-0.50, 0.13, h + 0.03), (-0.505, 0.125, h + 0.23), (-0.480, 0.150, h + 0.345), (-0.440, 0.190, h + 0.335)], 0.09, 8), 0.0032)
    k.add(BRUSHED, tube(neck, 0.0055 + 0.0009 * np.cos(math.pi * np.arange(len(neck))), 10))
    shade = [(0.072, 0.0), (0.0725, 0.003), (0.060, 0.030), (0.036, 0.058), (0.022, 0.066), (0.020, 0.082), (0.0, 0.084)]
    way = dict(at=(-0.422, 0.208, h + 0.243), lean=-0.28, roll=0.28)
    k.have([Part(lathe(shade, 40), ORANGE), Part(ring(0.0722, 0.0018, sides=40, around=7), ORANGE), Part(lathe([(r - 0.0018, z - 0.001) for r, z in shade[1:5]][::-1], 40), WHITE), Part(moved(lathe([(0, -0.030), (0.015, -0.027), (0.0235, -0.015), (0.0245, -0.004), (0.019, 0.010), (0.013, 0.022)], 24), (0, 0, 0.034)), LAMP_WARM), Part(cylinder(0.0135, 0.008, (0, 0, 0.060), 18), BRASS)], **way)
    k.rod(BLACK, hw.hanging([(-0.545, 0.105, h + 0.006), (-0.590, 0.060, h + 0.003), (-0.610, 0.010, h + 0.002), (-0.612, -0.004, h - 0.03), (-0.605, 0.0, 0.40)], 6), 0.0026, 6)
    k.solid(-0.56, -0.34, 0.07, 0.29, h, h + 0.37)
    k.glow((-0.42, 0.24, h + 0.22), 0.035, WARM_LIGHT, 14000)
    k.spot(-0.05, d - 0.17, h, "small")
    k.spot(0.40, d - 0.17, h, "tiny")
    return k.piece("mess table", w, d)


SOIL = real("dirt", "2c221b", rough=1.0, wide=0.6)


def grow_shelf() -> Piece:
    """Herbs under a violet lamp, the only garden for a thousand miles."""
    k, w, d, h = Kit(), 1.10, 0.44, 0.78
    for x, s in ((-w / 2, 1), (w / 2, -1)):  # angle iron with holes
        for y, t in ((0.0, 1), (d - 0.004, -1)):
            top = 1.46 if t > 0 else h - 0.004
            k.slab(ZINC, *sorted((x, x + s * 0.036)), *sorted((y, y + t * 0.002)), 0, top), k.slab(ZINC, *sorted((x, x + s * 0.002)), *sorted((y, y + t * 0.036)), 0, top)
            k.add(HOLE, *(field(x + s * 0.020 - 0.0035, x + s * 0.020 + 0.0035, z, z + 0.014, y + (0.0024 if t > 0 else 0.0004)) for z in np.arange(0.05, top - 0.03, 0.05)))
        k.solid(-w / 2 if s > 0 else w / 2 - 0.04, -w / 2 + 0.04 if s > 0 else w / 2, 0, 0.05, h, 1.46)
    for z in (0.100, h - 0.030):
        k.slab(WHITE, -w / 2 + 0.003, w / 2 - 0.003, 0.003, d - 0.003, z + 0.0275, z + 0.030), k.slab(WHITE, -w / 2 + 0.003, w / 2 - 0.003, d - 0.0045, d, z, z + 0.030), k.slab(WHITE, -w / 2 + 0.003, w / 2 - 0.003, 0.003, 0.0045, z, z + 0.030)
        k.bolts([(x, d, z + 0.015) for x in (-w / 2 + 0.02, w / 2 - 0.02)], radius=0.006)
    k.add(WHITE, hw.folded([(0.010, 1.405), (0.018, 1.440), (0.040, 1.456), (0.090, 1.456), (0.112, 1.440), (0.120, 1.405)], -w / 2 + 0.004, w / 2 - 0.004, 0.0014)), k.slab(WHITE, -w / 2 + 0.05, w / 2 - 0.05, 0.045, 0.085, 1.432, 1.456)
    for y in (0.042, 0.088):
        k.add(paint("d47bf0", glow=4.0), _lay(cylinder(0.0125, w / 2 - 0.075, sides=18), (0, y, 1.413), "x")), k.add(BRUSHED, *(_lay(cylinder(0.0128, 0.010, sides=18), (s * (w / 2 - 0.066), y, 1.413), "x") for s in (1, -1)))
        k.add(BEIGE, *(_slab(*sorted((s * (w / 2 - 0.056), s * (w / 2 - 0.042))), y - 0.010, y + 0.010, 1.398, 1.450) for s in (1, -1)))
    rng = np.random.default_rng(8)
    kinds = (("calathea_orbifolia_01", "calathea_orbifolia_01_e", 0.13, 0.105), ("calathea_orbifolia_01", "calathea_orbifolia_01_d", 0.13, 0.095), ("anthurium_botany_01", "anthurium_botany_05_e", 0.15, 0.090))
    for i, (x0, x1, z, y1) in enumerate(((-0.50, -0.17, h, 0.24), (0.17, 0.50, h, 0.24), (-0.50, 0.0, 0.13, 0.40), (0.05, 0.50, 0.13, 0.40))):
        box = PEBBLE if z > 0.5 else GREY
        for a, b, c, e in ((x0, x1, 0.050, 0.053), (x0, x1, y1 - 0.003, y1), (x0, x0 + 0.003, 0.053, y1 - 0.003), (x1 - 0.003, x1, 0.053, y1 - 0.003)):
            k.slab(box, a, b, c, e, z, z + 0.100)
        for a, b, c, e in ((x0 - 0.004, x1 + 0.004, 0.046, 0.054), (x0 - 0.004, x1 + 0.004, y1 - 0.004, y1 + 0.004), (x0 - 0.004, x0 + 0.004, 0.05, y1), (x1 - 0.004, x1 + 0.004, 0.05, y1)):
            k.slab(box, a, b, c, e, z + 0.094, z + 0.100, 0.001)
        gx, gy = np.meshgrid(np.linspace(x0 + 0.003, x1 - 0.003, 26), np.linspace(0.053, y1 - 0.003, 14))
        p = np.column_stack([gx.ravel(), gy.ravel(), np.full(gx.size, z + 0.084)])
        p[:, 2] += 0.006 * humps(p, 0.05, i)
        k.have([_cloth(p.reshape(*gx.shape, 3), SOIL, (0, 0, 1))])
        k.slab(IVORY, x0 + 0.10, x0 + 0.16, y1 - 0.002, y1 + 0.0008, z + 0.035, z + 0.065), k.add(INK, writing(x0 + 0.105, x0 + 0.155, z + 0.045, 0.011, i, 1.0, y1 + 0.0012))
        if z > 0.5:
            for x in np.arange(x0 + 0.045, x1 - 0.02, 0.060):
                name, part, wide, high = kinds[(i + rng.integers(3)) % 3]
                k.have(scan(name, (None, None, high * rng.uniform(0.85, 1.0)), only=part, back=False, turn=float(rng.integers(12) * 30)), (x, 0.145 + rng.uniform(-0.02, 0.02), z + 0.078), rng.uniform(0, 6), cell=0.006)
        else:
            for x, part, high in ((x0 + 0.13, "calathea_orbifolia_01_b" if i == 2 else "calathea_orbifolia_01_c", 0.29), (x1 - 0.12, "calathea_orbifolia_01_c" if i == 2 else "calathea_orbifolia_01_e", 0.24)):
                k.have(scan("calathea_orbifolia_01", (0.30, 0.30, high), only=part, back=False), (x, 0.225, z + 0.074), rng.uniform(0, 6), cell=0.008)
        k.rod(BLACK, [(x0 + 0.01, 0.075, z + 0.096), (x1 - 0.01, 0.075, z + 0.096)], 0.0035, 7)
    k.rod(BLACK, hw.hanging([(-0.49, 0.075, h + 0.096), (-0.528, 0.045, h + 0.06), (-0.532, 0.040, 0.60), (-0.528, 0.05, 0.28), (-0.49, 0.075, 0.226)], 6), 0.0035, 7)
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    for x in (-0.335, 0.335):
        k.solid(x - 0.17, x + 0.17, 0.05, 0.25, h, h + 0.16)
    k.solid(-w / 2, w / 2, 0, 0.13, 1.39, 1.46)
    k.glow((0, 0.20, 1.30), 0.05, (0.85, 0.35, 1.0), 26000)
    k.spot(0, d - 0.16, h, "small")
    return k.piece("grow shelf", w, d, cut=1.6)


# ---------------------------------------------------------------- power, servers and radio


SOOT, LAGGING = real("Metal038", "4b443f", rough=0.5, metal=0.6), real("Metal009", "8f9293", rough=0.48, metal=0.5)
OLIVE, HAMMER, SPRAYED = enamel("4a554b"), enamel("5f6a62", 0.42), sprayed("a07a30", 0.40)


def _fan(k: Kit, at, r, blades=6, rings=9, colour=GUN, deep=0.035) -> None:
    """A fan that blows along y, behind rings of wire. `at` is the middle of its hole."""
    x, y, z = at
    k.add(HOLE, disc(r, (x, y + 0.0006, z), 40))
    for a in np.arange(blades) * math.tau / blades:
        grid = [[(x + q * r * math.cos(b), y + deep * (0.55 + (0.5 - t) * (1.25 - 0.75 * q)), z + q * r * math.sin(b)) for t, b in ((t, a + 0.55 * q**1.4 + t * (0.75 - 0.18 * q)) for t in (0.0, 0.33, 0.67, 1.0))] for q in (0.22, 0.42, 0.62, 0.80, 0.95)]
        k.add(colour, hw.sheet(grid, 0.0016))
    k.add(BLACK, _lay(turned([(0, 0), (0.27 * r, 0), (0.27 * r, 0.8 * deep), (0.22 * r, 0.95 * deep), (0, 0.98 * deep)], 28), (x, y, z)))
    out = y + deep + 0.004
    k.add(ZINC, *(moved(ring(q, 0.0018, sides=44, around=6), (x, out + 0.004 * (1 - q / r), z), roll=math.pi / 2) for q in np.linspace(0.16 * r, r, rings)))
    for a in np.arange(4) * math.pi / 2 + math.pi / 4:
        c, s = math.cos(a), math.sin(a)
        k.rod(ZINC, [(x + 1.07 * r * c, y + 0.003, z + 1.07 * r * s), (x + 1.05 * r * c, out - 0.002, z + 1.05 * r * s), (x + 0.16 * r * c, out + 0.002, z + 0.16 * r * s)], 0.0024, 7), k.bolts([(x + 1.09 * r * c, y + 0.001, z + 1.09 * r * s)], radius=0.007)


def _lagged(k: Kit, x, y, z0, z1, r) -> None:
    """An upright pipe in tin, with a band around each end of it."""
    k.add(LAGGING, moved(lathe([(r - 0.008, z1), (r, z1 - 0.004), (r, z0 + 0.004), (r - 0.008, z0)][::-1], 32), (x, y, 0)))
    k.add(ZINC, *(moved(turned([(r - 0.001, -0.008), (r + 0.0014, -0.008), (r + 0.0014, 0.008), (r - 0.001, 0.008)], 32), (x, y, z)) for z in (z0 + 0.05, (z0 + z1) / 2, z1 - 0.05)))


def generator(number="1") -> Piece:
    """A diesel in its housing of sheet metal, with a radiator at one end and the silencer on its roof."""
    k, w, d, y = Kit(), 2.30, 1.05, 1.00
    k.slab(GUN, -w / 2 + 0.015, w / 2 - 0.015, 0.035, d - 0.024, 0.010, 0.150), k.slab(GUN, -w / 2, w / 2, 0.02, d, 0, 0.011), k.slab(GUN, -w / 2, w / 2, 0.02, d, 0.149, 0.160)
    k.slab(GUN, -w / 2, -w / 2 + 0.010, 0.02, d, 0.010, 0.150), k.slab(GUN, w / 2 - 0.010, w / 2, 0.02, d, 0.010, 0.150)
    for x in (-0.62, -0.32, 0.32, 0.62):
        k.slab(GUN, x - 0.005, x + 0.005, d - 0.024, d - 0.002, 0.010, 0.150)
    k.add(HOLE, field(-0.60, -0.34, 0.030, 0.130, d - 0.0236), field(0.34, 0.60, 0.030, 0.130, d - 0.0236)), k.bolts([(x, d - 0.030, 0.160) for x in (-1.06, -0.40, 0.40, 1.08)], (0, 0, 1), 0.011)
    k.solid(-w / 2, w / 2, 0.02, d, 0, 0.16)
    k.slab(IRON, -1.086, 0.612, 0.075, y - 0.019, 0.16, 1.305), k.slab(YELLOW, -1.10, 0.62, 0.06, y, 1.300, 1.332, 0.010)
    for x0, x1 in ((-1.10, -1.076), (0.596, 0.62)):
        k.slab(YELLOW, x0, x1, 0.06, 0.085, 0.16, 1.302), k.slab(YELLOW, x0, x1, y - 0.026, y, 0.16, 1.302)
    k.slab(YELLOW, -1.077, 0.597, y - 0.020, y - 0.001, 0.16, 0.186), k.slab(YELLOW, -1.077, 0.597, y - 0.020, y - 0.001, 1.276, 1.302)
    face = y - 0.002
    _hatch(k, SPRAYED, -1.070, -0.392, 0.192, 1.270, y - 0.018, 1, 0.016), _hatch(k, SPRAYED, -0.380, 0.050, 0.192, 1.270, y - 0.018, -1, 0.016), k.slab(SPRAYED, 0.062, 0.590, y - 0.018, face, 0.192, 1.270, 0.003)
    for x0, x1 in ((-0.955, -0.740), (-0.700, -0.485)):
        _louvres(k, SPRAYED, x0, x1, np.arange(0.31, 0.86, 0.050), face, 0.026, 0.015)
    k.screws([(x, face, z) for x in (0.078, 0.574) for z in (0.21, 0.57, 0.90, 1.252)], radius=0.0055)
    k.add(BLACK, letters(f"GEN {number}", 0.024, (-0.70, face + 0.0008, 1.10)))
    k.slab(BRUSHED, -0.255, -0.075, face, face + 0.0012, 0.985, 1.085), k.add(INK, *(writing(-0.245, -0.085, z, 0.0075, int(number) + i, q, face + 0.0016) for i, (z, q) in enumerate(((1.066, 0.6), (1.048, 1.0), (1.032, 0.9), (1.016, 1.0), (1.000, 0.5)))))
    _tag(k, -0.165, 0.62, face, 0.150, 0.034, text="DIESEL"), _note(k, 0.325, 0.36, face + 0.0006, 0.20, 0.13, 3 + int(number))
    # What it says about itself
    k.slab(GUN, 0.096, 0.564, face, y + 0.010, 0.616, 1.229, 0.004), k.slab(PEBBLE_DARK, 0.106, 0.554, y + 0.009, y + 0.0112, 0.626, 1.219)
    f = y + 0.0112
    k.screws([(x, f, z) for x in (0.115, 0.545) for z in (0.636, 1.209)], radius=0.004)
    for x, turn in ((0.158, 0.4), (0.246, -0.7)):
        k.have(dial(0.034, turn + 0.2 * int(number)), (x, f, 1.150)), _tag(k, x, 1.098, f, 0.060, 0.012, round(100 * x))
    k.slab(BLACK, 0.298, 0.542, f, f + 0.008, 1.058, 1.202, 0.003), k.add(SCREEN._replace(glow=0.8), field(0.312, 0.528, 1.074, 1.186, f + 0.0084))
    dark = paint("123322", rough=0.6)
    k.add(dark, *(field(0.345 + 0.044 * i, 0.369 + 0.044 * i, 1.084, 1.084 + q, f + 0.0088) for i, q in enumerate((0.046, 0.062, 0.031, 0.055))), writing(0.32, 0.52, 1.168, 0.011, 4, 0.8, f + 0.0088), field(0.322, 0.518, 1.080, 1.0815, f + 0.0088))
    for i, x in enumerate(np.linspace(0.135, 0.525, 8)):
        k.have(pilot((LED_GREEN, LED_GREEN, LED_AMBER, LED_RED)[i % 4], 0.0068, i % 3 != 2), (x, f, 1.020)), _tag(k, x, 0.999, f, 0.036, 0.009, i)
    for i, x in enumerate((0.150, 0.222, 0.294)):
        k.have(toggle(i != 1, 1.6), (x, f, 0.925)), _tag(k, x, 0.958, f, 0.050, 0.011, i + 20)
    k.have(knob(0.024, 0.6), (0.400, f, 0.920)), _tag(k, 0.400, 0.968, f, 0.080, 0.012, 31), k.have(knob(0.016, -0.4), (0.495, f, 0.920)), _tag(k, 0.495, 0.968, f, 0.060, 0.012, 32)
    for x, colour, words in ((0.160, GREEN, "START"), (0.262, YELLOW, "TEST")):
        k.have(push(colour, 0.020), (x, f, 0.790)), _tag(k, x, 0.835, f, 0.072, 0.017, text=words)
    k.slab(YELLOW, 0.372, 0.512, f, f + 0.0015, 0.705, 0.862), k.have(push(RED, 0.026, True), (0.442, f + 0.0015, 0.772)), k.add(INK, letters("STOP", 0.0042, (0.442, f + 0.002, 0.838)))
    # The radiator and its fan
    k.slab(GUN, 0.630, 1.092, 0.130, 0.944, 0.16, 1.252), k.slab(GUN, 0.622, 1.10, 0.120, 0.950, 1.240, 1.262, 0.006)
    for x0, x1, z0, z1 in ((0.624, 0.652, 0.16, 1.24), (1.070, 1.098, 0.16, 1.24), (0.652, 1.070, 0.16, 0.20), (0.652, 1.070, 1.20, 1.24)):
        k.slab(GUN, x0, x1, 0.944, 0.956, z0, z1)
    k.add(GUN, _lay(turned([(0.196, 0.0), (0.206, 0.0), (0.206, 0.030), (0.196, 0.030)], 44), (0.861, 0.944, 0.70))), _fan(k, (0.861, 0.944, 0.70), 0.192, 7, 10, BRUSHED, 0.034)
    _louvres(k, GUN, 0.700, 1.022, (0.30, 0.345, 0.39, 1.01, 1.055, 1.10), 0.9445, 0.022, 0.012)
    k.add(HOLE, moved(field(-0.36, 0.36, 0.24, 1.18, 0.0004), (1.092, 0.535, 0), -math.pi / 2)), k.add(GUN, *(moved(hw.folded([(0.0, z + 0.017), (0.008, z - 0.013)], -0.365, 0.365, 0.0014), (1.092, 0.535, 0), -math.pi / 2) for z in np.arange(0.26, 1.17, 0.036)))
    k.add(IRON, moved(turned([(0, 0), (0.030, 0), (0.030, 0.012), (0.036, 0.012), (0.036, 0.022), (0.012, 0.028), (0, 0.028)], 26), (0.86, 0.34, 1.262)))
    k.solid(-w / 2 + 0.05, 1.10, 0.06, d - 0.05, 0.16, 1.32)
    side = Kit()  # the end where the generator itself is
    side.slab(YELLOW, -0.435, 0.435, -0.012, 0.0, 0.19, 1.272, 0.002), _louvres(side, YELLOW, -0.30, 0.30, np.arange(0.32, 0.90, 0.055), 0.0, 0.028, 0.012), side.screws([(x, 0.0, z) for x in (-0.415, 0.415) for z in (0.21, 0.73, 1.25)], radius=0.0055)
    k.have([Part(*part) for part in side.parts], (-1.090, 0.53, 0), math.pi / 2)
    # The silencer
    along = lambda line, sides=36: moved(turned(line, sides), (-0.55, 0.52, 1.480), 0, math.pi / 2)  # noqa: E731
    k.add(SOOT, along([(0, -0.355), (0.085, -0.352), (0.122, -0.330), (0.128, -0.310), (0.128, 0.310), (0.122, 0.330), (0.085, 0.352), (0, 0.355)]))
    k.add(RUST, along([(0.126, -0.306), (0.1300, -0.306), (0.1300, -0.294), (0.126, -0.294)]), along([(0.126, 0.294), (0.1300, 0.294), (0.1300, 0.306), (0.126, 0.306)]))
    for x in (-0.76, -0.34):
        k.add(ZINC, moved(turned([(0.127, -0.016), (0.1305, -0.016), (0.1305, 0.016), (0.127, 0.016)], 36), (x, 0.52, 1.480), 0, math.pi / 2)), k.slab(GUN, x - 0.022, x + 0.022, 0.405, 0.635, 1.332, 1.347), k.slab(GUN, x - 0.004, x + 0.004, 0.44, 0.60, 1.345, 1.375), k.bolts([(x, p, 1.347) for p in (0.422, 0.618)], (0, 0, 1), 0.007)
    k.add(SOOT, tube([(-0.85, 0.52, 1.335), (-0.85, 0.52, 1.40)], 0.046, 24), moved(turned([(0, 0), (0.078, 0), (0.078, 0.010), (0, 0.010)], 28), (-0.85, 0.52, 1.332))), k.bolts([(-0.85 + 0.064 * c, 0.52 + 0.064 * s, 1.342) for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1))], (0, 0, 1), 0.007)
    k.add(SOOT, hw.pipe([(-0.20, 0.52, 1.480), (-0.02, 0.50, 1.480), (-0.02, 0.50, 2.60)], 0.058, 0.13, 28, 9)), _lagged(k, -0.02, 0.50, 1.74, 2.16, 0.069), _lagged(k, -0.02, 0.50, 2.165, 2.565, 0.069)
    k.add(ZINC, moved(turned([(0.060, 2.583), (0.125, 2.583), (0.125, 2.600), (0.060, 2.600)], 32), (-0.02, 0.50, 0)))
    k.solid(-0.92, 0.05, 0.38, 0.66, 1.32, 1.62)
    k.glow((0.42, d + 0.16, 1.13), 0.04, GREEN_LIGHT, 7000)
    return k.piece("generator", w, d, cut=1.45)


def switchgear(count=3, seed=0) -> Piece:
    """Cabinets with meters, lamps and levers, whose cables go up through the ceiling."""
    k, one, d, h = Kit(), 0.70, 0.46, 1.98
    w, y, rng = one * count, d - 0.002, np.random.default_rng(seed)
    k.slab(BLACK, -w / 2 + 0.01, w / 2 - 0.01, 0.01, d - 0.035, 0, 0.10)
    for i in range(count):
        x = -w / 2 + one * (i + 0.5)
        k.slab(PEBBLE_DARK, x - one / 2 + 0.0008, x + one / 2 - 0.0008, 0, d - 0.021, 0.10, h - 0.016), k.slab(PEBBLE_DARK, x - one / 2 + 0.0008, x + one / 2 - 0.0008, 0, d - 0.004, h - 0.018, h, 0.003)
        _hatch(k, PEBBLE, x - 0.336, x + 0.336, 1.238, h - 0.026, d - 0.020, 1, 0.018, False), _hatch(k, PEBBLE, x - 0.336, x + 0.336, 0.112, 1.226, d - 0.020, 1, 0.018)
        _tag(k, x, 1.908, y, 0.20, 0.036, text=("MAINS", "FEED A", "FEED B", "PUMPS", "HEAT")[(i + seed) % 5])
        for dx in ((-0.20, 0.0, 0.20) if i % 2 else (-0.13, 0.13)):
            k.have(meter(0.118 if i % 2 else 0.144, float(rng.uniform(-0.55, 0.55))), (x + dx, y, 1.795)), _tag(k, x + dx, 1.706, y, 0.070, 0.013, seed + i)
        for z in (1.640, 1.555):
            for j, dx in enumerate(np.linspace(-0.22, 0.22, 6)):
                k.have(pilot((LED_GREEN, LED_AMBER, LED_RED, LED_GREEN)[int(rng.integers(4))], 0.0105, bool(rng.random() < 0.55)), (x + dx, y, z)), _tag(k, x + dx, z - 0.034, y, 0.052, 0.012, seed + 9 * i + j)
        for j, dx in enumerate((-0.18, 0.0, 0.18)):
            k.have(knob(0.024, float(rng.choice((-0.8, 0.0, 0.8)))), (x + dx, y, 1.420)), _tag(k, x + dx, 1.476, y, 0.090, 0.014, seed + 5 * i + j)
        for colour, dx in ((RED, -0.18), (GREEN, 0.0), (BLUE, 0.18)):  # which of them feeds what
            k.add(colour, field(x + dx - 0.0035, x + dx + 0.0035, 1.300, 1.378, y + 0.0005)), k.add(INK, field(x + dx - 0.013, x + dx + 0.013, 1.330, 1.343, y + 0.0008))
        k.add(INK, field(x - 0.25, x + 0.25, 1.293, 1.300, y + 0.0005)), k.screws([(x + p, y, z) for p in (-0.322, 0.322) for z in (1.254, 1.938)], radius=0.005)
        if i % 2:
            k.slab(GUN, x - 0.215, x + 0.255, y, y + 0.0035, 0.850, 1.160, 0.003)
            for j in range(4):
                at = x - 0.155 + 0.115 * j
                k.slab(BLACK, at - 0.045, at + 0.045, y + 0.003, y + 0.015, 0.900, 1.125, 0.003), k.slab(IRON, at - 0.020, at + 0.020, y + 0.015, y + 0.0165, 0.975, 1.065)
                up = rng.random() < 0.7
                k.slab(RED if j == 2 else CHALK, at - 0.011, at + 0.011, y + 0.015, y + 0.030, 1.018 if up else 0.985, 1.052 if up else 1.019, 0.003), _tag(k, at, 0.880, y + 0.0035, 0.074, 0.016, seed + j), k.add(CHALK, writing(at - 0.034, at + 0.034, 1.095, 0.009, j, 1.0, y + 0.0154))
        else:
            tri = np.array([(0.15 * math.sin(a), 0.15 * math.cos(a)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)])
            k.add(BLACK, flat(_rounded(1.08 * tri, 0.014) + (x + 0.03, 0.955), y + 0.0006)), k.add(YELLOW, flat(_rounded(0.90 * tri, 0.009) + (x + 0.03, 0.955), y + 0.0010)), _flash(k, x + 0.03, 0.950, y + 0.0014, 0.95)
            _note(k, x + 0.03, 0.690, y + 0.0006, 0.17, 0.11, seed + i, YELLOW if seed % 2 else SHEET)
        _louvres(k, PEBBLE, x - 0.20, x + 0.20, (0.205, 0.250, 0.295, 0.340, 0.385), y, 0.024, 0.013)
    for i, x in enumerate(np.linspace(-w / 2 + 0.2, w / 2 - 0.2, 2 * count)):
        k.slab(GUN, x - 0.070, x + 0.070, 0.13, 0.27, h, h + 0.008), k.add(BLACK, *(moved(turned([(0, 0), (0.019, 0), (0.019, 0.012), (0.014, 0.024), (0, 0.024)], 14), (x + p, q, h + 0.008)) for p in (-0.040, 0.0, 0.040) for q in (0.175, 0.225)))
        for j, (p, q) in enumerate(((-0.040, 0.175), (0.0, 0.175), (0.040, 0.175), (-0.040, 0.225), (0.0, 0.225), (0.040, 0.225))):
            k.rod((RUBBER, RUBBER, PEBBLE_DARK, RUBBER, ORANGE if i % 3 == 0 else RUBBER, RUBBER)[j], hw.hanging([(x + p, q, h + 0.01), (x + 0.85 * p, q, h + 0.16), (x + 0.42 * p, 0.085 + 0.6 * (q - 0.175), h + 0.36), (x + 0.42 * p, 0.070 + 0.6 * (q - 0.175), 2.60)], 4), 0.0105, 8)
        k.slab(ZINC, x - 0.036, x + 0.036, 0.050, 0.118, 2.452, 2.464, 0.002)
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    return k.piece("switchgear", w, d, cut=2.0)


def cable_drum(colour=ORANGE, r=0.52) -> Piece:
    """A big reel of cable that stands on its rim: two layers of planks at each end, held by long bolts."""
    k, x, y = Kit(), 0.30, r
    rows = np.linspace(-r, r, max(6, round(2 * r / 0.13)) + 1)
    upright_ = lambda mesh, at, s: moved(mesh, (at, y, r), 0, s * math.pi / 2)  # noqa: E731
    for s in (1, -1):
        for layer, (at, turn) in enumerate(((s * (x - 0.020), math.pi / 2), (s * (x + 0.002), 0.0))):
            for a, b in zip(rows, rows[1:]):
                t = np.linspace(a + 0.0015, b - 0.0015, 7)
                high = np.sqrt(np.maximum(r * r - t * t, 0.0004))
                k.add(WOOD, upright_(moved(prism([*zip(t, -high), *zip(t[::-1], high[::-1])], 0.0, 0.0205), yaw=turn + 0.12), at, s))
        out = s * (x + 0.0225)
        k.add(IRON, upright_(turned([(0.040, 0), (0.088, 0), (0.088, 0.005), (0.050, 0.007), (0.050, 0.018), (0.040, 0.018)], 32), out, s))
        ends = [(0.62 * r * math.cos(a), 0.62 * r * math.sin(a)) for a in np.arange(6) * math.tau / 6 + 0.3]
        k.add(ZINC, *(moved(turned([(0, 0), (0.021, 0), (0.021, 0.003), (0, 0.003)], 20), (out, y + p, r + q), 0, s * math.pi / 2) for p, q in ends)), k.bolts([(out + s * 0.003, y + p, r + q) for p, q in ends], (s, 0, 0), 0.0115)
        k.add(HOLE, upright_(prism([(0.040 * math.cos(t), 0.040 * math.sin(t)) for t in np.arange(20) * math.tau / 20], 0, 0.0006), out, s))
        words = letters("CABLE", 0.0125, (0, 0.0009, 0.34 * r)), letters(f"{round(400 * r)} M", 0.0125, (0, 0.0009, -0.36 * r))
        k.add(BLACK, *(moved(mesh, (out, y, r), -s * math.pi / 2) for mesh in words))
    inner, thin = x - 0.022, 0.0135
    for i, (big, a, b) in enumerate(((0.70 * r, -inner, inner), (0.70 * r + 1.75 * thin, -inner, 0.30 * inner))):
        many = int((b - a) / (2 * thin))
        t = np.linspace(0, many, 6 * many + 1)
        k.add(colour, moved(lathe([(big - thin + thin * abs(math.sin(math.pi * q)) ** 0.7 * 1.9, a + q * (b - a) / many) for q in t], 52), (0, y, r), 0, math.pi / 2))
    big = 0.70 * r + 3.4 * thin
    k.rod(colour, [(0.30 * inner + 0.012, y + big * math.sin(t), r + big * math.cos(t)) for t in np.linspace(-0.5, 1.75, 22)] + [(0.30 * inner + 0.02, y + big * 1.0, r - 0.30 * r), (0.30 * inner + 0.035, y + 0.96 * big, 0.22 * r), (0.30 * inner + 0.06, y + 0.98 * big, 0.10 * r)], thin * 0.95, 10)
    k.add(BLACK, tube([(0.30 * inner + 0.058, y + 0.978 * big, 0.115 * r), (0.30 * inner + 0.066, y + 0.985 * big, 0.055 * r)], 0.021, 14))
    for s in (1, -1):
        k.add(WOOD_DARK, moved(joinery.moulding([(0, 0), (0.13, 0), (0.13, 0.012), (0.02, 0.065), (0, 0.065)], -0.26, 0.26), (0, y + s * 0.135, 0.0), 0 if s > 0 else math.pi))
    k.solid(-x - 0.04, x + 0.04, 0.03, 2 * r - 0.03, 0, 1.96 * r)
    return k.piece("reel", 2 * x + 0.08, 2 * r)


def gauge_desk() -> Piece:
    """Somebody has to write down every hour what the dials say."""
    k, w, d, h = Kit(), 1.20, 0.62, 0.78
    k.slab(PEBBLE_DARK, -w / 2, w / 2, 0, d - 0.071, 0.07, h - 0.028), k.slab(BLACK, -w / 2 + 0.02, w / 2 - 0.02, 0.02, d - 0.10, 0, 0.07)
    for i in range(2):
        _hatch(k, PEBBLE, -w / 2 + 0.008 + i * w / 2, i * w / 2 - 0.008, 0.082, h - 0.040, d - 0.070, 1 - 2 * i, 0.018)
        _louvres(k, PEBBLE, -w / 4 + i * w / 2 - 0.15, -w / 4 + i * w / 2 + 0.15, (0.16, 0.20, 0.24), d - 0.052, 0.022, 0.012)
    k.slab(real("Plastic010", "8a8574", rough=0.4), -w / 2 - 0.008, w / 2 + 0.008, 0.0, d - 0.003, h - 0.028, h), k.slab(BRUSHED, -w / 2 - 0.010, w / 2 + 0.010, d - 0.003, d, h - 0.029, h + 0.001)
    outline = [(0.0, h), (0.26, h), (0.10, 1.32), (0.0, 1.32)]  # y and z
    k.add(sprayed("3f5a57"), moved(upright(outline, w / 2 - 0.004), yaw=math.pi / 2))
    k.add(PEBBLE_DARK, *(moved(upright([(-0.0, h), (0.270, h), (0.270, h + 0.012), (0.107, 1.330), (0.0, 1.330)], 0.004), (s * (w / 2 - 0.004), 0, 0), math.pi / 2) for s in (1, -1)))
    lean = math.atan2(0.16, 1.32 - h)
    on = lambda x, up, out=0.0: (x, 0.26 - up * math.tan(lean) + out * math.cos(lean), h + up + out * math.sin(lean))  # noqa: E731
    front = Kit()  # as if it stood upright, with its foot at z = 0
    long = 0.54 / math.cos(lean)
    for i, x in enumerate(np.linspace(-0.45, 0.45, 5)):
        for up in (0.185, 0.395) if i % 2 == 0 else (0.31,):
            r = 0.066 if i % 2 == 0 else 0.092
            front.have(dial(r, 0.5 * i - 1.0 + up, CHROME if i % 2 else BLACK), (x, 0, up)), _tag(front, x, up - 1.16 * r - 0.016, 0, 0.090, 0.015, round(100 * up) + i)
        if i % 2:
            front.have(knob(0.019, 0.7 - 0.4 * i), (x - 0.035, 0, 0.125)), front.have(toggle(i > 2, 1.5), (x + 0.040, 0, 0.125))
    for i, x in enumerate(np.linspace(-0.55, 0.55, 14)):
        front.have(pilot((LED_GREEN, LED_AMBER, LED_GREEN, LED_RED)[i % 4], 0.0062, i % 3 != 1), (x, 0, 0.052)), _tag(front, x, 0.033, 0, 0.042, 0.010, i)
    front.screws([(x, 0, z) for x in (-0.585, -0.2, 0.2, 0.585) for z in (0.018, long - 0.018)], radius=0.005)
    k.have([Part(*part) for part in front.parts], on(0, 0, 0.0003), roll=lean)
    k.have(scan("binder_notebook", (0.36, None, None), only="binder_notebook", back=False), (0.36, d - 0.165, h + 0.0005), 0.12), k.have(scan("stationery_supplies", (0.145, None, None), only="stationery_supplies_pen_blue", back=False), (0.33, d - 0.15, h + 0.020), 0.9)
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    k.solid(-w / 2, w / 2, 0, 0.27, h, h + 0.12)
    k.solid(-w / 2, w / 2, 0, 0.16, h + 0.12, 1.32)
    k.spot(-0.10, d - 0.16, h, "tiny")
    return k.piece("gauges", w, d, cut=1.4)


def _blinks(k: Kit, places, y, colours, rng, wide=0.0042, high=0.0026) -> None:
    """Tiny lamps, as they sit in the fronts of computers. Some are off."""
    for x, z in places:
        k.add(colours[int(rng.integers(len(colours)))] if rng.random() < 0.72 else HOLE, field(x - wide / 2, x + wide / 2, z - high / 2, z + high / 2, y))


def _in_rack(k: Kit, x, z, high, y, kind: str, rng) -> None:
    """Something that is 19 inches wide, screwed into a rack. Its front is at y."""
    seed = int(rng.integers(1000))
    coat = (BLACK, PEBBLE_DARK, BEIGE, GUN)[{"disks": 3, "server": 2, "switch": 0, "patch": 0, "power": 1, "tape": 2, "blank": 0}[kind] if rng.random() < 0.7 else int(rng.integers(4))]
    k.slab(coat, x - 0.262, x + 0.262, y - 0.030, y, z + 0.0012, z + high - 0.0012), k.add(CHROME, *(_lay(cylinder(0.0042, 0.0009, sides=8), (x + s * 0.252, y, q)) for s in (1, -1) for q in ((z + 0.012, z + high - 0.012) if high > 0.06 else (z + high / 2,))))
    low, top, middle = z + 0.009, z + high - 0.009, z + high / 2
    if kind == "disks":
        for i, at in enumerate(np.linspace(0.2145, -0.2145, 12)):
            k.slab(BLACK if coat != BLACK else GUN, x + at - 0.0172, x + at + 0.0172, y, y + 0.0055, low, top), k.slab(PEBBLE, x + at - 0.0035, x + at + 0.0035, y + 0.005, y + 0.009, low + 0.012, low + 0.050)
            k.add(HOLE, *(field(x + at - 0.011, x + at + 0.011, q, q + 0.0032, y + 0.0058) for q in np.arange(low + 0.062, top - 0.020, 0.0075)))
        _blinks(k, [(x + at - 0.006, top - 0.009) for at in np.linspace(0.2145, -0.2145, 12)], y + 0.0060, (LED_GREEN, LED_GREEN, LED_AMBER), rng)
    elif kind == "server":
        k.add(HOLE, *(field(x - 0.030, x + 0.232, q, q + 0.0030, y + 0.0006) for q in np.arange(low + 0.004, top - 0.004, 0.0072)))
        k.slab(BLACK, x - 0.200, x - 0.052, y, y + 0.003, top - 0.034, top - 0.004, 0.001), k.add(HOLE, field(x - 0.190, x - 0.062, top - 0.021, top - 0.018, y + 0.0034)), k.slab(PEBBLE, x - 0.184, x - 0.168, y + 0.003, y + 0.005, top - 0.031, top - 0.027)
        k.have(push(PEBBLE_DARK, 0.0062), (x - 0.225, y, middle)), _tag(k, x + 0.200, low + 0.006, y + 0.001, 0.050, 0.010, seed, board=BRUSHED, ink=INK)
        _blinks(k, [(x - 0.070 - 0.013 * i, low + 0.010) for i in range(6)], y + 0.0010, (LED_GREEN, LED_BLUE, LED_AMBER), rng)
    elif kind in ("switch", "patch"):
        for block_ in range(3):
            for i in range(8):
                at = x + 0.205 - 0.150 * block_ - 0.0158 * i
                k.add(HOLE, field(at - 0.0060, at + 0.0060, middle - 0.0105, middle + 0.0005, y + 0.0006))
                if rng.random() < (0.42 if kind == "patch" else 0.30):  # a cord goes from here into the channel at the side
                    side, sag = 1 if at > x else -1, rng.uniform(0.02, 0.05)
                    k.add((BLUE, PEBBLE, YELLOW, RED, PEBBLE, BLUE)[int(rng.integers(6))], tube(hw.hanging([(at, y - 0.002, middle - 0.005), (at, y + 0.016, middle - 0.007), (at + side * 0.03, y + 0.022, middle - 0.7 * sag), (x + side * 0.238, y + 0.016, middle - sag), (x + side * 0.272, y + 0.002, middle - sag - 0.03)], 3), 0.0024, 5))
        if kind == "switch":
            _blinks(k, [(x + 0.205 - 0.150 * block_ - 0.0158 * i, middle + 0.0085) for block_ in range(3) for i in range(8)], y + 0.0008, (LED_GREEN, LED_GREEN, LED_AMBER), rng, 0.0050, 0.0024)
        else:
            k.add(CHALK, *(writing(x + 0.092 - 0.150 * block_, x + 0.211 - 0.150 * block_, middle + 0.006, 0.0048, seed + block_, 1.0, y + 0.0008) for block_ in range(3)))
    elif kind == "power":
        k.add(HOLE, *(field(x - 0.225, x + 0.030, q, q + 0.0042, y + 0.0006) for q in np.arange(low + 0.010, top - 0.008, 0.0105))), k.slab(BLACK, x + 0.060, x + 0.225, y, y + 0.004, low + 0.006, top - 0.006, 0.002)
        k.add(LED_AMBER._replace(glow=1.4), letters(("230", "48 0", "50 1")[seed % 3], 0.0050, (x + 0.165, y + 0.0045, middle + 0.010))), k.have(knob(0.012, 0.5), (x + 0.090, y + 0.004, middle)), _blinks(k, [(x + 0.130 + 0.014 * i, low + 0.020) for i in range(6)], y + 0.0046, (LED_GREEN, LED_RED), rng)
    elif kind == "tape":
        for s in (1, -1):
            k.slab(BLACK, x + s * 0.122 - 0.092, x + s * 0.122 + 0.092, y, y + 0.0045, low + 0.004, top - 0.004, 0.002), k.add(HOLE, field(x + s * 0.122 - 0.074, x + s * 0.122 + 0.074, middle - 0.004, middle + 0.014, y + 0.0050)), k.slab(PEBBLE_DARK, x + s * 0.122 - 0.068, x + s * 0.122 - 0.048, y + 0.0045, y + 0.0070, low + 0.012, low + 0.019)
            _blinks(k, [(x + s * 0.122 + 0.030 + 0.012 * i, low + 0.015) for i in range(3)], y + 0.0050, (LED_GREEN, LED_AMBER), rng)


def servers(count=3, seed=0, light=True) -> Piece:
    """Racks full of computers, with a blue lamp over each."""
    k, one, d, h = Kit(), 0.62, 0.82, 1.98
    w, rng = one * count, np.random.default_rng(seed)
    k.slab(BLACK, -w / 2 + 0.002, w / 2 - 0.002, 0, d - 0.075, 0, h - 0.004)
    for i in range(count):
        x = -w / 2 + one * (i + 0.5)
        for s in (1, -1):  # its frame, and the rails with their square holes
            k.slab(GUN, *sorted((x + s * (one / 2 - 0.0008), x + s * (one / 2 - 0.0240))), d - 0.080, d, 0, h), k.slab(BLACK, *sorted((x + s * (one / 2 - 0.024), x + s * 0.243)), d - 0.052, d - 0.0485, 0.09, h - 0.07)
            k.add(HOLE, *(field(x + s * 0.2745 - 0.0045, x + s * 0.2745 + 0.0045, z, z + 0.009, d - 0.0480) for z in np.arange(0.11, h - 0.09, 0.0222)))
        k.slab(GUN, x - one / 2 + 0.0235, x + one / 2 - 0.0235, d - 0.080, d, h - 0.072, h), k.slab(GUN, x - one / 2 + 0.0235, x + one / 2 - 0.0235, d - 0.080, d - 0.004, 0, 0.088), k.add(HOLE, *(field(x - 0.22, x + 0.22, z, z + 0.006, d - 0.0036) for z in (0.024, 0.040, 0.056)))
        z = 0.092
        while z < h - 0.125:
            kind = str(rng.choice(("disks", "server", "switch", "patch", "power", "tape", "blank"), p=(0.20, 0.26, 0.17, 0.12, 0.09, 0.09, 0.07)))
            high = min({"disks": 0.1335, "server": 0.089, "switch": 0.0445, "patch": 0.0445, "power": 0.089, "tape": 0.0668, "blank": 0.0445}[kind], h - 0.073 - z)
            if high < 0.044:
                break
            if rng.random() < 0.94:
                _in_rack(k, x, z, high, d - 0.030 - 0.004 * rng.random(), kind if high > 0.085 or kind not in ("disks", "server", "power") else "blank", rng)
            z += high
        k.slab(BLACK, x - 0.262, x + 0.262, d - 0.002, d + 0.008, h - 0.056, h - 0.026, 0.003), k.add(LED_BLUE, _lay(cylinder(0.0075, 0.245, sides=14), (x, d + 0.007, h - 0.041), "x"))
        _tag(k, x + 0.235, h - 0.0135, d, 0.080, 0.018, text=f"R{i + 1 + 4 * seed}", board=BRUSHED, ink=INK)
    for i, x in enumerate(np.linspace(-w / 2 + 0.15, w / 2 - 0.15, 2 * count)):
        for j in range(5):
            p, q = 0.026 * (j - 2), 0.30 + 0.022 * (j % 2)
            k.rod((RUBBER, BLUE, PEBBLE, RUBBER, ORANGE)[int(rng.integers(5))], hw.hanging([(x + p, q, h - 0.01), (x + 0.9 * p, q, h + 0.13), (x + 0.45 * p, q - 0.10, h + 0.33), (x + 0.4 * p, q - 0.15, 2.60)], 4), 0.0085, 7)
        k.slab(BLACK, x - 0.075, x + 0.075, 0.27, 0.35, h - 0.004, h + 0.006), k.slab(ZINC, x - 0.032, x + 0.032, 0.146, 0.196, 2.485, 2.497, 0.002)
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    if light:
        k.glow((0, d + 0.24, 1.62), 0.05, (0.25, 0.55, 1.0), 15000)
    return k.piece("servers", w, d, cut=2.0)


def _figures(k: Kit, deep, ink: Paint, x0, x1, rows, high, seed=0) -> None:
    """Lines of figures on the curved glass of a picture tube."""
    rng = np.random.default_rng(seed)
    for i, z in enumerate(rows):
        v, f = writing(x0 + rng.uniform(0.0, 0.05), x1 - 0.03 * int(rng.integers(3)), z, high, seed + i, rng.uniform(0.35, 1.0))
        k.add(ink, (np.column_stack([v[:, 0], deep(v[:, 0], v[:, 2]), v[:, 2]]), f))


def _monitor(k: Kit, at, turn, ink: Paint, seed=0) -> None:
    """A monitor with a picture tube on a foot that turns. Its front is at y = 0.045 and its back at y = -0.165."""
    one = Kit()
    rows = [[(s * p * a, b, 0.265 + t * q) for s, t in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for p, q, b, a in ((0.258, 0.196, 0.030, 1), (0.262, 0.200, 0.026, 1), (0.262, 0.200, -0.020, 1), (0.235, 0.178, -0.040, 1), (0.170, 0.135, -0.150, 1), (0.165, 0.130, -0.165, 1))]
    one.add(BEIGE, hw.swept([np.array(row)[::-1] for row in rows[::-1]]))
    deep = _tube(one, -0.250, 0.250, 0.094, 0.456, 0.030, SCREEN_DARK, BEIGE, 0.030, 0.016)
    one.slab(BEIGE, -0.256, 0.256, 0.028, 0.046, 0.067, 0.093, 0.002), one.add(HOLE, *(field(-0.20 + 0.012 * i, -0.194 + 0.012 * i, 0.071, 0.086, 0.0464) for i in range(9)))
    _tag(one, 0.205, 0.0785, 0.046, 0.070, 0.012, text="KAPPA", board=BRUSHED, ink=INK), one.have(push(PEBBLE_DARK, 0.0065), (-0.235, 0.046, 0.0785)), one.add(LED_GREEN, field(-0.219, -0.214, 0.077, 0.080, 0.0465))
    one.add(BEIGE, moved(turned([(0, 0), (0.115, 0), (0.115, 0.008), (0.100, 0.020), (0, 0.020)], 36), (0, -0.055, 0)), moved(turned([(0, 0.018), (0.060, 0.018), (0.080, 0.050), (0.080, 0.070), (0, 0.070)], 32), (0, -0.055, 0)))
    _figures(one, deep, ink, -0.200, 0.200, np.arange(0.395, 0.135, -0.0185), 0.0095, seed)
    one.add(ink, (lambda v, f: (np.column_stack([v[:, 0], deep(v[:, 0], v[:, 2]), v[:, 2]]), f))(*field(0.182, 0.196, 0.124, 0.136, 0.0)))
    k.have([Part(*part) for part in one.parts], at, turn)


def _keyboard(k: Kit, at, yaw=0.0) -> None:
    """Rows of keys that rise to the back, in a flat case. Whoever types stands at +y."""
    one = Kit()
    one.add(BEIGE, moved(upright([(-0.080, 0.0), (0.080, 0.0), (0.080, 0.012), (0.072, 0.0155), (-0.072, 0.0265), (-0.080, 0.0235)], 0.222), yaw=math.pi / 2))
    slope = math.atan2(0.011, 0.144)
    for j, (y, wides) in enumerate(((-0.058, (1,) * 15), (-0.034, (*(1,) * 13, 2)), (-0.015, (1.5, *(1,) * 12, 1.5)), (0.004, (1.75, *(1,) * 11, 2.25)), (0.023, (2.25, *(1,) * 10, 2.75)), (0.042, (1.5, 1.25, 1.25, 6.5, 1.25, 1.25, 1.5)))):
        x, step = 0.208, 0.416 / sum(wides)
        for i, wide in enumerate(wides):
            half, z = (wide * step - 0.0018) / 2, 0.0215 - 0.0764 * (y - 0.0)
            grey = j == 0 and 4 <= i <= 7 or j > 0 and i in (0, len(wides) - 1)
            cap = joinery.loft([[(p * half * q, t * 0.0082 * q, high) for p, t in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for q, high in ((1.0, 0.0), (0.76, 0.0070), (0.74, 0.0072))])
            one.add(PEBBLE_DARK if grey else IVORY, moved(cap, (x - half, y, z - 0.004), roll=-slope))
            x -= wide * step
    k.have([Part(*part) for part in one.parts], at, yaw)


def terminal_desk() -> Piece:
    """Two screens full of figures."""
    k, w, d, h = Kit(), 1.60, 0.75, 0.75
    k.slab(real("Plastic010", "8b887c", rough=0.4), -w / 2 + 0.002, w / 2 - 0.002, 0.0, d - 0.004, h - 0.028, h), k.slab(BLACK, -w / 2, w / 2, d - 0.004, d, h - 0.029, h + 0.0006, 0.001)
    k.solid(-w / 2, w / 2, 0, d, h - 0.03, h)
    k.slab(PEBBLE_DARK, -w / 2 + 0.02, -w / 2 + 0.42, 0.02, d - 0.071, 0.03, h - 0.03), k.slab(BLACK, -w / 2 + 0.03, -w / 2 + 0.41, 0.03, d - 0.09, 0, 0.03), k.solid(-w / 2 + 0.02, -w / 2 + 0.42, 0.02, d - 0.05, 0, h - 0.03)
    x0, x1 = -w / 2 + 0.024, -w / 2 + 0.416
    k.add(HOLE, field(x0 - 0.002, x1 + 0.002, 0.034, h - 0.032, d - 0.0706))
    for z0, z1 in ((0.036, 0.330), (0.334, 0.520), (0.524, h - 0.034)):
        k.slab(PEBBLE, x0, x1, d - 0.070, d - 0.052, z0, z1, 0.002), k.slab(BLACK, (x0 + x1) / 2 - 0.055, (x0 + x1) / 2 + 0.055, d - 0.052, d - 0.044, z1 - 0.050, z1 - 0.030, 0.003), _tag(k, x0 + 0.075, z1 - 0.040, d - 0.052, 0.070, 0.022, round(100 * z0), board=IVORY, ink=INK)
    k.have([Part(_lay(turned([(0, 0), (0.008, 0), (0.008, 0.003), (0, 0.003)], 18), (x1 - 0.030, d - 0.052, h - 0.060)), CHROME)])
    k.slab(PEBBLE, w / 2 - 0.048, w / 2 - 0.022, 0.02, d - 0.04, 0.012, h - 0.03), k.solid(w / 2 - 0.05, w / 2 - 0.02, 0.02, d - 0.04, 0, h - 0.03), k.add(RUBBER, *(cylinder(0.016, 0.006, (w / 2 - 0.035, y, 0.006), 16) for y in (0.08, d - 0.10)))
    k.slab(PEBBLE_DARK, x1, w / 2 - 0.048, 0.030, 0.045, 0.36, h - 0.03)
    for i, (x, turn, ink) in enumerate(((-0.32, 0.12, SCREEN_BLUE), (0.32, -0.12, SCREEN))):
        _monitor(k, (x, 0.197, h), turn, ink._replace(glow=1.0), 12 + 31 * i)
        k.solid(x - 0.28, x + 0.28, 0.08, 0.24, h, h + 0.48)
    _keyboard(k, (-0.385, 0.435, h), 0.05), k.rod(BEIGE, hw.hanging([(-0.36, 0.358, h + 0.012), (-0.34, 0.31, h + 0.004), (-0.28, 0.22, h + 0.003), (-0.31, 0.06, h + 0.003)], 6), 0.0028, 7)
    _keyboard(k, (0.310, 0.355, h), -0.06), k.rod(BEIGE, hw.hanging([(0.30, 0.278, h + 0.012), (0.28, 0.24, h + 0.004), (0.33, 0.16, h + 0.003), (0.36, 0.05, h + 0.003)], 6), 0.0028, 7)
    # Endless paper from the printer, and disks
    bars = real("Paper001", "a9b8a4", rough=0.8)
    for i, yaw in enumerate((0.0, 0.05)):
        lies = lambda a, b, c, e, z, yaw=yaw: moved(sheet((a, c, 0), (b, c, 0), (b, e, 0), (a, e, 0)), (-0.655, 0.575, h + z), 0.10 + yaw)  # noqa: E731
        k.add(SHEET, moved(prism([(0.105, 0.14), (-0.105, 0.14), (-0.105, -0.14), (0.105, -0.14)], 0.0, 0.0035), (-0.655, 0.575, h + 0.0002 + 0.0036 * i), 0.10 + yaw))
    k.add(bars, *(lies(-0.092, 0.092, q, q + 0.0117, 0.0076) for q in np.arange(-0.136, 0.12, 0.0234))), k.add(INK, *(lies(0.088 - q, 0.088, -0.130 + 0.0117 * i, -0.1275 + 0.0117 * i, 0.0079) for i, q in enumerate(np.random.default_rng(4).uniform(0.05, 0.16, 22))))
    for i, (x, y, yaw, colour) in enumerate(((0.235, 0.655, 0.3, BLACK), (0.205, 0.640, -0.5, BLUE), (0.225, 0.660, 1.1, PEBBLE_DARK))):
        k.add(colour, moved(block((0.045, 0.047, 0.0016)), (x, y, h + 0.0017 + 0.0034 * i), yaw)), k.add(SHEET, moved(sheet((-0.034, -0.040, 0), (0.034, -0.040, 0), (0.034, 0.012, 0), (-0.034, 0.012, 0)), (x, y, h + 0.0035 + 0.0034 * i), yaw)), k.add(BRUSHED, moved(sheet((-0.022, 0.024, 0), (0.018, 0.024, 0), (0.018, 0.046, 0), (-0.022, 0.046, 0)), (x, y, h + 0.0036 + 0.0034 * i), yaw))
    k.glow((0.0, 0.46, h + 0.63), 0.04, (0.35, 0.75, 1.0), 9000)
    k.spot(0.04, d - 0.18, h, "small")
    k.spot(0.50, d - 0.18, h, "small")
    return k.piece("terminal", w, d, cut=1.35)


def cooler() -> Piece:
    """Keeps a room cold that is full of warm machines."""
    k, w, d, h = Kit(), 0.90, 0.50, 1.90
    y = d - 0.004
    k.slab(PEBBLE_DARK, -w / 2 + 0.004, w / 2 - 0.004, 0, d - 0.022, 0.07, h - 0.004), k.slab(BLACK, -w / 2 + 0.03, w / 2 - 0.03, 0.02, d - 0.05, 0, 0.07)
    for s in (1, -1):
        k.slab(WHITE, *sorted((s * w / 2, s * (w / 2 - 0.022))), 0, d, 0.066, h, 0.004)
    k.slab(WHITE, -w / 2, w / 2, 0, d, h - 0.022, h, 0.004), k.add(HOLE, field(-w / 2 + 0.02, w / 2 - 0.02, 0.07, h - 0.02, d - 0.0216))
    k.slab(WHITE, -w / 2 + 0.0245, w / 2 - 0.0245, d - 0.0214, y, h - 0.195, h - 0.0245, 0.003)
    for z in (0.58, 1.34):  # a plate with a hole for each fan
        half, r = w / 2 - 0.0245, 0.31
        z0, z1 = z - (0.375 if z > 1 else 0.355), z + 0.360
        a = np.linspace(-math.pi / 4, 7 * math.pi / 4, 97)
        c, s = np.cos(a), np.sin(a)
        far = np.minimum(half / np.maximum(np.abs(c), 1e-6), np.where(s > 0, z1 - z, z - z0) / np.maximum(np.abs(s), 1e-6))
        k.add(WHITE, net(np.stack([np.column_stack([-q * c, np.full(97, y - e), z + q * s]) for q, e in ((r - 0.004, 0.030), (r - 0.003, 0.004), (r + 0.004, 0.0), (far, 0.0))])[::-1]))
        _fan(k, (0, d - 0.034, z), 0.292, 5, 12, PEBBLE_DARK, 0.036)
    k.slab(WHITE, -w / 2 + 0.0245, w / 2 - 0.0245, d - 0.0214, y, 0.078, 0.218, 0.003), _louvres(k, WHITE, -0.33, 0.33, (0.115, 0.150, 0.185), y, 0.022, 0.012)
    k.screws([(x, y, z) for x in (-0.410, 0.410) for z in (0.095, 0.205, 0.245, 0.920, 0.985, 1.680, 1.72, 1.86)], radius=0.005)
    k.slab(BLACK, 0.130, 0.395, y, y + 0.004, h - 0.160, h - 0.060, 0.003), k.add(LED_BLUE._replace(glow=2.0), letters("-4 5", 0.0105, (0.300, y + 0.0045, h - 0.108))), k.add(LED_GREEN, disc(0.0035, (0.158, y + 0.0045, h - 0.090), 10)), k.have(push(PEBBLE_DARK, 0.0075), (0.158, y + 0.004, h - 0.128)), k.have(push(PEBBLE_DARK, 0.0075), (0.186, y + 0.004, h - 0.128))
    k.add(INK, letters("ARKTIKA", 0.0060, (-0.250, y + 0.0006, h - 0.095))), k.add(BLUE, field(-0.395, -0.105, h - 0.128, h - 0.122, y + 0.0006))
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    return k.piece("cooler", w, d, cut=2.0)


def _echoes(k: Kit, r, seed=0) -> None:
    """The picture of a radar on a round tube, which looks along y: rings, a line that sweeps around and what it has met."""
    rng = np.random.default_rng(seed)
    dome = lambda x, z: 0.004 + 0.10 * (r * r - x * x - z * z)  # noqa: E731
    on = lambda mesh, up=0.0008: (np.column_stack([mesh[0][:, 0], dome(mesh[0][:, 0], mesh[0][:, 2]) + up, mesh[0][:, 2]]), mesh[1])  # noqa: E731
    q, t = np.meshgrid(np.linspace(0, r, 9), np.linspace(0, math.tau, 49), indexing="ij")
    k.add(paint("06130d", rough=0.20, glow=0.10), on(net(np.dstack([-q * np.cos(t), 0 * q, q * np.sin(t)])[::-1]), 0.0))
    band = lambda a, b, first, last, n: on(net(np.stack([np.column_stack([-e * np.sin(s), 0 * s, e * np.cos(s)]) for e in np.linspace(a, b, max(2, round((b - a) / 0.03))) for s in (np.linspace(first, last, n),)])[::-1]))  # noqa: E731
    faint, start = paint("1d6a43", glow=0.40), 0.7 + 1.9 * seed
    k.add(faint, *(band(e * r - 0.0007, e * r + 0.0007, 0, math.tau, 49) for e in (0.25, 0.50, 0.75, 0.985)), *(band(0.02, 0.985 * r, s - 0.0012, s + 0.0012, 2) for s in np.arange(4) * math.pi / 2))
    for i in range(20):  # it fades behind the line
        left = (1 - i / 20) ** 1.8
        k.add(paint("".join(f"{round(low + (high - low) * left):02x}" for low, high in ((6, 34), (19, 132), (13, 78))), rough=0.20, glow=0.08 + 0.34 * left), on(net(np.stack([np.column_stack([e * np.sin(s), 0 * s, e * np.cos(s)]) for e in np.linspace(0.004, 0.985 * r, 6) for s in (np.linspace(start - 0.045 * i, start - 0.045 * (i + 1), 3),)])), 0.0004))
    k.add(SCREEN, on(net(np.stack([np.column_stack([e * np.sin(s), 0 * s, e * np.cos(s)]) for e in np.linspace(0.004, 0.985 * r, 6) for s in (np.array([start + 0.004, start - 0.004]),)])), 0.0010))
    for i in range(26):  # the shore, and noise near the middle
        a, far = rng.uniform(1.0, 2.6) if i < 17 else rng.uniform(0, math.tau), rng.uniform(0.40, 0.56) if i < 17 else 0.15 * rng.random() ** 0.5
        s = np.linspace(a, a + rng.uniform(0.04, 0.16), 4)
        k.add(paint("2f9a62", glow=0.6) if i % 3 else SCREEN._replace(glow=0.9), on(net(np.stack([np.column_stack([e * r * np.sin(s), 0 * s, e * r * np.cos(s)]) for e in (far + rng.uniform(0.01, 0.045), far)])[::-1]), 0.0012))
    for a, far in ((0.72, 0.55), (-1.25, 0.55), (2.98, 0.66)):
        s = np.linspace(a - 0.030, a + 0.030, 4)
        k.add(LED_AMBER, on(net(np.stack([np.column_stack([e * r * np.sin(s), 0 * s, e * r * np.cos(s)]) for e in (far + 0.030, far - 0.030)])[::-1]), 0.0014))


def radar_console() -> Piece:
    """Three round screens over a slanting desk full of keys."""
    k, w, d, h = Kit(), 2.50, 0.95, 0.80
    k.slab(OLIVE, -w / 2, w / 2, 0, d - 0.181, 0.08, h - 0.034), k.slab(BLACK, -w / 2 + 0.03, w / 2 - 0.03, 0.02, d - 0.23, 0, 0.08)
    for i in range(4):
        x0 = -w / 2 + 0.008 + i * w / 4
        _hatch(k, HAMMER, x0, x0 + w / 4 - 0.016, 0.092, h - 0.046, d - 0.180, 1 if i % 2 else -1, 0.018), _louvres(k, HAMMER, x0 + 0.15, x0 + w / 4 - 0.166, (0.165, 0.205, 0.245, 0.285), d - 0.162, 0.022, 0.012)
    k.slab(real("Plastic010", "7d7c70", rough=0.42), -w / 2 - 0.007, w / 2 + 0.007, 0.0, d - 0.004, h - 0.034, h), k.slab(BRUSHED, -w / 2 - 0.010, w / 2 + 0.010, d - 0.004, d, h - 0.036, h + 0.001, 0.001)
    side = [(0.0, h), (0.52, h), (0.515, h + 0.010), (0.40, h + 0.12), (0.28, 1.42), (0.262, 1.440), (0.0, 1.455)]
    k.add(OLIVE, moved(upright(side, w / 2 - 0.012), yaw=math.pi / 2)), k.add(HAMMER, *(moved(upright([(0.0, h), (0.532, h), (0.525, h + 0.016), (0.411, h + 0.126), (0.291, 1.424), (0.268, 1.450), (0.0, 1.466)], 0.006), (s * (w / 2 - 0.006), 0, 0), math.pi / 2) for s in (1, -1)))
    lean, slope = math.atan2(0.12, 0.50), math.atan2(0.115, 0.110)
    panel = Kit()  # what carries the tubes, as if it stood upright with its foot at z = 0
    for i, (x, r) in enumerate(((-0.80, 0.215), (0.0, 0.232), (0.80, 0.215))):
        z = 0.248
        panel.slab(HAMMER, x - 0.262, x + 0.262, 0, 0.003, 0.004, 0.496, 0.003), panel.screws([(x + p, 0.003, z + q) for p in (-0.249, 0.249) for q in (-0.230, 0.230)], radius=0.0055)
        panel.add(BLACK, _lay(turned([(r, 0.0), (r + 0.026, 0.0), (r + 0.026, 0.014), (r + 0.020, 0.022), (r + 0.006, 0.022), (r, 0.010)], 56), (x, 0, z)))
        panel.add(CHALK, *(flat([(x - (e * math.sin(a) + p * math.cos(a)), z + e * math.cos(a) - p * math.sin(a)) for e, p in ((r + 0.008, 0.0006), (r + 0.008, -0.0006), (r + (0.019 if j % 3 == 0 else 0.014), -0.0006), (r + (0.019 if j % 3 == 0 else 0.014), 0.0006))], 0.0224) for j, a in enumerate(np.arange(36) * math.tau / 36)))
        tube_ = Kit()
        _echoes(tube_, r + 0.002, i), panel.have([Part(*part) for part in tube_.parts], (x, 0, z))
        for p, q, turn in ((-0.232, -0.205, 0.5), (0.232, -0.205, -0.6), (-0.232, 0.205, -0.2), (0.232, 0.205, 1.0)):
            if q < 0 or i != 1:
                panel.have(knob(0.0165, turn), (x + p, 0.003, z + q))
    for x in (-0.405, 0.405):  # between them: lamps that say what is wrong, and a meter
        panel.slab(BLACK, x - 0.110, x + 0.110, 0, 0.004, 0.300, 0.480, 0.003)
        for j in range(4):
            for i in range(3):
                colour = ((SCREEN, VIAL_AMBER, None, None), (None, None, LED_RED, None), (None, VIAL_AMBER, None, SCREEN))[i][(j + (x > 0)) % 4]
                a, b = x + 0.070 - 0.070 * i, 0.459 - 0.043 * j
                panel.slab(colour._replace(glow=0.55) if colour else paint("35372f", rough=0.3), a - 0.031, a + 0.031, 0.004, 0.006, b - 0.0175, b + 0.0175, 0.001), panel.add(INK if colour else CHALK, writing(a - 0.025, a + 0.025, b + 0.002, 0.0062, i + 7 * j, 0.9, 0.0064), writing(a - 0.025, a + 0.025, b - 0.009, 0.0062, i + 9 * j, 0.7, 0.0064))
        panel.have(meter(0.108, 0.3 if x > 0 else -0.35), (x + 0.050, 0, 0.215)), panel.have(knob(0.020, 0.4), (x - 0.060, 0, 0.235)), _tag(panel, x - 0.060, 0.187, 0, 0.070, 0.014, 5)
        for i in range(5):
            panel.have(toggle((i + (x > 0)) % 3 > 0, 1.15), (x + 0.088 - 0.044 * i, 0, 0.105)), _tag(panel, x + 0.088 - 0.044 * i, 0.075, 0, 0.034, 0.010, i)
    k.have([Part(*part) for part in panel.parts], (0, 0.4005, h + 0.1205), roll=lean)
    keys, rng = Kit(), np.random.default_rng(3)
    dull = (PEBBLE, PEBBLE, IVORY, PEBBLE_DARK)
    for group in np.arange(-w / 2 + 0.215, w / 2 - 0.1, 0.415):
        keys.slab(BLACK, group - 0.172, group + 0.172, 0, 0.0022, 0.020, 0.128, 0.002)
        for i in range(8):
            for j in range(3):
                x, z = group + 0.144 - 0.0412 * i, 0.108 - 0.0325 * j
                pick = rng.random()
                keys.add(VIAL_AMBER._replace(glow=0.7) if pick < 0.07 else SCREEN._replace(glow=0.6) if pick < 0.12 else RED if pick < 0.15 else dull[int(rng.integers(4))], _lay(joinery.loft([[(p * 0.0165 * q, t * 0.0128 * q, up) for p, t in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for q, up in ((1.0, 0.0), (1.0, 0.004), (0.86, 0.0095), (0.82, 0.0098))]), (x, 0.0022, z)))
    k.have([Part(*part) for part in keys.parts], (0, 0.5155, h + 0.0098), roll=slope)
    k.have([Part(*part) for part in _handset()], (0.405, 0.600, h), 0.12), k.have(scan("clipboard", (0.225, None, None), back=False), (-0.405, 0.730, h + 0.001), 0.10)
    k.solid(-w / 2, w / 2, 0, d - 0.16, 0, h - 0.04)
    k.solid(-w / 2, w / 2, 0, d, h - 0.04, h)
    k.solid(-w / 2, w / 2, 0, 0.51, h, h + 0.10)
    k.solid(-w / 2, w / 2, 0, 0.36, h + 0.10, 1.46)
    for x in (-0.80, 0.80):
        k.glow((x, 0.80, 1.58), 0.05, GREEN_LIGHT, 13000)
    for x in (-0.80, 0.0, 0.80):
        k.spot(x, d - 0.15, h, "small")
    return k.piece("radar", w, d, cut=1.5)


def _handset() -> Model:
    """The handle of a field telephone, lying flat."""
    k = Kit()
    k.add(BLACK, tube(hw.hanging([(-0.075, 0, 0.018), (-0.035, 0, 0.0225), (0.035, 0, 0.0225), (0.075, 0, 0.018)], 6), 0.0115, 14))
    for s in (1, -1):
        k.add(BLACK, moved(turned([(0, 0), (0.027, 0), (0.029, 0.004), (0.026, 0.016), (0.015, 0.027), (0, 0.028)], 26), (s * 0.085, 0, 0.0005)))
    t = np.linspace(0, 1, 150)
    line = np.array(hw.hanging([(0.105, 0.0, 0.010), (0.150, -0.020, 0.009), (0.170, -0.060, 0.009), (0.150, -0.085, 0.009)], 40))
    p = np.column_stack([np.interp(t, np.linspace(0, 1, len(line)), line[:, i]) for i in range(3)])
    p += 0.0045 * np.column_stack([np.cos(2 * math.pi * 24 * t) * 0.6, np.cos(2 * math.pi * 24 * t) * 0.8, np.sin(2 * math.pi * 24 * t)])
    k.rod(BLACK, p, 0.0016, 5)
    return [Part(*part) for part in k.parts]


def dish(r=0.98) -> Piece:
    """An antenna that was taken in to be repaired. It looks up into the room."""
    k, y = Kit(), 0.62
    k.slab(GUN, -0.34, 0.34, y - 0.34, y + 0.34, 0, 0.016), k.slab(GUN, -0.28, 0.28, y - 0.28, y + 0.28, 0.016, 0.070, 0.004), k.solid(-0.34, 0.34, y - 0.34, y + 0.34, 0, 0.07)
    k.bolts([(s * 0.310, y + t * 0.310, 0.016) for s in (1, 0, -1) for t in (1, 0, -1) if s or t], (0, 0, 1), 0.015)
    k.add(PLATE, moved(turned([(0, 0), (0.205, 0), (0.205, 0.014), (0.164, 0.018), (0.150, 0.40), (0.134, 0.770), (0.172, 0.776), (0.172, 0.792), (0, 0.792)], 40), (0, y, 0.070)))
    k.add(PLATE, *(moved(moved(upright([(0.150, 0.014), (0.200, 0.014), (0.200, 0.026), (0.153, 0.160), (0.150, 0.160)], 0.004), yaw=a), (0, y, 0.070)) for a in np.arange(8) * math.tau / 8)), k.bolts([(0.187 * math.cos(a), y + 0.187 * math.sin(a), 0.084) for a in np.arange(8) * math.tau / 8 + 0.39], (0, 0, 1), 0.009)
    k.solid(-0.17, 0.17, y - 0.17, y + 0.17, 0.07, 0.95)
    # The gears that turn it
    k.slab(ORANGE, -0.19, 0.19, y - 0.165, y + 0.125, 0.866, 1.092, 0.018), k.slab(GUN, -0.115, 0.115, y + 0.124, y + 0.136, 0.900, 1.055, 0.003), k.bolts([(x, y + 0.136, z) for x in (-0.095, 0.0, 0.095) for z in (0.918, 1.038)], radius=0.007)
    k.add(IRON, _lay(turned([(0, 0), (0.054, 0), (0.054, 0.045), (0.050, 0.050), (0, 0.050)], 30), (0.190, y - 0.02, 0.975), "x"), moved(turned([(0, 0), (0.054, 0), (0.054, 0.045), (0.050, 0.050), (0, 0.050)], 30), (-0.190, y - 0.02, 0.975), 0, -math.pi / 2))
    _tag(k, 0.0, 1.073, y + 0.1255, 0.12, 0.018, 8, board=BRUSHED, ink=INK)
    lean = math.radians(52)
    tilted = lambda mesh: moved(mesh, (0, y + 0.10, 1.20), 0, 0, -lean)  # noqa: E731
    deep = lambda q: 0.26 * q * q / r  # noqa: E731
    for i in range(12):  # panels, with a seam between two of them
        a = np.linspace(i * math.tau / 12 + 0.0022, (i + 1) * math.tau / 12 - 0.0022, 6)
        for q0, q1 in ((0.085, 0.46 * r), (0.46 * r + 0.003, r)):
            q = np.linspace(q0, q1, 6)
            grid = np.stack([np.column_stack([e * np.cos(a), e * np.sin(a), np.full(6, deep(e))]) for e in q])
            k.add(WHITE, tilted(hw.sheet(grid, 0.0022)))
    spin = np.arange(24) * math.tau / 24 + math.tau / 48
    heads = np.array([(q * r * math.cos(a), q * r * math.sin(a), deep(q * r) + 0.0014) for q in (0.43, 0.49, 0.965) for a in spin])
    k.screws([tuple(p) for p in tilted((heads, np.array([[0, 1, 2]])))[0]], (0, math.sin(lean), math.cos(lean)), 0.0048)
    k.add(WHITE, tilted(ring(r, 0.0105, (0, 0, deep(r)), 72, 8)), tilted(turned([(0, -0.002), (0.090, -0.002), (0.090, 0.004), (0, 0.004)], 32)))
    for a in np.arange(12) * math.tau / 12:  # ribs behind it
        q = np.linspace(0.10, r - 0.01, 8)
        k.add(PEBBLE_DARK, tilted(moved(hw.sheet([[(e, 0, deep(e) - 0.004) for e in q], [(e, 0, deep(e) - 0.004 - 0.075 * (1 - e / r) - 0.012) for e in q]], 0.003), yaw=a)))
    k.add(PEBBLE_DARK, *(tilted(hw.pipe([(q * r * math.cos(a), q * r * math.sin(a), deep(q * r) - 0.030) for a in np.arange(36) * math.tau / 36], 0.0075, 0, 8, closed=True)) for q in (0.45, 0.80)), tilted(turned([(0, -0.16), (0.11, -0.16), (0.12, -0.02), (0, -0.02)], 32)))
    k.add(GUN, *(tilted(tube([(0.72 * r * math.cos(a), 0.72 * r * math.sin(a), deep(0.72 * r)), (0.030 * math.cos(a), 0.030 * math.sin(a), 0.60)], 0.0095, 12)) for a in np.arange(3) * math.tau / 3 + 0.5), *(tilted(moved(turned([(0, 0), (0.030, 0), (0.030, 0.006), (0, 0.006)], 18), (0.72 * r * math.cos(a), 0.72 * r * math.sin(a), deep(0.72 * r) + 0.001))) for a in np.arange(3) * math.tau / 3 + 0.5))
    k.add(ORANGE, tilted(turned([(0, 0.560), (0.034, 0.560), (0.052, 0.585), (0.052, 0.660), (0.044, 0.672), (0, 0.672)], 32))), k.add(BRUSHED, tilted(turned([(0, 0.500), (0.046, 0.500), (0.046, 0.506), (0.024, 0.535), (0.024, 0.562), (0, 0.562)], 32)))
    a = 0.5
    k.add(BLACK, tilted(tube([(0.012 + 0.030 * math.cos(a), 0.030 * math.sin(a), 0.60), (0.012 + 0.36 * r * math.cos(a), 0.36 * r * math.sin(a), 0.36), (0.012 + 0.70 * r * math.cos(a), 0.70 * r * math.sin(a), deep(0.70 * r) + 0.012)], 0.005, 8)))
    k.rod(RUBBER, hw.hanging([(0.12, y - 0.15, 0.93), (0.24, y - 0.10, 0.70), (0.21, y + 0.12, 0.40), (0.26, y + 0.20, 0.13), (0.38, y + 0.36, 0.014), (0.52, y + 0.30, 0.013), (0.50, y + 0.16, 0.013)], 7), 0.0115, 10), k.add(BRASS, tube([(0.50, y + 0.165, 0.014), (0.497, y + 0.115, 0.014)], 0.0145, 14))
    k.solid(-0.82, 0.82, 0.15, 1.35, 0.72, 1.60)
    k.solid(-0.60, 0.60, 0.10, 0.80, 1.60, 1.95)
    return k.piece("dish", 1.7, 1.45, cut=1.40)


def mast() -> Piece:
    """The foot of the antenna. The rest of it is over the roof."""
    k, y, r = Kit(), 0.32, 0.20
    feet = [np.array([r * math.sin(a), y + r * math.cos(a), 0.0]) for a in np.arange(3) * math.tau / 3]
    k.slab(GUN, -0.32, 0.32, 0.0, 0.64, 0, 0.018), k.slab(ZINC, -0.27, 0.27, 0.05, 0.59, 0.018, 0.030, 0.003), k.bolts([(s * 0.285, y + t * 0.285, 0.018) for s in (1, 0, -1) for t in (1, 0, -1) if s or t], (0, 0, 1), 0.014)
    sections = ((0.03, 0.87, RED), (0.87, 1.73, WHITE), (1.73, 2.60, RED))
    for a, b in zip(feet, feet[1:] + feet[:1]):
        out = (a - (0, y, 0)) / r
        for z0, z1, colour in sections:
            k.rod(colour, [a + (0, 0, z0), a + (0, 0, z1)], 0.0190, 16)
            for z in (z0, z1 - 0.010):
                if 0.1 < z < 2.5:
                    k.add(ZINC, moved(turned([(0.018, 0), (0.044, 0), (0.044, 0.0095), (0.018, 0.0095)], 24), a + (0, 0, z)))
            if z0 > 0.1:
                k.bolts([a + (0.033 * math.cos(t), 0.033 * math.sin(t), z0 + 0.0095) for t in np.arange(4) * math.pi / 2 + 0.6], (0, 0, 1), 0.006)
        k.add(GUN, moved(moved(upright([(0.017, 0.030), (0.085, 0.030), (0.085, 0.040), (0.017, 0.135)], 0.004), yaw=math.atan2(-out[1], -out[0])), a), moved(turned([(0, 0), (0.040, 0), (0.040, 0.010), (0, 0.010)], 24), a + (0, 0, 0.030)))
        way = (b - a) / np.linalg.norm(b - a)
        for i in range(6):
            z, colour = 0.12 + 0.415 * i, sections[min(2, int((0.12 + 0.415 * i + 0.2) / 0.867))][2]
            one, two = (a, b) if i % 2 else (b, a)
            s = 1 if i % 2 else -1
            k.rod(colour, [one + s * 0.016 * way + (0, 0, z), two - s * 0.016 * way + (0, 0, z + 0.385)], 0.0078, 9), k.rod(colour, [a + 0.016 * way + (0, 0, z - 0.012), b - 0.016 * way + (0, 0, z - 0.012)], 0.0078, 9)
    for i, (p, q, thick) in enumerate(((-0.030, 0.0, 0.0145), (0.005, 0.012, 0.0145), (0.034, -0.004, 0.0100), (0.012, -0.022, 0.0075))):
        k.rod(RUBBER, hw.hanging([(p - 0.01, y + q + 0.05, 0.05), (p, y + q, 0.55), (p + 0.004 * i, y + q, 1.45), (p, y + q, 2.60)], 5), thick, 12)
    for z in (0.60, 1.05, 1.50, 1.95, 2.40):
        k.slab(ZINC, -0.056, 0.056, y - 0.040, y + 0.034, z - 0.007, z + 0.007, 0.003), k.rod(ZINC, [(0.05, y, z), tuple(feet[1] + (0, 0, z))], 0.004, 7)
    k.slab(PEBBLE_DARK, -0.125, 0.125, y + 0.190, y + 0.275, 1.02, 1.42, 0.004), k.slab(PEBBLE, -0.130, 0.130, y + 0.275, y + 0.292, 1.015, 1.425, 0.005), k.screws([(s * 0.115, y + 0.292, z) for s in (1, -1) for z in (1.030, 1.410)], radius=0.006)
    tri = np.array([(0.055 * math.sin(a), 0.055 * math.cos(a)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)])
    k.add(BLACK, flat(1.10 * tri + (0.0, 1.170), y + 0.2926)), k.add(YELLOW, flat(0.90 * tri + (0.0, 1.170), y + 0.2930)), _flash(k, 0, 1.168, y + 0.2934, 0.34)
    for i, x in enumerate((-0.075, -0.025, 0.025, 0.075)):
        k.have(pilot((LED_GREEN, LED_AMBER, LED_GREEN, LED_RED)[i], 0.0065, i != 3), (x, y + 0.292, 1.340)), _tag(k, x, 1.318, y + 0.292, 0.038, 0.010, i)
    k.add(BLACK, *(moved(turned([(0, 0), (0.017, 0), (0.017, -0.012), (0.012, -0.024), (0, -0.024)][::-1], 14), (x, y + 0.232, 1.02)) for x in (-0.06, 0.0, 0.06))), k.add(RUBBER, *(tube(hw.hanging([(x, y + 0.232, 1.0), (x, y + 0.20, 0.90), (0.4 * x, y + 0.03, 0.80), (0.3 * x, y + 0.02, 0.60)], 5), 0.0075, 8) for x in (-0.06, 0.0, 0.06)))
    # What warns aircraft, taken down with the mast's upper half
    k.add(ZINC, hw.folded([(y + 0.185, 1.800), (y + 0.185, 1.842), (y + 0.315, 1.842)], -0.034, 0.034, 0.003)), k.add(BLACK, moved(turned([(0, 0), (0.050, 0), (0.050, 0.014), (0.042, 0.022), (0, 0.022)], 30), (0, y + 0.262, 1.844)))
    glass = [(0.0400 + 0.0016 * math.cos(math.tau * 7 * t), 0.020 + 0.066 * t) for t in np.linspace(0, 1, 29)]
    k.add(LED_RED._replace(glow=1.1, rough=0.1), moved(lathe([*glass, (0.034, 0.094), (0.020, 0.100), (0, 0.102)], 32), (0, y + 0.262, 1.844)))
    k.glow((0, y + 0.50, 2.02), 0.045, RED_LIGHT, 22000)
    k.add(ZINC, *(_slab(x0, x1, y0, y1, 2.586, 2.600) for x0, x1, y0, y1 in ((-0.30, 0.30, 0.02, 0.08), (-0.30, 0.30, 0.56, 0.62), (-0.30, -0.24, 0.08, 0.56), (0.24, 0.30, 0.08, 0.56))))
    k.solid(-0.28, 0.28, 0.06, 0.62, 0, 2.60)
    return k.piece("mast", 0.64, 0.66)


def _receiver(k: Kit, z, high, y, seed=0) -> None:
    """A front of a rack that finds a station on its lit scale."""
    rng = np.random.default_rng(seed)
    k.slab(HAMMER, -0.300, 0.300, y - 0.020, y, z, z + high, 0.003), k.screws([(s * 0.288, y, q) for s in (1, -1) for q in (z + 0.018, z + high - 0.018)], radius=0.006)
    for s in (1, -1):
        _grip(k, (s * 0.268, y, z + 0.045), (s * 0.268, y, z + high - 0.045), 0.026, 0.0052)
    low, top = z + high - 0.125, z + high - 0.030
    k.slab(BLACK, -0.030, 0.245, y, y + 0.007, low - 0.010, top + 0.010, 0.003), k.add(paint("d99a45", glow=0.42), field(-0.018, 0.233, low, top, y + 0.0074))
    for j in range(3):
        base = low + 0.012 + 0.029 * j
        k.add(INK, field(-0.010, 0.225, base, base + 0.0010, y + 0.0078), *(field(q - 0.0005, q + 0.0005, base, base + (0.0085 if i % 5 == 0 else 0.0045), y + 0.0078) for i, q in enumerate(np.linspace(-0.008, 0.223, 41))), *(letters(str(int(3 + 4 * j + i)), 0.0014, (q, y + 0.0078, base + 0.0145)) for i, q in enumerate(np.linspace(0.195, 0.020, 7))))
    at = float(rng.uniform(0.03, 0.18))
    k.add(RED, field(at - 0.0009, at + 0.0009, low, top, y + 0.0082))
    k.have(knob(0.034, float(rng.uniform(-1, 1))), (0.105, y, z + 0.062)), k.have(meter(0.092, float(rng.uniform(-0.5, 0.3))), (-0.110, y, z + high - 0.072))
    for i, x in enumerate((-0.055, -0.105, -0.155, -0.205)):
        k.have(knob(0.0135, float(rng.uniform(-1.4, 1.4))), (x, y, z + 0.050)), _tag(k, x, z + 0.080, y, 0.040, 0.010, seed + i)
    k.add(HOLE, *(disc(0.0028, (-0.203 + 0.0085 * i + 0.00425 * (j % 2), y + 0.0006, z + high - 0.105 + 0.0075 * j), 7) for i in range(5) for j in range(9)))
    k.have(toggle(True, 1.4), (0.200, y, z + 0.062)), k.have(pilot(LED_GREEN, 0.006), (0.228, y, z + 0.062)), _tag(k, 0.105, z + high - 0.012, y, 0.13, 0.013, text=("SW 80", "HF 120")[seed % 2], board=BRUSHED, ink=INK)


def _sender(k: Kit, z, high, y, seed=0) -> None:
    """One with a round meter, sockets and lamps."""
    k.slab(OLIVE if seed % 2 else PEBBLE, -0.300, 0.300, y - 0.020, y, z, z + high, 0.003), k.screws([(s * 0.288, y, q) for s in (1, -1) for q in (z + 0.018, z + high - 0.018)], radius=0.006)
    m = z + high / 2
    k.have(dial(0.056, 0.7 - 0.5 * (seed % 3), CHROME), (-0.185, y, m)), k.have(knob(0.028, 0.4 * (seed % 4) - 0.6), (-0.050, y, m + 0.012)), _tag(k, -0.050, m - 0.045, y, 0.080, 0.013, seed)
    for i, x in enumerate(np.linspace(0.035, 0.255, 6)):
        k.have(pilot((LED_GREEN, LED_AMBER, LED_RED)[(i + seed) % 3], 0.0072, (i * 7 + seed) % 3 > 0), (x, y, m + 0.048)), _tag(k, x, m + 0.026, y, 0.034, 0.010, i + seed)
        k.add(CHROME, _lay(turned([(0.0045, 0), (0.0095, 0), (0.0095, 0.003), (0.0070, 0.005), (0.0045, 0.005)], 16), (x, y, m - 0.030))), k.add(HOLE, disc(0.0046, (x, y + 0.0008, m - 0.030), 12))
    k.add(CHALK, field(0.025, 0.265, m - 0.0552, m - 0.0540, y + 0.0006), writing(0.10, 0.19, m - 0.070, 0.008, seed, 1.0, y + 0.0006))


def radio_rack(seed=0) -> Piece:
    """Receivers and senders in a rack of sheet metal, cords between their sockets, headphones on a hook."""
    k, w, d, h = Kit(), 0.66, 0.55, 1.86
    y = d - 0.006
    k.slab(GUN, -w / 2, w / 2, 0, d - 0.028, 0.0, h - 0.002), k.slab(BLACK, -w / 2 + 0.028, w / 2 - 0.028, 0.02, d - 0.0275, 0.09, h - 0.03)
    for s in (1, -1):
        k.slab(GUN, *sorted((s * w / 2, s * (w / 2 - 0.026))), d - 0.050, d, 0, h, 0.003)
    k.slab(GUN, -w / 2, w / 2, d - 0.050, d, h - 0.026, h, 0.003), k.slab(GUN, -w / 2 + 0.02, w / 2 - 0.02, d - 0.030, d - 0.004, 0, 0.110), k.add(HOLE, *(field(-0.24, 0.24, q, q + 0.008, d - 0.0034) for q in (0.030, 0.052, 0.074)))
    z = 0.12
    for i, high in enumerate((0.30, 0.22, 0.34, 0.22, 0.30, 0.22)):
        z0, z1 = z + 0.004, z + high - 0.004
        if i == 0:
            k.slab(PEBBLE_DARK, -0.300, 0.300, y - 0.020, y, z0, z1, 0.003), k.screws([(s * 0.288, y, q) for s in (1, -1) for q in (z0 + 0.018, z1 - 0.018)], radius=0.006), _louvres(k, PEBBLE_DARK, -0.22, 0.22, np.arange(z0 + 0.045, z0 + 0.20, 0.036), y, 0.022, 0.012)
            for j, x in enumerate((-0.20, -0.15, -0.10)):
                k.add(BLACK, _lay(turned([(0, 0), (0.013, 0), (0.013, 0.006), (0.009, 0.017), (0, 0.018)], 18), (x, y, z1 - 0.045))), _tag(k, x, z1 - 0.018, y, 0.042, 0.010, j)
            k.have(meter(0.070, 0.2), (0.21, y, z1 - 0.046)), k.have(toggle(True, 2.0), (0.10, y, z1 - 0.045)), k.have(pilot(LED_RED, 0.009), (0.045, y, z1 - 0.045))
        elif i % 2 == 0:
            _receiver(k, z0, z1 - z0, y, seed + i // 2)
        else:
            _sender(k, z0, z1 - z0, y, seed + i)
        z += high
    k.slab(PEBBLE_DARK, -0.300, 0.300, y - 0.020, y, z + 0.004, h - 0.030, 0.003), k.screws([(s * 0.288, y, q) for s in (1, -1) for q in (z + 0.022, h - 0.048)], radius=0.006), _louvres(k, PEBBLE_DARK, 0.02, 0.24, (z + 0.040, z + 0.072), y, 0.020, 0.011), _tag(k, -0.14, z + 0.058, y, 0.19, 0.030, text=("STATION 8", "SHORE")[seed % 2], board=IVORY, ink=INK)
    m1, m2 = 0.12 + 0.30 + 0.11 - 0.030, 0.12 + 0.30 + 0.22 + 0.34 + 0.11 - 0.030  # the rows of sockets
    xs = np.linspace(0.035, 0.255, 6)
    for a, za, b, zb, colour in ((xs[0], m1, xs[3], m1, RED), (xs[1], m1, xs[4], m2, BLACK), (xs[2], m2, xs[5], m2, YELLOW)):
        sag = min(za, zb) - 0.10
        k.rod(colour, hw.hanging([(a, y + 0.004, za), (a, y + 0.028, za - 0.008), ((a + b) / 2, y + 0.034, sag), (b, y + 0.028, zb - 0.008), (b, y + 0.004, zb)], 7), 0.0030, 7), k.add(colour, *(_lay(cylinder(0.0062, 0.011, (0, 0, 0.012), 12), (x, y + 0.002, q)) for x, q in ((a, za), (b, zb))))
    if seed % 2:
        k.rod(ZINC, [(-0.270, y, 1.150), (-0.270, y + 0.018, 1.146), (-0.270, y + 0.022, 1.156)], 0.0030, 7)
        band = [(-0.270 + 0.062 * math.sin(t), y + 0.014, 1.080 + 0.074 * math.cos(t)) for t in np.linspace(-1.9, 1.9, 17)]
        k.add(CHROME, tube(band, 0.0024, 7)), k.add(BLACK, *(moved(turned([(0, 0), (0.030, 0), (0.033, 0.004), (0.030, 0.016), (0.012, 0.022), (0, 0.022)], 26), (-0.270 + s * 0.058, y + 0.014, 1.052), 0, s * math.pi / 2) for s in (1, -1)))
        k.rod(BLACK, hw.hanging([(-0.215, y + 0.014, 1.022), (-0.200, y + 0.018, 0.90), (-0.12, y + 0.020, 0.80), (0.02, y + 0.018, 0.86), (xs[4], y + 0.012, m2 - 0.02), (xs[4], y + 0.004, m2)], 6), 0.0024, 6)
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    k.glow((0.12, d + 0.20, 1.08), 0.035, AMBER_LIGHT, 7000)
    return k.piece("radios", w, d, cut=2.0)


def chart_desk() -> Piece:
    """The map of the ice shelf, with the ways that the snow cat has taken."""
    k, w, d, h = Kit(), 1.50, 0.80, 0.80
    oak = real("oak_veneer_01", "7a5c3e", rough=0.5, wide=0.9, lay="grain")
    k.slab(oak, -w / 2 + 0.03, w / 2 - 0.03, 0.02, d - 0.072, 0.12, h - 0.032), k.slab(BLACK, -w / 2 + 0.08, w / 2 - 0.08, 0.05, d - 0.10, 0, 0.12), k.slab(oak, -w / 2, w / 2, 0, d, h - 0.032, h, 0.004)
    for x0, x1, z0, z1 in ((-w / 2 + 0.03, -w / 2 + 0.056, 0.12, h - 0.032), (w / 2 - 0.056, w / 2 - 0.03, 0.12, h - 0.032), (-w / 2 + 0.056, w / 2 - 0.056, 0.12, 0.150), (-w / 2 + 0.056, w / 2 - 0.056, h - 0.052, h - 0.032)):
        k.slab(oak, x0, x1, d - 0.073, d - 0.050, z0, z1)
    k.add(HOLE, field(-w / 2 + 0.05, w / 2 - 0.05, 0.145, h - 0.05, d - 0.0716))
    edges = np.linspace(0.153, h - 0.055, 7)
    for z0, z1 in zip(edges, edges[1:]):  # shallow drawers for maps
        k.slab(oak, -w / 2 + 0.059, w / 2 - 0.059, d - 0.071, d - 0.051, z0 + 0.0015, z1 - 0.0015)
        m = (z0 + z1) / 2
        for x in (-0.40, 0.40):
            k.add(BRASS, moved(joinery.loft([[(0.045 * p * math.cos(t), 0.020 * p * max(math.sin(t), 0.0), q) for t in np.linspace(0, math.tau, 24, endpoint=False)] for p, q in ((1.0, 0.0), (0.98, 0.012), (0.80, 0.021), (0.45, 0.025))]), (x, d - 0.051, m - 0.018))), k.slab(BRASS, x - 0.052, x + 0.052, d - 0.051, d - 0.0495, m - 0.022, m + 0.014, 0.001)
        k.slab(BRASS, -0.052, 0.052, d - 0.051, d - 0.0495, m - 0.015, m + 0.015), k.add(IVORY, field(-0.046, 0.046, m - 0.0095, m + 0.0115, d - 0.0492)), k.add(INK, writing(-0.038, 0.030, m - 0.003, 0.0080, round(100 * z0), 0.9, d - 0.0489))
    # The map: water, the shelf in steps, a grid, names and the way there and back
    flat_ = lambda mesh, up: moved(mesh, (0, 0, h + up))  # noqa: E731
    lies = lambda x0, x1, y0, y1: sheet((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0))  # noqa: E731
    x, y = np.meshgrid(np.linspace(-0.66, 0.30, 41), np.linspace(0.05, 0.56, 23))
    curl = 0.0010 + 0.010 * np.clip((x - 0.16) / 0.14, 0, 1) ** 2 * np.clip((y - 0.36) / 0.20, 0, 1) ** 1.5 + 0.0006 * humps(np.column_stack([x.ravel(), y.ravel(), 0 * x.ravel()]), 0.12, 2).reshape(x.shape)
    k.have([_cloth(np.dstack([x, y, h + curl]), real("Paper003", "b5c0bd", rough=0.85), (0, 0, 1))])
    tones = [real("Paper003", code, rough=0.85) for code in ("9fb4b8", "b4c2c2", "c6cdc9", "cfd2cb")]
    for i, q in enumerate((1.0, 0.80, 0.58, 0.32)):
        k.add(tones[i], flat_(moved(patch(0.36 * q, 0.175 * q, 5 + (i > 1), 0.0003, 60), (-0.22 + 0.02 * i, 0.30, 0)), 0.0024 + 0.0005 * i))
    line = paint("5c6d74", rough=0.9)
    k.add(line, *(flat_(lies(q - 0.0004, q + 0.0004, 0.075, 0.535), 0.0046) for q in np.arange(-0.62, 0.17, 0.08)), *(flat_(lies(-0.635, 0.180, q - 0.0004, q + 0.0004), 0.0046) for q in np.arange(0.10, 0.52, 0.08)))
    k.add(INK, *(flat_(lies(*q), 0.0047) for q in ((-0.640, 0.185, 0.0705, 0.0725), (-0.640, 0.185, 0.5355, 0.5375), (-0.640, -0.638, 0.0705, 0.5375), (0.183, 0.185, 0.0705, 0.5375))))
    for i, (x, y, wide) in enumerate(((-0.44, 0.22, 0.09), (-0.20, 0.27, 0.14), (-0.02, 0.44, 0.07), (-0.52, 0.45, 0.10), (0.08, 0.16, 0.08))):
        k.add(INK, moved(moved(writing(-wide / 2, wide / 2, 0, 0.0085, i, 1.0), roll=-math.pi / 2), (x, y, h + 0.0049)))
    ink = paint("8c2d22", rough=0.7)
    way = np.array(hw.hanging([(-0.58, 0.12, h + 0.0052), (-0.36, 0.22, h + 0.0052), (-0.22, 0.36, h + 0.0052), (0.02, 0.38, h + 0.0052), (0.12, 0.47, h + 0.0052)], 8))
    k.add(ink, *(tube(way[i : i + 2], 0.0011, 4) for i in range(0, len(way) - 1, 2)))
    for x, y, colour in ((-0.58, 0.12, RED), (0.12, 0.47, RED), (-0.22, 0.36, BLUE)):
        k.rod(CHROME, [(x, y, h + 0.004), (x + 0.003, y + 0.002, h + 0.016)], 0.0006, 5), k.add(colour, ellipsoid((0.0045, 0.0045, 0.0045), (x + 0.0032, y + 0.0022, h + 0.018), 8, 12))
    ruler = moved(prism([(0.17, 0.016), (-0.17, 0.016), (-0.17, -0.016), (0.17, -0.016)], 0, 0.0022), (-0.28, 0.135, h + 0.0050), 0.22)
    k.add(BRUSHED, ruler), k.add(INK, *(moved(moved(lies(q - 0.0003, q + 0.0003, 0.016 - (0.008 if i % 5 == 0 else 0.005), 0.016), (0, 0, 0.0024)), (-0.28, 0.135, h + 0.0050), 0.22) for i, q in enumerate(np.linspace(-0.16, 0.16, 65))))
    k.have(scan("stationery_supplies", (0.17, None, None), only="stationery_supplies_pencil_used", back=False), (0.02, 0.275, h + 0.0055), 0.7)
    k.add(BRASS, moved(turned([(0, 0), (0.022, 0), (0.022, 0.012), (0.018, 0.016), (0.007, 0.018), (0.007, 0.022), (0, 0.024)], 28), (-0.60, 0.50, h + 0.004)), moved(turned([(0, 0), (0.022, 0), (0.022, 0.012), (0.018, 0.016), (0.007, 0.018), (0.007, 0.022), (0, 0.024)], 28), (0.245, 0.095, h + 0.004)))
    # The lamp: two arms with springs
    foot, elbow, head = np.array([0.55, 0.10, h]), np.array([0.555, 0.105, h + 0.365]), np.array([0.385, 0.185, h + 0.462])
    k.add(GUN, moved(turned([(0, 0), (0.028, 0), (0.028, 0.018), (0.014, 0.026), (0.012, 0.044), (0, 0.044)], 28), foot))
    for a, b in ((foot + (0, 0, 0.03), elbow), (elbow, head)):
        side = np.cross(b - a, (0.4, 0.9, 0.0))
        side = 0.0085 * side / np.linalg.norm(side)
        k.rod(BRUSHED, [a + side, b + side], 0.0038, 9), k.rod(BRUSHED, [a - side, b - side], 0.0038, 9)
        t = np.linspace(0.12, 0.42, 90)
        k.rod(CHROME, a + (b - a) * t[:, None] + 0.0042 * np.column_stack([np.cos(110 * math.tau * t / 1.8), np.sin(110 * math.tau * t / 1.8), 0 * t]), 0.0008, 4)
    k.add(BLACK, *(ellipsoid((0.013, 0.013, 0.013), p, 10, 16) for p in (elbow, head)))
    shade = [(0.079, 0.0), (0.0795, 0.004), (0.070, 0.030), (0.046, 0.062), (0.030, 0.072), (0.028, 0.092), (0.0, 0.095)]
    at = dict(at=(0.325, 0.215, h + 0.368), lean=0.22, roll=0.16)
    k.have([Part(lathe(shade, 40), GREEN), Part(ring(0.0794, 0.0018, sides=40, around=7), GREEN), Part(lathe([(q - 0.0018, z - 0.001) for q, z in shade[1:5]][::-1], 40), WHITE), Part(moved(lathe([(0, -0.032), (0.016, -0.029), (0.0255, -0.016), (0.0265, -0.004), (0.020, 0.012), (0.0135, 0.024)], 24), (0, 0, 0.042)), LAMP_WARM), Part(cylinder(0.0140, 0.010, (0, 0, 0.072), 18), BRASS)], **at)
    k.glow((0.30, 0.26, h + 0.32), 0.035, WARM_LIGHT, 15000)
    k.solid(-w / 2, w / 2, 0, d, 0, h)
    k.solid(0.52, 0.58, 0.07, 0.13, h, h + 0.38)
    k.solid(0.24, 0.58, 0.09, 0.30, h + 0.34, h + 0.49)
    k.spot(0.50, d - 0.18, h, "small")
    k.spot(-0.05, d - 0.16, h, "tiny")
    return k.piece("chart desk", w, d, cut=1.4)
