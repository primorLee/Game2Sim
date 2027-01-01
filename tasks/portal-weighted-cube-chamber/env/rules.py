"""Rules of Portal: Aperture Science Weighted Cube & Chamberlock Test Chamber.

Pure Python 3.9+ standard library only (no simulator imports). Physical events
enter via `happen()`, simulated time advances via `tick()`, and every milestone,
mechanism transition, hazard contact, or ending is recorded in `trace`.
"""

from __future__ import annotations

# (value_in_game, value_here, unit, origin)
NUMBERS = {
    "cube_mass_kg": (
        40.0,
        2.20,
        "kg",
        "source+own choice: Portal Weighted Storage/Companion Cubes are heavy test blocks; scaled to 2.20 kg inside real Franka Panda 3.0 kg payload so only a heavy cube (>=1.8 kg) compresses each Super Button",
    ),
    "min_button_trigger_mass_kg": (
        40.0,
        1.80,
        "kg",
        "own choice: minimum resting mass required to physically compress the 860 N/m spring-loaded Super Button past 18 mm",
    ),
    "button_depression_threshold_m": (
        0.02,
        0.018,
        "m",
        "measured+own choice: physical vertical slide depression threshold (18 mm of 32 mm travel; 2.2 kg cube settles at ~24.7 mm, 0.8 kg light load settles at ~8.7 mm)",
    ),
    "button_hold_s": (
        0.20,
        0.20,
        "s",
        "own choice: continuous spring depression hold required to latch button state and reject glancing hits",
    ),
    "button_release_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: continuous unpressed spring duration before button releases and linked glass security gate closes",
    ),
    "gate_open_threshold_m": (
        0.72,
        0.72,
        "m",
        "measured: physical sliding displacement per leaf of the split glass security gate (out of 0.92 m stroke) marking the doorway clear",
    ),
    "lever_detent_angle_rad": (
        0.7854,
        0.7854,
        "rad",
        "own choice: 45 deg physical hinge angle of the Aperture Release Lever required to unlatch the Pedestal Dropper",
    ),
    "lever_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: continuous hold past 45 deg detent before dropper containment rails retract",
    ),
    "dropper_settle_hold_s": (
        0.20,
        0.20,
        "s",
        "own choice: continuous stationary rest of Companion Cube B on the lower pickup tray after gravity drop",
    ),
    "exit_door_open_threshold_m": (
        0.55,
        0.55,
        "m",
        "measured: physical sliding displacement per leaf of the Chamberlock Exit Door (out of 0.72 m stroke) confirming unlock",
    ),
    "hazard_strike_hold_s": (
        0.03,
        0.03,
        "s",
        "own choice: physical contact duration with the sweeping Emancipation / Crusher Hazard Bar causing safety termination",
    ),
    "hazard_penalty_pts": (
        25.0,
        25.0,
        "pts",
        "own choice: benchmark safety penalty applied on Emancipation / Crusher Hazard Bar collision",
    ),
    "throw_speed_mps": (
        1.15,
        1.15,
        "m/s",
        "own choice: horizontal ballistic release speed threshold flagging prohibited cube throwing",
    ),
    "floor_shove_dist_m": (
        0.65,
        0.65,
        "m",
        "own choice: ungrasped horizontal slide along the chamber floor flagging prohibited shoving",
    ),
    "test_time_limit_s": (
        180.0,
        80.0,
        "s",
        "own choice+measured: added benchmark test-chamber timer calibrated from dev seeds 0..7 (1.56x slowest win of 51.4 s) since Portal chambers have no hard countdown",
    ),
    "safety_timeout_s": (
        240.0,
        160.0,
        "s",
        "own choice: fallback ceiling when test_time_limit is disabled",
    ),
}

# Switchable rules for Check 2, shortcut ablations, and unit tests
RULES = {
    "hazard_bar_enforcement": (
        "The sweeping Emancipation / Crusher Hazard Bar cycles across the central transit corridor; "
        "colliding with the active bar incurs a safety penalty and immediately fails the test."
    ),
    "dual_button_and_lever_enforcement": (
        "Button 1 must stay physically depressed by Cube A to keep the glass gate open, the hinged "
        "Aperture Release Lever must be latched past 45 deg to drop Companion Cube B, and BOTH "
        "Button 1 and Button 2 must be simultaneously depressed (>= 18 mm) to unlock the Chamberlock Exit."
    ),
    "handling_enforcement": (
        "Heavy cubes must be lifted and carried cleanly rather than ballistically thrown or shoved "
        "ungrasped across the chamber floor."
    ),
    "test_time_limit": (
        "The Aperture test chamber benchmark timer ends the trial as timed_out if the Chamberlock "
        "has not opened before the clock reaches 0:00."
    ),
}


