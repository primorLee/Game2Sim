"""Dock 04. The pickup row, parcel poses, lift and both fingers follow Bullet."""

import math
import random

from .camera import Camera
from .geometry import DARK, STEEL, Scene, X, Y, Z, body_pose, pose, rot

SAFETY = "f7ad32"
TEAL = "09686a"
INK = "192829"


def carton(s, i):
    kraft = ["b6804d", "cb955e", "ce9e67", "b78958", "c78e57"][i % 5]
    s.box(
        (0, 0, 0), (0.18, 0.18, 0.18), (1.34, 0.94, 0.61), 0.0025, tex="painted_plaster_wall", scale=0.68
    )
    for side in (-1, 1):
        s.box((side * 0.045, 0, 0.0896), (0.089, 0.177, 0.0017), kraft, 0.0007)
        s.box((0, side * 0.0901, 0.060), (0.037, 0.0005, 0.059), "ad723a", rough=0.35)
        s.box((0, side * 0.0905, 0.062), (0.0009, 0.0003, 0.055), "7c4e2d")
        s.box((side * 0.0865, 0, 0.0906), (0.002, 0.175, 0.0005), "99673b")
    s.box((0, 0, 0.0909), (0.037, 0.179, 0.0006), "d8a35f", rough=0.29)
    s.box((0, 0, 0.0913), (0.0009, 0.177, 0.0003), "986432")
    s.box((0.044, 0.023, 0.091), (0.062, 0.087, 0.0005), "fff9e6")
    s.tag((0.044, 0.049, 0.0914), 0.055, 0.019, f"D4  0{i + 1}")
    for j in range(17):
        w = 0.0006 if j % 3 else 0.00145
        s.box((0.023 + j * 0.0025, 0.008, 0.0915), (w, 0.018, 0.00025), "222321")
    s.tag((0.035, -0.0906, -0.02), 0.083, 0.027, "D O C K   04", u=X, v=Z)
    s.tag((-0.0903, 0, -0.006), 0.104, 0.031, "HANDLE WITH CARE", kraft, INK, u=-Y, v=Z)
    for x in (-0.068, -0.045):
        s.box((x, -0.0904, 0.033), (0.003, 0.0003, 0.027), INK)
        for k in (-1, 1):
            s.box((x + k * 0.004, -0.0904, 0.042), (0.0025, 0.0004, 0.014), INK, R=rot(Y, -k * 0.70))
    s.box((-0.056, -0.0904, 0.013), (0.041, 0.0004, 0.003), INK)


def tug(s):
    s.group("tug")
    s.box((0, 0, -0.042), (0.449, 0.245, 0.120), DARK, 0.018, rough=0.39)
    s.box((0, 0, 0.038), (0.459, 0.267, 0.133), TEAL, 0.022, rough=0.31, metal=0.32)
    s.box((-0.05, 0, 0.106), (0.328, 0.245, 0.009), "c5d1d0", 0.004, metal=0.5)
    for x in (-0.153, 0.153):
        for sign in (-1, 1):
            y = sign * 0.115
            s.cyl((x, y, -0.069), 0.070, 0.047, "161c20", Y, 32)
            for r, off, c in [(0.052, 0.023, "48525b"), (0.041, 0.025, "aeb7ba"), (0.022, 0.027, DARK)]:
                s.cyl((x, y + sign * off, -0.069), r, 0.004, c, Y, 24, metal=0.6)
            for j in range(6):
                a = math.pi * j / 3
                s.fastener(
                    (x + 0.031 * math.cos(a), y + sign * 0.029, -0.069 + 0.031 * math.sin(a)),
                    0.0036,
                    sign * Y,
                )
    for j in range(8):
        s.box((-0.07 + j * 0.016, -0.1336, 0.049), (0.006, 0.001, 0.039), INK, 0.0003)
    s.box((-0.226, 0, -0.017), (0.019, 0.261, 0.039), SAFETY, 0.005)
    for side in (-1, 1):
        s.box((side * 0.227, 0, 0.047), (0.008, 0.163, 0.027), DARK, 0.003)
        for y in (-0.063, 0.063):
            s.box((side * 0.232, y, 0.047), (0.004, 0.031, 0.013), "bdf5ee", 0.002, glow=0.75)
    s.cyl((-0.133, 0, 0.129), 0.055, 0.04, INK)
    s.cyl((-0.133, 0, 0.154), 0.049, 0.018, SAFETY, rough=0.24)
    s.cyl((-0.133, 0, 0.165), 0.044, 0.005, INK)
    for sign in (-1, 1):
        y = sign * 0.054
        s.box((0.118, y, 0.279), (0.04, 0.034, 0.47), INK, 0.004, metal=0.48)
        s.cyl((0.142, y, 0.296), 0.007, 0.422, STEEL, Z, 12, metal=0.86, rough=0.19)
        for z in (0.125, 0.460):
            s.fastener((0.118, y + sign * 0.018, z), 0.005, sign * Y)
    s.box((0.12, 0, 0.51), (0.065, 0.161, 0.042), TEAL, 0.004)
    s.cyl((0.125, 0, 0.304), 0.011, 0.40, "a8b3ad", Z, 16, metal=0.8)
    s.box((0.173, -0.09, 0.543), (0.045, 0.173, 0.046), DARK, 0.007)
    s.cyl((0.195, -0.155, 0.54), 0.017, 0.018, STEEL, X)
    s.cyl((0.206, -0.155, 0.54), 0.013, 0.005, "133442", X, rough=0.09)
    s.tag((-0.05, -0.134, 0.084), 0.165, 0.029, "MOBILE   /   04", TEAL, "f4fff8", u=X, v=Z)
    s.group("lift")
    s.box((-0.207, 0, 0), (0.306, 0.062, 0.033), SAFETY, 0.005, metal=0.26)
    s.box((-0.31, 0, 0), (0.049, 0.165, 0.072), TEAL, 0.008)
    s.box((-0.115, 0, 0), (0.121, 0.057, 0.045), "d7d9cf", 0.004)
    s.box((0, 0, 0), (0.279, 0.093, 0.041), TEAL, 0.006, metal=0.25)
    for y in (-0.038, 0.038):
        s.cyl((0, y, -0.024), 0.006, 0.251, STEEL, X, 14, metal=0.85)
    for x in (-0.117, 0.117):
        s.fastener((x, 0, 0.0215))
    s.tag((0, 0, 0.0215), 0.104, 0.026, "LIFT  02", INK, "efeedc")
    for i in (1, 2):
        s.group(i)
        s.box((0, 0, 0), (0.026, 0.13, 0.124), "bdc6c7", 0.003, rough=0.31, metal=0.7)
        s.box((0.012 if i == 1 else -0.012, 0, 0), (0.004, 0.126, 0.105), DARK, 0.001)
        for z in (-0.034, 0.033):
            s.fastener((-0.013 if i == 1 else 0.013, 0, z), 0.006, -X if i == 1 else X)


