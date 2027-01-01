"""Untimed placement puzzle. The administrative cap only bounds a stalled policy."""
HZ = 120
LIMIT = 100 * HZ
DWELL = 30


class Puzzle:
    def __init__(self, names, off=()):
        self.names = names
        self.off = frozenset(off)
        if self.off - {"fit", "release"}:
            raise ValueError("Unknown ablation")
        self.tick = 0
        self.dwell = {name: 0 for name in names}
        self.valid = set()
        self.opened = False
        self.events = []
        self.outcome = "playing"

    @property
    def seconds(self):
        return self.tick / HZ

    def event(self, name, **info):
        self.events.append({"event": name, "seconds": round(self.seconds, 4), **info})

    def evaluate(self, readings):
        occupied = [slot for _, slot, _ in readings.values() if slot is not None]
        for name, (on_desk, slot, settled) in readings.items():
            fits = slot is not None and occupied.count(slot) == 1
            self.check(name, on_desk, fits, settled)

    def check(self, name, on_desk, fits, settled):
        valid = on_desk and (fits or "fit" in self.off) and (settled or "release" in self.off)
        self.dwell[name] = self.dwell[name] + 1 if valid else 0
        if self.dwell[name] == DWELL:
            self.valid.add(name)
            if not settled:
                self.event("credit_while_held", item=name)
            self.event("accepted", item=name, count=len(self.valid))
        elif not valid and name in self.valid:
            self.valid.remove(name)
            self.event("revoked", item=name, count=len(self.valid))

    def finish(self, submit=False):
        if self.opened and len(self.valid) == len(self.names):
            self.outcome = "complete"
        elif submit:
            self.outcome = "incomplete"
        elif self.tick >= LIMIT:
            self.outcome = "administrative_timeout"
        if self.outcome != "playing":
            self.event(self.outcome, count=len(self.valid))
