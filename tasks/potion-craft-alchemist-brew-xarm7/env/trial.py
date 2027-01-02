"""Plays one trial of Potion Craft: Alchemist Simulator on the Alchemist's Workbench.

Note: MuJoCo is imported lazily inside `run()`, so `describe(seed)` and bare-Python unit tests run
on GitHub's Check workflow (Python 3.9 and 3.13 without third-party packages).
"""

import math
from pathlib import Path

from env.layout import estimate_win_path_m, faults, plan_layout
from policies import plans

ROBOT_KIND = "xarm7"
LONGEST_S = 240.0
TASK_ROOT = Path(__file__).resolve().parent.parent


def describe(seed):
    """Plan the layout without physics or pictures, for `scan_layouts.py` (references/scaling.md)."""
    lay = plan_layout(seed, robot_kind=ROBOT_KIND)
    way_m = estimate_win_path_m(lay)
    speed_m_s = 0.28 if ROBOT_KIND in ("panda", "xarm7") else 0.22
    est_seconds = way_m / speed_m_s + 24.0
    return {
        "cauldron_to_mortar_m": round(math.dist(lay["cauldron_xy"], lay["mortar_xy"]), 3),
        "way_m": round(way_m, 3),
        "est_win_s": round(est_seconds, 2),
        "base_gold": lay["base_gold"],
        "dilution_alpha": lay["dilution_alpha"],
        "bone_radius": lay["bone_radius"],
        "problems": faults(lay),
        "layout": {
            "effect": lay["effect"],
            "target_xy": lay["target_xy"],
            "bone_xy": lay["bone_xy"],
            "cauldron_xy": lay["cauldron_xy"],
            "mortar_xy": lay["mortar_xy"],
            "water_ewer_xy": lay["water_ewer_xy"],
            "bellows_xy": lay["bellows_xy"],
            "herb_bowls": lay["herb_bowls"],
        },
    }


def run(plan, seed, rules_off=(), record_path=None):
    """Execute one physical MuJoCo 4.2 trial from `seed` alone."""
    from env.sim import CONTROL_DT, ApothecarySim

    if record_path is None:
        plan_tag = plan.__name__ if callable(plan) else str(plan)
        off_tag = ("_off_" + "_".join(sorted(rules_off))) if rules_off else ""
        rec_dir = TASK_ROOT / "recordings"
        record_path = rec_dir / f"{plan_tag}{off_tag}-seed{int(seed)}.npz"

    sim = ApothecarySim(seed=seed, rules_off=rules_off, robot_kind=ROBOT_KIND, record_path=record_path)
    policy_fn = plan if callable(plan) else getattr(plans, plan)
    stepper = iter(policy_fn(sim) or ())
    notes = ""
    try:
        while not sim.game.over and sim.game.seconds < LONGEST_S:
            try:
                next(stepper)
            except StopIteration:
                # Policy finished acting; let physics and round clock run until game.over
                sim.step_control(action_name="idle")
        if not sim.game.over:
            notes = f"stopped after safety cap {LONGEST_S} s"
    finally:
        sim.save_recording()

    return {
        "completed": sim.game.completed,
        "timed_out": sim.game.timed_out,
        "seconds": round(sim.game.seconds, 3),
        "source_score": sim.game.score,
        "benchmark_score": sim.game.benchmark_score,
        "start": sim.start_state,
        "events": sim.game.events,
        "notes": notes,
    }
