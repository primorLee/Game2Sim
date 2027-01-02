"""The skills that every plan shares: sound the horn, lift the passport aside, put it back, stamp, and hand the papers back.

A skill is a generator. It yields once per control step, 50 times a second. A Robot takes where the hand should be and turns it into
targets for the motors, see env/arms.py. The hand always points down. `turn` is the heading of the line between the fingers, against x.
Every time is multiplied by the pace of the robot, which is 1 for the fast arms and more for a slow one.
"""

import math

import numpy as np

from env import layout as lay
from env.arms import CLOSED, CONTROL_S

FAST, SLOW, SWIFT = 0.55, 0.16, 2.2  # m/s, m/s, and m/s2
DRIVE, SPIN = 0.45, 0.9  # m/s and rad/s, for a base on wheels
THERE = 1e-3  # m and rad together: so near to the end of a way the angles of the joints have to bring the hand
SLOWEST = 0.01  # of the usual pace. Below this, the hand stands still and waits for the arm
LATE, LATE_S = 4, 5.0  # a movement may take so many times as long as it should, and so many seconds more
REST = (0.285, 0.03, 0.33)  # back at the near edge of the desk, out of the picture of the camera under the ceiling
HORN_TURN = 0.4  # heading of the hand over the horn. The button is round, and straight ahead the wrist of the Panda would be at the end of its range there
SAFE = 0.235  # height at which the fingertips pass over everything on the desk
SPARE = 0.005  # m, how much wider than a thing each finger opens before it closes on it
OPEN, AJAR, NARROW = lay.PASSPORT[0] + SPARE, lay.KNOB[0] + SPARE, 0.004  # m, each finger from the middle: around a passport, around a stamp, and almost shut, to push with
PAST = 0.024  # m, how much further the hand goes than the drawer. The fingers start a little before its edge, and the last of the way is slow
GRIP_UP = 0.0105  # how far above the lower side of the passport the fingers hold it


class RobotFailed(RuntimeError):
    """The robot could not finish a movement. Such a day ends with the event "robot_failed". It is not won, and it is counted apart from the days that were lost by the rules."""


