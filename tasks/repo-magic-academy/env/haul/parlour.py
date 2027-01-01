"""What the good rooms are furnished with besides cabinets: a fire in its hearth, candles, cloth that hangs and lies,
turned legs, and a knight's harness. All of it is only seen, never felt.

As furniture has it, x goes along a wall, z up, and a thing looks along y.
"""

from __future__ import annotations

import math

import numpy as np

from haul.cabinets import board
from haul.fine import folds, globe, humps, lathe, net, shaded
from haul.fire import candle_flame
from haul.forms import curve, normals_of, sheet as skin_over
from haul.hardware import put, sheet as plate
from haul.joinery import cased, loft
from haul.paint import Paint, paint
from haul.shapes import Mesh, Model, Part, Skin, _round_rectangle, bounds, cylinder, ellipsoid, join, moved, parted, placed, ring, scaled, tube, upright
from haul.stuff import _halved, photographs, real, scan, wide_of

AGED = real("Metal007", "8a6b3c", rough=0.36)  # brass that nobody polishes
WAX, WICK = real("Plastic010", "d8c8a4", rough=0.45), real("Plastic012A", "141210", rough=0.9)
SOOT = [real("SurfaceImperfections003", c, rough=0.95, metal=1.0, wide=0.8) for c in ("433427", "3d2f24", "372b20", "31261d", "2b2119", "261d16", "201812", "1a130f", "140f0b", "0e0a08")]  # a metal is black where it is dark, other things shine a little
ASH, COALS = real("brown_mud_dry", "2a2724", rough=1.0, wide=0.35, bump=1.5), real("Lava004", "ff4a14", glow=0.8, wide=0.22)
BARK, SAWN = real("bark_brown_02", "19130e", rough=0.95, metal=1.0, wide=0.5), real("rough_wood", "4a3825", rough=0.9, wide=0.25)
PLATE, PLATE_EDGE, MAIL = real("Metal038", "9b9ea1", rough=0.32), real("Metal009", "b1b3b4", rough=0.26), real("hessian_230", "55565a", rough=0.42, metal=0.9, wide=0.15)
CHAR, CINDERS = (real("SurfaceImperfections003", c, rough=0.92, metal=1.0, wide=0.25, bump=2.0) for c in ("110e0b", "38332d"))
FLAME = "brass_candleholders:brass_candleholders_flame"
GRATE = real("Metal028", "262625", rough=0.55)
STRAP, PADDING = real("Leather030", "33241b", rough=0.6), real("Leather026", "1a1716", rough=0.85)
STAND, SHAFT = real("dark_wood", "4a2d1c", rough=0.42, wide=0.9, coat=0.25), real("rough_wood", "57422c", rough=0.6, wide=0.4)

# A turned leg: parts of its thickness, and of its height below the square block
LEG = ((0.42, 0.0), (0.62, 0.012), (0.66, 0.035), (0.44, 0.058), (0.40, 0.070), (0.56, 0.085), (0.58, 0.10), (0.46, 0.115), (0.52, 0.20), (0.78, 0.62), (0.86, 0.74), (0.74, 0.82), (0.50, 0.856), (0.46, 0.870), (0.84, 0.885), (0.90, 0.905), (0.84, 0.925), (0.56, 0.940), (0.54, 0.955), (0.86, 0.972), (0.92, 1.0))


# ---------------------------------------------------------------- boards, cloth and candles


