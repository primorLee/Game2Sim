# Adapted from Game2Sim repo-arctic-station (Apache-2.0).
"""Photographed surfaces and scanned models, and how they come onto our own shapes.

    OAK = real("medieval_wood")                       a surface as it was photographed
    OAK = real("medieval_wood", "5a3524", coat=0.5)   the same, brought to a colour, and varnished
    model = scan("wooden_lantern_01", size=(0.28, None, None))   a scanned lamp, 0.28 m wide

The files are free for any use (CC0). They come from polyhaven.com and ambientcg.com and are not part
of the code: get_assets.py brings them into the folder `downloads` of the task, or to where FW_REAL
says. What we know of them is in stuffs.json. The render pass requires the complete cache.

They are for the eye only. What is solid, how heavy things are and where a hand can hold them stays
with our own simple shapes.
"""

from __future__ import annotations

import functools
import json
import os
from pathlib import Path
from typing import NamedTuple

import numpy as np

from env.paint import Paint, paint
from env.shapes import (
    Mesh,
    Model,
    Part,
    Skin,
    block,
    bounds,
    corner_normals,
    moved,
    scaled,
    shapes_in,
)

ROOT = Path(
    os.environ.get("FW_REAL") or Path(__file__).resolve().parents[1] / "downloads"
)
LISTS = Path(__file__).with_name("stuffs.json")
EDGE = 0.004  # metres, by which sharp edges of blocks are rounded off, at most


@functools.cache
def known() -> dict:
    return (
        json.loads(LISTS.read_text(encoding="utf-8"))
        if LISTS.exists()
        else {"surfaces": {}, "models": {}}
    )


# ---------------------------------------------------------------- surfaces


def real(name: str, colour: str | None = None, **more) -> Paint:
    """A photographed surface, as it is or brought to a colour. `more` are fields of Paint."""
    about = known()["surfaces"].get(name)
    if about is None:
        if known()["surfaces"]:
            raise KeyError(f"there is no photograph {name!r}, see stuffs.json")
        return paint(colour or "808080", **more)
    more = {"rough": about["rough"], "metal": about["metal"], **more}
    return paint(colour or about["colour"], stuff=name, **more)


class Photographs(NamedTuple):
    colour: Path | None
    normal: Path | None
    arm: (
        Path | None
    )  # shade in corners, roughness and metal, as its red, green and blue
    average: tuple[float, float, float]  # of the colour, as on a screen
    rough: float
    metal: float
    wide: tuple[float, float]  # metres
    grain: str = ""  # "u" or "v": which way the grain runs
    cut: Path | None = None  # where it is there at all, as with leaves
    soft: bool = False  # it fades out instead of ending sharply
    glass: bool = False
    shine: Path | None = None  # the light that it gives off itself
    strength: float = 0.0


def sky(name: str) -> tuple[Path, float] | None:
    """The photograph of a sky, and what makes all of them equally bright. None if it is not here."""
    about = known().get("skies", {}).get(name)
    return (
        (ROOT / about["file"], 1.0 / about["bright"])
        if about and (ROOT / about["file"]).exists()
        else None
    )


def tint(colour: Paint, photos: Photographs) -> tuple[np.ndarray, float]:
    """What a photograph is multiplied with, red, green and blue, so that it comes to a paint's colour
    on average, and how much of its own colour is taken out of it before that."""
    goal = np.array([colour.red, colour.green, colour.blue]) ** 2.2
    have = np.maximum(np.array(photos.average) ** 2.2, 2e-3)
    if np.abs(goal - have).max() < 0.003:
        return np.ones(3), 0.0
    ratio = np.maximum(goal, 1e-4) / have
    grey = float(
        np.clip((ratio.max() / ratio.min() - 1.6) / 2.4, 0, 0.92)
    )  # the further its hue has to go, the less of its own stays
    return np.minimum(goal / (have * (1 - grey) + have.mean() * grey), 6.0), grey