class Robot:
    def __init__(self, world):
        self.world, self.pace = world, world.kind.pace
        self.place, self.turn = np.array(REST), 0.0
        self.fingers = OPEN
        self.doing = "waiting"
        self.away, self.goal = bool(world.kind.wheels), lay.FROM  # a robot on wheels starts at the back of the booth. Where its base should be while it drives

    def asks(self):
        """Where the fingertips should be, the heading of the side of the hand with the camera, and how far each finger is from the middle."""
        return self.place, self.turn - math.pi / 2, self.fingers

    def advance(self):
        """One control step: hands the targets to the motors."""
        if self.away:
            self.world.drive.drive(self.world.data, *self.goal)
            return
        self.world.drive.step(self.world.data, *self.asks())

    # the skills

    def wait(self, seconds):
        for _ in range(round(seconds * self.pace / CONTROL_S)):
            yield

    def until(self, true, most_s):
        for _ in range(round(most_s / CONTROL_S)):
            if true():
                return True
            yield
        return bool(true())

    def move(self, x, y, z, turn=None, fast=FAST):
        """Moves the fingertips in a straight line, and starts and stops gently.

        If even a very small step asks too much of a joint, the hand stands still until the arm has caught up, and then tries again. At the end it waits until the
        angles of the joints really bring it there. A movement that takes far longer than it should is a failure of the robot, and ends the trial."""
        begin, goal, first = self.place.copy(), np.array([x, y, z]), self.turn
        last = first if turn is None else turn
        far = float(np.linalg.norm(goal - begin))
        seconds = max(1.875 * far / fast, math.sqrt(5.78 * far / SWIFT), 1.875 * abs(last - first) / 1.5, CONTROL_S) * self.pace
        steps, i, rate, gone = math.ceil(seconds / CONTROL_S), 0.0, 1.0, 0
        world, off = self.world, np.inf
        while i < steps or off > THERE:
            gone += 1
            if gone > LATE * steps + LATE_S * self.pace / CONTROL_S:
                raise RobotFailed(f"while {self.doing}, after {100 * i / steps:.0f} % of a way, the hand should be at {np.round(self.place, 3).tolist()} and is {1000 * off:.0f} mm off")
            while True:  # where a joint would have to turn too fast, the hand goes slower
                k = min(steps, i + rate) / steps
                k = k**3 * (10 - 15 * k + 6 * k * k)
                place, angle = begin + k * (goal - begin), first + k * (last - first)
                need = world.drive.needs(world.data, place, angle - math.pi / 2)
                if need <= 0.95:
                    break
                rate *= min(0.8, 0.9 / need)
                if rate < SLOWEST:
                    rate, place, angle = 0.0, self.place, self.turn
                    world.drive.ease(world.drive.needs(world.data, place, angle - math.pi / 2))
                    break
            i = min(steps, i + rate)
            self.place, self.turn, off = place, angle, world.drive.ahead[2]
            yield
            rate = min(1.0, 0.9 * rate / max(need, 1e-6)) if rate else 5 * SLOWEST

    def arrive(self):
        """Drives a robot on wheels from the back of the booth into the gap of the desk. The arm rides along. Every other robot stands there already."""
        if not self.away:
            return
        self.doing, drive, (x, y) = "driving", self.world.drive, lay.PARK
        for goal, near in (((x - 0.50, y, 0.0), 0.02), ((x, y, 0.0), 0.0005)):  # first in front of the gap and straight, and then ahead
            begin = drive.base.copy()
            steps = math.ceil(1.875 * max(math.dist(begin[:2], goal[:2]) / DRIVE, abs(begin[2] - goal[2]) / SPIN) / CONTROL_S)
            for i in range(1, steps + 1):
                k = i / steps
                self.goal = tuple(begin + k**3 * (10 - 15 * k + 6 * k * k) * (np.array(goal) - begin))
                yield
            yield from self.until(lambda: drive.strays(self.world.data)[0] < near, 3.0)
        self.away, self.doing = False, "waiting"
        yield from self.wait(0.15)

    def over(self, x, y, turn=None):
        """Goes to a place high above the desk."""
        yield from self.move(self.place[0], self.place[1], SAFE)
        yield from self.move(x, y, SAFE, turn)

    def take_passport(self):
        """Takes the passport by its two long edges."""
        x, y, z, turn = self.world.pose_of("passport")
        yield from self.take(x, y, z + lay.PASSPORT[2], turn)

    def take(self, x, y, top, turn=0.0):
        """Closes the fingers on a passport whose middle lies here and whose upper side is at the height `top`."""
        self.doing = "grasping"
        z = top - lay.PASSPORT[2]
        self.fingers = OPEN
        yield from self.over(x, y, turn)
        low = z - lay.PASSPORT[2] + GRIP_UP
        yield from self.move(x, y, low + 0.03)
        yield from self.move(x, y, low, fast=SLOW)
        self.fingers = CLOSED
        yield from self.wait(0.35)

    def put_passport(self, x, y, floor, turn):
        """Sets the passport down on a surface at the height `floor`."""
        self.doing = "placing"
        yield from self.move(x, y, floor + GRIP_UP + 0.03, turn)
        yield from self.move(x, y, floor + GRIP_UP + 0.0005, fast=SLOW)
        self.fingers = OPEN
        yield from self.wait(0.25)
        yield from self.move(x, y, floor + 0.10)

    def look_below(self):
        """Lifts the passport off the second paper, looks at that, and puts the passport back. Returns what it read on the second paper."""
        home = self.world.pose_of("passport")
        yield from self.take_passport()
        self.doing = "lifting"
        x, y, z, turn = home
        yield from self.move(x, y, z + 0.10)
        yield from self.put_passport(*lay.ASIDE, floor=0.0, turn=0.0)
        yield from self.look_at(*self.world.pose_of("paper")[:2])
        seen = self.world.read("paper")
        yield from self.take_passport()
        self.doing = "lifting"
        yield from self.move(*lay.ASIDE, 0.12)
        yield from self.put_passport(x, y, z - lay.PASSPORT[2], turn)
        return seen

    def look_at(self, x, y):
        """Holds the camera beside the hand above a place, close enough to read a paper there."""
        self.doing = "reading"
        yield from self.move(x, y + 0.058, SAFE - 0.05, 0.0)
        yield from self.wait(0.6)

    def stamp(self, *colors):
        """Stamps the visa page of the passport in the drawer once with each color."""
        for color in colors:
            _, y, _, turn = self.world.pose_of("passport")
            yield from self.stamp_at(color, y + lay.VISA[0] * math.cos(turn))

    def stamp_at(self, color, target):
        """Pulls the bar out by a stamp until the stamp hangs over y = `target`, presses it down, and pushes the bar back."""
        thick_at = (lay.KNOB[2] + 0.063)
        y = lay.STAMPS[color] + self.world.bar_out()
        self.doing = "grasping"
        self.fingers = AJAR
        yield from self.over(lay.DOC_X, y, 0.0)
        yield from self.move(lay.DOC_X, y, thick_at, fast=0.3)
        self.fingers = CLOSED
        yield from self.wait(0.3)
        self.doing = "pulling"
        yield from self.move(lay.DOC_X, target, thick_at, fast=0.35)
        yield from self.wait(0.1)
        self.doing = "pressing"
        yield from self.move(lay.DOC_X, target, thick_at - 0.033, fast=SLOW)
        yield from self.wait(0.2)
        yield from self.move(lay.DOC_X, target, thick_at, fast=0.3)
        self.doing = "pushing"
        yield from self.move(lay.DOC_X, lay.STAMPS[color] - 0.003, thick_at, fast=0.4)
        self.fingers = AJAR
        yield from self.wait(0.2)
        yield from self.move(lay.DOC_X, lay.STAMPS[color], SAFE)

    def call_next(self):
        """Presses the button of the horn with the fingers almost shut, and goes back to its rest."""
        self.doing = "pressing"
        self.fingers = NARROW
        x, y, _, high, deep = lay.HORN
        yield from self.move(self.place[0], self.place[1], max(self.place[2], high + 0.06))
        yield from self.move(x, y, high + 0.022, HORN_TURN, fast=0.42)  # it turns on the way, because at the rest the wrist of the Gen3 has no room for that
        yield from self.move(x, y, high - deep + 0.0095, fast=SLOW)  # the ends of the fingers are 9.5 mm below their place
        yield from self.wait(0.08)
        yield from self.move(x, y, high + 0.06)
        self.fingers, self.doing = OPEN, "waiting"
        yield from self.move(*REST, 0.0)

    def hand_back(self):
        """Pushes the drawer out to the traveller with the fingers almost shut, until it is all the way out, and gets out of the way."""
        self.doing = "pushing"
        self.fingers = NARROW
        x = lay.LIP_X - 0.038
        yield from self.over(x, 0.0, 0.0)
        yield from self.move(x, 0.0, 0.026, fast=0.28)
        for _ in self.move(x + lay.DRAWER_OUT + PAST, 0.0, 0.026, fast=0.35):
            if self.world.drawer_out() > lay.DRAWER_OUT - 0.001:
                break
            yield
        yield from self.wait(0.1)
        yield from self.move(self.place[0] - 0.05, 0.0, 0.026)
        yield from self.move(lay.LIP_X - 0.02, 0.0, 0.12)
        self.doing = "waiting"
