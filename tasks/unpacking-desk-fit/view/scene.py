"""A daylight study, hand-scale stationery and an articulated Franka Panda."""

import math
import random

import numpy as np

from env.layout import COLUMNS, DESK_X, HEIGHTS, MAT, RIDGE, SIZES, TRAY_X

from .camera import Camera
from .geometry import DARK, STEEL, Scene, X, Y, Z, body_pose, rot
from .panda_view import frame, panda, update

BRASS = "b68d51"
OAK = "oak_wood_planks"
GREEN = "275247"
KRAFT = "b88452"
PAPER = "f7eed7"
ACCENT = "cd5533"


def stationery(s, name):
    x, y = {
        "memo": (0.084, 0.074),
        "folio": (0.157, 0.140),
        "pencil_tin": (0.082, 0.190),
        "sketchbook": (0.126, 0.105),
        "journal": (0.105, 0.142),
    }[name]
    h = HEIGHTS[name]
    top = h * 0.5
    size = (x, y)
    if name == "memo":
        for side in range(9):
            s.box(
                (0, 0, -top + (side + 0.5) * h / 9),
                (x, y, h / 9 - 0.00015),
                ("f6c54e", "ffd669", "ffd975")[side % 3],
                0.00065,
            )
        s.tag((0, 0.01, top + 0.00015), 0.065, 0.014, "TO DO", "ffdf78", "76543e")
        for i in range(3):
            s.box((0.004, -0.004 - 0.009 * i, top + 0.0003), (0.049, 0.0009, 0.00028), "be9455")
    elif name == "folio":
        s.box((0, 0, 0), (x - 0.004, y - 0.004, h - 0.003), PAPER, 0.001)
        for i in range(11):
            s.box((0, -y * 0.5 + 0.002, (i - 5) * 0.004), (x - 0.012, 0.0005, 0.0003), "ac9e81")
        for sign in (-1, 1):
            s.box((0, 0, sign * (top - 0.0012)), (x, y, 0.0024), "3e6287", 0.001)
        s.box((-x * 0.5 + 0.004, 0, 0), (0.008, y, h), "25486b", 0.002)
        s.box((x * 0.19, 0.001, top + 0.0008), (0.009, y, 0.0018), DARK, 0.0005)
        s.box((-0.023, 0.018, top + 0.0004), (0.071, 0.052, 0.001), PAPER)
        s.tag((-0.023, 0.024, top + 0.0011), 0.064, 0.018, "ARCHIVE", PAPER, DARK)
        s.box((-0.023, 0.008, top + 0.0011), (0.057, 0.0013, 0.0003), STEEL)
        s.box((0.046, 0.059, top + 0.0011), (0.042, 0.016, 0.0017), "ddae5c", 0.0006)
    elif name == "pencil_tin":
        s.box((0, 0, -0.004), (x, y, h - 0.008), "27756c", 0.008, rough=0.29, metal=0.51)
        s.box((0, 0, top - 0.011), (x, y, 0.003), STEEL, 0.001, metal=0.8)
        s.box((0, 0, top - 0.005), (x, y, 0.010), "639b87", 0.0048, metal=0.34, rough=0.28)
        s.box((0, 0, top), (x - 0.010, y - 0.014, 0.0018), "266c65", 0.0008, metal=0.3)
        for pos in (-0.024, -0.012, 0, 0.012, 0.024):
            s.box((pos, -0.024, top + 0.001), (0.003, 0.105, 0.0018), "5c9c8c", 0.0008)
        s.tag((0, 0.051, top + 0.0015), 0.061, 0.021, "PENCILS", "e7debd", GREEN)
        s.box((0, -y * 0.5, top - 0.01), (0.022, 0.002, 0.012), STEEL, 0.001, metal=0.85)
    else:
        sketch = name == "sketchbook"
        ink = "a94630" if sketch else "463453"
        s.box((0, 0, 0), (x - 0.002, y - 0.002, h - 0.005), PAPER, 0.002)
        for side in (-1, 1):
            s.box((0, 0, side * (top - 0.0015)), (x, y, 0.003), ink, 0.0014)
        for i in range(6):
            s.box((0, -y * 0.5 + 0.001, -0.012 + 0.004 * i), (x - 0.007, 0.0005, 0.0003), "c2ae8b")
        if sketch:
            for j in range(8):
                s.pipe(
                    [
                        (-x / 2, -0.043 + j * 0.012, top - 0.004),
                        (-x / 2, -0.043 + j * 0.012, top + 0.002),
                        (-0.049, -0.043 + j * 0.012, top + 0.002),
                        (-0.049, -0.043 + j * 0.012, top - 0.002),
                    ],
                    0.0012,
                    DARK,
                )
            s.tag((0.005, 0.013, top + 0.00015), 0.080, 0.021, "FIELD NOTES", ink, PAPER)
            for k in (-1, 1):
                s.box((0.005, 0.013 + k * 0.012, top + 0.0003), (0.078, 0.001, 0.0004), BRASS)
        else:
            s.box((-x * 0.5 + 0.003, 0, 0), (0.006, y, h), ink, 0.002)
            s.box((0.032, 0, top + 0.0006), (0.006, y, 0.0013), "b48c55", 0.0005)
            s.tag((-0.006, 0.017, top + 0.0002), 0.053, 0.018, "JOURNAL", ink, "ebc885")
            s.box((-0.028, -y * 0.5, 0), (0.009, 0.008, 0.001), "b9903d")

    rotation = rot(Z, math.pi / 2) if name == "pencil_tin" else np.eye(3)
    sx, sy = size[::-1] if name == "pencil_tin" else size
    fit_mesh(s, name, (SIZES[name][0] / sx, SIZES[name][1] / sy, 1), rotation=rotation)


