"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator, so the rules can be tested in a second. RULES.md says
where each rule and number comes from; the Wires rules are paraphrased from the free Bomb Defusal Manual of the game,
with the numbers of RULES.md (W3.1 is the first condition for three wires, and so on).

One round is one bomb with five Wires modules and a countdown timer. Each module is disarmed by cutting (here:
pulling out) exactly the one wire that the rules name. Cutting any other wire of an armed module is a strike.
The bomb explodes at the third strike, or when the countdown reaches zero. It is defused when all five modules
are disarmed.
"""

COLORS = ("red", "blue", "yellow", "white", "black")

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "countdown_s": (None, 300.0, "s", "own choice: the time on the timer. The manual only says the bomb explodes at 0:00"),
    "strike_limit": (3, 3, "strikes", "manual: the bomb explodes at the third strike (with a strike indicator)"),
    "modules": (None, 5, "modules", "own choice: five Wires modules and the timer fill the six slots of one face"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "serial_clause": "the first conditions for 4, 5 and 6 wires (W4.1, W5.1, W6.1) hold only if the last digit of the "
                     "serial number is odd. Off: the bomb treats every serial number as even, so these conditions never hold",
    "strike_limit": "the bomb explodes at the third strike. Off: strikes are counted, but the bomb does not explode",
    "countdown": "the bomb explodes when the countdown reaches 0:00. Off: the timer stops at 0:00 and nothing happens",
}
SCORED = ("module_disarmed",)    # the events that score one point each


def _last(colors, color):
    return max(i for i, c in enumerate(colors) if c == color)


def wire_to_cut(colors, odd):
    """Index (from 0, counted from the top) of the one wire to cut, by the Wires rules. The first condition that holds wins.

    colors: the colours of the wires that are present, from the top. odd: whether the serial clause holds, that is,
    whether the last digit of the serial number is odd and the rule serial_clause is on.
    """
    n, c = len(colors), list(colors)
    count = c.count
    if n == 3:
        if count("red") == 0:                          # W3.1
            return 1
        if c[-1] == "white":                           # W3.2
            return 2
        if count("blue") > 1:                          # W3.3
            return _last(c, "blue")
        return 2                                       # W3.4
    if n == 4:
        if count("red") > 1 and odd:                   # W4.1, serial clause
            return _last(c, "red")
        if c[-1] == "yellow" and count("red") == 0:    # W4.2
            return 0
        if count("blue") == 1:                         # W4.3
            return 0
        if count("yellow") > 1:                        # W4.4
            return 3
        return 1                                       # W4.5
    if n == 5:
        if c[-1] == "black" and odd:                   # W5.1, serial clause
            return 3
        if count("red") == 1 and count("yellow") > 1:  # W5.2
            return 0
        if count("black") == 0:                        # W5.3
            return 1
        return 0                                       # W5.4
    if n == 6:
        if count("yellow") == 0 and odd:               # W6.1, serial clause
            return 2
        if count("yellow") == 1 and count("white") > 1:  # W6.2
            return 3
        if count("red") == 0:                          # W6.3
            return 5
        return 3                                       # W6.4
    raise ValueError(f"a Wires module has 3 to 6 wires, not {n}")


def serial_odd(serial):
    return int(serial[-1]) % 2 == 1


class Game:
    def __init__(self, serial, modules, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.serial = serial
        self.modules = [list(m["colors"]) for m in modules]
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        odd = serial_odd(serial) and "serial_clause" not in self.off
        self.answer = [wire_to_cut(c, odd) for c in self.modules]     # index among the present wires
        self.disarmed = [False] * len(self.modules)
        self.cut = [set() for _ in self.modules]
        self.seconds, self.score, self.strikes = 0.0, 0, 0
        self.over = self.completed = self.timed_out = False
        self.serial_seen = False
        self.events = []
        self.reason = ""

    def remaining(self):
        return max(0.0, self.number["countdown_s"] - self.seconds)

    # --- the trace ---
    def tell(self, event, **facts):
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score, "strikes": self.strikes})

    def end(self, event, completed=False, timed_out=False, **facts):
        self.completed, self.timed_out, self.over = completed, timed_out, True
        self.reason = event
        self.tell(event, **facts)

    # --- what the detectors report ---
    def happen(self, event, **facts):
        if self.over:
            return
        if event == "serial_read":
            if not self.serial_seen:
                self.serial_seen = True
                self.tell(event, **facts)
            return
        if event != "wire_pulled":
            self.tell(event, **facts)
            return
        k, w = facts["module"] - 1, facts["wire"] - 1       # numbers from 1 in the trace, as the manual counts
        if w in self.cut[k]:
            return
        self.cut[k].add(w)
        self.tell(event, **facts)
        if self.disarmed[k]:
            return                                          # a wire of a disarmed module does nothing
        if w == self.answer[k]:
            self.disarmed[k] = True
            self.score += 1
            self.tell("module_disarmed", module=k + 1)
            if all(self.disarmed):
                self.end("bomb_defused", completed=True)
            return
        self.strikes += 1
        self.tell("wrong_wire_cut", module=k + 1, wire=w + 1, right_wire=self.answer[k] + 1)
        self.tell("strike", module=k + 1)
        if self.strikes >= self.number["strike_limit"]:
            if "strike_limit" in self.off:
                self.tell("strike_limit_skipped", rule_off="strike_limit")
            else:
                self.end("exploded", why=f"strike {self.strikes} of {self.number['strike_limit']}")

    def tick(self, dt):
        if self.over:
            return
        self.seconds += dt
        if self.seconds >= self.number["countdown_s"] - 1e-9:
            if "countdown" in self.off:
                return
            self.end("exploded_timer", timed_out=True, why="the countdown reached 0:00")
