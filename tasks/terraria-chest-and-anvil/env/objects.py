"""Locally modelled inventory pieces, aligned with their MuJoCo rigid frames."""

from math import cos, pi, sin

import bpy
from visuals import (
    ash,
    bevel,
    box,
    brass,
    burnished,
    copper,
    iron,
    lathe,
    material,
    mesh,
    mottled,
    ring,
    rod,
    scan,
    stone,
    tube,
    uniform,
)
from workshop import glint, ingot, oxide, saddle, stock, wrought

oak = scan("Quarter-sawn oak", "wood_table_worn", (3.45, 1.42, 1.6), (1.52, 0.95, 0.43))
cedar = scan("Oiled cedar", "rough_wood", (2.63, 1.52, 1.6), (1.56, 0.64, 0.206))
heartwood = scan("Heartwood", "medieval_wood", (2.4, 2.1, 2.92), (1.54, 0.83, 0.342))
ore = mottled(
    "Ironstone", (0.042, 0.023, 0.012), (0.329, 0.096, 0.029), 111, 0.44, 0.57, 488
)
hematite = mottled(
    "Hematite", (0.051, 0.035, 0.028), (0.273, 0.25, 0.24), 169, 0.79, 0.32, 445
)
clay = mottled(
    "Furnace scale", (0.023, 0.011, 0.008), (0.126, 0.045, 0.012), 150, 0.45, 0.56
)
temper = mottled(
    "Tempered face", (0.157, 0.177, 0.197), (0.456, 0.466, 0.44), 83, 0.857, 0.334, 370
)
bluing = mottled(
    "Parkerized iron",
    (0.012, 0.019, 0.027),
    (0.114, 0.155, 0.186),
    74,
    0.802,
    0.41,
    290,
)
glass = material("Cabochon", (0.012, 0.31, 0.245), 0.133, 0.34)
rivet = material("Rivet", (0.444, 0.22, 0.069), 0.318, 0.73)


def group(name):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    return o


def barrow(name):
    base = box("Ore carrier", (0, 0, -0.012), (0.063, 0.113, 0.031), burnished, 0.0032)
    # Shape the tray relative to its body origin at the centre of the whole load.
    root = group(name)
    base.parent = root

    def add(o):
        o.parent = root
        return o

    add(box("Refractory inlay", (0, 0, 0.004), (0.059, 0.109, 0.004), clay, 0.002))
    for s in (-1, 1):
        add(
            box(
                "Copper rim",
                (s * 0.0295, 0, 0.0053),
                (0.004, 0.113, 0.0093),
                copper,
                0.00094,
            )
        )
        add(
            box(
                "End plate",
                (0, s * 0.054, 0.0037),
                (0.061, 0.004, 0.011),
                copper,
                0.00096,
            )
        )
        add(
            box("Dovetail", (0, s * 0.056, -0.011), (0.045, 0.002, 0.019), brass, 0.001)
        )
        for dx in (-0.012, 0, 0.012):
            add(
                box(
                    "Three strikes",
                    (dx, s * 0.0573, -0.011),
                    (0.003, 0.00077, 0.011),
                    oxide,
                    0.00032,
                    (0, -0.28, 0),
                )
            )
        for j in (-1, 1):
            add(
                box(
                    "Copper wear pad",
                    (s * 0.031, j * 0.036, -0.011),
                    (0.0016, 0.013, 0.029),
                    copper,
                    0.00053,
                )
            )
    for j in range(3):
        y = (j - 1) * 0.033
        x = uniform(-0.004, 0.004)
        add(
            stone(
                "Veined ore",
                (x, y, 0.0137),
                (0.023, 0.0154, 0.0147),
                ore if j % 2 else hematite,
                0.18,
                2,
            )
        )
        for k in range(8):
            q = k * pi / 4 + 0.33 * j
            add(
                stone(
                    "Facet",
                    (x + 0.015 * cos(q), y + 0.010 * sin(q), uniform(0.015, 0.02)),
                    (0.006, 0.0046, 0.0056),
                    hematite if j % 2 else ore,
                    0.26,
                    1,
                )
            )
    return root


