"""Physical motion-to-event detectors for Fall Guys: Egg Scramble.

Pure Python 3.9+ standard library only (no simulator imports), so every detector
is unit-tested directly under `python -S`. Detectors translate raw physical state
into discrete events; `env/rules.py` decides what they score or forbid.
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


class NestEggMonitor:
    """Detects when an egg settles stationary inside a recessed team nest basin."""

    def __init__(
        self,
        nest_bounds: tuple[float, float, float, float],
        hold_s: float = 0.16,
        max_speed_mps: float = 0.22,
        max_z_m: float = 0.24,
    ):
        # nest_bounds = (x_min, x_max, y_min, y_max)
        self.bounds = tuple(float(v) for v in nest_bounds)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.max_speed_mps = float(max_speed_mps)
        self.max_z_m = float(max_z_m)
        self.settled = False

    def step(
        self,
        dt: float,
        pos_xyz: tuple[float, float, float],
        speed_mps: float,
        is_held: bool,
    ) -> bool:
        """Return True once when the egg is released and rests inside this nest."""
        if self.settled:
            return False
        x0, x1, y0, y1 = self.bounds
        inside_box = x0 <= pos_xyz[0] <= x1 and y0 <= pos_xyz[1] <= y1
        valid = inside_box and (not is_held) and pos_xyz[2] <= self.max_z_m and speed_mps <= self.max_speed_mps
        if self._held.step(dt, valid) == "began":
            self.settled = True
            return True
        return False


class ThrowMonitor:
    """Detects ballistic launch of an egg released at high horizontal speed."""

    def __init__(self, min_horiz_speed_mps: float = 0.90, deposit_zone_x_max: float = -2.62):
        self.min_horiz_speed_mps = float(min_horiz_speed_mps)
        self.deposit_zone_x_max = float(deposit_zone_x_max)
        self._was_held = False
        self._release_window_s = 0.0
        self._release_x = 0.0
        self._reported = False

    def step(
        self,
        dt: float,
        is_held: bool,
        pos_xyz: tuple[float, float, float],
        velocity_xyz: tuple[float, float, float],
    ) -> float:
        """Return horizontal throw speed (m/s) once when released ballistically outside deposit zone."""
        if is_held:
            self._was_held = True
            self._release_window_s = 0.0
            self._reported = False
            self._release_x = float(pos_xyz[0])
            return 0.0
        if self._was_held:
            self._was_held = False
            self._release_window_s = 0.28
            self._release_x = float(pos_xyz[0])
        if self._release_window_s > 0.0:
            self._release_window_s -= dt
            horiz = math.hypot(velocity_xyz[0], velocity_xyz[1])
            outside_deposit = self._release_x > self.deposit_zone_x_max
            if (not self._reported) and outside_deposit and horiz >= self.min_horiz_speed_mps:
                self._reported = True
                return round(horiz, 3)
        return 0.0


class FloorShoveMonitor:
    """Detects prohibited pushing or bowling of an ungrasped egg along the arena floor."""

    def __init__(self, max_slide_m: float = 0.65, floor_z_max: float = 0.14, min_speed_mps: float = 0.10):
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
        """Return shoved distance in meters once threshold is crossed, else 0.0."""
        if self.triggered:
            return 0.0
        if is_held or z_m > self.floor_z_max:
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


class RivalBumpMonitor:
    """Detects physical collision between our carrying robot and the Rival Red Raider."""

    def __init__(self, cooldown_s: float = 1.6, hold_s: float = 0.02):
        self.cooldown_s = float(cooldown_s)
        self._held = Held(start_s=hold_s, end_s=0.05)
        self._cooldown = 0.0

    def step(self, dt: float, rival_contact: bool, carrying_egg: bool) -> bool:
        """Return True once per distinct bump while carrying an egg."""
        if self._cooldown > 0.0:
            self._cooldown = max(0.0, self._cooldown - dt)
        ev = self._held.step(dt, bool(rival_contact) and bool(carrying_egg))
        if ev == "began" and self._cooldown <= 0.0:
            self._cooldown = self.cooldown_s
            return True
        return False


class BuzzerPressMonitor:
    """Detects physical depression of the spring-loaded Blue Nest score-lock buzzer."""

    def __init__(self, min_depth_m: float = 0.028, hold_s: float = 0.08):
        self.min_depth_m = float(min_depth_m)
        self._held = Held(start_s=hold_s, end_s=0.06)
        self.pressed = False

    def step(self, dt: float, depth_m: float) -> float:
        """Return depression depth in meters when buzzer is cleanly pressed, else 0.0."""
        ev = self._held.step(dt, depth_m >= self.min_depth_m)
        if ev == "began":
            self.pressed = True
            return round(float(depth_m), 4)
        return 0.0


def inside_box(point_xy: tuple[float, float], bounds: tuple[float, float, float, float]) -> bool:
    """Whether (x, y) lies inside (x_min, x_max, y_min, y_max)."""
    return bounds[0] <= point_xy[0] <= bounds[1] and bounds[2] <= point_xy[1] <= bounds[3]
