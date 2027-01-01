"""The skills that every plan shares: lift the passport aside, put it back, stamp, and hand the papers back.

A skill is a generator. It yields once per control step, 50 times a second. A Robot takes where the hand should be and turns it into
targets for the seven motors of the arm. The hand always points down.
"""

import math

import mujoco
import numpy as np

from env import layout as lay
from env import scene

CONTROL_S = 0.02
FAST, SLOW, SWIFT = 0.55, 0.16, 2.2  # m/s, m/s, and m/s2
REST = (0.40, 0.24, 0.30)  # beside the papers, so that the camera under the ceiling sees them
READY = [0.1, 0.25, -0.1, -2.35, 0.1, 2.6, 2.2]  # a bent arm over the desk. Every pose is found from here, and stays as close to it as it can
TOOL = 0.1034  # m from the hand to the point between the fingertips
SAFE = 0.235  # height at which the fingertips pass over everything on the desk
OPEN, AJAR, CLOSED = 255.0, 120.0, 0.0
FINGERS_FAST = 0.10  # m/s, each finger
GRIP_UP = 0.0105  # how far above the lower side of the passport the fingers hold it
JOINT_FAST = np.array([2.17, 2.17, 2.17, 2.17, 2.61, 2.61, 2.61])  # rad/s, the limits of the data sheet


class Arm:
    """Turns a place of the fingertips and a heading of the fingers into angles of the seven joints."""

    def __init__(self):
        self.model = scene.robot_spec(False).compile()
        self.data = mujoco.MjData(self.model)
        self.hand = self.model.body("hand").id
        self.low, self.high = self.model.jnt_range[:7].T
        self.jac = np.zeros((6, self.model.nv))

    def solve(self, q, place, turn, rounds=4):
        """`turn` is the heading of the line between the fingers, against x."""
        q, c, s = np.array(q, float), math.cos(turn), math.sin(turn)
        goal = np.array([[s, -c, 0.0], [-c, -s, 0.0], [0.0, 0.0, -1.0]])  # columns: the axes of the hand. The fingers open along its y axis, and its camera sits toward the right of the desk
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
            q = np.clip(q + inverse @ off + (np.eye(7) - inverse @ j) @ calm, self.low, self.high)
        return q, float(np.linalg.norm(off))


class Robot:
    def __init__(self, world):
        self.world, self.arm = world, Arm()
        self.place, self.turn = np.array(REST), 0.0
        self.fingers = self.grip = OPEN
        self.doing = "waiting"
        self.joints, _ = self.arm.solve(READY, self.place, self.turn, rounds=60)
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

    def move(self, x, y, z, turn=None, fast=FAST):
        """Moves the fingertips in a straight line, and starts and stops gently."""
        begin, goal, first = self.place.copy(), np.array([x, y, z]), self.turn
        last = first if turn is None else turn
        far = float(np.linalg.norm(goal - begin))
        seconds = max(1.875 * far / fast, math.sqrt(5.78 * far / SWIFT), 1.875 * abs(last - first) / 1.5, CONTROL_S)
        steps = math.ceil(seconds / CONTROL_S)
        for i in range(1, steps + 1):
            k = i / steps
            k = k**3 * (10 - 15 * k + 6 * k * k)
            self.place, self.turn = begin + k * (goal - begin), first + k * (last - first)
            yield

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
        """Lifts the passport off the permit, looks at the permit, and puts the passport back. Returns what it read on the permit."""
        home = self.world.pose_of("passport")
        yield from self.take_passport()
        self.doing = "lifting"
        x, y, z, turn = home
        yield from self.move(x, y, z + 0.10)
        yield from self.put_passport(*lay.ASIDE, floor=0.0, turn=0.0)
        yield from self.look_at(*self.world.pose_of("permit")[:2])
        seen = self.world.read("permit")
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

    def hand_back(self):
        """Pushes the drawer out to the traveller with closed fingers, and gets out of the way."""
        self.doing = "pushing"
        self.fingers = CLOSED
        x = lay.LIP_X - 0.004 - 0.016
        yield from self.over(x - 0.02, 0.0, 0.0)
        yield from self.move(x - 0.02, 0.0, 0.026)
        yield from self.move(x + lay.DRAWER_OUT + 0.004, 0.0, 0.026, fast=0.35)
        yield from self.wait(0.1)
        yield from self.move(x + lay.DRAWER_OUT - 0.03, 0.0, 0.026)
        yield from self.move(REST[0], 0.0, 0.12)
        self.fingers, self.doing = OPEN, "waiting"
        yield from self.move(*REST)
