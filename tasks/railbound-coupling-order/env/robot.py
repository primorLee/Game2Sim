"""The skills that every plan shares: take a piece of track, lay it into a cell, pull the lever, and lift a car.

A skill is a generator. It yields once per control step, 50 times a second. A Robot takes where the fingertips should be and turns it
into targets for the seven motors of the arm. The hand always points down. The solver comes from our other table tasks with this robot.
"""

import math

import mujoco
import numpy as np

from env import layout as lay
from env import scene

CONTROL_S = 0.02
FAST, SLOW, SWIFT = 0.60, 0.12, 2.4  # m/s, m/s, and m/s2
SETTLE = 0.16  # s. The arm lags behind its targets by a few millimeters while it moves, and the cells leave 1 mm
TURN = 1.8  # rad/s, the hand about the vertical
REST = (0.28, 0.02, 0.42)  # from here the arm hides neither the board nor the tray from the camera above
READY = [0.0, -0.35, 0.0, -2.35, 0.0, 2.0, 0.785]  # a bent arm over the table, from which every pose is found
TOOL = 0.1034  # m from the hand to the point between the pads of the fingers
SAFE = 0.105  # height at which a piece in the hand passes over everything on the board
OPEN, CLOSED = 255.0, 0.0
FINGERS_FAST = 0.10  # m/s, each finger
HOLD = lay.TOP + 0.0125  # height of the fingertips at a house while the piece lies on the board
HOLD_CAR = lay.TOP + 0.018
CAR_SIDES = (0.0, math.pi)  # headings of the hand against a car, at which the fingers find its two long sides
JOINT_FAST = np.array([2.17, 2.17, 2.17, 2.17, 2.61, 2.61, 2.61])  # rad/s, the limits of the data sheet


def opening(half):
    """The command that puts each finger `half` meters from the middle."""
    return 255.0 * half / 0.04


def reachable(x, y, turn):
    """Whether joint 7 can hold this heading there. Joint 1 turns the whole arm toward the place. The limits of joint 7 are 2.9 rad to both sides, but
    near the tray the other joints take 0.3 rad of that. We tried every cell and every place in the tray in steps of 0.1 rad."""
    return -2.6 < 0.785 + math.atan2(y, x) - turn < 2.4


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


class Arm:
    """Turns a place of the fingertips and a heading of the hand into angles of the seven joints."""

    def __init__(self):
        self.model = scene.robot_spec(False).compile()
        self.data = mujoco.MjData(self.model)
        self.hand = self.model.body("hand").id
        self.low, self.high = self.model.jnt_range[:7].T
        self.jac = np.zeros((6, self.model.nv))

    def solve(self, q, place, turn, rounds=4):
        q, c, s = np.array(q, float), math.cos(turn), math.sin(turn)
        goal = np.array([[c, s, 0.0], [s, -c, 0.0], [0.0, 0.0, -1.0]])  # columns: the axes of the hand. Its camera sits on the x side, and the fingers open along y
        for _ in range(rounds):
            self.data.qpos[:7] = q
            mujoco.mj_kinematics(self.model, self.data)
            mujoco.mj_comPos(self.model, self.data)
            turned = self.data.xmat[self.hand].reshape(3, 3)
            at = self.data.xpos[self.hand] + TOOL * turned[:, 2]
            twist = 0.5 * sum(np.cross(turned[:, i], goal[:, i]) for i in range(3))
            off = np.concatenate([np.subtract(place, at), twist])
            mujoco.mj_jac(self.model, self.data, self.jac[:3], self.jac[3:], at, self.hand)
            j = self.jac[:, :7]
            inverse = j.T @ np.linalg.inv(j @ j.T + 1e-5 * np.eye(6))
            calm = 0.05 * (np.array(READY) - q)
            calm[6] = 0.0
            q = np.clip(q + inverse @ off + (np.eye(7) - inverse @ j) @ calm, self.low, self.high)
        return q, float(np.linalg.norm(off))


