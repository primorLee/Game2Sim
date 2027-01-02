"""Two card transactions. Use integer cents throughout, including the receipt."""
NUMBERS = {
    "points": (5, 5, "Store Points per payment", "source: RULES.md"),
    "tolerance": (0, 0, "cent", "source: card terminal, see RULES.md"),
    "orders": (None, 2, "customers", "own choice: exercise one reset"),
    "units": (None, 3, "cartons per customer", "own choice: six scans"),
    "watchdog": (None, 120, "s", "own choice: bound idle policies"),
}
RULES = {
    "exact_amount": "Reject payment unless the current receipt matches to the cent.",
    "scan_each": "Every item in the current purchase needs its own scan.",
}


class Game:
    def __init__(self, prices, off=()):
        self.off = set(off)
        if self.off - RULES.keys():
            raise ValueError("Unknown rule")
        self.prices = tuple(prices)
        if len(self.prices) != 6 or any(type(p) is not int or p <= 0 for p in prices):
            raise ValueError("Expected six positive prices in cents")
        self.seconds = 0.
        self.revenue = self.score = self.order = 0
        self.entry = ""
        self.scans, self.packed = set(), set()
        self.completed = self.timed_out = self.over = False
        self.events = []

    @property
    def basket(self):
        return set(range(3 * self.order, 3 * self.order + 3)) if not self.completed else set()

    @property
    def subtotal(self):
        return sum(self.prices[i] for i in self.scans)

    @property
    def progress(self):
        return 12.5 * sum(e["event"] in ("scan", "paid") for e in self.events)

    def tell(self, event, **facts):
        self.events.append(dict(t=round(self.seconds, 3), event=event, score=self.score,
                                customer=self.order + 1, revenue=self.revenue, **facts))

    def happen(self, event, **facts):
        if self.over:
            return
        if event == "scan":
            i = facts["item"]
            if i not in self.basket:
                self.tell("wrong_basket", item=i)
            elif i in self.scans:
                self.tell("duplicate_scan", item=i)
            else:
                self.scans.add(i)
                self.tell("scan", item=i, cents=self.prices[i], subtotal=self.subtotal)
        elif event in ("pack", "unpack"):
            (self.packed.add if event == "pack" else self.packed.discard)(facts["item"])
            self.tell(event, **facts)
        elif event == "press":
            key = facts["key"]
            if key == "C":
                self.entry = ""
            elif key.isdigit() and len(self.entry) < 5:
                self.entry += key
            self.tell(event, key=key, entry=self.entry)
            if key == "OK":
                self._submit()
        elif event == "stop":
            self.tell("policy_stopped", reason="Policy ended with an unpaid purchase")
            self.over = True
        else:
            self.tell(event, **facts)

    def _submit(self):
        due = sum(self.prices[i] for i in self.basket)
        if "scan_each" not in self.off and self.scans != self.basket:
            self.tell("missing_scan", items=sorted(self.basket - self.scans))
        elif not self.basket <= self.packed:
            self.tell("missing_goods", items=sorted(self.basket - self.packed))
        elif not self.entry or ("exact_amount" not in self.off and int(self.entry) != due):
            self.tell("amount_rejected", expected=due, entered=self.entry)
        else:
            # The counterfactual books the face value, never the attempted overcharge.
            self.revenue += due
            self.score += NUMBERS["points"][1]
            self.tell("paid", cents=due, entered=self.entry)
            self.order += 1
            self.scans.clear()
            self.entry = ""
            self.completed = self.over = self.order == NUMBERS["orders"][1]
            return
        self.entry = ""  # a fresh entry can be made without scanning everything again

    def tick(self, dt):
        if self.over:
            return
        self.seconds += dt
        if self.seconds + 1e-8 >= NUMBERS["watchdog"][1]:
            self.timed_out = self.over = True
            self.tell("benchmark_timeout", reason="120 s simulator watchdog")
