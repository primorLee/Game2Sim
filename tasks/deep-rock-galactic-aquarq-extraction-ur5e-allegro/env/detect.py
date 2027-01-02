"""Pure-Python physical event detectors for Deep Rock Galactic Aquarq Extraction.

Zero simulator imports so every detector is unit-tested standalone under Python `-S`.
Detectors report physical facts (`began`, `ended`, speeds, distances, occlusion);
`env/rules.py` decides what each event changes and scores.
"""

from __future__ import annotations

import math


def wrap_angle(angle: float) -> float:
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


def segment_hits_aabb(
    p0: tuple[float, float],
    p1: tuple[float, float],
    box: tuple[float, float, float, float],
    eps: float = 1e-9,
) -> bool:
    """Slab test: True iff closed 2D segment p0->p1 intersects AABB (xmin, ymin, xmax, ymax)."""
    x0, y0 = float(p0[0]), float(p0[1])
    x1, y1 = float(p1[0]), float(p1[1])
    xmin, ymin, xmax, ymax = float(box[0]), float(box[1]), float(box[2]), float(box[3])
    dx, dy = x1 - x0, y1 - y0
    tmin, tmax = 0.0, 1.0

    for origin, delta, lo, hi in ((x0, dx, xmin, xmax), (y0, dy, ymin, ymax)):
        if abs(delta) < eps:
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


def has_line_of_sight(
    p0: tuple[float, float],
    p1: tuple[float, float],
    occluders: list[tuple[float, float, float, float]],
) -> bool:
    """Return True if segment p0->p1 is not blocked by any solid occluder AABB."""
    for box in occluders:
        if segment_hits_aabb(p0, p1, box):
            return False
    return True


def point_in_glyphid_danger(
    robot_xy: tuple[float, float],
    glyphid_xy: tuple[float, float],
    glyphid_yaw: float,
    occluders: list[tuple[float, float, float, float]],
    cone_range_m: float = 2.25,
    cone_half_angle_rad: float = math.radians(45.0),
    prox_radius_m: float = 1.15,
) -> tuple[bool, str, float]:
    """Check if `robot_xy` lies inside the Glyphid Praetorian's unoccluded danger zone.

    Returns `(in_danger, mode, distance_m)` where `mode` is `'proximity'`,
    `'vision_cone'`, or `'clear'`.
    """
    dx = float(robot_xy[0]) - float(glyphid_xy[0])
    dy = float(robot_xy[1]) - float(glyphid_xy[1])
    dist = math.hypot(dx, dy)
    if dist > max(cone_range_m, prox_radius_m):
        return False, "clear", dist

    if not has_line_of_sight(glyphid_xy, robot_xy, occluders):
        return False, "occluded", dist

    if dist <= prox_radius_m:
        return True, "proximity", dist

    bearing = math.atan2(dy, dx)
    dtheta = abs(wrap_angle(bearing - float(glyphid_yaw)))
    if dist <= cone_range_m and dtheta <= cone_half_angle_rad:
        return True, "vision_cone", dist
    return False, "clear", dist


class Held:
    """Hysteresis state debounce timer (fires 'began' after start_s, 'ended' after end_s)."""

    def __init__(self, start_s: float = 0.05, end_s: float = 0.08):
        self.start_s = float(start_s)
        self.end_s = float(end_s)
        self.on = False
        self._acc = 0.0

    def step(self, dt: float, active: bool) -> str | None:
        if not self.on:
            if active:
                self._acc += dt
                if self._acc >= self.start_s - 1e-9:
                    self.on = True
                    self._acc = 0.0
                    return "began"
            else:
                self._acc = 0.0
        else:
            if not active:
                self._acc += dt
                if self._acc >= self.end_s - 1e-9:
                    self.on = False
                    self._acc = 0.0
                    return "ended"
            else:
                self._acc = 0.0
        return None


class PocketExtractMonitor:
    """Fires once when an Aquarq crystal is physically lifted out of its basalt mineral pocket."""

    def __init__(self, clear_z_m: float = 0.20, hold_s: float = 0.06):
        self.clear_z_m = float(clear_z_m)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.extracted = False

    def step(self, dt: float, crystal_z: float, is_held: bool) -> bool:
        if self.extracted:
            return False
        lifted = bool(is_held) and float(crystal_z) >= self.clear_z_m
        if self._held.step(dt, lifted) == "began":
            self.extracted = True
            return True
        return False


