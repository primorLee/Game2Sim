"""Rules for Untitled Goose Game picnic heist. Pure stdlib, no simulator imports."""

from typing import Dict, Iterable, List, Optional, Tuple

ITEMS = ("sandwich", "apple", "carrot", "jam", "thermos")

# name: (number in the game, number here, unit, origin)
NUMBERS: Dict[str, Tuple[Optional[float], float, str, str]] = {
    "items": (8, 5, "items", "own choice, five distinct picnic items (sandwich, apple, carrot, jam, thermos)"),
    "gate_open_deg": (None, 60.0, "deg", "own choice, hinge angle that clears the 0.92 m doorway"),
    "faucet_press_m": (None, 0.012, "m", "own choice, downward plunger travel on garden hose faucet"),
    "distract_s": (None, 28.0, "s", "own choice, time gardener spends shutting off sprinkler after lure"),
    "gardener_sight_m": (None, 2.8, "m", "own choice, gardener vision reach across the garden yard"),
    "gardener_fov_half_deg": (None, 58.0, "deg", "own choice, half-angle of gardener vision cone"),
    "spot_hold_s": (None, 0.20, "s", "own choice, continuous sightline dwell before gardener shoos robot"),
    "settle_s": (None, 0.20, "s", "own choice, settling dwell on picnic blanket"),
    "time_limit": (None, 165.0, "s", "measured from dev seeds 16-23 (1.5x slowest win 107.22 s, rounded up)"),
}

RULES: Dict[str, str] = {
    "gardener_notice": "gardener spots and shoos the robot if seen inside the garden yard",
    "gate_only_delivery": "items passed over the low hedge instead of through the open gate earn no credit",
}


class Game:
    def __init__(self, off: Iterable[str] = ()):
        off_set = set(off)
        unknown = off_set - set(RULES)
        if unknown:
            raise ValueError("no such rule: " + ", ".join(sorted(unknown)))
        self.off = off_set
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds = 0.0
        self.gate_opened = False
        self.delivered = set()
        self.tainted = set()
        self.rejected = set()
        self.over = False
        self.completed = False
        self.timed_out = False
        self.events: List[dict] = []

    @property
    def score(self) -> int:
        """Game score: valid picnic items currently on the blanket (0 to 5)."""
        return len(self.delivered)

    @property
    def benchmark_score(self) -> float:
        """Finer score: equal weight on gate opening + 5 delivered items (0 to 100)."""
        total = 1 + int(self.number["items"])
        return round(100.0 * ((1 if self.gate_opened else 0) + len(self.delivered)) / total, 2)

    def tell(self, event: str, **facts) -> None:
        entry = {"t": round(self.seconds, 3), "event": event}
        entry.update(facts)
        entry["score"] = self.score
        self.events.append(entry)

    def _finish_if_done(self) -> None:
        need = int(self.number["items"])
        if len(self.delivered) >= need:
            self.over = True
            self.completed = True
            self.tell("completed", delivered=len(self.delivered), gate_opened=self.gate_opened)
        elif "gate_only_delivery" not in self.off:
            return
        return

    def happen(self, event: str, **facts) -> None:
        if self.over:
            return

        if event == "gate_opened":
            if not self.gate_opened:
                self.gate_opened = True
                self.tell("gate_opened", **facts)
            return

        if event == "over_hedge_pass":
            item = facts["item"]
            if "gate_only_delivery" in self.off:
                self.tell("gate_rule_bypassed", item=item)
            else:
                self.tainted.add(item)
                self.tell("over_hedge_pass", **facts)
            return

        if event == "item_delivered":
            item = facts["item"]
            if item in self.tainted and "gate_only_delivery" not in self.off:
                self.rejected.add(item)
                self.tell("delivery_rejected_over_hedge", item=item)
                if len(self.delivered) + len(self.rejected) >= int(self.number["items"]):
                    self.over = True
                    self.tell(
                        "picnic_invalid_over_hedge",
                        delivered=len(self.delivered),
                        rejected=len(self.rejected),
                    )
                return
            self.delivered.add(item)
            self.tell("item_delivered", **facts)
            self._finish_if_done()
            return

        if event == "item_removed":
            item = facts["item"]
            self.delivered.discard(item)
            self.tell("item_removed", **facts)
            return

        if event == "gardener_spotted":
            if "gardener_notice" in self.off:
                self.tell("gardener_sight_ignored", **facts)
                return
            self.tell("gardener_spotted", **facts)
            self.over = True
            return

        self.tell(event, **facts)

    def tick(self, dt: float) -> None:
        if self.over:
            return
        self.seconds += dt
        if self.seconds + 1e-6 >= self.number["time_limit"]:
            self.over = True
            self.timed_out = True
            self.tell(
                "time_limit_expired",
                delivered=len(self.delivered),
                gate_opened=self.gate_opened,
                limit_s=self.number["time_limit"],
            )
