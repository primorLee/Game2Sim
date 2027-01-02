"""Rules of ARK: Survival Ascended tropical beach shelter construction under dinosaur patrol.

Pure Python 3.9+ standard library only (no simulator imports). Physical events
enter via `happen()`, simulated time advances via `tick()`, and every scored
sub-goal, dinosaur aggro/attack, violation, or ending is recorded in `trace`.
"""

from __future__ import annotations

# (value_in_game, value_here, unit, origin)
NUMBERS = {
    "wall_beams_total": (
        4,
        4,
        "beams",
        "own choice: four driftwood timber/thatch wall beams forming the beach-camp shelter wall",
    ),
    "door_panels_total": (
        1,
        1,
        "panel",
        "source+own choice: one woven thatch door panel closing the shelter entrance (ARK Thatch Door)",
    ),
    "wall_beam_seated_xp": (
        100.0,
        100.0,
        "XP",
        "source+own choice: scaled building XP for crafting and seating each beach shelter wall beam",
    ),
    "door_panel_seated_xp": (
        150.0,
        150.0,
        "XP",
        "source+own choice: scaled building XP for seating the woven thatch doorway panel",
    ),
    "campfire_ignited_xp": (
        100.0,
        100.0,
        "XP",
        "source+own choice: scaled survival XP for igniting the beach campfire before nightfall (ARK Campfire)",
    ),
    "shelter_secured_bonus_xp": (
        150.0,
        150.0,
        "XP",
        "own choice: camp-secured completion XP awarded once all 5 panels are seated, the beach campfire is ignited, and the physical wooden door-bar latch is thrown",
    ),
    "max_source_score_xp": (
        800.0,
        800.0,
        "XP",
        "derived: 4 * 100 + 150 + 100 + 150 XP = 800 XP",
    ),
    "dusk_time_limit_s": (
        210.0,
        210.0,
        "s",
        "source+measured: 3.5 in-game dusk hours (17:30 sunset to 21:00 nightfall at ARK 1x ~60 min day cycle = 210 s, lambda=1.00) calibrated on dev seeds 0-7",
    ),
    "safety_timeout_s": (
        280.0,
        280.0,
        "s",
        "own choice: fallback ceiling when dusk_time_limit is disabled",
    ),
    "latch_lock_angle_rad": (
        0.7854,
        0.7854,
        "rad",
        "own choice: 45 deg physical swing of the hinged wooden doorway security bar latch",
    ),
    "latch_hold_s": (
        0.12,
        0.12,
        "s",
        "own choice: continuous hold past 45 deg to engage the wooden doorway security bar latch",
    ),
    "campfire_strike_dist_m": (
        0.20,
        0.20,
        "m",
        "own choice: horizontal push distance along the 0.26 m stone hearth rail to strike flint sparks and ignite the beach campfire",
    ),
    "campfire_strike_hold_s": (
        0.12,
        0.12,
        "s",
        "own choice: continuous hold at the flint strike anvil to confirm beach campfire ignition",
    ),
    "campfire_striker_mass_kg": (
        1.15,
        1.15,
        "kg",
        "own choice: sliding flint-striker carriage pushed non-prehensilely along the beach campfire hearth rail",
    ),
    "slot_settle_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: continuous stationary upright rest inside a shelter foundation slot to count as seated",
    ),
    "dinosaur_aggro_radius_m": (
        4.10,
        4.10,
        "m",
        "own choice: unobstructed line-of-sight territorial aggro radius of the roaming Raptor inside the central sandy corridor",
    ),
    "dinosaur_attack_radius_m": (
        0.88,
        0.88,
        "m",
        "own choice: physical pounce/contact attack radius of the Territorial Raptor ending the trial",
    ),
    "dinosaur_attack_hold_s": (
        0.05,
        0.05,
        "s",
        "own choice: continuous attack-overlap duration before dinosaur_attack ends the trial",
    ),
    "floor_shove_dist_m": (
        0.65,
        0.65,
        "m",
        "own choice: maximum ungrasped horizontal slide of shelter material across the beach sand before flagging floor shoving",
    ),
    "throw_speed_mps": (
        1.20,
        1.20,
        "m/s",
        "own choice: horizontal ballistic release speed threshold flagging prohibited material throwing",
    ),
    "wall_beam_mass_kg": (
        0.58,
        0.58,
        "kg",
        "own choice: scaled driftwood timber wall beam mass inside shared 3.0 kg robot arm payload",
    ),
    "door_panel_mass_kg": (
        0.68,
        0.68,
        "kg",
        "own choice: scaled woven thatch door panel mass inside shared 3.0 kg robot arm payload",
    ),
}

