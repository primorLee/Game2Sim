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


def heard(ear_xy, target_xy, target_speed_mps, radius_m, speed_thresh_mps):
    """Whether a character hears a moving robot within `radius_m` above `speed_thresh_mps`."""
    return math.hypot(target_xy[0] - ear_xy[0], target_xy[1] - ear_xy[1]) <= radius_m and target_speed_mps > speed_thresh_mps


def segment_hits_box2d(p0, p1, box_min, box_max):
    """Exact 2D slab intersection between closed segment p0->p1 and axis-aligned box [box_min, box_max]."""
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


def line_of_sight_blocked(eye_xy, target_xy, occluder_boxes):
    """Whether any 2D occluder box (low_xy, high_xy) intersects the ray segment eye_xy -> target_xy."""
    return any(segment_hits_box2d(eye_xy, target_xy, low, high) for low, high in occluder_boxes)


class PourMonitor:
    """Monitors continuous fuel pouring from one jerrycan into the generator intake funnel.

    Progress accumulates only while the can is held, its spout lies inside the intake volume,
    and its tilt from vertical is at least `tilt_min_deg`. Interrupting resets progress to 0,
    matching Left 4 Dead 2's gascan_use_duration rule.
    """

    def __init__(self, need_s, tilt_min_deg=55.0, grace_s=0.12):
        self.need_s = float(need_s)
        self.tilt_min_deg = float(tilt_min_deg)
        self.grace_s = float(grace_s)
        self.progress_s = 0.0
        self.active = False
        self.done = False
        self._gap_s = 0.0

    def step(self, dt, held, spout_in_funnel, tilt_deg):
        """Return 'started', 'interrupted', 'completed', or None."""
        if self.done:
            return None
        pouring_now = bool(held) and bool(spout_in_funnel) and (float(tilt_deg) >= self.tilt_min_deg)
        if pouring_now:
            self._gap_s = 0.0
            was_active = self.active
            self.active = True
            self.progress_s += dt
            if self.progress_s + 1e-9 >= self.need_s:
                self.done = True
                self.active = False
                return "completed"
            if not was_active:
                return "started"
            return None
        if self.active:
            self._gap_s += dt
            if self._gap_s + 1e-9 >= self.grace_s:
                self.active = False
                self.progress_s = 0.0
                self._gap_s = 0.0
                return "interrupted"
        return None


class ThrowMonitor:
    """Flags when a jerrycan is intentionally thrown/flung rather than gently placed or dropped on stun.

    Detects a high horizontal speed shortly after release (or a high horizontal velocity impulse while
    unheld near the robot) when no Infected strike stun just forced the gripper open.
    """

    def __init__(self, min_horiz_speed_mps=1.25, release_window_s=0.6):
        self.min_horiz_speed_mps = float(min_horiz_speed_mps)
        self.release_window_s = float(release_window_s)
        self._was_held = False
        self._since_release = math.inf
        self._armed = False
        self._fired_this_release = False

    def step(self, dt, held, velocity_xyz, stun_active=False):
        """Return horizontal speed in m/s once when a throw is detected, else 0.0."""
        horiz = math.hypot(velocity_xyz[0], velocity_xyz[1])
        if held:
            self._was_held = True
            self._since_release = 0.0
            self._armed = False
            self._fired_this_release = False
            return 0.0
        if self._was_held:
            self._was_held = False
            self._since_release = 0.0
            self._armed = not bool(stun_active)
            self._fired_this_release = False
        self._since_release += dt
        if self._armed and not self._fired_this_release and self._since_release <= self.release_window_s:
            if horiz >= self.min_horiz_speed_mps:
                self._fired_this_release = True
                return round(horiz, 3)
        return 0.0
