"""Scoring and switchable consequences. No simulator, geometry or policy imports."""

ROBOTS = ("panda_fire", "panda_water")
GEMS = ("red_gem_1", "blue_gem_1", "red_gem_2", "blue_gem_2")
PLATES = ("hold_button_a", "hold_button_b", "plate_b")
GATES = ("gate_a", "lever_gate", "gate_b")
EXITS = ("fire_exit", "water_exit")
PROHIBITED = frozenset(("through_a_wall", "gate_wedged", "wrong_element_gem"))

# (source value if known, task value, unit, origin). See RULES.md for the source comparison.
NUMBERS = {
    "gems": (None, 4, "specimens", "Proposal. Two of each colour in this facility."),
    "gem_mass": (None, 0.35, "kg", "Design. A cut specimen with a flat foot."),
    "gem_waist": (None, 0.050, "m", "Design. Leaves 15 mm per finger at full opening."),
    "finger_contact": (
        None,
        0.1,
        "N",
        "Design. Require a signal on each pad above contact noise.",
    ),
    "gem_lift": (
        None,
        0.08,
        "m",
        "Proposal. Clear the plinth vertically.",
    ),
    "gem_hold_s": (None, 0.30, "s", "Proposal. Continuous bilateral contact and lift."),
    "button_distance": (
        None,
        2.40,
        "m",
        "Proposal. Minimum distance to the first doorway centre.",
    ),
    "button_travel": (None, 0.030, "m", "Design. Stroke of each sprung deck."),
    "plate_force": (
        None,
        35.0,
        "N",
        "Proposal. Above one specimen and below one ballast crate.",
    ),
    "plate_k": (
        None,
        1250.0,
        "N/m",
        "Design. 35 N at 28 mm compression, before the lower stop.",
    ),
    "gate_close_s": (
        None,
        0.70,
        "s",
        "Design target. See measured withdrawal in NOTES.md.",
    ),
    "gate_travel": (None, 1.82, "m", "Design. Clears a raised camera mast."),
    "max_speed": (None, 0.75, "m/s", "Proposal. Planar translation speed limit."),
    "lever_angle": (
        None,
        45.0,
        "deg",
        "Proposal. Over-centre latch, measured from horizontal.",
    ),
    "crate_mass": (
        None,
        7.0,
        "kg",
        "Design. Midpoint of the requested 6 to 8 kg range.",
    ),
    "crate_offset": (
        None,
        0.145,
        "m",
        "Design. Keep the 0.43 m crate inside the 0.93 m weighbridge.",
    ),
    "crate_speed": (
        None,
        0.04,
        "m/s",
        "Design. Reject a crate rolling past the weighbridge.",
    ),
    "crate_contact": (
        None,
        1.0,
        "N",
        "Design. Plate must physically support the crate.",
    ),
    "crate_hold_s": (
        None,
        0.25,
        "s",
        "Design. Reject a glancing push over the weighbridge.",
    ),
    "exit_hold_s": (
        None,
        0.50,
        "s",
        "Proposal. Both bases inside their respective exits together.",
    ),
    "time_limit": (
        None,
        125.0,
        "s",
        "Build 20 to 35. Round 1.5 times 82.155 s up to a multiple of 5.",
    ),
    "gem_points": (None, 1, "point", "Proposal proxy for one matching diamond."),
    "exit_points": (None, 2, "points", "Proposal proxy for finishing together."),
    "milestone_points": (
        None,
        12.5,
        "points",
        "Design. Equal weight on eight sub-goals.",
    ),
}

RULES = {
    "button_requires_hold": "Gate A responds to the live pair of buttons. Off latches on the outer press.",
    "goo_fatal": "Toxic sump contact ends the trial for either base.",
    "elemental_hazards": "Flooding shorts the fire unit. The water unit overheats in the thermal bed.",
    "lever_latches": "The over-centre hinge stays down after the threshold. Off follows the live hinge.",
    "crate_holds_plate": "Only a settled crate latches Gate B. Off accepts any sustained load.",
    "gem_matching_role": "The two arms may lift only their own specimens.",
    "gate_unwedged": "A gate obstructed while closing disqualifies the team.",
    "walls_solid": "Escaping the physical enclosure disqualifies the team.",
    "deadline": "An added benchmark clock ends the trial at the limit, including a tie.",
}


def value(name):
    return NUMBERS[name][1]


