"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. RULES.md says where each number comes from.
"""

from env.papers import TODAY, wrong_with_paper, wrong_with_passport

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "day": (420.0, 420.0, "s from 6:00 to 18:00", "measured: see RULES.md"),
    "opens": (6, 6, "o'clock", "measured: see RULES.md"),
    "closes": (18, 18, "o'clock", "measured: see RULES.md"),
    "walk": (None, 5.0, "s from the horn to the window", "own choice, with the next number"),
    "papers": (None, 7.5, "s at the window until both papers lie in the drawer", "own choice: with these two numbers the inspector serves 13 travellers, as many as the sheet of the day pays for. See RULES.md"),
    "pay": (5, 5, "credits for a traveller who is judged right", "source: see RULES.md"),
    "free_citations": (2, 2, "citations a day that cost nothing", "source: see RULES.md"),
    "rent": (20, 20, "credits", "measured: see RULES.md"),
    "food": (20, 20, "credits", "measured: see RULES.md"),
    "heat": (10, 10, "credits", "measured: see RULES.md"),
    "overtime": (None, 60.0, "s for the last traveller", "own choice: it only stops a day that never ends"),
}
NEEDED = sum(NUMBERS[name][1] for name in ("rent", "food", "heat"))  # what the day has to bring in
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "second_paper_must_agree": "a foreigner may only enter with a permit that is current and has the name and the number of the passport, and a citizen only with an ID card that has the name and the birth date. Off: nobody asks for the second paper",
    "passport_must_be_valid": "a traveller may only enter with a current passport of a country and a city in the rule book",
    "no_false_denial": "a citation for turning away somebody whose papers are right",
    "visa_before_return": "a traveller does not leave before the passport has a visa stamp. Off: papers without a stamp are taken, and nobody is cited for them",
    "red_overrules": "a red stamp overrules a green one. Off: with both stamps on a passport, the one that fits counts",
}


def penalty(count):
    """What the citation with this number costs: 0, 0, 5, 5, 10, 15, 20 credits, and so on."""
    beyond = count - NUMBERS["free_citations"][1]
    return 0 if beyond <= 0 else 5 if beyond <= 2 else 5 * (beyond - 1)


class Game:
    def __init__(self, travellers, off=(), pace=1.0):
        """`pace` stretches the day and the time of the travellers for a slow robot, see RULES.md."""
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.today, self.travellers, self.off = TODAY.isoformat(), travellers, set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        for name in ("day", "overtime", "walk", "papers"):
            self.number[name] *= pace
        self._ms = 0
        self.seconds, self.score = 0.0, 0
        self.over = self.completed = self.timed_out = self.closed = self.busy = False  # busy: somebody was called and has not left yet
        self.events, self.stamps = [], set()
        self.turn, self.right, self.citations = 0, 0, 0  # travellers that have left, those judged right, and the others

    def on(self, rule):
        return rule not in self.off

    def clock(self):
        """The time of the day as hours, 6.0 to 18.0."""
        first, last = self.number["opens"], self.number["closes"]
        return min(last, first + (last - first) * self.seconds / self.number["day"])

    def may_enter(self, traveller):
        """What the rules of the day say about these papers: nothing, if the traveller may enter, or else the reasons."""
        wrong = wrong_with_passport(traveller["passport"], self.today) if self.on("passport_must_be_valid") else []
        return wrong + (wrong_with_paper(traveller["passport"], traveller["paper"], self.today) if self.on("second_paper_must_agree") else [])

    def benchmark(self):
        """How much of the day's rent, food, and heat is earned, from 0 to 100."""
        return max(0.0, min(100.0, 100.0 * self.score / NEEDED))

    def tell(self, event, **facts):
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score, "right": self.right})

    def end(self, event, **facts):
        """A day ends by its clock. Only a robot that cannot finish a movement ends it earlier, and such a day is not won, whatever it has earned."""
        self.over, self.timed_out = True, event != "robot_failed"
        self.completed = self.timed_out and self.score >= NEEDED
        self.tell(event, citations=self.citations, needed=NEEDED, **facts)

    def call(self):
        """The horn. Returns whether somebody comes."""
        if self.over or self.closed or self.busy or self.turn == len(self.travellers):
            return False
        self.busy = True
        self.tell("called", traveller=self.turn + 1)
        return True

    def happen(self, event, **facts):
        """Everything that the detectors see. Only stamps and papers that go back to the traveller have consequences."""
        if self.over:
            return
        if event == "stamped":
            self.stamps.add(facts["color"])
        elif event == "handed_back":
            self.judge()
            return
        elif event not in ("papers_arrive", "paper_uncovered", "passport_back", "stamp_missed", "papers_refused"):
            raise ValueError(f"no rule knows the event {event}")
        self.tell(event, traveller=self.turn + 1, **facts)

    def takes(self, complete):
        """Whether the traveller takes the papers that lie in the drawer. Returns the reason if not."""
        if not complete:
            return "a paper is missing"
        return "the passport has no visa stamp" if not self.stamps and self.on("visa_before_return") else None

    def judge(self):
        traveller, number = self.travellers[self.turn], self.turn + 1
        reasons, stamps = self.may_enter(traveller), self.stamps
        if not stamps:  # only with visa_before_return off
            self.tell("handed_back_unstamped", traveller=number)
            right = True
        elif len(stamps) == 2 and not self.on("red_overrules"):
            right = True
        else:
            let_in = "red" not in stamps
            right = let_in != bool(reasons) or (not let_in and not self.on("no_false_denial"))
        self.turn += 1
        self.stamps, self.busy = set(), False
        if right:
            self.right += 1
            self.score += self.number["pay"]
            self.tell("judged_right", traveller=number, stamps=sorted(stamps))
        else:
            self.citations += 1
            cost = penalty(self.citations)
            self.score -= cost
            self.tell("citation", traveller=number, stamps=sorted(stamps), reason=", ".join(reasons) if reasons else "the papers were in order", costs=cost)
        if self.closed or self.turn == len(self.travellers):
            self.end("day_over", clock="18:00, and the last traveller has left" if self.closed else "nobody is left in the line")

    def tick(self, dt):
        if self.over:
            return
        self._ms += round(1000 * dt)
        self.seconds = self._ms / 1000
        if not self.closed and self._ms >= 1000 * self.number["day"]:
            self.closed = True
            self.tell("booth_closes")
            if not self.busy:
                self.end("day_over", clock="18:00")
        elif self._ms >= 1000 * (self.number["day"] + self.number["overtime"]):
            self.end("day_cut_off", clock="18:00 and the overtime of this task for the last traveller")
