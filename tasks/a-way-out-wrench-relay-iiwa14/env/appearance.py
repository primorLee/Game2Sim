"""Industrial workshop and storeroom. Scenery is visual only."""

from env.art import Art
from env.layout import BASE, GRIP, LANE


def room(a):
    a.texture("concrete_wall_004", (0.42, 0.42))
    a.texture("wood_table_001", (0.83, 0.83))
    a.texture("weathered_planks", (0.9, 0.9))
    a.mat("iron", "354345", 0.48, 0.4)
    a.mat("steel", "a4b3b2", 0.67, 0.5)
    a.mat("brass", "b7833d", 0.48, 0.35)
    a.mat("tool", "bcc9cb", 0.95, 0.42)
    a.mat("daylight", "b9d9e6", emission=".65")
    a.mat("tube", "fff5df", emission=".9")
    a.mat("red", "ef3d22", emission=".45")
    a.mat("amber", "ffac21", emission=".42")
    a.mat("aqua", "25e3d2", emission=".5")
    a.mat("ok", "87ff81", emission=".75")
    a.block((0, 0, -0.85), (3, 3, 0.045), "concrete_wall_004")
    for x in (-1.78, 1.78):
        a.block((x, 0, 0.3), (0.04, 2, 1.2), "concrete_wall_004")
    # Recessed windows look over the opposite block of the yard.
    for z, h in ((-0.373, 0.596), (1.219, 0.214)):
        a.block((0, 1.22, z), (2, 0.05, h), "concrete_wall_004")
    for x, h in ((-1.77, 0.23), (-1.015, 0.021), (-0.465, 0.021), (0.99, 0.919)):
        a.block((x, 1.22, 0.614), (h, 0.05, 0.398), "concrete_wall_004")
    a.block((-0.82, 2.9, 0.61), (2.2, 0.03, 1.5), "daylight")
    a.block((-0.78, 2.12, -0.139), (1.63, 0.05, 0.872), "788586")
    for i in range(12):
        x = -2.27 + 0.249 * i
        for z in (0.51, 0.213):
            a.block((x, 2.061, z), (0.085, 0.01, 0.093), "465455")
            for j in (-1, 0, 1):
                a.block((x + 0.045 * j, 2.044, z), (0.004, 0.008, 0.094), "a7b0a8")
    for z in (0.715, 0.348):
        a.block((-0.78, 2.034, z), (1.66, 0.075, 0.019), "a5b4b0")
    for i in range(16):
        x = -2.21 + i * 0.19
        a.line((x, 1.96, 0.72), (x + 0.045, 1.96, 0.85), 0.006, "iron")
    for z in (0.765, 0.806, 0.842):
        a.line((-2.21, 1.96, z), (0.68, 1.96, z), 0.0023, "iron")
    a.block((0, 1.158, -0.4), (1.85, 0.012, 0.54), "365b53")
    for z in (0.14, 0.171, -0.7):
        a.block((0, 1.132, z), (1.85, 0.01, 0.012), "iron")
    for x in (-1.29, -0.74, -0.19):
        a.block((x, 1.14, 0.62), (0.25, 0.012, 0.38), "bde5ec", alpha=0.19)
        a.block((x, 1.115, 0.225), (0.28, 0.073, 0.018), "steel")
        for j in range(6):
            a.block((x - 0.25 + j * 0.1, 1.12, 0.62), (0.009, 0.018, 0.39), "iron")
        for z in (0.23, 0.495, 0.76, 1.01):
            a.block((x, 1.11, z), (0.26, 0.018, 0.012), "iron")
    for x in (-1.56, -0.48, 0.08, 1.48):
        a.line((x, 1.05, -0.81), (x, 1.05, 1.3), 0.019, "iron")
        for z in (-0.11, 0.22, 0.63):
            a.cyl((x, 1.05, z), 0.027, 0.014, "steel")
    for z in (0.74, 0.79, 0.83):
        a.line((-0.09, 1.04, z), (1.52, 1.04, z), 0.012, "brass")
    for i in range(5):
        x = 0.244 + i * 0.242
        a.block((x, 1.035, -0.11), (0.119, 0.131, 0.60), "iron")
        a.block(
            (x, 0.898, -0.102), (0.111, 0.008, 0.572), "48635c" if i % 2 else "536962"
        )
        for j in range(5):
            a.block((x, 0.883, 0.29 + 0.022 * j), (0.075, 0.004, 0.005), "25332e")
        a.block((x - 0.077, 0.877, 0.08), (0.009, 0.009, 0.045), "steel")
        a.block((x, 0.878, 0.215), (0.046, 0.003, 0.019), "cdbf99")
        for j in range(i + 1):
            a.block(
                (x - 0.023 + j * 0.011, 0.873, 0.215), (0.002, 0.002, 0.009), "354345"
            )
    # Second worktop, vise, organized drawers and a pegboard of tools.
    a.block((-0.76, 0.82, -0.067), (0.81, 0.21, 0.032), "weathered_planks")
    a.block((-0.79, 0.997, 0.13), (0.677, 0.024, 0.182), "654934")
    for i in range(11):
        x = -1.36 + i * 0.11
        a.line((x, 0.96, 0.044), (x, 0.96, 0.217), 0.009, "steel")
        a.line(
            (x, 0.96, 0.039),
            (x, 0.96, 0.107),
            0.017,
            ("953824", "d4983e", "27383a")[i % 3],
        )
        if i % 2:
            a.block((x, 0.96, 0.218), (0.038, 0.014, 0.014), "iron")
        else:
            a.ring((x, 0.958, 0.22), 0.021, 0.007, "iron", n=10)
    for i in range(3):
        a.block((-1.18, 0.72, 0.016 + 0.055 * i), (0.155, 0.101, 0.026), "365955")
        a.block((-1.18, 0.615, 0.016 + 0.055 * i), (0.049, 0.009, 0.006), "steel")
    for x in (-0.49, -0.24):
        a.cyl((x, 0.74, 0.046), 0.063, 0.081, "iron")
        a.cyl((x, 0.74, 0.129), 0.064, 0.006, "steel")
        a.cyl((x, 0.74, 0.045), 0.064, 0.042, "95402b")
    # Depth outside the benches.
    for x in (-1.14, 1.14):
        for j in range(5):
            a.block((x, -0.02, -0.47 + 0.14 * j), (0.159, 0.237, 0.065), "355653")
            a.block((x, -0.262, -0.47 + 0.14 * j), (0.064, 0.01, 0.008), "steel")
        a.block((x, -0.02, 0.192), (0.167, 0.24, 0.023), "weathered_planks")


