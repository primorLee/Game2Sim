"""Deterministic motor references, adapted from the Game2Sim mobile Panda controller.

The baselines use surveyed docking locations. The arm never reads a body
pose or a contact. Closed-loop braking uses the base encoders alone.
"""

from math import ceil, cos, dist, pi, sin, sqrt
from typing import NamedTuple

from env.fixtures import BASIN_Z, GRIP_Z, LEVER_R, PIVOT_Z, PLINTH_Z, ROLLER_R
from env.layout import CRATE, PIVOT_BACK, RADIUS, REACH, lever_stand
from env.robot import CARRY_Z, CLOSE, CONTROL_S, JOINTS, OPEN, initial, posture


class Command(NamedTuple):
    q: tuple
    dq: tuple
    action: str


ZERO = (0.0,) * len(JOINTS)


def ease(u):
    return u**3 * (10 + u * (-15 + 6 * u))


def blend_samples(seconds):
    """Quintic blend sampled once per motor command, including the endpoint."""
    steps = max(1, ceil(seconds / CONTROL_S))
    for k in range(1, steps + 1):
        yield ease(k / steps)


def ramp(length, speed, acceleration):
    """Trapezoid with bounded acceleration, exact end and zero speed at both ends."""
    if length < 1e-7:
        return 0.0, lambda t: 1.0
    v = min(speed, sqrt(acceleration * length))
    dt = v / acceleration
    duration = length / v + dt

    def fraction(t):
        t = min(t, duration)
        if t <= dt:
            return 0.5 * acceleration * t**2 / length
        if t > duration - dt:
            return 1 - 0.5 * acceleration * (duration - t) ** 2 / length
        return v * (t - dt / 2) / length

    return duration, fraction


