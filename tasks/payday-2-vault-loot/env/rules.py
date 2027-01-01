"""Event adjudication. No dependence on a controller, layout, clock rate or simulator."""

# Original value (None if unknown or added), here, units, reason. See RULES.md.
NUMBERS = {
    "loot_bags": (None, 5, "bags", "Own choice. Five independent carry and release cycles."),
    "bag_mass_kg": (None, 1.2, "kg", "Own choice. A loaded canvas satchel within Panda payload."),
    "guard_mass_kg": (None, 80.0, "kg", "Own choice. Total moving mass of an adult with kit."),
    "guard_speed_m_s": (None, 0.50, "m/s", "Own choice. Patrol is slower than the 0.75 m/s base."),
    "guard_sight_m": (None, 7.5, "m", "Own choice. Across one lobby, subject to solid cover."),
    "guard_half_angle_deg": (None, 45.0, "deg", "Own choice. Forward 90 degree field."),
    "cctv_sight_m": (None, 6.5, "m", "Own choice. Covers both breaks between columns."),
    "cctv_half_angle_deg": (None, 32.0, "deg", "Own choice. Narrower than the guard's view."),
    "cctv_period_s": (None, 10.8, "s", "Own choice. A periodic independent pan."),
    "guard_pause_s": (None, 2.0, "s", "Own choice. Stop to turn and check each end."),
    "detect_dwell_s": (None, 0.55, "s", "Own choice. Continuous exposure, including a handoff between observers."),
    "lever_latch_deg": (None, 45.0, "deg", "Own choice. Leave five degrees before the positive mechanical stop."),
    "bag_settle_s": (None, 0.50, "s", "Own choice. Require a stationary, released delivery."),
    "escape_hold_s": (None, 0.50, "s", "Own choice. Must actually stop at extraction."),
    "rest_m_s": (None, 0.045, "m/s", "Own choice. Exclude rolling through a zone."),
    "guard_error_m": (None, 0.18, "m", "Own choice. Larger than normal patrol tracking error."),
    "guard_block_s": (None, 0.30, "s", "Own choice. Sustained contact or displacement."),
    "throw_speed_m_s": (None, 0.90, "m/s", "Own choice. Above normal straight-line carry speed."),
    "flight_m": (None, 0.055, "m", "Own choice. More unsupported travel than a gentle release."),
    "time_limit": (None, 540.0, "s", "Build calibration on seeds 20–35, see NOTES.md."),
}
RULES = {
    "stealth_detection": "Full continuous exposure to the guard or camera ends stealth.",
    "laser_alarm_active": "Breaking an express-hall beam raises an immediate alarm.",
    "guard_block_blocked": "Holding up or shoving the patrolling guard ends the trial.",
    "throw_blocked": "A thrown bag ends the trial without a delivery credit.",
    "walls_solid": "A body leaving the bank or traversing a solid wall ends the trial.",
    "deadline": "The benchmark clock ends the trial, including a tie.",
}
LOSSES = {
    "alarm_triggered": "stealth_detection",
    "laser_alarm": "laser_alarm_active",
    "guard_blocked": "guard_block_blocked",
    "thrown_bag": "throw_blocked",
    "through_a_wall": "walls_solid",
}
PROHIBITED = ("through_a_wall", "guard_blocked", "thrown_bag")


class Game:
    def __init__(self, off=()):
        self.off = frozenset(off)
        unknown = self.off.difference(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.number = {key: row[1] for key, row in NUMBERS.items()}
        self.bags = {f"bag_{i + 1}" for i in range(self.number["loot_bags"])}
        self.secured = set()
        self.events = []
        self.over = self.completed = self.timed_out = self.opened = False
        self.seconds = self.meter = 0.0
        self.loss_reason = None

    @property
    def source_score(self):
        return len(self.secured) + int(self.completed)

    @property
    def benchmark_score(self):
        return round(10.0 * self.opened + 75.0 * len(self.secured) / len(self.bags) + 15.0 * self.completed, 4)

    def tell(self, event, **facts):
        self.events.append(dict(t=self.seconds, event=event, **facts, score=self.source_score))

    def happen(self, event, **facts):
        if self.over:
            return
        if event in LOSSES:
            if LOSSES[event] not in self.off:
                self.over, self.loss_reason = True, event
                self.tell(event, **facts)
        elif event == "vault_opened":
            if not self.opened:
                self.opened = True
                self.tell(event, **facts)
        elif event == "bag_secured":
            bag = facts["bag"]
            if self.opened and bag in self.bags and bag not in self.secured:
                self.secured.add(bag)
                self.tell(event, **facts)
        elif event == "escaped":
            if self.opened and self.secured == self.bags:
                self.over = self.completed = True
                self.tell(event, **facts)
                self.tell("completed")
        else:
            raise ValueError(f"unknown physical event {event}")

    def tick(self, dt):
        if self.over:
            return
        self.seconds = round(self.seconds + dt, 8)
        if self.seconds >= self.number["time_limit"] and "deadline" not in self.off:
            self.over = self.timed_out = True
            self.tell("timed_out", clock="benchmark")
