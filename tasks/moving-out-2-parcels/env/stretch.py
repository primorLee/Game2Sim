"""Load Hello Robot's RE1V0 URDF and add a force-limited planar drive model."""

from functools import lru_cache
from importlib.util import find_spec
from math import ceil, cos, isfinite, pi, sin
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

import pybullet as p

from env.layout import BASE_Y
from env.rules import HZ

DT = 1 / HZ
BASE_Z = 0.0035
PAD_X = -0.0214
PALM_REACH = 0.3504
WHEEL_RADIUS = 0.0508
TREAD_HALF = 0.17035
LIFT = 0.16
OPEN = 0.42
CLOSED = 0.19
SLIDES = ("joint_arm_l3", "joint_arm_l2", "joint_arm_l1", "joint_arm_l0")
GRIP = ("joint_gripper_finger_left", "joint_gripper_finger_right")
WHEELS = ("joint_right_wheel", "joint_left_wheel")
NAMES = (
    "odom_x",
    "odom_y",
    "odom_yaw",
    *WHEELS,
    "joint_lift",
    *SLIDES,
    "joint_wrist_yaw",
    "joint_head_pan",
    "joint_head_tilt",
    *GRIP,
)
LIMITS = (95.0, 95.0, 24.0, 1.2, 1.2, 90.0, 30.0, 30.0, 30.0, 30.0, 3.0, 0.9, 0.9, 0.85, 0.85)


def description():
    package = find_spec("stretch_urdf")
    if package is None:
        raise ImportError("Install hello-robot-stretch-urdf==0.1.2 as shown in the README")
    folder = Path(next(iter(package.submodule_search_locations))) / "RE1V0"
    return folder / "stretch_description_RE1V0_tool_stretch_gripper.urdf"


@lru_cache(maxsize=1)
def model():
    path = description()
    tree = ET.parse(path)
    robot = tree.getroot()
    # Avoid PyBullet's default mass of 1 kg for each empty optical frame.
    # Graphics load directly from the unchanged source URDF in view/stretch.py.
    for link in robot.findall("link"):
        # The published collision envelopes extend beyond the rubber pads.
        # Build convex collision hulls from the vendor visual meshes on these four links.
        if link.get("name").startswith("link_gripper_finger"):
            actual = link.find("visual/geometry/mesh")
            link.find("collision/geometry/mesh").set("filename", actual.get("filename"))
        for visual in link.findall("visual"):
            link.remove(visual)
        if link.find("inertial") is None:
            link.append(
                ET.fromstring(
                    '<inertial><mass value="0"/><inertia ixx="0" ixy="0" ixz="0" iyy="0" iyz="0" izz="0"/></inertial>'
                )
            )
    for mesh in robot.findall("link/collision/geometry/mesh"):
        mesh.set("filename", (path.parent / mesh.get("filename")).resolve().as_posix())
    # Constrain the base to the ground plane. This adds no links to the hand.
    for name in ("world", "slide_x", "slide_y"):
        robot.append(
            ET.fromstring(
                f'<link name="{name}"><inertial><mass value=".01"/><inertia ixx=".001" ixy="0" ixz="0" iyy=".001" iyz="0" izz=".001"/></inertial></link>'
            )
        )
    for name, parent, child, axis in (
        ("odom_x", "world", "slide_x", "1 0 0"),
        ("odom_y", "slide_x", "slide_y", "0 1 0"),
        ("odom_yaw", "slide_y", "base_link", "0 0 1"),
    ):
        angle = child == "base_link"
        robot.append(
            ET.fromstring(
                f'<joint name="{name}" type="{"revolute" if angle else "prismatic"}"><parent link="{parent}"/><child link="{child}"/><axis xyz="{axis}"/><origin xyz="0 0 {BASE_Z if angle else 0}"/><limit lower="-4" upper="4" effort="100" velocity="1.2"/></joint>'
            )
        )
    return ET.tostring(robot, encoding="utf-8", xml_declaration=True)


