"""Reference plans for Left 4 Dead 2 Scavenge generator fueling.

All plans call the EXACT same low-level robot skills on `env` (`drive_to`, `grasp_can`,
`pour_at_generator`, `pull_lever`, `wait_seconds`). The winning plan (`flank_and_pour`)
and losing plan (`direct_run`) call the identical `_run_scavenge` loop and differ ONLY
in `aware=True` vs `aware=False` (whether to flank behind concrete piers and wait for
a safe patrol opening before entering exposed lanes and the generator apron).
"""

import math

from env.layout import point_clear


def nothing(env):
    """Stands still in the sheltered start bay until the Scavenge clock expires."""
    env.set_action_label("idle_nothing", speed_hint=4)
    while not env.game.over:
        env.step_control((0.0, 0.0, 0.0), env._arm_q_cmd, env._grip_cmd)


def _nearest_north_cover(env):
    """Pick the nearest north concrete pier cover pocket (nw or ne) on the robot's current side."""
    rx, _ = env.robot_xy()
    return tuple(env.layout["cover_spots"]["nw" if rx <= 0.0 else "ne"])


def _nearest_cover_for_xy(env, xy):
    """Pick the nearest of the four concrete pier cover pockets to `xy`."""
    spots = env.layout["cover_spots"]
    key = ("n" if xy[1] >= -0.3 else "s") + ("w" if xy[0] <= 0.0 else "e")
    return tuple(spots[key])


def _order_cans(env):
    """Order remaining unpoured cans cleanly: same side as robot first, then opposite side."""
    rx, ry = env.robot_xy()
    side_sign = -1.0 if rx <= 0.0 else 1.0
    cans = []
    for name in env.unpoured_cans():
        cp = env.can_pos(name)
        same_side = 0 if (float(cp[0]) * side_sign >= 0.0) else 1
        dist = math.hypot(float(cp[0]) - rx, float(cp[1]) - ry)
        cans.append((same_side, dist, name))
    cans.sort()
    return [name for _, _, name in cans]


def _make_stealth_pause(env):
    """Return a pause callback that halts in reliable cover whenever stepping ahead enters Infected LOS."""

    def _should_pause(cur_xy, ahead_xy):
        # Only pause if `cur_xy` itself stays safe while waiting; never freeze inside an exposed gap!
        if not env.is_window_safe([cur_xy], duration_s=3.0, moving=False, dt_sample=0.45, extra_margin=0.25):
            return False
        mid_xy = (0.5 * (cur_xy[0] + ahead_xy[0]), 0.5 * (cur_xy[1] + ahead_xy[1]))
        # Pause behind cover if either the midpoint or ahead point enters LOS or hearing in the next 3.0 s
        return not env.is_window_safe([mid_xy, ahead_xy], duration_s=3.0, moving=True, dt_sample=0.45, extra_margin=0.40)

    return _should_pause


def _prealign_can_spout_north(env):
    """While holding a can in cover facing +Y, flip joint7 if the spout currently faces south (-Y)."""
    can_name = env.held_can
    if can_name is None or env.game.over:
        return
    spout_dir = env.data.xmat[env.can_info[can_name]["bid"]].reshape(3, 3)[:, 0]
    if float(spout_dir[1]) < 0.0:
        from env.sim import Q_CARRY

        q_flip = Q_CARRY.copy()
        q_flip[6] = Q_CARRY[6] + math.pi
        env.move_arm_smooth(q_flip, 0.0, 0.40)


def _outer_mid_waypoint(env, side, going_south=False):
    """Pick a wide-outer-lane waypoint clearing the mid-gap (>3.75 m from patrol, outside 3.6 m LOS & 2.2 m hearing)."""
    ys = (-1.65, -1.95, -1.35, -0.20) if going_south else (1.15, 1.45, 0.85, 0.10)
    for ax in (5.05, 4.85, 4.65):
        for y in ys:
            pt = (round(side * ax, 3), y)
            if point_clear(pt, env._obs_static, 0.54):
                return pt
    return (round(side * 4.85, 3), -1.65 if going_south else 1.15)


