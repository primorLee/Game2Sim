"""The raft without physics: a robot that only needs time for each skill, for playing the plans by the rules alone.

    python -m env.flat protect 0          one day, with its events
    python -m env.flat protect 0-199      how many of them end at the sunset
    python -m env.flat protect 0-199 1.2  the same with a robot that needs 1.2 times as long for everything

It has the skills of env/robot.py, and the same plans run on both. The water is the real one of env/water.py, with a cup that jumps.
"""

import math
import sys

from env.detect import to_water
from env.rules import TILES, Game
from env.scene import BENCH_X, BENCH_Y, CUP_H, HAMMER_Y, HOOK_X, HOOK_Y, SEA, TABLE, TILE, TRAY_Y, CANTEEN_Y, DISH_Y, BARREL_X, GRILL, PURIFIER, STAND_X, at, corner, layout, slot
from env.trial import drifts, hole
from env.water import Water, places

STEP_S, SPEED = 0.1, 0.5  # s, and m/s on the way from one place of work to the next
# s for each skill, without the way there, measured with the robot of env/robot.py
SECONDS = {"take_cup": 3.0, "scoop": 7.5, "pour": 6.5, "set_cup": 3.5, "take_plate": 3.0, "lay_plate": 3.0, "take_hammer": 3.5, "nail": 11.0, "put_hammer": 3.5,
           "take_hook": 3.0, "catch_barrel": 8.0, "put_hook": 3.0, "take_potato": 4.0, "grill_potato": 2.5, "lift_potato": 2.5, "serve_potato": 2.5, "let_go": 1.5, "leave": 1.0}
REACH = 0.25  # m, how far from the hook the barrel may be when the pull begins
ARM = 0.72  # m, from the middle of the base to what it works at


