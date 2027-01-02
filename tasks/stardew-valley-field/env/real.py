"""What is only seen: a real-looking farm, drawn over the plain shapes of env/world.py.

It is a second model beside the one that is simulated, so nothing here can touch, weigh, or block anything, and
a trial gives the same numbers with and without it. Surfaces and plants are scans, see ASSETS.md. The rest is
made by this code. Needs a renderer with real light, which MuJoCo has since version 4.
"""

import functools
import math
from pathlib import Path

import mujoco
import numpy as np

from env.layout import BARREL, BIN, BUCKET, CAN_STAND, CRATE, FENCE

FILES = Path(__file__).resolve().parent / "scenery"
SCANS = ("farm_soil", "leafy_grass", "grass_path_2", "weathered_planks", "rustic_stone_wall", "green_metal_rust", "watering_can_metal_01", "wooden_crate_01",
         "wooden_bucket_01", "wine_barrel_01", "grass_medium_01", "weed_plant_02", "dandelion_01", "shrub_03", "shrub_04",
         "namaqualand_stones_01", "island_tree_02", "island_tree_02_leaves", "island_tree_02_branches")


TINT = {"leafy_grass": ".56 .64 .50 1", "grass_path_2": ".86 .72 .55 1", "shrub_03": ".62 .86 .60 1", "grass_medium_01": "1 1 .86 1"}
WOOD = {"planks_warm": "1 .80 .60 1", "planks_door": ".50 .66 .58 1", "roof0": ".86 .33 .25 1", "roof1": ".76 .28 .22 1", "roof2": ".66 .27 .23 1"}  # stains on the scanned boards
GAMMA = {"grass_medium_01_rgb": .72, "island_tree_02_leaves_rgb": .85}  # below 1 is brighter
DROPS = 120
DOOR = .7  # m, x of the door of the house
PLANTS = ("grass_medium_01", "weed_plant_02", "dandelion_01", "shrub_03", "shrub_04", "island_tree_02")


# --- shapes as (places, normals, places in the picture, faces) --------------
@functools.cache
def scan(name):
    raw = (FILES / f"{name}.msh").read_bytes()
    a, b, c, f = np.frombuffer(raw, "<i4", 4)
    flat = np.frombuffer(raw, "<f4", 3 * a + 3 * b + 2 * c, 16)
    return flat[:3 * a].reshape(-1, 3), flat[3 * a:3 * (a + b)].reshape(-1, 3), flat[3 * (a + b):].reshape(-1, 2), np.frombuffer(raw, "<i4", 3 * f, 16 + 4 * len(flat)).reshape(-1, 3)


def scans(name):
    """All parts of a scan. Leaves are lit as if they looked up, because light shines through them."""
    parts = [scan(p.stem) for p in sorted(FILES.glob(f"{name}_[0-9]*.msh"), key=lambda p: int(p.stem.rsplit("_", 1)[1]))]
    if name in PLANTS:
        for k, (v, n, t, f) in enumerate(parts):
            if name != "island_tree_02" or k == 1:
                n = np.where(n[:, 2:] < 0, -n, n) * .45 + [0, 0, .75]
                parts[k] = v, n / np.linalg.norm(n, axis=1, keepdims=True), t, f
    return parts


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


# --- the farm -----------------------------------------------------------------
# the camera: soft shadows, dark places where things touch, and the colors of film
CAMERA = {"shadows.type": 2, "ao.enabled": 1, "ao.type": 2, "ao.radius": .35, "ao.power": 1.1, "ao.strength": 1, "ao.quality": 3, "ao.low_pass_filter": 2, "ao.upsampling": 2, "ao.bent_normals": 1,
          "cg.tone_mapping": 4, "cg.exposure": .55, "cg.contrast": 1.0, "cg.saturation": .95, "cg.temperature": .05, "bloom.enabled": 1, "bloom.strength": .06, "aa.fxaa": 1}


def rect(x, y, left, right, front, back):
    """Meters inside a rectangle, and negative outside."""
    return np.minimum(np.minimum(x - left, right - x), np.minimum(y - front, back - y))


def clods(x, y):
    return .5 * NOISE(x, y, .11) + .32 * NOISE(x + 3, y, .045) + .18 * NOISE(x, y + 7, .021)


def bed(x, y):
    inside = rect(x, y, -2.0, 2.0, -.55, 3.35) + .11 * NOISE(x, y, .35) + .05 * NOISE(x, y, .12)
    return np.clip(inside * .35, -.03, .004) + (.011 * clods(x, y) + .006 * np.cos(2 * math.pi * y / .175)) * np.clip(inside / .18 + .15, 0, 1) + .006 * NOISE(x, y, .05) * (inside < .1)


def mound(x, y, ripe=False):
    """Turned earth over one plot, a little larger than the block that the simulation knows. A ripe root shows its shoulder, and the hole under it is seen once it is gone."""
    far = np.maximum(np.abs(x), np.abs(y)) + .022 * NOISE(x + 9, y, .07)
    top = .046 * np.clip((.225 - far) / .055, -.55, 1) + .014 * clods(x + 4, y + 2) * np.clip((.29 - far) / .06, 0, 1)
    far = np.hypot(x, y)
    return top - .022 * np.exp(-(far / .07) ** 4) - .07 * np.exp(-(far / .031) ** 6) if ripe else top + .004 * np.cos(2 * math.pi * y / .075)


def sprite(seed, count=9, out=.115, up=.10, start=.125, thick=.0036):
    """The leaves of a parsnip: stalks that arch outward, each with pairs of leaflets cut from a scanned leaf."""
    rng, stalks, leaves = np.random.default_rng(seed), [], []
    for k in range(count):
        a = math.pi / 4 + (k % 4) * math.pi / 2 + rng.uniform(-.42, .42)
        d, s = np.array([math.cos(a), math.sin(a), 0]), rng.uniform(.75, 1.15)
        line = bend([d * .008 + [0, 0, start - .03], d * (.018 + .2 * out * s) + [0, 0, start + .45 * up * s], d * out * .6 * s + [0, 0, start + .85 * up * s], d * out * s + [0, 0, start + up * s * rng.uniform(.6, .95)]], 5)
        stalks.append(tube(line, np.linspace(thick, .0012, len(line)), 8, 8))
        way = np.gradient(line, axis=0); way /= np.linalg.norm(way, axis=1, keepdims=True)
        for m in range(6, len(line)):
            for side in ((-1, 1) if m < len(line) - 1 else (0,)):
                across = np.cross([0, 0, 1], way[m]); across /= np.linalg.norm(across)
                grow = way[m] * (.55 if side else 1) + across * side + [0, 0, rng.uniform(-.1, .25)]
                grow /= np.linalg.norm(grow)
                leaves.append(leaf(line[m], grow, rng.uniform(.030, .044) * s * (1.15 if not side else 1), rng))
    return join(stalks), join(leaves)


