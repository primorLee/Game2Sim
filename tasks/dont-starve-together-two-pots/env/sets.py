"""Original counter in a tiled teaching kitchen with two independent heated wells."""

import math
import random

from env.layout import PITCH
from env.mesh import rot
from env.props import basil, mount

CREAM = "efe4cc"
BLACK = "21292d"
STEEL = "b8bfbc"
TEAL = "28564d"
RED = "9e4126"
BRONZE = "bd7241"
OAK = (1.32, 1.03, 0.71)
NUT = (0.93, 0.66, 0.41)
TABLE = (1.08, 1.09, 1.06)
COLORS = {"monster": "602342", "berries": "233750", "morsel": "d36d52"}


def ingredients(w, key, idx):
    """The ceramic portion cup is the rigid body. The ingredients are fixed to it."""
    tint = COLORS[key]
    w.box((0, 0, -0.003), (0.044, 0.044, 0.038), CREAM, r=0.004, rough=0.26)
    w.box((0, 0, 0.0115), (0.0443, 0.0443, 0.006), tint, r=0.0021, rough=0.31)
    w.box((0, 0, 0.015), (0.043, 0.043, 0.002), CREAM, r=0.001, rough=0.3)
    w.box((0, 0, 0.0161), (0.037, 0.037, 0.0006), tint, r=0.0002)
    for sign in (-1, 1):
        w.panel(
            (sign * 0.02218, 0, -0.0055),
            0.039,
            0.020,
            key.upper(),
            "ONE PORTION",
            paper="f9f2de",
            color=tint,
            R=rot(math.pi) if sign < 0 else None,
            serif=False,
        )
    rng = random.Random(idx + 805)
    raw_start = len(w.points)
    if key == "berries":
        for i in range(4):
            for j in range(4):
                x, y = (i - 1.5) * 0.0085, (j - 1.5) * 0.0085
                z = 0.018 + rng.uniform(-0.0009, 0.0009)
                c = rng.choice(["252446", "3c466a", "3b355c", "2c3351", "383856"])
                w.ball((x, y, z), (0.0046, 0.0044, 0.0042), c, rough=0.37, tex=7, n=12)
                w.cyl((x, y, z + 0.0041), 0.0011, 0.0003, "161525", n=6)
        w.ball((-0.007, 0.004, 0.0226), (0.0072, 0.0023, 0.0007), "568639", n=10, R=rot(0.57))
        w.ball((0.002, 0.006, 0.0226), (0.0054, 0.0031, 0.0008), "7d9634", n=10, R=rot(-0.4))
    else:
        for i in range(3):
            x = (i - 1) * 0.011
            col = rng.choice(
                ["692b44", "703956", "652741"] if key == "monster" else ["d97162", "ce5042", "cc5d56"]
            )
            w.box(
                (x, 0, 0.018),
                (0.0118, 0.034, 0.0078),
                col,
                r=0.003,
                rough=0.32,
                tex=7,
                R=rot(rng.uniform(-0.083, 0.083)),
            )
            for j in range(3):
                y = (j - 1) * 0.009
                w.ball(
                    (x - 0.001, y, 0.0217),
                    (0.0039, 0.00065, 0.00035),
                    "ac7ba2" if key == "monster" else "f4c8aa",
                    n=8,
                    R=rot(0.6),
                )

    # Only the food in the fixed cup changes, on a completed recipe event.
    for part in w.points[raw_start:]:
        part[:, 15] = 9
    for i in (-1, 1):
        for j in (-1, 1):
            x, y = i * 0.0085, j * 0.0085
            w.ball(
                (x, y, 0.0183),
                (0.009, 0.009, 0.0068),
                rng.choice(["7b331f", "833e22", "8c4524"]),
                n=16,
                flutes=(5, 0.045),
                rough=0.43,
                tex=7,
                state=10,
            )
            w.ball(
                (x + 0.002, y, 0.0245), (0.0025, 0.0009, 0.0006), "75a11e", n=8, R=rot(i * 0.8), state=10
            )
    for j in range(3):
        w.box(
            (0, 0, 0.0172 + j * 0.002),
            (0.036, 0.035, 0.0021),
            ["5d221b", "cf742b", "ecae50"][j],
            r=0.001,
            tex=7,
            state=11,
        )
    for j in range(14):
        x, y = rng.uniform(-0.014, 0.014), rng.uniform(-0.014, 0.014)
        w.ball(
            (x, y, 0.022),
            (0.0036, 0.0028, 0.0006),
            rng.choice(["bb5622", "882919", "e98a36"]),
            n=10,
            state=11,
        )
    w.box((0, 0, 0.018), (0.036, 0.036, 0.005), "8a1944", r=0.002, rough=0.15, state=12)


