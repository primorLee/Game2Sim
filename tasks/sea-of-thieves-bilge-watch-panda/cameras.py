"""Isaac RTX display for live RGB and read-only playback of measured states."""

from pathlib import Path
from math import atan2, sin, cos, pi
import gzip
from tempfile import TemporaryDirectory
import shutil
import numpy as np
from pxr import Gf, UsdGeom as G, UsdLux as L, Sdf, UsdShade as S
import omni.usd
import omni.replicator.core as rep

ASSETS = Path(__file__).resolve().parent / "assets"


def matrix(p):
    q = Gf.Quatd(float(p[6]), *map(float, p[3:6]))
    return (
        Gf.Matrix4d(1.0).SetRotate(q.GetNormalized()).SetTranslateOnly(Gf.Vec3d(*map(float, p[:3])))
    )


def at(x, y, z, angle=0.0):
    return (
        Gf.Matrix4d(1.0)
        .SetRotate(Gf.Rotation(Gf.Vec3d(1, 0, 0), float(angle)))
        .SetTranslateOnly(Gf.Vec3d(float(x), float(y), float(z)))
    )


def look(eye, point):
    return (
        Gf.Matrix4d(1.0)
        .SetLookAt(
            Gf.Vec3d(*map(float, eye)), Gf.Vec3d(*map(float, point)), Gf.Vec3d(0.0, 0.0, 1.0)
        )
        .GetInverse()
    )


def lamps(s):
    sky = L.DomeLight.Define(s, "/Light/Sky")
    sky.CreateColorAttr(Gf.Vec3f(0.63, 0.83, 1.0))
    sky.CreateIntensityAttr(540.0)
    sun = L.DistantLight.Define(s, "/Light/Sun")
    sun.CreateColorAttr(Gf.Vec3f(1.0, 0.793, 0.50))
    sun.CreateAngleAttr(3.1)
    sun.CreateIntensityAttr(2900.0)
    sun.AddRotateXYZOp().Set(Gf.Vec3f(0.0, 66.0, -12.0))
    arm = G.Xform.Define(s, "/Light/Local")
    for i, (x, y, z, r, c, power) in enumerate(
        [
            *((1.50, y, 1.45, 0.082, (1.0, 0.478, 0.16), 9700.0) for y in (-1.968, 1.968)),
            *(
                (1.785, y, 1.597, 0.225, (0.49, 0.816, 1.0), 13500.0)
                for y in (-2.30, -0.725, 0.725, 2.30)
            ),
            *((0.065, y, 2.304, 0.374, (1.0, 0.806, 0.621), 15500.0) for y in (-1.42, 1.42)),
            (-1.425, 0.0, 1.806, 0.694, (0.69, 0.801, 1.0), 11200.0),
            (0.552, 0.0, 2.29, 0.278, (1.0, 0.761, 0.489), 11470.0),
        ]
    ):
        p = L.SphereLight.Define(s, "/Light/Local/s" + str(i))
        p.CreateRadiusAttr(r)
        p.CreateColorAttr(Gf.Vec3f(*c))
        p.CreateIntensityAttr(power)
        p.AddTranslateOp().Set(Gf.Vec3d(x, y, z))
    return arm.MakeMatrixXform()


def balls(s):
    mat = S.Material.Define(s, "/BallFinish")
    sh = S.Shader.Define(s, "/BallFinish/Surface")
    sh.CreateIdAttr("UsdPreviewSurface")
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(0.004, 0.385, 0.87))
    sh.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(0.004, 0.122, 0.251))
    sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(0.31)
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.21)
    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    result = []
    for j in range(36):
        p = G.Sphere.Define(s, "/Payload/p" + str(j))
        p.CreateRadiusAttr(0.019)
        S.MaterialBindingAPI.Apply(p.GetPrim()).Bind(mat)
        result.append(p.AddTranslateOp())
    return result