def leaf(base, way, long, rng):
    """One leaflet: a curved outline with teeth, over the picture of a scanned leaf."""
    side = np.cross([0, 0, 1], way); side /= np.linalg.norm(side)
    up = np.cross(way, side)
    s = np.linspace(0, 1, 9)
    wide = .36 * np.sin(math.pi * s**.75) * (1 + .22 * (np.arange(9) % 2)) + .01
    fold, droop = rng.uniform(.1, .5), rng.uniform(.1, .45)
    v, t = [], []
    for a, w in zip(s, wide):
        for b in (-1, 0, 1):
            v.append(base + long * (way * a + side * w * b + up * (fold * abs(b) * w - droop * a * a)))
            t.append((.085 * b * w / .4 + .613, .925 - .23 * a))  # the large leaf of shrub_03
    f = []
    for k in range(8):
        for b in (0, 1):
            p = 3 * k + b
            f += [(p, p + 3, p + 4), (p, p + 4, p + 1)]
    f = np.array(f)
    return np.array(v), np.tile(up, (27, 1)), np.array(t), f


def parsnip():
    """Root, stem, and leaves, in the frame of a crop. The stem has the width that the fingers find."""
    z = np.array([-.066, -.060, -.045, -.03, -.01, .01, .03, .044, .054, .061, .066, .070])
    r = np.array([.002, .0095, .0145, .0178, .0222, .0265, .0309, .0338, .035, .034, .027, .016])
    root = tube([(0, 0, a) for a in z], r, 28, 1)
    a = np.arctan2(root[0][:, 1], root[0][:, 0])
    root = (root[0], root[1], np.stack([a / math.pi, root[0][:, 2] * 12], 1), root[3])
    stem = [tube(bend([(.007 * math.cos(b), .007 * math.sin(b), .066), (.0105 * math.cos(b + .2), .0105 * math.sin(b + .2), .11), (.0085 * math.cos(b + .3), .0085 * math.sin(b + .3), .152)], 5), .0052, 10, 8) for b in np.arange(7) * .9]
    stalks, leaves = sprite(3, 12, .165, .135)
    return root, join([*stem, stalks]), leaves


@functools.cache
def green():
    """Where the scan has upright green blades without a gap."""
    strip = picture("grass_medium_01_rgb")[245:585].astype(float)
    good = [x for x in range(740, 930) if (strip[:, x - 4:x + 5].max(2) > 40).mean() > .97 and strip[:, x, 1].mean() > 75]
    return np.array(good) / 1023


def lawn(rng, spots, tall):
    """Single bent blades, seven on each spot, with the colors of the scanned ones."""
    k = 7 * len(spots)
    at = np.repeat(spots, 7, 0) + rng.normal(0, .016, (k, 2))
    long = rng.uniform(.032, .078, k) * np.repeat(tall, 7)
    a, lean, wide = rng.uniform(0, 2 * math.pi, k), rng.uniform(.15, .95, k), rng.uniform(.0014, .0027, k)
    d, side = np.stack([np.cos(a), np.sin(a), 0 * a], 1), np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
    root = np.column_stack([at, np.full(k, -.008)])
    u0 = rng.choice(green(), k)
    v, n, t = [], [], []
    for s, w in ((0, 1), (.4, 1), (.75, .7), (1, 0)):
        mid = root + d * (long * lean * s * s)[:, None] + np.array([0, 0, 1]) * (long * s * (1 - .3 * lean * s))[:, None]
        up = np.array([0, 0, 1.0]) * 1.0 - d * .2
        for e in ((-1, 1) if w else (0,)):
            v.append(mid + side * (wide * w * e)[:, None]); n.append(up + side * .3 * e)
            t.append(np.stack([u0 + .004 * e, .57 - .33 * s * np.ones(k)], 1))
    v, n, t = np.stack(v, 1), np.stack(n, 1), np.stack(t, 1)
    f = np.array([(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4), (4, 5, 6)])
    return v.reshape(-1, 3), (n / np.linalg.norm(n, axis=2, keepdims=True)).reshape(-1, 3), t.reshape(-1, 2), (f[None] + 7 * np.arange(k)[:, None, None]).reshape(-1, 3)


