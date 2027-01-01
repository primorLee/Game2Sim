"""The stuffed animals of the old manor: a bear that holds out its paws, the head of a moose, and what is left of a stag.
All of them look along y. Their bodies are lumps that have grown together, and tufts of hair are combed onto them. All of it
is only seen: what is solid of them is in haul.places.manor_rooms.
"""

from __future__ import annotations

from functools import cache

import numpy as np

from haul.fine import humps, outward
from haul.forms import curve
from haul.paint import Paint, paint
from haul.shapes import Mesh, Model, Part, Skin, ellipsoid, join, moved, parted, scaled, tube
from haul.small_goods import blended, cast, laid, lumps
from haul.stuff import real

PELT = [real("curly_teddy_natural", c, rough=1.0, wide=0.22) for c in ("33251b", "2b1e15", "3b2a1d", "4b3626")]  # the skin, and three kinds of hair
MUZZLE = [real("curly_teddy_natural", c, rough=1.0, wide=0.22) for c in ("4a3829", "433223", "544030", "66503b")]
MOOSE = [real("curly_teddy_natural", c, rough=1.0, wide=0.22) for c in ("2b2019", "251b14", "342619", "43332a")]
GREY = [real("curly_teddy_natural", c, rough=1.0, wide=0.22) for c in ("382c23", "33281f", "42352a", "524437")]
NOSE, CLAW, EYE = real("Leather026", "1a1614", rough=0.42, wide=0.12, coat=0.3), real("Plastic010", "2e251e", rough=0.4), paint("1d1009", rough=0.04, coat=1.0)
ANTLER = [real("plastered_wall", c, rough=0.72, wide=0.35, bump=1.6) for c in ("433527", "4b3c2d", "544433", "5c4c3a", "655541", "6e5e49", "7a6a54")]  # from its root to its tips
SKULL = [real("plastered_wall", c, rough=0.75, wide=0.4) for c in ("6b5b43", "a8987a", "c4b698")]


def _mirrored(p: np.ndarray) -> np.ndarray:
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    return q


def _tufts(mesh: Skin, paints: list[Paint], way, count: int, long: float, wide: float, seed: int, keep=None) -> Model:
    """Hair on a skin: so many tufts of each of three paints. Each of them is flat, ends in a point, bends down to the skin if it is
    long, and takes the light as the body below it does."""
    v, f, found = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1]), []
    corners = v[f]
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)  # noqa: E731
    for k, colour in enumerate(paints[1:]):
        rng = np.random.default_rng([seed, k])
        some, share = rng.choice(len(f), count, p=area / area.sum()), rng.dirichlet((1, 1, 1), count)
        at, out = np.einsum("ij,ijk->ik", share, corners[some]), unit(np.einsum("ij,ijk->ik", share, mesh.normals[f[some]]))
        if keep is not None:
            good = keep(at)
            at, out = at[good], out[good]
        lie = way(at) + 0.42 * np.column_stack([humps(at, 0.09, seed + i, 2) for i in (21, 22, 23)]) + rng.normal(0, 0.13, at.shape)
        lie = unit(lie - out * (lie * out).sum(axis=1, keepdims=True))
        size, lift = long * rng.uniform(0.60, 1.15, (len(at), 1)), rng.uniform(0.07, 0.20, (len(at), 1))
        side = np.cross(lie, out)
        half = side * wide / 2 * rng.uniform(0.6, 1.3, (len(at), 1))
        low, middle = at - 0.0015 * out, at + size * (0.52 * lie + lift * out)
        n, faces = (5, [[0, 1, 3], [0, 3, 4], [4, 3, 2]]) if long > 0.04 else (3, [[0, 1, 2]])
        points = np.stack([low - 0.9 * half, low + 0.9 * half, at + size * (lie + 1.15 * lift * out), middle + half, middle - half], axis=1)[:, :n].reshape(-1, 3)
        tilt = np.stack([-side, side, 0 * side, side, -side], axis=1)[:, :n]
        normals = unit((out[:, None] + 0.45 * tilt + 0.12 * lie[:, None]).reshape(-1, 3))
        found.append(Part(Skin(points, (np.arange(len(at))[:, None, None] * n + np.array(faces)).reshape(-1, 3), np.zeros((len(points), 2)), normals), colour._replace(stuff="", lay="own")))
    return found


def _found(far, start, way) -> np.ndarray:
    """Where a line that begins outside of a body meets it. In metres, the rest in millimetres."""
    line = np.asarray(start, dtype=np.float32) + np.arange(0, 220, 0.5, dtype=np.float32)[:, None] * np.asarray(way, dtype=np.float32)
    return line[np.argmax(far(line) < 0)].astype(float) / 1000


