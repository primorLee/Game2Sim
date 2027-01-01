"""Game2Sim entry point."""

import math
import os
from pathlib import Path

from policies import plans

from .layout import layout
from .rules import Game


def describe(seed):
    start = layout(seed)
    raw = start["raw"]
    gaps = [
        math.hypot(x - u, y - v)
        for j, (_, x, y) in enumerate(raw)
        for _, u, v in raw[j + 1 :]
    ]
    return {
        "objects": len(raw),
        "min_gap": min(gaps),
        "problems": [] if min(gaps) > 0.13 else ["clearance"],
        "layout": start,
    }


def run(plan, seed, rules_off=()):
    from .detect import Batch, End

    g = Game(rules_off)
    robot = Batch(seed, g)
    if folder := os.getenv("RACK_DATA"):
        path = Path(folder)
        path.mkdir(exist_ok=True, parents=True)
        tag = plan + ("_rule_off" if rules_off else "")
        robot.record = path / f"{tag}-{seed}.json.gz"
    start = layout(seed)
    g.tell("reset", layout=start)
    try:
        getattr(plans, plan)(robot)
    except End:
        pass
    return robot.result(start)
