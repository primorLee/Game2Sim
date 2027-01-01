"""Game2Sim entry point."""

import math
import os
from pathlib import Path

from policies import plans

from .layout import faults, layout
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
        "problems": faults(start),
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
    from .agent import Player

    interface = (
        robot
        if plan in ("win", "lose", "shortcut")
        else Player(
            robot,
            "Deliver five cooked portions from the iron rack to the serving tray before they burn.",
        )
    )
    try:
        getattr(plans, plan)(interface)
    except End:
        pass
    finally:
        robot.close()
    return robot.result(start)
