"""Procedural materials and trim. All lengths are in metres."""

import numpy as np

BRASS = ".88 .61 .28"
IRON = ".12 .16 .19"
MILK = ".88 .86 .75"


def trim(x, y, z, a, b, c, color, rot=0):
    return (
        f'<geom type="box" pos="{x} {y} {z}" size="{a} {b} {c}" euler="0 0 {rot}" '
        f'rgba="{color} 1" mass="0" contype="0" conaffinity="0"/>'
    )


def bolt(x, y, z, r, color):
    return f'<geom type="cylinder" pos="{x} {y} {z}" size="{r} .0007" rgba="{color} 1" mass="0" contype="0" conaffinity="0"/>'


def textures(model):
    """Paint only MuJoCo texture buffers, identically for both observation and replay."""
    rng = np.random.default_rng(71)
    for name in ("oak", "felt", "cloth"):
        tex = model.texture(name)
        i = tex.id
        w, h = int(model.tex_width[i]), int(model.tex_height[i])
        start = int(model.tex_adr[i])
        y, x = np.mgrid[0:h, 0:w]
        if name == "oak":
            grain = y + 0.45 * np.sin(0.081 * x) + 2.6 * np.sin(0.024 * x + 0.024 * y)
            noise = (
                8 * np.sin(1.2 * grain)
                + 4 * np.sin(4 * grain)
                + rng.normal(0, 3, (h, w))
                + 12 * np.sin(0.094 * grain)
                + rng.normal(0, 6, (h, 1))
            )
            t = np.array([144, 88, 53]) + noise[..., None] * [1.0, 0.78, 0.56]
        else:
            t = (
                233
                + rng.normal(0, 6, (h, w, 1))
                + 6 * np.sin(x * 2.9 + y * 1.5)[..., None]
            )
            t = np.repeat(t, 3, axis=2)
        model.tex_data[start : start + w * h * 3] = (
            np.clip(t, 0, 255).astype("uint8").ravel()
        )


ASSETS = """
<asset>
  <texture name="oak" type="2d" builtin="flat" width="512" height="512"/>
  <texture name="felt" type="2d" builtin="flat" width="256" height="256"/>
  <texture name="cloth" type="2d" builtin="flat" width="128" height="128"/>
  <material name="wood" texture="oak" specular=".18" shininess=".32"/>
  <material name="mat" texture="felt" specular=".05" shininess=".08" rgba=".11 .29 .27 1"/>
  <material name="cloth" texture="cloth" specular=".11" shininess=".15"/>
</asset>"""


def worktop(centers, target):
    pieces = []
    for x in centers:
        for y in (0.115, target):
            pieces.append(
                f'<geom type="box" pos="{x} {y} .00012" size=".055 .096 .00012" material="mat" contype="0" conaffinity="0" mass="0"/>'
            )
            tint = BRASS if y < 0 else ".47 .58 .50"
            for sign in (-1, 1):
                pieces.append(
                    trim(x + sign * 0.050, y, 0.00034, 0.00055, 0.088, 0.00008, tint)
                )
                pieces.append(
                    trim(x, y + sign * 0.088, 0.00034, 0.05, 0.00055, 0.00008, tint)
                )
            if y < 0:
                pieces.append(
                    trim(x, y - 0.087, 0.00052, 0.004, 0.004, 0.0001, BRASS, 45)
                )
    for x in [-0.36 + i * 0.12 for i in range(7)]:
        pieces.append(
            f'<geom name="fin{round((x + 0.36) / 0.12)}" type="box" pos="{x} {target} .0025" size=".002 .094 .0025" rgba=".50 .31 .15 1"/>'
        )
    for sign in (-1, 1):
        pieces.append(trim(sign * 0.38, 0, 0.0002, 0.0014, 0.222, 0.0002, BRASS))
        pieces.append(trim(0, sign * 0.222, 0.0002, 0.38, 0.0014, 0.0002, BRASS))
        for j in (-1, 1):
            pieces.append(bolt(sign * 0.39, j * 0.218, 0.0008, 0.003, BRASS))
            pieces.append(
                f'<geom type="box" pos="{sign * 0.368} {j * 0.199} -.185" size=".019 .019 .155" material="wood"/>'
            )
    pieces.append(trim(0, 0, 0.0002, 0.38, 0.001, 0.0002, BRASS))
    return "".join(pieces)


