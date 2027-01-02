"""Tool with vertical approach. Coordinates relative to the arm mounting face."""

from math import acos, atan2, hypot, pi, sqrt
from . import hand as tool

TCP = tool.TCP
LABEL = "Gen3"
MODEL = "model.json.gz"
PX = 0.103
PZ = 0.412
SHOE = 0
MAX = (105, 105, 105, 105, 52, 52, 52)
SPEED = (1.395, 1.395, 1.395, 1.395, 1.74, 1.74, 1.74)
DEX3 = True


def ik(point):
    """Vertical wrist with joints three and five neutral. SI units.

    Solve the shoulder-elbow triangle using the model's joint centres.
    Use the installed tool centre beyond the gripper flange.
    """
    import numpy as np

    x, y, z = point
    a, b = 0.42076, 0.31436
    side = 0.0248501
    r2 = x * x + y * y - side * side
    if r2 <= 0:
        raise ValueError("inside shoulder")
    r = sqrt(r2)
    h = z + (TCP) + 0.10593 + 0.061525 - 0.28481
    cos_b = (r * r + h * h - a * a - b * b) / (2 * a * b)
    if abs(cos_b) > 1:
        raise ValueError("outside vertical workspace")
    yaw = atan2(y, x) + atan2(side, r)
    bend = acos(cos_b)
    shoulder = atan2(r, h) - atan2(b * sqrt(max(0.0, 1 - cos_b * cos_b)), a + b * cos_b)
    wrist = pi - bend - shoulder
    if abs(shoulder) > 2.24 or bend > 2.57 or abs(wrist) > 2.09 or abs(yaw) > 2.95:
        raise ValueError("joint limit")
    return np.array([-yaw, shoulder, 0.0, bend, 0.0, wrist, -yaw])


def use_parallel():
    """Single-process ablation. Call before loading the rig or motion adapter."""
    import sys

    if set(sys.modules).intersection(
        ("env.robot", "env.skills", "env.stage", "env.physics", "env.record", "cameras")
    ):
        raise RuntimeError("choose a tool in a fresh process")
    global DEX3, TCP
    DEX3 = False
    TCP = 0.1034