def bench(a):
    a.hide("worktop")
    a.block((0, 0, -0.03), (0.58, 0.52, 0.0298), "wood_table_001")
    for x in (-0.53, 0.53):
        for y in (-0.451, 0.451):
            a.block((x, y, -0.437), (0.039, 0.04, 0.369), "iron")
        a.block((x, 0, -0.091), (0.038, 0.521, 0.034), "iron")
    for y in (-0.511, 0.511):
        a.block((0, y, -0.04), (0.58, 0.013, 0.037), "iron")
        for i in range(16):
            a.cyl((-0.553 + i * 0.074, y, -0.002), 0.004, 0.002, "steel")
    for y in (-0.42, 0.42):
        for i in range(3):
            a.ring((-0.32, y, 0.006 + i * 0.009), 0.049, 0.005, "232829")


def portal(a, sign, tray):
    panel = a.w.find('.//body[@name="grille"]')
    a.hide("screen")
    for s in (-1, 1):
        a.block((0, s * 0.110, 0), (0.006, 0.005, 0.077), "steel", panel)
        a.block((0, 0, s * 0.072), (0.006, 0.108, 0.005), "steel", panel)
        a.block((-0.026, sign * 0.292, 0.132 + s * 0.08), (0.011, 0.25, 0.003), "iron")
        for j in (-1, 1):
            a.cyl(
                (s * 0.006, j * 0.109, 0.071),
                0.0028,
                0.001,
                "brass",
                panel,
                euler="0 1.5708 0",
            )
    for j in range(-4, 5):
        a.block(
            (0, 0, j * 0.015), (0.004, 0.105, 0.006), "52686d", panel, euler="0 .38 0"
        )
    for j in range(-2, 3):
        a.block((-0.190, j * 0.005, 0.046), (0.013, 0.0009, 0.0006), "723721", panel)
    for i in range(3):
        a.hide("divider" + str(i))
    for k in ("sill", "lintel", "bin", "tray"):
        a.hide(k)
    a.block((0, 0, 0.026), (0.058, 0.313, 0.026), "iron")
    a.block((0, 0, 0.225), (0.009, 0.313, 0.016), "iron")
    for y, width in ((0, 0.035), (0.304, 0.010), (-0.304, 0.010)):
        a.block((0, y, 0.119), (0.012, width, 0.119), "526264")
        for k in (-1, 1):
            for j in range(4):
                a.cyl(
                    (k * 0.013, y, 0.072 + j * 0.044),
                    0.004,
                    0.007,
                    "steel",
                    euler="0 1.5708 0",
                )
    for s in (-1, 1):
        y = s * LANE
        c = "aqua" if s == sign else "amber"
        for k in (-1, 1):
            a.block((0, y + k * 0.125, 0.13), (0.014, 0.007, 0.079), "iron")
            for sx in (-1, 1):
                a.block((sx * 0.0145, y + k * 0.125, 0.13), (0.002, 0.004, 0.068), c)
        a.block(
            (0, y, 0.242),
            (0.017, 0.125, 0.007),
            c,
            name="vent_strip" if s == sign else "gate_strip",
        )
        for i in range(10):
            a.block(
                (0, y - 0.112 + 0.025 * i, 0.0525),
                (0.055, 0.009, 0.0005),
                "5b6a69" if s == sign else "bd8629",
            )
        if s != sign:
            for k in (-1, 1):
                for i in range(5):
                    a.block(
                        (k * 0.013, y - 0.087 + i * 0.043, 0.226),
                        (0.002, 0.011, 0.007),
                        "d78a28",
                        euler=".47 0 0",
                    )
    cart = a.w.find('.//body[@name="cart"]')
    a.block((0, 0, 0), (0.079, 0.079, 0.09), "465a50", cart)
    a.block((0, 0, 0.091), (0.080, 0.080, 0.002), "iron", cart)
    for k in (-1, 1):
        a.block((0, 0.077 * k, 0.004), (0.077, 0.003, 0.081), "7b8978", cart)
        a.block((0, 0.081 * k, 0.059), (0.045, 0.002, 0.008), "iron", cart)
        a.block((k * 0.078, 0, 0.002), (0.002, 0.075, 0.072), "a45e30", cart)
        for j in range(4):
            a.block(
                (k * 0.081, -0.048 + 0.032 * j, -0.007),
                (0.002, 0.004, 0.048),
                "70502f",
                cart,
            )
    for i in range(5):
        a.line(
            (-0.055, -0.055 + i * 0.027, 0.092),
            (0.055, -0.055 + i * 0.027, 0.092),
            0.003,
            "steel",
            cart,
        )
    x, y = tray
    a.block((x, y, 0.0019), (0.208, 0.073, 0.00199), "213437")
    for k in (-1, 1):
        a.block(
            (x, y + k * 0.068, 0.004),
            (0.204, 0.003, 0.0003),
            "aqua",
            name="pad" + str(k),
        )
        a.block((x + k * 0.201, y, 0.004), (0.003, 0.066, 0.0003), "aqua")


