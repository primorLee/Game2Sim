"""The script that plays in the school of magic.

It knows where whatever moves by itself will rest next, and for how long. It goes there, waits with its hand
above the place, and takes the thing as soon as there is time enough for that.
"""

from __future__ import annotations

import math

import numpy as np

from haul import player
from haul.body import hand_down, hand_yaw, pointing_down
from haul.cart import BAR, BEHIND, LENGTH, RIM, WIDTH
from haul.house import PLATFORM, Cell, House
from haul.packing import Block, block_of, find_slots
from haul.places.academy import DOCKS, NARROW
from haul.places.academy_alive import BALL, BESOM, BOOK, FLASK, Alive
from haul.robot import CLOSEST, RADIUS, STEP_BACK
from haul.shapes import gaps
from haul.turns import Pose, turn_z, yaw_of
from haul.ways import Reach, Ways

NORTH, WEST = 0, 1  # the docks
ORDER = WEST, NORTH  # from the north one it is close to go home on foot, over the bridge
BRINGS = {  # to each dock: from which room, what, and how many of them. Beside two besoms the cart has only
    # room for what lies flat
    WEST: (((0, 1), "star wand", 1), ((0, 1), BESOM, 1), ((-1, 0), BESOM, 1)),
    NORTH: (((1, 0), BOOK, 1), ((1, 1), FLASK, 1), ((1, 2), BALL, 2), ((0, 2), "cube of knowledge", 1)),
}

TRIES = 4  # to take a besom, in the whole game
MISSES, BITES = 3, 2  # so often anything else gets away from it or bites it. Then it leaves the thing alone
GOES_S, CLOSES_S = 9.0, 1.2  # seconds to get to something that moves and take it, and for the fingers alone
PATIENCE_S = 60.0  # seconds that it waits for something
PULLS = 4  # so often it pulls the cart out of a corner before it begins anew
OVER_A_BOOK = 0.16  # metres; its teeth do not reach the hand there

TAIL = 0.48  # metres from the middle of a besom to the end of its tail
CARRIED = 0.46, 0.0, 0.95  # where the hand holds a besom while the robot drives, seen from its base
STICK_OUT, STICK_HIGH = 0.72, 0.85  # so far out and so high it sweeps around when the robot turns
LANE = 0.12  # metres from the middle line of the cart to a besom in it
AWAY = WIDTH / 2 + RADIUS + 0.085  # from there to a robot that stands beside the cart
AXIS = 0.062  # metres, how high the axis of a besom is that lies on the floor
STRETCHES = (  # of a besom, along it, and how far it reaches to each side there
    (-0.48, -0.40, 0.058), (-0.40, -0.32, 0.0585), (-0.32, -0.24, 0.0585), (-0.24, -0.16, 0.045),
    *((-0.16 + 0.09 * k, -0.07 + 0.09 * k, 0.016) for k in range(7)),
)


def stretches(besom: Pose) -> list[Block]:
    """What a besom takes of the cart, seen from there. It is round, so it does not matter if it has rolled over."""
    found = []
    for start, end, wide in STRETCHES:
        line = besom.points_out(np.array([(start, 0, AXIS), (end, 0, AXIS)]))
        (x0, y0, _), (x1, y1, top) = line.min(axis=0), line.max(axis=0)
        found.append(Block(x0 - wide / 2, x1 + wide / 2, y0 - wide, y1 + wide, float(top + wide)))
    return found


class Around(Ways):
    """The cart goes around narrow rooms. A robot that carries something `long` stays away from tall things."""

    long = False

    def __init__(self, house: House, narrow):
        super().__init__(house)
        self._narrow = set(narrow)
        tall = gaps(self._points, self.taller(STICK_HIGH)).reshape(self._size)
        self._wide = np.minimum(self._free, tall - (STICK_OUT - CLOSEST))

    def route(self, start, goal, others=()):
        if self.long:
            free = np.minimum(self._wide, gaps(self._points, others).reshape(self._size)) if others else self._wide
            way = Reach(self._low, free, np.asarray(start[:2], dtype=float)).way(goal)
            if way is not None:
                return way
        return super().route(start, goal, others)

    def rooms_between(self, start: Cell, goal: Cell) -> list[Cell]:
        came, todo = {start: start}, [start]
        for cell in todo:
            if cell in self._narrow and cell != start:
                continue
            for other in self.house.rooms[cell].doors.values():
                if other not in came:
                    came[other] = cell
                    todo.append(other)
        cells = [goal]
        while cells[-1] != start:
            cells.append(came[cells[-1]])
        return cells[::-1]


