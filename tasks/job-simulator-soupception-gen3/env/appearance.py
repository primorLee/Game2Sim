"""Original counter-service kitchen. Room decoration cannot trigger recipe events."""

import math
import random

from env.arm import vec
from env.art import Art
from env.layout import FLOOR, PARTS, POT, TAP


def ingredients(a):
    for i, name in enumerate(PARTS):
        a.hide(name + "_base")
        a.hide(name + "_grip")
        b = a.w.find(f'.//body[@name="{name}"]')
        # Hard toy food pieces, each on a molded foot. The foot meets the
        # counter or pot floor at the same height as its collision base.
        if i < 3:
            a.cyl((0, 0, 0.002), 0.020, 0.002, ("9e2b1d", "b9916f", "b48422")[i], b)
            a.ring((0, 0, 0.003), 0.019, 0.0008, "f8db90", b, n=14)
        if i == 0:
            a.oval((0, 0, 0.029), (0.020, 0.020, 0.030), "ce3018", b)
            for j in range(6):
                t = j * math.pi / 3
                a.oval(
                    (0.008 * math.cos(t), 0.008 * math.sin(t), 0.030),
                    (0.012, 0.012, 0.028),
                    "e2451d" if j % 2 == 0 else "d23514",
                    b,
                )
                a.oval(
                    (0.005 * math.cos(t), 0.005 * math.sin(t), 0.057),
                    (0.009, 0.003, 0.002),
                    "47803c",
                    b,
                    euler=vec([0, 0, t]),
                )
            a.line((0, 0, 0.057), (0.004, -0.003, 0.065), 0.0027, "427337", b)
        elif i == 1:
            a.cyl((0, 0, 0.019), 0.014, 0.018, "f1dec1", b)
            a.oval((0, 0, 0.043), (0.022, 0.022, 0.021), "a26233", b)
            a.cyl((0, 0, 0.034), 0.022, 0.003, "d49a5d", b)
            a.oval((0, 0, 0.048), (0.020, 0.020, 0.016), "b57b48", b)
            for j in range(7):
                a.oval(
                    (0.012 * math.sin(j), 0.012 * math.cos(j), 0.061),
                    (0.002, 0.003, 0.001),
                    "e8c396",
                    b,
                )
        elif i == 2:
            a.cyl((0, 0, 0.031), 0.016, 0.031, "e7980c", b)
            for j in range(12):
                t = j * math.pi / 6
                for k in range(8):
                    a.oval(
                        (0.015 * math.cos(t), 0.015 * math.sin(t), 0.004 + k * 0.0076),
                        (0.0042, 0.0042, 0.0041),
                        "ffc634" if (j + k) % 4 else "f5ad20",
                        b,
                    )
            a.cyl((0, 0, 0.062), 0.014, 0.0015, "ffdf8b", b)
        else:
            # Concentric label bands distinguish a single cook from a nested cook.
            a.cyl((0, 0, 0.033), 0.019, 0.032, "tin", b)
            a.cyl((0, 0, 0.033), 0.01945, 0.027, "bf301b" if i == 3 else "0f786f", b)
            a.cyl((0, 0, 0.032), 0.0197, 0.012, "f6ebcd", b)
            for z in [0.003, 0.006, 0.060, 0.063]:
                a.cyl((0, 0, z), 0.0202, 0.0014, "tin", b)
            a.ring((0, 0, 0.065), 0.014, 0.0008, "tin", b, n=16)
            a.oval((0, 0.005, 0.0654), (0.005, 0.008, 0.0008), "344347", b)
            a.oval((0, 0.005, 0.0659), (0.003, 0.005, 0.0006), "tin", b)
            # A tiny bowl and steam on the front label.
            a.oval((0.0196, 0, 0.030), (0.0006, 0.008, 0.0045), "90311d", b)
            for y in (-0.004, 0, 0.004):
                a.line(
                    (0.0197, y, 0.035), (0.0197, y + 0.001, 0.039), 0.0007, "90311d", b
                )


