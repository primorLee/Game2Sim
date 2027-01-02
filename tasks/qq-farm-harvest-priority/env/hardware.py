"""Contact hardware for the guided Panda and the paired growing stations."""

from math import cos, pi, sin

from env.layout import OFFSET, Z

STEEL = ".245 .315 .32"
GRAPHITE = ".105 .155 .17"
RUBBER = ".055 .068 .075"
ENAMEL = ".83 .855 .825"
AMBER = ".98 .57 .085"
RESIN = ".105 .39 .35"
LIP = ".19 .52 .455"
SIDES = (-1, 1)


def _rails(world, detail):
    # Seat the 71 mm radius wheels at z=90 mm on the polished running faces.
    for side in SIDES:
        x = side * 0.18
        for z, width, height, color in [
            (0.004, 0.035, 0.003, STEEL),
            (0.010, 0.013, 0.003, GRAPHITE),
            (0.016, 0.023, 0.003, "aluminum"),
        ]:
            detail(world, (x, 0, z), (width, 1.82, height), color)
        for j in range(-4, 5):
            y = j * 0.39
            detail(world, (x, y, 0.005), (0.057, 0.032, 0.004), GRAPHITE)
            for s in SIDES:
                detail(
                    world,
                    (x + s * 0.044, y, 0.011),
                    (0.007, 0.003),
                    "aluminum",
                    "cylinder",
                )
        for s in SIDES:
            detail(world, (x, s * 1.78, 0.041), (0.045, 0.04, 0.04), AMBER)
            detail(world, (x, s * 1.739, 0.055), (0.034, 0.012, 0.022), RUBBER)


def _wheel(cart, detail, side, y):
    z = -0.42
    for x, radius, width, color in [
        (0.18, 0.068, 0.038, RUBBER),
        (0.218, 0.051, 0.004, GRAPHITE),
        (0.222, 0.043, 0.005, "aluminum"),
        (0.227, 0.032, 0.002, STEEL),
        (0.231, 0.015, 0.005, "aluminum"),
    ]:
        detail(
            cart, (side * x, y, z), (radius, width), color, "cylinder", zaxis="1 0 0"
        )
    # The simulated trolley slides. Continuous ribs and concentric hubs
    # have the same silhouette at every wheel angle.
    for k in range(-2, 3):
        detail(
            cart,
            (side * 0.18 + 0.015 * k, y, z),
            (0.071, 0.006),
            ".095 .112 .115",
            "cylinder",
            zaxis="1 0 0",
        )
    detail(cart, (side * 0.236, y, z), (0.01, 0.001), RUBBER, "cylinder", zaxis="1 0 0")


def _cart(cart, detail):
    # Retain the 72 kg mass. Contact follows the radiused housing.
    cart.find("geom[@name='base']").attrib.update(
        rgba="0 0 0 0", contype="0", conaffinity="0"
    )
    for top, bottom, x, y, color in [
        (0, -0.054, 0.206, 0.231, ENAMEL),
        (-0.054, -0.064, 0.205, 0.23, "aluminum"),
        (-0.064, -0.139, 0.202, 0.227, GRAPHITE),
        (-0.139, -0.155, 0.208, 0.233, AMBER),
        (-0.155, -0.321, 0.206, 0.231, ENAMEL),
        (-0.321, -0.35, 0.204, 0.229, GRAPHITE),
    ]:
        z, h, r = (top + bottom) / 2, (top - bottom) / 2, 0.032
        detail(cart, (0, 0, z), (x - r, y, h), color)
        detail(cart, (0, 0, z), (x, y - r, h - 0.0001), color)
        for sx in SIDES:
            for sy in SIDES:
                detail(
                    cart,
                    (sx * (x - r), sy * (y - r), z),
                    (r, h - 0.0002),
                    color,
                    "cylinder",
                )

    # Robot mounting plate with a raised retaining ring and cap screws.
    for radius, top, color in [(0.133, 0.003, GRAPHITE), (0.126, 0.006, "aluminum")]:
        detail(cart, (0, 0, top / 2), (radius, top / 2), color, "cylinder")
    for k in range(8):
        a = k * pi / 4
        detail(
            cart,
            (0.114 * cos(a), 0.114 * sin(a), 0.007),
            (0.006, 0.002),
            STEEL,
            "cylinder",
        )
    # Emergency stop on the aisle side, clear of the arm's pedestal.
    for z, radius, half_height, color in [
        (0.003, 0.028, 0.003, AMBER),
        (0.009, 0.013, 0.004, GRAPHITE),
        (0.016, 0.02, 0.005, ".72 .08 .055"),
    ]:
        detail(cart, (-0.17, -0.08, z), (radius, half_height), color, "cylinder")
    for s in SIDES:
        # Sealed inspection covers, sensor glass and side cooling louvers.
        detail(cart, (0, s * 0.174, 0.0005), (0.148, 0.028, 0.001), STEEL)
        detail(cart, (0, s * 0.174, 0.0015), (0.145, 0.025, 0.001), "aluminum")
        detail(cart, (0, s * 0.229, -0.101), (0.145, 0.005, 0.026), RUBBER)
        detail(cart, (0, s * 0.235, -0.101), (0.064, 0.002, 0.004), ".23 .94 .83")
        detail(cart, (s * 0.207, 0, -0.231), (0.002, 0.145, 0.057), STEEL)
        detail(cart, (s * 0.21, 0, -0.231), (0.002, 0.139, 0.052), RUBBER)
        for k in range(-5, 6):
            detail(
                cart,
                (s * 0.214, k * 0.023, -0.231),
                (0.004, 0.006, 0.048),
                STEEL,
                euler="-.18 0 0",
            )
        for j in SIDES:
            for k in SIDES:
                detail(
                    cart,
                    (s * 0.207, j * 0.161, -0.235 + k * 0.054),
                    (0.005, 0.002),
                    GRAPHITE,
                    "cylinder",
                    zaxis="1 0 0",
                )
            detail(
                cart,
                (j * 0.132, s * 0.174, 0.003),
                (0.005, 0.0015),
                GRAPHITE,
                "cylinder",
            )
            detail(
                cart,
                (j * 0.108, s * 0.235, -0.101),
                (0.017, 0.003),
                "aluminum",
                "cylinder",
                zaxis="0 1 0",
            )
            detail(
                cart,
                (j * 0.108, s * 0.239, -0.101),
                (0.012, 0.002),
                GRAPHITE,
                "cylinder",
                zaxis="0 1 0",
            )
            detail(cart, (s * 0.203, j * 0.14, -0.1), (0.003, 0.033, 0.009), AMBER)
            _wheel(cart, detail, s, j * 0.158)
        detail(cart, (0, s * 0.158, -0.38), (0.149, 0.044, 0.052), GRAPHITE)


