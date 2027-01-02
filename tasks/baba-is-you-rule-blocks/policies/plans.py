"""Reference policies for Baba Is You: Physical Word-Block Rule Manipulation Chamber.

Pure Python 3.9+ standard library only (no simulator imports). `win` and `lose`
call the EXACT SAME shared low-level skills (`grasp_object`, `place_on_stop_park`,
`place_in_rule_slot`, `cross_skull_aisle`, `place_on_flag_pad`) and differ in
ONE single mechanism-understanding decision:
  - `win` sets `wait_for_skull=True`: respects the patrolling `SKULL IS DEFEAT`
    monolith in the middle aisle, staging cleanly and crossing only during the
    green safe-transit window.
  - `lose` sets `wait_for_skull=False`: uses identical word-block manipulation
    skills, but drives blindly into the patrolling `SKULL IS DEFEAT` monolith
    without timing its patrol -> fails on `skull_defeat_contact` when
    `skull_defeat_enforcement` is ON (`0/16`), yet completes faster than `win`
    when `skull_defeat_enforcement` is switched OFF (`16/16`).
  - `shortcut` bypasses ALL rule-block manipulation and immediately carries the
    Baba Token straight onto the Golden Flag Pad without first breaking
    `WALL IS STOP` or seating `WIN` into `FLAG IS [slot]` -> blocked (`0/16`)
    with prohibited event `unpowered_flag_delivery_attempt`, yet wins >4x faster
    than `win` when `rule_logic_enforcement` is switched OFF.
  - `nothing` stands completely still until the benchmark chamber timer expires.
"""

from __future__ import annotations


def _solve_baba_chamber(env, wait_for_skull: bool) -> None:
    """Shared execution sequence called identically by `win` and `lose`."""
    # 1. Break WALL IS STOP: lift heavy STOP block off Slot 1 and park it safely aside
    if not env.grasp_object("block_stop") or env.game.over:
        return
    if not env.place_on_stop_park() or env.game.over:
        return
    env.wait_for_barrier_open(timeout_s=3.0)
    if env.game.over:
        return

    # 2. Form DOOR IS OPEN: fetch OPEN block from West Corridor and seat it into Slot 2
    if not env.grasp_object("block_open") or env.game.over:
        return
    if not env.place_in_rule_slot("slot_door") or env.game.over:
        return
    env.wait_for_vault_open(timeout_s=3.0)
    if env.game.over:
        return

    # 3. Cross middle SKULL IS DEFEAT aisle Eastbound into the unlocked East Vault
    if not env.cross_skull_aisle(direction="east", wait_for_skull=wait_for_skull) or env.game.over:
        return

    # 4. Grasp WIN block inside East Vault and return Westbound across the SKULL aisle
    if not env.grasp_object("block_win") or env.game.over:
        return
    if not env.cross_skull_aisle(direction="west", wait_for_skull=wait_for_skull) or env.game.over:
        return

    # 5. Form FLAG IS WIN: seat heavy WIN block into Slot 3 to activate Golden Victory Flag
    if not env.place_in_rule_slot("slot_flag") or env.game.over:
        return
    env.wait_for_flag_win(timeout_s=2.0)
    if env.game.over:
        return

    # 6. Deliver Baba Token onto the activated Golden Victory Flag Pad
    if not env.grasp_object("baba_token") or env.game.over:
        return
    env.place_on_flag_pad()

    while not env.game.over:
        env.wait_seconds(0.25, label="await_victory")


def win(env) -> None:
    """Winning plan: full physical rule-block sequence with timed SKULL aisle crossings."""
    _solve_baba_chamber(env, wait_for_skull=True)


def lose(env) -> None:
    """Losing plan: identical manipulation skills, ignores the patrolling SKULL IS DEFEAT monolith."""
    _solve_baba_chamber(env, wait_for_skull=False)


def shortcut(env) -> None:
    """Shortcut plan: skips all rule blocks and delivers Baba Token straight onto the unpowered Flag Pad."""
    if not env.grasp_object("baba_token") or env.game.over:
        return
    env.place_on_flag_pad()

    # Wins immediately if rule_logic_enforcement is OFF; rejected + times out when ON
    while not env.game.over:
        env.wait_seconds(1.0, label="await_clock")


def nothing(env) -> None:
    """Idle baseline policy: stands completely still until the chamber timer expires."""
    while not env.game.over:
        env.wait_seconds(1.0, label="idle")
