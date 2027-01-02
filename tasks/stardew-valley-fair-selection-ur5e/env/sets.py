"""A produce stall. Labels are drawn on the sample containers, in the 3D scene."""

import math
import random

from env.layout import PITCH
from env.mesh import rot
from env.props import basil, fastener, mount

BRASS = "b98843"
CREAM = "f5eaca"
GREEN = "204839"
OAK = (1.68, 1.35, 0.98)
WOOD = (1.39, 1.07, 0.77)
DARK = (0.82, 0.64, 0.49)
INK = "392618"
# Fill, lid, label, caption, price and upper label
STYLE = {
    "starfruit jelly": ("b95412", "ae6924", "ffc247", "Starfruit", "1550g", "JELLY"),
    "melon jelly": ("892538", "903443", "e98889", "Melon", "550g", "JELLY"),
    "pumpkin pickles": ("b76d1e", "53806b", "bfdbc1", "Pumpkin", "690g", "PICKLES"),
    "pumpkin": ("d55b0e", "eb8219", "f5c780", "Pumpkin", "320g", "VEG"),
    "milk": ("ede3cc", "447d9b", "c2e2e8", "Milk", "125g", "DAIRY"),
    "melon": ("9bb154", "677735", "e2edb2", "Melon", "250g", "FRUIT"),
}


def pumpkin(w, center, r, color, n=32):
    x, y, z = center
    w.ball(center, (r, r, 0.81 * r), color, n=max(n, 40), flutes=(9, 0.088), rough=0.55, tex=7)
    w.line([x, y, z + 0.76 * r], [x + 0.15 * r, y - 0.08 * r, z + 1.06 * r], r * 0.095, "5b612b")


def sample(w, key, idx):
    fill, lid, ink, name, price, kind = STYLE[key]
    if key in ("pumpkin", "melon"):
        # Short locally made sample bins with a top opening.
        w.box((0, 0, -0.011), (0.044, 0.044, 0.042), OAK, r=0.003, tex=2, scale=0.17)
        for z in (-0.0275, 0.007):
            w.box((0, 0, z), (0.0445, 0.0445, 0.003), BRASS, r=0.0006, metal=0.69, rough=0.35)
        if key == "pumpkin":
            pumpkin(w, (0, 0, 0.013), 0.018, fill)
        else:
            w.ball((0, 0, 0.0145), (0.018, 0.018, 0.017), fill, n=48, flutes=(10, 0.031), tex=7)
            w.line((0, 0, 0.030), (0.003, 0, 0.033), 0.0016, "64672c")
        w.panel((0.0224, 0, -0.008), 0.038, 0.023, name, price, paper=ink, color=INK)
        return
    w.box((0, 0, -0.004), (0.044, 0.044, 0.0558), fill, r=0.006, rough=0.195, tex=8)
    w.box(
        (0, 0, -0.0295),
        (0.042, 0.042, 0.004),
        "88663a" if key != "milk" else "d3d6cc",
        r=0.0018,
        rough=0.23,
        metal=0.24,
    )
    w.box((0, 0, -0.002), (0.0443, 0.0443, 0.029), CREAM, r=0.003, tex=4, scale=0.135)
    for z in (-0.016, 0.012):
        w.box((0, 0, z), (0.0446, 0.0446, 0.0011), lid, r=0.0004, rough=0.4)
    w.panel((0.02234, 0, -0.002), 0.039, 0.025, name, price, small=kind, color=INK, paper="fff0c9")
    w.panel(
        (0, -0.02234, -0.002),
        0.039,
        0.025,
        kind,
        price,
        small="ORCHARD CO.",
        color=INK,
        paper="fff0c9",
        R=rot(-math.pi / 2),
    )
    radius = 0.015 if key == "milk" else 0.0215
    w.cyl((0, 0, 0.0223), radius - 0.001, 0.009, fill, rim=0.002, rough=0.22)
    w.cyl((0, 0, 0.028), radius, 0.007, lid, n=60, rim=0.0009, flutes=(28, 0.018), rough=0.32, metal=0.46)
    w.cyl((0, 0, 0.0315), radius * 0.9, 0.0011, ink, n=40, rim=0.00035, rough=0.35)
    w.panel(
        (0, 0, 0.03215),
        radius * 1.52,
        radius * 0.89,
        kind,
        price,
        top=True,
        color=INK,
        paper=ink,
        serif=False,
    )


