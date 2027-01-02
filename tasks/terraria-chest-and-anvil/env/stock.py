"""Sculpts for a three-stone charge, tied timber, stamped bars and finished goods."""

from collections import defaultdict

import numpy as np

from .pipeline.joinery import FRONT, SIDE
from .pipeline.mesh import TAU, rot

STAMPS = {
    "Fe": (
        "1111000000",
        "1000000000",
        "1000001110",
        "1110010001",
        "1000011111",
        "1000010000",
        "1000001111",
    ),
    "Pb": (
        "1110010000",
        "1001010000",
        "1001010000",
        "1110011110",
        "1000010001",
        "1000010001",
        "1000011110",
    ),
    "4": ("00100", "01100", "10100", "10100", "11111", "00100", "00100"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
}


def stamp(a, text, color, x, y, z, u):
    """Raised metal punches on the top surface, facing the operator."""
    bits = STAMPS[text]
    for j, line in enumerate(bits):
        i = 0
        while i < len(line):
            if line[i] == "1":
                end = line.find("0", i)
                end = len(line) if end < 0 else end
                a.box(
                    color,
                    (x + (len(line) - i - end) * 0.5 * u, y + (j - 3) * u, z),
                    ((end - i) * u, u, 0.00025),
                )
                i = end
            else:
                i += 1


def ingot(a, name):
    a.frame = name
    fe = name[:2] == "Fe"
    skin = "iron_bar" if fe else "lead_bar"
    edge = "rivet" if fe else "lazuli"
    ink = "iron" if fe else "ivory"
    a.box(skin, (0, 0, -0.004), (0.0479, 0.0659, 0.038), 0.0028)
    a.box(skin, (0, 0, 0.012), (0.045, 0.063, 0.016), 0.0034)
    a.box(edge, (0, 0, 0.019), (0.041, 0.059, 0.0074), 0.003)
    for s in (-1, 1):
        a.box(edge, (0, 0, s * 0.014 - 0.005), (0.0481, 0.066, 0.002), 0.0009)
        for v in (-1, 1):
            a.cyl(
                "rivet" if fe else "brass",
                (s * 0.014, v * 0.023, 0.0228),
                0.00145,
                0.00065,
                n=10,
            )
    a.box(skin, (0, 0, 0.02265), (0.033, 0.033, 0.00045), 0.00016)
    stamp(a, name[:2], ink, 0, 0, 0.02298, 0.00295)
    a.frame = "world"


def nodule(a, xyz, size, phase, seed):
    """Tapered chunks with a fractured ferrous seam and dark weathering."""
    rng = np.random.default_rng(seed)
    count = 16
    base = (np.arange(count) + rng.uniform(-0.24, 0.24, count)) * (TAU / count)
    radii = rng.uniform(0.75, 1.09, count)
    crest = rng.uniform(-0.18, 0.18)
    seam = rng.uniform(0.02, 0.15)
    band = 0.058 + rng.uniform(0, 0.124, count)
    rings = []
    for j, (h, f) in enumerate(((-0.48, 0.55), (-0.22, 1.0), (0.22, 0.94), (0.425, 0.63))):
        t = base + rng.uniform(-0.13, 0.13, count)
        r = radii * f * rng.uniform(0.91, 1.07, count)
        z = h + rng.uniform(-0.075, 0.075, count) + crest * r * np.cos(t)
        rings.append(np.stack([0.5 * r * np.cos(t), 0.5 * r * np.sin(t), z], axis=1))
    ridge = rng.uniform(0.20, 0.79, count)
    for i in (0.0, 1.0):
        part = (ridge + i * band)[:, None]
        vein = rings[1] * (1 - part) + rings[2] * part
        vein[:, :2] *= rng.uniform(0.99, 1.055, (count, 1))
        rings.append(vein)
    v = np.concatenate(
        [rings[i] for i in (0, 1, 4, 5, 2, 3)] + [np.array([[0, 0, -0.5], [crest, seam, 0.55]])]
    )
    v[:, 2] = np.clip(v[:, 2], -0.56, 0.55)
    # Paint separate fracture planes rather than floating extra stones on top.
    groups = defaultdict(list)
    for k in range(count):
        next_k = (k + 1) % count
        for j in range(5):
            i = j * count + k
            p = j * count + next_k
            palette = (
                ("hematite", "magnetite", "limonite", "oxide")
                if j != 2
                else ("iron_flake", "oxide", "quartz", "iron_flake")
            )
            groups[rng.choice(palette)].append((i, p, p + count))
            groups[rng.choice(palette)].append((i, p + count, i + count))
        groups["magnetite"].append((6 * count, next_k, k))
        groups[
            rng.choice(
                (
                    "limonite",
                    "iron_flake",
                    "hematite",
                    "oxide",
                    "oxide",
                    "magnetite",
                    "hematite",
                )
            )
        ].append((6 * count + 1, 5 * count + k, 5 * count + next_k))
    xyz = np.asarray(xyz) * 0.001
    v = v * np.asarray(size) * 0.001
    for material, tri in groups.items():
        a.facets(material, v[np.asarray(tri)], xyz, rot(z=phase))


def charge(a, name):
    a.frame = name
    a.box("bronze", (0, 0, -0.008), (0.0516, 0.0697, 0.0318), 0.003)
    # Replaceable iron cradle, rolled copper lips and a maker's plate.
    for z in (-0.021, 0.006):
        a.box("copper", (0, 0, z), (0.052, 0.070, 0.0046), 0.0012)
    a.box("grog", (0, 0, 0.0083), (0.049, 0.067, 0.001), 0.0003)
    for sign in (-1, 1):
        a.box("bronze", (0.0244 * sign, 0, 0.0093), (0.0032, 0.068, 0.006), 0.0007)
        a.box("gold", (0.0244 * sign, 0, 0.0121), (0.0026, 0.067, 0.0011), 0.0004)
        a.box("bronze", (0, 0.0334 * sign, 0.0093), (0.049, 0.003, 0.006), 0.0007)
        a.box("gold", (0, 0.0334 * sign, 0.0121), (0.050, 0.0026, 0.0011), 0.0004)
        a.box("iron", (0, 0.0346 * sign, -0.006), (0.035, 0.001, 0.018), 0.00045)
        for x in (-0.013, 0.013):
            a.cyl("gold", (x, 0.0351 * sign, -0.006), 0.0019, 0.001, n=9, R=FRONT)
        for y in (-0.020, 0.020):
            a.box("iron", (0.0255 * sign, y, -0.006), (0.001, 0.006, 0.024), 0.0004)
            for z in (-0.014, 0.002):
                a.cyl("rivet", (0.0259 * sign, y, z), 0.0015, 0.0008, n=10, R=SIDE)
    lots = (
        (
            (-11, -18, 15, 21, 26, 15, -0.56),
            (10, -9, 15, 21, 32, 14, 0.25),
            (-10, 14, 15, 20, 29, 16, -0.1),
        ),
        (
            (-4, -18, 15, 30, 22, 13, 0.38),
            (13, 0, 16, 17, 24, 14, -0.26),
            (-11, 11, 15, 21, 36, 16, 0.12),
        ),
        (
            (-12, -14, 15, 19, 32, 15, 0.16),
            (9, -16, 15, 24, 24, 16, -0.2),
            (-5, 13, 15, 23, 28, 14, -0.71),
        ),
    )
    index = int(name[-1]) - 1
    grains = np.random.default_rng(index + 777)
    for _ in range(84):
        size = grains.uniform(0.0005, 0.0020)
        a.stone(
            grains.choice(("grog", "hematite", "magnetite")),
            (*grains.uniform((-0.022, -0.031), (0.022, 0.031)), 0.00887),
            (size * 1.5, size * 1.1, size),
            grains.integers(100000),
            n=5,
        )
    for i, (x, y, z, w, d, h, phase) in enumerate(lots[index]):
        nodule(a, (x, y, z), (w, d, h), phase, 72 + index * 12 + i)
    a.box("gold", (0.013, 0.021, 0.0126), (0.018, 0.022, 0.006), 0.0012)
    a.box("iron", (0.013, 0.021, 0.0157), (0.0165, 0.020, 0.001), 0.0004)
    stamp(a, "3", "wax", 0.013, 0.021, 0.0164, 0.00235)
    a.frame = "world"


def bundle(a, name):
    a.frame = name
    for i, sign in enumerate((-1, 1)):
        for j, layer in enumerate((-1, 1)):
            a.box(
                ("pine", "oak")[(i + j) % 2],
                (sign * 0.01285, 0, layer * 0.0118),
                (0.0255, 0.0718, 0.0234),
                0.00175,
                uv=(i * 0.11, j * 0.122),
            )
            for end in (-1, 1):
                for radius in (0.003, 0.006, 0.0085):
                    a.ring(
                        "bronze",
                        (sign * 0.0128, end * 0.036, layer * 0.0118),
                        radius,
                        0.00031,
                        FRONT,
                        n=13,
                    )
        for y in (-0.020, 0.020):
            a.box("leather", (sign * 0.0257, y, 0), (0.0008, 0.008, 0.044), 0.0003)
            a.box("brass", (0, y, sign * 0.02335), (0.051, 0.008, 0.00125), 0.00042)
            for x in (-0.021, 0.021):
                a.cyl("gold", (x, y, 0.0242), 0.0015, 0.0007, n=8)
    a.box("leather", (0, 0, 0.0236), (0.022, 0.024, 0.001), 0.00042)
    stamp(a, "4", "ivory", 0, 0, 0.02425, 0.0026)
    a.frame = "world"


def chest(a):
    a.frame = "chest"
    a.box("char", (0, 0, -0.006), (0.0554, 0.0716, 0.040), 0.0025)
    for i, mat in enumerate(("wood", "oak", "pine")):
        a.box(mat, (0, 0, -0.018 + 0.011 * i), (0.0557, 0.0718, 0.0105), 0.0007)
    a.box("beam", (0, 0, 0.017), (0.0556, 0.0714, 0.018), 0.004)
    for h in (-0.024, 0.008, 0.012):
        a.box("brass", (0, 0, h), (0.0563, 0.0722, 0.003), 0.001)
    for side in (-1, 1):
        x = side * 0.0205
        a.box("gold", (x, 0, 0.024), (0.005, 0.069, 0.0038), 0.0009)
        for sign in (-1, 1):
            a.box("gold", (x, sign * 0.0357, 0.0006), (0.005, 0.0016, 0.046), 0.0006)
            a.box("gold", (side * 0.0275, sign * 0.029, 0.0006), (0.0016, 0.005, 0.046), 0.0006)
            for z in (-0.017, 0.005, 0.017):
                a.cyl("wax", (x, sign * 0.0364, z), 0.00115, 0.0007, n=10, R=FRONT)
        a.box("bronze", (side * 0.028, 0, 0), (0.002, 0.023, 0.011), 0.0009)
        a.ring("gold", (side * 0.029, 0, -0.003), 0.006, 0.001, R=SIDE, n=18)
    a.box("gold", (0, 0.0368, 0.007), (0.016, 0.002, 0.017), 0.0008)
    a.cyl("shadow", (0, 0.038, 0.008), 0.0028, 0.0005, R=FRONT, n=16)
    a.box("shadow", (0, 0.038, 0.004), (0.0028, 0.0006, 0.006))
    a.box("gold", (0, 0, 0.0259), (0.014, 0.014, 0.001), 0.0004, rot(z=TAU / 8))
    a.box("ruby", (0, 0, 0.0265), (0.009, 0.009, 0.001), 0.0004, rot(z=TAU / 8))
    a.frame = "world"


def anvil(a):
    a.frame = "anvil"
    a.box("iron", (0, 0, -0.024), (0.050, 0.068, 0.012), 0.0028)
    a.box("edge", (0, 0, -0.018), (0.044, 0.061, 0.004), 0.0012)
    a.box("iron", (0, 0, -0.008), (0.031, 0.048, 0.020), 0.0019)
    a.box("iron", (0, 0, 0.003), (0.039, 0.055, 0.011), 0.002)
    a.box("iron", (0, -0.006, 0.015), (0.050, 0.071, 0.023), 0.003)
    a.box("iron_bar", (0, -0.006, 0.028), (0.050, 0.072, 0.004), 0.001)
    a.cyl("edge", (0, 0.032, 0.016), 0.013, 0.021, R=FRONT, r2=0.005, n=18, b=0.001)
    a.box("shadow", (0, -0.031, 0.0301), (0.009, 0.009, 0.0005), 0.0002)
    for x in (-0.018, 0.018):
        for y in (-0.027, 0.027):
            a.cyl("brass", (x, y, -0.017), 0.003, 0.003, n=6)
    a.frame = "world"
