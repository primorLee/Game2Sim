"""Contact, geometry and elapsed-time evidence only. The plan name is never consulted."""

from .layout import fits


class Rules:
    def __init__(self, kind, start, off=()):
        self.kind = kind
        self.card = start
        self.off = set(off)
        self.events = []
        self.tick = 0
        self.flags = set()
        self.lifted = set()
        self.credit = {}
        self.stable = {}
        self.end = "playing"
        self.gears = 0
        self.fired = False
        self.smelt = {}
        self.ready = 0
        self.output = 0
        self.belts = 0
        self.down = set()
        self.drive_start = {}

    def event(self, what, **fields):
        self.events.append(dict(t=round(self.tick / 100, 2), event=what, **fields))

    def finish(self, end):
        self.end = end
        self.event(end, score=self.score())

    def score(self):
        if self.kind == "bench":
            return int(self.end == "complete")
        if self.kind == "plant":
            return self.belts
        return len(self.credit)

    def progress(self):
        if self.kind == "bench":
            return 20 * (
                int("pull" in self.flags)
                + int(0 in self.lifted)
                + len(self.credit)
                + self.score()
            )
        if self.kind == "plant":
            return round(
                100
                * (self.plates_made() + int(self.gears > 0) + int(self.belts == 2))
                / 6,
                4,
            )
        return 20 * len(self.credit)

    def plates_made(self):
        return sum(t <= self.tick for t in self.smelt.values())

    def flags_ready(self):
        return {"pull", "push"} <= self.flags and (
            self.kind in ("bench", "plant") or "press" in self.flags
        )

    def mechanism(self, key):
        if key not in self.flags:
            self.flags.add(key)
            self.event(key)

    def button(self, key):
        self.event("stroke", key=key)
        if self.kind in ("study", "warehouse"):
            if "push" not in self.flags:
                self.mechanism("press")
        elif self.kind == "bench":
            new = self.credit.get(1)
            passed = (
                self.flags_ready()
                and self.credit.get(0) == 0
                and new in (1, 2)
                and (new == self.card["good"] or "capacity" in self.off)
            )
            self.finish("complete" if passed else "failed_post")
        elif self.flags_ready() and self.tick >= self.ready and not self.fired:
            stock = self.plates_made() - 2 * self.gears
            if key == "press" and stock >= 2:
                self.gears += 1
                self.ready = self.tick + 50
                self.event("mill", gears=self.gears, plates=stock - 2)
            elif (
                key == "assemble"
                and self.gears
                and (stock >= 1 or "plate_cost" in self.off)
            ):
                self.fired = True
                self.ready = self.tick + 50
                self.event(
                    "issue_pair", plates=stock - int("plate_cost" not in self.off)
                )

    def register(self, i, j):
        if i not in self.lifted or not self.flags_ready():
            return False
        if self.kind == "study":
            return "fit" in self.off or fits(i, j)
        if self.kind == "bench":
            return (j == 0) == (i == 0)
        if self.kind == "warehouse":
            return self.drive_start.get(i) is True
        return True

    def settle(self, placed):
        self.stable = {k: self.stable.get(k, 0) + 1 for k in placed}
        new = {}
        for (i, j), n in self.stable.items():
            if n >= 8 and j not in new and self.register(i, j):
                new[j] = i
                if self.credit.get(j) != i:
                    self.event("seated", item=i, bay=j)
                if self.kind == "plant" and i not in self.smelt:
                    self.smelt[i] = self.tick + 320
                    self.event("smelt", item=i, due=self.tick + 320)
        for j, i in self.credit.items():
            if new.get(j) != i:
                self.event("removed", item=i, bay=j)
        self.credit = new
        if len(new) == 5:
            self.finish("complete")

    def timeout(self):
        if self.end != "playing":
            return
        if (
            self.kind == "warehouse"
            and self.tick >= 7800
            and "deadline" not in self.off
        ):
            self.finish("deadline")
        elif self.tick >= 16000:
            self.finish("administrative_timeout")