def cooker(a, plate):
    x, y = POT
    a.hide("floor")
    a.hide("plate")
    for i in range(24):
        a.hide(f"wall{i}")
    a.cyl((*plate, 0.002), 0.077, 0.002, "china")
    a.ring((*plate, 0.005), 0.070, 0.0017, "177575")
    a.ring((*plate, 0.005), 0.066, 0.00065, "177575")
    a.block((x, y, 0.004), (0.141, 0.140, 0.004), "enamel")
    a.block((x, y, 0.009), (0.132, 0.132, 0.001), "252f33")
    for u in (-1, 1):
        for v in (-1, 1):
            a.cyl((x + u * 0.124, y + v * 0.124, 0.0105), 0.004, 0.001, "tin")
    a.cyl((x, y, 0.013), 0.12, 0.004, "cast")
    a.ring((x, y, 0.017), 0.117, 0.0028, "heater", n=42)
    a.cyl((x, y, 0.023), 0.115, 0.007, "tin")
    a.cyl((x, y, 0.030), 0.109, 0.0002, "5e7276")
    for j in range(40):
        t = 2 * math.pi * j / 40
        a.block(
            (x + 0.113 * math.cos(t), y + 0.113 * math.sin(t), 0.048),
            (0.0028, 0.0091, 0.018),
            "c62618",
            euler=vec([0, 0, t]),
        )
    a.ring((x, y, 0.066), 0.113, 0.0038, "tin", n=40)
    a.ring((x, y, 0.063), 0.115, 0.001, "china", n=40)
    for sign in (-1, 1):
        a.cable(
            [
                (x - 0.028, y + sign * 0.108, 0.053),
                (x - 0.028, y + sign * 0.141, 0.058),
                (x + 0.028, y + sign * 0.141, 0.058),
                (x + 0.028, y + sign * 0.108, 0.053),
            ],
            0.0044,
            "tin",
        )
        a.line(
            (x - 0.024, y + sign * 0.141, 0.058),
            (x + 0.024, y + sign * 0.141, 0.058),
            0.0073,
            "cast",
        )
    a.cyl((x, y, FLOOR + 0.014), 0.108, 0.0007, "58909a", alpha=0.62, name="water")
    for i in range(12):
        t = i * math.tau / 12
        a.oval(
            (x + 0.082 * math.cos(t), 0.082 * math.sin(t), 0.045),
            (0.004, 0.004, 0.002),
            "e2fcff",
            name=f"bubble{i}",
        )
    # The tap fills the carriage-mounted pitcher at the end of the guide.
    u, v = TAP
    a.hide("switchcap")
    a.block((u, v, 0.009), (0.044, 0.044, 0.009), "enamel")
    a.cyl((u, v, 0.019), 0.041, 0.004, "tin")
    b = a.w.find('.//body[@name="button"]')
    a.cyl((0, 0, 0), 0.035, 0.010, "177381", b)
    a.cyl((0, 0, 0.0096), 0.029, 0.0006, "1f96a7", b)
    a.oval((0, 0, 0.0106), (0.012, 0.009, 0.0004), "e0ffff", b)
    a.block(
        (-0.009, 0, 0.0106), (0.006, 0.006, 0.0004), "e0ffff", b, euler="0 0 .785398"
    )
    from env.physics import NOZZLE

    for start, end, r in NOZZLE:
        a.line(start, end, r, "tin")
    a.cyl((0.718, -0.07, 0.011), 0.021, 0.011, "enamel")
    a.cyl((0.65, -0.07, 0.171), 0.012, 0.009, "cast")
    a.cyl((0.65, -0.07, 0.151), 0.004, 0.015, "90def0", alpha=0.72, name="filljet")
    a.cyl((0.481, -0.07, 0.072), 0.006, 0.038, "90def0", alpha=0.67, name="stream")
    a.block((0.583, -0.207, 0.005), (0.094, 0.031, 0.005), "cast")
    for side in (-1, 1):
        a.block((0.583, -0.207 + side * 0.023, 0.011), (0.094, 0.004, 0.004), "tin")
        for j in range(6):
            a.block(
                (0.515 + j * 0.027, -0.207 + side * 0.027, 0.012),
                (0.001, 0.006, 0.002),
                "china",
            )
    c = a.w.find('.//body[@name="cup"]')
    a.cyl((0, 0, -0.033), 0.029, 0.003, "tin", c)
    a.ring((0, 0, 0.035), 0.029, 0.0025, "tin", c)
    a.ring((0, 0, -0.028), 0.029, 0.0018, "enamel", c)
    for j in range(24):
        th = math.tau * j / 24
        a.block(
            (0.028 * math.cos(th), 0.028 * math.sin(th), 0.001),
            (0.0018, 0.0038, 0.034),
            "9fcbde",
            c,
            alpha=0.47,
            euler=vec([0, 0, th]),
        )
    for j in range(5):
        a.block(
            (0.030, 0, -0.020 + j * 0.010),
            (0.001, 0.008 if j % 2 else 0.005, 0.001),
            "enamel",
            c,
        )
    a.cyl((0, 0, -0.004), 0.026, 0.024, "58b7e9", c, alpha=0.71, name="dose")
    carrier = a.w.find('.//body[@name="carriage"]')
    a.block((0, 0, 0.056), (0.015, 0.016, 0.002), "e4b053", carrier)
    a.line((0, 0.137, 0.095), (0, 0.074, 0.095), 0.0045, "tin", carrier)
    # A simmer and steam plume driven by the same state as the policy view.
    for j in range(24):
        th = j * 2.39996
        d = 0.045 + 0.039 * (j % 7) / 6
        a.oval(
            (POT[0] + d * math.cos(th), d * math.sin(th), 0.054 + j % 5 * 0.014),
            (0.007 + j % 3 * 0.003, 0.009 + j % 3 * 0.002, 0.014 + j % 4 * 0.003),
            "f1faff",
            alpha=0.0,
            name=f"mist{j}",
        )
    a.camera("pour", (0.304, 0.389, 0.407), (0.536, -0.065, 0.069), 40)
    a.camera("stove", (0.837, 0.295, 0.425), (0.452, -0.008, 0.058), 39)
    a.camera("service", (1.099, -0.52, 0.636), (0.329, 0.021, 0.080), 43)


