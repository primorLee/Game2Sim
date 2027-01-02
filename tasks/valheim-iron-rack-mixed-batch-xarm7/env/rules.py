"""Discrete exposure clocks. Every state transition uses measured contact."""

from .layout import PORTIONS

RULES = {
    "burn": "A cooked cut left over the fire turns to coal at twice its cooking time.",
    "food_only": "Only edible portions count towards the serving goal.",
}
RECIPES = {"B": (2500, 5000), "L": (6000, 12000)}
NUMBERS = {
    "boar": (25, 25, "s", "https://valheimcheats.com/item/rawmeat"),
    "boar_coal": (50, 50, "s", "https://valheimcheats.com/item/rawmeat"),
    "lox": (60, 60, "s", "https://valheimcheats.com/item/loxmeat"),
    "lox_coal": (120, 120, "s", "https://valheimcheats.com/item/loxmeat"),
    "bays": (5, 5, "slots", "https://valheimdb.com/building/iron-cooking-station"),
    "limit": (None, 360, "s", "stall guard for this order"),
}
LIMIT = 36000
STABLE = 40


class Game:
    limit = LIMIT

    def __init__(self, off=()):
        if set(off) - set(RULES):
            raise ValueError(off)
        self.burn = "burn" not in off
        self.food_only = "food_only" not in off
        self.events = []
        self.ticks = 0
        self.over = self.completed = self.timed_out = False
        self.reason = ""
        self.ready = False
        self.fire = False
        self.heat = dict.fromkeys(PORTIONS, 0)
        self.state = dict.fromkeys(PORTIONS, "raw")
        self.active = {}
        self.lifted = set()
        self.on_tray = set()
        self.served = set()

    @property
    def score(self):
        return len(self.served)

    @property
    def benchmark(self):
        return 20 * (self.score if self.food_only else len(self.on_tray))

    def tell(self, event, **kw):
        self.events.append(dict(t=self.ticks / 100, event=event, score=self.score, **kw))

    def end(self, reason):
        if self.over:
            return
        self.over = True
        self.reason = reason
        self.completed = reason == "complete"
        self.timed_out = reason == "timeout"
        self.tell(
            reason,
            on_tray=sorted(self.on_tray),
            served=sorted(self.served),
            exposure=self.heat.copy(),
            state=self.state.copy(),
        )

    def carry(self, name):
        if name not in self.lifted:
            self.lifted.add(name)
            self.tell("carried", item=name)

    def stoke(self, at_feed, opened, stroke):
        eligible = at_feed and opened and "wood" in self.lifted
        if eligible and not self.ready:
            self.tell("fuel")
        self.ready = eligible
        if stroke:
            if self.ready and not self.fire:
                self.fire = True
                self.tell("lit")
            elif not self.fire:
                self.tell("empty_hearth")

    def tick(self, contacts):
        # Even an unhandled cut can burn. Exclusive contact with a single hot bay
        # determines its clock, independently of the order and the reference path.
        busy = {}
        for name, bay in contacts.items():
            if name not in self.heat or bay not in range(5):
                raise ValueError((name, bay))
            busy[bay] = busy.get(bay, 0) + 1
        now = {n: i for n, i in contacts.items() if self.fire and busy[i] == 1}
        for n in PORTIONS:
            before = self.active.get(n)
            after = now.get(n)
            if before != after:
                if before is not None:
                    self.tell(
                        "off_heat",
                        item=n,
                        bay=before,
                        exposure=self.heat[n],
                        stage=self.state[n],
                    )
                if after is not None:
                    self.tell("on_heat", item=n, bay=after, exposure=self.heat[n])
            if after is None or self.state[n] == "coal":
                continue
            self.heat[n] += 1
            cook, burn = RECIPES[n[0]]
            if self.heat[n] == cook:
                self.state[n] = "cooked"
                self.tell("cooked", item=n, bay=after, exposure=cook)
            if self.burn and self.heat[n] == burn:
                self.state[n] = "coal"
                self.tell("burn", item=n, bay=after, exposure=burn)
        self.active = now

    def plate(self, settled, clear):
        if self.over:
            return
        valid = set(settled) & self.lifted & set(PORTIONS)
        arrived = valid - self.on_tray
        removed = self.on_tray - valid
        self.on_tray = valid
        for name in sorted(removed):
            self.served.discard(name)
            self.tell("removed", item=name)
        for name in sorted(arrived):
            if self.state[name] == "cooked":
                self.served.add(name)
            self.tell(
                "plated",
                item=name,
                stage=self.state[name],
                exposure=self.heat[name],
                points=self.benchmark,
            )
        if clear and len(valid) == 5 and self.fire:
            self.end(
                "complete"
                if self.benchmark == 100
                else "coal"
                if "coal" in self.state.values()
                else "shortcut"
            )
