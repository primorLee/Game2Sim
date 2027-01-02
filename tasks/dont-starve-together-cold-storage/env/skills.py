"""Operators see only coordinates, proprioception and finger touch.

All calls consume simulated time. No skill writes a body transform, chooses an
ingredient, infers storage priorities, or reports whether the game awarded credit.
"""

from math import acos, atan2, ceil, hypot, pi, sqrt
from .rules import DT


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


class Motion:
    """Three policy primitives. Fixed tool orientation, metres, seconds and newtons."""

    def __init__(self, step, sense, mark, dt=DT):
        self.dt = dt
        self._step = step
        self.read = sense
        self._mark = mark
        self._jaw = 0.080
        self._force = 6.0
        self._prev = self.read()["q"][:7].copy()
        self._target = None

    def _drive(self, q):
        self._step(q, (q - self._prev) / self.dt, self._jaw, self._force)
        self._prev = q

    def _hold(self, seconds):
        for _ in range(ceil(seconds / self.dt)):
            self._drive(self._prev)

    def ready(self):
        import numpy as np

        self._mark("home")
        self._target = np.array([0.45, 0.0, 0.165])
        home = self._prev.copy()
        delta = ik(self._target) - home
        n = round(1.4 / self.dt)
        for u in range(1, n + 1):
            self._drive(home + blend(u / n) * delta)
        self._hold(0.2)

    def wait(self, seconds):
        if not 0 < seconds <= 75:
            raise ValueError("wait seconds must be in (0,75]")
        self._mark("wait", seconds=float(seconds))
        self._hold(seconds)
        return self.read()

    def grip(self, width, force=6.0, duration=0.32):
        if not (0 <= width <= 0.080 and 0 < force <= 10 and 0.02 <= duration <= 2):
            raise ValueError("invalid gripper stroke, per-finger limit or time")
        self._mark("grip", width=float(width), force=float(force), duration=float(duration))
        self._force = float(force)
        # Slew the requested jaw opening to avoid an impulsive contact.
        old = self._jaw
        n = ceil(duration / self.dt)
        for k in range(1, n + 1):
            self._jaw = old + (width - old) * blend(min(1.0, k / (n * 0.72)))
            self._drive(self._prev)
        return self.read()

    def move_to(self, xyz, speed=0.48, stop_n=None):
        import numpy as np

        target = np.asarray(xyz, dtype=float)
        if (
            target.shape != (3,)
            or not np.isfinite(target).all()
            or not 0.001 <= speed <= 0.52
            or not 0.015 <= target[2] <= 0.35
            or not 0.2 <= target[0] <= 0.68
            or abs(target[1]) > 0.38
            or (stop_n is not None and not 0.1 <= stop_n <= 20)
        ):
            raise ValueError("invalid waypoint, speed or contact limit")
        delta = target - self._target
        dist = float(np.linalg.norm(delta))
        samples = [ik(self._target + delta * blend(k / 20)) for k in range(21)]
        dq = 20 * np.max(np.abs(np.diff(samples, axis=0)))
        duration = max(1.875 * dist / speed, sqrt(5.78 * dist / 3.5), dq / 2.05, 0.002)
        n = ceil(duration / self.dt)
        self._mark("move_to", xyz=target.tolist(), speed=speed, stop_n=stop_n)
        halted = False
        for k in range(1, n + 1):
            pos = self._target + delta * blend(k / n)
            self._drive(ik(pos))
            if stop_n is not None and sum(self.read()["touch"]) >= stop_n:
                halted = True
                break
        self._target = pos.copy()
        self._hold(0.05)
        state = self.read()
        state["guarded_stop"] = halted
        state["error_m"] = float(np.linalg.norm(state["tcp"] - target))
        return state


class Skills:
    """Optional macros, implemented wholly in terms of the public motion calls."""

    clear = 0.165

    def __init__(self, motion):
        self.m = motion

    def open_lid(self):
        """Capture the handle between the two pads and draw the cover along its rails."""
        self.m.move_to((0.368, -0.045, 0.193))
        self.m.move_to((0.368, -0.045, 0.129), speed=0.12)
        self.m.grip(0.0, 8.0)
        self.m.move_to((0.368, 0.227, 0.129), speed=0.18)
        self.m.grip(0.08)
        return self.m.move_to((0.368, 0.227, 0.192))

    def seal_lid(self):
        """Use the outside of the closed fingers on the far side of the handle."""
        self.m.move_to((0.368, 0.300, 0.192))
        self.m.grip(0.0, 8.0)
        self.m.move_to((0.368, 0.300, 0.13), speed=0.16)
        self.m.move_to((0.368, 0.276, 0.13), speed=0.13)
        self.m.move_to((0.368, 0.248, 0.13), speed=0.035)
        self.m.move_to((0.368, 0.023, 0.13), speed=0.17, stop_n=6.0)
        self.m.move_to((0.368, -0.003, 0.13), speed=0.032, stop_n=3.0)
        self.m.wait(0.12)
        self.m.move_to((0.368, 0.045, 0.13), speed=0.14)
        self.m.move_to((0.368, 0.045, 0.19))
        return self.m.grip(0.08)

    def pick(self, xyz, force=6.0):
        top = (*xyz[:2], self.clear)
        if self.m.read()["width"] < 0.063:
            self.m.grip(0.080)
        self.m.move_to(top)
        self.m.move_to(xyz)
        self.m.grip(0.0, force)
        return self.m.move_to(top)

    def place(self, xyz):
        top = (*xyz[:2], self.clear)
        self.m.move_to(top)
        self.m.move_to((*xyz[:2], xyz[2] + 0.003))
        self.m.grip(0.080)
        self.m.move_to(top)
        return self.m.wait(0.10)

    def press(self, xy, top, stroke=0.012):
        above = (*xy, self.clear)
        self.m.move_to(above)
        self.m.grip(0.0)
        self.m.move_to((*xy, top + 0.024))
        touch = self.m.move_to((*xy, top - stroke + 0.0075), speed=0.045, stop_n=3.4)
        self.m.wait(0.12)
        self.m.move_to(above)
        self.m.grip(0.080)
        return touch
