"""A player that fills its cart with what is worth most before it goes to a dock. Plans that should not win are made of it."""

from __future__ import annotations

import numpy as np

from haul.player import CAREFUL, Final, NotEnough, Player
from haul.tours import quickest

HOLDS = 6  # so many things go into the cart, if they are not too big


class Hoarder(Player):
    """Always takes the things that are worth most, as many as the cart holds. `docks` says how many docks it
    serves before it goes back to the truck. If that is None, all of them."""

    def __init__(self, env, manner=CAREFUL, docks: int | None = None):
        super().__init__(env, manner)
        self._docks = docks or len(env.house.exits)

    def next_exit(self) -> int | None:
        """The nearest one that is not done."""
        left, served = self._exits_left(), self.env.game.stages.count("done")
        if not left or served >= self._docks:
            return None
        here = self.env.cell or (0, -1)
        return min(left, key=lambda number: (self._far(here, self.env.house.exits[number]), number))

    def collect(self, number: int) -> None:
        env, full = self.env, False
        wants = env.game.wants(number)
        while env.game.cart_worth < wants or not full and wants > 0:
            room = HOLDS - int(env.game.in_cart.sum())
            worth = self._to_have()
            best = dict(sorted(worth.items(), key=lambda pair: -pair[1])[: max(room, 1)])
            if room <= 0 or not best:
                break
            tour = quickest(env.cell, env.house.exits[number], best, {row: self._room(row) for row in best}, sum(best.values()) - 1.0, self._far)
            for cell, rows in tour:
                self.push_to(cell)
                self.let_go()
                for row in rows:
                    self.check_cart()
                    if not self._bring(row):
                        self.gave_up.add(row)
                        self.say(f"gives up on the {self.name(row)}")
                        self.drop()
                        full = True
                self.take_cart()
        if env.game.cart_worth < wants:
            raise NotEnough("not enough in the cart")

    def leave(self) -> None:
        self.say("goes back to the truck")
        self.press(len(self.env.house.buttons) - 1)
        if self.env.game.outcome != "won":
            raise Final("the button in the truck does not answer")
