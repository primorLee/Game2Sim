"""Builds the MuJoCo model of the desk: a drawer below the glass, two papers, a bar with two stamps, a button for the horn, and a robot arm."""

import mujoco

from env import arms
from env import layout as lay

STEP_S = 0.002
GRIP_FORCE = 40.0  # N on both fingers together. The hand of the Panda may press with 70 N for as long as one likes, and the 2F-85 with up to 235 N
DRAWER_MASS, BAR_MASS, STAMP_MASS = 0.6, 0.8, 0.12
PASSPORT_MASS, PAPER_MASS = 0.08, 0.02
SPRING, PRELOAD = 300.0, 3.0
HORN_SPRING, HORN_PRELOAD = 400.0, 2.0
BOX, CYLINDER, CAPSULE = mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtGeom.mjGEOM_CYLINDER, mujoco.mjtGeom.mjGEOM_CAPSULE
# What stands around on the desk, in simple shapes around the props of look/booth.py. The plans never touch them, and a hand that goes astray hits something
PROPS = {  # name: kind, two opposite corners, or the two ends of the axis and the radius
    "lamp foot": (BOX, (0.44, 0.64, 0.0), (0.50, 0.72, 0.05)), "lamp lower arm": (CAPSULE, (0.47, 0.69, 0.06), (0.47, 0.965, 0.37), 0.025), "lamp upper arm": (CAPSULE, (0.47, 0.95, 0.42), (0.47, 0.62, 0.62), 0.025),
    "lamp head": (BOX, (0.39, 0.385, 0.60), (0.587, 0.65, 0.80)), "clock": (CYLINDER, (0.318, 0.425, 0.0), (0.318, 0.425, 0.022), 0.034), "citation printer": (BOX, (0.318, -0.300, 0.0), (0.378, -0.205, 0.052)),
    "forms": (BOX, (-0.005, 0.5715, 0.0), (0.205, 0.8685, 0.023)),
    "binder": (BOX, (-0.208, -0.709, 0.0), (0.031, -0.49, 0.024)), "upper binder": (BOX, (-0.081, -0.676, 0.025), (0.122, -0.503, 0.05)),
    "thermos": (CYLINDER, (0.30, -0.938, 0.0), (0.30, -0.938, 0.32), 0.056), "cup": (CYLINDER, (0.359, -0.662, 0.0), (0.359, -0.662, 0.084), 0.042),
}


def stand_of(robot):
    """Where a robot works. The foot of an arm that is bolted down is at 0, 0, 0, on the column."""
    return {"stand": (*lay.PARK, 0.0), "floor": lay.FLOOR} if robot.wheels else {}


