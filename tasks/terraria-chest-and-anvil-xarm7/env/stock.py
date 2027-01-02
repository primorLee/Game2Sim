"""Sculpts for a three-stone charge, tied timber, stamped bars and finished goods."""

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


def charge(a, name):
    a.frame = name
    a.box("bronze", (0, 0, -0.007), (0.0515, 0.069, 0.034), 0.0035)
    for z in (-0.020, 0.008):
        a.box("copper", (0, 0, z), (0.052, 0.070, 0.005), 0.001)
    a.box("shadow", (0, 0, 0.0105), (0.048, 0.066, 0.0013), 0.0004)
    for sign in (-1, 1):
        a.box("brass", (0, 0.0345 * sign, -0.006), (0.037, 0.001, 0.022), 0.00045)
        for x in (-0.013, 0.013):
            a.cyl("gold", (x, 0.0351 * sign, -0.006), 0.0019, 0.001, n=9, R=FRONT)
    for i, (x, y) in enumerate(((-0.009, -0.018), (0.009, -0.004), (-0.009, 0.016))):
        q = i + int(name[-1]) * 16
        a.stone("hematite", (x, y, 0.016), (0.024, 0.029, 0.016), q, n=8)
        a.stone("oxide", (x + 0.003, y, 0.0202), (0.015, 0.019, 0.007), q + 4, n=6)
        a.stone("wax", (x - 0.002, y, 0.022), (0.004, 0.008, 0.0035), q + 5, n=6)
    a.box("iron", (0.013, 0.020, 0.015), (0.019, 0.023, 0.007), 0.001)
    stamp(a, "3", "wax", 0.013, 0.020, 0.0186, 0.00235)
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
