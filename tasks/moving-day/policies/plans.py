"""Schedules for the variable-width doorway."""
import math

from env.house import ROWS, PAIR_WIDTH


def play(env, plan):
    if plan == "cut_through_wall":
        env.segment({0: (2.0, -2.0, 0.0)}, "DIRECT")
        return env.events, env.d.time
    if plan not in {"parallel", "serial", "tables_only"}:
        raise ValueError(plan)
    env.go({}, "READY", 0.45)
    env.job({0: (0, 1)})
    env.go({i: (1.61, env.xy[i, 1], math.pi) for i in (0, 1)}, "CLEAR")
    env.go(
        {i: (1.61, ROWS[1] + (2 * i - 1) * 1.169, math.pi) for i in (0, 1)},
        "RETURN",
    )
    env.go({i: (-1.8, env.xy[i, 1], math.pi) for i in (0, 1)}, "RETURN")
    env.job({1: (0, 1)})
    env.go({i: (1.68, env.xy[i, 1], math.pi) for i in (0, 1)}, "CLEAR")
    env.go({0: (1.68, -1.59, math.pi), 1: (1.68, 1.59, math.pi)}, "RETURN")
    env.go({0: (env.start - 0.67, -1.59, math.pi), 1: (env.start - 0.67, 1.59, math.pi)}, "RETURN")
    if plan != "serial" and env.width >= PAIR_WIDTH:
        env.job({2: (0,), 3: (1,)})
    else:
        env.job({2: (0,)})
        env.job({3: (1,)})
    env.go({0: (1.7, 0, math.pi), 1: (1.8, 1.55, 0)}, "CLEAR")
    env.go({0: (-2.2, 0, math.pi), 1: (3.62, 1.55, 0)}, "RETURN")
    env.go({0: (-2.2, -0.69, math.pi)}, "APPROACH")
    env.go({0: (env.start - 0.67, -0.69, math.pi)}, "APPROACH")
    env.job({4: (0,)})
    env.go({0: (1.61, -1.6, 0)}, "CLEAR")
    env.go({0: (3.68, -1.6, 0)}, "BEDROOM")
    assert len(env.done) == 5
    if plan == "tables_only":
        return env.events, env.d.time
    env.spread()
    print(
        "Door crossings",
        env.passages,
        "minimum foot clearance",
        env.min_clearance,
    )
    env.go({}, "COMPLETE", 0.5)
    return env.events, env.d.time - 0.5
