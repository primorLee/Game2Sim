"""Velocity-level API and feedback navigation macro in a planar odometry frame."""

from math import sin


def clip(v, limit):
    return max(-limit, min(limit, float(v)))


def joint_gravity(wrench, joint_count):
    """Strip the force and moment at the free root before indexing joint torques."""
    if len(wrench) != joint_count + 6:
        raise ValueError("Expected a six-axis base wrench followed by one torque per DOF")
    return wrench[6:]


class Walker:
    def __init__(self, step, read):
        self._step = step
        self.read = read
        self.hands = (0.35, 0.35)
        self.left = (0.0,) * 8

    def arm(self, angles, weight=1.0):
        """Set a left-arm target for subsequent ticks. No time advances here."""
        bounds = (
            (-3.0892, 2.6704),
            (-1.5882, 2.2515),
            (-2.618, 2.618),
            (-1.0472, 2.0944),
            (-1.97222, 1.97222),
            (-1.61443, 1.61443),
            (-1.61443, 1.61443),
        )
        q = tuple(map(float, angles))
        if not (
            len(q) == 7
            and 0.0 <= weight <= 1.0
            and all(lo <= x <= hi for x, (lo, hi) in zip(q, bounds))
        ):
            raise ValueError("left arm angle or blending limit")
        self.left = (float(weight), *q)

    def command(self, forward, lateral, yaw_rate, seconds=0.02):
        cmd = tuple(map(float, (forward, lateral, yaw_rate)))
        if not (
            -0.5 <= cmd[0] <= 1.0
            and abs(cmd[1]) <= 0.30
            and abs(cmd[2]) <= 0.20
            and 0.02 <= seconds <= 46.0
        ):
            raise ValueError("command outside training range")
        for _ in range(round(seconds / 0.02)):
            self._step((*cmd, *self.hands, *self.left))
        return self.read()

    def curl(self, left, right, seconds=0.20):
        """Command synergies on the two hands. Zero extends and one flexes."""
        if not (0.0 <= left <= 1.0 and 0.0 <= right <= 1.0 and 0.02 <= seconds <= 46.0):
            raise ValueError("invalid hand targets")
        self.hands = float(left), float(right)
        return self.wait(seconds)

    def wait(self, seconds):
        return self.command(0.0, 0.0, 0.0, seconds)

    def pass_x(self, x, y, speed=0.82):
        if not (-1.0 <= x <= 14.0 and abs(y) <= 1.80 and 0.1 <= speed <= 1.0):
            raise ValueError("invalid crossing waypoint")
        while True:
            state = self.read()
            if state["x"] >= x:
                return state
            dy = y - state["y"]
            yaw = state["heading"]
            goal = clip(0.60 * dy, 0.24)
            turn = clip(2.4 * (goal - yaw) - 0.10 * state["yaw_rate"], 0.20)
            side = clip(1.8 * dy - 0.14 * state["vy"] - speed * sin(yaw), 0.29)
            self.command(speed, side, turn)
