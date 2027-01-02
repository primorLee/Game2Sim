"""Shared geometry for contact proxies, realtime MuJoCo and calibrated stills."""

import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import numpy as np

from .scene import fmt

SKINS = Path(__file__).resolve().parent / "skins"

palette = {
    "galv": "8c969a",
    "steel": "6a7780",
    "darksteel": "3a444e",
    "black": "161b20",
    "rubber": "24282c",
    "ivory": "ece9dd",
    "white": "eeeef0",
    "off_white": "dcdfe2",
    "concrete": "989789",
    "silver": "bcc6cb",
    "timber": "a37a54",
    "ply": "c6a576",
    "orange": "ed6b14",
    "yellow": "f4b622",
    "red": "bd3121",
    "redlamp": "d42211",
    "amber": "ff8400",
    "light": "fff6de",
    "tape": "ecddbc",
    "charcoal": "303740",
    "blue": "295e95",
    "cyan": "2ef4ff",
    "glass": "163345",
    "teal": "057065",
    "light_blue": "1385c2",
    "green": "32b69c",
    "floor": "8d8c85",
    "wall": "b7b4a9",
    "oak": "a66b3e",
    "walnut": "81482a",
    "iron": "444647",
    "brick": "8d4831",
    "warm": "fff6d1",
    "window": "f0faff",
    "paper": "fffbf1",
    "paint": "beb8a5",
    "band": "436772",
    "zinc": "a1aaa6",
    "groove": "454340",
    "hazard": "fca51d",
    "jamb": "fca51d",
}
decals = {
    "idL",
    "idR",
    "bay",
    "numeral",
    "hazard",
    "jamb",
    "caution",
    "source",
    "target",
}


def texmap(mat):
    if mat in decals:
        return [mat + ".png"] * 3
    if mat in ("carton", "carton2"):
        return [mat + "_" + s + ".png" for s in ["side", "front", "top"]]
    if mat in ("oak", "ply", "timber", "walnut"):
        return ["wood.jpg"] * 3
    if mat in ("wall", "floor"):
        return [mat + ".jpg"] * 3
    return []


def tint(mat):
    return np.array(list(bytes.fromhex(palette.get(mat, "ffffff")))) / 255.0


def factor(mat):
    return {
        "timber": (0.74, 0.72, 0.64),
        "oak": (0.85, 0.72, 0.57),
        "walnut": (0.52, 0.41, 0.32),
        "floor": (1.4, 1.4, 1.4),
        "wall": (1.03, 1.07, 1.1),
    }.get(mat, (1.0, 1.0, 1.0))


# UV orientation on all 6 sides. The -Y face reads left to right and +Z is up.
def coord(p, n, dim, mat):
    i = int(np.argmax(abs(n)))
    s = np.sign(n[i])
    if i == 2:
        u, v = p[0], p[1] * s
        w, h = dim[0], dim[1]
    elif i == 1:
        u, v = -p[0] * s, p[2]
        w, h = dim[0], dim[2]
    else:
        u, v = p[1] * s, p[2]
        w, h = dim[1], dim[2]
    if mat in ("oak", "timber", "walnut", "ply", "wall", "floor"):
        if mat == "timber" and h > w:
            u, v = v, -u
        w = h = {"wall": 1.805, "floor": 3.0, "timber": 1.7, "ply": 1.42}.get(mat, 1.0)
    return 0.5 + u / w, 0.5 + v / h


