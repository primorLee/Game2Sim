"""Deterministic puzzle rules. The physics layer alone generates input edges.

Times in the trace are simulation seconds. The case clock uses game seconds.
The full layout is evaluator state. Agents must receive their own observations.
"""

import math
from random import Random

RATE = 1.0
COLORS = ("red", "blue", "yellow", "green")
DIRECTIONS = ("left", "right", "up", "down")
NUMBERS = {
    # Source value, value here, unit, origin. Full citations are in RULES.md.
    "clock": (180, 180, "game s", "Level 4 campaign listing"),
    "strikes": (3, 3, "marks", "Level 4 report at 13:23"),
    "color": (4, 4, "detents", "Level 4 case at 13:13"),
    "direction": (4, 4, "stages", "Level 4 progress lamps at 18:24"),
    "rate": (1.0, RATE, "game s per simulation s", "same clock for all models"),
    "outage": (10.0, 10.0, "s", "campaign 1.0.0 environmental schedule"),
}
RULES = {
    "lamp_fault": "The overhead light can fail once and return after ten game seconds or a physical reset.",
    "radio_fault": "A noisy receiver masks short utterances until a hit or self-recovery.",
    "slider_drift": "The unattended service slider rises and trips at its limit.",
    "operator_only": "Only A is authorized to operate the case controls.",
}


def setup(seed, *, manual_seed=0):
    """Independent random streams keep drawing the manual separate from the layout."""

    def stream(label):
        # The main campaign always uses one original handout. Stress
        # tests can vary only its key, independently of the physical seed.
        key = manual_seed if label in ("polarities", "chart") else seed
        return Random(f"field-console/{int(key)}/{label}")

    env = stream("environment")
    order = stream("slots").sample(COLORS, len(COLORS))
    polarities = stream("polarities").sample(["up", "up", "down", "down"], 4)
    chart = stream("chart")
    manual = {
        str(n): dict(zip(COLORS, chart.sample(DIRECTIONS, len(DIRECTIONS)))) for n in range(1, 10)
    }
    pairs = [[n, color] for n in range(1, 10) for color in COLORS]
    return {
        "faults": {"lamp": 45, "radio": 45},
        "bank_right": bool(stream("insert").randint(0, 1)),
        "jitter": env.randint(2, 8) / 100,
        "colors": order,
        "manual_color": dict(zip(COLORS, polarities)),
        "clues": stream("clues").sample(pairs, NUMBERS["direction"][1]),
        "manual_dir": manual,
    }


