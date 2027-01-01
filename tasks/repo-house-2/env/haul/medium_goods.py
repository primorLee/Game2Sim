"""What cameras see of the bigger valuables of things.py: copper, old glass, gilded china, a clown, a camera and a radio, as
fine as something has to be that a hand holds in front of a camera. All of it is only for the eye.

Each function is called like the builder whose looks it makes, stands in the same place and fills the same space: to
about 3 mm where fingers hold it. Everything is drawn from photographs of materials; without them it is plain.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np
from scipy.spatial import cKDTree

from haul import fine
from haul.forms import curve
from haul.hardware import bent, finer, screw, sheet, swept
from haul.paint import Paint, paint
from haul.shapes import Mesh, Model, Part, Skin, _round_rectangle, block, cylinder, join, moved, placed, rounded_block, tube
from haul.small_goods import CLEAR, COASTS, LACE, _board, _filled, _onto, as_skin, blended, bow, cast, circle, hollows, laid, lumps, many, numbers, parted, polar, ribbons, rope, scanned, skin, spun, stitches, strands, within, yarn
from haul.stuff import real, scan, wide_of
from haul.things import smooth

ACROSS = math.pi / 2

# ---------------------------------------------------------------- tools


def shades(name: str, first: str, last: str, count: int, rough=(0.3, 0.6), **more) -> list[Paint]:
    """A photograph in so many tones from one colour to another, for `toned`."""
    a, b = (np.array([int(c[i : i + 2], 16) for i in (0, 2, 4)]) for c in (first, last))
    return [real(name, "".join(f"{round(x):02x}" for x in a + (b - a) * t), rough=rough[0] + (rough[1] - rough[0]) * t, **more) for t in np.linspace(0, 1, count)]


def line(points, step=0.0030, soft=0.0005) -> np.ndarray:
    """An outline for `spun` with its corners a little rounded off."""
    return finer(bent(points, soft, 3), step)


def lobes(a, count: int) -> np.ndarray:
    """1 on the backs of so many round ribs side by side, and 0 in the sharp grooves between them."""
    return np.abs(np.sin(count * a / 2))


def _sides(t: np.ndarray, level: float) -> tuple[np.ndarray, np.ndarray]:
    """Triangles, each with three rows of numbers, cut where the last number reaches a level: what is below it, and what is above."""
    over = t[:, :, -1] > level
    count, low, high = over.sum(axis=1), [t[~over.any(axis=1)]], [t[over.all(axis=1)]]
    for n, one, two in ((1, high, low), (2, low, high)):
        first = (over[count == n] == (n == 1)).argmax(axis=1)  # the corner that is alone on its side
        a, b, c = np.take_along_axis(t[count == n], ((first[:, None] + np.arange(3)) % 3)[:, :, None], 1).transpose(1, 0, 2)
        ab, ac = (a + (level - a[:, -1:]) / (q[:, -1:] - a[:, -1:]) * (q - a) for q in (b, c))
        one.append(np.stack([a, ab, ac], axis=1))
        two += [np.stack([ab, b, c], axis=1), np.stack([ab, c, ac], axis=1)]
    return np.concatenate(low), np.concatenate(high)


def toned(part: Part, value, colours: Sequence[Paint | None]) -> Model:
    """A surface in several tones: the first where a value at its points is 0, the last where it is 1, with a clean line
    between each two. Where the tone is None there is nothing."""
    mesh, model = part.mesh, []
    rest = np.column_stack([mesh[0], mesh.normals, mesh.uv, np.clip(value, 0, 0.9999) * len(colours)])[mesh[1]]
    for k, colour in enumerate(colours):
        some, rest = _sides(rest, k + 1.0)
        if colour and len(some):
            rows, f = np.unique(some.reshape(-1, 9).round(8), axis=0, return_inverse=True)
            n = rows[:, 3:6] / np.maximum(np.linalg.norm(rows[:, 3:6], axis=1, keepdims=True), 1e-9)
            model.append(Part(Skin(rows[:, :3], f.reshape(-1, 3), rows[:, 6:8], n), colour._replace(lay="own")))
    return model


def dull(part: Part, colours: Sequence[Paint], start=0.02, end=0.22, seed=0, times=5, more=0.0) -> Model:
    """Metal that nobody polishes in its folds: the first tone on its high places, the last one where it is as hollow as `end`."""
    value = (hollows(part.mesh, times) - start) / (end - start)
    return toned(part, value + 0.16 * fine.humps(part.mesh[0], 0.012, seed) + more, colours)


def ovals(path, tall, wide, sides=24, up=(0, 1.0, 0)) -> np.ndarray:
    """Rows of points around a line, for `skin`: half as `wide` along `up` and half as `tall` across it."""
    p = np.asarray(path, dtype=float)
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    one = np.asarray(up, dtype=float) - way * (way @ np.asarray(up, dtype=float))[:, None]
    one /= np.linalg.norm(one, axis=1, keepdims=True)
    a = np.arange(sides) * math.tau / sides
    tall, wide = (np.broadcast_to(x, len(p))[:, None, None] for x in (tall, wide))
    return p[:, None] + wide * np.cos(a)[:, None] * one[:, None] + tall * np.sin(a)[:, None] * np.cross(way, one)[:, None]


def limb(path, tall, wide, colour: Paint, sides=24, up=(0, 1.0, 0)) -> Part:
    """A bar with oval sections along a line, closed at both ends."""
    rows = ovals(path, tall, wide, sides, up)
    return skin(np.concatenate([rows[:1].mean(axis=1, keepdims=True) + 0 * rows[:1], rows, rows[-1:].mean(axis=1, keepdims=True) + 0 * rows[:1]]), colour)


def wrapped(mesh: Mesh, outline, turn=0.0, high=0.0) -> Mesh:
    """What lies on z = 0, bent around something that is turned from an outline: its x runs around that and its y up along it,
    from a place at an angle and a height."""
    edge = np.asarray(outline, dtype=float)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))])
    way = np.gradient(edge, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-12)
    v = np.asarray(mesh[0], dtype=float)
    r, z, dr, dz = (np.interp(np.interp(high, edge[:, 1], far) + v[:, 1], far, column) for column in (*edge.T, *way.T))
    a = turn + v[:, 0] / np.maximum(r, 1e-4)
    out = polar(dz, a, -dr)
    p = polar(r, a, z) + v[:, 2:] * out
    if not isinstance(mesh, Skin):
        return p, mesh[1]
    n = mesh.normals
    return Skin(p, mesh[1], mesh.uv, n[:, :1] * polar(1.0, a + ACROSS, 0 * a) + n[:, 1:2] * polar(dr, a, dz) + n[:, 2:] * out)


def letters(words: str, high: float, at=(0.0, 0.0)) -> Mesh:
    """Letters that lie on z = 0 and are read from above, with the middle of their lower edge at a place."""
    from haul.places.mine_rooms import writing

    v, f = writing(words, high)
    return v[:, [0, 2, 1]] * (-1, 1, 1) + (*at, 0), f


def leaf(long: float, wide: float, high: float, curl=0.0, notches=0.0) -> Mesh:
    """A leaf that lies on z = 0 and grows along y, with a groove along its middle. Its tip rises by `curl`."""
    t, u = np.linspace(0, 1, 37 if notches else max(5, min(14, round(long / 0.0019))))[:, None], np.linspace(-1, 1, 5 if wide < 0.0065 else 9)
    half = wide / 2 * np.sin(math.pi * np.clip(0.04 + 0.96 * t, 0, 1) ** 0.72) ** 0.8 * (1 - notches * (0.5 - 0.5 * np.cos(4.5 * math.tau * t)))
    z = high * (1 - u**2) * np.sin(math.pi * (0.10 + 0.84 * t)) - 0.45 * high * np.exp(-((u / 0.16) ** 2)) * np.sin(math.pi * t) + curl * t**2
    return fine.net(np.stack(np.broadcast_arrays(half * u, long * t - 0.12 * long * np.abs(u) * (1 - t), z), axis=2))


def brushed(line, out, wide) -> Mesh:
    """A line that was painted on something, which faces `out` at each of its places."""
    line, out = np.asarray(line, dtype=float), np.asarray(out, dtype=float)
    side = np.cross(out, np.gradient(line, axis=0))
    side *= (np.broadcast_to(wide, len(line)) / 2)[:, None] / np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-12)
    return fine.net(np.stack([line + k * side + out * (0.00013 if k == 0 else 0.00004) for k in (-1, 0, 1)]))


def frill(inner: float, outer: float, waves: int, high: float, fall: float, seed: float) -> np.ndarray:
    """Rows of places for `sheet`: a strip of cloth that was gathered along its inner edge and falls in round pleats."""
    q, a = np.linspace(0, 1, 6)[:, None], np.linspace(0, math.tau, 12 * waves + 1)
    wave = waves * a + 0.7 * np.sin(2 * a + seed) + 0.5 * np.sin(3 * a + 2 * seed)
    return polar(inner + (outer - inner) * q + 0.03 * outer * q * np.sin(5 * a + seed), a - 0.42 / waves * q * np.sin(2 * wave), high * q * np.sin(wave) - fall * q**1.4)


def pompon(at, radius: float, count: int, rng) -> Mesh:
    """A ball of wool threads that were tied in their middle and cut."""
    way = rng.normal(size=(count, 3))
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    t = np.array([0.66, 0.86, 1.0])[None, :, None]
    ends = radius * rng.uniform(0.88, 1.04, (count, 1, 1)) * (way[:, None] * t + rng.normal(0, 0.50, (count, 1, 3)) * (t - 0.66))
    core, f = fine.globe(9)
    return join((np.asarray(at) + 0.80 * radius * core, f), strands(np.asarray(at) + ends, radius * np.array([0.026, 0.030, 0.020]), way[:, [1, 2, 0]] * (1, -1, 1), 3))


def weathered(mesh: Skin, value, colours: Sequence[Paint | None]) -> Model:
    """What `toned` does, for a sculpture: the value is that of its own points."""
    part = laid(mesh, colours[0])[0]
    return toned(part, np.asarray(value)[cKDTree(mesh[0]).query(part.mesh[0])[1]], colours)


def dome(radius: float, high: float, sides=10) -> Mesh:
    """The head of a rivet, or a pearl."""
    a = np.linspace(0, ACROSS, 2 + sides // 5)
    return fine.lathe([(radius, -0.3 * high), *((radius * math.cos(t), high * math.sin(t)) for t in a)], sides)


def star(points: int, long: float, short: float, high: float) -> Mesh:
    """A star that lies on z = 0 and rises to its middle."""
    a, r = np.arange(2 * points) * math.pi / points + ACROSS, np.where(np.arange(2 * points) % 2, short, long)
    k = np.arange(2 * points)
    return np.vstack([polar(r, a, 0.0), (0, 0, high)]), np.column_stack([k, (k + 1) % (2 * points), np.full(2 * points, 2 * points)])


def beaten(outline, wide: float, seed: int, face=0.030) -> Callable:
    """For `spun`: the marks of a hammer all over what is turned from these points. `face` is how round it was."""
    rng, edge, at = np.random.default_rng(seed), np.asarray(outline, dtype=float), []
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))])
    for k, s in enumerate(np.arange(wide / 2, far[-1], 0.86 * wide)):
        r, z = (np.interp(s, far, column) for column in edge.T)
        n = max(round(math.tau * r / wide), 1)
        at.append(polar(r, (np.arange(n) + 0.5 * (k % 2) + rng.normal(0, 0.14, n)) * math.tau / n, z + rng.normal(0, 0.10 * wide, n)))
    tree = cKDTree(np.concatenate(at))

    def relief(a, r, z):
        p = polar(r, a, z)
        return np.minimum(tree.query(p.reshape(-1, 3))[0].reshape(p.shape[:2]), 0.7 * wide) ** 2 / (2 * face)

    return relief


def milled(radius: float, high: float, count: int, wide: float, deep=0.00045) -> Mesh:
    """Small ridges side by side around something round, so that fingers do not slip: a band so `wide`, its middle so `high`."""
    w, h = 0.30 * math.tau * radius / count, wide / 2
    ridge = np.array([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0), (0, 0.0004 - h, deep), (0, h - 0.0004, deep)]), np.array([[1, 2, 5], [1, 5, 4], [3, 0, 4], [3, 4, 5], [0, 1, 4], [2, 3, 5]])
    a = np.arange(count) * math.tau / count
    return many(ridge, polar(radius, a, high), polar(1.0, a, 0.0))


def boxed(half, soft: float, colour: Paint, at=(0, 0, 0), step=0.005) -> Part:
    """A block with round edges as one skin, for `toned`. Photographs lie flat on each of its six sides, with their grain level."""
    half, found, wide = np.asarray(half, dtype=float), [], wide_of(colour)
    bend = soft * np.tan(np.linspace(0, math.pi / 4, 4))
    rows = [np.concatenate([soft - h - bend[:0:-1], np.linspace(soft - h, h - soft, 1 + math.ceil(2 * h / step)), h - soft + bend[1:]]) for h in half]
    for k, (i, j), (u, w), side in ((0, (1, 2), (1, 2), 1), (1, (2, 0), (0, 2), -1), (2, (0, 1), (0, 1), 1)):
        for s in (1, -1):
            p = np.empty((len(rows[j]), len(rows[i]), 3))
            p[..., i], p[..., j], p[..., k] = rows[i][None, ::s], rows[j][:, None], s * half[k]
            inner = np.clip(p, soft - half, half - soft)
            out = (p - inner) / np.linalg.norm(p - inner, axis=2, keepdims=True)
            p = inner + soft * out
            found.append(Skin((p + np.asarray(at)).reshape(-1, 3), fine.net(p)[1], p[..., [u, w]].reshape(-1, 2) * (s * side, 1) / wide, out.reshape(-1, 3)))
    return Part(join(*found), colour._replace(lay="own"))


def rim(section, x: float, y: float, corner: float, colour: Paint, at=(0, 0, 0), step=0.006) -> Part:
    """What runs around a rectangle with round corners, such as a frame: its section as (how far in from there, how high), up on its outside."""
    rows, counts = [], []
    for inward, z in section:
        g = _round_rectangle(x - inward, y - inward, max(corner - inward, 0.0003), 4).reshape(4, 5, 2)
        ends = [(g[k][-1], g[(k + 1) % 4][0]) for k in range(4)]
        counts = counts or [2 + round(float(np.linalg.norm(b - a)) / step) for a, b in ends]
        edge = np.vstack([q for k in range(4) for q in (g[k], np.linspace(*ends[k], counts[k])[1:-1])])
        rows.append(np.column_stack([edge, np.full(len(edge), z)]) + at)
    return skin(np.array(rows), colour)


def facing(model: Model, at, yaw=0.0) -> Model:
    """What lies on z = 0 and is read from above, put upright at a place: whoever stands at +y of it reads it now, or at an angle from there."""
    return placed(placed(model, yaw=math.pi), at, yaw, roll=-ACROSS)


def carried(length: float, foot: float, top: float, grip: Paint, seams: Paint | None = None) -> Model:
    """A handle over something: a rod of brass on two plates that are screwed on, and around its middle something warmer to hold, sewn or turned."""
    half = length - 0.0140
    plate = line([(0.0, foot - 0.0004), (0.0090, foot - 0.0004), (0.0095, foot + 0.0004), (0.0092, foot + 0.0012), (0.0070, foot + 0.0017), (0.0056, foot + 0.0026), (0.0054, foot + 0.0036), (0.0044, foot + 0.0046), (0.0037, foot + 0.0066)], 0.0013, 0.0006)
    cup = line([(0.0034, -0.0074), (0.0046, -0.0070), (0.0050, -0.0061), (0.0045, -0.0051), (0.0045, -0.0042), (0.0064, -0.0026), (0.0071, -0.0010), (0.0072, 0.0010), (0.0066, 0.0016), (0.0, 0.0016)], 0.0009, 0.0004)
    rod = limb(finer(bent([(-length, 0, foot + 0.0040), (-length, 0, top), (-half, 0, top)], 0.0125, 12), 0.0030), 0.0036, 0.0036, BRASSES[0], 20)
    model: Model = []
    for s in (1, -1):
        parts = [rod, *placed([spun(plate, BRASSES[0], 48)], (-length, 0, 0)), *placed([spun(cup, BRASSES[0], 40)], (-half, 0, top), lean=ACROSS)]
        for k, part in enumerate(placed(parts, yaw=0.0 if s > 0 else math.pi)):
            model += dull(part, BRASSES, 0.0, 0.42, 3 + k + s, 3)
        model.append(Part(many(screw(0.0012, 0.0005, 12), [(s * length + 0.0078 * math.cos(a), 0.0078 * math.sin(a), foot + 0.0012) for a in (0.9, 0.9 + math.pi)], (0, 0, 1.0), 0.5 + s), BRASSES[3]))
    x = np.linspace(-half, half, 2 * round(half / 0.0016) + 1)
    r = np.interp(np.abs(x) / half, (0, 0.6, 0.90, 0.97, 1), (0.0079, 0.0077, 0.0070, 0.0064, 0.0050)) if seams else np.interp(np.abs(x) / half, (0, 0.55, 0.84, 0.88, 0.90, 0.92, 0.985, 1), (0.0080, 0.0077, 0.0068, 0.0070, 0.0064, 0.0072, 0.0070, 0.0056))
    path = np.column_stack([x, 0 * x, np.full(len(x), top)])
    model.append(limb(path, r, 0.97 * r, grip, 36))
    if seams:  # the leather was sewn together along its lower side
        some = np.abs(x) < 0.86 * half
        for s in (1, -1):
            a = -0.42
            model.append(Part(stitches(np.column_stack([x, s * 0.97 * r * math.cos(a), top + r * math.sin(a)])[some], np.tile((0, s * math.cos(a), math.sin(a)), (some.sum() - 1, 1)), 0.00036, 0.36), seams))
    return model


# ---------------------------------------------------------------- what they are made of

COPPERS = shades("Metal035", "cc8658", "3a261c", 11, (0.31, 0.60), wide=0.30, bump=0.5)  # none of the metals is a mirror: in a dark room one would not see them
BRASSES = shades("Metal007", "d0a35a", "523b20", 6, (0.31, 0.55), wide=0.25)
GOLDS = shades("Metal042A", "e8c473", "6b4a24", 7, (0.29, 0.52), wide=0.10, bump=0.5)
GOLD_LEAF = GOLDS[0]
BLACK = paint("0b0a09", rough=0.9)
EBONY = real("rosewood_veneer1", "3c1f14", rough=0.30, wide=0.45, coat=0.6)
CORK, SEALING = real("coral_gravel", "9a744c", rough=0.95, wide=0.08), real("Plastic018A", "4a100c", rough=0.38, wide=0.2, bump=0.5)
OLD_PAPER = shades("Paper005", "cbb383", "7a5a34", 6, (0.80, 0.92), wide=0.30)
LABELS = shades("Paper005", "c9b387", "87683f", 9, (0.80, 0.90), wide=0.30)
INK, RUBRIC = paint("241b14", rough=0.75), paint("7c2a1e", rough=0.75)


# ---------------------------------------------------------------- medium


def kettle() -> Model:
    """Beaten copper that has stood over many fires, with a bail of brass and a grip of turned wood."""
    foot = line([(0.0, 0.0024), (0.0455, 0.0020), (0.0490, 0.0003), (0.0520, 0.0), (0.0542, 0.0012), (0.0550, 0.0040)])
    body = np.vstack([foot, curve([(0.0552, 0.0048), (0.0640, 0.0110), (0.0712, 0.0225), (0.0742, 0.0390), (0.0732, 0.0560), (0.0672, 0.0750), (0.0560, 0.0885), (0.0440, 0.0965), (0.0362, 0.1000)], 54), [(0.0352, 0.1010), (0.0350, 0.1035)]])
    marks = beaten(body[len(foot) :], 0.0088, 3, 0.017)
    belly = spun(body, COPPERS[0], 176, lambda a, r, z: marks(a, r, z) * np.interp(z, (0.006, 0.013, 0.090, 0.098), (0, 1, 1, 0)))
    p = belly.mesh[0]
    model = toned(belly, 0.12 + 0.95 * np.clip((0.040 - p[:, 2]) / 0.036, 0, 1) ** 1.2 + 0.17 * fine.humps(p, 0.050, 3) + 0.10 * fine.humps(p, 0.013, 6, 2) + 0.35 * np.clip((p[:, 2] - 0.092) / 0.008, 0, 1), COPPERS)
    top = line([(0.0340, 0.1022), (0.0384, 0.1024), (0.0394, 0.1034), (0.0394, 0.1052), (0.0380, 0.1064), (0.0345, 0.1084), (0.0280, 0.1113), (0.0200, 0.1142), (0.0120, 0.1164), (0.0060, 0.1176), (0.0, 0.1180)], 0.0014, 0.0008)
    marks_ = beaten(top, 0.0074, 5, 0.017)
    lid = spun(top, COPPERS[0], 132, lambda a, r, z: marks_(a, r, z) * np.interp(r, (0.008, 0.012, 0.0345, 0.0370), (0, 1, 1, 0)) * (z > 0.106))
    p = lid.mesh[0]
    model += toned(lid, 0.12 + 0.17 * fine.humps(p, 0.035, 8) + 0.08 * fine.humps(p, 0.009, 9) + 0.30 * np.clip((0.0105 - np.hypot(p[:, 0], p[:, 1])) / 0.004, 0, 1), COPPERS)
    knob = line([(0.0082, 0.1168), (0.0086, 0.1180), (0.0078, 0.1188), (0.0052, 0.1194), (0.0036, 0.1206), (0.0036, 0.1220), (0.0058, 0.1232), (0.0080, 0.1250), (0.0085, 0.1268), (0.0076, 0.1288), (0.0050, 0.1303), (0.0, 0.1310)], 0.0006, 0.0006)
    model += dull(spun(knob, BRASSES[0], 48), BRASSES, 0.0, 0.30, 4, 3)
    hole = wrapped(fine.lathe([(0.0013, -0.0002), (0.0013, 0.00006), (0.0, 0.00006)], 16), top[2:][::-1], math.pi - 0.24, 0.1137)
    model.append(Part(hole, BLACK))
    # The spout: soldered on, narrow at its throat, with a dark inside
    path = curve([(0.0610, 0, 0.0400), (0.0745, 0, 0.0440), (0.0880, 0, 0.0535), (0.0982, 0, 0.0680), (0.1046, 0, 0.0840), (0.1116, 0, 0.0950), (0.1212, 0, 0.1004)], 46)
    t = np.linspace(0, 1, 46)
    rows = ovals(path, np.interp(t, (0, 0.10, 0.35, 0.70, 0.90, 0.97, 1), (0.0215, 0.0176, 0.0128, 0.0093, 0.0080, 0.0086, 0.0092)), np.interp(t, (0, 0.10, 0.35, 0.70, 0.90, 0.97, 1), (0.0185, 0.0150, 0.0112, 0.0086, 0.0076, 0.0082, 0.0088)), 40)
    inner = [middle + share * (row - middle) for row, middle, share in ((rows[-1] + (0.0003, 0, 0.0001), path[-1], 0.93), (rows[-1], path[-1], 0.86), (rows[-4], path[-4], 0.84), (rows[-9], path[-9], 0.80), (rows[-9], path[-9], 0.0))]
    spout = skin(np.concatenate([rows, inner]), COPPERS[0])
    p = spout.mesh[0]
    inside = np.repeat(np.concatenate([np.zeros(48), np.ones(3)]), 41)
    model += toned(spout, 0.14 + 0.16 * fine.humps(p, 0.030, 12) + 0.08 * fine.humps(p, 0.009, 13) + 0.30 * np.repeat(np.clip(1 - np.concatenate([t, np.ones(5)]) / 0.12, 0, 1), 41) + inside, COPPERS)
    far = np.hypot(rows[:, :, 0], rows[:, :, 1]) - np.interp(rows[:, :, 2], *body[len(foot) :, ::-1].T)  # outside of the belly
    first, k = np.maximum((far > 0).argmax(axis=0), 1), np.arange(40)
    share = far[first - 1, k] / (far[first - 1, k] - far[first, k])
    seam = rows[first - 1, k] + share[:, None] * (rows[first, k] - rows[first - 1, k])
    model.append(Part(tube(np.vstack([seam, seam[:2]]), 0.0013 + 0.0003 * np.sin(np.arange(42) * 0.9), 10), BRASSES[2]))
    # Two ears are riveted to its shoulder. The bail hooks into them
    s, u = np.linspace(0, 1, 15)[:, None], np.linspace(-1, 1, 13)
    half = 0.0100 * np.sqrt(np.maximum(1 - (np.abs(2 * s - 1)) ** 2.6, 0)) + 1e-5
    high = 0.0770 + 0.0170 * s
    r = np.interp(high, *body[len(foot) :, ::-1].T)
    lift = 0.0018 * np.clip(1.02 - np.maximum(np.abs(2 * s - 1), np.abs(u)) ** 8, 0.0, 1)
    for turn in (0.0, math.pi):
        model += dull(skin(polar(r + 0.8 * lift, turn + half * u / r, high + 0.6 * lift), BRASSES[0], False), BRASSES, 0.05, 0.4, 7, 3)
        at = polar(np.interp(0.0855, *body[len(foot) :, ::-1].T) + 0.0014, turn + np.array([-1, 1]) * 0.0062 / 0.058, np.full(2, 0.0862))
        model.append(Part(many(dome(0.0023, 0.0014), at, polar(0.75, turn, np.array([0.66, 0.66]))), COPPERS[3]))
    model.append(Part(join(*(moved(moved(tube(polar(0.0050, np.linspace(0, math.tau, 33), np.zeros(33)), 0.0017, 12), lean=ACROSS), (s * 0.0545, 0, 0.0972)) for s in (1, -1))), BRASSES[1]))
    arch = np.array([(0.0495, 0, 0.1010), (0.0525, 0, 0.1022), (0.0560, 0, 0.1008), (0.0592, 0, 0.1020), (0.0610, 0, 0.1080), (0.0614, 0, 0.1210), (0.0596, 0, 0.1400), (0.0522, 0, 0.1590), (0.0410, 0, 0.1690), (0.0280, 0, 0.1750), (0, 0, 0.1800)])
    arch = curve(np.vstack([arch, arch[-2::-1] * (-1, 1, 1)]), 121)
    t = np.abs(np.linspace(-1, 1, len(arch)))
    bail = limb(arch, np.interp(1 - t, (0, 0.18, 0.30, 1), (0.0019, 0.0021, 0.0016, 0.0016)), np.interp(1 - t, (0, 0.18, 0.30, 1), (0.0019, 0.0021, 0.0052, 0.0056)), BRASSES[0], 20)
    model += toned(bail, 0.16 + 0.18 * fine.humps(bail.mesh[0], 0.022, 21) + 0.07 * fine.humps(bail.mesh[0], 0.006, 22), BRASSES)
    grip = arch[np.abs(arch[:, 0]) < 0.0372]
    grip = curve(grip[:: max(1, len(grip) // 9)], 56)
    x = np.abs(grip[:, 0])
    r = np.interp(x, (0, 0.012, 0.0265, 0.0280, 0.0288, 0.0296, 0.0305, 0.0350, 0.0372), (0.0087, 0.0086, 0.0081, 0.0083, 0.0074, 0.0083, 0.0083, 0.0076, 0.0070))
    model.append(Part(tuple(limb(grip, r, r, EBONY, 32).mesh), EBONY))
    for s in (1, -1):
        some = arch[(s * arch[:, 0] > 0.0345) & (s * arch[:, 0] < 0.0400)]
        some = np.linspace(some[0], some[-1], 9)
        model.append(Part(tuple(limb(some, *[np.interp(np.linspace(0, 1, 9), (0, 0.2, 0.5, 0.8, 1), (0.0070, 0.0086, 0.0080, 0.0088, 0.0066))] * 2, BRASSES[0], 28).mesh), BRASSES[1]))
    return model


def magnifier() -> Model:
    """A reading glass: a thick lens in a hoop of brass with a milled edge, on a handle of rosewood."""
    mid, model = 0.0085, []
    hoop = line([(r, mid + z) for r, z in ((0.0450, -0.0020), (0.0458, -0.0060), (0.0476, -0.0071), (0.0484, -0.0064), (0.0494, -0.0074), (0.0552, -0.0074), (0.0567, -0.0062), (0.0571, -0.0046), (0.0571, 0.0046), (0.0567, 0.0062), (0.0552, 0.0074), (0.0494, 0.0074), (0.0484, 0.0064), (0.0476, 0.0071), (0.0458, 0.0060), (0.0450, 0.0020), (0.0450, -0.0020))], 0.0025, 0.0004)
    model += dull(spun(hoop, BRASSES[0], 144), BRASSES, 0.0, 0.45, 2, 3)
    model.append(Part(milled(0.0570, mid, 260, 0.0080), BRASSES[1]))
    r = np.linspace(0, 0.0453, 22)
    cap = 0.0014 + 0.0046 * (1 - (r / 0.0453) ** 2)
    model.append(spun(np.vstack([np.column_stack([r, mid - cap]), np.column_stack([r, mid + cap])[::-1]]), CLEAR, 120))
    lying = lambda mesh: moved(mesh, (0, 0, 0.0115), 0, ACROSS)  # noqa: E731
    laid = lambda part: Part(lying(part.mesh), part.colour)  # noqa: E731
    neck = line([(0.0, 0.0555), (0.0052, 0.0558), (0.0060, 0.0572), (0.0078, 0.0580), (0.0084, 0.0594), (0.0078, 0.0608), (0.0056, 0.0618), (0.0050, 0.0632), (0.0062, 0.0644), (0.0098, 0.0652), (0.0112, 0.0662), (0.0114, 0.0676), (0.0106, 0.0684), (0.0106, 0.0692), (0.0114, 0.0700), (0.0116, 0.0726), (0.0110, 0.0734), (0.0090, 0.0736)], 0.0006, 0.0004)
    model += [laid(p) for p in dull(spun(neck, BRASSES[0], 64), BRASSES, 0.0, 0.40, 3, 3)]
    end = np.vstack([line([(0.0100, 0.1540), (0.0119, 0.1541), (0.0122, 0.1552), (0.0112, 0.1562), (0.0112, 0.1570), (0.0122, 0.1580), (0.0122, 0.1600)], 0.0010, 0.0004), curve([(0.0122, 0.1604), (0.0119, 0.1628), (0.0104, 0.1650), (0.0074, 0.1664), (0.0044, 0.1674), (0.0, 0.1680)], 16)])
    model += [laid(p) for p in dull(spun(end, BRASSES[0], 64), BRASSES, 0.0, 0.40, 5, 3)]
    grip = np.vstack([[(0.0, 0.0730), (0.0108, 0.0731)], curve([(0.0113, 0.0736), (0.0121, 0.0790), (0.0119, 0.0880), (0.0106, 0.1050), (0.0101, 0.1200), (0.0110, 0.1390), (0.0117, 0.1535)], 60), [(0.0110, 0.1545), (0.0, 0.1546)]])
    model.append(Part(lying(fine.lathe(grip, 56)), EBONY))
    model.append(Part(moved(screw(0.0019, 0.0010, 18), (0.0594, 0, 0.0198)), BRASSES[3]))
    return model


def bottle() -> Model:
    """Dark glass that somebody blew a long time ago, with a label that has turned brown, sealed with red wax and dusty."""
    rng, model = np.random.default_rng(31), []
    outer = np.vstack([line([(0.0, 0.0190), (0.0100, 0.0176), (0.0200, 0.0112), (0.0268, 0.0030), (0.0300, 0.0004), (0.0332, 0.0004), (0.0358, 0.0026), (0.0368, 0.0070)], 0.0030, 0.0012), curve([(0.0370, 0.0110), (0.0372, 0.0600), (0.0371, 0.1100), (0.0369, 0.1450), (0.0358, 0.1605), (0.0326, 0.1750), (0.0268, 0.1880), (0.0204, 0.1990), (0.0165, 0.2090), (0.0149, 0.2220), (0.0143, 0.2400), (0.0141, 0.2480)], 62), line([(0.0141, 0.2484), (0.0156, 0.2492), (0.0162, 0.2508), (0.0162, 0.2530), (0.0154, 0.2546), (0.0142, 0.2552), (0.0139, 0.2680), (0.0132, 0.2698), (0.0100, 0.2700), (0.0094, 0.2690)], 0.0012, 0.0005)])
    inside = np.array([(max(r - 0.0030, 0.0088), max(z, 0.0075)) for r, z in outer[(outer[:, 1] > 0.0090) & (outer[:, 0] > 0.0128) & (outer[:, 1] < 0.2440) & (np.arange(len(outer)) > 10)]])
    wall = np.vstack([outer, [(0.0092, 0.2560)], inside[::-2], [(0.0300, 0.0085), (0.0235, 0.0130), (0.0150, 0.0195), (0.0, 0.0225)]])
    by_hand = lambda a, r, z: (0.00045 * np.cos(2 * a + 0.7 + 9 * z) + 0.00022 * np.cos(5 * a + 40 * z)) * np.interp(z, (0, 0.030, 0.047, 0.127, 0.140), (0, 1, 0.06, 0.06, 1)) * np.clip(r / 0.03, 0, 1)  # noqa: E731
    model.append(spun(wall, paint("6b7d40", rough=0.04, clear=0.70), 96, by_hand))
    wine = inside[inside[:, 1] < 0.2020] + (0.0003, 0)
    model.append(spun(np.vstack([[(0.0, 0.0221), (0.0150, 0.0191), (0.0235, 0.0126), (0.0302, 0.0080)], wine, [(wine[-1, 0] - 0.0008, 0.2016), (0.0, 0.2012)]]), paint("c27420", rough=0.01, clear=0.62), 72))
    # What was printed on the label, with a pen between the lines
    def paper(middle, half, low, high, seed, torn=0.0, ring=0.0):
        """A label that has turned brown along its edges, with a corner torn off and the mark that a wet glass left."""
        a, z = np.linspace(-half, half, round(61 * half))[None], np.linspace(low, high, round((high - low) / 0.0024))[:, None]
        some = skin(polar(0.0376 + 0.00004 * np.sin(3.1 * a + 60 * z) + 0.00003 * np.sin(150 * z + 2), middle + a, z), LABELS[0], False)
        p, (a, z) = some.mesh[0], (x.ravel() for x in np.broadcast_arrays(a, z))
        edge = np.minimum(0.0376 * (half - np.abs(a)), np.minimum(z - low, high - z))
        gone = (edge < 0.0010 * (0.5 + 0.5 * fine.humps(p, 0.006, 2))) | (np.hypot(0.0376 * (a - half), z - high) < torn * (1 + 0.25 * fine.humps(p, 0.008, 4)))
        brown = 0.10 + 0.55 * np.exp(-edge / 0.0045) + 0.20 * fine.humps(p, 0.030, seed) + 0.12 * fine.humps(p, 0.007, seed + 1) + ring * np.exp(-(((np.hypot(0.0376 * (a + 1.1), z - 0.0760) - 0.0150) / 0.0012) ** 2))
        return toned(some, np.where(gone, 1.0, np.clip(brown, 0, 0.99) * len(LABELS) / (1 + len(LABELS))), [*LABELS, None])

    model += paper(0.0, 1.98, 0.0500, 0.1250, 5, 0.0120, 0.40) + paper(math.pi, 0.68, 0.0560, 0.1010, 15)
    round_ = [(0.0378, 0.0), (0.0378, 0.200)]
    on = lambda mesh, turn=0.0, high=0.0875: wrapped(mesh, round_, turn, high)  # noqa: E731
    flat = lambda x, y: 0 * x + 0.00012  # noqa: E731
    frame = lambda x, y, k=0.0: np.array([(-x + k, -y), (x - k, -y), (x, -y + k), (x, y - k), (x - k, y), (-x + k, y), (-x, y - k), (-x, -y + k), (-x + k, -y)])  # noqa: E731
    wide = 0.0480
    lines = [ribbons(finer(frame(wide - d, 0.0330 - d, 0.004), 0.002)[None], thick, flat) for d, thick in ((0.0, 0.0009), (0.0016, 0.00030), (0.0024, 0.00030))]
    words = [letters("COGNAC", 0.0100, (0, 0.0192)), letters("VIEUX", 0.0052, (-0.0300, 0.0020)), letters("FINE", 0.0052, (0.0300, 0.0020)), letters("GRANDE RESERVE", 0.0032, (0, 0.0143))]
    t = np.linspace(0, 1, 90)

    def words_(rows, thick):
        """Lines of small print, which nobody can read any more: (start, end, height) of each."""
        x0, x1, h = np.array(rows).T[:, :, None]
        wave = 0.00022 * np.sin(3500 * t * (x1 - x0) + 9e3 * h) * (0.5 + 0.5 * np.sin(33 * t + 4e3 * h))
        gaps = np.sin(3650 * t * (x1 - x0) + 7e3 * h) + 0.8 * np.sin(1500 * t * (x1 - x0) + 5e3 * h) < -0.95
        return ribbons(np.stack([x0 + (x1 - x0) * t, h + wave], axis=2), np.where(gaps, 0.0, thick), flat)

    text = words_([(*x, h) for h in np.arange(-0.0285, -0.0215, 0.0022) for x in ((-0.0430, -0.0170), (0.0170, 0.0430))], 0.0007)
    vine = [np.column_stack([s * (0.0225 + 0.0230 * t), -0.0100 + 0.0030 * np.sin(7 * t)]) for s in (1, -1) for t in [np.linspace(0, 1, 40)]]
    sprigs = [moved(leaf(0.0042, 0.0026, 0.0), (x, -0.0100 + 0.0030 * math.sin(7 * (abs(x) - 0.0225) / 0.0230), 0.0001), k * 2.2 + (0.5 if x > 0 else 2.6)) for s in (1, -1) for k in range(7) for x in [s * (0.0235 + 0.0032 * k)]]
    small = [(-0.0190, 0.0190 - 0.0130 * (k % 4 == 3), 0.0040 - 0.0024 * k) for k in range(8)]
    behind = [letters("MIS EN BOUTEILLE", 0.0031, (0, 0.0105)), words_(small, 0.0007), ribbons(finer(frame(0.0232, 0.0200, 0.003), 0.002)[None], 0.0004, flat)]
    model.append(Part(join(*(on(m) for m in (*lines, *words, text, ribbons(vine, 0.00035, flat), *sprigs)), *(on(m, math.pi, 0.0785) for m in behind)), INK))
    model.append(Part(join(on(numbers("1774", 0.0078, (0, -0.0265), flat, 0.15)), on(ribbons(finer(frame(wide - 0.0008, 0.0322, 0.004), 0.002)[None], 0.00035, lambda x, y: 0 * x + 0.00016))), RUBRIC))
    # A seal of red wax on it, pressed with a stamp
    ran = lambda b, r: np.clip(r / 0.0125, 0, 1) ** 3 * (0.0011 * np.sin(2 * b + 1) + 0.0008 * np.sin(5 * b) + 0.0005 * np.sin(9 * b + 2))  # noqa: E731
    crest = lambda b, r: 0.0006 * np.clip((0.0052 * (1 + 0.30 * np.cos(6 * b)) - r) / 0.0008, 0, 1) - 0.0004 * np.exp(-(((r - 0.0074) / 0.0003) ** 2))  # noqa: E731
    seal = spun(line([(0.0118, 0.0), (0.0126, 0.0010), (0.0116, 0.0022), (0.0100, 0.0024), (0.0092, 0.0014), (0.0082, 0.0013), (0.0, 0.0013)], 0.0005, 0.0004), SEALING, 96, lambda b, r, z: np.where(r > 0.0090, ran(b, r), crest(b, r)))
    model.append(Part(on(moved(seal.mesh, yaw=0.3)), seal.colour))
    # The neck was dipped into wax, which has run down
    b = np.arange(120) * math.tau / 120
    drips = sum(d * np.exp(-((np.angle(np.exp(1j * (b - at))) / wide_) ** 2)) for at, d, wide_ in ((0.3, 0.021, 0.16), (1.3, 0.009, 0.20), (2.2, 0.016, 0.14), (3.2, 0.028, 0.15), (4.1, 0.007, 0.22), (5.3, 0.018, 0.17)))
    low = 0.2415 - drips - 0.0008 * np.sin(3 * b)
    s = np.linspace(0, 1, 26)[:, None]
    height = low + (0.2470 - low) * s
    thick = 0.0013 * np.sqrt(np.clip(s / 0.10, 0, 1)) * (1 + 0.55 * np.clip(drips / 0.012, 0, 1) * np.exp(-(((height - low - 0.0022) / 0.0022) ** 2)))
    rows = [polar(np.interp(h, *outer[20:, ::-1].T) + d, b, h) for h, d in zip(height, thick)]
    tip = line([(0.0157, 0.2476), (0.0171, 0.2494), (0.0174, 0.2520), (0.0168, 0.2546), (0.0156, 0.2562), (0.0152, 0.2600), (0.0152, 0.2740), (0.0146, 0.2780), (0.0126, 0.2798), (0.0070, 0.2801), (0.0, 0.2800)], 0.0014, 0.0008)
    rows += [polar(r * (1 + 0.012 * np.sin(3 * b + 90 * z) + 0.008 * np.sin(7 * b)), b, z + 0.0004 * np.sin(2 * b) * (z > 0.27)) for r, z in tip]
    model.append(skin(np.array(rows), SEALING))
    # Dust lies thickest on its shoulders. Somebody has taken it by the neck, and something has run down
    grey = spun(finer(outer[(outer[:, 1] > 0.127) & (outer[:, 1] < 0.2405)], 0.0011) + (0.00015, 0), LABELS[0], 192, by_hand)
    p, n = grey.mesh[0], grey.mesh.normals
    b = np.arctan2(p[:, 1], p[:, 0])
    ran = sum(np.exp(-((np.angle(np.exp(1j * (b - at + 0.05 * np.sin(170 * p[:, 2])))) / wide_) ** 2)) * (p[:, 2] < z) for at, wide_, z in ((0.55, 0.05, 0.176), (2.6, 0.035, 0.186), (4.4, 0.06, 0.168), (5.1, 0.03, 0.180)))
    lies = np.clip(n[:, 2], 0, 1) ** 0.7 * 1.15 + 0.10 * np.interp(p[:, 2], (0.127, 0.150), (0, 1))
    lies = lies * (0.72 + 0.30 * fine.humps(p, 0.020, 7) + 0.16 * fine.humps(p, 0.0035, 8, 2)) * (1 - 0.8 * np.clip(ran, 0, 1)) - 0.55 * np.clip(fine.humps(p + (9, 0, 0), 0.014, 11) - 0.75, 0, 1) * (p[:, 2] > 0.185)
    model += toned(grey, np.clip(lies + 0.05 * fine.humps(p, 0.0012, 21, 2), 0, 0.99), [None, *(paint("8b7e68", rough=1.0, clear=1 - 0.56 * k**1.2, glow=0.0004) for k in np.linspace(0.08, 1, 15))])
    return model


def trophy() -> Model:
    """A gilded cup with two handles and a lid, on a stepped base of black marble. Where no cloth gets to it has gone dark."""
    steps = [(0.0380, 0.0), (0.0390, 0.0008), (0.0390, 0.0066), (0.0382, 0.0074), (0.0372, 0.0078), (0.0366, 0.0092), (0.0366, 0.0288), (0.0372, 0.0302), (0.0384, 0.0308), (0.0390, 0.0316), (0.0390, 0.0348), (0.0382, 0.0356), (0.0330, 0.0358), (0.0312, 0.0366), (0.0302, 0.0384), (0.0300, 0.0488), (0.0290, 0.0500), (0.0240, 0.0504)]
    model: Model = [Part(swept([np.column_stack([_round_rectangle(x, x, 0.0011, 3), np.full(16, z)]) for x, z in steps]), real("Marble016", "35322f", rough=0.13, wide=0.6))]
    # A plate with what it was won for
    model.append(Part(block((0.0008, 0.0232, 0.0094), (0.0373, 0, 0.0190)), BRASSES[1]))
    faces = lambda mesh: moved(moved(mesh, roll=ACROSS), (0.0382, 0, 0.0190), ACROSS)  # noqa: E731
    model.append(Part(join(*(faces(m) for m in (letters("GRAND PRIX", 0.0052, (0, 0.0014)), letters("PARIS  MCMXII", 0.0030, (0, -0.0052)))), *(faces(ribbons(finer([(-0.0215 + d, -0.0077 + d), (0.0215 - d, -0.0077 + d), (0.0215 - d, 0.0077 - d), (-0.0215 + d, 0.0077 - d), (-0.0215 + d, -0.0077 + d)], 0.002)[None], 0.0003, lambda x, y: 0 * x + 0.00006)) for d in (0.0, 0.0007))), paint("2c1d10", rough=0.6)))
    model.append(Part(many(screw(0.0011, 0.0006, 14), [(0.0380, y, z) for y in (-0.0205, 0.0205) for z in (0.0118, 0.0262)], (1.0, 0, 0)), BRASSES[2]))
    stem = line([(0.0, 0.0500), (0.0236, 0.0502), (0.0246, 0.0512), (0.0246, 0.0530), (0.0236, 0.0542), (0.0222, 0.0548), (0.0200, 0.0572), (0.0160, 0.0605), (0.0116, 0.0650), (0.0086, 0.0705), (0.0078, 0.0745), (0.0092, 0.0758), (0.0094, 0.0772), (0.0080, 0.0784), (0.0092, 0.0800), (0.0128, 0.0830), (0.0138, 0.0860), (0.0124, 0.0890), (0.0088, 0.0915), (0.0078, 0.0930), (0.0100, 0.0944), (0.0102, 0.0962), (0.0088, 0.0976), (0.0100, 0.0990)], 0.0014, 0.0005)
    model += dull(spun(stem, GOLDS[0], 126, lambda a, r, z: 0.0015 * (lobes(a, 18) - 0.7) * np.interp(z, (0.0552, 0.0575, 0.0640, 0.0690), (0, 1, 1, 0)) + 0.0013 * (lobes(a, 12) - 0.7) * np.interp(z, (0.0788, 0.0825, 0.0890, 0.0918), (0, 1, 1, 0))), GOLDS, 0.0, 0.42, 1, 3)
    cup = np.vstack([curve([(0.0096, 0.0984), (0.0180, 0.1024), (0.0282, 0.1110), (0.0368, 0.1240), (0.0430, 0.1400), (0.0460, 0.1560), (0.0470, 0.1720), (0.0474, 0.1860), (0.0482, 0.1930)], 54), line([(0.0486, 0.1938), (0.0502, 0.1944), (0.0508, 0.1954), (0.0502, 0.1966), (0.0470, 0.1970)], 0.0012, 0.0003)])
    raised = lambda z, at, wide: np.exp(-(((z - at) / wide) ** 4))  # noqa: E731
    model += dull(spun(cup, GOLDS[0], 220, lambda a, r, z: 0.0024 * (lobes(a, 22) ** 0.9 - 0.75) * np.interp(z - 0.0040 * lobes(a, 22), (0.0990, 0.1045, 0.1310, 0.1375), (0, 1, 1, 0)) + 0.0009 * (raised(z, 0.1475, 0.0012) + raised(z, 0.1505, 0.0005) + raised(z, 0.1795, 0.0005) + raised(z, 0.1825, 0.0012))), GOLDS, 0.0, 0.42, 2, 3)
    # Laurel around it, tied with ribbon in front and behind
    r, rng = 0.0467, np.random.default_rng(7)
    one = leaf(0.0125, 0.0052, 0.0012, 0.0012)
    for front in (0.0, math.pi):
        sprays, berries = [], [(0, 0, 0.0016)]
        for side in (1, -1):
            for k in range(13):
                x = side * (0.0050 + 0.0053 * k)
                sprays += [moved(one, (x, dy, 0.0001), side * (lean - ACROSS) + rng.normal(0, 0.06)) for dy, lean in ((0.0012, 0.55), (0.0, 0.02), (-0.0012, -0.55))]
                berries += [(x + side * 0.0024, dy, 0.0009) for dy in (0.0044, -0.0044) if k % 2 == 0]
        sprays += [moved(leaf(0.0080, 0.0044, 0.0014, 0.0006), (0, 0, 0.0006), turn) for turn in (1.1, -1.1, 2.3, -2.3)]
        model += [Part(wrapped(join(*sprays), cup, front, 0.1651), GOLDS[0]), Part(wrapped(many(dome(0.0011, 0.0011), np.array(berries)), cup, front, 0.1651), GOLDS[1])]
    model.append(Part(many(dome(0.0013, 0.0012), circle(0.0502, 104, 0.1957), polar(1.0, np.arange(104) * math.tau / 104, 0.3)), GOLDS[0]))
    lid = line([(0.0470, 0.1972), (0.0506, 0.1974), (0.0510, 0.1984), (0.0500, 0.1996), (0.0476, 0.2004), (0.0462, 0.2016), (0.0452, 0.2044), (0.0412, 0.2098), (0.0344, 0.2152), (0.0252, 0.2196), (0.0160, 0.2226), (0.0112, 0.2240), (0.0108, 0.2254), (0.0076, 0.2264), (0.0060, 0.2282), (0.0074, 0.2298), (0.0090, 0.2308), (0.0090, 0.2320), (0.0070, 0.2332)], 0.0011, 0.0005)
    top = spun(lid, GOLDS[0], 216, lambda a, r, z: 0.0018 * (lobes(a, 18) - 0.7) * np.interp(r, (0.0125, 0.0165, 0.0405, 0.0450), (0, 1, 1, 0)) * (z > 0.2020))
    (v, f), n = top.mesh, top.mesh.normals
    swirl = np.repeat(11 * np.clip(0.045 - lid[:, 0], 0, None) * (lid[:, 1] > 0.2020), len(v) // len(lid))  # so far each row of points turns, and the ribs with it
    twist = lambda p: np.column_stack([p[:, 0] * np.cos(swirl) + p[:, 1] * np.sin(swirl), p[:, 1] * np.cos(swirl) - p[:, 0] * np.sin(swirl), p[:, 2]])  # noqa: E731
    model += dull(Part(Skin(twist(v), f, top.mesh.uv, twist(n)), top.colour), GOLDS, 0.0, 0.42, 3, 3)
    cone = line([(0.0068, 0.2330), (0.0088, 0.2345), (0.0108, 0.2385), (0.0116, 0.2440), (0.0117, 0.2510), (0.0112, 0.2575), (0.0094, 0.2630), (0.0060, 0.2668), (0.0, 0.2684)], 0.0009, 0.0012)

    def scales(a, r, z):
        u, w = a * 9 / math.tau, (z - 0.2340) / 0.0066
        grid = 1 - 2 * np.maximum(np.abs((u + w) % 1 - 0.5), np.abs((u - w) % 1 - 0.5))
        return 0.0014 * (np.clip(grid, 0, 0.6) - 0.35) * np.interp(z, (0.2345, 0.2375, 0.2640, 0.2675), (0, 1, 1, 0))

    model += dull(spun(cone, GOLDS[0], 108, scales), GOLDS, 0.0, 0.40, 4, 2)
    for s in (1, -1):
        ear = curve([(0, 0.0512, 0.1702), (0, 0.0538, 0.1728), (0, 0.0560, 0.1712), (0, 0.0552, 0.1682), (0, 0.0518, 0.1676), (0, 0.0484, 0.1710), (0, 0.0484, 0.1780), (0, 0.0540, 0.1845), (0, 0.0640, 0.1866), (0, 0.0734, 0.1820), (0, 0.0776, 0.1710), (0, 0.0762, 0.1590), (0, 0.0690, 0.1470), (0, 0.0580, 0.1395), (0, 0.0478, 0.1352), (0, 0.0412, 0.1312), (0, 0.0400, 0.1264), (0, 0.0428, 0.1222), (0, 0.0476, 0.1220), (0, 0.0502, 0.1256), (0, 0.0484, 0.1290), (0, 0.0450, 0.1284), (0, 0.0446, 0.1256), (0, 0.0462, 0.1248)], 132) * (1, s, 1)
        t = np.linspace(0, 1, 132)
        thick = np.interp(t, (0, 0.047, 0.20, 0.31, 0.43, 0.55, 0.67, 0.75, 0.93, 1), (0.0024, 0.0017, 0.0026, 0.0040, 0.0048, 0.0042, 0.0032, 0.0024, 0.0016, 0.0024))
        model += dull(limb(ear, thick, 0.86 * thick, GOLDS[0], 16, (1.0, 0, 0)), GOLDS, 0.03, 0.40, 9, 3)
        blade = leaf(0.0290, 0.0110, 0.0022, 0.0, 0.35)
        on = 0.37 + 0.18 * blade[0][:, 1] / 0.0290  # so far along the handle
        middle, way = (np.stack([np.interp(on, t, column) for column in x.T], axis=1) for x in (ear, np.gradient(ear, axis=0)))
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        out, r = np.cross(way, (1.0, 0, 0)) * -s, np.interp(on, t, thick)
        round_ = blade[0][:, 0] / r  # it was laid around the handle
        r = r + 1.2 * blade[0][:, 2] - 0.0001 + 0.003 * np.clip(blade[0][:, 1] / 0.0290 - 0.80, 0, 1)
        model += dull(Part(as_skin((middle + (r * np.sin(round_))[:, None] * (1.0, 0, 0) * s + out * (0.86 * r * np.cos(round_))[:, None], blade[1])), GOLDS[0]), GOLDS, 0.0, 0.5, 5, 1)
    return model


REDS = [real("Plastic018A", c, rough=0.16, wide=0.25, bump=0.3, coat=1.0) for c in ("7a261d", "701f19", "661a15", "5b1612", "51120f", "470f0d", "3d0c0b")]
WHITES = real("grey_plaster", "cfc6b2", rough=0.14, wide=0.25, bump=0.12, coat=0.8)
ENAMEL = paint("d8d2c2", rough=0.12, coat=1.0)


def vase() -> Model:
    """Red china with raised gilding, and tulips from the photograph of an old jug in two white fields."""
    jug = scan("jug_01", back=False, tint="cfc9ba")
    out = smooth([(0.0452, 0.0060), (0.0700, 0.045), (0.078, 0.095), (0.062, 0.150), (0.030, 0.190), (0.0232, 0.210), (0.0290, 0.228), (0.0292, 0.2470)], 12)
    foot = line([(0.0, 0.0050), (0.0380, 0.0044), (0.0396, 0.0006), (0.0410, 0.0), (0.0436, 0.0), (0.0448, 0.0010), (0.0452, 0.0056)], 0.0030, 0.0005)
    lip = [(0.0294, 0.2482), (0.0291, 0.2494), (0.0283, 0.2502), (0.0270, 0.2502), (0.0260, 0.2494)]
    glaze = spun(np.vstack([foot, out, lip[:3]]), REDS[0], 144, lambda a, r, z: 0.0003 * np.cos(2 * a + 1) * np.clip(z / 0.05, 0, 1))
    p = glaze.mesh[0]
    model = toned(glaze, 0.42 + 0.22 * fine.humps(p, 0.060, 3) + 0.12 * fine.humps(p, 0.014, 5) + 0.5 * np.exp(-(((p[:, 2] - 0.205) / 0.012) ** 2)) - 0.5 * np.clip((p[:, 2] - 0.236) / 0.010, 0, 1) - 0.3 * np.clip((0.012 - p[:, 2]) / 0.008, 0, 1), REDS)
    model.append(spun([*lip[2:], *((max(r - 0.0036, 0.004), z) for r, z in out[::-3] if z > 0.014), (0.0, 0.0125)], WHITES, 96))
    # Gilded bands, worn through here and there
    for z, wide, seed in ((0.0052, 0.0034, 1), (0.0235, 0.0012, 2), (0.0262, 0.0005, 3), (0.1600, 0.0005, 4), (0.1628, 0.0014, 5), (0.2098, 0.0030, 6), (0.2455, 0.0060, 7), (0.2370, 0.0006, 8)):
        rows = np.array([wrapped((np.array([(0.0, d, h)]), [[0, 0, 0]]), out, 0.0, max(z, 0.0062))[0][0] for d, h in ((-wide / 2, -0.0002), (-wide / 2 + 0.0002, 0.0003), (0.0, 0.0004), (wide / 2 - 0.0002, 0.0003), (wide / 2, -0.0002))])[:, [0, 2]]
        band = spun(rows, GOLD_LEAF, 144)
        model += toned(band, 0.30 + 0.34 * fine.humps(band.mesh[0], 0.012, 30 + seed), [GOLD_LEAF, GOLDS[1], None][: 3 if z > 0.20 or z < 0.02 else 2])
    gold, pearls = [], []
    for z, count in ((0.0205, 72), (0.1660, 80), (0.2125, 44)):
        pearls += [wrapped(dome(0.0012, 0.0010), out, k * math.tau / count, z) for k in range(count)]
    # Tongues of leaves at its foot and on its neck
    for count, z, long, wide, turn in ((18, 0.0275, 0.0170, 0.0100, 0.0), (18, 0.0275, 0.0100, 0.0050, 0.5), (12, 0.2075, 0.0330, 0.0108, 0.0), (12, 0.2075, 0.0180, 0.0050, 0.5)):
        gold += [wrapped(moved(leaf(long, wide, 0.0011, 0.0, 0.25 if long > 0.012 else 0.0), yaw=0.0 if z < 0.1 else math.pi), out, (k + turn) * math.tau / count, z) for k in range(count)]
    # Two fields with flowers, in frames of leaves
    x, y = 0.0385, 0.0415
    b = np.linspace(0, math.tau, 97)
    for side in (1, -1):
        turn = side * ACROSS
        if scanned(jug):
            (v, f), n, uv = jug[0].mesh, jug[0].mesh.normals, jug[0].mesh.uv
            near = f[(n[f][:, :, 1] * side > 0.15).all(axis=1) & (v[f][:, :, 1] * side > 0.02).all(axis=1)]
            rows = np.column_stack([-side * 0.60 * (v[:, 0] + 0.023), 0.60 * (v[:, 2] - 0.090), 0 * v[:, 0] + 0.0003, uv])[near]
            for _ in range(2):  # smaller triangles follow the bulge better
                p, q, r = rows.transpose(1, 0, 2)
                pq, qr, rp = (p + q) / 2, (q + r) / 2, (r + p) / 2
                rows = np.concatenate([np.stack(t, axis=1) for t in ((p, pq, rp), (pq, q, qr), (rp, qr, r), (pq, qr, rp))])
            rows = _sides(np.concatenate([rows, (rows[:, :, :1] / x) ** 2 + (rows[:, :, 1:2] / y) ** 2], axis=2), 1.0)[0]
            rows, f = np.unique(rows.reshape(-1, 6).round(8), axis=0, return_inverse=True)
            field = Skin(rows[:, :3], f.reshape(-1, 3), rows[:, 3:5], np.tile((0, 0, 1.0), (len(rows), 1)))
            model.append(Part(wrapped(field, out, turn, 0.0965), jug[0].colour._replace(rough=0.12, coat=0.8, lay="own")))
        else:
            model.append(Part(wrapped(moved(fine.lathe([(1.0, 0.0), (0.0, 0.0003)], 48), (0, 0, 0)), out, turn, 0.0965), WHITES))
        for grow, thick in ((1.0, 0.0015), (1.075, 0.0007)):
            gold.append(wrapped(tube(np.column_stack([grow * x * np.cos(b), grow * y * np.sin(b), 0 * b + 0.0004]), thick, 8), out, turn, 0.0965))
        edge = [(1.12 * x * math.cos(t), 1.12 * y * math.sin(t), t) for t in np.arange(40) * math.tau / 40 + math.pi / 40]
        gold += [wrapped(moved(leaf(0.0072, 0.0034, 0.0009), (u, w, 0.0001), t - ACROSS + (0.9 if (t < ACROSS or math.pi < t < 3 * ACROSS) else -0.9)), out, turn, 0.0965) for u, w, t in edge]
        for up in (1, -1):  # a palmette over and under each
            gold += [wrapped(moved(leaf(0.0150 - 0.0022 * abs(k), 0.0046, 0.0013, 0.0, 0.0), (0.0008 * k, up * (1.10 * y), 0.0004), (0 if up > 0 else math.pi) - 0.46 * k), out, turn, 0.0965) for k in range(-3, 4)]
            pearls.append(wrapped(many(dome(0.0021, 0.0017, 16), [(0, up * 1.10 * y, 0.0006)]), out, turn, 0.0965))
    # Tendrils between the fields
    for turn in (0.0, math.pi):
        for up in (1, -1):
            for side in (1, -1):
                t = np.linspace(0, 1, 60)
                for start, size, way in ((0.004, 0.0150, 1), (0.018, 0.0110, -1), (0.030, 0.0080, 1)):
                    if up < 0 and start > 0.02:
                        continue
                    spin = 5.2 * t
                    r = size * (1 - 0.80 * t) * 0.62
                    vine = np.column_stack([side * (0.0008 + r[0] - r * np.cos(spin)), up * (start + r * np.sin(spin) * 1.2), 0 * t + 0.0003])
                    gold.append(wrapped(tube(vine, np.interp(t, (0, 0.5, 1), (0.0008, 0.0006, 0.0011)), 7), out, turn, 0.0965))
                    gold += [wrapped(moved(leaf(0.42 * size, 0.18 * size, 0.0008), vine[k], side * up * (-1.0 + 0.9 * j) + (0 if up > 0 else math.pi)), out, turn, 0.0965) for j, k in enumerate((8, 20, 32))]
            gold.append(wrapped(tube(np.column_stack([0 * t, up * 0.044 * t, 0 * t + 0.0004]), np.interp(t, (0, 1), (0.0011, 0.0005)), 7), out, turn, 0.0965))
            gold += [wrapped(moved(leaf(0.0120 - 0.0016 * abs(k), 0.0040, 0.0011), (0, up * 0.0400, 0.0003), (0 if up > 0 else math.pi) - 0.5 * k), out, turn, 0.0965) for k in range(-2, 3)]
        pearls.append(wrapped(many(dome(0.0026, 0.0020, 16), [(0, 0, 0.0004)]), out, turn, 0.0965))
    # Small stars all over what is left
    stars, tree = [], []
    for row, z in enumerate(np.arange(0.0480, 0.1560, 0.0105)):
        r = float(np.interp(z, out[:, 1], out[:, 0]))
        count = round(math.tau * r / 0.0125)
        for k in range(count):
            a = (k + 0.5 * (row % 2)) * math.tau / count
            off = [abs(math.remainder(a - s, math.tau)) * r for s in (ACROSS, -ACROSS)]
            along = (z - 0.0965) / 0.95
            if min(((o / (1.36 * x)) ** 2 + (along / (1.42 * y)) ** 2) for o in off) > 1 and min(abs(math.remainder(a - s, math.tau)) * r for s in (0.0, math.pi)) > 0.0225 - 0.25 * abs(along):
                stars.append((a, z))
    gold += [wrapped(star(4, 0.0023, 0.0007, 0.0005), out, a, z) for a, z in stars]
    model += [Part(join(*gold), GOLD_LEAF), Part(join(*pearls), ENAMEL)]
    return model


WASHES = [real("Paper005", c, rough=0.88, wide=0.30, bump=0.6) for c in ("a98a52", "a07a52", "8f8c5c")]  # with which the lands on a chart were painted
SILK = real("crepe_satin", "77202a", rough=0.38, metal=0.0, wide=0.10)
STAND = real("dark_wood", "6e4426", rough=0.32, wide=0.32, bump=0.4, coat=0.5)


def map_roll() -> Model:
    """A sea chart on old parchment, rolled around a turned rod, tied with silk and sealed."""
    rng, model, high, start = np.random.default_rng(17), [], 0.0274, 1.08
    turn = np.linspace(0, math.tau * 7.0, 60 * 7 + 1)  # how far the parchment has been rolled in, from its loose edge

    def spiral(turn, less=0.0):
        k = 1 - 0.045 * turn / math.tau + 0.052 * np.exp(-turn / 0.17) + 0.005 * np.sin(2.3 * turn + 1) * np.clip(turn, 0, 1)
        return (0.0306 * k - less) * np.cos(start + turn), (0.0266 * k - less) * np.sin(start + turn)

    def end(side, turn):
        """Where the parchment ends on one side: worn away here and there."""
        far = np.column_stack([turn * 0.029, 0 * turn, 0 * turn + side])
        return side * (0.1300 - 0.0011 * (1 + fine.humps(far, 0.012, 5)) - 0.0060 * np.clip(fine.humps(far, 0.020, 9, 2) - 0.55, 0, 1) - 0.0007 * np.sin(3.1 * turn))

    first = turn[turn < 1.06 * math.tau]
    t = np.unique(np.concatenate([[0, 0.012, 0.03, 0.97, 0.988, 1], np.linspace(0, 1, 46)]))[:, None]
    x = end(-1, first) + (end(1, first) - end(-1, first)) * t
    y, z = spiral(first)
    grid = np.stack(np.broadcast_arrays(x, y, high + z), axis=2)
    whole = skin(grid, OLD_PAPER[0], False)
    p = whole.mesh[0]
    far = np.broadcast_to(first * 0.029, x.shape).ravel()
    ends = np.minimum(x - end(-1, first), end(1, first) - x).ravel()
    stains = sum(np.exp(-(((np.hypot(p[:, 0] - at, far - down) - size) / 0.0011) ** 2)) + 0.45 * (np.hypot(p[:, 0] - at, far - down) < size) for at, down, size in ((0.086, 0.012, 0.016), (-0.024, 0.172, 0.011), (-0.098, 0.150, 0.019)))
    model += toned(whole, 0.10 + 0.55 * np.exp(-ends / 0.0055) + 0.50 * np.exp(-far / 0.0035) + 0.15 * fine.humps(p, 0.040, 3) + 0.10 * fine.humps(p, 0.009, 6) + 0.17 * stains, OLD_PAPER)
    y, z = spiral(first, 0.00030)
    sheets = [sheet(np.stack(np.broadcast_arrays(x, y, high + z), axis=2)[[0, 2, 24, -3, -1]], 0.00022)]
    rest = turn[turn > 0.98 * math.tau]
    y, z = spiral(rest)
    for side in (1, -1):
        out = end(side, rest) - side * (0.0014 + 0.0018 * np.sin(0.55 * rest + side) ** 2)
        sheets.append(sheet(np.stack(np.broadcast_arrays(np.stack([out - side * 0.030, out])[:: side], y, high + z), axis=2), 0.00030))
    model.append(Part(join(*sheets), OLD_PAPER[2]))

    # What was drawn on it. A place on the chart is so far to the right (seen from +y, along -x) and so far from the loose edge
    fine_turn = np.linspace(0, 1.05 * math.tau, 721)
    y, z = spiral(fine_turn)
    gone = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(z)))])
    way = np.stack([np.gradient(z), -np.gradient(y)])
    way /= np.linalg.norm(way, axis=0)

    def rolled(mesh: Mesh) -> Mesh:
        v = np.asarray(mesh[0], dtype=float)
        y0, z0, dy, dz = (np.interp(v[:, 1], gone, column) for column in (y, z, *way))
        return np.column_stack([-v[:, 0], y0 + v[:, 2] * dy, high + z0 + v[:, 2] * dz]), mesh[1]

    flat = lambda x, y: 0 * x + 0.00010  # noqa: E731
    long, broad = 0.1205, 0.1810
    rays, hairs, coasts = [], [], []
    for k, (cx, cy) in enumerate(((-0.030, 0.045), (0.052, 0.128), (-0.096, 0.112))):
        for a in np.arange(16) * math.tau / 16 + 0.05 * k:
            t = min([((long if math.cos(a) > 0 else -long) - cx) / math.cos(a) if abs(math.cos(a)) > 1e-6 else 9, ((broad if math.sin(a) > 0 else 0.0060) - cy) / math.sin(a) if abs(math.sin(a)) > 1e-6 else 9])
            rays.append((cx, cy) + np.linspace(0, t, 40)[:, None] * (math.cos(a), math.sin(a)))
    model.append(Part(rolled(ribbons(rays, 0.00022, flat)), paint("6d4a2e", rough=0.8)))
    for k, land in enumerate(COASTS):
        p = np.array(land) * (0.00066, 0.00122) + (0.0, 0.0935)
        coast = finer(np.vstack([p, p[:1]]), 0.0011)[:-1]
        coast = coast + 0.00055 * np.column_stack([fine.humps(np.column_stack([coast, np.full(len(coast), float(j))]), 0.0040, 40 + j, 2) for j in (0, 1)])
        coast = np.clip(coast, (-long, 0.0062), (long, broad))
        coast = coast[np.append(np.linalg.norm(np.diff(coast, axis=0), axis=1) > 1e-5, True)]
        low, top = coast.min(axis=0), coast.max(axis=0)
        if min(top - low) < 0.002:  # it lies beyond the edge of the chart
            continue
        inner = np.stack(np.meshgrid(np.arange(low[0], top[0], 0.0040), np.arange(low[1], top[1], 0.0018)), axis=2).reshape(-1, 2) + 0.0002
        inner = inner[within(inner, coast)] if len(inner) else inner
        inner = inner[np.min(np.hypot(inner[:, :1] - coast[:, 0], inner[:, 1:] - coast[:, 1]), axis=1) > 0.0010] if len(inner) else inner
        points = np.vstack([coast, inner])
        f = _filled(points, coast)
        a, b, c = points[f].transpose(1, 0, 2)
        turned_ = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) < 0
        model.append(Part(rolled((np.column_stack([points, np.full(len(points), 0.00005)]), np.where(turned_[:, None], f[:, ::-1], f))), WASHES[k % 3]))
        coasts.append(rolled(ribbons(np.vstack([coast, coast[:2]])[None], 0.00050, flat)))
        side = np.roll(coast, -2, axis=0) - np.roll(coast, 2, axis=0)
        if np.sum(coast[:, 0] * np.roll(coast[:, 1], -1) - np.roll(coast[:, 0], -1) * coast[:, 1]) < 0:
            side = -side
        for (px, py), s in zip(coast[::2], np.sign(side[::2, 1])):  # the sea is hatched along the coasts
            hairs.append([(px + s * 0.0004, py), (px + s * (0.0016 + 0.0010 * rng.uniform()), py)])
        for px, py in inner[rng.uniform(size=len(inner)) < 0.075]:  # mountains
            s = rng.uniform(0.0009, 0.0015)
            coasts += [rolled(ribbons([[(px - s, py), (px - 0.1 * s, py + 1.5 * s), (px + 0.2 * s, py + 1.4 * s), (px + 1.2 * s, py)]], 0.00028, flat))]
            hairs += [[(px + (0.3 + 0.3 * j) * s, py + (1.2 - 0.4 * j) * s), (px + (0.3 + 0.3 * j) * s, py + (0.5 - 0.3 * j) * s)] for j in range(3)]
    model.append(Part(join(*coasts, rolled(ribbons(np.clip(hairs, (-long, 0.006), (long, broad)), 0.00020, flat))), INK))
    frame = [ribbons(finer([(-a, b), (a, b), (a, c), (-a, c), (-a, b)], 0.003)[None], thick, flat) for a, b, c, thick in ((long + 0.0012, 0.0050, broad + 0.0008, 0.00050), (long - 0.0008, 0.0070, broad - 0.0012, 0.00025))]
    frame += [ribbons([[(u, b), (u + 0.0040, b)] for u in np.arange(-long, long - 0.004, 0.0080)], 0.0016, flat) for b in (0.0060, broad - 0.0002)]
    words = [letters("OCEANUS", 0.0058, (-0.076, 0.118)), letters("MARE INCOGNITUM", 0.0040, (0.030, 0.0160)), letters("TERRA AUSTRALIS", 0.0036, (-0.010, 0.0098)), letters("INDIA", 0.0030, (0.047, 0.115)), letters("AFRICA", 0.0042, (0.014, 0.0960))]
    wave = np.linspace(0, math.pi, 12)
    serpent = [np.column_stack([-0.098 + 0.0052 * k + s * np.cos(wave), 0.0760 + 1.5 * s * np.sin(wave)]) for k, s in enumerate((0.0021, 0.0019, 0.0016, 0.0012, 0.0008))]
    model.append(Part(rolled(join(*frame, *(m if m[0][:, 2].any() else (m[0] + (0, 0, 0.00012), m[1]) for m in words), ribbons(serpent, 0.00050, flat))), INK))
    lift = lambda mesh, at, h: (mesh[0] + (*at, h), mesh[1])  # noqa: E731
    for at, size in (((-0.012, 0.152), 0.0150), ((0.092, 0.032), 0.0110)):  # roses that show where the winds come from
        a = np.linspace(0, math.tau, 73)
        rings = [np.column_stack([at[0] + r * size * np.cos(a), at[1] + r * size * np.sin(a)]) for r in (0.62, 0.66, 0.40)]
        model.append(Part(rolled(join(ribbons(rings, 0.00026, flat), lift(moved(star(8, 0.60 * size, 0.24 * size, 0.0), yaw=math.pi / 8), at, 0.00012), lift(leaf(0.20 * size, 0.18 * size, 0.0), (at[0], at[1] + 1.02 * size), 0.00012))), INK))
        model.append(Part(rolled(lift(star(4, size, 0.20 * size, 0.0), at, 0.00015)), RUBRIC))
        model.append(Part(rolled(lift(moved(star(4, 0.72 * size, 0.16 * size, 0.0), yaw=math.pi / 4), at, 0.00014)), paint("9a7a34", rough=0.5)))
        model.append(Part(rolled(lift(star(12, 0.10 * size, 0.09 * size, 0.0), at, 0.00018)), OLD_PAPER[1]))

    # Two ribbons of silk around it. One has a bow, the other a seal
    a = np.linspace(0, math.tau, 91)[:-1]
    over = 1.012 + 0.052 * np.exp(-(np.abs(np.angle(np.exp(1j * (a - start - 0.04))) / 0.23) ** 2.6))
    for at, askew in ((0.0550, 0.030), (-0.0550, -0.045)):
        w = np.linspace(-0.0062, 0.0062, 9)[:, None]
        crease = 0.00028 * (1 + np.sin(1100 * w + 2.2 * np.sin(2 * a))) + 0.0003 * np.sin(3 * a + 300 * w) ** 2
        y, z = (0.0306 * over + crease) * np.cos(a), (0.0266 * over + crease) * np.sin(a)
        model.append(skin(np.stack(np.broadcast_arrays(at + w + askew * y, y, np.maximum(high + z, 0.0001)), axis=2), SILK))
    tied, (v, f) = [], fine.globe(8)
    t, u = np.linspace(0, 1, 37)[:, None], np.linspace(-1, 1, 13)
    for s in (1, -1):  # two loops that are gathered in the knot, and two ends that lie on the paper
        far = np.sin(math.pi * t)  # 1 where a loop turns back
        y = 0.0165 * ((0.10 + 0.26 * far**0.8) * u + 0.17 * far)
        z = 0.0165 * (0.05 + 0.20 * t + 0.17 * far * t) + 0.0007 * np.cos(7.5 * u + s) * np.exp(-2.4 * far) + 0.0004 * np.cos(4 * u + 6 * t + s) - y**2 / 0.10
        tied.append(sheet(np.stack(np.broadcast_arrays(s * 0.0165 * (0.06 + 0.92 * far**0.75), y, z), axis=2), 0.0003))
        long, half = 0.0185 * t * (1 - 0.16 * (1 - np.abs(u))), 0.0165 * (0.11 + 0.15 * t**0.6) * u  # cut like the tail of a swallow
        x, y = s * 0.50 * long + 0.87 * half, -0.0015 - 0.87 * long + s * 0.50 * half
        tied.append(sheet(np.stack([x, y, 0.0009 + 0.0005 * np.cos(6 * u) * np.exp(-3 * t) + 0.0007 * np.sin(9 * t + s) ** 2 - y**2 / 0.058], axis=2), 0.0003))
    tied.append((v * (0.0031, 0.0037, 0.0025) * (1 + 0.05 * np.cos(9 * v[:, 1:2])) + (0, 0, 0.0030), f))
    model.append(Part(moved(join(*tied), (0.0550, 0.0020, high + 0.0276), 0.35), SILK))
    lean = 0.93
    there = (-0.0555, 0.0320 * math.cos(lean), high + 0.0280 * math.sin(lean))
    ran = lambda b, r: np.clip(r / 0.0085, 0, 1) ** 3 * (0.0008 * np.sin(2 * b + 1) + 0.0006 * np.sin(5 * b) + 0.0004 * np.sin(9 * b + 2))  # noqa: E731
    crest = lambda b, r: 0.0005 * np.clip((0.0036 * (1 + 0.40 * np.cos(5 * b)) - r) / 0.0006, 0, 1)  # noqa: E731
    seal = spun(line([(0.0078, -0.0010), (0.0086, 0.0006), (0.0080, 0.0017), (0.0070, 0.0020), (0.0064, 0.0011), (0.0056, 0.0010), (0.0, 0.0010)], 0.0006, 0.0004), SEALING, 72, lambda b, r, z: np.where(r > 0.0062, ran(b, r), crest(b, r)))
    model.append(Part(many(seal.mesh, [there], [(0, math.cos(lean), math.sin(lean))]), SEALING))
    tails = []
    for s, far in ((-1, 0.0300), (1, 0.0240)):
        t, u = np.linspace(0, 1, 18)[:, None], np.linspace(-1, 1, 7)
        t = t * (1 - 0.17 * (1 - np.abs(u)) - 0.03 * s * u)  # cut like the tail of a swallow
        down, off = lean - far / 0.0305 * t, 0.0004 + 0.0016 * np.sin(4.1 * t) ** 2 + 0.0003 * np.cos(2.5 * u + 5 * t)
        tails.append(sheet(np.stack([-0.0555 + s * (0.0015 + 0.0060 * t) + 0.0030 * u, (0.0320 + off) * np.cos(down), high + (0.0280 + off) * np.sin(down)], axis=2), 0.0003))
    model.append(Part(join(*tails), SILK))
    # The rod it is rolled around
    knob = np.vstack([line([(0.0, 0.1050), (0.0096, 0.1050), (0.0096, 0.1282), (0.0132, 0.1286), (0.0139, 0.1296), (0.0139, 0.1330), (0.0132, 0.1342), (0.0092, 0.1350), (0.0080, 0.1366), (0.0092, 0.1382), (0.0096, 0.1394), (0.0080, 0.1408)], 0.0040, 0.0005), curve([(0.0078, 0.1412), (0.0104, 0.1438), (0.0132, 0.1486), (0.0136, 0.1540), (0.0116, 0.1590), (0.0076, 0.1622), (0.0050, 0.1636), (0.0058, 0.1650), (0.0050, 0.1668), (0.0, 0.1682)], 40)])
    model.append(Part(join(*(moved(fine.lathe(knob, 40), (0, 0, high), 0, s * ACROSS) for s in (1, -1))), EBONY))
    low = min(float(np.asarray(p.mesh[0])[:, 2].min()) for p in model)
    return [Part(moved(p.mesh, (0, 0, -low)), p.colour) for p in model]


DARK_HULL = [real("Plastic018A", c, rough=0.42, wide=0.06) for c in ("1c1917", "b8a888", "9a6a2c")]
PLANKS, SPARS = real("oak_veneer_01", "a88a5c", rough=0.6, wide=0.06), real("dark_wood", "5e3d22", rough=0.5, wide=0.30)
SEAS = shades("Plastic018A", "10323b", "2f6f74", 6, (0.22, 0.30), wide=0.10, bump=0.8) + shades("Plastic018A", "5c9290", "d3d9d0", 4, (0.35, 0.6), wide=0.10, bump=0.8)
CANVAS = real("rough_linen", "cfc3a4", rough=0.95, wide=0.08)
CORD = real("Rope001", "a48c62", rough=0.95, wide=0.06)


def ship_in_bottle() -> Model:
    """A ship with three masts on a sea of painted putty, in an old bottle on a stand of mahogany."""
    rng, h, model = np.random.default_rng(23), 0.052, []
    lay = lambda mesh: moved(mesh, (0, 0, h), 0, ACROSS)  # noqa: E731  what is turned around z lies along x
    outer = np.vstack([line([(0.0, -0.0915), (0.0130, -0.0918), (0.0220, -0.0934), (0.0275, -0.0949), (0.0312, -0.0946), (0.0335, -0.0920), (0.0340, -0.0880)], 0.0050, 0.0016), curve([(0.0340, -0.0850), (0.0341, -0.0300), (0.0340, 0.0300), (0.0334, 0.0440), (0.0305, 0.0572), (0.0240, 0.0690), (0.0172, 0.0772), (0.0134, 0.0832), (0.0121, 0.0900), (0.0117, 0.0980), (0.0116, 0.1050)], 60), line([(0.0117, 0.1056), (0.0134, 0.1062), (0.0140, 0.1076), (0.0138, 0.1098), (0.0128, 0.1110), (0.0106, 0.1112), (0.0097, 0.1104)], 0.0020, 0.0005)])
    keep = (outer[:, 1] > -0.0870) & (outer[:, 1] < 0.1045)
    inner = np.column_stack([outer[keep][:, 0] - 0.0021, outer[keep][:, 1]])
    wall = np.vstack([outer, inner[::-1], [(0.0300, -0.0886), (0.0250, -0.0898), (0.0130, -0.0886), (0.0, -0.0882)]])
    uneven = lambda a, r, z: 0.00025 * np.cos(2 * a + 0.4 + 14 * z) * (r > 0.018)  # noqa: E731
    model.append(Part(lay(spun(wall, CLEAR, 96, uneven).mesh), paint("dcece2", rough=0.02, clear=0.93)))
    room = lambda x: np.interp(x, inner[:, 1], inner[:, 0]) - 0.0003  # noqa: E731

    # The sea: putty that was pressed into the bottle, combed into waves and painted
    level = h - 0.0140
    x, u = np.linspace(-0.0868, 0.0500, 150), np.linspace(-1, 1, 49)[:, None]
    sink = 0.0190 * np.clip((x - 0.0300) / 0.0200, 0, 1) ** 1.6 + 0.0150 * np.clip((-0.0800 - x) / 0.0068, 0, 1) ** 2
    y = u * np.sqrt(np.maximum(room(x) ** 2 - (h - level + sink) ** 2, 1e-8))
    p = np.stack(np.broadcast_arrays(x, y, 0 * y), axis=2)
    beside = np.clip(1 - ((x + 0.0230) / 0.0330) ** 2, 0, 1) ** 0.6 * 0.0070  # half as wide as the ship
    near = np.exp(-np.maximum(np.abs(y) - beside, 0) / 0.0016) * (np.abs(x + 0.0230) < 0.0330)
    wake = np.exp(-(((np.abs(y) - 0.0062 - 0.24 * np.clip(0.004 - x, 0, 1)) / 0.0013) ** 2)) * np.clip((0.0100 - x) / 0.004, 0, 1) * np.exp(-np.clip(0.010 - x, 0, 1) / 0.055)
    waves = 0.55 * np.sin(330 * x + 60 * y + 1.6 * np.sin(170 * y)) + 0.30 * np.sin(610 * x - 190 * y + 1.0) + 0.5 * fine.humps(p.reshape(-1, 3), 0.0085, 4).reshape(y.shape)
    calm = (1 - np.abs(u) ** 10)
    z = level - sink + (0.0009 * waves + 0.0012 * wake + 0.0006 * near) * calm + 0.0010 * np.abs(u) ** 8
    top = skin(np.stack(np.broadcast_arrays(x, y, z), axis=2), SEAS[0], False)
    foam = 0.16 + 0.13 * waves + 0.75 * np.clip(waves - 0.85, 0, 1) + 0.62 * wake * (0.7 + 0.5 * fine.humps(p.reshape(-1, 3), 0.0022, 8, 2).reshape(y.shape)) + 0.45 * near
    model += toned(top, np.asarray(foam * calm + 0.1 * (1 - calm)).ravel(), SEAS)
    bed = np.stack(np.broadcast_arrays(x, y, h - np.sqrt(np.maximum(room(x) ** 2 - y**2, 1e-9))), axis=2)
    model.append(skin(np.minimum(bed, np.stack(np.broadcast_arrays(x + 1, y + 1, z), axis=2))[:, ::-1], SEAS[1], False))

    # The hull
    def side(u, w):
        half = 0.0070 * np.where(u < 0.42, 1 - 0.34 * ((0.42 - u) / 0.42) ** 2, 1 - (np.clip(u - 0.42, 0, 1) / 0.58) ** 2.5) * (0.66 + 0.40 * np.clip(w, 0, 1) ** 0.6 - 0.10 * np.clip(w - 0.7, 0, 1))
        rise = 0.0100 + 0.0056 * np.clip(1 - u / 0.27, 0, 1) ** 0.7 + 0.0024 * np.clip((u - 0.72) / 0.28, 0, 1) ** 1.2
        return -0.0500 + 0.0545 * u + 0.0052 * w * u**5 - 0.0030 * w * (1 - u) ** 6, half + 1e-5, level - 0.0024 + w * rise

    u = 1 - (1 - np.linspace(0, 1, 44)) ** 1.25
    rows = []
    for w in np.linspace(0, 1, 22):
        a, b, c = side(u, w)
        rows.append(np.vstack([np.column_stack([a, -b, c]), np.column_stack([a, b, c])[::-1]]))
    hull = skin(np.array(rows), DARK_HULL[0])
    w = np.repeat(np.linspace(0, 1, 22), 89)
    model += toned(hull, w, [DARK_HULL[0]] * 6 + [DARK_HULL[1]] + [DARK_HULL[0]] * 4 + [DARK_HULL[2]] * 4 + [DARK_HULL[1]] + [DARK_HULL[0]] * 2 + [GOLDS[1]] + [DARK_HULL[2]])
    a, b, c = side(u, 0.80)
    deck = np.vstack([np.column_stack([a, -b * 0.99, c]), np.column_stack([a, b * 0.99, c])[::-1]])
    model.append(Part((deck, _filled(deck[:, :2])), PLANKS))
    ports, frames, wood, gold = [], [], [], []
    for k in np.linspace(0.13, 0.84, 11):
        for s in (1, -1):
            a, b, c = (float(q) for q in side(np.array(k), 0.655))
            a1, b1, _ = (float(q) for q in side(np.array(k + 0.01), 0.655))
            yaw = math.atan2(s * (b1 - b), a1 - a)
            ports.append(moved(block((0.00072, 0.00030, 0.00062)), (a, s * b, c), yaw))
            frames.append(moved(block((0.00080, 0.00012, 0.00042), (0, s * 0.0004, 0.00105)), (a, s * b, c), yaw, 0, s * 0.5))
    a, b, c = side(u, 1.0)
    for s in (1, -1):
        wood.append(tube(np.column_stack([a, s * b, c + 0.0001]), 0.00042, 6))
        wood.append(tube(np.column_stack([*(np.array(side(u, 0.60))[:2] * [[1], [s]]), side(u, 0.60)[2]]), 0.00026, 5))
    stern = float(side(np.array(0.0), 0.9)[0])
    panes = [block((0.0003, 0.00062, 0.00085), (stern - 0.0002 + 0.0008 * j, y, level + 0.0050 + 0.0035 * j)) for j in (0, 1) for y in np.linspace(-0.0032, 0.0032, 5)]
    gold += [tube([(stern - 0.0004 + 0.0004 * j, -0.0044, level + 0.0036 + 0.0027 * j), (stern - 0.0004 + 0.0004 * j, 0.0044, level + 0.0036 + 0.0027 * j)], 0.00034, 6) for j in range(4)]
    model += [Part(join(*panes), paint("c99a45", rough=0.2, coat=1.0))]
    wood += [block((0.0032, 0.0021, 0.0011), (-0.0135, 0, level + 0.0068)), block((0.0020, 0.0016, 0.0009), (-0.0330, 0, level + 0.0068)), block((0.0048, 0.0036, 0.0008), (-0.0440, 0, level + 0.0098))]

    # Masts, yards and sails. The wind comes from behind
    lines, cloth, flags = [], [], [[], [], []]
    heights = {-0.0415: 0.0345, -0.0235: 0.0415, -0.0045: 0.0378}
    sails = {-0.0415: ((0.0205, 0.0272, 0.0066, 0.0050), (0.0278, 0.0322, 0.0047, 0.0034)), -0.0235: ((0.0122, 0.0212, 0.0104, 0.0090), (0.0218, 0.0302, 0.0088, 0.0066), (0.0308, 0.0362, 0.0062, 0.0045), (0.0367, 0.0400, 0.0042, 0.0030)), -0.0045: ((0.0118, 0.0196, 0.0096, 0.0083), (0.0202, 0.0278, 0.0081, 0.0060), (0.0284, 0.0334, 0.0056, 0.0040), (0.0339, 0.0366, 0.0038, 0.0027))}
    for at, tall in heights.items():
        rake = lambda z: at - 0.030 * z  # noqa: B023,E731
        wood.append(tube([(rake(z), 0, level + z) for z in (0.004, 0.4 * tall, 0.7 * tall, tall)], [0.00075, 0.00062, 0.00046, 0.00022], 8))
        for share in (0.52, 0.76):
            wood.append(moved(cylinder(0.0014 - 0.0006 * (share > 0.6), 0.00018, sides=12), (rake(share * tall), 0, level + share * tall)))
        for z0, z1, low, top_ in sails[at]:
            v, u_ = np.linspace(0, 1, 8)[:, None], np.linspace(-1, 1, 11)
            half = low + (top_ - low) * v - 0.0004 * np.sin(math.pi * v)
            belly = 0.27 * (z1 - z0) * np.sin(math.pi * (0.10 + 0.84 * v)) * (1 - 0.72 * u_**2) + 0.0002 * np.cos(14 * u_)
            q = np.stack(np.broadcast_arrays(0.0007 + belly, half * u_, z0 + (z1 - z0) * v + 0.0009 * (1 - v) * (1 - u_**2)), axis=2)
            braced = lambda mesh: moved(mesh, (rake(0.5 * (z0 + z1)), 0, level), 0.20)  # noqa: B023,E731
            cloth.append(braced(sheet(q[::-1], 0.00016)))
            for w_ in ((z1, top_), (z0, low)) if (z0, z1) == sails[at][0][:2] else ((z1, top_),):
                wood.append(braced(tube([(0.0002, y, w_[0] + 0.0002) for y in np.linspace(-1.10, 1.10, 5) * w_[1]], [0.00020, 0.00034, 0.00042, 0.00034, 0.00020], 6)))
            lines += [np.linspace(braced((np.array([(0.0006, s * low, z0)]), [[0, 0, 0]]))[0][0], (rake(0) - 0.0060, s * 0.0062, level + 0.0080), 6) for s in (1, -1)]
        foot, b = float((at + 0.0500) / 0.0545), 0.52 * tall
        half, rail = (float(q) for q in side(np.array(foot), 0.95)[1:])
        for s in (1, -1):  # shrouds, with the lines on which men climb
            ends = [np.array([at - 0.0002 - 0.0016 * k, s * half, rail]) for k in range(5)]
            tip = np.array([rake(b), s * 0.0007, level + b])
            lines += [np.linspace(e, tip, 6) for e in ends]
            lines += [np.linspace(ends[0] + (tip - ends[0]) * t, ends[-1] + (tip - ends[-1]) * t, 6) for t in np.linspace(0.08, 0.86, 9)]
        flag = np.linspace(0, 1, 9)
        for k in range(3):
            v = np.array([[(rake(tall) + 0.0050 * t, 0.0006 * math.sin(6 * t + at * 90), level + tall - 0.0002 - 0.0007 * (k + d) * (1 - 0.35 * t)) for t in flag] for d in (1, 0)])
            flags[k].append(sheet(v, 0.0001))
    # The bowsprit with its sails, a sail behind the last mast, a flag at the stern
    bow_ = np.array([(0.0020, 0, level + 0.0088), (0.0215, 0, level + 0.0162)])
    wood += [tube(bow_, [0.00065, 0.00025], 8), tube([(-0.0412, 0, level + 0.0135), (-0.0535, 0, level + 0.0165)], [0.0004, 0.0002], 6), tube([(-0.0418, 0, level + 0.0215), (-0.0500, 0, level + 0.0262)], [0.0003, 0.0002], 6), tube([(-0.0520, 0, level + 0.0120), (-0.0540, 0, level + 0.0205)], 0.00018, 6)]
    for t, z in ((0.95, 0.0345), (0.62, 0.0290), (0.30, 0.0240)):
        low_, high_, back = bow_[0] + (bow_[1] - bow_[0]) * t, np.array([-0.0056, 0, level + z]), np.array([-0.0030 + 0.0060 * t, 0.0022, level + 0.0105])
        s, r = np.linspace(0, 1, 7)[:, None, None], np.linspace(0, 1, 7)[None, :, None]
        q = low_ + (high_ - low_) * s * 0.90 + (back - low_) * r * (1 - s) * 0.86
        cloth.append(sheet(q + np.array([0, 0.0016, 0]) * np.sin(math.pi * r) * np.sin(math.pi * (0.1 + 0.8 * s)), 0.00016))
        lines.append(np.linspace(bow_[0] + (bow_[1] - bow_[0]) * t, high_, 6))
    s, r = np.linspace(0, 1, 7)[:, None, None], np.linspace(0, 1, 7)[None, :, None]
    corners = [np.array(q) for q in ((-0.0418, 0, level + 0.0142), (-0.0528, 0, level + 0.0170), (-0.0420, 0, level + 0.0212), (-0.0496, 0, level + 0.0255))]
    cloth.append(sheet((1 - s) * ((1 - r) * corners[0] + r * corners[1]) + s * ((1 - r) * corners[2] + r * corners[3]) + np.array([0, 0.0016, 0]) * np.sin(math.pi * r) * np.sin(math.pi * s), 0.00016))
    for k in range(3):
        v = np.array([[(-0.0538 - 0.0004 * t + 0.0072 * t, 0.0010 * math.sin(5 * t), level + 0.0203 - 0.0013 * (k + d) - 0.0015 * t) for t in np.linspace(0, 1, 9)] for d in (1, 0)])
        flags[k].append(sheet(v, 0.0001))
    lines += [np.linspace(p, q, 6) for p, q in (((-0.0427, 0, level + 0.0330), (-0.0243, 0, level + 0.0215)), ((-0.0248, 0, level + 0.0400), (-0.0052, 0, level + 0.0290)), ((-0.0244, 0, level + 0.0310), (-0.0052, 0, level + 0.0205)), ((-0.0427, 0, level + 0.0335), (-0.0525, 0, level + 0.0130)))]
    model += [Part(join(*cloth), CANVAS), Part(join(*wood), SPARS), Part(join(*gold), GOLDS[1]), Part(join(*ports), BLACK), Part(join(*frames), DARK_HULL[1]), Part(strands(lines, 0.00013, sides=4), paint("2e241a", rough=0.9))]
    model += [Part(join(*some), paint(c, rough=0.85)) for some, c in zip(flags, ("8a2a22", "cfc6b0", "2c3f63"))]

    # Its cork, cord around its neck, and the stand
    stopper = line([(0.0, 0.0990), (0.0090, 0.0992), (0.0095, 0.1100), (0.0102, 0.1130), (0.0111, 0.1190), (0.0114, 0.1238), (0.0108, 0.1248), (0.0, 0.1250)], 0.0020, 0.0006)
    model.append(Part(tuple(lay(spun(stopper, CORK, 40, lambda a, r, z: 0.00035 * fine.humps(polar(r, a, z).reshape(-1, 3), 0.0030, 3).reshape(np.broadcast_shapes(np.shape(a), np.shape(r)))).mesh)), CORK))
    for k in range(4):
        wound = rope(0.0133 + 0.0004 * math.sin(2.0 * k), 0.0010, 17, CORD, 0.0895 + 0.0021 * k)
        model.append(Part(lay(wound.mesh), wound.colour))
    knot = curve([(0.0925, 0.0128, h - 0.0060), (0.0945, 0.0150, h - 0.0020), (0.0925, 0.0158, h + 0.0030), (0.0905, 0.0150, h - 0.0010), (0.0930, 0.0150, h - 0.0080), (0.0920, 0.0140, h - 0.0190), (0.0930, 0.0150, h - 0.0270)], 40)
    model.append(limb(knot, np.interp(np.linspace(0, 1, 40), (0, 0.9, 0.96, 1), (0.0009, 0.0009, 0.0018, 0.0022)), np.interp(np.linspace(0, 1, 40), (0, 0.9, 0.96, 1), (0.0009, 0.0009, 0.0018, 0.0022)), CORD, 10))
    base = [(0.0555, 0.0302, 0.0), (0.0565, 0.0312, 0.0010), (0.0565, 0.0312, 0.0032), (0.0555, 0.0302, 0.0042), (0.0545, 0.0292, 0.0044), (0.0530, 0.0277, 0.0056), (0.0510, 0.0257, 0.0060)]
    stand = [swept([np.column_stack([_round_rectangle(x, y, 0.0030, 4) + (-0.0170, 0), np.full(20, z)]) for x, y, z in base])]
    t = np.linspace(-0.98, 0.98, 25)
    cut = np.column_stack([0.0344 * np.sin(t[::-1]), h - 0.0344 * np.cos(t[::-1])])
    outline = np.vstack([[(-0.0240, 0.0050), (0.0240, 0.0050)], [(0.0225, 0.0085), (0.0232, 0.0130), (0.0275, 0.0190), (0.0300, 0.0260), (0.0302, 0.0325)], cut, [(-0.0302, 0.0325), (-0.0300, 0.0260), (-0.0275, 0.0190), (-0.0232, 0.0130), (-0.0225, 0.0085)]])
    for x in (-0.0620, 0.0280):
        rings = [np.column_stack([outline[:, 0] * k, np.full(len(outline), d), 0.0180 + (outline[:, 1] - 0.0180) * k]) for d, k in ((-0.0050, 0.955), (-0.0042, 0.99), (-0.0030, 1.0), (0.0030, 1.0), (0.0042, 0.99), (0.0050, 0.955))]
        stand.append(moved(_board(rings), (x, 0, 0), ACROSS))
        model.append(Part(moved(block((0.0052, 0.0110, 0.0004)), (x, 0, h - 0.0349)), real("velour_velvet", "2c4030", rough=0.95, wide=0.10)))
    stand.append(block((0.0420, 0.0036, 0.0050), (-0.0170, 0, 0.0110)))
    model.append(Part(join(*stand), STAND))
    face = lambda mesh, s=1: moved(moved(mesh, roll=ACROSS), (-0.0170, s * 0.0038, 0.0112), math.pi if s > 0 else 0.0)  # noqa: E731
    for s in (1, -1):
        model.append(Part(face(block((0.0175, 0.0038, 0.0004)), s), BRASSES[1]))
        model.append(Part(face((letters("VICTORIA", 0.0040, (0, -0.0020))[0] + (0, 0, 0.00046), letters("VICTORIA", 0.0040)[1]), s), INK))
        model.append(Part(join(*(face(moved(screw(0.0008, 0.0004, 10), (x, 0, 0.0004)), s) for x in (-0.0158, 0.0158))), BRASSES[3]))
    return model


LEATHERS = shades("Leather037", "35281f", "7d5a40", 6, (0.45, 0.75), wide=0.14, bump=1.1)  # dyed dark, and rubbed through along its edges
BELLOWS = shades("Leather037", "561914", "783125", 6, (0.50, 0.74), wide=0.14)
REDWOOD = real("dark_wood", "4b291c", rough=0.28, wide=0.45, bump=0.4, coat=0.6)
MATT_GLASS = shades("Plastic010", "8d9893", "4a5451", 9, (0.34, 0.34), wide=0.3, bump=0.3, coat=0.4)
JAPANNED, MOULDED = paint("131211", rough=0.32, coat=0.4), real("Plastic018A", "2a140e", rough=0.24, wide=0.2, coat=0.6)  # lacquer on metal, and bakelite
PALE_THREAD = real("rough_linen", "a08a62", rough=0.95, wide=0.05, bump=1.5)


def old_camera() -> Model:
    """A box covered with leather and bound with brass. From its front a lens in brass comes out on red bellows, over a bed of mahogany."""
    case = boxed((0.0620, 0.0480, 0.0600), 0.0036, LEATHERS[0], (0, 0, 0.0640))
    p = case.mesh[0]
    rubbed = np.clip((1 - np.abs(case.mesh.normals).max(axis=1)) / 0.29, 0, 1.4)
    model = toned(case, 0.06 + 0.62 * rubbed * (0.62 + 0.5 * fine.humps(p, 0.014, 3)) + 0.45 * np.clip(fine.humps(p, 0.012, 5) - 0.75, 0, 1), LEATHERS)
    for z in (0.0060, 0.1180):
        band = rim([(0.0006, z), (0.0, z + 0.0005), (0.0, z + 0.0035), (0.0006, z + 0.0040), (0.0016, z + 0.0040)], 0.0628, 0.0488, 0.0044, BRASSES[0])
        model += toned(band, 0.22 + 0.24 * fine.humps(band.mesh[0], 0.018, 7) + 0.10 * fine.humps(band.mesh[0], 0.004, 8), BRASSES)
    ends = [((x, s * 0.0488, z), (0, s, 0)) for s in (1, -1) for x in (-0.0550, -0.0275, 0.0275, 0.0550) for z in (0.0080, 0.1200)] + [((s * 0.0628, y, z), (s, 0, 0)) for s in (1, -1) for y in (-0.0400, 0.0, 0.0400) for z in (0.0080, 0.1200)]
    model.append(Part(many(screw(0.0013, 0.0006, 12), *(np.array(q, dtype=float) for q in zip(*ends)), np.arange(len(ends)) * 1.7), BRASSES[2]))
    model.append(Part(many(fine.lathe([(0.0, 0.0), (0.0046, 0.0), (0.0055, 0.0008), (0.0055, 0.0045)], 24), [(x, y, 0.0) for x in (-0.050, 0.050) for y in (-0.037, 0.037)]), JAPANNED))

    # Its front, as it lies on its back: x to the right and y up, seen from there, and z out of it
    front = [rim([(0, -0.0005), (0, 0.0022), (0.0010, 0.0032), (0.0098, 0.0032), (0.0108, 0.0022), (0.0108, -0.0005)], 0.0500, 0.0480, 0.0030, REDWOOD), Part(block((0.0400, 0.0385, 0.0006)), BLACK)]
    count, strips, tone = 22, [], []
    for k in range(count):  # one side of a fold after the other
        ends = []
        for j in (k, k + 1):
            t = j / count
            size, cut = 0.0362 - 0.0112 * t - (0.0046 if j % 2 else 0.0), 0.0072 if j % 2 else 0.0022
            a = _round_rectangle(size, size, cut, 1).reshape(4, 2, 2)
            edge = np.vstack([q for i in range(4) for q in (np.linspace(*a[i], 4)[:-1], np.linspace(a[i][1], a[(i + 1) % 4][0], 12)[:-1])])
            ends.append(np.column_stack([edge[:, 0], edge[:, 1] - 0.0012 * math.sin(math.pi * t) + 0.0002 * np.sin(900 * edge[:, 0] + 2.1 * j), np.full(len(edge), 0.0015 + 0.0410 * t)]))
        strips.append(skin(np.array([ends[0], 0.5 * (ends[0] + ends[1]), ends[1]]), BELLOWS[0]).mesh)
        tone += [np.full(len(ends[0]) + 1, value) for value in ((0.05, 0.12, 0.62) if k % 2 else (0.62, 0.12, 0.05))]
    pleats = Part(join(*strips), BELLOWS[0])
    front += toned(pleats, np.concatenate(tone) * (0.80 + 0.50 * fine.humps(pleats.mesh[0], 0.009, 4)), BELLOWS)
    front += [boxed((0.0268, 0.0276, 0.0022), 0.0008, REDWOOD, (0, 0, 0.0440)), rim([(0, 0.0459), (0, 0.0466), (0.0014, 0.0466), (0.0014, 0.0459)], 0.0262, 0.0270, 0.0020, BRASSES[1])]
    front.append(Part(many(screw(0.0011, 0.0005, 12), [(x, y, 0.0461) for x in (-0.0226, 0.0226) for y in (-0.0234, 0.0234)], turn=np.arange(4) * 0.8), BRASSES[2]))
    nut = spun(line([(0.0, 0.0), (0.0044, 0.0), (0.0047, 0.0006), (0.0047, 0.0022), (0.0040, 0.0030), (0.0024, 0.0032), (0.0, 0.0030)], 0.0008, 0.0003), BRASSES[1], 28, lambda a, r, z: 0.00022 * lobes(a, 14) * (r > 0.0042))
    for s in (1, -1):
        front += [boxed((0.0018, 0.0300, 0.0028), 0.0006, BRASSES[1], (s * 0.0289, -0.0200, 0.0440)), *placed([nut], (s * 0.0306, 0.0010, 0.0440), lean=s * ACROSS)]
    barrel = line([(0.0, 0.0462), (0.0234, 0.0462), (0.0238, 0.0469), (0.0238, 0.0482), (0.0230, 0.0490), (0.0204, 0.0491), (0.0197, 0.0499), (0.0197, 0.0538), (0.0203, 0.0543), (0.0203, 0.0553), (0.0191, 0.0559), (0.0186, 0.0567), (0.0186, 0.0601), (0.0192, 0.0607), (0.0203, 0.0610), (0.0203, 0.0652), (0.0194, 0.0656), (0.0190, 0.0665), (0.0193, 0.0690), (0.0203, 0.0708), (0.0206, 0.0716), (0.0203, 0.0722), (0.0196, 0.0721)], 0.0018, 0.0004)
    front += dull(spun(barrel, BRASSES[0], 96), BRASSES, 0.0, 0.42, 5, 3)
    front += [Part(milled(0.0203, 0.0631, 88, 0.0036), BRASSES[1]), Part(many(screw(0.0013, 0.0006, 12), polar(0.0216, np.arange(6) * math.tau / 6 + 0.3, 0.0490), turn=np.arange(6) * 1.3), BRASSES[2])]
    b = np.arange(41) * math.tau / 60 + 1.0
    front.append(Part(join(*(many(block((0.00014, long, 0.00005)), polar(0.0198, b[k::4] if k else b[::4], 0.0519 - 0.0006 * (k == 0)), polar(1.0, b[k::4] if k else b[::4], 0.0)) for k, long in enumerate((0.0014, 0.0008, 0.0008, 0.0008)))), INK))
    slope = lambda r: 0.0690 + 0.55 * (r - 0.0150)  # noqa: E731  of the black ring around the glass
    front.append(spun([(0.0198, 0.0718), (0.0193, slope(0.0193)), (0.0172, slope(0.0172)), (0.0150, slope(0.0150)), (0.0148, 0.0640), (0.0100, 0.0642), (0.0052, 0.0644), (0.0050, 0.0620), (0.0, 0.0618)], JAPANNED, 72))
    t = np.linspace(0, 1, 10)
    front.append(Part(ribbons([polar(0.0052 + 0.0092 * t, k * math.tau / 10 + 1.1 * t**0.7, 0.0)[:, :2] for k in range(10)], 0.0003, lambda x, y: 0 * x + 0.0645), paint("6a6864", rough=0.35, metal=0.8)))  # the blades that make its opening smaller
    v, f = letters("RAPID APLANAT   LONDON   NO 2055", 0.0024)
    front.append(Part((polar(0.0161 + v[:, 1], ACROSS - v[:, 0] / 0.0172, slope(0.0161 + v[:, 1]) + 0.00016), f), paint("d2c6a6", rough=0.6)))
    r = np.linspace(0.0149, 0.0, 12)
    front.append(Part(fine.lathe([(0.0, 0.0668), (0.0149, 0.0676), *zip(r, 0.0688 + 0.0024 * (1 - (r / 0.0149) ** 2))], 64), paint("e4e0f4", rough=0.01, clear=0.94)))
    model += facing(front, (0, 0.0480, 0.0660))

    # The bed on which it slides to and fro, with rails, a rack and a wheel to turn
    model += [boxed((0.0195, 0.0345, 0.0030), 0.0010, REDWOOD, (0, 0.0815, 0.0115)), Part(join(*(block((0.0016, 0.0338, 0.0009), (s * 0.0142, 0.0815, 0.0153)) for s in (1, -1)), block((0.0020, 0.0330, 0.0004), (0.0070, 0.0815, 0.0147))), BRASSES[1])]
    model.append(Part(join(*(block((0.0018, 0.00042, 0.0005), (0.0070, y, 0.0153)) for y in np.arange(0.0500, 0.1135, 0.0016))), BRASSES[2]))
    model.append(Part(join(block((0.0306, 0.0052, 0.0011), (0, 0.0920, 0.0173)), tube([(-0.0190, 0.0496, 0.0132), (0.0190, 0.0496, 0.0132)], 0.0017, 14)), BRASSES[1]))
    wheel = spun(line([(0.0, -0.0010), (0.0022, -0.0010), (0.0022, 0.0012), (0.0052, 0.0014), (0.0056, 0.0020), (0.0056, 0.0044), (0.0050, 0.0050), (0.0034, 0.0051), (0.0030, 0.0046), (0.0, 0.0046)], 0.0010, 0.0003), BRASSES[0], 72, lambda a, r, z: 0.00025 * lobes(a, 36) * (r > 0.0050))
    for s in (1, -1):
        model += dull(placed([wheel], (s * 0.0198, 0.1030, 0.0115), lean=s * ACROSS)[0], BRASSES, 0.0, 0.5, 9, 2)
        a, b = np.array([s * 0.0212, 0.0935, 0.0118]), np.array([s * 0.0212, 0.0506, 0.0285])
        model.append(Part(moved(block((0.0006, float(np.linalg.norm(a - b)) / 2 + 0.0018, 0.0019)), (a + b) / 2, roll=math.atan2(*(b - a)[[2, 1]])), BRASSES[1]))
        model.append(Part(many(dome(0.0016, 0.0009, 12), [a + (s * 0.0006, 0, 0), b + (s * 0.0006, 0, 0)], (s, 0, 0)), BRASSES[2]))

    # Its back, where one looks at the picture on ground glass
    back = [rim([(0, -0.0005), (0, 0.0020), (0.0010, 0.0030), (0.0088, 0.0030), (0.0096, 0.0022), (0.0096, -0.0005)], 0.0540, 0.0480, 0.0025, REDWOOD)]
    x, y = np.linspace(-0.0448, 0.0448, 46)[None], np.linspace(-0.0388, 0.0388, 40)[:, None]
    pane = skin(np.stack(np.broadcast_arrays(x, y, 0.0011), axis=2), MATT_GLASS[0], False)
    p = pane.mesh[0]
    back += toned(pane, 0.05 + 0.85 * np.hypot(p[:, 0] / 0.052, p[:, 1] / 0.046) ** 2 + 0.10 * fine.humps(p, 0.030, 2), MATT_GLASS)
    ruled = [[(x, -0.0384), (x, 0.0384)] for x in np.linspace(-0.030, 0.030, 5)] + [[(-0.0444, y), (0.0444, y)] for y in np.linspace(-0.0225, 0.0225, 4)]
    back.append(Part(ribbons(ruled, 0.00026, lambda x, y: 0 * x + 0.00118), paint("2c302f", rough=0.7)))
    back += [Part(join(*(m for s in (1, -1) for m in (tube([(s * 0.0300 - 0.0070, -0.0480, 0.0030), (s * 0.0300 + 0.0070, -0.0480, 0.0030)], 0.0017, 14), block((0.0070, 0.0033, 0.0004), (s * 0.0300, -0.0440, 0.0033)))), block((0.0052, 0.0040, 0.0006), (0, 0.0440, 0.0035)), moved(dome(0.0026, 0.0022, 20), (0, 0.0440, 0.0040))), BRASSES[1])]
    back.append(Part(many(screw(0.0009, 0.0004, 10), [(s * 0.0300 + x, -0.0436, 0.0036) for s in (1, -1) for x in (-0.0046, 0.0046)] + [(x, 0.0440, 0.0040) for x in (-0.0040, 0.0040)], turn=np.arange(6) * 1.1), BRASSES[3]))
    model += facing(back, (0, -0.0480, 0.0660), math.pi)

    # On its top a plate, a level and a finder, on its sides a key and the bush for a stand
    v, f = letters("PATENT  NO 2055", 0.0034, (0, 0.0283))
    model += [boxed((0.0205, 0.0040, 0.0005), 0.0003, BRASSES[0], (0, 0.0300, 0.1243)), Part((v + (0, 0, 0.12486), f), INK), Part(many(screw(0.0009, 0.0004, 10), [(x, 0.0300, 0.1247) for x in (-0.0190, 0.0190)]), BRASSES[3])]
    at = (-0.0390, 0.0290, 0.1238)
    level = [spun(line([(0.0080, 0.0), (0.0082, 0.0006), (0.0079, 0.0026), (0.0068, 0.0033), (0.0059, 0.0032), (0.0057, 0.0022)], 0.0008, 0.0003), BRASSES[0], 48), Part(moved(dome(0.0058, 0.0007, 40), (0, 0, 0.0023)), paint("6f8a2e", rough=0.03, coat=1.0))]
    ring_ = np.vstack([circle(0.0024, 24), circle(0.0024, 24)[:1]])[None, :, :2]
    level += [Part(ribbons(ring_, 0.0003, lambda x, y: 0 * x + 0.00302), INK), Part(moved(dome(0.0017, 0.00015, 24), (0.0005, 0.0004, 0.00300)), paint("cfdc9a", rough=0.03, coat=1.0))]
    model += placed(level, at)
    finder = [boxed((0.0080, 0.0090, 0.0036), 0.0010, JAPANNED, (0, 0, 0.0036)), spun([(0.0066, 0.0070), (0.0067, 0.0078), (0.0058, 0.0079), (0.0056, 0.0072)], BRASSES[1], 36), Part(moved(dome(0.0057, 0.0010, 30), (0, 0, 0.0070)), paint("39424a", rough=0.02, coat=1.0))]
    finder += facing([spun([(0.0034, 0.0), (0.0034, 0.0010), (0.0027, 0.0011), (0.0025, 0.0003)], BRASSES[1], 28), Part(dome(0.0026, 0.0007, 24), paint("20262c", rough=0.02, coat=1.0))], (0, 0.0090, 0.0038))
    model += placed(finder, (0.0400, 0.0290, 0.1238))
    key = [*dull(spun(line([(0.0098, -0.0003), (0.0100, 0.0006), (0.0090, 0.0013), (0.0046, 0.0016), (0.0038, 0.0024), (0.0036, 0.0036), (0.0, 0.0038)], 0.0010, 0.0003), BRASSES[0], 48), BRASSES, 0.0, 0.4, 2, 2)]
    wings = np.array([(x, 0.0026 + 0.0014 * math.sin(math.pi * min(abs(x) / 0.0088, 1))) for x in np.linspace(-0.0088, 0.0088, 23)])
    outline = np.vstack([wings * (1, -1), wings[::-1]])
    key += placed([Part(swept([np.column_stack([outline * k, np.full(len(outline), z)]) for z, k in ((0.0034, 0.95), (0.0037, 1.0), (0.0050, 1.0), (0.0053, 0.95))]), BRASSES[1])], yaw=0.7)
    model += facing(key, (0.0620, 0.0080, 0.0700), -ACROSS)
    bush = [spun(line([(0.0086, -0.0003), (0.0088, 0.0006), (0.0078, 0.0012), (0.0054, 0.0012), (0.0050, 0.0002)], 0.0008, 0.0003), BRASSES[1], 40), Part(moved(cylinder(0.0050, 0.0002, sides=24), (0, 0, 0.0002)), BLACK), Part(many(screw(0.0010, 0.0004, 10), polar(0.0068, np.arange(3) * math.tau / 3 + 0.4, 0.0011)), BRASSES[3])]
    model += facing(bush, (-0.0620, 0.0, 0.0640), ACROSS)
    return model + carried(0.0400, 0.1240, 0.1580, LEATHERS[1]._replace(bump=0.8), PALE_THREAD)


WALNUT = shades("dark_wood", "4c2f1d", "80593a", 9, (0.26, 0.40), wide=0.45, bump=0.5, coat=0.7)
PANEL = real("dark_wood", "341f13", rough=0.20, wide=0.60, bump=0.4, coat=0.9)
TURNED = real("rosewood_veneer1", "57341f", rough=0.28, wide=0.40, coat=0.6)
SPEAKER = real("hessian_230", "8f7040", rough=0.90, wide=0.085)
CORD_BROWN = real("Rope001", "5a4433", rough=0.95, wide=0.05)


def radio() -> Model:
    """A radio in a case of walnut with a lit dial, woven cloth behind bars of brass, and its cable tied up behind."""
    # Its front, as it lies on its back: x to the right and y up, seen from there, and z out of it
    section = line([(0.0090, -0.0895), (0.0014, -0.0895), (0.0, -0.0880), (0.0, -0.0026), (0.0012, -0.0004), (0.0028, 0.0002), (0.0044, -0.0006), (0.0050, -0.0024), (0.0050, -0.0060)], 0.0090, 0.0010)
    case = rim(section, 0.1250, 0.0800, 0.0185, WALNUT[0], step=0.007)
    p = case.mesh[0]
    lip = np.exp(-(((p[:, 2] + 0.0004) / 0.0022) ** 2)) + 0.8 * np.exp(-(((p[:, 2] + 0.0888) / 0.0016) ** 2))
    front = toned(case, 0.14 + 0.14 * fine.humps(p, 0.050, 2) + 0.55 * lip * (0.50 + 0.5 * fine.humps(p, 0.012, 4)), WALNUT)
    front.append(Part(swept([np.column_stack([_round_rectangle(0.1202, 0.0752, 0.0136, 5), np.full(24, z)]) for z in (-0.0070, -0.0046)]), PANEL))
    inlay = [rim([(d, -0.0047), (d, -0.00445), (d + w, -0.00445), (d + w, -0.0047)], 0.1160, 0.0710, 0.0100, real("white_maple_veneer", "b8965c", rough=0.25, coat=0.8)) for d, w in ((0.0, 0.0012), (0.0022, 0.0004))]
    front += inlay
    # Cloth over the loudspeaker, in a frame
    x, y, at = 0.0570, 0.0500, np.array([-0.0485, 0.0080, 0.0])
    u, v = np.linspace(-1, 1, 41)[None], np.linspace(-1, 1, 35)[:, None]
    cloth = skin(np.stack(np.broadcast_arrays(x * u, y * v, -0.0043 + 0.0011 * (1 - u**2) * (1 - v**2)), axis=2), SPEAKER, False)
    bar = limb(np.linspace((-0.0572, 0, 0.0010), (0.0572, 0, 0.0010), 26), 0.0021, 0.0017, BRASSES[0], 14).mesh
    metal = [rim(line([(0, -0.0050), (0, -0.0014), (0.0010, -0.0002), (0.0024, -0.0002), (0.0034, -0.0012), (0.0034, -0.0044)], 0.0020, 0.0005), 0.0600, 0.0530, 0.0090, BRASSES[0]).mesh, *(moved(bar, (0, h, 0)) for h in np.arange(-3, 4) * 0.0140)]
    metal = Part(join(*metal), BRASSES[0])
    front += placed([cloth, *toned(metal, 0.18 + 0.22 * fine.humps(metal.mesh[0], 0.015, 3), BRASSES)], at)
    # The dial: printed paper, lit from behind, a needle and glass over it, in a ring of brass
    high = lambda x, y: 0 * x - 0.00275  # noqa: E731
    dial = dull(spun(line([(0.0352, -0.0050), (0.0352, -0.0010), (0.0346, 0.0010), (0.0332, 0.0021), (0.0317, 0.0019), (0.0307, 0.0006), (0.0304, -0.0032)], 0.0011, 0.0006), BRASSES[0], 96), BRASSES, 0.0, 0.42, 8, 3)
    dial.append(Part(fine.lathe([(0.0306, -0.0060), (0.0306, -0.0030), (0.0, -0.0030)], 64), real("Paper001", "d8bd80", rough=0.7, glow=0.28)))
    angle = lambda t: np.radians(212 - 244 * np.asarray(t))  # noqa: E731
    arcs = [polar(r, angle(np.linspace(0, 1, 70)), 0.0)[:, :2] for r in (0.0286, 0.0212, 0.0106)]
    ticks = [polar(np.array([0.0286, 0.0286 - long]), angle(t), 0.0)[:, :2] for k, t in enumerate(np.linspace(0, 1, 61)) for long in [0.0032 if k % 10 == 0 else 0.0023 if k % 5 == 0 else 0.0013]]
    marks = [ribbons(arcs, 0.00030, high), ribbons(ticks, 0.00028, high)]
    marks += [numbers(n, 0.0033, 0.0236 * np.array([math.cos(angle(t)), math.sin(angle(t))]), high, 0.15) for t, n in ((0.03, "40"), (0.21, "47"), (0.40, "70"), (0.60, "100"), (0.79, "140"), (0.97, "170"))]
    for t, name in zip(np.linspace(0.06, 0.88, 8), ("OSLO", "ROMA", "WIEN", "PARIS", "MILANO", "LONDON", "BERN", "TUNIS")):
        a = float(angle(t))
        marks.append(moved(letters(name, 0.0019, (0, -0.00095)), (0.0160 * math.cos(a), 0.0160 * math.sin(a), -0.00275), a if math.cos(a) > 0 else a + math.pi))
    marks.append(moved(letters("SUPER", 0.0034), (0, -0.0190, -0.00275)))
    dial.append(Part(join(*marks), INK))
    way = np.array([math.cos(angle(0.66)), math.sin(angle(0.66))])
    dial += [Part(ribbons([[-0.0065 * way, 0.0277 * way]], np.array([[0.0015, 0.0004]]), lambda x, y: 0 * x - 0.0013), paint("8e1a14", rough=0.4)), Part(moved(dome(0.0030, 0.0013, 28), (0, 0, -0.0016)), BRASSES[1])]
    r = np.linspace(0.0304, 0.0, 14)
    glass = np.array([*zip(r[::-1], -0.0008 + 0.0046 * (1 - (r[::-1] / 0.0304) ** 2)), *zip(r, 0.0002 + 0.0046 * (1 - (r / 0.0304) ** 2))])
    dial.append(Part(fine.lathe(glass, 72), CLEAR))
    front += placed(dial, (0.0660, 0.0240, 0))
    # Two knobs, and what they are for
    knob = line([(0.0, -0.0048), (0.0126, -0.0048), (0.0128, -0.0030), (0.0120, -0.0020), (0.0110, -0.0016), (0.0107, 0.0004), (0.0102, 0.0084), (0.0092, 0.0104), (0.0074, 0.0110), (0.0064, 0.0106), (0.0, 0.0106)], 0.0010, 0.0007)
    for x, turn, word in ((0.0440, 0.4, "VOLUME"), (0.0880, -0.9, "TUNING")):
        some = [spun(knob, MOULDED, 126, lambda a, r, z: -0.0009 * (1 - lobes(a, 18)) ** 2 * np.interp(z, (-0.0014, 0.0002, 0.0080, 0.0100), (0, 1, 1, 0)) * (r > 0.0088)), spun(line([(0.0056, 0.0102), (0.0056, 0.0109), (0.0051, 0.0112), (0.0045, 0.0110), (0.0040, 0.0107), (0.0034, 0.0109), (0.0024, 0.0114), (0.0, 0.0117)], 0.0006, 0.0002), BRASSES[0], 40)]
        some.append(Part(ribbons([[(0, 0.0064), (0, 0.0074), (0, 0.0086)]], 0.0009, lambda x, y: np.interp(y, (0.0064, 0.0074, 0.0092), (0.01075, 0.01115, 0.01055))), paint("d8ccae", rough=0.5)))
        front += placed(some, (x, -0.0400, 0), turn)
        front.append(Part(moved(letters(word, 0.0028), (x, -0.0605, -0.0045)), GOLD_LEAF))
    front.append(Part(moved(letters("ARIETTA", 0.0074), (-0.0485, -0.0600, -0.0044)), BRASSES[0]))
    model = facing(front, (0, -0.0450, 0.0820), math.pi)

    # Its back of pressed board with holes for the warm air, screws, a label, and the cable with its plug
    back = [Part(swept([np.column_stack([_round_rectangle(0.1180, 0.0730, 0.0120, 5), np.full(24, z)]) for z in (-0.0030, -0.0002)]), real("linoleum_brown", "4b3322", rough=0.72, wide=0.50))]
    holes = [(q, h, -0.00015) for h in (0.0300, 0.0380, 0.0460, 0.0540) for q in np.arange(-8, 9) * 0.0100 + 0.005 * (round(h * 1000) // 8 % 2)]
    back.append(Part(join(many(cylinder(0.0021, 0.0001, sides=16), holes), *(rounded_block((0.0022, 0.0095, 0.0001), 0.0021, (q, -0.0060, -0.00015)) for q in np.arange(-4, 5) * 0.0100 + 0.045)), BLACK))
    back.append(Part(many(screw(0.0026, 0.0014, 16), [(x, y, -0.0001) for x in (-0.1080, 0.0, 0.1080) for y in (-0.0640, 0.0640)] + [(s * 0.1100, 0.0, -0.0001) for s in (1, -1)], turn=np.arange(8) * 1.3), BRASSES[3]))
    back.append(Part(block((0.0260, 0.0145, 0.0001), (-0.0620, -0.0040, 0.0)), OLD_PAPER[0]))
    words = [(letters(w, h), (x, y, 0.0002)) for w, h, x, y in (("ARIETTA SUPER", 0.0038, -0.0620, 0.0040), ("220 VOLT  50 WATT", 0.0026, -0.0620, -0.0020), ("NO 2055", 0.0026, -0.0620, -0.0135))]
    back.append(Part(join(*(moved(m, at) for m, at in words), ribbons([[(-0.0840, y), (-0.0400, y)] for y in (0.0020, -0.0040, -0.0080)], 0.0002, lambda x, y: 0 * x + 0.0002)), INK))
    a = np.linspace(-0.6, 3.2 * math.tau, 150)
    size = 1 + 0.035 * np.sin(0.83 * a) - 0.012 * a / math.tau
    loops = np.column_stack([0.0280 * size * np.cos(a) + 0.0010 * np.sin(2.3 * a), 0.0125 * size * np.sin(a) + 0.0016 * np.sin(1.7 * a + 1), 0.0030 + 0.0013 * np.sin(1.31 * a + 0.4)]) + (0.0330, -0.0470, 0)
    cable = curve(np.vstack([[(0.0900, -0.0560, -0.0040), (0.0890, -0.0560, 0.0020), (0.0800, -0.0590, 0.0036)], loops[6:], loops[-1:] + [(0.0060, 0.0060, 0.0005), (0.0180, 0.0095, -0.0004)]])[::2], 220)
    back.append(limb(cable, 0.0018, 0.0018, CORD_BROWN, 9, (0.1, 0.2, 1.0)))
    back += [limb([(0.0060, -0.0585 + 0.0230 * t, 0.0022 + 0.0042 * math.sin(math.pi * t)) for t in np.linspace(-0.05, 1.05, 12)], 0.0009, 0.0024, CORD_BROWN, 10, (1.0, 0, 0)), *placed([spun([(0.0045, -0.0004), (0.0046, 0.0010), (0.0034, 0.0016), (0.0022, 0.0012)], MOULDED, 24)], (0.0900, -0.0560, 0))]
    end, way = cable[-1], cable[-1] - cable[-6]
    way = way * (1, 1, 0) / np.linalg.norm(way[:2])
    plug = [end + way * d for d in np.linspace(-0.002, 0.020, 12)]
    back.append(limb(plug, np.interp(np.arange(12), (0, 1, 4, 5, 11), (0.0022, 0.0028, 0.0034, 0.0040, 0.0038)), np.interp(np.arange(12), (0, 1, 4, 5, 11), (0.0024, 0.0040, 0.0058, 0.0072, 0.0070)), MOULDED, 24, np.cross((0, 0, 1.0), way)))
    side = np.cross((0, 0, 1.0), way)
    back.append(Part(join(*(tube([plug[-1] + s * 0.0040 * side - 0.001 * way, plug[-1] + s * 0.0040 * side + 0.0090 * way], 0.0011, 12) for s in (1, -1))), BRASSES[1]))
    model += facing(back, (0, 0.0450, 0.0820))
    model.append(Part(many(fine.lathe([(0.0, 0.0), (0.0068, 0.0), (0.0080, 0.0010), (0.0076, 0.0042)], 28), [(x, y, 0.0) for x in (-0.100, 0.100) for y in (-0.030, 0.030)]), JAPANNED))
    return model + carried(0.0620, 0.1620, 0.2020, TURNED)


BISQUE = shades("Plastic018A", "bfae91", "6b573d", 14, (0.38, 0.62), wide=0.2, bump=0.5, coat=0.25)  # painted china, on which many hands have been
BLUSH = shades("Plastic018A", "bba88b", "a25745", 12, (0.38, 0.45), wide=0.2, bump=0.5, coat=0.25)
SUITS = [shades("Fabric028", *c, 9, (0.62, 0.86), metal=0.0, wide=0.10, bump=1.2) for c in (("95794a", "433420"), ("394f69", "18222f"))]
FELTS = [real("velour_velvet", c, rough=0.95, metal=0.0, wide=0.12) for c in ("1e2f43", "876a35")]
WOOLS = [real("Rope001", c, rough=0.97, bump=0.9) for c in ("7a351b", "8f4a28", "5e2814")]
BOOTS = [shades("Leather037", *c, 7, (0.34, 0.62), wide=0.12, coat=0.35) for c in (("551813", "8a5140"), ("1e1512", "6b4f3c"))]
MAKE_UP = [real("Plastic018A", c, rough=0.30, wide=0.2, bump=0.5, coat=0.35) for c in ("74190f", "1a2130")]


def clown() -> Model:
    """An old doll: a painted head of china with wool on both sides, a ruff, a suit of faded satin in two colours with spots of felt, gloves and big shoes."""
    rng, model = np.random.default_rng(41), []

    def mirrored(p):
        q = p.copy()
        q[:, 1] = np.abs(q[:, 1])
        return q

    def onto(points, far, times=6):
        """Places on a sculpture near these, all in millimetres, and which way it faces there."""
        v = np.asarray(points, dtype=np.float32)
        for _ in range(times):
            v, out = _onto(v, far, 6.0)
        return v.astype(float), out.astype(float)

    def facing_places(y, z):
        """Where one touches the head first, coming from its front."""
        v = np.column_stack([np.full(len(y), 50.0), y, z]).astype(np.float32)
        for _ in range(20):
            v[:, 0] -= np.clip(0.85 * head(v), -1.0, 6.0)
        return onto(v, head, 1)

    # The suit: gathered around the neck and the ankles, so wide that it falls in folds
    def suit(p):
        q, side = mirrored(p), np.sign(p[:, 1])
        x, y, z = q.T
        body = lumps(q, [((1, 0, 74), (45, 46, 35)), ((0, 0, 107), (35, 35, 29))], [((0, 0, 124), (0, 0, 153), 24, 15.5), ((3, 26, 10), (2, 26, 25), 14, 24.5), ((2, 26, 25), (0, 22, 62), 24.5, 26)], 6.0)
        arm = lumps(q, (), [((0, 19, 127), (8, 56, 103), 13.5, 14.0), ((8, 56, 103), (26, 65.5, 81), 14.0, 9.0)], 3.0)
        is_arm, is_leg = np.clip((body - arm) / 6 + 0.5, 0, 1), np.clip((52 - z) / 14, 0, 1)
        a, b = np.arctan2(p[:, 1], x), np.arctan2(y - 26, x - 2)
        ridge = lambda turn: 2 * np.abs(np.sin(turn / 2)) ** 0.8 - 1  # noqa: E731  round backs with sharp valleys between them
        lift = (1 - is_arm) * (1.3 * ridge(27 * a + 1.4 * np.sin(3 * a + 1)) * np.clip((z - 100) / 34, 0, 1) + 1.6 * ridge(9 * a + 1.8 * np.sin(2 * a + 0.7) + z / 26) * np.exp(-(((z - 80) / 26) ** 2)))
        lift += is_leg * (1.4 * ridge(12 * b + 1.4 * np.sin(2 * b + side)) * np.clip((44 - z) / 30, 0, 1) + 1.7 * ridge(z / 2.5 + 1.6 * np.sin(2 * b + 1.3 * side) + 1.0 * np.cos(3 * b)) * np.clip((42 - z) / 10, 0, 1))
        along = 0.25 * x + 0.62 * (y - 19) + 0.60 * (127 - z)
        lift += is_arm * 1.4 * ridge(along / 2.2 + 2.6 * fine.humps(p, 18.0, 5, 1)) + 0.7 * fine.humps(p, 20.0, 6, 2)
        lift += 1.1 * fine.folds(p * (1.0, 1.0, 0.40), 20.0, 12, 0.55) + 0.7 * fine.folds(p * (0.6, 1.0, 1.0) + 0.4 * z[:, None], 17.0, 14, 0.50)  # and where it was creased
        return blended([body, arm], 3.5) - lift.astype(np.float32) + 0.9 * np.exp(-((p[:, 1] / 1.0) ** 2))

    cloth = cast(suit, (-62, -84, 9), (62, 84, 155), 1.65)
    spots = {1: [(0.42, 90), (0.62, 49), (1.30, 66), (2.35, 93), (2.55, 47), (1.05, 119)], -1: [(-0.50, 113), (-0.40, 67), (-0.95, 88), (-1.45, 45), (-2.30, 72), (-2.75, 104)]}
    sleeves = {1: [(10, 66, 114), (-6, 50, 94), (28, 74, 88)], -1: [(22, -52, 108), (2, -70, 98), (12, -44, 126)]}
    for k, half in enumerate(parted(cloth, cloth[0][:, 1])):
        side = 2 * k - 1
        at, out = onto([*((52 * math.cos(a), 52 * math.sin(a), z) for a, z in spots[side]), *sleeves[side]], suit, 12)
        spot, rest = parted(half, cKDTree(at).query(half[0] * 1000)[0] - 6.6)
        p = rest[0]
        soiled = 0.12 + 2.8 * np.clip(hollows(rest, 4), 0, 0.4) + 0.17 * fine.humps(p, 0.045, 3) + 0.10 * fine.humps(p, 0.012, 9) + 0.35 * np.clip((0.034 - p[:, 2]) / 0.030, 0, 1) * (0.7 + 0.5 * fine.humps(p, 0.012, 4))
        model += laid(spot, FELTS[k]) + weathered(rest, soiled, SUITS[k])
        turn, u = np.linspace(0, math.tau, 27)[:, None], np.cross(out, (0.3, 0.2, 1.0))
        u /= np.linalg.norm(u, axis=1, keepdims=True)
        seams, ways = onto((at[:, None] + 5.7 * (np.cos(turn) * u[:, None] + np.sin(turn) * np.cross(out, u)[:, None])).reshape(-1, 3), suit)
        model.append(Part(join(*(stitches(seams[i : i + 27] / 1000, ways[i + 1 : i + 27], 0.00030, 0.34) for i in range(0, len(seams), 27))), PALE_THREAD))
    at, out = onto([(-60, 0, 66), (-50, 0, 88), (-42, 0, 108), (-30, 0, 126)], suit, 12)
    button = fine.lathe([(0, -0.0006), (0.0028, -0.0004), (0.0033, 0.0004), (0.0030, 0.0012), (0.0022, 0.0013), (0.0017, 0.0009), (0, 0.0009)], 22)
    model.append(Part(many(button, at / 1000, out), ENAMEL))
    wool = [pompon(np.array(at) + (0.0040, 0, 0), 0.0078, 1000, rng) for at in (onto([(56, 0, 79)], suit, 12)[0][0] / 1000, onto([(46, 0, 104)], suit, 12)[0][0] / 1000)]
    model += [Part(join(*wool), paint("6e2119", rough=0.95))]

    # A ruff in three layers, and frills at the wrists and the ankles. All have a dark edge
    frills, edges = [], []
    for inner, outer, waves, high, fall, seed, at, way in (
        *((0.0150, r, n, h, f, s, (0, 0, z), (0, 0, 1.0)) for r, n, h, f, s, z in ((0.0495, 19, 0.0044, 0.0050, 0.4, 0.1490), (0.0430, 17, 0.0040, 0.0010, 2.1, 0.1525), (0.0350, 15, 0.0034, -0.0040, 4.0, 0.1550))),
        *((0.0125, 0.0270, 13, 0.0026, 0.0085, 1.3 + s, (0.0030, 0.0260 * s, 0.0135), (0, 0, 1.0)) for s in (1, -1)),
        *((0.0085, 0.0165, 10, 0.0022, 0.0020, 2.6 + s, (0.0262, 0.0655 * s, 0.0805), (0.60, 0.32 * s, -0.73)) for s in (1, -1)),
    ):
        grid = frill(inner, outer, waves, high, fall, seed)
        frills.append(many(sheet(grid, 0.0005), [at], [way]))
        edges.append(many(strands([grid[-1]], 0.00036, (0.1, 0.1, 1.0), 5), [at], [way]))
    model += [Part(join(*frills), LACE), Part(join(*edges), FELTS[0])]

    # The head
    eye, smile = np.float32((24.4, 12.2, 197.5)), [((33.2, 0, 167.0), (32.0, 9, 168.8), 2.3, 2.0), ((32.0, 9, 168.8), (28.0, 18.5, 176.5), 2.0, 1.0), ((33.6, 0, 171.0), (32.4, 9, 172.2), 1.9, 1.7), ((32.4, 9, 172.2), (28.0, 18.5, 176.8), 1.7, 1.0)]

    def head(p):
        q = mirrored(p)
        found = lumps(q, [((-2, 0, 191), (32, 33, 33)), ((3, 0, 177), (28, 27, 24.5)), ((19, 14.5, 178), (12, 11.5, 10.5)), ((25, 0, 163), (9, 10.5, 7))], [((26.5, 3.5, 206.5), (21.5, 18, 208), 3.0, 2.2)], 4.0)
        found = blended([blended([found, lumps(q, (), smile, 0.7)], 0.9), lumps(q, [((37, 0, 187), (8.2, 8.4, 8.2))], (), 1.0)], 0.7)
        e = q - eye
        far = np.sqrt((e * e).sum(axis=1) + 1e-6)
        ring_ = np.sqrt((np.sqrt(e[:, 1] ** 2 + e[:, 2] ** 2 + 1e-6) - 6.3) ** 2 + (q[:, 0] - 27.4) ** 2) - 1.3
        lid = np.maximum(far - 7.0, 1.9 - 0.22 * e[:, 1] - e[:, 2])  # it hangs down a little, and more so on the outside
        return blended([np.maximum(found, 6.4 - far), ring_, lid], 0.5) - 0.3 * fine.humps(p, 26.0, 3, 2).astype(np.float32)

    rest = cast(head, (-38, -38, 150), (48, 38, 228), 1.0)
    mm = lambda mesh: mirrored(mesh[0] * 1000).astype(np.float32)  # noqa: E731
    red, rest = parted(rest, np.minimum(np.linalg.norm(mm(rest) - (37, 0, 187), axis=1) - 9.4, lumps(mm(rest), (), smile, 0.7) - 0.55))
    model += laid(red, MAKE_UP[0])
    q = mm(rest)
    dark, rest = parted(rest, np.where(q[:, 0] > 6, np.abs(q[:, 1] - 12.2) / 3.3 + np.abs(q[:, 2] - 197.0) / 16.5 - 1, 1.0))
    model += laid(dark, MAKE_UP[1])
    cheek = lambda mesh: np.linalg.norm(mm(mesh) - (29.0, 19.5, 181.0), axis=1) / 11.0  # noqa: E731
    warm, rest = parted(rest, cheek(rest) - 1.0)
    model += weathered(warm, 1.0 - cheek(warm) ** 1.3 + 0.05 * fine.humps(warm[0], 0.006, 4), BLUSH)
    p = rest[0]
    model += weathered(rest, 0.05 + 5.0 * np.clip(hollows(rest, 12) + 0.012, 0, 0.2) + 0.13 * fine.humps(p, 0.030, 3) + 0.09 * fine.humps(p, 0.007, 4) + 0.30 * np.clip((0.166 - p[:, 2]) / 0.010, 0, 1), BISQUE)
    lines, smiles = [], []
    for s in (1, -1):
        t = np.linspace(0, 1, 26)
        line, out = facing_places(s * (4.0 + 16.0 * t), 208.5 + 6.5 * np.sin(math.pi * (0.30 + 0.60 * t)) + 0.6 * s)
        lines.append(brushed(line / 1000, out, 0.0021 * np.sin(math.pi * (0.05 + 0.90 * t)) ** 0.7))
        line, out = facing_places(s * (18.0 + 7.0 * np.sin(ACROSS * t)), 176.6 + 11.0 * t**1.3)
        smiles.append(brushed(line / 1000, out, 0.0016 * (1 - t) ** 0.8 + 0.0001))
        ball_ = as_skin((fine.globe(16)[0] * 0.0060 + eye * (1, s, 1) / 1000, fine.globe(16)[1]))
        look = np.array([1.0, -0.06 * s, -0.10]) / math.hypot(1.0, 0.06, 0.10)
        away = lambda mesh: np.linalg.norm(mesh[0] - eye * (1, s, 1) / 1000 - 0.0060 * look, axis=1)  # noqa: B023,E731
        pupil, more = parted(ball_, away(ball_) - 0.0018)
        iris, white = parted(more, away(more) - 0.0033)
        model += [Part(tuple(part), paint(c, rough=0.05, coat=1.0)) for part, c in ((pupil, "080706"), (iris, "3a4a48"), (white, "c4b79c"))]
    y = np.linspace(-18.2, 18.2, 60)
    line, out = facing_places(y, 169.1 + 7.7 * (np.abs(y) / 18.5) ** 1.9)
    model += [Part(join(*lines), MAKE_UP[1]), Part(join(*smiles), MAKE_UP[0]), Part(brushed(line / 1000, out, 0.0009 * (1 - (y / 19) ** 4)), INK)]
    cracks = []
    for path in ([(2, -13, 224), (9, -15.5, 219.5), (14, -12.5, 214.5), (18, -15, 210), (20, -20, 206), (18, -24.5, 201), (17, -26, 195)], [(14, -12.5, 214.5), (18, -8, 212.5), (21, -5.5, 208.5)], [(-26, 6, 212), (-29, 1, 205), (-31, 3.5, 198), (-33, -2, 190)]):
        line, out = onto(curve(path, 40) + np.cumsum(rng.normal(0, 0.16, (40, 3)), axis=0), head)
        cracks.append(brushed(line / 1000, out, np.linspace(0.00042, 0.00012, 40)))
    model.append(Part(join(*cracks), paint("4a3828", rough=0.9)))

    # Wool on both sides of it, in curls
    count, t, curls = 170, np.linspace(0, 1, 15)[None, :, None], []
    for s in (1, -1):
        way = np.array([-0.26, 0.92 * s, 0.08]) + rng.uniform(-1, 1, (count, 3)) * (0.50, 0.12, 0.58)
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        root, out = onto((0, 0, 189) + 34 * way, head)
        grow = out + rng.normal(0, 0.42, (count, 3)) + (-0.05, 0, 0.10)
        grow /= np.linalg.norm(grow, axis=1, keepdims=True)
        one = np.cross(grow, rng.normal(size=(count, 3)))
        one /= np.linalg.norm(one, axis=1, keepdims=True)
        phase = rng.uniform(0, math.tau, (count, 1, 1)) + rng.choice((-1, 1), (count, 1, 1)) * rng.uniform(1.3, 2.6, (count, 1, 1)) * math.tau * t
        wide = rng.uniform(1.4, 3.0, (count, 1, 1)) * np.sqrt(t)
        curls.append(root[:, None] + rng.uniform(7.0, 16.0, (count, 1, 1)) * grow[:, None] * t + wide * (np.cos(phase) * one[:, None] + np.sin(phase) * np.cross(grow, one)[:, None]))
    curls = np.concatenate(curls) / 1000
    ways = curls - (0, 0, 0.189)
    model += [yarn(curls[k::3], 0.00076 * np.interp(t[0, :, 0], (0, 0.9, 1), (1, 1, 0.55)), ways[k::3], wool) for k, wool in enumerate(WOOLS)]
    loose = curls[:, 4::2] + rng.normal(0, 0.0008, (len(curls), 1, 3)) + rng.normal(0, 0.0018, (len(curls), 1, 3)) * np.linspace(0, 1, 6)[None, :, None] ** 2
    model.append(Part(strands(loose, 0.00008, ways[:, 4::2].mean(axis=1), 3), paint("8f5230", rough=0.95)))

    # Gloves of white cotton
    along, thumb, inward = np.array([0.72, 0.10, -0.68]), np.array([0.66, 0, 0.75]), np.array([-0.05, -1.0, -0.05])
    palm = np.array([31.5, 67.0, 72.0])
    fingers = [(palm + 4.0 * along + k * thumb, palm + (13.0 - 0.30 * abs(k - 1)) * along + 1.12 * k * thumb + 3.4 * inward, 3.0, 2.5) for k in (-4.6, -1.5, 1.6, 4.6)]
    fingers += [(palm + 1.0 * along + 4.5 * thumb, palm + 7.0 * along + 9.6 * thumb + 3.2 * inward, 3.1, 2.5), (palm - 8.0 * along, palm, 6.2, 6.0)]
    hand = lambda p: lumps(mirrored(p), [(palm, (7.6, 5.4, 8.0))], fingers, 1.0) - 0.35 * fine.humps(p, 7.0, 4, 2).astype(np.float32)  # noqa: E731
    model += [q for s in (1, -1) for q in laid(cast(hand, (18, min(56 * s, 80 * s), 54), (50, max(56 * s, 80 * s), 84), 1.0), LACE)]
    seams = []
    for s in (1, -1):
        for k in (-2.6, 0.0, 2.6):
            line, out = onto([(palm - inward * 8 + d * along + k * thumb) * (1, s, 1) for d in np.linspace(-4, 4, 9)], hand)
            seams.append(stitches(line / 1000, out[1:], 0.00034, 0.36))
    model.append(Part(join(*seams), INK))

    # Shoes that are much too big
    edge = curve([(0.0130, 0), (0.0145, 0.0062), (0.0220, 0.0100), (0.0360, 0.0098), (0.0500, 0.0130), (0.0630, 0.0155), (0.0735, 0.0130), (0.0785, 0.0060), (0.0795, 0)], 42)
    edge = np.vstack([edge[:-1], edge[:0:-1] * (1, -1)])[::-1]
    middle = np.array([0.0470, 0.0])

    def shoe(p):
        found = lumps(p, [((62.5, 0, 10.0), (15.2, 14.4, 11.2)), ((24.5, 0, 10.5), (10.5, 9.4, 10))], [((25, 0, 10), (58, 0, 9), 9.2, 9.6), ((24, 0, 12), (20, 0, 25), 8.6, 8.8)], 2.5)
        x = p[:, 0] - 0.030 * p[:, 1] ** 2
        cap = 0.55 / (1 + np.exp(-np.clip((x - 53.0) / 0.22, -30, 30)))
        wrinkles = 0.40 * np.sin(p[:, 0] / 1.05 + 0.8 * np.sin(p[:, 1] / 4)) * np.exp(-(((p[:, 0] - 47) / 5) ** 2)) * (p[:, 2] > 9)
        return np.maximum(found - cap - wrinkles.astype(np.float32) - 0.25 * fine.humps(p, 12.0, 8, 2).astype(np.float32), 3.0 - p[:, 2])

    upper = cast(shoe, (12, -17, 2), (80, 17, 27), 1.25)
    toe, rest = parted(upper, 53.0 - (upper[0][:, 0] * 1000 - 30 * (upper[0][:, 1] * 1000) ** 2 / 1000))
    for s, yaw in ((1, 0.05), (-1, -0.15)):
        foot = []
        for some, dye in ((toe, BOOTS[1]), (rest, BOOTS[0])):  # scuffed at its tip, and low down
            p = some[0]
            foot += weathered(some, 0.02 + 0.75 * np.clip(fine.humps(p + 0.1 * s, 0.009, 5) - 0.55, 0, 1) + 0.45 * np.clip((p[:, 0] - 0.069) / 0.010, 0, 1) * (0.7 + 0.6 * fine.humps(p + 0.1 * s, 0.005, 6)), dye)
        foot.append(Part(swept([np.column_stack([middle + (edge - middle) * k, np.full(len(edge), z)]) for z, k in ((0.0, 0.975), (0.0006, 0.995), (0.0014, 1.0), (0.0030, 1.0), (0.0035, 0.985))]), real("Leather037", "2a1a11", rough=0.7, wide=0.15)))
        welt = finer(np.vstack([middle + (edge - middle) * 0.965, middle + (edge[:1] - middle) * 0.965]), 0.0021)
        foot.append(Part(stitches(np.column_stack([welt, np.full(len(welt), 0.0036)]), np.tile((0, 0, 1.0), (len(welt) - 1, 1)), 0.00030, 0.34), PALE_THREAD))
        eyes = [onto([(49.5 - 4.4 * k, y, 24) for y in (-5.4, 5.4)], shoe) for k in range(4)]
        across = [onto(np.linspace(eyes[k][0][i], eyes[k + 1][0][1 - i], 9) + (0, 0, 1), shoe)[0] + np.outer(np.sin(np.linspace(0, math.pi, 9)), (0, 0, 0.35 + 0.35 * i)) for k in range(3) for i in (0, 1)]
        foot += [Part(strands(np.array(across) / 1000, 0.00062, (0, 0, 1.0), 6), LACE), Part(many(dome(0.0012, 0.0004, 12), np.vstack([e[0] for e in eyes]) / 1000, np.vstack([e[1] for e in eyes])), BRASSES[2])]
        tied = bow(0.0110, LACE)
        foot.append(Part(many(tied.mesh, [onto([(35.5, 0, 24)], shoe)[0][0] / 1000 + (0, 0, 0.0004)], [(0.35, 0, 1.0)], ACROSS), LACE))
        model += placed(foot, (0, 0.0262 * s, 0), yaw)
    return model
