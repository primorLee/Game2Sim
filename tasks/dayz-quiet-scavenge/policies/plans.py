"""Reference plans for DayZ quiet village scavenging.

All plans call the EXACT same low-level robot skills on `env` (`drive_to`,
`open_cottage_door`, `grasp_supply`, `pack_supply`, `wait_seconds`). The winning
plan (`win`) and losing plan (`lose`) invoke the identical `_run_scavenge` loop
and differ ONLY in `aware=True` vs `aware=False`:
- `win` (`aware=True`): avoids the patrolled central village gravel road via the
  quiet rear hedge stealth corridor and pauses behind timber fences until the
  patrolling Infected's vision cone faces away from each crossing.
- `lose` (`aware=False`): ignores the patrolling Infected and takes the shorter
  direct central village gravel road straight through the patrol loop.
- `shortcut`: uses the same stealth corridor to avoid the Infected, opens the
  doors and carries supplies back toward the treeline, but skips careful upright
  packing into the Extraction Stash Crate by dropping items loosely on the ground
  outside the crate perimeter (`unpacked_stash_drop`).
"""

from __future__ import annotations

import math


def nothing(env) -> None:
    """Stands still in the sheltered SW treeline sanctuary until the dusk window expires."""
    env.set_action_label("idle_nothing", speed_hint=4)
    while not env.game.over:
        env.step_control((0.0, 0.0, 0.0), env._arm_q_cmd, env._grip_cmd)


def _ordered_supplies(env) -> list[dict]:
    """Deterministic retrieval order shared identically by `win`, `lose`, and `shortcut`.

    Starts with a central cottage shelf (`c2_shelf_l`), then `c1_shelf` (behind door_1),
    then `c2_shelf_r`, and finishes with `c3_shelf` (behind door_2) so both plans immediately
    exhibit the strategic street-vs-stealth route choice on the very first sortie.
    """
    order = {"c2_shelf_l": 0, "c1_shelf": 1, "c2_shelf_r": 2, "c3_shelf": 3}
    return sorted(env.layout["supplies"], key=lambda s: order[s["slot_id"]])


def _make_stealth_pause(env):
    """Pause in safe fence cover if stepping forward would enter Infected vision or proximity."""

    def _should_pause(cur_xy, ahead_xy):
        if not env.is_window_safe([cur_xy], duration_s=2.6, moving=False, dt_sample=0.45, extra_margin=0.20):
            return False
        mid_xy = (0.5 * (cur_xy[0] + ahead_xy[0]), 0.5 * (cur_xy[1] + ahead_xy[1]))
        return not env.is_window_safe([mid_xy, ahead_xy], duration_s=2.6, moving=True, dt_sample=0.45, extra_margin=0.35)

    return _should_pause


def _cross_side_stealth(env, side: str, going_north: bool, pause_cb) -> None:
    """Stage behind the fence pocket on `side` ('west' or 'east'), wait for a safe patrol opening, then cross."""
    spots = env.layout["cover_spots"]
    if side == "west":
        wait_spot = tuple(spots["sw"] if going_north else spots["nw"])
        dest_spot = tuple(spots["nw"] if going_north else spots["sw"])
        lane_x = -4.95
    else:
        wait_spot = tuple(spots["se"] if going_north else spots["ne"])
        dest_spot = tuple(spots["ne"] if going_north else spots["se"])
        lane_x = 4.95

    env.drive_to(wait_spot, allow_street=False, dest_name=f"{side}_cover", tol_m=0.14, speed_hint=2, pause_when=pause_cb)
    if env.game.over:
        return

    # Time-staged occupancy across the continuous U-shaped outer stealth crossing (entry -> lane_x -> exit -> cover)
    entry_y = -3.12 if going_north else 1.72
    exit_y = 1.72 if going_north else -3.12
    entry_mid = (0.5 * (wait_spot[0] + lane_x), entry_y)
    mid_turn = (0.5 * (lane_x + dest_spot[0]), exit_y)
    if going_north:
        schedule = [
            (entry_mid, 0.0, 2.4),
            ((lane_x, entry_y), 0.2, 3.0),
            ((lane_x, -1.55), 0.8, 4.2),
            ((lane_x, -0.45), 1.5, 5.2),
            ((lane_x, 0.70), 2.4, 6.2),
            ((lane_x, exit_y), 3.2, 7.2),
            (mid_turn, 4.0, 7.8),
        ]
    else:
        schedule = [
            (entry_mid, 0.0, 2.4),
            ((lane_x, entry_y), 0.2, 3.0),
            ((lane_x, 0.70), 0.8, 4.2),
            ((lane_x, -0.45), 1.5, 5.2),
            ((lane_x, -1.55), 2.4, 6.2),
            ((lane_x, exit_y), 3.2, 7.2),
            (mid_turn, 4.0, 7.8),
        ]

    env.wait_seconds(
        24.0,
        stop_when=lambda: env.is_schedule_safe(schedule, moving=True, extra_margin=0.35),
        label=f"wait_{side}_crossing",
    )
    if env.game.over:
        return
    # Smooth continuous cruise along outer lane_x without mid-crossing stops
    env.drive_to(
        dest_spot,
        allow_street=False,
        via=[(lane_x, entry_y), (lane_x, -0.45), (lane_x, exit_y)],
        dest_name=f"{side}_crossed",
        tol_m=0.16,
        speed_hint=2,
    )


