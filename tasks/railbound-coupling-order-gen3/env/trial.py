"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the Skill calls run() for every plan, every seed, and every condition.
"""

import gc
from pathlib import Path

from env import layout as lay
from env.rules import Game
from policies import plans

ROUNDS = Path(__file__).resolve().parent.parent / "recordings"


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    plan = lay.layout_of(seed)
    right, short = lay.solve(plan, True), lay.solve(plan, False)
    far = lambda layout: [round(x, 2) for x in lay.ways_of(plan, layout)]
    return {"pieces_right": len(right), "pieces_short": len(short), "ways_right": far(right), "ways_short": far(short),
            "luck": round(plan["right"] / plan["connected"], 3), "problems": lay.faults(plan), "layout": plan}


def run(plan, seed, rules_off=()):
    from env.recording import save  # imported here, because all three need packages that the check on GitHub lacks
    from env.robot import RobotFailed
    from env.world import World

    gc.collect()
    layout = lay.layout_of(seed)
    game = Game(rules_off, layout["most"])
    level = World(layout, game)
    start = level.start()
    try:
        moves = (plan if callable(plan) else getattr(plans, plan))(level)
        while not game.over:
            next(moves, None)  # a finished plan does nothing more, and the clock runs on
            level.step()
    except RobotFailed as fault:  # the trial counts, and it is not won. Its last event tells it from a round that was lost by the rules
        game.end("robot_failed", reason=str(fault))
    finally:
        name = plan if isinstance(plan, str) else plan.__name__
        save(ROUNDS / ("-".join([name, *(f"no_{rule}" for rule in rules_off), str(seed)]) + ".npz"), level, name, seed, rules_off)
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": round(game.seconds, 3),
        "source_score": game.score(), "benchmark_score": game.benchmark(), "start": start, "events": game.events,
        "notes": f"robot failed: {game.events[-1]['reason']}" if game.events[-1]["event"] == "robot_failed" else "",
    }
