"""The rules of Moon Sweepers: lunar dust recovery with a brush.

Nothing here knows about a robot, a scene, or a simulator. Events go in, the state of the game
comes out. All numbers come from RULES.md; every row there matches one entry of NUMBERS.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "sample_count": (None, 5, "count", "own choice: part scope; five seeded dust piles"),
    "sample_mass_g": (None, (55.0, 75.0), "g", "own choice: compacted regolith puck mass, calibrated"),
    "admin_limit_s": (None, 180.0, "s", "own choice: administrative stop only, not a game clock"),
    "intake_dwell_s": (None, 0.10, "s", "own choice: detector dwell at the recovery chute"),
    "brush_contact_dwell_s": (None, 0.08, "s", "own choice: brush-to-sample contact dwell"),
    "sweep_displacement_m": (None, 0.02, "m", "own choice: minimum brush-pushed displacement"),
    "latch_travel_m": (None, 0.015, "m", "own choice: latch stroke"),
    "latch_press_frac": (None, 0.60, "fraction", "own choice: seal threshold = 0.009 m"),
    "latch_dwell_s": (None, 0.10, "s", "own choice: continuous press dwell"),
    "benchmark_sample": (None, 18.0, "points", "own choice: 5 x 18 = 90"),
    "benchmark_latch": (None, 10.0, "points", "own choice: seal adds 10, total 100"),
}

# rules that can be switched off for an ablation, each with one line on what it does
RULES = {
    "tool_policy": "lunar dust counts only when delivered with the supplied brush; direct gripper handling taints a sample and forbids credit and completion",
}


class Game:
    """The state machine of one round. Detectors report events; the rules score them."""

    def __init__(self, seed=0, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.seed = seed
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds = 0.0
        self.source_score = 0.0
        self.benchmark_score = 0.0
        self.accepted = set()
        self.rejected = set()
        self.tainted = set()
        self.swept = set()
        self.sealed = False
        self.completed = False
        self.timed_out = False
        self.over = False
        self.events = []
        self._latch_tried = False

    def tell(self, event, **facts):
        """Every event goes into the trace, with the scores after it."""
        self.events.append({
            "t": round(self.seconds, 3),
            "event": event,
            **facts,
            "score": round(self.source_score, 3),
            "benchmark": round(self.benchmark_score, 3),
        })

    def happen(self, event, **facts):
        """Detectors call this. One branch per rule: what the event changes, and whether the round is over."""
        if self.over:
            return
        if event == "brush_picked":
            self.tell(event, **facts)
        elif event == "brush_sweep":
            sample = facts["sample"]
            self.swept.add(sample)
            self.tell(event, **facts)
        elif event == "direct_dust_handling":
            sample = facts["sample"]
            if sample not in self.tainted:
                self.tainted.add(sample)
                self.tell(event, **facts)
        elif event == "sample_intake":
            sample = facts["sample"]
            if sample in self.accepted or sample in self.rejected:
                self.tell("sample_intake", sample=sample, duplicate=True)
                return
            if "tool_policy" not in self.off:
                reason = None
                if sample in self.tainted:
                    reason = "direct_dust_handling"
                elif sample not in self.swept:
                    reason = "not_swept"
                if reason is not None:
                    self.rejected.add(sample)
                    self.tell("sample_rejected", sample=sample, reason=reason)
                    return
            self.accepted.add(sample)
            self.source_score += float(facts.get("mass_g", 0.0))
            self.benchmark_score += float(self.number["benchmark_sample"])
            self.tell(
                "sample_accepted",
                sample=sample,
                slot=facts.get("slot"),
                mass_g=facts.get("mass_g"),
                total_g=round(self.source_score, 3),
                benchmark=round(self.benchmark_score, 3),
            )
        elif event == "latch_pressed":
            if self._latch_tried:
                return
            self._latch_tried = True
            travel = facts.get("travel_m", 0.0)
            if len(self.accepted) == self.number["sample_count"] and not self.sealed:
                self.sealed = True
                self.completed = True
                self.benchmark_score += float(self.number["benchmark_latch"])
                self.tell(
                    "batch_sealed",
                    travel_m=travel,
                    total_g=round(self.source_score, 3),
                    benchmark=100.0,
                )
                self.over = True
            else:
                self.tell(
                    "seal_refused",
                    reason="samples_missing",
                    accepted=len(self.accepted),
                )
        elif event == "sample_left_cell":
            self.tell(event, **facts)
        else:
            raise ValueError(f"unknown event: {event}")

    def tick(self, dt):
        """Call once per control step. Only the administrative stop runs with time."""
        if self.over:
            return
        self.seconds += dt
        if not self.completed and self.seconds + 1e-9 >= self.number["admin_limit_s"]:
            self.timed_out = True
            self.over = True
            self.tell("timed_out", limit_s=self.number["admin_limit_s"], clock="administrative")
