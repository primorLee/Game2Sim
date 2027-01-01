"""AMR chassis and raised Panda mount, in metres relative to the floor.

The parent owns the planar drive, inertias and arm.  Wheels and trim here are
visuals.  The 315 mm deck is clear for a mast near (+/-190, -310) mm.
"""

from math import cos, pi, sin


def chassis(b, c, side):
    """Emit one chassis with the supplied box and cylinder constructors."""
    if side not in ("L", "R"):
        raise ValueError("side must be L or R")

    def box(name, xyz, dims, mat, r=0.004, coll=False):
        b(side + "_" + name, xyz, dims, mat, r=r, coll=coll)

    def cyl(name, xyz, radius, length, mat, axis="z", r=0.001, coll=False):
        c(side + "_" + name, xyz, radius, length, mat, axis=axis, r=r, coll=coll)

    # Tub, armour band and removable deck. A dark gasket follows the lid.
    box("belly", (0, 0, 0.092), (0.314, 0.60, 0.064), "darksteel", 0.019)
    box("tub", (0, 0, 0.155), (0.388, 0.662, 0.124), "charcoal", 0.022, True)
    box("shell", (0, 0, 0.254), (0.530, 0.696, 0.084), "orange", 0.026, True)
    box("gasket", (0, 0, 0.295), (0.504, 0.674, 0.014), "black", 0.006)
    box("deck", (0, 0, 0.3055), (0.508, 0.682, 0.019), "ivory", 0.009, True)
    cyl("axle", (0, 0, 0.103), 0.045, 0.409, "steel", "x", 0.003)

    for sx, tag in ((-1, "port"), (1, "stbd")):
        # Each drive hub has a recessed face, a small bearing cap and four
        # socket heads. The tread just clears the underside of the armour.
        for part, offset, radius, length, mat, bevel in (
            ("tire", 0.226, 0.103, 0.058, "rubber", 0.010),
            ("bead", 0.254, 0.084, 0.012, "black", 0.005),
            ("rim", 0.259, 0.068, 0.008, "silver", 0.003),
            ("dish", 0.263, 0.054, 0.005, "darksteel", 0.002),
            ("cap", 0.265, 0.026, 0.008, "galv", 0.003),
        ):
            cyl(
                tag + "_" + part,
                (sx * offset, 0, 0.103),
                radius,
                length,
                mat,
                "x",
                bevel,
            )
        for j in range(4):
            angle = pi / 4 + j * pi / 2
            cyl(
                f"{tag}_lug{j}",
                (sx * 0.266, 0.041 * cos(angle), 0.103 + 0.041 * sin(angle)),
                0.005,
                0.005,
                "silver",
                "x",
            )

        for sy, end in ((-1, "rear"), (1, "nose")):
            key = tag + "_" + end
            cyl(
                key + "_caster",
                (sx * 0.185, sy * 0.251, 0.047),
                0.047,
                0.043,
                "rubber",
                "x",
                0.006,
            )
            box(
                key + "_fork",
                (sx * 0.211, sy * 0.251, 0.078),
                (0.012, 0.041, 0.086),
                "galv",
                0.005,
            )
            cyl(
                key + "_pin",
                (sx * 0.218, sy * 0.251, 0.047),
                0.011,
                0.008,
                "darksteel",
                "x",
                0.002,
            )
            box(
                key + "_skirt",
                (sx * 0.223, sy * 0.209, 0.159),
                (0.074, 0.188, 0.108),
                "charcoal",
                0.016,
            )

        # A louvred vent on the rear module and a recessed drawer pull on
        # the front battery cassette, visible on the outer side of each AMR.
        for j in range(4):
            box(
                f"{tag}_slot{j}",
                (sx * 0.260, -0.209, 0.132 + j * 0.018),
                (0.005, 0.125, 0.009),
                "black",
                0.002,
            )
        box(
            tag + "_drawer",
            (sx * 0.260, 0.209, 0.159),
            (0.007, 0.151, 0.074),
            "darksteel",
            0.003,
        )
        box(
            tag + "_pull",
            (sx * 0.264, 0.209, 0.174),
            (0.009, 0.086, 0.013),
            "silver",
            0.004,
        )

    # End aprons carry a stereo sensor pair behind a single black bezel.
    # The bumper projects beyond all optics and lens rings.
    for sy, end in ((-1, "rear"), (1, "nose")):
        box(
            end + "_bumper",
            (0, sy * 0.320, 0.101),
            (0.508, 0.074, 0.053),
            "rubber",
            0.022,
        )
        box(
            end + "_apron",
            (0, sy * 0.324, 0.170),
            (0.490, 0.034, 0.088),
            "darksteel",
            0.014,
        )
        box(
            end + "_bezel",
            (0, sy * 0.342, 0.169),
            (0.258, 0.014, 0.066),
            "black",
            0.006,
        )
        for sx, label in ((-1, "a"), (1, "b")):
            key = end + "_" + label
            cyl(
                key + "_ring",
                (sx * 0.088, sy * 0.349, 0.169),
                0.021,
                0.007,
                "steel",
                "y",
                0.002,
            )
            cyl(
                key + "_lens",
                (sx * 0.088, sy * 0.353, 0.169),
                0.015,
                0.004,
                "glass",
                "y",
            )
            box(
                key + "_socket",
                (sx * 0.168, sy * 0.348, 0.254),
                (0.125, 0.009, 0.032),
                "charcoal",
                0.004,
            )
            box(
                key + "_light",
                (sx * 0.168, sy * 0.353, 0.254),
                (0.104, 0.005, 0.013),
                "cyan",
                0.002,
            )
        box(
            end + "_indicator",
            (0, sy * 0.350, 0.169),
            (0.050, 0.004, 0.008),
            "amber",
            0.0015,
        )
        box(
            end + "_warning",
            (0, sy * 0.3485, 0.254),
            (0.162, 0.003, 0.027),
            "hazard",
            0.001,
        )

    # Yellow legend plate, safety switch collar, plunger and mushroom cap.
    for part, z, radius, height, mat, bevel in (
        ("legend", 0.321, 0.042, 0.012, "yellow", 0.003),
        ("collar", 0.332, 0.023, 0.012, "black", 0.002),
        ("plunger", 0.345, 0.014, 0.018, "red", 0.002),
        ("stop", 0.361, 0.029, 0.023, "red", 0.007),
    ):
        cyl("estop_" + part, (0.185, -0.206, z), radius, height, mat, r=bevel)

    # A serviceable pedestal rather than a bare spacer. The foot is bolted
    # through the deck, while the upper register centres the arm at z=.715.
    box("foot", (0, 0, 0.331), (0.306, 0.310, 0.034), "darksteel", 0.012, True)
    box("boot", (0, 0, 0.353), (0.257, 0.262, 0.026), "orange", 0.010)
    box("column", (0, 0, 0.510), (0.236, 0.225, 0.306), "ivory", 0.028, True)
    box("cap", (0, 0, 0.669), (0.263, 0.267, 0.032), "darksteel", 0.012, True)
    cyl("flange", (0, 0, 0.700), 0.121, 0.030, "silver", r=0.004, coll=True)
    box("id_frame", (0, -0.113, 0.576), (0.196, 0.010, 0.076), "charcoal", 0.004)
    box("id_plate", (0, -0.119, 0.576), (0.180, 0.003, 0.060), "id" + side, 0.001)
    box("intake", (0, -0.113, 0.445), (0.156, 0.010, 0.096), "black", 0.004)
    for j in range(5):
        box(
            f"louvre{j}",
            (0, -0.119, 0.413 + j * 0.016),
            (0.142, 0.009, 0.007),
            "steel",
            0.003,
        )

    for sx, tag in ((-1, "port"), (1, "stbd")):
        box(
            tag + "_seal",
            (sx * 0.118, 0, 0.509),
            (0.009, 0.158, 0.251),
            "charcoal",
            0.004,
        )
        box(
            tag + "_access",
            (sx * 0.123, 0, 0.509),
            (0.011, 0.148, 0.241),
            "orange",
            0.005,
        )
        box(
            tag + "_latch",
            (sx * 0.129, 0, 0.578),
            (0.008, 0.078, 0.021),
            "darksteel",
            0.003,
        )
        for sy, end in ((-1, "rear"), (1, "nose")):
            key = tag + "_" + end
            cyl(key + "_foot", (sx * 0.135, sy * 0.136, 0.350), 0.009, 0.008, "galv")
            cyl(key + "_cap", (sx * 0.109, sy * 0.109, 0.687), 0.008, 0.007, "silver")
            for j, z in enumerate((0.414, 0.604)):
                cyl(
                    f"{key}_screw{j}",
                    (sx * 0.129, sy * 0.056, z),
                    0.0045,
                    0.004,
                    "silver",
                    "x",
                )
