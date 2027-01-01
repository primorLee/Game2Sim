"""Pilot line for a small batch. Only the machine's internal inventory is schematic."""

import math
import random

import numpy as np

from env.ore import lump

from .camera import Camera
from .geometry import DARK, STEEL, Scene, X, Y, Z, body_pose, pose, rot, unit
from .panda_view import frame, keyboard, panda, update

JADE = "1a6b69"
INK = "1e292d"
OCHRE = "df8a1b"
WHITE = "eee8d4"


def workshop(s):
    s.box(
        (0.34, 0, -0.032),
        (1.4, 1.42, 0.064),
        (1.33, 1.62, 1.78),
        0.009,
        tex="hangar_concrete_floor",
        scale=1.22,
        metal=0.37,
    )
    s.box((0.34, -0.644, -0.28), (1.28, 0.077, 0.438), JADE, 0.008)
    s.box((0.34, -0.686, -0.151), (0.66, 0.012, 0.046), DARK, 0.003)
    for i in range(4):
        s.box((0.34, -0.669, -0.184 - i * 0.081), (1.19, 0.048, 0.076), JADE, 0.005)
    s.box((0, 0, -0.787), (5.7, 5.7, 0.095), (1.60, 1.73, 1.86), tex="hangar_concrete_floor", scale=2.32)
    s.box(
        (0.41, 0.831, 0.57), (6, 0.085, 2.78), (0.99, 1.11, 1.21), tex="painted_plaster_wall", scale=1.88
    )
    s.box(
        (-0.581, -0.19, 0.57), (0.065, 5, 3.4), (0.9, 1.04, 1.13), tex="painted_plaster_wall", scale=2.0
    )
    for y in (-0.70, 0.13):
        s.box((-0.54, y, 0.492), (0.028, 0.663, 0.580), "cbdde1", glow=1.10)
        for t in (-0.27, 0, 0.27):
            s.box((-0.501, y, 0.49 + t), (0.042, 0.692, 0.041), DARK, 0.003)
        for t in (-0.336, 0, 0.336):
            s.box((-0.498, y + t, 0.49), (0.048, 0.035, 0.58), INK)
    for j in range(3):
        y = 0.645 + j * 0.043
        z = 0.66 - j * 0.063
        s.pipe(
            [(-0.52, y, z), (0.42, y, z), (0.485, y, z - 0.062), (0.485, y, 0.12)],
            0.018,
            ("8a9b9c", "874626", "606e74")[j],
            metal=0.58,
        )
        for x in (-0.37, 0.079, 0.319):
            s.cyl((x, y, z), 0.026, 0.033, DARK, X, metal=0.7)
    s.box((0.277, 0.514, 0.191), (0.693, 0.217, 0.382), JADE, 0.019, metal=0.28)
    s.box((0.277, 0.391, 0.213), (0.634, 0.037, 0.282), INK, 0.012)
    s.box((0.277, 0.368, 0.213), (0.598, 0.019, 0.246), "3d4c4c", 0.006)
    for x in (0.009, 0.548):
        for z in (0.123, 0.309):
            s.fastener((x, 0.356, z), 0.010, -Y)
    s.tag((0.286, 0.356, 0.27), 0.415, 0.068, "MILL    /    07", INK, "ffc15c", u=X, v=Z)
    s.tag((0.277, 0.356, 0.143), 0.394, 0.043, "2 PLATES    >    1 GEAR", INK, WHITE, u=X, v=Z)
    s.tag((0.277, 0.356, 0.193), 0.394, 0.043, "GEAR + PLATE    >    2 BELTS", INK, WHITE, u=X, v=Z)
    for i in range(12):
        s.box((0.051 + i * 0.039, 0.508, 0.384), (0.016, 0.126, 0.008), DARK, 0.003)
    for x in (0.043, 0.535):
        s.cyl((x, 0.493, 0.411), 0.021, 0.062, INK)
        s.cyl((x, 0.493, 0.456), 0.019, 0.046, "feb849", glow=0.66)
    s.box((0.789, 0.501, 0.209), (0.232, 0.193, 0.418), "525e60", 0.016, metal=0.4)
    for j in range(12):
        s.box((0.79, 0.402, 0.173 + j * 0.014), (0.161, 0.008, 0.006), INK, 0.002)
    s.pipe(
        [(0.788, 0.502, 0.41), (0.788, 0.502, 0.599), (0.788, 0.564, 0.659), (0.788, 0.79, 0.66)],
        0.041,
        STEEL,
        metal=0.78,
    )
    for i in range(3):
        s.cyl((0.788, 0.502, 0.452 + i * 0.067), 0.048, 0.012, DARK, metal=0.55)
    s.pipe(
        [
            (0.815, 0.4, 0.101),
            (0.866, 0.334, 0.083),
            (0.887, 0.273, 0.025),
            (0.879, 0.202, 0.011),
            (0.903, 0.154, 0.013),
            (0.931, -0.289, 0.011),
            (0.948, -0.328, 0.011),
        ],
        0.009,
        "ad4b27",
    )
    for x in (-0.191, 0.896):
        s.box((x, -0.195, 0.0009), (0.029, 0.748, 0.0018), OCHRE)
        for i in range(14):
            s.box((x, -0.537 + i * 0.052, 0.0023), (0.027, 0.019, 0.001), INK, R=rot(Z, -0.48))
    for i in range(9):
        for j in range(3):
            s.fastener((0.085 + 0.084 * i, -0.512 + j * 0.048, 0.001), 0.007)
    for i in range(2):
        s.box((0.114 + i * 0.046, -0.30, 0.019), (0.036, 0.202, 0.038), "54666a", 0.003, metal=0.67)
        for j in range(5):
            s.cyl((0.114 + i * 0.046, -0.371 + j * 0.036, 0.041), 0.011, 0.008, DARK, n=16)
    # Metal collection bins behind the processing counter.
    for y, label in ((-0.245, "PLATE"), (-0.048, "GEAR"), (0.151, "BELT")):
        s.box((0.787, y, 0.0014), (0.149, 0.154, 0.003), "364144", 0.001)
        for side in (-1, 1):
            s.box((0.787 + side * 0.071, y, 0.018), (0.007, 0.155, 0.036), STEEL, 0.002, metal=0.77)
            s.box((0.787, y + side * 0.074, 0.018), (0.148, 0.006, 0.036), STEEL, 0.002, metal=0.77)
        s.tag((0.787, y - 0.098, 0.001), 0.106, 0.021, label, DARK, WHITE)


