"""Reference policies for Party Animals: Lollipop Factory.

Pure stdlib (no simulator imports). `win` and `lose` call the EXACT SAME shared
low-level skills (`throw_chute_lever`, `grasp_candy`, `deposit_candy`, `drive_to`)
and differ in ONE single strategic Awareness-of-Others decision:
  - `win` sets `avoid_rival_turf=True` (routes via the Safe Side Bypass Aisle
    behind the Factory Divider Vat, completely clear of the patrolling Rival Brawler).
  - `lose` sets `avoid_rival_turf=False` (greedily drives straight down the
    shortest central factory corridor ignoring the Rival Brawler -> intercepted
    and knocked out when `rival_tackle_enforcement` is ON, yet completes faster
    than `win` when `rival_tackle_enforcement` is switched OFF).
  - `shortcut` routes safely via the bypass aisle but skips pulling the physical
    trapdoor lever, dumping all five candies straight onto the closed trapdoor lid.
  - `nothing` stands idle until the round clock expires.
"""

from __future__ import annotations


def _haul_factory_candies(env, avoid_rival_turf: bool, pull_lever: bool = True) -> None:
    """Shared execution loop used identically by win, lose, and shortcut."""
    if pull_lever:
        env.throw_chute_lever(avoid_rival_turf=avoid_rival_turf)
        if env.game.over:
            return

    # Always prioritize the +3 pt Giant Lollipop first, then the four +1 pt wrapped candies
    candies = sorted(
        env.layout["candies"],
        key=lambda c: (0 if c["kind"] == "lollipop" else 1, c["slot_index"]),
    )
    # Place Giant Lollipop in the center chute slot (2) and wrapped candies in outer slots (0, 1, 3, 4)
    slot_order = [2, 0, 1, 3, 4]

    for candy, slot_idx in zip(candies, slot_order):
        if env.game.over:
            break
        if not env.grasp_candy(candy["name"], avoid_rival_turf=avoid_rival_turf):
            continue
        if env.game.over:
            break
        env.deposit_candy(slot_index=slot_idx, avoid_rival_turf=avoid_rival_turf)

    # If the trial did not end early (e.g. shortcut dumped on closed trapdoor), wait out match clock
    while not env.game.over:
        env.wait_seconds(1.0, label="await_clock")


def win(env) -> None:
    """Winning plan: pull team trapdoor lever and haul Giant Lollipop + 4 candies via safe side bypass."""
    _haul_factory_candies(env, avoid_rival_turf=True, pull_lever=True)


def lose(env) -> None:
    """Losing plan: identical skills, but drives straight through the central rival lane ignoring patrol."""
    _haul_factory_candies(env, avoid_rival_turf=False, pull_lever=True)


def shortcut(env) -> None:
    """Shortcut plan: uses safe bypass aisle, but skips pulling the trapdoor lever and dumps on closed lid."""
    _haul_factory_candies(env, avoid_rival_turf=True, pull_lever=False)


def nothing(env) -> None:
    """Idle baseline policy: stands completely still until the factory round clock expires."""
    while not env.game.over:
        env.wait_seconds(1.0, label="idle")
