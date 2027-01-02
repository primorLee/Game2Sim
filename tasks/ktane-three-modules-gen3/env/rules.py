"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. RULES.md says where each number comes from.
"""

from env.manual import STAGES, STRIP, button_is_held, key_of_the_digit, looks_back, right_key, wire_to_cut

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "modules": (3, 3, "", "source: wiki, mission 2.1"),
    "strikes": (3, 3, "mistakes until it explodes", "source: Bomb Defusal Manual, page on strikes, and wiki, mission 2.1"),
    "countdown": (300.0, 300.0, "s on the clock of the bomb", "source: wiki, mission 2.1"),
    "pace_1": (1.25, 1.25, "times as fast after one strike", "source: wiki, page on the timer. The page on strikes says 1.33"),
    "pace_2": (1.5, 1.5, "times as fast after two strikes", "source: wiki, page on the timer. The page on strikes says 2"),
    "stages": (5, 5, "stages of Memory", "source: Bomb Defusal Manual, page on Memory"),
    "hold_s": (None, 0.5, "s until the strip lights up", "own choice"),
    "dark_s": (None, 1.5, "s until Memory shows the next stage", "own choice"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "earlier_presses_count": "where the manual sends the reader to an earlier stage, the key pressed there decides. Off: in these stages, the key with the digit on the display is right",
}
MODULES = ("wires", "button", "memory")
GOALS = ("wires_solved", "button_solved", *(f"memory_stage_{k}" for k in range(1, STAGES + 1)))


class Game:
    def __init__(self, bomb, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.bomb, self.off = bomb, set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self._ms, self.seconds = 0, 0.0
        self.left = self.number["countdown"]  # seconds on the clock of the bomb
        self.over = self.completed = self.timed_out = False
        self.events, self.done, self.solved = [], [], set()
        self.strikes = 0
        self.cuts = set()
        self.held = None  # seconds since the button went down
        self.holds = 0  # how often the strip has lit up
        self.stage, self.round = 1, 0  # of Memory. Each strike on it starts a new round with new numbers
        self.pressed = {}  # the book of the bomb. No plan may read it
        self.dark = None  # seconds since Memory went dark

    # what the bomb shows

    def clock(self):
        """The countdown as the bomb shows it, such as "4:07"."""
        left = max(0, int(self.left + 0.999))
        return f"{left // 60}:{left % 60:02d}"

    def view(self):
        """What Memory shows, or None while it is dark."""
        if self.dark is not None or "memory" in self.solved:
            return None
        return self.bomb["memory"][min(self.round, len(self.bomb["memory"]) - 1)][self.stage - 1]

    def strip(self):
        """The color of the strip beside the button, or None while it is dark."""
        if self.held is None or self.held < self.number["hold_s"] or "button" in self.solved:
            return None
        return self.bomb["strip"][min(self.holds, len(self.bomb["strip"])) - 1]

    # the score

    def score(self):
        """Modules solved. The game itself gives no points, only a defused bomb."""
        return len(self.solved)

    def benchmark(self):
        return round(100.0 * len(self.done) / len(GOALS), 2)

    def tell(self, event, **facts):
        self.events.append({"t": round(self.seconds, 3), "clock": self.clock(), "event": event, **facts, "modules_solved": self.score(), "strikes": self.strikes, "sub_goals": len(self.done)})

    def end(self, event, **facts):
        self.over = True
        self.tell(event, **facts)

    def reach(self, goal, solves=None, **facts):
        """A step toward the end of the level. Each one counts once, also when Memory falls back to stage 1. `solves` names the module that it finishes."""
        if solves:
            self.solved.add(solves)
        if goal in self.done:
            self.tell(f"{goal}_again", **facts)
        else:
            self.done.append(goal)
            self.tell(goal, **facts)
        if len(self.solved) == len(MODULES):
            self.completed = True
            self.end("bomb_defused")

    def strike(self, module, **facts):
        self.strikes += 1
        self.tell("strike", module=module, **facts)
        if self.strikes >= self.number["strikes"]:
            self.end("bomb_exploded", reason="the third strike")

    # what happens to it

    def cut(self, wire):
        """A wire has parted. Wires count from the top, 1 to 6."""
        if self.over or wire in self.cuts:
            return
        self.cuts.add(wire)
        if "wires" in self.solved:
            return
        right = wire_to_cut(self.bomb["wires"], self.bomb["serial"])
        if wire == right:
            self.reach("wires_solved", "wires", wire=wire)
        else:
            self.strike("wires", wire=wire, right=right, reason="the wrong wire is cut")

    def button_down(self):
        if not self.over and "button" not in self.solved and self.held is None:
            self.held = 0.0

    def button_up(self):
        if self.over or self.held is None:
            return
        bomb, color, held = self.bomb, self.strip(), self.held
        self.held = None
        hold = button_is_held(bomb["button"]["color"], bomb["button"]["word"], bomb["batteries"], [name for name, lit in bomb["indicators"] if lit])
        facts = {"held_s": round(held, 2), "strip": color}
        if not hold and color is None or hold and color is not None and str(STRIP[color]) in self.clock():
            self.reach("button_solved", "button", **facts)
        elif hold and color is not None:
            self.strike("button", **facts, reason=f"the countdown has to show a {STRIP[color]} at the release")
        else:
            self.strike("button", **facts, reason="it has to be held" if hold else "it has to be let go at once")

    def right(self):
        """The position that Memory waits for."""
        view = self.view()
        return key_of_the_digit(view) if looks_back(view) and not self.on("earlier_presses_count") else right_key(view, self.pressed)

    def keys(self, positions):
        """Keys of Memory that were down together. Each one counts as a press, and each wrong one is a strike."""
        view = self.view()
        if self.over or view is None:
            return
        right = self.right()
        facts = {"stage": self.stage, "display": view["display"], "right": right}
        wrong = [p for p in sorted(positions) if p != right]
        for p in wrong:
            if not self.over:
                self.strike("memory", **facts, key=p, label=view["labels"][p - 1], reason="the wrong key. Memory starts again at stage 1")
        if self.over:
            return
        self.dark = 0.0
        if wrong:
            self.stage, self.round, self.pressed = 1, self.round + 1, {}
            return
        self.pressed[self.stage] = (right, view["labels"][right - 1])
        self.reach(f"memory_stage_{self.stage}", "memory" if self.stage == STAGES else None, display=view["display"], key=right, label=view["labels"][right - 1])
        self.stage = min(self.stage + 1, STAGES)

    def on(self, rule):
        return rule not in self.off

    def tick(self, dt):
        if self.over:
            return
        self._ms += round(1000 * dt)
        self.seconds = self._ms / 1000
        self.left -= dt * (1.0, self.number["pace_1"], self.number["pace_2"])[min(self.strikes, 2)]
        if self.held is not None:
            before, self.held = self.held, self.held + dt
            if before < self.number["hold_s"] <= self.held:
                self.holds += 1
        if self.dark is not None:
            self.dark += dt
            if self.dark >= self.number["dark_s"]:
                self.dark = None
        if self.left <= 1e-9:
            self.timed_out = True
            self.end("bomb_exploded", reason="the countdown is over")
