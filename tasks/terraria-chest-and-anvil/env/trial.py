"""Entry point for the Game2Sim runner."""

import math
import os
from pathlib import Path

from policies import plans

from .layout import faults, layout
from .rules import Game


def describe(seed):
    cfg = layout(seed)
    raw = list(cfg["initial"].values())
    gap = min(
        math.hypot(x - u, y - v)
        for i, (x, y) in enumerate(raw)
        for u, v in raw[i + 1 :]
    )
    return {"objects": len(raw), "min_gap": gap, "problems": faults(cfg), "layout": cfg}


def run(plan, seed, rules_off=()):
    from .detect import End, Forge

    g = Game(rules_off)
    bot = Forge(seed, g)
    if folder := os.getenv("SMITH_DATA"):
        folder = Path(folder)
        folder.mkdir(exist_ok=True, parents=True)
        bot.record = folder / (
            plan + ("_rule_off" if rules_off else "") + f"-{seed}.json.gz"
        )
    g.tell("reset", layout=bot.cfg)
    from .agent import Player

    interface = (
        bot
        if plan in ("win", "lose", "shortcut")
        else Player(
            bot,
            "Smelt three iron bars, craft a wooden chest and an anvil, and place both on the output mat.",
        )
    )
    try:
        getattr(plans, plan)(interface)
    except End:
        pass
    finally:
        bot.close()
    if not g.over:
        g.end("unfinished")
    return bot.result()
