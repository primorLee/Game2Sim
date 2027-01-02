"""Rules of Baba Is You: Physical Word-Block Rule Manipulation Chamber.

Pure Python 3.9+ standard library only (no simulator imports). Physical events
enter via `happen()`, simulated time advances via `tick()`, and every rule
sentence transition, barrier/door change, hazard contact, or ending is recorded
in `trace`.
"""

from __future__ import annotations

# (value_in_game, value_here, unit, origin)
NUMBERS = {
    "word_block_mass_kg": (
        1.0,
        2.00,
        "kg",
        "own choice: physical Word Blocks (STOP, OPEN, WIN) weigh 2.00 kg inside the Franka Panda 3.0 kg payload so only a heavy Word Block (>= 1.60 kg) compresses a 780 N/m rule-slot spring past 18 mm",
    ),
    "baba_token_mass_kg": (
        1.0,
        1.20,
        "kg",
        "own choice: lighter 1.20 kg Baba Token settles at ~14.9 mm (< 18 mm) on a rule slot, physically preventing the Baba Token from spoofing a heavy Word Block",
    ),
    "min_slot_trigger_mass_kg": (
        1.0,
        1.60,
        "kg",
        "own choice: minimum resting block mass required to physically compress each 780 N/m floor rule-slot pedestal past 18 mm",
    ),
    "slot_depression_threshold_m": (
        0.02,
        0.018,
        "m",
        "measured+own choice: physical vertical slide depression threshold (18 mm of 32 mm travel; 2.00 kg Word Block settles at ~25.0 mm, 1.20 kg Baba Token settles at ~14.9 mm)",
    ),
    "slot_hold_s": (
        0.20,
        0.20,
        "s",
        "own choice: continuous spring depression hold required to latch a floor rule sentence and reject glancing hits",
    ),
    "slot_release_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: continuous unpressed spring duration before a rule sentence breaks and its linked mechanism reverts",
    ),
    "barrier_open_threshold_m": (
        0.72,
        0.72,
        "m",
        "measured: physical sliding displacement per leaf of the split Brick Barrier Wall (out of 0.90 m stroke) opening the West Corridor once WALL IS STOP breaks",
    ),
    "vault_open_threshold_m": (
        0.72,
        0.72,
        "m",
        "measured: physical sliding displacement per leaf of the split Locked Vault Door (out of 0.90 m stroke) opening the East Vault while DOOR IS OPEN holds",
    ),
    "flag_settle_hold_s": (
        0.20,
        0.20,
        "s",
        "own choice: continuous stationary rest of the Baba Token on the Golden Victory Flag Pad required to trigger victory",
    ),
    "skull_contact_hold_s": (
        0.03,
        0.03,
        "s",
        "own choice: physical contact duration with the patrolling SKULL IS DEFEAT hazard monolith causing instant DEFEAT failure",
    ),
    "skull_penalty_pts": (
        25.0,
        25.0,
        "pts",
        "own choice: benchmark safety penalty applied on SKULL IS DEFEAT hazard collision",
    ),
    "throw_speed_mps": (
        1.15,
        1.15,
        "m/s",
        "own choice: horizontal ballistic release speed threshold flagging prohibited block throwing",
    ),
    "floor_shove_dist_m": (
        0.65,
        0.65,
        "m",
        "own choice: ungrasped horizontal slide along the chamber floor flagging prohibited shoving",
    ),
    "chamber_time_limit_s": (
        180.0,
        105.0,
        "s",
        "own choice+measured: added benchmark chamber timer calibrated from dev seeds 0..7 (~1.55x slowest dev win) since Baba Is You puzzles have no hard countdown",
    ),
    "safety_timeout_s": (
        240.0,
        210.0,
        "s",
        "own choice: fallback ceiling when chamber_time_limit is disabled",
    ),
}

# Switchable rules for Check 2, shortcut ablations, and unit tests
RULES = {
    "skull_defeat_enforcement": (
        "The patrolling SKULL IS DEFEAT monolith sweeps across the middle aisle once DOOR IS OPEN "
        "activates; physical contact triggers immediate DEFEAT failure and a safety penalty."
    ),
    "rule_logic_enforcement": (
        "Delivering the Baba Token onto the Golden Flag Pad wins the level ONLY when WALL IS STOP "
        "has been broken, DOOR IS OPEN has been activated to retrieve WIN, and FLAG IS WIN is "
        "actively depressed (>= 18 mm) by the physical WIN Word Block."
    ),
    "handling_enforcement": (
        "Heavy Word Blocks and the Baba Token must be lifted and seated cleanly rather than "
        "ballistically thrown, shoved ungrasped along the floor, or spoofed by pressing a rule slot with the robot arm."
    ),
    "chamber_time_limit": (
        "The added benchmark chamber clock ends the trial as timed_out if victory has not been "
        "reached before the countdown expires."
    ),
}


