"""Pure-Python rules state machine for DayZ quiet village scavenging.

Zero simulator imports — runs on Python 3.9+ stdlib (`python -S`). Every rule
number, unit, and origin matches `RULES.md`.
"""

from __future__ import annotations

SUPPLY_NAMES = ("food_1", "food_2", "med_1", "tool_1")
DOOR_NAMES = ("door_1", "door_2")

# name: (number in the game, number here, unit, origin)
NUMBERS = {
    "time_scale": (
        1.0,
        0.20,
        "x",
        "measured: scaling factor mapping DayZ ~20-minute dusk scavenging window (1200 s) to 240.0 s trial clock",
    ),
    "extraction_window_s": (
        1200.0,
        240.0,
        "s",
        "source: DayZ Wiki (Day/Night Cycle, ~20 min dusk twilight before nightfall) scaled by 0.20x and calibrated on dev seeds 0..15",
    ),
    "safety_timeout_s": (
        None,
        360.0,
        "s",
        "own choice: simulator safety cap when extraction_window_clock is switched off",
    ),
    "supply_count": (
        4,
        4,
        "items",
        "own choice: 4 essential Chernarus survival supplies (food_1, food_2, med_1, tool_1)",
    ),
    "supply_packed_score": (
        None,
        25.0,
        "pts",
        "own choice: +25 survival score per essential supply seated cleanly upright in the Extraction Stash Crate (100 max)",
    ),
    "stealth_extraction_bonus": (
        None,
        20.0,
        "pts",
        "own choice: +20 stealth-extraction completion bonus when all 4 supplies are packed without overrun (120 max)",
    ),
    "max_health": (
        100,
        100,
        "HP",
        "source: DayZ Wiki (Health), starting Survivor health pool (100 HP)",
    ),
    "infected_strike_damage": (
        50,
        50,
        "HP",
        "own choice: 2 close melee strikes from an alerted Infected overrun the survivor (100 -> 0 HP)",
    ),
    "sight_reach_m": (
        25.0,
        3.50,
        "m",
        "source: DayZ Wiki (Infected stealth sightcone), scaled to compact village arena (12.0 m x 9.6 m)",
    ),
    "sight_half_angle_deg": (
        55.0,
        52.0,
        "deg",
        "source: DayZ Wiki (Infected forward field of view), 104 deg total forward vision cone",
    ),
    "proximity_alert_radius_m": (
        None,
        1.65,
        "m",
        "own choice: close proximity / movement-noise alert radius around the patrolling Infected",
    ),
    "proximity_quiet_radius_m": (
        None,
        1.20,
        "m",
        "own choice: point-blank proximity alert radius even when stationary",
    ),
    "quiet_speed_mps": (
        None,
        0.25,
        "m/s",
        "own choice: robot base speeds above this trigger the wider movement-noise proximity radius",
    ),
    "spot_hold_s": (
        None,
        0.18,
        "s",
        "own choice: continuous sight or proximity exposure before infected_spotted fires",
    ),
    "alert_warning_s": (
        None,
        0.65,
        "s",
        "own choice: brief turn-and-aggro warning pause between infected_spotted and infected_chase_started",
    ),
    "strike_cooldown_s": (
        None,
        1.35,
        "s",
        "own choice: minimum interval between consecutive Infected melee strikes",
    ),
    "strike_stun_s": (
        None,
        0.85,
        "s",
        "own choice: brief stagger & gripper release duration when struck by an Infected",
    ),
    "chase_forget_s": (
        None,
        4.50,
        "s",
        "own choice: continuous unseen/unheard time before a chasing Infected returns to patrol",
    ),
    "door_open_angle_rad": (
        None,
        0.96,
        "rad",
        "own choice: 55 deg outward swing required on a hinged cottage door to register cottage_door_opened",
    ),
    "door_open_hold_s": (
        None,
        0.10,
        "s",
        "own choice: dwell past 55 deg before cottage_door_opened fires",
    ),
    "pack_hold_s": (
        None,
        0.15,
        "s",
        "own choice: stationary upright rest dwell inside a stash crate slot to confirm supply_packed",
    ),
    "pack_max_tilt_deg": (
        None,
        22.0,
        "deg",
        "own choice: maximum upright tilt angle for a cleanly packed supply inside the Extraction Stash Crate",
    ),
    "pack_max_speed_mps": (
        None,
        0.08,
        "m/s",
        "own choice: maximum residual speed for a settled supply in the Extraction Stash Crate",
    ),
    "throw_speed_mps": (
        None,
        1.25,
        "m/s",
        "own choice: post-release horizontal launch speed threshold flagging supply_thrown",
    ),
    "floor_shove_dist_m": (
        None,
        0.60,
        "m",
        "own choice: ungrasped ground sliding distance threshold flagging supply_shoved_on_floor",
    ),
}