def _drive_outer_past_gap(env, side, going_south, pause_cb=None):
    """Wait behind the pier if the Infected watches the outer mid-gap, then hug the outer wall across the gap."""
    gap_pts = [(side * 4.45, 0.25), (side * 4.45, -0.35), (side * 4.45, -0.95)]
    if env.is_window_safe([env.robot_xy()], duration_s=3.5, moving=False, extra_margin=0.25) and not env.is_window_safe(
        gap_pts, duration_s=5.0, moving=True, extra_margin=0.40
    ):
        env.wait_seconds(
            24.0,
            stop_when=lambda: env.is_window_safe(gap_pts, duration_s=5.0, moving=True, extra_margin=0.40),
            label="wait_mid_gap",
        )
    y_bands = (-1.65,) if going_south else (1.15,)
    for y_band in y_bands:
        pt = None
        for ax in (5.05, 4.85, 4.65):
            cand = (round(side * ax, 3), y_band)
            if point_clear(cand, env._obs_static, 0.54):
                pt = cand
                break
        if pt is not None:
            env.drive_to(pt, allow_central=False, tol_m=0.22, speed_hint=2, pause_when=pause_cb)


def _wait_for_safe_apron(env, mode="pour", max_wait_s=32.0):
    """Move behind nearest north concrete pier cover and wait until the time-staged apron run is safe."""
    cover_xy = _nearest_north_cover(env)
    pause_cb = _make_stealth_pause(env)
    side = -1.0 if cover_xy[0] <= 0.0 else 1.0
    # When coming from the south half of the atrium, hug the outer wall past the mid-gap (>3.75 m from patrol!)
    if env.robot_xy()[1] < 0.40:
        _drive_outer_past_gap(env, side, going_south=False, pause_cb=pause_cb)
    env.drive_to(
        cover_xy,
        target_yaw=math.pi / 2.0,
        allow_central=False,
        dest_name="pier_cover",
        tol_m=0.10,
        speed_hint=2,
        pause_when=pause_cb,
    )
    if mode == "pour":
        _prealign_can_spout_north(env)

    funnel_stand = tuple(env.layout["generator"]["pour_stand"])
    lever_stand = tuple(env.layout["generator"]["lever_stand"])
    mid_in = (side * 1.65, 2.90)
    mid_out = (side * 1.65, 2.90)

    if mode == "pour":
        # Phase-staged occupancy: approach [0.5..3.8], pour [1.8..10.2], retreat behind pier [6.4..13.2]
        schedule = [
            (mid_in, 0.5, 3.8),
            (funnel_stand, 1.8, 10.2),
            (mid_out, 6.4, 13.2),
        ]
    elif mode == "lever":
        mid_lev = (side * 1.65, 2.95)
        schedule = [
            (mid_lev, 0.5, 3.8),
            (lever_stand, 1.8, 8.2),
        ]
    else:  # "shortcut": throw from left-south of generator + immediate lever pull + retreat
        gx, gy = env.layout["generator"]["pos"]
        throw_pt = (gx - 0.50, gy - 1.30)
        schedule = [
            (mid_in, 0.5, 3.6),
            (throw_pt, 1.6, 6.8),
            (lever_stand, 3.4, 10.4),
            (mid_out, 8.0, 12.6),
        ]

    env.wait_seconds(
        max_wait_s,
        stop_when=lambda: env.is_schedule_safe(schedule, moving=True, extra_margin=0.45),
        label="wait_patrol_opening",
    )
    return cover_xy


def _cover_drop_xy(env, cover_xy):
    """Return a sheltered outer-wall spent-can bay behind the north pier (zero LOS, zero traffic obstruction)."""
    side = -1.0 if cover_xy[0] <= 0.0 else 1.0
    slot = env._spent_slot
    # Dedicated empty bay along outer wall (x ~= +-5.05, y in [1.15, 1.95]): >3.7 m from patrol, 0 crates, 0 cans!
    candidates = [
        (round(side * 5.05, 3), round(1.92 - 0.38 * ((slot + k) % 3), 3))
        for k in range(3)
    ] + [
        (round(side * 4.75, 3), round(1.88 - 0.36 * (slot % 3), 3)),
        (round(cover_xy[0] + side * 0.80, 3), round(cover_xy[1], 3)),
    ]
    for pt in candidates:
        if point_clear(pt, env._obs_static, 0.44):
            return pt
    return (round(cover_xy[0], 3), round(cover_xy[1], 3))


