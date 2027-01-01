"""Entry point for the repository runner."""

from env.layout import describe as describe
from env.layout import layout
from env.rules import LIMIT
from policies import plans


def play(plan, seed, rules_off=()):
    from env.sim import Finished, Sim, Tools

    sim = Sim(layout(seed), rules_off)
    try:
        getattr(plans, plan)(Tools(sim))
        if not sim.game.done:
            sim.game.log("gave_up")
    except Finished:
        pass
    finally:
        # A policy can stop between two 20 Hz snapshots, including a failed attempt.
        if sim.game.tick != sim.frames[-1][0]:
            sim.save("stop")
        if sim.renderer is not None:
            sim.renderer.close()
        from env.record import save

        save(sim, plan, seed, rules_off)
    return sim


def run(plan, seed, rules_off=()):
    s = play(plan, seed, rules_off)
    g = s.game
    return {
        "completed": g.completed,
        "timed_out": g.tick >= LIMIT,
        "seconds": g.tick / 100,
        "source_score": sum(g.units[i] for i in g.delivered),
        "benchmark_score": g.score,
        "start": [s.beds, s.frames[0][1].tolist()],
        "events": g.events,
        "notes": f"{len(g.delivered)} delivered",
    }
