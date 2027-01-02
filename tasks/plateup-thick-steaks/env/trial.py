"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score."""

from env.level import faults, make, way_m
from env.paper import Paper
from policies import plans

LONGEST_S = 1800.0  # stops a trial that never ends, which is not a rule of the game


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    level = make(seed)
    won, lost = Paper(level.orders), Paper(level.orders)
    plans.win(won)
    plans.lose(lost)
    problems = faults(level)
    if not won.game.completed:
        problems.append("by the rules alone the winning plan does not complete it")
    if lost.game.completed:
        problems.append("by the rules alone the losing plan completes it")
    return {"objects": len(level.steaks) + len(level.dishes), "way_m": round(way_m(level), 2), "problems": problems,
            "layout": [level.orders, level.tables, level.steaks, level.hobs, level.dishes, level.brush]}


def run(plan, seed, rules_off=()):
    from env.world import Over, Stuck, World  # imports the simulator

    world = World(seed, rules_off, LONGEST_S)
    start, game = world.start(), world.game
    try:
        try:
            (plan if callable(plan) else getattr(plans, plan))(world)  # the name of a plan, or a policy of your own
        except Stuck as fault:
            world.say("the plan stops", reason=str(fault))
        while True:  # a finished plan does nothing more, and the clock runs on
            world.robot.tick()
    except Over:
        pass
    finally:  # a trial that crashes leaves its recording too
        world.save("-".join([plan if isinstance(plan, str) else plan.__name__, str(seed), *(rule.replace(" ", "_") + "_off" for rule in rules_off)]))
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": round(game.seconds, 2), "source_score": game.score,
        "benchmark_score": round(100 * (game.orders_taken + game.dishes + game.washed) / (3 * world.tables + len(world.level.dirty)), 1), "start": start, "events": game.events, "notes": "",
    }
