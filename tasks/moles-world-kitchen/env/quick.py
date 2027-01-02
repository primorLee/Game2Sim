"""The same plans, skills and rules without the physics, to look at many layouts in seconds. Needs no simulator.

Every motion has a fixed length, so the clock is nearly the one of the simulation. It knows nothing of slips or bumps:
whatever is chosen with it is then played in the simulator.
"""

from env.layout import DT, layout
from env.rules import Game
from env.skills import Over, Skills


class Quick(Skills):
    def __init__(self, seed, off=()):
        self.lay = layout(seed)
        self.game = Game(self.lay["dishes"], off)
        self.ready()
        self.on_stove = [None] * self.n  # the stove on which each pot stands
        self.hand = None  # the pot in the hand
        self.wait(0.5)

    def step(self):
        self.game.tick(DT)
        if self.game.over:
            raise Over

    def nearest(self, x):
        return min(range(len(self.lay["stoves"])), key=lambda s: abs(self.lay["stoves"][s] - x))

    def grip(self, close):
        """A pot is lifted right after the gripper has closed, and has been let go of once it is open."""
        super().grip(close)
        x, s = self.x(), self.nearest(self.x())
        if close:
            if abs(self.lay["stoves"][s] - x) < .03 and s in self.on_stove:
                self.hand = self.on_stove.index(s)
                self.on_stove[self.hand] = None
                self.game.happen("taken", self.hand)
            else:
                self.hand = min(range(self.n), key=lambda i: abs(self.lay["rack"][i] - x))
        elif self.ref["yaw"] > 0:
            self.on_stove[self.hand] = s

    def set_down(self, x, back=False):
        super().set_down(x, back)
        if back:
            self.game.happen("served", self.hand)
            self.step()

    def slid(self):
        self.game.opened_fridge()

    def push(self):
        s = self.nearest(self.x())
        if s in self.on_stove:
            self.game.happen("started", self.on_stove.index(s))
        super().push()


def play(plan, seed, off=()):
    """Plays one round by calculation, and returns its Game."""
    world = Quick(seed, off)
    try:
        plan(world)
    except Over:
        pass
    return world.game
