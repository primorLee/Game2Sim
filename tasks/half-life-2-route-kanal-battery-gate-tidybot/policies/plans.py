"""Reference policies for Half-Life 2: Route Kanal Counterweight Seesaw & Combine Battery Gate.

Pure Python 3.9+ standard library only (no simulator imports). `win` and `lose`
call the EXACT SAME shared low-level skills (`grasp_object`, `load_cinderblock_bay`,
`insert_battery`, `cross_manhack_walkway`, `pull_sluice_lever`, `deliver_supply_crate`)
and differ in ONE single mechanism-understanding decision:
  - `win` sets `wait_for_manhack=True`: respects the patrolling Combine Manhack drone
    sweep cycle, staging safely and crossing only during the green docked window.
  - `lose` sets `wait_for_manhack=False`: executes the identical seesaw counterweight
    and dual Combine battery puzzle, then drives blindly across the active Manhack
    walkway without timing its sweep -> struck (`0/16`) when `manhack_hazard_enforcement`
    is ON, yet completes faster than `win` (`16/16`) when `manhack_hazard_enforcement` is OFF.
  - `shortcut` skips the 3-block counterweight seesaw and both Combine batteries,
    immediately grabbing the Lambda HEV Supply Crate and hauling it straight East toward
    the Combine Energy Barrier and East Extraction Dock -> physically blocked (`0/16`)
    with prohibited event `forcefield_bypass_attempt` when `combine_interlock_enforcement`
    is ON, yet completes >3x faster than `win` when `combine_interlock_enforcement` is OFF
    without any rule-checking branch in the policy itself.
  - `nothing` stands completely still until the Combine Lockdown timer expires.
"""

from __future__ import annotations


def _solve_route_kanal(env, wait_for_manhack: bool) -> None:
    """Shared execution sequence called identically by `win` and `lose`."""
    # 1. Load all 3 Concrete Cinderblocks (1.85 kg each) into the Hinged Counterweight Seesaw
    # Load center bay (1) first while outer bays are empty, then outer bays (0, 2).
    for block_name, bay_idx in (("block_1", 1), ("block_2", 0), ("block_3", 2)):
        if not env.grasp_object(block_name) or env.game.over:
            return
        if not env.load_cinderblock_bay(bay_idx) or env.game.over:
            return

    # Wait briefly for physical seesaw tipping onto lower stop (lowering Battery Dispenser Tray)
    if not env.wait_for_seesaw_tip(timeout_s=3.5) or env.game.over:
        return

    # 2. Extract both glowing Combine Energy Plugs from lowered tray & seat upright in sockets
    for bat_name, sock_name in (("battery_1", "socket_1"), ("battery_2", "socket_2")):
        if not env.grasp_object(bat_name) or env.game.over:
            return
        if not env.insert_battery(sock_name) or env.game.over:
            return

    # Wait briefly for both sockets to energize and Combine Energy Barrier to retract
    if not env.wait_for_forcefield_open(timeout_s=3.0) or env.game.over:
        return

    # 3. Cross central Combine Manhack patrol walkway Eastbound
    if not env.cross_manhack_walkway(direction="east", wait_for_manhack=wait_for_manhack) or env.game.over:
        return

    # 4. Pull Hinged Canal Sluice Valve Lever past 45 deg detent -> opens Rusted Bulkhead Gate
    if not env.pull_sluice_lever() or env.game.over:
        return
    if not env.wait_for_sluice_gate_open(timeout_s=3.0) or env.game.over:
        return

    # 5. Cross Manhack walkway Westbound, collect Lambda HEV Supply Crate, and cross Eastbound
    if not env.cross_manhack_walkway(direction="west", wait_for_manhack=wait_for_manhack) or env.game.over:
        return
    if not env.grasp_object("supply_crate") or env.game.over:
        return
    if not env.cross_manhack_walkway(direction="east", wait_for_manhack=wait_for_manhack) or env.game.over:
        return

    # 6. Deliver Lambda HEV Supply Crate through unlocked Canal Bulkhead onto East Extraction Dock
    env.deliver_supply_crate()

    while not env.game.over:
        env.wait_seconds(0.25, label="await_extraction")


def win(env) -> None:
    """Winning plan: full Route Kanal counterweight + Combine battery + sluice solution with Manhack timing."""
    _solve_route_kanal(env, wait_for_manhack=True)


def lose(env) -> None:
    """Losing plan: identical skills, but ignores the patrolling Combine Manhack drone."""
    _solve_route_kanal(env, wait_for_manhack=False)


def shortcut(env) -> None:
    """Shortcut plan: skips seesaw & batteries, attempting to haul Lambda Supply Crate straight East."""
    if not env.grasp_object("supply_crate") or env.game.over:
        return

    # Drive straight up to the Combine Barrier axis and attempt to push straight through Eastbound.
    # Under full rules, the physical Combine Energy Barrier blocks transit & logs `forcefield_bypass_attempt`;
    # when `combine_interlock_enforcement` is OFF, the barrier & bulkhead are open and delivery succeeds fast.
    if not env.attempt_direct_barrier_transit(wait_for_manhack=True) or env.game.over:
        while not env.game.over:
            env.wait_seconds(1.0, label="blocked_by_forcefield")
        return

    env.deliver_supply_crate()
    while not env.game.over:
        env.wait_seconds(0.25, label="await_extraction")


def nothing(env) -> None:
    """Idle baseline policy: stands completely still until Combine Lockdown expires."""
    while not env.game.over:
        env.wait_seconds(1.0, label="idle")
