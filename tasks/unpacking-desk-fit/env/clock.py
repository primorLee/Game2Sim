"""Progress is sampled from physical events, never from a policy name."""

HZ = 240


class Round:
    limit = 60 * HZ

    def __init__(self, scene, off):
        self.scene = scene
        self.off = frozenset(off)
        if self.off - {self.tested_rule, "release"}:
            raise ValueError("Unknown diagnostic")
        self.events = []
        self.tick = 0
        self.outcome = "playing"

    @property
    def seconds(self):
        return self.tick / HZ

    def event(self, name, **details):
        self.events.append({"event": name, "seconds": round(self.seconds, 4), **details})

    def end(self, outcome):
        if self.outcome == "playing":
            self.outcome = outcome
            self.event(outcome, progress=self.progress())
