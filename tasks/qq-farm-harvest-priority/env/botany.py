"""Reusable UV-mapped tomato vines, nursery starts and fruit, in metres."""

import xml.etree.ElementTree as ET
from math import cos, dist, pi, sin

from env.layout import OFFSET
from env.scene import vec


class _Surface:
    """Build an indexed surface from parametric patches sharing one material."""

    def __init__(self):
        self.points, self.faces, self.uv = [], [], []

    def patch(self, rows, cols, point, underside=False):
        start = len(self.points) // 3
        for i in range(rows + 1):
            for j in range(cols + 1):
                u, v = i / rows, j / cols
                x, y, z = point(u, v)
                self.points.extend((x, y, z - (0.003 if underside else 0)))
                self.uv.extend((u, v))
                if i and j:
                    d = start + i * (cols + 1) + j
                    a, b, c = d - cols - 2, d - 1, d - cols - 1
                    faces = (a, b, d, a, d, c)
                    self.faces.extend(reversed(faces) if underside else faces)

    def register(self, assets, name, radius):
        ET.SubElement(
            assets,
            "mesh",
            name=name,
            inertia="shell",
            smoothnormal="true",
            scale=vec([radius] * 3),
            vertex=vec(f"{x:.6f}" for x in self.points),
            face=vec(self.faces),
            texcoord=vec(f"{x:.5f}" for x in self.uv),
        )


def _frond():
    """A pinnate leaf with paired lateral leaflets and a larger terminal one."""
    surface = _Surface()

    def blade(t, v):
        side = 2 * v - 1
        edge = 1 + 0.12 * cos(10 * pi * t) + 0.10 * sin(5 * pi * t)
        width = 0.025 + sin(pi * t) ** 0.79 * (1.29 - 0.55 * t) * edge
        across = side * width * length * 0.39
        along = length * t
        x = base + cos(angle) * along - sin(angle) * across
        y = sin(angle) * along + cos(angle) * across + 0.012 * sin(4 * t)
        fold = abs(across) * (0.30 + 0.24 * sin(5 * t)) + across * 0.22
        z = 0.25 * x - 0.44 * x * x - 0.12 * y * y
        return x, y, z + fold + length * (0.09 * sin(pi * t) - 0.13 * t**3)

    for base, angle, length in [
        (0.16, 1.18, 0.31),
        (0.19, -1.13, 0.28),
        (0.36, 0.91, 0.41),
        (0.40, -0.89, 0.37),
        (0.54, 0.02, 0.52),
    ]:
        for back in (False, True):
            surface.patch(10, 4, blade, back)

    def petiole(t, v):
        x = 0.61 * t
        r = 0.018 - 0.011 * t
        return x, r * sin(2 * pi * v), 0.25 * x - 0.44 * x * x + r * cos(2 * pi * v)

    surface.patch(7, 5, petiole)
    return surface


def _tomato():
    surface = _Surface()

    def skin(u, v):
        a, b = 2 * pi * u, pi * (v - 0.5)
        lobe = cos(7 * a + 0.39 * sin(3 * a) + 0.32 * b)
        radius = cos(b) * (0.985 + 0.05 * sin(b) + 0.032 * lobe + 0.015 * cos(3 * a))
        z = sin(b) * (0.99 - 0.21 * sin(b) ** 18 + 0.14 * cos(b) * lobe * sin(b) ** 4)
        return radius * cos(a), radius * sin(a), z

    surface.patch(56, 26, skin)
    return surface


def _calyx():
    surface = _Surface()

    def sepal(t, v):
        across = (2 * v - 1) * (0.008 + 0.12 * (1 - t) ** 0.8)
        angle = a + 0.24 * t * t
        radius = 0.78 * t
        z = 0.81 + 0.17 * sin(1.3 * pi * t) + 0.14 * t**5
        return (
            radius * cos(angle) - across * sin(angle),
            radius * sin(angle) + across * cos(angle),
            z + 0.32 * abs(across) + 0.07 * t * sin(3 * a),
        )

    for i in range(6):
        a = i * pi / 3
        for back in (False, True):
            surface.patch(9, 2, sepal, back)
    return surface


