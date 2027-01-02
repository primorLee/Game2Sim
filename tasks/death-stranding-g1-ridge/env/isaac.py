"""Run with Isaac Sim 4.5 python.sh. Use --serve for a local sensor queue."""

import sys
import time
from pathlib import Path

import numpy as np

if __name__ == "__main__":
    from isaacsim import SimulationApp

    app = SimulationApp(
        {
            "headless": True,
            "renderer": "RayTracedLighting",
            "multi_gpu": False,
            "active_gpu": 0,
            "physics_gpu": 0,
            "width": 640,
            "height": 360,
        }
    )

import carb
import omni.replicator.core as rep
import omni.usd
from PIL import Image
from pxr import Gf, Sdf, UsdGeom, UsdLux, UsdShade, Vt


def surface(stage, key, art, paint=None):
    path = f"/Mat{key}"
    mat = UsdShade.Material.Define(stage, path)
    shader = UsdShade.Shader.Define(stage, path + "/surface")
    shader.CreateIdAttr("UsdPreviewSurface")
    T = Sdf.ValueTypeNames
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    if paint is not None:
        shader.CreateInput("diffuseColor", T.Color3f).Set(Gf.Vec3f(*map(float, paint)))
        shader.CreateInput("metallic", T.Float).Set(0.08)
        shader.CreateInput("roughness", T.Float).Set(
            0.33 if max(paint) < 0.06 else 0.48
        )
    elif key == 6:
        shader.CreateInput("diffuseColor", T.Color3f).Set((0.014, 0.071, 0.085))
        shader.CreateInput("metallic", T.Float).Set(0.34)
        shader.CreateInput("roughness", T.Float).Set(0.29)
    else:
        read = UsdShade.Shader.Define(stage, path + "/uv")
        read.CreateIdAttr("UsdPrimvarReader_float2")
        read.CreateInput("varname", T.Token).Set("st")
        tex = UsdShade.Shader.Define(stage, path + "/texture")
        tex.CreateIdAttr("UsdUVTexture")
        if key == 7:
            image_path = art
        else:
            image_path = art / (
                {
                    1: "forest_ground_04",
                    2: "rock_face_03",
                    3: "aerial_rocks_04",
                    5: "rocky_terrain_02",
                }[key]
                + ".jpg"
            )
        tex.CreateInput("file", T.Asset).Set(Sdf.AssetPath(str(image_path)))
        tex.CreateInput("st", T.Float2).ConnectToSource(read.ConnectableAPI(), "result")
        for axis in "ST":
            tex.CreateInput("wrap" + axis, T.Token).Set("repeat")
        shader.CreateInput("diffuseColor", T.Color3f).ConnectToSource(
            tex.ConnectableAPI(), "rgb"
        )
        shader.CreateInput("roughness", T.Float).Set(0.39 if key == 7 else 0.84)
    return mat


