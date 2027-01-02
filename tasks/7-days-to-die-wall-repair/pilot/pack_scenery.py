"""Packs the scans from Poly Haven for env/real.py. pilot/fetch_scenery.py downloads them.

    python -m pilot.pack_scenery <folder with the downloads>

Shapes go from glTF into MuJoCo's binary .msh with z up, and pictures into JPG files of 1024 pixels. A tree of the
scans has up to 7 million triangles, nearly all of them needles. Here a share of the needles is kept and made
larger, and the trunks get a coarser skin, so that a forest of them can be drawn. See ASSETS.md.
"""
import json
import lzma
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TARGET = Path(__file__).resolve().parent.parent / "env" / "scenery"
KIND = {5126: "<f4", 5125: "<u4", 5123: "<u2"}
MATERIALS = ("weathered_brown_planks", "weathered_planks", "rough_wood", "worn_planks", "forest_ground_04", "dirt", "rusty_corrugated_iron", "pine_bark", "rusty_metal_sheet")
MODELS = ("tree_stump_01", "wooden_crate_02", "barrel_03", "barrel_stove", "old_tyre", "covered_car", "metal_jerrycan", "wooden_lantern_01", "boulder_01", "fern_02", "old_military_crate", "dead_tree_trunk_02")
# tree: the number of its mesh in the file, and for the near and the far kind the share of needles that is kept and how much larger they are
TREES = {"fir_b": ("fir_tree_01", 1, (.063, 2.6), (.02, 4.5)), "fir_c": ("fir_tree_01", 2, (.31, 1.35), (.10, 2.3)), "pine_b": ("pine_tree_01", 1, (.034, 3.2), (.011, 5.5))}
COARSE = {"boulder_01": .035, "dead_tree_trunk_02": .03, "tree_stump_01": .02}  # m, scans that get a coarser skin, to keep the folder small
SKY = "belfast_sunset_puresky"
SKY_TURN = math.radians(180)  # puts the glow of the sun in the north-west, behind the wall
# own choice: the evening of a Blood Moon is red, and the scan is a violet dusk. What is dark in it becomes the first color, and what is bright the last one
SKY_DARKS = ((0, (.0016, .0006, .0010)), (.35, (.007, .0018, .0022)), (.65, (.030, .0052, .0036)), (.88, (.115, .024, .008)), (1, (.36, .12, .04)))


def turn_of(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def read(source, name, only=None, flat=False):
    """The parts of a glTF file as (picture, places, normals, texture places, faces), with z up. `only` takes one mesh, at the origin."""
    folder = source / name
    d = json.loads((folder / f"{name}.gltf").read_text())
    data = [np.memmap(folder / b["uri"], mode="r") for b in d["buffers"]]

    def array(k, wide):
        a = d["accessors"][k]; v = d["bufferViews"][a["bufferView"]]
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        assert v.get("byteStride") in (None, wide * np.dtype(KIND[a["componentType"]]).itemsize)
        return np.frombuffer(data[v["buffer"]], KIND[a["componentType"]], a["count"] * wide, start).reshape(-1, wide)

    def picture(material):
        look = d["materials"][material]["pbrMetallicRoughness"].get("baseColorTexture")
        if look is None:  # the dead branches of the trees have the bark of the trunk
            return None
        return Path(d["images"][d["textures"][look["index"]]["source"]]["uri"]).stem.replace("_1k", "").replace("_diff", "")

    up = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)

    def walk(k, turn, move):
        node = d["nodes"][k]
        t = turn_of(node["rotation"]) if "rotation" in node else np.eye(3)
        t = t * np.array(node.get("scale", (1, 1, 1)))
        here_turn, here_move = turn @ t, move + turn @ np.array(node.get("translation", (0, 0, 0)))
        if "mesh" in node and only in (None, node["mesh"]):
            for p in d["meshes"][node["mesh"]]["primitives"]:
                at = p["attributes"]
                v = array(at["POSITION"], 3).astype(np.float64)
                v = v if only is not None else v @ here_turn.T + here_move
                n = array(at["NORMAL"], 3) @ (np.eye(3) if only is not None else np.linalg.inv(here_turn))
                yield picture(p.get("material", 0)), up(v), up(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)), (array(at["TEXCOORD_0"], 2) if "TEXCOORD_0" in at else np.zeros((len(v), 2))), array(p["indices"], 1).reshape(-1, 3).astype(np.int64)
        for child in node.get("children", ()):
            yield from walk(child, here_turn, here_move)

    for root in d["scenes"][d.get("scene", 0)]["nodes"]:
        yield from walk(root, np.eye(3), np.zeros(3))


