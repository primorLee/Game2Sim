"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score."""

from env.flat import play
from env.level import search
from policies import plans

LONGEST_S = 600.0  # stops a trial that never ends, which is not a rule of the game


def crates_of(seed):
    """Even seeds have two crates, odd seeds three."""
    return 2 + seed % 2


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    crates, problems = crates_of(seed), []
    won, lost = play(plans.farthest_first, seed, crates), play(plans.nearest_first, seed, crates)
    if not won.game.completed:
        problems.append("by the rules alone the winning plan does not complete it")
    if lost.game.completed or search(lost.level, lost.crates, lost.man, lost.level.places):
        problems.append("a crate in the doorway is not final")
    level = won.level
    return {
        "crates": crates, "pushes": won.game.pushes, "steps": round(won.game.seconds), "problems": problems,
        "layout": [sorted(level.free), level.places, level.crates, level.man],
    }


def run(plan, seed, rules_off=()):
    from env.world import Over, World  # imports the simulator

    world = World(seed, crates_of(seed), rules_off, LONGEST_S)
    start, game = world.start(), world.game
    try:
        (plan if callable(plan) else getattr(plans, plan))(world)  # the name of a plan, or a policy of your own
        while True:  # a finished plan does nothing more, and the clock runs on
            world.robot.tick()
    except Over:
        pass
    world.save("-".join([plan if isinstance(plan, str) else plan.__name__, str(seed), *(rule.replace(" ", "_") + "_off" for rule in rules_off)]))
    touched = ", ".join(sorted(world.touched)) or "nothing"
    return {
        "completed": game.completed, "timed_out": game.timed_out, "seconds": round(game.seconds, 2), "source_score": game.score,
        "start": start, "events": game.events, "notes": f"{crates_of(seed)} crates, touched by {touched}",
    }
