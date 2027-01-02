"""What lives in the house: the rules of whatever does more than stand around.

A peril acts before every control step, by pushing bodies that physics then moves, and judges after
it. What it does to a thing or to the robot goes through the rules of the game, as every bump does.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, NamedTuple

import numpy as np

from haul.house import Loose, pits
from haul.shapes import Box

if TYPE_CHECKING:
    from haul.env import Haul

# Our own: how far away things can be heard, in metres.
LOUD = {"light": 4.0, "medium": 8.0, "heavy": 12.0, "broken": 15.0, "crushed": 12.0, "delivered": 12.0}
WHEELS = 3.0  # and the robot when it drives
DRIVES = 0.12  # m/s; slower than this it makes no noise


class Noise(NamedTuple):
    at: np.ndarray  # x and y in the house
    far: float  # metres within which it can be heard
    what: str


class Mark(NamedTuple):
    """A line on the map of a film, such as a beam or a rail."""

    points: Sequence[Sequence[float]]  # x and y in the house
    colour: tuple[int, int, int]
    wide: float = 0.10  # metres


class Sign(NamedTuple):
    """What a film says about a peril in one moment."""

    words: str  # in capitals, such as STRIKES
    mood: str  # calm, wary, coming, strikes or out. It gives the colour
    at: tuple[float, float] | None = None  # where it is, if the film shall say how far away


class Peril:
    """`name` is unique in a house. The record of a game keeps under it what `now` tells, which is
    all that is needed to show the peril again."""

    name = "peril"
    rule = ""  # the one of haul.places.can_be_off that makes it count
    without = "DOES NOTHING"  # what a film says about it while that rule is off

    def loose(self) -> list[Loose]:
        """Bodies of its own."""
        return []

    def draw(self, world) -> None:
        """Add what is only seen, once, before the game."""

    def begin(self, env: Haul) -> None:
        """The game starts."""

    def act(self, env: Haul, seconds: float) -> None:
        """Before every control step."""

    def judge(self, env: Haul, seconds: float) -> list[int]:
        """After every control step. Returns the valuables that are gone from now on."""
        return []

    def now(self) -> dict[str, Any]:
        """Numbers that say how it looks."""
        return {}

    def dress(self, world, now: Mapping[str, Any]) -> None:
        """Make it look as it did when `now` told this."""

    def marks(self, now: Mapping[str, Any]) -> list[Mark]:
        """What belongs on the map of a film, besides its bodies."""
        return []

    def sign(self, now: Mapping[str, Any]) -> Sign | None:
        """What a film says about it, in the corner of the big picture."""
        return None


class Pits(Peril):
    """The robot falls when the middle of its base gets over a hole in the floor."""

    name = "pits"

    def begin(self, env):
        self._holes = pits(env.house)

    def judge(self, env, seconds):
        x, y = env.robot[:2]
        for low, high, lava in self._holes:
            if low[0] < x < high[0] and low[1] < y < high[1]:
                env.game.end("fell", "lava" if lava else "pit")
        return []


class LightsOut(Peril):
    """As in the original the lights go out when the last extraction is done."""

    name = "lights"

    def begin(self, env):
        self.out = False

    def judge(self, env, seconds):
        if env.game.all_done and not self.out:
            self.out = True
            env.game.tell("dark")
        return []

    def now(self):
        return {"out": self.out}

    def dress(self, world, now):
        world.light(not now["out"])


class Sight:
    """Tells whether anything solid is between two points in the house."""

    def __init__(self, boxes: Iterable[Box]):
        boxes = list(boxes)
        self._half = np.array([b.half for b in boxes], dtype=float).reshape(-1, 3)
        self._at = np.array([b.center for b in boxes], dtype=float).reshape(-1, 3)
        yaws = np.array([b.yaw for b in boxes], dtype=float)
        self._cos, self._sin = np.cos(yaws), np.sin(yaws)

    def free(self, start, end) -> bool:
        if not len(self._half):
            return True
        start, way = np.asarray(start, dtype=float), np.subtract(end, start).astype(float)
        off = start - self._at
        a = np.column_stack([self._cos * off[:, 0] + self._sin * off[:, 1], self._cos * off[:, 1] - self._sin * off[:, 0], off[:, 2]])
        d = np.column_stack([self._cos * way[0] + self._sin * way[1], self._cos * way[1] - self._sin * way[0], np.full(len(off), way[2])])
        d = np.where(np.abs(d) < 1e-9, 1e-9, d)
        one, two = (-self._half - a) / d, (self._half - a) / d
        first, last = np.minimum(one, two).max(axis=1), np.maximum(one, two).min(axis=1)
        return not bool(np.any((first <= last) & (last > 0) & (first < 1)))


def noises_of(events, places: np.ndarray) -> list[Noise]:
    """What can be heard of what has just happened. `places` are those of the valuables."""
    found = []
    for e in events:
        far = LOUD.get(e.note if e.what == "bump" else e.what)
        if far and e.row >= 0:
            found.append(Noise(np.array(places[e.row][:2]), far, e.what))
    return found


def turned_to(place, other) -> float:
    """The direction from one place to another."""
    return math.atan2(other[1] - place[1], other[0] - place[0])
