"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

from env.layout import layout


def describe(seed):
    """The layout in numbers, played by calculation and without physics. scan_layouts.py calls this for many seeds."""
    from env.quick import play
    from policies import plans
    won, lost = play(plans.win, seed), play(plans.lose, seed)
    last = lambda game: max((e["t"] for e in game.events if "served" in e["event"]), default=0.0)
    return {"win_s": round(last(won), 1), "lose_s": round(last(lost), 1), "lose_cold": lost.served.count("cold"), "order_decides": int(won.completed and not lost.completed),
            "problems": [] if won.completed else ["the winning plan does not serve all pots warm"], "layout": layout(seed)}


def run(plan, seed, rules_off=()):
    from env.record import Recorder  # here and not at the top, so that describe() works without the simulator
    from env.skills import Over
    from env.world import World
    from policies import plans

    world = World(seed, off=rules_off)
    name = plan if isinstance(plan, str) else plan.__name__
    world.on_frame = recorder = Recorder(world, "-".join([name, str(seed), *(f"no_{rule}" for rule in rules_off)]))
    game, notes = world.game, ""
    try:
        (getattr(plans, plan) if isinstance(plan, str) else plan)(world)  # the name of a plan, or a policy of your own
        plans.nothing(world)  # a finished plan does nothing more, and the clock runs on
    except Over:
        if not game.over:  # only possible with the opening clock switched off
            game.timed_out = True
            game.tell("stopped", why=f"our own limit of {world.limit:g} s, which is not a rule")
            notes = "stopped by our own limit. "
    finally:
        recorder.save(plan=name, seed=seed, rules_off=list(rules_off))
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": game.seconds,
        "source_score": game.score, "benchmark_score": game.done(),
        "start": world.start, "events": game.events, "notes": notes + f"unwanted touches: {world.bumps}",
    }
