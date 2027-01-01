"""The plans. Each one gets a game, see haul.env.Haul, and plays it to the end.

All of them drive the same robot with the same skills and go the same ways. They differ in one decision: what the hand
does with a thing between its place and the cart.
"""

import numpy as np

from haul.hoarder import Hoarder
from haul.player import DROPS_AT, Player, Stuck
from haul.turns import Pose

FALL = 0.12  # metres


def nothing(env):
    """Stands still for a minute. It shows how to connect a policy of your own."""
    env.body.wait(60.0)


def straight_to_the_cart(env):
    """Wins: it holds each thing until it stands in the cart, which protects it from then on."""
    Player(env).play()


def let_it_fall(env):
    """Loses: the same script, which lets each thing fall onto the floor first, from 12 cm, and takes it up again from there."""
    LetsItFall(env).play()


def one_dock(env):
    """The shortcut: one full cart goes to the nearest dock, and nothing to the others."""
    Hoarder(env, docks=1).play()


class LetsItFall(Player):
    """Clears the furniture first. On the floor everything is in easy reach."""

    def _bring(self, row):
        try:
            if not self.fetch(row):
                return False
            self.let_fall(row)
            return bool(self.env.game.there[row]) and self.fetch(row) and self.stow(row)
        except Stuck as trouble:
            self.say(f"fails with the {self.name(row)}: {trouble}")
            return False

    def let_fall(self, row):
        """Turn to where there is room on the floor, lower the thing until it is FALL above it, and open the hand."""
        body = self.body
        self.say(f"lets the {self.name(row)} fall")
        body.go(*body.base[:2], self._free_floor(DROPS_AT), spin=self.manner.spin)
        hand, turn = body.aim().at, body.aim().turn
        low = hand[2] - float(self.env.thing(row).at[2]) + FALL
        for z, speed in ((hand[2], self.manner.arm), (low, self.manner.lift)):
            body.reach(Pose(np.array([DROPS_AT, 0.0, z]), turn), speed)
        body.open()
        body.reach(Pose(body.aim().at + (0, 0, 0.14), turn), self.manner.lift)
        body.carry()
        body.wait(0.5)
