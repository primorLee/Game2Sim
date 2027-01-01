"""Cistern hardware. Local +Z is up. Each moving assembly is drawn at its measured origin."""

from math import cos, pi, sin, tau

import numpy as np

from env.fixtures import (
    CRATE_H,
    GATE_H,
    GEM_H,
    LEVER_R,
    PLINTH_Z,
    ROLLER_R,
    TOP,
    TRAVEL,
)
from env.hardware import pipe, put, screw
from env.layout import CRATE, PLATE, PLINTH
from env.paint import paint
from env.shapes import (
    Part,
    Skin,
    block,
    cylinder,
    join,
    merged,
    moved,
    placed,
    prism,
    ring,
    rounded_block,
    turned,
)
from env.stuff import real, scan

IRON = real("rusty_metal_04", "514d48", rough=0.48, metal=0.74, bump=0.66, wide=0.95)
CAST = real("rusty_metal_04", "383c3c", rough=0.53, metal=0.65, bump=0.58, wide=0.58)
STEEL = real("Metal009", "87908e", rough=0.34, metal=0.91, bump=0.37, wide=0.40)
EDGE = real("Metal063", "bab9b1", rough=0.24, metal=0.96, wide=0.33, bump=0.32)
PATINA = real("rusty_metal_04", "92603a", rough=0.46, metal=0.69, wide=0.43)
BRASS = real("Metal035", "c08c53", rough=0.33, metal=0.86, bump=0.52, wide=0.36)
GOLD = real("Metal035", "e7b86a", rough=0.24, wide=0.21)
BLACK = real("Plastic012A", "171b1c", rough=0.66, bump=0.4, wide=0.3)
WOOD = real("medieval_wood", "926744", rough=0.63, wide=1.58, bump=0.77, coat=0.15)
BEAM = real("medieval_wood", "513b2b", rough=0.64, bump=0.74, wide=2.64)
SLAG = real("dark_rock", "393936", rough=0.52, wide=1.5, bump=0.72)
CUT = real("wet_mossy_concrete_wall", "a39a86", rough=0.62, wide=1.19, bump=0.82)
STONE = real("wet_mossy_concrete_wall", "756d59", rough=0.56, wide=1.55, bump=0.7)
BASALT = real("dark_rock", "5a574f", rough=0.52, wide=2.35, bump=0.59)
TRIM = real("dark_rock", "817a6c", rough=0.62, wide=2.3, bump=0.47)
PLATE_STEEL = real(
    "metal_plate", "736e61", rough=0.44, metal=0.78, wide=0.59, bump=0.85
)
OIL = real("rusty_metal_04", "292923", rough=0.31, metal=0.64, wide=0.55, coat=0.54)
ROLE = (real("Metal035", "bc673d", rough=0.28), real("Metal009", "477584", rough=0.33))
BULBS = (paint("ffb25d", glow=4.3), paint("a3dcf7", glow=3.5))


class Parts(list):
    """Batch meshes with the same finish. Adapted from Game2Sim mobile Panda assets."""

    def add(self, material, *parts):
        self.append(Part(join(*parts), material))

    def box(self, mat, xyz, half, bevel=0.0):
        self.add(mat, rounded_block(half, bevel, xyz, 3) if bevel else block(half, xyz))

    def disc(self, mat, xyz, r, half, n=40):
        self.add(mat, cylinder(r, half, xyz, n))

    def lathe(self, mat, profile, at=(0, 0, 0), n=56):
        self.add(mat, moved(turned(profile, n), at))

    def rim(self, mat, xyz, r, thick, n=48):
        self.add(mat, ring(r, thick, xyz, n, 8))

    def put(self, model, xyz, yaw=0.0, lean=0.0, roll=0.0):
        self.extend(placed(model, xyz, yaw, lean, roll))

    def scan(self, name, at, size, yaw=0.0, **kwargs):
        self.put(scan(name, size, back=False, **kwargs), at, yaw)

    def bolt(self, mat, at, normal, r=0.013):
        self.add(mat, put(cylinder(r, 0.31 * r, sides=6), at, normal))

    def done(self):
        return merged(self)


