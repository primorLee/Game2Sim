"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. So the rules can be tested in a second, and
they stay the same when the robot or the simulator changes. RULES.md says where each number comes from.
"""

ROBOTS = ("red", "blue")

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "players": (2, 2, "robots", "source: see RULES.md"),
    "gems_each": (None, 2, "gems", "own choice: the number differs between the levels of the game"),
    "longest_round": (None, 240.0, "s", "own choice: the game has a clock for the grade and no limit. It only stops a round that never ends"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "button_must_be_held": "the gate is open only while somebody holds one of the two buttons. Off: the first press opens it for good",
    "no_gate_blocking": "a robot that keeps the closing gate from closing loses the level",
    "no_partner_gems": "a robot that lifts a gem of the other color loses the level",
    "no_throwing": "a gem that flies loses the level",
    "exit_keeps_robot": "a robot that has its gems and stands still in its exit is out for good. Off: it is out until it drives out of the square",
}
# what the player cannot do, and the rule that ends the level when it happens. Nothing switches the wall off
FOULS = {"gate_blocked": "no_gate_blocking", "partner_gem_taken": "no_partner_gems", "gem_thrown": "no_throwing", "through_the_wall": None}


class Game:
    def __init__(self, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds, self.score = 0.0, 0
        self._ms = 0  # whole milliseconds, because many small steps of a float do not add up to 240 s
        self.over = self.completed = self.timed_out = False
        self.events = []
        self.pressed, self.opened = set(), False
        self.gems = {robot: set() for robot in ROBOTS}
        self.across, self.ever_across, self.out = set(), set(), set()
        self.shut = True

    # what the scene asks

    def on(self, rule):
        return rule not in self.off

    def gate_wants_open(self):
        return bool(self.pressed) or (self.opened and not self.on("button_must_be_held"))

    def may_dock(self, robot):
        return len(self.gems[robot]) == self.number["gems_each"]

    def parked(self, robot):
        return robot in self.out and self.on("exit_keeps_robot")

    def sub_goals(self):
        """Gems collected, robots that got through the gate, and robots that are out. There are 8 in all."""
        return self.score + len(self.ever_across) + len(self.out)

    def benchmark(self):
        return 100.0 * self.sub_goals() / (self.number["players"] * (self.number["gems_each"] + 2))

    # what the detectors say

    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score, "sub_goals": self.sub_goals()})

    def end(self, event, completed=False, timed_out=False, **facts):
        self.over, self.completed, self.timed_out = True, completed, timed_out
        self.tell(event, **facts)

    def happen(self, event, robot=None, gem=None, button=None, **facts):
        if self.over:
            return
        who = {name: value for name, value in (("robot", robot), ("gem", gem), ("button", button)) if value is not None}
        if event == "button_pressed":
            self.pressed.add(button)
            self.opened = True
        elif event == "button_released":
            self.pressed.discard(button)
        elif event == "gate_open":
            self.shut = False
        elif event == "gate_shut":
            self.shut = True
        elif event == "gem_collected":
            self.gems[robot].add(gem)
        elif event == "gem_lost":
            self.gems[robot].discard(gem)
        elif event == "crossed":
            self.across.add(robot)
            self.ever_across.add(robot)
        elif event == "went_back":
            self.across.discard(robot)
        elif event == "docked":
            self.out.add(robot)
        elif event == "left_exit":
            self.out.discard(robot)
        elif event not in FOULS and event != "gem_lifted":  # lifting a gem earns nothing yet
            raise ValueError(f"no rule knows the event {event}")
        self.score = sum(len(gems) for gems in self.gems.values())
        if event in FOULS and (FOULS[event] is None or self.on(FOULS[event])):
            self.end(event, **who, **facts, reason="the game does not allow this, so the level is lost")
            return
        self.tell(event, **who, **facts)

    def settle(self, shut=None, beyond=None, loose=()):
        """Judges the level after everything that happened in one moment has been told. So a foul or a lost gem counts before a win.

        The scene can say what it sees right now: whether the gate is `shut`, which robots are `beyond` it, and which gems are
        `loose`, which means that they count as collected and are not in their bin. Without it, the last events decide.
        """
        if self.over:
            return
        shut, beyond = self.shut if shut is None else shut, self.across if beyond is None else beyond
        if self.out == set(ROBOTS) and self.score == self.number["players"] * self.number["gems_each"] and not loose:
            self.end("both_robots_are_out", completed=True)
        elif shut and self.stuck(beyond):
            self.end("nobody_can_open_the_gate", reason="one robot is out for good, and the other one stands in the near room before a shut gate")
        elif self._ms >= 1000 * self.number["longest_round"]:
            self.end("round_too_long", timed_out=True, reason="a limit of this task and not of the game")

    def stuck(self, beyond):
        """One robot is out and cannot come back. The other one would have to hold the near button and drive through at the same time."""
        kept = [robot for robot in self.out if self.parked(robot)]
        left = [robot for robot in ROBOTS if robot not in self.out]
        return len(kept) == 1 and len(left) == 1 and left[0] not in beyond and not self.gate_wants_open()

    def tick(self, dt):
        if not self.over:
            self._ms += round(1000 * dt)
            self.seconds = self._ms / 1000