class Maker:
    def __init__(self, root, native):
        self.asset = root.find("asset")
        self.files = set()
        self.native = native
        self.meta = {}
        self.mapped = {}

    def tex(self, mat, dim):
        key = (mat, tuple(dim))
        if key in self.mapped:
            return self.mapped[key]
        path = texmap(mat)[1].replace(".jpg", ".png")
        if mat in ("carton", "carton2"):
            path = mat + "_atlas.png"
        if path not in self.files:
            ET.SubElement(
                self.asset, "texture", name=path, type="2d", file=str(SKINS / path)
            )
            self.files.add(path)
        vs = []
        uv = []
        fs = []
        ns = []
        for i in range(3):
            for s in [-1, 1]:
                norm = np.eye(3)[i] * s
                u = np.eye(3)[(i + 1) % 3]
                v = np.cross(norm, u)
                j = len(vs)
                for a, h in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                    p = (norm + a * u + h * v) * np.array(dim) * 0.5
                    x, y = coord(p, norm, dim, mat)
                    if mat in ("carton", "carton2"):
                        x = (
                            (0, 768, 1792)[i] + 2 + x * ((768, 1024, 1024)[i] - 4)
                        ) / 2816
                    vs.append(p)
                    uv.append([x, 1 - y])
                    ns.append(norm)
                fs.extend([j, j + 1, j + 2, j, j + 2, j + 3])
        tag = "texbox" + str(len(self.mapped))
        ET.SubElement(
            self.asset,
            "mesh",
            name=tag,
            vertex=fmt(np.ravel(vs)),
            face=fmt(fs),
            normal=fmt(np.ravel(ns)),
            texcoord=fmt(np.ravel(uv)),
            inertia="shell",
        )
        ET.SubElement(
            self.asset,
            "material",
            name=tag,
            texture=path,
            rgba=fmt((*np.minimum(1.0, factor(mat)), 1.0)),
            specular=".1",
            shininess=".17",
        )
        self.mapped[key] = tag
        return tag

    def bind(self, parent):
        def add(name, xyz, dim, mat, r, coll, rot, kind):
            if not name:
                name = "detail_" + str(len(self.meta))
            if name in self.meta:
                raise ValueError(name)
            self.meta[name] = {"material": mat, "r": r, "dim": list(dim), "type": kind}
            q = np.zeros(4)
            mj.mju_euler2Quat(q, np.asarray(rot, dtype=float), "XYZ")
            quat = fmt(q)
            kw = {
                "name": name,
                "pos": fmt(xyz),
                "quat": quat,
                "type": kind,
                "mass": "0",
                "group": "2",
                "rgba": fmt((*tint(mat), 1)),
            }
            kw["size"] = (
                fmt(np.array(dim) / 2) if kind == "box" else fmt([dim[0], dim[1] / 2])
            )
            # Include projecting details even in headless physics. Flush graphics
            # and the explicitly modelled decks, floor and cargo use their substrate.
            fixed = parent.tag == "worldbody"
            cart = parent.get("name", "").endswith("cart")
            skin = (
                (mat == "floor" or (mat == "ply" and not coll and dim[2] == 0.036))
                if fixed and kind == "box"
                else False
            )
            layer = kind == "box" and min(dim) <= 0.0011
            if coll or ((fixed or cart) and not skin and not layer):
                # A planar drive replaces wheel-ground rolling only. Both carts
                # collide with each other, the arms, goods and all obstacles.
                road = (
                    fixed
                    and xyz[2] <= 0.006
                    and (
                        kind == "cylinder"
                        or dim[2] < 0.012
                        or name in ("tr_bed", "tr_sill")
                    )
                )
                mask = ("2", "3") if cart else (("4", "1") if road else ("1", "1"))
                ET.SubElement(
                    parent,
                    "geom",
                    **dict(
                        kw,
                        name=name + "_hull",
                        group="3",
                        contype=mask[0],
                        conaffinity=mask[1],
                    ),
                )
            if not self.native:
                return
            kw.update(contype="0", conaffinity="0")
            if kind == "box" and texmap(mat):
                tag = self.tex(mat, dim)
                kw.pop("rgba")
                kw.pop("size")
                kw.update(type="mesh", mesh=tag, material=tag)
            ET.SubElement(parent, "geom", **kw)

        def b(name, xyz, dim, mat, r=0.004, coll=False, rot=(0, 0, 0)):
            add(name, xyz, dim, mat, r, coll, rot, "box")

        def c(name, xyz, radius, length, mat, axis="z", r=0.001, coll=False):
            rot = {"z": (0, 0, 0), "x": (0, np.pi / 2, 0), "y": (np.pi / 2, 0, 0)}[axis]
            add(name, xyz, (radius, length), mat, r, coll, rot, "cylinder")

        return b, c
