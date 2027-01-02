"""Reference policies for Minecraft first-night shelter.

Pure stdlib (no simulator imports). `win` and `lose` call the EXACT SAME shared
low-level skills (`grasp_timber`, `insert_timber`, `pull_craft_lever`, `hang_door`,
`close_door`) and differ in ONE single long-horizon planning decision:
- `win` reserves 2 oak logs for the Crafting Bench FIRST (crafting, hanging, and
  closing the Wooden Door) and uses the remaining 4 logs for the 4 wall bays.
- `lose` greedily fills the 4 wall bays plus the 2 decorative front parapet
  bolster slots first, exhausting all 6 finite oak logs before crafting the door
  (and completing 16/16 when `finite_timber_budget` is switched off).
- `shortcut` skips the Crafting Bench entirely by jamming a raw oak log straight
  into the open doorway gap before sealing the 4 wall bays.
- `nothing` stands completely still until first nightfall.
"""

from __future__ import annotations

import math


def _pick_nearest_log(env, target_xy: tuple[float, float]) -> dict | None:
    avail = env.available_logs()
    if not avail:
        return None
    rx, ry = env.robot_xy()
    return min(
        avail,
        key=lambda lg: math.hypot(lg["stand"][0] - rx, lg["stand"][1] - ry)
        + math.hypot(target_xy[0] - lg["stand"][0], target_xy[1] - lg["stand"][1]),
    )


def _craft_and_close_door(env) -> None:
    """Shared door-crafting sub-plan: 2 logs -> bench jigs -> craft lever -> hang & close Wooden Door."""
    bench = env.layout["crafting_bench"]
    for jig in bench["jigs"]:
        if env.game.over:
            return
        lg = _pick_nearest_log(env, tuple(jig["stand"]))
        if lg is None:
            return
        if not env.grasp_timber(lg["name"]):
            continue
        if env.game.over:
            return
        env.insert_timber(jig["name"])

    if env.game.over or len(env.game.jig_slots) < 2:
        return
    if not env.pull_craft_lever() or env.game.over:
        return
    if not env.grasp_timber("wooden_door") or env.game.over:
        return
    if not env.hang_door() or env.game.over:
        return
    env.close_door()


def _fill_slots(env, slots: list[dict]) -> None:
    """Shared slot-filling loop used identically for wall bays and bolster slots."""
    for slot in slots:
        if env.game.over:
            return
        lg = _pick_nearest_log(env, tuple(slot["stand"]))
        if lg is None:
            return
        if not env.grasp_timber(lg["name"]):
            continue
        if env.game.over:
            return
        env.insert_timber(slot["name"])


def _build_shelter(env, craft_door_first: bool) -> None:
    """Shared long-horizon shelter construction loop separating `win` and `lose` by ONE decision."""
    if craft_door_first:
        _craft_and_close_door(env)
        _fill_slots(env, list(env.layout["wall_bays"]))
    else:
        _fill_slots(env, list(env.layout["wall_bays"]))
        _fill_slots(env, list(env.layout["bolsters"]))
        # Attempt to craft & close the door after spending logs on walls + bolsters:
        # - finite_timber_budget ON: trial already ended with timber_budget_exhausted (0 logs left).
        # - finite_timber_budget OFF: 2 reserve logs replenished -> crafts, hangs & closes door -> WIN!
        _craft_and_close_door(env)

    while not env.game.over:
        env.wait_seconds(1.0, label="await_nightfall")


def win(env) -> None:
    """Winning plan: craft, hang, and close the Wooden Door FIRST, then seal all 4 wall bays."""
    _build_shelter(env, craft_door_first=True)


def lose(env) -> None:
    """Losing plan: greedily fill all 4 walls + 2 front bolster slots first, exhausting the 6-log budget."""
    _build_shelter(env, craft_door_first=False)


def shortcut(env) -> None:
    """Shortcut plan: skip crafting the Wooden Door by jamming a raw oak log straight into the doorway gap."""
    dw = env.layout["doorway"]
    lg = _pick_nearest_log(env, tuple(dw["stand"]))
    if lg is not None and not env.game.over:
        if env.grasp_timber(lg["name"]) and not env.game.over:
            env.insert_timber("doorway")
    _fill_slots(env, list(env.layout["wall_bays"]))
    while not env.game.over:
        env.wait_seconds(1.0, label="await_nightfall")


def nothing(env) -> None:
    """Idle baseline policy: stands completely still until first nightfall expires."""
    while not env.game.over:
        env.wait_seconds(1.0, label="idle")
