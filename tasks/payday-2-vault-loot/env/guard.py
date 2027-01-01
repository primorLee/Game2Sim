"""A uniformed night watchman. Every boot, knee and sleeve follows its PhysX link."""

import itertools
from math import cos, pi, sin, tau

import numpy as np

from env.hardware import swept
from env.materials import (
    BLACK,
    BRASS,
    CARBON,
    CHROME,
    DARK,
    PAPER,
    RUBBER,
    SATIN,
    Parts,
)
from env.paint import paint
from env.shapes import tube
from env.stuff import ROOT, real

NAVY = real("denim_fabric", "232f42", rough=0.81, wide=0.275, bump=0.38)
SHIRT = real("rough_linen", "394963", rough=0.77, wide=0.44, bump=0.65)
VEST = real("rough_linen", "1a222d", rough=0.77, wide=0.39, bump=0.55)
LEATHER = real("leather_white", "242529", rough=0.46, wide=0.15, bump=0.51)
SKIN = paint("b57e61", rough=0.62)
HAIR = paint("34251f", rough=0.83)
PATCH = paint("d0be82", rough=0.56)
TORCH_DIR = np.array([cos(0.622), 0, -sin(0.622)])
TORCH = np.array([0.239, 0.013, -0.226])
TIP = TORCH + TORCH_DIR * 0.190


def garment(rows, n=32, wrinkled=0.002):
    a = np.arange(n) * tau / n
    rings = []
    for i, (z, x, rx, ry) in enumerate(rows):
        r = wrinkled * (np.sin(a * 7 + z * 9) + 0.72 * np.sin(a * 13 + 2.7 * i))
        rings.append(np.column_stack([x + (rx + r) * np.cos(a), (ry + r) * np.sin(a), z + r * 0.3]))
    return swept(rings)


def head():
    """Face and neck only, cropped from MakeHuman's CC0 core base mesh."""
    v, faces = [], []
    body = False
    with (ROOT / "human/base.obj").open(encoding="utf-8") as source:
        for row in source:
            if row.startswith("v "):
                a, b, c = map(float, row.split()[1:4])
                v.append(((c - 0.58) * 0.104, a * 0.107, 1.626 + (b - 7.284) * 0.106))
            elif row.startswith("g "):
                body = row.strip() == "g body"
            elif body and row.startswith("f "):
                ids = [int(f.split("/")[0]) - 1 for f in row.split()[1:]]
                if min(v[i][2] for i in ids) > 1.458 and max(abs(v[i][1]) for i in ids) < 0.097:
                    faces.extend((ids[0], b, c) for b, c in itertools.pairwise(ids[1:]))
    used, ind = np.unique(faces, return_inverse=True)
    return np.array(v)[used], ind.reshape(-1, 3)


