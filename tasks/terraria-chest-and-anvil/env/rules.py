"""Recipe ledger. Only accepted material identities can advance it."""

from .layout import BARS, INGOTS, ORE, PRODUCTS, WOOD

RULES = {
    "uniform_anvil": "The five anvil bars must all have the same metal.",
    "distinct_bars": "All five anvil bars must be different bodies on the bench at once.",
}
NUMBERS = {
    "smelt": (3, 3, "pieces", "https://terraria.wiki.gg/wiki/Iron_Ore"),
    "chest_wood": (8, 8, "wood", "https://terraria.wiki.gg/wiki/Generic_furniture"),
    "chest_metal": (
        2,
        2,
        "bars",
        "https://terraria.wiki.gg/wiki/Alternative_crafting_ingredients",
    ),
    "anvil": (5, 5, "bars", "https://terraria.wiki.gg/wiki/Iron_Anvil"),
    "limit": (None, 360, "s", "benchmark stall limit"),
}
STABLE = 40
LIMIT = 36000


class Game:
    def __init__(self, off=()):
        if set(off) - set(RULES):
            raise ValueError(off)
        self.uniform = "uniform_anvil" not in off
        self.distinct = "distinct_bars" not in off
        self.staged = set()
        self.placements = []
        self.ticks = 0
        self.live = set(ORE + WOOD + ("Fe1", "Fe2", "Pb1", "Pb2"))
        self.lifted = set()
        self.consumed = set()
        self.outputs = []
        self.delivered = set()
        self.events = []
        self.over = self.completed = self.timed_out = False
        self.reason = ""
        self.chest_metals = ()
        self.anvil_metals = ()

    @property
    def score(self):
        return len(self.outputs)

    @property
    def benchmark(self):
        # Delivery is the last step for each of the two durable items.
        return 20 * (min(3, self.score) + len(self.delivered))

    def tell(self, event, **data):
        self.events.append(
            {"t": self.ticks / 100, "event": event, "score": self.score, **data}
        )

    def end(self, reason):
        if not self.over:
            self.reason = reason
            self.over = True
            self.completed = reason == "complete"
            self.timed_out = reason == "timeout"
            self.tell(
                reason, outputs=list(self.outputs), on_output=sorted(self.delivered)
            )

    def tick(self):
        if self.ticks >= LIMIT:
            self.end("timeout")

    def carry(self, name):
        if name in self.live and name not in self.lifted:
            self.lifted.add(name)
            self.tell("carried", item=name)

    def craft(self, kind, inputs, result):
        if (
            not inputs <= self.live
            or not inputs <= self.lifted
            or result in self.outputs
        ):
            raise ValueError("reused, absent or unhandled ingredient")
        self.live -= inputs
        self.consumed |= inputs
        self.live.add(result)
        self.outputs.append(result)
        self.tell(kind, inputs=sorted(inputs), product=result)
        return (inputs, result)

    def evaluate(self, desk, forge, output, clear):
        """Accept sets of independently settled identities. A recipe is atomic."""
        if self.over:
            return
        present = self.live & self.lifted
        self.delivered = set(output) & present & set(PRODUCTS)
        if clear and self.delivered == set(PRODUCTS):
            self.end("complete")
            return
        ready = set(desk) & present
        if self.score == 4:
            self.staged.intersection_update(ready)
        if not clear:
            return
        if self.score < 3:
            carriers = ready & set(forge) & set(ORE)
            if len(carriers) == 1 and len(set(desk)) == 1:
                name = next(iter(carriers))
                return self.craft("smelt", {name}, INGOTS[name])
        elif self.score == 3:
            bars = ready & set(BARS)
            if len(bars) == 2 and set(WOOD) <= ready and len(set(desk)) == 4:
                self.chest_metals = tuple(sorted(n[:2] for n in bars))
                return self.craft("chest", set(WOOD) | bars, "chest")
        elif self.score == 4:
            bars = ready & set(BARS)
            for name in sorted(bars - self.staged):
                self.placements.append(name)
                self.tell(
                    "staged",
                    item=name,
                    distinct=len(bars),
                    placements=len(self.placements),
                )
            self.staged = bars.copy()
            # An explicit diagnostic ablation replaces the set by an arrival counter.
            # The ordinary rule always inspects the current physical contents.
            count = len(bars) if self.distinct else len(self.placements)
            if count == 5 and bars and bars == set(desk):
                self.anvil_metals = tuple(sorted(n[:2] for n in bars))
                if self.uniform and len(set(self.anvil_metals)) > 1:
                    self.tell(
                        "rejected",
                        recipe="anvil",
                        inputs=sorted(bars),
                        reason="five bars must share one metal",
                    )
                    self.end("mixed_metals")
                    return
                return self.craft("anvil", bars, "anvil")