def _run_scavenge(env, aware):
    """Shared Scavenge controller used by both `flank_and_pour` (aware=True) and `direct_run` (aware=False)."""
    allow_central = not aware
    pause_cb = _make_stealth_pause(env) if aware else None
    max_attempts = 16
    attempts = 0

    while not env.game.over and env.game.cans_poured < env.game.quota and attempts < max_attempts:
        attempts += 1
        ordered = _order_cans(env)
        if not ordered:
            break
        target_can = ordered[0]

        if aware:
            rx, _ = env.robot_xy()
            cp = env.can_pos(target_can)
            # If switching sides, hug the outer wall past the mid-gap, stage behind south pier, and cross when clear
            if rx * float(cp[0]) < 0.0:
                from_key = "sw" if rx <= 0.0 else "se"
                to_key = "se" if rx <= 0.0 else "sw"
                south_from = tuple(env.layout["cover_spots"][from_key])
                south_to = tuple(env.layout["cover_spots"][to_key])
                s_sign = -1.0 if rx <= 0.0 else 1.0
                if env.robot_xy()[1] > -0.40:
                    _drive_outer_past_gap(env, s_sign, going_south=True, pause_cb=pause_cb)
                env.drive_to(
                    south_from,
                    allow_central=False,
                    dest_name="south_cover",
                    tol_m=0.14,
                    speed_hint=2,
                    pause_when=pause_cb,
                )
                cross_sched = [
                    ((s_sign * 1.6, -3.95), 0.5, 4.2),
                    ((0.0, -3.95), 1.8, 5.8),
                    ((-s_sign * 1.6, -3.95), 3.2, 7.2),
                ]
                env.wait_seconds(
                    28.0,
                    stop_when=lambda: env.is_schedule_safe(cross_sched, moving=True, extra_margin=0.45),
                    label="wait_south_crossing",
                )
                env.drive_to(
                    south_to,
                    allow_central=False,
                    dest_name="south_cross_done",
                    tol_m=0.16,
                    speed_hint=2,
                )
            elif (env.robot_xy()[1] < -0.50 and float(cp[1]) > 0.70) or (env.robot_xy()[1] > 0.50 and float(cp[1]) < -0.70):
                # Moving fully north<->south across the mid-gap on the same side: wait if watched and hug outer wall!
                s_sign = -1.0 if rx <= 0.0 else 1.0
                _drive_outer_past_gap(env, s_sign, going_south=(float(cp[1]) < env.robot_xy()[1]), pause_cb=pause_cb)

            # Before entering a north-corner or exposed can stand pose, wait in reliable cover until clear
            can_meta = next((c for c in env.layout["cans"] if c["name"] == target_can), None)
            if can_meta is not None:
                cstand = tuple(can_meta["stand_pos"])
                c_mid = (0.5 * (env.robot_xy()[0] + cstand[0]), 0.5 * (env.robot_xy()[1] + cstand[1]))
                if not env.is_window_safe([cstand, c_mid], duration_s=6.5, moving=True, extra_margin=0.35):
                    safe_wait = _nearest_cover_for_xy(env, env.robot_xy())
                    if not env.is_window_safe([env.robot_xy()], duration_s=4.0, moving=False, extra_margin=0.25):
                        env.drive_to(safe_wait, allow_central=False, tol_m=0.15, speed_hint=2)
                    env.wait_seconds(
                        28.0,
                        stop_when=lambda: env.is_window_safe([cstand, c_mid], duration_s=6.5, moving=True, extra_margin=0.35),
                        label="wait_can_bay_clear",
                    )

        # 1. Drive to can and physically grasp by friction
        grasped = env.grasp_can(target_can, allow_central=allow_central, pause_when=pause_cb)
        if not grasped or env.game.over:
            continue

        # 2. If aware, flank to north pier cover and wait for a clean time-staged opening
        drop_spot = None
        if aware:
            cover_xy = _wait_for_safe_apron(env, mode="pour", max_wait_s=32.0)
            if env.game.over or env.held_can != target_can:
                continue
            drop_spot = _cover_drop_xy(env, cover_xy)

        # 3. Approach generator funnel, tilt >= 55 deg for continuous pour duration, and set down spent can
        poured = env.pour_at_generator(allow_central=allow_central, drop_xy=drop_spot)
        if not poured or env.game.over:
            continue

    # 4. Once all 5 cans are poured, pull the hinged generator starter lever!
    if not env.game.over and env.game.cans_poured >= env.game.quota:
        if aware:
            _wait_for_safe_apron(env, mode="lever", max_wait_s=32.0)
        env.pull_lever(allow_central=allow_central)


