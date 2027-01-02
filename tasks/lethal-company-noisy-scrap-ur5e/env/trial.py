"""The standard runner imports this module even when MuJoCo is absent."""

import os
import random
from pathlib import Path
from env.rules import Game, RANGE
from policies import plans


def layout(seed):
    rng = random.Random(seed // 2)
    slots = [round(-4.04 + 0.22 * i + rng.uniform(-0.025, 0.025), 4) for i in range(5)]
    patrol = [-0.8, round(rng.uniform(-0.22, 0.22), 4)]
    loud = 3 + (rng.randrange(2) ^ (seed % 2))
    return dict(pickups=slots, patrol=patrol, loud=loud)


def describe(seed):
    spec = layout(seed)
    slots = spec["pickups"]
    spacing = min(b - a for a, b in zip(slots, slots[1:]))
    problems = []
    if spacing < 0.15 or min(slots) < -4.16 or max(slots) > -3.04:
        problems.append("pickup clearance")
    if abs(max(slots)) - 0.22 <= RANGE:
        problems.append("pickup in hearing range")
    # Worst pickup row when crossing the back of the divider. Include the
    # loaded arm swing in the transverse strip and the corner guide radius.
    row_gap = min(-max(slots), 3.16) - 2.63 - 0.051 - 0.28
    rack_gap = 0.62 - max(abs(y + 3.60) for y in slots) - 0.025
    if row_gap <= 0 or rack_gap <= 0:
        problems.append("insufficient crossing or rack clearance")
    if abs(spec["patrol"][1]) > 0.22:
        problems.append("patrol outside its starting lane")
    return dict(
        objects=len(slots),
        spacing_m=round(spacing, 4),
        rack_gap_m=round(rack_gap, 4),
        crossing_gap_m=round(row_gap, 4),
        loud_slot=spec["loud"] + 1,
        patrol_y_m=spec["patrol"][1],
        layout=spec,
        problems=problems,
    )


def run(plan, seed, rules_off=()):
    from env.sim import Simulation, Tools

    game = Game(rules_off)
    sim = Simulation(layout(seed), game)
    try:
        if os.environ.get("RECORD_TRIALS") == "1":
            if not plan.isidentifier() or not isinstance(seed, int):
                raise ValueError("invalid recording name")
            tag = "-".join([plan, *rules_off, str(seed)])
            sim.record_to(
                Path(__file__).resolve().parents[1] / "recordings" / (tag + ".jsonl.gz")
            )
        # Reference plans use known pickup coordinates. External policies get only tools.
        if plan in ("win", "lose", "shortcut", "both"):
            getattr(plans, plan)(sim)
        else:
            getattr(plans, plan)(Tools(sim))
        if not game.over:
            sim.wait()
    finally:
        sim.close()
    return dict(
        completed=bool(game.completed),
        timed_out=game.timed_out,
        seconds=round(game.seconds, 3),
        source_score=game.score,
        benchmark_score=16 * game.score + 20 * int(game.completed),
        start=sim.start,
        events=game.events,
        notes=game.events[-1]["event"],
    )
