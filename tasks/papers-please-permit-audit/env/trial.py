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
    flaws = [t["flaw"] for t in plan["travellers"]]
    return {"flaws_below": sum(bool(f) and f.startswith("permit") for f in flaws), "flaws_on_top": sum(bool(f) and f.startswith("passport") for f in flaws),
            "without_flaw": flaws.count(None), "problems": lay.faults(plan), "layout": plan}


def run(plan, seed, rules_off=()):
    from env.recording import save  # imported here, because both need packages that the check on GitHub lacks
    from env.world import World

    gc.collect()
    layout = lay.layout_of(seed)
    game = Game(layout["today"], layout["travellers"], rules_off)
    level = World(layout, game)
    start = level.start()
    try:
        moves = (plan if callable(plan) else getattr(plans, plan))(level)
        while not game.over:
            next(moves, None)  # a finished plan does nothing more, and the clock runs on
            if not game.over:
                level.step()
    finally:
        name = plan if isinstance(plan, str) else plan.__name__
        save(ROUNDS / ("-".join([name, *(f"no_{rule}" for rule in rules_off), str(seed)]) + ".npz"), level, name, seed, rules_off)
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": round(game.seconds, 3),
        "source_score": game.score, "benchmark_score": game.benchmark(), "start": start, "events": game.events,
    }
