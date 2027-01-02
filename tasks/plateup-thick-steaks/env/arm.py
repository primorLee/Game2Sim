"""The arm of the robot: the Kinova Gen3 with a Robotiq 2F-85 gripper, as the published Stanford TidyBot has it.

The folders of the other two robots differ from this one in this file. All models are published in MuJoCo Menagerie.
"""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

DOWNLOADS = Path(__file__).resolve().parents[1] / "downloads"
BASE = ARM = DOWNLOADS / "stanford_tidybot" / "tidybot.xml"
JOINTS = [f"joint_{i}" for i in range(1, 8)]
HOME = [0.0, 0.262, math.pi, -2.269, 0.0, 0.96, math.pi / 2]  # the home pose of the model. The search for joint angles starts again from here
CARRY, LEAN = (0.42, 0.95), 40  # the hand in front of the middle of the base, the height of the fingertips, and their lean in degrees
REST = (1, 0, 1, 0, 1, 0, 0)  # the joints that the search keeps near HOME, so that the elbow stays in the middle plane
GRIP = 2.0  # times the force of the published model, which holds a handle with 45 N. By its manual the gripper presses with 20 to 235 N
GRIP_S = 0.57  # from open to shut: 85 mm at 150 mm/s, the highest speed of the gripper. Without a limit the fingers knock a steak out of its dish
GRASP = 0.0  # the fingers hold the handle of a dish so far beyond its middle
FINGERS = ("right_driver_joint",)  # the joints that tell when the gripper has closed
OPEN = {}  # the fingers start open
SETTLE_S = 0.2  # how long the arm needs to come to rest after a motion
ARM_NM = {"large": 54, "small": 34}  # N m: the peak torque of the joints, from the manual of the arm


def motor(grip):
    return grip


def robot():
    root = ET.parse(BASE).getroot()
    for size, most in ARM_NM.items():
        root.find(f".//default[@class='{size}_actuator']/position").set("forcerange", f"{-most} {most}")
    gripper = root.find("actuator/general[@name='fingers_actuator']")
    for field in ("gainprm", "biasprm", "forcerange"):
        gripper.set(field, " ".join(f"{GRIP * float(n):.9g}" for n in gripper.get(field).split()))
    return root