class Stretch:
    def __init__(self, b, x, y=BASE_Y):
        self.b = b
        with TemporaryDirectory() as folder:
            file = Path(folder) / "re1.urdf"
            file.write_bytes(model())
            self.uid = r = b.loadURDF(str(file), useFixedBase=True, flags=0)
        links = [b.getJointInfo(r, j) for j in range(b.getNumJoints(r))]
        self.joint = {k[1].decode(): k[0] for k in links}
        self.link = {k[12].decode(): k[0] for k in links}
        self.indices = [self.joint[k] for k in NAMES]
        self.sides = []
        for side in ("left", "right"):
            links = {self.link["link_gripper_" + part + "_" + side] for part in ("finger", "fingertip")}
            self.sides.append(links)
            for link in links:
                b.changeDynamics(r, link, lateralFriction=1.25, frictionAnchor=1, spinningFriction=0.005)
        self.targets = dict(
            zip(NAMES, [x, y, 0.0, 0.0, 0.0, LIFT, *([0.014] * 4), 0.0, -1.57, -0.98, OPEN, OPEN])
        )
        for key, v in self.targets.items():
            b.resetJointState(r, self.joint[key], v)
        self.command()

    def command(self):
        self.b.setJointMotorControlArray(
            self.uid,
            self.indices,
            p.POSITION_CONTROL,
            targetPositions=[self.targets[k] for k in NAMES],
            forces=LIMITS,
            positionGains=[0.16] * 13 + [0.095] * 2,
            velocityGains=[1.0] * len(NAMES),
        )

    def link_pose(self, name):
        return self.b.getLinkState(self.uid, self.link[name], computeForwardKinematics=True)[4:6]

    def tip(self):
        return self.link_pose("link_grasp_center")[0]

    def grip(self, body):
        touched = {c[3] for c in self.b.getContactPoints(self.uid, body) if c[9] > 0.002}
        return all(touched & links for links in self.sides)

    def wait(self, duration):
        for _ in range(round(duration / DT)):
            yield

    def interpolate(self, desired, speed):
        starts = {k: self.targets[k] for k in desired}
        n = max(48, ceil(max(abs(starts[k] - x) for k, x in desired.items()) * 1.5 / speed / DT))
        for k in range(1, n + 1):
            u = k / n
            t = u * u * (3 - 2 * u)
            for a, x in desired.items():
                self.targets[a] = starts[a] + (x - starts[a]) * t
            self.command()
            yield
        yield from self.wait(0.18)

    def lift(self, z):
        if not 0 <= z <= 1.1:
            raise ValueError("lift")
        yield from self.interpolate({"joint_lift": z}, 0.145)

    def reach(self, length):
        if not 0 <= length <= 0.52:
            raise ValueError("reach")
        yield from self.interpolate(dict.fromkeys(SLIDES, length / 4), 0.055)

    def fingers(self, angle):
        if not 0.0 <= angle <= 0.5:
            raise ValueError("fingers")
        yield from self.interpolate(dict.fromkeys(GRIP, angle), 0.68)


def smooth(distance, speed, accel):
    """Trapezoidal speeds with bounded acceleration and a precise endpoint."""
    length = abs(distance)
    if length == 0:
        return
    ramp = min(speed / accel, (length / accel) ** 0.5)
    duration = length / (ramp * accel) + ramp
    n = ceil(duration / DT)
    for k in range(1, n + 1):
        t = duration * k / n
        if t < ramp:
            x = 0.5 * accel * t * t
        elif t > duration - ramp:
            x = length - 0.5 * accel * (duration - t) ** 2
        else:
            x = ramp * accel * (t - ramp / 2)
        yield x if distance > 0 else -x


def base_step(arm, length, turn):
    """Forward/back motion or a turn in place. No sideways command."""
    state = arm.targets.copy()
    x, y, a = (state[k] for k in NAMES[:3])
    if (
        abs(turn) > pi
        or abs(length) > 3.5
        or not all(map(isfinite, (length, turn)))
        or (length and turn)
    ):
        raise ValueError("Use drive(m) or turn(rad) separately within the route limits")
    if (
        not -2.05 <= x + length * cos(a) <= 1.90
        or not -0.74 <= y + length * sin(a) <= 1.89
        or abs(a + turn) > pi + 0.001
    ):
        raise ValueError("Outside the dock or yaw limit")
    for change in smooth(turn, 0.65, 1.2) if turn else smooth(length, 0.30, 0.48):
        ds = 0 if turn else change
        da = change if turn else 0
        arm.targets["odom_x"] = x + ds * cos(a)
        arm.targets["odom_y"] = y + ds * sin(a)
        arm.targets["odom_yaw"] = a + da
        for j, sign in zip(WHEELS, (1, -1)):
            arm.targets[j] = state[j] + (ds + sign * TREAD_HALF * da) / WHEEL_RADIUS
        arm.command()
        yield
    yield from arm.wait(0.18)
