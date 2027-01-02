"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every step of physics. They say that something happened. What it costs or earns is
decided in rules.py. All of them follow one object, so make one for each.
"""

import math

from env.rules import NUMBERS


def inside_box(point, low, high):
    """Whether a point is inside an axis-aligned box given by two corners."""
    return all(a <= p <= b for p, a, b in zip(point, low, high))


class Held:
    """A condition begins to count once it has been true for `start_s`, and stops once it has been false for `end_s`."""

    def __init__(self, start_s=0.0, end_s=0.0):
        self.start_s, self.end_s = start_s, end_s
        self.on, self._since = False, 0.0

    def step(self, dt, true):
        """Returns "began" or "ended" once, when it happens, and otherwise None."""
        if bool(true) == self.on:
            self._since = 0.0
            return None
        self._since += dt
        if self._since + 1e-9 < (self.start_s if true else self.end_s):
            return None
        self.on, self._since = bool(true), 0.0
        return "began" if self.on else "ended"


class BrushGrip:
    """The gripper closes on the brush handle and the brush leaves its dock."""

    def __init__(self, start_s=0.08, end_s=0.05):
        self.start_s, self.end_s = start_s, end_s
        self.picked = False
        self._since = 0.0

    def step(self, dt, fingers_in_contact, lifted_off_dock):
        held = bool(fingers_in_contact) and bool(lifted_off_dock)
        if not self.picked:
            if held:
                self._since += dt
                if self._since + 1e-9 >= self.start_s:
                    self.picked = True
                    self._since = 0.0
                    return "picked"
            else:
                self._since = 0.0
            return None
        if not fingers_in_contact:
            self._since += dt
            if self._since + 1e-9 >= self.end_s:
                self.picked = False
                self._since = 0.0
                return "released"
        else:
            self._since = 0.0
        return None


class BrushSweep:
    """The brush alone pushes a sample far enough toward its recovery gate for long enough."""

    def __init__(self, dwell_s=None, min_disp_m=None):
        self.dwell_s = NUMBERS["brush_contact_dwell_s"][1] if dwell_s is None else dwell_s
        self.min_disp_m = NUMBERS["sweep_displacement_m"][1] if min_disp_m is None else min_disp_m
        self.fired = False
        self._since = 0.0

    def step(self, dt, brush_contact, direct_contact, displacement_to_gate_m):
        if self.fired:
            return False
        ok = (
            bool(brush_contact)
            and not bool(direct_contact)
            and float(displacement_to_gate_m) >= self.min_disp_m
        )
        self._since = self._since + dt if ok else 0.0
        if self._since + 1e-9 >= self.dwell_s:
            self.fired = True
            return True
        return False


class DirectContact:
    """A robot hand (not the brush) touches, lifts, or drags a dust sample."""

    def __init__(self, dwell_s=0.03, lift_m=0.008, disp_m=0.015):
        self.dwell_s, self.lift_m, self.disp_m = dwell_s, lift_m, disp_m
        self.fired = False
        self._since = 0.0

    def step(self, dt, hand_contacts, lifted, displaced):
        if self.fired:
            return False
        touched = int(hand_contacts) >= 1
        if touched:
            self._since += dt
        else:
            self._since = 0.0
        if touched and (
            self._since + 1e-9 >= self.dwell_s or bool(lifted) or bool(displaced)
        ):
            self.fired = True
            return True
        return False


class IntakeGate:
    """A sample rests free and slow inside its recovery gate volume."""

    def __init__(self, dwell_s=None, max_speed=0.5):
        self.dwell_s = NUMBERS["intake_dwell_s"][1] if dwell_s is None else dwell_s
        self.max_speed = max_speed
        self.fired = False
        self._since = 0.0

    def step(self, dt, inside_gate_volume, robot_or_brush_contacts, speed):
        if self.fired:
            return False
        ok = (
            bool(inside_gate_volume)
            and int(robot_or_brush_contacts) == 0
            and float(speed) <= self.max_speed
        )
        self._since = self._since + dt if ok else 0.0
        if self._since + 1e-9 >= self.dwell_s:
            self.fired = True
            return True
        return False


class LatchPress:
    """The canister latch is pushed through most of its stroke and held there."""

    def __init__(self, travel_m=None, frac=None, dwell_s=None):
        self.travel_m = NUMBERS["latch_travel_m"][1] if travel_m is None else travel_m
        self.frac = NUMBERS["latch_press_frac"][1] if frac is None else frac
        self.dwell_s = NUMBERS["latch_dwell_s"][1] if dwell_s is None else dwell_s
        self.fired = False
        self._since = 0.0

    def step(self, dt, travel):
        if self.fired:
            return False
        ok = float(travel) >= self.frac * self.travel_m - 1e-9
        self._since = self._since + dt if ok else 0.0
        if self._since + 1e-9 >= self.dwell_s:
            self.fired = True
            return True
        return False


class LeftCell:
    """Something that belongs in the processing cell has left it."""

    def __init__(self, dwell_s=0.05):
        self.dwell_s = dwell_s
        self.fired = False
        self._since = 0.0

    def step(self, dt, outside_bounds):
        if self.fired:
            return False
        self._since = self._since + dt if bool(outside_bounds) else 0.0
        if self._since + 1e-9 >= self.dwell_s:
            self.fired = True
            return True
        return False


class Hits:
    """How hard an object is hit, as the change of its speed within `window_s` while something touches it."""

    def __init__(self, step_s, least, window_s=0.02, turns=False, gravity=(0.0, 0.0, -1.62)):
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

    def forget(self):
        self._past, self._peak, self._open = [], 0.0, 0

    def _change(self, now, before):
        return math.dist(now, before) if self.turns else abs(math.hypot(*now) - math.hypot(*before))
