"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the Skill calls run() for every plan, every seed, and every condition.
"""

import gc
from pathlib import Path

from env import layout as lay
from env.papers import HOME, PASSPORT_FLAWS
from env.rules import Game
from policies import plans

ROUNDS = Path(__file__).resolve().parent.parent / "recordings"


def describe(seed):
    """The first 15 travellers in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    plan = lay.layout_of(seed)
    flaws = [t["flaw"] for t in plan["travellers"][:15]]  # about as many as the winning plan gets through
    above = sum(f in PASSPORT_FLAWS for f in flaws)
    return {"flaws_below": len(flaws) - flaws.count(None) - above, "flaws_on_top": above, "without_flaw": flaws.count(None), "citizens": sum(t["passport"]["country"] == HOME for t in plan["travellers"][:15]), "problems": lay.faults(plan), "layout": plan}


def run(plan, seed, rules_off=()):
    from env.arms import this_robot
    from env.recording import save  # imported here, because both need packages that the check on GitHub lacks
    from env.robot import RobotFailed
    from env.world import World

    gc.collect()
    layout = lay.layout_of(seed)
    game = Game(layout["travellers"], rules_off, this_robot().pace)
    level = World(layout, game)
    start = level.start()
    try:
        moves = (plan if callable(plan) else getattr(plans, plan))(level)
        while not game.over:
            next(moves, None)  # a finished plan does nothing more, and the clock runs on
            if not game.over:
                level.step()
    except RobotFailed as fault:  # the day counts, and it is not won. Its last event tells it from a day that was lost by the rules
        game.end("robot_failed", reason=str(fault))
    finally:
        name = plan if isinstance(plan, str) else plan.__name__
        save(ROUNDS / ("-".join([name, *(f"no_{rule}" for rule in rules_off), str(seed)]) + ".npz"), level, name, seed, rules_off)
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": round(game.seconds, 3),
        "source_score": game.score, "benchmark_score": game.benchmark(), "start": start, "events": game.events,
        "notes": f"robot failed: {game.events[-1]['reason']}" if game.events[-1]["event"] == "robot_failed" else "",
    }
