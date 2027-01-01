"""Physical motion-to-event detectors for Portal: Weighted Cube & Aperture Chamberlock.

Pure Python 3.9+ standard library only (no simulator imports), so every detector
is unit-tested directly under `python -S`. Detectors report what physically
happened; `env/rules.py` decides what it scores, unlocks, or penalizes.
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


class ButtonSpringMonitor:
    """Monitors a real spring-loaded 1500 MW Super Button vertical slide joint.

    Distinguishes:
      - Genuine heavy weighted cube seated cleanly on the red pad (depression >= threshold,
        cube centered over pad, cube stationary, robot NOT pressing the pad or holding cube)
        -> fires `"pressed"` on rising edge and `"released"` if weight leaves.
      - Direct robot arm/chassis pressing the button without a resting cube
        -> fires `"arm_nudge"` once per press attempt.
    """

    def __init__(
        self,
        depression_threshold_m: float = 0.018,
        press_hold_s: float = 0.20,
        release_hold_s: float = 0.15,
        pad_radius_m: float = 0.21,
        max_cube_speed_mps: float = 0.16,
    ):
        self.depression_threshold_m = float(depression_threshold_m)
        self.pad_radius_m = float(pad_radius_m)
        self.max_cube_speed_mps = float(max_cube_speed_mps)
        self._press_held = Held(start_s=press_hold_s, end_s=release_hold_s)
        self._nudge_held = Held(start_s=0.12, end_s=0.15)
        self.active_cube: str | None = None

    @property
    def pressed(self) -> bool:
        return self._press_held.on

    def step(
        self,
        dt: float,
        depression_m: float,
        cube_candidates: list[dict],
        robot_touching_button: bool = False,
    ) -> tuple[str | None, str | None]:
        """Step button physics detector.

        Each candidate in `cube_candidates` is a dict:
          `{"name": str, "rel_xy": (dx, dy), "z": float, "speed": float, "held": bool, "touching_pad": bool}`.
        Returns `(event, cube_name)` where event is `"pressed"`, `"released"`, `"arm_nudge"`, or `None`.
        """
        depressed = depression_m >= self.depression_threshold_m

        seated_cube = None
        for c in cube_candidates:
            dx, dy = c["rel_xy"]
            radial = math.hypot(dx, dy)
            if (
                not c["held"]
                and c["touching_pad"]
                and radial <= self.pad_radius_m
                and c["speed"] <= self.max_cube_speed_mps
                and 0.02 <= c["z"] <= 0.18
            ):
                seated_cube = c["name"]
                break

        # Detect prohibited direct arm/chassis button press (no seated cube, robot pushes plate down)
        arm_nudge = depressed and robot_touching_button and seated_cube is None
        if self._nudge_held.step(dt, arm_nudge) == "began":
            return ("arm_nudge", None)

        valid_weight = depressed and (seated_cube is not None) and (not robot_touching_button)
        ev = self._press_held.step(dt, valid_weight)
        if ev == "began":
            self.active_cube = seated_cube
            return ("pressed", seated_cube)
        if ev == "ended":
            prev = self.active_cube
            self.active_cube = None
            return ("released", prev)
        if self._press_held.on and seated_cube is not None:
            self.active_cube = seated_cube
        return (None, None)


class GateSlideMonitor:
    """Tracks physical opening/closing of the split Sliding Glass Security Gate."""

    def __init__(self, open_threshold_m: float = 0.72, closed_threshold_m: float = 0.20, hold_s: float = 0.10):
        self.open_threshold_m = float(open_threshold_m)
        self.closed_threshold_m = float(closed_threshold_m)
        self._held = Held(start_s=hold_s, end_s=hold_s)

    @property
    def is_open(self) -> bool:
        return self._held.on

    def step(self, dt: float, north_slide_m: float, south_slide_m: float) -> str | None:
        both_open = north_slide_m >= self.open_threshold_m and south_slide_m >= self.open_threshold_m
        any_closed = north_slide_m <= self.closed_threshold_m or south_slide_m <= self.closed_threshold_m
        if not self._held.on:
            if self._held.step(dt, both_open) == "began":
                return "opened"
        else:
            if self._held.step(dt, not any_closed) == "ended":
                return "closed"
        return None


class LeverDetentMonitor:
    """Fires once when the hinged Aperture Release Lever stays past `detent_rad` for `hold_s`."""

    def __init__(self, detent_rad: float = 0.7854, hold_s: float = 0.15):
        self.detent_rad = float(detent_rad)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.latched = False

    def step(self, dt: float, angle_rad: float) -> bool:
        if self.latched:
            return False
        if self._held.step(dt, angle_rad >= self.detent_rad) == "began":
            self.latched = True
            return True
        return False


class DropperTrayMonitor:
    """Fires once when Companion Cube B physically drops onto and settles on the lower pickup tray."""

    def __init__(
        self,
        tray_z_min: float = 0.17,
        tray_z_max: float = 0.27,
        tray_half_xy: float = 0.26,
        max_speed_mps: float = 0.14,
        hold_s: float = 0.20,
    ):
        self.tray_z_min = float(tray_z_min)
        self.tray_z_max = float(tray_z_max)
        self.tray_half_xy = float(tray_half_xy)
        self.max_speed_mps = float(max_speed_mps)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.dropped = False

    def step(
        self,
        dt: float,
        lever_latched: bool,
        rel_xy: tuple[float, float],
        z_m: float,
        speed_mps: float,
        is_held: bool,
    ) -> bool:
        if self.dropped or not lever_latched:
            return False
        on_tray = (
            abs(rel_xy[0]) <= self.tray_half_xy
            and abs(rel_xy[1]) <= self.tray_half_xy
            and self.tray_z_min <= z_m <= self.tray_z_max
            and speed_mps <= self.max_speed_mps
            and not is_held
        )
        if self._held.step(dt, on_tray) == "began":
            self.dropped = True
            return True
        return False


class ExitDoorMonitor:
    """Fires once when both Chamberlock Exit Door leaves physically slide open past threshold."""

    def __init__(self, open_threshold_m: float = 0.55, hold_s: float = 0.10):
        self.open_threshold_m = float(open_threshold_m)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.cleared = False

    def step(self, dt: float, unlocked: bool, left_slide_m: float, right_slide_m: float) -> bool:
        if self.cleared or not unlocked:
            return False
        both_open = left_slide_m >= self.open_threshold_m and right_slide_m >= self.open_threshold_m
        if self._held.step(dt, both_open) == "began":
            self.cleared = True
            return True
        return False


class HazardBarMonitor:
    """Detects physical contact with the active sweeping Emancipation / Crusher Hazard Bar."""

    def __init__(self, hold_s: float = 0.03):
        self._held = Held(start_s=hold_s, end_s=0.05)
        self.struck = False

    def step(self, dt: float, touching_hazard: bool, enforced: bool = True) -> bool:
        if self.struck or not enforced:
            return False
        if self._held.step(dt, touching_hazard) == "began":
            self.struck = True
            return True
        return False


class FloorShoveMonitor:
    """Detects prohibited pushing/shoving of an ungrasped weighted cube across the floor."""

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
    """Detects ballistic release of a cube with horizontal speed above `min_horiz_speed_mps`."""

    def __init__(self, min_horiz_speed_mps: float = 1.15):
        self.min_horiz_speed_mps = float(min_horiz_speed_mps)
        self._was_held = False
        self._release_window_s = 0.0
        self._reported = False

    def step(self, dt: float, is_held: bool, velocity_xyz: tuple[float, float, float]) -> float:
        if is_held:
            self._was_held = True
            self._release_window_s = 0.0
            self._reported = False
            return 0.0
        if self._was_held:
            self._was_held = False
            self._release_window_s = 0.22
        if self._release_window_s > 0.0:
            self._release_window_s -= dt
            horiz = math.hypot(velocity_xyz[0], velocity_xyz[1])
            if not self._reported and horiz >= self.min_horiz_speed_mps:
                self._reported = True
                return round(horiz, 3)
        return 0.0
