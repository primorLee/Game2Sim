"""Run one fresh layout for each possible pair of premium stations.

Run from the task directory. The camera needs OpenGL. Logs go to recordings/,
separate from the official trials and their traces.
"""

import csv
import sys
from itertools import combinations

from env.trial import play


def compare(seed):
    vision = play("camera", seed)
    sweep = play("lose", seed)
    if vision.beds != sweep.beds:
        raise ValueError(f"seed {seed}: different starting layouts")
    pair = tuple(i for i, bed in enumerate(vision.beds) if bed[2] == 2)
    row = [seed, *pair]
    for sim in (vision, sweep):
        game = sim.game
        order = [e["plot"] for e in game.events if e["event"] == "harvest"]
        row += [
            "-".join(map(str, order)),
            len(game.delivered),
            game.score,
            int(game.completed),
        ]
    return pair, row


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "seed",
            "premium_a",
            "premium_b",
            *[
                f"{plan}_{field}"
                for plan in ("camera", "sweep")
                for field in ("order", "delivered", "score", "won")
            ],
        ]
    )
    seen = set()
    for seed in (9001, *range(360, 369)):
        pair, row = compare(seed)
        seen.add(pair)
        writer.writerow(row)
        sys.stdout.flush()
    if seen != set(combinations(range(5), 2)):
        raise ValueError("incomplete pair coverage")


if __name__ == "__main__":
    main()
