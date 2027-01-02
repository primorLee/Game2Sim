"""KUKA LBR iiwa and Allegro Hand geometry and analytic planar IK, in SI units."""

from math import acos, atan2, cos, hypot, pi, radians, sin

from env.allegro import DIGIT_JOINTS, OPEN
from env.layout import REACH
from env.rules import value

ARM = tuple(f"iiwa7_joint_{i}" for i in range(1, 8))
JOINTS = ("base_x", "base_y", "base_yaw", "lift", *ARM, *DIGIT_JOINTS)
CONTROL_S = 0.010
ARM_MOUNT = 0.350
LIFT = (0.0, 0.30)
MAX_SPEED = value("max_speed")
MAX_FORCE = 150.0
CARRY_Z = 1.095

# The public KukaAllegro asset is the 7 R800. Use the more conservative
# value on each axis of the 7 R800 and 14 R820 data sheets (see NOTES).
ARM_TORQUE = (176.0, 176.0, 110.0, 110.0, 110.0, 40.0, 40.0)
ARM_SPEED = tuple(map(radians, (85.0, 85.0, 100.0, 75.0, 130.0, 135.0, 135.0)))
ANGLES = tuple(map(radians, (170, 120, 170, 120, 170, 120, 175)))
SHOULDER = 0.340
LINK = 0.400
PITCH = radians(35)
# Intersection of axes 6 and 7 to palm in the palm frame. The
# link 6 origin itself is displaced 60.7 mm along its axis. Palm +X extends along the flange, +Z faces the flexing fingers.
FLANGE = (0.23246214, -0.008760, 0.020412)
HAND_TO_GRIP = (0.03638939, 0.008760, 0.11124663)
GRIP_AXIS = (cos(PITCH), 0.0, -sin(PITCH))
TIP_X = FLANGE[0] * cos(PITCH) - FLANGE[2] * sin(PITCH) - 0.034
TIP_DROP = FLANGE[0] * sin(PITCH) + FLANGE[2] * cos(PITCH) + 0.112


def down(z, lift, reach=REACH):
    """Approach vertically, keeping the palm pitched and both contact planes vertical."""
    x = reach - TIP_X
    h = z - ARM_MOUNT - lift - SHOULDER + TIP_DROP
    distance = hypot(x, h)
    if not 0 <= lift <= LIFT[1] or distance >= 2 * LINK:
        raise ValueError("requested pose outside wrist range")
    elbow = 2 * acos(distance / (2 * LINK))
    shoulder = atan2(x, h) - elbow / 2
    wrist = pi / 2 + PITCH - shoulder - elbow
    q = (0.0, shoulder, 0.0, -elbow, 0.0, wrist, 3 * pi / 4)
    if any(abs(v) >= limit for v, limit in zip(q, ANGLES)):
        raise ValueError("requested pose outside joint limits")
    return q


def posture(x, y, yaw, z=CARRY_Z, finger=OPEN, reach=REACH):
    lift = min(0.29, max(0.0, 0.13 + 0.38 * (z - 0.92)))
    return (x, y, yaw, lift, *down(z, lift, reach), *finger)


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
