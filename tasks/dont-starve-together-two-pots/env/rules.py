"""Meal outcomes on a very small, closed pantry. No simulator imports."""

from collections import Counter

PANTRY = ("monster", "monster", "morsel") + ("berries",) * 5
# priority, cooking seconds, potential hunger on consumption
DISHES = {
    "Meatballs": (-1, 15.0, 62.5),
    "Monster Lasagna": (10, 10.0, 37.5),
    "Fist Full of Jam": (0, 10.0, 37.5),
}
NUMBERS = {
    "slots": (4, 4, "portions", "source: Crock Pot"),
    "monster": (2, 2, "monster value", "source: Monster Lasagna"),
    "goal": (None, 2, "Meatballs dishes", "own choice: two-pot order"),
    "watchdog": (None, 150.0, "s", "own choice: bound a stalled policy"),
}
for name, (priority, cook_s, hunger) in DISHES.items():
    NUMBERS[name + " priority"] = priority, priority, "rank", "source: " + name
    NUMBERS[name + " time"] = cook_s, cook_s, "s", "source: " + name
    NUMBERS[name + " food"] = hunger, hunger, "hunger", "source: " + name
RULES = {
    "watchdog": "Stop a stalled simulation after 150 seconds.",
    "monster_recipe": "Two monster portions qualify for the higher-priority recipe.",
    "four_slots": "Cooking requires all four portions to be present.",
}


def resolve(names, off=()):
    """Only combinations made from the declared pantry can be presented."""
    count = Counter(names)
    if count - Counter(PANTRY) or len(names) > 4:
        raise ValueError("ingredients outside the task pantry")
    if not names or (len(names) < 4 and "four_slots" not in off):
        return None
    possible = []
    if count["monster"] + count["morsel"]:
        possible.append("Meatballs")
    elif count["berries"]:
        possible.append("Fist Full of Jam")
    if count["monster"] >= 2 and "monster_recipe" not in off:
        possible.append("Monster Lasagna")
    return max(possible, key=lambda name: DISHES[name][0])


class Game:
    def __init__(self, stock, off=()):
        if Counter(stock) != Counter(PANTRY):
            raise ValueError("pantry mismatch")
        if set(off) - set(RULES):
            raise ValueError("unknown rule")
        self.stock, self.off = tuple(stock), set(off)
        self.seconds = self.score = 0.0
        self.over = self.completed = self.timed_out = False
        self.board, self.cooking, self.ready, self.events = {}, {}, {}, []

    def tell(self, event, **facts):
        self.events.append(dict(event=event, t=round(self.seconds, 3), score=self.score, **facts))

    def happen(self, event, **facts):
        if self.over:
            return
        if event in ("stir", "open_lid"):
            pot = facts["pot"]
            if not 0 <= pot < 2:
                raise ValueError("invalid pot")
            self.tell(event, **facts)
            return
        if event in ("placed", "removed"):
            cell, item = facts["cell"], facts["item"]
            if not 0 <= item < 8 or not 0 <= cell < 8:
                raise ValueError("bad portion or well")
            pot = cell // 4
            if event == "placed" and self.board.get(cell) == item:
                return
            if pot in self.cooking or pot in self.ready:
                # A committed batch may not be disassembled and the cups reused.
                self.over = True
                self.tell("batch_disturbed", pot=pot, **facts)
                return
            if event == "placed":
                if cell in self.board or item in self.board.values():
                    raise ValueError("occupied cell or duplicate portion")
                self.board[cell] = item
            else:
                if self.board.get(cell) != item:
                    raise ValueError("removal disagrees with current batch")
                del self.board[cell]
            self.tell(event, **facts, name=self.stock[item], pot=pot)
        elif event == "press":
            pot = facts["pot"]
            if pot not in (0, 1):
                raise ValueError("no such cooker")
            if pot in self.cooking or pot in self.ready:
                self.tell("busy_press", **facts)
                return
            ids = [self.board[k] for k in sorted(self.board) if k // 4 == pot]
            names = [self.stock[i] for i in ids]
            dish = resolve(names, self.off)
            if dish is None:
                self.tell("incomplete_start", **facts, portions=len(names))
                return
            self.cooking[pot] = (dish, self.seconds + DISHES[dish][1])
            self.tell("cooking", **facts, ingredients=names, units=ids, duration_s=DISHES[dish][1])
        else:
            raise ValueError(event)

    def tick(self, dt):
        if dt < 0:
            raise ValueError("time must advance")
        if self.over:
            return
        limit = float("inf") if "watchdog" in self.off else NUMBERS["watchdog"][1]
        end = min(self.seconds + dt, limit)
        for pot, (dish, due) in sorted(self.cooking.items(), key=lambda kv: kv[1][1]):
            if due > end + 1e-8:
                break
            self.seconds = due
            del self.cooking[pot]
            self.ready[pot] = dish
            self.score += DISHES[dish][2]
            self.tell("ready", pot=pot, dish=dish)
            if len(self.ready) == 2:
                self.over = True
                self.completed = all(x == "Meatballs" for x in self.ready.values())
                self.tell(
                    "order_complete" if self.completed else "wrong_dish",
                    meals=[self.ready[i] for i in (0, 1)],
                )
                return
        self.seconds = end
        if self.seconds >= limit - 1e-8:
            self.over = self.timed_out = True
            self.tell("simulation_watchdog")
