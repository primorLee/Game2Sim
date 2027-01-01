"""A scripted player that knows where everything is. It shows that a level can be won with real
pushing, and with nothing but friction to hold things. Models get no such knowledge.

The plans in policies/plans.py are made of it. How it handles things is a Manner. Speed alone does no
harm, but whoever misjudges where things are by some centimetres and holds them loosely knocks
against them. What that costs is not scripted.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from haul.body import DRIVE_ACCELERATION, PRESS_M, Body, hand_down, hand_yaw, pointing_down
from haul.cart import BAR, BEHIND, LENGTH, RIM, WALL, WIDTH, basket_walls
from haul.env import Haul
from haul.house import BUTTON_DEEP, PLATFORM, SIDES, Cell
from haul.packing import block_of, find_slots
from haul.robot import ARM_FAR, CLOSEST, RADIUS, STEP_BACK, forearm_gap
from haul.shapes import Box, gaps
from haul.tours import best_order, quickest, share_out
from haul.turns import Pose, turn_z, yaw_of
from haul.ways import Ways, along

BETWEEN = 0.50  # from the robot to the middle between its back and the front of the cart it holds
OVER_BAR = 0.17  # the hand clears the cradle at this height above the bar
OVER_TOP = 0.03  # and a thing at this height above its top
MARGINS = 1.06, 1.03, 1.0  # brings so much more than an exit asks for, as long as there is enough
ROUNDS = 5  # so often it tries again what it could not bring
FRESH_STARTS = 8  # so often in a game it lets go of everything and begins anew
UPRIGHT = 0.97  # it cannot take what leans more than 14 degrees
STANDS = 0.8  # the cart has fallen over when it leans more than 37 degrees
DROPS_AT = 0.58  # metres ahead of the robot
CLEAR = 0.01  # metres that the forearm stays away from the cart while the hand is down in it
TOO_HIGH = 0.04  # a hand that is held up so far above the place where it wants to let go has not got there


@dataclass(frozen=True)
class Manner:
    """How a player handles things."""

    name: str
    drive: float  # m/s, alone or with a thing in the hand
    push: float  # m/s, with the cart
    spin: float  # rad/s
    arm: float  # m/s, through free space
    lower: float  # m/s, when it takes something or puts it down
    lift: float  # m/s
    feel: bool  # stop as soon as something is touched
    off: float = 0.0  # metres by which it misjudges a place, as a standard deviation to each side
    askew: float = 0.0  # radians, the same for directions
    high: float = 0.12  # metres that the hand goes over a thing, and raises it, before it moves on
    tries: int = 2
    press: float = PRESS_M  # how firmly it holds things: 2 N for every mm
    around: bool = True  # comes from above, and draws the arm in before it drives on. Whoever does
    # not reaches for things by the shortest way, and from above only after a miss


CAREFUL = Manner("careful", 0.7, 0.55, 1.2, 0.6, 0.10, 0.25, True)
HASTY = Manner("hasty", 0.8, 0.8, 1.4, 1.2, 0.60, 0.9, False)
# These misjudge places, hold things loosely, reach for them by the shortest way and turn around
# with the arm still out.
SLOPPY = Manner("sloppy", 0.8, 0.8, 1.4, 1.2, 0.60, 0.9, False, 0.012, 0.15, 0.05, 2, 0.0021, False)
CLUMSY = Manner("clumsy", 0.8, 0.8, 1.4, 1.2, 0.60, 0.9, False, 0.018, 0.25, 0.04, 2, 0.0014, False)
# Its numbers are the middle between those of the hasty and the sloppy one.
CARELESS = Manner("careless", 0.8, 0.8, 1.4, 1.2, 0.60, 0.9, False, 0.006, 0.075, 0.085, 2, 0.011, False)
MANNERS = {m.name: m for m in (CAREFUL, HASTY, CARELESS, SLOPPY, CLUMSY)}


class Stuck(Exception):
    """The player does not know how to go on."""


class Final(Stuck):
    """And there is no use in beginning anew."""


class NotEnough(Final):
    """What is left in the house is worth too little, or cannot be taken."""


class CartDown(Final):
    """The cart lies on its side. The player cannot set it up again."""


class Player:
    def __init__(self, env: Haul, manner: Manner = CAREFUL, tell=print, luck: int = 0):
        self.env, self.manner = env, manner
        self._luck = np.random.default_rng([env.house.seed, luck, 5])
        self.body: Body = env.body
        self.ways = Ways(env.house)
        self.has_cart = False
        self.gave_up: set[int] = set()
        self._tell = tell
        self._margin = MARGINS[0]
        self._shares: dict[int, list[int]] = {}  # what should go to each exit, if there are several
        self._ways_far: dict[tuple[Cell, Cell], int] = {}

    def say(self, text: str) -> None:
        if self.env.game.outcome:
            raise Stuck("the game is over")
        self.env.doing = text
        self._tell(f"[{self.env.game.time:6.1f} s] {text}")

    def name(self, row: int) -> str:
        return self.env.house.valuables[row].kind.name

    # ---------------------------------------------------------------- the whole game

    def play(self) -> None:
        self.begin()
        starts = 0
        while True:
            try:
                while (number := self.next_exit()) is not None:
                    self.take_cart()
                    self.collect(number)
                    self.deliver(number)
                return self.leave()
            except Final:
                raise
            except Stuck as trouble:
                starts += 1
                if starts > FRESH_STARTS or self.env.game.outcome:
                    raise
                self.say(f"begins anew: {trouble}")
                self.free_hand()

    def begin(self) -> None:
        self.body.carry()

    def free_hand(self) -> None:
        """Let go of whatever it is."""
        if self.has_cart:
            self.let_go()
        elif self.env.held is not None:
            self.drop()
        else:
            self.body.open()
            self.body.carry()

    def next_exit(self) -> int | None:
        """Which one to serve now, or None when all are done."""
        env, left = self.env, self._exits_left()
        if len(left) < 2:
            return left[0] if left else None
        if not all(self._shares.get(i) for i in left):
            self._share_out()
        shares = {i: [row for row in self._shares.get(i, []) if self._room(row) is not None] for i in left}
        rooms = {row: self._room(row) for things in shares.values() for row in things}
        return best_order(env.cell, shares, rooms, env.house.exits, (0, -1), self._far)[0]

    def collect(self, number: int) -> None:
        """Fill the cart until it holds what an exit wants."""
        env, rounds = self.env, 0
        while self._lacking() > 0:
            tour = self.plan(number)
            if not tour:
                if env.game.cart_worth >= env.game.goal or not self.gave_up or rounds == ROUNDS:
                    break
                rounds += 1  # try once more what did not work
                self.gave_up.clear()
                self.pause()
                continue
            cell, rows = tour[0]
            self.push_to(cell)
            self.let_go()
            for row in rows:
                self.check_cart()
                if not self._bring(row):
                    self.gave_up.add(row)
                    self.say(f"gives up on the {self.name(row)}")
                    self.drop()
            self.take_cart()
        if env.game.cart_worth < env.game.goal:
            raise NotEnough("not enough in the cart")

    def _bring(self, row: int) -> bool:
        try:
            return self.fetch(row) and self.stow(row)
        except Stuck as trouble:
            self.say(f"fails with the {self.name(row)}: {trouble}")
            return False

    def plan(self, number: int) -> list[tuple[Cell, list[int]]]:
        """Which rooms to visit for an exit, and what to take there."""
        env, worth = self.env, self._to_have()
        if len(self._exits_left()) > 1:
            mine = [row for row in self._shares.get(number, []) if row in worth]
            if sum(worth[row] for row in mine) < self._lacking():  # something went wrong
                self._share_out(number)
                mine = self._shares.get(number) or list(worth)
            worth = {row: worth[row] for row in mine}
        if self._lacking() <= 0:
            return []
        rooms = {row: self._room(row) for row in worth}
        return quickest(env.cell, env.house.exits[number], worth, rooms, self._lacking(), self._far)

    def _lacking(self) -> float:
        """How many dollars the cart should hold more."""
        return self.env.game.goal * self._margin - self.env.game.cart_worth

    def _share_out(self, number: int | None = None) -> None:
        """Things for each of the exits that are left, with something to spare if there is enough.
        What is in the cart already is for exit `number`."""
        game, worth = self.env.game, self._to_have()
        rooms = {row: self._room(row) for row in worth}
        for self._margin in MARGINS:
            wanted = {i: self._margin * game.goal - game.cart_worth * (i == number) for i in self._exits_left()}
            found = share_out(worth, rooms, wanted, self.env.house.exits, self._far)
            if found is not None:
                self._shares = found
                return
        self._shares = {}

    def _to_have(self) -> dict[int, float]:
        """What still stands around, and its worth."""
        game = self.env.game
        rows = np.flatnonzero(game.there & ~game.in_cart)
        return {int(row): float(game.worth[row]) for row in rows if row not in self.gave_up and self._room(row) is not None and self.env.thing(row).turn[2, 2] > UPRIGHT}

    def _room(self, row: int) -> Cell | None:
        return self.env.house.room_at(self.env.thing(row).at)

    def _far(self, a: Cell, b: Cell) -> int:
        if (a, b) not in self._ways_far:
            self._ways_far[a, b] = len(self.ways.rooms_between(a, b)) - 1
        return self._ways_far[a, b]

    def _exits_left(self) -> list[int]:
        return [i for i, stage in enumerate(self.env.game.stages) if stage != "done"]

    # ---------------------------------------------------------------- the cart

    def check_cart(self) -> None:
        if self.env.cart.turn[2, 2] < STANDS:
            raise CartDown("the cart has fallen over")

    def take_cart(self) -> None:
        if self.has_cart:
            return
        self.check_cart()
        self.say("takes the cart")
        for _ in range(3):
            gap = self._grasp_bar()
            self.has_cart = gap > 0.012
            if self.has_cart:
                return
            self.say("misses the cart's bar")
            body = self.body
            body.open()
            body.reach(Pose(body.aim().at + (0, 0, OVER_BAR), body.aim().turn), self.manner.arm)
            body.drive(ahead=-0.30, speed=0.4)
            body.carry()
        raise Stuck(f"missed the cart's bar, the fingers are {gap * 100:.1f} cm apart")

    def _grasp_bar(self) -> float:
        """Returns how far apart the fingers are then."""
        body, cart = self.body, self.env.cart
        turn = yaw_of(cart.turn)
        x, y, _ = cart.points_out((BAR[0] - BEHIND, 0, 0))
        x, y = np.array([x, y]) - np.array([math.cos(turn), math.sin(turn)]) * 0.34
        between = np.linspace((x, y), cart.points_out(BAR)[:2], 12)
        try:
            if self.ways.free(between).min() < 0.05:
                raise Stuck("something stands behind the cart")
            self.travel((x, y, turn), step=0.0)
        except Stuck:
            if not self._pull_cart_out():
                raise
            return self._grasp_bar()
        body.open()
        over = hand_down((BEHIND, 0, BAR[2] + OVER_BAR), -math.pi / 2)
        body.reach(over, self.manner.arm)
        for _ in range(2):
            cart = self.env.cart
            turn = yaw_of(cart.turn)
            x, y, _ = cart.points_out((BAR[0] - BEHIND, 0, 0))
            body.go(x, y, self._near(turn), 0.3)
        bar = body.seen_from_base(Pose(self.env.cart.points_out(BAR), np.eye(3)))
        body.reach(hand_down(bar.at, -math.pi / 2), 0.2)
        return body.close()

    def _pull_cart_out(self) -> bool:
        """The way to the back of the cart is blocked, by a wall for example. Take its bar from
        another side, or the rim of its basket, and bring it back to the middle of the room.
        Returns whether it has moved."""
        self.say("cannot get behind the cart")
        x, y, z, along = LENGTH / 2 + WALL / 2, WIDTH / 2 + WALL / 2, RIM - 0.015, math.pi / 2
        places = [(BAR, 0.0, 0.012), ((x, 0, z), 0.0, 0.006), ((0, y, z), along, 0.006), ((0, -y, z), along, 0.006), ((-x, 0, z), 0.0, 0.006)]
        return any(self._pull_cart_by(*place) for place in places)

    def _pull_cart_by(self, place, across: float, thick: float) -> bool:
        """The fingers close along the direction `across` around a part of the cart that is more
        than so thick."""
        env, body, cart = self.env, self.body, self.env.cart
        across += yaw_of(cart.turn)
        grip = cart.points_out(place)

        def hands(stand) -> list[Pose]:
            seen = Pose(np.array([stand[0], stand[1], 0.0]), turn_z(stand[2])).into(Pose(grip, np.eye(3))).at
            return [pointing_down(seen + (0, 0, up), across - stand[2]) for up in (OVER_BAR, 0.0)]

        stand = self._stand(grip, None, hands)
        if stand is None:
            return False
        self.travel(stand)
        body.open()
        over, at = hands(body.base)
        if not (body.reach(over, self.manner.arm) and body.reach(at, 0.2)):
            return False
        moved = False
        if body.close() > thick:
            self.say("pulls the cart back to the middle of the room")
            x, y, turn = body.base
            way = env.house.rooms[env.house.room_at(cart.at)].middle - cart.at[:2]
            for share in (1.0, 0.8, 0.6, 0.4):
                if self.ways.free(np.array([[x, y]]) + share * np.linspace(0, 1, 12)[:, None] * way).min() > CLOSEST:
                    body.go(x + share * way[0], y + share * way[1], turn, 0.3)
                    moved = float(np.linalg.norm(env.cart.at - cart.at)) > 0.10
                    break
        body.open()
        body.reach(Pose(body.aim().at + (0, 0, OVER_BAR), body.aim().turn), self.manner.arm)
        body.drive(ahead=-0.15, speed=0.3)
        body.carry()
        return moved

    def let_go(self) -> None:
        if not self.has_cart:
            return
        self.say("lets go of the cart")
        body = self.body
        body.open()
        self.has_cart = False
        body.reach(Pose(body.aim().at + (0, 0, OVER_BAR), body.aim().turn), self.manner.arm)
        body.drive(ahead=-0.30, speed=0.4)
        body.carry()

    def push_to(self, goal: Cell) -> None:
        """With the cart, through the middles of the rooms. It does not park on a platform whose press may come."""
        number = self.env.game.open_exit
        for cell in self.ways.rooms_between(self.env.cell, goal)[1:]:
            if number is not None and cell == self.env.house.exits[number]:
                break
            self.say(f"pushes the cart into the {self.env.house.rooms[cell].kind}")
            self._push(cell, 0.0)

    def _push(self, cell: Cell, further: float) -> None:
        rooms, body = self.env.house.rooms, self.body
        middle = rooms[cell].middle
        for _ in range(4):
            x, y, turn = body.base
            now = np.array([x + BETWEEN * math.cos(turn), y + BETWEEN * math.sin(turn)])
            way = middle - now
            look = np.array(SIDES[max(SIDES, key=lambda side: float(np.dot(SIDES[side], way)))])
            if abs(look[0] * way[1] - look[1] * way[0]) > 0.15 and self.env.cell in rooms:
                # The cart was knocked off its line, which leads through the middle of this room.
                self.say("brings the cart back to the middle of the room")
                x, y = rooms[self.env.cell].middle - (now - (x, y))
                body.go(x, y, turn, 0.3)
            wanted = self._near(math.atan2(look[1], look[0]))
            done = abs(wanted - body.base[2]) < 0.02
            done = done or body.wheel(BETWEEN, wanted - body.base[2], 0.75 * self.manner.spin)
            x, y = middle + look * (further - BETWEEN)
            if done and body.go(x, y, wanted, self.manner.push):
                return
            self.say("gets stuck with the cart")
            body.drive(ahead=-0.25, speed=0.3)
        raise Stuck("could not push the cart")

    def push_onto_platform(self, number: int, short: float = 0.0) -> None:
        """Up to its middle, or so many metres short of it. With 0.2 the press does not reach the robot behind the cart."""
        cell = self.env.house.exits[number]
        cells = self.ways.rooms_between(self.env.cell, cell)
        if len(cells) > 2:
            self.push_to(cells[-2])
        self.say("pushes the cart onto the platform")
        self._push(cell, BETWEEN + BAR[0] - BEHIND - short)

    def deliver(self, number: int) -> None:
        env = self.env
        self.push_onto_platform(number)
        self.let_go()
        self.say("goes to the button")
        self.press(number)
        self.say("waits for the press")
        for _ in range(120):
            if env.game.stages[number] == "done":
                break
            self.body.wait(0.1)
        else:
            raise Stuck("the press does not come")
        self.body.wait(0.5)

    def leave(self) -> None:
        self.say("goes back to the truck")
        self.press(len(self.env.house.buttons) - 1)
        self._must(self.env.game.outcome == "won", "finish the level")

    def press(self, number: int) -> None:
        """Push the button of an exit down, or the last one, which is in the truck."""
        self.push_down(self.env.house.buttons[number])

    def push_down(self, wanted) -> None:
        """Press a button or a switch with closed fingers."""
        body, button = self.body, np.array(wanted.at)
        stand = self.stand_to_press(wanted)
        if stand is None:
            raise Stuck("finds no place to press the button from")
        self.travel(stand)
        self.say("presses the button")
        body.close()
        for z, speed in ((0.10, self.manner.arm), (0.009 - BUTTON_DEEP, 0.15), (0.10, 0.4)):
            at = body.seen_from_base(Pose(button + (0, 0, z), np.eye(3))).at
            body.reach(pointing_down(at), speed)
        body.open()
        body.drive(ahead=-0.2, speed=0.4)
        body.carry()

    # ---------------------------------------------------------------- one thing

    def fetch(self, row: int) -> bool:
        """Take a valuable from where it stands."""
        env, body, manner = self.env, self.body, self.manner
        kind = env.house.valuables[row].kind
        self.say(f"goes to the {kind.name}, worth ${env.game.worth[row]:.0f}")
        for tried in range(manner.tries):
            from_above = manner.around or tried > 0
            if not env.game.there[row]:
                return False
            thing = env.thing(row)
            if thing.turn[2, 2] < UPRIGHT:
                self.say(f"finds the {kind.name} lying on its side")
                return False
            rise = thing.at[2] + kind.height + OVER_TOP - body.aim().at[2]
            if from_above and rise > 0:
                # A radio on a sideboard is higher than the hand, which would push it away on the last
                # metres. Whoever reaches for it by the shortest way finds that out once.
                body.reach(Pose(body.aim().at + (0, 0, rise), body.aim().turn), manner.arm)
            stand = self.stand_for(row)
            if stand is None:
                self.say(f"finds no place from where to reach the {kind.name}")
                return False
            self.travel(stand)
            body.head.look_at(body.seen_from_base(env.thing(row)).at)
            self.say(f"takes the {kind.name}")
            thing = env.thing(row)
            above, at = self._misjudged(_over_and_at(kind, thing, body.base, manner.high), 1.0)
            body.open()
            if from_above and not body.reach(above, manner.arm):
                body.carry()
                continue
            body.reach(at, manner.lower if from_above else manner.arm, feel=manner.feel)
            body.close(press=manner.press)
            if env.held == row:
                body.reach(Pose(body.aim().at + (0, 0, manner.high), body.aim().turn), manner.lift)
                if manner.around:
                    x, y, turn = body.base
                    back = -np.array([math.cos(turn), math.sin(turn)])
                    body.go(*self.ways.back_off((x, y), back, self._others()), turn, 0.4)
                    body.carry()
                if env.held == row:
                    return True
                self.say(f"drops the {kind.name}")
                return False
            body.open()
            body.reach(Pose(body.aim().at + (0, 0, 0.14), body.aim().turn), manner.lift)
            body.drive(ahead=-0.2, speed=0.4)
            body.carry()
        return False

    def stand_for(self, row: int):
        """Where to stand to take a valuable: x, y and turn, or None."""
        kind, thing = self.env.house.valuables[row].kind, self.env.thing(row)
        target = thing.points_out(kind.hold.at)
        return self._stand(target, None, lambda stand: _over_and_at(kind, thing, stand))

    def stow(self, row: int) -> bool:
        """Put what the hand holds into the cart."""
        env, body, manner = self.env, self.body, self.manner
        kind = env.house.valuables[row].kind
        self.say(f"brings the {kind.name} to the cart")
        hand, thing = env.world.sim.robot.grip(), env.thing(row)
        hold = thing.points_into(hand.at)
        thing_yaw = yaw_of(thing.turn) - hand_yaw(hand)
        blocks = []
        for other in np.flatnonzero(env.game.in_cart & env.game.there):
            inside = env.cart.into(env.thing(other))
            blocks.append(block_of(env.house.valuables[other].kind, inside.at, yaw_of(inside.turn)))
        lean = turn_z(-yaw_of(thing.turn)) @ thing.turn  # a plate always hangs askew
        slots = find_slots(kind, hold, thing_yaw, blocks, lean) or find_slots(kind, hold, thing_yaw, blocks)
        found = self._side(slots, hold[2], blocks)
        if found is None:
            self.say(f"finds no room in the cart for the {kind.name}")
            return False
        slot, stand = found
        self.travel(stand)
        if env.held != row:
            self.say(f"has lost the {kind.name} on the way")
            return False
        body.head.look_at(body.seen_from_base(env.cart).at + (0, 0, 0.3))
        self.say(f"puts the {kind.name} into the cart")
        if not manner.around:
            body.carry()

        shift = self._error(1.5)

        def over(up: float) -> Pose:
            """The hand above its place, seen from the base."""
            place = Pose(env.cart.points_out(slot.at + (0, 0, up)), np.eye(3))
            yaw = yaw_of(env.cart.turn) + slot.yaw - body.base[2]
            return hand_down(body.seen_from_base(place).at + shift, math.remainder(yaw, math.tau))

        rise = max(RIM + 0.07 + hold[2] - slot.at[2], 0.12)
        if not body.reach(over(rise), manner.arm):
            return False
        for left in (3, 2, 1, 0):
            body.reach(over(-0.012), 2 * manner.lower, feel=manner.feel)
            high = float(body.aim().at[2] - over(0.0).at[2])
            if not manner.feel or high < TOO_HIGH or not left:
                break
            # What swings in the fingers can come down on the rim of the cart. Once more.
            body.reach(over(high + 0.05), manner.lower)
        body.open()
        body.reach(over(rise + 0.02), manner.arm)
        body.carry()
        body.drive(ahead=-0.15, speed=0.4)
        return bool(env.game.in_cart[row])

    def _error(self, times: float) -> np.ndarray:
        """By how much it misjudges a place this time."""
        return np.array([*self._luck.normal(0, self.manner.off * times, 2), 0.0]) if self.manner.off else np.zeros(3)

    def _misjudged(self, poses: list[Pose], times: float) -> list[Pose]:
        """The same mistake in all of these."""
        if not self.manner.off:
            return poses
        shift, turn = self._error(times), turn_z(self._luck.normal(0, self.manner.askew))
        return [Pose(p.at + shift, turn @ p.turn) for p in poses]

    def pause(self) -> None:
        self.body.wait(1.0)

    def drop(self) -> None:
        """Put whatever is in the hand on the floor, where there is room for it."""
        if self.env.held is None:
            return
        body = self.body
        body.carry()
        body.go(*body.base[:2], self._free_floor(DROPS_AT), spin=self.manner.spin)
        high, turn = body.aim().at[2], body.aim().turn
        for z in (high, 0.02):
            body.reach(Pose(np.array([DROPS_AT, 0.0, z]), turn), self.manner.lower if z < high else self.manner.arm, feel=z < high)
        body.open()
        body.reach(Pose(body.aim().at + (0, 0, 0.14), turn), self.manner.lift)
        body.carry()

    def _free_floor(self, far: float) -> float:
        """The direction in which there is room on the floor so far away, with the least to turn."""
        x, y, now = self.body.base
        turns = now + np.array([0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8]) * math.tau / 16
        spots = np.array([x, y]) + far * np.column_stack([np.cos(turns), np.sin(turns)])
        return float(turns[int(np.argmax(np.minimum(self.ways.free(spots, self._others()), 0.30)))])

    # ---------------------------------------------------------------- where to stand

    def stand_for_button(self, number: int):
        return self.stand_to_press(self.env.house.buttons[number])

    def stand_to_press(self, button):
        """Where to stand to press a button or a switch, clear of the platforms: x, y and turn, or
        None."""
        house = self.env.house
        height = button.at[2]
        return self._stand(
            button.at,
            lambda far: [pointing_down((far, 0, height + z)) for z in (0.10, -0.01)],
            keep_off=[Box((PLATFORM, PLATFORM, 1.0), (*house.rooms[cell].middle, 1.0)) for cell in house.exits],
        )

    def _others(self, but: int | None = None) -> list[Box]:
        """What else stands around on the floor."""
        return [*([] if self.has_cart else [self.env.cart_box()]), *self.env.on_the_floor(but)]

    def _stand(self, target, hand_at, hand_from=None, keep_off=()):
        """The best place from which the hand reaches a target. The hand's poses are given for a
        distance from the target, or for a place to stand. `keep_off` is what the robot must not
        even come close to."""
        env = self.env
        places, others = [], self._others()
        reach = self.ways.reach(env.robot, others)
        for far in (*ARM_FAR, 0.72):
            for turn in np.arange(24) * math.tau / 24:
                look = np.array([math.cos(turn), math.sin(turn)])
                places.append((*(np.asarray(target[:2]) - far * look), turn, far))
        places = np.array(places)
        behind = places[:, :2] - STEP_BACK * np.column_stack([np.cos(places[:, 2]), np.sin(places[:, 2])])
        room = np.minimum(self.ways.free(places[:, :2], others), self.ways.free(behind, others))
        inside = np.array([env.house.room_at(p) == env.house.room_at(target) for p in places])
        inside &= room >= CLOSEST
        if keep_off:
            inside &= np.minimum(gaps(places[:, :2], keep_off), gaps(behind, keep_off)) > RADIUS + 0.10
        cost = np.array([reach.cost(p) if ok else math.inf for p, ok in zip(behind, inside)])
        cost += 4 * np.abs(places[:, 3] - 0.56) + 6 * np.clip(0.36 - room, 0, None)
        tried = 0
        for i in np.argsort(cost):
            if not math.isfinite(cost[i]):
                break
            x, y, turn, far = places[i]
            poses = hand_at(far) if hand_at else hand_from((x, y, turn))
            if self.body.reaches(*poses):
                return x, y, turn
            tried += 1
            if tried > 30:
                break
        return None

    def _side(self, slots, above: float, blocks):
        """A slot in the cart and a place to stand beside it. A forearm that comes to rest on a wall
        of the basket, or on what is in there already, stops the hand too high, and the thing falls.
        So this is the first slot where the forearm stays clear of all that, or the one with the most
        room if there is none."""
        env, cart = self.env, self.env.cart
        others = self._others()
        reach = self.ways.reach(env.robot, others)
        cart_turn = yaw_of(cart.turn)
        tried: list[np.ndarray] = []
        solid = [*basket_walls(), *(block.box for block in blocks)]
        best, most = None, -math.inf
        for slot in slots:
            if any(np.linalg.norm(slot.at[:2] - t) < 0.04 for t in tried):
                continue
            tried.append(slot.at[:2])
            sides = []
            for side in (1, -1):
                far = WIDTH / 2 + RADIUS + 0.085
                x, y, _ = cart.points_out((min(max(slot.at[0], -0.10), 0.22), side * far, 0))
                turn = cart_turn - side * math.pi / 2
                back = np.array([x, y]) - STEP_BACK * np.array([math.cos(turn), math.sin(turn)])
                if self.ways.free([(x, y), back], others).min() >= CLOSEST - 0.005:
                    sides.append((reach.cost(back), (x, y, turn)))
            for cost, (x, y, turn) in sorted(sides):
                if not math.isfinite(cost):
                    continue
                yaw = math.remainder(cart_turn + slot.yaw - turn, math.tau)
                if abs(yaw) > math.radians(100):
                    continue
                base = Pose(np.array([x, y, 0.0]), turn_z(turn))
                spots = [base.points_into(cart.points_out(slot.at + (0, 0, up))) for up in (max(RIM + 0.07 + above - slot.at[2], 0.12), 0.0)]
                arm = self.body.arm_after(*(hand_down(s, yaw) for s in spots))
                if arm is None:
                    continue
                room = forearm_gap(*arm, cart.into(base), solid)
                if room > most:
                    best, most = (slot, (x, y, turn)), room
                if room > CLEAR:
                    return best
            if len(tried) > 25:
                break
        return best

    # ---------------------------------------------------------------- driving

    def _near(self, turn: float) -> float:
        """The same direction, counted on from how the base has turned so far."""
        now = self.body.base[2]
        return now + math.remainder(turn - now, math.tau)

    def travel(self, stand, step: float = STEP_BACK) -> None:
        """Drive somewhere without the cart. The last step is straight ahead."""
        self.body.head.turn()
        x, y, turn = stand
        before = np.array([x - step * math.cos(turn), y - step * math.sin(turn)])
        manner = self.manner
        for _ in range(3):
            way = self.ways.route(self.env.robot[:2], before, self._others())
            if way is None and self._step_away():
                way = self.ways.route(self.env.robot[:2], before, self._others())
            if way is None:  # then over what lies on the floor
                way = self.ways.route(self.env.robot[:2], before, [] if self.has_cart else [self.env.cart_box()])
            if way is None:
                raise Stuck("finds no way")
            places = along(way, self.body.base[2], turn, manner.drive, manner.spin, DRIVE_ACCELERATION)
            if self.body.follow(places):
                break
            self.say("something is in the way")
            self.body.drive(ahead=-0.12, speed=0.3)
        else:
            raise Stuck("every way is blocked")
        if step and not self.body.go(x, y, self._near(turn), 0.35):
            self.say("stops short")

    def _step_away(self) -> bool:
        """The cart may have rolled so close to the robot that there is no way for it to drive off.
        Go straight to the closest place that has room. Returns whether it has moved."""
        x, y, turn = self.body.base
        others, here = self._others(), np.array([x, y])
        if self.ways.free([here], others)[0] >= RADIUS - 0.02:
            return False
        angles = np.arange(24) * math.tau / 24
        for far in np.arange(0.1, 1.01, 0.1):
            spots = here + far * np.column_stack([np.cos(angles), np.sin(angles)])
            room = self.ways.free(spots, others)
            for i in np.argsort(-room):
                walls = self.ways.free(np.linspace(here, spots[i], 8))
                if room[i] >= CLOSEST and walls.min() >= min(CLOSEST, walls[0]) - 0.01:
                    self.say("steps away from what is too close")
                    return self.body.go(*spots[i], turn, 0.3)
        return False

    @staticmethod
    def _must(done: bool, what: str) -> None:
        if not done:
            raise Stuck(f"could not {what}")


def _over_and_at(kind, thing: Pose, stand, high: float = 0.12) -> list[Pose]:
    """The hand above a thing and then around it, seen from a base that stands somewhere."""
    seen = Pose(np.array([stand[0], stand[1], 0.0]), turn_z(stand[2])).into(thing)
    across = math.pi / 2 if kind.hold.across is None else yaw_of(seen.turn) + kind.hold.across
    at = seen.points_out(kind.hold.at)
    return [pointing_down(at + (0, 0, up), across) for up in (high, 0.0)]