def fit_mesh(s, key, scale, offset=(0, 0, 0), rotation=None):
    """Fit the visual details into a measured collision envelope before rendering."""
    if rotation is None:
        rotation = np.eye(3)
    for data in s.parts[key]:
        data[:, :3] = (data[:, :3] @ rotation.T) * scale + offset
        data[:, 3:6] = (data[:, 3:6] @ rotation.T) / scale
        data[:, 3:6] /= np.maximum(np.linalg.norm(data[:, 3:6], axis=1, keepdims=True), 1e-8)


def room(s):
    s.box((0, 0, -0.032), (2.70, 1.88, 0.064), (1.02, 1.08, 1.12), 0.012, tex=OAK, scale=2.84)
    s.box((0, 1.074, 0.22), (14, 0.121, 3.7), (1.13, 1.17, 1.09), tex="painted_plaster_wall", scale=1.88)
    s.box((0, 0, -0.86), (16, 14, 0.105), "805738", tex=OAK, scale=4)
    for side in (-1, 1):
        for y in (-0.773, 0.757):
            s.box((side * 1.203, y, -0.43), (0.097, 0.090, 0.77), "563b2e", 0.009)
    # Window, mullions, sill, pinboard and a desk lamp.
    s.box((-0.701, 1.001, 0.726), (1.39, 0.024, 1.1), "c3e0f1", glow=1.43)
    for x in (-1.39, -0.715, -0.010):
        s.box((x, 0.967, 0.697), (0.043, 0.058, 1.11), PAPER, 0.004)
    for z in (0.175, 0.717, 1.24):
        s.box((-0.696, 0.96, z), (1.433, 0.055, 0.043), PAPER, 0.004)
    s.box((-0.715, 0.943, 0.136), (1.54, 0.161, 0.052), "eddfbf", 0.004)
    for i in range(4):
        s.box((-0.693, 0.896, 0.99 + i * 0.057), (1.384, 0.062, 0.007), PAPER, 0.002, R=rot(X, 0.65))
    s.box((0.679, 0.979, 0.613), (1.025, 0.052, 0.667), "876445", 0.016)
    s.box((0.679, 0.949, 0.613), (0.965, 0.015, 0.603), "d3ab7c", 0.006)
    for j, c in enumerate(("fff9e4", "f5cb75", "e6ecda", "c2d8dc")):
        x = 0.349 + j * 0.211
        z = 0.70 - j % 2 * 0.126
        s.box((x, 0.934, z), (0.164, 0.003, 0.193), c, R=rot(Y, 0.064 * (-1) ** j))
        s.cyl((x, 0.931, z + 0.072), 0.008, 0.012, ACCENT, Y)
        for k in range(3):
            s.box((x - 0.018, 0.931, z + 0.029 - k * 0.024), (0.088 - k * 0.009, 0.001, 0.003), "92795d")
    p = (-1.192, -0.56)
    s.cyl((*p, 0.021), 0.127, 0.042, GREEN)
    s.cyl((*p, 0.046), 0.07, 0.013, BRASS)
    s.pipe([(*p, 0.05), (-1.17, -0.64, 0.476), (-0.902, -0.566, 0.669)], 0.016, BRASS, metal=0.77)
    s.cyl((-0.902, -0.566, 0.603), 0.079, 0.135, GREEN)
    s.cyl((-0.902, -0.566, 0.540), 0.117, 0.041, GREEN)
    s.cyl((-0.902, -0.566, 0.518), 0.108, 0.007, "ffe3a4", glow=3)
    rng = random.Random(17)
    for i in range(11):
        x = 0.32 + i * 0.058
        h = rng.uniform(0.17, 0.28)
        c = rng.choice([GREEN, "7f3934", "efc980", "334a55", "9d7446", PAPER])
        s.box((x, 0.811, h * 0.5), (0.052, 0.145, h), c, 0.003)
        for z in (0.024, 0.046, h - 0.033):
            s.box((x, 0.737, z), (0.046, 0.002, 0.004), BRASS)
    s.cyl((1.207, 0.345, 0.062), 0.076, 0.124, "bb7451")
    s.cyl((1.207, 0.345, 0.123), 0.082, 0.024, "cf8e62")
    s.cyl((1.207, 0.345, 0.136), 0.075, 0.002, "432e20")
    for j in range(19):
        a = 2.4 * j
        d = np.array([math.sin(a), math.cos(a), 0])
        p = np.array([1.207, 0.345, 0.137])
        top = p + d * rng.uniform(0.043, 0.116) + Z * rng.uniform(0.08, 0.214)
        s.pipe([p, top], 0.002, "465b34")
        s.box(
            top,
            (0.054, 0.012, 0.117),
            rng.choice(["365642", "5f8348", "446239"]),
            0.005,
            R=rot(Z, -a) @ rot(X, -0.72),
        )
    for j in range(3):
        s.cyl((-0.49, 0.636 + j * 0.016, 0.007), 0.0065, 0.169, ("ab4334", "cc9234", GREEN)[j], X, 6)
        s.cyl((-0.402, 0.636 + j * 0.016, 0.007), 0.0065, 0.017, BRASS, X, 8)
    for i in range(3):
        s.box(
            (-0.722, 0.676, 0.003 + i * 0.006), (0.224, 0.165, 0.006), PAPER, 0.001, R=rot(Z, 0.067 * i)
        )
    s.cyl((1.202, -0.372, 0.059), 0.068, 0.118, "eae1cc")
    s.cyl((1.202, -0.372, 0.119), 0.061, 0.002, "49291d")
    s.pipe(
        [(1.26, -0.372, 0.034), (1.308, -0.372, 0.04), (1.308, -0.372, 0.09), (1.26, -0.372, 0.093)],
        0.009,
        PAPER,
    )
    fit_mesh(s, "room", (1.40 / 2.7, 1.42 / 1.88, 0.8), (0.34, 0, 0))


