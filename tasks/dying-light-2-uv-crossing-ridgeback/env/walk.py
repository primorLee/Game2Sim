"""Public commands. Targets are serviced every 20 ms. SI units."""

from math import acos, atan2, ceil, hypot, pi, sqrt, isfinite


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


def blend(u):
    return u * u * u * (10 + u * (-15 + 6 * u))


def clip(v, limit):
    return max(-limit, min(limit, float(v)))


class Rover:
    def __init__(self, step, read):
        self._step = step
        self.read = read
        self.goal = tuple(map(float, read()["q"][:7]))
        self.width = 0.08

    def arm(self, point):
        """A wrist setpoint in the arm mount frame, with fingers pointing down."""
        if len(point) != 3 or not all(map(isfinite, point)) or point[0] < 0.2 or point[2] < 0.07:
            raise ValueError("invalid arm target")
        self.goal = tuple(map(float, ik(point)))

    def grip(self, width):
        if not 0 <= width <= 0.080:
            raise ValueError("invalid opening")
        self.width = float(width)

    def command(self, x, y, yaw):
        if not all(map(isfinite, (x, y, yaw))) or hypot(x, y) > 1.21 or abs(yaw) > 1.0:
            raise ValueError("invalid velocity")
        self._step((float(x), float(y), float(yaw), *self.goal, self.width))
        return self.read()

    def wait(self, seconds):
        if not 0 < seconds <= 46:
            raise ValueError("invalid duration")
        for _ in range(ceil(seconds / 0.02)):
            self.command(0.0, 0.0, 0.0)
        return self.read()
