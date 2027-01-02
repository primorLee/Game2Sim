"""Trial entry point and layout descriptor for Outer Wilds: Ash Twin Project Warp Core Extraction.

Top-level imports use Python 3.9+ standard library only so `scan_layouts.py` and
pure-Python CI unit tests run without installing MuJoCo. Simulator imports happen
lazily inside `run()`.
"""

from __future__ import annotations

from env.layout import describe_layout, make_layout
from env.rules import Game


def describe(seed: int) -> dict:
    """Plan and audit the Ash Twin Project + Vessel layout for `seed` without physics or rendering."""
    return describe_layout(int(seed))


def run(plan: str, seed: int, rules_off: tuple[str, ...] = (), record_path: str | None = None) -> dict:
    """Play one full physics trial from `seed` under `plan` with optional `rules_off`."""
    from env.sim import AshTwinVaultEnv
    from policies import plans as plan_module

    fn = getattr(plan_module, plan, None)
    if not callable(fn):
        raise ValueError(f"unknown plan {plan!r} in policies/plans.py")

    layout = make_layout(int(seed))
    game = Game(off=rules_off)
    env = AshTwinVaultEnv(layout, game, record_path=record_path)
    try:
        fn(env)
        if env._record_fp is not None:
            env._write_record_frame()
        return {
            "completed": bool(game.completed),
            "timed_out": bool(game.timed_out),
            "seconds": round(float(game.seconds), 3),
            "source_score": round(float(game.source_score), 6),
            "benchmark_score": round(float(game.benchmark_score), 6),
            "start": env.start_state,
            "events": list(game.trace),
            "notes": game.end_reason,
        }
    finally:
        env.close()