class Farm:
    """Collects shapes by material, and turns them into the model that is drawn."""
    def __init__(self, lay):
        self.shapes, self.mounds, self.lay = {}, {}, lay
        rng = np.random.default_rng(11)
        px, py = lay["pump"]
        self.ground(px, py)
        self.pump(px, py)
        self.pond(px - .95, py, rng)
        self.fence(rng)
        self.plants(rng, px, py)
        self.things(px, py)
        self.bin(*lay["bin"])
        self.house(rng)

    def add(self, material, *parts):
        self.shapes.setdefault(material, []).extend(parts)

    def path(self, x, y):
        """Bare earth where people walk: around the field, to the pump, to the bin, and to the door of the house."""
        (px, py), (bx, by) = self.lay["pump"], self.lay["bin"]
        ways = [rect(x, y, -2.75, 2.75, -1.55, 4.15), rect(x, y, px + .1, -2, py - .55, py + .45), rect(x, y, 2, bx + .1, by - .5, by + .5), rect(x, y, DOOR - .55, DOOR + .55, 3.5, 5.3)]
        return np.maximum.reduce(ways) + .30 * NOISE(x, y, .55) + .10 * NOISE(x, y, .17) + .04 * NOISE(x, y, .06)

    def ground(self, px, py):
        far = np.linspace(-17, 17, 341)
        edge = lambda x, y: 14 + 1.6 * NOISE(x, y, 2.5) + .5 * NOISE(x, y, .6) - np.hypot(x, y - 1)  # beyond it lies the field of the panorama
        v, n, t, f = sheet(far, far + 1, lambda x, y: -.012 + .008 * NOISE(x, y, .9), .55)
        self.add("leafy_grass", (v, n, t, f[edge(*v[f[:, 0], :2].T) > 0]))
        self.add("farm_soil", sheet(np.arange(-2.3, 2.3, .012), np.arange(-.9, 3.7, .012), bed, .5))
        under = lambda x, y: np.clip((rect(x, y, -2.0, 2.0, -.55, 3.35) + .02) * .4, 0, .03)
        v, n, t, f = sheet(np.arange(px - .1, 3.9, .02), np.arange(-2.4, 5.5, .02), lambda x, y: np.clip(self.path(x, y) * .10, -.03, .002) + .003 * NOISE(x, y, .08) + .003 * NOISE(x, y, .7) - under(x, y), .55)
        self.add("grass_path_2", (v, n, t, f[v[f].reshape(-1, 3, 3)[:, :, 2].max(1) > -.022]))
        for i, (x, y) in enumerate(self.lay["plots"]):
            self.mounds[i] = put(sheet(np.arange(-.3, .301, .0075), np.arange(-.3, .301, .0075), functools.partial(mound, ripe=i in self.lay["ripe"]), 1.5), (x, y, 0), spin(z=0))

    def pump(self, x, y):
        """A weathered post with a push valve, a steel sleeve, and a spout over the pond."""
        self.add("weathered_planks", put(block((.05, .05, .215), .006, .9, (.13, .4)), (x, y, .185)))
        self.add("steel", put(block((.0545, .0545, .03), .004, 2), (x, y, .378)), put(block((.0545, .0545, .012), .003, 2), (x, y, .07)))
        bolt = tube([(0, 0, 0), (0, 0, .006)], .007, 6, 5)
        for z in (.378, .07):
            for a in range(4):
                turn = spin(z=a * math.pi / 2) @ spin(y=math.pi / 2)
                for s in (-.032, .032):
                    self.add("steel", put(bolt, np.array([x, y, z]) + spin(z=a * math.pi / 2) @ np.array([.054, s, 0]), turn))
        cx, cy = x + CAN_STAND[0], y + CAN_STAND[1]
        pipe = bend([(x + .01, y - .04, .31), (x + .025, y - .10, .345), (cx, cy + .135, .352), (cx, cy + .098, .335), (cx, cy + .088, .292)], 8)
        self.add("green_metal_rust", tube(pipe, .0125, 20, 4), tube(pipe[-5:], .0155, 20, 4), tube([(x + .009, y - .05, .306), (x + .013, y - .068, .318)], .024, 20, 4),
                 tube([(x + .0, y + .075, .0), (x, y + .075, .3)], .013, 16, 4), tube(bend([(x, y + .075, .28), (x, y + .07, .318), (x, y + .03, .325)], 5), .013, 16, 4))
        slab = block((.128, .128, .055), .014, 1.6, (.2, .1))  # the stone on which the can gets filled
        v, n, t, f = slab
        self.add("rustic_stone_wall", put((v + n * .004 * NOISE(v[:, 0] * 1.0 + 2, v[:, 1] + v[:, 2], .05)[:, None] * (v[:, 2:] < .05), n, t, f), (cx, cy, .045)))
        self.add("steel", tube([(x, y + .075, .1), (x, y + .075, .125)], .018, 6, 4), tube([(x, y, .405), (x, y, .47)], .012, 16, 4), tube([(x, y, .405), (x, y, .415)], .024, 20, 4))

    def pond(self, cx, cy, rng):
        a = np.linspace(0, 2 * math.pi, 97)
        edge = lambda r: np.stack([cx + .84 * r * np.cos(a), cy + 1.08 * r * np.sin(a)], 1)
        rings = np.concatenate([edge(r) for r in np.linspace(.02, 1, 30)])
        z = .030 + .0016 * NOISE(rings[:, 0], rings[:, 1], .13) + .0009 * NOISE(rings[:, 0], rings[:, 1], .05)
        k = np.arange(len(rings)).reshape(30, 97)
        f = np.concatenate([np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:]], 2).reshape(-1, 3), np.stack([k[:-1, :-1], k[1:, 1:], k[:-1, 1:]], 2).reshape(-1, 3)])
        e = .004; h = lambda x, y: .0016 * NOISE(x, y, .13) + .0009 * NOISE(x, y, .05)
        n = np.stack([-(h(rings[:, 0] + e, rings[:, 1]) - h(rings[:, 0] - e, rings[:, 1])) / 2 / e, -(h(rings[:, 0], rings[:, 1] + e) - h(rings[:, 0], rings[:, 1] - e)) / 2 / e, np.ones(len(rings))], 1)
        self.add("water", (np.column_stack([rings, z]), n / np.linalg.norm(n, axis=1, keepdims=True), rings, f))
        x = np.arange(-1.5, 1.5, .02)
        ring = lambda u, v: 1 - np.hypot(u / .84, v / 1.08)
        self.add("farm_soil", put(sheet(x, x, lambda u, v: .05 - 9 * (ring(u, v) + .06) ** 2 * .35 - .0 + .008 * clods(u, v), .5), (cx, cy, -.01)))
        stones = [(p[0] - (p[0].max(0) + p[0].min(0)) / 2, *p[1:]) for p in scans("namaqualand_stones_01")]
        for lap, (r, low, high, count) in enumerate(((1.02, 1.6, 2.5, 40), (1.13, 1.0, 1.9, 44), (.95, .7, 1.3, 40))):
            for k in range(count):
                b = 2 * math.pi * (k + rng.uniform(-.3, .3)) / count
                x, y = cx + .86 * r * math.cos(b), cy + 1.10 * r * math.sin(b)
                if math.hypot(x - cx - .95, y - cy) < .16 or math.hypot(x - cx - 1.0, y - cy + .3) < .24:
                    continue
                self.add("namaqualand_stones_01", put(stones[rng.integers(5)], (x, y, rng.uniform(.0, .035)), spin(rng.uniform(-.4, .4), rng.uniform(-.4, .4), rng.uniform(0, 6.3)), rng.uniform(low, high) * .75))

    def fence(self, rng):
        left, right, front, back = FENCE
        for (x0, y0), (x1, y1) in (((left, back), (right, back)), ((left, front), (right, front)), ((left, front), (left, back)), ((right, front), (right, back))):
            far = math.hypot(x1 - x0, y1 - y0)
            count, angle = round(far / 1.35), math.atan2(y1 - y0, x1 - x0)
            for k in range(count + 1):
                x, y = x0 + (x1 - x0) * k / count, y0 + (y1 - y0) * k / count
                self.add("weathered_planks", put(block((.048, .048, .36 + rng.uniform(-.03, .03)), .009, .8, rng.uniform(0, 1, 2)), (x, y, .29), spin(*rng.normal(0, .022, 2), angle + rng.normal(0, .05))))
                if k == count:
                    break
                if y0 == y1 == back and abs(x + (x1 - x0) / count / 2 - DOOR) < .68:
                    self.gate(x, y, far / count, rng)
                    continue
                for z in (.2, .47):
                    mid = np.array([x + (x1 - x0) / count / 2, y + (y1 - y0) / count / 2, z + rng.normal(0, .008)])
                    self.add("weathered_planks", put(block((far / count / 2 + .05, .013, .05), .004, .8, rng.uniform(0, 1, 2)), mid + spin(z=angle) @ [0, -.058, 0], spin(z=angle) @ spin(rng.normal(0, .03), rng.normal(0, .009), 0)))

    def gate(self, x, y, wide, rng):
        """A closed gate with a cross brace."""
        mid, half = x + wide / 2, wide / 2 - .065
        for z in (.14, .50):
            self.add("planks_warm", put(block((half, .012, .035), .004, .8, rng.uniform(0, 1, 2)), (mid, y - .03, z)))
        for k in range(9):
            self.add("planks_warm", put(block((.035, .010, .255), .004, .8, rng.uniform(0, 1, 2)), (mid - half + .035 + (2 * half - .07) * k / 8, y - .055, .33)))
        self.add("planks_warm", put(block((math.hypot(half, .18), .010, .03), .004, .8), (mid, y - .008, .32), spin(y=-math.atan2(.18, half))))

    def plants(self, rng, px, py):
        spots = rng.uniform((-7.5, -4.5), (7.5, 9), (36000, 2))
        x, y = spots.T
        wet = np.hypot((x - px + .95) / .84, (y - py) / 1.08)
        edge = np.minimum.reduce([np.abs(x - FENCE[0]), np.abs(x - FENCE[1]), np.abs(y - FENCE[2]), np.abs(y - FENCE[3])])
        free = (bed(x, y) < -.012) & (rect(x, y, DOOR - 2.3, DOOR + 2.3, 5.0, 8.7) < 0) & (self.path(x, y) < -.05) & (wet > 1.08) & (np.hypot(x - px, y - py) > .1) & (np.hypot(x - px - .05, y - py + .3) > .2)
        outside = (rect(x, y, *FENCE) < 0)
        tall = free & ((edge < .2) & (rng.random(len(x)) < .5) | (wet < 1.35) & (rng.random(len(x)) < .35) | outside & (rng.random(len(x)) < .35))
        keep = free & ((NOISE(x, y, .6) > -.55) | tall)
        kinds = [p for p in scans("grass_medium_01") if 150 < len(p[3]) < 1500]
        which, at = rng.integers(0, len(kinds), tall.sum()), spots[tall]
        for k, kind in enumerate(kinds):
            one = at[which == k]
            self.add("grass_medium_01", many(kind, np.column_stack([one, np.full(len(one), -.004)]), rng.uniform(0, 6.3, len(one)), rng.uniform(.6, 1.25, len(one))))
        short = rng.uniform((-6.6, -3.6), (6.6, 5.6), (62000, 2))
        x, y = short.T
        free = (bed(x, y) < -.008) & (self.path(x, y) < -.03) & (np.hypot((x - px + .95) / .84, (y - py) / 1.08) > 1.16)
        size = np.clip(1 + .55 * NOISE(x, y, .5) + .3 * NOISE(x, y, .13), .25, 1.7)
        self.add("grass_medium_01", lawn(rng, short[free], size[free]))
        rows = spots[keep]
        for name, count, small, big in (("dandelion_01", 46, .6, 1.1), ("weed_plant_02", 60, .6, 1.2)):
            kinds = scans(name)
            for x, y in rows[rng.choice(len(rows), count, False)]:
                self.add(name, put(kinds[rng.integers(len(kinds))], (x, y, -.004), spin(z=rng.uniform(0, 6.3)), rng.uniform(small, big)))
        for name, places in (("shrub_03", [(px - 1.9, py + 1.35, 1.5), (px - 2.0, py - 1.2, 1.3), (px - 1.75, py + 1.6, 1.2), (-4.9, 4.1, 1.5), (-4.6, 4.2, 1.2)]), ("shrub_04", [(-5.0, 3.4, 1.0), (px - 1.95, py + .4, 1.1), (-3.9, 4.9, 1.3), (-1.75, 5.6, 1.2), (2.95, 5.5, 1.1)])):
            kinds = scans(name)
            for x, y, size in places:
                for k in range(5 if name == "shrub_03" else 2):
                    self.add(name, put(kinds[k % len(kinds)], (x + rng.uniform(-.16, .16), y + rng.uniform(-.16, .16), -.01), spin(z=rng.uniform(0, 6.3)), size * rng.uniform(.8, 1.2)))
        for x, y, size, a in ((-7.6, 4.6, 1.25, .3), (-4.3, 7.4, 1.15, 2.2), (-9.5, .4, 1.3, 4.0), (5.4, 8.6, 1.3, 5.1), (8.2, 4.2, 1.2, 1.2), (-6.9, -4.6, 1.1, 3.2)):
            for name, part in zip(("island_tree_02", "island_tree_02_leaves", "island_tree_02_branches"), scans("island_tree_02")):
                self.add(name, put(part, (x, y, -.02), spin(z=a), size))

    def things(self, px, py):
        for name, x, y, a, size in (("wooden_bucket_01", px + BUCKET[0], py + BUCKET[1], .7, .8), ("wine_barrel_01", *BARREL, .3, .72), ("wooden_crate_01", *CRATE, .75)):
            self.add(name, *(put(p, (x, y, 0), spin(z=a), size) for p in scans(name)))

    def planks(self, material, rng, half, pos, turn=np.eye(3), gap=.004):
        """Boards side by side along the second side of a panel, each a little different."""
        long, wide, thick = half
        count = max(1, round(2 * wide / .125))
        each = wide / count
        for k in range(count):
            at = np.array([rng.normal(0, .003), -wide + each * (2 * k + 1), rng.normal(0, .0012)])
            self.add(material, put(block((long, each - gap / 2, thick), .004, .8, rng.uniform(0, 1, 2)), np.array(pos) + turn @ at, turn @ spin(rng.normal(0, .008))))

    def bin(self, x, y):
        """The big chest for the harvest: boards on corner posts, iron at the corners, straw on the floor, and a lid that leans back."""
        rng = np.random.default_rng(3)
        half, side, tall, low = BIN
        mid = tall / 2 + .012
        self.planks("planks_warm", rng, (half - .015, side - .015, .009), (x, y, low - .01))
        for s in (-1, 1):
            self.planks("planks_warm", rng, (half, tall / 2 - .012, .0105), (x, y + s * (side - .01), mid), spin(x=math.pi / 2))
            self.planks("planks_warm", rng, (side, tall / 2 - .012, .0105), (x + s * (half - .01), y, mid), spin(z=math.pi / 2) @ spin(x=math.pi / 2))
            for t in (-1, 1):
                self.add("planks_warm", put(block((.024, .024, tall / 2), .004, .8, rng.uniform(0, 1, 2)), (x + s * (half - .008), y + t * (side - .008), tall / 2)))
                for z in (.07, tall - .06):
                    self.add("strap", put(block((.0012, .075, .016), .0005, 2), (x + s * (half + .0168), y + t * (side - .055), z)), put(block((.075, .0012, .016), .0005, 2), (x + s * (half - .055), y + t * (side + .0168), z)))
                    for d in (.02, .09):
                        self.add("strap", put(tube([(0, 0, 0), (0, 0, .004)], .006, 8, 4), (x + s * (half + .0175), y + t * (side - d), z), spin(y=s * math.pi / 2)))
            self.add("strap", put(tube(bend([(-.05, 0, 0), (-.05, .035, -.01), (-.035, .045, -.05), (.035, .045, -.05), (.05, .035, -.01), (.05, 0, 0)], 6), .006, 10, 4), (x, y + s * (side + .002), .33), spin(z=0 if s > 0 else math.pi)))
        for _ in range(420):  # straw
            p, a, long = rng.uniform((-half + .03, -side + .03), (half - .03, side - .03)), rng.uniform(0, 2 * math.pi), rng.uniform(.03, .09)
            d = np.array([math.cos(a), math.sin(a), rng.normal(0, .06)]) * long / 2
            c = np.array([x + np.clip(p[0], -half + .03 + abs(d[0]), half - .03 - abs(d[0])), y + np.clip(p[1], -side + .03 + abs(d[1]), side - .03 - abs(d[1])), low + rng.uniform(.001, .009)])
            self.add("straw", tube([c - d, c + [0, 0, .002], c + d], .0011, 5, 1))
        lean = spin(y=-1.2)
        lid = np.array([x + half + .135, y, tall + .30])
        self.planks("planks_warm", rng, (half + .01, side + .01, .011), lid, lean)
        for s in (-1, 1):
            self.add("planks_warm", put(block((half - .02, .03, .010), .003, .8, rng.uniform(0, 1, 2)), lid + lean @ [0, s * .26, .021], lean))
            self.add("strap", put(tube([(0, -.04, 0), (0, .04, 0)], .010, 12, 4), (x + half + .014, y + s * .26, tall + .002)))

    def house(self, rng):
        """A small farmhouse north of the field, of our own design: boards, a shingle roof, a field stone chimney, and a porch."""
        x0, x1, y0, y1, low, high = DOOR - 2.1, DOOR + 2.1, 6.0, 8.6, .32, 2.45
        mid, wide = (x0 + x1) / 2, (x1 - x0) / 2
        flat = spin(x=math.pi / 2)
        self.add("rustic_stone_wall", put(block((wide + .03, (y1 - y0) / 2 + .03, .17), .02, .9), (mid, (y0 + y1) / 2, .15)))
        self.add("shade", put(block((wide - .05, (y1 - y0) / 2 - .05, (high - low) / 2), .01), (mid, (y0 + y1) / 2, (high + low) / 2)))
        holes = [(DOOR - 1.25, 1.42, .37, .42), (DOOR + 1.25, 1.42, .37, .42), (DOOR, 1.27, .43, .95)]  # windows and the door: middle, half size
        z = low
        while z < high - .01:  # overlapping boards, cut at the holes
            spans = [(x0 - .02, x1 + .02)]
            for hx, hz, hw, hh in holes:
                if abs(z + .07 - hz) < hh + .05:
                    spans = [q for a, b in spans for q in ((a, min(b, hx - hw)), (max(a, hx + hw), b)) if q[1] - q[0] > .03]
            for a, b in spans:
                self.add("planks_warm", put(block(((b - a) / 2, .078, .011), .003, .55, rng.uniform(0, 1, 2)), ((a + b) / 2, y0 - .012, z + .07), spin(x=math.pi / 2 - .10)))
            for x in (x0, x1):
                self.add("planks_warm", put(block(((y1 - y0) / 2, .078, .011), .003, .55, rng.uniform(0, 1, 2)), (x + (.012 if x > mid else -.012), (y0 + y1) / 2, z + .07), spin(z=math.pi / 2 if x > mid else -math.pi / 2) @ spin(x=math.pi / 2 - .10)))
            z += .14
        for x in (x0 - .02, x1 + .02):
            self.add("weathered_planks", put(block((.055, .055, (high - low) / 2 + .02), .006, .7, rng.uniform(0, 1, 2)), (x, y0 - .02, (high + low) / 2)))
        for hx, hz, hw, hh in holes:  # frames, glass, and the door
            for s in (-1, 1):
                self.add("weathered_planks", put(block((.05, .024, hh + .05), .005, .8, rng.uniform(0, 1, 2)), (hx + s * (hw + .02), y0 - .05, hz)))
                self.add("weathered_planks", put(block((hw + .10, .03, .05), .005, .8, rng.uniform(0, 1, 2)), (hx, y0 - .056, hz + s * (hh + .03))))
            if hh > .8:
                for k in range(5):
                    self.add("planks_door", put(block((hw / 5 - .002, .02, hh), .004, .7, rng.uniform(0, 1, 2)), (hx - hw + hw / 5 * (2 * k + 1), y0 - .005, hz)))
                for z in (-.6, .6):
                    self.add("planks_door", put(block((hw - .04, .012, .055), .004, .7, rng.uniform(0, 1, 2)), (hx, y0 - .035, hz + z)))
                self.add("strap", put(tube([(0, 0, 0), (0, -.05, 0)], .012, 14, 4), (hx + hw - .09, y0 - .025, hz)), put(tube([(0, 0, 0), (0, -.022, 0)], .027, 18, 4), (hx + hw - .09, y0 - .07, hz)))
            else:
                self.add("glass", put(block((hw, .004, hh), .001), (hx, y0 - .004, hz)))
                self.add("weathered_planks", put(block((.013, .012, hh), .003, .8), (hx, y0 - .018, hz)), put(block((hw, .012, .013), .003, .8), (hx, y0 - .018, hz)))
        # the gable roof, with the ridge along the front, and a flatter roof over the porch
        over, ridge = .22, 3.75
        slopes = [((y0 - over, high - .09), ((y0 + y1) / 2, ridge)), ((y1 + over, high - .09), ((y0 + y1) / 2, ridge)), ((5.02, 2.02), (y0 + .02, 2.42))]
        for (ya, za), (yb, zb) in slopes:
            long, tilt = math.hypot(yb - ya, zb - za), math.atan2(zb - za, yb - ya)
            turn = spin(x=tilt) if yb > ya else spin(z=math.pi) @ spin(x=math.atan2(zb - za, ya - yb))
            left, right = x0 - .25, x1 + .25
            along = np.array([0, yb - ya, zb - za]) / long
            self.add("weathered_planks", put(block(((right - left) / 2, long / 2, .012), .003, .7), ((left + right) / 2, (ya + yb) / 2, (za + zb) / 2 - .012), turn))
            rows = round(long / .17)
            for k in range(rows):
                x = left - rng.uniform(0, .1)
                while x < right:
                    w = rng.uniform(.10, .17)
                    c = min(x + w / 2, right)
                    p = np.array([c, ya, za]) + along * (long * (k + .5) / rows + rng.normal(0, .005))
                    self.add(f"roof{rng.integers(3)}", put(block((w / 2 - .003, .115, .007), .003, .7, rng.uniform(0, 1, 2)), p + turn @ np.array([0, 0, .016]), turn @ spin(x=-.065, z=rng.normal(0, .012))))
                    x += w
        for s in (-1, 1):  # the gables
            steps = np.arange(high, ridge - .1, .14)
            for z in steps:
                half = (y1 - y0) / 2 * (ridge - z - .07) / (ridge - high)
                self.add("planks_warm", put(block((half, .078, .011), .003, .55, rng.uniform(0, 1, 2)), (mid + s * (wide + .012), (y0 + y1) / 2, z + .07), spin(z=s * math.pi / 2) @ spin(x=math.pi / 2 - .10)))
        self.add("rustic_stone_wall", put(block((.24, .24, .85), .02, .9), (x0 + .75, y1 - .75, 3.45)), put(block((.29, .29, .05), .02, .9), (x0 + .75, y1 - .75, 4.32)))
        # the porch
        self.planks("planks_warm", rng, (wide + .05, .47, .016), (mid, 5.53, .30))
        self.add("weathered_planks", put(block((wide + .05, .02, .09), .004, .7), (mid, 5.07, .2)))
        for x in (x0 + .03, DOOR - .62, DOOR + .62, x1 - .03):
            self.add("weathered_planks", put(block((.05, .05, .9), .008, .7, rng.uniform(0, 1, 2)), (x, 5.13, 1.2)))
        self.add("weathered_planks", put(block((wide + .1, .045, .055), .006, .7), (mid, 5.13, 2.06)))
        for a, b in ((x0 + .03, DOOR - .62), (DOOR + .62, x1 - .03)):
            for z in (.55, .95):
                self.add("weathered_planks", put(block(((b - a) / 2, .02, .035), .005, .7, rng.uniform(0, 1, 2)), ((a + b) / 2, 5.13, z)))
        for k, (y, z) in enumerate(((4.94, .2), (4.72, .1))):
            self.add("weathered_planks", put(block((.5, .125, .02), .006, .7, rng.uniform(0, 1, 2)), (DOOR, y, z - .02)), put(block((.5, .012, z / 2 - .02), .004, .7), (DOOR, y - .1, z / 2 - .02)))

    def xml(self):
        """The model file and the mesh files in it, as bytes."""
        files, mesh, geoms = {}, [], []
        everything = [(k, k, join(parts)) for k, parts in self.shapes.items()] + [(f"mound{i}", f"mound{i}", m) for i, m in self.mounds.items()]
        for name, material, part in everything:
            files[f"{name}.msh"] = pack(part)
            mesh.append(f'<mesh name="{name}" file="{name}.msh" inertia="shell"/>')
            geoms.append(f'<geom name="{name}" type="mesh" mesh="{name}" material="{material}" contype="0" conaffinity="0"/>')
        return f'''<mujoco><statistic center="0 1 .5" extent="8"/><custom>{"".join(f'<numeric name="filament.{k}" data="{v}"/>' for k, v in CAMERA.items())}</custom><visual><headlight active="0"/><map znear=".004" zfar="30"/><global offwidth="1920" offheight="1080"/><quality shadowsize="8192"/></visual>
          <asset><texture name="sky" type="skybox" builtin="flat" width="1024" height="1024"/>{materials()}{"".join(mesh)}</asset>
          <worldbody><light name="air" type="image" texture="sky" intensity="30000"/><light name="sun" type="directional" dir=".62 .45 -.62" diffuse="1 .90 .76" intensity="125000" castshadow="true"/>{"".join(geoms)}{"".join(f'<body name="drop{k}" mocap="true" pos="0 0 -5"><geom type="capsule" size=".0014 .006" material="drop" contype="0" conaffinity="0"/></body>' for k in range(DROPS))}</worldbody></mujoco>''', files


