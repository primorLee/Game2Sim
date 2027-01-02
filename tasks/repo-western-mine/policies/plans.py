"""The plans. Each one gets a game, see haul.env.Haul, and plays it to the end.

The first two drive the same robot with the same skills, and they handle things with the same care. They differ in one
decision: whether they look out for the horse when they go through its tunnel.
"""

import math

import numpy as np

from haul.body import hand_down
from haul.house import PLATFORM
from haul.places.mine_player import CARTS, Player
from haul.player import Final
from haul.shapes import gaps
from haul.turns import Pose


def nothing(env):
    """Stands still for a minute. It shows how to connect a policy of your own."""
    env.body.wait(60.0)


def hide_and_cross(env):
    """Wins: it hides in doorways and niches, and goes on when the horse is dazed or too far away to get there in time."""
    Player(env).play()


def never_look(env):
    """Loses: the same script, which drives through the tunnel as if there were no horse."""
    Heedless(env).play()


def one_dock(env):
    """The shortcut: enough for both docks goes to the near one, and nobody has to enter the tunnel."""
    OneDock(env).play()


class Heedless(Player):
    """Plays as if there were no horse."""

    def _is_free(self, way, more):
        return True

    def _watched(self, way, flees):
        return way


class OneDock(Player):
    """Leaves the cart and the wagon alone, and carries what is worth most to the near dock by hand."""

    def play(self):
        self.begin()
        self._by_hand = True  # so it takes the ore at the wagon, too
        game = self.env.game
        while (lacks := 2 * game.goal - float(game.worth[game.on_platform(CARTS)].sum())) > 0:
            worth = self._to_have()
            if not worth:
                break
            row = min(worth, key=lambda row: (worth[row] < lacks, math.copysign(worth[row], worth[row] - lacks)))
            if not self._carry(row):
                self.gave_up.add(row)
                self.say(f"gives up on the {self.name(row)}")
                self.free_hand()
        self.say("goes to the button")
        self.press(CARTS)
        self._hope(lambda: game.stages[CARTS] == "done", "waits for the press", 15)
        self.say("goes back to the truck")
        self.press(len(self.env.house.buttons) - 1)
        if game.outcome != "won":
            raise Final("the button in the truck does not answer")

    def _carry(self, row):
        """Bring a thing onto the platform. Returns whether the dock counts it."""
        env, body, kind = self.env, self.body, self.env.house.valuables[row].kind
        if not self.fetch(row):
            return False
        self.say(f"carries the {kind.name} to the dock")
        middle = env.house.rooms[env.house.exits[CARTS]].middle
        far, aside = PLATFORM - kind.reach - 0.06, np.linspace(-1, 1, 9) * (PLATFORM - kind.reach - 0.10)
        spots = middle + np.array([p for s in (far, -far) for t in aside for p in ((t, s), (s, t))])
        free = gaps(spots, self._others(row)) > kind.reach + 0.05
        high = float(env.thing(row).points_into(env.world.sim.robot.grip().at)[2])
        for x, y in sorted(spots[free].tolist(), key=lambda p: math.dist(p, env.robot[:2])):
            stand = self._stand((x, y, high), lambda far: [hand_down((far, 0, high + up), 0.0) for up in (0.20, 0.0)])
            if stand is not None:
                break
        else:
            self.say("finds no room on the platform")
            return False
        self.travel(stand)
        if env.held != row:
            self.say(f"has lost the {kind.name} on the way")
            return False
        self.say(f"puts the {kind.name} onto the platform")
        turn = body.aim().turn
        # The fingers do not hold a thing exactly in its middle, and that is what the dock looks at
        held = env.thing(row).points_out((0, 0, kind.height / 2))[:2] - env.world.sim.robot.grip().at[:2]
        at = body.seen_from_base(Pose(np.array([x - held[0], y - held[1], high]), np.eye(3))).at
        body.reach(Pose(at + (0, 0, 0.20), turn), self.manner.arm)
        body.reach(Pose(at - (0, 0, 0.01), turn), self.manner.lower, feel=self.manner.feel)
        body.open()
        body.reach(Pose(body.aim().at + (0, 0, 0.20), turn), self.manner.lift)
        body.drive(ahead=-0.20, speed=0.4)
        body.carry()
        return bool(env.game.on_platform(CARTS)[row])
