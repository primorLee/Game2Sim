"""The plans. Each one gets a game, see haul.env.Haul, and plays it to the end.

All of them drive the same robot with the same skills, and they handle things with the same care. `wait_until_it_rests`
and `reach_where_it_was` want the same goods for the same docks. They differ in one decision: where and when they close
the hand around something that moves by itself. `looks_but_never_waits` stands between them.
"""

from haul.places.academy_player import WEST, Player
from haul.player import Final


def nothing(env):
    """Stands still for a minute. It shows how to connect a policy of your own."""
    env.body.wait(60.0)


def wait_until_it_rests(env):
    """Wins: it knows the habits of each kind, goes to where a thing will rest next, and takes it while it is calm."""
    Player(env).play()


def reach_where_it_was(env):
    """Loses: the same script, but it never looks again. It closes its hand where each of these goods was when the game began."""
    WhereItWas(env).play()


def one_dock(env):
    """The shortcut: enough for both docks goes to the west dock, which is nearer, and nothing to the other."""
    OneDock(env).play()


def looks_but_never_waits(env):
    """Between the plan that wins and the one that loses: it looks where a thing is now, and never waits until it rests."""
    LooksButNeverWaits(env).play()


class WhereItWas(Player):
    """Does not wait, and does not look again at where a thing is now."""

    def __init__(self, env):
        super().__init__(env)
        self._was = {row: env.thing(row) for row in self._alive}

    def _goes_to(self, row):
        return self._was[row]

    def _closes_at(self, row, place):
        return self._hands(row, place)


class LooksButNeverWaits(Player):
    """Looks at the thing again before the hand closes, and does not ask when it will rest."""

    def _goes_to(self, row):
        return self.env.thing(row)

    def _closes_at(self, row, place):
        return self._hands(row, self.env.thing(row))


class OneDock(Player):
    """Brings one full cart, and then by hand what both docks still lack."""

    BY_HAND = "cube of knowledge", "poison chalice", "goblin head", "power crystal", "master potion"

    def play(self):
        game, goods = self.env.game, [thing.kind.name for thing in self.env.house.valuables]
        self.begin()
        self.take_cart()
        self.collect(WEST)
        self.push_onto_platform(WEST)
        self.let_go()
        for name in self.BY_HAND:
            if game.worth[game.on_platform(WEST)].sum() < 2 * game.goal and not self.carry_to(goods.index(name), WEST):
                self.say(f"gives up on the {name}")
                self.drop()
        self.say("goes to the button")
        self.press(WEST)
        self.say("waits for the press")
        self.body.wait(8.0)
        self.say("goes back to the truck")
        self.press(len(self.env.house.buttons) - 1)
        raise Final("the button in the truck does not answer")
