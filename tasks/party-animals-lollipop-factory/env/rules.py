"""Rules of Party Animals: Lollipop Factory candy hauling and trapdoor scoring.

Pure Python 3.9+ standard library only (no simulator imports). Physical events
enter via `happen()`, simulated time advances via `tick()`, and every scored
sub-goal, rival interaction, or ending is recorded in `trace`.
"""

from __future__ import annotations

# (value_in_game, value_here, unit, origin)
NUMBERS = {
    "wrapped_candies_total": (
        4,
        4,
        "candies",
        "own choice: four wrapped candies on the central factory supply rack",
    ),
    "giant_lollipops_total": (
        1,
        1,
        "lollipop",
        "source: Party Animals Lollipop Factory — one giant centerpiece candy spawns in the center",
    ),
    "wrapped_candy_points": (
        3.0,
        1.0,
        "pts",
        "source+own choice: small candies award 3 pts in Party Animals Lollipop Factory; scaled to 1 pt here",
    ),
    "giant_lollipop_points": (
        20.0,
        3.0,
        "pts",
        "source+own choice: giant centerpiece candy awards 20 pts vs 3 pts in Lollipop Factory; scaled to 3 pts (3x a wrapped candy) for a 7-pt single-robot round",
    ),
    "target_score_pts": (
        60.0,
        7.0,
        "pts",
        "source+own choice: 60-pt team target (three 20-pt circles) in Lollipop Factory scaled to 7 pts (1x3 + 4x1 = 7 pts) for one robot",
    ),
    "match_time_limit_s": (
        180.0,
        160.0,
        "s",
        "source+measured: 3-minute (180 s) Lollipop Factory match timer scaled by lambda=0.889 to 160 s (~19 s margin above slowest 141.15 s win on dev seeds 0-7)",
    ),
    "safety_timeout_s": (
        240.0,
        220.0,
        "s",
        "own choice: fallback ceiling when match_time_limit is disabled",
    ),
    "lever_open_angle_rad": (
        0.7854,
        0.7854,
        "rad",
        "own choice: 45 deg physical swing of the team trapdoor lever required to open the floor hatch",
    ),
    "lever_hold_s": (
        0.12,
        0.12,
        "s",
        "own choice: continuous hold past 45 deg to latch the double trapdoor open",
    ),
    "chute_settle_hold_s": (
        0.15,
        0.15,
        "s",
        "own choice: continuous stationary rest inside the recessed chute (or on lid) to score or flag dump",
    ),
    "rival_detect_radius_m": (
        3.15,
        3.15,
        "m",
        "own choice: unobstructed line-of-sight detection reach of the patrolling Rival Brawler inside the central corridor",
    ),
    "rival_tackle_radius_m": (
        0.86,
        0.86,
        "m",
        "own choice: physical body-contact tackle radius of the Rival Brawler causing knockout",
    ),
    "rival_tackle_hold_s": (
        0.05,
        0.05,
        "s",
        "own choice: continuous tackle overlap duration before knockout triggers",
    ),
    "floor_shove_dist_m": (
        0.65,
        0.65,
        "m",
        "own choice: maximum ungrasped horizontal slide of candy along the factory floor before flagging shoving",
    ),
    "throw_speed_mps": (
        1.20,
        1.20,
        "m/s",
        "own choice: horizontal ballistic release speed threshold flagging prohibited candy throwing",
    ),
    "wrapped_candy_mass_kg": (
        0.38,
        0.38,
        "kg",
        "own choice: scaled wrapped candy mass well inside real Franka Panda 3.0 kg payload",
    ),
    "giant_lollipop_mass_kg": (
        0.72,
        0.72,
        "kg",
        "own choice: scaled giant lollipop mass inside real Franka Panda 3.0 kg payload",
    ),
}

# Switchable rules for Check 2 and shortcut ablations
RULES = {
    "rival_tackle_enforcement": (
        "The patrolling Rival Brawler guards the central factory corridor, charging and knocking out "
        "any hauler spotted unobstructed inside its central patrol turf."
    ),
    "trapdoor_lever_enforcement": (
        "The team's physical hinged trapdoor lever must be swung past 45 deg to open the recessed "
        "floor trapdoor chute before candies can drop in and score; dumping on the closed lid scores 0 "
        "and logs prohibited event `closed_trapdoor_dump`."
    ),
    "handling_enforcement": (
        "Candies may not be ballistically thrown or shoved ungrasped along the factory floor."
    ),
    "match_time_limit": (
        "The factory round timer ends the trial at 0:00 if the target score has not been reached."
    ),
}


