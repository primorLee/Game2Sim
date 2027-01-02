"""Rules of Half-Life 2: Route Kanal Counterweight Seesaw, Combine Battery Forcefield & Sluice Gate.

Pure Python 3.9+ standard library only (no simulator imports). Physical events
enter via `happen()`, simulated time advances via `tick()`, and every milestone,
mechanism transition, hazard contact, or ending is recorded in `trace`.
"""

from __future__ import annotations

# (value_in_game, value_here, unit, origin)
NUMBERS = {
    "cinderblock_mass_kg": (
        16.0,
        1.85,
        "kg",
        "source+own choice: Route Kanal concrete cinderblocks scaled to 1.85 kg inside real Franka Panda 3.0 kg payload so 1 or 2 blocks lack torque while all 3 blocks tip the 43.5 N*m counterweight beam",
    ),
    "cinderblocks_required": (
        3.0,
        3.0,
        "blocks",
        "source+measured: loading 1 or 2 blocks yields <= 32.8 N*m (+8.2 N*m batteries < 43.5 N*m counterweight); all 3 blocks yield >= 46.5 N*m and tip the hinged beam down onto its stop",
    ),
    "battery_mass_kg": (
        5.0,
        0.35,
        "kg",
        "source+own choice: glowing Combine energy plugs scaled to 0.35 kg so removing both batteries from the lowered tray leaves >= 3.0 N*m positive margin holding the 3-block seesaw down",
    ),
    "supply_crate_mass_kg": (
        12.0,
        1.50,
        "kg",
        "source+own choice: Lambda HEV Supply Crate scaled to 1.50 kg inside real Franka Panda 3.0 kg payload",
    ),
    "seesaw_tip_angle_rad": (
        0.0,
        -0.08,
        "rad",
        "measured+own choice: hinged seesaw beam rotates from -0.34 rad (elevated UP) to 0.00 rad (level DOWN); angle >= -0.08 rad confirms full tip onto lower stop",
    ),
    "seesaw_hold_s": (
        0.25,
        0.25,
        "s",
        "own choice: continuous lowered-stop dwell required to latch seesaw tip and unlock battery tray access",
    ),
    "battery_socket_hold_s": (
        0.20,
        0.20,
        "s",
        "own choice: continuous upright stationary rest inside a recessed Combine socket (tilt <= 23 deg, radial <= 0.065 m) required to energize socket",
    ),
    "battery_upright_cos": (
        0.92,
        0.92,
        "cos(rad)",
        "own choice: minimum dot(battery_z, world_z) verifying upright plug insertion into the recessed Combine socket",
    ),
    "barrier_open_threshold_m": (
        0.72,
        0.72,
        "m",
        "measured: physical sliding retraction per Combine energy barrier leaf (out of 0.90 m stroke) confirming clear passage",
    ),
    "lever_detent_angle_rad": (
        0.7854,
        0.7854,
        "rad",
        "own choice: 45 deg physical hinge rotation of the Canal Sluice Valve Lever required to open the rusted bulkhead gate",
    ),
    "lever_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: continuous hold past 45 deg detent before canal bulkhead actuators open",
    ),
    "bulkhead_open_threshold_m": (
        0.72,
        0.72,
        "m",
        "measured: physical sliding travel per rusted canal bulkhead leaf (out of 0.90 m stroke) confirming extraction lock access",
    ),
    "dock_settle_hold_s": (
        0.20,
        0.20,
        "s",
        "own choice: continuous stationary rest of the Lambda HEV Supply Crate on the East Extraction Dock",
    ),
    "manhack_strike_hold_s": (
        0.03,
        0.03,
        "s",
        "own choice: physical blade contact duration with the patrolling Combine Manhack drone causing safety failure",
    ),
    "manhack_penalty_pts": (
        25.0,
        25.0,
        "pts",
        "own choice: benchmark safety penalty applied on Combine Manhack blade collision",
    ),
    "throw_speed_mps": (
        1.15,
        1.15,
        "m/s",
        "own choice: horizontal ballistic release speed flagging prohibited object throwing",
    ),
    "floor_shove_dist_m": (
        0.65,
        0.65,
        "m",
        "own choice: ungrasped floor sliding distance flagging prohibited shoving",
    ),
    "lockdown_time_limit_s": (
        180.0,
        150.0,
        "s",
        "own choice+measured: added Combine Lockdown benchmark timer calibrated from dev seeds 0..7 (~1.50x slowest dev win 99.68 s) since Route Kanal has no hard countdown",
    ),
    "safety_timeout_s": (
        240.0,
        220.0,
        "s",
        "own choice: fallback ceiling when lockdown_time_limit is disabled",
    ),
}

