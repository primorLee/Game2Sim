"""Small CPU mesh builder. Lengths are metres, angles are radians."""

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

X, Y, Z = np.eye(3)
DARK, STEEL, LIGHT = "20282c", "8d999e", "e3e7e4"


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def rot(axis, angle):
    x, y, z = unit(np.array(axis))
    cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(angle) * cross + (1 - math.cos(angle)) * cross @ cross


def pose(point=(0, 0, 0), rotation=None):
    m = np.eye(4)
    m[:3, 3] = point
    if rotation is not None:
        m[:3, :3] = rotation
    return m


def body_pose(b, idx, link=-1):
    p, q = (
        b.getBasePositionAndOrientation(idx)
        if link < 0
        else b.getLinkState(idx, link, computeForwardKinematics=True)[4:6]
    )
    return pose(p, np.array(b.getMatrixFromQuaternion(q)).reshape(3, 3))


def rgb(color):
    if isinstance(color, str):
        return np.frombuffer(bytes.fromhex(color), dtype=np.uint8) / 255.0
    return np.asarray(color)[..., :3]


@lru_cache(maxsize=512)
def rounded(size, edge):
    half = np.array(size) * 0.5
    edge = min(min(half) * 0.94, edge)
    core = half - edge
    # Sample the surface of a box swept by a sphere.
    grid = np.array([-1, 1] if not edge else [-1, -0.4142, 0, 0, 0.4142, 1])
    n = len(grid)
    i = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)).reshape(-1, 1)
    faces = (i + np.array([0, 1, n + 1, 0, n + 1, n])).ravel()
    pos, normal, uv = [], [], []
    for k, (u, v) in enumerate(((1, 2), (0, 2), (0, 1))):
        for sign in (-1, 1):
            p = np.zeros((n * n, 3))
            p[:, k] = sign * half[k]
            for j, span in ((u, np.tile(grid, n)), (v, np.repeat(grid, n))):
                p[:, j] = np.where(span == 0, 0, np.sign(span) * core[j]) + span * edge
                if edge:
                    p[:, j] += np.where(
                        span == 0,
                        np.sign(
                            np.tile(np.arange(n) - 2.5, n)
                            if j == u
                            else np.repeat(np.arange(n) - 2.5, n)
                        )
                        * core[j],
                        0,
                    )
            if edge:
                q = np.clip(p, -core, core)
                direction = unit(p - q)
                p = q + direction * edge
            else:
                direction = np.zeros_like(p)
                direction[:, k] = sign
            pos.append(p[faces])
            normal.append(direction[faces])
            uv.append(p[faces][:, [u, v]])
    return tuple(np.vstack(group) for group in (pos, normal, uv))


@lru_cache(maxsize=128)
def drum(n):
    angle = np.arange(n + 1) * math.tau / n
    radius = np.array([np.cos(angle), np.sin(angle), np.zeros(n + 1)]).T
    pos, normal = [], []
    for i in range(n):
        a, b = radius[i], radius[i + 1]
        for sign in (-1, 1):
            end = Z * sign * 0.5
            pos.extend([end, a + end, b + end])
            normal.extend([Z * sign] * 3)
        pos.extend([a - Z * 0.5, b - Z * 0.5, b + Z * 0.5, a - Z * 0.5, b + Z * 0.5, a + Z * 0.5])
        normal.extend([a, b, b, a, b, a])
    return np.array(pos), np.array(normal)


class Scene:
    """Assemble static meshes once. Update rigid transforms from Bullet on every frame."""

    def __init__(self):
        self.parts = {}
        self.frame = {}
        self.materials = []
        self.cards = Image.new("RGB", (2048, 2048), "#ffffff")
        self.stamps = {}
        self.group("room")

    def group(self, name, matrix=None):
        self.name = name
        self.parts.setdefault(name, [])
        self.frame[name] = pose() if matrix is None else matrix

    def emit(self, vertices, normals, color, rough=0.55, metal=0.0, tex=0, uv=None, glow=0.0):
        if isinstance(tex, str):
            if tex not in self.materials:
                self.materials.append(tex)
            tex = self.materials.index(tex) + 1
        data = np.empty((len(vertices), 15), np.float32)
        data[:, :3], data[:, 3:6], data[:, 6:9] = vertices, normals, rgb(color)
        data[:, 9:13] = [rough, metal, tex, glow]
        data[:, 13:] = 0 if uv is None else uv
        self.parts[self.name].append(data)

    def box(self, p, size, color, edge=0, R=None, tex=0, scale=1, **kw):
        xyz, normal, uv = rounded(tuple(size), edge)
        if R is not None:
            xyz, normal = xyz @ R.T, normal @ R.T
        self.emit(xyz + p, normal, color, tex=tex, uv=uv / scale, **kw)

    def cyl(self, p, r, height, color, axis=Z, n=24, **kw):
        z = unit(np.asarray(axis))
        x = unit(np.cross(z, X if abs(z[0]) < 0.8 else Y))
        basis = np.array([x, np.cross(z, x), z])
        vp, vn = drum(n)
        self.emit(vp * [r, r, height] @ basis + p, vn @ basis, color, **kw)

    def pipe(self, points, radius, color, **kw):
        for a, b in zip(points, points[1:]):  # noqa: RUF007 - also works on Python 3.9  # noqa: RUF007 - also works on Python 3.9  # noqa: RUF007 - also works on Python 3.9
            v = np.subtract(b, a)
            self.cyl(
                np.add(a, b) / 2, radius, np.linalg.norm(v) + radius * 0.45, color, axis=v, n=12, **kw
            )

    def tag(self, p, width, height, text, paper="f7f3df", ink="272e30", u=X, v=Y):
        """Print a small physical label on a face. u points right, v points up."""
        key = text, paper, ink, round(width / height, 2)
        length = max(64, min(507, int(61 * width / height)))
        if key not in self.stamps:
            k = len(self.stamps)
            if k >= 128:
                raise ValueError("Label atlas is full")
            left, top = k % 4 * 512, k // 4 * 64
            self.stamps[key] = (left, top)
            brush = ImageDraw.Draw(self.cards)
            brush.rectangle((left, top, left + 511, top + 63), fill="#" + paper)
            font = ImageFont.load_default(size=49)
            tw = brush.textlength(text, font=font)
            if tw > length - 12:
                font = ImageFont.load_default(size=max(9, int(49 * (length - 12) / tw)))
            brush.text((left + length / 2 + 2, top + 29), text, fill="#" + ink, anchor="mm", font=font)
        left, top = self.stamps[key]
        q = np.array([[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]])
        xyz = np.array(p) + (q - 0.5) @ np.array([u * width, v * height])
        uv = (np.column_stack((q[:, 0], 1 - q[:, 1])) * [length, 59] + [left + 2, top + 2]) / 2048
        self.emit(xyz, unit(np.cross(u, v)), "ffffff", tex=-1, uv=uv)

    def fastener(self, p, radius=0.006, axis=Z):
        self.cyl(p, radius, 0.002, "747f81", axis, 12, rough=0.28, metal=0.7)
        self.cyl(np.array(p) + axis * 0.001, radius * 0.56, 0.0008, "252932", axis, 6)


def scans():
    return Path(__file__).resolve().parent / "surfaces"
