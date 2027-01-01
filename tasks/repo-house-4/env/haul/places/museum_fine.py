"""How the works of art of haul.places.museum_goods look from close by. The sums go by the plain ones there; what is here
fills the same space, and only cameras see it. All of them look along +x.

Each is made of what its artist would have used: pressed tin and lacquer, blown glass, glaze that has run, cast resin,
wire, marble, gold. Sculptures are functions that say how far places are outside of them, in millimetres.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import math
import os
import shutil
from collections.abc import Callable
from functools import wraps
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from haul import fine
from haul.forms import curve
from haul.hardware import bent, finer, screw, sheet, swept
from haul.paint import Paint, paint
from haul.shapes import Mesh, Model, Part, Skin, block, cylinder, join, moved, ring, rounded_block, scaled, tube
from haul.small_goods import DIAMOND, FUR, JEWEL, SATIN, VASELINE, VINYL, _gilded, _onto, _pressed_glass, aged, blended, cast, combed, facets, hollows, laid, lumps, many, parted, polar, refined, skin, spun, strands, within
from haul.stuff import ROOT, _noise, known, real
from haul.things import BRASS, DARK, ball, smooth


def lacquer(colour: str, rough=0.24, coat=0.5, wide=0.22) -> Paint:
    """Sprayed on in many layers and polished, with the prints of fingers and small scratches on it."""
    return real("used_lacquer", colour, rough=rough, wide=wide, coat=coat)


RED, YELLOW, BLUE, WHITE, BLACK = lacquer("7f1a16"), lacquer("b07d1f"), lacquer("1c3868"), lacquer("c0bdb2"), lacquer("19191b")
TEAL, PINK = lacquer("1a4a49"), lacquer("a85c6e")
CHROME, STEEL, TIN = real("Metal012", "c4c8cc", rough=0.08), real("Metal009", "8b8d8f", rough=0.30, wide=0.2), real("Metal063", "7c7d7c", rough=0.35, wide=0.2)
NICKEL = real("Metal049A", "bdb7a9", rough=0.16)
RUBBER = real("Plastic012A", "1c1c1d", rough=0.60, wide=0.12)
GLASS = paint("e9f0ef", rough=0.02, clear=0.93)
NIGHT = paint("0e1417", rough=0.04, coat=1.0)  # panes behind which it is dark
GILT = real("Metal042A", "b0894a", rough=0.20, wide=0.10, bump=0.6)
IVORY = real("dry_ground_01", "b6ae98", rough=0.11, wide=0.19, bump=0.08, coat=0.9)  # a glaze that has crazed
BISQUE = real("grey_plaster", "8d7b64", rough=0.85, wide=0.22, bump=0.6)
OPAL = paint("93a69c", rough=0.10, coat=1.0)


# ---------------------------------------------------------------- tools


def imagined(name: str, wide: float, high: float, look: Callable, usual: str, fine_: float = 8000.0, by: tuple = (), **more) -> Paint:
    """A surface that is painted point by point, as a photograph of it would look. `look` gets places in millimetres (x to the
    right from the middle, z up from 0) and says for each: its colour on a screen, how far it stands out in millimetres, how
    rough it is, how much of a metal. It is kept among the photographs, and painted anew only when `look`, or what it goes `by`, has changed."""
    told = hashlib.sha1(f"{''.join(map(inspect.getsource, (look, *by)))}{wide}{high}{fine_}".encode()).hexdigest()[:8]
    called, about = f"imagined_{name}_{told}", {"colour": usual, "rough": 0.5, "metal": 0.0}
    folder = ROOT / "made" / called
    try:
        if ROOT.exists() and not folder.exists():
            _imagine(folder, wide, high, look, fine_)
        about = json.loads((folder / "about.json").read_text())
    except OSError:  # no photographs here, or no place to keep ours: then it has one colour
        pass
    if known()["surfaces"]:
        known()["surfaces"][called] = {**{key: f"made/{called}/{file}.jpg" for key, file in (("diffuse", "Diffuse"), ("normal", "nor_gl"), ("arm", "arm"))}, **about, "wide": [wide, high]}
    return real(called, about["colour"], lay="own", **more)


def _imagine(folder: Path, wide: float, high: float, look: Callable, fine_: float) -> None:
    from PIL import Image

    rows, columns = round(high * fine_), round(wide * fine_)
    x, z = np.meshgrid((np.arange(columns) + 0.5) / fine_ * 1000 - 500 * wide, 1000 * high - (np.arange(rows) + 0.5) / fine_ * 1000)
    colour, out, rough, metal = (np.asarray(k, dtype=np.float32) for k in look(np.column_stack([x.ravel(), z.ravel()])))
    colour, (out, rough, metal) = np.clip(colour.reshape(rows, columns, 3), 0, 1), (np.broadcast_to(k, rows * columns).reshape(rows, columns) for k in (out, rough, metal))
    down, along = np.gradient(gaussian_filter(out, 0.6) * fine_ / 1000)
    facing = np.stack([-along, down, np.ones_like(down)], axis=2)
    facing /= np.linalg.norm(facing, axis=2, keepdims=True)
    low = np.clip((gaussian_filter(out, 5) - out) / 0.6, 0, 1)
    draft = folder.with_name(f"{folder.name}.{os.getpid()}")
    draft.mkdir(parents=True, exist_ok=True)
    for name, picture in (("Diffuse", colour), ("nor_gl", facing / 2 + 0.5), ("arm", np.stack([1 - 0.5 * low, np.clip(rough, 0, 1), np.clip(metal, 0, 1)], axis=2))):
        Image.fromarray((255 * picture + 0.5).astype(np.uint8)).save(draft / f"{name}.jpg", quality=93, subsampling=0)
    mean = (colour.astype(float) ** 2.2).mean(axis=(0, 1)) ** (1 / 2.2)
    (draft / "about.json").write_text(json.dumps({"colour": "".join(f"{round(255 * float(k)):02x}" for k in mean), "rough": round(float(rough.mean()), 3), "metal": round(float(metal.mean()), 3)}))
    try:
        draft.rename(folder)
    except OSError:  # somebody else was faster
        shutil.rmtree(draft)


def rgb(*codes: str) -> np.ndarray:
    """Colours as rows of red, green and blue."""
    return np.array([[int(code[i : i + 2], 16) / 255 for i in (0, 2, 4)] for code in codes], dtype=np.float32)


def shade(t: np.ndarray, *codes: str) -> np.ndarray:
    """From the first of some colours, where t is 0, over the others to the last one, where it is 1."""
    c = rgb(*codes)
    return np.stack([np.interp(t, np.linspace(0, 1, len(c)), c[:, k]) for k in range(3)], axis=-1)


def thrifty(mesh: Skin) -> Skin:
    """The same with fewer triangles: neighbours on a nearly flat patch become one corner, the one in their middle. Those along
    the edge of a piece stay, so that it still meets the next one."""
    v, f, n = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1]), mesh.normals
    a, b = np.sort([f.ravel(), np.roll(f, -1, axis=1).ravel()], axis=0)
    which, count = np.unique(a * len(v) + b, return_inverse=True, return_counts=True)[1:]
    free, to, lone = np.ones(len(v), bool), np.arange(len(v)), count[which.ravel()] != 2
    free[a[lone]] = free[b[lone]] = False
    for cell in (0.0050, 0.0026):
        place = np.floor(v / cell + 0.3)
        near = free[a] & free[b] & (place[a] == place[b]).all(axis=1)
        by = connected_components(coo_matrix((np.ones(near.sum()), (a[near], b[near])), (len(v), len(v))), directed=False)[1]
        middle, out = (np.stack([np.bincount(by, k) for k in x.T], axis=1) / np.bincount(by)[:, None] for x in (v, n))
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
        worst = np.zeros(len(middle))
        np.maximum.at(worst, by, np.maximum(np.abs(((v - middle[by]) * out[by]).sum(axis=1)) / 0.00008, (1 - (n * out[by]).sum(axis=1)) / 0.008))
        order = np.lexsort((np.linalg.norm(v - middle[by], axis=1), by))
        some = free & (worst[by] < 1)
        to[some] = order[np.unique(by[order], return_index=True)[1]][by[some]]
        free &= ~some
    facing = lambda f: (np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * n[f].sum(axis=1)).sum(axis=1)  # noqa: E731
    right = facing(f) > 0
    for _ in range(12):  # what would turn over stays as it was
        g = to[f]
        over = right & (facing(g) <= 0) & (g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 2] != g[:, 0])
        if not over.any():
            break
        again = np.isin(to, g[over])
        to[again] = np.flatnonzero(again)
    g = to[f]
    used, g = np.unique(g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 2] != g[:, 0])], return_inverse=True)
    return Skin(v[used], g.reshape(-1, 3), mesh.uv[used], n[used])


def lean(make: Callable[[], Model]) -> Callable[[], Model]:
    """A work of art without the triangles that nobody would miss."""

    @wraps(make)
    def made() -> Model:
        return [p._replace(mesh=thrifty(p.mesh)) if isinstance(p.mesh, Skin) and len(p.mesh[1]) > 1500 else p for p in make()]

    return made


def flat_on(mesh: Skin | None, colour: Paint, wide: float, high: float, low=0.0, axes=(0, 2)) -> Model:
    """A picture laid onto a surface straight from one side, once, with its middle at 0 and its lower edge at `low` (metres)."""
    return [] if mesh is None else [Part(Skin(mesh[0], mesh[1], (mesh[0][:, axes] - (0, low)) / (wide, high) + (0.5, 0), mesh.normals), colour)]


def wrapped(line, colour: Paint, columns=90) -> Part:
    """Turned from (radius, height) points, with a picture once around it, whose left edge is behind and whose lower edge lies at the first point."""
    line, a = np.asarray(line, dtype=float), np.linspace(-math.pi, math.pi, columns + 1)
    way = np.gradient(line, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    v, f = fine.net(polar(line[:, :1], a, line[:, 1:]))
    up = (line[:, 1:] - line[0, 1]) / (line[-1, 1] - line[0, 1])
    return Part(Skin(v, f, np.stack(np.broadcast_arrays(a / math.tau + 0.5, up), axis=2).reshape(-1, 2), polar(way[:, 1:], a, -way[:, :1]).reshape(-1, 3)), colour)


def quarried(mesh: Skin, stone: Paint, seed: int) -> Model:
    """A piece of a veined stone. Every seed takes it from another place of the block."""
    low, high = mesh[0].min(axis=0), mesh[0].max(axis=0)
    shift = np.random.default_rng(seed).uniform(0.001 - low, np.maximum(0.299 - high, 0.002 - low))
    return [Part(Skin(p.mesh[0] - shift, p.mesh[1], p.mesh.uv, p.mesh.normals), p.colour) for p in laid(Skin(mesh[0] + shift, mesh[1], mesh.uv, mesh.normals), stone)]


def _veins(q: np.ndarray, seed: int, ways: tuple) -> tuple[np.ndarray, list[np.ndarray]]:
    """How cloudy a stone is, and how far places are from its veins, which run one way and fork: for each width in `ways` one set of them."""
    p = np.column_stack([q, 0 * q[:, 0]]).astype(np.float32)
    p = p + np.column_stack([(26 * fine.humps(p, 80.0, seed + k, 3) + 3.0 * fine.humps(p, 11.0, seed + 3 + k, 3)) for k in range(2)] + [0 * q[:, 0]]).astype(np.float32)
    flow = np.column_stack([0.80 * p[:, 0] + 0.60 * p[:, 1], 0.42 * (-0.60 * p[:, 0] + 0.80 * p[:, 1]), p[:, 2]]).astype(np.float32)
    return 0.5 + 0.5 * fine.humps(p, 46.0, seed + 7, 4), [wide * np.abs(fine.humps(flow + 31 * k, wide, seed + 9 + k, 2)) / 3 for k, wide in enumerate(ways)]


def _statuary(q: np.ndarray):
    """White marble: clouds of grey, and veins of grey and a little ochre."""
    cloud, (wide, thin, fine_) = _veins(q, 3, (62.0, 30.0, 13.0))
    grey = 0.80 * np.exp(-wide / 0.55) + 0.30 * np.exp(-wide / 4.0) + 0.45 * np.exp(-thin / 0.22) * np.clip(1.6 * cloud - 0.4, 0, 1) + 0.18 * np.exp(-fine_ / 0.16)
    colour = shade(np.clip(cloud, 0, 1), "bdb9ae", "b2aea4", "a09d95")
    return colour + (shade(np.clip(1.4 - 1.6 * cloud, 0, 1), "55544f", "6a5c46") - colour) * np.clip(grey, 0, 0.92)[:, None], -0.02 * grey, 0.13 + 0.12 * np.clip(grey, 0, 1), 0.0


def _nero(q: np.ndarray):
    """Black marble with veins of gold and white."""
    cloud, (wide, thin, fine_) = _veins(q, 23, (70.0, 34.0, 15.0))
    pale = 0.95 * np.exp(-wide / 0.34) + 0.12 * np.exp(-wide / 3.0) + 0.55 * np.exp(-thin / 0.15) * np.clip(1.8 * cloud - 0.5, 0, 1) + 0.16 * np.exp(-fine_ / 0.12)
    colour = shade(np.clip(cloud, 0, 1), "0e0e0f", "151516", "212021")
    return colour + (shade(np.clip(1.5 - 1.8 * cloud, 0, 1), "a8a196", "8f7440") - colour) * np.clip(pale, 0, 0.95)[:, None], -0.01 * pale, 0.09 + 0.08 * np.clip(pale, 0, 1), 0.0


STATUARY, NERO = imagined("statuary", 0.300, 0.300, _statuary, "aeaaa0", 5000.0, (_veins,)), imagined("nero", 0.300, 0.300, _nero, "1b1a19", 5000.0, (_veins,))


def softened(points, by: float) -> np.ndarray:
    """A closed outline without corners."""
    p = np.asarray(points, dtype=float)
    return gaussian_filter(finer(np.vstack([p, p[:1]]), 0.5)[:-1], (2 * by, 0), mode="wrap")[::2]


def bubbles(low, high, wide: float, seed: int, share=1.0, sizes=(0.16, 0.60)) -> Callable:
    """How far places are outside of round holes of many sizes that are strewn through a block, about `wide` from each other."""
    rng, low, high = np.random.default_rng(seed), np.asarray(low, dtype=float), np.asarray(high, dtype=float)
    count = max(int(share * np.prod(np.maximum((high - low) / wide, 1))), 8)
    at, r = rng.uniform(low, high, (count, 3)), wide * (sizes[0] + (sizes[1] - sizes[0]) * rng.uniform(size=count) ** 2.2)
    tree = cKDTree(at)

    def far(p):
        gap, which = tree.query(p, k=5)
        return (gap - r[which]).min(axis=1)

    return far


def grounded(model: Model) -> Model:
    """Nothing of it reaches below the ground."""
    for mesh, _ in model:
        mesh[0][:, 2] = np.maximum(mesh[0][:, 2], 0)
    return model


def slab(p: np.ndarray, at, half, r=1.0) -> np.ndarray:
    """How far places are outside of a block with round edges."""
    q = np.abs(p - np.float32(at)) - np.float32(half) + r
    return np.sqrt((np.maximum(q, 0) ** 2).sum(axis=1)) + np.minimum(q.max(axis=1), 0) - r


def outlined(points, cell=0.4, edge=14.0) -> Callable:
    """How far places of a plane are outside of an outline, looked up in a table."""
    o = np.asarray(points, dtype=float)
    low = o.min(axis=0) - edge
    count = np.ceil((np.ptp(o, axis=0) + 2 * edge) / cell).astype(int) + 2
    p = np.stack(np.meshgrid(*(low[k] + cell * np.arange(count[k]) for k in (0, 1)), indexing="ij"), axis=2).reshape(-1, 2)
    best = np.full(len(p), np.inf)
    for a, b in zip(o, np.roll(o, -1, axis=0)):
        way, q = b - a, p - a
        t = np.clip(q @ way / max(way @ way, 1e-12), 0, 1)[:, None]
        best = np.minimum(best, ((q - t * way) ** 2).sum(axis=1))
    table = (np.sqrt(best) * np.where(within(p, o), -1, 1)).reshape(count).astype(np.float32)

    def far(u, v):
        u, v = (np.clip((np.asarray(x) - low[k]) / cell, 0, count[k] - 1.01) for k, x in enumerate((u, v)))
        i, j = u.astype(int), v.astype(int)
        s, t = u - i, v - j
        return (1 - s) * ((1 - t) * table[i, j] + t * table[i, j + 1]) + s * ((1 - t) * table[i + 1, j] + t * table[i + 1, j + 1])

    return far


def rounded(points, by, steps=5) -> np.ndarray:
    """A closed outline with its corners rounded off."""
    p = np.asarray(points, dtype=float)
    middle = (p[0] + p[1]) / 2
    return bent(np.vstack([middle, p[1:], p[:1], middle]), by, steps)[:-1]


def cut_out(flat: np.ndarray, side: np.ndarray, half: float, r=0.6) -> np.ndarray:
    """Something with an outline and a thickness: how far places are outside of each, joined by a round edge."""
    a, b = flat + r, np.abs(side) - half + r
    return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) + np.minimum(np.maximum(a, b), 0) - r


def less(far: np.ndarray, cut: np.ndarray, soft=0.3) -> np.ndarray:
    """What is left of the first without the second."""
    return -blended([-far, cut], soft)


def struck(far: Callable, start, way, lift=0.0, times=30) -> tuple[np.ndarray, np.ndarray]:
    """Where lines from some places along a way first meet a sculpture, in metres, and which way it faces there."""
    p, way = np.asarray(start, dtype=np.float32).copy(), np.float32(way) / np.linalg.norm(way)
    for _ in range(times):
        p = p + (0.8 * far(p))[:, None].astype(np.float32) * way
    p, n = _onto(p.astype(np.float32), far, 0.8)
    return (p + lift * n).astype(float) / 1000, n.astype(float)


def drawn_in(far: Callable, p, centre) -> np.ndarray:
    """Places around a sculpture drawn towards its middle, or each towards one of its own, until they lie on it. In metres."""
    p, centre = np.asarray(p, dtype=float).copy(), np.asarray(centre, dtype=float)
    way = (centre - p) / np.linalg.norm(centre - p, axis=1, keepdims=True)
    for _ in range(40):
        p = p + (0.7 * far(p.astype(np.float32)))[:, None] * way
    return p / 1000


def seam(far: Callable, start, way, radius=0.25, lift=-0.08, step=1.2, sides=6) -> Mesh:
    """A thin line on a sculpture, below places on a line that is given."""
    p, n = struck(far, finer(np.asarray(start, dtype=float), step), way, lift)
    return strands([p], radius / 1000, n[None], sides)


def rail(path, up, wide, thick, sides=18, square=0.7) -> Mesh:
    """A flat bar with round edges along a line. `up` is the way in which it is so `wide`."""
    p = np.asarray(path, dtype=float)
    along = np.gradient(p, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.cross(np.broadcast_to(np.asarray(up, dtype=float), p.shape), along)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    high, a = np.cross(along, side), np.arange(sides) * math.tau / sides
    c, s = (np.sign(x) * np.abs(x) ** square for x in (np.cos(a), np.sin(a)))
    wide, thick = (np.broadcast_to(x, len(p))[:, None, None] / 2 for x in (wide, thick))
    return swept(p[:, None] + thick * c[None, :, None] * side[:, None] + wide * s[None, :, None] * high[:, None])


def worn_off(mesh: Skin | None, colour: Paint, under: Paint, limit=0.9, seed=1, wide=0.010, edges=9.0) -> Model:
    """Lacquer that has come off where a thing gets knocked: at its edges, and in a few spots."""
    if mesh is None:
        return []
    kept, bare = parted(mesh, 0.75 * fine.humps(mesh[0], wide, seed, 4) + np.clip(-edges * hollows(mesh, 3), 0, 0.85) - limit)
    return [*laid(kept, colour), *laid(bare, under)]


def turned(line, colour: Paint, at=(0, 0, 0), out=(0, 0, 1.0), sides=48, relief=None, turn=0.0) -> Part:
    """Turned from (radius, height) points, and put where its axis looks along `out`."""
    part = spun(line, colour, sides, relief)
    x, y, z = np.asarray(out, dtype=float) / np.linalg.norm(out)
    return Part(moved(moved(part.mesh, yaw=turn), at, math.atan2(y, x), math.acos(max(-1.0, min(1.0, z)))), part.colour)


def lined(points, bend=0.0004, step=0.0008) -> np.ndarray:
    """The outline of something turned, with round corners."""
    return finer(bent(points, bend, 3), step)


# ---------------------------------------------------------------- small


@lean
def car() -> Model:
    """Pressed from tin and lacquered, with plated trim, glass and rubber tyres. A spring drives it."""
    outline = curve([(-65.5, 16), (-68, 25), (-66.5, 33), (-61, 38), (-50, 40.6), (-44.5, 42.6), (-39, 49), (-32.5, 61), (-25, 67.6), (-13, 70.2), (0, 69.4), (8.5, 65.5), (17, 53.5), (22.5, 47.8), (37, 47.3), (52, 45.4), (61.5, 41.5), (67, 34.5), (68, 26), (66, 16)], 110)
    side, axles = outlined(outline), (-40, 42)
    panes = [outlined(rounded(p, 1.6)) for p in ([(-34.5, 49.5), (-29.0, 60.5), (-23, 64.8), (-15.0, 66.0), (-15.0, 49.5)], [(-11, 49.5), (-11, 66.0), (1.5, 65.0), (6.5, 62.0), (14.0, 49.5)])]
    front, back = (outlined(rounded([(-w, low), (w, low), (n, high), (-n, high)], 2.4)) for w, n, low, high in ((21.0, 18.0, 50.0, 64.2), (18.5, 15.5, 50.5, 63.5)))
    grille = outlined(rounded([(-14.5, 21.5), (14.5, 21.5), (13.0, 31.5), (-13.0, 31.5)], 3.0))

    def shell(p):
        x, y, z = p.T
        q = np.abs(y)
        wide = np.interp(z, [15, 20, 30, 36, 41, 45, 50, 56, 64, 70], [28.0, 29.6, 30.2, 30.0, 28.6, 27.0, 26.2, 25.6, 23.4, 21.0]) * (1 - 0.13 * np.abs(x / 68) ** 6)
        body = cut_out(side(x, z), q * 30 / wide, 30, 5.0)
        swell = lumps(np.column_stack([x, q, z]), [((43, 25.0, 30.5), (25.5, 8.2, 10.5)), ((-41, 25.0, 30), (24.5, 8.2, 11))], (), 1.0)
        return blended([body, swell], 1.3)

    def arch(p):
        return np.maximum(np.minimum(*(np.hypot(p[:, 0] - x, p[:, 2] - 16.5) for x in axles)) - 18.7, 20.5 - np.abs(p[:, 1]))

    def pane(p):
        x, y, z = p.T
        sides = np.where(np.abs(y) > 17, np.minimum(*(w(x, z) for w in panes)), 9.0)
        return np.minimum(sides, np.where(np.abs(y) < 21.8, np.where(x > 4, front(y, z), np.where(x < -27, back(y, z), 9.0)), 9.0))

    def face(p):
        return np.where(p[:, 0] > 60, grille(p[:, 1], p[:, 2]), 9.0)

    def far(p):
        found = shell(p) + 0.9 * np.clip(0.5 - pane(p) / 0.7, 0, 1) + 1.6 * np.clip(0.5 - face(p) / 0.7, 0, 1)
        return less(found, arch(p), 0.25)

    whole = refined(cast(far, (-72, -36, 14), (72, 36, 73), 1.5), far, 16)
    model: Model = []
    v = lambda mesh: (mesh[0] * 1000).astype(np.float32)  # noqa: E731
    for value, colour in ((pane, NIGHT), (lambda p: np.minimum(arch(p) - 0.35, p[:, 2] - 15.9), DARK), (lambda p: face(p) - 0.2, DARK)):
        some, whole = parted(whole, value(v(whole)))
        model += laid(some, colour)
    q, z = np.abs(v(whole)[:, 1]), v(whole)[:, 2]
    line, whole = parted(whole, np.maximum(np.abs(q - 4.3) - 2.7, 6 * (0.30 - whole.normals[:, 2])))
    model += worn_off(line, WHITE, TIN, 1.05, 3)
    # A number on each door
    q, (x, y, z) = np.abs(v(whole)[:, 1]), v(whole).T
    roundel, whole = parted(whole, np.where(q > 24, np.hypot(x - 1.0, z - 29.4) - 8.7, 5.0))
    x, y, z = v(roundel).T
    seven = outlined(rounded([(-4.2, 5.8), (-4.2, 3.6), (1.6, 3.6), (-2.6, -5.8), (0.2, -5.8), (4.4, 4.2), (4.4, 5.8)], 0.15, 2), 0.2, 6)
    number, roundel = parted(roundel, seven((1.0 - x) * np.sign(y), z - 29.4))
    model += [*laid(number, BLACK), *worn_off(roundel, WHITE, TIN, 1.1, 5), *worn_off(whole, RED, TIN, 0.98, 8)]
    # Where doors, bonnet and boot end, and the plated trim around panes, along the sides and over the mouth
    gaps, trim = [], []
    for s in (1, -1):
        in_ = (0, -s, 0)
        gaps.append(seam(shell, [(17.5, 50 * s, 48), (18.4, 50 * s, 40), (17.8, 50 * s, 23), (15.0, 50 * s, 19.5), (-10.5, 50 * s, 19.5), (-13, 50 * s, 22), (-13, 50 * s, 48)], in_))
        gaps.append(seam(shell, curve([(23.5, s * 21.5, 90), (40, s * 21.2, 90), (52, s * 19.0, 90), (59, s * 13.5, 90), (62, s * 6, 90), (62.4, 0, 90)], 40), (0, 0, -1.0)))
        gaps.append(seam(shell, curve([(-45.5, s * 19.5, 90), (-55, s * 18.8, 90), (-61, s * 14.5, 90), (-63.2, s * 7, 90), (-63.5, 0, 90)], 30), (0, 0, -1.0)))
        trim.append(seam(shell, [(-56, 50 * s, 37.6), (-40, 50 * s, 40.6), (0, 50 * s, 41.6), (40, 50 * s, 41.0), (60, 50 * s, 37.6)], in_, 0.65, 0.15))
        for w in ([(-34.5, 49.5), (-29.0, 60.5), (-23, 64.8), (-15.0, 66.0), (-15.0, 49.5)], [(-11, 49.5), (-11, 66.0), (1.5, 65.0), (6.5, 62.0), (14.0, 49.5)]):
            edge = rounded(w, 1.6)
            trim.append(seam(shell, [(x, 50 * s, z) for x, z in np.vstack([edge, edge[:1]])], in_, 0.55, 0.1, 0.8))
        handle = struck(shell, [(-9.5, 50 * s, 38.4), (-4.5, 50 * s, 38.4)], in_, 0.9)[0]
        trim += [rail(np.linspace(*handle, 5), (0, 0, 1), [0.0008, 0.0014, 0.0016, 0.0013, 0.0009], 0.0011), *(ball(0.0007, p - (0, s * 0.0007, 0), 8) for p in handle)]
    for w, n, low, high, at in ((21.0, 18.0, 50.0, 64.2, 90), (18.5, 15.5, 50.5, 63.5, -90)):
        edge = rounded([(-w, low), (w, low), (n, high), (-n, high)], 2.4)
        trim.append(seam(shell, [(at, y, z) for y, z in np.vstack([edge, edge[:1]])], (-np.sign(at), 0, 0), 0.55, 0.1, 0.8))
    edge = rounded([(-14.5, 21.5), (14.5, 21.5), (13.0, 31.5), (-13.0, 31.5)], 3.0)
    trim.append(seam(shell, [(90, y, z) for y, z in np.vstack([edge, edge[:1]])], (-1.0, 0, 0), 0.8, 0.2, 0.8))
    trim += [seam(shell, [(90, y, 21.8), (90, y, 31.2)], (-1.0, 0, 0), 0.5, -0.5) for y in np.linspace(-11.6, 11.6, 9)]
    trim += [seam(shell, [(90, s * 2, 50.8), (90, s * 13 + 3, 53.5)], (-1.0, 0, 0), 0.32, 0.1) for s in (1, -1)]  # wipers
    # Bumpers with their horns
    for s, x in ((1, 72.0), (-1, -72.0)):
        path = curve([(x - s * 12, 32.2, 20.5), (x - s * 5, 29.0, 20.5), (x - s * 1.2, 18, 20.5), (x, 0, 20.5), (x - s * 1.2, -18, 20.5), (x - s * 5, -29.0, 20.5), (x - s * 12, -32.2, 20.5)], 40) / 1000
        trim += [rail(path, (0, 0, 1), 0.0052, 0.0016), *(moved(scaled(ball(0.001, sides=14), (1.6, 1.5, 4.2)), (x / 1000 + s * 0.0004, y, 0.0205)) for y in (0.011, -0.011))]
    model += [Part(join(*gaps), paint("0b0a0a", rough=0.9)), Part(join(*trim), CHROME)]
    # Lamps
    for s in (1, -1):
        at, out = np.array([0.0678, s * 0.0200, 0.0326]), (1.0, s * 0.06, 0.03)
        model += [turned(lined([(0.0044, -0.0020), (0.0066, -0.0010), (0.0068, 0.0006), (0.0062, 0.0014), (0.0056, 0.0012), (0.0054, 0.0004), (0.0040, -0.0004), (0.0016, -0.0012), (0.0, -0.0014)], 0.0004, 0.0006), CHROME, at, out, 40), turned([(0.0, 0.0002), (0.0055, 0.0004), (0.0055, 0.0010), (0.0046, 0.0022), (0.0026, 0.0031), (0.0, 0.0034)], GLASS, at, out, 32)]
        at, out = np.array([-0.0672, s * 0.0205, 0.0322]), (-1.0, s * 0.1, 0.1)
        model += [turned(lined([(0.0020, -0.0010), (0.0040, -0.0006), (0.0041, 0.0008), (0.0034, 0.0010), (0.0032, 0.0002)], 0.0003, 0.0005), CHROME, at, out, 28), Part(turned([(0.0033, 0.0), (0.0030, 0.0012), (0.0018, 0.0022), (0.0, 0.0026)], CHROME, at, out, 24).mesh, paint("6d0c0e", rough=0.05, coat=1.0))]
    # Wheels: tyres with a white wall, painted discs, plated caps
    tyre = lined([(0.0096, -0.0054), (0.0125, -0.0065), (0.0151, -0.0058), (0.0164, -0.0040), (0.0165, 0.0), (0.0164, 0.0040), (0.0151, 0.0058), (0.0125, 0.0065), (0.0096, 0.0054)], 0.0009, 0.0007)
    tread = lambda a, r, z: np.where(r > 0.0150, -0.0006 * ((np.abs(np.abs(z) - 0.0016) < 0.0004) | ((np.sin(30 * a + 900 * np.abs(z)) > 0.55) & (np.abs(z) > 0.0022))), 0)  # noqa: E731
    white = (tyre[:, 0] > 0.0107) & (tyre[:, 0] < 0.0134) & (tyre[:, 1] > 0)
    disc = lined([(0.0100, 0.0056), (0.0096, 0.0060), (0.0092, 0.0054), (0.0080, 0.0044), (0.0070, 0.0046)], 0.0004, 0.0006)
    cap = lined([(0.0072, 0.0044), (0.0069, 0.0054), (0.0056, 0.0062), (0.0044, 0.0061), (0.0040, 0.0066), (0.0022, 0.0073), (0.0, 0.0075)], 0.0005, 0.0006)
    for x in axles:
        for s in (1, -1):
            at, out = (x / 1000, s * 0.0305, 0.0165), (0, s, 0)
            rubber = turned(tyre, RUBBER, at, out, 120, tread, 0.3 * x)
            wall = Part(Skin(rubber.mesh[0] + np.array([0, s * 0.00012, 0]), rubber.mesh[1], rubber.mesh.uv, rubber.mesh.normals), WHITE)
            keep = np.repeat(white, 121)
            model += [rubber, Part(Skin(wall.mesh[0], wall.mesh[1][keep[wall.mesh[1]].all(axis=1)], wall.mesh.uv, wall.mesh.normals), WHITE._replace(lay="own")), turned(disc, RED, at, out, 40), turned(cap, CHROME, at, out, 40)]
    model.append(Part(join(*(moved(cylinder(0.0022, 0.030, sides=12), (x / 1000, 0, 0.0165), 0, 0, math.pi / 2) for x in axles)), STEEL))
    # The key that winds it up
    def bow_(p):
        x, y, z = p.T
        loops = [np.abs(np.hypot(x + 90.5, 0.94 * (z - 32 - s * 9.6)) - 7.6) - 2.5 for s in (1, -1)]
        return cut_out(blended([*loops, np.hypot(x + 86.5, z - 32) - 4.2], 0.8), y, 1.35, 0.7)

    model += laid(cast(bow_, (-103, -3, 10), (-79, 3, 54), 0.85), NICKEL)
    model.append(turned(lined([(0.0, 0.0), (0.0046, 0.0), (0.0046, 0.0016), (0.0030, 0.0022), (0.0027, 0.0150), (0.0034, 0.0156), (0.0034, 0.0190), (0.0, 0.0192)], 0.0003, 0.0012), NICKEL, (-0.0655, 0, 0.032), (-1.0, 0, 0), 28))
    return model


@lean
def tooth() -> Model:
    """Thrown and carved in stoneware. Its glaze has crazed and run, one cusp is capped with gold, and gold mends a crack."""
    cusps, roots = [((14.5, 12.5, 80.6), (13.6, 12.4, 12.6)), ((14.5, -12.5, 79.4), (13.8, 12.6, 12.2)), ((-14.5, 12.5, 79.6), (13.9, 12.2, 12.4)), ((-14.5, -12.5, 80.4), (13.8, 12.4, 12.6))], [((14 * x, 11 * y, 46), (21 * x + 1.5 * y, 12 * y, 7.6), 13.4, 7.4) for x in (1, -1) for y in (1, -1)]

    def neck(p):  # above it is the glaze
        a = np.arctan2(p[:, 1], p[:, 0])
        return p[:, 2] - 40.5 - 3.4 * np.cos(2 * a) - 1.5 * np.sin(3 * a + 1) - 1.1 * np.sin(8 * a) - 0.8 * np.sin(13 * a + 2)

    def far(p):
        x, y, z = p.T
        found = lumps(p, [((0, 0, 60), (31, 27.5, 26)), *cusps], roots, 2.6)
        top = np.clip((z - 70) / 6, 0, 1)
        lines = [np.abs(y + 1.4 * np.sin(x / 4.5)) + 9 * (np.abs(x) > 17), np.abs(x - 1.2 * np.sin(y / 4)) + 9 * (np.abs(y) > 16), np.abs(y - 0.8 * (x - 5) - 2 * np.sin(x / 3)) + 9 * (np.abs(x - 9) > 6), np.abs(y - 0.9 * (x + 6)) + 9 * (np.abs(x + 9) > 6)]
        found = found + top * sum(d * np.exp(-((q / w) ** 2)) for q, d, w in zip(lines, (2.4, 1.8, 0.9, 0.8), (1.5, 1.4, 0.9, 0.9)))
        found = found + 1.1 * np.exp(-(((x - 1.5) / 3.2) ** 2)) * np.clip((z - 52) / 10, 0, 1) * np.clip((82 - z) / 8, 0, 1)
        found = found - 0.75 * np.clip(0.5 + neck(p) / 1.4, 0, 1) - 0.8 * np.exp(-((neck(p) - 1.4) / 1.6) ** 2)
        found = found - 0.45 * fine.humps(p, 26.0, 3, 2) - 0.30 * fine.humps(p, 8.0, 5, 2) * (z < 42)
        pit = np.sqrt(((p - np.float32((-15.2, -11.5, 93.5))) ** 2).sum(axis=1)) - 3.4 - 0.4 * np.sin(3 * np.arctan2(y + 11.5, x + 15.2))
        return np.maximum(less(found, pit, 0.5), 0.1 - z)

    whole = refined(cast(far, (-37, -34, 0), (37, 34, 96), 1.2), far, 28)
    v = lambda mesh: (mesh[0] * 1000).astype(np.float32)  # noqa: E731
    clay, glazed = parted(whole, neck(v(whole)))
    edge, glazed = parted(glazed, neck(v(glazed)) - 0.8)
    p = v(glazed)
    dipped = lambda p: np.linalg.norm(p - np.float32((14.5, 12.5, 88)), axis=1) - 11.6 - 1.2 * np.sin(4 * np.arctan2(p[:, 1] - 12.5, p[:, 0] - 14.5) + 1)  # noqa: E731
    cap, glazed = parted(glazed, dipped(p))
    p = v(glazed)
    pit, glazed = parted(glazed, np.linalg.norm(p - np.float32((-15.2, -11.5, 93.5)), axis=1) - 4.1)
    model = [*laid(clay, BISQUE), *laid(edge, real("grey_plaster", "6b4524", rough=0.18, wide=0.12, coat=0.7)), *laid(glazed, IVORY), *laid(pit, paint("17100b", rough=0.25, coat=0.6))]
    lifted = Skin(cap[0] + 0.00030 * np.clip(-dipped(v(cap)) / 1.3, 0, 1)[:, None] * cap.normals, cap[1], cap.uv, cap.normals)
    model += laid(lifted, GILT)
    # Gold along the cracks, as a broken bowl is mended
    rng, veins = np.random.default_rng(2), []
    for path in ([(60, 9, 82), (60, 7, 74), (60, 11, 68), (60, 5, 60), (60, 8, 53), (60, 3, 46)], [(60, 11, 68), (60, 17, 64), (60, 21, 57)], [(60, 5, 60), (60, -3, 57), (60, -7, 50), (60, -13, 47)]):
        line = finer(path, 1.6) + np.column_stack([np.zeros(len(finer(path, 1.6))), *rng.normal(0, 0.28, (2, len(finer(path, 1.6))))])
        at, n = struck(far, line, (-1.0, 0, 0), 0.02)
        thick = 0.00075 * (1 + 0.30 * np.sin(np.arange(len(at)) / 2.3) + rng.uniform(-0.15, 0.15, len(at))) * np.minimum(1, 0.35 + np.arange(len(at))[::-1] / 6)
        veins.append(strands([at], thick, n[None], 10))
    model.append(Part(join(*veins), GILT))
    return model


def _sunrise(q: np.ndarray):
    """A frozen drink, unrolled: the syrup has sunk in it, so it is red below and pale at the top, and full of grains of ice."""
    u, z = q.T
    at = np.column_stack([30 * np.cos(u / 95 * math.pi), 30 * np.sin(u / 95 * math.pi), z]).astype(np.float32)
    grain, sunk = fine.humps(at, 1.7, 5, 3), fine.humps(at * np.float32((1, 1, 0.40)), 17.0, 3, 5)
    t = np.clip(z / 98 + 0.20 * sunk * np.clip(4 * z / 98 * (1.15 - z / 98), 0, 1) + 0.03 * grain, 0, 1)
    colour = shade(t, "8a1420", "ab1f27", "c63a26", "d9652f", "e58a3a", "ecab55", "efc680", "f1ddb0")
    rng = np.random.default_rng(2)
    gap, which = cKDTree(np.column_stack([rng.uniform(-95, 95, 9000), rng.uniform(0, 98, 9000)])).query(q)
    ice = np.clip(1.4 - gap / rng.uniform(0.25, 1.0, 9000)[which], 0, 1)
    return colour + (rgb("f3dcc0") - colour) * (0.20 * ice + 0.05 * grain)[:, None], 0.12 * grain + 0.10 * ice, 0.34 - 0.10 * ice, 0.0


SUNRISE = imagined("sunrise", 0.190, 0.098, _sunrise, "d0602f", 7000.0, coat=0.35, glow=0.02)
ORANGE, PITH, PEEL = real("curly_teddy_natural", "b8611a", rough=0.24, wide=0.05, bump=0.6, coat=0.8), real("Paper003", "c2b086", rough=0.7, wide=0.1), real("leather_white", "a9571a", rough=0.38, wide=0.07, coat=0.3)
SLUSH = real("Snow006", "efd9a8", rough=0.42, wide=0.12, bump=1.2, coat=0.35)
SHADE = [real("Paper001", c, rough=0.75, wide=0.15) for c in ("8f3850", "b4697c", "c2bdae")]
BAMBOO = real("white_maple_veneer", "a78955", rough=0.6, wide=0.08)


@lean
def cocktail() -> Model:
    """Everything of glass and resin: a blown glass on a stem of opal, a frozen drink in layers, fruit, straws and a paper parasol."""
    foot = [(0.0, 0.0024), (0.0200, 0.0017), (0.0290, 0.0003), (0.0322, 0.0), (0.0332, 0.0009), (0.0322, 0.0024), (0.0205, 0.0050), (0.0108, 0.0085), (0.0070, 0.0135), (0.0058, 0.0205), (0.0067, 0.0290), (0.0098, 0.0362)]
    bowl = [(0.0178, 0.0445), (0.0262, 0.0555), (0.0314, 0.0670), (0.0325, 0.0775), (0.0306, 0.0915), (0.0274, 0.1050), (0.0264, 0.1130), (0.0272, 0.1270), (0.0287, 0.1450), (0.0300, 0.1572)]
    outer = smooth([*foot[3:], *bowl], 4)
    inner = [(r - 0.0021, z + 0.0002) for r, z in outer[::-1] if z > 0.0470] + [(0.0120, 0.0452), (0.0060, 0.0434), (0.0, 0.0430)]
    vessel = spun(np.vstack([foot[:3], outer, [(0.0301, 0.1580), (0.0293, 0.1585), (0.0284, 0.1581)], inner]), GLASS, 96, lambda a, r, z: 0.00012 * np.sin(3 * a + 40 * z) * (z > 0.05))
    fill = np.array(inner)[::-1]
    fill = np.maximum(fill[fill[:, 1] < 0.1405] - (0.0004, 0), 0)

    def drifts(a, r, z):
        p = polar(r, a, 0 * r)
        return np.where(z > 0.1412, 0.0011 * fine.humps(p.reshape(-1, 3), 0.011, 4).reshape(p.shape[:2]), 0.0)

    low, high = parted(vessel.mesh, vessel.mesh[0][:, 2] - 0.0385)
    model = [*laid(low, OPAL), *laid(high, GLASS), wrapped(finer(fill, 0.0025), SUNRISE)]
    model += laid(spun(finer([fill[-1], (fill[-1, 0] - 0.0006, 0.1420), (0.0190, 0.1432), (0.0100, 0.1438), (0.0, 0.1440)], 0.0021), SLUSH, 90, drifts).mesh, SLUSH)
    # A slice of orange on its rim
    def pulp(a, r, z):
        s = np.abs((a * 10 / math.tau + 0.10 * np.sin(3 * a)) % 1 - 0.5)
        return np.minimum(np.minimum((0.5 - s) * math.tau / 10 * r - 0.00035, 0.0143 - r - 0.0003 * np.sin(23 * a)), r - 0.0016)

    slice_ = spun(finer([(0.0, -0.0019), (0.0150, -0.0020), (0.0172, -0.0019), (0.0176, -0.0012), (0.0176, 0.0012), (0.0172, 0.0019), (0.0150, 0.0020), (0.0, 0.0019)], 0.0008), PEEL, 140, lambda a, r, z: np.where(r < 0.0149, 0.0005 * np.clip(pulp(a, r, z) / 0.0009, -0.4, 1), 0) + 0.00010 * np.sin(170 * a + 9 * np.sin(12 * a)) * (r < 0.0149))
    r, a = np.hypot(*slice_.mesh[0][:, :2].T), np.arctan2(slice_.mesh[0][:, 1], slice_.mesh[0][:, 0])
    pale, flesh = parted(slice_.mesh, pulp(a, r, 0))
    pith, peel = parted(pale, np.hypot(*pale[0][:, :2].T) - 0.0163)
    there = lambda model_: [Part(moved(p.mesh, (-0.0300, 0, 0.1565), 0.05, 0.12, math.pi / 2), p.colour) for p in model_]  # noqa: E731
    model += there([*laid(flesh, ORANGE), *laid(pith, PITH), *laid(peel, PEEL)])
    # Two straws of striped paper that bend
    for x, y, turn in ((-0.004, 0.005, 0.0), (-0.006, -0.004, 0.6)):
        path = finer(bent([(x, y, 0.070), (x - 0.0075, y, 0.164), (x - 0.0165, y * 1.2, 0.1835), (x - 0.0320, y * 1.4, 0.1905)], (0.010, 0.012), 8), 0.0009)
        far_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        ribbed = 0.0026 * (1 + 0.07 * np.sin(far_ / 0.0006) * np.exp(-(((far_ - 0.100) / 0.009) ** 2)))
        straw = strands([path], ribbed, (0, 1.0, 0.02), 16)
        twist = np.repeat(far_, 16) / 0.011 + np.tile(np.arange(16) / 16, len(path)) + turn
        model += fine.shaded(straw, 0.5 + 0.49 * np.sin(math.tau * twist), (real("Paper001", "bcb8ab", rough=0.6, wide=0.1, coat=0.3), real("Paper001", "1f6663", rough=0.6, wide=0.1, coat=0.3)))
    # The parasol: pleated paper on ribs of bamboo
    a = np.linspace(0, math.tau, 129)
    fold = np.abs(np.cos(4 * a))
    canopy = lambda r: polar(r * (1 - 0.045 * (1 - fold) * (r > 0.020)), a, 0.0065 - 0.0125 * (r / 0.024) ** 1.15 - 0.0016 * (1 - fold) * r / 0.024)  # noqa: E731
    lean = lambda mesh: moved(mesh, (0.0400, 0, 0.1780), 0.2, 0.42)  # noqa: E731
    for (low, high), k in (((0.0010, 0.0070), 0), ((0.0070, 0.0168), 1), ((0.0168, 0.0186), 2), ((0.0186, 0.0214), 0), ((0.0214, 0.0240), 1)):
        model.append(Part(lean(sheet(np.stack([canopy(np.full_like(a, r)) for r in np.linspace(low, high, 5)]), 0.00022)), SHADE[k]))
    ribs = [np.linspace((0.0008 * math.cos(t), 0.0008 * math.sin(t), 0.0058), (0.0232 * math.cos(t), 0.0232 * math.sin(t), -0.0064), 5) for t in np.arange(8) * math.tau / 8]
    stays = [np.linspace((0.0010 * math.cos(t), 0.0010 * math.sin(t), -0.0085), (0.0125 * math.cos(t), 0.0125 * math.sin(t), -0.0010), 4) for t in np.arange(8) * math.tau / 8]
    model.append(Part(lean(join(strands(ribs, 0.00045), strands(stays, 0.00035), tube([(0, 0, -0.0530), (0, 0, 0.0100)], 0.00085, 10), cylinder(0.0016, 0.0016, (0, 0, -0.0088), 14), cylinder(0.0013, 0.0011, (0, 0, 0.0072), 12))), BAMBOO))
    # Ice, and a cherry with its stem
    ice = [moved(fine.worn(block((0.0066,) * 3), 14, 9.0), at, yaw, lean_) for at, yaw, lean_ in (((0.008, 0.007, 0.1420), 0.5, 0.4), ((-0.007, -0.009, 0.1435), 1.1, 0.2))]
    model += [Part(m, paint("e6eef0", rough=0.03, clear=0.93)) for m in ice]
    fruit = turned([(0.0, -0.0068), (0.0030, -0.0062), (0.0056, -0.0038), (0.0068, 0.0), (0.0058, 0.0037), (0.0036, 0.0056), (0.0018, 0.0058), (0.0, 0.0050)], CHROME, (0.012, -0.011, 0.1475), (0.25, -0.2, 1.0), 32)
    model.append(Part(fruit.mesh, paint("4e0a10", rough=0.07, coat=1.0)))
    model.append(Part(tube(curve([(0.0133, -0.0121, 0.1525), (0.0142, -0.0125, 0.1590), (0.0170, -0.0150, 0.1680), (0.0215, -0.0190, 0.1740)], 14), [0.0004] * 12 + [0.0006, 0.0008], 8), paint("4a3a1a", rough=0.6)))
    return model


IRON = real("Metal028", "2b2a29", rough=0.42, wide=0.15)  # wire that was glowed, and is black from it


def wound(a, b, radius: float, wire: float) -> np.ndarray:
    """The line of a thin wire wound tightly around something straight, from one place to another."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    turns = max(1, int(np.linalg.norm(b - a) / (2.15 * wire)))
    t, along = np.linspace(0, 1, 14 * turns + 1), (b - a) / np.linalg.norm(b - a)
    side = np.cross(along, (0.3, 0.2, 0.93))
    side /= np.linalg.norm(side)
    return a + (b - a) * t[:, None] + radius * (np.cos(math.tau * turns * t)[:, None] * side + np.sin(math.tau * turns * t)[:, None] * np.cross(along, side))


