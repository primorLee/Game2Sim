"""The longhouse set dressing, distant skylight and visible practical lights."""

from math import cos, pi, sin

import bpy
from mathutils import Vector
from visuals import (
    DOWNLOADS,
    ash,
    beam,
    black,
    board,
    box,
    brass,
    burnished,
    ceramic,
    copper,
    cream,
    granite,
    iron,
    lathe,
    light,
    link,
    material,
    mesh,
    mottled,
    plank,
    ring,
    rng,
    rod,
    rope,
    scene,
    stone,
    tube,
    uniform,
    wood,
)
from workshop import chain, wick

wax = mottled("Beeswax", (0.32, 0.172, 0.05), (0.92, 0.67, 0.31), 39, rough=0.63)
leaves = mottled("Savory", (0.012, 0.027, 0.005), (0.097, 0.176, 0.024), 80, rough=0.58)
sage = mottled("Sage", (0.038, 0.084, 0.025), (0.16, 0.245, 0.064), 120, rough=0.55)
pepper = material("Peppercorns", (0.036, 0.014, 0.007), 0.54)
salt = material("Rock salt", (0.95, 0.87, 0.8), 0.61)
garlic = mottled("Garlic", (0.32, 0.16, 0.095), (0.794, 0.69, 0.49), 42)
candle = material("Lantern", (1, 0.306, 0.024), glow=8)


def outside():
    world = scene.world
    nodes = world.node_tree.nodes
    env = nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(DOWNLOADS / "misty_pines.hdr"))
    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (0.0, -0.18, 1.6)
    mul = nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1
    mul.inputs[2].default_value = (0.28, 0.592, 1, 1)
    link(world, coords.outputs["Generated"], mapping.inputs[0])
    link(world, mapping.outputs[0], env.inputs[0])
    link(world, env.outputs[0], mul.inputs[1])
    link(world, mul.outputs[0], nodes["Background"].inputs[0])
    nodes["Background"].inputs["Strength"].default_value = 0.6


def vessel(x, y, z, r, h, clay, profile=None):
    if profile is None:
        profile = [
            (0.61, 0),
            (0.72, 0.035),
            (0.76, 0.097),
            (0.98, 0.33),
            (1, 0.52),
            (0.94, 0.65),
            (0.595, 0.8),
            (0.49, 0.89),
            (0.5, 0.945),
            (0.57, 0.96),
            (0.566, 1),
            (0.42, 1),
            (0.415, 0.9),
            (0.25, 0.7),
        ]
    lathe("Wheel-thrown pot", (x, y, z), [(a * r, b * h) for a, b in profile], clay, 42)
    for t in (0.325, 0.361, 0.4):
        ring(
            (x, y, z + h * t),
            r * (0.981 + 0.12 * (t - 0.33)),
            r * (0.981 + 0.12 * (t - 0.33)),
            0.0015,
            cream,
        )


def bowl(x, y, z, r, mat):
    profile = [
        (0.49, 0),
        (0.526, 0.038),
        (0.522, 0.12),
        (0.6, 0.125),
        (0.92, 0.49),
        (1, 0.737),
        (0.981, 0.764),
        (0.949, 0.765),
        (0.923, 0.745),
        (0.892, 0.583),
        (0.537, 0.25),
        (0.305, 0.19),
    ]
    lathe("Salt cellar", (x, y, z), [(w * r, h * r) for w, h in profile], mat, 42)
    ring((x, y, z + 0.735 * r), 0.99 * r, 0.99 * r, 0.0013, brass)


def candlelight(x, y, z, h):
    lathe(
        "Candle",
        (x, y, z),
        [
            (0.021, 0),
            (0.021, h - 0.006),
            (0.02, h),
            (0.015, h - 0.002),
            (0.005, h - 0.003),
        ],
        wax,
    )
    rod("Wick", (x, y, z + h), (x, y, z + h + 0.007), 0.0012, black)
    tongue = lathe(
        "Candle flame",
        (x, y, z + h + 0.005),
        [(0.003, 0), (0.005, 0.005), (0.004, 0.011), (0.00015, 0.027)],
        wick,
        16,
    )
    tongue.rotation_euler[0] = 0.16
    light("Candle", (x, y, z + h + 0.019), 0.54, (1, 0.30, 0.056), 0.019)