def wrench(a):
    for n in ("west", "east", "shank"):
        a.hide(n)
    b = a.w.find('.//body[@name="wrench"]')
    a.block((0, 0, 0.006), (0.151, 0.015, 0.006), "tool", b)
    a.block((0, 0, 0.012), (0.072, 0.010, 0.001), "iron", b)
    a.hide("ring_proxy")
    a.ring((-0.174, 0, 0.007), 0.020, 0.007, "tool", b)
    a.ring((-0.174, 0, 0.012), 0.019, 0.002, "steel", b)
    for j in range(5):
        a.block((-0.024 + j * 0.012, 0, 0.0132), (0.0025, 0.007, 0.0006), "brass", b)
    for k in (-1, 1):
        x = k * GRIP
        a.block((x, 0, 0.035), (0.026, 0.019, 0.023), "steel", b)
        a.block((x, 0, 0.035), (0.025, 0.0195, 0.016), "52453b", b)
        for j in range(4):
            a.block(
                (x - 0.018 + 0.012 * j, 0, 0.058), (0.002, 0.014, 0.0006), "brass", b
            )
        a.hide("fork" + str(k))
        a.line((0.144, k * 0.009, 0.007), (0.164, k * 0.025, 0.007), 0.007, "tool", b)
        a.line((0.164, k * 0.025, 0.007), (0.188, k * 0.025, 0.007), 0.007, "tool", b)
        a.line((0.188, k * 0.025, 0.007), (0.195, k * 0.02, 0.007), 0.006, "tool", b)


