"""Run a replayable scene with a scoring clock in simulated time."""
import math

from env.detect import Delivery, delivery_state
from env.rules import Game
from env.world import HZ, World, layout
from policies import plans


def describe(seed):
    positions = layout(seed)
    points = list(positions.values())
    separation = min(math.dist(a, b) for a, b in zip(points, points[1:]))
    problems = []
    if any(abs(a[0] - b[0]) < 0.18 and abs(a[1] - b[1]) < 0.18
           for a, b in zip(points, points[1:])):
        problems.append("Pickup row has overlapping cartons")
    if any(abs(y) + 0.09 >= 0.82 for _, y, _ in points):
        problems.append("Direct route may clip the divider")
    return {"layout": positions, "min_spacing_m": round(separation, 4), "problems": problems}


class Episode:
    def __init__(self, seed, count=5, rules_off=()):
        self.world = World(seed, count)
        self.game = Game(count, HZ, rules_off)
        self.detector = {name: Delivery() for name in self.world.parcels}

    def step(self):
        world, game = self.world, self.game
        world.b.stepSimulation()
        game.tick += 1
        for name, body in world.parcels.items():
            entered, resting = delivery_state(world, body)
            change = self.detector[name].update(entered, resting, "delivery" in game.rules_off)
            if change:
                if change == "delivered" and not resting:
                    game.event("unreleased_credit", parcel=name)
                game.delivery(change, name)
        game.finish_step()

    def result(self):
        game = self.game
        return {"completed": game.completed, "timed_out": game.timed_out,
                "seconds": game.seconds, "source_score": len(game.delivered),
                "start": self.world.start, "events": game.events}

    def close(self):
        self.world.close()

    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.close()


def run(plan, seed, rules_off=(), *, count=5, observer=None):
    with Episode(seed, count, rules_off) as episode:
        world, game = episode.world, episode.game
        moves = (plan if callable(plan) else getattr(plans, plan))(world, game)
        if observer:
            observer(world, game)
        while not game.over:
            next(moves, None)
            episode.step()
            if observer:
                observer(world, game)
        return episode.result()
