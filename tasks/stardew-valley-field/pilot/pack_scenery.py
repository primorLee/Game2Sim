"""Packs the scanned models and materials from Poly Haven for env/real.py.

    python -m pilot.pack_scenery <folder with the downloads>

Shapes go from glTF into MuJoCo's binary .msh with z up, and pictures into JPG files of half or full size. See ASSETS.md.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

source, target = Path(sys.argv[1]), Path(__file__).resolve().parent.parent / "env" / "scenery"
target.mkdir(exist_ok=True)
KIND = {5126: "<f4", 5125: "<u4", 5123: "<u2"}


def read(name):
    """All parts of a glTF file as (name, material, places, normals, texture places, faces)."""
    d = json.loads((source / name / f"{name}.gltf").read_text())
    data = [(source / name / b["uri"]).read_bytes() for b in d["buffers"]]

    def array(k, wide):
        a = d["accessors"][k]; v = d["bufferViews"][a["bufferView"]]
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        assert v.get("byteStride") in (None, wide * np.dtype(KIND[a["componentType"]]).itemsize)
        return np.frombuffer(data[v["buffer"]], KIND[a["componentType"]], a["count"] * wide, start).reshape(-1, wide)

    for mesh in d["meshes"]:
        for p in mesh["primitives"]:
            at = p["attributes"]
            up = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
            yield mesh["name"], p.get("material", 0), up(array(at["POSITION"], 3)), up(array(at["NORMAL"], 3)), array(at["TEXCOORD_0"], 2), array(p["indices"], 1).reshape(-1, 3).astype(np.int64)


def write(name, v, n, t, f):
    head = np.array([len(v), len(n), len(t), len(f)], "<i4")
    (target / f"{name}.msh").write_bytes(head.tobytes() + b"".join(a.astype(k).tobytes() for a, k in ((v, "<f4"), (n, "<f4"), (t, "<f4"), (f, "<i4"))))


def thin(v, n, t, f, share, grow, seed=1):
    """Keeps a share of the separate pieces, such as the leaves of a tree, and makes each one larger about its own middle."""
    _, same = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    label = np.arange(same.max() + 1)
    g = same[f]
    while True:
        low = label[g].min(1)
        new = label.copy()
        for k in range(3):
            np.minimum.at(new, g[:, k], low)
        new = new[new]
        if (new == label).all():
            break
        label = new
    piece = label[same]
    names, piece = np.unique(piece, return_inverse=True)
    keep = np.random.default_rng(seed).random(len(names)) < share
    count = np.bincount(piece)
    middle = np.stack([np.bincount(piece, v[:, k]) for k in range(3)], 1) / count[:, None]
    v = middle[piece] + (v - middle[piece]) * grow
    f = f[keep[piece[f[:, 0]]]]
    used, f = np.unique(f, return_inverse=True)
    return v[used], n[used], t[used], f.reshape(-1, 3), len(names)


def seen(path, t, f):
    p = np.asarray(Image.open(path).convert("RGB"))
    at = (t[f].mean(1) % 1 * (np.array(p.shape[1::-1]) - 1)).astype(int)
    return p[at[:, 1], at[:, 0]].max(1) > 28


def picture(path, name, size):
    Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS).save(target / f"{name}.jpg", quality=88)


def sky():
    """The panorama as six squares, as MuJoCo orders them, and brightness squeezed into 8 bits."""
    raw = (source / "farm_field" / "farm_field_4k.hdr").read_bytes()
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
    light = light / (1 + np.maximum(light.max(2, keepdims=True) - .8, 0) * .55)  # keeps the clouds below the brightest white
    size, faces = 1024, []
    a = (np.arange(size) + .5) / size * 2 - 1
    u, v = np.meshgrid(a, a)
    one = np.ones_like(u)
    for d in ((one, u, -v), (-one, -u, -v), (u, -v, one), (u, v, -one), (u, -one, -v), (-u, one, -v)):  # found by pilot tests of the renderer
        x, y, z = d
        across = (np.arctan2(-y, x) / (2 * math.pi) + .5) % 1 * wide - .5
        down = np.arccos(z / np.sqrt(x * x + y * y + z * z)) / math.pi * high - .5
        x0, y0 = np.floor(across).astype(int), np.clip(np.floor(down).astype(int), 0, high - 2)
        fx, fy = (across - x0)[..., None], np.clip(down - y0, 0, 1)[..., None]
        at = lambda yy, xx: light[yy, xx % wide]
        faces.append((at(y0, x0) * (1 - fx) + at(y0, x0 + 1) * fx) * (1 - fy) + (at(y0 + 1, x0) * (1 - fx) + at(y0 + 1, x0 + 1) * fx) * fy)
    out = np.concatenate(faces)
    Image.fromarray((255 * np.clip(out, 0, 1) ** (1 / 2.2)).astype(np.uint8)).save(target / "sky.jpg", quality=90)


if __name__ == "__main__":
    for t in ("farm_soil", "leafy_grass", "grass_path_2", "weathered_planks", "rustic_stone_wall", "green_metal_rust"):
        for m, short in (("Diffuse", "rgb"), ("nor_gl", "normal"), ("arm", "orm")):
            picture(source / t / f"{m}.jpg", f"{t}_{short}", 1024)
    for name in sorted(p.parent.name for p in source.glob("*/*.gltf")):
        parts = {}
        for k, (_, mat, v, n, t, f) in enumerate(read(name)):
            if name == "island_tree_02" and mat:
                share, grow = ((.34, 1.75), (.14, 1.5))[mat - 1]
                v, n, t, f, count = thin(v, n, t, f, share, grow)
                print(name, mat, "pieces", count, "faces", len(f))
            look = sorted((source / name / "textures").glob("*leaves_diff*" if name == "island_tree_02" and mat == 1 else "*_diff*"))[0]
            if name in ("grass_medium_01", "dandelion_01", "weed_plant_02") or "leaves" in look.name:
                f = f[seen(look, t, f)]  # the scans come without their mask, and black is the empty part of the picture
            write(f"{name}_{k}", v, n, t, f)
        for p in (source / name / "textures").glob("*.jpg"):
            short = p.stem.replace("_1k", "").replace("_diff", "_rgb").replace("_nor_gl", "_normal").replace("_arm", "_orm")
            picture(p, short, 1024)
    sky()
    print(sum(p.stat().st_size for p in target.iterdir()) / 1e6, "MB")
