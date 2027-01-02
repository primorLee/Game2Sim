"""Integer millimetres and millisecond clocks, independent of the simulator."""

from .layout import X, START, TOL, CENTRE, LATCH, STILL, PARK, LIMIT

RULES = {
    "unequal_lines": "The two working lengths differ. Switch off to fit two lines of the same mean length.",
    "dwell": "An uninterrupted 600 ms in both windows. Switch off for a single in-window sample.",
}
PROHIBITED = ("direct_transfer", "forced_gate")


def mm(v):
    return int(round(v * 1000))


def window(s, i, x, y, left, right, free):
    return (
        free
        and abs(x - mm(X)) <= mm(CENTRE)
        and abs(y - s["targets"][i]) <= mm(CENTRE)
        and max(abs(left - s["heights"][i]), abs(right - s["heights"][i])) <= mm(TOL)
    )


def count(mask):
    return bin(mask).count("1")


class Dispatch:
    """The same scorer for one or two actors. There is no plan name or hand ID here."""

    def __init__(self, s, off=(), ms=2, limit=LIMIT):
        if set(off) - set(RULES):
            raise ValueError("unknown rule")
        self.s = s
        self.ms = ms
        self.max_ms = round(1000 * limit)
        self.need = ms if "dwell" in off else mm(LATCH)
        self.t = 0
        self.total = [0, 0]
        self.longest = [0, 0]
        self.latches = 0
        self.opened = 0
        self.streak = [0] * 6
        self.seen = 0
        self.inside = 0
        self.collected = 0
        self.berth = 0
        self.state = "running"
        self.events = []

    @property
    def points(self):
        return count(self.collected) + int(self.state == "delivered")

    def note(self, event, **kw):
        self.events.append(dict(t=self.t / 1000, event=event, points=self.points, **kw))

    def end(self, event):
        self.state = event
        self.note(event)

    def tick(self, row):
        if self.state != "running":
            raise RuntimeError("episode already closed")
        self.t += self.ms
        (
            x,
            y,
            left,
            right,
            free,
            gate,
            contained,
            touch,
            lost,
            seated,
            clear,
            illegal,
        ) = row
        if illegal:
            self.end(PROHIBITED[illegal - 1])
            return
        if min(left, right) < 135:
            self.end("fallen_cart")
            return
        if lost:
            self.collected &= ~lost
            self.end("lost_gem")
            return
        for j in (0, 1):
            bit = 1 << j
            if not self.latches & bit:
                valid = window(self.s, j, x, y, left, right, free)
                self.total[j] = self.total[j] + self.ms if valid else 0
                self.longest[j] = max(self.longest[j], self.total[j])
                if self.total[j] >= self.need:
                    self.latches |= bit
                    self.note("qualified", station=j + 1, y_mm=y, axle_mm=[left, right])
            if gate & bit and not self.opened & bit:
                if not self.latches & bit:
                    self.end("forced_gate")
                    return
                self.opened |= bit
                self.note("gate_open", station=j + 1)
        self.inside = contained
        for k in range(6):
            bit = 1 << k
            if not self.opened & (1 << (k // 3)):
                continue
            if not contained & bit:
                self.streak[k] = 0
                self.seen &= ~bit
                if self.collected & bit:
                    self.collected &= ~bit
                    self.note("left_tray", gem=k + 1)
                continue
            self.seen |= touch & bit
            if self.seen & bit:
                self.streak[k] += self.ms
                if self.streak[k] >= mm(STILL) and not self.collected & bit:
                    self.collected |= bit
                    self.note("caught", gem=k + 1)
        dock = (
            seated == 3
            and clear
            and abs(x - mm(X)) <= 38
            and abs(y - self.s["targets"][-1]) <= 38
            and max(abs(left - mm(START)), abs(right - mm(START))) <= 5
        )
        self.berth = self.berth + self.ms if dock else 0
        if self.berth >= mm(PARK):
            self.end("delivered" if self.collected == 63 else "short_delivery")
        elif self.t >= self.max_ms:
            self.end("benchmark_timeout")
