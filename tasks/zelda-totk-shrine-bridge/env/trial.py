"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

Pure stdlib at module top-level so describe(seed) and unit tests run in Python 3.9+ without MuJoCo.
MuJoCo and NumPy are imported inside run() only.
"""

from env.layout import describe_layout
from env.rules import Game


def describe(seed):
    """Plan and validate the layout for `seed` without running physics."""
    return describe_layout(seed, time_limit_s=Game().number["time_limit_s"])


def run(plan, seed, rules_off=(), record_path=None):
    """Run one deterministic MuJoCo trial and return outcome, scores, start state, and event trace."""
    from env.sim import run_trial

    return run_trial(plan=plan, seed=seed, rules_off=rules_off, record_path=record_path)
