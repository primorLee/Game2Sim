"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. RULES.md says where each number comes from.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "cars": ("1 to 4", 3, "numbered cars", "source for the range, own choice for 3: see RULES.md"),
    "pieces": ("a number for each level, 14 in 1-13A", 12, "pieces of track on the board", "14 on the board of 1-13A, as there. Own choice for 12 on the others: see RULES.md"),
    "car_speed": ("one cell per tick", 0.10, "m/s", "own choice. All cars start together and run equally fast, as in the game"),
    "longest_round": (None, 240.0, "s", "own choice: it only stops a round that never ends"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "coupling_order": "the cars have to reach the engine in the order of their numbers. Off: any order will do",
    "piece_limit": "no more than 12 pieces of track, or 14 on the board of level 1-13A, may lie on the board when the cars start. Off: as many as the tray holds",
    "hands_off": "the robot may not touch or push a car at any time, also not with a thing in its hand, nor touch a piece of track once the cars run. Off: it may",
}


class Game:
    def __init__(self, off=(), pieces=None):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.number["pieces"] = pieces or self.number["pieces"]  # the board says how many
        self._ms = 0
        self.seconds = 0.0
        self.over = self.completed = self.timed_out = self.running = False
        self.events, self.train, self.laid, self.linked = [], [], set(), set()

    def on(self, rule):
        return rule not in self.off

    def score(self):
        """The game keeps no points. A level is solved or not, so this is 1 or 0."""
        return int(self.completed)

    def benchmark(self):
        """100 points in equal parts for the sub-goals. Our own addition."""
        return 100.0 * self.sub_goals() / (2 * self.number["cars"] + 2)

    def sub_goals(self):
        """Each car that the track has linked to the engine, the start, each car that stands behind the engine where it belongs, and the train at rest."""
        right = 0
        for k, car in enumerate(self.train, 1):
            if car != k and self.on("coupling_order"):
                break
            right += 1
        return len(self.linked) + self.running + right + self.completed

    def tell(self, event, **facts):
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "sub_goals": self.sub_goals(), "score": self.score()})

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
        elif event == "car_linked":
            if facts["car"] not in self.linked:  # a link counts once, also if somebody takes a piece away and lays it again
                self.linked.add(facts["car"])
                self.tell(event, **facts)
        elif event == "dispatched":
            if not self.running:
                self.running = True
                self.tell(event, pieces=len(self.laid))
                if len(self.laid) > self.number["pieces"] and self.on("piece_limit"):
                    self.end("too_many_pieces", pieces=len(self.laid), allowed=self.number["pieces"])
        elif event == "coupled":
            self.couple(facts["car"])
        elif event == "train_at_rest":
            if len(self.train) == self.number["cars"]:
                self.completed = True
                self.end("train_complete", train=list(self.train))
        elif event in ("cars_collided", "car_derailed", "car_stranded", "loose_piece"):
            self.end(event, **facts)
        elif event in ("car_touched", "car_pushed", "track_touched_while_running"):
            if self.on("hands_off"):
                self.end(event, **facts)
            else:
                self.tell(event, **facts)
        else:
            raise ValueError(f"no rule knows the event {event}")

    def couple(self, car):
        if car in self.train or not 1 <= car <= self.number["cars"]:  # the engine, and a car that stands in the train already
            return
        wanted = len(self.train) + 1
        self.train.append(car)
        if car != wanted and self.on("coupling_order"):
            self.end("wrong_coupling_order", car=car, wanted=wanted, reason=f"car {car} reached the engine where car {wanted} belongs")
            return
        self.tell("coupled", car=car, place=wanted)

    def tick(self, dt):
        if self.over:
            return
        self._ms += round(1000 * dt)
        self.seconds = self._ms / 1000
        if self._ms >= 1000 * self.number["longest_round"]:
            self.timed_out = True
            self.end("round_too_long", reason="a limit of this task and not of the game")
