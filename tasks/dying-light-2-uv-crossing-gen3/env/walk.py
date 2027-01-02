"""Public commands. Targets are serviced every 20 ms. SI units."""

from math import acos, atan2, ceil, hypot, pi, sqrt, isfinite


def ik(point):
    """Vertical wrist with joints three and five neutral. SI units.

    Solve the shoulder-elbow triangle using the model's joint centres.
    The tool target lies 103.4 mm past the nominal gripper flange.
    """
    import numpy as np

    x, y, z = point
    a, b = 0.42076, 0.31436
    side = 0.0248501
    r2 = x * x + y * y - side * side
    if r2 <= 0:
        raise ValueError("inside shoulder")
    r = sqrt(r2)
    h = z + 0.1034 + 0.10593 + 0.061525 - 0.28481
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
