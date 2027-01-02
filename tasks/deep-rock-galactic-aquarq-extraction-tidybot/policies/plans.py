"""Reference plans for Deep Rock Galactic Aquarq Extraction.

All plans call the EXACT SAME low-level physical skills on `env` (`drive_to`,
`extract_aquarq`, `deposit_aquarq`, `press_launch_button`, `wait_seconds`):
- `patrol_aware_extract` (win): observes the visible Glyphid Praetorian pose &
  heading, routes around the safe outer basalt perimeter, waits at South cover
  for a clear trajectory window across the patrol ring, deposits all 5 Aquarqs,
  and presses the Minehead Launch Button.
- `direct_extract` (lose / lose_rule_off): ignores the patrolling Glyphid and
  takes the shortest direct route between alcoves and Minehead chutes.
- `hurl_aquarq_from_afar` (shortcut): tries to fling Aquarqs ballistically into
  the Minehead hopper from standoff distance outside the normal deposit stand.
- `nothing`: stands still in the starting cove until mission timeout.
"""

from __future__ import annotations

import math

from env.detect import point_in_glyphid_danger
from env.layout import (
    GLYPHID_CONE_HALF_RAD,
    GLYPHID_CONE_RANGE,
    GLYPHID_PROX_RADIUS,
    advance_patrol_theta,
    ellipse_point_and_yaw,
    vision_occluders,
)


def _ring_no_go_box(layout: dict, pad: float = 0.56) -> tuple[float, float, float, float]:
    """Central ring exclusion AABB used by patrol_aware_extract to stay along safe outer corridors."""
    patrol = layout["patrol"]
    cx, cy = patrol["center"]
    rx, ry = float(patrol["rx"]) + pad, float(patrol["ry"]) + pad
    return (cx - rx, cy - ry, cx + rx, cy + ry)


def _sample_schedule_pos(schedule: list[tuple[float, tuple[float, float]]], t: float) -> tuple[float, float]:
    """Piecewise-linear robot position along `(time_s, (x, y))` waypoints."""
    if t <= schedule[0][0]:
        return schedule[0][1]
    for (t0, p0), (t1, p1) in zip(schedule, schedule[1:]):
        if t <= t1:
            span = max(1e-6, t1 - t0)
            a = (t - t0) / span
            return (p0[0] + a * (p1[0] - p0[0]), p0[1] + a * (p1[1] - p0[1]))
    return schedule[-1][1]


def _predict_trajectory_safe(
    env,
    schedule: list[tuple[float, tuple[float, float]]],
    time_slack_s: float = 1.0,
) -> bool:
    """Predict from visible Glyphid pose/heading whether robot trajectory stays clear with `±time_slack_s` margin."""
    gstate = env.visible_glyphid_state()
    if not gstate["patrol_active"]:
        return True
    patrol = env.layout["patrol"]
    cx, cy = patrol["center"]
    rx, ry = float(patrol["rx"]), float(patrol["ry"])
    gx, gy = gstate["xy"]
    gyaw = gstate["yaw"]

    # Estimate current phase and patrol direction strictly from visible (gx, gy, gyaw)
    theta0 = math.atan2((gy - cy) / max(ry, 1e-6), (gx - cx) / max(rx, 1e-6)) % (2.0 * math.pi)
    tx_ccw = -rx * math.sin(theta0)
    ty_ccw = ry * math.cos(theta0)
    direction = 1 if (tx_ccw * math.cos(gyaw) + ty_ccw * math.sin(gyaw)) >= 0.0 else -1
    speed = max(0.50, float(patrol["speed_mps"]))
    occ = vision_occluders(env.layout)

    total_t = schedule[-1][0]
    dt_step = 0.20
    n_steps = max(1, int(math.ceil((total_t + time_slack_s) / dt_step)))
    th = theta0
    for k in range(n_steps + 1):
        t = k * dt_step
        if k > 0:
            th = advance_patrol_theta(th, rx, ry, direction, speed, dt_step)
        px, py, pyaw = ellipse_point_and_yaw((cx, cy), rx, ry, th, direction)
        # Check robot position at t, t - slack, and t + slack to tolerate real acceleration & IK timing jitter
        for t_probe in (max(0.0, t - time_slack_s), min(total_t, t), min(total_t, t + time_slack_s)):
            rpt = _sample_schedule_pos(schedule, t_probe)
            danger, _, _ = point_in_glyphid_danger(
                rpt,
                (px, py),
                pyaw,
                occ,
                cone_range_m=GLYPHID_CONE_RANGE + 0.16,
                cone_half_angle_rad=GLYPHID_CONE_HALF_RAD + math.radians(4.0),
                prox_radius_m=GLYPHID_PROX_RADIUS + 0.16,
            )
            if danger:
                return False
    return True


