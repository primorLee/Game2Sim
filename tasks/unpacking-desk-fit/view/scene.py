"""Desk corner, stationery, sliding carton and XYZ stage, in world metres."""

import math
import random

import numpy as np
from env.layout import COLUMNS, DESK_Y, HEIGHTS, SIZES, TRAY_Y

from .camera import Camera
from .geometry import DARK, LIGHT, STEEL, Scene, X, Y, Z, body_pose, pose, rot

BRASS = "b68d51"
OAK = "oak_wood_planks"
GREEN = "275247"
KRAFT = "b88452"
PAPER = "f7eed7"
ACCENT = "cd5533"


def stationery(s, name):
    x, y = SIZES[name]
    h = HEIGHTS[name]
    top = h * 0.5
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


def carton(s):
    s.group("carton")
    s.box((0, TRAY_Y, 0.0004), (1.9, 0.348, 0.0008), "bf905e", tex="painted_plaster_wall", scale=1.07)
    for x in (-0.88, 0, 0.88):
        s.box((x, TRAY_Y, 0.00088), (0.004, 0.344, 0.0004), "77502d")
    for side in (-1, 1):
        s.box((0, TRAY_Y + side * 0.186, 0.06), (1.94, 0.024, 0.12), KRAFT, 0.003)
        s.box((side * 0.964, TRAY_Y, 0.06), (0.024, 0.376, 0.12), KRAFT, 0.002)
        s.box((0, TRAY_Y + side * 0.186, 0.119), (1.931, 0.018, 0.003), "dab179", 0.001)
        for x in (-0.87, -0.28, 0.28, 0.87):
            s.box((x, TRAY_Y + side * 0.198, 0.06), (0.075, 0.0015, 0.119), "c89c60", rough=0.39)
        s.box((side * 0.964, TRAY_Y, 0.119), (0.012, 0.371, 0.003), "dfb47a")
    for y in (-0.06, -0.889):
        s.box((0, y, 0.128), (1.92, 0.022, 0.018), "824f2a", 0.003)
    s.tag((0, TRAY_Y - 0.199, 0.058), 0.265, 0.056, "STUDY    /    02", PAPER, DARK, u=X, v=Z)
    s.group("cover")
    s.box(
        (0, 0, 0),
        (1.956, 0.396, 0.012),
        (1.12, 0.82, 0.54),
        0.003,
        tex="painted_plaster_wall",
        scale=1.23,
    )
    s.box((0, 0.060, 0.039), (0.29, 0.026, 0.066), "765032", 0.005)
    s.box((0, 0.06, 0.068), (0.287, 0.027, 0.008), "d5a864", 0.002)
    s.tag((0, 0.047, 0.042), 0.18, 0.039, "SLIDE OPEN", "62412a", PAPER, u=X, v=Z)
    for x in (-0.81, 0.81):
        s.box((x, 0, 0.0066), (0.061, 0.394, 0.001), "d2a667", rough=0.3)
        for sign in (-1, 1):
            s.box((x + sign * 0.03, 0, 0.007), (0.001, 0.392, 0.0005), "9c713c")
    s.box((0, 0, 0.0063), (1.94, 0.002, 0.0004), "74432b")
    s.tag((-0.575, 0.042, 0.0067), 0.274, 0.074, "02   /   OFFICE", PAPER, "563e28")
    s.tag((0.526, -0.076, 0.0067), 0.26, 0.063, "HANDLE WITH CARE", KRAFT, "53351e")
    for t in (-1, 1):
        s.box((t * 0.019, -0.113, 0.007), (0.009, 0.063, 0.0015), "4d3b2d", R=rot(Z, -t * 0.65))
    s.box((0, -0.069, 0.007), (0.009, 0.095, 0.0015), "4d3b2d")