def _station(bed, price, detail):
    # Powder-coated stand, leveling pads and timber cradle. Crosspieces fill
    # the depth difference between the shallow collection bin and soil box.
    detail(bed, (0, 0, -0.131), (0.151, 0.178, 0.011), "cedar")
    for s in SIDES:
        detail(bed, (s * 0.126, 0, -0.156), (0.016, 0.178, 0.014), STEEL)
        detail(bed, (s * 0.114, OFFSET, -0.085), (0.019, 0.081, 0.035), "cedar")
        detail(bed, (0, s * 0.146, -0.417), (0.126, 0.009, 0.012), STEEL)
        for j in SIDES:
            x, y = s * 0.126, j * 0.146
            detail(bed, (x, y, -(Z + 0.15) / 2), (0.013, 0.013, (Z - 0.17) / 2), STEEL)
            detail(bed, (x, y, 0.007 - Z), (0.022, 0.006), RUBBER, "cylinder")

        for z in (-0.029, -0.09):
            detail(bed, (s * 0.153, -OFFSET, z), (0.006, 0.088, 0.03), "cedar")
            detail(bed, (0, -OFFSET + s * 0.085, z), (0.147, 0.004, 0.03), "cedar")
        for j in SIDES:
            y = -OFFSET + j * 0.071
            detail(bed, (s * 0.16, y, -0.06), (0.002, 0.009, 0.058), STEEL)
            for z in (-0.023, -0.097):
                detail(
                    bed,
                    (s * 0.163, y, z),
                    (0.004, 0.002),
                    "aluminum",
                    "cylinder",
                    zaxis="1 0 0",
                )

        # Injection-moulded bin with reinforced corners, recessed grips
        # and a rolled lip flush with the actual 48 mm retaining walls.
        detail(bed, (0, OFFSET + s * 0.078, 0.046), (0.155, 0.006, 0.003), LIP)
        detail(bed, (s * 0.149, OFFSET, 0.045), (0.008, 0.083, 0.0035), LIP)
        detail(bed, (s * 0.151, OFFSET, -0.037), (0.003, 0.082, 0.005), RESIN)
        for k in (-3, -2, 2, 3):
            detail(
                bed, (s * 0.152, OFFSET + k * 0.023, 0.003), (0.003, 0.003, 0.04), RESIN
            )
        detail(bed, (s * 0.1505, OFFSET, 0.021), (0.001, 0.033, 0.011), GRAPHITE)
        detail(bed, (s * 0.153, OFFSET, 0.033), (0.003, 0.036, 0.003), RESIN)
        for j in SIDES:
            detail(
                bed,
                (j * 0.114, OFFSET + s * 0.083, 0.001),
                (0.004, 0.002, 0.042),
                RESIN,
            )
    for k in range(-6, 7):
        # Shallow moulded ridges share the tray floor contact surface.
        ridge = detail(bed, (0.021 * k, OFFSET, 0.0006), (0.002, 0.069, 0.0006), RESIN)
        ridge.attrib.update(contype="0", conaffinity="0")

    # High-contrast brass value pips stay visible after a harvest.
    detail(bed, (-0.16, -OFFSET, -0.06), (0.003, 0.047, 0.025), "aluminum")
    detail(bed, (-0.163, -OFFSET, -0.06), (0.002, 0.044, 0.022), RUBBER)
    for k in range(int(price)):
        y = -OFFSET + 0.029 * (k - (price - 1) / 2)
        detail(
            bed, (-0.166, y, -0.06), (0.011, 0.002), AMBER, "cylinder", zaxis="1 0 0"
        )


def decorate(world, beds, detail):
    _rails(world, detail)
    _cart(world.find("body[@name='cart']"), detail)
    for i, (_, _, price) in enumerate(beds):
        _station(world.find(f"body[@name='bed{i}']"), price, detail)
