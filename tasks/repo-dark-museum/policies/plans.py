"""The plans. Each one gets a game, see haul.env.Haul, and plays it to the end.

All of them drive the same robot with the same skills, and they handle things and mind the Listener with the same care.
`wait_for_the_gap` and `straight_through` differ in one decision: what to do about the laser beams.
`around_but_never_waits` stands between them.
"""

from haul.places.museum_player import Player
from haul.player import Final


def nothing(env):
    """Stands still for a minute. It shows how to connect a policy of your own."""
    env.body.wait(60.0)


def wait_for_the_gap(env):
    """Wins: it waits in front of beams until there is enough time to get through, and drives around those that stay lit."""
    Player(env).play()


def straight_through(env):
    """Loses: the same script, which now takes the beams for mere light and drives through them by the shortest way."""
    StraightThrough(env).play()


def one_dock(env):
    """The shortcut: enough for both docks goes into one cart, and all of it to the nearer dock."""
    OneDock(env).play()


def around_but_never_waits(env):
    """Between the plan that wins and the one that loses: it drives around the beams that stay lit, and never waits for the others."""
    AroundButNeverWaits(env).play()


class StraightThrough(Player):
    """Knows nothing of beams. All else is as in the plan that wins, also what it does about the Listener."""

    def __init__(self, env):
        super().__init__(env)
        self.lasers = []


class AroundButNeverWaits(Player):
    """Knows only the beams that never go out."""

    def __init__(self, env):
        super().__init__(env)
        self.lasers = [laser for laser in self.lasers if not laser.on]


class OneDock(Player):
    """Minds beams and the Listener as the plan that wins does."""

    tours = (
        (
            ((1, 0), (("cocktail", (1, 0)), ("gem burger", (1, 0)))),
            ((1, 1), (("cubic sculpture", (0, 1)),)),
            ((1, 2), (("gumball", (1, 2)), ("uranium mug", (0, 2)))),
        ),
        (),
    )

    def next_exit(self):
        return None if self.env.game.stages[0] == "done" else 0

    def _lacking(self):
        """As much as both docks want."""
        return 2 * self.env.game.goal * self._margin - self.env.game.cart_worth

    def plan(self, number):
        worth = self._to_have()
        rooms = []
        for cell, things in self.tours[number]:
            rows = [row for name, room in things if (row := self._row_of(name, room)) in worth]
            if rows:
                rooms.append((cell, rows))
        return rooms

    def leave(self):
        self.say("goes back to the truck")
        self.press(len(self.env.house.buttons) - 1)
        if self.env.game.outcome != "won":
            raise Final("the button in the truck does not answer")
