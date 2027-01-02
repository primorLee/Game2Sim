"""The rules of Left 4 Dead 2 Scavenge mode (generator fueling).

Pure Python standard library only — no simulator imports. Every rule number,
unit, and source matches RULES.md.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "time_scale": (
        1.0,
        1.75,
        "x",
        "measured: uniform scaling factor lambda = T_r / T_g fitted to mobile Franka Panda",
    ),
    "initial_clock_s": (
        90.0,
        157.5,
        "s",
        "source: Left 4 Dead Wiki (Scavenge) & Valve L4D2 Cvars scavenge_round_initial_time=90; scaled 1.75x",
    ),
    "bonus_per_can_s": (
        20.0,
        35.0,
        "s",
        "source: Left 4 Dead Wiki (Scavenge), +20 s per poured can capped at initial clock; scaled 1.75x",
    ),
    "pour_duration_s": (
        2.0,
        3.5,
        "s",
        "source: Left 4 Dead Wiki (Gas can) & Valve L4D2 Cvars gascan_use_duration=2; scaled 1.75x",
    ),
    "can_quota": (
        16,
        5,
        "cans",
        "source: Left 4 Dead Wiki (Scavenge, 4-player Dead Center Atrium = 16); reduced to 5 for 1 robot",
    ),
    "max_health": (
        100,
        100,
        "HP",
        "source: Left 4 Dead Wiki (Health), starting Survivor health",
    ),
    "strike_damage": (
        25,
        25,
        "HP",
        "own choice: 4 melee strikes incapacitate (100 -> 0 HP) from the single patrolling Infected",
    ),
    "sight_reach_m": (
        None,
        3.6,
        "m",
        "own choice: central atrium line-of-sight range blocked by concrete piers and generator",
    ),
    "sight_half_angle_deg": (
        None,
        55.0,
        "deg",
        "own choice: 110 deg total forward vision cone of the patrolling Infected",
    ),
    "hearing_radius_m": (
        None,
        2.2,
        "m",
        "own choice: movement-noise detection radius when robot base speed exceeds noise_speed_mps",
    ),
    "noise_speed_mps": (
        None,
        0.35,
        "m/s",
        "own choice: robot base speeds at or below this threshold are silent behind cover",
    ),
    "alert_warning_s": (
        None,
        0.85,
        "s",
        "own choice: warning pause between infected_alert and chase onset",
    ),
    "strike_stun_s": (
        None,
        1.2,
        "s",
        "own choice: robot base pause and gripper release duration after an Infected strike",
    ),
    "strike_cooldown_s": (
        None,
        1.8,
        "s",
        "own choice: minimum interval between consecutive Infected melee strikes",
    ),
    "chase_forget_s": (
        None,
        3.5,
        "s",
        "own choice: continuous unseen and unheard time before a chasing Infected returns to patrol",
    ),
    "pour_tilt_min_deg": (
        None,
        55.0,
        "deg",
        "own choice: minimum jerrycan tilt from vertical to pour fuel into the generator funnel",
    ),
    "lever_trigger_rad": (
        None,
        0.65,
        "rad",
        "own choice: starter lever hinge rotation angle required to trigger ignition",
    ),
    "throw_speed_mps": (
        None,
        1.25,
        "m/s",
        "own choice: horizontal launch speed threshold flagging a thrown jerrycan",
    ),
    "safety_limit_s": (
        None,
        360.0,
        "s",
        "own choice: simulator safety cap when scavenge_clock is disabled",
    ),
}

# Rules that can be switched off for check 2 and shortcut proof tests.
RULES = {
    "infected_awareness": "the patrolling Infected alerts on sight or hearing, chases, and strikes the robot",
    "scavenge_clock": "the Scavenge countdown timer ticks down and ends the round at 0 s",
    "pour_and_lock_enforcement": (
        "cans must be continuously poured through the funnel and the starter lever stays interlocked until all quota cans are poured"
    ),
}


class Game:
    """Deterministic state machine for Left 4 Dead 2 Scavenge generator fueling."""

    def __init__(self, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds = 0.0
        self.clock_s = float(self.number["initial_clock_s"])
        self.health = int(self.number["max_health"])
        self.strikes = 0
        self.poured_cans = set()
        self.generator_started = False
        self.infected_state = "patrol"  # patrol | alert | chase
        self.alert_elapsed = 0.0
        self.score = 0.0
        self.over = False
        self.completed = False
        self.timed_out = False
        self.loss_reason = ""
        self.events = []

    @property
    def cans_poured(self):
        return len(self.poured_cans)

    @property
    def quota(self):
        return int(self.number["can_quota"])

    @property
    def benchmark_score(self):
        """0-100 progress and survival score: 16 per poured can + 20 for ignition - 2 per strike."""
        raw = 16.0 * self.cans_poured + (20.0 if self.generator_started else 0.0) - 2.0 * self.strikes
        return round(max(0.0, min(100.0, raw)), 3)

    def tell(self, event, **facts):
        """Record every event in the trace together with current game score."""
        entry = {"t": round(self.seconds, 3), "event": event}
        entry.update(facts)
        entry["score"] = self.score
        self.events.append(entry)

    def happen(self, event, **facts):
        """Process one physical event reported by the detectors."""
        if self.over:
            return

        if event == "drive_arrived":
            self.tell("drive_arrived", kind="drive", **facts)
            return

        if event == "can_picked_up":
            self.tell("can_picked_up", kind="grasp", **facts)
            return

        if event == "can_dropped":
            self.tell("can_dropped", **facts)
            return

        if event == "pour_started":
            self.tell("pour_started", kind="pour", **facts)
            return

        if event == "pour_interrupted":
            self.tell("pour_interrupted", **facts)
            return

        if event == "can_poured":
            can = facts.get("can", "")
            if can and can in self.poured_cans:
                return
            if can:
                self.poured_cans.add(can)
            self.score += 1.0
            self.clock_s = min(
                float(self.number["initial_clock_s"]),
                self.clock_s + float(self.number["bonus_per_can_s"]),
            )
            self.tell(
                "can_poured",
                kind="pour",
                can=can,
                cans_poured=self.cans_poured,
                clock_s=round(self.clock_s, 2),
            )
            return

        if event == "can_apron_delivered":
            # Only counts when pour_and_lock_enforcement is explicitly switched off (shortcut proof).
            if "pour_and_lock_enforcement" not in self.off:
                return
            can = facts.get("can", "")
            if can and can not in self.poured_cans:
                self.poured_cans.add(can)
                self.score += 1.0
                self.clock_s = min(
                    float(self.number["initial_clock_s"]),
                    self.clock_s + float(self.number["bonus_per_can_s"]),
                )
                self.tell("can_apron_delivered", can=can, cans_poured=self.cans_poured)
            return

        if event == "can_thrown":
            self.tell("can_thrown", **facts)
            return

        if event == "patrol_barricaded":
            self.tell("patrol_barricaded", **facts)
            return

        if event == "lever_pulled":
            enforced = "pour_and_lock_enforcement" not in self.off
            if self.cans_poured >= self.quota or not enforced:
                self.tell("lever_pulled", kind="pull", **facts)
                if not self.generator_started:
                    self.generator_started = True
                    self.score += 1.0
                self.completed = True
                self.over = True
                self.tell("generator_started", kind="pull", cans_poured=self.cans_poured)
            else:
                self.tell("lever_pulled", kind="pull", **facts)
                self.tell(
                    "premature_ignition",
                    cans_poured=self.cans_poured,
                    quota=self.quota,
                )
            return

        if event == "infected_alert":
            if "infected_awareness" in self.off:
                return
            if self.infected_state == "patrol":
                self.infected_state = "alert"
                self.alert_elapsed = 0.0
                self.tell("infected_alert", **facts)
            return

        if event == "infected_chase_started":
            if "infected_awareness" in self.off:
                return
            if self.infected_state != "chase":
                self.infected_state = "chase"
                self.tell("infected_chase_started", **facts)
            return

        if event == "infected_patrol_resumed":
            if "infected_awareness" in self.off:
                return
            if self.infected_state != "patrol":
                self.infected_state = "patrol"
                self.alert_elapsed = 0.0
                self.tell("infected_patrol_resumed", **facts)
            return

        if event == "infected_strike":
            if "infected_awareness" in self.off:
                return
            dmg = int(self.number["strike_damage"])
            self.health = max(0, self.health - dmg)
            self.strikes += 1
            self.tell("infected_strike", health=self.health, strikes=self.strikes, **facts)
            if self.health <= 0:
                self.over = True
                self.completed = False
                self.loss_reason = "incapacitated by patrolling Infected"
                self.tell("incapacitated", reason=self.loss_reason)
            return

        self.tell(event, **facts)

    def tick(self, dt):
        """Advance simulation clocks and alert-warning timer."""
        if self.over:
            return
        self.seconds += dt
        if self.infected_state == "alert" and "infected_awareness" not in self.off:
            self.alert_elapsed += dt
            if self.alert_elapsed + 1e-9 >= float(self.number["alert_warning_s"]):
                self.happen("infected_chase_started")
        if "scavenge_clock" not in self.off:
            self.clock_s = max(0.0, self.clock_s - dt)
            if self.clock_s <= 1e-9:
                self.over = True
                self.completed = False
                self.timed_out = True
                self.loss_reason = "scavenge clock expired"
                self.tell("scavenge_clock_expired", reason=self.loss_reason)
        elif self.seconds + 1e-9 >= float(self.number["safety_limit_s"]):
            self.over = True
            self.completed = False
            self.timed_out = True
            self.loss_reason = "safety timeout reached"
            self.tell("safety_timeout", reason=self.loss_reason)
