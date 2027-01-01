"""The fixed cooking station and workshop surrounding the simulated work area."""

from math import cos, pi, sin

from visuals import (
    ash,
    bark,
    beam,
    board,
    box,
    brass,
    bump,
    burnished,
    flagstone,
    gradient,
    granite,
    iron,
    lathe,
    light,
    link,
    material,
    mesh,
    node,
    noise,
    plank,
    ring,
    rng,
    rod,
    scan,
    shader,
    stone,
    tube,
    uniform,
    wood,
)

wrought = scan(
    "Blackened steel", "rusty_metal_03", (3, 3, 3), (0.32, 0.28, 0.245), 0.78
)
coal = material("Coals", (0.02, 0.011, 0.009), 0.9)
heat = gradient(
    coal,
    noise(coal, 56, 4, 0.5),
    [
        (0.32, (0.0002, 0, 0)),
        (0.46, (0.007, 0.0002, 0.0001)),
        (0.53, (0.1, 0.003, 0.0001)),
        (0.628, (0.9, 0.079, 0.003)),
        (0.76, (1, 0.41, 0.012)),
    ],
)
link(coal, heat, shader(coal).inputs["Emission Color"])
shader(coal).inputs["Emission Strength"].default_value = 1.8
bump(coal, noise(coal, 220), 0.66, 0.002)
ember = material("Ember", (1, 0.145, 0.008), glow=9)
wick = material("Flame core", (1, 0.54, 0.15), glow=11)


def flame_material():
    mat = material("Firelight", (1, 0.12, 0.005))
    tc = node(mat, "TexCoord").outputs["Generated"]
    height = node(mat, "SeparateXYZ")
    link(mat, tc, height.inputs[0])
    radiance = gradient(
        mat,
        height.outputs[2],
        [(0, (1, 0.16, 0.003)), (0.28, (1, 0.43, 0.022)), (0.8, (1, 0.042, 0.001))],
    )
    emission = node(mat, "Emission")
    emission.inputs[1].default_value = 4.2
    link(mat, radiance, emission.inputs[0])
    fade = gradient(
        mat, height.outputs[2], [(0, (0.72,) * 3), (0.39, (0.33,) * 3), (1, (0,) * 3)]
    )
    mix = node(mat, "MixShader")
    link(mat, fade, mix.inputs[0])
    link(mat, node(mat, "BsdfTransparent").outputs[0], mix.inputs[1])
    link(mat, emission.outputs[0], mix.inputs[2])
    link(mat, mix.outputs[0], mat.node_tree.nodes.get("Material Output").inputs[0])
    return mat


fire = flame_material()


def tongue(loc, h, r):
    phase = uniform(-pi, pi)
    vertices = []
    faces = []
    n = 10
    for j in range(14):
        t = j / 13
        f = (1.003 - t) ** 1.15 * (1 + 0.21 * sin(t * 13 + phase))
        cx = h * t * (0.18 * sin(phase + t * 5) + 0.08 * sin(t * 11))
        cy = h * t * 0.13 * cos(phase + t * 6)
        for k in range(n):
            a = 2 * pi * k / n
            vertices.append((cx + r * f * cos(a), cy + r * f * sin(a), h * t))
            if j:
                i = (j - 1) * n + k
                l = (j - 1) * n + (k + 1) % n
                faces.append((i, l, l + n, i + n))
    o = mesh("Flame", vertices, faces, fire, True)
    o.location = loc