def plaque(at, wide=0.011, high=0.0032) -> Model:
    """The small plate of brass with a title that a museum puts on a base, facing +x."""
    x, y, z = at
    letters = [block((0.00003, wide * w, high * 0.055), (x + 0.00062, y + wide * o, z + high * u)) for w, o, u in ((0.62, 0.0, 0.42), (0.30, 0.42, -0.10), (0.34, -0.36, -0.10), (0.46, 0.0, -0.55))]
    pins = [Part(many(screw(0.0007, 0.0004, 10), [(x + 0.0006, y + s * wide * 0.90, z) for s in (1, -1)], [(1.0, 0, 0)] * 2), BRASS)]
    return [Part(moved(rounded_block((wide, high, 0.0006), 0.0004), (x, y, z), math.pi / 2, 0, math.pi / 2), BRASS), Part(join(*letters), paint("20180c", rough=0.7)), *pins]


def plinth(half, at=(0, 0, 0), stone: Paint = STATUARY, seed=0, cell=2.2) -> Model:
    """A slab of stone with worn edges and a few small chips, in millimetres. It stands on z = 0."""
    x, y, z = half

    def far(p):
        chips = np.clip(fine.humps(p, 9.0, 31 + seed, 3) - 0.52, 0, 1) * 5.0
        return slab(p, (at[0], at[1], z), (x, y, z), 1.0) + chips * np.clip(1 - _edge(p - np.float32((at[0], at[1], z)), half) / 2.5, 0, 1)

    return quarried(refined(refined(cast(far, (at[0] - x, at[1] - y, 0), (at[0] + x, at[1] + y, 2 * z), cell), far, 12), far, 16), stone, seed)


