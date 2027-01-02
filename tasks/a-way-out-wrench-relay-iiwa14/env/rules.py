"""Cooperative transfer state machine. All inputs are measurements, never plan names."""

RULES = {
    "scanner": "A tool entering the scanner triggers the alarm",
    "handoff": "A direct handover requires two overlapping grasps",
}
NUMBERS = {"watchdog_s": 120.0, "shared_s": 0.12, "rest_s": 0.2}


class Game:
    def __init__(self, off=(), free_vent=True):
        self.free = "vent" if free_vent else "scanner"
        self.stage = 0
        self.off = set(off)
        if self.off - set(RULES):
            raise ValueError("Unknown rule")
        self.seconds = 0.0
        self.over = self.completed = self.timed_out = self.alarm = False
        self.reason = ""
        self.marks = set()
        self.events = []
        self.opening = None
        self.opened = False
        self.sill_seen = False
        self.diverted = False
        self.happen("reset")

    @property
    def score(self):
        return len(self.marks)

    def happen(self, event, **kwargs):
        self.events.append(
            dict(t=self.seconds, event=event, score=self.score, **kwargs)
        )

    def mark(self, event):
        if event not in self.marks:
            self.marks.add(event)
            self.happen(event)

    def view(self):
        return [
            int(self.alarm),
            int(self.completed),
            int("shared_grip" in self.marks),
            int("bin_clear" in self.marks),
            int(self.opened),
            self.stage,
            int("first_clear" in self.marks),
            int("second_clear" in self.marks),
            int(self.stage == 2 and self.free == "vent"),
            int(self.diverted),
        ]

    def finish(self, reason, success=False):
        if self.over:
            return
        self.reason = reason
        self.completed = success
        self.over = True
        self.happen("success" if success else "failure", reason=reason)

    def tick(
        self,
        seconds,
        *,
        clear,
        opened,
        raised,
        opening,
        shared,
        sole,
        rest,
        lost,
        unattended,
        bay,
        diversion,
        left_free=False,
        right_free=False,
        back=False,
    ):
        if self.over:
            return
        self.seconds = round(seconds, 6)
        if self.seconds >= NUMBERS["watchdog_s"]:
            self.timed_out = True
            return self.finish("watchdog")
        if lost:
            self.happen("tool_lost")
            return self.finish("wrench fell off bench")
        if clear:
            self.mark("bin_clear")
        if self.opened != opened:
            self.opened = opened
            self.happen("grille_open" if opened else "grille_closed")
        if diversion and not self.diverted:
            self.diverted = True
            self.happen("lookout_diverted")
        if raised and "sender_lift" not in self.marks:
            if not diversion:
                self.alarm = True
                self.happen("spotted")
                return self.finish("lookout saw the pickup")
            self.mark("sender_lift")
        if opening == "outside":
            self.happen("outside_port")
            return self.finish("tool crossed outside either opening")
        if opening and self.stage < 3 and bay != self.stage:
            self.happen("wrong_station")
            return self.finish("crossing outside the current zone")
        if self.stage == 0 and opening == "scanner" and "scanner" not in self.off:
            self.alarm = True
            self.happen("alarm")
            return self.finish("metal detector triggered")
        if opening and opening != self.opening:
            self.happen("entered", lane=opening, crossing=self.stage + 1)
        self.opening = opening
        if opening == "vent" and not (clear and opened):
            return self.finish("vent obstructed")
        if unattended and not self.sill_seen:
            self.happen("sill_rest")
            self.sill_seen = True
        if self.stage == 0:
            if opening and "sender_lift" in self.marks and clear and opened:
                self.mark("presented")
            if shared and opening and "presented" in self.marks and not self.sill_seen:
                self.mark("shared_grip")
            if sole and "presented" in self.marks:
                if (
                    "shared_grip" not in self.marks or self.sill_seen
                ) and "handoff" not in self.off:
                    self.happen("no_handoff")
                    return self.finish("no direct vent handoff")
                self.mark("receiver_carry")
                self.stage = 1
                self.sill_seen = False
        elif self.stage == 1:
            if left_free:
                self.mark("first_clear")
            if opening and ("first_clear" not in self.marks or opening != "scanner"):
                self.happen("inspection_block")
                return self.finish("wait for empty hand at bars")
            if shared and opening and not self.sill_seen:
                self.mark("bars_grip")
            if back and "bars_grip" in self.marks and not self.sill_seen:
                self.mark("return_carry")
                self.stage = 2
                self.happen("inspection_started", clear_port=self.free)
        elif self.stage == 2:
            if right_free:
                self.mark("second_clear")
            if opening and ("second_clear" not in self.marks or opening != self.free):
                self.alarm = True
                self.happen("shakedown")
                return self.finish("cell under inspection")
            if shared and opening and not self.sill_seen:
                self.mark("cell_grip")
            if sole and "cell_grip" in self.marks and not self.sill_seen:
                self.mark("cell_carry")
                self.stage = 3
        if rest:
            if self.stage != 3 or self.sill_seen or opening:
                self.happen("no_handoff")
                return self.finish("incomplete relay at the tray")
            self.mark("delivered")
            self.finish("wrench hidden behind the cistern", True)
