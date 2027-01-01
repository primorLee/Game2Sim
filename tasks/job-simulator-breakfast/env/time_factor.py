"""Step 3 of the Skill: the time factor, lambda = T_r / T_g.

    python -m env.time_factor [seeds]      from the task folder, such as 20-35 (seeds for building, not reported)

T_g is the time of the winning plan in the recording, from pulling the ticket to pressing the bell.
T_r is the same with the robot, the plan "win", without our time limit. Its waits for the grill are
themselves multiplied by the factor, so the script repeats until the factor stays the same.
"""

import sys

import numpy as np

from env import rules
from env.trial import run

# s. Recording [jd] of RULES.md: ticket pulled at 0:35.5, bell pressed at 1:36.5, 61 s. Less the 6.5 s from
# 0:43.5 to 0:50 in which the player looks around the kitchen before going to the fridge: no part of the plan.
T_G = 61.0 - 6.5


def measure(seeds):
    times = []
    for seed in seeds:
        r = run("win", seed, rules_off=("time_limit",))
        t = {e["event"]: e["t"] for e in r["events"]}
        if not r["completed"]:
            raise SystemExit(f"seed {seed}: win was not served: {r['notes']}")
        times.append(t["bell pressed"] - t["ticket pulled"])
    return np.array(times)


def use(factor):
    for name in ("bacon_cooked", "bacon_burnt", "egg_cooked"):
        game = rules.NUMBERS[name][0]
        rules.NUMBERS[name] = (game, game * factor, *rules.NUMBERS[name][2:])
    rules.NUMBERS["egg_burnt"] = (None, 8.0 * factor, *rules.NUMBERS["egg_burnt"][2:])


if __name__ == "__main__":
    a, _, b = (sys.argv[1] if len(sys.argv) > 1 else "20-35").partition("-")
    seeds = range(int(a), int(b or a) + 1)
    factor = rules.TIME_FACTOR
    for _ in range(6):
        use(factor)
        t = measure(seeds)
        new = float(np.mean(t)) / T_G
        print(f"factor {factor:.2f}: T_r {np.mean(t):.1f} s (from {t.min():.1f} to {t.max():.1f}) over {len(t)} seeds, T_r / T_g = {new:.2f}")
        if abs(new - factor) < 0.05:
            break
        factor = new
    print(f"time factor: {new:.2f}, rules.TIME_FACTOR is {rules.TIME_FACTOR}")
