"""The rules of the ROB RUN street drop-off. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator, so the rules can be tested in a second.
RULES.md says where each number comes from.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "crates": (None, 5, "crates", "own choice: five carried goods make a short round"),
    "noticed_s": (None, 1.0, "s", "own choice: how long the officer keeps the robot in view before the attempt is busted"),
    "safety_cap_s": (None, 1200.0, "s", "own choice: a safety cap, not a rule of the game"),
}

# rules that can be switched off, each with one line on what it does
RULES = {
    "noticed": "the officer sees the robot for noticed_s seconds and the attempt is busted",
    "carried_only": "goods must be carried and set down: a crate pushed along the ground or dropped in from above does not count",
}


class Game:
    def __init__(self, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds, self.delivered, self.spoiled = 0.0, set(), set()
        self.over = self.completed = self.timed_out = self.busted = False
        self.events = []

    @property
    def score(self):
        return float(len(self.delivered))

    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def happen(self, event, **facts):
        """The detectors call this. One branch per rule: what the event changes, and whether the level is over."""
        if self.over:
            return
        if event in ("pushed_good", "dropped_good"):
            crate = facts["crate"]
            self.spoiled.add(crate)
            self.tell(event, **facts)
        elif event == "delivered":
            crate = facts["crate"]
            if crate in self.spoiled and "carried_only" not in self.off:
                self.tell("rejected", crate=crate)
                return
            if crate not in self.delivered:
                self.delivered.add(crate)
                self.tell("delivered", crate=crate, count=len(self.delivered))
                if len(self.delivered) >= self.number["crates"]:
                    self.over = self.completed = True
                    self.tell("completed")
        elif event == "noticed":
            self.tell("noticed", **facts)
            if "noticed" not in self.off:
                self.over = self.busted = True
                self.tell("busted")
        else:
            self.tell(event, **facts)

    def tick(self, dt):
        """Call once per step. Everything that runs with time belongs here."""
        if self.over:
            return
        self.seconds += dt
        if self.seconds + 1e-9 >= self.number["safety_cap_s"]:
            self.over = self.timed_out = True
            self.tell("safety cap reached")
