"""One game: what everything is worth, what bumps cost, and how the money gets out of the house.

It only needs to know where things are and how hard they were hit, so it runs without a simulator.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from typing import NamedTuple

import numpy as np

from haul import cart
from haul.house import PLATFORM, TRUCK_HALF, House, pits
from haul.robot import RADIUS
from haul.rules import BUMP_WITHIN_S, COUNTDOWN_S, GONE_BELOW, GRACE_S, ONE_BUMP_S, SETTLE_S, loss, strength
from haul.turns import Pose

STRONGER = {"light": 1, "medium": 2, "heavy": 3}
LONGEST_S = 1800.0  # for each exit. Our own: the game has no limit, but a test has to end some day
BELOW = -0.05  # metres; a thing whose middle is lower than this has gone through the floor
IN_LAVA, IN_A_PIT = -0.30, -1.50  # and in a hole in the floor it is lost when it is this low
HEALTH = 100.0  # as in the original


class Event(NamedTuple):
    time: float
    what: str  # bump, broken, crushed, active, closing, opened, delivered, won or lost. Perils tell more
    row: int = -1  # the valuable that it is about
    dollars: float = 0.0  # or points of health, if the robot was hurt
    note: str = ""  # how strong a bump was, for example


OUTSIDE = "through a wall"  # the note at what broke because it was in no room any more. env.trial looks for it
FELL = "fell into a pit"


class State(NamedTuple):
    """What the rules look at, after every control step."""

    poses: np.ndarray  # of the valuables, a row each: position and wxyz orientation
    jolts: np.ndarray  # the strongest sudden change of speed of each one since the last step
    held: np.ndarray  # whether the hand holds it
    cart: Pose
    pressed: np.ndarray  # whether each button is down: one for every exit, then the truck's
    robot: np.ndarray  # x and y


class Game:
    def __init__(self, house: House, seed: int = 0, off: Iterable[str] = ()):
        """`off` names rules that do not count in this game, see haul.places.can_be_off."""
        self.house = house
        self.off = frozenset(off)
        self.time = 0.0
        self.events: list[Event] = []
        self.first = np.array([v.worth for v in house.valuables], dtype=float)
        self.worth = self.first.copy()  # now
        self.there = np.ones(len(self.first), dtype=bool)  # neither broken nor delivered
        self.goal = house.quota  # at every exit
        self.longest_s = LONGEST_S * len(house.exits)
        self.stages = ["waiting"] * len(house.exits)  # then active, settling, closing and done
        self.delivered = 0.0
        self.outcome: str | None = None  # won, crushed, late, dead or fell
        self.health = HEALTH
        self._holes = pits(house)
        self._since = 0.0
        self._last: int | None = None  # the exit that was finished last
        self._next: list[int] = []  # exits whose buttons were pressed while another one was at work
        self._taken = np.full(len(self.first), math.inf)
        self._bumps: dict[int, tuple[float, str]] = {}  # when it started and how strong it was
        self._luck = np.random.default_rng([house.level, house.seed, seed, 77])
        self._middles = np.array([[0, 0, v.kind.height / 2] for v in house.valuables])
        self._safe_at = np.full(len(self.first), -math.inf)  # when each thing was protected last
        self._was_down = np.zeros(len(house.buttons), dtype=bool)
        self.in_cart = np.zeros(len(self.first), dtype=bool)
        self._places = np.zeros((len(self.first), 3))

    # ---------------------------------------------------------------- what is to be seen

    @property
    def open_exit(self) -> int | None:
        """The exit that works right now."""
        at_work = [i for i, stage in enumerate(self.stages) if stage in ("active", "settling", "closing")]
        return at_work[0] if at_work else None

    @property
    def all_done(self) -> bool:
        return all(stage == "done" for stage in self.stages)

    @property
    def cart_worth(self) -> float:
        return float(self.worth[self.in_cart & self.there].sum())

    def on_platform(self, number: int, inside: float = 0.0) -> np.ndarray:
        """Which valuables have their middle on an exit's platform, and this far from its edge."""
        middle = self.house.rooms[self.house.exits[number]].middle
        return self.there & np.all(np.abs(self._places[:, :2] - middle) < PLATFORM - inside, axis=1)

    def wants(self, number: int) -> float:
        """Dollars that an exit asks for."""
        return self.goal

    def score(self) -> float:
        """From 0 to 100, our own: a third each for having put things worth the quota into safety, for
        having delivered them, and for having got back into the truck. All of it times the share
        that is left of the value that was handled."""
        quota, safe = self.goal * len(self.stages), self.in_cart.copy()
        for number, stage in enumerate(self.stages):
            if stage != "done":
                safe |= self.on_platform(number)
        saved = self.delivered + float(self.worth[safe & self.there].sum())
        lost = sum(e.dollars for e in self.events if e.what in ("bump", "broken", "crushed"))
        if saved <= 0:
            return 0.0
        thirds = min(saved / quota, 1) + self.stages.count("done") / len(self.stages) + (self.outcome == "won")
        return round(100 * thirds / 3 * saved / (saved + lost), 1)

    def results(self) -> dict:
        lost = {what: float(sum(e.dollars for e in self.events if e.what == what)) for what in ("bump", "broken", "crushed")}
        return {
            "outcome": self.outcome or "running",
            "score": self.score(),
            "quota": self.goal * len(self.stages),
            "quota_met": self.all_done,
            "exits": len(self.stages),
            "exits_done": self.stages.count("done"),
            "in_the_house": float(self.first.sum()),
            "delivered": round(self.delivered),
            "share_delivered": round(self.delivered / float(self.first.sum()), 4),
            "lost_to_bumps": round(lost["bump"] + lost["broken"]),
            "lost_under_press": round(lost["crushed"]),
            "bumps": {s: sum(e.what == "bump" and e.note == s for e in self.events) for s in STRONGER},
            "broken": sum(e.what == "broken" for e in self.events),
            "crushed": sum(e.what == "crushed" for e in self.events),
            "seconds": round(self.time, 1),
            "health": round(self.health),
            "hurt": sum(e.what == "hurt" for e in self.events),
        }

    # ---------------------------------------------------------------- what perils do

    def tell(self, what: str, note: str = "", row: int = -1) -> None:
        """Remember something that happened."""
        self._tell(what, row, note=note)

    def hurt(self, health: float, by: str) -> None:
        """The robot loses some health. Without any left the game is lost."""
        if self.outcome:
            return
        self.health = max(self.health - health, 0.0)
        self._tell("hurt", dollars=health, note=by)
        if self.health <= 0:
            self._end("dead")

    def end(self, outcome: str, note: str = "") -> None:
        """The game is lost in some way that only this house has."""
        if not self.outcome:
            self.outcome = outcome
            self._tell("lost", note=note or outcome)

    def spare(self, row: int) -> None:
        """What a thing feels right now costs nothing: it moves by itself."""
        self._safe_at[row] = self.time

    def lose(self, row: int, note: str) -> list[int]:
        """A thing is broken for good by something else than a bump. Returns it, as gone."""
        return self._lose(int(row), "broken", note) if self.there[row] else []

    def damage(self, row: int, share: float, note: str) -> list[int]:
        """A thing loses a share of its first value by something else than a bump."""
        if not self.there[row]:
            return []
        cost = min(share * self.first[row], self.worth[row])
        self.worth[row] -= cost
        self._tell("bump", int(row), cost, note)
        return self._lose(int(row), "broken", note) if self.worth[row] < GONE_BELOW * self.first[row] else []

    # ---------------------------------------------------------------- time

    def tick(self, seconds: float, state: State) -> list[int]:
        """Let time pass. Returns the valuables that are gone from now on."""
        if self.outcome:
            return []
        self.time += seconds
        self._places = np.array(
            [Pose.of(row).points_out(m) for row, m in zip(state.poses, self._middles)]
        )
        self.in_cart = self.there & cart.holds(state.cart.points_into(self._places))
        gone = self._escape()
        gone += self._bump(state)
        gone += self._exits(state)
        down = state.pressed & ~self._was_down
        self._was_down = np.array(state.pressed, dtype=bool)
        for number in np.flatnonzero(down[:-1]):
            if self.stages[number] == "waiting" and self.open_exit is not None:
                if "one_dock_at_a_time" in self.off:
                    self._next.append(int(number))
                self._tell("no answer" if "one_dock_at_a_time" not in self.off else "asked", note=str(number))
            if self.stages[number] == "waiting" and self.open_exit is None:
                self.stages[number] = "active"
                self._tell("active", note=str(number))
        if self._next and self.open_exit is None:  # only with the rule off: what was asked for meanwhile opens now
            self.stages[number := self._next.pop(0)] = "active"
            self._tell("active", note=str(number))
        in_truck = np.all(np.abs(state.robot - self.house.truck) < TRUCK_HALF)
        if down[-1] and self.all_done and in_truck:
            self._end("won")
        elif self.time >= self.longest_s:
            self._end("late")
        return gone

    def _tell(self, what: str, row: int = -1, dollars: float = 0.0, note: str = "") -> None:
        self.events.append(Event(round(self.time, 2), what, int(row), round(float(dollars), 1), note))

    def _end(self, outcome: str) -> None:
        self.outcome = outcome
        self._tell("won" if outcome == "won" else "lost", note=outcome)

    # ---------------------------------------------------------------- bumps

    def _bump(self, state: State) -> list[int]:
        self._taken = np.where(state.held, np.minimum(self._taken, self.time), self._taken)
        safe = self.in_cart | ((self.time >= self._taken) & (self.time < self._taken + GRACE_S))
        for number in range(len(self.stages)):
            safe |= self.on_platform(number)
        # A jolt is told up to BUMP_WITHIN_S after it happened, when the protection may just be over.
        self._safe_at = np.where(safe, self.time, self._safe_at)
        safe = self.time - self._safe_at < BUMP_WITHIN_S + 0.005
        for row in np.flatnonzero(self.there & ~safe & (state.jolts > 0)):
            felt = strength(state.jolts[row], self.house.valuables[row].kind.tough)
            if felt:
                start, before = self._bumps.get(row, (self.time, "light"))
                self._bumps[row] = start, max(before, felt, key=STRONGER.get)
        gone = []
        for row, (start, felt) in list(self._bumps.items()):
            if self.time - start < ONE_BUMP_S - 1e-9:
                continue
            del self._bumps[row]
            if not self.there[row]:
                continue
            tough = self.house.valuables[row].kind.tough
            cost = min(loss(self.first[row], felt, tough, self._luck.uniform(-1, 1)), self.worth[row])
            self.worth[row] -= cost
            self._tell("bump", row, cost, felt)
            if self.worth[row] < GONE_BELOW * self.first[row]:
                gone += self._lose(row, "broken")
        return gone

    def _escape(self) -> list[int]:
        """What is in no room any more, or below the floor, counts as broken: nobody can bring it
        back. It takes a robot that presses it into a wall with all its might to get it there."""
        lost: list[int] = []
        for row in np.flatnonzero(self.there):
            x, y, z = self._places[row]
            hole = next((h for h in self._holes if h.low[0] < x < h.high[0] and h.low[1] < y < h.high[1]), None)
            if z < (BELOW if hole is None else IN_LAVA if hole.lava else IN_A_PIT):
                lost += self._lose(row, "broken", OUTSIDE if hole is None else FELL)
            elif self.house.room_at(self._places[row]) is None:
                lost += self._lose(row, "broken", OUTSIDE)
        return lost

    def _lose(self, row: int, how: str, note: str = "") -> list[int]:
        self._tell(how, row, self.worth[row], note)
        self.worth[row], self.there[row] = 0.0, False
        return [int(row)]

    # ---------------------------------------------------------------- exits

    def _exits(self, state: State) -> list[int]:
        number = self.open_exit
        if number is None:
            return []
        inside = self.on_platform(number)
        enough = self.worth[inside].sum() >= self.wants(number)
        stage = self.stages[number]
        if stage == "active" and enough:
            self.stages[number], self._since = "settling", self.time
        elif stage in ("settling", "closing") and not enough:
            self.stages[number] = "active"
            self._tell("opened", note=str(number))
        elif stage == "settling" and self.time - self._since >= SETTLE_S:
            self.stages[number], self._since = "closing", self.time
            self._tell("closing", note=str(number))
        elif stage == "closing" and self.time - self._since >= COUNTDOWN_S:
            return self._press(number, state)
        return []

    def press(self) -> tuple[int, float]:
        """Which exit's press moved last, and how far down it is, from 0 to 1. This is only for the
        looks of it: it drops within the last half second and goes up again after a moment."""
        number = self.open_exit
        if number is not None:
            late = self.time - self._since - COUNTDOWN_S
            return number, min(max(1 + 2 * late, 0.0), 1.0) if self.stages[number] == "closing" else 0.0
        if self._last is None:
            return 0, 0.0
        return self._last, min(max(1.8 - (self.time - self._since), 0.0), 1.0)

    def _press(self, number: int, state: State) -> list[int]:
        """The press comes down. It crushes what lies across the edge of the platform. If the rest
        is still worth enough, it is taken; else everything goes on as before."""
        middle = self.house.rooms[self.house.exits[number]].middle
        gone: list[int] = []
        for row in np.flatnonzero(self.there & ~self.in_cart):
            if np.abs(self._places[row, :2] - middle).max() < PLATFORM + max(0.5, self.house.valuables[row].kind.reach):
                corners = np.concatenate([part.mesh[0] for part in self.house.valuables[row].kind.model])
                away = Pose.of(state.poses[row]).points_out(corners)[:, :2] - middle
                under = np.abs(away).max(axis=1) < PLATFORM
                if under.any() and not under.all():
                    gone += self._lose(row, "crushed")
        inside = np.flatnonzero(self.on_platform(number))
        if self.worth[inside].sum() >= self.wants(number):
            for row in inside:
                self._tell("delivered", row, self.worth[row])
                self.there[row] = False
                gone.append(int(row))
            self.delivered += self.worth[inside].sum()
            self.stages[number], self._since, self._last = "done", self.time, number
        else:
            self.stages[number] = "active"
            self._tell("opened", note=str(number))
        if np.linalg.norm(np.maximum(np.abs(state.robot - middle) - PLATFORM, 0)) < RADIUS:
            self.health = 0.0
            self._end("crushed")
        return gone