# Switchable rules for Check 2, shortcut ablations, and unit tests
RULES = {
    "manhack_hazard_enforcement": (
        "The patrolling Combine Manhack drone sweeps across the canal walkway once the Combine "
        "Energy Barrier retracts; blade contact >= 0.03 s incurs a safety penalty and fails the trial."
    ),
    "combine_interlock_enforcement": (
        "All 3 Concrete Cinderblocks must physically tip the Hinged Counterweight Seesaw to lower the "
        "Battery Dispenser Tray, BOTH Combine Energy Plugs must be seated upright in recessed sockets "
        "to retract the Combine Energy Barrier, and the Hinged Sluice Valve Lever must latch past "
        "45 deg to slide open the Rusted Canal Bulkhead Gate."
    ),
    "handling_enforcement": (
        "Cinderblocks, Combine batteries, and the Lambda HEV Supply Crate must be lifted and placed "
        "cleanly rather than thrown, shoved across the floor, or bypassed by pushing the seesaw with the arm."
    ),
    "lockdown_time_limit": (
        "The Combine Lockdown benchmark timer ends the trial as timed_out if the Lambda HEV Supply "
        "Crate has not been extracted before the clock reaches 0:00."
    ),
}


class Game:
    """State machine for Half-Life 2: Route Kanal Counterweight Seesaw & Combine Battery Gate."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = set(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}
        self.lockdown_time_limit_s = float(self.number["lockdown_time_limit_s"])
        self.safety_timeout_s = float(self.number["safety_timeout_s"])

        self.seconds = 0.0
        self.completed = False
        self.timed_out = False
        self.over = False
        self.end_reason = ""

        # Live physical mechanism state
        self.seesaw_tipped = False
        self.seesaw_ever_tipped = False
        self.blocks_in_cradle = 0

        self.socket_1_battery: str | None = None
        self.socket_2_battery: str | None = None
        self.forcefield_deactivated = False
        self.sluice_lever_latched = False
        self.sluice_gate_open = False
        self.supply_crate_extracted = False

        # Penalties, violations, and event trace
        self.manhack_penalty = 0.0
        self.manhack_struck = False
        self.disqualified_objects: set[str] = set()
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def batteries_seated_count(self) -> int:
        names = {b for b in (self.socket_1_battery, self.socket_2_battery) if b is not None}
        return len(names)

    @property
    def both_batteries_seated(self) -> bool:
        return (
            self.socket_1_battery is not None
            and self.socket_2_battery is not None
            and self.socket_1_battery != self.socket_2_battery
        )

    def can_deactivate_forcefield(self) -> bool:
        if "combine_interlock_enforcement" in self.off:
            return True
        return bool(self.seesaw_ever_tipped and self.both_batteries_seated)

    def can_open_sluice_gate(self) -> bool:
        if "combine_interlock_enforcement" in self.off:
            return True
        return bool(self.can_deactivate_forcefield() and self.forcefield_deactivated and self.sluice_lever_latched)

    def can_extract_crate(self) -> bool:
        if "combine_interlock_enforcement" in self.off:
            return True
        return bool(self.can_open_sluice_gate() and self.sluice_gate_open)

    @property
    def source_score(self) -> float:
        """Dense Route Kanal milestone count (0..6):
        1: Counterweight Seesaw tipped by 3 cinderblocks
        2: Combine Energy Plug seated upright in Socket 1
        3: Second distinct Combine Energy Plug seated upright in Socket 2
        4: Pulsing Combine Energy Barrier physically retracted open
        5: Hinged Canal Sluice Lever latched & Rusted Bulkhead Gate slid open
        6: Lambda HEV Supply Crate extracted onto East Extraction Dock
        """
        pts = 0.0
        if self.seesaw_ever_tipped:
            pts += 1.0
        if self.socket_1_battery is not None:
            pts += 1.0
        if self.socket_2_battery is not None and self.socket_2_battery != self.socket_1_battery:
            pts += 1.0
        if self.forcefield_deactivated and ("combine_interlock_enforcement" not in self.off or self.both_batteries_seated):
            pts += 1.0
        if self.sluice_gate_open and self.sluice_lever_latched:
            pts += 1.0
        if self.supply_crate_extracted:
            pts += 1.0
        return pts

    @property
    def score(self) -> float:
        return self.source_score

    @property
    def benchmark_score(self) -> float:
        """Dense 0..100 score reflecting Route Kanal mechanisms minus Manhack penalty."""
        pts = 0.0
        if self.seesaw_ever_tipped:
            pts += 20.0
        if self.socket_1_battery is not None:
            pts += 15.0
        if self.socket_2_battery is not None and self.socket_2_battery != self.socket_1_battery:
            pts += 15.0
        if self.forcefield_deactivated and ("combine_interlock_enforcement" not in self.off or self.both_batteries_seated):
            pts += 15.0
        if self.sluice_gate_open and self.sluice_lever_latched:
            pts += 15.0
        if self.supply_crate_extracted:
            pts += 20.0
        pts = max(0.0, min(100.0, pts - self.manhack_penalty))
        return round(pts, 2)

    @property
    def time_remaining_s(self) -> float:
        if "lockdown_time_limit" in self.off:
            return max(0.0, self.safety_timeout_s - self.seconds)
        return max(0.0, self.lockdown_time_limit_s - self.seconds)

    @property
    def clock_str(self) -> str:
        rem = max(0.0, self.time_remaining_s)
        mm = int(rem // 60)
        ss = int(rem % 60)
        return f"{mm:01d}:{ss:02d}"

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

    def happen(self, event: str, **info) -> None:
        """Process one physical or action event emitted by detectors or robot skills."""
        if self.over:
            return

        if event in (
            "drive_arrived",
            "object_picked_up",
            "object_dropped",
            "cinderblock_loaded",
            "manhack_wait_started",
            "manhack_transit_cleared",
        ):
            self._record(event, **info)
            return

        if event == "seesaw_tipped":
            blocks = int(info.get("blocks", 0))
            self.blocks_in_cradle = blocks
            if not self.seesaw_tipped:
                self.seesaw_tipped = True
                self.seesaw_ever_tipped = True
                self._record("seesaw_tipped", **info)
            return

        if event == "seesaw_reset":
            self.blocks_in_cradle = int(info.get("blocks", 0))
            if self.seesaw_tipped:
                self.seesaw_tipped = False
                self._record("seesaw_reset", **info)
            return

        if event in ("battery_1_seated", "battery_2_seated"):
            bat = str(info.get("battery", ""))
            if bat and bat in self.disqualified_objects and "handling_enforcement" not in self.off:
                self._record(
                    "thrown_object_rejected",
                    object=bat,
                    target=event,
                    reason="Ballistically thrown Combine battery cannot energize socket.",
                )
                return
            if event == "battery_1_seated":
                if self.socket_1_battery is None:
                    self.socket_1_battery = bat or "battery_1"
                    self._record("battery_1_seated", **info)
            else:
                if self.socket_2_battery is None:
                    self.socket_2_battery = bat or "battery_2"
                    self._record("battery_2_seated", **info)
            return

        if event in ("battery_1_removed", "battery_2_removed"):
            if event == "battery_1_removed" and self.socket_1_battery is not None:
                self.socket_1_battery = None
                self._record("battery_1_removed", **info)
            elif event == "battery_2_removed" and self.socket_2_battery is not None:
                self.socket_2_battery = None
                self._record("battery_2_removed", **info)
            return

        if event == "forcefield_deactivated":
            if self.can_deactivate_forcefield() and not self.forcefield_deactivated:
                self.forcefield_deactivated = True
                self._record("forcefield_deactivated", **info)
            return

        if event == "forcefield_reactivated":
            if self.forcefield_deactivated:
                self.forcefield_deactivated = False
                self._record("forcefield_reactivated", **info)
            return

        if event == "sluice_lever_pulled":
            if not self.can_deactivate_forcefield() and "combine_interlock_enforcement" not in self.off:
                if "forcefield_bypass_attempt" not in self.prohibited_events:
                    self.prohibited_events.append("forcefield_bypass_attempt")
                    self._record(
                        "forcefield_bypass_attempt",
                        reason="Attempted to pull Canal Sluice Lever before deactivating the Combine Forcefield.",
                        **info,
                    )
                return
            if not self.sluice_lever_latched:
                self.sluice_lever_latched = True
                self._record("sluice_lever_pulled", **info)
            return

        if event == "sluice_gate_opened":
            if self.can_open_sluice_gate() and not self.sluice_gate_open:
                self.sluice_gate_open = True
                self._record("sluice_gate_opened", **info)
            return

        if event == "supply_crate_extracted":
            crate = str(info.get("object", "supply_crate"))
            if crate in self.disqualified_objects and "handling_enforcement" not in self.off:
                self._record(
                    "thrown_object_rejected",
                    object=crate,
                    target="extraction_dock",
                    reason="Ballistically thrown Lambda HEV Supply Crate cannot be extracted.",
                )
                return
            if not self.can_extract_crate():
                if "forcefield_bypass_attempt" not in self.prohibited_events:
                    self.prohibited_events.append("forcefield_bypass_attempt")
                    self._record(
                        "forcefield_bypass_attempt",
                        reason="Attempted to extract Lambda Supply Crate without unlocking the Combine Forcefield and Canal Bulkhead.",
                        **info,
                    )
                return
            if not self.supply_crate_extracted:
                self.supply_crate_extracted = True
                self.completed = True
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Lambda HEV Supply Crate delivered onto the Extraction Dock after tipping the "
                    "Route Kanal counterweight seesaw, seating both Combine batteries, and opening the sluice gate."
                )
                self._record("supply_crate_extracted", reason=self.end_reason, **info)
            return

        if event == "forcefield_bypass_attempt":
            if "combine_interlock_enforcement" not in self.off:
                if "forcefield_bypass_attempt" not in self.prohibited_events:
                    self.prohibited_events.append("forcefield_bypass_attempt")
                    self._record(
                        "forcefield_bypass_attempt",
                        reason=(
                            "Attempted to haul the Lambda HEV Supply Crate through the active Combine "
                            "Energy Barrier / locked Canal Bulkhead without seating both Combine batteries."
                        ),
                        **info,
                    )
            return

        if event == "manhack_blade_strike":
            if "manhack_hazard_enforcement" not in self.off:
                self.manhack_struck = True
                self.manhack_penalty = float(self.number["manhack_penalty_pts"])
                self.completed = False
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Struck by the patrolling Combine Manhack drone blades in the central canal walkway."
                )
                self._record("manhack_blade_strike", reason=self.end_reason, **info)
            return

        if event == "arm_seesaw_nudge_attempt":
            if "handling_enforcement" not in self.off:
                if "arm_seesaw_nudge_attempt" not in self.prohibited_events:
                    self.prohibited_events.append("arm_seesaw_nudge_attempt")
                self._record(
                    "arm_seesaw_nudge_attempt",
                    reason="Robot arm or chassis pushed the counterweight seesaw down without 3 cinderblocks.",
                    **info,
                )
            return

        if event in ("object_thrown", "object_shoved_on_floor"):
            obj = str(info.get("object", ""))
            if "handling_enforcement" not in self.off:
                if event not in self.prohibited_events:
                    self.prohibited_events.append(event)
                if event == "object_thrown" and obj:
                    self.disqualified_objects.add(obj)
                reason = (
                    "Task object was shoved ungrasped along the canal floor."
                    if event == "object_shoved_on_floor"
                    else "Task object was ballistically thrown instead of placed."
                )
                self._record(event, reason=reason, **info)
            return

        self._record(event, **info)

    def tick(self, dt: float) -> None:
        """Advance Combine Lockdown clock by `dt` seconds and check expiration."""
        if self.over:
            return
        self.seconds += float(dt)

        if "lockdown_time_limit" not in self.off:
            if self.seconds + 1e-9 >= self.lockdown_time_limit_s:
                self.timed_out = True
                self.over = True
                self.completed = False
                self.end_reason = (
                    f"Combine Lockdown timer ({self.lockdown_time_limit_s:.0f} s) expired "
                    f"at {self.source_score:.0f}/6 milestones."
                )
                self._record("lockdown_time_expired", reason=self.end_reason)
                return

        if self.seconds + 1e-9 >= self.safety_timeout_s:
            self.timed_out = True
            self.over = True
            self.completed = False
            self.end_reason = "Safety time limit reached while lockdown_time_limit was disabled."
            self._record("safety_timeout", reason=self.end_reason)