def build(seen=False, robot=None):
    """`robot` is a robot of env/arms.py, and without it the one of this folder."""
    spec = mujoco.MjSpec()
    spec.modelname = "booth"
    spec.option.timestep = STEP_S
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    spec.option.cone, spec.option.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 10
    spec.visual.global_.offwidth, spec.visual.global_.offheight = 1280, 720
    world = spec.worldbody
    world.add_light(pos=[0.4, 0, 2], dir=[0, 0, -1], diffuse=[0.7] * 3)

    def box(name, low, high, rgba, body=world, **more):
        middle, half = [(a + b) / 2 for a, b in zip(low, high)], [(b - a) / 2 for a, b in zip(low, high)]
        return body.add_geom(name=name, type=BOX, pos=middle, size=half, rgba=rgba, **more)

    near, half = lay.BAY
    for name, low, high in (("desk", (near, -1.15, -0.04), (1.05, 1.15, 0.0)), ("desk right", (-0.27, -1.15, -0.04), (near, -half, 0.0)), ("desk left", (-0.27, half, -0.04), (near, 1.15, 0.0))):
        box(name, low, high, (0.45, 0.31, 0.19, 1))
    world.add_geom(name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, pos=[0, 0, lay.FLOOR], size=[3, 3, 0.1], rgba=(0.5, 0.4, 0.3, 1))
    for side, low, high in (("right", -1.12, -0.46), ("left", 0.42, 1.08)):  # the two chests of drawers that carry the top
        box(f"desk {side} below", (-0.20, low, lay.FLOOR), (0.62, high, -0.04), (0.45, 0.31, 0.19, 1))
    robot = robot or arms.this_robot()
    if not robot.wheels:  # an arm that is bolted down stands on a column in the gap of the desk
        box("column", (-0.11, -0.11, lay.FLOOR), (0.11, 0.11, -0.012), (0.3, 0.3, 0.3, 1))
        box("column top", (-0.13, -0.13, -0.012), (0.13, 0.13, -0.001), (0.3, 0.3, 0.3, 1))
    # the window: a pane in a frame, with a gap below it
    box("pane", (lay.GLASS_X - 0.004, -0.75, lay.SLOT_HIGH), (lay.GLASS_X + 0.004, 0.75, 1.0), (0.7, 0.85, 0.9, 0.25), group=4)  # the rays that stand for sight pass through this group
    for side in (-1, 1):
        low, high = sorted((side * 0.13, side * 0.75))
        box(f"sill {side}", (lay.GLASS_X - 0.02, low, 0), (lay.GLASS_X + 0.02, high, lay.SLOT_HIGH), (0.35, 0.36, 0.35, 1))

    for name, (kind, a, b, *radius) in PROPS.items():
        if kind == BOX:
            box(name, a, b, (0.5, 0.5, 0.5, 1))
        else:
            world.add_geom(name=name, type=kind, fromto=[*a, *b], size=[radius[0], 0, 0], rgba=(0.5, 0.5, 0.5, 1))

    drawer = world.add_body(name="drawer", pos=[0, 0, 0.001])
    drawer.add_joint(name="drawer", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[1, 0, 0], range=[0, lay.DRAWER_OUT + 0.003], limited=True, damping=6.0, frictionloss=1.0)
    near, far, wide = lay.DRAWER
    steel = (0.62, 0.64, 0.66, 1)
    box("drawer", (near, -wide, 0), (far, wide, lay.PLATE), steel, drawer, mass=DRAWER_MASS, friction=[0.7, 0.005, 0.0001])
    box("drawer lip", (lay.LIP_X - 0.004, -0.05, lay.PLATE), (lay.LIP_X + 0.004, 0.05, lay.LIP_HIGH), steel, drawer, mass=0.05)
    spec.add_exclude(bodyname1="world", bodyname2="drawer")  # it runs on rails

    for name, half, mass, rgba in (("paper", lay.PAPER, PAPER_MASS, (0.86, 0.83, 0.70, 1)), ("passport", lay.PASSPORT, PASSPORT_MASS, (0.80, 0.86, 0.84, 1))):
        body = world.add_body(name=name, pos=[0.9, 0.3, 0.1 if name == "paper" else 0.2])
        body.add_freejoint(name=name)
        body.add_geom(name=name, type=BOX, size=half, mass=mass, rgba=rgba, friction=[0.7, 0.01, 0.0002], solref=[0.004, 1])

    # The bar slides out of its case on the right, over the papers. Each stamp hangs on a spring and goes up and down in the bar
    bar = world.add_body(name="bar")
    bar.add_joint(name="bar", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 1, 0], range=[0, lay.BAR_TRAVEL], limited=True, damping=8.0, frictionloss=2.0)
    for side in (-1, 1):
        low, high = sorted((side * (lay.PAD + 0.002), side * (lay.PAD + 0.016)))
        box(f"bar {side}", (lay.DOC_X + low, -0.60, 0.082), (lay.DOC_X + high, -0.165, 0.094), steel, bar, mass=BAR_MASS / 2)
    box("case", (lay.DOC_X - 0.06, -0.62, 0.0), (lay.DOC_X + 0.06, -0.34, 0.074), (0.30, 0.34, 0.31, 1))
    thick, width, low, high = lay.KNOB
    for color, y in lay.STAMPS.items():
        stamp = bar.add_body(name=color, pos=[lay.DOC_X, y, 0])
        stamp.add_joint(name=color, type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, -1], range=[0, lay.PRESS_TRAVEL], limited=True, stiffness=SPRING, springref=-PRELOAD / SPRING, damping=4.0)
        paint = {"red": (0.72, 0.10, 0.08, 1), "green": (0.08, 0.45, 0.20, 1)}[color]
        box(f"{color} pad", (-lay.PAD, -lay.PAD, lay.PAD_HIGH), (lay.PAD, lay.PAD, lay.PAD_HIGH + 0.012), paint, stamp, mass=STAMP_MASS / 2)
        box(f"{color} knob", (-thick, -width, lay.PAD_HIGH + 0.012), (thick, width, high), paint, stamp, mass=STAMP_MASS / 2, friction=[1.0, 0.01, 0.0002])
        stamp.gravcomp = 1.0
    x, y, wide, high, deep = lay.HORN  # the button sits in a ring on the desk and comes up again by itself
    horn = world.add_body(name="horn", pos=[x, y, 0])
    horn.add_joint(name="horn", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, -1], range=[0, deep], limited=True, stiffness=HORN_SPRING, springref=-HORN_PRELOAD / HORN_SPRING, damping=3.0)
    horn.add_geom(name="horn", type=CYLINDER, fromto=[0, 0, high - 0.016, 0, 0, high], size=[wide, 0, 0], rgba=(0.70, 0.52, 0.10, 1), mass=0.05)
    horn.gravcomp = 1.0
    world.add_geom(name="horn ring", type=CYLINDER, fromto=[x, y, 0, x, y, high - 0.016 - deep - 0.003], size=[wide + 0.008, 0, 0], rgba=(0.2, 0.2, 0.2, 1))
    for a, b in (("world", "horn"), ("bar", "red"), ("bar", "green"), ("world", "bar"), ("red", "green")):
        spec.add_exclude(bodyname1=a, bodyname2=b)

    world.add_camera(name="desk", pos=[0.50, 0.12, 1.05], xyaxes=[0, -1, 0, 1, 0, 0], fovy=24)  # under the ceiling. It looks straight down, and the text stands upright in it
    spec.attach(arms.robot_spec(robot, seen, grip=GRIP_FORCE, camera={"xyaxes": [1, 0, 0, 0, -1, 0]}, **stand_of(robot)), prefix="robot/", frame=world.add_frame())
    return spec