# Switchable rules for Check 2 and shortcut ablations
RULES = {
    "dinosaur_aggro_enforcement": (
        "The roaming Territorial Raptor patrols the central direct sandy corridor, aggroing and "
        "attacking any survivor spotted unobstructed in its hunting lane."
    ),
    "shelter_latch_enforcement": (
        "After seating all four wall beams and the woven thatch door panel, the physical hinged "
        "wooden security bar across the doorway must be swung past 45 deg to secure the shelter; "
        "departing unlatched logs prohibited event `shelter_left_unlatched`."
    ),
    "handling_enforcement": (
        "Shelter wall beams and door panels may not be ballistically thrown or shoved ungrasped "
        "along the beach sand."
    ),
    "dusk_time_limit": (
        "The island dusk timer (17:30 sunset to 21:00 nightfall) ends the trial at nightfall if camp is not secured."
    ),
}


class Game:
    """State machine for ARK: Survival Ascended beach-camp shelter building under dinosaur patrol."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = set(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}
        self.wall_beams_total = int(self.number["wall_beams_total"])
        self.door_panels_total = int(self.number["door_panels_total"])
        self.slots_total = self.wall_beams_total + self.door_panels_total
        self.max_score = float(self.number["max_source_score_xp"])
        self.dusk_time_limit_s = float(self.number["dusk_time_limit_s"])
        self.safety_timeout_s = float(self.number["safety_timeout_s"])

        self.seconds = 0.0
        self.score = 0.0
        self.completed = False
        self.timed_out = False
        self.over = False
        self.end_reason = ""

        # Shelter build, beach campfire, doorway latch, and dinosaur aggro state
        self.seated_slots: dict[str, str] = {}
        self.seated_materials: set[str] = set()
        self.campfire_ignited = False
        self.shelter_latched = False
        self.dinosaur_aggroed = False
        self.disqualified_materials: set[str] = set()
        self.unlatched_violation_logged = False
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def benchmark_score(self) -> float:
        """Normalized 0..100 score proportional to building XP earned (0..800 XP)."""
        return round(max(0.0, min(100.0, 100.0 * self.score / max(self.max_score, 1e-6))), 2)

    @property
    def time_remaining_s(self) -> float:
        if "dusk_time_limit" in self.off:
            return max(0.0, self.safety_timeout_s - self.seconds)
        return max(0.0, self.dusk_time_limit_s - self.seconds)

    @property
    def clock_str(self) -> str:
        """Map elapsed seconds onto ARK island dusk clock 17:30 -> 21:00 (3.5 in-game hours)."""
        frac = min(1.0, self.seconds / max(self.dusk_time_limit_s, 1e-6))
        total_min = 17 * 60 + 30 + frac * 210.0
        hh = int(total_min // 60)
        mm = int(total_min % 60)
        return f"Day 1 {hh:02d}:{mm:02d}"

    @property
    def all_panels_seated(self) -> bool:
        return len(self.seated_slots) >= self.slots_total

    def _record(self, event: str, **info) -> None:
        entry = {"t": round(self.seconds, 3), "event": event, "score": round(self.score, 2)}
        for k, v in info.items():
            if v is not None:
                entry[k] = v
        self.trace.append(entry)

    def _check_shelter_secured(self) -> None:
        if self.over or not (self.all_panels_seated and self.campfire_ignited):
            return
        if self.shelter_latched or "shelter_latch_enforcement" in self.off:
            self.score += float(self.number["shelter_secured_bonus_xp"])
            self.completed = True
            self.timed_out = False
            self.over = True
            if self.shelter_latched:
                self.end_reason = (
                    f"Beach shelter framed ({self.wall_beams_total} timber wall beams + "
                    f"1 woven thatch door), beach campfire ignited, and doorway security bar latched before nightfall."
                )
            else:
                self.end_reason = (
                    "All 5 beach shelter panels seated and beach campfire ignited with shelter_latch_enforcement disabled."
                )
            self._record(
                "shelter_secured",
                slots_seated=len(self.seated_slots),
                campfire_ignited=bool(self.campfire_ignited),
                latched=bool(self.shelter_latched),
                reason=self.end_reason,
            )

    def happen(self, event: str, **info) -> None:
        """Process one physical or action event emitted by detectors or robot skills."""
        if self.over:
            return

        if event in (
            "drive_arrived",
            "material_picked_up",
            "material_dropped",
            "patrol_clearance_wait",
        ):
            self._record(event, **info)
            return

        if event == "dinosaur_aggro":
            if "dinosaur_aggro_enforcement" not in self.off and not self.dinosaur_aggroed:
                self.dinosaur_aggroed = True
                self._record(
                    "dinosaur_aggro",
                    reason="Roaming Territorial Raptor spotted survivor unobstructed in the central beach corridor.",
                    **info,
                )
            return

        if event == "dinosaur_attack":
            if "dinosaur_aggro_enforcement" not in self.off:
                self.completed = False
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Attacked by the roaming Territorial Raptor in the central sandy beach corridor."
                )
                self._record("dinosaur_attack", reason=self.end_reason, **info)
            return

        if event == "panel_seated":
            slot = str(info["slot"])
            material = str(info["material"])
            kind = str(info.get("kind", "door_panel" if material.startswith("door") else "wall_beam"))
            if slot in self.seated_slots or material in self.seated_materials:
                return
            if material in self.disqualified_materials and "handling_enforcement" not in self.off:
                self._record(
                    "material_throw_rejected",
                    slot=slot,
                    material=material,
                    kind=kind,
                    reason="Ballistically thrown shelter material was disqualified (0 XP).",
                )
                return
            pts = float(
                self.number["door_panel_seated_xp"]
                if kind == "door_panel"
                else self.number["wall_beam_seated_xp"]
            )
            self.seated_slots[slot] = material
            self.seated_materials.add(material)
            self.score += pts
            self._record(
                "panel_seated",
                slot=slot,
                material=material,
                kind=kind,
                xp=pts,
            )
            self._check_shelter_secured()
            return

        if event == "campfire_ignited":
            if not self.campfire_ignited:
                self.campfire_ignited = True
                pts = float(self.number["campfire_ignited_xp"])
                self.score += pts
                self._record("campfire_ignited", xp=pts, **info)
                self._check_shelter_secured()
            return

        if event == "shelter_latch_thrown":
            if not self.shelter_latched:
                self.shelter_latched = True
                self._record("shelter_latch_thrown", **info)
                self._check_shelter_secured()
            return

        if event == "shelter_left_unlatched":
            if "shelter_latch_enforcement" not in self.off:
                if self.unlatched_violation_logged or self.shelter_latched:
                    return
                self.unlatched_violation_logged = True
                self.prohibited_events.append("shelter_left_unlatched")
                self._record(
                    "shelter_left_unlatched",
                    slots_seated=len(self.seated_slots),
                    reason="Survivor departed the framed beach shelter without throwing the physical wooden doorway security bar latch.",
                )
            return

        if event in ("material_thrown", "material_shoved_on_floor"):
            material = str(info.get("material", ""))
            if "handling_enforcement" not in self.off:
                self.prohibited_events.append(event)
                if event == "material_thrown" and material:
                    self.disqualified_materials.add(material)
                reason = (
                    "Shelter material was shoved ungrasped along the beach sand."
                    if event == "material_shoved_on_floor"
                    else "Shelter material was released ballistically instead of carried and seated cleanly."
                )
                self._record(event, reason=reason, **info)
            return

        self._record(event, **info)

    def tick(self, dt: float) -> None:
        """Advance island dusk clock by `dt` seconds and check nightfall expiration."""
        if self.over:
            return
        self.seconds += float(dt)

        if "dusk_time_limit" not in self.off:
            if self.seconds + 1e-9 >= self.dusk_time_limit_s:
                self.timed_out = True
                self.over = True
                self.completed = False
                missing = self.slots_total - len(self.seated_slots)
                fire_note = "lit" if self.campfire_ignited else "unlit"
                latch_note = "latched" if self.shelter_latched else "unlatched"
                self.end_reason = (
                    f"Island dusk timer ({self.dusk_time_limit_s:.0f} s) expired at nightfall with "
                    f"{len(self.seated_slots)}/{self.slots_total} panels seated ({missing} missing, campfire {fire_note}, doorway {latch_note})."
                )
                self._record(
                    "nightfall_timeout",
                    slots_seated=len(self.seated_slots),
                    campfire_ignited=bool(self.campfire_ignited),
                    latched=bool(self.shelter_latched),
                    reason=self.end_reason,
                )
                return

        if self.seconds + 1e-9 >= self.safety_timeout_s:
            self.timed_out = True
            self.over = True
            self.completed = False
            self.end_reason = "Safety time limit reached while dusk_time_limit was disabled."
            self._record(
                "safety_timeout",
                slots_seated=len(self.seated_slots),
                latched=bool(self.shelter_latched),
                reason=self.end_reason,
            )
