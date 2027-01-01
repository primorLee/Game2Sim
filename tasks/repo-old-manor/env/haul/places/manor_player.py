"""The script that wins in the old manor. What is new there is to bring things on wheels through a house
that is hardly wider than they are.

`Shove` works out how: a big thing and the robot behind it are one stiff body, which can turn around
the middle of the thing and be pushed to and fro. It finds the way with the fewest of these. `Player`
follows it. There is some play between the hand and the cradle of a bar, and the castors hardly brake: a
thing hangs back when its robot begins to turn, and swings on when the robot stops. And it does not go where
it looks, but from the hand through its centre of mass, which is not in the middle of a piano. The player
sees all the time where the thing is, and knows what to do about that.

    python -m haul.places.manor_player 3        tells for seed 3 how the big things get out, and with how much room
"""

from __future__ import annotations

import math
import sys
from collections.abc import Callable, Iterable, Iterator, Sequence
from itertools import combinations
from typing import NamedTuple

import numpy as np
from scipy.spatial import ConvexHull

from haul.arm import CONTROL_S
from haul.body import glide, hand_down
from haul.cart import BEHIND
from haul.house import PLATFORM, ROOM, SIDES, Cell, House, solids
from haul.places import docks
from haul.player import FRESH_STARTS, OVER_BAR, UPRIGHT, Final, NotEnough, Stuck
from haul.player import Player as Before
from haul.robot import RADIUS
from haul.shapes import Box, gaps, outline
from haul.turns import Pose, yaw_of
from haul.ways import STEP as WIDE
from haul.ways import Reach, Ways

STEP = 0.05  # metres between two places that it looks at
TURNS = 72  # directions, 5 degrees apart
FARTHEST, BACKWARD = 6.0, 1.0  # metres in one push, or pull
NEAR = 7  # steps, and directions, in which a thing gets away from what it stands too close to
LOW = 2.0  # what hangs higher than this is in nobody's way

ORDER = 1, 0  # the far dock first: the piano goes there
WANTED = {  # what is taken to each dock, the first ones first
    1: ("piano", "concert harp", "golden angel", "standing coffin", "grandfather clock"),
    0: ("standing coffin", "grandfather clock", "golden angel", "concert harp", "piano"),
}
SPARES = 0.16, 0.13, 0.10, 0.08, 0.06, 0.04, 0.02, 0.0  # metres of room on every side, the best first
MANY = 9  # moves. It takes a way with less room if the other one has more of them
ROUNDS = 12  # so often it takes a big thing anew before it gives up on it
AGAIN = 1  # so often it tries once more what it has given up
FEW = 4  # small things at most to make up for what is missing on a platform
EDGE = 0.09  # metres from a thing to the edge of the platform, if there is a choice
BAR_WIDE = 0.14  # half of what the cradle of a bar is wide
HAND_WIDE = 0.12  # half of what the hand needs between two small things

FINE = 0.04  # metres; it looks so closely for a way around the big things
LINED_UP, NEARLY = 0.02, 0.03  # radians. It turns nothing that is off by less, nor once more what is nearly right
BENDS = 0.07  # radians by which a push may lead elsewhere than planned, if the thing does not stand where it should
IN_PLACE = 0.03  # metres
LEANS, LEANT = 0.12, 0.004  # rad/s and radians: so slowly it leans on a cradle, until the thing has turned so far
STEERS = 0.8, 1.0  # radians by which it looks back to the line, for each metre and each m/s away from it
TILT = 0.12  # but no more than this
LEARNS, MOST_ASTRAY = 0.15, 0.06  # radians that it goes astray, for each metre next to the line and each on the way
LOOSE = 0.008  # metres from each finger to the bar while it straightens up behind a thing
SMOOTH_S, EASES_S = 0.05, 0.6  # for how long it looks before it believes what it sees, and takes to begin and end that
RESTS = 100  # control steps at most until a thing has come to rest


# ---------------------------------------------------------------- big things, seen from above


class Outline(NamedTuple):
    """A big thing seen from above, from its own middle, with the robot that holds its bar."""

    front: float  # metres from the middle to its front end, which is as far as to the other end of its frame
    half: float  # half its width
    robot: float  # back to the middle of the robot

    @classmethod
    def of(cls, kind) -> Outline:
        low, high = reach_of(kind)
        return cls(float(high[0]), float(max(high[1], -low[1])), BEHIND - float(kind.bar[0]))

    def points(self) -> tuple[np.ndarray, np.ndarray]:
        """Places on its edge, and how much farther each reaches: a point, or the round robot."""
        x, y = np.linspace(-self.front, self.front, 15), np.linspace(-self.half, self.half, 9)
        edge = [*((a, s * self.half) for a in x for s in (1, -1)), *((s * self.front, b) for b in y for s in (1, -1))]
        bar = [(a, s * 0.10) for a in np.linspace(-self.robot + RADIUS, -self.front, 6) for s in (1, -1)]
        return np.array([*edge, *bar, (-self.robot, 0.0)]), np.array([0.0] * (len(edge) + len(bar)) + [RADIUS])


def reach_of(kind) -> tuple[np.ndarray, np.ndarray]:
    """The lowest and the highest x, y and z of a thing, with its bar."""
    return np.min([p.mesh[0].min(axis=0) for p in kind.model], axis=0), np.max([p.mesh[0].max(axis=0) for p in kind.model], axis=0)


