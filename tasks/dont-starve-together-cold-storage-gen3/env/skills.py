"""Operators see only coordinates, proprioception and finger touch.

All calls consume simulated time. No skill writes a body transform, chooses an
ingredient, infers storage priorities, or reports whether the game awarded credit.
"""

from . import hand as tool
from math import acos, atan2, ceil, pi, sqrt
from .rules import DT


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


class Motion:
    """Four policy primitives. Fixed tool orientation, metres, seconds and newtons."""

    def __init__(self, step, sense, mark, drive, dt=DT):
        self._wheels = drive
        self.dt = dt
        self._step = step
        self.read = sense
        self._mark = mark
        self._jaw = 0.080
        self._angles = None
        self._force = 6.0
        self._prev = self.read()["q"][:7].copy()
        self._target = None

    def _drive(self, q):
        self._step(
            q,
            (q - self._prev) / self.dt,
            self._angles if self._angles is not None else self._jaw,
            self._force,
        )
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

    def fingers(self, positions, force=6.0, duration=0.32):
        """Command seven right-hand angles in radians with capped motor torques."""
        new = tool.check(positions)
        if not (0 < force <= 10 and 0.02 <= duration <= 2):
            raise ValueError("invalid force or duration")
        old = self._angles if self._angles is not None else tool.targets(self._jaw)
        self._mark("fingers", rad=new, force=float(force), duration=float(duration))
        self._force = float(force)
        n = ceil(duration / self.dt)
        for k in range(1, n + 1):
            f = blend(min(1.0, k / (n * 0.72)))
            self._angles = tuple(a + f * (b - a) for a, b in zip(old, new))
            self._drive(self._prev)
        return self.read()

    def grip(self, width, force=6.0, duration=0.32):
        if not (0 <= width <= 0.080 and 0 < force <= 10 and 0.02 <= duration <= 2):
            raise ValueError("invalid gripper stroke, per-finger limit or time")
        if self._angles is not None:
            self._jaw = float(width)
            return self.fingers(tool.targets(width), force, duration)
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
        duration = max(1.875 * dist / speed, sqrt(5.78 * dist / 3.5), dq / 1.34, 0.002)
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

    def drive_to(self, y, speed=0.42):
        if not -0.95 <= y <= 0.15 or not 0.05 <= speed <= 0.60:
            raise ValueError("Drive limit")
        self._mark("drive_to", y=y, speed=speed)
        v = 0.0
        for _ in range(round(6 / self.dt)):
            obs = self.read()
            err = y - obs["y"]
            if abs(err) < 0.00035 and abs(obs["velocity"]) < 0.004:
                break
            goal = min(speed, sqrt(max(0.0, 1.40 * abs(err))), 5.0 * abs(err)) * (
                1.0 if err > 0 else -1.0
            )
            v += max(-0.94 * self.dt, min(0.94 * self.dt, goal - v))
            self._wheels(v)
            self._drive(self._prev)
        self._wheels(0.0)
        self._hold(0.12)
        return self.read()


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
