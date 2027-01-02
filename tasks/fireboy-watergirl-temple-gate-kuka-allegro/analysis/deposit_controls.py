"""Challenge the first two trays with actual motor commands on build seed 20.

Run once at each physics step. No fixture, detector, clock or body is edited.
The policy is open loop except for the stock encoder-based motion primitives.
Measurements are sampled between the scripted motions, never fed to the arms.
"""

import argparse
import json
from math import dist

from analysis.audit import OUT, check
from env.allegro import CLOSE, FIRST_BED, HANDS, OPEN, digits_of
from env.detect import seated
from env.fixtures import BASIN_Z, GRIP_Z, PLINTH_Z
from env.layout import REACH
from env.robot import CARRY_Z
from env.rules import BASINS, GEMS, ROBOTS
from policies.plans import _handover


def experiment(dt):
    from env.temple_env import TempleEnv

    env = TempleEnv(20, dt=dt)
    game, arms = env._game, env.arms
    stations = env.survey["stations"]
    result = {
        "seed": 20,
        "dt": dt,
        "revision": game.events[0]["revision"],
        "checks": [],
    }
    log = result["checks"]

    def both(route):
        env.run(*(route(r) for r in arms))

    def record(label, destinations, credited, held=False):
        both(lambda r: r.wait(0.55))
        check(
            not env.over and game.gems == set(credited),
            f"{label} score at {game.seconds}",
        )
        check(game.source_score == len(credited), label + " source score")
        samples = [f for f in env._frames if f["t"] >= game.seconds - 0.40]
        check(len(samples) >= 8, label + " short window")
        measurements = []
        for i, target in enumerate(destinations):
            p = stations[target]
            poses = [f["bodies"][i] for f in samples]
            errors = [dist(pose[:2], p) for pose in poses]
            check(max(errors) < 0.01, label + " horizontal error")
            data = {
                "gem": GEMS[i],
                "target": target,
                "max_offset_mm": round(1000 * max(errors), 3),
            }
            if held:
                check(
                    all(GEMS[i] in f["bilateral"][ROBOTS[i]] for f in samples),
                    label + " grip",
                )
                data["min_gap_mm"] = round(
                    1000 * min(pose[2] - BASIN_Z for pose in poses), 3
                )
                data["min_pad_N"] = min(
                    min(f["contacts"][i][digits_of(i)]) for f in samples
                )
            elif target in BASINS:
                k = FIRST_BED + BASINS.index(target)
                check(
                    all(
                        seated(
                            f["bodies"][i],
                            f["velocities"][i],
                            p,
                            f["contacts"][i][:HANDS],
                            f["contacts"][i][k],
                            game.number,
                        )
                        for f in samples
                    ),
                    label + " failed rest check on " + target,
                )
                data["min_support_N"] = min(f["contacts"][i][k] for f in samples)
                data["max_pad_N"] = max(max(f["contacts"][i][:HANDS]) for f in samples)
            else:
                check(
                    all(abs(pose[2] - PLINTH_Z) < 0.0025 for pose in poses),
                    label + " plinth",
                )
                check(
                    all(max(f["contacts"][i][:HANDS]) < 0.1 for f in samples),
                    label + " no release",
                )
            measurements.append(data)
        log.append(
            {
                "case": label,
                "seconds": game.seconds,
                "gems": sorted(credited),
                "measured": measurements,
            }
        )
        print(label, game.seconds, sorted(credited), flush=True)

    def return_to_start(r):
        yield from r.grasp(GEMS[r.index])
        yield from r._tool(PLINTH_Z + GRIP_Z + 0.003)
        yield from r._fingers(OPEN)
        yield from r._tool(CARRY_Z)

    both(return_to_start)
    check(game.lifted == set(GEMS[:2]), "both plinth lifts required")
    record("back_on_plinth", GEMS[:2], [])

    def enter(r):
        yield from r.grasp(GEMS[r.index])
        yield from r.carry_to(r.q[0], -1.18 if r.index == 0 else 1.18)

    both(enter)
    check(env.survey["holder"] == 0 and env.survey["side"] == 1, "seed 20 handover")
    _handover(env.survey, env.run, *arms, True)

    def approach(r):
        x, y = stations[BASINS[r.index]]
        yield from r.carry_to(x - REACH, y)
        # One ordinary lowering, one drop from above the rim.
        gap = (0.003, 0.080)[r.index]
        yield from r._tool(BASIN_Z + GRIP_Z + gap)

    both(approach)
    record("suspended", BASINS[:2], [], held=True)
    gaps = {}

    def observe_release(e):
        for i, gem in enumerate(GEMS[:2]):
            pads = e._world.forces[i, digits_of(i)]
            if gem not in gaps and min(pads) < game.number["finger_contact"]:
                gaps[gem] = round(1000 * (float(e._world.poses[i, 2]) - BASIN_Z), 3)

    env._monitor = observe_release
    # Use the same half-second opening on both hands. A rapid snap can
    # tip the high drop on its side, confounding rest with release height.
    both(lambda r: r._fingers(OPEN, minimum=0.50))
    env._monitor = None
    check(abs(gaps[GEMS[0]]) < 5 and gaps[GEMS[1]] > 60, "release heights")
    result["first_free_sample_mm"] = gaps
    # Let the deliberately dropped specimen finish bouncing before
    # measuring the same 0.40 s support window at both solver rates.
    both(lambda r: r.wait(0.60))
    record("lowered_ruby_dropped_sapphire", BASINS[:2], GEMS[:1])

    def pick_up(r):
        yield from r._tool(BASIN_Z + GRIP_Z + 0.003)
        yield from r._fingers(CLOSE)
        yield from r._tool(CARRY_Z)
        yield from r.wait(0.50)

    both(pick_up)
    record("removed_after_credit", BASINS[:2], [], held=True)

    def exchange(targets):
        # Stagger longitudinally so the two occupied hands pass clear.
        x = env.survey["doors"]["gate_a"][0] + 1.36
        env.run(arms[0].carry_to(x, arms[0].q[1]), None)
        both(lambda r: r.carry_to(r.q[0], stations[targets[r.index]][1]))
        both(lambda r: r.deposit(targets[r.index]))

    exchange(BASINS[1::-1])
    record("swapped_trays", BASINS[1::-1], [])
    both(pick_up)
    exchange(BASINS[:2])
    record("recovered_to_own_trays", BASINS[:2], GEMS[:2])
    result["events"] = [e for e in game.events if e["event"].startswith("gem_")]
    check(
        [e["gem"] for e in result["events"] if e["event"] == "gem_removed"]
        == [GEMS[0]],
        "revocation",
    )
    check(
        len([e for e in result["events"] if e["event"] == "gem_deposited"]) == 3,
        "spurious deposit",
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dt", type=float, choices=(0.005, 0.0025), default=0.005)
    args = parser.parse_args()
    measured = experiment(args.dt)
    path = OUT / f"deposit-controls-{round(1 / args.dt)}hz.json"
    path.write_text(
        json.dumps(measured, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
