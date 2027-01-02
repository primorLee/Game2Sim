"""Builds the MuJoCo model of a layout: the bomb on its turntable, the spring cutters in their stand, a bench, and the robot.

Everything that is pressed, turned, or cut is a joint or a soft wire. A wire is a thin elastic rod made of two halves that hold together in the middle.
They part only where both blades of the cutters press hard enough (world.py), and nothing ever vanishes.
What lights up, such as the digits, is no body here. The recording keeps it as numbers, and look/ draws it.
"""

import math

import mujoco
import numpy as np

from env import arms
from env import layout as lay
from env.manual import KEYS

STEP_S = 0.002
GRIP_FORCE = 70.0  # N, both fingers together. The data sheet of the Panda allows this for as long as you like
WIRE = {"radius": 0.0011, "parts": 4, "mass": 0.0002, "young": 6e8, "yields at": 0.007, "slack": 0.0035, "bend": 0.0015}  # slack: each half ends this far from the middle, and the two are drawn together there
CUTTERS = {"half angle": math.radians(12), "grip at": 0.070, "tips at": 0.018, "blade": (0.0012, 0.002, 0.009), "spring": 0.7, "wound": 1.6}  # m from the pivot, Nm/rad, rad
GREY, STEEL, DARK, YELLOW = (0.33, 0.35, 0.37, 1), (0.70, 0.71, 0.72, 1), (0.10, 0.10, 0.11, 1), (0.85, 0.62, 0.06, 1)
COLORS = {"red": (0.60, 0.03, 0.03, 1), "blue": (0.03, 0.10, 0.55, 1), "yellow": (0.80, 0.60, 0.03, 1), "white": (0.80, 0.80, 0.78, 1), "black": (0.02, 0.02, 0.02, 1)}
BOX, CYLINDER = mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtGeom.mjGEOM_CYLINDER
SLIDE, HINGE = mujoco.mjtJoint.mjJNT_SLIDE, mujoco.mjtJoint.mjJNT_HINGE
# the camera beside the hand looks along the fingers, and the far end of the bomb is at the top of its picture
WRIST = {"pos": [0.066, 0, -0.0634], "xyaxes": [-1, 0, 0, 0, 1, 0], "fovy": 58}
BENCH_EYE, BENCH_AT = (0.37, -0.25, 1.20), (0.58, 0.0, 0.13)


def spin(axis, angle):
    """A turn about one axis, as a quaternion."""
    c, s = math.cos(angle / 2), math.sin(angle / 2)
    return [c, *(s if a == axis else 0.0 for a in "xyz")]


def casing():
    """The corners of the casing. Its left and its right side slope outward."""
    back = lay.HALF_V + lay.THICK * math.tan(lay.SLOPE)
    return np.array([(u, v, n) for n, half in ((0.0, lay.HALF_V), (-lay.THICK, back)) for u in (-lay.HALF_U, lay.HALF_U) for v in (-half, half)])


def spring_button(spec, bomb, name, u, v, high, travel, preload, stiff):
    """A body that is pushed into the front of the bomb and comes back by itself. Its top stands `high` over the panel."""
    body = bomb.add_body(name=name, pos=[u, v, high], gravcomp=1.0)
    body.add_joint(name=name, type=SLIDE, axis=[0, 0, -1], range=[0, travel], limited=True, stiffness=stiff, springref=-preload / stiff, damping=6.0, armature=0.1, solref_limit=[0.004, 1])
    spec.add_exclude(bodyname1="turntable", bodyname2=name)
    return body


