"""Grain elevator, instrument panel, workshop and exposed timber."""

from math import cos, pi, sin
from random import Random

from env.mill import (
    BLACK,
    BRASS,
    ENAMEL,
    IRON,
    MILK,
    RED,
    STEEL,
    TEAL,
    bolt,
    part,
    pipe,
    v,
)


def install(w):
    # The short part of the hopper directly behind the receiving plate.
    def box(p, s, c, mat="paint", **kw):
        part(w, p, s, c, mat=mat, **kw)

    def cyl(p, r, h, c, mat="metal", **kw):
        part(w, p, (r, h), c, "cylinder", mat, **kw)

    for x in (0.24, 0.625):
        box((x, 0.346, 0.152), (0.014, 0.021, 0.152), TEAL, solid=True)
        box((x, 0.346, 0.006), (0.032, 0.037, 0.006), STEEL, "metal")
        for dx in (-0.023, 0.023):
            bolt(w, x + dx, 0.322, 0.013, 0.004)
    box((0.435, 0.345, 0.193), (0.222, 0.042, 0.098), TEAL, solid=True)
    box((0.435, 0.301, 0.193), (0.214, 0.003, 0.089), ENAMEL)
    box((0.435, 0.296, 0.193), (0.206, 0.002, 0.082), MILK)
    # Work order panel, tilted numerical labels, independent indicators.
    box((0.359, 0.291, 0.198), (0.12, 0.004, 0.069), IRON)
    box(
        (0.359, 0.286, 0.238),
        (0.111, 0.019, 0.0005),
        "1 1 1",
        "horizon",
        euler="1.570796 0 0",
    )
    for i in range(4):
        x = 0.278 + 0.054 * i
        box((x, 0.285, 0.191), (0.022, 0.003, 0.019), BLACK)
        box((x, 0.280, 0.191), (0.019, 0.002, 0.016), IRON, name=f"cell{i}")
        box((x, 0.285, 0.148), (0.022, 0.003, 0.021), BLACK)
        box(
            (x, 0.280, 0.148),
            (0.019, 0.019, 0.001),
            "1 1 1",
            "order_plate",
            name=f"order{i}",
            euler="1.570796 0 0",
        )
    for x in (0.237, 0.632):
        for z in (0.122, 0.264):
            pipe(w, (x, 0.294, z), (x, 0.29, z), 0.0035)
    for radius, y, color in [
        (0.068, 0.291, IRON),
        (0.062, 0.283, BRASS),
        (0.057, 0.279, BLACK),
        (0.052, 0.276, MILK),
    ]:
        pipe(w, (0.556, y + 0.01, 0.194), (0.556, y, 0.194), radius, color)
    for i in range(25):
        a = i * pi * 1.5 / 24 - 0.25 * pi

        def endpoint(r, a=a):
            return (0.556 - r * cos(a), 0.275, 0.194 + r * sin(a))

        pipe(
            w,
            endpoint(0.037 if i % 4 == 0 else 0.042),
            endpoint(0.047),
            0.0012,
            IRON if i < 20 else RED,
        )
    for level in range(5):
        angle = -pi / 4 + level * 3 * pi / 8
        needle = pipe(
            w,
            (0.556, 0.274, 0.194),
            (0.556 - 0.042 * cos(angle), 0.274, 0.194 + 0.042 * sin(angle)),
            0.0017,
            RED,
        )
        needle.set("name", f"needle{level}")
    pipe(w, (0.556, 0.276, 0.194), (0.556, 0.272, 0.194), 0.005, IRON)
    # Twin steel storage drums. Rolled seams, top covers and flanged pipes.
    for i, x in enumerate((0.316, 0.552)):
        color = TEAL if i == 0 else RED
        cyl((x, 0.465, 0.391), 0.105, 0.231, STEEL, solid=True)
        for j in range(13):
            cyl((x, 0.465, 0.19 + j * 0.034), 0.108, 0.0023, ".51 .55 .536")
        cyl((x, 0.465, 0.488), 0.109, 0.057, color, "paint")
        for z in (0.432, 0.542, 0.622, 0.177):
            cyl((x, 0.465, z), 0.111, 0.004, IRON if z < 0.2 else STEEL)
        cyl((x, 0.465, 0.629), 0.103, 0.004, color, "paint")
        cyl((x, 0.465, 0.638), 0.054, 0.006, IRON)
        cyl((x, 0.465, 0.649), 0.049, 0.005, STEEL)
        for j in range(12):
            a = j * pi / 6
            bolt(w, x + cos(a) * 0.095, 0.465 + sin(a) * 0.095, 0.634)
        cyl((x, 0.465, 0.695), 0.025, 0.041, RED)
        for z in (0.676, 0.72):
            cyl((x, 0.465, z), 0.033, 0.004, BRASS)
        pipe(w, (x, 0.465, 0.735), (x, 1.15, 0.735), 0.026, RED)
        for dy in (0.54, 0.91, 1.14):
            pipe(w, (x, dy, 0.735), (x, dy + 0.02, 0.735), 0.032, IRON)
        part(w, (x, 0.465, 0.735), (0.026,), RED, "sphere", "metal")
        box(
            (x, 0.354, 0.489),
            (0.058, 0.058, 0.002),
            "1 1 1",
            "wmark" if i == 0 else "cmark",
            euler="1.570796 0 0",
        )
        for dx in (-0.072, 0.072):
            box((x + dx, 0.438, -0.24), (0.014, 0.025, 0.406), TEAL)
    # Enamel recipe and poultry signs on the central mounting rail.
    box((0.435, 0.374, 0.547), (0.024, 0.025, 0.111), TEAL)
    box((0.435, 0.342, 0.590), (0.072, 0.009, 0.072), BRASS, "metal")
    box(
        (0.435, 0.331, 0.590),
        (0.068, 0.068, 0.002),
        "1 1 1",
        "hen_plate",
        euler="1.570796 0 0",
    )
    for dx in (-0.062, 0.062):
        for dz in (-0.062, 0.062):
            pipe(
                w,
                (0.435 + dx, 0.329, 0.590 + dz),
                (0.435 + dx, 0.327, 0.590 + dz),
                0.003,
                BRASS,
            )
    box((0.435, 0.342, 0.328), (0.184, 0.018, 0.036), BRASS, "metal")
    box(
        (0.435, 0.323, 0.328),
        (0.179, 0.032, 0.001),
        "1 1 1",
        "queue_plate",
        euler="1.570796 0 0",
    )
    for x in (0.15, 0.703):
        pipe(w, (x, 0.44, -0.7), (x, 0.44, 0.46), 0.022, BRASS)
        for z in (0.08, 0.135, 0.34, 0.425):
            cyl((x, 0.44, z), 0.029, 0.009, IRON)
        part(w, (x, 0.44, 0.46), (0.022,), BRASS, "sphere", "metal")
        pipe(w, (x, 0.44, 0.46), (x, 0.608, 0.46), 0.022, BRASS)
        pipe(w, (x, 0.608, 0.46), (0.4, 0.608, 0.46), 0.019, BRASS)
        part(w, (x, 0.608, 0.46), (0.022,), BRASS, "sphere", "metal")
    for j in range(8):
        box((0.437, 0.399, 0.325 + j * 0.038), (0.034, 0.006, 0.004), IRON)
    # Cable conduit, inlet flanges and the panel's mounting rail.
    for x in (0.26, 0.609):
        pipe(w, (x, 0.34, 0.07), (x, 0.444, 0.07), 0.021)
        pipe(w, (x, 0.444, 0.07), (x, 0.444, 0.199), 0.021)
        part(w, (x, 0.444, 0.07), (0.021,), STEEL, "sphere", "metal")
        for z in (0.107, 0.154):
            cyl((x, 0.444, z), 0.029, 0.004, BRASS)
    for x in (0.316, 0.552):
        for z in (0.413, 0.567):
            for j in range(7):
                angle = -2.78 + j * 0.395
                point = (x + 0.105 * cos(angle), 0.465 + 0.105 * sin(angle), z)
                part(w, point, (0.0031,), STEEL, "sphere", "metal")


