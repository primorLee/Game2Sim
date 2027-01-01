"""Run a seeded episode. Only this entry point needs the physics dependencies."""

from env.scene import describe  # noqa: F401  public hook for the layout scanner
from policies import plans


def run(plan, seed, rules_off=()):
    from env.sim import play

    return play(getattr(plans, plan), seed, rules_off)
