"""From physical motion and contact to game events. Needs no simulator, so it runs in bare-Python tests."""

import math


class Held:
    """A condition begins to count once it has been true for `start_s`, and stops once it has been false for `end_s`."""

    def __init__(self, start_s=0.0, end_s=0.0):
        self.start_s, self.end_s = start_s, end_s
        self.on, self._since = False, 0.0

    def step(self, dt, true):
        """Returns 'began' or 'ended' once, when it happens, and otherwise None."""
        if bool(true) == self.on:
            self._since = 0.0
            return None
        self._since += dt
        if self._since + 1e-9 < (self.start_s if true else self.end_s):
            return None
        self.on, self._since = bool(true), 0.0
        return "began" if self.on else "ended"


class PlungeCounter:
    """Hysteretic stroke detector for spring-returned levers and bellows.

    Fires True once when travel crosses `press_at` (while `valid` holds), and rearms only after
    travel returns below `release_at`. Prevents contact bounce from double-counting one stroke.
    """

    def __init__(self, press_at, release_at):
        if release_at >= press_at:
            raise ValueError("release_at must be strictly smaller than press_at")
        self.press_at = press_at
        self.release_at = release_at
        self.armed = True

    def step(self, travel, valid=True):
        if not self.armed and travel <= self.release_at:
            self.armed = True
        if self.armed and valid and travel >= self.press_at:
            self.armed = False
            return True
        return False


class AngularSweep:
    """Measures genuine stirring motion of a hinged spoon while held by the gripper.

    Small jitter below `deadband_rad` is ignored; returns the positive angular increment `d_rad`
    only while `gripped` is True.
    """

    def __init__(self, deadband_rad=0.004):
        self.deadband_rad = deadband_rad
        self._last_angle = None

    def step(self, angle_rad, gripped):
        if self._last_angle is None:
            self._last_angle = angle_rad
            return 0.0
        delta = abs(angle_rad - self._last_angle)
        if delta < self.deadband_rad:
            return 0.0
        self._last_angle = angle_rad
        return delta if gripped else 0.0


class PourDetector:
    """Checks whether a grasped water ewer is genuinely pouring into the cauldron mouth.

    Requires:
    1. `gripped` is True (not dropped into the cauldron),
    2. `tilt_rad >= min_tilt_rad` (tilted past pouring angle),
    3. `spout_xy` lies within `mouth_radius_m` of `cauldron_xy`, and
    4. `spout_z` lies above the cauldron rim (`rim_z_m`) and below `max_z_m`.
    """

    def __init__(self, min_tilt_rad=0.88, mouth_radius_m=0.115, rim_z_m=0.850, max_z_m=1.12):
        self.min_tilt_rad = min_tilt_rad
        self.mouth_radius_m = mouth_radius_m
        self.rim_z_m = rim_z_m
        self.max_z_m = max_z_m

    def pouring(self, spout_xyz, cauldron_xy, tilt_rad, gripped):
        if not gripped or tilt_rad < self.min_tilt_rad:
            return False
        sx, sy, sz = spout_xyz
        if not (self.rim_z_m <= sz <= self.max_z_m):
            return False
        return math.hypot(sx - cauldron_xy[0], sy - cauldron_xy[1]) <= self.mouth_radius_m


class Hits:
    """How hard an object is hit, as the change of its speed within `window_s` while something touches it."""

    def __init__(self, step_s, least, window_s=0.02, turns=False, gravity=(0.0, 0.0, -9.81)):
        self.step_s, self.least, self.turns, self.gravity = step_s, least, turns, gravity
        self.window = max(1, round(window_s / step_s))
        self._past, self._peak, self._open = [], 0.0, 0

    def step(self, velocity, touched):
        jolt, contact = 0.0, bool(touched)
        for steps, (before, touched_before) in enumerate(reversed(self._past), start=1):
            falling = [v + g * self.step_s * steps for v, g in zip(before, self.gravity)]
            if contact:
                jolt = max(jolt, min(self._change(velocity, before), self._change(velocity, falling)))
            contact = contact or touched_before
        self._past = [*self._past, (tuple(velocity), bool(touched))][-self.window:]
        if jolt >= self.least or self._open:
            self._peak, self._open = max(self._peak, jolt), self._open + 1
            if self._open > self.window:
                peak, self._peak, self._open = self._peak, 0.0, 0
                return peak
        return 0.0

    def forget(self):
        self._past, self._peak, self._open = [], 0.0, 0

    def _change(self, now, before):
        return math.dist(now, before) if self.turns else abs(math.hypot(*now) - math.hypot(*before))


class Strikes:
    """Counts the blows of a tool. The tool has to come off before the next blow counts."""

    def __init__(self, least_speed, apart_s=0.1):
        self.least_speed, self.apart_s = least_speed, apart_s
        self._free, self._before = math.inf, 0.0

    def step(self, dt, touching, closing_speed):
        blow = touching and self._free >= self.apart_s and max(self._before, closing_speed) >= self.least_speed
        self._free = 0.0 if touching else self._free + dt
        self._before = closing_speed
        return bool(blow)


class Coverage:
    """How much of a surface is done. The surface is split into cells."""

    def __init__(self, cells, need_s=0.0):
        self.left, self.done, self.need_s = {cell: need_s for cell in cells}, set(), need_s

    def step(self, dt, reached):
        new = []
        for cell in dict.fromkeys(reached):
            if cell in self.left:
                self.left[cell] -= dt
                if self.left[cell] <= 1e-9:
                    del self.left[cell]
                    self.done.add(cell)
                    new.append(cell)
        return new

    def share(self):
        return len(self.done) / (len(self.done) + len(self.left))


def seen(eye, facing, target, reach, half_angle_deg, blocked=False):
    line = [t - e for t, e in zip(target, eye)]
    far = math.hypot(*line)
    if blocked or far > reach:
        return False
    if far == 0:
        return True
    turn = sum(a * b for a, b in zip(line, facing)) / (far * math.hypot(*facing))
    return turn >= math.cos(math.radians(half_angle_deg))


def inside(point, low, high):
    return all(a <= p <= b for p, a, b in zip(point, low, high))