def build(plan, seen=False, kind=None):
    kind = kind or arms.this_robot()
    spec = mujoco.MjSpec()
    spec.modelname, spec.compiler.degree = "bomb", False
    option = spec.option
    option.timestep, option.integrator, option.solver = STEP_S, mujoco.mjtIntegrator.mjINT_DISCRETE, mujoco.mjtSolver.mjSOL_NEWTON
    option.cone, option.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 10
    spec.visual.map.znear = 0.003
    spec.visual.global_.offwidth, spec.visual.global_.offheight = 1920, 1080
    world = spec.worldbody
    world.add_light(pos=[0.3, 0, 2], dir=[0, 0, -1], diffuse=[0.7] * 3)
    a, b, c, e, thick = lay.TABLE
    wood = (0.45, 0.33, 0.21, 1)
    world.add_geom(name="table", type=BOX, pos=[(a + b) / 2, (c + e) / 2, -thick / 2], size=[(b - a) / 2, (e - c) / 2, thick / 2], rgba=wood)
    for k, (i, j) in enumerate(((a, c), (a, e), (b, c), (b, e))):
        world.add_geom(name=f"table leg {k}", type=BOX, pos=[i + (0.04 if i == a else -0.04), j + (0.04 if j == c else -0.04), (lay.FLOOR - thick) / 2], size=[0.032, 0.032, (-thick - lay.FLOOR) / 2], rgba=wood)
    for name, (x, y, turn, low, high) in lay.THINGS.items():  # only their outlines. look/ shows what they are
        low, high = np.array(low), np.array(high)
        thing = world.add_body(name=f"thing {name}", pos=[x, y, 0], quat=spin("z", math.radians(turn)))
        thing.add_geom(name=f"thing {name}", type=BOX, pos=list((low + high) / 2), size=list((high - low) / 2), rgba=DARK)

    x, y, yaw = plan["table"]
    table = world.add_body(name="turntable", pos=[x, y, 0], quat=spin("z", yaw))
    table.add_joint(name="turntable", type=HINGE, axis=[0, 0, 1], damping=0.3, frictionloss=1.5, armature=0.01)  # its brake holds the bomb still while somebody works on it
    table.add_geom(name="disc", type=CYLINDER, pos=[0, 0, 0.003 + lay.DISC_HIGH / 2], size=[lay.DISC_R, lay.DISC_HIGH / 2, 0], mass=1.0, rgba=DARK, contype=0, conaffinity=0)
    table.add_geom(name="foot", type=BOX, pos=[0.02, 0, 0.055], size=[0.05, 0.11, 0.036], mass=0.5, rgba=DARK)
    for k in range(4):
        angle = (k + 0.5) * math.pi / 2
        c, s = math.cos(angle), math.sin(angle)
        table.add_geom(name=f"spoke {k}", type=BOX, pos=[0.24 * c, 0.24 * s, 0.011], size=[0.065, 0.010, 0.004], quat=spin("z", angle), mass=0.05, rgba=STEEL)
        table.add_geom(name=f"post {k}", type=CYLINDER, pos=[lay.POST_R * c, lay.POST_R * s, 0.006 + lay.POST_HIGH / 2], size=[lay.POST_THICK, lay.POST_HIGH / 2 - 0.003, 0], mass=0.05, rgba=YELLOW, friction=[0.4, 0.005, 0.0001])
    bomb = table.add_body(name="bomb", pos=[0, 0, lay.MIDDLE_Z], quat=spin("y", -lay.LEAN))
    spec.add_mesh(name="casing", uservert=casing().ravel().tolist())
    bomb.add_geom(name="casing", type=mujoco.mjtGeom.mjGEOM_MESH, meshname="casing", mass=3.0, rgba=GREY)
    for s in (-1, 1):
        bomb.add_geom(name=f"rim {s}", type=BOX, pos=[0, s * (lay.HALF_V + lay.RIM / 2), -0.002], size=[lay.HALF_U, lay.RIM / 2, 0.002], mass=0.05, rgba=GREY)
    wires(spec, plan, bomb)
    u, v = lay.CELLS[plan["cells"]["button"]]
    button = spring_button(spec, bomb, "button", u + lay.BUTTON_AT[0], v + lay.BUTTON_AT[1], lay.BUTTON_HIGH, lay.BUTTON_TRAVEL, 4.0, 500.0)
    button.add_geom(name="button", type=CYLINDER, pos=[0, 0, -0.006], size=[lay.BUTTON_R, 0.006, 0], mass=0.03, rgba=COLORS.get(plan["bomb"]["button"]["color"], GREY))
    u, v = lay.CELLS[plan["cells"]["memory"]]
    for i in range(1, KEYS + 1):
        key = spring_button(spec, bomb, f"key {i}", u + lay.KEY_U, v + lay.key_v(i), lay.CAP[2], lay.KEY_TRAVEL, 2.5, 500.0)
        key.add_geom(name=f"key {i}", type=BOX, pos=[0, 0, -lay.CAP[2] / 2], size=[lay.CAP[0], lay.CAP[1], lay.CAP[2] / 2], mass=0.01, rgba=(0.75, 0.72, 0.62, 1))
    for name in ("button", *(f"key {i}" for i in range(1, KEYS + 1))):
        spec.add_exclude(bodyname1="bomb", bodyname2=name)
    cutters(spec, plan)

    way = np.subtract(BENCH_AT, BENCH_EYE)
    right = np.cross(way, (1, 0, 0))  # what is far from the robot is at the top of its picture
    world.add_camera(name="bench", pos=list(BENCH_EYE), xyaxes=[*right, *np.cross(right, way)], fovy=38)
    robot = arms.robot_spec(kind, seen, grip=GRIP_FORCE, camera=WRIST, stand=(*(lay.PARKED if kind.wheels else lay.FOOT), 0.0), floor=lay.FLOOR)
    same_physics(robot, spec)
    spec.attach(robot, prefix="robot/", frame=world.add_frame())
    return spec


