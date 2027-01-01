"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator, so the rules can be tested in a second, and they
stay the same when the robot or the simulator changes. RULES.md says where each rule and number comes from.

One round is one order of one customer, as in the Gourmet Chef job: a bun, a patty, and two toppings that
the ticket names. The patty cooks only on the griddle of a stove that is switched on. It is raw, then
cooked, then burnt. The robot puts the food on the tray and rings the bell, and the customer judges it.
"""

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "cook_s": (None, 25.0, "s", "own choice: seconds on the hot griddle until the patty is cooked. The game shows the change by colour and gives no number"),
    "burn_s": (None, 55.0, "s", "own choice: seconds on the hot griddle until the patty is burnt, 30 s after it is cooked"),
    "patience_s": (None, 600.0, "s", "own choice: how long the customer waits for the order. The job has no visible clock"),
    "order_items": (None, 4, "items", "own choice: a bun, a patty, and two toppings"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "food_burns": "food left on the hot griddle too long burns, and burnt food is ruined: there is only one patty, so the order fails",
    "raw_rejected": "the customer sends back a raw patty. Off: a raw patty is served like a cooked one",
    "exact_order": "the customer sends back an order that lacks an item of the ticket or has one that the ticket does not name",
    "customer_patience": "the customer leaves when the order is not served within patience_s",
    "stove_needs_switch": "the griddle is hot only while the stove is switched on. Off: it is always hot",
}
SCORED = ("placed_on_tray", "cooked", "served")   # the events that score one point each


class Game:
    def __init__(self, order, off=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.order = list(order)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.seconds, self.score = 0.0, 0
        self.over = self.completed = self.timed_out = False
        self.events = []
        self.reason = ""
        self.stove_on = False
        self.heat = {}                  # food: seconds it has spent on the hot griddle
        self.doneness = {"patty": "raw"}
        self.on_tray = set()            # what lies on the tray now
        self.scored_on_tray = set()     # items of the ticket that have scored their point for the tray
        self.holding = set()

    # --- the trace ---
    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it. A reviewer replays a trial from this."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def end(self, event, completed=False, timed_out=False, **facts):
        self.completed, self.timed_out, self.over = completed, timed_out, True
        self.reason = event
        self.tell(event, **facts)

    def hot(self):
        return self.stove_on or "stove_needs_switch" in self.off

    # --- what the detectors report ---
    def happen(self, event, **facts):
        if self.over:
            return
        food = facts.get("food")
        if event == "pressed" and facts.get("button") == "stove":
            self.stove_on = not self.stove_on
            self.tell(event, **facts)
            self.tell("stove_on" if self.stove_on else "stove_off")
            return
        if event == "pressed" and facts.get("button") == "bell":
            self.tell(event, **facts)
            self._judge()
            return
        if event == "picked_up":
            self.holding.add(food)
        elif event in ("put_down", "placed_on_tray", "placed_on_griddle", "dropped"):
            self.holding.discard(food)
        if event == "placed_on_tray":
            self.on_tray.add(food)
            if food in self.order and food not in self.scored_on_tray:
                self.scored_on_tray.add(food)
                self.score += 1
        elif event == "taken_off_tray":
            self.on_tray.discard(food)
        self.tell(event, **facts)

    def _judge(self):
        """The customer looks at the tray when the bell rings."""
        missing = [f for f in self.order if f not in self.on_tray]
        extra = sorted(f for f in self.on_tray if f not in self.order)
        patty = self.doneness["patty"] if "patty" in self.on_tray else None
        wrong = []
        if (missing or extra) and "exact_order" not in self.off:
            wrong.append(f"missing {missing}, not ordered {extra}")
        if patty == "burnt":
            wrong.append("the patty is burnt")
        if patty == "raw":
            if "raw_rejected" in self.off:
                self.tell("served_raw", rule_off="raw_rejected")
            else:
                wrong.append("the patty is raw")
        if wrong:
            self.end("order_rejected", why="; ".join(wrong))
        else:
            self.score += 1
            self.tell("served", tray=sorted(self.on_tray))
            self.end("order_accepted", completed=True)

    def tick(self, dt, on_griddle=()):
        """Call once per step, before the events of the step, with the food that lay on the griddle during it."""
        if self.over:
            return
        self.seconds += dt
        if self.hot():
            for food in on_griddle:
                self.heat[food] = self.heat.get(food, 0.0) + dt
                if food != "patty":
                    continue
                h = self.heat[food]
                if self.doneness["patty"] == "raw" and h >= self.number["cook_s"] - 1e-9:
                    self.doneness["patty"] = "cooked"
                    self.score += 1
                    self.tell("cooked", food="patty")
                elif self.doneness["patty"] == "cooked" and h >= self.number["burn_s"] - 1e-9:
                    if "food_burns" in self.off:
                        if "burn_skipped" not in {e["event"] for e in self.events}:
                            self.tell("burn_skipped", food="patty", rule_off="food_burns")
                    else:
                        self.doneness["patty"] = "burnt"
                        self.tell("burnt", food="patty")
                        self.end("patty_burnt", why="the only patty burnt on the griddle, so the order cannot be made")
                        return
        if self.seconds >= self.number["patience_s"] - 1e-9 and "customer_patience" not in self.off:
            self.end("customer_left", timed_out=True, why="the customer waited patience_s and left")
