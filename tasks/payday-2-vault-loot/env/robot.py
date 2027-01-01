"""Clearpath Ridgeback with a flange-mounted Franka Panda and Franka Hand.

All lengths are in metres, angles in radians. Coordinates follow the original
NVIDIA asset's three planar drives, seven revolutes and two finger prismatic joints.
"""

from math import acos, atan2, cos, hypot, pi, sin

ROOT = "/World/ridgeback"
JOINTS = (
    "dummy_base_prismatic_x_joint",
    "dummy_base_prismatic_y_joint",
    "dummy_base_revolute_z_joint",
    *(f"panda_joint{i}" for i in range(1, 8)),
    "panda_finger_joint1",
    "panda_finger_joint2",
)
CONTROL_S = 0.010
ARM_X, ARM_Z = 0.300, 0.280
HAND_TO_GRIP = 0.10335
REACH = 0.755
MAX_SPEED = 0.75
FINGER_SPEED = 0.050  # m/s per finger, Panda Hand data sheet
CARRY_Z = 0.93
OPEN, CLOSE = 0.04, 0.0268
# Modified DH geometry in the vertical plane q1 = q3 = q5 = 0.
UPPER, LOWER = hypot(0.316, 0.0825), hypot(0.384, 0.0825)
ALPHA, BETA = atan2(0.0825, 0.316), atan2(0.0825, 0.384)
# Intersection of the Panda workspace used here with the limits authored in
# RidgebackFranka. The USD stops joints four and six at -3 and +3 radians.
LOW = (-2.8973, -1.7628, -2.8973, -3.0, -2.8973, -0.0175, -2.8973)
HIGH = (2.8973, 1.7628, 2.8973, -0.0698, 2.8973, 3.0, 2.8973)


def down(z, reach=REACH):
    """Elbow up, tool pointing down. Reach measured from base_link, not link0."""
    x = reach - ARM_X - 0.088
    h = z - ARM_Z - 0.333 + 0.107 + HAND_TO_GRIP
    delta = acos((x * x + h * h - UPPER**2 - LOWER**2) / (2 * UPPER * LOWER))
    q2 = atan2(x, h) - atan2(LOWER * sin(delta), UPPER + LOWER * cos(delta)) - ALPHA
    q4 = -delta - ALPHA - BETA
    q = (0.0, q2, 0.0, q4, 0.0, q2 - q4, pi / 4)
    if not all(a < v < b for a, v, b in zip(LOW, q, HIGH)):
        raise ValueError("outside Panda joint limits")
    return q


def posture(x, y, yaw, z=CARRY_Z, finger=OPEN, reach=REACH):
    return (x, y, yaw, *down(z, reach), finger, finger)


def stand(x, y, yaw, reach=REACH):
    return x - reach * cos(yaw), y - reach * sin(yaw), yaw
