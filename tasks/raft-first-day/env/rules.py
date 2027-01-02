"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. So the rules can be tested in a second, and
they stay the same when the robot or the simulator changes. RULES.md says where each number comes from.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    # TODO "time_limit": (90.0, 135.0, "s", "source: link. Longer here because the winning plan takes 1.5 times as long"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    # TODO "deadline": "the level ends when the time is up",
}


class Game:
    def __init__(self, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds, self.score = 0.0, 0.0
        self.over = self.completed = self.timed_out = False
        self.events = []

    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def happen(self, event, **facts):
        """The detectors call this. TODO one branch per rule: what the event changes, and whether the level is over."""
        if self.over:
            return
        self.tell(event, **facts)

    def tick(self, dt):
        """Call once per step. TODO everything that runs with time, such as clocks, patience, or things that burn."""
        if self.over:
            return
        self.seconds += dt