def same_physics(part, whole):
    for name in ("integrator", "solver", "cone", "impratio", "timestep"):
        setattr(part.option, name, getattr(whole.option, name))


def finish(model):
    """The two halves of a wire meet at a point, so the joint between them has no length of its own."""
    for k in range(model.neq):
        if model.eq(k).name.endswith(" joint"):
            model.eq_data[k, :6] = 0
    return model


def wire_point(cu, cv, slot, s, i):
    """Corner number i of one half of a wire, from its clamp to its end in the middle. s is 1 for the left half, and -1 for the right one."""
    t = i / WIRE["parts"]
    return (cu + lay.wire_u(slot) + WIRE["bend"] * math.sin(slot * 2 + 1) * math.sin(math.pi * t) ** 2, cv + s * (lay.WIRE_SPAN / 2 - (lay.WIRE_SPAN / 2 - WIRE["slack"]) * t), lay.RISE + 0.007 * math.sin(math.pi / 2 * t))


def wires(spec, plan, bomb):
    cu, cv = lay.CELLS[plan["cells"]["wires"]]
    parts, out, joints = WIRE["parts"], [], []
    for k, (slot, color) in enumerate(zip(plan["slots"], plan["bomb"]["wires"]), 1):
        u = cu + lay.wire_u(slot)
        for side, s in (("left", 1), ("right", -1)):
            points = [p for i in range(parts + 1) for p in wire_point(cu, cv, slot, s, i)]
            out.append(
                f'<flexcomp name="{k} {side}" type="direct" dim="1" point="{" ".join(f"{p:.6f}" for p in points)}" element="{" ".join(f"{i} {i + 1}" for i in range(parts))}" '
                f'radius="{WIRE["radius"]}" mass="{WIRE["mass"]}" rgba="{" ".join(map(str, COLORS[color]))}"><edge equality="true" solref="0.005 1"/>'
                f'<elasticity young="{WIRE["young"]}" poisson="0.3" damping="0.002" yield="0 {WIRE["yields at"]}"/><pin id="0 1"/>'
                '<contact contype="2" conaffinity="5" condim="3" friction="0.8" solref="0.004 1" selfcollide="none"/></flexcomp>')
            bomb.add_geom(name=f"clamp {k} {side}", type=BOX, pos=[u, cv + s * (lay.WIRE_SPAN / 2 + 0.002), lay.RISE / 2 + 0.001], size=[0.004, 0.003, lay.RISE / 2 + 0.002], mass=0.002, rgba=STEEL)
        joints.append(f'<connect name="{k} joint" body1="{k} left_{parts}" body2="{k} right_{parts}" anchor="0 0 0" solref="0.005 1" solimp="0.999 0.9999 0.001"/>')
    soft = mujoco.MjSpec.from_string(f'<mujoco><compiler angle="radian"/><worldbody><body name="all">{"".join(out)}</body></worldbody><equality>{"".join(joints)}</equality></mujoco>')
    same_physics(soft, spec)
    spec.attach(soft, prefix="wire ", frame=bomb.add_frame())


