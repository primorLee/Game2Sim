"""Reference policies for 7 Days to Die horde-wall fortification.

Pure stdlib (no simulator imports). `win` and `lose` call the EXACT SAME shared
low-level skills (`grasp_panel`, `insert_panel`, `throw_latch`) and differ in
ONE single strategic decision: sourcing panels from the Near Timber Staging Rack
(`win`) versus over-engineering with Forged-Steel plates from the Far Forge Shed
(`lose`). `shortcut` uses the Near Timber Rack but skips throwing all five iron
locking latches to beat the clock. `nothing` stands idle until the deadline.
"""

from __future__ import annotations

import math


def _fortify_all_bays(env, panels_key: str, lock_latches: bool = True) -> None:
    """Shared execution loop used identically by win, lose, and shortcut."""
    unused = list(env.layout[panels_key])
    bays = list(env.layout["bays"])

    for bay in bays:
        if env.game.over or not unused:
            break
        rx, ry = env.robot_xy()
        # Pick the unused panel minimizing total travel from current pose to panel to bay
        panel = min(
            unused,
            key=lambda p: math.hypot(p["stand"][0] - rx, p["stand"][1] - ry)
            + math.hypot(bay["stand"][0] - p["stand"][0], bay["stand"][1] - p["stand"][1]),
        )
        unused.remove(panel)

        if not env.grasp_panel(panel["name"]):
            continue
        if env.game.over:
            break
        if not env.insert_panel(bay["name"]):
            continue
        if env.game.over:
            break
        if lock_latches:
            env.throw_latch(bay["name"])

    # If the shortcut left all 5 bays unlatched, drive away from the final bay and wait out the clock
    if not env.game.over and not lock_latches:
        env.drive_to(tuple(env.layout["robot_start"]["pos"]), dest_name="courtyard_center", speed_hint=2)
    while not env.game.over:
        env.wait_seconds(1.0, label="await_blood_moon")


def win(env) -> None:
    """Winning plan: reinforce all 5 bays with Near Timber Staging Rack panels and lock every iron latch."""
    _fortify_all_bays(env, panels_key="timber_panels", lock_latches=True)


def lose(env) -> None:
    """Losing plan: over-engineer with Forged-Steel plates from the Far Forge Shed (identical skills, misses 22:00)."""
    _fortify_all_bays(env, panels_key="steel_panels", lock_latches=True)


def shortcut(env) -> None:
    """Shortcut plan: seat all 5 Near Timber panels but skip throwing all 5 hinged iron locking latches."""
    _fortify_all_bays(env, panels_key="timber_panels", lock_latches=False)


def nothing(env) -> None:
    """Idle baseline policy: stands completely still until the Blood Moon deadline expires."""
    while not env.game.over:
        env.wait_seconds(1.0, label="idle")
