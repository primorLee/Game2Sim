"""The skills that every plan shares: drive, grasp, stow, press, let go, and dock.

A skill is a generator. It yields once per control step, 50 times a second, and returns True if it got there.
advance() limits the speed that every skill and every policy can ask for.
"""

import math

from env import layout as lay

CONTROL_S = 0.02
DRIVE, DRIVE_UP = 0.5, 0.8  # m/s and m/s2
TURN, TURN_UP = 1.2, 3.0  # rad/s and rad/s2
JOINT = 1.2  # rad/s, each joint of the arm
HAND = 0.35  # m/s, the hand along its path

SHOULDER, UPPER, FORE, TOOL = 0.6198, 0.4208, 0.3143, 0.2874  # m, measured in the model
HOME = (0.13, 0.56)  # where the hand is while the robot drives: forward of the middle and above the floor
ABOVE_BIN, IN_BIN = (0.25, 0.53), (0.25, 0.405)
OPEN, AJAR, CLOSED = 0.0, 110.0, 255.0
SIDE = 0.055  # m, the first gem goes into the left half of the bin and the second one into the right half


def wrap(angle):
    return (angle + math.pi) % (2 * math.pi) - math.pi


def arm_for(r, z):
    """The three joints that put the fingertips at a distance r in front of the shoulder and a height z, pointing down."""
    up = z + TOOL - SHOULDER
    far = math.hypot(r, up)
    far = min(max(far, 0.232), UPPER + FORE - 1e-4)
    line = math.atan2(r, up)
    first = math.acos((UPPER**2 + far**2 - FORE**2) / (2 * UPPER * far))
    bend = math.acos((UPPER**2 + FORE**2 - far**2) / (2 * UPPER * FORE))
    q2 = line - first
    fore = q2 + math.pi - bend  # the angle of the forearm against the vertical
    return q2, q2 - fore, fore - math.pi


