"""What is only seen: the yard of a boarded-up house in a pine forest, on the evening of a Blood Moon, drawn over the plain shapes of env/world.py.

It is a second model beside the one that is simulated, so nothing here can touch, weigh, or block anything, and
a trial gives the same numbers with and without it. Surfaces, trees, and things are scans, see ASSETS.md. The rest
is made by this code. Needs a renderer with real light, which MuJoCo has since version 4.
"""

import functools
import json
import lzma
import math
from pathlib import Path

import mujoco
import numpy as np

from env.layout import CLEAT, CLEAT_OFF, CLIPS, HOME_Y, LEDGE, LEDGE_DEEP, PANEL, PITCH, PLANKS, SHELF, SHELF_HALF, SNAP, TALL, WALL_Y, YARD, boards, stakes

FILES = Path(__file__).resolve().parent / "scenery"
PARTS = json.loads((FILES / "parts.json").read_text(encoding="utf-8")) if (FILES / "parts.json").exists() else {}
SURFACES = ("weathered_brown_planks", "weathered_planks", "rough_wood", "worn_planks", "forest_ground_04", "dirt", "rusty_corrugated_iron", "pine_bark", "rusty_metal_sheet")
SCANS = tuple(dict.fromkeys([*SURFACES, *(look for looks in PARTS.values() for look in looks)]))
# stains on the scanned surfaces: name, scan, color
STAINS = {"boards": ("weathered_brown_planks", ".72 .80 .84 1"), "boards_dark": ("worn_planks", ".60 .66 .70 1"), "boards_grey": ("weathered_planks", ".85 .85 .85 1"),
          "timber": ("rough_wood", ".60 .60 .58 1"), "fresh": ("rough_wood", "1.5 1.28 .92 1"), "siding": ("weathered_planks", ".78 .80 .74 1"), "siding_dark": ("weathered_planks", ".45 .47 .45 1"),
          "iron": ("rusty_corrugated_iron", ".66 .78 .84 1"), "iron_pale": ("rusty_metal_sheet", ".62 .64 .66 1"), "iron_dark": ("rusty_corrugated_iron", ".44 .54 .60 1"),
          "log": ("pine_bark", ".8 .78 .75 1"), "cut": ("rough_wood", "1.3 1.1 .8 1"), "ground": ("forest_ground_04", ".55 .56 .50 1"), "yard": ("dirt", ".74 .74 .72 1")}
PLAIN = ('<material name="shade" rgba=".02 .018 .016 1" roughness="1"/><material name="glass" rgba=".03 .03 .035 1" roughness=".15" metallic="0" specular=".6"/>'
         '<material name="nail" rgba=".30 .28 .26 1" roughness=".55" metallic=".35"/><material name="twine" rgba=".62 .52 .34 1" roughness=".9"/>'
         '<material name="flame" rgba="1 .34 .03 1" emission="1.1"/><material name="ember" rgba="1 .13 .01 1" emission=".8"/><material name="core" rgba="1 .62 .16 1" emission="1.4"/><material name="glow" rgba="1 .72 .35 1" emission="5"/>'
         '<material name="steel_head" rgba=".34 .34 .36 1" roughness=".42" metallic="1"/><material name="moon" rgba="1 .16 .08 1" emission="2.2"/>')
ACROSS = ("weathered_brown_planks",)  # scans whose boards run across the picture
NEEDLES = ("fir_tree_01_twig", "pine_tree_01_twig", "fern_02")
HOUSE = (-0.6, -3.5)  # m, the middle of the front of the house, which looks north into the yard


# --- shapes as (places, normals, places in the picture, faces) --------------
@functools.cache
def scan(name):
    if (FILES / f"{name}.twig").exists():  # needles: they are lit as if they looked up and out of the tree, because light shines through them
        raw = lzma.decompress((FILES / f"{name}.twig").read_bytes())
        a, f = np.frombuffer(raw, "<i4", 2)
        v = np.frombuffer(raw, "<f4", 3 * a, 8).reshape(-1, 3)
        n = np.column_stack([v[:, :2] / np.maximum(np.linalg.norm(v[:, :2], axis=1, keepdims=True), 1e-6) * .5, np.full(a, .75)])
        return v, n / np.linalg.norm(n, axis=1, keepdims=True), np.frombuffer(raw, "<f2", 2 * a, 8 + 12 * a).reshape(-1, 2).astype(np.float32), np.frombuffer(raw, "<i4", 3 * f, 8 + 16 * a).reshape(-1, 3)
    raw = (FILES / f"{name}.msh").read_bytes()
    a, b, c, f = np.frombuffer(raw, "<i4", 4)
    flat = np.frombuffer(raw, "<f4", 3 * a + 3 * b + 2 * c, 16)
    return flat[:3 * a].reshape(-1, 3), flat[3 * a:3 * (a + b)].reshape(-1, 3), flat[3 * (a + b):].reshape(-1, 2), np.frombuffer(raw, "<i4", 3 * f, 16 + 4 * len(flat)).reshape(-1, 3)


def scans(name):
    """All parts of a scan with the picture of each. Needles are lit as if they looked up, because light shines through them."""
    out = []
    for k, look in enumerate(PARTS[name]):
        v, n, t, f = scan(f"{name}_{k}")
        if look == "fern_02":
            n = np.where(n[:, 2:] < 0, -n, n) * .45 + [0, 0, .75]
            n = n / np.linalg.norm(n, axis=1, keepdims=True)
        if not look.endswith("_glass"):  # the panes of the lantern are left out, so that its flame is seen
            out.append((look, (v, n, t, f)))
    return out


def both(part):
    """A thin shape that is seen from both sides."""
    v, n, t, f = part
    return join([part, (v, -n, t, f[:, ::-1])])


def spin(x=0.0, y=0.0, z=0.0):
    (cx, sx), (cy, sy), (cz, sz) = ((math.cos(a), math.sin(a)) for a in (x, y, z))
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


def put(part, pos, turn=np.eye(3), size=1.0):
    v, n, t, f = part
    return v * size @ turn.T + np.array(pos), n @ turn.T, t, f


def join(parts):
    at, out = 0, [[], [], [], []]
    for v, n, t, f in parts:
        for store, a in zip(out, (v, n, t, f + at)):
            store.append(a)
        at += len(v)
    return tuple(np.concatenate(a) for a in out)


def many(part, pos, angles, sizes):
    """One shape at many places at once."""
    v, n, t, f = part
    c, s = np.cos(angles)[:, None], np.sin(angles)[:, None]
    flat = lambda a: np.stack([c * a[:, 0] - s * a[:, 1], s * a[:, 0] + c * a[:, 1], np.broadcast_to(a[:, 2], (len(angles), len(a)))], 2)
    k = len(angles)
    return ((flat(v) * sizes[:, None, None] + pos[:, None]).reshape(-1, 3), flat(n).reshape(-1, 3), np.tile(t, (k, 1)),
            (f[None] + len(v) * np.arange(k)[:, None, None]).reshape(-1, 3))


