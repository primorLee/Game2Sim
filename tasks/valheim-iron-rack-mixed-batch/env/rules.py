"""Independent heat clocks. A tick is one 10 ms control interval."""

RULES = {
    "burn": "A cooked portion left on the grate becomes coal.",
    "cooked_only": "Raw items do not count on the serving tray.",
}
NUMBERS = {
    "boar": (25, 25, "s", "https://valheimcheats.com/item/rawmeat"),
    "lox": (60, 60, "s", "https://valheimcheats.com/item/loxmeat"),
    "boar_coal": (50, 50, "s", "https://valheimcheats.com/item/rawmeat"),
    "lox_coal": (120, 120, "s", "https://valheimcheats.com/item/loxmeat"),
    "deadline": (None, 300, "s", "benchmark limit"),
}
IDS = ("boar", "lox", "boar2", "lox2", "lox3")
COOK = tuple(NUMBERS[n.rstrip("23")][1] * 100 for n in IDS)
BURN = tuple(NUMBERS[n.rstrip("23") + "_coal"][1] * 100 for n in IDS)


def exclusive_slots(slots):
    """Count no heat for a contested bay until the conflict clears."""
    return [k if k is not None and slots.count(k) == 1 else None for k in slots]


class Game:
    def __init__(self, off=()):
        if set(off) - set(RULES):
            raise ValueError(off)
        self.burn = "burn" not in off
        self.cooked_only = "cooked_only" not in off
        self.ticks = 0
        self.heat = [0] * 5
        self.settled = [0] * 5
        self.events = []
        self.carried = set()
        self.credited = set()
        self.on_rack = set()

    @property
    def score(self):
        return sum(
            self.acceptable(i) and self.settled[i] >= 40 and i in self.carried
            for i in range(5)
        )

    def acceptable(self, i):
        # The raw-food exception is used only by the shortcut diagnostic.
        return self.edible(i) or (not self.cooked_only and self.heat[i] < COOK[i])

    def edible(self, i):
        return self.heat[i] >= COOK[i] and (not self.burn or self.heat[i] < BURN[i])

    def tell(self, event, i=None, **kw):
        if i is not None:
            kw.update(item=IDS[i], heated=self.heat[i] / 100)
        self.events.append(
            dict(t=self.ticks / 100, event=event, score=self.score, **kw)
        )

    def sample(self, i, slot, tray, held):
        if held and i not in self.carried:
            self.carried.add(i)
            self.tell("carried", i)
        if slot is not None:
            if i not in self.on_rack:
                self.on_rack.add(i)
                self.tell("rack", i, bay=slot)
            self.heat[i] += 1
            if self.heat[i] == COOK[i]:
                self.tell("cooked", i)
            if self.burn and self.heat[i] == BURN[i]:
                self.tell("coal", i)
        elif i in self.on_rack:
            self.on_rack.remove(i)
            self.tell("off_rack", i)
        self.settled[i] = self.settled[i] + 1 if tray else 0
        if (
            self.settled[i] == 40
            and self.acceptable(i)
            and i in self.carried
            and i not in self.credited
        ):
            self.credited.add(i)
            self.tell("delivered", i)