class Botany:
    def __init__(self, assets, detail, rng):
        self.detail, self.rng = detail, rng
        for name in ("lamina", "cuticle"):
            ET.SubElement(
                assets,
                "texture",
                name=name,
                type="2d",
                builtin="flat",
                rgb1="1 1 1",
                width="128",
                height="128",
            )
        for name, rgb, texture in [
            ("ripe", ".97 .105 .045", "cuticle"),
            ("golden", "1 .625 .038", "cuticle"),
            ("shade", ".16 .34 .105", "lamina"),
            ("mature", ".235 .46 .118", "lamina"),
            ("spring", ".39 .58 .145", "lamina"),
        ]:
            ET.SubElement(
                assets,
                "material",
                name=name,
                texture=texture,
                rgba=rgb + " 1",
                specular=".53" if texture == "cuticle" else ".10",
                shininess=".32",
            )
        _tomato().register(assets, "tomato", 0.028)
        _calyx().register(assets, "calyx", 0.028)
        frond = _frond()
        self.sizes = (26, 37, 46, 58, 75, 95, 118, 142, 169)
        for mm in self.sizes:
            frond.register(assets, f"leaf{mm}", mm / 1000)

    def _mesh(self, parent, pos, name, material, angle=0, pitch=0):
        c, s = cos(angle), sin(angle)
        ET.SubElement(
            parent,
            "geom",
            type="mesh",
            mesh=name,
            material=material,
            pos=vec(pos),
            xyaxes=vec((c * cos(pitch), s * cos(pitch), sin(pitch), -s, c, 0)),
            group="2",
            mass="0",
            contype="0",
            conaffinity="0",
        )

    def _stem(self, parent, start, end, radius, color=".34 .47 .115"):
        mid = tuple((a + b) / 2 for a, b in zip(start, end))
        axis = vec(b - a for a, b in zip(start, end))
        self.detail(
            parent, mid, (radius, dist(start, end) / 2), color, "capsule", zaxis=axis
        )

    def _leaf(self, parent, pos, length, angle, pitch, tone):
        mm = min(self.sizes, key=lambda n: abs(n - length * 1000))
        self._mesh(parent, pos, f"leaf{mm}", tone, angle, pitch)

    def plant(self, parent, x, y, z, r, count):
        rng = self.rng
        angle = rng.uniform(0, 2 * pi)
        height = r * rng.uniform(1.10, 1.57) if count > 6 else r * 0.58
        drift = r * rng.uniform(-0.23, 0.23)
        end = x + drift, y + drift / 2, z + height
        self._stem(parent, (x, y, z), end, r * 0.036)
        for i in range(count):
            t = i / (count - 1)
            h = 0.31 + 0.69 * t
            pos = x + drift * h, y + drift * h / 2, z + height * h
            length = r * (1.03 - 0.41 * t**3) * rng.uniform(0.81, 1.12)
            pitch = rng.uniform(0.06, 0.43) + 0.69 * t**3
            tone = "shade" if t < 0.29 else "mature" if t < 0.79 else "spring"
            self._leaf(parent, pos, length, angle, pitch, tone)
            angle += 2.4 + rng.uniform(-0.22, 0.22)

    def vine(self, bed, dx):
        """Offset the shoot away from the approach path of the wrist."""
        y = -OFFSET
        drift = self.rng.uniform(-0.015, 0.015)
        root = (self.rng.uniform(0.076, 0.099), y + drift, 0)
        fork = (self.rng.uniform(0.086, 0.102), y + drift * 0.6, 0.126)
        crown = (0.109, y + drift, self.rng.uniform(0.202, 0.251))
        self._stem(bed, root, fork, 0.005)
        self._stem(bed, fork, crown, 0.0038)
        last = fork
        for i in range(1, 7):
            t = i / 6
            p = (
                dx + (fork[0] - dx) * (1 - t),
                y + drift * 0.6 * (1 - t),
                0.126 + 0.023 * t + 0.020 * sin(pi * t),
            )
            self._stem(bed, last, p, 0.0028, ".39 .52 .135")
            last = p
        for i in range(11):
            a, b = (root, fork) if i < 5 else (fork, crown)
            t = (i + 3) / 8 if i < 5 else (i - 5) / 5
            pos = tuple(lo + (hi - lo) * t for lo, hi in zip(a, b))
            angle = (-1 if i % 2 else 1) * self.rng.uniform(0.88, 2.03)
            tone = "shade" if i < 3 else "mature" if i < 8 else "spring"
            self._leaf(
                bed,
                pos,
                0.096 - 0.029 * t**3,
                angle,
                self.rng.uniform(-0.28, 0.11) + 0.069 * i,
                tone,
            )

        # Lower side shoots and a flowering truss, clear of the wrist corridor.
        side = self.rng.choice((-1, 1))
        for k in (-1, 1):
            self._leaf(
                bed,
                tuple(0.67 * a + 0.33 * b for a, b in zip(root, fork)),
                0.073,
                k * 2.03,
                -0.18,
                "mature",
            )
        tip = (0.071, y + side * 0.054, 0.173)
        self._stem(
            bed, tuple(0.6 * a + 0.4 * b for a, b in zip(fork, crown)), tip, 0.0016
        )
        for i in range(3):
            centre = (
                tip[0] - 0.018 + i * 0.009,
                tip[1] + side * (0.007 + i * 0.009),
                tip[2] + self.rng.uniform(-0.012, 0.01),
            )
            self._stem(bed, tip, centre, 0.0011)
            for j in range(5):
                a = j * 2 * pi / 5 + i
                pos = (
                    centre[0],
                    centre[1] + 0.004 * cos(a),
                    centre[2] + 0.004 * sin(a),
                )
                self.detail(
                    bed,
                    pos,
                    (0.001, 0.0022, 0.0048),
                    ".99 .745 .13",
                    "ellipsoid",
                    zaxis=vec((0.33, cos(a), sin(a))),
                )
            self.detail(
                bed, (centre[0] - 0.002, *centre[1:]), (0.003,), ".78 .39 .04", "sphere"
            )

    def fruit(self, parent, price):
        angle = self.rng.uniform(0, 2 * pi)
        self._mesh(
            parent, (0, 0, 0), "tomato", "ripe" if price == 2 else "golden", angle
        )
        self._mesh(parent, (0, 0, 0), "calyx", "mature", angle)
        self._stem(parent, (0, 0, 0.021), (0, 0, 0.035), 0.0029)


def materials(model):
    """Veins follow local leaflet UV coordinates, independent of branch angle."""
    import numpy as np

    rng = np.random.default_rng(532)
    v, u = np.mgrid[:128, :128] / 127
    y = np.abs(v - 0.5)
    rib = np.exp(-((y / (0.008 + 0.022 * (1 - u))) ** 2))
    branches = np.sin(np.pi * (6 * u - 2.1 * y - 0.42 * y**2)) ** 24
    flecks = rng.normal(0, 0.034, u.shape)
    leaf = 0.76 + 0.17 * u + 0.38 * rib + 0.21 * branches + flecks
    fruit = 0.98 + 0.48 * flecks - 0.084 * np.cos(14 * np.pi * u) * (v - 0.5)
    for name, value in [("lamina", leaf), ("cuticle", fruit)]:
        start = model.tex_adr[model.texture(name).id]
        rgb = np.repeat(np.clip(value * 255, 0, 255).astype("uint8"), 3)
        model.tex_data[start : start + rgb.size] = rgb