def block(half, r=.004, scale=1.0, shift=(0, 0)):
    """A box with round edges. The grain of the picture runs along its longest side."""
    half, parts = np.array(half, float), []
    r = min(r, half.min() * .9)
    long = int(half.argmax())
    for axis in range(3):
        a, b = [k for k in range(3) if k != axis]
        if b == long:
            a, b = b, a
        steps = lambda h: np.concatenate([-h + r * np.array([0, .3, .6, 1]), h - r * np.array([1, .6, .3, 0])])
        u, w = np.meshgrid(steps(half[a]), steps(half[b]), indexing="ij")
        for side in (-1, 1):
            p = np.zeros((*u.shape, 3))
            p[..., axis], p[..., a], p[..., b] = side * half[axis], u, w
            inner = np.clip(p, -(half - r), half - r)
            n = (p - inner) / np.linalg.norm(p - inner, axis=2, keepdims=True)
            k = np.arange(u.size).reshape(u.shape)
            f = np.concatenate([np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:]], 2).reshape(-1, 3), np.stack([k[:-1, :-1], k[1:, 1:], k[:-1, 1:]], 2).reshape(-1, 3)])
            e = np.zeros(3); e[a] = 1; g = np.zeros(3); g[b] = 1
            if np.cross(e, g)[axis] * side < 0:
                f = f[:, ::-1]
            parts.append(((inner + r * n).reshape(-1, 3), n.reshape(-1, 3), np.stack([w, u], 2).reshape(-1, 2) * scale + np.array(shift), f))
    return join(parts)


def torn(west, east, edges, rng, thick=.011, scale=.75):
    """A board of the wall, seen from the yard, with the strips of its lower and upper edge. An edge above the ground and below the top is broken, with splinters."""
    x = np.linspace(west + .004, east - .004, 30)
    each = (east - west) / len(edges)
    at = np.clip(((x - west) / each).astype(int), 0, len(edges) - 1)
    low, high = np.array([edges[k][0] for k in at]), np.array([edges[k][1] for k in at])
    if low.max() > .1:
        low = low - np.abs(rng.normal(0, .006, len(x)))
    if high.min() < TALL[0] - .05:
        high = high + np.abs(rng.normal(0, .006, len(x)))
    shift, parts = rng.uniform(0, 1, 2), []

    def wall(a, b, normal):
        """A strip of faces between two lines of points."""
        k, m = len(a), np.arange(len(a) - 1)
        v = np.concatenate([a, b])
        f = np.concatenate([np.stack([m, m + 1, m + 1 + k], 1), np.stack([m, m + 1 + k, m + k], 1)])
        first = v[f[0]]
        if np.cross(first[1] - first[0], first[2] - first[0]) @ np.array(normal, float) < 0:
            f = f[:, ::-1]
        parts.append((v, np.tile(np.array(normal, float), (2 * k, 1)), np.stack([v[:, 0] + v[:, 1], v[:, 2]], 1) * scale + shift, f))
    line = lambda y, z: np.stack([x, np.full(len(x), y), z], 1)
    for side in (-1, 1):
        wall(line(side * thick, low), line(side * thick, high), (0, side, 0))
    wall(line(-thick, high), line(thick, high), (0, 0, 1))
    wall(line(-thick, low), line(thick, low), (0, 0, -1))
    for end, normal in ((0, -1), (-1, 1)):
        a = np.array([[x[end], -thick, low[end]], [x[end], -thick, high[end]]])
        wall(a, a + [0, 2 * thick, 0], (normal, 0, 0))
    return join(parts)


def tube(line, radii, around=20, scale=1.0, closed=True):
    """A round pipe along a line, with a radius at each of its points."""
    line, radii = np.array(line, float), np.broadcast_to(np.array(radii, float), len(line))
    way = np.gradient(line, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    side = np.cross(way[0], [0, 1, 0] if abs(way[0][1]) < .9 else [1, 0, 0])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    a = np.linspace(0, 2 * math.pi, around + 1)
    v, n, t = [], [], []
    for p, d, r, s in zip(line, way, radii, far):
        side = side - d * (side @ d); side /= np.linalg.norm(side)
        ring = np.cos(a)[:, None] * side + np.sin(a)[:, None] * np.cross(d, side)
        v.append(p + r * ring); n.append(ring); t.append(np.stack([a / (2 * math.pi) * max(radii.max() * 6.3 * scale, .01), np.full(len(a), s * scale)], 1))
    k = np.arange(len(line) * (around + 1)).reshape(len(line), -1)
    f = np.concatenate([np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:]], 2).reshape(-1, 3), np.stack([k[:-1, :-1], k[1:, 1:], k[1:, :-1]], 2).reshape(-1, 3)])
    parts = [(np.concatenate(v), np.concatenate(n), np.concatenate(t), f)]
    if closed:
        for end, sign in ((0, -1), (-1, 1)):
            ring = v[end][:-1]
            c = np.vstack([line[end], ring])
            k = np.arange(around)
            f = np.stack([np.zeros(around, int), 1 + k, 1 + (k + 1) % around], 1)
            parts.append((c, np.tile(way[end] * sign, (len(c), 1)), (c - line[end])[:, :2] * scale, f if sign > 0 else f[:, ::-1]))
    return join(parts)


def bend(points, steps=8):
    """A smooth line through points."""
    p = np.array(points, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for k in range(1, len(p) - 2):
        for s in np.linspace(0, 1, steps, endpoint=False):
            out.append(.5 * (2 * p[k] + (p[k + 1] - p[k - 1]) * s + (2 * p[k - 1] - 5 * p[k] + 4 * p[k + 1] - p[k + 2]) * s**2 + (3 * p[k] - p[k - 1] - 3 * p[k + 1] + p[k + 2]) * s**3))
    return np.array([*out, p[-2]])


class Noise:
    """Smooth hills between -1 and 1, the same on every machine."""
    def __init__(self, seed):
        self.grid = np.random.default_rng(seed).uniform(-1, 1, (64, 64))

    def __call__(self, x, y, size):
        x, y = np.asarray(x) / size, np.asarray(y) / size
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        u, v = x - i, y - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        g = lambda a, b: self.grid[a % 64, b % 64]
        return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v


NOISE = Noise(5)


def sheet(x, y, height, scale):
    """Ground over a grid of places, where `height(x, y)` says how high it is."""
    gx, gy = np.meshgrid(x, y, indexing="ij")
    z = height(gx, gy)
    e = .004
    n = np.stack([-(height(gx + e, gy) - height(gx - e, gy)) / (2 * e), -(height(gx, gy + e) - height(gx, gy - e)) / (2 * e), np.ones_like(z)], 2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    k = np.arange(z.size).reshape(z.shape)
    f = np.concatenate([np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:]], 2).reshape(-1, 3), np.stack([k[:-1, :-1], k[1:, 1:], k[:-1, 1:]], 2).reshape(-1, 3)])
    return np.stack([gx, gy, z], 2).reshape(-1, 3), n.reshape(-1, 3), np.stack([gx, gy], 2).reshape(-1, 2) * scale, f