def _claws(roots, forward: float, down: float) -> Mesh:
    return join(*(tube(curve([(x, y, z), (1.02 * x, y + 0.6 * forward, z - 0.1 * down), (1.03 * x, y + forward, z - down)], 9), np.linspace(1, 0.16, 9) ** 0.7 * 0.0068, 8) for x, y, z in roots))


@cache
def bear() -> tuple[Part, ...]:
    """A brown bear on its hind legs, 1.7 m high. It could carry something 92 cm above the ground."""
    toes, fingers = [(156 + x, 446 - 0.006 * x * x, 78) for x in (-58, -30, 0, 30, 58)], [(198 + x, 636 - 0.012 * x * x, 884) for x in (-40, -20, 0, 20, 40)]

    def body(p):
        q = _mirrored(p)
        found = lumps(q, [((0, 245, 560), (214, 186, 270)), ((0, 255, 960), (200, 172, 260)), ((60, 190, 1180), (126, 116, 140)), ((156, 328, 88), (78, 146, 44))], [
            ((115, 255, 480), (150, 290, 255), 136, 106), ((150, 285, 250), (154, 255, 110), 100, 78), ((0, 235, 1200), (0, 290, 1450), 148, 108),
            ((176, 262, 1165), (264, 335, 1000), 90, 70), ((264, 335, 1000), (226, 520, 900), 70, 52), ((222, 525, 896), (198, 604, 886), 50, 34)], 36.0)
        paws = lumps(q, [*((at, (17, 36, 24)) for at in toes), *((at, (12.5, 30, 19)) for at in fingers)], (), 4.0)
        found = blended([found, paws], 9.0) + 6.0 * humps(p, 70.0, 6, 2).astype(np.float32)
        return np.maximum(found, q[:, 2] - 916 - 2 * np.maximum(470 - q[:, 1], 0))  # what lies on its paws lies flat

    def head(p):
        q = _mirrored(p)
        found = lumps(q, [((0, 306, 1566), (110, 112, 96)), ((0, 298, 1626), (94, 92, 66)), ((66, 342, 1532), (50, 58, 58)), ((92, 278, 1676), (40, 20, 42))], [
            ((0, 250, 1330), (0, 300, 1500), 104, 100), ((0, 400, 1521), (0, 500, 1502), 53, 41), ((0, 380, 1478), (0, 478, 1461), 40, 28), ((60, 380, 1601), (26, 396, 1602), 18, 15)], 11.0)
        ear = 25 - np.sqrt(((q - np.float32((96, 309, 1684))) ** 2).sum(axis=1))
        found = -blended([-found, -ear], 5.0)
        lips = np.exp(-(((q[:, 2] - 1489 + 0.10 * (q[:, 1] - 400)) / 5.0) ** 2)) * np.clip((q[:, 1] - 395) / 40, 0, 1)
        socket = np.exp(-(((q - np.float32((46, 416, 1574))) / np.float32((20, 26, 15))) ** 2).sum(axis=1))
        return found + 10.0 * lips + 8.0 * socket + 2.5 * humps(p, 30.0, 8, 2).astype(np.float32)

    def nose(p):
        q = _mirrored(p)
        found = lumps(q, [((0, 533, 1515), (28, 20, 20)), ((13, 536, 1506), (14, 15, 12))], [((0, 540, 1500), (0, 530, 1478), 6, 5)], 4.0)
        return found + 7.0 * np.exp(-((q - np.float32((13, 553, 1506))) ** 2).sum(axis=1) / 45.0)

    trunk, face = cast(body, (-380, 20, 36), (380, 700, 1420), 15.0), cast(head, (-170, 100, 1350), (170, 570, 1740), 7.5)
    root = np.array([0, 0.60, 1.49])

    def down(at):  # along its arms, and down the rest of it
        arm = (np.abs(at[:, 0]) > 0.17) & (at[:, 1] > 0.30) & (at[:, 2] > 0.80) & (at[:, 2] < 1.12)
        return np.where(arm[:, None], np.column_stack([-0.25 * np.sign(at[:, 0]), np.full(len(at), 1.0), np.full(len(at), -0.55)]), np.column_stack([0.8 * at[:, 0], 0 * at[:, 0], np.full(len(at), -1.1)]))

    back = lambda at: (at - root) / np.linalg.norm(at - root, axis=1, keepdims=True) * 1.1 + (0, 0, -0.35)  # noqa: E731
    eyes = np.array([_found(head, (s * 45, 520, 1575), (0, -1, 0)) for s in (1, -1)])
    snout = lambda at: (at[:, 1] - 0.392) * 1000 - 0.8 * np.maximum(at[:, 2] * 1000 - 1545, 0) + 5 * humps(at, 0.04, 3, 2)  # noqa: E731
    free = lambda at: np.linalg.norm(at[:, None] - eyes, axis=2).min(axis=1) > 0.017  # noqa: E731
    dark, light = parted(face, snout(np.asarray(face[0])))
    model = [*laid(trunk, PELT[0]), *laid(dark, PELT[0]), *laid(light, MUZZLE[0]), *laid(cast(nose, (-32, 500, 1468), (32, 562, 1540), 3.2), NOSE)]
    model += _tufts(trunk, PELT, down, 8500, 0.062, 0.0017, 5, lambda at: (at[:, 2] > 0.10) & ~((at[:, 1] > 0.56) & (at[:, 2] > 0.90)))
    model += _tufts(face, PELT, back, 4200, 0.034, 0.0012, 9, lambda at: (snout(at) < 4) & free(at) & (at[:, 2] > 1.37))
    model += _tufts(face, MUZZLE, back, 2400, 0.013, 0.0009, 13, lambda at: (snout(at) > -4) & free(at) & (at[:, 1] < 0.527))
    model.append(Part(join(*(ellipsoid((0.0118, 0.0118, 0.0118), at - (0, 0.0055, 0), 12, 18) for at in eyes)), EYE))
    both = lambda places: [(s * x / 1000, y / 1000, z / 1000) for x, y, z in places for s in (1, -1)]  # noqa: E731
    model.append(Part(join(_claws(both((x, y + 26, z + 6) for x, y, z in toes), 0.050, 0.030), _claws(both((x, y + 20, z) for x, y, z in fingers), 0.050, 0.034)), CLAW))
    return tuple(model)


