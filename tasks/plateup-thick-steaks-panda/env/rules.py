"""The rules of the game. Events go in, the state of the game comes out.

Nothing here knows about a robot, a scene, or a simulator. RULES.md says where each number comes from.
"""

SLOWER = 4  # own choice: one factor for all times of the game, because the robot is slower than the cook of the game
HOB = 0.75  # source: the starter hob cooks at this speed
WIKI = "source: wiki.plateupgame.com/"

# name: (number in the game, number here, unit, where it comes from)
NUMBERS = {
    "thinking": (2.5, 2.5 * SLOWER, "s", WIKI + "gameplay/Customers"),
    "order_patience": (200.0, 200.0 * SLOWER, "s", WIKI + "gameplay/Customers, one player"),
    "food_patience": (120.0, 120.0 * SLOWER, "s", WIKI + "gameplay/Customers, one player"),
    "delivery_patience": (23.1, 23.1 * SLOWER, "s", "measured in two recordings. " + WIKI + "gameplay/Customers: 20 s and 2.7 s for the delivery"),
    "rare": (10.0, 10.0 * SLOWER / HOB, "s on the hob", WIKI + "recipes/Steak and appliances/StarterHob"),
    "medium": (18.0, 18.0 * SLOWER / HOB, "s on the hob", "the same pages"),
    "well done": (26.0, 26.0 * SLOWER / HOB, "s on the hob", "the same pages"),
    "burnt": (34.0, 34.0 * SLOWER / HOB, "s on the hob", "the same pages"),
    "washing": (2.66, 2.66 * SLOWER, "s of scrubbing", WIKI + "appliances/StarterSink, its speed of 0.75 is in the number"),
    "price": (5, 5, "coins for a steak", WIKI + "recipes/Steak"),
    "hobs": (2, 2, "hobs", WIKI + "recipes/Steak, given on day 1"),
    "dirty dishes": (None, 2, "of the four dishes", "own choice: they are left from guests who sat here before"),
    "tables": (None, 2, "tables of two guests", "own choice: both are taken at once"),
}
# rules that can be switched off for the second check, each with one line on what it does
RULES = {
    "delivery patience": "after its first dish, a table waits only a short time for the rest",
    "order patience": "a table waits a limited time for somebody to take its order",
    "food patience": "a table waits a limited time for its first dish",
    "right dish": "a guest takes only a steak that is done as ordered",
    "clean dish": "a guest takes nothing out of a dirty dish",
}
STAGES = ("rare", "medium", "well done", "burnt")


