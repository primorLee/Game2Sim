"""The skills that every plan shares: take a piece of track, lay it into a cell, pull the lever, and lift a car.

A skill is a generator. It yields once per control step, 50 times a second. It says where the fingertips should be, how the hand is turned, and how far the
fingers stand apart. env/arms.py turns that into targets for the motors, and is the only file that knows which robot it is. The hand always points down.
Every time here is for the Panda. A slower robot takes all of them times PACE.
"""

import math

import numpy as np

from env import layout as lay
from env import scene
from env.arms import CLOSED, CONTROL_S, this_robot

KIND = this_robot()
PACE = KIND.pace
FAST, SLOW, SWIFT = 0.55, 0.12, 2.4  # m/s, m/s, and m/s2
THERE = 1e-3  # m and rad together: so near to the end of a way the angles of the joints have to bring the hand
SLOWEST = 0.01  # of the usual pace. Below this, the hand stands still and waits for the arm
LATE, LATE_S = 4, 5.0  # a movement may take so many times as long as it should, and so many seconds more
SETTLE = 0.16  # s. The arm lags behind its targets by a few millimeters while it moves, and the cells leave 1 mm
DRIVE, SPIN = 0.45, 0.8  # m/s and rad/s, the most that the skills ask of a base on wheels
TURN = 1.5  # rad/s, the last joint
REST = (0.28, 0.02, 0.42)  # from here the arm hides neither the board nor the tray from the camera above
WIDE = 0.016  # m, how far each finger is from the middle when the hand is open
KEEP = 0.33  # m from the axis of the robot. Closer than this, the hand does not pass through in a straight line
SAFE = 0.095  # height at which a piece in the hand passes over everything on the board
HOLD = lay.TOP + 0.0125  # height of the fingertips at a house while the piece lies on the board
HOLD_CAR = lay.TOP + 0.018
CAR_SIDES = (0.0, math.pi)  # headings of the hand against a car, at which the fingers find its two long sides


def toward(x, y):
    """The direction of a place, seen from the foot of the robot."""
    return math.atan2(y - scene.STAND[KIND.name][1], x - scene.STAND[KIND.name][0])


def reachable(x, y, turn):
    """Whether the last joint can hold this heading there."""
    return KIND.low < toward(x, y) - turn < KIND.high


def grasp_for(at, goal, across, now):
    """The headings of the hand at the start and at the end, if a thing at `at` has to turn to `goal`. Both are (x, y, angle).

    `across` lists the headings of the hand against the thing at which the fingers find two flat sides, and `now` is its heading now.
    Returns how far it turns, how far it goes in all, and the two headings, or None.
    """
    turn = (goal[2] - at[2] + math.pi) % (2 * math.pi) - math.pi
    options = []
    for way in (turn, turn - math.copysign(2 * math.pi, turn)):
        for side in across:
            for full in (-1, 0, 1):
                first = at[2] + side + 2 * math.pi * full
                if reachable(*at[:2], first) and reachable(*goal[:2], first + way):
                    options.append((round(abs(way), 3), abs(first - now) + abs(first + way), first, first + way))
    return min(options, default=None)


class RobotFailed(RuntimeError):
    """The robot could not finish a movement. Such a trial ends with the event "robot_failed". It is not won, and it is counted apart from the rounds that were lost by the rules."""