def room_left(points: np.ndarray, boxes: Sequence[Box]) -> np.ndarray:
    """From each point to the nearest box, seen from above. Below zero it is how deep inside of one."""
    nearest = np.full(len(points), np.inf)
    for half, center, yaw in boxes:
        c, s = math.cos(yaw), math.sin(yaw)
        x, y = points[:, 0] - center[0], points[:, 1] - center[1]
        out = np.abs([c * x + s * y, c * y - s * x]) - np.array(half[:2])[:, None]
        nearest = np.minimum(nearest, np.hypot(*np.maximum(out, 0)) + np.minimum(out.max(axis=0), 0))
    return nearest


def heavy_point(kind) -> np.ndarray:
    """The centre of mass of a big thing, seen from above. All that is solid of it is made of the same."""
    whole, middle = 0.0, np.zeros(3)
    for shape in kind.solids:
        if isinstance(shape, Box):
            size, at = 8 * float(np.prod(shape.half)), np.asarray(shape.center, dtype=float)
        else:
            points = np.asarray(shape[0], dtype=float)
            inside, corners = points.mean(axis=0), points[ConvexHull(points).simplices]
            parts = np.abs(np.linalg.det(corners - inside)) / 6
            size, at = float(parts.sum()), parts @ (corners.sum(axis=1) + inside) / 4 / parts.sum()
        whole, middle = whole + size, middle + size * at
    return middle[:2] / whole


def drift_of(heavy: np.ndarray, hand) -> float:
    """How far to the left of where it looks a thing goes when a hand pushes it there."""
    return math.atan2(heavy[1] - hand[1], heavy[0] - hand[0])


def boxes_of(kind, thing: Pose) -> list[Box]:
    """What a big thing takes up. Behind it there is only its bar."""
    low, high = reach_of(kind)
    if thing.turn[2, 2] < UPRIGHT:
        ends = thing.points_out(np.array([(x, y, z) for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])]))
        low, high = ends.min(axis=0), ends.max(axis=0)
        return [Box(tuple((high - low) / 2), tuple((low + high) / 2))]
    shape, up = Outline.of(kind), float(high[2]) / 2
    parts = (-shape.front, shape.front, shape.half), (float(low[0]), -shape.front, BAR_WIDE)
    return [Box(((x1 - x0) / 2, wide, up), tuple(thing.points_out(((x0 + x1) / 2, 0, up))), yaw_of(thing.turn)) for x0, x1, wide in parts]


def spot_on(house: House, number: int, deep: float, across: float = 0.0) -> tuple[float, float, float]:
    """A place on a platform for a big thing that comes straight in through the door: x, y and direction
    in degrees. Its middle is so many metres beyond the middle of the platform, and so many to the left."""
    room = house.rooms[house.exits[number]]
    into = -np.array(SIDES[next(iter(room.doors))], dtype=float)
    x, y = room.middle + into * deep + np.array([-into[1], into[0]]) * across
    return float(x), float(y), math.degrees(math.atan2(into[1], into[0]))


# ---------------------------------------------------------------- the way for a big thing


class Move(NamedTuple):
    turn: float  # degrees to the left, around its middle
    push: float  # then metres ahead, or back if it is below zero
    at: tuple[float, float, float]  # where it is afterwards: x, y and direction in degrees


