"""Fixtures share dimensions and loads on each embodiment. SI units."""

from math import pi, sin, cos

from pxr import Gf, UsdShade
from pxr import PhysxSchema as P
from pxr import UsdGeom as G
from pxr import UsdPhysics as U

from .body import box, collision, create, locate

PIVOT = 0.62
TRAYS = (0.990, 1.080, 1.170)
RADIUS = 0.019
LINKS = ("near", "far", "pail", "tray0", "tray1", "tray2")
BALLS = tuple(f"ball{i:02d}" for i in range(36))


def moving(s, key, xyz, mass, report=True):
    p = locate(G.Xform.Define(s, "/World/" + key), xyz)
    U.RigidBodyAPI.Apply(p)
    rb = P.PhysxRigidBodyAPI.Apply(p)
    rb.CreateSleepThresholdAttr(0.0)
    if report:
        P.PhysxContactReportAPI.Apply(p).CreateThresholdAttr(0.0)
    U.MassAPI.Apply(p).CreateMassAttr(mass)


def guide(s, key, kind, xyz, axis, travel, spring, damp):
    j = (U.PrismaticJoint if kind == "linear" else U.RevoluteJoint).Define(s, "/World/joint" + key)
    j.CreateBody1Rel().SetTargets(["/World/" + key])
    j.CreateAxisAttr(axis)
    j.CreateLocalPos0Attr(Gf.Vec3f(*xyz))
    j.CreateLocalPos1Attr(Gf.Vec3f(0))
    j.CreateLowerLimitAttr(0.0)
    j.CreateUpperLimitAttr(travel)
    d = U.DriveAPI.Apply(j.GetPrim(), kind)
    scale = pi / 180 if kind == "angular" else 1.0
    d.CreateTypeAttr("force")
    d.CreateStiffnessAttr(spring * scale)
    d.CreateDampingAttr(damp * scale)
    d.CreateTargetPositionAttr(0.0)


def make(scene, dt=0.002):
    x, y = scene["x"], scene["bay"]
    s = create(dt)
    box(s, "deck", (0.24, y, -0.045), (4.3, 5.3, 0.09))
    for i, z in enumerate((0.0, scene["far"])):
        key = LINKS[i]
        xyz = (x, z, 0.853)
        moving(s, key, xyz, 0.76)
        box(s, key + "/face", (0, 0, 0), (0.047, 0.625, 0.227))
        guide(s, key, "linear", xyz, "X", 0.126, scene["springs"][i], 8.0)
        box(s, key + "wall", (x + 0.187, z, 0.56), (0.064, 0.84, 1.12))
    pivot = (x, y, PIVOT)
    moving(s, "pail", pivot, 0.44)
    box(s, "pail/floor", (0, 0, -0.097), (0.238, 0.23, 0.012))
    for j, a in enumerate((-1, 1)):
        box(s, "pail/rail" + str(j), (0.016, a * 0.111, -0.032), (0.268, 0.013, 0.136))
        if a < 0:
            box(s, "pail/wall0", (-0.114, 0, -0.033), (0.012, 0.228, 0.134))
        else:
            # A flared lip lets the load roll out before the rocker hits its stop.
            lip = G.Cube.Define(s, "/World/pail/spout")
            lip.CreateSizeAttr(1.0)
            p = locate(lip, (0.114, 0, -0.032), (cos(0.229), 0.0, sin(0.229), 0.0))
            lip.AddScaleOp().Set(Gf.Vec3f(0.012, 0.228, 0.149))
            collision(p)
        box(s, "pail/ear" + str(j), (-0.136, a * 0.126, 0.087), (0.024, 0.016, 0.217))
        box(s, "pail/bar" + str(j), (-0.16, a * 0.207, 0.19), (0.060, 0.215, 0.101))
        grip = G.Cylinder.Define(s, "/World/pail/peg" + str(j))
        grip.CreateAxisAttr("Y")
        grip.CreateRadiusAttr(0.026)
        grip.CreateHeightAttr(0.156)
        collision(locate(grip, (-0.16, a * 0.386, 0.19)))
    guide(s, "pail", "angular", pivot, "Y", 103.0, scene["torque"], 0.183)

    # Each drawer frees one load. Channels keep the spheres on their
    # own columns until clear of the last drawer. No payload is respawned.
    for j, h in enumerate(TRAYS):
        key = LINKS[3 + j]
        xyz = x, y, h
        moving(s, key, xyz, 0.145)
        box(s, key + "/plate", (0, 0, 0), (0.156, 0.156, 0.008))
        guide(s, key, "linear", xyz, "X", 0.166, 0.0, 4.0)
    for layer, h in enumerate((0.900,) + TRAYS):
        for i in range(4):
            loc = 0.046 * (i - 1.5)
            box(s, f"col{layer}_{i}", (x + loc, y, h + 0.045), (0.003, 0.141, 0.074))
            box(s, f"row{layer}_{i}", (x, y + loc, h + 0.045), (0.141, 0.003, 0.074))
    m = UsdShade.Material.Define(s, "/World/polymer")
    mat = U.MaterialAPI.Apply(m.GetPrim())
    mat.CreateStaticFrictionAttr(0.20)
    mat.CreateDynamicFrictionAttr(0.16)
    mat.CreateRestitutionAttr(0.015)
    for j, h in enumerate((PIVOT - 0.095,) + TRAYS):
        for q in range(9):
            name = BALLS[j * 9 + q]
            moving(
                s,
                name,
                (x + 0.046 * (q // 3 - 1), y + 0.046 * (q % 3 - 1), h + 0.024),
                0.012,
                False,
            )
            solid = G.Sphere.Define(s, "/World/" + name + "/drop")
            solid.CreateRadiusAttr(RADIUS)
            collision(solid.GetPrim(), m)
    # Isolated negative control. The actual collector is moved before reset.
    if scene["profile"] == "miss_bin":
        y += 0.69
    box(s, "catchbin", (x + 0.145, y, 0.257), (0.616, 0.48, 0.02))
    for j, a in enumerate((-0.234, 0.234)):
        box(s, "edge" + str(j), (x + 0.145, y + a, 0.327), (0.616, 0.023, 0.145))
    for j, a in enumerate((-0.152, 0.442)):
        box(s, "stop" + str(j), (x + a, y, 0.332), (0.023, 0.48, 0.151))
    return s
