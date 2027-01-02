"""Rules of 7 Days to Die: Day-7 Blood Moon perimeter wall reinforcement.

Pure Python 3.9+ standard library only (no simulator imports). Events enter via
`happen()`, simulated time advances via `tick()`, and every scored event or loss
is recorded in `trace` with the updated score and reason.
"""

from __future__ import annotations

# (value_in_game, value_here, unit, origin)
NUMBERS = {
    "bays_total": (
        5,
        5,
        "bays",
        "own choice: five breached perimeter bays around the outpost courtyard",
    ),
    "panel_seated_xp": (
        100.0,
        100.0,
        "XP",
        "source: half of the 200 XP wood-block fortification upgrade in 7 Days to Die (seated step)",
    ),
    "bay_fortified_xp": (
        100.0,
        100.0,
        "XP",
        "source: second half of the 200 XP wood-block fortification upgrade (latched step)",
    ),
    "perimeter_seal_bonus_xp": (
        200.0,
        200.0,
        "XP",
        "own choice: completion bonus once all five perimeter bays are sealed before 22:00",
    ),
    "max_source_score_xp": (
        1200.0,
        1200.0,
        "XP",
        "derived: 5 * (100 + 100) + 200 XP",
    ),
    "blood_moon_deadline_s": (
        75.0,
        120.0,
        "s",
        "source+measured: 30 in-game minutes (21:30 to 22:00 at 60-min default day = 75 s) scaled by lambda=1.60 to sit cleanly between slowest win (93.16 s) and fastest lose_off (182.73 s) on dev seeds 0-7",
    ),
    "safety_timeout_s": (
        300.0,
        260.0,
        "s",
        "own choice: fallback ceiling when blood_moon_deadline is disabled (above slowest lose_off 200.61 s on dev seeds 0-7)",
    ),
    "latch_lock_angle_rad": (
        0.7854,
        0.7854,
        "rad",
        "own choice: 45 deg physical swing of each bay's hinged iron fortification crossbar",
    ),
    "seat_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: panel must rest stationary inside bay slot after gripper release",
    ),
    "latch_hold_s": (
        0.12,
        0.12,
        "s",
        "own choice: hinged iron latch must remain past 45 deg to lock",
    ),
    "floor_shove_dist_m": (
        0.60,
        0.60,
        "m",
        "own choice: maximum ungrasped horizontal slide of a panel before flagging floor shoving",
    ),
    "throw_speed_mps": (
        1.25,
        1.25,
        "m/s",
        "own choice: horizontal release speed threshold for ballistic panel throwing",
    ),
    "timber_panel_mass_kg": (
        0.65,
        0.65,
        "kg",
        "own choice: scaled reinforced timber barricade panel within Franka Panda 3 kg payload",
    ),
    "steel_panel_mass_kg": (
        1.15,
        1.15,
        "kg",
        "own choice: scaled forged-steel armor plate within Franka Panda 3 kg payload",
    ),
}

# Switchable rules for Check 2 and shortcut ablations
RULES = {
    "blood_moon_deadline": "The Day-7 22:00 Blood Moon horde strikes when the countdown expires, ending unsealed perimeter defenses.",
    "bay_latch_enforcement": "Each seated reinforcement panel must be physically locked by swinging its bay's hinged iron crossbar past 45 deg to count as fortified.",
    "handling_enforcement": "Panels may not be shoved along the floor without grasping or thrown ballistically.",
}


