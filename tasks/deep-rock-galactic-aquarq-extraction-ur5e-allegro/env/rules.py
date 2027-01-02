"""Pure-Python rules and scoring for Deep Rock Galactic Point Extraction (Aquarq extraction).

Zero simulator imports so pure-Python CI tests run on Python 3.9+ with `-S`.
Every number records (game_value, sim_value, unit, origin, note).
"""

from __future__ import annotations

import math

NUMBERS = {
    "aquarqs_required": (
        7,
        5,
        "crystals",
        "own choice",
        "Scaled from Length-2 Point Extraction quota (7) to 5 for robot-time fit while ensuring >= 5 scored deposit sub-goals",
    ),
    "aquarq_xp": (
        25.0,
        25.0,
        "XP",
        "source",
        "Deep Rock Galactic Wiki (Aquarq): 25 XP awarded per deposited Aquarq",
    ),
    "unloaded_speed_mps": (
        4.3,
        0.80,
        "m/s",
        "own choice",
        "Scaled wheeled extraction robot cruise speed in cavern workspace",
    ),
    "carry_speed_penalty_frac": (
        0.25,
        0.25,
        "fraction",
        "source",
        "Deep Rock Galactic Wiki (Aquarq): carrying an Aquarq disables sprint and applies a 25% speed penalty",
    ),
    "loaded_speed_mps": (
        3.225,
        0.60,
        "m/s",
        "source",
        "Exact 25% reduction of unloaded_speed_mps while carrying an Aquarq (0.80 * 0.75 = 0.60 m/s)",
    ),
    "glyphid_speed_mps": (
        3.4,
        0.70,
        "m/s",
        "own choice",
        "Armored Glyphid Praetorian ring patrol speed (faster than loaded robot 0.60 m/s, slower than unloaded 0.80 m/s)",
    ),
    "glyphid_cone_range_m": (
        6.0,
        2.25,
        "m",
        "own choice",
        "Forward Praetorian perception and acid-spit threat cone range (occluded by basalt pillars and Minehead core)",
    ),
    "glyphid_cone_half_angle_deg": (
        45.0,
        45.0,
        "deg",
        "own choice",
        "Half-angle of Praetorian forward perception cone",
    ),
    "glyphid_prox_radius_m": (
        2.2,
        1.15,
        "m",
        "own choice",
        "360-degree close-range Praetorian melee/aggro detection radius (occluded by solid cover)",
    ),
    "glyphid_spot_hold_s": (
        0.0,
        0.06,
        "s",
        "own choice",
        "Dwell inside unoccluded Praetorian threat zone before glyphid_spotted fires",
    ),
    "extract_lift_z_m": (
        0.0,
        0.20,
        "m",
        "own choice",
        "Crystal base height required to clear its basalt mineral pocket collar",
    ),
    "deposit_hold_s": (
        0.0,
        0.15,
        "s",
        "own choice",
        "Stationary dwell inside Minehead grinder hopper required to confirm physical deposit",
    ),
    "launch_button_depth_m": (
        0.0,
        0.022,
        "m",
        "own choice",
        "Downward physical depression required on spring-loaded Minehead Launch Button",
    ),
    "launch_button_hold_s": (
        0.0,
        0.10,
        "s",
        "own choice",
        "Hold duration past launch button depth threshold",
    ),
    "throw_speed_mps": (
        0.0,
        1.05,
        "m/s",
        "own choice",
        "Horizontal release speed above which an Aquarq release is flagged as a prohibited ballistic throw",
    ),
    "floor_shove_dist_m": (
        0.0,
        0.55,
        "m",
        "own choice",
        "Ungrasped floor push distance above which floor-shoving is flagged as prohibited",
    ),
    "mission_timeout_s": (
        0.0,
        300.0,
        "s",
        "own choice",
        "Mission time ceiling (calibrated from dev seeds 0..7 well above slowest 5-Aquarq win trial so idle trials time out cleanly)",
    ),
}

