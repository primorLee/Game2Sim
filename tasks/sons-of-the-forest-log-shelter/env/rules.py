"""Rules of Sons of the Forest: Log Shelter tree felling, timber hauling, and gate latching.

Pure Python 3.9+ standard library only (no simulator imports). Physical events
enter via `happen()`, simulated time advances via `tick()`, and every scored
sub-goal, raider interaction, or ending is recorded in `trace`.
"""

from __future__ import annotations

# (value_in_game, value_here, unit, origin)
NUMBERS = {
    "saplings_total": (
        2,
        2,
        "saplings",
        "own choice: two notched young pine saplings on hinged stumps at the north forest harvest edge",
    ),
    "logs_total": (
        5,
        5,
        "logs",
        "source+own choice: Sons of the Forest log-cabin wall section requires multiple full logs; sized to 5 logs (2 sapling-felled + 3 stacked on timber crib) for one mobile manipulator",
    ),
    "sapling_fell_points": (
        1.0,
        1.0,
        "pts",
        "own choice: +1 pt per notched sapling physically felled past 65 deg (2 pts total)",
    ),
    "log_seat_points": (
        1.0,
        1.0,
        "pts",
        "own choice: +1 pt per timber log seated cleanly inside a shelter wall bay (5 pts total)",
    ),
    "gate_latch_points": (
        1.0,
        1.0,
        "pts",
        "own choice: +1 pt for swinging the hinged defensive shelter gate crossbar past 45 deg",
    ),
    "target_score_pts": (
        8.0,
        8.0,
        "pts",
        "own choice: 8 scored sub-goals (2 saplings felled + 5 logs seated + 1 defensive gate latched)",
    ),
    "dusk_time_limit_s": (
        1440.0,
        175.0,
        "s",
        "source+measured: ~24-minute (1440 s) daytime harvest window in Sons of the Forest short-day setting scaled by lambda=0.1215 to 175 s (~25 s headroom above slowest win trial on dev seeds 0-7)",
    ),
    "safety_timeout_s": (
        2400.0,
        240.0,
        "s",
        "own choice: fallback ceiling when dusk_time_limit is disabled",
    ),
    "sapling_fell_angle_rad": (
        1.1345,
        1.1345,
        "rad",
        "own choice: 65 deg physical hinge lean of a notched sapling stump required to fell the tree",
    ),
    "sapling_fell_hold_s": (
        0.12,
        0.12,
        "s",
        "own choice: continuous hold past 65 deg to confirm a felled sapling",
    ),
    "gate_latch_angle_rad": (
        0.7854,
        0.7854,
        "rad",
        "own choice: 45 deg physical swing of the hinged defensive gate crossbar required to secure the shelter",
    ),
    "gate_latch_hold_s": (
        0.12,
        0.12,
        "s",
        "own choice: continuous hold past 45 deg to latch the shelter gate",
    ),
    "bay_settle_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: continuous stationary rest of a released log inside its shelter wall bay",
    ),
    "gate_unlatched_grace_s": (
        4.0,
        4.0,
        "s",
        "own choice: stationary idle grace period after all 5 logs are seated before flagging gate_left_unlatched",
    ),
    "raider_detect_radius_m": (
        4.25,
        4.25,
        "m",
        "own choice: unobstructed line-of-sight detection reach of the patrolling Forest Raider across the central clearing trail",
    ),
    "raider_ambush_radius_m": (
        0.86,
        0.86,
        "m",
        "own choice: physical contact ambush radius of the patrolling Forest Raider",
    ),
    "raider_ambush_hold_s": (
        0.05,
        0.05,
        "s",
        "own choice: continuous ambush contact overlap before mission failure triggers",
    ),
    "floor_shove_dist_m": (
        0.65,
        0.65,
        "m",
        "own choice: maximum ungrasped horizontal slide of a log along the forest floor before flagging shoving",
    ),
    "throw_speed_mps": (
        1.20,
        1.20,
        "m/s",
        "own choice: horizontal ballistic release speed threshold flagging prohibited log throwing",
    ),
    "sapling_log_mass_kg": (
        0.62,
        0.62,
        "kg",
        "own choice: scaled fresh sapling log mass comfortably inside real Franka Panda 3.0 kg payload",
    ),
    "crib_log_mass_kg": (
        0.58,
        0.58,
        "kg",
        "own choice: scaled seasoned crib log mass comfortably inside real Franka Panda 3.0 kg payload",
    ),
}

