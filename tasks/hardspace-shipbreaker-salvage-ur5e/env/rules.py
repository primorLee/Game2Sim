"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator, so the rules can be tested in a second, and they
stay the same when the robot or the simulator changes. RULES.md says where each rule and number comes from.

One round is one shift on one cut-apart ship section: six loose parts, each of which belongs in one of the three
receptacles, the Furnace, the Processor, or the Barge. A part in the right receptacle earns its salvage value. A
part in the wrong one earns nothing and counts as destroyed. A volatile fuel tank that goes into the Furnace
explodes, and the explosion ends the shift. When all six parts are in, the section is cleared, and the contract
is met if the credits reach the quota.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "shift_s": (900.0, 900.0, "s", "source: \"the full shift is 15 minutes long\" (RULES.md, S7). Kept although our section is small"),
    "quota": (None, 0.75, "share of the section's value", "own choice: the game sets goals as a percentage of the ship salvaged (S6), the number is ours"),
    "parts": (None, 6, "parts", "own choice: six loose parts of one section"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "volatile_explodes": "a volatile fuel tank that goes into the Furnace explodes and ends the shift. Off: it only melts, and earns nothing there",
    "wrong_receptacle_no_credit": "a part in a receptacle where it does not belong earns no credit and counts as destroyed. Off: it earns its value anyway",
    "quota": "the contract is met only if the credits reach the quota when the section is cleared. Off: clearing it is enough",
    "shift_timer": "the shift ends after shift_s, and the contract is not met",
}
SCORED = ("salvaged", "contract_met")   # the events that score one point each on our own scale


class Game:
    def __init__(self, parts, off=()):
        """parts: name -> {"goes_to": receptacle, "value": credits, "volatile": bool}."""
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.parts = {n: dict(p) for n, p in parts.items()}
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.total_value = sum(p["value"] for p in self.parts.values())
        self.seconds, self.score = 0.0, 0
        self.credits, self.destroyed_value = 0, 0
        self.over = self.completed = self.timed_out = False
        self.events = []
        self.reason = ""
        self.delivered = {}             # part: receptacle it went into
        self.holding = set()

    # --- the trace ---
    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score, "credits": self.credits})

    def end(self, event, completed=False, timed_out=False, **facts):
        self.completed, self.timed_out, self.over = completed, timed_out, True
        self.reason = event
        self.tell(event, **facts)

    def salvaged_share(self):
        return self.credits / self.total_value if self.total_value else 0.0

    # --- what the detectors report ---
    def happen(self, event, **facts):
        if self.over:
            return
        part = facts.get("part")
        if event == "picked_up":
            self.holding.add(part)
        elif event in ("put_down", "dropped", "delivered"):
            self.holding.discard(part)
        if event == "delivered":
            self._deliver(part, facts["receptacle"])
            return
        self.tell(event, **facts)

    def _deliver(self, part, rec):
        if part in self.delivered:
            return
        self.delivered[part] = rec
        spec = self.parts[part]
        self.tell("delivered", part=part, receptacle=rec)
        if rec == "furnace" and spec.get("volatile"):
            if "volatile_explodes" in self.off:
                self.tell("explosion_skipped", part=part, rule_off="volatile_explodes")
            else:
                self.destroyed_value = self.total_value - self.credits
                self.tell("exploded", part=part, receptacle=rec)
                self.end("explosion", why=f"the volatile {part} exploded in the furnace and destroyed the salvage")
                return
        if rec == spec["goes_to"]:
            self.credits += spec["value"]
            self.score += 1
            self.tell("salvaged", part=part, receptacle=rec, value=spec["value"])
        else:
            self.tell("wrong_receptacle", part=part, receptacle=rec, belongs_in=spec["goes_to"])
            if "wrong_receptacle_no_credit" in self.off:
                self.credits += spec["value"]
            else:
                self.destroyed_value += spec["value"]
                self.tell("destroyed", part=part, value=spec["value"])
        if len(self.delivered) == len(self.parts):
            self._clear()

    def _clear(self):
        """The section is cleared: all parts are in a receptacle. The contract is checked against the quota."""
        share = self.salvaged_share()
        self.tell("section_cleared", salvaged_share=round(share, 4))
        if share >= self.number["quota"] - 1e-9 or "quota" in self.off:
            self.score += 1
            self.tell("contract_met", salvaged_share=round(share, 4))
            self.end("shift_complete", completed=True)
        else:
            self.end("quota_missed", why=f"{share:.0%} of the section's value was salvaged, the quota is {self.number['quota']:.0%}")

    def tick(self, dt):
        """Call once per control step."""
        if self.over:
            return
        self.seconds += dt
        if self.seconds >= self.number["shift_s"] - 1e-9 and "shift_timer" not in self.off:
            self.end("shift_over", timed_out=True, why="the 15 minutes of the shift ran out")
