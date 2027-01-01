"""The script that wins in the mine. What is new there: ore goes into the wagon by hand, lump by lump, until
it holds what a dock asks for. A button sends the wagon over the chasm, and the robot follows through the
tunnel, from one safe place to the next. The other dock is served with the cart.

It reckons when the horse will be where, as a person does who has watched it for a while. It leaves some
seconds to spare, and lets the horse charge at nobody before it goes.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import replace
from typing import NamedTuple

import numpy as np

from haul.body import DRIVE_ACCELERATION, hand_down, hand_yaw
from haul.places import mine
from haul.player import CLEAR, FRESH_STARTS, MARGINS, Final, NotEnough, Stuck
from haul.player import Player as Common
from haul.robot import CLOSEST, RADIUS, STEP_BACK, forearm_gap
from haul.shapes import Box
from haul.turns import Pose, turn_z
from haul.ways import Place, along

CARTS, WAGONS = 0, 1  # the docks
WITH_CART = (0, -1), (0, 0), (1, 0), (0, 1), (-1, 0)  # rooms where the cart gets to
FOR_WAGON = {(1, 1): 0, (2, 1): 0, (3, 1): 0, (4, 1): 0, (1, 0): 1, (0, 0): 2, (0, 1): 2}  # where ore comes from, first the lowest
GRIPS, FIRMLY = 2.0, 2.2  # friction of the fingers, and so many times what it takes to hold a heavy thing
HEAVY = 2.0  # kg. Nobody swings such things around
SLOTS = [(u, v) for u in (-0.075, 0.075, -0.225, 0.225) for v in (0.095, -0.095)]  # in the wagon, seen from its middle
BESIDE = 0.62  # metres from the middle of the rails to the robot that loads the wagon
ASTRIDE = Box((9.2, 0.32, 0.5), (15.9, 6.0, 0.5))  # where the wagon drives
MIDDLE = mine.BRONCO_AT[1]  # the y of the tunnel's
IN_ITS_WAY = mine.STEERS + mine.BRONCO_WIDE + RADIUS + 0.04  # metres from the middle; farther out the horse hits nobody
SEEN = 1.0  # and farther out than this it does not see anybody from its end
BLOCKS = mine.BRONCO_LONG + RADIUS  # metres along the tunnel between its middle and that of a robot that it touches
CRASHES = 20.05  # the x of its middle when it runs into the wall
SPARE = 0.45  # metres that stay between it and the robot at least
LATER = 0.0, -1.5, 1.5  # seconds by which the horse may be later than the robot thinks. All has to go well with any of these
REACTS_S, WATCHES_S = 0.3, 0.5  # so long it takes until the robot turns back before a horse that comes, and so long it waits until it shows itself


class Danger(Exception):
    """The horse comes, and will be there first."""


class Spot(NamedTuple):
    """Where one is safe in the tunnel."""

    name: str
    at: tuple[float, float]
    peek: float  # the y from where the horse sees who stands there


SPOTS = (
    Spot("the doorway in the west", (6.00, 10.62), 11.26),
    Spot("the first niche", (9.40, 13.04), 12.80),
    Spot("the second niche", (12.00, 10.96), 11.20),
    Spot("the last niche", (14.60, 13.04), 12.80),
    Spot("the doorway in the east", (18.00, 10.62), 11.26),
)


def _tub() -> list[Box]:
    """The sides of the wagon, which lean outwards, in three steps, for a forearm that reaches over them."""
    sides, high = [], (mine.RIM_HIGH - mine.FOOT_HIGH) / 6
    for k in (1, 3, 5):
        x, y = (np.array(mine.FOOT) + k / 6 * np.subtract(mine.RIM, mine.FOOT)).tolist()
        z = mine.FOOT_HIGH + k * high
        sides += [Box((x, 0.02, high), (0, s * y, z)) for s in (1, -1)] + [Box((0.02, y, high), (s * x, 0, z)) for s in (1, -1)]
    return sides


class Player(Common):
    def __init__(self, env):
        super().__init__(env)
        perils = {peril.name: peril for peril in env.perils}
        self.wagon, self.horse = perils["wagon"], perils["bronco"]
        self._by_hand = False  # whether it loads the wagon and not the cart
        self._pushes = False  # whether it takes no notice of what lies on the floor
        self._ahead = 0.0  # the direction in which it goes through the tunnel

    # ---------------------------------------------------------------- the whole game

    def play(self) -> None:
        self.begin()
        starts, short = 0, None
        while True:
            try:
                if self.env.game.stages[WAGONS] != "done" and short is None:
                    try:
                        self.serve_by_wagon()
                    except NotEnough as trouble:
                        short = trouble  # then at least the other dock
                        self.say(f"{trouble}, and goes on to the other dock")
                self.cross(east=False)
                while (number := self.next_exit()) is not None:
                    self.take_cart()
                    self.collect(number)
                    self.deliver(number)
                if short is not None:
                    raise short
                return self.leave()
            except Final:
                raise
            except Stuck as trouble:
                starts += 1
                if starts > FRESH_STARTS or self.env.game.outcome:
                    raise
                self.say(f"begins anew: {trouble}")
                self.free_hand()

    def serve_by_wagon(self) -> None:
        game, wagon = self.env.game, self.wagon
        if max(wagon.x, wagon.goal) < 20:  # it is still where the ore is
            self.cross(east=False)
            self.load_wagon()
            self.send_wagon()
        self.cross(east=True)
        self._hope(lambda: wagon.state == "stands" and wagon.x > 20, "waits for the wagon", 90)
        if self.in_wagon() < game.goal:
            self.load_wagon()  # with what there is on this side
        if self.in_wagon() < game.goal:
            raise NotEnough("not enough in the wagon")
        self.say("goes to the button")
        self.press(WAGONS)
        self._hope(lambda: game.stages[WAGONS] == "done", "waits for the press", 15)
        self.body.wait(0.5)

    def _hope(self, done, what: str, seconds: float) -> None:
        self.say(what)
        for _ in range(round(10 * seconds)):
            if done():
                return
            self._say_once(what)  # which ends all when the game is over
            self.body.wait(0.1)
        raise Stuck(f"{what} for nothing")

    def _say_once(self, text: str) -> None:
        if self.env.doing != text or self.env.game.outcome:
            self.say(text)

    def next_exit(self) -> int | None:
        return next(iter(self._exits_left()), None)

    def _exits_left(self) -> list[int]:
        """Those for the cart."""
        return [i for i in super()._exits_left() if i == CARTS]

    def _to_have(self) -> dict[int, float]:
        """What can be brought to where it is wanted now."""
        found = super()._to_have()
        if not self._by_hand:
            return {row: worth for row, worth in found.items() if self._room(row) in WITH_CART}
        east, inside = self.wagon.x > 12, set(self.wagon.holds(self.env).tolist())
        return {row: worth for row, worth in found.items() if row not in inside and self._room(row) in FOR_WAGON and (self.env.poses[row][0] > 12) == east}

    # ---------------------------------------------------------------- the wagon

    def in_wagon(self) -> float:
        """How many dollars it holds."""
        return float(self.env.game.worth[self.wagon.holds(self.env)].sum())

    def load_wagon(self) -> None:
        """By hand, one after the other, until there is enough for a dock."""
        wanted = self.env.game.goal * MARGINS[0]
        self._by_hand, tried = True, Counter()
        self.gave_up.clear()
        try:
            while self.in_wagon() < wanted:
                rows = self._to_have()
                if not rows:
                    break
                row = min(rows, key=lambda row: (FOR_WAGON[self._room(row)], tried[row] > 1, math.dist(self.env.robot[:2], self.env.poses[row][:2])))
                if not self._bring(row):
                    # What it has dropped beside the wagon is in its way there, so it takes that first.
                    tried[row] += 1
                    if tried[row] == 3:
                        self.gave_up.add(row)
                        self.say(f"gives up on the {self.name(row)}")
                    self.drop()
        finally:
            self._by_hand = False
            self.gave_up.clear()

    def fetch(self, row: int) -> bool:
        """Ore is so heavy that nobody holds it loosely or swings it around."""
        usual, mass = self.manner, self.env.house.valuables[row].kind.mass
        self.manner = replace(usual, press=max(usual.press, FIRMLY * mass * 9.81 / (2 * GRIPS) / 2000))
        if mass > HEAVY:
            self.manner = replace(self.manner, arm=min(usual.arm, 0.7), lower=min(usual.lower, 0.2), lift=min(usual.lift, 0.3))
        try:
            return super().fetch(row)
        finally:
            self.manner = usual

    def stow(self, row: int) -> bool:
        return self.load(row) if self._by_hand else super().stow(row)

    def load(self, row: int) -> bool:
        """Put what the hand holds into the wagon."""
        env, body, manner = self.env, self.body, self.manner
        name = self.name(row)
        self.say(f"brings the {name} to the wagon")
        found = self._place_in_wagon(row)
        if found is None:
            self.say(f"finds no room in the wagon for the {name}")
            return False
        at, stand = found
        self.travel(stand)
        if env.held != row:
            self.say(f"has lost the {name} on the way")
            return False
        body.head.look_at(body.seen_from_base(env.thing(self.wagon.row)).at + (0, 0, 0.5))
        self.say(f"puts the {name} into the wagon")

        def over(up: float) -> Pose:
            """The hand above its place, seen from the base."""
            place = Pose(np.array([self.wagon.x, mine.WAGON_AT[1], 0.0]) + at + (0, 0, up), np.eye(3))
            return hand_down(body.seen_from_base(place).at, 0.0)

        rise, speed = mine.RIM_HIGH + 0.06 - mine.FOOT_HIGH - mine.SHEET, min(manner.arm, 0.7)
        if not body.reach(over(rise), speed):
            return False
        body.reach(over(-0.012), min(2 * manner.lower, 0.4), feel=manner.feel)
        body.open()
        body.reach(over(rise + 0.02), speed)
        body.carry()
        body.drive(ahead=-0.15, speed=0.4)
        return row in self.wagon.holds(env)

    def _place_in_wagon(self, row: int):
        """Where the hand has to be to let go, seen from the middle of the wagon on the floor, and where
        to stand for that. Things stand side by side as long as there is room."""
        return self._or_pushing(lambda: self._find_place(row))

    def _find_place(self, row: int):
        env, wagon = self.env, Pose(np.array([self.wagon.x, mine.WAGON_AT[1], 0.0]), np.eye(3))
        hand, floor = env.world.sim.robot.grip(), mine.FOOT_HIGH + mine.SHEET
        hangs = (env.thing(row).points_out(self._corners(row)) - hand.at) @ turn_z(hand_yaw(hand))  # seen from the hand
        inside = [env.thing(other).points_out(self._corners(other)) - wagon.at for other in self.wagon.holds(env)]
        blocks = [(p.min(axis=0), p.max(axis=0)) for p in inside]
        solid = [*_tub(), *(Box(tuple((high - low) / 2), tuple((high + low) / 2)) for low, high in blocks)]
        others = self._others()
        reach = self.ways.reach(env.robot, others)
        tried = []
        for s in (1, -1):
            turn = -s * math.pi / 2  # it looks at the wagon from the north, or from the south
            seen = hangs @ turn_z(turn).T
            low, high = seen.min(axis=0), seen.max(axis=0)
            for order, (u, v) in enumerate(SLOTS):
                shift = np.array([u, v]) - (low + high)[:2] / 2  # of the hand
                one, two = low[:2] + shift - 0.008, high[:2] + shift + 0.008
                base = max((top[2] for bottom, top in blocks if (one < top[:2]).all() and (two > bottom[:2]).all()), default=floor)
                x, y = wagon.at[0] + max(-0.30, min(0.30, shift[0])), wagon.at[1] + s * BESIDE
                back = np.array([x, y + s * STEP_BACK])
                if self.ways.free([(x, y), back], others).min() < CLOSEST - 0.005:
                    continue
                cost = 10 * (base - floor) + 0.3 * order + reach.cost(back)
                if math.isfinite(cost):
                    tried.append((cost, (*shift, base - low[2]), (x, y, turn)))
        best, most = None, -math.inf
        for _, at, stand in sorted(tried):
            base = Pose(np.array([*stand[:2], 0.0]), turn_z(stand[2]))
            spots = [base.points_into(wagon.at + at + (0, 0, up)) for up in (mine.RIM_HIGH + 0.06 - floor, 0.0)]
            arm = self.body.arm_after(*(hand_down(spot, 0.0) for spot in spots))
            if arm is None:
                continue
            room = forearm_gap(*arm, wagon.into(base), solid)
            if room > most:
                best, most = (np.array(at), stand), room
            if room > CLEAR:
                break
        return best

    def _corners(self, row: int) -> np.ndarray:
        return np.concatenate([part.mesh[0] for part in self.env.house.valuables[row].kind.model])

    def send_wagon(self) -> None:
        wagon = self.wagon
        self.say("sends the wagon over the chasm")
        for _ in range(3):
            self.push_down(self.env.house.switches[0])
            if wagon.state != "stands" or wagon.x > 20:
                break
        else:
            raise Stuck("the wagon does not start")
        body, game, (x, y, _) = self.body, self.env.game, self.body.base
        begun = game.time
        body.go(x, y, self._near(math.atan2(6.0 - y, 11.0 - x)), spin=self.manner.spin)
        while wagon.x < 13.7 and wagon.state != "stands" and game.time - begun < 60:
            self._say_once("watches the wagon leave")
            body.head.look_at(body.seen_from_base(Pose(np.array([wagon.x, 6.0, 0.6]), np.eye(3))).at)
            body.wait(0.1)

    # ---------------------------------------------------------------- what lies in the way

    def _or_pushing(self, find):
        """What it finds, if need be without a look at what lies on the floor. The robot pushes that aside."""
        found = find()
        if found is not None or self._pushes:
            return found
        self._pushes = True
        try:
            return find()
        finally:
            self._pushes = False

    def _others(self, but: int | None = None) -> list[Box]:
        if not self._pushes:
            return super()._others(but)
        return [*([] if self.has_cart else [self.env.cart_box()]), *self.env.loose_boxes()]

    def _stand(self, target, hand_at, hand_from=None, keep_off=()):
        """It does not press a button while it stands on the rails."""
        keep_off = [*keep_off, ASTRIDE] if keep_off else keep_off
        return self._or_pushing(lambda: Common._stand(self, target, hand_at, hand_from, keep_off))

    def travel(self, stand, step: float = STEP_BACK) -> None:
        """Nobody can push the wagon aside, so it never tries that."""
        x, y, turn = stand
        before = np.array([x - step * math.cos(turn), y - step * math.sin(turn)])
        was = self._pushes
        self._pushes = was or self.ways.route(self.env.robot[:2], before, self._others()) is None
        try:
            super().travel(stand, step)
        finally:
            self._pushes = was

    # ---------------------------------------------------------------- the tunnel

    def _in_the_east(self) -> bool | None:
        """Whether it is east of the chasm, or None if it is in the tunnel."""
        x, y = self.env.robot[:2]
        if y > 9.1 and x > 3.0 and not any(abs(x - s.at[0]) < 0.7 and y < 11.0 for s in (SPOTS[0], SPOTS[-1])):
            return None
        return bool(x > 12)

    def cross(self, east: bool) -> None:
        """Through the tunnel to the other side, unless it is there already."""
        if self._in_the_east() == east:
            return
        self._ahead = 0.0 if east else math.pi
        if self.has_cart or self.env.held is not None:
            self.free_hand()
        self.body.carry(aside=True)
        if self._in_the_east() is not None:
            self.say("goes to the tunnel")
            self.travel((*SPOTS[0 if east else -1].at, self._near(self._ahead)), step=0.0)
        self.body.carry(aside=True)
        self._go_to(SPOTS[-1 if east else 0])
        self.body.carry()

    def _go_to(self, goal: Spot) -> None:
        """Through the tunnel, from one safe place to the next, as far as the horse lets it."""
        env, ahead = self.env, 1 if self._ahead == 0.0 else -1
        begun = env.game.time
        while math.dist(env.robot[:2], goal.at) > 0.6:
            if env.game.time - begun > 400:
                raise Stuck("does not get through the tunnel")
            spots = sorted((s for s in SPOTS if s is goal or ahead * (goal.at[0] - s.at[0]) > 0 and ahead * (s.at[0] - env.robot[0]) > 0.6), key=lambda s: -ahead * s.at[0])
            ways = {s: self._way(s) for s in spots}
            for look in range(60):
                spot = next((s for s in spots if ways[s] and all(self._is_free(ways[s], more) for more in LATER)), None)
                if spot is not None:
                    self._run(spot)
                    break
                if self._hides():
                    if look and self.horse.state == "watches" and env.game.time - self.horse.since > WATCHES_S:
                        self._show_itself()
                    self._bide()
                    continue
                if self.horse.state in ("dazed", "trots"):  # it hurts nobody now
                    self._bide()
                else:
                    self._run(self._closest(), flees=self.horse.state in ("rears", "charges"))
                break

    def _hides(self) -> bool:
        return abs(self.env.robot[1] - MIDDLE) > IN_ITS_WAY

    def _bide(self) -> None:
        self._say_once("waits for the horse to pass")
        self._look_at_horse()
        self.body.wait(0.2)

    def _show_itself(self) -> None:
        """So that it charges now, at nobody."""
        body, (x, y, turn) = self.body, self.body.base
        spot = min(SPOTS, key=lambda s: math.dist(s.at, (x, y)))
        self.say("shows itself to the horse")
        body.go(x, spot.peek, turn, 0.5)
        for _ in range(30):
            if self.horse.state != "watches" or self.env.game.outcome:
                break
            self._look_at_horse()
            body.wait(0.1)
        self.say("steps back")
        body.go(x, y, turn, self.manner.drive)

    def _look_at_horse(self) -> None:
        x, y = self.horse.place(self.env)
        self.body.head.look_at(self.body.seen_from_base(Pose(np.array([x, y, 1.0]), np.eye(3))).at)

    def _closest(self) -> Spot:
        """The safe place that it reaches before the horse does, or else the closest one."""
        ways = {s: way for s in SPOTS if (way := self._way(s, 0.8))}
        if not ways:
            raise Stuck("finds no way out of the tunnel")
        return min(ways, key=lambda s: (not self._is_free(ways[s], 0.0), len(ways[s])))

    def _way(self, spot: Spot, speed: float = 0.0) -> list[Place]:
        """Where it would be after every control step on its way to a safe place."""
        x, y = self.horse.place(self.env)
        # The horse does not stay where it is.
        points = self._or_pushing(lambda: self.ways.route(self.env.robot[:2], spot.at, [b for b in self._others() if math.dist(b.center[:2], (x, y)) > 0.3]))
        if points is None:
            return []
        return list(along(points, self.body.base[2], self._near(self._ahead), speed or self.manner.drive, self.manner.spin, DRIVE_ACCELERATION))

    def _is_free(self, way: Sequence[Place], more: float) -> bool:
        """Whether the horse gets into nobody's way who goes there now, if it takes so many seconds more
        for whatever it does than it really does."""
        horse, step = self.horse, 0.05
        state, since, x = horse.state, self.env.game.time - horse.since, float(horse.place(self.env)[0])
        apart, before = BLOCKS + SPARE, 0.0
        if state == "watches":
            since = 0.0  # of seeing somebody
        for place, _ in way[::5]:
            off, far = abs(place[1] - MIDDLE), abs(place[0] - x)
            if off < IN_ITS_WAY and far < apart and (state == "charges" or far < before):
                return False
            before = far
            since += step
            if state == "rests" and since > mine.RESTS_S + more:
                state, since = "watches", 0.0
            elif state == "watches":
                since = since if off < SEEN else 0.0
                if since > mine.NOTICES_S:
                    state, since = "rears", 0.0
            elif state == "rears" and since > mine.REARS_S + more:
                state, since = "charges", 0.0
            elif state == "charges":
                x += min(mine.CHARGES, 5.0 * since) * step
                if x > CRASHES:
                    state, since = "dazed", 0.0
            elif state == "dazed" and since > mine.DAZED_S + more:
                state, since = "trots", 0.0
            elif state == "trots":
                x -= min(mine.TROTS, 0.1 + 1.5 * abs(x - mine.BRONCO_AT[0])) * step
                if x < mine.BRONCO_AT[0] + 0.05:
                    state, since = "rests", 0.0
        return True

    def _run(self, spot: Spot, flees: bool = False) -> None:
        self.say(f"{'flees' if flees else 'goes'} to {spot.name}")
        way, health = self._way(spot, 0.8 if flees else 0.0) or self._way(spot), self.env.game.health
        if not way:
            if not self._step_away():
                self.body.drive(ahead=-0.12, speed=0.3)
            return
        try:
            there = self.body.follow(self._watched(way, flees))
        except Danger:
            self.body.stay()
            self.say("sees the horse coming")
            return self._run(self._closest(), flees=True)
        if self.env.game.health < health:
            self.say("has been run over by the horse")
            self.body.stay()
            self.body.open()
            self.body.wait(1.0)
        elif not there:
            self.say("something is in the way")
            self.body.stay()
            self.body.wait(0.5)

    def _watched(self, way: Sequence[Place], flees: bool) -> Iterator[Place]:
        """The same way, with an eye on the horse."""
        horse, noticed = self.horse, None
        for k, place in enumerate(way):
            if k % 10 == 0:
                self._look_at_horse()
                comes = horse.state in ("rears", "charges") and horse.place(self.env)[0] < self.env.robot[0]
                if comes and not flees:
                    noticed = self.env.game.time if noticed is None else noticed
                    if self.env.game.time - noticed >= REACTS_S and not self._is_free(way[k:], 0.0):
                        raise Danger
            yield place