def machines(s, w):
    x, y = w.scene["feed"]
    for sign in (-1, 1):
        s.box((x + sign * 0.054, y, 0.009), (0.009, 0.115, 0.018), OCHRE, 0.002)
        s.box((x, y + sign * 0.054, 0.009), (0.10, 0.009, 0.018), OCHRE, 0.002)
    s.box((x, y, 0.0005), (0.098, 0.098, 0.001), INK)
    for j in range(7):
        s.box((x - 0.039 + j * 0.013, y, 0.0018), (0.006, 0.086, 0.0018), "6c7673", metal=0.67)
    s.tag((x, y - 0.078, 0.001), 0.116, 0.025, "FEED", INK, "ffc053")
    for i, (x, y) in enumerate(w.scene["ore"]):
        s.box((x, y, 0.00015), (0.111, 0.112, 0.0003), JADE)
        s.box((x, y, 0.00042), (0.103, 0.104, 0.0002), "293333")
        s.tag((x, y - 0.044, 0.00084), 0.067, 0.014, f"ORE  0{i + 1}", JADE, WHITE)
    s.tag((0.457, -0.369, 0.001), 0.338, 0.044, "BATCH  04   /   IRON", INK, "f6c564")
    keyboard(s, w.scene, "gear", "GEAR", "c07617")
    keyboard(s, w.scene, "belt", "BELT", "19736a")
    for i in range(4):
        s.group(f"ore_{i}")
        xyz, faces = lump(i)
        points = np.array(xyz)
        palette = [
            "674337",
            "704333",
            "64534f",
            "654b3c",
            "835940",
            "56504c",
            "464349",
            "6c493a",
            "603c34",
        ]
        rng = random.Random(520 + i)
        for corners in faces:
            tri = points[list(corners)]
            normal = unit(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
            tangent = unit(tri[1] - tri[0])
            uv = tri @ np.stack([tangent, np.cross(normal, tangent)], axis=1) / 0.039
            tint = np.array([1.94, 1.57, 1.37]) * rng.uniform(0.87, 1.18)
            smooth = unit(0.59 * normal + 0.41 * unit(tri))
            s.emit(tri, smooth, tint, rough=0.72, metal=0.13, tex="hangar_concrete_floor", uv=uv)
        for j in range(82):
            tri = points[list(faces[rng.randrange(0, len(faces) - 8)])]
            pt = tri.mean(axis=0)
            if abs(pt[1]) > 0.018:
                continue
            size = rng.uniform(0.00045, 0.0018)
            s.box(
                pt,
                (size, size * 0.73, size),
                rng.choice(palette),
                0.00015,
                R=rot(Z, j * 1.24) @ rot(X, j),
                metal=0.34,
            )
    for j in range(4):
        s.group(f"plate{j}")
        s.box((0, 0, 0), (0.102, 0.098, 0.0083), "9aa7ab", 0.0013, metal=0.60, rough=0.28)
        for side in (-1, 1):
            s.box((0, side * 0.042, 0.00422), (0.098, 0.002, 0.0003), "6a777d", metal=0.45)
        s.tag((0, -0.023, 0.00432), 0.062, 0.016, "Fe   /   0" + str(j + 1), "838f93", "35454a")
    for j in range(2):
        s.group(f"gear{j}")
        z = 0.0
        s.cyl((0, 0, z), 0.047, 0.017, "9caaae", Z, 36, metal=0.72)
        s.cyl((0, 0, z + 0.005), 0.015, 0.014, DARK, Z, 16)
        for k in range(14):
            a = math.tau * k / 14
            s.box(
                (0.05 * math.cos(a), 0.05 * math.sin(a), z),
                (0.014, 0.012, 0.017),
                "aeb9b9",
                0.001,
                R=rot(Z, a),
                metal=0.7,
            )
        s.group(f"belt{j}")
        for k in range(8):
            s.cyl((0, (k - 3.5) * 0.014, 0), 0.0066, 0.051, STEEL, X, 16, metal=0.80)
        for offset in (-0.026, 0.026):
            s.box((offset, 0, 0), (0.005, 0.124, 0.025), OCHRE, 0.001)
    s.group("heat")
    x, y = w.scene["feed"]
    for j in range(6):
        s.box((x - 0.0325 + j * 0.013, y, 0.0025), (0.006, 0.082, 0.0023), "f56823", glow=1.5)


def make(w):
    s = Scene()
    workshop(s)
    machines(s, w)
    panda(s)
    return Camera(
        s, (0.365, 0, 0.197), 1.08, (-0.82, -0.79, 1.25), (0.54, 0.21, 0.61), (0.53, 0.52, 0.48), 1.57
    )


def picture(w, g, width, height, view):
    if w.camera is None:
        w.camera = make(w)
    f = update(w)
    for key in g.consumed:
        f[key] = None
    f["heat"] = pose() if g.pending else None
    for key, count, limit, y in [
        ("plate", g.plates, 4, -0.245),
        ("gear", g.gears, 2, -0.048),
        ("belt", g.belts, 2, 0.151),
    ]:
        for i in range(limit):
            f[f"{key}{i}"] = body_pose(w.b, w.products[key][i]) if i < len(w.products[key]) else None
    views = {
        "stock": ((1.142, -0.223, 0.521), (0.772, -0.02, 0.008), 54),
        "ore": ((0.763, -0.52, 0.253), (0.45, -0.16, 0.021), 43),
        "station": ((1.28, -1.39, 1.13), (0.35, 0.025, 0.210), 34.5),
        "load": ((1.007, -0.395, 0.532), (0.492, 0.089, 0.071), 35),
        "main": ((0.68, -0.969, 1.25), (0.446, 0, 0.123), 37),
    }
    return frame(w, view, views, width, height)