def lantern(x, y, z):
    lathe(
        "Lamp base",
        (x, y, z),
        [
            (0.079, 0),
            (0.08, 0.009),
            (0.073, 0.016),
            (0.062, 0.044),
            (0.073, 0.05),
            (0.073, 0.058),
            (0.04, 0.066),
        ],
        iron,
        24,
    )
    lathe(
        "Fireglass",
        (x, y, z + 0.066),
        [(0.041, 0), (0.05, 0.029), (0.046, 0.108), (0.029, 0.141)],
        candle,
        24,
    )
    lathe(
        "Lamp crown",
        (x, y, z + 0.197),
        [
            (0.072, 0),
            (0.074, 0.006),
            (0.061, 0.011),
            (0.037, 0.039),
            (0.037, 0.049),
            (0.041, 0.055),
            (0.024, 0.062),
            (0.023, 0.069),
            (0.015, 0.073),
        ],
        brass,
        16,
    )
    ring((x, y, z + 0.295), 0.032, 0.033, 0.004, iron, (pi / 2, 0, 0.13))
    for i in range(6):
        a = pi * i / 3
        rod(
            "Lantern stays",
            (x + 0.057 * cos(a), y + 0.057 * sin(a), z + 0.051),
            (x + 0.054 * cos(a), y + 0.054 * sin(a), z + 0.199),
            0.0036,
            iron,
        )
    for t in (0.054, 0.113, 0.174, 0.203):
        ring((x, y, z + t), 0.057, 0.057, 0.0026, brass)
    light("Hearth lamp", (x, y + 0.073, z + 0.116), 6.2, (1, 0.356, 0.086), 0.082)


def cask(x, y, z, r, h):
    layers = [
        (0.874, 0),
        (0.895, 0.044),
        (0.97, 0.26),
        (1, 0.53),
        (0.972, 0.745),
        (0.9, 0.966),
        (0.876, 1),
    ]
    for i in range(20):
        vertices = []
        faces = []
        for j, (radius, t) in enumerate(layers):
            for a in (0.0035 + i * pi / 10, (i + 1) * pi / 10 - 0.0035):
                vertices.append((r * radius * cos(a), r * radius * sin(a), h * t))
            if j:
                k = j * 2
                faces.append((k - 2, k - 1, k + 1, k))
        stave = mesh("Coopered stave", vertices, faces, rng.choice([wood, plank, wood]))
        stave.location = (x, y, z)
    rod("Lid", (x, y, z + 0.94 * h), (x, y, z + 0.995 * h), 0.862 * r, plank, 28, 0.002)
    for t, radius in [(0.088, 0.916), (0.265, 0.981), (0.744, 0.981), (0.933, 0.918)]:
        rod(
            "Forged hoop",
            (x, y, z + (t - 0.022) * h),
            (x, y, z + (t + 0.022) * h),
            radius * r,
            iron,
            32,
            0.002,
        )
        for i in range(10):
            a = i * pi / 5
            stone(
                "Hoop stud",
                (x + r * radius * cos(a), y + r * radius * sin(a), z + h * t),
                (0.005, 0.005, 0.005),
                burnished,
                0.06,
                1,
            )


def herb(x, y, z, yaw, length, droop=0):
    d = Vector((cos(yaw), sin(yaw), droop)).normalized()
    side = Vector((-sin(yaw), cos(yaw), 0))
    start = Vector((x, y, z))
    tube("Stalk", [start, start + d * length], 0.0012, sage)
    vertices = []
    faces = []
    for j in range(12):
        t = length * (0.17 + 0.068 * j)
        for sign in (1, -1):
            p = start + d * t
            tip = (
                p
                + d * 0.016
                + side * sign * uniform(0.008, 0.017)
                + Vector((0, 0, uniform(0.001, 0.008)))
            )
            mid = (p + tip) / 2
            i = len(vertices)
            vertices.extend(
                (p, mid + d * 0.003, tip, mid - d * 0.003, mid + Vector((0, 0, 0.0027)))
            )
            faces.extend(
                [
                    (i, i + 1, i + 4),
                    (i + 1, i + 2, i + 4),
                    (i + 2, i + 3, i + 4),
                    (i + 3, i, i + 4),
                ]
            )
    mesh("Savory leaves", vertices, faces, rng.choice([sage, leaves]))


