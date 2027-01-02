"""A load on two tension-only links. No physical connection between hand and handle."""

from .layout import (
    X,
    Y,
    ROWS,
    START,
    PICK,
    GATE,
    SLOTS,
    EYE,
    PAD,
    GEM,
    bays,
    fixed,
    tray,
    signed_length,
)
from .robot import (
    G,
    Gf,
    U,
    Usd,
    P,
    box,
    material,
    dynamic,
    collision,
    pose,
    arm,
    tire,
    connect,
    drive,
)


def make(s, dt, ids=(0, 1), grip_mu=1.10):
    stage = Usd.Stage.CreateInMemory()
    stage.SetDefaultPrim(G.Xform.Define(stage, "/World").GetPrim())
    G.SetStageUpAxis(stage, "Z")
    G.SetStageMetersPerUnit(stage, 1.0)
    U.SetStageKilogramsPerUnit(stage, 1.0)
    scene = U.Scene.Define(stage, "/World/Physics")
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
    scene.CreateGravityMagnitudeAttr(9.81)
    cfg = P.PhysxSceneAPI.Apply(scene.GetPrim())
    cfg.CreateEnableGPUDynamicsAttr(False)
    cfg.CreateBroadphaseTypeAttr("MBP")
    cfg.CreateSolverTypeAttr("TGS")
    cfg.CreateTimeStepsPerSecondAttr(round(1 / dt))
    cfg.CreateEnableEnhancedDeterminismAttr(True)
    cfg.CreateBounceThresholdAttr(0.1)
    cfg.CreateFrictionOffsetThresholdAttr(0.001)
    cfg.CreateFrictionCorrelationDistanceAttr(0.001)
    pad = material(stage, "Finger", grip_mu)
    mat = material(stage, "Rubber", 0.94)
    road = material(stage, "Rock", 0.92)
    glass = material(stage, "Gem", 0.4)
    steel = material(stage, "Slide", 0.05)
    for key, p, d in fixed(s):
        box(
            stage,
            "/World/" + key,
            p,
            d,
            road if key == "road" else steel if key.startswith("bin") else mat,
        )
    for i in ids:
        arm(stage, pad, "/World/Rig" + str(i), ROWS[i])
    G.Xform.Define(stage, "/World/Items")

    def loose(tag, p, m):
        name = "/World/Items/" + tag
        b = pose(G.Xform.Define(stage, name), p)
        return name, dynamic(b, float(m), True)

    path, m = loose("cart", (X, 0.0, START + 0.00015), s["mass_g"] * 0.001)
    for key, p, d in tray():
        box(stage, path + "/" + key, p, d, mat)
    from math import sin, cos

    for side in (-1, 1):
        # Low vee insert prevents the first three loose balls from all rolling to one gunwale.
        a = -0.135 * side
        box(
            stage,
            path + "/liner" + str(int(side > 0)),
            (0.0355 * side, 0.0, 0.0152),
            (0.074, 0.81, 0.012),
            mat,
            (cos(a), 0.0, sin(a), 0.0),
        )
    for i, y in enumerate(ROWS):
        tire(stage, path + "/locked" + str(i), (0.0, y, 0.0), 0.060, 0.159, mat)
        handle, h = loose("grip" + str(i), (X, y, PICK + 0.00015), 0.068)
        box(stage, handle + "/facing", (0.0, 0.0, 0.0), (0.074, 0.042, 0.064), mat)
        j = U.DistanceJoint.Define(stage, "/World/rope" + str(i))
        j.CreateBody0Rel().SetTargets([handle])
        j.CreateBody1Rel().SetTargets([path])
        j.CreateLocalPos0Attr(Gf.Vec3f(0.0, 0.0, -PAD))
        j.CreateLocalPos1Attr(Gf.Vec3f(0.0, y, EYE))
        j.CreateCollisionEnabledAttr(True)
        j.CreateMaxDistanceAttr(float(signed_length(s["lines"][i])))
    for i, (y, z) in enumerate(bays(s)):
        y += SLOTS[i]
        gate = "/World/Gate" + str(i)
        p = (X, y, GATE - 0.006)
        plate = pose(G.Xform.Define(stage, gate), p)
        dynamic(plate, 0.185, True)
        box(stage, gate + "/lid", (0.0, 0.0, 0.0), (0.08, 0.23, 0.012), steel)
        joint = U.PrismaticJoint.Define(stage, "/World/slider" + str(i))
        root = "/World/Motor" + str(i)
        fixed_base = pose(G.Xform.Define(stage, root), p)
        dynamic(fixed_base, 0.40)
        box(stage, root + "/case", (-0.198, 0.0, -0.003), (0.068, 0.214, 0.044), steel)
        base = U.FixedJoint.Define(stage, "/World/bolts" + str(i))
        connect(base, None, root, p)
        U.ArticulationRootAPI.Apply(base.GetPrim())
        connect(joint, root, gate, (0.0, 0.0, 0.0))
        joint.CreateAxisAttr("X")
        joint.CreateLowerLimitAttr(0.0)
        joint.CreateUpperLimitAttr(0.103)
        drive(joint, "linear", 550.0, 20.0, 16.0, 0.0)
        P.PhysxJointAPI.Apply(joint.GetPrim()).CreateMaxJointVelocityAttr(0.58)
        P.JointStateAPI.Apply(joint.GetPrim(), "linear").CreatePositionAttr(0.0)
        for k in range(3):
            name, mg = loose(
                "gem" + str(i * 3 + k),
                (X, y + 0.07 * (k - 1), GATE + GEM + 0.0001),
                0.014,
            )
            sphere = G.Sphere.Define(stage, name + "/ball")
            sphere.CreateRadiusAttr(GEM)
            collision(sphere.GetPrim(), glass)
    return stage