# --- the yard ------------------------------------------------------------------
# the camera: soft shadows, dark places where things touch, and the colors of film
CAMERA = {"shadows.type": 2, "ao.enabled": 1, "ao.type": 2, "ao.radius": .45, "ao.power": 1.5, "ao.strength": 1, "ao.quality": 3, "ao.low_pass_filter": 2, "ao.upsampling": 2, "ao.bent_normals": 1,
          "cg.tone_mapping": 4, "cg.exposure": 1.0, "cg.contrast": 1.2, "cg.saturation": .88, "cg.temperature": .0, "bloom.enabled": 1, "bloom.strength": .12, "aa.fxaa": 1}
# lamps: name, place, color, and brightness
LAMPS = []


def rect(x, y, left, right, front, back):
    """Meters inside a rectangle, and negative outside."""
    return np.minimum(np.minimum(x - left, right - x), np.minimum(y - front, back - y))


def corrugated(wide, high, pitch=.076, deep=.009, scale=1.0):
    """A sheet of corrugated iron that stands upright, its face to the south."""
    part = sheet(np.arange(-wide, wide + .001, pitch / 8), np.array([-high, high]), lambda x, y: deep * np.sin(2 * math.pi * x / pitch), scale)
    return both(put(part, (0, 0, 0), spin(x=math.pi / 2)))


def spike(a, b, thick, tip=.28):
    """A log from a to b that ends in a point."""
    a, b = np.array(a, float), np.array(b, float)
    way = (b - a) / np.linalg.norm(b - a)
    line = [a, a + (b - a) * .5, b - way * tip, b - way * tip * .5, b]
    return tube(line, [thick, thick, thick * .95, thick * .55, .004], 12, 2.2), tube([b - way * tip * 1.02, b - way * tip * .5, b], [thick * .97, thick * .56, .005], 12, 3, closed=False)


