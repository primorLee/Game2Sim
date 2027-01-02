"""Builds the MuJoCo model of a layout: two rooms, a gate that slides, two buttons, four gems, and two TidyBots."""

import math
from pathlib import Path

import mujoco

from env import layout as lay

ROBOT = Path(__file__).resolve().parent.parent / "downloads" / "stanford_tidybot" / "tidybot.xml"
STEP_S = 0.002

GATE_MASS, GATE_FORCE = 20.0, 60.0
GATE_SHIFT = lay.GATE_WIDE + 0.02  # how far the panel slides
CAP_R, CAP_TRAVEL, CAP_STIFF, CAP_PRELOAD = 0.05, 0.03, 600.0, 5.0
GEM = (0.020, 0.020, 0.030)  # half sizes. The fingers hold the two sides that are 40 mm apart
GEM_MASS = 0.08
BIN_X, BIN_HALF, BIN_LOW, BIN_TOP = 0.25, (0.062, 0.128), 0.338, 0.415  # the open box on the front of each base
BASE_FORCE, TURN_FORCE = 400.0, 150.0
PAINT = {"red": (0.86, 0.22, 0.15, 1), "blue": (0.15, 0.42, 0.88, 1)}

BOX, CYLINDER = mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtGeom.mjGEOM_CYLINDER


def robot_spec(colour):
    robot = mujoco.MjSpec.from_file(str(ROBOT))
    base = robot.body("base_link")
    for geom in base.geoms:
        if geom.classname.name == "base/visual" and geom.meshname == "body":
            geom.rgba = PAINT[colour]
            geom.material = ""
    hx, hy = BIN_HALF
    middle, high = (BIN_LOW + BIN_TOP) / 2, (BIN_TOP - BIN_LOW) / 2
    walls = {
        "bin_floor": ((BIN_X, 0, BIN_LOW), (hx + 0.004, hy + 0.004, 0.003)),
        "bin_front": ((BIN_X + hx, 0, middle), (0.003, hy, high)), "bin_back": ((BIN_X - hx, 0, middle), (0.003, hy, high)),
        "bin_left": ((BIN_X, hy, middle), (hx, 0.003, high)), "bin_right": ((BIN_X, -hy, middle), (hx, 0.003, high)),
    }
    for name, (pos, size) in walls.items():
        base.add_geom(name=name, type=BOX, pos=pos, size=size, mass=0.1, rgba=PAINT[colour], friction=[0.8, 0.01, 0.0001])
    base.add_camera(name="front", pos=[0.33, 0, 0.32], xyaxes=[0, -1, 0, 0.26, 0, 0.97], fovy=75)  # looks ahead and a little down, over the edge of the bin
    for body in robot.bodies:  # the motors of the arm hold up its own weight, as its controller does
        if body.name not in ("world", "base_link"):
            body.gravcomp = 1.0
    # The model lets the base push without a limit. Here it has one, and it follows its target less stiffly.
    for name, kp, kv, most in (("joint_x", 1e5, 1e4, BASE_FORCE), ("joint_y", 1e5, 1e4, BASE_FORCE), ("joint_th", 2e4, 1e3, TURN_FORCE)):
        motor = robot.actuator(name)
        motor.gainprm[0], motor.biasprm[1], motor.biasprm[2] = kp, -kp, -kv
        motor.forcelimited, motor.forcerange = True, [-most, most]
    for key in list(robot.keys):
        robot.delete(key)
    return robot


