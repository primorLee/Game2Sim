"""Plays one game and writes down what happened. env.trial starts it for every trial.

    python -m env.play PLAN --seed 0 --out recordings/PLAN-0      in the folder of the task

Isaac Sim holds one world per process, so every game gets a process of its own. The game leaves two files: the .npz
holds the pose of everything 20 times a second, and the .json the events and the results. haul.show and haul.film make
pictures and films out of them.
"""

import argparse
import time
from pathlib import Path

import env as _  # noqa: F401  it tells Python where haul is


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("plan", help="a function of policies/plans.py")
    options.add_argument("--seed", type=int, default=0, help="what it changes is in the README")
    options.add_argument("--off", nargs="*", default=[], help="rules that do not count, see CAN_BE_OFF in haul/places")
    options.add_argument("--out", type=Path, default=Path("recordings/game"))
    chosen = options.parse_args()
    from haul.isaac.app import launch

    launch(pictures=False)
    from haul.env import Haul
    from haul.player import Stuck
    from policies import plans

    game = Haul(chosen.seed, off=chosen.off)
    docks = len(game.house.exits)
    print(f"{game.count} things worth ${game.game.first.sum():,.0f}. " + (f"Each of the {docks} docks" if docks > 1 else "The dock") + f" wants ${game.game.goal:,}")
    begun, problem = time.time(), ""
    try:
        getattr(plans, chosen.plan)(game)
    except Stuck as error:  # the game is over, or the plan does not know how to go on
        problem = "" if game.game.outcome else str(error)
        print("stops:", error)
    more = {} if game.game.outcome else {"outcome": "gave up"}
    results = game.save(chosen.out, plan=chosen.plan, problem=problem, **more)
    for event in results.pop("events"):
        name = results["valuables"][event["row"]]["name"] if event["row"] >= 0 else ""
        print(f"  {event['time']:7.2f} s  {event['what']:9s} {name:18s} {event['dollars']:8.1f} {event['note']}")
    results.pop("valuables")
    print(results)
    print(f"played in {time.time() - begun:.0f} s")


if __name__ == "__main__":
    main()
