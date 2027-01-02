"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. So the rules can be tested in a second, and
they stay the same when the robot or the simulator changes. RULES.md says where each number comes from.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "can_charges": (40, 3, "plots per filling", "source: wiki, Watering Cans. Own choice here: scaled to a field of 9 plots"),
    "water_per_plot": (1, 1, "charge", "source: wiki, Watering Cans. One charge waters one tile"),
    "parsnip_price": (35, 35, "g", "source: wiki, Parsnip. Base quality"),
    "day_seconds": (840.0, 420.0, "s", "source: wiki, Day Cycle. Measured here: between the slowest win and the fastest loss on seeds 100 to 115 and 200 to 215"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "day_end": "the level ends when the day is over",
    "can_runs_dry": "an empty can waters nothing",
}


class Game:
    def __init__(self, dry, ripe, off=(), day_seconds=None):  # day_seconds 0 is a day without an end
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        if day_seconds is not None:
            self.number["day_seconds"] = day_seconds
        self.dry, self.ripe, self.picked = set(dry), set(ripe), set()
        self.jobs = len(self.dry) + len(self.ripe)
        self.can = 0  # the can is empty in the morning
        self.seconds, self.score = 0.0, 0.0
        self.over = self.completed = self.timed_out = False
        self.events = []

    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def done(self):
        """The benchmark score: finished plots out of 100. Gold alone does not count the watering."""
        return 100 * (1 - (len(self.dry) + len(self.ripe)) / self.jobs)

    def happen(self, event, **facts):
        """The detectors call this."""
        if self.over:
            return
        if event == "refilled":
            self.can = self.number["can_charges"]
        elif event == "sprayed":  # the spray has reached enough of one plot
            if self.can < self.number["water_per_plot"] and "can_runs_dry" not in self.off:
                event = "sprayed_empty"
            else:
                self.can = max(0, self.can - self.number["water_per_plot"])
                if facts["plot"] in self.dry:
                    self.dry.remove(facts["plot"])
                    event = "watered"
        elif event == "harvested":
            self.picked.add(facts["crop"])
        elif event == "shipped":
            if facts["crop"] in self.picked and facts["crop"] not in self.ripe:
                return  # it is sold already, and another parsnip moved it in the bin
            if facts["crop"] in self.ripe and facts["crop"] in self.picked:
                self.ripe.remove(facts["crop"])
                self.score += self.number["parsnip_price"]
            else:
                event = "shipped_without_harvest"
        self.tell(event, **facts)
        if not self.dry and not self.ripe:
            self.over = self.completed = True
            self.tell("field_done")

    def tick(self, dt):
        """Call once per step."""
        if self.over:
            return
        self.seconds += dt
        end = self.number["day_seconds"]
        if end and self.seconds >= end and "day_end" not in self.off:
            self.over = self.timed_out = True
            self.tell("day_over", why="the day ended before the field was done")
