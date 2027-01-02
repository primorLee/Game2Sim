"""Public commands. Targets are serviced every 20 ms. SI units."""

from . import hand as tool
from math import acos, atan2, ceil, hypot, pi, sqrt, isfinite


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
    h = z + (tool.TCP if tool.DEX3 else 0.1034) + 0.10593 + 0.061525 - 0.28481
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
        self._angles = None
        self._yaw = 0.0

    def wrist(self, radians):
        """Yaw offset for subsequent downward arm targets. Command to advance time."""
        if not -pi / 2 <= radians <= pi / 2:
            raise ValueError("wrist offset")
        self._yaw = float(radians)

    def arm(self, point):
        """A wrist setpoint in the arm mount frame, with fingers pointing down."""
        if len(point) != 3 or not all(map(isfinite, point)) or point[0] < 0.2 or point[2] < 0.07:
            raise ValueError("invalid arm target")
        q = ik(point)
        if self._yaw:
            q[6] += self._yaw
        self.goal = tuple(map(float, q))

    def grip(self, width):
        if not 0 <= width <= 0.080:
            raise ValueError("invalid opening")
        self.width = float(width)
        self._angles = None

    def fingers(self, positions):
        """Set seven individual angle targets in radians. Advance via command or wait."""
        self._angles = tool.check(positions)

    def tool_target(self):
        if not tool.DEX3:
            return (self.width,)
        return self._angles if self._angles is not None else tool.targets(self.width)

    def command(self, x, y, yaw):
        if not all(map(isfinite, (x, y, yaw))) or hypot(x, y) > 1.21 or abs(yaw) > 1.0:
            raise ValueError("invalid velocity")
        self._step((float(x), float(y), float(yaw), *self.goal, *self.tool_target()))
        return self.read()

    def wait(self, seconds):
        if not 0 < seconds <= 46:
            raise ValueError("invalid duration")
        for _ in range(ceil(seconds / 0.02)):
            self.command(0.0, 0.0, 0.0)
        return self.read()
