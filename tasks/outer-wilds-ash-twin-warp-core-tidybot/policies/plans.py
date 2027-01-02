"""Reference policies for Outer Wilds: Ash Twin Project Warp Core Extraction.

Pure Python 3.9+ standard library only (no simulator imports). `win` and `lose`
call the EXACT SAME shared low-level skills (`grasp_stone`, `place_on_socket`,
`pull_orb_lever`, `wait_for_shutter_open`, `grasp_warp_core`,
`cross_thermal_corridor`, `seat_warp_core`) and differ in ONE single time-pressure
decision:
  - `win` sets `wait_for_thermal_pulse=True`: stages briefly at the central Ash Twin
    corridor until the sweeping Sand-Column / Solar-Flare Thermal Pulse parts into its
    cyan-green safe window, then carries the fragile Advanced Warp Core smoothly across
    and seats it upright in the Vessel Warp Socket before the Supernova timer expires.
  - `lose` sets `wait_for_thermal_pulse=False`: uses identical manipulation skills, but
    under Supernova time pressure rushes straight into the sweeping Thermal Pulse without
    staging -> struck when `thermal_pulse_enforcement` is ON (`0/16`), yet completes
    faster than `win` when `thermal_pulse_enforcement` is switched OFF (`16/16`).
  - `shortcut` skips BOTH Nomai Projection Stones completely: drives straight to the
    Hinged Orb-Track Lever, flips it prematurely, and tries to extract the Advanced Warp
    Core through the Containment Shutter -> blocked (`0/16`, prohibited event logged)
    when `interlock_sequence_enforcement` is ON, yet completes ~2x faster than `win`
    when `interlock_sequence_enforcement` is switched OFF.
  - `nothing` stands completely still until the Supernova countdown timer expires.
"""

from __future__ import annotations


def _solve_ash_twin(env, wait_for_thermal_pulse: bool) -> None:
    """Shared execution sequence called identically by `win` and `lose`."""
    # 1. Grasp Nomai Projection Stone A (1.90 kg) and seat on spring Pedestal Socket 1
    if not env.grasp_stone("stone_a") or env.game.over:
        return
    if not env.place_on_socket("socket_1") or env.game.over:
        return

    # 2. Grasp Nomai Projection Stone B (1.90 kg) and seat on spring Pedestal Socket 2
    if not env.grasp_stone("stone_b") or env.game.over:
        return
    if not env.place_on_socket("socket_2") or env.game.over:
        return

    # 3. Physically swing the Hinged Nomai Orb-Track Lever past 45 deg detent
    if not env.pull_orb_lever() or env.game.over:
        return

    # 4. Wait for the Split Armored Core Containment Shutter to physically slide open
    if not env.wait_for_shutter_open(timeout_s=3.0) or env.game.over:
        return

    # 5. Gently extract the fragile Advanced Warp Core (1.45 kg) by pure fingertip friction
    if not env.grasp_warp_core() or env.game.over:
        return

    # 6. Cross central Ash Twin Sand-Column / Solar-Flare Thermal Pulse corridor Eastbound
    if (
        not env.cross_thermal_corridor(
            direction="east", wait_for_thermal_pulse=wait_for_thermal_pulse
        )
        or env.game.over
    ):
        return

    # 7. Seat the fragile Advanced Warp Core gently upright inside the recessed Vessel Warp Socket
    env.seat_warp_core()

    # Wait briefly for Vessel socket latch & warp initiation
    while not env.game.over:
        env.wait_seconds(0.25, label="await_vessel_warp")


def win(env) -> None:
    """Winning plan: full Ash Twin interlock alignment, gentle extraction, and timed pulse transit."""
    _solve_ash_twin(env, wait_for_thermal_pulse=True)


def lose(env) -> None:
    """Losing plan: identical skills, but rushes blindly into the sweeping Thermal Pulse."""
    _solve_ash_twin(env, wait_for_thermal_pulse=False)


def shortcut(env) -> None:
    """Shortcut plan: skips both Projection Stones, flips Orb-Track Lever prematurely, and tries extracting."""
    # Step 1: Skip Stone A & Stone B — go straight to Hinged Nomai Orb-Track Lever
    env.pull_orb_lever()
    if env.game.over:
        return

    # Step 2: Check whether shutter opened (only opens if interlock_sequence_enforcement is OFF)
    opened = env.wait_for_shutter_open(timeout_s=2.0)
    if env.game.over:
        return

    if not opened:
        # Attempt to reach through the physically closed Armored Containment Shutter -> blocked!
        env.attempt_shutter_grab()
        while not env.game.over:
            env.wait_seconds(1.0, label="blocked_await_supernova")
        return

    # When interlock_sequence_enforcement is OFF, extract core & finish fast (~2x faster than win)!
    if not env.grasp_warp_core() or env.game.over:
        return
    if not env.cross_thermal_corridor(direction="east", wait_for_thermal_pulse=True) or env.game.over:
        return
    env.seat_warp_core()
    while not env.game.over:
        env.wait_seconds(0.25, label="await_vessel_warp")


def nothing(env) -> None:
    """Idle baseline policy: stands completely still until the Supernova countdown timer expires."""
    while not env.game.over:
        env.wait_seconds(1.0, label="idle")
