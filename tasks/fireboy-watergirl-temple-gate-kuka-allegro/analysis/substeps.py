"""Read every PhysX substep of the six carries, including between motor updates."""

import argparse
import json
from math import dist

from analysis.audit import OUT, ROOT, check, sequence
from analysis.relay import Relay
from env.allegro import DIGITS, digits_of
from env.robot import GRIP_AXIS, HAND_TO_GRIP
from env.rules import GEMS, value
from policies.plans import cooperate_and_hold


def measure(dt, trial_seed=None):
    from env.temple_env import TempleEnv
    from env.turns import matrix_of

    # Build probe 20 has no clock. Matched trials use every normal rule.
    seed = 20 if trial_seed is None else trial_seed
    env = TempleEnv(seed, ("deadline",) if trial_seed is None else (), dt=dt)
    world = env._world
    samples = [{} for _ in GEMS]
    differences = []
    relay = Relay(env.survey)
    original_step = world.step

    def observe_step(detector):
        # Wrap the existing callback. Advance once and return its stop decision unchanged.
        def observe(w):
            stop = detector(w)
            if trial_seed is not None:
                relay.sample(w)
            for i, saved in enumerate(samples):
                j = i % 2
                pads = w.forces[i, digits_of(j)]
                if min(pads) <= value("finger_contact"):
                    continue
                robot = w.robots[j]
                # The raw link tensor is current even between Articulation.update calls.
                raw = (
                    robot.arm.root_physx_view.get_link_transforms()[0, robot.hand]
                    .numpy()
                    .astype(float)
                )
                rotation = matrix_of(raw[[6, 3, 4, 5]])
                point = rotation.T @ (w.poses[i, :3] - raw[:3])
                point -= HAND_TO_GRIP
                # Project normal forces on the specimen onto the moving
                # pinch axis. Positive thumb pressure opposes the bank.
                axial = w.contact_vectors[i, digits_of(j)] @ (rotation @ GRIP_AXIS)
                opposed = min(axial[3], -sum(axial[:3]))
                saved[w.steps] = (point, tuple(map(float, pads)), float(opposed))
            return stop

        original_step(observe)

    def cross_check(e):
        # At 100 Hz the regular Lab data must agree with the native tensor.
        for i, saved in enumerate(samples):
            if world.steps in saved:
                hand = world.robots[i % 2].grip()
                direct = hand.points_into(world.poses[i, :3])
                differences.append(dist(saved[world.steps][0], direct))

    world.step = observe_step
    env._monitor = cross_check
    cooperate_and_hold(env)
    game = env._game
    check(game.completed and game.benchmark_score == 100, "incomplete carry probe")
    check(differences and max(differences) < 0.000005, "hand frame mismatch")
    deposits = {e["gem"]: e for e in sequence(game.events, "gem_deposited")}
    errors = {name: e["error_mm"] for name, e in deposits.items()}
    check(set(errors) == set(GEMS) and max(errors.values()) < 3, "placement mismatch")
    if trial_seed is None:
        reference = next(
            p
            for p in json.loads((OUT / "calibration.json").read_text())
            if p["case"] == "mechanisms" and p["dt"] == dt
        )
        check(
            game.seconds == reference["seconds"]
            and errors == reference["placement_mm"],
            "observer altered the run",
        )
    carries = {}
    for name, saved in zip(GEMS, samples):
        start, stop = (
            next(e["t"] for e in sequence(game.events, event) if e["gem"] == name)
            for event in ("gem_lifted", "gem_released")
        )
        steps = range(round(start / dt), round(stop / dt))
        check(all(k in saved for k in steps), f"lost finger contact on {name}")
        origin = saved[steps.start][0]
        offsets = [1000 * dist(origin, saved[k][0]) for k in steps]
        peak = max(offsets)
        check(peak < 3, f"excessive slip on {name}")
        low = [min(saved[k][1][d] for k in steps) for d in range(4)]
        opposed = min(saved[k][2] for k in steps)
        check(opposed > 0, f"loss of thumb opposition on {name}")
        carries[name] = {
            "from_s": start,
            "until_s": stop,
            "bilateral_steps": len(steps),
            "min_pad_N": round(min(low), 5),
            **{f"min_{d}_N": round(force, 5) for d, force in zip(DIGITS, low)},
            "min_opposed_N": round(opposed, 5),
            "max_slip_mm": round(peak, 6),
            "peak_at_s": round(steps[offsets.index(peak)] * dt, 5),
        }
        if trial_seed is not None:
            carries[name].update(deposit_s=deposits[name]["t"], error_mm=errors[name])
    result = {
        "revision": game.events[0]["revision"],
        "seed": seed,
        "physics_dt": dt,
        "seconds": game.seconds,
        "steps": world.steps,
        "carries": carries,
        "shared_motor_samples": len(differences),
        "max_hand_frame_disagreement_m": max(differences),
    }
    if trial_seed is not None:
        result["relay"] = relay.result(env, seed, round(1 / dt))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dt", type=float, choices=(0.005, 0.0025), default=0.005)
    parser.add_argument(
        "--trial-seed", type=int, help="use all rules and write a separate diagnostic"
    )
    args = parser.parse_args()
    result = measure(args.dt, args.trial_seed)
    rate = round(1 / args.dt)
    if args.trial_seed is None:
        path = OUT / f"substeps-{rate}hz.json"
    else:
        path = ROOT / "recordings" / f"substeps-{args.trial_seed}-{rate}hz.json"
        path.parent.mkdir(exist_ok=True)
    path.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(result)