def cutters(spec, plan):
    """Spring cutters. A light grip on the two handles holds them, and a strong one closes the blades. They stand in a block with a slot."""
    x, y, turn = plan["stand"]
    stand = spec.worldbody.add_body(name="stand", pos=[x, y, 0], quat=spin("z", turn))
    for s in (-1, 1):
        for name, pos, size in (("end", (s * 0.0305, 0, 0.035), (0.012, 0.030, 0.035)), ("side", (0, s * 0.0183, 0.035), (0.0186, 0.0118, 0.035)), ("floor", (s * 0.0145, 0, 0.020), (0.0042, 0.0065, 0.020))):
            stand.add_geom(name=f"stand {name} {s}", type=BOX, pos=pos, size=size, rgba=DARK)
        stand.add_geom(name=f"stand lip u{s}", type=BOX, pos=[s * 0.0460, 0, 0.078], size=[0.0012, 0.024, 0.012], quat=spin("y", s * 0.75), rgba=DARK)
        stand.add_geom(name=f"stand lip v{s}", type=BOX, pos=[0, s * 0.0165, 0.078], size=[0.046, 0.0012, 0.012], quat=spin("x", -s * 0.75), rgba=DARK)
    wide, tip = CUTTERS["half angle"], CUTTERS["tips at"]
    tool = spec.worldbody.add_body(name="cutters", pos=[x, y, lay.CUTTERS_Z + 0.001], quat=spin("z", turn))
    tool.add_freejoint(name="cutters")
    tool.add_site(name="cutter tips", pos=[0, 0, -tip])
    for s, name in ((1, "near"), (-1, "far")):
        half = tool.add_body(name=f"cutters {name}", quat=spin("y", s * wide))
        half.add_geom(name=f"handle {name}", type=BOX, size=[0.004, 0.006, 0.042], pos=[s * 0.016, 0, 0.067], quat=spin("y", -s * wide), mass=0.035, rgba=(0.55, 0.05, 0.04, 1), friction=[0.8, 0.005, 0.0001], condim=4, priority=2, solref=[0.004, 1])
        half.add_geom(name=f"cheek {name}", type=BOX, size=[0.009, 0.0052, 0.009], pos=[s * 0.0055, 0, 0.012], mass=0.02, rgba=STEEL)
        half.add_geom(name=f"blade {name}", type=BOX, size=list(CUTTERS["blade"]), pos=[-s * CUTTERS["blade"][0], 0, -tip], mass=0.008, rgba=STEEL, contype=4, conaffinity=3, priority=1, friction=[0.8, 0.005, 0.0001], solref=[0.004, 1], solimp=[0.999, 0.99999, 0.0003, 0.5, 2])
        if s < 0:
            half.add_joint(name="pivot", type=HINGE, axis=[0, 1, 0], range=[0, 2 * wide], limited=True, stiffness=CUTTERS["spring"], springref=-CUTTERS["wound"], damping=0.01, armature=1e-5, solref_limit=[0.004, 1], solimp_limit=[0.99, 0.9999, 0.001, 0.5, 2])
    spec.add_exclude(bodyname1="cutters near", bodyname2="cutters far")