def work_details():
    for j in range(3):
        base = (1.034 + uniform(-0.012, 0.017), -0.422 - j * 0.029, 0.696)
        stone("Clove", base, (0.013, 0.01, 0.013), garlic, 0.084, 3, True)
    for s in (-1, 1):
        for i in range(3):
            x = s * (0.59 + i * 0.163)
            y = -0.882
            r = uniform(0.05, 0.075)
            h = uniform(0.093, 0.167)
            vessel(x, y, 0.684, r, h, [ceramic, cream, ceramic][i])
            if i == 1:
                for j in range(10):
                    herb(
                        x,
                        y,
                        0.684 + h * 0.93,
                        j * 0.61,
                        uniform(0.108, 0.226),
                        uniform(0.85, 2.8),
                    )
            elif i == 0:
                rod(
                    "Stopper",
                    (x, y, 0.684 + h - 0.009),
                    (x, y, 0.684 + h + 0.015),
                    r * 0.395,
                    board,
                )
    for x in (0.48, -0.55):
        for i in range(4):
            bowl(x, -0.6, 0.221 + i * 0.024, 0.094, ceramic)
    for x in (-0.876, 0.882):
        vessel(x, -0.608, 0.221, 0.111, 0.253, cream)
    for i in range(7):
        herb(
            0.937 - i * 0.03,
            -0.43 + uniform(-0.01, 0.009),
            0.716,
            pi + 0.068 * i,
            0.111 - i * 0.004,
        )
    for i in range(2):
        herb(0.75 - i * 0.024, -0.578, 0.716, pi + 0.037 * i, 0.108)
    for j in range(45):
        x = uniform(0.503, 0.989)
        y = uniform(-0.769, -0.422)
        if all(
            abs(x - a) > 0.055 or abs(y - b) > 0.079
            for a, b in [
                (0.535, -0.51),
                (0.719, -0.514),
                (0.9, -0.515),
                (0.625, -0.696),
                (0.834, -0.698),
            ]
        ):
            stone(
                "Peppercorn", (x, y, 0.7162), (0.0023, 0.0024, 0.0024), pepper, 0.29, 2
            )
    for j in range(95):
        x = uniform(0.49, 0.998)
        y = uniform(-0.779, -0.424)
        if any(
            abs(x - a) < 0.048 and abs(y - b) < 0.076
            for a, b in [
                (0.535, -0.51),
                (0.719, -0.514),
                (0.9, -0.515),
                (0.625, -0.696),
                (0.834, -0.698),
            ]
        ):
            continue
        r = uniform(0.00065, 0.0018)
        stone(
            "Seasoning",
            (x, y, 0.714 + r * 0.47),
            (r, r, r),
            rng.choice([pepper, salt, salt]),
            0.3,
            1,
        )
    for i, m in enumerate([pepper, salt]):
        x, y = 1.051, -0.558 - i * 0.117
        bowl(x, y, 0.684, 0.049, ceramic)
        stone("Spice", (x, y, 0.704), (0.039, 0.039, 0.016), m, 0.061, 3)
        for j in range(190):
            a = uniform(0, pi * 2)
            rad = uniform(0.003, 0.037)
            stone(
                "Spice",
                (x + cos(a) * rad, y + sin(a) * rad, 0.72 - 0.009 * (rad / 0.037) ** 2),
                (0.0028, 0.0028, 0.0027),
                m,
                0.19,
                2,
            )
    for i in range(3):
        candlelight(-0.29 + i * 0.052, -0.88, 1.285, [0.098, 0.067, 0.126][i])
    vessel(0.243, -0.902, 1.286, 0.084, 0.132, ceramic)
    for i in range(12):
        herb(0.243, -0.902, 1.407, i * 0.58, uniform(0.17, 0.27), uniform(1.2, 3.1))


