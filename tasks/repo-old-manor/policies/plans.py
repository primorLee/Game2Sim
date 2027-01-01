"""The plans. Each one gets a game, see haul.env.Haul, and plays it to the end.

All of them drive the same robot with the same skills, and they handle things with the same care. `all_the_way_in` and
`stop_at_the_count` differ in one decision: how far they push a big thing onto a platform.
"""

from haul.house import PLATFORM
from haul.places.manor_player import Player
from haul.player import Final, Stuck


def nothing(env):
    """Stands still for a minute. It shows how to connect a policy of your own."""
    env.body.wait(60.0)


def all_the_way_in(env):
    """Wins: it pushes each big thing on until all of it is inside the edge of the platform."""
    Player(env).play()


def stop_at_the_count(env):
    """Loses: the same script, which stops pushing as soon as the dock counts a thing. Its rear part is still outside then, and the press crushes it."""
    StopsAtTheCount(env).play()


def small_things_only(env):
    """The shortcut: whatever one hand can carry goes to the nearest dock, and the big things stay where they are."""
    SmallThingsOnly(env).play()


class StopsAtTheCount(Player):
    """Takes it for enough when the middle of a thing is over the platform. That is what the dock looks at."""

    def deep(self, kind):
        """The middle of the thing comes to stand 5 cm behind the front edge."""
        return 0.05 - PLATFORM

    def stands_well(self, row, number, spare=0.0):
        return bool(self.env.game.on_platform(number)[row])


class SmallThingsOnly(Player):
    DOCK = 0  # the one in the cellar

    def play(self):
        self.begin()
        while (row := self.nearest()) is not None:
            try:
                done = self.bring_by_hand(row, self.DOCK)
            except Final:
                raise
            except Stuck as trouble:
                self.say(f"fails with the {self.name(row)}: {trouble}")
                done = False
            if not done:
                self.gave_up.add(row)
                self.free_hand()
        self.finish(self.DOCK)
        self.say("goes back to the truck")
        self.press(len(self.env.house.buttons) - 1)
        raise Final("the button in the truck does not answer")

    def nearest(self):
        """The next small thing to take, or None when there is no more, or no more room for it."""
        env = self.env
        there, cellar = env.game.on_platform(self.DOCK), env.house.exits[self.DOCK]
        mine = [row for row in self._to_have() if self._kind(row).bar is None and not there[row] and len(self.spots_for(row, self.DOCK))]
        return min(mine, key=lambda row: self._far(self._room(row), cellar), default=None)
