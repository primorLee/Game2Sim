"""Two successive recipes. Water history and can identity survive each controller action."""

from env.layout import PARTS

NUMBERS = {"cook_s": 1.2, "watchdog_s": 180.0, "batch_capacity": 1, "required_items": 2}
RULES = {
    "consume_water": "Cooking empties the pot",
    "containment": "Ingredients must be released and supported inside the pot",
}


class Game:
    def __init__(self, rules_off=()):
        self.off = set(rules_off)
        if self.off - set(RULES):
            raise ValueError("Unknown rule")
        self.seconds = 0.0
        self.cup = False
        self.fill_until = -1.0
        self.water = False
        self.batch = 0
        self.recovered = False
        self.pending = ()
        self.hover_start = None
        self.since = 0.0
        self.marks = set()
        self.events = []
        self.reason = ""
        self.pour_until = -1.0
        self.completed = self.timed_out = self.over = False
        self.pot_selected = self.heat_on = False
        self.happen("reset")

    @property
    def score(self):
        return len(self.marks)

    def happen(self, event, **fields):
        self.events.append(
            dict(t=self.seconds, event=event, score=self.score, **fields)
        )

    def mark(self, name):
        if name not in self.marks:
            self.marks.add(name)
            self.happen(name)

    def finish(self, reason, success=False):
        if self.over:
            return
        if (
            not success
            and self.hover_start is not None
            and self.seconds - self.hover_start >= NUMBERS["cook_s"]
        ):
            self.happen("hover_only")
        self.over = True
        self.completed = success
        self.reason = reason
        self.happen("success" if success else "failure", reason=reason)

    def view(self):
        return [
            int(self.water),
            self.batch,
            int(self.seconds < self.pour_until),
            int(bool(self.pending)),
            int(self.pot_selected),
            int(self.heat_on),
            int(self.cup),
            int(self.seconds < self.fill_until),
            round(self.seconds * 100),
            int(self.recovered),
            int(3 in self.pending),
            int(self.completed),
            round(100 * min(1, (self.seconds - self.since) / NUMBERS["cook_s"]))
            if self.pending
            else 0,
        ]

    def tick(
        self,
        seconds,
        inside,
        raised,
        on_plate,
        overhead,
        pour,
        pot_selected,
        heat_on,
        *,
        tap=False,
    ):
        if self.over:
            return
        self.seconds = round(seconds, 6)
        if self.pot_selected != pot_selected:
            self.pot_selected = pot_selected
            self.happen("pot_selected" if pot_selected else "pot_selected_off")
        if self.heat_on != heat_on:
            self.heat_on = heat_on
            self.happen("heat_on" if heat_on else "heat_on_lost")
        if seconds >= NUMBERS["watchdog_s"]:
            self.timed_out = True
            self.finish("watchdog")
            return
        if tap and self.pot_selected:
            self.fill_until = self.seconds + 0.65
            self.cup = True
            self.happen("pitcher_filled")
        if pour and self.cup and self.pot_selected:
            self.cup = False
            if pour == "spilled":
                self.happen("spill")
                return
            self.pour_until = self.seconds + 0.75
            self.happen("dispense", already_full=self.water)
            if not self.water:
                self.mark("refill" if self.batch else "initial_fill")
            self.water = True
        if self.batch and raised and not self.recovered:
            self.recovered = True
            self.mark("can_removed")
        if self.batch and on_plate:
            self.mark("can_staged")
        # A sustained hover at the end of an attempted recipe is logged on handoff.
        if self.recovered and overhead and 3 not in inside and inside:
            if self.hover_start is None:
                self.hover_start = self.seconds
        else:
            self.hover_start = None
        contents = set(inside)
        if self.batch and self.recovered and overhead and "containment" in self.off:
            contents.add(3)
        if self.batch and not self.recovered:
            contents.discard(3)
        for i in sorted(contents):
            self.mark("pot_" + PARTS[i])
        recipe = (
            tuple(sorted(contents))
            if self.heat_on
            and self.pot_selected
            and self.water
            and (
                len(contents) >= 2 or (self.batch and self.recovered and 3 in contents)
            )
            else ()
        )
        if recipe != self.pending:
            self.pending = recipe
            self.since = self.seconds
            if recipe:
                self.happen("heating", foods=[PARTS[i] for i in recipe])
        if not recipe or round(self.seconds - self.since, 6) < NUMBERS["cook_s"]:
            return
        self.pending = ()
        self.water = "consume_water" in self.off
        self.batch += 1
        if self.batch == 1:
            self.mark("soup_made")
            return recipe, 3
        if 3 not in recipe:
            self.finish("second batch lacks the first can")
            return
        self.mark("nested_soup_made")
        self.finish("soup made with the first can", True)
        return recipe, 4
