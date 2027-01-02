"""The arm of the robot: a UR5e with a Robotiq 2F-85 gripper, on the base of the Stanford TidyBot, where the TidyBot has its Kinova arm.

Both models are published in MuJoCo Menagerie, and the gripper is the one of the TidyBot. Everything that differs from the TidyBot of
tasks/plateup-thick-steaks is in this file.
"""

import xml.etree.ElementTree as ET
from pathlib import Path

DOWNLOADS = Path(__file__).resolve().parents[1] / "downloads"
BASE, ARM = DOWNLOADS / "stanford_tidybot" / "tidybot.xml", DOWNLOADS / "universal_robots_ur5e" / "ur5e.xml"
STAND = (0.0, 0.0, 0.335)  # where the arm stands on the plate of the base
JOINTS = ["shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint", "wrist_1_joint", "wrist_2_joint", "wrist_3_joint"]
HOME = [0.51, -1.12, -1.54, -1.42, 1.25, 1.97]  # the hand drawn in, over the height of the counter. The search for joint angles starts again from here
CARRY, LEAN = (0.42, 0.95), 40  # the hand in front of the middle of the base, the height of the fingertips, and their lean in degrees
REST = (0, 0, 0, 0, 0, 0)  # six joints have no play left
FINGERTIP = 0.12003  # from the gripper to the middle between the fingertips, as in the model of the TidyBot
GRIP = 2.0  # times the force of the published model, which holds a handle with 45 N. By its manual the gripper presses with 20 to 235 N
GRIP_S = 0.57  # from open to shut: 85 mm at 150 mm/s, the highest speed of the gripper. Without a limit the fingers knock a steak out of its dish
GRASP = 0.0  # the fingers hold the handle of a dish so far beyond its middle
FINGERS = ("right_driver_joint",)  # the joints that tell when the gripper has closed
OPEN = {}  # the fingers start open
SETTLE_S = 1.0  # how long the arm needs to come to rest after a motion


def motor(grip):
    return grip


def robot():
    root, arm = ET.parse(BASE).getroot(), ET.parse(ARM).getroot()
    base = root.find("worldbody/body[@name='base_link']")
    gripper = base.find(".//body[@name='base']")
    base.remove(base.find("body"))
    take_out(root, "default", lambda child: child.get("class") == "gen3")
    take_out(root, "asset", lambda child: child.get("file", "").startswith("gen3/"))
    take_out(root, "actuator", lambda child: child.get("name", "").startswith("joint_") and child.get("name") not in ("joint_x", "joint_y", "joint_th"))
    fingers = root.find("actuator/general[@name='fingers_actuator']")
    root.find("actuator").remove(fingers)
    for field in ("gainprm", "biasprm", "forcerange"):
        fingers.set(field, " ".join(f"{GRIP * float(n):.9g}" for n in fingers.get(field).split()))
    add(root, arm, "arm/")
    root.find("actuator").append(fingers)  # the gripper comes last, after the joints of the arm
    link = arm.find("worldbody/body")
    link.attrib.update(name="arm_base", pos=" ".join(map(str, STAND)))  # the gripper has a part called "base" too
    base.append(link)
    flange = link.find(".//body[@name='wrist_3_link']")
    gripper.attrib.update(pos="0 0.1038 0", quat="-1 1 0 0")  # at the flange of the arm, behind its coupling
    flange.append(gripper)
    ET.SubElement(gripper, "site", name="pinch_site", pos=f"0 0 {FINGERTIP}", quat="1 0 0 1")  # x is the way the fingers open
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