def uniform():
    p = Parts()
    p.add(SKIN, head())
    p.globe(SKIN, (0, 0, 1.49), (0.071, 0.073, 0.093))
    p.globe(HAIR, (-0.036, 0, 1.668), (0.065, 0.083, 0.093))
    for s in (-1, 1):
        p.globe(PAPER, (0.069, 0.033 * s, 1.626), (0.014, 0.014, 0.014))
        p.globe(HAIR, (0.082, 0.033 * s, 1.626), (0.003, 0.006, 0.006))
        p.line(
            HAIR, [(0.091, 0.016 * s, 1.639), (0.088, 0.033 * s, 1.644), (0.075, 0.052 * s, 1.642)], 0.0033, 0.009
        )
        p.line(
            HAIR, [(-0.032, 0.077 * s, 1.662), (0.012, 0.076 * s, 1.645), (0.015, 0.074 * s, 1.616)], 0.008, 0.013
        )
    p.line(paint("714236"), [(0.097, -0.020, 1.550), (0.103, 0, 1.550), (0.097, 0.020, 1.55)], 0.0026, 0.009)
    # Cap and embroidered service badge.
    p.add(
        NAVY,
        garment(
            [
                (1.664, -0.004, 0.109, 0.091),
                (1.697, 0, 0.112, 0.093),
                (1.741, 0.002, 0.100, 0.088),
                (1.765, -0.005, 0.067, 0.072),
                (1.777, 0, 0.005, 0.005),
            ],
            40,
            0.001,
        ),
    )
    p.globe(NAVY, (0.102, 0, 1.663), (0.078, 0.088, 0.007), lean=0.115)
    p.globe(LEATHER, (0.106, 0, 1.659), (0.078, 0.086, 0.004), lean=0.115)
    p.label("SECURITY", (0.113, 0, 1.709), 0.013, PATCH, pi / 2)
    p.add(NAVY, garment([(0.839, 0, 0.115, 0.179), (0.91, -0.007, 0.137, 0.188), (1.025, 0, 0.12, 0.172)]))
    p.add(
        SHIRT,
        garment(
            [
                (0.985, 0, 0.116, 0.167),
                (1.08, 0, 0.126, 0.174),
                (1.128, 0, 0.121, 0.176),
                (1.28, 0, 0.136, 0.210),
                (1.414, 0, 0.123, 0.232),
                (1.474, -0.008, 0.103, 0.194),
                (1.503, 0, 0.081, 0.086),
            ]
        ),
    )
    p.add(
        VEST,
        garment(
            [
                (1.06, 0, 0.135, 0.183),
                (1.109, 0, 0.145, 0.19),
                (1.28, 0, 0.148, 0.215),
                (1.382, 0, 0.142, 0.213),
                (1.414, 0, 0.128, 0.186),
            ],
            40,
        ),
    )
    p.add(LEATHER, garment([(0.972, 0, 0.147, 0.196), (1.035, 0, 0.146, 0.196)], 40, 0))
    p.box(SATIN, (0.144, 0, 1.005), (0.008, 0.039, 0.025), 0.006)
    p.box(BLACK, (0.153, 0, 1.005), (0.003, 0.022, 0.016))
    for s in (-1, 1):
        p.line(
            NAVY, [(0.133, s * 0.045, 1.385), (0.061, s * 0.068, 1.477), (-0.068, s * 0.052, 1.506)], 0.023, 0.03
        )
        p.box(LEATHER, (0, s * 0.194, 1.00), (0.058, 0.033, 0.062), 0.013)
        p.box(RUBBER, (0, s * 0.21, 1.025), (0.058, 0.023, 0.026), 0.008)
        p.box(VEST, (0.118, s * 0.082, 1.209), (0.030, 0.064, 0.068), 0.012)
        p.box(NAVY, (0.144, s * 0.082, 1.25), (0.008, 0.064, 0.023), 0.006)
        p.box(VEST, (0, s * 0.150, 1.455), (0.091, 0.04, 0.031), 0.015, roll=-s * 0.17)
        p.globe(BRASS, (0.04, s * 0.137, 1.484), (0.008, 0.008, 0.005))
        for i in range(3):
            p.box(CARBON, (0.14 * s, 0, 1.111 + 0.025 * i), (0.006, 0.085, 0.006))
    p.box(BLACK, (0.137, 0, 1.335), (0.012, 0.094, 0.03), 0.004)
    p.label("SECURITY", (0.150, 0, 1.335), 0.028, PAPER, pi / 2)
    p.box(BLACK, (-0.137, 0, 1.336), (0.014, 0.145, 0.048), 0.007)
    p.label("SECURITY", (-0.152, 0, 1.335), 0.044, PAPER, -pi / 2)
    p.globe(BRASS, (0.125, 0.115, 1.401), (0.008, 0.025, 0.031))
    p.box(CARBON, (0.116, -0.126, 1.386), (0.021, 0.029, 0.050), 0.006)
    p.disc(BLACK, (0.113, -0.138, 1.48), 0.004, 0.05)
    for i in range(5):
        p.box(DARK, (0.138, -0.126, 1.372 + 0.008 * i), (0.002, 0.022, 0.002))
    return p.done()


def leg(s):
    thigh = Parts()
    thigh.add(
        NAVY,
        garment(
            [
                (-0.45, 0, 0.068, 0.074),
                (-0.405, 0.009, 0.083, 0.082),
                (-0.362, 0.005, 0.079, 0.077),
                (-0.29, 0, 0.093, 0.088),
                (-0.16, 0, 0.103, 0.09),
                (-0.057, 0, 0.124, 0.096),
                (0.03, 0, 0.114, 0.091),
            ]
        ),
    )
    thigh.box(NAVY, (-0.01, s * 0.082, -0.211), (0.064, 0.018, 0.074), 0.013)
    thigh.box(VEST, (-0.01, s * 0.099, -0.164), (0.064, 0.006, 0.023), 0.004)
    shin = Parts()
    shin.add(
        NAVY,
        garment(
            [
                (-0.419, -0.008, 0.072, 0.066),
                (-0.392, 0, 0.073, 0.067),
                (-0.38, 0, 0.064, 0.065),
                (-0.339, 0, 0.068, 0.060),
                (-0.221, -0.007, 0.074, 0.063),
                (-0.154, -0.017, 0.076, 0.068),
                (-0.09, 0, 0.075, 0.069),
                (-0.045, -0.003, 0.079, 0.077),
                (-0.03, 0.007, 0.073, 0.068),
                (0.008, 0, 0.078, 0.074),
                (0.043, 0.005, 0.068, 0.073),
            ],
            wrinkled=0.003,
        ),
    )
    boot = Parts()
    boot.box(RUBBER, (0.053, 0, -0.073), (0.134, 0.061, 0.012), 0.055)
    boot.box(LEATHER, (0.054, 0, -0.039), (0.128, 0.058, 0.032), 0.054)
    boot.globe(LEATHER, (0.024, 0, -0.002), (0.09, 0.06, 0.071))
    for j in range(5):
        boot.line(
            BLACK,
            [(0.054 + j * 0.011, -0.027, 0.051 - 0.010 * j), (0.060 + j * 0.011, 0.027, 0.048 - 0.010 * j)],
            0.003,
        )
    return thigh.done(), shin.done(), boot.done()


