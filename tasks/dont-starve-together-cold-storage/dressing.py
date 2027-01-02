"""Shared cold-room dressing in metres, also used by live cameras."""

from pxr import Gf, UsdGeom as G, UsdShade as S
from pathlib import Path


def counter(stage):
    """Expose the left edge for either mount. Leave every food cell unchanged."""
    root = stage.GetPrimAtPath("/World/Bodies")
    group = next(p for p in root.GetChildren() if p.GetName().endswith("_world"))
    for item in group.GetChildren():
        j = int(item.GetName()[1:])
        if j <= 10:
            scale, offset = 0.87 / 1.23, 1.0 - 0.87 / 1.23
        elif j in (11, 12, 13):
            scale, offset = 1.0, 0.530
        elif j in (17, 18):
            scale, offset = 0.576 / 1.08, 0.925 * (1 - 0.576 / 1.08)
        elif 279 <= j <= 283:
            scale, offset = 1.0, 0.41
        else:
            continue
        xf = G.Xformable(item)
        mat = Gf.Matrix4d(1.0)
        mat.SetScale(Gf.Vec3d(scale, 1, 1))
        mat.SetTranslateOnly(Gf.Vec3d(offset, 0, 0))
        new = xf.GetLocalTransformation() * mat
        xf.MakeMatrixXform().Set(new)

    from pxr import UsdLux as L

    # Bounce off the near edge keeps the lower running gear legible.
    lamp = L.SphereLight.Define(stage, "/Lamps/Bounce")
    lamp.CreateRadiusAttr(0.25)
    lamp.CreateColorAttr(Gf.Vec3f(1.0, 0.88, 0.69))
    lamp.CreateIntensityAttr(920.0)
    lamp.AddTranslateOp().Set(Gf.Vec3d(-0.22, -1.72, -0.12))

    # Continue the cabin behind the window frames. The low station camera
    # and the wider approach shot now see the same wall and horizon.
    tiles = {b.GetName(): b for b in group.GetChildren()}

    def copy_tile(code, tag, factor, dx, dz):
        node = tiles["g" + str(code)]
        out = stage.DefinePrim("/Joinery/" + tag, node.GetTypeName())
        out.GetReferences().AddInternalReference(node.GetPath())
        xf = G.Xformable(out)
        m = Gf.Matrix4d(1.0)
        m.SetScale(Gf.Vec3d(factor, 1, 1))
        m.SetTranslateOnly(Gf.Vec3d(dx, 0, dz))
        xf.MakeMatrixXform().Set(G.Xformable(node).GetLocalTransformation() * m)

    for i in range(14):
        copy_tile(65 + i % 4, "plank" + str(i), 1.42, 2.315, 0.720 * (i // 4))
    for j, x in enumerate((1.59, 2.48, 3.37)):
        copy_tile(70, "beam" + str(j), 1.0, x - 0.897, 0.0)
    hill = G.Xformable(tiles["g78"])
    mat = Gf.Matrix4d(1.0)
    mat.SetScale(Gf.Vec3d(1.63, 1.0, 1.0))
    mat.SetTranslateOnly(Gf.Vec3d(0.55, 0.0, 0.0))
    geom = hill.GetLocalTransformation() * mat
    hill.MakeMatrixXform().Set(geom)


def pedestal(s):
    """The same foundation, upright and flange used by the static colliders."""
    from pxr import Sdf, UsdLux as L
    from env.mount import PLINTH_X as cx, solids

    G.Xform.Define(s, "/Stand")

    def finish(name, color, metallic, rough):
        root = "/Stand/Finishes/" + name
        mat = S.Material.Define(s, root)
        node = S.Shader.Define(s, root + "/surface")
        node.CreateIdAttr("UsdPreviewSurface")
        node.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
        node.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metallic)
        node.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
        mat.CreateSurfaceOutput().ConnectToSource(node.ConnectableAPI(), "surface")
        return mat

    shell = finish("Enamel", (0.74, 0.77, 0.71), 0.075, 0.33)
    rim = finish("Steel", (0.44, 0.50, 0.52), 0.36, 0.31)
    graphite = finish("Graphite", (0.055, 0.079, 0.091), 0.25, 0.43)
    brass = finish("Cuff", (0.76, 0.40, 0.10), 0.46, 0.36)
    hatch = finish("Access", (0.52, 0.59, 0.57), 0.11, 0.37)

    def block(name, xyz, size, paint):
        b = G.Cube.Define(s, "/Stand/" + name)
        b.CreateSizeAttr(1)
        b.AddTranslateOp().Set(Gf.Vec3d(*xyz))
        b.AddScaleOp().Set(Gf.Vec3f(*size))
        S.MaterialBindingAPI.Apply(b.GetPrim()).Bind(paint)

    def bolt(name, xyz, r, h, paint, axis="Z"):
        a = G.Cylinder.Define(s, "/Stand/" + name)
        a.CreateAxisAttr(axis)
        a.CreateRadiusAttr(r)
        a.CreateHeightAttr(h)
        a.AddTranslateOp().Set(Gf.Vec3d(*xyz))
        S.MaterialBindingAPI.Apply(a.GetPrim()).Bind(paint)

    for name, xyz, size in solids():
        block(name, xyz, size, shell if name == "column" else rim)
    # A continuous reveal around both plates and a contrasting upper register.
    for i, (z, h, d, paint) in enumerate(
        (
            (-0.026, 0.005, 0.3005, graphite),
            (-0.004, 0.005, 0.3006, shell),
            (-0.047, 0.026, 0.233, graphite),
            (-0.0645, 0.009, 0.231, brass),
            (-0.718, 0.042, 0.242, graphite),
            (-0.752, 0.013, 0.3005, graphite),
        )
    ):
        block("band" + str(i), (cx, 0, z), (d, d, h), paint)
    for i, x in enumerate((cx - 0.129, cx + 0.129)):
        for j, y in enumerate((-0.129, 0.129)):
            for level, z in enumerate((0.0, -0.739)):
                tag = f"{i}{j}{level}"
                bolt("washer" + tag, (x, y, z + 0.0015), 0.012, 0.003, graphite)
                bolt("head" + tag, (x, y, z + 0.006), 0.0085, 0.006, rim)
                bolt("socket" + tag, (x, y, z + 0.0091), 0.004, 0.0003, graphite)
    block("doorEdge", (cx, -0.1125, -0.396), (0.168, 0.003, 0.419), graphite)
    block("door", (cx, -0.114, -0.396), (0.162, 0.004, 0.411), hatch)
    for i in range(4):
        block(f"hole{i}", (cx, -0.1162, -0.548 + 0.014 * i), (0.089, 0.001, 0.005), graphite)
        block(f"lip{i}", (cx, -0.1168, -0.545 + 0.014 * i), (0.090, 0.002, 0.002), rim)
    for i, x in enumerate((cx - 0.066, cx + 0.066)):
        for j, z in enumerate((-0.209, -0.583)):
            bolt(f"rivet{i}{j}", (x, -0.117, z), 0.005, 0.003, graphite, "Y")
    block("clasp", (cx + 0.046, -0.119, -0.264), (0.024, 0.007, 0.054), graphite)
    block("catch", (cx + 0.046, -0.123, -0.259), (0.013, 0.004, 0.030), rim)
    # A broad, warm floor bounce lets the front and right faces read in shadow.
    bounce = L.SphereLight.Define(s, "/Lamps/BenchFill")
    bounce.CreateRadiusAttr(0.30)
    bounce.CreateColorAttr(Gf.Vec3f(1.0, 0.886, 0.742))
    bounce.CreateIntensityAttr(1150.0)
    bounce.AddTranslateOp().Set(Gf.Vec3d(0.23, -1.03, -0.235))


def lid(s):
    """Rigid inspection lid and extrusions. The opening comes from the rail encoder."""
    from pxr import Sdf

    def surface(label, color, roughness, metal=0.0, alpha=1.0):
        path = "/RailMaterials/" + label
        mat = S.Material.Define(s, path)
        sh = S.Shader.Define(s, path + "/surface")
        sh.CreateIdAttr("UsdPreviewSurface")
        sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
        for key, val in (("metallic", metal), ("roughness", roughness), ("opacity", alpha)):
            sh.CreateInput(key, Sdf.ValueTypeNames.Float).Set(val)
        mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
        return mat

    bronze = surface("Bronze", (0.66, 0.34, 0.087), 0.275, 0.82)
    dark = surface("Steel", (0.041, 0.059, 0.072), 0.31, 0.74)
    grip = surface("Lacquer", (0.48, 0.113, 0.039), 0.28, 0.05)
    glass = surface("Inspection", (0.36, 0.56, 0.53), 0.15, 0.0, 0.17)
    steel = surface("Runners", (0.41, 0.44, 0.48), 0.258, 0.9)
    gold = surface("Inlay", (0.89, 0.58, 0.18), 0.28, 0.58)
    G.Xform.Define(s, "/Rails").AddTranslateOp().Set(Gf.Vec3d(0.368, 0.0325, 0.100))
    motion = G.Xform.Define(s, "/Rails/Lid").AddTranslateOp()

    def part(name, pos, dim, mat, static=False):
        path = "/Rails/" + ("" if static else "Lid/") + name
        p = G.Cube.Define(s, path)
        p.CreateSizeAttr(1.0)
        p.AddTranslateOp().Set(Gf.Vec3d(*pos))
        p.AddScaleOp().Set(Gf.Vec3f(*dim))
        S.MaterialBindingAPI.Apply(p.GetPrim()).Bind(mat)

    part("glass", (0, 0, 0), (0.097, 0.196, 0.006), glass)
    for i, side in enumerate((-1, 1)):
        tag = str(i)
        part("rib" + tag, (side * 0.052, 0, 0), (0.010, 0.23, 0.010), bronze)
        part("seal" + tag, (side * 0.046, 0, 0), (0.002, 0.204, 0.008), dark)
        part("end" + tag, (0, side * 0.106, 0), (0.094, 0.018, 0.010), bronze)
        part("rule" + tag, (0, side * 0.104, 0.0051), (0.095, 0.0012, 0.0003), gold)
        part("track" + tag, (side * 0.055, 0.1375, -0.009), (0.009, 0.507, 0.007), dark, True)
        part("liner" + tag, (side * 0.055, 0.1375, -0.0055), (0.004, 0.507, 0.001), steel, True)
        for j, y in enumerate((-0.105, 0.105)):
            bolt = G.Cylinder.Define(s, "/Rails/Lid/bolt" + tag + str(j))
            bolt.CreateRadiusAttr(0.0026)
            bolt.CreateHeightAttr(0.0008)
            bolt.AddTranslateOp().Set(Gf.Vec3d(side * 0.052, y, 0.0051))
            S.MaterialBindingAPI.Apply(bolt.GetPrim()).Bind(steel)
        for j, y in enumerate((-0.102, 0.090, 0.240, 0.378)):
            part(
                "standoff" + tag + str(j),
                (side * 0.055, y, -0.055),
                (0.008, 0.014, 0.086),
                bronze,
                True,
            )
            part(
                "foot" + tag + str(j), (side * 0.055, y, -0.097), (0.013, 0.019, 0.006), dark, True
            )
    part("mount", (0, -0.0775, 0.008), (0.049, 0.035, 0.006), bronze)
    part("handle", (0, -0.0775, 0.027), (0.044, 0.032, 0.034), grip)
    part("cap", (0, -0.0775, 0.0455), (0.044, 0.032, 0.003), bronze)
    for j in range(5):
        part("tread" + str(j), (0, -0.0875 + j * 0.005, 0.047), (0.034, 0.0018, 0.0004), dark)
    return motion