def pack(part):
    v, n, t, f = part
    return np.array([len(v), len(n), len(t), len(f)], "<i4").tobytes() + b"".join(np.ascontiguousarray(a).astype(k).tobytes() for a, k in ((v, "<f4"), (n, "<f4"), (t, "<f4"), (f, "<i4")))


@functools.cache
def crop_parts():
    """What a crop shows in the simulated world, and its files."""
    shapes = dict(zip(("root", "stem", "leaves"), parsnip()))
    look = {"root": "root", "stem": "stalk", "leaves": "shrub_03"}
    files = {f"crop_{k}.msh": pack(p) for k, p in shapes.items()}
    assets = "".join(f'<mesh name="crop_{k}" file="crop_{k}.msh" inertia="shell"/>' for k in shapes) + materials(("shrub_03",), False)
    assets += '<texture name="root" type="2d" builtin="flat" width="256" height="256"/><material name="root" roughness=".62"><layer role="rgb" texture="root"/></material><material name="stalk" rgba=".42 .56 .24 1" roughness=".5"/>'
    return assets, "".join(f'<geom type="mesh" mesh="crop_{k}" material="{m}" contype="0" conaffinity="0" group="2" mass="0"/>' for k, m in look.items()), files


@functools.cache
def young_parts(i):
    """A young plant, as in crop_parts(). It belongs into the simulated world, because it bends."""
    shapes = {f"young{i}_{k}": put(p, (0, 0, -.018)) for k, p in zip(("stalk", "leaves"), sprite(20 + i, 5, .06, .06, .05, .002))}
    return ("".join(f'<mesh name="{k}" file="{k}.msh" inertia="shell"/>' for k in shapes),
            "".join(f'<geom type="mesh" mesh="{k}" material="{"stalk" if "stalk" in k else "shrub_03"}" contype="0" conaffinity="0" group="2" mass="0"/>' for k in shapes), {f"{k}.msh": pack(p) for k, p in shapes.items()})


