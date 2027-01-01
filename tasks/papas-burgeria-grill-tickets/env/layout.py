"""Seeded procedural layout generator for Papa's Burgeria grill-tickets. Pure stdlib."""

import math
import random
from typing import Dict, List, Tuple

COUNTER_Z = 0.580
GRILL_THICK = 0.008
GRILL_Z = COUNTER_Z + GRILL_THICK  # 0.588
TRAY_THICK = 0.006
TRAY_Z = COUNTER_Z + TRAY_THICK  # 0.586

ITEM_DIMS: Dict[str, Tuple[float, float, float]] = {
    "bbun": (0.035, 0.035, 0.013),
    "patty": (0.034, 0.034, 0.013),
    "topping": (0.033, 0.033, 0.010),
    "tbun": (0.035, 0.035, 0.013),
}
ITEM_MASS: Dict[str, float] = {
    "bbun": 0.12,
    "patty": 0.18,
    "topping": 0.08,
    "tbun": 0.12,
}

TOPPING_NAMES = ("cheese", "tomato", "lettuce")
PREP_NAMES = (
    "bbun_1", "bbun_2", "bbun_3",
    "patty_1", "patty_2", "patty_3",
    "cheese", "tomato", "lettuce",
    "tbun_1", "tbun_2", "tbun_3",
)

# Fixed counter envelopes (half-extents around centers).
WEST_COUNTER = {"x": -1.55, "y": 0.0, "hx": 0.30, "hy": 1.15}
NORTH_COUNTER = {"x": 0.0, "y": 1.13, "hx": 0.62, "hy": 0.22}
EAST_COUNTER = {"x": 1.55, "y": 0.0, "hx": 0.30, "hy": 1.15}
BELL_OFFSET_X = 1.40


def item_kind(name: str) -> str:
    if name.startswith("bbun_"):
        return "bbun"
    if name.startswith("patty_"):
        return "patty"
    if name.startswith("tbun_"):
        return "tbun"
    return "topping"


def make_layout(seed: int) -> dict:
    rng = random.Random(seed)

    # Permute order inside each ingredient group so seeds vary pickup order and positions.
    bbuns = ["bbun_1", "bbun_2", "bbun_3"]
    patties = ["patty_1", "patty_2", "patty_3"]
    toppings = list(TOPPING_NAMES)
    tbuns = ["tbun_1", "tbun_2", "tbun_3"]
    rng.shuffle(bbuns)
    rng.shuffle(patties)
    rng.shuffle(toppings)
    rng.shuffle(tbuns)

    slot_ys = [-0.935 + i * 0.170 for i in range(12)]
    ordered_items = bbuns + patties + toppings + tbuns
    items: Dict[str, List[float]] = {}
    for name, base_y in zip(ordered_items, slot_ys):
        jx = rng.uniform(-0.014, 0.014)
        jy = rng.uniform(-0.010, 0.010)
        hz = ITEM_DIMS[item_kind(name)][2]
        items[name] = [round(-1.38 + jx, 4), round(base_y + jy, 4), round(COUNTER_Z + hz, 4)]

    # Three burner centers on north grill counter (leaves >= 0.12 m chassis clearance from side stands).
    burners: List[List[float]] = []
    for base_x in (-0.38, 0.0, 0.38):
        burners.append([
            round(base_x + rng.uniform(-0.025, 0.025), 4),
            round(1.00 + rng.uniform(-0.015, 0.015), 4),
        ])

    # Three serving trays on east counter + service bell on foreground corner.
    trays: Dict[int, List[float]] = {}
    for idx, base_y in enumerate((-0.44, 0.08, 0.60), start=1):
        trays[idx] = [
            round(1.40 + rng.uniform(-0.014, 0.014), 4),
            round(base_y + rng.uniform(-0.030, 0.030), 4),
        ]

    bell = [
        round(BELL_OFFSET_X + rng.uniform(-0.012, 0.012), 4),
        round(-0.92 + rng.uniform(-0.025, 0.025), 4),
    ]

    # Ticket topping assignment (permuted per seed).
    ticket_order = list(TOPPING_NAMES)
    rng.shuffle(ticket_order)
    ticket_toppings = {1: ticket_order[0], 2: ticket_order[1], 3: ticket_order[2]}

    robot_start = [
        round(rng.uniform(-0.18, 0.18), 4),
        round(-0.42 + rng.uniform(-0.14, 0.14), 4),
        round(rng.uniform(-0.35, 0.35), 4),
    ]

    return {
        "seed": seed,
        "items": items,
        "burners": burners,
        "trays": trays,
        "bell": bell,
        "ticket_toppings": ticket_toppings,
        "robot": robot_start,
    }


