"""Physical motion-to-event detectors for Outer Wilds: Ash Twin Project Warp Core Extraction.

Pure Python 3.9+ standard library only (no simulator imports), so every detector
is unit-tested directly under `python3 -S`. Detectors report what physically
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


class PedestalSocketMonitor:
    """Monitors a real spring-loaded Nomai Pedestal Socket vertical slide joint.

    Distinguishes:
      - Genuine heavy Projection Stone seated cleanly on the recessed plate
        (depression >= threshold, stone centered, stationary, not held/pressed by robot)
        -> fires `"seated"` on rising edge and `"removed"` if lifted away.
      - Direct robot arm/chassis depressing the spring plate without a stone
        -> fires `"arm_nudge"` once per press attempt.
    """

    def __init__(
        self,
        depression_threshold_m: float = 0.018,
        press_hold_s: float = 0.20,
        release_hold_s: float = 0.15,
        pad_radius_m: float = 0.20,
        max_stone_speed_mps: float = 0.16,
    ):
        self.depression_threshold_m = float(depression_threshold_m)
        self.pad_radius_m = float(pad_radius_m)
        self.max_stone_speed_mps = float(max_stone_speed_mps)
        self._seat_held = Held(start_s=press_hold_s, end_s=release_hold_s)
        self._nudge_held = Held(start_s=0.12, end_s=0.15)
        self.active_stone: str | None = None

    @property
    def seated(self) -> bool:
        return self._seat_held.on

    def step(
        self,
        dt: float,
        depression_m: float,
        stone_candidates: list[dict],
        robot_touching_socket: bool = False,
    ) -> tuple[str | None, str | None]:
        """Step pedestal socket spring detector.

        Each candidate dict:
          `{"name": str, "rel_xy": (dx, dy), "z": float, "speed": float, "held": bool, "touching_pad": bool}`.
        Returns `(event, stone_name)` in `{"seated", "removed", "arm_nudge", None}`.
        """
        depressed = depression_m >= self.depression_threshold_m

        seated_stone = None
        for c in stone_candidates:
            dx, dy = c["rel_xy"]
            radial = math.hypot(dx, dy)
            if (
                not c["held"]
                and c["touching_pad"]
                and radial <= self.pad_radius_m
                and c["speed"] <= self.max_stone_speed_mps
                and 0.02 <= c["z"] <= 0.18
            ):
                seated_stone = c["name"]
                break

        arm_nudge = depressed and robot_touching_socket and seated_stone is None
        if self._nudge_held.step(dt, arm_nudge) == "began":
            return ("arm_nudge", None)

        valid_weight = depressed and (seated_stone is not None) and (not robot_touching_socket)
        ev = self._seat_held.step(dt, valid_weight)
        if ev == "began":
            self.active_stone = seated_stone
            return ("seated", seated_stone)
        if ev == "ended":
            prev = self.active_stone
            self.active_stone = None
            return ("removed", prev)
        if self._seat_held.on and seated_stone is not None:
            self.active_stone = seated_stone
        return (None, None)


class OrbLeverMonitor:
    """Fires when the Hinged Nomai Orb-Track Lever stays past `detent_rad` for `hold_s`.

    Supports rising-edge triggers so a premature pull can be detected cleanly, while
    valid pulls after interlock alignment latch permanently.
    """

    def __init__(self, detent_rad: float = 0.7854, hold_s: float = 0.15):
        self.detent_rad = float(detent_rad)
        self._held = Held(start_s=hold_s, end_s=0.12)

    @property
    def past_detent(self) -> bool:
        return self._held.on

    def step(self, dt: float, angle_rad: float) -> bool:
        return self._held.step(dt, angle_rad >= self.detent_rad) == "began"


class ShutterSlideMonitor:
    """Tracks physical opening of the Split Armored Core Containment Shutter."""

    def __init__(self, open_threshold_m: float = 0.22, hold_s: float = 0.10):
        self.open_threshold_m = float(open_threshold_m)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.opened = False

    def step(self, dt: float, unlocked: bool, north_slide_m: float, south_slide_m: float) -> bool:
        if self.opened or not unlocked:
            return False
        both_open = north_slide_m >= self.open_threshold_m and south_slide_m >= self.open_threshold_m
        if self._held.step(dt, both_open) == "began":
            self.opened = True
            return True
        return False


class ShutterTamperMonitor:
    """Detects prohibited attempts to reach through or force open the locked Containment Shutter."""

    def __init__(self, hold_s: float = 0.08):
        self._held = Held(start_s=hold_s, end_s=0.15)
        self.reported = False

    def step(self, dt: float, shutter_open: bool, robot_touching_shutter: bool) -> bool:
        if self.reported or shutter_open:
            return False
        if self._held.step(dt, robot_touching_shutter) == "began":
            self.reported = True
            return True
        return False


class WarpCoreExtractionMonitor:
    """Fires once when the intact Advanced Warp Core is lifted cleanly clear of the Containment Chamber."""

    def __init__(self, extract_dist_m: float = 0.32, hold_s: float = 0.10):
        self.extract_dist_m = float(extract_dist_m)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.extracted = False

    def step(
        self,
        dt: float,
        shutter_open: bool,
        is_held: bool,
        rel_xy: tuple[float, float],
        z_m: float,
    ) -> bool:
        if self.extracted or not shutter_open:
            return False
        dist = math.hypot(rel_xy[0], rel_xy[1])
        clear = is_held and (dist >= self.extract_dist_m or z_m >= 0.38)
        if self._held.step(dt, clear) == "began":
            self.extracted = True
            return True
        return False


class WarpCoreFragilityMonitor:
    """Detects shattering of the fragile Advanced Warp Core due to hard shock, drop, or topple.

    Triggers on EITHER:
      1. High-energy collision shock: velocity delta >= `impact_limit_mps` on contact with
         environment (floor, walls, pedestals, shutter, socket), OR downward speed prior to
         surface impact >= `impact_limit_mps`.
      2. Dropped & toppled: core is released (`not is_held`), touching a surface, and tilted
         past `tilt_limit_deg` from upright for `0.15 s`.
    """

    def __init__(
        self,
        impact_limit_mps: float = 1.35,
        tilt_limit_deg: float = 58.0,
        topple_hold_s: float = 0.15,
    ):
        self.impact_limit_mps = float(impact_limit_mps)
        self.min_up_z = math.cos(math.radians(float(tilt_limit_deg)))
        self._topple_held = Held(start_s=topple_hold_s, end_s=0.10)
        self._prev_vel: tuple[float, float, float] | None = None
        self.shattered = False

    def step(
        self,
        dt: float,
        vel_xyz: tuple[float, float, float],
        up_z: float,
        is_held: bool,
        touching_surface: bool,
        enforced: bool = True,
    ) -> tuple[bool, str, float]:
        """Returns `(shattered_now, cause, metric_value)`."""
        if self.shattered or not enforced:
            self._prev_vel = vel_xyz
            return (False, "", 0.0)

        if self._prev_vel is not None and touching_surface:
            dvx = vel_xyz[0] - self._prev_vel[0]
            dvy = vel_xyz[1] - self._prev_vel[1]
            dvz = vel_xyz[2] - self._prev_vel[2]
            dv = math.sqrt(dvx * dvx + dvy * dvy + dvz * dvz)
            # Downward landing speed right before contact
            pre_down = max(0.0, -self._prev_vel[2])
            shock = max(dv, pre_down)
            if shock >= self.impact_limit_mps:
                self.shattered = True
                self._prev_vel = vel_xyz
                return (True, "impact_shock", round(shock, 3))

        self._prev_vel = vel_xyz

        toppled = (not is_held) and touching_surface and (up_z < self.min_up_z)
        if self._topple_held.step(dt, toppled) == "began":
            self.shattered = True
            tilt_deg = math.degrees(math.acos(max(-1.0, min(1.0, up_z))))
            return (True, "dropped_toppled", round(tilt_deg, 1))

        return (False, "", 0.0)


class VesselSocketMonitor:
    """Fires once when the intact Advanced Warp Core sits upright inside the recessed Vessel Warp Socket."""

    def __init__(
        self,
        max_radial_m: float = 0.085,
        z_min_m: float = 0.13,
        z_max_m: float = 0.22,
        min_up_z: float = 0.94,
        max_speed_mps: float = 0.14,
        hold_s: float = 0.25,
    ):
        self.max_radial_m = float(max_radial_m)
        self.z_min_m = float(z_min_m)
        self.z_max_m = float(z_max_m)
        self.min_up_z = float(min_up_z)
        self.max_speed_mps = float(max_speed_mps)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.seated = False

    def step(
        self,
        dt: float,
        shutter_open: bool,
        rel_xy: tuple[float, float],
        z_m: float,
        up_z: float,
        speed_mps: float,
        is_held: bool,
        touching_socket: bool,
    ) -> bool:
        if self.seated or not shutter_open:
            return False
        radial = math.hypot(rel_xy[0], rel_xy[1])
        ok = (
            not is_held
            and touching_socket
            and radial <= self.max_radial_m
            and self.z_min_m <= z_m <= self.z_max_m
            and up_z >= self.min_up_z
            and speed_mps <= self.max_speed_mps
        )
        if self._held.step(dt, ok) == "began":
            self.seated = True
            return True
        return False


class ThermalPulseMonitor:
    """Detects physical contact with the active sweeping Sand-Column / Solar-Flare Thermal Pulse."""

    def __init__(self, hold_s: float = 0.03):
        self._held = Held(start_s=hold_s, end_s=0.05)
        self.struck = False

    def step(self, dt: float, touching_pulse: bool, enforced: bool = True) -> bool:
        if self.struck or not enforced:
            return False
        if self._held.step(dt, touching_pulse) == "began":
            self.struck = True
            return True
        return False


class FloorShoveMonitor:
    """Detects prohibited pushing/shoving of an ungrasped Projection Stone across the vault floor."""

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
    """Detects ballistic release of an object with horizontal speed above `min_horiz_speed_mps`."""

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
