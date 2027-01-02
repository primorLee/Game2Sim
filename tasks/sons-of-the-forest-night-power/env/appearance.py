"""Original field workshop, lamps and cabling. Both cameras share this scene."""

import math
import random

from env.arm import vec
from env.art import Art
from env.layout import DOCKS, PARTS, SOCKETS, SWITCH


def hardware(a, bus):
    for i, (x, y) in enumerate(DOCKS + SOCKETS):
        a.hide(f"pad{i}")
        for k in (-1, 1):
            a.hide(f"x{i}_{k}")
            a.hide(f"y{i}_{k}")
        if i < 2:
            a.block((x, y, 0.0004), (0.042, 0.042, 0.0003), "rubber")
            for sign in (-1, 1):
                a.block((x + sign * 0.041, y, 0.005), (0.002, 0.043, 0.005), "metal")
                a.block((x, y + sign * 0.041, 0.005), (0.039, 0.002, 0.005), "rubber")
                a.block((x + sign * 0.022, y, 0.001), (0.006, 0.021, 0.0006), "brass")
                for j in (-1, 1):
                    a.cyl(
                        (x + sign * 0.033, y + j * 0.034, 0.0013),
                        0.0025,
                        0.0007,
                        "metal",
                    )
        else:
            a.block((x, y, 0.0004), (0.028, 0.028, 0.0003), "brass")
            for sign in (-1, 1):
                a.block((x + sign * 0.030, y, 0.005), (0.002, 0.032, 0.005), "metal")
                a.block((x, y + sign * 0.030, 0.005), (0.029, 0.002, 0.005), "metal")
            a.cyl((x, y, 0.0012), 0.017, 0.0006, "rubber")
            a.cyl((x, y, 0.002), 0.009, 0.0006, "brass")
            for sign in (-1, 1):
                a.cyl(
                    (x + sign * 0.023, y - sign * 0.023, 0.0017),
                    0.0028,
                    0.001,
                    "rubber",
                )
            a.line((x + 0.032, y, 0.003), (0.544, y, 0.003), 0.003, "rubber")
    for i, name in enumerate(PARTS):
        b = a.w.find(f'.//body[@name="{name}"]')
        a.hide(name + "_base")
        a.hide(name + "_grip")
        if i == 0:
            a.block((0, 0, 0.012), (0.032, 0.032, 0.012), "rubber", b)
            a.block((0, 0, 0.021), (0.033, 0.033, 0.003), "metal", b)
            a.block((0, 0, 0.045), (0.017, 0.018, 0.021), "244744", b)
            for sign in (-1, 1):
                a.block((0, 0, 0.009), (0.0324, 0.0324, 0.002), "bc7839", b)
                a.cyl(
                    (sign * 0.025, 0, 0.025),
                    0.0045,
                    0.004,
                    "bf381d" if sign > 0 else "metal",
                    b,
                )
                a.block((sign * 0.017, 0, 0.046), (0.0004, 0.014, 0.012), "rubber", b)
                for j in range(-2, 3):
                    a.block(
                        (sign * 0.0176, 0, 0.046 + 0.004 * j),
                        (0.00025, 0.012, 0.00055),
                        "405553",
                        b,
                    )
            a.block((0, 0, 0.066), (0.015, 0.015, 0.0004), "rubber", b)
            for j in range(4):
                a.block(
                    (0, (j - 1.5) * 0.006, 0.0666), (0.006, 0.0017, 0.0004), "8fd395", b
                )
        else:
            a.cyl((0, 0, 0.006), 0.021, 0.006, "rubber", b)
            a.cyl((0, 0, 0.015), 0.019, 0.004, "brass", b)
            a.cyl((0, 0, 0.011), 0.021, 0.009, "metal", b)
            for j in range(2):
                a.cyl((0, 0, 0.018 + j * 0.003), 0.020, 0.0008, "metal", b)
            a.cyl((0, 0, 0.033), 0.017, 0.011, "porcelain", b)
            for j in range(4):
                a.cyl((0, 0, 0.026 + j * 0.0033), 0.0174, 0.0007, "536064", b)
            a.oval((0, 0, 0.052), (0.0173, 0.0173, 0.016), "opal", b, name=f"globe{i}")
    x, y = SWITCH
    a.hide("switchcap")
    a.block((x, y, 0.009), (0.046, 0.046, 0.009), "rubber")
    a.block((x, y, 0.018), (0.043, 0.043, 0.001), "metal")
    for u in (-1, 1):
        for v in (-1, 1):
            a.cyl((x + u * 0.036, y + v * 0.036, 0.020), 0.003, 0.0014, "brass")
    b = a.w.find('.//body[@name="button"]')
    a.block((0, 0, 0), (0.035, 0.035, 0.01), "3d4540", b)
    a.block((0, 0, 0.0063), (0.03, 0.03, 0.004), "b44921", b)
    a.line((-0.011, 0, 0.0105), (0.001, 0, 0.0105), 0.0012, "porcelain", b)
    a.ring((0.009, 0, 0.0104), 0.005, 0.0009, "porcelain", b, n=12)
    a.cable(
        [(x + 0.045, y, 0.008), (0.544, y, 0.005), (0.544, 0.249, 0.005)],
        0.004,
        "rubber",
    )
    a.cable([(0.536, -0.316, 0.004), (0.536, 0.251, 0.004)], 0.002, "ac4425")
    for y0 in [-0.27, -0.16, -0.055, 0.055, 0.16, 0.247]:
        a.block((0.54, y0, 0.008), (0.011, 0.004, 0.0015), "metal")
    a.block((0.205, 0.24, 0.005), (0.023, 0.019, 0.005), "rubber")
    for dy in (-0.009, 0.009):
        a.cyl((0.205, 0.24 + dy, 0.0105), 0.006, 0.0017, "brass")
        a.cyl((0.205, 0.24 + dy, 0.0125), 0.004, 0.0007, "1a1a1a")
    for i, (x, y) in enumerate(DOCKS):
        # The same bus index feeds the rule engine and determines the visible lead.
        if i == bus:
            a.cable(
                [
                    (x, y - 0.041, 0.006),
                    (x, 0.286, 0.006),
                    (x + 0.012, 0.273, 0.007),
                    (0.524, 0.273, 0.007),
                    (0.544, 0.256, 0.005),
                    (0.544, 0.243, 0.005),
                ],
                0.0045,
                "c93917",
            )
        else:
            a.cable(
                [
                    (x, y - 0.041, 0.006),
                    (x, 0.299, 0.006),
                    (x - 0.02, 0.291, 0.008),
                    (0.32 if i else 0.248, 0.288, 0.014),
                    (0.226, 0.286, 0.009),
                    (0.205, 0.255, 0.006),
                ],
                0.0032,
                "d8ae5a",
            )
        a.cable(
            [
                (x, 0.391, 0.004),
                (x, 0.433, 0.004),
                (x - 0.02, 0.466, 0.016),
                (x, 0.493, 0.045),
            ],
            0.004,
            "rubber",
        )
        a.cable(
            [
                (x + 0.012, 0.391, 0.004),
                (x + 0.013, 0.430, 0.004),
                (x - 0.009, 0.468, 0.019),
                (x + 0.01, 0.493, 0.045),
            ],
            0.0027,
            "a8381e",
        )
        solar(a, x)


