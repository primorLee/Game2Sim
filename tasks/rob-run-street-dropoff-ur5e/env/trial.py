"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

from env import world
from policies import plans  # noqa: F401


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    return world.describe(seed)


def run(plan, seed, rules_off=()):
    from env.sim import Sim

    sim = Sim(seed, rules_off)
    game = sim.game
    start = sim.start_poses()
    moves = (plan if callable(plan) else getattr(plans, plan))(sim.robot)
    while not game.over:
        if moves is not None:
            try:
                next(moves)
            except StopIteration:
                moves = None
        else:
            sim.step()  # a finished plan does nothing more, and the clock runs on
    return {
        "completed": game.completed,
        "timed_out": game.timed_out,
        "seconds": round(game.seconds, 3),
        "source_score": game.score,
        "benchmark_score": None,
        "start": start,
        "events": game.events,
        "notes": "",
    }