def binding(w, h, light):
    label = ".16 .12 .12" if light > 2 else ".13 .12 .11"
    foil = BRASS if light < 4 else ".41 .22 .10"
    a = trim(0, h * 0.28, 0.01521, w * 0.79, 0.012, 0.0002, label)
    for j in (-1, 1):
        a += trim(0, j * (h - 0.008), 0.01524, w * 0.95, 0.0013, 0.00024, foil)
        a += trim(0, j * (h - 0.012), 0.01524, w * 0.95, 0.00045, 0.00024, foil)
        a += trim(0, h * 0.28 + j * 0.0098, 0.0155, w * 0.7, 0.0004, 0.00007, BRASS)
        a += trim(0, j * (h + 0.00012), -0.0004, w - 0.002, 0.00012, 0.013, MILK)
        for z in (-0.009, -0.006, 0.004, 0.009):
            a += trim(
                0, j * (h + 0.0003), z, w - 0.002, 0.00005, 0.00016, ".61 .49 .34"
            )
    for k in (-1, 0, 1):
        a += trim(
            0,
            h * 0.28 + 0.0036 * k,
            0.01555,
            w * (0.32 if k == 0 else 0.49),
            0.00053,
            0.00009,
            ".98 .87 .62",
        )
    a += trim(0, -h * 0.31, 0.01522, 0.004, 0.004, 0.00018, foil, 45)
    a += bolt(0, -h * 0.31, 0.0156, 0.0016, label)
    return a


def housing():
    s = trim(0, 0, 0.061, 0.047, 0.019, 0.0012, MILK)
    s += trim(0, -0.0213, 0.052, 0.032, 0.0006, 0.0053, IRON)
    s += trim(0, -0.022, 0.052, 0.01, 0.00035, 0.0016, ".13 .89 .72")
    for i in (-1, 1):
        s += bolt(i * 0.04, 0, 0.0623, 0.003, IRON)
        s += trim(i * 0.014, 0, 0.152, 0.001, 0.008, 0.092, ".61 .68 .71")
    return s


def mast():
    s = trim(0, 0.331, 0.015, 0.018, 0.0012, 0.219, IRON)
    for i in (-1, 1):
        s += trim(0.021 * i, 0.331, 0.015, 0.003, 0.0012, 0.219, ".7 .78 .8")
        s += trim(i * 0.075, 0.36, -0.235, 0.021, 0.06, 0.002, BRASS)
    return s


def equipment():
    parts = trim(0, 0.36, -0.23, 0.054, 0.055, 0.007, IRON)
    parts += trim(0, 0.36, 0.238, 0.034, 0.032, 0.004, IRON)
    for i in (-1, 1):
        parts += trim(i * 0.028, 0.36, 0.257, 0.009, 0.033, 0.020, ".70 .73 .70")
        parts += bolt(i * 0.028, 0.36, 0.277, 0.004, IRON)
        parts += trim(i * 0.044, 0.275, -0.26, 0.022, 0.001, 0.006, ".98 .72 .32")
        parts += trim(i * 0.100, 0.354, -0.265, 0.001, 0.047, 0.022, IRON)
        for j in range(7):
            parts += trim(
                i * 0.102, 0.324 + 0.01 * j, -0.265, 0.0008, 0.002, 0.015, ".32 .38 .39"
            )
    parts += bolt(-0.075, 0.36, -0.231, 0.018, ".94 .63 .15")
    parts += bolt(-0.075, 0.36, -0.229, 0.012, ".78 .11 .07")
    return parts


def floor_lines():
    return "".join(
        trim(i * 0.4, 0, -0.3399, 0.001, 3.9, 0.00008, ".14 .19 .21")
        + trim(0, i * 0.4, -0.3399, 3.9, 0.001, 0.00008, ".14 .19 .21")
        for i in range(-9, 10)
    )
