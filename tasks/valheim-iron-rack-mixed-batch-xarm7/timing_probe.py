"""Delay one retrieval or spend exactly the same time after its delivery.

This is an extra seed 0 experiment, separate from the Game2Sim trial table.
The hold sends ordinary actuator targets. It does not change the heat counters,
contacts, clock or rule switches directly.
"""

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import patch

from env.detect import Hearth
from env.pipeline.session import End, variant
from env.rules import Game
from policies.plans import tend


def run_case(case):
    name, before, after = case
    sim = Hearth(name, 0, Game())
    with patch.dict(os.environ, TRIAL_RECORDINGS=""):
        sim.begin("timing_probe", ())
    try:
        tend(sim, "B1", delay_before=before, delay_after=after)
    except End:
        pass
    finally:
        sim.close()
    g = sim.game
    first = next(e for e in g.events if e["event"] == "cooked" and e["item"] == "B1")
    lift = next(
        e
        for e in g.events
        if e["event"] == "lift" and e["item"] == "B1" and e["destination"] == "platter"
    )
    return dict(
        delay_before_s=before,
        delay_after_s=after,
        boar_ready_s=first["t"],
        lift_clear_s=lift["t"],
        boar_clock_s=g.heat["B1"] / 100,
        boar_outcome=g.state["B1"],
        edible=g.score,
        benchmark=g.benchmark,
        seconds=g.ticks / 100,
        ending=g.reason,
        transports=sum(e["event"] == "lift" for e in g.events),
    )


def probe(name, jobs):
    # The same scheduled holds go to every model. Test the contrasting 25 s
    # location and probe near the change in outcome at one-second resolution.
    cases = [(name, d, 0) for d in (0, 18, 19, 20, 21, 22, 23, 24, 25)] + [(name, 0, 25)]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(run_case, cases))
        # Predict the boundary from the observed no-hold duration. Play the
        # two adjacent controller ticks, without modifying any game variable.
        remaining = 5000 - round(rows[0]["boar_clock_s"] * 100)
        adjacent = [(name, d / 100, 0) for d in (remaining - 1, remaining)]
        rows[-2:-2] = list(pool.map(run_case, adjacent))
    if not all(e["transports"] == 11 and e["ending"] in ("complete", "coal") for e in rows):
        raise ValueError(rows)
    rows[:-1] = sorted(rows[:-1], key=lambda item: item["delay_before_s"])
    if not (rows[0]["edible"] == rows[-1]["edible"] == 5 and rows[-2]["edible"] == 4):
        raise ValueError(rows)
    return dict(
        model=name, seed=0, scope="Additional controller holds at fixed seed", runs=rows
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1, choices=range(1, 11))
    args = parser.parse_args()
    print(json.dumps(probe(variant(), args.jobs), indent=2))
