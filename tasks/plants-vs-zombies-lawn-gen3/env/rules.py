"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator, so the rules can be tested in a second. RULES.md says
where each rule and number comes from.

One level is one day on the backyard lawn: five lanes, one attacker in each. Each attacker walks down its lane
toward the house at the speed of a basic zombie. A shooter plant planted in a lane fires down that lane only,
and its tenth hit defeats the attacker there. Planting costs 100 sun, and sun falls onto the collector, where
a press picks it up. The level is won when all five attackers are defeated, and lost when one reaches the house.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "lanes": (5, 5, "lanes", "S1: five rows in day stages"),
    "columns": (9, 9, "cells", "S1: nine columns"),
    "start_sun": (50, 50, "sun", "S6: the player starts every ordinary level with 50 sun"),
    "sun_value": (25, 25, "sun", "S5: sun drops from the sky in 25-sun units"),
    "sun_every_s": (10.0, 10.0, "s", "S6: sun falls about every 10 s in the day. Own: exactly every 10 s, onto the collector, not doubled (O3)"),
    "plant_cost": (100, 100, "sun", "S4: a Peashooter costs 100 sun"),
    "pea_every_s": (1.425, 2.85, "s", "S4: one pea every 1.425 s, times the factor of time 2 (O2)"),
    "hits_to_defeat": (10, 10, "peas", "S7: a basic zombie takes ten hits from a pea"),
    "walk_s_per_cell": (4.7, 9.4, "s", "S8: 4.7 s per cell for a basic zombie, times the factor of time 2 (O2)"),
    "time_factor": (None, 2.0, "", "own choice O2: every time of the game is doubled for the robot"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "house_breach": "an attacker that reaches the house end of its lane ends the level as lost. Off: it waits there and can still be defeated",
    "sun_cost": "a plant is planted only if the bank holds 100 sun, which it costs. Off: an unpaid plant works too",
    "one_plant_per_cell": "a cell holds one plant; a second pot set into it does nothing",
}
SCORED = ("planted", "defeated")   # the events that score one point each


class Game:
    def __init__(self, entry_s, off=()):
        """entry_s: {lane: the time at which its attacker comes onto the lawn}. It may be negative: then the
        attacker is already on its way when the level begins."""
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        n = self.number
        self.walk_s = n["columns"] * n["walk_s_per_cell"]
        self.entry = {int(k): float(v) for k, v in entry_s.items()}
        self.seconds, self.score = 0.0, 0
        self.over = self.completed = self.timed_out = False
        self.events = []
        self.reason = ""
        self.sun = n["start_sun"]          # the sun bank
        self.waiting = 0                   # sun that has fallen onto the collector and waits to be picked up
        self._drops = 0
        self.shooter = {}                  # lane: time from which its shooter fires
        self.plant_of = {}          # pot: the lane in which it is a plant
        self.scored = set()           # lanes whose planting has scored once
        self.hits = {lane: 0 for lane in self.entry}
        self.defeated = {}                 # lane: time
        self.breached = set()
        self.holding = set()

    # --- the trace ---
    def tell(self, event, **facts):
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def end(self, event, completed=False, timed_out=False, **facts):
        self.completed, self.timed_out, self.over = completed, timed_out, True
        self.reason = event
        self.tell(event, **facts)

    # --- what a player sees ---
    def progress(self, lane):
        """How far the attacker of a lane has come, from 0 at the fence to 1 at the house. None before it comes in."""
        t = self.seconds - self.entry[lane]
        if t < 0:
            return None
        return min(1.0, t / self.walk_s)

    def cells_to_house(self, lane):
        p = self.progress(lane)
        return None if p is None else round((1.0 - p) * self.number["columns"], 2)

    # --- what the detectors report ---
    def happen(self, event, **facts):
        if self.over:
            return
        pot = facts.get("pot")
        if event == "pressed" and facts.get("button") == "sun":
            got = self.waiting
            self.sun += got
            self.waiting = 0
            self.tell("pressed", **facts)
            self.tell("sun_collected", amount=got, bank=self.sun)
            return
        if event == "picked_up":
            self.holding.add(pot)
            if pot in self.plant_of:     # a plant lifted out of its cell stops shooting, until it is set into a cell again
                lane = self.plant_of.pop(pot)
                self.shooter.pop(lane, None)
                self.tell("plant_lifted", lane=lane, pot=pot)
        elif event in ("set_in_cell", "placed_off_grid", "put_back", "dropped"):
            self.holding.discard(pot)
        if event == "set_in_cell":
            self._plant(facts["lane"], pot)
            return
        self.tell(event, **facts)

    def _plant(self, lane, pot):
        if lane in self.shooter and "one_plant_per_cell" not in self.off:
            self.tell("placed_on_occupied", lane=lane, pot=pot)
            return
        cost = self.number["plant_cost"]
        if self.sun < cost:
            if "sun_cost" in self.off:
                self.tell("planted_without_sun", lane=lane, pot=pot, bank=self.sun, rule_off="sun_cost")
            else:
                # the game would not let the player plant. The pot stands there, but it is no plant of the level
                self.tell("planted_without_sun", lane=lane, pot=pot, bank=self.sun, why="the bank held less than the cost, so it does not count")
                return
        else:
            self.sun -= cost
        self.shooter[lane] = self.seconds
        self.plant_of[pot] = lane
        if lane not in self.scored:      # planting a lane again after its plant was lifted scores no second time
            self.scored.add(lane)
            self.score += 1
        self.tell("planted", lane=lane, pot=pot, bank=self.sun)

    def tick(self, dt):
        """Call once per step, before the events of the step."""
        if self.over:
            return
        self.seconds += dt
        n = self.number
        drops = int((self.seconds + 1e-9) // n["sun_every_s"])
        if drops > self._drops:
            self.waiting += n["sun_value"] * (drops - self._drops)
            self._drops = drops
        for lane in sorted(self.entry):
            if lane in self.defeated or self.progress(lane) is None:
                continue
            if lane in self.shooter:
                since = self.seconds - max(self.shooter[lane], self.entry[lane])
                hits = min(n["hits_to_defeat"], int((since + 1e-9) // n["pea_every_s"]))
                if hits > self.hits[lane]:
                    self.hits[lane] = hits
                if hits >= n["hits_to_defeat"]:
                    self.defeated[lane] = self.seconds
                    self.score += 1
                    self.tell("defeated", lane=lane)
                    continue
            if self.progress(lane) >= 1.0 and lane not in self.breached:
                self.breached.add(lane)
                if "house_breach" in self.off:
                    self.tell("breach_ignored", lane=lane, rule_off="house_breach")
                else:
                    self.tell("reached_house", lane=lane)
                    self.end("house_breached", lane=lane, why=f"the attacker of lane {lane} reached the house")
                    return
        if len(self.defeated) == len(self.entry):
            self.end("level_won", completed=True)