def _edge(p: np.ndarray, half) -> np.ndarray:
    """How far places on a block are from its closest edge."""
    q = np.sort(np.float32(half) - np.abs(p), axis=1)
    return q[:, 1]


@lean
def wire_figure() -> Model:
    """A dancer bent from one roll of black wire, in a skirt of lacquered wire, with gilded bells in her hands."""
    rng = np.random.default_rng(6)
    mm = lambda *points: np.array(points, dtype=float) / 1000  # noqa: E731

    def shaky(p, much=0.25):  # bent by hand
        t = np.linspace(0, 1, len(p))
        return p + sum(rng.normal(0, much / 1000 / k, 3) * np.sin(math.pi * k * t + rng.uniform(0, 6))[:, None] for k in (2, 3, 5, 8))

    hip, neck = mm((0, 0, 112))[0], mm((4, 0, 168))[0]
    leg = shaky(curve(mm((0, 0, 14), (4, 1, 34), (9.5, 2, 60), (7, 1, 86), (0, 0, 112)), 60), 0.15)
    twist, along = np.linspace(0, 7 * math.tau, 60), np.gradient(leg, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.cross(along, (0, 1.0, 0))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    twined = [leg + 0.0016 * (np.cos(twist + p)[:, None] * side + np.sin(twist + p)[:, None] * np.cross(along, side)) for p in (0, math.pi)]
    foot = shaky(curve(mm((1.2, 0.8, 16), (-3, 5, 13.9), (4, 8.5, 13.7), (15, 6, 13.7), (20, 0.5, 13.7), (14, -5.5, 13.7), (4, -7, 13.7), (-3, -4, 13.9), (1.0, -0.8, 16)), 60), 0.08)
    thick = [(p, 0.0019) for p in (*twined, foot)]
    thick.append((shaky(curve([hip + mm((3, 0, 1))[0], *mm((-16, 0, 113), (-36, 0, 118.5), (-55, 0, 131), (-72, 0, 143.5), (-82, 0, 149), (-86.5, 0, 148), (-85.5, 0, 144.5), (-81, 0, 145))], 70)), 0.0021))
    for s in (1, -1):
        thick.append((shaky(curve([hip, *mm((0.5, s * 8, 122), (1, s * 13.5, 138), (2.5, s * 10, 154)), neck], 44)), 0.0021))
    arms = [mm((2, 1, 161), (14, 6, 159.5), (34, 8.5, 157.5), (48, 7.5, 166), (62.5, 6, 180.5)), mm((2, -1, 161), (-12, -6, 163.5), (-30, -10.5, 169.5), (-42, -9.5, 183), (-52, -8, 195.5))]
    ends = [mm((66, 6, 184))[0], mm((-54, -8, 198))[0]]
    for path, end in zip(arms, ends):
        way = (end - path[-2]) / np.linalg.norm(end - path[-2])
        thick.append((shaky(curve([*path, end + way * 0.0065], 50), 0.18), 0.0020))
    thick.append((curve([neck, *mm((4, 0.3, 172), (4, 0, 177))], 8), 0.0026))
    model = [Part(join(*(strands([p], r, (0.21, 0.93, 0.13), 10) for p, r in thick)), IRON)]
    # A cage for a head, with a face in it
    middle, big = mm((4, 0, 196))[0], 0.0201
    a = np.linspace(0, math.tau, 65)
    hoops = [polar(big, a, 0.0), *(np.column_stack([big * np.cos(a) * math.cos(t), big * np.cos(a) * math.sin(t), big * np.sin(a)]) for t in (0.03, math.pi / 2 - 0.02, math.pi / 4 + 0.03, 3 * math.pi / 4))]
    hoops = [middle + h * (1 + 0.012 * np.sin(2 * a + k))[:, None] for k, h in enumerate(hoops)]
    on = lambda y, z, out=0.0: np.column_stack([np.sqrt(np.maximum(big**2 - (np.asarray(y) / 1000) ** 2 - (np.asarray(z) / 1000) ** 2, 0)) + out, np.asarray(y) / 1000, np.asarray(z) / 1000]) + middle  # noqa: E731
    t = np.linspace(0, 1, 60)
    face = [on(s * 7.6 + (0.6 + 3.4 * t) * np.cos(2.3 * math.tau * t * s), 4.6 + (0.6 + 3.4 * t) * np.sin(2.3 * math.tau * t * s)) for s in (1, -1)]
    face += [on(*curve([(1.2, 9.5), (1.0, 3), (2.0, -3.5), (0.2, -5.2), (-1.8, -3.6)], 30).T, np.interp(np.linspace(0, 1, 30), [0, 0.6, 1], [0, 0.0016, 0])), on(*curve([(-6.5, -7.6), (-3.2, -10.2), (0, -9.2), (3.2, -10.2), (6.5, -7.6), (3.0, -11.6), (-3.0, -11.8), (-6.5, -7.6)], 60).T)]
    model.append(Part(join(*(strands([h], 0.0018, (0.31, 0.22, 0.93), 9) for h in hoops), *(strands([p], 0.0010, (1.0, 0.1, 0.1), 8) for p in face)), IRON))
    # Thin wire holds together what crosses, and the skirt with its spokes
    ties = [wound(hip - (0.0, 0, 0.0045), hip + (0, 0, 0.0040), 0.0047, 0.0009), wound(neck - (0, 0, 0.0035), neck + (0, 0, 0.0035), 0.0040, 0.0009), wound(*mm((2, 0, 158.0), (2, 0, 163.6)), 0.0046, 0.0009), wound(middle + (0, 0, big - 0.0006), middle + (0, 0, big + 0.0024), 0.0024, 0.0008), wound(middle - (0, 0, big + 0.0030), middle - (0, 0, big - 0.0010), 0.0032, 0.0008)]
    a = np.linspace(0, 4.5 * math.tau, 190)
    u = a / a[-1]
    coil = polar(np.interp(u, [0, 0.03, 1], [0.0058, 0.0110, 0.0398]) * (1 + 0.018 * np.sin(2.3 * a) + 0.012 * np.sin(0.9 * a + 1)), a, np.interp(u, [0, 1], [0.1262, 0.0965]) + 0.0009 * np.sin(1.7 * a))
    spokes = [np.column_stack([np.linspace(0.004, 0.0405, 12) * math.cos(b), np.linspace(0.004, 0.0405, 12) * math.sin(b), np.interp(np.linspace(0, 1, 12), [0, 0.2, 1], [0.1290, 0.1278, 0.0990])]) for b in np.arange(6) * math.tau / 6 + 0.3]
    model += [Part(join(*(strands([p], 0.0009, (0.21, 0.93, 0.13), 7) for p in ties), strands(spokes, 0.0007)), IRON), Part(strands([coil], 0.0017, (0, 0, 1.0), 10), lacquer("8a1c17", 0.26, 0.5))]
    # Bells of gold: two halves with a seam, and a slot
    b = np.linspace(-math.pi / 2, math.pi / 2, 31)
    bell = np.column_stack([0.0056 * np.cos(b) + 0.0006 * np.exp(-((b / 0.07) ** 2)) - 0.0003 * np.exp(-(((np.abs(b) - 0.55) / 0.06) ** 2)), 0.0056 * np.sin(b)])
    bell[[0, -1], 0] = 0
    for path, end in zip(arms, ends):
        way = (end - path[-2]) / np.linalg.norm(end - path[-2])
        model += [turned(bell, JEWEL, end, way, 40), Part(moved(ball(0.0009, end + way * 0.0066, 8)), IRON)]
    # It is held on its marble with two staples
    base = plinth((36, 30, 6), seed=1)
    staples = [strands([mm((x, -9, 11), (x, -9, 14.6), (x, -8.2, 15.8), (x, -4.0, 15.9), (x, -3.2, 15.0), (x, -3.2, 11)) * (1, s, 1)], 0.0007) for x, s in ((8.0, 1), (6.5, -1))]
    return [*model, *base, Part(join(*staples), STEEL), *plaque((0.0360, 0, 0.0062))]


SCALY = [real("Metal048C", c, rough=0.26, metal=0.0, wide=0.12, coat=0.5) for c in ("c2410f", "dd5f16", "ea7f24", "f0a850", "f2dcae")]
WATER = paint("e8f1f0", rough=0.01, clear=0.97)
PEBBLES = [real("Marble021", "e6e0d2", rough=0.35, wide=0.05), real("rock_surface", "8c8780", rough=0.45, wide=0.06), real("Marble020", "c79aa0", rough=0.35, wide=0.05), real("sandstone_cracks", "cfa676", rough=0.5, wide=0.06)]
WEED = [real("leather_white", c, rough=0.42, wide=0.08, coat=0.2) for c in ("4d7230", "6c8a38")]


def fin(roots, tips, rays: int, bend, thick=0.00022) -> tuple[Mesh, list[np.ndarray]]:
    """Skin between rays that run from places on a body to a ragged edge: the skin, and the lines of its rays."""
    u, t = np.linspace(0, 1, 2 * rays + 1), np.linspace(0, 1, 9)
    a, b = (np.column_stack([np.interp(u, np.linspace(0, 1, len(p)), np.asarray(p, dtype=float)[:, k]) for k in range(3)]) if len(p) < 4 else curve(p, len(u)) for p in (roots, tips))
    a, b = a / 1000, b / 1000
    long = 1 - 0.06 * (np.arange(len(u)) % 2)
    grid = np.stack([a + (b - a) * long[:, None] * s + np.asarray(bend, dtype=float) / 1000 * (math.sin(math.pi * s) + 0.35 * np.sin(9 * u + 5 * s)[:, None] * s) for s in t])
    return sheet(grid, thick), [grid[:, k] for k in range(0, len(u), 2)]


@lean
def goldfish() -> Model:
    """A bowl blown by hand, with a goldfish of enamelled gold in clear water of glass."""
    rng = np.random.default_rng(3)
    outer = smooth([(0.0365, 0.0004), (0.0410, 0.0036), (0.0475, 0.0110), (0.0532, 0.0210), (0.0575, 0.0340), (0.0586, 0.0460), (0.0568, 0.0590), (0.0508, 0.0745), (0.0425, 0.0855), (0.0360, 0.0918), (0.0333, 0.0970), (0.0324, 0.1045), (0.0328, 0.1115)], 4)
    inner = np.array([(r - np.interp(z, [0, 0.02, 0.1], [0.0040, 0.0025, 0.0022]), z + 0.0002) for r, z in outer[::-1] if z > 0.0055])
    dry = inner[inner[:, 1] > 0.0752]  # below that the bowl and its water are one, so that light is not caught between them
    model = [spun(np.vstack([[(0.0, 0.0016), (0.0290, 0.0010), (0.0335, 0.0001), (0.0352, 0.0)], outer, [(0.0340, 0.1150), (0.0352, 0.1172), (0.0350, 0.1186), (0.0334, 0.1190), (0.0316, 0.1176), (0.0306, 0.1140)], dry, [(dry[-1, 0] - 0.0004, 0.0743), (dry[-1, 0] - 0.0018, 0.0739), (0.0400, 0.0738), (0.0200, 0.0738), (0.0, 0.0738)]]), WATER, 96,
                  lambda a, r, z: np.where((r < dry[-1, 0] - 0.001) & (np.abs(z - 0.0739) < 0.0004), 0.00018 * np.sin(4 * a + 130 * r) * np.clip(r / 0.004, 0, 1), 0.00016 * np.sin(3 * a + 60 * z) + 0.0001 * np.sin(5 * a - 90 * z)))]

    def far(p):
        x, y, z = p.T
        found = lumps(p, [((7, 0, 46), (18.5, 8.4, 12.6)), ((19.5, 0, 46.2), (8.6, 6.4, 8.2)), ((-7, 0, 47), (13, 5.0, 7.4)), ((27.0, 0, 45.4), (2.6, 2.6, 2.4))], [((-6, 0, 47.2), (-18, 0, 47.6), 4.8, 2.9)], 1.8)
        row = z / 2.7
        shift = np.where(np.floor(row) % 2 == 0, 0.0, 0.5)
        u, w = (x / 3.0 + shift) % 1 - 0.5, row % 1 - 0.5
        scales = np.clip((13.5 - x) / 3, 0, 1) * np.clip((x + 20) / 5, 0, 1)
        found = found - 0.34 * scales * (np.maximum(0, 1 - (1.9 * w) ** 2) * (0.5 - u))
        gill = np.abs(np.hypot(x - 21.5, z - 46.0) - 8.6)
        found = found + 0.6 * np.exp(-((gill / 0.8) ** 2)) * (x < 19) * (np.abs(z - 45) < 8)
        found = found + 0.9 * np.exp(-(((z - 44.8) / 0.7) ** 2)) * np.clip((x - 25.5) / 1.5, 0, 1)
        eye = np.sqrt((x - 20.8) ** 2 + (np.abs(y) - 5.6) ** 2 + (z - 48.8) ** 2)
        return found + 0.8 * np.exp(-(((eye - 3.4) / 0.6) ** 2)) + 1.6 * np.exp(-((eye / 2.6) ** 4))

    body = refined(cast(far, (-20, -10, 32), (31, 10, 60), 0.85), far, 24)
    v = body[0] * 1000
    pale = 0.55 - (v[:, 2] - 45) / 15 + 0.35 * fine.humps(v, 14.0, 8, 3) - 0.25 * np.clip((v[:, 0] - 14) / 10, 0, 1)
    rest = Skin(body[0], body[1], np.column_stack([pale, pale]), body.normals)
    for k, colour in enumerate(SCALY):
        some, rest = parted(rest, rest.uv[:, 1] - (0.18 + 0.24 * k)) if k < 4 else (rest, None)
        model += laid(some, colour)
        if rest is None:
            break
    for s in (1, -1):
        at, out = np.array([0.0208, s * 0.0053, 0.0488]), (0.15, s * 1.0, 0.05)
        model += [turned([(0.0, -0.0012), (0.0029, -0.0010), (0.0030, 0.0), (0.0022, 0.0013), (0.0, 0.0018)], real("Metal048C", "e8c06a", rough=0.2, metal=0.3, coat=0.8), at, out, 28), Part(turned([(0.0, 0.0012), (0.0017, 0.0013), (0.0016, 0.0019), (0.0, 0.0023)], JEWEL, at, out, 20).mesh, paint("070606", rough=0.03, coat=1.0))]
    skins, rays = [], []
    for roots, tips, count, bend in (
        ([(-16, 0, 45.2), (-17.5, 0, 47.5), (-16, 0, 50)], [(-33, 1, 31.5), (-37.5, 2, 37), (-34.5, 1, 43), (-29, 0, 47.5), (-34, -1, 52.5), (-37.5, -2, 58.5), (-33, -1, 64)], 15, (0, 3.2, 0)),
        ([(13, 0, 57.0), (4, 0, 57.4), (-7, 0, 53.0)], [(9, 0, 66.5), (0, 1.0, 67.5), (-9, 1.0, 63.5), (-15, 0, 56.5)], 10, (0, 1.2, 0)),
        ([(4, 0, 34.4), (-1, 0, 35.4), (-6, 0, 38.0)], [(0, 1.0, 26.5), (-6.5, 1.5, 27.0), (-11, 0, 31.5), (-12, 0, 36)], 6, (0, 1.4, 0)),
        *(([(12.5, s * 7.0, 42.5), (11.5, s * 7.4, 40.5), (10.5, s * 7.2, 38.5)], [(3, s * 15.0, 43.0), (0.5, s * 15.5, 37.5), (3, s * 13.0, 32.0), (6.5, s * 9.5, 31.5)], 7, (0, s * 0.8, -0.8)) for s in (1, -1)),
    ):
        some, lines = fin(roots, tips, count, bend)
        skins.append(some)
        rays += [Part(strands([line], np.linspace(0.00030, 0.00010, len(line)), (0, 1.0, 0.1), 5), SCALY[2]) for line in lines]
    model += [Part(join(*skins), real("Metal048C", "ee9038", rough=0.3, metal=0.0, wide=0.1, coat=0.4)), Part(join(*(p.mesh for p in rays)), SCALY[2])]
    # Gravel, and a plant that grows out of it
    v, f = fine.globe(2)
    heaps: list[list[Mesh]] = [[] for _ in PEBBLES]
    model.append(Part(cylinder(0.0330, 0.0016, (0, 0, 0.0076), 40, 0.0380), PEBBLES[1]))
    for k in range(560):
        a, r = rng.uniform(0, math.tau), 0.0400 * math.sqrt(rng.uniform())
        size = rng.uniform(0.0011, 0.0025) * rng.uniform(0.7, 1.15, 3)
        at = polar(r, a, 0.0088 + 0.09 * r + rng.uniform(0, 0.0028) + 0.0014 * math.cos(2 * a))
        heaps[int(rng.choice(4, p=(0.38, 0.22, 0.22, 0.18)))].append(moved((v * size * (1 + 0.10 * fine.humps(v + k, 0.9, 2, 2))[:, None], f), at, *rng.uniform(0, 6, 3)))
    model += [Part(join(*some), colour) for some, colour in zip(heaps, PEBBLES)]
    leaves: list[list[Mesh]] = [[], []]
    for k in range(11):
        x, y = ((-0.014, 0.024), (-0.022, 0.018), (0.012, -0.027))[k % 3]
        x, y, tall, way = x + rng.uniform(-0.003, 0.003), y + rng.uniform(-0.003, 0.003), rng.uniform(0.036, 0.057), rng.uniform(0, math.tau)
        path = curve([(x, y, 0.009), (x + 0.003 * math.cos(way), y + 0.003 * math.sin(way), 0.009 + 0.4 * tall), (x - 0.002 * math.cos(way + 1), y - 0.002 * math.sin(way + 1), 0.009 + 0.75 * tall), (x + 0.005 * math.cos(way + 2), y + 0.005 * math.sin(way + 2), 0.009 + tall)], 16)
        t = np.linspace(0, 1, 16)
        leaves[k % 2].append(rail(path, (math.cos(way), math.sin(way), 0.0), 0.0034 * np.sqrt(np.clip(1.02 - t**3, 0.03, 1)), 0.00050, 8, 1.0))
    return grounded([*model, *(Part(join(*some), colour) for some, colour in zip(leaves, WEED))])


FLESH = [real("used_lacquer", c, rough=0.17, wide=0.16, coat=0.85) for c in ("ab6f77", "a0616c", "90505d", "803f4e", "6b3140", "552532")]
ACETATE = real("Plastic012A", "121112", rough=0.10, wide=0.2, coat=0.9)


def meander(p: np.ndarray, long: float, seed: int, count=26) -> np.ndarray:
    """A field whose zeros wind through space at an even distance from each other, as the folds of a brain do."""
    rng = np.random.default_rng(seed)
    way = rng.normal(size=(count, 3))
    way *= math.tau / long / np.linalg.norm(way, axis=1, keepdims=True) * rng.uniform(0.92, 1.08, (count, 1))
    total = np.zeros(len(p), dtype=np.float32)
    for w, phase in zip(way.astype(np.float32), rng.uniform(0, math.tau, count)):
        total += np.cos(p @ w + np.float32(phase))
    return total / math.sqrt(count / 2)


@lean
def cool_brain() -> Model:
    """Modelled in porcelain and glazed in rose, which has gathered in its folds. The sun glasses are real ones."""
    def far(p):
        x, y, z = p.T
        halves = lumps(p, [((0, 13.4 * s, 47), (41, 18.4, 30)) for s in (1, -1)], (), 0.9)
        halves = halves + 3.0 * np.exp(-((y / 2.3) ** 2)) * np.clip((z - 24) / 6, 0, 1)
        field = np.where(y > 0, meander(p, 15.5, 4), meander(p, 15.5, 9))
        halves = halves + (1.75 * np.exp(-((field / 0.52) ** 2)) - 0.6) * np.clip((z - 14) / 8, 0, 1) * np.clip(np.abs(y) / 3.0 - 0.3, 0, 1)
        behind = lumps(p, [((-25, 0, 26), (18.5, 22.5, 13.5))], (), 1.0) + 0.75 * np.sin(2.1 * z + 0.6 * np.sin(y / 4)) + 1.6 * np.exp(-((y / 1.6) ** 2))
        stem = lumps(p, (), [((-9, 0, 30), (-7, 0, 13.0), 9.5, 8.2)], 1.0) + 0.35 * np.sin(6 * np.arctan2(y, x + 8))
        return blended([halves, behind, stem], 1.4)

    whole = refined(cast(far, (-46, -36, 12), (44, 36, 80), 1.2), far, 34)
    model = aged(whole, FLESH, (0.010, 0.040, 0.075, 0.115, 0.165))
    model.append(turned(lined([(0.0, 0.0012), (0.0240, 0.0010), (0.0258, 0.0), (0.0264, 0.0010), (0.0262, 0.0030), (0.0246, 0.0044), (0.0190, 0.0056), (0.0135, 0.0082), (0.0112, 0.0118), (0.0108, 0.0150), (0.0100, 0.0162), (0.0, 0.0164)], 0.0010, 0.0010), TEAL, sides=80))
    # Glasses: a frame milled from a thick sheet, dark panes, hinges and rivets of metal
    pane = outlined(softened([(4.4, 58.0), (28.6, 60.0), (28.0, 48.5), (23.0, 42.6), (11.5, 42.4), (5.4, 48.0)], 2.2), 0.3)
    brow = outlined(rounded([(-3.6, 54.0), (3.6, 54.0), (4.6, 59.4), (0.0, 58.6), (-4.6, 59.4)], 1.6, 8), 0.3)
    wing = outlined(rounded([(26.0, 53.5), (31.4, 54.0), (33.6, 60.8), (25.0, 61.8)], 2.4, 10), 0.3)
    bow_ = lambda y: 43.6 - 0.0052 * y * y  # noqa: E731

    def frame(p):
        x, y, z = p.T
        q = np.abs(y)
        glass = pane(q, z)
        flat = blended([glass - 2.9, brow(y, z), wing(q, z)], 0.7)
        return less(cut_out(flat, x - bow_(y), 1.75, 0.8), glass, 0.35)

    model += laid(refined(refined(cast(frame, (35, -35, 38), (47, 35, 64), 0.9), frame, 25), frame, 25), ACETATE)
    y, z = np.meshgrid(np.linspace(4, 29, 18), np.linspace(42.5, 60.5, 14), indexing="ij")
    lens = pane(y, z) < 1.2
    for s in (1, -1):
        v, f = fine.net(np.stack([bow_(y) + 0.4 - 0.0035 * ((y - 16.5) ** 2 + (z - 51) ** 2), s * y, z], axis=2) / 1000)
        f = f[lens.ravel()[f].all(axis=1)]
        model.append(Part(join((v, f), (v - (0.0008, 0, 0), f[:, ::-1])), paint("17100c", rough=0.03, coat=1.0)))
        path = curve([(0.0398, s * 0.0318, 0.0570), (0.0340, s * 0.0338, 0.0570), (0.0180, s * 0.0345, 0.0564), (-0.0060, s * 0.0344, 0.0548), (-0.0170, s * 0.0338, 0.0520), (-0.0260, s * 0.0322, 0.0440)], 40)
        model.append(Part(rail(path, (0, 0, 1.0), np.interp(np.linspace(0, 1, 40), [0, 0.1, 0.6, 1], [0.0052, 0.0046, 0.0032, 0.0040]), 0.0019, 14), ACETATE))
        rivets = many(ball((0.0006, 0.0006, 0.0003), sides=10), [(bow_(30.4) / 1000 + 0.0017, s * y_, 0.0578) for y_ in (0.0296, 0.0315)], [(1.0, s * 0.3, 0)] * 2)
        hinge = [cylinder(0.0009, 0.0009, (0.0378, s * 0.0312, 0.0570 + z_), 10) for z_ in (-0.0019, 0.0, 0.0019)]
        model += [Part(rivets, NICKEL), Part(join(*hinge), BRASS)]
    return model


HOLES = [bubbles((-58, -16, 4), (58, 16, 114), wide, seed, share, sizes) for wide, seed, share, sizes in ((11.0, 3, 0.9, (0.12, 0.42)), (5.0, 4, 1.0, (0.12, 0.44)))]


def _pitted(p: np.ndarray) -> np.ndarray:
    """How far places in a slice of bread are outside of the holes in its crumb, which are not quite round."""
    q = p + np.stack([1.1 * fine.humps(p + 50 * k, 5.0, 20 + k, 2) for k in range(3)], axis=1)
    return np.min([hole(q) for hole in HOLES], axis=0)


def _browned(q: np.ndarray):
    """The face of the slice: pale crumb with fine pores, toasted most near its crust and where it stands out, and burnt in the shape of a smile."""
    x, z = q.T
    p = np.column_stack([x, np.full(len(q), 11.0), z]).astype(np.float32)
    small = [bubbles((-60, 9, 0), (60, 13, 118), wide, seed, 1.6, (0.14, 0.48))(p) for wide, seed in ((2.2, 5), (1.1, 6))]
    hole, tiny = _pitted(p), np.minimum(small[0], small[1] + 0.05)
    edge = np.clip(1 + np.maximum(np.maximum(np.abs(x) - 45.5 + 3 * (z < 66), z - 107), 11 - z) / 16, 0, 1)
    t = np.radians(np.linspace(206, 334, 60))
    smile = cKDTree(np.column_stack([24 * np.cos(t), 63 + 25 * np.sin(t)])).query(q)[0] - 2.4 * fine.humps(p, 7.0, 31, 3)
    eyes = np.hypot(np.abs(x) - 17, (z - 73.0) * 0.72) - 1.6 * fine.humps(p, 6.0, 32, 3)
    burnt = np.clip(1.25 - np.minimum(smile / 3.4, (eyes - 2.6) / 2.6), 0, 1)
    brown = 0.33 + 0.16 * fine.humps(p, 30.0, 33, 3) + 0.08 * fine.humps(p, 3.0, 34, 3) + 0.34 * edge**2
    brown = np.maximum(brown, brown * 0.4 + 0.72 * burnt) - 0.22 * np.clip(-hole / 1.5, 0, 1) - 0.10 * np.clip(-tiny / 0.3, 0, 1) + 0.09 * np.exp(-((tiny / 0.25) ** 2))
    colour = shade(np.clip(brown, 0, 1), "d2bb8c", "c4a067", "ab7a3d", "85521f", "54300f", "2c170a", "1a0e07")
    return colour * (1 + 0.06 * fine.humps(p, 1.2, 35, 2))[:, None], 0.45 * np.clip(tiny / 0.5, -1.0, 0.3) + 0.10 * fine.humps(p, 0.9, 36, 2), 0.86 - 0.20 * burnt, 0.0


def _baked(q: np.ndarray):
    """The crust, unrolled: around the slice to the right, with its top in the middle, and across it upwards. Darkest where the loaf rose
    above its tin, pale along the cuts, blistered, with fine cracks and a little flour."""
    turn, y = q[:, 0] / 340 * math.tau, q[:, 1] - 15
    at = np.column_stack([54 * np.sin(turn), y, 54 * np.cos(turn)]).astype(np.float32)
    wide, small = fine.humps(at, 26.0, 41, 3), fine.humps(at, 3.4, 42, 3)
    crack = np.abs(fine.humps(at * np.float32((1, 0.7, 1)), 7.0, 43, 3)) / 0.055 + 0.8 * np.clip(0.2 - fine.humps(at, 18.0, 44, 2), 0, 1) * 5
    pore = np.minimum(*(bubbles((-60, -18, -60), (60, 18, 60), wide_, seed, 0.9, (0.12, 0.42))(at) for wide_, seed in ((3.4, 45), (1.7, 46))))
    brown = 0.50 + 0.20 * np.clip(np.cos(turn) * 1.5, -0.6, 1) + 0.22 * wide + 0.12 * small - 0.26 * np.clip((np.abs(y) - 7.5) / 4, 0, 1)
    brown = brown - 0.22 * np.exp(-(crack**2)) + 0.20 * np.clip(-pore / 0.4, 0, 1)
    colour = shade(np.clip(brown, 0, 1), "c39a62", "a87440", "855026", "633717", "44240f", "2a1509")
    flour = 0.30 * np.clip(fine.humps(at, 12.0, 47, 3) - 0.10, 0, 0.6) * np.clip(0.6 + fine.humps(at, 0.9, 48, 2), 0, 1)
    colour = colour + (rgb("cdb995") - colour) * flour[:, None]
    return colour * (1 + 0.10 * fine.humps(at, 0.8, 49, 2))[:, None], 0.30 * small + 0.22 * fine.humps(at, 1.3, 50, 2) - 0.25 * np.exp(-(crack**2)) + 0.5 * np.clip(pore / 0.5, -1, 0), 0.62 - 0.12 * np.clip(brown, 0, 1) + 0.6 * flour, 0.0


TOASTED = imagined("toast", 0.112, 0.112, _browned, "a9793f", 11000.0)
CRUST = imagined("crust", 0.340, 0.030, _baked, "6f4421", 6500.0, coat=0.12)
BUTTER = real("Paper005", "c6a24e", rough=0.22, wide=0.10, bump=0.3, coat=0.6)


@lean
def toast() -> Model:
    """A slice of toast cast in resin and painted: pores, a burnt smile on both sides, and butter that melts. In a rack of steel."""
    outline = [(-43.7, 11.5), (43.7, 11.5), (45.5, 40), (45.0, 66), (50.5, 74), (51.6, 86), (47.0, 98), (35.0, 105.5), (18.0, 107.8), (0, 107.0), (-17.0, 108.2), (-35.0, 105.0), (-47.5, 97.5), (-51.2, 85), (-50.2, 73.5), (-45.2, 66), (-45.8, 40)]
    side = outlined(rounded(outline, 5.0))

    def far(p):
        x, y, z = p.T
        edge = side(x, z)
        half = 11.3 - 0.8 * np.clip(-edge / 9, 0, 1) + 0.4 * fine.humps(p * np.float32((1, 0.2, 1)), 26.0, 5, 2)
        found = cut_out(edge + 0.7 * fine.humps(p, 15.0, 9, 3), y, half, 2.4)
        inside = np.clip(-edge / 4 - 0.5, 0, 1)
        hole = np.where(inside * (np.abs(y) > 5), _pitted(p), 5.0)
        return np.maximum(less(found, np.maximum(hole, 7.2 - np.abs(y)), 0.3), 10.2 - z)

    whole = refined(cast(far, (-54, -14, 9), (54, 14, 110), 1.45), far, 30)
    crust, crumb = parted(whole, -side(*whole[0][:, [0, 2]].T * 1000) - 1.6 - 5.0 * np.clip(10.0 - np.abs(whole[0][:, 1] * 1000), 0, 1) * (side(*whole[0][:, [0, 2]].T * 1000) > -5) + 0.5 * fine.humps(whole[0], 0.006, 3, 2))
    model = [Part(Skin(crust[0], crust[1], np.column_stack([np.arctan2(crust[0][:, 0], crust[0][:, 2] - 0.060) / math.tau, crust[0][:, 1] / 0.030]) + 0.5, crust.normals), CRUST), *flat_on(crumb, TOASTED, 0.112, 0.112)]
    # Butter: a pat that has begun to melt, and what ran down
    def soft(p):
        x, y, z = p.T
        pat = slab(p, (15.0, 0.6, 113.4), (11.5, 9.0, 4.0), 2.2) + 0.03 * (x - 15) + 0.4 * fine.humps(p, 9.0, 4, 2)
        pool = lumps(p, [((15, 0.5, 107.4), (17.0, 11.4, 3.4)), ((24, 11.6, 106), (5.0, 2.2, 3.6)), ((8, -11.6, 105.5), (4.4, 2.0, 3.6))], [((24, 12.3, 106), (23.4, 12.6, 95.0), 2.5, 1.8), ((23.4, 12.6, 95), (23.4, 12.7, 91.5), 2.0, 2.5), ((8, -12.2, 105), (8.6, -12.4, 97.5), 2.2, 2.2)], 2.4)
        return blended([pat, pool], 1.6)

    model += laid(refined(cast(soft, (-6, -16, 86), (36, 17, 121), 1.15), soft, 24), BUTTER)
    # The rack: a plate with rolled edges on rubber feet, two bent wires on each side
    plate = refined(cast(lambda p: slab(p, (0, 0, 6.2), (49.5, 25.5, 4.6), 3.0), (-50, -26, 1), (50, 26, 11), 2.0), lambda p: slab(p, (0, 0, 6.2), (49.5, 25.5, 4.6), 3.0), 14)
    model += laid(plate, STEEL)
    bars = [bent([(-0.038, s * 0.0155, 0.0095), (-0.038, s * 0.0155, 0.0178), (0.038, s * 0.0155, 0.0178), (0.038, s * 0.0155, 0.0095)], 0.0035, 5) for s in (1, -1)]
    sockets = [(x, s * 0.0155, 0.0106) for x in (0.038, -0.038) for s in (1, -1)]
    model += [Part(join(*(tube(b, 0.0017, 14) for b in bars), many(ring(0.0024, 0.0006, sides=20), sockets, [(0, 0, 1.0)] * 4), many(screw(0.0022, 0.0009, 16), [(x, y, 0.0107) for x in (0.044, -0.044) for y in (0.0205, -0.0205)], [(0, 0, 1.0)] * 4, [0.3, 1.1, 2.2, 0.8])), CHROME)]
    return [*model, Part(join(*(cylinder(0.0042, 0.0012, (x, y, 0.0012), 20) for x in (0.040, -0.040) for y in (0.017, -0.017))), RUBBER)]


def _ripe(q: np.ndarray):
    """The skin of a ripe banana, unrolled: around it to the right, along it upwards. Green at its ends, brown where its edges were rubbed, freckled."""
    turn, t = q[:, 0] / 60 * math.pi, q[:, 1] / 190 * 1.86 - 0.93
    at = np.column_stack([19.1 * np.cos(turn), 19.1 * np.sin(turn), q[:, 1]]).astype(np.float32)
    ridge = np.cos(5 * (turn + 0.10 * np.sin(3 * t))) - 0.35 * np.cos(10 * turn)
    fibre, end = fine.humps(at * np.float32((1, 1, 0.08)), 1.9, 5, 3), np.clip((np.abs(t + 0.02) - 0.52) / 0.36, 0, 1)
    colour = shade(np.clip(0.50 + 0.34 * fine.humps(at, 34.0, 3, 3) + 0.10 * fibre + 0.10 * ridge, 0, 1), "9a742a", "ad862f", "b9943e", "c4a658")
    colour = colour + (rgb("7a7c33") - colour) * (0.80 * end**1.4 * np.clip(0.8 + 0.5 * fine.humps(at, 20.0, 9, 2), 0, 1))[:, None]
    rng, spots = np.random.default_rng(4), np.zeros(len(q))
    for count, long, low, high, deep in ((520, 1.5, 0.22, 1.25, 0.90), (60, 9.0, 0.30, 0.75, 0.75), (7, 2.2, 2.5, 4.6, 0.55)):
        u, v = rng.uniform(-60, 60, count), rng.uniform(6, 184, count)
        r = np.tile(low + (high - low) * rng.uniform(size=count) ** 3, 3)
        gap, which = cKDTree(np.column_stack([np.concatenate([u - 120, u, u + 120]), np.tile(v, 3) / long])).query(q / (1, long), k=6)
        ragged = 0.35 * fine.humps(at, 1.5 * high, 11, 3)[:, None]
        spots = np.maximum(spots, deep * np.clip(1.6 * (1 - gap / r[which] + ragged), 0, 1).max(axis=1))
    rubbed = np.clip((ridge - 0.93) / 0.30, 0, 1) * np.clip((fine.humps(at * np.float32((1, 1, 0.22)), 7.0, 8, 4) - 0.05) / 0.45, 0, 1)
    tips = np.clip((np.abs(t + 0.02) - 0.865 + 0.022 * fine.humps(at, 6.0, 3, 3)) / 0.035, 0, 1)
    brown = np.maximum(np.maximum(spots, 0.8 * rubbed), tips)
    dark = shade(np.clip(0.5 + 0.4 * fine.humps(at, 4.0, 13, 3) + 0.3 * tips, 0, 1), "5e3a17", "3f2611", "22140b")
    return colour + (dark - colour) * brown[:, None], 0.07 * fibre - 0.10 * spots + 0.15 * tips * fine.humps(at * np.float32((1, 1, 0.3)), 1.6, 15, 2), 0.27 + 0.05 * fibre + 0.30 * brown, 0.0


RIPE = imagined("banana", 0.120, 0.190, _ripe, "b08524", 8000.0, coat=0.35)


@lean
def banana_bow() -> Model:
    """A banana of fibreglass, painted like a real one, with a red bow of satin around its middle. On a foot of marble."""
    a = np.linspace(-0.93, 0.93, 60)
    r = np.interp(a, [-0.93, -0.86, -0.75, -0.55, -0.35, -0.05, 0.2, 0.45, 0.62, 0.74, 0.82, 0.93], [5.2, 8.6, 12.6, 16.6, 18.5, 19.2, 19.0, 17.4, 14.2, 8.2, 6.0, 5.2])
    line = np.column_stack([-80 + 100 * np.cos(a), 0.8 * np.sin(2.2 * a), 96 + 100 * np.sin(a)])

    def way(p):  # where on the line places are, and around it
        t = np.arctan2(p[:, 2] - 96, p[:, 0] + 80)
        out = np.hypot(p[:, 0] + 80, p[:, 2] - 96) - 100
        side = p[:, 1] - 0.8 * np.sin(2.2 * t)
        return t, np.arctan2(side, out), np.hypot(side, out)

    def far(p):
        t, turn, off = way(p)
        past = np.maximum(np.abs(t) - 0.93, 0) * 100
        five = np.cos(5 * (turn + 0.10 * np.sin(3 * t))) - 0.35 * np.cos(10 * turn)
        thick = np.interp(t, a, r)
        flat = np.interp(np.abs(t), [0, 0.55, 0.85], [0.055, 0.060, 0.10])
        found = np.hypot(np.maximum(off - thick * (1 + flat * five) + 2, 0), past) - 2 + np.minimum(np.maximum(off - thick * (1 + flat * five) + 2, past), 0)
        found = found + 0.30 * fine.humps(p, 22.0, 4, 2)
        found = found + (t > 0.72) * 0.35 * np.sin(12 * turn) * np.clip((t - 0.72) / 0.08, 0, 1)
        found = found - 1.6 * np.exp(-(((t - 0.915) / 0.022) ** 2))
        bruise = np.sqrt(((p - np.float32((18, -15, 78))) ** 2).sum(axis=1))
        return found + 0.8 * np.exp(-((bruise / 7) ** 2))

    whole = refined(cast(far, (-32, -24, 8), (44, 24, 182), 1.7), far, 26)
    model = []
    for some, s in zip(parted(whole, whole[0][:, 1] * 1000 - 0.8 * np.sin(2.2 * way(whole[0] * 1000)[0])), (-1, 1)):  # in halves, so that the picture meets itself inside its bend
        t, turn, _ = way(some[0] * 1000)
        model.append(Part(Skin(some[0], some[1], np.column_stack([0.5 + s * np.abs(turn) / math.tau, np.clip((t + 0.93) / 1.86, 0.003, 0.997)]), some.normals), RIPE))

    # A ribbon around it, tied in front: loops with folds that run into the knot
    def cloth(lines, back=0.00045):
        return sheet(np.asarray(lines), back)

    k = np.linspace(0, math.tau, 91)
    centre = np.array([18.8, 0.0, 92.0])
    belt = []
    for s in np.linspace(-1, 1, 9):
        at = np.column_stack([np.cos(k), np.sin(k), np.zeros_like(k)])
        belt.append(drawn_in(far, centre + (0, 0, 6.4 * s) + 32 * at, centre + (0, 0, 6.4 * s)) + (0.0009 + 0.0004 * np.sin(6.0 * s + 2 * k))[:, None] * at)
    model.append(Part(cloth(belt[::-1]), SATIN))
    u, w = np.linspace(0, 1, 34), np.linspace(-1, 1, 13)
    for s in (1, -1):
        grid = []
        for q in w:
            pull = np.minimum(1, 0.24 + 1.5 * np.minimum(u, 1 - u))
            y = s * (0.0030 + 0.0335 * np.sin(math.pi * u) ** 0.8 * (1 + 0.03 * q))
            x = 0.0450 + 0.0072 * np.sin(math.tau * u) * (1 - 0.25 * q * s) + 0.0012 * np.sin(5.5 * q + 2 * s) * np.exp(-4 * np.abs(y) / 0.03) + 0.0010 * np.sin(math.tau * u + 2 * q)
            z = 0.0922 + 0.0105 * q * pull + 0.0030 * np.sin(math.pi * u) - 0.0035 * np.sin(math.pi * u) ** 2 * (1 - s * 0.2)
            grid.append(np.column_stack([x, y, z]))
        model.append(Part(cloth(grid[::-s]), SATIN))
        t_ = np.linspace(0, 1, 24)
        tail = []
        for q in w:
            cut = 1 - 0.13 * (1 - abs(q))
            tt = t_ * cut
            tail.append(np.column_stack([0.0440 + 0.0050 * np.sin(2.6 * tt + 0.4 * s) + 0.0012 * np.sin(4.5 * q + 5 * tt) * (0.4 + tt), s * (0.0035 + 0.0150 * tt**1.2) + 0.0075 * q * (0.45 + 0.55 * tt), 0.0890 - (0.0330 + 0.002 * s) * tt + 0.0010 * q * s]))
        model.append(Part(cloth(tail[::-1]), SATIN))
    # The knot: one more piece of ribbon with folds, drawn over the middle
    knot = []
    for q in np.linspace(-1, 1, 11):
        b = np.linspace(-1.9, 1.9, 26)
        knot.append(np.column_stack([0.0432 + 0.0072 * np.cos(b) + 0.0006 * np.sin(6 * q + b), (0.0058 + 0.0010 * q * q) * q + 0.0004 * np.sin(7 * b), 0.0922 + 0.0088 * np.sin(b) * (1 - 0.10 * q * q)]))
    model.append(Part(cloth(knot[::-1]), SATIN))
    base = plinth((40, 34, 7.5), (-6, 0), NERO, 4)
    x, _, z = line[0] / 1000
    stem = turned(lined([(0.0, 0.0), (0.0075, 0.0), (0.0078, 0.0008), (0.0070, 0.0016), (0.0038, 0.0022), (0.0034, 0.0040), (0.0034, 0.0160), (0.0, 0.0162)], 0.0005, 0.0008), BRASS, (x - 0.0004, line[0][1] / 1000, 0.0148), sides=36)
    return [*model, *base, stem, *plaque((0.0340, 0, 0.0076), 0.010)]


@lean
def cubic_tower() -> Model:
    """Five boxes of wood, sprayed with lacquer and stacked a little askew, with holes that show how thick they are."""
    cubes = [((0, 0, 34.0), 34.0, 0.0, BLUE), ((2, 1, 96.0), 28.0, 0.42, YELLOW), ((-2, -1, 147.5), 23.5, -0.30, RED), ((1, 1, 190.5), 19.5, 0.55, WHITE), ((0, 0, 226.5), 16.5, 0.0, BLACK)]
    model: Model = []
    for k, ((x, y, z), half, yaw, colour) in enumerate(cubes):
        hole, wall = 0.45 * half, 0.13 * half + 1.2

        def far(p, half=half, hole=hole, wall=wall, k=k):
            body = slab(p, (0, 0, 0), (half, half, half), 1.1)
            room = slab(p, (0, 0, 0), (half - wall,) * 3, 1.0)
            out = np.hypot(p[:, 0], p[:, 2]) - hole
            return less(body, np.minimum(room, out), 0.25)

        some = refined(cast(far, (-half,) * 3, (half,) * 3, 2.1 if half > 25 else 1.7), far, 15)
        depth, whole = parted(some, np.abs(some[0]).max(axis=1) * 1000 - (half - 0.75 * wall))
        there = lambda parts: [Part(moved(p.mesh, (x / 1000, y / 1000, z / 1000), yaw), p.colour) for p in parts]  # noqa: B023, E731
        shade = {0: "101f3a", 1: "6b4a12", 2: "4a0f0d", 3: "8d8a80", 4: "b07d1f"}[k]
        model += there([*laid(depth, lacquer(shade, 0.34, 0.2)), *worn_off(whole, colour, real("white_maple_veneer", "8f7550", rough=0.7, wide=0.12), 1.22, 20 + k, 0.009, 6.0)])
    return model


@lean
def plane() -> Model:
    """A racing plane pressed from tin, put together with tabs and rivets, with a propeller that is carved of wood."""
    ax, hull = np.array([-88, -80, -70, -45, -20, 10, 35, 52, 62, 67]), np.array([3.4, 7.6, 10.8, 14.6, 17.0, 17.6, 17.5, 16.6, 15.6, 14.6])
    wing = outlined(softened([(-4.5, -90), (-1.0, -104), (8, -109), (26, -108), (37, -102), (41, -88), (41, 88), (37, 102), (26, 108), (8, 109), (-1.0, 104), (-4.5, 90)], 5.0), 0.6, 30)
    tail = outlined(softened([(-89, -33), (-84.5, -40), (-73, -41), (-64.5, -33), (-61, -12), (-61, 12), (-64.5, 33), (-73, 41), (-84.5, 40), (-89, 33)], 3.0))
    fin_ = outlined(softened([(-93, 45), (-61, 45), (-65.5, 60), (-73.5, 77.5), (-82, 84.5), (-90.5, 84.5), (-95.5, 77), (-95.5, 60)], 3.0))

    def body(p):
        x, y, z = p.T
        r = np.interp(x, ax, hull)
        up = np.where(z > 46, 1.0, 1.03)
        end = np.abs(x + 10.5) - 77.5
        q = np.hypot(np.maximum(np.hypot(y, (z - 46) * up) - r + 1.5, 0), np.maximum(end + 1.5, 0)) - 1.5 + np.minimum(np.maximum(np.hypot(y, (z - 46) * up) - r + 1.5, end + 1.5), 0)
        pit = np.sqrt(((x + 2) / 15.0) ** 2 + (y / 9.6) ** 2 + ((z - 65) / 10.5) ** 2)
        rest = blended([q, (np.sqrt(((x + 24) / 20) ** 2 + (y / 7.5) ** 2 + ((z - 58) / 11.5) ** 2) - 1) * 7.5], 2.0)
        return less(rest, (pit - 1) * 9.6, 0.5)

    def flat(p):
        x, y, z = p.T
        rise = 33 + 0.055 * np.abs(y) - 0.0012 * (x - 16) ** 2
        w = cut_out(wing(x, y), z - rise, 3.1 * np.clip(1 - (np.maximum(x - 20, 0) / 60) ** 2 - (np.maximum(20 - x, 0) / 34) ** 2, 0.35, 1) + 0.18 * np.cos(y * math.tau / 12) * (np.abs(y) > 20), 1.1)
        w = w + 0.45 * np.exp(-(((x - 3.5) / 0.55) ** 2)) * (np.abs(np.abs(y) - 72) < 26) + 0.45 * np.exp(-(((np.abs(np.abs(y) - 72) - 26) / 0.55) ** 2)) * (x < 3.5)
        t = cut_out(tail(x, y), z - 50, 1.5, 0.8) + 0.4 * np.exp(-(((x + 78) / 0.5) ** 2))
        f = cut_out(fin_(x, z), y, 1.4, 0.8) + 0.4 * np.exp(-(((x + 82) / 0.5) ** 2)) * (z > 58)
        return np.minimum(np.minimum(w, t), f)

    def far(p):
        return blended([body(p), flat(p)], 1.1)

    whole = refined(cast(far, (-97, -110, 26), (68, 110, 86), 1.8), far, 20)
    model, v = [], lambda mesh: (mesh[0] * 1000).T  # noqa: E731
    x, y, z = v(whole)
    pit, whole = parted(whole, np.where((np.abs(x + 2) < 16.5) & (np.abs(y) < 11) & (z > 50), np.maximum((body(np.column_stack([x, y, z]).astype(np.float32)) > 9) * 1.0, np.sqrt(((x + 2) / 15.0) ** 2 + (y / 9.6) ** 2 + ((z - 65) / 10.5) ** 2) - 1.035) * 9, 5.0))
    model += laid(pit, real("brown_leather", "3c2413", rough=0.5, wide=0.12))
    x, y, z = v(whole)
    mark = np.minimum(np.where(np.hypot(y, z - 46) < 20, np.abs(x + 33) - 3.6, 9.0), np.where((np.abs(y) > 40), np.abs(np.abs(y) - 82) - 5.0, 9.0))
    mark = np.minimum(mark, np.where(z > 64, np.abs(z - 72) - 2.6, 9.0))
    white, whole = parted(whole, mark)
    model += [*worn_off(white, WHITE, TIN, 1.0, 12, 0.010, 5.0), *worn_off(whole, lacquer("7f1a16", 0.26, 0.45), TIN, 1.0, 14, 0.011, 5.0)]
    # An engine with seven cylinders behind a ring, and the propeller
    engine, fins = [], []
    for k in range(7):
        b = k * math.tau / 7 + 0.2
        out = (0, math.sin(b), math.cos(b))
        fins.append(turned([q for i in range(5) for q in ((0.0024, 0.0050 + 0.0014 * i), (0.0031, 0.0052 + 0.0014 * i), (0.0031, 0.0057 + 0.0014 * i), (0.0024, 0.0060 + 0.0014 * i))] + [(0.0022, 0.0126), (0.0, 0.0128)], TIN, (0.0672, 0, 0.046), out, 18).mesh)
        engine.append(tube(np.array([(0.0692, 0.0045 * out[1], 0.046 + 0.0045 * out[2]), (0.0698, 0.0110 * out[1], 0.046 + 0.0110 * out[2])]), 0.0005, 7))
    model += [Part(join(*fins), STEEL), Part(join(*engine), BRASS), turned(lined([(0.0150, -0.0040), (0.0166, -0.0030), (0.0172, 0.0010), (0.0168, 0.0048), (0.0158, 0.0054), (0.0150, 0.0048), (0.0148, 0.0010), (0.0147, -0.0030)], 0.0006, 0.0008), lacquer("7f1a16", 0.26, 0.45), (0.0655, 0, 0.046), (1.0, 0, 0), 64)]
    model.append(turned(lined([(0.0, -0.0045), (0.0055, -0.0045), (0.0055, 0.0005), (0.0030, 0.0020), (0.0022, 0.0060), (0.0, 0.0062)], 0.0005, 0.0008), STEEL, (0.0690, 0, 0.046), (1.0, 0, 0), 32))
    t = np.linspace(-1, 1, 61)
    chord = 0.0098 * np.sqrt(np.clip(1 - np.abs(t) ** 5, 0.02, 1)) * np.interp(np.abs(t), [0, 0.16, 0.5, 1], [0.72, 0.62, 1.0, 0.66])
    pitch = np.interp(np.abs(t), [0, 0.12, 0.4, 1], [1.35, 1.2, 0.80, 0.42]) * np.sign(t + 1e-9)
    b = np.arange(20) * math.tau / 20
    thick = np.interp(np.abs(t), [0, 0.12, 1], [0.0062, 0.0042, 0.0012])
    cross = np.stack([thick[:, None] / 2 * np.sin(b), chord[:, None] / 2 * np.cos(b)], axis=2)
    cs, sn = np.cos(pitch)[:, None], np.sin(pitch)[:, None]
    blade = swept(np.stack([0.0755 + cs * cross[..., 0] + sn * cross[..., 1] * 0.7, -sn * cross[..., 0] * 0.7 + cs * cross[..., 1], np.broadcast_to(0.0402 * t[:, None], cross.shape[:2])], axis=2))
    c_, s_ = math.cos(0.6 - math.pi / 2), math.sin(0.6 - math.pi / 2)
    turnd = lambda m: (np.column_stack([m[0][:, 0], c_ * m[0][:, 1] - s_ * m[0][:, 2], s_ * m[0][:, 1] + c_ * m[0][:, 2] + 0.046]), m[1])  # noqa: E731
    model.append(Part(turnd(blade), real("teak_veneer", "6b3d1c", rough=0.22, wide=0.10, coat=0.6)))
    model.append(turned(smooth([(0.0, 0.0), (0.0053, 0.0), (0.0057, 0.0010), (0.0050, 0.0040), (0.0030, 0.0065), (0.0, 0.0074)], 6), BRASS, (0.0772, 0, 0.046), (1.0, 0, 0), 36))
    # A windscreen in a frame, a padded rim to the cockpit
    b = np.linspace(-1.15, 1.15, 25)
    pane = np.stack([np.column_stack([0.0145 - 0.0060 * (1 - np.cos(b)) - 0.0035 * h, 0.0098 * np.sin(b) * (1 - 0.18 * h), 0.0605 - 0.0016 * (1 - np.cos(b)) + 0.0105 * h * np.cos(0.55 * b)]) for h in np.linspace(0, 1, 7)])
    model += [Part(sheet(pane, 0.0007), GLASS), Part(join(strands([pane[-1]], 0.0006, (1.0, 0, 0.1), 8), strands([pane[0]], 0.0007, (1.0, 0, 0.1), 8), strands([pane[:, 0], pane[:, -1], pane[:, 12]], 0.0005, (1.0, 0, 0.1), 8)), CHROME)]
    b = np.linspace(0, math.tau, 61)
    rim = np.column_stack([-2 + 15.0 * np.cos(b), 9.6 * np.sin(b), np.full(61, 90.0)])
    at, n = struck(lambda p: blended([body(p), 20 + 0 * p[:, 0]], 0.1), rim * (1.05, 1.05, 1), (0, 0, -1.0), 0.3)
    model.append(Part(strands([at], 0.0011, n[None], 8), real("brown_leather", "4a2d18", rough=0.5, wide=0.05)))
    # Rivets in rows, exhausts, the pipe that measures speed
    b = np.concatenate([np.linspace(0.9, 2.2, 7), np.linspace(-2.2, -0.9, 7)])
    ways = np.column_stack([0 * b, np.sin(b), np.cos(b)])
    spots = np.vstack([drawn_in(body, (x_, 0, 46) + 40 * ways, (x_, 0, 46)) for x_ in (46.0, -12.0, -50.0)])
    model.append(Part(many(ball((0.00065, 0.00065, 0.00035), sides=8), spots, np.tile(ways, (3, 1))), STEEL))
    pipes = [tube(np.array([(0.0540 - 0.006 * k, s * 0.0135, 0.0385), (0.0528 - 0.006 * k, s * 0.0178, 0.0372), (0.0485 - 0.006 * k, s * 0.0192, 0.0365)]), 0.0014, 10) for k in range(3) for s in (1, -1)]
    model += [Part(join(*pipes), TIN), Part(join(tube([(0.036, 0.088, 0.0378), (0.049, 0.088, 0.0376)], 0.0007, 8)), CHROME)]
    # Legs of flat steel, wheels, and a skid of wire
    legs = [rail(np.array([(x_, s * 0.0110, 0.0320), (0.0300, s * 0.0235, 0.0120)]), (1.0, 0, 0.2), 0.0034, 0.0013, 10) for s in (1, -1) for x_ in (0.0230, 0.0380)]
    model.append(Part(join(*legs, tube([(0.0300, -0.0330, 0.0115), (0.0300, 0.0330, 0.0115)], 0.0012, 12), tube(curve([(-0.0720, 0, 0.0380), (-0.0770, 0, 0.0200), (-0.0800, 0, 0.0070), (-0.0840, 0, 0.0030), (-0.0880, 0, 0.0036)], 14), 0.0012, 10)), STEEL))
    tyre = lined([(0.0068, -0.0034), (0.0088, -0.0042), (0.0106, -0.0034), (0.0115, -0.0012), (0.0115, 0.0012), (0.0106, 0.0034), (0.0088, 0.0042), (0.0068, 0.0034)], 0.0012, 0.0006)
    hub = lined([(0.0072, 0.0030), (0.0068, 0.0036), (0.0050, 0.0030), (0.0030, 0.0040), (0.0018, 0.0046), (0.0, 0.0048)], 0.0005, 0.0006)
    for s in (1, -1):
        model += [turned(tyre, RUBBER, (0.0300, s * 0.0300, 0.0115), (0, s, 0), 64), turned(hub, CHROME, (0.0300, s * 0.0300, 0.0115), (0, s, 0), 32), turned(hub, CHROME, (0.0300, s * 0.0300, 0.0115), (0, -s, 0), 32)]
    return model


SHELL = [lacquer(c, 0.20, 0.6) for c in ("7f1a16", "19191b")]


@lean
def ladybug() -> Model:
    """A wind-up toy of pressed tin: two wing cases in red lacquer with black spots, legs of bent strip, a key of brass."""
    spots = [(0.55, 0.45, 10.5), (1.55, 0.42, 11.5), (2.55, 0.45, 10.0), (0.95, 0.95, 9.0), (2.15, 0.95, 9.5)]
    dots = np.array([(-6 + 66 * math.cos(a) * math.cos(b), s * 53 * math.sin(b), 22 + 50 * math.sin(a) * math.cos(b)) for a, b, _ in spots for s in (1, -1)])
    big = np.repeat([r for *_, r in spots], 2)

    def dome(p):
        x, y, z = p.T
        return (np.sqrt(((x + 6) / 65.5) ** 2 + (y / 52.5) ** 2 + ((z - 22) / 49.6) ** 2) - 1) * 50

    def gap(p):  # between the wing cases, which open a little to the back
        return np.abs(p[:, 1]) - 0.55 - np.clip(-(p[:, 0] + 10) / 60, 0, 1) ** 2 * 2.6

    def far(p):
        x, y, z = p.T
        found = dome(p) + 0.25 * fine.humps(p, 40.0, 3, 2)
        found = found + 1.5 * np.clip(0.5 - gap(p) / 0.8, 0, 1) - 0.5 * np.exp(-((gap(p) - 1.6) / 1.1) ** 2)
        collar = np.abs(x - 46.5 + 0.0035 * y * y)
        found = found + 1.1 * np.exp(-((collar / 0.9) ** 2))
        d = np.min([np.linalg.norm(p - np.float32(q), axis=1) - r for q, r in zip(dots, big)], axis=0)
        found = found + 0.30 * np.exp(-((d / 0.7) ** 2))
        hem = np.hypot(np.maximum(dome(p), 0) - 0.6, z - 14.6) - 1.5
        return np.maximum(np.minimum(found, np.where(np.abs(dome(p)) < 6, hem, 9)), 13.4 - z)

    whole = refined(cast(far, (-74, -56, 12), (62, 56, 74), 1.5), far, 16)
    v = lambda mesh: (mesh[0] * 1000).astype(np.float32)  # noqa: E731
    p = v(whole)
    slit, whole = parted(whole, np.where(p[:, 0] < 45, gap(p) - 0.1, 5.0))
    p = v(whole)
    front, whole = parted(whole, 46.5 - 0.0035 * p[:, 1] ** 2 - p[:, 0])
    p = v(whole)
    dot, whole = parted(whole, np.min([np.linalg.norm(p - np.float32(q), axis=1) - r - 0.35 * np.sin(3 * np.arctan2(p[:, 1] - q[1], p[:, 0] - q[0]) + k) for k, (q, r) in enumerate(zip(dots, big))], axis=0))
    p = v(whole)
    rim, whole = parted(whole, p[:, 2] - 16.2)
    model = [*laid(slit, DARK), *laid(rim, TIN), *worn_off(dot, SHELL[1], TIN, 1.12, 4), *worn_off(whole, SHELL[0], TIN, 1.0, 7, 0.013, 7.0)]
    p = v(front)
    cheek, front = parted(front, np.hypot(np.abs(p[:, 1]) - 33.5, (p[:, 2] - 30) / 1.1) - 5.6)
    model += [*laid(cheek, lacquer("a99b78")), *worn_off(front, SHELL[1], TIN, 1.3, 5)]
    # Head with eyes of glass, feelers of wire with a bead, jaws
    def head(p):
        x, y, z = p.T
        found = lumps(p, [((61, 0, 26), (20.5, 27.0, 20.0))], (), 1.0) + 0.7 * np.exp(-((y / 0.8) ** 2)) * (z > 20)
        brow = np.exp(-((np.sqrt((x - 76) ** 2 + (np.abs(y) - 12.5) ** 2 + (z - 34) ** 2) - 7.6) / 1.1) ** 2)
        return np.maximum(found - 0.8 * brow, 8.0 - z)

    model += worn_off(refined(cast(head, (40, -29, 7), (83, 29, 48), 1.5), head, 18), SHELL[1], TIN, 1.05, 9)
    for s in (1, -1):
        out = np.array([0.78, s * 0.42, 0.42])
        at = np.array([0.0745, s * 0.0125, 0.0337])
        eye = turned([(0.0, -0.002), (0.0072, -0.001), (0.0074, 0.0008), (0.0064, 0.0036), (0.0040, 0.0056), (0.0, 0.0064)], WHITE, at, out, 40)
        model += [Part(eye.mesh, real("Paper001", "c4c0b4", rough=0.10, wide=0.1, coat=1.0)), turned([(0.0, 0.0054), (0.0036, 0.0050), (0.0036, 0.0058), (0.0022, 0.0068), (0.0, 0.0071)], NIGHT, at + (0, s * 0.0002, 0), out, 28), turned(lined([(0.0072, -0.0010), (0.0083, -0.0006), (0.0084, 0.0008), (0.0076, 0.0014), (0.0070, 0.0010)], 0.0004, 0.0006), CHROME, at, out, 40)]
        path = curve([(0.0600, s * 0.0090, 0.0440), (0.0680, s * 0.0135, 0.0530), (0.0790, s * 0.0190, 0.0590), (0.0880, s * 0.0220, 0.0580)], 20)
        spring = wound(path[0] - (0, 0, 0.001), path[3], 0.0017, 0.0007)
        model += [Part(join(tube(path, 0.0010, 10), tube(spring, 0.0004, 6)), STEEL), Part(ball(0.0031, path[-1], 20), SHELL[0])]
    # Six legs of strip, bent and riveted to the hem
    legs, rivets = [], []
    for k, x in enumerate((-0.036, 0.0, 0.036)):
        for s in (1, -1):
            lean_ = (k - 1) * 0.006 + 0.004
            path = bent([(x, s * 0.0440, 0.0128), (x + 0.2 * lean_, s * 0.0545, 0.0165), (x + 0.6 * lean_, s * 0.0610, 0.0125), (x + lean_, s * 0.0640, 0.0012), (x + lean_ + 0.0012, s * 0.0690, 0.0008)], (0.004, 0.004, 0.0022), 5)
            t = np.linspace(0, 1, len(path))
            legs.append(rail(path, (1.0, 0, 0), 0.0068 - 0.0022 * t, 0.0013, 12, 0.5))
            rivets.append((x, s * 0.0505, 0.0162))
    model += [Part(join(*legs), SHELL[1]), Part(many(ball((0.0014, 0.0014, 0.0008), sides=12), rivets, [(0, 0, 1.0)] * 6), STEEL)]
    # Underneath: the plate that holds the spring, and its wheels
    model += [Part(cylinder(0.044, 0.0010, (-0.006, 0, 0.0132), 48), TIN), Part(join(*(moved(cylinder(0.0092, 0.0022, sides=28), (x, s * 0.024, 0.0095), 0, 0, math.pi / 2) for x in (-0.026, 0.020) for s in (1, -1))), RUBBER)]
    # The key: cut from sheet brass, on a stem in a collar
    def key(p):
        x, y, z = p.T
        loops = [np.hypot(x + 6 - s * 14.0, 0.97 * (z - 97.0)) - 10.6 for s in (1, -1)]
        holes = np.min([np.hypot(x + 6 - s * 14.4, 0.97 * (z - 97.0)) - 6.7 for s in (1, -1)], axis=0)
        flat = less(blended([*loops, np.hypot(x + 6, z - 93.5) - 5.6], 1.2), holes, 0.3)
        post = np.maximum(np.hypot(x + 6, y) - 4.2 - 0.8 * np.exp(-(((z - 90) / 5.0) ** 2)), np.maximum(68 - z, z - 98.5))
        return blended([cut_out(flat, y, 1.5, 0.6), post], 0.7)

    model += laid(refined(cast(key, (-32, -5, 67), (20, 5, 109), 1.05), key, 18), real("Metal007", "8f7038", rough=0.24, wide=0.2))
    model.append(turned(lined([(0.0100, 0.0), (0.0096, 0.0014), (0.0066, 0.0022), (0.0058, 0.0046), (0.0046, 0.0050), (0.0036, 0.0046)], 0.0006, 0.0008), STEEL, (-0.006, 0, 0.0708), sides=36))
    return model


GUMS = [real("used_lacquer", c, rough=0.16, wide=0.10, coat=0.7) for c in ("94281f", "b5862a", "2b4f7d", "c0bba9", "346c46", "a5562d", "a5647a")]


def heaped(count: int, size: float, room: float, floor: float, rng) -> np.ndarray:
    """Where the middles of so many balls lie that have rolled together in a round vessel, whose middle is 0."""
    p = rng.uniform(-0.6, 0.6, (count, 3)) * room
    for k in range(700):
        p[:, 2] -= 0.5 * (1 - k / 700)
        for _ in range(2):
            way = p[:, None] - p
            gap = np.linalg.norm(way, axis=2) + 1e3 * np.eye(count)
            p += 0.4 * ((np.maximum(2 * size - gap, 0) / gap)[..., None] * way).sum(axis=1)
            p *= np.minimum(1, (room - size) / np.maximum(np.linalg.norm(p, axis=1), 1e-6))[:, None]
            p[:, 2] = np.maximum(p[:, 2], floor)
    return p


@lean
def gumball() -> Model:
    """A machine of cast iron from a shop: enamel, plated trim, a coin slot with a handle, and a globe full of gum balls."""
    # The box, with a panel that is set into each side, and the flared foot
    def box(p):
        x, y, z = p.T
        q = p.copy()
        flare = 5.0 * np.exp(-((np.maximum(z, 0) / 7.5) ** 1.6)) + 1.2 * np.exp(-(((z - 59) / 2.2) ** 2))
        found = np.maximum(slab(q, (0, 0, 32), (41, 41, 44), 6.0) - flare, np.maximum(0.1 - z, z - 61.5))
        side = np.where(np.abs(x) > np.abs(y), y, x)
        inset = slab(np.column_stack([side, 0 * side, z]).astype(np.float32), (0, 0, 33.5), (31, 9, 19.5), 4.0)
        found = found + 1.2 * np.clip(0.5 - inset / 1.0, 0, 1) - 0.5 * np.exp(-((inset / 1.1) ** 2))
        shute = np.hypot(np.maximum(np.abs(y) - 7.5, 0), z - 17.5) - 6.5
        return less(found, np.maximum(shute, 25 - x), 0.4) + 0.12 * fine.humps(p, 7.0, 3, 2)

    whole = refined(cast(box, (-47, -47, 0), (47, 47, 63), 1.9), box, 16)
    v = whole[0] * 1000
    hole, whole = parted(whole, np.where(v[:, 0] > 20, np.maximum(np.hypot(np.maximum(np.abs(v[:, 1]) - 7.5, 0), v[:, 2] - 17.5) - 6.2, v[:, 0] - 40.6), 5.0))
    model = [*laid(hole, DARK), *worn_off(whole, RED, real("Metal028", "3a3836", rough=0.5), 0.97, 6, 0.012, 8.0)]
    # A flap over the chute, with a hinge
    y = np.linspace(-0.0098, 0.0098, 9)
    flap = np.stack([np.column_stack([np.full(9, 0.0420 + 0.0078 * math.sin(1.45 * k)), y, np.full(9, 0.0258 - 0.0155 * k**1.15)]) for k in np.linspace(0, 1, 12)])
    model += [Part(sheet(flap[:, ::-1], 0.0011), CHROME), Part(join(moved(cylinder(0.0014, 0.0112, sides=14), (0.0424, 0, 0.0264), 0, 0, math.pi / 2)), CHROME), Part(moved(rounded_block((0.0135, 0.0012, 0.0012), 0.0008), (0.0418, 0, 0.0098), math.pi / 2), CHROME)]
    # Where the coin goes in: a plate held by screws, a slot, and a handle to turn
    model += [turned(lined([(0.0, 0.0), (0.0155, 0.0), (0.0158, 0.0010), (0.0146, 0.0021), (0.0120, 0.0024), (0.0112, 0.0018), (0.0104, 0.0024), (0.0060, 0.0030), (0.0, 0.0030)], 0.0004, 0.0008), CHROME, (0.0400, 0, 0.0440), (1.0, 0, 0), 56), Part(many(screw(0.0013, 0.0007, 14), [(0.0421, 0.0132 * math.cos(a), 0.0440 + 0.0132 * math.sin(a)) for a in (0.8, 2.4, 3.9, 5.5)], [(1.0, 0, 0)] * 4, [0.4, 1.9, 1.0, 2.6]), STEEL), Part(block((0.0004, 0.0042, 0.0008), (0.0431, 0, 0.0536 - 0.0012)), DARK)]

    def handle(p):
        x, y, z = p.T
        c, s = math.cos(0.35), math.sin(0.35)
        u, w = c * y + s * z, -s * y + c * z
        wing = np.hypot(u / 1.0, w / (0.30 + 0.10 * np.abs(u) / 10)) - 10.5
        return blended([cut_out(wing * 0.34, x - 49.4, 3.0, 1.4), np.maximum(np.hypot(y, z) - 5.0, np.abs(x - 46) - 3.4)], 0.8)

    knob = refined(cast(handle, (41, -12, -12), (54, 12, 12), 0.9), handle, 24)
    model += laid(Skin(knob[0] + (0, 0, 0.0428), knob[1], knob.uv, knob.normals), CHROME)
    # Collar, globe, rings and cap
    collar = lined([(0.0, 0.0600), (0.0400, 0.0600), (0.0404, 0.0616), (0.0382, 0.0632), (0.0352, 0.0650), (0.0342, 0.0676), (0.0356, 0.0696), (0.0366, 0.0716), (0.0362, 0.0738), (0.0346, 0.0744), (0.0332, 0.0736), (0.0, 0.0730)], 0.0012, 0.0011)
    model.append(spun(collar, CHROME, 96))
    b = np.linspace(-1.004, 1.085, 38)
    outer = np.column_stack([0.0468 * np.cos(b), 0.1105 + 0.0468 * np.sin(b)])
    inner = np.column_stack([0.0446 * np.cos(b), 0.1105 + 0.0446 * np.sin(b)])[::-1]
    model.append(spun(np.vstack([outer, inner, outer[:1]]), GLASS, 96, lambda a, r, z: 0.00010 * np.sin(2 * a + 60 * z)))
    cap = lined([(0.0222, 0.1500), (0.0322, 0.1500), (0.0334, 0.1512), (0.0332, 0.1530), (0.0318, 0.1538), (0.0315, 0.1556), (0.0315, 0.1836), (0.0306, 0.1862), (0.0262, 0.1896), (0.0150, 0.1932), (0.0060, 0.1946), (0.0, 0.1948)], 0.0014, 0.0014)
    lid = spun(cap, RED, 96, lambda a, r, z: 0.00035 * np.sin(48 * a) * (np.abs(z - 0.1690) < 0.0085) * np.clip((0.0085 - np.abs(z - 0.1690)) / 0.002, 0, 1))
    trim, cover = parted(lid.mesh, lid.mesh[0][:, 2] - 0.1547)
    model += [*laid(trim, CHROME), *worn_off(cover, RED, real("Metal028", "3a3836", rough=0.5), 1.02, 3, 0.012, 6.0)]
    model += [turned(lined([(0.0, 0.0), (0.0062, 0.0), (0.0058, 0.0012), (0.0034, 0.0020), (0.0034, 0.0036), (0.0072, 0.0060), (0.0084, 0.0094), (0.0070, 0.0128), (0.0034, 0.0146), (0.0, 0.0149)], 0.0012, 0.0007), CHROME, (0, 0, 0.1936), sides=40)]
    # Gum balls, rolled together at the bottom
    rng, size = np.random.default_rng(12), 7.3
    heaps: list[list[Mesh]] = [[] for _ in GUMS]
    for p in heaped(92, size, 44.3, -27.5, rng):
        heaps[rng.integers(len(GUMS))].append(moved(ball(size / 1000 * rng.uniform(0.96, 1.0), sides=22), (p[0] / 1000, p[1] / 1000, 0.1105 + p[2] / 1000), *rng.uniform(0, 6, 3)))
    model += [Part(join(*some), colour) for some, colour in zip(heaps, GUMS) if some]
    return grounded([*model, *_label()])


def _label() -> Model:
    """A small enamelled plate over the coin slot of the gum machine: 10 and a cent sign, in relief."""
    plate = Part(moved(rounded_block((0.0100, 0.0044, 0.0007), 0.0006), (0.0412, 0.0205, 0.0440), math.pi / 2, 0, math.pi / 2), WHITE)
    one = [block((0.0002, 0.0005, 0.0022), (0.0421, 0.0168, 0.0440))]
    a = np.linspace(0, math.tau, 25)
    zero = strands([np.column_stack([np.full(25, 0.0421), 0.0205 + 0.0014 * np.cos(a), 0.0440 + 0.0021 * np.sin(a)])], 0.0004)
    b = np.linspace(0.8, math.tau - 0.8, 21)
    cent = strands([np.column_stack([np.full(21, 0.0421), 0.0250 + 0.0014 * np.cos(b), 0.0436 + 0.0014 * np.sin(b)])], 0.0003)
    return [plate, Part(join(*one, zero, cent, block((0.0002, 0.0003, 0.0024), (0.0421, 0.0250, 0.0436))), BLUE)]


@lean
def cubic_sculpture() -> Model:
    """Cubes of marble, black marble and gilded bronze, let into each other. Their edges are worn, a corner has gone."""
    cubes = [((-20, -12, 34), 34, 0, 0), ((34, 16, 25), 25, 0, 0), ((-14, 36, 19), 19, 0, 1), ((30, -30, 15), 15, 0, 1), ((0, 2, 92), 30, 0.45, 0), ((-36, -4, 84), 16, 0, 1), ((26, 16, 70), 21, 0, 2), ((4, -2, 143), 24, -0.20, 0), ((24, 12, 128), 12, 0.45, 1)]
    stones = (STATUARY, real("Metal042A", "a88a4e", rough=0.22, wide=0.25), NERO)
    model: Model = []
    for k, ((x, y, z), half, yaw, stone) in enumerate(cubes):
        soft = 0.8 if stone == 1 else 1.3

        def far(p, half=half, k=k, stone=stone, soft=soft):
            found = slab(p, (0, 0, 0), (half,) * 3, soft)
            if stone != 1:
                near = np.clip(1 - _edge(p, (half,) * 3) / 3.0, 0, 1)
                found = found + near * np.clip(fine.humps(p + 40 * k, 10.0, 7, 3) - 0.50, 0, 1) * 7.0
                corner = np.float32([(-1) ** (k + i) for i in range(3)]) * half
                if half > 20:
                    way = -corner / np.linalg.norm(corner)
                    found = np.maximum(found, -((p - corner) @ way) + 3.2 + 0.12 * half + 0.9 * fine.humps(p, 7.0, k, 3))
            return found

        some = refined(cast(far, (-half,) * 3, (half,) * 3, 2.4 if half > 20 else 1.8), far, 12)
        part = laid(some, stones[1]) if stone == 1 else quarried(some, stones[stone], 40 + k)
        model += [Part(moved(q.mesh, (x / 1000, y / 1000, z / 1000), yaw), q.colour) for q in part]
    return grounded(model)


RESIN = [real("Plastic010", c, rough=0.10, wide=0.3, coat=0.9) for c in ("8fb0a8", "b06a7a", "bdb9ae")]


@lean
def pacifier() -> Model:
    """Large as a lamp, cast in resin and polished: a shield of pale green, a ring of rose, a teat clear as honey."""
    def shield(p):
        x, y, z = p.T
        sag = 2.4 * (x / 74) ** 2 + 0.6 * (y / 55) ** 2
        round_ = np.hypot(x / 73.5, y / 54.5 * (1 + 0.10 * np.cos(math.pi * x / 74)))
        flat = (round_ - 1) * 54
        found = cut_out(flat, z - 48.5 - sag, 6.2 - 1.8 * np.clip(round_, 0, 1) ** 2, 3.6)
        holes = np.hypot((np.abs(x) - 45) / 10.5, y / 15.5) - 1
        found = less(found, holes * 10.5, 1.4)
        dish = np.hypot(x, y) - 33
        return found + 0.9 * np.exp(-((dish / 2.2) ** 2)) * (z > 48) + 0.05 * fine.humps(p, 30.0, 2, 2)

    whole = refined(cast(shield, (-75, -56, 40), (75, 56, 60), 1.7), shield, 18)
    model = laid(whole, RESIN[0])
    # The ring to hold it by lies on the ground, the knob that carries it runs through it
    a = np.linspace(0, math.tau, 121)[:-1]
    b = np.arange(28) * math.tau / 28
    grip = np.stack([polar(0.0340 + 0.0072 * np.cos(b), t, 0.0085 + 0.0084 * np.sin(b) * (1 - 0.06 * np.cos(2 * b))) for t in a])
    ring_ = swept(np.concatenate([grip, grip[:1]]))
    model.append(Part(ring_, RESIN[1]))
    knob = lined([(0.0, 0.0105), (0.0180, 0.0108), (0.0212, 0.0130), (0.0222, 0.0170), (0.0205, 0.0215), (0.0190, 0.0260), (0.0200, 0.0330), (0.0250, 0.0400), (0.0310, 0.0440), (0.0, 0.0445)], 0.0020, 0.0014)
    model.append(spun(knob, RESIN[2], 80))
    model.append(spun(lined([(0.0, 0.0560), (0.0290, 0.0560), (0.0292, 0.0585), (0.0270, 0.0612), (0.0236, 0.0632), (0.0205, 0.0630), (0.0, 0.0626)], 0.0014, 0.0011), RESIN[1], 80))
    # The teat, with the seam of its mould and a few bubbles inside
    line = smooth([(0.0200, 0.0590), (0.0172, 0.0650), (0.0152, 0.0710), (0.0170, 0.0770), (0.0218, 0.0850), (0.0253, 0.0930), (0.0264, 0.1010), (0.0258, 0.1080), (0.0232, 0.1160), (0.0190, 0.1225), (0.0130, 0.1272), (0.0060, 0.1295)], 4)
    teat = spun(np.vstack([[(0.0, 0.0588)], line, [(0.0, 0.1298)]]), paint("d99a45", rough=0.05, clear=0.72), 96, lambda a, r, z: 0.00025 * np.exp(-((np.abs((a + 0.3) % math.pi - math.pi / 2) - math.pi / 2) / 0.02) ** 2) * (r > 0.004))
    rng = np.random.default_rng(5)
    beads = [ball(rng.uniform(0.0004, 0.0011), (*(rng.uniform(-1, 1, 2) * 0.013), rng.uniform(0.072, 0.120)), 10) for _ in range(16)]
    model += [teat, Part(join(*beads), paint("fff4da", rough=0.02, clear=0.95))]
    # Two rivets, as on a real one, and a maker's mark pressed into the shield
    rivet = lined([(0.0, 0.0), (0.0034, 0.0), (0.0034, 0.0006), (0.0024, 0.0014), (0.0, 0.0017)], 0.0004, 0.0005)
    return grounded([*model, *(turned(rivet, NICKEL, (0, s * 0.0415, 0.0541), sides=28) for s in (1, -1))])


# ---------------------------------------------------------------- the monkey that jumps out of its box


def _printed(p):
    """The sides of a box of printed tin, a red one and a blue one next to each other: a pressed star in a border. Children have played with it."""
    side, u, v = p[:, 0] > 0, np.abs(p[:, 0]) - 45, p[:, 1] - 41
    turn = np.round(np.arctan2(u, v) / (math.tau / 5)) * math.tau / 5
    x, y = np.abs(np.cos(turn) * u - np.sin(turn) * v), np.sin(turn) * u + np.cos(turn) * v
    a, b = np.array([0, 20.0]), np.array([10.2 * math.sin(math.pi / 5), 10.2 * math.cos(math.pi / 5)])
    n = np.array([a[1] - b[1], b[0] - a[0]]) / np.linalg.norm(a - b)
    star = (x - a[0]) * n[0] + (y - a[1]) * n[1]  # how far it is outside of it
    frame = np.maximum(np.abs(u) - 36.5, np.abs(v) - 32.5)
    lozenge = (np.abs((u + v) / 11.5 % 1 - 0.5) < 0.25) ^ (np.abs((u - v) / 11.5 % 1 - 0.5) < 0.25)
    at = np.column_stack([p[:, 0], p[:, 1], 0 * p[:, 0]])
    faded, dots = fine.humps(at, 30.0, 3, 4), 0.02 * np.cos(p[:, 0] * 5.2) * np.cos(p[:, 1] * 5.2)
    ink = np.where(side[:, None], rgb("23416e"), rgb("8c211b")) * np.where(lozenge, 0.86, 1.0)[:, None]
    half = (np.cos(turn) * u - np.sin(turn) * v) > 0
    for where, code in ((frame > 0, "b98d2e"), (np.abs(frame + 2.2) < 0.55, "cdbf98"), (star < 1.6, "2a1c14"), ((star < 0.4) & half, "d6cba9"), ((star < 0.4) & ~half, "b9a880")):
        ink = np.where(where[:, None], rgb(code), ink)
    for s in (1, -1):
        for t in (1, -1):
            ring_ = np.hypot(u - s * 27.5, v - t * 24)
            ink = np.where((ring_ < 3.6)[:, None], rgb("b98d2e" if s * t > 0 else "cdbf98"), ink)
    rng = np.random.default_rng(8)
    scratch = np.full(len(p), 9.0)
    for _ in range(46):
        start, way, long = rng.uniform((-88, 2), (88, 80)), rng.uniform(0, math.pi), rng.uniform(4, 26)
        d = np.array([math.cos(way), math.sin(way)])
        q = p - start
        t = np.clip(q @ d, 0, long)
        scratch = np.minimum(scratch, np.hypot(*(q - t[:, None] * d).T) - rng.uniform(0.05, 0.16) * (1 - t / long))
    knocked = np.clip((np.maximum(np.abs(u) / 45, np.abs(v) / 41) - 0.86) / 0.14, 0, 1)
    bare = (scratch < 0) | (fine.humps(at, 7.0, 5, 4) > 1.35 - 0.85 * knocked)
    rust = np.clip((fine.humps(at, 5.0, 9, 4) - 0.35) / 0.4, 0, 1)
    tin = (1 - rust[:, None]) * rgb("8d8a82") + rust[:, None] * rgb("4e2f1c")
    colour = np.where(bare[:, None], tin, ink * (1 + 0.07 * faded + dots)[:, None] * (0.93, 0.90, 0.80))
    out = 1.3 * np.clip(0.5 - star / 3.0, 0, 1) + 0.6 * np.clip(0.5 - frame / 1.6, 0, 1) + 0.25 * np.abs(x) / 10 * (star < 0) - 0.05 * bare + 0.04 * faded
    return colour, out, np.where(bare, 0.42 + 0.4 * rust, 0.30 + 0.05 * faded), np.where(bare, 1 - rust, 0)


PRINTED = imagined("tin_box", 0.180, 0.082, _printed, "6a4a3c", 9000.0, coat=0.35)
FRILL = real("crepe_satin", "9c5566", rough=0.45, metal=0.0, wide=0.10)
RUBBERY = [real("Plastic010", c, rough=r, wide=0.2) for c, r in (("ad7b58", 0.42), ("8d5f42", 0.50), ("5c3a28", 0.60))]


def _printed_side(blue: bool, wide: float, high: float, thick=0.0008) -> Mesh:
    """A sheet of printed tin upright on z = 0, that looks along +x, with one of the two pictures on it."""
    y, z = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 9))
    x = thick + 0.0005 * (1 - y**2) * (1 - (2 * z - 1) ** 2)
    grid = np.stack([x, wide * y, 2 * high * z], axis=2).reshape(-1, 3)
    uv = np.column_stack([(0.75 if blue else 0.25) + 0.25 * y.ravel(), z.ravel()])
    return Skin(grid, fine.net(np.zeros((9, 9, 3)))[1], uv, np.tile((1.0, 0, 0), (81, 1)))