# Switchable rules for Check 2 and shortcut ablations
RULES = {
    "raider_patrol_enforcement": (
        "The patrolling Forest Raider scouts the open central clearing trail, alerting and ambushing "
        "any builder spotted unobstructed inside the central trail instead of using the boulder-screened treeline corridor."
    ),
    "gate_latch_enforcement": (
        "After seating all five timber logs into the shelter wall frame, the physical hinged defensive "
        "gate crossbar must be swung past 45 deg to secure the shelter; leaving the gate unlatched logs "
        "prohibited event `gate_left_unlatched` and prevents completion."
    ),
    "handling_enforcement": (
        "Timber logs may not be ballistically thrown or shoved ungrasped across the forest floor."
    ),
    "dusk_time_limit": (
        "The daylight harvest clock ends the trial at dusk (0:00) if the log shelter is not completed."
    ),
}


class Game:
    """State machine for Sons of the Forest: Log Shelter felling, building, and stealth."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = set(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}
        self.saplings_total = int(self.number["saplings_total"])
        self.logs_total = int(self.number["logs_total"])
        self.dusk_time_limit_s = float(self.number["dusk_time_limit_s"])
        self.safety_timeout_s = float(self.number["safety_timeout_s"])

        # When gate_latch_enforcement is switched off, the shelter completes once 2 saplings are felled + 5 logs seated
        self.target_score = (
            float(
                self.saplings_total * self.number["sapling_fell_points"]
                + self.logs_total * self.number["log_seat_points"]
            )
            if "gate_latch_enforcement" in self.off
            else float(self.number["target_score_pts"])
        )

        self.seconds = 0.0
        self.score = 0.0
        self.completed = False
        self.timed_out = False
        self.over = False
        self.end_reason = ""

        # Sapling felling, log seating, gate latch, and raider alert state
        self.felled_saplings: set[str] = set()
        self.seated_logs: dict[str, str] = {}  # bay_name -> log_name
        self.used_logs: set[str] = set()
        self.disqualified_logs: set[str] = set()
        self.gate_latched = False
        self.gate_unlatched_flagged = False
        self.raider_alerted = False
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def benchmark_score(self) -> float:
        """Normalized 0..100 score proportional to completed shelter milestones."""
        return round(max(0.0, min(100.0, 100.0 * self.score / max(self.target_score, 1e-6))), 2)

    @property
    def time_remaining_s(self) -> float:
        if "dusk_time_limit" in self.off:
            return max(0.0, self.safety_timeout_s - self.seconds)
        return max(0.0, self.dusk_time_limit_s - self.seconds)

    @property
    def clock_str(self) -> str:
        rem = max(0.0, self.time_remaining_s)
        mm = int(rem // 60)
        ss = int(rem % 60)
        return f"{mm:01d}:{ss:02d}"

    def _record(self, event: str, **info) -> None:
        entry = {"t": round(self.seconds, 3), "event": event, "score": round(self.score, 2)}
        for k, v in info.items():
            if v is not None:
                entry[k] = v
        self.trace.append(entry)

    def _check_completion(self) -> None:
        if self.over:
            return
        saplings_ok = len(self.felled_saplings) >= self.saplings_total
        logs_ok = len(self.seated_logs) >= self.logs_total
        gate_ok = self.gate_latched or ("gate_latch_enforcement" in self.off)
        if saplings_ok and logs_ok and gate_ok:
            self.completed = True
            self.timed_out = False
            self.over = True
            if self.gate_latched:
                self.end_reason = (
                    f"Felled {len(self.felled_saplings)}/{self.saplings_total} saplings, seated "
                    f"{len(self.seated_logs)}/{self.logs_total} logs, and latched defensive gate "
                    f"({self.score:.0f}/{self.target_score:.0f} pts)."
                )
                self._record(
                    "shelter_completed",
                    saplings_felled=len(self.felled_saplings),
                    logs_seated=len(self.seated_logs),
                    gate_latched=True,
                    reason=self.end_reason,
                )
            else:
                self.end_reason = (
                    f"Felled {len(self.felled_saplings)}/{self.saplings_total} saplings and seated "
                    f"{len(self.seated_logs)}/{self.logs_total} logs with gate_latch_enforcement disabled "
                    f"({self.score:.0f}/{self.target_score:.0f} pts)."
                )
                self._record(
                    "shelter_completed_unlatched",
                    saplings_felled=len(self.felled_saplings),
                    logs_seated=len(self.seated_logs),
                    gate_latched=False,
                    reason=self.end_reason,
                )

    def happen(self, event: str, **info) -> None:
        """Process one physical or action event emitted by detectors or robot skills."""
        if self.over:
            return

        if event in ("drive_arrived", "log_picked_up", "log_dropped", "stealth_corridor_used"):
            self._record(event, **info)
            return

        if event == "raider_alerted":
            if "raider_patrol_enforcement" not in self.off and not self.raider_alerted:
                self.raider_alerted = True
                self._record(
                    "raider_alerted",
                    reason="Patrolling Forest Raider spotted builder crossing the open central clearing trail.",
                    **info,
                )
            return

        if event == "raider_ambush":
            if "raider_patrol_enforcement" not in self.off:
                self.completed = False
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Ambushed by the patrolling Forest Raider on the open central clearing trail."
                )
                self._record("raider_ambush", reason=self.end_reason, **info)
            return

        if event == "sapling_felled":
            sapling = str(info["sapling"])
            if sapling in self.felled_saplings:
                return
            self.felled_saplings.add(sapling)
            pts = float(self.number["sapling_fell_points"])
            self.score += pts
            self._record(
                "sapling_felled",
                sapling=sapling,
                points=pts,
                angle_rad=info.get("angle_rad"),
            )
            self._check_completion()
            return

        if event == "log_seated":
            bay = str(info["bay"])
            log = str(info["log"])
            if bay in self.seated_logs or log in self.used_logs:
                return
            if log in self.disqualified_logs and "handling_enforcement" not in self.off:
                self._record(
                    "log_throw_rejected",
                    bay=bay,
                    log=log,
                    reason="Ballistically thrown timber log was disqualified (0 pts).",
                )
                return
            parent_sapling = info.get("requires_sapling")
            if parent_sapling and str(parent_sapling) not in self.felled_saplings:
                self._record(
                    "unfelled_sapling_log_rejected",
                    bay=bay,
                    log=log,
                    sapling=str(parent_sapling),
                    reason="Fresh timber log cannot be credited before its notched sapling is felled.",
                )
                return
            self.seated_logs[bay] = log
            self.used_logs.add(log)
            pts = float(self.number["log_seat_points"])
            self.score += pts
            self._record("log_seated", bay=bay, log=log, points=pts)
            self._check_completion()
            return

        if event == "gate_latched":
            if self.gate_latched:
                return
            self.gate_latched = True
            if "gate_latch_enforcement" not in self.off:
                pts = float(self.number["gate_latch_points"])
                self.score += pts
            else:
                pts = 0.0
            self._record(
                "gate_latched",
                points=pts,
                angle_rad=info.get("angle_rad"),
                reason="Defensive log-shelter gate crossbar swung past 45 deg and locked.",
            )
            self._check_completion()
            return

        if event == "gate_left_unlatched":
            if "gate_latch_enforcement" not in self.off and not self.gate_latched and not self.gate_unlatched_flagged:
                self.gate_unlatched_flagged = True
                self.prohibited_events.append("gate_left_unlatched")
                self._record(
                    "gate_left_unlatched",
                    logs_seated=len(self.seated_logs),
                    reason="All five shelter logs were seated, but the defensive gate crossbar was left unlatched.",
                    **info,
                )
            return

        if event in ("log_thrown", "log_shoved_on_floor"):
            log = str(info.get("log", ""))
            if "handling_enforcement" not in self.off:
                self.prohibited_events.append(event)
                if event == "log_thrown" and log:
                    self.disqualified_logs.add(log)
                reason = (
                    "Timber log was shoved ungrasped along the forest floor."
                    if event == "log_shoved_on_floor"
                    else "Timber log was released ballistically instead of carried and seated cleanly."
                )
                self._record(event, reason=reason, **info)
            return

        self._record(event, **info)

    def tick(self, dt: float) -> None:
        """Advance forest daylight clock by `dt` seconds and check dusk expiration."""
        if self.over:
            return
        self.seconds += float(dt)

        if "dusk_time_limit" not in self.off:
            if self.seconds + 1e-9 >= self.dusk_time_limit_s:
                self.timed_out = True
                self.over = True
                self.completed = False
                self.end_reason = (
                    f"Forest daylight window ({self.dusk_time_limit_s:.0f} s) expired at "
                    f"{self.score:.0f}/{self.target_score:.0f} pts "
                    f"({len(self.felled_saplings)}/{self.saplings_total} saplings, "
                    f"{len(self.seated_logs)}/{self.logs_total} logs, gate_latched={self.gate_latched})."
                )
                self._record(
                    "dusk_time_expired",
                    saplings_felled=len(self.felled_saplings),
                    logs_seated=len(self.seated_logs),
                    gate_latched=self.gate_latched,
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
                saplings_felled=len(self.felled_saplings),
                logs_seated=len(self.seated_logs),
                gate_latched=self.gate_latched,
                reason=self.end_reason,
            )
