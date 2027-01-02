"""Rules for Animal Crossing: New Horizons DIY bench task. Pure stdlib, no simulator imports."""

from typing import Dict, Iterable, List, Optional, Tuple

FORAGE_ITEMS = ("branch_1", "branch_2", "stone_1")
WOOD_ITEMS = ("wood_1", "wood_2", "wood_3")

# name: (number in the game, number here, unit, origin)
NUMBERS: Dict[str, Tuple[Optional[float], float, str, str]] = {
    "axe_branches": (5, 2, "branches", "own choice, simplified from 5x tree branch + 1x stone to keep pick-and-place compact"),
    "axe_stones": (1, 1, "stone", "source: Nookipedia flimsy axe recipe (5x branch, 1x stone)"),
    "wood_for_chair": (6, 3, "wood", "own choice, scaled from 6x wood in wooden chair recipe to match 3 tree strikes"),
    "button_press_m": (None, 0.012, "m", "own choice, downward plunger travel on DIY craft button"),
    "tree_strike_m": (None, 0.012, "m", "own choice, horizontal pad travel for each tree chop"),
    "settle_s": (None, 0.20, "s", "own choice, settling dwell on patio mat"),
    "time_limit": (None, 185.0, "s", "measured from dev seeds 16-23 (1.5x slowest win 122.57 s, rounded up)"),
}

RULES: Dict[str, str] = {
    "axe_required_for_wood": "chopping wood from the tree requires holding a crafted flimsy axe",
    "chair_recipe_required": "the wooden chair must be crafted from three harvested wood logs before patio delivery",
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
        self.axe_crafted = False
        self.wood_harvested = 0
        self.chair_crafted = False
        self.chair_delivered = False
        self.over = False
        self.completed = False
        self.timed_out = False
        self.events: List[dict] = []

    @property
    def score(self) -> int:
        """Game score: completed crafting/gathering milestones (0 to 6)."""
        return (
            (1 if self.axe_crafted else 0)
            + self.wood_harvested
            + (1 if self.chair_crafted else 0)
            + (1 if self.chair_delivered else 0)
        )

    @property
    def benchmark_score(self) -> float:
        """Finer score: equal weight across all 6 sub-goals (0 to 100)."""
        return round(100.0 * self.score / 6.0, 2)

    def tell(self, event: str, **facts) -> None:
        entry = {"t": round(self.seconds, 3), "event": event}
        entry.update(facts)
        entry["score"] = self.score
        self.events.append(entry)

    def happen(self, event: str, **facts) -> None:
        if self.over:
            return

        if event == "craft_pressed":
            axe_pad = set(facts.get("axe_pad", ()))
            wood_pad = set(facts.get("wood_pad", ()))
            if not self.axe_crafted and set(FORAGE_ITEMS).issubset(axe_pad):
                self.axe_crafted = True
                self.tell("axe_crafted", items=sorted(axe_pad))
                return
            if not self.chair_crafted and set(WOOD_ITEMS).issubset(wood_pad):
                need_wood = int(self.number["wood_for_chair"])
                if self.wood_harvested >= need_wood:
                    self.chair_crafted = True
                    self.tell("chair_crafted", items=sorted(wood_pad))
                else:
                    self.tell(
                        "craft_failed_unharvested_wood",
                        wood_harvested=self.wood_harvested,
                        wood_needed=need_wood,
                    )
                    self.over = True
                return
            self.tell("craft_noop", axe_pad=sorted(axe_pad), wood_pad=sorted(wood_pad))
            return

        if event == "tree_struck":
            holding_axe = bool(facts.get("holding_axe", False))
            need_wood = int(self.number["wood_for_chair"])
            can_chop = (self.axe_crafted and holding_axe) or ("axe_required_for_wood" in self.off)
            if not can_chop:
                self.tell("bare_hand_strike", axe_crafted=self.axe_crafted, holding_axe=holding_axe)
                return
            if self.wood_harvested < need_wood:
                self.wood_harvested += 1
                self.tell(
                    "wood_chopped",
                    count=self.wood_harvested,
                    with_axe=bool(self.axe_crafted and holding_axe),
                )
            return

        if event == "chair_on_patio":
            if self.chair_crafted or ("chair_recipe_required" in self.off):
                self.chair_delivered = True
                self.completed = True
                self.over = True
                self.tell("chair_delivered", recipe_bypassed=not self.chair_crafted)
            else:
                self.tell("uncrafted_chair_delivered", axe_crafted=self.axe_crafted, wood_harvested=self.wood_harvested)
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
                axe_crafted=self.axe_crafted,
                wood_harvested=self.wood_harvested,
                chair_crafted=self.chair_crafted,
                limit_s=self.number["time_limit"],
            )
