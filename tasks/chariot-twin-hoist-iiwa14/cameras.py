"""Isaac RTX. Identical viewer for an RGB client and for measured playback."""

from pathlib import Path
from math import cos, sin, pi
import gzip, shutil
from tempfile import TemporaryDirectory
import numpy as np
from pxr import Gf, Sdf, UsdGeom as G, UsdShade as S, UsdLux as L
import omni.usd
import omni.replicator.core as rep
from env.layout import X, Y, ROWS, GATE, GEM, PAD, EYE, SLOTS, bays
from env.model import DEX3, MODEL, TCP
from env.detect import axes

ASSETS = Path(__file__).resolve().parent / "assets"


def matrix(p):
    q = Gf.Quatd(float(p[6]), *map(float, p[3:6]))
    return (
        Gf.Matrix4d(1.0)
        .SetRotate(q.GetNormalized())
        .SetTranslateOnly(Gf.Vec3d(*map(float, p[:3])))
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
            Gf.Vec3d(*map(float, eye)),
            Gf.Vec3d(*map(float, point)),
            Gf.Vec3d(0.0, 0.0, 1.0),
        )
        .GetInverse()
    )


def translation(p):
    return Gf.Matrix4d(1.0).SetTranslate(Gf.Vec3d(*map(float, p)))


