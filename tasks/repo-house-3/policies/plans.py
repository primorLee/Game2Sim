"""The plans. Each one gets a game, see haul.env.Haul, and plays it to the end.

The first two drive the same robot with the same skills, and they handle things with the same care. They differ in one
decision: how far inside the edge of a platform they put things down.
"""

import math

import numpy as np

from haul.body import hand_down
from haul.hoarder import Hoarder
from haul.house import PLATFORM
from haul.player import Final, Player
from haul.shapes import Box, gaps
from haul.tours import best_order
from haul.turns import Pose


def nothing(env):
    """Stands still for a minute. It shows how to connect a policy of your own."""
    env.body.wait(60.0)


def well_inside(env):
    """Wins: it carries things to the docks by hand and puts each one down with all of it inside the edge."""
    ByHand(env).play()


def just_across(env):
    """Loses: the same script, which puts a thing down as soon as its middle is inside. The dock counts it then, and the press crushes it."""
    JustAcross(env).play()


def one_dock(env):
    """The shortcut: one full cart goes to the nearest dock, and nothing to the others."""
    Hoarder(env, docks=1).play()


class ByHand(Player):
    """Leaves the cart in the truck. A walk with something in the hand is shorter than one with the cart."""

    def play(self):
        self.begin()
        self._share_out()
        rooms = {row: self._room(row) for rows in self._shares.values() for row in rows}
        for number in best_order(self.env.cell, self._shares, rooms, self.env.house.exits, (0, -1), self._far):
            self.serve(number)
        self.leave()

    def serve(self, number):
        """Bring a dock its share, then have the press take it. What it has crushed it replaces."""
        tried: set[int] = set()
        for _ in range(4):
            self.fill(number, tried)
            self.say("goes to the button")
            self.press(number)
            self.say("waits for the press")
            for _ in range(120):
                if self.env.game.stages[number] == "done":
                    self.body.wait(0.5)
                    return
                self.body.wait(0.1)
            self.say("sees that the dock has not enough")
        raise Final("the press does not take it")

    def fill(self, number, tried):
        """Put things onto the platform until they are worth enough. What leans over the edge itself is not counted: the dock
        sees it come and go."""
        game = self.env.game
        while (lack := game.goal - float(game.worth[game.on_platform(number, inside=0.005)].sum())) > 0:
            mine = [row for row in self._shares[number] if row not in tried and game.there[row]]
            if not mine:  # something went wrong, so it takes what the other docks do not need
                taken = {row for other, rows in self._shares.items() if other != number for row in rows if game.stages[other] != "done"}
                mine = [row for row in self._to_have() if row not in tried | taken and not any(game.on_platform(k)[row] for k in range(len(game.stages)))]
                mine = sorted(mine, key=lambda row: (game.worth[row] < lack, game.worth[row]))[:1]
            if not mine:
                raise Final("nothing is left that it can take")
            row = min(mine, key=lambda row: self._far(self.env.cell, self._room(row)))
            tried.add(row)
            if not self.bring(row, number):
                self.say(f"gives up on the {self.name(row)}")
                self.free_hand()

    def bring(self, row, number):
        """Carry a thing onto a platform. Returns whether the dock counts it."""
        env, body, kind = self.env, self.body, self.env.house.valuables[row].kind
        if not self.fetch(row):
            return False
        self.say(f"carries the {kind.name} to dock {number + 1}")
        middle = env.house.rooms[env.house.exits[number]].middle
        far = self.far_out(kind)
        aside = np.linspace(-1, 1, 9) * (PLATFORM - kind.reach - 0.10)
        spots = middle + np.array([p for s in (far, -far) for t in aside for p in ((t, s), (s, t))])
        free = gaps(spots, self._others(row)) > kind.reach + 0.05
        high = float(env.thing(row).points_into(env.world.sim.robot.grip().at)[2])
        off = [Box((PLATFORM, PLATFORM, 1.0), (*middle, 1.0))]  # its base stays clear of the press
        for x, y in sorted(spots[free].tolist(), key=lambda p: math.dist(p, env.robot[:2])):
            stand = self._stand((x, y, high), lambda far: [hand_down((far, 0, high + up), 0.0) for up in (0.20, 0.0)], keep_off=off)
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
        return bool(env.game.on_platform(number)[row])

    def far_out(self, kind):
        """How far from the middle of the platform it puts a thing down. All of it is inside then, with 6 cm to spare."""
        return PLATFORM - kind.reach - 0.06

    def leave(self):
        self.say("goes back to the truck")
        self.press(len(self.env.house.buttons) - 1)
        if self.env.game.outcome != "won":
            raise Final("the button in the truck does not answer")


class JustAcross(ByHand):
    def far_out(self, kind):
        """The middle of the thing is 2.5 cm inside."""
        return PLATFORM - 0.025
