"""Physical motion-to-event detectors for Sons of the Forest: Log Shelter.

Pure Python 3.9+ standard library only (no simulator imports), so every detector
is unit-tested directly under `python -S`. Detectors report what physically
happened; `env/rules.py` decides what it scores or penalizes.
"""

from __future__ import annotations

import math


class Held:
    """Fires 'began' once `true` holds continuously for `start_s`, and 'ended' after `end_s` false."""

    def __init__(self, start_s: float = 0.0, end_s: float = 0.0):
        self.start_s = float(start_s)
        self.end_s = float(end_s)
        self.on = False
        self._since = 0.0

    def step(self, dt: float, true: bool) -> str | None:
        if bool(true) == self.on:
            self._since = 0.0
            return None
        self._since += dt
        threshold = self.start_s if true else self.end_s
        if self._since + 1e-9 < threshold:
            return None
        self.on = bool(true)
        self._since = 0.0
        return "began" if self.on else "ended"


class HingeThresholdMonitor:
    """Detects when a physical hinged body (sapling trunk or gate crossbar) swings past `min_angle_rad`."""

    def __init__(self, min_angle_rad: float, hold_s: float = 0.12):
        self.min_angle_rad = float(min_angle_rad)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.triggered = False

    def step(self, dt: float, angle_rad: float) -> bool:
        if self.triggered:
            return False
        if self._held.step(dt, abs(float(angle_rad)) >= self.min_angle_rad) == "began":
            self.triggered = True
            return True
        return False


class BaySeatMonitor:
    """Detects when a released timber log rests cleanly inside a shelter wall bay."""

    def __init__(
        self,
        hold_s: float = 0.15,
        tol_x: float = 0.14,
        tol_y: float = 0.13,
        max_z: float = 0.08,
        max_speed_mps: float = 0.16,
    ):
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.tol_x = float(tol_x)
        self.tol_y = float(tol_y)
        self.max_z = float(max_z)
        self.max_speed_mps = float(max_speed_mps)
        self.seated = False

    def step(
        self,
        dt: float,
        rel_xy: tuple[float, float],
        z_m: float,
        speed_mps: float,
        is_held: bool,
    ) -> bool:
        if self.seated:
            return False
        in_bay = (
            abs(rel_xy[0]) <= self.tol_x
            and abs(rel_xy[1]) <= self.tol_y
            and -0.04 <= z_m <= self.max_z
            and (not is_held)
            and speed_mps <= self.max_speed_mps
        )
        if self._held.step(dt, in_bay) == "began":
            self.seated = True
            return True
        return False


class GateUnlatchedMonitor:
    """Detects shortcut attempts where all logs are seated yet the defensive gate is left unlatched.

    Fires once when all 5 logs are seated, the gate remains below the latch angle,
    and both mobile base (`<= max_idle_speed_mps`) and manipulator arm (`<= max_arm_speed_rps`)
    remain idle for `grace_s` continuous seconds (or `max_unlatched_s` total seconds elapse).
    """

    def __init__(
        self,
        grace_s: float = 4.0,
        max_unlatched_s: float = 25.0,
        max_idle_speed_mps: float = 0.05,
        max_arm_speed_rps: float = 0.08,
    ):
        self._idle_held = Held(start_s=grace_s, end_s=0.10)
        self.max_unlatched_s = float(max_unlatched_s)
        self.max_idle_speed_mps = float(max_idle_speed_mps)
        self.max_arm_speed_rps = float(max_arm_speed_rps)
        self._elapsed_unlatched = 0.0
        self.triggered = False

    def step(
        self,
        dt: float,
        all_logs_seated: bool,
        gate_latched: bool,
        robot_speed_mps: float,
        arm_speed_rps: float = 0.0,
    ) -> bool:
        if self.triggered or not all_logs_seated or gate_latched:
            self._idle_held.step(dt, False)
            return False
        self._elapsed_unlatched += dt
        idle_now = (
            robot_speed_mps <= self.max_idle_speed_mps
            and arm_speed_rps <= self.max_arm_speed_rps
        )
        if self._idle_held.step(dt, idle_now) == "began" or self._elapsed_unlatched >= self.max_unlatched_s:
            self.triggered = True
            return True
        return False


