"""Small parametric mesh builder for an RGB camera. Dimensions in metres."""

import math
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.arm import ROOT


def rgb(colour):
    if isinstance(colour, str):
        return np.array(tuple(bytes.fromhex(colour.lstrip("#")))) / 255.0
    return np.asarray(colour)


def rot(angle, axis=2):
    result = np.eye(3)
    a, b = (axis + 1) % 3, (axis + 2) % 3
    result[a, a] = result[b, b] = math.cos(angle)
    result[a, b] = -math.sin(angle)
    result[b, a] = math.sin(angle)
    return result


def orient(v):
    z = np.asarray(v) / np.linalg.norm(v)
    x = np.cross([0.0, 0.0, 1.0] if abs(z[2]) < 0.98 else [0.0, 1.0, 0.0], z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], axis=1)


def grid(rows, cols):
    k = np.arange(rows * cols, dtype=np.int32).reshape(rows, cols)[:-1, :-1].ravel()
    return (k[:, None] + np.array([0, 1, cols + 1, 0, cols + 1, cols])).ravel()


def font(px, serif=False, bold=True):
    face = "DejaVu" + ("Serif" if serif else "Sans") + ("-Bold" if bold else "")
    try:
        return ImageFont.truetype(face + ".ttf", px)
    except OSError:
        return ImageFont.load_default(size=px)