@lean
def monkey_box() -> Model:
    """A jack-in-the-box of printed tin, with a monkey of mohair and rubber on a steel spring."""
    # Four printed sheets, bare inside, folded into each other at the corners and rolled around a wire above and below
    quarter = lambda mesh, k, x: moved(mesh, (x * math.cos(k * math.pi / 2), x * math.sin(k * math.pi / 2), 0), k * math.pi / 2)  # noqa: E731
    model = [Part(moved(quarter(_printed_side(k % 2 == 1, 0.0442, 0.0400), k, 0.0436), (0, 0, 0.0010)), PRINTED) for k in range(4)]
    model.append(Part(join(*(quarter(block((0.0004, 0.0440, 0.0400), (0, 0, 0.0410)), k, 0.0434) for k in range(4)), block((0.0440, 0.0440, 0.0005), (0, 0, 0.0024))), TIN))
    corner, square = [(s * 0.0439, t * 0.0439) for s, t in ((1, 1), (-1, 1), (-1, -1), (1, -1))], []
    for z in (0.0012, 0.0808):
        loop = finer(rounded([(x, y, z) for x, y in corner], 0.0030, 6), 0.004)
        square.append(strands([np.vstack([loop, loop[:1]])], 0.0012, (0, 0, 1.0), 10))
    model += [Part(join(*square), TIN), Part(strands([np.linspace((x, y, 0.001), (x, y, 0.081), 9) for x, y in corner], 0.0011, (1.0, 0.3, 0), 10), YELLOW)]
    # The lid, open behind, on a hinge with a pin
    lid = lambda mesh: moved(moved(mesh, (0, 0, 0)), (-0.062, 0, 0.128), 0, math.radians(-78))  # noqa: E731
    model.append(Part(lid(moved(_printed_side(False, 0.0410, 0.0410), (0.041, 0, 0.0008), 0, -math.pi / 2)), PRINTED))
    model.append(Part(lid(rounded_block((0.0445, 0.0445, 0.0013), 0.0010)), YELLOW))
    model.append(Part(lid(join(*(rounded_block((a, b, 0.0032), 0.0010, (x, y, -0.0022)) for a, b, x, y in ((0.0445, 0.0010, 0, 0.0437), (0.0445, 0.0010, 0, -0.0437), (0.0010, 0.0445, 0.0437, 0), (0.0010, 0.0445, -0.0437, 0))))), RED))
    pin = [moved(cylinder(r, long, sides=14), (-0.0484, y, 0.0838), 0, 0, math.pi / 2) for r, long, y in ((0.0008, 0.0325, 0.0), *((0.0017, 0.0058, y) for y in np.linspace(-0.0252, 0.0252, 5)))]
    leaves = [moved(rounded_block((0.0036, 0.0310, 0.0004), 0.0003), at, 0, lean_) for at, lean_ in (((-0.0452, 0, 0.0826), 0.35), ((-0.0514, 0, 0.0852), 0.45))]
    model.append(Part(join(*pin, *leaves), TIN))
    # Spring and collar
    t = np.linspace(0, 1, 260)
    turns = 8.5 * math.tau * t
    line = np.column_stack([(16.0 + 3.0 * (1 - t)) * np.cos(turns) + 1.2 * t, (16.0 + 3.0 * (1 - t)) * np.sin(turns), 22 + 106 * t]) / 1000
    model.append(Part(strands([line], 0.00135, (0, 0, 1.0), 10), STEEL))
    a, share = np.arange(288) * math.tau / 288, np.linspace(0, 1, 7)[:, None]
    for z, wide, seed in ((0.1290, 0.0125, 0), (0.1262, 0.0155, 2)):
        turn = 13 * a + seed + 0.9 * np.sin(2 * a + seed) + 0.5 * np.sin(5 * a)
        ruffle = share**1.1 * (0.0034 * np.sin(turn) + 0.0007 * np.sin(2 * turn + 0.6)) * (1 + 0.25 * np.sin(3 * a + 1))
        r = 0.0135 + wide * share * (1 + 0.05 * np.sin(5 * a + seed)) + 0.0012 * share * np.cos(turn)
        top, low = (polar(r, a, z + ruffle - 0.003 * share + lift) for lift in (0.0003, -0.0003))
        model += [skin(top[::-1], FRILL), skin(low, FRILL)]
    # The head: mohair, and a face that was pressed from rubber
    def mirrored(p):
        q = p.copy()
        q[:, 1] = np.abs(q[:, 1])
        return q

    def scalp(p):
        return lumps(p, [((-2, 0, 159), (28.5, 31.5, 29)), ((0, 0, 143), (24, 26, 16))], (), 4.0) + 1.0 * fine.humps(p, 13.0, 6, 2).astype(np.float32)

    coat = cast(scalp, (-34, -36, 124), (34, 36, 192), 2.4)
    model += laid(coat, FUR[0])

    def lie(at):
        tufts = np.column_stack([fine.humps(at, 0.008, seed, 2) for seed in (21, 22, 23)])
        return 0.6 * tufts + (at - (0, 0, 0.158)) * (14, 16, 0) + (-0.25, 0, -1.0)

    def grows(at):
        x, y, z = at.T * 1000
        return ~((x > 8) & ((np.abs(y) / 21.5) ** 2 + ((z - 156) / 25) ** 2 < 1)) & (z > 131)

    for k, (colour, count) in enumerate(zip(FUR, (3800, 4800, 2400))):
        model.append(Part(combed(coat, lie, count, 0.0058, 11 + k, 0.00018, grows), colour._replace(stuff="", lay="")))

    def face(p):
        q = mirrored(p)
        found = lumps(q, [((13, 0, 157), (15.5, 22.0, 25)), ((21.5, 0, 147), (13.0, 19.0, 12.5)), ((20.5, 9.5, 168), (8.5, 10.5, 9.5)), ((31.5, 0, 156), (3.2, 5.6, 3.2))], [((28.5, 0, 177), (25.5, 15.5, 175), 2.4, 1.8)], 2.4)
        mouth = np.sqrt((q[:, 1] / 14.2) ** 2 + ((q[:, 2] - 145.2 - 0.022 * q[:, 1] ** 2) / 4.6) ** 2 + 1e-6)
        found = -blended([-found, np.maximum((mouth - 1) * 4.2, 28.6 - q[:, 0])], 0.7)
        eye = np.linalg.norm(q - np.float32((26.0, 9.5, 168)), axis=1)
        found = np.maximum(found, 7.3 - eye)
        lid_ = np.sqrt((np.sqrt(((q - np.float32((26.0, 9.5, 168)))[:, 1:] ** 2).sum(axis=1) + 1e-6) - 6.5) ** 2 + (q[:, 0] - 28.4) ** 2) - 1.2
        return blended([found, lid_], 0.8) + 2.0 * np.exp(-((q - np.float32((34.2, 2.7, 154.6))) ** 2).sum(axis=1) / 2.8) + 0.25 * fine.humps(p, 5.0, 4, 3)

    model += aged(refined(cast(face, (3, -24, 128), (38, 24, 186), 1.4), face), RUBBERY, (0.03, 0.12))

    def ears(p):
        q = mirrored(p)
        whole, bowl = lumps(q, [((-3, 38.0, 162), (5.0, 11.0, 13.0))], (), 1.0), 9.2 - np.sqrt(((q - np.float32((6.5, 42.0, 161.5))) ** 2 / np.float32((1.0, 1.25, 1.4))).sum(axis=1))
        return -blended([-whole, -bowl], 0.9)

    model += laid(cast(ears, (-10, -50, 146), (6, 50, 178), 1.4), VINYL)
    model.append(Part(moved(ball((0.0030, 0.0130, 0.0050), sides=18), (0.0268, 0, 0.1462)), paint("3c0d0e", rough=0.5)))
    y = np.linspace(-0.0112, 0.0112, 9)
    ivory = [moved(rounded_block((0.0013, 0.00135, 0.0023 - 7.0 * u * u), 0.0004), (0.0322 - 38 * u * u, u, 0.1478 + 19 * u * u), -u * 60) for u in y]
    model.append(Part(join(*ivory), real("Plastic010", "c9b488", rough=0.26, coat=0.5)))
    model += [part for s in (1, -1) for part in _eye((0.0260, s * 0.0095, 0.1680), (1.0, s * 0.12, -0.10), 0.0066, "6b3a12")]
    # The crank
    wire = finer(bent([(0, -0.045, 0.044), (0, -0.060, 0.044), (0.018, -0.060, 0.044), (0.018, -0.080, 0.044)], 0.004, 5), 0.0015)
    model += [Part(tube(wire, 0.0019, 12), STEEL), turned([(0, -0.0065), (0.0030, -0.0065), (0.0046, -0.0050), (0.0060, -0.0010), (0.0062, 0.0020), (0.0050, 0.0055), (0.0022, 0.0068), (0, 0.0070)], RED, (0.018, -0.0755, 0.044), (0, 1.0, 0), 28)]
    model.append(Part(join(moved(cylinder(0.0078, 0.0007, sides=30), (0, -0.0468, 0.044), 0, 0, math.pi / 2), many(screw(0.0011, 0.0006), [(s * 0.0056, -0.0474, 0.044) for s in (1, -1)], (0, -1.0, 0))), BRASS))
    return grounded(model)


