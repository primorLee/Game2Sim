"""Rules of Fall Guys: Egg Scramble head-to-head nest collection.

Pure Python 3.9+ standard library only (no simulator imports). Physical events
enter through `happen()`, simulated time advances through `tick()`, and every
scored sub-goal, rival interaction, or ending is recorded in `trace`.
"""

from __future__ import annotations

# (value_in_game, value_here, unit, origin)
NUMBERS = {
    "white_eggs_total": (
        43,
        7,
        "eggs",
        "source+own choice: 43 regular white eggs in Fall Guys Egg Scramble scaled to 7 for single-robot match fit",
    ),
    "golden_eggs_total": (
        3,
        2,
        "eggs",
        "source+own choice: 3 golden eggs in Fall Guys Egg Scramble scaled to 2 so 2 golden eggs (10 pts) strictly outweigh all 7 white eggs (7 pts)",
    ),
    "white_egg_points": (
        1.0,
        1.0,
        "pts",
        "source: Fall Guys Egg Scramble Wiki — regular white egg settled in team nest awards 1 point",
    ),
    "golden_egg_points": (
        5.0,
        5.0,
        "pts",
        "source: Fall Guys Egg Scramble Wiki — golden egg settled in team nest awards 5 points",
    ),
    "max_source_score": (
        58.0,
        17.0,
        "pts",
        "derived: 7 * 1 + 2 * 5 = 17 pts total arena pool (vs 43 * 1 + 3 * 5 = 58 pts in 3-team game)",
    ),
    "match_duration_s": (
        120.0,
        120.0,
        "s",
        "source: Fall Guys Egg Scramble Wiki — official round duration is 2 minutes (120 s), lambda = 1.00",
    ),
    "safety_timeout_s": (
        180.0,
        180.0,
        "s",
        "own choice: fallback ceiling when match_time_limit is disabled",
    ),
    "nest_settle_hold_s": (
        0.16,
        0.16,
        "s",
        "own choice: continuous stationary rest inside recessed team nest required to score an egg",
    ),
    "buzzer_press_depth_m": (
        0.028,
        0.028,
        "m",
        "own choice: vertical depression depth required on the spring-loaded Blue Nest score-lock buzzer",
    ),
    "buzzer_hold_s": (
        0.08,
        0.08,
        "s",
        "own choice: continuous depression dwell to lock the Blue Nest tally buzzer",
    ),
    "throw_speed_mps": (
        0.90,
        0.90,
        "m/s",
        "own choice: horizontal ballistic release speed threshold flagging prohibited egg throwing outside deposit perimeter",
    ),
    "floor_shove_dist_m": (
        0.65,
        0.65,
        "m",
        "own choice: maximum ungrasped horizontal slide of an egg along the pit floor before flagging shoving",
    ),
    "bump_drop_stun_s": (
        0.65,
        0.65,
        "s",
        "own choice: physical gripper-release stagger duration when colliding with Rival Red Raider while carrying",
    ),
    "white_egg_mass_kg": (
        0.35,
        0.35,
        "kg",
        "own choice: scaled regular egg mass well inside real Franka Panda 3.0 kg payload",
    ),
    "golden_egg_mass_kg": (
        0.50,
        0.50,
        "kg",
        "own choice: scaled dense golden egg mass inside real Franka Panda 3.0 kg payload",
    ),
}

# Switchable rules for Check 2 and shortcut ablations
RULES = {
    "rival_raider": (
        "An autonomous physical Rival Red Raider wheeled robot competes simultaneously for arena eggs "
        "(prioritizing 5-pt Golden Eggs over 1-pt White Eggs) and causes a bump-drop on carrier collision."
    ),
    "egg_thrown": (
        "Eggs may not be ballistically flung or thrown into the Blue Nest from outside the nest deposit "
        "perimeter; thrown eggs trigger prohibited event `egg_thrown` and are disqualified from scoring."
    ),
    "egg_shoved_on_floor": (
        "Eggs may not be pushed or bowled ungrasped across the arena floor instead of lifted and carried."
    ),
    "match_time_limit": (
        "The official 120 s (2-minute) Fall Guys Egg Scramble round timer ends the match at 0:00."
    ),
}


