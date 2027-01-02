"""Rules of Subnautica: Cyclops Engine Room Power Cells & Hull Breach Emergency Repair.

Pure Python 3.9+ standard library only (no simulator imports). Physical events
enter via `happen()`, simulated time advances via `tick()`, and every scored
sub-goal, fault, hazard interaction, or ending is recorded in `trace`.
"""

from __future__ import annotations

# (value_in_game, value_here, unit, origin)
NUMBERS = {
    "depleted_cells_total": (
        2,
        2,
        "cells",
        "source+own choice: Subnautica Cyclops engine room houses 6 power cell slots (3 port, 3 starboard); sized to 4 engine bays (2 port, 2 starboard) with 2 bays initially blocked by depleted power cells",
    ),
    "charged_cells_total": (
        4,
        4,
        "cells",
        "source+own choice: Subnautica Cyclops requires swapping depleted engine power cells with freshly charged 200-energy Power Cells; sized to 4 bays for one mobile manipulator",
    ),
    "hull_patch_points": (
        1.0,
        1.0,
        "pts",
        "own choice: +1 pt for grasping and seating the metallic Hull Breach Patch Plate cleanly over the leaking bulkhead breach frame",
    ),
    "depleted_discharge_points": (
        1.0,
        1.0,
        "pts",
        "own choice: +1 pt per depleted power cell physically pulled from its blocked engine bay and deposited into the Discharge Bin (2 pts total)",
    ),
    "charged_seat_points": (
        1.0,
        1.0,
        "pts",
        "own choice: +1 pt per charged power cell physically seated upright into a cleared Cyclops engine bay (4 pts total)",
    ),
    "breaker_engage_points": (
        1.0,
        1.0,
        "pts",
        "own choice: +1 pt for pulling the hinged Main Propulsion Breaker lever past 50 deg once all 4 bays are powered and the hull breach is sealed",
    ),
    "premature_breaker_penalty_pts": (
        1.0,
        1.0,
        "pts",
        "own choice: -1 pt fault penalty (clamped >= 0) when flipping the Main Propulsion Breaker prematurely before prerequisites are met",
    ),
    "target_score_pts": (
        8.0,
        8.0,
        "pts",
        "own choice: 8 scored sub-goals (1 hull breach sealed + 2 depleted cells discharged + 4 charged cells seated + 1 propulsion breaker engaged)",
    ),
    "hull_flood_rate_pct_per_s": (
        1.25,
        1.25,
        "%/s",
        "source+own choice: unpatched Cyclops hull breaches rapidly flood/drain hull integrity in Subnautica; calibrated to +1.25 %/s (100% critical flood at 80.0 s if unpatched) so patching the breach first is mandatory under Time pressure",
    ),
    "hull_flood_critical_pct": (
        100.0,
        100.0,
        "%",
        "source: 100% flooding / 0% Cyclops hull integrity triggers catastrophic engine-room failure",
    ),
    "reserve_power_deadline_s": (
        1000.0,
        200.0,
        "s",
        "source+measured: ~16.7-minute (1000 s) emergency Cyclops reserve survival window scaled by lambda=0.20 to 200.0 s (~40-55 s headroom above slowest win trial on dev seeds 0-7)",
    ),
    "safety_timeout_s": (
        2600.0,
        260.0,
        "s",
        "own choice: fallback ceiling when reserve_power_deadline is disabled",
    ),
    "breaker_angle_rad": (
        0.8727,
        0.8727,
        "rad",
        "own choice: 50 deg physical hinge pull of the Main Propulsion Breaker lever required to engage propulsion",
    ),
    "breaker_hold_s": (
        0.12,
        0.12,
        "s",
        "own choice: continuous hold past 50 deg to confirm Main Propulsion Breaker engagement",
    ),
    "bay_settle_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: continuous stationary rest of a released power cell or hull patch plate inside its socket/frame",
    ),
    "arc_detect_radius_m": (
        3.95,
        3.95,
        "m",
        "own choice: unobstructed line-of-sight surge reach of the sweeping electrical arc emitter across the central engine catwalk",
    ),
    "arc_hit_radius_m": (
        0.84,
        0.84,
        "m",
        "own choice: physical electrical/thermal hazard discharge radius around the sweeping arc emitter",
    ),
    "arc_hit_hold_s": (
        0.05,
        0.05,
        "s",
        "own choice: continuous arc plasma contact overlap before robot/hull integrity drops to 0%",
    ),
    "deck_shove_dist_m": (
        0.65,
        0.65,
        "m",
        "own choice: maximum ungrasped horizontal slide of a power cell or patch plate across the deck before flagging shoving",
    ),
    "throw_speed_mps": (
        1.20,
        1.20,
        "m/s",
        "own choice: horizontal ballistic release speed threshold flagging prohibited item throwing",
    ),
    "power_cell_mass_kg": (
        0.52,
        0.52,
        "kg",
        "own choice: scaled Cyclops Power Cell mass comfortably inside real Franka Emika Panda 3.0 kg payload",
    ),
    "hull_patch_mass_kg": (
        0.60,
        0.60,
        "kg",
        "own choice: scaled metallic Hull Breach Patch Plate mass comfortably inside real Franka Emika Panda 3.0 kg payload",
    ),
}