@functools.cache
def can_parts():
    """The scanned can with the spout to the front, and the grip on top of it that we add, as in crop_parts()."""
    body = put(join(scans("watering_can_metal_01")), (0, 0, 0), spin(z=math.pi / 2))
    wood = join([put(block((.055, .0105, .0105), .004, .9), (0, 0, .235)), *(put(block((.005, .0165, .0145), .003, .9, (.3, .1)), (x, 0, .235)) for x in (-.022, .022))])
    strap = join([put(block((.0013, .008, .047), .0008, 2), (x, 0, .200)) for x in (-.0555, .0555)] + [put(block((.009, .008, .0013), .0008, 2), (x, 0, .158)) for x in (-.063, .063)]
                 + [put(tube([(0, 0, 0), (0, 0, .003)], .004, 12, 5), (s * .0565, 0, .235), spin(y=s * math.pi / 2)) for s in (-1, 1)])
    shapes = {"can_body": (body, "watering_can_metal_01"), "can_wood": (wood, "weathered_planks"), "can_strap": (strap, "strap")}
    assets = "".join(f'<mesh name="{k}" file="{k}.msh" inertia="shell"/>' for k in shapes) + materials(("watering_can_metal_01", "weathered_planks"), False) + '<material name="strap" rgba=".42 .42 .42 1" roughness=".45" metallic="1"/>'
    return assets, "".join(f'<geom type="mesh" mesh="{k}" material="{m}" contype="0" conaffinity="0" group="2" mass="0"/>' for k, (_, m) in shapes.items()), {f"{k}.msh": pack(p) for k, (p, _) in shapes.items()}