def fire_bed():
    box("Hearth lining", (0, -0.572, 0.632), (0.779, 0.414, 0.035), ash, 0.008)
    for j in range(5):
        for i in range(15):
            loc = (
                (i - 7) * 0.049 + uniform(-0.01, 0.01),
                -0.398 - 0.072 * j + uniform(-0.012, 0.012),
                uniform(0.64, 0.663),
            )
            stone(
                "Coal",
                loc,
                (uniform(0.023, 0.04), uniform(0.025, 0.048), uniform(0.022, 0.039)),
                rng.choice([ash, coal, coal]),
                0.32,
                2,
            )
    for i in range(195):
        radius = uniform(0.004, 0.017)
        stone(
            "Ash crust",
            (uniform(-0.373, 0.372), uniform(-0.408, -0.362), uniform(0.646, 0.678)),
            (radius * 1.35, radius, radius * 0.82),
            rng.choice([ash, coal, ash, ash]),
            0.48,
            2,
        )
    for i in range(9):
        x = (i - 4) * 0.076
        y = uniform(-0.592, -0.528)
        rod(
            "Smouldering log",
            (x - 0.04, y - 0.127, 0.684),
            (x + 0.04, y + 0.125, 0.665),
            uniform(0.021, 0.034),
            ash,
            12,
            0.003,
        )
        for j in range(6):
            t = uniform(-0.07, 0.06)
            z = uniform(0.685, 0.703)
            tube(
                "Fissure",
                [
                    (x + t * 0.27, t + y, z),
                    (x + 0.008 + t * 0.29, t + y + 0.02, z + 0.003),
                    (x + 0.018 + t * 0.3, t + y + 0.035, z - 0.003),
                ],
                0.0015,
                ember,
            )
    for i in range(64):
        tongue(
            (uniform(-0.36, 0.35), uniform(-0.665, -0.416), 0.676),
            uniform(0.022, 0.123),
            uniform(0.008, 0.021),
        )
    for j in range(4):
        x = -0.284 + 0.183 * j
        light("Bed of coals", (x, -0.551, 0.72), 5.4, (1, 0.182, 0.023), 0.066)
    for i in range(34):
        x = uniform(-0.37, 0.37)
        y = uniform(-0.694, -0.41)
        z = uniform(0.684, 0.823)
        rod(
            "Spark",
            (x, y, z),
            (x + 0.0005, y, z + uniform(0.001, 0.0038)),
            0.00056,
            ember,
            5,
        )


def chain(x, y, z, links):
    for i in range(links):
        angle = i * pi / 2 + 0.32
        ring(
            (x, y, z - 0.03 * i),
            0.011,
            0.019,
            0.0037,
            burnished,
            (pi / 2, 0, angle),
            "Chain link",
        )