class Game:
    """The input alphabet contains measurements and edges, never action names."""

    def __init__(self, off=()):
        self.off = frozenset(off)
        unknown = self.off.difference(RULES)
        if unknown:
            raise ValueError(f"no such rule: {sorted(unknown)}")
        self.number = {k: row[1] for k, row in NUMBERS.items()}
        self.seconds = 0.0
        self.events = []
        self.gems = set()
        self.crossed = set()
        self.pressed = set()
        self.open = dict.fromkeys(GATES, False)
        self.over = self.completed = self.timed_out = False
        self.loss_reason = None
        self.lever = self.ballast = self.outer_latch = False

    @property
    def source_score(self):
        return (
            len(self.gems) * self.number["gem_points"]
            + self.completed * self.number["exit_points"]
        )

    @property
    def milestones(self):
        # The eighth milestone combines the ballast placement with the simultaneous exit.
        return (
            len(self.gems)
            + len(self.crossed)
            + int(self.lever)
            + int(self.ballast and self.completed)
        )

    @property
    def benchmark_score(self):
        return round(self.number["milestone_points"] * self.milestones, 6)

    def tell(self, event, **facts):
        self.events.append(
            dict(
                t=round(self.seconds, 5), event=event, **facts, score=self.source_score
            )
        )

    def _lose(self, event, **facts):
        self.over, self.loss_reason = True, event
        self.tell(event, **facts)

    def _gate(self, name, up):
        if self.open[name] != up:
            self.open[name] = up
            self.tell("gate_command", gate=name, direction="raise" if up else "lower")

    def happen(self, event, **f):
        if self.over:
            return
        if event in ("through_a_wall", "gate_wedged"):
            rule = "walls_solid" if event == "through_a_wall" else "gate_unwedged"
            if rule not in self.off:
                self._lose(event, **f)
        elif event == "pool":
            pool, robot = f["pool"], f["robot"]
            if pool == "goo_pool" and "goo_fatal" not in self.off:
                self._lose("goo_contact", **f)
            elif (robot, pool) in (
                (ROBOTS[0], "water_pool"),
                (ROBOTS[1], "lava_pool"),
            ) and ("elemental_hazards" not in self.off):
                self._lose("short_circuit" if robot == ROBOTS[0] else "overheat", **f)
            else:
                self.tell("pool_entered", **f)
        elif event == "lift":
            gem = f["gem"]
            owner = ROBOTS[GEMS.index(gem) % 2]
            if f["height"] < self.number["gem_lift"]:
                return
            if owner != f["robot"] and "gem_matching_role" not in self.off:
                self._lose("wrong_element_gem", **f)
            elif gem not in self.gems and f["dwell"] >= self.number["gem_hold_s"]:
                self.gems.add(gem)
                self.tell("gem_collected", **f)
        elif event == "plate":
            name = f["plate"]
            if name not in PLATES:
                raise ValueError(name)
            down = f["force"] >= self.number["plate_force"]
            if (name in self.pressed) != down:
                (self.pressed.add if down else self.pressed.discard)(name)
                self.tell("button_pressed" if down else "button_released", **f)
            if name == PLATES[2]:
                qualifies = f.get("crate", False) or "crate_holds_plate" in self.off
                if (
                    down
                    and qualifies
                    and not self.ballast
                    and f["dwell"] >= self.number["crate_hold_s"]
                ):
                    self.ballast = True
                    self.tell("plate_latched", **f)
                    self._gate(GATES[2], True)
            else:
                if "button_requires_hold" in self.off and name == PLATES[0] and down:
                    self.outer_latch = True
                self._gate(
                    GATES[0],
                    self.outer_latch or bool(self.pressed.intersection(PLATES[:2])),
                )
        elif event == "passed_a":
            robot = f["robot"]
            if robot not in self.crossed and self.open[GATES[0]]:
                self.crossed.add(robot)
                self.tell(
                    "gate_a_crossed",
                    held_by=sorted(self.pressed.intersection(PLATES[:2])),
                    **f,
                )
        elif event == "hinge":
            past = f["angle"] >= self.number["lever_angle"]
            if past and not self.lever:
                self.lever = True
                self.tell("lever_flipped", **f)
            self._gate(
                GATES[1], past or (self.lever and "lever_latches" not in self.off)
            )
        elif event == "both_inside":
            if (
                len(self.gems) == self.number["gems"]
                and f["dwell"] >= self.number["exit_hold_s"]
            ):
                self.completed = self.over = True
                self.tell("completed", **f)
        else:
            raise ValueError(f"unrecognised measurement: {event}")

    def tick(self, dt):
        if self.over:
            return
        self.seconds = round(self.seconds + dt, 9)
        if self.seconds >= self.number["time_limit"] and "deadline" not in self.off:
            self.timed_out = self.over = True
            self.tell("timed_out", clock="benchmark")
