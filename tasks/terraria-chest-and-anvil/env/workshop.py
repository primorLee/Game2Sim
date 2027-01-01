"""Forge and craft bench with independently posed iron and lead stock."""

from math import cos, pi, sin

import bpy
from visuals import (
    ash,
    bevel,
    board,
    box,
    brass,
    bump,
    burnished,
    copper,
    flagstone,
    gradient,
    iron,
    lathe,
    light,
    link,
    material,
    mesh,
    mottled,
    node,
    noise,
    obj,
    plank,
    ring,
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
stock = scan("Split oak", "rough_wood", (1.3, 0.49, 1.72), (1.24, 0.72, 0.34))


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


velvet = mottled(
    "Indigo velvet", (0.003, 0.006, 0.019), (0.03, 0.061, 0.164), 53, 0, 0.72, 352
)
silver = mottled(
    "Chilled iron", (0.21, 0.257, 0.271), (0.775, 0.794, 0.791), 180, 0.78, 0.318, 490
)
pewter = mottled(
    "Oxidized lead", (0.019, 0.026, 0.066), (0.086, 0.142, 0.285), 88, 0.62, 0.37, 490
)
felt = mottled(
    "Midnight green buckskin",
    (0.003, 0.014, 0.016),
    (0.014, 0.086, 0.078),
    15,
    0,
    0.73,
    365,
)
saddle = mottled(
    "Tanned saddle leather",
    (0.039, 0.01, 0.004),
    (0.25, 0.079, 0.021),
    18,
    0,
    0.59,
    244,
)
glint = material("Gold damascene", (0.94, 0.596, 0.195), 0.286, 0.48)
oxide = material("Iron oxide stamp", (0.014, 0.023, 0.028), 0.373, 0.33)
flint = mottled(
    "Blue firebrick", (0.033, 0.042, 0.047), (0.157, 0.145, 0.114), 19, 0.05, 0.73, 127
)
redbrick = mottled(
    "Fire clay", (0.042, 0.017, 0.009), (0.33, 0.103, 0.04), 17, 0, 0.71, 170
)
clinker = mottled(
    "Kiln stone", (0.11, 0.063, 0.036), (0.365, 0.211, 0.105), 34, 0, 0.77
)
bone = material("Pale inlay", (0.94, 0.85, 0.555), 0.4, 0.26)


def lettering(word, loc, sz, mat, parent=None, front=False):
    t = bpy.data.curves.new("Foundry stamp", "FONT")
    t.body = word
    t.align_x = "CENTER"
    t.align_y = "CENTER"
    t.size = sz
    t.extrude = 0.00016
    t.bevel_depth = 0.000075
    o = obj(word, t, mat)
    o.location = loc
    o.rotation_euler = (pi / 2 if front else 0, 0, pi)
    if parent:
        o.parent = parent
    return o


def fillet(x, y, z, w, h, corner, r, mat, parent=None):
    pts = []
    for a, b, start in [(1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)]:
        for j in range(5):
            ang = (start + j / 4) * pi / 2
            pts.append(
                (
                    x + a * (w * 0.5 - corner) + corner * cos(ang),
                    y + b * (h * 0.5 - corner) + corner * sin(ang),
                    z,
                )
            )
    o = tube("Inset", pts, r, mat, True)
    if parent:
        o.parent = parent


def ingot(name):
    lead = name.startswith("Pb")
    alloy = pewter if lead else silver
    stamp = bone if lead else oxide
    verts = []
    for z, s in ((-0.023, 1.0), (-0.019, 1), (0.018, 0.955), (0.023, 0.872)):
        for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            verts.append((0.030 * s * a, 0.050 * s * b, z))
    faces = [(3, 2, 1, 0), (12, 13, 14, 15)]
    for j in (0, 4, 8):
        for i in range(4):
            a, b = j + i, j + (i + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    bar = bevel(mesh(name, verts, faces, alloy), 0.0021, 4)
    mark = name[:2]
    lettering(mark, (0, 0, 0.02313), 0.032, stamp, bar)
    fillet(0, 0, 0.023, 0.043, 0.069, 0.006, 0.00051, stamp, bar)
    for s in (-1, 1):
        o = box(
            "Hallmark",
            (0, 0.023 * s, 0.02304),
            (0.005, 0.005, 0.00027),
            stamp,
            0,
            (0, 0, pi / 4),
        )
        o.parent = bar
        for dx in (-0.011, 0.011):
            o = box("Dash", (dx, 0.023 * s, 0.02306), (0.011, 0.001, 0.00026), stamp, 0)
            o.parent = bar
    lettering(mark, (0, 0.04925, -0.006), 0.019, stamp, bar, True)
    return bar


def bench(boxes):
    for name, loc, dims in boxes:
        x, y, z = loc
        if name == "floor":
            box("Stone floor", loc, dims, flagstone, 0)
        if name.startswith("leg"):
            box("Trestle", loc, dims, wood, 0.008)
            for h in (0.055, 0.465):
                box("Wrought shoes", (x, y, h), (0.133, 0.133, 0.058), wrought, 0.005)
                rod("Bolt", (x, y + 0.065, h), (x, y + 0.076, h), 0.01, brass, 8, 0.001)
        if name in ["board", "tray", "output"]:
            box(
                "Solid oak border",
                (x, y, z - 0.002),
                (dims[0], dims[1], 0.026),
                board,
                0.006,
            )
            box(
                "Edging",
                (x, y, z + 0.009),
                (dims[0] - 0.006, dims[1] - 0.006, 0.008),
                brass,
                0.003,
            )
            box(
                "Bench mat",
                (x, y, z + 0.012),
                (dims[0] - 0.011, dims[1] - 0.011, 0.006),
                felt if name == "board" else saddle if name == "tray" else velvet,
                0.003,
            )
            for d in (0.036, 0.043):
                fillet(x, y, 0.714, dims[0] - d, dims[1] - d, 0.018, 0.00085, glint)
            for a in (-1, 1):
                for b in (-1, 1):
                    u = x + a * (dims[0] / 2 - 0.029)
                    v = y + b * (dims[1] / 2 - 0.029)
                    rod(
                        "Tack", (u, v, 0.713), (u, v, 0.715), 0.0044, brass, 14, 0.00065
                    )
            if name == "board":
                for u, v in [
                    (0.35, -0.497),
                    (0.53, -0.497),
                    (0.71, -0.497),
                    (0.89, -0.497),
                    (0.44, -0.634),
                    (0.62, -0.634),
                    (0.8, -0.634),
                ]:
                    fillet(u, v, 0.7139, 0.092, 0.121, 0.012, 0.00065, brass)
                    for j in (-1, 1):
                        box(
                            "Gauge mark",
                            (u + j * 0.05, v, 0.714),
                            (0.005, 0.005, 0.00042),
                            glint,
                            0,
                            (0, 0, pi / 4),
                        )
            elif name == "tray":
                for j, (u, v) in enumerate(
                    (
                        (-0.166, -0.630),
                        (-0.018, -0.630),
                        (-0.205, -0.487),
                        (-0.052, -0.487),
                        (0.101, -0.487),
                    )
                ):
                    fillet(
                        x + 0.052 + u, v, 0.7139, 0.097, 0.127, 0.014, 0.00082, glint
                    )
                    lettering(str(j + 1), (x + 0.052 + u, v, 0.71415), 0.023, glint)
                hx = x + 0.153
                box(
                    "Smelting cradle",
                    (hx, -0.630, 0.71405),
                    (0.089, 0.133, 0.00055),
                    wrought,
                    0.00022,
                )
                fillet(hx, -0.630, 0.71445, 0.089, 0.133, 0.009, 0.00126, copper)
                fillet(hx, -0.630, 0.71445, 0.08, 0.125, 0.007, 0.00059, glint)
                lettering("ORE", (hx, -0.602, 0.71448), 0.020, bone)
                for j in (-1, 0, 1):
                    tube(
                        "Heat mark",
                        [
                            (
                                hx + 0.014 * j + 0.0023 * sin(6 * k / 12),
                                -0.624 - 0.035 * k / 12,
                                0.7146,
                            )
                            for k in range(13)
                        ],
                        0.0012,
                        glint,
                    )
            else:
                for delta in (0.106, -0.107):
                    fillet(x + delta, -0.551, 0.714, 0.166, 0.238, 0.022, 0.001, brass)
                    fillet(x + delta, -0.551, 0.714, 0.157, 0.229, 0.019, 0.0004, glint)
                    box(
                        "Bench inlay",
                        (x + delta, -0.55, 0.714),
                        (0.036, 0.036, 0.00044),
                        brass,
                        0.0001,
                        (0, 0, pi / 4),
                    )
                    box(
                        "Bench inlay",
                        (x + delta, -0.55, 0.7143),
                        (0.027, 0.027, 0.00044),
                        velvet,
                        0.0001,
                        (0, 0, pi / 4),
                    )
    for j in range(5):
        box(
            "Workbench",
            (0, -0.409 - 0.132 * j, 0.639),
            (2.38, 0.131, 0.09),
            plank,
            0.004,
        )
    for x in (-1.116, -0.339, 0.205, 1.104):
        box(
            "Bench corner strap",
            (x, -0.343, 0.635),
            (0.078, 0.016, 0.095),
            wrought,
            0.004,
        )
        for z in (0.611, 0.657):
            rod("Head", (x, -0.336, z), (x, -0.324, z), 0.0088, brass, 8, 0.001)
    box("Brace", (0, -0.449, 0.475), (2.1, 0.111, 0.155), wood, 0.004)
    for i in range(3):
        box("Lower shelf", (0, -0.479 - 0.151 * i, 0.17), (2.12, 0.15, 0.034), plank)
    for i in range(4):
        x = -0.723 + i * 0.48
        box("Drawer", (x, -0.384, 0.5), (0.466, 0.067, 0.147), board, 0.005)
        box("Panel", (x, -0.35, 0.497), (0.424, 0.011, 0.111), wood, 0.004)
        for dx in (-0.074, 0.074):
            box(
                "Drawer plate",
                (x + dx, -0.34, 0.501),
                (0.044, 0.014, 0.058),
                wrought,
                0.003,
            )
            rod(
                "Knob",
                (x + dx, -0.333, 0.502),
                (x + dx, -0.298, 0.502),
                0.014,
                brass,
                16,
                0.001,
            )
        rod(
            "Pull",
            (x - 0.078, -0.300, 0.502),
            (x + 0.078, -0.300, 0.502),
            0.012,
            brass,
            24,
            0.002,
        )
    for x, word in [(0.62, "METAL"), (-0.052, "CRAFT"), (-0.545, "OUTPUT")]:
        box("Plate", (x, -0.339, 0.64), (0.225, 0.01, 0.05), brass, 0.004)
        box("Enamel", (x, -0.332, 0.64), (0.217, 0.005, 0.043), oxide, 0.002)
        lettering(word, (x, -0.329, 0.64), 0.030, bone, None, True)
        for a in (-1, 1):
            rod(
                "Screw",
                (x + 0.095 * a, -0.33, 0.64),
                (x + 0.095 * a, -0.327, 0.64),
                0.004,
                brass,
                10,
            )
    for x in (-0.764, 0.585):
        for j in range(2):
            z = 0.251 + j * 0.13
            box("Case", (x, -0.645, z), (0.392, 0.352, 0.126), board, 0.005)
            for a in (-1, 1):
                box(
                    "Steel hoops",
                    (x + 0.133 * a, -0.645, z),
                    (0.033, 0.364, 0.13),
                    iron,
                    0.002,
                )
                for h in (-0.034, 0.034):
                    rod(
                        "Stud",
                        (x + 0.133 * a, -0.461, z + h),
                        (x + 0.133 * a, -0.456, z + h),
                        0.005,
                        brass,
                        8,
                    )
            box("Latch", (x, -0.459, z), (0.064, 0.023, 0.042), wrought, 0.003)
    for i in range(2):
        x = -0.266 + 0.345 * i
        lathe(
            "Coal bucket",
            (x, -0.583, 0.184),
            [(0.097, 0), (0.137, 0.231), (0.129, 0.234), (0.122, 0.095)],
            wrought,
        )
        for h in (0.025, 0.192, 0.227):
            ring(
                (x, -0.583, 0.184 + h),
                0.093 + 0.19 * h,
                0.093 + 0.19 * h,
                0.007,
                copper,
            )
        for k in range(44):
            a = k * 2.39
            r = uniform(0, 0.116)
            stone(
                "Coal",
                (x + r * cos(a), -0.583 + r * sin(a), 0.425 - r * 0.32),
                (0.034, 0.032, 0.034),
                ash,
                0.26,
                1,
            )


def forge():
    box("Black kiln", (0, -1.04, 1.058), (0.72, 0.15, 0.742), ash, 0.005)
    box("Hearth bed", (0, -0.933, 0.744), (0.772, 0.319, 0.121), flint, 0.006)
    box("Kiln trim", (0, -0.922, 0.804), (0.799, 0.333, 0.026), wrought, 0.003)
    for side in (-1, 1):
        for j in range(5):
            box(
                "Jamb",
                (0.292 * side, -0.93, 0.849 + j * 0.052),
                (0.151, 0.267, 0.051),
                clinker if j % 2 else redbrick,
                0.004,
            )
        for j in range(5):
            box(
                "Door cheek",
                (0.205 * side, -0.928, 0.838 + j * 0.057),
                (0.037, 0.252, 0.056),
                flint,
                0.002,
            )
        for j in range(7):
            box(
                "Flue bond",
                (0.284 * side, -0.969, 1.118 + j * 0.044),
                (0.151, 0.149, 0.047),
                redbrick,
                0.003,
            )
    for i in range(15):
        a = (i + 0.5) * pi / 15
        vs = []
        for y in (-1.005, -0.776):
            for r, t in ((0.183, i), (0.285, i), (0.285, i + 1), (0.183, i + 1)):
                q = t * pi / 15 + (1 if t == i else -1) * 0.004
                vs.append((r * cos(q), y, 1.065 + r * sin(q)))
        fs = [
            (0, 1, 2, 3),
            (7, 6, 5, 4),
            (0, 4, 5, 1),
            (1, 5, 6, 2),
            (2, 6, 7, 3),
            (3, 7, 4, 0),
        ]
        bevel(mesh("Voussoir", vs, fs, clinker if i % 3 else redbrick), 0.004)
        rod(
            "Arch rivet",
            (0.254 * cos(a), -0.78, 1.065 + 0.254 * sin(a)),
            (0.254 * cos(a), -0.768, 1.065 + 0.254 * sin(a)),
            0.0063,
            brass,
            8,
            0.001,
        )
    for r in (0.183, 0.284):
        tube(
            "Arch frame",
            [
                (r * cos(i * pi / 30), -0.774, 1.065 + r * sin(i * pi / 30))
                for i in range(31)
            ],
            0.008,
            wrought,
        )
    for j in range(7):
        box(
            "Soot lining",
            (0, -0.958, 0.838 + 0.06 * j),
            (0.41, 0.048, 0.058),
            flint,
            0.005,
        )
    for j in range(65):
        x, y = uniform(-0.173, 0.173), uniform(-0.938, -0.805)
        stone(
            "Clinker",
            (x, y, uniform(0.811, 0.848)),
            (0.036, 0.028, 0.027),
            coal,
            0.24,
            1,
        )
    for j in range(19):
        x, y = uniform(-0.143, 0.143), uniform(-0.935, -0.849)
        h = uniform(0.065, 0.214) * (0.95 - abs(x))
        tongue((x, y, 0.836), h, uniform(0.013, 0.035))
        tongue((x, y + 0.009, 0.833), h * 0.67, uniform(0.01, 0.024))
    for j in range(36):
        stone(
            "Spark",
            (uniform(-0.139, 0.139), uniform(-0.898, -0.834), uniform(0.876, 1.093)),
            (0.001, 0.001, 0.0022),
            ember,
            0,
            1,
        )
    for i in range(-4, 5):
        box(
            "Fireguard",
            (i * 0.039, -0.79, 0.862),
            (0.011, 0.015, 0.095),
            wrought,
            0.002,
        )
    box("Basket rail", (0, -0.788, 0.893), (0.418, 0.018, 0.014), burnished)
    for x in (-0.113, 0.112):
        light("Hot coals", (x, -0.885, 0.941), 4.5, (1, 0.173, 0.024), 0.1)
    light("Fire spill", (0, -0.773, 0.974), 2.25, (1, 0.262, 0.044), 0.16)
    for h in (1.361, 1.399, 1.86):
        box("Crown", (0, -0.944, h), (0.79, 0.37, 0.034), wrought, 0.006)
        box("Gold rim", (0, -0.754, h), (0.79, 0.012, 0.009), brass, 0.002)
    for h in (1.568, 1.726):
        box("Flue band", (0, -0.943, h), (0.784, 0.038, 0.046), wrought, 0.003)
        for i in range(-3, 4):
            rod(
                "Rivet",
                (i * 0.112, -0.927, h),
                (i * 0.112, -0.908, h),
                0.01,
                brass,
                8,
                0.001,
            )


def tools():
    for s in (-1, 1):
        x = 0.889 * s
        box("Tool rail", (x, -1.126, 1.511), (0.706, 0.057, 0.083), wood, 0.003)
        for j in range(4):
            u = x - 0.259 + j * 0.172
            rod("Hook", (u, -1.106, 1.51), (u, -1.02, 1.51), 0.009, brass, 12)
            ring((u, -1.049, 1.47), 0.032, 0.048, 0.0045, burnished, (pi / 2, 0, 0))
            if (j + s) % 3:
                rod(
                    "Hammer haft",
                    (u, -1.045, 1.437),
                    (u, -1.045, 1.107),
                    0.015,
                    board,
                    20,
                    0.002,
                )
                box(
                    "Hammer head",
                    (u, -1.045, 1.124),
                    (0.136, 0.063, 0.076),
                    wrought,
                    0.007,
                )
                box(
                    "Striking face",
                    (u + 0.07, -1.045, 1.124),
                    (0.026, 0.071, 0.081),
                    burnished,
                    0.005,
                )
                for z in (1.168, 1.397):
                    rod(
                        "Ferrule", (u, -1.045, z), (u, -1.045, z + 0.018), 0.018, copper
                    )
            else:
                for a in (-1, 1):
                    tube(
                        "Tongs",
                        [
                            (u + 0.025 * a, -1.052, 1.455),
                            (u + 0.053 * a, -1.052, 1.34),
                            (u - 0.028 * a, -1.052, 1.191),
                            (u - 0.047 * a, -1.052, 1.147),
                            (u - 0.029 * a, -1.052, 1.097),
                        ],
                        0.009,
                        burnished,
                    )
                rod("Pivot", (u, -1.065, 1.242), (u, -1.028, 1.242), 0.018, brass, 16)
        for a in (-1, 1):
            chain(x + a * 0.291, -1.09, 1.982, 16)
        for j in range(3):
            u = s * (0.612 + j * 0.149)
            lathe(
                "Flux pot",
                (u, -0.866, 0.684),
                [
                    (0.051, 0),
                    (0.064, 0.018),
                    (0.064, 0.121 - j * 0.014),
                    (0.052, 0.141 - j * 0.014),
                    (0.052, 0.15 - j * 0.014),
                ],
                copper,
            )
            for h in (0.711, 0.791 - j * 0.014):
                ring((u, -0.866, h), 0.064, 0.064, 0.004, brass)
            rod(
                "Cap",
                (u, -0.866, 0.834 - j * 0.014),
                (u, -0.866, 0.844 - j * 0.014),
                0.057,
                wrought,
                24,
                0.002,
            )
            rod(
                "Finial",
                (u, -0.866, 0.844 - j * 0.014),
                (u, -0.866, 0.862 - j * 0.014),
                0.012,
                brass,
                18,
                0.002,
            )
    for x in (-1.077, 1.087):
        lathe(
            "Chisel cup",
            (x, -0.763, 0.684),
            [(0.067, 0), (0.061, 0.139), (0.056, 0.139), (0.054, 0.048)],
            wrought,
        )
        for h in (0.704, 0.81):
            ring((x, -0.763, h), 0.063, 0.063, 0.004, brass)
        for j in range(6):
            a = pi * j / 3
            rod(
                "File",
                (x + 0.02 * cos(a), -0.763 + 0.02 * sin(a), 0.733),
                (x + 0.068 * cos(a), -0.763 + 0.069 * sin(a), uniform(0.88, 1.014)),
                0.009,
                burnished,
                8,
            )
    for x in (-1.098, 1.101):
        for j in range(12):
            ring((x, -0.526, 0.687 + j * 0.004), 0.061, 0.061, 0.0023, copper)
    for x in (-2.05, 2.05):
        box("Shelf", (x, -1.113, 1.283), (1.17, 0.25, 0.08), plank, 0.008)
        for i in range(5):
            u = x + 0.166 * (i - 2)
            lathe(
                "Copper tank",
                (u, -1.132, 1.323),
                [
                    (0.05, 0),
                    (0.073, 0.016),
                    (0.076, 0.128),
                    (0.031, 0.149),
                    (0.034, 0.19),
                ],
                copper if i % 2 else wrought,
            )


def hearth(boxes):
    bench(boxes)
    forge()
    tools()
