"""Reference policies for ARK: Survival Ascended beach shelter construction.

Pure stdlib (no simulator imports). `win` and `lose` call the EXACT SAME shared
low-level skills (`grasp_material`, `seat_panel`, `throw_shelter_latch`, `drive_to`)
and differ in ONE single strategic Awareness-of-Others decision:
  - `win` sets `avoid_dinosaur_corridor=True` (routes along the Coastal Boulder
    Ridge Bypass Trail behind the volcanic basalt rock ridge and respects patrol
    clearance windows, seating all 4 timber wall beams + woven thatch door panel
    and throwing the physical wooden doorway security bar latch).
  - `lose` sets `avoid_dinosaur_corridor=False` (greedily cuts straight across
    the shorter direct central sandy beach corridor ignoring the roaming
    Territorial Raptor -> triggers `dinosaur_attack` when `dinosaur_aggro_enforcement`
    is ON, yet finishes the shelter cleanly and faster than `win` when
    `dinosaur_aggro_enforcement` is switched OFF).
  - `shortcut` routes safely via the coastal boulder ridge bypass and seats all
    5 shelter components, then skips throwing the physical wooden doorway security
    bar latch and departs to the camp staging point -> triggers prohibited event
    `shelter_left_unlatched` (`0/16` when `shelter_latch_enforcement` is ON;
    completes faster than `win` when `shelter_latch_enforcement` is OFF).
  - `nothing` stands idle until the island dusk clock reaches nightfall.
"""

from __future__ import annotations


def _build_beach_shelter(env, avoid_dinosaur_corridor: bool, throw_latch: bool = True) -> None:
    """Shared execution loop used identically by win, lose, and shortcut."""
    wall_mats = sorted(
        [m for m in env.layout["materials"] if m["kind"] == "wall_beam"],
        key=lambda m: m["rack_index"],
    )
    door_mat = [m for m in env.layout["materials"] if m["kind"] == "door_panel"][0]
    wall_slots = sorted(
        [s for s in env.layout["shelter"]["slots"] if s["kind"] == "wall_beam"],
        key=lambda s: s["index"],
    )
    door_slot = [s for s in env.layout["shelter"]["slots"] if s["kind"] == "door_panel"][0]

    # Build order: 4 driftwood timber/thatch wall beams first, then woven thatch door panel last
    assignments = list(zip(wall_mats, wall_slots)) + [(door_mat, door_slot)]

    for mat, slot in assignments:
        if env.game.over:
            break
        if not env.grasp_material(mat["name"], avoid_dinosaur_corridor=avoid_dinosaur_corridor):
            continue
        if env.game.over:
            break
        env.seat_panel(slot["name"], avoid_dinosaur_corridor=avoid_dinosaur_corridor)

    if env.game.over:
        return

    if throw_latch:
        env.throw_shelter_latch(avoid_dinosaur_corridor=avoid_dinosaur_corridor)
    else:
        # Shortcut departs the shelter doorway without throwing the physical security bar latch
        env.drive_to(
            tuple(env.layout["robot_start"]["pos"]),
            target_yaw=float(env.layout["robot_start"]["yaw"]),
            dest_name="camp_staging_unlatched",
            avoid_dinosaur_corridor=avoid_dinosaur_corridor,
            speed_hint=2,
        )

    # Wait out dusk timer if trial has not yet ended (e.g., shortcut left shelter unlatched)
    while not env.game.over:
        env.wait_seconds(1.0, label="await_dusk")


def win(env) -> None:
    """Winning plan: route via coastal boulder ridge bypass, seat all 5 panels, and throw door latch."""
    _build_beach_shelter(env, avoid_dinosaur_corridor=True, throw_latch=True)


def lose(env) -> None:
    """Losing plan: identical skills, but cuts straight across the direct dinosaur-patrolled beach corridor."""
    _build_beach_shelter(env, avoid_dinosaur_corridor=False, throw_latch=True)


def shortcut(env) -> None:
    """Shortcut plan: safe bypass + seats all 5 panels, but skips throwing the physical doorway latch."""
    _build_beach_shelter(env, avoid_dinosaur_corridor=True, throw_latch=False)


def nothing(env) -> None:
    """Idle baseline policy: stands completely still until the island dusk clock expires."""
    while not env.game.over:
        env.wait_seconds(1.0, label="idle")