def zones(a, sign, tray):
    # The gantry bed stays put. Each independently driven carriage is a
    # MuJoCo body carrying its own arm, joints and actuator.
    for side, x in enumerate((-BASE, BASE)):
        truck = a.w.find(f'.//body[@name="carriage{side}"]')
        a.block((x, -1.5, -0.141), (0.143, 2.035, 0.049), "iron")
        for k in (-1, 1):
            a.line(
                (x + 0.086 * k, 0.50, -0.08),
                (x + 0.086 * k, -3.5, -0.08),
                0.014,
                "steel",
            )
            a.block((x + 0.092 * k, 0, -0.015), (0.014, 0.132, 0.012), "brass", truck)
            for j in (-1, 1):
                a.cyl((x + 0.092 * k, 0.105 * j, 0.001), 0.006, 0.003, "steel", truck)
        for j in range(32):
            y = 0.44 - j * 0.125
            a.block(
                (x + 0.129 * (-1 if side == 0 else 1), y, -0.086),
                (0.012, 0.032, 0.006),
                "e5b142" if j % 4 == 0 else "788688",
            )
        for y in (-0.15, -1.5, -2.98):
            a.block((x, y, -0.48), (0.113, 0.093, 0.29), "iron")
        xwall = 1.66 if side else -1.66
        a.block((xwall, -2.66, 0.23), (0.05, 1.51, 1.10), "concrete_wall_004")
        for j in range(18):
            y = -1 - j * 0.155
            a.block((xwall * 0.91, y, 0.28), (0.018, 0.015, 1.08), "iron")
        for z in (-0.60, 0.04, 0.86, 1.22):
            a.line((xwall * 0.91, -0.95, z), (xwall * 0.91, -3.75, z), 0.022, "steel")
    a.block((0, -3.30, -0.853), (2.3, 2.54, 0.04), "concrete_wall_004")
    # Checkpoint bench, inspection beacons and a barred cell with tiled ledge.
    for n in (1, 2):
        y = -1.5 * n
        a.hide(f"station{n}")
        a.block(
            (0, y, -0.029),
            (0.58, 0.52, 0.0289),
            "weathered_planks" if n == 1 else "concrete_wall_004",
        )
        for k in (-1, 1):
            a.block((0, y + k * 0.507, -0.045), (0.585, 0.013, 0.046), "iron")
            a.block((k * 0.561, y, -0.035), (0.017, 0.513, 0.036), "steel")
            for j in (-1, 1):
                a.block(
                    (k * 0.503, y + 0.437 * j, -0.424), (0.038, 0.041, 0.37), "iron"
                )
            a.block((0, y + k * 0.314, 0.172), (0.015, 0.014, 0.17), "iron")
            if n == 1:
                for j in range(14):
                    a.block(
                        (k * 0.31, y - 0.44 + j * 0.067, 0.0006),
                        (0.008, 0.02, 0.001),
                        "d7b04e",
                        euler="0 0 .39",
                    )
                a.cyl(
                    (0, y + k * 0.314, 0.36),
                    0.021,
                    0.031,
                    "amber",
                    name=f"inspection{k}",
                )
            else:
                for j in range(8):
                    a.block(
                        (k * 0.284, y - 0.467 + j * 0.135, 0.0001),
                        (0.252, 0.001, 0.0002),
                        "5c6261",
                    )
                a.cyl(
                    (0, y + k * 0.314, 0.36),
                    0.021,
                    0.031,
                    "iron",
                    name=f"cell{k * sign}",
                )
        for j in range(3):
            a.hide(f"bay{n}_divider{j}")
            a.block(
                (0, y + (0.304, 0, -0.304)[j], 0.127),
                (0.012, (0.010, 0.035, 0.010)[j], 0.127),
                "iron",
            )
        for name, z, r in (("sill", 0.026, 0.026), ("lintel", 0.225, 0.016)):
            a.hide(f"bay{n}_" + name)
            a.block((0, y, z), (0.058 if name == "sill" else 0.011, 0.313, r), "steel")
        for j in range(-6, 7):
            a.line((0, y + j * 0.046, 0.24), (0, y + j * 0.046, 0.326), 0.006, "steel")
        for z in (0.26, 0.326):
            a.block((0, y, z), (0.012, 0.321, 0.008), "iron")
        for k in (-1, 1):
            a.block(
                (0, y + k * LANE, 0.244),
                (0.012, 0.108, 0.004),
                "steel",
                name=f"port{n}_{k * sign}",
            )
            for j in range(5):
                a.cyl(
                    (0.013, y + k * LANE + (j - 2) * 0.042, 0.224),
                    0.004,
                    0.003,
                    "brass",
                    euler="0 1.5708 0",
                )
    # A ceramic tank physically shields the recess. The sightline in detect.py
    # uses the tank's solid collision volume, not the decorative flush button.
    x, y = tray
    a.block((x, y - 0.126, 0.074), (0.211, 0.027, 0.002), "d9d8c9")
    a.cyl((x + 0.153, y - 0.126, 0.078), 0.013, 0.002, "steel")
    a.oval((x, y - 0.22, -0.012), (0.113, 0.111, 0.045), "cecec3")
    a.oval((x, y - 0.22, 0.018), (0.088, 0.087, 0.022), "485456")
    for j in range(2):
        a.block(
            (x + (-1) ** j * 0.21, y - 0.126, 0.053), (0.006, 0.018, 0.018), "steel"
        )
    # B diverts the lookout from the pickup. The other two palms are at the checkpoint.
    a.block((0.335, -sign * 0.26, 0.001), (0.055, 0.054, 0.001), "iron")
    a.cyl((0.335, -sign * 0.26, 0.003), 0.038, 0.002, "amber", name="call")
    for j in range(3):
        a.ring((0.335, -sign * 0.26, 0.005), 0.012 + 0.009 * j, 0.0018, "steel", n=14)
    for i in range(2):
        x = (-1 if i == 0 else 1) * 1.17
        for y in (-1.44,):
            a.block((x, y, -0.341), (0.196, 0.453, 0.427), "iron")
            for j in range(5):
                a.block(
                    (x, y - 0.328 + 0.164 * j, 0.111),
                    (0.176, 0.072, 0.023),
                    "weathered_planks",
                )
            for z in (0.071, 0.674):
                a.block((x, y, z), (0.21, 0.478, 0.021), "steel")
            for j in (-1, 1):
                a.block((x, y + j * 0.45, 0.376), (0.023, 0.023, 0.294), "steel")
                a.line(
                    (x - 0.19, y + j * 0.45, 0.644),
                    (x + 0.19, y + j * 0.45, 0.644),
                    0.012,
                    "tube",
                )
            for j in range(5):
                a.cyl(
                    (x + 0.04, y - 0.323 + j * 0.16, 0.172),
                    0.035,
                    0.04,
                    "brass" if j % 2 else "iron",
                )
    a.block((0, -5.67, -0.01), (1.71, 0.045, 1.05), "concrete_wall_004")
    for j in range(18):
        x = -1.55 + j * 0.18
        a.line((x, -5.61, -0.82), (x, -5.61, 0.97), 0.011, "steel")
    # Narrow bunks along the cell walls with folded bedding and riveted frames.
    for side in (-1, 1):
        x = side * 1.17
        for z in (0.2, 0.753):
            a.block((x, -3.08, z), (0.213, 0.462, 0.028), "iron")
            a.block((x, -3.08, z + 0.053), (0.202, 0.451, 0.036), "b7b9a2")
            a.block((x, -3.33, z + 0.106), (0.199, 0.163, 0.025), "596e61")
            for j in range(3):
                a.block(
                    (x, -3.34 + j * 0.046, z + 0.133), (0.199, 0.003, 0.002), "889280"
                )
            a.oval((x, -2.783, z + 0.126), (0.168, 0.097, 0.046), "e1decb")
    a.camera("route", (1.07, -1.6, 3.67), (0, -1.50, 0.082), 38)
    a.camera("cache", (0.42, -2.45, 0.665), (0.29, -3.07, 0.052), 44)


