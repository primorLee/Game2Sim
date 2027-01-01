"""The plans. Each one gets a game, see haul.env.Haul, and plays it to the end.

All of them drive the same robot with the same skills, and they handle things with the same care. They differ in one
decision: what goes to which dock.
"""

from haul.hoarder import Hoarder
from haul.player import Player


def nothing(env):
    """Stands still for a minute. It shows how to connect a policy of your own."""
    env.body.wait(60.0)


def share_out(env):
    """Wins: it decides first what goes to which dock, so that each one gets enough and hardly more."""
    Player(env).play()


def fill_the_cart(env):
    """Loses: the same script, which always takes what is worth most, as much as the cart holds. Too little is left for the last docks."""
    Hoarder(env).play()


def one_dock(env):
    """The shortcut: one full cart goes to the nearest dock, and nothing to the others."""
    Hoarder(env, docks=1).play()
