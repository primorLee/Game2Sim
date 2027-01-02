"""A kitchen without a robot: every skill only takes time. It plays the plans by the rules alone."""

from env.rules import NUMBERS, Game

DISHES, DIRTY = 2 * NUMBERS["tables"][1], NUMBERS["dirty dishes"][1]


LONGEST_S = 3600.0  # no round by the rules alone takes longer, so a plan that is still busy then is caught in a loop


class Paper:
    hobs = NUMBERS["hobs"][1]

    def __init__(self, orders, off=(), hand=12.0, trip=25.0):
        self.game, self.hand, self.trip = Game(orders, off, dirty=range(DISHES - DIRTY, DISHES)), hand, trip
        self.tables, self.on_hob = len(orders), []
        self.unused, self.dish_of = list(range(DISHES)), {}
        self.seen, self.done = self.game.seen, self.game.done

    @property
    def over(self):
        return self.game.over

    @property
    def dirty(self):
        return sorted(self.game.dirty)

    def wash(self, dish):
        self.wait(self.hand / 2)
        self.game.happen("scrubbing", dish=dish)
        self.wait(NUMBERS["washing"][1] + 0.1)
        self.game.happen("scrubbing stopped", dish=dish)
        self.wait(self.hand / 2)

    def wait(self, seconds):
        if self.game.seconds > LONGEST_S:
            raise RuntimeError("the round does not end")
        for _ in range(round(seconds / 0.1)):
            self.game.tick(0.1)

    def take_order(self, table):
        self.wait(self.trip / 2)
        self.game.happen("order taken", table=table)

    def cook(self, steak):
        self.wait(self.hand)
        if steak in self.dish_of:
            self.unused.insert(0, self.dish_of.pop(steak))
        self.on_hob.append(steak)
        self.game.happen("on hob", steak=steak)

    def plate(self, steak):
        if steak in self.on_hob:
            self.on_hob.remove(steak)
            self.game.happen("off hob", steak=steak)
        clean = [dish for dish in self.unused if dish not in self.game.dirty | self.game.used]
        if not clean:
            raise RuntimeError("no clean dish is left")
        self.unused.remove(clean[0])
        self.dish_of[steak] = clean[0]
        self.wait(self.hand)

    def serve(self, steak, table):
        self.wait(self.trip)
        self.game.happen("served", steak=steak, table=table, dish=self.dish_of[steak])
