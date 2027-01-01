"""Smooth shared movements in joint space. Inputs are marked docking stations.

The controller has no body pose or contact feedback from the simulator.
"""

from math import ceil, dist, radians, sqrt
from typing import NamedTuple

from env.fixtures import DECK_Z, GRIP_Z, LEVER_START, LEVER_STOP, TABLE_Z, handle
from env.robot import (
    CARRY_Z,
    CLOSE,
    CONTROL_S,
    FINGER_SPEED,
    JOINTS,
    OPEN,
    REACH,
    posture,
    stand,
)


class Command(NamedTuple):
    q: tuple
    dq: tuple
    action: str


ZERO = (0.0,) * len(JOINTS)


def opening_time(gap):
    # Maximum derivative of the quintic ease is 1.875. The 6% margin
    # accommodates small servo tracking errors at the speed peak.
    return 1.875 * abs(gap) / (0.94 * FINGER_SPEED)


def ease(u):
    return u**3 * (10 + u * (-15 + 6 * u))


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


class Driver:
    def __init__(self, spawn):
        self.q = posture(*spawn)
        self.z, self.reach = CARRY_Z, REACH
        self.action = "idle"
        self.steps = 0

    def _command(self, q):
        speed = tuple((b - a) / CONTROL_S for a, b in zip(self.q, q))
        self.q = q
        self.steps += 1
        return Command(q, speed, self.action)

    def wait(self, seconds, action=None):
        for _ in range(round(seconds / CONTROL_S)):
            self.steps += 1
            yield Command(self.q, ZERO, action or self.action)

    def _blend(self, seconds, func):
        steps = max(1, ceil(seconds / CONTROL_S))
        for k in range(1, steps + 1):
            yield self._command(func(ease(k / steps)))

    def _tool(self, z, reach=REACH, minimum=0.36):
        start, r = self.z, self.reach
        delta = dist((start, r), (z, reach))

        def at(u):
            return posture(*self.q[:3], start + (z - start) * u, self.q[-1], r + (reach - r) * u)

        yield from self._blend(max(minimum, 1.875 * delta / 0.47, sqrt(5.774 * delta / 2.1)), at)
        self.z, self.reach = z, reach
        yield from self.wait(0.10)

    def _fingers(self, gap):
        start = self.q[-1]
        if abs(start - gap) > 1e-6:
            yield from self._blend(
                max(0.32, opening_time(gap - start)),
                lambda u: (*self.q[:-2], *((start + (gap - start) * u,) * 2)),
            )
            yield from self.wait(0.16)

    def drive_to(self, x, y, yaw, finger=None, speed=0.72, acceleration=1.0):
        a, b, c = self.q[:3]
        start_gap = self.q[-1]
        end_gap = start_gap if finger is None else finger
        trans, shift = ramp(dist((a, b), (x, y)), speed, acceleration)
        turn, swivel = ramp(abs(yaw - c), 0.92, 1.1)
        duration = max(trans, turn, opening_time(end_gap - start_gap))
        if duration < 0.0001:
            return
        # Synchronise yaw and translation. A longer turn spreads the base motion out.
        steps = ceil(duration / CONTROL_S)
        for k in range(1, steps + 1):
            u = k / steps
            s, t = shift(u * trans), swivel(u * turn)
            g = start_gap + (end_gap - start_gap) * ease(u)
            yield self._command((a + (x - a) * s, b + (y - b) * s, c + (yaw - c) * t, *self.q[3:-2], g, g))
        yield from self.wait(0.32)

    def _pick(self, height, carry=CARRY_Z):
        yield from self._tool(height)
        yield from self._fingers(CLOSE)
        yield from self._tool(carry)

    def _place(self, height):
        yield from self._tool(height + 0.001)
        yield from self._fingers(OPEN)
        yield from self._tool(CARRY_Z)

    def pull(self, pivot):
        self.action = "pull vault_lever"
        x, y, z = handle(pivot)
        yield from self.drive_to(*stand(x, y, 0))
        yield from self._tool(z)
        yield from self._fingers(0.021)

        def swing(u):
            angle = LEVER_START + (radians(LEVER_STOP) - LEVER_START) * u
            x, y, z = handle(pivot, angle)
            return posture(*stand(x, y, 0), z, self.q[-1])

        yield from self._blend(1.85, swing)
        self.z = handle(pivot, radians(LEVER_STOP))[2]
        yield from self.wait(0.15)
        yield from self._fingers(OPEN)
        yield from self._tool(CARRY_Z)

    def grasp(self, name):
        self.action = "grasp " + name
        yield from self._pick(TABLE_Z + GRIP_Z)

    def place(self, name, height=DECK_Z):
        self.action = "place " + name
        yield from self._place(height + GRIP_Z)
        yield from self.wait(0.55)
