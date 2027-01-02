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
    metal = S.Material.Define(s, "/Stand/Alloy")
    shader = S.Shader.Define(s, "/Stand/Alloy/surface")
    shader.CreateIdAttr("UsdPreviewSurface")
    from pxr import Sdf

    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(0.14, 0.17, 0.19))
    shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(0.72)
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.32)
    metal.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    for i, (z, r, h) in enumerate(
        [(-0.3875, 0.085, 0.775), (-0.025, 0.1025, 0.05), (-0.755, 0.1025, 0.04)]
    ):
        a = G.Cylinder.Define(s, "/Stand/p" + str(i))
        a.CreateRadiusAttr(r)
        a.CreateHeightAttr(h)
        a.AddTranslateOp().Set(Gf.Vec3d(-0.09, 0, z))
        S.MaterialBindingAPI.Apply(a.GetPrim()).Bind(metal)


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
