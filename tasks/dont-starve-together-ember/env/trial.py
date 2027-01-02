"""Expose Night Watch to the Game2Sim trial runner."""
from .watch import DAWN, run as simulate, scene


def run(plan, seed, rules_off=()):
    if plan not in {"guard", "nearest", "one_round", "nothing"}:
        raise ValueError(plan)
    if set(rules_off) - {"fire_expiry"}:
        raise ValueError(rules_off)
    result = simulate(seed, plan, enforce_expiry="fire_expiry" not in rules_off, record=False)
    completed = result["lost"] == -1 and result["end"] >= DAWN
    events = [
        dict(t=t, event="refuel", camp=camp, log=log)
        for t, camp, log in result["events"]
    ]
    events.append(dict(t=round(result["end"], 3),
                       event="dawn" if completed else "fire_out",
                       camp=result["lost"], survivors=result["survivors"]))
    return dict(completed=completed, timed_out=False, seconds=result["end"],
                source_score=result["survivors"], benchmark_score=min(1.0, result["end"] / DAWN),
                start=scene(seed), events=events, notes=f"{len(events) - 1} logs delivered")