def _eye(at, out, radius: float, iris: str) -> Model:
    """An eye of glass, as dolls have them."""
    v, f = fine.globe(20)
    at, out = np.asarray(at, dtype=float), np.asarray(out, dtype=float) / np.linalg.norm(out)
    side = np.linalg.norm(v - out, axis=1)
    white = Skin(v * radius + at, f, np.zeros((len(v), 2)), v)
    pupil, more = parted(white, side - 0.34)
    ring_, eye = parted(more, np.linalg.norm((more[0] - at) / radius - out, axis=1) - 0.68)
    return [Part(tuple(part), paint(colour, rough=0.04, coat=1.0)) for part, colour in ((pupil, "080606"), (ring_, iris), (eye, "cfc4a8"))]


# ---------------------------------------------------------------- the hand with a face


HONEY = [real("dry_ground_01", c, rough=r, wide=0.13, bump=0.06, coat=0.9) for c, r in (("94815c", 0.18), ("84683f", 0.12), ("65492a", 0.10), ("3f2915", 0.10))]  # a glaze that is thin on edges and lies deep in folds


@lean
def handface() -> Model:
    """A hand of stoneware with a face in its palm, dipped in honey-coloured glaze. Its eyes are glass."""
    tops = (-29.0, 168, 9.0), (-9.8, 186, 9.8), (9.8, 182, 9.8), (28.5, 160, 8.5)

    def far(p):
        rods = [((0, 0, 10), (0, 0, 60), 21.5, 19.5), ((2, 26, 78), (4, 50, 98), 12.6, 10.2), ((4, 50, 98), (4.5, 58, 122), 10.2, 8.4)]
        for y, top, fat in tops:
            rods += [((-1, 0.94 * y, 104), (0, y, 140), fat + 0.8, fat), ((0, y, 140), (1.5, y * 1.01, top), fat, 0.88 * fat)]
        balls = [((0, 0, 88), (17.0, 38.0, 40)), ((4, 24, 72), (13, 12, 18)), ((3, -26, 74), (12, 10, 20)), *(((-1.5, y, 141), (8.4, fat, 6.5)) for y, _, fat in tops)]
        d = lumps(p, balls, rods, 2.4) + 0.8
        # Folds of the fingers in front, knuckles behind
        front = np.clip(p[:, 0] / 5, 0, 1)
        for y, top, fat in tops:
            near = np.exp(-(((p[:, 1] - y) / (0.8 * fat)) ** 4))
            for z in (0.18, 0.50, 0.56):
                d += 0.85 * front * near * np.exp(-(((p[:, 2] - (top + (112 - top) * (1 - z)) - 0.02 * (p[:, 1] - y) ** 2) / 1.1) ** 2))
            nail = np.sqrt(((p[:, 1] - y) / (0.62 * fat)) ** 2 + ((p[:, 2] - top + 1) / 8.5) ** 2 + 1e-6) - 1
            d += np.where(p[:, 0] < -3, 0.7 * np.exp(-((nail * 5) ** 2)), 0)
        # The face
        q = p.copy()
        q[:, 1] = np.abs(q[:, 1])
        nose = lumps(q, [((20.0, 0, 80), (7.5, 5.6, 6.5)), ((17.5, 4.6, 78.5), (5, 3.4, 3.6))], [((15.5, 0, 100), (21.5, 0, 83), 3.4, 4.2)], 1.6)
        brow = lumps(q, (), [((17.0, 6, 111.5), (15.0, 24, 110), 3.6, 2.6)], 1.5)
        lids = np.maximum(np.linalg.norm(q - np.float32((12.0, 15.0, 100)), axis=1) - 11.8, 101.5 - q[:, 2] + 0.10 * (q[:, 1] - 15))
        pouch = np.maximum(np.linalg.norm(q - np.float32((12.0, 15.0, 100)), axis=1) - 11.2, q[:, 2] - 95.5)
        lips = lumps(q, (), [((20.0, 0, 69.6), (15.5, 13.5, 67.2), 3.3, 1.8), ((19.8, 0, 63.6), (15.5, 13.0, 66.0), 3.6, 1.8)], 0.8)
        d = blended([d, nose, brow], 1.8)
        d = np.maximum(d, 10.2 - np.linalg.norm(q - np.float32((12.0, 15.0, 100)), axis=1))
        d = blended([d, lids, pouch, lips], 0.9)
        return d + 0.35 * fine.humps(p, 16.0, 2, 3)

    mesh = refined(cast(far, (-30, -46, 14), (32, 72, 200), 2.0), far, 18)
    lips = np.maximum(np.abs(mesh[0][:, 1]) / 0.0150 - 1, np.maximum(np.abs(mesh[0][:, 2] - 0.0667) / 0.0068 - 1, 0.0150 / np.maximum(mesh[0][:, 0], 1e-4) - 1)) * 0.01 + 0.0012 * fine.humps(mesh[0], 0.004, 3, 2)
    red, rest = parted(mesh, lips)
    model = [*laid(red, real("dry_ground_01", "6d1a14", rough=0.10, wide=0.42, bump=0.10, coat=0.9)), *aged(rest, HONEY, (-0.045, 0.012, 0.050))]
    model += [part for s in (1, -1) for part in _eye((0.0120, s * 0.0150, 0.1000), (1.0, -s * 0.10, 0.02), 0.0104, "2f5a4a")]
    model += quarried(spun(finer([(0, 0.0), (0.0385, 0.0), (0.0400, 0.0018), (0.0400, 0.0105), (0.0388, 0.0125), (0.0352, 0.0135), (0.0340, 0.0150), (0.0225, 0.0152), (0.0215, 0.0165), (0, 0.0165)], 0.004), NERO, 96).mesh, NERO, 7)
    return [*model, *plaque((0.0397, 0, 0.0063), 0.0090, 0.0028)]


