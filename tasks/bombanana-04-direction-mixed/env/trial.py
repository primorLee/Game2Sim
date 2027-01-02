"""Game2Sim entry point. The seed scanner needs only Python's standard library."""

import json
from pathlib import Path

from policies import plans

from .rules import setup


def describe(seed):
    layout = setup(seed)
    clues = layout["clues"]
    turns = [layout["manual_dir"][str(d)][c] for d, c in clues]
    return {
        "layout": layout,
        "problems": [] if len(set(map(tuple, clues))) == 4 else ["duplicate cue"],
        "colors": len(set(layout["colors"])),
        "moves": len(turns),
        "unique_turns": len(set(turns)),
    }


def run(plan, seed, rules_off=()):
    """Registered trials always use the same original manual."""
    return experiment(plan, seed, rules_off, manual_seed=0)


def experiment(plan, seed, rules_off=(), *, manual_seed, profile="shifted"):
    """Optional generalization trials. Never selected by task.json."""
    from .relay import Team
    from .runtime import End, Run

    cfg = json.loads((Path(__file__).resolve().parents[1] / "task.json").read_text())
    s = Run(cfg["arm_model"], seed, plan, rules_off, manual_seed=manual_seed, profile=profile)
    g = s.game
    try:
        getattr(plans, plan)(Team(s))
        if not g.over:
            s.hold(200)
    except End:
        pass
    finally:
        s.finish()
    return {
        "completed": g.completed,
        "timed_out": g.timed_out,
        "seconds": g.seconds,
        "source_score": g.score,
        "benchmark_score": g.benchmark_score,
        "start": s.start,
        "events": g.events,
        "notes": g.events[-1]["event"],
    }