def line_shape(a, b, length):
    """Solve for lateral sag of a slack cord with both endpoints on their measured eyes."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    u = np.linspace(0, 1, 19)[:, None]
    points = a * (1 - u) + u * b
    if np.linalg.norm(b - a) + 0.00005 >= length:
        return points
    wave = 4 * u * (1 - u) * np.array([0.0, 1.0, -0.15])
    lo, hi = 0.0, length
    for _ in range(16):
        m = (lo + hi) * 0.5
        arc = points + m * wave
        if np.linalg.norm(np.diff(arc, axis=0), axis=1).sum() < length:
            lo = m
        else:
            hi = m
    return points + 0.5 * (lo + hi) * wave


def shader(s, path, c, metal=0.0, rough=0.45, glow=0.0):
    mat = S.Material.Define(s, path)
    p = S.Shader.Define(s, path + "/Surface")
    p.CreateIdAttr("UsdPreviewSurface")
    p.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*c))
    p.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(
        Gf.Vec3f(*(v * glow for v in c))
    )
    p.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
    p.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metal)
    mat.CreateSurfaceOutput().ConnectToSource(p.ConnectableAPI(), "surface")
    return mat


def bind(item, material):
    S.MaterialBindingAPI.Apply(item.GetPrim()).Bind(material)


def gem(s, key, j):
    m = G.Mesh.Define(s, "/Gems/g" + str(key))
    n = 10
    v = [(0.0, 0.0, -GEM)]
    for i, (h, r) in enumerate(((0.010, 0.020), (-0.002, 0.022), (-0.012, 0.018))):
        for k in range(n):
            a = (k + (i % 2) * 0.5) * 2 * pi / n
            v.append((cos(a) * r, sin(a) * r, -h))
    v.append((0.0, 0.0, GEM))
    f = []
    for i in range(n):
        a, b = i + 1, 1 + (i + 1) % n
        f.extend([(0, b, a), (a + 2 * n, b + 2 * n, 3 * n + 1)])
        for k in (0, n):
            f.extend([(a + k, b + k, b + k + n), (a + k, b + k + n, a + k + n)])
    m.CreatePointsAttr(v)
    m.CreateFaceVertexCountsAttr([3] * len(f))
    m.CreateFaceVertexIndicesAttr([i for fs in f for i in fs])
    m.CreateSubdivisionSchemeAttr("none")
    bind(
        m,
        shader(
            s,
            "/Optics/Stone" + str(key),
            (0.008, 0.566, 0.93) if not j else (0.97, 0.306, 0.013),
            0.36,
            0.16,
            0.89,
        ),
    )
    return m.AddTransformOp()


def plaque(s, group, mm, x, z, h, which):
    """Raised seven-segment numerals on the handle or the overhead receiver."""
    v = []
    for i, digit in enumerate(str(mm)):
        mid = (i - 1) * h * 0.679
        for k, (u, w, a, b) in enumerate(
            (
                (0, 0.46, 0.48, 0.086),
                (0.246, 0.23, 0.088, 0.415),
                (0.246, -0.23, 0.088, 0.415),
                (0, -0.46, 0.48, 0.086),
                (-0.246, -0.23, 0.088, 0.415),
                (-0.246, 0.23, 0.088, 0.415),
                (0, 0, 0.48, 0.086),
            )
        ):
            if not (63, 6, 91, 79, 102, 109, 125, 7, 127, 111)[int(digit)] & (1 << k):
                continue
            for q, r in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v.append((x, mid + (u + a * q * 0.5) * h, z + (w + b * r * 0.5) * h))
    m = G.Mesh.Define(s, "/Mine/" + group + "/Readout")
    m.CreatePointsAttr(v)
    m.CreateFaceVertexCountsAttr([4] * (len(v) // 4))
    m.CreateFaceVertexIndicesAttr(list(range(len(v))))
    m.CreateSubdivisionSchemeAttr("none")
    c = (0.55, 0.95, 1.0) if which == 0 else (1.0, 0.66, 0.19)
    bind(m, shader(s, "/Optics/Readout" + group, c, 0.18, 0.37, 0.95))


def illumination(s):
    sky = L.DomeLight.Define(s, "/Light/sky")
    sky.CreateColorAttr(Gf.Vec3f(0.59, 0.741, 1.0))
    sky.CreateIntensityAttr(382.0)
    sun = L.DistantLight.Define(s, "/Light/key")
    sun.CreateColorAttr(Gf.Vec3f(0.809, 0.914, 1.0))
    sun.CreateIntensityAttr(902.0)
    sun.CreateAngleAttr(9.0)
    sun.AddRotateXYZOp().Set(Gf.Vec3f(0.0, 45.0, -29.0))

    def orb(tag, xyz, radius, c, power):
        l = L.SphereLight.Define(s, "/Light/" + tag)
        l.CreateColorAttr(Gf.Vec3f(*c))
        l.CreateIntensityAttr(power)
        l.CreateRadiusAttr(radius)
        l.AddTranslateOp().Set(Gf.Vec3d(*xyz))

    for j in range(7):
        y = (j - 3) * 1.694 + 0.15
        orb("amber" + str(j), (-0.523, y, 0.862), 0.060, (1.0, 0.40, 0.095), 8900.0)
        orb("side" + str(j), (-1.12, y - 0.73, 0.36), 0.17, (0.012, 0.579, 1.0), 680.0)
        orb(
            "crown" + str(j),
            (0.904, y - 0.11, 2.27),
            0.236,
            (1.0, 0.739, 0.441),
            1410.0,
        )
        orb(
            "fill" + str(j),
            (1.316, y + 0.315, 0.406),
            0.194,
            (0.51, 0.735, 0.966),
            563.0,
        )
        orb(
            "water" + str(j),
            (0.71, y + 0.14, -0.857),
            0.177,
            (0.039, 0.561, 0.93),
            1130.0,
        )


class Cameras:
    def __init__(self, app, dims, arms=2):
        self.app = app
        self.tmp = TemporaryDirectory(prefix="shaft-")
        ctx = omni.usd.get_context()
        ctx.new_stage()
        s = self.s = ctx.get_stage()
        cache = Path(self.tmp.name)
        try:
            (cache / "textures").symlink_to(
                ASSETS / "textures", target_is_directory=True
            )
        except OSError:
            shutil.copytree(ASSETS / "textures", cache / "textures")

        def source(key):
            p = ASSETS / (key + ".usdc")
            if p.exists():
                return str(p)
            p = cache / (key + ".usdc")
            p.write_bytes(gzip.decompress((ASSETS / (key + ".usdc.gz")).read_bytes()))
            return str(p)

        files = (
            ["wrist", "arm"]
            if MODEL == "panda.json.gz"
            else (["dex3", "robot"] if DEX3 else ["robot"])
        ) + ["mine"]
        s.GetRootLayer().subLayerPaths = [source(key) for key in files]
        G.SetStageUpAxis(s, "Z")
        G.SetStageMetersPerUnit(s, 1.0)
        root = s.GetRootLayer()
        parts = {
            p.GetName().split("_", 1)[1]: p
            for p in s.GetPrimAtPath("/World/Bodies").GetChildren()
            if not p.GetName().endswith("_world")
        }
        parts.update(
            chassis=s.GetPrimAtPath("/Mine/chassis"),
            **{"wheel" + str(k): s.GetPrimAtPath("/Mine/tire") for k in range(4)},
        )
        self.rigs = []
        for j in range(arms):
            ops = {}
            base = "/Display/R" + str(j)
            G.Xform.Define(s, base)
            for name, prim in parts.items():
                src = prim.GetPrimStack()[0]
                if not Sdf.CopySpec(
                    src.layer, src.path, root, Sdf.Path(base + "/" + name)
                ):
                    raise RuntimeError(name)
                ops[name] = G.Xformable(
                    s.GetPrimAtPath(base + "/" + name)
                ).MakeMatrixXform()
            self.rigs.append(ops)
        for path in ("/World/Bodies", "/Mine/chassis", "/Mine/tire"):
            G.Imageable(s.GetPrimAtPath(path)).MakeInvisible()
        self.group = {
            p.GetName(): G.Xformable(p).MakeMatrixXform()
            for p in s.GetPrimAtPath("/Mine").GetChildren()
            if p.IsA(G.Xform) and p.GetName() not in ("chassis", "tire")
        }
        self.gems = [gem(s, k, k // 3) for k in range(6)]
        self.rope = []
        for j in (0, 1):
            line = G.BasisCurves.Define(s, "/Cord/r" + str(j))
            line.CreateTypeAttr("linear")
            line.CreateCurveVertexCountsAttr([19])
            line.CreateWidthsAttr([0.0075] * 19)
            line.CreatePointsAttr([Gf.Vec3f(0, 0, x / 40) for x in range(19)])
            bind(
                line,
                shader(
                    s,
                    "/Optics/Line" + str(j),
                    (0.689, 0.913, 0.871) if j == 0 else (1.0, 0.68, 0.206),
                    0.18,
                    0.39,
                    0.32,
                ),
            )
            self.rope.append(line.GetPointsAttr())
        illumination(s)
        self.xform = {}
        self.products = []
        self.readers = {}
        self.dims = dims
        self.first = True
        print("VIEW", list(parts), list(self.group))
        for n, (w, h) in dims.items():
            fov = dict(
                player=44.0,
                left=75.0,
                right=75.0,
                hero=40.0,
                detail=38.0,
                pour=47.0,
                feet=38.0,
                wide=51.0,
                close=40.0,
                side=44.0,
            )[n]
            c = G.Camera.Define(s, "/Camera/" + n)
            c.CreateHorizontalApertureAttr(24.0 * w / h)
            c.CreateVerticalApertureAttr(24.0)
            c.CreateFocalLengthAttr(12.0 / np.tan(np.deg2rad(fov * 0.5)))
            c.CreateClippingRangeAttr(Gf.Vec2f(0.006, 75.0))
            self.xform[n] = c.AddTransformOp()
        for _ in range(14):
            app.update()
        app.reset_render_settings()
        for n, shape in dims.items():
            p = rep.create.render_product("/Camera/" + n, shape)
            rgb = rep.AnnotatorRegistry.get_annotator("rgb")
            rgb.attach([p])
            self.products.append(p)
            self.readers[n] = rgb

    def arrange(self, layout):
        self.layout = layout
        self.end = layout["targets"][-1] / 1000
        self.side = layout["direction"]
        self.group["exit"].Set(translation((0, self.end, 0)))
        self.bays = bays(layout)
        for j, (y, z) in enumerate(self.bays):
            plaque(self.s, "grip" + str(j), layout["lines"][j], 0.0382, 0.004, 0.015, j)
            plaque(
                self.s,
                "machine" + str(j),
                layout["heights"][j],
                0.0334,
                0.192,
                0.038,
                j,
            )
            self.group["machine" + str(j)].Set(translation((X, y + SLOTS[j], GATE)))

    def draw(self, names, bodies, items, slide, samples=4):
        h = list(names).index("hand")
        c = list(names).index("chassis")
        y = float(bodies[:, c, 1].mean())
        s = self.side

        def wrist(j):
            pose = bodies[min(j, len(bodies) - 1), h]
            local = (
                Gf.Matrix4d(1.0)
                .SetLookAt(
                    Gf.Vec3d(0.134, -0.07, 0.028),
                    Gf.Vec3d(0.0, 0.0, TCP + 0.065),
                    Gf.Vec3d(0.0, 0.0, -1.0),
                )
                .GetInverse()
            )
            return local * matrix(pose)

        first = float(bodies[0, c, 1])
        nearest = min([0.0, self.end], key=lambda x: abs(x - y))
        y0 = min(
            [v[0] + SLOTS[k] for k, v in enumerate(self.bays)], key=lambda x: abs(x - y)
        )
        views = dict(
            player=look((3.068, y - 0.173, 1.322), (0.422, y, 0.764)),
            hero=look((2.584, y - 1.675, 1.361), (0.354, y, 0.734)),
            wide=look((3.94, self.end * 0.47, 1.76), (0.25, self.end * 0.5, 0.56)),
            left=wrist(0),
            right=wrist(1),
            detail=look((X + 0.39, first - 0.205, 0.73), (X, first, 0.55)),
            close=look((X + 0.523, first - 0.224, 0.867), (X, first, 0.541)),
            pour=look((X + 0.785, y0 - 0.468, 0.79), (X, y0, 0.437)),
            side=look((1.92, y + 0.012, 0.77), (0.445, y, 0.56)),
            feet=look((0.915, first - 0.58, 0.55), (0.085, first, 0.243)),
        )
        with Sdf.ChangeBlock():
            for j, rig in enumerate(self.rigs):
                for n, p in zip(names, bodies[j]):
                    rig[str(n)].Set(matrix(p))
            for tag, p in zip(("cart", "grip0", "grip1"), items):
                self.group[tag].Set(matrix(p))
            for i in (0, 1):
                yt = self.bays[i][0] + SLOTS[i]
                self.group["gate" + str(i)].Set(
                    translation((X + float(slide[i]), yt, GATE - 0.006))
                )
                a = items[0]
                b = items[i + 1]
                bottom = (
                    np.asarray(a[:3])
                    + np.array(axes(a)[1]) * ROWS[i]
                    + np.array(axes(a)[2]) * EYE
                )
                top = np.asarray(b[:3]) - np.array(axes(b)[2]) * PAD
                pts = line_shape(bottom, top, self.layout["lines"][i] / 1000.0)
                self.rope[i].Set([Gf.Vec3f(*map(float, p)) for p in pts])
            for p, op in zip(items[3:], self.gems):
                op.Set(matrix(p))
            for name, op in self.xform.items():
                op.Set(views[name])
        for _ in range(16 if self.first else 1):
            self.app.update()
        self.first = False
        rep.orchestrator.step(
            rt_subframes=samples, delta_time=0.0, pause_timeline=False
        )
        out = {}
        for n, rgb in self.readers.items():
            w, h = self.dims[n]
            a = np.asarray(rgb.get_data())
            if a.size not in (w * h * 3, w * h * 4) or a.dtype != np.uint8:
                raise RuntimeError(n + " missing pixels")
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