class Flat:
    """The same skills as the robot, in the drawing of the raft."""

    def __init__(self, plan, game, pace=1.0):
        self.plan, self.game, self.pace = plan, game, pace
        self.at, self.holding, self.driving = plan["robot"][:2], None, False
        side = plan["bench"]
        self.spots = {"stand": (PURIFIER[0] + STAND_X - ARM, PURIFIER[1] - 0.2), "sea": (0.6, 1.1), "basin": (PURIFIER[0] - ARM, PURIFIER[1] - 0.2), "bench": (BENCH_X + ARM, 1.1 * side), "hammer": (BENCH_X + ARM, HAMMER_Y * side),
                      "hook": (HOOK_X - 0.6, HOOK_Y), "grill": (GRILL[0] - ARM, GRILL[1] + 0.2), **{name: (TABLE[0] - ARM, TABLE[1] + y) for name, y in (("canteen", CANTEEN_Y), ("dish", DISH_Y), ("tray", TRAY_Y))}}
        self._cup = self._stand = (*at(plan, PURIFIER[0] + STAND_X, PURIFIER[1]), 0.30)
        self._tilted = False

    def pose(self):
        return (*self.at, 0.0)

    def place(self):
        """The foundation that it is on."""
        return next(tile for tile in TILES if all(a * b >= 0 for a, b in zip(corner(self.plan, tile), self.at)))

    def cup(self):
        """The middle of its bottom and of its mouth."""
        x, y, z = self._cup
        return (x, y, z), (x, y, z - CUP_H if self._tilted else z + CUP_H)

    def _pass(self, seconds):
        for _ in range(max(1, math.ceil(seconds / STEP_S - 1e-9))):
            yield

    def _do(self, skill, spot):
        """Drives there and works. The way takes longer with a slow robot too."""
        x, y = corner(self.plan, "purifier")
        if "purifier" in self.game.lost and spot[1] * y > -0.35 and spot[0] * x > 0:
            spot = (spot[0], -0.35 * y)  # it reaches aside, to stay away from the water
        start, way = self.at, math.dist(self.at, spot)
        steps = math.ceil(way / SPEED * self.pace / STEP_S)
        self.driving = True  # it finds its way around open water, so a straight line over it is no fall
        for step in range(1, steps + 1):
            self.at = tuple(a + (b - a) * step / steps for a, b in zip(start, spot))
            yield
        self.driving = False
        yield from self._pass(SECONDS[skill] * self.pace)

    def wait(self, seconds):
        yield from self._pass(seconds)

    def leave(self, tile):
        x, y = corner(self.plan, tile)
        if self.at[0] * x > -0.3 and self.at[1] * y > -0.3:
            yield from self._do("leave", min(((-0.4 * x, 0.6 * y), (0.6 * x, -0.4 * y)), key=lambda spot: (any(corner(self.plan, lost)[0] * spot[0] > 0 and corner(self.plan, lost)[1] * spot[1] > 0 for lost in self.game.lost), math.dist(self.at, spot))))

    def let_go(self):
        yield from self._pass(SECONDS["let_go"] * self.pace)
        self.holding = None

    def _take(self, thing, skill, spot):
        yield from self._do(skill, self.spots[spot])
        self.holding = thing

    def _put(self, skill, spot):
        yield from self._do(skill, self.spots[spot])
        self.holding = None

    # water
    def take_cup(self):
        yield from self._take("cup", "take_cup", "stand")
        self._cup = (*at(self.plan, 0.5, 0.5), 0.6)

    def scoop(self):
        yield from self._do("scoop", self.spots["sea"])
        self._cup = (*at(self.plan, 0.6, 1.8), SEA - 0.15)
        yield from self._pass(0.5)
        self._cup = (*at(self.plan, 0.5, 0.5), 0.6)

    def pour(self, where):
        name = {"purifier": "basin", "canteen": "funnel"}[where]
        yield from self._do("pour", self.spots["basin" if name == "basin" else "canteen"])
        x, y = self.game.water.places[name][:2]
        self._cup, self._tilted = (x, y, 0.8), True
        yield from self._pass(0.5)
        self._cup, self._tilted = (*at(self.plan, 0.5, 0.5), 0.6), False

    def set_cup(self):
        yield from self._put("set_cup", "stand")
        self._cup = self._stand

    # armor
    def take_plate(self, number):
        yield from self._take(f"plate {number}", "take_plate", "bench")

    def lay_plate(self, tile):
        (x, y), _ = slot(self.plan, tile)
        number = int(self.holding[-1])
        yield from self._do("lay_plate", (x, y - math.copysign(0.6, y)))
        self.holding = None
        self.game.happen("plate laid", tile=tile, plate=number)

    def take_hammer(self):
        yield from self._take("hammer", "take_hammer", "hammer")

    def nail(self, tile):
        (x, y), _ = slot(self.plan, tile)
        yield from self._do("leave", (x, y - math.copysign(0.6, y)))
        for mark in "ab":
            yield from self._pass((SECONDS["nail"] - SECONDS["leave"]) / 2 * self.pace)
            if tile in self.game.laid:
                self.game.happen("nail in", plate=self.game.laid[tile], nail=mark)

    def put_hammer(self):
        yield from self._put("put_hammer", "hammer")

    # food
    def take_hook(self):
        yield from self._take("hook", "take_hook", "hook")

    def catch_barrel(self):
        while abs(self.game.barrel[1] - HOOK_Y) > REACH:
            yield
        yield from self._pass(SECONDS["catch_barrel"] * self.pace)
        self.game.happen("barrel in")

    def put_hook(self):
        yield from self._put("put_hook", "hook")

    def take_potato(self):
        yield from self._take("potato", "take_potato", "tray")

    def grill_potato(self):
        yield from self._put("grill_potato", "grill")
        self.game.happen("potato on grill")

    def lift_potato(self):
        yield from self._take("potato", "lift_potato", "grill")
        self.game.happen("potato off grill")

    def serve_potato(self):
        yield from self._put("serve_potato", "dish")
        self.game.happen("potato on dish")


def run(plan, seed, rules_off=(), pace=1.0, start=None):
    from policies import plans

    start = start or layout(seed)
    game = Game(rules_off, start)
    game.water, game.barrel = Water(places(start), game.number), drifts(start, 0.0)
    robot = Flat(start, game, pace)
    moves = (plan if callable(plan) else getattr(plans, plan))(robot)
    while not game.over:
        next(moves, None)
        for event, facts in game.water.step(STEP_S, *robot.cup(), game.lost):
            game.happen(event, **facts)
        game.tick(STEP_S)
        if not game.barrels:
            game.barrel = drifts(start, game.seconds)
        if not robot.driving and to_water(robot.at, TILE, [hole(start, tile) for tile in game.lost]) < game.number["edge"]:
            game.happen("overboard")
    return {"completed": game.completed, "timed_out": False, "seconds": game.seconds, "source_score": game.score, "start": start, "events": game.events}


if __name__ == "__main__":
    name, seeds, *rest = sys.argv[1:]
    first, _, last = seeds.partition("-")
    told = [run(name, seed, pace=float(rest[0]) if rest else 1.0) for seed in range(int(first), int(last or first) + 1)]
    if not last:
        for event in told[0]["events"]:
            print(event)
    print(f"{name}: {sum(one['completed'] for one in told)} of {len(told)} days end at the sunset, with {sum(one['source_score'] for one in told) / len(told):.1f} points on average")