def root_skin():
    """Cream skin with thin brown rings and specks."""
    rng = np.random.default_rng(4)
    p = np.ones((256, 256, 3)) * np.array([.86, .77, .56]) * (1 + .05 * rng.normal(size=(256, 256, 1)))
    for _ in range(70):
        y, x, long = rng.integers(256), rng.integers(256), rng.integers(15, 120)
        p[y, np.arange(x, x + long) % 256] *= rng.uniform(.62, .85)
    return (255 * np.clip(p, 0, 1)).astype(np.uint8)


def materials(names=SCANS, extra=True):
    out = []
    for s in names:
        out.append("".join(f'<texture name="{s}_{k}" type="2d" builtin="flat" width="1024" height="1024" colorspace="{"sRGB" if k == "rgb" else "linear"}"/>' for k in ("rgb", "normal", "orm")))
    full = lambda name, s, color="1 1 1 1", rgb=True: (f'<material name="{name}" rgba="{color}">' + (f'<layer role="rgb" texture="{s}_rgb"/>' if rgb else "") + f'<layer role="normal" texture="{s}_normal"/><layer role="orm" texture="{s}_orm"/></material>')
    out += [full(s, s, TINT.get(s, "1 1 1 1")) for s in names]
    if extra:
        out += [full(k, "weathered_planks", c) for k, c in WOOD.items()]
        out.append('<material name="straw" rgba=".66 .50 .24 1" roughness=".7"/><material name="shade" rgba=".03 .025 .02 1" roughness="1"/><material name="glass" rgba=".03 .03 .032 1" roughness=".12" metallic="0" specular=".7"/><material name="strap" rgba=".16 .15 .14 1" roughness=".5" metallic="1"/>')
        out += [full(f"mound{i}", "farm_soil", ".88 .84 .8 1") for i in range(9)]
        out.append('<material name="drop" rgba=".80 .86 .90 1" roughness=".1"/><material name="water" rgba=".045 .065 .055 1" roughness=".04" metallic="0" specular=".6"/><material name="stalk" rgba=".42 .56 .24 1" roughness=".5"/><material name="steel" rgba=".62 .63 .64 1" roughness=".38" metallic="1"/>')
    return "".join(out)


