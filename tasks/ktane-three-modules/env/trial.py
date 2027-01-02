"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score."""

import gc
from pathlib import Path

from env import layout as lay
from env.manual import answers
from env.rules import Game
from policies import plans

ROUNDS = Path(__file__).resolve().parent.parent / "recordings"


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    plan = lay.layout_of(seed)
    bomb = plan["bomb"]
    return {"cells": plan["cells"], "serial": bomb["serial"], "batteries": bomb["batteries"], "wires": " ".join(bomb["wires"]), "button": f"{bomb['button']['color']} {bomb['button']['word']}",
            "memory": " ".join(map(str, answers(bomb["memory"][0]))), "problems": lay.faults(plan), "layout": plan}


def run(plan, seed, rules_off=()):
    from env.recording import save  # imported here, because all three need packages that the check on GitHub lacks
    from env.robot import RobotFailed
    from env.world import World

    gc.collect()
    layout = lay.layout_of(seed)
    game = Game(layout["bomb"], rules_off)
    level = World(layout, game)
    start = level.start()
    try:
        moves = (plan if callable(plan) else getattr(plans, plan))(level)
        while not game.over:  # the countdown stops a round that never ends
            next(moves, None)
            level.step()
    except RobotFailed as fault:  # the trial counts, and it is not won. Its last event tells it from a round that was lost by the rules
        game.end("robot_failed", reason=str(fault))
    finally:
        name = plan if isinstance(plan, str) else plan.__name__
        save(ROUNDS / ("-".join([name, *(f"no_{rule}" for rule in rules_off), str(seed)]) + ".npz"), level, name, seed, rules_off)
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": round(game.seconds, 3),
        "source_score": game.score(), "benchmark_score": game.benchmark(), "start": start, "events": game.events,
        "notes": f"robot failed: {game.events[-1]['reason']}" if game.events and game.events[-1]["event"] == "robot_failed" else "",
    }
