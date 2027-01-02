"""Cooperative transfer state machine. All inputs are measurements, never plan names."""

RULES = {
    "scanner": "A tool entering the scanner triggers the alarm",
    "handoff": "A direct handover requires two overlapping grasps",
}
NUMBERS = {"watchdog_s": 120.0, "shared_s": 0.12, "rest_s": 0.2}


class Game:
    def __init__(self, off=()):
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
        self.happen("reset")

    @property
    def score(self):
        return len(self.marks)

    def happen(self, event, **kwargs):
        self.events.append(dict(t=self.seconds, event=event, score=self.score, **kwargs))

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
        ]

    def finish(self, reason, success=False):
        if self.over:
            return
        self.reason = reason
        self.completed = success
        self.over = True
        self.happen("success" if success else "failure", reason=reason)

    def tick(
        self, seconds, *, clear, opened, raised, opening, shared, sole, rest, lost, unattended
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
        if raised:
            self.mark("sender_lift")
        if opening == "outside":
            self.happen("outside_port")
            return self.finish("tool crossed outside either opening")
        if opening == "scanner" and "scanner" not in self.off:
            self.alarm = True
            self.happen("alarm")
            return self.finish("metal detector triggered")
        if opening and opening != self.opening:
            self.opening = opening
            self.happen("entered", lane=opening)
        if opening == "vent" and not (clear and opened):
            return self.finish("vent obstructed")
        if opening and "sender_lift" in self.marks and clear and opened:
            self.mark("presented")
        if shared and opening and "presented" in self.marks and not self.sill_seen:
            self.mark("shared_grip")
        if unattended and "presented" in self.marks and not self.sill_seen:
            self.happen("sill_rest")
            self.sill_seen = True
        if sole and "presented" in self.marks:
            if ("shared_grip" in self.marks and not self.sill_seen) or "handoff" in self.off:
                self.mark("receiver_carry")
        if rest and {"bin_clear", "presented"} <= self.marks:
            if "receiver_carry" not in self.marks or (self.sill_seen and "handoff" not in self.off):
                self.happen("no_handoff")
                return self.finish("tray reached without a direct handoff")
            self.mark("delivered")
            self.finish("wrench delivered by the receiving arm", True)
