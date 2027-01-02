"""Pure-Python physical event detectors for DayZ quiet scavenging.

Zero simulator imports — tested independently in `tests/test_detect.py`.
Detectors observe geometry, contacts, and kinematics; `env/rules.py` decides
scores, detection penalties, and outcomes.
"""

from __future__ import annotations

import math


class Held:
    """Fires 'began' after `true` persists for `start_s`, and 'ended' after `false` persists for `end_s`."""

    def __init__(self, start_s: float = 0.0, end_s: float = 0.0):
        self.start_s = float(start_s)
        self.end_s = float(end_s)
        self.on = False
        self._since = 0.0

    def step(self, dt: float, true: bool) -> str | None:
        val = bool(true)
        if val == self.on:
            self._since = 0.0
            return None
        self._since += float(dt)
        threshold = self.start_s if val else self.end_s
        if self._since + 1e-9 < threshold:
            return None
        self.on = val
        self._since = 0.0
        return "began" if self.on else "ended"


def seen(
    eye: tuple[float, float],
    facing: tuple[float, float],
    target: tuple[float, float],
    reach: float,
    half_angle_deg: float,
    blocked: bool = False,
) -> bool:
    """Whether an agent at `eye` looking along `facing` sees `target` within `reach` and `half_angle_deg`."""
    dx = target[0] - eye[0]
    dy = target[1] - eye[1]
    dist = math.hypot(dx, dy)
    if blocked or dist > reach:
        return False
    if dist < 1e-9:
        return True
    fnorm = math.hypot(facing[0], facing[1])
    if fnorm < 1e-9:
        return False
    cos_ang = (dx * facing[0] + dy * facing[1]) / (dist * fnorm)
    return cos_ang >= math.cos(math.radians(half_angle_deg))


def proximity_alert(
    inf_xy: tuple[float, float],
    robot_xy: tuple[float, float],
    robot_speed_mps: float,
    move_radius_m: float,
    quiet_radius_m: float,
    quiet_speed_mps: float,
) -> bool:
    """Whether the robot breaches close proximity or movement-noise alert radius around the Infected."""
    dist = math.hypot(robot_xy[0] - inf_xy[0], robot_xy[1] - inf_xy[1])
    if dist <= quiet_radius_m:
        return True
    return dist <= move_radius_m and robot_speed_mps > quiet_speed_mps


def segment_hits_box2d(
    p0: tuple[float, float],
    p1: tuple[float, float],
    box_min: tuple[float, float],
    box_max: tuple[float, float],
) -> bool:
    """Exact 2D slab intersection between closed segment p0->p1 and AABB [box_min, box_max]."""
    tmin, tmax = 0.0, 1.0
    for axis in (0, 1):
        delta = p1[axis] - p0[axis]
        if abs(delta) < 1e-12:
            if p0[axis] < box_min[axis] or p0[axis] > box_max[axis]:
                return False
        else:
            t1 = (box_min[axis] - p0[axis]) / delta
            t2 = (box_max[axis] - p0[axis]) / delta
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
    occluder_boxes: list[tuple[tuple[float, float], tuple[float, float]]],
) -> bool:
    """True if any 2D fence/hedge/wall occluder AABB blocks segment eye_xy -> target_xy."""
    return any(segment_hits_box2d(eye_xy, target_xy, lo, hi) for lo, hi in occluder_boxes)


class StashPackMonitor:
    """Confirms a supply is cleanly seated upright and motionless inside the Extraction Stash Crate."""

    def __init__(
        self,
        deck_z: float = 0.26,
        hold_s: float = 0.15,
        max_tilt_deg: float = 22.0,
        max_speed_mps: float = 0.08,
    ):
        self.deck_z = float(deck_z)
        self.hold_s = float(hold_s)
        self.max_tilt_deg = float(max_tilt_deg)
        self.max_speed_mps = float(max_speed_mps)
        self.packed = False
        self._since = 0.0

    def step(
        self,
        dt: float,
        in_crate_xy: bool,
        z_m: float,
        tilt_deg: float,
        speed_mps: float,
        is_held: bool,
    ) -> bool:
        """Returns True once when supply settles upright on the Extraction Stash Crate deck."""
        if self.packed:
            return False
        ok = (
            bool(in_crate_xy)
            and not bool(is_held)
            and (self.deck_z - 0.03 <= float(z_m) <= self.deck_z + 0.08)
            and float(tilt_deg) <= self.max_tilt_deg
            and float(speed_mps) <= self.max_speed_mps
        )
        if ok:
            self._since += float(dt)
            if self._since + 1e-9 >= self.hold_s:
                self.packed = True
                return True
        else:
            self._since = 0.0
        return False


