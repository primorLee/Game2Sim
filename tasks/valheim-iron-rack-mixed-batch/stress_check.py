"""Physical challenges on the same seed-zero bench, separate from the trial table.

Run the entire mixed order after delaying the first lox by one of two adjacent
tick counts. Also test lighting the hearth with all five bays preloaded. Both
protocols use the same actuator controller and unmodified physical detectors.
"""

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import patch

from env.detect import Hearth
from env.layout import BAYS, DRAWER, FIRE, GRATE, PORTIONS, PRESS
from env.pipeline.agent import Player
from env.pipeline.hardware import DECK
from env.pipeline.session import End, variant
from env.rules import RECIPES, Game
from policies.plans import PAD_SHIFT, Cook, prepare_pads


def delay_lox(sim, ticks):
    c = Cook(sim)
    c.light()
    c.take("B1")
    c.take("L1")
    c.wait_for("B1")
    c.take("B1", True)
    c.wait_for("L1")
    if ticks:
        Player(sim).hold(ticks / 100)
    c.take("L1", True)
    for n in ("L2", "B2", "L3"):
        c.take(n)
    for n in ("B2", "L2", "L3"):
        c.wait_for(n)
        c.take(n, True)


def preload(sim, wait_for_lox):
    c = Cook(sim)
    c.pull(DRAWER)
    c.transfer("wood", "feed", (FIRE, -0.406))
    c.push(FIRE)
    c.require(c.g.ready, "feed_missed")
    prepare_pads(c.r, c.key)
    for n in PORTIONS:
        i = sim.cfg["columns"][n]
        c.transfer(n, "rack", BAYS[i], DECK + GRATE, offset=PAD_SHIFT[c.key])
    c.require(not c.g.fire and not any(c.g.heat.values()), "hot_start")
    c.press(PRESS)
    c.require(c.g.fire and len(c.g.active) == 5, "missing_bay")
    c.wait_for("L1" if wait_for_lox else "B1")
    for name in ("B1", "B2", "L1", "L2", "L3"):
        c.wait_for(name)
        c.take(name, True)


def evaluate(job):
    key, protocol, param = job
    sim = Hearth(key, 0, Game())
    with patch.dict(os.environ, TRIAL_RECORDINGS=""):
        sim.begin(protocol, ())
    try:
        if protocol == "delay_lox":
            delay_lox(sim, param)
        else:
            preload(sim, bool(param))
    except End:
        pass
    finally:
        sim.close()
    g = sim.game
    return dict(
        protocol=protocol,
        extra_hold_s=param / 100 if protocol == "delay_lox" else 0,
        first_cue="L1" if protocol == "preload" and param else "B1",
        edible=g.score,
        points=g.benchmark,
        outcome=g.reason,
        seconds=g.ticks / 100,
        lifts=sum(e["event"] == "lift" for e in g.events),
        heat_s={name: v / 100 for name, v in g.heat.items()},
        states=g.state.copy(),
        events=[
            e
            for e in g.events
            if e["event"]
            in {
                "pull",
                "push",
                "lit",
                "press",
                "on_heat",
                "off_heat",
                "cooked",
                "burn",
                "plated",
                "fault",
                "lost_grip",
            }
        ],
    )


def run(key, jobs):
    base = evaluate((key, "delay_lox", 0))
    boundary = RECIPES["L"][1] - round(base["heat_s"]["L1"] * 100)
    todo = [
        (key, "delay_lox", boundary - 1),
        (key, "delay_lox", boundary),
        (key, "preload", 0),
        (key, "preload", 1),
    ]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = [base, *pool.map(evaluate, todo)]
    if [x["heat_s"]["L1"] for x in rows[1:3]] != [119.99, 120]:
        raise AssertionError("The two holds must straddle the lox limit")
    for x, expected in zip(rows, (set(), set(), {"L1"}, set(), {"B1", "B2"})):
        n = len(PORTIONS) - len(expected)
        if (
            x["lifts"] != 11
            or x["edible"] != n
            or x["points"] != 20 * n
            or x["outcome"] != ("coal" if expected else "complete")
            or x["states"]
            != {k: "coal" if k in expected else "cooked" for k in PORTIONS}
        ):
            raise AssertionError(x)
        if x["protocol"] == "preload":
            (lit,) = [e["t"] for e in x["events"] if e["event"] == "lit"]
            initial = [
                e
                for e in x["events"]
                if e["event"] == "on_heat" and e["t"] == lit and e["exposure"] == 0
            ]
            if {e["item"] for e in initial} != set(PORTIONS) or {
                e["bay"] for e in initial
            } != set(range(5)):
                raise AssertionError("All five timers must start on the ignition tick")
    return dict(model=key, seed=0, trials=rows)


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    print(json.dumps(run(variant(), arg.parse_args().jobs), indent=2))
