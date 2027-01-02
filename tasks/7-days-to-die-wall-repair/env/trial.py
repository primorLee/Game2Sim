"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

from env import flat
from env.layout import layout
from env.rules import NUMBERS


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay, moon = layout(seed), NUMBERS["moon_seconds"][1]
    win_s, lose_s = (flat.play(seed, plan, off=["blood_moon"]).seconds for plan in (flat.win, flat.lose))
    problems = []
    if win_s > moon:
        problems.append("the winning plan does not finish before the horde arrives")
    if lose_s < moon:
        problems.append("the losing plan finishes before the horde arrives")
    return {"win_s": round(win_s, 1), "lose_s": round(lose_s, 1), "blows": sum(-(-m // NUMBERS["repair_points"][1]) for m in lay["missing"]),
            "store_x": lay["store"][0], "problems": problems, "layout": lay}


def run(plan, seed, rules_off=()):
    from env.record import Recorder  # here and not at the top, so that describe() works without the simulator
    from env.world import Over, World
    from policies import plans

    world = World(seed, off=rules_off)
    name = plan if isinstance(plan, str) else plan.__name__
    world.on_frame = recorder = Recorder(world, "-".join([name, str(seed), *(f"no_{rule}" for rule in rules_off)]))
    game, notes = world.game, ""
    try:
        (getattr(plans, plan) if isinstance(plan, str) else plan)(world)  # the name of a plan, or a policy of your own
        plans.nothing(world)  # a finished plan does nothing more, and the evening runs on
    except Over:
        if not game.over:  # only possible with the Blood Moon switched off
            game.timed_out = True
            game.tell("stopped", why=f"our own limit of {world.limit:g} s, which is not a rule of the game")
            notes = "stopped by our own limit"
    finally:
        recorder.save(plan=name, seed=seed, rules_off=list(rules_off))
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": game.seconds,
        "source_score": game.score, "benchmark_score": game.done(),
        "start": {**world.start, "store": list(world.lay["store"]), "robot": list(world.lay["start"]), "damaged": world.lay["damaged"], "missing": world.lay["missing"]},
        "events": game.events, "notes": notes,
    }
