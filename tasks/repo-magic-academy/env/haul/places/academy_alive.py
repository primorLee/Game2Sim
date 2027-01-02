"""What some goods of the school of magic do by themselves: besoms fly from perch to perch, books hop
and bite, glass balls roll, flasks drift over their stones. This is the rule `goods_move`. Without it
they stand still like any other thing, and do nothing.

All of it is done with forces, and with one push for every hop. Physics does the rest: whoever stands in
the way stops them, fingers can hold them, and what falls into a pit is lost. In the cart and on a
platform they are calm. What they do by themselves costs nothing. What the robot does to them costs as
much as with any other thing.

The seed of a game says how far each of them is in its habits when the game begins, see `ahead`.

`rest` and `soon` tell when they are still, for the script that knows everything. All numbers are our own.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import NamedTuple

import numpy as np

from haul.body import OPEN
from haul.house import House
from haul.perils import Mark, Peril, Sign
from haul.places.academy_goods import jaws
from haul.shapes import Box, block, moved
from haul.turns import Pose, turn_between, turn_z, yaw_of

BESOM, BOOK, BALL, FLASK = "flying besom", "biting book", "crystal ball", "floating flask"
MOVES = "goods_move"  # the name of the rule

GRAVITY = 9.81
STUNNED_S = 1.5  # seconds after the hand has lost it that a thing is no more than a thing
OURS_S, OURS = 3.0, 0.30  # what was in the hand so many seconds ago, or is so close to it, is hit by the robot
OUR_BASE, OUR_CART = 0.50, 0.65  # and what is so close to the middle of these
HAS_S = 0.5  # after so many seconds in the hand it is caught
SOFT, UPRIGHT = 3.0, 5.0  # rad/s, how fast what floats comes back to its place, and how fast it turns back
PULLS = 5.0  # m/s2, the most that it does for it
SWAY, SWAY_S = 0.006, 4.0  # metres up and down, and the seconds for it
BESIDE = 0.08  # metres; a hand that closes on nothing so close to where a thing was has missed it
LONG_S = 60.0  # seconds; what rests so long does not move by itself any more

PRIMES = 2, 3, 5, 7, 11, 13, 17, 19, 23, 29  # one for each of the ten things that move


def ahead(seed: int, number: int) -> float:
    """What share of its round the thing of that number is ahead of where it begins in seed 0. Many seeds are
    spread evenly over the round, and no two things go through it in step."""
    return seed * math.sqrt(PRIMES[number]) % 1.0


def first_rest(seed: int, number: int) -> tuple[int, float]:
    """At which of its two perches a besom begins, 0 or 1, and what share of its rest there is still to come."""
    perch, gone = divmod(2 * ahead(seed, number), 1.0)
    return int(perch), 1.0 - gone


class Inert(NamedTuple):
    """Where the middle of a thing's mass is, and how hard it is to turn. Physics takes both from what
    is solid of it."""

    mass: float
    middle: np.ndarray
    turning: np.ndarray  # kg m2 around its middle

    @classmethod
    def of(cls, kind) -> Inert:
        volume, first, second = 0.0, np.zeros(3), np.zeros((3, 3))
        for solid in kind.solids:
            v, f = moved(block(solid.half), solid.center, solid.yaw) if isinstance(solid, Box) else solid
            a, b, c = (np.asarray(v)[f[:, k]] for k in range(3))
            each = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
            volume += each.sum()
            first += each @ (a + b + c) / 4
            second += sum(np.einsum("i,ij,ik->jk", each, p, p) for p in (a, b, c, a + b + c)) / 20
        middle = first / volume
        spread = second / volume - np.outer(middle, middle)
        return cls(kind.mass, middle, kind.mass * (np.trace(spread) * np.eye(3) - spread))


def _shorter(vector: np.ndarray, most: float) -> np.ndarray:
    long = float(np.linalg.norm(vector))
    return vector if long <= most else vector * (most / long)


def _eased(share: float) -> float:
    share = min(max(share, 0.0), 1.0)
    return share * share * (3 - 2 * share)


class Alive(Peril):
    """What all of them have in common. `lives` is called before every control step for each that is free,
    and `struggles` for the one in the hand."""

    rule, without = MOVES, "STANDS STILL"
    kind = ""
    floats = False  # whether it hangs in the air when the game begins
    SAYS = (("RESTS FOR {} S", "calm"),)  # for the corner of a film, by what `does` returns

    def __init__(self, house: House):
        self.rows = [row for row, v in enumerate(house.valuables) if v.kind.name == self.kind]
        self.time = 0.0

    def begin(self, env):
        self._env, self.time = env, 0.0
        self.still = MOVES in env.off
        self.homes = {row: env.thing(row) for row in self.rows}
        self.inert = {row: Inert.of(env.house.valuables[row].kind) for row in self.rows}
        self._since = dict.fromkeys(self.rows, math.inf)  # when the hand has taken it
        self._last = dict.fromkeys(self.rows, -math.inf)  # when it had it last
        self._caught = dict.fromkeys(self.rows, False)
        self._was_taken: set[int] = set()
        self._fingers = 0.0  # where they were when the hand had something last
        self._grip_at = {row: home.points_out(env.house.valuables[row].kind.hold.at) for row, home in self.homes.items()}
        self._shut, self._missed = False, set()
        env.start[f"{self.name} moves after"] = [round(float(seconds), 2) for seconds in self.first_moves(env.house.seed)]

    def first_moves(self, seed: int) -> list[float]:
        """After how many seconds of the game each of them moves for the first time. It sets their clocks too."""
        return []

    def act(self, env, seconds):
        self.time += seconds
        game, held = env.game, env.held
        calm = game.in_cart.copy()
        for number in range(len(env.house.exits)):
            calm |= game.on_platform(number)
        hand = env.world.sim.robot.grip().at
        self._misses(env, hand, calm)
        if self.still:
            return self._stands_still(env, held)
        for row in self.rows:
            if not game.there[row]:
                continue
            if row == held:
                self._since[row] = min(self._since[row], self.time)
                self._last[row], self._fingers = self.time, env.body.fingers
                if not self._caught[row] and self.time - self._since[row] >= HAS_S:
                    self._caught[row] = True
                    self.caught(env, row)
                if not calm[row]:
                    self.struggles(env, row, self.time - self._since[row])
                continue
            past = self.time - self._last[row]
            if past > 0.3:
                self._since[row] = math.inf
                if self._caught[row]:
                    self._caught[row] = False
                    if not calm[row]:
                        self.lost(env, row)
            if calm[row]:
                self.calm(env, row)
            elif past > STUNNED_S:
                if past > OURS_S and self._alone(env, env.thing(row).at, hand):
                    game.spare(row)
                self.lives(env, row, seconds)

    def _stands_still(self, env, held) -> None:
        """Without the rule: what hangs in the air stays where it is until the hand has taken it. From then on it is
        as heavy as any other thing."""
        for row in self.rows:
            if row == held:
                self._was_taken.add(row)
            elif self.floats and env.game.there[row] and row not in self._was_taken:
                self.hover(env, row, self.homes[row].points_out(self.inert[row].middle), self.homes[row].turn)

    def _misses(self, env, hand, calm) -> None:
        """Tells it the first time that the hand closes on nothing where one of them was when the game began."""
        shut = env.body.fingers < 0 and env.fingers_apart < 0.004
        if shut and not self._shut:
            for row, at in self._grip_at.items():
                if row not in self._missed and env.game.there[row] and not calm[row] and np.linalg.norm(hand - at) < BESIDE:
                    self._missed.add(row)
                    env.game.tell("misses", row=row)
        self._shut = shut

    @staticmethod
    def _alone(env, at, hand) -> bool:
        """Whether nothing of the robot is close to it."""
        x, y, z = at
        a, b, c = hand
        if (x - a) ** 2 + (y - b) ** 2 + (z - c) ** 2 < OURS**2:
            return False
        return math.hypot(x - env.robot[0], y - env.robot[1]) > OUR_BASE and math.hypot(x - env.cart.at[0], y - env.cart.at[1]) > OUR_CART

    def lives(self, env, row: int, seconds: float) -> None:
        """It is free."""

    def struggles(self, env, row: int, past: float) -> None:
        """The hand has had it for so many seconds."""

    def calm(self, env, row: int) -> None:
        """It is in the cart or on a platform."""

    def caught(self, env, row: int) -> None:
        """The hand has it for good."""

    def lost(self, env, row: int) -> None:
        """The hand had it, and has it no more."""

    def rest(self, row: int) -> float:
        """For how many seconds it will still be where it is. 0 if it moves."""
        return math.inf if self.still else self._rests(row)

    def _rests(self, row: int) -> float:
        return 0.0

    def soon(self, env, row: int, least: float = 0.0) -> tuple[float, Pose]:
        """When it will rest next for at least so many seconds: in how many from now, and where."""
        return (0.0, env.thing(row)) if self.still else self._soon(env, row, least)

    def _soon(self, env, row: int, least: float) -> tuple[float, Pose]:
        return 0.0, env.thing(row)

    def hover(self, env, row: int, at, turn: np.ndarray) -> None:
        """Carry it as a soft spring would. `at` is where the middle of its mass should be."""
        thing, (mass, middle, turning) = env.thing(row), self.inert[row]
        speed, spin = env.speeds[row][:3], env.speeds[row][3:]
        arm = thing.turn @ middle
        pull = SOFT**2 * (at - thing.at - arm) - 2 * SOFT * (speed + np.cross(spin, arm))
        back = UPRIGHT**2 * _shorter(turn_between(thing.turn, turn), 0.8) - 2 * UPRIGHT * spin
        env.world.sim.push(row, mass * (_shorter(pull, PULLS) + (0, 0, GRAVITY)), thing.turn @ turning @ thing.turn.T @ back)

    # ---------------------------------------------------------------- what a film says

    def does(self, row: int) -> int:
        """What it is at, as a number of SAYS."""
        return 0

    def now(self):
        """The one that is closest to the robot, in the same room: where it is, and what it does."""
        env, found = self._env, []
        for row in self.rows:
            x, y, _ = env.thing(row).at
            gone = not env.game.there[row] or env.game.in_cart[row] or self.still and row == env.held
            if not gone and env.house.room_at((x, y)) == env.cell:
                found.append((math.hypot(x - env.robot[0], y - env.robot[1]), row, float(x), float(y)))
        if not found:
            return {"near": False, "x": 0.0, "y": 0.0, "does": 0, "rests": 0.0}
        _, row, x, y = min(found)
        return {"near": True, "x": round(x, 2), "y": round(y, 2), "does": self.does(row), "rests": round(min(self.rest(row), 99.0), 1)}

    def sign(self, now):
        if not now.get("near"):
            return None
        (words, mood), left = self.SAYS[int(now["does"])], math.ceil(now["rests"])
        if "{}" in words and left >= LONG_S:
            words = "LIES STILL"
        return Sign(words.format(max(left, 1)), mood, (float(now["x"]), float(now["y"])))


# ---------------------------------------------------------------- besoms

HIGH = 0.80  # metres, the stick of a besom that rests
RESTS_S, PAUSES_S = 20.0, 3.0  # above a perch, and anywhere else before it goes on to one
LATER_S = 6.0  # the second besom rests longer at first
TURNS, FLIES = 0.7, 0.165  # rad/s, and m/s on average: 0.25 in the middle of its way
WANDERS = 0.10  # metres to each side of the straight way
GETS_UP_S = 2.5
CARRIES = 0.6  # the share of its weight that it carries in the hand
TUGS, TWISTS, TUG_S, EVERY_S = 13.0, 0.60, 0.6, 2.2  # N, N m and seconds of its struggle, and how often it tugs
LEFT_BEHIND = 0.9  # metres; what is farther from its way than this begins anew from where it is
HANGS_ON = 0.30  # metres; so far from where it rests or rises to, something holds it back
SLIPS = 0.30  # metres that it slips aside then, before it rises again
WAY_COLOUR = 172, 118, 236


@dataclass
class Flight:
    at: np.ndarray  # where the middle of its mass should be now
    yaw: float
    stage: str  # rests, turns, flies or rises
    until: float  # when it stops resting
    since: float = 0.0
    tries: int = 0  # to get off something that holds it back
    start: np.ndarray = field(default_factory=lambda: np.zeros(3))
    end: np.ndarray = field(default_factory=lambda: np.zeros(3))


class Besoms(Alive):
    """A besom rests in the air above a perch, turns, flies slowly to another perch of the same room and
    rests there. One that has been dropped gets up again. In a room without a perch it stays where it is."""

    name, kind, floats = "besom", BESOM, True
    STAGES = "rests", "turns", "flies", "rises"
    SAYS = ("RESTS FOR {} S", "calm"), ("TAKES OFF", "wary"), ("FLIES", "coming"), ("GETS UP", "wary"), ("TUGS AT THE HAND", "strikes")

    def __init__(self, house):
        super().__init__(house)
        self._perches = {cell: [np.array(p.at, dtype=float) for p in room.pieces if p.piece.name == "perch"] for cell, room in house.rooms.items()}
        self._room_at = house.room_at
        self._ways = [self._perches[house.valuables[row].room] for row in self.rows]
        self._free = [True] * len(self.rows)

    def first_moves(self, seed):
        found, self._flights = [], {}
        for number, row in enumerate(self.rows):
            home, left = self.homes[row], first_rest(seed, number)[1] * (RESTS_S + LATER_S * number)
            at = np.array([*home.points_out(self.inert[row].middle)[:2], HIGH])
            self._flights[row] = Flight(at, yaw_of(home.turn), "rests", left)
            found.append(left)
        return found

    def _next(self, at: np.ndarray) -> np.ndarray | None:
        """The perch that it flies to from there."""
        others = [p for p in self._perches.get(self._room_at(at), []) if np.linalg.norm(p - at[:2]) > 0.5]
        return np.array([*min(others, key=lambda p: np.linalg.norm(p - at[:2])), HIGH]) if others else None

    def lives(self, env, row, seconds):
        f, thing, middle = self._flights[row], env.thing(row), self.inert[row].middle
        now = thing.points_out(middle)
        lost = self._last[row] > f.since
        if lost or np.linalg.norm(now - f.at) > (LEFT_BEHIND if f.stage == "flies" else HANGS_ON):
            f.tries = 0 if lost or f.stage != "rises" else f.tries + 1
            f.stage, f.since, f.start, f.yaw = "rises", self.time, now, yaw_of(thing.turn)
            f.end = now + SLIPS * self._aside(f.tries, now, f.yaw) if f.tries else np.array([*now[:2], HIGH])
        share, bow = 0.0, 0.0
        if f.stage == "rises":
            share = (self.time - f.since) / GETS_UP_S
        elif f.stage == "flies":
            share = (self.time - f.since) * FLIES / max(float(np.linalg.norm(f.end - f.start)), 0.05)
            bow = math.sin(math.tau * min(share, 1.0))
        elif f.stage == "turns":
            left = math.remainder(math.atan2(*(f.end - f.at)[1::-1]) - f.yaw, math.tau)
            f.yaw += math.copysign(min(abs(left), TURNS * seconds), left)
            if abs(left) < 1e-6:
                f.stage, f.since, f.start = "flies", self.time, f.at.copy()
        elif self.time > f.until and (goal := self._next(f.at)) is not None:
            f.stage, f.since, f.end = "turns", self.time, goal
        if f.stage in ("rises", "flies"):
            way = f.end - f.start
            aside = np.array([-math.sin(f.yaw), math.cos(f.yaw), 0.0])
            f.at = f.start + _eased(share) * way + WANDERS * bow * aside * (f.stage == "flies")
            if share >= 1 and f.end[2] < HIGH - 0.01:  # it has slipped aside, now it rises again
                f.since, f.start, f.end = self.time, now, np.array([*now[:2], HIGH])
            elif share >= 1:
                there = any(np.linalg.norm(p - f.end[:2]) < 0.2 for p in self._perches.get(self._room_at(f.end), []))
                f.at, f.stage, f.until, f.tries = f.end.copy(), "rests", self.time + (RESTS_S if there else PAUSES_S), 0
        sway = SWAY * math.sin(math.tau * self.time / SWAY_S + row)
        self.hover(env, row, f.at + (0, 0, sway), turn_z(f.yaw))

    def _aside(self, tries: int, now: np.ndarray, yaw: float) -> np.ndarray:
        """Where it tries to slip to: first across its stick and away from the perch, then to the other sides."""
        across = np.array([-math.sin(yaw), math.cos(yaw), 0.0])
        perches = self._perches.get(self._room_at(now), [])
        if perches and across[:2] @ (now[:2] - min(perches, key=lambda p: np.linalg.norm(p - now[:2]))) < 0:
            across = -across
        along = np.array([across[1], -across[0], 0.0])
        return (across, -across, along, -along)[(tries - 1) % 4]

    def struggles(self, env, row, past):
        """It carries a part of its weight, and tugs at the hand again and again, each time to another side."""
        beat, since = divmod(past, EVERY_S)
        pull = math.sin(math.pi * since / TUG_S) if since < TUG_S else 0.0
        way, sign = 2.4 * beat + row, (-1) ** int(beat)
        turn = env.thing(row).turn
        force = TUGS * pull * np.array([math.cos(way), math.sin(way), 0.35]) + (0, 0, CARRIES * GRAVITY * self.inert[row].mass)
        env.world.sim.push(row, force, TWISTS * pull * sign * (0.6 * turn[:, 2] + 0.8 * turn[:, 1]))

    def act(self, env, seconds):
        super().act(env, seconds)
        self._free = [bool(env.game.there[row] and not env.game.in_cart[row]) and row != env.held and not self.still for row in self.rows]

    def now(self):
        return {**super().now(), "free": list(self._free)}

    def marks(self, now):
        """Where each of them flies, as long as it does."""
        return [Mark(way, WAY_COLOUR, 0.05) for way, free in zip(self._ways, now.get("free", ())) if free and len(way) > 1]

    def does(self, row):
        if self._env.held == row:
            return 4
        return 0 if self.still else self.STAGES.index(self._flights[row].stage)

    def caught(self, env, row):
        env.game.tell("catches", row=row)

    def lost(self, env, row):
        if env.body.fingers < self._fingers + 0.002:  # the hand has not opened: it has torn itself out of it
            env.game.tell("escapes", row=row)

    def _rests(self, row):
        f = self._flights[row]
        if f.stage != "rests":
            return 0.0
        return max(f.until - self.time, 0.0) if self._next(f.at) is not None else LONG_S

    def _soon(self, env, row, least):
        f = self._flights[row]
        if self.time - self._last[row] < STUNNED_S:
            return STUNNED_S + GETS_UP_S, env.thing(row)
        if f.stage == "rests":
            left, goal = max(f.until - self.time, 0.0), self._next(f.at)
            if left >= least or goal is None:
                return 0.0, self._pose(row, f.at, f.yaw)
            way = goal - f.at
            yaw = math.atan2(way[1], way[0])
            return left + abs(math.remainder(yaw - f.yaw, math.tau)) / TURNS + float(np.linalg.norm(way)) / FLIES, self._pose(row, goal, yaw)
        if f.stage == "rises":
            return GETS_UP_S - (self.time - f.since), self._pose(row, f.end, f.yaw)
        yaw = f.yaw if f.stage == "flies" else math.atan2(*(f.end - f.at)[1::-1])
        turns = abs(math.remainder(yaw - f.yaw, math.tau)) / TURNS
        begun = self.time - f.since if f.stage == "flies" else 0.0
        far = float(np.linalg.norm(f.end - (f.start if f.stage == "flies" else f.at)))
        return max(turns + far / FLIES - begun, 0.0), self._pose(row, f.end, yaw)

    def _pose(self, row: int, at: np.ndarray, yaw: float) -> Pose:
        turn = turn_z(yaw)
        return Pose(at - turn @ self.inert[row].middle, turn)


# ---------------------------------------------------------------- flasks

DRIFTS, DRIFT_S, HANGS_S = 0.11, 5.0, 14.0  # metres from the middle of its stone, and seconds of moving and of resting
FALLS_AT = 0.55  # metres from its place, from where the stone does not hold it any more


class Flasks(Alive):
    """A flask hangs in the air above a stone, and drifts from one side of it to another."""

    name, kind, floats = "flask", FLASK, True
    SAYS = ("RESTS FOR {} S", "calm"), ("DRIFTS", "coming"), ("IN THE HAND", "calm")
    ROUND = HANGS_S + DRIFT_S

    def first_moves(self, seed):
        self._begun = {row: (4.7 * k + self.ROUND * ahead(seed, 2 + k)) % self.ROUND for k, row in enumerate(self.rows)}
        return [max(HANGS_S - begun, 0.0) for begun in self._begun.values()]

    def _beat(self, row: int) -> tuple[int, float]:
        beat, since = divmod(self.time + self._begun[row], self.ROUND)
        return int(beat), since

    def _spot(self, row: int, beat: int) -> np.ndarray:
        """How far from the middle of its stone it rests in a beat."""
        return DRIFTS * np.array([math.cos(2.5 * beat + row), math.sin(2.5 * beat + row), 0.0])

    def lives(self, env, row, seconds):
        home = self.homes[row]
        if np.linalg.norm(env.thing(row).at - home.at) > FALLS_AT:
            return  # it falls like every other flask
        beat, since = self._beat(row)
        a, b = self._spot(row, beat), self._spot(row, beat + 1)
        place = home.points_out(self.inert[row].middle) + a + (b - a) * _eased((since - HANGS_S) / DRIFT_S)
        self.hover(env, row, place + (0, 0, SWAY * math.sin(math.tau * self.time / SWAY_S + row)), home.turn)

    def does(self, row):
        return 2 if self._env.held == row else int(self.rest(row) <= 0)

    def _rests(self, row):
        if np.linalg.norm(self._env.thing(row).at - self.homes[row].at) > FALLS_AT:
            return LONG_S
        return max(HANGS_S - self._beat(row)[1], 0.0)

    def _soon(self, env, row, least):
        beat, since = self._beat(row)
        home = self.homes[row]
        if self.rest(row) >= least or np.linalg.norm(env.thing(row).at - home.at) > FALLS_AT:
            return 0.0, env.thing(row)
        return self.ROUND - since, Pose(home.at + self._spot(row, beat + 1), home.turn)


# ---------------------------------------------------------------- books

MOUTHS = {"shut": 0.03, "ajar": 0.20, "wide": 0.46}  # radians, for each cover
SNAP = (("ajar", 6.0), ("wide", 1.2), ("shut", 0.25), ("wide", 0.8), ("shut", 0.25))  # seconds, again and again
HOPS, JUMPS = 1.15, 0.55  # m/s upwards, when it hops to another place and when it only snaps
HOPS_EVERY = 3  # it goes to another place only every third time
FARTHEST = 0.24  # metres from its place
BALANCE = 14.0  # rad/s, how fast it turns upright while it hops
AWAKE_S = 0.7
BITES, BITE = 0.12, 10.0  # metres from its mouth to the hand, and the health that it costs
OUCH_S, AGAIN_S = 0.8, 2.5  # so long the hand stays open, and so long the book does not bite again
KICKS, KICK_S, KICKS_EVERY_S = 3.0, 0.25, 1.7  # N, in the hand


@dataclass
class Beast:
    home: np.ndarray  # x and y around which it hops
    clock: float  # seconds since it began to rest
    yaw: float
    awake: float = -math.inf  # until then it keeps its balance
    part: int = 0  # of SNAP
    times: int = 0  # that it has snapped


class Books(Alive):
    """A book rests with its covers ajar. Then it opens them wide, snaps, and snaps once more. Every third
    time it hops to another place while it does so. A hand at a wide open book is bitten. One that has
    fallen over gets up again."""

    name, kind = "book", BOOK
    SAYS = ("RESTS FOR {} S", "calm"), ("OPENS ITS MOUTH", "strikes"), ("SNAPS", "strikes"), ("KICKS", "wary"), ("SETTLES", "calm")
    ROUND = sum(seconds for _, seconds in SNAP)

    def __init__(self, house):
        super().__init__(house)
        self._mouths = ["ajar"] * len(self.rows)
        self._sore = self._bitten = -math.inf

    def draw(self, world):
        for row in self.rows:
            for name, angle in MOUTHS.items():
                world.attach(f"thing_{row:02d}", name, jaws(angle), name == "ajar")

    def first_moves(self, seed):
        begun = [(2.3 * k + self.ROUND * ahead(seed, 5 + k)) % self.ROUND for k in range(len(self.rows))]
        self._beasts = {row: Beast(self.homes[row].at[:2].copy(), clock, yaw_of(self.homes[row].turn)) for clock, row in zip(begun, self.rows)}
        self._luck = np.random.default_rng([seed, 7, 71])
        return [max(SNAP[0][1] - clock, 0.0) for clock in begun]

    def act(self, env, seconds):
        super().act(env, seconds)
        if self.time < self._sore:
            env.body.fingers = OPEN

    def lives(self, env, row, seconds):
        beast, thing = self._beasts[row], env.thing(row)
        if self._last[row] > beast.awake and self.time - self._last[row] < STUNNED_S + 0.05:  # the hand has let go of it
            beast.home, beast.clock, beast.part = thing.at[:2].copy(), 0.0, 0
        beast.clock += seconds
        left, part = beast.clock, 0
        while part < len(SNAP) - 1 and left >= SNAP[part][1]:
            left, part = left - SNAP[part][1], part + 1
        if part == len(SNAP) - 1 and left >= SNAP[part][1]:
            beast.clock, part = 0.0, 0
        if part != beast.part:
            beast.part = part
            if part == 2:
                beast.times += 1
                far = beast.times % HOPS_EVERY == 0
                self._hop(env, row, self._place(env, beast, thing) if far else thing.at[:2], HOPS if far else JUMPS)
            elif part == 4:
                self._hop(env, row, thing.at[:2], JUMPS)
        self._mouths[self.rows.index(row)] = mouth = SNAP[part][0]
        if self.time > beast.awake and thing.turn[2, 2] < 0.9:
            beast.yaw = yaw_of(thing.turn) if abs(thing.turn[2, 0]) < 0.7 else beast.yaw
            self._hop(env, row, thing.at[:2], 1.5 * HOPS)
        if self.time < beast.awake:
            env.game.spare(row)
            turning, spin = self.inert[row].turning, env.speeds[row][3:]
            back = BALANCE**2 * _shorter(turn_between(thing.turn, turn_z(beast.yaw)), 1.6) - 2 * BALANCE * spin
            env.world.sim.push(row, (0, 0, 0), thing.turn @ turning @ thing.turn.T @ back)
        hand = env.world.sim.robot.grip().at
        if mouth == "wide" and self.time > self._bitten + AGAIN_S and np.linalg.norm(thing.points_out((0.01, 0, 0.13)) - hand) < BITES:
            self._bitten, self._sore = self.time, self.time + OUCH_S
            env.game.tell("bites", row=row)
            env.game.hurt(BITE, "a biting book")
            beast.clock, beast.times = SNAP[0][1] + SNAP[1][1], HOPS_EVERY - 1  # and it is off

    def _place(self, env, beast: Beast, thing: Pose) -> np.ndarray:
        """Where it hops to: not far from its home, and where there is room."""
        ways = self._luck.uniform(0, math.tau, 12)
        spots = beast.home + FARTHEST * np.sqrt(self._luck.uniform(0.1, 1, 12))[:, None] * np.column_stack([np.cos(ways), np.sin(ways)])
        far = np.linalg.norm(spots - thing.at[:2], axis=1)
        room = np.minimum(env.ways.free(spots) - 0.16, np.linalg.norm(spots - env.robot[:2], axis=1) - 0.42)
        good = np.flatnonzero((room > 0) & (far > 0.12) & (far < 0.30))
        return spots[good[0]] if len(good) else thing.at[:2]

    def _hop(self, env, row: int, to, up: float) -> None:
        beast, thing = self._beasts[row], env.thing(row)
        seconds = 2 * up / GRAVITY
        way = _shorter((np.asarray(to) - thing.at[:2]) / seconds, 1.0)
        if np.linalg.norm(way) > 0.2:
            beast.yaw += float(self._luck.uniform(-0.6, 0.6))
        beast.awake = self.time + AWAKE_S
        env.world.sim.knock(row, (*(way - env.speeds[row][:2]), up))

    def struggles(self, env, row, past):
        """The hand holds its covers together. It kicks."""
        self._mouths[self.rows.index(row)] = "shut"
        beat, since = divmod(past, KICKS_EVERY_S)
        if since < KICK_S:
            way = 2.1 * beat + row
            env.world.sim.push(row, KICKS * np.array([math.cos(way), math.sin(way), 0.0]))

    def calm(self, env, row):
        self._mouths[self.rows.index(row)] = "shut"

    def does(self, row):
        if self._env.held == row:
            return 3
        mouth = self._mouths[self.rows.index(row)]
        return 4 if mouth == "ajar" and not self.rest(row) else {"ajar": 0, "wide": 1, "shut": 2}[mouth]

    def _rests(self, row):
        return max(SNAP[0][1] - self._beasts[row].clock, 0.0) if self.time > self._beasts[row].awake else 0.0

    def now(self):
        return {**super().now(), "mouths": [list(MOUTHS).index(mouth) for mouth in self._mouths]}

    def dress(self, world, now):
        for row, mouth in zip(self.rows, now["mouths"]):
            for k, name in enumerate(MOUTHS):
                world.show_part(f"thing_{row:02d}", name, k == int(mouth))


# ---------------------------------------------------------------- balls

ROLLS, ROLL_S, LIES_S = 0.07, 5.0, 14.0  # m/s, and seconds of rolling and of lying still
CIRCLE = 0.13  # metres from the middle of its table
GRIPS, SHOVES = 90.0, 7.0  # 1/s, how strictly it keeps that speed, and m/s2 at most


class Balls(Alive):
    """A ball lies still in the middle of a round table for a while, rolls out to a circle around it and along that
    circle, lies still, and rolls on. It never comes back to the middle."""

    name, kind = "ball", BALL
    SAYS = ("RESTS FOR {} S", "calm"), ("ROLLS", "coming"), ("IN THE HAND", "calm")
    ROUND = LIES_S + ROLL_S

    def first_moves(self, seed):
        house = self._env.house
        self._tables = {}
        for row in self.rows:
            x, y, _ = self.homes[row].at
            pieces = house.rooms[house.valuables[row].room].pieces
            self._tables[row] = any(p.piece.name == "seer's table" and math.hypot(p.at[0] - x, p.at[1] - y) < 0.1 for p in pieces)
        self._on = dict(self._tables)  # which of them are on their tables
        self._begun = {row: (5.5 * (k + 1) + self.ROUND * ahead(seed, 8 + k)) % self.ROUND for k, row in enumerate(self.rows)}
        return [max(LIES_S - begun, 0.0) for begun in self._begun.values()]

    def _beat(self, row: int) -> float:
        """Seconds since it has begun to lie still. What is above LIES_S belongs to rolling."""
        return (self.time + self._begun[row]) % self.ROUND

    def lives(self, env, row, seconds):
        thing, inert, home = env.thing(row), self.inert[row], self.homes[row]
        now = thing.points_out(inert.middle)
        off = now - home.points_out(inert.middle)
        self._on[row] = bool(self._tables[row] and np.linalg.norm(off[:2]) < 0.34 and abs(off[2]) < 0.03)
        if not self._on[row]:
            return  # it lies on the floor
        since = self._beat(row)
        speed = env.speeds[row][:3] + np.cross(env.speeds[row][3:], now - thing.at)
        if since < LIES_S:
            wanted = np.zeros(2)
            if since > 1.5:
                return
        else:
            out = float(np.linalg.norm(off[:2]))
            away = off[:2] / out if out > 0.01 else np.array([math.cos(row), math.sin(row)])
            way = min(out / CIRCLE, 1.0) * np.array([-away[1], away[0]]) + min(max((CIRCLE - out) / 0.05, -1.0), 1.0) * away
            wanted = ROLLS * way / max(float(np.linalg.norm(way)), 1e-6)
        push = _shorter(GRIPS * (wanted - speed[:2]), SHOVES)
        env.world.sim.push(row, inert.mass * np.array([*push, 0.0]))

    def does(self, row):
        return 2 if self._env.held == row else int(self.rest(row) <= 0)

    def _soon(self, env, row, least):
        thing, middle = env.thing(row), self.inert[row].middle
        if self.rest(row) >= least:
            return 0.0, thing
        since, center = self._beat(row), self.homes[row].points_out(middle)
        off = thing.points_out(middle) - center
        left = min(self.ROUND - since, ROLL_S)  # of its rolling
        way = math.atan2(off[1], off[0]) + ROLLS * left / CIRCLE
        there = center + (CIRCLE * math.cos(way), CIRCLE * math.sin(way), 0)
        return self.ROUND - since, Pose(there - thing.turn @ middle, thing.turn)

    def _rests(self, row):
        since = self._beat(row)
        return LONG_S if not self._on[row] else LIES_S - since if 0.8 < since < LIES_S else 0.0