# ---------------------------------------------------------------- the mug of uranium glass


def _brewed(q: np.ndarray):
    """What is in the mug, unrolled: thick and green, paler towards the top, with chains of bubbles that rise."""
    u, z = q.T
    at = np.column_stack([29.4 * np.cos(u / 92.5 * math.pi), 29.4 * np.sin(u / 92.5 * math.pi), z]).astype(np.float32)
    cloud = fine.humps(at * np.float32((1, 1, 0.5)), 24.0, 3, 4)
    colour = shade(np.clip(z / 84 * 0.85 + 0.16 * cloud, 0, 1), "56681a", "728522", "8f9f36", "abb655", "c4cb82")
    rng, spots = np.random.default_rng(6), []
    for _ in range(46):
        long = rng.integers(4, 26)
        spots.append(np.column_stack([rng.uniform(-92, 92) + rng.normal(0, 0.5, long), rng.uniform(2, 60) + np.cumsum(rng.uniform(0.8, 3.4, long)), rng.uniform(0.18, 0.62, long)]))
    spots = np.vstack([*spots, np.column_stack([rng.uniform(-92, 92, 700), 84 - 7 * rng.uniform(size=700) ** 2, rng.uniform(0.2, 1.1, 700)])])
    gap, which = cKDTree(spots[:, :2]).query(q, k=3)
    r = spots[which, 2]
    rim, inside = np.exp(-(((gap - r) / 0.12) ** 2)).max(axis=1), (gap < r).any(axis=1)
    return colour * (1 - 0.25 * inside)[:, None] + 0.34 * rim[:, None] * rgb("e6eca8"), 0.2 * rim, 0.12, 0.0


