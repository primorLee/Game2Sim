"""Rules of Zelda: Tears of the Kingdom — Ancient Shrine Counterweight Bridge & Orb Puzzle.

Pure Python (no simulator or third-party imports). Events arrive via Game.happen(),
simulation time advances via Game.tick(), and every state transition is logged with
the updated score so trials can be audited and replayed. See RULES.md for sources.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "counterweights_required": (
        2,
        2,
        "blocks",
        "own choice: inspired by Rotsumamu Shrine seesaw counterbalance weight placement",
    ),
    "orbs_required": (
        3,
        3,
        "orbs",
        "own choice: three-socket shrine circuit inspired by Shrine of Light orb sockets",
    ),
    "bridge_level_tol_deg": (
        3.0,
        2.5,
        "deg",
        "measured: maximum bridge pitch for the bronze locking bolt to clear the catch flange",
    ),
    "bridge_tip_limit_deg": (
        18.0,
        18.0,
        "deg",
        "own choice: pitch angle at which an unanchored seesaw bridge tips the robot into the chasm",
    ),
    "bolt_lock_travel_m": (
        0.14,
        0.13,
        "m",
        "measured: bolt engagement depth (of 0.18 m travel) that overlaps the bridge flange",
    ),
    "switch_press_travel_m": (
        0.04,
        0.038,
        "m",
        "measured: 63% of 0.06 m spring-loaded shrine pedestal travel",
    ),
    "orb_chasm_z_m": (
        -0.35,
        -0.35,
        "m",
        "own choice: vertical drop below bridge deck marking an orb lost in the chasm",
    ),
    "throw_speed_limit_mps": (
        1.25,
        1.25,
        "m/s",
        "own choice: airborne horizontal launch speed threshold identifying a prohibited throw",
    ),
    "time_limit_s": (
        0.0,
        270.0,
        "s",
        "own choice: added benchmark deadline (TotK shrines have no round clock); calibrated on dev seeds 0-15 (max win 197.2 s)",
    ),
}

# Rules that can be switched off for Check 2 and shortcut verification.
RULES = {
    "bridge_tipping": "an unanchored bridge that pitches past bridge_tip_limit_deg tips into the chasm and ends the trial as a loss",
    "throw_and_parapet_enforcement": "throwing an energy orb airborne across the chasm is forbidden and blocked by the chasm ward parapet",
    "chasm_orb_loss": "an energy orb falling into the chasm below orb_chasm_z_m ends the trial as a loss",
    "deadline": "the added benchmark trial clock ends the trial as timed_out after time_limit_s",
}

POINTS_COUNTERWEIGHT = 10.0
POINTS_LOCK = 15.0
POINTS_ORB = 15.0
POINTS_GATE = 20.0


class Game:
    """Pure rule state machine for zelda-totk-shrine-bridge."""

    def __init__(self, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds = 0.0
        self.score = 0.0
        self.benchmark_score = 0.0
        self.over = False
        self.completed = False
        self.timed_out = False
        self.loss_reason = ""
        self.events = []

        self.counterweights_seated = set()
        self.bridge_locked = False
        self.orbs_socketed = set()
        self.gate_activated = False

    def _recompute_scores(self):
        cw_count = min(len(self.counterweights_seated), int(self.number["counterweights_required"]))
        orb_count = min(len(self.orbs_socketed), int(self.number["orbs_required"]))
        lock_count = 1 if self.bridge_locked else 0
        gate_count = 1 if self.gate_activated else 0
        self.score = float(cw_count + lock_count + orb_count + gate_count)
        self.benchmark_score = round(
            cw_count * POINTS_COUNTERWEIGHT
            + lock_count * POINTS_LOCK
            + orb_count * POINTS_ORB
            + gate_count * POINTS_GATE,
            3,
        )

    def tell(self, event, **facts):
        """Record an event in the trace together with the score right after it."""
        self.events.append(
            {
                "t": round(self.seconds, 3),
                "event": event,
                **facts,
                "score": self.score,
                "benchmark_score": self.benchmark_score,
            }
        )

    def happen(self, event, **facts):
        """Process one physical event reported by env/detect.py."""
        if self.over:
            return

        if event == "counterweight_placed":
            block = facts.get("block", "cw")
            if block not in self.counterweights_seated:
                self.counterweights_seated.add(block)
                self._recompute_scores()
                self.tell("counterweight_placed", **facts)
            return

        if event == "counterweight_removed":
            block = facts.get("block", "cw")
            if block in self.counterweights_seated:
                self.counterweights_seated.remove(block)
                self._recompute_scores()
                self.tell("counterweight_removed", **facts)
            return

        if event == "bridge_locked":
            if not self.bridge_locked:
                self.bridge_locked = True
                self._recompute_scores()
                self.tell("bridge_locked", **facts)
            return

        if event == "bridge_unlocked":
            if self.bridge_locked:
                self.bridge_locked = False
                self._recompute_scores()
                self.tell("bridge_unlocked", **facts)
            return

        if event == "orb_socketed":
            orb = facts.get("orb", "orb")
            if orb not in self.orbs_socketed:
                self.orbs_socketed.add(orb)
                self._recompute_scores()
                self.tell("orb_socketed", **facts)
            return

        if event == "orb_unsocketed":
            orb = facts.get("orb", "orb")
            if orb in self.orbs_socketed:
                self.orbs_socketed.remove(orb)
                self._recompute_scores()
                self.tell("orb_unsocketed", **facts)
            return

        if event == "pedestal_switch_pressed":
            needed = int(self.number["orbs_required"])
            ready = len(self.orbs_socketed) >= needed
            self.tell("pedestal_switch_pressed", orbs_ready=ready, **facts)
            if ready and not self.gate_activated:
                self.gate_activated = True
                self._recompute_scores()
                self.completed = True
                self.over = True
                self.tell("shrine_gate_activated", reason="all shrine orbs socketed and pedestal switch depressed")
            return

        if event == "bridge_tipped":
            if "bridge_tipping" in self.off:
                self.tell("bridge_tip_ignored", **facts)
                return
            self.over = True
            self.completed = False
            self.loss_reason = "unanchored seesaw bridge pitched past safe angle limit"
            self.tell("bridge_tipped", reason=self.loss_reason, **facts)
            return

        if event == "orb_fell_in_chasm":
            if "chasm_orb_loss" in self.off:
                self.tell("orb_chasm_ignored", **facts)
                return
            self.over = True
            self.completed = False
            self.loss_reason = "shrine energy orb fell into the chasm"
            self.tell("orb_fell_in_chasm", reason=self.loss_reason, **facts)
            return

        if event == "orb_thrown":
            if "throw_and_parapet_enforcement" in self.off:
                self.tell("orb_throw_unrestricted", **facts)
                return
            self.over = True
            self.completed = False
            self.loss_reason = "energy orb launched airborne across the chasm (prohibited action)"
            self.tell("orb_thrown", reason=self.loss_reason, **facts)
            return

        if event == "unanchored_bridge_crossed":
            if "bridge_tipping" in self.off:
                return
            self.tell("unanchored_bridge_crossed", **facts)
            return

        self.tell(event, **facts)

    def tick(self, dt):
        """Advance the trial clock by dt seconds."""
        if self.over:
            return
        self.seconds += dt
        if "deadline" not in self.off and self.seconds >= self.number["time_limit_s"]:
            self.over = True
            self.completed = False
            self.timed_out = True
            self.loss_reason = "added benchmark trial clock expired"
            self.tell("time_limit_expired", reason=self.loss_reason)
