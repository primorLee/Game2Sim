"""Pure event rules. Time is measured on the simulation clock."""

from math import dist, isfinite

RULES = {
    "hearing": "The patrol investigates a rattle within range.",
    "manifest": "Require all five distinct items for the interlock and departure.",
    "departure": "The ship leaves at the end of the return window.",
}
# Face values for the five original parts in rack order. The twins have equal value.
VALUES = (30, 60, 36, 57, 57)
REQUIRED = frozenset(range(len(VALUES)))
RANGE = 2.25
DEADLINE = 134.0
WATCHDOG = 300.0


class Game:
    def __init__(self, off=()):
        self.off = frozenset(off)
        if not self.off <= RULES.keys():
            raise ValueError(f"unknown rule {self.off - RULES.keys()}")
        self.time_limit = WATCHDOG if "departure" in self.off else DEADLINE
        self.seconds = 0.0
        self.aboard = set()
        self.deposits = 0
        self.sealed = False
        self.lost = False
        self.completed = self.timed_out = self.over = False
        self.events = []

    @property
    def full(self):
        if "manifest" in self.off:
            return self.deposits >= len(REQUIRED)
        return self.aboard == REQUIRED

    @property
    def score(self):
        """Retained scrap value. Even the broken interlock cannot duplicate an item."""
        return 0 if self.lost else sum(VALUES[i] for i in self.aboard)

    @property
    def benchmark(self):
        return round(80 * self.score / sum(VALUES) + 20 * int(self.completed), 4)

    def tell(self, event, **facts):
        self.events.append(
            dict(
                t=round(self.seconds, 3),
                event=event,
                score=self.score,
                cargo=len(self.aboard),
                **facts,
            )
        )

    def heard(self, patrol, source):
        return (
            "hearing" not in self.off
            and source is not None
            and dist(patrol, source) <= RANGE
        )

    def cargo(self, item, aboard):
        if item not in REQUIRED:
            raise ValueError(item)
        if self.over or (item in self.aboard) == aboard:
            return
        if aboard:
            self.aboard.add(item)
            self.deposits += 1
            self.tell("loaded", item=item, value=VALUES[item])
            if "manifest" in self.off and self.deposits > len(self.aboard):
                self.tell("duplicate_credit", item=item)
        else:
            self.aboard.remove(item)
            self.tell("removed", item=item, value=VALUES[item])

    def step(self, seconds, *, contact=False, pushed=False, robot_aboard=False):
        if self.over:
            return
        if not isfinite(seconds) or seconds < self.seconds:
            raise ValueError("invalid simulation clock")
        self.seconds = seconds
        if contact:
            reason = "captured"
        elif seconds >= self.time_limit:
            self.timed_out = True
            reason = (
                "watchdog_timeout" if "departure" in self.off else "departure_timeout"
            )
        elif pushed and not self.sealed:
            reason = "door_open"
        elif pushed:
            self.completed = robot_aboard and self.full
            reason = "departed" if self.completed else "incomplete_departure"
        else:
            return
        # Keep the physical manifest available for audit after a solo loss.
        before = self.score
        self.lost = reason == "captured" or (
            reason in ("departure_timeout", "incomplete_departure") and not robot_aboard
        )
        self.over = True
        self.tell(
            reason,
            manifest=sorted(self.aboard),
            robot_aboard=bool(robot_aboard),
            lost_value=before - self.score,
            benchmark=self.benchmark,
        )
