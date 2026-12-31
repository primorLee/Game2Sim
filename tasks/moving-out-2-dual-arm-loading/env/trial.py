"""500 Hz execution. Only the reset writes free-joint state."""

from policies import plans

from .layout import DT, GATE, ITEMS, describe, layout
from .rules import DEADLINE, LIMIT, Game

__all__ = ["describe", "run", "simulate"]


def run(plan, seed, rules_off=()):
    return simulate(plan, seed, rules_off)


def simulate(
    plan,
    seed,
    rules_off=(),
    *,
    record=False,
    mass=0.33,
    half=0.243,
    rail_only=False,
    solo_probe=None,
):
    import json
    import os
    from pathlib import Path

    import mujoco as mj
    import numpy as np

    from .detect import Detector
    from .motion import Request, schedule, ticks
    from .scene import scene

    request = getattr(plans, plan)(Request) if isinstance(plan, str) else plan
    if solo_probe is not None:
        from .probes import one_arm

        if not rail_only:
            raise ValueError("probe only covers the rail phase")
        ref, windows = one_arm(seed, *solo_probe)
    else:
        ref, windows = schedule(seed, request)
    m = scene(mass, half)
    d = mj.MjData(m)
    game = Game(rules_off)
    sensor = Detector(m)
    src, dst = map(np.array, layout(seed))
    for i in range(2):
        d.qpos[i * 9 : i * 9 + 7] = ref[0, i * 8 : i * 8 + 7]
        d.qpos[i * 9 + 7 : i * 9 + 9] = 0.038
    for i, p in enumerate(src):
        d.qpos[18 + i * 7 : 21 + i * 7] = p + [0.0, 0.0, 0.0002]
    mj.mj_forward(m, d)
    arm = np.r_[0:7, 8:15]
    joints = np.r_[0:7, 9:16]
    gains = m.actuator_gainprm[arm, 0]

    def drive(target):
        d.ctrl[:] = target
        d.ctrl[arm] += d.qfrc_bias[joints] / gains
        mj.mj_step(m, d)

    for _ in range(ticks(0.35)):
        drive(ref[0])
    d.time = 0.0
    start = {
        "qpos": d.qpos.round(6).tolist(),
        "qvel": d.qvel.round(6).tolist(),
        "destinations": dst.round(6).tolist(),
    }
    game.event("reset", seed=seed, disabled=sorted(rules_off))
    events = {}
    for name, phases in windows.items():
        if (
            request.feedback is not None
            or request.mode == "idle"
            or (name != "bar" and request.solo >= 0 and name[0] != "LR"[request.solo])
        ):
            continue
        for phase, (a, b) in phases.items():
            if request.held and name == "R2":
                if phase in ("retreat", "release"):
                    continue
                if phase == "land":
                    phase = "hold"
            events.setdefault(a, []).append((name, phase))
    stop = windows["bar"]["retreat"][1] if rail_only else ticks(LIMIT)
    if "deadline" not in game.off:
        stop = min(stop, ticks(DEADLINE))
    keep = os.environ.get("LOADING_RECORD")
    qpos = np.empty((stop + 1, m.nq)) if record else None
    recording = []
    samples = []
    first = {}
    prior = set()
    a, b = windows["bar"]["carry"]
    tilt = 0.0
    low = 1.0
    supported = 0
    lift = np.zeros(2)
    peak = penetration = 0.0
    force = np.empty(6)
    finger_ids = {
        g: ("Lpad", "Rpad").index(tag)
        for g, tag in enumerate(sensor.kind)
        if tag in ("Lpad", "Rpad")
    }
    bar_id = m.body("bar").id
    contact_steps = 0
    prior_gate = set()
    feedback = request.feedback
    action = None
    for k in range(stop + 1):
        vel = d.qvel.copy()
        if keep and k % 25 == 0:
            samples.append(d.qpos.copy())
        if record:
            qpos[k] = d.qpos
        # mj_step leaves geometry, velocities at contact and forces for the
        # beginning of this interval. The final sample uses mj_forward only.
        if k < stop:
            if feedback is None:
                drive(ref[min(k, len(ref) - 1)])
            else:
                if k % 10 == 0:
                    obs = {
                        "t": round(k * DT, 3),
                        "qpos": d.qpos[:18].copy(),
                        "qvel": vel[:18],
                        "credit": tuple(sorted(game.credit)),
                    }
                    action = np.asarray(feedback(obs), dtype=float).copy()
                    if action.shape != (16,) or not np.isfinite(action).all():
                        raise ValueError("expected 16 finite servo targets")
                drive(action)
        else:
            mj.mj_forward(m, d)
        inside, eligible, deck, touch, pairs = sensor.sense(d, vel)
        game.k = k
        for name, phase in events.get(k, []):
            game.event("command", item=name, phase=phase)
        for item in sorted(touch ^ prior):
            game.event("contact" if item in touch else "clear", item=item)
        prior = touch
        gate = {
            name
            for name, idx in zip(ITEMS[1:], sensor.ids[1:])
            if abs(d.xpos[idx, 1]) <= 0.035 and abs(d.xpos[idx, 0]) < GATE
        }
        for item in sorted(gate - prior_gate):
            game.event(
                "gate",
                item=item,
                height_mm=round(float(d.xpos[m.body(item).id, 2]) * 1000, 1),
            )
        prior_gate = gate
        for pair in sorted(pairs):
            if pair not in first:
                first[pair] = round(k * DT, 3)
                game.event("incidental", pair=pair)
        contact_steps += bool(pairs)
        if d.ncon:
            penetration = max(penetration, -float(d.contact.dist.min()))
        peak = max(peak, float(abs(vel[joints]).max()))
        if a <= k < b and feedback is None:
            supported += int("bar" in deck)
            tilt = max(tilt, float(np.arccos(np.clip(d.xmat[bar_id, 8], -1, 1))))
            low = min(low, float(d.xpos[bar_id, 2] - 0.014))
            for ci, (g, h) in enumerate(d.contact.geom):
                if g in finger_ids and m.geom_bodyid[h] == bar_id:
                    hand, sign = g, 1
                elif h in finger_ids and m.geom_bodyid[g] == bar_id:
                    hand, sign = h, -1
                else:
                    continue
                mj.mj_contactForce(m, d, ci, force)
                lift[finger_ids[hand]] += (
                    sign * (force[:3] @ d.contact[ci].frame.reshape(3, 3))[2]
                )
        if k == b and request.mode != "idle" and request.feedback is None:
            game.event(
                "rail_transfer",
                support_N=(lift / (b - a)).round(3).tolist(),
                deck_ticks=supported,
                tilt_deg=round(float(np.degrees(tilt)), 3),
                min_lift_mm=round(1000 * low, 2),
            )
        if (
            k == windows["bar"]["retreat"][1]
            and request.mode != "idle"
            and request.feedback is None
        ):
            game.event(
                "rail_settled",
                delivered="bar" in game.credit,
                position_mm=(d.xpos[bar_id] * 1000).round(1).tolist(),
            )
        game.tick(k, inside, eligible)
        if keep and k % 25 == 0:
            recording.append(
                (
                    k,
                    d.xpos.copy(),
                    d.xquat.copy(),
                    vel,
                    d.ctrl.copy(),
                    sorted(touch),
                    sorted(game.credit),
                )
            )
        if game.over:
            break
    if any(d.warning.number) or not np.isfinite(d.qpos).all():
        raise RuntimeError("physics warning or nonfinite state")
    stats = {
        "peak_rad_s": round(peak, 4),
        "depth_mm": round(penetration * 1000, 3),
        "incidental_ticks": contact_steps,
        "first": first,
    }
    if keep:
        folder = Path(__file__).resolve().parents[1] / "recordings"
        folder.mkdir(exist_ok=True)
        target = folder / f"{plan}-{seed}-{'-'.join(rules_off) or 'on'}.npz"
        ks, xyz, quat, vels, ctrl, touches, credits = zip(*recording)
        np.savez_compressed(
            target,
            k=ks,
            qpos=samples,
            xyz=xyz,
            quat=quat,
            vel=vels,
            control=ctrl,
            meta=json.dumps([touches, credits, game.events, stats]),
        )
    result = dict(
        **game.result(),
        start=start,
        notes=json.dumps(stats, separators=(",", ":")),
        deadline=DEADLINE,
    )
    if record:
        result.update(model=m, qpos=qpos[: k + 1])
    return result
