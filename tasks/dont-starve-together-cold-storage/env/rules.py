"""Public inventory, layout and storage clock. All quantities are SI unless marked."""

from math import hypot, isfinite
from random import Random

DAY = 480.0
HORIZON = 4.0
DT = 0.002
WATCHDOG = 75.0
TRAVEL, TOP = 0.012, 0.057
PRESS = (0.624, 0.052)
HEIGHT = 0.038
HALF = 0.024
FRESH_DAYS = dict(berries=6, meat=6, monster=6, carrot=10, pumpkin=10)
FOOD = tuple(FRESH_DAYS)
SLOTS = ((0.368, -0.025), (0.368, 0.090), (0.502, -0.083), (0.502, 0.032), (0.502, 0.147))
BOARD = tuple((0.312 + 0.070 * i, -0.238) for i in range(5))
RATES = dict(rack=1.0, ice=0.5, salt=0.25)
TASK = "Pull open the Salt Box by its handle, store all five, push its lid shut with closed fingers and press to depart. Keep all five edible through day 4."


VERSION = 2


def layout(seed, twin=False):
    """Adjacent seeds share the five readings and physical cell centres.

    There is one short and one long lifetime in each band. Exchanging
    identities within both bands changes both scarce-space assignments.
    No branch of this generator depends on the robot or its policy.
    """
    rng = Random(int(seed) // 2)
    fast, slow = list(FOOD[:3]), list(FOOD[3:])
    rng.shuffle(fast)
    rng.shuffle(slow)
    percentages = (
        rng.sample(range(22, 26), 2) + rng.sample(range(26, 33), 2) + [rng.randint(76, 94)]
    )
    cells = list(range(5))
    rng.shuffle(cells)
    names = [fast[0], slow[0], fast[1], slow[1], fast[2]]
    swap = bool(int(seed) & 1)
    for j in (0, 2):
        if bool(rng.getrandbits(1)) != swap:
            names[j], names[j + 1] = names[j + 1], names[j]
    if twin:
        # Same labels and same poses. Change the high-reserve item.
        percentages[names.index(fast[0])], percentages[4] = (
            percentages[4],
            percentages[names.index(fast[0])],
        )
    positions, panel = {}, {}
    for (x, y), j in zip(BOARD, cells):
        name = names[j]
        positions[name] = (
            round(x + rng.uniform(-0.004, 0.004), 6),
            round(y + rng.uniform(-0.008, 0.008), 6),
            0.034,
        )
        panel[name] = percentages[j]
    return dict(version=VERSION, positions=positions, percent=panel)


def viable(panel, elapsed):
    from itertools import combinations

    for pair in combinations(FOOD, 2):
        margins = [
            FRESH_DAYS[f] * panel[f] / 100
            - elapsed / DAY
            - (HORIZON - elapsed / DAY) * (0.25 if f in pair else 0.5)
            for f in FOOD
        ]
        if min(margins) > 0:
            yield pair, min(margins)


def faults(scene):
    p, panel = scene["positions"], scene["percent"]
    if set(p) != set(FOOD) or list(p) != list(panel):
        return ["inventory mismatch"]
    points = list(p.values())
    issues = []
    if any(len(t) != 3 or not all(map(isfinite, t)) for t in points):
        return ["invalid pose"]
    if any(abs(t[2] - 0.034) > 0.00001 for t in points):
        issues.append("unsupported case")
    if any(abs(t[0] - x) > 0.00401 or abs(t[1] - y) > 0.00801 for t, (x, y) in zip(points, BOARD)):
        issues.append("outside grasp window")
    if any(b[0] - a[0] <= 0.042 for a, b in zip(points, points[1:])):
        issues.append("overlapping reset")
    if any(not (0 < x <= 100) for x in panel.values()):
        issues.append("invalid percentage")
    a, b = list(viable(panel, 0)), list(viable(panel, WATCHDOG))
    if len(a) != 1 or len(b) != 1 or a[0][0] != b[0][0]:
        issues.append("expected one robust allocation")
    elif set(sorted(panel, key=panel.get)[:2]) == set(a[0][0]):
        issues.append("no decision conflict")
    return issues


def zone(p):
    if len(p) != 3 or not all(map(isfinite, p)) or abs(p[2] - HEIGHT - HALF) > 0.005:
        return None
    return next((i for i, (x, y) in enumerate(SLOTS) if hypot(p[0] - x, p[1] - y) <= 0.022), None)


def store(slot):
    return "rack" if slot is None else ("salt" if slot < 2 else "ice")


def stable(vel, upright, support, held):
    return (
        support
        and not held
        and upright > 0.985
        and hypot(*vel[:3]) < 0.012
        and hypot(*vel[3:]) < 0.18
    )


def conclude(percent, slots, elapsed, off=()):
    """The trip starts after a valid, released departure press.

    The open packing station counts as normal inventory during loading. Only
    the sealed containers apply their preservation rates on the trip.
    """
    if set(percent) != set(FOOD) or set(slots) != set(FOOD):
        raise ValueError("Missing or extra item")
    if not 0 <= elapsed < WATCHDOG or not set(off) <= {"ice_penalty", "full_load"}:
        raise ValueError("Invalid time or ablation")
    placed = [s for s in slots.values() if s is not None]
    if len(set(placed)) != len(placed) or not set(placed) <= set(range(5)):
        return "invalid_storage", {}
    if len(placed) != len(FOOD) and "full_load" not in off:
        return "incomplete_storage", {}
    remaining = {}
    for name in FOOD:
        location = store(slots[name])
        rate = RATES["salt"] if location == "ice" and "ice_penalty" in off else RATES[location]
        remaining[name] = round(
            FRESH_DAYS[name] * percent[name] / 100
            - elapsed / DAY
            - rate * (HORIZON - elapsed / DAY),
            7,
        )
    return ("preserved" if min(remaining.values()) > 0 else "rotted"), remaining
