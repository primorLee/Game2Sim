"""The kitchen in MuJoCo, as it is touched, from plain boxes: a counter with two hobs, raw steaks, and dishes, two tables with a button, and the robot of env/arm.py.

Nothing is welded, and no position is written after the reset. Only files that run() imports may import this one.
"""

import math
import xml.etree.ElementTree as ET

import mujoco

from env.arm import ARM, BASE, robot
from env.level import COUNTER_LONG, COUNTER_X, DEEP, SEAT, TABLE_LONG, TABLE_X, TOP, WORK_X
from env.look import dress
from env.robot import FORCE

TURN = 20.0  # N m, the most that the base turns with
STEAK, STEAK_KG = (0.055, 0.03, 0.015), 0.21  # half sizes
GRIDDLE = (0.075, 0.045, 0.01)  # half sizes of the hot plate: one steak lies on it, and no second one beside it
DISH_R, RIM, FLOOR = 0.09, 0.03, 0.01  # dish: radius, height of the rim, thickness of its floor
HANDLE = DISH_R + 0.024  # from the middle of the dish to where the fingers hold it
BUTTON_X, BUTTON_R, BUTTON_UP, TRAVEL = -1.05, 0.03, 0.03, 0.015  # where it stands on the table, its radius, its height, and how far it goes in
SINK_X, SINK_LONG, LIP = (0.962, 1.24), 0.365, (0.005, 0.006)  # the sink: from where to where, half its length, and half sizes of its low edge
BRUSH_GRIP, BRISTLES = 0.065, (0.028, 0.01)  # height of the middle of its handle, and radius and half height of the bristles
TAP_X = 1.43
SOFT, GIVES = 400.0, 0.012  # N/m and m: the bristles bend under the hand
EYE = (-0.2, 0.2, 1.4)  # the camera of the robot, on a thin mast at the back of its base
SPOTS = ((0.0, 0.0, 0.03), (0.04, 0.02, 0.02), (-0.03, 0.045, 0.018), (-0.045, -0.02, 0.022), (0.02, -0.05, 0.02))  # dirt: x, y, radius. Drawn only
STEP_S = 0.002


def text(*numbers):
    return " ".join(f"{n:.6g}" for n in numbers)


def box(parent, name, pos, size, rgba, rub="0.6 .01 .0005", **more):
    return ET.SubElement(parent, "geom", name=name, type="box", pos=text(*pos), size=text(*size), rgba=rgba, friction=rub, condim="4", **more)


def build(level, plain=False):
    """The model of a layout. It is the same whichever rules are switched off. `plain` leaves out the finished look of env/look.py, which touches nothing."""
    if not (ARM.exists() and BASE.exists()):
        raise FileNotFoundError("the model of the robot is missing. Run: python env/get_robot.py")
    root = robot()
    compiler = root.find("compiler")
    compiler.set("meshdir", str(BASE.parent / "assets"))
    turn = (lambda a: a) if compiler.get("angle") == "radian" else math.degrees
    root.find("option").attrib.update(timestep=str(STEP_S), cone="elliptic", impratio="10", noslip_iterations="5")  # without the last one a dish creeps round in steady fingers by up to 2 degrees a second, far below the limit of friction
    root.remove(root.find("keyframe"))
    ET.SubElement(ET.SubElement(root, "visual"), "global", offwidth="1280", offheight="720")
    world = root.find("worldbody")
    ET.SubElement(world, "light", pos="0 0 5", dir="0 0 -1", diffuse=".8 .8 .8")
    ET.SubElement(world, "geom", name="floor", type="plane", size="10 10 .1", rgba=".6 .6 .6 1", friction=".3 .005 .0001")
    box(world, "counter", (COUNTER_X, 0, TOP / 2), (DEEP / 2, COUNTER_LONG / 2, TOP / 2), ".7 .7 .72 1")
    for i, y in enumerate(level.hobs):
        box(world, f"hob{i}", (WORK_X, y, TOP + GRIDDLE[2]), GRIDDLE, ".1 .1 .1 1", ".5 .01 .0005")
    for i, y in enumerate(level.tables):
        add_table(world, i, y)
    for i, (x, y, yaw) in enumerate(level.steaks):
        steak = ET.SubElement(world, "body", name=f"steak{i}", pos=text(x, y, TOP + STEAK[2]), euler=text(0, 0, turn(yaw)))
        ET.SubElement(steak, "freejoint")
        box(steak, f"steak{i}", (0, 0, 0), STEAK, "1 1 1 1", mass=str(STEAK_KG))
    for i, (x, y) in enumerate(level.dishes):
        add_dish(world, i, x, y, turn)
        if i in level.dirty:
            for k, (px, py, r) in enumerate(SPOTS):
                ET.SubElement(world.find(f"body[@name='dish{i}']"), "geom", name=f"dirt{i}_{k}", type="cylinder", pos=text(px, py, FLOOR + 0.0004), size=text(r, 0.0004), mass="0", contype="0", conaffinity="0", rgba=".3 .17 .07 1")
    add_sink(world, level)
    contact = root.find("contact")
    contact = ET.SubElement(root, "contact") if contact is None else contact
    for i in range(len(level.tables)):  # a pressed button sinks into its table
        ET.SubElement(contact, "exclude", body1="world", body2=f"button{i}")
    limit_motors(root.find("actuator"))
    add_eye(root.find("worldbody/body[@name='base_link']"))
    ET.SubElement(ET.SubElement(root, "custom"), "numeric", name="filament.cg.exposure", data="0.6")  # only the renderer of tools/ reads it
    ET.SubElement(world, "camera", name="view", pos="0 -4.2 3.4", xyaxes="1 0 0 0 .63 .777", fovy="48")
    if not plain:
        dress(root, world, level, {"griddle": GRIDDLE, "steak": STEAK, "dish": (DISH_R, RIM, FLOOR), "button": (BUTTON_R, BUTTON_UP), "sink": (SINK_X, SINK_LONG, LIP, TAP_X), "bristles": BRISTLES, "spots": SPOTS})
    return mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