@functools.cache
def picture(name):
    from PIL import Image
    return np.asarray(Image.open(FILES / f"{name}.jpg").convert("RGB"))


def fill(m):
    """Writes the pictures into a compiled model. MuJoCo itself does not read JPG files."""
    for t in range(m.ntex):
        name = m.texture(t).name
        if name == "root":
            m.tex_data[m.tex_adr[t]:m.tex_adr[t] + 256 * 256 * 3] = root_skin().ravel()
        if not (FILES / f"{name}.jpg").exists() or m.tex_width[t] != 1024:
            continue
        p = picture(name)
        if name in GAMMA:
            p = (255 * (p / 255) ** GAMMA[name]).astype(np.uint8)
        high, wide, deep = m.tex_height[t], m.tex_width[t], m.tex_nchannel[t]
        m.tex_data[m.tex_adr[t]:m.tex_adr[t] + high * wide * deep] = p.ravel()


# part of the day gone: light of the sky, light of the sun, its color, and its direction. After sunset the moon shines
HOURS = ((0, 27000, 95000, (1, .82, .62), (.85, .30, -.42)), (.12, 30000, 125000, (1, .90, .76), (.62, .45, -.62)), (.50, 30000, 125000, (1, .90, .76), (.40, .50, -.72)), (.62, 25000, 100000, (1, .68, .40), (-.65, .55, -.42)),
         (.70, 17000, 45000, (1, .56, .38), (-.80, .50, -.32)), (.78, 12500, 32000, (.50, .66, 1), (-.45, .55, -.65)), (1, 11000, 30000, (.46, .62, 1), (-.35, .55, -.70)))