class Game:
    """Success depends only on observed actions, never on the plan name."""

    def __init__(self, seed=0, off=(), rate=RATE, *, manual_seed=0):
        self.rate = rate
        self.off = frozenset(off)
        extra = self.off.difference(RULES)
        if extra:
            raise ValueError("Unknown rule: " + ", ".join(sorted(extra)))
        self.layout = setup(seed, manual_seed=manual_seed)
        self.goal = len(self.layout["colors"]) + len(self.layout["clues"])
        self.accepted = set()
        self.direction = self.strikes = 0
        self.opened = False
        self.seconds = 0.0
        self.clock = float(NUMBERS["clock"][1])
        self.status = "running"
        self.events = []
        self.faults = {"lamp": False, "radio": False}
        self.started = set()
        self.repaired = set()
        self.last_progress = 0

    @property
    def color(self):
        return len(self.accepted)

    @property
    def completed(self):
        return self.status == "cleared"

    @property
    def over(self):
        return self.status != "running"

    @property
    def timed_out(self):
        return self.status == "timeout"

    @property
    def score(self):
        """The game outcome, independent of diagnostic partial credit."""
        return int(self.completed)

    @property
    def benchmark_score(self):
        """Live progress, so losing a streak and replaying it cannot farm points."""
        return 100.0 * (self.color + self.direction) / self.goal

    def state(self):
        return {
            "clock": self.clock,
            **self.faults,
            "strikes": self.strikes,
            "color": self.color,
            "direction": self.direction,
            "status": self.status,
            "score": self.color + self.direction,
        }

    def tell(self, event, **facts):
        # Keep the true reason for ending the round as the final trace entry.
        if self.events and self.events[-1].get("status") != "running":
            return
        if "direction" in facts:
            facts["input_direction"] = facts.pop("direction")
        self.events.append(
            {
                **facts,
                **self.state(),
                "t": round(self.seconds, 6),
                "event": event,
                "source_score": self.score,
            }
        )

    def tick(self, dt):
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("Expected a finite, non-negative time increment.")
        if self.over:
            return
        limit = NUMBERS["clock"][1]
        self.seconds = min(round(self.seconds + dt, 12), limit / self.rate)
        self.clock = max(0.0, round(limit - self.seconds * self.rate, 9))
        if self.opened:
            elapsed = limit - self.clock
            for kind, onset in self.layout["faults"].items():
                if kind + "_fault" in self.off:
                    continue
                if elapsed >= onset and kind not in self.started:
                    self.started.add(kind)
                    self.faults[kind] = True
                    self.tell("interruption", device=kind)
                if elapsed >= onset + NUMBERS["outage"][1] and self.faults[kind]:
                    self.faults[kind] = False
                    self.tell("auto_recovery", device=kind)
        if self.clock == 0.0:
            self.status = "timeout"
            self.tell("game_timeout", reason="The case countdown reached zero.")

    def _strike(self, event, reason, **facts):
        self.strikes += 1
        if self.strikes >= NUMBERS["strikes"][1]:
            self.status = "failed"
        self.tell(event, reason=reason, **facts)

    def happen(self, event, **facts):
        """Accept one detector edge. Continued contact must not emit another edge."""
        if self.over:
            return
        if event == "prop_hit":
            kind = facts["device"]
            if self.faults[kind]:
                self.faults[kind] = False
                self.repaired.add(kind)
                self.tell("device_restored", **facts)
            else:
                self.tell("prop_hit", **facts)
            return
        if event == "service_interference":
            if facts.get("actor") in ("B", "C") and "operator_only" not in self.off:
                self.strikes = NUMBERS["strikes"][1]
                self.status = "failed"
                self.tell(
                    "unlicensed_input",
                    attempted=event,
                    reason="A helper cannot restrain the service mechanism.",
                    **facts,
                )
            return
        if event == "drift_limit":
            if self.opened and "slider_drift" not in self.off:
                self.strikes = NUMBERS["strikes"][1]
                self.status = "failed"
                self.tell(event, reason="The unattended service slider reached the stop.", **facts)
            return
        if event not in ("lid_open", "color_detent", "pad_press"):
            raise ValueError("Unknown physical event: " + str(event))
        actor = facts.get("actor", "A" if event == "lid_open" else None)
        if actor not in ("A", "B", "C"):
            raise ValueError("A detector must identify the acting robot.")
        if actor != "A" and "operator_only" not in self.off:
            self._strike(
                "unlicensed_input", "Only A may actuate the controls.", attempted=event, **facts
            )
            return
        if event == "lid_open":
            if not self.opened:
                self.opened = True
                self.tell(event, **facts)
            return
        if not self.opened:
            self.tell("case_closed", attempted=event, **facts)
            return

        direction = facts["direction"]
        if event == "color_detent":
            slot = facts["slot"]
            if slot not in range(len(self.layout["colors"])) or direction not in ("up", "down"):
                raise ValueError("Invalid color detent.")
            if self.color == len(self.layout["colors"]):
                return
            color = self.layout["colors"][slot]
            if direction != self.layout["manual_color"][color]:
                self.accepted.clear()
                self._strike("wrong_color", "Color input disagreed with the manual.", **facts)
                return
            if slot in self.accepted:
                return
            self.accepted.add(slot)
        else:
            if direction not in DIRECTIONS:
                raise ValueError("Invalid direction pad input.")
            if self.direction == len(self.layout["clues"]):
                return
            number, color = self.layout["clues"][self.direction]
            if direction != self.layout["manual_dir"][str(number)][color]:
                self.direction = 0
                self._strike(
                    "wrong_direction", "Pad input disagreed with the current cue.", **facts
                )
                return
            self.direction += 1

        self.tell(event, **facts)
        if self.color + self.direction == self.goal:
            self.status = "cleared"
            self.tell("cleared", reason="Both puzzle modules cleared before the deadline.")