def write(name, v, n, t, f):
    head = np.array([len(v), len(n), len(t), len(f)], "<i4")
    (TARGET / f"{name}.msh").write_bytes(head.tobytes() + b"".join(np.ascontiguousarray(a).astype(k).tobytes() for a, k in ((v, "<f4"), (n, "<f4"), (t, "<f4"), (f, "<i4"))))
    return len(f)


def write_needles(name, v, t, f):
    """Needles take most of the room, so they are kept without normals, which env/real.py makes, and with short numbers for their places in the picture."""
    (TARGET / f"{name}.twig").write_bytes(lzma.compress(np.array([len(v), len(f)], "<i4").tobytes() + v.astype("<f4").tobytes() + t.astype("<f2").tobytes() + f.astype("<i4").tobytes(), preset=9))
    return len(f)


def thin(v, n, t, f, share, grow, seed=1):
    """Keeps a share of the separate pieces, such as the needles of a tree, and makes each one larger about its own middle."""
    label = np.arange(len(v))
    while True:
        low = label[f].min(1)
        new = label.copy()
        for k in range(3):
            np.minimum.at(new, f[:, k], low)
        new = new[new]
        if (new == label).all():
            break
        label = new
    names, piece = np.unique(label, return_inverse=True)
    keep = np.random.default_rng(seed).random(len(names)) < share
    count = np.maximum(np.bincount(piece), 1)
    middle = np.stack([np.bincount(piece, v[:, k]) for k in range(3)], 1) / count[:, None]
    v = middle[piece] + (v - middle[piece]) * grow
    f = f[keep[piece[f[:, 0]]]]
    used, f = np.unique(f, return_inverse=True)
    return v[used], n[used], t[used], f.reshape(-1, 3)


def coarse(v, n, t, f, grid):
    """A coarser skin: all corners inside one cube of a grid become one."""
    _, first, same = np.unique(np.floor(v / grid).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    same = same.ravel()
    count = np.bincount(same)[:, None]
    mean = lambda a: np.stack([np.bincount(same, a[:, k]) for k in range(a.shape[1])], 1) / count
    nn = mean(n)
    f = same[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return mean(v), nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9), t[first], f


def picture(path, name):
    """Colors at 1024 pixels, and the pictures of relief and gloss at 512."""
    size = 1024 if name.endswith("_rgb") else 512
    Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS).save(TARGET / f"{name}.jpg", quality=84)


def pictures(folder, done):
    for p in sorted(folder.glob("*.jpg")):
        short = p.stem.replace("_1k", "").replace("_diff", "_rgb").replace("_nor_gl", "_normal").replace("_arm", "_orm")
        if short.rsplit("_", 1)[0] in done:
            picture(p, short)


