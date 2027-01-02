"""The script that wins in the dark museum. It knows where the beams are and when they go out, and where the
Listener is going to be in the next seconds.

It stops in front of beams until there is enough time to get through, goes around those that stay lit, and stands
still while the Listener is close.
"""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import numpy as np

from haul.arm import CONTROL_S
from haul.body import pointing_down
from haul.env import Haul
from haul.perils import LOUD, WHEELS
from haul.places.museum import HOODS, Laser, Lasers
from haul.places.museum_listener import Listener
from haul.player import MARGINS, Player as Before
from haul.player import Stuck
from haul.robot import STEP_BACK
from haul.shapes import Box
from haul.turns import Pose

KEEPS_OFF = 0.25  # metres that it keeps from beams that stay lit, besides what the robot needs itself
MINDS = WHEELS + 0.3  # metres from the Listener within which it stands still
WAITS = 80.0  # seconds that it stands still at the most, then it goes on in any case
SLOWS = 0.012  # of its pace in every control step, when it stops on its way and when it goes on
BESIDE = 1.0  # metres; closer than this to the round of the Listener it does not stop
BEAMS, CLOSE, FAR = "waits for the beams to go out", "stands still: the Listener is close", "waits until the Listener is too far away to hear it"

# What to take for each dock, room by room as the cart gets there: names, and the rooms where the things are. It takes no more
# than is wanted, in this order. When this does not give enough, it looks everywhere.
TOURS = (
    (
        ((0, 0), (("car", (0, 0)),)),
        ((1, 0), (("cocktail", (1, 0)), ("gem burger", (1, 0)), ("plane", (1, 0)), ("banana bow", (1, 0)), ("toast", (1, 0)))),
        ((0, 0), (("tooth", (0, 0)),)),
    ),
    (
        ((1, 1), (("cubic sculpture", (0, 1)),)),
        ((1, 2), (("gumball", (1, 2)), ("handface", (1, 2)))),
        ((0, 2), (("uranium mug", (0, 2)),)),
        ((-1, 2), (("goldfish", (-1, 2)), ("cubic tower", (-1, 2)))),
    ),
)
UNDER = {"gumball": "glass_box", "gem burger": "glass_bell"}
RAISED = {"glass_box": 0.27, "glass_bell": 0.20}  # so far a hood has to go up before it moves aside
DOWN = {"glass_box": (8.05, 14.52), "glass_bell": (5.12, -0.62)}  # and there it is put on the floor, if it can be reached
HOOD_ROOM = 0.20  # metres that a hood needs around its middle on the floor


@dataclass
class Stretch:
    """A part of a way, by the numbers of its places, on which it must not stop: through beams that come and go, or
    across the round of the Listener."""

    first: int
    last: int
    lasers: list[tuple[int, int, Laser]]
    stays: float = 0.0  # so many seconds more the Listener has to be away, when the way ends in the middle of its round
    gone: bool = False  # it has made up its mind


def _far(points, start, end) -> np.ndarray:
    """How far points are from a line between two others, all seen from above."""
    points, start, way = np.asarray(points, dtype=float), np.asarray(start, dtype=float)[:2], np.subtract(end, start)[:2].astype(float)
    along = np.clip((points - start) @ way / max(float(way @ way), 1e-9), 0, 1)
    return np.linalg.norm(points - start - along[..., None] * way, axis=-1)


def _runs(flags: np.ndarray) -> list[tuple[int, int]]:
    """The first and the last number of each group that is true."""
    edges = np.flatnonzero(np.diff(np.concatenate([[False], flags, [False]]).astype(int)))
    return [(int(a), int(b) - 1) for a, b in zip(edges[::2], edges[1::2])]


def _wall(laser: Laser) -> Box:
    """Beams that stay lit, as something to drive around."""
    way = np.subtract(laser.end, laser.start)
    return Box((float(np.hypot(*way)) / 2 + KEEPS_OFF, 0.005 + KEEPS_OFF, 0.6), (*laser.middle, 0.6), math.atan2(way[1], way[0]))