def room(a):
    a.hide("counter")
    a.hide("storage")
    a.block((1.68, 0, 0.08), (0.04, 2.4, 1.49), "concrete_wall_004")
    a.block((0.55, 0, -0.861), (1.76, 2.3, 0.025), "concrete_wall_004")
    a.block((0.255, 0, -0.027), (0.493, 0.728, 0.027), "wood_table_001")
    for j in (-1, 1):
        a.line((0.742, j * 0.71, -0.023), (-0.21, j * 0.71, -0.023), 0.012, "tin")
    a.line((0.74, -0.71, -0.023), (0.74, 0.71, -0.023), 0.012, "tin")
    a.block((0.255, 0, -0.08), (0.484, 0.719, 0.028), "enamel")
    a.block((0.255, 0, -0.107), (0.485, 0.721, 0.005), "tin")
    a.block((0.255, 0, -0.46), (0.468, 0.70, 0.35), "0f5354")
    a.block((0, 0, -0.003), (0.098, 0.097, 0.005), "cast")
    for s in (-1, 1):
        for j in (-1, 1):
            a.cyl((s * 0.082, j * 0.082, 0.003), 0.005, 0.002, "tin")
    a.block((-0.63, 0, 0.39), (0.021, 2.0, 1.35), "concrete_wall_004")
    for i in range(-13, 14):
        for j in range(7):
            c = "d4e3da" if j not in (1, 5) else "548d8a"
            a.block((-0.605, i * 0.112, 0.056 + j * 0.112), (0.004, 0.055, 0.0553), c)
    a.block((-0.446, 0, -0.017), (0.165, 1.8, 0.021), "tin")
    a.block((-0.446, 0, -0.42), (0.149, 1.79, 0.38), "285f59")
    for j in range(-5, 6):
        a.block((-0.287, j * 0.284, -0.238), (0.011, 0.135, 0.22), "1c746e")
        a.line(
            (-0.264, j * 0.284 - 0.056, -0.081),
            (-0.264, j * 0.284 + 0.056, -0.081),
            0.007,
            "tin",
        )
    for z in (0.389, 0.668):
        a.block((-0.532, 0.11, z), (0.092, 1.08, 0.011), "wood_table_001")
        a.block((-0.438, 0.11, z), (0.004, 1.081, 0.009), "tin")
    r = random.Random(21)
    for i in range(-8, 10):
        y = 0.112 * i
        h = r.uniform(0.043, 0.073)
        c = r.choice(["b84027", "e3a22b", "376b64", "bf6846", "f5e4c3"])
        a.cyl((-0.498, y, 0.403 + h), 0.039, h, c)
        a.cyl((-0.498, y, 0.403 + h), 0.0395, h * 0.43, "f5e9c9")
        a.cyl((-0.498, y, 0.406 + h * 2), 0.040, 0.005, "cast")
        a.oval((-0.458, y, 0.4 + h), (0.001, 0.018, 0.014), c)
    for i in (-1, 1):
        for j in range(4):
            x = -0.465 + j * 0.015
            y = i * 0.559
            a.cyl((x, y, 0.014 + j * 0.012), 0.101, 0.005, "china")
            a.ring((x, y, 0.018 + j * 0.012), 0.095, 0.002, "24727a", n=18)
    a.line((-0.513, -0.806, 0.291), (-0.513, 0.845, 0.291), 0.007, "tin")
    for y in (-0.79, 0.83):
        a.line((-0.605, y, 0.291), (-0.513, y, 0.291), 0.01, "tin")
    for j in range(10):
        y = (j - 4.5) * 0.146
        a.line((-0.513, y, 0.291), (-0.49, y, 0.304), 0.004, "tin")
        a.line((-0.49, y, 0.293), (-0.49, y, 0.16), 0.006, "cast")
        a.line((-0.49, y, 0.16), (-0.49, y, 0.115), 0.004, "tin")
        if j % 2:
            a.oval((-0.489, y, 0.09), (0.016, 0.026, 0.036), "tin")
        else:
            a.block((-0.489, y, 0.088), (0.004, 0.032, 0.037), "tin")
            for dx in (-1, 0, 1):
                a.block(
                    (-0.484, y + dx * 0.017, 0.088), (0.001, 0.003, 0.027), "304448"
                )
    for i in (-1, 1):
        a.block((0.25, i * 1.47, 0.43), (1.5, 0.021, 1.38), "e4c488")
        a.block((0.25, i * 1.42, 0.33), (1.1, 0.015, 0.08), "b6432b")
        for j in range(-3, 5):
            a.block(
                (0.21 * j, i * 1.43, 0.58),
                (0.1, 0.017, 0.122),
                "287672" if j % 2 else "e4e0c7",
            )
            a.block(
                (0.21 * j, i * 1.43, 0.083),
                (0.1, 0.017, 0.122),
                "e4e0c7" if j % 2 else "287672",
            )
        a.block((0.10, i * 1.27, -0.21), (0.78, 0.135, 0.059), "994333")
        a.block((0.10, i * 1.382, -0.085), (0.78, 0.04, 0.14), "be4f35")
        for j in range(-3, 5):
            a.line(
                (j * 0.18, i * 1.331, -0.18),
                (j * 0.18, i * 1.331, 0.052),
                0.005,
                "edddba",
            )
    for j in range(-5, 7):
        for i in range(-6, 7):
            a.block(
                (0.256 * j, 0.256 * i, -0.847),
                (0.128, 0.128, 0.008),
                "dedbc3" if (i + j) % 2 == 0 else "275557",
            )
    # Porcelain dishes, folded cloth, condiment bottles, a knife rack and herbs.
    for i in range(5):
        a.cyl((0.191, 0.555, 0.006 + 0.012 * i), 0.092, 0.005, "china")
        a.ring((0.191, 0.555, 0.011 + 0.012 * i), 0.088, 0.0015, "1c7b7a", n=21)
    a.block((0.532, 0.551, 0.008), (0.110, 0.090, 0.008), "1a777d", euler="0 0 .07")
    for j in range(3):
        a.block(
            (0.547 + 0.014 * j, 0.555, 0.0161),
            (0.003, 0.088, 0.0006),
            "e8ede3",
            euler="0 0 .07",
        )
    for i, c in enumerate(["b33120", "e9ac1b", "f0e9cf", "147457"]):
        x = 0.175 + i * 0.087
        a.cyl((x, -0.562, 0.063), 0.034, 0.063, c)
        a.oval((x, -0.562, 0.123), (0.034, 0.034, 0.018), c)
        a.cyl((x, -0.562, 0.145), 0.014, 0.011, "f4dfb4")
        a.cyl((x, -0.562, 0.163), 0.006, 0.012, "b3372a")
        a.cyl((x, -0.562, 0.063), 0.0345, 0.022, "f7dfb2")
        a.oval((x + 0.034, -0.562, 0.065), (0.002, 0.011, 0.014), c)
    for x, y in [(-0.085, -0.503), (-0.11, 0.504)]:
        a.cyl((x, y, 0.041), 0.063, 0.041, "aa5034")
        a.cyl((x, y, 0.081), 0.069, 0.009, "c77447")
        a.cyl((x, y, 0.091), 0.06, 0.001, "473824")
        for j in range(15):
            t = math.tau * j / 15
            a.oval(
                (
                    x + 0.041 * math.sin(t),
                    y + 0.041 * math.cos(t),
                    r.uniform(0.112, 0.171),
                ),
                (0.025, 0.006, 0.067),
                "1c6036" if j % 2 else "478843",
                euler=vec([0.72 * math.sin(t), 0.72 * math.cos(t), t]),
            )
    for j in range(3):
        a.block(
            (-0.085, -0.27 + j * 0.078, 0.039), (0.052, 0.027, 0.039), "wood_table_001"
        )
        a.line(
            (-0.073, -0.27 + j * 0.078, 0.08),
            (-0.123, -0.27 + j * 0.078, 0.194),
            0.014,
            "cast",
        )