def sky(path):
    """The panorama as six squares, as MuJoCo orders them, and brightness squeezed into 8 bits."""
    raw = path.read_bytes()
    at = raw.index(b"\n\n") + 2
    end = raw.index(b"\n", at)
    _, high, _, wide = raw[at:end].split()
    high, wide, p = int(high), int(wide), end + 1
    out = np.empty((high, 4, wide), np.uint8)
    for row in range(high):
        p += 4
        for c in range(4):
            x = 0
            while x < wide:
                k = raw[p]
                if k > 128:
                    out[row, c, x:x + k - 128] = raw[p + 1]; x += k - 128; p += 2
                else:
                    out[row, c, x:x + k] = np.frombuffer(raw, np.uint8, k, p + 1); x += k; p += 1 + k
    light = out[:, :3].astype(np.float32) * np.exp2(out[:, 3:4].astype(np.float32) - 136)
    light = light.transpose(0, 2, 1)
    bright = np.log(light @ np.array([.3, .6, .1], np.float32) + 1e-5)
    low, top = np.percentile(bright[:high // 2], (1, 99.3))
    bright = np.clip((bright - low) / (top - low), 0, 1)
    light = np.stack([np.interp(bright, [k for k, _ in SKY_DARKS], [c[n] for _, c in SKY_DARKS]) for n in range(3)], 2).astype(np.float32)
    size, faces = 1024, []
    a = (np.arange(size) + .5) / size * 2 - 1
    u, v = np.meshgrid(a, a)
    one = np.ones_like(u)
    for d in ((one, u, -v), (-one, -u, -v), (u, -v, one), (u, v, -one), (u, -one, -v), (-u, one, -v)):
        x, y, z = d
        x, y = x * math.cos(SKY_TURN) + y * math.sin(SKY_TURN), y * math.cos(SKY_TURN) - x * math.sin(SKY_TURN)
        across = (np.arctan2(-y, x) / (2 * math.pi) + .5) % 1 * wide - .5
        down = np.arccos(z / np.sqrt(x * x + y * y + z * z)) / math.pi * high - .5
        x0, y0 = np.floor(across).astype(int), np.clip(np.floor(down).astype(int), 0, high - 2)
        fx, fy = (across - x0)[..., None], np.clip(down - y0, 0, 1)[..., None]
        at = lambda yy, xx: light[yy, xx % wide]
        faces.append((at(y0, x0) * (1 - fx) + at(y0, x0 + 1) * fx) * (1 - fy) + (at(y0 + 1, x0) * (1 - fx) + at(y0 + 1, x0 + 1) * fx) * fy)
    out = np.concatenate(faces)
    Image.fromarray((255 * np.clip(out, 0, 1) ** (1 / 2.2)).astype(np.uint8)).save(TARGET / "sky.jpg", quality=90)


if __name__ == "__main__":
    source = Path(sys.argv[1])
    if sys.argv[2:] == ["sky"]:
        sys.exit(sky(source / SKY / f"{SKY}_2k.hdr"))
    for old in TARGET.glob("*_*_[0-9].msh"):
        old.unlink()
    TARGET.mkdir(exist_ok=True)
    parts = {}  # model: the picture of each of its parts
    for name in MATERIALS:
        for kind, short in (("Diffuse", "rgb"), ("nor_gl", "normal"), ("arm", "orm")):
            picture(source / name / f"{kind}.jpg", f"{name}_{short}")
    for name in MODELS:
        parts[name] = []
        for k, (look, v, n, t, f) in enumerate(read(source, name)):
            if name in COARSE:
                v, n, t, f = coarse(v, n, t, f, COARSE[name])
            write(f"{name}_{k}", v, n, t, f)
            parts[name].append(look)
        pictures(source / name / "textures", set(parts[name]))
    for tree, (name, mesh, near, far) in TREES.items():
        found = list(read(source, name, only=mesh))
        bark = next(look for look, *_ in found if look and look.endswith("bark"))
        for kind, (share, grow), grid in (("near", near, .05), ("far", far, .11)):
            parts[f"{tree}_{kind}"] = []
            for k, (look, v, n, t, f) in enumerate(found):
                if look is None and not t.any():  # a trunk that comes without a picture gets the one of its neighbor, wound around it
                    look, t = f"{name}_trunk_a", np.stack([np.arctan2(v[:, 1], v[:, 0]) / math.pi, v[:, 2] / 1.6], 1)
                look = look or bark
                if look.endswith("twig"):
                    v, n, t, f = thin(v, n, t, f, share, grow)
                elif "trunk" in look or kind == "far":
                    v, n, t, f = coarse(v, n, t, f, grid)
                print(tree, kind, look, write_needles(f"{tree}_{kind}_{k}", v, t, f) if look.endswith("twig") else write(f"{tree}_{kind}_{k}", v, n, t, f), "triangles", flush=True)
                parts[f"{tree}_{kind}"].append(look)
            pictures(source / name / "textures", set(parts[f"{tree}_{kind}"]))
    sky(source / SKY / f"{SKY}_2k.hdr")
    (TARGET / "parts.json").write_text(json.dumps(parts, indent=1), encoding="utf-8")
    print(round(sum(p.stat().st_size for p in TARGET.iterdir()) / 1e6, 1), "MB")
