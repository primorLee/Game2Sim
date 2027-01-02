"""Reference policies for Portal: Weighted Cube & Aperture Chamberlock.

Pure Python 3.9+ standard library only (no simulator imports). `win` and `lose`
call the EXACT SAME shared low-level skills (`grasp_cube`, `place_on_button`,
`cross_hazard_corridor`, `pull_release_lever`, `wait_for_companion_drop`) and
differ in ONE single mechanism-understanding decision:
  - `win` sets `wait_for_hazard=True`: respects the sweeping Aperture Emancipation /
    Crusher Hazard Bar cycle, staging safely and crossing only during the open window.
  - `lose` sets `wait_for_hazard=False`: uses identical manipulation skills, but
    drives blindly across the active Emancipation / Crusher Hazard Bar without timing
    its sweep -> struck when `hazard_bar_enforcement` is ON (`0/16`), yet completes
    faster than `win` when `hazard_bar_enforcement` is switched OFF (`16/16`).
  - `shortcut` attempts the classic single-cube relay exploit: seats Cube A on Button 1
    to open the glass gate, skips pulling the Aperture Release Lever / retrieving
    Companion Cube B, lifts Cube A back off Button 1 (causing Button 1 to spring up and
    the glass gate to close), and carries Cube A onto Button 2 -> blocked (`0/16`) by
    `dual_button_and_lever_enforcement`, yet wins >2x faster than `win` if that rule is OFF.
  - `nothing` stands completely still until the chamber timer expires.
"""

from __future__ import annotations


def _solve_portal_chamber(env, wait_for_hazard: bool) -> None:
    """Shared execution sequence called identically by `win` and `lose`."""
    # 1. Grasp Weighted Storage Cube A (2.2 kg) and seat it cleanly on 1500 MW Super Button 1
    if not env.grasp_cube("cube_a") or env.game.over:
        return
    if not env.place_on_button("button_1") or env.game.over:
        return
    # Wait briefly for physical Button 1 spring compression (>=18 mm) and linked Sliding Glass Gate
    env.wait_for_gate_open(timeout_s=3.0)
    if env.game.over:
        return

    # 2. Cross central transit corridor Eastbound through open Glass Security Gate
    if not env.cross_hazard_corridor(direction="east", wait_for_hazard=wait_for_hazard) or env.game.over:
        return

    # 3. Physically swing the Hinged Aperture Release Lever past 45 deg detent
    if not env.pull_release_lever() or env.game.over:
        return

    # 4. Wait for Weighted Companion Cube B (2.2 kg) to drop by gravity onto lower pickup tray
    if not env.wait_for_companion_drop(timeout_s=3.5) or env.game.over:
        return

    # 5. Grasp Weighted Companion Cube B from pickup tray and carry Westbound across corridor
    if not env.grasp_cube("cube_b") or env.game.over:
        return
    if not env.cross_hazard_corridor(direction="west", wait_for_hazard=wait_for_hazard) or env.game.over:
        return

    # 6. Seat Companion Cube B cleanly on 1500 MW Super Button 2 while Cube A holds Button 1
    env.place_on_button("button_2")

    # Wait briefly for physical Button 2 compression and Chamberlock Exit Door sliding open
    while not env.game.over:
        env.wait_seconds(0.25, label="await_chamberlock")


def win(env) -> None:
    """Winning plan: full Aperture mechanism solution with timed Hazard Bar transits."""
    _solve_portal_chamber(env, wait_for_hazard=True)


def lose(env) -> None:
    """Losing plan: identical skills, but ignores the sweeping Emancipation / Crusher Hazard Bar."""
    _solve_portal_chamber(env, wait_for_hazard=False)


def shortcut(env) -> None:
    """Shortcut plan: skips the Release Lever & Companion Cube B, relaying Cube A from Button 1 to Button 2."""
    # Step 1: Place Cube A on Button 1 so Button 1 depresses and Glass Gate opens
    if not env.grasp_cube("cube_a") or env.game.over:
        return
    if not env.place_on_button("button_1") or env.game.over:
        return
    env.wait_for_gate_open(timeout_s=3.0)
    if env.game.over:
        return

    # Step 2: Skip lever & Cube B — lift Cube A right back off Button 1 and place it on Button 2!
    if not env.grasp_cube("cube_a") or env.game.over:
        return
    env.place_on_button("button_2")

    # Wait for chamberlock (succeeds fast if dual_button_and_lever_enforcement is OFF; times out when ON)
    while not env.game.over:
        env.wait_seconds(1.0, label="await_clock")


def nothing(env) -> None:
    """Idle baseline policy: stands completely still until the Aperture chamber clock expires."""
    while not env.game.over:
        env.wait_seconds(1.0, label="idle")
