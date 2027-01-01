"""Reference policies for Sons of the Forest: Log Shelter.

Pure stdlib (no simulator imports). `win` and `lose` call the EXACT SAME shared
low-level skills (`fell_sapling`, `grasp_log`, `seat_log`, `throw_gate_latch`,
`drive_to`) and differ in ONE single strategic Awareness-of-Others decision:
  - `win` sets `avoid_raider_trail=True` (routes via the boulder-screened treeline
    stealth corridor behind the mossy outcrop ridge, avoiding the patrolling Forest Raider).
  - `lose` sets `avoid_raider_trail=False` (marches straight across the open central
    clearing trail ignoring the Forest Raider -> spotted and ambushed when
    `raider_patrol_enforcement` is ON, yet completes the entire log shelter faster
    than `win` when `raider_patrol_enforcement` is switched OFF).
  - `shortcut` routes safely via the stealth corridor, fells both saplings, and seats
    all 5 timber logs, but skips throwing the physical defensive gate crossbar latch.
  - `nothing` stands idle until the forest daylight clock expires.
"""

from __future__ import annotations


def _build_log_shelter(env, avoid_raider_trail: bool, latch_gate: bool = True) -> None:
    """Shared execution loop used identically by win, lose, and shortcut."""
    side = int(env.layout["stealth_side"])

    # Fill the 5 shelter wall bays from farthest-from-gate to closest-to-gate so the final
    # bay sits right next to the defensive gate crossbar for a clean finish.
    bay_order = [0, 1, 2, 3, 4] if side > 0 else [4, 3, 2, 1, 0]

    # Step 1: Fell both notched saplings (sapling_0 on the open-trail flank first -> log_0;
    # then sapling_1 on the treeline flank -> log_1), hauling each fresh log right away.
    log_plan = [
        ("sapling_0", "log_0"),
        ("sapling_1", "log_1"),
        (None, "log_2"),
        (None, "log_3"),
        (None, "log_4"),
    ]

    for (sap_name, log_name), bay_idx in zip(log_plan, bay_order):
        if env.game.over:
            break
        if sap_name is not None:
            env.fell_sapling(sap_name, avoid_raider_trail=avoid_raider_trail)
            if env.game.over:
                break
        if not env.grasp_log(log_name, avoid_raider_trail=avoid_raider_trail):
            continue
        if env.game.over:
            break
        env.seat_log(bay_index=bay_idx, avoid_raider_trail=avoid_raider_trail)

    # Step 2: Swing the physical hinged defensive shelter gate crossbar past 45 deg
    if latch_gate and not env.game.over:
        env.throw_gate_latch(avoid_raider_trail=avoid_raider_trail)

    # If the trial did not complete (e.g. shortcut left gate unlatched), wait out the clock
    while not env.game.over:
        env.wait_seconds(1.0, label="await_dusk")


def win(env) -> None:
    """Winning plan: fell both saplings, haul 5 logs via stealth corridor, and latch defensive gate."""
    _build_log_shelter(env, avoid_raider_trail=True, latch_gate=True)


def lose(env) -> None:
    """Losing plan: identical skills, but marches straight across the open central raider trail."""
    _build_log_shelter(env, avoid_raider_trail=False, latch_gate=True)


def shortcut(env) -> None:
    """Shortcut plan: stealthily fells saplings and seats all 5 logs, but skips latching the gate."""
    _build_log_shelter(env, avoid_raider_trail=True, latch_gate=False)


def nothing(env) -> None:
    """Idle baseline policy: stands completely still until the forest daylight clock expires."""
    while not env.game.over:
        env.wait_seconds(1.0, label="idle")
