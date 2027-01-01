"""Scoring and termination independent of the physics engine."""
HZ = 120
BAY = (1.18, 1.84, -0.83, 0.83)
DEADLINE_S = 60
ADMIN_LIMIT_S = 150


class Game:
    def __init__(self, count, hz, rules_off):
        self.count = count
        self.hz = hz
        self.rules_off = set(rules_off)
        self.delivered = set()
        self.completed = False
        self.timed_out = False
        self.events = []
        self.tick = 0

    @property
    def seconds(self):
        return self.tick / self.hz

    @property
    def over(self):
        return self.completed or self.timed_out

    def event(self, name, **details):
        self.events.append({"event": name, "seconds": round(self.seconds, 4), **details})

    def delivery(self, change, parcel):
        if change == "delivered":
            self.delivered.add(parcel)
        else:
            self.delivered.discard(parcel)
        self.event(change, parcel=parcel, score=len(self.delivered))

    def finish_step(self):
        if len(self.delivered) == self.count:
            self.completed = True
            self.event("completed")
        elif "deadline" not in self.rules_off and self.tick >= DEADLINE_S * self.hz:
            self.timed_out = True
            self.event("deadline")
        elif self.tick >= ADMIN_LIMIT_S * self.hz:
            self.timed_out = True
            self.event("administrative_timeout")
