"""Whole evenings on layouts that were not used to choose the length of the evening: python -m pilot.fresh 400-415"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

FREE = len(sys.argv) > 2  # any second word: evenings without an end, to measure how long each plan needs
CASES = (("win", ()), ("lose", ()), ("lose", ("blood_moon",)), ("shortcut", ()), ("shortcut", ("repair_needs_wood",)))


def one(job):
    plan, off, seed = job
    from env.world import Over, World
    from policies import plans
    world = World(seed, off=off, limit=600.0, moon_seconds=0 if FREE else None)
    try:
        getattr(plans, plan)(world)
        plans.nothing(world)
    except Over:
        pass
    g = world.game
    return {"plan": plan, "off": list(off), "seed": seed, "completed": g.completed, "seconds": round(g.seconds, 1), "whole": round(g.done() * len(g.missing) / 100), "bumps": world.bumps, "own": world.own,
            "dropped": sum(e["event"] in ("fell_out", "came_loose") for e in g.events) + len(g.wood) - (len(world.slot_of)), "full": sum(e["event"] == "struck_full_block" for e in g.events), "without_wood": sum(e["event"] == "struck_without_wood" for e in g.events)}


if __name__ == "__main__":
    a, b = (int(n) for n in sys.argv[1].split("-"))
    with ProcessPoolExecutor(8) as pool:
        rows = list(pool.map(one, [(plan, off, seed) for plan, off in CASES for seed in range(a, b + 1)]))
    for plan, off in CASES:
        mine = [r for r in rows if r["plan"] == plan and r["off"] == list(off)]
        times, whole = [r["seconds"] for r in mine], sorted({r["whole"] for r in mine})
        print(plan, "without " + off[0] if off else "", "completed", sum(r["completed"] for r in mine), "of", len(mine), "from", min(times), "to", max(times), "s, whole blocks", whole,
              "bumps", sum(r["bumps"] for r in mine), "own", sum(r["own"] for r in mine), "lost", sum(r["dropped"] for r in mine), "blows on full blocks", sum(r["full"] for r in mine))
    with open(f"pilot/{'evening' if FREE else 'fresh'}-{a}-{b}.json", "w") as f:
        json.dump(rows, f, indent=1)
