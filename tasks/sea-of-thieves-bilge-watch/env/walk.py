"""Latched upper-body commands and 50 Hz velocity requests."""

from math import isfinite


def clip(v, b):
    return max(-b, min(b, v))


class Walker:
    def __init__(self, step, read):
        self._tick = step
        self.read = read
        self._pose = (0.0,) * 16

    def arm(self, left, right, weight=1.0, pitch=0.0):
        q = tuple(map(float, (*left, *right)))
        if (
            len(q) != 14
            or not all(map(isfinite, q))
            or not 0 <= weight <= 1
            or not -0.35 <= pitch <= 0.35
        ):
            raise ValueError("Arm target size or blend outside limits")
        for side in range(2):
            for angle, (lo, hi) in zip(
                q[7 * side : 7 * side + 7],
                (
                    (-3.08, 2.66),
                    ((-1.58, 2.25) if not side else (-2.25, 1.58)),
                    (-2.61, 2.61),
                    (-1.04, 2.09),
                    (-1.97, 1.97),
                    (-1.61, 1.61),
                    (-1.61, 1.61),
                ),
            ):
                if not lo <= angle <= hi:
                    raise ValueError("Outside G1 arm travel")
        self._pose = (float(pitch), float(weight), *q)

    def command(self, forward, lateral=0.0, turn=0.0, seconds=0.02, curl=0.8):
        if not (
            -0.8 <= forward <= 1.0
            and abs(lateral) <= 0.30
            and abs(turn) <= 0.2
            and 0 <= curl <= 1.0
            and 0.02 <= seconds <= 22.0
        ):
            raise ValueError("Velocity, duration or hand target outside limits")
        for _ in range(round(seconds * 50)):
            self._tick((float(forward), float(lateral), float(turn), float(curl), *self._pose))
        return self.read()

    def wait(self, seconds):
        return self.command(0.0, seconds=seconds)
