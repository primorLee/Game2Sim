"""Independent outcome from current, measured occupancy, never historical placement totals."""

from collections import Counter
from math import isfinite

from env.layout import RECIPE

RULES = {
    "live_occupancy": "Clear credit when a cup leaves its seat.",
    "slot_order": "Require the final color in each slot to match the recipe.",
}
NUMBERS = {
    "mix_s": (5.0, 5.0, "s", "Facepunch item wiki"),
    "limit_s": (None, 180.0, "s", "benchmark choice"),
    "travel_m": (None, 0.004, "m", "benchmark switch calibration"),
}


class Game:
    def __init__(self, off=(), request="ore", colors="YYRRBB"):
        self.off = set(off)
        if (
            self.off - set(RULES)
            or request not in RECIPE
            or sorted(colors) != sorted("YYRRBB")
        ):
            raise ValueError("Bad rule, request or stock")
        self.number = {k: v[1] for k, v in NUMBERS.items()}
        self.seconds = 0.0
        self.completed = self.timed_out = self.over = False
        self.score = 0
        self.events = []
        self.ready_at = None
        self.request, self.colors = request, colors
        self.opened = False
        self.choice = None
        self.slots = [None] * 4
        self.tell("request", product=request)

    def tell(self, event, **data):
        self.events.append(
            dict(t=round(self.seconds, 5), event=event, score=self.score, **data)
        )

    @property
    def pattern(self):
        return "".join(self.colors[v] if v is not None else "-" for v in self.slots)

    @property
    def progress(self):
        if "slot_order" in self.off:
            good = sum((Counter(self.pattern) & Counter(RECIPE[self.request])).values())
        else:
            good = sum(x == y for x, y in zip(self.pattern, RECIPE[self.request]))
        return good + self.score

    def happen(self, event, **facts):
        if self.over or self.ready_at is not None:
            return
        if event == "controls":
            travel, angle = facts["travel"], facts["angle"]
            open_now = travel >= 0.064 and facts["handle_contact"]
            choice = (
                ("wood" if angle > 0 else "ore")
                if abs(angle) >= 0.41 and facts["knob_contact"]
                else None
            )
            if open_now != self.opened:
                self.opened = open_now
                self.tell("opened" if open_now else "closed", travel_m=round(travel, 5))
            if choice != self.choice:
                self.choice = choice
                self.tell("selected", product=choice, angle_rad=round(angle, 5))
        elif event == "tray":
            ids = tuple(facts["ids"])
            valid = [i for i in ids if i is not None]
            if len(ids) != 4 or any(
                type(i) != int or not 0 <= i < len(self.colors) for i in valid
            ):
                raise ValueError("Bad observation")
            if len(valid) != len(set(valid)):
                self.over = True
                self.tell("duplicate_id")
                return
            for i, v in enumerate(ids):
                # Diagnostic ablation emulates a faulty counter that remembers past fills.
                if v is None and "live_occupancy" in self.off:
                    continue
                if v != self.slots[i]:
                    self.slots[i] = v
                    self.tell(
                        "unseated" if v is None else "seated",
                        slot=i,
                        portion=v,
                        pattern=self.pattern,
                        progress=self.progress,
                    )
        elif event == "switch":
            travel = facts["travel_m"]
            if (
                not isfinite(travel)
                or travel < self.number["travel_m"]
                or not facts["finger_contact"]
            ):
                return
            self.tell("press", pattern=self.pattern, travel_m=round(travel, 6))
            target = RECIPE[self.request]
            if not self.opened or self.choice != self.request:
                self.over = True
                self.tell(
                    "invalid_press",
                    reason="lid_closed" if not self.opened else "wrong_selection",
                )
            elif "-" in self.pattern:
                self.over = True
                self.tell("invalid_press", reason="incomplete")
            elif sorted(self.pattern) != sorted(target):
                self.over = True
                self.tell("wrong_ingredients")
            elif "slot_order" not in self.off and self.pattern != target:
                self.over = True
                self.tell("wrong_order")
            else:
                self.ready_at = round(self.seconds + self.number["mix_s"], 9)
                self.tell("mix_started")
        else:
            raise ValueError(event)

    def tick(self, dt):
        if not isfinite(dt) or dt < 0:
            raise ValueError("Invalid clock")
        if self.over:
            return
        stop = self.number["limit_s"]
        end = min(stop, self.ready_at if self.ready_at is not None else stop)
        self.seconds = round(min(self.seconds + dt, end), 9)
        if self.seconds >= end:
            self.over = True
            if self.ready_at is not None and self.ready_at <= stop:
                self.completed = True
                self.score = 1
                self.tell("batch_completed", product=self.request)
            else:
                self.timed_out = True
                self.tell("episode_timeout")
