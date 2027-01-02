"""How far luck and fixed habits get, without comparing the ways of the cars. Plays nothing: it only counts layouts.

    python luck.py                # seeds 300 to 499
    python luck.py 300 316        # other seeds, from the first up to but without the last

env/habits.py says what a habit is. We picked the habits that no board may give in to by looking at other boards than these. With 8000 habits and
200 boards, some habit always looks good by accident. So the last lines take the best habit on one half of the boards, and try it on the other half.
"""

import sys

from env import layout as lay
from env.habits import FEATURES, FIRST, SECOND, WEIGHED, least, look, measures, most, value
from env.track import spacing

NAMED = {
    "fewest pieces, no matter in which order": (least("pieces"), None),
    "as many pieces as possible": (most("pieces"), None),
    "the shortest way for car 1": (least("way of car 1"), None),
    "the shortest way for car 1, and then the fewest pieces": (least("way of car 1"), least("pieces")),
    "the longest way for car 3": (most("way of car 3"), None),
    "the longest way for car 3, and then the fewest pieces": (most("way of car 3"), least("pieces")),
    "car 1 as far ahead of car 3 as possible": ((1, 0, -1), None),
    "the shortest ways in all": (least("all ways together"), None),
    "the largest gaps between the cars": (most("smallest gap between two cars"), None),
    "car 3 always comes from the side": (most("switches entered from the side on the way of car 3"), None),
    "car 1 never comes from the side": (least("switches entered from the side on the way of car 1"), None),
}


def board(seed):
    plan = lay.layout_of(seed)
    found = lay.layouts_for(plan)
    return [look(flow, far, n, plan["starts"], plan["exit_row"]) for n, far, flow in found], [lay.right_order(far, lay.CAR_LONG) for _, far, _ in found]


def chances(rows, right):
    """The chance of every habit on one board, first step by first step."""
    seconds = [[value(step, row) for row in rows] for step in SECOND]
    out = []
    for first in FIRST:
        values = [value(first, row) for row in rows]
        edge = min(values) + 1e-4
        left = [i for i, v in enumerate(values) if v <= edge]
        if not any(right[i] for i in left):
            out += [0.0] * len(SECOND)
            continue
        for numbers in seconds:
            edge = min(numbers[i] for i in left) + 1e-4
            taken = [right[i] for i in left if numbers[i] <= edge]
            out.append(sum(taken) / len(taken))
    return out


PART = {  # a part of the rule, or a rule that sounds like it. `low` holds the fewest pieces, and the shortest way of each car on this board
    "any layout that connects all cars": lambda row, low: True,
    "any of those in which no cars run into each other": lambda row, low: spacing(row[1:4]) >= lay.CAR_LONG,
    "any in which car 1 arrives first": lambda row, low: row[1] < min(row[2:4]),
    "any in which car 3 arrives last": lambda row, low: row[3] > max(row[1:3]),
    "any but the ones with the fewest pieces": lambda row, low: row[0] > low[0],
    "any with one piece more than the fewest": lambda row, low: row[0] == low[0] + 1,
    "any with two pieces more than the fewest": lambda row, low: row[0] == low[0] + 2,
    "any in which at least one car makes a detour": lambda row, low: any(a > b + 1e-4 for a, b in zip(row[1:4], low[1:])),
    "any in which car 1 makes no detour, and another car does": lambda row, low: row[1] < low[1] + 1e-4 and any(a > b + 1e-4 for a, b in zip(row[2:4], low[2:])),
    "any in which car 3 makes a detour": lambda row, low: row[3] > low[3] + 1e-4,
}


def given(boards, fits):
    """The share of right layouts among those that fit, as a mean over the boards."""
    out = []
    for rows, right in boards:
        low = [min(column) for column in list(zip(*rows))[:4]]
        able = [r for row, r in zip(rows, right) if fits(row, low)]
        out.append(sum(able) / len(able) if able else 0.0)
    return sum(out) / len(out)


def told(habit):
    def step(s):
        if s is None:
            return "any"
        if len(s) == 3:
            return "least " + " + ".join(f"{w} x way {k}" for k, w in enumerate(s, 1) if w)
        return ("least " if s[1] > 0 else "most ") + s[0]
    return f"{step(habit[0])}, and then {step(habit[1])}"


def count(seeds):
    boards = [board(seed) for seed in seeds]
    table = [chances(*b) for b in boards]
    habits = [(a, b) for a in FIRST for b in SECOND]
    mean = lambda some: [sum(column) / len(some) for column in zip(*some)]
    every, half = mean(table), len(table) // 2
    kinds = {"blind": [k for k, habit in enumerate(habits) if not measures(habit)], "measuring": [k for k, habit in enumerate(habits) if measures(habit)]}
    one, two = mean(table[:half]), mean(table[half:])
    return {"boards": len(boards), "layouts": [len(rows) for rows, _ in boards], "part": {name: given(boards, fits) for name, fits in PART.items()}, "habits": habits, "every": every,
            "best": {kind: max(every[k] for k in some) for kind, some in kinds.items()}, "kinds": kinds,
            "halves": {kind: [(habits[k], here[k], there[k]) for here, there in ((one, two), (two, one)) for k in [max(some, key=here.__getitem__)]] for kind, some in kinds.items()},
            "named": {name: every[habits.index(habit)] for name, habit in NAMED.items()}}


def main():
    first, last = map(int, sys.argv[1:3]) if len(sys.argv) > 2 else (300, 500)
    got = count(range(first, last))
    per = lambda x: f"{100 * x:5.1f} %"
    print(f"{got['boards']} boards, {min(got['layouts'])} to {max(got['layouts'])} layouts each, {sum(got['layouts']) / got['boards']:.0f} on average. Chance to win:")
    for name, share in [*got["part"].items(), *got["named"].items()]:
        print(per(share), "", name)
    print(f"All {len(got['habits'])} habits ({len(FEATURES)} features, {len(WEIGHED)} sums of ways):")
    for kind, some in got["kinds"].items():
        print(f"the best of {len(some)} {kind} habits:")
        for i in sorted(some, key=lambda i: -got["every"][i])[:4]:
            print(per(got["every"][i]), "", told(got["habits"][i]))
        for habit, here, there in got["halves"][kind]:
            print(f"{per(there)}  on the other half of the boards, for the best one of one half ({100 * here:.1f} % there): {told(habit)}")


if __name__ == "__main__":
    main()
