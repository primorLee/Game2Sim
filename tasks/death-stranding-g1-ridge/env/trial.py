"""Game2Sim entry points. Layout checks need only the Python standard library."""

from env.scene import describe  # noqa: F401
from policies import plans


def run(plan, seed, rules_off=()):
    from env.sim import play

    return play(getattr(plans, plan), seed, rules_off)
