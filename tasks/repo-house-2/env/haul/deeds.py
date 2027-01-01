"""What the robot does when a model uses one of its tools.

Nothing in here knows what the pictures show, nor tells whether a motion did what it was meant to
do. Friction alone holds things. Whatever goes wrong only shows in the next pictures, and in the
few numbers that the game itself shows to its players.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np

from haul.arm import HAND_TO_GRIP, LIFT, READY, grip_pose
from haul.body import ASIDE, CARRY_LIFT, DRIVE_ACCELERATION, FINGER_SPEED, OPEN, PRESS_M, SHUT, hand_down, hand_yaw, pointing_down
from haul.cart import BAR, BEHIND
from haul.env import Haul
from haul.head import REST, WRIST_EYE, WRIST_TURN
from haul.house import PLATFORM
from haul.robot import CLOSEST, RADIUS, STEP_BACK
from haul.seen import Pixel, View
from haul.shapes import Box, gaps
from haul.tools import WIDEST_CM
from haul.turns import Pose
from haul.ways import BACKS_OFF, EASY, Reach, Ways, along

DRIVES, SPINS, PUSHES = 0.7, 1.2, 0.55  # m/s, rad/s and m/s
FREE, LOWERS, LIFTS = 0.6, 0.12, 0.25  # speeds of the hand in m/s: through the air, down and up
CARRIED = grip_pose(READY)[0]  # where the hand is while the robot drives, before the lift goes up
EMPTY = grip_pose(ASIDE)[0] + (0, 0, LIFT[1])  # and where an empty one is
AROUND, AROUND_FULL = 0.14, 0.18  # metres that an open hand, and what one can hold, take up around these places
TURNS = 0.46  # with so much room around the base an empty hand touches nothing when the robot turns
SAFE = float(CARRIED[2]) + CARRY_LIFT  # height at which the hand passes over the cart
ABOVE = 0.12  # a hand begins to go down slowly so far above its target, and is raised by so much
WITH_A_THING = 0.35  # what hangs in the hand may reach so far down
CLOSE_BY = 0.15  # a hand that is low need not be raised to go so far
FINGERTIP = 0.009  # from the grip point to the ends of the fingers
NARROWEST = 0.005  # two fingers cannot point at the same place
CLOSES_S = (OPEN + PRESS_M) / FINGER_SPEED + 0.2  # seconds until open fingers have closed around nothing
PRESSES = 0.022  # so far below the place that it points at the hand pushes
ON_FLOOR = 0.03  # what a pixel shows is the floor if it is no higher
MIDDLE = 0.50  # from the robot to the middle between its back and the front of the cart it holds
CART_AHEAD = BEHIND - float(BAR[0])  # from the robot to the middle of the cart that it holds
LEAVES = 180, 135, -135, 90, -90, 45, -45, 0  # ways to where it can turn, in degrees from where it looks

TOO_FAR = "The arm cannot get the hand there from here."
HELD_UP = "The robot stopped early, because something is in the way."
TOO_CLOSE = "Something is so close to the robot that it cannot drive off. Take a step away from it first."
NO_WAY = "There is no way to get there."
NO_ROOM_BEHIND = "To draw in its arm, the robot has to back away from where the hand is, and there is no room for that. Take a step to another place first."
NOT_DOWN = "The hand cannot get down far enough there from here. It has not let go, and has been raised again."
STILL_SHUT = "The fingers are still closed from the last grasp. Use `place` or `let_go` first."


class NotPossible(Exception):
    """The robot has not done it, and in most cases not even tried."""


def _towards(turn: float) -> np.ndarray:
    return np.array([math.cos(turn), math.sin(turn)])


class Deeds:
    def __init__(self, env: Haul):
        self.env, self.body = env, env.body
        self.ways = Ways(env.house)
        self.views: dict[str, View] = {}  # the last pictures
        self.shut = False  # The fingers have closed for a grasp and not opened again. The robot treats
        # them as full then: that there may be nothing between them is for the model to see.
        self._grip_then = env.world.sim.robot.grip()  # where the hand was when they were taken

    def look_around(self) -> dict[str, View]:
        """Take new pictures."""
        self.views = self.env.see()
        self._grip_then = self.env.world.sim.robot.grip()
        return self.views

    # ---------------------------------------------------------------- the base

    def drive(self, to, facing: float) -> str | None:
        return self._drive(np.asarray(to, dtype=float), lambda place: math.radians(facing))

    def _drive(self, goal: np.ndarray, facing: Callable[[np.ndarray], float]) -> str | None:
        """`facing` says where to look from the place where the robot will stop."""
        self._not_with_the_cart()
        if self.env.house.room_at(goal) not in self.env.on_map():
            raise NotPossible("That place is not on the map yet.")
        others = [self.env.cart_box(), *self.env.on_the_floor()]
        if (platform := self._under_the_press()) is not None and self._gets_off(platform, others):
            others.append(platform)
        place, reach = self._free_near(goal, facing, others)
        if place is None:
            raise NotPossible(NO_WAY if reach.leads_away else TOO_CLOSE)
        # Never back off into a corner from where there is no way on.
        self._draw_in(others, lambda there: math.isfinite(self.ways.reach(there, others).cost(place)))
        self.body.head.turn()
        place, reach = self._free_near(goal, facing, others)  # again, as it may have backed off
        if place is None:
            raise NotPossible(NO_WAY)
        turn = self._near(facing(place))
        # Turn where there is room for the hand, and go straight over the last bit.
        before = self._where_to_turn(place, turn, others, lambda there: math.isfinite(reach.cost(there)))
        if before is place:
            before = place - STEP_BACK * _towards(turn)
        if self.ways.free(before[None], others)[0] < CLOSEST or not math.isfinite(reach.cost(before)):
            before = place
        way = along(reach.way(before), self.body.base[2], turn, DRIVES, SPINS, DRIVE_ACCELERATION)
        done = self.body.follow(way) and self.body.go(*place, self._near(turn), 0.35)
        return None if done else HELD_UP

    def go_to(self, camera: str, floor: Pixel, face: Pixel) -> str | None:
        spot, other = self._seen(camera, floor), self._seen(camera, face)
        if spot[2] > ON_FLOOR:
            raise NotPossible("That is not a place on the floor.")
        if np.linalg.norm((other - spot)[:2]) < 0.05:
            raise NotPossible("The place to face has to be somewhere else than the place to stop at.")

        def facing(place: np.ndarray) -> float:
            way = other[:2] - (place if np.linalg.norm(other[:2] - place) > 0.05 else spot[:2])
            return math.atan2(way[1], way[0])

        return self._drive(spot[:2], facing)

    def step(self, ahead_cm: float = 0, left_cm: float = 0, turn_degrees: float = 0) -> str | None:
        self._not_with_the_cart()
        self.body.head.turn()
        done = self.body.drive(ahead_cm / 100, left_cm / 100, math.radians(turn_degrees), 0.4, 0.8)
        return None if done else HELD_UP

    def push(self, to=None, metres: float | None = None) -> str | None:
        if (to is None) == (metres is None):
            raise NotPossible("Give either `to` or `metres`.")
        row = self.env.at_bar
        if row is None:
            raise NotPossible("The hand does not hold the bar of the cart.")
        # Something big has its middle elsewhere than the cart, and turns around another point.
        far, between = (CART_AHEAD, MIDDLE) if row == self.env.world.cart_row else self.env.ahead_of_bar(row)
        body = self.body
        body.head.turn()
        x, y, turn = body.base
        look = np.array([math.cos(turn), math.sin(turn)])
        if to is not None:
            middle = np.array([x, y]) + between * look
            way = np.asarray(to, dtype=float) - middle
            metres = float(np.linalg.norm(way)) - (far - between)
            if np.linalg.norm(way) > 0.05:
                turn = self._near(math.atan2(way[1], way[0]))
                if abs(turn - body.base[2]) > 0.01 and not body.wheel(between, turn - body.base[2], 0.75 * SPINS):
                    return HELD_UP
                look = np.array([math.cos(turn), math.sin(turn)])
        x, y = body.base[:2] + look * metres
        return None if body.go(x, y, turn, PUSHES) else HELD_UP

    def look(self, left_degrees: float = 0, down_degrees: float = math.degrees(REST[1])) -> None:
        head = self.body.head
        head.turn(math.radians(left_degrees), math.radians(down_degrees))
        while head.turning:
            self.body.wait(0.01)

    # ---------------------------------------------------------------- the hand, by pointing

    def look_closely(self, camera: str, at: Pixel, from_cm: float = 25) -> str | None:
        self._not_with_the_cart()
        target = self.body.seen_from_base(Pose(self._seen(camera, at), np.eye(3))).at
        down = hand_down((0, 0, 0), 0.0).turn
        lens = Pose(WRIST_EYE - (0, 0, HAND_TO_GRIP), WRIST_TURN)  # seen from the grip point
        away = down @ (lens.at - lens.turn[:, 2] * from_cm / 100)
        ways = self._way_over(Pose(target - away, down))
        if not self.body.reaches(*ways):
            raise NotPossible(TOO_FAR)
        return None if self._go(ways) else HELD_UP

    def grasp(self, camera: str, finger_a: Pixel, finger_b: Pixel, depth_cm: float = 4) -> str | None:
        self._not_with_the_cart()
        body, view = self.body, self._view(camera)
        if self.shut:
            raise NotPossible(STILL_SHUT)
        for finger in (finger_a, finger_b):
            self._seen(camera, finger)
        top = view.line(finger_a, finger_b)[:, 2].max()
        tips = top - depth_cm / 100
        ground = min(self._seen(camera, finger)[2] for finger in (finger_a, finger_b))
        if ground < top - 0.005:  # what the thing stands on stops the fingers, so do not aim below it
            tips = max(tips, ground)
        a, b = view.at_height(finger_a, tips), view.at_height(finger_b, tips)
        if a is None or b is None:
            raise NotPossible(TOO_FAR)
        a, b = (body.seen_from_base(Pose(p, np.eye(3))).at for p in (a, b))
        gap = math.hypot(*(b - a)[:2])
        if gap > WIDEST_CM / 100 + 0.002:
            raise NotPossible(f"These two places are {gap * 100:.1f} cm apart. The hand opens {WIDEST_CM:.0f} cm.")
        if gap < NARROWEST:
            raise NotPossible("The two fingers need places on different sides of a thing.")
        at = (a + b) / 2 + (0, 0, FINGERTIP)
        around = pointing_down(at, math.atan2(*(b - a)[1::-1]))
        above = Pose(at + (0, 0, ABOVE), around.turn)
        ways = self._way_over(above)
        if not body.reaches(*ways, around):
            raise NotPossible(TOO_FAR)
        if self.env.fingers_apart < 2 * OPEN - 0.004:
            body.open()
        if not self._go(ways):
            return HELD_UP
        if not body.reach(around, LOWERS, feel=True) and not body.felt:
            self._leave()
            raise NotPossible(TOO_FAR)
        begun = self.env.game.time
        body.close()
        # Around a thing the fingers stop earlier. The time that the answer tells must not give that away.
        body.wait(max(begun + CLOSES_S - self.env.game.time, 0.0))
        self.shut = True
        if self.env.at_bar is None:
            self._leave()
        self.env.count_grasp()
        return None

    def place(self, camera: str, at: Pixel, held: Pixel | None = None, held_camera: str | None = None, turn_degrees: float = 0) -> str | None:
        self._not_with_the_cart()
        body = self.body
        target = body.seen_from_base(Pose(self._seen(camera, at), np.eye(3))).at
        part = np.zeros(3)
        if held is not None:
            part = self._grip_then.points_into(self._seen(held_camera or camera, held))
        yaw = math.remainder(hand_yaw(body.aim()) + math.radians(turn_degrees), math.tau)
        turn = hand_down((0, 0, 0), yaw).turn
        x, y, _ = target - turn @ part
        over = Pose(np.array([x, y, max(SAFE, target[2] + WITH_A_THING)]), turn)
        now = body.aim()
        up = Pose(np.array([*now.at[:2], max(now.at[2], over.at[2])]), now.turn)
        for spare in (0.0, 0.05, 0.10):  # what hangs in the hand will touch something earlier
            down = Pose(np.array([x, y, target[2] + FINGERTIP + spare]), turn)
            straight_up = body.reaches(up, over, down)  # but not far away from the base
            if straight_up or body.reaches(over, down):
                break
        else:
            raise NotPossible(TOO_FAR)
        if not (self._go([up, over], LIFTS, FREE) if straight_up else self._go([over])):
            return HELD_UP  # and keeps what it holds
        got_there = body.reach(down, LOWERS, feel=True)
        if not body.felt and (spare > 0 or not got_there):  # it has touched nothing
            self._leave()
            raise NotPossible(NOT_DOWN)
        self._open()
        self._leave()
        return None

    def press(self, camera: str, at: Pixel) -> str | None:
        self._not_with_the_cart()
        body = self.body
        target = body.seen_from_base(Pose(self._seen(camera, at), np.eye(3))).at + (0, 0, FINGERTIP)
        above, down = pointing_down(target + (0, 0, ABOVE)), pointing_down(target - (0, 0, PRESSES))
        ways = self._way_over(above)
        if not body.reaches(*ways, down):
            raise NotPossible(TOO_FAR)
        body.close()
        if not self._go(ways):
            return HELD_UP
        got_there = body.reach(down, 0.15)
        self._leave()
        if not got_there and not body.felt:
            raise NotPossible(TOO_FAR)
        return None

    def let_go(self) -> None:
        self._open()
        self._leave()

    # ---------------------------------------------------------------- the hand, in numbers

    def move_hand(self, to, yaw_degrees: float | None = None, speed: float = 0.3) -> str | None:
        yaw = hand_yaw(self.body.aim()) if yaw_degrees is None else math.radians(yaw_degrees)
        goal = hand_down(to, yaw)
        if not self.body.reaches(goal):
            raise NotPossible(TOO_FAR)
        if self.body.reach(goal, speed):
            return None
        if not self.body.felt:
            raise NotPossible(TOO_FAR)
        return HELD_UP

    def move_hand_by(self, by, turn_degrees: float = 0, speed: float = 0.3) -> str | None:
        now = self.body.aim()
        yaw = math.degrees(hand_yaw(now)) + turn_degrees
        return self.move_hand(now.at + np.asarray(by, dtype=float), yaw, speed)

    def set_fingers(self, apart_cm: float) -> None:
        each, was = apart_cm / 200, self.env.fingers_apart / 2
        self.shut = each < was
        if self.shut:
            self.body.close(each if each > 0 else SHUT)
            self.env.count_grasp()  # here the hand may still lose it on the way up
        else:
            self.body.open(each)

    def point_at_pixel(self, camera: str, pixel: Pixel) -> str:
        at = self.body.seen_from_base(Pose(self._seen(camera, pixel), np.eye(3))).at
        return "ahead {:.3f}, left {:.3f}, up {:.3f}".format(*at)

    def wait(self, seconds: float) -> None:
        self.body.wait(seconds)

    # ---------------------------------------------------------------- parts of these

    def _view(self, camera: str) -> View:
        return self.views[camera]

    def _seen(self, camera: str, pixel: Pixel) -> np.ndarray:
        """The place in the house that a pixel shows."""
        view = self._view(camera)
        if not view.shows(pixel):
            raise NotPossible(f"{list(pixel)} is outside the picture, which is {view.size[0]} by {view.size[1]} pixels.")
        point = view.point(pixel)
        if point is None:
            raise NotPossible(f"There is nothing to be seen at {list(pixel)}.")
        return point

    def _not_with_the_cart(self) -> None:
        if self.env.holds_cart:
            raise NotPossible("The hand holds the cart. Push it, or let go of it first.")
        if self.env.at_bar is not None:
            raise NotPossible("The hand holds the bar of something on wheels. Push it, or let go of it first.")

    def _way_over(self, above: Pose) -> list[Pose]:
        """The hand's way to a place over its target: up, across and down."""
        now = self.body.aim()
        if np.linalg.norm(now.at[:2] - above.at[:2]) < CLOSE_BY and now.at[2] > above.at[2] - 0.02:
            return [above]
        high = max(SAFE, above.at[2])
        across = [Pose(np.array([*above.at[:2], high]), above.turn), above]
        up = Pose(np.array([*now.at[:2], high]), now.turn)
        if now.at[2] < SAFE - 0.05 or (now.at[2] < high - 0.05 and self.body.reaches(up, *across)):
            return [up, *across]
        return across

    def _open(self) -> None:
        self.body.open()
        self.shut = False

    def _go(self, ways: list[Pose], *speeds: float) -> bool:
        """Move the hand through all of these, unless something holds it up."""
        for pose, speed in zip(ways, speeds or [FREE] * len(ways)):
            if not self.body.reach(pose, speed):
                if self.body.felt:
                    return False
                self._leave()  # the arm has come out a little differently than planned
                raise NotPossible(TOO_FAR)
        return True

    def _raise(self, high: float = SAFE) -> bool:
        now = self.body.aim()
        return now.at[2] >= high - 0.01 or self.body.reach(Pose(np.array([*now.at[:2], high]), now.turn), LIFTS)

    def _leave(self) -> None:
        """Raise the hand, and what it holds, clear of the place where it is."""
        self._raise(max(SAFE, self.body.aim().at[2] + ABOVE))

    def tuck(self) -> None:
        """Bring the hand close to the body. An open one goes to where it hides nothing."""
        self.body.carry(aside=not self.shut)

    def _draw_in(self, others: list[Box], fine: Callable[[np.ndarray], bool]) -> None:
        """Bring the hand close to the body to drive. If it is out over furniture, the base backs
        off first, straight away from the hand. It also goes away, without turning, from what is so
        close that the hand would touch it when the robot turns."""
        body = self.body
        turn, hand = body.base[2], body.aim().at[:2]
        here = there = body.base[:2].copy()
        if np.linalg.norm(hand) > np.linalg.norm(CARRIED[:2]) + 0.05:
            there = self.ways.back_off(here, _towards(turn + math.atan2(hand[1], hand[0]) + math.pi), others, fine)
            if self.shut and np.linalg.norm(there - here) < BACKS_OFF[0] - 0.01:
                raise NotPossible(NO_ROOM_BEHIND)
        else:
            there = self._where_to_turn(here, turn, others, fine)
        self._raise()
        if there is not here:
            body.go(*there, turn, 0.4)
        self.tuck()

    def _where_to_turn(self, here: np.ndarray, turn: float, others: list[Box], fine: Callable[[np.ndarray], bool]) -> np.ndarray:
        """The closest place, straight away from here, where the hand touches nothing when the robot
        turns, among those that are `fine`. That may be here itself."""
        room = self.ways.free([here], others)[0]
        if room >= (EASY if self.shut else TURNS):
            return here
        there, most = here, room + 0.05
        for way in LEAVES:
            place = self.ways.back_off(here, _towards(turn + math.radians(way)), others, fine)
            room = self.ways.free([place], others)[0]
            if room > most and fine(place):
                there, most = place, room
                if room >= EASY:
                    break
        return there

    def _near(self, turn: float) -> float:
        """The same direction, counted on from how the base has turned so far."""
        now = self.body.base[2]
        return now + math.remainder(turn - now, math.tau)

    def _under_the_press(self) -> Box | None:
        """The platform whose press is about to come down, to drive around it."""
        game, house = self.env.game, self.env.house
        number = game.open_exit
        if number is None or game.worth[game.on_platform(number)].sum() < game.goal:
            return None
        return Box((PLATFORM, PLATFORM, 1.0), (*house.rooms[house.exits[number]].middle, 1.0))

    def _gets_off(self, platform: Box, others: list[Box]) -> bool:
        """Leave a platform by the shortest way, without turning first. Returns whether the robot is
        beside it then, or was so already."""
        here, middle = self.body.base[:2].copy(), np.array(platform.center[:2])
        if gaps([here], [platform])[0] >= RADIUS:
            return True
        room, spots = self.ways.free([here], others)[0], []
        for axis in (0, 1):
            for side in (1, -1):
                spot = here.copy()
                spot[axis] = middle[axis] + side * (PLATFORM + CLOSEST + 0.05)
                if self.ways.free(np.linspace(here, spot, 12), others).min() >= min(CLOSEST, room) - 0.01:
                    spots.append(spot)
        if not spots:
            return False
        self._raise()
        self.body.go(*min(spots, key=lambda spot: np.linalg.norm(spot - here)), self.body.base[2], DRIVES)
        return bool(gaps(self.env.robot[None, :2], [platform])[0] >= RADIUS)

    def _hand_fits(self, place: np.ndarray, turn: float) -> bool:
        """Whether the hand touches nothing that stands still when the robot has got there."""
        x, y, high = CARRIED + (0, 0, CARRY_LIFT - WITH_A_THING) if self.shut else EMPTY
        hand = place + x * _towards(turn) + y * _towards(turn + math.pi / 2)
        return gaps([hand], self.ways.taller(round(float(high), 2)))[0] > (AROUND_FULL if self.shut else AROUND)

    def _free_near(self, goal: np.ndarray, facing: Callable[[np.ndarray], float], others: list[Box]) -> tuple[np.ndarray | None, Reach]:
        """The place closest to a goal where the base and the hand have room and that the robot can
        get to, and all the ways from where it is now."""
        reach = self.ways.reach(self.env.robot, others)
        rings = [goal[None]]
        for far in np.arange(0.05, 1.21, 0.05):
            angles = np.arange(max(8, round(far * 60))) * math.tau / max(8, round(far * 60))
            rings.append(goal + far * np.column_stack([np.cos(angles), np.sin(angles)]))
        for ring in rings:
            room = self.ways.free(ring, others)
            same = [self.env.house.room_at(p) == self.env.house.room_at(goal) for p in ring]
            for i in np.argsort(-room):
                if room[i] < CLOSEST:
                    break
                if same[i] and math.isfinite(reach.cost(ring[i])) and self._hand_fits(ring[i], facing(ring[i])):
                    return ring[i], reach
        return None, reach
