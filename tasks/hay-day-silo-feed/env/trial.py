"""Repository runner and recording boundary."""

from env import layout as layouts
from env.layout import layout
from env.rules import HZ
from policies import plans


def describe(seed):
    return layouts.describe(seed)


def run(plan, seed, rules_off=()):
    from env.record import save
    from env.sim import Sim, Stop, Tools

    s = Sim(layout(seed), rules_off)
    g = s.game
    try:
        policy = getattr(plans, plan)
        if policy in (plans.win, plans.lose, plans.shortcut):
            policy(Tools(s), s.cfg["crops"])
        else:
            policy(Tools(s))
        g.finish("stopped")
    except Stop:
        pass
    finally:
        if s.renderer is not None:
            s.renderer.close()
        if s.frames[-1][0] != g.tick:
            s.save("stop")
        save(s, plan, seed, rules_off)
    return {
        "completed": g.end == "success",
        "timed_out": g.end == "watchdog",
        "seconds": g.tick / HZ,
        "source_score": g.queued,
        "benchmark_score": 25 * g.queued,
        "start": [s.cfg, s.start],
        "events": g.events,
        "notes": f"{g.end}, {len(g.admitted)} admitted, {g.queued} orders",
    }