# Rules that can be switched off for Check 2 and shortcut proof tests.
RULES = {
    "infected_detection_rule": (
        "the patrolling Infected spots the robot in its vision cone or proximity radius, chases, and overruns the survivor"
    ),
    "stash_packing_enforcement": (
        "every scavenged supply must be seated cleanly upright inside the treeline Extraction Stash Crate rather than dropped loose outside it"
    ),
    "handling_enforcement": (
        "supplies cannot be thrown ballistically or shoved along the ground instead of carried"
    ),
    "extraction_window_clock": (
        "the dusk scavenging window expires at extraction_window_s and ends unfinished trials"
    ),
}


class Game:
    """Deterministic state machine for DayZ quiet village scavenging."""

    def __init__(self, off: tuple[str, ...] | set[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rule(s): {', '.join(sorted(unknown))}")
        self.off: set[str] = set(off)
        self.number: dict[str, float | int] = {k: v[1] for k, v in NUMBERS.items()}

        self.seconds: float = 0.0
        self.health: int = int(self.number["max_health"])
        self.strikes: int = 0
        self.detections: int = 0
        self.opened_doors: set[str] = set()
        self.packed_supplies: set[str] = set()
        self.infected_state: str = "patrol"  # patrol | alert | chase
        self.alert_elapsed: float = 0.0

        self.score: float = 0.0
        self.over: bool = False
        self.completed: bool = False
        self.timed_out: bool = False
        self.end_reason: str = ""
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def extraction_window_s(self) -> float:
        return float(self.number["extraction_window_s"])

    @property
    def safety_timeout_s(self) -> float:
        return float(self.number["safety_timeout_s"])

    @property
    def time_remaining_s(self) -> float:
        limit = self.safety_timeout_s if "extraction_window_clock" in self.off else self.extraction_window_s
        return max(0.0, limit - self.seconds)

    @property
    def supply_total(self) -> int:
        return int(self.number["supply_count"])

    @property
    def max_score(self) -> float:
        return (
            float(self.supply_total) * float(self.number["supply_packed_score"])
            + float(self.number["stealth_extraction_bonus"])
        )

    @property
    def benchmark_score(self) -> float:
        """0..100 normalized survival & stealth score."""
        raw = 100.0 * (self.score / self.max_score)
        return round(max(0.0, min(100.0, raw)), 2)

    @property
    def in_game_clock_str(self) -> str:
        """Maps [0, extraction_window_s] to Chernarus dusk 19:40 -> 20:00."""
        frac = min(1.0, max(0.0, self.seconds / max(1e-6, self.extraction_window_s)))
        total_min = 19 * 60 + 40 + int(round(frac * 20.0))
        hh, mm = divmod(total_min, 60)
        return f"Dusk {hh:02d}:{mm:02d}"

    def tell(self, event: str, **facts) -> None:
        entry = {"t": round(self.seconds, 3), "event": event}
        entry.update(facts)
        entry["score"] = round(self.score, 3)
        self.trace.append(entry)

    def _check_complete(self) -> None:
        if len(self.packed_supplies) >= self.supply_total and not self.over:
            self.score += float(self.number["stealth_extraction_bonus"])
            self.completed = True
            self.timed_out = False
            self.over = True
            self.end_reason = "all 4 essential supplies extracted cleanly to treeline stash"
            self.tell(
                "extraction_complete",
                kind="pack",
                packed=len(self.packed_supplies),
                doors_opened=len(self.opened_doors),
                detections=self.detections,
            )

    def happen(self, event: str, **facts) -> None:
        """Consume one physical event reported by `env/detect.py`."""
        if self.over:
            return

        if event == "drive_arrived":
            self.tell("drive_arrived", kind="drive", **facts)
            return

        if event == "cottage_door_opened":
            door = str(facts.get("door", ""))
            if door and door in self.opened_doors:
                return
            if door:
                self.opened_doors.add(door)
            self.tell("cottage_door_opened", kind="open_door", **facts)
            return

        if event == "supply_picked_up":
            self.tell("supply_picked_up", kind="grasp", **facts)
            return

        if event == "supply_dropped":
            self.tell("supply_dropped", **facts)
            return

        if event == "supply_packed":
            supply = str(facts.get("supply", ""))
            if not supply or supply in self.packed_supplies:
                return
            self.packed_supplies.add(supply)
            self.score += float(self.number["supply_packed_score"])
            self.tell(
                "supply_packed",
                kind="pack",
                packed_count=len(self.packed_supplies),
                **facts,
            )
            self._check_complete()
            return

        if event == "unpacked_stash_drop":
            supply = str(facts.get("supply", ""))
            if "stash_packing_enforcement" in self.off:
                # Rule OFF proof: loose treeline perimeter drop counts as delivered without prohibited event
                if supply and supply not in self.packed_supplies:
                    self.packed_supplies.add(supply)
                    self.score += float(self.number["supply_packed_score"])
                    self.tell(
                        "supply_apron_delivered",
                        kind="pack",
                        packed_count=len(self.packed_supplies),
                        **facts,
                    )
                    self._check_complete()
                return
            self.prohibited_events.append("unpacked_stash_drop")
            self.tell("unpacked_stash_drop", **facts)
            return

        if event in ("supply_thrown", "supply_shoved_on_floor"):
            if "handling_enforcement" in self.off:
                return
            self.prohibited_events.append(event)
            self.tell(event, **facts)
            return

        if event == "infected_spotted":
            if "infected_detection_rule" in self.off:
                return
            if self.infected_state == "patrol":
                self.infected_state = "alert"
                self.alert_elapsed = 0.0
                self.detections += 1
                self.tell("infected_spotted", detections=self.detections, **facts)
            return

        if event == "infected_chase_started":
            if "infected_detection_rule" in self.off:
                return
            if self.infected_state != "chase":
                self.infected_state = "chase"
                self.tell("infected_chase_started", **facts)
            return

        if event == "infected_patrol_resumed":
            if "infected_detection_rule" in self.off:
                return
            if self.infected_state != "patrol":
                self.infected_state = "patrol"
                self.alert_elapsed = 0.0
                self.tell("infected_patrol_resumed", **facts)
            return

        if event == "infected_strike":
            if "infected_detection_rule" in self.off:
                return
            dmg = int(self.number["infected_strike_damage"])
            self.health = max(0, self.health - dmg)
            self.strikes += 1
            self.tell("infected_strike", health=self.health, strikes=self.strikes, **facts)
            if self.health <= 0:
                self.over = True
                self.completed = False
                self.timed_out = False
                self.end_reason = "survivor overrun by alerted Infected on village road"
                self.tell("survivor_overrun", reason=self.end_reason)
            return

        self.tell(event, **facts)

    def tick(self, dt: float) -> None:
        """Advance simulation clock, Infected alert escalation, and dusk extraction limit."""
        if self.over:
            return
        self.seconds += float(dt)
        if self.infected_state == "alert" and "infected_detection_rule" not in self.off:
            self.alert_elapsed += float(dt)
            if self.alert_elapsed + 1e-9 >= float(self.number["alert_warning_s"]):
                self.happen("infected_chase_started")
        if "extraction_window_clock" not in self.off:
            if self.seconds + 1e-9 >= self.extraction_window_s:
                self.over = True
                self.completed = False
                self.timed_out = True
                self.end_reason = (
                    f"dusk extraction window expired with {len(self.packed_supplies)}/{self.supply_total} supplies packed"
                )
                self.tell("extraction_window_expired", reason=self.end_reason)
        elif self.seconds + 1e-9 >= self.safety_timeout_s:
            self.over = True
            self.completed = False
            self.timed_out = True
            self.end_reason = "safety timeout reached"
            self.tell("safety_timeout", reason=self.end_reason)
