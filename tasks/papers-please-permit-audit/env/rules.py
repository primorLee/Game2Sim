"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. RULES.md says where each number comes from.
"""

from env.papers import wrong_with_passport, wrong_with_permit

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "pay": (5, 5, "credits for a traveller who is judged right", "source: see RULES.md"),
    "free_citations": (2, 2, "citations a day that cost nothing", "source: see RULES.md"),
    "longest_shift": (None, 420.0, "s", "own choice: it only stops a round that never ends"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "permit_must_agree": "a traveller may only enter with a permit that is current and has the name and the number of the passport. Off: nobody asks for the permit, as on the first three days of the game",
    "passport_must_be_valid": "a traveller may only enter with a current passport from a city on the list",
    "no_false_denial": "a citation for turning away somebody whose papers are right",
    "visa_before_return": "a traveller does not leave before the passport has a visa stamp. Off: papers without a stamp are taken, and nobody is cited for them",
    "red_overrules": "a red stamp overrules a green one. Off: with both stamps on a passport, the one that fits counts",
}


class Game:
    def __init__(self, today, travellers, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.today, self.travellers, self.off = today, travellers, set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self._ms = 0
        self.seconds, self.score = 0.0, 0
        self.over = self.completed = self.timed_out = False
        self.events, self.stamps = [], set()
        self.turn, self.right, self.citations = 0, 0, 0  # travellers that have left, those judged right, and the others

    def on(self, rule):
        return rule not in self.off

    def may_enter(self, traveller):
        """What the rules of the day say about these papers: nothing, if the traveller may enter, or else the reason."""
        wrong = wrong_with_passport(traveller["passport"], self.today) if self.on("passport_must_be_valid") else []
        return wrong + (wrong_with_permit(traveller["passport"], traveller["permit"], self.today) if self.on("permit_must_agree") else [])

    def benchmark(self):
        return 100.0 * self.right / len(self.travellers)

    def tell(self, event, **facts):
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score, "right": self.right})

    def end(self, event, **facts):
        self.over = True
        self.tell(event, **facts)

    def happen(self, event, **facts):
        """Everything that the detectors see. Only stamps and papers that go back to the traveller have consequences."""
        if self.over:
            return
        if event == "stamped":
            self.stamps.add(facts["color"])
        elif event == "handed_back":
            self.judge()
            return
        elif event not in ("papers_arrive", "permit_uncovered", "passport_back", "stamp_missed", "papers_refused"):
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
        if right:
            self.right += 1
            self.score += self.number["pay"]
            self.tell("judged_right", traveller=number, stamps=sorted(stamps))
        else:
            self.citations += 1
            self.score -= self.penalty(self.citations)
            self.tell("citation", traveller=number, stamps=sorted(stamps), reason=", ".join(reasons) + " admitted" if reasons else "applicant was clear for entry")
        self.stamps = set()
        if self.turn == len(self.travellers):
            self.completed = self.citations == 0
            self.end("shift_over", citations=self.citations, reason="no citation" if self.completed else "a clean shift needs every traveller judged right")

    def penalty(self, count):
        """What the citation with this number costs: 0, 0, 5, 5, 10, 15, 20 credits, and so on."""
        beyond = count - self.number["free_citations"]
        return 0 if beyond <= 0 else 5 if beyond <= 2 else 5 * (beyond - 1)

    def tick(self, dt):
        if self.over:
            return
        self._ms += round(1000 * dt)
        self.seconds = self._ms / 1000
        if self._ms >= 1000 * self.number["longest_shift"]:
            self.timed_out = True
            self.end("shift_too_long", reason="a limit of this task and not of the game")