class Stage:
    """Draws a world with the farm around it."""
    def __init__(self, world, graphics="OPENGL"):
        global mjrf
        from mujoco import mjrf  # here and not at the top, because a trial without pictures needs no graphics driver
        self.world = world
        scene, files = Farm(world.lay).xml()
        self.m = mujoco.MjModel.from_xml_string(scene, files)
        fill(self.m)
        self.d = mujoco.MjData(self.m)
        mujoco.mj_forward(self.m, self.d)
        config = mjrf.ContextConfig()
        config.graphics_api = getattr(mjrf.GraphicsApi, f"GRAPHICS_API_{graphics}")
        self.ctx = mjrf.Context(config)
        self.scene = self.ctx.create_scene(mjrf.SceneParams())
        self.scene.configure_from_model(self.m)
        self.farm = self.parts(self.m)
        self.farm_lights = mjrf.ModelLights(self.scene, self.farm[0])
        self.robot = self.parts(world.m)
        for k in range(world.m.nmat):  # the white of the arm, as paint and not as paper
            if world.m.material(k).name in ("white", "off_white"):
                world.m.mat_rgba[k, :3], world.m.mat_roughness[k], world.m.mat_metallic[k] = (.50, .50, .49), .5, 0
        self.targets, self.see = {}, mujoco.MjvScene(world.m, 4000)

    def hour(self):
        """Sets sky and sun to the time of the day. A day without an end stays at noon."""
        end = self.world.game.number["day_seconds"]
        share = min(self.world.game.seconds / end, 1) if end else .25
        row = lambda k: np.concatenate([np.atleast_1d(h[k]) for h in HOURS]).reshape(len(HOURS), -1)
        at = [np.array([np.interp(share, [h[0] for h in HOURS], c) for c in row(k).T]) for k in (1, 2, 3, 4)]
        air, sun = self.m.light("air").id, self.m.light("sun").id
        self.m.light_intensity[air], self.m.light_intensity[sun] = at[0][0], at[1][0]
        self.m.light_diffuse[sun], self.m.light_dir[sun] = at[2], at[3] / np.linalg.norm(at[3])
        night = float(np.interp(share, (.66, .80), (0, 1)))
        self.m.light_diffuse[air] = 1 - .45 * night, 1 - .25 * night, 1
        mujoco.mj_forward(self.m, self.d)

    def rain(self):
        """Drops on their way from the can to the ground, or from the spout into the can. They are only drawn."""
        w, rng = self.world, np.random.default_rng(int(self.world.game.seconds * 1000))
        self.d.mocap_pos[:] = (0, 0, -5)
        places = []
        if w.flows() and w.game.can > 0:
            eye, drops = w.drops()
            for k in range(DROPS):
                v = np.array(drops[k % len(drops)]) * rng.uniform(.85, 1.1) + rng.normal(0, .03, 3)
                places.append((eye, v, rng.uniform(0, .26), .05))
        elif w.d.qpos[w.q["button"]] > .02:
            x, y = w.lay["pump"][0] + CAN_STAND[0], w.lay["pump"][1] + CAN_STAND[1]
            for k in range(DROPS):
                places.append((np.array([x, y + .088, .29]) + rng.normal(0, .0022, 3) * [1, 1, 0], np.array([0, -.35, -.5]), rng.uniform(0, .125), .1))
        for k, (eye, v, t, low) in enumerate(places):
            p, way = eye + v * t - [0, 0, 4.905 * t * t], v - [0, 0, 9.81 * t]
            if p[2] > low:
                self.d.mocap_pos[k] = p
                mujoco.mju_quatZ2Vec(self.d.mocap_quat[k], way)
        mujoco.mj_kinematics(self.m, self.d)

    def parts(self, m):
        held = mjrf.ModelResources(self.ctx, m)
        shown = mjrf.ModelRenderables(self.scene, held)
        if m is not self.m:
            see = mujoco.MjvOption()
            see.geomgroup[:] = (0, 0, 1, 0, 0, 0)
            shown.set_options(see)
        return held, shown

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
        self.rain()
        self.farm_lights.update(self.d)
        self.farm[1].update(self.d)
        self.robot[1].update(w.d)
        for i in w.wet:
            self.m.material(f"mound{i}").rgba[:3] = .36, .33, .31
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
