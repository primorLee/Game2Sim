"""Arch, clinker brick, flue, bellows grate and a physical ore feed."""

import numpy as np

from .layout import FIRE
from .pipeline.flame import Coals
from .pipeline.hardware import DECK
from .pipeline.joinery import FRONT
from .pipeline.mesh import rot


def furnace(a):
    x, z = FIRE, DECK
    for name, col in (
        ("brick_a", "934932"),
        ("brick_b", "bd6841"),
        ("brick_c", "7f392a"),
        ("brick_d", "cf794b"),
        ("mortar", "3c3232"),
        ("firebrick", "9c563a"),
    ):
        a.finish(name, col, 0.05, 0.95, "rock_wall_02", 0.23, tint_only=True)
    a.finish("rockface", "b8c0cc", 0, 1, "rock_wall_02", 0.44)
    a.finish("pyrite", "f4a842", 0.65, 0.93, "metal_plate", 0.13, tint_only=True)
    a.box("rock", (x, -0.833, z + 0.088), (0.127, 0.247, 0.176), 0.005)
    a.box("iron", (x, -0.725, z + 0.079), (0.128, 0.037, 0.158), 0.003)
    for h in (0.024, 0.061, 0.098, 0.135):
        for s in (-1, 1):
            a.box("edge", (x + s * 0.050, -0.695, z + h), (0.027, 0.040, 0.035), 0.002)
    a.box("ember", (x, -0.704, z + 0.062), (0.084, 0.004, 0.088), 0.002)
    for i in range(5):
        h = z + 0.032 + i * 0.015
        a.box("iron", (x, -0.696, h), (0.103, 0.012, 0.009), 0.0018)
    for h in (0.119, 0.144):
        a.box("brass", (x, -0.692, z + h), (0.124, 0.019, 0.008), 0.002)
    a.box("rockface", (x, -0.866, z + 0.082), (0.309, 0.146, 0.164), 0.008)
    a.box("mortar", (x, -0.941, z + 0.337), (0.312, 0.169, 0.381), 0.006)
    a.box("iron", (x, -0.866, z + 0.157), (0.348, 0.282, 0.033), 0.006)
    a.box("bronze", (x, -0.851, z + 0.178), (0.353, 0.262, 0.014), 0.003)
    a.box("brass", (x, -0.721, z + 0.176), (0.355, 0.007, 0.006), 0.0018)
    # The arch surrounds a recessed grate. Keystone alignment is radial.
    for side in (-1, 1):
        for row in range(4):
            a.box(
                ("brick_b", "brick_a", "brick_c", "brick_d")[row],
                (x + side * 0.132, -0.841, z + 0.197 + row * 0.035),
                (0.062, 0.17, 0.034),
                0.003,
            )
        a.box("brick_a", (x + side * 0.123, -0.834, z + 0.365), (0.081, 0.121, 0.105), 0.004)
        a.box("brick_c", (x + side * 0.145, -0.838, z + 0.417), (0.039, 0.136, 0.041), 0.004)
    for i in range(13):
        angle = (i + 0.5) * np.pi / 13
        v = np.array((np.cos(angle), 0, np.sin(angle)))
        p = (x, -0.803, z + 0.317) + v * 0.132
        a.box(
            ("brick_a", "brick_b", "brick_c", "brick_d")[i % 4],
            p,
            (0.069, 0.102, 0.031),
            0.0029,
            rot(y=-angle),
        )
        a.box(
            "bronze",
            (x, -0.748, z + 0.317) + v * 0.164,
            (0.006, 0.015, 0.040),
            0.0015,
            rot(y=-angle),
        )
        a.cyl("gold", (x, -0.739, z + 0.317) + v * 0.164, 0.0036, 0.0035, n=9, R=FRONT, b=0.001)
    for i in range(4):
        a.box(
            "brick_c", (x + (i - 1.5) * 0.079, -0.825, z + 0.498), (0.078, 0.101, 0.045), 0.004
        )
    for i in range(7):
        a.box("soot", (x, -0.856, z + 0.207 + 0.034 * i), (0.239, 0.011, 0.034), 0.002)
    a.box("soot", (x, -0.864, z + 0.312), (0.247, 0.006, 0.25))
    a.box("iron", (x, -0.855, z + 0.535), (0.364, 0.282, 0.044), 0.007)
    a.box("brass", (x, -0.858, z + 0.561), (0.369, 0.288, 0.009), 0.003)
    a.box("rockface", (x, -0.929, z + 0.83), (0.268, 0.242, 0.545), 0.006)
    for h in (0.614, 0.753, 0.902):
        a.box("iron", (x, -0.929, z + h), (0.277, 0.25, 0.019), 0.004)
        for u in np.linspace(-0.112, 0.112, 5):
            a.cyl("brass", (x + u, -0.802, z + h), 0.005, 0.008, n=8, R=FRONT)
    a.finish("grate", "967669", 0.42, 0.86, "rusty_metal_03", 0.12)
    for u in np.linspace(-0.086, 0.086, 7):
        a.box("grate", (x + u, -0.743, z + 0.211), (0.008, 0.011, 0.069), 0.0013)
    for h in (0.197, 0.237):
        a.box("grate", (x, -0.741, z + h), (0.203, 0.008, 0.009), 0.002)
    for sign in (-1, 1):
        a.cyl(
            "bronze", (x + sign * 0.132, -0.738, z + 0.23), 0.015, 0.006, n=8, b=0.001, R=FRONT
        )
        a.cyl(
            "iron", (x + sign * 0.132, -0.733, z + 0.23), 0.0075, 0.005, n=6, b=0.0012, R=FRONT
        )
        a.cyl(
            "pyrite", (x + sign * 0.132, -0.746, z + 0.23), 0.021, 0.012, n=8, b=0.002, R=FRONT
        )
    return Coals(a, x, -0.804, z + 0.191, 0.187, 0.094, count=21, size=1.39)