class HopperDepositMonitor:
    """Detects when an ungrasped Aquarq settles stationary inside the Minehead deposit hopper."""

    def __init__(
        self,
        hopper_aabb: tuple[float, float, float, float],
        chute_centers: list[tuple[str, float, float]],
        z_range: tuple[float, float] = (0.10, 0.36),
        max_speed_mps: float = 0.16,
        hold_s: float = 0.15,
    ):
        self.hopper_aabb = tuple(float(v) for v in hopper_aabb)
        self.chute_centers = [(str(n), float(x), float(y)) for n, x, y in chute_centers]
        self.z_lo, self.z_hi = float(z_range[0]), float(z_range[1])
        self.max_speed_mps = float(max_speed_mps)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.deposited = False

    def _nearest_chute(self, x: float, y: float) -> str:
        best_name = "hopper"
        best_d = 1e9
        for name, cx, cy in self.chute_centers:
            d = math.hypot(x - cx, y - cy)
            if d < best_d:
                best_d = d
                best_name = name
        return best_name

    def step(
        self,
        dt: float,
        pos_xyz: tuple[float, float, float],
        speed_mps: float,
        is_held: bool,
    ) -> str | None:
        if self.deposited:
            return None
        x, y, z = float(pos_xyz[0]), float(pos_xyz[1]), float(pos_xyz[2])
        xmin, ymin, xmax, ymax = self.hopper_aabb
        in_hopper = (
            (xmin <= x <= xmax)
            and (ymin <= y <= ymax)
            and (self.z_lo <= z <= self.z_hi)
            and (float(speed_mps) <= self.max_speed_mps)
            and (not is_held)
        )
        if self._held.step(dt, in_hopper) == "began":
            self.deposited = True
            return self._nearest_chute(x, y)
        return None


class ThrowMonitor:
    """Detects prohibited ballistic hurling of an Aquarq crystal upon gripper release."""

    def __init__(self, min_horiz_speed_mps: float = 1.05, window_s: float = 0.25):
        self.min_horiz_speed_mps = float(min_horiz_speed_mps)
        self.window_s = float(window_s)
        self._was_held = False
        self._since_release = 999.0
        self._armed = False
        self.fired = False

    def step(
        self,
        dt: float,
        is_held: bool,
        velocity_xyz: tuple[float, float, float],
        pos_z: float,
    ) -> float:
        if is_held:
            self._was_held = True
            self._since_release = 0.0
            self._armed = False
            return 0.0

        if self._was_held:
            self._was_held = False
            self._since_release = 0.0
            self._armed = True

        if not self._armed:
            return 0.0

        self._since_release += dt
        if self._since_release > self.window_s:
            self._armed = False
            return 0.0

        vh = math.hypot(float(velocity_xyz[0]), float(velocity_xyz[1]))
        if vh >= self.min_horiz_speed_mps and float(pos_z) >= 0.14 and not self.fired:
            self.fired = True
            self._armed = False
            return vh
        return 0.0


class FloorShoveMonitor:
    """Detects pushing an ungrasped Aquarq crystal across the cavern floor with the robot."""

    def __init__(self, max_slide_m: float = 0.55):
        self.max_slide_m = float(max_slide_m)
        self._prev_xy: tuple[float, float] | None = None
        self._accum = 0.0
        self.fired = False

    def step(
        self,
        dt: float,
        pos_xy: tuple[float, float],
        pos_z: float,
        speed_mps: float,
        is_held: bool,
        robot_touching: bool,
    ) -> float:
        del dt
        cur = (float(pos_xy[0]), float(pos_xy[1]))
        if is_held or float(pos_z) > 0.12:
            self._prev_xy = cur
            return 0.0
        if self._prev_xy is not None and robot_touching and float(speed_mps) > 0.08:
            self._accum += math.hypot(cur[0] - self._prev_xy[0], cur[1] - self._prev_xy[1])
        self._prev_xy = cur
        if self._accum >= self.max_slide_m and not self.fired:
            self.fired = True
            return round(self._accum, 3)
        return 0.0


class GlyphidVisionMonitor:
    """Stateful debounced Praetorian threat-zone detector with solid cover occlusion."""

    def __init__(
        self,
        cone_range_m: float = 2.25,
        cone_half_angle_rad: float = math.radians(45.0),
        prox_radius_m: float = 1.15,
        hold_s: float = 0.06,
    ):
        self.cone_range_m = float(cone_range_m)
        self.cone_half_angle_rad = float(cone_half_angle_rad)
        self.prox_radius_m = float(prox_radius_m)
        self._held = Held(start_s=hold_s, end_s=0.05)

    def step(
        self,
        dt: float,
        robot_xy: tuple[float, float],
        glyphid_xy: tuple[float, float],
        glyphid_yaw: float,
        occluders: list[tuple[float, float, float, float]],
    ) -> tuple[bool, str, float]:
        in_danger, mode, dist = point_in_glyphid_danger(
            robot_xy,
            glyphid_xy,
            glyphid_yaw,
            occluders,
            cone_range_m=self.cone_range_m,
            cone_half_angle_rad=self.cone_half_angle_rad,
            prox_radius_m=self.prox_radius_m,
        )
        ev = self._held.step(dt, in_danger)
        return (ev == "began"), mode, dist


class LaunchButtonMonitor:
    """Detects physical depression of the spring-loaded Minehead Launch Button."""

    def __init__(self, depth_thresh_m: float = 0.022, hold_s: float = 0.10):
        self.depth_thresh_m = float(depth_thresh_m)
        self._held = Held(start_s=hold_s, end_s=0.06)

    def step(self, dt: float, depth_m: float) -> bool:
        return self._held.step(dt, float(depth_m) >= self.depth_thresh_m) == "began"
