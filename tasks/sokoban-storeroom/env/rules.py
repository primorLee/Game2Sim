"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. RULES.md says where each number comes from.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "finish": (5000, 5000, "points", "source: manual of Soko-Ban, Spectrum HoloByte, p. 23"),
    "stored_crate": (100, 100, "points", "source: the same page"),
    "push_cost": (10, 10, "points", "source: the same page"),
    "pushes_per_cost": (8, 8, "pushes", "source: the same page"),
    "crates": (None, 4, "crates", "own choice: one for the doorway and one for each aisle"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "no pulling": "a crate can be pushed and never pulled",
    "one at a time": "a push moves one crate, never two",
    "no diagonals": "a crate moves along the grid, never across it",
}
# event of a detector: the rule it breaks
BREAKS = {"pulled": "no pulling", "pushed two at once": "one at a time", "moved diagonally": "no diagonals"}


class Game:
    def __init__(self, off=(), crates=None):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        if crates is not None:
            self.number["crates"] = crates
        self.seconds, self.pushes, self.stored = 0.0, 0, {}
        self.over = self.completed = self.timed_out = False
        self.events = []

    @property
    def score(self):
        number = self.number
        cost = self.pushes // number["pushes_per_cost"] * number["push_cost"]
        return len(self.stored) * number["stored_crate"] + self.completed * number["finish"] - cost

    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def happen(self, event, **facts):
        """The detectors call this. Any crate may stand on any place."""
        if self.over:
            return
        if event == "pushed":
            self.pushes += 1
        elif event == "stored":
            self.stored[facts["crate"]] = facts["place"]
        elif event == "left its place":
            self.stored.pop(facts["crate"], None)
        self.tell(event, **facts)
        if event == "tipped over" or event in BREAKS and BREAKS[event] not in self.off:
            self.over = True
            self.tell("stopped", reason=BREAKS.get(event, "a crate that lies on its side is no longer in the game"))
        elif len(set(self.stored.values())) == self.number["crates"]:
            self.over = self.completed = True
            self.tell("completed")

    def tick(self, dt):
        """Call once per step. The game has no clock in single play."""
        if not self.over:
            self.seconds += dt
