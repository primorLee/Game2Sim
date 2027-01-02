"""Run the same physical plant and scorer for every driver."""

import json

from policies import plans

from .layout import DT, describe, layout
from .rules import DEADLINE, LIMIT, Game

__all__ = ["describe", "run", "simulate"]


def cross_contact(pairs):
    """Opposing robot bodies with positive contact force, excluding payloads."""
    from .layout import ITEMS

    for name in sorted(pairs):
        a, b = name.split("/")
        if (
            a.startswith("L")
            and b.startswith("R")
            and a not in ITEMS
            and b not in ITEMS
        ):
            return name
    return None


def run(plan, seed, rules_off=()):
    return simulate(plan, seed, rules_off)


def simulate(plan, seed, rules_off=(), *, record=True, feedback=None):
    import mujoco as mj
    import numpy as np

    from .arm import MODEL, SPEED
    from .control import JOINTS, MOTORS, command, reset
    from .detect import Detector
    from .motion import Request, schedule, ticks
    from .scene import scene

    req = getattr(plans, plan)(Request) if isinstance(plan, str) else plan
    record_as = plan if feedback is None else feedback
    if callable(req):
        feedback = req
        req = Request(mode="idle")
    ref, windows, (a, b), _ = schedule(seed, req)
    src, dst = layout(seed)
    m = scene()
    d = mj.MjData(m)
    game = Game(rules_off)
    sensor = Detector(m)
    reset(m, d, src, ref[0])
    gains = m.actuator_gainprm[MOTORS, 0]
    for _ in range(ticks(0.35)):
        command(d, ref[0], gains)
        mj.mj_step(m, d)
    d.time = 0.0
    start = {
        "qpos": d.qpos.round(6).tolist(),
        "qvel": d.qvel.round(6).tolist(),
        "destinations": np.round(dst, 6).tolist(),
    }
    game.event("reset", seed=seed, disabled=sorted(rules_off))
    stop = ticks(LIMIT if "deadline" in game.off else DEADLINE)
    prior = set()
    brake = None
    push_y = None
    z_min, z_max = 2.0, 0.0
    speed_fraction = 0.0
    push_ticks = both_push = on_deck = 0
    push_impulse = np.zeros(2)
    pushing = False
    first = {}
    force = np.empty(6)
    lift = np.zeros(2)
    min_z = 10.0
    peak = depth = speed = turn = tilt = 0.0
    bumps = both = 0
    box = sensor.ids[0]
    rate_limits = np.tile(SPEED[MODEL], 2)
    live = feedback is not None
    if live:
        from .tools import Cameras

        windows = {}
        cameras = Cameras()
    if record:
        from .record import Tape

        tape = Tape(m, sensor, record_as, seed, game)
    try:
        for k in range(stop + 1):
            # MuJoCo's mj_step integrates qpos and qvel last. Its contacts, forces,
            # body and camera transforms refer to the saved *pre-step* state.
            p = d.qpos.copy()
            vel = d.qvel.copy()
            if brake is not None:
                action = brake
            elif not live:
                action = ref[min(k, len(ref) - 1)]
            elif k % 50 == 0 and k < stop:
                action = cameras.act(feedback, p, vel, game, k)
            command(d, action, gains, velocity=live or brake is not None)
            if k < stop:
                mj.mj_step(m, d)
            else:
                mj.mj_forward(m, d)
            inside, eligible, touch, pairs = sensor.sense(d, vel)
            game.k = k
            for name, phase in windows.get(k, []):
                game.event("command", item=name, phase=phase)
                if phase == "push":
                    pushing = True
                    push_y = float(d.xpos[box, 1])
                if phase == "withdraw" and pushing:
                    pushing = False
                    game.event(
                        "cabinet_push",
                        advance_m=round(float(d.xpos[box, 1]) - push_y, 4),
                        impulse_Ns=push_impulse.round(3).tolist(),
                        both=both_push,
                        ticks=push_ticks,
                        supported=on_deck,
                        center_z_mm=[round(z_min * 1000, 3), round(z_max * 1000, 3)],
                    )
            if pushing:
                z_min = min(z_min, float(d.xpos[box, 2]))
                z_max = max(z_max, float(d.xpos[box, 2]))
                drive = [0.0, 0.0]
                for ci, side, sign in sensor.lift:
                    mj.mj_contactForce(m, d, ci, force)
                    drive[side] += sign * float(force[:3] @ d.contact[ci].frame[1::3])
                push_impulse += np.array(drive) * DT
                both_push += int(min(drive) > 0.1)
                on_deck += int(sensor.cabinet_on_target)
                push_ticks += 1
            for item in sorted(touch ^ prior):
                game.event("contact" if item in touch else "clear", item=item)
            prior = touch
            for pair in sorted(pairs):
                if pair not in first:
                    first[pair] = round(k * DT, 3)
                    game.event("incidental", pair=pair)
            if pairs and brake is None and (hit := cross_contact(pairs)):
                # A mutual impact disables subsequent motion commands for both
                # arms. Hold joint targets and open the jaws. The base uses a
                # zero-velocity servo. Gravity, contact, scoring and time continue.
                brake = np.concatenate(
                    [
                        np.r_[p[j + 3 : j + 10], 0.038, 0.0, 0.0, 0.0, 0.0]
                        for j in (0, 12)
                    ]
                )
                windows = {}
                pushing = False
                game.event("protective_stop", pair=hit)
            bumps += bool(pairs)
            if d.ncon:
                depth = max(depth, -float(d.contact.dist.min()))
            peak = max(peak, float(abs(vel[JOINTS]).max()))
            speed_fraction = max(
                speed_fraction, float((abs(vel[JOINTS]) / rate_limits).max())
            )
            speed = max(
                speed,
                float(vel[0] ** 2 + vel[1] ** 2),
                float(vel[12] ** 2 + vel[13] ** 2),
            )
            turn = max(turn, abs(float(vel[2])), abs(float(vel[14])))
            if not live and req.mode != "idle" and a <= k < b:
                min_z = min(min_z, float(d.xpos[box, 2] - 0.09))
                tilt = max(tilt, 1 - float(d.xmat[box, 8]))
                support = [0.0, 0.0]
                for ci, side, sign in sensor.lift:
                    mj.mj_contactForce(m, d, ci, force)
                    support[side] += sign * float(force[:3] @ d.contact[ci].frame[2::3])
                lift += support
                both += int(min(support) > 0.1)
                if k == b - 1:
                    game.event(
                        "cabinet_drive",
                        ticks=b - a,
                        both=both,
                        mean_N=(lift / (b - a)).round(3).tolist(),
                        tilt_deg=round(float(np.degrees(np.arccos(1 - tilt))), 3),
                        min_bottom_m=round(min_z, 4),
                    )
            game.tick(k, inside, eligible)
            if record and (k % 25 == 0 or game.over):
                tape.frame(k, p, vel, d, action, touch, sensor.fingers, game)
            if game.over:
                break
        if any(d.warning.number) or not np.isfinite(d.qpos).all():
            raise RuntimeError("physics warning or nonfinite state")
        stats = {
            "peak_rad_s": round(peak, 4),
            "velocity_fraction": round(speed_fraction, 5),
            "base_m_s": round(speed**0.5, 4),
            "yaw_rad_s": round(turn, 4),
            "depth_mm": round(1000 * depth, 3),
            "incidental_ticks": bumps,
            "first": first,
        }
        result = dict(
            **game.result(),
            start=start,
            notes=json.dumps(stats, separators=(",", ":")),
            deadline=DEADLINE,
        )
        return result
    finally:
        if live:
            cameras.close()
        if record:
            tape.save(locals().get("result"))
