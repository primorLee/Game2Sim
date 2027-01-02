"""The plans. Each one gets a game, see haul.env.Haul, and plays it to the end.

All of them drive the same robot with the same skills, and they handle things with the same care. They differ in one
decision: where the robot is when the press comes down.
"""

from haul.player import Final, Player, Stuck

SHORT = 0.08  # m; so far before the middle of the platform the cart stops. Whoever holds on to it is still under the press there


def nothing(env):
    """Stands still for a minute. It shows how to connect a policy of your own."""
    env.body.wait(60.0)


def step_back(env):
    """Wins: it opens the dock, fills the cart, pushes it onto the platform, lets go at once, and backs away."""
    Opener(env).play()


def hold_on(env):
    """Loses: the same script, which keeps its hand on the cart until the press has come down."""
    HoldsOn(env).play()


def skip_the_dock(env):
    """The shortcut: it fills the cart and goes back to the truck. No press takes anything."""
    SkipsTheDock(env).play()


class Opener(Player):
    """Opens the dock before it fills the cart, as one does in R.E.P.O. So the press starts by itself when the goods arrive."""

    def begin(self):
        super().begin()
        self.say("goes to open the dock")
        self.press(0)

    def deliver(self, number):
        self.push_onto_platform(number, short=SHORT)
        self.get_clear()
        self.say("waits for the press")
        for _ in range(120):
            if self.env.game.stages[number] == "done":
                break
            self.body.wait(0.1)
        else:
            raise Stuck("the press does not come")
        self.body.wait(0.5)
        self.let_go()

    def get_clear(self):
        """The dock has counted the goods while the cart was still rolling. So only some two seconds are left."""
        self.let_go()


class HoldsOn(Opener):
    def get_clear(self):
        pass


class SkipsTheDock(Player):
    def deliver(self, number):
        self.push_to((0, 0))  # the hall, beside the truck
        self.let_go()
        self.say("goes back to the truck")
        self.press(len(self.env.house.buttons) - 1)
        raise Final("the button in the truck does not answer")
