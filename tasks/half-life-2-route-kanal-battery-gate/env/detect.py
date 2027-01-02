"""Physical motion-to-event detectors for Half-Life 2: Route Kanal Counterweight & Battery Gate.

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


class SeesawMonitor:
    """Monitors the real hinged Route Kanal Counterweight Basket Seesaw.

    Distinguishes:
      - Genuine tipping caused by all 3 Concrete Cinderblocks seated in the cradle
        (`angle_rad >= tip_angle_rad`, `blocks_in_cradle >= required_blocks`, robot not
        pushing the beam down) -> fires `("tipped", blocks)` and `("reset", blocks)` if
        blocks are removed and the beam swings back UP (`angle_rad <= reset_angle_rad`).
      - Prohibited arm/chassis nudging of the beam down without enough cinderblocks
        -> fires `("arm_nudge", blocks)`.
    """

    def __init__(
        self,
        tip_angle_rad: float = -0.08,
        reset_angle_rad: float = -0.22,
        required_blocks: int = 3,
        tip_hold_s: float = 0.25,
        reset_hold_s: float = 0.20,
    ):
        self.tip_angle_rad = float(tip_angle_rad)
        self.reset_angle_rad = float(reset_angle_rad)
        self.required_blocks = int(required_blocks)
        self._tip_held = Held(start_s=tip_hold_s, end_s=reset_hold_s)
        self._nudge_held = Held(start_s=0.12, end_s=0.15)

    @property
    def tipped(self) -> bool:
        return self._tip_held.on

    def step(
        self,
        dt: float,
        angle_rad: float,
        blocks_in_cradle: int,
        robot_touching_seesaw: bool = False,
    ) -> tuple[str | None, int]:
        low_enough = angle_rad >= self.tip_angle_rad
        high_again = angle_rad <= self.reset_angle_rad

        arm_nudge = low_enough and robot_touching_seesaw and blocks_in_cradle < self.required_blocks
        if self._nudge_held.step(dt, arm_nudge) == "began":
            return ("arm_nudge", int(blocks_in_cradle))

        if not self._tip_held.on:
            valid_tip = low_enough and blocks_in_cradle >= self.required_blocks and not robot_touching_seesaw
            if self._tip_held.step(dt, valid_tip) == "began":
                return ("tipped", int(blocks_in_cradle))
        else:
            still_tipped = not (high_again or (angle_rad < self.tip_angle_rad and blocks_in_cradle < self.required_blocks))
            if self._tip_held.step(dt, still_tipped) == "ended":
                return ("reset", int(blocks_in_cradle))
        return (None, int(blocks_in_cradle))


class BatterySocketMonitor:
    """Monitors one physical recessed Combine Forcefield Socket for an upright Energy Plug."""

    def __init__(
        self,
        radial_tol_m: float = 0.070,
        z_min_m: float = 0.16,
        z_max_m: float = 0.24,
        min_upright_cos: float = 0.92,
        max_speed_mps: float = 0.14,
        hold_s: float = 0.20,
        release_s: float = 0.15,
    ):
        self.radial_tol_m = float(radial_tol_m)
        self.z_min_m = float(z_min_m)
        self.z_max_m = float(z_max_m)
        self.min_upright_cos = float(min_upright_cos)
        self.max_speed_mps = float(max_speed_mps)
        self._held = Held(start_s=hold_s, end_s=release_s)
        self.active_battery: str | None = None

    @property
    def seated(self) -> bool:
        return self._held.on

    def step(self, dt: float, battery_candidates: list[dict]) -> tuple[str | None, str | None]:
        """Each candidate: {name, rel_xy, z, upright_cos, speed, held, touching_socket}."""
        seated_bat = None
        for b in battery_candidates:
            dx, dy = b["rel_xy"]
            if (
                not b["held"]
                and b["touching_socket"]
                and math.hypot(dx, dy) <= self.radial_tol_m
                and self.z_min_m <= b["z"] <= self.z_max_m
                and b["upright_cos"] >= self.min_upright_cos
                and b["speed"] <= self.max_speed_mps
            ):
                seated_bat = b["name"]
                break

        ev = self._held.step(dt, seated_bat is not None)
        if ev == "began":
            self.active_battery = seated_bat
            return ("seated", seated_bat)
        if ev == "ended":
            prev = self.active_battery
            self.active_battery = None
            return ("removed", prev)
        if self._held.on and seated_bat is not None:
            self.active_battery = seated_bat
        return (None, None)


class SplitGateMonitor:
    """Tracks physical opening/closing of a twin-leaf sliding barrier or rusted canal bulkhead."""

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
    """Fires once when the hinged Canal Sluice Valve Lever stays past `detent_rad` for `hold_s`."""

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


class ExtractionDockMonitor:
    """Fires once when the Lambda HEV Supply Crate settles cleanly on the East Extraction Dock."""

    def __init__(
        self,
        radial_tol_m: float = 0.24,
        z_min_m: float = 0.04,
        z_max_m: float = 0.12,
        max_speed_mps: float = 0.14,
        hold_s: float = 0.20,
    ):
        self.radial_tol_m = float(radial_tol_m)
        self.z_min_m = float(z_min_m)
        self.z_max_m = float(z_max_m)
        self.max_speed_mps = float(max_speed_mps)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.extracted = False

    def step(
        self,
        dt: float,
        rel_xy: tuple[float, float],
        z_m: float,
        speed_mps: float,
        is_held: bool,
        touching_dock: bool,
    ) -> bool:
        if self.extracted:
            return False
        seated = (
            not is_held
            and touching_dock
            and math.hypot(rel_xy[0], rel_xy[1]) <= self.radial_tol_m
            and self.z_min_m <= z_m <= self.z_max_m
            and speed_mps <= self.max_speed_mps
        )
        if self._held.step(dt, seated) == "began":
            self.extracted = True
            return True
        return False


class ManhackHazardMonitor:
    """Detects physical contact with the active patrolling Combine Manhack drone blades."""

    def __init__(self, hold_s: float = 0.03):
        self._held = Held(start_s=hold_s, end_s=0.05)
        self.struck = False

    def step(self, dt: float, touching_manhack: bool, enforced: bool = True) -> bool:
        if self.struck or not enforced:
            return False
        if self._held.step(dt, touching_manhack) == "began":
            self.struck = True
            return True
        return False


class ForcefieldBypassMonitor:
    """Detects prohibited attempt to push/carry the Supply Crate into the active Combine Energy Barrier."""

    def __init__(self, hold_s: float = 0.06):
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.reported = False

    def step(self, dt: float, forcefield_active: bool, touching_or_probing_barrier: bool) -> bool:
        if self.reported or not forcefield_active:
            return False
        if self._held.step(dt, touching_or_probing_barrier) == "began":
            self.reported = True
            return True
        return False


class FloorShoveMonitor:
    """Detects prohibited pushing/shoving of an ungrasped task object across the canal floor."""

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
    """Detects ballistic release of a task object with horizontal speed >= `min_horiz_speed_mps`."""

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
