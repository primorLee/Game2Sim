"""Seeded greenhouse row, dimensions in metres."""
from itertools import combinations
from random import Random

X, Z = .49, .62
START = -1.17
OFFSET = .092
PAIRS = list(combinations(range(5), 2))


def layout(seed):
    rng = Random(seed)
    # Reserve 9000..9099 for the alignment control.
    pair = PAIRS[0] if 9000 <= seed < 9100 else PAIRS[1 + seed % 9]
    return [((i - 2) * .4 + rng.uniform(-.012, .012), rng.uniform(-.002, .002),
             2 if i in pair else 1) for i in range(5)]


def describe(seed):
    beds = layout(seed)
    gap = min(b[0] - a[0] for a, b in zip(beds, beds[1:]))
    problems = []
    if gap <= .37:
        problems.append("beds overlap")
    if any(abs(y) > .84 or abs(dx) > .003 for y, dx, price in beds):
        problems.append("outside docking or finger range")
    return dict(layout=beds, objects=len(beds), min_gap_m=gap,
                way_m=beds[-1][0] - START, problems=problems)