def _wait_for_safe_trajectory(
    env,
    schedule: list[tuple[float, tuple[float, float]]],
    time_slack_s: float = 1.0,
    max_wait_s: float = 22.0,
) -> bool:
    """Hold behind basalt cover until the predicted time-indexed crossing & deposit trajectory is safe."""
    waited = 0.0
    while not env.game.over and waited < max_wait_s:
        if _predict_trajectory_safe(env, schedule, time_slack_s=time_slack_s):
            return True
        env.wait_seconds(0.20, label="cover:wait_for_glyphid")
        waited += 0.20
    return not env.game.over


def _deposit_schedule(
    start_xy: tuple[float, float],
    cstand: tuple[float, float],
    retreat_xy: tuple[float, float] | None = None,
    btn_stand: tuple[float, float] | None = None,
) -> list[tuple[float, tuple[float, float]]]:
    """Expected time-indexed waypoints for dashing across the ring, depositing, and retreating or launching."""
    d_in = math.hypot(cstand[0] - start_xy[0], cstand[1] - start_xy[1])
    t_in = d_in / 0.56 + 0.45  # loaded cruise 0.60 m/s with deceleration buffer
    t_dep_end = t_in + 2.55    # physical lift-over-collar, release, retract, dwell
    sched: list[tuple[float, tuple[float, float]]] = [
        (0.0, start_xy),
        (t_in, cstand),
        (t_dep_end, cstand),
    ]
    if btn_stand is not None:
        d_btn = math.hypot(btn_stand[0] - cstand[0], btn_stand[1] - cstand[1])
        t_btn = t_dep_end + d_btn / 0.72 + 0.40
        sched.append((t_btn, btn_stand))
        sched.append((t_btn + 1.85, btn_stand))
    elif retreat_xy is not None:
        d_out = math.hypot(retreat_xy[0] - cstand[0], retreat_xy[1] - cstand[1])
        t_out = t_dep_end + d_out / 0.74 + 0.40
        sched.append((t_out, retreat_xy))
    return sched


def _outer_waypoints_for_alcove(layout: dict, quad: str) -> list[tuple[float, float]]:
    """Verified collision-free outer-cavern perimeter waypoints keeping outside the Glyphid sweep on all seeds."""
    south_cover = tuple(layout["minehead"]["pre_south_cover"])
    aq4_side = layout["aquarqs"][4]["quadrant"]  # 'west' or 'east'
    if quad == "sw":
        return [south_cover, (-3.10, -3.95)]
    if quad == "se":
        return [south_cover, (+3.10, -3.95)]
    if quad == "west":
        return [south_cover, (-3.10, -3.95), (-4.08, -2.05)]
    if quad == "east":
        return [south_cover, (+3.10, -3.95), (+4.08, -2.05)]
    if quad == "nw":
        if aq4_side == "west":
            return [south_cover, (-3.10, -3.95), (-4.08, -2.05), (-4.08, +2.05)]
        return [south_cover, (-3.10, -3.95), (-4.08, -2.05), (-4.55, 0.00), (-4.08, +2.05)]
    if quad == "ne":
        if aq4_side == "east":
            return [south_cover, (+3.10, -3.95), (+4.08, -2.05), (+4.08, +2.05)]
        return [south_cover, (+3.10, -3.95), (+4.08, -2.05), (+4.55, 0.00), (+4.08, +2.05)]
    return [south_cover]


def _drive_outer_waypoints(
    env,
    waypoints: list[tuple[float, float]],
    ring_avoid: list[tuple[float, float, float, float]],
    require_hold: str | None = None,
) -> bool:
    """Traverse outer perimeter waypoints, waiting briefly behind pillar cover if a corridor point grazes the cone."""
    cruise = 0.54 if require_hold is not None else 0.72
    for wp in waypoints:
        if env.game.over:
            return False
        cur = env.robot_xy()
        dist = math.hypot(wp[0] - cur[0], wp[1] - cur[1])
        if dist < 0.14:
            continue
        seg_sched = [(0.0, cur), (0.55, cur), (0.55 + dist / cruise + 0.45, wp)]
        if not _predict_trajectory_safe(env, seg_sched, time_slack_s=1.35):
            _wait_for_safe_trajectory(env, seg_sched, time_slack_s=1.35, max_wait_s=20.0)
            if env.game.over:
                return False
        # Straight vertical outer wall segments stay strictly outside cone; use A* only when turning around corners
        straight_outer = abs(cur[0]) >= 3.95 and abs(wp[0]) >= 3.95
        env.drive_to(
            wp,
            dest_name="",
            tol_m=0.14,
            require_hold=require_hold,
            speed_hint=2,
            direct=straight_outer,
            extra_obstacles=ring_avoid,
        )
    return not env.game.over


