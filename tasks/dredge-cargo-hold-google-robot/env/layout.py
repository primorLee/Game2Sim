"""Seeded harbor dock and 6x2 trawler cargo hold layout generator. Pure stdlib."""

import math
import random
from typing import Dict, List, Tuple

CELL_S = 0.15
HOLD_COLS = 6
HOLD_ROWS = 2
HOLD_Y = 0.68
HOLD_Z = 0.560
HOLD_HALF = (HOLD_COLS * CELL_S * 0.5, HOLD_ROWS * CELL_S * 0.5)  # (0.45, 0.15)

DOCK_Y = -1.16
DOCK_Z = 0.560

CATCH_ITEMS = ("crab_pot", "barracuda", "cod", "tackle_box", "bait_bucket", "specimen_jar")
LARGE_FIRST_ORDER = ("crab_pot", "barracuda", "cod", "tackle_box", "bait_bucket", "specimen_jar")
SMALL_FIRST_ORDER = ("tackle_box", "bait_bucket", "specimen_jar", "cod", "barracuda", "crab_pot")

# Base collision half-extents (hx, hy, hz). All crates/traps are 40 mm tall (hz=0.020)
# with a narrow top grip block (+0.020..+0.064) so Stretch 3 always clears deck rims.
ITEM_BASE_DIMS: Dict[str, Tuple[float, float, float]] = {
    "crab_pot": (0.112, 0.112, 0.020),      # 2x2 cells (0.224 x 0.224 m in 0.30 x 0.30 m)
    "barracuda": (0.180, 0.046, 0.020),     # 3x1 cells (0.360 x 0.092 m in 0.45 x 0.15 m)
    "cod": (0.112, 0.046, 0.020),           # 2x1 cells (0.224 x 0.092 m in 0.30 x 0.15 m)
    "tackle_box": (0.046, 0.046, 0.020),    # 1x1 cell
    "bait_bucket": (0.046, 0.046, 0.020),   # 1x1 cell
    "specimen_jar": (0.046, 0.046, 0.020),  # 1x1 cell
}

ITEM_MASS: Dict[str, float] = {
    "crab_pot": 0.28,
    "barracuda": 0.22,
    "cod": 0.18,
    "tackle_box": 0.16,
    "bait_bucket": 0.15,
    "specimen_jar": 0.14,
}

HANDLE_HALF = (0.024, 0.024, 0.022)
HANDLE_Z_OFFSET = 0.042  # center at base_z + 0.042 -> 0.062 m above deck floor

# Cell footprints in grid coordinates (col0, row0, w, h) for unmirrored layout:
# Win (large first): 2x2 crab_pot at (0,0), 3x1 barracuda at (2,1), 2x1 cod at (2,0),
#   1x1s at (4,0), (5,0), (5,1) -> all 12 cells tiled flat, 0 overlap.
WIN_CELLS: Dict[str, Tuple[int, int, int, int]] = {
    "crab_pot": (0, 0, 2, 2),
    "barracuda": (2, 1, 3, 1),
    "cod": (2, 0, 2, 1),
    "tackle_box": (4, 0, 1, 1),
    "bait_bucket": (5, 0, 1, 1),
    "specimen_jar": (5, 1, 1, 1),
}

# Lose (small first): 1x1s placed awkwardly at (1,0), (3,1), (4,0), blocking the 2x2 bays;
#   cod at (2,0) and barracuda at (0,1) still fit flat, leaving crab_pot (2x2) forced onto (2,0)
#   centered on a 3-point tripod over cod, barracuda, and bait_bucket, clear of both outer coamings.
LOSE_CELLS: Dict[str, Tuple[int, int, int, int]] = {
    "tackle_box": (1, 0, 1, 1),
    "bait_bucket": (3, 1, 1, 1),
    "specimen_jar": (4, 0, 1, 1),
    "cod": (2, 0, 2, 1),
    "barracuda": (0, 1, 3, 1),
    "crab_pot": (2, 0, 2, 2),
}


def _cell_to_slot(spec: Tuple[int, int, int, int], flip_x: bool, flip_y: bool) -> Tuple[float, float, str]:
    c0, r0, w, h = spec
    if flip_x:
        c0 = HOLD_COLS - c0 - w
    if flip_y:
        r0 = HOLD_ROWS - r0 - h
    cx = (c0 + w * 0.5 - HOLD_COLS * 0.5) * CELL_S
    cy = HOLD_Y + (r0 + h * 0.5 - HOLD_ROWS * 0.5) * CELL_S
    # Approach row 0 (south) from the south ("north" side) and row 1 (north) from the north ("south" side).
    side = "north" if (r0 + h * 0.5) <= 1.0 else "south"
    return round(cx, 4), round(cy, 4), side


