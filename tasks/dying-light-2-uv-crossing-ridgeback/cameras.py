"""Observer-only RTX stage. Physical motion is always read from PhysX."""

from pathlib import Path
import gzip
from math import atan2, cos, sin, pi
import numpy as np
from pxr import Gf, UsdGeom as G, UsdLux as L, Sdf
import omni.usd
import omni.replicator.core as rep
from env.rules import FIXTURES

ASSETS = Path(__file__).resolve().parent / "assets"


def matrix(p):
    m = Gf.Matrix4d(1.0)
    m.SetRotate(Gf.Quatd(float(p[6]), *map(float, p[3:6])))
    m.SetTranslateOnly(Gf.Vec3d(*map(float, p[:3])))
    return m


def look(a, b):
    return (
        Gf.Matrix4d(1.0).SetLookAt(Gf.Vec3d(*a), Gf.Vec3d(*b), Gf.Vec3d(0.0, 0.0, 1.0)).GetInverse()
    )


def lights(stage):
    def lamp(name, color, pos, radius, intensity):
        node = L.SphereLight.Define(stage, "/Lights/" + name)
        node.CreateRadiusAttr(radius)
        node.CreateColorAttr(Gf.Vec3f(*color))
        node.CreateIntensityAttr(intensity)
        node.AddTranslateOp().Set(Gf.Vec3d(*pos))
        return node

    sky = L.DomeLight.Define(stage, "/Lights/Sky")
    sky.CreateColorAttr(Gf.Vec3f(0.15,0.225,0.40))
    sky.CreateIntensityAttr(426.)
    sun = L.DistantLight.Define(stage, "/Lights/Sunset")
    sun.CreateColorAttr(Gf.Vec3f(.48,.60,1.))
    sun.CreateAngleAttr(3.8)
    sun.CreateIntensityAttr(2180.)
    sun.AddRotateXYZOp().Set(Gf.Vec3f(74.0, 0.0, 55.0))
    for i, x in enumerate([-1.1, 3.55, 9.55, 13.9]):
        for s, name in ((-1, "right"), (1, "left")):
            lamp(name + str(i), (1.0, 0.63, 0.35), (x, 1.94 * s, 2.21), 0.087, 6500.0)
        lamp("work" + str(i), (0.64, 0.80, 1.0), (x, 0.0, 2.48), 0.35, 2950.0)
    for n, x in enumerate((1.86, 9.94)):
        lamp("panel" + str(n), (0.83, 0.91, 1.0), (x, 1.00, 1.76), 0.219, 8700.0)
        lamp("rim" + str(n), (1.0, 0.66, 0.43), (x + 1.0, -0.79, 1.83), 0.13, 2850.0)
    lamp("landing", (0.11, 1.0, 0.67), (15.54, 0, 1.99), 0.28, 3600.0)
    uv = lamp("UV", (0.29, 0.032, 1.0), (6.0, 1.0, 0.82), 0.32, 7900.0)
    return uv.GetOrderedXformOps()[0]