def appliance(w, setup, p):
    x, y, z = setup["trays"][p]
    w.local((x, y, 0))
    body = TEAL if p == 0 else RED
    for a in (-0.08, 0.08):
        for b in (-0.073, 0.073):
            w.cyl((a, b, 0.006), 0.011, 0.012, BLACK, rough=0.72)
    w.box((0, 0, 0.039), (0.202, 0.202, 0.065), body, r=0.013, rough=0.26, metal=0.22)
    w.box((0, 0, 0.012), (0.197, 0.198, 0.008), BLACK, r=0.003, rough=0.38)
    w.box((0, 0, 0.070), (0.204, 0.203, 0.013), BRONZE, r=0.006, metal=0.78, rough=0.31)
    w.box((0, 0, 0.076), (0.197, 0.197, 0.008), STEEL, r=0.0031, metal=0.86, rough=0.32)
    for j in range(3):
        offset = PITCH * (j - 1)
        for dx, dy, sx, sy in [(offset, 0, 0.0056, 0.194), (0, offset, 0.194, 0.0056)]:
            w.box((dx, dy, z + 0.004), (sx, sy, 0.008), STEEL, r=0.0015, metal=0.84, rough=0.26)
    for a in [-0.047, 0.047]:
        for b in [-0.047, 0.047]:
            w.box((a, b, z - 0.00025), (0.087, 0.087, 0.0009), "313f43", r=0.0004, rough=0.44, metal=0.74)
            for i in range(-4, 5):
                w.box(
                    (a + i * 0.008, b, z + 0.00028), (0.0009, 0.078, 0.00022), "90979a", r=0, metal=0.65
                )
            w.box((a, b, z + 0.00045), (0.055, 0.055, 0.0006), BLACK, r=0.0002, rough=0.6)
    for k in range(9):
        w.box((0.1008, -0.078 + 0.011 * k, 0.035), (0.001, 0.004, 0.022), "19262c", r=0.0004)
    w.panel(
        (0.10119, 0.045, 0.039),
        0.084,
        0.032,
        "Crock " + str(p + 1),
        "SERIES  04",
        paper=BLACK,
        color="f4d29d",
        serif=False,
    )
    w.box((0, 0.135, 0.021), (0.202, 0.072, 0.042), "1b2428", r=0.005, rough=0.29)
    w.box((0, 0.135, 0.041), (0.198, 0.070, 0.003), STEEL, r=0.001, rough=0.3, metal=0.72)
    w.local()
    x, y, h = setup["buttons"][p]
    w.local((x, y, 0))
    # Raised switch housing gives the palm clearance over a full batch.
    w.cyl((0, 0, 0.063), 0.037, 0.044, BLACK, rim=0.003, rough=0.39)
    w.cyl((0, 0, 0.067), 0.0369, 0.027, STEEL, metal=0.7, rough=0.32)
    w.cyl((0, 0, h - 0.028), 0.037, 0.006, BLACK, rough=0.39)
    w.cyl((0, 0, h - 0.023), 0.028, 0.006, STEEL, metal=0.8, rough=0.25)
    w.cyl((0, 0, h - 0.020), 0.020, 0.002, "242a29", rough=0.52)
    w.local(body=12 + p)
    w.cyl((0, 0, -0.008), 0.015, 0.016, BLACK)
    w.cyl((0, 0, 0), 0.019, 0.012, "e6a63c", rim=0.002, n=48, metal=0.28, rough=0.31)
    w.panel((0, 0, 0.00622), 0.029, 0.015, "START", top=True, serif=False, paper="ecac3d", color="332719")
    w.local((x, y, 0))
    w.box((0.067, -0.012, 0.044), (0.056, 0.042, 0.003), BLACK, r=0.001)
    w.panel(
        (0.067, -0.012, 0.0459),
        0.038,
        0.047,
        str(p + 1),
        top=True,
        paper="253536",
        color="f2e3c1",
        serif=False,
    )
    for offset, color, signal in [
        (-0.077, "fd832a", 1 + p),
        (-0.062, "48ed84", 3 + p),
        (-0.062, "e6462b", 5 + p),
        (-0.062, "db4e32", 7 + p),
    ]:
        w.cyl((offset, -0.013, 0.043), 0.005, 0.002, "262c30", n=20)
        w.ball((offset, -0.013, 0.044), (0.004, 0.004, 0.0023), color, n=12, tex=6, state=signal)
    w.local()


