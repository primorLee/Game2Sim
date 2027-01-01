"""The level in MuJoCo: a hall, a doorway with a sliding door, a storeroom, crates, and a Franka Panda on a wheeled base. Cells of 1 m, all lengths in meters.

Nothing is welded, and no position is written after the reset. Only files that run() imports may import this one.
"""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco

from env.look import dress

PANDA = Path(__file__).resolve().parents[1] / "downloads" / "franka_emika_panda" / "panda.xml"
WIDTH, HEIGHT, MASS = 0.6, 1.04, 16.0  # crate
JAMB_GAP, FRAME = 0.008, 0.56  # room on each side of a crate in the doorway; opening at its inner end, for the robot and no crate
JAMB = [(-0.5, 0.42), (-0.25, WIDTH / 2 + JAMB_GAP), (0.5, WIDTH / 2 + JAMB_GAP), (0.5, 0.5), (-0.5, 0.5)]  # its outline on the floor
FLOOR_MU, PAD_MU = 0.25, 2.0
FORCE = 60.0  # N, the most that the base pushes with. One crate needs 39 N, two need 78 N
MOUNT, BASE_HALF, BASE_KG = 0.305, 0.25, 120.0
BAR, BAR_Z = 0.07, 0.78  # handle: how far the upright bar stands in front of the face, and the height of its middle
DOOR_AT, DOOR_HALF, DOOR_BAR_Z = -0.525, (0.02, 0.46, 0.55), 0.97  # door: its middle before that of the doorway, half sizes, height of its handle
DOOR_WAY, DOOR_KG, DOOR_N = 1.0, 20.0, 8.0  # how far it slides, its mass, and its friction in the rail
STEP_S = 0.002


def text(*numbers):
    return " ".join(f"{n:.6g}" for n in numbers)


def build(level, plain=False):
    """The model of a level. It is the same whichever rules are switched off. Plain leaves the finished look out and touches the same."""
    if not PANDA.exists():
        raise FileNotFoundError("the model of the robot is missing. Run: python env/get_robot.py")
    root = ET.parse(PANDA).getroot()
    root.find("compiler").set("meshdir", str(PANDA.parent / "assets"))
    root.find("option").attrib.update(timestep=str(STEP_S), cone="elliptic", impratio="10")
    root.remove(root.find("keyframe"))
    ET.SubElement(ET.SubElement(root, "visual"), "global", offwidth="1280", offheight="720")
    world = root.find("worldbody")
    ET.SubElement(world, "light", pos="3 2 9", dir="0 0 -1", diffuse=".8 .8 .8")
    rub = f"{FLOOR_MU} .005 .0001"
    ET.SubElement(world, "geom", name="floor", type="plane", size="20 20 .1", rgba=".55 .57 .6 1", friction=rub)
    add_rooms(root, world, level, rub)
    add_door(world, level, rub)
    add_crates(world, level, rub)
    add_robot(root, world, rub)
    if not plain:
        dress(root, world, level, {"jamb": JAMB, "frame": FRAME, "width": WIDTH, "height": HEIGHT, "bar_z": BAR_Z, "door": DOOR_HALF, "way": DOOR_WAY, "door_at": DOOR_AT})
    return mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


def add_rooms(root, world, level, rub):
    door = level.places[0]
    beside = {(x + a, y + b) for x, y in level.free for a in (-1, 0, 1) for b in (-1, 0, 1)}
    for x, y in sorted(beside - level.free):
        ET.SubElement(world, "geom", name=f"wall_{x}_{y}", type="box", pos=text(x, y, 0.5), size=".5 .5 .5", rgba=".45 .33 .25 1", friction=rub)
    for x, y in level.places:  # a mark on the floor, drawn only
        ET.SubElement(world, "geom", type="box", pos=text(x, y, 0.001), size=".36 .36 .001", rgba=".2 .7 .3 1", contype="0", conaffinity="0")
    for side in (1, -1):  # the jambs narrow the doorway and guide a crate in from the hall
        corners = " ".join(text(door[0] + a, door[1] + side * b, z) for a, b in JAMB for z in (0, 1))
        ET.SubElement(root.find("asset"), "mesh", name=f"jamb{side}", vertex=corners)
        ET.SubElement(world, "geom", name=f"jamb{side}", type="mesh", mesh=f"jamb{side}", rgba=".7 .5 .2 1", friction=rub)
        ET.SubElement(world, "geom", name=f"frame{side}", type="box", pos=text(door[0] + 0.415, door[1] + side * (FRAME / 2 + 0.1), HEIGHT / 2),
                      size=text(0.085, 0.1, HEIGHT / 2), rgba=".3 .3 .35 1", friction=rub)


