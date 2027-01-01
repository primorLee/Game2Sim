"""Game2Sim entry point. All scores come from the physical trial."""

import os

from env.layout import describe as describe
from env.layout import layout
from env.rules import Game
from policies import plans


def run(plan, seed, rules_off=()):
    from env.agent import tools
    from env.physics import Bench
    from env.record import Record

    fixture = layout(seed)
    game = Game(rules_off, fixture["request"], fixture["colors"])
    out = os.environ.get("R5_RECORDINGS")
    scripted = plan in ("win", "lose", "shortcut", "wrong_color")
    policy = getattr(plans, plan) if isinstance(plan, str) else plan
    record = None
    if out and isinstance(plan, str) and plan.isidentifier():
        suffix = (
            "_rule_off"
            if game.off == {"slot_order"}
            else "".join("_" + name + "_off" for name in sorted(game.off))
        )
        record = Record(out, plan + suffix, seed)
    try:
        robot = Bench(fixture, game, record)
        if scripted:
            policy(robot)
        else:
            with tools(robot) as public:
                policy(public)
        if not game.over:
            robot.wait_for_end()
    finally:
        if record:
            record.close()
    return dict(
        completed=game.completed,
        timed_out=game.timed_out,
        seconds=game.seconds,
        source_score=game.score,
        benchmark_score=20 * game.progress,
        start=robot.start,
        events=game.events,
        notes="Scripted with state access" if scripted else "Public tools",
    )