def _aged(mesh: Skin, tip: np.ndarray, paints: list[Paint]) -> Model:
    """A skin that goes from the first to the last paint as `tip` goes from 0 to 1."""
    rest, found = Skin(mesh[0], mesh[1], np.column_stack([tip, tip]), mesh.normals), []
    for k, colour in enumerate(paints):
        part, rest = parted(rest, rest.uv[:, 0] - ((k + 1) / len(paints) if k < len(paints) - 1 else 9.0))
        if part is not None:
            found += laid(part, colour)
        if rest is None:
            break
    return found


@cache
def moose() -> tuple[Part, ...]:
    """Its head and neck, that come out of a wall at y = 0, with the middle of the neck a little below z = 0. It spreads 1.2 m."""

    def head(p):
        q = _mirrored(p)
        found = lumps(q, [((0, 652, -112), (68, 86, 68)), ((0, 700, -128), (56, 46, 56)), ((58, 370, 0), (44, 90, 78)), ((0, 330, 74), (84, 90, 60))], [
            ((0, 0, -130), (0, 240, -12), 178, 132), ((0, 240, 20), (0, 400, 34), 112, 90), ((0, 400, 34), (0, 600, -72), 84, 62), ((0, 420, -66), (0, 624, -166), 46, 36),
            ((0, 350, -110), (0, 372, -262), 40, 15), ((58, 392, 88), (80, 330, 112), 24, 27)], 22.0)
        lips = np.exp(-(((q[:, 2] + 134 + 0.45 * (q[:, 1] - 640)) / 6.0) ** 2)) * np.clip((q[:, 1] - 520) / 60, 0, 1)
        nostril = np.exp(-(((q - np.float32((42, 722, -100))) / np.float32((12, 17, 10))) ** 2).sum(axis=1))
        return np.maximum(found + 9.0 * lips + 17.0 * nostril + 3.0 * humps(p, 45.0, 3, 2).astype(np.float32), 4.0 - q[:, 1])

    def ear(p):  # like a spoon, 19 cm long, that stands on z = 0
        found = lumps(p, [((0, 0, 96), (36, 17, 92))], [((0, 0, 0), (0, 0, 60), 20, 22)], 8.0)
        return -blended([-found, np.sqrt((((p - np.float32((0, 19, 104))) / np.float32((24, 15, 74))) ** 2).sum(axis=1)) * 15 - 15], 4.0)

    def antler(p):  # x goes outwards, z up, and y is the side that is hollow
        u, v, w = p.T
        dish = 70 * ((u - 90) / 330) ** 2 + 34 * ((w - 160) / 200) ** 2 - 12
        flat = np.stack([u, v - dish, w], axis=1)
        found = lumps(flat, (), [
            ((0, 0, 0), (120, 0, 52), 23, 27), ((150, 0, 70), (345, 0, 275), 54, 78), ((160, 0, 75), (350, 0, 150), 48, 52),
            ((380, 0, 150), (500, 0, 138), 25, 5), ((402, 0, 214), (528, 0, 236), 26, 5), ((400, 0, 288), (506, 0, 356), 25, 5), ((362, 0, 330), (430, 0, 446), 24, 5),
            ((312, 0, 340), (336, 0, 470), 23, 5), ((250, 0, 300), (252, 0, 420), 22, 5), ((196, 0, 214), (178, 0, 318), 19, 5), ((112, 0, 44), (226, 60, -36), 23, 5), ((150, 24, 4), (262, 74, 34), 18, 5)], 12.0)
        far, way = np.hypot(u, w), np.arctan2(w, u)
        grain = 1.9 * humps(np.stack([0.12 * far, 150 * way, 0.3 * v], axis=1), 18.0, 7, 2)
        thick = 8.5 + 9.0 * np.clip(1 - far / 170, 0, 1) + 3.0 * np.clip((far - 420) / 80, 0, 1)
        return -blended([-found, -(np.abs(v - dish) - thick)], 4.0) + grain.astype(np.float32)

    skin = cast(head, (-200, -6, -320), (200, 770, 190), 11.0)
    way = lambda at: (at - (0, 0.86, -0.14)) / np.linalg.norm(at - (0, 0.86, -0.14), axis=1, keepdims=True) * 1.2 + np.where((at[:, 1] < 0.42) & (at[:, 2] < 0.02), 1.0, 0.25)[:, None] * (0, 0, -1.0)  # noqa: E731
    snout = lambda at: at[:, 1] - 0.555 + 0.022 * humps(at, 0.05, 4, 2) + 0.022 * humps(at, 0.008, 6, 1)  # noqa: E731  above 0 where its hair is grey
    bald = lambda at: np.linalg.norm(np.abs(at[:, [0]]) * (1, 0, 0) + at * (0, 1, 1) - (0.042, 0.728, -0.100), axis=1) < 0.020  # noqa: E731  its nostrils
    eyes = np.array([_found(head, (s * 190, 404, 72), (-s, 0, 0)) for s in (1, -1)])
    free = lambda at: np.linalg.norm(at[:, None] - eyes, axis=2).min(axis=1) > 0.021  # noqa: E731
    nosed, rest = parted(skin, -snout(np.asarray(skin[0])))
    model = [*laid(rest, MOOSE[0]), *laid(nosed, GREY[0])]
    model += _tufts(skin, MOOSE, way, 4600, 0.064, 0.0017, 5, lambda at: (at[:, 1] < 0.30) | (at[:, 2] < -0.13) & (at[:, 1] < 0.42))
    model += _tufts(skin, MOOSE, way, 4200, 0.024, 0.0011, 9, lambda at: (at[:, 1] > 0.26) & (snout(at) < 0.012) & free(at))
    model += _tufts(skin, GREY, way, 3200, 0.013, 0.0009, 13, lambda at: (snout(at) > -0.012) & ~bald(at))
    spoon = cast(ear, (-46, -26, -20), (46, 26, 196), 7.0)
    soft = lambda at: np.tile((0.0, -0.2, 1.0), (len(at), 1))  # noqa: E731
    one = [*laid(spoon, MOOSE[0]), *_tufts(spoon, MOOSE, soft, 700, 0.022, 0.0012, 31)]
    horn = cast(antler, (-30, -80, -60), (560, 220, 490), 8.0)
    far = np.linalg.norm(np.asarray(horn[0])[:, [0, 2]], axis=1)
    pale = _aged(horn, np.clip((far - 0.05) / 0.45 + 0.16 * humps(np.asarray(horn[0]), 0.06, 5, 2), 0, 1), ANTLER)
    for s in (1, -1):
        model += [Part(moved(mesh, (s * 0.100, 0.232, 0.056), s * 0.45, s * 1.22), colour) for mesh, colour in one]
        model += [Part(moved(scaled(mesh, (s, 1, 1)), (s * 0.070, 0.318, 0.118), s * 0.10, 0, 0.30), colour) for mesh, colour in pale]
    model.append(Part(join(*(ellipsoid((0.0150, 0.0150, 0.0150), at - (np.sign(at[0]) * 0.0075, 0, 0), 12, 18) for at in eyes)), EYE))
    return tuple(model)