def gem(index):
    """Step-cut quartz with eight prismatic faces and alternating crown facets."""
    # The flat faces at y = +/-25 mm are the opposed contact patches.
    rings = [
        (0, 0.020, 0.0),
        (0.007, 0.0247, 0.0),
        (0.029, 0.025, 0.0),
        (0.067, 0.025, 0.0),
        (0.074, 0.0248, 0.0),
        (0.087, 0.017, pi / 8),
        (GEM_H, 0.009, 0.0),
    ]
    vertices = []
    faces = []
    for j, (z, r, turn) in enumerate(rings):
        for i in range(8):
            angle = (i + 0.5) * pi / 4 + turn
            vertices.append(
                (r * cos(angle) / cos(pi / 8), r * sin(angle) / cos(pi / 8), z)
            )
            if j:
                a, b = (j - 1) * 8 + i, (j - 1) * 8 + (i + 1) % 8
                faces.extend(((a, b, b + 8), (a, b + 8, a + 8)))
    end = 8 * (len(rings) - 1)
    for i in range(1, 7):
        faces.extend(((0, i + 1, i), (end, end + i, end + i + 1)))
    corners = np.array(vertices)[faces]
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    skin = Skin(
        corners.reshape(-1, 3),
        np.arange(corners.size // 3).reshape(-1, 3),
        np.zeros((corners.size // 3, 2)),
        np.repeat(normals, 3, axis=0),
    )
    glass = paint(("e11b37", "1d72f3")[index % 2], rough=0.132, clear=0.532, ior=1.544)
    return [Part(skin, glass)]


def pedestal(index):
    p = Parts()
    h = PLINTH_Z
    metal = ROLE[index % 2]
    p.box(BASALT, (0, 0, 0.048), (PLINTH, PLINTH, 0.048), 0.018)
    p.box(CUT, (0, 0, 0.11), (0.191, 0.191, 0.022), 0.015)
    p.lathe(
        TRIM,
        [
            (0, 0.13),
            (0.183, 0.13),
            (0.177, 0.163),
            (0.139, 0.198),
            (0.123, 0.594),
            (0.165, 0.647),
            (0.18, 0.671),
            (0, 0.671),
        ],
        n=12,
    )
    for k in range(12):
        a = k * tau / 12
        p.add(STONE, moved(cylinder(0.019, 0.229, (0.131, 0, 0.406), 8, 0.015), yaw=a))
    for z, r in ((0.174, 0.158), (0.205, 0.153), (0.605, 0.146), (0.647, 0.169)):
        p.disc(metal, (0, 0, z), r, 0.009, 24)
        p.rim(BRASS, (0, 0, z + 0.006), r, 0.003)
    p.box(CUT, (0, 0, 0.689), (0.183, 0.183, 0.02), 0.012)
    p.box(STONE, (0, 0, 0.722), (PLINTH, PLINTH, 0.023), 0.023)
    p.box(metal, (0, 0, 0.748), (0.197, 0.197, 0.006), 0.017)
    p.box(TRIM, (0, 0, 0.764), (0.195, 0.195, 0.012), 0.013)
    p.lathe(
        IRON, [(0, 0.776), (0.159, 0.776), (0.156, 0.786), (0.135, 0.794), (0, 0.794)]
    )
    p.disc(metal, (0, 0, h - 0.006), 0.120, 0.005)
    p.disc(EDGE, (0, 0, h - 0.00055), 0.060, 0.00055, 64)
    # Backlight the specimen through the inspection table's frosted inset.
    p.disc(
        paint("fff8e5", glow=0.64, rough=0.52), (0, 0, h - 0.00032), 0.017, 0.00036, 48
    )
    for i, r in enumerate((0.052, 0.063, 0.081, 0.087, 0.117, 0.134, 0.147)):
        p.rim(
            BRASS if i % 2 else metal,
            (0, 0, h - (0.002 if i < 5 else 0.012)),
            r,
            0.00185,
        )
    for i in range(36):
        p.add(
            GOLD if i % 3 == 0 else IRON,
            moved(
                block(
                    (0.009 if i % 3 == 0 else 0.004, 0.0014, 0.0005),
                    (0.102, 0, h - 0.00065),
                ),
                yaw=i * tau / 36,
            ),
        )
    for x in (-0.155, 0.155):
        for y in (-0.155, 0.155):
            p.add(STEEL, moved(screw(0.008, 0.004), (x, y, 0.777)))
    marks(p, index, 0.155, 0.40)
    return p.done()


def ballast():
    """Weathered wooden crate with inset runner shoes, corner bands, rivets and handles."""
    p = Parts()
    r, h = CRATE, CRATE_H
    p.box(BEAM, (0, 0, r), (r - 0.022, r - 0.022, r - 0.018), 0.003)
    for j in range(6):
        offset = (j - 2.5) * 0.067
        p.box(WOOD, (offset, 0, h - 0.017), (0.0327, r - 0.011, 0.011), 0.002)
        for sign in (-1, 1):
            for axis in range(2):
                p.add(
                    WOOD,
                    moved(
                        rounded_block(
                            (0.0327, 0.010, r - 0.009),
                            0.0016,
                            (offset, sign * (r - 0.022), r),
                        ),
                        yaw=axis * pi / 2,
                    ),
                )
    for i in range(4):
        side = Parts()
        side.box(IRON, (0, -r + 0.005, 0.026), (r, 0.005, 0.026), 0.003)
        side.box(IRON, (0, -r + 0.005, h - 0.024), (r, 0.005, 0.024), 0.003)
        for x in (-0.173, 0.173):
            side.box(CAST, (x, -r + 0.008, r), (0.022, 0.006, r), 0.0025)
            side.box(IRON, (x, 0, h - 0.005), (0.022, r, 0.005), 0.002)
            for z in (0.026, 0.071, r, h - 0.069, h - 0.024):
                side.bolt(STEEL, (x, -r, z), (0, -1, 0), 0.0085)
        if i % 2:
            side.box(IRON, (0, -r + 0.008, 0.316), (0.090, 0.006, 0.039), 0.005)
            for x in (-0.061, 0.061):
                side.bolt(BRASS, (x, -r, 0.317), (0, -1, 0))
            side.add(
                STEEL,
                pipe(
                    [
                        (-0.061, -r, 0.314),
                        (-0.061, -r - 0.009, 0.253),
                        (0.061, -r - 0.009, 0.253),
                        (0.061, -r, 0.314),
                    ],
                    0.007,
                    0.012,
                ),
            )
        else:
            side.add(
                BEAM,
                moved(
                    rounded_block((0.196, 0.006, 0.026), 0.003),
                    (0, -r + 0.007, r),
                    lean=0.79,
                ),
            )
        p.put(side, (0, 0, 0), i * pi / 2)
    for x in (-0.144, 0.144):
        p.box(IRON, (x, 0, 0.009), (0.031, r - 0.005, 0.009), 0.002)
    return p.done()


def plate():
    p = Parts()
    v, f = prism(
        [(-PLATE, -PLATE), (PLATE, -PLATE), (PLATE, PLATE), (-PLATE, PLATE)],
        -0.006,
        TRAVEL - 0.003,
    )
    v[4:8, :2] *= TOP / PLATE
    p.add(IRON, (v, f))
    p.box(STEEL, (0, 0, TRAVEL - 0.002), (TOP, TOP, 0.0018), 0.013)
    p.box(
        PLATE_STEEL, (0, 0, TRAVEL - 0.001), (TOP - 0.036, TOP - 0.036, 0.0015), 0.007
    )
    for n in range(4):
        side = Parts()
        side.box(
            PATINA, (0, -TOP + 0.031, TRAVEL + 0.0001), (TOP - 0.029, 0.003, 0.0006)
        )
        for x in np.linspace(-0.252, 0.252, 5):
            side.add(CAST, moved(screw(0.010, 0.0025), (x, -TOP + 0.015, TRAVEL)))
        for i in (-1, 1):
            for j in range(5):
                x = i * (0.142 + 0.047 * j)
                side.add(
                    BRASS,
                    moved(
                        block((0.012, 0.054, 0.00095)),
                        (x, -0.384, 0.0156),
                        yaw=-i * 0.41,
                        roll=0.170,
                    ),
                )
        for y in (-0.334, -0.434):
            side.add(
                STEEL,
                moved(
                    block((abs(y) - 0.019, 0.004, 0.001)),
                    (0, y, (PLATE + y) * 0.21),
                    roll=0.20,
                ),
            )
        p.put(side, (0, 0, 0), n * pi / 2)
    return p.done()


def socket():
    p = Parts()
    p.box(BLACK, (0, 0, -0.050), (PLATE + 0.004, PLATE + 0.004, 0.009))
    for j in range(4):
        side = Parts()
        side.box(CAST, (0, PLATE + 0.028, -0.012), (PLATE + 0.054, 0.026, 0.014))
        side.box(PATINA, (0, PLATE + 0.006, 0.002), (PLATE + 0.003, 0.005, 0.001))
        for x in np.linspace(-0.445, 0.445, 6):
            side.bolt(EDGE, (x, PLATE + 0.032, 0.002), (0, 0, 1), 0.009)
        p.put(side, (0, 0, 0), j * pi / 2)
    return p.done()


def iron_fork():
    p = Parts()
    p.box(CAST, (0.043, 0, 0), (0.048, 0.015, 0.013), 0.004)
    p.box(IRON, (0.084, 0, 0), (0.009, 0.073, 0.012), 0.004)
    p.add(BRASS, moved(cylinder(0.021, 0.049, sides=32), roll=pi / 2))
    for side in (-1, 1):
        y = side * 0.067
        p.box(IRON, (0.114, y, 0), (0.034, 0.006, 0.012), 0.004)
        p.add(CAST, moved(cylinder(0.0165, 0.006), (LEVER_R, y, 0), roll=pi / 2))
        p.bolt(EDGE, (LEVER_R, side * 0.074, 0), (0, side, 0), 0.010)
    return p.done()


def grip_roller():
    p = Parts()
    p.add(IRON, moved(cylinder(ROLLER_R, 0.058, sides=48), roll=pi / 2))
    for side in (-1, 1):
        p.add(
            BRASS,
            moved(
                cylinder(ROLLER_R + 0.0004, 0.005), (0, side * 0.052, 0), roll=pi / 2
            ),
        )
        p.add(STEEL, moved(cylinder(0.011, 0.003), (0, side * 0.060, 0), roll=pi / 2))
    for y in np.linspace(-0.043, 0.043, 20):
        p.add(CAST, moved(ring(ROLLER_R, 0.00065), (0, y, 0), roll=pi / 2))
    return p.done()


def lever_case():
    """A bolted cast box, two slotted bearing cheeks and a fixed stroke scale."""
    p = Parts()
    p.box(IRON, (0.098, 0, 0), (0.061, 0.17, 0.31), 0.012)
    p.box(CAST, (0.031, 0, 0), (0.008, 0.161, 0.295), 0.008)
    p.box(PATINA, (0.021, 0, 0), (0.003, 0.14, 0.262), 0.006)
    p.box(OIL, (0.017, 0, 0), (0.003, 0.119, 0.247), 0.005)
    for side in (-1, 1):
        for z in (-0.275, 0, 0.275):
            p.bolt(EDGE, (0.020, side * 0.142, z), (-1, 0, 0), 0.011)
        y = 0.053 * side
        p.box(CAST, (0.006, y, 0), (0.024, 0.008, 0.038), 0.004)
        p.add(STEEL, moved(cylinder(0.030, 0.010), (0, y, 0), roll=pi / 2))
        p.bolt(BRASS, (0, side * 0.066, 0), (0, side, 0), 0.017)
        for i in range(17):
            p.box(
                BRASS if i % 4 == 0 else STEEL,
                (0.012, 0.09 * side, (i - 8) * 0.019),
                (0.0016, 0.015 if i % 4 == 0 else 0.008, 0.0016),
            )
        for t in (-1, 1):
            p.add(
                BRASS,
                moved(
                    block((0.003, 0.041, 0.006)),
                    (0.009, side * 0.032, t * 0.207),
                    roll=side * 0.58,
                ),
            )
    return p.done()


def gate(width):
    p = Parts()
    w = width / 2 - 0.035
    n = round(width / 0.147)
    for y in np.linspace(-w + 0.07, w - 0.07, n):
        p.box(IRON, (0, y, GATE_H / 2), (0.027, 0.025, GATE_H / 2 - 0.005), 0.006)
        for z in (0.207, 1.604):
            p.box(CAST, (0, y, z), (0.039, 0.037, 0.028), 0.006)
            p.box(STEEL, (0, y, z + 0.020), (0.040, 0.038, 0.004), 0.005)
    for z, h in ((0.082, 0.082), (0.52, 0.035), (1.301, 0.035), (1.735, 0.108)):
        p.box(CAST, (0, 0, z), (0.053, w, h), 0.007)
        for sign in (-1, 1):
            if h > 0.06:
                for y in np.linspace(-w + 0.10, w - 0.10, 4):
                    p.box(
                        TRIM,
                        (sign * 0.053, y * 0.76, z),
                        (0.009, w / 4 - 0.008, h - 0.025),
                        0.005,
                    )
            p.box(STEEL, (sign * 0.054, 0, z + h - 0.009), (0.006, w - 0.012, 0.009))
            for y in np.linspace(-w + 0.07, w - 0.07, n):
                p.bolt(PATINA, (sign * 0.063, y, z), (sign, 0, 0), 0.014)
    for sign in (-1, 1):
        p.box(
            IRON, (0, sign * (w - 0.032), GATE_H / 2), (0.068, 0.032, GATE_H / 2), 0.007
        )
        p.add(
            IRON,
            moved(block((0.016, 0.026, 0.33)), (sign * 0.039, 0, 0.915), roll=pi / 4),
        )
        p.add(
            IRON,
            moved(block((0.016, 0.026, 0.33)), (sign * 0.039, 0, 0.915), roll=-pi / 4),
        )
        for r, mat in ((0.182, BRASS), (0.205, IRON), (0.13, PATINA)):
            p.add(
                mat,
                moved(ring(r, 0.013, sides=48), (sign * 0.063, 0, 0.915), lean=pi / 2),
            )
        p.add(
            BRASS,
            moved(
                cylinder(0.058, 0.011, sides=8), (sign * 0.070, 0, 0.915), lean=pi / 2
            ),
        )
    return p.done()


def guides(width):
    """Recessed steel runner flanges, counterweight boxes and a winding drum at the head."""
    p = Parts()
    w = width / 2
    for sign in (-1, 1):
        y = sign * (w + 0.077)
        p.box(IRON, (0, y, 1.807), (0.117, 0.094, 1.807), 0.013)
        for xdir in (-1, 1):
            x = xdir * 0.15
            p.box(CAST, (x, y, 1.80), (0.033, 0.098, 1.80), 0.006)
            p.box(STEEL, (x, sign * (w - 0.011), 1.8), (0.034, 0.012, 1.80), 0.003)
            p.box(PATINA, (xdir * 0.186, y, 1.76), (0.004, 0.013, 1.70))
            for z in np.arange(0.135, 3.60, 0.253):
                p.bolt(STEEL, (xdir * 0.191, y, z), (xdir, 0, 0), 0.019)
            for z in (0.145, 1.905, 3.26):
                p.box(IRON, (xdir * 0.174, y, z), (0.036, 0.125, 0.058), 0.008)
                p.bolt(BRASS, (xdir * 0.211, y, z), (xdir, 0, 0), 0.025)
        p.add(STEEL, moved(cylinder(0.138, 0.164), (0, y, 3.63), roll=pi / 2))
        p.box(CAST, (0, y, 3.62), (0.176, 0.12, 0.164), 0.018)
    p.add(CAST, moved(cylinder(0.09, w + 0.034, sides=32), (0, 0, 3.71), roll=pi / 2))
    for sign in (-1, 1):
        for k in range(8):
            y = sign * (w - 0.128 - k * 0.024)
            p.add(
                PATINA if k in (0, 7) else IRON,
                moved(ring(0.094, 0.012), (0, y, 3.71), roll=pi / 2),
            )
    return p.done()


def marks(p, index, radius, z):
    """One, two or three illuminated bars on both long faces identify each pair."""
    n = index // 2 + 1
    for side in (-1, 1):
        x = side * radius
        p.box(CAST, (x, 0, z), (0.008, 0.086, 0.053), 0.004)
        p.box(BRASS, (x + side * 0.008, 0, z), (0.003, 0.078, 0.046), 0.002)
        p.box(BLACK, (x + side * 0.011, 0, z), (0.002, 0.074, 0.042))
        for j in range(n):
            p.box(
                BULBS[index % 2],
                (x + side * 0.0135, (j - (n - 1) / 2) * 0.029, z),
                (0.001, 0.006, 0.028),
            )


def reliquary(index):
    """An open 368 mm stone bed, four lined brass lips and a numbered enamel plaque."""
    from env.fixtures import BASIN_Z, LIP, RIM_H
    from env.layout import BASIN

    p = Parts()
    h = BASIN_Z
    trim, lamp = ROLE[index % 2], BULBS[index % 2]
    p.box(BASALT, (0, 0, 0.046), (BASIN, BASIN, 0.046), 0.012)
    p.box(CUT, (0, 0, 0.110), (0.204, 0.204, 0.021), 0.008)
    p.box(BRASS, (0, 0, 0.139), (0.191, 0.191, 0.008), 0.004)
    p.box(STONE, (0, 0, 0.356), (0.172, 0.172, 0.211), 0.013)
    for side in (-1, 1):
        p.box(trim, (0, side * 0.173, 0.35), (0.119, 0.008, 0.172), 0.006)
        p.box(BLACK, (0, side * 0.181, 0.35), (0.088, 0.005, 0.145), 0.004)
        for i in range(7):
            p.box(PATINA, (0, side * 0.19, 0.24 + 0.036 * i), (0.076, 0.008, 0.007))
        p.box(trim, (side * 0.175, 0, 0.35), (0.009, 0.137, 0.183), 0.007)
        for j in (-1, 1):
            p.disc(BRASS, (side * 0.162, j * 0.162, 0.352), 0.024, 0.208, 12)
            p.box(lamp, (side * 0.185, j * 0.116, 0.359), (0.003, 0.004, 0.138))
    marks(p, index, 0.19, 0.36)
    for z, m, w, d in (
        (0.554, BRASS, 0.183, 0.009),
        (0.582, CUT, 0.198, 0.019),
        (0.622, TRIM, BASIN, 0.021),
        (0.66, trim, 0.207, 0.018),
        (0.697, BASALT, BASIN, 0.021),
    ):
        p.box(m, (0, 0, z), (w, w, d), 0.004)
    p.box(IRON, (0, 0, h - 0.004), (BASIN, BASIN, 0.004), 0.004)
    # Flush inlaid target rings sit in the contact bed, away from the landing pad.
    p.disc(trim, (0, 0, h - 0.0004), 0.162, 0.0005, 64)
    p.disc(EDGE, (0, 0, h - 0.0002), 0.112, 0.00035, 64)
    for r, m in (
        (0.046, BRASS),
        (0.064, IRON),
        (0.102, BRASS),
        (0.133, lamp),
        (0.145, BRASS),
    ):
        p.rim(m, (0, 0, h - 0.001), r, 0.0016, 64)
    for i in range(24):
        p.add(
            BRASS, moved(block((0.008, 0.002, 0.0004), (0.121, 0, h)), yaw=i * tau / 24)
        )
    for sign in (-1, 1):
        for axis in (0, 1):
            centre = [0, 0, h + RIM_H / 2]
            centre[axis] = sign * (BASIN - LIP / 2)
            half = [BASIN if axis == 0 else BASIN - LIP] * 2 + [RIM_H / 2]
            half[axis] = LIP / 2
            p.box(BRASS, centre, half, 0.003)
            centre[2] += RIM_H / 2 - 0.001
            half[axis] = 0.004
            half[2] = 0.001
            p.box(lamp, centre, half)
        for other in (-1, 1):
            p.bolt(EDGE, (sign * 0.194, other * 0.194, h + RIM_H), (0, 0, 1), 0.008)
    return p.done()