def timber(name):
    root = group(name)

    def add(o):
        o.parent = root
        return o

    for i in range(4):
        x = (i % 2 - 0.5) * 0.0324
        z = (i // 2 - 0.5) * 0.026
        add(
            box(
                "Oak billet",
                (x, 0, z),
                (0.0317, 0.119, 0.0252),
                (cedar, stock, heartwood, stock)[i],
                0.00152,
            )
        )
        for side in (-1, 1):
            for k in range(4):
                add(
                    ring(
                        (x - 0.0009, 0.05955 * side, z + 0.0006),
                        0.003 + 0.0028 * k,
                        0.0024 + 0.00225 * k,
                        0.00019,
                        saddle,
                        (pi / 2, 0, 0),
                    )
                )
    for s in (-1, 1):
        y = s * 0.036
        for k in (-1, 1):
            add(
                box(
                    "Hide strap",
                    (0, y, 0.0258 * k),
                    (0.0648, 0.009, 0.00182),
                    saddle,
                    0.00086,
                )
            )
            add(
                box(
                    "Belt", (k * 0.0325, y, 0), (0.0015, 0.009, 0.0528), saddle, 0.00077
                )
            )
        add(box("Clasp", (0, y, 0.027), (0.018, 0.011, 0.002), brass, 0.00065))
        add(box("Tab", (0, y, 0.028), (0.011, 0.006, 0.00048), saddle, 0.00022))
        add(rod("Pin", (0, y, 0.028), (0, y, 0.0288), 0.0016, glint, 10))
    return root


def chest():
    root = group("chest")

    def add(o):
        o.parent = root
        return o

    # Dark seams remain visible between individually chamfered oak boards.
    add(box("Coffer core", (0, 0, -0.0113), (0.071, 0.116, 0.051), saddle, 0.0027))
    for z in (-0.027, -0.011, 0.005):
        add(
            box(
                "Oak stave",
                (0, 0, z),
                (0.073, 0.118, 0.0155),
                cedar if z < 0 else oak,
                0.00094,
            )
        )
    for z in (-0.034, 0.012):
        add(box("Lower binding", (0, 0, z), (0.076, 0.121, 0.0052), wrought, 0.00085))
        add(
            box(
                "Beaded trim",
                (0, 0, z + 0.0025),
                (0.0762, 0.1212, 0.0012),
                brass,
                0.0004,
            )
        )

    # Curved lid extruded along the long axis.
    def rim(y, depth, mat, thick):
        pts = [
            (0.036 * cos(pi * j / 18), 0.0135 + 0.021 * sin(pi * j / 18))
            for j in range(19)
        ]
        pts += [(-0.036, 0.0125), (0.036, 0.0125)]
        m = len(pts)
        vertices = [
            (x * (1 + thick), y + k * depth / 2, z + thick * 0.039)
            for k in (-1, 1)
            for x, z in pts
        ]
        faces = [tuple(range(m)), tuple(reversed(range(m, 2 * m)))]
        for i in range(m):
            a = (i + 1) % m
            faces.append((i, m + i, m + a, a))
        add(bevel(mesh("Barrel lid", vertices, faces, mat), 0.00065))

    rim(0, 0.118, heartwood, 0)
    for j in range(1, 8):
        a = pi * j / 8
        x, z = 0.036 * cos(a), 0.0135 + 0.021 * sin(a)
        add(rod("Lid seam", (x, -0.059, z), (x, 0.059, z), 0.00038, saddle, 8))
    for s in (-1, 1):
        y = 0.042 * s
        rim(y, 0.010, iron, 0.041)
        for a in (-1, 1):
            add(
                box(
                    "Corner brace",
                    (a * 0.0367, y, -0.0106),
                    (0.0025, 0.010, 0.046),
                    iron,
                    0.00065,
                )
            )
            for z in (-0.027, 0.004):
                add(
                    rod(
                        "Brass nail",
                        (a * 0.0375, y, z),
                        (a * 0.039, y, z),
                        0.00166,
                        brass,
                        12,
                        0.0002,
                    )
                )
            add(
                box(
                    "Corner cap",
                    (a * 0.032, s * 0.056, -0.029),
                    (0.012, 0.010, 0.014),
                    brass,
                    0.0006,
                )
            )
        for j in (2, 5, 8):
            a = pi * j / 10
            add(
                stone(
                    "Stud",
                    (0.0377 * cos(a), y, 0.0151 + 0.021 * sin(a)),
                    (0.002, 0.002, 0.0014),
                    glint,
                    0.02,
                    2,
                    True,
                )
            )
        for k in (-1, 1):
            add(
                tube(
                    "Gilt piping",
                    [
                        (
                            0.0377 * cos(pi * i / 22),
                            y + k * 0.0048,
                            0.0150 + 0.021 * sin(pi * i / 22),
                        )
                        for i in range(23)
                    ],
                    0.00052,
                    brass,
                )
            )
        add(
            box(
                "Iron grip mount",
                (0, 0.0595 * s, -0.011),
                (0.037, 0.0032, 0.018),
                wrought,
                0.0008,
            )
        )
        add(ring((0, 0.062 * s, -0.011), 0.014, 0.007, 0.0017, brass, (pi / 2, 0, 0)))
    add(
        box(
            "Gilt escutcheon",
            (-0.0375, 0, 0.0045),
            (0.0035, 0.022, 0.021),
            brass,
            0.0014,
        )
    )
    add(box("Latch", (-0.0396, 0, 0.012), (0.0025, 0.009, 0.023), rivet, 0.00077))
    add(rod("Keyhole", (-0.0391, 0, 0.005), (-0.0412, 0, 0.005), 0.0026, oxide, 14))
    add(box("Key slit", (-0.0405, 0, 0.0023), (0.0018, 0.0025, 0.0066), oxide, 0.00033))
    add(
        box(
            "Crest",
            (0, 0, 0.035),
            (0.021, 0.021, 0.002),
            brass,
            0.00074,
            (0, 0, pi / 4),
        )
    )
    add(
        box(
            "Inlay",
            (0, 0, 0.036),
            (0.017, 0.017, 0.001),
            oxide,
            0.00032,
            (0, 0, pi / 4),
        )
    )
    add(stone("Green cabochon", (0, 0, 0.036), (0.008, 0.008, 0.0035), glass, 0.015, 2))
    return root


def anvil():
    root = group("anvil")

    def add(o):
        o.parent = root
        return o

    add(box("Foot", (0, 0, -0.034), (0.077, 0.101, 0.014), bluing, 0.0027))
    add(box("Base step", (0, 0, -0.026), (0.071, 0.094, 0.005), burnished, 0.0019))
    rings = [
        (-0.025, 0.034, 0.045),
        (-0.019, 0.030, 0.038),
        (-0.014, 0.026, 0.033),
        (-0.007, 0.023, 0.029),
        (0.003, 0.023, 0.030),
        (0.011, 0.025, 0.034),
        (0.017, 0.031, 0.044),
        (0.020, 0.034, 0.052),
    ]
    verts = []
    faces = []
    for i, (z, w, l) in enumerate(rings):
        for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            verts.append((a * w, b * l, z))
        if i:
            for j in range(4):
                a = 4 * i + j - 4
                b = 4 * i + (j + 1) % 4 - 4
                faces.append((a, b, b + 4, a + 4))
    add(bevel(mesh("Forged waist", verts, faces, bluing), 0.00142))
    add(box("Anvil shoulder", (0, 0, 0.026), (0.070, 0.110, 0.016), bluing, 0.0026))
    add(box("Steel face", (0, 0, 0.037), (0.072, 0.111, 0.008), temper, 0.00116))
    add(box("Heel", (0, -0.066, 0.032), (0.058, 0.024, 0.017), temper, 0.0014))
    # A short, tapering bick. The small projection has no separate contact proxy.
    horn = add(
        lathe(
            "Bick",
            (0, 0.051, 0.025),
            [
                (0.023, 0),
                (0.022, 0.005),
                (0.017, 0.021),
                (0.010, 0.035),
                (0.004, 0.051),
                (0.0015, 0.055),
            ],
            temper,
            32,
        )
    )
    for v in horn.data.vertices:
        v.co.y = v.co.y * 0.65 - v.co.z * 0.21
    horn.rotation_euler.x = -pi / 2
    for x in (-0.014, 0.014):
        if x < 0:
            add(
                box(
                    "Hardy opening",
                    (x, -0.064, 0.04056),
                    (0.009, 0.009, 0.0005),
                    ash,
                    0.0001,
                )
            )
        else:
            add(
                rod(
                    "Pritchel opening",
                    (x, -0.064, 0.0404),
                    (x, -0.064, 0.041),
                    0.0039,
                    ash,
                    18,
                )
            )
    for side in (-1, 1):
        add(
            rod(
                "Maker seal",
                (side * 0.0227, 0, 0.0001),
                (side * 0.0238, 0, 0.0001),
                0.0103,
                brass,
                24,
                0.0004,
            )
        )
        add(
            rod(
                "Black enamel",
                (side * 0.0237, 0, 0.0001),
                (side * 0.0241, 0, 0.0001),
                0.008,
                oxide,
                24,
            )
        )
        add(
            box(
                "Diamond",
                (side * 0.0243, 0, 0.0001),
                (0.0006, 0.008, 0.008),
                glint,
                0.00016,
                (pi / 4, 0, 0),
            )
        )
        for k in (-1, 1):
            add(
                rod(
                    "Mount stud",
                    (side * 0.029, k * 0.038, -0.025),
                    (side * 0.029, k * 0.038, -0.022),
                    0.0036,
                    brass,
                    6,
                    0.00028,
                )
            )
    return root


def item(name):
    if name.startswith("ore"):
        return barrow(name)
    if name.startswith("wood"):
        return timber(name)
    if name == "chest":
        return chest()
    if name == "anvil":
        return anvil()
    return ingot(name)
