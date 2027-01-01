"""Seeded island clearing layout generator and geometry validator. Pure stdlib."""

import math
import random
from typing import Dict, List, Tuple

BENCH_Y = 1.26
BENCH_Z = 0.580
MEADOW_Z = 0.180
STUMP_X = -1.56
STUMP_Z = 0.480
PATIO_Z = 0.160

FORAGE_NAMES = ("branch_1", "branch_2", "stone_1")
WOOD_NAMES = ("wood_1", "wood_2", "wood_3")
ALL_PROPS = FORAGE_NAMES + WOOD_NAMES + ("flimsy_axe", "wooden_chair")

# Every graspable item has hz >= 0.016 (>= 32 mm tall) for solid Stretch 3 fingertip overlap above surface_z + 0.022.
ITEM_DIMS: Dict[str, Tuple[float, float, float]] = {
    "branch_1": (0.036, 0.026, 0.016),
    "branch_2": (0.036, 0.026, 0.016),
    "stone_1": (0.032, 0.032, 0.018),
    "wood_1": (0.034, 0.030, 0.018),
    "wood_2": (0.034, 0.030, 0.018),
    "wood_3": (0.034, 0.030, 0.018),
    "flimsy_axe": (0.032, 0.032, 0.020),
    "wooden_chair": (0.036, 0.036, 0.024),
}

ITEM_MASS: Dict[str, float] = {
    "branch_1": 0.10,
    "branch_2": 0.10,
    "stone_1": 0.22,
    "wood_1": 0.18,
    "wood_2": 0.18,
    "wood_3": 0.18,
    "flimsy_axe": 0.16,
    "wooden_chair": 0.24,
}

AXE_PAD_CENTER = (-0.26, BENCH_Y)
AXE_PAD_HALF = (0.31, 0.15)
WOOD_PAD_CENTER = (0.58, BENCH_Y)
WOOD_PAD_HALF = (0.31, 0.15)
PATIO_HALF = (0.26, 0.30)


def make_layout(seed: int) -> dict:
    rng = random.Random(seed)

    forage_order = list(FORAGE_NAMES)
    rng.shuffle(forage_order)
    forage_xs = [-0.54, -0.26, 0.02]
    forage_pos: Dict[str, List[float]] = {}
    for name, bx in zip(forage_order, forage_xs):
        ix = round(bx + rng.uniform(-0.018, 0.018), 4)
        iy = round(-1.10 + rng.uniform(-0.016, 0.016), 4)
        forage_pos[name] = [ix, iy, round(MEADOW_Z + ITEM_DIMS[name][2], 4)]

    wood_order = list(WOOD_NAMES)
    rng.shuffle(wood_order)
    wood_ys = [-0.22, -0.42, -0.62]
    wood_pos: Dict[str, List[float]] = {}
    for name, by in zip(wood_order, wood_ys):
        wx = round(STUMP_X + rng.uniform(-0.012, 0.012), 4)
        wy = round(by + rng.uniform(-0.012, 0.012), 4)
        wood_pos[name] = [wx, wy, round(STUMP_Z + ITEM_DIMS[name][2], 4)]

    axe_pad_slots = {
        name: [round(-0.46 + i * 0.20 + rng.uniform(-0.010, 0.010), 4), round(BENCH_Y + rng.uniform(-0.008, 0.008), 4)]
        for i, name in enumerate(forage_order)
    }
    wood_pad_slots = {
        name: [round(0.38 + i * 0.20 + rng.uniform(-0.010, 0.010), 4), round(BENCH_Y + rng.uniform(-0.008, 0.008), 4)]
        for i, name in enumerate(wood_order)
    }

    craft_btn = [round(0.16 + rng.uniform(-0.012, 0.012), 4), round(BENCH_Y + rng.uniform(-0.006, 0.006), 4)]
    axe_rack = [round(-0.74 + rng.uniform(-0.012, 0.012), 4), BENCH_Y, round(BENCH_Z + ITEM_DIMS["flimsy_axe"][2], 4)]
    chair_rack = [round(1.12 + rng.uniform(-0.012, 0.012), 4), BENCH_Y, round(BENCH_Z + ITEM_DIMS["wooden_chair"][2], 4)]
    patio = [round(1.38 + rng.uniform(-0.025, 0.025), 4), round(-0.68 + rng.uniform(-0.030, 0.030), 4)]
    robot = [
        round(0.12 + rng.uniform(-0.10, 0.10), 4),
        round(-0.06 + rng.uniform(-0.10, 0.10), 4),
        round(math.pi + rng.uniform(-0.20, 0.20), 4),
    ]

    return {
        "seed": seed,
        "forage_order": forage_order,
        "wood_order": wood_order,
        "forage_pos": forage_pos,
        "wood_pos": wood_pos,
        "axe_pad_slots": axe_pad_slots,
        "wood_pad_slots": wood_pad_slots,
        "craft_btn": craft_btn,
        "axe_rack": axe_rack,
        "chair_rack": chair_rack,
        "tree_xy": [-1.62, 0.32],
        "patio_xy": patio,
        "robot": robot,
    }


def _min_pair_gap(points: List[List[float]]) -> float:
    return min(
        math.hypot(points[i][0] - points[j][0], points[i][1] - points[j][1])
        for i in range(len(points))
        for j in range(i + 1, len(points))
    )


def validate_layout(layout: dict) -> Dict[str, object]:
    problems: List[str] = []
    min_forage_gap = _min_pair_gap(list(layout["forage_pos"].values()))
    min_wood_gap = _min_pair_gap(list(layout["wood_pos"].values()))
    min_axe_pad_gap = _min_pair_gap(list(layout["axe_pad_slots"].values()))
    min_wood_pad_gap = _min_pair_gap(list(layout["wood_pad_slots"].values()))

    if min_forage_gap < 0.22:
        problems.append(f"forage items too close ({min_forage_gap:.3f} m)")
    if min_wood_gap < 0.16:
        problems.append(f"wood logs too close ({min_wood_gap:.3f} m)")
    if min_axe_pad_gap < 0.16:
        problems.append(f"axe pad slots too close ({min_axe_pad_gap:.3f} m)")
    if min_wood_pad_gap < 0.16:
        problems.append(f"wood pad slots too close ({min_wood_pad_gap:.3f} m)")

    bx, by = layout["craft_btn"]
    max_axe_x = max(p[0] for p in layout["axe_pad_slots"].values())
    min_wood_x = min(p[0] for p in layout["wood_pad_slots"].values())
    if bx - max_axe_x < 0.18 or min_wood_x - bx < 0.18:
        problems.append("craft button too close to recipe pads")

    px, py = layout["patio_xy"]
    if not (1.28 <= px <= 1.46 and -0.78 <= py <= -0.58):
        problems.append("patio mat out of bounds")

    return {
        "min_forage_gap_m": round(min_forage_gap, 3),
        "min_wood_gap_m": round(min_wood_gap, 3),
        "min_pad_gap_m": round(min(min_axe_pad_gap, min_wood_pad_gap), 3),
        "patio_x_m": px,
        "problems": problems,
        "layout": layout,
    }