class World:
    def __init__(self):
        self.points, self.faces, self.count = [], [], 0
        self.labels = {}
        self.paper = Image.new("RGB", (2048, 2048), "#fff8e2")
        self.b = 0
        self.origin = np.zeros(3)
        self.rot = np.eye(3)

    def local(self, origin=(0.0, 0.0, 0.0), angle=0.0, body=0):
        self.origin, self.rot, self.b = np.asarray(origin), rot(angle), body

    def add(self, xyz, normal, faces, color, *, rough=0.55, metal=0.0, tex=0, uv=None, state=0):
        n = len(xyz)
        vertices = np.empty((n, 16), np.float32)
        vertices[:, :3] = np.asarray(xyz) @ self.rot.T + self.origin
        vertices[:, 3:6] = np.asarray(normal) @ self.rot.T
        vertices[:, 6:8] = 0 if uv is None else uv
        vertices[:, 8:11] = rgb(color)
        vertices[:, 11:16] = (rough, metal, tex, self.b, state)
        self.points.append(vertices)
        self.faces.append(np.asarray(faces, dtype=np.uint32).ravel() + self.count)
        self.count += n

    def data(self):
        return np.concatenate(self.points), np.concatenate(self.faces)

    def box(self, pos, size, color, r=0.002, R=None, scale=0.55, **mat):
        """Rounded box. Project the edge strips onto a rectangle dilated by a sphere."""
        half = np.array(size) / 2
        r = min(r, 0.94 * min(half))
        core = half - r
        pts, norms, indices, uvs = [], [], [], []
        for axis in range(3):
            u, v = (axis + 1) % 3, (axis + 2) % 3

            def line(k):
                if r < 0.00004:
                    return [-half[k], half[k]]
                return [-half[k], -core[k], core[k], half[k]]

            for sign in [-1, 1]:
                xx, yy = np.meshgrid(line(u), line(v))
                p = np.zeros((xx.size, 3))
                p[:, axis], p[:, u], p[:, v] = sign * half[axis], sign * xx.ravel(), yy.ravel()
                nm = np.zeros_like(p)
                if r >= 0.00004:
                    anchor = np.clip(p, -core, core)
                    nm = p - anchor
                    nm /= np.linalg.norm(nm, axis=1)[:, None]
                    p = anchor + nm * r
                else:
                    nm[:, axis] = sign
                ii = grid(*xx.shape) + sum(len(x) for x in pts)
                uv = p[:, (u, v)] / scale + np.array([0.41 + pos[u] * 0.8, 0.46 + pos[v] * 0.73])
                pts.append(p)
                norms.append(nm)
                indices.append(ii)
                uvs.append(uv)
        xyz, ns = np.concatenate(pts), np.concatenate(norms)
        if R is not None:
            xyz, ns = xyz @ R.T, ns @ R.T
        self.add(xyz + pos, ns, np.concatenate(indices), color, uv=np.concatenate(uvs), **mat)

    def lathe(self, pos, profile, color, n=32, R=None, squash=(1.0, 1.0, 1.0), flutes=(0, 0), **mat):
        """A turned surface with an optional ribbed radius."""
        angle = np.linspace(0.0, 2 * math.pi, n + 1)
        phi = angle[None, :]
        radius, z = np.array(profile).T[:, :, None]
        radius = np.maximum(radius, 0.000002)
        rad = radius * (1 + flutes[1] * np.cos(flutes[0] * phi))
        xyz = np.stack([rad * np.cos(phi), rad * np.sin(phi), z + 0 * phi], axis=2) * squash
        across = np.roll(xyz[:, :-1], -1, 1) - np.roll(xyz[:, :-1], 1, 1)
        across = np.concatenate([across, across[:, :1]], axis=1)
        along = np.gradient(xyz, axis=0)
        nrm = np.cross(across, along)
        nrm /= np.maximum(1e-14, np.linalg.norm(nrm, axis=2)[:, :, None])
        uv = np.stack(np.meshgrid(angle / 6.283, np.linspace(0, 1, len(z))), axis=2)
        verts, norms = xyz.reshape(-1, 3), nrm.reshape(-1, 3)
        if R is not None:
            verts, norms = verts @ R.T, norms @ R.T
        self.add(verts + pos, norms, grid(len(z), n + 1), color, uv=uv.reshape(-1, 2), **mat)

    def cyl(self, pos, r, h, color, rim=0.001, n=24, **kw):
        k, t = min(rim, 0.4 * h, 0.5 * r), 0.5 * h
        self.lathe(
            pos, [(0, -t), (r - k, -t), (r, -t + k), (r, t - k), (r - k, t), (0, t)], color, n=n, **kw
        )

    def ball(self, pos, radii, color, n=16, **kw):
        a = np.linspace(-np.pi / 2, np.pi / 2, n // 2 + 1)
        self.lathe(
            pos, list(zip(np.cos(a), np.sin(a))), color, n=n, squash=np.broadcast_to(radii, (3,)), **kw
        )

    def line(self, a, b, r, color, n=10, **kw):
        a, b = np.array(a), np.array(b)
        self.cyl((a + b) * 0.5, r, np.linalg.norm(b - a), color, n=n, R=orient(b - a), **kw)

    def panel(
        self,
        pos,
        width,
        height,
        title,
        sub="",
        *,
        top=False,
        color="253e38",
        paper="f8ecd2",
        serif=True,
        R=None,
        small="",
        code="",
        state=0,
    ):
        """Put a printed label on a surface. The same atlas appears in every camera."""
        key = (title, sub, color, paper, serif, small, code)
        if key not in self.labels:
            i = len(self.labels)
            if i >= 32:
                raise ValueError("label sheet is full")
            self.labels[key] = i
            tile = Image.new("RGB", (512, 256), "#" + paper)
            d = ImageDraw.Draw(tile)
            ink = "#" + color
            d.rounded_rectangle((10, 10, 501, 245), 17, outline=ink, width=3)
            d.rounded_rectangle((17, 17, 494, 238), 13, outline=ink, width=1)
            if small:
                d.text((256, 52), small, font=font(24), fill=ink, anchor="mm")
            y = (112 if small else 91) if sub else 131
            size = min(98, int(715 / max(1, len(title))))
            while d.textlength(title, font(size, serif)) > 450:
                size -= 1
            d.text((256, y), title, font=font(size, serif), fill=ink, anchor="mm")
            if sub:
                d.text(
                    (256, 194),
                    sub,
                    font=font(min(47, int(725 / max(1, len(sub))))),
                    fill=ink,
                    anchor="mm",
                )
            if code:
                d.rectangle((32, 35, 58, 60), fill="#" + code)
                d.rectangle((453, 35, 479, 60), fill="#" + code)
            self.paper.paste(tile, ((i % 4) * 512, (i // 4) * 256))
        i = self.labels[key]
        u, v = ([0, 1, 0], [-1, 0, 0] if top else [0, 0, 1])
        x, y = np.array(u) * width / 2, np.array(v) * height / 2
        pts = np.array([-x + y, -x - y, x - y, x + y])
        normal = np.cross(u, v)
        if R is not None:
            pts, normal = pts @ R.T, normal @ R.T
        uv = (
            np.array([[0.005, 0.009], [0.005, 0.991], [0.995, 0.991], [0.995, 0.009]]) + [i % 4, i // 4]
        ) / [4, 8]
        self.add(pts + pos, normal, [0, 1, 2, 0, 2, 3], "ffffff", rough=0.66, tex=5, uv=uv, state=state)


def panda(w):
    """The upstream OBJ files carry indexed normals in each link's own frame."""
    tree = ET.parse(ROOT / "panda.xml")
    shades = {
        "white": "eceeee",
        "off_white": "d9dee1",
        "black": "272a2d",
        "green": "60c161",
        "light_blue": "159bd2",
    }
    meshes = {}
    with zipfile.ZipFile(ROOT / "visual.zip") as visual, zipfile.ZipFile(ROOT / "contact.zip") as contact:
        for i, body in enumerate(tree.iter("body"), start=1):
            w.local(body=i)
            for g in body.findall("geom[@class='visual']"):
                name = g.get("mesh") + ".obj"
                if name not in meshes:
                    z = visual if name in visual.namelist() else contact
                    lines = z.read(name).decode("ascii").splitlines()

                    def rows(prefix):
                        return " ".join(s[len(prefix) :] for s in lines if s.startswith(prefix))

                    pos = np.fromstring(rows("v "), sep=" ").reshape(-1, 3)
                    norms = np.fromstring(rows("vn "), sep=" ").reshape(-1, 3)
                    keys = (
                        np.fromstring(rows("f ").replace("//", " "), sep=" ", dtype=int).reshape(-1, 2)
                        - 1
                    )
                    if np.all(keys[:, 0] == keys[:, 1]) and len(pos) == len(norms):
                        meshes[name] = pos, norms, keys[:, 0]
                    else:
                        meshes[name] = pos[keys[:, 0]], norms[keys[:, 1]], np.arange(len(keys))
                colour = g.get("material")
                w.add(
                    *meshes[name],
                    shades[colour],
                    rough=0.28 if colour != "black" else 0.38,
                    metal=0.14 if colour != "black" else 0.33,
                )
    w.local()