class Camera:
    def __init__(self, app, folder, art, sensor=False):
        self.app = app
        self.folder = folder
        ctx = omni.usd.get_context()
        ctx.new_stage()
        stage = ctx.get_stage()
        UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
        UsdGeom.SetStageMetersPerUnit(stage, 1.0)
        sun = UsdLux.DistantLight.Define(stage, "/Sun")
        sun.CreateIntensityAttr(2300.0)
        sun.CreateColorAttr((1.0, 0.88, 0.74))
        sun.CreateAngleAttr(3.0)
        sun.AddRotateXYZOp().Set((28.0, -44.0, 12.0))
        sky = UsdLux.DomeLight.Define(stage, "/Sky")
        sky.CreateIntensityAttr(840.0)
        sky.CreateColorAttr((0.63, 0.82, 1.0))
        carb.settings.get_settings().set_bool(
            "/rtx/directLighting/sampledLighting/enabled", True
        )
        carb.settings.get_settings().set_bool("/rtx/showDomeLight", True)
        self.ops = {}
        mats = {}
        with np.load(folder / "scene.npz") as data:
            for name in data.files:
                if name[0] != "p":
                    continue
                tag = name[1:]
                b, key = map(int, tag.split("_"))
                path = f"/Body{b}"
                if b not in self.ops:
                    self.ops[b] = UsdGeom.Xform.Define(stage, path).AddTransformOp()
                mesh = UsdGeom.Mesh.Define(stage, path + f"/Shape{key}")
                p = data[name]
                f = data["f" + tag]
                mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(p))
                mesh.CreateFaceVertexCountsAttr(
                    Vt.IntArray.FromNumpy(np.full(len(f) // 3, 3, np.int32))
                )
                mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(f))
                mesh.CreateSubdivisionSchemeAttr("none")
                mesh.CreateDoubleSidedAttr(True)
                if "uv" + tag in data:
                    if 7 not in mats:
                        atlas = folder.resolve() / "fourier.png"
                        atlas.write_bytes(data["albedo"].tobytes())
                        mats[7] = surface(stage, 7, atlas)
                    st = data["uv" + tag]
                    if len(st) != len(f):
                        raise ValueError("incomplete Fourier UV indices")
                    UsdGeom.PrimvarsAPI(mesh).CreatePrimvar(
                        "st", Sdf.ValueTypeNames.TexCoord2fArray, "faceVarying"
                    ).Set(Vt.Vec2fArray.FromNumpy(st))
                    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mats[7])
                elif key >= 100:
                    paint = data["c" + tag][0]
                    finish = tuple(paint)
                    if finish not in mats:
                        mats[finish] = surface(stage, key, art, paint)
                    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mats[finish])
                elif key in [1, 2, 3, 5, 6]:
                    if key not in mats:
                        mats[key] = surface(stage, key, art)
                    uv = (p[:, :2] + p[:, 2:] * [0.41, 0.79]) / (
                        2.35 if key == 1 else 3.5
                    )
                    UsdGeom.PrimvarsAPI(mesh).CreatePrimvar(
                        "st", Sdf.ValueTypeNames.TexCoord2fArray, "vertex"
                    ).Set(Vt.Vec2fArray.FromNumpy(uv.astype("f")))
                    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mats[key])
                else:
                    mesh.CreateDisplayColorPrimvar("vertex").Set(
                        Vt.Vec3fArray.FromNumpy(data["c" + tag])
                    )
        rng = np.random.default_rng(721)
        drops = rng.uniform([21.8, -3, 0], [28.7, 3, 2], size=(260, 3))
        drops = np.vstack([drops + [0, 0, h] for h in (0, 2, 4)])
        rain = UsdGeom.BasisCurves.Define(stage, "/Shower")
        rain.CreateTypeAttr("linear")
        rain.CreateCurveVertexCountsAttr([2] * len(drops))
        rain.CreateWidthsAttr([0.003])
        rain.SetWidthsInterpolation("constant")
        rain.CreatePointsAttr(
            Vt.Vec3fArray.FromNumpy(
                np.stack([drops, drops + [0.014, 0, -0.083]], 1)
                .reshape(-1, 3)
                .astype("f")
            )
        )
        rain.CreateDisplayColorAttr([(0.46, 0.62, 0.75)])
        self.ops[-2] = rain.AddTransformOp()
        cam = UsdGeom.Camera.Define(stage, "/Lens")
        self.ops[-1] = cam.AddTransformOp()
        cam.CreateClippingRangeAttr((0.02, 360.0))
        cam.CreateHorizontalApertureAttr(32.0)
        cam.CreateVerticalApertureAttr(18.0)
        cam.CreateFocalLengthAttr(
            float(9 / np.tan(np.deg2rad(79 if sensor else 45) / 2))
        )
        self.product = rep.create.render_product(
            "/Lens", (640, 360) if sensor else (1280, 720)
        )
        self.ann = {}
        for name in ["rgb", "distance_to_image_plane"] if sensor else ["rgb"]:
            ann = rep.AnnotatorRegistry.get_annotator(name)
            ann.attach([self.product])
            self.ann[name] = ann
        self.warm = False

    def read(self, pose):
        with Sdf.ChangeBlock():
            for b, op in self.ops.items():
                op.Set(Gf.Matrix4d(*pose[b].ravel().tolist()))
        rep.orchestrator.step(
            rt_subframes=6 if not self.warm else 1, pause_timeline=False
        )
        self.warm = True
        return {key: ann.get_data() for key, ann in self.ann.items()}

    def close(self):
        for ann in self.ann.values():
            ann.detach([self.product.path])
        self.product.destroy()
        self.app.update()


def replay(app, folder, art):
    camera = Camera(app, folder, art)
    try:
        frames = np.load(folder / "frames.npy", mmap_mode="r")
        start = time.time()
        for i, p in enumerate(frames):
            a = camera.read(p)
            Image.fromarray(a["rgb"][:, :, :3]).save(
                folder / f"{i:05d}.jpg", quality=94, subsampling=0
            )
            if i % 100 == 0:
                print(folder, i, len(frames), time.time() - start, flush=True)
    finally:
        camera.close()


def serve(app, folder, art):
    camera = None
    folder.mkdir(exist_ok=True)
    try:
        while app.is_running() and not (folder / "stop").exists():
            for req in folder.glob("view-*/request"):
                f = req.parent
                req.unlink()
                if camera is None or camera.folder != f:
                    if camera:
                        camera.close()
                    camera = Camera(app, f, art, True)
                a = camera.read(np.load(f / "pose.npy"))
                np.savez(
                    f / "tmp.npz",
                    rgb=a["rgb"][:, :, :3],
                    depth=np.nan_to_num(
                        a["distance_to_image_plane"], nan=360.0, posinf=360.0
                    ).clip(0.02, 360.0),
                )
                (f / "tmp.npz").replace(f / "result.npz")
            time.sleep(0.02)
    finally:
        if camera:
            camera.close()


if __name__ == "__main__":
    try:
        (serve if "--serve" in sys.argv else replay)(
            app, Path(sys.argv[-1]).resolve(), Path(__file__).resolve().parent / "art"
        )
    finally:
        app.close()
