"""Open front cutaway of a small apartment, looking through to the delivery lane."""


def pickup_room(b, c):
    # Slab is at z=0. Veneer and inlaid seams stay flush within a millimetre.
    for i in range(24):
        x = (i - 11.5) * 0.19
        b(
            None,
            (x, -3.125, 0.00045),
            (0.189, 4.05, 0.0009),
            ("oak", "timber", "oak")[i % 3],
        )
        for y in (-4.45 + (i % 4) * 0.38, -2.62 + (i % 4) * 0.38):
            b(None, (x, y, 0.00092), (0.189, 0.003, 0.00008), "walnut")
    for s in (-1, 1):
        b(None, (s * 2.35, -3.125, 1.26), (0.14, 4.05, 2.52), "wall", coll=True)
        b(None, (s * 1.789, -1.13, 1.26), (1.242, 0.14, 2.52), "wall", coll=True)
        b(None, (s * 1.15, -1.13, 1.26), (0.04, 0.225, 2.52), "oak", coll=True)
        b(None, (s * 1.207, -1.212, 1.26), (0.079, 0.028, 2.52), "ivory", coll=True)
        b(None, (s * 2.261, -3.18, 0.475), (0.038, 3.94, 0.95), "band", coll=True)
        for z, h in ((0.065, 0.13), (0.95, 0.049), (2.45, 0.14)):
            b(None, (s * 2.235, -3.18, z), (0.055, 3.94, h), "ivory", coll=True)
            b(None, (s * 1.741, -1.226, z), (0.989, 0.052, h), "ivory", coll=True)
        for i in range(12):
            b(
                None,
                (s * 2.235, -1.36 - i * 0.335, 0.47),
                (0.024, 0.031, 0.78),
                "steel",
                coll=True,
            )
        # Recessed fixed oak bookcase, empty on moving day.
        b(None, (s * 1.735, -1.236, 1.046), (0.87, 0.056, 2.09), "walnut", coll=True)
        for t in (-1, 1):
            b(
                None,
                (s * 1.735 + t * 0.417, -1.458, 1.045),
                (0.036, 0.39, 2.09),
                "oak",
                coll=True,
            )
        for z in (0.105, 0.505, 0.903, 1.298, 1.678, 2.075):
            b(None, (s * 1.735, -1.454, z), (0.8, 0.39, 0.033), "oak", coll=True)
        # Framed rigid geometric enamel wall panels with a projecting rail.
        for j in range(2):
            y = -2.46 - j * 1.39
            b(None, (s * 2.24, y, 1.692), (0.08, 0.872, 0.999), "walnut", coll=True)
            b(None, (s * 2.194, y, 1.692), (0.012, 0.797, 0.924), "ivory", coll=True)
            b(
                None,
                (s * 2.185, y, 1.692),
                (0.006, 0.64, 0.766),
                "teal" if j else "band",
                coll=True,
            )
            c(
                None,
                (s * 2.179, y + 0.084, 1.791),
                0.164,
                0.006,
                "yellow" if j else "orange",
                "x",
                coll=True,
            )
            for k in range(4):
                b(
                    None,
                    (s * 2.175, y, 1.38 + k * 0.055),
                    (0.006, 0.64, 0.028),
                    "ply",
                    coll=True,
                )
        # Built-in window seat with overhanging top and open cubbies.
        for z in (0.115, 0.509):
            b(None, (s * 2.002, -3.291, z), (0.438, 2.38, 0.043), "oak", coll=True)
        for j in range(5):
            b(
                None,
                (s * 2.014, -2.122 - j * 0.585, 0.247),
                (0.409, 0.038, 0.494),
                "walnut",
                coll=True,
            )