def bell(w, point):
    x, y, z = point
    w.local((x, y, 0))
    w.lathe(
        (0, 0, 0),
        [
            (0, 0),
            (0.034, 0),
            (0.038, 0.002),
            (0.038, 0.008),
            (0.034, 0.011),
            (0.031, 0.013),
            (0.030, 0.021),
            (0.029, 0.034),
            (0.026, 0.042),
            (0.020, 0.048),
            (0.015, 0.050),
            (0.008, 0.051),
            (0.002, 0.051),
        ],
        BRASS,
        n=64,
        rough=0.24,
        metal=0.88,
    )
    w.cyl((0, 0, 0.006), 0.039, 0.008, "222525", n=48, metal=0.46)
    w.cyl((0, 0, 0.012), 0.034, 0.002, "d2a657", n=56, metal=0.8)
    w.local(body=12)
    w.cyl((0, 0, -0.012), 0.005, 0.022, "bda883", metal=0.83)
    w.cyl((0, 0, 0), 0.019, 0.012, "e0b356", rim=0.003, metal=0.75, rough=0.24, n=48)
    w.local()


def garden(w):
    """Small still-life beyond the robot's working volume."""
    rng = random.Random(72)
    w.box((0.31, 0, -0.82), (18, 18, 0.04), (0.9, 0.83, 0.71), tex=2, scale=1.2)
    w.box((-0.71, 0, 0.23), (0.062, 4.8, 2.3), (0.63, 0.91, 0.76), tex=4, scale=0.96)
    w.box((0.49, 1.63, 0.37), (3.6, 0.083, 2.68), (1.1, 1.1, 0.92), tex=4, scale=1.75)
    for j in range(10):
        w.box(
            (-0.58 + j * 0.216, 1.567, -0.293),
            (0.211, 0.063, 0.989),
            (0.66, 0.95, 0.81),
            tex=2,
            scale=0.65,
        )
    w.box((0.37, 1.537, 0.19), (2.2, 0.14, 0.047), WOOD, tex=2)
    for j in range(4):
        w.box((-0.46 + 0.56 * j, 1.528, 0.765), (0.043, 0.105, 1.09), OAK, tex=2, scale=0.5)
        basil(w, (-0.254 + j * 0.42, 1.482, 0.214), rng.uniform(0.064, 0.112), j)
    for j in range(-14, 15):
        w.box(
            (-0.65, j * 0.107, 0.11), (0.029, 0.102, 1.85), (0.72, 1.13, 0.98), tex=2, scale=0.62, r=0.003
        )
    for side in [-1, 1]:
        w.box((-0.13, 0.72 * side, 0.27), (0.071, 0.074, 2.02), WOOD, tex=2, scale=0.65, r=0.005)
        w.box((-0.365, 0.87 * side, -0.23), (0.70, 0.39, 1.01), (0.91, 0.70, 0.46), tex=2, scale=0.53)
        for level in range(2):
            w.box((-0.39, 0.87 * side, 0.27 + 0.201 * level), (0.65, 0.53, 0.03), OAK, tex=2, scale=0.63)
            for col in range(7):
                p = [-0.24 - 0.162 * (col % 3), side * (0.68 + 0.116 * (col // 3)), 0.349 + 0.20 * level]
                pumpkin(
                    w,
                    p,
                    0.059 + rng.uniform(-0.008, 0.009),
                    rng.choice(["bd531c", "e78e20", "65883d", "edc775"]),
                    n=24,
                )
    for z in (-0.12, 0.153, 0.42, 0.69, 0.96):
        w.box((-0.505, 0, z), (0.287, 1.42, 0.032), OAK, tex=2, scale=0.48, r=0.002)
        w.box((-0.362, 0, z), (0.016, 1.42, 0.041), DARK, tex=2, r=0.002)
    for j in range(12):
        y = -0.57 + j * 0.105
        pumpkin(
            w,
            [-0.465 + rng.random() * 0.04, y, 0.246],
            rng.uniform(0.047, 0.064),
            rng.choice(["e48918", "9f4724", "618147", "efad35"]),
            n=24,
        )
    for j in range(18):
        y = -0.6 + j * 0.070
        w.local([-0.422 + rng.uniform(-0.012, 0.012), y, 0.473], rng.uniform(-0.17, 0.17))
        sample(w, rng.choice(list(STYLE)[:3]), j)
    w.local()
    w.box((-0.295, -0.142, 0.622), (0.030, 0.740, 0.227), DARK, tex=2)
    w.panel(
        (-0.279, -0.142, 0.622),
        0.724,
        0.212,
        "Harvest Fair",
        "FARM    •    ORCHARD    •    DAIRY",
        paper=GREEN,
        color=CREAM,
    )
    for i in range(-8, 9):
        y = i * 0.100
        z = 0.86 + 0.18 * y * y
        w.line([-0.175, y, z], [-0.175, y + 0.1, 0.86 + 0.18 * (y + 0.1) ** 2], 0.0024, "7e5631")
        w.add(
            [[-0.175, y + 0.007, z], [-0.175, y + 0.091, z], [-0.19, y + 0.047, z - 0.11]],
            [1.0, 0, 0],
            [0, 1, 2],
            ["b74e2b", "e7ac41", "f6e6c3", "337064"][i % 4],
        )
    # A short wooden box of produce near the rear of the tabletop.
    w.local((0.029, -0.355, 0), 0.08)
    w.box((0, 0, 0.008), (0.22, 0.34, 0.016), WOOD, tex=2)
    for side in [-1, 1]:
        for z in (0.027, 0.067):
            w.box((0, side * 0.166, z), (0.215, 0.011, 0.034), OAK, tex=2, scale=0.31)
            w.box((side * 0.107, 0, z), (0.011, 0.34, 0.034), OAK, tex=2, scale=0.31)
        for other in [-1, 1]:
            w.box((side * 0.092, other * 0.153, 0.047), (0.021, 0.021, 0.094), WOOD, tex=2)
    for r in range(2):
        for c in range(3):
            pumpkin(
                w,
                [-0.047 + r * 0.097, -0.105 + 0.105 * c, 0.054],
                0.044 + rng.uniform(-0.003, 0.004),
                rng.choice(["bf5321", "cc7616", "a5a03f"]),
                n=32,
            )
    pumpkin(w, (0, 0.034, 0.108), 0.059, "e78b14")
    w.local()


def decorate(w, setup):
    garden(w)
    basil(w, (0.020, 0.318, 0), 0.066, 173)
    basil(w, (-0.017, 0.489, 0), 0.042, 43, "839478")
    mount(w)
    w.box((0.35, 0, -0.023), (1.18, 1.20, 0.046), OAK, tex=2, scale=1.10, r=0.006)
    for i in range(10):
        w.box(
            (0.35, -0.54 + i * 0.12, -0.0037),
            (1.178, 0.1195, 0.0082),
            (1.04, 1.03, 1.02),
            tex=1,
            scale=1.13,
            r=0.001,
        )
    for y in (-0.571, 0.571):
        for x in (-0.199, 0.891):
            fastener(w, [x, y, 0.001])
    for x in (-0.175, 0.87):
        for y in (-0.53, 0.53):
            w.box((x, y, -0.41), (0.089, 0.089, 0.79), WOOD, tex=2)
    w.box((0.35, 0, -0.125), (1.14, 1.14, 0.16), WOOD, tex=2, scale=0.78)
    w.local((0.435, 0.461, 0.002))
    w.box((0, 0, 0), (0.98, 0.152, 0.003), (1.26, 0.59, 0.38), tex=3, scale=0.285, r=0.001)
    for y in [-0.062, -0.055, 0.055, 0.062]:
        w.box((0, y, 0.0016), (0.975, 0.003, 0.0005), "eedab3", r=0.0001)
    w.local()
    src = setup["sources"]
    sx, sy = [0.5 * (v + u) for v, u in zip(src[0][:2], src[-1][:2])]
    w.box((sx, sy, 0.006), (0.32, 0.394, 0.012), (0.84, 0.64, 0.51), tex=2, scale=0.82, r=0.0038)
    for i, (x, y, z) in enumerate(src):
        w.cyl((x, y, z + 0.0002), 0.034, 0.00045, "ae8b5a", tex=8, rim=0.00012, n=32)
        w.cyl((x, y, z + 0.00045), 0.031, 0.0003, "e0b980", tex=8, rim=0.0001, n=32)
        w.local(body=13 + i)
        sample(w, setup["stock"][i], i)
        w.local()
    x, y, z = setup["trays"][0]
    w.box((x, y, z / 2), (0.302, 0.302, z), DARK, tex=2, scale=0.31, r=0.003)
    for i, (a, b, c) in enumerate(setup["cells"]):
        w.box(
            (a, b, c - 0.0005), (0.090, 0.090, 0.0012), (0.32, 0.53, 0.31), tex=3, scale=0.142, r=0.0005
        )
        w.panel(
            (a, b, c + 0.0003),
            0.042,
            0.025,
            str(i + 1),
            top=True,
            paper="264533",
            color="c6b38a",
            serif=True,
        )
    for j in range(4):
        offset = PITCH * (j - 1.5)
        w.box((x + offset, y, z + 0.004), (0.0056, 0.294, 0.008), OAK, tex=2, scale=0.23, r=0.001)
        w.box((x, y + offset, z + 0.004), (0.294, 0.0056, 0.008), OAK, tex=2, scale=0.23, r=0.001)
    for a in (-1, 1):
        for b in (-1, 1):
            w.cyl((x + a * 0.144, y + b * 0.144, z + 0.008), 0.0032, 0.0013, BRASS, metal=0.8, n=16)
    bell(w, setup["buttons"][0])
    # A folded order slip and stub pencil sit clear of the display.
    w.local((0.415, 0.465, 0.004), -0.084)
    for j in range(4):
        w.box((0, 0.0007 * j, 0.00065 * j), (0.183, 0.103, 0.00055), "d8c79c", r=0.0002, R=rot(0.005 * j))
    w.panel(
        (-0.056, 0, 0.0024), 0.092, 0.041, "ENTRY", "---  09  ---", top=True, color=GREEN, paper="f6e6be"
    )
    for j in range(8):
        w.box((-0.029 + 0.014 * j, 0.006, 0.0025), (0.0006, 0.077, 0.00025), "998467", r=0)
        w.box((-0.032 + 0.014 * j, -0.038, 0.0024), (0.006, 0.005, 0.0004), GREEN, r=0)
    w.line((-0.057, 0.053, 0.008), (0.078, -0.016, 0.008), 0.0042, "be732d", n=6)
    w.line((-0.068, 0.059, 0.008), (-0.057, 0.053, 0.008), 0.0024, "ccb583", n=6)
    w.local()
    w.box((0.674, 0.184, 0.004), (0.087, 0.272, 0.008), DARK, tex=2)
    w.panel(
        (0.674, 0.184, 0.0083),
        0.258,
        0.078,
        "Grange Display",
        "FIRST PLACE    /    90 PTS",
        color=CREAM,
        paper=GREEN,
        top=True,
    )
    w.box((0.674, -0.213, 0.004), (0.087, 0.272, 0.008), DARK, tex=2)
    w.panel(
        (0.674, -0.213, 0.0083),
        0.258,
        0.078,
        "Market Selection",
        "12 SAMPLES    /    PICK 9",
        color=CREAM,
        paper=GREEN,
        top=True,
    )
    w.panel((0.219, 0.206, 0.001), 0.085, 0.039, "Judge", "RING ONCE", color=INK, paper=CREAM, top=True)
    w.local()
