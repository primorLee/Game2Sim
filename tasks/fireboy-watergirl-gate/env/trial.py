"""Plays one trial: the plan moves the robots, the detectors turn motion into events, the rules keep the score.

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
    gate = plan["gate_y"]
    way = {}
    for robot in lay.COLOURS:
        near = [plan["starts"][robot], lay.stand_for(plan["gems"][f"{robot}_near"])]
        near += [lay.stand_for(plan["buttons"]["near"])] if robot == plan["holder"] else []
        far = [(0.8, gate)] + ([lay.stand_for(plan["buttons"]["far"])] if robot == plan["crosser"] else [])
        far += [lay.stand_for(plan["gems"][f"{robot}_far"]), plan["exits"][robot]]
        legs = [*zip(near, near[1:] + [(-0.8, gate)]), *zip(far, far[1:])]
        way[robot] = 1.6 + sum(lay.length(a, lay.way(plan, a, b)) for a, b in legs)
    x, y, _ = plan["buttons"]["near"]
    return {
        "way_crosser_m": round(way[plan["crosser"]], 2), "way_holder_m": round(way[plan["holder"]], 2),
        "button_to_gate_m": round(((x**2) + (y - gate) ** 2) ** 0.5, 2), "gate_y_m": gate,
        "problems": lay.faults(plan), "layout": plan,
    }


def run(plan, seed, rules_off=()):
    from env.recording import save  # imported here, because both need packages that the check on GitHub lacks
    from env.world import World

    gc.collect()  # the level of the round before holds itself in a circle, and each one takes 70 MB
    game = Game(rules_off)
    level = World(lay.layout_of(seed), game)
    start = level.start()
    try:
        moves = (plan if callable(plan) else getattr(plans, plan))(level)
        while not game.over:  # the rules stop a round that never ends
            next(moves, None)  # a finished plan does nothing more, and the clock runs on
            if not game.over:  # a policy may play to the end by itself
                level.step()
    finally:
        name = plan if isinstance(plan, str) else plan.__name__
        save(ROUNDS / ("-".join([name, *(f"no_{rule}" for rule in rules_off), str(seed)]) + ".npz"), level, name, seed, rules_off)
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": round(game.seconds, 3),
        "source_score": game.score, "benchmark_score": game.benchmark(), "start": start, "events": game.events,
    }