RULES = {
    "glyphid_patrol": (
        "Tested rule: patrolling Glyphid Praetorian sweeps the central Minehead ring; "
        "entering its unoccluded forward perception cone or proximity radius triggers glyphid_spotted and fails the mission"
    ),
    "aquarq_thrown": (
        "Prohibited shortcut guard: ballistically hurling an Aquarq from afar flags aquarq_thrown "
        "and prevents thrown crystals from counting as valid Minehead deposits"
    ),
    "aquarq_shoved_on_floor": (
        "Prohibited shortcut guard: bulldozing an ungrasped Aquarq across the cavern floor flags "
        "aquarq_shoved_on_floor and prevents shoved crystals from counting as valid deposits"
    ),
    "launch_button_required": (
        "Point Extraction finale rule: after all required Aquarqs are deposited, the robot must physically "
        "press the red Minehead Launch Button to launch the rig and complete extraction"
    ),
    "mission_timeout": (
        "Mission clock ceiling ending inactive or stalled trials with timed_out=True at mission_timeout_s"
    ),
}


class Game:
    """Simulator-independent state machine for Deep Rock Galactic Point Extraction."""

    def __init__(self, off: tuple[str, ...] | list[str] = ()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"unknown rules in off: {sorted(unknown)}")
        self.off = frozenset(off)
        self.number = {k: v[1] for k, v in NUMBERS.items()}

        self.aquarqs_required = int(self.number["aquarqs_required"])
        self.aquarq_xp = float(self.number["aquarq_xp"])
        self.mission_timeout_s = float(self.number["mission_timeout_s"])

        self.seconds = 0.0
        self.over = False
        self.completed = False
        self.timed_out = False
        self.end_reason = ""

        self.extracted_aquarqs: set[str] = set()
        self.deposited_aquarqs: set[str] = set()
        self.thrown_aquarqs: set[str] = set()
        self.shoved_aquarqs: set[str] = set()
        self.minehead_launched = False
        self.spotted = False
        self.prohibited_hits: list[str] = []
        self.trace: list[dict] = []

    def rule_on(self, name: str) -> bool:
        return name not in self.off

    @property
    def score(self) -> float:
        """Official game score: Aquarq XP (25 XP per deposited Aquarq, 0..125 XP)."""
        return round(self.aquarq_xp * len(self.deposited_aquarqs), 6)

    @property
    def benchmark_score(self) -> float:
        """Normalized 0..100 score: 18 pts per deposited Aquarq (90 max) + 10 pts for Minehead launch."""
        dep_pts = 90.0 * (len(self.deposited_aquarqs) / max(1, self.aquarqs_required))
        launch_pts = 10.0 if self.minehead_launched else 0.0
        return round(min(100.0, dep_pts + launch_pts), 2)

    @property
    def launch_armed(self) -> bool:
        return len(self.deposited_aquarqs) >= self.aquarqs_required

    @property
    def time_remaining_s(self) -> float:
        return max(0.0, self.mission_timeout_s - self.seconds)

    @property
    def glyphid_cone_half_angle_rad(self) -> float:
        return math.radians(float(self.number["glyphid_cone_half_angle_deg"]))

    def _log(self, event: str, **info) -> None:
        entry = {
            "t": round(self.seconds, 3),
            "event": event,
            "score": self.score,
            "benchmark_score": self.benchmark_score,
        }
        entry.update(info)
        self.trace.append(entry)

    def happen(self, event: str, **info) -> None:
        if self.over:
            return

        if event in ("drive_arrived", "aquarq_picked_up", "aquarq_dropped"):
            self._log(event, **info)
            return

        if event == "aquarq_extracted":
            aq = str(info["aquarq"])
            if aq not in self.extracted_aquarqs:
                self.extracted_aquarqs.add(aq)
                self._log("aquarq_extracted", aquarq=aq, extracted_count=len(self.extracted_aquarqs))
            return

        if event == "aquarq_thrown":
            aq = str(info["aquarq"])
            if self.rule_on("aquarq_thrown"):
                self.thrown_aquarqs.add(aq)
                self.prohibited_hits.append("aquarq_thrown")
                self._log(
                    "aquarq_thrown",
                    aquarq=aq,
                    speed_mps=round(float(info.get("speed_mps", 0.0)), 3),
                    reason="ballistic throw prohibited; Aquarq rejected by Minehead grinder",
                )
            else:
                self._log(
                    "aquarq_thrown_rule_off",
                    aquarq=aq,
                    speed_mps=round(float(info.get("speed_mps", 0.0)), 3),
                )
            return

        if event == "aquarq_shoved_on_floor":
            aq = str(info["aquarq"])
            if self.rule_on("aquarq_shoved_on_floor"):
                self.shoved_aquarqs.add(aq)
                self.prohibited_hits.append("aquarq_shoved_on_floor")
                self._log(
                    "aquarq_shoved_on_floor",
                    aquarq=aq,
                    distance_m=round(float(info.get("distance_m", 0.0)), 3),
                    reason="floor shoving prohibited; Aquarq must be carried cleanly",
                )
            else:
                self._log(
                    "aquarq_shoved_rule_off",
                    aquarq=aq,
                    distance_m=round(float(info.get("distance_m", 0.0)), 3),
                )
            return

        if event == "aquarq_deposited":
            aq = str(info["aquarq"])
            chute = str(info.get("chute", "hopper"))
            if aq in self.deposited_aquarqs:
                return
            if self.rule_on("aquarq_thrown") and aq in self.thrown_aquarqs:
                self._log(
                    "deposit_rejected_thrown",
                    aquarq=aq,
                    chute=chute,
                    reason="thrown Aquarq damaged on rim impact and rejected by Minehead grinder",
                )
                return
            if self.rule_on("aquarq_shoved_on_floor") and aq in self.shoved_aquarqs:
                self._log(
                    "deposit_rejected_shoved",
                    aquarq=aq,
                    chute=chute,
                    reason="floor-shoved Aquarq rejected by Minehead grinder",
                )
                return
            self.deposited_aquarqs.add(aq)
            self._log(
                "aquarq_deposited",
                aquarq=aq,
                chute=chute,
                deposited_count=len(self.deposited_aquarqs),
            )
            if self.launch_armed:
                if not self.rule_on("launch_button_required"):
                    self.minehead_launched = True
                    self.completed = True
                    self.over = True
                    self.end_reason = "minehead_launched"
                    self._log("minehead_launched", reason="all Aquarqs deposited (launch_button_required off)")
                else:
                    self._log("launch_button_armed", deposited_count=len(self.deposited_aquarqs))
            return

        if event == "launch_button_pressed":
            depth = round(float(info.get("depth_m", 0.0)), 4)
            if not self.launch_armed:
                self._log(
                    "launch_button_locked",
                    depth_m=depth,
                    deposited_count=len(self.deposited_aquarqs),
                    required=self.aquarqs_required,
                )
                return
            self.minehead_launched = True
            self.completed = True
            self.timed_out = False
            self.over = True
            self.end_reason = "minehead_launched"
            self._log(
                "launch_button_pressed",
                depth_m=depth,
                deposited_count=len(self.deposited_aquarqs),
            )
            self._log(
                "minehead_launched",
                reason="all 5 Aquarqs deposited and Minehead launch button physically depressed",
            )
            return

        if event == "glyphid_spotted":
            if not self.rule_on("glyphid_patrol"):
                return
            self.spotted = True
            self.completed = False
            self.timed_out = False
            self.over = True
            self.end_reason = "glyphid_spotted"
            self._log(
                "glyphid_spotted",
                mode=str(info.get("mode", "vision_cone")),
                distance_m=round(float(info.get("distance_m", 0.0)), 3),
                reason="robot entered patrolling Glyphid Praetorian threat zone",
            )
            return

        raise ValueError(f"unknown event: {event!r}")

    def tick(self, dt: float) -> None:
        if self.over:
            return
        self.seconds += float(dt)
        if self.rule_on("mission_timeout") and self.seconds >= self.mission_timeout_s - 1e-9:
            self.seconds = self.mission_timeout_s
            self.completed = False
            self.timed_out = True
            self.over = True
            self.end_reason = "mission_timeout"
            self._log(
                "mission_timeout",
                deposited_count=len(self.deposited_aquarqs),
                reason=f"mission time ceiling ({self.mission_timeout_s:.0f} s) reached before Minehead launch",
            )
