"""Bay 04. Distances in metres, warehouse floor and truck floor at the same height."""

import random

from .chassis import chassis
from .geometry import Maker
from .layout import DECKS, GRIP, STANDS, H
from .trailer import trailer


def decorate(root, world, bases, cargo, boxes, native):
    make = Maker(root, native)
    b, c = make.bind(world)
    trailer(b, c)
    from .room import pickup_room

    pickup_room(b, c)
    cb, cc = make.bind(cargo)
    # Cabinet packed in a rigid transport case with flush front and fixed cleats.
    cb(None, (0, 0, 0), (0.772, 0.282, 0.18), "oak")
    for s in (-1, 1):
        cb(None, (s * 0.35, 0, 0), (0.025, 0.283, 0.181), "walnut")
        cb(None, (s * 0.26, -0.1413, 0), (0.05, 0.0006, 0.178), "band")
        cb(None, (s * GRIP, 0, 0.115), (0.070, 0.042, 0.05), "charcoal", 0.002)
        cb(None, (s * GRIP, 0, 0.094), (0.105, 0.072, 0.008), "darksteel", 0.003, True)
        cb(None, (s * GRIP, 0, 0.140), (0.064, 0.038, 0.0006), "yellow", 0.0002)
        for a in (-1, 1):
            cc(
                None,
                (s * GRIP + a * 0.043, 0, 0.098),
                0.004,
                0.002,
                "silver",
                coll=True,
            )
    for i, (s, o) in enumerate(zip((-1, 1), ("L", "R"))):
        mb, mc = make.bind(bases[i])
        chassis(mb, mc, o)
        # Sensor mast is fixed to the base and looks over the load.
        from .scene import sensor

        pivot, axis, rot = sensor(s)
        x, y, z = pivot
        # Outside mast leaves a clear view of each hand from the aisle.
        a = -x
        mb(None, (a, y, 0.335), (0.082, 0.069, 0.04), "steel", 0.005, True)
        mb(None, (a, y, 1.121), (0.034, 0.034, 1.54), "darksteel", 0.003, True)
        mb(None, (a, y - 0.0173, 1.113), (0.009, 0.001, 1.50), "galv", 0.0003)
        mb(None, (0, y, 1.891), (0.45, 0.035, 0.029), "darksteel", 0.004, True)
        mb(None, (a, y, 1.887), (0.049, 0.047, 0.054), "black", 0.006)
        mb(None, (x, y, 1.868), (0.045, 0.048, 0.061), "black", 0.005)
        for h in (0.361, 0.839, 1.54, 1.856):
            mb(None, (a, y, h), (0.040, 0.042, 0.016), "black", 0.002)
        for j in (-1, 1):
            mc(None, (a + j * 0.029, y, 0.355), 0.005, 0.004, "silver")
        mb(
            None,
            (s * 0.139, y, 1.862),
            (0.134, 0.028, 0.025),
            "steel",
            0.004,
            rot=(0, -s * 0.43, 0),
        )
        mb(None, pivot, (0.114, 0.044, 0.045), "charcoal", 0.008, True, rot=rot)
        mb(None, pivot + 0.023 * axis, (0.102, 0.004, 0.035), "glass", 0.001, rot=rot)
        mb(None, pivot - 0.022 * axis, (0.044, 0.003, 0.016), "silver", 0.001, rot=rot)
        mb(None, pivot - 0.025 * axis, (0.022, 0.003, 0.004), "cyan", 0.001, rot=rot)
        hw, _ = make.bind(world.find(".//body[@name='" + o + "hand']"))
        hw(None, (-0.064, 0, 0.026), (0.04, 0.037, 0.018), "charcoal")
        hw(None, (-0.039, 0, 0.017), (0.05, 0.025, 0.009), "steel")
        hw(None, (-0.074, 0, 0.036), (0.012, 0.012, 0.002), "glass", coll=True)
    for j, body in enumerate(boxes):
        ab, _ = make.bind(body)
        ab(None, (0, 0, 0), (0.216, 0.162, 0.162), "carton2" if j % 2 else "carton")
        ab(None, (0, 0, 0.106), (0.07, 0.042, 0.05), "darksteel")
        ab(None, (0, 0, 0.1312), (0.069, 0.041, 0.0004), "yellow")
        for x in (-0.057, 0.057):
            ab(
                None,
                (x, 0, 0.08125),
                (0.017, 0.162, 0.0005),
                "teal" if j % 2 else "orange",
            )
    for name, (x, y, w, l) in STANDS.items():
        paint = "orange" if name == "source" else "teal"
        if name == "target":
            line = DECKS[name][1] - DECKS[name][3] / 2
            b(None, (x, line, H + 0.0006), (w, 0.021, 0.001), "teal", 0.0002)
            for s in (-1, 1):
                b(
                    None,
                    (s * 0.376, line - 0.092, H + 0.0005),
                    (0.034, 0.136, 0.001),
                    "yellow",
                    0.0001,
                )
                for d in (-1, 1):
                    b(
                        None,
                        (s * 0.376 + d * 0.015, line - 0.048, H + 0.00075),
                        (0.012, 0.05, 0.0006),
                        "yellow",
                        0.0001,
                        rot=(0, 0, d * 0.80),
                    )
        b(None, (x, y, H - 0.018), (w, l, 0.036), "ply", 0.005)
        b(None, (x, y, H - 0.074), (w - 0.01, l - 0.01, 0.076), paint, 0.006, True)
        b(
            None,
            (x, y - l / 2 + 0.002, H - 0.073),
            (0.255, 0.006, 0.064),
            "source" if name == "source" else "target",
            0.002,
        )
        for a in (-1, 1):
            sx = a * (w / 2 - 0.047)
            if w > 0.6:
                b(
                    None,
                    (a * 0.27, y - l / 2 + 0.002, H - 0.072),
                    (0.167, 0.003, 0.027),
                    "hazard",
                    0.001,
                )
            # The extension is cantilevered. Keep both feet under the main platform.
            _, support_y, _, support_l = DECKS[name]
            b(
                None,
                (sx, support_y, 0.108),
                (0.045, support_l - 0.07, 0.043),
                "steel",
                0.002,
                True,
            )
            b(
                None,
                (a * (w / 2 - 0.017), y, H + 0.00025),
                (0.028, l - 0.006, 0.0005),
                paint,
                0.0001,
            )
            for t in (-1, 1):
                sy = support_y + t * (support_l / 2 - 0.059)
                b(None, (sx, sy, 0.238), (0.046, 0.046, 0.39), "steel", 0.003, True)
                b(None, (sx, sy, 0.034), (0.064, 0.062, 0.068), "rubber", 0.004, True)
                b(None, (sx, sy, 0.068), (0.065, 0.063, 0.021), paint, 0.002)
        b(
            None,
            (0, support_y, 0.116),
            (w - 0.05, support_l - 0.13, 0.028),
            "darksteel",
            0.003,
            True,
        )
    for r in range(3):
        b(None, (0, 1.745 + 0.27 * r, H + 0.0002), (0.258, 0.006, 0.0004), "teal")
    # Weather seals, deep jambs and galvanized door surround.
    b(None, (0, -3.3, -0.040), (16, 9.4, 0.08), "floor", 0.002)
    b(None, (0, 1.61, 4.37), (13, 0.37, 3.16), "wall", 0.002, True)
    b(None, (0, 1.413, 3.016), (3.30, 0.36, 0.445), "rubber", 0.017)
    b(None, (0, 1.198, 3.19), (3.6, 0.1, 0.13), "galv", 0.007)
    b(None, (0, 1.117, 3.08), (1.67, 0.065, 0.445), "black", 0.008)
    b(None, (0, 1.079, 3.08), (1.64, 0.012, 0.41), "bay", 0.004)
    for s in (-1, 1):
        b(None, (s * 4.16, 1.611, 1.403), (5.54, 0.37, 2.806), "wall", 0.004, True)
        b(None, (s * 1.505, 1.351, 1.42), (0.23, 0.29, 2.84), "rubber", 0.025, True)
        b(None, (s * 1.65, 1.333, 1.56), (0.094, 0.34, 3.12), "zinc", 0.004, True)
        b(None, (s * 1.70, 1.156, 1.55), (0.023, 0.14, 3.1), "steel", 0.002)
        b(None, (s * 1.537, 1.164, 0.855), (0.182, 0.16, 1.71), "black", 0.018, True)
        for k in range(2):
            b(
                None,
                (s * 1.537, 1.08, 0.44 + 0.836 * k),
                (0.164, 0.008, 0.82),
                "jamb",
                0.003,
            )
        for k in range(8):
            c(None, (s * 1.65, 1.156, 0.2 + k * 0.39), 0.014, 0.018, "darksteel", "y")
        b(None, (s * 4.31, 1.405, 0.405), (5.21, 0.045, 0.81), "band", 0.002)
        b(None, (s * 4.31, 1.397, 0.869), (5.21, 0.018, 0.047), "yellow", 0.001)
        b(None, (s * 4.31, 1.37, 0.067), (5.21, 0.08, 0.134), "darksteel", 0.002)
        for dx in [2.27, 2.32, 4.64]:
            c(None, (s * dx, 1.393, 2.27), 0.015, 4.54, "galv")
            for z in [0.26, 0.97, 2.22, 3.45]:
                c(None, (s * dx, 1.393, z), 0.021, 0.036, "steel")
        b(None, (s * 1.928, 1.373, 2.18), (0.368, 0.08, 0.368), "numeral", 0.006)
        b(None, (s * 1.935, 1.372, 1.747), (0.245, 0.026, 0.326), "caution", 0.004)
        b(None, (s * 1.94, 1.313, 1.229), (0.215, 0.197, 0.354), "galv", 0.008)
        b(None, (s * 1.94, 1.201, 1.229), (0.183, 0.04, 0.302), "charcoal", 0.004)
        for j, t in enumerate(("red", "yellow", "green")):
            c(None, (s * 1.94, 1.169, 1.316 - j * 0.092), 0.034, 0.038, "black", "y")
            c(None, (s * 1.94, 1.149, 1.316 - j * 0.092), 0.026, 0.02, t, "y")
        for a in [1.43, 2.09]:
            b(None, (s * a, 0.65, 0.012), (0.234, 0.236, 0.024), "steel", 0.008, True)
            c(None, (s * a, 0.65, 0.494), 0.072, 0.951, "yellow", r=0.012, coll=True)
            for z in [0.675, 0.809]:
                c(None, (s * a, 0.65, z), 0.0726, 0.067, "rubber")
            c(None, (s * a, 0.65, 0.969), 0.069, 0.017, "yellow", r=0.007)
            for xx in (-0.085, 0.085):
                for yy in (-0.085, 0.085):
                    c(None, (s * a + xx, 0.65 + yy, 0.028), 0.012, 0.014, "galv")
        # Painted traffic lines stop at the dock plate.
        for dx, width, tag in [(1.168, 0.072, "yellow"), (1.236, 0.018, "paint")]:
            b(None, (s * dx, -0.185, 0.00025), (width, 1.77, 0.0005), tag, 0.0001)
        for k in range(2):
            b(
                None,
                (s * 1.525, -0.108 - k * 0.45, 0.0003),
                (0.46, 0.095, 0.0006),
                "yellow",
                0.0002,
                rot=(0, 0, s * 0.77),
            )
        for k in range(4):
            b(
                None,
                (s * (1.98 + 1.30 * k), -2.55, 0.0001),
                (0.005, 7.8, 0.0002),
                "groove",
                0.0001,
            )
        b(None, (s * 3.88, 1.113, 3.97), (4.28, 0.11, 0.149), "steel", 0.006)
        for j in range(10):
            b(
                None,
                (s * (1.905 + j * 0.39), 1.394, 3.745),
                (0.349, 0.026, 0.673),
                "window",
                0.002,
            )
        b(None, (s * 3.74, 1.27, 3.38), (4.15, 0.35, 0.065), "galv", 0.004)
    for k in range(4):
        b(None, (0, 1.025 - k * 2.5, 0.00014), (12, 0.005, 0.0003), "groove", 0.0001)
    b(None, (0, 1.032, 0.002), (2.32, 0.725, 0.004), "galv", 0.001)
    for j in range(27):
        b(None, (0, 0.71 + 0.024 * j, 0.0045), (2.177, 0.006, 0.001), "steel", 0.0004)
    for s in (-1, 1):
        b(None, (s * 1.126, 1.017, 0.005), (0.039, 0.713, 0.002), "yellow", 0.0005)
        for j in range(10):
            c(None, (s * 1.095, 0.714 + 0.071 * j, 0.005), 0.008, 0.004, "darksteel")
    c(None, (0, 1.261, 3.536), 0.044, 12, "red", "x")
    for x in [-4, -2, 0, 2, 4]:
        c(None, (x, 1.261, 3.536), 0.061, 0.099, "darksteel", "x")
    # Main work lamps and a tall industrial window to camera left.
    for y in (-2.85, 0.10):
        b(None, (0.3, y, 5.02), (10.59, 0.116, 0.135), "steel", coll=True)
    for x in [-2.65, 2.65]:
        for y in (-2.85, 0.10):
            # Pendant supports terminate in an overhead channel at the cutaway.
            for offset in [-0.59, 0.59]:
                c(None, (x + offset, y, 4.63), 0.015, 0.72, "galv", coll=True)
            b(None, (x, y, 4.24), (1.5, 0.38, 0.092), "steel", 0.007)
            b(None, (x, y, 4.183), (1.42, 0.303, 0.035), "light", 0.008)
    b(None, (-4.938, -2.32, 0.7), (0.11, 7.86, 1.4), "wall", 0.004, True)
    b(None, (5.6, -2.32, 2.5), (0.11, 7.86, 5.0), "wall", 0.004, True)
    b(None, (-4.86, -2.35, 3.04), (0.085, 6.8, 3.2), "window")
    for y in [-5.7, -4.70, -3.7, -2.7, -1.7, -0.7, 0.3, 1.3]:
        b(None, (-4.755, y, 3.02), (0.113, 0.056, 3.3), "galv")
    for z in [1.39, 2.80, 4.65]:
        b(None, (-4.757, -2.35, z), (0.119, 6.90, 0.08), "steel")
    # Slatted timber pallets with marked cartons. Slight rotation per carton.
    rng = random.Random(403)

    def pallet(x, y, stack, orient=0):
        for j in [-1, 0, 1]:
            b(
                None,
                (x + 0.49 * j, y, 0.011),
                (0.107, 0.84, 0.022),
                "timber",
                0.002,
                True,
            )
            for k in [-1, 0, 1]:
                b(
                    None,
                    (x + 0.49 * j, y + 0.352 * k, 0.062),
                    (0.103, 0.113, 0.082),
                    "ply",
                    0.002,
                    True,
                )
            b(
                None,
                (x, y + 0.352 * j, 0.111),
                (1.126, 0.109, 0.021),
                "timber",
                0.002,
                True,
            )
        for i in range(7):
            b(
                None,
                (x + 0.169 * (i - 3), y, 0.132),
                (0.137, 0.833, 0.021),
                "ply" if i % 2 else "timber",
                0.002,
                True,
            )
        for j in range(4):
            for k in range(stack[j]):
                a = 0.266 if j % 2 else -0.266
                t = 0.199 if j // 2 else -0.199
                ang = rng.uniform(-0.039, 0.039)
                b(
                    None,
                    (
                        x + a + rng.uniform(-0.008, 0.008),
                        y + t + rng.uniform(-0.008, 0.008),
                        0.1425 + 0.378 * (k + 0.5),
                    ),
                    (0.504, 0.378, 0.378),
                    "carton2" if rng.random() < 0.53 else "carton",
                    0.007,
                    True,
                    rot=(0, 0, ang),
                )

    pallet(-2.98, 0.746, [5, 3, 4, 4])
    pallet(-2.66, -0.253, [2, 2, 3, 2])
    pallet(2.97, 0.723, [4, 3, 5, 5])
    pallet(2.666, -0.254, [1, 3, 2, 2])
    pallet(-0.57, 4.21, [1, 1, 2, 2])
    pallet(0.577, 4.899, [2, 3, 2, 3])
    pallet(-0.57, 5.372, [2, 1, 3, 3])
    pallet(0.58, 6.15, [3, 4, 4, 4])
    return make.meta
