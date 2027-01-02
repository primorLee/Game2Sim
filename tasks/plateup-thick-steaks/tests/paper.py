"""A kitchen without a robot: every skill only takes time. It plays the plans by the rules alone."""

import random

from env.rules import NUMBERS, Game


def orders(seed):
    draw = random.Random(seed)
    return [tuple(draw.choice(("medium", "well done")) for _ in range(2)) for _ in range(NUMBERS["tables"][1])]


class Paper:
    hobs = NUMBERS["hobs"][1]

    def __init__(self, orders, off=(), hand=12.0, trip=25.0):
        self.game, self.hand, self.trip = Game(orders, off), hand, trip
        self.tables, self.on_hob = len(orders), []
        self.seen, self.done = self.game.seen, self.game.done

    @property
    def over(self):
        return self.game.over

    def wait(self, seconds):
        for _ in range(round(seconds / 0.1)):
            self.game.tick(0.1)

    def take_order(self, table):
        self.wait(self.trip / 2)
        self.game.happen("order taken", table=table)

    def cook(self, steak):
        self.wait(self.hand)
        self.on_hob.append(steak)
        self.game.happen("on hob", steak=steak)

    def plate(self, steak):
        if steak in self.on_hob:
            self.on_hob.remove(steak)
            self.game.happen("off hob", steak=steak)
        self.wait(self.hand)

    def serve(self, steak, table):
        self.wait(self.trip)
        self.game.happen("served", steak=steak, table=table)
