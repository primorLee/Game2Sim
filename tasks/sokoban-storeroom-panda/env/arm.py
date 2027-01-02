"""The arm of the robot: a Franka Panda with its own gripper, on the base of the Stanford TidyBot, where the TidyBot has its Kinova arm.

Both models are published in MuJoCo Menagerie. What differs from the TidyBot of tasks/sokoban-storeroom is in
this file, and env/robot.py moves the command of the gripper at the speed of these fingers.
"""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

DOWNLOADS = Path(__file__).resolve().parents[1] / "downloads"
BASE, ARM = DOWNLOADS / "stanford_tidybot" / "tidybot.xml", DOWNLOADS / "franka_emika_panda" / "panda.xml"
STAND = (-0.1, 0.0, 0.335)  # where the arm stands on the plate of the base. In the middle it could not fold far enough to push
JOINTS = [f"joint{i}" for i in range(1, 8)]
HOME = [0.0, 0.22, 0.0, -2.69, 0.0, 3.61, math.pi / 4]  # the arm ready to push. The search for joint angles starts again from here
CARRY, LEAN = (0.42, 0.5), 40  # the hand in front of the middle of the base, the height of the fingertips, and their lean in degrees
REST = (1, 0, 1, 0, 1, 0, 0)  # the joints that the search keeps near HOME, so that the elbow stays in the middle plane
FINGERTIP = 0.1  # from the hand to the middle between the fingertips
TIP = 0.433  # the fingertips in front of the middle of the base while it pushes. From 0.45 m on they would graze the open door
GRIP_N, GRIP_KP = 100.0, 5000.0  # the published limit of the gripper, 50 N a finger, and the stiffness that reaches it on a bar
GRIP_S = 0.8  # from open to shut: 4 cm for each finger at 5 cm/s, the speed in the manual of the hand. Without a limit the light fingers hit a bar with more than 2000 N
OPEN = {"finger_joint1": 0.04, "finger_joint2": 0.04}  # the fingers at the start
SETTLE_S = 0.2  # how long the arm needs to come to rest after a motion


def motor(grip):
    """The gripper counts the other way round than ours: 0 is shut, 255 is open."""
    return 255.0 - grip


def robot():
    root, arm = ET.parse(BASE).getroot(), ET.parse(ARM).getroot()
    base = root.find("worldbody/body[@name='base_link']")
    base.remove(base.find("body"))
    take_out(root, "default", lambda child: child.get("class") in ("gen3", "2f85"))
    take_out(root, "asset", lambda child: child.get("file", "").startswith(("gen3/", "2f85/")))
    take_out(root, "actuator", lambda child: child.get("name") not in ("joint_x", "joint_y", "joint_th"))
    for section in ("contact", "tendon", "equality"):
        root.remove(root.find(section))
    add(root, arm, "arm/")
    link = arm.find("worldbody/body")
    link.set("pos", " ".join(map(str, STAND)))
    base.append(link)
    hand = link.find(".//body[@name='hand']")
    ET.SubElement(hand, "site", name="pinch_site", pos=f"0 0 {FINGERTIP}", quat="1 0 0 -1")  # x is the way the fingers open
    gripper = root.find("actuator/general[@name='actuator8']")  # as published it holds a bar of 4 cm with 1 N, because its spring is weak
    gripper.attrib.update(gainprm=f"{GRIP_KP * 0.04 / 255:.9g} 0 0", biasprm=f"0 {-GRIP_KP:g} {-GRIP_KP / 50:g}", forcerange=f"{-GRIP_N:g} {GRIP_N:g}")
    return root


def add(root, arm, prefix):
    """Puts the parts of one model into another. Its materials and meshes get a prefix, because both models have a "black"."""
    for asset in arm.iter("asset"):
        for part in asset:
            if part.tag == "mesh":
                part.set("name", prefix + (part.get("name") or Path(part.get("file")).stem))
                part.set("file", str(ARM.parent / "assets" / part.get("file")))
            else:
                part.set("name", prefix + part.get("name"))
    for shape in arm.find("worldbody").iter("geom"):
        for key in ("mesh", "material"):
            if shape.get(key):
                shape.set(key, prefix + shape.get(key))
    for section in ("default", "asset", "contact", "tendon", "equality", "actuator"):
        if arm.find(section) is not None:
            here = root.find(section)
            here = ET.SubElement(root, section) if here is None else here
            here.extend(list(arm.find(section)))


def take_out(root, section, unwanted):
    part = root.find(section)
    for child in [child for child in part if unwanted(child)]:
        part.remove(child)
