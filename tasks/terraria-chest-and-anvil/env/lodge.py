"""The longhouse set dressing, distant skylight and visible practical lights."""

from math import cos, pi, sin

import bpy
from visuals import (
    DOWNLOADS,
    ash,
    beam,
    black,
    box,
    brass,
    burnished,
    granite,
    iron,
    lathe,
    light,
    link,
    material,
    mesh,
    plank,
    ring,
    rng,
    rod,
    rope,
    scene,
    stone,
    wood,
)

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


def architecture():
    # Snow-season light comes through the two open timber bays.
    outside()
    box("Flue interior", (0, -1.103, 1.8), (0.721, 0.27, 1.3), black)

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
