"""Physical motion-to-event detectors for Subnautica: Cyclops Engine Room Power Cells.

Pure Python 3.9+ standard library only (no simulator imports), so every detector
is unit-tested directly under `python -S`. Detectors report what physically
happened; `env/rules.py` decides what it scores, trips, or penalizes.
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


class BreakerPullMonitor:
    """Edge-triggered detector for pulling the hinged Main Propulsion Breaker lever past `min_angle_rad`.

    Unlike a one-shot latch, this monitor re-arms once the lever returns below `reset_angle_rad`
    (for instance after a mechanical interlock trip-back), so repeated premature pulls or a later
    valid engagement after completing prerequisites both fire cleanly.
    """

    def __init__(self, min_angle_rad: float = 0.8727, reset_angle_rad: float = 0.35, hold_s: float = 0.12):
        self.min_angle_rad = float(min_angle_rad)
        self.reset_angle_rad = float(reset_angle_rad)
        self._held = Held(start_s=hold_s, end_s=0.08)
        self._latched_until_reset = False

    def step(self, dt: float, angle_rad: float) -> bool:
        ang = abs(float(angle_rad))
        if self._latched_until_reset:
            if ang <= self.reset_angle_rad:
                self._latched_until_reset = False
                self._held.on = False
                self._held._since = 0.0
            return False
        if self._held.step(dt, ang >= self.min_angle_rad) == "began":
            self._latched_until_reset = True
            return True
        return False


class SocketSeatMonitor:
    """Detects when a released rigid body (power cell, hull patch, or discharged cell) rests cleanly inside a target frame."""

    def __init__(
        self,
        hold_s: float = 0.15,
        tol_x: float = 0.13,
        tol_y: float = 0.13,
        max_z: float = 0.09,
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
        blocked: bool = False,
    ) -> bool:
        if self.seated:
            return False
        in_socket = (
            (not blocked)
            and abs(rel_xy[0]) <= self.tol_x
            and abs(rel_xy[1]) <= self.tol_y
            and -0.04 <= z_m <= self.max_z
            and (not is_held)
            and speed_mps <= self.max_speed_mps
        )
        if self._held.step(dt, in_socket) == "began":
            self.seated = True
            return True
        return False


class BayClearMonitor:
    """Detects when an initially blocked engine bay has had its depleted power cell lifted clear of the pocket."""

    def __init__(self, clear_radius_m: float = 0.24, hold_s: float = 0.10):
        self.clear_radius_m = float(clear_radius_m)
        self._held = Held(start_s=hold_s, end_s=0.08)
        self.cleared = False

    def step(self, dt: float, rel_xy: tuple[float, float], z_m: float) -> bool:
        if self.cleared:
            return False
        out_of_pocket = math.hypot(rel_xy[0], rel_xy[1]) >= self.clear_radius_m or z_m >= 0.24
        if self._held.step(dt, out_of_pocket) == "began":
            self.cleared = True
            return True
        return False


class DeckShoveMonitor:
    """Detects prohibited pushing/shoving of an ungrasped cell or hull patch across the engine deck."""

    def __init__(self, max_slide_m: float = 0.65, deck_z_max: float = 0.06, min_speed_mps: float = 0.08):
        self.max_slide_m = float(max_slide_m)
        self.deck_z_max = float(deck_z_max)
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
        if is_held or z_m > self.deck_z_max or z_m < -0.04:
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
    """Detects ballistic release of a power cell or patch plate with horizontal speed above `min_horiz_speed_mps`."""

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
    """Return True if the solid armored engine turbine baffle blocks the 2D arc discharge line."""
    for box_min, box_max in occluders:
        if segment_hits_aabb_2d(eye_xy, target_xy, box_min, box_max):
            return True
    return False


def inside(point, low, high) -> bool:
    """Whether a point lies inside an axis-aligned box `[low, high]`."""
    return all(a <= p <= b for p, a, b in zip(point, low, high))