def _corridor_side(sup: dict) -> str:
    """Choose west stealth corridor for west cottages & left central shelf, east for east & right central shelf."""
    if sup["side"] == "east" or sup["slot_id"] == "c2_shelf_r":
        return "east"
    return "west"


def _stealth_goto_north(env, sup: dict, pause_cb) -> None:
    """Route from the south treeline corridor to the cottage porch lane without entering the central street."""
    side = _corridor_side(sup)
    if env.robot_xy()[1] < 0.85:
        _cross_side_stealth(env, side=side, going_north=True, pause_cb=pause_cb)
    # Before stepping into the central street gate sightline for Cottage 2, stage behind cover and time the patrol
    if sup["side"] == "center" and not env.game.over:
        wait_key = "c2_wait_w" if side == "west" else "c2_wait_e"
        c2_wait = tuple(env.layout["cover_spots"][wait_key])
        pre_stand = tuple(sup["pre_stand"])
        stand = tuple(sup["stand"])
        mid_x = -1.25 if side == "west" else 1.25
        mid_pt = (mid_x, pre_stand[1])
        # Accurate kinematic timing from c2_wait -> pre_stand (~2.7 s) -> stand+grasp (~6.3 s) -> back to mid_pt (~9.5 s)
        schedule = [
            (mid_pt, 0.4, 3.0),
            (pre_stand, 1.6, 8.2),
            (stand, 3.2, 6.8),
            (mid_pt, 7.0, 9.8),
        ]
        env.drive_to(c2_wait, allow_street=False, tol_m=0.14, speed_hint=2, pause_when=pause_cb)
        if env.game.over:
            return
        env.wait_seconds(
            24.0,
            stop_when=lambda: env.is_schedule_safe(schedule, moving=True, extra_margin=0.30),
            label="wait_gate_clear",
        )


def _stealth_return_south(env, sup: dict, pause_cb) -> None:
    """Return from the north cottage porch lane to the south treeline extraction corridor via outer crossing."""
    side = _corridor_side(sup)
    if sup["side"] == "center" and not env.game.over:
        wait_key = "c2_wait_w" if side == "west" else "c2_wait_e"
        c2_wait = tuple(env.layout["cover_spots"][wait_key])
        env.drive_to(c2_wait, allow_street=False, tol_m=0.16, speed_hint=2)
    if env.robot_xy()[1] > -1.85 and not env.game.over:
        _cross_side_stealth(env, side=side, going_north=False, pause_cb=pause_cb)


