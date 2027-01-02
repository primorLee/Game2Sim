"""Rigid links in the chassis frame. Each gripper has its own driven joints."""

from pathlib import Path
from math import pi
import gzip, json
from pxr import Gf, PhysxSchema as P, Usd, UsdGeom as G, UsdPhysics as U, UsdShade
from .model import PX, PZ, SHOE, DEX3, SPEED, MAX, MODEL
from . import model as config

WHEEL = 0.0759
AXLE = 0.319
HALF = 0.2755
MOUNT = PZ - WHEEL
ASSETS = Path(__file__).resolve().parents[1] / "assets"
ARM = json.loads(gzip.decompress((ASSETS / MODEL).read_bytes()))
HUBS = tuple(f"drive{i}" for i in range(4))
NAMES = tuple(f"joint{i + 1}" for i in range(7)) + ("finger_joint1", "finger_joint2")
FINGERS = ("left_finger", "right_finger")
if DEX3:
    tool = config.tool
    NAMES = NAMES[:7] + tool.fit(ARM, ASSETS)
    FINGERS = tool.TIPS
KP = (4500.0, 4500.0, 3500.0, 3500.0, 2000.0, 2000.0, 2000.0)
KD = tuple(k * 0.10 for k in KP)


def pose(shape, xyz, quat=None):
    shape.AddTranslateOp().Set(Gf.Vec3d(*xyz))
    if quat is not None:
        shape.AddOrientOp().Set(Gf.Quatf(*quat))
    return shape.GetPrim()


def material(stage, name, mu):
    mat = UsdShade.Material.Define(stage, "/World/PhysicsMaterials/" + name)
    api = U.MaterialAPI.Apply(mat.GetPrim())
    api.CreateStaticFrictionAttr(float(mu))
    api.CreateDynamicFrictionAttr(float(mu))
    api.CreateRestitutionAttr(0.0)
    return mat


def collision(prim, mat=None):
    U.CollisionAPI.Apply(prim)
    c = P.PhysxCollisionAPI.Apply(prim)
    c.CreateRestOffsetAttr(0.0)
    c.CreateContactOffsetAttr(0.0005)
    if mat:
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(
            mat, UsdShade.Tokens.weakerThanDescendants, "physics"
        )
    G.Imageable(prim).CreatePurposeAttr("guide")


def box(stage, path, xyz, size, mat=None, quat=None):
    cube = G.Cube.Define(stage, path)
    cube.CreateSizeAttr(1.0)
    prim = pose(cube, xyz, quat)
    cube.AddScaleOp().Set(Gf.Vec3f(*size))
    collision(prim, mat)
    return prim


def dynamic(prim, mass, report=False):
    U.RigidBodyAPI.Apply(prim)
    a = P.PhysxRigidBodyAPI.Apply(prim)
    a.CreateSleepThresholdAttr(0.0)
    a.CreateStabilizationThresholdAttr(0.0)
    a.CreateLinearDampingAttr(0.0)
    a.CreateMaxDepenetrationVelocityAttr(0.35)
    a.CreateAngularDampingAttr(0.05)
    a.CreateSolverPositionIterationCountAttr(16)
    a.CreateSolverVelocityIterationCountAttr(4)
    if report:
        P.PhysxContactReportAPI.Apply(prim).CreateThresholdAttr(0.0)
    m = U.MassAPI.Apply(prim)
    m.CreateMassAttr(float(mass))
    return m


def connect(joint, parent, child, xyz, quat=(1.0, 0.0, 0.0, 0.0)):
    if parent:
        joint.CreateBody0Rel().SetTargets([parent])
    joint.CreateBody1Rel().SetTargets([child])
    joint.CreateLocalPos0Attr(Gf.Vec3f(*xyz))
    joint.CreateLocalRot0Attr(Gf.Quatf(*quat))
    joint.CreateLocalPos1Attr(Gf.Vec3f(0.0))
    joint.CreateLocalRot1Attr(Gf.Quatf(1.0))


def drive(joint, kind, kp, kd, limit, target):
    d = U.DriveAPI.Apply(joint.GetPrim(), kind)
    d.CreateTypeAttr("force")
    d.CreateStiffnessAttr(float(kp))
    d.CreateDampingAttr(float(kd))
    d.CreateMaxForceAttr(float(limit))
    d.CreateTargetPositionAttr(float(target))
    d.CreateTargetVelocityAttr(0.0)