BREWED = imagined("brew", 0.185, 0.084, _brewed, "71871c", 6000.0, coat=1.0)
BREW, LIT = paint("97a63a", rough=0.10, coat=1.0), paint("8a9c34", rough=0.30, glow=0.05)


@lean
def uranium_mug() -> Model:
    """A mug of heavy pressed uranium glass with gilded edges, and the sign of an atom laid onto it in gold."""
    outer = finer(bent([(0, 0.0014), (0.0255, 0.0014), (0.0270, 0.0), (0.0300, 0.0), (0.0345, 0.0070), (0.0345, 0.1105), (0.0332, 0.1130), (0.0316, 0.1130), (0.0303, 0.1110), (0.0298, 0.0160), (0.0255, 0.0110), (0, 0.0100)], 0.0014, 4), 0.0017)

    def pressed(a, r, z):
        s = (a * 16 / math.tau) % 1 - 0.5
        low, high = np.clip((0.0300 - 0.007 * (2 * s) ** 2 - z) / 0.003, 0, 1) * np.clip((z - 0.005) / 0.005, 0, 1), np.clip((z - 0.0900 - 0.006 * (2 * s) ** 2) / 0.003, 0, 1) * np.clip((0.1085 - z) / 0.002, 0, 1)
        flute = 0.0029 * np.sqrt(np.maximum(1 - (2 * s) ** 2, 0)) * (low + 0.55 * high)
        star = 0.0009 * np.abs(np.cos(10 * a)) * np.clip(r / 0.02, 0, 1)
        return np.where(r > 0.0315, -flute + 0.00012 * np.sin(5 * a + 90 * z), np.where((z < 0.0025) & (r < 0.0255), -star, 0))

    body = _pressed_glass(outer, pressed, 176)
    path = curve([(0.0310, 0, 0.0950), (0.0400, 0, 0.0995), (0.0530, 0, 0.1010), (0.0660, 0, 0.0890), (0.0690, 0, 0.0640), (0.0600, 0, 0.0390), (0.0450, 0, 0.0265), (0.0310, 0, 0.0235)], 72)
    t, along = np.linspace(0, 1, len(path)), np.gradient(path, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    inwards, flare, b = np.cross((0, 1.0, 0), along), 1 + 0.55 * np.exp(-t / 0.05) + 0.55 * np.exp(-(1 - t) / 0.05), np.arange(28) * math.tau / 28
    rings = [p + f * (0.0062 * np.cos(b)[:, None] * (0, -1.0, 0) + (0.0046 + 0.0007 * np.abs(np.cos(2 * b)))[:, None] * np.sin(b)[:, None] * n) for p, n, f in zip(path, inwards, flare)]
    model = [Part(join(body.mesh, skin(np.array(rings), VASELINE).mesh), body.colour)]
    model += [_gilded(body, (outer[:, 1] > 0.1085) & (outer[:, 0] > 0.0312), 2)._replace(colour=GILT._replace(lay="own")), _gilded(body, (outer[:, 1] > 0.0008) & (outer[:, 1] < 0.0052) & (outer[:, 0] > 0.0295), 5)._replace(colour=GILT._replace(lay="own"))]
    # The sign of the atom, on the side away from the handle
    a, wires = np.linspace(0, math.tau, 73), []
    for k in range(3):
        u, v = 0.0205 * np.cos(a), 0.0082 * np.sin(a)
        c, s = math.cos(k * math.pi / 3 + 0.52), math.sin(k * math.pi / 3 + 0.52)
        y, z = c * u - s * v, s * u + c * v
        wires.append(polar(0.0347 + 0.0004 * np.sin(2 * a + k), math.pi + y / 0.0347, 0.0600 + z))
    model.append(Part(join(*(tube(w, 0.00085, 10) for w in wires)), GILT))
    model.append(turned([(0.0052, -0.001), (0.0052, 0.0006), (0.0040, 0.0022), (0.0020, 0.0030), (0, 0.0032)], GILT, (-0.0343, 0, 0.0600), (-1.0, 0, 0), 30))
    electrons = polar(0.0349, math.pi + np.array([0.0205 * math.cos(0.52), 0.0205 * math.cos(0.52 + math.pi / 3 + math.pi), 0.0205 * math.cos(0.52 + math.tau / 3)]) / 0.0347, 0.0600 + np.array([0.0205 * math.sin(0.52), 0.0205 * math.sin(0.52 + math.pi / 3 + math.pi), 0.0205 * math.sin(0.52 + math.tau / 3)]))
    model.append(Part(join(*(ball(0.0021, tuple(at), 14) for at in electrons)), GILT))
    knop = smooth([(0, 0), (0.0050, 0), (0.0055, 0.0009), (0.0046, 0.0018), (0.0032, 0.0025), (0.0036, 0.0034), (0.0054, 0.0052), (0.0060, 0.0080), (0.0052, 0.0106), (0.0034, 0.0122), (0.0017, 0.0128), (0.0014, 0.0137), (0, 0.0141)], 4) - (0, 0.0012)
    for k, near in ((1.0, (0.0500, 0, 0.1060)), (0.86, (0.0640, 0, 0.0320))):  # each stands on the handle
        i = np.linalg.norm(path - near, axis=1).argmin()
        model.append(turned(k * knop, GILT, path[i] - 0.0049 * inwards[i], -inwards[i], 44))
    # What is in it, and the light that the glass catches in its foot
    model.append(wrapped(finer([(0.0250, 0.0118), (0.0290, 0.0168), (0.0294, 0.0960)], 0.009), BREWED, 72))
    model.append(spun(finer([(0.0294, 0.0958), (0.0297, 0.0984), (0.0288, 0.0976), (0.0270, 0.0972), (0, 0.0970)], 0.003), BREW, 72, lambda a, r, z: np.where(z > 0.0965, 0.00025 * np.sin(3 * a + 200 * r), 0)))
    model.append(spun(smooth([(0, 0.0024), (0.0262, 0.0026), (0.0298, 0.0056), (0.0286, 0.0090), (0, 0.0094)], 5), LIT, 64))
    rng = np.random.default_rng(3)
    foam = [(r * math.cos(b), r * math.sin(b), 0.0972) for r, b in zip(0.0288 - 0.010 * rng.uniform(size=90) ** 3, rng.uniform(0, math.tau, 90))] + [(*(0.022 * rng.normal(0, 0.45, 2)), 0.0969) for _ in range(20)]
    model.append(Part(many(fine.globe(5), foam, size=0.0005 + 0.0016 * rng.uniform(size=len(foam)) ** 2), paint("dfe6b4", rough=0.03, clear=0.75)))
    return grounded(model)


# ---------------------------------------------------------------- the burger of gems


AMBER = real("Marble021", "996535", rough=0.10, wide=0.17, coat=1.0)
CRUMB = real("Marble021", "cba468", rough=0.22, wide=0.17, coat=0.6)
BRILLIANT = [paint(c, rough=0.03, metal=m, coat=1.0) for c, m in (("eef2f3", 0.0), ("b9c3c8", 1.0), ("7f8b92", 1.0), ("d9e4ea", 0.0))]  # facets of diamonds, each of which throws back another light
JADE = real("Onyx010", "2b6a48", rough=0.13, wide=0.22, coat=1.0)
GARNET, RUBY, TOPAZ = paint("3b120c", rough=0.06, coat=1.0), paint("a3122c", rough=0.03, clear=0.55, glow=0.03), paint("e89a24", rough=0.03, clear=0.62, glow=0.03)
SILVERED = real("Metal012", "a9a59b", rough=0.16, wide=0.2)


def _stone(radius: float, high: float, sides: int, at: float, seed: int, colour: Paint, table=0.80) -> Part:
    """A flat round stone with facets all around, no two of them alike."""
    rng, rows = np.random.default_rng(seed), []
    for share, z, turn in ((table, -1.0, 0), (0.95, -0.62, 0.5), (1.0, -0.10, 0), (1.0, 0.16, 0.5), (0.94, 0.62, 0), (table, 1.0, 0.5)):
        a = (np.arange(sides) + turn + rng.uniform(-0.07, 0.07, sides)) * math.tau / sides
        rows.append(polar(radius * share * rng.uniform(0.985, 1.0, sides), a, at + z * high))
    return Part(facets(swept(np.array(rows))), colour)


@lean
def gem_burger() -> Model:
    """What it says: a bun of amber-coloured onyx set with diamonds, a leaf of jade, a slice of garnet, one of topaz and one of ruby, on a silver foot."""
    dish = finer(bent([(0, 0.0003), (0.0195, 0.0003), (0.0220, 0.0), (0.0224, 0.0014), (0.0205, 0.0036), (0.0120, 0.0072), (0.0096, 0.0105), (0.0112, 0.0150), (0.0230, 0.0192), (0.0440, 0.0222), (0.0468, 0.0232), (0.0470, 0.0248), (0.0440, 0.0246), (0.0330, 0.0238), (0, 0.0236)], 0.0010, 4), 0.0012)
    model = [spun(dish, SILVERED, 144, lambda a, r, z: 0.0007 * np.maximum(np.cos(40 * a), -0.2) * np.exp(-(((r - 0.0462) / 0.0014) ** 2)) * (z > 0.02))]
    uneven = lambda seed: lambda a, r, z: 0.0008 * np.sin(2 * a + seed) + 0.0005 * np.sin(5 * a + 90 * z + seed) + 0.0002 * np.sin(11 * a - 130 * z)  # noqa: E731
    whole = lambda part: laid(part.mesh, part.colour)  # noqa: E731
    model += whole(spun(finer(np.vstack([(0, 0.0244), smooth([(0.0270, 0.0244), (0.0322, 0.0256), (0.0350, 0.0295), (0.0351, 0.0345), (0.0338, 0.0378), (0.0310, 0.0390)], 6), (0, 0.0391)]), 0.0016), AMBER, 96, uneven(1)))
    model += whole(spun([(0, 0.0393), (0.0200, 0.0394), (0.0322, 0.0391)], CRUMB, 48))
    # A leaf that is frilled at its edge
    a, share = np.arange(220) * math.tau / 220, np.linspace(0, 1, 13)[:, None]
    wave = share**1.5 * (0.0031 * np.sin(9 * a + 0.6 * np.sin(2 * a)) + 0.0014 * np.sin(23 * a + 1) + 0.0006 * np.sin(47 * a))
    r = 0.0200 + 0.0162 * share * (1 + 0.06 * np.sin(4 * a + 1) + 0.03 * np.sin(17 * a))
    rib = 0.0005 * np.exp(-((np.abs(np.sin(8 * a + 0.3 * share)) / 0.10) ** 2)) * share
    top, low = (polar(r, a, 0.0438 + wave + rib + lift - 0.0010 * share) for lift in (0.0008 * (1 - 0.6 * share), -0.0008 * (1 - 0.6 * share)))
    model += [skin(np.concatenate([low, top[::-1]]), JADE)]
    model.append(_stone(0.0348, 0.0048, 13, 0.0515, 1, GARNET, 0.88))
    corners = np.array([(1, -0.94), (1, 0.94), (0.94, 1), (-0.94, 1), (-1, 0.94), (-1, -0.94), (-0.94, -1), (0.94, -1)])
    cheese = [np.column_stack([half * corners, np.full(8, z)]) for half, z in ((0.0243, 0.0554), (0.0265, 0.0562), (0.0265, 0.0578), (0.0243, 0.0588))]
    model.append(Part(moved(facets(swept(np.array(cheese))), yaw=math.pi / 4), TOPAZ))
    model.append(_stone(0.0340, 0.0044, 16, 0.0632, 4, RUBY, 0.86))
    crown = finer(np.vstack([(0, 0.0680), smooth([(0.0310, 0.0680), (0.0338, 0.0690), (0.0353, 0.0728), (0.0349, 0.0790), (0.0322, 0.0862), (0.0270, 0.0926), (0.0190, 0.0972), (0.0098, 0.0994), (0, 0.1000)], 6)]), 0.0016)
    model += whole(spun(crown, AMBER, 112, uneven(4)))
    # Diamonds for seeds, each in a rim of gold
    rng = np.random.default_rng(5)
    t, b = 0.12 + 0.76 * (np.arange(17) + rng.uniform(-0.25, 0.25, 17)) / 16, 2.4 * np.arange(17) + rng.uniform(-0.25, 0.25, 17)
    top = crown[crown[:, 1] > 0.0790]
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(top, axis=0), axis=1))])
    r, z = (np.interp(1 - (1 - t) ** 0.6, far / far[-1], top[:, k]) for k in (0, 1))  # evenly over the round top
    slope = np.gradient(top, axis=0)
    slope = np.column_stack([np.interp(z, top[:, 1], slope[:, 1]), np.interp(z, top[:, 1], -slope[:, 0])])
    at, out = polar(r, b, z), polar(slope[:, 0], b, slope[:, 1])
    n = 8
    gem = facets(swept(np.array([polar(r, (np.arange(n) + s) * math.tau / n, z) for r, z, s in ((0.0004, -0.0022, 0), (0.0030, 0.0004, 0), (0.0030, 0.0007, 0.5), (0.0024, 0.0016, 0), (0.0016, 0.0019, 0.5))])))
    rim = spun([(0.0030, -0.0010), (0.0036, -0.0006), (0.0037, 0.0004), (0.0033, 0.0009), (0.0030, 0.0007)], JEWEL, 24)
    size, turn = rng.uniform(0.85, 1.12, 17), rng.uniform(0, 6, 17)
    v, f = many(gem, at, out, turn, size)[:2]
    kind = rng.integers(0, len(BRILLIANT), len(f))
    model += [Part((v[f[kind == k]].reshape(-1, 3), np.arange(3 * (kind == k).sum()).reshape(-1, 3)), colour) for k, colour in enumerate(BRILLIANT)]
    model.append(Part(many(rim.mesh, at, out, turn, size), JEWEL))
    return grounded(model)