# Switchable rules for Check 2 and shortcut / hazard ablations
RULES = {
    "hull_breach_flooding": (
        "An unpatched Cyclops bulkhead hull breach floods the engine room at +1.25 %/s, reaching 100% "
        "critical flooding at 80.0 s unless the Hull Breach Patch Plate is physically seated over the breach frame first."
    ),
    "breaker_interlock_enforcement": (
        "Flipping the hinged Main Propulsion Breaker lever ON before all 4 engine bays hold Charged Power Cells "
        "and the Hull Breach is sealed triggers a mechanical interlock trip-back, logs prohibited event "
        "`premature_breaker_flip`, deducts a -1.0 pt fault penalty, and does not restore propulsion."
    ),
    "arc_hazard_enforcement": (
        "The sweeping Electrical Arc / Thermal Vent Hazard patrolling the central engine catwalk surges onto "
        "unshielded intruders and disables the rover (`arc_hazard_hit`), requiring routing via the turbine-shielded bypass corridor."
    ),
    "handling_enforcement": (
        "Power cells and the hull patch plate may not be ballistically thrown or shoved ungrasped along the engine deck."
    ),
    "reserve_power_deadline": (
        "The Cyclops emergency reserve power clock ends the trial at 200.0 s (0:00) if propulsion is not restored."
    ),
}