def dress(root, plate):
    a = Art(root)
    a.texture("wood_table_001", (1.05, 1.05))
    a.texture("concrete_wall_004", (0.5, 0.5))
    a.mat("tin", "b4c3c5", 0.84, 0.52)
    a.mat("china", "f2f2d3", 0.37, 0.31)
    a.mat("cast", "30383b", 0.21)
    a.mat("enamel", "155455", 0.40)
    a.mat("heater", "f2540e", 0.23, emission=".58")
    a.mat("pilot", "6ae3b3", emission=".65")
    room(a)
    cooker(a, plate)
    ingredients(a)
    a.light(
        "window",
        (0.85, -0.55, 1.57),
        (0.23, 0.12, 0.0),
        (0.317, 0.279, 0.225),
        (0.27, 0.265, 0.25),
        True,
        False,
        cutoff="57",
        exponent="2",
        attenuation=".72 0 .05",
    )
    a.light(
        "fill",
        (0.85, 0.82, 1.12),
        (0.14, 0.0, 0.0),
        (0.28, 0.31, 0.33),
        (0.213, 0.216, 0.22),
        sun=True,
    )
    a.light(
        "bounce",
        (0.93, -0.3, 0.65),
        (0.34, 0.1, 0.04),
        (0.11, 0.095, 0.075),
        (0.04, 0.038, 0.033),
        sun=True,
    )
    a.light(
        "counter", (0.68, 0.21, 0.96), (0.2, 0, 0), (0.07, 0.065, 0.06), cutoff="82"
    )
    a.light(
        "shelf",
        (-0.22, 0, 0.69),
        (-0.56, 0, 0.0),
        (0.33, 0.32, 0.28),
        attenuation=".8 .1 .4",
        cutoff="80",
    )
    a.camera("scene", (1.61, -0.68, 1.08), (0.122, 0.023, 0.34), 51)
    a.camera("player", (1.29, -0.14, 0.81), (0.257, 0.00, 0.092), 46)
    a.camera("parts", (0.91, -0.16, 0.39), (0.378, 0.03, 0.044), 45)
    a.camera("robot", (0.594, -0.035, 1.081), (0.354, 0.01, 0.0), 44, (-1, 0, 0))
    a.camera("action", (1.0, 0.475, 0.39), (0.426, 0.025, 0.104), 41)
    from env.controls import trim

    trim(a)
    # Two marked stops on the appliance selector. A lit pot and a hot ring
    # let the RGB channel report selection and heating independently.
    for i in (-1, 1):
        a.block((0.412 + i * 0.032, -0.253, 0.007), (0.027, 0.012, 0.007), "enamel")
        a.block(
            (0.412 + i * 0.032, -0.253, 0.0141),
            (0.012, 0.008, 0.0006),
            "tin" if i == 1 else "cast",
            name="griddle" if i == 1 else "stockpot",
        )
        for j in (-1, 1):
            if i < 0:
                a.line(
                    (0.38, -0.253 + 0.009 * j, 0.015),
                    (0.38, -0.253 + 0.013 * j, 0.015),
                    0.0016,
                    "tin",
                )
            else:
                a.line(
                    (0.432, -0.253 + j * 0.003, 0.015),
                    (0.455, -0.253 + j * 0.003, 0.015),
                    0.001,
                    "cast",
                )
    a.cyl((0.559, 0.159, 0.015), 0.01, 0.001, "heater")
    a.cyl((0.559, 0.159, 0.0165), 0.006, 0.001, "cast")
    # Enamel order card. The two rows show vegetables -> can and can -> can.
    a.block((0.375, 0.539, 0.121), (0.009, 0.128, 0.12), "enamel")
    a.block((0.385, 0.539, 0.121), (0.002, 0.118, 0.11), "f7e7b9")
    a.block((0.388, 0.539, 0.214), (0.001, 0.117, 0.015), "b63f27")
    for row, z in enumerate((0.155, 0.065)):
        for index, c in enumerate((["c83b1a", "b77740"], ["e3aa27", "b1261a"])[row]):
            y = 0.46 + index * 0.047
            if row == 1 and index == 1:
                a.block((0.39, y, z), (0.002, 0.017, 0.026), c)
                a.block((0.393, y, z), (0.001, 0.017, 0.009), "f3dcb4")
            else:
                a.oval((0.392, y, z), (0.003, 0.018, 0.017), c)
                a.line(
                    (0.392, y, z + 0.014),
                    (0.392, y - 0.005, z + 0.022),
                    0.0025,
                    "336345",
                )
        a.line((0.391, 0.535, z), (0.391, 0.575, z), 0.003, "1c5955")
        for sign in (-1, 1):
            a.line((0.391, 0.575, z), (0.391, 0.564, z + 0.01 * sign), 0.003, "1c5955")
        a.block(
            (0.391, 0.61, z), (0.002, 0.019, 0.029), "bf301b" if row == 0 else "0f786f"
        )
        a.block((0.394, 0.61, z), (0.001, 0.019, 0.009), "f1dfbd")
    for y in (0.446, 0.632):
        a.cyl((0.395, y, 0.213), 0.007, 0.003, "tin", euler="0 1.5708 0")
    return a.files


