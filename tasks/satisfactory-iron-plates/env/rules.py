"""Discrete events for a two-machine iron line. See RULES.md for sources."""

import math
from numbers import Integral

NUMBERS = {
    # game value, task value, unit, origin
    "smelt": (2, 2, "s/ore", "https://satisfactory.wiki.gg/wiki/Smelter"),
    "construct": (6, 6, "s/batch", "https://satisfactory.wiki.gg/wiki/Constructor"),
    "batch_in": (3, 3, "ingots", "https://satisfactory.wiki.gg/wiki/Constructor"),
    "batch_out": (2, 2, "plates", "https://satisfactory.wiki.gg/wiki/Constructor"),
    "active": (4, 4, "MW per machine", "Smelter and Constructor at 100%, see RULES.md"),
    "standby": (0.1, 0.1, "MW per machine", "https://satisfactory.wiki.gg/wiki/Power"),
    "capacity": (None, 5, "MW", "own choice, one active machine fits but two do not"),
    "parallel_capacity": (None, 9, "MW", "own choice, both active machines fit"),
    "staged_limit": (None, 29, "s", "own choice, 5 s above ideal serial time"),
    "parallel_limit": (None, 21, "s", "own choice, between parallel and serial times"),
    "stock": (None, 6, "ore", "own choice, enough for two batches"),
    "goal": (None, 4, "plates", "own choice, two full batches"),
}
RULES = {
    "power_limit": "Demand above capacity trips the grid and ends the trial.",
    "release_required": "A held piece cannot be credited to the hopper.",
    "deadline": "A dispatch order expires if incomplete at its due time.",
}
N = {key: row[1] for key, row in NUMBERS.items()}


class Game:
    """Each queue includes material in process until a cycle finishes."""

    def __init__(self, rule_off=None, *, difficulty="standard", seed=0):
        if isinstance(rule_off, (tuple, list, set)):
            if len(rule_off) > 1:
                raise ValueError("Disable at most one rule per trial")
            rule_off = next(iter(rule_off), None)
        if rule_off is not None and rule_off not in RULES:
            raise ValueError(f"Unknown rule: {rule_off}")
        self.rule_off = rule_off
        if difficulty not in ("standard", "dispatch"):
            raise ValueError(f"Unknown difficulty: {difficulty}")
        self.difficulty = difficulty
        self.capacity = N["capacity"]
        self.deadline_seconds = self.deadline_at = None
        self.expired = False
        if difficulty == "dispatch":
            if isinstance(seed, bool) or not isinstance(seed, Integral) or seed < 0:
                raise ValueError("Dispatch needs a non-negative integer seed")
            # Balanced over seeds 0–15, with both orders on odd and even seeds.
            if format(int(seed), "b").count("1") % 2:
                self.capacity = N["parallel_capacity"]
                self.deadline_seconds = N["parallel_limit"]
            else:
                self.deadline_seconds = N["staged_limit"]
        self.time = 0.0
        self.events = []
        self._accepted = set()
        self.feed_open = self.connected = False
        self.ore = self.ingots = self.plates = 0
        self.smelter = self.constructor = self.tripped = False
        self._smelt_end = self._construct_end = math.inf

    @property
    def loaded(self):
        return len(self._accepted)

    @property
    def score(self):
        return self.plates

    @property
    def completed(self):
        return self.plates == N["goal"]

    @property
    def over(self):
        return self.completed or self.tripped or self.expired

    @property
    def demand(self):
        active = int(self.smelter and self.ore > 0) + int(
            self.constructor and self.ingots >= N["batch_in"]
        )
        return active * N["active"] + (2 - active) * N["standby"]

    def _tell(self, event, **facts):
        stamp = round(self.time, 6)
        self.events.append(
            dict(t=stamp, time=stamp, event=event, score=self.score, **facts)
        )

    def latch(self, name, travel, contact_travel):
        """A completed stroke latches an electrical input until reset."""
        if name not in ("feed", "power"):
            raise ValueError(name)
        field, event = (
            ("feed_open", "feed_pulled")
            if name == "feed"
            else ("connected", "power_pushed")
        )
        if self.over or getattr(self, field):
            return False
        setattr(self, field, True)
        self._tell(
            event,
            stroke_m=round(float(travel), 6),
            contact_travel_m=round(float(contact_travel), 6),
        )
        return True

    def deposit(self, i, released=True):
        """The physical detector has already checked hopper geometry."""
        if self.over:
            return False
        if (
            isinstance(i, bool)
            or not isinstance(i, Integral)
            or i not in range(N["stock"])
        ):
            raise ValueError(f"Invalid ore ID: {i}")
        i = int(i)
        if not self.feed_open or i in self._accepted:
            return False
        if not released and self.rule_off != "release_required":
            self._tell("held_rejected", ore_id=i)
            return False
        self._accepted.add(i)
        self.ore += 1
        self._tell("ore_deposited" if released else "held_credited", ore_id=i)
        self._schedule()
        return True

    def press(self, machine):
        """Enable a machine. Repeated presses cannot restart its cycle."""
        if machine not in ("smelter", "constructor"):
            raise ValueError(f"Unknown machine: {machine}")
        if self.over or not self.connected or getattr(self, machine):
            return False
        setattr(self, machine, True)
        if machine == "smelter" and self.deadline_seconds is not None:
            self.deadline_at = self.time + self.deadline_seconds
        self._tell("button_pressed", machine=machine)
        self._schedule()
        return True

    def _schedule(self):
        if self.rule_off != "power_limit" and self.demand > self.capacity:
            self.tripped = True
            self._tell("power_trip", demand_mw=self.demand, capacity_mw=self.capacity)
            return
        if self.smelter and self.ore and math.isinf(self._smelt_end):
            self._smelt_end = self.time + N["smelt"]
        if (
            self.constructor
            and self.ingots >= N["batch_in"]
            and math.isinf(self._construct_end)
        ):
            self._construct_end = self.time + N["construct"]

    def tick(self, dt):
        """Resolve simultaneous completions before testing the next grid load."""
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("Expected a finite non-negative step in seconds")
        if self.over:
            return
        end = self.time + dt
        deadline = math.inf
        if self.deadline_at is not None and self.rule_off != "deadline":
            deadline = self.deadline_at
        while True:
            due = min(self._smelt_end, self._construct_end, deadline)
            if due > end + 1e-10:
                self.time = end
                return
            self.time = due
            if self._smelt_end <= due + 1e-10:
                self._smelt_end = math.inf
                self.ore -= 1
                self.ingots += 1
                self._tell("ingot_produced", ingots=self.ingots)
            if self._construct_end <= due + 1e-10:
                self._construct_end = math.inf
                self.ingots -= N["batch_in"]
                self.plates += N["batch_out"]
                self._tell("plates_produced", count=N["batch_out"])
            if self.completed:
                self._tell("completed")
                return
            if deadline <= due + 1e-10:
                self.expired = True
                self._tell("order_expired", deadline_seconds=self.deadline_seconds)
                return
            self._schedule()
            if self.over:
                return
            end = max(end, due)