def dress(root, sign, tray):
    a = Art(root)

    room(a)
    bench(a)
    portal(a, sign, tray)
    zones(a, sign, tray)
    wrench(a)
    # Painted check stations, a three-step annunciator and barred apertures.
    for i, side in enumerate((-1, 1)):
        x, y = side * 0.335, -1.5 - sign * 0.26
        a.block((x, y, 0.00045), (0.059, 0.052, 0.00048), "iron")
        for s in (-1, 1):
            a.block((x + 0.054 * s, y, 0.0013), (0.003, 0.05, 0.0004), "brass")
            a.block((x, y + 0.047 * s, 0.0013), (0.055, 0.003, 0.0004), "brass")
        a.cyl((x, y, 0.002), 0.034, 0.0007, "steel", name=f"check{i}")
        a.block((x, y - 0.005, 0.003), (0.011, 0.011, 0.0005), "iron")
        for j in range(4):
            a.block(
                (x - 0.009 + j * 0.006, y + 0.011, 0.003),
                (0.002, 0.008 - 0.001 * abs(j - 1), 0.0005),
                "iron",
            )
        a.block(
            (x - 0.014, y - 0.002, 0.003),
            (0.003, 0.007, 0.0005),
            "iron",
            euler="0 0 .45",
        )
    for side in (-1, 1):
        for delta in (-0.094, -0.079, 0.079, 0.094):
            y = LANE * side + delta
            a.line((0, y, 0.055), (0, y, 0.214), 0.004, "steel")
            for z in (0.061, 0.205):
                a.cyl((0, y, z), 0.006, 0.005, "brass")
    for y in (-0.319, 0.319):
        a.block((0, y, 0.132), (0.016, 0.008, 0.115), "iron")
        for n in range(3):
            a.cyl(
                (0, y, 0.078 + n * 0.052),
                0.012,
                0.009,
                "amber",
                name="lamp%d_%d" % (int(y > 0), n),
                euler="1.5708 0 0",
            )
    # Rear fixed security gate and an amber inspection beacon.
    for x in (-0.31, 0.36):
        a.line((x, 0.79, -0.78), (x, 0.79, 1.12), 0.023, "iron")
    for j in range(10):
        x = -0.273 + j * 0.066
        a.line((x, 0.79, -0.74), (x, 0.79, 1.10), 0.010, "steel")
    for z in (0.016, 0.47, 0.96):
        a.block((0.02, 0.79, z), (0.35, 0.025, 0.018), "iron")
    a.cyl((0.07, 0.78, 0.56), 0.057, 0.018, "iron")
    a.cyl((0.07, 0.78, 0.605), 0.038, 0.035, "amber", name="beacon")
    a.oval((0.07, 0.78, 0.64), (0.038, 0.038, 0.018), "brass")

    a.light(
        "cell light",
        (0.68, -3.02, 1.35),
        (0.13, -3, 0.05),
        (0.39, 0.42, 0.42),
        attenuation="0 .78 .7",
        cutoff="69",
    )
    a.light(
        "search light",
        (-0.30, -1.55, 1.32),
        (0, -1.5, 0.1),
        (0.44, 0.38, 0.24),
        attenuation="0 .6 .7",
        cutoff="64",
    )
    a.light(
        "workshop",
        (-0.86, 0.87, 1.55),
        (0, -0.16, 0),
        (0.39, 0.43, 0.45),
        (0.24, 0.25, 0.26),
        True,
        True,
    )
    a.light(
        "task",
        (0.77, -0.88, 1.48),
        (0.08, 0, 0.09),
        (0.37, 0.34, 0.29),
        (0.21, 0.215, 0.2),
        False,
        True,
    )
    a.light(
        "bench lamp",
        (-0.39, -0.6, 1.13),
        (-0.12, 0, 0.03),
        (0.22, 0.205, 0.168),
        (0.055, 0.05, 0.035),
        sun=True,
    )
    a.camera("player", (-0.625, -1.82, 1.48), (0, 0, 0.139), 33)
    a.camera("scene", (-0.79, -2.3, 1.35), (0, 0, 0.17), 35)
    a.camera("parts", (-0.47, -0.47, 0.44), (-0.26, 0.018, 0.008), 36)
    a.camera("action", (-0.118, sign * 0.805, 0.467), (0, sign * LANE, 0.137), 33)
    a.camera("robot", (-0.30, -0.17, 1.28), (-0.147, 0, 0.047), 49, (0, 1, 0))
    a.camera("receiver", (0.30, 0.17, 1.28), (0.147, 0, 0.047), 49, (0, -1, 0))
    a.camera("handoff", (-0.139, sign * 0.727, 0.281), (0, sign * LANE, 0.132), 34)
    a.camera("lift", (-0.69, -0.57, 0.58), (-0.21, 0.02, 0.12), 38)
    a.camera("delivery", (0.51, -0.65, 0.56), (0.279, 0, 0.068), 38)
    a.camera("bars", (0.121, -sign * 0.812, 0.460), (0, -sign * LANE, 0.130), 32)
    return a.files


