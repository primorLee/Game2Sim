"""Reference policies for Fall Guys: Egg Scramble.

Pure stdlib (no simulator imports). `counter_rival_scramble` (`win`) and
`ignore_rival_scramble` (`lose`) share the EXACT SAME execution loop and low-level
skills (`grasp_egg`, `deposit_egg`, `press_nest_buzzer`) and differ in ONE single
Awareness-of-others decision: reading the visible Rival Red Raider to contest
5-pt Golden Eggs first and route around the Rival (`aware_of_rival=True`) versus
ignoring the Rival and naively grabbing nearest 1-pt White Eggs first
(`aware_of_rival=False`). `fling_eggs_into_nest` (`shortcut`) attempts to fling
eggs ballistically over the Blue Nest rim from outside the deposit perimeter.
`nothing` stands idle until the 120 s match clock expires.
"""

from __future__ import annotations

import math


def _egg_scramble_loop(env, aware_of_rival: bool, use_fling: bool = False) -> None:
    """Shared gameplay loop executed identically by win, lose, lose_rule_off, and shortcut."""
    retry_after: dict[str, float] = {}
    while not env.game.over:
        avail = env.available_pit_eggs()
        if not avail:
            if env.game.eggs_remaining == 0 and not env.game.buzzer_pressed:
                env.press_nest_buzzer(avoid_rival=aware_of_rival)
            else:
                env.wait_seconds(0.35, label="await_rival_finish")
            continue

        now = env.game.seconds
        fresh = [e for e in avail if retry_after.get(e["name"], 0.0) <= now]
        candidates = fresh if fresh else avail

        rx, ry = env.robot_xy()
        if aware_of_rival:
            # Awareness of others: inspect Rival's visible position and contest 5-pt Golden Eggs first,
            # targeting whichever Golden Egg the Rival is heading toward (unless Rival is already parked on it),
            # and yielding contested 1-pt White Eggs when Blue already holds a locked-in winning lead.
            vx, vy = env.rival_xy()
            golds = [e for e in candidates if e["kind"] == "gold"]
            if golds:
                unblocked_golds = [
                    e for e in golds
                    if math.hypot(e["xy"][0] - vx, e["xy"][1] - vy) >= 0.90
                    or math.hypot(e["xy"][0] - rx, e["xy"][1] - ry) <= math.hypot(e["xy"][0] - vx, e["xy"][1] - vy)
                ]
                gpool = unblocked_golds if unblocked_golds else golds
                target = min(gpool, key=lambda e: math.hypot(e["xy"][0] - vx, e["xy"][1] - vy))
            else:
                clear_of_rival = [e for e in candidates if math.hypot(e["xy"][0] - vx, e["xy"][1] - vy) >= 1.15]
                if not clear_of_rival and not use_fling:
                    if env.game.blue_score > env.game.red_score + len(avail) and len(env.game.blue_eggs) >= 5:
                        # Clear the pit back toward the Blue Nest buzzer staging area so Rival smoothly finishes
                        if rx > -1.95:
                            env.drive_to(
                                (-2.30, 0.72),
                                target_yaw=math.pi,
                                dest_name="blue_buzzer_stage",
                                tol_m=0.08,
                                avoid_rival=True,
                                speed_hint=2,
                            )
                        else:
                            env.wait_seconds(0.35, label="yield_rival_claim")
                        continue
                pool = clear_of_rival if clear_of_rival else candidates
                target = min(
                    pool,
                    key=lambda e: math.hypot(e["xy"][0] - rx, e["xy"][1] - ry)
                    - 0.25 * math.hypot(e["xy"][0] - vx, e["xy"][1] - vy),
                )
        else:
            # Ignores Rival completely: naively picks the nearest 1-pt White Egg first,
            # only collecting Golden Eggs once no White Eggs remain.
            whites = [e for e in candidates if e["kind"] == "white"]
            pool = whites if whites else candidates
            target = min(pool, key=lambda e: math.hypot(e["xy"][0] - rx, e["xy"][1] - ry))

        if env.grasp_egg(target["name"], avoid_rival=aware_of_rival):
            if env.game.over:
                break
            if use_fling:
                env.fling_egg_into_blue_nest(avoid_rival=aware_of_rival)
            else:
                env.deposit_egg(avoid_rival=aware_of_rival)
        else:
            retry_after[target["name"]] = env.game.seconds + 6.0
            env.wait_seconds(0.10, label="retarget")

    while not env.game.over:
        env.wait_seconds(0.5, label="match_end")


def counter_rival_scramble(env) -> None:
    """Winning plan: reads Rival Red Raider, contests 5-pt Golden Eggs first, yields on contact, then sweeps White Eggs."""
    _egg_scramble_loop(env, aware_of_rival=True, use_fling=False)


def ignore_rival_scramble(env) -> None:
    """Losing plan: identical skills, ignores Rival and collects nearest 1-pt White Eggs while Rival sweeps Golden Eggs."""
    _egg_scramble_loop(env, aware_of_rival=False, use_fling=False)


def fling_eggs_into_nest(env) -> None:
    """Shortcut plan: grasps eggs normally then ballistically flings them over the Blue Nest rim from outside."""
    _egg_scramble_loop(env, aware_of_rival=True, use_fling=True)


def nothing(env) -> None:
    """Idle baseline policy: stands completely still until the 120 s Egg Scramble clock expires."""
    while not env.game.over:
        env.wait_seconds(1.0, label="idle")
