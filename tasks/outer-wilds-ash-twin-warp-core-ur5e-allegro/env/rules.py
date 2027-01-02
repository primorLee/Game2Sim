"""Rules of Outer Wilds: Ash Twin Project Warp Core Extraction.

Pure Python 3.9+ standard library only (no simulator imports). Physical events
enter via `happen()`, simulated time advances via `tick()`, and every milestone,
mechanism transition, fragility break, hazard contact, or ending is recorded in
`trace`.
"""

from __future__ import annotations

# (value_in_game, value_here, unit, origin)
NUMBERS = {
    "projection_stone_mass_kg": (
        15.0,
        1.90,
        "kg",
        "source+own choice: Nomai Projection Stones are carved sandstone slabs; scaled to 1.90 kg inside real Franka Panda 3.0 kg payload so only a full stone (>=1.50 kg) compresses each 760 N/m pedestal socket past 18 mm",
    ),
    "warp_core_mass_kg": (
        12.0,
        1.45,
        "kg",
        "source+own choice: Advanced Warp Core scaled to 1.45 kg inside Franka Panda payload for stable pure-friction vertical carry without excessive inertia",
    ),
    "socket_depression_threshold_m": (
        0.02,
        0.018,
        "m",
        "measured+own choice: physical vertical spring slide compression threshold (18 mm of 32 mm travel; 1.90 kg Projection Stone settles at ~24.0 mm, 0.70 kg light load settles at ~8.5 mm)",
    ),
    "socket_hold_s": (
        0.20,
        0.20,
        "s",
        "own choice: continuous spring compression hold required to latch each Projection Stone pedestal socket",
    ),
    "socket_release_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: continuous unpressed duration before a pedestal socket unlatches if a stone is removed",
    ),
    "orb_lever_detent_rad": (
        0.7854,
        0.7854,
        "rad",
        "own choice: 45 deg physical hinge rotation of the Nomai Orb-Track Lever required to release the armored core containment shutter",
    ),
    "orb_lever_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: continuous hold past 45 deg detent before shutter interlock engages",
    ),
    "shutter_open_threshold_m": (
        0.22,
        0.22,
        "m",
        "measured: physical sliding displacement per armored shutter leaf (out of 0.26 m stroke) clearing access to the Advanced Warp Core",
    ),
    "warp_core_extract_dist_m": (
        0.32,
        0.32,
        "m",
        "own choice: radial distance from containment chamber center while held intact confirming core extraction",
    ),
    "warp_core_impact_limit_mps": (
        1.35,
        1.35,
        "m/s",
        "own choice: hard impact speed / shock limit above which the fragile Advanced Warp Core shatters (equivalent to ~9.3 cm free fall; careful placement lands < 0.45 m/s)",
    ),
    "warp_core_tilt_limit_deg": (
        58.0,
        58.0,
        "deg",
        "own choice: released tilt threshold outside cradle/socket indicating a dropped toppled Warp Core",
    ),
    "vessel_socket_hold_s": (
        0.25,
        0.25,
        "s",
        "own choice: continuous upright stationary seating inside the recessed Vessel Warp Socket well to initiate warp",
    ),
    "thermal_pulse_strike_hold_s": (
        0.03,
        0.03,
        "s",
        "own choice: physical contact duration with the sweeping Sand-Column / Solar-Flare Thermal Pulse causing thermal fault termination",
    ),
    "thermal_pulse_penalty_pts": (
        25.0,
        25.0,
        "pts",
        "own choice: benchmark safety penalty applied on Sand-Column / Solar-Flare Thermal Pulse contact",
    ),
    "warp_core_shatter_penalty_pts": (
        30.0,
        30.0,
        "pts",
        "own choice: benchmark integrity penalty applied if the fragile Advanced Warp Core shatters from shock or dropping",
    ),
    "throw_speed_mps": (
        1.15,
        1.15,
        "m/s",
        "own choice: ballistic horizontal release speed threshold flagging prohibited object throwing",
    ),
    "floor_shove_dist_m": (
        0.65,
        0.65,
        "m",
        "own choice: ungrasped horizontal slide along the vault floor flagging prohibited stone shoving",
    ),
    "supernova_time_limit_s": (
        1320.0,
        85.0,
        "s",
        "source+measured: Outer Wilds 22-minute (1320 s) supernova cycle scaled by 15.53x to 85.0 s (1.56x slowest dev-seed win of 54.45 s on seeds 0..7) so disciplined execution beats the supernova while stalled runs expire",
    ),
    "safety_timeout_s": (
        1600.0,
        170.0,
        "s",
        "own choice: fallback ceiling when supernova_time_limit is disabled",
    ),
}