def sleeve(s):
    p = Parts()
    p.add(
        SHIRT,
        garment(
            [
                (-0.319, 0, 0.057, 0.057),
                (-0.276, 0, 0.066, 0.07),
                (-0.184, 0, 0.067, 0.072),
                (-0.122, 0, 0.079, 0.081),
                (-0.045, 0, 0.084, 0.085),
                (0.018, 0, 0.069, 0.071),
                (0.045, 0, 0.036, 0.041),
            ]
        ),
    )
    p.box(VEST, (0, s * 0.076, -0.11), (0.046, 0.007, 0.05), 0.006)
    p.globe(PATCH, (0, s * 0.083, -0.11), (0.032, 0.003, 0.036))
    if s > 0:
        p.add(
            SHIRT,
            tube(
                [(0, 0, -0.28), (0.008, 0, -0.33), (0.037, 0, -0.443), (0.057, 0, -0.542)],
                [0.063, 0.066, 0.058, 0.049],
                24,
            ),
        )
        p.disc(NAVY, (0.057, 0, -0.531), 0.052, 0.026)
        p.globe(LEATHER, (0.064, 0, -0.596), (0.052, 0.041, 0.076))
        for j in range(4):
            p.globe(LEATHER, (0.027 + 0.022 * j, 0, -0.65), (0.015, 0.025, 0.031))
    else:
        p.add(
            SHIRT,
            tube(
                [(0, 0, -0.264), (0.037, 0, -0.302), (0.107, 0, -0.285), (0.206, 0, -0.241)],
                [0.064, 0.064, 0.060, 0.048],
                24,
            ),
        )
        p.disc(NAVY, (0.182, 0, -0.251), 0.052, 0.023, axis=(1, 0, 0.42))
        p.globe(LEATHER, TORCH, (0.059, 0.050, 0.056))
        for j in range(4):
            p.globe(LEATHER, TORCH + TORCH_DIR * (j * 0.019 - 0.025) + (0, -0.039, 0), (0.016, 0.019, 0.022))
        p.disc(RUBBER, TORCH, 0.026, 0.128, axis=TORCH_DIR)
        for t, r, h, mat in [
            (0.082, 0.041, 0.021, DARK),
            (0.116, 0.047, 0.021, BLACK),
            (0.142, 0.046, 0.007, CHROME),
            (0.15, 0.039, 0.004, paint("fffae1", glow=12)),
        ]:
            p.disc(mat, TORCH + t * TORCH_DIR, r, h, axis=TORCH_DIR)
        for t in (0.072, 0.084, 0.095, 0.106):
            p.rim(CARBON, TORCH + t * TORCH_DIR, 0.044, 0.003, axis=TORCH_DIR)
    return p.done()


def mount(draw, root):
    from pxr import UsdLux

    from env.cameras import looking
    from env.turns import quat_of

    draw.model(root + "/guard/uniform", uniform())
    for side, s in (("l", 1), ("r", -1)):
        for part, model in zip(("hip", "knee", "ankle"), leg(s)):
            draw.model(f"{root}/{part}_{side}/uniform", model)
        draw.model(f"{root}/shoulder_{side}/uniform", sleeve(s))
    torch = root + "/shoulder_r/spot"
    draw.lamp(torch, TIP, 0.025, (1.0, 0.94, 0.82), 69_000_000.0)
    shape = UsdLux.ShapingAPI.Apply(draw.prim(torch))
    shape.CreateShapingConeAngleAttr(17.5)
    shape.CreateShapingConeSoftnessAttr(0.245)
    draw.place(torch, TIP, quat_of(looking(TIP, TIP + TORCH_DIR)))
