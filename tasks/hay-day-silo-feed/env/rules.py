"""Silo balances are crop units. The score counts admitted orders, not bags."""

HZ = 400
LIMIT = 120 * HZ
CAPACITY = 4


class Game:
    def __init__(self, preload, crops, off=()):
        self.off = set(off)
        self.crops = crops
        self.wheat = 2 * (preload == "W")
        self.corn = 2 * (preload == "C")
        self.queued = 0
        self.admitted = set()
        self.events = []
        self.tick = 0
        self.end = ""
        self.log("initial", preload=preload)

    @property
    def ready(self):
        return self.wheat >= 2 and self.corn >= 1

    @property
    def blocked(self):
        return "capacity" not in self.off and self.wheat + self.corn + 2 > CAPACITY

    def log(self, event, **fields):
        self.events.append(
            dict(
                t=self.tick / HZ,
                event=event,
                wheat=self.wheat,
                corn=self.corn,
                queued=self.queued,
                **fields,
            )
        )

    def finish(self, reason):
        if not self.end:
            self.end = reason
            self.log(reason)

    def receive(self, idx, released):
        if type(idx) is not int or not 0 <= idx < len(self.crops):
            raise ValueError("Unknown crop slot")
        if self.end or idx in self.admitted or self.blocked:
            return False
        if not released:
            if "release" not in self.off:
                return False
            self.log("unreleased_credit", slot=idx)
        self.admitted.add(idx)
        crop = self.crops[idx]
        self.wheat += 2 * (crop == "W")
        self.corn += 2 * (crop == "C")
        self.log("admit", slot=idx, crop=crop)
        if self.blocked and not self.ready:
            self.finish("silo_deadlock")
        return True

    def press(self):
        if self.end:
            return
        if not self.ready:
            self.log("no_recipe")
            return
        self.wheat -= 2
        self.corn -= 1
        self.queued += 1
        self.log("enqueue")
        if self.queued == 4:
            self.finish("success")
        elif self.blocked and not self.ready:
            self.finish("silo_deadlock")