class Game:
    """State machine for 7 Days to Die perimeter fortification under Blood Moon time pressure."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = set(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}
        self.bays_total = int(self.number["bays_total"])
        self.deadline_s = float(self.number["blood_moon_deadline_s"])
        self.safety_timeout_s = float(self.number["safety_timeout_s"])

        self.seconds = 0.0
        self.score = 0.0
        self.completed = False
        self.timed_out = False
        self.over = False
        self.end_reason = ""

        # Per-bay state: bay_name -> seated panel name, fortified status, latched angle
        self.seated_bays: dict[str, str] = {}
        self.fortified_bays: dict[str, str] = {}
        self.latched_bays: set[str] = set()
        self.unlatched_violations: set[str] = set()
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def time_remaining_s(self) -> float:
        if "blood_moon_deadline" in self.off:
            return max(0.0, self.safety_timeout_s - self.seconds)
        return max(0.0, self.deadline_s - self.seconds)

    @property
    def in_game_clock_str(self) -> str:
        """Map elapsed seconds onto Day 7 21:30 -> 22:00 Blood Moon countdown."""
        frac = min(1.0, self.seconds / max(self.deadline_s, 1e-6))
        total_min = 21 * 60 + 30 + frac * 30.0
        hh = int(total_min // 60)
        mm = int(total_min % 60)
        return f"Day 7 {hh:02d}:{mm:02d}"

    @property
    def benchmark_score(self) -> float:
        max_xp = float(self.number["max_source_score_xp"])
        return round(max(0.0, min(100.0, 100.0 * self.score / max_xp)), 2)

    def _record(self, event: str, **info) -> None:
        entry = {"t": round(self.seconds, 3), "event": event, "score": round(self.score, 2)}
        for k, v in info.items():
            if v is not None:
                entry[k] = v
        self.trace.append(entry)

    def _check_perimeter_sealed(self) -> None:
        if len(self.fortified_bays) >= self.bays_total and not self.over:
            self.score += float(self.number["perimeter_seal_bonus_xp"])
            self.completed = True
            self.over = True
            self.end_reason = "All five perimeter wall bays reinforced and locked before Blood Moon."
            self._record(
                "perimeter_sealed",
                bays_fortified=len(self.fortified_bays),
                reason=self.end_reason,
            )

    def happen(self, event: str, **info) -> None:
        """Process one physical or action event emitted by detectors or robot skills."""
        if self.over:
            return

        if event in ("drive_arrived", "panel_picked_up", "panel_dropped"):
            self._record(event, **info)
            return

        if event == "panel_seated":
            bay = str(info["bay"])
            panel = str(info["panel"])
            material = str(info.get("material", "timber"))
            if bay in self.seated_bays:
                return
            self.seated_bays[bay] = panel
            self.score += float(self.number["panel_seated_xp"])
            self._record("panel_seated", bay=bay, panel=panel, material=material)

            # If bay_latch_enforcement is disabled (shortcut proof) OR latch already closed, bay fortifies immediately
            if "bay_latch_enforcement" in self.off or bay in self.latched_bays:
                self._fortify_bay(bay, panel, material)
            return

        if event == "latch_thrown":
            bay = str(info["bay"])
            angle_rad = info.get("angle_rad")
            if bay in self.latched_bays:
                return
            self.latched_bays.add(bay)
            self._record("latch_thrown", bay=bay, angle_rad=angle_rad)
            if bay in self.seated_bays and bay not in self.fortified_bays:
                panel = self.seated_bays[bay]
                mat = "steel" if panel.startswith("steel") else "timber"
                self._fortify_bay(bay, panel, mat)
            return

        if event == "bay_left_unlatched":
            bay = str(info["bay"])
            if bay in self.unlatched_violations or bay in self.latched_bays:
                return
            self.unlatched_violations.add(bay)
            if "bay_latch_enforcement" not in self.off:
                self.prohibited_events.append(event)
                self._record(
                    "bay_left_unlatched",
                    bay=bay,
                    reason="Robot departed a seated perimeter bay without locking its iron fortification latch.",
                )
            return

        if event in ("panel_shoved_on_floor", "panel_thrown"):
            if "handling_enforcement" not in self.off:
                self.prohibited_events.append(event)
                reason = (
                    "Panel was pushed across the floor without grasping."
                    if event == "panel_shoved_on_floor"
                    else "Panel was released ballistically instead of placed cleanly."
                )
                self._record(event, reason=reason, **info)
            return

        self._record(event, **info)

    def _fortify_bay(self, bay: str, panel: str, material: str) -> None:
        if bay in self.fortified_bays:
            return
        self.fortified_bays[bay] = panel
        self.score += float(self.number["bay_fortified_xp"])
        self._record("bay_fortified", bay=bay, panel=panel, material=material)
        self._check_perimeter_sealed()

    def tick(self, dt: float) -> None:
        """Advance simulation clock by `dt` seconds and check deadline rules."""
        if self.over:
            return
        self.seconds += float(dt)

        if "blood_moon_deadline" not in self.off:
            if self.seconds + 1e-9 >= self.deadline_s:
                self.timed_out = True
                self.over = True
                missing = self.bays_total - len(self.fortified_bays)
                self.end_reason = (
                    f"Day-7 22:00 Blood Moon horde arrived with {missing} of {self.bays_total} "
                    "perimeter bays still unfortified."
                )
                self._record(
                    "blood_moon_deadline",
                    bays_fortified=len(self.fortified_bays),
                    bays_seated=len(self.seated_bays),
                    reason=self.end_reason,
                )
                return

        if self.seconds + 1e-9 >= self.safety_timeout_s:
            self.timed_out = True
            self.over = True
            self.end_reason = "Safety time limit reached while blood_moon_deadline was disabled."
            self._record(
                "safety_timeout",
                bays_fortified=len(self.fortified_bays),
                reason=self.end_reason,
            )
