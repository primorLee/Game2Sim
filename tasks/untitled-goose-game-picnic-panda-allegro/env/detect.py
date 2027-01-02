"""Pure-Python motion-to-event detectors for Untitled Goose Game picnic."""

import math
from typing import Optional


class Held:
    """Fires "began" after condition stays true for start_s, "ended" after false for end_s."""

    def __init__(self, start_s=0.0, end_s=0.0):
        self.start_s, self.end_s = start_s, end_s
        self.on, self._since = False, 0.0

    def step(self, dt, true):
        if bool(true) == self.on:
            self._since = 0.0
            return None
        self._since += dt
        if self._since + 1e-9 < (self.start_s if true else self.end_s):
            return None
        self.on, self._since = bool(true), 0.0
        return "began" if self.on else "ended"


class Hits:
    """Detects speed jumps during contact."""

    def __init__(self, step_s, least, window_s=0.02, turns=False, gravity=(0.0, 0.0, -9.81)):
        self.step_s, self.least, self.turns, self.gravity = step_s, least, turns, gravity
        self.window = max(1, round(window_s / step_s))
        self._past, self._peak, self._open = [], 0.0, 0

    def step(self, velocity, touched):
        jolt, contact = 0.0, bool(touched)
        for steps, (before, touched_before) in enumerate(reversed(self._past), start=1):
            falling = [v + g * self.step_s * steps for v, g in zip(before, self.gravity)]
            if contact:
                jolt = max(jolt, min(self._change(velocity, before), self._change(velocity, falling)))
            contact = contact or touched_before
        self._past = [*self._past, (tuple(velocity), bool(touched))][-self.window:]
        if jolt >= self.least or self._open:
            self._peak, self._open = max(self._peak, jolt), self._open + 1
            if self._open > self.window:
                peak, self._peak, self._open = self._peak, 0.0, 0
                return peak
        return 0.0

    def _change(self, now, before):
        return math.dist(now, before) if self.turns else abs(math.hypot(*now) - math.hypot(*before))


def seen(eye, facing, target, reach, half_angle_deg, blocked=False):
    """Returns True when target lies inside the sight cone and unobstructed."""
    line = [t - e for t, e in zip(target, eye)]
    far = math.hypot(*line)
    if blocked or far > reach:
        return False
    if far == 0:
        return True
    turn = sum(a * b for a, b in zip(line, facing)) / (far * math.hypot(*facing))
    return turn >= math.cos(math.radians(half_angle_deg))


def inside_xy(point, center_xy, half_xy):
    return (
        abs(point[0] - center_xy[0]) <= half_xy[0]
        and abs(point[1] - center_xy[1]) <= half_xy[1]
    )


class CrossingTracker:
    """Detects when an item crosses from garden yard (x <= divider_x) to picnic lawn (x > divider_x)."""

    def __init__(self, divider_x: float = 0.40, gate_half_y: float = 0.46):
        self.divider_x = divider_x
        self.gate_half_y = gate_half_y
        self._prev_x: Optional[float] = None

    def step(self, x: float, y: float, gate_opened: bool) -> Optional[str]:
        ev = None
        if self._prev_x is not None and self._prev_x <= self.divider_x and x > self.divider_x:
            if abs(y) <= self.gate_half_y and gate_opened:
                ev = "gate_pass"
            else:
                ev = "over_hedge_pass"
        self._prev_x = x
        return ev