def kitchen(w):
    rng = random.Random(206)
    w.box((0.3, 0, -0.82), (15, 15, 0.05), (0.63, 0.74, 0.75), tex=4, scale=0.72)
    w.box((-0.55, 0, 0.2), (0.05, 5.0, 2.6), (0.75, 0.79, 0.78), tex=4, scale=1.9)
    for j in range(11):
        for k in range(-10, 11):
            v = rng.uniform(1.09, 1.25)
            w.box(
                (-0.51, k * 0.205 + 0.1025 * (j % 2), 0.051 + j * 0.101),
                (0.018, 0.201, 0.098),
                (v * 1.01, v * 1.055, v * 1.065),
                tex=4,
                scale=0.71,
                r=0.003,
                rough=0.26,
            )
    w.box((-0.318, 0, -0.036), (0.405, 3.2, 0.054), NUT, tex=2, scale=0.55)
    w.box((-0.335, 0, -0.401), (0.396, 3.16, 0.703), TEAL, rough=0.4)
    w.box((0.495, 1.51, 0.18), (2.35, 0.09, 2.31), TABLE, tex=4, scale=1.5)
    for j in range(7):
        y = -1.32 + j * 0.44
        w.box((-0.13, y, -0.4), (0.04, 0.432, 0.656), "305653", r=0.005)
        w.line((-0.098, y - 0.1, -0.123), (-0.098, y + 0.1, -0.123), 0.009, STEEL, metal=0.8)
        for side in (-1, 1):
            w.line(
                (-0.13, y + side * 0.091, -0.123),
                (-0.098, y + side * 0.091, -0.123),
                0.007,
                STEEL,
                metal=0.8,
            )
            w.line(
                (-0.158, y - 0.16, 0.785 + 0.05 * side),
                (-0.122, y - 0.16, 0.785 + 0.05 * side),
                0.005,
                BRONZE,
                metal=0.78,
            )
        w.box((-0.33, y, 0.932), (0.338, 0.434, 0.587), TEAL, r=0.007)
        w.box((-0.155, y, 0.93), (0.022, 0.414, 0.559), "396350", r=0.004)
        w.box((-0.141, y, 0.923), (0.008, 0.35, 0.494), "34534b", r=0.003)
        w.line((-0.122, y - 0.16, 0.72), (-0.122, y - 0.16, 0.85), 0.008, BRONZE, metal=0.8)
    w.box((-0.327, 0, 0.574), (0.316, 3.15, 0.031), OAK, tex=2, scale=0.64)
    w.box((-0.212, 0, 0.554), (0.018, 3.1, 0.009), "ffe4be", tex=6, r=0.002)
    w.line((-0.42, -1.1, 0.462), (-0.42, 1.1, 0.462), 0.009, "956344", metal=0.86)
    for j in range(12):
        y = (j - 5.5) * 0.159
        if j % 4 == 3:
            basil(w, (-0.32, y, -0.008), 0.075, 451 + j, "b16333")
        else:
            r = rng.uniform(0.042, 0.058)
            h = rng.uniform(0.14, 0.232)
            w.cyl(
                (-0.35, y, h / 2 - 0.009),
                r,
                h,
                rng.choice(["ecdcbc", "c5c3af", "eee3c8"]),
                n=32,
                rim=0.007,
            )
            w.cyl((-0.35, y, h - 0.009), r * 1.015, 0.015, BRONZE, metal=0.64, rough=0.36, n=36)
            w.panel(
                (-0.349 + r, y, 0.069),
                0.067,
                0.034,
                ["FLOUR", "SALT", "GRAIN", "RICE"][j % 4],
                color=BLACK,
                paper=CREAM,
                serif=False,
            )
    for j in range(6):
        y = -0.915 + j * 0.318
        w.line((-0.414, y, 0.49), (-0.406, y, 0.364), 0.004, STEEL, metal=0.7)
        w.line((-0.406, y, 0.364), (-0.388, y, 0.345), 0.005, STEEL, metal=0.78)
        w.line((-0.45, y, 0.462), (-0.39, y, 0.462), 0.006, BRONZE, metal=0.83)
        w.cyl(
            (-0.391, y, 0.305),
            0.086,
            0.052,
            BRONZE if j % 2 else "383d42",
            rim=0.016,
            n=40,
            rough=0.32,
            metal=0.68,
            R=rot(math.pi / 2, 1),
        )
        w.cyl(
            (-0.361, y, 0.305), 0.06, 0.009, "a9aca8", metal=0.76, rough=0.28, n=32, R=rot(math.pi / 2, 1)
        )
    for z in (-0.09, 0.24, 0.57):
        w.box((0.55, 1.307, z), (1.72, 0.35, 0.037), OAK, tex=2, scale=0.71)
        for j in range(9):
            x = -0.14 + j * 0.173
            for k in range(rng.randint(1, 6)):
                w.cyl((x, 1.29, z + 0.032 + k * 0.014), 0.074, 0.019, "e6eadf", rim=0.007, rough=0.25)
    w.box((0.55, 1.315, -0.423), (1.74, 0.333, 0.656), TEAL, rough=0.56)
    w.local()