def arm(stage, pad, ROOT, y):
    G.Xform.Define(stage, ROOT)
    chassis(stage, ROOT, y)
    root = stage.GetPrimAtPath(ROOT + "/chassis")
    U.ArticulationRootAPI.Apply(root)
    a = P.PhysxArticulationAPI.Apply(root)
    a.CreateEnabledSelfCollisionsAttr(True)
    a.CreateSolverPositionIterationCountAttr(24)
    a.CreateSolverVelocityIterationCountAttr(4)
    a.CreateSleepThresholdAttr(0.0)
    a.CreateStabilizationThresholdAttr(0.0)
    for name, b in ARM["links"].items():
        path = ROOT + "/" + name
        x0, y0, z0 = b["xyz"]
        p = pose(
            G.Xform.Define(stage, path), (x0 + PX, y0 + y, z0 + PZ + 0.0001), b["quat"]
        )
        # The thumb roll and bend share the same recessed knuckle.
        # The convex palm envelope spans the recess in the source mesh.
        if DEX3 and name == "right_hand_thumb_1_link":
            U.FilteredPairsAPI.Apply(p).CreateFilteredPairsRel().SetTargets(
                [ROOT + "/hand"]
            )
        m = dynamic(p, b["mass"], name in FINGERS)
        m.CreateCenterOfMassAttr(Gf.Vec3f(*b["center"]))
        m.CreateDiagonalInertiaAttr(Gf.Vec3f(*b["inertia"]))
        m.CreatePrincipalAxesAttr(Gf.Quatf(*b["principal"]))
        for i, c in enumerate(b["shapes"]):
            shape = path + "/h" + str(i)
            if c["kind"] == "box":
                box(stage, shape, c["xyz"], c["size"], pad, c["quat"])
            elif c["kind"] == "sphere":
                sphere = G.Sphere.Define(stage, shape)
                sphere.CreateRadiusAttr(c["radius"])
                collision(pose(sphere, c["xyz"]))
            else:
                mesh = G.Mesh.Define(stage, shape)
                mesh.CreatePointsAttr([Gf.Vec3f(*v) for v in c["vertices"]])
                mesh.CreateFaceVertexCountsAttr([3] * len(c["faces"]))
                mesh.CreateFaceVertexIndicesAttr([v for f in c["faces"] for v in f])
                mesh.CreateSubdivisionSchemeAttr("none")
                cp = pose(mesh, c["xyz"], c["quat"])
                collision(cp)
                U.MeshCollisionAPI.Apply(cp).CreateApproximationAttr("convexHull")
        if name == "link0":
            connect(
                U.FixedJoint.Define(stage, ROOT + "/base"),
                ROOT + "/chassis",
                path,
                (PX, 0.0, MOUNT),
            )
            continue
        parent = ROOT + "/" + b["parent"]
        if "joint" not in b:
            connect(
                U.FixedJoint.Define(stage, ROOT + "/wrist"),
                parent,
                path,
                b["offset"],
                b["orientation"],
            )
            continue
        i = NAMES.index(b["joint"])
        jpath = ROOT + "/" + b["joint"]
        dex = DEX3 and i >= 7
        rotary = i < 7 or dex
        j = (U.RevoluteJoint if rotary else U.PrismaticJoint).Define(stage, jpath)
        connect(j, parent, path, b["offset"], b["orientation"])
        axis = "Y" if dex and b["axis"][1] else ("Z" if rotary else "Y")
        assert b["axis"] == ([0, 0, 1] if axis == "Z" else [0, 1, 0])
        j.CreateAxisAttr(axis)
        scale = 180 / pi if rotary else 1.0
        j.CreateLowerLimitAttr(b["limits"][0] * scale)
        j.CreateUpperLimitAttr(b["limits"][1] * scale)
        home = ARM["home"][i] * scale
        kind = "angular" if rotary else "linear"
        if dex:
            drive(
                j,
                kind,
                tool.FLEX[i - 7] / scale,
                tool.DAMP[i - 7] / scale,
                min(b["effort"], tool.caps(10)[i - 7]),
                home,
            )
        elif rotary:
            drive(j, kind, KP[i] / scale, KD[i] / scale, MAX[i], home)
        else:
            drive(j, kind, 260.0, 6.0, 10.0, home)
        api = P.PhysxJointAPI.Apply(j.GetPrim())
        api.CreateMaxJointVelocityAttr(
            (b["velocity"] * scale) if dex else SPEED[i] * scale if rotary else 0.20
        )
        if hasattr(api, "CreateArmatureAttr"):
            api.CreateArmatureAttr(0.00035 if dex else (0.10 if rotary else 0.005))
        if hasattr(P, "JointStateAPI"):
            P.JointStateAPI.Apply(j.GetPrim(), kind).CreatePositionAttr(home)


def tire(stage, name, xyz, r, length, mat):
    c = G.Cylinder.Define(stage, name)
    c.CreateAxisAttr("X")
    c.CreateRadiusAttr(r)
    c.CreateHeightAttr(length)
    p = pose(c, xyz)
    collision(p, mat)
    return p


def motor(stage, name, base, child, offset, damping, limit):
    j = U.RevoluteJoint.Define(stage, name)
    connect(j, base, child, offset)
    j.CreateAxisAttr("X")
    drive(j, "angular", 0.0, damping * pi / 180, limit, 0.0)


def chassis(stage, ROOT, y):
    path = ROOT + "/chassis"
    center = WHEEL + 0.0001
    prim = pose(G.Xform.Define(stage, path), (0.0, y, center))
    m = dynamic(prim, 185.838, True)
    m.CreateCenterOfMassAttr(Gf.Vec3f(0.0, 0.010, 0.073))
    box(stage, path + "/shell", (0.0, 0.0, 0.139), (0.793, 0.960, 0.107))
    box(stage, path + "/keel", (0.0, 0.0, 0.043), (0.422, 0.798, 0.085))
    box(stage, path + "/riser", (0.0, 0.0, 0.223), (0.585, 0.585, 0.061))
    box(
        stage,
        path + "/pedestal",
        (PX, 0, (0.2535 + MOUNT - 0.024) / 2),
        (0.208, 0.208, MOUNT - 0.024 - 0.2535),
    )
    box(stage, path + "/flange", (PX + SHOE, 0, MOUNT - 0.012), (0.302, 0.270, 0.024))
    rubber = material(stage, "Tread", 1.05)
    for i, n in enumerate(HUBS):
        cx = HALF * (1 if i % 2 else -1)
        cy = AXLE * (1 if i < 2 else -1)
        leaf = ROOT + "/wheel" + str(i)
        w = pose(G.Xform.Define(stage, leaf), (cx, y + cy, center))
        z = dynamic(w, 2.3, True)
        z.CreateDiagonalInertiaAttr(Gf.Vec3f(0.0066424, 0.0033212, 0.0033212))
        tire(stage, leaf + "/rubber", (0.0, 0.0, 0.0), WHEEL, 0.079, rubber)
        motor(stage, ROOT + "/" + n, path, leaf, (cx, cy, 0.0), 14.0, 11.5)
