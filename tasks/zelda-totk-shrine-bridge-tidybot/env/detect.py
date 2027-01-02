"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every step of physics. They say that something happened. What it costs or earns is
decided in rules.py. All of them follow one object, so make one for each.
"""

import math


class Held:
    """A condition begins to count once it has been true for `start_s`, and stops once it has been false for `end_s`.

    Placed      inside the area, let go of, and slower than 0.05 m/s
    Picked up   off its support and in contact with the gripper
    Pressed     the button is in by most of its travel
    Noticed     seen() below, for as long as the character needs
    """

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


class Hits:
    """How hard an object is hit, as the change of its speed within `window_s` while something touches it.

    A rigid contact lasts a step or two, so its force grows when the time step shrinks. The change of
    speed stays about the same. What an arm does on purpose takes much longer than the window.
    What gravity adds is left out. With `turns`, a change of direction counts as well, as when a ball
    bounces off a wall without losing speed.
    """

    def __init__(self, step_s, least, window_s=0.02, turns=False, gravity=(0.0, 0.0, -9.81)):
        self.step_s, self.least, self.turns, self.gravity = step_s, least, turns, gravity
        self.window = max(1, round(window_s / step_s))
        self._past, self._peak, self._open = [], 0.0, 0

    def step(self, velocity, touched):
        """Returns the change of speed in m/s, once for each hit of at least `least`, and otherwise 0."""
        jolt, contact = 0.0, bool(touched)
        for steps, (before, touched_before) in enumerate(reversed(self._past), start=1):
            falling = [v + g * self.step_s * steps for v, g in zip(before, self.gravity)]
            if contact:  # an object at rest does not fall, so the smaller change of the two is the right one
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
        """Call this after you put the object somewhere else, because that is no hit."""
        self._past, self._peak, self._open = [], 0.0, 0

    def _change(self, now, before):
        return math.dist(now, before) if self.turns else abs(math.hypot(*now) - math.hypot(*before))


class Strikes:
    """Counts the blows of a tool, as in mining or chopping. The tool has to come off before the next blow counts."""

    def __init__(self, least_speed, apart_s=0.1):
        self.least_speed, self.apart_s = least_speed, apart_s
        self._free, self._before = math.inf, 0.0

    def step(self, dt, touching, closing_speed):
        """`closing_speed` is how fast the tool moves toward the target, in m/s. Returns True once per blow."""
        # the contact has already slowed the tool in this step, so the step before counts too
        blow = touching and self._free >= self.apart_s and max(self._before, closing_speed) >= self.least_speed
        self._free = 0.0 if touching else self._free + dt
        self._before = closing_speed
        return bool(blow)


class Coverage:
    """How much of a surface is done, as in washing, painting, or mowing. The surface is split into cells."""

    def __init__(self, cells, need_s=0.0):
        self.left, self.done, self.need_s = {cell: need_s for cell in cells}, set(), need_s

    def step(self, dt, reached):
        """`reached` are the cells the tool reaches now with nothing in between. Returns the cells that just got done."""
        new = []
        for cell in dict.fromkeys(reached):  # several rays on one cell count once
            if cell in self.left:
                self.left[cell] -= dt
                if self.left[cell] <= 1e-9:
                    del self.left[cell]
                    self.done.add(cell)
                    new.append(cell)
        return new

    def share(self):
        return len(self.done) / (len(self.done) + len(self.left))


class AirborneThrow:
    """Fires once when an object previously handled by the robot flies freely above a horizontal speed limit."""

    def __init__(self, min_horiz_speed=1.25, hold_s=0.04, grace_s=1.0):
        self.min_horiz_speed = min_horiz_speed
        self.hold_s = hold_s
        self.grace_s = grace_s
        self._since_handled = math.inf
        self._air_s = 0.0
        self.fired = False

    def step(self, dt, velocity, touching_robot, touching_world):
        """Returns horizontal speed (float) once when a thrown trajectory is confirmed, else 0.0."""
        if touching_robot:
            self._since_handled = 0.0
            self._air_s = 0.0
            return 0.0
        self._since_handled += dt
        if self.fired or self._since_handled > self.grace_s or touching_world:
            self._air_s = 0.0
            return 0.0
        horiz = math.hypot(velocity[0], velocity[1])
        if horiz >= self.min_horiz_speed:
            self._air_s += dt
            if self._air_s + 1e-9 >= self.hold_s:
                self.fired = True
                return horiz
        else:
            self._air_s = 0.0
        return 0.0


def seen(eye, facing, target, reach, half_angle_deg, blocked=False):
    """Whether a character sees a point. `blocked` tells whether something stands in between, from a ray test."""
    line = [t - e for t, e in zip(target, eye)]
    far = math.hypot(*line)
    if blocked or far > reach:
        return False
    if far == 0:
        return True
    turn = sum(a * b for a, b in zip(line, facing)) / (far * math.hypot(*facing))
    return turn >= math.cos(math.radians(half_angle_deg))


def inside(point, low, high):
    """Whether a point is inside a box given by two corners."""
    return all(a <= p <= b for p, a, b in zip(point, low, high))
