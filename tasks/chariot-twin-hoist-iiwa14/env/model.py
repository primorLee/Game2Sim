"""Tool with vertical approach. Coordinates relative to the arm mounting face."""

from math import acos, atan2, hypot, pi, sqrt

TCP = 0.1034
LABEL = "iiwa 14"
MODEL = "model.json.gz"
PX = 0.068
PZ = 0.412
SHOE = 0
MAX = (125, 125, 100, 100, 60, 30, 30)
SPEED = (1.4835299, 1.4835299, 1.7453292, 1.3089969, 2.268928, 2.3561945, 2.3561945)
DEX3 = False


def ik(point):
    """Vertical wrist with joints three and five neutral. SI units.

    Solve the shoulder-elbow triangle using the model's joint centres.
    The tool target lies 103.4 mm past the nominal gripper flange.
    """
    import numpy as np

    x, y, z = point
    a, b = 0.420, 0.400
    side = 0.0
    r2 = x * x + y * y - side * side
    if r2 <= 0:
        raise ValueError("inside shoulder")
    r = sqrt(r2)
    h = z + 0.1034 + 0.081 + 0.045 - 0.360
    cos_b = (r * r + h * h - a * a - b * b) / (2 * a * b)
    if abs(cos_b) > 1:
        raise ValueError("outside vertical workspace")
    yaw = atan2(y, x) + atan2(side, r)
    bend = acos(cos_b)
    shoulder = atan2(r, h) - atan2(b * sqrt(max(0.0, 1 - cos_b * cos_b)), a + b * cos_b)
    wrist = pi - bend - shoulder
    if (
        abs(shoulder) > 2.0944
        or bend > 2.0944
        or abs(wrist) > 2.0944
        or abs(yaw) > 2.95
    ):
        raise ValueError("joint limit")
    return np.array([yaw, shoulder, 0.0, -bend, 0.0, wrist, yaw])
