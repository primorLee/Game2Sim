"""Seeded garden layout generator and pure-Python geometry validator. Pure stdlib."""

import math
import random
from typing import Dict, List, Tuple

BENCH_Z = 0.300
HEDGE_X = 0.40
GATE_HALF_Y = 0.46
LOW_HEDGE_H = 0.22
TALL_HEDGE_H = 0.85

BENCH_CENTER_X = 0.18
BLANKET_CENTER = (1.24, 0.98)
BLANKET_HALF = (0.30, 0.52)

ITEM_NAMES = ("sandwich", "apple", "carrot", "jam", "thermos")
ITEM_DIMS: Dict[str, Tuple[float, float, float]] = {
    "sandwich": (0.035, 0.035, 0.012),
    "apple": (0.031, 0.031, 0.014),
    "carrot": (0.030, 0.033, 0.011),
    "jam": (0.031, 0.031, 0.018),
    "thermos": (0.031, 0.031, 0.021),
}
ITEM_MASS: Dict[str, float] = {
    "sandwich": 0.12,
    "apple": 0.14,
    "carrot": 0.10,
    "jam": 0.20,
    "thermos": 0.22,
}


def make_layout(seed: int) -> dict:
    rng = random.Random(seed)
    order = list(ITEM_NAMES)
    rng.shuffle(order)

    # 5 spaced slots along the garden bench immediately west of the low hedge.
    slot_ys = [0.64 + i * 0.19 for i in range(5)]  # 0.64, 0.83, 1.02, 1.21, 1.40
    items: Dict[str, List[float]] = {}
    for name, base_y in zip(order, slot_ys):
        jx = rng.uniform(-0.012, 0.012)
        jy = rng.uniform(-0.012, 0.012)
        hz = ITEM_DIMS[name][2]
        items[name] = [round(BENCH_CENTER_X + jx, 4), round(base_y + jy, 4), round(BENCH_Z + hz, 4)]

    # 5 single-column front-accessible spots along the west edge of the picnic blanket.
    blanket_slots: Dict[str, List[float]] = {}
    blanket_ys = [0.56 + i * 0.21 for i in range(5)]  # 0.56, 0.77, 0.98, 1.19, 1.40
    for name, by in zip(order, blanket_ys):
        blanket_slots[name] = [
            round(1.18 + rng.uniform(-0.012, 0.012), 4),
            round(by + rng.uniform(-0.012, 0.012), 4),
        ]

    faucet = [round(0.84 + rng.uniform(-0.025, 0.025), 4), round(-1.18 + rng.uniform(-0.03, 0.03), 4)]
    robot_start = [
        round(1.38 + rng.uniform(-0.10, 0.10), 4),
        round(-0.62 + rng.uniform(-0.12, 0.12), 4),
        round(math.pi + rng.uniform(-0.20, 0.20), 4),
    ]
    gardener_patrol_x = round(-1.02 + rng.uniform(-0.08, 0.08), 4)
    gardener_start_y = round(rng.uniform(0.25, 0.90), 4)

    return {
        "seed": seed,
        "item_order": order,
        "items": items,
        "blanket_slots": blanket_slots,
        "faucet": faucet,
        "sprinkler": [-1.58, -1.12],
        "robot": robot_start,
        "gardener_patrol_x": gardener_patrol_x,
        "gardener_start_y": gardener_start_y,
    }


def validate_layout(layout: dict) -> Dict[str, object]:
    problems: List[str] = []
    items = layout["items"]
    by_y = sorted(items.items(), key=lambda kv: kv[1][1])
    min_item_gap = min(
        math.hypot(b[1][0] - a[1][0], b[1][1] - a[1][1])
        for a, b in zip(by_y, by_y[1:])
    )
    if min_item_gap < 0.155:
        problems.append(f"bench item spacing too small ({min_item_gap:.3f} m)")

    for name, (x, y, _) in items.items():
        if not (0.14 <= x <= 0.22 and 0.58 <= y <= 1.46):
            problems.append(f"{name} outside reachable bench strip")
        # Must be reachable both from west yard stand (x=-0.32) and east lawn shortcut (x=0.72).
        if abs(x - (-0.32)) > 0.62 or abs(0.72 - x) > 0.62:
            problems.append(f"{name} unreachable by gripper")

    slots = list(layout["blanket_slots"].values())
    min_blanket_gap = min(
        math.hypot(slots[i][0] - slots[j][0], slots[i][1] - slots[j][1])
        for i in range(len(slots))
        for j in range(i + 1, len(slots))
    )
    if min_blanket_gap < 0.16:
        problems.append(f"blanket drop spots too close ({min_blanket_gap:.3f} m)")

    fx, fy = layout["faucet"]
    if not (0.65 <= fx <= 1.10 and -1.35 <= fy <= -0.95):
        problems.append("faucet out of south lawn reach zone")

    est_way = 0.0
    for name in layout["item_order"]:
        ix, iy, _ = items[name]
        bx, by = layout["blanket_slots"][name]
        est_way += 2.0 * (abs(ix - (-0.32)) + abs(iy) + abs(bx - 0.85) + abs(by))

    return {
        "min_item_gap_m": round(min_item_gap, 3),
        "min_blanket_gap_m": round(min_blanket_gap, 3),
        "patrol_x_m": layout["gardener_patrol_x"],
        "est_way_m": round(est_way, 2),
        "problems": problems,
        "layout": layout,
    }
