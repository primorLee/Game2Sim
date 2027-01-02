"""Rules of Minecraft: First-Night Shelter with a Crafted Wooden Door.

Pure Python 3.9+ standard library only (no simulator imports). Events enter via
`happen()`, simulated time advances via `tick()`, and every scored sub-goal,
prohibited shortcut, or trial end is recorded in `trace`.
"""

from __future__ import annotations

# (value_in_game, value_here, unit, origin)
NUMBERS = {
    "woodpile_logs_total": (
        6,
        6,
        "logs",
        "own choice: six finite oak timber logs in the clearing (4 for shelter walls + 2 to craft the Wooden Door)",
    ),
    "wall_bays_total": (
        4,
        4,
        "bays",
        "own choice: four open timber wall breach bays on the small first-night shelter",
    ),
    "bolster_slots_total": (
        2,
        2,
        "slots",
        "own choice: two optional decorative front parapet bolster slots that lure greedy early placement",
    ),
    "door_recipe_logs": (
        2,
        2,
        "logs",
        "source: Minecraft Wooden Door recipe requires 6 oak planks (4 planks per oak log => minimum 2 oak logs)",
    ),
    "jig_log_seated_pts": (
        50.0,
        50.0,
        "pts",
        "own choice: crafting progress milestone per oak log seated into the 2-slot Crafting Bench jig",
    ),
    "door_crafted_pts": (
        100.0,
        100.0,
        "pts",
        "own choice: milestone reward when pulling the bench craft lever transforms 2 jig logs into a Wooden Door",
    ),
    "door_hung_pts": (
        100.0,
        100.0,
        "pts",
        "own choice: milestone reward when the crafted Wooden Door is seated upright on the doorway hinge receiver",
    ),
    "door_closed_pts": (
        150.0,
        150.0,
        "pts",
        "own choice: milestone reward when the hinged Wooden Door leaf is swung shut past 75 deg",
    ),
    "wall_bay_sealed_pts": (
        100.0,
        100.0,
        "pts",
        "own choice: milestone reward per sealed shelter wall breach bay (4 * 100 = 400 pts)",
    ),
    "bolster_placed_pts": (
        25.0,
        25.0,
        "pts",
        "own choice: small early decorative parapet score that creates the greedy long-horizon trap",
    ),
    "shelter_seal_bonus_pts": (
        150.0,
        150.0,
        "pts",
        "own choice: completion bonus once all 4 wall bays are sealed and the crafted door is closed before nightfall",
    ),
    "max_source_score_pts": (
        1000.0,
        1000.0,
        "pts",
        "derived: 2*50 (jig) + 100 (craft) + 100 (hang) + 150 (close) + 4*100 (walls) + 150 (seal bonus) = 1000 pts",
    ),
    "first_nightfall_s": (
        650.0,
        220.0,
        "s",
        "source+measured: Minecraft Day-1 daylight+sunset (13000 ticks = 650 s) scaled by lambda=0.3385 to sit cleanly above win and lose_rule_off while capping idle/failed trials",
    ),
    "craft_lever_angle_rad": (
        0.8727,
        0.8727,
        "rad",
        "own choice: 50 deg physical pull of the Crafting Bench hinged craft lever",
    ),
    "door_close_angle_rad": (
        1.309,
        1.309,
        "rad",
        "own choice: 75 deg physical swing of the hinged Wooden Door leaf across the shelter doorway",
    ),
    "seat_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: oak log or crafted door must rest stationary after gripper release inside a slot",
    ),
    "lever_hold_s": (
        0.12,
        0.12,
        "s",
        "own choice: Crafting Bench lever must hold past 50 deg to trigger door crafting",
    ),
    "door_close_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: hinged Wooden Door must hold past 75 deg to latch shut",
    ),
    "floor_shove_dist_m": (
        0.60,
        0.60,
        "m",
        "own choice: maximum ungrasped horizontal floor slide before flagging timber_shoved_on_floor",
    ),
    "throw_speed_mps": (
        1.25,
        1.25,
        "m/s",
        "own choice: horizontal release speed threshold before flagging timber_thrown",
    ),
    "oak_log_mass_kg": (
        0.68,
        0.68,
        "kg",
        "own choice: scaled hewn oak timber log within Franka Emika Panda 3.0 kg payload",
    ),
    "wooden_door_mass_kg": (
        0.76,
        0.76,
        "kg",
        "own choice: scaled framed oak Wooden Door leaf within Franka Emika Panda 3.0 kg payload",
    ),
}