class UnpackedStashDropMonitor:
    """Detects a supply dropped loose on the ground near the Extraction Stash without packing it into the crate.

    Fires once per supply after it has been carried near the stash apron (outside the crate interior),
    released onto the ground (`z < 0.12 m`), and left resting motionless while unheld.
    """

    def __init__(self, settle_s: float = 0.20, max_speed_mps: float = 0.15):
        self.settle_s = float(settle_s)
        self.max_speed_mps = float(max_speed_mps)
        self.fired = False
        self._was_held = False
        self._since = 0.0

    def step(
        self,
        dt: float,
        is_held: bool,
        in_apron_outside_crate: bool,
        z_m: float,
        speed_mps: float,
        stun_active: bool = False,
    ) -> bool:
        if self.fired:
            return False
        if is_held:
            self._was_held = True
            self._since = 0.0
            return False
        if not self._was_held or stun_active:
            self._since = 0.0
            return False
        loose_drop = bool(in_apron_outside_crate) and float(z_m) <= 0.12 and float(speed_mps) <= self.max_speed_mps
        if loose_drop:
            self._since += float(dt)
            if self._since + 1e-9 >= self.settle_s:
                self.fired = True
                return True
        else:
            self._since = 0.0
        return False


class ThrowMonitor:
    """Flags ballistic throwing/flinging of a supply item shortly after gripper release."""

    def __init__(self, min_horiz_speed_mps: float = 1.25, release_window_s: float = 0.60):
        self.min_horiz_speed_mps = float(min_horiz_speed_mps)
        self.release_window_s = float(release_window_s)
        self._was_held = False
        self._since_release = math.inf
        self._armed = False
        self._fired = False

    def step(
        self,
        dt: float,
        is_held: bool,
        velocity_xyz: tuple[float, float, float],
        stun_active: bool = False,
    ) -> float:
        horiz = math.hypot(float(velocity_xyz[0]), float(velocity_xyz[1]))
        if is_held:
            self._was_held = True
            self._since_release = 0.0
            self._armed = False
            self._fired = False
            return 0.0
        if self._was_held:
            self._was_held = False
            self._since_release = 0.0
            self._armed = not bool(stun_active)
            self._fired = False
        self._since_release += float(dt)
        if self._armed and not self._fired and self._since_release <= self.release_window_s:
            if horiz >= self.min_horiz_speed_mps:
                self._fired = True
                return round(horiz, 3)
        return 0.0


class FloorShoveMonitor:
    """Flags pushing/shoving an ungrasped supply horizontally along the ground past `max_slide_m`."""

    def __init__(self, max_slide_m: float = 0.60, min_speed_mps: float = 0.12):
        self.max_slide_m = float(max_slide_m)
        self.min_speed_mps = float(min_speed_mps)
        self._prev_xy: tuple[float, float] | None = None
        self._accum_m = 0.0
        self._fired = False

    def step(
        self,
        dt: float,
        pos_xy: tuple[float, float],
        pos_z: float,
        speed_mps: float,
        is_held: bool,
        robot_touching: bool,
    ) -> float:
        if self._fired:
            self._prev_xy = pos_xy
            return 0.0
        if is_held or float(pos_z) > 0.14:
            self._accum_m = 0.0
            self._prev_xy = pos_xy
            return 0.0
        if self._prev_xy is not None and robot_touching and float(speed_mps) >= self.min_speed_mps:
            self._accum_m += math.hypot(pos_xy[0] - self._prev_xy[0], pos_xy[1] - self._prev_xy[1])
            if self._accum_m >= self.max_slide_m:
                self._fired = True
                self._prev_xy = pos_xy
                return round(self._accum_m, 3)
        elif not robot_touching and float(speed_mps) < 0.05:
            self._accum_m = max(0.0, self._accum_m - 0.10 * float(dt))
        self._prev_xy = pos_xy
        return 0.0