def carton(s, scene):
    s.group("desk")
    s.box((0, 0, 0.001), (0.20, 0.20, 0.002), "525d64", 0.0008, metal=0.58)
    for u in (-0.085, 0.085):
        for v in (-0.085, 0.085):
            s.fastener((u, v, 0.003), 0.005)
    s.pipe(
        [
            (-0.074, 0, 0.028),
            (-0.143, 0.026, 0.007),
            (-0.19, 0.127, 0.007),
            (-0.166, 0.45, 0.007),
            (-0.2, 0.76, 0.007),
        ],
        0.005,
        DARK,
    )
    for j in range(3):
        s.box(
            (0.074, -0.534, 0.003 + j * 0.006),
            (0.146, 0.203, 0.006),
            ("476777", "dfc189", "99604b")[j],
            0.002,
            R=rot(Z, 0.049 * j),
        )
    s.tag((0.07, -0.513, 0.0182), 0.103, 0.028, "STUDIO    /    02", "99604b", PAPER)
    s.cyl((0.135, -0.545, 0.022), 0.0037, 0.152, "d3a552", (0.13, 1, 0), 8)
    s.cyl((0.145, -0.467, 0.022), 0.0039, 0.012, BRASS, (0.13, 1, 0), 12)
    s.cyl((0.965, -0.281, 0.003), 0.061, 0.006, "945d3d")
    s.box((DESK_X, 0, 0.0004), (*MAT, 0.0008), "244d4b", 0.0003)
    for side in (-1, 1):
        s.box((DESK_X + side * 0.082, 0, 0.00105), (0.0011, 0.681, 0.00045), "b69a65")
    for y, size in zip(COLUMNS, scene["pads"]):
        s.box((DESK_X, y, 0.00125), (*size, 0.0004), "e8d39e", 0.00012)
        s.box((DESK_X, y, 0.00150), (size[0] - 0.004, size[1] - 0.004, 0.0002), "385f56")
    s.tag((DESK_X, -0.324, 0.00135), 0.11, 0.019, "DESK    /    02", "244d4b", "e8d39e")
    s.box((TRAY_X, 0, 0.0005), (0.16, 0.785, 0.001), "bc8757", tex="painted_plaster_wall")
    for j in (-0.328, -0.199, -0.067, 0.067, 0.199, 0.328):
        s.box((TRAY_X, j, 0.0011), (0.155, 0.0014, 0.0002), "845931")
    for side in (-1, 1):
        s.box((TRAY_X + side * 0.085, 0, 0.033), (0.01, 0.804, 0.066), KRAFT, 0.0015)
        s.box((TRAY_X, side * 0.397, 0.033), (0.16, 0.01, 0.066), KRAFT, 0.0015)
        s.box((TRAY_X + side * 0.085, 0, 0.066), (0.01, 0.804, 0.0015), "e2b576")
        s.box((TRAY_X, side * 0.397, 0.066), (0.16, 0.01, 0.0015), "e2b576")
        s.box((0.637, side * 0.410, 0.072), (0.365, 0.009, 0.022), "705439", 0.001)
        for y in (-0.327, -0.135, 0.135, 0.327):
            s.box((TRAY_X + side * 0.09, y, 0.033), (0.0008, 0.025, 0.066), "d3a265", rough=0.3)
        s.box((0.637, side * 0.410, 0.031), (0.365, 0.006, 0.062), "b58151", 0.001)
        for x in (0.46, 0.63, 0.818):
            s.box((x, side * 0.410, 0.034), (0.014, 0.013, 0.068), "926537", 0.001)
    for x in (0.452, 0.829):
        s.box((x, 0, 0.077), (0.007, 0.800, 0.011), "805a37", 0.001)
        for y in (-0.385, 0.385):
            s.box((x, y, 0.036), (0.007, 0.02, 0.072), "805a37")
    s.tag((TRAY_X, -0.4026, 0.033), 0.122, 0.028, "STUDY   /   02", PAPER, DARK, u=X, v=Z)
    s.group("cover")
    s.box(
        (0, 0, 0),
        (0.182, 0.808, 0.010),
        (1.10, 0.84, 0.52),
        0.002,
        tex="painted_plaster_wall",
        scale=1.32,
    )
    s.box((RIDGE, 0, 0.025), (0.016, 0.110, 0.04), "6b4425", 0.002)
    s.box((RIDGE, 0, 0.045), (0.016, 0.110, 0.0018), "956339", 0.0005)
    s.tag((RIDGE - 0.0085, 0, 0.027), 0.099, 0.021, "SLIDE OPEN", "704125", PAPER, u=-Y, v=Z)
    for y in (-0.346, 0.346):
        s.box((0, y, 0.0054), (0.18, 0.032, 0.0008), "d7a664", rough=0.34)
        for a in (-0.016, 0.016):
            s.box((0, y + a, 0.0059), (0.179, 0.0008, 0.0002), "a17043")
    s.box((0, 0, 0.00535), (0.00085, 0.805, 0.0007), "9d6b3c")
    s.tag((-0.019, -0.19, 0.0058), 0.154, 0.040, "02   /   OFFICE", PAPER, DARK, u=-Y, v=X)
    s.tag((0.032, 0.193, 0.0059), 0.135, 0.036, "FRAGILE", KRAFT, "503623", u=-Y, v=X)
    s.box((0.027, 0, 0.0059), (0.071, 0.004, 0.001), DARK)
    for side in (-1, 1):
        s.box((0.052, 0.008 * side, 0.006), (0.027, 0.004, 0.001), DARK, R=rot(Z, -side * 0.607))


def make(w):
    s = Scene()
    room(s)
    carton(s, w.scene)
    for name in w.parts:
        s.group(name)
        stationery(s, name)
    panda(s)
    return Camera(
        s, (0.35, 0, 0.2), 1.11, (-0.88, 0.35, 1.3), (-0.127, -0.426, 0.412), (1.0, 0.72, 0.35), 1.41
    )


def picture(w, g, width, height, view):
    if w.camera is None:
        w.camera = make(w)
    f = update(w)
    f["cover"] = body_pose(w.b, w.lid, 0)
    views = {
        "station": ((0.91, -1.56, 1.30), (0.335, 0.01, 0.226), 35.5),
        "open": ((0.814, -0.714, 0.627), (0.535, 0.003, 0.094), 36),
        "items": ((0.28, -0.10, 0.49), (0.55, 0.0, 0.026), 46),
        "placed": ((0.702, -0.06, 0.879), (0.366, 0.0, 0.014), 30),
        "top": ((0.418, -0.119, 1.56), (0.44, 0.01, 0.012), 39),
    }
    return frame(w, view, views, width, height)
