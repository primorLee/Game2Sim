"""Tool with vertical approach. Coordinates relative to the arm mounting face."""

from math import acos, atan2, hypot, pi, sqrt

TCP = 0.1034
LABEL = "Panda"
MODEL = "panda.json.gz"
PX = 0.103
PZ = 0.412
SHOE = -0.04
MAX = (87, 87, 87, 87, 12, 12, 12)
SPEED = (2.175, 2.175, 2.175, 2.175, 2.61, 2.61, 2.61)
DEX3 = False


def ik(point):
    """Vertical tool pose, opposing pads along world Y. Branch q3=q5=0."""
    import numpy as np

    x, y, z = point
    r, h = hypot(x, y) - 0.088, z + 0.1034 + 0.107 - 0.333
    a, b = hypot(0.316, 0.0825), hypot(0.384, 0.0825)
    cos_b = (r * r + h * h - a * a - b * b) / (2 * a * b)
    if abs(cos_b) > 1:
        raise ValueError("outside vertical workspace")
    yaw = atan2(y, x)
    bend = acos(cos_b)
    q2 = (
        atan2(r, h)
        - atan2(0.0825, 0.316)
        - atan2(b * sqrt(max(0, 1 - cos_b * cos_b)), a + b * cos_b)
    )
    q4 = -bend - atan2(0.0825, 0.316) - atan2(0.0825, 0.384)
    q = np.array([yaw, q2, 0.0, q4, 0.0, q2 - q4, yaw + pi / 4])
    if (
        not -1.7628 < q2 < 1.7628
        or not -3.0718 < q4 < -0.0698
        or not -0.0175 < q[5] < 3.7525
        or max(abs(yaw), abs(q[6])) > 2.8973
    ):
        raise ValueError("joint limit")
    return q