class Game:
    """`orders` holds one tuple for each table, such as ("medium", "well done")."""

    def __init__(self, orders, off=(), dirty=()):
        unknown = set(off) - set(RULES)
        if unknown:
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}")
        self.off = set(off)
        self.number = {name: here for name, (_, here, _, _) in NUMBERS.items()}
        self.orders = [list(order) for order in orders]
        self.waiting = [list(order) for order in orders]  # dishes that are still to come
        self.phase = ["thinking"] * len(orders)  # then order, food, delivery, done
        self.left = [self.number["thinking"]] * len(orders)  # seconds of the phase that remain
        self.cooked, self.hot = {}, set()  # steak: seconds on a hob so far, and the steaks on a hob now
        self.eaten = set()  # steaks that a guest has taken
        self.dirty, self.scrubbed, self.scrubbing = set(dirty), {}, set()  # dishes, the seconds that each was scrubbed, and those under the brush now
        self.used = set()  # dishes from which a guest has eaten. Nobody eats from them again in this round
        self.washed = 0
        self.seconds, self.score, self.orders_taken, self.dishes = 0.0, 0, 0, 0
        self.over = self.completed = self.timed_out = False
        self.events = []

    def done(self, steak):
        """How far a steak is cooked, as its color shows."""
        stage = "raw"
        for name in STAGES:
            if self.cooked.get(steak, 0.0) >= self.number[name] - 1e-6:
                stage = name
        return stage

    def seen(self, table):
        """What the game shows over a table: the phase, the patience that is left from 1 to 0, and the order once it is taken."""
        phase = self.phase[table]
        full = self.number["thinking" if phase == "thinking" else f"{phase}_patience"] if phase != "done" else 1.0
        return {"phase": phase, "patience": max(0.0, self.left[table] / full) if phase != "done" else 1.0,
                "waiting_for": list(self.waiting[table]) if phase in ("food", "delivery") else []}

    def tell(self, event, **facts):
        """Every event goes into the trace, with the score after it."""
        self.events.append({"t": round(self.seconds, 3), "event": event, **facts, "score": self.score})

    def happen(self, event, **facts):
        """The detectors call this: order taken, on hob, off hob, scrubbing, scrubbing stopped, served. `served` is a plate with a steak that stands on a table."""
        if self.over:
            return
        if event == "order taken":
            table = facts["table"]
            if self.phase[table] != "order":
                return
            self.phase[table], self.left[table] = "food", self.number["food_patience"]
            self.orders_taken += 1
            self.tell(event, **facts, order=list(self.orders[table]))
        elif event == "on hob":
            self.hot.add(facts["steak"])
            self.tell(event, **facts, done=self.done(facts["steak"]))
        elif event == "off hob":
            self.hot.discard(facts["steak"])
            self.tell(event, **facts, done=self.done(facts["steak"]))
        elif event == "scrubbing":
            if facts["dish"] in self.dirty:
                self.scrubbing.add(facts["dish"])
                self.tell(event, **facts)
        elif event == "scrubbing stopped":
            if facts["dish"] in self.scrubbing:
                self.scrubbing.discard(facts["dish"])
                self.tell(event, **facts)
        elif event == "served":
            self._serve(**facts)
        else:
            self.tell(event, **facts)

    def _serve(self, table, steak, dish=None):
        if steak in self.eaten:
            return
        done, wanted = self.done(steak), self.waiting[table]
        if self.phase[table] not in ("food", "delivery") or not wanted or done not in wanted and "right dish" not in self.off or dish in self.dirty | self.used and "clean dish" not in self.off:
            self.tell("not taken", table=table, steak=steak, done=done, dish=dish, dirty=dish in self.dirty | self.used)
            return
        wanted.remove(done if done in wanted else wanted[0])
        self.eaten.add(steak)
        if dish is not None:
            self.used.add(dish)
        self.dishes += 1
        if wanted:
            self.phase[table], self.left[table] = "delivery", self.number["delivery_patience"]
        else:
            self.phase[table] = "done"
            self.score += self.number["price"] * len(self.orders[table])
        self.tell("served", table=table, steak=steak, done=done, dish=dish)
        if set(self.phase) == {"done"}:
            self.over = self.completed = True
            self.tell("completed")

    def tick(self, dt):
        """Call once per step."""
        if self.over:
            return
        self.seconds += dt
        for steak in sorted(self.hot):
            before = self.done(steak)
            self.cooked[steak] = self.cooked.get(steak, 0.0) + dt
            if self.done(steak) != before:
                self.tell("cooked", steak=steak, done=self.done(steak))
        for dish in sorted(self.scrubbing):
            self.scrubbed[dish] = self.scrubbed.get(dish, 0.0) + dt
            if self.scrubbed[dish] >= self.number["washing"] - 1e-6:
                self.scrubbing.discard(dish)
                self.dirty.discard(dish)
                self.washed += 1
                self.tell("washed", dish=dish)
        for table, phase in enumerate(self.phase):
            if phase == "done" or f"{phase} patience" in self.off:
                continue
            self.left[table] -= dt
            if self.left[table] > 1e-6:
                continue
            if phase == "thinking":
                self.phase[table], self.left[table] = "order", self.number["order_patience"]
                self.tell("ready to order", table=table)
            else:
                self.over = self.timed_out = True
                self.tell("patience ran out", table=table, phase=phase, clock="of the game")
                return
