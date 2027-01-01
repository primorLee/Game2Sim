"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. RULES.md says where each number comes from.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "cars": ("1 to 4", 3, "numbered cars", "source for the range, own choice for 3: see RULES.md"),
    "car_speed": ("one cell per tick", 0.10, "m/s", "own choice. All cars start together and run equally fast, as in the game"),
    "longest_round": (None, 240.0, "s", "own choice: it only stops a round that never ends"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "coupling_order": "the cars have to reach the engine in the order of their numbers. Off: any order will do",
    "hands_off": "the robot may not touch a car at any time, nor a piece of track once the cars run. Off: it may",
}


class Game:
    def __init__(self, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self._ms = 0
        self.seconds = 0.0
        self.over = self.completed = self.timed_out = self.running = False
        self.events, self.train, self.laid = [], [], set()

    def on(self, rule):
        return rule not in self.off

    def score(self):
        """The game keeps no points. A level is solved or not, so this is 1 or 0."""
        return int(self.completed)

    def benchmark(self):
        """The share of the cars that stand behind the engine where they belong. Our own addition."""
        right = 0
        for k, car in enumerate(self.train, 1):
            if car != k:
                break
            right += 1
        return round(100.0 * right / self.number["cars"], 1)

    def tell(self, event, **facts):
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score()})

    def end(self, event, **facts):
        self.over = True
        self.tell(event, **facts)

    def happen(self, event, **facts):
        """Everything that the detectors see."""
        if self.over:
            return
        if event == "piece_laid":
            self.laid.add(tuple(facts["cell"]))
            self.tell(event, **facts)
        elif event == "piece_lifted":
            self.laid.discard(tuple(facts["cell"]))
            self.tell(event, **facts)
        elif event == "dispatched":
            if not self.running:
                self.running = True
                self.tell(event)
        elif event == "coupled":
            self.couple(facts["car"])
        elif event in ("cars_collided", "car_derailed", "car_stranded"):
            self.end(event, **facts)
        elif event in ("car_touched", "track_touched_while_running"):
            if event.startswith("track") and not self.running:
                return
            if self.on("hands_off"):
                self.end(event, **facts)
            else:
                self.tell(event, **facts)
        else:
            raise ValueError(f"no rule knows the event {event}")

    def couple(self, car):
        wanted = len(self.train) + 1
        self.train.append(car)
        if car != wanted and self.on("coupling_order"):
            self.end("wrong_coupling_order", car=car, wanted=wanted, reason=f"car {car} reached the engine where car {wanted} belongs")
            return
        self.tell("coupled", car=car, place=wanted)
        if len(self.train) == self.number["cars"]:
            self.completed = True
            self.end("train_complete", train=list(self.train))

    def tick(self, dt):
        if self.over:
            return
        self._ms += round(1000 * dt)
        self.seconds = self._ms / 1000
        if self._ms >= 1000 * self.number["longest_round"]:
            self.timed_out = True
            self.end("round_too_long", reason="a limit of this task and not of the game")