def make_layout(seed: int) -> dict:
    rng = random.Random(seed)
    flip_x = bool(rng.randint(0, 1))
    flip_y = bool(rng.randint(0, 1))

    dock_order = list(CATCH_ITEMS)
    rng.shuffle(dock_order)
    widths = [ITEM_BASE_DIMS[n][0] * 2.0 for n in dock_order]
    span = 2.48  # x in [-1.24, +1.24] along dock table
    gap = (span - sum(widths)) / (len(dock_order) - 1)
    cursor = -1.24
    dock_pos: Dict[str, List[float]] = {}
    for name, w in zip(dock_order, widths):
        jitter_x = rng.uniform(-0.022, 0.022)
        jitter_y = rng.uniform(-0.010, 0.010)
        ix = round(cursor + w * 0.5 + jitter_x, 4)
        iy = round(DOCK_Y + jitter_y, 4)
        iz = round(DOCK_Z + ITEM_BASE_DIMS[name][2], 4)
        dock_pos[name] = [ix, iy, iz]
        cursor += w + gap

    win_slots = {n: list(_cell_to_slot(spec, flip_x, flip_y)) for n, spec in WIN_CELLS.items()}
    lose_slots = {n: list(_cell_to_slot(spec, flip_x, flip_y)) for n, spec in LOSE_CELLS.items()}

    # Small random slot jitter inside cells so coordinates vary across seeds while staying crisp.
    for slots in (win_slots, lose_slots):
        for n in slots:
            slots[n][0] = round(slots[n][0] + rng.uniform(-0.004, 0.004), 4)
            slots[n][1] = round(slots[n][1] + rng.uniform(-0.003, 0.003), 4)

    latch_btn = [round(0.66 + rng.uniform(-0.010, 0.010), 4), round(HOLD_Y + rng.uniform(-0.010, 0.010), 4)]
    robot = [
        round(rng.uniform(-0.14, 0.14), 4),
        round(-0.26 + rng.uniform(-0.06, 0.06), 4),
        round(rng.uniform(-0.20, 0.20), 4),
    ]

    return {
        "seed": seed,
        "flip_x": flip_x,
        "flip_y": flip_y,
        "dock_order": dock_order,
        "dock_pos": dock_pos,
        "win_slots": win_slots,
        "lose_slots": lose_slots,
        "latch_btn": latch_btn,
        "robot": robot,
    }


def validate_layout(layout: dict) -> Dict[str, object]:
    problems: List[str] = []
    ordered = sorted(layout["dock_pos"].items(), key=lambda kv: kv[1][0])
    min_dock_gap = float("inf")
    for i in range(len(ordered) - 1):
        n1, p1 = ordered[i]
        n2, p2 = ordered[i + 1]
        gap = (p2[0] - ITEM_BASE_DIMS[n2][0]) - (p1[0] + ITEM_BASE_DIMS[n1][0])
        min_dock_gap = min(min_dock_gap, gap)
    if min_dock_gap < 0.08:
        problems.append(f"dock items too close ({min_dock_gap:.3f} m)")

    for n, (x, y, _) in layout["dock_pos"].items():
        hx = ITEM_BASE_DIMS[n][0]
        if x - hx < -1.36 or x + hx > 1.36:
            problems.append(f"{n} overhangs dock table")

    bx, by = layout["latch_btn"]
    if bx - 0.06 < HOLD_HALF[0] + 0.08:
        problems.append("latch button too close to cargo hold")

    # Verify win_slots all stay inside the 6x2 hold bounds
    for n, (sx, sy, _) in layout["win_slots"].items():
        hx, hy, _ = ITEM_BASE_DIMS[n]
        if abs(sx) + hx > HOLD_HALF[0] + 0.01 or abs(sy - HOLD_Y) + hy > HOLD_HALF[1] + 0.01:
            problems.append(f"{n} outside hold bounds")

    return {
        "min_dock_gap_m": round(min_dock_gap, 3),
        "latch_x_m": bx,
        "flip_x": int(layout["flip_x"]),
        "flip_y": int(layout["flip_y"]),
        "problems": problems,
        "layout": layout,
    }