# Switchable rules for Check 2, shortcut ablations, and unit tests
RULES = {
    "thermal_pulse_enforcement": (
        "The sweeping Sand-Column / Solar-Flare Thermal Pulse periodically surges across the central "
        "Ash Twin corridor; rushing into the active pulse triggers a thermal fault and immediately ends the run."
    ),
    "interlock_sequence_enforcement": (
        "Both Nomai Projection Stones must be physically seated in their spring-loaded Pedestal Sockets "
        "(>= 18 mm) before pulling the Hinged Orb-Track Lever past 45 deg will unlock and slide open the "
        "Split Armored Core Containment Shutter."
    ),
    "warp_core_fragility_enforcement": (
        "The Advanced Warp Core is fragile; dropping it or subjecting it to excess impact shock shatters "
        "the core and immediately fails the extraction."
    ),
    "handling_enforcement": (
        "Projection Stones and the Advanced Warp Core must be lifted and carried cleanly by gripper "
        "contact rather than thrown or shoved along the vault floor."
    ),
    "supernova_time_limit": (
        "The sun goes supernova when the scaled countdown timer reaches 0:00, ending the trial as timed_out."
    ),
}


class Game:
    """State machine for Outer Wilds: Ash Twin Project Warp Core Extraction."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = set(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}
        self.supernova_time_limit_s = float(self.number["supernova_time_limit_s"])
        self.safety_timeout_s = float(self.number["safety_timeout_s"])

        self.seconds = 0.0
        self.completed = False
        self.timed_out = False
        self.over = False
        self.end_reason = ""

        # Live physical mechanism state
        self.socket_1_seated = False
        self.socket_1_stone: str | None = None
        self.socket_2_seated = False
        self.socket_2_stone: str | None = None

        self.orb_lever_engaged = False
        self.shutter_unlocked = False
        self.containment_shutter_open = False
        self.warp_core_extracted = False
        self.vessel_warp_core_seated = False

        # Failure / integrity / penalty state
        self.thermal_fault = False
        self.warp_core_shattered = False
        self.penalty_pts = 0.0
        self.disqualified_objects: set[str] = set()
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def both_sockets_seated(self) -> bool:
        return bool(
            self.socket_1_seated
            and self.socket_2_seated
            and (self.socket_1_stone != self.socket_2_stone or self.socket_1_stone is None)
        )

    @property
    def source_score(self) -> float:
        """Ash Twin extraction milestone count (0..6):
        1: Projection Stone seated in Pedestal Socket 1
        2: Projection Stone seated in Pedestal Socket 2
        3: Hinged Nomai Orb-Track Lever engaged past 45 deg (with valid interlock)
        4: Split Armored Core Containment Shutter physically opened
        5: Fragile Advanced Warp Core extracted intact from Containment Chamber
        6: Advanced Warp Core seated upright in Vessel Warp Socket (warp initiated)
        """
        pts = 0.0
        if self.socket_1_seated:
            pts += 1.0
        if self.socket_2_seated:
            pts += 1.0
        if self.orb_lever_engaged:
            pts += 1.0
        if self.containment_shutter_open:
            pts += 1.0
        if self.warp_core_extracted:
            pts += 1.0
        if self.vessel_warp_core_seated:
            pts += 1.0
        return pts

    @property
    def score(self) -> float:
        return self.source_score

    @property
    def benchmark_score(self) -> float:
        """Dense 0..100 score across the 6 Ash Twin milestones minus safety/fragility penalties."""
        pts = 0.0
        if self.socket_1_seated:
            pts += 15.0
        if self.socket_2_seated:
            pts += 15.0
        if self.orb_lever_engaged:
            pts += 15.0
        if self.containment_shutter_open:
            pts += 15.0
        if self.warp_core_extracted:
            pts += 20.0
        if self.vessel_warp_core_seated:
            pts += 20.0
        pts = max(0.0, min(100.0, pts - self.penalty_pts))
        return round(pts, 2)

    @property
    def time_remaining_s(self) -> float:
        if "supernova_time_limit" in self.off:
            return max(0.0, self.safety_timeout_s - self.seconds)
        return max(0.0, self.supernova_time_limit_s - self.seconds)

    @property
    def clock_str(self) -> str:
        rem = max(0.0, self.time_remaining_s)
        mm = int(rem // 60)
        ss = int(rem % 60)
        return f"{mm:01d}:{ss:02d}"

    def can_unlock_shutter(self) -> bool:
        """Whether the Split Armored Core Containment Shutter is permitted to slide open."""
        if "interlock_sequence_enforcement" in self.off:
            return bool(self.orb_lever_engaged)
        return bool(self.both_sockets_seated and self.orb_lever_engaged)

    def _record(self, event: str, **info) -> None:
        entry = {
            "t": round(self.seconds, 3),
            "event": event,
            "score": round(self.source_score, 2),
            "benchmark_score": round(self.benchmark_score, 2),
        }
        for k, v in info.items():
            if v is not None:
                entry[k] = v
        self.trace.append(entry)

    def _check_shutter_unlock(self) -> None:
        if not self.shutter_unlocked and self.can_unlock_shutter():
            self.shutter_unlocked = True
            self._record(
                "containment_shutter_unlocked",
                reason="Ash Twin security interlock aligned; armored containment shutter sliding open.",
            )

    def happen(self, event: str, **info) -> None:
        """Process one physical or action event emitted by detectors or robot skills."""
        if self.over:
            return

        if event in (
            "drive_arrived",
            "stone_picked_up",
            "stone_dropped",
            "warp_core_picked_up",
            "warp_core_released",
            "thermal_wait_started",
            "thermal_corridor_cleared",
        ):
            self._record(event, **info)
            return

        if event == "projection_stone_1_seated":
            stone = info.get("stone")
            if stone and str(stone) in self.disqualified_objects and "handling_enforcement" not in self.off:
                self._record(
                    "thrown_object_rejected",
                    object=stone,
                    socket="socket_1",
                    reason="Ballistically thrown Projection Stone cannot latch Pedestal Socket 1.",
                )
                return
            if not self.socket_1_seated:
                self.socket_1_seated = True
                self.socket_1_stone = str(stone) if stone else None
                self._record("projection_stone_1_seated", **info)
                self._check_shutter_unlock()
            return

        if event == "projection_stone_1_removed":
            if self.socket_1_seated:
                self.socket_1_seated = False
                self.socket_1_stone = None
                self._record("projection_stone_1_removed", **info)
            return

        if event == "projection_stone_2_seated":
            stone = info.get("stone")
            if stone and str(stone) in self.disqualified_objects and "handling_enforcement" not in self.off:
                self._record(
                    "thrown_object_rejected",
                    object=stone,
                    socket="socket_2",
                    reason="Ballistically thrown Projection Stone cannot latch Pedestal Socket 2.",
                )
                return
            if not self.socket_2_seated:
                self.socket_2_seated = True
                self.socket_2_stone = str(stone) if stone else None
                self._record("projection_stone_2_seated", **info)
                self._check_shutter_unlock()
            return

        if event == "projection_stone_2_removed":
            if self.socket_2_seated:
                self.socket_2_seated = False
                self.socket_2_stone = None
                self._record("projection_stone_2_removed", **info)
            return

        if event == "orb_lever_pulled":
            # Check interlock sequence BEFORE latching orb_lever_engaged
            if "interlock_sequence_enforcement" not in self.off and not self.both_sockets_seated:
                if "premature_lever_bypass_attempt" not in self.prohibited_events:
                    self.prohibited_events.append("premature_lever_bypass_attempt")
                self._record(
                    "premature_lever_bypass_attempt",
                    socket_1_seated=bool(self.socket_1_seated),
                    socket_2_seated=bool(self.socket_2_seated),
                    reason=(
                        "Swung the Nomai Orb-Track Lever before seating both Projection Stones "
                        "in their spring-loaded Pedestal Sockets; Armored Containment Shutter remains locked."
                    ),
                    **info,
                )
                return
            if not self.orb_lever_engaged:
                self.orb_lever_engaged = True
                self._record("orb_lever_engaged", **info)
                self._check_shutter_unlock()
            return

        if event == "containment_shutter_opened":
            if self.shutter_unlocked and not self.containment_shutter_open:
                self.containment_shutter_open = True
                self._record("containment_shutter_opened", **info)
            return

        if event == "warp_core_extracted":
            if (
                self.containment_shutter_open
                and not self.warp_core_shattered
                and not self.warp_core_extracted
            ):
                self.warp_core_extracted = True
                self._record("warp_core_extracted", **info)
            return

        if event == "vessel_warp_core_seated":
            if "warp_core" in self.disqualified_objects and "handling_enforcement" not in self.off:
                self._record(
                    "thrown_object_rejected",
                    object="warp_core",
                    socket="vessel_socket",
                    reason="Ballistically thrown Advanced Warp Core cannot seat in the Vessel Warp Socket.",
                )
                return
            if (
                self.containment_shutter_open
                and not self.warp_core_shattered
                and not self.vessel_warp_core_seated
            ):
                if not self.warp_core_extracted:
                    self.warp_core_extracted = True
                self.vessel_warp_core_seated = True
                self.completed = True
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Intact Advanced Warp Core seated upright in the Vessel Warp Socket "
                    "before the Supernova countdown expired; Vessel warp initiated."
                )
                self._record("vessel_warp_core_seated", reason=self.end_reason, **info)
            return

        if event == "thermal_pulse_strike":
            if "thermal_pulse_enforcement" not in self.off:
                self.thermal_fault = True
                self.penalty_pts += float(self.number["thermal_pulse_penalty_pts"])
                self.completed = False
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Thermal fault: struck by the sweeping Ash Twin Sand-Column / Solar-Flare "
                    "Thermal Pulse in the central corridor."
                )
                self._record("thermal_pulse_strike", reason=self.end_reason, **info)
            return

        if event == "warp_core_shattered":
            if "warp_core_fragility_enforcement" not in self.off:
                self.warp_core_shattered = True
                self.penalty_pts += float(self.number["warp_core_shatter_penalty_pts"])
                self.completed = False
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Fragile Advanced Warp Core shattered from excessive impact shock or drop."
                )
                self._record("warp_core_shattered", reason=self.end_reason, **info)
            return

        if event in ("shutter_reach_through_attempt", "arm_socket_nudge_attempt"):
            if "interlock_sequence_enforcement" not in self.off:
                if event not in self.prohibited_events:
                    self.prohibited_events.append(event)
                reason = (
                    "Attempted to reach through or force open the locked Armored Core Containment Shutter."
                    if event == "shutter_reach_through_attempt"
                    else "Robot arm or chassis pressed a Pedestal Socket directly without a Projection Stone."
                )
                self._record(event, reason=reason, **info)
            return

        if event in ("object_thrown", "stone_shoved_on_floor"):
            obj = str(info.get("object", ""))
            if "handling_enforcement" not in self.off:
                if event not in self.prohibited_events:
                    self.prohibited_events.append(event)
                if event == "object_thrown" and obj:
                    self.disqualified_objects.add(obj)
                reason = (
                    "Nomai Projection Stone was shoved ungrasped along the vault floor."
                    if event == "stone_shoved_on_floor"
                    else "Object was ballistically thrown instead of placed cleanly."
                )
                self._record(event, reason=reason, **info)
            return

        self._record(event, **info)

    def tick(self, dt: float) -> None:
        """Advance Supernova countdown clock by `dt` seconds and check expiration."""
        if self.over:
            return
        self.seconds += float(dt)

        if "supernova_time_limit" not in self.off:
            if self.seconds + 1e-9 >= self.supernova_time_limit_s:
                self.timed_out = True
                self.over = True
                self.completed = False
                self.end_reason = (
                    f"Supernova countdown ({self.supernova_time_limit_s:.0f} s) expired "
                    f"at {self.source_score:.0f}/6 milestones."
                )
                self._record("supernova_expired", reason=self.end_reason)
                return

        if self.seconds + 1e-9 >= self.safety_timeout_s:
            self.timed_out = True
            self.over = True
            self.completed = False
            self.end_reason = "Safety time limit reached while supernova_time_limit was disabled."
            self._record("safety_timeout", reason=self.end_reason)
