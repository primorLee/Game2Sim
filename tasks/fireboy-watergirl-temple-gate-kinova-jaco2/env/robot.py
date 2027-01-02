"""Jaco2 J2N7S300. SI command order, calibrated finger coupling and vertical IK."""

from functools import lru_cache
from math import acos, atan2, cos, hypot, pi, radians, sin, sqrt

from env.layout import REACH
from env.rules import value

JOINTS = (
    "base_x",
    "base_y",
    "base_yaw",
    "lift",
    *(f"j2n7s300_joint_{i}" for i in range(1, 8)),
    *(f"j2n7s300_joint_finger_{i}" for i in range(1, 4)),
    *(f"j2n7s300_joint_finger_tip_{i}" for i in range(1, 4)),
)
HAND = "j2n7s300_link_7"
TIPS = tuple(f"j2n7s300_link_finger_tip_{i}" for i in range(1, 4))
PAD_COUNT = len(TIPS)
BASE_START = 2 * PAD_COUNT
CRATE_COLUMN = BASE_START + 2
BED_START = CRATE_COLUMN + 1
CONTROL_S = 0.010
ARM_MOUNT = 0.350
HAND_TO_GRIP = (0.0, 0.0025, -0.180)
LIFT = (0.0, 0.30)
MAX_SPEED = value("max_speed")
MAX_FORCE = 150.0
CARRY_Z = 1.040
OPEN = 0.080
CLOSE = 0.0484
ARM_SPEED = (radians(36),) * 4 + (radians(48),) * 3
# Leave a 3% solver margin for passive backdrive on collision. The controller
# requests at most 95% of the published 6 and 8 rpm on its motion paths.
DRIVE_SPEED = tuple(0.97 * v for v in ARM_SPEED)
ARM_TORQUE = (12.0,) * 4 + (3.6,) * 3
FINGER_TORQUE = (0.95, 0.48, 0.48, 0.42, 0.42, 0.42)
FINGER_SPEED = 1.0
# USD bounds on joints 2 and 4, tightened where the Gen2 software specifies
# less travel. The USD has continuous axes elsewhere. Use a single turn here.
LOW = tuple(map(radians, (-180, 47, -180, 30, -180, 0, -180)))
HIGH = tuple(map(radians, (180, 313, 180, 329.99, 180, 180, 180)))


def pads(index):
    return slice(index * PAD_COUNT, (index + 1) * PAD_COUNT)


def fingers(gap):
    """One nominal aperture command drives the six revolute servos.

    At 50 mm the three pad faces are parallel. A smaller setpoint loads
    the springs against the object. There is no measurement of the object.
    """
    if not -1e-9 <= gap <= OPEN + 1e-9:
        raise ValueError("finger gap outside the commanded range")
    u = (0.050 - gap) / 0.14
    return (0.85 + u,) * 3 + (0.26 + 0.30 * u,) * 3


def aperture(q):
    return 0.050 - (q[11] - 0.85) * 0.14


def _elbow(wrist, radius, height):
    """Undo the two oblique wrist links and forearm in the shoulder plane.

    Joint 3 stays at zero. Each 60 degree twist contributes to the total
    bend b. Equal and opposite yaw corrections keep link 7 level. The
    shoulder and elbow pin offsets add 1.6 + 11.4 mm of lateral travel.
    """
    a = atan2(0.5 * sin(wrist / 2), cos(wrist / 2))
    b = acos(0.25 + 0.75 * cos(wrist))
    y0, z0 = 0.03703, 0.06414
    side = sqrt(3) * z0 / 2 - y0 / 2
    lateral = 0.013 - (y0 + side) * cos(a)
    forward = sqrt(radius**2 - lateral**2)
    x = forward - (0.2073 + z0) * sin(b) + (y0 * cos(b) - side) * sin(a)
    h = height + (0.2073 + z0) * cos(b) + y0 * sin(b) * sin(a) + (sqrt(3) * y0 + z0) / 2
    return hypot(x, h) - 0.410, x, h, lateral, forward, a, b


@lru_cache(maxsize=8192)
def down(z, lift, reach=REACH):
    """Close the 410 mm upper arm on the elbow-up branch in wrist angle."""
    height = z - HAND_TO_GRIP[2] - ARM_MOUNT - lift - 0.2755
    radius = hypot(reach, HAND_TO_GRIP[1])
    lo, hi = 0.0, pi
    if not 0 <= lift <= LIFT[1] or reach < 0.28:
        raise ValueError("outside the column envelope")
    for _ in range(33):
        q6 = (lo + hi) / 2
        error, x, h, lateral, forward, a, b = _elbow(q6, radius, height)
        if error > 0:
            lo = q6
        else:
            hi = q6
    q1 = atan2(lateral, forward) + atan2(HAND_TO_GRIP[1], reach)
    q2 = atan2(x, -h)
    q = (q1, q2, 0.0, pi + b - q2, -a, q6, q1 - a)
    if abs(error) > 1e-7 or not all(l < v < u for l, v, u in zip(LOW, q, HIGH)):
        raise ValueError("requested pose outside joint limits")
    return q


def posture(x, y, yaw, z=CARRY_Z, finger=OPEN, reach=REACH):
    lift = min(0.298, max(0.0, 0.298 + 0.91 * (z - CARRY_Z)))
    return (x, y, yaw, lift, *down(z, lift, reach), *fingers(finger))


def initial(xy):
    return posture(*xy, 0.0)


def root(robot):
    return f"/World/{robot}"


def drive_limits(x, y):
    """Split radial hardware budgets between the two orthogonal guide motors.

    A rectangular per-axis envelope entirely inside the speed circle prevents
    the diagonal speed bonus of independent x/y caps. Reserve cross-axis
    authority to reject lateral disturbance on straight runs. The small speed
    margin allows for the finite tolerance of the constraint solver.
    """
    theta = round(atan2(abs(y), abs(x)), 3) if hypot(x, y) > 0.02 else pi / 4

    def pair(min_angle, cap):
        a = max(min_angle, min(pi / 2 - min_angle, theta))
        return cap * cos(a), cap * sin(a)

    return pair(0.04, MAX_SPEED - 0.002), pair(0.20, MAX_FORCE)