def dock(s):
    s.box((0, 0, -0.05), (9, 8, 0.10), (2.24, 2.44, 2.65), tex="hangar_concrete_floor", scale=3.6)
    for k in range(-3, 4):
        s.box((k * 1.39 + 0.38, 0, 0.00025), (0.005, 7, 0.0004), "474945")
        s.box((0, k * 1.55 + 0.23, 0.00024), (7, 0.005, 0.0004), "474945")
    # Flush steel leveller at the mouth of the shutter.
    s.box(
        (1.515, 0, 0.0006),
        (0.65, 1.66, 0.001),
        (1.56, 1.82, 1.94),
        tex="hangar_concrete_floor",
        scale=1.8,
        metal=0.52,
    )
    for x in (1.18, 1.84):
        s.box((x, 0, 0.0018), (0.034, 1.687, 0.0014), SAFETY)
    for y in (-0.83, 0.83):
        s.box((1.51, y, 0.0019), (0.66, 0.035, 0.001), SAFETY)
    for i in range(17):
        s.box((1.11, -0.77 + i * 0.097, 0.0018), (0.090, 0.045, 0.001), SAFETY, R=rot(Z, -0.52))
    for y in (-0.86, 0.79):
        s.box((-0.33, y, 0.001), (2.60, 0.027, 0.001), "e6d8ac")
    for lane in range(5):
        y = -0.60 + lane * 0.30
        for side in (-1, 1):
            s.box((-1.4, y + side * 0.135, 0.001), (0.49, 0.012, 0.001), "efdfb2")
    s.tag((0.35, -1.082, 0.0012), 1.08, 0.148, "OUTBOUND     /     04", "414948", "eadfc8")
    for x in (-0.55, 0.20, 0.79):
        for t in (-1, 1):
            s.box((x, t * 0.055, 0.0011), (0.16, 0.029, 0.001), "d1ceba", R=rot(Z, -t * 0.74))
    # The concrete divider, impact buffer, scuffs and reflective strips.
    s.box(
        (0, 0.94, 0.22),
        (1.24, 0.24, 0.44),
        (1.65, 1.8, 1.96),
        0.012,
        tex="hangar_concrete_floor",
        scale=1.8,
    )
    s.box((0, 0.94, 0.429), (1.235, 0.239, 0.024), SAFETY, 0.007)
    s.box((0, 0.817, 0.30), (1.2, 0.008, 0.122), INK, 0.002)
    for i in range(10):
        s.box((-0.54 + i * 0.12, 0.812, 0.30), (0.059, 0.003, 0.13), SAFETY, R=rot(Y, 0.47))
    for x in (-0.48, 0.48):
        s.fastener((x, 0.924, 0.442), 0.019)
    # Painted masonry, footing, beams and side loading shutter.
    s.box((0, 2.24, 1.15), (8, 0.12, 2.3), (1.08, 1.17, 1.19), tex="painted_plaster_wall", scale=2.5)
    s.box((0, 2.175, 0.30), (8, 0.012, 0.60), "33575b")
    s.box((0, 2.154, 0.073), (8, 0.047, 0.145), DARK)
    for x in (-2.68, -0.94, 0.99, 2.1):
        s.box((x, 2.114, 1.02), (0.09, 0.12, 2.04), "536065", 0.006, metal=0.58)
        s.box((x, 2.041, 0.32), (0.15, 0.051, 0.64), "d78928", 0.007)
        for z in (0.1, 0.55):
            s.fastener((x, 2.013, z), 0.012, -Y)
    s.tag((0, 2.167, 0.955), 1.12, 0.246, "DISPATCH    04", INK, "ffc44a", u=X, v=Z)
    for x in (-1.9, 1.55):
        s.box((x, 2.14, 1.01), (0.71, 0.036, 0.58), "bddbe3", glow=0.84)
        for a in (-0.35, 0, 0.35):
            s.box((x + a, 2.107, 1.01), (0.027, 0.046, 0.63), DARK)
        for z in (0.71, 1.01, 1.31):
            s.box((x, 2.107, z), (0.74, 0.046, 0.027), DARK)
    for z in (0.31, 0.39):
        s.pipe([(-0.92, 2.128, z), (0.94, 2.128, z)], 0.019, "798a8d", metal=0.45)
    s.box((2.31, 0, 1.13), (0.12, 6, 2.4), "4a575c")
    s.box((2.234, 0, 0.907), (0.04, 1.94, 1.815), "d2e0e3", tex="painted_metal_shutter", scale=1.75)
    s.box((2.203, 0, 0.064), (0.06, 2.0, 0.126), "2a343a")
    for y in (-1.05, 1.05):
        s.box((2.156, y, 0.913), (0.16, 0.14, 1.85), DARK, 0.017)
        s.box((2.039, y, 0.24), (0.13, 0.246, 0.48), SAFETY, 0.016)
        for z in (0.13, 0.26, 0.39):
            s.box((1.971, y, z), (0.008, 0.24, 0.062), INK)
    s.tag((2.202, 0, 0.69), 0.92, 0.23, "BAY   04", SAFETY, INK, u=-Y, v=Z)
    for y in (-0.72, 0.72):
        s.cyl((2.116, y, 0.036), 0.087, 0.062, DARK)
        s.cyl((2.116, y, 0.115), 0.054, 0.138, SAFETY)
    # A stacked pallet and shrink-band straps outside the travel envelope.
    s.group("pallet", pose((0, 0.09, 0)))
    for i in range(3):
        x = -2.29 + i * 0.412
        s.box((x, 1.803, 0.057), (0.074, 0.48, 0.114), "987449")
    for j in range(5):
        s.box((-1.88, 1.62 + j * 0.09, 0.125), (1.036, 0.076, 0.028), "c49e6e", 0.004)
    for j in range(3):
        s.box((-2.2 + j * 0.32, 1.80, 0.314), (0.309, 0.407, 0.344), "ac8256", 0.008)
        s.box((-2.2 + j * 0.32, 1.80, 0.491), (0.062, 0.395, 0.012), "deb97e", 0.002)
        s.tag((-2.2 + j * 0.32, 1.595, 0.32), 0.186, 0.077, f"LOT   {j + 223}", u=X, v=Z)
    for x in (-2.12, -1.69):
        s.box((x, 1.801, 0.501), (0.024, 0.441, 0.006), TEAL)
        s.box((x, 1.582, 0.313), (0.024, 0.008, 0.379), TEAL)
    s.group("room")
    rng = random.Random(4)
    for _ in range(52):
        x, y = rng.uniform(-2.55, 1.03), rng.uniform(-1.82, 0.73)
        s.box(
            (x, y, 0.0007),
            (0.003, rng.uniform(0.012, 0.10), 0.0002),
            "505354",
            R=rot(Z, rng.random() * 3),
        )