class Robot:
    """One robot. `pose` is what its wheels measure, `want` is what a skill asks for, and advance() turns this into motor targets."""

    def __init__(self, colour, world):
        self.colour, self.world = colour, world
        self.target = list(world.plan["starts"][colour])
        self.speed = [0.0, 0.0, 0.0]
        self.want = [0.0, 0.0, 0.0]
        self.hand = HOME
        self.swing = 0.0  # the turn of the whole arm
        self.stowed = 0
        self.fingers = OPEN
        self.doing = "waiting"
        self.parked = False  # its exit has taken it
        self.joints = self._joints()

    def _joints(self):
        q2, q4, q6 = arm_for(*self.hand)
        return [self.swing, q2, math.pi, q4, 0.0, q6, math.pi / 2]

    @property
    def pose(self):
        return self.world.base_of(self.colour)

    def advance(self):
        """One control step: limits speed and acceleration, and hands the targets to the motors."""
        want = [0.0, 0.0, 0.0] if self.parked else self.want
        pace = math.hypot(want[0], want[1])
        scale = min(1.0, DRIVE / pace) if pace > 0 else 1.0
        asked = [want[0] * scale, want[1] * scale, max(-TURN, min(TURN, want[2]))]
        dx, dy = asked[0] - self.speed[0], asked[1] - self.speed[1]
        jump, most = math.hypot(dx, dy), DRIVE_UP * CONTROL_S
        if jump > most:
            dx, dy = dx * most / jump, dy * most / jump
        turn = max(-TURN_UP * CONTROL_S, min(TURN_UP * CONTROL_S, asked[2] - self.speed[2]))
        self.speed = [self.speed[0] + dx, self.speed[1] + dy, self.speed[2] + turn]
        self.target = [t + v * CONTROL_S for t, v in zip(self.target, self.speed)]
        x, y, angle = self.pose
        away = math.hypot(self.target[0] - x, self.target[1] - y)
        if away > 0.10:  # it is blocked, so the target does not run ahead
            self.target[0], self.target[1] = x + (self.target[0] - x) * 0.10 / away, y + (self.target[1] - y) * 0.10 / away
        self.target[2] = angle + max(-0.2, min(0.2, self.target[2] - angle))
        step = JOINT * CONTROL_S
        self.joints = [q + max(-step, min(step, w - q)) for q, w in zip(self.joints, self._joints())]
        self.world.command(self.colour, self.target, self.joints, self.fingers)
        self.want = [0.0, 0.0, 0.0]  # a skill asks again in every step, and a robot without a skill stops

    # the skills

    def wait(self, seconds):
        for _ in range(round(seconds / CONTROL_S)):
            yield
        return True

    def until(self, true, most_s):
        """Waits until true() holds, and gives up after most_s."""
        for _ in range(round(most_s / CONTROL_S)):
            if true():
                return True
            yield
        return bool(true())

    def steer(self, goal, heading, left=0.0, fast=DRIVE):
        """Asks for the speed toward a point. `left` is the length of the way after it. Returns the distance to the point."""
        x, y, angle = self.target
        dx, dy, turn = goal[0] - x, goal[1] - y, wrap(heading - angle)
        far = math.hypot(dx, dy)
        pace = min(fast, math.sqrt(2 * 0.7 * DRIVE_UP * (far + left)), 5 * (far + left))
        self.want[0], self.want[1] = (dx / far * pace, dy / far * pace) if far > 1e-6 else (0.0, 0.0)
        self.want[2] = math.copysign(min(TURN, math.sqrt(2 * 0.7 * TURN_UP * abs(turn)), 5 * abs(turn)), turn)
        return far

    def arrived(self, goal, heading):
        x, y, angle = self.pose
        return math.hypot(goal[0] - x, goal[1] - y) < 0.008 and abs(wrap(heading - angle)) < 0.012 and math.hypot(*self.speed[:2]) < 0.02

    def straight(self, goal, heading, most_s=12.0, fast=DRIVE):
        """Drives in a straight line. It is for the gate, where no way has to be planned."""
        for _ in range(round(most_s / CONTROL_S)):
            self.steer(goal, heading, fast=fast)
            if self.arrived(goal, heading):
                return True
            yield
        return False

    def drive(self, goal, heading, most_s=45.0):
        """Drives inside one room around everything that stands there. It plans again twice a second, because the other robot moves."""
        plan, corners, age = self.world.plan, None, 0
        for _ in range(round(most_s / CONTROL_S)):
            if age % 25 == 0:
                other = self.world.other(self.colour).pose[:2]
                corners = lay.way(plan, self.target[:2], goal, others=(other,))
            age += 1
            if corners:
                while len(corners) > 1 and math.dist(self.target[:2], corners[0]) < 0.06:
                    corners = corners[1:]
                # slows down for a corner, and does not stop there
                self.steer(corners[0], heading, left=0.08 if len(corners) > 1 else 0.0)
            if self.arrived(goal, heading):
                return True
            yield
        return False

    def reach(self, r, z, fast=HAND):
        """Moves the hand in a straight line in the plane in front of the robot."""
        begin = self.hand
        steps = max(1, math.ceil(math.dist(begin, (r, z)) / (fast * CONTROL_S)))
        for i in range(1, steps + 1):
            self.hand = (begin[0] + (r - begin[0]) * i / steps, begin[1] + (z - begin[1]) * i / steps)
            yield
        for _ in range(100):
            if max(abs(a - b) for a, b in zip(self.joints, self._joints())) < 1e-3:
                break
            yield
        yield from self.wait(0.1)
        return True

    def grasp(self):
        """Takes the gem that stands in front of it. It does not find out whether the fingers hold it."""
        self.doing = "grasping"
        high = lay.POST_HIGH + 0.038  # the fingertips stay above the pedestal
        self.fingers = OPEN
        yield from self.reach(HOME[0] + 0.12, HOME[1])
        yield from self.reach(lay.REACH, high + 0.13)
        yield from self.reach(lay.REACH, high, fast=0.2)
        self.fingers = CLOSED
        yield from self.wait(0.6)
        yield from self.reach(lay.REACH, high + 0.13, fast=0.2)
        return True

    def stow(self):
        """Puts what it holds into its own bin."""
        self.doing = "placing"
        self.swing = -math.atan2(SIDE if self.stowed % 2 == 0 else -SIDE, ABOVE_BIN[0])  # the axis of this joint points down
        self.stowed += 1
        yield from self.reach(*ABOVE_BIN)
        yield from self.reach(*IN_BIN, fast=0.2)
        self.fingers = AJAR
        yield from self.wait(0.4)
        yield from self.reach(*ABOVE_BIN)
        self.fingers, self.swing = OPEN, 0.0
        yield from self.reach(*HOME)
        return True

    def press(self):
        """Pushes down the button in front of it and stays on it."""
        self.doing = "pressing"
        self.fingers = CLOSED
        top = lay.STAND_HIGH + 0.03 + 0.022 + 0.02  # the fingertips reach below the point that arm_for() places
        yield from self.reach(HOME[0] + 0.12, HOME[1] + 0.06)
        yield from self.reach(lay.REACH, top + 0.08)
        yield from self.reach(lay.REACH, top - 0.035, fast=0.15)
        return True

    def let_go(self):
        """Takes the hand off the button."""
        yield from self.reach(lay.REACH, lay.STAND_HIGH + 0.16)
        yield from self.reach(*HOME)
        self.fingers = OPEN
        return True