class Cameras:
    def __init__(self, app, names):
        self.app = app
        ctx = omni.usd.get_context()
        ctx.new_stage()
        s = ctx.get_stage()
        from dressing import carrier
        cache=ASSETS.parent/"downloads"/"display"
        cache.mkdir(parents=True,exist_ok=True)
        layers=[str(ASSETS / (n+".usdc")) for n in ("carrier","roof")]
        for key in ("arm","wrist"):
            dst=cache/(key+".usdc")
            dst.write_bytes(gzip.decompress((ASSETS/(key+".usdc.gz")).read_bytes()))
            layers.append(str(dst))
        s.GetRootLayer().subLayerPaths=layers
        G.SetStageUpAxis(s, "Z")
        G.SetStageMetersPerUnit(s, 1.0)
        self.links={p.GetName().split("_",1)[1]:G.Xformable(p).MakeMatrixXform()
                    for p in s.GetPrimAtPath("/World/Bodies").GetChildren()
                    if not p.GetName().endswith("_world")}
        self.links.update(carrier(s))
        if len(self.links)!=16:
            raise ValueError("Missing mobile arm display links")
        self.props = {
            n: G.Xformable(s.GetPrimAtPath("/Bridge/" + n)).MakeMatrixXform()
            for n in (*FIXTURES, "post1", "post2", "pool", "power")
        }
        self.light = lights(s)
        self.transforms = {}
        self.products = {}
        self.images = {}
        self.dim = names
        self.first = True
        for n, (w, h) in names.items():
            angle = {
                "player": 61.0,
                "mount": 36.0,
                "dolly": 55.0,
                "head": 86.0,
                "hand": 39.0,
                "profile": 52.0,
                "follow": 45.0,
                "wide": 46.0,
                "side": 44.0,
                "feet": 56.0,
                "portrait": 43.0,
                "threequarter": 43.0,
            }[n]
            c = G.Camera.Define(s, "/Cameras/" + n)
            c.CreateVerticalApertureAttr(24.0)
            c.CreateHorizontalApertureAttr(24.0 * w / h)
            c.CreateFocalLengthAttr(12.0 / np.tan(np.deg2rad(angle) / 2))
            c.CreateClippingRangeAttr(Gf.Vec2f(0.125 if n == "player" else 0.009, 210.0))
            self.transforms[n] = c.AddTransformOp()
        for _ in range(12):
            app.update()
        app.reset_render_settings()
        for n, shape in names.items():
            product = rep.create.render_product("/Cameras/" + n, shape)
            rgb = rep.AnnotatorRegistry.get_annotator("rgb")
            rgb.attach([product])
            self.products[n] = product
            self.images[n] = rgb

    def arrange(self, start):
        x, y = start["uv"]
        self.gates = start["gate1"], start["gate2"]
        side = 1.0 if y > 0 else -1.0
        r = start["radius"]
        self.props["pool"].Set(
            Gf.Matrix4d(1.0).SetScale(Gf.Vec3d(r, r, 1.0)).SetTranslateOnly(Gf.Vec3d(x, y, 0.0))
        )
        self.props["power"].Set(
            matrix([x, side * 2.215, 0.0, 0.0, 0.0, float(y < 0), float(y >= 0)])
        )
        self.light.Set(Gf.Vec3d(x, side * 1.62, 0.78))
        for n in ("1", "2"):
            self.props["post" + n].Set(matrix([start["gate" + n], 0.0, 0.0, 0.0, 0.0, 0.0, 1.0]))

    def draw(self, links, names, fixtures, samples=4, rotor=None):
        torso = links[list(names).index("chassis")]
        x, y, z = map(float, torso[:3])
        a, b, c, d = map(float, torso[3:])
        yaw = atan2(2 * (d * c + a * b), 1 - 2 * (b * b + c * c))
        ca, sa = cos(yaw), sin(yaw)
        ahead = min((g - x for g in self.gates), key=abs)
        focus = np.clip(min((1.57 - ahead) / 0.80, (ahead + 0.18) / 0.44), 0.0, 1.0)
        tilt = 0.35 + 0.465 * focus
        wrist=links[list(names).index("hand")]
        eye=Gf.Vec3d(-.073,-.178,.036)
        focus_point=Gf.Vec3d(.105,.005,.062)
        relative=Gf.Matrix4d(1.).SetLookAt(eye,focus_point,Gf.Vec3d(0.,0.,-1.)).GetInverse()
        poses = {
            "mount": look((-0.395, -0.52, 0.7311), (0.072, 0.0, 0.4611)) * matrix(torso),
            "dolly": look((-0.52, -1.54, 0.960), (0.165, 0.0, 0.626)) * matrix(torso),
            "head": relative*matrix(wrist),
            "feet": look((0.18, 0.0, 0.15), (0.64, 0.0, -0.78)) * matrix(torso),
            "player": look(
                (x + 0.245 * ca +.245*sa, y + 0.245 * sa-.245*ca, 1.565),
                (x + (0.245 + cos(tilt)) * ca, y + (0.245 + cos(tilt)) * sa-.10, 1.565 - sin(tilt)),
            ),
            "hand": look((x + .52, y + 1.03, 1.23), (x + 0.68, y + 0.10, 1.0)),
            "profile": look((x - 0.08, y + 1.83, 1.209), (x + 0.23, y, 0.77)),
            "follow": look((x - 2.42, y * 0.73 - 0.51, 1.70), (x + 0.46, y * 0.76, 0.68)),
            "side": look((x + 1.29, -1.93, 1.52), (x + 0.03, y * 0.86, 0.71)),
            "portrait": look((x + 1.51, y + 1.69, 1.11), (x - 0.05, y, 0.72)),
            "threequarter": look((x + 2.13, y + 0.79, 1.00), (x - 0.05, y, 0.70)),
            "wide": look((x - 2.43, -1.53, 2.26), (x + 1.12, y * 0.75, 0.58)),
        }
        if -0.52 < ahead < 1.58:
            poses["follow"] = poses["profile"]
        with Sdf.ChangeBlock():
            for n, p in zip(names, links):
                m=matrix(p)
                yaw90=Gf.Matrix4d(1.).SetRotate(Gf.Rotation(Gf.Vec3d(0,0,1),-90.))
                if n=="chassis":
                    m=yaw90*m
                if n.startswith("wheel"):
                    # Integrate the driven hub component only. The effective
                    # contact sphere has additional passive spin.
                    if rotor is None:
                        raise ValueError("actual wheel phases required")
                    phase=float(rotor[int(n[-1])])
                    spin=Gf.Matrix4d(1.).SetRotate(Gf.Rotation(Gf.Vec3d(1,0,0),-phase*180/pi))
                    m=spin*yaw90*matrix([*p[:3],*torso[3:]])
                self.links[str(n)].Set(m)
            for n, p in zip(FIXTURES, fixtures):
                self.props[n].Set(matrix(p))
            for n, op in self.transforms.items():
                op.Set(poses[n])
        for _ in range(10 if self.first else 1):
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
        # In Kit 106.5 multiple RGB products share a HostCopy node. Let the
        # stage own graph teardown so that no product removes it twice.
        rep.orchestrator.stop()
        rep.orchestrator.wait_until_complete()
        ctx = omni.usd.get_context()
        if ctx.can_close_stage():
            ctx.close_stage()
        self.app.update()