def update(m, view):
    water, _batch, stream, cooking, selected, hot, cup, filling, ticks = view[:9]
    m.geom("filljet").rgba[3] = 0.78 if filling else 0
    m.geom("dose").rgba[3] = 0.76 if cup else 0
    t = ticks * 0.01
    m.geom("water").pos[2] = 0.045 + 0.002 * math.sin(11 * t) if water else 0.031
    for j in range(24):
        phase = (t * 0.82 + j * 0.2357) % 1
        a = j * 2.39996
        d = 0.046 + 0.030 * (j % 7) / 6
        mist = m.geom(f"mist{j}")
        mist.pos[:] = (
            POT[0] + d * math.cos(a) + 0.015 * phase * math.sin(3 * t + j),
            d * math.sin(a) + 0.008 * phase,
            0.05 + phase * 0.147,
        )
        mist.rgba[3] = (
            (0.29 if cooking else 0.082) * math.sin(phase * math.pi)
            if water and hot
            else 0
        )
    for label, on in (("stockpot", selected), ("griddle", not selected)):
        m.geom(label).matid[0] = m.mat("pilot" if on else "cast").id
    m.mat("heater").emission[0] = 0.85 if hot else 0.0
    m.mat("heater").rgba[:3] = (1, 0.22, 0.05) if hot else (0.16, 0.18, 0.21)
    m.geom("stream").rgba[3] = 0.64 if stream else 0.0
    m.geom("water").rgba[3] = 0.58 if water else 0.0
    for j in range(12):
        bubble = m.geom(f"bubble{j}")
        phase = (2 * t + j * 0.578) % 1
        bubble.pos[2] = 0.044 + 0.008 * phase
        bubble.rgba[3] = (
            (0.85 if cooking else 0.47) * math.sin(math.pi * phase)
            if hot and water
            else 0
        )
