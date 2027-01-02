"""Physical motion-to-event detectors for ARK: Survival Ascended beach shelter building.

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


class Hits:
    """Speed-change impulse detector within `window_s` while touching (gravity compensated)."""

    def __init__(
        self,
        step_s: float,
        least: float,
        window_s: float = 0.02,
        turns: bool = False,
        gravity: tuple[float, float, float] = (0.0, 0.0, -9.81),
    ):
        self.step_s = float(step_s)
        self.least = float(least)
        self.turns = bool(turns)
        self.gravity = gravity
        self.window = max(1, round(window_s / step_s))
        self._past: list[tuple[tuple[float, float, float], bool]] = []
        self._peak = 0.0
        self._open = 0

    def step(self, velocity: tuple[float, float, float], touched: bool) -> float:
        jolt, contact = 0.0, bool(touched)
        for steps, (before, touched_before) in enumerate(reversed(self._past), start=1):
            falling = tuple(v + g * self.step_s * steps for v, g in zip(before, self.gravity))
            if contact:
                jolt = max(jolt, min(self._change(velocity, before), self._change(velocity, falling)))
            contact = contact or touched_before
        self._past = [*self._past, (tuple(velocity), bool(touched))][-self.window :]
        if jolt >= self.least or self._open:
            self._peak, self._open = max(self._peak, jolt), self._open + 1
            if self._open > self.window:
                peak, self._peak, self._open = self._peak, 0.0, 0
                return peak
        return 0.0

    def forget(self) -> None:
        self._past, self._peak, self._open = [], 0.0, 0

    def _change(self, now, before) -> float:
        if self.turns:
            return math.dist(now, before)
        return abs(math.hypot(*now) - math.hypot(*before))


class Strikes:
    """Counts discrete impacts separated by at least `apart_s` out of contact."""

    def __init__(self, least_speed: float, apart_s: float = 0.1):
        self.least_speed = float(least_speed)
        self.apart_s = float(apart_s)
        self._free = math.inf
        self._before = 0.0

    def step(self, dt: float, touching: bool, closing_speed: float) -> bool:
        blow = touching and self._free >= self.apart_s and max(self._before, closing_speed) >= self.least_speed
        self._free = 0.0 if touching else self._free + dt
        self._before = float(closing_speed)
        return bool(blow)


class Coverage:
    """Tracks surface coverage over discrete cells with optional dwell time `need_s`."""

    def __init__(self, cells, need_s: float = 0.0):
        self.left = {cell: float(need_s) for cell in cells}
        self.done: set = set()
        self.need_s = float(need_s)

    def step(self, dt: float, reached) -> list:
        new = []
        for cell in dict.fromkeys(reached):
            if cell in self.left:
                self.left[cell] -= dt
                if self.left[cell] <= 1e-9:
                    del self.left[cell]
                    self.done.add(cell)
                    new.append(cell)
        return new

    def share(self) -> float:
        total = len(self.done) + len(self.left)
        return len(self.done) / total if total else 0.0


class ShelterSlotMonitor:
    """Detects when a matching wall beam or thatch door panel rests cleanly upright inside a shelter slot."""

    def __init__(
        self,
        expected_kind: str,
        hold_s: float = 0.15,
        max_speed_mps: float = 0.10,
        max_tilt_deg: float = 18.0,
        max_z_m: float = 0.06,
        slot_half_x: float = 0.18,
        slot_half_y: float = 0.14,
    ):
        self.expected_kind = str(expected_kind)
        self._held = Held(start_s=hold_s, end_s=0.10)
        self.max_speed_mps = float(max_speed_mps)
        self.max_tilt_deg = float(max_tilt_deg)
        self.max_z_m = float(max_z_m)
        self.slot_half_x = float(slot_half_x)
        self.slot_half_y = float(slot_half_y)
        self.seated_material: str | None = None

    def step(
        self,
        dt: float,
        material_name: str | None,
        material_kind: str | None,
        rel_xy: tuple[float, float] | None,
        z_m: float,
        tilt_deg: float,
        speed_mps: float,
        is_held: bool,
    ) -> str | None:
        """Return `material_name` once when cleanly seated and stationary inside the recessed slot."""
        if self.seated_material is not None:
            return None
        valid = (
            material_name is not None
            and material_kind == self.expected_kind
            and rel_xy is not None
            and (not is_held)
            and abs(rel_xy[0]) <= self.slot_half_x
            and abs(rel_xy[1]) <= self.slot_half_y
            and (-0.03 <= z_m <= self.max_z_m)
            and tilt_deg <= self.max_tilt_deg
            and speed_mps <= self.max_speed_mps
        )
        if self._held.step(dt, valid) == "began":
            self.seated_material = material_name
            return material_name
        return None


class FloorShoveMonitor:
    """Detects prohibited pushing/shoving of an ungrasped shelter material across the beach sand."""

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
    """Detects ballistic release of a shelter material with horizontal speed above `min_horiz_speed_mps`."""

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
    """Return True if any solid coastal basalt ridge AABB blocks the 2D sight line."""
    for box_min, box_max in occluders:
        if segment_hits_aabb_2d(eye_xy, target_xy, box_min, box_max):
            return True
    return False


def seen(eye, facing, target, reach: float, half_angle_deg: float, blocked: bool = False) -> bool:
    """Whether `eye` looking along `facing` sees `target` within cone and reach."""
    line = [t - e for t, e in zip(target, eye)]
    far = math.hypot(*line)
    if blocked or far > reach:
        return False
    if far == 0.0:
        return True
    turn = sum(a * b for a, b in zip(line, facing)) / (far * math.hypot(*facing))
    return turn >= math.cos(math.radians(half_angle_deg))


def inside(point, low, high) -> bool:
    """Whether a point lies inside an axis-aligned box `[low, high]`."""
    return all(a <= p <= b for p, a, b in zip(point, low, high))
