"""Simulator-independent, discrete-time objective and diagnostic ablations."""

from .layout import DT, ITEMS

DEADLINE = 105.0
LIMIT = 175.0
DWELL = round(0.250 / DT)


class Game:
    def __init__(self, rules_off=()):
        self.off = set(rules_off)
        if self.off - {"deadline", "delivery"}:
            raise ValueError(self.off)
        self.start = {}
        self.credit = set()
        self.entered = set()
        self.events = []
        self.completed = self.timed_out = False
        self.k = 0

    @property
    def over(self):
        return self.completed or self.timed_out

    def event(self, name, **data):
        self.events.append(dict(t=round(self.k * DT, 3), event=name, **data))

    def tick(self, k, inside, eligible):
        """Receive sets of items at this tick. Entry alone earns nothing in a scored trial."""
        if self.over:
            raise RuntimeError("cannot step a finished trial")
        self.k = k
        for item in ITEMS:
            if item in inside and item not in self.entered:
                self.event("entered", item=item)
                self.entered.add(item)
            if item in eligible and item in inside:
                self.start.setdefault(item, k)
            else:
                self.start.pop(item, None)
            valid = item in self.start and k - self.start[item] >= DWELL
            award = item in self.entered if "delivery" in self.off else valid
            if award and item not in self.credit:
                if not valid:
                    self.event("invalid_credit", item=item)
                self.credit.add(item)
                self.event("credit", item=item)
            elif not award and item in self.credit:
                self.credit.remove(item)
                self.event("revoke", item=item)
        if len(self.credit) == len(ITEMS):
            self.completed = True
            self.event("complete")
        elif "deadline" not in self.off and k >= round(DEADLINE / DT):
            self.timed_out = True
            self.event("deadline", missing=sorted(set(ITEMS) - self.credit))
        elif k >= round(LIMIT / DT):
            self.timed_out = True
            self.event("administrative_cap", missing=sorted(set(ITEMS) - self.credit))

    def result(self):
        return {
            "completed": self.completed,
            "timed_out": self.timed_out,
            "seconds": round(self.k * DT, 3),
            "source_score": int(self.completed),
            "benchmark_score": 100 * len(self.credit) / len(ITEMS),
            "events": self.events,
        }