def solar(a, x):
    mount = a.w.find(f'.//body[@name="array{int(x == DOCKS[1][0])}"]')

    def pv(dx, dy, z, size, c):
        a.block((dx, dy, z), size, c, mount)

    pv(0, 0, 0, (0.098, 0.142, 0.006), "metal")
    pv(0, 0, 0.006, (0.093, 0.136, 0.001), "cad7de")
    for i in range(4):
        for j in range(6):
            u = (i - 1.5) * 0.046
            v = (j - 2.5) * 0.045
            pv(
                u,
                v,
                0.0075,
                (0.0225, 0.022, 0.0006),
                "173251" if (i + j) % 3 else "203d60",
            )
            pv(u + 0.001, v, 0.0083, (0.0004, 0.022, 0.00025), "83969e")
    for i in (-1, 1):
        a.line(
            (x + i * 0.077, 0.47, -0.012), (x + i * 0.077, 0.601, 0.119), 0.006, "metal"
        )
        a.line(
            (x + i * 0.077, 0.475, -0.025),
            (x + i * 0.077, 0.694, 0.078),
            0.006,
            "metal",
        )


def camp(a):
    r = random.Random(902)
    a.hide("bench")
    for i in range(8):
        x = -0.163 + i * 0.119
        a.block((x, 0, -0.019), (0.0589, 0.485, 0.019), "rough_wood")
        for y in (-0.46, 0.46):
            a.cyl((x, y, 0.0004), 0.004, 0.0005, "metal")
    for y in (-0.42, 0.42):
        a.block((0.242, y, -0.073), (0.466, 0.039, 0.035), "weathered_planks")
        for x in (-0.124, 0.633):
            a.block((x, y, -0.435), (0.037, 0.036, 0.357), "weathered_planks")
    a.block((0, 0, -0.002), (0.106, 0.117, 0.003), "rubber")
    for x in (-0.087, 0.087):
        for y in (-0.096, 0.096):
            a.cyl((x, y, 0.002), 0.007, 0.004, "metal")
    # Split rails, log stack, canvas fly, rope, pegs and a folding camp stool.
    for y in (-0.92, 1.18):
        for j in range(4):
            a.line(
                (-1.8, y, -0.69 + 0.136 * j),
                (0.18, y, -0.69 + 0.136 * j),
                0.073,
                "rough_wood",
            )
            a.cyl((-0.72, y, 0.06), 0.055, 0.88, "684b37")
    for j in range(12):
        v = j % 4
        z = -0.74 + 0.10 * (j // 4)
        a.line(
            (-0.85, -0.78 + v * 0.114, z),
            (-0.26 + r.uniform(-0.06, 0.06), -0.78 + v * 0.114, z),
            0.053,
            "weathered_planks",
        )
    for i in range(3):
        x = -1.25 + i * 0.5
        a.line((x, -1.13, -0.77), (x, -1.13, 0.77), 0.047, "6c5037")
    for i in (-1, 1):
        a.block(
            (-1.23, 0.11 + 0.425 * i, 0.30),
            (0.81, 0.655, 0.013),
            "697451" if i == 1 else "525e3c",
            euler=vec([-0.84 * i, 0, 0]),
        )
        a.line((-0.414, 0.11, 0.8), (-0.414, 0.11 + 0.88 * i, -0.18), 0.018, "353c2d")
        a.line(
            (-0.419, 0.11 + 0.86 * i, -0.16),
            (-0.13, 0.11 + 1.03 * i, -0.86),
            0.004,
            "c6a675",
        )
    a.line((-2.04, 0.11, 0.81), (-0.412, 0.11, 0.81), 0.016, "353c2d")
    a.line((-0.413, 0.11, 0.8), (-0.413, 0.11, -0.85), 0.019, "rough_wood")
    a.block(
        (0, 0, -0.889), (1.32, 1.24, 0.024), "weathered_planks", rgba="0.52 0.47 0.35 1"
    )
    for j in range(4):
        a.line(
            (-0.95, -1.13, -0.68 + j * 0.136),
            (-0.95, 1.18, -0.68 + j * 0.136),
            0.071,
            "rough_wood",
        )
    for i in range(72):
        x, y = r.uniform(-1.24, 1.24), r.uniform(-1.22, 1.22)
        if abs(x) < 0.64 and abs(y) < 0.57:
            continue
        for j in range(4):
            a.oval(
                (x + r.random() * 0.14, y + r.random() * 0.14, -0.801),
                (0.009, 0.026, r.uniform(0.10, 0.24)),
                r.choice(["405827", "364b25", "67833a", "6b7633"]),
                euler=vec([r.uniform(-1, 1), r.uniform(-1, 1), j]),
            )
    # Enamel mug, compass, scattered field tools and a coil of repair wire.
    a.cyl((0.038, -0.359, 0.044), 0.04, 0.044, "2c6971")
    a.cyl((0.038, -0.359, 0.088), 0.038, 0.0007, "211812")
    a.ring((0.038, -0.359, 0.089), 0.039, 0.002, "porcelain")
    a.cable(
        [
            (0.038, -0.393, 0.073),
            (0.038, -0.418, 0.065),
            (0.038, -0.418, 0.027),
            (0.038, -0.393, 0.020),
        ],
        0.005,
        "24454a",
    )
    for j in range(5):
        a.ring((-0.079, 0.30, 0.006 + 0.009 * j), 0.07 - j * 0.002, 0.0044, "c65a28")
    a.cable(
        [(-0.01, 0.30, 0.04), (0.038, 0.341, 0.017), (0.093, 0.347, 0.006)],
        0.004,
        "c65a28",
    )
    for i, y in enumerate([-0.305, -0.253]):
        a.line(
            (-0.14, y, 0.012), (-0.059, y, 0.012), 0.012, "a03620" if i else "rubber"
        )
        a.line((-0.059, y, 0.012), (0.044, y - 0.01, 0.004), 0.0035, "metal")
    a.cyl((0.084, 0.19, 0.011), 0.038, 0.01, "brass")
    a.cyl((0.084, 0.19, 0.021), 0.033, 0.001, "porcelain")
    a.line((0.058, 0.195, 0.023), (0.106, 0.186, 0.023), 0.002, "ae331a")


def clearing(a):
    # A split-log stockade, guy lines and a roofed wood store behind the workbench.
    rng = random.Random(47)
    for i in range(19):
        y = -1.72 + i * 0.117
        x = -2.28 + 0.02 * math.sin(i)
        top = rng.uniform(0.29, 0.59)
        a.line((x, y, -0.84), (x, y, top), 0.063, "weathered_planks")
        for j in range(5):
            a.cyl((x, y, top + 0.021 * j), 0.061 - 0.011 * j, 0.012, "c39564")
    for z in (-0.31, 0.17):
        a.line((-2.18, -1.76, z), (-2.18, 0.46, z), 0.052, "rough_wood")
    for y in (-1.45, 1.5):
        for j in range(6):
            z = -0.77 + j * 0.146
            a.line((-1.03, y, z), (-0.31, y, z), 0.079, "weathered_planks")
            a.cyl((-0.24, y, z), 0.062, 0.008, "b9916e", euler="0 1.5708 0")
            a.cyl((-0.23, y, z), 0.033, 0.004, "866349", euler="0 1.5708 0")
    # Axe, cut stump and bright orange supply case by the lean-to.
    x, y = -0.49, -0.65
    a.cyl((x, y, -0.56), 0.16, 0.265, "rough_wood")
    a.cyl((x, y, -0.29), 0.151, 0.009, "b69267")
    for r in (0.039, 0.071, 0.094, 0.136):
        a.ring((x, y, -0.279), r, 0.0015, "836344")
    a.block((x, y, -0.235), (0.025, 0.093, 0.052), "metal", euler="0 .17 .1")
    a.line((x, y, -0.22), (x - 0.15, y + 0.16, 0.204), 0.016, "a47041")
    a.line((x - 0.132, y + 0.141, 0.151), (x - 0.159, y + 0.17, 0.224), 0.019, "rubber")
    x, y = -0.43, 0.49
    a.block((x, y, -0.538), (0.211, 0.16, 0.14), "a64a1f")
    for j in (-1, 1):
        a.block((x + 0.212 * j, y, -0.534), (0.017, 0.167, 0.144), "rubber")
        a.block((x, y + 0.13 * j, -0.392), (0.216, 0.015, 0.014), "rubber")
        a.block((x + 0.155 * j, y, -0.387), (0.015, 0.167, 0.019), "metal")
    for j in range(4):
        a.block((x, y + j * 0.046 - 0.069, -0.39), (0.13, 0.013, 0.009), "d35d22")
    for j in range(9):
        x, y = rng.uniform(-2.4, -0.85), rng.choice((-1, 1)) * rng.uniform(1.05, 2.81)
        r = rng.uniform(0.059, 0.104)
        a.line((x, y, -0.87), (x + 0.05, y, 2.3), r, "weathered_planks")
        for k in range(6):
            t = k * math.pi / 3
            a.line(
                (x, y, -0.65),
                (x + 0.28 * math.cos(t), y + 0.28 * math.sin(t), -0.812),
                0.023,
                "rough_wood",
            )
            a.line(
                (x, y, 0.92 + 0.123 * k),
                (x + 0.39 * math.cos(t), y + 0.39 * math.sin(t), 1.14 + 0.123 * k),
                0.014,
                "rough_wood",
            )
    for i, (x, y) in enumerate(SOCKETS):
        for j in (-1, 1):
            a.block((x + 0.024 * j, y, 0.0085), (0.0025, 0.021, 0.006), "metal")
            a.cyl((x + 0.024 * j, y, 0.015), 0.0019, 0.001, "brass")
        # Visible amber/green indicators track actual seat contacts.
        a.cyl((x + 0.04, y, 0.005), 0.007, 0.004, "metal")
        a.cyl((x + 0.04, y, 0.009), 0.005, 0.002, "rubber", name=f"seat_led{i}")
    a.camera("ridge", (1.48, -0.87, 0.91), (0.105, 0.085, 0.177), 43)
    a.camera("watch", (0.967, -0.349, 0.363), (0.435, 0.042, 0.038), 43)
    a.camera("array", (0.84, -0.47, 0.531), (0.452, 0.306, 0.039), 45)


def dress(root, bus):
    a = Art(root)
    a.texture("forest", sky=True)
    a.texture("weathered_planks", (0.55, 0.55))
    a.texture("rough_wood", (1.5, 1.1))
    a.mat("rubber", "20292a", 0.07)
    a.mat("metal", "818b8b", 0.72, 0.52)
    a.mat("brass", "b48143", 0.66, 0.45)
    a.mat("porcelain", "ebe5cf", 0.32)
    a.mat("opal", "e0e8df", 0.54, 0.6)
    a.mat("hot", "ffd67b", 0.14, 0.2, emission="1")
    a.mat("closed", "76ff9d", emission=".9")
    a.mat("low", "b85c22", emission=".38")
    a.mat("fault", "ff391a", emission=".9")
    a.mat("amber", "ff9819", emission=".72")
    a.mat("cool", "78dfdb", emission=".48")
    camp(a)
    clearing(a)
    # A separate string of three utility lights along the log rail.
    for y in (-0.765, 0.765):
        a.line((-0.285, y, -0.83), (-0.285, y, 0.374), 0.023, "rough_wood")
        a.cyl((-0.285, y, 0.349), 0.024, 0.017, "rubber")

    def wire(y):
        return (-0.285, y, 0.235 + 0.116 * (y / 0.765) ** 2)

    a.cable([wire(i * 0.0765) for i in range(-10, 11)], 0.004, "rubber")
    for i, y in enumerate((-0.53, -0.325, 0.51)):
        x, y, z = wire(y)
        a.line((x, y, z), (x, y, z - 0.035), 0.005, "rubber")
        a.cyl((x, y, z - 0.032), 0.013, 0.012, "metal")
        a.oval((x, y, z - 0.065), (0.024, 0.024, 0.03), "opal", name=f"aux{i}")
        a.cyl((x, y, z - 0.035), 0.037, 0.004, "brass")
        a.ring((x, y, z - 0.095), 0.023, 0.0018, "metal", n=12)
        for j in (-1, 1):
            a.line(
                (x, y + j * 0.028, z - 0.038),
                (x, y + j * 0.024, z - 0.094),
                0.0013,
                "metal",
            )
    a.cable(
        [
            wire(-0.765),
            (-0.27, -0.765, -0.1),
            (0.68, -0.485, -0.038),
            (0.68, 0.098, 0.004),
            (0.644, 0.098, 0.007),
        ],
        0.005,
        "rubber",
    )
    # The segmented gauge is wired to the pack. Three warning beacons
    # correspond to the auxiliary devices that can overload the main rail.
    a.block((0.595, 0.215, 0.009), (0.042, 0.062, 0.008), "rubber")
    a.block((0.595, 0.215, 0.017), (0.036, 0.056, 0.001), "metal")
    a.block((0.595, 0.215, 0.019), (0.032, 0.052, 0.001), "rubber")
    for j in range(5):
        a.block(
            (0.606, 0.175 + 0.019 * j, 0.0205),
            (0.009, 0.0075, 0.0015),
            "cool",
            name=f"charge{j}",
        )
    for j in range(3):
        a.cyl((0.58, 0.185 + 0.028 * j, 0.021), 0.009, 0.002, "brass", name=f"warn{j}")
    for x, y in SOCKETS:
        a.ring((x, y, 0.0018), 0.019, 0.0015, "metal", n=16)
        for side in (-1, 1):
            a.cyl((x + 0.023 * side, y - 0.023 * side, 0.003), 0.003, 0.001, "brass")

    hardware(a, bus)
    a.camera("player", (1.27, -0.261, 0.830), (0.247, 0.025, 0.105), 48)
    a.camera("scene", (1.80, -0.86, 1.08), (0.145, 0.048, 0.315), 47)
    a.camera("parts", (0.88, 0.012, 0.395), (0.395, 0.151, 0.016), 44)
    a.camera("robot", (0.608, -0.035, 1.102), (0.352, 0.025, 0.0), 42, (-1, 0, 0))
    a.camera("action", (1.01, -0.689, 0.406), (0.385, -0.063, 0.084), 43)
    a.light(
        "sun",
        (1.9, 1.6, 3.0),
        (0, 0, 0),
        (0.38, 0.345, 0.285),
        (0.27, 0.31, 0.34),
        True,
        True,
    )
    a.light("sky", (-2.0, -1.0, 2.0), (0, 0, 0), (0.36, 0.41, 0.46), sun=True)
    for i, (_, y) in enumerate(SOCKETS):
        a.light(
            "lamp" + str(i),
            (0.48, y, 0.085),
            (0.47, y, 0.0),
            (0.0, 0.0, 0.0),
            attenuation=".32 .8 28",
            cutoff="85",
            exponent="1",
        )
    from env.controls import trim

    trim(a)
    # The rail carries a two-pin bridge. Its socket is part of the fixed run.
    for dy in [-0.011, 0.011]:
        y = -0.161 + dy
        a.line((0.54, y, 0.016), (0.54, y, 0.005), 0.004, "brass")
        a.line((0.541, y, 0.016), (0.55, y, 0.016), 0.003, "brass")
        a.line((0.541, 0.091 + dy, 0.005), (0.603, 0.091 + dy, 0.005), 0.003, "rubber")
    a.cable(
        [
            (0.65, -0.161, 0.01),
            (0.677, -0.161, 0.006),
            (0.677, 0.093, 0.006),
            (0.641, 0.093, 0.01),
        ],
        0.004,
        "rubber",
    )
    for j, c in enumerate((0.591, 0.602)):
        y = (-0.194, 0.058)[j]
        a.cyl((c, y, 0.012), 0.009, 0.003, "rubber")
        a.cyl((c, y, 0.016), 0.0065, 0.0015, "brass", name="live" + str(j))
    for i in (-1, 1):
        a.line(
            (0.61 + i * 0.003, 0.06, 0.016),
            (0.61 + i * 0.003, 0.068, 0.016),
            0.0008,
            "porcelain",
        )
    # Older weathered timber catches light from the clearing.
    a.light(
        "clearing",
        (0.75, -0.5, 1.4),
        (0.28, 0, 0),
        (0.21, 0.20, 0.17),
        (0.13, 0.12, 0.10),
        sun=True,
    )
    return a.files


def update(m, view):
    on, _dark, *bulbs = view[:7]
    lead, isolated, _load, dim, tripped, reserve = view[7:13]
    twilight = view[-1]
    for j, present in enumerate(view[18:23]):
        m.geom(f"seat_led{j}").matid[0] = m.mat(
            ("fault" if on and not bulbs[j] else "closed") if present else "rubber"
        ).id
    for j, live in enumerate((lead, isolated)):
        m.geom("live" + str(j)).matid[0] = m.mat("closed" if live else "brass").id
    for j in range(5):
        m.geom(f"charge{j}").matid[0] = m.mat(
            ("amber" if reserve <= 20 else "cool")
            if on and reserve > j * 20
            else "metal"
        ).id
    for j in range(3):
        m.geom(f"warn{j}").matid[0] = m.mat(
            "fault" if dim or tripped else ("closed" if isolated else "brass")
        ).id
        m.geom(f"aux{j}").matid[0] = m.mat("low" if dim and not tripped else "opal").id
    # Compress a warm sunset and a cool night into twelve shared lighting states.
    t = twilight / 12

    def blend(day, night, gold=(0, 0, 0)):
        return [
            a * (1 - t) + b * t + 4 * c * t * (1 - t)
            for a, b, c in zip(day, night, gold)
        ]

    m.light("clearing").diffuse[:] = blend((0.22, 0.21, 0.19), (0.098, 0.127, 0.176))
    m.light("clearing").ambient[:] = blend((0.14, 0.14, 0.135), (0.056, 0.065, 0.09))
    m.light("sun").diffuse[:] = blend(
        (0.38, 0.345, 0.285), (0.16, 0.19, 0.28), (0.33, 0.03, -0.11)
    )
    m.light("sun").ambient[:] = blend(
        (0.27, 0.31, 0.34), (0.132, 0.163, 0.234), (0.16, 0, -0.05)
    )
    m.light("sky").diffuse[:] = blend((0.36, 0.41, 0.46), (0.09, 0.14, 0.21))
    for i, b in enumerate(bulbs):
        m.geom(f"globe{i + 1}").matid[0] = m.mat(
            ("low" if dim else "hot") if b else "opal"
        ).id
        m.light(f"lamp{i}").diffuse[:] = (
            ((0.07, 0.028, 0.009) if dim else (0.70, 0.405, 0.136)) if b else (0, 0, 0)
        )
