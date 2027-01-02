"""Original steel workshop for the plate cell. All measurements are in metres.
Only visual geometry is authored here. The simulation owns the colliders.
"""

from collections import defaultdict
from math import cos, sin, sqrt, tau
from random import Random

from pxr import Gf, Sdf, UsdGeom, UsdLux, UsdShade


def build_workshop(stage):
    """Group static meshes by finish to keep the number of RTX draw objects low."""
    root = "/World/Shop"
    UsdGeom.Xform.Define(stage, root)
    rng = Random(31047)
    # Linear reflectance, metallic fraction, perceptual roughness, self illumination.
    finishes = {
        "case": ((0.034, 0.049, 0.066), 0.62, 0.38, 0),
        "graphite": ((0.015, 0.022, 0.028), 0.06, 0.65, 0),
        "iron": ((0.14, 0.19, 0.225), 0.73, 0.34, 0),
        "sheet": ((0.33, 0.38, 0.39), 0.78, 0.45, 0),
        "grit": ((0.225, 0.253, 0.259), 0.67, 0.55, 0),
        "nickel": ((0.65, 0.67, 0.68), 0.94, 0.19, 0),
        "pipe": ((0.34, 0.195, 0.094), 0.83, 0.29, 0),
        "shell": ((0.50, 0.54, 0.52), 0.28, 0.48, 0),
        "white": ((0.83, 0.83, 0.76), 0.04, 0.53, 0),
        "amber": ((0.92, 0.335, 0.021), 0.18, 0.33, 0),
        "oxide": ((0.49, 0.088, 0.015), 0.34, 0.41, 0),
        "blue": ((0.013, 0.18, 0.205), 0.34, 0.33, 0),
        "floor": ((0.137, 0.155, 0.16), 0.02, 0.81, 0),
        "aggregate": ((0.091, 0.104, 0.11), 0.04, 0.94, 0),
        "glass": ((0.15, 0.29, 0.355), 0.16, 0.16, 1.7),
        "tungsten": ((1, 0.206, 0.02), 0.0, 0.31, 7),
        "lamp": ((0.72, 0.9, 1), 0.0, 0.38, 5),
    }
    points = defaultdict(list)
    polys = defaultdict(list)
    normals = defaultdict(list)

    def face(mat, vertices, normal):
        i = len(points[mat])
        points[mat].extend(vertices)
        polys[mat].append(list(range(i, i + len(vertices))))
        normals[mat].extend(normal)

    def box(mat, at, size, bevel=0.002):
        """Full side lengths. Normals roll over the fillet instead of the flat land."""
        h = [x * 0.5 for x in size]
        r = min(bevel, min(h) * 0.48)
        for axis in range(3):
            a, b = (axis + 1) % 3, (axis + 2) % 3
            for sign in (-1, 1):
                if r < 0.00035:
                    vs = []
                    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        p = list(at)
                        p[axis] += sign * h[axis]
                        p[a] += u * h[a]
                        p[b] += v * h[b]
                        vs.append(p)
                    norm = [0.0, 0.0, 0.0]
                    norm[axis] = sign
                    face(mat, vs if sign == 1 else vs[::-1], [norm] * 4)
                    continue
                base = len(points[mat])
                for dv in (-h[b], r - h[b], h[b] - r, h[b]):
                    for du in (-h[a], r - h[a], h[a] - r, h[a]):
                        p = [0.0, 0.0, 0.0]
                        p[axis] = sign * h[axis]
                        p[a] = du
                        p[b] = dv
                        q = [max(r - e, min(e - r, x)) for x, e in zip(p, h)]
                        n = [x - y for x, y in zip(p, q)]
                        length = sqrt(sum(x * x for x in n))
                        n = [x / length for x in n]
                        points[mat].append([x + y + r * z for x, y, z in zip(at, q, n)])
                        normals[mat].append(n)
                for k in (0, 1, 2, 4, 5, 6, 8, 9, 10):
                    j = base + k
                    poly = [j, j + 1, j + 5, j + 4]
                    polys[mat].append(poly if sign == 1 else poly[::-1])

    def rod(mat, at, r, length, axis=2, sides=24):
        a, b = (axis + 1) % 3, (axis + 2) % 3
        base = len(points[mat])
        for k in range(sides):
            angle = tau * k / sides
            n = [0.0, 0.0, 0.0]
            n[a] = cos(angle)
            n[b] = sin(angle)
            for sign in (-1, 1):
                p = [x + y * r for x, y in zip(at, n)]
                p[axis] += sign * length * 0.5
                points[mat].append(p)
                normals[mat].append(n)
            i = base + 2 * k
            j = base + 2 * ((k + 1) % sides)
            polys[mat].append([i, j, j + 1, i + 1])
        for side in (0, 1):
            vs = points[mat][base + side : base + 2 * sides : 2]
            n = [0.0, 0.0, 0.0]
            n[axis] = 2 * side - 1
            face(mat, vs if side else vs[::-1], [n] * sides)

    def stamp(text, x, y, z, d, mat="white", wall=False):
        from env.lettering import ink_faces

        normal = (1, 0, 0) if wall else (0, -1, 0)
        for poly in ink_faces(text, 5 * d):
            vertices = [
                (x, y + u, z + v) if wall else (x + u, y, z + v) for u, v in poly
            ]
            face(mat, vertices, [normal] * len(poly))

    # Full-depth work surface and reinforced clear chute. No slab under the hole.
    def outside(x, y, z):
        return not (0.415 - x <= z[0] <= 0.545 + x and 0.075 - y <= z[1] <= 0.205 + y)

    for x0, x1, y0, y1 in (
        (-0.1, 0.415, -0.46, 0.46),
        (0.545, 0.82, -0.46, 0.46),
        (0.415, 0.545, -0.46, 0.075),
        (0.415, 0.545, 0.205, 0.46),
    ):
        box(
            "sheet",
            ((x0 + x1) / 2, (y0 + y1) / 2, -0.025),
            (x1 - x0, y1 - y0, 0.05),
            0.001,
        )
    # Fine directional machining marks, nicks and matte scuffs.
    for _ in range(1800):
        x, y = rng.uniform(-0.062, 0.782), rng.uniform(-0.459, 0.459)
        size = 0.0006 + rng.random() ** 4 * 0.071
        if outside(0.5 * size, 0.001, (x, y)):
            w = rng.uniform(0.00004, 0.00027)
            face(
                rng.choice(("grit", "grit", "nickel")),
                [
                    (x - size / 2, y, 0.000018),
                    (x + size / 2, y, 0.000018),
                    (x - size * 0.14, y + w, 0.000018),
                ],
                [(0, 0, 1)] * 3,
            )
    for edge in (-1, 1):
        for a, b in ((1, 0), (0, 1)):
            x = 0.48 + 0.072 * edge * a
            y = 0.14 + 0.072 * edge * b
            box(
                "amber",
                (x, y, 0.0038),
                (0.014 + 0.116 * b, 0.014 + 0.144 * a, 0.0076),
                0.0015,
            )
            box("iron", (x, y, -0.235), (0.014 + 0.116 * b, 0.014 + 0.144 * a, 0.37))
            for t in (-1, 1):
                rod(
                    "case",
                    (x + t * b * 0.048, y + t * a * 0.051, 0.0076),
                    0.003,
                    0.0007,
                    sides=6,
                )
                rod(
                    "nickel",
                    (x + t * b * 0.048, y + t * a * 0.051, 0.008),
                    0.0015,
                    0.0003,
                    sides=6,
                )
    for x in (-0.057, 0.777):
        for y in (-0.413, 0.413):
            box("case", (x, y, -0.42), (0.067, 0.067, 0.74), 0.005)
            rod("nickel", (x, y, -0.777), 0.021, 0.05)
            rod("graphite", (x, y, -0.805), 0.042, 0.03)
            rod("nickel", (x, y, 0.0002), 0.007, 0.0005, sides=6)
            rod("case", (x, y, 0.0006), 0.003, 0.0004, sides=6)
    for y in (-0.421, 0.421):
        box("case", (0.36, y, -0.094), (0.9, 0.064, 0.085))
        box("amber", (0.36, y * 1.076, -0.08), (0.897, 0.003, 0.006))
    for x in (-0.059, 0.779):
        box("case", (x, 0, -0.094), (0.064, 0.776, 0.085))
    box("case", (0.36, -0.209, -0.409), (0.757, 0.424, 0.583), 0.007)
    for z in (-0.204, -0.361, -0.518):
        box("iron", (0.36, -0.425, z), (0.742, 0.021, 0.149), 0.004)
        box("graphite", (0.36, -0.437, z + 0.02), (0.328, 0.009, 0.055))
        box("nickel", (0.36, -0.445, z + 0.036), (0.31, 0.025, 0.012), 0.003)
        rod("nickel", (0.673, -0.439, z + 0.02), 0.013, 0.012, 1)
        box("case", (0.673, -0.446, z + 0.02), (0.002, 0.003, 0.014))
    box("graphite", (0.36, -0.455, -0.106), (0.25, 0.004, 0.042))
    stamp("LINE 01", 0.36, -0.4574, -0.106, 0.005)
    for k in range(14):
        box("graphite", (0.74, -0.211, -0.216 - 0.012 * k), (0.009, 0.246, 0.005))
    # Recessed concrete joints and worn lane boundaries.
    box("aggregate", (0.73, -0.55, -0.857), (2.6, 3.6, 0.062))
    for i in range(5):
        for j in range(6):
            box(
                "floor",
                (-0.05 + 0.53 * i, 0.767 - 0.53 * j, -0.827),
                (0.528, 0.528, 0.014),
                0.0015,
            )
    for _ in range(1300):
        x, y = rng.uniform(-0.31, 1.85), rng.uniform(-1.72, 0.96)
        r = rng.uniform(0.0001, 0.0027)
        face(
            "aggregate",
            [(x - r, y, -0.8199), (x + r, y, -0.8199), (x, y + r, -0.8199)],
            [(0, 0, 1)] * 3,
        )
    box("amber", (1.084, -0.42, -0.819), (0.046, 2.7, 0.001))
    box("amber", (0.381, -0.714, -0.819), (1.36, 0.046, 0.001))
    # Rear windows, mullions and bundled copper utility lines.
    box("case", (0.61, 1.01, 0.29), (2.1, 0.042, 2.3))
    box("case", (-0.365, -0.36, 0.29), (0.063, 2.75, 2.3))
    for i in range(6):
        x = -0.13 + i * 0.33
        box("iron", (x, 0.965, 0.07), (0.326, 0.033, 1.77))
        box("glass", (x, 0.941, 0.899), (0.293, 0.009, 0.592))
        box("case", (x, 0.929, 0.836), (0.312, 0.014, 0.012))
        box("shell", (x, 0.919, 0.585), (0.295, 0.04, 0.023))
        box("lamp", (x, 0.898, 0.584), (0.28, 0.004, 0.012))
        box("iron", (-0.319, 0.797 - i * 0.341, 0.15), (0.022, 0.338, 1.91))
    for j, z in enumerate((0.376, 0.452, 0.50)):
        r = (0.032, 0.018, 0.011)[j]
        rod(("nickel", "pipe", "pipe")[j], (0.633, 0.883, z), r, 1.81, 0)
        for x in (-0.181, 0.165, 0.49, 0.815, 1.14, 1.465):
            rod("case", (x, 0.883, z), r + 0.006, 0.021, 0)
            rod("sheet", (x, 0.883, z), r + 0.007, 0.008, 0)
    for y in (-0.458, -0.384, 0.257, 0.329):
        rod("pipe" if y < 0 else "sheet", (-0.26, y, 0.15), 0.023, 1.94)
        for z in (0.032, 0.39, 0.728):
            rod("case", (-0.26, y, z), 0.032, 0.026)
            box("case", (-0.282, y, z), (0.061, 0.08, 0.013))
    box("oxide", (-0.293, -0.045, 0.241), (0.015, 0.358, 0.327))
    stamp("01", -0.284, -0.045, 0.246, 0.039, wall=True)
    for y in (-0.207, 0.118):
        for z in (0.093, 0.389):
            rod("nickel", (-0.285, y, z), 0.005, 0.004, 0, 6)

    # Skids, access panels, hinges and vent ribs.
    for x, mat in ((0.249, "oxide"), (0.722, "blue")):
        box("case", (x, 0.699, -0.383), (0.422, 0.334, 0.846), 0.008)
        box("iron", (x, 0.528, -0.255), (0.392, 0.017, 0.47), 0.005)
        for k in range(9):
            box("graphite", (x, 0.516, -0.099 - k * 0.015), (0.297, 0.006, 0.007))
        box(mat, (x, 0.69, 0.013), (0.436, 0.366, 0.062), 0.007)
        box("sheet", (x, 0.69, 0.053), (0.422, 0.348, 0.019))
        for dx in (-0.137, 0.137):
            box("case", (x + dx, 0.677, 0.078), (0.062, 0.231, 0.032))
            for dy in (-0.092, 0.092):
                rod("nickel", (x + dx, 0.677 + dy, 0.095), 0.007, 0.007, sides=6)
    box("oxide", (0.249, 0.692, 0.219), (0.385, 0.278, 0.264), 0.014)
    box("case", (0.249, 0.548, 0.209), (0.322, 0.042, 0.161), 0.005)
    box("iron", (0.249, 0.524, 0.209), (0.296, 0.01, 0.139))
    box("tungsten", (0.249, 0.517, 0.209), (0.263, 0.005, 0.112))
    for i in range(5):
        box("graphite", (0.249, 0.51, 0.165 + 0.022 * i), (0.28, 0.015, 0.008))
    for x in (0.10, 0.398):
        for z in (0.145, 0.273):
            rod("nickel", (x, 0.515, z), 0.006, 0.009, 1, 6)
    box("graphite", (0.249, 0.551, 0.319), (0.202, 0.009, 0.043))
    stamp("SMELTER", 0.249, 0.546, 0.319, 0.0054)
    box("iron", (0.249, 0.69, 0.359), (0.394, 0.291, 0.022), 0.004)
    for x in (0.151, 0.347):
        for z, r, h, mat in (
            (0.382, 0.079, 0.024, "case"),
            (0.484, 0.059, 0.18, "iron"),
            (0.574, 0.072, 0.021, "nickel"),
            (0.586, 0.057, 0.005, "graphite"),
        ):
            rod(mat, (x, 0.716, z), r, h, sides=48)
        for k in range(6):
            rod("case", (x, 0.716, 0.405 + 0.018 * k), 0.062, 0.008)
    box("case", (0.722, 0.79, 0.21), (0.375, 0.06, 0.301))
    for x in (0.575, 0.869):
        rod("nickel", (x, 0.619, 0.212), 0.026, 0.241, sides=40)
        for z in (0.104, 0.285):
            rod("iron", (x, 0.619, z), 0.038, 0.028)
    for z, mat in (
        (0.095, "graphite"),
        (0.123, "nickel"),
        (0.19, "iron"),
        (0.214, "amber"),
    ):
        box(mat, (0.722, 0.632, z), (0.216, 0.18, 0.023), 0.004)
    rod("nickel", (0.722, 0.642, 0.265), 0.051, 0.105)
    box("blue", (0.722, 0.672, 0.357), (0.4, 0.31, 0.129), 0.009)
    box("case", (0.722, 0.672, 0.431), (0.394, 0.3, 0.019))
    for i in range(8):
        box("graphite", (0.551 + 0.012 * i, 0.515, 0.357), (0.005, 0.011, 0.073))
    box("case", (0.777, 0.515, 0.359), (0.202, 0.01, 0.043))
    stamp("PRESS 02", 0.777, 0.509, 0.359, 0.0054)

    # The emitting faces follow the mounting planes of two overhead fixtures and
    # the high rear windows. Light intensity is in the USD scene's native units.
    def light(name, pos, target, width, height, power, color):
        source = UsdLux.RectLight.Define(stage, root + "/" + name)
        source.CreateIntensityAttr(power)
        source.CreateWidthAttr(width)
        source.CreateHeightAttr(height)
        source.CreateColorAttr(Gf.Vec3f(*color))
        source.CreateNormalizeAttr(False)
        source.AddTranslateOp().Set(Gf.Vec3d(*pos))
        axis = (Gf.Vec3d(*target) - Gf.Vec3d(*pos)).GetNormalized()
        source.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(
            Gf.Rotation(Gf.Vec3d(0, 0, -1), axis).GetQuat()
        )

    light(
        "Key", (0.68, -0.29, 1.39), (0.68, -0.29, 0), 1.08, 0.47, 1960, (1, 0.93, 0.83)
    )
    light("Fill", (1.57, 0.27, 0.71), (0.34, 0.07, 0), 0.73, 0.78, 720, (0.78, 0.89, 1))
    light(
        "Windows",
        (0.584, 0.916, 0.87),
        (0.584, -0.4, 0.87),
        1.62,
        0.51,
        1020,
        (0.7, 0.85, 1),
    )
    # A broad service-bay light in front of the bench brings out the ore
    # and the otherwise unlit drawer and cabinet fronts.
    light(
        "Aisle",
        (0.59, -1.28, 0.59),
        (0.36, 0.11, 0.016),
        1.65,
        0.95,
        610,
        (1.0, 0.952, 0.878),
    )
    box("case", (0.68, -0.29, 1.426), (1.15, 0.54, 0.062), 0.009)
    box("lamp", (0.68, -0.29, 1.394), (1.09, 0.49, 0.002))

    # Flush mounting hardware around the arm base.
    for y in (-0.078, 0.078):
        for x in (-0.062, 0.059):
            rod("case", (x, y, 0.0009), 0.009, 0.0017)
            rod("nickel", (x, y, 0.003), 0.006, 0.003, sides=6)
    for mat, coords in points.items():
        mesh = UsdGeom.Mesh.Define(stage, root + "/" + mat)
        mesh.CreatePointsAttr(coords)
        mesh.CreateNormalsAttr(normals[mat])
        mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
        mesh.CreateFaceVertexCountsAttr([len(p) for p in polys[mat]])
        mesh.CreateFaceVertexIndicesAttr([i for p in polys[mat] for i in p])
        mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
        mesh.CreateExtentAttr(
            UsdGeom.PointBased.ComputeExtent(mesh.GetPointsAttr().Get())
        )
        color, metal, rough, emission = finishes[mat]
        material = UsdShade.Material.Define(stage, root + "/Looks/" + mat)
        shader = UsdShade.Shader.Define(
            stage, material.GetPath().AppendChild("Surface")
        )
        shader.CreateIdAttr("UsdPreviewSurface")
        shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(
            Gf.Vec3f(*color)
        )
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
        shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metal)
        if emission:
            shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(
                Gf.Vec3f(*color) * emission
            )
        material.CreateSurfaceOutput().ConnectToSource(
            shader.ConnectableAPI(), "surface"
        )
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)
