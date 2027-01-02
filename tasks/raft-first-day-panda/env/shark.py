"""Where the shark swims. It follows from the game alone: slow circles around the raft, and a bite into the edge of a foundation."""

import math

from env.scene import CIRCLE, TILE, corner

SLOW, FAST = 0.6, 1.3  # m/s
TURN = 1.5  # rad/s
COMES_S = 15.0  # so long before a bite it turns to the foundation that it has chosen
NOSE = 0.78  # m, from its middle to the edge of the foundation while it bites


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


class Shark:
    """`x`, `y`, and `heading` are in the drawing of the raft. `biting` says whether it has its teeth in the wood, and `shake` is how far its head is turned aside then."""

    def __init__(self, plan):
        self.plan = plan
        self.x, self.y, self.heading, self.speed = CIRCLE, 0.0, math.pi / 2, SLOW
        self.biting, self.shake = False, 0.0

    def goal(self, game):
        """The foundation that it swims to, or None."""
        return game.bitten or (game.prey() if game.attack_at - game.seconds < COMES_S else None)

    def step(self, dt, game):
        tile, (x, y) = self.goal(game), (self.x, self.y)
        here, fast, self.biting = math.atan2(y, x), SLOW, False
        if tile is None:
            there = here + 0.5
            px, py = CIRCLE * math.cos(there), CIRCLE * math.sin(there)
        else:
            sx, sy = corner(self.plan, tile)
            px, py, fast = sx * TILE / 2, sy * (TILE + NOSE), FAST
            ahead = (math.atan2(py, px) - here) % (2 * math.pi)
            if 0.25 < ahead < 2 * math.pi - 0.25:  # around the raft first, the way it swims, unless the other way is much shorter
                there = here + (0.5 if ahead < 1.2 * math.pi else -0.5)
                px, py = CIRCLE * math.cos(there), CIRCLE * math.sin(there)
            else:
                fast = min(FAST, 1.5 * math.hypot(px - x, py - y))
        far = math.hypot(px - x, py - y)
        close = tile is not None and far < 0.15
        aim = -sy * math.pi / 2 if close else math.atan2(py - y, px - x)
        off = wrap(aim - self.heading)
        self.heading = wrap(self.heading + max(-TURN * dt, min(TURN * dt, 4 * off * dt)))
        wanted = 0.0 if close else fast * max(0.0, math.cos(off)) ** 2
        self.speed += max(-2 * dt, min(2 * dt, wanted - self.speed))
        self.x, self.y = x + self.speed * math.cos(self.heading) * dt, y + self.speed * math.sin(self.heading) * dt
        self.biting = bool(game.bitten) and math.hypot(px - x, py - y) < 0.3 and abs(off) < 0.3
        self.shake = 0.14 * math.sin(2 * math.pi * 2.2 * game.seconds) if self.biting else 0.9 * self.shake