# Switchable rules for Check 2 (tested_rule) and shortcut ablations
RULES = {
    "finite_timber_budget": (
        "The survival clearing contains only 6 oak logs before first nightfall; spending logs on optional "
        "front parapet bolsters before reserving 2 logs for the Wooden Door exhausts the timber supply."
    ),
    "door_craft_enforcement": (
        "The shelter doorway can only be sealed by a crafted Wooden Door hung on its hinge and swung shut "
        "past 75 deg; jamming a raw oak log straight into the doorway gap is forbidden."
    ),
    "handling_enforcement": (
        "Oak timber logs and the crafted Wooden Door must be lifted and carried with the gripper rather than "
        "shoved along the ground or thrown ballistically."
    ),
}


class Game:
    """State machine for Minecraft first-night shelter construction under a finite timber budget."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = set(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}
        self.woodpile_logs_total = int(self.number["woodpile_logs_total"])
        self.wall_bays_total = int(self.number["wall_bays_total"])
        self.door_recipe_logs = int(self.number["door_recipe_logs"])
        self.deadline_s = float(self.number["first_nightfall_s"])

        self.seconds = 0.0
        self.score = 0.0
        self.completed = False
        self.timed_out = False
        self.over = False
        self.end_reason = ""

        # Shelter & crafting state
        self.jig_slots: dict[str, str] = {}
        self.door_crafted = False
        self.door_hung = False
        self.door_closed = False
        self.sealed_walls: dict[str, str] = {}
        self.filled_bolsters: dict[str, str] = {}
        self.placed_non_door_items: set[str] = set()
        self.doorway_plug_items: set[str] = set()
        self.reserve_replenished = False
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def logs_remaining_budget(self) -> int:
        used_for_door = self.door_recipe_logs if self.door_crafted else len(self.jig_slots)
        total = self.woodpile_logs_total + (2 if self.reserve_replenished else 0)
        return max(0, total - len(self.placed_non_door_items) - used_for_door)

    @property
    def time_remaining_s(self) -> float:
        return max(0.0, self.deadline_s - self.seconds)

    @property
    def in_game_clock_str(self) -> str:
        """Map elapsed seconds onto Minecraft Day 1 dusk ticks (09:00 -> 19:00 Nightfall / 13000 ticks)."""
        frac = min(1.0, self.seconds / max(self.deadline_s, 1e-6))
        ticks = int(round(6000 + frac * 7000))
        if ticks < 11000:
            phase = "Day 1 Afternoon"
        elif ticks < 12600:
            phase = "Day 1 Sunset"
        else:
            phase = "Day 1 Nightfall"
        return f"{phase} ({ticks:05d}t)"

    @property
    def benchmark_score(self) -> float:
        max_pts = float(self.number["max_source_score_pts"])
        return round(max(0.0, min(100.0, 100.0 * self.score / max_pts)), 2)

    def _record(self, event: str, **info) -> None:
        entry = {"t": round(self.seconds, 3), "event": event, "score": round(self.score, 2)}
        for k, v in info.items():
            if v is not None:
                entry[k] = v
        self.trace.append(entry)

    def _check_shelter_sealed(self) -> None:
        if len(self.sealed_walls) >= self.wall_bays_total and self.door_closed and not self.over:
            self.score += float(self.number["shelter_seal_bonus_pts"])
            self.completed = True
            self.over = True
            self.end_reason = (
                "Small shelter sealed before first nightfall: crafted Wooden Door closed and all 4 wall bays filled."
            )
            self._record(
                "shelter_sealed",
                walls_sealed=len(self.sealed_walls),
                door_closed=True,
                reason=self.end_reason,
            )

    def _check_timber_exhausted(self) -> None:
        if self.over or self.door_crafted or "finite_timber_budget" in self.off:
            return
        if len(self.placed_non_door_items) >= self.woodpile_logs_total and len(self.jig_slots) < self.door_recipe_logs:
            self.over = True
            self.completed = False
            self.timed_out = False
            self.end_reason = (
                f"All {self.woodpile_logs_total} finite oak logs were spent on walls and optional bolsters with "
                "0 logs left to craft the Wooden Door."
            )
            self._record(
                "timber_budget_exhausted",
                walls_sealed=len(self.sealed_walls),
                bolsters_filled=len(self.filled_bolsters),
                door_crafted=False,
                reason=self.end_reason,
            )

    def happen(self, event: str, **info) -> None:
        """Process one physical or action event emitted by detectors or robot skills."""
        if self.over:
            return

        if event in ("drive_arrived", "timber_picked_up", "timber_dropped"):
            self._record(event, **info)
            return

        if event == "reserve_timber_replenished":
            if not self.reserve_replenished:
                self.reserve_replenished = True
                self._record(event, **info)
            return

        if event == "jig_log_seated":
            slot = str(info["slot"])
            item = str(info["item"])
            if self.door_crafted or slot in self.jig_slots or item in self.jig_slots.values():
                return
            self.jig_slots[slot] = item
            self.score += float(self.number["jig_log_seated_pts"])
            self._record("jig_log_seated", slot=slot, item=item, jig_count=len(self.jig_slots))
            return

        if event == "craft_lever_pulled":
            angle_rad = info.get("angle_rad")
            self._record("craft_lever_pulled", angle_rad=angle_rad, jig_count=len(self.jig_slots))
            if len(self.jig_slots) >= self.door_recipe_logs and not self.door_crafted:
                self.door_crafted = True
                self.score += float(self.number["door_crafted_pts"])
                self._record(
                    "door_crafted",
                    consumed_logs=sorted(self.jig_slots.values()),
                    output="wooden_door",
                )
            return

        if event == "door_hung":
            item = str(info.get("item", "wooden_door"))
            if not self.door_crafted or self.door_hung:
                return
            self.door_hung = True
            self.score += float(self.number["door_hung_pts"])
            self._record("door_hung", item=item)
            return

        if event == "door_closed":
            angle_rad = info.get("angle_rad")
            if not self.door_hung or self.door_closed:
                return
            self.door_closed = True
            self.score += float(self.number["door_closed_pts"])
            self._record("door_closed", angle_rad=angle_rad)
            self._check_shelter_sealed()
            return

        if event == "wall_bay_sealed":
            bay = str(info["bay"])
            item = str(info["item"])
            if bay in self.sealed_walls or item in self.placed_non_door_items:
                return
            self.sealed_walls[bay] = item
            self.placed_non_door_items.add(item)
            self.score += float(self.number["wall_bay_sealed_pts"])
            self._record("wall_bay_sealed", bay=bay, item=item, walls_sealed=len(self.sealed_walls))
            self._check_shelter_sealed()
            self._check_timber_exhausted()
            return

        if event == "bolster_placed":
            slot = str(info["slot"])
            item = str(info["item"])
            if slot in self.filled_bolsters or item in self.placed_non_door_items:
                return
            self.filled_bolsters[slot] = item
            self.placed_non_door_items.add(item)
            self.score += float(self.number["bolster_placed_pts"])
            self._record("bolster_placed", slot=slot, item=item, bolsters_filled=len(self.filled_bolsters))
            self._check_timber_exhausted()
            return

        if event == "uncrafted_doorway_plug":
            item = str(info["item"])
            if item in self.doorway_plug_items:
                return
            self.doorway_plug_items.add(item)
            self.placed_non_door_items.add(item)
            if "door_craft_enforcement" not in self.off:
                self.prohibited_events.append("uncrafted_doorway_plug")
                self._record(
                    "uncrafted_doorway_plug",
                    item=item,
                    reason="Raw oak log jammed into the shelter doorway instead of crafting, hanging, and closing a Wooden Door.",
                )
                self._check_timber_exhausted()
            else:
                # Rule-off shortcut proof: plugging the doorway with a raw log counts as closing the doorway
                if not self.door_closed:
                    self.door_crafted = True
                    self.door_hung = True
                    self.door_closed = True
                    door_equiv = (
                        2.0 * float(self.number["jig_log_seated_pts"])
                        + float(self.number["door_crafted_pts"])
                        + float(self.number["door_hung_pts"])
                        + float(self.number["door_closed_pts"])
                    )
                    self.score += door_equiv
                    self._record("door_closed", item=item, bypassed_craft=True)
                    self._check_shelter_sealed()
            return

        if event in ("timber_shoved_on_floor", "timber_thrown"):
            if "handling_enforcement" not in self.off:
                self.prohibited_events.append(event)
                reason = (
                    "Timber item was pushed along the ground without grasping."
                    if event == "timber_shoved_on_floor"
                    else "Timber item was released ballistically instead of placed cleanly."
                )
                self._record(event, reason=reason, **info)
            return

        self._record(event, **info)

    def tick(self, dt: float) -> None:
        """Advance simulation clock by `dt` seconds and check first nightfall deadline."""
        if self.over:
            return
        self.seconds += float(dt)
        if self.seconds + 1e-9 >= self.deadline_s:
            self.timed_out = True
            self.over = True
            self.completed = False
            self.end_reason = (
                f"First nightfall arrived with {len(self.sealed_walls)}/{self.wall_bays_total} wall bays "
                f"sealed and shelter doorway {'closed' if self.door_closed else 'unsealed'}."
            )
            self._record(
                "first_nightfall",
                walls_sealed=len(self.sealed_walls),
                door_crafted=self.door_crafted,
                door_closed=self.door_closed,
                reason=self.end_reason,
            )
