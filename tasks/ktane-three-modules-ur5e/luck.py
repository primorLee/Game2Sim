"""How often a player solves Memory who remembers nothing, worked out from the rules alone. No simulator. Needs numpy.

    python luck.py                 the player with the digit on the display, and the best one that a short search finds
    python luck.py --starts 1500   a longer search
    python luck.py --keep          also writes the best player of our seeds into policies/no_memory.json, from which the plan no_memory plays

Such a player follows the manual wherever it names a key outright. Where it asks for an earlier key, the player sees only the stage, the display, and the four labels.
So the player is a table: a position for each stage, display, and order of the labels. The chance of a table is exact, because every state of a round is followed.
The search changes one stage at a time to what is best while the others stay as they are. It finds the top of a hill, and not surely the highest one.
So its number is a player that we know, and no proof that there is no better one.

A bomb explodes at the third strike, and Memory starts again with new numbers after each one. So a player without any other mistake has three tries.
"""

import argparse
import itertools
import json
from pathlib import Path

import numpy as np

from env import layout as lay
from env.manual import KEYS, MEMORY, STAGES, key_of_the_digit, looks_back, right_key

ORDERS = list(itertools.permutations(range(1, KEYS + 1)))
LATER = range(2, STAGES + 1)
KEPT = Path(__file__).resolve().parent / "policies" / "no_memory.json"


class Rounds:
    """Every way a round can go, with its chance. `ours`: the first key at each of its three places equally often, later only displays that look back, and no round that the digit on the display gets through, as in env/layout.py."""

    def __init__(self, ours):
        states, self.steps = {}, {}
        for display, order in itertools.product(MEMORY[1], ORDERS):
            at = MEMORY[1][display][1]
            state = ((at, order[at - 1]), None, None, None, True)
            states[state] = states.get(state, 0) + (1 / 3 / sum(number == at for _, number in MEMORY[1].values()) if ours else 1 / len(MEMORY[1])) / len(ORDERS)
        number, self.start = {state: k for k, state in enumerate(states)}, np.array(list(states.values()))
        for stage in LATER:
            shown = [d for d in MEMORY[stage] if MEMORY[stage][d][0].endswith(" of") or not ours]
            rows, after = [], {}
            for state, k in number.items():
                book = {at + 1: pressed for at, pressed in enumerate(state[:4]) if pressed}
                for d, (o, order) in itertools.product(shown, enumerate(ORDERS)):
                    view = {"stage": stage, "display": d, "labels": list(order)}
                    right = right_key(view, book)
                    luck = state[4] and (not looks_back(view) or key_of_the_digit(view) == right)
                    if ours and stage == STAGES and luck:
                        continue
                    new = (*((right, order[right - 1]) if at + 1 == stage else pressed for at, pressed in enumerate(state[:4])), luck and ours)
                    if stage == 4:  # the places are no longer needed
                        new = (*((0, pressed[1]) for pressed in new[:4]), new[4])
                    rows.append((k, (d - 1) * len(ORDERS) + o, right - 1, after.setdefault(new if stage < STAGES else "end", len(after)), 1 / len(shown) / len(ORDERS)))
            before, seen, right, then, share = map(np.array, zip(*rows))
            self.steps[stage] = before, seen, right, then, share, len(after)
            number = after
        self.kept = 1.0
        self.kept = self.chance(None)  # the share of the draws that env/layout.py keeps

    def chance(self, table):
        """How often a table gets through. None is a player who is always right."""
        now = self.start
        for stage, (before, seen, right, then, share, many) in self.steps.items():
            hit = np.ones(len(seen), bool) if table is None else table[stage][seen] == right
            now = np.bincount(then[hit], now[before[hit]] * share[hit], many)
        return now.sum() / self.kept

    def climb(self, table):
        """Makes a table better until no single stage can be improved."""
        best = -1.0
        while (now := self.chance(table)) > best + 1e-12:
            best, to_go = now, {STAGES: np.ones(1)}
            for stage in reversed(LATER[1:]):
                before, seen, right, then, share, _ = self.steps[stage]
                hit = table[stage][seen] == right
                to_go[stage - 1] = np.bincount(before[hit], share[hit] * to_go[stage][then[hit]], self.steps[stage - 1][5])
            now = self.start
            for stage, (before, seen, right, then, share, many) in self.steps.items():
                table[stage] = np.bincount(seen * KEYS + right, now[before] * share * to_go[stage][then], KEYS * len(ORDERS) * KEYS).reshape(-1, KEYS).argmax(1)
                hit = table[stage][seen] == right
                now = np.bincount(then[hit], now[before[hit]] * share[hit], many)
        return best


def digit(stage, display, order):
    """The player of our losing plan, as an entry of a table."""
    view = {"stage": stage, "display": display, "labels": list(order)}
    return (key_of_the_digit(view) if looks_back(view) else right_key(view, {})) - 1


def search(rounds, starts, dice):
    """The best table from many starts. Two of three starts are a habit for each display: one position, or one label."""
    top, kept = 0.0, None
    for _ in range(starts):
        habit, table = dice.integers(3), {}
        for stage in LATER:
            pick = dice.integers(1, KEYS + 1, KEYS)
            table[stage] = dice.integers(0, KEYS, KEYS * len(ORDERS)) if habit == 0 else np.array([pick[d] - 1 if habit == 1 else order.index(pick[d]) for d in range(KEYS) for order in ORDERS])
        chance = rounds.climb(table)
        if chance > top:
            top, kept = chance, table
    return top, kept


def wins(table, seed):
    """Whether a player without memory solves Memory of a seed within three tries."""
    for views in lay.layout_of(seed)["bomb"]["memory"]:
        book, fine = {}, True
        for view in views:
            right = right_key(view, book)
            if view["stage"] > 1:
                fine = fine and table[view["stage"]][(view["display"] - 1) * len(ORDERS) + ORDERS.index(tuple(view["labels"]))] + 1 == right
            book[view["stage"]] = right, view["labels"][right - 1]
        if fine:
            return True
    return False


def main():
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("--starts", type=int, default=100)
    asked.add_argument("--keep", action="store_true")
    asked = asked.parse_args()
    starts, three = asked.starts, lambda p: f"{100 * p:5.2f}% in one try, {100 * (1 - (1 - p) ** 3):5.2f}% in three"
    for name, ours in (("any display, as the game seems to do", False), ("our seeds: only displays that look back", True)):
        rounds = Rounds(ours)
        plain = {stage: np.array([digit(stage, d, order) for d in MEMORY[stage] for order in ORDERS]) for stage in LATER}
        top, table = search(rounds, starts, np.random.default_rng(0))
        print(f"{name}. {100 * rounds.kept:.1f}% of the draws are kept\n    the digit on the display        {three(rounds.chance(plain))}\n    the best of {starts:5d} starts        {three(top)}", flush=True)
    if asked.keep:
        KEPT.write_text(json.dumps({"chance_in_one_try": round(top, 6), "positions": {stage: "".join(str(at + 1) for at in table[stage]) for stage in LATER}}, indent=1) + "\n", encoding="utf-8")
    won = [seed for seed in range(100, 180) if wins(table, seed)]
    print(f"of the seeds 100 to 179, the best player solves Memory on {len(won)}: {won}")


if __name__ == "__main__":
    main()