class Shove:
    """What a big thing can do between boxes in a rectangle of the house. All directions are those in which it
    goes when it is pushed. That is `drift` to the left of where it looks."""

    def __init__(self, boxes: Sequence[Box], low, high, shape: Outline, drift: float = 0.0):
        self.low = np.asarray(low, dtype=float)
        self.size = np.round((np.asarray(high, dtype=float) - self.low) / STEP).astype(int) + 1
        reach = math.ceil((shape.robot + RADIUS + 0.3) / STEP)
        wide = self.size + 2 * reach
        middle, far = self.low + self.size * STEP / 2, np.linalg.norm(wide) * STEP / 2 + 0.5
        boxes = [b for b in boxes if b.center[2] - b.half[2] < LOW and math.dist(b.center[:2], middle) < far + math.hypot(*b.half[:2])]
        grid = np.stack(np.meshgrid(*(np.arange(n) - reach for n in wide), indexing="ij"), axis=-1)
        near = room_left(self.low + grid.reshape(-1, 2) * STEP, boxes).reshape(wide)
        points, more = shape.points()
        self.room = np.empty((TURNS, *self.size), dtype=np.float32)  # how much is left on the tightest side
        for i in range(TURNS):
            a = i * math.tau / TURNS - drift
            out = np.round(points @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) / STEP).astype(int) + reach
            least = np.full(self.size, np.inf)
            for (dx, dy), r in zip(out, more):
                least = np.minimum(least, near[dx : dx + self.size[0], dy : dy + self.size[1]] - r)
            self.room[i] = least
        self.beyond = np.zeros(self.size, dtype=bool)  # places to which it does not go

    def stop_at(self, goal, room) -> None:
        """In the room of its goal, whose middle this is, a thing goes no farther in than that: what is pushed too
        far would have to be pulled back."""
        a = math.radians(goal[2])
        at = self.low + np.stack(np.meshgrid(*(np.arange(n) for n in self.size), indexing="ij"), axis=-1) * STEP
        self.beyond = ((at - goal[:2]) @ (math.cos(a), math.sin(a)) > 1.5 * STEP) & (np.abs(at - room).max(axis=-1) < ROOM / 2)

    def cell(self, place) -> tuple[int, int, int]:
        """x, y and a direction in degrees."""
        i, j = np.clip(np.round((np.asarray(place[:2], dtype=float) - self.low) / STEP).astype(int), 0, self.size - 1)
        return round(place[2] / 360 * TURNS) % TURNS, int(i), int(j)

    def place(self, cell) -> tuple[float, float, float]:
        k, i, j = cell
        return round(float(self.low[0] + i * STEP), 2), round(float(self.low[1] + j * STEP), 2), k * 360 / TURNS

    def way(self, start, goal, spare: float, most: int = 14) -> list[Move] | None:
        """The fewest turns and pushes from one place to another, with so much room on every side."""
        free = self.room >= spare
        begin = k, i, j = self.cell(start)
        if not self.beyond[i, j]:
            free &= ~self.beyond
        if self.room[begin] < spare:  # it may come closer to nothing, but it may get away from there
            near = slice(max(i - NEAR, 0), i + NEAR + 1), slice(max(j - NEAR, 0), j + NEAR + 1)
            for n in range(-NEAR, NEAR + 1):
                there = (k + n) % TURNS, *near
                free[there] |= self.room[there] >= self.room[begin] - 0.005
        free[begin] = True
        ends = np.zeros_like(free)
        ends[self.cell(goal)] = True
        ends &= free
        if not ends.any():
            return None
        seen = np.zeros(free.shape, dtype=bool)
        seen[begin] = True
        now = seen.copy()
        layers = [now]
        for count in range(1, most + 1):
            turned = self._turned(now, free)
            now = self._pushed(turned, free) & ~seen
            if not now.any():
                return None
            seen |= now
            layers.append(now)
            if (now & ends).any():
                return self._back(layers, ends, free, count)
        return None

    @staticmethod
    def _turned(now: np.ndarray, free: np.ndarray) -> np.ndarray:
        found = now.copy()
        for way in (1, -1):
            on = now
            for _ in range(TURNS // 2):
                on = np.roll(on, way, axis=0) & free
                if not (on & ~found).any():
                    break
                found |= on
        return found

    def _pushed(self, now: np.ndarray, free: np.ndarray) -> np.ndarray:
        found = now.copy()
        for k in range(TURNS):
            if not now[k].any():
                continue
            for way in (1, -1):
                on = now[k]
                for dx, dy in self._steps(k, way):
                    on = _shifted(on, dx, dy) & free[k]
                    if not on.any():
                        break
                    found[k] |= on
        return found

    @staticmethod
    def _line(k: int, way: int) -> np.ndarray:
        """The places that a push goes over, one for every STEP, as steps of the grid."""
        a = k * math.tau / TURNS
        return np.round(np.arange(round((FARTHEST if way > 0 else BACKWARD) / STEP) + 1)[:, None] * way * np.array([math.cos(a), math.sin(a)])).astype(int)

    def _steps(self, k: int, way: int):
        yield from ((int(x), int(y)) for x, y in np.diff(self._line(k, way), axis=0))

    def _back(self, layers, ends, free, count) -> list[Move]:
        """From the end to the start, one turn and one push at a time."""
        there = np.argwhere(layers[count] & ends)
        cell = tuple(int(c) for c in there[int(np.argmax([self.room[tuple(c)] for c in there]))])
        moves = []
        for number in range(count, 0, -1):
            before, (k, i, j), best = layers[number - 1], cell, None
            for way in (1, -1):
                line = self._line(k, way)
                for n in range(len(line)):
                    x, y = i - int(line[n, 0]), j - int(line[n, 1])
                    over = line[: n + 1] + (x, y)
                    if (over < 0).any() or (over >= self.size).any() or not free[k, over[:, 0], over[:, 1]].all():
                        continue
                    for angle, turned in self._ways_round(k, x, y, free):
                        price = n * STEP + abs(angle) / 40
                        if before[turned, x, y] and (best is None or price < best[0]):
                            best = price, (turned, x, y), -angle, way * n * STEP
            _, cell, angle, push = best
            moves.append(Move(angle, round(push, 2), self.place((k, i, j))))
        return moves[::-1]

    @staticmethod
    def _ways_round(k, x, y, free):
        for way in (1, -1):
            for n in range(TURNS // 2 + 1):
                turned = (k + way * n) % TURNS
                if not free[turned, x, y]:
                    break
                yield way * n * 360 / TURNS, turned


def _shifted(on: np.ndarray, dx: int, dy: int) -> np.ndarray:
    out = np.zeros_like(on)
    a, b = on.shape
    out[max(dx, 0) : a + min(dx, 0), max(dy, 0) : b + min(dy, 0)] = on[max(-dx, 0) : a + min(-dx, 0), max(-dy, 0) : b + min(-dy, 0)]
    return out


def best_way(shove: Shove, start, goal, spares: Sequence[float] = SPARES) -> tuple[list[Move], float] | None:
    """The way with the most room that does not have too many moves, and how much room that is."""
    longer = None
    for spare in spares:
        found = shove.way(start, goal, spare)
        if found is not None and len(found) <= MANY:
            return found, spare
        if found is not None and longer is None:
            longer = found, spare
    return longer


def rooms_around(house: House, cells: Sequence[Cell]) -> tuple[np.ndarray, np.ndarray]:
    """The rectangle that holds all of these rooms."""
    middles = np.array([house.rooms[cell].middle for cell in cells])
    return middles.min(axis=0) - ROOM / 2, middles.max(axis=0) + ROOM / 2


class Narrow(Ways):
    """The ways of the robot alone. They never lead over a big thing. Where there seems to be none it looks
    closer, since what is left free around these is hardly wider than the robot."""

    def __init__(self, house: House, big: Callable[[], list[Box]]):
        super().__init__(house)
        self._big = big

    def route(self, start, goal, others: Sequence[Box] = ()) -> np.ndarray | None:
        others = [*others, *self._big()]
        way = super().route(start, goal, others)
        if way is not None:
            return way
        ends = np.array([start[:2], goal[:2]], dtype=float)
        low = ends.min(axis=0) - 2.5
        size = np.ceil((ends.max(axis=0) + 2.5 - low) / FINE).astype(int) + 1
        points = low + np.stack(np.meshgrid(*(np.arange(n) for n in size), indexing="ij"), axis=-1).reshape(-1, 2) * FINE
        inside = np.array([self.house.room_at(p) is not None for p in points])
        free = np.where(inside, gaps(points, [*self.boxes, *others]), 0.0).reshape(size)
        larger = WIDE / FINE  # the same search as before, in a house that is so many times as large
        way = Reach(low * larger, free, ends[0] * larger).way(ends[1] * larger)
        return None if way is None else way / larger


# ---------------------------------------------------------------- the player


class Handling(NamedTuple):
    """How a big thing is moved: m/s, m/s^2, rad/s and rad/s^2. The accelerations are means."""

    speed: float
    ramp: float
    spin: float
    wind: float


# With more than 0.6 rad/s^2 a thing that turns is no longer slowed down by its castors alone, and swings on.
GENTLE = Handling(0.55, 0.45, 0.50, 0.40)


def _flat_turn(angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, -s], [s, c]])


