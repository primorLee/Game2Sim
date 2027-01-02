"""Plays one trial of Left 4 Dead 2 Scavenge generator fueling and describes layouts.

Pure Python standard library at module top level so `describe(seed)` and unit tests
run without MuJoCo installed (as on GitHub's `Check` workflow).
"""

from env.layout import faults, layout_metrics, make_layout
from env.rules import Game
from policies import plans


def describe(seed):
    """Plan the layout from `seed` without physics, returning size metrics and any defects."""
    layout = make_layout(seed)
    metrics = layout_metrics(layout)
    return {
        **metrics,
        "problems": faults(layout),
        "layout": layout,
    }


def run(plan, seed, rules_off=(), record_path=None):
    """Run one deterministic MuJoCo trial and return outcome, scores, start hash input, and event trace."""
    from env.sim import ScavengeEnv  # imported here so pure-Python checks need no simulator

    layout = make_layout(seed)
    game = Game(off=rules_off)
    env = ScavengeEnv(layout, game, record_path=record_path)
    try:
        policy_fn = plan if callable(plan) else getattr(plans, plan)
        policy_fn(env)
        # If the policy returned before the game ended (e.g. `nothing` or exhausted shortcut),
        # keep stepping idle until the Scavenge clock or safety limit ends the round cleanly.
        while not game.over:
            env.step_control((0.0, 0.0, 0.0), env._arm_q_cmd, env._grip_cmd)
    finally:
        env.close()

    return {
        "completed": game.completed,
        "timed_out": game.timed_out,
        "seconds": round(game.seconds, 3),
        "source_score": game.score,
        "benchmark_score": game.benchmark_score,
        "start": env.start_state,
        "events": game.events,
        "notes": game.loss_reason,
    }