def building(w):
    rng = Random(120)

    def box(p, s, c, mat="oak", **kw):
        part(w, p, s, c, mat=mat, **kw)

    box((0, 0, -0.852), (4, 4, 0.032), ".85 .805 .76", "slab", solid=True)
    for i in range(25):
        # Wide openings above the sill look out over farmland.
        p = -2.3 + 0.18 * i
        shade = v([rng.uniform(0.69, 0.85), rng.uniform(0.665, 0.785), 0.653])
        box((p, 1.18, -0.325), (0.089, 0.034, 0.5), shade)
        box((-0.85, p, -0.325), (0.034, 0.089, 0.5), shade)
    for z in (0.18, 1.39):
        box((0, 1.17, z), (2.35, 0.056, 0.044), ".68 .59 .5")
        box((-0.846, 0, z), (0.056, 2.35, 0.044), ".68 .59 .5")
    for i in range(-3, 4):
        x = i * 0.75
        box((x, 1.155, 0.56), (0.052, 0.058, 1.38), ".69 .53 .39")
        box((-0.835, x, 0.56), (0.058, 0.052, 1.38), ".69 .53 .39")
        box((x + 0.375, 1.17, 0.78), (0.011, 0.015, 0.56), MILK, "paint")
        box((-0.84, x + 0.375, 0.78), (0.015, 0.011, 0.56), MILK, "paint")
    box((0, 1.17, 0.811), (2.35, 0.018, 0.012), MILK, "paint")
    box((-0.84, 0, 0.811), (0.018, 2.35, 0.012), MILK, "paint")
    # Crates on the timber store rack and strapped steel reserve drums.
    for row, h in enumerate((-0.72, -0.25, 0.22)):
        box((-0.545, 0.13, h), (0.187, 0.77, 0.024), ".96 .76 .58")
        for j in range(4):
            x, y, z = -0.54, -0.44 + j * 0.375, h + 0.17
            if (row, j) in ((1, 2), (0, 1), (2, 3)):
                continue
            for yy in (-0.133, 0.133):
                box((x, y + yy, z), (0.142, 0.012, 0.141), ".63 .53 .41")
                for xx in (-0.137, 0.137):
                    box((x + xx, y + yy, z), (0.012, 0.02, 0.142), ".89 .82 .68")
            for k in range(4):
                box(
                    (x + 0.155, y, z - 0.108 + k * 0.067),
                    (0.012, 0.14, 0.029),
                    v((0.76 + rng.random() * 0.19, 0.66, 0.47)),
                )
            if (j + row) % 3:
                # Occasional stencilled lot badges on the outward face (+X).
                box(
                    (x + 0.171, y, z),
                    (0.057, 0.057, 0.003),
                    "1 1 1",
                    "wmark" if (j // 2 + row) % 2 else "cmark",
                    quat="0.5 0.5 0.5 0.5",
                )
                continue
            box((x + 0.17, y, z), (0.002, 0.053, 0.033), MILK, "paint")
            for k in range(16):
                box(
                    (x + 0.173, y - 0.037 + 0.0046 * k, z),
                    (0.0008, rng.uniform(0.0006, 0.002), 0.021),
                    IRON,
                    "paint",
                )
    for i in (-0.724, -0.355):
        for j in (-0.603, 0.862):
            box((i, j, -0.105), (0.02, 0.022, 0.71), TEAL, "metal")
    for z in (-0.81, -0.397, 0.011):
        box((1.185, 0.932, z), (0.377, 0.132, 0.009), ".79 .61 .43")
    for x in (0.816, 1.55):
        for y in (0.812, 1.05):
            box((x, y, -0.31), (0.014, 0.016, 0.51), TEAL, "metal")
            for z in (-0.78, -0.37, 0.04):
                pipe(w, (x, y - 0.019, z), (x, y - 0.012, z), 0.006, BRASS)
    for j in range(4):
        x = 0.93 + 0.17 * j
        for k in range(2):
            if (j, k) in ((1, 1), (3, 0)):
                continue
            z = -0.607 + 0.413 * k
            band = (TEAL, RED, TEAL, BRASS)[(j + k) % 4]
            part(w, (x, 0.93, z), (0.078, 0.194), ".77 .68 .51", "cylinder", "metal")
            for a in (-0.166, -0.146, 0.146, 0.166):
                part(w, (x, 0.93, z + a), (0.079, 0.005), band, "cylinder")
