"""One metre-scale USD environment for PhysX, the observation and review views."""

import numpy as np
from pxr import Gf, UsdGeom, UsdShade
from pxr import UsdPhysics as Physics
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

from env.assets import PANDA, verify
from env.gates import GATES, build_gates
from env.geometry import BUTTONS, DT, layout
from env.motion import HOME, frames
from env.ore import add_ore, contact_points
from env.panel import build_panel, update_panel
from env.switches import build_switch
from env.workshop import build_workshop

ARM = "/World/UR5e"
ORES = [f"/World/Rock{i}" for i in range(6)]
KEYS = {key: "/World/" + key for key in BUTTONS}
LINKS = [ARM + "/" + n for n, _, _ in frames(HOME)]
BODIES = LINKS + ORES + list(KEYS.values()) + list(GATES.values())
# Camera on the workcell, available at every action. No overlays or crop.
VIEWS = {
    "sensor": ((1.24, -0.45, 0.84), (0.445, 0.024, 0.024), 26),
    "whole": ((1.17, -1.66, 1.19), (0.35, 0.10, 0.209), 31),
    "detail": ((0.69, -0.74, 0.45), (0.44, -0.17, 0.024), 28),
    "work": ((1.06, -0.48, 0.48), (0.42, -0.075, 0.14), 24),
    "output": ((0.82, -0.39, 0.58), (0.51, 0.13, 0.01), 35),
}


def pose(prim, p, quat):
    x = UsdGeom.Xformable(prim)
    if str(prim.GetAttribute("xformOp:orient").GetTypeName()) == "quatd":
        prim.GetAttribute("xformOp:translate").Set(Gf.Vec3d(*map(float, p)))
        prim.GetAttribute("xformOp:orient").Set(Gf.Quatd(*map(float, quat)))
        return
    if not prim.GetAttribute("xformOp:translate"):
        x.AddTranslateOp(UsdGeom.XformOp.PrecisionFloat)
        x.AddOrientOp(UsdGeom.XformOp.PrecisionFloat)
    prim.GetAttribute("xformOp:translate").Set(Gf.Vec3f(*map(float, p)))
    prim.GetAttribute("xformOp:orient").Set(Gf.Quatf(*map(float, quat)))


def rigid(stage, path, p, mass):
    prim = UsdGeom.Xform.Define(stage, path).GetPrim()
    pose(prim, p, (1, 0, 0, 0))
    Physics.RigidBodyAPI.Apply(prim)
    Physics.MassAPI.Apply(prim).CreateMassAttr(mass)
    return prim


def surface(stage, name, mu):
    material = UsdShade.Material.Define(stage, "/World/" + name)
    api = Physics.MaterialAPI.Apply(material.GetPrim())
    api.CreateStaticFrictionAttr(mu)
    api.CreateDynamicFrictionAttr(mu * 0.9)
    api.CreateRestitutionAttr(0.0)
    return material


def bind(prim, material):
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(
        material, UsdShade.Tokens.strongerThanDescendants, "physics"
    )


def collide(shape, material):
    prim = shape.GetPrim()
    Physics.CollisionAPI.Apply(prim)
    bind(prim, material)
    shape.CreateVisibilityAttr("invisible")
    return prim