class Yard:
    """Collects shapes by material, and turns them into the model that is drawn."""
    def __init__(self, lay):
        self.shapes, self.moving, self.lamps, self.lay, self.frame = {}, {}, [], lay, None
        self.rest = {}  # name of a part that can come off the wall: where it is while the wall stands
        self.kinds, self.placed = {}, []  # shapes that stand at many places, such as trees, and where
        self.solid = []  # what can be touched of all this, as plain shapes: pilot/solids.py writes them into env/solids.py for the simulated world
        self.ground()
        for k, part in enumerate((self.wall, self.stakes, self.sides, self.house, self.store, self.things, self.forest)):
            part(np.random.default_rng([7, k]))  # each has its own numbers, so that the yard is the same whatever the wall looks like

    def add(self, material, *parts):
        if self.frame is not None:
            parts = [put(p, self.frame[1], self.frame[0]) for p in parts]
        if STAINS.get(material, ("",))[0] in ACROSS:
            parts = [(v, n, t[:, ::-1], f) for v, n, t, f in parts]
        self.shapes.setdefault(material, []).extend(parts)

    def loose(self, name, material, pos, *parts):
        """Shapes of one thing that can come off: their places are seen from `pos`."""
        if STAINS.get(material, ("",))[0] in ACROSS:
            parts = [(v, n, t[:, ::-1], f) for v, n, t, f in parts]
        self.moving.setdefault(name, {}).setdefault(material, []).extend(put(p, -np.array(pos, float)) for p in parts)
        self.rest[name] = tuple(float(q) for q in pos)

    def thing(self, name, pos, turn=np.eye(3), size=1.0):
        for look, part in scans(name):
            self.add(look, put(part, pos, turn, size))
        v = np.concatenate([part[0] for _, part in scans(name)]) * size
        low, high = v.min(0), v.max(0)
        if name in ("barrel_stove", "barrel_03"):
            self.hard("cylinder", (float((high - low)[:2].max() / 2), float(high[2] / 2)), np.array(pos) + [0, 0, high[2] / 2])
        else:
            self.hard("box", (high - low) / 2, np.array(pos) + turn @ ((high + low) / 2), turn)

    def hard(self, kind, size, pos, turn=np.eye(3), ends=None):
        """Something that can be touched: a box or a cylinder by half its size, or a capsule by its radius and its two ends."""
        if self.frame is not None:
            pos, turn = self.frame[0] @ np.array(pos) + self.frame[1], self.frame[0] @ turn
        self.solid.append({"kind": kind, "size": [round(float(s), 4) for s in np.atleast_1d(size)], "pos": [round(float(p), 4) for p in pos],
                           "axes": [round(float(a), 5) for a in (*turn[:, 0], *turn[:, 1])], **({"ends": [round(float(e), 4) for e in ends]} if ends is not None else {})})

    def place(self, name, pos, angle):
        """A scan that is drawn at many places from one copy."""
        for k, (look, part) in enumerate(scans(name)):
            self.kinds[f"{name}_{k}"] = look, part
            self.placed.append((f"{name}_{k}", pos, angle))

    def planks(self, material, rng, half, pos, turn=np.eye(3), gap=.004, wide=.125):
        """Boards side by side along the second side of a panel, each a little different."""
        long, width, thick = half
        count = max(1, round(2 * width / wide))
        each = width / count
        for k in range(count):
            at = np.array([rng.normal(0, .004), -width + each * (2 * k + 1), rng.normal(0, .0015)])
            self.add(material, put(block((long, each - gap / 2, thick), .004, .8, rng.uniform(0, 1, 2)), np.array(pos) + turn @ at, turn @ spin(rng.normal(0, .008))))

    # --- the ground -------------------------------------------------------------
    def trodden(self, x, y):
        """Bare earth where people walk: the yard between the wall and the house."""
        west, east, south, north = YARD
        return rect(x, y, west - .1, east + .1, HOUSE[1] + 1.0, north + .25) + .35 * NOISE(x, y, .9) + .12 * NOISE(x, y, .23) + .04 * NOISE(x, y, .06)

    def hills(self, x, y):
        west, east, south, north = YARD
        out = np.clip(-rect(x, y, west - .4, east + .4, HOUSE[1] - 6, north + .5) / 2.5, 0, 1)
        far = np.hypot(x, y - 1)
        return -.006 + out * (.13 * NOISE(x, y, 4.2) + .05 * NOISE(x + 5, y, 1.1) + .012 * NOISE(x, y, .3)) + .0035 * np.clip(far - 11, 0, None) ** 1.75

    def ground(self):
        far = np.arange(-60, 60.01, .3)
        self.add("ground", sheet(far, far, self.hills, .42))
        west, east, south, north = YARD
        v, n, t, f = sheet(np.arange(west - 1.2, east + 1.2, .03), np.arange(HOUSE[1] - .2, north + 1.0, .03),
                           lambda x, y: np.clip(self.trodden(x, y) * .10, -.03, .0005) + .0012 * NOISE(x, y, .05) + .0015 * NOISE(x, y, .6) - .001, .6)
        self.add("yard", (v, n, t, f[v[f].reshape(-1, 3, 3)[:, :, 2].max(1) > -.02]))

    # --- the wall that is repaired ------------------------------------------------
    def wall(self, rng):
        """Boards on the yard side of a frame of posts and rails, in blocks of 1 m. Each damaged block has a hole of its own shape, and under it a ledge, onto which the robot sets a panel."""
        lay, behind = self.lay, WALL_Y + .022
        west, east = YARD[0] - .28, YARD[1] + .28
        first, last = lay["modules"][0] - PITCH / 2, lay["modules"][-1] + PITCH / 2
        looks = ("boards", "boards", "boards_dark", "boards_grey")
        for x in (west + .05, *np.arange(first, last + .01, PITCH), east - .05):  # posts
            self.add("timber", put(block((.055, .05, .96 + rng.uniform(-.03, .05)), .008, .7, rng.uniform(0, 1, 2)), (x, behind + .05, .95), spin(*rng.normal(0, .008, 2), rng.normal(0, .03))))
        spans = [(west, first, None), *((x - PITCH / 2, x + PITCH / 2, lay["damaged"].index(k) if k in lay["damaged"] else None) for k, x in enumerate(lay["modules"])), (last, east, None)]
        for a, b, n in spans:
            for m, z in enumerate((.30, 1.38)):
                rail = put(block(((b - a) / 2 - .055, .025, .045), .006, .7, rng.uniform(0, 1, 2)), ((a + b) / 2, behind + .026, z))
                if n is None:
                    self.add("timber", rail)
                else:
                    self.loose(f"rail{n}_{m}", "timber", ((a + b) / 2, behind + .026, z), rail)
            if n is None:
                count = round((b - a) / (PITCH / PLANKS))
                for j in range(count):
                    half, high = (b - a) / count / 2, rng.uniform(*TALL)
                    self.add(looks[rng.integers(4)], put(block((half - .004, .011, high / 2), .004, .75, rng.uniform(0, 1, 2)), (a + half * (2 * j + 1), WALL_Y + .011 + rng.normal(0, .0008), high / 2 + .015), spin(y=rng.normal(0, .004))))
                for x in np.arange(a + .0625, b, .125):  # nails on the rails
                    for z in (.30, 1.38):
                        self.add("nail", put(block((.005, .0015, .005), .001), (x + rng.normal(0, .012), WALL_Y - .001, z + rng.normal(0, .01))))
                if b - a == PITCH and rng.random() < .35:  # a sheet of iron nailed over a block that was mended before
                    self.add(("iron", "iron_pale")[rng.integers(2)], put(corrugated(.40, .42, scale=1.3), ((a + b) / 2 + rng.normal(0, .02), WALL_Y - .010, rng.uniform(.8, 1.1)), spin(y=rng.normal(0, .03))))
                continue
            look = {}
            for name, x0, x1, edges in boards(lay, n):
                j = name.split("_")[1][0]
                look.setdefault(j, looks[rng.integers(4)])
                low, high = min(q[0] for q in edges), max(q[1] for q in edges)
                at = ((x0 + x1) / 2, WALL_Y + .011, (low + high) / 2)
                self.loose(f"board{name}", look[j], at, put(torn(x0, x1, edges, rng), (0, WALL_Y + .011, 0)))
            self.ledge(n, (a + b) / 2, rng)

    def ledge(self, n, x, rng):
        """The beam under a hole with a steel plate on it, and the two sprung clips over it. All of it comes off with the wall."""
        a, c, name, at = PANEL[0] + .024, PANEL[2], f"shelf{n}", (x, WALL_Y - LEDGE_DEEP / 2, LEDGE - .03)
        self.loose(name, "timber", at, put(block((a, LEDGE_DEEP / 2, .03), .004, .8, rng.uniform(0, 1, 2)), (x, WALL_Y - LEDGE_DEEP / 2, LEDGE - .035)))
        steel = [put(block((a, LEDGE_DEEP / 2, .0025), .001), (x, WALL_Y - LEDGE_DEEP / 2, LEDGE - .0025))]
        top, nose = LEDGE + 2 * c, HOME_Y - PANEL[1] - SNAP
        for s in (-1, 1):
            steel.append(put(block((.003, LEDGE_DEEP / 2, .012), .001), (x + s * (a - .003), WALL_Y - LEDGE_DEEP / 2, LEDGE + .012)))
            steel.append(put(block((.014, .002, .035), .001), (x + s * CLIPS, WALL_Y - .002, top + .045)))  # a clip: a plate on the wall, and the leaf that springs the round end
            steel.append(put(block((.008, .0012, .018), .0005), (x + s * CLIPS, (HOME_Y + nose) / 2, top + .022), spin(x=-.75)))
            steel.append(tube([(x + s * CLIPS - .016, nose, top + .003), (x + s * CLIPS + .016, nose, top + .003)], .006, 10, 1))
        self.loose(name, "nail", at, *steel)

    def stakes(self, rng):
        """Sharpened logs outside the wall, as players set wood spikes around a base. Where the last horde came through, only stumps are left."""
        for a, b, thick in stakes(self.lay):
            body, tip = spike(a, b, thick)
            self.add("log", body)
            self.add("cut", tip)
        for k, x in enumerate(self.lay["modules"]):
            if k in self.lay["damaged"]:
                for _ in range(2):  # splintered stumps, flat on the ground
                    p = np.array([x + rng.uniform(-.35, .35), WALL_Y + rng.uniform(1.0, 2.2), .035])
                    turn = rng.uniform(0, 6.28)
                    self.add("log", tube([p, p + [.34 * math.cos(turn), .34 * math.sin(turn), .0]], [.045, .03], 10, 2.2))
            else:
                self.add("log", tube([(x - .48, WALL_Y + 1.03, .52), (x + .48, WALL_Y + 1.03, .52)], .045, 12, 2.2))

    def sides(self, rng):
        """The other sides of the yard: sheets of iron and old boards on posts, from the wall to the house, with a barred gate beside the house. So the yard is closed."""
        west, east, _, north = YARD
        hx, hy = HOUSE
        back = hy - .25  # the fences meet the sides of the house here
        for start, heading, long, gate in (((west - .28, back), math.pi / 2, north + .05 - back, None), ((east + .28, north + .05), -math.pi / 2, north + .05 - back, None),
                                           ((hx - 3.55, back), math.pi, hx - 3.55 - (west - .28), None), ((east + .28, back), math.pi, east + .28 - (hx + 3.55), .55)):
            turn = spin(z=heading)
            origin = np.array([*start, 0.0])
            at = lambda x, y, z: origin + turn @ np.array([x, y, z])  # x along the fence, y away from the yard
            self.hard("box", (long / 2 + .05, .06, .95), at(long / 2, .04, .95), turn)
            x = 0.0
            while x < long - .05:
                here = gate is not None and abs(x - gate) < .01
                wide = 1.5 if here else min(rng.uniform(.95, 1.25), long - x)
                wide = gate - x if gate is not None and x < gate - .01 else wide
                wide = long - x if long - x - wide < .35 else wide
                self.add("timber", put(block((.05, .05, 1.0 + rng.uniform(-.05, .08)), .008, .7, rng.uniform(0, 1, 2)), at(x, .07, .98), turn @ spin(*rng.normal(0, .012, 2))))
                mid = x + wide / 2
                if here:  # a gate of two leaves, with a beam across it
                    for j in range(round(wide / .125)):
                        self.add("boards_dark", put(block((.060, .012, .86), .004, .75, rng.uniform(0, 1, 2)), at(x + .0625 + .125 * j, 0, .90), turn))
                    for z in (.35, 1.45):
                        self.add("timber", put(block((wide / 2 - .02, .018, .05), .006, .7, rng.uniform(0, 1, 2)), at(mid, -.03, z), turn))
                    self.add("timber", put(block((wide / 2 + .12, .035, .055), .008, .7, rng.uniform(0, 1, 2)), at(mid, -.085, .92), turn))
                    self.hard("box", (wide / 2 + .12, .04, .06), at(mid, -.085, .92), turn)
                    for s in (-1, 1):
                        self.add("nail", put(block((.02, .05, .07), .003), at(mid + s * (wide / 2 - .1), -.075, .91), turn))
                        self.add("nail", put(block((.10, .004, .02), .001), at(mid + s * (wide / 2 - .12), -.05, 1.45), turn))
                elif rng.random() < .55:
                    self.add(("iron", "iron_pale", "iron_dark")[rng.integers(3)], put(corrugated(wide / 2 + .03, rng.uniform(.86, .95), scale=1.2), at(mid, 0, .95 + rng.normal(0, .02)), turn @ spin(y=rng.normal(0, .012))))
                else:
                    count = max(1, round(wide / .125))
                    for j in range(count):
                        high = rng.uniform(1.6, 1.9)
                        self.add(("boards", "boards_dark", "boards_grey")[rng.integers(3)], put(block((wide / count / 2 - .003, .011, high / 2), .004, .75, rng.uniform(0, 1, 2)), at(x + wide / count * (j + .5), 0, high / 2 + .01), turn @ spin(y=rng.normal(0, .006))))
                if not here:
                    for z in (.35, 1.40):
                        self.add("timber", put(block((wide / 2, .025, .04), .006, .7, rng.uniform(0, 1, 2)), at(mid, .035, z), turn))
                x += wide
            self.add("timber", put(block((.05, .05, 1.0), .008, .7, rng.uniform(0, 1, 2)), at(long, .07, .98), turn))

    # --- the house ---------------------------------------------------------------
    def house(self, rng):
        """A boarded-up house south of the yard, of our own design: siding, a roof of rusty iron, planks nailed over the windows, and a porch."""
        self.frame = (spin(z=math.pi), np.array([HOUSE[0], HOUSE[1], 0]))  # built with its front to the south, then turned round
        wide, deep, low, high, ridge = 3.6, 5.2, .36, 2.85, 4.5
        self.add("timber", put(block((wide + .03, deep / 2 + .03, low / 2), .02, .6), (0, deep / 2, low / 2 - .02)))
        self.add("shade", put(block((wide - .05, deep / 2 - .05, (high - low) / 2), .01), (0, deep / 2, (high + low) / 2)))
        self.hard("box", (wide + .1, deep / 2 + .1, high / 2), (0, deep / 2, high / 2))
        self.hard("box", (1.5, .62, low / 2), (0, -.68, low / 2 - .02))  # the porch, its steps, its posts, and its roof
        for y, z in ((-1.46, .2), (-1.72, .09)):
            self.hard("box", (.6, .13, z / 2 + .01), (0, y, z / 2 + .01))
        for x in (-1.42, 1.42):
            self.hard("box", (.05, .05, 1.17), (x, -1.25, 1.15))
        holes = [(-2.1, 1.62, .42, .52), (2.1, 1.62, .42, .52), (0, 1.39, .46, 1.0)]  # windows and the door: middle, half size
        z = low
        while z < high - .01:  # overlapping boards, cut at the holes
            spans = [(-wide - .02, wide + .02)]
            for hx, hz, hw, hh in holes:
                if abs(z + .07 - hz) < hh + .05:
                    spans = [q for a, b in spans for q in ((a, min(b, hx - hw)), (max(a, hx + hw), b)) if q[1] - q[0] > .03]
            look = "siding" if rng.random() < .8 else "siding_dark"
            for a, b in spans:
                self.add(look, put(block(((b - a) / 2, .078, .011), .003, .55, rng.uniform(0, 1, 2)), ((a + b) / 2, -.012, z + .07), spin(x=math.pi / 2 - .10)))
            for s in (-1, 1):
                self.add(look, put(block((deep / 2, .078, .011), .003, .55, rng.uniform(0, 1, 2)), (s * (wide + .012), deep / 2, z + .07), spin(z=s * math.pi / 2) @ spin(x=math.pi / 2 - .10)))
            z += .14
        for s in (-1, 1):
            self.add("boards_grey", put(block((.055, .055, (high - low) / 2 + .02), .006, .7, rng.uniform(0, 1, 2)), (s * (wide + .02), -.02, (high + low) / 2)))
        for hx, hz, hw, hh in holes:  # frames, glass, the door, and the planks that shut them
            for s in (-1, 1):
                self.add("boards_grey", put(block((.05, .024, hh + .05), .005, .8, rng.uniform(0, 1, 2)), (hx + s * (hw + .02), -.05, hz)))
                self.add("boards_grey", put(block((hw + .10, .03, .05), .005, .8, rng.uniform(0, 1, 2)), (hx, -.056, hz + s * (hh + .03))))
            if hh > .8:
                for k in range(5):
                    self.add("boards_dark", put(block((hw / 5 - .002, .02, hh), .004, .7, rng.uniform(0, 1, 2)), (hx - hw + hw / 5 * (2 * k + 1), -.005, hz)))
                for dz in (-.45, .15, .6):
                    self.add("boards", put(block((hw + .22, .013, .06), .004, .7, rng.uniform(0, 1, 2)), (hx + rng.normal(0, .03), -.085, hz + dz), spin(y=rng.normal(0, .07))))
            else:
                self.add("glass", put(block((hw, .004, hh), .001), (hx, -.004, hz)))
                for dz in np.linspace(-hh + .12, hh - .12, 4):
                    self.add(("boards", "boards_dark")[rng.integers(2)], put(block((hw + rng.uniform(.12, .25), .012, rng.uniform(.05, .065)), .004, .7, rng.uniform(0, 1, 2)), (hx + rng.normal(0, .04), -.082, hz + dz + rng.normal(0, .02)), spin(y=rng.normal(0, .13))))
        # the gable roof with the ridge along the front, of corrugated iron on boards, and a flatter roof over the porch
        over = .3
        for (ya, za), (yb, zb) in (((-over, high - .1), (deep / 2, ridge)), ((deep + over, high - .1), (deep / 2, ridge)), ((-1.45, 2.32), (.02, 2.72))):
            long = math.hypot(yb - ya, zb - za)
            turn = spin(x=math.atan2(zb - za, yb - ya)) if yb > ya else spin(z=math.pi) @ spin(x=math.atan2(zb - za, ya - yb))
            span = wide + .3 if za > 2.5 else 1.5
            mid = np.array([0, (ya + yb) / 2, (za + zb) / 2])
            self.add("boards_grey", put(block((span, long / 2, .012), .003, .7), mid - [0, 0, .014], turn))
            self.hard("box", (span, long / 2, .03), mid, turn)
            x = -span
            while x < span - .05:
                w = min(rng.uniform(.8, .95), span - x)
                part = put(corrugated(w / 2 + .03, long / 2 + .02, scale=1.1), (0, 0, 0), spin(x=-math.pi / 2))
                self.add(("iron", "iron_dark", "iron_pale")[rng.integers(3)], put(part, mid + [x + w / 2, 0, 0] + turn @ np.array([0, 0, .012 + rng.uniform(0, .006)]), turn @ spin(z=rng.normal(0, .012))))
                x += w
        for s in (-1, 1):  # the gables
            for z in np.arange(high, ridge - .1, .14):
                half = deep / 2 * (ridge - z - .07) / (ridge - high)
                self.add("siding", put(block((half, .078, .011), .003, .55, rng.uniform(0, 1, 2)), (s * (wide + .012), deep / 2, z + .07), spin(z=s * math.pi / 2) @ spin(x=math.pi / 2 - .10)))
        # the porch
        self.planks("boards_grey", rng, (1.5, .62, .016), (0, -.68, low - .04))
        for x in (-1.42, 1.42):
            self.add("timber", put(block((.05, .05, 1.0), .008, .7, rng.uniform(0, 1, 2)), (x, -1.25, 1.32)))
            self.add("timber", put(block((.05, .05, .17), .008, .7), (x, -1.25, .15)))
        self.add("timber", put(block((1.5, .045, .055), .006, .7), (0, -1.25, 2.30)))
        for k, (y, z) in enumerate(((-1.46, .2), (-1.72, .09))):
            self.add("boards_grey", put(block((.6, .13, .02), .006, .7, rng.uniform(0, 1, 2)), (0, y, z)), put(block((.6, .012, z / 2), .004, .7), (0, y - .11, z / 2 - .01)))
        self.frame = None
        self.lamp("porch", (HOUSE[0] + 1.42, HOUSE[1] + 1.12, 1.78), rng, hang=2.25)

    # --- things --------------------------------------------------------------------
    def lamp(self, name, pos, rng, hang=None):
        """A lantern with a flame in it. With `hang` it hangs on a hook at this height."""
        x, y, z = pos
        self.thing("wooden_lantern_01", (x, y, z), spin(z=rng.uniform(0, 6.28)))
        self.add("glow", tube([(x, y, z + .09), (x, y, z + .13), (x, y, z + .19)], [.022, .028, .004], 10, 1))
        if hang:
            self.add("nail", tube([(x, y, z + .36), (x, y, hang)], .004, 6, 1))
        self.lamps.append((name, (x, y, z + .15), "1 .62 .28", 2600))

    def store(self, rng):
        """The chest that holds the wood: boards on corner posts. The panels stand on its lid."""
        (x, y), (half, side), tall = self.lay["store"], SHELF_HALF, SHELF
        self.planks("boards", rng, (half, side, .011), (x, y, tall - .011))
        for s in (-1, 1):
            self.planks("boards", rng, (half - .004, tall / 2 - .016, .0105), (x, y + s * (side - .0105), tall / 2 - .012), spin(x=math.pi / 2))
            self.planks("boards", rng, (side - .004, tall / 2 - .016, .0105), (x + s * (half - .0105), y, tall / 2 - .012), spin(z=math.pi / 2) @ spin(x=math.pi / 2))
            for t in (-1, 1):
                self.add("boards_dark", put(block((.022, .022, tall / 2 - .012), .004, .8, rng.uniform(0, 1, 2)), (x + s * (half - .022), y + t * (side - .022), tall / 2 - .012)))
            for z in (.06, tall - .07):
                self.add("nail", put(block((.012, .0012, .03), .0005, 2), (x + s * (half - .06), y - side - .0006, z)), put(block((.012, .0012, .03), .0005, 2), (x + s * (half - .06), y + side + .0006, z)))

    def things(self, rng):
        west, east, south, north = YARD
        hx, hy = HOUSE
        fire = (east - .45, .9)
        self.thing("barrel_stove", (*fire, 0), spin(z=1.1))
        dance = np.random.default_rng(7)
        for k in range(44):  # flames: thin tongues, the bright and short ones in the middle
            kind = ("ember", "flame", "flame", "core")[k % 4]
            a, r = dance.uniform(0, 2 * math.pi), dance.uniform(0, {"ember": .17, "flame": .13, "core": .07}[kind])
            tall = dance.uniform(.5, 1) * {"ember": .52, "flame": .42, "core": .24}[kind] * (1 - 1.8 * r)
            p, lean = np.array([fire[0] + r * math.cos(a), fire[1] + r * math.sin(a), .76]), dance.normal(0, .035, (3, 2))
            path = [p, p + [*lean[0], tall * .35], p + [*(lean[0] + lean[1]), tall * .7], p + [*(lean[0] + lean[1] + lean[2]), tall]]
            steps = bend(path, 4)
            t = np.linspace(0, 1, len(steps))
            self.add(kind, tube(steps, .004 + dance.uniform(.018, .034) * np.sin(math.pi * t ** .6) ** .8 * (1 - t) ** .5, 7, 1, closed=False))
        self.lamps.append(("fire", (fire[0], fire[1], 1.05), "1 .50 .18", 4000))
        self.thing("metal_jerrycan", (fire[0] - .1, fire[1] - .9, 0), spin(z=.5))
        self.thing("barrel_03", (east - .5, hy + 1.6, 0), spin(z=2.0))
        self.thing("barrel_03", (east - 1.2, hy + 1.35, 0), spin(z=.3))
        self.thing("wooden_crate_02", (3.0, hy + 1.45, 0), spin(z=math.pi / 2 + .12))
        self.thing("old_military_crate", (-3.6, hy + 1.5, 0), spin(z=.1))
        for k in range(3):  # a pile of tyres
            self.thing("old_tyre", (west + .45 + rng.normal(0, .02), hy + 1.7 + rng.normal(0, .02), .083 + .165 * k), spin(z=rng.uniform(0, 6)) @ spin(x=math.pi / 2))  # the scan stands upright
        self.thing("old_tyre", (west + 1.15, hy + 1.45, .29), spin(z=.4) @ spin(x=-.25))
        self.thing("covered_car", (hx + 6.3, hy - 2.6, 0), spin(z=.08))
        for k in range(26):  # a stack of firewood against the west side of the yard
            row, col = divmod(k, 7)
            y, z = -.2 + .125 * col + .06 * (row % 2), .06 + .108 * row
            self.add("log", put(tube([(-.25, 0, 0), (.25, 0, 0)], rng.uniform(.048, .06), 12, 2), (west - .02 + rng.normal(0, .015), y, z), spin(z=rng.normal(0, .04))))
        self.hard("box", (.27, .56, .24), (west - .02, .31, .24))  # the firewood
        self.lamp("post_west", (self.lay["modules"][2] - .5, WALL_Y + .075, 1.93), rng)
        self.lamp("post_east", (self.lay["modules"][6] + .5, WALL_Y + .075, 1.93), rng)
        # outside the wall
        self.thing("dead_tree_trunk_02", (-2.5, north + 4.6, .1), spin(z=.3))
        self.thing("tree_stump_01", (3.8, north + 3.4, .05), spin(z=1.0), .8)
        self.thing("tree_stump_01", (-7.6, 1.0, .05), spin(z=2.0), .7)
        for x, y, size in ((6.5, north + 3.5, 1.0), (-6.9, north + 2.2, .7), (8.2, -1.0, 1.2), (-8.4, -3.5, .9), (1.0, north + 6.5, .8)):
            self.thing("boulder_01", (x, y, float(self.hills(x, y)) - .1), spin(z=rng.uniform(0, 6)), size)

    def forest(self, rng):
        west, east, south, north = YARD
        free = lambda x, y, room: rect(x, y, west - room, east + room, HOUSE[1] - 5.5 - room, north + 1.7 + room) < 0
        kinds, spots = ("fir_b", "fir_c", "pine_b"), []
        for near, count, inner, outer in ((True, 16, 2.2, 9.0), (False, 150, 9.0, 48.0)):
            tries = 0
            while count and tries < 5000:
                tries += 1
                a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0, 1)
                x, y = 110 * (rng.random(2) - .5) + [0, 1]
                out = -rect(x, y, west, east, HOUSE[1] - 5.5, north + 1.7)
                if not inner < out < outer or any(math.hypot(x - p, y - q) < (2.6 if near else 3.0) for p, q in spots):
                    continue
                spots.append((x, y))
                count -= 1
                if near:
                    self.hard("cylinder", (.13, 3.0), (x, y, 3.0))  # the trunk
                self.place(f"{kinds[rng.integers(3)]}_{'near' if near else 'far'}", (x, y, float(self.hills(x, y)) - rng.uniform(.15, 1.6)), rng.uniform(0, 6.28))
        ferns = scans("fern_02")
        for _ in range(170):
            x, y = 44 * (rng.random(2) - .5) + [0, 1]
            if free(x, y, .3):
                look, part = ferns[rng.integers(len(ferns))]
                mid = part[0].mean(0) * [1, 1, 0]
                self.add(look, put((part[0] - mid, *part[1:]), (x, y, float(self.hills(x, y)) + .01), spin(z=rng.uniform(0, 6.28)), rng.uniform(.8, 1.5)))

    def xml(self):
        """The model file and the mesh files in it, as bytes."""
        files, mesh, geoms, bodies = {}, [], [], []
        for name, parts in self.shapes.items():
            files[f"{name}.msh"] = pack(join(parts))
            mesh.append(f'<mesh name="{name}" file="{name}.msh" inertia="shell"/>')
            geoms.append(f'<geom name="{name}" type="mesh" mesh="{name}" material="{name}" contype="0" conaffinity="0"/>')
        for name, (look, part) in self.kinds.items():
            files[f"{name}.msh"] = pack(part)
            mesh.append(f'<mesh name="{name}" file="{name}.msh" inertia="shell"/>')
        for name, (x, y, z), angle in self.placed:
            geoms.append(f'<geom type="mesh" mesh="{name}" material="{self.kinds[name][0]}" pos="{x} {y} {z}" quat="{math.cos(angle / 2)} 0 0 {math.sin(angle / 2)}" contype="0" conaffinity="0"/>')
        for name, by_look in self.moving.items():
            inside = []
            for look, parts in by_look.items():
                files[f"{name}_{look}.msh"] = pack(join(parts))
                mesh.append(f'<mesh name="{name}_{look}" file="{name}_{look}.msh" inertia="shell"/>')
                inside.append(f'<geom type="mesh" mesh="{name}_{look}" material="{look}" contype="0" conaffinity="0"/>')
            bodies.append(f'<body name="{name}" mocap="true" pos="{" ".join(map(str, self.rest.get(name, (0, 0, 0))))}">{"".join(inside)}</body>')
        lamps = "".join(f'<light name="{name}" type="point" pos="{x} {y} {z}" diffuse="{color}" intensity="{power}" range="14" castshadow="{"true" if name.startswith("post") else "false"}"/>' for name, (x, y, z), color, power in self.lamps)
        return f'''<mujoco><statistic center="0 1 .5" extent="10"/><custom>{"".join(f'<numeric name="filament.{k}" data="{v}"/>' for k, v in CAMERA.items())}</custom><visual><headlight active="0"/><map znear=".004" zfar="30"/><global offwidth="1920" offheight="1080"/><quality shadowsize="8192"/></visual>
          <asset><texture name="sky" type="skybox" builtin="flat" width="1024" height="1024"/><texture name="dusk" type="cube" builtin="gradient" rgb1=".62 .70 .84" rgb2=".20 .18 .17" width="256" height="256"/>{materials()}{"".join(mesh)}</asset>
          <worldbody><light name="air" type="image" texture="dusk" intensity="30000"/><light name="sun" type="directional" dir=".80 -.50 -.33" diffuse="1 .55 .35" intensity="60000" castshadow="true"/><light name="fill" type="directional" dir=".1 .3 -1" diffuse=".70 .82 1" intensity="20000" castshadow="false"/>{lamps}{"".join(geoms)}{"".join(bodies)}</worldbody></mujoco>''', files


