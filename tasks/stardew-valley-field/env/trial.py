"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

from env.layout import estimate, layout
from env.rules import NUMBERS


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay, day = layout(seed), NUMBERS["day_seconds"][1]
    (win_m, win_s), (lose_m, lose_s) = estimate(lay), estimate(lay, refill_always=True)
    problems = []
    if win_s > day:
        problems.append("the winning plan does not finish before the day ends")
    if lose_s < day:
        problems.append("the losing plan finishes before the day ends")
    return {"win_way_m": round(win_m, 2), "lose_way_m": round(lose_m, 2), "win_s": round(win_s, 1), "lose_s": round(lose_s, 1),
            "problems": problems, "layout": lay}


def run(plan, seed, rules_off=()):
    from env.record import Recorder  # here and not at the top, so that describe() works without the simulator
    from env.world import DayOver, World
    from policies import plans

    world = World(seed, off=rules_off)
    name = plan if isinstance(plan, str) else plan.__name__
    world.on_frame = recorder = Recorder(world, "-".join([name, str(seed), *(f"no_{rule}" for rule in rules_off)]))
    game, notes = world.game, ""
    try:
        (getattr(plans, plan) if isinstance(plan, str) else plan)(world)  # the name of a plan, or a policy of your own
        plans.nothing(world)  # a finished plan does nothing more, and the day runs on
    except DayOver:
        if not game.over:  # only possible with the end of the day switched off
            game.timed_out = True
            game.tell("stopped", why=f"our own limit of {world.limit:g} s, which is not a rule of the game")
            notes = "stopped by our own limit"
    finally:
        recorder.save(plan=name, seed=seed, rules_off=list(rules_off))
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": game.seconds,
        "source_score": game.score, "benchmark_score": game.done(),
        "start": {"crops": world.start, **{key: [round(v, 3) for v in world.lay[key]] for key in ("pump", "bin", "start")}, "dry": world.lay["dry"]},
        "events": game.events, "notes": notes,
    }