def architecture():
    # Snow-season light comes through the two open timber bays.
    outside()
    box("Flue interior", (0, -1.103, 1.8), (0.721, 0.27, 1.3), black)
    box("Mortar", (0, -0.91, 0.91), (0.819, 0.13, 0.691), black)
    box("Sheathing", (0, -1.301, 0.475), (7, 0.021, 0.95), wood)
    for side in (-1, 1):
        box("Wall backing", (side * 2.99, 0.09, 1.35), (0.02, 3.08, 2.7), wood)
    for j in range(6):
        box(
            "Weatherboard",
            (0, -1.256, 0.077 + j * 0.149),
            (7, 0.074, 0.146),
            plank,
            0.006,
        )
    box("Deep sill", (0, -1.214, 0.936), (7, 0.248, 0.091), wood, 0.007)
    for x in (-2.76, -1.308, -0.484, 0.484, 1.308, 2.76):
        box("Post", (x, -1.19, 1.45), (0.142, 0.155, 2.90), wood, 0.01)
        for t in (0.2, 0.892, 1.953, 2.25):
            box("Post strap", (x, -1.19, t), (0.156, 0.17, 0.04), iron, 0.002)
            rod("Wedge", (x, -1.105, t), (x, -1.094, t), 0.007, brass, 8, 0.001)
        for j in range(11):
            ring((x, -1.19, 1.05 + 0.009 * j), 0.107, 0.108, 0.005, rope)
    for x in (-2.93, 2.93):
        for j in range(18):
            box(
                "Side wall",
                (x, 0.09, 0.076 + j * 0.149),
                (0.09, 3.05, 0.146),
                plank,
                0.005,
            )
        for y in (-1.079, 0.23, 1.27):
            box("Corner post", (x * 0.95, y, 1.35), (0.174, 0.149, 2.7), wood, 0.007)
    for i in range(15):
        box("Flue", (0, -1.104, 1.36 + i * 0.129), (0.747, 0.315, 0.13), granite, 0.011)
    box("Hood footing", (0, -1.045, 1.307), (0.75, 0.218, 0.052), granite, 0.003)
    for i in range(9):
        box(
            "Flue bond",
            (-0.18 * (-1) ** i, -0.945, 1.37 + i * 0.128),
            (0.006, 0.006, 0.122),
            ash,
            0.001,
        )
    box("Lintel beam", (0, -1.17, 2.086), (7, 0.226, 0.195), wood, 0.01)
    for x in (-1.308, 1.308):
        for s in (-1, 1):
            beam(
                "Knee brace",
                (x, -1.175, 1.56),
                (x + s * 0.54, -1.175, 2.044),
                0.094,
                0.104,
                wood,
                0.006,
            )
    for x in (-0.868, 0.868, 2.1, -2.1):
        box("Mullion", (x, -1.24, 1.498), (0.035, 0.045, 1.034), wood)
    for x in (-1.82, 1.82):
        for j in range(2):
            box(
                "Outer slats",
                (x, -1.185, 1.067 + j * 0.177),
                (0.86, 0.074, 0.172),
                wood,
            )
    for i in range(9):
        box("Rafter", ((i - 4) * 0.7, 0.21, 2.52), (0.134, 3.42, 0.214), wood)
    box("Ceiling", (0, 0.2, 2.65), (7, 3.48, 0.12), plank)
    cask(1.474, -0.829, 0, 0.289, 0.823)
    cask(1.91, -0.461, 0, 0.218, 0.554)
    cask(-1.46, -0.763, 0, 0.247, 0.671)
    lantern(1.457, -0.836, 0.82)
    lantern(-1.458, -0.732, 0.671)
    for side in (1, -1):
        for j in range(3):
            x = side * (0.61 + j * 0.234)
            angle = pi / 2 + uniform(-0.1, 0.1)
            z = 1.87 - uniform(0.02, 0.23)
            chain(x, -1.036, 1.979, round((1.956 - z) / 0.03))
            ring((x, -1.036, z), 0.023, 0.027, 0.004, iron, (pi / 2, 0, 0))
            if j < 2:
                h = uniform(0.134, 0.179)
                end = z - h
                box(
                    "Pan handle", (x, -1.036, z - h / 2), (0.027, 0.013, h), iron, 0.004
                )
                lathe(
                    "Copper pan",
                    (x, -1.037, end - 0.105),
                    [
                        (0.076, 0),
                        (0.104, 0.011),
                        (0.118, 0.048),
                        (0.115, 0.055),
                        (0.109, 0.054),
                        (0.09, 0.019),
                        (0.07, 0.016),
                    ],
                    copper,
                    49,
                ).rotation_euler[0] = angle
                ring((x, -1.037, end - 0.105), 0.085, 0.085, 0.005, iron, (angle, 0, 0))
            else:
                for k in range(20):
                    herb(
                        x + uniform(-0.02, 0.02),
                        -1.02,
                        z,
                        k * 1.31,
                        uniform(0.143, 0.29),
                        -uniform(1.9, 5),
                    )
    for i in range(5):
        x = 1.64 + i * 0.144
        vessel(
            x,
            -1.103,
            1.325,
            uniform(0.048, 0.094),
            uniform(0.155, 0.297),
            rng.choice([ceramic, cream]),
        )
    box("Side shelf", (1.966, -1.113, 1.283), (1.17, 0.25, 0.08), plank, 0.008)
    work_details()