@functools.cache
def look_parts():
    """What the hammer and a panel show in the simulated world: the assets, what is drawn of each, and the files."""
    from env.robot import HALF, HEAD
    a, b, c = PANEL
    rng = np.random.default_rng(2)
    planks = [put(block((a - abs(rng.normal(0, .002)), b, c / 3 - .0012), .0025, 2.0, rng.uniform(0, 1, 2)), (0, 0, z * c * 2 / 3)) for z in (-1, 0, 1)]
    nails = [put(block((.004, .001, .004), .0008), (x, -CLEAT_OFF - CLEAT[1] - .0003, z * c * 2 / 3 + dz)) for z in (-1, 1) for x, dz in ((-.008, .012), (.008, -.012))]
    shapes = {"look_planks": (join([*planks, put(block(CLEAT, .003, 2.0, rng.uniform(0, 1, 2)), (0, -CLEAT_OFF, 0))]), "bundle"), "look_nails": (join(nails), "steel"),
              "look_handle": (put(block((.14, .011, .015), .006, 3), (-.11, 0, 0)), "handle"), "look_head": (put(block((.018, HALF, .018), .004), (HEAD, 0, 0)), "steel_head"),
              "look_collar": (join([put(block((.002, .02, .015), .0015), (x, 0, 0)) for x in (-.0165, .0165)]), "steel")}
    assets = materials(("rough_wood",), {"bundle": ("rough_wood", "1.45 1.22 .88 1"), "handle": ("rough_wood", ".95 .70 .45 1")}, False) + "".join(f'<mesh name="{k}" file="{k}.msh" inertia="shell"/>' for k in shapes)
    drawn = lambda *names: "".join(f'<geom type="mesh" mesh="{k}" material="{shapes[k][1]}" contype="0" conaffinity="0" group="2" mass="0"/>' for k in names)
    return assets, {"panel": drawn("look_planks", "look_nails"), "hammer": drawn("look_handle", "look_head", "look_collar")}, {f"{k}.msh": pack(p) for k, (p, _) in shapes.items()}


