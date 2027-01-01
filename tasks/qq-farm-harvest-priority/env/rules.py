"""Game accounting. Plot ids start at zero. All times here are 10 ms ticks."""

VISIT = 1410
LIMIT = 6000


class Game:
    def __init__(self, prices, off=()):
        self.prices = list(prices)
        self.units = [5] * 5
        self.off = set(off)
        self.picked = set()
        self.delivered = set()
        self.events = []
        self.tick = 0
        self.done = False

    @property
    def score(self):
        return sum(self.prices[i] * self.units[i] for i in self.delivered)

    @property
    def completed(self):
        return len(self.delivered) == 5 and self.score >= 32 and self.tick < LIMIT

    def log(self, event, **fields):
        self.events.append(dict(t=self.tick / 100, event=event, **fields))

    def advance(self):
        self.tick += 1
        if self.tick == VISIT:
            exposed = [i for i in range(5) if i not in self.picked]
            if "visit" not in self.off:
                for i in exposed:
                    self.units[i] -= 1
            self.log("visit", exposed=exposed, units=self.units.copy())

    def check(self, i, grasped, inside, resting, free=True):
        if i not in self.picked and grasped:
            self.picked.add(i)
            self.log("harvest", plot=i, units=self.units[i])
        if i not in self.picked:
            return
        if inside and resting and (free or "release" in self.off):
            if i not in self.delivered:
                self.delivered.add(i)
                if not free:
                    self.log("unreleased_credit", plot=i)
                self.log("delivery", plot=i, score=self.score)
        elif i in self.delivered and not inside:
            self.delivered.remove(i)
            self.log("removed", plot=i, score=self.score)

    def end_tick(self):
        if self.tick >= LIMIT:
            self.log("watchdog")
            self.done = True
        elif len(self.delivered) == 5:
            self.log("success" if self.completed else "low_value", score=self.score)
            self.done = True