def robot(s):
    gunmetal = "465458"
    s.group("stand")
    for side in (-1, 1):
        x = side * 1.04
        for y in (-0.695, 0.711):
            s.box((x, y, 0.012), (0.136, 0.127, 0.024), DARK, 0.008)
            s.box((x, y, 0.266), (0.059, 0.055, 0.505), STEEL, 0.005, metal=0.73)
            s.box((x, y - 0.028, 0.28), (0.013, 0.002, 0.49), gunmetal)
            for dx in (-0.047, 0.047):
                s.fastener((x + dx, y, 0.025), 0.009)
        s.box((x, 0, 0.507), (0.064, 1.46, 0.064), gunmetal, 0.006, metal=0.62)
        s.cyl((x, 0, 0.539), 0.010, 1.398, STEEL, Y, 16, metal=0.82)
        s.box((x, -0.756, 0.505), (0.076, 0.081, 0.079), DARK, 0.008)
        s.box((x, -0.79, 0.505), (0.072, 0.018, 0.075), ACCENT, 0.004)
    s.group("bridge")
    # The rail follows Y. A short cantilever leaves the contact patch visible.
    s.box((0, 0.108, 0.553), (2.087, 0.048, 0.076), LIGHT, 0.005, metal=0.52)
    s.box((0, 0.081, 0.553), (2.061, 0.006, 0.022), gunmetal, metal=0.65)
    s.cyl((0, 0.067, 0.548), 0.009, 2.084, STEEL, X, 16, metal=0.8)
    for x in (-1.04, 1.04):
        s.box((x, 0.108, 0.55), (0.092, 0.154, 0.102), gunmetal, 0.01, metal=0.26)
        s.box((x, 0.108, 0.596), (0.094, 0.161, 0.021), ACCENT, 0.005)
        for y in (0.061, 0.149):
            s.fastener((x, y, 0.609), 0.0085)
    s.group("head")
    s.box((0, 0.033, 0.56), (0.121, 0.117, 0.134), DARK, 0.008)
    s.box((0, 0.036, 0.619), (0.124, 0.124, 0.036), ACCENT, 0.007)
    s.tag((0, 0.036, 0.638), 0.096, 0.026, "AXIS Z", ACCENT, "fff1d8")
    for x in (-0.04, 0.04):
        s.cyl((x, -0.005, 0.493), 0.008, 0.076, STEEL)
    s.group("palm")
    s.box((0, 0, 0.212), (0.047, 0.04, 0.425), "889497", 0.003, metal=0.68)
    s.box((0, -0.022, 0.213), (0.011, 0.005, 0.421), DARK, 0.002)
    s.box((0, 0, 0), (0.272, 0.044, 0.028), gunmetal, 0.005, metal=0.45)
    s.box((0, 0, 0.021), (0.148, 0.055, 0.034), LIGHT, 0.004)
    s.box((0, -0.027, 0.018), (0.098, 0.005, 0.027), ACCENT, 0.002)
    for x in (-0.099, 0.099):
        s.fastener((x, 0, 0.015))
    s.pipe([(0, 0, 0.082), (0.061, -0.079, 0.096), (0.075, -0.145, 0.099)], 0.005, DARK)
    s.box((0.075, -0.159, 0.103), (0.043, 0.046, 0.034), DARK, 0.006)
    s.cyl((0.074, -0.147, 0.089), 0.014, 0.016, "364e5c", (0, 0.5, -1), rough=0.17)
    for j in (3, 4):
        s.group(j)
        s.box((0, 0, 0), (0.022, 0.062, 0.092), STEEL, 0.004, metal=0.65)
        s.box((0.010 if j == 3 else -0.010, 0, -0.017), (0.004, 0.060, 0.055), DARK, 0.0016)
        s.box((0, 0, 0.055), (0.022, 0.032, 0.026), gunmetal, 0.003)
        s.box((0, -0.031, 0.015), (0.018, 0.003, 0.04), ACCENT, 0.001)


def room(s, world):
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
    p = (-1.196, 0.56)
    s.cyl((*p, 0.021), 0.127, 0.042, GREEN)
    s.cyl((*p, 0.046), 0.07, 0.013, BRASS)
    s.pipe([(*p, 0.05), (-1.171, 0.61, 0.531), (-0.86, 0.504, 0.787)], 0.016, BRASS, metal=0.77)
    s.cyl((-0.86, 0.504, 0.72), 0.079, 0.135, GREEN)
    s.cyl((-0.86, 0.504, 0.657), 0.117, 0.041, GREEN)
    s.cyl((-0.86, 0.504, 0.635), 0.108, 0.007, "ffe3a4", glow=3)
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
    s.box((0, DESK_Y, 0.0004), (1.924, 0.41, 0.0008), "244d4b")
    for side in (-1, 1):
        s.box((0, DESK_Y + side * 0.196, 0.0012), (1.907, 0.002, 0.0007), "a6966d")
    for x, (width, depth) in zip(COLUMNS, world.scene["pads"]):
        s.box((x, DESK_Y, 0.0015), (width, depth, 0.001), "f4dc9c")
        s.box((x, DESK_Y, 0.0021), (width - 0.009, depth - 0.009, 0.0005), "426a61")


def make(world):
    s = Scene()
    room(s, world)
    carton(s)
    robot(s)
    for name in world.items:
        s.group(name)
        stationery(s, name)
    return Camera(
        s, (0, 0, 0.24), 1.83, (-0.88, 0.31, 1.44), (-0.86, 0.5, 0.62), (1.00, 0.72, 0.35), 1.30
    )


def picture(w, width, height, view):
    if getattr(w, "camera", None) is None:
        w.camera = make(w)
    b = w.b
    f = w.camera.scene.frame
    for name, body in w.items.items():
        f[name] = body_pose(b, body)
    f["cover"] = body_pose(b, w.lid, 0)
    for j, name in ((2, "palm"), (3, 3), (4, 4)):
        f[name] = body_pose(b, w.robot, j)
    x, y, z = f["palm"][:3, 3]
    f["bridge"] = pose((0, y, 0))
    f["head"] = pose((x, y, 0))
    if view == "wrist":
        args = ((x + 0.075, y - 0.153, z + 0.080), (x, y, z - 0.096), 78)
    elif view == "items":
        args = ((-0.15, -1.01, 1.57), (0.0, -0.249, 0.07), 33)
    elif view == "open":
        args = ((-0.96, -2.48, 1.85), (-0.065, -0.048, 0.174), 36.5)
    elif view == "room":
        args = ((0.32, -3.01, 2.54), (0, 0.012, 0.147), 29)
    else:
        args = ((0, -1.54, 2.90), (0, -0.032, 0.104), 28)
    return w.camera.render(*args, width, height)