def decorate(w, setup):
    kitchen(w)
    mount(w)
    w.box((0.35, 0, -0.023), (1.18, 1.20, 0.046), TABLE, tex=4, scale=0.80, r=0.004)
    w.box((0.35, 0, -0.044), (1.185, 1.205, 0.015), STEEL, r=0.003, metal=0.68, rough=0.32)
    w.box((0.35, 0, -0.423), (1.07, 1.115, 0.745), "31483f", r=0.007)
    for x in (0.12, 0.51, 0.81):
        w.box((x, -0.56, -0.38), (0.288, 0.031, 0.615), "38514b", r=0.003)
        w.line((x - 0.105, -0.596, -0.138), (x + 0.105, -0.596, -0.138), 0.007, STEEL, metal=0.8)
    basil(w, (0.015, 0.325, 0), 0.073, 44, "b1673e")
    # Stack of linen and plates. Cosmetic, outside the picking lanes.
    w.box((0.015, -0.314, 0.009), (0.242, 0.36, 0.019), (0.57, 0.75, 0.83), tex=3, r=0.006, scale=0.23)
    for j in range(6):
        z = 0.022 + j * 0.011
        w.lathe(
            (0.02, -0.324, z),
            [
                (0, 0),
                (0.052, 0),
                (0.099, 0.018),
                (0.101, 0.022),
                (0.098, 0.024),
                (0.052, 0.008),
                (0, 0.008),
            ],
            "edf1e7",
            n=48,
            rough=0.23,
        )
        w.lathe((0.02, -0.324, z + 0.0193), [(0.0999, 0), (0.1008, 0.0008), (0.1003, 0.002)], TEAL, n=48)
    w.local((0.414, 0.464, 0.003))
    w.box((0, 0, 0), (0.819, 0.162, 0.006), (0.40, 0.58, 0.68), tex=3, scale=0.317, r=0.002)
    for j in range(-1, 2):
        w.box((0, 0.061 + j * 0.005, 0.0032), (0.814, 0.002, 0.0004), "ded8c6", r=0.0001)
    for i in range(2):
        x = setup["trays"][i][0] - 0.414
        w.box((x, -0.007, 0.005), (0.173, 0.117, 0.005), "201e18", r=0.002)
        w.panel(
            (x, -0.007, 0.0077),
            0.107,
            0.154,
            "0" + str(i + 1),
            "MEATBALLS",
            top=True,
            small="CROCK POT",
            color=TEAL,
            paper="ede3c8",
            serif=False,
        )
    w.local()
    src = setup["sources"]
    x, y = [0.5 * (a + b) for a, b in zip(src[0][:2], src[-1][:2])]
    w.box((x, y, 0.0075), (0.26, 0.394, 0.015), (1.21, 1.19, 1.08), tex=1, scale=0.427, r=0.004)
    for k in (-1, 1):
        w.box((x + 0.117 * k, y, 0.0148), (0.003, 0.373, 0.0006), "5c4026", r=0.0002)
    for i, (a, b, c) in enumerate(src):
        w.cyl((a, b, c + 0.0002), 0.036, 0.0005, "483427", n=32)
        w.cyl((a, b, c + 0.0004), 0.032, 0.0005, "bd926b", n=32)
        w.local(body=14 + i)
        ingredients(w, setup["stock"][i], i)
        w.local()
    for p in range(2):
        appliance(w, setup, p)
    # Two actual result readouts, driven by the observed recipe and cook timers.
    w.box((0.757, 0.144, 0.015), (0.116, 0.347, 0.03), BLACK, r=0.009, rough=0.3)
    for side in (0, 1):
        y = 0.057 + side * 0.174
        w.box((0.757, y, 0.030), (0.099, 0.162, 0.004), "a1aaa5", r=0.002, rough=0.33, metal=0.77)
        w.box((0.757, y, 0.032), (0.094, 0.157, 0.002), "122e2e", r=0.0008)
        label = f"POT  {side + 1}"
        w.panel(
            (0.757, y, 0.0332),
            0.15,
            0.083,
            label,
            "STANDBY",
            top=True,
            color="b4d0bd",
            paper="152c2a",
            serif=False,
        )
        for state, title, caption, ink in [
            (1, label, "HEATING", "ffbd70"),
            (3, "Meatballs", "+ 62.5", "c2ffb2"),
            (5, "Lasagna", "+ 37.5", "ffd689"),
            (7, "Jam", "+ 37.5", "e3b1ad"),
        ]:
            w.panel(
                (0.757, y, 0.0335),
                0.15,
                0.083,
                title,
                caption,
                top=True,
                color=ink,
                paper="122b29",
                serif=False,
                state=state + side,
            )
    w.box((0.755, -0.229, 0.004), (0.116, 0.327, 0.008), TEAL, r=0.004)
    w.panel(
        (0.755, -0.229, 0.0083),
        0.318,
        0.108,
        "Two-pot service",
        "4 PORTIONS   /   BATCH",
        top=True,
        color=CREAM,
        paper=TEAL,
        serif=True,
    )
    w.local()