class Game:
    """State machine for Fall Guys Egg Scramble head-to-head nest scoring."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = set(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}
        self.white_total = int(self.number["white_eggs_total"])
        self.golden_total = int(self.number["golden_eggs_total"])
        self.total_eggs = self.white_total + self.golden_total
        self.match_duration_s = float(self.number["match_duration_s"])
        self.safety_timeout_s = float(self.number["safety_timeout_s"])

        self.seconds = 0.0
        self.blue_score = 0.0
        self.red_score = 0.0
        self.completed = False
        self.timed_out = False
        self.over = False
        self.end_reason = ""

        # Egg settlement & team tally tracking
        self.blue_eggs: dict[str, float] = {}
        self.red_eggs: dict[str, float] = {}
        self.disqualified_eggs: set[str] = set()
        self.rejected_blue_eggs: set[str] = set()
        self.buzzer_pressed = False
        self.bump_drops = 0
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def score(self) -> float:
        """Primary source score of the game: Blue Team nest points (0..17)."""
        return float(self.blue_score)

    @property
    def benchmark_score(self) -> float:
        """Normalized 0..100 score proportional to Blue Team nest points."""
        max_pts = float(self.number["max_source_score"])
        return round(max(0.0, min(100.0, 100.0 * self.blue_score / max_pts)), 2)

    @property
    def time_remaining_s(self) -> float:
        if "match_time_limit" in self.off:
            return max(0.0, self.safety_timeout_s - self.seconds)
        return max(0.0, self.match_duration_s - self.seconds)

    @property
    def clock_str(self) -> str:
        rem = max(0.0, self.time_remaining_s)
        mm = int(rem // 60)
        ss = int(rem % 60)
        return f"{mm:01d}:{ss:02d}"

    @property
    def settled_eggs(self) -> set[str]:
        return set(self.blue_eggs) | set(self.red_eggs) | set(self.rejected_blue_eggs)

    @property
    def eggs_remaining(self) -> int:
        return max(0, self.total_eggs - len(self.settled_eggs))

    def egg_points(self, kind: str) -> float:
        return float(self.number["golden_egg_points"] if kind == "gold" else self.number["white_egg_points"])

    def _record(self, event: str, **info) -> None:
        entry = {
            "t": round(self.seconds, 3),
            "event": event,
            "score": round(self.blue_score, 2),
            "blue_score": round(self.blue_score, 2),
            "red_score": round(self.red_score, 2),
        }
        for k, v in info.items():
            if v is not None:
                entry[k] = v
        self.trace.append(entry)

    def _maybe_finish_early(self) -> None:
        if self.over:
            return
        if self.buzzer_pressed and len(self.settled_eggs) >= self.total_eggs:
            self.over = True
            self.timed_out = False
            self.completed = self.blue_score > self.red_score
            if self.completed:
                self.end_reason = (
                    f"All {self.total_eggs} eggs nested and Blue Nest buzzer locked: "
                    f"Blue {self.blue_score:.0f} pts > Red {self.red_score:.0f} pts (Qualified)."
                )
                self._record(
                    "round_qualified",
                    blue_eggs=len(self.blue_eggs),
                    red_eggs=len(self.red_eggs),
                    reason=self.end_reason,
                )
            else:
                self.end_reason = (
                    f"All {self.total_eggs} eggs nested and Blue Nest buzzer locked: "
                    f"Blue {self.blue_score:.0f} pts <= Red {self.red_score:.0f} pts (Eliminated)."
                )
                self._record(
                    "eliminated_outscored",
                    blue_eggs=len(self.blue_eggs),
                    red_eggs=len(self.red_eggs),
                    reason=self.end_reason,
                )

    def happen(self, event: str, **info) -> None:
        """Process one physical or action event emitted by detectors or robot skills."""
        if self.over:
            return

        if event in ("drive_arrived", "rival_avoided", "egg_picked_up", "egg_dropped"):
            self._record(event, **info)
            return

        if event == "rival_bump_drop":
            if "rival_raider" not in self.off:
                self.bump_drops += 1
                self._record(
                    "rival_bump_drop",
                    reason="Robot collided with Rival Red Raider while carrying an egg, causing a fumble drop.",
                    **info,
                )
            return

        if event == "egg_thrown":
            egg = str(info.get("egg", ""))
            if "egg_thrown" not in self.off:
                self.prohibited_events.append("egg_thrown")
                if egg:
                    self.disqualified_eggs.add(egg)
                self._record(
                    "egg_thrown",
                    reason="Egg was ballistically flung from outside the Blue Nest deposit perimeter.",
                    **info,
                )
            return

        if event == "egg_shoved_on_floor":
            if "egg_shoved_on_floor" not in self.off:
                self.prohibited_events.append("egg_shoved_on_floor")
                self._record(
                    "egg_shoved_on_floor",
                    reason="Egg was shoved ungrasped across the arena floor instead of lifted and carried.",
                    **info,
                )
            return

        if event == "egg_scored_blue":
            egg = str(info["egg"])
            kind = str(info.get("kind", "gold" if egg.startswith("gold") else "white"))
            pts = float(info.get("points", self.egg_points(kind)))
            if egg in self.settled_eggs:
                return
            if egg in self.disqualified_eggs and "egg_thrown" not in self.off:
                self.rejected_blue_eggs.add(egg)
                self._record(
                    "egg_throw_rejected",
                    egg=egg,
                    kind=kind,
                    reason="Ballistically thrown egg landed in Blue Nest and was disqualified (0 pts).",
                )
                self._maybe_finish_early()
                return
            self.blue_eggs[egg] = pts
            self.blue_score += pts
            self._record("egg_scored_blue", egg=egg, kind=kind, points=pts)
            self._maybe_finish_early()
            return

        if event == "egg_scored_red":
            egg = str(info["egg"])
            kind = str(info.get("kind", "gold" if egg.startswith("gold") else "white"))
            pts = float(info.get("points", self.egg_points(kind)))
            if "rival_raider" in self.off or egg in self.settled_eggs:
                return
            self.red_eggs[egg] = pts
            self.red_score += pts
            self._record("egg_scored_red", egg=egg, kind=kind, points=pts)
            self._maybe_finish_early()
            return

        if event == "nest_buzzer_pressed":
            self.buzzer_pressed = True
            self._record("nest_buzzer_pressed", **info)
            self._maybe_finish_early()
            return

        self._record(event, **info)

    def tick(self, dt: float) -> None:
        """Advance match clock by `dt` seconds and check 120 s round expiration."""
        if self.over:
            return
        self.seconds += float(dt)

        if "match_time_limit" not in self.off:
            if self.seconds + 1e-9 >= self.match_duration_s:
                self.timed_out = True
                self.over = True
                self.completed = self.blue_score > self.red_score
                verdict = "Qualified" if self.completed else "Eliminated"
                self.end_reason = (
                    f"120 s Egg Scramble match clock expired: Blue {self.blue_score:.0f} pts vs "
                    f"Red {self.red_score:.0f} pts ({verdict})."
                )
                self._record(
                    "match_time_expired",
                    blue_eggs=len(self.blue_eggs),
                    red_eggs=len(self.red_eggs),
                    qualified=self.completed,
                    reason=self.end_reason,
                )
                return

        if self.seconds + 1e-9 >= self.safety_timeout_s:
            self.timed_out = True
            self.over = True
            self.completed = self.blue_score > self.red_score
            self.end_reason = "Safety time ceiling reached while match_time_limit was disabled."
            self._record(
                "safety_timeout",
                blue_eggs=len(self.blue_eggs),
                red_eggs=len(self.red_eggs),
                reason=self.end_reason,
            )
