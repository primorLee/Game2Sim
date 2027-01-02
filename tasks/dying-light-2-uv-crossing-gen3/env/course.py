"""Spring-loaded tread plates, swing gates and load-bearing deck."""

from pxr import Gf
from pxr import PhysxSchema as P
from pxr import UsdGeom as G
from pxr import UsdPhysics as U

from .body import box, collision, create, locate
from .rules import MARKERS

PZ = 0.004
HINGE = -1.07
LENGTH = 2.14
BASE = 0.975
FACE_SHIFT = 0.12
FACE_OFFSET = 0.060
FACE_WIDTH = 0.55
FACE_HEIGHT = 0.165
FACE_DEPTH = 0.028
STROKE = 0.026
SPRING = 1850.0
DAMPER = 22.0
# The reference is a 6061 rectangular tube, in SI units. The hinge
# is a torsion spring with viscous damping. USD angular drives use degrees.
DENSITY = 2700.0
STIFF = 0.003
DRAG = 0.005


def mass(wall):
    return DENSITY * LENGTH * (0.036 * 0.16 - (0.036 - 2 * wall) * (0.16 - 2 * wall))


def make(start, dt=0.002):
    stage = create(dt)
    box(stage, "deck", (6.0, 0.0, -0.08), (17.0, 4.4, 0.16))
    for sign, label in [(-1, "south"), (1, "north")]:
        box(stage, label, (6.0, sign * 2.20, 0.54), (17.0, 0.09, 1.08))
    for name in MARKERS:
        pad = name.startswith("pad")
        path = "/World/" + name
        x = start[name]
        xyz = (x, 0.0, PZ) if pad else (x, HINGE, BASE)
        p = locate(G.Xform.Define(stage, path), xyz)
        U.RigidBodyAPI.Apply(p)
        P.PhysxRigidBodyAPI.Apply(p).CreateSleepThresholdAttr(0.0)
        P.PhysxContactReportAPI.Apply(p).CreateThresholdAttr(0.0)
        U.MassAPI.Apply(p).CreateMassAttr(1.0 if pad else mass(start["wall_m"]))
        solid = G.Cube.Define(stage, path + "/panel")
        solid.CreateSizeAttr(1.0)
        locate(solid, (0.0, 0.0, 0.0) if pad else (0.0, LENGTH * 0.5, 0.0))
        solid.AddScaleOp().Set(Gf.Vec3f(*((0.84, 0.83, 0.002) if pad else (0.036, LENGTH, 0.16))))
        collision(solid.GetPrim())
        j = (U.PrismaticJoint if pad else U.RevoluteJoint).Define(
            stage, "/World/" + name + "Joint"
        )
        j.CreateBody1Rel().SetTargets([path])
        j.CreateAxisAttr("Z")
        j.CreateLocalPos0Attr(Gf.Vec3f(*xyz))
        j.CreateLocalPos1Attr(Gf.Vec3f(0.0))
        j.CreateLowerLimitAttr(-0.0028 if pad else -112.0)
        j.CreateUpperLimitAttr(0.0)
        d = U.DriveAPI.Apply(j.GetPrim(), "linear" if pad else "angular")
        d.CreateTypeAttr("force")
        d.CreateStiffnessAttr(48000.0 if pad else STIFF)
        d.CreateDampingAttr(210.0 if pad else DRAG)
        d.CreateTargetPositionAttr(0.0)
        d.CreateTargetVelocityAttr(0.0)
        if not pad:
            # Analytic parallel-axis term is handled by the revolute joint.
            # The hollow tube and the solid collision shape share a centre.
            t = start["wall_m"]
            w, h = 0.036, 0.16
            a, c = w - 2 * t, h - 2 * t
            m1 = DENSITY * w * h * LENGTH
            m2 = DENSITY * a * c * LENGTH
            I = Gf.Vec3f(
                (m1 * (LENGTH**2 + h * h) - m2 * (LENGTH**2 + c * c)) / 12.0,
                (m1 * (w * w + h * h) - m2 * (a * a + c * c)) / 12.0,
                (m1 * (LENGTH**2 + w * w) - m2 * (LENGTH**2 + a * a)) / 12.0,
            )
            U.MassAPI(p).CreateCenterOfMassAttr(Gf.Vec3f(0.0, LENGTH * 0.5, 0.0))
            U.MassAPI(p).CreateDiagonalInertiaAttr(I)
            U.MassAPI(p).CreatePrincipalAxesAttr(Gf.Quatf(1.0))
            make_face(stage, "face" + name[-1], name, xyz)
    return stage


def make_face(stage, key, name, xyz):
    """A lightweight guard panel slides into a rubber backing on the boom."""
    x, _, z = xyz
    body = "/World/" + key
    face = locate(G.Xform.Define(stage, body), (x - FACE_OFFSET, FACE_SHIFT, z))
    U.RigidBodyAPI.Apply(face)
    phys = P.PhysxRigidBodyAPI.Apply(face)
    phys.CreateSleepThresholdAttr(0.0)
    phys.CreateSolverPositionIterationCountAttr(12)
    phys.CreateSolverVelocityIterationCountAttr(4)
    P.PhysxContactReportAPI.Apply(face).CreateThresholdAttr(0.0)
    U.MassAPI.Apply(face).CreateMassAttr(0.120)
    solid = G.Cube.Define(stage, body + "/pad")
    solid.CreateSizeAttr(1.0)
    solid.AddScaleOp().Set(Gf.Vec3f(FACE_DEPTH, FACE_WIDTH, FACE_HEIGHT))
    collision(solid.GetPrim())
    j = U.PrismaticJoint.Define(stage, body + "Joint")
    j.CreateBody0Rel().SetTargets(["/World/" + name])
    j.CreateBody1Rel().SetTargets([body])
    j.CreateAxisAttr("X")
    j.CreateLocalPos0Attr(Gf.Vec3f(-FACE_OFFSET, FACE_SHIFT - HINGE, 0.0))
    j.CreateLocalPos1Attr(Gf.Vec3f(0.0))
    j.CreateLowerLimitAttr(0.0)
    j.CreateUpperLimitAttr(STROKE)
    d = U.DriveAPI.Apply(j.GetPrim(), "linear")
    d.CreateTypeAttr("force")
    d.CreateStiffnessAttr(SPRING)
    d.CreateDampingAttr(DAMPER)
    d.CreateTargetPositionAttr(0.0)
    d.CreateTargetVelocityAttr(0.0)
