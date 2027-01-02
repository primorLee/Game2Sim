"""Physical motion-to-event detectors for Baba Is You: Physical Rule-Block Chamber.

Pure Python 3.9+ standard library only (no simulator imports), so every detector
is unit-tested directly under `python3 -S`. Detectors report physical state
transitions; `env/rules.py` decides what rule sentence changes, unlocks, or fails.
"""

from __future__ import annotations

import math


class Held:
    """Fires 'began' once `true` holds continuously for `start_s`, and 'ended' after `end_s` false."""

    def __init__(self, start_s: float = 0.0, end_s: float = 0.0, initial: bool = False):
        self.start_s = float(start_s)
        self.end_s = float(end_s)
        self.on = bool(initial)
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


class RuleSlotSpringMonitor:
    """Monitors a real spring-loaded Floor Rule-Slot Pedestal vertical slide joint.

    Distinguishes:
      - Genuine heavy Word Block (>= 1.60 kg) seated cleanly on the recessed square pad
        (depression >= threshold, block centered over pad, stationary, not held or pushed by robot)
        -> fires `("pressed", block_name)` on rising edge and `("released", prev_block)` on falling edge.
      - Direct robot arm/chassis pressing the spring slot down without a seated block
        -> fires `("arm_nudge", None)` once per press attempt.
    """

    def __init__(
        self,
        depression_threshold_m: float = 0.018,
        press_hold_s: float = 0.20,
        release_hold_s: float = 0.15,
        pad_radius_m: float = 0.20,
        max_block_speed_mps: float = 0.16,
        initial_block: str | None = None,
    ):
        self.depression_threshold_m = float(depression_threshold_m)
        self.pad_radius_m = float(pad_radius_m)
        self.max_block_speed_mps = float(max_block_speed_mps)
        self._press_held = Held(start_s=press_hold_s, end_s=release_hold_s, initial=(initial_block is not None))
        self._nudge_held = Held(start_s=0.12, end_s=0.15)
        self.active_block: str | None = initial_block

    @property
    def pressed(self) -> bool:
        return self._press_held.on

    def step(
        self,
        dt: float,
        depression_m: float,
        block_candidates: list[dict],
        robot_touching_slot: bool = False,
    ) -> tuple[str | None, str | None]:
        """Step floor rule-slot physics detector.

        Each candidate in `block_candidates` is a dict:
          `{"name": str, "rel_xy": (dx, dy), "z": float, "speed": float, "held": bool, "touching_pad": bool}`.
        Returns `(event, block_name)` where event is `"pressed"`, `"released"`, `"arm_nudge"`, or `None`.
        """
        depressed = depression_m >= self.depression_threshold_m

        seated_block = None
        for b in block_candidates:
            dx, dy = b["rel_xy"]
            radial = math.hypot(dx, dy)
            if (
                not b["held"]
                and b["touching_pad"]
                and radial <= self.pad_radius_m
                and b["speed"] <= self.max_block_speed_mps
                and 0.02 <= b["z"] <= 0.18
            ):
                seated_block = b["name"]
                break

        arm_nudge = depressed and robot_touching_slot and seated_block is None
        if self._nudge_held.step(dt, arm_nudge) == "began":
            return ("arm_nudge", None)

        if self._press_held.on:
            # Stay latched until spring physically rebounds below threshold (or robot interferes)
            valid_weight = depressed and (not robot_touching_slot)
        else:
            valid_weight = depressed and (seated_block is not None) and (not robot_touching_slot)
        ev = self._press_held.step(dt, valid_weight)
        if ev == "began":
            self.active_block = seated_block
            return ("pressed", seated_block)
        if ev == "ended":
            prev = self.active_block
            self.active_block = None
            return ("released", prev)
        if self._press_held.on and seated_block is not None:
            self.active_block = seated_block
        return (None, None)


class SlidingDoorMonitor:
    """Tracks physical opening/closing of a split sliding Brick Barrier Wall or Locked Vault Door."""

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


class FlagPadMonitor:
    """Fires when the physical Baba Token rests cleanly on the Golden Victory Flag Pad."""

    def __init__(
        self,
        pad_radius_m: float = 0.24,
        z_min: float = 0.02,
        z_max: float = 0.16,
        max_speed_mps: float = 0.14,
        hold_s: float = 0.20,
    ):
        self.pad_radius_m = float(pad_radius_m)
        self.z_min = float(z_min)
        self.z_max = float(z_max)
        self.max_speed_mps = float(max_speed_mps)
        self._held = Held(start_s=hold_s, end_s=0.12)

    @property
    def seated(self) -> bool:
        return self._held.on

    def step(
        self,
        dt: float,
        rel_xy: tuple[float, float],
        z_m: float,
        speed_mps: float,
        is_held: bool,
        touching_pad: bool,
    ) -> str | None:
        on_pad = (
            (not is_held)
            and touching_pad
            and math.hypot(rel_xy[0], rel_xy[1]) <= self.pad_radius_m
            and self.z_min <= z_m <= self.z_max
            and speed_mps <= self.max_speed_mps
        )
        ev = self._held.step(dt, on_pad)
        if ev == "began":
            return "placed"
        if ev == "ended":
            return "removed"
        return None


class SkullHazardMonitor:
    """Detects physical contact with the patrolling SKULL IS DEFEAT hazard monolith."""

    def __init__(self, hold_s: float = 0.03):
        self._held = Held(start_s=hold_s, end_s=0.05)
        self.struck = False

    def step(self, dt: float, touching_skull: bool, enforced: bool = True) -> bool:
        if self.struck or not enforced:
            return False
        if self._held.step(dt, touching_skull) == "began":
            self.struck = True
            return True
        return False


class FloorShoveMonitor:
    """Detects prohibited pushing/shoving of an ungrasped block or token along the chamber floor."""

    def __init__(self, max_slide_m: float = 0.65, floor_z_max: float = 0.05, min_speed_mps: float = 0.08):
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
    """Detects ballistic release of any Word Block or Baba Token above `min_horiz_speed_mps`."""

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