def validate_layout(layout: dict) -> Dict[str, object]:
    """Pure-geometry sanity check across spacing, reach, and clear driving space."""
    problems: List[str] = []

    items = layout["items"]
    item_list = sorted(items.items(), key=lambda kv: kv[1][1])
    min_slot_gap = min(
        math.hypot(b[1][0] - a[1][0], b[1][1] - a[1][1])
        for a, b in zip(item_list, item_list[1:])
    )
    if min_slot_gap < 0.140:
        problems.append(f"prep slot gap too small ({min_slot_gap:.3f} m)")

    for name, (x, y, _) in items.items():
        if not (-1.44 <= x <= -1.32 and -1.02 <= y <= 1.02):
            problems.append(f"{name} out of reachable west counter zone")

    burners = layout["burners"]
    min_burner_gap = min(
        math.hypot(burners[i + 1][0] - burners[i][0], burners[i + 1][1] - burners[i][1])
        for i in range(len(burners) - 1)
    )
    if min_burner_gap < 0.30:
        problems.append(f"burner spacing too small ({min_burner_gap:.3f} m)")

    trays = layout["trays"]
    min_tray_gap = min(
        math.hypot(trays[i + 1][0] - trays[i][0], trays[i + 1][1] - trays[i][1])
        for i in (1, 2)
    )
    if min_tray_gap < 0.42:
        problems.append(f"tray spacing too small ({min_tray_gap:.3f} m)")

    bell_gap = math.hypot(layout["bell"][0] - trays[1][0], layout["bell"][1] - trays[1][1])
    if bell_gap < 0.36:
        problems.append(f"bell too close to tray 1 ({bell_gap:.3f} m)")

    if sorted(layout["ticket_toppings"].values()) != sorted(TOPPING_NAMES):
        problems.append("ticket toppings do not cover all three toppings")

    # Estimate minimum drive distance for a round-trip interleaved shift.
    rx, ry, _ = layout["robot"]
    est_drive = 0.0
    cx, cy = rx, ry
    west_x, east_x, north_y = -0.78, 0.78, 0.38
    for i in range(1, 4):
        p = items[f"patty_{i}"]
        b = burners[i - 1]
        est_drive += math.hypot(west_x - cx, p[1] - cy)
        cx, cy = west_x, p[1]
        est_drive += math.hypot(b[0] - cx, north_y - cy)
        cx, cy = b[0], north_y
    for i in range(1, 4):
        bb = items[f"bbun_{i}"]
        tr = trays[i]
        est_drive += math.hypot(west_x - cx, bb[1] - cy)
        cx, cy = west_x, bb[1]
        est_drive += math.hypot(east_x - cx, tr[1] - cy)
        cx, cy = east_x, tr[1]

    prep_ys = [p[1] for p in items.values()]
    prep_span = max(prep_ys) - min(prep_ys)

    return {
        "prep_span_m": round(prep_span, 3),
        "min_slot_gap_m": round(min_slot_gap, 3),
        "min_burner_gap_m": round(min_burner_gap, 3),
        "min_tray_gap_m": round(min_tray_gap, 3),
        "est_drive_m": round(est_drive, 2),
        "problems": problems,
        "layout": layout,
    }