class FloorShoveMonitor:
    """Detects prohibited pushing/shoving of an ungrasped timber log across the forest floor."""

    def __init__(self, max_slide_m: float = 0.65, floor_z_max: float = 0.06, min_speed_mps: float = 0.08):
        self.max_slide_m = float(max_slide_m)
        self.floor_z_max = float(floor_z_max)
        self.min_speed_mps = float(min_speed_mps)
        self._last_xy: tuple[float, float] | None = None
        self._accum_m = 0.0
        self.triggered = False

    def step(
        self,
        dt: float,
        xy: tuple[float, float],
        z_m: float,
        speed_mps: float,
        is_held: bool,
        robot_touching: bool,
    ) -> float:
        """Returns accumulated shoved distance in meters once threshold is exceeded, else 0.0."""
        if self.triggered:
            return 0.0
        if is_held or z_m > self.floor_z_max or z_m < -0.04:
            self._last_xy = xy
            self._accum_m = 0.0
            return 0.0
        if self._last_xy is None:
            self._last_xy = xy
            return 0.0
        step_d = math.hypot(xy[0] - self._last_xy[0], xy[1] - self._last_xy[1])
        self._last_xy = xy
        if robot_touching and speed_mps >= self.min_speed_mps:
            self._accum_m += step_d
            if self._accum_m >= self.max_slide_m:
                self.triggered = True
                return round(self._accum_m, 3)
        return 0.0


class ThrowMonitor:
    """Detects ballistic release of a timber log with horizontal speed above `min_horiz_speed_mps`."""

    def __init__(self, min_horiz_speed_mps: float = 1.20):
        self.min_horiz_speed_mps = float(min_horiz_speed_mps)
        self._was_held = False
        self._release_window_s = 0.0
        self._reported = False

    def step(self, dt: float, is_held: bool, velocity_xyz: tuple[float, float, float]) -> float:
        """Returns horizontal speed in m/s once per ballistic throw, else 0.0."""
        if is_held:
            self._was_held = True
            self._release_window_s = 0.0
            self._reported = False
            return 0.0
        if self._was_held:
            self._was_held = False
            self._release_window_s = 0.20
        if self._release_window_s > 0.0:
            self._release_window_s -= dt
            horiz = math.hypot(velocity_xyz[0], velocity_xyz[1])
            if not self._reported and horiz >= self.min_horiz_speed_mps:
                self._reported = True
                return round(horiz, 3)
        return 0.0


def segment_hits_aabb_2d(
    a: tuple[float, float],
    b: tuple[float, float],
    box_min: tuple[float, float],
    box_max: tuple[float, float],
) -> bool:
    """Slab-method 2D segment vs axis-aligned bounding box intersection test."""
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    tmin, tmax = 0.0, 1.0
    for origin, delta, lo, hi in ((ax, dx, box_min[0], box_max[0]), (ay, dy, box_min[1], box_max[1])):
        if abs(delta) < 1e-12:
            if origin < lo or origin > hi:
                return False
        else:
            inv = 1.0 / delta
            t1 = (lo - origin) * inv
            t2 = (hi - origin) * inv
            if t1 > t2:
                t1, t2 = t2, t1
            tmin = max(tmin, t1)
            tmax = min(tmax, t2)
            if tmin > tmax:
                return False
    return True


def line_of_sight_blocked(
    eye_xy: tuple[float, float],
    target_xy: tuple[float, float],
    occluders: list[tuple[tuple[float, float], tuple[float, float]]],
) -> bool:
    """Return True if any solid forest boulder ridge occluder AABB blocks the 2D sight line."""
    for box_min, box_max in occluders:
        if segment_hits_aabb_2d(eye_xy, target_xy, box_min, box_max):
            return True
    return False


def inside(point, low, high) -> bool:
    """Whether a point lies inside an axis-aligned box `[low, high]`."""
    return all(a <= p <= b for p, a, b in zip(point, low, high))