class Game:
    """State machine for Subnautica: Cyclops Engine Room Power Cells & Hull Breach Repair."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = set(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}

        self.depleted_total = int(self.number["depleted_cells_total"])
        self.charged_total = int(self.number["charged_cells_total"])
        self.flood_rate_pct_per_s = float(self.number["hull_flood_rate_pct_per_s"])
        self.flood_critical_pct = float(self.number["hull_flood_critical_pct"])
        self.reserve_deadline_s = float(self.number["reserve_power_deadline_s"])
        self.safety_timeout_s = float(self.number["safety_timeout_s"])

        # When breaker_interlock_enforcement is disabled (Check 3 ablation), seating 2 open bays
        # and throwing the breaker restores propulsion immediately (target = 3.0 pts -> 100 benchmark).
        self.target_score = (
            3.0
            if "breaker_interlock_enforcement" in self.off
            else float(self.number["target_score_pts"])
        )

        self.seconds = 0.0
        self.flood_pct = 0.0
        self.integrity_pct = 100.0
        self.score = 0.0
        self.completed = False
        self.timed_out = False
        self.over = False
        self.end_reason = ""

        # Multi-stage dependency state
        self.hull_patched = False
        self.discharged_depleted: set[str] = set()  # depleted cell names deposited in Discharge Bin
        self.cleared_bays: set[str] = set()  # initially blocked bays whose depleted cell was pulled clear
        self.charged_bays: dict[str, str] = {}  # bay_name -> charged_cell_name
        self.used_charged_cells: set[str] = set()
        self.disqualified_items: set[str] = set()
        self.breaker_engaged = False
        self.breaker_fault_count = 0
        self.arc_alerted = False
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def benchmark_score(self) -> float:
        """Normalized 0..100 score proportional to Cyclops repair progress."""
        return round(max(0.0, min(100.0, 100.0 * self.score / max(self.target_score, 1e-6))), 2)

    @property
    def time_remaining_s(self) -> float:
        if "reserve_power_deadline" in self.off:
            return max(0.0, self.safety_timeout_s - self.seconds)
        return max(0.0, self.reserve_deadline_s - self.seconds)

    @property
    def flood_time_remaining_s(self) -> float | None:
        if self.hull_patched or "hull_breach_flooding" in self.off:
            return None
        rem_pct = max(0.0, self.flood_critical_pct - self.flood_pct)
        return rem_pct / max(self.flood_rate_pct_per_s, 1e-6)

    @property
    def clock_str(self) -> str:
        rem = max(0.0, self.time_remaining_s)
        mm = int(rem // 60)
        ss = int(rem % 60)
        return f"{mm:01d}:{ss:02d}"

    @property
    def prerequisites_met(self) -> bool:
        """True when all 4 engine bays hold Charged Power Cells, both depleted cells are discharged, and hull is patched."""
        return (
            self.hull_patched
            and len(self.discharged_depleted) >= self.depleted_total
            and len(self.charged_bays) >= self.charged_total
        )

    def _record(self, event: str, **info) -> None:
        entry = {
            "t": round(self.seconds, 3),
            "event": event,
            "score": round(self.score, 2),
            "flood_pct": round(self.flood_pct, 1),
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
            "item_picked_up",
            "item_dropped",
            "depleted_bay_cleared",
            "bypass_corridor_used",
        ):
            if event == "depleted_bay_cleared" and info.get("bay"):
                self.cleared_bays.add(str(info["bay"]))
            self._record(event, **info)
            return

        if event == "arc_hazard_alerted":
            if "arc_hazard_enforcement" not in self.off and not self.arc_alerted:
                self.arc_alerted = True
                self._record(
                    "arc_hazard_alerted",
                    reason="Sweeping electrical arc emitter locked onto unshielded chassis in the central catwalk.",
                    **info,
                )
            return

        if event == "arc_hazard_hit":
            if "arc_hazard_enforcement" not in self.off:
                self.integrity_pct = 0.0
                self.completed = False
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Robot disabled by the sweeping Electrical Arc / Thermal Vent Hazard on the central engine catwalk."
                )
                self._record("arc_hazard_hit", integrity_pct=0.0, reason=self.end_reason, **info)
            return

        if event == "hull_breach_sealed":
            if self.hull_patched:
                return
            item = str(info.get("item", "hull_patch"))
            if item in self.disqualified_items and "handling_enforcement" not in self.off:
                self._record(
                    "hull_patch_throw_rejected",
                    item=item,
                    reason="Ballistically thrown hull patch plate was disqualified (0 pts).",
                )
                return
            self.hull_patched = True
            pts = float(self.number["hull_patch_points"])
            self.score += pts
            self._record(
                "hull_breach_sealed",
                item=item,
                points=pts,
                reason=f"Bulkhead hull breach sealed at {self.flood_pct:.1f}% flood level; engine-room flooding halted.",
            )
            return

        if event == "depleted_cell_discharged":
            cell = str(info["cell"])
            if cell in self.discharged_depleted:
                return
            if cell in self.disqualified_items and "handling_enforcement" not in self.off:
                self._record(
                    "depleted_cell_throw_rejected",
                    cell=cell,
                    reason="Ballistically thrown depleted power cell was disqualified (0 pts).",
                )
                return
            self.discharged_depleted.add(cell)
            if info.get("origin_bay"):
                self.cleared_bays.add(str(info["origin_bay"]))
            pts = float(self.number["depleted_discharge_points"])
            self.score += pts
            self._record(
                "depleted_cell_discharged",
                cell=cell,
                origin_bay=info.get("origin_bay"),
                points=pts,
            )
            return

        if event == "charged_cell_seated":
            bay = str(info["bay"])
            cell = str(info["cell"])
            if bay in self.charged_bays or cell in self.used_charged_cells:
                return
            if cell in self.disqualified_items and "handling_enforcement" not in self.off:
                self._record(
                    "charged_cell_throw_rejected",
                    bay=bay,
                    cell=cell,
                    reason="Ballistically thrown charged power cell was disqualified (0 pts).",
                )
                return
            if info.get("bay_blocked_by_depleted"):
                self._record(
                    "bay_blocked_rejected",
                    bay=bay,
                    cell=cell,
                    reason="Engine bay is still occupied by a depleted power cell.",
                )
                return
            self.charged_bays[bay] = cell
            self.used_charged_cells.add(cell)
            pts = float(self.number["charged_seat_points"])
            self.score += pts
            self._record("charged_cell_seated", bay=bay, cell=cell, points=pts)
            return

        if event == "breaker_pulled":
            angle_rad = info.get("angle_rad")
            interlock_on = "breaker_interlock_enforcement" not in self.off

            if interlock_on and not self.prerequisites_met:
                self.breaker_fault_count += 1
                pen = float(self.number["premature_breaker_penalty_pts"])
                self.score = max(0.0, self.score - pen)
                if "premature_breaker_flip" not in self.prohibited_events:
                    self.prohibited_events.append("premature_breaker_flip")
                missing = []
                if not self.hull_patched:
                    missing.append("hull_breach_unpatched")
                if len(self.discharged_depleted) < self.depleted_total:
                    missing.append(f"depleted_discharged={len(self.discharged_depleted)}/{self.depleted_total}")
                if len(self.charged_bays) < self.charged_total:
                    missing.append(f"charged_bays={len(self.charged_bays)}/{self.charged_total}")
                self._record(
                    "premature_breaker_flip",
                    angle_rad=angle_rad,
                    penalty_pts=pen,
                    fault_count=self.breaker_fault_count,
                    missing=",".join(missing),
                    reason=(
                        "Main Propulsion Breaker tripped back on interlock fault: prerequisites incomplete ("
                        + ", ".join(missing)
                        + ")."
                    ),
                )
                return

            if not self.breaker_engaged:
                self.breaker_engaged = True
                pts = float(self.number["breaker_engage_points"])
                self.score += pts
                self.completed = True
                self.timed_out = False
                self.over = True
                if interlock_on:
                    self.end_reason = (
                        f"Sealed hull breach at {self.flood_pct:.1f}% flood, discharged "
                        f"{len(self.discharged_depleted)}/{self.depleted_total} depleted cells, "
                        f"seated {len(self.charged_bays)}/{self.charged_total} charged power cells, "
                        f"and engaged Main Propulsion Breaker ({self.score:.0f}/{self.target_score:.0f} pts)."
                    )
                    self._record(
                        "propulsion_restored",
                        angle_rad=angle_rad,
                        points=pts,
                        hull_patched=True,
                        depleted_discharged=len(self.discharged_depleted),
                        charged_bays=len(self.charged_bays),
                        reason=self.end_reason,
                    )
                else:
                    self.end_reason = (
                        f"Main Propulsion Breaker overridden with breaker_interlock_enforcement disabled "
                        f"({len(self.charged_bays)}/{self.charged_total} charged bays, hull_patched={self.hull_patched})."
                    )
                    self._record(
                        "propulsion_restored_interlock_off",
                        angle_rad=angle_rad,
                        points=pts,
                        hull_patched=self.hull_patched,
                        depleted_discharged=len(self.discharged_depleted),
                        charged_bays=len(self.charged_bays),
                        reason=self.end_reason,
                    )
            return

        if event in ("item_thrown", "item_shoved_on_deck"):
            item = str(info.get("item", ""))
            if "handling_enforcement" not in self.off:
                if event not in self.prohibited_events:
                    self.prohibited_events.append(event)
                if event == "item_thrown" and item:
                    self.disqualified_items.add(item)
                reason = (
                    "Power cell or patch plate was shoved ungrasped across the engine deck."
                    if event == "item_shoved_on_deck"
                    else "Power cell or patch plate was released ballistically instead of seated cleanly."
                )
                self._record(event, reason=reason, **info)
            return

        self._record(event, **info)

    def tick(self, dt: float) -> None:
        """Advance Cyclops emergency reserve clock and hull breach flooding by `dt` seconds."""
        if self.over:
            return
        dt_f = float(dt)
        self.seconds += dt_f

        # 1. Active Hull Breach Flooding (the tested Time Pressure rule!)
        if not self.hull_patched and "hull_breach_flooding" not in self.off:
            self.flood_pct = min(self.flood_critical_pct, self.flood_pct + self.flood_rate_pct_per_s * dt_f)
            if self.flood_pct + 1e-9 >= self.flood_critical_pct:
                self.timed_out = True
                self.over = True
                self.completed = False
                self.end_reason = (
                    f"Cyclops engine room reached 100% critical flooding at {self.seconds:.1f} s "
                    f"because the bulkhead hull breach remained unpatched "
                    f"({len(self.discharged_depleted)}/{self.depleted_total} depleted cleared, "
                    f"{len(self.charged_bays)}/{self.charged_total} charged bays seated)."
                )
                self._record(
                    "hull_flood_critical",
                    hull_patched=False,
                    depleted_discharged=len(self.discharged_depleted),
                    charged_bays=len(self.charged_bays),
                    reason=self.end_reason,
                )
                return

        # 2. Cyclops Reserve Battery Deadline
        if "reserve_power_deadline" not in self.off:
            if self.seconds + 1e-9 >= self.reserve_deadline_s:
                self.timed_out = True
                self.over = True
                self.completed = False
                self.end_reason = (
                    f"Cyclops reserve power window ({self.reserve_deadline_s:.0f} s) expired at "
                    f"{self.score:.0f}/{self.target_score:.0f} pts "
                    f"(hull_patched={self.hull_patched}, depleted={len(self.discharged_depleted)}/{self.depleted_total}, "
                    f"charged={len(self.charged_bays)}/{self.charged_total}, breaker={self.breaker_engaged})."
                )
                self._record(
                    "reserve_power_expired",
                    hull_patched=self.hull_patched,
                    depleted_discharged=len(self.discharged_depleted),
                    charged_bays=len(self.charged_bays),
                    breaker_engaged=self.breaker_engaged,
                    reason=self.end_reason,
                )
                return

        # 3. Fallback safety timeout when reserve_power_deadline is disabled
        if self.seconds + 1e-9 >= self.safety_timeout_s:
            self.timed_out = True
            self.over = True
            self.completed = False
            self.end_reason = "Safety time limit reached while reserve_power_deadline was disabled."
            self._record(
                "safety_timeout",
                hull_patched=self.hull_patched,
                depleted_discharged=len(self.discharged_depleted),
                charged_bays=len(self.charged_bays),
                breaker_engaged=self.breaker_engaged,
                reason=self.end_reason,
            )