def update(m, view):
    alarm, done, both, _cleared, opened, stage, left, right, free, diversion = view
    gate = "amber"
    vent = "aqua" if opened else "steel"
    if stage == 1:
        gate, vent = ("aqua" if left else "amber"), "steel"
    elif stage == 2:
        gate, vent = ("red", "ok") if free else ("ok", "red")
    elif stage == 3:
        gate = vent = "ok"
    if alarm:
        gate = vent = "red"

    def color(name, c):
        m.geom(name).matid[0] = m.mat(c).id

    color("call", "ok" if diversion else "amber")
    for k in (-1, 1):
        color(
            f"inspection{k}",
            "ok" if (left if k < 0 else right) else ("red" if alarm else "amber"),
        )
        color(f"port1_{k}", "ok" if k == -1 and left else "steel")
        c = (
            "iron"
            if stage < 2
            else ("ok" if stage == 3 or (k == 1) == bool(free) else "red")
        )
        color(f"cell{k}", c)
        color(f"port2_{k}", c)
    color("beacon", "red" if alarm else ("ok" if done else "amber"))
    color("gate_strip", gate)
    color("vent_strip", vent)
    for i in range(2):
        color(
            f"check{i}",
            "ok" if (left, right)[i] else ("amber" if stage == i + 1 else "steel"),
        )
        for j in range(3):
            color(
                f"lamp{i}_{j}",
                "ok" if stage > j else ("amber" if stage == j else "iron"),
            )
    for k in (-1, 1):
        color("pad" + str(k), "ok" if done else ("aqua" if stage == 3 else "steel"))