class Robot:
    def __init__(self, world):
        self.world = world
        self.place, self.turn, self.fingers = np.array(REST), 0.0, WIDE
        self.goal = None  # where the base should be while it drives
        self.doing = "waiting"
        self.away = bool(KIND.wheels)  # a robot on wheels starts at some distance from the table

    def advance(self):
        """One control step: hands the targets to the motors."""
        if self.away:
            self.world.drive.drive(self.world.data, *(scene.AWAY if self.goal is None else self.goal))
            return
        self.world.drive.step(self.world.data, self.place, self.turn, self.fingers)

    # the skills

    def wait(self, seconds):
        for _ in range(round(seconds * PACE / CONTROL_S)):
            yield

    def until(self, true, most_s):
        for _ in range(round(most_s * PACE / CONTROL_S)):
            if true():
                return True
            yield
        return bool(true())

    def arrive(self):
        """Drives a robot on wheels to the table, and parks it with its front below the top. The arm rides along. Every other robot stands there already."""
        if not self.away:
            return
        self.doing, drive, (x, y, _) = "driving", self.world.drive, scene.STAND[KIND.name]
        for goal, near in (((x - 0.45, y, 0.0), 0.02), ((x, y, 0.0), 0.0005)):  # first in front of its place and straight, and then ahead
            begin, steps = drive.base.copy(), 0
            far = max(math.dist(begin[:2], goal[:2]) / DRIVE, abs(begin[2] - goal[2]) / SPIN)
            steps = math.ceil(1.875 * far / CONTROL_S)
            for i in range(1, steps + 1):
                k = i / steps
                self.goal = tuple(begin + k**3 * (10 - 15 * k + 6 * k * k) * (np.array(goal) - begin))
                yield
            yield from self.until(lambda: drive.strays(self.world.data)[0] < near, 3.0)
        self.away = False
        yield from self.wait(SETTLE)

    def still(self, name):
        """Waits for SETTLE, and then until the thing in the hand stands still, for 2 s at most. Close to its own foot, the arm needs longer to catch up."""
        now = self.world.pose_of(name)
        for k in range(round(2.0 * PACE / CONTROL_S)):
            last, now = now, self.world.pose_of(name)
            if k >= round(SETTLE * PACE / CONTROL_S) and math.dist(last[:3], now[:3]) < 2e-4:  # slower than 1 cm/s
                return
            yield

    def swing(self, path, turn0, turn1):
        """How many radians in all the last joint turns on a path, if it went on all the time as at its fastest. The path is a function from 0 to 1.

        This joint also has to undo what the first joint turns, and that is a lot where the hand passes close to the foot of the robot.
        """
        k = np.linspace(0, 1, 26)
        k = k**3 * (10 - 15 * k + 6 * k * k)
        way = np.array([path(s) for s in k])
        to = np.unwrap(np.arctan2(way[:, 1] - scene.STAND[KIND.name][1], way[:, 0] - scene.STAND[KIND.name][0]))
        turn = turn0 + k * (turn1 - turn0)
        return 25 * max(np.abs(np.diff(turn - to)).max(), np.abs(np.diff(turn)).max() * 0.6, np.abs(np.diff(to)).max())

    def follow(self, path, long, turn, fast):
        """Leads the hand along a path, and starts and stops gently.

        Where a joint would have to turn too fast, the hand goes slower. If even a very small step asks too much, the hand stands still until the arm has caught up, and then
        tries again. It never goes on faster than the joints may. At the end it waits until the angles of the joints really bring it there. A movement that takes far longer than it
        should is a failure of the robot, and ends the trial."""
        first, last = self.turn, self.turn if turn is None else turn
        seconds = max(1.875 * long / fast, math.sqrt(5.78 * long / SWIFT), self.swing(path, first, last) / TURN) * PACE
        steps, i, rate, gone = max(1, math.ceil(seconds / CONTROL_S)), 0.0, 1.0, 0
        world, off = self.world, np.inf
        while i < steps or off > THERE:
            gone += 1
            if gone > LATE * steps + LATE_S * PACE / CONTROL_S:
                raise RobotFailed(f"while {self.doing}, after {100 * i / steps:.0f}% of a way, the hand should be at {np.round(self.place, 3).tolist()} and is {1000 * off:.0f} mm off")
            while True:
                k = min(steps, i + rate) / steps
                k = k**3 * (10 - 15 * k + 6 * k * k)
                place, angle = path(k), first + k * (last - first)
                need = world.drive.needs(world.data, place, angle)
                if need <= 0.95:
                    break
                rate *= min(0.8, 0.9 / need)
                if rate < SLOWEST:
                    rate, place, angle = 0.0, self.place, self.turn
                    world.drive.ease(world.drive.needs(world.data, place, angle))
                    break
            i = min(steps, i + rate)
            self.place, self.turn, off = place, angle, world.drive.ahead[2]
            yield
            rate = min(1.0, 0.9 * rate / max(need, 1e-6)) if rate else 5 * SLOWEST

    def move(self, x, y, z, turn=None, fast=FAST):
        """Moves the fingertips in a straight line."""
        begin, goal = self.place.copy(), np.array([x, y, z])
        yield from self.follow(lambda k: begin + k * (goal - begin), float(np.linalg.norm(goal - begin)), turn, fast)

    def round_about(self, x, y, z, turn=None, fast=FAST):
        """Like `move`, but where the straight line would pass close to the robot itself, where an arm folds up and has to turn fast, the hand keeps the distance that it has."""
        begin, foot = self.place.copy(), np.array(scene.STAND[KIND.name][:2])
        a, b = begin[:2] - foot, np.array([x, y]) - foot
        near, far, along = math.hypot(*a), math.hypot(*b), b - a
        k = float(np.clip(-a @ along / max(along @ along, 1e-9), 0, 1))
        if math.hypot(*(a + k * along)) > min(near - 0.005, far - 0.005, KEEP):
            yield from self.move(x, y, z, turn, fast)
            return
        first, last = math.atan2(a[1], a[0]), math.atan2(b[1], b[0])

        def path(k):
            r, angle = near + k * (far - near), first + k * (last - first)
            return np.array([foot[0] + r * math.cos(angle), foot[1] + r * math.sin(angle), begin[2] + k * (z - begin[2])])

        yield from self.follow(path, math.hypot(abs(last - first) * max(near, far), far - near, z - begin[2]), turn, fast)

    def over(self, x, y, turn=None, high=SAFE):
        """Goes to a place above everything on the board. The lever stands higher, so for it `high` is more."""
        yield from self.arrive()
        yield from self.move(self.place[0], self.place[1], max(high, self.place[2]), fast=0.4)
        yield from self.round_about(x, y, high, turn)

    def take(self, x, y, z, turn, wide):
        self.doing = "grasping"
        self.fingers = wide
        yield from self.over(x, y, turn)
        yield from self.move(x, y, z + 0.030, fast=0.20)
        yield from self.wait(SETTLE)  # the arm lags to the side too, and a finger must not come down on the house
        yield from self.move(x, y, z, fast=0.15)
        yield from self.wait(SETTLE)
        self.fingers = CLOSED
        yield from self.wait(0.30)

    def put(self, name, goal, x, y, z, turn, wide):
        """Sets down the thing in the hand. `goal` is where it belongs, as (x, y, angle), and x, y, z and `turn` are where the hand goes for that.

        The hand does not look where the thing really is. It trusts its grasp, and the strips between the cells guide the last millimeter. It only waits until nothing moves any more.
        """
        self.doing = "turning" if abs(turn - self.turn) > 0.3 else "carrying"
        yield from self.over(x, y, turn)
        self.doing = "inserting"
        yield from self.move(x, y, z + 0.012, fast=0.30)
        yield from self.still(name)
        yield from self.move(x, y, z + 0.0095, fast=SLOW)
        yield from self.still(name)
        yield from self.move(x, y, z + 0.0005, fast=SLOW)
        self.fingers = wide
        yield from self.wait(0.25)
        yield from self.move(x, y, SAFE, fast=0.4)

    def lay_piece(self, number, cell, turn):
        """Takes a piece of track from the tray by its house, turns it, and lays it into a cell."""
        kind = self.world.plan["tray"][number][0]
        yield from self.carry(number, *lay.cell_at(*cell), [lay.heading_of(turn + 2 * k) for k in range(2 if kind == "straight" else 1)])  # a straight piece is the same after half a turn

    def carry(self, number, x, y, goals):
        """Takes a piece by its house, wherever it lies, and sets it down at x and y with the nearest of these headings."""
        hx, hy = lay.HOUSES[kind := self.world.plan["tray"][number][0]]
        house = lambda x, y, angle: (x + hx * math.cos(angle) - hy * math.sin(angle), y + hx * math.sin(angle) + hy * math.cos(angle))
        ax, ay, _, angle = self.world.pose_of(f"piece {number}")
        quarter = math.pi / 2
        sides = (-quarter, quarter) if kind != "curve" else (-quarter, 0.0, quarter, math.pi)
        ways = [(way, goal) for goal in goals if (way := grasp_for((*house(ax, ay, angle), angle), (*house(x, y, goal), goal), sides, self.turn))]
        if not ways:
            raise ValueError("no heading of the hand works for this turn")
        (_, _, first, last), goal = min(ways)
        yield from self.take(*house(ax, ay, angle), HOLD, first, 0.013)
        yield from self.put(f"piece {number}", (x, y, goal), *house(x, y, goal), HOLD, last, 0.013)

    def rest(self):
        """Lifts the hand and moves it out of the picture of the camera above."""
        yield from self.arrive()
        self.doing = "resting"
        yield from self.move(self.place[0], self.place[1], max(SAFE, self.place[2]), fast=0.4)
        yield from self.move(*REST, 0.0)

    def move_car(self, number, goal):
        """Takes a car by its sides and sets it down at (x, y, angle, height of the ground).

        The fingers fit a car in two headings only, and joint 7 does not reach every turn with them. Then the car goes to an empty place of the tray first,
        at an angle from which the hand can take it again for the rest of the turn.
        """
        x, y, z, angle = self.world.pose_of(f"car {number}")
        way = grasp_for((x, y, angle), goal, CAR_SIDES, self.turn)
        if way is None:
            yield from self.move_car(number, self.stop_over(number, goal))
            x, y, z, angle = self.world.pose_of(f"car {number}")
            way = grasp_for((x, y, angle), goal, CAR_SIDES, self.turn)
        first, last = way[2:]
        up = HOLD_CAR - lay.TOP - lay.CAR_UP - lay.CAR[2]  # above the middle of the car
        yield from self.take(x, y, z + up, first, 0.017)
        yield from self.put(f"car {number}", goal[:3], goal[0], goal[1], goal[3] + lay.CAR_UP + lay.CAR[2] + up, last, 0.017)

    def stop_over(self, number, goal):
        """The empty place of the tray, and the angle there, over which a car gets to its goal soonest. Both grasps still have to work if the car lies 3 degrees off."""
        x, y, _, angle = self.world.pose_of(f"car {number}")
        others = [*(f"piece {k}" for k in self.world.pieces), *(f"car {k}" for k in self.world.cars if k != number)]
        lie, options = [self.world.pose_of(name)[:2] for name in others], []
        for slot in lay.TRAY:
            if any(math.dist(slot, place) < 0.06 for place in lie):
                continue
            for quarter in range(4):
                spot = (*slot, quarter * math.pi / 2)
                ways = [(grasp_for((x, y, angle + off), spot, CAR_SIDES, self.turn), grasp_for((*slot, spot[2] + off), goal, CAR_SIDES, 0.0)) for off in (0.0, -0.05, 0.05)]
                if all(one and two for one, two in ways):
                    options.append(((ways[0][0][0] + ways[0][1][0]) / TURN + (math.dist((x, y), slot) + math.dist(slot, goal[:2])) / FAST, spot))
        if not options:
            raise ValueError("no way to turn this car, also not over the tray")
        return (*min(options)[1], lay.BED)

    def pull_lever(self):
        """Takes the grip of the lever and pulls it along its circle toward the robot."""
        self.doing, (x, y) = "pulling", lay.LEVER
        high = scene.LEVER_LONG - 0.012
        self.fingers = 0.016
        yield from self.over(x, y, 0.0, scene.LEVER_UP + scene.LEVER_LONG + 0.020)
        yield from self.wait(SETTLE)  # as in take(): otherwise a finger pushes the lever aside on its way down
        yield from self.move(x, y, scene.LEVER_UP + high, fast=0.25)
        self.fingers = CLOSED
        yield from self.wait(0.3)
        last = scene.LEVER_END - 0.03
        steps = round(0.8 * PACE / CONTROL_S)
        for i in range(1, steps + 1):
            k = i / steps
            angle = last * k**3 * (10 - 15 * k + 6 * k * k)
            self.place = np.array([x - high * math.sin(angle), y, scene.LEVER_UP + high * math.cos(angle)])
            yield
        self.fingers = 0.016
        yield from self.wait(0.15)
        self.doing = "waiting"
        yield from self.move(self.place[0], y, 0.20, fast=0.4)
