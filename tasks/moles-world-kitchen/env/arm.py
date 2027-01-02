"""The robot: a Stanford TidyBot from MuJoCo Menagerie, and where the joints of its arm go for a place of the hand.

The TidyBot is a base that drives in all directions, a Kinova Gen3 arm with seven joints, and a Robotiq 2F-85 gripper.
Its arm stays in one upright plane in front of the base, so the joints follow from one triangle and no search is
needed. The same place always gives the same joints.
"""

import math
import re
from pathlib import Path

FILES = Path(__file__).resolve().parent / "tidybot"
SHOULDER, UPPER, FORE, TIP = .6198, .42076, .31436, .28746  # m: height of the shoulder, its distance to the elbow, on to the wrist, on to between the finger pads
LIMITS = (2.24, 2.57, 2.09)  # rad to both sides, of the shoulder, the elbow and the wrist
JOINTS = tuple(f"joint_{k}" for k in range(1, 8))
MOTORS = JOINTS  # the motor of each joint has its name
FINGERS = "fingers_actuator"
PADS = r"(left|right)_pad\d"  # the shapes that may touch what the hand takes


def fingers(close):
    """What the motor of the gripper is told. 0 is open, and 255 is closed."""
    return 255 if close else 0


def joints(far, high, pitch):
    """Joint angles for finger pads `far` m in front of the middle of the base and `high` m above the ground.

    `pitch` is the angle between the gripper and straight up: at a right angle it points forward, at pi it points down.
    The fingers close from the left and the right, and the elbow points up.
    """
    x, z = far - TIP * math.sin(pitch), high - TIP * math.cos(pitch) - SHOULDER  # the wrist, seen from the shoulder
    d = math.hypot(x, z)
    if not UPPER - FORE < d < UPPER + FORE:
        raise ValueError(f"the arm cannot reach {far:.2f} m out at a height of {high:.2f} m")
    upper = math.atan2(x, z) - math.acos((UPPER**2 + d**2 - FORE**2) / (2 * UPPER * d))
    bend = math.pi - math.acos((UPPER**2 + FORE**2 - d**2) / (2 * UPPER * FORE))
    wrist = upper + bend - pitch
    for name, angle, most in zip(("shoulder", "elbow", "wrist"), (upper, bend, wrist), LIMITS):
        if abs(angle) > most:
            raise ValueError(f"the {name} would have to turn to {angle:.2f} rad")
    return 0.0, upper, math.pi, -bend, 0.0, wrist, math.pi / 2


def Follow():
    """This arm needs no memory of its last place, see above. The arms of the other robots do."""
    return joints


def parts():
    """The pieces of the published model that belong into the scene. Its base is called `base` here, and its gripper `gripper`."""
    text = (FILES / "tidybot.xml").read_text(encoding="utf-8")
    for a, b in (('body name="base"', 'body name="gripper"'), ('body1="base"', 'body1="gripper"'), ('body name="base_link"', 'body name="base"'),
                 ("joint_x", "x"), ("joint_y", "y"), ("joint_th", "yaw")):
        text = text.replace(a, b)
    text = re.sub(r'(material|material name)="(?:2f85/)?(\w+)"', lambda m: f'{m[1]}="bot_{"grip_" if "2f85/" in m[0] else ""}{m[2]}"', text)
    text = text.replace('group="2" rgba="0.75294 0.75294 0.75294 1"', 'group="2" material="bot_arm"')
    cut = lambda tag: text[text.index(f"<{tag}>") + len(tag) + 2:text.rindex(f"</{tag}>")]
    start = text.index("<default>") + 9
    defaults = text[start:text.index("  </default>\n\n  <asset>")]
    body = cut("worldbody")
    first = body.index('<body name="gen3/base_link"')
    body = body[:first] + re.sub(r'<body name="([\w/]+)"', r'<body name="\1" gravcomp="1"', body[first:])  # the real arm carries its own weight
    actuators = "".join(line for line in cut("actuator").splitlines(True) if not re.search(r'name="(x|y|yaw)"', line))
    meshes = "".join(line for line in cut("asset").splitlines(True) if "<material" not in line)
    return {"defaults": defaults, "meshes": meshes, "body": body, "contact": cut("contact"), "tendon": cut("tendon"), "equality": cut("equality"), "actuators": actuators}


def build(scene, files):
    """The simulator model from the text of the scene, which has the robot in it already."""
    import mujoco
    return mujoco.MjModel.from_xml_string(scene, files)


MATERIALS = {"bot_black": ".11 .11 .10 1", "bot_gray": ".63 .65 .65 1", "bot_dark_gray": ".35 .38 .37 1", "bot_arm": ".75 .75 .75 1",
             "bot_metal": ".58 .58 .58 1", "bot_silicone": ".19 .19 .19 1", "bot_grip_gray": ".46 .46 .46 1", "bot_grip_black": ".15 .15 .15 1"}


def materials():
    """The colors of the published model, for a scene without the real look."""
    return "".join(f'<material name="{name}" rgba="{rgba}"/>' for name, rgba in MATERIALS.items())


def meshes(xml):
    """The mesh files of the robot that a scene names, as bytes, so that a path with any letters works."""
    return {name: (FILES / name).read_bytes() for name in set(re.findall(r'file="([\w.]+)"', xml)) if (FILES / name).exists()}