def add_door(world, level, rub):
    """A steel door that hangs on a rail on the wall of the hall and slides to one side. Its handle is higher than those of the crates, so that
    they pass each other."""
    x, y = level.places[0]
    door = ET.SubElement(world, "body", name="door", pos=text(x + DOOR_AT, y, DOOR_HALF[2] + 0.01))
    ET.SubElement(door, "joint", name="door", type="slide", axis=f"0 {level.slide} 0", limited="true", range=text(0, DOOR_WAY), frictionloss=text(DOOR_N), damping="5")
    ET.SubElement(door, "geom", name="door", type="box", size=text(*DOOR_HALF), mass=str(DOOR_KG), rgba=".35 .42 .45 1", friction=rub)
    z, front = DOOR_BAR_Z - DOOR_HALF[2] - 0.01, -DOOR_HALF[0]
    for name, pos, size in (("bar", (front - BAR, 0, z), (0.01, 0.02, 0.07)), ("top", (front - BAR / 2, 0, z + 0.06), (BAR / 2, 0.02, 0.01)),
                            ("low", (front - BAR / 2, 0, z - 0.06), (BAR / 2, 0.02, 0.01))):
        ET.SubElement(door, "geom", name=f"door_{name}", type="box", pos=text(*pos), size=text(*size), mass=".05", rgba=".8 .7 .1 1", friction=rub)


def add_crates(world, level, rub):
    """Every crate has a handle on its two faces along x. A robot can pull it there, and the rules say whether it may."""
    half = WIDTH / 2
    for i, (x, y) in enumerate(level.crates):
        crate = ET.SubElement(world, "body", name=f"crate{i}", pos=text(x, y, HEIGHT / 2))
        ET.SubElement(crate, "freejoint")
        ET.SubElement(crate, "geom", name=f"crate{i}", type="box", size=text(half, half, HEIGHT / 2), mass=str(MASS), rgba=".8 .55 .2 1", friction=rub)
        z = BAR_Z - HEIGHT / 2
        for side in (1, -1):
            bar = ("bar", (side * (half + BAR), 0, z), (0.01, 0.02, 0.1))
            arms = [(name, (side * (half + BAR / 2), 0, z + up), (BAR / 2, 0.02, 0.01)) for name, up in (("top", 0.09), ("low", -0.09))]
            for name, pos, size in (bar, *arms):
                ET.SubElement(crate, "geom", name=f"{name}{i}{side}", type="box", pos=text(*pos), size=text(*size), mass=".05", rgba=".1 .3 .8 1", friction=rub)


def add_robot(root, world, rub):
    """The arm of the Panda with its own servos, on a box that slides along x and y and turns. The box cannot tip."""
    arm, motors = world.find("body[@name='link0']"), root.find("actuator")
    world.remove(arm)
    base = ET.SubElement(world, "body", name="base")
    for name, kind, axis, most in (("bx", "slide", "1 0 0", FORCE), ("by", "slide", "0 1 0", FORCE), ("byaw", "hinge", "0 0 1", 20)):
        ET.SubElement(base, "joint", name=name, type=kind, axis=axis, limited="false")
        ET.SubElement(motors, "motor", name=name, joint=name, forcerange=f"-{most} {most}")
    ET.SubElement(base, "geom", name="chassis", type="box", pos="0 0 .155", size=text(BASE_HALF, BASE_HALF, 0.15), mass=str(BASE_KG), rgba=".24 .27 .3 1", friction=rub)
    arm.set("pos", f"0 0 {MOUNT}")
    base.append(arm)
    ET.SubElement(arm.find(".//body[@name='hand']"), "site", name="grip", pos="0 0 .1029", size=".003", rgba="0 0 0 0")
    for i in range(1, 6):
        pad = root.find(f".//default[@class='fingertip_pad_collision_{i}']/geom")
        pad.attrib.update(priority="1", solref=".004 1", friction=f"{PAD_MU} .005 .0001")
    ET.SubElement(base, "camera", name="robot", pos="-.2 0 1.35", xyaxes="0 -1 0 .6 0 .8", fovy="75")  # on the base, behind the arm
    fingers = root.find("actuator/general[@name='actuator8']")  # 2400 N/m in place of 100, so that it holds a bar. Its limit of 100 N stays
    fingers.set("gainprm", f"{0.04 * 2400 / 255} 0 0")
    fingers.set("biasprm", "0 -2400 -10")


def downward(yaw, lean=0.0):
    """Turns the hand so that it points down and the fingers open sideways. Lean, in degrees, tilts the fingertips forward."""
    import numpy as np

    c, s, a = math.cos(yaw), math.sin(yaw), math.radians(lean)
    tilt = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    return np.array([[c, s, 0.0], [s, -c, 0.0], [0.0, 0.0, -1.0]]) @ tilt