class Game:
    """State machine for Portal: Weighted Cube & Aperture Chamberlock Test Chamber."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = set(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}
        self.test_time_limit_s = float(self.number["test_time_limit_s"])
        self.safety_timeout_s = float(self.number["safety_timeout_s"])

        self.seconds = 0.0
        self.completed = False
        self.timed_out = False
        self.over = False
        self.end_reason = ""

        # Live physical mechanism state
        self.button_1_pressed = False
        self.button_1_ever_pressed = False
        self.button_1_cube: str | None = None
        self.button_2_pressed = False
        self.button_2_ever_pressed = False
        self.button_2_cube: str | None = None

        self.security_gate_open = False
        self.release_lever_latched = False
        self.companion_cube_dropped = False
        self.chamberlock_unlocked = False
        self.chamberlock_cleared = False

        # Penalties, violations, and event trace
        self.hazard_penalty = 0.0
        self.hazard_struck = False
        self.disqualified_cubes: set[str] = set()
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def source_score(self) -> float:
        """Dense Aperture chamber milestone count (0..6):
        1: Button 1 actively depressed (or latched if enforcement off)
        2: Sliding Glass Security Gate open
        3: Hinged Aperture Release Lever latched
        4: Companion Cube B dropped onto pickup tray
        5: Button 2 actively depressed
        6: Chamberlock Exit cleared
        """
        b1_ok = self.button_1_pressed or (
            "dual_button_and_lever_enforcement" in self.off and self.button_1_ever_pressed
        )
        pts = 0.0
        if b1_ok:
            pts += 1.0
        if self.security_gate_open:
            pts += 1.0
        if self.release_lever_latched:
            pts += 1.0
        if self.companion_cube_dropped:
            pts += 1.0
        if self.button_2_pressed:
            pts += 1.0
        if self.chamberlock_cleared:
            pts += 1.0
        return pts

    @property
    def score(self) -> float:
        return self.source_score

    @property
    def benchmark_score(self) -> float:
        """Dense 0..100 score reflecting Aperture chamber milestones minus hazard penalty."""
        b1_ok = self.button_1_pressed or (
            "dual_button_and_lever_enforcement" in self.off and self.button_1_ever_pressed
        )
        pts = 0.0
        if b1_ok:
            pts += 15.0
        if self.security_gate_open:
            pts += 15.0
        if self.release_lever_latched:
            pts += 20.0
        if self.companion_cube_dropped:
            pts += 15.0
        if self.button_2_pressed:
            pts += 20.0
        if self.chamberlock_cleared:
            pts += 15.0
        pts = max(0.0, min(100.0, pts - self.hazard_penalty))
        return round(pts, 2)

    @property
    def time_remaining_s(self) -> float:
        if "test_time_limit" in self.off:
            return max(0.0, self.safety_timeout_s - self.seconds)
        return max(0.0, self.test_time_limit_s - self.seconds)

    @property
    def clock_str(self) -> str:
        rem = max(0.0, self.time_remaining_s)
        mm = int(rem // 60)
        ss = int(rem % 60)
        return f"{mm:01d}:{ss:02d}"

    def can_unlock_chamberlock(self) -> bool:
        """Whether chamberlock exit conditions are satisfied under current rules."""
        if "dual_button_and_lever_enforcement" in self.off:
            return bool(self.button_1_ever_pressed and self.button_2_pressed)
        return bool(
            self.button_1_pressed
            and self.button_2_pressed
            and self.release_lever_latched
            and self.companion_cube_dropped
            and (self.button_1_cube != self.button_2_cube or self.button_1_cube is None)
        )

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

    def _check_chamberlock_unlock(self) -> None:
        if not self.chamberlock_unlocked and self.can_unlock_chamberlock():
            self.chamberlock_unlocked = True
            self._record(
                "chamberlock_unlocked",
                reason="Both 1500 MW Super Buttons compressed and Aperture Release Lever latched; Chamberlock Exit opening.",
            )

    def happen(self, event: str, **info) -> None:
        """Process one physical or action event emitted by detectors or robot skills."""
        if self.over:
            return

        if event in (
            "drive_arrived",
            "cube_picked_up",
            "cube_dropped",
            "hazard_wait_started",
            "hazard_transit_cleared",
        ):
            self._record(event, **info)
            return

        if event == "button_1_pressed":
            cube = info.get("cube")
            if cube and str(cube) in self.disqualified_cubes and "handling_enforcement" not in self.off:
                self._record(
                    "cube_throw_rejected",
                    cube=cube,
                    button="button_1",
                    reason="Ballistically thrown cube cannot latch Super Button 1.",
                )
                return
            if not self.button_1_pressed:
                self.button_1_pressed = True
                self.button_1_ever_pressed = True
                self.button_1_cube = str(cube) if cube else None
                self._record("button_1_pressed", **info)
                self._check_chamberlock_unlock()
            return

        if event == "button_1_released":
            if self.button_1_pressed:
                self.button_1_pressed = False
                self.button_1_cube = None
                self._record("button_1_released", **info)
            return

        if event == "security_gate_opened":
            if not self.security_gate_open:
                self.security_gate_open = True
                self._record("security_gate_opened", **info)
            return

        if event == "security_gate_closed":
            if self.security_gate_open:
                self.security_gate_open = False
                self._record("security_gate_closed", **info)
            return

        if event == "release_lever_pulled":
            if not self.release_lever_latched:
                self.release_lever_latched = True
                self._record("release_lever_pulled", **info)
                self._check_chamberlock_unlock()
            return

        if event == "companion_cube_dropped":
            if not self.companion_cube_dropped:
                self.companion_cube_dropped = True
                self._record("companion_cube_dropped", **info)
                self._check_chamberlock_unlock()
            return

        if event == "button_2_pressed":
            cube = info.get("cube")
            if cube and str(cube) in self.disqualified_cubes and "handling_enforcement" not in self.off:
                self._record(
                    "cube_throw_rejected",
                    cube=cube,
                    button="button_2",
                    reason="Ballistically thrown cube cannot latch Super Button 2.",
                )
                return
            if not self.button_2_pressed:
                self.button_2_pressed = True
                self.button_2_ever_pressed = True
                self.button_2_cube = str(cube) if cube else None
                self._record("button_2_pressed", **info)
                # Detect prohibited single-cube relay / lever-skipping shortcut attempt
                if (
                    "dual_button_and_lever_enforcement" not in self.off
                    and (not self.button_1_pressed or not self.release_lever_latched)
                ):
                    if "single_cube_relay_attempt" not in self.prohibited_events:
                        self.prohibited_events.append("single_cube_relay_attempt")
                        self._record(
                            "single_cube_relay_attempt",
                            cube=cube,
                            button_1_pressed=bool(self.button_1_pressed),
                            release_lever_latched=bool(self.release_lever_latched),
                            reason=(
                                "Attempted to unlock Chamberlock by pressing Button 2 without keeping "
                                "Button 1 weighted and latching the Aperture Release Lever."
                            ),
                        )
                self._check_chamberlock_unlock()
            return

        if event == "button_2_released":
            if self.button_2_pressed:
                self.button_2_pressed = False
                self.button_2_cube = None
                self._record("button_2_released", **info)
            return

        if event == "chamberlock_cleared":
            if self.can_unlock_chamberlock() and not self.chamberlock_cleared:
                self.chamberlock_unlocked = True
                self.chamberlock_cleared = True
                self.completed = True
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Aperture Chamberlock Exit opened with both 1500 MW Super Buttons physically "
                    "compressed and the Release Lever latched."
                )
                self._record("chamberlock_cleared", reason=self.end_reason, **info)
            return

        if event == "hazard_bar_strike":
            if "hazard_bar_enforcement" not in self.off:
                self.hazard_struck = True
                self.hazard_penalty = float(self.number["hazard_penalty_pts"])
                self.completed = False
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Struck by the sweeping Aperture Emancipation / Crusher Hazard Bar "
                    "in the central transit corridor."
                )
                self._record("hazard_bar_strike", reason=self.end_reason, **info)
            return

        if event == "arm_button_nudge_attempt":
            if "dual_button_and_lever_enforcement" not in self.off:
                self.prohibited_events.append("arm_button_nudge_attempt")
                self._record(
                    "arm_button_nudge_attempt",
                    reason="Robot arm/chassis pressed a 1500 MW Super Button directly without a weighted cube.",
                    **info,
                )
            return

        if event in ("cube_thrown", "cube_shoved_on_floor"):
            cube = str(info.get("cube", ""))
            if "handling_enforcement" not in self.off:
                self.prohibited_events.append(event)
                if event == "cube_thrown" and cube:
                    self.disqualified_cubes.add(cube)
                reason = (
                    "Weighted cube was shoved ungrasped along the chamber floor."
                    if event == "cube_shoved_on_floor"
                    else "Weighted cube was ballistically thrown instead of placed."
                )
                self._record(event, reason=reason, **info)
            return

        self._record(event, **info)

    def tick(self, dt: float) -> None:
        """Advance chamber clock by `dt` seconds and check timer expiration."""
        if self.over:
            return
        self.seconds += float(dt)

        if "test_time_limit" not in self.off:
            if self.seconds + 1e-9 >= self.test_time_limit_s:
                self.timed_out = True
                self.over = True
                self.completed = False
                self.end_reason = (
                    f"Aperture test chamber clock ({self.test_time_limit_s:.0f} s) expired "
                    f"at {self.source_score:.0f}/6 milestones."
                )
                self._record("test_time_expired", reason=self.end_reason)
                return

        if self.seconds + 1e-9 >= self.safety_timeout_s:
            self.timed_out = True
            self.over = True
            self.completed = False
            self.end_reason = "Safety time limit reached while test_time_limit was disabled."
            self._record("safety_timeout", reason=self.end_reason)