def robot(stage):
    from env.assets import UR
    from env.motion import MOUNT

    arm = UsdGeom.Xform.Define(stage, ARM).GetPrim()
    arm.GetReferences().AddReference(str(UR))
    # Exclude the unpopulated optional tool joint before PhysX reads the arm.
    stage.GetPrimAtPath(ARM + "/joints/robot_gripper_joint").SetActive(False)
    # Compose only the hand, finger joints and finger links of the Franka tree.
    tool = ARM + "/tool"
    gripper = UsdGeom.Xform.Define(stage, tool).GetPrim()
    gripper.GetReferences().AddReference(str(PANDA))
    gripper.RemoveAPI(Physics.ArticulationRootAPI)
    for name in ["rootJoint", *(f"panda_link{i}" for i in range(8))]:
        stage.GetPrimAtPath(tool + "/" + name).SetActive(False)
    rubber = surface(stage, "RubberContact", 1.65)
    for link, p, r in frames(HOME):
        body = stage.GetPrimAtPath(ARM + "/" + link)
        pose(body, p, np.roll(Rotation.from_matrix(r).as_quat(), 1))
        if "finger" in link:
            collision = body.GetChild("collisions")
            collision.SetInstanceable(False)
            bind(collision.GetChild("collisions"), rubber)
    wrist = ARM + "/wrist_3_link"
    plate = UsdGeom.Cylinder.Define(stage, wrist + "/adapter")
    plate.CreateRadiusAttr(0.035)
    plate.CreateHeightAttr(MOUNT)
    plate.CreateAxisAttr("Z")
    plate.AddTranslateOp().Set((0, 0, MOUNT / 2))
    plate.CreateDisplayColorAttr([(0.21, 0.22, 0.23)])
    Physics.CollisionAPI.Apply(plate.GetPrim())
    mount = Physics.FixedJoint.Define(stage, ARM + "/joints/hand_mount")
    mount.CreateBody0Rel().SetTargets([wrist])
    mount.CreateBody1Rel().SetTargets([tool + "/panda_hand"])
    mount.CreateLocalPos0Attr((0, 0, MOUNT))
    drives = []
    joints = ["shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3"]
    for i, (name, target) in enumerate(zip(joints, np.degrees(HOME))):
        joint = stage.GetPrimAtPath(ARM + "/joints/" + name + "_joint")
        joint.GetAttribute("state:angular:physics:position").Set(float(target))
        drive = Physics.DriveAPI.Get(joint, "angular")
        # Preserve the authored force and speed limits, use damped position drives.
        drive.CreateStiffnessAttr([125, 125, 95, 32, 32, 25][i])
        drive.CreateDampingAttr([5.0, 5.0, 3.0, 0.8, 0.8, 0.4][i])
        drives.append(drive.CreateTargetPositionAttr(float(target)))
    for i in (1, 2):
        joint = stage.GetPrimAtPath(tool + f"/panda_hand/panda_finger_joint{i}")
        drive = Physics.DriveAPI.Get(joint, "linear")
        drive.CreateTypeAttr("force")
        drive.CreateStiffnessAttr(9000)
        drive.CreateDampingAttr(80)
        drive.CreateMaxForceAttr(32)
        drives.append(drive.CreateTargetPositionAttr(0.04))
    return drives


