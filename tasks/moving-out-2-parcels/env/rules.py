"""Scoring, time budget and revocable unloading credit."""

HZ = 240
BAY = (1.18, 1.84, -0.83, 0.83)
DEADLINE_S = 185
ADMIN_LIMIT_S = 335


class Game:
    def __init__(self, scene, off=()):
        self.scene = scene
        self.off = frozenset(off)
        if self.off - {"delivery", "deadline"}:
            raise ValueError("Unknown diagnostic")
        self.lifted = set()
        self.delivered = set()
        self.tick = 0
        self.outcome = "playing"
        self.events = []
        self.limit = ADMIN_LIMIT_S * HZ

    @property
    def seconds(self):
        return self.tick / HZ

    def event(self, name, **details):
        self.events.append({"event": name, "seconds": round(self.seconds, 4), **details})

    def display(self):
        return {
            "delivered": len(self.delivered),
            "goal": len(self.scene),
            "remaining_s": round(
                max(0, (ADMIN_LIMIT_S if "deadline" in self.off else DEADLINE_S) - self.seconds), 2
            ),
        }

    def source_score(self):
        return len(self.delivered)

    def progress(self):
        return 100 * len(self.delivered) / len(self.scene)

    def lift(self, name):
        if name not in self.lifted:
            self.event("two_finger_lift", parcel=name)
            self.lifted.add(name)

    def delivery(self, name, change, resting):
        if change == "delivered":
            if name not in self.lifted:
                return
            if not resting:
                self.event("unreleased_credit", parcel=name)
            self.delivered.add(name)
        else:
            self.delivered.discard(name)
        self.event(change, parcel=name, score=self.source_score())

    def end(self, outcome):
        if self.outcome == "playing":
            self.outcome = outcome
            self.event(outcome, score=self.source_score())

    def finish_step(self):
        if len(self.delivered) == len(self.scene):
            self.end("complete")
        elif "deadline" not in self.off and self.tick >= DEADLINE_S * HZ:
            self.end("deadline")
        elif self.tick >= self.limit:
            self.end("administrative_timeout")
