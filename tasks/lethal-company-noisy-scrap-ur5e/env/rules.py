"""Pure event rules. Time is measured on the simulation clock."""

from math import dist, isfinite

RULES = {
    "hearing": "The patrol investigates a rattle within range.",
    "manifest": "Count only distinct items currently at rest aboard.",
    "departure": "The ship leaves at the end of the return window.",
}
REQUIRED = frozenset(range(5))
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
        self.completed = self.timed_out = self.over = False
        self.events = []

    @property
    def score(self):
        return self.deposits if "manifest" in self.off else len(self.aboard)

    def tell(self, event, **facts):
        self.events.append(
            dict(t=round(self.seconds, 3), event=event, score=self.score, **facts)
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
            self.tell("loaded", item=item)
            if self.score > len(self.aboard):
                self.tell("duplicate_credit", item=item)
        else:
            self.aboard.remove(item)
            self.tell("removed", item=item)

    def step(self, seconds, *, contact=False, pulled=False, robot_aboard=False):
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
        elif pulled and not self.sealed:
            reason = "door_open"
        elif pulled:
            self.completed = robot_aboard and self.score >= len(REQUIRED)
            reason = "departed" if self.completed else "incomplete_departure"
        else:
            return
        self.over = True
        self.tell(reason, manifest=sorted(self.aboard), robot_aboard=bool(robot_aboard))
