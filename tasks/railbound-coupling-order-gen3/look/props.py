"""Reads the things that lie around in the workshop. They are glTF files from Poly Haven, and MuJoCo cannot read these by itself."""

import json
from pathlib import Path

import mujoco
import numpy as np

PLACE = Path(__file__).resolve().parent.parent / "downloads" / "props"
KINDS = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def matrix(node):
    """The place of a node in its parent."""
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    out = np.eye(4)
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    out[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    out[:3, :3] *= np.array(node.get("scale", (1, 1, 1)), float)
    out[:3, 3] = node.get("translation", (0, 0, 0))
    return out


class Prop:
    """One file. `parts` maps the number of a material to corners, normals, places in the picture, and faces, with z up and in meters."""

    def __init__(self, name):
        self.name, self.home = name, PLACE / name
        self.tree = json.loads((self.home / f"{name}.gltf").read_text(encoding="utf-8"))
        self.blobs = [(self.home / b["uri"]).read_bytes() for b in self.tree["buffers"]]
        self.parts, self.nodes = {}, {}
        scene = self.tree["scenes"][self.tree.get("scene", 0)]
        for root in scene["nodes"]:
            self.walk(root, np.eye(4))
        self.parts = {k: [np.concatenate(x) for x in zip(*v)] for k, v in self.parts.items()}
        corners = np.concatenate([p[0] for p in self.parts.values()])
        self.low, self.high = corners.min(0), corners.max(0)

    def read(self, number):
        about = self.tree["accessors"][number]
        view = self.tree["bufferViews"][about["bufferView"]]
        kind, wide = np.dtype(KINDS[about["componentType"]]), WIDTH[about["type"]]
        begin, step = view.get("byteOffset", 0) + about.get("byteOffset", 0), view.get("byteStride", kind.itemsize * wide)
        raw = np.frombuffer(self.blobs[view["buffer"]], np.uint8)
        rows = begin + step * np.arange(about["count"])[:, None] + np.arange(kind.itemsize * wide)
        return raw[rows].copy().view(kind).reshape(-1, wide)

    def walk(self, number, above):
        node = self.tree["nodes"][number]
        here = above @ matrix(node)
        self.nodes[node.get("name", str(number))] = (here[0, 3], -here[2, 3], here[1, 3])
        if "mesh" in node:
            at = np.eye(4) if "skin" in node else here
            for part in self.tree["meshes"][node["mesh"]]["primitives"]:
                names = part["attributes"]
                corners = self.read(names["POSITION"]) @ at[:3, :3].T + at[:3, 3]
                normals = self.read(names["NORMAL"]) @ np.linalg.inv(at[:3, :3])
                normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
                up = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
                faces = self.read(part["indices"]).reshape(-1, 3).astype(int)
                if np.linalg.det(at[:3, :3]) < 0:
                    faces = faces[:, ::-1]
                have = self.parts.setdefault(part.get("material", 0), [])
                have.append((up(corners), up(normals), self.read(names["TEXCOORD_0"]).astype(float), faces + sum(len(h[0]) for h in have)))
        for child in node.get("children", ()):
            self.walk(child, here)

    def picture(self, number, most):
        from PIL import Image

        source = self.tree["images"][self.tree["textures"][number["index"]]["source"]]["uri"]
        picture = Image.open(self.home / source).convert("RGB")
        if max(picture.size) > most:
            picture = picture.resize((most, most), Image.LANCZOS)
        return np.asarray(picture)

    def add_to(self, spec, most=1024):
        """Adds the meshes and materials, and returns them as (mesh, material) pairs."""
        roles, out = mujoco.mjtTextureRole, []
        for k, (corners, normals, places, faces) in self.parts.items():
            name = f"{self.name} {k}"
            about = self.tree["materials"][k]
            surface = about.get("pbrMetallicRoughness", {})
            color = surface.get("baseColorFactor", (1, 1, 1, 1))
            clear = about.get("alphaMode") == "BLEND" or "KHR_materials_transmission" in about.get("extensions", {})
            material = spec.add_material(name=name, rgba=(*color[:3], 0.12 if clear else 1), metallic=surface.get("metallicFactor", 1.0), roughness=surface.get("roughnessFactor", 1.0))
            for role, texture, space in ((roles.mjTEXROLE_RGB, surface.get("baseColorTexture"), mujoco.mjtColorSpace.mjCOLORSPACE_SRGB),
                                         (roles.mjTEXROLE_ORM, surface.get("metallicRoughnessTexture"), mujoco.mjtColorSpace.mjCOLORSPACE_LINEAR),
                                         (roles.mjTEXROLE_NORMAL, about.get("normalTexture"), mujoco.mjtColorSpace.mjCOLORSPACE_LINEAR)):
                if texture is None or clear:
                    continue
                picture = self.picture(texture, most)
                added = spec.add_texture(name=f"{name} {int(role)}", type=mujoco.mjtTexture.mjTEXTURE_2D, colorspace=space, width=picture.shape[1], height=picture.shape[0], nchannel=3)
                added.data = picture.tobytes()
                material.textures[int(role)] = added.name
            mesh = spec.add_mesh(name=name)
            mesh.inertia = mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL
            mesh.uservert, mesh.usernormal, mesh.usertexcoord = corners.ravel(), normals.ravel(), places.ravel()
            mesh.userface = mesh.userfacenormal = mesh.userfacetexcoord = faces.ravel()
            out.append((name, name))
        return out