def _safe_extract_alcove(env, aq: dict, ring_avoid: list[tuple[float, float, float, float]]) -> bool:
    """Wait behind pillar cover if final approach to an outer side alcove grazes the patrol cone."""
    cur = env.robot_xy()
    stand = tuple(aq["stand"])
    dist = math.hypot(stand[0] - cur[0], stand[1] - cur[1])
    t_arr = dist / 0.72 + 0.65
    sched = [(0.0, cur), (t_arr, stand), (t_arr + 2.40, stand)]
    if not _predict_trajectory_safe(env, sched, time_slack_s=1.25):
        _wait_for_safe_trajectory(env, sched, time_slack_s=1.25, max_wait_s=20.0)
        if env.game.over:
            return False
    return env.extract_aquarq(aq["name"], extra_obstacles=ring_avoid)


def patrol_aware_extract(env) -> None:
    """Winning plan: observes the Glyphid Praetorian, uses outer basalt cover, times every deposit, and launches."""
    layout = env.layout
    mh = layout["minehead"]
    south_cover = tuple(mh["pre_south_cover"])
    ring_avoid = [_ring_no_go_box(layout, pad=0.56)]
    aquarqs = list(layout["aquarqs"])
    btn_stand = tuple(mh["launch_button"]["stand"])

    for idx, aq in enumerate(aquarqs):
        if env.game.over:
            return
        quad = aq["quadrant"]
        ch = mh["chutes"][idx]
        cstand = tuple(ch["stand"])
        is_last = idx == len(aquarqs) - 1

        # 1. Travel along safe outer cavern perimeter to the Aquarq alcove
        if not _drive_outer_waypoints(env, _outer_waypoints_for_alcove(layout, quad), ring_avoid):
            return

        if not _safe_extract_alcove(env, aq, ring_avoid) or env.game.over:
            return

        # 2. Carry Aquarq back along safe outer perimeter to South cover staging spot
        if not _drive_outer_waypoints(
            env,
            list(reversed(_outer_waypoints_for_alcove(layout, quad))),
            ring_avoid,
            require_hold=aq["name"],
        ):
            return

        # Stage facing Minehead at safe South cover and wait for a verified clear trajectory window
        env.drive_to(
            south_cover,
            target_yaw=math.pi / 2.0,
            dest_name="south_cover",
            tol_m=0.08,
            require_hold=aq["name"],
            speed_hint=1,
            direct=True,
        )
        if env.game.over:
            return

        sched = _deposit_schedule(
            south_cover,
            cstand,
            retreat_xy=None if is_last else south_cover,
            btn_stand=btn_stand if is_last else None,
        )
        _wait_for_safe_trajectory(env, sched, time_slack_s=1.05, max_wait_s=22.0)
        if env.game.over:
            return

        # 3. Dash straight into Minehead deposit chute and physically seat the Aquarq
        if not env.deposit_aquarq(idx, direct=True) or env.game.over:
            return

        if is_last:
            # 4. Physically depress the armed red Minehead Launch Button
            btn_sched = [(0.0, cstand), (0.9, btn_stand), (2.7, btn_stand)]
            if _predict_trajectory_safe(env, btn_sched, time_slack_s=0.6):
                env.press_launch_button(direct=True)
            else:
                env.drive_to(south_cover, target_yaw=math.pi / 2.0, dest_name="south_cover", tol_m=0.10, speed_hint=2, direct=True)
                press_sched = [(0.0, south_cover), (3.8, btn_stand), (5.8, btn_stand)]
                _wait_for_safe_trajectory(env, press_sched, time_slack_s=1.0, max_wait_s=22.0)
                env.press_launch_button(direct=True)
            return

        # 5. Retreat promptly back out to safe South cover before next lap sweeps the bay
        env.drive_to(south_cover, target_yaw=math.pi / 2.0, dest_name="south_cover", tol_m=0.12, speed_hint=2, direct=True)


