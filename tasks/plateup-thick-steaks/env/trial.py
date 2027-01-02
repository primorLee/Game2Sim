"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

from env.detect import Held, Hits  # noqa: F401  take the detectors you need
from env.rules import Game
from policies import plans  # noqa: F401


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds, see references/scaling.md.

    TODO Plan the layout as run() does. Return a few numbers that say how large or how hard it is, and what is wrong with it.
    Step 4 of the Skill needs this. Delete the function only if no seed changes the layout.
    """
    raise NotImplementedError("see references/scaling.md of the skill")
    return {"objects": 0, "way_m": 0.0, "problems": [], "layout": None}


def run(plan, seed, rules_off=()):
    game = Game(rules_off)
    # TODO 1. Import the simulator here and not at the top, so that describe() and the tests of the rules work without it.
    #         Reset the scene from the seed alone. The same seed must give the same start for every plan.
    # TODO 2. Get the plan by its name: getattr(plans, plan). This is how other people connect a policy of their own.
    # TODO 3. Until game.over: let the plan act, step the physics, feed the detectors, pass what they
    #         report to game.happen(), and call game.tick() with the time that passed.
    # TODO 4. Stop a trial that never ends after a long time of your own, and say so in the notes.
    raise NotImplementedError("connect the simulator here, see examples/parcels-toy/env/trial.py for a filled-in one")
    return {
        "completed": game.completed,
        "timed_out": game.timed_out,
        "seconds": game.seconds,
        "source_score": game.score,
        "benchmark_score": None,  # your own score, if the score of the game is too coarse
        "start": None,  # the poses of all objects right after the reset, as plain numbers rounded to 1 mm, such as pose.round(3).tolist()
        "events": game.events,
        "notes": "",
    }
