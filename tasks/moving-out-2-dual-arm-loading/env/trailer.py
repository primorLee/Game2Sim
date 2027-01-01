"""Open roll-up cargo body at a level loading dock. Dimensions in metres."""


def trailer(b, c):
    """Add a docked truck to a scene using full-size box and cylinder builders."""
    # A continuous load-bearing bed keeps small wheels and cartons from catching
    # the plank joints. The dark inlays and countersunk screw heads are cosmetic.
    b("tr_apron", (0, 1.471, -0.097), (2.728, 0.142, 0.142), "darksteel")
    b("tr_sill", (0, 1.449, -0.022), (2.396, 0.098, 0.044), "galv", r=0.002, coll=True)
    b("tr_bed", (0, 4.149, -0.037), (2.476, 5.302, 0.074), "timber", r=0.001, coll=True)
    b("tr_sill_lip", (0, 1.391, -0.046), (2.396, 0.018, 0.055), "steel", r=0.002)
    pitch = 2.476 / 18
    for i in range(1, 18):
        x = -1.238 + pitch * i
        b(f"tr_seam_{i}", (x, 4.149, -0.0008), (0.002, 5.300, 0.002), "charcoal", r=0)
    for i in range(18):
        x = -1.238 + pitch * (i + 0.5)
        joint = 2.34 + ((7 * i + 1) % 17) * 0.214
        b(
            f"tr_endgrain_{i}",
            (x, joint, -0.0008),
            (pitch - 0.002, 0.002, 0.002),
            "charcoal",
            r=0,
        )
        c(f"tr_screw_{i}", (x, 1.628, -0.0008), 0.005, 0.002, "steel", r=0.0003)

    # Composite wall panels, vertical posts, aluminium scuff guards, and
    # a punched tie-down track. Keep the inside faces outside the clear span.
    for side, tag in ((-1, "l"), (1, "r")):

        def panel(
            name,
            x,
            y,
            z,
            width,
            depth,
            height,
            mat,
            r=0.002,
            coll=False,
            *,
            side=side,
            tag=tag,
        ):
            b(
                f"tr_{tag}_{name}",
                (side * x, y, z),
                (width, depth, height),
                mat,
                r=r,
                coll=coll,
            )

        def bolt(
            name,
            x,
            y,
            z,
            rad=0.008,
            thick=0.006,
            mat="silver",
            axis="y",
            *,
            side=side,
            tag=tag,
        ):
            c(f"tr_{tag}_{name}", (side * x, y, z), rad, thick, mat, axis=axis)

        panel("skin", 1.276, 4.160, 1.332, 0.076, 5.280, 2.664, "ivory", coll=True)
        for i in range(7):
            y = 1.622 + i * 0.842
            panel(f"post_{i}", 1.232, y, 1.388, 0.012, 0.060, 2.400, "galv")
            panel(
                f"bead_{i}",
                1.224,
                y - 0.022,
                1.388,
                0.004,
                0.010,
                2.400,
                "silver",
                r=0.001,
            )
        panel("guard", 1.226, 4.16, 0.128, 0.024, 5.28, 0.256, "galv", coll=True)
        panel("guard_edge", 1.212, 4.16, 0.249, 0.008, 5.28, 0.017, "steel")
        panel("skirt", 1.210, 4.16, 0.034, 0.012, 5.28, 0.068, "darksteel")
        panel("guard_strake", 1.209, 4.16, 0.139, 0.010, 5.28, 0.052, "silver")
        panel("cleat", 1.213, 4.16, 0.481, 0.026, 5.28, 0.139, "ply", r=0.004)
        panel("cleat_hi", 1.213, 4.16, 1.585, 0.026, 5.28, 0.100, "ply", r=0.004)
        for i in range(7):
            bolt(
                f"stud_{i}", 1.198, 1.622 + i * 0.842, 0.481, 0.007, 0.004, "steel", "x"
            )

        panel("track", 1.215, 4.16, 0.945, 0.022, 5.28, 0.126, "steel", coll=True)
        for i, z in enumerate((0.891, 0.999)):
            panel(f"track_edge_{i}", 1.201, 4.16, z, 0.006, 5.28, 0.011, "silver")
        for i in range(36):
            panel(
                f"anchor_{i}",
                1.203,
                1.620 + 0.145 * i,
                0.945,
                0.003,
                0.029,
                0.070,
                "black",
                r=0.001,
            )
        panel("cove", 1.217, 4.16, 2.542, 0.042, 5.280, 0.136, "galv")
        panel("return", 1.208, 4.16, 2.491, 0.033, 5.280, 0.021, "darksteel")
        panel("guide", 1.217, 4.16, 2.586, 0.046, 5.280, 0.035, "silver")

        # Rear pillars. The innermost edge is a replaceable black rubber seal.
        panel("pillar", 1.286, 1.448, 1.275, 0.180, 0.150, 2.670, "steel", 0.005, True)
        panel("jamb", 1.284, 1.365, 1.295, 0.156, 0.016, 2.630, "galv")
        panel("outer_fold", 1.371, 1.423, 1.275, 0.027, 0.144, 2.670, "silver")
        panel("seal", 1.202, 1.420, 1.305, 0.022, 0.126, 2.610, "rubber", 0.004)
        panel("inner_fold", 1.222, 1.352, 1.305, 0.016, 0.018, 2.610, "silver")
        panel("inset", 1.331, 1.355, 1.605, 0.047, 0.005, 1.888, "steel", 0.001)
        for i in range(8):
            panel(
                f"reflect_{i}",
                1.331,
                1.351,
                0.802 + 0.232 * i,
                0.037,
                0.004,
                0.224,
                "red" if i % 2 == 0 else "white",
                0.001,
            )
        for i, z in enumerate((0.597, 0.732, 1.555, 1.898, 2.241, 2.554)):
            bolt(f"washer_{i}", 1.263, 1.354, z, 0.014, 0.006, "darksteel")
            bolt(f"nut_{i}", 1.263, 1.349, z, 0.009, 0.006)

        # Grab rail with a stand-off at each end. Both rails are outside
        # the opening and sit just behind the plane of the dock seals.
        for i, z in enumerate((0.856, 1.427)):
            panel(f"bracket_{i}", 1.264, 1.351, z, 0.062, 0.012, 0.108, "steel")
            bolt(f"upper_{i}", 1.264, 1.341, z + 0.038, 0.0065, 0.008)
            bolt(f"lower_{i}", 1.264, 1.341, z - 0.038, 0.0065, 0.008)
            bolt(f"neck_{i}", 1.264, 1.335, z, 0.0145, 0.029)
        bolt("handle", 1.264, 1.324, 1.1415, 0.013, 0.600, "silver", "z")
        bolt("grip", 1.264, 1.324, 1.1415, 0.0138, 0.363, "rubber", "z")

        # Sealed combination light. Recess the lenses in dark elastomer rings.
        panel("light_pocket", 1.294, 1.346, 0.311, 0.124, 0.022, 0.434, "rubber", 0.010)
        for i, (z, mat) in enumerate(
            ((0.186, "white"), (0.311, "redlamp"), (0.436, "amber"))
        ):
            bolt(f"ring_{i}", 1.294, 1.333, z, 0.054, 0.010, "darksteel")
            bolt(f"rim_{i}", 1.294, 1.328, z, 0.048, 0.008, "silver")
            bolt(f"lens_{i}", 1.294, 1.321, z, 0.044, 0.011, mat)
            bolt(f"core_{i}", 1.294, 1.314, z, 0.031, 0.005, mat)
        for i, z in enumerate((0.111, 0.511)):
            for j, x in enumerate((1.252, 1.336)):
                bolt(f"lamp_screw_{i}_{j}", x, 1.332, z, 0.005, 0.006)
        panel("bottom_cap", 1.294, 1.350, 0.028, 0.124, 0.016, 0.060, "darksteel")
        panel("bottom_reflector", 1.294, 1.338, 0.028, 0.104, 0.008, 0.032, "red")

    # Front bulkhead at the far end of the truck. Timber rub boards protect
    # the lower sheet and let the ties on the side walls remain accessible.
    b("tr_bulkhead", (0, 6.880, 1.332), (2.626, 0.080, 2.664), "ivory", coll=True)
    b("tr_toeboard", (0, 6.820, 0.139), (2.476, 0.040, 0.278), "galv")
    for i, x in enumerate((-1.146, -0.574, 0, 0.574, 1.146)):
        b(f"tr_front_rib_{i}", (x, 6.834, 1.446), (0.067, 0.012, 2.336), "galv")
    for i, z in enumerate((0.481, 0.945, 1.585)):
        b(f"tr_board_{i}", (0, 6.818, z), (2.392, 0.028, 0.139), "ply", r=0.003)
        for j, x in enumerate((-1.146, 0, 1.146)):
            c(f"tr_board_stud_{i}_{j}", (x, 6.803, z), 0.007, 0.006, "steel", axis="y")

    # Shallow pressed roof bows, central wiring chase and recessed LED diffusers.
    b("tr_roof", (0, 4.182, 2.696), (2.628, 5.316, 0.080), "white", coll=True)
    for i in range(9):
        b(f"tr_bow_{i}", (0, 1.656 + i * 0.626, 2.643), (2.472, 0.054, 0.026), "galv")
    b("tr_chase", (0, 4.180, 2.642), (0.062, 5.320, 0.028), "ivory")
    for i, y in enumerate((2.595, 4.473, 6.351)):
        b(f"tr_led_frame_{i}", (0, y, 2.639), (0.841, 0.134, 0.034), "steel", r=0.009)
        b(f"tr_led_bezel_{i}", (0, y, 2.621), (0.817, 0.118, 0.012), "ivory", r=0.005)
        b(f"tr_led_{i}", (0, y, 2.613), (0.758, 0.094, 0.006), "light", r=0.002)
        for j, x in enumerate((-0.397, 0.397)):
            b(f"tr_led_clip_{i}_{j}", (x, y, 2.619), (0.018, 0.119, 0.012), "galv")

    # Outer roll-up header, weather strip, corner gussets and five red markers.
    b(
        "tr_header",
        (0, 1.440, 2.7045),
        (2.766, 0.170, 0.189),
        "galv",
        r=0.005,
        coll=True,
    )
    b("tr_weather", (0, 1.344, 2.621), (2.405, 0.022, 0.022), "rubber")
    b("tr_drip", (0, 1.348, 2.778), (2.766, 0.038, 0.033), "silver")
    b("tr_lip", (0, 1.351, 2.650), (2.766, 0.012, 0.034), "steel", r=0.002)
    for i, x in enumerate((-1.288, -0.182, 0, 0.182, 1.288)):
        b(
            f"tr_marker_seal_{i}",
            (x, 1.346, 2.713),
            (0.117, 0.018, 0.061),
            "black",
            r=0.008,
        )
        b(
            f"tr_marker_{i}",
            (x, 1.329, 2.713),
            (0.095, 0.017, 0.041),
            "redlamp",
            r=0.007,
        )
    for side, tag in ((-1, "l"), (1, "r")):
        b(
            f"tr_gusset_{tag}",
            (side * 1.178, 1.341, 2.665),
            (0.073, 0.016, 0.182),
            "steel",
        )
        for i, z in enumerate((2.60, 2.73)):
            c(
                f"tr_corner_bolt_{tag}_{i}",
                (side * 1.178, 1.33, z),
                0.010,
                0.007,
                "silver",
                axis="y",
            )
        for i in range(4):
            b(
                f"tr_top_tape_{tag}_{i}",
                (side * (0.396 + i * 0.208), 1.353, 2.715),
                (0.203, 0.004, 0.043),
                "white" if i % 2 else "red",
                r=0.001,
            )