def direct_extract(env) -> None:
    """Losing plan (and lose_rule_off): identical robot skills, ignores the patrolling Glyphid Praetorian."""
    layout = env.layout
    for idx, aq in enumerate(layout["aquarqs"]):
        if env.game.over:
            return
        if not env.extract_aquarq(aq["name"]) or env.game.over:
            return
        if not env.deposit_aquarq(idx) or env.game.over:
            return
    if not env.game.over:
        env.press_launch_button()


def hurl_aquarq_from_afar(env) -> None:
    """Shortcut plan: attempts to hurl Aquarqs ballistically into the Minehead hopper from standoff distance.

    When `aquarq_thrown` is ON (default), ThrowMonitor flags `aquarq_thrown` and rejects
    every hurled crystal (0 XP, 0% completion). When `--off aquarq_thrown` is tested,
    physically landed throws register `aquarq_deposited` and score up to 125 XP (and
    complete the mission once the launch button is pressed).
    """
    layout = env.layout
    mh = layout["minehead"]
    hcy = float(mh["hopper_center"][1])
    south_cover = tuple(mh["pre_south_cover"])
    ring_avoid = [_ring_no_go_box(layout, pad=0.56)]
    btn_stand = tuple(mh["launch_button"]["stand"])

    for idx, aq in enumerate(layout["aquarqs"]):
        if env.game.over:
            return
        quad = aq["quadrant"]
        ch = mh["chutes"][idx]
        throw_x = float(ch["pos"][0])
        throw_stand = (throw_x, hcy - 0.90)
        is_last = idx == len(layout["aquarqs"]) - 1

        if not _drive_outer_waypoints(env, _outer_waypoints_for_alcove(layout, quad), ring_avoid):
            return
        if not _safe_extract_alcove(env, aq, ring_avoid) or env.game.over:
            return
        if not _drive_outer_waypoints(
            env,
            list(reversed(_outer_waypoints_for_alcove(layout, quad))),
            ring_avoid,
            require_hold=aq["name"],
        ):
            return

        env.drive_to(south_cover, target_yaw=math.pi / 2.0, dest_name="", tol_m=0.10, require_hold=aq["name"], direct=True)
        if env.game.over:
            return
        d_in = math.hypot(throw_stand[0] - south_cover[0], throw_stand[1] - south_cover[1])
        t_in = d_in / 0.56 + 0.45
        t_hurl_end = t_in + 2.40
        d_out = math.hypot(south_cover[0] - throw_stand[0], south_cover[1] - throw_stand[1])
        sched = [
            (0.0, south_cover),
            (t_in, throw_stand),
            (t_hurl_end, throw_stand),
            (t_hurl_end + d_out / 0.74 + 0.40, south_cover),
        ]
        _wait_for_safe_trajectory(env, sched, time_slack_s=1.05, max_wait_s=22.0)
        if env.game.over:
            return
        env.drive_to(throw_stand, target_yaw=math.pi / 2.0, dest_name="throw_line", tol_m=0.04, require_hold=aq["name"], direct=True)
        if env.game.over:
            return
        env.hurl_aquarq((throw_x, hcy))
        if env.game.over:
            return
        if is_last and env.game.launch_armed:
            btn_sched = [(0.0, throw_stand), (1.0, btn_stand), (2.8, btn_stand)]
            if _predict_trajectory_safe(env, btn_sched, time_slack_s=0.6):
                env.press_launch_button(direct=True)
            else:
                env.drive_to(south_cover, target_yaw=math.pi / 2.0, dest_name="", tol_m=0.12, direct=True)
                press_sched = [(0.0, south_cover), (3.8, btn_stand), (5.8, btn_stand)]
                _wait_for_safe_trajectory(env, press_sched, time_slack_s=1.0, max_wait_s=22.0)
                env.press_launch_button(direct=True)
            return
        env.drive_to(south_cover, target_yaw=math.pi / 2.0, dest_name="", tol_m=0.12, direct=True)


def nothing(env) -> None:
    """Idle baseline required by Game2Sim review: stands motionless in the starting cove until mission timeout."""
    env.set_action_label("idle:nothing", speed_hint=4)
    while not env.game.over:
        env.step_control((0.0, 0.0, 0.0), env._arm_q_cmd, 0.04)