def hearth(boxes):
    for name, loc, dims in boxes:
        if name.startswith("grate"):
            box("Grate", loc, dims, burnished, 0.002)
        elif name.startswith(("backrail", "frame", "pillar")):
            box("Rack", loc, dims, iron, 0.003)
        elif name == "floor":
            box("Flagstones", loc, dims, flagstone, 0)
        elif name == "board":
            box("Prep board", loc, dims, board, 0.008)
        elif name == "tray":
            box("Serving platter", loc, dims, burnished, 0.012)
        elif name.startswith("leg"):
            box("Trestle", loc, dims, wood, 0.005)
    for x in (-0.75, 0.75):
        for i in range(4):
            box(
                "Work top",
                (x * 1.02, -0.42 - i * 0.16, 0.653),
                (0.677, 0.158, 0.062),
                plank,
                0.005,
            )
        for y in (-0.418, -0.906):
            box("Apron", (x * 1.02, y, 0.569), (0.564, 0.055, 0.116), wood, 0.004)
            box("Stretchers", (x * 1.02, y, 0.156), (0.586, 0.057, 0.065), wood)
        for i in range(4):
            box(
                "Shelf",
                (x * 1.02, -0.47 - i * 0.131, 0.203),
                (0.587, 0.126, 0.033),
                plank,
            )
        for dx in (-0.275, 0.275):
            box(
                "Steel tie",
                (x * 1.02 + dx, -0.355, 0.579),
                (0.064, 0.023, 0.154),
                wrought,
                0.005,
            )
            for z in (0.534, 0.619):
                rod(
                    "Pin",
                    (x * 1.02 + dx, -0.342, z),
                    (x * 1.02 + dx, -0.332, z),
                    0.009,
                    brass,
                    10,
                    0.002,
                )
    shift = next(p[0] + 0.75 for n, p, _ in boxes if n == "tray")
    for x in (-1.009 + shift, -0.491 + shift):
        box("Tray end", (x, -0.59, 0.713), (0.012, 0.36, 0.023), burnished, 0.005)
        tube(
            "Tray grip",
            [
                (x, -0.66, 0.716),
                (x, -0.64, 0.745),
                (x, -0.54, 0.745),
                (x, -0.52, 0.716),
            ],
            0.006,
            brass,
        )
    for y in (-0.41, -0.77):
        box(
            "Tray lip",
            (-0.75 + shift, y, 0.713),
            (0.51, 0.009, 0.023),
            burnished,
            0.004,
        )
    for x in (0.501, 0.998):
        for y in (-0.44, -0.774):
            rod("Inlaid brass peg", (x, y, 0.711), (x, y, 0.7141), 0.004, brass)
    # Dry-stone surround with an opening for the log pile.
    for i in range(4):
        for s in (-1, 1):
            box(
                "Hearth pier",
                (s * 0.344, -0.631, 0.06 + i * 0.119),
                (0.154, 0.584, 0.117),
                granite,
                0.012,
                (0, 0, uniform(-0.016, 0.016)),
            )
    box("Hearth slab", (0, -0.63, 0.51), (0.837, 0.587, 0.086), granite, 0.01)
    for i in range(5):
        box(
            "Lintel",
            ((i - 2) * 0.168, -0.634, 0.59),
            (0.165, 0.586, 0.08),
            granite,
            0.009,
            (0, 0, uniform(-0.009, 0.009)),
        )
    box("Firewood recess", (0, -0.802, 0.22), (0.6, 0.04, 0.482), ash, 0)
    for j in range(4):
        for i in range(5 - j % 2):
            x = (i - 2 + j % 2 * 0.5) * 0.098 + uniform(-0.008, 0.008)
            log(
                x,
                -0.574 + uniform(-0.031, 0.016),
                0.053 + j * 0.084,
                uniform(0.09, 0.096),
                0.41,
            )
    fire_bed()
    for i in range(6):
        x = (i - 2.5) * 0.15
        box("Slot divider", (x, -0.55, 0.751), (0.009, 0.295, 0.03), iron, 0.002)
    # Five small brass index marks on the operator-facing rail.
    for i in range(5):
        x = (i - 2) * 0.15
        box("Escutcheon", (x, -0.39, 0.748), (0.062, 0.007, 0.033), brass, 0.003)
        for n in range(i + 1):
            xx = x + (n - i / 2) * 0.006
            box(
                "Incised tally",
                (xx, -0.3863, 0.748),
                (0.0027, 0.001, 0.017),
                iron,
                0.0004,
                (0, -0.16, 0),
            )
        for dx in (-0.024, 0.024):
            rod(
                "Rivet",
                (x + dx, -0.388, 0.748),
                (x + dx, -0.384, 0.748),
                0.0024,
                burnished,
                10,
            )
    for s in (-1, 1):
        x = s * 0.402
        box("Rack foot", (x, -0.559, 0.724), (0.023, 0.426, 0.033), iron, 0.003)
        for y in (-0.39, -0.75):
            box("Rack support", (x, y, 0.677), (0.031, 0.041, 0.107), iron, 0.0025)
            box("Collar", (x, y, 0.64), (0.042, 0.054, 0.021), brass)
        finial = [
            (0.028, 0),
            (0.028, 0.01),
            (0.02, 0.015),
            (0.017, 0.024),
            (0.024, 0.034),
            (0.002, 0.085),
        ]
        lathe("End finial", (x, -0.765, 1.104), finial, burnished, 8, False)
        for z in (0.792, 1.057, 1.102):
            box("Rail collar", (x, -0.765, z), (0.043, 0.043, 0.009), brass, 0.001)
        chain(x, -0.729, 1.064, 7)
        tube(
            "S hook",
            [
                (x, -0.729, 0.87),
                (x, -0.74, 0.849),
                (x, -0.713, 0.832),
                (x, -0.69, 0.852),
            ],
            0.005,
            iron,
        )
        rod("Hinge", (x, -0.41, 0.716), (x, -0.36, 0.716), 0.011, brass, 12, 0.002)
        beam(
            "Brace",
            (x, -0.744, 0.953),
            (x, -0.59, 0.731),
            0.016,
            0.013,
            burnished,
            0.002,
        )
    for j in range(5):
        left = -0.42
        for right in [-0.194, 0.189, 0.42] if j % 2 == 0 else [-0.04, 0.42]:
            mid = (right + left) / 2
            box(
                "Masonry back",
                (mid, -0.914 + uniform(-0.002, 0.002), 0.692 + j * 0.118),
                (right - left - 0.002, 0.158, 0.116),
                granite,
                0.011,
                (0, 0, uniform(-0.01, 0.01)),
            )
            left = right
    box("Mantel", (0, -0.912, 1.254), (0.89, 0.235, 0.063), granite, 0.009)


def log(x, y, z, d, l):
    r = d / 2
    rod("Split wood", (x, y - l / 2, z), (x, y + l / 2, z), r, bark, 11, 0.002)
    rod("Cut end", (x, y + l / 2, z), (x, y + l / 2 + 0.002, z), r * 0.88, board, 11)
    tube(
        "Split",
        [
            (x + r * 0.65, y + l / 2 + 0.0025, z + r * 0.55),
            (x, y + l / 2 + 0.0026, z),
            (x - r * 0.36, y + l / 2 + 0.0026, z + 0.009),
        ],
        0.0014,
        ash,
    )