@functools.cache
def photographs(stuff: str) -> Photographs | None:
    """The files of a surface, or None if they are not here."""
    about = known()["surfaces"].get(stuff)
    if about is None:
        return None
    files = {
        k: ROOT / about[k] if about.get(k) else None
        for k in ("diffuse", "normal", "arm", "cut", "shine")
    }
    if any(f is not None and not f.exists() for f in files.values()):
        return None
    code = about["colour"]
    average = tuple(int(code[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return Photographs(
        files["diffuse"],
        files["normal"],
        files["arm"],
        average,
        about["rough"],
        about["metal"],
        tuple(about["wide"]),
        about.get("grain", ""),
        files["cut"],
        about.get("soft", False),
        about.get("glass", False),
        files["shine"],
        about.get("strength", 0.0),
    )


def wide_of(colour: Paint) -> np.ndarray:
    """How many metres its photograph covers, to the right and up."""
    photos = photographs(colour.stuff) if colour.stuff else None
    if photos is None:
        return np.array([colour.wide or 1.0] * 2)
    return (
        np.array([colour.wide, colour.wide * photos.wide[1] / photos.wide[0]])
        if colour.wide
        else np.array(photos.wide)
    )


# ---------------------------------------------------------------- scanned models


def scan(
    name: str,
    size=(None, None, None),
    turn: float = 0.0,
    only=None,
    back: bool = True,
    tint: str | None = None,
    **more,
) -> Model:
    """A scanned model that looks along +y. It stands on z = 0, centred on x = 0, with its back at
    y = 0 as our furniture has it, or with `back=False` centred on y as well.

    `size` is its width, depth and height; what is None follows the others in proportion. `turn` turns
    it before that, in degrees. `only` names some of its parts (see stuffs.json). `tint` brings it to
    another colour, and `more` are fields of Paint."""
    names = (only,) if isinstance(only, str) else tuple(only) if only else None
    return list(
        _scan(name, tuple(size), turn, names, back, tint, tuple(sorted(more.items())))
    )


@functools.cache  # so that things that are alike share their shapes
def _scan(
    name: str, size, turn: float, names, back: bool, tint: str | None, more
) -> tuple[Part, ...]:
    about = known()["models"].get(name)
    if about is None:
        raise KeyError(f"there is no model {name!r}, see stuffs.json")
    if (ROOT / about["file"]).exists():
        parts = [
            part
            for key, some in _load(name).items()
            if names is None or key in names
            for part in some
        ]
    else:  # a block of its size and colour
        boxes = [
            b for key, b in about["parts"].items() if names is None or key in names
        ]
        low, high = (
            np.min([b[0] for b in boxes], axis=0),
            np.max([b[1] for b in boxes], axis=0),
        )
        parts = [
            Part(
                block(tuple((high - low) / 2), tuple((high + low) / 2)),
                paint(about["colour"]),
            )
        ]
    if not parts:
        raise KeyError(f"{name!r} has no parts {names}, but {list(about['parts'])}")
    model = [Part(moved(p.mesh, yaw=np.radians(turn + 180.0)), p.colour) for p in parts]
    low, high = bounds(model)
    factors = [
        None if want is None else want / max(have, 1e-6)
        for want, have in zip(size, high - low)
    ]
    given = [f for f in factors if f is not None]
    rest = float(np.prod(given)) ** (1 / len(given)) if given else 1.0
    factors = np.array([rest if f is None else f for f in factors])
    offset = (
        -np.array(
            [(low[0] + high[0]) / 2, low[1] if back else (low[1] + high[1]) / 2, low[2]]
        )
        * factors
    )
    found = []
    for mesh, colour in model:
        if tint:
            red, green, blue = (int(tint[i : i + 2], 16) / 255 for i in (0, 2, 4))
            colour = colour._replace(red=red, green=green, blue=blue)
        found.append(
            Part(moved(scaled(mesh, factors), offset), colour._replace(**dict(more)))
        )
    return tuple(found)


@functools.cache
def _load(name: str) -> dict[str, list[Part]]:
    """The parts of a model by the names of its nodes: metres, z up, looking along -y as in the file."""
    return _read(ROOT / known()["models"][name]["file"], name)


_KINDS = {
    5120: np.int8,
    5121: np.uint8,
    5122: np.int16,
    5123: np.uint16,
    5125: np.uint32,
    5126: np.float32,
}
_COUNTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def _read(path: Path, name: str) -> dict[str, list[Part]]:
    """A glTF file. It has y up; we have z up."""
    g = json.loads(path.read_text(encoding="utf-8"))
    buffers = [
        np.fromfile(path.parent / b["uri"], dtype=np.uint8) for b in g["buffers"]
    ]

    def values(number: int) -> np.ndarray:
        about = g["accessors"][number]
        view = g["bufferViews"][about["bufferView"]]
        kind, each = np.dtype(_KINDS[about["componentType"]]), _COUNTS[about["type"]]
        start = view.get("byteOffset", 0) + about.get("byteOffset", 0)
        step = view.get("byteStride", kind.itemsize * each)
        rows = np.lib.stride_tricks.as_strided(
            buffers[view["buffer"]][start:],
            (about["count"], kind.itemsize * each),
            (step, 1),
        )
        found = (
            np.ascontiguousarray(rows)
            .reshape(-1)
            .view(kind)
            .reshape(about["count"], each)
        )
        if about.get("normalized"):
            found = np.maximum(found / np.iinfo(kind).max, -1.0)
        return found

    def matrix(node: dict) -> np.ndarray:
        if "matrix" in node:
            return np.array(node["matrix"], dtype=float).reshape(4, 4).T
        m = np.eye(4)
        x, y, z, w = node.get("rotation", (0, 0, 0, 1))
        turn = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ]
        )
        m[:3, :3] = turn * np.array(node.get("scale", (1, 1, 1)))
        m[:3, 3] = node.get("translation", (0, 0, 0))
        return m

    up = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])  # from y up to z up
    found: dict[str, list[Part]] = {}

    def visit(number: int, above: np.ndarray, called: str) -> None:
        node = g["nodes"][number]
        m, own = above @ matrix(node), node.get("name", str(number))
        for p in g["meshes"][node["mesh"]]["primitives"] if "mesh" in node else ():
            v = (
                values(p["attributes"]["POSITION"]).astype(float) @ m[:3, :3].T
                + m[:3, 3]
            )
            n = values(p["attributes"]["NORMAL"]).astype(float) @ np.linalg.inv(
                m[:3, :3]
            )
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            uv = (
                values(p["attributes"]["TEXCOORD_0"]).astype(float)
                if "TEXCOORD_0" in p["attributes"]
                else np.zeros((len(v), 2))
            )
            f = (
                values(p["indices"]).astype(np.int64).reshape(-1, 3)
                if "indices" in p
                else np.arange(len(v)).reshape(-1, 3)
            )
            if np.linalg.det(m[:3, :3]) < 0:
                f = f[:, ::-1]
            uv = np.column_stack([uv[:, 0], 1.0 - uv[:, 1]])
            material = g["materials"][p["material"]]["name"] if "material" in p else ""
            stuff = f"{name}:{material}"
            about = known()["surfaces"].get(
                stuff, {"colour": "909090", "rough": 0.6, "metal": 0.0}
            )
            colour = paint(
                about["colour"],
                rough=about["rough"],
                metal=about["metal"],
                stuff=stuff,
                lay="own",
            )
            found.setdefault(called or own, []).append(
                Part(Skin(v @ up.T, f, uv, n @ up.T), colour)
            )
        for child in node.get("children", ()):
            visit(child, m, called or (own if "mesh" in node else ""))

    for number in g["scenes"][g.get("scene", 0)]["nodes"]:
        visit(number, np.eye(4), "")
    return found