@cache
def stag() -> tuple[Part, ...]:
    """Its skull with the antlers, on a wall at y = 0. The skull is centred on z = 0; the antlers go up from it for 58 cm."""

    def bone(p):
        q = _mirrored(p)
        found = lumps(q, [((0, 50, 26), (44, 36, 46)), ((0, 66, -8), (40, 26, 40))], [((0, 72, -20), (0, 74, -165), 31, 13), ((44, 52, -10), (26, 62, -92), 9, 9), ((30, 52, 44), (36, 58, 72), 15, 15)], 7.0)
        hollow = 19.0 - np.sqrt((((q - np.float32((42, 80, 4))) / np.float32((1.0, 1.1, 1.0))) ** 2).sum(axis=1))
        nose = np.exp(-((np.abs(q[:, 0]) / 6.5) ** 2) - ((q[:, 2] + 138) / 30) ** 2) * np.clip((q[:, 1] - 66) / 8, 0, 1)
        seam = np.exp(-((q[:, 0] - 1.5 * np.sin(q[:, 2] / 4)) ** 2) / 1.2)
        return np.maximum(-blended([-found, -hollow], 3.0) + 9.0 * nose + 0.8 * seam + 1.0 * humps(p, 16.0, 4, 2).astype(np.float32), 2.0 - p[:, 1])

    skull = cast(bone, (-64, 0, -186), (64, 112, 84), 4.0)
    v = np.asarray(skull[0])
    dirt = np.exp(-((np.linalg.norm(np.column_stack([np.abs(v[:, 0]) - 0.042, v[:, 1] - 0.080, v[:, 2] - 0.004]), axis=1) / 0.021) ** 4))
    model = _aged(skull, np.clip(0.80 - 0.9 * dirt - 0.6 * np.exp(-((v[:, 0] / 0.007) ** 2) - ((v[:, 2] + 0.140) / 0.028) ** 2) + 0.35 * humps(v, 0.035, 2, 2), 0, 1), SKULL)

    def branch(points, radii, seed) -> Skin:
        """With grooves along it, and with pearls near its root."""
        n = max(10, 4 * len(points))
        line, r = curve(points, n), np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii)
        v, f = tube(line, r, 14)
        out, low = outward(v, f), np.clip(1 - np.linalg.norm(v - np.array(points[0]), axis=1) / 0.22, 0, 1)
        near = np.argmin(np.linalg.norm(v[:, None] - line[None], axis=2), axis=1)
        around = v - line[near]
        turn = np.arctan2(around @ np.array([0, 1.0, 0]), around @ np.array([0.8, 0, 0.6]))
        lift = 0.0010 * np.cos(6 * turn + 5 * near / n) + (0.0008 + 0.0024 * low) * humps(v, 0.011, seed, 2)
        v = v + out * (lift * np.minimum(1, r[near] / 0.010))[:, None]
        return Skin(v, f, np.zeros((len(v), 2)), outward(v, f))

    for s in (1, -1):
        beam = np.array([(0.034, 0.056, 0.066), (0.075, 0.076, 0.130), (0.150, 0.098, 0.215), (0.225, 0.120, 0.330), (0.246, 0.142, 0.450), (0.214, 0.158, 0.560)])
        parts = [(beam, (0.0190, 0.0170, 0.0155, 0.0140, 0.0120, 0.0050))]
        for start, way, r in ((0, (0.030, 0.150, 0.075), 0.0115), (1, (0.060, 0.130, 0.090), 0.0105), (2.2, (0.120, 0.105, 0.110), 0.0105), (3.6, (0.105, 0.060, 0.120), 0.0100), (4.2, (-0.085, 0.055, 0.140), 0.0095)):
            a = np.array([np.interp(start, range(6), beam[:, k]) for k in range(3)])
            parts.append((np.array([a, a + np.multiply(way, (0.42, 0.62, 0.22)), a + np.multiply(way, (0.80, 0.94, 0.58)), a + way]), (r, 0.85 * r, 0.62 * r, 0.0022)))
        for k, (points, radii) in enumerate(parts):
            mesh = branch(points * (s, 1, 1), radii, 3 * k + s)
            far = np.linalg.norm(np.asarray(mesh[0]) - points[-1] * (s, 1, 1), axis=1)
            model += _aged(mesh, np.clip(1.05 - far / 0.13 + 0.28 * (k > 0) + 0.10 * humps(np.asarray(mesh[0]), 0.03, 8, 2), 0, 1), ANTLER)
        burr = moved(ellipsoid((0.0265, 0.0265, 0.0085), rings=8, sides=22), (s * 0.036, 0.057, 0.071), 0, s * 0.45, -0.25)
        burr = burr[0] + 0.0030 * humps(np.asarray(burr[0]), 0.009, 5, 2)[:, None] * outward(np.asarray(burr[0]), np.asarray(burr[1])), burr[1]
        model.append(Part(burr, ANTLER[1]))
    return tuple(model)
