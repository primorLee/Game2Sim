"""Game2Sim entry point. Layout inspection needs only the standard library."""

import math

from .layout import faults, layout
from .rules import Game


def describe(seed):
    cfg = layout(seed)
    raw = list(cfg["initial"].values())
    gap = min(math.hypot(x - u, y - v) for i, (x, y) in enumerate(raw) for u, v in raw[i + 1 :])
    return {
        "objects": len(raw),
        "min_gap": gap,
        "base_x": cfg["base"],
        "problems": faults(cfg),
        "layout": cfg,
    }


def run(plan, seed, rules_off=()):
    from policies import plans

    from .detect import Hearth
    from .pipeline.agent import Player
    from .pipeline.session import End, variant

    game = Game(rules_off)
    bot = Hearth(variant(), seed, game)
    bot.begin(plan, rules_off)
    interface = bot if plan in ("win", "lose", "shortcut") else Player(bot)
    try:
        getattr(plans, plan)(interface)
        if not game.over:
            game.end("unfinished")
    except End:
        pass
    except Exception:
        game.end("interrupted")
        raise
    finally:
        bot.close()
    return bot.result()
