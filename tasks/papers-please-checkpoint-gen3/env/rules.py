"""The rules of the booth. Events go in, the state of the shift comes out.

Nothing here knows about a robot, a scene, or a simulator, so the rules can be tested in a second. RULES.md
says where each rule and number comes from.

One round is one shift. Entrants come one after the other. Each slides a passport into the inbound tray. The
inspector stamps it APPROVED or DENIED and hands it back through the return tray. The bulletin of the day bans
one nationality, and an expired passport has to be denied. A wrong decision is a citation: the first two of a
shift are warnings, the third costs credits, and here it also ends the shift as failed (own choice).
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "credits_per_entrant": (5, 5, "credits", "source: 5 credits per entrant processed correctly (RULES.md G6)"),
    "free_citations": (2, 2, "citations", "source: the first two citations per day are warnings (RULES.md G5)"),
    "penalty_credits": (None, 5, "credits", "own choice: the sources say later citations cost wages, not how much"),
    "shift_s": (None, 480.0, "s", "own choice: the booth closes after 480 s of simulated time"),
    "next_after_s": (None, 1.0, "s", "own choice: the next entrant slides the passport in 1 s after the last one left"),
    "entrants": (None, 6, "entrants", "own choice: six entrants per shift"),
    "day_costs": (30, 30, "credits", "after the game: rent 20, food 5, and heat 5 are paid from the day's wages at the end of a day (from the game as we know it, not checked in a source)"),
}
# rules that can be switched off, each with one line on what it does
RULES = {
    "expired_denied": "an entrant whose passport expired before today's date must be denied. Off: expiry does not matter",
    "bulletin_ban": "the bulletin of the day bans one nationality, whose entrants must be denied. Off: nobody is banned",
    "one_stamp": "a passport handed back with both stamps is a citation. Off: it counts as the stamp that is right",
    "needs_stamp": "a passport handed back without a stamp is a citation. Off: it counts as the right decision",
    "penalty_fails_shift": "own: the first citation that costs credits ends the shift as failed. Off: the shift goes on",
    "booth_closes": "own: the shift ends when shift_s has passed. Off: no clock",
    "day_costs": "the wages of the shift have to cover the day's costs (rent, food, heat), or the shift fails. Off: any wages complete it",
}
SCORED = ("processed_correctly",)   # one scored sub-goal per entrant processed correctly


def expired(expires, today):
    """ISO dates compare as text. A passport that expires today is still valid, as printed."""
    return expires < today


class Game:
    def __init__(self, date, banned, entrants, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.date, self.banned = date, banned
        self.entrants = [dict(e) for e in entrants]
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds, self.score, self.credits = 0.0, 0, 0
        self.citations = 0
        self.over = self.completed = self.timed_out = False
        self.events, self.reason = [], ""
        self.current = None              # number of the entrant whose passport is in the booth
        self.stamps = {}                 # entrant: set of stamps on the passport
        self.done = []                   # entrants whose passport went back
        self.holding = set()
        self._next_at = 0.0              # when the next entrant slides the passport in

    # --- the trace ---
    def tell(self, event, **facts):
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def end(self, event, completed=False, timed_out=False, **facts):
        self.completed, self.timed_out, self.over = completed, timed_out, True
        self.reason = event
        self.tell(event, **facts)

    # --- what the game decides ---
    def correct(self, e):
        """The right stamp for an entrant by the rules in force."""
        if "bulletin_ban" not in self.off and e["country"] == self.banned:
            return "deny"
        if "expired_denied" not in self.off and expired(e["expires"], self.date):
            return "deny"
        return "approve"

    def arrival_due(self):
        """The number of the entrant who slides the passport in now, or None. The trial then makes it appear."""
        if self.over or self.current is not None or len(self.done) >= len(self.entrants):
            return None
        if self.seconds + 1e-9 < self._next_at:
            return None
        return len(self.done)

    # --- what the detectors report ---
    def happen(self, event, **facts):
        if self.over:
            return
        if event == "arrived":
            self.current = facts["entrant"]
            self.stamps[self.current] = set()
        elif event == "picked_up":
            self.holding.add(facts["thing"])
        elif event in ("put_down", "dropped"):
            self.holding.discard(facts["thing"])
        elif event == "stamped":
            self.stamps.setdefault(facts["entrant"], set()).add(facts["stamp"])
        if event == "handed_back":
            self.tell(event, **facts)
            self._judge(facts["entrant"])
            return
        self.tell(event, **facts)

    def _judge(self, n):
        e = self.entrants[n]
        marks = self.stamps.get(n, set())
        right = self.correct(e)
        if len(marks) == 2:
            if "one_stamp" in self.off:
                self.tell("stamped_both", entrant=n, rule_off="one_stamp")
                given = right
            else:
                given = "both"
        elif not marks:
            if "needs_stamp" in self.off:
                self.tell("unstamped_accepted", entrant=n, rule_off="needs_stamp")
                given = right
            else:
                given = "none"
        else:
            given = next(iter(marks))
        self.done.append(n)
        self.current = None
        self._next_at = self.seconds + self.number["next_after_s"]
        if given == right:
            self.score += 1
            self.credits += self.number["credits_per_entrant"]
            self.tell("processed_correctly", entrant=n, stamp=given, credits=self.credits)
        else:
            self.citations += 1
            warning = self.citations <= self.number["free_citations"]
            if not warning:
                self.credits -= self.number["penalty_credits"]
            self.tell("citation", entrant=n, stamp=given, right=right, warning=warning, citations=self.citations,
                      credits=self.credits, why=self._why(e, given, right))
            if not warning and "penalty_fails_shift" not in self.off:
                self.end("shift_failed", why="a citation with a penalty: the third wrong decision of the shift")
                return
        if len(self.done) >= len(self.entrants):
            if self.credits < self.number["day_costs"] and "day_costs" not in self.off:
                self.end("costs_not_covered", why="the wages of the shift do not cover the day's costs", credits=self.credits,
                         costs=self.number["day_costs"], citations=self.citations)
                return
            self.end("shift_complete", completed=True, credits=self.credits, citations=self.citations)

    def _why(self, e, given, right):
        if given == "both":
            return "the passport carries both stamps"
        if given == "none":
            return "the passport was handed back without a stamp"
        if right == "deny" and e["country"] == self.banned and "bulletin_ban" not in self.off:
            return f"entry of {e['country']} is banned today"
        if right == "deny":
            return f"the passport expired on {e['expires']}, today is {self.date}"
        return "the entrant had valid papers and was denied"

    def tick(self, dt):
        if self.over:
            return
        self.seconds += dt
        if self.seconds >= self.number["shift_s"] - 1e-9 and "booth_closes" not in self.off:
            self.end("booth_closed", timed_out=True, why="the shift clock ran out", processed=len(self.done))