def make(world):
    s = Scene()
    dock(s)
    tug(s)
    for i, name in enumerate(world.parcels):
        s.group(name)
        carton(s, i)
    return Camera(
        s, (-0.20, 0.12, 0.16), 3.25, (-0.75, -0.67, 1.4), (1.1, 1.4, 2.5), (0.31, 0.34, 0.43), gain=1.56
    )


def picture(world, width, height, view):
    if getattr(world, "camera", None) is None:
        world.camera = make(world)
    f = world.camera.scene.frame
    b = world.b
    for name, body in world.parcels.items():
        f[name] = body_pose(b, body)
    for link, name in enumerate(["tug", "lift", 1, 2], -1):
        f[name] = body_pose(b, world.robot, link)
    x, y, _ = f["tug"][:3, 3]
    if view == "overview":
        args = ((-1.21, -5.28, 4.47), (-0.18, 0.19, 0.09), 31.5)
    elif view == "detail":
        args = ((-1.26, -2.08, 1.21), (1.15, -0.21, 0.22), 31)
    elif view == "pickup":
        args = ((-2.54, -2.12, 1.21), (-1.53, -0.27, 0.21), 35)
    else:
        args = ((x + 0.213, y - 0.155, 0.67), (x + 0.578, y, 0.108), 78)
    return world.camera.render(*args, width, height)
