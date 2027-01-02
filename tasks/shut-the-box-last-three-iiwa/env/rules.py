"""Two-dice, residual-sum variant. No simulator state or controller imports."""

from itertools import combinations
from random import Random

TILES = tuple(range(1, 10))


def legal(available, total):
    for size in range(1, len(available) + 1):
        for subset in combinations(sorted(available), size):
            if sum(subset) == total:
                yield subset


def schedule(seed):
    rng = Random(seed)
    opening = [3, 3, 6, 7, 8]
    rng.shuffle(opening)
    tail = [4, 5]
    rng.shuffle(tail)
    result = []
    for n in opening + [9] + tail + [9]:
        a = rng.randint(max(1, n - 6), min(6, n - 1))
        result.append((a, n - a))
    return result


class Game:
    def __init__(self, off=()):
        self.off = set(off)
        self.open = set(TILES)
        self.events = []
        self.roll = None
        self.last = None
        self.over = self.completed = self.timed_out = False
        self.seconds = 0.0

    @property
    def penalty(self):
        return sum(self.open)

    def note(self, event, **info):
        self.events.append(
            dict(t=round(self.seconds, 3), event=event, penalty=self.penalty, **info)
        )

    def stop(self, event, **info):
        if not self.over:
            self.over = True
            self.completed = event == "shut"
            self.timed_out = event == "watchdog"
            self.note(event, **info)

    def reveal(self, faces):
        if self.over:
            return
        if self.roll is not None:
            return self.stop("unrequested_roll")
        if len(faces) != 2 or any(x not in range(1, 7) for x in faces):
            raise ValueError(faces)
        self.last = faces
        self.roll = sum(faces)
        self.note("roll", dice=faces, total=self.roll)
        if not any(legal(self.open, self.roll)):
            if "stop_on_miss" not in self.off:
                return self.stop("no_move", left=sorted(self.open))
            self.note("miss_ignored")
            self.roll = None

    def close(self, numbers):
        if self.over:
            return
        if (
            not numbers
            or len(set(numbers)) != len(numbers)
            or not set(numbers) <= self.open
        ):
            return self.stop("not_open")
        if self.roll is None or (
            sum(numbers) != self.roll and "exact_sum" not in self.off
        ):
            return self.stop("wrong_sum", asked=self.roll, banked=sum(numbers))
        self.open.difference_update(numbers)
        self.note("close", tiles=list(numbers), total=self.roll)
        self.roll = None
        if not self.open:
            self.stop("shut")
