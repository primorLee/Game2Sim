"""Simulator-independent recipes, resource accounting, and score."""
from collections import Counter
from math import inf
import heapq

# Candidate robot-specific global clock factor; source time = live time / 1.5.
# Ratio of energy to each recipe cost stays invariant.
TIME_FACTOR = 1.85
SMELT = 3.2 * TIME_FACTOR
GEAR = 0.5 * TIME_FACTOR
BELT = 0.5 * TIME_FACTOR
COAL_SECONDS = (4_000_000 / 90_000) * TIME_FACTOR
QUOTA = 4
DEADLINE = 210.0 * TIME_FACTOR
PORTS = {"fuel": "coal", "ore": "ore", "gear_in": "plate",
         "belt_plate": "plate", "belt_gear": "gear"}
DURATIONS = {"furnace": SMELT, "gear": GEAR, "belt": BELT}


class Game:
    def __init__(self, rules_off=()):
        self.rules_off = frozenset(rules_off)
        self.t = 0.0
        self.fuel = 0.0
        self.store = Counter()
        self.produced = Counter()
        self.jobs = []
        self.busy = set()
        self.outputs = Counter()
        self.delivered = 0
        self.belt_configured = False
        self.events = []
        self.consumed_ids = set()
        self.completed = self.timed_out = False

    @property
    def score(self):
        return self.delivered * 100 / QUOTA

    def emit(self, event, **values):
        self.events.append({"t": round(self.t, 4), "event": event, **values})

    def accept(self, port, material, item):
        if item in self.consumed_ids or self.completed or self.timed_out:
            return False
        if port.startswith("ship"):
            if material != "belt":
                self.emit("unprocessed_delivery", port=port, material=material, item=item)
                if "typed_delivery" not in self.rules_off:
                    return False
            self.delivered += 1
            self.consumed_ids.add(item)
            self.emit("delivered", port=port, material=material, item=item, total=self.delivered)
            if self.delivered == QUOTA:
                self.completed = True
            return True
        if PORTS.get(port) != material:
            self.emit("input_rejected", port=port, material=material, item=item)
            return False
        self.consumed_ids.add(item)
        if port == "fuel":
            self.fuel += COAL_SECONDS
        else:
            self.store[port] += 1
        self.emit("loaded", port=port, material=material, item=item)
        self._schedule()
        return True

    def configure_belt(self):
        if self.completed or self.timed_out or self.belt_configured:
            return
        self.belt_configured = True
        self.emit("belt_recipe_selected", recipe="transport_belt")
        self._schedule()

    def _schedule(self):
        direct_plate = int("belt_needs_plate" not in self.rules_off)
        for machine, ingredients, seconds in (
            ("furnace", {"ore": 1}, SMELT),
            ("gear", {"gear_in": 2}, GEAR),
            ("belt", {"belt_gear": 1, "belt_plate": direct_plate}, BELT),
        ):
            if machine == "belt" and not self.belt_configured:
                continue
            if machine in self.busy or any(self.store[k] < n for k, n in ingredients.items()):
                continue
            if machine == "furnace":
                if self.fuel < seconds:
                    continue
                self.fuel -= seconds
            self.store.subtract(ingredients)
            self.busy.add(machine)
            heapq.heappush(self.jobs, (self.t + seconds, machine))
            self.emit("recipe_started", machine=machine, inputs=ingredients)

    def advance(self, t):
        while self.jobs and self.jobs[0][0] <= t and not (self.completed or self.timed_out):
            due, machine = heapq.heappop(self.jobs)
            if due > DEADLINE:
                break
            self.t = due
            self.busy.discard(machine)
            material, count = {"furnace": ("plate", 1), "gear": ("gear", 1), "belt": ("belt", 2)}[machine]
            self.produced[material] += count
            self.outputs[material] += count
            self.emit("recipe_finished", machine=machine, material=material, count=count)
            self._schedule()
        self.t = min(t, DEADLINE)
        if t >= DEADLINE and not (self.completed or self.timed_out):
            self.timed_out = True
            self.emit("benchmark_timeout", seconds=DEADLINE)

    def horizon(self):
        return self.jobs[0][0] if self.jobs else inf
