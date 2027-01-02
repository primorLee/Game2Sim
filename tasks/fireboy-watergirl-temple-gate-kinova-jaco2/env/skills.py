"""Deterministic motor references, adapted from the Game2Sim mobile controller.

The baselines use surveyed docking locations. The arm never reads a body
pose or a contact. Closed-loop braking uses only base and arm encoders.
"""

from math import ceil, cos, dist, pi, sin, sqrt
from typing import NamedTuple

from env.fixtures import BASIN_Z, GRIP_Z, LEVER_R, PIVOT_Z, PLINTH_Z, ROLLER_R
from env.layout import CRATE, PIVOT_BACK, RADIUS, REACH, lever_stand
from env.robot import (
    ARM_SPEED,
    CARRY_Z,
    CLOSE,
    CONTROL_S,
    JOINTS,
    OPEN,
    aperture,
    fingers,
    initial,
    posture,
)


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


class Jaco:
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

    def _path(self, seconds, at):
        """Preflight the entire arc and stretch it to the slowest axis."""
        caps = (0.30, *ARM_SPEED)
        for _ in range(5):
            path = [at(u) for u in blend_samples(seconds)]
            scale = max(
                abs(b - a) / (CONTROL_S * v)
                for start, end in zip([self.q] + path, path)
                for a, b, v in zip(start[3:11], end[3:11], caps)
            )
            if scale < 0.95:
                return path
            seconds *= scale / 0.90
        raise ValueError("discontinuous arm path")

    def _tool(self, z, reach=REACH, minimum=0.36):
        """Validate both arms before either moves. Commit only consumed samples."""
        start, radius = self.z, self.reach
        delta = dist((start, radius), (z, reach))
        seconds = max(minimum, 1.875 * delta / 0.19, sqrt(5.774 * delta / 1.2))
        gap = aperture(self.q)

        def point(u):
            return posture(
                *self.q[:3], start + (z - start) * u, gap, radius + (reach - radius) * u
            )

        path = self._path(seconds, point)

        def move():
            for k, q in enumerate(path, 1):
                u = ease(k / len(path))
                self.z = start + (z - start) * u
                self.reach = radius + (reach - radius) * u
                yield self._command(q)
            self.z, self.reach = z, reach
            yield from self.wait(0.14)

        return move()

    def _fingers(self, gap):
        start = aperture(self.q)
        if abs(start - gap) > 1e-6:
            yield from self._blend(
                max(0.60, abs(gap - start) * 1.875 / 0.12),
                lambda u: (*self.q[:11], *fingers(start + (gap - start) * u)),
            )
            yield from self.wait(0.22)

    def _obstructed(self, braking=False):
        """Brake on base lag or a backdriven arm. Hysteresis avoids repeated impacts."""
        q = self.encoder()
        lag = dist(q[:2], self.q[:2])
        deflection = max(abs(a - b) for a, b in zip(q[4:11], self.q[4:11]))
        return lag > (0.05 if braking else 0.13) or deflection > (
            0.002 if braking else 0.005
        )

    def drive_to(self, x, y, yaw=0.0, finger=None, speed=0.69, acceleration=1.13):
        self.action = "drive"
        a, b, c = self.q[:3]
        start_gap = aperture(self.q)
        end_gap = start_gap if finger is None else finger
        trans, shift = ramp(dist((a, b), (x, y)), speed, acceleration)
        turn, swivel = ramp(abs(yaw - c), 1.35, 2.3)
        duration = max(trans, turn, 1.875 * abs(end_gap - start_gap) / 0.12)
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
                    *self.q[3:11],
                    *fingers(g),
                )
            )
            if self._obstructed():
                while self._obstructed(braking=True):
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
        # Clear the high end of the resting roller before the horizontal
        # approach. Contact should start on the commanded downstroke.
        yield from self._tool(1.073)
        yield from self.drive_to(*lever_stand(self.layout), finger=0.030)
        self.action = "pull temple_lever"

        def stroke(u):
            angle = -pi / 4 + u * (pi / 4 + 48 * pi / 180)
            h = PIVOT_Z - sin(angle) * LEVER_R + ROLLER_R + 0.021 - 0.006 * u
            reach = REACH + PIVOT_BACK - cos(angle) * LEVER_R
            return posture(*self.q[:3], h, aperture(self.q), reach)

        yield from self._tool(
            PIVOT_Z + LEVER_R * sin(pi / 4) + ROLLER_R + 0.021,
            REACH + PIVOT_BACK - cos(pi / 4) * LEVER_R,
        )
        for q in self._path(2.42, stroke):
            yield self._command(q)
        yield from self.wait(0.35)
        self.z, self.reach = (
            PIVOT_Z - LEVER_R * sin(48 * pi / 180) + ROLLER_R + 0.015,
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