# ---------------------------------------------------------------- what is drawn of a shape


class Drawn(NamedTuple):
    """Triangles as a renderer wants them, with a normal and a place in the photograph for each vertex."""

    points: np.ndarray
    faces: np.ndarray
    normals: np.ndarray
    uv: np.ndarray | None


def drawn(mesh: Mesh, colour: Paint) -> Drawn:
    """A shape with its sharp edges a little rounded, and where its photograph lies on it."""
    if isinstance(mesh, Skin):
        return Drawn(mesh[0], mesh[1], mesh.normals, mesh.uv)
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    photos = photographs(colour.stuff) if colour.stuff else None
    lay = colour.lay or ("grain" if photos and photos.grain else "upright")
    begins = shapes_in(f)
    blocks, others = _sort(v, f, begins)
    some = (
        [_softened(v, blocks, 0.0 if lay == "upright" and photos else EDGE)]
        if len(blocks)
        else []
    )
    if others.any():
        some.append(
            _plain(
                v,
                f[others],
                np.repeat(np.arange(len(begins) - 1), np.diff(begins))[others],
                lay == "grain" and photos is not None,
            )
        )
    corners, normals, facing, number, axes, half, middle = (
        np.concatenate(columns) for columns in zip(*some)
    )
    uv = None
    if photos:
        uv = _laid(
            corners, facing, number, axes, half, middle, lay, photos, colour.wide
        )
        uv = uv.reshape(-1, 2)
    points = corners.reshape(-1, 3)
    return Drawn(
        points, np.arange(len(points)).reshape(-1, 3), normals.reshape(-1, 3), uv
    )


