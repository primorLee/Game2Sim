"""Moves the robot: its base, its arm, its fingers and its head. Needs no simulator.

Every motion returns when it is over, and says whether it got where it should. Something in the
way holds it up; then it stops there and does not push on.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Iterator

import numpy as np

from haul.arm import CONTROL_S, LIFT, LIFT_SPEED, READY, SPEED, Path, grip_pose, straight, swing, through
from haul.head import Head
from haul.robot import own_gap
from haul.turns import Pose, turn_z, yaw_of

# In m/s and rad/s at most, and in m/s^2 and rad/s^2 on average while it gets faster. In the middle
# of that it is 1.5 times as much.
DRIVE_SPEED, DRIVE_ACCELERATION = 0.8, 0.8
SPIN_SPEED, SPIN_ACCELERATION = 1.4, 2.0
OPEN = 0.04  # of each finger, from the middle
SHUT = -0.03  # never reached: what is held stops the fingers
FINGER_SPEED = 0.05  # m/s, each, as the maker of the hand says
PRESS_M = 0.02  # the fingers aim so far into what they hold, which makes 40 N. With the 70 N that the
# maker of the hand allows they sink into thin handles: the simulator cannot hold them apart

BASE_LAG = 0.06  # metres, or radians: more than this means that something is in the way
HAND_LAG = 0.03
FEELS_AT = 0.006  # a hand that feels its way down stops when it hangs back by so much more
PATIENCE_S = 0.4
LOOKS_EVERY = 5  # control steps between two places where a way is checked, or remembered

DOWN = np.diag([1.0, -1.0, -1.0])  # the hand's axes when its fingers point down
CARRY_LIFT = 0.07
# An empty hand is carried closer to the body, to its right and higher, with the lift all the way up.
# Straight ahead it would hide a third of what it can reach from the head camera, and it would push
# over what stands on a sideboard when the robot comes close.
ASIDE = straight(READY, np.array([0.26, -0.16, 0.85]), DOWN).joints[-1]
# The arm reaches farthest at these heights when the lift is down. The lift moves no more than it
# has to in order to stay between them.
COMFORT = 0.25, 0.68


def pointing_down(at, across: float = math.pi / 2) -> Pose:
    """A hand with its fingers down that close along the direction `across`, seen from the base.
    Of the two ways to do so it takes the one that turns the wrist less."""
    return hand_down(at, math.remainder(across - math.pi / 2, math.pi))


def hand_down(at, yaw: float) -> Pose:
    """A hand with its fingers down. With no yaw they close from side to side."""
    return Pose(np.asarray(at, dtype=float), turn_z(yaw) @ DOWN)


def hand_yaw(hand: Pose) -> float:
    return yaw_of(hand.turn @ DOWN)


def takes(length: float, speed: float, acceleration: float) -> float:
    """Seconds from rest to rest."""
    if length <= 1e-9:
        return 0.0
    ramp = min(speed / acceleration, math.sqrt(length / acceleration))
    return length / min(speed, length / ramp) + ramp


def glide(length: float, speed: float, acceleration: float) -> Iterator[tuple[float, float]]:
    """How far along and how fast after every control step, from rest to rest."""
    if length <= 1e-9:
        return
    ramp = min(speed / acceleration, math.sqrt(length / acceleration))
    top = min(speed, length / ramp)
    seconds = takes(length, speed, acceleration)
    steps = max(2, math.ceil(seconds / CONTROL_S))
    t = np.arange(steps + 1) * seconds / steps
    share = np.clip(np.minimum(t, seconds - t) / ramp, 0, 1)
    speeds = top * share**2 * (3 - 2 * share)
    far = np.concatenate([[0], np.cumsum((speeds[1:] + speeds[:-1]) / 2)])
    yield from zip(far[1:] * length / far[-1], speeds[1:])


class Body:
    def __init__(self, robot, tick: Callable[[], None]):
        """`tick` lets one control step pass, in which the robot follows what it was told last."""
        self._robot, self._tick = robot, tick
        self.head = Head()
        state = robot.state()  # and these are where all of it should be
        self.base = state[:3]  # x, y and turn in the house
        self.lift = float(state[3])
        self.arm = state[4:11]
        self.fingers = OPEN
        self._trail: list[np.ndarray] = []  # how the arm got here from the pose for driving around
        self.felt = False  # whether something has held up the hand on its last way

    # ------------------------------------------------------------ time

    def _pass(self, base=(0.0, 0.0, 0.0), lift=0.0, arm=np.zeros(7), fingers=0.0) -> None:
        """One control step. The arguments are speeds."""
        goal = [*self.base, self.lift, *self.arm, self.fingers, self.fingers]
        self._robot.drive(np.array(goal), np.array([*base, lift, *arm, fingers, fingers]))
        self.head.step(CONTROL_S)
        self._tick()

    def wait(self, seconds: float) -> None:
        for _ in range(round(seconds / CONTROL_S)):
            self._pass()

    # ------------------------------------------------------------ base

    def go(self, x: float, y: float, turn: float, speed=0.6, spin=1.2) -> bool:
        """Drive straight to a place in the house and turn evenly on the way."""
        start = self.base.copy()
        shift = np.array([x - start[0], y - start[1], math.remainder(turn - start[2], math.tau)])
        length, angle = math.hypot(shift[0], shift[1]), abs(shift[2])
        speed, spin = min(speed, DRIVE_SPEED), min(spin, SPIN_SPEED)
        # One of the two takes longer and sets the pace for both.
        if takes(length, speed, DRIVE_ACCELERATION) >= takes(angle, spin, SPIN_ACCELERATION):
            way, whole = glide(length, speed, DRIVE_ACCELERATION), length
        else:
            way, whole = glide(angle, spin, SPIN_ACCELERATION), angle
        return self.follow((start + shift * far / whole, shift * v / whole) for far, v in way)

    def follow(self, way: Iterable[tuple[np.ndarray, np.ndarray]]) -> bool:
        """Drive from place to place, one for every control step: x, y and turn in the house, and
        the speeds of the three."""
        held_up = 0.0
        for place, speeds in way:
            self.base = place
            while self._lags():
                held_up += CONTROL_S
                if held_up > PATIENCE_S:
                    self.stay()
                    return False
                self._pass()
            self._pass(speeds)
        self._settle()
        return True

    def wheel(self, ahead: float, turn: float, spin=0.8) -> bool:
        """Turn on the spot around a point that lies `ahead` of the base, such as the middle of the
        robot and the cart that it holds."""
        x, y, facing = self.base
        middle = np.array([x + ahead * math.cos(facing), y + ahead * math.sin(facing)])

        def way():
            sign = math.copysign(1.0, turn)
            for far, v in glide(abs(turn), min(spin, SPIN_SPEED), SPIN_ACCELERATION / 2):
                now = facing + sign * far
                look = np.array([math.cos(now), math.sin(now)])
                side = np.array([look[1], -look[0]]) * ahead * sign * v
                yield np.array([*(middle - ahead * look), now]), np.array([*side, sign * v])

        return self.follow(way())

    def drive(self, ahead=0.0, left=0.0, turn=0.0, speed=0.6, spin=1.2) -> bool:
        """The same, as seen from the robot."""
        x, y, facing = self.base
        c, s = math.cos(facing), math.sin(facing)
        return self.go(x + c * ahead - s * left, y + s * ahead + c * left, facing + turn, speed, spin)

    def stay(self) -> None:
        """Stop pushing: aim at where the base is."""
        self.base = self._robot.state()[:3]
        self._pass()

    def _lags(self) -> bool:
        lag = self.base - self._robot.state()[:3]
        return math.hypot(lag[0], lag[1]) > BASE_LAG or abs(lag[2]) > BASE_LAG

    def _settle(self) -> None:
        for _ in range(30):
            if np.max(np.abs(self._robot.speeds()[:3])) < 0.01:
                break
            self._pass()

    # ------------------------------------------------------------ arm

    def aim(self) -> Pose:
        """Where the grip point should be, seen from the base on the floor."""
        at, turn = grip_pose(self.arm)
        return Pose(at + (0, 0, self.lift), turn)

    def seen_from_base(self, place: Pose) -> Pose:
        """What is given in the house."""
        x, y, turn = self.base
        return Pose(np.array([x, y, 0.0]), turn_z(turn)).into(place)

    def reaches(self, *poses: Pose) -> bool:
        """Whether the hand can go through all of these in straight lines."""
        return self.arm_after(*poses) is not None

    def arm_after(self, *poses: Pose) -> tuple[np.ndarray, float] | None:
        """The arm's joints and its lift when the hand has gone through all of these in straight
        lines. None if it cannot."""
        joints, before = self.arm, self.lift
        for pose in poses:
            lift = _lift_for(pose, before)
            path = straight(joints, pose.at - (0, 0, lift), pose.turn)
            if not path.complete or not _is_clear(path, before, lift):
                return None
            joints, before = path.joints[-1], lift
        return joints, before

    def reach(self, pose: Pose, speed: float = SPEED, feel=False) -> bool:
        """Move the grip point straight to a pose, seen from the base. It does not even start if
        the arm would run into the robot itself. With `feel` the hand stops as soon as anything
        holds it up a little. `felt` tells afterwards whether that was why it has not got there."""
        self.felt = False
        lift = _lift_for(pose, self.lift)
        seconds = 1.875 * max(
            abs(lift - self.lift) / LIFT_SPEED,
            float(np.linalg.norm(pose.at - self.aim().at)) / speed,
        )
        path = straight(self.arm, pose.at - (0, 0, lift), pose.turn, speed, seconds)
        return _is_clear(path, self.lift, lift) and self._follow(path, lift, feel) and path.complete

    def carry(self, aside: bool = False) -> bool:
        """Bring the arm into the pose in which the robot drives around. The one that is `aside` is
        for an empty hand."""
        joints, lift = (ASIDE, LIFT[1]) if aside else (READY, CARRY_LIFT)
        at, turn = grip_pose(joints)
        there = self.reach(Pose(at + (0, 0, lift), turn))
        if not there:
            path = swing(self.arm, joints)
            if not _is_clear(path, self.lift, lift):  # then back the way it came
                back = [self.arm, *self._trail[::-1]]
                steps = 1 + math.ceil(np.max(np.abs(joints - back[-1])) / 0.05)
                path = through([*back, *np.linspace(back[-1], joints, steps + 1)[1:]])
            there = self._follow(path, lift)
        if there:
            self._trail = []
        return there

    def _follow(self, path: Path, lift: float, feel=False) -> bool:
        held_up, start = 0.0, self.lift
        usual = self._lag(grip_pose(self.arm)[0])  # what the hand holds may weigh it down
        for i, (joints, speeds, point, share) in enumerate(zip(path.joints, path.speeds, path.points, path.share)):
            if i % LOOKS_EVERY == 0:
                self._trail.append(self.arm)
            before, self.arm, self.lift = self.lift, joints, start + (lift - start) * share
            self._pass(lift=(self.lift - before) / CONTROL_S, arm=speeds)
            lag = self._lag(point) - usual
            if np.linalg.norm(lag) > HAND_LAG or (feel and lag[2] < -FEELS_AT):
                held_up += CONTROL_S
                if feel or held_up > PATIENCE_S:
                    self.felt = True
                    state = self._robot.state()
                    self.lift, self.arm = float(state[3]), state[4:11]
                    self._pass()
                    return False
        return True

    def _lag(self, point: np.ndarray) -> np.ndarray:
        """From where the grip point is to where it should be."""
        state = self._robot.state()
        return point + (0, 0, self.lift) - grip_pose(state[4:11])[0] - (0, 0, state[3])

    # ------------------------------------------------------------ fingers

    def open(self, each: float = OPEN) -> None:
        while self.fingers < each - 1e-9:
            self._move_fingers(min(each, max(self.fingers, 0.0) + FINGER_SPEED * CONTROL_S))
        self.wait(0.1)

    def close(self, each: float = SHUT, press: float = PRESS_M) -> float:
        """Close the fingers until something stops them, or until each is so far from the middle.
        Returns how far apart they are then. The fingers press with 2 N for every mm of `press`."""
        while self.fingers > each + 1e-9:
            if self._robot.state()[11:].mean() - self.fingers > press:
                break
            self._move_fingers(max(each, self.fingers - FINGER_SPEED * CONTROL_S))
        self.wait(0.2)
        return float(self._robot.state()[11:].sum())

    def _move_fingers(self, to: float) -> None:
        speed = (to - self.fingers) / CONTROL_S
        self.fingers = to
        self._pass(fingers=speed)


def _is_clear(path: Path, before: float, lift: float) -> bool:
    """Whether the arm stays out of the robot's own mast, column and base while the lift moves too.
    Where it is too close already, it may go away."""
    if not len(path.joints):
        return True
    looks = [*range(0, len(path.joints), LOOKS_EVERY), len(path.joints) - 1]
    gaps = own_gap(path.joints[looks], before + (lift - before) * path.share[looks])
    return bool(np.all(gaps > min(0.0, gaps[0]) - 0.002))


def _lift_for(pose: Pose, now: float) -> float:
    height = float(pose.at[2])
    lift = min(max(now, height - COMFORT[1]), height - COMFORT[0])
    return min(max(lift, LIFT[0]), LIFT[1])
