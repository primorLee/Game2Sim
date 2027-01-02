"""Make the G1 display layer from the same link frames as the contact model."""

from pathlib import Path
import sys
import numpy as np
import fast_simplification as fs
from pxr import Usd, UsdShade, Sdf, Gf, UsdGeom as G, Vt
from hands import model

robot, _ = model(Path(sys.argv[1]))
stage = Usd.Stage.CreateInMemory()
stage.SetDefaultPrim(G.Xform.Define(stage, "/Robot").GetPrim())
G.SetStageUpAxis(stage, "Z")
G.SetStageMetersPerUnit(stage, 1.0)


def paint(name, base, rough, metal):
    p = "/Paint/" + name
    mat = UsdShade.Material.Define(stage, p)
    s = UsdShade.Shader.Define(stage, p + "/shader")
    s.CreateIdAttr("UsdPreviewSurface")
    s.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*base))
    s.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
    s.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metal)
    mat.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(), "surface")
    return mat


shell = paint("pearl", (0.69, 0.725, 0.76), 0.34, 0.34)
rubber = paint("rubber", (0.018, 0.023, 0.028), 0.59, 0.12)
black = paint("obsidian", (0.018, 0.023, 0.033), 0.33, 0.40)
visor = paint("visor", (0.008, 0.016, 0.031), 0.16, 0.53)
total = 0
for b in range(1, robot.nbody):
    G.Xform.Define(stage, "/Robot/" + robot.body(b).name)
for i in np.where(robot.geom_group == 2)[0]:
    g = robot.geom(i)
    k = g.dataid[0]
    link = robot.body(g.bodyid[0]).name
    name = robot.mesh(k).name
    p = "/Robot/" + link + "/surface_" + name
    size = robot.mesh_vertnum[k]
    start = robot.mesh_vertadr[k]
    v = robot.mesh_vert[start : start + size].copy().astype(np.float64)
    start = robot.mesh_faceadr[k]
    f = robot.mesh_face[start : start + robot.mesh_facenum[k]].copy()
    maximum = 1800 if "_hand_" in name else (12800 if name in ("torso_link", "head_link") else 5800)
    if len(f) > maximum:
        v, f = fs.simplify(v, f.astype(np.int32), target_count=maximum)
    total += len(f)
    n = np.zeros_like(v)
    t = v[f]
    face = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    for j in range(3):
        np.add.at(n, f[:, j], face)
    n /= np.maximum(1e-14, np.linalg.norm(n, axis=1, keepdims=True))
    m = G.Mesh.Define(stage, p)
    m.AddTranslateOp().Set(Gf.Vec3d(*g.pos))
    m.AddOrientOp().Set(Gf.Quatf(*g.quat))
    m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(v.astype("f4")))
    m.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(n.astype("f4")))
    m.SetNormalsInterpolation("vertex")
    m.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(f), 3, np.int32)))
    m.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(f.flatten().astype("i4")))
    m.CreateSubdivisionSchemeAttr("none")
    meshpaint = black if robot.mat(g.matid[0]).name == "black" else shell
    if name == "head_link":
        meshpaint = visor
    if "ankle_roll" in name:
        meshpaint = rubber
    UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(meshpaint)
dest = Path(__file__).resolve().parent / "display.usdc"
if not stage.GetRootLayer().Export(str(dest)):
    raise RuntimeError("USD export failed")
print("G1 display", total, dest.stat().st_size)