class Round:
    """The game as the script sees it: a glass ball that has rolled is still upright, as all its sides are the same."""

    def __init__(self, env, balls: dict[int, np.ndarray]):
        """`balls` are their rows, and where the middle of each is."""
        self.__dict__.update(_env=env, _balls=balls)

    def __getattr__(self, name):
        return getattr(self._env, name)

    def __setattr__(self, name, value):
        setattr(self._env, name, value)

    def thing(self, row: int) -> Pose:
        pose = self._env.thing(row)
        if row not in self._balls:
            return pose
        return Pose(pose.points_out(self._balls[row]) - self._balls[row], np.eye(3))


class Player(player.Player):
    def __init__(self, env):
        super().__init__(env)
        self._alive = {row: peril for peril in env.perils if isinstance(peril, Alive) for row in peril.rows}
        self.ways = Around(env.house, NARROW)
        self.env = Round(env, {row: peril.inert[row].middle for row, peril in self._alive.items() if peril.kind == BALL})
        self._shares = {number: self._meant_for(number) for number in ORDER}
        self._missed = dict.fromkeys(range(len(env.house.valuables)), 0)
        self._pulls = 0
        self._short: set[int] = set()  # docks for which there is not enough

    # ---------------------------------------------------------------- what goes where

    def _meant_for(self, number: int) -> list[int]:
        """What it means to bring to a dock, in this order."""
        goods, rows = self.env.house.valuables, []
        for cell, name, count in BRINGS[number]:
            there = [row for row, v in enumerate(goods) if v.room == cell and v.kind.name == name]
            rows += sorted(there, key=lambda row: -goods[row].worth)[:count]
        return rows

    def next_exit(self):
        left = [number for number in ORDER if number in self._exits_left()]
        if left and self._short.issuperset(left):
            raise player.NotEnough("there is not enough for the docks")
        return next((number for number in left if number not in self._short), None)

    def collect(self, number):
        """A dock that it cannot fill it leaves alone, and goes on with the other one."""
        try:
            super().collect(number)
        except player.NotEnough:
            self._short.add(number)
            raise player.Stuck(f"there is not enough for the {DOCKS[number].lower()}") from None

    def plan(self, number):
        worth = self._to_have()
        tour: dict[Cell, list[int]] = {}
        for row in self._shares[number]:
            if row in worth:
                cell = self._room(row)
                if cell in NARROW and tour:  # it goes there from where the cart is then
                    cell = list(tour)[-1]
                tour.setdefault(cell, []).append(row)
        return list(tour.items())

    def _to_have(self):
        """What moves by itself may lean just now. It gets up again."""
        game, worth = self.env.game, super()._to_have()
        for row in self._alive:
            if game.there[row] and not game.in_cart[row] and row not in self.gave_up and self._room(row) is not None:
                worth[row] = float(game.worth[row])
        return {row: dollars for row, dollars in worth.items() if not self._leaves(row)}

    def _leaves(self, row: int) -> bool:
        """Whether it has had enough of a thing."""
        bitten = sum(e.what == "bites" and e.row == row for e in self.env.game.events)
        return self._missed[row] >= (TRIES if self.name(row) == BESOM else MISSES) or bitten >= BITES

    def push_to(self, goal):
        """The cart waits next door to a room that is too narrow for it."""
        cells = self.ways.rooms_between(self.env.cell, goal)
        super().push_to(cells[-2] if goal in NARROW and len(cells) > 1 else goal)

    def leave(self):
        """On foot the way over the bridge is as short as the one around it. It stays in the middle between
        the two pits."""
        if self.env.cell in ((1, 2), (1, 3)):
            room = self.env.house.rooms[NARROW[0]]
            left, right = room.pits[:2]
            at = room.middle + ((left.high[0] + right.low[0]) / 2, (left.low[1] + left.high[1]) / 2)
            self.say("goes back over the bridge")
            try:
                self.travel((*at, -math.pi / 2), step=0.0)
            except player.Stuck:
                if self.env.game.outcome:
                    raise
        super().leave()

    def travel(self, stand, step=STEP_BACK):
        held = self.env.held
        self.ways.long = held is not None and self.name(held) == BESOM
        super().travel(stand, step)

    # ---------------------------------------------------------------- what moves by itself

    def _bring(self, row):
        """What has got away is worth another try at once."""
        for _ in range(2):
            if super()._bring(row):
                return True
            self._missed[row] += 1
            if not self.env.game.there[row] or self.env.game.outcome or self._leaves(row):
                break
            self.drop()
        return False

    def fetch(self, row):
        return self._catch(row) if row in self._alive else super().fetch(row)

    def _goes_to(self, row: int) -> Pose:
        """Where it means to take something that moves by itself: where that will rest next for long enough."""
        return self._alive[row].soon(self.env, row, GOES_S)[1]

    def _closes_at(self, row: int, place: Pose) -> list[Pose] | None:
        """Wait with the hand above the place until the thing rests long enough. Returns where the hand has to
        be above it and around it, or None if that is not within reach from here."""
        env, body, alive, told = self.env, self.body, self._alive[row], False
        for _ in range(round(PATIENCE_S / 0.1)):
            if not env.game.there[row]:
                return None
            hands = self._hands(row, env.thing(row))
            above, at = (hand.at for hand in hands)
            ways = np.linalg.norm(above - body.aim().at) / self.manner.arm + np.linalg.norm(at - above) / self._lowers(row)
            if alive.rest(row) > 1.875 * ways + CLOSES_S:
                return hands if body.reaches(*hands) else None
            if not told:
                told = True
                self.say(f"waits for the {self.name(row)}")
                body.open()
                body.reach(self._hands(row, place)[0], self.manner.arm)
            body.head.look_at(body.seen_from_base(env.thing(row)).at)
            body.wait(0.1)
        return None

    def _catch(self, row: int) -> bool:
        """Take something that moves by itself. `_goes_to` says where, and `_closes_at` when."""
        env, body, manner = self.env, self.body, self.manner
        kind, waited = env.house.valuables[row].kind, 0.0
        self.say(f"goes to the {kind.name}, worth ${env.game.worth[row]:.0f}")
        while not self._leaves(row):
            if not env.game.there[row]:
                return False
            place = self._goes_to(row)
            rise = place.at[2] + kind.height + player.OVER_TOP - body.aim().at[2]
            if rise > 0:
                body.reach(Pose(body.aim().at + (0, 0, rise), body.aim().turn), manner.arm)
            if kind.name == BESOM:
                stand = self._beside(row, place)
            else:
                stand = self._stand(place.points_out(kind.hold.at), None, lambda stand: self._hands(row, place, stand))
            if stand is None:  # something is in the way, or it will be somewhere else soon
                if not waited:
                    self.say(f"waits until the {kind.name} is within reach")
                if waited > PATIENCE_S:
                    return False
                body.wait(2.0)
                waited += 2.0
                continue
            self._missed[row] += 1  # unless it gets hold of it
            self.travel(stand)
            hands = self._closes_at(row, place)
            if hands is None:
                body.carry()
                continue
            self.say(f"takes the {kind.name}")
            above, at = hands
            body.open()
            if not body.reach(above, manner.arm):
                body.carry()
                continue
            body.reach(at, self._lowers(row), feel=manner.feel)
            body.close(press=manner.press)
            if env.held == row:
                body.reach(Pose(body.aim().at + (0, 0, 0.12 if kind.name == BESOM else manner.high), body.aim().turn), manner.lift)
                x, y, turn = body.base
                back = -np.array([math.cos(turn), math.sin(turn)])
                body.go(*self.ways.back_off((x, y), back, self._others()), turn, 0.4)
                if kind.name == BESOM:
                    body.reach(hand_down(CARRIED, hand_yaw(body.aim())), manner.arm)
                else:
                    body.carry()
                if env.held == row:
                    self._missed[row] -= 1
                    return True
                self.say(f"loses the {kind.name}")
            body.open()
            body.reach(Pose(body.aim().at + (0, 0, 0.14), body.aim().turn), manner.lift)
            body.drive(ahead=-0.2, speed=0.4)
            body.carry()
        return False

    def _hands(self, row: int, place: Pose, stand=None) -> list[Pose]:
        """The hand above a thing that is at a place, and then around it, seen from where the robot stands."""
        kind = self.env.house.valuables[row].kind
        stand = self.body.base if stand is None else stand
        if kind.name != BESOM:
            return player._over_and_at(kind, place, stand, OVER_A_BOOK if kind.name == BOOK else self.manner.high)
        seen = Pose(np.array([stand[0], stand[1], 0.0]), turn_z(stand[2])).into(place)
        yaw = math.remainder(yaw_of(seen.turn) - math.pi / 2, math.pi) + math.pi / 2  # the wrist turns easily that way
        return [hand_down(seen.points_out(kind.hold.at) + (0, 0, up), yaw) for up in (0.12, 0.0)]

    def _lowers(self, row: int) -> float:
        """How fast it lowers its hand, in m/s. A book does not rest for long."""
        return self.manner.lower * (1.5 if self.name(row) == BOOK else 1.0)

    # ---------------------------------------------------------------- without the cart

    def carry_to(self, row: int, number: int) -> bool:
        """Bring a thing to a platform in the hand, and put it down with all of it inside the edge. Returns whether
        the dock counts it."""
        env, body, manner, kind = self.env, self.body, self.manner, self.env.house.valuables[row].kind
        if not self.fetch(row):
            return False
        self.say(f"carries the {kind.name} to the {DOCKS[number].lower()}")
        middle, far = env.house.rooms[env.house.exits[number]].middle, PLATFORM - kind.reach - 0.06
        aside = np.linspace(-far, far, 9)
        spots = middle + np.array([p for s in (far, -far) for t in aside for p in ((t, s), (s, t))])
        free = gaps(spots, self._others(row)) > kind.reach + 0.05
        high = float(env.thing(row).points_into(env.world.sim.robot.grip().at)[2])
        for x, y in sorted(spots[free].tolist(), key=lambda p: math.dist(p, env.robot[:2])):
            stand = self._stand((x, y, high), lambda far: [hand_down((far, 0, high + up), 0.0) for up in (0.20, 0.0)])
            if stand is not None:
                break
        else:
            self.say("finds no room on the platform")
            return False
        self.travel(stand)
        if env.held != row:
            self.say(f"has lost the {kind.name} on the way")
            return False
        self.say(f"puts the {kind.name} onto the platform")
        turn = body.aim().turn
        # The fingers do not hold a thing exactly in its middle, and that is what the dock looks at
        off = env.thing(row).points_out((0, 0, kind.height / 2))[:2] - env.world.sim.robot.grip().at[:2]
        at = body.seen_from_base(Pose(np.array([x - off[0], y - off[1], high]), np.eye(3))).at
        body.reach(Pose(at + (0, 0, 0.20), turn), manner.arm)
        body.reach(Pose(at - (0, 0, 0.01), turn), manner.lower, feel=manner.feel)
        body.open()
        body.reach(Pose(body.aim().at + (0, 0, 0.20), turn), manner.lift)
        body.drive(ahead=-0.20, speed=0.4)
        body.carry()
        return bool(env.game.on_platform(number)[row])

    # ---------------------------------------------------------------- the cart

    def take_cart(self):
        self._pulls = 0
        super().take_cart()

    def _pull_cart_out(self):
        self._pulls += 1
        return self._pulls <= PULLS and super()._pull_cart_out()

    def _pull_cart_by(self, place, across, thick):
        """The middle of a hall with pits is not always where there is room behind the cart. So it goes to the
        closest place that has it."""
        env, body, cart = self.env, self.body, self.env.cart
        across += yaw_of(cart.turn)
        grip = cart.points_out(place)

        def hands(stand) -> list[Pose]:
            seen = Pose(np.array([stand[0], stand[1], 0.0]), turn_z(stand[2])).into(Pose(grip, np.eye(3))).at
            return [pointing_down(seen + (0, 0, up), across - stand[2]) for up in (player.OVER_BAR, 0.0)]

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
            self.say("pulls the cart to where there is more room")
            x, y, turn = body.base
            middle = env.house.rooms[env.house.room_at(cart.at)].middle - cart.at[:2]
            for way in [*(self._more_room() - cart.at[:2]), *(share * middle for share in (1.0, 0.8, 0.6, 0.4))]:
                if self.ways.free(np.array([x, y]) + np.linspace(0, 1, 12)[:, None] * way).min() > CLOSEST - 0.01:
                    body.go(x + way[0], y + way[1], turn, 0.3)
                    moved = float(np.linalg.norm(env.cart.at - cart.at)) > 0.10
                    break
        body.open()
        body.reach(Pose(body.aim().at + (0, 0, player.OVER_BAR), body.aim().turn), self.manner.arm)
        body.drive(ahead=-0.15, speed=0.3)
        body.carry()
        return moved

    def _more_room(self) -> np.ndarray:
        """Places for the cart, turned as it is now, where the robot has room behind it. The closest ones first."""
        cart, room_at, found = self.env.cart, self.env.house.room_at, []
        here, turn = cart.at[:2], yaw_of(cart.turn)
        behind = np.linspace(BAR[0] - BEHIND - 0.34, BAR[0], 10)[:, None] * np.array([math.cos(turn), math.sin(turn)])
        ways = np.arange(16) * math.tau / 16
        for far in np.arange(0.2, 2.01, 0.1):
            for spot in here + far * np.column_stack([np.cos(ways), np.sin(ways)]):
                walls, room = self.ways.free(np.linspace(here, spot, 8)), self.ways.free(spot + behind)
                if room_at(spot) != room_at(here) or walls.min() < min(walls[0], 0.36) - 0.01 or walls[-1] < 0.36:
                    continue
                if room[0] > CLOSEST + 0.03 and room.min() > 0.10:
                    found.append(spot)
        return np.array(found).reshape(-1, 2)

    def _side(self, slots, above, blocks):
        """A besom in the cart, which may lie askew, does not take all that is between its ends."""
        env, row = self.env, self.env.held
        if row is not None and self._taken(row):
            hand, thing, kind = env.world.sim.robot.grip(), env.thing(row), env.house.valuables[row].kind
            hold, twist, blocks = thing.points_into(hand.at), yaw_of(thing.turn) - hand_yaw(hand), self._in_cart()
            slots = find_slots(kind, hold, twist, blocks, turn_z(-yaw_of(thing.turn)) @ thing.turn) or find_slots(kind, hold, twist, blocks)
        return super()._side(slots, above, blocks)

    def _in_cart(self) -> list[Block]:
        """What is in the cart, and the besoms among it stretch by stretch."""
        env, found = self.env, []
        for row in np.flatnonzero(env.game.in_cart & env.game.there):
            inside = env.cart.into(env.thing(row))
            if self.name(row) != BESOM:
                found.append(block_of(env.house.valuables[row].kind, inside.at, yaw_of(inside.turn)))
                continue
            found += stretches(inside)
        return found

    # ---------------------------------------------------------------- besoms, which are longer than the cart

    def _by_cart(self, side: int):
        """Where to stand to lay a besom into the cart, 1 for its left side and -1 for the right one. None if
        there is no room."""
        cart = self.env.cart
        x, y, _ = cart.points_out((TAIL - 0.085 - LENGTH / 2 + 0.028, side * AWAY, 0))
        turn = yaw_of(cart.turn) - side * math.pi / 2
        back = np.array([x, y]) - STEP_BACK * np.array([math.cos(turn), math.sin(turn)])
        room = self.ways.free([(x, y), back], self._others()).min()
        return (x, y, turn) if room >= CLOSEST - 0.005 else None

    def _taken(self, but: int) -> list[float]:
        """How far to the left of the middle line other besoms lie in the cart."""
        env = self.env
        rows = [row for row in self._alive if row != but and self.name(row) == BESOM and env.game.there[row] and env.game.in_cart[row]]
        return [float(env.cart.points_into(env.thing(row).at)[1]) for row in rows]

    def _beside(self, row: int, place: Pose):
        """Where to stand to take a besom: beside its stick, and so that its head will point to the front of
        the cart. x, y and turn, or None."""
        env, hold = self.env, place.points_out(self.env.house.valuables[row].kind.hold.at)
        others, taken, found = self._others(), self._taken(row), []
        reach = self.ways.reach(env.robot, others)
        for side in (1, -1):
            if self._by_cart(side) is None:
                continue
            for lean in np.radians((0, 12, -12, 24, -24)):
                turn = yaw_of(place.turn) - side * math.pi / 2 + lean
                look = np.array([math.cos(turn), math.sin(turn)])
                for far in (0.54, 0.48, 0.60, 0.66):
                    at = hold[:2] - far * look
                    if self.ways.free([at, at - STEP_BACK * look], others).min() < CLOSEST:
                        continue
                    cost = reach.cost(at - STEP_BACK * look) + 3 * abs(lean) + 4 * abs(far - 0.54) + 2 * any(y * side > 0 for y in taken)
                    if math.isfinite(cost):
                        found.append((cost, (*at, turn)))
        for _, stand in sorted(found):
            if self.body.reaches(*self._hands(row, place, stand)):
                return stand
        return None

    def stow(self, row):
        """The tail of a besom goes down into the basket, and its stick comes to lie on the rim at the front."""
        if self.name(row) != BESOM:
            return super().stow(row)
        env, body, manner = self.env, self.body, self.manner
        self.say(f"brings the {BESOM} to the cart")
        side = 1 if math.remainder(yaw_of(env.thing(row).turn) - body.base[2], math.tau) > 0 else -1
        stand = self._by_cart(side)
        if stand is None:
            self.say("finds no room beside the cart")
            return False
        self.travel(stand)
        if env.held != row:
            self.say(f"has lost the {BESOM} on the way")
            return False
        self.say(f"puts the {BESOM} into the cart")
        body.head.look_at(body.seen_from_base(env.cart).at + (0, 0, 0.3))
        hand, thing = env.world.sim.robot.grip(), env.thing(row)
        along = thing.points_into(hand.at)[0] + TAIL - LENGTH / 2 + 0.028  # its tail ends just inside the basket
        across = -side * LANE if any(y * side > 0 for y in self._taken(row)) else side * LANE
        twist = yaw_of(thing.turn) - hand_yaw(hand)

        def over(up: float) -> Pose:
            at = body.seen_from_base(Pose(env.cart.points_out((along, across, RIM + up)), np.eye(3))).at
            return hand_down(at, math.remainder(yaw_of(env.cart.turn) - twist - body.base[2], math.tau))

        if not body.reach(over(0.30), manner.arm):
            return False
        body.reach(over(0.035), 2 * manner.lower)
        body.open()
        body.reach(over(0.22), manner.arm)
        body.carry()
        body.drive(ahead=-0.15, speed=0.4)
        return bool(env.game.in_cart[row])

    def drop(self):
        """A besom does not have to be put down."""
        held, body = self.env.held, self.body
        if held is None or self.name(held) != BESOM:
            return super().drop()
        self.say(f"lets go of the {BESOM}")
        body.open()
        body.drive(ahead=-0.2, speed=0.4)
        body.carry()
