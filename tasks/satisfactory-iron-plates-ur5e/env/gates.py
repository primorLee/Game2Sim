"""Two passive workbench interlocks. Distances are in metres.

The feed latch slides toward the base under a two-finger pull. The isolator
slides away under a push. Neither joint has a restoring force or a motor.
"""

GATES = {"feed": "/World/FeedLatch", "power": "/World/PowerSlide"}
THRESHOLD = 0.040
_STROKE = 0.056
_X = {"feed": 0.380, "power": 0.470}
_DIRECTION = {"feed": -1, "power": 1}
_Y = -0.350
_Z = 0.039


def travel(name, position):
    """Signed displacement in the direction that enables this interlock."""
    return _DIRECTION[name] * (position[0] - _X[name])


def act(robot, name):
    """Move the hand only. Contact and measured displacement decide success."""
    x = _X[name]
    pull = name == "feed"
    start = x if pull else x - 0.040
    end = x - 0.052 if pull else x + 0.031
    robot.action = "approach " + name
    robot.move((start, _Y, 0.15), 1.32)
    robot.grip(0.080 if pull else 0.008)
    robot.move((start, _Y, 0.041), 0.83)
    if pull:
        robot.action = "grip feed"
        robot.grip(0.036)
    robot.action = "pull feed" if pull else "push power"
    robot.move((end, _Y, 0.041), 0.96)
    robot.action = "withdraw " + name
    if pull:
        robot.grip(0.080)
    else:
        robot.move((end - 0.023, _Y, 0.041), 0.36)
    robot.move((end if pull else end - 0.023, _Y, 0.15), 0.81)
    if not pull:
        robot.grip(0.080)


def build_gates(stage, material):
    from pxr import UsdGeom, UsdPhysics

    from env.panel import _Parts
    from env.stage import collide, rigid

    def box(path, center, size):
        shell = UsdGeom.Cube.Define(stage, path)
        shell.CreateSizeAttr(1.0)
        shell.AddTranslateOp().Set(center)
        shell.AddScaleOp().Set(size)
        collide(shell, material)

    for name, path in GATES.items():
        x, sign = _X[name], _DIRECTION[name]
        mid = x + sign * _STROKE / 2
        pull = name == "feed"
        color = "Amber" if pull else "Blue"
        base = _Parts()
        base.bevel("Zinc", mid, _Y, 0, 0.133, 0.121, 0.004)
        base.bevel("Enamel", mid, _Y, 0.004, 0.130, 0.118, 0.007)
        base.bevel("Rubber", mid, _Y, 0.011, 0.100, 0.020, 0.001)
        for side in (-1, 1):
            base.bevel("Steel", mid, _Y + side * 0.012, 0.011, 0.100, 0.004, 0.002)
            for edge in (-1, 1):
                bx, by = mid + edge * 0.057, _Y + side * 0.051
                base.collar("Zinc", bx, by, 0.011, 0.0038, 0.0014, n=6)
                base.collar("Graphite", bx, by, 0.0124, 0.0016, 0.0002, n=6)
        base.stamp("FEED" if pull else "POWER", mid, _Y + 0.045, 0.0111, 0.012)
        base.stamp("PULL" if pull else "ON", mid, _Y - 0.046, 0.0111, 0.010)
        for offset in (-0.032, 0.032):
            for step in (-0.005, 0.005):
                cx, cy = mid + offset + step, _Y - 0.046
                tip = (cx + sign * 0.003, cy, 0.0111)
                base.face(
                    color,
                    [(cx - sign * 0.003, cy + i, 0.0111) for i in (-0.005, 0.005)]
                    + [tip],
                )
        base.write(stage, path + "Base")
        box(path + "Base/Contact", (mid, _Y, 0.006), (0.133, 0.121, 0.012))

        rigid(stage, path, (x, _Y, _Z), 0.14)
        part = _Parts()
        part.bevel("Steel", 0, 0, -0.027, 0.024, 0.016, 0.007)
        if pull:
            # The stop catches the pads if the latch slips during the pull.
            part.bevel("Rubber", 0, 0, -0.020, 0.032, 0.042, 0.038, 0.002)
            part.bevel(color, 0, 0, 0.018, 0.032, 0.042, 0.003)
            part.bevel("ColdSteel", -0.019, 0, -0.020, 0.006, 0.064, 0.041)
            box(path + "/Grip", (0, 0, 0), (0.032, 0.042, 0.041))
            box(path + "/Lip", (-0.019, 0, 0), (0.006, 0.064, 0.041))
        else:
            part.bevel(color, 0, 0, -0.020, 0.018, 0.064, 0.041, 0.002)
            box(path + "/Paddle", (0, 0, 0), (0.018, 0.064, 0.041))
        for dy in (-0.008, 0, 0.008):
            part.bevel("Graphite", 0, dy, 0.021, 0.012, 0.002, 0.0005)
        part.write(stage, path + "/Handle")
        joint = UsdPhysics.PrismaticJoint.Define(stage, path + "/Guide")
        joint.CreateBody1Rel().SetTargets([path])
        joint.CreateLocalPos0Attr((x, _Y, _Z))
        joint.CreateAxisAttr("X")
        joint.CreateLowerLimitAttr(-_STROKE if pull else 0.0)
        joint.CreateUpperLimitAttr(0.0 if pull else _STROKE)
        damper = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "linear")
        damper.CreateTypeAttr("force")
        damper.CreateStiffnessAttr(0.0)
        damper.CreateDampingAttr(16.0)
        damper.CreateTargetVelocityAttr(0.0)
