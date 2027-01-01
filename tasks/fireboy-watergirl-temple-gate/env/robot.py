"""Panda geometry, SI joint order and vertical straight-line IK. No simulator dependencies."""

from math import acos, atan2, cos, hypot, pi, sin

from env.layout import REACH
from env.rules import value

JOINTS = (
    "base_x",
    "base_y",
    "base_yaw",
    "lift",
    *(f"panda_joint{i}" for i in range(1, 8)),
    "panda_finger_joint1",
    "panda_finger_joint2",
)
CONTROL_S = 0.010
ARM_MOUNT = 0.350
HAND_TO_GRIP = 0.1034
LIFT = (0.0, 0.30)
MAX_SPEED = value("max_speed")
MAX_FORCE = 150.0
CARRY_Z = 1.095
OPEN = 0.04
CLOSE = 0.010
# Panda MDH elbow offsets folded into effective link lengths for q1=q3=q5=0.
UPPER = hypot(0.316, 0.0825)
LOWER = hypot(0.384, 0.0825)
ALPHA = atan2(0.0825, 0.316)
BETA = atan2(0.0825, 0.384)
LOW = (-2.8973, -1.7628, -2.8973, -3.0718, -2.8973, -0.0175, -2.8973)
HIGH = (2.8973, 1.7628, 2.8973, -0.0698, 2.8973, 3.7525, 2.8973)


def down(z, lift, reach=REACH):
    """Elbow-up solution. Fingers oppose across the specimen, the tool axis is vertical."""
    x = reach - 0.088
    h = z - ARM_MOUNT - lift - 0.333 + 0.107 + HAND_TO_GRIP
    delta = acos((x * x + h * h - UPPER**2 - LOWER**2) / (2 * UPPER * LOWER))
    q2 = atan2(x, h) - atan2(LOWER * sin(delta), UPPER + LOWER * cos(delta)) - ALPHA
    q4 = -delta - ALPHA - BETA
    q = (0.0, q2, 0.0, q4, 0.0, q2 - q4, pi / 4)
    if not all(a < v < b for a, v, b in zip(LOW, q, HIGH)) or not 0 <= lift <= LIFT[1]:
        raise ValueError("requested pose outside joint limits")
    return q


def posture(x, y, yaw, z=CARRY_Z, finger=OPEN, reach=REACH):
    lift = min(0.29, max(0.0, 0.18 + 0.40 * (z - 0.92)))
    return (x, y, yaw, lift, *down(z, lift, reach), finger, finger)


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