def tools(a):
    # A worn overhead rack with tongs, two hammers, a pick and a brass plumb bob.
    a.finish("forged", "dfedfb", 0.52, 0.98, "rusty_metal_03", 0.108)
    a.finish("patina", "67bcb4", 0.22, 0.98, "rusty_metal_03", 0.104, tint_only=True)
    a.finish("umber", "87381f", 0.01, 0.99, "rock_wall_02", 0.178, tint_only=True)
    a.finish("fired", "c26735", 0.04, 0.99, "rock_wall_02", 0.196, tint_only=True)
    a.finish("oxide_rim", "ebc484", 0.33, 0.88, "rusty_metal_03", 0.165)
    a.box("char", (0.282, -0.945, 1.008), (0.446, 0.056, 0.075), 0.007)
    a.box("oak", (0.282, -0.910, 1.008), (0.456, 0.026, 0.064), 0.005)
    for i, x in enumerate((0.108, 0.189, 0.283, 0.367, 0.452)):
        a.cyl("brass", (x, -0.895, 1.008), 0.014, 0.009, n=14, R=FRONT, b=0.002)
        a.cyl("iron", (x, -0.868, 1.008), 0.005, 0.064, n=10, R=FRONT, b=0.001)
        a.ring("gold", (x, -0.845, 0.993), 0.017, 0.0027, FRONT)
        if i in (0, 2, 3):
            a.cyl("wood", (x, -0.847, 0.90), 0.008, 0.172, n=12, b=0.001)
            for z in (0.972, 0.894, 0.862):
                a.cyl("brass", (x, -0.847, z), 0.0093, 0.008, n=12, b=0.001)
            a.box(
                "forged" if i == 0 else "iron", (x, -0.847, 0.824), (0.064, 0.032, 0.035), 0.004
            )
            a.cyl("bronze", (x, -0.829, 0.824), 0.006, 0.006, R=FRONT, b=0.0012, n=10)
            for j in range(7):
                a.ring(
                    "cord" if j % 3 else "leather",
                    (x, -0.847, 0.908 + j * 0.0051),
                    0.0083,
                    0.0021,
                )
            for side in (-1, 1):
                if side == 1 and i == 2:
                    a.rod(
                        "edge",
                        (x + 0.018, -0.847, 0.824),
                        (x + 0.048, -0.847, 0.851),
                        0.013,
                        r2=0.001,
                    )
                else:
                    a.box(
                        "brass" if i == 3 else "steel",
                        (x + side * 0.031, -0.847, 0.824),
                        (0.009, 0.035, 0.036),
                        0.002,
                    )
        elif i == 1:
            for j in (-1, 1):
                a.rod(
                    "iron",
                    (x + j * 0.014, -0.845, 0.984),
                    (x - j * 0.015, -0.845, 0.844),
                    0.004,
                )
                a.rod(
                    "edge",
                    (x - j * 0.015, -0.845, 0.844),
                    (x - j * 0.009, -0.845, 0.805),
                    0.004,
                )
                a.cyl("brass", (x, -0.84, 0.918), 0.007, 0.012, n=8, R=FRONT)
        else:
            a.cyl("cord", (x, -0.847, 0.905), 0.0019, 0.147, n=8)
            a.cyl("gold", (x, -0.847, 0.811), 0.004, 0.049, n=8, r2=0.019, b=0.001)
    for i, x in enumerate((0.055, 0.152, 0.233, 0.333, 0.430)):
        y = -0.761 - 0.033 * (i % 2)
        r = 0.029 + 0.003 * i
        z = DECK
        a.lathe(
            ("fired", "patina", "umber", "fired", "patina")[i],
            (x, y, z),
            [
                (0.77 * r, 0),
                (0.876 * r, 0.003),
                (0.933 * r, 0.008),
                (r, 0.019 + 0.001 * i),
                (0.99 * r, 0.033),
                (0.94 * r, 0.041),
                (0.82 * r, 0.046),
                (0.68 * r, 0.051),
                (0.66 * r, 0.058),
                (0.71 * r, 0.06),
            ],
            n=20,
            caps=True,
        )
        a.cyl("wood" if i % 2 else "bronze", (x, y, z + 0.065), 0.73 * r, 0.012, b=0.002, n=20)
        a.cyl("gold", (x, y, z + 0.072), 0.008, 0.006, b=0.002, n=12)
        a.ring("oxide_rim", (x, y, z + 0.013), 0.978 * r, 0.0018)
        for angle in np.linspace(0, 2 * np.pi, 19)[:-1]:
            c, s = np.cos(angle), np.sin(angle)
            a.box(
                "ivory" if i % 2 else "brass",
                (x + r * c, y + r * s, z + 0.023),
                (0.0016, 0.0045, 0.0045),
                0.0006,
                rot(x=np.pi * 0.25, z=angle),
            )
        a.ring("bronze", (x, y, z + 0.032), 0.99 * r, 0.0015)