def _toward(angle: float) -> np.ndarray:
    return np.array([math.cos(angle), math.sin(angle)])


def _fades(share: float) -> float:
    """Smoothly from one to zero."""
    share = min(max(share, 0.0), 1.0)
    return 1 - share * share * (3 - 2 * share)


def _spread(kind) -> float:
    """How hard it is to turn a thing, for each kilogram."""
    shape = Outline.of(kind)
    return (shape.front**2 + shape.half**2) / 3


class Player(Before):
    """Brings the big things out by their bars, and whatever is missing then in its hand."""

    def __init__(self, env):
        super().__init__(env)
        self.ways = Narrow(env.house, self._big)
        self._still = outline([b for b in solids(env.house) if b.center[2] - b.half[2] < LOW])
        self._last: tuple = None, None  # the last Shove, and what it was made for
        self._ahead = True  # whether the last push went ahead
        self.hopeless: set[int] = set()  # docks for which there is not enough
        self._heavy = {row: heavy_point(v.kind) for row, v in enumerate(env.house.valuables) if v.kind.bar}
        self._astray = 0.0  # radians to the left of where it should go what it pushes really goes

    def _kind(self, row: int):
        return self.env.house.valuables[row].kind

    def _flat(self, row: int) -> tuple[float, float, float]:
        """Where a thing is: x, y and direction."""
        thing = self.env.thing(row)
        return float(thing.at[0]), float(thing.at[1]), yaw_of(thing.turn)

    def _stands(self, row: int) -> bool:
        return bool(self.env.game.there[row]) and self.env.thing(row).turn[2, 2] > UPRIGHT

    def _big(self, but: int | None = None) -> list[Box]:
        there = self.env.game.there
        return [box for row, v in enumerate(self.env.house.valuables) if v.kind.bar and there[row] and row != but for box in boxes_of(v.kind, self.env.thing(row))]

    def _others(self, but: int | None = None) -> list[Box]:
        return [*(box for box in super()._others(but) if box.half[2] <= 0.5), *self._big(but)]

    # ---------------------------------------------------------------- how far onto a platform

    def deep(self, kind) -> float:
        """How far beyond the middle of a platform the middle of a big thing comes to stand: so far that all
        of it, with its bar, is as far from the front as from the rear edge."""
        low, high = reach_of(kind)
        return -float(low[0] + high[0]) / 2

    def stands_well(self, row: int, number: int, spare: float = 0.0) -> bool:
        """Whether a thing can stay where it is on a platform: all of it is inside, by so many metres."""
        return bool(self.env.game.on_platform(number)[row]) and self.over_the_edge(row, number) < -spare

    def over_the_edge(self, row: int, number: int) -> float:
        """How far a thing reaches over the edge of a platform. Below zero all of it is inside."""
        house = self.env.house
        points = np.concatenate([part.mesh[0] for part in self._kind(row).model])
        away = self.env.thing(row).points_out(points)[:, :2] - house.rooms[house.exits[number]].middle
        return float(np.abs(away).max()) - PLATFORM

    # ---------------------------------------------------------------- the whole game

    def play(self) -> None:
        self.begin()
        starts = 0
        while True:
            try:
                while (number := self.next_exit()) is not None:
                    try:
                        self.fill(number)
                    except NotEnough as trouble:
                        self.hopeless.add(number)
                        if self.next_exit() is None:
                            raise
                        self.say(f"leaves the {docks()[number].lower()} alone: {trouble}")
                        self.free_hand()
                        self.gave_up.clear()
                        continue
                    self.finish(number)
                if self._exits_left():
                    raise NotEnough("one dock is left without enough")
                return self.leave()
            except Final:
                raise
            except Stuck as trouble:
                starts += 1
                if starts > FRESH_STARTS or self.env.game.outcome:
                    raise
                self.say(f"begins anew: {trouble}")
                self.free_hand()

    def next_exit(self) -> int | None:
        left = self._exits_left()
        return next((number for number in ORDER if number in left and number not in self.hopeless), None)

    def fill(self, number: int) -> None:
        """Bring onto a platform what its dock asks for."""
        again = 0
        while (lack := self.lacks(number)) > 0:
            row = self.next_thing(number, lack)
            if row is None:
                if not self.gave_up or again == AGAIN:
                    raise NotEnough("nothing is left that is worth enough and can be taken")
                again += 1
                self.gave_up.clear()
                self.pause()
                continue
            try:
                done = self.bring(row, number) if self._kind(row).bar else self.bring_by_hand(row, number)
            except Final:
                raise
            except Stuck as trouble:
                self.say(f"fails with the {self.name(row)}: {trouble}")
                done = False
            if not done:
                self.gave_up.add(row)
                if self.env.game.there[row]:
                    self.say(f"gives up on the {self.name(row)}")
                self.free_hand()

    def lacks(self, number: int) -> float:
        """How many dollars are missing on a platform."""
        game = self.env.game
        return game.goal - float(game.worth[self.standing_on(number)].sum())

    def standing_on(self, number: int) -> list[int]:
        """What stands on a platform as it should."""
        return [int(row) for row in np.flatnonzero(self.env.game.on_platform(number)) if self.stands_well(row, number)]

    def next_thing(self, number: int, lack: float) -> int | None:
        """What to bring next: something small if that is enough, else one big thing, else the first of two
        or more. None if all that can be taken is worth too little."""
        env, game = self.env, self.env.game
        there = self.standing_on(number)
        mine = [row for row in range(env.count) if self._stands(row) and row not in there and row not in self.gave_up and self._room(row) is not None]
        worth = {row: float(game.worth[row]) for row in mine}
        small = sorted((row for row in mine if self._kind(row).bar is None), key=lambda row: -worth[row])
        big = sorted((row for row in mine if self._kind(row).bar), key=lambda row: WANTED[number].index(self.name(row)))
        if sum(worth.values()) < lack:
            return None
        enough = [row for row in small if worth[row] >= lack]
        if enough:
            return min(enough, key=lambda row: (self._far(env.cell or (0, -1), self._room(row)), -worth[row]))
        alone = [row for row in big if worth[row] >= lack]
        if alone:
            return alone[0]
        pairs = [a for a, b in combinations(big, 2) if worth[a] + worth[b] >= lack]
        if big:
            return [*pairs, *big][0]
        return small[0] if sum(worth[row] for row in small[:FEW]) >= lack else None

    def finish(self, number: int) -> None:
        """Have the press take what is on a platform."""
        env = self.env
        if env.game.stages[number] == "waiting":
            self.say("goes to the button")
            self.press(number)
        self.say("waits for the press")
        for _ in range(70):
            if env.game.stages[number] == "done":
                break
            self.body.wait(0.1)
        else:
            self.say("sees that the dock has not got enough")
        self.body.wait(0.5)

    def free_hand(self) -> None:
        row = self.env.held
        if row is not None and self._kind(row).bar is None:
            self.drop()
        elif self.body.aim().at[2] < 0.87:  # it is down at a bar
            self.let_go_of_bar()
        else:
            self.body.open()
            self.body.carry()

    # ---------------------------------------------------------------- one big thing

    def bring(self, row: int, number: int) -> bool:
        """Push a big thing onto a platform. Returns whether it stands there."""
        name, lost = self.name(row), 0
        for _ in range(ROUNDS):
            if not self._stands(row):
                self.say(f"finds the {name} lying on the floor")
                return False
            goal = self.place_on(row, number)
            if goal is None:
                self.say(f"finds no room for the {name} on the platform")
                return False
            if self.env.at_bar != row:
                self.take_bar(row)
            found = self.find_way(row, goal)
            if found is None:
                self.say(f"finds no way for the {name}")
                lost += 1
                if lost > 1:
                    return False
            elif self._along(row, found[0]):
                if self._onto(row, goal, number):
                    self.let_go_of_bar()
                    return True
                if self.env.at_bar == row:
                    self.say(f"sees that the {name} does not stand as it should")
                    continue
            if not self._stands(row):
                self.say(f"lets the {name} fall over" if self.env.game.there[row] else f"sees the press come down on the {name}")
                self.free_hand()
                return False
            if self.env.at_bar == row:
                self.say(f"gets stuck with the {name}")
                self._come_off()
            else:
                self.say(f"loses hold of the {name}")
                self.free_hand()
        return False

    def place_on(self, row: int, number: int) -> tuple[float, float, float] | None:
        """Where a big thing is meant to stand on a platform, next to what is there already."""
        env, house = self.env, self.env.house
        kind, room = self._kind(row), house.rooms[house.exits[number]]
        into = -np.array(SIDES[next(iter(room.doors))], dtype=float)
        left, taken = np.array([-into[1], into[0]]), []
        for other in np.flatnonzero(env.game.there):
            if other != row and self._kind(other).bar:
                away = env.thing(other).points_out(np.concatenate([part.mesh[0] for part in self._kind(other).model]))[:, :2] - room.middle
                if (np.abs(away).max(axis=1) < PLATFORM).any():
                    taken.append(((away @ left).min(), (away @ left).max()))
        if not taken and env.game.worth[row] >= self.lacks(number):
            return spot_on(house, number, self.deep(kind))
        half = Outline.of(kind).half
        far = PLATFORM - EDGE - half
        if not taken:
            return spot_on(house, number, self.deep(kind), -far)
        best = max(np.linspace(-far, far, 25), key=lambda at: min(max(low - at - half, at - half - high) for low, high in taken))
        if min(max(low - best - half, best - half - high) for low, high in taken) < 0.03:
            return None
        return spot_on(house, number, self.deep(kind), float(best))

    def find_way(self, row: int, goal) -> tuple[list[Move], float] | None:
        env, house, kind = self.env, self.env.house, self._kind(row)
        x, y, turn = self._flat(row)
        start = house.room_at((x, y))
        if start is None:
            return None
        cells = self.ways.rooms_between(start, house.room_at(goal[:2]))
        others, drift = self._others(row), round(self._drift(row), 2)
        key = row, drift, goal, tuple(cells), tuple(tuple(np.round((*box.half, *box.center, box.yaw), 2)) for box in others)
        if self._last[0] != key:
            self._last = key, Shove([*self._still, *others], *rooms_around(house, cells), Outline.of(kind), drift)
            self._last[1].stop_at(goal, house.rooms[cells[-1]].middle)
        found = best_way(self._last[1], (x, y, math.degrees(turn + drift)), (*goal[:2], goal[2] + math.degrees(drift)))
        if found:
            self._tell(f"           {len(found[0])} moves with {100 * found[1]:.0f} cm to spare: " + ", ".join(f"{m.turn:+.0f} deg {m.push:+.2f} m" for m in found[0]))
        return found

    def take_bar(self, row: int) -> None:
        env, body, kind, name = self.env, self.body, self._kind(row), self.name(row)
        bar, self._astray = np.array(kind.bar), 0.0
        self.say(f"goes to the {name}, worth ${env.game.worth[row]:.0f}")
        if body.aim().at[2] < 0.87:
            self.free_hand()
        for _ in range(4):
            if not self._stands(row):
                raise Stuck("it lies on the floor")
            body.carry(aside=True)  # there is little room between it and the walls
            stand = self._behind(row)
            try:
                self.travel(stand, step=0.0)
            except Stuck:  # from the middle of the room it may see a way
                self.travel((*env.house.rooms[self._room(row)].middle, stand[2]), step=0.0)
                self.travel(stand, step=0.0)
            self.say(f"takes the bar of the {name}")
            body.open()
            over = hand_down((BEHIND, 0, bar[2] + OVER_BAR), -math.pi / 2)
            if not body.reach(over, self.manner.arm):
                body.carry()
                body.reach(over, self.manner.arm)
            for _ in range(2):
                x, y, turn = self._behind(row)
                body.go(x, y, self._near(turn), 0.3)
            at = body.seen_from_base(Pose(env.thing(row).points_out(bar), np.eye(3))).at
            body.reach(hand_down(at, -math.pi / 2), 0.2)
            body.close()
            if env.at_bar == row:
                return
            self.say(f"misses the bar of the {name}")
            body.open()
            body.reach(Pose(body.aim().at + (0, 0, OVER_BAR), body.aim().turn), self.manner.arm)
            body.drive(ahead=-0.08, speed=0.3)
        raise Stuck("missed its bar")

    def _behind(self, row: int) -> tuple[float, float, float]:
        """Where the robot stands to hold a bar: x, y and turn."""
        thing = self.env.thing(row)
        x, y, _ = thing.points_out((self._kind(row).bar[0] - BEHIND, 0, 0))
        return float(x), float(y), yaw_of(thing.turn)

    def let_go_of_bar(self) -> None:
        self.say("lets go of the bar")
        body = self.body
        body.open()
        body.reach(Pose(body.aim().at + (0, 0, OVER_BAR), body.aim().turn), self.manner.arm)
        body.drive(ahead=-0.30, speed=0.4)
        body.carry()

    def _come_off(self) -> None:
        """Get a thing away from what it has run into, back to where it came from."""
        for far in (0.30, 0.15):
            if self.body.drive(ahead=-far if self._ahead else far, speed=0.3):
                return

    # ---------------------------------------------------------------- turns and pushes

    def _along(self, row: int, moves: list[Move]) -> bool:
        """Make all of these moves. Returns False as soon as one has not worked."""
        house, name = self.env.house, self.name(row)
        for move in moves:
            here, there = self._room(row), house.room_at(move.at[:2])
            if here != there and there is not None:
                kind = house.rooms[there].kind
                self.say(f"pushes the {name} " + ("onto the platform" if there in house.exits else f"into the {kind}"))
            elif abs(move.turn) >= 15:
                self.say(f"turns the {name}")
            elif abs(move.push) > 0.3:
                self.say(f"pulls the {name} back" if move.push < 0 else f"pushes the {name} on")
            if not self._make(row, move):
                return False
        return True

    def _make(self, row: int, move: Move) -> bool:
        goes, self._ahead = math.radians(move.at[2]), move.push >= 0
        on = np.array(move.at[:2]) - self._flat(row)[:2]
        bend = math.remainder(math.atan2(on[1], on[0]) + (0.0 if self._ahead else math.pi) - goes, math.tau)
        goes += min(max(bend, -BENDS), BENDS) if np.hypot(*on) > 0.5 else 0.0
        return self._turn(row, goes - self._drift(row), math.radians(move.turn)) and self._push(row, move.at[:2], goes)

    def _onto(self, row: int, goal, number: int) -> bool:
        """The last centimetres on a platform."""
        if self.stands_well(row, number, 0.5 * EDGE):
            return True
        if not (self._turn(row, math.radians(goal[2])) and self._push(row, goal[:2], math.radians(goal[2]) + self._drift(row))):
            return False
        return self.stands_well(row, number, 0.2 * EDGE)

    def _turn(self, row: int, wanted: float, planned: float = 0.0) -> bool:
        """Turn a thing around its own middle until it looks into a direction. `planned` tells how far that
        is about, and to which side."""
        turned = False
        for tried in range(3):
            turn = self._flat(row)[2]
            off = planned + math.remainder(wanted - turn - planned, math.tau)
            planned = 0.0
            if abs(off) < (NEARLY if tried else LINED_UP):
                break
            if not self._drive(row, self._around(row, off)):
                return False
            turned = True
        return (not turned or self._straighten(row)) and abs(math.remainder(wanted - self._flat(row)[2], math.tau)) < 4 * NEARLY

    def _push(self, row: int, goal, goes: float) -> bool:
        """Push a thing to a place, or pull it there, on the line that leads through it in the direction `goes`."""
        return self._drive(row, self._along_line(row, np.array(goal[:2]), goes)) and math.dist(goal[:2], self._flat(row)[:2]) < 4 * IN_PLACE

    def _grip(self, row: int) -> np.ndarray:
        """Where the hand holds a thing, seen from above and from the middle of that."""
        body, (x, y, turn) = self.body, self._flat(row)
        return _flat_turn(-turn) @ (body.base[:2] + _flat_turn(body.base[2]) @ body.aim().at[:2] - (x, y))

    def _drift(self, row: int) -> float:
        """How far to the left of where it looks a thing goes when it is pushed."""
        return drift_of(self._heavy[row], self._grip(row)) + self._astray

    def _drive(self, row: int, steps: Iterable[tuple[np.ndarray, float]]) -> bool:
        """For every control step: where the hand has to be, and where the robot looks."""
        body = self.body
        hand, before = body.aim().at[:2], body.base.copy()

        def way():
            nonlocal before
            for at, faces in steps:
                if not self._has_hold(row):
                    return
                now = np.array([*(at - _flat_turn(faces) @ hand), before[2] + math.remainder(faces - before[2], math.tau)])
                speeds, before = (now - before) / CONTROL_S, now
                yield now, speeds

        return body.follow(way()) and self._has_hold(row) and self._stands(row)

    def _around(self, row: int, off: float) -> Iterator[tuple[np.ndarray, float]]:
        """Turn a thing around its middle by so much. It leans on the cradle first, and then turns so
        gently that it goes on leaning until the end."""
        grip, sign = self._grip(row), math.copysign(1.0, off)
        x, y, turn = self._flat(row)
        middle, end = np.array([x, y]), turn + off
        faces, speed = self.body.base[2], 0.0
        for _ in range(3 * RESTS):
            if sign * math.remainder(self._flat(row)[2] - turn, math.tau) > LEANT:
                break
            speed = min(speed + 0.5 * CONTROL_S, LEANS)
            faces += sign * speed * CONTROL_S
            yield middle + _flat_turn(turn) @ grip, faces
        x, y, now = self._flat(row)
        start, first, aside = np.array([x, y]), turn + math.remainder(now - turn, math.tau), math.remainder(self.body.base[2] - now, math.tau)
        look, long = first, max(sign * (end - first), 0.0)
        for far, _ in glide(long, GENTLE.spin, GENTLE.wind):
            look = first + sign * far
            yield start + (middle - start) * far / long + _flat_turn(look) @ grip, look + aside
        yield from self._until_rest(row, middle + _flat_turn(look) @ grip, look + aside)

    def _straighten(self, row: int) -> bool:
        """Let the bar loose for a moment, stand straight behind the thing and take it again. If not, the hand
        goes on twisting the bar the way it did in the turn, and then the thing runs to the side."""
        body = self.body
        body.open(self.env.fingers_apart / 2 + LOOSE)
        x, y, turn = self._behind(row)
        body.go(x, y, self._near(turn), 0.3)
        body.close()
        return self._has_hold(row) and self._stands(row)

    def _along_line(self, row: int, goal: np.ndarray, goes: float) -> Iterator[tuple[np.ndarray, float]]:
        """Push a thing along a line. A push to the side at its bar turns it around a point that is a
        little farther on than its centre of mass, and does not move that point. So the hand goes to where it
        has to be behind that point, wherever that is: then the thing looks where it should without any help
        of the cradle. If that point is next to the line, it is led back to it, and what it takes to stay
        there is remembered. The line leads to the goal from where the thing is, not from where it should be."""
        grip, heavy = self._grip(row), self._heavy[row]
        arm = heavy - grip
        reach = float(np.hypot(*arm))
        point = heavy + arm * _spread(self._kind(row)) / reach**2
        reach += _spread(self._kind(row)) / reach
        x, y, turn = self._flat(row)
        aside, drift = math.remainder(self.body.base[2] - turn, math.tau), drift_of(heavy, grip)
        for bends in (True, False):
            ahead, end = _toward(goes), goal + _flat_turn(goes - drift - self._astray) @ point
            on = end - (x, y) - _flat_turn(turn) @ point
            way = float(ahead @ on)
            if bends and abs(way) > 0.3:
                goes += min(max(math.atan((ahead[0] * on[1] - ahead[1] * on[0]) / way), -BENDS), BENDS)
        off = math.remainder(turn + drift + self._astray - goes, math.tau)
        long, sign = abs(way), math.copysign(1.0, way)
        steps = [*glide(long, GENTLE.speed, GENTLE.ramp)] if long > IN_PLACE else []
        beside, away, at, looks = None, 0.0, None, 0.0
        for n, (far, speed) in enumerate(steps):
            x, y, turn = self._flat(row)
            tends = goes + off * max(1 - far / min(long, 0.5), 0.0)
            left, line = _toward(tends + math.pi / 2), end - sign * (long - far) * ahead
            seen = float(left @ ((x, y) + _flat_turn(turn) @ point - line))
            before = beside = seen if beside is None else beside
            beside += (seen - beside) * CONTROL_S / SMOOTH_S
            away += ((beside - before) / CONTROL_S - away) * CONTROL_S / (4 * SMOOTH_S)
            to_go = (len(steps) - n) * CONTROL_S - GENTLE.speed / GENTLE.ramp
            share = min(n * CONTROL_S / EASES_S, max(to_go, 0.0) / EASES_S, 1.0) if way > 0 else 0.0
            self._astray = min(max(self._astray + share * LEARNS * beside * speed * CONTROL_S, -MOST_ASTRAY), MOST_ASTRAY)
            tends += share * min(max(-STEERS[0] * beside - STEERS[1] * away, -TILT), TILT) - self._astray
            at, looks = line + left * beside - reach * _toward(tends), tends - drift
            yield at, looks + aside * _fades(n * CONTROL_S / (2 * EASES_S))
        if at is not None:
            yield from self._until_rest(row, at, looks)

    def _until_rest(self, row: int, at: np.ndarray, faces: float) -> Iterator[tuple[np.ndarray, float]]:
        for n in range(RESTS):
            if n > 15 and abs(self.env.speeds[row][5]) < 0.01:
                return
            yield at, faces

    def _has_hold(self, row: int) -> bool:
        env = self.env
        ahead, side, up = env.thing(row).points_into(env.world.sim.robot.grip().at) - np.asarray(self._kind(row).bar)
        return env.grips and math.hypot(ahead, side) < 0.06 and abs(up) < 0.08

    # ---------------------------------------------------------------- something small, in the hand

    def spots_for(self, row: int, number: int) -> np.ndarray:
        """Where something small can stand on a platform: 20 cm inside the edge, one place after the other all the
        way around, from the door on. So every thing comes to stand next to the one before."""
        house = self.env.house
        room, far = house.rooms[house.exits[number]], PLATFORM - 0.20
        into = -np.array(SIDES[next(iter(room.doors))], dtype=float)
        corners = far * np.array([(-1, -1), (-1, 1), (1, 1), (1, -1), (-1, -1)])
        ring = np.concatenate([np.linspace(a, b, 80, endpoint=False) for a, b in zip(corners, corners[1:])])
        spots = room.middle + ring @ np.array([into, (into[1], -into[0])])
        return spots[gaps(spots, self._others(row)) > max(self._kind(row).radius + 0.05, HAND_WIDE)]

    def bring_by_hand(self, row: int, number: int) -> bool:
        """Carry something onto a platform. Returns whether it stands there."""
        env, body, house, name = self.env, self.body, self.env.house, self.name(row)
        if not self.fetch(row):
            return False
        self.say(f"carries the {name} to the platform")
        high = float(env.thing(row).points_into(env.world.sim.robot.grip().at)[2])
        edges = [Box((PLATFORM, PLATFORM, 1.0), (*house.rooms[cell].middle, 1.0)) for cell in house.exits]
        spots, stand = self.spots_for(row, number), None
        while len(spots) and stand is None:
            x, y = map(float, spots[0])
            stand = self._stand((x, y, high), lambda far: [hand_down((far, 0, high + z), 0.0) for z in (0.20, 0.0)], keep_off=edges)
            spots = spots[np.hypot(*(spots - spots[0]).T) > 0.15]
        if stand is None:
            self.say("finds no room on the platform")
            return False
        self.travel(stand)
        if env.held != row:
            self.say(f"has lost the {name} on the way")
            return False
        self.say(f"puts the {name} onto the platform")
        at, turn = body.seen_from_base(Pose(np.array([x, y, high]), np.eye(3))).at, body.aim().turn
        body.reach(Pose(at + (0, 0, 0.20), turn), self.manner.arm)
        body.reach(Pose(at - (0, 0, 0.01), turn), self.manner.lower, feel=self.manner.feel)
        body.open()
        body.reach(Pose(body.aim().at + (0, 0, 0.20), turn), self.manner.lift)
        body.drive(ahead=-0.20, speed=0.4)
        body.carry()
        return bool(env.game.on_platform(number)[row])


