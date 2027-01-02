"""Compares the rounds played by calculation with rounds that were simulated, and chooses the seeds: python -m pilot.scan

pilot/scan.csv holds both plans on seeds 0 to 159 in the simulator, played without the opening clock by
python -m pilot.scan play. The clock only ends a round, so a round is won if all its dishes were warm and the last one was served before the clock.
From these seeds come the 16 of the table: the first ones on which the winning plan wins, the losing plan serves everything in time but something cold, and cooking one pot at a
time is too slow.
"""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env.quick import play
from env.rules import NUMBERS
from policies import plans

FILE = Path(__file__).with_name("scan.csv")


def simulate(job):
    """One round in the simulator, as a row of the file."""
    from env.skills import Over
    from env.world import World
    seed, plan = job
    w = World(seed, off=("opening_clock",))
    try:
        getattr(plans, plan)(w)
    except Over:
        pass
    g = w.game
    taken, served = [str(e["pot"]) for e in g.events if e["event"] == "taken"], [e["t"] for e in g.events if "served" in e["event"] and "pot" in e]
    return [seed, plan, " ".join(g.dishes), "".join(taken), " ".join(str(s) for s in g.served), g.score, g.completed, round(max(served, default=0), 2), w.bumps]


if __name__ == "__main__":
    if sys.argv[1:] == ["play"]:
        with ProcessPoolExecutor(6) as pool, open(FILE, "w", encoding="utf-8", newline="") as file:
            out = csv.writer(file, lineterminator="\n")
            out.writerow(["seed", "plan", "dishes", "order", "served", "portions", "all_warm", "last_served", "bumps"])
            for row in pool.map(simulate, [(s, p) for s in range(160) for p in ("win", "lose")]):
                out.writerow(row)
                file.flush()
    clock, seeds = NUMBERS["opening_seconds"][1], range(160)
    same, total, late, won, in_time = 0, 0, 0.0, {}, {}
    with open(FILE, encoding="utf-8") as file:
        for row in csv.DictReader(file):
            game = play(getattr(plans, row["plan"]), int(row["seed"]), off=("opening_clock",))
            order = "".join(str(e["pot"]) for e in game.events if e["event"] == "taken")
            total, same = total + 1, same + (order == row["order"] and " ".join(game.served) == row["served"])
            late = max(late, abs(game.seconds - float(row["last_served"])))
            key = int(row["seed"]), row["plan"]
            in_time[key] = float(row["last_served"]) <= clock
            won[key] = row["all_warm"] == "True" and in_time[key]
    print(f"the same order and the same dishes in {same} of {total} rounds, the end at most {late:.2f} s apart")
    print(f"simulated, with a clock of {clock:g} s: winning plan {sum(won[s, 'win'] for s in seeds)}, losing plan {sum(won[s, 'lose'] for s in seeds)} of {len(seeds)}")
    for name in ("one_by_one", "slow_first"):
        for s in seeds:
            won[s, name] = play(getattr(plans, name), s).completed
        print(f"calculated: {name} {sum(won[s, name] for s in seeds)} of {len(seeds)}")
    decides = [s for s in seeds if won[s, "win"] and in_time[s, "lose"] and not won[s, "lose"]]
    left = [s for s in decides if not won[s, "one_by_one"]]
    print(f"the order decides on {len(decides)}, and on {len(left)} of them one pot at a time is too slow. The first 16 are {left[:16]}")
    table = json.loads(Path("task.json").read_text())["seeds"]
    print(f"task.json has {table}. Of these, slow_first wins {sum(won[s, 'slow_first'] for s in table)}")