class Robot:
    def __init__(self, world):
        self.world, self.arm = world, Arm()
        self.place, self.turn = np.array(REST), 0.0
        self.fingers = self.grip = OPEN
        self.doing = "waiting"
        self.joints, _ = self.arm.solve(READY, self.place, self.turn, rounds=80)
        self.missed = 0.0  # the largest error of the solver in m and rad, for the tests

    def advance(self):
        """One control step: hands the targets to the motors."""
        wanted, off = self.arm.solve(self.joints, self.place, self.turn)
        self.missed = max(self.missed, off)
        most = JOINT_FAST * CONTROL_S
        self.joints = self.joints + np.clip(wanted - self.joints, -most, most)
        most = FINGERS_FAST * CONTROL_S * 255 / 0.04
        self.grip += max(-most, min(most, self.fingers - self.grip))
        self.world.command(self.joints, self.grip)

    # the skills

    def wait(self, seconds):
        for _ in range(round(seconds / CONTROL_S)):
            yield

    def until(self, true, most_s):
        for _ in range(round(most_s / CONTROL_S)):
            if true():
                return True
            yield
        return bool(true())

    def still(self, name):
        """Waits for SETTLE, and then until the thing in the hand stands still, for 2 s at most. Close to its own foot, the arm needs longer to catch up."""
        now = self.world.pose_of(name)
        for k in range(round(2.0 / CONTROL_S)):
            last, now = now, self.world.pose_of(name)
            if k >= round(SETTLE / CONTROL_S) and math.dist(last[:3], now[:3]) < 2e-4:  # slower than 1 cm/s
                return
            yield

    def move(self, x, y, z, turn=None, fast=FAST):
        """Moves the fingertips in a straight line, and starts and stops gently."""
        begin, goal, first = self.place.copy(), np.array([x, y, z]), self.turn
        last = first if turn is None else turn
        far = float(np.linalg.norm(goal - begin))
        seconds = max(1.875 * far / fast, math.sqrt(5.78 * far / SWIFT), 1.875 * abs(last - first) / TURN, CONTROL_S)
        steps = math.ceil(seconds / CONTROL_S)
        for i in range(1, steps + 1):
            k = i / steps
            k = k**3 * (10 - 15 * k + 6 * k * k)
            self.place, self.turn = begin + k * (goal - begin), first + k * (last - first)
            yield

    def over(self, x, y, turn=None):
        """Goes to a place above everything on the table."""
        yield from self.move(self.place[0], self.place[1], max(SAFE, self.place[2]), fast=0.4)
        yield from self.move(x, y, SAFE, turn)

    def take(self, x, y, z, turn, wide):
        self.doing = "grasping"
        self.fingers = opening(wide)
        yield from self.over(x, y, turn)
        yield from self.move(x, y, z + 0.030, fast=0.30)
        yield from self.wait(SETTLE)  # the arm lags to the side too, and a finger must not come down on the house
        yield from self.move(x, y, z, fast=0.15)
        yield from self.wait(SETTLE)
        self.fingers = CLOSED
        yield from self.wait(0.30)

    def put(self, name, goal, x, y, z, turn, wide):
        """Sets down the thing in the hand. `goal` is where it belongs, as (x, y, angle), and x, y, z and `turn` are where the hand goes for that.

        A thing can slip by 2 or 3 mm in the fingers on the way. So the hand stops just above the place, looks at the thing, and moves over by what is missing.
        """
        self.doing = "turning" if abs(turn - self.turn) > 0.3 else "carrying"
        yield from self.over(x, y, turn)
        self.doing = "inserting"
        yield from self.move(x, y, z + 0.012, fast=0.30)
        yield from self.still(name)
        ax, ay, _, angle = self.world.pose_of(name)
        twist = (goal[2] - angle + math.pi) % (2 * math.pi) - math.pi
        x, y, turn = x + goal[0] - ax, y + goal[1] - ay, turn + twist
        yield from self.move(x, y, z + 0.0095, turn, fast=SLOW)
        yield from self.still(name)
        yield from self.move(x, y, z + 0.0005, fast=SLOW)
        self.fingers = opening(wide)
        yield from self.wait(0.20)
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
        self.fingers = opening(0.016)
        yield from self.over(x, y, 0.0)
        yield from self.move(x, y, scene.LEVER_UP + high, fast=0.25)
        self.fingers = CLOSED
        yield from self.wait(0.3)
        last = scene.LEVER_END - 0.03
        for i in range(1, 41):
            k = i / 40
            angle = last * k**3 * (10 - 15 * k + 6 * k * k)
            self.place = np.array([x - high * math.sin(angle), y, scene.LEVER_UP + high * math.cos(angle)])
            yield
        self.fingers = opening(0.016)
        yield from self.wait(0.15)
        self.doing = "waiting"
        yield from self.move(self.place[0], y, 0.20, fast=0.4)