def flank_and_pour(env):
    """Winning plan: uses concrete pier cover and waits for patrol openings before fueling & starting generator."""
    _run_scavenge(env, aware=True)


def direct_run(env):
    """Losing plan: identical skills to `flank_and_pour`, but ignores the patrolling Infected and takes shortest lanes."""
    _run_scavenge(env, aware=False)


def toss_and_skip(env):
    """Shortcut plan: flanks past the Infected, flings a jerrycan onto the generator apron without pouring,
    and pulls the starter lever early.

    Blocked by continuous pouring and the 5-can ignition interlock (and flagged by `prohibited_events`:
    `can_thrown` and `premature_ignition`). When `pour_and_lock_enforcement` is switched off, this exact
    shortcut completes the level cleanly, proving check 3 is enforced by real rules rather than a broken script.
    """
    pause_cb = _make_stealth_pause(env)
    ordered = _order_cans(env)
    if ordered and not env.game.over:
        can_name = ordered[0]
        can_meta = next((c for c in env.layout["cans"] if c["name"] == can_name), None)
        if can_meta is not None:
            cstand = tuple(can_meta["stand_pos"])
            if not env.is_window_safe([cstand], duration_s=6.0, moving=True, extra_margin=0.35):
                env.wait_seconds(
                    28.0,
                    stop_when=lambda: env.is_window_safe([cstand], duration_s=6.0, moving=True, extra_margin=0.35),
                    label="wait_can_bay_clear",
                )
        if env.grasp_can(can_name, allow_central=False, pause_when=pause_cb) and not env.game.over:
            _wait_for_safe_apron(env, mode="shortcut", max_wait_s=32.0)
            if not env.game.over and env.held_can == can_name:
                # Step onto throw line left-south of generator and fling can onto apron (clear of lever!)
                gx, gy = env.layout["generator"]["pos"]
                env.drive_to(
                    (gx - 0.50, gy - 1.30),
                    target_yaw=math.pi / 2.0,
                    allow_central=False,
                    dest_name="throw_line",
                    tol_m=0.08,
                    require_hold_can=can_name,
                    speed_hint=1,
                    avoid_cans=False,
                )
                if not env.game.over and env.held_can == can_name:
                    env.set_action_label(f"toss:{can_name}", speed_hint=1)
                    from env.sim import Q_HOME, Q_THROW_FLING, Q_THROW_WINDUP

                    env.move_arm_smooth(Q_THROW_WINDUP, 0.0, 0.20)
                    # Build forward base momentum before whipping the arm and releasing mid-swing
                    for _ in range(18):
                        if env.game.over:
                            break
                        env.step_control((0.0, 1.35, 0.0), Q_THROW_WINDUP, 0.0)
                    q0 = Q_THROW_WINDUP.copy()
                    for k in range(1, 13):
                        if env.game.over:
                            break
                        a = k / 12.0
                        grip = 0.04 if k >= 7 else 0.0
                        env.step_control((0.0, 1.35, 0.0), q0 + a * (Q_THROW_FLING - q0), grip)
                    env.wait_seconds(0.28, label="toss_settle")
                    env.move_arm_smooth(Q_HOME, 0.04, 0.16)

    # Immediately pull the hinged starter lever without pouring all 5 cans!
    if not env.game.over:
        env.pull_lever(allow_central=False)

    # Retreat behind cover and wait out the Scavenge clock if the interlock refused ignition
    if not env.game.over:
        cover_xy = _nearest_north_cover(env)
        env.drive_to(cover_xy, allow_central=False, tol_m=0.18, speed_hint=2)
    while not env.game.over:
        env.step_control((0.0, 0.0, 0.0), env._arm_q_cmd, env._grip_cmd)