# ---------------------------------------------------------------- what fits where


def main() -> None:
    from haul.places import house_of
    from haul.turns import turn_z

    house = house_of(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
    still = outline([b for b in solids(house) if b.center[2] - b.half[2] < LOW])
    big = {v.kind.name: (v, Pose(np.array(v.at), turn_z(v.yaw))) for v in house.valuables if v.kind.bar}
    ways = Ways(house)
    for number, names in WANTED.items():
        for name in names[: 3 if number else 5]:
            valuable, thing = big[name]
            others = [box for other, (v, pose) in big.items() if other != name for box in boxes_of(v.kind, pose)]
            shape, heavy, (low, high) = Outline.of(valuable.kind), heavy_point(valuable.kind), reach_of(valuable.kind)
            drift = drift_of(heavy, valuable.kind.bar)
            shove = Shove([*still, *others], *rooms_around(house, ways.rooms_between(valuable.room, house.exits[number])), shape, drift)
            start = *valuable.at[:2], math.degrees(valuable.yaw + drift)
            across = 0.0 if name == "piano" else -(PLATFORM - EDGE - shape.half)
            x, y, looks = spot_on(house, number, -float(low[0] + high[0]) / 2, across)
            shove.stop_at((x, y, looks), house.rooms[house.exits[number]].middle)
            found = best_way(shove, start, (x, y, looks + math.degrees(drift)))
            print(f"{name} to the {docks()[number].lower()}: {2 * shape.half:.2f} m wide, goes {math.degrees(drift):+.1f} deg to the left (its centre of mass is at {heavy[0]:.3f} {heavy[1]:.3f}), has {shove.room[shove.cell(start)]:.2f} m of room where it stands,", "no way" if found is None else f"{len(found[0])} moves with {100 * found[1]:.0f} cm to spare")
            for move in found[0] if found else ():
                print("   turn {:+4.0f} deg, push {:+5.2f} m to x {:6.2f}, y {:6.2f}, {:3.0f} deg".format(move.turn, move.push, *move.at))


if __name__ == "__main__":
    main()
