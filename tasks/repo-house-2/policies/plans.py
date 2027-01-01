"""The plans. Each one gets a game, see haul.env.Haul, and plays it to the end.

All of them drive the same robot with the same skills, and they handle things with the same care. They differ in one
decision: when to press the buttons of the two docks.
"""

from haul.hoarder import Hoarder
from haul.player import Final, Player
from haul.tours import best_order


def nothing(env):
    """Stands still for a minute. It shows how to connect a policy of your own."""
    env.body.wait(60.0)


def one_by_one(env):
    """Wins: it brings a dock what it wants, presses the button there, and waits for the press. Then it does the same at the other one."""
    Player(env).play()


def both_at_once(env):
    """Loses: the same script, which presses both buttons first and then only brings the goods. The second button does nothing."""
    BothAtOnce(env).play()


def one_dock(env):
    """The shortcut: one full cart goes to the nearer dock, and nothing to the other one."""
    Hoarder(env, docks=1).play()


class BothAtOnce(Player):
    """Presses the buttons in the order in which it is going to serve the docks, and takes both docks for open."""

    def begin(self):
        super().begin()
        self._share_out()
        rooms = {row: self._room(row) for rows in self._shares.values() for row in rows}
        self._still = best_order(self.env.cell, self._shares, rooms, self.env.house.exits, (0, -1), self._far)
        for number in self._still:
            self.say(f"goes to open dock {number + 1}")
            self.press(number)

    def next_exit(self):
        return self._still[0] if self._still else None

    def deliver(self, number):
        self.push_onto_platform(number, short=0.2)  # the press may come at once, and here it does not reach the robot
        self.let_go()
        self.say("waits for the press")
        for _ in range(120):
            if self.env.game.stages[number] == "done":
                break
            self.body.wait(0.1)
        self.body.wait(0.5)
        self._still.remove(number)

    def leave(self):
        self.say("goes back to the truck")
        self.press(len(self.env.house.buttons) - 1)
        if self.env.game.outcome != "won":
            raise Final("the button in the truck does not answer")
