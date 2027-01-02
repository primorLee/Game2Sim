"""The rules of the game: what a level holds, what a bump costs, how much has to be brought.

The numbers are those of R.E.P.O. (v0.4.4 to v0.5.4), except for those marked as our own. RULES.md says
where each one comes from.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np

# ---------------------------------------------------------------- what a level holds


def rooms(level: int) -> int:
    """Without the truck, the dead ends and the extraction rooms."""
    return min(4 + level, 10) + min(max(level - 10, 0), 5)


def dead_ends(level: int) -> int:
    return rooms(level) // 3


def extraction_points(level: int) -> int:
    return 1 + sum(rooms(level) >= least for least in (6, 8, 10, 15))


# At most so many valuables of a size on levels 1 to 10. Later levels keep the last number.
MOST = {
    "tiny": (15, 14, 13, 12, 11, 9, 8, 7, 6, 5),
    "small": (10,) * 10,
    "medium": (2, 3, 4, 5, 6, 6, 7, 8, 9, 10),
}
# The share of 70 % of all value that has to be brought, on levels 1 to 10. Then it grows by 0.03
# with every level until it is 1 on level 20.
QUOTA_CURVE = 0.4000, 0.6001, 0.6026, 0.6073, 0.6154, 0.6282, 0.6486, 0.6757, 0.6945, 0.6994


def most_valuables(size: str, level: int) -> int:
    return MOST[size][min(level, 10) - 1]


def most_worth(level: int) -> int:
    """Dollars. No more valuables are put into a house once they are worth as much."""
    return round(1000 * float(np.interp(level, (1, 10, 20), (30, 180, 250))))


def quota(level: int, in_the_house: float) -> int:
    """Dollars to bring to each extraction point, out of all that is in the house at the start."""
    share = QUOTA_CURVE[level - 1] if level <= 10 else min(0.70 + 0.03 * (level - 10), 1.0)
    whole = int(round(0.7 * share * in_the_house, 6))  # to a computer 0.7 * 0.4 is a little less than 0.28
    return int(whole / extraction_points(level))


# ---------------------------------------------------------------- what a bump costs


class Toughness(NamedTuple):
    """Both go from 0 to 100."""

    fragility: float  # the higher, the weaker a bump has to be to count
    durability: float  # the lower, the more a bump costs


GLASS = Toughness(100, 0)
THIN = Toughness(90, 10)
DELICATE = Toughness(80, 80)
NORMAL = Toughness(50, 100)
STURDY = Toughness(40, 100)

SHARE = {"light": 0.01, "medium": 0.05, "heavy": 0.10}  # of the first value, at durability 100
LUCK = 0.10  # a loss may be so much higher or lower
GONE_BELOW = 0.15  # a thing falls to pieces when less than this share of its value is left
GRACE_S = 0.5  # after a thing is taken for the first time, nothing hurts it

# How much faster or slower a thing has to get within 0.02 s, for a fragility of 50. A thing that is
# twice as fragile feels every bump twice as strongly. In the simulator these are falls from about
# 3.1, 5.4 and 8.3 cm, and for glass from 0.8, 1.5 and 2.1 cm.
BUMP_MPS = {"light": 0.75, "medium": 1.00, "heavy": 1.25}
BUMP_WITHIN_S = 0.02
ONE_BUMP_S = 0.25  # our own: what follows within this time belongs to the same bump


def strength(jolt: float, tough: Toughness) -> str | None:
    """How hard a sudden change of speed, in metres per second, hits a thing."""
    felt = jolt * tough.fragility / 50
    return next((name for name in ("heavy", "medium", "light") if felt >= BUMP_MPS[name]), None)


def loss(first_value: float, strong: str, tough: Toughness, luck: float = 0.0) -> float:
    """Dollars that a bump costs. `luck` goes from -1 to 1."""
    share = SHARE[strong] * (1 + 9 * (100 - tough.durability) / 100)
    return first_value * share * (1 + LUCK * luck)


# ---------------------------------------------------------------- extraction

SETTLE_S = 1.5  # the goal has to be met for so long
COUNTDOWN_S = 3.0  # then the press comes down after so long; no source is sure about this one
