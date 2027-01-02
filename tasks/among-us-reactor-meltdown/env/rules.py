"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. So the rules can be tested in a second, and
they stay the same when the robot or the simulator changes. RULES.md says where each number comes from.
"""

SCALE = 2.5  # one factor for the times of the game, because the robot is slower than a crewmate. Own choice until both are measured
TASKS = ("card", "buttons", "breaker", "garbage")

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "meltdown": (30.0, 30.0 * SCALE, "s", "source: https://among-us.fandom.com/wiki/Reactor_Meltdown, The Skeld"),
    "hands": (2, 2, "scanners", "source: the same page"),
    "quiet": (None, 15.0, "s", "own choice: how long the impostor waits before it catches anybody. In the game the host sets it"),
    "near": (None, 1.2, "m", "own choice: how close the impostor has to be. In the game the host sets it. All robots are equally fast, and one that follows another stays about 1.1 m behind"),
    "catch": (None, 1.0, "s", "own choice: for how long nobody else may see it"),
    "swipe_min": (None, 0.06, "m/s", "own choice: slower is refused"),
    "swipe_max": (None, 0.18, "m/s", "own choice: faster is refused"),
    "garbage": (None, 3.0, "s", "own choice: for how long the lever of the chute has to be held down"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "impostor": "a crew robot that is alone with the impostor is switched off, and the crew has lost",
    "two_hands": "the reactor is stable again only while both hand scanners are held at the same time. Off: one is enough",
    "countdown": "the reactor melts down when the time is up",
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
        self.done = set()  # the tasks that are finished
        self.alarm_at, self.stable = None, False  # when the impostor sabotaged the reactor, and whether the crew has fixed it
        self.held, self.one_since = set(), None
        self.pressed, self.chute = 0, 0.0
        self.events = []

    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    # what everybody can read on a screen
    def left(self):
        """The seconds until the meltdown, or None while the reactor is fine."""
        return None if self.alarm_at is None or self.stable else max(0.0, self.alarm_at + self.number["meltdown"] - self.seconds)

    def waiting(self):
        """For how many seconds one scanner has been waiting for a second user."""
        return 0.0 if self.one_since is None else self.seconds - self.one_since

    def _finish(self, task):
        if task not in self.done:
            self.done.add(task)
            self.score += 1
            self.tell("task done", task=task)

    def happen(self, event, **facts):
        """The detectors call this."""
        if self.over:
            return
        if event == "caught" and "impostor" in self.off:
            return
        self.tell(event, **facts)
        if event == "caught":
            self.over = True
            self.tell("crew lost", why=f"{facts['robot']} was alone with the impostor")
        elif event == "sabotage" and self.alarm_at is None:
            self.alarm_at = self.seconds
        elif event == "card swiped":
            if facts["speed"] < self.number["swipe_min"]:
                self.tell("card refused", why="too slow")
            elif facts["speed"] > self.number["swipe_max"]:
                self.tell("card refused", why="too fast")
            else:
                self._finish("card")
        elif event == "button pressed" and "buttons" not in self.done:
            self.pressed = facts["number"] if facts["number"] == self.pressed + 1 else int(facts["number"] == 1)
            if self.pressed == 3:
                self._finish("buttons")
        elif event == "breaker down":
            self._finish("breaker")
        elif event == "chute emptied":
            self._finish("garbage")
        elif event in ("scanner held", "scanner released"):
            (self.held.add if event == "scanner held" else self.held.discard)(facts["scanner"])
            if len(self.held) != 1:
                self.one_since = None
            elif self.one_since is None:
                self.one_since = self.seconds
        if self.left() is not None and len(self.held) >= (1 if "two_hands" in self.off else self.number["hands"]):
            self.stable = True
            self.score += 1
            self.tell("reactor nominal")
        if self.stable and len(self.done) == len(TASKS) and not self.over:
            self.over = self.completed = True
            self.tell("crew won")

    def tick(self, dt):
        """Call once per step."""
        if self.over:
            return
        self.seconds += dt
        if self.left() == 0.0 and "countdown" not in self.off:
            self.over = self.timed_out = True
            self.tell("meltdown", why="the two scanners were never held at the same time")
