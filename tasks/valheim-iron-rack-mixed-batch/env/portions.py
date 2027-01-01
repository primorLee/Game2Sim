"""Produce a continuous, marbled surface on each simulated cut of meat."""

import math
import random
from math import cos, pi, sin

from visuals import (
    ash,
    bump,
    gradient,
    link,
    material,
    mesh,
    node,
    noise,
    shader,
    tube,
)


def meat_surface(name, seed, roasted):
    mat = material(name, (0.32, 0.036, 0.017), 0.435)
    bs = shader(mat)
    bs.inputs["Subsurface Weight"].default_value = 0.22
    bs.inputs["Subsurface Scale"].default_value = 0.003
    v = node(mat, "TexCoord").outputs["Object"]
    mapping = node(mat, "Mapping")
    mapping.inputs["Scale"].default_value = (1.3, 0.83, 2.0)
    mapping.inputs["Location"].default_value = (0.336 * seed, 1.72 * seed, 0.19 * seed)
    link(mat, v, mapping.inputs[0])
    xyz = mapping.outputs[0]
    fibers = noise(mat, 57, 6, 0.35, xyz)
    if roasted:
        colors = [
            (0.021, 0.005, 0.001),
            (0.112, 0.027, 0.006),
            (0.24, 0.076, 0.023),
            (0.48, 0.185, 0.05),
        ]
    elif "boar" in name:
        colors = [
            (0.126, 0.014, 0.011),
            (0.326, 0.037, 0.022),
            (0.516, 0.098, 0.054),
            (0.86, 0.35, 0.22),
        ]
    else:
        colors = [
            (0.04, 0.0018, 0.004),
            (0.163, 0.008, 0.009),
            (0.326, 0.031, 0.023),
            (0.67, 0.204, 0.113),
        ]
    red = gradient(
        mat,
        fibers,
        [(0.26, colors[0]), (0.49, colors[1]), (0.62, colors[2]), (0.76, colors[3])],
    )
    # Narrow muscle seams follow the grain, branching into the cream fat cap.
    seams = gradient(
        mat,
        noise(mat, 27, 3, 0.41, xyz),
        [
            (0.448, (0,) * 3),
            (0.477, (0.53,) * 3),
            (0.488, (0.15,) * 3),
            (0.5, (0,) * 3),
        ],
    )
    position = node(mat, "SeparateXYZ")
    link(mat, v, position.inputs[0])
    band = node(mat, "Math")
    band.operation = "MULTIPLY_ADD"
    link(mat, noise(mat, 23, 4, 0.18, xyz), band.inputs[0])
    band.inputs[1].default_value = 0.035
    slope = node(mat, "Math")
    slope.operation = "MULTIPLY_ADD"
    slope.inputs[1].default_value = 0.25 if seed % 2 == 0 else -0.34
    link(mat, position.outputs[0], slope.inputs[0])
    link(mat, position.outputs[1], slope.inputs[2])
    link(mat, slope.outputs[0], band.inputs[2])
    cap = gradient(mat, band.outputs[0], [(0.073, (0,) * 3), (0.076, (1,) * 3)])
    mix = node(mat, "Math")
    mix.operation = "MAXIMUM"
    link(mat, seams, mix.inputs[0])
    link(mat, cap, mix.inputs[1])
    fat = gradient(
        mat,
        noise(mat, 79, 4, 0, xyz),
        [(0.23, (0.32, 0.121, 0.074)), (0.75, (0.93, 0.66, 0.47))],
    )
    surface = node(mat, "MixRGB")
    link(mat, mix.outputs[0], surface.inputs[0])
    link(mat, red, surface.inputs[1])
    link(mat, fat, surface.inputs[2])
    link(mat, red if roasted else surface.outputs[0], bs.inputs["Base Color"])
    bump(mat, noise(mat, 362, 3, 0.15, xyz), 0.53, 0.002)
    return mat


def cut(name, seed, roasted=False):
    rand = random.Random(seed + 15)
    phase = rand.uniform(0.2, 6)
    verts = []
    faces = []
    n = 120
    sections = [
        (-0.031, 0.72),
        (-0.0308, 0.86),
        (-0.029, 0.932),
        (-0.026, 0.977),
        (-0.02, 0.995),
        (-0.011, 1),
        (0.001, 1),
        (0.013, 1),
        (0.021, 0.981),
        (0.026, 0.944),
        (0.029, 0.870),
        (0.0305, 0.78),
    ]
    sections += [(0.031, 0.75 - 0.03 * i) for i in range(25)]

    def signed(x):
        return math.copysign(abs(x) ** 0.85, x)

    for i, (z, scale) in enumerate(sections):
        for j in range(n):
            a = j * 2 * pi / n
            wobble = (
                0.05 * sin(3 * a + phase)
                + 0.036 * sin(5 * a + phase * 2)
                + 0.02 * sin(9 * a + 0.5)
                + 0.009 * sin(14 * a)
            )
            x = 0.038 * scale * signed(cos(a)) * (1 + wobble + 0.065 * sin(a))
            y = 0.064 * scale * signed(sin(a)) * (1 + wobble * 0.93)
            dz = (
                0
                if i <= 2
                else 0.0016
                * (sin(x * 194 + phase) * cos(y * 112) + 0.42 * sin(y * 319 + x * 119))
            )
            verts.append((x, y, z + dz))
            if i:
                p = (i - 1) * n + j
                q = (i - 1) * n + (j + 1) % n
                faces.append((p, q, q + n, p + n))
    faces.extend(
        [tuple(range(n - 1, -1, -1)), tuple(range(len(verts) - n, len(verts)))]
    )
    o = mesh(name, verts, faces, meat_surface(name, seed, roasted), True)
    if roasted:
        for i in range(-2, 3):
            stripe = tube(
                "Sear",
                [
                    (x * 0.005, 0.016 * i + 0.0025 * x, 0.031 + 0.0004 * sin(x + i))
                    for x in range(-5, 6)
                ],
                0.00155,
                ash,
            )
            stripe.parent = o
    return o
