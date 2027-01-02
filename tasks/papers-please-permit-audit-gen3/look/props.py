"""Reads the props from Poly Haven, which are glTF files with their pictures beside them."""

import json

import numpy as np

from look.get_assets import PLACE, wanted

KIND = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
TYPE = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


def turned(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def parts(name, only=None):
    """Every part of a prop: its material, its corners, normals, and places in the picture, and its faces. z points up."""
    folder = PLACE / name
    told = json.loads(next(folder.glob("*.gltf")).read_text(encoding="utf-8"))
    data = [(folder / b["uri"]).read_bytes() for b in told["buffers"]]

    def values(index):
        a = told["accessors"][index]
        view, count, kind = told["bufferViews"][a["bufferView"]], a["count"], np.dtype(TYPE[a["componentType"]])
        wide, begin = KIND[a["type"]], view.get("byteOffset", 0) + a.get("byteOffset", 0)
        step = view.get("byteStride", wide * kind.itemsize)
        raw = np.lib.stride_tricks.as_strided(np.frombuffer(data[view["buffer"]], np.uint8, offset=begin), (count, wide * kind.itemsize), (step, 1))
        return np.ascontiguousarray(raw).view(kind).reshape(count, wide)

    for node in told["nodes"]:
        if "mesh" not in node or (only and not any(word in node["name"] for word in only)):
            continue
        spin = turned(node.get("rotation", (0, 0, 0, 1)))
        for piece in told["meshes"][node["mesh"]]["primitives"]:
            at = piece["attributes"]
            corners = values(at["POSITION"]) * node.get("scale", (1, 1, 1)) @ spin.T + node.get("translation", (0, 0, 0))
            normals = values(at["NORMAL"]) @ spin.T
            up = lambda v: np.column_stack([v[:, 0], -v[:, 2], v[:, 1]])
            yield told["materials"][piece["material"]], up(corners), up(normals), values(at["TEXCOORD_0"]), values(piece["indices"]).reshape(-1, 3), told, folder


def picture_of(told, folder, index):
    return folder / told["images"][told["textures"][index]["source"]]["uri"]


__all__ = ["parts", "picture_of", "wanted"]
