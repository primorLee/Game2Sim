"""Rules for DREDGE 6x2 cargo hold packing task. Pure stdlib, no simulator imports."""

from typing import Dict, Iterable, List, Optional, Tuple

CATCH_ITEMS = ("crab_pot", "barracuda", "cod", "tackle_box", "bait_bucket", "specimen_jar")

# name: (number in the game, number here, unit, origin)
NUMBERS: Dict[str, Tuple[Optional[float], float, str, str]] = {
    "hold_cols": (5, 6, "cells", "own choice, 6x2 single-layer hold fits 2x2 + 3x1 + 2x1 + 3x(1x1) = 12 cells tightly"),
    "hold_rows": (3, 2, "cells", "own choice, two-row hold lets Stretch 3 reach south and north rows cleanly"),
    "cell_m": (None, 0.15, "m", "own choice, sized to fit multi-part maritime crates and Stretch 3 gripper clearance"),
    "hatch_open_deg": (None, 70.0, "deg", "own choice, hinged cargo hatch angle confirming hold is open for packing"),
    "hatch_closed_deg": (None, 12.0, "deg", "own choice, hinged cargo hatch must be shut within 12 deg before latching"),
    "latch_press_m": (None, 0.012, "m", "own choice, downward spring travel on the brass hatch latch"),
    "flat_z_tol_m": (None, 0.018, "m", "own choice, items resting >18 mm above flat deck height count as stacked over rim"),
    "settle_s": (None, 0.20, "s", "own choice, settling dwell after releasing an item in the cargo hold"),
    "time_limit": (None, 170.0, "s", "measured from dev seeds 16-23 (1.5x slowest win 110.46 s = 165.69 s, rounded up)"),
}

RULES: Dict[str, str] = {
    "single_layer_hold": "every catch item in the 6x2 trawler cargo hold must rest flat on the deck floor without stacking over the rim",
    "all_catch_required": "all six dock catch items must be packed inside the cargo hold before latching the hatch",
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
        self.hatch_opened = False
        self.packed_items: List[str] = []
        self.stacked_items: List[str] = []
        self.hatch_latched = False
        self.over = False
        self.completed = False
        self.timed_out = False
        self.events: List[dict] = []

    @property
    def score(self) -> int:
        """Game score: hatch opened (1) + packed items (0..6) + valid hatch latch (1), total 0..8."""
        return (1 if self.hatch_opened else 0) + len(self.packed_items) + (1 if self.hatch_latched else 0)

    @property
    def benchmark_score(self) -> float:
        """Finer score: equal weight across all 8 sub-goals (0 to 100)."""
        return round(100.0 * self.score / 8.0, 2)

    def tell(self, event: str, **facts) -> None:
        entry = {"t": round(self.seconds, 3), "event": event}
        entry.update(facts)
        entry["score"] = self.score
        self.events.append(entry)

    def happen(self, event: str, **facts) -> None:
        if self.over:
            return

        if event == "hatch_opened":
            if not self.hatch_opened:
                self.hatch_opened = True
                self.tell("hatch_opened", angle_deg=round(float(facts.get("angle_deg", 0.0)), 1))
            return

        if event == "item_packed":
            name = str(facts["name"])
            if name in CATCH_ITEMS and name not in self.packed_items:
                self.packed_items.append(name)
                self.tell("item_packed", item=name, count=len(self.packed_items))
            return

        if event == "latch_pressed":
            packed = set(facts.get("packed", self.packed_items))
            stacked = sorted(set(facts.get("stacked", ())))
            hatch_deg = float(facts.get("hatch_deg", 0.0))
            self.stacked_items = stacked
            if hatch_deg > self.number["hatch_closed_deg"]:
                self.tell(
                    "hatch_left_open",
                    angle_deg=round(hatch_deg, 1),
                    limit_deg=self.number["hatch_closed_deg"],
                )
                self.over = True
                return
            missing = sorted(set(CATCH_ITEMS) - packed)
            if missing and ("all_catch_required" not in self.off):
                self.tell("incomplete_cargo_latched", missing=missing, packed=sorted(packed))
                self.over = True
                return
            if stacked and ("single_layer_hold" not in self.off):
                self.tell("cargo_stacked_over_rim", stacked=stacked, packed=sorted(packed))
                self.over = True
                return
            self.hatch_latched = True
            self.completed = True
            self.over = True
            self.tell(
                "hatch_latched",
                packed_count=len(packed),
                stacked=stacked,
                hatch_deg=round(hatch_deg, 1),
                rule_bypassed=bool(missing or stacked),
            )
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
                packed_count=len(self.packed_items),
                limit_s=self.number["time_limit"],
            )