_BLOCK = block((1.0, 1.0, 1.0))[1]


def _sort(
    v: np.ndarray, f: np.ndarray, begins: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The first vertex of each right-angled block, and which faces belong to something else."""
    others = np.ones(len(f), dtype=bool)
    at = begins[:-1][np.diff(begins) == len(_BLOCK)]
    if not len(at):
        return np.empty(0, dtype=int), others
    rows = at[:, None] + np.arange(len(_BLOCK))
    first = f[rows].min(axis=(1, 2))
    same = (f[rows] - first[:, None, None] == _BLOCK).all(axis=(1, 2))
    at, first, rows = at[same], first[same], rows[same]
    if len(first):
        c = v[first[:, None] + np.arange(8)]
        x, y, z = c[:, 1] - c[:, 0], c[:, 3] - c[:, 0], c[:, 4] - c[:, 0]
        long = np.linalg.norm(np.stack([x, y, z]), axis=2)
        right = np.abs(np.stack([(x * y).sum(1), (y * z).sum(1), (z * x).sum(1)])).max(
            axis=0
        ) < 1e-6 + 1e-3 * long.max(axis=0) * long.min(axis=0)
        whole = np.abs(c[:, 6] - (c[:, 0] + x + y + z)).max(axis=1) < 1e-6
        whole &= np.abs(c[:, 5] - (c[:, 0] + x + z)).max(axis=1) < 1e-6
        good = right & whole & (long.min(axis=0) > 1e-7)
        first, rows = first[good], rows[good]
    others[rows.ravel()] = False
    return first, others


def _template() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """A block with bevelled edges: for each of its 24 vertices the corner's signs and the face it
    belongs to, then triangles, and the way each triangle faces most."""
    corners = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
    signs, face = np.repeat(corners, 3, axis=0), np.tile([0, 1, 2], 8)
    where = {(*map(int, s), int(a)): i for i, (s, a) in enumerate(zip(signs, face))}
    quads, facing = [], []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            ring = []
            for sb, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                corner = [0, 0, 0]
                corner[a], corner[b], corner[c] = s, sb, sc
                ring.append(where[(*corner, a)])
            quads.append(ring)
            facing.append(a)
        for sa in (-1, 1):  # the edges between the faces a and b, along c
            for sb in (-1, 1):
                ring = []
                for sc, side in ((-1, a), (1, a), (1, b), (-1, b)):
                    corner = [0, 0, 0]
                    corner[a], corner[b], corner[c] = sa, sb, sc
                    ring.append(where[(*corner, side)])
                quads.append(ring)
                facing.append(a)
    triangles = [t for q in quads for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]
    ways = [a for a in facing for _ in range(2)]
    for s in corners:
        triangles.append(tuple(where[(*map(int, s), a)] for a in range(3)))
        ways.append(0)
    triangles = np.array(triangles)
    points = signs * np.where(face[:, None] == np.arange(3), 1.0, 0.8)
    out = np.cross(
        points[triangles[:, 1]] - points[triangles[:, 0]],
        points[triangles[:, 2]] - points[triangles[:, 0]],
    )
    inward = (out * points[triangles].mean(axis=1)).sum(axis=1) < 0
    triangles[inward] = triangles[inward][:, ::-1]
    return signs, face, triangles, np.array(ways)


_SIGNS, _FACE, _TRIANGLES, _WAYS = _template()


def _softened(v: np.ndarray, first: np.ndarray, most: float):
    """Blocks with their edges rounded off: corners and normals of all triangles, the axis that each
    triangle faces, which block it belongs to, and the axes, half sizes and middle of that."""
    c = v[first[:, None] + np.arange(8)]
    sides = np.stack([c[:, 1] - c[:, 0], c[:, 3] - c[:, 0], c[:, 4] - c[:, 0]], axis=1)
    long = np.linalg.norm(sides, axis=2)
    axes, half, middle = sides / long[:, :, None], long / 2, c.mean(axis=1)
    by = np.where(
        long.max(axis=1) > 2.2, 0.0, np.minimum(most, 0.14 * long.min(axis=1))
    )
    inset = np.where(_FACE[:, None] == np.arange(3), 0.0, 1.0)
    points = _SIGNS * (half[:, None] - by[:, None, None] * inset)
    points = np.einsum("nvk,nkj->nvj", points, axes) + middle[:, None]
    normals = _SIGNS[np.arange(24), _FACE][None, :, None] * axes[:, _FACE]
    flat = np.where(by == 0.0)[0]
    corners, turned_to = points[:, _TRIANGLES], normals[:, _TRIANGLES]
    keep = np.ones(corners.shape[:2], dtype=bool)
    keep[np.ix_(flat, np.flatnonzero(_bevels()))] = False  # they have no size
    count = keep.sum(axis=1)
    whose = np.repeat(np.arange(len(first)), count)
    ways = np.broadcast_to(_WAYS, corners.shape[:2])[keep]
    return (
        corners[keep],
        turned_to[keep],
        ways,
        whose,
        axes[whose],
        half[whose],
        middle[whose],
    )


@functools.cache
def _bevels() -> np.ndarray:
    """Which triangles of the template lie on a bevel."""
    return np.array([len({int(_FACE[i]) for i in t}) > 1 for t in _TRIANGLES])


def _plain(v: np.ndarray, f: np.ndarray, whose: np.ndarray, turned: bool):
    """The same for shapes of any other kind, whose axes are those of the model. If `turned`, sticks that stand
    askew have axes of their own."""
    normals = corner_normals(v, f).reshape(-1, 3, 3)
    corners = v[f]
    flat = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    _, number = np.unique(whose, return_inverse=True)
    axes = (
        _leaning(flat, number)
        if turned
        else np.broadcast_to(np.eye(3), (number.max() + 1, 3, 3))
    )[number]
    ways = np.abs(np.einsum("nj,nkj->nk", flat, axes)).argmax(axis=1)
    along = np.einsum("nvj,nkj->nvk", corners, axes)
    low, high = (
        np.full((number.max() + 1, 3), np.inf),
        np.full((number.max() + 1, 3), -np.inf),
    )
    np.minimum.at(low, number, along.min(axis=1))
    np.maximum.at(high, number, along.max(axis=1))
    middle = np.einsum("nk,nkj->nj", ((high + low) / 2)[number], axes)
    return (
        corners,
        normals,
        ways,
        number + 100000,
        axes,
        ((high - low) / 2)[number],
        middle,
    )


def _leaning(flat: np.ndarray, number: np.ndarray) -> np.ndarray:
    """The axes of each shape. Those of a stick follow the stick: hardly any of its surface faces that way."""
    count = number.max() + 1
    axes = np.broadcast_to(np.eye(3), (count, 3, 3)).copy()
    size = np.linalg.norm(flat, axis=1)
    out = flat / np.maximum(size, 1e-12)[:, None]
    faces = np.zeros((count, 3, 3))
    np.add.at(faces, number, size[:, None, None] * out[:, :, None] * out[:, None, :])
    much, ways = np.linalg.eigh(faces)
    stick = ways[:, :, 0]
    askew = (much[:, 0] < 0.3 * much[:, 1]) & (np.abs(stick).max(axis=1) < 0.9986)
    if not askew.any():
        return axes
    order = np.lexsort(
        (np.where(np.abs((out * stick[number]).sum(axis=1)) < 0.3, size, 0.0), number)
    )
    widest = out[
        order[np.append(np.flatnonzero(np.diff(number[order])), len(order) - 1)]
    ]  # of each shape
    side = widest - stick * (widest * stick).sum(axis=1, keepdims=True)
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    axes[askew] = np.stack([stick, side, np.cross(stick, side)], axis=1)[askew]
    return axes


def _laid(
    corners,
    ways,
    number,
    axes,
    half,
    middle,
    lay: str,
    photos: Photographs,
    wide: float,
) -> np.ndarray:
    """Where each corner lies in the photograph, which repeats after every whole number."""
    rows = np.arange(len(corners))
    size = (
        np.array([wide, wide * photos.wide[1] / photos.wide[0]])
        if wide
        else np.array(photos.wide)
    )  # as in `wide_of`
    if lay == "grain":
        c = np.einsum(
            "nkj,nij->nki", corners - middle[:, None], axes
        )  # along the axes of its own shape
        longest = half.argmax(axis=1)
        along = np.where(ways == longest, (ways + 1) % 3, longest)
        across = 3 - ways - along
        a, b = c[rows, :, along], c[rows, :, across]
        uv = np.stack([b, a] if photos.grain == "v" else [a, b], axis=2) / size
        shift = (
            np.sin(
                np.stack(
                    [
                        number * 12.9898 + middle.sum(axis=1) * 78.233,
                        number * 39.346 + middle.sum(axis=1) * 11.135,
                    ],
                    axis=1,
                )
            )
            * 43.5453
        )
        return uv + (shift - np.floor(shift))[:, None]
    # Upright: right-hand is up x outward, so that nothing is mirrored
    aligned = np.abs(axes).max(axis=2).min(axis=1) > 0.9994
    out = axes[rows, ways]
    flat = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    out = np.where((flat * out).sum(axis=1, keepdims=True) < 0, -out, out)
    top = np.abs(out[:, 2]) > 0.75
    up = np.where(top[:, None], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0])
    up = up - out * (up * out).sum(axis=1, keepdims=True)
    up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-9)
    side = np.cross(up, out)
    start = np.where(aligned[:, None] & (lay != "fit"), 0.0, middle)
    a, b = (
        np.einsum("nkj,nj->nk", corners - start[:, None], side),
        np.einsum("nkj,nj->nk", corners - start[:, None], up),
    )
    if lay == "fit":
        reach = [
            np.abs(np.einsum("nij,nj->ni", axes, d) * half).sum(axis=1)
            for d in (side, up)
        ]
        return (
            np.stack(
                [
                    a / (2 * np.maximum(reach[0], 1e-6))[:, None],
                    b / (2 * np.maximum(reach[1], 1e-6))[:, None],
                ],
                axis=2,
            )
            + 0.5
        )
    if lay == "horizontal":
        a, b = b, -a
    return np.stack([a, b], axis=2) / size