def add_table(world, i, y):
    """A table with a button that takes the order, and two guests, who only sit there."""
    box(world, f"table{i}", (TABLE_X, y, TOP / 2), (DEEP / 2, TABLE_LONG / 2, TOP / 2), ".5 .35 .2 1")
    button = ET.SubElement(world, "body", name=f"button{i}", pos=text(BUTTON_X, y, TOP + BUTTON_UP / 2 + 0.001))
    ET.SubElement(button, "joint", name=f"button{i}", type="slide", axis="0 0 -1", limited="true", range=text(0, TRAVEL), stiffness="300", springref="-0.01", damping="5")
    ET.SubElement(button, "geom", name=f"button{i}", type="cylinder", size=text(BUTTON_R, BUTTON_UP / 2), mass=".05", rgba=".9 .7 .1 1", friction=".6 .01 .0005")
    for side in (-1, 1):
        add_guest(world, f"guest{i}{side}", TABLE_X - 0.55, y + side * SEAT)


def add_guest(world, name, x, y):
    """A guest on a chair from round and square pieces, close to what env/look.py draws. In one box the arm of the robot would meet air that is not empty."""
    count = 0

    def piece(kind, **more):
        nonlocal count
        ET.SubElement(world, "geom", name=f"{name}_{count}", type=kind, rgba=".3 .45 .7 1", friction="0.6 .01 .0005", condim="4", **more)
        count += 1

    def limb(radius, *points):
        for a, b in zip(points, points[1:]):
            piece("capsule", size=text(radius), fromto=text(x + a[0], y + a[1], a[2], x + b[0], y + b[1], b[2]))

    limb(0.038, (-0.005, 0, 0.95), (0, 0, 1.06))  # the neck
    piece("ellipsoid", pos=text(x + 0.005, y, 1.135), size=text(0.095, 0.085, 0.105))
    for a in (-1, 1):
        limb(0.105, (-0.015, a * 0.045, 0.56), (-0.015, a * 0.045, 0.86))
        limb(0.04, (-0.012, a * 0.135, 0.915), (0.03, a * 0.178, 0.84), (0.1, a * 0.175, 0.79))
        limb(0.03, (0.1, a * 0.175, 0.79), (0.2, a * 0.135, 0.79), (0.265, a * 0.1, 0.788))
        limb(0.018, (0.265, a * 0.1, 0.785), (0.3, a * 0.083, 0.776), (0.342, a * 0.064, 0.77))
        limb(0.063, (-0.02, a * 0.075, 0.525), (0.16, a * 0.08, 0.525), (0.3, a * 0.08, 0.5))
        limb(0.045, (0.21, a * 0.08, 0.46), (0.19, a * 0.08, 0.09))
        limb(0.034, (0.17, a * 0.08, 0.036), (0.235, a * 0.08, 0.034))
        piece("box", pos=text(x + 0.17, y + a * 0.16, 0.215), size=text(0.016, 0.016, 0.215))  # the legs of the chair
        piece("box", pos=text(x - 0.17, y + a * 0.16, 0.46), size=text(0.014, 0.016, 0.46))
    piece("box", pos=text(x, y, 0.435), size=text(0.19, 0.185, 0.015))
    for z in (0.66, 0.76, 0.86):
        piece("box", pos=text(x - 0.17, y, z), size=text(0.009, 0.15, 0.028))