class Cameras:
    def __init__(self, app, names):
        self.app = app
        ctx = omni.usd.get_context()
        ctx.new_stage()
        s = ctx.get_stage()
        # Unpack into a process-private layer directory; texture references
        # stay relative, even from a clean checkout or a read-only asset tree.
        self.tmp = TemporaryDirectory(prefix="g2s-hold-")
        cache = Path(self.tmp.name)
        (cache / "hold.usdc").write_bytes(gzip.decompress((ASSETS / "hold.usdc.gz").read_bytes()))
        try:
            (cache / "textures").symlink_to(ASSETS / "textures", target_is_directory=True)
        except OSError:
            shutil.copytree(ASSETS / "textures", cache / "textures")

        def layer(name):
            return str((cache if name == "hold" else ASSETS) / (name + ".usdc"))

        from dressing import carrier

        layers = [layer(n) for n in ("carrier", "hold")]
        for key in ("arm", "wrist"):
            dst = cache / (key + ".usdc")
            dst.write_bytes(gzip.decompress((ASSETS / (key + ".usdc.gz")).read_bytes()))
            layers.append(str(dst))
        s.GetRootLayer().subLayerPaths = layers
        G.SetStageUpAxis(s, "Z")
        G.SetStageMetersPerUnit(s, 1.0)
        self.links = {
            p.GetName().split("_", 1)[1]: G.Xformable(p).MakeMatrixXform()
            for p in s.GetPrimAtPath("/World/Bodies").GetChildren()
            if not p.GetName().endswith("_world")
        }
        self.links.update(carrier(s))
        if len(self.links) != 16:
            raise ValueError("Missing mobile arm display links")
        self.groups = {
            p.GetName(): G.Xformable(p).MakeMatrixXform()
            for p in s.GetPrimAtPath("/Hold").GetChildren()
            if p.IsA(G.Xform)
        }
        self.drop = balls(s)
        self.light = lamps(s)
        self.transforms = {}
        self.products = {}
        self.images = {}
        self.dim = names
        self.first = True
        print("Cabin groups", list(self.groups), flush=True)
        for n, (w, h) in names.items():
            lens = {
                "head": 80.0,
                "player": 69.0,
                "mount": 36.0,
                "dolly": 55.0,
                "deck": 52.0,
                "hand": 43.0,
                "detail": 41.0,
                "wide": 54.0,
                "hero": 40.0,
                "motor": 49.0,
                "port": 50.0,
                "cut": 38.0,
                "service": 50.0,
                "front": 46.0,
                "meter": 47.0,
                "pour": 56.0,
                "spill": 57.0,
                "glass": 50.0,
                "rail": 51.0,
            }[n]
            c = G.Camera.Define(s, "/Cameras/" + n)
            c.CreateVerticalApertureAttr(24.0)
            c.CreateHorizontalApertureAttr(24.0 * w / h)
            c.CreateFocalLengthAttr(12.0 / np.tan(np.deg2rad(lens) / 2))
            c.CreateClippingRangeAttr(Gf.Vec2f(0.01, 150.0))
            self.transforms[n] = c.AddTransformOp()
        for _ in range(14):
            app.update()
        app.reset_render_settings()
        for n, shape in names.items():
            target = rep.create.render_product("/Cameras/" + n, shape)
            rgb = rep.AnnotatorRegistry.get_annotator("rgb")
            rgb.attach([target])
            self.products[n] = target
            self.images[n] = rgb

    def arrange(self, s):
        self.scene = s
        x = s["x"]
        mid = s["far"] / 2
        self.mid = mid
        self.sign = 1 if mid > 0 else -1
        self.bay = s["bay"]
        self.light.Set(at(0, mid, 0))
        self.groups["hull"].Set(at(0, mid, 0))
        self.groups["outside"].Set(at(0, mid, 0))
        self.groups["hullDetails"].Set(at(0, mid, 0))
        self.dial = self.bay - self.sign * 0.812
        self.groups["tank"].Set(at(x + 0.278, self.dial, 0.18))
        self.groups["mill"].Set(at(x, self.bay, 0.62))
        dy = 0.69 if s["profile"] == "miss_bin" else 0.0
        self.groups["collector"].Set(at(x, self.bay + dy, 0.62))
        for name, y in (("near", 0.0), ("far", s["far"])):
            self.groups[name + "Frame"].Set(at(x, y, 0.853))

    def draw(self, links, names, fixtures, xyz, sealed, water, seconds, samples=4, rotor=None):
        scene = self.scene
        mid = self.mid
        m = self.sign
        X = scene["x"]
        Y = self.bay
        torso = links[list(names).index("chassis")]
        x, y = map(float, torso[:2])
        wrist = links[list(names).index("hand")]
        eye = Gf.Vec3d(-0.073, -0.178, 0.036)
        focus_point = Gf.Vec3d(0.105, 0.005, 0.062)
        head = Gf.Matrix4d(1.0).SetLookAt(
            eye, focus_point, Gf.Vec3d(0.0, 0.0, -1.0)
        ).GetInverse() * matrix(wrist)
        tilt = 0.28 + 0.33 * min(1.0, max(0.0, (x - 0.262) / 0.63))
        a, b, c, d = map(float, torso[3:])
        yaw = atan2(2 * (d * c + a * b), 1 - 2 * (b * b + c * c))
        ca, sa = cos(yaw), sin(yaw)
        nearest = min([0.0, Y, scene["far"]], key=lambda yy: abs(yy - y))
        # The external cameras are only for the reader.

        poses = {
            "mount": look((-0.395, -0.52, 0.7311), (0.072, 0.0, 0.4611)) * matrix(torso),
            "dolly": look((-0.52, -1.54, 0.960), (0.165, 0.0, 0.626)) * matrix(torso),
            "head": head,
            "player": look(
                (x - 0.21 * ca + 0.435 * sa, y - 0.21 * sa - 0.435 * ca, 1.509),
                (x + 1.058 * ca, y + 1.058 * sa, 1.44 - tilt),
            ),
            "deck": look((-2.395, mid + 0.152, 1.595), (1.18, mid, 0.685)),
            "wide": look((-1.776, mid, 1.983), (1.13, mid, 0.961)),
            "hand": look((x + 0.012, y + 0.76 * m, 1.18), (X - 0.088, nearest, 0.849)),
            "detail": look((X - 0.942, Y + 0.758, 1.084), (X, Y, 0.701)),
            "hero": look((0.025, Y + 1.92 * m, 1.218), (0.39 + x * 0.62, Y, 0.779)),
            "motor": look((0.36, Y - 1.12 * m, 1.23), (X - 0.15, Y, 0.762)),
            "port": look((-0.65, y + m * 1.75, 1.365), (0.88, y, 0.88)),
            "cut": look((X - 0.758, nearest - 0.61 * m, 1.18), (X, nearest, 0.85)),
            "service": look(
                (-1.56 + x * 0.71, min(mid + 2.917, max(mid - 2.917, y + 1.796 * m)), 1.37),
                (0.66 + x * 0.293, y, 0.510),
            ),
            "meter": look((0.179, self.dial - 0.324, 1.011), (1.643, self.dial, 0.723)),
            "pour": look((X + 0.393, Y + 0.603 * m, 0.819), (X + 0.036, Y, 0.478)),
            "spill": look((X - 0.48, Y - 0.87, 0.821), (X + 0.06, Y + 0.14, 0.430)),
            "glass": look((X - 0.109, Y + 0.805 * m, 0.938), (X + 0.038, Y, 0.491)),
            "rail": look((-0.489, mid - 1.71, 1.56), (1.154, mid + 0.8, 0.84)),
            "front": look((-0.281, y - 1.42 * m, 1.45), (0.968, y, 0.925)),
        }
        keys = ("near", "far", "pail", "tray0", "tray1", "tray2")
        with Sdf.ChangeBlock():
            yaw90 = Gf.Matrix4d(1.0).SetRotate(Gf.Rotation(Gf.Vec3d(0, 0, 1), -90.0))
            for n, p in zip(names, links):
                mtx = matrix(p)
                if n == "chassis":
                    mtx = yaw90 * mtx
                if n.startswith("wheel"):
                    if rotor is None:
                        raise ValueError("recorded hub angles required")
                    phase = float(rotor[int(n[-1])])
                    spin = Gf.Matrix4d(1.0).SetRotate(
                        Gf.Rotation(Gf.Vec3d(1, 0, 0), -phase * 180 / pi)
                    )
                    mtx = spin * yaw90 * matrix([*p[:3], *torso[3:]])
                self.links[str(n)].Set(mtx)
            for n, p in zip(keys, fixtures):
                self.groups[n].Set(matrix(p))
            for op, p in zip(self.drop, xyz):
                op.Set(Gf.Vec3d(*map(float, p)))
            # The sight glass reads the game counter in units.
            # The sea and spray are decoration, with no rigid-body effect.
            self.groups["ocean"].Set(
                at(0, mid + 0.298 * sin(seconds * 0.67), 0.055 * sin(2.12 * seconds))
            )
            h = max(0.0001, min(1.0, float(water) / scene["capacity"]))
            scale = Gf.Matrix4d(1.0).SetScale(Gf.Vec3d(1.0, 1.0, h))
            self.groups["column"].Set(scale * at(X + 0.278, self.dial, 0.249))
            self.groups["floatLine"].Set(at(X + 0.278, self.dial, 0.249 + 0.792 * h))
            for i, (n, yy) in enumerate([("near", 0.0), ("far", scene["far"])]):
                rate = scene["leaks"][i]
                shut = bool(sealed[i])
                self.groups[n + "Needle"].Set(
                    at(X + 0.06, yy, 1.308, -116.0 + (0.0 if shut else 232.0 * rate / 0.54))
                )
                self.groups[n + "Leak"].Set(at(X, yy, -5.0 if shut else 0.853))
                w = (0.153 + 2.04 * rate) * (1.0 + 0.051 * sin(18.1 * seconds))
                jet = Gf.Matrix4d(1.0).SetScale(Gf.Vec3d(1.0, w, 1.0))
                self.groups[n + "Jet"].Set(jet * at(X, yy, -5.0 if shut else 0.853))
                fall = (seconds * 2.811) % 1
                self.groups[n + "Spray"].Set(
                    jet * at(X - 0.043 * fall, yy, -5.0 if shut else 0.927 - 0.10 * fall)
                )
                self.groups[n + "Shut"].Set(at(X, yy, 0.853 if shut else -5.0))
            for n, op in self.transforms.items():
                op.Set(poses[n])
        for _ in range(13 if self.first else 1):
            self.app.update()
        self.first = False
        rep.orchestrator.step(rt_subframes=samples, delta_time=0.0, pause_timeline=False)
        out = {}
        for n, annot in self.images.items():
            w, h = self.dim[n]
            a = np.asarray(annot.get_data())
            if a.size not in (w * h * 3, w * h * 4) or a.dtype != np.uint8:
                raise RuntimeError("Invalid RGB readback for " + n)
            out[n] = a.reshape(h, w, -1)[:, :, :3].copy()
        return out

    def close(self):
        rep.orchestrator.stop()
        rep.orchestrator.wait_until_complete()
        ctx = omni.usd.get_context()
        if ctx.can_close_stage():
            ctx.close_stage()
        self.app.update()
        self.tmp.cleanup()