class Panda:
    def __init__(self, layout, index, encoder):
        self.layout, self.encoder = layout, encoder
        self.index = index
        self.stations = layout["stations"]
        self.q = initial(layout["robots"][index])
        self.z, self.reach = CARRY_Z, REACH
        self.action = "idle"

    def _command(self, q):
        speed = tuple((b - a) / CONTROL_S for a, b in zip(self.q, q))
        self.q = q
        return Command(q, speed, self.action)

    def wait(self, seconds, action=None):
        for _ in range(round(seconds / CONTROL_S)):
            yield Command(self.q, ZERO, action or self.action)

    def _blend(self, seconds, func):
        for u in blend_samples(seconds):
            yield self._command(func(u))

    def _tool(self, z, reach=REACH, minimum=0.36):
        """Solve the full path before either robot moves. Even reachable endpoints
        can straddle a joint limit near the column. Commit only consumed samples.
        """
        start, r = self.z, self.reach
        delta = dist((start, r), (z, reach))
        seconds = max(minimum, 1.875 * delta / 0.47, sqrt(5.774 * delta / 2.1))
        path = []
        for u in blend_samples(seconds):
            h, radius = start + (z - start) * u, r + (reach - r) * u
            q = posture(*self.q[:3], h, self.q[-1], radius)
            path.append((h, radius, q))

        def move():
            for h, radius, q in path:
                self.z, self.reach = h, radius
                yield self._command(q)
            self.z, self.reach = z, reach
            yield from self.wait(0.10)

        return move()

    def _fingers(self, gap):
        start = self.q[-1]
        if abs(start - gap) > 1e-6:
            yield from self._blend(
                max(0.32, abs(gap - start) * 1.875 / 0.16),
                lambda u: (*self.q[:-2], *((start + (gap - start) * u,) * 2)),
            )
            yield from self.wait(0.16)

    def drive_to(self, x, y, yaw=0.0, finger=None, speed=0.69, acceleration=1.13):
        self.action = "drive"
        a, b, c = self.q[:3]
        start_gap = self.q[-1]
        end_gap = start_gap if finger is None else finger
        trans, shift = ramp(dist((a, b), (x, y)), speed, acceleration)
        turn, swivel = ramp(abs(yaw - c), 1.35, 2.3)
        duration = max(trans, turn, 0.48 if start_gap != end_gap else 0.0)
        if duration < 0.0001:
            return
        # Synchronise yaw and translation. A longer turn spreads the base motion out.
        steps = ceil(duration / CONTROL_S)
        for k in range(1, steps + 1):
            u = k / steps
            s, t = shift(u * trans), swivel(u * turn)
            g = start_gap + (end_gap - start_gap) * ease(u)
            yield self._command(
                (
                    a + (x - a) * s,
                    b + (y - b) * s,
                    c + (yaw - c) * t,
                    *self.q[3:-2],
                    g,
                    g,
                )
            )
            while dist(self.encoder()[:2], self.q[:2]) > 0.13:
                yield from self.wait(0.10, "drive blocked")
        yield from self.wait(0.18)

    def waypoints(self, *points):
        for point in points:
            yield from self.drive_to(*point)

    def press(self, plate):
        yield from self.drive_to(*self.stations[plate])
        yield from self.wait(0.08, "press " + plate)

    def grasp(self, gem):
        x, y = self.stations[gem]
        yield from self.drive_to(x - REACH, y, finger=OPEN)
        self.action = "grasp " + gem
        seat = PLINTH_Z + GRIP_Z
        yield from self._tool(seat)
        yield from self._fingers(CLOSE)
        yield from self._tool(CARRY_Z)
        yield from self.wait(0.38)

    def carry_to(self, x, y):
        """A conservative stop-to-stop translation with the fingers still loaded."""
        yield from self.drive_to(x, y, speed=0.50, acceleration=0.84)

    def deposit(self, basin):
        """Lower inside the lip, open a few mm above the bed and retract."""
        x, y = self.stations[basin]
        yield from self.carry_to(x - REACH, y)
        self.action = "deposit " + basin
        yield from self._tool(BASIN_Z + GRIP_Z + 0.003)
        yield from self._fingers(OPEN)
        yield from self.wait(0.35)
        yield from self._tool(CARRY_Z)

    def pull(self):
        """Follow the hinged roller towards the chassis and down through the detent."""
        yield from self.drive_to(*lever_stand(self.layout), finger=0.005)
        self.action = "pull temple_lever"

        def stroke(u):
            angle = -pi / 4 + u * (pi / 4 + 48 * pi / 180)
            h = PIVOT_Z - sin(angle) * LEVER_R + ROLLER_R + 0.011 - 0.005 * u
            reach = REACH + PIVOT_BACK - cos(angle) * LEVER_R
            return posture(*self.q[:3], h, self.q[-1], reach)

        yield from self._tool(
            PIVOT_Z + LEVER_R * sin(pi / 4) + ROLLER_R + 0.011,
            REACH + PIVOT_BACK - cos(pi / 4) * LEVER_R,
        )
        yield from self._blend(1.48, stroke)
        yield from self.wait(0.35)
        self.z, self.reach = (
            PIVOT_Z - LEVER_R * sin(48 * pi / 180) + ROLLER_R + 0.006,
            REACH + PIVOT_BACK - LEVER_R * cos(48 * pi / 180),
        )
        yield from self._tool(CARRY_Z)
        yield from self._fingers(OPEN)

    def push(self):
        x, y = self.stations["stone_crate"]
        goal = self.stations["plate_c"][0] - RADIUS - CRATE + 0.005
        # Brake before contact. Take up the final millimetres slowly so
        # the initial impulse cannot substitute for a sustained push.
        bumper = x - RADIUS - CRATE
        yield from self.drive_to(bumper - 0.006, y)
        for target, speed in ((bumper + 0.004, 0.022), (goal, 0.205)):
            for command in self.drive_to(target, y, speed=speed, acceleration=0.63):
                yield command._replace(action="push stone_crate")
        yield from self.wait(0.58, "push stone_crate")
        yield from self.drive_to(goal - 0.39, y)