class Player(Before):
    tours = TOURS

    def __init__(self, env: Haul):
        super().__init__(env)
        self.lasers: Sequence[Laser] = next(p for p in env.perils if isinstance(p, Lasers)).lasers  # the ones that it minds
        self.listener = next(p for p in env.perils if isinstance(p, Listener))
        self._plain, self.body.follow = self.body.follow, self._follow
        self._margin = MARGINS[-1]

    # ---------------------------------------------------------------- what to do

    def next_exit(self) -> int | None:
        left = self._exits_left()
        return left[0] if left else None

    def plan(self, number: int):
        lacking, worth, tour = self._lacking(), self._to_have(), []
        if lacking <= 0:
            return []
        for cell, things in self.tours[number]:
            rows = []
            for name, room in things:
                row = self._row_of(name, room)
                if lacking > 0 and row in worth:
                    rows.append(row)
                    lacking -= worth[row]
            if rows:
                tour.append((cell, rows))
        return tour if lacking <= 0 else super().plan(number)

    def _row_of(self, name: str, room) -> int:
        """The number of a thing by its name and by the room where it stood at first."""
        return next((i for i, v in enumerate(self.env.house.valuables) if v.kind.name == name and v.room == room), -1)

    def travel(self, stand, step: float = STEP_BACK) -> None:
        try:
            super().travel(stand, step)
        except Stuck as trouble:
            if "blocked" not in str(trouble) or self.has_cart:
                raise
            self.say("draws its arm in")  # which was caught behind something
            if self.env.held is None:
                self.body.open()
            self.body.carry()
            super().travel(stand, step)

    def _push(self, cell, further: float) -> None:
        super()._push(cell, further)
        if not self.env.holds_cart:
            raise Stuck("has lost hold of the cart")

    def fetch(self, row: int) -> bool:
        hood = UNDER.get(self.name(row))
        if hood and self._is_under(row, hood) and not self._take_off(hood):
            return False
        return super().fetch(row)

    def stow(self, row: int) -> bool:
        """What falls beside the cart can be heard."""
        env, until, told = self.env, self.env.game.time + WAITS, False
        while not env.game.outcome and env.held == row and env.game.time < until and self._is_around(env.cart.at[:2], LOUD["light"] + 0.5, 14.0):
            if not told:
                self.say(FAR)
                told = True
            self.body.wait(0.5)
        if env.held != row:
            self.say(f"has lost the {self.name(row)}")
            return False
        return super().stow(row)

    def _is_around(self, place, far: float, seconds: float) -> bool:
        """Whether the Listener comes closer than this to a place in the next seconds while it can hear. After a blow it is deaf."""
        times = np.arange(0.0, seconds, 0.5)
        near = np.linalg.norm(self.listener.where_in(times) - place, axis=1) < far
        return bool(np.any(near & (self.env.game.time + times > self.listener.dull)))

    # ---------------------------------------------------------------- the glass

    def _is_under(self, row: int, hood: str) -> bool:
        off = self.env.thing(self.env.world.loose_rows[hood]).at - self.env.thing(row).at
        return math.hypot(off[0], off[1]) < 0.12 and abs(off[2]) < 0.08

    def _take_off(self, hood: str) -> bool:
        """Lift a hood off by its knob and put it on the floor."""
        env, body, manner = self.env, self.body, self.manner
        row, knob, up = env.world.loose_rows[hood], HOODS[hood][1], RAISED[hood]
        self.say("goes to the glass")
        for _ in range(manner.tries + 1):
            at = env.thing(row).points_out((0, 0, knob))
            stand = self._stand(at, lambda far: [pointing_down((far, 0, at[2] + z)) for z in (0.10, 0.0, up)])
            if stand is None:
                self.say("finds no place from where to reach the glass")
                return False
            self.travel(stand)
            self.say("lifts the glass off")
            seen = body.seen_from_base(Pose(env.thing(row).points_out((0, 0, knob)), np.eye(3))).at
            body.head.look_at(seen)
            above, hold = (pointing_down(seen + (0, 0, z)) for z in (0.10, 0.0))
            body.open()
            body.reach(above, manner.arm)
            body.reach(hold, manner.lower, feel=manner.feel)
            if body.close(press=max(manner.press, 0.006)) > 0.02:
                body.reach(Pose(body.aim().at + (0, 0, up), body.aim().turn), min(manner.lift, 0.4))
                if env.thing(row).at[2] > at[2] - knob + up / 2:
                    x, y, turn = body.base
                    body.go(*self.ways.back_off((x, y), -np.array([math.cos(turn), math.sin(turn)]), self._others()), turn, 0.4)
                    body.carry()
                    self._put_down(hood, knob)
                    return True
            body.open()
            body.reach(Pose(body.aim().at + (0, 0, 0.12), body.aim().turn), manner.arm)
            body.drive(ahead=-0.2, speed=0.4)
            body.carry()
        return False

    def _put_down(self, hood: str, knob: float) -> None:
        body, manner = self.body, self.manner
        self.say("puts the glass on the floor")
        x, y, _ = body.base
        way = np.subtract(DOWN[hood], (x, y))
        turn, far = math.atan2(way[1], way[0]), min(max(float(np.linalg.norm(way)), 0.48), 0.64)
        if self.ways.free([(x + far * math.cos(turn), y + far * math.sin(turn))])[0] < HOOD_ROOM:  # something stands there
            turn, far = self._free_floor(0.60), 0.60
        body.go(x, y, self._near(turn), spin=min(manner.spin, 1.0))
        aim = body.aim()
        body.reach(Pose(np.array([far, 0.0, aim.at[2]]), aim.turn), manner.arm)
        body.reach(Pose(np.array([far, 0.0, knob + 0.08]), aim.turn), max(manner.lower, 0.3))
        body.reach(Pose(np.array([far, 0.0, knob - 0.012]), aim.turn), manner.lower, feel=True)
        body.open()
        body.reach(Pose(body.aim().at + (0, 0, 0.14), aim.turn), manner.arm)
        body.drive(ahead=-0.15, speed=0.4)
        body.carry()

    # ---------------------------------------------------------------- driving between beams, and past the Listener

    def _others(self, but: int | None = None) -> list[Box]:
        return [*super()._others(but), *(_wall(laser) for laser in self.lasers if not laser.on)]

    def _follow(self, way) -> bool:
        """Drive along a way, and stop on it where that is wise."""
        way = list(way)
        if not way:
            return self._plain(way)
        return self._plain(self._paced(np.array([p for p, _ in way], dtype=float), np.array([v for _, v in way], dtype=float)))

    def _paced(self, places: np.ndarray, speeds: np.ndarray) -> Iterator[tuple[np.ndarray, np.ndarray]]:
        env, last, before = self.env, len(places) - 1, self.env.doing
        stretches = self._stretches(places)
        at, pace, goes, since, told, steps, freed = -1.0, 1.0, True, None, "", 0, math.inf
        while at < last - 1e-9:
            if steps % 5 == 0:
                why = "" if env.game.outcome else self._why_not(places, at, pace, stretches)
                since = None if not why else env.game.time if since is None else since
                if why and env.game.time - since > WAITS:
                    why, stretches = "", [Stretch(0, last + 1, [], gone=True)]
                if why:
                    freed = math.inf
                    if why != env.doing:
                        self.say(why)
                elif told:
                    freed = env.game.time
                    self.body.head.turn()
                elif env.game.time - freed > 1.0:
                    env.doing, freed = before, math.inf
                if why == CLOSE:  # it is a sight
                    there = self.listener.where_in([0.3])[0]
                    self.body.head.look_at(self.body.seen_from_base(Pose(np.array([*there, 1.15]), np.eye(3))).at)
                goes, told = not why, why
                if steps == 0 and why:
                    pace = 0.0
            steps += 1
            pace = min(max(pace + (SLOWS if goes else -SLOWS), 0.0), 1.0)
            at = min(at + pace, float(last))
            i = max(math.floor(at), 0)
            share, following = max(at, 0.0) - i, min(i + 1, last)
            yield places[i] + share * (places[following] - places[i]), pace * (speeds[i] + share * (speeds[following] - speeds[i]))
        env.doing = before

    def _stretches(self, places: np.ndarray) -> list[Stretch]:
        look = np.unique(np.append(np.arange(0, len(places), 4), len(places) - 1))
        x, y, turn = places[look].T
        out = np.arange(-0.15, 1.21 if self.has_cart else 0.46, 0.10)
        points = np.stack([x[:, None] + out * np.cos(turn)[:, None], y[:, None] + out * np.sin(turn)[:, None]], axis=-1)
        found: list[Stretch] = []
        for laser in self.lasers:
            if laser.on:
                near = _far(points, laser.start, laser.end).min(axis=1) < (0.38 if self.has_cart else 0.30)
                for a, b in _runs(near):
                    first, end = int(look[a]), int(look[b])
                    found.append(Stretch(first, end, [(first, end, laser)]))
        beat = [p[:2] for p in self.listener.BEAT]
        legs = [*zip(beat, [*beat[1:], beat[0]])]
        near = np.min([_far(places[look][:, :2], a, b) for a, b in legs], axis=0) < BESIDE
        if self.has_cart:
            near |= np.min([_far(points, a, b).min(axis=1) for a, b in legs], axis=0) < BESIDE - 0.25
        found += [Stretch(int(look[a]), int(look[b]), [], stays=(14.0 if self.has_cart else 8.0) * (b == len(look) - 1)) for a, b in _runs(near)]
        joined: list[Stretch] = []
        for s in sorted(found, key=lambda s: s.first):
            if joined and s.first - joined[-1].last < 60:
                joined[-1].last = max(joined[-1].last, s.last)
                joined[-1].lasers += s.lasers
                joined[-1].stays = max(joined[-1].stays, s.stays)
            else:
                joined.append(s)
        return joined

    def _why_not(self, places, at: float, pace: float, stretches: Sequence[Stretch]) -> str:
        """What speaks against going on right now, or nothing."""
        brake, inside = pace * pace / (2 * SLOWS) + 8, False
        for s in stretches:
            if at >= s.last:
                continue
            if s.first - at > brake:
                break
            if not s.gone:
                if why := self._against(s, places, at, pace):
                    return why
                s.gone = True
            inside = True
        return CLOSE if not inside and self._comes_close(places, at, pace, 2.0) else ""

    def _against(self, s: Stretch, places, at: float, pace: float) -> str:
        """What speaks against going through a stretch without a stop."""
        time, lost = self.env.game.time, (1 - pace) ** 2 / (2 * SLOWS)

        def when(number: int) -> float:
            return (max(number - at, 0.0) + lost) * CONTROL_S

        for first, last, laser in s.lasers:
            if any(laser.state(time + t) == "on" for t in np.arange(when(first) - 0.3, when(last) + 0.5, 0.1)):
                return BEAMS
        return CLOSE if self._comes_close(places, at, pace, when(s.last) + 0.3 + s.stays) else ""

    def _comes_close(self, places, at: float, pace: float, seconds: float) -> bool:
        """Whether the Listener gets too close in the next seconds if the robot goes on."""
        if self.listener.mood in ("hears", "comes") and np.linalg.norm(self.listener.goal - self.env.robot[:2]) < 1.0:
            return False  # it is after this place, so that standing still here would be a mistake
        times, lost = np.arange(0.0, seconds + 0.01, 0.25), (1 - pace) ** 2 / (2 * SLOWS)
        numbers = np.clip(at + np.maximum(times / CONTROL_S - lost, 0.0), 0, len(places) - 1).astype(int)
        near = np.linalg.norm(places[numbers, :2] - self.listener.where_in(times), axis=1) < MINDS
        return bool(np.any(near & (self.env.game.time + times > self.listener.dull)))  # after a blow it does nothing for a while
