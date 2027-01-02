"""Paired fair dice. Keep rule probabilities separate from robot outcomes."""

import argparse
import csv
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from functools import lru_cache
from itertools import product
from pathlib import Path
from random import Random

from env.rules import TILES, Game, schedule
from policies.plans import choice

FACES = tuple(product(range(1, 7), repeat=2))
WEIGHTS = Counter(map(sum, FACES))
FORK = (4, 5, 9)
MODES = ("win", "lose")


@lru_cache(None)
def value(opened, mode):
    """Return exact chance of shutting, expected penalty and chance of seeing the choice."""
    if not opened:
        return Fraction(1), Fraction(0), Fraction(0)
    shut = penalty = reached = Fraction(0)
    for total, count in WEIGHTS.items():
        p = Fraction(count, len(FACES))
        take = choice(opened, total, mode)
        if not take:
            penalty += p * sum(opened)
            continue
        rest = tuple(x for x in opened if x not in take)
        win, score, visit = value(rest, mode)
        shut += p * win
        penalty += p * score
        reached += p * (1 if opened == FORK and total == 9 else visit)
    return shut, penalty, reached


def play(rolls, mode):
    game = Game()
    for faces in rolls:
        game.reveal(faces)
        if not game.over:
            game.close(choice(game.open, game.roll, mode))
        if game.over:
            return game
    raise ValueError("short dice stream")


def enumerate_tails():
    counts = Counter()
    for a, b in product(FACES, repeat=2):
        rolls = schedule(0)[:6] + [a, b]
        pair = [play(rolls, mode).completed for mode in MODES]
        counts[tuple(pair)] += 1
    return counts


def trial(job):
    from env.trial import run

    seed, mode = job
    rng = Random(62000 + seed)
    rolls = schedule(seed)[:6] + [rng.choice(FACES) for _ in range(2)]
    ref = play(rolls, mode)
    result = run(
        mode, seed, faces=rolls, archive=Path("recordings/fair") / f"{mode}-{seed}.npz"
    )
    return {
        "seed": seed,
        "plan": mode,
        "tail": " ".join(f"{a}+{b}" for a, b in rolls[6:]),
        "expected": ref.events[-1]["event"],
        "expected_penalty": ref.penalty,
        "actual": result["notes"],
        "penalty": result["source_score"],
        "seconds": result["seconds"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--physics", action="store_true", help="run 64 pairs in MuJoCo")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    for mode in MODES:
        for opened in (TILES, (4, 5) if mode == "win" else (9,)):
            win, score, fork = value(opened, mode)
            print(
                mode,
                opened,
                f"shut {float(win):.8%}, penalty {float(score):.8f}, "
                f"reach choice {float(fork):.8%}",
            )
    print("Shared fair tails, completion (win, lose)", enumerate_tails(), flush=True)
    if args.physics:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            rows = list(pool.map(trial, product(range(300, 364), MODES)))
        with Path("results/fair-physics.csv").open("w", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        print(Counter((r["plan"], r["actual"]) for r in rows))
        mismatch = [
            r
            for r in rows
            if (r["expected"], r["expected_penalty"]) != (r["actual"], r["penalty"])
        ]
        print("Disagreements with rules", mismatch)
        if mismatch:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