class Game:
    """State machine for Party Animals: Lollipop Factory candy hauling and trapdoor scoring."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = set(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}
        self.wrapped_total = int(self.number["wrapped_candies_total"])
        self.lollipop_total = int(self.number["giant_lollipops_total"])
        self.candies_total = self.wrapped_total + self.lollipop_total
        self.target_score = float(self.number["target_score_pts"])
        self.match_time_limit_s = float(self.number["match_time_limit_s"])
        self.safety_timeout_s = float(self.number["safety_timeout_s"])

        self.seconds = 0.0
        self.score = 0.0
        self.completed = False
        self.timed_out = False
        self.over = False
        self.end_reason = ""

        # Trapdoor, candy delivery, and rival state
        self.trapdoor_open = False
        self.rival_alerted = False
        self.delivered_candies: dict[str, float] = {}
        self.disqualified_candies: set[str] = set()
        self.closed_dump_violations: set[str] = set()
        self.prohibited_events: list[str] = []
        self.trace: list[dict] = []

    @property
    def benchmark_score(self) -> float:
        """Normalized 0..100 score proportional to factory points delivered (0..7 pts)."""
        return round(max(0.0, min(100.0, 100.0 * self.score / max(self.target_score, 1e-6))), 2)

    @property
    def time_remaining_s(self) -> float:
        if "match_time_limit" in self.off:
            return max(0.0, self.safety_timeout_s - self.seconds)
        return max(0.0, self.match_time_limit_s - self.seconds)

    @property
    def clock_str(self) -> str:
        rem = max(0.0, self.time_remaining_s)
        mm = int(rem // 60)
        ss = int(rem % 60)
        return f"{mm:01d}:{ss:02d}"

    def candy_points(self, kind: str) -> float:
        return float(
            self.number["giant_lollipop_points"]
            if kind == "lollipop"
            else self.number["wrapped_candy_points"]
        )

    def _record(self, event: str, **info) -> None:
        entry = {"t": round(self.seconds, 3), "event": event, "score": round(self.score, 2)}
        for k, v in info.items():
            if v is not None:
                entry[k] = v
        self.trace.append(entry)

    def happen(self, event: str, **info) -> None:
        """Process one physical or action event emitted by detectors or robot skills."""
        if self.over:
            return

        if event in ("drive_arrived", "candy_picked_up", "candy_dropped", "bypass_taken"):
            self._record(event, **info)
            return

        if event == "rival_alerted":
            if "rival_tackle_enforcement" not in self.off and not self.rival_alerted:
                self.rival_alerted = True
                self._record(
                    "rival_alerted",
                    reason="Patrolling Rival Brawler spotted hauler inside the central corridor.",
                    **info,
                )
            return

        if event == "rival_knockout":
            if "rival_tackle_enforcement" not in self.off:
                self.completed = False
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    "Knocked out by the patrolling Rival Brawler in the central factory corridor."
                )
                self._record("rival_knockout", reason=self.end_reason, **info)
            return

        if event == "trapdoor_lever_pulled":
            if not self.trapdoor_open:
                self.trapdoor_open = True
                self._record("trapdoor_lever_pulled", **info)
                self._record(
                    "trapdoor_opened",
                    reason="Team trapdoor lever swung past 45 deg; double floor hatch opened.",
                )
            return

        if event == "closed_trapdoor_dump":
            candy = str(info.get("candy", ""))
            if "trapdoor_lever_enforcement" not in self.off:
                if candy and candy in self.closed_dump_violations:
                    return
                if candy:
                    self.closed_dump_violations.add(candy)
                self.prohibited_events.append("closed_trapdoor_dump")
                self._record(
                    "closed_trapdoor_dump",
                    candy=candy or None,
                    reason="Candy dumped onto the closed trapdoor lid without pulling the trapdoor lever.",
                )
            return

        if event in ("candy_thrown", "candy_shoved_on_floor"):
            candy = str(info.get("candy", ""))
            if "handling_enforcement" not in self.off:
                self.prohibited_events.append(event)
                if event == "candy_thrown" and candy:
                    self.disqualified_candies.add(candy)
                reason = (
                    "Candy was shoved ungrasped along the factory floor."
                    if event == "candy_shoved_on_floor"
                    else "Candy was released ballistically instead of carried and dropped cleanly."
                )
                self._record(event, reason=reason, **info)
            return

        if event == "candy_delivered":
            candy = str(info["candy"])
            kind = str(info.get("kind", "lollipop" if candy.startswith("lollipop") else "wrapped"))
            pts = float(info.get("points", self.candy_points(kind)))
            via_open_chute = bool(info.get("via_open_chute", self.trapdoor_open))
            if candy in self.delivered_candies:
                return
            if candy in self.disqualified_candies and "handling_enforcement" not in self.off:
                self._record(
                    "candy_throw_rejected",
                    candy=candy,
                    kind=kind,
                    reason="Ballistically thrown candy was disqualified (0 pts).",
                )
                return
            if not via_open_chute and "trapdoor_lever_enforcement" not in self.off:
                return
            self.delivered_candies[candy] = pts
            self.score += pts
            self._record(
                "candy_delivered",
                candy=candy,
                kind=kind,
                points=pts,
                via_open_chute=via_open_chute,
            )
            if self.score + 1e-9 >= self.target_score and not self.over:
                self.completed = True
                self.timed_out = False
                self.over = True
                self.end_reason = (
                    f"Delivered Giant Lollipop + {self.wrapped_total} wrapped candies "
                    f"({self.score:.0f}/{self.target_score:.0f} pts) to Blue Team trapdoor chute."
                )
                self._record(
                    "target_score_reached",
                    candies_delivered=len(self.delivered_candies),
                    reason=self.end_reason,
                )
            return

        self._record(event, **info)

    def tick(self, dt: float) -> None:
        """Advance factory match clock by `dt` seconds and check timer expiration."""
        if self.over:
            return
        self.seconds += float(dt)

        if "match_time_limit" not in self.off:
            if self.seconds + 1e-9 >= self.match_time_limit_s:
                self.timed_out = True
                self.over = True
                self.completed = False
                self.end_reason = (
                    f"Lollipop Factory round clock ({self.match_time_limit_s:.0f} s) expired "
                    f"at {self.score:.0f}/{self.target_score:.0f} pts."
                )
                self._record(
                    "match_time_expired",
                    candies_delivered=len(self.delivered_candies),
                    reason=self.end_reason,
                )
                return

        if self.seconds + 1e-9 >= self.safety_timeout_s:
            self.timed_out = True
            self.over = True
            self.completed = False
            self.end_reason = "Safety time limit reached while match_time_limit was disabled."
            self._record(
                "safety_timeout",
                candies_delivered=len(self.delivered_candies),
                reason=self.end_reason,
            )
