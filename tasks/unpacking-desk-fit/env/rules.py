"""A desk can be rearranged. Losing support revokes a previously credited placement."""

from env.clock import HZ, Round
from env.layout import NAMES, OPEN_STROKE

DWELL = 36


class Game(Round):
    tested_rule = "fit"
    limit = 80 * HZ

    def __init__(self, scene, off=()):
        super().__init__(scene, off)
        self.dwell = {name: 0 for name in NAMES}
        self.valid = set()
        self.lifted = set()
        self.touched = False
        self.opened = False

    def display(self):
        return {
            "opened": self.opened,
            "accepted": sorted(self.valid),
            "count": len(self.valid),
            "progress": self.progress(),
        }

    def source_score(self):
        return int(self.outcome == "complete")

    def progress(self):
        return 20 * len(self.valid)

    def cover(self, stroke, force):
        self.touched = self.touched or force > 0.15
        if not self.opened and self.touched and stroke >= OPEN_STROKE:
            self.opened = True
            self.event("opened", stroke_m=round(stroke, 5))

    def lift(self, name):
        if self.opened and name not in self.lifted:
            self.lifted.add(name)
            self.event("lifted", item=name)

    def evaluate(self, readings):
        occupied = [s for _, s, _ in readings.values() if s is not None]
        for name, (inside, slot, settled) in readings.items():
            fits = slot is not None and occupied.count(slot) == 1
            valid = (
                self.opened
                and name in self.lifted
                and inside
                and (fits or "fit" in self.off)
                and (settled or "release" in self.off)
            )
            self.dwell[name] = self.dwell[name] + 1 if valid else 0
            if self.dwell[name] == DWELL:
                self.valid.add(name)
                if not settled:
                    self.event("credit_while_held", item=name)
                self.event("accepted", item=name, slot=slot, count=len(self.valid))
            elif not valid and name in self.valid:
                self.valid.remove(name)
                self.event("revoked", item=name, count=len(self.valid))
        if len(self.valid) == len(NAMES):
            self.end("complete")