def pack(part):
    v, n, t, f = part
    return np.array([len(v), len(n), len(t), len(f)], "<i4").tobytes() + b"".join(np.ascontiguousarray(a).astype(k).tobytes() for a, k in ((v, "<f4"), (n, "<f4"), (t, "<f4"), (f, "<i4")))


def materials(names=SCANS, stains=STAINS, plain=True):
    out = []
    for s in names:
        out.append("".join(f'<texture name="{s}_{k}" type="2d" builtin="flat" width="1024" height="1024" colorspace="{"sRGB" if k == "rgb" else "linear"}"/>' for k in ("rgb", "normal", "orm")))
    full = lambda name, s, color="1 1 1 1": f'<material name="{name}" rgba="{color}"><layer role="rgb" texture="{s}_rgb"/><layer role="normal" texture="{s}_normal"/><layer role="orm" texture="{s}_orm"/></material>'
    out += [full(s, s) for s in names if s not in stains]
    out += [full(name, s, color) for name, (s, color) in stains.items() if s in names]
    return "".join(out) + (PLAIN if plain else "")


@functools.cache
def picture(name):
    from PIL import Image
    return np.asarray(Image.open(FILES / f"{name}.jpg").convert("RGB"))


def fill(m):
    """Writes the pictures into a compiled model. MuJoCo itself does not read JPG files."""
    for t in range(m.ntex):
        name = m.texture(t).name
        if not (FILES / f"{name}.jpg").exists() or m.tex_width[t] != 1024:
            continue
        high, wide, deep = m.tex_height[t], m.tex_width[t], m.tex_nchannel[t]
        p = picture(name)
        if p.shape[0] != high:  # relief and gloss are kept at half the size
            p = p.repeat(high // p.shape[0], 0).repeat(wide // p.shape[1], 1)
        m.tex_data[m.tex_adr[t]:m.tex_adr[t] + high * wide * deep] = p.ravel()


# part of the evening gone: light of the sky, light of the sun, and its color. The sun sets, and the sky of the Blood Moon stays red
HOURS = ((0, 56000, 150000, (1, .78, .58)), (.5, 50000, 110000, (1, .66, .46)), (.85, 42000, 56000, (1, .50, .34)), (1, 36000, 32000, (1, .42, .30)))


class Stage:
    """Draws a world with the yard around it."""
    def __init__(self, world, graphics="OPENGL"):
        global mjrf
        from mujoco import mjrf  # here and not at the top, because a trial without pictures needs no graphics driver
        self.world = world
        self.yard = Yard(world.lay)
        scene, files = self.yard.xml()
        self.m = mujoco.MjModel.from_xml_string(scene, files)
        fill(self.m)
        self.d = mujoco.MjData(self.m)
        mujoco.mj_forward(self.m, self.d)
        config = mjrf.ContextConfig()
        config.graphics_api = getattr(mjrf.GraphicsApi, f"GRAPHICS_API_{graphics}")
        self.ctx = mjrf.Context(config)
        self.scene = self.ctx.create_scene(mjrf.SceneParams())
        self.scene.configure_from_model(self.m)
        self.around = self.parts(self.m)
        self.lights = mjrf.ModelLights(self.scene, self.around[0])
        self.robot = self.parts(world.m)
        for k in range(world.m.nmat):  # the white of the arm, as paint and not as paper
            if world.m.material(k).name in ("white", "off_white"):
                world.m.mat_rgba[k, :3], world.m.mat_roughness[k], world.m.mat_metallic[k] = (.37, .37, .36), .42, 0
        self.targets, self.see = {}, mujoco.MjvScene(world.m, 4000)
        self.horde = self.crowd = None

    def share(self):
        """The part of the evening that is gone. An evening without an end stays at its start."""
        end = self.world.game.number["moon_seconds"]
        return min(self.world.game.seconds / end, 1) if end and "blood_moon" not in self.world.game.off else 0.0

    def hour(self):
        share = self.share()
        at = [np.array([np.interp(share, [h[0] for h in HOURS], c) for c in np.array([np.atleast_1d(h[k]) for h in HOURS], float).T]) for k in (1, 2, 3)]
        air, sun = self.m.light("air").id, self.m.light("sun").id
        self.m.light_intensity[air], self.m.light_intensity[sun], self.m.light_diffuse[sun] = at[0][0], at[1][0], at[2]

    def parts(self, m):
        held = mjrf.ModelResources(self.ctx, m)
        shown = mjrf.ModelRenderables(self.scene, held)
        if m is not self.m:
            see = mujoco.MjvOption()
            see.geomgroup[:] = (0, 0, 1, 0, 0, 0)
            shown.set_options(see)
        return held, shown

    def join(self, horde):
        """From now on the pictures show this horde, and the wall as it leaves it."""
        self.horde, self.crowd = horde, self.parts(horde.m)

    def target(self, wide, high):
        if (wide, high) not in self.targets:
            config = mjrf.RenderTargetConfig()
            config.color_format = mjrf.PixelFormat.PIXEL_FORMAT_RGB8
            target = self.ctx.create_render_target(config)
            target.resize(wide, high)
            picture = np.zeros((high, wide, 3), np.uint8)
            read = mjrf.ReadRequest(target=target)
            read.set_buffer(picture)
            self.targets[wide, high] = target, read, picture
        return self.targets[wide, high]

    def picture(self, camera, wide=1280, high=720):
        """An image from a camera of the world, by name, or from a free camera."""
        w = self.world
        if isinstance(camera, str):
            free, camera = camera, mujoco.MjvCamera()
            camera.type, camera.fixedcamid = mujoco.mjtCamera.mjCAMERA_FIXED, w.m.camera(free).id
        target, read, out = self.target(wide, high)
        self.hour()
        if self.horde:
            for name, (pos, quat) in self.horde.parts().items():
                k = self.m.body(name).mocapid[0]
                self.d.mocap_pos[k], self.d.mocap_quat[k] = pos, quat
            mujoco.mj_forward(self.m, self.d)
        self.lights.update(self.d)
        self.around[1].update(self.d)
        self.robot[1].update(w.d)
        if self.horde:
            self.crowd[1].update(self.horde.d)
        mujoco.mjv_updateCamera(w.m, w.d, camera, self.see)
        eye = mujoco.mjv_averageCamera(self.see.camera[0], self.see.camera[1])
        ask = mjrf.RenderRequest()
        ask.scene, ask.target = self.scene, target
        ask.camera = mjrf.Camera(pos=eye.pos, forward=eye.forward, up=eye.up, frustum_bottom=eye.frustum_bottom, frustum_top=eye.frustum_top, frustum_near=eye.frustum_near,
                                 frustum_far=100 * eye.frustum_far, frustum_center=eye.frustum_center, frustum_width=eye.frustum_width, orthographic=eye.orthographic)
        ask.viewport.left = ask.viewport.bottom = 0
        ask.viewport.width, ask.viewport.height = wide, high
        ask.draw_mode, ask.post_processing, ask.reflections, ask.shadows, ask.skybox, ask.haze = mjrf.DrawMode.DRAW_MODE_DEFAULT, True, False, True, True, False
        self.ctx.wait_for_frame(self.ctx.render([ask], [read]))
        return out.copy()


def free_camera(look_at, far, around, down):
    camera = mujoco.MjvCamera()
    camera.lookat[:], camera.distance, camera.azimuth, camera.elevation = look_at, far, around, -down
    return camera
