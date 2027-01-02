"""The same cold room and fixtures as the fixed-base version."""

from pxr import Gf, PhysxSchema as P, Usd, UsdGeom as G, UsdPhysics as U
from .rules import PRESS, TOP, TRAVEL, FOOD, HEIGHT, SLOTS
from .platform import material, arm, box, pose, dynamic, collision, connect, drive


def make(start, friction=1.1, dt=0.002):
    stage = Usd.Stage.CreateInMemory()
    stage.SetDefaultPrim(G.Xform.Define(stage, "/World").GetPrim())
    G.SetStageUpAxis(stage, "Z")
    G.SetStageMetersPerUnit(stage, 1.0)
    U.SetStageKilogramsPerUnit(stage, 1.0)
    scene = U.Scene.Define(stage, "/World/Physics")
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0.0, 0.0, -1.0))
    scene.CreateGravityMagnitudeAttr(9.81)
    x = P.PhysxSceneAPI.Apply(scene.GetPrim())
    x.CreateEnableGPUDynamicsAttr(False)
    x.CreateBroadphaseTypeAttr("MBP")
    x.CreateSolverTypeAttr("TGS")
    x.CreateTimeStepsPerSecondAttr(round(1 / dt))
    x.CreateEnableEnhancedDeterminismAttr(True)
    x.CreateBounceThresholdAttr(0.1)
    x.CreateFrictionOffsetThresholdAttr(0.001)
    x.CreateFrictionCorrelationDistanceAttr(0.001)
    pad = material(stage, "Pad", friction)
    portion = material(stage, "Metal", 1.0)
    support = material(stage, "Board", 0.64)
    arm(stage, pad)
    box(stage, "/World/table", (0.565, 0.0, -0.025), (0.870, 1.36, 0.05), support)
    box(stage, "/World/floor", (0.4, -0.45, -0.825), (3.0, 3.6, 0.1), support)
    for x in (0.356, 0.944):
        for y in (-0.592, 0.592):
            box(
                stage,
                "/World/leg" + str(int(x * 1000)) + ("n" if y < 0 else "p"),
                (x, y, -0.4125),
                (0.082, 0.082, 0.725),
                support,
            )
    box(stage, "/World/rack", (0.451, -0.238, 0.005), (0.392, 0.126, 0.010), support)
    for label, cx, cy, sy in [("salt", 0.368, 0.0325, 0.23), ("ice", 0.502, 0.032, 0.345)]:
        box(stage, "/World/" + label, (cx, cy, HEIGHT / 2), (0.114, sy, HEIGHT), support)
        for sign, tag in ((-1, "L"), (1, "R")):
            box(
                stage,
                "/World/" + label + tag,
                (cx + sign * 0.054, cy, HEIGHT + 0.004),
                (0.006, sy, 0.008),
                support,
            )
            box(
                stage,
                "/World/" + label + tag + "End",
                (cx, cy + sign * (sy / 2 - 0.002), HEIGHT + 0.004),
                (0.105, 0.004, 0.008),
                support,
            )
    for i, (x, y) in enumerate(SLOTS):
        if i not in (1, 4):
            box(
                stage,
                "/World/ridge" + str(i),
                (x, y + 0.0575, HEIGHT + 0.002),
                (0.106, 0.004, 0.004),
                support,
            )
    for name in FOOD:
        path = "/World/Food/" + name
        p = pose(G.Xform.Define(stage, path), start["positions"][name], (1.0, 0.0, 0.0, 0.0))
        dynamic(p, 0.045, True)
        box(stage, path + "/case", (0.0, 0.0, 0.0), (0.042, 0.038, 0.048), portion)
    x, y = PRESS
    base = G.Cylinder.Define(stage, "/World/buttonBase")
    base.CreateRadiusAttr(0.043)
    base.CreateHeightAttr(0.034)
    collision(pose(base, (x, y, 0.017)), support)
    head = G.Xform.Define(stage, "/World/button")
    dynamic(pose(head, (x, y, TOP - 0.006)), 0.020, True)
    cap = G.Cylinder.Define(stage, "/World/button/cap")
    cap.CreateRadiusAttr(0.026)
    cap.CreateHeightAttr(0.012)
    collision(cap.GetPrim(), support)
    guide = U.PrismaticJoint.Define(stage, "/World/plunger")
    connect(guide, None, "/World/button", (x, y, TOP - 0.006))
    guide.CreateAxisAttr("Z")
    guide.CreateLowerLimitAttr(-TRAVEL)
    guide.CreateUpperLimitAttr(0.0)
    drive(guide, "linear", 400, 2, 100, 0.0)
    # Sliding Salt Box lid with a welded handle. The prismatic rail
    # constrains five DOFs. Its damper can dissipate energy but never
    # commands a position. All motion must come from external contact.
    path = "/World/lid"
    origin = (0.368, 0.0325, 0.100)
    metal = material(stage, "Handle", 0.92)
    lid = pose(G.Xform.Define(stage, path), origin)
    dynamic(lid, 0.19, True)
    box(stage, path + "/cover", (0.0, 0.0, 0.0), (0.114, 0.230, 0.010), metal)
    box(stage, path + "/pull", (0.0, -0.0775, 0.026), (0.044, 0.032, 0.042), metal)
    rail = U.PrismaticJoint.Define(stage, "/World/slide")
    connect(rail, None, path, origin)
    rail.CreateAxisAttr("Y")
    rail.CreateLowerLimitAttr(0.0)
    rail.CreateUpperLimitAttr(0.275)
    drive(rail, "linear", 0.0, 9.0, 35.0, 0.0)
    return stage
