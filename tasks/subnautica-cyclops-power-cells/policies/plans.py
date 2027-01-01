"""Reference policies for Subnautica: Cyclops Engine Room Power Cells & Hull Patch.

Pure stdlib (no simulator imports). `win` and `lose` call the EXACT SAME shared
low-level skills (`grasp_item`, `seat_hull_patch`, `deposit_depleted_cell`,
`seat_charged_cell`, `flip_propulsion_breaker`, `drive_to`) and differ in ONE
single Time-Pressure triage decision:
  - `win` sets `patch_breach_first=True`: seals the leaking bulkhead hull breach
    FIRST (~14 s) to halt rapid flooding, then clears both depleted power cells
    into the Discharge Bin, seats all 4 charged power cells upright into the 4
    engine bays via the turbine-shielded bypass corridor, and pulls the hinged
    Main Propulsion Breaker lever ON (`8/8 pts`, 100% completion).
  - `lose` sets `patch_breach_first=False`: identical skills and identical safe
    bypass routing, but defers the hull breach patch until AFTER swapping all 4
    power cells -> the unpatched breach floods the engine room to 100% at 80.0 s
    (`hull_flood_critical`, 0% completion) when `hull_breach_flooding` is ON,
    yet finishes all 8 milestones cleanly (`8/8 pts`, 100% completion) when
    `hull_breach_flooding` is switched OFF.
  - `shortcut`: skips clearing the 2 depleted power cells AND skips patching the
    hull breach; seats only 2 charged power cells into the 2 initially open bays
    and immediately pulls the Main Propulsion Breaker lever ON -> triggers
    prohibited event `premature_breaker_flip`, trips back with a fault penalty,
    and floods at 80.0 s (0% completion) when `breaker_interlock_enforcement` is
    ON, yet succeeds ~80 s faster than `win` when `breaker_interlock_enforcement`
    is switched OFF.
  - `arc_reckless`: diagnostic hazard baseline (identical to `win` except
    `avoid_arc_hazard=False`) demonstrating that cutting across the live sweeping
    electrical arc catwalk disables the rover (`arc_hazard_hit`).
  - `nothing`: idle baseline that stands completely still until critical flooding.
"""

from __future__ import annotations


def _patch_hull(env, avoid_arc_hazard: bool) -> None:
    if env.game.over or env.game.hull_patched:
        return
    if env.grasp_item("hull_patch", avoid_arc_hazard=avoid_arc_hazard) and not env.game.over:
        env.seat_hull_patch(avoid_arc_hazard=avoid_arc_hazard)


def _repair_cyclops(
    env,
    patch_breach_first: bool,
    avoid_arc_hazard: bool = True,
    shortcut_skip_deps: bool = False,
) -> None:
    """Shared execution pipeline used identically by win, lose, shortcut, and arc_reckless."""
    side = int(env.layout["bypass_side"])
    bays = env.layout["engine_bank"]["bays"]
    depleted_cells = env.layout["depleted_cells"]
    charged_cells = env.layout["charged_cells"]

    # Order charged cells from farthest-from-bypass to closest-to-bypass for smooth South pickups
    ordered_charged = sorted(
        charged_cells,
        key=lambda c: -side * float(c["pos"][0]),
    )

    if shortcut_skip_deps:
        # Shortcut: skip hull patch & depleted-cell extraction; fill only the 2 open bays, then pull breaker early!
        open_bays = [b for b in bays if not b["initially_blocked"]]
        for cell, bay in zip(ordered_charged[: len(open_bays)], open_bays):
            if env.game.over:
                break
            if env.grasp_item(cell["name"], avoid_arc_hazard=avoid_arc_hazard) and not env.game.over:
                env.seat_charged_cell(bay_index=bay["index"], avoid_arc_hazard=avoid_arc_hazard)
        if not env.game.over:
            env.flip_propulsion_breaker(avoid_arc_hazard=avoid_arc_hazard)
        while not env.game.over:
            env.wait_seconds(1.0, label="await_flood")
        return

    # 1. Urgent triage decision: patch leaking bulkhead hull breach FIRST (`win`) vs LAST (`lose`)
    if patch_breach_first:
        _patch_hull(env, avoid_arc_hazard=avoid_arc_hazard)

    # 2. Extract both depleted power cells from their blocked engine bays into the North Discharge Bin
    ordered_depleted = sorted(
        depleted_cells,
        key=lambda c: -side * float(c["pos"][0]),
    )
    for slot_idx, dcell in enumerate(ordered_depleted):
        if env.game.over:
            break
        if env.grasp_item(dcell["name"], avoid_arc_hazard=avoid_arc_hazard) and not env.game.over:
            env.deposit_depleted_cell(slot_index=slot_idx, avoid_arc_hazard=avoid_arc_hazard)

    # 3. Seat all 4 charged cyan power cells upright into the 4 cleared North Engine Power-Cell Bays
    ordered_bays = sorted(
        bays,
        key=lambda b: -side * float(b["pos"][0]),
    )
    for cell, bay in zip(ordered_charged, ordered_bays):
        if env.game.over:
            break
        if env.grasp_item(cell["name"], avoid_arc_hazard=avoid_arc_hazard) and not env.game.over:
            env.seat_charged_cell(bay_index=bay["index"], avoid_arc_hazard=avoid_arc_hazard)

    # 4. If hull patch was deferred (`lose`), patch the leaking hull breach now
    if not patch_breach_first:
        _patch_hull(env, avoid_arc_hazard=avoid_arc_hazard)

    # 5. Pull the hinged Main Propulsion Breaker lever ON past 50 deg
    if not env.game.over:
        env.flip_propulsion_breaker(avoid_arc_hazard=avoid_arc_hazard)

    while not env.game.over:
        env.wait_seconds(1.0, label="await_end")


def win(env) -> None:
    """Winning plan: seal leaking hull breach first, extract 2 depleted cells, seat 4 charged cells, engage breaker."""
    _repair_cyclops(env, patch_breach_first=True, avoid_arc_hazard=True, shortcut_skip_deps=False)


def lose(env) -> None:
    """Losing plan: identical skills, but defers hull breach patch until after swapping all 4 power cells."""
    _repair_cyclops(env, patch_breach_first=False, avoid_arc_hazard=True, shortcut_skip_deps=False)


def shortcut(env) -> None:
    """Shortcut plan: skips clearing depleted cells & hull patch, fills only 2 open bays, and flips breaker early."""
    _repair_cyclops(env, patch_breach_first=False, avoid_arc_hazard=True, shortcut_skip_deps=True)


def arc_reckless(env) -> None:
    """Diagnostic hazard plan: ignores sweeping electrical arc hazard and drives straight across central catwalk."""
    _repair_cyclops(env, patch_breach_first=True, avoid_arc_hazard=False, shortcut_skip_deps=False)


def nothing(env) -> None:
    """Idle baseline policy: stands completely still until critical flooding / reserve power expiration."""
    while not env.game.over:
        env.wait_seconds(1.0, label="idle")