def add_dish(world, i, x, y, turn):
    """A round dish with a rim and an upright handle, which points to the robot."""
    dish = ET.SubElement(world, "body", name=f"dish{i}", pos=text(x, y, TOP))
    ET.SubElement(dish, "freejoint")
    rub, sides = ".5 .01 .0005", 24
    ET.SubElement(dish, "geom", name=f"dish{i}", type="cylinder", pos=text(0, 0, FLOOR / 2), size=text(DISH_R, FLOOR / 2), mass=".1", rgba="1 1 1 1", friction=rub)
    for k in range(sides):
        a = 2 * math.pi * k / sides
        box(dish, f"rim{i}_{k}", ((DISH_R - 0.003) * math.cos(a), (DISH_R - 0.003) * math.sin(a), (FLOOR + RIM) / 2), (0.003, DISH_R * math.pi / sides, (RIM - FLOOR) / 2), "1 1 1 1", rub,
            mass=".002", euler=text(0, 0, turn(a)))
    box(dish, f"handle{i}", (-(DISH_R + 0.022), 0, 0.042), (0.024, 0.011, 0.024), ".2 .2 .2 1", ".8 .01 .0005", mass=".03")


def add_sink(world, level):
    """A shallow sink with a low edge, in which the dirty dishes stand, and the brush between them."""
    x, y = level.brush
    middle, half = (SINK_X[0] + SINK_X[1]) / 2, (SINK_X[1] - SINK_X[0]) / 2
    for k, (at, size) in enumerate((((SINK_X[0], y), (LIP[0], SINK_LONG)), ((SINK_X[1], y), (LIP[0], SINK_LONG)),
                                    ((middle, y - SINK_LONG), (half, LIP[0])), ((middle, y + SINK_LONG), (half, LIP[0])))):
        box(world, f"sink{k}", (*at, TOP + LIP[1]), (*size, LIP[1]), ".6 .62 .65 1", ".4 .01 .0005")
    for name, *points in (("tap0", (TAP_X, y, TOP), (TAP_X, y, TOP + 0.2)), ("tap1", (TAP_X, y, TOP + 0.2), (TAP_X - 0.13, y, TOP + 0.2)), ("tap2", (TAP_X - 0.13, y, TOP + 0.2), (TAP_X - 0.13, y, TOP + 0.17))):
        ET.SubElement(world, "geom", name=name, type="capsule", size="0.012", fromto=text(*points[0], *points[1]), rgba=".6 .62 .65 1", friction=".4 .01 .0005")
    brush = ET.SubElement(world, "body", name="brush", pos=text(x, y, TOP))
    ET.SubElement(brush, "freejoint")
    box(brush, "brush", (0, 0, BRUSH_GRIP), (0.024, 0.011, 0.03), ".8 .6 .3 1", ".8 .01 .0005", mass=".05")
    ET.SubElement(brush, "geom", name="brush_head", type="cylinder", pos="0 0 .029", size="0.03 .006", mass=".03", rgba=".8 .6 .3 1", friction=".5 .01 .0005")
    hair = ET.SubElement(brush, "body", name="bristles", pos=text(0, 0, BRISTLES[1]))
    ET.SubElement(hair, "joint", name="bristles", type="slide", axis="0 0 1", limited="true", range=text(0, GIVES), stiffness=text(SOFT), springref="-0.002", damping="3")
    ET.SubElement(hair, "geom", name="bristles", type="cylinder", size=text(*BRISTLES), mass=".02", rgba=".9 .9 .8 1", friction=".25 .005 .0001", priority="1")


def add_eye(base):
    """The two cameras of the published model look at the floor and at the hand, so a third one looks over the counter. Its mast is only drawn."""
    x, y, z = EYE
    for name, kind, pos, size in (("mast", "cylinder", (x, y, (z + 0.325) / 2), (0.012, (z - 0.325) / 2)), ("eye", "box", (x, y, z), (0.0125, 0.045, 0.0125))):
        ET.SubElement(base, "geom", name=name, type=kind, pos=text(*pos), size=text(*size), mass="0", contype="0", conaffinity="0", rgba=".1 .1 .11 1")
    ET.SubElement(base, "camera", name="robot", pos=text(x + 0.014, y, z), xyaxes="0 -1 0 .6 0 .8", fovy="75")


def limit_motors(motors):
    """The published base has servos without a limit. They become motors that push with FORCE at most."""
    for i, (name, most) in enumerate((("joint_x", FORCE), ("joint_y", FORCE), ("joint_th", TURN))):
        motors.remove(motors.find(f"position[@name='{name}']"))
        motors.insert(i, ET.Element("motor", name=name, joint=name, forcerange=text(-most, most)))