def build(plan):
    spec = mujoco.MjSpec()
    spec.modelname = "gate"
    spec.option.timestep = STEP_S
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    spec.option.cone, spec.option.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 10
    spec.visual.global_.offwidth, spec.visual.global_.offheight = 1280, 720
    spec.visual.map.znear = 0.003  # the cameras at the wrists look at things 10 cm away
    spec.visual.headlight.ambient, spec.visual.headlight.diffuse = [0.35] * 3, [0.35] * 3
    world = spec.worldbody
    world.add_light(pos=[-1.5, -1, 6], dir=[0.2, 0.15, -1], diffuse=[0.6] * 3, castshadow=True)
    world.add_light(pos=[2, 2, 6], dir=[-0.2, -0.2, -1], diffuse=[0.3] * 3, castshadow=False)
    world.add_geom(name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[6, 5, 0.1], rgba=[0.55, 0.53, 0.50, 1])

    def box(name, x, y, z, hx, hy, hz, rgba, **more):
        return world.add_geom(name=name, type=BOX, pos=[x, y, z], size=[hx, hy, hz], rgba=rgba, **more)

    high, half, grey = lay.WALL_HIGH / 2, lay.WALL / 2, (0.72, 0.70, 0.66, 1)
    for s in (-1, 1):  # outer walls, low to look over, with a clear part that only contact sees on top
        for name, x, y, hx, hy in ((f"wall x{s}", s * (lay.HALF_X + 0.1), 0, 0.1, lay.HALF_Y + 0.2), (f"wall y{s}", 0, s * (lay.HALF_Y + 0.1), lay.HALF_X + 0.2, 0.1)):
            box(name, x, y, 0.2, hx, hy, 0.2, grey)
            box(name + " above", x, y, 0.4 + high, hx, hy, high, (0, 0, 0, 0), group=4)
    low, top = plan["gate_y"] - lay.GATE_WIDE / 2, plan["gate_y"] + lay.GATE_WIDE / 2
    for name, a, b in (("divider low", -lay.HALF_Y, low), ("divider high", top, lay.HALF_Y)):
        box(name, 0, (a + b) / 2, high, half, (b - a) / 2, high, grey, contype=1, conaffinity=1)

    gate = world.add_body(name="gate", pos=[0, plan["gate_y"], high])
    gate.add_joint(name="gate", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, plan["pocket"], 0], damping=20.0)
    gate.add_geom(name="gate", type=BOX, size=[lay.GATE_THICK / 2, lay.GATE_WIDE / 2, high - 0.01], mass=GATE_MASS, rgba=[0.55, 0.42, 0.20, 1], friction=[0.3, 0.005, 0.0001])
    spec.add_exclude(bodyname1="world", bodyname2="gate")  # the panel runs in a slot inside the wall
    motor = spec.add_actuator(name="gate", trntype=mujoco.mjtTrn.mjTRN_JOINT, target="gate")
    motor.gaintype, motor.biastype = mujoco.mjtGain.mjGAIN_FIXED, mujoco.mjtBias.mjBIAS_AFFINE
    motor.gainprm[0], motor.biasprm[1], motor.biasprm[2] = 4000.0, -4000.0, -400.0
    motor.forcelimited, motor.forcerange = True, [-GATE_FORCE, GATE_FORCE]

    for name, (x, y, _) in plan["buttons"].items():
        box(f"{name} post", x, y, lay.STAND_HIGH / 2, lay.STAND / 2, lay.STAND / 2, lay.STAND_HIGH / 2, (0.35, 0.35, 0.37, 1))
        cap = world.add_body(name=f"{name} button", pos=[x, y, lay.STAND_HIGH + CAP_TRAVEL + 0.012])
        cap.add_joint(name=f"{name} button", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, -1], range=[0, CAP_TRAVEL], limited=True,
                      stiffness=CAP_STIFF, springref=-CAP_PRELOAD / CAP_STIFF, damping=8.0)
        cap.add_geom(name=f"{name} button", type=CYLINDER, size=[CAP_R, 0.01, 0], mass=0.1, rgba=[0.95, 0.78, 0.15, 1], friction=[1, 0.005, 0.0001])
    for name, (x, y, heading) in plan["gems"].items():
        colour = PAINT[name.split("_")[0]]
        box(f"{name} post", x, y, lay.POST_HIGH / 2, lay.POST / 2, lay.POST / 2, lay.POST_HIGH / 2, (0.80, 0.78, 0.74, 1))
        world.add_geom(name=f"{name} post top", type=CYLINDER, pos=[x, y, lay.POST_HIGH], size=[lay.POST / 2 - 0.01, 0.001, 0], rgba=colour, contype=0, conaffinity=0)  # only drawn
        gem = world.add_body(name=name, pos=[x, y, lay.POST_HIGH + GEM[2]], quat=[math.cos(heading / 2), 0, 0, math.sin(heading / 2)])
        gem.add_freejoint(name=name)
        gem.add_geom(name=name, type=BOX, size=GEM, mass=GEM_MASS, rgba=colour, friction=[1.0, 0.01, 0.0005])
    for robot, (x, y) in plan["exits"].items():
        world.add_geom(name=f"{robot} exit", type=BOX, pos=[x, y, 0.001], size=[lay.EXIT / 2, lay.EXIT / 2, 0.001], rgba=PAINT[robot], contype=0, conaffinity=0)

    world.add_camera(name="level", pos=[0, -4.6, 7.4], xyaxes=[1, 0, 0, 0, 0.85, 0.53], fovy=36)  # all of the level at once, as the player sees it
    world.add_camera(name="gate", pos=[-2.9, plan["gate_y"] - 1.3, 1.9], xyaxes=[0.434, -0.901, 0.0, 0.359, 0.173, 0.917], fovy=45)  # stands in the near room and looks at the gate. From above, the wall hides whether it is open
    for robot in lay.COLOURS:
        spec.attach(robot_spec(robot), prefix=f"{robot}/", frame=world.add_frame())
    return spec