class Game:
    """State machine for Baba Is You: Physical Word-Block Rule Manipulation Chamber."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = set(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}
        self.chamber_time_limit_s = float(self.number["chamber_time_limit_s"])
        self.safety_timeout_s = float(self.number["safety_timeout_s"])

        self.seconds = 0.0
        self.completed = False
        self.timed_out = False
        self.over = False
        self.end_reason = ""

        # Live physical rule-sentence states (WALL IS STOP begins ACTIVE at t = 0!)
        self.wall_is_stop = True
        self.wall_stop_ever_broken = False
        self.slot_wall_block: str | None = "block_stop"

        self.door_is_open = False
        self.door_open_ever_activated = False
        self.slot_door_block: str | None = None

        self.flag_is_win = False
        self.flag_win_ever_activated = False
        self.slot_flag_block: str | None = None

        # Live physical architectural states
        self.barrier_wall_open = False
        self.vault_door_open = False
        self.flag_victory_reached = False

        # Penalties, violations, and event trace
        self.skull_penalty = 0.0
        self.skull_struck = False
        self.disqualified_blocks: set[str] = set()
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def source_score(self) -> float:
        """Dense Baba Is You chamber milestone count (0..6):
        1: WALL IS STOP physically broken (STOP lifted off Slot 1)
        2: Heavy Brick Barrier Wall physically slid open
        3: DOOR IS OPEN physically active (OPEN seated on Slot 2)
        4: Locked Vault Door physically slid open
        5: FLAG IS WIN physically active (WIN seated on Slot 3)
        6: Baba Token delivered onto activated Golden Victory Flag Pad
        """
        pts = 0.0
        if not self.wall_is_stop:
            pts += 1.0
        if self.barrier_wall_open:
            pts += 1.0
        if self.door_is_open:
            pts += 1.0
        if self.vault_door_open:
            pts += 1.0
        if self.flag_is_win:
            pts += 1.0
        if self.flag_victory_reached:
            pts += 1.0
        return pts

    @property
    def score(self) -> float:
        return self.source_score

    @property
    def benchmark_score(self) -> float:
        """Dense 0..100 score reflecting physical rule & door milestones minus DEFEAT penalty."""
        pts = 0.0
        if not self.wall_is_stop:
            pts += 15.0
        if self.barrier_wall_open:
            pts += 15.0
        if self.door_is_open:
            pts += 15.0
        if self.vault_door_open:
            pts += 15.0
        if self.flag_is_win:
            pts += 20.0
        if self.flag_victory_reached:
            pts += 20.0
        pts = max(0.0, min(100.0, pts - self.skull_penalty))
        return round(pts, 2)

    @property
    def time_remaining_s(self) -> float:
        if "chamber_time_limit" in self.off:
            return max(0.0, self.safety_timeout_s - self.seconds)
        return max(0.0, self.chamber_time_limit_s - self.seconds)

    @property
    def clock_str(self) -> str:
        rem = max(0.0, self.time_remaining_s)
        mm = int(rem // 60)
        ss = int(rem % 60)
        return f"{mm:01d}:{ss:02d}"

    def can_win_on_flag(self) -> bool:
        """Whether delivering the Baba Token to the Flag Pad triggers victory under current rules."""
        if "rule_logic_enforcement" in self.off:
            return True
        return bool(
            (not self.wall_is_stop)
            and self.wall_stop_ever_broken
            and self.flag_is_win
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

    def happen(self, event: str, **info) -> None:
        """Process one physical or action event emitted by detectors or robot skills."""
        if self.over:
            return

        if event in (
            "drive_arrived",
            "object_picked_up",
            "object_released",
            "skull_wait_started",
            "skull_aisle_cleared",
            "block_parked",
        ):
            self._record(event, **info)
            return

        # --- Slot 1: WALL IS [slot_wall] ---
        if event == "slot_wall_released":
            self.slot_wall_block = None
            if self.wall_is_stop:
                self.wall_is_stop = False
                self.wall_stop_ever_broken = True
                self._record("wall_stop_broken", **info)
            return

        if event == "slot_wall_pressed":
            blk = str(info.get("block", ""))
            if blk in self.disqualified_blocks and "handling_enforcement" not in self.off:
                self._record("block_throw_rejected", block=blk, slot="slot_wall")
                return
            self.slot_wall_block = blk or None
            if blk == "block_stop" and not self.wall_is_stop:
                self.wall_is_stop = True
                self._record("wall_stop_restored", **info)
            else:
                self._record("slot_wall_wrong_block", **info)
            return

        if event == "barrier_wall_opened":
            if not self.barrier_wall_open:
                self.barrier_wall_open = True
                self._record("barrier_wall_opened", **info)
            return

        if event == "barrier_wall_closed":
            if self.barrier_wall_open:
                self.barrier_wall_open = False
                self._record("barrier_wall_closed", **info)
            return

        # --- Slot 2: DOOR IS [slot_door] ---
        if event == "slot_door_pressed":
            blk = str(info.get("block", ""))
            if blk in self.disqualified_blocks and "handling_enforcement" not in self.off:
                self._record("block_throw_rejected", block=blk, slot="slot_door")
                return
            self.slot_door_block = blk or None
            if blk == "block_open":
                if not self.door_is_open:
                    self.door_is_open = True
                    self.door_open_ever_activated = True
                    self._record("door_open_activated", **info)
            else:
                self._record("slot_door_wrong_block", **info)
            return

        if event == "slot_door_released":
            self.slot_door_block = None
            if self.door_is_open:
                self.door_is_open = False
                self._record("door_open_broken", **info)
            return

        if event == "vault_door_opened":
            if not self.vault_door_open:
                self.vault_door_open = True
                self._record("vault_door_opened", **info)
            return

        if event == "vault_door_closed":
            if self.vault_door_open:
                self.vault_door_open = False
                self._record("vault_door_closed", **info)
            return

        # --- Slot 3: FLAG IS [slot_flag] ---
        if event == "slot_flag_pressed":
            blk = str(info.get("block", ""))
            if blk in self.disqualified_blocks and "handling_enforcement" not in self.off:
                self._record("block_throw_rejected", block=blk, slot="slot_flag")
                return
            self.slot_flag_block = blk or None
            if blk == "block_win":
                if not self.flag_is_win:
                    self.flag_is_win = True
                    self.flag_win_ever_activated = True
                    self._record("flag_win_activated", **info)
            else:
                self._record("slot_flag_wrong_block", **info)
            return

        if event == "slot_flag_released":
            self.slot_flag_block = None
            if self.flag_is_win:
                self.flag_is_win = False
                self._record("flag_win_broken", **info)
            return

        # --- Baba Token delivered onto Golden Victory Flag Pad ---
        if event == "baba_placed_on_flag":
            if "baba_token" in self.disqualified_blocks and "handling_enforcement" not in self.off:
                self._record("block_throw_rejected", block="baba_token", slot="flag_pad")
                return
            if self.can_win_on_flag():
                self.flag_victory_reached = True
                self.completed = True
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Baba Token delivered onto the activated Golden Victory Flag Pad with "
                    "WALL IS STOP broken and FLAG IS WIN physically compressed."
                )
                self._record("flag_victory_reached", reason=self.end_reason, **info)
            else:
                if "unpowered_flag_delivery_attempt" not in self.prohibited_events:
                    self.prohibited_events.append("unpowered_flag_delivery_attempt")
                self._record(
                    "unpowered_flag_delivery_attempt",
                    wall_is_stop=bool(self.wall_is_stop),
                    flag_is_win=bool(self.flag_is_win),
                    reason=(
                        "Attempted to win by placing the Baba Token on the Flag Pad without first "
                        "breaking WALL IS STOP and physically seating WIN into FLAG IS [slot]."
                    ),
                    **info,
                )
            return

        # --- Patrolling SKULL IS DEFEAT Hazard Collision ---
        if event == "skull_defeat_contact":
            if "skull_defeat_enforcement" not in self.off:
                self.skull_struck = True
                self.skull_penalty = float(self.number["skull_penalty_pts"])
                self.completed = False
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Collided with the patrolling SKULL IS DEFEAT hazard monolith in the middle chamber aisle."
                )
                self._record("skull_defeat_contact", reason=self.end_reason, **info)
            return

        # --- Prohibited Physical Exploits ---
        if event == "arm_slot_nudge_attempt":
            if "handling_enforcement" not in self.off:
                self.prohibited_events.append("arm_slot_nudge_attempt")
                self._record(
                    "arm_slot_nudge_attempt",
                    reason="Robot arm/chassis pressed a floor rule-slot pedestal directly without a heavy Word Block.",
                    **info,
                )
            return

        if event in ("block_thrown", "block_shoved_on_floor"):
            blk = str(info.get("block", ""))
            if "handling_enforcement" not in self.off:
                self.prohibited_events.append(event)
                if event == "block_thrown" and blk:
                    self.disqualified_blocks.add(blk)
                reason = (
                    "Physical block was shoved ungrasped along the chamber floor."
                    if event == "block_shoved_on_floor"
                    else "Physical block was ballistically thrown instead of placed cleanly."
                )
                self._record(event, reason=reason, **info)
            return

        self._record(event, **info)

    def tick(self, dt: float) -> None:
        """Advance chamber clock by `dt` seconds and check timer expiration."""
        if self.over:
            return
        self.seconds += float(dt)

        if "chamber_time_limit" not in self.off:
            if self.seconds + 1e-9 >= self.chamber_time_limit_s:
                self.timed_out = True
                self.over = True
                self.completed = False
                self.end_reason = (
                    f"Baba Is You chamber benchmark timer ({self.chamber_time_limit_s:.0f} s) expired "
                    f"at {self.source_score:.0f}/6 milestones."
                )
                self._record("chamber_time_expired", reason=self.end_reason)
                return

        if self.seconds + 1e-9 >= self.safety_timeout_s:
            self.timed_out = True
            self.over = True
            self.completed = False
            self.end_reason = "Safety time limit reached while chamber_time_limit was disabled."
            self._record("safety_timeout", reason=self.end_reason)
