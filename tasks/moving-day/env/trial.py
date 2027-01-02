"""Game2Sim adapter for one deterministic courtyard."""
import numpy as np

from .house import width_for
from .move import END, ROWS, Move, smooth
from policies.plans import play


def placed(env, i):
    body = env.d.body(f"table{i}")
    return bool(
        np.linalg.norm(body.xpos - [END, ROWS[i], 0.781]) < 0.025
        and np.linalg.norm(body.cvel) < 0.01
        and abs(body.xquat[0]) > 0.999
    )


def run(plan, seed, rules_off=()):
    if set(rules_off) - {"require_bedding"}:
        raise ValueError(rules_off)
    env = Move(width=width_for(seed))
    start = {"width": env.width, "pickup_x": env.start, "robots": env.xy.tolist(), "rows": list(ROWS)}
    events = []
    try:
        deliveries, seconds = play(env, plan)
    except ValueError as exc:
        if str(exc) != "Route intersects the wall":
            raise
        events.append({"t": env.d.time, "event": "wall_route_rejected"})
        deliveries, seconds = env.events, env.d.time
    for tables, t in deliveries:
        events.append({"t": t, "event": "delivery", "tables": tables})
    for t, table, axis in env.turns:
        events.append(dict(t=t, event="tandem", table=table, axis_x=axis))
    events.sort(key=lambda e: e["t"])
    count = sum(placed(env, i) for i in env.done)
    made = bool(env.cloth and smooth(env.after) and env.cloth.gap < 0.04)
    if made:
        events.append({"t": seconds, "event": "quilt_spread", "coverage": env.after["coverage"]})
    complete = count == 5 and (made or "require_bedding" in rules_off)
    return dict(completed=complete, timed_out=False, seconds=seconds,
                source_score=count + int(made), benchmark_score=1 / (1 + seconds) if complete else 0,
                start=start, events=events, notes=f"{count} tables placed, bedding={made}")