def sawn(outline, x0, x1, edge=0.004) -> Mesh:
    """A board that stands along y, sawn out along places (y, z), with its edges broken."""
    p = np.asarray(outline, dtype=float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0:
        p = p[::-1]
    way = np.roll(p, -1, axis=0) - p
    out = np.column_stack([way[:, 1], -way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True)
    out = out + np.roll(out, 1, axis=0)
    p_in = p - edge * out / np.maximum((out**2).sum(axis=1, keepdims=True) / 2, 0.6)
    v, f = loft([np.column_stack([q, np.full(len(p), at)]) for q, at in ((p_in, x0), (p, x0 + edge), (p, x1 - edge), (p_in, x1))])
    return v[:, [2, 0, 1]], f


def turned_leg(high: float, thick: float) -> Mesh:
    """Of a table: a square block, and turned below it."""
    low = 0.80 * high
    return join(board(-thick / 2, thick / 2, -thick / 2, thick / 2, low, high), lathe([(0, 0), *((thick / 2 * r, low * z) for r, z in LEG), (0, low + 0.001)], 40))


def spread(grid, colour: Paint, back=False) -> Part:
    """Cloth through rows of points, with its photograph spread evenly on it."""
    g = np.asarray(grid, dtype=float)
    down, along = (np.cumsum(np.linalg.norm(np.diff(g, axis=k, prepend=np.take(g, [0], axis=k)), axis=2), axis=k).mean(axis=1 - k) for k in (0, 1))
    uv = np.stack(np.meshgrid(along, down), axis=2) / wide_of(colour)
    return Part(skin_over(g, normals_of(g, back), uv, back), colour._replace(lay="own"))


def bent(model: Model, wide: float, arm: float, to: float, dips=()) -> Model:
    """A scanned seat that is `wide`, bent until it fills what is solid of one: the seat 44 cm high, the back upright, the
    arms further forward, and their inner side, which was `arm` from the middle, now `to`. At its `dips`, that far from
    the middle, the back is raised by so much."""
    found = []
    for mesh, colour in model:
        x, y, z = np.asarray(mesh[0], dtype=float).T
        side, z = np.abs(x), np.interp(z, (0, 0.40, 0.83), (0, 0.437, 0.85))
        up = np.clip((z - 0.47) / 0.27, 0, 1)
        up = up**2 * (3 - 2 * up)
        z = z + sum(by * up * np.exp(-(((side - at) / 0.085) ** 2)) for at, by in dips)
        y = np.interp(y, (0, 0.16, 0.60, 0.72), (0, 0.195, 0.64, 0.72)) + 0.035 * up * np.clip((to - side) / 0.10, 0, 1)
        x = np.sign(x) * np.interp(side, (0, arm, wide / 2), (0, to, wide / 2)) * (1 - 0.035 * up)
        v = np.stack([x, y, z], axis=1)
        found.append(Part(Skin(v, mesh[1], mesh.uv, mesh.normals) if isinstance(mesh, Skin) else (v, mesh[1]), colour))
    return found


def velvet(mesh: Skin, colour: Paint, seed=0) -> Model:
    """What has been sat on for years: it is no longer even, and its nap lies this way here and that way there, so that it
    is a little darker or lighter in patches."""
    v, f, n, uv = _halved(*_halved(np.asarray(mesh[0], dtype=float), mesh[1], mesh.normals, mesh.uv))
    which = np.unique(np.round(v, 5), axis=0, return_inverse=True)[1].ravel()
    out = np.stack([np.bincount(which, n[:, k]) for k in range(3)], axis=1)[which]  # the same for all points at one place
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    high = lambda p: 0.0035 * humps(p, 0.17, seed, 2)
    slope = np.stack([high(v + 0.004 * way) - high(v - 0.004 * way) for way in np.eye(3)], axis=1) / 0.008
    n = n - slope + out * (slope * out).sum(axis=1, keepdims=True)
    rest, done = Skin(v + out * high(v)[:, None], f, uv, n / np.linalg.norm(n, axis=1, keepdims=True)), []
    for shade, up_to in zip((0.90, 0.95, 1.0, 1.05, 1.11), (-0.36, -0.12, 0.12, 0.36, 9.0)):
        part, rest = parted(rest, humps(rest[0], 0.15, seed + 5, 2) - up_to)
        if part is not None:
            done.append(Part(part, colour._replace(**{c: min(1.0, shade * getattr(colour, c)) for c in ("red", "green", "blue")})))
        if rest is None:
            break
    return done


def pillow(wide, long, high, seed=0) -> np.ndarray:
    """A pillow that lies on z = 0, as rows of points: drawn in between its corners, with creases that run from them."""
    u, v = np.meshgrid(np.linspace(-1, 1, 65), np.linspace(-1, 1, 53), indexing="ij")
    full_ = ((1 - u**6) * (1 - v**6)) ** 0.42 * (1 - 0.16 * (u**2 + v**2))
    x, y = u * wide / 2 * (1 - 0.055 * (1 - v**2)), v * long / 2 * (1 - 0.085 * (1 - u**2))
    flat = np.stack([x, y, 0 * x], axis=2).reshape(-1, 3)
    crease, line = humps(flat, 0.10, seed).reshape(u.shape), folds(flat * (1.0, 0.6, 1.0), 0.09, seed + 2, 0.13).reshape(u.shape)
    pull = np.sin(9 * np.arctan2(np.abs(v), np.abs(u)) + seed) * (np.abs(u * v)) ** 1.5
    return np.dstack([x, y, high * full_ * (1 + 0.04 * crease + 0.08 * line + 0.12 * pull) * (1 - 0.18 * np.exp(-((u / 0.45) ** 2) - (v / 0.5) ** 2))])


def flame(x, y, z, high=0.032) -> Model:
    """One of a candle."""
    return candle_flame(high, (x, y, z))


def candlestick(x, y, z, high=0.13) -> Model:
    """Of brass, with a candle that has burnt down some way and is out."""
    foot = [(0.046, 0.0), (0.046, 0.003), (0.043, 0.007), (0.034, 0.010), (0.030, 0.014), (0.031, 0.018), (0.016, 0.026), (0.009, 0.034), (0.008, 0.044), (0.013, 0.050), (0.014, 0.056), (0.008, 0.063), (0.0065, 0.080), (0.008, 0.106), (0.013, 0.114), (0.014, 0.119), (0.009, 0.124), (0.012, 0.130), (0.024, 0.134), (0.026, 0.138), (0.025, 0.140), (0.014, 0.139), (0.013, 0.141), (0.0135, 0.158), (0.015, 0.160), (0.0115, 0.161)]
    r, top = 0.0105, 0.158 + high
    body = [(r, 0.150), (0.99 * r, top - 0.012), (1.03 * r, top - 0.003), (0.86 * r, top), (0.45 * r, top - 0.005)]
    runs = [moved(tube([(0.92 * r, 0, top - 0.001), (1.05 * r, 0, top - 0.010), (1.06 * r, 0, top - long), (1.02 * r, 0, top - long - 0.004)], [0.0010, 0.0016, 0.0024, 0.0008], 8), yaw=a) for a, long in ((0.4, 0.045), (1.7, 0.022), (2.6, 0.070), (4.4, 0.034))]
    wick = tube([(0, 0, top - 0.007), (0.0006, 0, top + 0.002), (0.0030, 0, top + 0.007)], 0.0008, 6)
    return placed([Part(lathe([(0, 0), *foot, (0, 0.161)], 48), AGED), Part(join(lathe([(0, 0.150), *body, (0, top - 0.005)], 32), *runs), WAX), Part(wick, WICK)], (x, y, z))


# ---------------------------------------------------------------- a fire


def brickwork(x0, x1, z0, z1, seed=0) -> list[Mesh]:
    """Fire bricks with worn edges, no two of them quite level, on something that looks along y."""
    rng, found = np.random.default_rng(seed), []
    edge, deep = np.array([0, 0.003, 0.010]), np.array([0.0100, 0.0030, 0.0])
    for row, low in enumerate(np.arange(z0, z1, 0.0735)):
        for a in np.arange(x0 - (0.108 if row % 2 else 0.0), x1, 0.216):
            left, right, high = max(a, x0) + 0.0035, min(a + 0.216, x1) - 0.0035, min(low + 0.0665, z1)
            if right - left > 0.023:
                x, z = np.meshgrid(*(np.concatenate([p + edge, np.linspace(p + 0.010, q - 0.010, n)[1:-1], q - edge[::-1]])[::way] for p, q, n, way in ((left, right, 9, -1), (low, high, 4, 1))))
                back = np.maximum(np.interp(np.minimum(x - left, right - x), edge, deep), np.interp(np.minimum(z - low, high - z), edge, deep))
                p = np.stack([x, rng.uniform(-0.0025, 0.0015) - back, z], axis=2)
                p[..., 1] += (back < 0.005) * 0.0018 * humps(p.reshape(-1, 3), 0.045, seed).reshape(x.shape)
                found.append(net(p))
    return found


def sooty(bricks: list[Mesh], seed=0) -> Model:
    """Bricks around a fire: each has its own shade, and they are black where the smoke goes up."""
    rng, (v, f) = np.random.default_rng(seed), join(*bricks)
    x, _, z = v.T
    soot = 0.20 + 0.15 * humps(v, 0.13, seed) + 0.80 * np.exp(-((x / (0.14 + 0.40 * z)) ** 2)) * np.clip((z - 0.20) / 0.34, 0, 1) + 0.30 * np.clip((z - 0.42) / 0.28, 0, 1)
    soot += np.concatenate([np.full(len(brick[0]), rng.normal(0, 0.08)) for brick in bricks])
    rest, found = Skin(v, f, np.column_stack([soot, soot]), 0 * v), []
    for colour, up_to in zip(SOOT, [*(np.arange(1, len(SOOT)) / len(SOOT)), 9.0]):
        part, rest = parted(rest, rest.uv[:, 0] - up_to)
        if part is not None:
            found.append(Part((part[0], part[1]), colour))
        if rest is None:
            break
    return found


def burning_log(long: float, r: float, seed: int, split=False) -> Model:
    """Firewood along x that lies in a fire, round or split. Its ends still have their bark, its middle is coal, with
    ashes on it and embers below. Its middle is the origin."""
    a, z = np.arange(40) * math.tau / 40, np.linspace(-long / 2, long / 2, 52)
    way, far = np.stack([np.cos(a), np.sin(a), 0 * a], axis=1), np.ones(40)
    for flat in (seed, seed + 1.9) if split else ():
        far = np.minimum(far, 0.42 / np.maximum(np.cos(a - flat), 0.2))
    p = way[None] * r + z[:, None, None] * (0, 0, 1)
    rough, fine_ = (humps(p.reshape(-1, 3), k * r, seed).reshape(len(z), -1) for k in (0.55, 0.22))
    size = far * (1 + 0.10 * rough + 0.045 * fine_ + 0.05 * np.sin(9 * z + seed)[:, None]) - 0.16 * np.exp(-((z / (0.28 * long)) ** 2))[:, None]
    crooked = np.stack([0.012 * np.sin(7 * z + seed), 0.010 * np.cos(9 * z + seed), 0 * z], axis=1)
    whole = net(way[None] * (r * size)[..., None] + p * (0, 0, 1) + crooked[:, None], True)

    def burnt(v):
        return 1 - np.abs(v[:, 2]) / (0.36 * long) + 0.45 * humps(v, 0.7 * r, seed + 3)

    model = []
    for mesh, colour in shaded(whole, np.clip(0.5 + burnt(whole[0]), 0, 1), (BARK, CHAR)):
        if colour != CHAR:
            model.append(Part(mesh, colour))
            continue
        glowing = 1.3 * mesh[0][:, 0] / r - 1.0 + 0.9 * humps(mesh[0], 0.30 * r, seed + 5)
        for part, shade in shaded(mesh, np.clip(0.5 + glowing, 0, 1), (CHAR, COALS)):
            model += [Part(part, shade)] if shade != CHAR else shaded(part, np.clip(0.75 * humps(part[0], 0.8 * r, seed + 8) - 0.55 * part[0][:, 0] / r - 0.25, 0, 1), (CHAR, CINDERS))
    off = 0.3 * r if split else 0.0
    ends = [Part(moved(cylinder((0.50 if split else 0.80) * r, 0.001, sides=30), (0.012 * math.sin(7 * at + seed) - off * math.cos(seed + 0.95), 0.010 * math.cos(9 * at + seed) - off * math.sin(seed + 0.95), at)), SAWN) for at in (-long / 2, long / 2)]
    return placed([*model, *ends], lean=math.pi / 2)


def embers(seed=0) -> Model:
    """Ashes on a hearth, and lumps of coal in them that still glow."""
    x, y = np.meshgrid(np.linspace(-0.36, 0.36, 90), np.linspace(0.052, 0.290, 34), indexing="ij")
    hill, flat = np.exp(-((x / 0.23) ** 2) - ((y - 0.165) / 0.075) ** 2), np.stack([x, y, 0 * x], axis=2).reshape(-1, 3)
    rough, fine_ = (humps(flat, wide, seed + 3).reshape(x.shape) for wide in (0.05, 0.016))
    edge = np.clip(np.minimum(0.36 - np.abs(x), 0.290 - y) / 0.05, 0, 1)
    model = shaded(net(np.stack([x, y, 0.004 + 0.012 * edge + 0.040 * hill + 0.006 * edge * rough + 0.0025 * fine_ - 0.010 * (1 - edge)], axis=2)), np.clip(0.5 + (1.5 * hill - 1.05 + 0.55 * fine_).ravel(), 0, 1), (ASH, COALS))
    rng, lumps = np.random.default_rng(seed), {}
    v, f = globe(2)
    for _ in range(150):
        u, w = rng.normal(0, (0.135, 0.050))
        if abs(u) > 0.31 or not 0.075 < 0.165 + w < 0.275:
            continue
        shape = v * (1 + rng.uniform(-0.22, 0.22, len(v)))[:, None] * rng.uniform(0.008, 0.021, 3)
        ground = 0.016 + 0.040 * math.exp(-((u / 0.23) ** 2) - (w / 0.075) ** 2)
        lumps.setdefault((CHAR, CHAR, ASH, COALS)[rng.integers(0, 4)], []).append(moved((shape, f), (u, 0.165 + w, ground + 0.004), rng.uniform(0, 6)))
    return model + [Part(join(*some), colour) for colour, some in lumps.items()]


def tongues(places, seed=0) -> Model:
    """What burns on logs: the photograph of a flame, drawn out and bent, each time another way. Each has soft yellow tips,
    and a high one is white inside. They look along y, and a log should hide where they begin. A place is x, y, z and how high."""
    if not photographs(FLAME):
        return [Part(join(*(moved(ellipsoid((high / 9, high / 11, high / 2), rings=8, sides=10), (x, y, z + high / 2)) for x, y, z, high in places)), paint("ff8a2a", glow=3.0, clear=0.4))]
    rng, tips, hearts = np.random.default_rng(seed), [], []
    t, s = np.meshgrid(np.linspace(0, 1, 22), np.linspace(-1, 1, 9), indexing="ij")
    for x, y, z, high in places:
        broad, (a, b, c) = 0.012 + 0.36 * high, rng.uniform(0, math.tau, 3)
        for some, up, ahead, wide, uv in ((tips, 1.12 * t, 0.0, 1.0, (0.5 + 0.15 * s, 0.60 + 0.355 * t)), (hearts, 0.72 * t, 0.006, 0.85, (0.5 + 0.20 * s, 0.085 + 0.88 * t)))[:1 if high < 0.14 else 2]:
            lean = broad * (0.30 * np.sin(4.2 * up + a) + 0.22 * np.sin(9.5 * up + b)) * up**1.2
            half = wide * broad / 2 * (1 + 0.28 * np.sin(8 * up + c) * up)
            p = np.stack([x + lean + s * half, y + ahead + 0.10 * broad * np.sin(3 * up + b) * up - 0.15 * broad * s**2, z + high * up - ahead], axis=2)
            some.append(skin_over(p, normals_of(p), np.stack(uv, axis=2)))
    return [Part(join(*some), real(FLAME, glow=glow, lay="own")) for some, glow in ((tips, 1.0), (hearts, 0.45)) if some]


def hearth() -> Model:
    """What is in a fireplace whose opening is 0.79 m wide and 0.71 m high: blackened bricks from y = 0.05 on, a grate, and
    logs that have burnt for a while."""
    walls = [(brickwork(-0.364, 0.364, 0.005, 0.715, 1), (0, 0.050, 0), 0.0), (brickwork(0, 0.225, 0.005, 0.715, 2), (0.364, 0.050, 0), 1.463), (brickwork(0, 0.225, 0.005, 0.715, 3), (-0.388, 0.2737, 0), -1.463)]
    black = [board(-0.41, 0.41, 0, 0.042, 0, 0.74), board(-0.41, 0.41, 0.040, 0.275, 0.706, 0.716), *(moved(board(0, 0.225, -0.03, -0.007, 0, 0.72), at, yaw) for _, at, yaw in walls[1:])]
    model = [Part(join(*black), SOOT[-1]), *sooty([moved(mesh, at, yaw) for wall, at, yaw in walls for mesh in wall], 4), *embers(2)]
    iron, brass = [], []
    ball = lathe([(0, 0), (0.013, 0.0), (0.013, 0.004), (0.007, 0.010), (0.010, 0.016), (0.018, 0.026), (0.021, 0.038), (0.018, 0.050), (0.009, 0.058), (0.005, 0.061), (0.006, 0.066), (0.003, 0.071), (0, 0.072)], 36)
    for x in (0.235, -0.235):
        iron += [tube([(x, 0.075, 0.0), (x, 0.080, 0.070), (x, 0.100, 0.082), (x, 0.268, 0.082)], 0.0085, 12), board(x - 0.010, x + 0.010, 0.258, 0.278, 0.0, 0.200)]
        iron += [tube([(x + t * 0.050, 0.292, 0.006), (x + t * 0.040, 0.284, 0.030), (x, 0.270, 0.046)], [0.010, 0.0075, 0.008], 12) for t in (1, -1)]
        brass.append(moved(ball, (x, 0.268, 0.200)))
    iron += [tube([(-0.245, 0.268, z), (-0.10, 0.284, z), (0.10, 0.284, z), (0.245, 0.268, z)], 0.0050, 10) for z in (0.055, 0.088, 0.121)]
    for at, turn, up, long, r, seed, split in (((0.02, 0.112, 0.138), 0.03, 0.0, 0.56, 0.049, 1, False), ((-0.02, 0.212, 0.134), -0.05, 0.02, 0.54, 0.047, 2, True), ((0.04, 0.158, 0.214), 0.20, -0.11, 0.48, 0.045, 3, True), ((-0.10, 0.180, 0.268), -0.45, 0.30, 0.32, 0.030, 4, False)):
        model += placed(burning_log(long, r, seed, split), at, turn, up)
    flames = [(-0.212, 0.117, 0.152, 0.102), (-0.169, 0.125, 0.156, 0.086), (-0.138, 0.125, 0.164, 0.150), (-0.093, 0.116, 0.173, 0.237), (-0.050, 0.122, 0.182, 0.340), (-0.007, 0.102, 0.184, 0.309), (0.039, 0.109, 0.178, 0.309), (0.085, 0.096, 0.169, 0.204), (0.128, 0.119, 0.160, 0.115), (0.170, 0.102, 0.154, 0.105), (0.207, 0.118, 0.151, 0.095)]
    model += tongues(flames, 3)
    return [*model, Part(join(*iron), GRATE), Part(join(*brass), AGED)]


# ---------------------------------------------------------------- a harness


def _rings(path, wide, deep, keel=0.0, sides=36, front=(0, 1, 0), first=0.0, last=360.0) -> np.ndarray:
    """Outlines around a limb: where its middle is, half its width and half its depth there, and how far its front comes
    to an edge. Angles go from its right side over its front."""
    p, front = np.asarray(path, dtype=float), np.asarray(front, dtype=float)
    along = np.gradient(p, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    ahead = front - along * (along @ front)[:, None]
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    side = np.cross(ahead, along)
    a = np.radians(np.linspace(first, last, sides, endpoint=last - first < 359))
    wide, deep, keel = (np.broadcast_to(np.asarray(x, dtype=float), len(p))[:, None] for x in (wide, deep, keel))
    out = deep * np.sin(a) + keel * np.maximum(np.sin(a), 0) ** 14
    return p[:, None] + (wide * np.cos(a))[..., None] * side[:, None] + out[..., None] * ahead[:, None]


def _studs(places, ways, radius=0.0038) -> list[Mesh]:
    head = lathe([(0, 0), (radius, 0.0), (0.9 * radius, 0.4 * radius), (0.5 * radius, 0.68 * radius), (0, 0.75 * radius)], 10)
    return [put(head, at, way) for at, way in zip(places, ways)]


def _buckle(at, out, long=0.060, wide=0.013) -> Model:
    """A strap with its buckle. It hangs upright on something that looks along `out`."""
    strap = board(-wide / 2, wide / 2, 0.0, 0.0024, -long / 2, long / 2)
    frame = tube(np.pad(_round_rectangle(0.0090, 0.0075, 0.002, 2), ((0, 1), (0, 0)), mode="wrap") @ np.array([[1, 0, 0], [0, 0, 1]]) + (0, 0.0036, 0.006), 0.0010, 5)
    return placed([Part(strap, STRAP), Part(join(frame, tube([(0, 0.0040, -0.003), (0, 0.0050, 0.014)], 0.0008, 4)), AGED)], at, math.atan2(-out[0], out[1]))


def harness(y=0.22) -> Model:
    """A knight's, on a stand, with a spear: plates with rolled edges that slide over each other, rivets and straps.
    y is where its middle is."""
    steel, bright, brass, dark, mail, holes = ([] for _ in range(6))
    straps: Model = []

    def add(rings, around=False, edge=0.0021) -> None:
        """Sheet metal through rows of points, or all around a limb, with its edge rolled over."""
        rings = np.asarray(rings, dtype=float)
        v, f = net(rings, around)
        out = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        steel.append((v, f if (out * (v[f[:, 0]] - v.mean(axis=0))).sum() > 0 else f[:, ::-1]))
        for line in (rings[0], rings[-1]) if around else (np.vstack([rings[0], rings[1:, -1], rings[-1, -2::-1], rings[-2:0:-1, 0]]),):
            bright.append(tube(np.vstack([line, line[:2]]), edge, 4))

    for s in (1, -1):
        hip, knee, ankle = np.array([0.088 * s, y - 0.005, 0.800]), np.array([0.095 * s, y + 0.010, 0.500]), np.array([0.100 * s, y - 0.012, 0.155])
        dark.append(tube([ankle - (0, 0, 0.05), ankle, knee, hip, hip + (0, 0, 0.06)], [0.034, 0.036, 0.046, 0.062, 0.070], 16))
        for k in range(8):  # the foot, from its toe on
            rows = []
            for t in np.linspace(0.020 * k, 0.020 * k + 0.027, 3):
                u = t / 0.168
                rows.append([(0.100 * s + 0.0105 * s * (1 - u) + (0.012 + 0.032 * u**0.5) * math.cos(q), y + 0.152 - t, 0.082 + (0.012 + 0.048 * u**1.2) * math.sin(q)) for q in np.radians(np.linspace(0, 180, 17))])
            steel.append(plate(rows, 0.0018))
            bright.append(tube(rows[-1], 0.0015, 5))
            brass += _studs([rows[1][3], rows[1][-4]], [(0.9, 0, 0.45), (-0.9, 0, 0.45)], 0.0026)
        steel.append(moved(ellipsoid((0.043, 0.046, 0.040), rings=10, sides=20), (0.100 * s, y - 0.028, 0.112)))
        shin = curve([ankle - (0, 0, 0.040), ankle, ankle + (0.002 * s, 0.002, 0.10), ankle + (0, 0.006, 0.20), knee - (0, 0.002, 0.075)], 14)
        size = np.interp(np.linspace(0, 1, 14), [0, 0.12, 0.35, 0.68, 0.9, 1.0], [0.050, 0.043, 0.049, 0.060, 0.055, 0.057])
        add(_rings(shin, size, size * 1.08, 0.007), True)
        seam = _rings(shin, size + 0.0006, size * 1.08 + 0.0006)[:, 0 if s > 0 else 18]
        bright.append(tube(seam, 0.0013, 5))
        for k in (3, 10):
            brass.append(put(board(-0.007, 0.007, -0.013, 0.013, 0, 0.0016), seam[k], (s, 0, 0)))
            straps += _buckle(_rings(shin, size + 0.0012, size * 1.08 + 0.0012)[k, 32 if s > 0 else 22], (s * 0.77, -0.64), 0.040)
        for w_, d_, z0, z1 in ((0.0600, 0.066, -0.088, -0.052), (0.0625, 0.069, -0.064, -0.030), (0.0640, 0.071, 0.030, 0.064), (0.0635, 0.069, 0.052, 0.090)):
            add(_rings([knee + (0, 0, z) for z in (z0, (z0 + z1) / 2, z1)], w_, d_, 0.008, 21, first=-12, last=192))
        cup = [(0.022, -0.050), (0.046, -0.040), (0.062, -0.022), (0.068, 0.0), (0.062, 0.022), (0.046, 0.040), (0.022, 0.050)]
        add(_rings([knee + (0, 0.010, z) for _, z in cup], [r * 0.99 for r, _ in cup], [r * 1.12 for r, _ in cup], 0.010, 23, first=0, last=180))
        fan = [(0.0, -0.030), (0.030, -0.040), (0.052, -0.018), (0.046, 0.0), (0.052, 0.018), (0.030, 0.040), (0.0, 0.030)]
        steel.append(moved(upright(fan, 0.0011), knee + (0.066 * s, 0.018, 0), math.pi / 2 - 0.16 * s))
        bright.append(moved(tube(np.array([(p, 0, q) for p, q in [*fan, fan[0], fan[1]]]), 0.0019, 5), knee + (0.066 * s, 0.018, 0), math.pi / 2 - 0.16 * s))
        brass += _studs([knee + (0.069 * s, 0.018, 0)], [(s, 0, 0)], 0.007)
        thigh = curve([knee + (0, -0.004, 0.070), knee + (0, -0.006, 0.17), hip + (0, 0, -0.03), hip + (0, 0, 0.03)], 10)
        thigh = _rings(thigh, np.linspace(0.062, 0.079, 10), np.linspace(0.066, 0.083, 10), 0.008)
        add(thigh, True)
        straps += _buckle(thigh[4, 33 if s > 0 else 21] + (0.0010 * s, 0, 0), (s * 0.88, -0.47), 0.070)

    # The skirt of lames, and a plate over each thigh
    mail.append(loft([_rings([(0, y - 0.004, z), (0, y - 0.004, z + 0.01)], w_, d_)[0] for z, w_, d_ in ((0.735, 0.172, 0.118), (0.80, 0.165, 0.116), (0.90, 0.138, 0.102))]))
    for k in range(4):
        z = 0.905 - 0.036 * k
        add(_rings([(0, y, z - 0.044), (0, y, z - 0.022), (0, y, z)], np.array([0.150, 0.146, 0.141]) + 0.0085 * k, np.array([0.112, 0.109, 0.105]) + 0.0050 * k, 0.010, 56), True)
        brass += _studs([(sx * (0.150 + 0.0085 * k) * math.cos(0.75), y + (0.112 + 0.005 * k) * math.sin(0.75), z - 0.030) for sx in (1, -1)], [(sx * 0.7, 0.75, 0.1) for sx in (1, -1)])
    for s in (1, -1):
        rows = _rings([(0.092 * s, y + 0.012, z) for z in (0.602, 0.625, 0.68, 0.74, 0.775)], [0.030, 0.060, 0.076, 0.080, 0.078], [0.112, 0.120, 0.120, 0.117, 0.114], 0.008, 23, first=22, last=158)
        add(rows)
        bright += [tube([row[round(22 * t)] + (0, 0.0012, 0) for row in rows], 0.0016, 5) for t in (0.40, 0.62)]
        for t in np.arccos((0.092 * s + np.array([-0.028, 0.028])) / 0.1735):
            straps += _buckle((0.1735 * math.cos(t), y + 0.1255 * math.sin(t) + 0.0045, 0.782), (math.cos(t) / 0.1735, math.sin(t) / 0.1255), 0.052)

    # Breast and back, and a second plate over the belly, which comes to a point
    chest = curve([(0.880, 0.139, 0.106, 0.110), (0.905, 0.134, 0.106, 0.106), (0.930, 0.137, 0.115, 0.108), (0.98, 0.153, 0.136, 0.116), (1.04, 0.167, 0.147, 0.121), (1.10, 0.176, 0.147, 0.123), (1.16, 0.176, 0.138, 0.120), (1.215, 0.163, 0.120, 0.112), (1.262, 0.130, 0.095, 0.098), (1.290, 0.088, 0.075, 0.080)], 60).T

    def trunk(z, a, more=0.0) -> np.ndarray:
        z, a = np.broadcast_arrays(np.asarray(z, dtype=float), np.asarray(a, dtype=float))
        wide, front, back = (np.interp(z, chest[0], side) + more for side in chest[1:])
        keel = 0.013 * np.clip((z - 0.90) / 0.05, 0, 1) * np.clip((1.27 - z) / 0.08, 0, 1) * np.maximum(np.sin(a), 0) ** 24
        return np.stack([wide * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.88, y + np.where(np.sin(a) > 0, front, back) * np.sin(a) + keel, z], axis=-1)

    add(trunk(np.linspace(0.880, 1.290, 28)[:, None], np.arange(72) * math.tau / 72), True)
    a = np.radians(np.linspace(22, 158, 31))
    belly = trunk(0.892 + (0.040 + 0.145 * np.sin(a) ** 3) * np.linspace(0, 1, 12)[:, None], a, 0.0035)
    add(belly)
    brass += _studs([belly[-1, 15] + (0, 0.002, -0.016)], [(0, 1, 0.1)], 0.0065)
    for s in (1, -1):
        side = trunk(np.linspace(0.890, 1.180, 9), 0.0 if s > 0 else math.pi, 0.001)
        bright.append(tube(side, 0.0017, 5))
        straps += _buckle(side[2] + (0.0008 * s, 0, 0), (s, 0), 0.050, 0.016)
    for k in range(4):  # the neck
        r = 0.098 - 0.008 * k
        add(_rings([(0, y + 0.004, z + 0.023 * k) for z in (1.268, 1.284, 1.300)], [r, r - 0.004, r - 0.006], [r - 0.002, r - 0.005, r - 0.007], 0.004, 44), True)

    for s in (1, -1):
        shoulder, elbow = np.array([0.186 * s, y - 0.004, 1.195]), np.array([0.214 * s, y - 0.012, 0.985])
        wrist = np.array([0.232, y + 0.130, 0.905]) if s > 0 else np.array([-0.214, y + 0.090, 0.800])
        way = (wrist - elbow) / np.linalg.norm(wrist - elbow)
        dark.append(tube([shoulder, elbow, wrist], [0.046, 0.038, 0.030], 16))
        mail.append(moved(ellipsoid((0.052, 0.074, 0.075), rings=10, sides=20), (0.150 * s, y, 1.170)))
        for k in range(7):  # lames over the shoulder, from the neck to the arm
            rows = []
            for t in np.linspace(0, 1, 4):
                u = (k + 1.28 * t) / 7
                q, f = np.radians(-62 + 160 * u), np.radians(np.linspace(-82, 82, 19))
                r = 0.082 - 0.016 * u + 0.0045 * t
                rows.append(shoulder - (0, 0, 0.100 * max(0.0, u - 0.40)) + (r * np.cos(f))[:, None] * (s * math.sin(q), 0, math.cos(q)) + ((r + 0.012) * np.sin(f))[:, None] * (0, 1, 0))
            add(np.array(rows)[:, ::-s])
            brass += _studs([rows[2][2], rows[2][-3]], [(s * 0.3, -1, 0.1), (s * 0.3, 1, 0.1)], 0.0032)
        disc_ = [(0, 0), (0.046, 0.0), (0.050, 0.002), (0.051, 0.005), (0.049, 0.007), (0.046, 0.006), (0.040, 0.007), (0.020, 0.013), (0.012, 0.015), (0.011, 0.018), (0.006, 0.022), (0, 0.023)]
        steel.append(put(lathe(disc_, 40), (0.146 * s, y + 0.098, 1.150), (0.42 * s, 1, 0.10)))  # it hangs before the armpit
        add(_rings([shoulder + (elbow - shoulder) * t for t in np.linspace(0.42, 0.86, 6)], np.linspace(0.050, 0.046, 6), np.linspace(0.053, 0.048, 6), 0.003, 32), True)
        fore = np.interp(np.linspace(0, 1, 8), [0, 0.35, 1], [0.045, 0.047, 0.034])
        add(_rings([elbow + (wrist - elbow) * t for t in np.linspace(0.16, 0.92, 8)], fore, fore, 0.002, 32, front=(0, 0, 1)), True)
        cup, back = lathe([(0.050, -0.010), (0.053, 0.0), (0.050, 0.014), (0.040, 0.030), (0.024, 0.041), (0.010, 0.046), (0.0005, 0.050)], 32), np.array([s * 0.30, -0.80, -0.45])
        steel.append(put(cup, elbow + 0.014 * back, back))
        bright.append(put(ring(0.0535, 0.0022, sides=32, around=6), elbow + 0.014 * back, back))
        wing = [(0.044 * math.cos(t) * (1 + 0.10 * math.cos(6 * t)), 0.052 * math.sin(t) * (1 + 0.10 * math.cos(6 * t))) for t in np.arange(48) * math.tau / 48]
        steel.append(moved(upright(wing, 0.0011), elbow + (0.052 * s, 0.004, 0.0), math.pi / 2, 0.3))
        bright.append(moved(tube(np.array([(p, 0, q) for p, q in [*wing, *wing[:2]]]), 0.0018, 5), elbow + (0.052 * s, 0.004, 0.0), math.pi / 2, 0.3))
        brass += _studs([elbow + (0.054 * s, 0.004, 0.0)], [(s, 0, 0)], 0.007)
        add(_rings([wrist - way * 0.075, wrist - way * 0.040, wrist], [0.060, 0.048, 0.037], [0.058, 0.046, 0.036], 0.002, 32, front=(0, 0, 1)), True)
        if s > 0:  # it holds the spear
            for k in range(4):
                z, q = wrist[2] + 0.034 - 0.021 * k, np.radians(np.linspace(-150, 95, 13))
                round_ = np.stack([np.cos(q), np.sin(q), 0 * q], axis=1)
                dark.append(tube((0.240, y + 0.160, z) + 0.024 * round_, 0.0088, 8))
                for i in (0, 4, 8):
                    add([(0.240, y + 0.160, z + dz) + 0.0335 * round_[i : i + 5] for dz in (-0.0098, 0.0, 0.0098)], edge=0.0013)
            add(_rings([wrist, wrist + (0.004, 0.022, 0.001), wrist + (0.004, 0.040, 0.0)], [0.030, 0.030, 0.024], [0.040, 0.046, 0.044], 0.0, 28, front=(0, 0, 1)), True)
        else:  # it hangs, half closed
            hand = curve([wrist - way * 0.004, wrist + way * 0.045, wrist + way * 0.085, wrist + way * 0.085 + (0.002, 0.006, -0.042), wrist + way * 0.085 + (0.004, -0.012, -0.078)], 19)
            wide, deep = np.interp(np.arange(19), [0, 6, 10, 18], [0.038, 0.043, 0.041, 0.033]), np.interp(np.arange(19), [0, 8, 18], [0.027, 0.024, 0.014])
            dark.append(net(_rings(hand, wide - 0.004, deep - 0.003, front=(-0.75, 0.6, 0.25), sides=18), True))
            for k in range(8):
                part = slice(2 * k, 2 * k + 4)
                add(_rings(hand[part], wide[part] - 0.0012 * k / 8, deep[part] + np.linspace(0.0, 0.0028, len(hand[part])), 0.0, 17, front=(-0.75, 0.6, 0.25), first=-12, last=192), edge=0.0015)
            thumb = curve([wrist + way * 0.020 + (0.020, 0.026, 0), wrist + way * 0.050 + (0.026, 0.036, -0.004), wrist + way * 0.078 + (0.022, 0.034, -0.012)], 7)
            dark.append(tube(thumb, 0.0100, 9))
            for part in (slice(0, 4), slice(3, 7)):
                add(_rings(thumb[part], 0.0125, 0.0130, 0.0, 11, front=(0.3, 0.9, 0.2), first=-8, last=188), edge=0.0012)

    # The helmet: a skull with a comb, a collar at its back, and a visor that comes to a point and is full of holes
    shape = curve([(1.348, 0.070, 0.080, 0.078), (1.385, 0.080, 0.098, 0.094), (1.43, 0.090, 0.110, 0.107), (1.48, 0.096, 0.113, 0.115), (1.53, 0.098, 0.111, 0.118), (1.575, 0.092, 0.103, 0.112), (1.612, 0.074, 0.083, 0.092), (1.638, 0.045, 0.052, 0.060), (1.652, 0.010, 0.012, 0.016)], 50).T

    def head(z, a, more=0.0, beak=0.0) -> np.ndarray:
        z, a = np.broadcast_arrays(np.asarray(z, dtype=float), np.asarray(a, dtype=float))
        wide, front, back = (np.interp(z, shape[0], side) + more for side in shape[1:])
        return np.stack([wide * np.cos(a), y + np.where(np.sin(a) > 0, front, back) * np.sin(a) + 0.004 * np.maximum(np.sin(a), 0) ** 20 + beak * np.maximum(np.sin(a), 0) ** 5, z], axis=-1)

    dark.append(net(head(np.linspace(1.348, 1.650, 16)[:, None], np.arange(36) * math.tau / 36, -0.005), True))
    add(head(np.linspace(1.348, 1.651, 20)[:, None], np.radians(np.linspace(163, 377, 41))))
    add(head(np.linspace(1.539, 1.651, 9)[:, None], np.radians(np.linspace(14, 166, 29)), 0.0008))
    high, a = np.linspace(1.352, 1.522, 14), np.radians(np.linspace(7, 173, 35))
    beak = np.interp(high, [1.352, 1.40, 1.455, 1.490, 1.522], [0.004, 0.018, 0.040, 0.036, 0.012])[:, None]
    visor = head(high[:, None], a, 0.0035, beak)
    add(visor)
    steel.append(sawn([(y + 0.108, 1.580), (y + 0.093, 1.622), (y + 0.058, 1.652), (y + 0.012, 1.668), (y - 0.025, 1.668), (y - 0.072, 1.650), (y - 0.106, 1.618), (y - 0.126, 1.575), (y - 0.124, 1.535), (y - 0.112, 1.535), (y - 0.104, 1.575), (y - 0.085, 1.610), (y - 0.055, 1.634), (y - 0.015, 1.648), (y + 0.014, 1.648), (y + 0.048, 1.634), (y + 0.078, 1.608), (y + 0.098, 1.575)], -0.0022, 0.0022, 0.0008))
    for s in (1, -1):
        for i, j in np.ndindex(6, 4):
            z, t = np.array([1.395, 1.420, 1.445, 1.505])[j], math.pi / 2 - s * (0.30 + 0.115 * i + 0.05 * (j % 2))
            at, left, up = (head(p, q, 0.0045, np.interp(p, high, beak[:, 0])) for p, q in ((z, t), (z, t + 0.02), (z + 0.004, t)))
            holes.append(put(cylinder(0.0024, 0.0005, sides=10), at, np.cross(up - at, left - at)))
        pivot = np.array([0.0985 * s, y + 0.010, 1.532])
        steel.append(put(lathe([(0, 0), (0.017, 0), (0.017, 0.0040), (0.015, 0.0052), (0, 0.0052)], 28), pivot, (s, 0, 0)))
        brass += _studs([pivot + (0.0050 * s, 0, 0)], [(s, 0, 0)], 0.0095)
    brass += _studs(head(1.5125, a[3:33:4], 0.0045, 0.018), np.column_stack([np.cos(a[3:33:4]), np.sin(a[3:33:4]), 0 * a[3:33:4]]), 0.0028)
    back = np.radians(np.linspace(172, 368, 11))
    brass += _studs(head(1.362, back, 0.001), np.column_stack([np.cos(back), np.sin(back), 0 * back]), 0.0030)

    # What it stands on, and the spear
    wood = cased(-0.205, 0.205, 0.015, 0.425, [(0.015, 0.0), (0.015, 0.030), (0.012, 0.036), (0.006, 0.041), (0.004, 0.052), (0.007, 0.058), (0.010, 0.066), (0.010, 0.074), (0.006, 0.080)], True)
    at = (0.240, y + 0.160, 0)
    shaft = tube([(0, 0, z) for z in np.linspace(0.082, 1.945, 14)], np.interp(np.linspace(0, 1, 14), [0, 0.4, 1], [0.0125, 0.0132, 0.0105]), 16)
    point = [lathe([(0.0125, 1.905), (0.0135, 1.910), (0.0125, 1.920), (0.0110, 1.960), (0.0090, 1.990), (0.0070, 2.004)], 24), lathe([(0.0140, 0.080), (0.0145, 0.10), (0.0140, 0.125), (0.0130, 0.127)], 20)]
    point.append(loft([[(p * w_, q * t_, z) for p, q in ((1, 0), (0, 1), (-1, 0), (0, -1))] for z, w_, t_ in ((1.985, 0.0070, 0.0060), (2.000, 0.016, 0.0056), (2.022, 0.0265, 0.0052), (2.045, 0.0275, 0.0048), (2.085, 0.0200, 0.0040), (2.120, 0.0100, 0.0030), (2.145, 0.0006, 0.0006))]))
    point += [board(*sorted((s * 0.0106, s * 0.0132)), -0.004, 0.004, 1.780, 1.910) for s in (1, -1)]
    bright.append(moved(join(*point), at))
    model = [Part(join(*steel), PLATE), Part(join(*bright), PLATE_EDGE), Part(join(*brass, board(-0.052, 0.052, 0.4385, 0.4405, 0.012, 0.030)), AGED), Part(join(*dark), PADDING), Part(join(*mail), MAIL), Part(join(*holes), WICK)]
    model += [Part(wood, STAND), Part(moved(shaft, at), SHAFT), *straps]
    return model