def build(stage, seed, game):
    verify()
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage, "/World").GetPrim())
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    scene = Physics.Scene.Define(stage, "/World/Physics")
    scene.CreateGravityDirectionAttr((0, 0, -1))
    scene.CreateGravityMagnitudeAttr(9.81)
    build_workshop(stage)
    build_panel(stage)
    update_panel(stage, game)
    mat = surface(stage, "SteelContact", 0.65)
    build_gates(stage, mat)
    rock = surface(stage, "HematiteContact", 1.05)

    def box(name, center, size):
        shape = UsdGeom.Cube.Define(stage, "/World/Static/" + name)
        shape.CreateSizeAttr(1.0)
        shape.AddTranslateOp().Set(center)
        shape.AddScaleOp().Set(size)
        collide(shape, mat)

    # The four slabs leave a through hole. A sealed bin catches the feedstock.
    for i, (x1, x2, y1, y2) in enumerate(
        [
            (-0.1, 0.415, -0.46, 0.46),
            (0.545, 0.82, -0.46, 0.46),
            (0.415, 0.545, -0.46, 0.075),
            (0.415, 0.545, 0.205, 0.46),
        ]
    ):
        box(
            "Bench" + str(i),
            ((x1 + x2) / 2, (y1 + y2) / 2, -0.025),
            (x2 - x1, y2 - y1, 0.05),
        )
    for i, s in enumerate((-1, 1)):
        box(f"WallX{i}", (0.48 + s * 0.072, 0.14, -0.2062), (0.014, 0.158, 0.4276))
        box(f"WallY{i}", (0.48, 0.14 + s * 0.072, -0.2062), (0.13, 0.014, 0.4276))
    box("Bin", (0.48, 0.14, -0.425), (0.158, 0.158, 0.01))
    box("Console", (0.445, 0.28, 0.012), (0.272, 0.11, 0.024))
    for name, x, y in [("In", 0.226, 0.160), ("Out", 0.681, 0.158)]:
        box(name, (x, y, 0.0105), (0.166, 0.222, 0.021))
    for i, (name, (x, y)) in enumerate(BUTTONS.items()):
        path = KEYS[name]
        rigid(stage, path, (x, y, 0.046), 0.045)
        build_switch(stage, path, x, y, "Blue" if i else "Amber")
        cyl = UsdGeom.Cylinder.Define(stage, path + "/Contact")
        cyl.CreateRadiusAttr(0.033)
        cyl.CreateHeightAttr(0.018)
        cyl.CreateAxisAttr("Z")
        collide(cyl, mat)
        joint = Physics.PrismaticJoint.Define(stage, path + "/Spring")
        joint.CreateBody1Rel().SetTargets([path])
        joint.CreateLocalPos0Attr((x, y, 0.046))
        joint.CreateAxisAttr("Z")
        joint.CreateLowerLimitAttr(-0.012)
        joint.CreateUpperLimitAttr(0.0)
        drive = Physics.DriveAPI.Apply(joint.GetPrim(), "linear")
        drive.CreateTypeAttr("force")
        drive.CreateStiffnessAttr(520.0)
        drive.CreateDampingAttr(8.0)
        drive.CreateTargetPositionAttr(0.0)
    for i, (path, xy) in enumerate(zip(ORES, layout(seed))):
        rigid(stage, path, (*xy, 0.0255), 0.094)
        add_ore(stage, path, i)
        points = contact_points(i)
        hull = ConvexHull(points)
        faces = hull.simplices.copy()
        a, b, c = points[faces].transpose(1, 0, 2)
        flip = (np.cross(b - a, c - a) * hull.equations[:, :3]).sum(axis=1) < 0
        faces[flip] = faces[flip, ::-1]
        used, indices = np.unique(faces.ravel(), return_inverse=True)
        shape = UsdGeom.Mesh.Define(stage, path + "/Contact")
        shape.CreatePointsAttr(points[used].astype(np.float32))
        shape.CreateSubdivisionSchemeAttr("none")
        shape.CreateFaceVertexCountsAttr([3] * len(faces))
        shape.CreateFaceVertexIndicesAttr(indices.astype(np.int32))
        Physics.MeshCollisionAPI.Apply(collide(shape, rock)).CreateApproximationAttr(
            "convexHull"
        )
    for name, (p, look, focal) in VIEWS.items():
        camera = UsdGeom.Camera.Define(stage, "/World/" + name)
        camera.AddTransformOp().Set(
            Gf.Matrix4d(1).SetLookAt(p, look, (0, 0, 1)).GetInverse()
        )
        camera.CreateClippingRangeAttr((0.01, 100))
        camera.CreateFocalLengthAttr(focal)
        camera.CreateHorizontalApertureAttr(36.0)
        camera.CreateVerticalApertureAttr(20.25)
    drives = robot(stage)
    wrist = UsdGeom.Camera.Define(stage, ARM + "/tool/panda_hand/wrist")
    wrist.AddTransformOp().Set(
        Gf.Matrix4d(1)
        .SetLookAt((0.063, 0, 0.034), (0, 0, 0.14), (0, 1, 0))
        .GetInverse()
    )
    wrist.CreateClippingRangeAttr((0.003, 10))
    wrist.CreateFocalLengthAttr(13.0)
    wrist.CreateHorizontalApertureAttr(36.0)
    wrist.CreateVerticalApertureAttr(20.25)
    return drives


def tune(stage):
    from pxr import PhysxSchema as X
    from pxr import Usd

    physics = X.PhysxSceneAPI.Apply(stage.GetPrimAtPath("/World/Physics"))
    physics.CreateTimeStepsPerSecondAttr(int(1 / DT))
    physics.CreateEnableGPUDynamicsAttr(False)
    physics.CreateBroadphaseTypeAttr("MBP")
    physics.CreateSolverTypeAttr("TGS")
    art = X.PhysxArticulationAPI.Apply(stage.GetPrimAtPath(ARM + "/root_joint"))
    art.CreateEnabledSelfCollisionsAttr(True)
    art.CreateSolverPositionIterationCountAttr(32)
    art.CreateSolverVelocityIterationCountAttr(4)
    for path in ORES:
        hull = X.PhysxConvexHullCollisionAPI.Apply(
            stage.GetPrimAtPath(path + "/Contact")
        )
        hull.CreateHullVertexLimitAttr(128)
    for path in LINKS[-2:] + ORES + list(KEYS.values()) + list(GATES.values()):
        X.PhysxContactReportAPI.Apply(stage.GetPrimAtPath(path)).CreateThresholdAttr(
            0.0
        )
    for path in LINKS:
        body = stage.GetPrimAtPath(path)
        X.PhysxRigidBodyAPI.Apply(body).CreateDisableGravityAttr(True)
    for prim in Usd.PrimRange.Stage(stage):
        if prim.HasAPI(Physics.CollisionAPI):
            api = X.PhysxCollisionAPI.Apply(prim)
            api.CreateContactOffsetAttr(0.001)
            api.CreateRestOffsetAttr(0.0)