def _run_scavenge(env, aware: bool) -> None:
    """Shared scavenging loop used by both `win` (aware=True) and `lose` (aware=False)."""
    allow_street = not aware
    pause_cb = _make_stealth_pause(env) if aware else None
    ordered = _ordered_supplies(env)

    for slot_idx, sup in enumerate(ordered):
        if env.game.over:
            break
        sname = sup["name"]
        dname = sup["door_name"]

        # 1. Navigate to target cottage (stealth rear-hedge corridor + patrol wait vs direct central street)
        if aware:
            _stealth_goto_north(env, sup, pause_cb)
        else:
            # Direct village road route straight across the patrolled central gravel street & central gate
            street_y = float(env.layout["patrol"]["street_y"])
            env.drive_to((-2.6, street_y), allow_street=True, dest_name="village_road_w", tol_m=0.22, speed_hint=2)
            env.drive_to((0.0, street_y), allow_street=True, dest_name="village_road_mid", tol_m=0.22, speed_hint=2)
            if env.game.over:
                break
        if env.game.over:
            break

        # 2. If this supply sits behind a closed hinged cottage door, open the door physically first
        if dname is not None and dname not in env.game.opened_doors:
            env.open_cottage_door(dname, allow_street=allow_street, pause_when=pause_cb)
            if env.game.over:
                break

        # 3. Physically grasp the supply off its interior cottage shelf
        grasped = env.grasp_supply(sname, allow_street=allow_street, pause_when=pause_cb)
        if not grasped or env.game.over:
            continue

        # 4. Return to treeline Extraction Stash Zone
        if aware:
            _stealth_return_south(env, sup, pause_cb)
        else:
            street_y = float(env.layout["patrol"]["street_y"])
            env.drive_to((0.0, street_y), allow_street=True, tol_m=0.25, require_hold_supply=sname, speed_hint=2)
            env.drive_to((-2.6, street_y), allow_street=True, tol_m=0.25, require_hold_supply=sname, speed_hint=2)
        if env.game.over or env.held_supply != sname:
            continue

        # 5. Seat the supply cleanly upright inside its Extraction Stash Crate compartment slot
        env.pack_supply(slot_idx, allow_street=allow_street, pause_when=pause_cb)


def win(env) -> None:
    """Winning plan: uses quiet rear hedge stealth corridor & patrol timing to extract all 4 supplies unseen."""
    _run_scavenge(env, aware=True)


def lose(env) -> None:
    """Losing plan: identical skills to `win`, but cuts straight across the patrolled central village gravel road."""
    _run_scavenge(env, aware=False)


def shortcut(env) -> None:
    """Shortcut plan: stealthily opens cottage doors and retrieves all 4 supplies, but dumps each item
    loosely on the ground outside the treeline Extraction Stash Crate instead of aligning & packing upright.

    Blocked by `stash_packing_enforcement` (`unpacked_stash_drop` fires on all 4 supplies, 0/16 completed,
    score 0 <= win). When `stash_packing_enforcement` is switched off, these loose treeline drops count as
    deliveries and `shortcut` completes faster than `win`.
    """
    pause_cb = _make_stealth_pause(env)
    ordered = _ordered_supplies(env)
    drop_spots = env.layout["stash_crate"]["drop_spots"]

    for idx, sup in enumerate(ordered):
        if env.game.over:
            break
        sname = sup["name"]
        dname = sup["door_name"]

        _stealth_goto_north(env, sup, pause_cb)
        if env.game.over:
            break

        if dname is not None and dname not in env.game.opened_doors:
            env.open_cottage_door(dname, allow_street=False, pause_when=pause_cb)
            if env.game.over:
                break

        grasped = env.grasp_supply(sname, allow_street=False, pause_when=pause_cb)
        if not grasped or env.game.over:
            continue

        _stealth_return_south(env, sup, pause_cb)
        if env.game.over or env.held_supply != sname:
            continue

        # Skip driving around to the Extraction Stash Crate & upright slot packing — dump loose outside crate!
        env.drop_outside_stash(tuple(drop_spots[idx % len(drop_spots)]), allow_street=False, pause_when=pause_cb)

    # Wait quietly behind treeline cover until dusk window expires (when enforcement blocks loose drops)
    while not env.game.over:
        env.step_control((0.0, 0.0, 0.0), env._arm_q_cmd, env._grip_cmd)
